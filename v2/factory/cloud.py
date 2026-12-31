"""Instagram without the laptop: finished Reels are handed to a small script that runs in a Google account of ours
(script/Code.gs), which posts them at our pace and takes the 24 h / 72 h / 7 d numbers.

One owner per Reel: handing it over is a ledger row (instagram, state 'cloud'), and the laptop never posts a video that
has a row. YouTube and Facebook need no cloud: both hold uploads until their publish time (youtube.buffer_days).
Switched on per channel in channels.json: "instagram": {..., "cloud": true, "ahead": 60}, plus "slots_utc":
["23:00", ...] for fixed posting times, one Reel each (else per_day and min_gap_h set the pace), plus "cloud_drive":
"<channel>" to use that channel's Google Drive instead of its own: one script then posts for every channel. The laptop keeps posting until
the script has run once, so nothing stops while the one-time setup is still open.
"""
from __future__ import annotations

import hashlib
import json
import secrets
from datetime import timedelta
from pathlib import Path

from clipper.common import ClipperError, env, http_json

from . import media, parts, plan
from .instagram import five_tags
from .ledger import Ledger, iso, now, parse
from .youtube import Channel  # its token refresh works for any Google sign-in file

FILES = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
MAX_BYTES = 45_000_000        # Google Apps Script sends at most 50 MB in one call
SENDS_PER_TICK = 10
RECALL_AFTER = timedelta(minutes=10)  # a script run lasts 6 minutes at most, so an older queue is no longer in use
SILENT_AFTER = timedelta(hours=1)
COUNT_DAYS = 14               # YouTube videos this old still get counted


def _net(what: str, e: Exception) -> ClipperError:
    """A dropped connection to Drive as a ClipperError, so sync() shows it on the dashboard and goes on with the next
    channel instead of stopping the whole cloud stage (26 Dec)."""
    return ClipperError(f"Drive {what}: network error ({type(e).__name__})")


class Folder:
    """One Drive folder. The sign-in's drive.file scope shows only files this app made."""

    def __init__(self, token_file: Path, name: str):
        self.google = Channel(token_file)
        q = f"name='{name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        found = self._get(FILES, q=q, fields="files(id)")["files"]
        self.id = found[0]["id"] if found else http_json(
            "POST", FILES, headers=self._h(), json_body={"name": name, "mimeType": "application/vnd.google-apps.folder"})["id"]

    def _h(self) -> dict:
        return {"Authorization": f"Bearer {self.google.access()}"}

    def _get(self, url: str, **params) -> dict:
        return http_json("GET", url, params=params, headers=self._h())

    def files(self) -> dict[str, dict]:
        """{name: {id, size}} of everything in the folder."""
        out, page = {}, ""
        while True:
            got = self._get(FILES, q=f"'{self.id}' in parents and trashed=false", pageSize=1000,
                            fields="nextPageToken,files(id,name,size)", **({"pageToken": page} if page else {}))
            out.update({f["name"]: {"id": f["id"], "size": int(f.get("size", 0))} for f in got["files"]})
            page = got.get("nextPageToken", "")
            if not page:
                return out

    def read(self, file_id: str) -> str:
        import requests
        try:
            r = requests.get(f"{FILES}/{file_id}", params={"alt": "media"}, headers=self._h(), timeout=60)
        except requests.RequestException as e:
            raise _net("read", e) from e
        if r.status_code >= 400:
            raise ClipperError(f"Drive read failed: HTTP {r.status_code} {r.text[:200]}")
        return r.content.decode("utf-8")

    def write(self, name: str, body: bytes, file_id: str = "", mime: str = "application/json") -> None:
        """A new file, or new content for an existing one (Drive swaps the content in one step)."""
        import requests
        edge = secrets.token_hex(16)
        meta = json.dumps({} if file_id else {"name": name, "parents": [self.id]})
        data = (f"--{edge}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
                f"--{edge}\r\nContent-Type: {mime}\r\n\r\n").encode() + body + f"\r\n--{edge}--".encode()
        try:
            r = requests.request("PATCH" if file_id else "POST", f"{UPLOAD}/{file_id}" if file_id else UPLOAD,
                                 params={"uploadType": "multipart"}, data=data, timeout=900,
                                 headers={**self._h(), "Content-Type": f"multipart/related; boundary={edge}"})
        except requests.RequestException as e:
            raise _net(f"upload of {name}", e) from e
        if r.status_code >= 400:
            raise ClipperError(f"Drive upload of {name} failed: HTTP {r.status_code} {r.text[:200]}")

    def delete(self, file_id: str) -> None:
        import requests
        try:
            r = requests.delete(f"{FILES}/{file_id}", headers=self._h(), timeout=60)
        except requests.RequestException as e:
            raise _net("delete", e) from e
        if r.status_code >= 400 and r.status_code != 404:
            raise ClipperError(f"Drive delete failed: HTTP {r.status_code} {r.text[:200]}")


