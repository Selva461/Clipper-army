"""Shared v2 pieces: voice, word timings, captions, final burn. Runs on the old app's .venv (read-only reuse)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

V2 = Path(__file__).resolve().parent
ROOT = V2.parent
sys.path.insert(0, str(ROOT))
if sys.stdout is not None:  # None under pythonw.exe (the scheduled task has no console)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # clip titles carry emoji; the Windows console is cp1252
from clipper.common import load_env  # noqa: E402

load_env()
from clipper import safety  # noqa: E402  (pure functions only: no writes into the old app's data)
from clipper.bleep import bleep_graph  # noqa: E402

DATA, WORK, FONTS = V2 / "data", V2 / "work", ROOT / "clipper" / "fonts"
DATA.mkdir(exist_ok=True)
WORK.mkdir(exist_ok=True)
W, H, FPS = 1080, 1920, 30


def run(cmd: list, cwd=None) -> str:
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:  # the exit code says why when the tool prints nothing (e.g. Windows couldn't start it)
        raise RuntimeError(f"{Path(str(cmd[0])).name} failed (exit {p.returncode & 0xFFFFFFFF:#x}): {p.stderr[-1500:]}")
    return p.stdout


# a writer's markdown label left in a title or description ("**Title:** ...", "Description:"), as fastcraft.LABEL
LABEL = re.compile(r"^(\s*)[*_]*\s*(?:title|description|hook|script|narration)\s*[*_]*\s*:\s*[*_]*\s*|\*\*", re.I | re.M)


def unlabel(s: str) -> str:
    return LABEL.sub(r"\1", s).strip()


def dur(path) -> float:
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())


def tts(text: str | list[dict], out: Path, voice: str = "am_puck", speed: float = 1.12) -> float:
    """text, or [{"text", "mood"}] lines so the voice changes pace and loudness with the mood."""
    data = text if isinstance(text, str) else json.dumps(text)
    subprocess.run([V2 / ".venv/Scripts/python.exe", V2 / "tts.py", voice, str(speed), out],
                   input=data.encode("utf-8"), check=True, capture_output=True)
    return dur(out)


def retime(folder: Path, tempo: float) -> float:
    """vo.wav -> faster vo.wav (pitch kept) and vo.json's line spans scaled to match (27 Dec: the story channels'
    "tempo" setting, for a faster, higher-rhythm read). Same idea as v3.speed_up, which v3 keeps using."""
    if abs(tempo - 1.0) < 1e-3:
        return dur(folder / "vo.wav")
    raw = folder / "vo_slow.wav"
    (folder / "vo.wav").replace(raw)
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", f"atempo={tempo:.4f}", folder / "vo.wav"])
    raw.unlink(missing_ok=True)
    spans = json.loads((folder / "vo.json").read_text(encoding="utf-8"))
    (folder / "vo.json").write_text(json.dumps([{k: round(v / tempo, 3) for k, v in sp.items()} for sp in spans]),
                                    encoding="utf-8")
    return dur(folder / "vo.wav")


def tts_start(jobs: list[dict]) -> subprocess.Popen:
    """Many voice-overs with one model load, in the background: jobs = [{"voice", "speed", "out", "lines"}]
    (+ optional "style": "punchy" and "pause", see tts.py).
    Each out.wav is followed by out.json (line spans) the moment it is done."""
    import tempfile
    jobs = [dict(j, out=str(j["out"])) for j in jobs]
    # stderr goes to a file, not a pipe: callers wait() before reading it, and a voice run that printed more than
    # the pipe holds (~64 KB of warnings) would block forever, holding the tick's lease for hours (26 Dec)
    err = tempfile.TemporaryFile()
    p = subprocess.Popen([str(V2 / ".venv/Scripts/python.exe"), str(V2 / "tts.py"), "batch"],
                         stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err)
    p.stderr = _Rewound(err)  # proc.stderr.read() still gives what it printed
    p.stdin.write(json.dumps({"jobs": jobs}).encode("utf-8"))
    p.stdin.close()
    return p


class _Rewound:
    """A file the child wrote to, read from the start (what proc.stderr.read() returned with a pipe)."""

    def __init__(self, f):
        self.f = f

    def read(self, *a) -> bytes:
        self.f.seek(0)
        return self.f.read(*a)

    def close(self) -> None:
        self.f.close()


def line_words(lines: list[dict], spans: list[dict]) -> list[dict]:
    """Word timings without Whisper: each line's known speech span is shared out by word length."""
    out = []
    for ln, sp in zip(lines, spans):
        toks = ln["text"].split()
        if not toks:
            continue
        weights = [len(re.sub(r"\W", "", t)) + 1.5 for t in toks]  # +1.5: short words still take time
        step, t = (sp["end"] - sp["start"]) / sum(weights), sp["start"]
        for tok, wt in zip(toks, weights):
            out.append({"start": round(t, 3), "end": round(t + step * wt, 3), "text": tok})
            t += step * wt
    return sentence_case(out)


