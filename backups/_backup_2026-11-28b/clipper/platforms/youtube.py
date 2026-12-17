"""YouTube via the official Data API v3 (free key, 10k quota units/day by default).

Clip source: YouTube Shorts (search = 100 units/call, everything else = 1 unit).
Stream source: past livestreams of a channel + timestamped VOD comments.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from ..common import ClipperError, http_json, iso, parse_dt, parse_iso_duration, require_env, utcnow
from .base import Post, Vod, to_int

API = "https://www.googleapis.com/youtube/v3"
SHORTS_MAX_S = 180  # Shorts can be up to 3 minutes


def video_id(url: str) -> str | None:
    m = re.search(r"(?:shorts/|watch\?v=|youtu\.be/|live/)([\w-]{11})", url)
    return m.group(1) if m else None


class YouTubeAPI:
    def __init__(self):
        self.key = require_env("YOUTUBE_API_KEY", "Google Cloud Console -> enable 'YouTube Data API v3' -> "
                                                  "Credentials -> Create API key (free daily quota).")

    def get(self, path: str, **params) -> dict:
        return http_json("GET", f"{API}/{path}", params=dict(params, key=self.key))

    # ---- channels
    def channel(self, handle_or_id: str) -> dict:
        if handle_or_id.startswith("UC") and len(handle_or_id) == 24:
            items = self.get("channels", part="contentDetails,snippet", id=handle_or_id).get("items", [])
        else:
            h = handle_or_id if handle_or_id.startswith("@") else "@" + handle_or_id
            items = self.get("channels", part="contentDetails,snippet", forHandle=h).get("items", [])
        if not items:
            raise ClipperError(f"YouTube channel {handle_or_id} not found")
        return items[0]

    def upload_ids(self, handle_or_id: str, max_pages: int = 2, stop_before: datetime | None = None) -> list[str]:
        playlist = self.channel(handle_or_id)["contentDetails"]["relatedPlaylists"]["uploads"]
        ids, token = [], None
        for _ in range(max_pages):
            d = self.get("playlistItems", part="contentDetails", playlistId=playlist, maxResults=50,
                         **({"pageToken": token} if token else {}))
            items = d.get("items", [])
            ids += [it["contentDetails"]["videoId"] for it in items]
            token = d.get("nextPageToken")
            pubs = [parse_dt(it["contentDetails"].get("videoPublishedAt")) for it in items]
            if not token or (stop_before and any(p and p < stop_before for p in pubs)):
                break
        return ids

    def videos(self, ids: list[str], parts: str = "snippet,statistics,contentDetails") -> list[dict]:
        out = []
        for i in range(0, len(ids), 50):
            out += self.get("videos", part=parts, id=",".join(ids[i:i + 50])).get("items", [])
        return out

    # ---- shorts (clip source)
    def to_post(self, v: dict) -> Post:
        sn, st = v.get("snippet", {}), v.get("statistics", {})
        desc = (sn.get("description") or "").strip()
        return Post(platform="youtube", url=f"https://www.youtube.com/shorts/{v['id']}", post_id=v["id"],
                    creator=sn.get("channelId", ""), creator_name=sn.get("channelTitle", ""),
                    views=to_int(st.get("viewCount")), likes=to_int(st.get("likeCount")),
                    comments=to_int(st.get("commentCount")), shares=None, posted_at=parse_dt(sn.get("publishedAt")),
                    caption=(sn.get("title", "") + ("\n" + desc[:400] if desc else "")),
                    duration_s=parse_iso_duration(v.get("contentDetails", {}).get("duration")), views_field="viewCount")

    def search_short_ids(self, query: str, limit: int, published_after: datetime) -> list[str]:
        ids, token = [], None
        while len(ids) < limit:
            d = self.get("search", part="id", q=query, type="video", videoDuration="short", order="viewCount",
                         publishedAfter=iso(published_after), maxResults=min(50, limit - len(ids)),
                         **({"pageToken": token} if token else {}))
            ids += [it["id"]["videoId"] for it in d.get("items", []) if it.get("id", {}).get("videoId")]
            token = d.get("nextPageToken")
            if not token:
                break
        return ids

    # ---- livestreams (stream source)
    def live_vods(self, handle: str, since: datetime) -> list[Vod]:
        vods = []
        for v in self.videos(self.upload_ids(handle, max_pages=4, stop_before=since - timedelta(days=3)),
                             parts="snippet,contentDetails,liveStreamingDetails"):
            live = v.get("liveStreamingDetails") or {}
            start, end = parse_dt(live.get("actualStartTime")), parse_dt(live.get("actualEndTime"))
            dur = parse_iso_duration(v.get("contentDetails", {}).get("duration"))
            if not start or not dur:
                continue  # not a past livestream
            # very long streams can be archived as their last N hours: anchor offset 0 to the end
            vod_start = end - timedelta(seconds=dur) if end else start
            vods.append(Vod("youtube", v["id"], v["snippet"]["title"], f"https://www.youtube.com/watch?v={v['id']}",
                            vod_start, dur))
        return vods

    def top_live_vods(self, handle_or_id: str, n: int = 10) -> list[Vod]:
        """The channel's most-viewed past livestreams, all time (search.list = 100 quota units/call)."""
        cid = self.channel(handle_or_id)["id"]
        d = self.get("search", part="id", channelId=cid, eventType="completed", type="video",
                     order="viewCount", maxResults=max(1, min(50, n)))
        ids = [it["id"]["videoId"] for it in d.get("items", []) if (it.get("id") or {}).get("videoId")]
        vods = []
        for v in self.videos(ids, parts="snippet,contentDetails,liveStreamingDetails"):
            live = v.get("liveStreamingDetails") or {}
            dur = parse_iso_duration(v.get("contentDetails", {}).get("duration"))
            start = parse_dt(live.get("actualStartTime")) or parse_dt(v["snippet"].get("publishedAt"))
            if dur and start:
                vods.append(Vod("youtube", v["id"], v["snippet"]["title"], f"https://www.youtube.com/watch?v={v['id']}",
                                start, dur))
        return vods

    def comments(self, vid: str, terms: str | None = None, max_pages: int = 2) -> list[dict]:
        out, token = [], None
        for _ in range(max_pages):
            params = dict(part="snippet", videoId=vid, maxResults=100, order="relevance", textFormat="plainText")
            if terms:
                params["searchTerms"] = terms
            if token:
                params["pageToken"] = token
            try:
                d = self.get("commentThreads", **params)
            except ClipperError as e:
                if "commentsDisabled" in str(e) or "HTTP 403" in str(e):
                    return out
                raise
            for it in d.get("items", []):
                s = it["snippet"]["topLevelComment"]["snippet"]
                out.append({"text": s.get("textDisplay") or s.get("textOriginal") or "",
                            "likes": int(s.get("likeCount", 0))})
            token = d.get("nextPageToken")
            if not token:
                break
        return out


