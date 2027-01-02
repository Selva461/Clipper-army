"""Gives every line of a Reel the time to finish. Run it on an episode whose scene and voices are ready; it rewrites the cue file. No AI calls.

    python pace.py newyear_ecr_sparks            retime: natural speech, a pause after every line, no shot too short to see
    python pace.py newyear_ecr_sparks --show     only print the lines and the pauses

A scene keeps its own times. Where a shot needs longer, its clock runs slower, and `pace` in the cue file says how: pairs of [film time, scene time].
main.js and every time in the cue file follow. Falls, throws and hits must keep their real speed: list them as `quick` in the cue file, [from, to] in scene time.
"""
import argparse
import json
import re
from pathlib import Path

import sfx
import voices

HERE = Path(__file__).resolve().parent
AFTER, LAST, BETWEEN, SHOT, SLOWEST = 0.45, 0.7, 0.3, 1.5, 1.9       # silence before a cut, before the end, between two lines; shortest shot; most a shot's clock slows down
TAIL = 0.5                                                           # a cut may fall inside a line, but not into its last half second
NEAR = 0.15                                                          # a line this close to a cut belongs to the other side of it
MAP_TRIP = {True: 2.02, False: 1.5}                                  # lengthOf() in web/mapzoom.js


def along(pairs, t, back=False):
    """Film time to scene time, or with `back` the other way, along straight pieces."""
    pairs = [p[::-1] for p in pairs] if back else pairs
    for (a, b), (c, d) in zip(pairs, pairs[1:]):
        if t <= c or (c, d) == tuple(pairs[-1]):
            return b + (t - a) * (d - b) / (c - a)
    raise ValueError("a pace needs two points")


def shots(name, end):
    """Where the pictures change, in scene time with the map trip, and the trip itself."""
    js = (HERE / "web" / f"{name}.js").read_text(encoding="utf-8")
    cuts, trip = [float(c) for c in re.search(r"CUTS = \[(.*?)\]", js)[1].split(",")], re.search(r"MAP = \{ at: ([\d.]+)[^}]*\}", js)
    if not trip:
        return [0, *cuts, end], None
    at, long = float(trip[1]), MAP_TRIP["back: true" in trip[0]]
    return [0, *sorted([c if c <= at else c + long for c in cuts] + [at + long]), end], (at, at + long)


def moved(ep, to):
    """Every time in the cue file through `to`; lines keep their length."""
    for kind in ("captions", "beds"):
        for c in ep[kind]:
            c["start"], c["end"] = to(c["start"]), to(c["end"])
    for c in ep["sfx"] + ep["extra_sfx"]:
        c["time"] = to(c["time"])
    ep["preview_timestamps"] = [to(t) for t in ep["preview_timestamps"]]


def plan(edges, trip, quick, lines):
    """How much longer each shot lasts, and where the lines start. `lines`: (start and end in scene time, length), in order."""
    fixed = [*quick, *([trip] if trip else [])]
    def points(slow):
        out = [(0.0, 0.0)]
        for a, b, k in zip(edges, edges[1:], slow):
            marks = sorted({a, b, *(min(max(m, a), b) for q in fixed for m in q)})
            for c, d in zip(marks, marks[1:]):
                hold = any(q[0] <= c and d <= q[1] for q in fixed)
                out.append((out[-1][0] + (d - c) * (1 if hold else k), d))
        return out
    loose = [b - a - sum(max(0, min(b, q[1]) - max(a, q[0])) for q in fixed) for a, b in zip(edges, edges[1:])]
    slow = [max(1.0, 1 + (SHOT - (b - a)) / free) if free > 0.2 and b - a < SHOT else 1.0 for a, b, free in zip(edges, edges[1:], loose)]
    for _ in range(4000):
        pairs, starts, before, short = points(slow), [], -1.0, None
        film = lambda t: along(pairs, t, back=True)  # noqa: E731
        for start, end, length in lines:
            cut = next((c for c in edges[1:-1] if start < c <= start + NEAR), None)
            at = max(film(cut) + 0.1 if cut else film(start), before + BETWEEN)
            own = next(i for i, e in enumerate(edges) if i and (e >= end - NEAR or i == len(edges) - 1))                                # the cut that was made for this line
            until = next((i for i, e in enumerate(edges[:own]) if i and at + length - TAIL <= film(e) < at + length + AFTER - 1e-3 and e > start + NEAR), own)      # or an earlier one that would bite its end
            lack = at + length + (LAST if until == len(edges) - 1 else AFTER) - film(edges[until])
            starts.append(at)
            before = at + length
            if lack > 1e-3 and not short:
                first = next(i for i, e in enumerate(edges[1:]) if (cut or start) < e)
                short = [i for i in range(first, until) if loose[i] > 0.2 and slow[i] < SLOWEST] or [i for i in range(until) if i >= first - 1 and loose[i] > 0.2], lack
        if not short:
            return [[round(a, 3), round(b, 3)] for a, b in pairs], starts
        where, lack = short
        if not where:
            raise RuntimeError("a line has no shot that may last longer: shorten a `quick` stretch")
        for i in where:
            slow[i] += max(lack / 3, 2e-3) / sum(loose[k] for k in where)
    raise RuntimeError("no timing found")


