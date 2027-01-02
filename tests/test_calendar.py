"""Panel calendar: approved queue in posting order, gap_h apart; Post now blocked < 60 min after a post."""
import csv
import json
from datetime import datetime, timedelta

from clipper import accounts, app, autopost, schedule

NOW = datetime(2026, 11, 29, 14, 0)


def setup(tmp_path, monkeypatch, rows):
    d = tmp_path / "posts" / "2026-11-29"
    d.mkdir(parents=True)
    for r in rows:
        f = d / r["folder"]
        f.mkdir()
        (f / "post.json").write_text(json.dumps({"streamer": "Kai Cenat", "hook": f"hook {r['folder']}"}))
        r["folder"] = str(f)
    with open(d / "queue.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["folder", "platform", "video", "qa_passed", "status", "posted_url", "posted_at", "account"])
        w.writeheader()
        w.writerows([{**{"video": "x.mp4", "qa_passed": "True", "posted_url": "", "posted_at": "", "account": ""}, **r}
                     for r in rows])
    monkeypatch.setattr(autopost, "ROOT", tmp_path)
    monkeypatch.setattr(autopost, "needs_approval", lambda: True)
    monkeypatch.setattr(accounts, "load", lambda: [{"id": "ig", "platform": "instagram"}, {"id": "yt", "platform": "youtube"}])
    monkeypatch.setattr(schedule, "cfg", lambda: {"volume": {"gap_h": {"instagram": 2, "youtube": 2},
                                                              "per_day": {"instagram": 6, "youtube": 6}}})


def test_calendar_order_and_post_now_shift(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, [
        {"folder": "a", "platform": "instagram", "status": "published", "posted_at": (NOW - timedelta(minutes=30)).isoformat()},
        {"folder": "b", "platform": "instagram", "status": "approved"},
        {"folder": "c", "platform": "instagram", "status": "approved"},
        {"folder": "d", "platform": "instagram", "status": "skipped"}])
    cal = schedule.calendar(NOW)
    assert [(e["folder"], e["at"]) for e in cal] == [("b", "2026-11-29T15:30"), ("c", "2026-11-29T17:30")]
    # b gets posted -> c moves into the next free slot
    qf = tmp_path / "posts" / "2026-11-29" / "queue.csv"
    rows = list(csv.DictReader(qf.open()))
    rows[1].update(status="published", posted_at=NOW.isoformat())
    with open(qf, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    assert [(e["folder"], e["at"]) for e in schedule.calendar(NOW)] == [("c", "2026-11-29T16:00")]


def test_post_now_blocked_within_an_hour(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, [
        {"folder": "a", "platform": "instagram", "status": "published",
         "posted_at": (datetime.now() - timedelta(minutes=20)).isoformat()}])
    monkeypatch.setattr(app, "settings", lambda: {})
    assert "Wait 40 min" in (app.post_gap_error("instagram") or "")
    assert app.post_gap_error("youtube") is None


def test_saving_text_of_a_scheduled_youtube_clip_updates_youtube(tmp_path, monkeypatch):
    from clipper import publish_youtube
    setup(tmp_path, monkeypatch, [{"folder": "s", "platform": "youtube", "status": "scheduled",
                                   "posted_at": "2026-11-30T15:00:00"}])
    qf = tmp_path / "posts" / "2026-11-29" / "queue.csv"
    rows = list(csv.DictReader(qf.open()))
    rows[0]["post_id"] = "VID1"
    with open(qf, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    pj = tmp_path / "posts" / "2026-11-29" / "s" / "post.json"
    pj.write_text(json.dumps({"files": {"youtube": {"title": "old"}}}))
    calls = []
    monkeypatch.setattr(publish_youtube, "_access", lambda: "tok")
    monkeypatch.setattr(publish_youtube, "http_json", lambda m, u, **k: calls.append((m, k)) or
                        {"items": [{"snippet": {"title": "old", "categoryId": "20", "description": "d"}}]})
    monkeypatch.setattr(app, "POSTS", tmp_path / "posts")
    msg = app.set_clip("2026-11-29", "s", "youtube", None, "New title")
    assert "updated" in msg and calls[1][0] == "PUT" and calls[1][1]["json_body"]["snippet"]["title"] == "New title"


def test_post_now_leaves_its_slot_at_once(tmp_path, monkeypatch):  # Avles 30 Nov: no manual refresh
    setup(tmp_path, monkeypatch, [
        {"folder": "b", "platform": "instagram", "status": "approved"},
        {"folder": "c", "platform": "instagram", "status": "approved"},
        {"folder": "e", "platform": "instagram", "status": "approved"}])
    assert [e["folder"] for e in schedule.calendar(NOW)] == ["b", "c", "e"]
    cal = schedule.calendar(NOW, skip={("c", "instagram")})
    assert [(e["folder"], e["at"]) for e in cal] == [("b", "2026-11-29T14:00"), ("e", "2026-11-29T16:00")]
    assert [e["folder"] for e in schedule.calendar(NOW, skip={("b", "")})] == ["c", "e"]
    import threading
    from types import SimpleNamespace
    lane = SimpleNamespace(lock=threading.Lock(), current=["autopost", "--yes", "--only", "b"], running=lambda: True,
                           pending=[("post c", ["autopost", "--yes", "--only", "c", "--platform", "instagram"])])
    monkeypatch.setattr(app, "JOB", SimpleNamespace(post=lane))  # a fake lane: nothing really runs
    assert app._posting_now() == {("c", "instagram"), ("b", "")}
