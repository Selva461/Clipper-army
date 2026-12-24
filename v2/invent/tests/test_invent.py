import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import make  # noqa: E402
import sound  # noqa: E402
import voice  # noqa: E402

FILMS = sorted(f.stem for f in (ROOT / "films").glob("*.json"))
LATIN_OR_DIGIT = re.compile(r"[A-Za-z0-9]")


@pytest.mark.parametrize("name", FILMS)
def test_the_spoken_text_is_all_tamil_letters(name):
    """The voice guesses at English letters and reads years as numbers, so every spoken word is written out in Tamil."""
    for scene in voice.film(name)["scenes"]:
        for _, said in scene["lines"]:
            assert not LATIN_OR_DIGIT.search(said), said


@pytest.mark.parametrize("name", FILMS)
def test_every_scene_has_a_picture_and_the_film_has_sources(name):
    story = voice.film(name)
    drawn = re.findall(r"^  (\w+)\(S\) \{", (ROOT / "web" / f"{story['world']}.js").read_text(encoding="utf-8"), re.M)
    assert {s["key"] for s in story["scenes"]} <= set(drawn)
    assert len(story["sources"]) >= 2 and all(u.startswith("https://") for u in story["sources"].values())
    assert len(story["title"]) <= 100


@pytest.mark.parametrize("name", FILMS)
def test_shown_and_spoken_lines_ask_and_shout_alike(name):
    for scene in voice.film(name)["scenes"]:
        for shown, said in scene["lines"]:
            assert shown[-1] == said[-1], (shown, said)


def test_the_timeline_has_no_holes(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "speak", lambda text, *_: np.full(int(voice.SR * len(text) / 20), 0.1, np.float32))
    (tmp_path / "films").symlink_to(ROOT / "films")
    monkeypatch.setattr(voice, "HERE", tmp_path)
    t = voice.build(FILMS[0])
    assert t["scenes"][0]["t0"] == 0 and t["scenes"][-1]["t1"] == t["dur"] and not t["draft"]
    for a, b in zip(t["scenes"], t["scenes"][1:]):
        assert a["t1"] == pytest.approx(b["t0"], abs=0.002)
    import soundfile as sf
    assert sf.info(tmp_path / "build" / FILMS[0] / "voice.wav").duration == pytest.approx(t["dur"], abs=0.02)


def test_silence_round_a_line_is_cut_and_a_silent_voice_is_refused():
    wav = np.concatenate([np.zeros(9000), np.full(5000, 0.3), np.zeros(9000)]).astype(np.float32)
    assert 5000 < len(voice.trim(wav)) < 7000
    with pytest.raises(ValueError):
        voice.trim(np.zeros(5000, np.float32))


def test_music_stays_under_the_voice():
    rng = np.random.default_rng(1)
    music = sound.level(sound.score(4, rng), sound.MUSIC_DB, 0.1)
    assert 20 * np.log10(sound.rms(music) / 0.1) == pytest.approx(sound.MUSIC_DB, abs=1)


@pytest.mark.parametrize("name", FILMS)
def test_the_upload_text_credits_the_voice(name):
    text = make.upload_text(voice.film(name))
    assert voice.CREDIT in text["description"] and text["ai_voice"] and "Sources:" in text["description"]
    json.dumps(text)


def test_an_unclear_line_gets_the_reading_that_was_heard_best(tmp_path, monkeypatch):
    import takes
    monkeypatch.setattr(voice, "HERE", tmp_path)
    monkeypatch.setattr(voice, "film", lambda name: dict(lang="ta", voice="female", scenes=[dict(lines=[["a", "காயில் சுத்துது"], ["b", "விஷம்"]])]))
    monkeypatch.setattr(voice, "speak", lambda text, lang, v, seed: (text, seed))
    monkeypatch.setattr(takes, "hear", lambda wav, lang: "விஷம்" if wav[0] == "விஷம்" else {9: "காயில் சுத்து"}.get(wav[1], "கா"))
    takes.choose("x")
    assert voice.takes("x") == {"காயில் சுத்துது": 9}
