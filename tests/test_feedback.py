"""Approve / skip reasons are logged and teach the style rotation."""
import json

from clipper import feedback


def test_log_and_dislike(tmp_path, monkeypatch):
    monkeypatch.setattr(feedback, "LOG", tmp_path / "log.jsonl")
    for i in range(6):
        d = tmp_path / "2026-11-29" / f"c{i}"
        d.mkdir(parents=True)
        (d / "post.json").write_text(json.dumps({"style": "pink_pop", "streamer": "Kai Cenat"}))
        feedback.log(d, "youtube", "skipped" if i < 4 else "approved", "too short" if i < 4 else None)
    assert feedback.disliked_styles() == {"pink_pop"}
    md = "\n".join(feedback.markdown())
    assert "too short | 4" in md and "4 skipped of 6" in md
