"""Autopost: each run posts the next ready clip to YouTube and to Instagram, with its title/caption and a
thumbnail cut at the streamer's reaction. Windows Task Scheduler runs it at your posting slots.

  python -m clipper autopost                      dry run: shows what would post next, posts nothing
  python -m clipper autopost --yes                post one clip per platform now
  python -m clipper autopost --install youtube=15:30,19:30 instagram=12:30,18:30
                                                  schedule it: each platform at its own times (IST)
  python -m clipper autopost --scoreboard         48-hour numbers per clip, look and streamer

Instagram clips go out as Trial Reels: shown to non-followers first and shared to your followers
automatically if they do well (no tapping needed). Turn off with "ig_trial": false in config/daily.json.

Only clips that passed QA are posted. Every result (link or error) is written back to that day's queue.csv,
so nothing is ever posted twice; a failed post is retried at the next slot, at most 3 times.
"""
from __future__ import annotations

import csv
import os
import subprocess
import sys
from pathlib import Path

from .common import DATA_DIR, ROOT, ClipperError, env, read_json

PLATFORMS = ("youtube", "instagram")


def _queues() -> list[Path]:
    return sorted((ROOT / "posts").glob("*/queue.csv"), reverse=True)[:7]  # last week, newest first


def _save(qf: Path, rows: list[dict]) -> None:
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with qf.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def reaction_time(folder: Path, plat: str) -> float:
    """Output-video second of the streamer's reaction (the best still for a thumbnail)."""
    from .render import src_to_out
    try:
        edl = read_json(folder / f"edl_{plat}.json")
        beat = next((b for b in edl.get("beats", []) if b.get("role") == "reaction"), None)
        t = src_to_out(beat["t"], edl["segments"]) if beat else None
        if t is not None:
            return max(0.5, t)
    except (OSError, ValueError, KeyError):
        pass
    from .media import probe
    return max(0.5, float(probe(folder / f"{plat}.mp4").get("duration", 10)) * 0.6)


def thumbnail(folder: Path, plat: str) -> Path:
    from .media import save_frame
    out = folder / f"thumb_{plat}.jpg"
    if not out.exists():
        save_frame(folder / f"{plat}.mp4", reaction_time(folder, plat), out, width=1080)
    return out


def cap_hashtags(text: str, n: int) -> str:
    """Keep the first n hashtags (Instagram reportedly allows 5 now; YouTube shows 3 above the title)."""
    import re
    seen = 0

    def keep(m):
        nonlocal seen
        seen += 1
        return m.group(0) if seen <= n else ""
    return re.sub(r"[ \t]*#\w+", keep, text).strip()


def post_one(row: dict, *, privacy: str, ig_trial: bool = True) -> tuple[str, str]:
    """(link, post id)."""
    folder, plat = Path(row["folder"]), row["platform"]
    meta = read_json(folder / "post.json")["files"][plat]
    video = folder / row["video"]
    if plat == "youtube":
        from .publish_youtube import upload_short
        res = upload_short(video, meta["title"], cap_hashtags(meta.get("description", ""), 3),
                           thumbnail=thumbnail(folder, plat), privacy=privacy)
        return res["url"] + (f"  ({res['note']})" if res.get("note") else ""), res["id"]
    from .publish_instagram import publish_reel
    res = publish_reel(video, cap_hashtags(meta["caption"], 5), cover_ms=int(reaction_time(folder, plat) * 1000),
                       trial=ig_trial)
    return (res.get("permalink") or res["media_id"]) + ("  (trial reel)" if res.get("trial") else ""), res["media_id"]


SETTINGS = DATA_DIR / "app_settings.json"


def needs_approval() -> bool:
    """Control-panel switch: when on, only clips you approved get posted."""
    try:
        return bool(read_json(SETTINGS).get("require_approval"))
    except (OSError, ValueError):
        return False


LOCK = DATA_DIR / "queue.lock"


