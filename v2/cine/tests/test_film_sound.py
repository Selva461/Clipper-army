"""Checks for the film score (sound.py, SCORE = "film"). Run: python -m pytest -q tests/test_film_sound.py"""
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import sound  # noqa: E402

needs_orchestra = pytest.mark.skipif(not sound.orchestra_ready(), reason="orchestra/ not installed")


def test_classic_is_kept():
    assert callable(sound.build_classic) and sound.SCORE in ("film", "classic")


def test_regions_from_places():
    def body(lon, lat, words=""):
        return [f"{words} " + "x" * 40]
    real = sound.battle_file
    try:
        for (lon, lat, words), want in {(76.8, 29.9, ""): "india", (112.0, 31.0, ""): "china", (137.0, 35.0, ""): "japan_korea",
                                       (12.5, 41.9, "rome legion"): "greece_rome", (-0.5, 50.9, "duke william"): "europe",
                                       (44.0, 33.0, "persian"): "middle_east", (-8.0, 12.0, "sundiata"): "africa"}.items():
            sound.battle_file = lambda texts, lon=lon, lat=lat: f"place: Here, {lon}, {lat}\n"
            assert sound.region_of([words]) == want, (lon, lat, want)
        sound.battle_file = lambda texts: "// music: china\nplace: Rome, 12.48, 41.89\n"
        assert sound.region_of(["rome"]) == "china"                                   # the battle's own line wins
    finally:
        sound.battle_file = real


def test_arc_has_one_climax_and_a_calm_end():
    scenes = [dict(kind=k, dur=8, sounds=[]) for k in ("board", "battle", "battle", "battle", "hero")]
    acts = [dict(heat=h) for h in (0.6, 0.7, 0.9, 0.75, 0.28)]
    lv = sound.levels_of(scenes, acts)
    assert lv.count(3) == 1 and lv.index(3) == 2 and lv[-1] == 0 and lv[0] >= 1


def test_head_placement_puts_a_left_sound_on_the_left():
    bus = np.zeros((2, sound.SR), np.float32)
    x = np.random.default_rng(1).standard_normal(4800).astype(np.float32)
    sound.put3(bus, x, 0.1, 1.0, az=-70)
    left, right = bus[0], bus[1]
    assert np.sqrt(np.mean(left ** 2)) > 1.5 * np.sqrt(np.mean(right ** 2))
    assert np.argmax(np.abs(left) > 0.01) < np.argmax(np.abs(right) > 0.01)          # it reaches the left ear first


@needs_orchestra
def test_notes_are_in_tune():
    for inst, midi in (("vc_sus", 45), ("hn_sus", 57), ("vln_sus", 74), ("oboe", 74)):
        x = sound.note(inst, midi, 1.5, 0.7)[0][int(0.3 * sound.SR): int(1.3 * sound.SR)]
        spec = np.abs(np.fft.rfft(x * np.hanning(len(x)), 1 << 18))
        f = np.fft.rfftfreq(1 << 18, 1 / sound.SR)
        want = sound.hz(midi)
        near = (f > want * 0.94) & (f < want * 1.06)
        peak = f[near][np.argmax(spec[near])]
        assert abs(12 * np.log2(peak / want)) < 0.3, (inst, midi, peak, want)


@needs_orchestra
def test_film_score_runs_and_climbs():
    scenes = [dict(kind=k, dur=6.0, sounds=[], phase=None, index=i) for i, k in enumerate(("board", "board", "board", "hero"))]
    acts = [dict(heat=h, fight=0, feet=0, hooves=0, elephants=0) for h in (0.5, 0.7, 0.9, 0.28)]
    starts, total = sound.timeline(scenes)
    music, perc, hits = sound.film_score(scenes, starts, total, acts, "india")
    assert np.isfinite(music).all() and np.abs(music).max() > 0
    power = [np.sqrt(np.mean(music[:, int(t * sound.SR): int((t + 6) * sound.SR)] ** 2)) for t in starts]
    assert power[2] > power[0] and power[2] > power[3]
