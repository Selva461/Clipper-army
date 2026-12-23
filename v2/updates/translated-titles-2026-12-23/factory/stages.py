"""The stages of one tick. Each reads its work from the ledger and writes the result back before doing the next
item, so any stage can stop at any point (crash, laptop shut, quota) and the next tick continues from there."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from clipper.common import ClipperError

from . import media, plan
from .blame import blame
from .ledger import Ledger, iso, now, parse

YT_TAGS = ["storytime", "shorts"]
RECONCILE_AFTER = timedelta(minutes=20)  # an upload older than this with no answer was cut off by a crash
IG_RETRIES = 2                           # fresh containers after Meta's own ERROR status (nothing was posted)
IG_STUCK = timedelta(minutes=40)         # after ProcessingFailedError: still IN_PROGRESS this long = Meta dropped it
IG_STUCK_RETRIES = 8                     # fresh uploads for that Meta-side timeout (it passes on a later try)
YT_REFUSALS = 3                          # refused uploads before the video is held for a person to look at
CHECK_TRIES = 3                          # unreadable file / failed encode: tries before the video is held
TRIAL_REST = timedelta(days=7)           # after Instagram refuses a trial Reel, normal Reels until this passes
YT_QUOTA_RESET = "08:00Z"                # YouTube Data API quota resets at midnight Pacific


@dataclass
class Deps:
    """Everything that talks to the outside world, passed in so tests can replace it."""
    work: Path
    data: Path
    youtube: Callable[[Path], Any]            # token file -> youtube.Channel
    instagram: Any                           # the factory.instagram module
    facebook: Any = None                     # the factory.facebook module (Page Reels)
    render: Callable[[str, list[dict]], list[Path]] | None = None   # v3.render_stories
    ai: Any = None                           # factory.ai.AI
    precheck: Callable[[Path], Any] | None = None                   # storycraft report or None
    log: Callable[[str], None] = print
    clients: dict = field(default_factory=dict)
    drive: Callable[[Path], Any] | None = None   # token file -> drive.Drive

    def yt(self, key: str, ch: dict):
        if key not in self.clients:
            self.clients[key] = self.youtube(self.data / ch["yt_token"])
        return self.clients[key]


def mirror(v, platform: str, **post) -> None:
    """Copy a post into the folder's meta.json too, so older tools that read meta.json never post it again."""
    f = Path(v["folder"]) / "meta.json"
    m = json.loads(f.read_text(encoding="utf-8"))
    m[platform] = {**(m.get(platform) or {}), **post}
    m["status"] = "posted"
    f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------------------------- import
def import_videos(l: Ledger, cfg: dict, d: Deps) -> int:
    """New rendered folders -> ledger rows. meta.json is only read. Posts the old flow already made are recorded
    as posts, so they are never posted again."""
    added = 0
    for key, ch in cfg["channels"].items():
        for lane, pattern in enumerate(ch["folders"]):
            for meta_f in sorted(d.work.glob(f"{pattern}/meta.json")):
                vid = meta_f.parent.relative_to(d.work).as_posix()
                if old := l.video(vid):
                    _retitle(l, old, meta_f)
                    continue
                added += _import_one(l, key, vid, lane, meta_f)
    return added


def _retitle(l: Ledger, v, meta_f: Path) -> None:
    """A title changed in meta.json before anything was posted (e.g. translated titles added later) is used."""
    if v["state"] == "retired":
        return
    m = json.loads(meta_f.read_text(encoding="utf-8"))
    title, desc = (m.get("title") or "").strip(), m.get("description", "")
    if not title or (title, desc) == (v["title"], v["description"]):
        return
    try:
        if l.retitle(v["id"], title, desc):
            l.event("video:retitled", f"{v['title']} -> {title}", v["id"])
    except sqlite3.IntegrityError:
        l.event("video:retitle_refused", f"another video on this channel already has the title {title!r}", v["id"])


