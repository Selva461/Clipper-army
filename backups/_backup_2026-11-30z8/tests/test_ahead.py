"""Laptop-off posting: YouTube uploads scheduled with publishAt; Instagram schedule pack."""
import csv
import json
from datetime import datetime, timezone
from unittest import mock

from clipper import accounts, ahead, autopost, schedule

HDR = ["folder", "platform", "video", "qa_passed", "status", "posted_url", "posted_at", "error", "tries", "post_id", "account"]


def _setup(tmp_path, monkeypatch, mode="slots"):
    monkeypatch.setattr(accounts, "CONFIG_DIR", tmp_path)
    (tmp_path / "schedule.json").write_text(json.dumps({"mode": mode}))
    monkeypatch.setattr(schedule, "CONFIG_DIR", tmp_path)
    (tmp_path / "accounts.json").write_text(json.dumps({"accounts": [
        {"id": "yt", "platform": "youtube"}, {"id": "ig", "platform": "instagram"}]}))
    day = tmp_path / "posts" / "2026-11-28"
    rows = []
    for i, st in enumerate(["approved", "approved", "approved", "skipped", "ready"]):
        f = day / f"0{i}_clip"
        f.mkdir(parents=True)
        (f / "post.json").write_text(json.dumps({"files": {"youtube": {"title": f"t{i}"}, "instagram": {"caption": f"cap {i} #a"}}}))
        for p in ("youtube", "instagram"):
            rows.append({"folder": str(f), "platform": p, "video": f"{p}.mp4", "qa_passed": "True", "status": st,
                         "posted_url": "", "posted_at": "", "error": "", "tries": "", "post_id": "", "account": ""})
    with (day / "queue.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=HDR)
        w.writeheader()
        w.writerows(rows)
    monkeypatch.setattr(autopost, "_queues", lambda: [day / "queue.csv"])
    monkeypatch.setattr(autopost, "needs_approval", lambda: True)
    return day


def _rows(day):
    return list(csv.DictReader((day / "queue.csv").open(encoding="utf-8")))


def test_youtube_fills_future_slots_with_publish_at(tmp_path, monkeypatch):
    day = _setup(tmp_path, monkeypatch)
    now = datetime(2026, 11, 28, 22, 30)  # laptop on at night: slots 06:00 and 08:30 tomorrow are free
    got = []
    with mock.patch("clipper.autopost.configured", return_value=True), \
         mock.patch("clipper.accounts._quota", return_value={"posts": {}, "units": {}}), \
         mock.patch("clipper.accounts.record_post"), \
         mock.patch("clipper.autopost.post_one", side_effect=lambda r, **k: got.append((r["folder"], k)) or ("u", "id")):
        done = ahead.youtube(True, days=1, now=now)
    assert [d["slot"][11:16] for d in done] == ["06:00", "08:30"]
    assert all(k["privacy"] == "private" and k["publish_at"].tzinfo is not None for _, k in got)
    assert got[0][0].endswith("00_clip")  # same order as autopost: oldest day, first row first
    yt = {r["folder"][-7:]: r for r in _rows(day) if r["platform"] == "youtube"}
    assert yt["00_clip"]["status"] == yt["01_clip"]["status"] == "scheduled"
    assert yt["02_clip"]["status"] == "approved"  # no free slot left in range
    # second run: both slots are taken, nothing uploaded twice
    with mock.patch("clipper.autopost.post_one") as po:
        assert ahead.youtube(True, days=1, now=now) == [] and not po.called
    # after the slot: scheduled -> published
    assert ahead.promote(datetime(2026, 11, 29, 7, 0)) == 1
    yt = {r["folder"][-7:]: r for r in _rows(day) if r["platform"] == "youtube"}
    assert yt["00_clip"]["status"] == "published" and yt["01_clip"]["status"] == "scheduled"


def test_youtube_sets_publish_at_field():
    from clipper import publish_youtube as py
    sent = {}

    class R:
        status_code = 200
        headers = {"Location": "x"}

        def json(self):
            return {"id": "v1", "status": {"privacyStatus": "private", "publishAt": "2026-11-29T00:30:00Z"}}
    with mock.patch.object(py, "_access", return_value="t"), mock.patch("requests.post", side_effect=lambda *a, **k: sent.update(k) or R()), \
         mock.patch("requests.put", return_value=R()), mock.patch("pathlib.Path.read_bytes", return_value=b"x"):
        out = py.upload_short("v.mp4", "Title", "", privacy="public",
                              publish_at=datetime(2026, 11, 29, 0, 30, tzinfo=timezone.utc))
    assert sent["json"]["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                                      "publishAt": "2026-11-29T00:30:00Z"}
    assert out["publish_at"] and "note" not in out


def test_volume_mode_spaces_uploads_any_time(tmp_path, monkeypatch):
    day = _setup(tmp_path, monkeypatch, mode="volume")
    now = datetime(2026, 11, 28, 22, 30)
    with mock.patch("clipper.autopost.configured", return_value=True), \
         mock.patch("clipper.accounts._quota", return_value={"posts": {}, "units": {}}), \
         mock.patch("clipper.accounts.record_post"), mock.patch("clipper.autopost.post_one", return_value=("u", "id")):
        done = ahead.youtube(True, days=1, now=now)
    assert [d["slot"][11:16] for d in done] == ["22:50", "00:50", "02:50"]  # 3 approved clips, 2 h apart
    free = ahead.free_slots({"id": "yt", "platform": "youtube"}, 1, now)
    assert free[0].strftime("%H:%M") == "04:50"  # next one waits gap_h after the last scheduled
    per_day = [x for x in free if x.date() == free[0].date()]
    assert len(per_day) + 2 <= 6  # never more than per_day (6) on one calendar day


def test_today_volume_posts_instagram_gap_apart(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, mode="volume")
    monkeypatch.setattr(schedule, "STATE", tmp_path / "state.json")
    posted = []
    last = {"t": None}
    with mock.patch("clipper.daily.run_daily"), mock.patch("clipper.lessons.run"), mock.patch("clipper.campaigns.run_report"), \
         mock.patch.object(schedule, "pending_submits", return_value=[]), mock.patch("clipper.ahead.youtube", return_value=[]), \
         mock.patch("clipper.ahead.last_post", side_effect=lambda a: last["t"]), \
         mock.patch("clipper.autopost._run_account", side_effect=lambda a, *x: posted.append(a["id"])):
        schedule.today(now=datetime(2026, 11, 28, 23, 0))
        assert posted == ["ig"]  # nothing posted yet: goes right away, any hour
        last["t"] = datetime(2026, 11, 28, 22, 0)
        schedule.today(now=datetime(2026, 11, 28, 23, 0))
        assert posted == ["ig"]  # only 1 h since the last one: waits
        schedule.today(now=datetime(2026, 11, 29, 0, 5))
        assert posted == ["ig", "ig"]
