"""Track YOUR accounts: same outlier maths as Part 1, but the baseline is your own recent posts.

Run daily (setup schedules it). Shows which of your clips beat your own average and how many
views you gained since the last run — the feedback loop for growing the page.
"""
from __future__ import annotations

import json
from pathlib import Path

from .common import DATA_DIR, ClipperError, iso, utcnow
from .outlier_finder import Sources, baselines_from_input, score_posts, to_rows, write_csv

HISTORY = DATA_DIR / "my_history.jsonl"


def add_args(p) -> None:
    p.add_argument("--youtube", help="your YouTube channel handle, e.g. @myclips (YOUTUBE_API_KEY)")
    p.add_argument("--instagram", help="your Instagram username (APIFY_TOKEN)")
    p.add_argument("--tiktok", help="your TikTok username (APIFY_TOKEN)")
    p.add_argument("--posts", type=int, default=30, help="recent posts per account")


def last_snapshot() -> dict:
    if not HISTORY.exists():
        return {}
    lines = HISTORY.read_text(encoding="utf-8").strip().splitlines()
    return json.loads(lines[-1]) if lines else {}


def run(args) -> list[dict]:
    srcs, posts = Sources(), []
    for plat, handle in (("youtube", args.youtube), ("instagram", args.instagram), ("tiktok", args.tiktok)):
        if handle:
            got = srcs.get(plat).creator_recent([handle.lstrip("@") if plat != "youtube" else handle], args.posts)
            posts += [p for ps in got.values() for p in ps if p.views is not None and p.posted_at]
    if not posts:
        raise ClipperError("No posts found. Pass --youtube @handle and/or --instagram name / --tiktok name.")
    now = utcnow()
    rows = to_rows(score_posts(posts, baselines_from_input(posts), now), "median")
    write_csv(rows, DATA_DIR / "my_performance.csv")
    prev = {f"{p['platform']}:{p['id']}": p["views"] for p in last_snapshot().get("posts", [])}
    snap = {"at": iso(now), "posts": [{"platform": r["platform"], "id": r["url"], "views": r["views"]} for r in rows]}
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY.open("a", encoding="utf-8") as f:
        f.write(json.dumps(snap) + "\n")
    gained = sum(r["views"] - prev.get(f"{r['platform']}:{r['url']}", r["views"]) for r in rows)
    print(f"\n  {len(rows)} of your posts.  Views gained since last run: {gained:,}" if prev else
          f"\n  {len(rows)} of your posts. (first run — gains show from tomorrow)")
    print("\n  Your outliers (vs your own median):")
    for r in rows[:5]:
        score = f"{r['outlier_score']:.1f}x" if r["outlier_score"] is not None else "n/a"
        print(f"   {score:>7}  {r['platform']:9} {r['views']:>10,} views  {r['caption'][:60]}")
    print(f"\n  wrote {DATA_DIR / 'my_performance.csv'}")
    return rows


__all__ = ["run", "add_args", "Path"]
