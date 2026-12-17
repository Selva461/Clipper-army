"""Shared data model for every platform adapter.

Post = one short-form clip with public stats (TikTok, Instagram Reel, YouTube Short, Kick clip).
Vod  = one past livestream recording (Twitch, YouTube, Kick).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from ..common import fmt_tc, fmt_twitch_t, iso


@dataclass
class Post:
    platform: str
    url: str
    post_id: str
    creator: str
    views: int | None
    likes: int | None
    comments: int | None
    shares: int | None
    posted_at: datetime | None
    caption: str
    duration_s: float | None = None
    views_field: str = ""
    creator_name: str = ""  # display name when `creator` is an ID (YouTube channel IDs)

    @property
    def key(self) -> tuple[str, str]:
        return self.platform, self.post_id or self.url


@dataclass
class Vod:
    platform: str
    vod_id: str
    title: str
    url: str
    started_at: datetime
    duration_s: float

    @property
    def ended_at(self) -> datetime:
        return self.started_at + timedelta(seconds=self.duration_s)

    def url_at(self, t: float) -> str:
        if self.platform == "youtube":
            return f"{self.url}&t={int(t)}s"
        if self.platform == "twitch":
            return f"{self.url}?t={fmt_twitch_t(t)}"
        return self.url  # Kick: no documented start-time parameter -> open the VOD and seek to the timestamp

    def brief(self) -> dict:
        return {"platform": self.platform, "vod_id": self.vod_id, "title": self.title, "url": self.url,
                "started_at": iso(self.started_at), "duration": fmt_tc(self.duration_s, 0)}


def to_int(v) -> int | None:
    if v is None or v == "":
        return None
    try:
        n = int(float(str(v).replace(",", "")))
    except ValueError:
        return None
    return n if n >= 0 else None  # Instagram reports -1 for hidden like counts


def to_float(v) -> float | None:
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


GAMBLING = ("slots", "casino")  # Twitch "Slots & Casino" / "Slots", Kick "Slots & Casino" (Avles 30 Nov: skip)


def is_gambling(category) -> bool:
    """A category name/slug (or a list/dict of them) that is gambling."""
    if isinstance(category, dict):
        category = " ".join(str(v) for k, v in category.items() if k in ("name", "slug"))
    elif isinstance(category, list):
        return any(is_gambling(c) for c in category)
    return any(w in str(category or "").lower() for w in GAMBLING)


def pick(d: dict, *paths: str):
    """First non-empty value among dotted paths; also matches flattened CSV keys like 'authorMeta.name'."""
    for p in paths:
        if p in d and d[p] not in (None, ""):
            return d[p]
        cur = d
        for part in p.split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
            if cur is None:
                break
        if cur not in (None, ""):
            return cur
    return None
