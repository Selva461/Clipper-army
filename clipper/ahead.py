"""Keep posting with the laptop OFF (volume mode).

YouTube: approved clips are uploaded now as private with status.publishAt, spaced `gap_h` apart (default 2 h,
max `per_day` a day), and YouTube itself makes each one public at its time (since 2 Nov 2026 unaudited API
projects are no longer locked to private: https://developers.google.com/youtube/data/revision_history).
Instagram: Meta's API can't schedule, so Instagram posts go out while the laptop is on, one at a time,
at least `gap_h` apart (see schedule.due_posts).

Queue rows go to status "scheduled" with posted_at = the publish time; once that has passed they count as
"published" (scoreboard, lessons). Per platform: "modes" in config/schedule.json (default: YouTube at fixed slots, Instagram volume).
"""
from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .common import ClipperError


def _local(dt: datetime) -> datetime:
    return dt.astimezone()  # naive = the laptop's own clock (IST); aware (UTC) is converted to it


def promote(now: datetime | None = None) -> int:
    """'scheduled' rows whose slot has passed -> 'published' (YouTube made them public by then)."""
    from .autopost import _queues, update_row
    now = _local(now or datetime.now())
    n = 0
    for qf in _queues():
        for r in list(csv.DictReader(qf.open(encoding="utf-8"))):
            if r["status"] == "scheduled" and r.get("posted_at"):
                try:
                    due = _local(datetime.fromisoformat(r["posted_at"]))
                except ValueError:
                    continue
                if due <= now and update_row(qf, r["folder"], r["platform"], {"status": "published"},
                                             only_if=("scheduled",)):
                    n += 1
    return n


def _mine(acc_id: str, platform: str, default: bool, statuses: tuple) -> list[datetime]:
    """posted_at of this account's rows with these statuses (local time)."""
    from .autopost import _queues
    out = []
    for qf in _queues():
        for r in csv.DictReader(qf.open(encoding="utf-8")):
            if r["status"] in statuses and r.get("posted_at") and (
                    r.get("account") == acc_id or (default and not r.get("account"))) and r["platform"] == platform:
                try:
                    out.append(_local(datetime.fromisoformat(r["posted_at"])))
                except ValueError:
                    pass
    return sorted(out)


def last_post(acc: dict) -> datetime | None:
    """When this account last went (or goes) public: the newest published or scheduled time."""
    from .accounts import for_platform
    first = for_platform(acc["platform"])[0]["id"] == acc["id"]
    t = _mine(acc["id"], acc["platform"], first, ("published", "scheduled"))
    return t[-1] if t else None


def volume_cfg(c: dict, platform: str) -> tuple[float, int]:
    v = c.get("volume") or {}
    gap = float((v.get("gap_h") or {}).get(platform, 2))
    per_day = int((v.get("per_day") or {}).get(platform, 6))
    return gap, per_day


def _taken(account: str, platform: str, default: bool) -> set[str]:
    from .autopost import _queues
    out = set()
    for qf in _queues():
        for r in csv.DictReader(qf.open(encoding="utf-8")):
            if r["status"] == "scheduled" and r.get("posted_at") and r["platform"] == platform and (
                    r.get("account") == account or (default and not r.get("account"))):
                out.add(_local(datetime.fromisoformat(r["posted_at"])).strftime("%Y-%m-%d %H:%M"))
    return out


def free_slots(acc: dict, days: int, now: datetime | None = None) -> list[datetime]:
    """This account's future slots for the next `days` days that no scheduled clip holds yet."""
    from .accounts import for_platform, lane_of
    from .schedule import _lanes_with_accounts, cfg, slots_for
    c, now = cfg(), now or datetime.now()
    _, lns = _lanes_with_accounts()
    order = list(lns)
    li = order.index(lane_of(acc)) if lane_of(acc) in order else 0
    first = for_platform(acc["platform"])[0]["id"] == acc["id"]
    taken = _taken(acc["id"], acc["platform"], first)
    from .schedule import mode_for
    if mode_for(c, acc["platform"]) == "volume":  # every gap_h hours, any time of day, max per_day a day
        gap, per_day = volume_cfg(c, acc["platform"])
        mine = _mine(acc["id"], acc["platform"], first, ("published", "scheduled"))
        mine = [m.replace(tzinfo=None) for m in mine]
        t = max([now + timedelta(minutes=20)] + [m + timedelta(hours=gap) for m in mine[-1:]])
        out, end = [], now + timedelta(days=days + 1)
        while t < end:
            if sum(1 for m in mine + out if m.date() == t.date()) < per_day:
                out.append(t)
                t += timedelta(hours=gap)
            else:
                t = datetime(t.year, t.month, t.day) + timedelta(days=1, hours=0, minutes=5)
        return out
    out = []
    for k in range(days + 1):
        day = sorted(slots_for(acc, li, c, now.date() + timedelta(days=k)))
        for s in spread(day):  # 3 clips on a 10-slot day -> first, last, middle, not three in a row
            if s > now + timedelta(minutes=20) and s.strftime("%Y-%m-%d %H:%M") not in taken:
                out.append(s)
    return out


