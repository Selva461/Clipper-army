"""Transcripts + captions.

faster-whisper (local, free; first run downloads a model) gives word timestamps. Words are
mapped from stream time to the edited timeline, grouped into short punchy chunks, and written
as ASS subtitles (big bold captions + an optional hook banner at the top).
"""
from __future__ import annotations

import os
import re

from pathlib import Path

from .common import ClipperError, env, read_json, write_json

import threading

_MODEL = None
_LOCK = threading.Lock()  # parallel clips share one model; transcriptions take turns (each uses all cores)


SPARSE = 0.5  # words/s: below this the speech filter (VAD) probably threw shouting or mumbling away


def _decode(model, audio, prompt):
    """Whisper with its speech filter; if that keeps almost nothing, once more without it (30 Nov: a screaming
    Kai clip gave 0 words with the filter, 20 without; normal clips gave the same words either way)."""
    kw = {"word_timestamps": True, "language": env("WHISPER_LANGUAGE", "en") or None, "initial_prompt": prompt or None}
    segs = list(model.transcribe(audio, vad_filter=True, **kw)[0])  # decoding happens while iterating
    secs, n = len(audio) / 16000, sum(len(s.words or []) for s in segs)
    if secs >= 5 and n < SPARSE * secs:
        alt = list(model.transcribe(audio, vad_filter=False, hallucination_silence_threshold=2.0, **kw)[0])
        if sum(len(s.words or []) for s in alt) > n:
            segs = alt
    return segs


def _cuda_dlls() -> None:
    """Windows: the free NVIDIA pip wheels (nvidia-cublas-cu12, nvidia-cudnn-cu12) put their DLLs in
    site-packages/nvidia/*/bin, which Windows doesn't search. Make them findable (30 Nov)."""
    if os.name != "nt":
        return
    import site
    for sp in site.getsitepackages() + [site.getusersitepackages()]:
        for b in Path(sp).glob("nvidia/*/bin"):
            try:
                os.add_dll_directory(str(b))
            except OSError:
                continue
            os.environ["PATH"] = str(b) + os.pathsep + os.environ.get("PATH", "")


def whisper_opts() -> dict:
    """GPU when there is one (RTX 3050 here, 30 Nov), else CPU. WHISPER_DEVICE / WHISPER_COMPUTE in .env win."""
    dev = env("WHISPER_DEVICE")
    if not dev:
        try:
            import ctranslate2
            dev = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
        except (ImportError, RuntimeError, OSError):
            dev = "cpu"
    return {"device": dev, "compute_type": env("WHISPER_COMPUTE") or ("int8_float16" if dev == "cuda" else "int8")}


def _model():
    global _MODEL
    if _MODEL is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise ClipperError("Captions/transcripts need faster-whisper: pip install -r requirements-optional.txt "
                               "(or set captions to 'none').") from None
        # medium.en makes far fewer mistakes than small on fast, slangy stream speech (it's slower and the
        # first run downloads ~1.5 GB). Set WHISPER_MODEL=small in .env if your laptop is too slow.
        # large-v3-turbo: about as accurate as large-v3 and several times faster (fewer decoder layers);
        # falls back to medium.en, then to the small model already on disk, if it can't load.
        name = env("WHISPER_MODEL", "large-v3-turbo")
        opts = whisper_opts()
        if opts["device"] == "cuda":
            _cuda_dlls()
        try:
            try:
                _MODEL = WhisperModel(name, **opts)
            except Exception as e:  # GPU without its CUDA libraries: the CPU still works
                if opts["device"] != "cuda" or env("WHISPER_DEVICE"):
                    raise
                print(f"  ! Whisper on the GPU failed ({type(e).__name__}: {str(e)[:80]}); using the CPU")
                opts = {"device": "cpu", "compute_type": "int8"}
                _MODEL = WhisperModel(name, **opts)
        except Exception as e:  # noqa: BLE001 - usually the first-run download failed
            for alt, local in (("medium.en", False), ("small", True)):  # next best, then whatever is on disk
                if alt == name:
                    continue
                try:
                    _MODEL = WhisperModel(alt, local_files_only=local, **opts)
                    print(f"  ! Whisper '{name}' could not load ({type(e).__name__}); using '{alt}' instead.")
                    return _MODEL
                except Exception:  # noqa: BLE001
                    continue
            raise ClipperError(f"Couldn't load the Whisper model '{name}' (the first use downloads it; medium.en is "
                               f"about 1.5 GB): {type(e).__name__}: {e}. Check the internet connection, or set "
                               "WHISPER_MODEL=small in .env.") from None
    return _MODEL


