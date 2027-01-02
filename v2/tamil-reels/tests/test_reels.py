import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import reel  # noqa: E402  (puts v2/invent on the path)
import pace  # noqa: E402
import sfx  # noqa: E402
import voices  # noqa: E402

LONGEST = 75                                     # Avles, 1 January 2027: every line is finished, even if the Reel gets longer; 2 January: long enough for a stranger to follow the whole story
EPISODES = sorted(f.stem for f in (ROOT / "cues").glob("*.json"))
ANCHORS = {"top_hook", "lower_mid", "center_impact"}
STYLES = {"normal", "wtf_yellow", "boss_red"}


@pytest.mark.parametrize("name", EPISODES)
def test_cues_fit_the_video_and_name_real_things(name):
    ep = reel.episode(name)
    assert ep["episode_id"] == name and (ROOT / "web" / f"{name}.js").is_file()
    assert ep["fps"] == 30 and (ep["duration_sec"] == 24 if name.startswith("pilot") else 15 <= ep["duration_sec"] <= LONGEST) and len(ep["preview_timestamps"]) == 6
    for c in ep["captions"]:
        assert 0 <= c["start"] < c["end"] <= ep["duration_sec"] and c["anchor"] in ANCHORS and c["style"] in STYLES
    for a, b in zip(ep["captions"], ep["captions"][1:]):
        assert a["end"] <= b["start"], f"captions overlap at {b['start']}"
    for s in ep["sfx"] + ep["extra_sfx"]:
        assert 0 <= s["time"] < ep["duration_sec"] and s["fallback_synth"] in sfx.SYNTHS
    for b in ep["beds"]:
        assert 0 <= b["start"] < b["end"] <= ep["duration_sec"] and b["kind"] in {**sfx.BEDS, **sfx.music.BEDS}


PACED = [n for n in EPISODES if "pace" in json.loads((ROOT / "cues" / f"{n}.json").read_text(encoding="utf-8"))]


@pytest.mark.parametrize("name", PACED)
def test_every_line_is_spoken_calmly_and_ends_before_the_picture_changes(name):
    ep, cuts, said = pace.report(name)
    assert said and ep["pace"][0] == [0, 0] and ep["pace"][-1][0] == ep["duration_sec"]
    assert all(a[0] < b[0] and a[1] < b[1] for a, b in zip(ep["pace"], ep["pace"][1:])), "the clock of a scene never stops"
    for line, fast, pause in said:
        assert fast < 1.08 and pause > pace.AFTER - 0.06, f"{line['text']}: {fast:.2f} times as fast, {pause:.2f} s of silence before the cut"
        assert not any(line["end"] - pace.TAIL + 0.03 < c < line["end"] for c in cuts), f"{line['text']}: a cut bites its end"
    for (a, _, _), (b, _, _) in zip(said, said[1:]):
        assert b["start"] - a["end"] > pace.BETWEEN - 0.05


def test_a_line_that_needs_more_time_gets_it_and_a_fall_keeps_its_speed():
    pairs, starts = pace.plan([0, 2, 4, 6], None, [[2.5, 3.5]], [(0.2, 1.9, 2.4), (2.2, 3.9, 2.0)])
    film = [pace.along(pairs, t, back=True) for t in (2, 2.5, 3.5, 4)]
    assert film[0] >= 0.2 + 2.4 + pace.AFTER - 0.01 and film[2] - film[1] == pytest.approx(1, abs=0.01)
    assert film[3] >= starts[1] + 2.0 + pace.AFTER - 0.01
    assert pace.along(pairs, pace.along(pairs, 3.1, back=True)) == pytest.approx(3.1, abs=0.01)


@pytest.mark.skipif(not reel.render.shutil.which("chromium") and not Path("/opt/pw-browsers/chromium").is_file(), reason="measured in a browser")
@pytest.mark.parametrize("name", PACED)
def test_nothing_sinks_floats_or_stretches(name, monkeypatch):
    monkeypatch.setenv("INVENT_SOFTWARE", "1")
    wrong = [w for w in reel.physics(name) if w[0] in ("wheel", "foot", "through") or w[0] == "limb" and w[4] > 10 or w[0] == "float" and w[3] - w[2] > 0.5]
    assert not wrong


def test_scenes_depend_on_time_alone():
    """A frame must look the same whichever window draws it, so nothing may read a clock or roll dice."""
    for f in (ROOT / "web").glob("*.js"):
        assert not re.search(r"Date\.now|performance\.now|Math\.random|requestAnimationFrame", f.read_text(encoding="utf-8")), f.name


