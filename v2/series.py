"""Part series + full-length video, so viewers come back for more (Avles 15 Dec).

One model call writes a story in P parts; each part ends on a cliffhanger. Every part becomes its own Short/Reel
("Part 2 is on my page" at the end), and all parts joined become one long video of the whole story, posted on the
SAME channel only. Uses the story channel settings (voice, background, credit) from story.py.
  python v2/series.py a|b|c [series_count] [parts]   -> v2/work/<channel dir>_series/<nnn>/part1..P, long
"""
from __future__ import annotations

import json
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path




from core import WORK, dur, llm, load, retime, run, safety, save, tts_start
from story import CH, GOSSIP_STYLE, narrator_voice, render, speed_of

GAP = 0.6  # silence between parts in the long video

SYSTEM = """You write original, fictional first-person stories for a story channel, told as a SERIES of parts
(invented by you, never copied). Realistic everyday drama only (family, partners, roommates, coworkers, neighbours,
weddings, money): nothing supernatural. Each part is 230 to 260 words (about 85 seconds read aloud).
Part 1's first sentence is the hook that drops the listener into the conflict (no "So", no "Hey guys").
Every part except the last ENDS ON A CLIFFHANGER: a reveal, a knock at the door, a text message, a decision, cut
off right before the answer. Parts 2 onward open with ONE short sentence recapping where we left off, then move on.
The last part delivers a twist and a satisfying payoff and ends with a question that makes people comment.
Short spoken sentences, believable details, invented first names only. No slurs, no sex, no self-harm, no real
people or brands. Never use stock lines like "you won't believe", "wait for it", "plot twist", "stay tuned".
Proper sentence casing. Let emotion show through punctuation (! ? and ... for a beat) and give each sentence a mood
from: calm, excited, shocked, sad, angry, suspense, funny, curious.
The narrator is a woman telling her own story (the channel's voice is female).
Reply with JSON only: {"title": "...", "narrator": "f",
 "parts": [{"lines": [{"text": "one sentence", "mood": "..."}]}, ...]}
title: first-person headline, max 70 characters, like a post title.
""" + GOSSIP_STYLE


def write(c: dict, parts: int, avoid: list[str]) -> dict | None:
    seed = random.choice(c["kinds"])
    s = llm(SYSTEM, f"Write a {parts}-part story: {seed} (you pick the details). Exactly {parts} parts. "
                    f"Titles already used, don't repeat their plot: {'; '.join(avoid[-30:]) or 'none yet'}",
            max_tokens=1100 * parts + 600)
    ps = []
    for p in s.get("parts", [])[:parts]:
        lines = [dict(ln, text=re.sub(r"\s+", " ", ln["text"]).strip()) for ln in p.get("lines", [])
                 if ln.get("text", "").strip()]
        if lines:
            ps.append(lines)
    text = " ".join(ln["text"] for p in ps for ln in p)
    if len(ps) < 2 or safety.slur(text) or safety.slur(s.get("title", "")):
        print(f"  story rejected ({len(ps)} parts{', slur' if text and safety.slur(text) else ''})")
        return None
    return {"title": s["title"], "narrator": s.get("narrator"), "parts": ps, "seed": seed}


def join_voice(folders: list[Path], out: Path) -> list[dict]:
    """All part voice-overs back to back -> long/vo.wav + vo.json (line spans shifted to the long timeline)."""
    spans, t = [], 0.0
    for f in folders:
        spans += [{"start": round(s["start"] + t, 3), "end": round(s["end"] + t, 3)}
                  for s in json.loads((f / "vo.json").read_text(encoding="utf-8"))]
        t += dur(f / "vo.wav") + GAP
    out.mkdir(parents=True, exist_ok=True)
    ins = [x for f in folders for x in ("-i", f / "vo.wav")]
    pads = "".join(f"[{i}:a]apad=pad_dur={GAP}[p{i}];" for i in range(len(folders)))
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex",
         pads + "".join(f"[p{i}]" for i in range(len(folders))) + f"concat=n={len(folders)}:v=0:a=1[a]",
         "-map", "[a]", out / "vo.wav"])
    (out / "vo.json").write_text(json.dumps(spans), encoding="utf-8")
    return spans


