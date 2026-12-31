"""ONE CLICK a day: `python -m clipper today` does everything that is due, and catches up when the laptop
was off.

  python -m clipper today              make today's clips per lane (if not made), post every slot that is
                                       due, run the weekly reviews that are due, print campaign links to submit
  python -m clipper today --dry-run    show what it WOULD do, change nothing
  python -m clipper today --show       print the timetable (IST) and save reports/timetable.md
  python -m clipper today --install    Windows: one task that runs `today` every 30 min + at logon, and
                                       runs a missed run as soon as the laptop is on (StartWhenAvailable)

config/schedule.json (copy config/schedule.example.json; without it the defaults below are used). Times are
the laptop's local time (IST). The US evening (7-11 PM Eastern) is 5:30-9:30 AM IST, so posts go out then.

Catch-up rules (laptop is mostly off):
  * clips: made on the first run of the day, whatever the hour.
  * posts: every slot whose time has passed counts as due. Each run posts at most `max_posts_per_run` per
    account, so a late start spreads the backlog over the next runs instead of dumping 3 posts at once.
    late_posts "hold" = after the window closes, missed slots wait for tomorrow's window instead.
  * lessons (weekly) and the campaign report (twice weekly) run on their day, or on the first day after it
    if the laptop was off that day.
Approve mode still applies: with it on (control panel), only clips you approved get posted.
"""
from __future__ import annotations

import csv
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .common import CONFIG_DIR, DATA_DIR, ROOT, ClipperError, hidden_task, read_json, write_json, write_text

STATE = DATA_DIR / "schedule_state.json"
YT_SLOTS = ["04:30", "04:50", "05:10", "05:30", "05:50", "06:10", "06:30", "06:50", "07:10", "07:30"]  # IST
DEFAULT = {
    "clips_per_lane": 2,
    "window": ["04:30", "09:30"],
    "slots": {"instagram": ["05:30", "08:00"], "youtube": YT_SLOTS},  # YouTube: 6-9 PM US Eastern, 20 min apart, taken spread out (Avles 30 Nov)
    "stagger_min": 6,
    "late_posts": "post",
    "max_posts_per_run": 1,
    "privacy": "public",
    "schedule_ahead": True,       # YouTube: upload approved clips now, YouTube publishes them at their time (laptop can be off)
    "schedule_ahead_days": 2,
    "mode": "volume",             # volume: post any time, gap_h apart, max per_day; "slots": only at the slots above
    "modes": {"youtube": "slots", "instagram": "volume"},  # per platform (Avles 30 Nov); overrides "mode"
    # test phase (Avles 30 Nov): every approved clip is posted. YouTube max 10 a day (the slots above);
    # Instagram 30+ min apart inside the session; what doesn't fit waits for the next night.
    "volume": {"gap_h": {"youtube": 5, "instagram": 0.5}, "per_day": {"youtube": 10, "instagram": 5}},
    "instagram_window": ["23:00", "01:00"],  # Instagram posts live only in your 11 PM-1 AM session, per_day a night
    # optional: {"from": "YYYY-MM-DD", "slots": {...}, "per_day": {...}, "gap_h": {...}} switches settings on a date.
    # Re-check the hours against Studio/Insights after 2 weeks (item H: the Sunday report's "posted HH:00" rows).
    "ramp": {},
    "lessons_day": "Sun",
    "report_days": ["Mon", "Thu"],
    "pitch": {"streamer": "", "start": "", "free_days": 21},
}

# 2-3 weeks of free clips, then the pitch (playbook: retainers come from mid-size streamers, not the giants)
PITCH = [
    (1, "Pick ONE mid-size streamer (5k-50k live viewers, no clipper team, clips not flooding Shorts). Add them as a lane."),
    (2, "Post 2 clips a day of them on that lane. Credit them in caption line 1. No pitch yet."),
    (7, "Week 1 numbers: views per clip, best clip, follows. Screenshot your best clip's analytics."),
    (10, "Engage: reply to their posts / Discord as a fan. Tag them on your best clip."),
    (14, "Week 2 numbers. If 3+ clips beat 10k views, you have proof. If not, swap streamer and restart day 1."),
    (17, "Write the pitch: Proof (your 3 best clips + total views), Promise (X clips a week on your pages), Plan (price)."),
    (19, "Send the pitch (DM + email from their channel's About). Offer: 1 week free on their own channel, then a monthly fee."),
    (21, "Follow up once. Yes = client #1. No = ask what would change their mind, keep clipping, next streamer."),
]


