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


COVER_S = 0.3  # the title card is on screen from the first frame until the title is read


def cover(video):
    """The title-card frame as the thumbnail/cover (Avles 17 Dec: the story card is the thumbnail)."""
    from core import run as sh
    jpg = video.parent / "cover.jpg"
    if not jpg.exists():
        sh(["ffmpeg", "-y", "-v", "error", "-ss", str(COVER_S), "-i", video, "-frames:v", "1", "-q:v", "2", jpg])
    return jpg


def precheck(folder):
    """The same pre-post check the factory runs (one copy, in factory/__main__.py)."""
    from factory.__main__ import precheck as check
    return check(folder)


AB = {"story": "test", "story_b": "control"}  # Plot Twist Daily = new format, Peak Stream = current format
AB_GO = DATA / "ab_test_approved"  # created once Avles OKs the first test video


def queue(channel: str) -> list:
    """What to post, in order: new-format stories (v3), then older singles, then full-story long videos last
    (17 Dec: YouTube treats anything over 3 min as a regular video, not a Short; 12 of 22 posted were, all 0 views).
    Cliffhanger part Shorts are never posted (Avles 15 Dec: none of 32 winning story Shorts was a "Part 1")."""
    from core import dur
    name = DIRS[channel].name
    v3 = sorted((WORK / f"{name}_v3").glob("*/meta.json"))
    longs = [f for f in sorted((WORK / f"{name}_series").glob("*/long/meta.json"))]
    singles = [f for f in sorted(DIRS[channel].glob("*/meta.json")) if dur(f.parent / "final.mp4") >= MIN_S]
    if channel in AB:  # 17-24 Dec A/B test (docs/research/ab-test-2026-12-17.md): each arm posts only its format
        return v3 if AB[channel] == "test" else singles
    return v3 + singles + longs


def run(channel: str, most: int = 4) -> None:
    """YouTube: the next `most` videos, scheduled 3 h apart. Instagram (chatclipit only): ONE reel per run, since
    its API posts immediately and a burst of reels looks like spam."""
    if AB.get(channel) == "test" and not AB_GO.exists():
        print("  A/B test: waiting for Avles to OK the first new-format video; nothing posted")
        return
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
                                               thumbnail=cover(video),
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
            ig = meta_f.parent / "ig3.mp4"  # libx264 copy kept near the ~10-20 MB of Reels that do post (17 Dec: 55 MB ones failed)
            if not ig.exists():
                sh(["ffmpeg", "-y", "-v", "error", "-i", video, "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
                    "-maxrate", "1800k", "-bufsize", "3600k", "-g", "60", "-profile:v", "high", "-level", "4.0",
                    "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                    "-movflags", "+faststart", ig])  # matches the old app's Reels that Instagram accepts (~4 Mb/s)
            ig_done = True
            try:
                m["instagram"] = ig_mod.publish_reel(ig, m["description"], cover_ms=COVER_S * 1000)
                chk = ig_mod._call("GET", f"{ig_mod.graph()}/{m['instagram']['media_id']}",
                                   params={"fields": "is_ai_generated", "access_token": ig_mod.token()})
                m["instagram"]["ai_label"] = bool(chk.get("is_ai_generated"))
                print(f"  Instagram: {m['title']} -> {m['instagram'].get('permalink')}")
            except ClipperError as e:  # YouTube keeps going; this reel is retried on the next run
                print(f"  Instagram failed for {m['title']}: {e}")
                m["ig_error"] = f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC: {e}"[:300]  # shown on the dashboard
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