def spread(items: list) -> list:
    """Items in an order that spreads any first n evenly: ends first, then midpoints (0, 9, 4, 2, 6, ...)."""
    if len(items) <= 2:
        return list(items)
    order, segs = [0, len(items) - 1], [(0, len(items) - 1)]
    while segs:
        a, b = segs.pop(0)
        if b - a > 1:
            m = (a + b) // 2
            order.append(m)
            segs += [(a, m), (m, b)]
    return [items[i] for i in order]


def plan(platform: str, days: int | None = None, now: datetime | None = None) -> list[dict]:
    """[{account, slot, row, queue}] oldest approved clip -> earliest free slot, per account."""
    from .accounts import for_platform
    from .autopost import ready
    from .schedule import cfg
    days = int(days if days is not None else cfg().get("schedule_ahead_days", 2))
    out = []
    for acc in for_platform(platform):
        first = for_platform(platform)[0]["id"] == acc["id"]
        todo = [t for t in ready(platform, account=acc["id"], default=first) if t[2]["status"] != "posting"]
        for (qf, _, row), slot in zip(todo, free_slots(acc, days, now)):
            out.append({"account": acc, "slot": slot, "row": row, "queue": qf})
    return out


def youtube(yes: bool, days: int | None = None, now: datetime | None = None) -> list[dict]:
    """Upload approved clips as private + publishAt = slot. yes=False only prints the plan."""
    from .accounts import _quota, project_key, record_post, settings, use
    from .autopost import configured, post_one, update_row
    from .publish_youtube import UploadLimit, paused
    done = []
    if yes and paused():
        print(f"  YouTube: PAUSED - {paused()['msg']}")
        return done
    items = plan("youtube", days, now)
    if not items:
        print("  YouTube: nothing approved to schedule (or every slot in range is taken)")
    for it in items:
        acc, row, slot, qf = it["account"], it["row"], it["slot"], it["queue"]
        name = Path(row["folder"]).name
        when = _local(slot)
        if not yes:
            print(f"  {acc['id']}: would schedule {name} for {when:%a %d %b %H:%M}")
            continue
        with use(acc):
            if not configured("youtube"):
                print(f"  {acc['id']}: not connected - skipped")
                break
            q, lim = _quota(), settings()
            if q["units"].get(project_key(acc), 0) + lim["yt_units_per_upload"] + lim["yt_units_per_thumbnail"] \
                    > lim["yt_daily_units"]:
                print(f"  {acc['id']}: YouTube API units used up for today - the rest waits for the next run")
                break
            if not update_row(qf, row["folder"], "youtube",
                              {"status": "posting", "posting_since": datetime.now(timezone.utc).isoformat(timespec="seconds")},
                              only_if=(row["status"],)):
                continue
            tries = str(int(row.get("tries") or 0) + 1)
            try:
                url, pid = post_one(row, privacy="private", publish_at=when.astimezone(timezone.utc))
            except UploadLimit as e:  # daily limit: clip goes back as it was, the rest waits for the pause to end
                update_row(qf, row["folder"], "youtube", {"status": row["status"], "error": str(e)[:300]})
                print(f"  {acc['id']}: PAUSED - {e}")
                break
            except (ClipperError, OSError) as e:
                update_row(qf, row["folder"], "youtube", {"status": "failed", "error": str(e)[:300], "tries": tries})
                print(f"  {acc['id']}: FAILED {name} ({str(e)[:200]})")
                continue
            record_post(acc)
            update_row(qf, row["folder"], "youtube", {"status": "scheduled", "posted_url": url, "post_id": pid,
                                                       "posted_at": when.isoformat(timespec="minutes"),
                                                       "tries": tries, "error": "", "account": acc["id"]})
            print(f"  {acc['id']}: scheduled {name} -> public {when:%a %d %b %H:%M} ({url})")
            done.append({"folder": name, "slot": when.isoformat(timespec="minutes"), "url": url})
    return done


def add_args(p) -> None:
    p.add_argument("--yes", action="store_true", help="really upload (otherwise just show the plan)")
    p.add_argument("--days", type=int, help="how many days ahead to fill (default: schedule.json schedule_ahead_days, 2)")


def run(args):
    promote()
    youtube(args.yes, args.days)