def cfg() -> dict:
    f = CONFIG_DIR / "schedule.json"
    out = {**DEFAULT}
    if f.exists():
        out.update({k: v for k, v in read_json(f).items() if not k.startswith("_")})
    ramp = out.get("ramp") or {}
    if ramp.get("from") and date.today().isoformat() >= ramp["from"]:
        out["slots"] = {**out["slots"], **(ramp.get("slots") or {})}
        vol = out.get("volume") or {}
        out["volume"] = {**vol, "per_day": {**(vol.get("per_day") or {}), **(ramp.get("per_day") or {})},
                         "gap_h": {**(vol.get("gap_h") or {}), **(ramp.get("gap_h") or {})}}
    return out


def mode_for(c: dict, platform: str) -> str:
    return (c.get("modes") or {}).get(platform) or c.get("mode", "volume")


def window_start(now: datetime, win: list[str]) -> datetime | None:
    """Start of the posting window `now` is in (it may run past midnight, e.g. 23:00-02:00), else None."""
    start = _at(now.date(), win[0])
    length = (_at(now.date(), win[1]) - start) % timedelta(days=1)
    if start > now:
        start -= timedelta(days=1)
    return start if now <= start + length else None


def _state() -> dict:
    try:
        return read_json(STATE)
    except (OSError, ValueError):
        return {}


def _hm(s: str) -> tuple[int, int]:
    h, m = s.split(":")
    return int(h), int(m)


def _at(day: date, hm: str, plus_min: int = 0) -> datetime:
    h, m = _hm(hm)
    return datetime(day.year, day.month, day.day, h, m) + timedelta(minutes=plus_min)


def _lanes_with_accounts():
    from .accounts import lane_of, lanes, load
    accs = load()
    lns = {k: v for k, v in lanes().items() if v.get("enabled", True) and v.get("streamers")
           and any(lane_of(a) == k for a in accs)}
    return accs, lns


def slots_for(acc: dict, lane_idx: int, c: dict, day: date) -> list[datetime]:
    """This account's post times today. Lanes are staggered a few minutes apart so 10 accounts don't hit the
    API in the same minute; an account can set its own "slots": ["05:45", ...]."""
    times = acc.get("slots") or c["slots"].get(acc["platform"]) or []
    off = 0 if acc.get("slots") else lane_idx * int(c.get("stagger_min", 0))
    return [_at(day, t, off) for t in times]


def due_posts(acc: dict, lane_idx: int, c: dict, now: datetime, posted_today: int) -> int:
    win_end = _at(now.date(), c["window"][1])
    sl = slots_for(acc, lane_idx, c, now.date())
    if c.get("late_posts") == "hold" and now > win_end:
        sl = [s for s in sl if s > win_end]  # missed window slots wait for tomorrow
    due = sum(1 for s in sl if s <= now) - posted_today
    return max(0, min(due, int(c.get("max_posts_per_run", 1))))


def weekly_due(last: str | None, today: date, days: list[str], every: int) -> bool:
    """Due on one of `days`, or on the first day the laptop is on after a missed one."""
    if not last:
        return today.strftime("%a") in days
    gap = (today - date.fromisoformat(last)).days
    if gap <= 0:
        return False
    return (today.strftime("%a") in days and gap >= min(every, 3)) or gap > every


def pitch_today(c: dict, today: date) -> str | None:
    p = c.get("pitch") or {}
    if not p.get("streamer") or not p.get("start"):
        return None
    n = (today - date.fromisoformat(p["start"])).days + 1
    if n < 1 or n > int(p.get("free_days", 21)):
        return None
    step = [t for d, t in PITCH if d <= n][-1]
    return f"pitch plan for {p['streamer']}, day {n}/{p.get('free_days', 21)}: {step}"


def pending_submits(hours: float = 24) -> list[str]:
    from .campaigns import for_streamer
    now, out = datetime.now(timezone.utc), []
    from .autopost import _queues
    for qf in _queues(6):
        for r in csv.DictReader(qf.open(encoding="utf-8")):
            if r.get("status") != "published" or r.get("submitted"):
                continue
            try:
                post = read_json(Path(r["folder"]) / "post.json")
                age = (now - datetime.fromisoformat(r["posted_at"])).total_seconds() / 3600
            except (OSError, ValueError, KeyError):
                continue
            camp = for_streamer(post.get("streamer"), manual=True)
            if camp and age <= hours:
                late = "  LATE (>30 min)" if age > 0.5 else ""
                out.append(f"[{camp['name']}] {r.get('posted_url')}  -> {camp.get('where', 'campaign page')}{late}")
    return out