@pytest.mark.parametrize("name", EPISODES)
def test_every_shot_change_is_listed(name):
    """Motion blur and springs stop at CUTS; a scene that switches at an unlisted time would smear over the change."""
    js = (ROOT / "web" / f"{name}.js").read_text(encoding="utf-8")
    cuts = [float(c) for c in re.search(r"CUTS = \[(.*?)\]", js)[1].split(",")]
    assert cuts == sorted(set(cuts)) and 0 < cuts[0] and cuts[-1] < LONGEST
    if "const CLOCK = [" in js:                      # shots named by number, each on its own stretch of the acting clock: one branch and one stretch for each
        shots = [int(n) for n in re.findall(r"^    (?:\} else )?if \(shot === (\d+)\) \{", js, re.M)]
        clock = json.loads(re.search(r"const CLOCK = (\[\[.*?\]\])", js).group(1))
        assert len(cuts) >= 5 and shots == list(range(len(cuts) + 1)) and len(clock) == len(shots) and all(a < b for a, b in clock)
        return
    if "const SHOTS = [" in js:                      # shots named by letters, on a clock of their own: one branch for each, the last one is the else
        shots = re.findall(r"^    (?:\} else )?if \(t < ([A-Z])\) \{", js, re.M)
        assert len(cuts) >= 5 and len(shots) == len(cuts) and shots == sorted(set(shots))
        return
    scenes = {float(a or b) for a, b in re.findall(r"(?:^|\} |    )(?:else )?if \(t < ([\d.]+)\) \{ {2,}|^    (?:\} else )?if \(t < ([\d.]+)\) ", js, re.M)}
    scenes |= {float(c) for c in re.findall(r"(?:near|late|mine|inside) = t (?:<|>=?) ([\d.]+)", js)}        # two shots that share one branch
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


@pytest.mark.parametrize("name", EPISODES)
def test_nobody_speaks_over_anybody_and_every_line_has_a_place(name):
    ep = reel.episode(name)
    said, ep_end = ep["voices"], ep["duration_sec"]
    for v in said:
        assert v["who"] in voices.CAST and v["text"].strip() and v["style"].strip() and 0 <= v["start"] < v["end"] <= ep_end
    for a, b in zip(said, said[1:]):
        assert a["end"] <= b["start"], f"two voices at {b['start']}"


def test_a_line_is_put_together_from_its_pieces_of_the_reading():
    sr, rng = voices.gemini_voice.SR, np.random.default_rng(1)
    say, hush = (lambda s: rng.uniform(-0.3, 0.3, int(s * sr))), (lambda s: np.zeros(int(s * sr)))
    wav = np.concatenate([say(0.5), hush(0.6), say(0.4), hush(0.9), say(1.0)]).astype(np.float32)
    got = voices.pieces(wav)
    assert np.array(got) == pytest.approx(np.array([(0, 0.5), (1.1, 1.5), (2.4, 3.4)]), abs=0.03)
    assert len(voices.taken(wav, got[:2])) / sr == pytest.approx(0.9 + voices.BREATH, abs=0.05)
    with pytest.raises(RuntimeError):
        voices.taken(wav, [(3.0, 5.0)])


def test_a_line_is_hurried_into_its_place_but_never_beyond_a_human_pace():
    wav = 0.3 * np.sin(np.arange(voices.gemini_voice.SR * 2) / 20)
    assert len(voices.played(wav, "appa", 1.6)) / voices.SR == pytest.approx(1.6, abs=0.08)
    with pytest.raises(RuntimeError):
        voices.played(wav, "hero", 1.0)


@pytest.mark.parametrize("name", EPISODES)
def test_everything_else_steps_back_while_somebody_speaks(name):
    ep = reel.episode(name)
    assert {v["text"] for v, _ in voices.spoken(name)} == {v["text"] for v in ep["voices"]}, "a line has no reading"
    said, talking = sfx.speech(ep)
    for v, x in voices.spoken(name):
        assert talking[int((v["start"] + 0.15) * sfx.SR)] > 0.9 and v["start"] + len(x) / sfx.SR < v["end"] + 0.25
    assert any(k and k > 0.7 for k in ep["talk"][ep["voices"][0]["who"]])


@pytest.mark.parametrize("name, punchline", [("pilot01_hall_sprint", 22.9), ("pilot03_clothes_chair", 19.6)])
def test_it_goes_quiet_before_the_twist(name, punchline):
    hits, music, _ = sfx.tracks(reel.episode(name))
    out = hits + music
    at = int(punchline * sfx.SR)
    assert not np.abs(sfx.speech(reel.episode(name))[0][at - int(0.2 * sfx.SR):at]).any()
    before, after = out[at - int(0.3 * sfx.SR):at - 48], out[at:at + int(0.3 * sfx.SR)]
    assert np.sqrt(np.mean(before ** 2)) < 0.1 * np.sqrt(np.mean(after ** 2))


def test_the_same_moment_is_drawn_the_same_twice():
    a, b = (reel.pictures("pilot01_hall_sprint", [s, 16.3])[-1] for s in (2.0, 23.5))
    assert a == b
