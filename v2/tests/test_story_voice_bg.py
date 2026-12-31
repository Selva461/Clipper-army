r"""27 Dec story voice + one-background upgrade: pure-logic checks (no video, no model needed).
  cd v2 ; ..\.venv\Scripts\python.exe -m pytest -q tests\test_story_voice_bg.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bgone  # noqa: E402


def test_windows_skip_scene_cuts():
    e = {"seconds": 60.0, "cuts": [30.0]}
    assert bgone.windows(e) == [(0.1, 29.9), (30.1, 59.9)]


def test_one_clip_long_enough_is_one_piece():
    plan = {"pieces": [{"file": "x.mp4", "a": 0.1, "b": 120.0}], "start": 10.0, "stretch": 1.0}
    assert bgone.segments(plan, 0, 60) == [("x.mp4", 10.0, 70.0)]


def test_series_part_two_starts_where_part_one_ended():
    plan = {"pieces": [{"file": "x.mp4", "a": 0.1, "b": 300.0}], "start": 5.0, "stretch": 1.0}
    p1 = bgone.segments(plan, 0, 70)
    p2 = bgone.segments(plan, 70, 70)
    assert p1[-1][2] == p2[0][1] == 75.0


def test_short_shoot_chains_in_order_then_loops():
    plan = {"pieces": [{"file": "a.mp4", "a": 0.0, "b": 10.0}, {"file": "b.mp4", "a": 0.0, "b": 10.0}],
            "start": 0.0, "stretch": 1.0}
    segs = bgone.segments(plan, 0, 25)
    assert [s[0] for s in segs] == ["a.mp4", "b.mp4", "a.mp4"]
    out_len = sum(b - a for _, a, b in segs) - bgone.XFADE * (len(segs) - 1)
    assert abs(out_len - 25) < 1e-6


def test_gossip_reads_the_line_when_the_mood_is_calm():
    import tts
    assert tts.mood_of({"text": "A whole new set of cabinets!", "mood": "calm"}) == "shocked"
    assert tts.mood_of({"text": "Next morning I open my garage...", "mood": "calm"}) == "suspense"
    assert tts.mood_of({"text": "She was furious.", "mood": "angry"}) == "angry"


def test_each_channel_has_its_one_picked_voice():
    import story
    assert story.CH["a"]["voice"] == "af_heart" and story.CH["b"]["voice"] == story.CH["c"]["voice"] == "af_bella"
    assert story.narrator_voice(story.CH["b"], "m") == "af_bella"
    assert story.CH["b"]["voice_style"] == "clean" and story.speed_of("af_bella") == 1.12


def test_music_rotates_and_keeps_his_levels(tmp_path, monkeypatch):
    import musicbed
    monkeypatch.setattr(musicbed, "RECENT", tmp_path / "recent.json")
    assert {k: v["under_lu"] for k, v in musicbed.STYLES.items()} == {"tiptoe": 8, "harp": 12, "pulse": 12, "tick": 12}
    lines = [{"text": "Pro revenge on the neighbour who stole my packages and lied.", "mood": "angry"}]
    a = musicbed.pick("stories_b", "v1", "Pro revenge", lines)["style"]
    b = musicbed.pick("stories_b", "v2", "Pro revenge", lines)["style"]
    assert a == "pulse" and b != a  # the same scenario twice in a row gets another fitting style


def test_music_off_keeps_the_plain_voice(tmp_path):
    import story
    assert story.audio_track({"music": False}, tmp_path, {"lines": []}) == "vo.wav"
