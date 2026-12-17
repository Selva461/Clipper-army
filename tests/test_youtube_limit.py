"""YouTube 'uploadLimitExceeded': pause uploads 24 h, put the clip back, don't retry every slot."""
from datetime import datetime
from unittest import mock

from clipper import ahead, publish_youtube
from clipper.publish_youtube import UploadLimit
from tests.test_ahead import _rows, _setup

LIMIT = '{"error": {"code": 400, "message": "The user has exceeded the number of videos they may upload.", ' \
        '"errors": [{"reason": "uploadLimitExceeded"}]}}'


def test_upload_limit_pauses_and_keeps_clip(tmp_path, monkeypatch):
    day = _setup(tmp_path, monkeypatch)
    resp = mock.Mock(status_code=400, text=LIMIT)
    with mock.patch("clipper.publish_youtube._access", return_value="tok"), \
         mock.patch("requests.post", return_value=resp):
        v = tmp_path / "v.mp4"
        v.write_bytes(b"x")
        try:
            publish_youtube.upload_short(v, "t", "d")
            raise AssertionError("should raise")
        except UploadLimit as e:
            assert "paused until" in str(e)
    assert publish_youtube.paused()
    # while paused: the scheduler uploads nothing and leaves the clips alone
    with mock.patch("clipper.autopost.post_one") as po:
        assert ahead.youtube(True, days=1, now=datetime(2026, 11, 28, 22, 30)) == [] and not po.called
    assert all(r["status"] != "failed" for r in _rows(day))


def test_upload_limit_during_run_puts_row_back(tmp_path, monkeypatch):
    day = _setup(tmp_path, monkeypatch)
    with mock.patch("clipper.autopost.configured", return_value=True), \
         mock.patch("clipper.accounts._quota", return_value={"posts": {}, "units": {}}), \
         mock.patch("clipper.autopost.post_one", side_effect=UploadLimit("limit")) as po:
        assert ahead.youtube(True, days=1, now=datetime(2026, 11, 28, 22, 30)) == []
        assert po.call_count == 1  # stops at the first refusal
    yt = [r for r in _rows(day) if r["platform"] == "youtube"]
    assert sorted(r["status"] for r in yt) == ["approved", "approved", "approved", "ready", "skipped"]


def test_pause_expires(tmp_path):
    publish_youtube.PAUSE.write_text('{"until": "2020-01-01T00:00:00+00:00"}')
    assert publish_youtube.paused() is None


def test_nudity_override_lets_approved_clip_post(tmp_path, monkeypatch):
    import json
    from clipper import autopost
    day = _setup(tmp_path, monkeypatch)
    f = day / "00_clip"
    rows = _rows(day)
    for r in rows:
        if r["folder"] == str(f):
            r["qa_passed"] = "False"
    import csv
    with (day / "queue.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    nud = {"checks": [{"check": "no nudity / sexual frames", "ok": False, "level": "error", "detail": "x"}]}
    (f / "youtube.qa.json").write_text(json.dumps(nud))
    names = lambda: [p.name for _, _, r in autopost.ready("youtube") for p in [__import__("pathlib").Path(r["folder"])]]
    assert "00_clip" not in names()  # failed QA, no override -> won't post
    (f / "nudity_override.json").write_text("{}")
    assert "00_clip" in names()  # your override + Approve -> posts
    nud["checks"].append({"check": "loudness", "ok": False, "level": "error", "detail": "y"})
    (f / "youtube.qa.json").write_text(json.dumps(nud))
    assert "00_clip" not in names()  # override only covers nudity
