"""Upload v2 story videos. Each channel has its own login file inside v2/data and its own stories, so no video
is posted on two channels.
  python v2/post.py login story|story_b|chatclipit   browser sign-in for that channel's YouTube (once)
  python v2/post.py run story|story_b|chatclipit [max]
      YouTube: schedules the next videos, 3 h apart, from 30 min from now.
      chatclipit also posts each of those videos as an Instagram Reel right away (Instagram's API can't schedule).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone

from core import DATA, WORK
from clipper import publish_youtube as yt

DIRS = {"story": WORK / "stories", "story_b": WORK / "stories_b", "chatclipit": WORK / "stories_c",
        "emperors": WORK / "emperors"}  # Emperors at War (history battles, Avles 16 Dec)
# Avles 15 Dec: every Reel with the Kokoro voice must carry Instagram's AI label. The publishing API takes
# is_ai_generated=true since 22 Jun 2026 (Meta changelog); ig_labelled() adds it without touching the old app's code.
IG_ON = True


def ig_labelled():
    from clipper import publish_instagram as ig
    if getattr(ig._call, "v2_ai_label", False):
        return ig
    orig = ig._call

    def call(method, url, **kw):
        if method == "POST" and url.endswith("/media") and (kw.get("params") or {}).get("media_type") == "REELS":
            kw["params"] = {**kw["params"], "is_ai_generated": "true"}
        return orig(method, url, **kw)
    call.v2_ai_label = True
    ig._call = call
    return ig
MIN_S = 60  # Avles 15 Dec: "make the videos longer"; the earlier ~45 s batch stays unposted


def use(channel: str) -> None:
    # point the old uploader at this channel's own files, so the old app's login and pause file are never touched
    yt.TOKEN = DATA / f"yt_{channel}.json"
    yt.PAUSE = DATA / f"yt_{channel}_pause.json"


def precheck(folder):
    """storycraft's pre-post check (text, beat plan and video, no AI) for stories that came with a plan; else None."""
    if not (folder / "story.txt").exists():
        return None
    from storycraft.plan_check import check_plan
    from storycraft.report import build
    from storycraft.script_check import check_script
    from storycraft.video_check import check_video
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    return build(check_script((folder / "story.txt").read_text(encoding="utf-8"), title=plan.get("title"),
                              final_twist_words=plan.get("final_twist_words", ())),
                 check_plan(plan), other_checks=check_video(str(folder / "final.mp4")))


def queue(channel: str) -> list:
    """What to post, in order: new-format stories (v3), then full-story long videos, then older singles.
    Cliffhanger part Shorts are never posted (Avles 15 Dec: none of 32 winning story Shorts was a "Part 1")."""
    from core import dur
    name = DIRS[channel].name
    v3 = sorted((WORK / f"{name}_v3").glob("*/meta.json"))
    longs = [f for f in sorted((WORK / f"{name}_series").glob("*/long/meta.json"))]
    singles = [f for f in sorted(DIRS[channel].glob("*/meta.json")) if dur(f.parent / "final.mp4") >= MIN_S]
    return v3 + longs + singles


def run(channel: str, most: int = 4) -> None:
    """YouTube: the next `most` videos, scheduled 3 h apart. Instagram (chatclipit only): ONE reel per run, since
    its API posts immediately and a burst of reels looks like spam."""
    when = datetime.now(timezone.utc) + timedelta(minutes=30)
    ig_done = False
    for meta_f in queue(channel):
        m = json.loads(meta_f.read_text(encoding="utf-8"))
        if m.get("status") != "ready":
            continue
        video = meta_f.parent / "final.mp4"
        report = precheck(meta_f.parent)
        if report is not None and report.verdict == "FIX":
            m["status"] = "held"  # storycraft found a must-fix problem: never posted until remade
            meta_f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
            (meta_f.parent / "report.txt").write_text(report.text(), encoding="utf-8")
            print(f"  held by storycraft: {m['title']}")
            continue
        if not m.get("youtube") and most > 0:
            if yt.paused():
                print(yt.paused()["msg"])
                return
            try:
                m["youtube"] = yt.upload_short(video, m["title"], m["description"], publish_at=when,
                                               tags=["storytime"] + (["shorts"] if m.get("kind") != "long" else []),
                                               category="24")
            except yt.UploadLimit as e:
                print(e)
                return
            meta_f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")  # saved before IG
            print(f"  YouTube: {m['title']} -> {m['youtube']['url']} at {when:%H:%M} UTC")
            if report is not None:
                from storycraft import calibrate
                calibrate.log_scores(str(WORK / "storycraft_scores.jsonl"), m["youtube"]["id"], report,
                                     title=m["title"], channel=channel)
            when += timedelta(hours=3)
            most -= 1
        if IG_ON and channel == "chatclipit" and m.get("kind") != "long" and m.get("youtube") and not m.get("instagram") and not ig_done:
            from clipper.common import ClipperError
            ig_mod = ig_labelled()
            from core import run as sh
            ig = meta_f.parent / "ig.mp4"  # Instagram failed to process the NVENC file (15 Dec): libx264 copy
            if not ig.exists():
                sh(["ffmpeg", "-y", "-v", "error", "-i", video, "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                    "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac",
                    "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", ig])
            ig_done = True
            try:
                m["instagram"] = ig_mod.publish_reel(ig, m["description"])
                chk = ig_mod._call("GET", f"{ig_mod.graph()}/{m['instagram']['media_id']}",
                                   params={"fields": "is_ai_generated", "access_token": ig_mod.token()})
                m["instagram"]["ai_label"] = bool(chk.get("is_ai_generated"))
                print(f"  Instagram: {m['title']} -> {m['instagram'].get('permalink')}")
            except ClipperError as e:  # YouTube keeps going; this reel is retried on the next run
                print(f"  Instagram failed for {m['title']}: {e}")
        if m.get("youtube") and (channel != "chatclipit" or not IG_ON or m.get("kind") == "long" or m.get("instagram")):
            m["status"] = "posted"
        meta_f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
        if most <= 0 and (channel != "chatclipit" or not IG_ON or ig_done):
            break


if __name__ == "__main__":
    cmd, ch = sys.argv[1], sys.argv[2]
    if ch not in DIRS:
        sys.exit(f"unknown channel {ch!r}; use one of {', '.join(DIRS)}")
    use(ch)
    if cmd == "login":
        import webbrowser
        _open = webbrowser.open  # always show Google's account chooser, so the right channel's account gets picked
        from clipper.common import env
        hint = env(f"LOGIN_HINT_{ch.upper()}")  # channel emails live in .env, not in code (repo is public)
        webbrowser.open = lambda url, *a, **k: _open(url.replace("prompt=consent", "prompt=select_account+consent")
                                                      + (f"&login_hint={hint}" if hint else ""), *a, **k)
        yt.login()
    else:
        run(ch, int(sys.argv[3]) if len(sys.argv) > 3 else 4)
