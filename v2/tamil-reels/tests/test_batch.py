"""One request may hold several Reels; no line may be lost, doubled or asked for twice."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT.parent / "invent")]
import batch  # noqa: E402
import voices  # noqa: E402

NAMES = ["one", "two", "three"]


@pytest.fixture
def studio(tmp_path, monkeypatch):
    (tmp_path / "cues").mkdir()
    for name in NAMES:
        said = [{"who": who, "text": f"{name} {who} {i}", "style": "plain"} for who in ("hero", "appa") for i in range(5)]
        (tmp_path / "cues" / f"{name}.json").write_text(json.dumps({"voices": said}), encoding="utf-8")
    monkeypatch.setattr(voices, "HERE", tmp_path)
    monkeypatch.setattr(voices, "READINGS", tmp_path / "voices")
    asked = []
    monkeypatch.setattr(voices.gemini_voice, "ask", lambda parts, voice: (asked.append((voice, parts)), (b"wav", "model"))[1])
    return tmp_path, asked


def test_every_line_once_and_reels_stay_whole(studio):
    _, asked = studio
    batch.record("today", NAMES)
    said = [text.replace(f" {voices.PAUSE}", "") for _, parts in asked for text, _ in parts]
    assert len(asked) == 4 and len(said) == len(set(said)) == 30
    assert all(len(parts) <= batch.MOST and parts[-1][0].count(voices.PAUSE) == 0 for _, parts in asked)
    batch.record("today", NAMES)
    assert len(asked) == 4, "a finished reading was asked for again"


def test_a_reel_with_its_own_reading_is_left_out(studio):
    folder, asked = studio
    (folder / "voices").mkdir()
    (folder / "voices" / "one-hero.wav").write_bytes(b"done")
    batch.record("today", ["one"])
    assert [voice for voice, _ in asked] == [voices.CAST["appa"][0]]


def test_changed_lines_do_not_reuse_an_old_reading(studio):
    batch.record("today", ["one"])
    with pytest.raises(RuntimeError, match="other lines"):
        batch.record("today", ["two"])
    batch.record("later", ["two"])


def test_a_set_name_that_unbatch_could_not_read_is_refused(studio):
    with pytest.raises(ValueError, match="hyphen"):
        batch.record("to-day", ["one"])
