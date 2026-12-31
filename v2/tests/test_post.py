"""Posting order: new-format stories, then full-story long videos, then singles of 60 s or more; no parts."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core  # noqa: E402
import post  # noqa: E402


def _meta(folder: Path, secs: float, **m):
    folder.mkdir(parents=True)
    (folder / "meta.json").write_text(json.dumps({"status": "ready", **m}), encoding="utf-8")
    (folder / "final.mp4").write_text(str(secs))


def test_queue_order(tmp_path, monkeypatch):
    monkeypatch.setattr(post, "AB", {})  # the default order, outside the A/B test arms
    monkeypatch.setattr(post, "WORK", tmp_path)
    monkeypatch.setattr(post, "DIRS", {"story": tmp_path / "stories"})
    monkeypatch.setattr(core, "dur", lambda p: float(Path(p).read_text()))
    _meta(tmp_path / "stories_series/001/long", 260, series="001", kind="long")
    _meta(tmp_path / "stories_series/001/part2", 58, series="001", kind="part", part=2)
    _meta(tmp_path / "stories_series/001/part1", 69, series="001", kind="part", part=1)
    _meta(tmp_path / "stories/001", 45)  # too short: the old ~45 s batch is never posted
    _meta(tmp_path / "stories/002", 80)
    _meta(tmp_path / "stories_v3/001", 170, kind="v3")
    got = [str(f.parent.relative_to(tmp_path)).replace("\\", "/") for f in post.queue("story")]
    # new-format stories first, part Shorts never posted; long (>3 min, not a Short) videos go last (17 Dec)
    assert got == ["stories_v3/001", "stories/002", "stories_series/001/long"]


def test_next_steps_flags_sequel_and_retitle():
    import stats
    rows = [{"title": t, "yt": {"views": v, "averageViewPercentage": p}}
            for t, v, p in [("hit", 900, 50), ("ok", 300, 40), ("mid", 250, 30), ("held", 100, 75), ("low", 90, 20)]]
    got = stats.next_steps(rows)
    assert got["median_views"] == 250
    assert got["make_sequel"] == ["hit"]
    assert got["new_title"] == ["held"]


def test_reel_container_gets_ai_label(monkeypatch):
    from clipper import publish_instagram as ig
    seen = []
    monkeypatch.setattr(ig, "_call", lambda method, url, **kw: seen.append(kw.get("params")) or {})
    mod = post.ig_labelled()
    mod._call("POST", "https://graph.facebook.com/v25.0/123/media", params={"media_type": "REELS"})
    mod._call("GET", "https://graph.facebook.com/v25.0/456", params={"fields": "id"})
    assert seen[0]["is_ai_generated"] == "true"
    assert "is_ai_generated" not in seen[1]


def test_precheck_reads_story_and_plan(tmp_path, monkeypatch):
    import shutil
    import storycraft.video_check as vc
    monkeypatch.setattr(vc, "check_video", lambda path: [])
    assert post.precheck(tmp_path) is None  # older stories have no plan: no storycraft gate
    fx = Path(__file__).parent / "fixtures"
    shutil.copy(fx / "gary_after.txt", tmp_path / "story.txt")
    shutil.copy(fx / "gary_after_plan.json", tmp_path / "plan.json")
    rep = post.precheck(tmp_path)
    assert rep.verdict in ("PASS", "PARTIAL", "REWRITE", "FIX") and rep.checked


def test_ab_arms_post_only_their_format(tmp_path, monkeypatch):
    monkeypatch.setattr(post, "WORK", tmp_path)
    monkeypatch.setattr(post, "DIRS", {"story": tmp_path / "stories", "story_b": tmp_path / "stories_b"})
    monkeypatch.setattr(core, "dur", lambda p: float(Path(p).read_text()))
    for d in ("stories", "stories_b"):
        _meta(tmp_path / f"{d}_series/001/long", 260, series="001", kind="long")
        _meta(tmp_path / f"{d}/002", 80)
        _meta(tmp_path / f"{d}_v3/001", 170, kind="v3")
    rel = lambda ch: [str(f.parent.relative_to(tmp_path)).replace("\\", "/") for f in post.queue(ch)]
    assert rel("story") == ["stories_v3/001"]
    assert rel("story_b") == ["stories_b/002"]


def test_test_arm_waits_for_approval(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(post, "AB_GO", tmp_path / "missing")
    monkeypatch.setattr(post, "queue", lambda ch: (_ for _ in ()).throw(AssertionError("must not queue")))
    post.run("story", 2)
    assert "waiting for Avles" in capsys.readouterr().out


def test_precheck_uses_measured_video_length_not_the_estimate(tmp_path, monkeypatch):
    import shutil
    import core as c
    import storycraft.video_check as vc
    monkeypatch.setattr(vc, "check_video", lambda path: [])
    fx = Path(__file__).parent / "fixtures"
    shutil.copy(fx / "gary_after.txt", tmp_path / "story.txt")
    shutil.copy(fx / "gary_after_plan.json", tmp_path / "plan.json")
    (tmp_path / "final.mp4").write_text("x")
    words = len((tmp_path / "story.txt").read_text(encoding="utf-8").split())
    monkeypatch.setattr(c, "dur", lambda p: words / 300 * 60)  # voiced at 300 wpm
    rep = post.precheck(tmp_path)
    assert not any(ch.item == "length" for ch in rep.hard_fails)
