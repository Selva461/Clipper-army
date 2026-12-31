"""Status of every v2 account for the dashboard: posted, scheduled, the queue (with previews), failed, and what
Avles must do. Local facts come from each video's meta.json (written by post.py); live facts from YouTube's API.
Nothing here writes or posts: the pull / edit buttons live in act.py."""
from __future__ import annotations

import functools
import json
import time
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2))
import core  # noqa: E402
import post  # noqa: E402  (post.DIRS is the account list: a new account there gets its own tab, no code change)

NAMES = {"story": "Plot Twist Daily", "story_b": "Peak Stream", "chatclipit": "ChatClipIt",
         "emperors": "Emperors at War"}  # v3.py: a = Plot Twist Daily, b = Peak Stream; story.py: c = ChatClipIt
PER_RUN = {"youtube": 2, "instagram": 1}  # post_daily.bat: `post.py run <ch> 2` = 2 YouTube videos 3 h apart, 1 Reel
KILL = 30  # A/B test kill line: the test arm's average % watched under this (docs/research/ab-test-2026-12-17.md)
AB_END = datetime(2026, 12, 24, tzinfo=timezone.utc)
LOW_DAYS = 3
QUIET_HOURS, QUIET_MIN = 24, 3  # 3+ videos public a day or more, all on 0 views = nobody is being shown them


def name(ch: str) -> str:
    return NAMES.get(ch, ch.replace("_", " ").title())


def platforms(ch: str) -> list[str]:
    # same rule as post.run: only chatclipit also posts Reels, and only while IG_ON
    return ["youtube"] + (["instagram"] if post.IG_ON and ch == "chatclipit" else [])


@functools.lru_cache(maxsize=4096)
def _dur(path: str, mtime: float, size: int) -> float:
    return _real_dur(path)


_real_dur = core.dur


def cached_stat(p) -> float:
    try:
        return Path(p).stat().st_mtime  # changes after a redraw, so the page reloads the new video
    except OSError:
        return 0.0


def cached_dur(p) -> float:
    try:
        st = Path(p).stat()
        return _dur(str(p), st.st_mtime, st.st_size)
    except (OSError, RuntimeError, ValueError):  # missing or half-written video (still rendering): not ready yet
        return 0.0


core.dur = cached_dur  # post.queue() ffprobes every single each call; this process re-reads every minute


def parse_t(s) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def local(ch: str) -> dict:
    """Every video of one account from its meta.json files, plus the posting queue (what post.run would post)."""
    nm = post.DIRS[ch].name
    videos = []
    for root in (post.DIRS[ch], post.WORK / f"{nm}_series", post.WORK / f"{nm}_v3"):
        for f in sorted(root.rglob("meta.json")) if root.exists() else []:
            try:
                m = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                videos.append({"folder": f.parent.relative_to(post.WORK).as_posix(), "title": f.parent.name,
                               "status": "broken", "why": f"its info file can't be read ({str(e)[:80]})"})
                continue
            rep = f.parent / "report.txt"
            videos.append({"folder": f.parent.relative_to(post.WORK).as_posix(), "title": m.get("title", f.parent.name),
                           "kind": m.get("kind", "single"), "status": m.get("status"), "yt": m.get("youtube"),
                           "ig": m.get("instagram"), "ig_error": m.get("ig_error"),
                           "why": rep.read_text(encoding="utf-8").strip().splitlines()[0] if rep.exists() else None})
    stock = []
    for f in post.queue(ch):
        try:
            m = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if m.get("status") == "ready" and not m.get("youtube"):
            stock.append(m.get("kind", "single"))
    pulled = [v for v in videos if v["status"] == "pulled"]
    return {"videos": videos, "stock": stock, "pulled": pulled}


def lint(title: str) -> list[str]:
    # panel v6's lint_title minus the streamer check (stories have no streamer); importing app.py starts its workers
    out = []
    if len(title) > 100:
        out.append("Over 100 characters: YouTube will refuse it.")
    elif len(title) > 70:
        out.append("Long: it may be cut off on phones.")
    if sum(1 for w in title.split() if len(w) > 2 and w.isupper()) > 3:
        out.append("Too many CAPS words.")
    return out