# --------------------------------------------------------------------------------------------- run
def today(dry: bool = False, now: datetime | None = None) -> dict:
    from .accounts import _quota, for_platform, lane_of
    c, st = cfg(), _state()
    now = now or datetime.now()
    d = now.date().isoformat()
    did = {"made": [], "posted": [], "weekly": [], "submit": [], "pitch": None}
    accs, lns = _lanes_with_accounts()
    order = list(lns)

    # 1) make today's clips, lane by lane (each lane only from its own streamers)
    if (st.get("made") or {}).get(d) and not lns:  # no lanes: top up to daily.json clips_per_day (max 2 extra runs)
        target = _daily_clips() or c["clips_per_lane"]
        have, tops = clips_made(d), int((st.get("topups") or {}).get(d, 0))
        try:
            from .common import load_config
            max_tops = int(load_config("daily.json").get("max_topups", 4))
        except Exception:  # noqa: BLE001
            max_tops = 4
        if have >= target or tops >= max_tops or dry:
            print(f"  clips for {d}: already made ({have} of {target}"
                  + (f", topped up {tops} times already, sources are dry today" if have < target and tops >= max_tops else "") + ")")
        else:
            from .daily import run_daily
            print(f"\n=== make {d}: {have} of {target} made, topping up {target - have} more")
            try:
                run_daily(day=f"{d}-more{tops + 1}", clips=target - have)
                did["made"].append("all")
            except ClipperError as e:
                print(f"  top-up FAILED ({e})")
            st.setdefault("topups", {})[d] = tops + 1
            st["topups"] = dict(sorted(st["topups"].items())[-14:])
            write_json(STATE, st)
    elif (st.get("made") or {}).get(d):
        print(f"  clips for {d}: already made")
    else:
        from .daily import run_daily
        for name, ln in (lns.items() if lns else [("all", {})]):
            n = int(ln.get("clips_per_day") or (0 if lns else _daily_clips()) or c["clips_per_lane"])
            print(f"\n=== make {d} lane {name}: {n} clip(s)")
            if dry:
                did["made"].append(name)
                continue
            try:
                run_daily(day=f"{d}-{name}" if lns else d, clips=n,
                          streamers_only=list(ln["streamers"]) if lns else None)
                did["made"].append(name)
            except ClipperError as e:  # one lane failing never stops the other nine
                print(f"  lane {name}: FAILED ({e}) - the other lanes carry on")
        if not dry:
            st.setdefault("made", {})[d] = True
            st["made"] = dict(sorted(st["made"].items())[-14:])
            write_json(STATE, st)

    # 2) post every slot that is due (catch-up, max N per account per run)
    from .autopost import _run_account
    from . import ahead
    ahead.promote(now)
    if c.get("schedule_ahead"):  # YouTube publishes these itself at the slot, laptop on or off
        print("\n=== schedule YouTube ahead")
        did["scheduled"] = ahead.youtube(not dry, int(c.get("schedule_ahead_days", 2)), now)
    q = _quota()
    for acc in accs:
        if c.get("schedule_ahead") and acc["platform"] == "youtube":
            continue  # its slots are filled by the scheduled uploads above
        li = order.index(lane_of(acc)) if lane_of(acc) in order else 0
        first = for_platform(acc["platform"])[0]["id"] == acc["id"]
        if mode_for(c, acc["platform"]) == "volume":  # as soon as possible, but gap_h after this account's last post
            gap, per_day = ahead.volume_cfg(c, acc["platform"])
            last = ahead.last_post(acc)
            done = q["posts"].get(acc["id"], 0)
            win = c.get(f"{acc['platform']}_window")
            if win:  # count this night's posts (the window can cross midnight)
                start = window_start(now, win)
                done = per_day if start is None else sum(
                    1 for t in ahead._mine(acc["id"], acc["platform"], first, ("published",))
                    if t.replace(tzinfo=None) >= start)
            n = int(done < per_day and (last is None or now - last.replace(tzinfo=None) >= timedelta(hours=gap)))
        else:
            n = due_posts(acc, li, c, now, q["posts"].get(acc["id"], 0))
        for _ in range(n):
            _run_account(acc, not dry, c["privacy"], None, first)
            did["posted"].append(acc["id"])

    # 3) weekly reviews (Hormozi: weekly top-12 vs bottom-12; Propaganda: twice-weekly report)
    import argparse
    if weekly_due(st.get("lessons"), now.date(), [c["lessons_day"]], 7):
        did["weekly"].append("lessons")
        if not dry:
            from . import lessons
            try:
                lessons.run(argparse.Namespace())
            except (ClipperError, OSError) as e:
                print(f"  lessons: skipped ({e})")
            st["lessons"] = d
    if weekly_due(st.get("report"), now.date(), c["report_days"], 4):
        did["weekly"].append("report")
        if not dry:
            from .campaigns import run_report
            try:
                run_report(argparse.Namespace(days=7))
            except (ClipperError, OSError) as e:
                print(f"  report: skipped ({e})")
            st["report"] = d
    if not dry:
        write_json(STATE, st)

    # 4) money: links to submit (campaigns pay only for submitted links, ~30 min window)
    did["submit"] = pending_submits()
    did["pitch"] = pitch_today(c, now.date())
    print("\n  SUBMIT NOW:" if did["submit"] else "\n  nothing to submit to campaigns")
    for s in did["submit"]:
        print("   - " + s)
    if did["pitch"]:
        print("\n  TODAY " + did["pitch"])
    nxt = next_slot(c, accs, order, now)
    if nxt:
        print(f"\n  next post slot: {nxt:%H:%M} ({'today' if nxt.date() == now.date() else 'tomorrow'})")
    return did