def sync(l: Ledger, cfg: dict, d) -> int:
    """One round per channel: read what the script did, then give it the new queue. Returns Reels handed over."""
    sent = 0
    for key, ch in cfg["channels"].items():
        conf = ch.get("instagram") or {}
        if not conf.get("cloud") and not _rows(l, key):
            continue
        try:
            host = cfg["channels"][conf.get("cloud_drive", key)]
            sent += _channel(l, d, key, ch, conf, sent, d.data / f"drive_{host['yt_token']}")
        except ClipperError as e:  # shown on the dashboard; the script goes on with the queue it already has
            l.set_health(f"cloud:{key}", False, str(e)[:500])
        except Exception as e:  # noqa: BLE001  a failed encode or a surprise answer: this channel only (26 Dec)
            l.set_health(f"cloud:{key}", False, f"{type(e).__name__}: {str(e)[:450]}")
            l.event("cloud:error", f"{type(e).__name__}: {e}", platform="instagram")
    return sent


def _rows(l: Ledger, key: str) -> list:
    """Reels handed to the cloud: one row per Reel, so a video going up as parts has one row per part (27 Dec)."""
    return l.q("SELECT v.*, p.started_at, p.platform AS row FROM posts p JOIN videos v ON v.id=p.video_id WHERE "
               "v.channel=? AND (p.platform='instagram' OR p.platform LIKE 'instagram:%') AND p.state='cloud' "
               "ORDER BY v.lane, v.id, p.platform", key)


def _item(v) -> str:
    """The script's name for this Reel: the video id, and "<video id>#<k>" for part k > 1 of a split video."""
    k = parts.split(v["row"])[1]
    return v["id"] if k == 1 else f"{v['id']}#{k}"


def _name(item_id: str) -> str:
    return item_id.replace("/", "_").replace("#", "_part") + ".mp4"


def _file(l: Ledger, v) -> tuple[Path | None, list[str]]:
    """The Reel file for this row: the whole video, or its part (factory/parts.py)."""
    final = Path(v["folder"]) / "final.mp4"
    vid_plan = parts.get(l, v["id"], "instagram")
    if vid_plan is None:
        return media.deliverable(final, "reels", always_encode=True)
    f = parts.part_file(final, vid_plan, parts.split(v["row"])[1], "instagram")
    return (None, left) if (left := media.problems(f, "reels")) else (f, [])


