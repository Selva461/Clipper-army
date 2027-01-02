"""Upload v2 videos to their own YouTube channels (one login file per channel, inside v2/data).
  python v2/post.py login story|clips      browser sign-in for that channel (once)
  python v2/post.py run story|clips [max]  schedule the next videos, spaced 3 h apart, from 30 min from now
Story videos post once "ready". Streamer clips need "approved" in meta.json (Avles's approval rule).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone

from core import DATA, WORK
from clipper import publish_youtube as yt

DIRS = {"story": WORK / "stories", "clips": WORK / "clips"}
OK = {"story": {"ready", "approved"}, "clips": {"approved"}}


def use(channel: str) -> None:
    # point the old uploader at this channel's own files, so the old app's login and pause file are never touched
    yt.TOKEN = DATA / f"yt_{channel}.json"
    yt.PAUSE = DATA / f"yt_{channel}_pause.json"


def run(channel: str, most: int = 4) -> None:
    if yt.paused():
        print(yt.paused()["msg"])
        return
    when = datetime.now(timezone.utc) + timedelta(minutes=30)
    for meta_f in sorted(DIRS[channel].glob("*/meta.json")):
        if most <= 0:
            break
        m = json.loads(meta_f.read_text(encoding="utf-8"))
        if m.get("status") not in OK[channel]:
            continue
        try:
            r = yt.upload_short(meta_f.parent / "final.mp4", m["title"], m["description"], publish_at=when,
                                tags=["shorts"], category="24" if channel == "story" else "20")
        except yt.UploadLimit as e:
            print(e)
            return
        m.update(status="posted", youtube=r)
        meta_f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"  {m['title']} -> {r['url']} at {when:%H:%M} UTC")
        when += timedelta(hours=3)
        most -= 1


if __name__ == "__main__":
    cmd, ch = sys.argv[1], sys.argv[2]
    use(ch)
    yt.login() if cmd == "login" else run(ch, int(sys.argv[3]) if len(sys.argv) > 3 else 4)
