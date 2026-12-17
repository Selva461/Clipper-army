"""Kick via its UNOFFICIAL web API (kick.com/api/v2 — what kick.com's own site calls).

Why unofficial: Kick's official public API (api.kick.com/public/v1) needs OAuth and has no
VOD or clip endpoints. The v2 endpoints sit behind Cloudflare, so plain `requests` often gets
HTTP 403 — `pip install curl_cffi` (browser TLS fingerprint) fixes that in most cases, or use the
Apify route (config/apify_actors.json -> kick_channel_clips). Field names come from public
examples (Nov 2026) and can change without notice; every lookup has fallbacks.

Clip source: a channel's clips (Kick clips live on the streamer's channel, so the baseline for
an outlier is that channel's other clips).
Stream source: past broadcasts + clips (Kick clips have no VOD offset -> estimated from the
clip's creation time, then pinned to the second by the audio check).
Live chat: Kick's public Pusher WebSocket (no login). Emotes arrive as "[emote:ID:NAME]".
Live viewers: livestream.viewer_count on /channels/{slug}.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timedelta

from ..common import ClipperError, env, parse_dt, utcnow
from .base import Post, Vod, is_gambling, pick, to_float, to_int

BASE = "https://kick.com/api/v2"
PUSHER_URL = "wss://ws-us2.pusher.com/app/32cbd69e4b950bf97679?protocol=7&client=js&version=8.4.0&flash=false"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")


def clip_id(url: str) -> str | None:
    m = re.search(r"(clip_[0-9A-Za-z]+)", url)
    return m.group(1) if m else None


class KickAPI:
    def __init__(self):
        try:
            from curl_cffi import requests as creq
            self.s, self.impersonating = creq.Session(impersonate="chrome"), True
        except ImportError:
            import requests
            self.s, self.impersonating = requests.Session(), False
            self.s.headers["User-Agent"] = UA

    def get(self, path: str, **params):
        for attempt in range(4):
            try:
                r = self.s.get(BASE + path, params=params or None, timeout=30, headers={"Accept": "application/json"})
            except Exception as e:  # noqa: BLE001 - curl_cffi / requests network errors differ
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise ClipperError(f"Kick unreachable for {path}: {type(e).__name__}: {str(e)[:160]}") from None
            if r.status_code == 429 and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (403, 503):
                hint = "" if self.impersonating else " Install curl_cffi (pip install curl_cffi) and retry,"
                raise ClipperError(f"Kick blocked {path} (Cloudflare, HTTP {r.status_code}).{hint} "
                                   "or use the Apify route (kick_channel_clips in config/apify_actors.json).")
            if r.status_code >= 400:
                raise ClipperError(f"Kick HTTP {r.status_code} for {path}: {r.text[:200]}")
            return r.json()
        raise ClipperError(f"Kick kept rate-limiting {path}")

    def channel(self, slug: str) -> dict:
        return self.get(f"/channels/{slug}")

    def videos(self, slug: str) -> list[dict]:
        data = self.get(f"/channels/{slug}/videos")
        return data if isinstance(data, list) else data.get("data", [])

    def clips(self, slug: str, sort: str = "view", period: str = "week", limit: int = 100) -> list[dict]:
        out, cursor = [], 0
        while len(out) < limit:
            data = self.get(f"/channels/{slug}/clips", cursor=cursor, sort=sort, time=period)
            batch = data.get("clips", []) if isinstance(data, dict) else data
            out += batch
            cursor = data.get("nextCursor") if isinstance(data, dict) else None
            if not batch or not cursor:
                break
        return out[:limit]

    def livestream(self, slug: str) -> dict | None:
        ls = self.channel(slug).get("livestream")
        return ls if isinstance(ls, dict) else None

    def clip(self, cid: str) -> dict:
        data = self.get(f"/clips/{cid}")
        return data.get("clip", data) if isinstance(data, dict) else data


def clip_to_post(c: dict, fallback_slug: str = "") -> Post | None:
    """Kick clip (raw v2 shape or the Apify kick-scraper shape) -> Post."""
    cid = str(pick(c, "id", "clipId") or "")
    if not cid.startswith("clip_"):
        return None
    slug = str(pick(c, "channel.slug", "slug", "channelName", "channel") or fallback_slug).lower()
    if isinstance(c.get("channel"), dict) and not pick(c, "channel.slug"):
        slug = str(pick(c, "channel.username") or fallback_slug).lower()
    return Post(platform="kick", url=f"https://kick.com/{slug}/clips/{cid}", post_id=cid, creator=slug,
                creator_name=str(pick(c, "channel.username") or slug),
                views=to_int(pick(c, "views", "view_count")), likes=to_int(pick(c, "likes", "likes_count", "like_count")),
                comments=None, shares=None, posted_at=parse_dt(pick(c, "created_at", "createdAt")),
                caption=str(pick(c, "title", "clip_title") or ""),
                duration_s=to_float(pick(c, "duration", "durationSeconds", "duration_seconds")), views_field="views")


class KickClipSource:
    name = "kick"

    def __init__(self):
        self.api = KickAPI()

    @staticmethod
    def owns(url: str) -> bool:
        return "kick.com" in url and clip_id(url) is not None

    def by_urls(self, urls: list[str]) -> list[Post]:
        posts = []
        for u in urls:
            cid = clip_id(u)
            p = clip_to_post(self.api.clip(cid), fallback_slug=u.split("kick.com/")[-1].split("/")[0]) if cid else None
            if p:
                posts.append(p)
        return posts

    def search(self, channels: list[str], limit: int, period: str = "week") -> list[Post]:
        """Kick has no hashtag search: discovery = each channel's most-viewed recent clips."""
        posts = []
        for slug in channels:
            posts += [p for p in (clip_to_post(c, slug) for c in self.api.clips(slug, "view", period, limit)) if p]
        return posts

    def creator_recent(self, channels: list[str], limit: int) -> dict[str, list[Post]]:
        out = {}
        for slug in channels:
            try:  # newest clips = fair baseline; fall back to top clips (inflates the baseline -> scores look lower)
                rows = self.api.clips(slug, "date", "month", limit)
            except ClipperError:
                rows = self.api.clips(slug, "view", "month", limit)
            out[slug] = [p for p in (clip_to_post(c, slug) for c in rows) if p]
        return out