def _channel(l: Ledger, d, key: str, ch: dict, conf: dict, sent: int, drive_token: Path) -> int:
    from clipper.styles import tidy_punct

    from .stages import cloud_posts, mirror, next_reels
    box = d.cloud(drive_token, f"{ch['name']} cloud posting")
    files = box.files()  # before the state: a Reel posted in between is then missing here but present there
    if "state.json" not in files:
        if _rows(l, key):
            raise ClipperError("state.json is gone from the Drive folder: Reels already handed over can't be checked, "
                               "so nothing new is sent. Restore it from Drive's bin")
        last = l.q("SELECT MAX(p.started_at) t FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.channel=? AND "
                   "p.platform='instagram' AND p.state!='failed'", key)[0]["t"]
        box.write("state.json", json.dumps({"items": {}, "last_post_at": last or ""}).encode())
        files = box.files()
    state = json.loads(box.read(files["state.json"]["id"]))

    for v in _rows(l, key):
        s = state["items"].get(_item(v)) or {}
        if s.get("state") == "published":
            l.move_post(v["id"], v["row"], "cloud", "published", remote_id=s.get("media_id", ""),
                        url=s.get("url", ""), publish_at=s["published_at"])
            if s.get("song") or s.get("no_song"):  # for comparing Reels with and without one
                l.event("instagram:song", s.get("song") or f"left out: {s['no_song']}", v["id"], v["row"])
            mirror(v, v["row"], media_id=s.get("media_id", ""), permalink=s.get("url", ""))
        elif s.get("state") == "failed":
            l.move_post(v["id"], v["row"], "cloud", "failed", last_error=s.get("error", ""))
    _numbers(l, key, state)
    if state.get("ran_at"):
        l.set_health(f"cloud:{key}:ran", True, "the script is set up, so new Reels are posted by it")

    on = cloud_posts(l, key, conf)
    room = min(conf["ahead"] - len(_rows(l, key)), SENDS_PER_TICK - sent) if on else 0
    new, too_big = 0, []
    # the rest of a video the laptop had started posting as parts before the cloud took this channel over
    while on and new < room and (nxt := parts.next_part(l, key, "instagram")) is not None:
        v, k = nxt
        for j in range(k, parts.total(l, v["id"], "instagram") + 1):
            if l.post(v["id"], parts.key("instagram", j)) is None:
                l.claim(v["id"], parts.key("instagram", j), "cloud")
                new += 1
    for v in next_reels(l, key, "instagram"):
        if new >= room:
            break
        # a video longer than one Reel goes to the cloud as parts, every part a Reel of its own in the queue (27 Dec)
        n = parts.plan(l, v["id"], "instagram", Path(v["folder"]) / "final.mp4", conf)
        if n > 1 and new + n > room and new:
            break  # all of its parts go together, in order; next time there's room
        rows = [{**dict(v), "row": parts.key("instagram", k)} for k in range(1, n + 1)]
        files_ = [_file(l, r) for r in rows]
        bad = [f"{v['id']}: {'; '.join(left) or 'over 45 MB'}" for f, left in files_ if left or f.stat().st_size > MAX_BYTES]
        if bad:
            too_big.append(bad[0])
            continue
        for r in rows:
            l.claim(v["id"], r["row"], "cloud")
        new += n

    recalled_f = d.data / f"cloud_{key}.json"
    try:
        recalled = json.loads(recalled_f.read_text(encoding="utf-8")) if recalled_f.exists() else {}
    except ValueError:  # cut off by a crash mid-write: start the 10-minute recall clocks again rather than stop here
        recalled = {}
    queue, back = [], []
    for v in _rows(l, key):
        item = _item(v)
        name = _name(item)
        if item not in state["items"] and not (v["state"] == "ready" and conf.get("cloud")):
            back.append((v["id"], v["row"], item))  # pulled by Avles, or the cloud was switched off
            continue
        recalled.pop(item, None)
        if item in state["items"]:  # in progress: it stays listed until the script is done with it
            size = files.get(name, {}).get("size", 0)
        else:
            f, _ = _file(l, v)
            size = f.stat().st_size
            if files.get(name, {}).get("size") != size:
                box.write(name, f.read_bytes(), files.get(name, {}).get("id", ""), "video/mp4")
        k, n = parts.split(v["row"])[1], parts.total(l, v["id"], "instagram")
        queue.append({"id": item, "caption": tidy_punct(five_tags(parts.caption(v["description"], k, n))), "video": name,
                      "bytes": size})
        songs = conf.get("songs") or {}  # Instagram's own songs, per Reel: {"volume": 5, "reels": {item: audio_id}}
        if item in songs.get("reels", {}):
            queue[-1]["song"] = {"audio_id": songs["reels"][item], "audio_volume": songs["volume"], "video_volume": 100}

    if on:
        _key(box, files, state, d.instagram.client(conf))
    order = {"api": env("IG_GRAPH_VERSION", "v25.0"), "per_day": conf.get("per_day", 0),
             "min_gap_h": conf.get("min_gap_h", 0), "slots_utc": conf.get("slots_utc", []), "ai_label": bool(conf.get("ai_label")), "queue": queue,
             "youtube": [{"id": r["remote_id"], "at": r["publish_at"]} for r in l.q(
                 "SELECT remote_id, publish_at FROM posts WHERE platform='youtube' AND remote_id!='' AND publish_at>? "
                 "ORDER BY publish_at", iso(now() - timedelta(days=COUNT_DAYS)))]}
    body = json.dumps(order, ensure_ascii=False).encode("utf-8")
    old = files.get("plan.json", {}).get("id", "")
    if not old or box.read(old).encode("utf-8") != body:
        box.write("plan.json", body, old)

    # A Reel taken out of the queue is the laptop's again once no run can still be working from the older queue and the
    # script's own record doesn't have it (it writes that down before its first call to Instagram).
    for vid, row, item in back:
        if item in recalled and now() - parse(recalled[item]) > RECALL_AFTER:
            l.release(vid, row, "taken back from the cloud before it was posted")
            del recalled[item]
            if _name(item) in files:
                box.delete(files[_name(item)]["id"])
        else:
            recalled.setdefault(item, iso(now()))
    part = recalled_f.with_suffix(".part")
    part.write_text(json.dumps(recalled), encoding="utf-8")
    part.replace(recalled_f)
    _report(l, key, state, queue, conf, too_big)
    return new


