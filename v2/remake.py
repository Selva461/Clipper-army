"""Remake the finished but unposted story Shorts with the new setup (28 Dec, Avles: "Remake them fully"): the channel's
picked voice (Heart / Bella, "clean"), the story reworded as spoken gossip (same facts, same title), music by scenario
and one continuous background. Plot Twist Daily (stories_v3), Peak Stream (stories_b) and ChatClipIt (stories_c,
stories_c_series, stories_c_v3). Run it only after Avles has said yes to the test Short (INTEGRATION.md step 6).

  python v2\\remake.py check            what would be remade, what is left alone and why, and anything of these
                                        channels that could still go out by itself (changes nothing)
  python v2\\remake.py hold             stop those: a scheduled YouTube upload becomes private with no date (the
                                        dashboard's own Pull); a Facebook Reel scheduled ahead is listed to delete
  python v2\\remake.py run [N]          remake them (or the first N), oldest first; nothing is posted
  python v2\\remake.py undo             put every remade folder back as it was

Rules: only videos with NO post on any platform (YouTube, Instagram, Facebook, in any state) are remade; anything
uploaded or published anywhere is left alone. Each folder is copied whole to work\\_before_remake\\<id> first, and
undo copies it back. The factory's tick lease is held during a run, so nothing posts from a half-made folder. The
title stays the same; if the rewrite fails a check (length, names, safety) the original words are kept and only the
voice, music and background are new. ChatClipIt's chat videos keep their messages (a chat is already dialogue):
new voices and music only.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import time
from pathlib import Path

from core import DATA, WORK, dur, llm, retime, safety, tts_start
from story import CH, GOSSIP_STYLE, MIN_SINGLE_S, narrator_voice, render, speed_of

BACKUP = WORK / "_before_remake"
LOG = DATA / "remake.log.jsonl"
# ledger channel key -> story.CH letter (channels.json "folders" say which work folders each channel posts)
LETTER = {"story": "a", "story_b": "b", "chatclipit": "c"}
WHY = "remake with the new voice (28 Dec)"
LIVE = ("scheduled", "uploading", "container", "processing", "publishing", "cloud", "retry")

REWRITE = """You rewrite a short first-person story so it sounds like spoken gossip, told out loud to a best friend.
""" + GOSSIP_STYLE + """
Keep every fact, name, number, place and the order of events. Keep the twist and the ending. Do not add events.
Keep about the same length (within 10 percent of the words). One sentence per line, each with a mood from: calm,
excited, shocked, sad, angry, suspense, funny, curious. No slurs, no sex, no self-harm.
Reply with JSON only: {"lines": [{"text": "...", "mood": "..."}]}"""


def ist(t: str | None) -> str:
    """'2026-12-29T12:29:09Z' -> '29 Dec 17:59 IST' (Avles reads Indian time)."""
    if not t:
        return ""
    from datetime import datetime, timedelta, timezone
    try:
        d = datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=5, minutes=30)))
    except ValueError:
        return t
    return d.strftime("%d %b %H:%M IST").lstrip("0")


# ------------------------------------------------------------------ what to remake
def ledger():
    from factory.ledger import Ledger
    return Ledger(DATA / "ledger.db")


def candidates(l) -> tuple[list[dict], list[dict], list[dict]]:
    """(to remake, left alone with a reason, could still go out by itself)."""
    todo, skip, live = [], [], []
    keys = tuple(LETTER)
    for v in l.q(f"SELECT * FROM videos WHERE channel IN ({','.join('?' * len(keys))}) ORDER BY channel, id", *keys):
        posts = l.q("SELECT platform, state, publish_at, remote_id FROM posts WHERE video_id=?", v["id"])
        row = {"id": v["id"], "channel": v["channel"], "folder": v["folder"], "title": v["title"], "state": v["state"],
               "posts": {p["platform"]: p["state"] for p in posts}}
        pulled = v["state"] == "held" and (v["reason"] or "").startswith("pulled on the dashboard")
        for p in posts:
            # a pulled video's YouTube copy is private with no date (the dashboard's Pull): it can't go live
            if p["state"] in LIVE and not (pulled and p["platform"] == "youtube" and p["state"] == "scheduled"):
                live.append(dict(row, platform=p["platform"], post_state=p["state"], publish_at=p["publish_at"],
                                 remote_id=p["remote_id"]))
        if posts:
            skip.append(dict(row, why="already on " + ", ".join(sorted({p["platform"] for p in posts}))))
        elif v["state"] not in ("new", "ready"):
            skip.append(dict(row, why=f"{v['state']} in the ledger ({v['reason'][:60]})"))
        elif (Path(v["folder"]) / ".remade").exists():
            skip.append(dict(row, why="already remade"))
        elif not (Path(v["folder"]) / "meta.json").exists():
            skip.append(dict(row, why="folder or meta.json missing"))
        else:
            todo.append(row)
    return todo, skip, live


def check() -> int:
    from factory import config
    l = ledger()
    try:
        todo, skip, live = candidates(l)
    finally:
        l.close()
    print(f"To remake ({len(todo)}):")
    for r in todo:
        print(f"  {r['id']}  [{r['channel']}, {r['state']}]  {r['title'][:70]}")
    print(f"Left alone ({len(skip)}):")
    for r in skip:
        print(f"  {r['id']}  {r['why']}")
    print(f"Could still go out by itself ({len(live)}):")
    for r in live:
        print(f"  {r['id']}  {r['platform']} {r['post_state']} {ist(r['publish_at'])}  {r['title'][:60]}")
    cfg = config.load()
    opened = []
    for key in LETTER:
        ch = cfg["channels"].get(key) or {}
        if (ch.get("youtube") or {}).get("max_uploads_24h"):
            opened.append(f"{key} YouTube {ch['youtube']['max_uploads_24h']} a day")
        for p in ("instagram", "facebook"):
            if (ch.get(p) or {}).get("per_day"):
                opened.append(f"{key} {p} {ch[p]['per_day']} a day")
    print("Posting switched on for these channels in channels.json: " + (", ".join(opened) or "none (all 0)"))
    if live:
        print("Run `remake.py hold` before `remake.py run`, or these can go out with the old voice.")
    return 0


def hold() -> int:
    """The dashboard's Pull for each one: YouTube private with no date, ledger held, meta.json 'pulled'."""
    sys.path.insert(0, str(Path(__file__).resolve().parent / "dashboard"))
    import act
    l = ledger()
    try:
        _, _, live = candidates(l)
    finally:
        l.close()
    for r in live:
        rel = r["id"]
        if r["platform"] == "youtube" and r["post_state"] == "scheduled":
            try:
                print(f"  {rel}: {act.pull(rel, WHY)}")
                l = ledger()
                try:  # the next tick would do this from meta.json; done now so nothing waits on it
                    v = l.video(r["id"])
                    if v and v["state"] in ("new", "ready"):
                        l.move_video(r["id"], v["state"], "held", "pulled on the dashboard: " + WHY)
                finally:
                    l.close()
            except Exception as e:  # noqa: BLE001
                print(f"  {rel}: NOT held ({e}). Make it private in YouTube Studio before {ist(r['publish_at'])}")
        elif r["post_state"] == "cloud":  # Instagram handed to the Google script: a held video is taken back
            l = ledger()
            try:
                v = l.video(r["id"])
                if v and v["state"] in ("new", "ready"):
                    l.move_video(r["id"], v["state"], "held", "pulled on the dashboard: " + WHY)
            finally:
                l.close()
            print(f"  {rel}: Instagram Reel in the Google script's queue: held, so the next factory tick takes it "
                  f"back (unless the script has already started posting it)")
        elif r["platform"].startswith("facebook") and r["post_state"] == "scheduled":
            print(f"  {rel}: Facebook Reel scheduled for {ist(r['publish_at'])}: delete it in Meta Business Suite "
                  f"(Planner) before then; the code can't unschedule a Facebook Reel")
        else:
            print(f"  {rel}: {r['platform']} is {r['post_state']} (being posted now): let the tick finish it, "
                  f"or wait and run check again")
    return 0