def _import_one(l: Ledger, channel: str, vid: str, lane: int, meta_f: Path) -> int:
    m = json.loads(meta_f.read_text(encoding="utf-8"))
    title = (m.get("title") or meta_f.parent.name).strip()
    genes = {k: m[k] for k in ("kind", "format", "topic", "hook", "host") if m.get(k)}
    state, reason = "new", ""
    if m.get("status") == "held":
        state, reason = "held", "held by the old flow (see report.txt)"
    elif m.get("youtube") or m.get("instagram"):
        state = "ready"
    row = dict(id=vid, channel=channel, folder=str(meta_f.parent), title=title, description=m.get("description", ""),
               kind=m.get("kind", ""), lane=lane, seconds=m.get("seconds"), genes=genes)
    with l.tx():
        try:
            l.add_video(**row, state=state, reason=reason)
        except sqlite3.IntegrityError:
            same = l.q("SELECT id FROM videos WHERE channel=? AND title=? AND state!='retired'", channel, title)
            l.add_video(**row, state="retired", reason=f"same title as {same[0]['id'] if same else 'another video'}")
            return 1
        yt, ig = m.get("youtube") or {}, m.get("instagram") or {}
        if yt.get("id"):
            at = parse(yt["publish_at"]) if yt.get("publish_at") else None
            # started_at "": the real upload time is unknown, so it doesn't count toward today's upload limit
            l.claim(vid, "youtube", "scheduled" if at and at > now() else "published", remote_id=yt["id"],
                    url=yt.get("url", ""), publish_at=iso(at) if at else "", started_at="")
        if ig.get("media_id"):
            l.claim(vid, "instagram", "published", remote_id=ig["media_id"], url=ig.get("permalink") or "",
                    started_at="")
    return 1


# ---------------------------------------------------------------------------------------------- check
def check(l: Ledger, cfg: dict, d: Deps) -> int:
    """new -> ready or held, with the reason. Everything that could make a post fail is found here, once."""
    done = 0
    for v in l.q("SELECT * FROM videos WHERE state='new' ORDER BY id"):
        ch = cfg["channels"][v["channel"]]
        try:
            why = _problems(v, ch, d)
        except RuntimeError as e:  # unreadable file or failed encode: often a file still being written
            tries = l.q("SELECT COUNT(*) n FROM events WHERE video_id=? AND kind='check:retry'", v["id"])[0]["n"] + 1
            if tries < CHECK_TRIES:
                l.event("check:retry", str(e)[:500], v["id"])
                continue  # stays new: the next tick looks again
            why = [f"{str(e)[:500]} ({tries} tries)"]
        l.move_video(v["id"], "new", "held" if why else "ready", "; ".join(why))
        done += 1
    return done


def _problems(v, ch: dict, d: Deps) -> list[str]:
    folder, pol = Path(v["folder"]), ch["policy"]
    final = folder / "final.mp4"
    if not final.exists():
        return ["no final.mp4 in the folder"]
    probe = media.probe(final)
    secs = float(probe["format"].get("duration", 0))
    if not pol["min_s"] <= secs <= pol["max_s"]:
        return [f"{secs:.0f} s is outside this channel's {pol['min_s']}-{pol['max_s']} s"]
    if pol["needs_ok"]:
        return ["waits for Avles's OK (python -m factory ok <id>)"]
    if d.precheck:
        report = d.precheck(folder)
        if report is not None and report.verdict == "FIX":
            (folder / "report.txt").write_text(report.text(), encoding="utf-8")
            return ["storycraft found a must-fix problem (report.txt)"]
    why = []
    if ch["youtube"]:
        _, left = media.deliverable(final, _yt_profile(ch), always_encode=False)
        why += [f"YouTube file: {p}" for p in left]
    if ch["instagram"]:
        _, left = media.deliverable(final, "reels", always_encode=True)
        why += [f"Instagram file: {p}" for p in left]
    return why


# ---------------------------------------------------------------------------------------------- produce
def write(l: Ledger, cfg: dict, d: Deps) -> int:
    """Top up each writing channel's story bank (fastcraft) within the AI budget. Stops at BudgetSpent."""
    import fastcraft
    from .ai import BudgetSpent, strip_markdown_title
    got = 0
    for key, ch in cfg["channels"].items():
        w = ch["writer"]
        if not w or d.ai is None:
            continue
        want = ch["bank_target"] - len(list(fastcraft.bank_dir(w).glob("*.json")))
        if want <= 0:
            continue
        channel, host, topics = fastcraft.brief(w)
        ask = lambda p, tokens: strip_markdown_title(d.ai.ask(p, tokens))
        try:
            got += fastcraft.bank_round(w, min(3, want), channel, topics, ask, host)
        except BudgetSpent as e:
            l.event("ai:budget", str(e))
            d.log(f"  write: {e}. Written stories stay parked for the next tick.")
            break
    return got


