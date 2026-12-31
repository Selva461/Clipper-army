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

from .common import DATA_DIR, ROOT, ClipperError, env, hidden_task, read_json

PLATFORMS = ("youtube", "instagram")


def _queues(days: int = 7) -> list[Path]:
    """Queues of the last `days` DATES, newest first (one date can have -more1..4 top-up folders)."""
    qs = sorted((ROOT / "posts").glob("*/queue.csv"), reverse=True)
    dates = sorted({q.parent.name[:10] for q in qs}, reverse=True)[:days]
    return [q for q in qs if q.parent.name[:10] in dates]


def _save(qf: Path, rows: list[dict]) -> None:
    from .common import replace_file, tmp_for
    keys = list(dict.fromkeys(k for r in rows for k in r))
    tmp = tmp_for(qf)
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    replace_file(tmp, qf)


def reaction_time(folder: Path, plat: str) -> float:
    """Output-video second of the streamer's reaction (the best still for a thumbnail)."""
    try:
        ct = ((read_json(folder / "post.json").get("packaging") or {}).get("cover_t") or {}).get(plat)
        if ct is not None and (folder / f"cover_{plat}.jpg").exists():
            return float(ct)
    except (OSError, ValueError):
        pass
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
    cover = folder / f"cover_{plat}.jpg"  # packaging.py: best face frame + cover text
    if cover.exists():
        return cover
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


def qa_gate(folder: Path, plat: str) -> None:
    """The LATEST render decides: a panel re-render updates <platform>.qa.json, not the queue.
    A failed nudity check blocks the post unless you pressed 'Override nudity check' for this clip."""
    try:
        rep = read_json(folder / f"{plat}.qa.json")
    except (OSError, ValueError):
        return
    override = (folder / "nudity_override.json").exists()
    bad = [c for c in rep.get("checks", []) if not c.get("ok") and c.get("level", "error") == "error"
           and not (override and str(c.get("check", "")).startswith("no nudity"))]
    if bad:
        raise ClipperError("QA failed on the latest render: " + "; ".join(f"{c['check']} ({c['detail']})" for c in bad)
                           + ". Skip it" + ("" if override else " (or press 'Override nudity check' if you are sure)"))


def qa_ok(row: dict) -> bool:
    """Passed QA, or failed ONLY the nudity check and you pressed 'Override nudity check' (latest render decides)."""
    if row.get("qa_passed") == "True":
        return True
    folder = Path(row["folder"])
    if not (folder / "nudity_override.json").exists() or not (folder / f"{row['platform']}.qa.json").exists():
        return False
    try:
        qa_gate(folder, row["platform"])
        return True
    except ClipperError:
        return False


def post_one(row: dict, *, privacy: str, ig_trial: bool = True, publish_at=None) -> tuple[str, str]:
    """(link, post id)."""
    folder, plat = Path(row["folder"]), row["platform"]
    meta = read_json(folder / "post.json")["files"][plat]
    video = folder / row["video"]
    from .common import load_config
    if load_config("daily.json").get("lint", True):  # title/caption checks: credit, slurs, length, old-as-new
        from .lint import gate
        gate(folder, plat)
    qa_gate(folder, plat)
    if plat == "youtube":
        from .publish_youtube import upload_short
        res = upload_short(video, meta["title"], cap_hashtags(meta.get("description", ""), 3),
                           thumbnail=thumbnail(folder, plat), privacy=privacy, publish_at=publish_at)
        return res["url"] + (f"  ({res['note']})" if res.get("note") else ""), res["id"]
    from .publish_instagram import publish_reel
    res = publish_reel(video, cap_hashtags(meta["caption"], 5), cover_ms=int(reaction_time(folder, plat) * 1000),
                       trial=ig_trial)
    return (res.get("permalink") or res["media_id"]) + ("  (trial reel)" if res.get("trial") else ""), res["media_id"]


SETTINGS = DATA_DIR / "app_settings.json"


def needs_approval() -> bool:
    """Control-panel switch: when on, only clips you approved get posted.
    Forced on until data/models/nsfw.onnx exists AND data/models/nsfw.trusted marks it trusted."""
    from .nsfw import MODEL
    if not (MODEL.exists() and (MODEL.parent / "nsfw.trusted").exists()):
        return True  # nudity check missing or not trusted yet: you approve every clip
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