def first_line(d: Path) -> str | None:
    """What the viewer hears or reads first (v3 story.json); meta's "hook" is only the writer's seed. Singles
    don't keep their lines, so they show none."""
    try:
        s = json.loads((d / "story.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    first = (s.get("lines") or s.get("messages") or [{}])[0]
    return first.get("text") if isinstance(first, dict) else None


def slots(next_run: datetime | None, n: int, per_run: int = PER_RUN["youtube"]) -> list[str | None]:
    """When each of the next n queued videos goes live on YouTube: post.run schedules them from 30 min after the
    daily run, 3 h apart, per_run a day."""
    if not next_run:
        return [None] * n
    return [(next_run + timedelta(days=i // per_run, minutes=30, hours=3 * (i % per_run))).isoformat()
            for i in range(n)]


def queue_rows(ch: str, loc: dict, next_run: datetime | None) -> list[dict]:
    """The videos post.run will upload next, in its order, with what the preview card needs."""
    rows = []
    for f in post.queue(ch):
        try:
            m = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if m.get("status") not in ("ready", "sample") or m.get("youtube"):
            continue  # a sample is a preview that waits for Avles's OK before it can post
        d, rel = f.parent, lambda p: p.relative_to(post.WORK).as_posix()
        poster = next((d / n for n in ("cover.jpg", "card.png") if (d / n).exists()), None)
        rows.append({"folder": rel(d), "title": m.get("title", d.name), "description": m.get("description", ""),
                     "pinned": m.get("pinned_comment"), "hook": first_line(d), "kind": m.get("kind", "single"),
                     "seconds": round(cached_dur(d / "final.mp4")), "video": rel(d / "final.mp4"),
                     "poster": rel(poster) if poster else None, "v": int(cached_stat(d / "final.mp4")), "lint": lint(m.get("title", "")),
                     "redraw": m.get("redraw"), "redraw_error": m.get("redraw_error"),
                     "sample": m.get("status") == "sample"})
    blocked = post.AB.get(ch) == "test" and not post.AB_GO.exists()  # post.run posts nothing on this arm yet
    live = [r for r in rows if not r["sample"] and not blocked]
    for r, at in zip(live, slots(next_run, len(live))):
        r["slot"] = at
        r["when"] = fmt_t(parse_t(at)) if at else "Not until posting is switched on"
    for r in rows:
        if r not in live:
            r["slot"] = None
            r["when"] = "Waits for your OK" + (" (A/B test)" if blocked else "")
    return rows


def live_youtube(ch: str) -> dict:
    """{"videos": {id: {privacy, publish_at, views, likes, kept}}, "error": text|None} from YouTube right now."""
    from clipper import publish_youtube as yt
    from clipper.common import http_json
    post.use(ch)
    if not yt.TOKEN.exists():
        return {"videos": {}, "error": "not signed in", "paused": None}
    ids = [v["yt"]["id"] for v in local(ch)["videos"] if (v.get("yt") or {}).get("id")]
    out = {"videos": {}, "error": None, "paused": (yt.paused() or {}).get("msg")}
    out["drive"] = (yt.TOKEN.parent / f"drive_{yt.TOKEN.name}").exists()  # backup sign-in (factory archive stage)
    out["renew"] = _signin_ending(ch)  # Google's own end date, saved by the factory's health check
    out["permanent"] = _signin_has_end(ch)  # signed in while the Google app was in Testing: one more sign-in fixes it
    if _wrong_channel(ch):  # the factory found this sign-in belongs to another channel and stopped uploading
        out["error"] = "wrong channel: " + _wrong_channel(ch)
        return out
    try:
        auth = {"Authorization": f"Bearer {yt._access()}"}  # one token per channel per refresh
        for i in range(0, len(ids), 50):
            data = http_json("GET", "https://www.googleapis.com/youtube/v3/videos", headers=auth, retries=1,
                             params={"part": "status,statistics", "id": ",".join(ids[i:i + 50])})
            for v in data.get("items", []):
                s, st = v.get("status", {}), v.get("statistics", {})
                out["videos"][v["id"]] = {"privacy": s.get("privacyStatus"), "upload": s.get("uploadStatus"),
                                          "rejected": s.get("rejectionReason") or s.get("failureReason"),
                                          "publish_at": s.get("publishAt"), "views": int(st.get("viewCount", 0)),
                                          "likes": int(st.get("likeCount", 0))}
        if ids:
            for vid, a in yt.analytics(ids).items():  # {} until the analytics login is allowed: then no "kept" %
                if vid in out["videos"]:
                    out["videos"][vid]["kept"] = a.get("averageViewPercentage")
    except Exception as e:  # shown on the tab as a plain-English problem; the rest of the screen keeps working
        out["error"] = str(e)[:200]
    return out


def schedule_info() -> dict:
    """{"channels": accounts a Windows task posts, "next_run": iso time of the next run}. A task may run
    `post.py run <account>` itself or a .bat that does (post_daily.bat loops `for %%c in (...)`)."""
    try:
        txt = subprocess.run(["schtasks", "/query", "/fo", "LIST", "/v"], capture_output=True, text=True,
                             errors="replace", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.SubprocessError):
        return {"channels": set(), "next_run": None}
    chans, nxt = set(re.findall(r"post\.py\"?\s+run\s+(\w+)", txt)), []
    for block in re.split(r"\n\s*\n|(?=TaskName:)", txt):
        bat = re.search(r"Task To Run:\s*\"?([^\"\r\n]+?\.bat)", block)
        if not bat:
            continue
        try:
            body = Path(bat.group(1).strip()).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        got = set(re.findall(r"post\.py\"?\s+run\s+(\w+)", body))
        for loop in re.findall(r"for\s+%%\w+\s+in\s+\(([^)]*)\)\s+do\s+[^\n]*post\.py\s+run\s+%%", body):
            got |= set(loop.split())
        got.discard("%%c")
        if got:
            chans |= got
            t = re.search(r"Next Run Time:\s*(\d+-\d+-\d+ \d+:\d+:\d+ [AP]M)", block)
            if t:
                nxt.append(datetime.strptime(t.group(1), "%d-%m-%Y %I:%M:%S %p").astimezone())
    return {"channels": chans, "next_run": min(nxt).isoformat() if nxt else None}


def autopost_channels() -> set[str]:
    return schedule_info()["channels"]


def fmt_t(t: datetime | None) -> str:
    return t.astimezone().strftime("%a %d %b, %I:%M %p").replace(" 0", " ") if t else "Time not saved"


def _signin_problem(err: str | None) -> str | None:
    if not err:
        return None
    if err == "not signed in":
        return "This channel is not signed in to YouTube yet."
    if err.startswith("wrong channel: "):
        return "This channel is signed in with another channel's Google account, so nothing is uploaded."
    if re.search(r"invalid_grant|expired|revoked|unauthori[sz]ed|401", err, re.I):
        return "The YouTube sign-in for this channel has expired."
    return None


def tab(ch: str, platform: str, loc: dict, live: dict | None, autopost: bool, now: datetime,
        next_run: datetime | None = None) -> dict:
    """One account on one platform, in plain words. live=None: YouTube not checked yet."""
    live = live or {"videos": {}, "error": "not checked yet"}
    posted, scheduled, failed, todo = [], [], [], []
    checked = live.get("error") is None
    for v in loc["videos"]:
        if v["status"] == "broken":
            failed.append({"what": v["title"], "why": f"The video's info file is damaged: {v['why']}.",
                           "fixing": "No. Someone has to remake this video."})
            continue
        if v["status"] == "held":
            failed.append({"what": v["title"], "why": "The quality check stopped it before posting"
                           + (f": {v['why']}" if v["why"] else "."), "fixing": "No. It waits until it is remade."})
            continue
        y = v.get("yt") or {}
        if not y.get("id") or v["status"] == "pulled":  # pulled = Avles's veto: listed under the queue instead
            continue
        if platform == "instagram":
            if v["kind"] == "long":
                continue  # post.run never puts long videos on Instagram
            if v.get("ig"):
                posted.append({"title": v["title"], "when": "Time not saved", "at": None,
                               "link": v["ig"].get("permalink"), "views": None, "kept": None})
            else:
                failed.append({"what": v["title"], "why": "It went up on YouTube but never on Instagram. "
                               + (f"Instagram said: {v['ig_error']}" if v.get("ig_error") else "The reason was not saved."),
                               "fixing": "Yes, every posting run retries one of these." if autopost
                               else "Only when posting runs again (nothing runs it by itself now)."})
            continue
        lv = live["videos"].get(y["id"])
        at = parse_t((lv or {}).get("publish_at") or y.get("publish_at"))
        row = {"title": v["title"], "when": fmt_t(at), "at": at.isoformat() if at else None, "link": y.get("url"),
               "views": (lv or {}).get("views"), "kept": (lv or {}).get("kept"), "kind": v["kind"],
               "folder": v["folder"], "video": f"{v['folder']}/final.mp4", "title_card": f"{v['folder']}/card.png"}
        if checked and lv is None:
            failed.append({"what": v["title"], "why": "YouTube doesn't have this video any more (it was deleted "
                           "or taken down).", "fixing": "No. Nothing puts it back by itself."})
        elif lv and (lv["upload"] in ("failed", "rejected") or lv["rejected"]):
            failed.append({"what": v["title"], "why": f"YouTube refused it ({lv['rejected'] or lv['upload']}).",
                           "fixing": "No."})
        elif lv and lv["privacy"] == "public":
            posted.append(row)
        elif at and at > now:
            scheduled.append(row)
        elif lv:
            failed.append({"what": v["title"], "why": f"It is uploaded but {lv['privacy']}, so nobody can see it.",
                           "fixing": "No. It has to be made public in YouTube Studio."})
        else:  # not checked live: trust the saved time
            posted.append(row)
    posted.sort(key=lambda r: r["at"] or "", reverse=True)
    scheduled.sort(key=lambda r: r["at"] or "")

    stock = [k for k in loc["stock"] if platform == "youtube" or k != "long"]
    days = len(stock) / PER_RUN[platform] if autopost else None
    signin = _signin_problem(live.get("error")) if platform == "youtube" else None
    quiet = [r for r in posted if r["views"] == 0 and r["at"]
             and now - parse_t(r["at"]) > timedelta(hours=QUIET_HOURS)]
    has_views = [r for r in posted if r["views"]]

    if signin:
        todo.append("Sign in again: press the button, pick this channel's Google account and press Allow.")
    if not posted and not scheduled and not stock and not failed:
        color, head = "grey", "Not started. No videos have been made for this channel yet."
    elif signin:
        color, head = "red", signin + " Nothing can be posted or checked until you sign in."
    elif len(quiet) >= QUIET_MIN and not has_views:
        color, head = "red", (f"Nobody is seeing these videos. {len(quiet)} have been public for over a day, "
                              "and every one still has 0 views.")
    elif not scheduled and stock and not autopost:
        color, head = "red", (f"Nothing is posting. {len(stock)} videos are ready, but nothing is scheduled and "
                              "nothing posts this channel by itself.")
    elif not stock and not scheduled:
        color, head = "red", "Out of videos. Nothing is ready to post."
    elif days is not None and days < LOW_DAYS:
        color, head = "amber", f"Running low: only about {days:.0f} days of videos left."
    elif failed:
        color, head = "amber", f"Working, but {len(failed)} {'thing' if len(failed) == 1 else 'things'} went wrong."
    else:
        color, head = "green", "All good."
    if live.get("signin_error") and platform == "youtube":
        failed.append({"what": "The last sign-in", "why": live["signin_error"], "fixing": "No. Press the sign-in button again."})
    if live.get("paused"):
        failed.append({"what": "All uploads", "why": live["paused"], "fixing": "Yes, it restarts by itself."})
    if live.get("error") and not signin and platform == "youtube" and live["error"] != "not checked yet":
        failed.append({"what": "Live check", "why": f"Couldn't ask YouTube for the latest numbers: {live['error']}",
                       "fixing": "Yes, it tries again in 20 minutes."})
    if not scheduled and stock and not autopost and not signin:
        todo.append(f"Say \"start posting {name(ch)}\" in the chat. Nothing posts this channel by itself yet.")
    drive_off = platform == "youtube" and live.get("drive") is False
    renew = platform == "youtube" and not signin and bool(live.get("renew"))
    permanent = platform == "youtube" and not signin and not renew and bool(live.get("permanent"))
    return {"id": f"{ch}-{platform}", "channel": ch, "platform": platform, "drive_off": drive_off, "renew": renew, "permanent": permanent,
            "name": f"{name(ch)} {'YouTube' if platform == 'youtube' else 'Instagram'}",
            "color": color, "headline": head, "posted": posted, "scheduled": scheduled, "failed": failed,
            "todo": todo, "stock": {"count": len(stock), "per_day": PER_RUN[platform] if autopost else None,
                                    "days": None if days is None else round(days, 1)},
            "checked": "live" if checked else live.get("error"),
            "queue": queue_rows(ch, loc, next_run if autopost else None) if platform == "youtube" else [],
            "pulled": [{"folder": v["folder"].replace("\\", "/"), "title": v["title"]} for v in loc.get("pulled", [])]
                      if platform == "youtube" else []}


def ab_test(tabs: list[dict], now: datetime) -> dict:
    """Plot Twist Daily (new format) vs Peak Stream (current), 17-24 Dec: posts, views, % watched, kill line."""
    arms = []
    for ch, role in (("story", "Test: new format"), ("story_b", "Control: current format")):
        t = next((t for t in tabs if t["channel"] == ch and t["platform"] == "youtube"), {"posted": []})
        rows = [r for r in t["posted"] if (r.get("at") or "") >= "2026-12-17"  # each arm counts only its own format
                and (r.get("kind") == "v3" if ch == "story" else r.get("kind") not in ("v3", "long", "part"))]
        views = [r["views"] for r in rows if r.get("views") is not None]
        kept = [r["kept"] for r in rows if r.get("kept") is not None]
        k = round(sum(kept) / len(kept), 1) if kept else None
        arms.append({"name": name(ch), "role": role, "posts": len(rows),
                     "views": round(sum(views) / len(views), 1) if views else None, "kept": k,
                     "kill": None if k is None else k < KILL})
    return {"arms": arms, "approved": post.AB_GO.exists(), "kill_line": KILL,
            "days_left": max(0, (AB_END.date() - now.astimezone(timezone.utc).date()).days)}


def storage() -> dict | None:
    """The old app's daily size check (data/storage.json), only when it is over its limit (panel v6's banner)."""
    try:
        s = json.loads((V2.parent / "data" / "storage.json").read_text(encoding="utf-8"))
        return s if s.get("warn") else None
    except (OSError, ValueError, AttributeError):
        return None


def overview(tabs: list[dict], now: datetime) -> dict:
    """Totals per tab, posts per day (last 7 days + next 3), the winning account/format, and one thing to do next."""
    days = [(now.astimezone() + timedelta(days=d)).date() for d in range(-6, 4)]
    perday = {t["name"]: Counter() for t in tabs}
    for t in tabs:
        for r in t["posted"] + t["scheduled"]:
            if r.get("at"):
                perday[t["name"]][parse_t(r["at"]).astimezone().date()] += 1
    by = defaultdict(list)
    for t in tabs:
        for r in t["posted"]:
            if r["views"] is not None:
                by[(t["name"], {"v3": "New story format", "long": "Full story (long)", "part": "Story part",
                                "single": "Single story"}.get(r.get("kind"), r.get("kind") or "video"))].append(r)
    ranked = sorted(({"who": k[0], "format": k[1], "videos": len(rs),
                      "avg_views": round(sum(r["views"] for r in rs) / len(rs), 1),
                      "kept": next((r["kept"] for r in rs if r.get("kept") is not None), None)}
                     for k, rs in by.items()), key=lambda x: -x["avg_views"])
    total_views = sum(x["avg_views"] * x["videos"] for x in ranked)
    winner = (f"{ranked[0]['who']}, {ranked[0]['format']}: {ranked[0]['avg_views']:g} views a video on average."
              if ranked and total_views else "Too early to tell. No posted video has any views yet.")
    order = {"red": 0, "amber": 1, "grey": 2, "green": 3}
    reds = [t for t in tabs if t["color"] == "red"]
    quiet = [t for t in reds if t["headline"].startswith("Nobody is seeing")]
    signin = [t for t in tabs if t["todo"] and t["todo"][0].startswith("Sign in")]
    if signin:
        nxt = f"{signin[0]['name']}: {signin[0]['todo'][0]}"
    elif quiet and not any(r["views"] for t in tabs for r in t["posted"]):  # not one view anywhere
        nxt = ("Every channel that has posted has 0 views on every video. Posting more of the same won't help. "
               "Say \"find out why my videos get 0 views\" in the chat.")
    elif reds:
        t = sorted(reds, key=lambda t: -t["stock"]["count"])[0]
        nxt = f"{t['name']}: {t['todo'][0] if t['todo'] else t['headline']}"
    else:
        nxt = "Nothing. Everything is running."
    return {"tabs": [{"name": t["name"], "id": t["id"], "color": t["color"], "posted": len(t["posted"]),
                      "scheduled": len(t["scheduled"]), "stock": t["stock"]["count"], "failed": len(t["failed"]),
                      "views": sum(r["views"] or 0 for r in t["posted"])}
                     for t in sorted(tabs, key=lambda t: order[t["color"]])],
            "days": [d.strftime("%a %d") for d in days], "today": days.index(now.astimezone().date()),
            "perday": {n: [c[d] for d in days] for n, c in perday.items()},
            "ranking": ranked, "winner": winner, "next": nxt}


def state(live: dict[str, dict], now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    sched = schedule_info()
    nxt = parse_t(sched["next_run"]) if sched["next_run"] else None
    tabs = []
    for ch in post.DIRS:
        loc = local(ch)
        for p in platforms(ch):
            tabs.append(tab(ch, p, loc, live.get(ch), ch in sched["channels"], now, nxt))
    return {"at": fmt_t(now), "tabs": tabs, "overview": overview(tabs, now), "ab": ab_test(tabs, now),
            "storage": storage(), "next_run": fmt_t(nxt) if nxt else None, "pipeline": _pipeline_or_error(),
            "drive_api": _drive_api_off(), "fb_login": SHOW_FB_LOGIN}


def _signin_ending(ch: str) -> bool:
    """True while the factory's health check says Google ends this channel's sign-in within 2 days."""
    try:
        from factory.ledger import Ledger
        row = Ledger(core.DATA / "ledger.db").q("SELECT ok FROM health WHERE key=?", f"yt:{ch}:signin")
    except Exception:  # noqa: BLE001 - no ledger yet: nothing to show
        return False
    return bool(row) and not row[0]["ok"]


SHOW_FB_LOGIN = False  # 23 Dec: Avles signed in with read_insights; set True only if the Page tokens need renewing


def _wrong_channel(ch: str) -> str:
    """The factory's note when this channel's YouTube sign-in uploads to another channel; else ''."""
    try:
        from factory.ledger import Ledger
        row = Ledger(core.DATA / "ledger.db").q("SELECT ok, detail FROM health WHERE key=?", f"yt:{ch}")
    except Exception:  # noqa: BLE001 - no ledger yet: nothing to show
        return ""
    return row[0]["detail"] if row and not row[0]["ok"] and row[0]["detail"].startswith("signed in as ") else ""


def _signin_has_end(ch: str) -> bool:
    """True while Google still gives this channel's sign-in an end date (made before the app was published)."""
    try:
        from factory.ledger import Ledger
        row = Ledger(core.DATA / "ledger.db").q("SELECT detail FROM health WHERE key=?", f"yt:{ch}:signin")
    except Exception:  # noqa: BLE001 - no ledger yet: nothing to show
        return False
    return bool(row) and "ends it in" in row[0]["detail"]


def _drive_api_off() -> str | None:
    """Google's page that switches the Drive API on, while the factory's backup finds it off; else None."""
    try:
        from factory.ledger import Ledger
        row = Ledger(core.DATA / "ledger.db").q("SELECT * FROM health WHERE key='drive:api'")
    except Exception:  # noqa: BLE001 - no ledger yet: nothing to show
        return None
    return row[0]["detail"] if row and not row[0]["ok"] else None


def _pipeline_or_error():
    try:
        return pipeline()
    except Exception as e:  # the ledger view must never take the rest of the dashboard down
        return {"error": f"Couldn't read the posting ledger: {e}"}


PLATFORMS = ("youtube", "instagram", "facebook")
IN_FLIGHT = {"uploading", "container", "processing", "publishing", "retry"}


def pipeline(db: Path | None = None, now: datetime | None = None) -> list[dict]:
    """Every video the factory knows, one cell per platform, straight from the ledger (factory/ledger.py): what is
    queued, scheduled, uploading, live, failed or held. Videos live everywhere for over 2 days drop off."""
    from factory import config
    from factory.ledger import Ledger
    now = now or datetime.now(timezone.utc)
    cfg = config.load()
    l = Ledger(db or core.DATA / "ledger.db")
    health = {r["key"]: r for r in l.q("SELECT * FROM health")}
    out = []
    for key, ch in cfg["channels"].items():
        plats = [p for p in PLATFORMS if ch.get(p)]
        rows = []
        for v in l.q("SELECT * FROM videos WHERE channel=? AND state IN ('ready','held') ORDER BY lane, id", key):
            posts = {p["platform"]: p for p in l.q("SELECT * FROM posts WHERE video_id=?", v["id"])}
            cells, recent = {}, False
            for p in plats:
                po, h = posts.get(p), health.get(f"{ {'instagram': 'ig', 'facebook': 'fb'}.get(p, 'yt')}:{key}")
                if po is None:
                    if v["state"] == "held":
                        cells[p] = {"status": "held", "text": f"Held: {v['reason']}"}
                    elif h is not None and not h["ok"]:
                        m = re.search(r'"message":"([^"]+)"', h["detail"])  # Meta's own sentence, not the request URL
                        cells[p] = {"status": "blocked", "text": "Queued, but can't post: "
                                    + (m.group(1) if m else h["detail"].split("\n")[0])[:160]}
                    else:
                        cells[p] = {"status": "queued", "text": "Queued, posts at the next free slot"}
                    continue
                at = parse_t(po["publish_at"] or po["updated_at"])
                if po["state"] in ("published", "scheduled") and not (at and at > now):
                    cells[p] = {"status": "live", "text": f"Live {fmt_t(at)}", "link": po["url"]}
                    recent = recent or bool(at and now - at < timedelta(days=2))
                elif po["state"] in ("published", "scheduled"):  # Facebook Reels are handed over with a future time
                    cells[p] = {"status": "scheduled", "text": f"Scheduled {fmt_t(at)}", "link": po["url"]}
                elif po["state"] == "cloud":  # handed to the Google script that posts with the laptop off (factory/cloud.py)
                    c = health.get(f"cloud:{key}")
                    cells[p] = {"status": "scheduled", "text": "Waiting in the cloud" + (f": {c['detail'][:120]}" if c else "")}
                elif po["state"] in IN_FLIGHT:
                    cells[p] = {"status": "uploading", "text": "Uploading" + (f": {po['last_error'][:120]}" if po["last_error"] else "")}
                else:
                    cells[p] = {"status": "failed", "text": f"Failed: {po['last_error'][:160]}"}
            if all(c["status"] == "live" for c in cells.values()) and not recent:
                continue
            rows.append({"id": v["id"], "title": v["title"], "seconds": round(v["seconds"] or 0), "cells": cells})
        out.append({"channel": key, "name": ch["name"], "platforms": list(plats), "rows": rows,
                    "links": ch.get("links", {})})
    return out