def render(l: Ledger, cfg: dict, d: Deps) -> int:
    """Banked stories -> videos, enough to keep each channel's YouTube buffer full plus one day spare."""
    import fastcraft
    if l.cooling("render"):  # another job has the graphics card (e.g. a battle film render)
        return 0
    made = 0
    for key, ch in cfg["channels"].items():
        w = ch["writer"]
        if not w or d.render is None:
            continue
        per_day = len(ch["youtube"]["slots_utc"])
        stock = l.q("SELECT COUNT(*) n FROM videos v WHERE channel=? AND state IN ('new','ready') AND NOT EXISTS "
                    "(SELECT 1 FROM posts p WHERE p.video_id=v.id AND p.platform='youtube')", key)[0]["n"]
        need = per_day * (ch["youtube"]["buffer_days"] + 1) - stock
        # one per tick (every 30 min): enough for 2 posts a day, and never a long graphics-card burst that
        # starves a film render sharing the card (22 Dec)
        files = sorted(fastcraft.bank_dir(w).glob("*.json"))[:min(1, max(0, need))]
        if not files:
            continue
        stories = [json.loads(f.read_text(encoding="utf-8")) for f in files]
        outs = d.render(w, stories)
        rendered = {_title(o) for o in outs}
        skipped = fastcraft.bank_dir(w) / "not_rendered"
        for f, s in zip(files, stories):  # only after the render returned: a crash keeps the stories for the next tick
            if s.get("title") in rendered:
                f.unlink()
            else:  # the renderer skipped it (voiced too short): keep the written story, never delete AI work unseen
                skipped.mkdir(exist_ok=True)
                f.replace(skipped / f.name)
        made += len(outs)
        lost = len(files) - len(outs)
        l.event("render", f"{key}: {len(outs)} of {len(files)} banked stories rendered"
                + (f"; {lost} skipped by the renderer, kept in {skipped}" if lost else ""))
    return made


def _title(final: Path) -> str:
    m = final.parent / "meta.json"
    return json.loads(m.read_text(encoding="utf-8")).get("title", "") if m.exists() else ""


# ---------------------------------------------------------------------------------------------- youtube
def world_titles(l: Ledger, v: dict) -> dict[str, str]:
    """{language code: title} from titles.json in the video's folder; {} without one. A title YouTube would refuse
    (empty, over 100 characters, < or >) is left out and logged, so a bad translation never stops the upload."""
    f = Path(v["folder"]) / "titles.json"
    if not f.exists():
        return {}
    try:
        got = json.loads(f.read_text(encoding="utf-8"))
        pairs = [(lang, str(t).strip()) for lang, t in got.items()]
    except (ValueError, AttributeError) as e:
        l.event("youtube:titles", f"titles.json is not a language-to-title list: {e}", v["id"], "youtube")
        return {}
    good = {lang: t for lang, t in pairs if t and len(t) <= 100 and not set(t) & set("<>")}
    if len(good) < len(pairs):
        l.event("youtube:titles", f"left out: {', '.join(k for k, _ in pairs if k not in good)}", v["id"], "youtube")
    return good


