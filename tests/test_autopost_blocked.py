"""A clip that lint blocks must not use up the posting slot: the next good clip goes out instead."""
import contextlib
import json
from unittest import mock

from clipper import autopost


def _clip(tmp_path, name, qa):
    d = tmp_path / name
    d.mkdir()
    post = {"streamer": "Kai Cenat", "angle": "why it matters",
            "files": {"instagram": {"caption": "Kai Cenat froze", "qa_passed": qa}}}
    (d / "post.json").write_text(json.dumps(post), encoding="utf-8")
    return {"folder": str(d), "platform": "instagram", "status": "approved", "video": "instagram.mp4"}


def test_blocked_clip_is_passed_over(tmp_path, capsys):
    bad, good = _clip(tmp_path, "06_bad", False), _clip(tmp_path, "07_good", True)
    q = tmp_path / "queue.csv"
    todo = [(q, [bad, good], bad), (q, [bad, good], good)]
    posted = []
    with mock.patch.object(autopost, "ready", return_value=todo), \
         mock.patch.object(autopost, "configured", return_value=True), \
         mock.patch("clipper.accounts.can_post", return_value=(True, "")), \
         mock.patch("clipper.accounts.use", return_value=contextlib.nullcontext()), \
         mock.patch("clipper.accounts.record_post"), \
         mock.patch.object(autopost, "update_row", return_value=True), \
         mock.patch.object(autopost, "post_one", side_effect=lambda row, **k: posted.append(row["folder"]) or ("url", "id")):
        autopost._run_account({"platform": "instagram", "id": "instagram"}, True, "public", None, True)
    assert posted == [good["folder"]]
    assert "passing over 06_bad (QA failed)" in capsys.readouterr().out


def test_lint_errors_reads_the_clip(tmp_path):
    assert autopost._lint_errors(_clip(tmp_path, "a", False)) == ["QA failed"]
    assert autopost._lint_errors(_clip(tmp_path, "b", True)) == []
    assert autopost._lint_errors({"folder": str(tmp_path / "missing"), "platform": "instagram"}) == []


def test_long_instagram_reels_are_passed_over(monkeypatch):  # 1 Dec: Meta upload bug over ~30 s
    import clipper.lint, clipper.memes
    monkeypatch.setattr(clipper.lint, "check_folder", lambda *a: ([], []))
    monkeypatch.setattr(clipper.memes, "_duration", lambda f: 38.0)
    assert "too long" in autopost._lint_errors({"folder": "x", "platform": "instagram", "video": "instagram.mp4"})[0]
    assert autopost._lint_errors({"folder": "x", "platform": "youtube", "video": "youtube.mp4"}) == []
    monkeypatch.setattr(clipper.memes, "_duration", lambda f: 29.0)
    assert autopost._lint_errors({"folder": "x", "platform": "instagram", "video": "instagram.mp4"}) == []
