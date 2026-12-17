"""Twitch via the official Helix API (free app: https://dev.twitch.tv/console/apps).

Stream source: archived VODs + clips (clips carry an exact `vod_offset`; Helix returns a
broadcaster's clips sorted by view count, so "top clips of the last day" = what the crowd voted for).
Live: anonymous read-only IRC chat (no account needed; tags give the author and raids) and the
concurrent viewer count from /streams.
"""
from __future__ import annotations

import socket
import time
from datetime import datetime, timedelta

from ..common import ClipperError, http_json, iso, parse_dt, parse_tc, require_env, utcnow
from .base import GAMBLING, Vod

HELIX = "https://api.twitch.tv/helix"


class TwitchAPI:
    def __init__(self):
        cid = require_env("TWITCH_CLIENT_ID", "Register a free app at https://dev.twitch.tv/console/apps.")
        sec = require_env("TWITCH_CLIENT_SECRET", "Same app page -> 'New Secret'.")
        tok = http_json("POST", "https://id.twitch.tv/oauth2/token",
                        params={"client_id": cid, "client_secret": sec, "grant_type": "client_credentials"})
        self.h = {"Client-Id": cid, "Authorization": f"Bearer {tok['access_token']}"}
        self._ids: dict[str, str] = {}
        self._gambling: set[str] | None = None

    def gambling_ids(self) -> set[str]:
        """Twitch game ids of the gambling categories, looked up by name once per run."""
        if self._gambling is None:
            try:
                rows = http_json("GET", HELIX + "/search/categories", headers=self.h,
                                 params={"query": "casino", "first": 100}).get("data", []) + \
                    http_json("GET", HELIX + "/search/categories", headers=self.h,
                              params={"query": "slots", "first": 100}).get("data", [])
            except ClipperError as e:  # lookup failed: keep the clips rather than lose the day
                print(f"  (Twitch gambling categories not checked: {e})")
                rows = []
            self._gambling = {str(r["id"]) for r in rows if any(w in r.get("name", "").lower() for w in GAMBLING)}
        return self._gambling

    def _pages(self, path: str, params: dict, max_pages: int) -> list[dict]:
        out, cursor = [], None
        for _ in range(max_pages):
            data = http_json("GET", HELIX + path, headers=self.h, params=dict(params, **({"after": cursor} if cursor else {})))
            out += data.get("data", [])
            cursor = (data.get("pagination") or {}).get("cursor")
            if not cursor:
                break
        return out

    def user_id(self, login: str) -> str:
        if login not in self._ids:
            data = http_json("GET", HELIX + "/users", headers=self.h, params={"login": login}).get("data", [])
            if not data:
                raise ClipperError(f"Twitch user '{login}' not found")
            self._ids[login] = data[0]["id"]
        return self._ids[login]

    def vods(self, login: str, max_pages: int = 2) -> list[Vod]:
        rows = self._pages("/videos", {"user_id": self.user_id(login), "type": "archive", "first": 100}, max_pages)
        return [Vod("twitch", v["id"], v["title"], v["url"], parse_dt(v["created_at"]), parse_tc(v["duration"]))
                for v in rows]

    def clips(self, login: str, start: datetime, end: datetime, max_pages: int = 5) -> list[dict]:
        return self._pages("/clips", {"broadcaster_id": self.user_id(login), "started_at": iso(start),
                                      "ended_at": iso(end), "first": 100}, max_pages)

    def top_clips_all(self, login: str, max_pages: int = 3) -> list[dict]:
        """No date window = the channel's most-viewed clips of all time (Helix limits how deep this
        list goes; Twitch's developer forum reports about 1,100 clips)."""
        return self._pages("/clips", {"broadcaster_id": self.user_id(login), "first": 100}, max_pages)

    def video(self, vod_id: str) -> dict | None:
        data = http_json("GET", HELIX + "/videos", headers=self.h, params={"id": vod_id}).get("data", [])
        return data[0] if data else None

    def stream(self, login: str) -> dict | None:
        data = http_json("GET", HELIX + "/streams", headers=self.h, params={"user_login": login}).get("data", [])
        return data[0] if data else None


def clip_row(c: dict) -> dict:
    """Helix clip -> the shape the radar and daily use. offset is None when the VOD is gone or the
    clip was made during a broadcast that hasn't been archived yet."""
    off = c.get("vod_offset")
    return {"title": c.get("title", ""), "url": c.get("url"), "views": int(c.get("view_count") or 0),
            "offset": float(off) if off is not None and c.get("video_id") else None,
            "duration": float(c.get("duration") or 30.0), "video_id": c.get("video_id") or None,
            "created_at": c.get("created_at"), "clipper": c.get("creator_name"), "exact": True,
            "game_id": str(c.get("game_id") or "")}