def youtube(l: Ledger, cfg: dict, d: Deps) -> int:
    from .ai import next_reset
    from .youtube import AuthBroken, Blocked, Refused, UploadLimit
    sent = 0
    t = now()
    l.db.execute("UPDATE posts SET state='published', updated_at=? WHERE platform='youtube' AND state='scheduled' "
                 "AND publish_at!='' AND publish_at<=?", (iso(t), iso(t)))
    for key, ch in cfg["channels"].items():
        y = ch["youtube"]
        if not (d.data / ch["yt_token"]).exists():
            l.set_health(f"yt:{key}", False, f"not signed in: python -m factory login {key}")
            continue
        if l.cooling(f"yt:{key}"):
            continue
        client = d.yt(key, ch)
        try:
            _reconcile(l, key, client)
            day = l.q("SELECT COUNT(*) n FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.channel=? AND "
                      "p.platform='youtube' AND p.started_at>?", key, iso(t - timedelta(hours=24)))[0]["n"]
            taken = [parse(r["publish_at"]) for r in l.q(
                "SELECT p.publish_at FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.channel=? AND "
                "p.platform='youtube' AND p.publish_at!=''", key)]
            slots = plan.youtube_slots(t, taken, slots_utc=y["slots_utc"], buffer_days=y["buffer_days"])
            blocked = ""
            queue = l.q("SELECT * FROM videos v WHERE channel=? AND state='ready' AND NOT EXISTS (SELECT 1 FROM posts p "
                        "WHERE p.video_id=v.id AND p.platform='youtube') ORDER BY lane, id", key)
            for slot, v in zip(slots, queue):
                if day >= y["max_uploads_24h"]:
                    break
                f, left = media.deliverable(Path(v["folder"]) / "final.mp4", _yt_profile(ch), always_encode=False)
                if left:  # the file changed after its check: hold it rather than send a bad file
                    l.move_video(v["id"], "ready", "held", "YouTube file: " + "; ".join(left))
                    continue
                l.claim(v["id"], "youtube", "uploading", publish_at=iso(slot))
                day += 1
                try:
                    vid_id = client.upload(f, v["title"], v["description"], slot, ch.get("tags", YT_TAGS), ch.get("category", "24"),
                                           titles=world_titles(l, v))
                except UploadLimit as e:
                    l.release(v["id"], "youtube", str(e))
                    l.cool(f"yt:{key}", (t + timedelta(hours=24)).timestamp(), "YouTube upload limit for this channel")
                    break
                except Blocked as e:  # not this video's fault: it keeps its tries, the channel rests
                    l.release(v["id"], "youtube", f"blocked: {e}")
                    until = next_reset(t.timestamp(), YT_QUOTA_RESET) if e.quota else (t + timedelta(minutes=30)).timestamp()
                    l.cool(f"yt:{key}", until, str(e)[:300])
                    blocked = str(e)[:400]
                    break
                except Refused as e:
                    l.release(v["id"], "youtube", str(e))
                    refused = l.q("SELECT COUNT(*) n FROM events WHERE video_id=? AND kind='youtube:released' AND "
                              "detail NOT LIKE 'blocked:%'", v["id"])
                    if refused[0]["n"] >= YT_REFUSALS:
                        l.move_video(v["id"], "ready", "held", f"YouTube refused it {YT_REFUSALS} times: {e}")
                    continue
                l.move_post(v["id"], "youtube", "uploading", "scheduled", remote_id=vid_id, url=_yt_url(ch, vid_id))
                mirror(v, "youtube", id=vid_id, url=_yt_url(ch, vid_id), publish_at=iso(slot))
                cover = Path(v["folder"]) / "cover.jpg"
                if ch.get("format") == "long" and cover.exists():
                    try:
                        client.thumbnail(vid_id, cover)
                    except ClipperError as e:  # the video is up and scheduled; only its picture is YouTube's pick
                        l.event("youtube:thumbnail", str(e)[:500], v["id"], "youtube")
                d.log(f"  YouTube {key}: {v['title']} -> {vid_id} at {slot:%a %H:%M} UTC")
                sent += 1
            l.set_health(f"yt:{key}", not blocked, f"blocked, resting: {blocked}" if blocked else
                         f"{len(slots)} free slots, {day} uploads in 24 h")
        except AuthBroken as e:
            for r in l.q("SELECT p.video_id FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.channel=? AND "
                         "p.platform='youtube' AND p.state='uploading' AND p.remote_id=''", key):
                l.release(r["video_id"], "youtube", "sign-in broke before the upload started")
            l.set_health(f"yt:{key}", False, f"{e}. Fix: python -m factory login {key}")
        except ClipperError as e:  # outcome unknown: an 'uploading' row is settled by _reconcile on a later tick
            l.set_health(f"yt:{key}", False, str(e)[:500])
            l.event("youtube:error", str(e), platform="youtube")
    return sent


def _yt_profile(ch: dict) -> str:
    return "long" if ch.get("format") == "long" else "shorts"


def _yt_url(ch: dict, vid_id: str) -> str:
    return f"https://youtu.be/{vid_id}" if ch.get("format") == "long" else f"https://youtube.com/shorts/{vid_id}"