def clips_made(d: str) -> int:
    """Clips made on day d (every posts/<d>... folder: the first run and its top-ups)."""
    folders = set()
    for qf in (ROOT / "posts").glob(f"{d}*/queue.csv"):
        try:
            folders |= {r["folder"] for r in csv.DictReader(qf.open(encoding="utf-8"))}
        except (OSError, KeyError):
            continue
    return len(folders)


def instagram_due(now: datetime | None = None) -> bool:
    """For the panel's clock: True when an Instagram clip should go out now. Same rules as `today`:
    inside instagram_window, gap_h since the last post, under per_day this night, and an approved clip
    that lint lets through (so it never fires just to print "nothing ready")."""
    from .accounts import can_post, for_platform
    from .ahead import _mine, last_post, volume_cfg
    from .autopost import _lint_errors, configured, ready
    c, now = cfg(), now or datetime.now()
    win = c.get("instagram_window")
    if not c.get("panel_autopost", True) or mode_for(c, "instagram") != "volume" or not win:
        return False
    start = window_start(now, win)
    if start is None or not configured("instagram"):
        return False
    gap, per_day = volume_cfg(c, "instagram")
    for i, acc in enumerate(for_platform("instagram")):
        last = last_post(acc)
        if last and now - last.replace(tzinfo=None) < timedelta(hours=gap):
            continue
        done = sum(1 for t in _mine(acc["id"], "instagram", i == 0, ("published",)) if t.replace(tzinfo=None) >= start)
        if done >= per_day or not can_post(acc)[0]:
            continue
        if any(not _lint_errors(r) for _, _, r in ready("instagram", account=acc["id"], default=i == 0)):
            return True
    return False


def youtube_due(now: datetime | None = None) -> bool:
    """For the panel's clock: approved YouTube clips are waiting and a 6-9 PM ET slot is free
    (1 Dec: 16 approved clips sat unscheduled for a day because only "Run today" scheduled them)."""
    from .ahead import plan
    from .autopost import _lint_errors, configured
    from .publish_youtube import paused
    c = cfg()
    if not c.get("panel_autopost", True) or not c.get("schedule_ahead") or paused() or not configured("youtube"):
        return False
    return any(not _lint_errors(it["row"]) for it in plan("youtube", None, now))


def _daily_clips() -> int:
    """No lanes set up: one 'all' run makes daily.json's clips_per_day (what you set there)."""
    try:
        return int(read_json(CONFIG_DIR / "daily.json").get("clips_per_day") or 0)
    except (OSError, ValueError, TypeError):
        return 0