class TwitchStreams:
    name = "twitch"

    def __init__(self):
        self.api = TwitchAPI()

    def _no_gambling(self, rows: list[dict]) -> list[dict]:
        bad = self.api.gambling_ids()
        return [r for r in rows if r.get("game_id") not in bad]

    def vods(self, login: str, since: datetime) -> list[Vod]:
        return self.api.vods(login)

    def clips_for(self, vod: Vod, login: str) -> list[dict]:
        """Clips with an exact offset into this VOD: {'title','url','views','offset','duration',...}."""
        return self._no_gambling([clip_row(c) for c in self.api.clips(login, vod.started_at, vod.ended_at)
                                  if c.get("video_id") == vod.vod_id and c.get("vod_offset") is not None])

    def top_clips(self, login: str, hours: float = 30.0) -> list[dict]:
        """The crowd's vote: this channel's most-viewed clips made in the last `hours`."""
        end = utcnow()
        rows = self.api.clips(login, end - timedelta(hours=hours), end, max_pages=2)
        return sorted(self._no_gambling([clip_row(c) for c in rows]), key=lambda c: -c["views"])

    def archive_clips(self, login: str, max_pages: int = 3) -> list[dict]:
        """All-time favourites: most-viewed clips ever made of this channel (old VODs are usually
        deleted, so most of these come back with offset None and the clip itself is the source)."""
        return sorted(self._no_gambling([clip_row(c) for c in self.api.top_clips_all(login, max_pages)]),
                      key=lambda c: -c["views"])

    def vod_by_id(self, vod_id: str) -> tuple[Vod, str] | None:
        v = self.api.video(vod_id)
        if not v:
            return None
        return (Vod("twitch", v["id"], v["title"], v["url"], parse_dt(v["created_at"]), parse_tc(v["duration"])),
                v.get("user_login", ""))

    def viewer_count(self, login: str) -> int | None:
        s = self.api.stream(login)
        return int(s["viewer_count"]) if s and s.get("viewer_count") is not None else None

    @staticmethod
    def live_url(login: str) -> str:
        return f"https://www.twitch.tv/{login}"

    @staticmethod
    def vod_url(vod_id: str) -> str:
        return f"https://www.twitch.tv/videos/{vod_id}"


def parse_irc_line(line: str) -> dict | None:
    """One Twitch IRC line (with the tags capability) -> {'kind': 'msg'|'raid', 'text', 'author'} or None."""
    tags: dict[str, str] = {}
    if line.startswith("@"):
        raw, _, line = line[1:].partition(" ")
        for kv in raw.split(";"):
            k, _, v = kv.partition("=")
            tags[k] = v
    if " PRIVMSG " in line:
        prefix, _, rest = line.partition(" PRIVMSG ")
        nick = prefix.lstrip(":").split("!")[0]
        return {"kind": "msg", "text": rest.partition(" :")[2], "author": (tags.get("display-name") or nick).lower()}
    if " USERNOTICE " in line and tags.get("msg-id") == "raid":
        return {"kind": "raid", "text": "", "author": tags.get("msg-param-login", ""),
                "viewers": int(tags.get("msg-param-viewerCount") or 0)}
    return None


def twitch_chat(login: str, on_message, stop) -> None:
    """Read a channel's chat anonymously (IRC 'justinfan' login, tags + commands capabilities).
    Calls on_message({'t': wall-clock seconds, 'kind', 'text', 'author'})."""
    while not stop.is_set():
        try:
            s = socket.create_connection(("irc.chat.twitch.tv", 6667), timeout=30)
            s.sendall(f"CAP REQ :twitch.tv/tags twitch.tv/commands\r\nPASS SCHMOOPIIE\r\n"
                      f"NICK justinfan{int(time.time()) % 100000}\r\nJOIN #{login.lower()}\r\n".encode())
            buf = ""
            while not stop.is_set():
                data = s.recv(4096).decode(errors="ignore")
                if not data:
                    break
                buf += data
                *lines, buf = buf.split("\r\n")
                for line in lines:
                    if line.startswith("PING"):
                        s.sendall(b"PONG :tmi.twitch.tv\r\n")
                        continue
                    ev = parse_irc_line(line)
                    if ev:
                        on_message({"t": time.time(), **ev})
        except OSError:
            time.sleep(5)  # reconnect
