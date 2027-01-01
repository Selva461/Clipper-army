"""Gives an episode more time: every line is said at its own speed and to its end, then there is a short pause, then the cut.

    python pace.py clean_room gym_day4        rewrites cues/<episode>.json; `pace` in it tells web/main.js how film time runs through the scene

A scene keeps the times it was written with. Shots that are too short for their lines are stretched, and voices, captions, sounds and music move along.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf

import voices

HERE = Path(__file__).resolve().parent
PAUSE, BETWEEN, LAST, LEAD = 0.45, 0.4, 1.3, 0.12      # after a line before the cut, between two lines, after the last line, a line behind its cut
FPS, MAP_LENGTH = 30, 1.5


def cuts_of(name):
    js = (HERE / "web" / f"{name}.js").read_text(encoding="utf-8")
    cuts = [float(c) for c in re.search(r"CUTS = \[(.*?)\]", js)[1].split(",")]
    trip = re.search(r"MAP = \{ at: ([\d.]+)", js)
    at = float(trip[1]) if trip else None
    return [x for c in cuts for x in ((c, c + MAP_LENGTH) if c == at else (c + MAP_LENGTH,) if trip and c > at else (c,))], at


def natural(name, line):
    """How long the line takes at the speed at which it was recorded."""
    wav, sr = sf.read(voices.reading(name, line["who"]), dtype="float32")
    return len(voices.taken(wav, line["take"], sr)) / sr


def frame(t, up=False):
    return (np.ceil(t * FPS - 1e-6) if up else round(t * FPS)) / FPS


def plan(old_end, cuts, trip, lines):
    """New edges of the shots and new places of the lines. `lines`: (start, end, natural length) in the old times."""
    edges, film, said, free, i = [0.0, *cuts, old_end], [0.0], [], 0.0, 0
    for a, b in zip(edges, edges[1:]):
        here, old = film[-1], b - a
        end = here + (old if a == trip or old >= 1.6 else min(1.6, old * 1.5))
        if said and lines[i - 1][1] > a + 0.35 and lines[i - 1][1] <= b + 0.35:      # a line that came over the cut ends in this shot
            end = max(end, said[-1][1] + PAUSE)
        while i < len(lines) and lines[i][0] < b - 0.35:
            s, e, length = lines[i]
            start = max(here + max(s - a, LEAD if a else 0.0), free)
            said.append((start, start + length))
            free, i = start + length + BETWEEN, i + 1
            end = max(end, start + length + PAUSE if e <= b + 0.35 else start + length * (b - s) / (e - s))
        film.append(frame(end, up=True))
    film[-1] = max(film[-1], frame(said[-1][1] + LAST, up=True))
    return edges, film, said


def repace(name):
    path = HERE / "cues" / f"{name}.json"
    ep = json.loads(path.read_text(encoding="utf-8"))
    if "pace" in ep:
        raise SystemExit(f"{name} has its pace already; take the cue file from before it out of git first")
    cuts, trip = cuts_of(name)
    edges, film, said = plan(ep["duration_sec"], cuts, trip, [(v["start"], v["end"], natural(name, v)) for v in ep["voices"]])
    now = lambda t: round(float(np.interp(t, edges, film)), 3)
    for v, (a, b) in zip(ep["voices"], said):
        v["start"], v["end"] = round(a, 3), round(b + 0.005, 3)
    for c in ep["captions"]:
        c["start"], c["end"] = now(c["start"]), now(c["end"])
    for c, later in zip(ep["captions"], [*ep["captions"][1:], None]):
        need = 0.8 + 0.33 * len(c["text"].split())
        c["end"] = round(min(max(c["end"], c["start"] + need), later["start"] - 0.03 if later else film[-1]), 3)
    for s in ep["sfx"] + ep["extra_sfx"]:
        s["time"] = now(s["time"])
    for b in ep["beds"]:
        b["start"], b["end"] = now(b["start"]), now(b["end"])
    ep["preview_timestamps"] = [round(now(t), 2) for t in ep["preview_timestamps"]]
    ep["duration_sec"] = round(film[-1], 4)
    ep["pace"] = [[round(f, 4), round(e, 4)] for f, e in zip(film, edges)]
    path.write_text(json.dumps(ep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return ep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", nargs="+")
    for each in ap.parse_args().episode:
        done = repace(each)
        print(each, f"{done['duration_sec']:.1f} s", " ".join(f"{(b[0] - a[0]) / (b[1] - a[1]):.2f}" for a, b in zip(done["pace"], done["pace"][1:])))