class KickStreams:
    name = "kick"

    def __init__(self):
        self.api = KickAPI()
        self._live_id: dict[str, str] = {}

    def vods(self, slug: str, since: datetime) -> list[Vod]:
        vods = []
        for it in self.api.videos(slug):
            video = it.get("video") or {}
            uuid = video.get("uuid") or it.get("uuid")
            start = parse_dt(pick(it, "start_time", "created_at"))
            dur = (to_float(it.get("duration")) or 0.0) / 1000.0  # milliseconds
            if not uuid or not start or dur <= 0 or is_gambling(pick(it, "categories", "category")):
                continue
            self._live_id[str(uuid)] = str(it.get("id"))
            # the m3u8 "source": yt-dlp gives NOT_FOUND for kick.com VOD pages (checked 29 Nov, yt-dlp 2026.11.23)
            url = it.get("source") or video.get("source") or self.vod_url(str(uuid), slug)
            vods.append(Vod("kick", str(uuid), it.get("session_title") or "", url, start, dur))
        return vods

    def clips_for(self, vod: Vod, slug: str) -> list[dict]:
        live_id = self._live_id.get(vod.vod_id)
        out = []
        for c in self.api.clips(slug, "view", "month", 200):
            if (live_id and str(c.get("livestream_id")) != live_id) or is_gambling(c.get("category")):
                continue
            created = parse_dt(pick(c, "created_at", "createdAt"))
            dur = to_float(pick(c, "duration", "durationSeconds")) or 30.0
            if not created:
                continue
            offset = (created - vod.started_at).total_seconds() - dur  # clip assumed to end when it was made
            if 0 <= offset <= vod.duration_s:
                out.append({"title": c.get("title", ""), "url": f"https://kick.com/{slug}/clips/{c.get('id')}",
                            "views": to_int(pick(c, "views", "view_count")) or 0, "offset": offset, "exact": False})
        return out

    def top_clips(self, slug: str, hours: float = 30.0) -> list[dict]:
        """Most-viewed clips of the last day/week (Kick has no exact VOD offset: we estimate it from
        the clip's creation time when its broadcast is in the VOD list, else the clip is the source)."""
        return self._clip_rows(slug, "day" if hours <= 24 else "week", utcnow() - timedelta(hours=hours))

    def archive_clips(self, slug: str, max_pages: int = 3) -> list[dict]:
        """All-time favourites. Kick's site offers an all-time sort; the API value 'all' is assumed
        (unverified) and falls back to the last month if Kick rejects it."""
        try:
            return self._clip_rows(slug, "all", None, 100 * max_pages)
        except ClipperError:
            return self._clip_rows(slug, "month", None, 100 * max_pages)

    def _clip_rows(self, slug: str, period: str, cutoff, limit: int = 100) -> list[dict]:
        vods = {}
        try:
            for v in self.vods(slug, utcnow()):
                vods[self._live_id.get(v.vod_id)] = v
        except ClipperError:
            pass
        out = []
        for c in self.api.clips(slug, "view", period, limit):
            created = parse_dt(pick(c, "created_at", "createdAt"))
            if (cutoff and created and created < cutoff) or is_gambling(c.get("category")):
                continue
            dur = to_float(pick(c, "duration", "durationSeconds")) or 30.0
            vod = vods.get(str(c.get("livestream_id")))
            off = (created - vod.started_at).total_seconds() - dur if vod and created else None
            out.append({"title": c.get("title", ""), "url": f"https://kick.com/{slug}/clips/{c.get('id')}",
                        "views": to_int(pick(c, "views", "view_count")) or 0, "duration": dur,
                        "offset": off if off is not None and 0 <= off <= vod.duration_s else None,
                        "video_id": vod.vod_id if vod else None, "vod_url": vod.url if vod else None,
                        "created_at": pick(c, "created_at", "createdAt"), "exact": False,
                        "clipper": pick(c, "creator.username", "creator.slug")})
        return sorted(out, key=lambda c: -c["views"])

    def viewer_count(self, slug: str) -> int | None:
        ls = self.api.livestream(slug)
        n = pick(ls or {}, "viewer_count", "viewers")
        return int(n) if n is not None else None

    @staticmethod
    def live_url(slug: str) -> str:
        return f"https://kick.com/{slug}"

    @staticmethod
    def vod_url(uuid: str, slug: str = "video") -> str:
        return f"https://kick.com/{slug}/videos/{uuid}" if slug != "video" else f"https://kick.com/video/{uuid}"