def _reconcile(l: Ledger, key: str, client) -> None:
    """Uploads left 'uploading' by a crash: if YouTube has the title, record it; if not, release it."""
    stale = l.q("SELECT p.*, v.title FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.channel=? AND "
                "p.platform='youtube' AND p.state='uploading' AND p.started_at<?", key, iso(now() - RECONCILE_AFTER))
    if not stale:
        return
    have = {u["title"]: u["id"] for u in client.recent_uploads()}
    for p in stale:
        if p["title"][:100] in have:
            yid = have[p["title"][:100]]
            l.move_post(p["video_id"], "youtube", "uploading", "scheduled", remote_id=yid, url=f"https://youtu.be/{yid}")
            mirror(l.video(p["video_id"]), "youtube", id=yid, url=f"https://youtu.be/{yid}",
                   publish_at=p["publish_at"])
        else:
            l.release(p["video_id"], "youtube", "not on the channel after a cut-off upload")


# ---------------------------------------------------------------------------------------------- reels
def instagram(l: Ledger, cfg: dict, d: Deps) -> int:
    return reels("instagram", l, cfg, d)


def facebook(l: Ledger, cfg: dict, d: Deps) -> int:
    return reels("facebook", l, cfg, d)


ARCHIVE_PER_TICK = 10


def archive(l: Ledger, cfg: dict, d: Deps) -> int:
    """Avles 21 Dec: once a video is live on every platform it goes to, save it to that channel's Google Drive,
    check the copy, then delete it from the laptop. Only big files go; scripts, captions and thumbnails stay."""
    if d.drive is None:
        return 0
    from .drive import big_files
    done = 0
    for key, ch in cfg["channels"].items():
        token = d.data / f"drive_{ch['yt_token']}"
        if not token.exists():
            l.set_health(f"drive:{key}", False, f"not signed in: python -m factory drive-login {key}")
            continue
        wanted = ["youtube"] + [p for p in ("instagram", "facebook") if ch.get(p)]
        rows = l.q("SELECT * FROM videos v WHERE channel=? AND NOT EXISTS (SELECT 1 FROM posts p WHERE "
                   "p.video_id=v.id AND p.platform='drive') ORDER BY id", key)
        todo = []
        for v in rows:
            got = {r["platform"]: r["state"] for r in l.q("SELECT platform, state FROM posts WHERE video_id=?", v["id"])}
            # failed = that platform can't take it (too long, too big): nothing more will be posted from this file
            if got.get("youtube") == "published" and all(got.get(p) in ("published", "failed") for p in wanted):
                todo.append(v)
        if not todo:
            continue
        drv = d.drive(token)
        folder = drv.folder(f"{ch['name']} archive")
        for v in todo[:ARCHIVE_PER_TICK - done]:
            src = Path(v["folder"]) / "final.mp4"
            if not src.exists():
                continue
            up = drv.upload(src, f"{v['id'].replace('/', '_')} - {v['title'][:80]}.mp4", folder)
            if int(up.get("size", -1)) != src.stat().st_size or drv.size(up["id"]) != src.stat().st_size:
                l.event("drive:mismatch", f"Drive has {up.get('size')} bytes, laptop {src.stat().st_size}", v["id"], "drive")
                continue  # never delete a file whose copy isn't proven whole
            l.claim(v["id"], "drive", "published", remote_id=up["id"], url=up.get("webViewLink", ""))
            freed = 0
            for f in big_files(Path(v["folder"])):
                freed += f.stat().st_size
                f.unlink()
            l.event("drive:freed", f"{freed / 1e6:.0f} MB", v["id"], "drive")
            d.log(f"  Drive {key}: {v['id']} saved, {freed / 1e6:.0f} MB freed on the laptop")
            done += 1
        index = ["video,title,youtube,instagram,facebook,drive,live_at"]
        for v in l.q("SELECT * FROM videos WHERE channel=? AND EXISTS (SELECT 1 FROM posts p WHERE p.video_id=videos.id "
                     "AND p.platform='drive') ORDER BY id", key):
            u = {r["platform"]: r for r in l.q("SELECT * FROM posts WHERE video_id=?", v["id"])}
            cell = lambda p: (u[p]["url"] or "") if p in u else ""
            index.append(",".join('"' + str(x).replace('"', "'") + '"' for x in (
                v["id"], v["title"], cell("youtube"), cell("instagram"), cell("facebook"), cell("drive"),
                u["youtube"]["publish_at"] if "youtube" in u else "")))
        drv.put_text("index.csv", folder, "\n".join(index) + "\n")
        l.set_health(f"drive:{key}", True, f"{done} saved this run")
        if done >= ARCHIVE_PER_TICK:
            break
    return done


