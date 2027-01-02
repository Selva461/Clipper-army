import numpy as np
import pytest

import unbatch
import voices

SR = unbatch.SR
LINES = ["அப்பா எப்ப வந்தீங்க", "போதும் டா பிரியாணி", "கட் அழுகை பத்தல"]
PLAN = [dict(episode="a", text=LINES[0]), dict(episode="a", text=LINES[1]), dict(episode="b", text=LINES[2])]


def reading(said, pause=0.6):
    """A tone per word, a short gap between words, a long one between lines; and the words as listen.py writes them."""
    out, words, at = [], [], 0.0
    for line in said:
        for w in line.split():
            t = np.arange(int(0.3 * SR)) / SR
            out += [np.sin(2 * np.pi * 220 * t) * 0.5, np.zeros(int(0.02 * SR))]
            words.append(dict(word=w, start=at, end=at + 0.3))
            at += 0.32
        out.append(np.zeros(int(pause * SR)))
        at += pause
    return np.concatenate(out).astype(np.float32), words


def test_every_line_goes_to_its_reel():
    got = unbatch.cut(*reading(LINES), PLAN)
    assert [len(got[k]) for k in ("a", "b")] == [2, 1]
    sound, takes = unbatch.joined(got["a"])
    assert len(takes) == 2 and takes[0][-1][1] < takes[1][0][0]
    for take in takes:
        assert np.abs(voices.taken(sound, take)).max() > 0.4 and sum(b - a for a, b in take) == pytest.approx(0.96, abs=0.08)


def test_a_line_spelled_another_way_is_still_found():
    wav, words = reading(LINES)
    words[3]["word"] = "போதுண்டா"
    assert len(unbatch.cut(wav, words, PLAN)["a"]) == 2


def test_a_skipped_line_stops_the_work():
    with pytest.raises(RuntimeError, match="wanted"):
        unbatch.cut(*reading([LINES[0], "xyz qqq", LINES[2]]), PLAN)


def test_a_reading_is_brought_to_the_usual_height():
    t = np.arange(4 * SR) / SR
    low = sum(np.sin(2 * np.pi * 120 * k * t) / k for k in (1, 2, 3)).astype(np.float32) * 0.3 * (t % 1 < 0.7)
    low = low.astype(np.float32)
    up = unbatch.moved(low, unbatch.to_move(low, "hero"))
    assert unbatch.to_move(low, "hero") == unbatch.MOST_MOVED and unbatch.height(up) == pytest.approx(120 * 2 ** (5 / 12), rel=0.03)
    quiet = [(a / SR, b / SR) for a, b in voices.gemini_voice.silences(up)][1:3]
    assert quiet and all(abs(a % 1 - 0.7) < 0.06 for a, _ in quiet)                       # the pauses stay where the words were timed
    assert unbatch.to_move(low, "appa") == 0 and unbatch.moved(low, 0) is low


def test_clear_pauses_are_enough_when_the_words_are_not_understood():
    wav, _ = reading(LINES)
    assert [len(v) for v in unbatch.by_pauses(wav, PLAN).values()] == [2, 1]
    with pytest.raises(RuntimeError, match="pauses"):
        unbatch.by_pauses(wav, PLAN[:2])