def meta(folder: Path, c: dict, title: str, kind: str, story: str, **kw) -> None:
    desc = (f"{title}\n\nAn original story, written for this channel (fiction).\n"
            f"Background: {c['credit']}.\n\n{'#shorts ' if kind == 'part' else ''}{c['tag']}")
    m = {"title": title, "kind": kind, "story": story, "status": "ready", "description": desc, **kw}
    (folder / "meta.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")


def make(ch: str, count: int = 1, parts: int = 4) -> list[Path]:
    c, t0 = CH[ch], time.perf_counter()
    log_name = c["log"].replace(".json", "_series.json")
    done = load(log_name, [])
    base = WORK / f"{c['dir']}_series"
    stories = [s for s in (write(c, parts, [d["title"] for d in done]) for _ in range(count)) if s]
    t_write = time.perf_counter()
    jobs, plan = [], []
    for i, s in enumerate(stories):
        root = base / f"{len(done) + i + 1:03d}"
        voice = narrator_voice(c, s["narrator"])
        pf = [root / f"part{k + 1}" for k in range(len(s["parts"]))]
        for f, lines in zip(pf, s["parts"]):
            f.mkdir(parents=True, exist_ok=True)
            (f / "vo.json").unlink(missing_ok=True)
            jobs.append({"voice": voice, "speed": speed_of(voice) if c.get("voice_style") == "clean" else 1.1,
                         "out": f / "vo.wav", "lines": lines,
                         "style": c.get("voice_style", "old")})
        plan.append((root, s, pf))
    proc = tts_start(jobs)
    outs, futs = [], []
    with ThreadPoolExecutor(3) as ex:
        for root, s, pf in plan:
            n = len(pf)
            # one background for the whole series (bg_mode "one"): part k starts where part k-1 ended; each part
            # video is its voice + 0.6 s, the same as the voice + GAP it takes up in the full-length video
            key, offset, need = f"{c['dir']}_series/{root.name}", 0.0, None
            words = [sum(len(ln["text"].split()) for ln in p) for p in s["parts"]]
            for k, (f, lines) in enumerate(zip(pf, s["parts"]), 1):
                while not (f / "vo.json").exists():  # the voice process writes vo.json right after vo.wav
                    if proc.poll() not in (None, 0):
                        raise RuntimeError(f"voice failed: {proc.stderr.read().decode(errors='replace')[-800:]}")
                    time.sleep(0.05)
                d = retime(f, c.get("tempo", 1.0))
                if need is None:  # the whole series' length, estimated from part 1's pace (+10% spare)
                    need = (d + GAP) * sum(words) / max(1, words[0]) * 1.1
                outro = f"Part {k + 1}\non my page" if k < n else "Follow for\nthe next story"
                futs.append(ex.submit(render, c, f, {"title": f"Part {k}: {s['title']}", "lines": lines}, outro,
                                      bg_series=key, bg_offset=offset, bg_need=need))
                offset += d + GAP
                meta(f, c, f"{s['title']} | Part {k}/{n}", "part", " ".join(ln["text"] for ln in lines),
                     series=root.name, part=k, parts=n)
            long_f = root / "long"
            join_voice(pf, long_f)
            all_lines = [ln for p in s["parts"] for ln in p]
            futs.append(ex.submit(render, c, long_f, {"title": s["title"], "lines": all_lines},
                                  "Follow for\nthe next story", bg_series=key, bg_offset=0.0, bg_need=need))
            meta(long_f, c, f"{s['title']} (Full Story)", "long", " ".join(ln["text"] for ln in all_lines),
                 series=root.name)
            done.append({"n": int(root.name), "title": s["title"]})
        proc.wait()
        outs = [fu.result() for fu in futs]
    save(log_name, done)
    total = time.perf_counter() - t0
    print(f"  {len(stories)} series, {len(outs)} videos: writing {t_write - t0:.0f}s, total {total:.0f}s")
    return outs


if __name__ == "__main__":
    for o in make(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1, int(sys.argv[3]) if len(sys.argv) > 3 else 4):
        print(o, f"{dur(o):.0f}s")