def retime(name):
    f = HERE / "cues" / f"{name}.json"
    ep = json.loads(f.read_text(encoding="utf-8"))
    if "pace" in ep:                                                 # back to the scene's own times first, so a second run starts from the same place
        old, scene = ep["pace"], lambda t: along(ep["pace"], t)
        moved(ep, scene)
        for v in ep["voices"]:
            v["start"], v["end"] = scene(v["start"]), scene(v["end"])
        ep["duration_sec"] = round(old[-1][1], 3)
    edges, trip = shots(name, ep["duration_sec"])
    order = sorted(ep["voices"], key=lambda v: v["start"])
    lengths = [voices.taken_length(v["take"], v.get("breath", voices.BREATH)) for v in order]
    pairs, starts = plan(edges, trip, ep.get("quick", []), [(v["start"], min(v["end"], v["start"] + n), n) for v, n in zip(order, lengths)])
    film = lambda t: round(along(pairs, t, back=True), 2)            # noqa: E731
    moved(ep, film)
    for v, at, n in zip(order, starts, lengths):
        v["start"], v["end"] = round(at, 2), round(at + n + 0.02, 2)
    ep["duration_sec"] = round(round(pairs[-1][0] * ep["fps"] + 0.49) / ep["fps"], 3)
    pairs[-1][0] = ep["duration_sec"]
    caps = sorted(ep["captions"], key=lambda c: c["start"])
    for c, after in zip(caps, [*caps[1:], dict(start=ep["duration_sec"])]):        # long enough to read
        c["end"] = round(min(max(c["end"], c["start"] + 0.9 + 0.055 * len(c["text"])), max(after["start"], c["end"]), ep["duration_sec"]), 2)
    ep["pace"] = pairs
    f.write_text(json.dumps(ep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def report(name):
    """For every line: (line, how much faster than natural, the silence between its end and the next change of picture)."""
    ep = json.loads((HERE / "cues" / f"{name}.json").read_text(encoding="utf-8"))
    pairs = ep.get("pace", [[0, 0], [ep["duration_sec"], ep["duration_sec"]]])
    cuts = [along(pairs, c, back=True) for c in shots(name, pairs[-1][1])[0][1:]]
    out = []
    for v, x in voices.spoken(name):
        end = v["start"] + len(x) / sfx.SR
        out.append((v, voices.taken_length(v["take"], v.get("breath", voices.BREATH)) / (len(x) / sfx.SR), next((c for c in cuts if c > end - 0.02), cuts[-1]) - end))
    return ep, cuts, out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", nargs="+")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    for name in a.episode:
        if not a.show:
            retime(name)
            voices.spoken.cache_clear()
        ep, cuts, said = report(name)
        print(f"{name}: {ep['duration_sec']} s, cuts {[round(c, 2) for c in cuts]}")
        p = ep.get("pace", [])
        print("  clock:", " ".join(f"{c:.1f}:{(d - b) / (c - a):.2f}" for (a, b), (c, d) in zip(p, p[1:])))
        for v, fast, pause in said:
            print(f"  {v['start']:5.2f}-{v['end']:5.2f} {v['who']:9} x{fast:.2f} pause {pause:.2f}  {v['text']}")
