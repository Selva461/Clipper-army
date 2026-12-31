"""Audit 29 Nov, section A: queue window, no double Instagram posts, safe writes, one run at a time,
Kick VOD links, nudity check that can't run fails, posting order."""
import csv
import json
from unittest import mock

import pytest

from clipper import autopost, common, daily, nsfw, publish_instagram as ig
from clipper.common import ClipperError


def _queue(root, day, rows):
    d = root / "posts" / day
    d.mkdir(parents=True)
    with open(d / "queue.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["folder", "platform", "status", "qa_passed"])
        w.writeheader()
        w.writerows({"platform": "instagram", "status": "ready", "qa_passed": "True", **r} for r in rows)
    return d / "queue.csv"


def test_queues_cover_7_dates_not_7_folders(tmp_path, monkeypatch):  # A1
    monkeypatch.setattr(autopost, "ROOT", tmp_path)
    for day in ["2026-11-20", "2026-11-23"] + [f"2026-11-23-more{i}" for i in range(1, 5)] + \
               ["2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29"]:
        _queue(tmp_path, day, [])
    names = [q.parent.name for q in autopost._queues()]
    assert len(names) == 11 and "2026-11-23-more4" in names and "2026-11-20" not in names


def test_posting_order_oldest_day_first_row_first(tmp_path, monkeypatch):  # A6
    monkeypatch.setattr(autopost, "ROOT", tmp_path)
    monkeypatch.setattr(autopost, "needs_approval", lambda: False)
    _queue(tmp_path, "2026-11-28", [{"folder": "a"}, {"folder": "b"}])
    _queue(tmp_path, "2026-11-28-more1", [{"folder": "c"}])
    _queue(tmp_path, "2026-11-29", [{"folder": "d"}])
    assert [r["folder"] for _q, _r, r in autopost.ready("instagram")] == ["a", "b", "c", "d"]


def test_writes_are_atomic_and_leave_no_temp_files(tmp_path):  # A5
    p = common.write_json(tmp_path / "s.json", {"a": 1})
    autopost._save(tmp_path / "q.csv", [{"folder": "x", "status": "ready"}])
    assert json.loads(p.read_text()) == {"a": 1}
    assert (tmp_path / "q.csv").read_text().splitlines() == ["folder,status", "x,ready"]
    assert sorted(f.name for f in tmp_path.iterdir()) == ["q.csv", "s.json"]


def _fake_ig(monkeypatch, fail_at):
    calls = []

    def call(method, url, **kw):
        calls.append((url.rsplit("/", 1)[-1], kw.get("retries", 4)))
        if fail_at in url:
            raise ClipperError("HTTP 500 boom")
        if url.endswith("/media"):
            return {"id": "C1", "uri": "https://up"}
        if url.endswith("/media_publish"):
            return {"id": "M1"}
        if "C1" in url:
            return {"status_code": "FINISHED"}
        return {"permalink": "https://ig/p/1"}
    monkeypatch.setattr(ig, "_call", call)
    monkeypatch.setattr(ig, "quota", lambda *a: {})
    monkeypatch.setattr(ig, "token", lambda: "t")
    monkeypatch.setattr(ig, "_cache", lambda: {})
    monkeypatch.setenv("IG_USER_ID", "1")
    return calls


def test_instagram_link_failure_after_publish_does_not_repost(tmp_path, monkeypatch):  # A2 + A3
    calls = _fake_ig(monkeypatch, fail_at="M1")
    (tmp_path / "v.mp4").write_bytes(b"x")
    with mock.patch("requests.post", return_value=mock.Mock(status_code=200)):
        res = ig.publish_reel(tmp_path / "v.mp4", "cap", trial=True)
    assert res["media_id"] == "M1" and res["permalink"] is None
    assert [c for c in calls if c[0] == "media_publish"] == [("media_publish", 0)]  # once, no retries


def test_trial_falls_back_only_when_the_trial_was_refused(tmp_path, monkeypatch):  # A2
    (tmp_path / "v.mp4").write_bytes(b"x")
    calls = _fake_ig(monkeypatch, fail_at="media_publish")
    with mock.patch("requests.post", return_value=mock.Mock(status_code=200)), pytest.raises(ClipperError):
        ig.publish_reel(tmp_path / "v.mp4", "cap", trial=True)
    assert sum(c[0] == "media_publish" for c in calls) == 1  # no second (normal-reel) publish


def test_publish_instagram_next_goes_through_autopost(monkeypatch):  # approval + lock + retries
    with mock.patch("clipper.autopost.run_once") as ro:
        ig.run(mock.Mock(refresh_token=False, yes=True, video=None, next=True))
    ro.assert_called_once_with(True, "public", ("instagram",))


def test_second_daily_run_is_refused(tmp_path, monkeypatch):  # A8
    monkeypatch.setattr(daily, "DATA_DIR", tmp_path)
    with daily._RunLock():
        with pytest.raises(ClipperError, match="still going"):
            daily.run_daily(dry_run=True)
    with daily._RunLock():  # freed again
        pass


def test_kick_vods_use_the_m3u8_source(monkeypatch):  # A7
    from clipper.platforms import kick
    ks = kick.KickStreams.__new__(kick.KickStreams)
    ks._live_id = {}
    ks.api = mock.Mock(videos=lambda slug: [
        {"id": 7, "source": "https://stream.kick.com/x/master.m3u8", "start_time": "2026-11-29T10:00:00Z",
         "duration": 3_600_000, "video": {"uuid": "u1"}},
        {"id": 8, "start_time": "2026-11-29T12:00:00Z", "duration": 60_000, "video": {"uuid": "u2"}}])
    urls = [v.url for v in ks.vods("adinross", None)]
    assert urls == ["https://stream.kick.com/x/master.m3u8", "https://kick.com/adinross/videos/u2"]


def test_nudity_check_that_cannot_run_fails_the_clip(monkeypatch):  # A9
    import numpy as np
    monkeypatch.setattr(nsfw, "read_frames", lambda *a, **k: (None, np.zeros((3, 8, 8, 3), np.uint8)))
    monkeypatch.setattr(nsfw, "_load", lambda: object())
    monkeypatch.setattr(nsfw, "_scores", mock.Mock(side_effect=RuntimeError("bad model")))
    assert "nudity model failed" in nsfw.scan("x.mp4")["fail"]
    monkeypatch.setattr(nsfw, "read_frames", mock.Mock(side_effect=OSError("no file")))
    assert "could not read frames" in nsfw.scan("x.mp4")["fail"]


def test_panel_log_lines_have_date_and_time():
    import re
    from clipper import app
    log = app._Log(maxlen=3)
    log.append("[make] downloading x")
    assert re.fullmatch(r"\d\d \w{3} \d\d:\d\d:\d\d \[make\] downloading x", log[0])


def test_processing_failed_upload_still_publishes_when_finished(tmp_path, monkeypatch):  # 1 Dec: Meta rupload bug
    calls = _fake_ig(monkeypatch, fail_at="none")
    (tmp_path / "v.mp4").write_bytes(b"x")
    bad = mock.Mock(status_code=400, text='{"debug_info":{"retriable":false,"type":"ProcessingFailedError"}}')
    with mock.patch("requests.post", return_value=bad) as post:
        res = ig.publish_reel(tmp_path / "v.mp4", "cap")
    assert res["media_id"] == "M1" and post.call_count == 1  # published, bytes sent once


def test_other_upload_errors_still_fail(tmp_path, monkeypatch):
    _fake_ig(monkeypatch, fail_at="none")
    (tmp_path / "v.mp4").write_bytes(b"x")
    with mock.patch("requests.post", return_value=mock.Mock(status_code=400, text="bad request")), \
            pytest.raises(ClipperError, match="upload failed"):
        ig.publish_reel(tmp_path / "v.mp4", "cap")
