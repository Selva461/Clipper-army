"""Remove the red "angle" banner ("One of the most-clipped ... moments ever") from clips still waiting
to post: python -m clipper no-banner [--days 14] [--dry-run]

Only rows not yet published / scheduled / posting are touched. Each video is re-rendered from its EDL
without the banner into a temp file first; the old video is kept once as <platform>.mp4.bak.
New clips stop getting the banner with "angle": false in config/daily.json."""
from __future__ import annotations

import csv
import shutil
from pathlib import Path

from .common import ROOT, read_json, write_json

DONE = {"published", "scheduled", "posting"}


def todo(days: int = 14) -> list[tuple[Path, str]]:
    out = []
    for qf in sorted((ROOT / "posts").glob("*/queue.csv"), reverse=True)[:days]:
        for r in csv.DictReader(qf.open(encoding="utf-8")):
            if r.get("status") in DONE or r.get("posted_url"):
                continue
            d = Path(r["folder"])
            if not d.is_absolute():
                d = ROOT / d
            ep = d / f"edl_{r['platform']}.json"
            if ep.exists() and (read_json(ep).get("angle_text") or "").strip():
                out.append((ep, r["platform"]))
    return out


def strip(ep: Path, plat: str, dry: bool = False) -> str:
    from .render import render
    edl = read_json(ep)
    d = ep.parent
    msg = f"{d.parent.name}/{d.name} {plat}: \"{edl.get('angle_text')}\""
    if dry:
        return "would remove " + msg
    src = (edl.get("source") or {}).get("file")
    src_path = Path(src) if src and (Path(src).is_absolute() or Path(src).exists()) else d / (src or "clip_source.mp4")
    if not src_path.exists():
        return f"SKIPPED (source video gone) {msg}"
    new = {**edl, "angle_text": None, "angle": False}
    tmp = d / f"{plat}.noangle.mp4"
    rep = render(new, src_path, tmp, platform=plat)
    if not tmp.exists():
        return f"FAILED render {msg}"
    vid = d / f"{plat}.mp4"
    if vid.exists() and not (d / f"{plat}.mp4.bak").exists():
        shutil.copy2(vid, d / f"{plat}.mp4.bak")
    shutil.move(str(tmp), str(vid))
    write_json(ep, new)
    try:
        post = read_json(d / "post.json")
        post.pop("angle", None)
        post["angle_off"] = True
        write_json(d / "post.json", post)
    except (OSError, ValueError):
        pass
    return f"{'ok' if rep.get('passed') else 'ok (QA warnings)'} removed {msg}"


def add_args(p) -> None:
    p.add_argument("--days", type=int, default=14)
    p.add_argument("--dry-run", action="store_true")


def run(args) -> None:
    jobs = todo(args.days)
    print(f"  {len(jobs)} waiting video(s) have the red banner")
    for ep, plat in jobs:
        try:
            print("  " + strip(ep, plat, args.dry_run))
        except Exception as e:  # noqa: BLE001 - one bad clip must not stop the rest
            print(f"  FAILED {ep.parent.name} {plat}: {type(e).__name__}: {e}")
