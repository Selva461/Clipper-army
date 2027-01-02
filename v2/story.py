"""Story channel: short original first-person stories (written fresh, never copied), told by the Kokoro voice
over free-to-use parkour gameplay, with a title card and big word-by-word captions.
  python v2/story.py a|b [n]     -> v2/work/stories[_b]/<n>/final.mp4  (n videos from one script call)
"""
from __future__ import annotations

import json
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core import FONTS, V2, WORK, ass, dur, line_words, llm, load, run, safety, save, tts_start

KINDS = ["am I wrong for", "petty revenge on", "malicious compliance at work with", "the time I found out about",
         "a wedding disaster involving", "an entitled neighbour and", "a roommate who secretly", "a job interview where",
         "a family secret about", "a school prank that backfired with", "a landlord who tried", "a first date where"]
# A/B: channel b = revenge and "was I wrong" stories, another voice pair and background
CH = {"a": {"bg": "bg", "voices": {"f": "af_heart", "m": "am_puck"}, "kinds": KINDS, "dir": "stories",
            "log": "stories.json", "credit": "free-to-use Minecraft parkour gameplay", "tag": "#storytime"},
      "b": {"bg": "bg_b", "voices": {"f": "af_bella", "m": "am_michael"}, "dir": "stories_b", "log": "stories_b.json",
            "kinds": ["petty revenge on", "pro revenge against", "am I wrong for", "an entitled customer and",
                      "a cheating partner and", "a coworker who stole credit and", "in-laws who tried", "a scam that",
                      "a boss who fired me, then", "a sibling who borrowed money and"],
            "credit": "free-to-use Steep gameplay (joel)", "tag": "#revenge"},
      # c = ChatClipIt (old YouTube + Instagram account): its own stories, so no video repeats across channels
      "c": {"bg": "bg", "voices": {"f": "af_nicole", "m": "am_adam"}, "dir": "stories_c", "log": "stories_c.json",
            "kinds": KINDS + ["a group chat that exposed", "a stream that went wrong when", "a gaming tournament where"],
            "credit": "free-to-use Minecraft parkour gameplay", "tag": "#storytime"}}

SYSTEM = """You write original, fictional first-person stories for a YouTube Shorts story channel (like the stories
people post online, but invented by you, never copied). 250 to 280 words (count them), read aloud in about 90 seconds. Keep it moving: a new detail or turn every few sentences.
Realistic everyday drama only (family, partners, roommates, coworkers, neighbours, weddings, money): nothing
supernatural or fantasy. Rules: sentence 1 is the hook: it drops the listener into the conflict (no "So", no "Hey guys"). Short spoken
sentences. One clear twist near the end, then a satisfying payoff. Last sentence is a question that makes people
comment. Everyday, believable details. Invented first names only. No slurs, no sex, no self-harm, no real people
or brands. Never use stock lines like "you won't believe", "wait for it", "plot twist". Proper sentence casing.
Tell it with feeling: let emotion show through punctuation (! ? and ... for a beat) and give each sentence a mood
from: calm, excited, shocked, sad, angry, suspense, funny, curious. Mix at least four moods across the story.
Reply with JSON only: {"title": "...", "narrator": "f" or "m", "lines": [{"text": "one sentence", "mood": "..."}]}
title: the story's first-person headline, max 70 characters, like a post title (e.g. "My sister sold my car while I
was abroad, so I sold her wedding venue booking")."""


def card(title: str, out: Path) -> Path:
    """A plain white title card (our own design, no platform branding)."""
    big = ImageFont.truetype(str(FONTS / "Montserrat-ExtraBold.ttf"), 54)
    small = ImageFont.truetype(str(FONTS / "Montserrat-Black.ttf"), 34)
    lines, cur = [], ""
    for w in title.split():
        if big.getlength(cur + " " + w) > 860 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    h = 150 + 70 * len(lines)
    img = Image.new("RGBA", (960, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 959, h - 1), 36, fill=(255, 255, 255, 255))
    d.ellipse((40, 34, 104, 98), fill=(255, 92, 40, 255))
    d.text((124, 46), "Story Time", font=small, fill=(30, 30, 30, 255))
    for i, ln in enumerate(lines):
        d.text((40, 125 + 70 * i), ln, font=big, fill=(10, 10, 10, 255))
    img.save(out)
    return out


def write(c: dict, n: int, done: list[dict]) -> list[dict]:
    """n stories from ONE model call (the call's fixed latency is paid once, not n times)."""
    seeds = [random.choice(c["kinds"]) for _ in range(n)]
    avoid = "; ".join(d["title"] for d in done[-30:]) or "none yet"
    ask = (f"Write {n} different stories, one per seed: " + " | ".join(seeds) +
           f". Reply with a JSON list of {n} story objects. Titles already used, don't repeat their plot: {avoid}")
    got = llm(SYSTEM, ask, max_tokens=1300 * n + 500)  # ~800 tokens per 90 s story, room to spare
    got = got if isinstance(got, list) else [got]
    out = []
    for s, seed in zip(got, seeds):
        lines = [dict(ln, text=re.sub(r"\s+", " ", ln["text"]).strip()) for ln in s.get("lines", []) if ln.get("text", "").strip()]
        text = " ".join(ln["text"] for ln in lines)
        if lines and not (safety.slur(text) or safety.slur(s.get("title", ""))):
            out.append(dict(s, lines=lines, text=text, seed=seed))
    return out


