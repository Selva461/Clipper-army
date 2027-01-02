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

DIRS = {"story": WORK / "stories", "story_b": WORK / "stories_b", "chatclipit": WORK / "stories_c"}
MIN_S = 60  # Avles 15 Dec: "make the videos longer"; the earlier ~45 s batch stays unposted


def use(channel: str) -> None:
    # point the old uploader at this channel's own files, so the old app's login and pause file are never touched
    yt.TOKEN = DATA / f"yt_{channel}.json"
    yt.PAUSE = DATA / f"yt_{channel}_pause.json"


def run(channel: str, most: int = 4) -> None:
    from core import dur
    when = datetime.now(timezone.utc) + timedelta(minutes=30)
    for meta_f in sorted(DIRS[channel].glob("*/meta.json")):
        if most <= 0:
            break
        m = json.loads(meta_f.read_text(encoding="utf-8"))
        video = meta_f.parent / "final.mp4"
        if m.get("status") != "ready" or dur(video) < MIN_S:
            continue
        if not m.get("youtube"):
            if yt.paused():
                print(yt.paused()["msg"])
                return
            try:
                m["youtube"] = yt.upload_short(video, m["title"], m["description"], publish_at=when,
                                               tags=["shorts", "storytime"], category="24")
            except yt.UploadLimit as e:
                print(e)
                return
            meta_f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")  # saved before IG
            print(f"  YouTube: {m['title']} -> {m['youtube']['url']} at {when:%H:%M} UTC")
            when += timedelta(hours=3)
        if channel == "chatclipit" and not m.get("instagram"):
            from clipper.publish_instagram import publish_reel
            m["instagram"] = publish_reel(video, m["description"])
            print(f"  Instagram: {m['title']} -> {m['instagram'].get('permalink')}")
        m["status"] = "posted"
        meta_f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
        most -= 1


if __name__ == "__main__":
    cmd, ch = sys.argv[1], sys.argv[2]
    if ch not in DIRS:
        sys.exit(f"unknown channel {ch!r}; use one of {', '.join(DIRS)}")
    use(ch)
    if cmd == "login":
        import webbrowser
        _open = webbrowser.open  # always show Google's account chooser, so the right channel's account gets picked
        webbrowser.open = lambda url, *a, **k: _open(url.replace("prompt=consent", "prompt=select_account+consent"), *a, **k)
        yt.login()
    else:
        run(ch, int(sys.argv[3]) if len(sys.argv) > 3 else 4)