def reels(platform: str, l: Ledger, cfg: dict, d: Deps) -> int:
    """Instagram and Facebook Page Reels share one state machine (Avles 20 Dec: the same video on every platform).
    Move every in-flight Reel one step, then start at most one new Reel if the pace allows."""
    from clipper.publish_instagram import TrialRefused
    pre = {"instagram": "ig", "facebook": "fb"}[platform]
    done = 0
    for key, ch in cfg["channels"].items():
        conf = ch.get(platform)
        if not conf:
            continue
        ig = getattr(d, platform).client(conf)  # this channel's own account
        try:
            for p in l.q("SELECT p.*, v.folder, v.description FROM posts p JOIN videos v ON v.id=p.video_id WHERE "
                         "v.channel=? AND p.platform=? AND p.state IN ('container','processing','publishing',"
                         "'retry') ORDER BY p.started_at", key, platform):
                done += _advance(platform, l, d, p, conf)
            posted = [t for t in (parse(r["started_at"]) for r in l.q(
                "SELECT p.started_at FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.channel=? AND "
                "p.platform=? AND p.state!='failed'", key, platform)) if t]
            if platform == "facebook":
                done += _fb_ahead(l, d, key, conf, ig)
            used, limit = ig.room()
            l.set_health(f"{pre}:{key}", True, f"{used}/{limit} Meta posts in 24 h")
            if not plan.instagram_due(now(), posted, per_day=conf["per_day"], min_gap_h=conf["min_gap_h"],
                                      meta_used=used, meta_limit=limit):
                continue
            v = next(iter(l.q("SELECT * FROM videos v WHERE channel=? AND state='ready' AND NOT EXISTS (SELECT 1 "
                              "FROM posts p WHERE p.video_id=v.id AND p.platform=?) ORDER BY lane, id", key, platform)),
                     None)
            if v is None:
                continue
            trial = conf["trial"] and not l.cooling(f"{pre}:trial:{key}")
            try:
                cid = ig.create(v["description"], ai_label=conf["ai_label"], trial=trial)
            except TrialRefused as e:  # asked again after TRIAL_REST: one refusal must not end the trial bet
                l.cool(f"{pre}:trial:{key}", (now() + TRIAL_REST).timestamp(), f"trial Reels refused: {e}")
                l.event(f"{platform}:trial_off", f"normal Reels until {iso(now() + TRIAL_REST)}: {e}", v["id"], platform)
                cid = ig.create(v["description"], ai_label=conf["ai_label"], trial=False)
                trial = False
            l.claim(v["id"], platform, "container", container_id=cid)
            l.event(f"{platform}:trial" if trial else f"{platform}:normal", cid, v["id"], platform)
            p = l.q("SELECT p.*, v.folder, v.description FROM posts p JOIN videos v ON v.id=p.video_id "
                    "WHERE p.video_id=? AND p.platform=?", v["id"], platform)[0]
            done += _advance(platform, l, d, p, conf)
        except ClipperError as e:  # expired login (ReconnectNeeded) or missing setup: shown, other channels go on
            l.set_health(f"{pre}:{key}", False, str(e)[:500])
    return done


FB_AHEAD_PER_TICK = 4


def _fb_ahead(l: Ledger, d: Deps, key: str, conf: dict, fb) -> int:
    """Facebook can hold a Reel and post it at a set time, so every video already scheduled on YouTube is handed to
    Facebook now for the same minute: it then goes out even when the laptop is off (Avles 22 Dec)."""
    t = now()
    done = 0
    for v in l.q("SELECT v.*, p.publish_at AS yt_at FROM videos v JOIN posts p ON p.video_id=v.id AND p.platform='youtube' "
                 "WHERE v.channel=? AND v.state='ready' AND p.state='scheduled' AND p.publish_at>? AND p.publish_at<? "
                 "AND NOT EXISTS (SELECT 1 FROM posts f WHERE f.video_id=v.id AND f.platform='facebook') ORDER BY p.publish_at",
                 key, iso(t + timedelta(minutes=30)), iso(t + timedelta(days=28)))[:FB_AHEAD_PER_TICK]:
        l.claim(v["id"], "facebook", "container", container_id=fb.create(v["description"], ai_label=conf["ai_label"],
                                                                        trial=False), publish_at=v["yt_at"])
        p = l.q("SELECT p.*, v.folder, v.description FROM posts p JOIN videos v ON v.id=p.video_id "
                "WHERE p.video_id=? AND p.platform='facebook'", v["id"])[0]
        done += _advance("facebook", l, d, p, conf)
    return done