def whisper_prompt(streamer: str | None = None, context: str | None = None) -> str:
    """Names + stream vocabulary for Whisper's initial_prompt. Streamers talk to "chat" all the time;
    without the hint Whisper writes "Chad"."""
    who = (streamer or "The streamer").strip()
    ctx = (context or "").strip().rstrip(".")
    return f"{who} live on stream, talking to chat." + (f" {ctx}." if ctx else "")


def transcribe(path: str | Path, cache: bool = True, prompt: str | None = None) -> dict:
    """{'words': [{start,end,text}], 'lines': [{start,end,text}]} in FILE time. Cached next to the file.
    prompt: names and context ("IShowSpeed. Speed finds Hulk in GTA 6.") so Whisper spells them right.
    To fix a wrong caption by hand: edit the words in <source>.transcript.json and run `render` again."""
    path = Path(path)
    cache_file = path.with_suffix(path.suffix + ".transcript.json")
    if cache and cache_file.exists():
        return apply_fixes(read_json(cache_file))
    # Decode with our own ffmpeg and hand Whisper the samples: faster-whisper's built-in decoder
    # uses PyAV, whose newer releases broke it (open() got an unexpected keyword 'metadata_errors').
    from .media import decode_audio
    audio = decode_audio(path, 16000)
    with _LOCK:
        model = _model()
    with _LOCK:
        try:
            segments = _decode(model, audio, prompt)
        except RuntimeError as e:  # GPU found but its CUDA libraries missing (cublas64_12.dll, 30 Nov): CPU
            if not re.search(r"cublas|cudnn|cuda", str(e), re.IGNORECASE):
                raise
            global _MODEL
            print(f"  ! Whisper on the GPU failed ({str(e)[:80]}); using the CPU from now on")
            from faster_whisper import WhisperModel
            _MODEL = model = WhisperModel(env("WHISPER_MODEL", "large-v3-turbo"), device="cpu", compute_type="int8")
            segments = _decode(model, audio, prompt)
    words, lines = [], []
    for seg in segments:
        lines.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": seg.text.strip()})
        for w in seg.words or []:
            t = w.word.strip()
            if t:
                words.append({"start": round(float(w.start), 3), "end": round(float(w.end), 3), "text": t})
    out = {"words": words, "lines": lines}
    if cache:
        write_json(cache_file, out)
    return apply_fixes(out)


def _fixes() -> dict[str, str]:
    from .common import CONFIG_DIR
    f = CONFIG_DIR / "caption_fixes.json"
    try:
        return {k.lower(): v for k, v in read_json(f).items() if not k.startswith("_")} if f.exists() else {}
    except Exception:  # a typo in the fixes file must not stop a render
        return {}


def apply_fixes(tx: dict) -> dict:
    """Your spelling fixes from config/caption_fixes.json ("chad": "chat", "kai sennat": "Kai Cenat").
    One-word keys fix single words (keeping trailing punctuation); multi-word keys fix lines."""
    fx = _fixes()
    if not fx:
        return tx
    one = {k: v for k, v in fx.items() if " " not in k}
    multi = {k: v for k, v in fx.items() if " " in k}
    src = list(tx.get("words") or [])
    words, i = [], 0
    norm = [w["text"].rstrip(".,!?;:").lower() for w in src]
    while i < len(src):
        hit = None
        for k, v in multi.items():
            parts = k.split()
            if norm[i:i + len(parts)] == parts:
                hit = (len(parts), v)
                break
        if hit:
            n, v = hit
            last = src[i + n - 1]
            tail = last["text"][len(last["text"].rstrip(".,!?;:")):]
            words.append({**src[i], "end": last["end"], "text": v + tail})
            i += n
            continue
        w = src[i]
        core = w["text"].rstrip(".,!?;:")
        rep = one.get(core.lower())
        words.append({**w, "text": rep + w["text"][len(core):]} if rep else w)
        i += 1
    lines = []
    for ln in tx.get("lines") or []:
        t = ln["text"]
        for k, v in {**multi, **one}.items():
            t = re.sub(rf"\b{re.escape(k)}\b", v, t, flags=re.I)
        lines.append({**ln, "text": t})
    return {**tx, "words": words, "lines": lines}