def parse_kick_event(msg: dict) -> dict | None:
    """One Pusher frame -> {'kind': 'msg', 'text', 'author'} (emote codes become names) or None."""
    if not str(msg.get("event", "")).endswith("ChatMessageEvent"):
        return None
    data = msg.get("data")
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError:
            return None
    data = data or {}
    text = re.sub(r"\[emote:\d+:([^\]]+)\]", r"\1", str(data.get("content") or ""))
    return {"kind": "msg", "text": text, "author": str((data.get("sender") or {}).get("username") or "").lower()}


def kick_chat(slug: str, on_message, stop) -> None:
    """Read live chat from Kick's public Pusher socket. Needs `pip install websocket-client`.
    Calls on_message({'t': wall-clock seconds, 'kind', 'text', 'author'})."""
    try:
        import websocket
    except ImportError:
        print("  ! kick chat: pip install websocket-client to use chat velocity (continuing without it)")
        return
    try:
        room = KickAPI().channel(slug)["chatroom"]["id"]
    except (ClipperError, KeyError, TypeError) as e:
        print(f"  ! kick chat: couldn't get chatroom id for {slug}: {e}")
        return
    while not stop.is_set():
        try:
            ws = websocket.create_connection(env("KICK_PUSHER_URL", PUSHER_URL), timeout=30)
            ws.send(json.dumps({"event": "pusher:subscribe", "data": {"auth": "", "channel": f"chatrooms.{room}.v2"}}))
            while not stop.is_set():
                msg = json.loads(ws.recv())
                ev = msg.get("event", "")
                if ev == "pusher:ping":
                    ws.send(json.dumps({"event": "pusher:pong", "data": {}}))
                else:
                    parsed = parse_kick_event(msg)
                    if parsed:
                        on_message({"t": time.time(), **parsed})
        except Exception:  # noqa: BLE001 - reconnect on any socket/protocol error
            time.sleep(5)
