"""YouTube 59 s cap. Since Oct 2024 Shorts can be 3 min, but a Short over 60 s with ANY Content ID
claim is blocked worldwide. Stream clips get claims (game music, background songs), so YouTube cuts stay
<= 59 s unless you set "youtube_max_s" higher in config/daily.json. Instagram keeps the full cut.

30 Nov: the same cap also holds each platform to its own length (Instagram 30 s, YouTube 45 s; see
daily.plat_len). The 1 s cold-open flash at the start is kept: it is the opening, not a replay.

Order of cuts: drop the slow-mo replay first, then trim the lead-in (never past the stakes beat minus
0.3 s), then trim the tail (never closer than 1.5 s after the reaction starts).
"""
from __future__ import annotations

from .common import parse_tc


def _len(s: dict) -> float:
    return (parse_tc(s["src_out"]) - parse_tc(s["src_in"])) / float(s.get("speed") or 1.0)


def cap(edl: dict, max_s: float) -> list[str]:
    segs = edl.get("segments") or []
    total = sum(_len(s) for s in segs)
    notes: list[str] = []
    if total <= max_s or not segs:
        return notes
    if any(s.get("replay") and not s.get("flash") for s in segs):
        edl["segments"] = segs = [s for s in segs if not s.get("replay") or s.get("flash")]
        notes.append(f"length cap {max_s:.0f}s: dropped the replay")
        total = sum(_len(s) for s in segs)
    beats = {b.get("role"): parse_tc(b["t"]) for b in edl.get("beats") or [] if b.get("t") is not None}
    over = total - max_s
    if over > 0:
        first = next((s for s in segs if not s.get("flash")), segs[0])
        a = parse_tc(first["src_in"])
        floor = beats.get("stakes", beats.get("hook", a)) - 0.3
        limit = min(parse_tc(first["src_out"]) - 1.0, max(a, floor))
        cut = min(over * float(first.get("speed") or 1.0), max(0.0, limit - a))
        if cut > 0.05:
            first["src_in"] = round(a + cut, 3)
            over -= cut / float(first.get("speed") or 1.0)
            notes.append(f"length cap {max_s:.0f}s: trimmed {cut:.1f}s of lead-in")
    if over > 0:
        last = segs[-1]
        b = parse_tc(last["src_out"])
        keep_to = beats.get("reaction", beats.get("payoff", b)) + 1.5
        cut = min(over * float(last.get("speed") or 1.0), max(0.0, b - max(keep_to, parse_tc(last["src_in"]) + 1.0)))
        if cut > 0.05:
            last["src_out"] = round(b - cut, 3)
            over -= cut / float(last.get("speed") or 1.0)
            notes.append(f"length cap {max_s:.0f}s: trimmed {cut:.1f}s of tail")
    if over > 0.05:
        notes.append(f"length cap {max_s:.0f}s: still {over:.1f}s over (the story needs it); "
                     "posting as a long Short, so expect a block if it gets a claim")
        edl["_over_cap"] = round(over, 1)
    return notes