def words(path: Path, prompt: str | None = None, script: str | None = None) -> list[dict]:
    """Word timings via the old app's Whisper wrapper; the cache file lands next to `path` (inside v2).
    script: the text we know was spoken (our voice-over), used as the caption text when the word counts match."""
    from clipper.captions import transcribe
    ws = transcribe(path, prompt=prompt)["words"]
    toks = (script or "").split()
    if toks and len(toks) == len(ws):
        ws = [dict(w, text=t) for w, t in zip(ws, toks)]
    return sentence_case(ws)


def sentence_case(ws: list[dict]) -> list[dict]:
    """Whisper often hands back all-lowercase stream speech: capitalise 'I' and each sentence start."""
    out, start = [], True
    for w in ws:
        t = w["text"]
        if re.fullmatch(r"i('m|'ll|'ve|'d)?[.,!?]*", t, re.I):
            t = "I" + t[1:]
        elif start and t[:1].islower():
            t = t[0].upper() + t[1:]
        start = bool(re.search(r"[.!?]$", t))
        out.append(dict(w, text=t))
    return out


class QuotaSpent(RuntimeError):
    """Every model's free daily quota is used up: stop for today, because retrying only burns time."""


_SPENT: set[str] = set()  # providers whose daily quota ran out during this run
MINUTE_WAIT_S, MINUTE_WAITS = 65, 3  # per-minute limits (Groq free: 10 requests / 8,000 tokens a minute) refill in 60 s


def limit_kind(err: str) -> str | None:
    """'day' for a spent daily quota, 'minute' for a per-minute rate limit, None for any other error.
    A 429 that names neither (Gemini's short "exceeded your current quota") counts as per-minute: the caller waits a
    bounded number of times and then stops."""
    low = err.lower()
    if not ("429" in low or "quota" in low or "rate limit" in low):
        return None
    flat = low.replace(" ", "")
    return "day" if any(k in flat for k in ("perday", "(rpd)", "(tpd)", "daily")) else "minute"


def llm(system: str, text: str, images: list[Path] = (), max_tokens: int = 3000, raw: bool = False):
    """Gemini/Groq free tier through the old app's raw call (no usage/cache files written).
    Each call logs provider, model, finish reason and size to stderr. A reply cut off by its token cap counts as a
    failure and the next provider is tried. Gemini thinks at "low" with 3x the budget, because its thinking counts
    toward the cap (17 Dec: medium thinking left ~700 characters of a 4,500-token story).
    Rate limits: a provider out of daily quota is skipped for the rest of the run, QuotaSpent is raised when all are,
    and when only per-minute limits block, the call waits 65 s and tries again (at most 3 times)."""
    from clipper import llm as L
    blocks = [{"type": "text", "text": text}] + [L.image_block(p) for p in images]
    last = None
    order = L.providers()
    if not images:  # text only: Groq answers in ~2 s; Gemini was hanging ~200 s on HTTP 503 retries (15 Dec)
        order = sorted(order, key=lambda p: p != "groq")
    for wait in range(MINUTE_WAITS + 1):
        minute = False
        for p in [p for p in order if p not in _SPENT]:
            try:
                gem = p == "gemini"
                out = L._call(p, system, blocks if gem else blocks[:1], max_tokens * 3 if gem else max_tokens, None,
                              thinking="low" if gem else None)
                info = dict(L.LAST)
                print(f"  llm: {p} {info.get('model')} finish={info.get('finish')} chars={len(out)} "
                      f"out_tokens={info.get('out_tokens')} thought_tokens={info.get('thought_tokens')}", file=sys.stderr)
                if str(info.get("finish")).upper() in ("MAX_TOKENS", "LENGTH"):
                    raise RuntimeError(f"{p} reply cut off at its token cap ({len(out)} characters)")
                return out if raw else L.parse_json(out)  # raw: plain text, for storycraft's llm(prompt) -> str
            except Exception as e:  # next provider
                kind = limit_kind(str(e))
                print(f"  llm: {p} failed ({kind or 'error'} limit): {str(e)[:2000]}" if kind else
                      f"  llm: {p} failed: {str(e)[:2000]}", file=sys.stderr)
                if kind == "day":
                    _SPENT.add(p)
                minute |= kind == "minute"
                last = e
        if all(p in _SPENT for p in order):
            raise QuotaSpent(f"daily free quota used up on {', '.join(order)}: {last}")
        if not minute or wait == MINUTE_WAITS:
            break
        print(f"  llm: per-minute limit, waiting {MINUTE_WAIT_S} s ({wait + 1}/{MINUTE_WAITS})", file=sys.stderr)
        time.sleep(MINUTE_WAIT_S)
    raise RuntimeError(f"no LLM answered: {last}")