def _advance(platform: str, l: Ledger, d: Deps, p, conf: dict) -> int:
    ig, vid, st = getattr(d, platform).client(conf), p["video_id"], p["state"]
    if p["next_try_at"] and parse(p["next_try_at"]) > now():
        return 0
    try:
        if st == "retry":
            cid = ig.create(p["description"], ai_label=conf["ai_label"], trial=False)
            l.move_post(vid, platform, "retry", "container", container_id=cid)
            st, p = "container", {**dict(p), "container_id": cid}
        if st == "container":
            f, left = media.deliverable(Path(p["folder"]) / "final.mp4", "reels", always_encode=True)
            if left:
                l.move_post(vid, platform, "container", "failed", last_error="; ".join(left))
                return 0
            answer = ig.send(p["container_id"], f)
            l.move_post(vid, platform, "container", "processing",
                        last_error="Meta answered ProcessingFailedError; waiting for its status" if
                        answer == "processing_failed" else "")
            st = "processing"
        if st == "processing":
            code, detail = ig.state(p["container_id"])
            if code in ("ERROR", "EXPIRED"):
                give_up = p["attempts"] + 1 >= IG_RETRIES + 1
                l.move_post(vid, platform, "processing", "failed" if give_up else "retry",
                            attempts=p["attempts"] + 1, last_error=f"Meta status {code}: {detail}")
                return 0
            if code == "PUBLISHED":  # published by an earlier run that stopped before saving it
                l.move_post(vid, platform, "processing", "publishing")
                l.move_post(vid, platform, "publishing", "published", last_error="published; media id not saved")
                return 1
            if code != "FINISHED":
                # Meta's upload gives up when its processing passes ~35 s (load on its side, not our file) and that
                # container then never leaves IN_PROGRESS: a new upload later passes, so don't wait for the 24 h EXPIRE
                stuck = "ProcessingFailedError" in (p["last_error"] or "") and \
                    now() - parse(p["updated_at"]) > IG_STUCK
                if stuck:
                    give_up = p["attempts"] + 1 >= IG_STUCK_RETRIES
                    l.move_post(vid, platform, "processing", "failed" if give_up else "retry",
                                attempts=p["attempts"] + 1, last_error="Meta dropped the upload; sending it again")
                return 0  # IN_PROGRESS: Meta is still working; the next tick looks again
            l.move_post(vid, platform, "processing", "publishing")
            st = "publishing"
        if st == "publishing":
            code, _ = ig.state(p["container_id"])
            if code == "PUBLISHED":
                l.move_post(vid, platform, "publishing", "published", last_error="published; media id not saved")
                return 1
            at = parse(p["publish_at"]) if platform == "facebook" and p["publish_at"] else None
            media_id = ig.publish(p["container_id"], p["description"], **({"at": at} if at else {}))
            link = ig.permalink(media_id)
            l.move_post(vid, platform, "publishing", "published", remote_id=media_id, url=link)
            mirror(l.video(vid), platform, media_id=media_id, permalink=link)
            d.log(f"  {platform}: {vid} -> {media_id}")
            return 1
    except ClipperError as e:
        from clipper.publish_instagram import ReconnectNeeded
        if isinstance(e, ReconnectNeeded):
            raise
        # an outage doesn't use up the Reel's tries; its own problems (and account blocks) do
        l.fail_step(vid, platform, str(e), retry_in_s=30 * 60, max_attempts=4, counts=blame(str(e)) != "outage")
    return 0


