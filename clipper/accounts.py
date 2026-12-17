"""Many accounts: which account posts which clip, each with its own login, niche, schedule and limits.

config/accounts.json (copy config/accounts.example.json). Without it you have the two accounts you have
today (one YouTube channel, one Instagram), exactly as before.

  python -m clipper accounts                        list accounts, today's load and quota left
  python -m clipper accounts --login yt_gta         sign one YouTube channel in (its own saved login)
  python -m clipper batch --clips 30                make 30 clips now and spread them over the accounts
  python -m clipper autopost --yes --account yt_gta post the next clip of that account
  python -m clipper autopost --install yt_gta=15:30,19:30 ig_irl=12:30   schedule per account

Rules this follows (platform rules, not taste):
  * ONE account per platform gets each clip. The same clip on two of your channels is what YouTube's spam
    policy and Instagram's originality rule punish, so it is never done.
  * each account has a niche (its streamers); a clip only goes to an account whose niche fits.
  * daily caps per account (max_per_day) and YouTube API quota per Google Cloud project. Since 1 Jun 2026
    an upload (videos.insert) has its own bucket of 100 a day and costs no shared units; the thumbnail
    (50) still comes out of the shared 10,000 a day (Google's quota page, checked 30 Nov 2026; it was
    ~1,600 units an upload, ~6 a day, before Dec 2025). Google's terms forbid extra projects to dodge it;
    ask for more with the free audit form (README). The app stops at the limit instead of failing mid-upload.
  * Instagram allows 50 API posts per account per 24 h; the live limit is checked before each post.
"""
from __future__ import annotations

import contextlib
import csv
import os
import re
from datetime import date
from pathlib import Path

from .common import CONFIG_DIR, DATA_DIR, ROOT, ClipperError, env, read_json, write_json

QUOTA = DATA_DIR / "quota.json"
DEFAULT = [{"id": "youtube", "platform": "youtube"}, {"id": "instagram", "platform": "instagram"}]


SOURCES = ("stream",)  # built today. Planned, not built: "reddit_story", "horror_story", "confession" (AI video)


def _file() -> dict:
    f = CONFIG_DIR / "accounts.json"
    if not f.exists():
        return {}
    d = read_json(f)
    return d if isinstance(d, dict) else {"accounts": d}


def lanes() -> dict[str, dict]:
    """Each lane = one channel brand (its YouTube + its Instagram). Lanes never share a streamer."""
    d = _file()
    out = {k: dict(v) for k, v in (d.get("lanes") or {}).items() if not k.startswith("_")}
    for a in d.get("accounts") or []:  # old style: the niche lives on the account itself
        if a.get("enabled", True) and not a.get("lane"):
            out.setdefault(a["id"], {"streamers": a.get("streamers") or []})
    return out


def lane_of(acc: dict) -> str:
    return acc.get("lane") or acc["id"]


def validate(accs: list[dict], lns: dict[str, dict]) -> None:
    """Refuse a setup where two channels could get the same clip."""
    norm = lambda x: re.sub(r"[^a-z0-9]", "", (x or "").lower())
    for name, ln in lns.items():
        src = ln.get("source", "stream")
        if src not in SOURCES and ln.get("enabled", True):
            raise ClipperError(f"lane '{name}': source '{src}' isn't built yet (only {', '.join(SOURCES)}); "
                               "set \"enabled\": false on it until it is")
    named = {k for k, v in lns.items() if "streamers" in v and k not in {a["id"] for a in accs if not a.get("lane")}}
    owner: dict[str, str] = {}
    for name in named:  # the "lanes" section: a streamer belongs to ONE channel, full stop
        for st in lns[name].get("streamers") or []:
            k = norm(st)
            if k in owner and owner[k] != name:
                raise ClipperError(f"lanes overlap: '{st}' is in both '{owner[k]}' and '{name}'. "
                                   "Each streamer belongs to ONE channel.")
            owner[k] = name
    for plat in {a["platform"] for a in accs}:  # and per platform, no two accounts share a streamer
        seen_st: dict[str, str] = {}
        for a in accs:
            if a["platform"] != plat:
                continue
            for st in a.get("streamers") or []:
                k = norm(st)
                if k in seen_st and seen_st[k] != a["id"]:
                    raise ClipperError(f"{plat}: '{st}' is in both '{seen_st[k]}' and '{a['id']}'. "
                                       "Each streamer belongs to ONE channel.")
                seen_st[k] = a["id"]
    for plat in {a["platform"] for a in accs}:
        on = [a for a in accs if a["platform"] == plat]
        seen: dict[str, str] = {}
        for a in on:
            ln = lane_of(a)
            if ln in seen:
                raise ClipperError(f"{plat}: '{seen[ln]}' and '{a['id']}' are both in lane '{ln}'. One account per lane per platform.")
            seen[ln] = a["id"]
            if len(on) > 1 and not (lns.get(ln) or {}).get("streamers") and not a.get("streamers"):
                raise ClipperError(f"{plat}: account '{a['id']}' has no lane streamers. With several accounts on "
                                   "a platform each one needs its own niche, or they'd fight over the same clips.")


