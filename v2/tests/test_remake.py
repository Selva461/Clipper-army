r"""28 Dec story remake (remake.py): which videos are remade, which are left alone, what could still post by itself,
and the rewrite checks. No video, no model, no real ledger needed.
  cd v2 ; ..\.venv\Scripts\python.exe -m pytest -q tests\test_remake.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import remake  # noqa: E402


class FakeLedger:
    def __init__(self, videos, posts):
        self.videos, self.posts = videos, posts

    def q(self, sql, *args):
        if "FROM videos" in sql:
            return [v for v in self.videos if v["channel"] in args]
        return [p for p in self.posts if p["video_id"] == args[0]]


def vid(tmp, i, ch="story_b", state="ready", reason=""):
    f = tmp / i
    f.mkdir(parents=True)
    (f / "meta.json").write_text("{}")
    return {"id": i, "channel": ch, "folder": str(f), "title": "t", "state": state, "reason": reason}


def post(i, platform="youtube", state="published"):
    return {"video_id": i, "platform": platform, "state": state, "publish_at": "2026-12-31T10:00:00Z", "remote_id": "X"}


def test_only_videos_with_no_post_anywhere_are_remade(tmp_path):
    vs = [vid(tmp_path, "a"), vid(tmp_path, "b"), vid(tmp_path, "c", ch="emperors"), vid(tmp_path, "d", state="retired")]
    todo, skip, live = remake.candidates(FakeLedger(vs, [post("b", "instagram", "failed")]))
    assert [r["id"] for r in todo] == ["a"]
    assert {r["id"] for r in skip} == {"b", "d"}  # emperors is never looked at
    assert live == []


def test_scheduled_upload_counts_as_could_go_out(tmp_path):
    vs = [vid(tmp_path, "a")]
    _, skip, live = remake.candidates(FakeLedger(vs, [post("a", "youtube", "scheduled")]))
    assert [r["id"] for r in live] == ["a"] and skip[0]["why"] == "already on youtube"


def test_pulled_youtube_upload_no_longer_counts(tmp_path):
    vs = [vid(tmp_path, "a", state="held", reason="pulled on the dashboard: " + remake.WHY)]
    _, _, live = remake.candidates(FakeLedger(vs, [post("a", "youtube", "scheduled")]))
    assert live == []
    # a Facebook Reel scheduled ahead still counts: only Meta can delete it
    _, _, live = remake.candidates(FakeLedger(vs, [post("a", "facebook", "scheduled")]))
    assert [r["platform"] for r in live] == ["facebook"]


def test_already_remade_is_skipped(tmp_path):
    v = vid(tmp_path, "a")
    (Path(v["folder"]) / ".remade").write_text("x")
    todo, skip, _ = remake.candidates(FakeLedger([v], []))
    assert todo == [] and skip[0]["why"] == "already remade"


LINES = [{"text": "My neighbor Dave stole three packages from my porch last week.", "mood": "calm"},
         {"text": "So I mailed myself a box full of glitter and waited for Dave.", "mood": "suspense"}]


def test_good_rewrite_is_used(monkeypatch):
    out = [{"text": "Okay so my neighbor Dave stole three packages off my porch last week.", "mood": "excited"},
           {"text": "So I mailed myself a box of glitter and just waited for Dave.", "mood": "suspense"}]
    monkeypatch.setattr(remake, "llm", lambda *a, **k: {"lines": out})
    new, why = remake.gossip("t", LINES)
    assert why == "" and new[0]["text"].startswith("Okay so")


def test_rewrite_too_short_or_without_names_keeps_original(monkeypatch):
    monkeypatch.setattr(remake, "llm", lambda *a, **k: {"lines": [{"text": "He stole stuff.", "mood": "calm"}]})
    new, why = remake.gossip("t", LINES)
    assert new == LINES and "words" in why
    monkeypatch.setattr(remake, "llm", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no key")))
    new, why = remake.gossip("t", LINES)
    assert new == LINES and why.startswith("no rewrite")


def test_times_are_shown_in_indian_time():
    assert remake.ist("2026-12-29T12:29:09Z") == "29 Dec 17:59 IST"
    assert remake.ist(None) == ""