def render(c: dict, folder: Path, s: dict, outro: str | None = None, per_cap: int = 3, bg: Path | None = None) -> Path:
    """Background + title card + captions + voice in ONE ffmpeg pass on the GPU encoder.
    outro: big text over the last 2.5 s (e.g. "Part 2 is on my page"), so viewers come back for the next one."""
    vo = folder / "vo.wav"
    d = dur(vo)
    ws = line_words(s["lines"], json.loads(vo.with_suffix(".json").read_text(encoding="utf-8")))
    hook_end = ws and next((w["end"] for w in ws if re.search(r"[.!?]$", w["text"])), 3.0) + 0.15
    bg = bg or random.choice(sorted((V2 / c["bg"]).glob("*.mp4")))
    at = random.uniform(5, dur(bg) - d - 5) if dur(bg) > d + 10 else 0.0  # a per-video montage starts at 0
    card(s["title"], folder / "card.png")
    caps = [w for w in ws if w["start"] >= hook_end - 0.1]  # the card shows the hook, captions take over after
    events = [{"kind": "words", "words": caps, "y": 1000, "fs": 112, "n": per_cap}]
    if outro:
        events.append({"kind": "slam", "text": outro, "start": max(0.0, d - 2.0), "end": d + 0.6, "y": 620})
    ass(events, folder / "subs.ass")
    fonts = Path(os.path.relpath(V2 / "fonts", folder)).as_posix()  # relative: a Windows "C:" breaks the filter syntax
    # Speed (measured 10 Dec, 50 s video): GPU decode + NVENC p1 at 8 Mb/s ~4 s vs 37 s for the old 2-pass libx264.
    # Backgrounds are pre-converted to 1080x1920 30 fps H.264 (prep_bg), so no scaling here. Kokoro's voice sits at a
    # steady -18.8 LUFS, so a fixed +4.8 dB (+ limiter) lands on YouTube's -14 LUFS without a slow loudnorm pass.
    run(["ffmpeg", "-y", "-v", "error", "-hwaccel", "cuda", "-ss", f"{at:.2f}", "-t", f"{d + 0.6:.2f}", "-i", bg,
         "-i", "card.png", "-i", "vo.wav", "-filter_complex",
         f"[0:v][1:v]overlay=(W-w)/2:520:enable='lt(t,{hook_end:.2f})',ass=subs.ass:fontsdir={fonts},format=yuv420p[v];"
         "[2:a]aresample=48000,aformat=channel_layouts=stereo,apad,volume=4.8dB,alimiter=limit=0.89[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{d + 0.6:.2f}", "-c:v", "h264_nvenc", "-preset", "p1", "-b:v", "8M",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "final.mp4"], cwd=folder)
    return folder / "final.mp4"


def prep_bg(raw: Path, out: Path) -> None:
    """One-time: any downloaded background -> 1080x1920, 30 fps, H.264 (fast to decode on every render)."""
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-an", "-vf",
         "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30",
         "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "20", "-b:v", "0", out])


def make(ch: str = "a", n: int = 1) -> list[Path]:
    c, T = CH[ch], [("start", time.perf_counter())]
    done = load(c["log"], [])
    stories = write(c, n, done)
    T.append(("script", time.perf_counter()))
    jobs, folders = [], []
    for i, s in enumerate(stories):
        folder = WORK / c["dir"] / f"{len(done) + i + 1:03d}"
        folder.mkdir(parents=True, exist_ok=True)
        folders.append(folder)
        jobs.append({"voice": c["voices"].get(s.get("narrator"), c["voices"]["m"]), "speed": 1.1,
                     "out": folder / "vo.wav", "lines": s["lines"]})
    # Pipeline: the voice process speaks story after story while finished ones already render on the GPU encoder.
    for j in jobs:
        Path(j["out"]).with_suffix(".json").unlink(missing_ok=True)
    proc = tts_start(jobs)
    ok, futs = [], []
    with ThreadPoolExecutor(3) as ex:
        for f, s in zip(folders, stories):
            spans = f / "vo.json"  # written right after vo.wav: its existence means the voice is complete
            while not spans.exists():
                if proc.poll() not in (None, 0):
                    raise RuntimeError(f"voice failed: {proc.stderr.read().decode(errors='replace')[-800:]}")
                time.sleep(0.05)
            if dur(f / "vo.wav") > 170:  # Shorts and Reels both take up to 3 min (Avles 15 Dec: "make the videos longer")
                print(f"  skip {f.name}: voice-over longer than 170 s")
                continue
            ok.append((f, s))
            futs.append(ex.submit(render, c, f, s))
        proc.wait()
        T.append(("voice", time.perf_counter()))
        outs = [fu.result() for fu in futs]
    T.append(("render tail", time.perf_counter()))
    for k, (folder, s) in enumerate(ok):
        n_ = int(folder.name)
        meta = {"n": n_, "title": s["title"], "story": s["text"], "seed": s["seed"], "status": "ready",
                "description": f"{s['title']}\n\nAn original story, written for this channel (fiction).\n"
                               f"Background: {c['credit']}.\n\n#shorts {c['tag']}"}
        (folder / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
        done.append({"n": n_, "title": s["title"]})
    save(c["log"], done)
    total = T[-1][1] - T[0][1]
    print("  " + ", ".join(f"{k} {b - a:.1f}s" for (_, a), (k, b) in zip(T, T[1:])) +
          f", total {total:.1f}s for {len(outs)} videos = {total / max(1, len(outs)):.1f}s each")
    return outs


if __name__ == "__main__":
    import sys
    for o in make(sys.argv[1] if len(sys.argv) > 1 else "a", int(sys.argv[2]) if len(sys.argv) > 2 else 1):
        print(o)