class _QueueLock:
    """Only one process edits a queue at a time (the panel, a scheduled run, a second click)."""

    def __enter__(self):
        import time
        LOCK.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(600):
            try:
                self.fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return self
            except FileExistsError:
                try:
                    if time.time() - LOCK.stat().st_mtime > 120:  # left behind by a crash
                        LOCK.unlink()
                        continue
                except OSError:
                    pass
                time.sleep(0.1)
        raise ClipperError("queue is busy, try again")

    def __exit__(self, *a):
        os.close(self.fd)
        try:
            LOCK.unlink()
        except OSError:
            pass


def update_row(qf: Path, folder: str, platform: str, changes: dict, only_if: tuple | None = None) -> bool:
    """Re-read the queue and change one row, so edits made meanwhile (a Skip, another post) are kept.
    only_if: apply only when the row's status is one of these (False otherwise)."""
    with _QueueLock():
        rows = list(csv.DictReader(qf.open(encoding="utf-8")))
        for r in rows:
            if r["folder"] == folder and r["platform"] == platform:
                if only_if and r["status"] not in only_if:
                    return False
                r.update(changes)
                _save(qf, rows)
                return True
    return False


def _stale_posting(row: dict) -> bool:
    from datetime import datetime, timezone
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(row.get("posting_since", ""))).total_seconds() > 7200
    except ValueError:
        return True


def ready(platform: str, only: str | None = None) -> list[tuple[Path, list[dict], dict]]:
    out = []
    ok = ("approved", "failed") if needs_approval() else ("ready", "approved", "failed")
    for qf in _queues():
        rows = list(csv.DictReader(qf.open(encoding="utf-8")))
        for row in rows:
            tries = int(row.get("tries") or 0)
            if (row["platform"] == platform and row["qa_passed"] == "True" and tries < 3
                    and (row["status"] in ok or (row["status"] == "posting" and _stale_posting(row)))
                    and (only is None or Path(row["folder"]).name == only)):
                out.append((qf, rows, row))
    return out


def configured(plat: str) -> bool:
    if plat == "youtube":
        from .publish_youtube import TOKEN
        return TOKEN.exists() and bool(env("YT_CLIENT_ID"))
    return bool(env("IG_USER_ID") and env("IG_ACCESS_TOKEN"))


def run_once(yes: bool, privacy: str, platforms=PLATFORMS, only: str | None = None) -> None:
    from .common import load_config
    try:
        ig_trial = load_config("daily.json").get("ig_trial", True)
    except Exception:  # config missing in tests
        ig_trial = True
    for plat in platforms:
        todo = ready(plat, only)
        if not configured(plat):
            print(f"  {plat}: not connected yet (see README: Autopost), skipped")
            continue
        if not todo:
            print(f"  {plat}: nothing ready")
            continue
        qf, rows, row = todo[-1]  # oldest ready clip first: keeps the posting order of the day
        title = read_json(Path(row["folder"]) / "post.json")["files"][plat].get("title") or Path(row["folder"]).name
        if not yes:
            print(f"  {plat}: would post {Path(row['folder']).name}  [{title[:60]}]  ({len(todo)} waiting)")
            continue
        from datetime import datetime, timezone
        now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
        # claim the row first: a second click or a scheduled run at the same moment then skips it
        if not update_row(qf, row["folder"], plat, {"status": "posting", "posting_since": now()},
                          only_if=(row["status"],)):
            print(f"  {plat}: {Path(row['folder']).name} is already being posted or was changed - skipped")
            continue
        tries = str(int(row.get("tries") or 0) + 1)
        try:
            url, pid = post_one(row, privacy=privacy, ig_trial=ig_trial)
            update_row(qf, row["folder"], plat, {"status": "published", "posted_url": url, "post_id": pid,
                                                 "posted_at": now(), "tries": tries, "error": ""})
            print(f"  {plat}: posted -> {url}")
        except (ClipperError, OSError) as e:
            update_row(qf, row["folder"], plat, {"status": "failed", "error": str(e)[:300], "tries": tries})
            print(f"  {plat}: FAILED ({str(e)[:300]}) - will retry next slot")