def retime_stragglers(words: list[dict], lines: list[dict], gap: float = 1.5, max_run: int = 2) -> list[dict]:
    """Whisper sometimes pins the first word or two of a sentence seconds before the rest ("MY ...
    mom is kind of homeless"). Inside one Whisper segment a gap that long is almost always a timing
    error, so those 1-2 words move LATER, to just before the words that follow. Never earlier: a
    word is never shown before it's said. Long runs before a gap are real pauses and stay put."""
    out = [dict(w) for w in words]

    def seg(w):
        mid = (w["start"] + w["end"]) / 2
        return next((i for i, ln in enumerate(lines) if ln["start"] - 0.05 <= mid <= ln["end"] + 0.05), None)

    for k in range(len(out) - 1):
        a, b = out[k], out[k + 1]
        if b["start"] - a["end"] <= gap or seg(a) is None or seg(a) != seg(b):
            continue
        j = k
        while j > 0 and out[j]["start"] - out[j - 1]["end"] <= 0.35 and seg(out[j - 1]) == seg(a):
            j -= 1
        if k - j + 1 <= max_run:
            shift = b["start"] - 0.05 - a["end"]
            for w in out[j:k + 1]:
                w["start"], w["end"] = round(w["start"] + shift, 3), round(w["end"] + shift, 3)
    return out


def map_to_timeline(items: list[dict], segments: list[dict], file_offset: float) -> list[dict]:
    """File-time items -> output-timeline items, dropping whatever the edit cut out."""
    out, t_out = [], 0.0
    for seg in segments:
        a, b = seg["src_in"] - file_offset, seg["src_out"] - file_offset
        sp = float(seg.get("speed") or 1.0)
        if not seg.get("replay"):  # the slow-motion replay shows no captions (the words were already said)
            for it in items:
                mid = (it["start"] + it["end"]) / 2
                if a <= mid < b:
                    out.append({**it, "start": t_out + (max(it["start"], a) - a) / sp,
                                "end": t_out + (min(it["end"], b) - a) / sp})
        t_out += (b - a) / sp
    return out


def chunk_words(words: list[dict], max_words: int = 3, max_dur: float = 1.2, max_gap: float = 0.35) -> list[dict]:
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w["end"] - cur[0]["start"] > max_dur or w["start"] - cur[-1]["end"] > max_gap):
            groups.append(cur)
            cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return [{"start": g[0]["start"], "end": max(g[-1]["end"], g[0]["start"] + 0.3),
             "text": " ".join(x["text"] for x in g), "words": g} for g in groups]


def _ass_time(t: float) -> str:
    t = max(0.0, t)
    cs = int(round(t * 100))
    return f"{cs // 360000}:{(cs // 6000) % 60:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"


def _clean(text: str) -> str:
    from .safety import mask
    return mask(text).replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ").strip()


HOLD = 0.6  # s: how long the last caption words stay up into a pause


def _ass_c(hex_rgb: str) -> str:
    h = hex_rgb.lstrip("#")
    return f"&H{h[4:6]}{h[2:4]}{h[0:2]}&".upper()