def next_slot(c: dict, accs: list[dict], order: list[str], now: datetime) -> datetime | None:
    from .accounts import lane_of
    cands = []
    if c.get("mode", "volume") == "volume":  # Instagram: as soon as the gap since its last post has passed
        from .ahead import last_post, volume_cfg
        for a in accs:
            if a["platform"] != "instagram":
                continue
            gap, _ = volume_cfg(c, "instagram")
            last = last_post(a)
            t = max(now, (last.replace(tzinfo=None) + timedelta(hours=gap)) if last else now)
            cands.append(t)
        return min(cands) if cands else None
    for day in (now.date(), now.date() + timedelta(days=1)):
        for a in accs:
            li = order.index(lane_of(a)) if lane_of(a) in order else 0
            cands += [s for s in slots_for(a, li, c, day) if s > now]
    return min(cands) if cands else None


# ------------------------------------------------------------------------------------- timetable
def table(c: dict | None = None) -> str:
    c = c or cfg()
    accs, lns = _lanes_with_accounts()
    from .accounts import lane_of
    order = list(lns)
    try:
        from .campaigns import load as camps
        cl = camps() or read_json(CONFIG_DIR / "campaigns.example.json")["campaigns"]
    except Exception:
        cl = []
    d = date.today()
    L = ["# Clipper Army timetable (IST, laptop time)", "",
         f"Posting window {c['window'][0]}-{c['window'][1]} IST = US evening (7-11 PM Eastern). "
         f"{c['clips_per_lane']} clips per lane per day.", "",
         "## Daily", "",
         "| IST | what | command |", "|---|---|---|",
         "| first time the laptop is on | make today's clips, every lane (about 5-10 min per clip) | `today` (automatic) |",
         f"| {c['window'][0]}-{c['window'][1]} | posts go out per lane (table below) | `today` every 30 min (automatic) |",
         "| within 30 min of each post | submit campaign links (printed as SUBMIT NOW) | you, on the campaign page |",
         "| any time, 10 min | approve / skip the day's clips in the control panel (approve mode, week 1) | START_HERE.bat |", "",
         "## Weekly", "",
         "| day | what |", "|---|---|",
         f"| {c['lessons_day']} | lessons: top 12 vs bottom 12, EXPAND / NARROW / HOLD, winners to re-run (`lessons`) |",
         f"| {', '.join(c['report_days'])} | campaign report: views, money, weakest format to replace (`report`) |",
         "| Sun | check campaign pages: closed ones out of config/campaigns.json, new paying ones in; swap a dead lane |", "",
         "## Post slots per account", "", "| lane | account | slots (IST) | campaign |", "|---|---|---|---|"]
    for a in accs:
        ln = lane_of(a)
        li = order.index(ln) if ln in order else 0
        sts = (lns.get(ln) or {}).get("streamers") or a.get("streamers") or []
        camp = next((x["name"] for x in cl if set(x.get("streamers") or []) & set(sts)), "-")
        L.append(f"| {ln} | {a['id']} | {', '.join(f'{s:%H:%M}' for s in slots_for(a, li, c, d))} | {camp} |")
    L += ["", "## Pitch plan (one mid-size streamer, free clips first)", "", "| day | do |", "|---|---|",
          *[f"| {n} | {t} |" for n, t in PITCH]]
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------------------- install
TASK = "ClipperArmyToday"


def task_xml(bat: Path, start: datetime) -> str:
    """Every 30 min all day + 2 min after logon. StartWhenAvailable = a run missed while the laptop was off
    starts as soon as it is on. Never wakes the laptop; runs on battery too."""
    s = start.strftime("%Y-%m-%dT00:05:00")
    cmd, args = hidden_task(bat)
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Clipper Army: make clips, post due slots, weekly reviews (python -m clipper today)</Description></RegistrationInfo>
  <Triggers>
    <CalendarTrigger><StartBoundary>{s}</StartBoundary><Enabled>true</Enabled>
      <Repetition><Interval>PT30M</Interval><Duration>P1D</Duration><StopAtDurationEnd>false</StopAtDurationEnd></Repetition>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger>
    <LogonTrigger><Enabled>true</Enabled><Delay>PT2M</Delay></LogonTrigger>
  </Triggers>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT6H</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author"><Exec><Command>{cmd}</Command><Arguments>{args}</Arguments></Exec></Actions>
