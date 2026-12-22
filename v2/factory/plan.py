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


def metric_ages(published: datetime, now: datetime, have: set[str]) -> list[str]:
    """Which snapshots (24h, 72h, 7d) are due and not yet taken."""
    ages = {"24h": timedelta(hours=24), "72h": timedelta(hours=72), "7d": timedelta(days=7)}
    return [a for a, d in ages.items() if a not in have and now - published >= d]