def build_ass(captions: list[dict], preset: dict, *, hook: str | None = None, hook_until: float | None = 2.5,
              duration: float = 60.0, uppercase: bool = True, font: str | None = None,
              hook_y: int | None = None, cap: dict | None = None, block: dict | None = None) -> str:
    """hook_y: put the context line centred at this height instead of the top (split layout: the seam
    between facecam and gameplay, so it never covers the streamer's face).
    cap (from an edit style): {"family", "size", "y", "mode": "outline" | "karaoke", "highlight": "#RRGGBB"}.
    block (style fallback when Pillow is missing): the context block as an ASS box for the whole clip."""
    from .styles import ass_colour
    font = (cap or {}).get("family") or font or env("CAPTION_FONT", "Arial")
    size = int((cap or {}).get("size", 84))
    ml, mr = preset["left"] + 30, preset["right"] + 30
    lines = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 0",
        "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: Cap,{font},{size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,"
        f"{max(5, size // 12)},2,5,{ml},{mr},0,1",
        f"Style: Hook,{font},62,&H00FFFFFF,&H000000FF,&H00000000,&HB4000000,-1,0,0,0,100,100,0,0,3,14,0,8,{ml},{mr},0,1",
    ]
    if block:  # libass draws BorderStyle 3 boxes in OutlineColour, one per line
        lines.append(f"Style: Block,{block['family']},{block['size']},{ass_colour(block['fg'])},&H000000FF,"
                     f"{ass_colour(block['bg'])},&H00000000,-1,0,0,0,100,100,0,0,3,{max(8, block['size'] // 4)},0,"
                     f"{block['an']},{ml},{mr},0,1")
    lines += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    if block:
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(duration)},Block,,0,0,0,,"
                     f"{{\\an{block['an']}\\pos({block['x']},{block['y']})}}{block['text']}")
    if hook:
        end = duration if hook_until is None else min(hook_until, duration)
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(end)},Hook,,0,0,0,,"
                     + (f"{{\\an5\\pos(540,{hook_y})}}" if hook_y else f"{{\\pos(540,{preset['hook_y']})}}")
                     + _clean(hook))
    y = int((cap or {}).get("y") or preset["caption_y"])
    pop = "\\fscx72\\fscy72\\t(0,90,\\fscx100\\fscy100)" if cap else ""  # styled captions pop in
    karaoke = (cap or {}).get("mode") == "karaoke"
    hl, white = _ass_c((cap or {}).get("highlight", "#FFE600")), "&HFFFFFF&"
    for n, c in enumerate(captions):
        text = _clean(c["text"])
        text = text.upper() if uppercase else text
        if not text:
            continue
        ws = c.get("words") or []
        nxt = captions[n + 1]["start"] if n + 1 < len(captions) else duration
        if not ws:  # captions without word timings (a hand-made list): shown as given
            lines.append(f"Dialogue: 0,{_ass_time(c['start'])},{_ass_time(c['end'])},Cap,,0,0,0,,{{\\pos(540,{y}){pop}}}{text}")
            continue
        # Words appear exactly when they're said; words not said yet are invisible but keep their place
        # (the line doesn't jump), so nothing is given away early. The last words stay up through short
        # pauses (<= HOLD) so captions don't blink off mid-sentence.
        toks = [(_clean(w["text"]).upper() if uppercase else _clean(w["text"])) for w in ws]
        last_end = max(c["end"], ws[-1]["end"])
        for k, w in enumerate(ws):
            a = w["start"]
            b = ws[k + 1]["start"] if k + 1 < len(ws) else max(w["end"], min(nxt, last_end + HOLD))
            if b - a < 0.02:
                continue
            said = toks[:k]
            cur = f"{{\\c{hl}}}{toks[k]}{{\\c{white}}}" if karaoke else toks[k]
            shown = " ".join(said + [cur])
            if k + 1 < len(toks):
                shown += " {\\alpha&HFF&}" + " ".join(toks[k + 1:])
            lines.append(f"Dialogue: 0,{_ass_time(a)},{_ass_time(b)},Cap,,0,0,0,,{{\\pos(540,{y}){pop if k == 0 else ''}}}"
                         f"{shown}")
    return "\n".join(lines) + "\n"