</Task>
"""


def install() -> None:
    if os.name != "nt":
        raise ClipperError("--install uses Windows Task Scheduler; on Mac/Linux add: */30 * * * * python -m clipper today")
    logs = DATA_DIR / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    bat = ROOT / "run_today.bat"
    bat.write_text(f'@echo off\ncd /d "{ROOT}"\n"{sys.executable}" -m clipper today >> "{logs / "today.log"}" 2>&1\n',
                   encoding="utf-8")
    xml = DATA_DIR / "task_today.xml"
    xml.write_text(task_xml(bat, datetime.now()), encoding="utf-16")
    subprocess.run(["schtasks", "/Create", "/XML", str(xml), "/TN", TASK, "/F"], check=True)
    print(f"  installed {TASK}: every 30 min + at logon, catches up after the laptop was off.")
    print("  Old per-platform autopost tasks can go: schtasks /Delete /TN ClipperArmy_youtube_1 /F (etc.)")
    print(f"  log: {logs / 'today.log'}   remove: schtasks /Delete /TN {TASK} /F")


def add_args(p) -> None:
    p.add_argument("--dry-run", action="store_true", help="show what is due, change nothing")
    p.add_argument("--show", action="store_true", help="print the timetable (IST), save reports/timetable.md")
    p.add_argument("--install", action="store_true", help="Windows: run `today` every 30 min + at logon, with catch-up")


def run(args):
    if args.install:
        return install()
    if args.show:
        t = table()
        out = write_text(ROOT / "reports" / "timetable.md", t)
        print(t + f"\n  saved {out}")
        return t
    return today(dry=args.dry_run)


# ------------------------------------------------------------------------------------- calendar (panel)
def minutes_since_post(platform: str, now: datetime | None = None) -> float | None:
    """Minutes since this platform's main account last went public (published rows only)."""
    from .accounts import for_platform
    from .ahead import _mine
    accs = for_platform(platform)
    if not accs:
        return None
    t = [x for x in _mine(accs[0]["id"], platform, True, ("published",)) if x.replace(tzinfo=None) <= (now or datetime.now())]
    return ((now or datetime.now()) - t[-1].replace(tzinfo=None)).total_seconds() / 60 if t else None


def calendar(now: datetime | None = None, days: int = 4, skip: set | frozenset = frozenset()) -> list[dict]:
    """What posts when, per platform: YouTube uploads already scheduled (fixed times), then the approved
    queue in posting order, gap_h apart, at most per_day a day, from the last post on. Recomputed every
    time, so a clip posted now leaves and the next one moves up into the free slot. Laptop-on times.
    skip: (folder name, platform or '') being posted right now: left out, so the rest move up at once."""
    from . import autopost
    from .accounts import for_platform
    from .ahead import _local, last_post, volume_cfg
    c, now = cfg(), now or datetime.now()
    end = datetime.combine(now.date() + timedelta(days=days), datetime.min.time())
    out = []

    def info(folder: Path) -> dict:
        try:
            p = read_json(folder / "post.json")
        except (OSError, ValueError):
            p = {}
        return {"folder": folder.name, "day": folder.parent.name, "streamer": p.get("streamer") or "",
                "hook": p.get("hook") or folder.name, "age": p.get("age") or ""}
    for plat in ("youtube", "instagram"):
        per: dict = {}
        for qf in autopost._queues():
            for r in csv.DictReader(qf.open(encoding="utf-8")):
                if r["platform"] == plat and r["status"] == "scheduled" and r.get("posted_at"):
                    try:
                        t = _local(datetime.fromisoformat(r["posted_at"])).replace(tzinfo=None)
                    except ValueError:
                        continue
                    if now <= t < end:
                        per[t.date()] = per.get(t.date(), 0) + 1
                        out.append({**info(Path(r["folder"])), "platform": plat, "at": t.isoformat(timespec="minutes"),
                                    "fixed": True})
        accs = for_platform(plat)
        gap, per_day = volume_cfg(c, plat)
        last = last_post(accs[0]) if accs else None
        t = max(now, last.replace(tzinfo=None) + timedelta(hours=gap)) if last else now
        for _qf, _rows, r in autopost.ready(plat):
            if {(Path(r["folder"]).name, plat), (Path(r["folder"]).name, "")} & set(skip):
                continue
            while per.get(t.date(), 0) >= per_day:
                t = max(t, datetime.combine(t.date() + timedelta(days=1), datetime.min.time()))
            if t >= end:
                break
            per[t.date()] = per.get(t.date(), 0) + 1
            out.append({**info(Path(r["folder"])), "platform": plat, "at": t.isoformat(timespec="minutes"), "fixed": False})
            t += timedelta(hours=gap)
    return sorted(out, key=lambda x: x["at"])
