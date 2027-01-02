"""Posted by me: a clip you uploaded yourself is marked published, so the app never posts it again."""
import csv

from clipper import app, autopost


def _q(tmp_path, status):
    d = tmp_path / "2026-11-30"
    (d / "01_kai").mkdir(parents=True)
    with open(d / "queue.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["folder", "platform", "status", "qa_passed", "video"])
        w.writeheader()
        w.writerows([{"folder": str(d / "01_kai"), "platform": p, "status": status, "qa_passed": "True",
                      "video": f"{p}.mp4"} for p in ("youtube", "instagram")])
    return d / "queue.csv"


def test_mark_posted_youtube_keeps_the_video_id(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "POSTS", tmp_path)
    qf = _q(tmp_path, "approved")
    msg = app.mark_posted("2026-11-30", "01_kai", "youtube", "https://youtube.com/shorts/AbCdEfGhIjK?feature=share")
    rows = {r["platform"]: r for r in csv.DictReader(qf.open(encoding="utf-8"))}
    assert "won't post" in msg
    assert rows["youtube"]["status"] == "published" and rows["youtube"]["post_id"] == "AbCdEfGhIjK"
    assert rows["youtube"]["posted_by"] == "me" and rows["youtube"]["posted_at"]
    assert rows["instagram"]["status"] == "approved"  # the other platform is untouched
    monkeypatch.setattr(autopost, "_queues", lambda days=7: [qf])
    monkeypatch.setattr(autopost, "needs_approval", lambda: True)
    assert [r["platform"] for _q2, _r, r in autopost.ready("youtube")] == []


def test_a_clip_the_app_already_scheduled_is_not_touched(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "POSTS", tmp_path)
    qf = _q(tmp_path, "scheduled")
    assert "Not changed" in app.mark_posted("2026-11-30", "01_kai", "youtube", "")
    assert {r["status"] for r in csv.DictReader(qf.open(encoding="utf-8"))} == {"scheduled"}
