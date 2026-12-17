"""Satisfying close-up backgrounds from Pixabay (free key in .env; Pixabay licence allows monetised use, no credit
needed). Every video gets its own montage that cuts to a new clip every 2-3 s, like the winning story Shorts.
  python v2/bgsat.py fetch [per_query]   download + convert clips into v2/bg_sat (once; skips ones it has)
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import requests

from core import dur, run
from clipper.common import require_env

V2 = Path(__file__).parent
DIR = V2 / "bg_sat"
QUERIES = ["cake decorating", "soap cutting", "kinetic sand", "slime", "pottery wheel", "chocolate pouring",
           "pressure washing", "cooking pan", "icing cake", "paint mixing", "honey pouring", "factory machine",
           "wood turning lathe", "candle making", "pizza dough", "frosting"]


def fetch(per_query: int = 6) -> int:
    DIR.mkdir(exist_ok=True)
    key, got = require_env("PIXABAY_API_KEY", "free key from pixabay.com/api/docs"), 0
    for q in QUERIES:
        r = requests.get("https://pixabay.com/api/videos/", params={"key": key, "q": q, "per_page": 20,
                                                                    "safesearch": "true"}, timeout=30)
        r.raise_for_status()
        for h in [h for h in r.json().get("hits", []) if h["duration"] >= 6][:per_query]:
            out = DIR / f"{h['id']}.mp4"
            if out.exists():
                continue
            v = h["videos"].get("large") or h["videos"]["medium"]
            if not v.get("url"):
                v = h["videos"]["medium"]
            raw = DIR / f"{h['id']}.raw.mp4"
            raw.write_bytes(requests.get(v["url"], timeout=120).content)
            try:
                run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-an", "-t", "30", "-vf",
                     "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30",
                     "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21", "-b:v", "0", out])
                got += 1
            except RuntimeError as e:  # one broken download must not stop the rest
                out.unlink(missing_ok=True)
                print(f"  skip {h['id']}: {str(e)[:120]}")
            finally:
                raw.unlink(missing_ok=True)
        print(f"  {q}: {len(list(DIR.glob('*.mp4')))} clips so far")
    return got


def montage(seconds: float, out: Path) -> Path:
    """A new clip every 2-3 s, never the same clip twice in a row, at least `seconds` long."""
    clips = [(p, dur(p)) for p in sorted(DIR.glob("*.mp4")) if not p.name.endswith(".raw.mp4")]
    if len(clips) < 5:
        raise RuntimeError("too few satisfying clips: run `python v2/bgsat.py fetch` first")
    lines, t, last = [], 0.0, None
    while t < seconds + 1:
        p, d = random.choice([c for c in clips if c[0] != last])
        seg = random.uniform(2.0, 3.0)
        at = random.uniform(0, max(0.0, d - seg - 0.1))
        lines.append(f"file '{p.as_posix()}'\ninpoint {at:.2f}\noutpoint {at + seg:.2f}\n")
        t, last = t + seg, p
    lst = out.with_suffix(".txt")
    lst.write_text("".join(lines), encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-an", "-vf", "fps=30",
         "-c:v", "h264_nvenc", "-preset", "p1", "-b:v", "8M", out])
    lst.unlink()
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["fetch"]:
        print(f"  {fetch(int(sys.argv[2]) if len(sys.argv) > 2 else 6)} new clips")
