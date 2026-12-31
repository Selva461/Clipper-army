"""When to post: pure functions, no I/O, so the rules can be tested exactly."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone


def youtube_slots(now: datetime, taken: list[datetime], *, slots_utc: list[str], buffer_days: int,
                  lead_min: int = 30) -> list[datetime]:
    """Free publish times from now+lead to now+buffer_days, at the channel's fixed daily times (UTC), skipping
    times already used. Filling these keeps YouTube posting while the laptop is off."""
    start, end = now + timedelta(minutes=lead_min), now + timedelta(days=buffer_days)
    used = {t.replace(second=0, microsecond=0) for t in taken}
    out, day = [], start.date()
    while day <= end.date():
        for s in slots_utc:
            hh, mm = (int(x) for x in s.split(":"))
            t = datetime(day.year, day.month, day.day, hh, mm, tzinfo=timezone.utc)
            if start <= t <= end and t not in used:
                out.append(t)
        day += timedelta(days=1)
    return sorted(out)


def instagram_due(now: datetime, posted: list[datetime], *, per_day: int, min_gap_h: float,
                  meta_used: int, meta_limit: int | None) -> bool:
    """One Reel now? Only if our own pace allows it (per day, gap) and Meta's live 24 h limit has room."""
    recent = [t for t in posted if t > now - timedelta(hours=24)]
    if len(recent) >= per_day:
        return False
    if recent and now - max(recent) < timedelta(hours=min_gap_h):
        return False
    return meta_limit is None or meta_used < meta_limit


AGES = [("24h", timedelta(hours=24)), ("72h", timedelta(hours=72)), ("7d", timedelta(days=7))]


def metric_ages(published: datetime, now: datetime, have: set[str]) -> list[str]:
    """The snapshot due now, if not yet taken: only the window the video is in (24h until 72h, 72h until 7 days,
    then 7d). A window missed while the laptop was off stays empty: filling it with later numbers taught the learner
    that a video's 7-day views were its first-day views."""
    age = next((a for a, d in reversed(AGES) if now - published >= d), None)
    return [age] if age and age not in have else []
