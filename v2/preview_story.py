"""Before/after preview of the 27 Dec story upgrade (punchy voice + one continuous background), from a real story.
Nothing is posted and no channel folder is touched: everything lands in v2/work/_preview_27dec/.
  python v2/preview_story.py [story folder]
Default story: the newest Peak Stream single (work/stories_b/<n>/meta.json). Makes, for Peak Stream (b) and
ChatClipIt (c):
  <ch>_before.mp4   old voices, old soft moods, old background setting (the random clip from the channel's folder)
  <ch>_after.mp4    the channel's voice (Bella), "clean" style, ONE continuous background from bg_long (real
                    Pixabay smoothie/cooking footage): the test Short to show Avles before anything new is posted
  b_part1.mp4, b_part2.mp4   the story cut in two like a series: part 2 carries on the same background footage
Needs bg_long filled first: python v2/bgone.py fetch smoothie 12 ; python v2/bgone.py fetch cooking 12
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import time
from pathlib import Path

from core import WORK, dur, retime, tts_start
from story import CH, MIN_SINGLE_S, render

OUT = WORK / "_preview_27dec"


def lines_of(folder: Path) -> tuple[str, list[dict]]:
    """story.json lines (v3) if there are any, else meta.json's story text split into sentences with a mood guessed
    from the punctuation (the singles don't keep their moods)."""
    sj = folder / "story.json"
    if sj.exists():
        s = json.loads(sj.read_text(encoding="utf-8"))
        if s.get("lines"):
            return s["title"], s["lines"]
    m = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", m["story"]) if x.strip()]
    mood = lambda t: "excited" if t.endswith("!") else "curious" if t.endswith("?") else (  # noqa: E731
        "suspense" if "..." in t or "…" in t else "calm")
    return m["title"], [{"text": t, "mood": mood(t)} for t in sents]


def voice_all(jobs: list[dict]) -> None:
    for j in jobs:
        Path(j["out"]).with_suffix(".json").unlink(missing_ok=True)
    p = tts_start(jobs)
    if p.wait():
        raise RuntimeError(p.stderr.read().decode(errors="replace")[-800:])


def main(src: Path | None) -> None:
    if src is None:
        src = max((WORK / "stories_b").glob("[0-9][0-9][0-9]"), key=lambda p: int(p.name))
    title, lines = lines_of(src)
    print(f"  story: {src} ({len(lines)} lines) {title}")
    if OUT.exists():
        shutil.rmtree(OUT)
    plan = []
    for ch in ("b", "c"):
        c = CH[ch]
        old = dict(c, voices=c["voices_old"], voice_style="old", tempo=1.0, bg_mode="clip")
        old.pop("voice", None)  # the old setup had no single channel voice
        old.pop("music", None)  # and no music
        for tag, cc in (("before", old), ("after", c)):
            f = OUT / f"{ch}_{tag}"
            f.mkdir(parents=True)
            plan.append((ch, tag, cc, f, lines))
    half = len(lines) // 2  # a two-part "series" for b, to see the background carry on
    for k, part in enumerate((lines[:half], lines[half:]), 1):
        f = OUT / f"b_part{k}"
        f.mkdir(parents=True)
        plan.append(("b", f"part{k}", CH["b"], f, part))
    from story import speed_of
    vo = lambda ch, cc: cc.get("voice") or cc["voices"]["f" if ch == "c" else "m"]  # noqa: E731
    voice_all([{"voice": vo(ch, cc), "speed": speed_of(vo(ch, cc)) if cc.get("voice_style") == "clean" else 1.1, "out": f / "vo.wav", "lines": ls,
                "style": cc.get("voice_style", "old")} for _, _, cc, f, ls in plan])
    t0, offset = time.perf_counter(), 0.0
    for ch, tag, cc, f, ls in plan:  # b speaks with its male voice, c with its female host voice (the whisper)
        if tag.startswith("part"):
            d = retime(f, cc.get("tempo", 1.0))
            render(cc, f, {"title": f"Part {tag[-1]}: {title}", "lines": ls}, "Part 2\non my page" if tag == "part1"
                   else None, bg_series="_preview_27dec/b", bg_offset=offset, bg_need=d * 2.3)
            offset += d + 0.6
        else:
            retime(f, max(1.0, min(cc.get("tempo", 1.0), dur(f / "vo.wav") / MIN_SINGLE_S)))
            render(cc, f, {"title": title, "lines": ls})
        out = OUT / f"{ch}_{tag}.mp4" if not tag.startswith("part") else OUT / f"b_{tag}.mp4"
        (f / "final.mp4").replace(out)
        print(f"  {out.name}: {dur(out):.1f} s")
    print(f"  done in {time.perf_counter() - t0:.0f} s -> {OUT}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
