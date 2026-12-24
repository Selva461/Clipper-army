"""The rater, without a network: what is sent, what is kept, and what is refused."""
import io
import json
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rate  # noqa: E402


def answer(**changed):
    said = {**{p: 6 for p in rate.PARTS}, "seen": ["a"], "worst": ["b"], "fixes": ["c"], "keep": ["d"], **changed}
    return json.dumps({"candidates": [{"content": {"parts": [{"thought": True, "text": "hm"}, {"text": json.dumps(said)}]}}]}).encode()


@pytest.fixture
def gemini(monkeypatch, tmp_path):
    """A stand-in for Gemini that needs one look before the file is ready, and gives the answers in `replies`."""
    calls, replies = [], []

    def call(method, url, data=None, headers=None, tries=5):
        calls.append((method, url, data.read() if hasattr(data, "read") else data))
        if url.endswith("/upload/v1beta/files"):
            return b"", {"X-Goog-Upload-URL": "https://up"}
        if url == "https://up":
            return json.dumps({"file": {"name": "files/1", "uri": "u", "state": "PROCESSING"}}).encode(), {}
        if method == "GET":
            return json.dumps({"name": "files/1", "uri": "u", "state": "ACTIVE"}).encode(), {}
        return (b"{}" if method == "DELETE" else replies.pop(0)), {}
    monkeypatch.setattr(rate, "call", call)
    monkeypatch.setattr(rate, "seconds", lambda p: 57.0)
    monkeypatch.setattr(rate.time, "sleep", lambda s: None)
    monkeypatch.setattr(rate, "RATINGS", tmp_path / "ratings")
    video = tmp_path / "film_x" / "final.mp4"
    video.parent.mkdir()
    video.write_bytes(b"video")
    return calls, replies, video


def test_every_rating_is_a_fresh_conversation_with_the_same_question(gemini):
    calls, replies, video = gemini
    replies += [answer(overall=6), answer(overall=7)]
    kept = json.loads(rate.rate(video, 2).read_text(encoding="utf-8"))
    asked = [json.loads(d) for m, u, d in calls if "generateContent" in u]
    assert asked[0] == asked[1] and len(asked[0]["contents"]) == 1
    assert ("POST", "https://up", b"video") in calls and calls[-1][0] == "DELETE"
    assert [r["overall"] for r in kept["ratings"]] == [6, 7] and kept["video"] == "film_x"
    line = rate.table().splitlines()[1].split()
    assert line[0] == "film_x" and line[-2:] == ["6.5", "1"]


def test_the_question_gives_no_target_and_no_earlier_score():
    low = rate.QUESTION.lower()
    assert not any(w in low for w in ("target", "benchmark", "at least", "previous", "last time", "gemini"))


@pytest.mark.parametrize("bad", [answer(overall=11), b'{"candidates": []}'])
def test_an_answer_without_scores_is_an_error_and_the_video_is_still_deleted(gemini, bad):
    calls, replies, video = gemini
    replies.append(bad)
    with pytest.raises(RuntimeError):
        rate.rate(video, 1)
    assert calls[-1][0] == "DELETE" and not rate.RATINGS.exists()


def test_a_rating_that_was_given_is_kept_when_the_next_one_fails(gemini):
    calls, replies, video = gemini
    replies += [answer(overall=6), b'{"candidates": []}']
    with pytest.raises(RuntimeError):
        rate.rate(video, 2)
    kept, = rate.RATINGS.glob("*.json")
    assert [r["overall"] for r in json.loads(kept.read_text(encoding="utf-8"))["ratings"]] == [6] and calls[-1][0] == "DELETE"


@pytest.mark.parametrize("quota, asked", [("GenerateRequestsPerDayPerProjectPerModel-FreeTier", 1), ("GenerateRequestsPerMinutePerProjectPerModel-FreeTier", 3)])
def test_only_the_limit_per_minute_is_waited_out(monkeypatch, quota, asked):
    tries, waits = [], []

    def refuse(req, timeout):
        tries.append(req)
        raise urllib.error.HTTPError(req.full_url, 429, "", {}, io.BytesIO(("x" * 900 + quota).encode()))
    monkeypatch.setattr(rate, "key", lambda: "k")
    monkeypatch.setattr(rate.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(rate.time, "sleep", waits.append)
    with pytest.raises(RuntimeError, match="daily limit" if asked == 1 else "answered 429: "):
        rate.call("GET", "https://x", tries=3)
    assert len(tries) == asked and len(waits) == asked - 1