def load() -> list[dict]:
    d = _file()
    if not d:
        return [dict(a) for a in DEFAULT]
    accs = [a for a in d.get("accounts") or [] if a.get("enabled", True)]
    ids = [a["id"] for a in accs]
    if len(ids) != len(set(ids)):
        raise ClipperError("config/accounts.json: two accounts share an id")
    lns = lanes()
    for a in accs:
        if a.get("lane") and a["lane"] not in lns:
            raise ClipperError(f"account '{a['id']}' points at lane '{a['lane']}', which isn't in \"lanes\"")
        if a.get("lane"):
            a["streamers"] = (lns[a["lane"]].get("streamers") or [])
    validate(accs, lns)
    return accs


def settings() -> dict:
    d = _file()
    return {"yt_units_per_upload": 0, "yt_units_per_thumbnail": 50, "yt_daily_units": 10000,
            **(d.get("limits", {}) if isinstance(d, dict) else {})}


def get(acc_id: str) -> dict:
    a = next((a for a in load() if a["id"] == acc_id), None)
    if not a:
        raise ClipperError(f"no account '{acc_id}' in config/accounts.json")
    return a


def for_platform(plat: str) -> list[dict]:
    return [a for a in load() if a["platform"] == plat]


@contextlib.contextmanager
def use(acc: dict):
    """Point the YouTube / Instagram code at this account's login for the duration of a post."""
    from . import publish_youtube
    old_token = publish_youtube.TOKEN
    keep = {k: os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "IG_USER_ID", "IG_ACCESS_TOKEN")}
    try:
        if acc["platform"] == "youtube":
            if acc.get("token"):
                publish_youtube.TOKEN = (ROOT / acc["token"]).resolve()
            pre = acc.get("client_env")  # e.g. "YT2" -> YT2_CLIENT_ID / YT2_CLIENT_SECRET (another Cloud project)
            if pre:
                os.environ["YT_CLIENT_ID"] = env(f"{pre}_CLIENT_ID") or ""
                os.environ["YT_CLIENT_SECRET"] = env(f"{pre}_CLIENT_SECRET") or ""
        else:
            if acc.get("ig_user_id_env"):
                os.environ["IG_USER_ID"] = env(acc["ig_user_id_env"]) or ""
            if acc.get("token_env"):
                os.environ["IG_ACCESS_TOKEN"] = env(acc["token_env"]) or ""
        yield acc
    finally:
        publish_youtube.TOKEN = old_token
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def project_key(acc: dict) -> str:
    return acc.get("client_env") or "YT"


def _quota() -> dict:
    q = read_json(QUOTA) if QUOTA.exists() else {}
    today = date.today().isoformat()
    return q if q.get("day") == today else {"day": today, "units": {}, "posts": {}}


def can_post(acc: dict) -> tuple[bool, str]:
    q, lim = _quota(), settings()
    n = q["posts"].get(acc["id"], 0)
    cap = int(acc.get("max_per_day", 3 if acc["platform"] == "youtube" else 6))
    if n >= cap:
        return False, f"{acc['id']}: {n}/{cap} posts today (max_per_day)"
    if acc["platform"] == "youtube":
        used = q["units"].get(project_key(acc), 0)
        need = lim["yt_units_per_upload"] + lim["yt_units_per_thumbnail"]
        if used + need > lim["yt_daily_units"]:
            return False, (f"{acc['id']}: YouTube API units for project {project_key(acc)} used up "
                           f"({used}/{lim['yt_daily_units']}); resets at midnight Pacific")
    return True, ""


def record_post(acc: dict) -> None:
    q, lim = _quota(), settings()
    q["posts"][acc["id"]] = q["posts"].get(acc["id"], 0) + 1
    if acc["platform"] == "youtube":
        k = project_key(acc)
        q["units"][k] = q["units"].get(k, 0) + lim["yt_units_per_upload"] + lim["yt_units_per_thumbnail"]
    write_json(QUOTA, q)


def fits(acc: dict, streamer: str | None) -> bool:
    import re
    norm = lambda x: re.sub(r"[^a-z0-9]", "", (x or "").lower())
    niche = [norm(s) for s in acc.get("streamers") or []]
    who = norm(streamer)
    return not niche or any(n and (n == who or n in who or who in n) for n in niche if who)


