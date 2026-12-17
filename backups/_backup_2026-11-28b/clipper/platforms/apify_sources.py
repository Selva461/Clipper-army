"""TikTok + Instagram Reels via Apify (stats for URLs, hashtag discovery, creator baselines)."""
from __future__ import annotations

from collections import defaultdict

from ..apify import Apify
from ..common import parse_dt
from .base import Post, pick, to_float, to_int


def _first_field(item: dict, fields: tuple[str, ...]) -> str:
    return next((f for f in fields if pick(item, f) is not None), "")


def detect_apify_platform(item: dict) -> str | None:
    url = str(pick(item, "webVideoUrl", "url", "inputUrl", "reelURL") or "")
    if "tiktok.com" in url or pick(item, "authorMeta.name", "webVideoUrl") is not None:
        return "tiktok"
    if "instagram.com" in url or pick(item, "ownerUsername", "shortCode") is not None:
        return "instagram"
    return None


def normalize(item: dict) -> Post | None:
    """One Apify dataset row (TikTok: clockworks format; Instagram: apify/instagram-* format) -> Post."""
    if not isinstance(item, dict) or item.get("error") or item.get("errorDescription"):
        return None
    platform = detect_apify_platform(item)
    if platform == "tiktok":
        vf = _first_field(item, ("playCount", "stats.playCount"))
        return Post(
            platform="tiktok",
            url=str(pick(item, "webVideoUrl", "url", "submittedVideoUrl") or ""),
            post_id=str(pick(item, "id") or ""),
            creator=str(pick(item, "authorMeta.name", "authorMeta.uniqueId", "author.uniqueId") or "").lower().lstrip("@"),
            views=to_int(pick(item, vf)) if vf else None,
            likes=to_int(pick(item, "diggCount", "stats.diggCount")),
            comments=to_int(pick(item, "commentCount", "stats.commentCount")),
            shares=to_int(pick(item, "shareCount", "stats.shareCount")),
            posted_at=parse_dt(pick(item, "createTimeISO", "createTime")),
            caption=str(pick(item, "text", "desc") or ""),
            duration_s=to_float(pick(item, "videoMeta.duration")),
            views_field=vf,
        )
    if platform == "instagram":
        # videoPlayCount = plays shown on the reel; videoViewCount = older 'views' metric.
        vf = _first_field(item, ("videoPlayCount", "videoViewCount", "playCount", "viewCount"))
        short = pick(item, "shortCode")
        url = pick(item, "url", "reelURL", "inputUrl") or (f"https://www.instagram.com/reel/{short}/" if short else "")
        return Post(
            platform="instagram",
            url=str(url),
            post_id=str(short or pick(item, "id") or ""),
            creator=str(pick(item, "ownerUsername") or "").lower().lstrip("@"),
            views=to_int(pick(item, vf)) if vf else None,
            likes=to_int(pick(item, "likesCount")),
            comments=to_int(pick(item, "commentsCount")),
            shares=to_int(pick(item, "sharesCount", "reshareCount")),
            posted_at=parse_dt(pick(item, "timestamp", "takenAt")),
            caption=str(pick(item, "caption") or ""),
            duration_s=to_float(pick(item, "videoDuration")),
            views_field=vf,
        )
    return None


def _posts(rows: list[dict]) -> list[Post]:
    return [p for p in map(normalize, rows) if p]


class ApifyClipSource:
    """TikTok or Instagram through Apify actors (config/apify_actors.json)."""

    def __init__(self, platform: str, apify: Apify | None = None):
        self.name = platform
        self.apify = apify or Apify()

    def by_urls(self, urls: list[str]) -> list[Post]:
        return _posts(self.apify.run_template(f"{self.name}_urls", urls=urls)) if urls else []

    def search(self, terms: list[str], limit: int) -> list[Post]:
        tags = [t.replace(" ", "").lstrip("#") for t in terms]
        return _posts(self.apify.run_template(f"{self.name}_hashtags", hashtags=tags, limit=limit)) if tags else []

    def creator_recent(self, creators: list[str], limit: int) -> dict[str, list[Post]]:
        out: dict[str, list[Post]] = defaultdict(list)
        for p in _posts(self.apify.run_template(f"{self.name}_profiles", usernames=creators, limit=limit)):
            out[p.creator].append(p)
        return out