# ------------------------------------------------------------------ captions
def _ass_time(t: float) -> str:
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def _clean(w: str) -> str:
    return safety.mask(re.sub(r"^[\"'(]+|[\"'),.;:]+$", "", w.strip()))


def chunks(ws: list[dict], n: int = 3) -> list[list[dict]]:
    out, cur = [], []
    for w in ws:
        if cur and (len(cur) >= n or w["start"] - cur[-1]["end"] > 0.35 or re.search(r"[.!?,]$", cur[-1]["text"])):
            out.append(cur)
            cur = []
        cur.append(w)
    return out + ([cur] if cur else [])


def ass(events: list[dict], out: Path) -> Path:
    """events: {"kind": "words", "words": [...], "y": int, "color": "&H..&"} | {"kind": "slam", "text", "start", "end", "y"}"""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Montserrat Black,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,7,3,5,40,40,0,1
Style: Slam,Archivo Black,118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,9,4,5,50,50,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for e in events:
        if e["kind"] == "slam":
            txt = e["text"].replace("\n", "\\N")
            lines.append(f"Dialogue: 2,{_ass_time(e['start'])},{_ass_time(e['end'])},Slam,,0,0,0,,"
                         f"{{\\pos({W // 2},{e['y']})\\fscx260\\fscy260\\alpha&HFF&\\t(0,140,\\fscx92\\fscy92\\alpha&H00&)"
                         f"\\t(140,230,\\fscx100\\fscy100)}}{txt}")
            continue
        hi = e.get("color", "&H0000FFFF&")
        fs = f"\\fs{e['fs']}" if e.get("fs") else ""
        for ch in chunks(e["words"], e.get("n", 3)):
            toks = [_clean(w["text"]) for w in ch]
            for i, w in enumerate(ch):
                a = w["start"]
                b = ch[i + 1]["start"] if i + 1 < len(ch) else max(w["end"], a + 0.2)
                pop = "\\fscx82\\fscy82\\t(0,90,\\fscx100\\fscy100)" if i == 0 else ""
                txt = " ".join(f"{{\\c{hi}}}{t}{{\\c&H00FFFFFF&}}" if j == i else t for j, t in enumerate(toks))
                lines.append(f"Dialogue: 1,{_ass_time(a)},{_ass_time(b)},Cap,,0,0,0,,{{\\pos({W // 2},{e['y']}){fs}{pop}}}{txt}")
    out.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    return out


def burn(video: Path, subs: Path, out: Path, bleep_words: list[dict] = ()) -> Path:
    """Captions on, soft slurs beeped, loudness normalised. Runs in the subs folder so the ass path needs no escaping."""
    total = dur(video)
    frag, _ = bleep_graph([{"words": list(bleep_words)}], total, "[0:a]", "[ab]")
    af = (frag + ";[ab]" if frag else "[0:a]") + "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]"
    fonts = FONTS.as_posix().replace(":", "\\:")
    run(["ffmpeg", "-y", "-v", "error", "-i", video.resolve(), "-filter_complex",
         f"[0:v]ass={subs.name}:fontsdir='{fonts}'[v];{af}", "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", out.resolve()], cwd=subs.parent)
    return out


def load(name: str, default):
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def save(name: str, obj) -> None:
    (DATA / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")
