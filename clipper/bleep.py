"""Audio bleep: the caption mask hides bad words on screen, this hides them in the sound too.

Every caption word that safety.mask() would star out (the MASK list: soft slurs like the n-word with -a,
"retard") gets its audio muted and a 1 kHz beep laid over it, padded 80 ms each side because Whisper's
word edges are loose. Hard-R slurs never get here: those clips are rejected outright.
Turn off with "bleep": false in config/daily.json.
"""
from __future__ import annotations

PAD = 0.08


def bad_spans(events: list[dict], total: float) -> list[tuple[float, float]]:
    from .safety import mask
    spans = []
    for e in events or []:
        for w in e.get("words") or []:
            t = str(w.get("text") or "")
            if t and mask(t) != t:
                a, b = max(0.0, float(w["start"]) - PAD), min(total, float(w["end"]) + PAD)
                if b > a:
                    spans.append((a, b))
    spans.sort()
    merged: list[list[float]] = []
    for a, b in spans:
        if merged and a <= merged[-1][1] + 0.05:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [(a, b) for a, b in merged]


def bleep_graph(events: list[dict], total: float, a_in: str, a_out: str) -> tuple[str, int]:
    """-> (filter-graph fragment a_in -> a_out, number of beeps). ('', 0) when there's nothing to beep."""
    spans = bad_spans(events, total)
    if not spans:
        return "", 0
    on = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in spans)
    frag = (f"{a_in}volume=volume=0:enable='{on}',aresample=48000,aformat=channel_layouts=stereo[bl_m];"
            f"aevalsrc='0.22*sin(2*PI*1000*t)*gt({on},0)':s=48000:d={total:.3f},"
            f"aformat=channel_layouts=stereo[bl_b];"
            f"[bl_m][bl_b]amix=inputs=2:duration=first:normalize=0{a_out}")
    return frag, len(spans)
