"""Platform registry. Adding a platform = one adapter class + one line here.

CLIP platforms   (where viral short clips are found + measured): tiktok, instagram, youtube, kick
STREAM platforms (where the original livestream lives):         twitch, youtube, kick
"""
from __future__ import annotations

from dataclasses import asdict, fields

from ..common import iso, parse_dt
from .apify_sources import ApifyClipSource, detect_apify_platform, normalize as normalize_apify
from .base import Post, Vod

CLIP_PLATFORMS = ("tiktok", "instagram", "youtube", "kick")
STREAM_PLATFORMS = ("twitch", "youtube", "kick")


def clip_platform_of(url: str) -> str | None:
    u = url.lower()
    if "tiktok.com" in u:
        return "tiktok"
    if "instagram.com" in u:
        return "instagram"
    if "youtube.com" in u or "youtu.be" in u:
        return "youtube"
    if "kick.com" in u and "clip_" in u:
        return "kick"
    return None


def stream_platform_of(url: str) -> str | None:
    u = url.lower()
    for name, marker in (("twitch", "twitch.tv"), ("youtube", "youtube.com"), ("youtube", "youtu.be"), ("kick", "kick.com")):
        if marker in u:
            return name
    return None


def clip_source(name: str, apify=None):
    if name in ("tiktok", "instagram"):
        return ApifyClipSource(name, apify)
    if name == "youtube":
        from .youtube import YouTubeClipSource
        return YouTubeClipSource()
    if name == "kick":
        from .kick import KickClipSource
        return KickClipSource()
    raise ValueError(f"unknown clip platform {name}")


_STREAMS: dict[str, object] = {}


def stream_source(name: str):
    """Cached per process (Twitch needs an OAuth token; Kick keeps a session)."""
    if name not in _STREAMS:
        if name == "twitch":
            from .twitch import TwitchStreams
            _STREAMS[name] = TwitchStreams()
        elif name == "youtube":
            from .youtube import YouTubeStreams
            _STREAMS[name] = YouTubeStreams()
        elif name == "kick":
            from .kick import KickStreams
            _STREAMS[name] = KickStreams()
        else:
            raise ValueError(f"unknown stream platform {name}")
    return _STREAMS[name]


def reset_stream_sources() -> None:
    _STREAMS.clear()


def live_url(platform: str, handle: str) -> str:
    if platform == "twitch":
        return f"https://www.twitch.tv/{handle}"
    if platform == "youtube":
        return f"https://www.youtube.com/{handle if handle.startswith('@') else '@' + handle}/live"
    if platform == "kick":
        return f"https://kick.com/{handle}"
    raise ValueError(platform)


def viewer_count(platform: str, handle: str) -> int | None:
    """Concurrent viewers right now (None if offline / unknown). Twitch: Helix; Kick: v2; YouTube: yt-dlp."""
    try:
        return stream_source(platform).viewer_count(handle)
    except Exception:  # noqa: BLE001 - a missed poll must never kill a live watcher
        return None


def chat_reader(platform: str):
    """Function(handle, on_message, stop_event) reading live chat, or None (YouTube's live chat API
    costs quota per poll, so YouTube live uses loudness + viewer jumps). on_message gets
    {'t': wall-clock s, 'kind': 'msg'|'raid', 'text', 'author'}."""
    if platform == "twitch":
        from .twitch import twitch_chat
        return twitch_chat
    if platform == "kick":
        from .kick import kick_chat
        return kick_chat
    return None


# -------------------------------------------------- row <-> Post (for caching + Apify rows)
def post_to_row(p: Post) -> dict:
    row = asdict(p)
    row["posted_at"] = iso(p.posted_at)
    row["_post"] = True
    return row


def normalize_row(row: dict) -> Post | None:
    """Any cached/exported row -> Post: our own rows, Apify TikTok/IG rows, Apify Kick-clip rows."""
    if not isinstance(row, dict):
        return None
    if row.get("_post"):
        data = {f.name: row.get(f.name) for f in fields(Post)}
        data["posted_at"] = parse_dt(row.get("posted_at"))
        return Post(**data)
    if str(row.get("id", row.get("clipId", ""))).startswith("clip_") or row.get("type") == "clip":
        from .kick import clip_to_post
        return clip_to_post(row)
    if detect_apify_platform(row):
        return normalize_apify(row)
    return None


__all__ = ["Post", "Vod", "CLIP_PLATFORMS", "STREAM_PLATFORMS", "clip_platform_of", "stream_platform_of",
           "clip_source", "stream_source", "live_url", "chat_reader", "viewer_count", "post_to_row", "normalize_row"]
