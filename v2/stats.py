"""Per-video results for every posted v2 story (free APIs, same logins), for the 72-hour report.
  python v2/stats.py   -> prints a table per channel, saves v2/data/stats.json
Retention = YouTube Analytics averageViewPercentage (fills in 1-2 days after publishing).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from core import DATA, save
from clipper.common import ClipperError
from clipper import publish_youtube as yt
from post import DIRS, WORK, use


def posted(channel: str) -> list[tuple[str, dict]]:
    files = list((WORK / f"{DIRS[channel].name}_series").glob("*/*/meta.json")) + list(DIRS[channel].glob("*/meta.json"))
    out = []
    for f in files:
        m = json.loads(f.read_text(encoding="utf-8"))
        if m.get("youtube") or m.get("instagram"):
            out.append((str(f.parent.relative_to(WORK)), m))
    return out


def next_steps(rows: list[dict]) -> dict:
    """Avles's 15 Dec rules: a story at 3x the channel median gets a sequel (a NEW story, same subject and title
    style) that week; a video people watch well (60%+) but few see gets a new title (and thumbnail if long)."""
    views = sorted(r.get("yt", {}).get("views", 0) for r in rows)
    med = views[len(views) // 2] if views else 0
    sequel = [r["title"] for r in rows if med and r.get("yt", {}).get("views", 0) >= 3 * med]
    retitle = [r["title"] for r in rows if (r.get("yt", {}).get("averageViewPercentage") or 0) >= 60
               and r.get("yt", {}).get("views", 0) < med]
    return {"median_views": med, "make_sequel": sequel, "new_title": retitle}


def collect() -> dict:
    report = {"at": datetime.now(timezone.utc).isoformat(timespec="minutes"), "channels": {}}
    for ch in DIRS:
        use(ch)
        vids = posted(ch)
        ids = [m["youtube"]["id"] for _, m in vids if m.get("youtube")]
        basic, deep = yt.stats(ids), yt.analytics(ids)
        rows = []
        for folder, m in vids:
            r = {"folder": folder, "title": m["title"], "kind": m.get("kind", "single"),
                 "publish_at": (m.get("youtube") or {}).get("publish_at")}
            vid = (m.get("youtube") or {}).get("id")
            if vid:
                r["yt"] = {**basic.get(vid, {}), **{k: deep.get(vid, {}).get(k) for k in
                                                    ("averageViewPercentage", "averageViewDuration", "shares")}}
            if m.get("instagram"):
                from clipper.publish_instagram import stats as ig_stats
                try:
                    r["ig"] = ig_stats(m["instagram"]["media_id"])
                except ClipperError as e:  # one failed lookup must not drop the whole report
                    r["ig"] = {"error": str(e)[:120]}
            rows.append(r)
        report["channels"][ch] = sorted(rows, key=lambda r: -(r.get("yt", {}).get("views") or 0))
        report.setdefault("todo", {})[ch] = next_steps(rows)
    save("stats.json", report)
    return report


if __name__ == "__main__":
    rep = collect()
    for ch, rows in rep["channels"].items():
        y = [r.get("yt", {}) for r in rows]
        print(f"\n== {ch}: {len(rows)} posted, {sum(v.get('views', 0) for v in y)} views, "
              f"{sum(v.get('likes', 0) for v in y)} likes")
        todo = rep["todo"][ch]
        print(f"  median {todo['median_views']} views | sequel: {todo['make_sequel'] or '-'} | "
              f"new title: {todo['new_title'] or '-'}")
        for r in rows:
            v, i = r.get("yt", {}), r.get("ig", {})
            print(f"  {v.get('views', '-'):>6} views {v.get('likes', '-'):>4} likes "
                  f"{v.get('averageViewPercentage') or '-':>5}% kept | IG {i.get('views', '-')} views "
                  f"{i.get('likes', '-')} likes | {r['title'][:60]}")