class YouTubeClipSource:
    name = "youtube"

    def __init__(self):
        self.api = YouTubeAPI()

    @staticmethod
    def owns(url: str) -> bool:
        return bool(video_id(url)) and ("youtube.com" in url or "youtu.be" in url)

    def by_urls(self, urls: list[str]) -> list[Post]:
        return [self.api.to_post(v) for v in self.api.videos([i for i in map(video_id, urls) if i])]

    def search(self, queries: list[str], limit: int, days: int = 7) -> list[Post]:
        posts = []
        for q in queries:
            ids = self.api.search_short_ids(q, limit, utcnow() - timedelta(days=days))
            posts += [p for p in map(self.api.to_post, self.api.videos(ids)) if (p.duration_s or 0) <= SHORTS_MAX_S]
        return posts

    def creator_recent(self, channel_ids: list[str], limit: int) -> dict[str, list[Post]]:
        out = {}
        for cid in channel_ids:
            posts = [self.api.to_post(v) for v in self.api.videos(self.api.upload_ids(cid, max_pages=1)[:limit])]
            out[cid] = [p for p in posts if (p.duration_s or 0) <= SHORTS_MAX_S]  # compare Shorts with Shorts
        return out


class YouTubeStreams:
    name = "youtube"

    def __init__(self):
        self.api = YouTubeAPI()

    def vods(self, handle: str, since: datetime) -> list[Vod]:
        return self.api.live_vods(handle, since)

    def comments_for(self, vod: Vod, kws: list[str]) -> list[dict]:
        comments = self.api.comments(vod.vod_id)
        for k in kws[:3]:
            comments += self.api.comments(vod.vod_id, terms=k.rstrip("%"), max_pages=1)
        return comments

    def archive_vods(self, handle: str, n: int = 10) -> list[Vod]:
        return self.api.top_live_vods(handle, n)

    def archive_clips(self, handle: str, max_pages: int = 3) -> list[dict]:
        return []  # YouTube's crowd signals for old streams: Most Replayed + timestamp comments

    def top_clips(self, handle: str, hours: float = 30.0) -> list[dict]:
        """YouTube has no public clip ranking; its crowd signal is Most Replayed (radar.youtube_heatmap)."""
        return []

    @staticmethod
    def viewer_count(handle: str) -> int | None:
        """Concurrent viewers of the channel's live stream via yt-dlp (no API quota)."""
        from ..media import ytdlp_info
        h = handle if handle.startswith("@") else "@" + handle
        info = ytdlp_info(f"https://www.youtube.com/{h}/live", timeout=90) or {}
        n = info.get("concurrent_view_count")
        return int(n) if n is not None and info.get("live_status") == "is_live" else None

    @staticmethod
    def live_url(handle: str) -> str:
        return f"https://www.youtube.com/{handle if handle.startswith('@') else '@' + handle}/live"

    @staticmethod
    def vod_url(vod_id: str) -> str:
        return f"https://www.youtube.com/watch?v={vod_id}"
