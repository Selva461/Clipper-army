"""29 Nov run fixes: clip count, proven VOD retries, Instagram next slot, lessons age gate."""
import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import mock

import pytest

from clipper import ahead, lessons, proven, schedule
from clipper.common import ClipperError


def test_proven_does_not_refingerprint_a_failed_vod(tmp_path, monkeypatch):
    monkeypatch.setattr(proven, "CACHE", tmp_path)
    proven._VOD_FAILED.clear()
    vod = SimpleNamespace(platform="kick", vod_id="x", url="u", title="t", duration_s=3600)
    with mock.patch("clipper.media.download", side_effect=OSError("boom")) as dl:
        for _ in range(3):
            with pytest.raises(ClipperError):
                proven.vod_bits(vod, tmp_path)
        assert dl.call_count == 1  # tried once, then skipped for the rest of the run
    proven._VOD_FAILED.clear()


def test_proven_skips_vods_over_the_hour_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(proven, "CACHE", tmp_path)
    proven._VOD_FAILED.clear()
    vod = SimpleNamespace(platform="kick", vod_id="y", url="u", title="t", duration_s=11.4 * 3600)
    with mock.patch("clipper.media.download") as dl:
        with pytest.raises(ClipperError, match="longer than"):
            proven.vod_bits(vod, tmp_path, max_h=8)
        assert not dl.called
    proven._VOD_FAILED.clear()


def test_today_without_lanes_uses_daily_clips_per_day(tmp_path, monkeypatch):
    monkeypatch.setattr(schedule, "CONFIG_DIR", tmp_path)
    (tmp_path / "daily.json").write_text(json.dumps({"clips_per_day": 10}))
    assert schedule._daily_clips() == 10


def test_instagram_next_slot_is_gap_after_last_post():
    now = datetime(2026, 11, 29, 10, 0)
    acc = {"id": "ig", "platform": "instagram"}
    with mock.patch.object(ahead, "last_post", return_value=(now - timedelta(minutes=30)).astimezone()):
        assert schedule.next_slot({"mode": "volume"}, [acc], [], now) == datetime(2026, 11, 29, 11, 30)
    with mock.patch.object(ahead, "last_post", return_value=None):
        assert schedule.next_slot({"mode": "volume"}, [acc], [], now) == now


def test_lessons_ignore_clips_under_48h():
    young = {"posted_at": datetime.now().astimezone().isoformat()}
    old = {"posted_at": (datetime.now() - timedelta(hours=60)).astimezone().isoformat()}
    assert lessons._age_h(young) < lessons.MIN_AGE_H <= lessons._age_h(old)


def test_clips_made_counts_first_run_and_topups(tmp_path, monkeypatch):
    monkeypatch.setattr(schedule, "ROOT", tmp_path)
    for d, n in (("2026-11-29", 2), ("2026-11-29-more1", 3), ("2026-11-28", 5)):
        q = tmp_path / "posts" / d
        q.mkdir(parents=True)
        rows = "".join(f"f{d}{i},{p}\n" for i in range(n) for p in ("youtube", "instagram"))
        (q / "queue.csv").write_text("folder,platform\n" + rows)
    assert schedule.clips_made("2026-11-29") == 5


def test_today_tops_up_when_already_made(tmp_path, monkeypatch):
    monkeypatch.setattr(schedule, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(schedule, "_daily_clips", lambda: 10)
    monkeypatch.setattr(schedule, "clips_made", lambda d: 2)
    monkeypatch.setattr(schedule, "_lanes_with_accounts", lambda: ([], {}))
    (tmp_path / "state.json").write_text(json.dumps({"made": {"2026-11-29": True}}))
    calls = []
    with mock.patch("clipper.daily.run_daily", side_effect=lambda **k: calls.append(k)), \
         mock.patch("clipper.ahead.promote"), mock.patch("clipper.ahead.youtube", return_value=[]):
        try:
            schedule.today(now=datetime(2026, 11, 29, 10, 30))
        except Exception:
            pass  # later steps (posting, reports) are not what this test checks
    assert calls and calls[0]["clips"] == 8 and calls[0]["day"] == "2026-11-29-more1"