def assign(day_dir: Path) -> dict[str, int]:
    """Give every queued clip to ONE account per platform: niche first, then the least-loaded account."""
    qf = day_dir / "queue.csv"
    if not qf.exists():
        return {}
    accs = load()
    from .autopost import _QueueLock, _save
    load_n: dict[str, int] = {}
    with _QueueLock():
        rows = list(csv.DictReader(qf.open(encoding="utf-8")))
        for r in rows:
            if r.get("account"):
                load_n[r["account"]] = load_n.get(r["account"], 0) + 1
        for r in rows:
            if r.get("account"):
                continue
            try:
                post = read_json(Path(r["folder"]) / "post.json")
            except (OSError, ValueError):
                post = {}
            who = post.get("streamer")
            cands = [a for a in accs if a["platform"] == r["platform"] and fits(a, who)]
            camp_accs = set()
            try:
                from .campaigns import for_streamer
                camp_accs = set((for_streamer(who) or {}).get("accounts") or [])
            except Exception as e:  # noqa: BLE001
                print(f"  ! campaigns not read ({e}): assigning without them")
            if camp_accs and any(a["id"] in camp_accs for a in cands):  # campaign pages first (Propaganda)
                cands = [a for a in cands if a["id"] in camp_accs]
            if not cands:
                r["account"], r["status"] = "", "no_account"
                continue
            a = min(cands, key=lambda a: (load_n.get(a["id"], 0) / max(1, int(a.get("max_per_day", 3))), a["id"]))
            r["account"] = a["id"]
            load_n[a["id"]] = load_n.get(a["id"], 0) + 1
        _save(qf, rows)
    if len(accs) > 2:
        print("  accounts: " + ", ".join(f"{k} {v}" for k, v in sorted(load_n.items())))
    return load_n


# ------------------------------------------------------------------------------- cli
def add_args(p) -> None:
    p.add_argument("--login", metavar="ACCOUNT", help="sign this YouTube account in (saves its own login)")


def run(args):
    if args.login:
        acc = get(args.login)
        if acc["platform"] != "youtube":
            raise ClipperError("Instagram accounts use a token in .env (token_env), no browser login")
        with use(acc):
            from .publish_youtube import login
            login()
        return
    q = _quota()
    from .autopost import configured
    for a in load():
        with use(a):
            ok = configured(a["platform"])
        posts = q["posts"].get(a["id"], 0)
        extra = f"  units {q['units'].get(project_key(a), 0)}/{settings()['yt_daily_units']}" if a["platform"] == "youtube" else ""
        print(f"  {a['id']:16} {a['platform']:9} {'connected' if ok else 'NOT connected':14} "
              f"posted today {posts}/{a.get('max_per_day', 3 if a['platform'] == 'youtube' else 6)}{extra}  "
              f"niche: {', '.join(a.get('streamers') or ['any'])}")


def add_batch_args(p) -> None:
    p.add_argument("--clips", type=int, required=True, help="how many clips to make now")
    p.add_argument("--streamers", help="comma list (default: every account's niche, else daily.json)")


def run_batch(args):
    """Make N clips now, lane by lane: each lane's clips come only from its own streamers, so every
    clip belongs to exactly one channel (its YouTube + its Instagram)."""
    import math
    from datetime import datetime
    from .daily import run_daily
    accs = load()
    lns = {k: v for k, v in lanes().items() if v.get("enabled", True) and v.get("streamers")
           and any(lane_of(a) == k for a in accs)}
    stamp = datetime.now().strftime("%Y-%m-%d") + "-batch" + datetime.now().strftime("%H%M")
    res = []
    if args.streamers or not lns:
        only = [s.strip() for s in args.streamers.split(",")] if args.streamers else None
        res = run_daily(day=stamp, clips=args.clips, streamers_only=only)
    else:
        per = max(1, math.ceil(args.clips / len(lns)))
        for name, ln in lns.items():
            print(f"\n=== lane {name}: {per} clip(s) from {', '.join(ln['streamers'])}")
            res += run_daily(day=f"{stamp}-{name}", clips=per, streamers_only=list(ln["streamers"]))
    cap = sum(int(a.get("max_per_day", 3 if a["platform"] == "youtube" else 6)) for a in accs)
    yt_proj = {project_key(a) for a in accs if a["platform"] == "youtube"}
    lim = settings()
    yt_room = len(yt_proj) * (lim["yt_daily_units"] // (lim["yt_units_per_upload"] + lim["yt_units_per_thumbnail"]))
    print(f"\n  made {len(res)} clip(s). Today your accounts can post about {cap} in total "
          f"(YouTube API room: ~{yt_room} uploads across {len(yt_proj)} project(s)); the rest wait in the queue.")
    return res
