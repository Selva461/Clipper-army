import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import reel  # noqa: E402  (puts v2/invent on the path)
import sfx  # noqa: E402

EPISODES = sorted(f.stem for f in (ROOT / "cues").glob("*.json"))
ANCHORS = {"top_hook", "lower_mid", "center_impact"}
STYLES = {"normal", "wtf_yellow", "boss_red"}


@pytest.mark.parametrize("name", EPISODES)
def test_cues_fit_the_video_and_name_real_things(name):
    ep = reel.episode(name)
    assert ep["episode_id"] == name and (ROOT / "web" / f"{name}.js").is_file()
    assert ep["fps"] == 30 and ep["duration_sec"] == 24 and len(ep["preview_timestamps"]) == 6
    for c in ep["captions"]:
        assert 0 <= c["start"] < c["end"] <= ep["duration_sec"] and c["anchor"] in ANCHORS and c["style"] in STYLES
    for a, b in zip(ep["captions"], ep["captions"][1:]):
        assert a["end"] <= b["start"], f"captions overlap at {b['start']}"
    for s in ep["sfx"] + ep["extra_sfx"]:
        assert 0 <= s["time"] < ep["duration_sec"] and s["fallback_synth"] in sfx.SYNTHS
    for b in ep["beds"]:
        assert 0 <= b["start"] < b["end"] <= ep["duration_sec"] and b["kind"] in sfx.BEDS


def test_scenes_depend_on_time_alone():
    """A frame must look the same whichever window draws it, so nothing may read a clock or roll dice."""
    for f in (ROOT / "web").glob("*.js"):
        assert not re.search(r"Date\.now|performance\.now|Math\.random|requestAnimationFrame", f.read_text(encoding="utf-8")), f.name


@pytest.mark.parametrize("name", EPISODES)
def test_every_shot_change_is_listed(name):
    """Motion blur and springs stop at CUTS; a scene that switches at an unlisted time would smear over the change."""
    js = (ROOT / "web" / f"{name}.js").read_text(encoding="utf-8")
    cuts = [float(c) for c in re.search(r"CUTS = \[(.*?)\]", js)[1].split(",")]
    assert cuts == sorted(set(cuts)) and 0 < cuts[0] and cuts[-1] < 24
    scenes = {float(c) for c in re.findall(r"(?:^|\} |    )(?:else )?if \(t < ([\d.]+)\) \{ {2,}", js, re.M)}
    assert len(scenes) > 5 and scenes - {20.6} <= set(cuts), "20.6 in pilot 1 is one camera move, not a cut"


@pytest.mark.parametrize("name", sorted(sfx.SYNTHS))
def test_every_made_sound_is_audible_and_ends_quietly(name):
    x = sfx.SYNTHS[name](np.random.default_rng(1))
    assert np.isfinite(x).all() and np.abs(x).max() > 0.05
    assert np.abs(x[-48:]).max() < 0.95 * np.abs(x).max()


def test_a_recording_replaces_the_made_sound_and_a_missing_one_does_not_stop_the_mix():
    rng = np.random.default_rng(1)
    assert sfx.cue_sound(dict(tag="bolts_pop", fallback_synth="electric_spark"), rng)[1]
    x, real = sfx.cue_sound(dict(tag="no_such_file", fallback_synth="sharp_click"), rng)
    assert not real and np.abs(x).max() == pytest.approx(1)


@pytest.mark.parametrize("name, punchline", [("pilot01_hall_sprint", 22.9), ("pilot03_clothes_chair", 19.6)])
def test_it_goes_quiet_before_the_twist(name, punchline):
    hits, music, _ = sfx.tracks(reel.episode(name))
    out = hits + music
    at = int(punchline * sfx.SR)
    before, after = out[at - int(0.3 * sfx.SR):at - 48], out[at:at + int(0.3 * sfx.SR)]
    assert np.sqrt(np.mean(before ** 2)) < 0.1 * np.sqrt(np.mean(after ** 2))


def test_the_same_moment_is_drawn_the_same_twice():
    a, b = (reel.pictures("pilot01_hall_sprint", [s, 16.3])[-1] for s in (2.0, 23.5))
    assert a == b