def ready(platform: str, only: str | None = None, account: str | None = None,
          default: bool = True) -> list[tuple[Path, list[dict], dict]]:
    """In posting order: oldest day first, then the day's rows in queue order.
    account: only that account's rows (rows with no account belong to the platform's first account)."""
    out = []
    ok = ("approved", "failed") if needs_approval() else ("ready", "approved", "failed")
    for qf in reversed(_queues()):
        rows = list(csv.DictReader(qf.open(encoding="utf-8")))
        for row in rows:
            tries = int(row.get("tries") or 0)
            if (row["platform"] == platform and qa_ok(row) and tries < 3
                    and (row["status"] in ok or (row["status"] == "posting" and _stale_posting(row)))
                    and (only is None or Path(row["folder"]).name == only)
                    and (account is None or row.get("account") == account or (default and not row.get("account")))):
                out.append((qf, rows, row))
    return out


IG_MAX_S = 30.5  # Avles 1 Dec: skip long Instagram reels


def _lint_errors(row: dict) -> list[str]:
    """Errors that make post_one refuse this clip. Checked before picking, so one blocked clip
    can't use up every slot of the night while good clips wait behind it."""
    try:
        from .common import load_config
        if not load_config("daily.json").get("lint", True):
            return []
    except Exception:  # config missing in tests
        pass
    from .lint import check_folder
    try:
        errs = check_folder(Path(row["folder"]), row["platform"])[0]
    except (ClipperError, OSError, KeyError, ValueError):
        return []  # unreadable post.json: let post_one report it as before
    if row["platform"] == "instagram":  # Meta's API upload fails on reels over ~30 s (since mid-Nov 2026)
        from .memes import _duration
        d = _duration(Path(row["folder"]) / (row.get("video") or "instagram.mp4"))
        if d > IG_MAX_S:
            errs = [*errs, f"{d:.0f}s is too long for Instagram (max {IG_MAX_S:.0f}s) - re-cut or Skip"]
    return errs


def configured(plat: str) -> bool:
    if plat == "youtube":
        from .publish_youtube import TOKEN
        return TOKEN.exists() and bool(env("YT_CLIENT_ID"))
    return bool(env("IG_USER_ID") and env("IG_ACCESS_TOKEN"))


def run_once(yes: bool, privacy: str, platforms=PLATFORMS, only: str | None = None,
             account: str | None = None) -> None:
    from .accounts import for_platform, get
    accs = [get(account)] if account else [a for p in platforms for a in for_platform(p)]
    for acc in accs:
        first = for_platform(acc["platform"])[0]["id"] == acc["id"]
        _run_account(acc, yes, privacy, only, first)


def _run_account(acc: dict, yes: bool, privacy: str, only: str | None, first: bool) -> None:
    from .accounts import can_post, record_post, use
    from .common import load_config
    try:
        ig_trial = load_config("daily.json").get("ig_trial", True)
    except Exception:  # config missing in tests
        ig_trial = True
    plat, name = acc["platform"], acc["id"]
    with use(acc):
        todo = ready(plat, only, account=name, default=first)
        if not configured(plat):
            print(f"  {name}: not connected yet (see README: Autopost / accounts), skipped")
            return
        keep = []
        for t in todo:
            errs = _lint_errors(t[2])
            if errs:
                print(f"  {name}: passing over {Path(t[2]['folder']).name} ({'; '.join(errs)}) - fix or Skip it in the panel")
            else:
                keep.append(t)
        todo = keep
        if not todo:
            print(f"  {name}: nothing ready")
            return
        if plat == "youtube":
            from .publish_youtube import paused
            p = paused()
            if p:
                print(f"  {name}: PAUSED - {p['msg']}")
                return
        ok, why = can_post(acc)
        if not ok:
            print(f"  {why} - waits for the next slot")
            return
        qf, rows, row = todo[0]  # oldest ready clip first: keeps the posting order of the day
        title = read_json(Path(row["folder"]) / "post.json")["files"][plat].get("title") or Path(row["folder"]).name
        if not yes:
            print(f"  {name}: would post {Path(row['folder']).name}  [{title[:60]}]  ({len(todo)} waiting)")
            return
        from datetime import datetime, timezone
        now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
        # claim the row first: a second click or a scheduled run at the same moment then skips it
        if not update_row(qf, row["folder"], plat, {"status": "posting", "posting_since": now()},
                          only_if=(row["status"],)):
            print(f"  {name}: {Path(row['folder']).name} is already being posted or was changed - skipped")
            return
        tries = str(int(row.get("tries") or 0) + 1)
        try:
            url, pid = post_one(row, privacy=privacy, ig_trial=ig_trial)
            record_post(acc)
            update_row(qf, row["folder"], plat, {"status": "published", "posted_url": url, "post_id": pid,
                                                 "posted_at": now(), "tries": tries, "error": "", "account": name})
            print(f"  {name}: posted -> {url}")
        except (ClipperError, OSError) as e:
            from .publish_instagram import ReconnectNeeded
            from .publish_youtube import UploadLimit
            if not isinstance(e, (ReconnectNeeded, UploadLimit)):
                update_row(qf, row["folder"], plat, {"status": "failed", "error": str(e)[:300], "tries": tries})
                print(f"  {name}: FAILED ({str(e)[:300]}) - will retry next slot")
                return
            # dead login / daily upload limit: put the clip back as it was (no retry counted) and stop
            update_row(qf, row["folder"], plat, {"status": row["status"], "error": str(e)[:300]})
            print(f"  {name}: STOPPED - {e}")
            return


