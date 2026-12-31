"""Who a failed platform call is about, so the failure is held against the right thing.

Root cause of videos held or failed for good after a bad hour: every refusal counted against the video, so a YouTube
outage, a spent API quota or a dropped connection used up a video's tries and parked it forever.
"""
from __future__ import annotations

import re

_STATUS = re.compile(r"HTTP (\d{3})")


def blame(err: str) -> str:
    """'outage': network trouble, 429 or 5xx; nobody's fault, try again later.
    'account': 401/403 or a spent quota; the channel or account is blocked, not this video.
    'item': any other refusal; this video's own file, title or caption."""
    low = err.lower()
    if "quotaexceeded" in low.replace(" ", "") or "quota exceeded" in low:
        return "account"
    m = _STATUS.search(err)
    if m is None:
        return "outage" if ("network error" in low or "timed out" in low or "connection" in low) else "item"
    code = int(m.group(1))
    if code == 429 or code >= 500:
        return "outage"
    if code in (401, 403):
        return "account"
    return "item"
