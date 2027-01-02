import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import gemini_voice  # noqa: E402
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
    for v in voice.VOICES:
        text = make.upload_text(voice.film(name), v)
        assert ("Tiny TTS" if v in ("female", "male") else "Gemini") in text["description"] and text["ai_voice"] and "Sources:" in text["description"]
        json.dumps(text)


def test_an_unclear_line_gets_the_reading_that_was_heard_best(tmp_path, monkeypatch):
    import takes
    monkeypatch.setattr(voice, "HERE", tmp_path)
    monkeypatch.setattr(voice, "film", lambda name: dict(lang="ta", voice="female", scenes=[dict(lines=[["a", "காயில் சுத்துது"], ["b", "விஷம்"]])]))
    monkeypatch.setattr(voice, "speak", lambda text, lang, v, seed: (text, seed))
    monkeypatch.setattr(takes, "hear", lambda wav, lang: "விஷம்" if wav[0] == "விஷம்" else {9: "காயில் சுத்து"}.get(wav[1], "கா"))
    takes.choose("x")
    assert voice.takes("x") == {"காயில் சுத்துது": 9}


def reading(lines, rng, between=0.5, inside=0.2):
    """A made-up reading: noise as long as each line's syllables, a short pause at every comma and a longer one between lines."""
    parts, sizes = [], []
    for line in lines:
        said = [rng.uniform(-0.3, 0.3, int(gemini_voice.SR * 0.13 * (len(gemini_voice.VOWELS.findall(piece)) + 0.5) * rng.uniform(0.85, 1.15))) for piece in re.split(r"[,.!?]", line) if piece.strip()]
        joined = np.concatenate([x for piece in said for x in (piece, np.zeros(int(inside * rng.uniform(0.8, 1.6) * gemini_voice.SR)))][:-1])
        sizes.append(len(joined))
        parts += [joined, np.zeros(int(between * rng.uniform(0.8, 1.2) * gemini_voice.SR))]
    return np.concatenate(parts[:-1]).astype(np.float32), sizes


@pytest.mark.parametrize("name", FILMS)
def test_one_long_reading_is_cut_back_into_its_lines(name):
    lines = [said for scene in voice.film(name)["scenes"] for _, said in scene["lines"]]
    wav, sizes = reading(lines, np.random.default_rng(4))
    got = gemini_voice.cut(wav, lines)
    assert [len(x) for x in got] == pytest.approx(sizes, abs=0.03 * gemini_voice.SR)


@pytest.mark.parametrize("reader", ["Leda", "Aoede"])
def test_a_reader_who_rushes_into_the_next_line_is_cut_at_the_right_place(reader):
    real = json.loads((ROOT / "tests" / "rushed_reading.json").read_text(encoding="utf-8"))
    r = real["readings"][reader]
    wav = np.full(int(r["length"] * gemini_voice.SR), 0.3, np.float32)
    for a, b in r["pauses"]:
        wav[int(a * gemini_voice.SR):int(b * gemini_voice.SR)] = 0
    lines = gemini_voice.cut(wav, real["lines"])
    end = (lines[r["line"]].__array_interface__["data"][0] - wav.__array_interface__["data"][0]) / 4 + len(lines[r["line"]])
    assert end / gemini_voice.SR == pytest.approx(r["ends_at"], abs=0.1)


def test_a_reading_with_too_few_pauses_is_refused():
    with pytest.raises(RuntimeError):
        gemini_voice.cut(np.full(gemini_voice.SR, 0.3, np.float32), ["காயில்", "விஷம்"])


def test_two_voices_take_turns_and_are_equally_loud(monkeypatch):
    story = voice.film(FILMS[0])
    loud = {"Leda": 0.3, "Puck": 0.05}
    monkeypatch.setattr(gemini_voice, "read", lambda lines, lang, v: [np.full(3000 if v == "Leda" else 5000, loud[v], np.float32) for _ in lines])
    got = voice.read(FILMS[0], "duo")
    assert [len(s) for s in got] == [len(s["lines"]) for s in story["scenes"]]
    assert [len(s[0]) for s in got[:2]] == [3000, 5000]
    assert np.abs(got[0][0]).max() == pytest.approx(np.abs(got[1][0]).max(), rel=0.01)