def install(specs: list[str]) -> None:
    """specs like ["youtube=15:30,19:30", "instagram=12:30,18:30"]: each platform posts at its own times."""
    py, logs = sys.executable, DATA_DIR / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        raise ClipperError("--install schedules with Windows Task Scheduler; on Mac/Linux add a cron line")
    for spec in specs:
        plat, _, times = spec.partition("=")
        from .accounts import load as _accs
        acc_ids = [a["id"] for a in _accs()]
        if (plat not in PLATFORMS and plat not in acc_ids) or not times:
            raise ClipperError(f"bad slot spec {spec!r}: use youtube=HH:MM,HH:MM, instagram=HH:MM or <account>=HH:MM")
        flag = f"--platform {plat}" if plat in PLATFORMS else f"--account {plat}"
        bat = ROOT / f"run_autopost_{plat}.bat"
        bat.write_text(f'@echo off\ncd /d "{ROOT}"\n"{py}" -m clipper autopost --yes {flag} '
                       f'>> "{logs / "autopost.log"}" 2>&1\n', encoding="utf-8")
        for i, at in enumerate(t.strip() for t in times.split(",")):
            name = f"ClipperArmy_{plat}_{i + 1}"
            subprocess.run(["schtasks", "/Create", "/SC", "DAILY", "/ST", at, "/TN", name, "/TR",
                            '"{}" {}'.format(*hidden_task(bat)), "/F"], check=True)
            print(f"  scheduled {name} at {at}")
    print("  remove one later with: schtasks /Delete /TN ClipperArmy_youtube_1 /F")


def _fill_48h(row: dict) -> None:
    try:
        if row["platform"] == "youtube":
            from .publish_youtube import stats
            st = stats([row["post_id"]]).get(row["post_id"], {})
        else:
            from .publish_instagram import stats
            st = stats(row["post_id"])
        row["views_48h"] = str(st.get("views") if st.get("views") is not None else "n/a")
        row["engagement_48h"] = str(sum(int(st.get(k) or 0) for k in ("likes", "comments", "shares", "saved")))
    except (ClipperError, OSError) as e:
        print(f"  stats for {row['post_id']} not available: {str(e)[:100]}")


def scoreboard(min_age_h: float = 48.0) -> list[dict]:
    """Fill 48-hour numbers into the queues, then show which looks and streamers win."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    board = []
    for qf in _queues():
        rows = list(csv.DictReader(qf.open(encoding="utf-8")))
        for row in rows:
            if row.get("status") != "published" or not row.get("post_id") or not row.get("posted_at"):
                continue
            age = (now - datetime.fromisoformat(row["posted_at"])).total_seconds() / 3600
            if age >= min_age_h and not row.get("views_48h"):
                from .accounts import for_platform, get, use
                try:
                    acc = get(row["account"]) if row.get("account") else for_platform(row["platform"])[0]
                except (ClipperError, IndexError):
                    continue
                with use(acc):
                    if not configured(row["platform"]):
                        continue
                    _fill_48h(row)
                    if row.get("views_48h"):  # update_row: keeps posts/skips made while stats were fetched
                        update_row(qf, row["folder"], row["platform"], {k: row.get(k, "") for k in
                                                                        ("views_48h", "engagement_48h")})
            if row.get("views_48h"):
                board.append(row)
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
    p.add_argument("--account", help="post for this account only (config/accounts.json)")
    p.add_argument("--scoreboard", action="store_true", help="48-hour numbers: which looks/streamers win")


def run(args):
    if args.install:
        return install(args.install)
    if args.scoreboard:
        return scoreboard()
    run_once(args.yes, args.privacy, (args.platform,) if args.platform else PLATFORMS, args.only,
             getattr(args, "account", None))
    if args.yes:
        scoreboard()  # every posting run also collects the 48-hour numbers that are due