# ---------------------------------------------------------------------------------------------- measure
def collect(l: Ledger, cfg: dict, d: Deps) -> int:
    """Numbers at 24 h, 72 h and 7 days after publishing, with YouTube's retention curve."""
    from clipper import publish_instagram as old_ig
    taken = 0
    t = now()
    for p in l.q("SELECT p.*, v.channel FROM posts p JOIN videos v ON v.id=p.video_id WHERE p.state='published' "
                 "AND p.remote_id!=''"):
        published = parse(p["publish_at"]) or parse(p["updated_at"])
        have = {r["age"] for r in l.q("SELECT age FROM metrics WHERE video_id=? AND platform=?", p["video_id"],
                                      p["platform"])}
        ages = plan.metric_ages(published, t, have)
        if not ages:
            continue
        ch = cfg["channels"][p["channel"]]
        try:
            if p["platform"] == "youtube":
                client = d.yt(p["channel"], ch)
                totals, curve = client.watch(p["remote_id"], published.date().isoformat())
                data = {**client.status([p["remote_id"]]).get(p["remote_id"], {}), **totals}
            else:
                data, curve = old_ig.stats(p["remote_id"]), []
        except ClipperError as e:
            key = f"{'yt' if p['platform'] == 'youtube' else 'ig'}:{p['channel']}:numbers"
            hint = " Sign in again with the Analytics box ticked." if "403" in str(e) else ""
            l.set_health(key, False, f"{str(e)[:300]}{hint}")
            continue
        data["hours"] = round((t - published).total_seconds() / 3600, 1)  # the true age of these numbers
        for age in ages:
            l.db.execute("INSERT OR REPLACE INTO metrics VALUES (?,?,?,?,?,?)",
                         (p["video_id"], p["platform"], age, json.dumps(data), json.dumps(curve), iso(t)))
            taken += 1
    winners(l)
    return taken


def winners(l: Ledger) -> list[str]:
    """Runbook R14A.2: at 72 h, views >= 3x the channel's median AND % watched >= the channel's median -> winner.
    Medians are over the channel's own non-re-run videos; a video without a % watched number can't be judged."""
    import statistics
    rows = l.q("SELECT v.id, v.channel, v.winner, v.rerun_of, m.data FROM metrics m JOIN videos v ON v.id=m.video_id "
               "WHERE m.platform='youtube' AND m.age='72h'")
    by: dict[str, list] = {}
    for r in rows:
        if not r["rerun_of"]:
            by.setdefault(r["channel"], []).append(json.loads(r["data"]))
    found = []
    for r in rows:
        base = by.get(r["channel"], [])
        pcts = [b["averageViewPercentage"] for b in base if b.get("averageViewPercentage") is not None]
        data = json.loads(r["data"])
        if r["winner"] or r["rerun_of"] or len(base) < 5 or not pcts or data.get("averageViewPercentage") is None:
            continue
        if data.get("views", 0) >= 3 * statistics.median(b.get("views", 0) for b in base) and \
                data["averageViewPercentage"] >= statistics.median(pcts):
            l.db.execute("UPDATE videos SET winner=1 WHERE id=?", (r["id"],))
            l.event("video:winner", f"{data.get('views')} views, {data['averageViewPercentage']}% watched", r["id"], "youtube")
            found.append(r["id"])
    return found


# ---------------------------------------------------------------------------------------------- health
def health(l: Ledger, cfg: dict, d: Deps) -> int:
    """Sign-ins: YouTube by a real token refresh, Instagram from its saved check. Shows sign-in age, because a
    Google app left in 'Testing' kills sign-ins after 7 days (fix: publish the app once in Google Cloud)."""
    from clipper import publish_instagram as old_ig
    from .youtube import AuthBroken
    for key, ch in cfg["channels"].items():
        tf = d.data / ch["yt_token"]
        if not tf.exists():
            l.set_health(f"yt:{key}:signin", False, f"not signed in: python -m factory login {key}")
            continue
        age = (datetime.now().timestamp() - tf.stat().st_mtime) / 86400
        try:
            d.yt(key, ch).access()
            l.set_health(f"yt:{key}:signin", True, f"works, signed in {age:.0f} days ago")
        except AuthBroken as e:
            l.set_health(f"yt:{key}:signin", False, f"{e} (signed in {age:.0f} days ago). Fix: python -m factory "
                                                    f"login {key}; to stop 7-day expiry, publish the Google app")
    if any(ch["instagram"] for ch in cfg["channels"].values()):
        s = old_ig.status()
        l.set_health("ig:signin", s.get("state") == "ok", s.get("msg") or s.get("state", ""))
    return 0