# ------------------------------------------------------------------ the words
def sentences(text: str) -> list[dict]:
    return [{"text": t.strip(), "mood": "calm"} for t in re.split(r"(?<=[.!?…])\s+", text or "") if t.strip()]


def names(text: str) -> set[str]:
    return set(re.findall(r"(?<![.!?]\s)(?<!^)\b([A-Z][a-z]{2,})\b", text))


def gossip(title: str, lines: list[dict], note: str = "") -> tuple[list[dict], str]:
    """(new lines, "" or why the original words were kept)."""
    old = " ".join(ln["text"] for ln in lines)
    try:
        got = llm(REWRITE, f"Title: {title}\n{note}\nStory:\n" + "\n".join(ln["text"] for ln in lines),
                  max_tokens=2200)
        new = [{"text": re.sub(r"\s+", " ", x["text"]).strip(), "mood": x.get("mood", "calm")}
               for x in got.get("lines", []) if x.get("text", "").strip()]
    except Exception as e:  # noqa: BLE001  (no AI answer: keep the words, still new voice/music/background)
        return lines, f"no rewrite ({str(e)[:120]})"
    text = " ".join(x["text"] for x in new)
    w0, w1 = len(old.split()), len(text.split())
    lost = names(old) - names(text)
    if not new or not 0.85 * w0 <= w1 <= 1.2 * w0:
        return lines, f"rewrite was {w1} words for {w0}"
    if len(lost) > max(1, len(names(old)) // 4):
        return lines, f"rewrite dropped names: {', '.join(sorted(lost))[:80]}"
    if safety.slur(text):
        return lines, "rewrite failed the safety check"
    return new, ""


# ------------------------------------------------------------------ the remakes
def voice(jobs: list[dict]) -> None:
    for j in jobs:
        Path(j["out"]).with_suffix(".json").unlink(missing_ok=True)
    p = tts_start(jobs)
    if p.wait():
        raise RuntimeError(f"voice failed: {p.stderr.read().decode(errors='replace')[-800:]}")


def job(c: dict, voice_name: str, out: Path, lines: list[dict], **kw) -> dict:
    clean = c.get("voice_style") == "clean"
    return {"voice": voice_name, "speed": speed_of(voice_name) if clean else 1.1, "out": out,
            "style": c.get("voice_style", "old"), "lines": lines, **kw}


def fresh_description(m: dict, c: dict) -> str:
    d = m.get("description", "")
    return re.sub(r"Background: [^\n]*", f"Background: {c['credit']}.", d) if "Background:" in d else d


def single(f: Path, c: dict) -> str:
    """story.py singles (stories_b, stories_c)."""
    m = json.loads((f / "meta.json").read_text(encoding="utf-8"))
    lines, why = gossip(m["title"], sentences(m.get("story", "")))
    voice([job(c, narrator_voice(c, "f"), f / "vo.wav", lines)])
    retime(f, max(1.0, min(c.get("tempo", 1.0), dur(f / "vo.wav") / MIN_SINGLE_S)))
    out = render(c, f, {"title": m["title"], "lines": lines})
    m.update(story=" ".join(x["text"] for x in lines), description=fresh_description(m, c), seconds=round(dur(out), 1))
    (f / "meta.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    return why


def v3_story(f: Path, letter: str) -> str:
    """stories_v3 (Plot Twist Daily) and stories_c_v3 (ChatClipIt chat)."""
    import v3
    c = CH[letter]
    s = json.loads((f / "story.json").read_text(encoding="utf-8"))
    why = "chat: messages kept"
    if letter != "c":
        s["lines"], why = gossip(s["title"], s["lines"])
    spoken = v3.lines_for(letter, s)
    voice([job(c, v3.HOSTS[letter]["voice"], f / "vo.wav",
               [{"text": x["text"], "mood": x["mood"], "voice": x["voice"]} for x in spoken], pause=0.5)])
    secs = v3.speed_up(f, v3.tempo_for(dur(f / "vo.wav")))
    if letter == "c":
        out = v3.render_chat(letter, f, s, spoken)
    else:
        out = render(c, f, {"title": s["title"], "lines": [{"text": x["text"], "mood": x["mood"]} for x in spoken]},
                     per_cap=1)
    m = json.loads((f / "meta.json").read_text(encoding="utf-8"))
    m.update(description=fresh_description(m, c), seconds=round(dur(out), 1), host=v3.HOSTS[letter]["name"])
    (f / "meta.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    (f / "story.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    if (f / "story.txt").exists() and letter != "c":  # what the pre-post check reads: title, then the story
        (f / "story.txt").write_text(s["title"] + "\n" + "\n".join(x["text"] for x in s["lines"]), encoding="utf-8")
    print(f"    {secs:.0f} s of voice")
    return why


def series(root: Path, c: dict) -> str:
    """stories_c_series/NNN: every part and the full-length video, one background and one music style."""
    from series import GAP, join_voice
    parts = sorted([p for p in root.glob("part*") if (p / "meta.json").exists()], key=lambda p: int(p.name[4:]))
    metas = [json.loads((p / "meta.json").read_text(encoding="utf-8")) for p in parts]
    title = re.sub(r"\s*\|\s*Part \d+/\d+$", "", metas[0]["title"])
    new, whys = [], []
    for k, (p, m) in enumerate(zip(parts, metas), 1):
        note = (f"This is part {k} of {len(parts)}: keep its opening recap" if k > 1 else f"This is part 1 of {len(parts)}") + \
               ("; keep the cliffhanger ending." if k < len(parts) else "; keep the final twist and the closing question.")
        lines, why = gossip(title, sentences(m.get("story", "")), note)
        new.append(lines)
        whys.append(why)
    v = narrator_voice(c, "f")
    voice([job(c, v, p / "vo.wav", lines) for p, lines in zip(parts, new)])
    for f in ("music.json",):
        (root / f).unlink(missing_ok=True)  # pick the series' music again for the new words
    import bgone
    state = json.loads(bgone.STATE.read_text(encoding="utf-8")) if bgone.STATE.exists() else {}
    key = f"{c['dir']}_series/{root.name}"
    state.pop(key, None)  # and a new continuous background
    bgone.STATE.parent.mkdir(exist_ok=True)
    bgone.STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")
    offset, need, words = 0.0, None, [sum(len(x["text"].split()) for x in ls) for ls in new]
    for k, (p, m, lines) in enumerate(zip(parts, metas, new), 1):
        d = retime(p, c.get("tempo", 1.0))
        need = need or (d + GAP) * sum(words) / max(1, words[0]) * 1.1
        outro = f"Part {k + 1}\non my page" if k < len(parts) else "Follow for\nthe next story"
        render(c, p, {"title": f"Part {k}: {title}", "lines": lines}, outro, bg_series=key, bg_offset=offset,
               bg_need=need)
        offset += d + GAP
        m.update(story=" ".join(x["text"] for x in lines), description=fresh_description(m, c))
        (p / "meta.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    long_f = root / "long"
    join_voice(parts, long_f)
    every = [x for ls in new for x in ls]
    render(c, long_f, {"title": title, "lines": every}, "Follow for\nthe next story", bg_series=key, bg_offset=0.0,
           bg_need=need)
    lm = json.loads((long_f / "meta.json").read_text(encoding="utf-8"))
    lm.update(story=" ".join(x["text"] for x in every), description=fresh_description(lm, c),
              seconds=round(dur(long_f / "final.mp4"), 1))
    (long_f / "meta.json").write_text(json.dumps(lm, indent=1, ensure_ascii=False), encoding="utf-8")
    return "; ".join(w for w in whys if w)


def remake_one(r: dict) -> str:
    f = Path(r["folder"])
    letter = LETTER[r["channel"]]
    rel = r["id"].replace("\\", "/")
    target = f.parent if f.name == "long" else f  # a series is remade whole
    back = BACKUP / (str(Path(rel).parent) if f.name == "long" else rel)
    if back.exists():
        raise RuntimeError(f"a backup is already there ({back}): run undo first, or remove it by hand")
    shutil.copytree(target, back)
    if f.name == "long":
        why = series(target, CH[letter])
    elif (f / "story.json").exists() and "_v3" in rel:
        why = v3_story(f, letter)
    else:
        why = single(f, CH[letter])
    (target / ".remade").write_text(time.strftime("%Y-%m-%d %H:%M"), encoding="utf-8")
    (f / ".remade").write_text(time.strftime("%Y-%m-%d %H:%M"), encoding="utf-8")
    return why


def run(limit: int | None = None) -> int:
    l = ledger()
    if not l.lease("tick", 60 * 60):
        print("A factory tick is running: try again when it has finished.")
        l.close()
        return 1
    try:
        todo, _, live = candidates(l)
        if live:
            print(f"{len(live)} of these channels' posts could still go out by themselves: run `remake.py hold` first.")
            return 1
        done = 0
        for r in todo[:limit]:
            t0 = time.perf_counter()
            print(f"  {r['id']}: {r['title'][:60]}", flush=True)
            try:
                why = remake_one(r)
                ok = True
            except Exception as e:  # noqa: BLE001  one bad folder must not stop the rest; its backup stays
                why, ok = f"FAILED: {e}", False
            l.renew("tick", 60 * 60)
            with LOG.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "id": r["id"], "ok": ok,
                                     "words": why or "reworded"}, ensure_ascii=False) + "\n")
            print(f"    {'done' if ok else 'not done'} in {time.perf_counter() - t0:.0f} s"
                  f"{' (' + why + ')' if why else ''}", flush=True)
            done += ok
        print(f"{done} of {len(todo[:limit])} remade. Nothing was posted; the factory posts them as usual.")
        return 0
    finally:
        l.unlock("tick")
        l.close()


def undo() -> int:
    if not BACKUP.exists():
        print("Nothing to undo.")
        return 0
    n = 0
    for rel in sorted({str(p.relative_to(BACKUP).parts[0]) + "/" + p.relative_to(BACKUP).parts[1]
                       for p in BACKUP.rglob("*") if len(p.relative_to(BACKUP).parts) >= 2}):
        src, dst = BACKUP / rel, WORK / rel
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        shutil.rmtree(src)
        n += 1
        print(f"  {rel}: put back")
    print(f"{n} folders put back as they were before the remake.")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "check"
    sys.exit({"check": check, "hold": hold, "undo": undo}.get(cmd, lambda: None)() if cmd != "run" else
             run(int(a[1]) if len(a) > 1 else None))