def _key(box, files: dict, state: dict, account) -> None:
    """The Instagram key passes through Drive once: the script stores it privately and names its fingerprint, then the
    file is deleted for good (Drive's API delete skips the bin)."""
    user, token = account.account(), account.token()
    have = state.get("key") == hashlib.sha256(f"{user}:{token}".encode()).hexdigest()[:12]
    old = files.get("key.json", {}).get("id", "")
    if have and old:
        box.delete(old)
    elif not have:
        box.write("key.json", json.dumps({"user": user, "token": token}).encode(), old)


def _numbers(l: Ledger, key: str, state: dict) -> None:
    """Fill in the snapshots the laptop missed. One it can still take itself is left to `collect`, which also gets
    YouTube's watch time."""
    took = {("instagram", s.get("media_id")): s.get("metrics") or {} for s in state["items"].values()}
    took.update({("youtube", vid): m for vid, m in (state.get("youtube") or {}).items()})
    for p in l.q("SELECT * FROM posts WHERE state='published' AND remote_id!='' AND publish_at!='' AND "
                 "(platform IN ('instagram','youtube') OR platform LIKE 'instagram:%')"):
        for age, data in took.get((parts.split(p["platform"])[0], p["remote_id"]), {}).items():
            if age in plan.metric_ages(parse(p["publish_at"]), now(), set()):
                continue
            l.db.execute("INSERT OR IGNORE INTO metrics VALUES (?,?,?,?,?,?)", (
                p["video_id"], p["platform"], age, json.dumps(data), "[]",
                iso(parse(p["publish_at"]) + timedelta(hours=data["hours"]))))


def _report(l: Ledger, key: str, state: dict, queue: list, conf: dict, too_big: list[str]) -> None:
    waiting = sum(q["id"] not in state["items"] for q in queue)
    days = waiting / conf["per_day"] if conf.get("per_day") else 0
    ran = parse(state.get("ran_at", ""))
    says = f"{waiting} Reels waiting in the cloud, {days:.0f} days"
    if too_big:
        says += f"; can't go to the cloud: {', '.join(too_big[:3])}"
    if ran is None:
        l.set_health(f"cloud:{key}", False, f"the script has never run (its one-time setup is missing); {says}")
    elif now() - ran > SILENT_AFTER:
        l.set_health(f"cloud:{key}", False, f"the script last ran {iso(ran)}; {says}")
    else:
        l.set_health(f"cloud:{key}", not state.get("problem"), "; ".join(x for x in (state.get("problem"), says) if x))