def install(specs: list[str]) -> None:
    """specs like ["youtube=15:30,19:30", "instagram=12:30,18:30"]: each platform posts at its own times."""
    py, logs = sys.executable, DATA_DIR / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        raise ClipperError("--install schedules with Windows Task Scheduler; on Mac/Linux add a cron line")
    for spec in specs:
        plat, _, times = spec.partition("=")
        if plat not in PLATFORMS or not times:
            raise ClipperError(f"bad slot spec {spec!r}: use youtube=HH:MM,HH:MM or instagram=HH:MM")
        bat = ROOT / f"run_autopost_{plat}.bat"
        bat.write_text(f'@echo off\ncd /d "{ROOT}"\n"{py}" -m clipper autopost --yes --platform {plat} '
                       f'>> "{logs / "autopost.log"}" 2>&1\n', encoding="utf-8")
        for i, at in enumerate(t.strip() for t in times.split(",")):
            name = f"ClipperArmy_{plat}_{i + 1}"
            subprocess.run(["schtasks", "/Create", "/SC", "DAILY", "/ST", at, "/TN", name, "/TR", f'"{bat}"', "/F"],
                           check=True)
            print(f"  scheduled {name} at {at}")
    print("  remove one later with: schtasks /Delete /TN ClipperArmy_youtube_1 /F")


def scoreboard(min_age_h: float = 48.0) -> list[dict]:
    """Fill 48-hour numbers into the queues, then show which looks and streamers win."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    board = []
    for qf in _queues():
        rows = list(csv.DictReader(qf.open(encoding="utf-8")))
        changed = False
        for row in rows:
            if row.get("status") != "published" or not row.get("post_id") or not row.get("posted_at"):
                continue
            age = (now - datetime.fromisoformat(row["posted_at"])).total_seconds() / 3600
            if age >= min_age_h and not row.get("views_48h") and configured(row["platform"]):
                try:
                    if row["platform"] == "youtube":
                        from .publish_youtube import stats
                        st = stats([row["post_id"]]).get(row["post_id"], {})
                    else:
                        from .publish_instagram import stats
                        st = stats(row["post_id"])
                    row["views_48h"] = str(st.get("views") if st.get("views") is not None else "n/a")
                    row["engagement_48h"] = str(sum(int(st.get(k) or 0) for k in ("likes", "comments", "shares", "saved")))
                    changed = True
                except (ClipperError, OSError) as e:
                    print(f"  stats for {row['post_id']} not available: {str(e)[:100]}")
            if row.get("views_48h"):
                board.append(row)
        if changed:
            _save(qf, rows)
    if not board:
        print("  scoreboard: no posts older than 48 h with numbers yet")
        return board
    groups: dict[str, list[int]] = {}
    for r in board:
        v = int(r["views_48h"]) if r["views_48h"].isdigit() else None
        if v is None:
            continue
        who = Path(r["folder"]).name.split("_")[1] if "_" in Path(r["folder"]).name else "?"
        for key in (f"{r['platform']} look {r.get('style') or '-'}", f"{r['platform']} streamer {who}"):
            groups.setdefault(key, []).append(v)
    print(f"  scoreboard ({len(board)} posts, median views at 48 h):")
    for key, vs in sorted(groups.items(), key=lambda kv: -sorted(kv[1])[len(kv[1]) // 2]):
        print(f"    {key:40} {sorted(vs)[len(vs) // 2]:>9,}  ({len(vs)} posts)")
    return board


def add_args(p) -> None:
    p.add_argument("--yes", action="store_true", help="really post (otherwise a dry run)")
    p.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"], help="YouTube only")
    p.add_argument("--platform", choices=PLATFORMS, help="post to this platform only")
    p.add_argument("--install", nargs="+", metavar="PLATFORM=HH:MM,HH:MM", help="schedule autopost per platform")
    p.add_argument("--only", metavar="CLIP_FOLDER", help="post this clip (folder name) instead of the oldest")
    p.add_argument("--scoreboard", action="store_true", help="48-hour numbers: which looks/streamers win")


def run(args):
    if args.install:
        return install(args.install)
    if args.scoreboard:
        return scoreboard()
    run_once(args.yes, args.privacy, (args.platform,) if args.platform else PLATFORMS, args.only)
    if args.yes:
        scoreboard()  # every posting run also collects the 48-hour numbers that are due
