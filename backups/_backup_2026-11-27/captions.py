"""Transcripts + captions.

faster-whisper (local, free; first run downloads a model) gives word timestamps. Words are
mapped from stream time to the edited timeline, grouped into short punchy chunks, and written
as ASS subtitles (big bold captions + an optional hook banner at the top).
"""
from __future__ import annotations

from pathlib import Path

from .common import ClipperError, env, read_json, write_json

_MODEL = None


def _model():
    global _MODEL
    if _MODEL is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise ClipperError("Captions/transcripts need faster-whisper: pip install -r requirements-optional.txt "
                               "(or set captions to 'none').") from None
        _MODEL = WhisperModel(env("WHISPER_MODEL", "small"), device=env("WHISPER_DEVICE", "cpu"),
                              compute_type=env("WHISPER_COMPUTE", "int8"))
    return _MODEL


def transcribe(path: str | Path, cache: bool = True) -> dict:
    """{'words': [{start,end,text}], 'lines': [{start,end,text}]} in FILE time. Cached next to the file."""
    path = Path(path)
    cache_file = path.with_suffix(path.suffix + ".transcript.json")
    if cache and cache_file.exists():
        return read_json(cache_file)
    # Decode with our own ffmpeg and hand Whisper the samples: faster-whisper's built-in decoder
    # uses PyAV, whose newer releases broke it (open() got an unexpected keyword 'metadata_errors').
    from .media import decode_audio
    audio = decode_audio(path, 16000)
    segments, _info = _model().transcribe(audio, word_timestamps=True, vad_filter=True,
                                          language=env("WHISPER_LANGUAGE") or None)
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
    return out


def map_to_timeline(items: list[dict], segments: list[dict], file_offset: float) -> list[dict]:
    """File-time items -> output-timeline items, dropping whatever the edit cut out."""
    out, t_out = [], 0.0
    for seg in segments:
        a, b = seg["src_in"] - file_offset, seg["src_out"] - file_offset
        for it in items:
            mid = (it["start"] + it["end"]) / 2
            if a <= mid < b:
                out.append({**it, "start": t_out + max(it["start"], a) - a, "end": t_out + min(it["end"], b) - a})
        t_out += b - a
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
             "text": " ".join(x["text"] for x in g)} for g in groups]


def _ass_time(t: float) -> str:
    t = max(0.0, t)
    cs = int(round(t * 100))
    return f"{cs // 360000}:{(cs // 6000) % 60:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"


def _clean(text: str) -> str:
    return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ").strip()


def build_ass(captions: list[dict], preset: dict, *, hook: str | None = None, hook_until: float | None = 2.5,
              duration: float = 60.0, uppercase: bool = True, font: str | None = None) -> str:
    font = font or env("CAPTION_FONT", "Arial")
    ml, mr = preset["left"] + 30, preset["right"] + 30
    lines = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 0",
        "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: Cap,{font},84,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,2,5,{ml},{mr},0,1",
        f"Style: Hook,{font},62,&H00FFFFFF,&H000000FF,&H00000000,&HB4000000,-1,0,0,0,100,100,0,0,3,14,0,8,{ml},{mr},0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if hook:
        end = duration if hook_until is None else min(hook_until, duration)
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(end)},Hook,,0,0,0,,"
                     f"{{\\pos(540,{preset['hook_y']})}}{_clean(hook)}")
    for c in captions:
        text = _clean(c["text"])
        text = text.upper() if uppercase else text
        if text:
            lines.append(f"Dialogue: 0,{_ass_time(c['start'])},{_ass_time(c['end'])},Cap,,0,0,0,,"
                         f"{{\\pos(540,{preset['caption_y']})}}{text}")
    return "\n".join(lines) + "\n"
