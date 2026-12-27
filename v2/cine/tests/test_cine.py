"""Checks that need no graphics card: every battle maps cleanly onto the engine, and the text and sound pieces add up."""
import base64
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import atlas_layers  # noqa: E402
import casting  # noqa: E402
import library  # noqa: E402
import make  # noqa: E402
import render  # noqa: E402
import sound  # noqa: E402
import voice  # noqa: E402

EPISODES = ["zama", "cannae", "gaugamela", *library.names()]


def ep(name):
    return render.load(name)


@pytest.fixture(autouse=True)
def no_models_or_downloads(monkeypatch, tmp_path):
    """Sentence times by length instead of the voice model, and no map downloads."""
    def spans(text):
        out, t = [], 0.0
        for s in voice.sentences(text):
            out.append([t, t + len(s) / 15, s])
            t += len(s) / 15 + 0.3
        return out
    monkeypatch.setattr(voice, "spans", spans)
    monkeypatch.setattr(voice, "duration", lambda text: spans(text)[-1][1] + 0.3)
    monkeypatch.setattr(atlas_layers, "prepare", lambda view, regions: dict(key="k", tints={r: r for r in regions}))


@pytest.mark.parametrize("name", EPISODES)
def test_every_block_has_a_look_and_a_side(name):
    job = render.battle_job(name, ep(name).BATTLE)
    used = {k for ph in job["phases"].values() for s in (ph["a"], ph["b"]) for k, v in s.items() if v[4] > 0.05}
    assert used <= set(job["units"]), used - set(job["units"])
    assert {job["sides"][k] for k in used} == {0, 1}
    assert all(set(ph["a"]) == set(ph["b"]) for ph in job["phases"].values())
    assert {k.split("#")[0] for k in job["alias"].values()} <= set(job["units"])


@pytest.mark.parametrize("name", EPISODES)
def test_casting_names_real_phases_and_scenes(name):
    phases, cast, n = ep(name).BATTLE["phases"], casting.CAST[name], len(ep(name).SEGMENTS)
    assert set(cast["scenes"]) <= set(phases) and set(cast["order"]) <= set(phases) and cast["quote"] in phases
    assert casting.THUMBS[name][0] < n and ep(name).SEGMENTS[casting.THUMBS[name][0]][0][0] == "battle"


@pytest.mark.parametrize("name", EPISODES)
def test_shorts_are_whole_unique_and_the_right_length(name):
    e = ep(name)
    shorts = render.shorts_of(name, e)
    assert len({s["name"] for s in shorts}) == len(shorts) == len({s["title"] for s in shorts})
    for s in shorts:
        assert len(s["title"]) <= 92 and len(s["hook"].split()) <= 9
        job = render.make_job(name, size=(1080, 1920), short=s["name"])
        seconds = sum(x["dur"] for x in job["scenes"])
        assert 15 <= seconds <= 180, (s["name"], seconds)
        said = " ".join(w["s"] for x in job["scenes"] for g in x["words"] for w in g["w"])
        assert len(said.split()) == sum(len(" ".join(c[2] for c in x["cues"]).split()) for x in job["scenes"])


@pytest.mark.parametrize("name", EPISODES)
def test_long_film_is_the_length_the_runbook_asks_for(name):
    job = render.make_job(name)
    assert all(abs(s["dur"] * 30 - round(s["dur"] * 30)) < 1e-6 for s in job["scenes"])
    assert len(job["scenes"]) == len(ep(name).SEGMENTS)
    text = make.long_text(ep(name), job["scenes"])
    assert "0:00 " in text and "Natural Earth" in text and "Terrain Tiles" in text and "AI-generated" not in text and len(text) < 5000


def test_an_undressed_battle_still_renders(monkeypatch):
    monkeypatch.setattr(casting, "CAST", {})
    for name in EPISODES:
        e = ep(name)
        battle = {**e.BATTLE, "phases": {n: (render.crescent(p[0]), render.crescent(p[1]), *p[2:]) for n, p in e.BATTLE["phases"].items()}}
        job = render.battle_job(name, battle)
        assert set(job["units"].values()) <= set(casting.LOOKS) and len(job["units"]) > 5


def test_words_follow_their_sentence():
    groups = render.words_of([[1.0, 4.0, "The velites ran in front of them, threw javelins, and ducked aside."]])
    words = [w for g in groups for w in g["w"]]
    assert words[0]["t0"] == 1.0 and abs(words[-1]["t1"] - 4.0) < 0.01
    assert all(a["t1"] <= b["t0"] + 0.002 for a, b in zip(words, words[1:])) and max(len(g["w"]) for g in groups) <= 3


def test_what_is_heard_matches_what_is_seen():
    job = render.battle_job("zama", ep("zama").BATTLE)
    heard = {p: sound.action(job, p) for p in job["phases"]}
    assert heard["z_elephants"]["elephants"] > 0.9 and heard["z_clash"]["fight"] > 0.5 and heard["z_cavalry"]["hooves"] > 0.9
    assert heard["z_lanes"]["fight"] == 0 and heard["z_clash"]["elephants"] == 0


def test_soundtrack_hits_the_loudness_target(monkeypatch, tmp_path):
    import soundfile as sf
    def say(text):
        f = tmp_path / "v.wav"
        t = np.arange(24000 * 6) / 24000
        sf.write(f, 0.3 * np.sin(2 * np.pi * 180 * t) * (np.sin(2 * np.pi * 2 * t) > -0.3), 24000)
        return f
    monkeypatch.setattr(voice, "say", say)
    scenes = [dict(index=0, kind="chapter", dur=2.0), dict(index=1, kind="battle", phase="z_clash", dur=6.5)]
    spoken, total = sound.build(scenes, ["", "One. Two."], tmp_path / "o.wav", render.battle_job("zama", ep("zama").BATTLE))
    audio, sr = sf.read(tmp_path / "o.wav")
    assert sr == 48000 and abs(len(audio) / sr - total) < 0.05 and np.abs(audio).max() <= 10 ** (-1 / 20) + 0.01
    sound.srt(spoken, tmp_path / "o.srt")
    assert "00:00:02,150 --> " in (tmp_path / "o.srt").read_text()


def test_finish_keeps_post_records_and_skips_work_already_done(monkeypatch, tmp_path):
    calls = []
    def build(scenes, texts, out, battle):
        calls.append(1)
        out.write_bytes(b"wav")
        return [(0.0, 1.0, "Hi.")], 1.0
    monkeypatch.setattr(sound, "build", build)
    monkeypatch.setattr(render, "BUILD", tmp_path)
    monkeypatch.setattr(make, "join", lambda files, wav, seconds, out: out.write_bytes(b"mp4"))
    scene, folder = tmp_path / "scene_00.mp4", tmp_path / "film_x"
    scene.with_suffix(".id").write_text("a")
    folder.mkdir()
    (folder / "meta.json").write_text(json.dumps({"youtube": {"id": "abc"}}))
    job, e = dict(scenes=[], battle={}), ep("zama")
    for _ in range(2):
        make.finish([scene], job, e, folder, dict(title="T"))
    meta = json.loads((folder / "meta.json").read_text())
    assert len(calls) == 1 and meta["youtube"]["id"] == "abc" and meta["title"] == "T"
    make.finish([scene], job, e, folder, dict(title="T", description="new"), was=dict(title="T"))                # only the text changed: the video stays as it is
    meta = json.loads((folder / "meta.json").read_text())
    assert len(calls) == 1 and meta["youtube"]["id"] == "abc" and meta["description"] == "new"


def test_big_words_are_shown_but_never_spoken():
    spoken, beats = voice.split_beats("{ONE} First this. {^TWO} Then that. And more. {THREE}")
    assert spoken == "First this. Then that. And more." and beats == [(0, "ONE"), (1, "^TWO"), (3, "THREE")]
    for name in EPISODES:
        assert not any(c in text for _, text in ep(name).SEGMENTS for c in "{}^")


@pytest.mark.parametrize("name", EPISODES)
def test_the_story_is_told_in_plain_words(name):
    text = " ".join(t for _, t in ep(name).SEGMENTS)
    lengths = [len(s.split()) for s in voice.sentences(text)]
    assert sum(lengths) / len(lengths) < 13 and max(lengths) <= 32
    hard = {"hastati", "principes", "triarii", "maniple", "velites", "tribune", "infantry", "cavalry", "stade", "mercenaries"}
    assert not hard & set(text.lower().replace(",", " ").replace(".", " ").split())


@pytest.mark.parametrize("name", EPISODES)
def test_main_characters_look_like_nobody_else(name):
    """Avles's rule of 22 Dec 2026: the important people wear something no other character or soldier wears."""
    e, cast = ep(name), casting.CAST[name]
    job = render.battle_job(name, e.BATTLE)
    met = {v[0][1] for v in e.SEGMENTS if v[0][0] == "hero"} | {v[0][3] for v in e.SEGMENTS if v[0][0] == "quote" and len(v[0]) > 3}
    fought = {who["look"] for who in cast["characters"].values()}
    assert met <= fought <= set(casting.HEROES) and len(fought) >= 2
    assert all(k in job["phases"][p]["a"] for k in cast["characters"] for p in job["phases"])

    def silhouette(look):
        return (look.get("helmet"), look.get("crest"), look.get("crown"), look.get("eyepatch"), look.get("armor"), look.get("armorColor"))
    seen = [silhouette(casting.LOOKS[n]) for n in casting.LOOKS]
    capes = [casting.LOOKS[n]["cape"] for n in casting.HEROES]
    for n in fought:
        assert seen.count(silhouette(casting.LOOKS[n])) == 1, n
        assert capes.count(casting.LOOKS[n]["cape"]) == 1, n


def test_a_battle_file_says_what_is_wrong_with_it():
    text = (library.BATTLES / "marathon.txt").read_text(encoding="utf-8")
    ep_, cast, looks, shorts, thumb = library.build("x", text)
    a, b, *_ = ep_.BATTLE["phases"]["charge"]
    assert a["mid"][1] < b["mid"][1] < b["best"][1] and len(shorts) == 4 and cast["scenes"]["win"]["exit"] == {"pl": "rout", "pr": "rout"}
    for good, bad, says in [("mid meets best", "mid meets nobody", "meets whom"), ("| hoplite | Thin", "| wizard | Thin", "soldiers are"), ("[battle win]", "[battle won]", "no phase"),
                            ("[hero datis stand]", "[hero cyrus stand]", "no hero"), ("source: Herodotus", "// source: Herodotus", "missing line 'source")]:
        assert good in text
        with pytest.raises(library.Mistake, match=says):
            library.build("x", text.replace(good, bad, 1))


def test_things_on_the_field_reach_the_engine_only_when_a_battle_asks_for_them():
    """Battles without woods, walls or bows keep the very same drawing job, so their finished scenes stay valid."""
    text = (library.BATTLES / "marathon.txt").read_text(encoding="utf-8")
    assert "props" not in library.build("x", text)[1] and "props" not in render.battle_job("zama", ep("zama").BATTLE)
    more = text.replace("phase stand dawn:", "forest: 10-400 60-1040\nwall: 100-900 500 in charge, bend\nstakes: 440-760 575 north\ntent: 960 880 #aa2211\nphase stand storm:", 1)
    props = library.build("x", more)[1]["props"]
    assert props["forest"] == [dict(at=[10, 400, 60, 1040], phases=None)] and props["wall"] == [dict(at=[100, 900, 500], phases=["charge", "bend"])]
    assert props["stakes"][0]["face"] == "north" and props["tent"][0]["color"] == "#aa2211" and props["rain"] == ["stand"]
    for bad, says in [("wall: 100-900 500 in charge, bend", "wall: 100 500"), ("in charge, bend", "in charge, nowhere")]:
        with pytest.raises(library.Mistake, match="needs its place|no phase called nowhere"):
            library.build("x", more.replace(bad, says, 1))


def test_a_wagon_ring_spares_every_battle_without_one(monkeypatch, tmp_path):
    """Learning to draw wagons must not make the scenes of older battles count as out of date."""
    (new, before, _), (_, oldest, _) = render.SAME_PICTURE[-2:]
    monkeypatch.setattr(render, "engine_print", lambda: new)
    for props, engine in [(None, oldest), ({}, before), ({"tent": []}, before), ({"wagons": []}, new)]:
        job = dict(battle={} if props is None else {"props": props}, scenes=[dict(index=0, dur=1)])
        (tmp_path / "scene_00.mp4").write_bytes(b"x")
        (tmp_path / "scene_00.id").write_text(render.fingerprint(job, 0, engine))
        monkeypatch.setattr(render, "Farm", lambda *a: pytest.fail("drew a finished scene again"))
        assert render.render(job, tmp_path) == [tmp_path / "scene_00.mp4"]


@pytest.mark.parametrize("name", library.names())
def test_every_short_opens_with_its_own_question(name):
    """Only the Short changes: the long film and the short version keep their words, pictures and timing."""
    e = ep(name)
    shorts = [s for s in render.shorts_of(name, e) if "told" not in s]     # those bring their own question, see test_a_written_short
    assert len(e.ASKS) == len(shorts) == len(set(e.ASKS.values()))
    before = json.dumps(render.make_job(name))
    for s in shorts:
        ask, first = e.ASKS[s["name"]], s["scenes"][0]
        job, (own, scenes) = render.make_job(name, size=(1080, 1920), short=s["name"]), render.asked(name, e, s["name"])
        said = [own.SEGMENTS[i][1] for i in scenes]
        assert voice.sentences(ask)[0].endswith("?") and len(voice.sentences(ask)[0].split()) <= 20
        assert " ".join(said) == " ".join([ask] + [e.SEGMENTS[i][1] for i in s["scenes"]])
        assert [x["index"] for x in job["scenes"]] == scenes and job["scenes"][0]["kind"] in ("battle", "hero", "quote") and job["scenes"][0]["hook"]
        assert [c[2] for x in job["scenes"] for c in x["cues"]] == [c[2] for t in said for c in voice.spans(t)]
        assert make.short_text(own, {**s, "scenes": scenes}).startswith(ask)
        if e.SEGMENTS[first][0][0] != "map":                       # the big words wait until the question has been asked
            assert [n for n, _ in own.BEATS[first]] == [n + len(voice.sentences(ask)) for n, _ in e.BEATS[first]] and own.BEATS[first + 1:] == e.BEATS[first + 1:]
        else:
            assert not job["scenes"][0]["beats"] and own.SEGMENTS[:-1] == e.SEGMENTS
    assert json.dumps(render.make_job(name)) == before


def test_a_hill_camels_and_steel_horses_spare_every_battle_without_them(monkeypatch, tmp_path):
    new, before = render.engine_print(), "5b769e720fc1737c744a31282250ea896a051002"
    assert render.SAME_PICTURE[0][0] == new
    turban, afoot, lake, hill = (before for _, before, _ in render.SAME_PICTURE[15:19])                              # the engine that first had hills and camels, before the lake
    monkeypatch.setattr(render, "Farm", lambda *a: pytest.fail("drew a finished scene again"))
    for battle, engine in [({"props": {}}, before), ({"looks": {"a": {"mount": "horse"}}}, before), ({"ridge": [400, 660, 8]}, hill), ({"lake": 880}, lake), ({"looks": {"a": {"afoot": True}}}, afoot), ({"looks": {"a": {"helmet": "turban"}}}, turban), ({"looks": {"a": {"camel": True}}}, hill), ({"looks": {"a": {"queen": True}}}, new)]:
        job = dict(battle=battle, scenes=[dict(index=0, dur=1)])
        (tmp_path / "scene_00.mp4").write_bytes(b"x")
        (tmp_path / "scene_00.id").write_text(render.fingerprint(job, 0, engine))
        assert render.render(job, tmp_path) == [tmp_path / "scene_00.mp4"]
    text = (library.BATTLES / "marathon.txt").read_text(encoding="utf-8")
    assert library.build("x", text.replace("phase stand dawn:", "ridge: 400 660 8\nphase stand dawn:", 1))[1]["ridge"] == [400, 660, 8]
    assert library.build("x", text.replace("phase stand dawn:", "lake: 880\nphase stand dawn:", 1))[1]["lake"] == 880
    with pytest.raises(library.Mistake, match="a lake is the line"):
        library.build("x", text.replace("phase stand dawn:", "lake: 300\nphase stand dawn:", 1))
    with pytest.raises(library.Mistake, match="ridge is top edge"):
        library.build("x", text.replace("phase stand dawn:", "ridge: 660 400 8\nphase stand dawn:", 1))


def test_a_battle_file_can_bring_back_somebody_from_an_older_film():
    text = (library.BATTLES / "trasimene.txt").read_text(encoding="utf-8")
    assert library.build("x", text)[2]["hannibal"] == casting.LOOKS["hannibal"]
    with pytest.raises(library.Mistake, match="nobody called Flamin"):
        library.build("x", text.replace("| He leads this Roman army | helmet=monte", "| He leads this Roman army | same //", 1).replace("same //", "same\n//", 1).replace("hero: Flaminius", "hero: Flaminia", 1))


def test_the_bread_is_seen_when_the_voice_speaks_of_it(tmp_path, monkeypatch):
    planned = render.make_job("dyrrachium", size=(1080, 1920), short="dyrrachium_bread")
    assert [bool(re.search(r"bread\.(throw|look)", s["board"])) for s in planned["scenes"]] == [True, False, False, True, True, False, True]
    text = (library.BATTLES / "dyrrachium.txt").read_text(encoding="utf-8")            # and the same words in the pictures that battle.js picks itself
    (tmp_path / "dyrrachium.txt").write_text(re.sub(r"^\[scene .*bread\.throw.*\]$", "[battle throw]", text, flags=re.M).replace("{SCARED", "{*SCARED").replace("{THEN", "{*THEN"), encoding="utf-8")
    monkeypatch.setattr(library, "BATTLES", tmp_path)
    monkeypatch.setattr(render, "LOADED", {})
    job = render.make_job("dyrrachium", size=(1080, 1920), short="dyrrachium_bread")
    assert len(job["battle"]["props"]["loaves"]) == 2
    shots = shot_lists(tmp_path, [job])[0]
    assert shots[0][0]["type"] == "near" and any(s["type"] == "near" for s in shots[3])


def test_a_queen_wears_a_gown_and_carries_nothing():
    look = render.battle_job("alexandria", ep("alexandria").BATTLE)["looks"]["cleopatra"]
    assert look["queen"] and look["afoot"] and not {"shield", "weapon", "mount", "beard"} & set(look)


def test_a_main_character_can_fight_on_foot():
    job = render.battle_job("munda", ep("munda").BATTLE)
    assert "mount" not in job["looks"]["caesar"] and job["looks"]["caesar"]["shield"]["shape"] == "oval"
    assert casting.LOOKS["caesar"]["mount"] == "horse"            # and he rides again at Alesia
    text = (library.BATTLES / "munda.txt").read_text(encoding="utf-8")
    with pytest.raises(library.Mistake, match="only 'on foot'"):
        library.build("x", text.replace("| on foot", "| on skis", 1))


def test_a_king_falls_once_and_riders_flee_when_the_voice_says_so(tmp_path):
    phases = render.battle_job("attila", ep("attila").BATTLE)["phases"]
    assert phases["clash"]["down"] == ["_theodoric"] and phases["clash"]["b"]["_theodoric"][4] > .1
    assert all(phases[p]["a"]["_theodoric"][4] == phases[p]["b"]["_theodoric"][4] == 0 for p in ("king", "dusk", "wagons"))
    assert phases["king"]["on"] == {"hu": "runs", "_attila": "runs"}
    job = render.make_job("attila", size=(1080, 1920), short="attila_part0")
    shots = shot_lists(tmp_path, [job])[0]
    for phase, who, word in (("clash", "_theodoric", "falls"), ("king", "_attila", "runs")):          # the picture is on him while it happens
        k = next(i for i, s in enumerate(job["scenes"]) if s.get("phase") == phase)
        a, b, _ = next(c for c in job["scenes"][k]["cues"] if word in c[2])
        assert next(s for s in shots[k] if s["t1"] > (a + b) / 2)["key"] == who
    text = (library.BATTLES / "attila.txt").read_text(encoding="utf-8")
    with pytest.raises(library.Mistake, match="waits for the word"):
        library.build("x", text.replace("on runs", "on dances"))


def test_archers_take_axes_and_keep_them():
    phases = render.battle_job("agincourt", ep("agincourt").BATTLE)["phases"]
    assert phases["axes"]["takes"] == {"al": ["axe", "drop"], "ar": ["axe", "drop"]} and phases["after"]["takes"] == {"al": ["axe", ""], "ar": ["axe", ""]}
    assert "takes" not in phases["crush"]
    text = (library.BATTLES / "agincourt.txt").read_text(encoding="utf-8")
    for bad, says in (("al takes flute on drop", "can take an axe"), ("al takes axe on sing", "waits for the word")):
        with pytest.raises(library.Mistake, match=says):
            library.build("x", text.replace("al takes axe on drop", bad))


def test_only_the_short_named_in_the_file_has_a_camera_that_never_stands_still():
    moving, other = (render.make_job("hydaspes", size=(1080, 1920), short=f"hydaspes_{n}") for n in ("part3", "part1"))
    assert all(s["glide"] for s in moving["scenes"]) and not any("glide" in s for s in other["scenes"])


def test_men_who_are_not_there_yet_leave_no_bodies_behind():
    text = (library.BATTLES / "marathon.txt").read_text(encoding="utf-8").replace("phase stand dawn: mid back 60", "phase stand dawn: best gone; mid back 60", 1)
    a, b, *_ = library.build("x", text)[0].BATTLE["phases"]["stand"]
    assert a["best"][4] == b["best"][4] == 0 and a["mid"][4] == b["mid"][4] == 1


@pytest.mark.parametrize("bad_browsers, works", [(1, True), (2, True), (3, False)])
def test_a_stuck_browser_is_replaced_and_finished_scenes_are_kept(monkeypatch, tmp_path, bad_browsers, works):
    """Scene 1 freezes in the first browsers. A new one carries on from it, and gives up after the third time."""
    import io
    import queue
    asked = []

    class Browser:
        def __init__(self, job, atlas):
            self.want, self.n = queue.Queue(), len(asked)
            asked.append([])

        def frame(self, timeout):
            k, i = self.want.get_nowait()
            asked[self.n].append(k)
            if self.n < bad_browsers and (k, i) == (1, 2):
                raise render.Stuck("no frame")
            return b"%d.%d " % (k, i)

        def close(self):
            asked[self.n].append("closed")

    class Encoder:
        def __init__(self, out, nvenc):
            self.out, self.stdin = out, io.BytesIO()
            self.stdin.close = lambda: self.out.write_bytes(self.stdin.getvalue())

        def wait(self):
            return 0

    monkeypatch.setattr(render, "Farm", Browser)
    monkeypatch.setattr(render, "encoder", Encoder)
    monkeypatch.setattr(render, "has_nvenc", lambda: False)
    job = {"scenes": [{"index": k, "dur": 4 / render.FPS} for k in range(3)]}
    if works:
        files = render.render(job, tmp_path)
        assert [f.read_bytes() for f in files] == [b"".join(b"%d.%d " % (k, i) for i in range(4)) for k in range(3)]
    else:
        with pytest.raises(render.Stuck):
            render.render(job, tmp_path)
    assert len(asked) == min(bad_browsers + 1, 3) and all(a[-1] == "closed" for a in asked)
    assert all(0 not in a for a in asked[1:])                   # the finished scene is not drawn twice


@pytest.mark.parametrize("name", [n for n in EPISODES if ep(n) and n in casting.BRIEFS])
def test_brief_is_a_whole_battle_made_of_the_long_films_own_scenes(name):
    title, picks = casting.BRIEFS[name]
    job = render.make_job(name)
    brief = render.brief_of(job, picks)
    assert len(title) <= 70 and picks == sorted(set(picks))
    assert 180 <= sum(s["dur"] for s in brief["scenes"]) <= 300
    assert brief["scenes"][0]["index"] == 0 and brief["scenes"][-1]["fadeOut"]
    assert brief["scenes"][-1]["end"][0] == "Emperors at War" and brief["scenes"][-1]["dur"] > job["scenes"][picks[-1]]["dur"] + 1.5        # it does not stop in the middle of a word
    assert not any(s["kind"] == "chapter" for s in brief["scenes"])
    for i, s in zip(picks[:-1], range(len(picks))):                     # same print, so the finished files are used
        assert render.fingerprint(brief, s, "e") == render.fingerprint(job, i, "e")


@pytest.mark.parametrize("name", [n for n in EPISODES if ep(n) and n in casting.BRIEFS])
def test_every_wide_video_has_a_cover_with_a_face_on_a_real_moment(name, monkeypatch, tmp_path):
    drawn = []
    def stills(job, wanted, folder):
        drawn.append((job, wanted))
        (tmp_path / "still.jpg").write_bytes(b"jpg")
        return [tmp_path / "still.jpg"]
    monkeypatch.setattr(render, "stills", stills)
    for which in (0, 1):
        make.thumbnail(name, ep(name), tmp_path / f"{which}.jpg", which)
        job, [(k, _)] = drawn[-1]
        scene, poster = job["scenes"][k], job["scenes"][k]["poster"]
        a, b = (job["battle"]["phases"][scene["phase"]][s] for s in "ab")
        assert poster["hero"] in casting.HEROES
        assert 1 <= len(poster["words"].split()) <= 3 and 0 <= poster["at"] <= 1
        assert any(max(a[u][4], b[u][4]) > 0.05 for u in b)                                             # somebody stands behind the face
    assert drawn[0][0]["scenes"] != drawn[1][0]["scenes"]                                                # the two versions never share a cover


def test_a_battle_file_says_what_is_wrong_with_its_cover():
    text = (library.BATTLES / "hattin.txt").read_text(encoding="utf-8")
    good = "poster: saladin | sting | NO WATER"
    assert good in text
    for bad in ("poster: nobody | sting | NO WATER", "poster: saladin | nowhere | NO WATER", "poster: saladin | sting | THIS IS TOO LONG", "poster: saladin | sting | quiet"):
        with pytest.raises(library.Mistake):
            library.build("hattin", text.replace(good, bad))


def shot_lists(tmp_path, jobs):
    """What the director in web/battle.js would film, scene by scene, for each job."""
    web = tmp_path / "web"
    shutil.copytree(HERE / "web", web)
    (web / "package.json").write_text('{"type": "module"}')
    (web / "figures.js").write_text("export class Crowd {}; export const pace = () => 1")                             # the figures play no part in choosing a shot
    three = web / "node_modules" / "three"
    three.mkdir(parents=True)
    for f in ("three.module.js", "three.core.js"):
        shutil.copy(web / "vendor" / f, three)
    (three / "package.json").write_text('{"type": "module", "main": "three.module.js"}')
    run = subprocess.run(["node", str(HERE / "tests" / "director.mjs"), str(web)], input=json.dumps(jobs).encode(), capture_output=True, timeout=120)
    assert run.returncode == 0, run.stderr.decode(errors="replace")
    return json.loads(run.stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run the director")
def test_shorts_are_cut_for_a_phone(tmp_path):
    """Quick pictures that change, a map that is only a glance, and an opening on people, in every Short of every battle."""
    names = [(e, s["name"]) for e in EPISODES for s in render.shorts_of(e, ep(e))]
    films = shot_lists(tmp_path, [render.make_job(e, size=(1080, 1920), short=s) for e, s in names])
    for name, film in zip(names, films):
        assert not film[0] or film[0][0]["type"] != "tactic", name                                     # opens on people, not on a plan
        for scene, shots in enumerate(film):
            for s in shots or []:
                assert s["t1"] - s["t0"] <= 6.5, (name, scene, s)
            for a, b in zip(shots or [], (shots or [])[1:]):
                assert abs(a["t1"] - b["t0"]) < 1e-6, (name, scene, a, b)               # no hole between two pictures
                assert (a["type"], a.get("key")) != (b["type"], b.get("key")) or a["type"] == "star" or b.get("own") and a["dirn"] != b["dirn"], (name, scene, a, b)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run the director")
def test_a_persons_own_words_are_spoken_to_their_face(tmp_path):
    films = shot_lists(tmp_path, [render.make_job(e) for e in EPISODES])
    spoken = [s for film in films for shots in film for s in shots or [] if s.get("own")]
    assert spoken and all(s["type"] == "close" for s in spoken)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run the director")
def test_animals_among_the_enemy_are_filmed_from_above(tmp_path):
    """Down on the ground the camera would drive through the men the chariots and elephants run through."""
    chariots, elephants = shot_lists(tmp_path, [render.make_job(e, size=(1080, 1920), short=s) for e, s in (("gaugamela", "gaugamela_one_step"), ("zama", "zama_elephants"))])
    assert [s["type"] for s in chariots[2] if s["key"] == "ch"][-1] in ("follow", "meet")
    assert {"follow", "meet"} & {s["type"] for s in elephants[3] if s["key"] == "el"}


@pytest.mark.parametrize("name", list(casting.TOLD))
def test_a_short_can_tell_its_own_story(name):
    """Written for the phone: a question in the first seconds, under a minute, and the long film does not change."""
    e = ep(name)
    before = json.dumps(render.make_job(name))
    for s in [s for s in render.shorts_of(name, e) if "told" in s]:
        own, scenes = render.asked(name, e, s["name"])
        job = render.make_job(name, size=(1080, 1920), short=s["name"])
        text = [own.SEGMENTS[i][1] for i in scenes]
        assert len(text) == len(s["told"]) and not any("{" in t for t in text)
        assert "?" in " ".join(voice.sentences(text[0])[:2])
        assert 25 <= sum(x["dur"] for x in job["scenes"]) <= 60 and job["scenes"][0]["hook"] == s["hook"]
        assert make.short_text(own, {**s, "scenes": scenes}).startswith(voice.sentences(text[0])[0])
    assert json.dumps(render.make_job(name)) == before


def test_a_short_promises_the_whole_battle_only_when_there_is_one():
    def last_card(name):
        return render.make_job(name, size=(1080, 1920), short=render.shorts_of(name, ep(name))[0]["name"])["scenes"][-1]["end"][1]
    assert {last_card(n) for n in ("zama", "marathon", "alesia")} == {"Full battle on the channel"}
    assert last_card("pelium") == "More battles on the channel"


def test_a_battle_file_can_hold_one_more_short_of_its_own():
    text = (library.BATTLES / "marathon.txt").read_text(encoding="utf-8")
    phase = next(line.split()[1] for line in text.splitlines() if line.startswith("phase "))
    more = f"\n\n## Short: chain | A hook | A title\n[battle {phase}]\nWhat do you do? You run.\n"
    plain, own = library.build("x", text)[0], library.build("x", text + more)[0]
    assert own.TOLD == [*plain.TOLD, ("chain", [(("battle", phase), "What do you do? You run.")], "A hook", "A title")]
    assert own.SEGMENTS == plain.SEGMENTS                                                          # the long film does not change
    for wrong in (more + more, "\n\n## Short: chain | A hook | A title\n", "\n\n## Short: two words | A hook | A title\n"):
        with pytest.raises(library.Mistake):
            library.build("x", text + wrong)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run the director")
def test_words_about_a_wall_or_stakes_can_show_them_from_near(tmp_path):
    film = shot_lists(tmp_path, [render.make_job("agincourt", size=(1080, 1920), short="agincourt_chain")])[0]
    assert "near" in [s["type"] for s in film[1]]
    text = (library.BATTLES / "marathon.txt").read_text(encoding="utf-8")
    phase = next(line.split()[1] for line in text.splitlines() if line.startswith("phase "))
    with pytest.raises(library.Mistake, match="none stand"):
        library.build("x", f"{text}\n\n## Short: chain | A hook | A title\n[battle {phase}]\n{{*THE WALL}} What do you do?\n")


def board_scenes():
    """Every planned scene of every battle, with the shots its script has for it."""
    for name in library.names():
        for short in render.shorts_of(name, ep(name)):
            for s in render.make_job(name, size=(1080, 1920), short=short["name"])["scenes"]:
                if s["kind"] == "board":
                    if s["stage"] == "scenes":                                       # put together from what the battle file asks for
                        at = [next((w for w in part.split() if w[0].isdigit()), str(i)) for i, part in enumerate(s["board"].split(","))]
                        yield s, [(int(float(w)), round(float(w) % 1, 3)) for w in at]
                        continue
                    script = (library.STAGES / f"{s['stage']}.js").read_text(encoding="utf-8")
                    shots = re.search(rf"^  {s['board']}: \[$(.*?)^  \],$", script, re.M | re.S)[1]
                    yield s, [(int(a), float(b or 0)) for a, b in re.findall(r"^    \{ say: (\d+),(?: at: ([.\d]+),)?", shots, re.M)]


def test_a_planned_scene_has_a_picture_for_every_sentence_in_order():
    scenes = list(board_scenes())
    assert scenes
    for s, shots in scenes:
        assert shots == sorted(set(shots)) and shots[0] == (0, 0), s["board"]
        assert {say for say, _ in shots} <= set(range(len(s["cues"]))), s["board"]
        gaps = [i for i in range(len(s["cues"])) if i not in {say for say, _ in shots}]
        assert all(i - 1 not in gaps for i in gaps), s["board"]                   # one moving picture may carry two sentences, never three


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run the camera")
def test_a_planned_film_flows_from_picture_to_picture(tmp_path):
    jobs = [render.make_job("alesia", size=(1080, 1920), short="alesia_chain")]
    shots = [s for scene in shot_lists(tmp_path, jobs)[0] for s in scene]
    assert all(s["joined"] for s in shots[1:])                                         # the camera flies there or turns there, it never just jumps
    for a, b in zip(shots, shots[1:]):
        assert abs(a["last"] - b["first"]) < 5, (a["key"], b["key"])                   # and it is as fast after the cut as before it, near enough
    assert all(s["slowest"] > 0.02 for s in shots), [s["key"] for s in shots if s["slowest"] <= 0.02]     # and it never stands still


def test_the_eight_scenes_are_the_same_in_the_battle_file_and_on_the_stage():
    drawn = {}
    for file, name in (("scenes.js", "const VIEWS"), ("places.js", "export const PLACE_VIEWS")):
        views = re.search(rf"^{name} = \{{$(.*?)^\}};$", (library.STAGES / file).read_text(encoding="utf-8"), re.M | re.S)[1]
        drawn |= {kind: set(re.findall(r"(?:^|\{ |^    )(\w+): \(S, k", body, re.M)) for kind, body in re.findall(r"^  (\w+): (\{.*?\}),$(?=\n  \w|\Z|\n$)", views, re.M | re.S)}
    assert drawn == {k: set(v) for k, v in library.SCENES.items()}
    assert {what for vs in library.SCENES.values() for what, _ in vs.values()} <= {*library.SOUNDS, "hush"}


def test_a_battle_file_can_only_ask_for_scenes_that_are_there():
    text = (library.BATTLES / "caudine.txt").read_text(encoding="utf-8")
    ask = lambda views: library.build("x", f"{text}\n\n## Short: probe | A hook | A title\n[scene {views}]\nOne. Two. Three.\n")
    episode, cast = ask("march.low, clash.run them storm 2")[:2]
    (kind, stage, views, sounds), _ = episode.TOLD[-1][1][0]
    assert (kind, stage, views) == ("board", "scenes", "march.low, clash.run them storm 2")
    assert sounds == [["feet", 0, 1, .8], ["horde", 2, 2, .8]]                         # what belongs to a scene is heard without asking
    assert cast["set"] == {"us": ["ra", "rb", "rc"], "them": ["sa", "sb", "sc"], "land": "valley"}
    for wrong in ("march.under", "dance.low", "march.low loudly", "march.low 1", "march.low, march.above 0"):
        with pytest.raises(library.Mistake):
            ask(wrong)
    with pytest.raises(library.Mistake):
        library.build("x", text.replace("| valley", "| moon"))


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run the camera")
@pytest.mark.parametrize("land", library.LANDS)
def test_the_camera_flows_through_every_view_of_the_eight_scenes(tmp_path, land):
    text = (library.BATTLES / "caudine.txt").read_text(encoding="utf-8").replace("| valley", f"| {land}")
    views = [f"{k}.{v}{who}" for who in ("", " them") for k, vs in library.SCENES.items() for v in vs]
    episode, cast, looks = library.build("x", f"{text}\n\n## Short: probe | A hook | A title\n[scene {', '.join(views)}]\n{'The men are here and something happens to them. ' * len(views)}\n")[:3]
    job = render.make_job("caudine", size=(1080, 1920), short="caudine_shepherd")
    vis, spoken = episode.TOLD[-1][1][0]
    seg = {**next(s for s in job["scenes"] if s["kind"] == "board"), "board": vis[2], "cues": [[i * 3.0, i * 3.0 + 2.8, ""] for i in range(len(views))], "dur": len(views) * 3.0}
    seg.pop("before", None), seg.pop("after", None)
    job["battle"]["set"], job["scenes"] = cast["set"], [seg]
    shots = shot_lists(tmp_path, [job])[0][0]
    assert len(shots) == len(views) and all(s["joined"] for s in shots)
    for a, b in zip(shots, shots[1:]):
        assert abs(a["last"] - b["first"]) < 7, (a["key"], b["key"], a["last"], b["first"])
    assert all(s["slowest"] > .02 for s in shots), [(views[i], s["slowest"]) for i, s in enumerate(shots) if s["slowest"] <= .02]


def test_a_planned_scene_is_heard_sentence_by_sentence():
    s = next(s for s, _ in board_scenes() if any(what == "crack" for what, *_ in s["sounds"]))
    spans = sound.heard(s)
    assert all(0 <= a < b <= s["dur"] for _, a, b, _ in spans)
    rng, n = np.random.default_rng(1), int((s["dur"] + 4) * sound.SR)
    loud = {}
    for what in library.SOUNDS:
        fx, hits = np.zeros((2, n), np.float32), np.zeros((2, n), np.float32)
        sound.planned_sound(fx, hits, 0.0, {**s, "sounds": [[what, 1, 1, 1.0]]}, rng)
        both, start = np.abs(fx + hits).max(0), int((s["cues"][1][0] - 0.2) * sound.SR)
        loud[what] = both.max()
        assert both[:start].max() == 0, what                                      # nothing before its sentence
    assert min(loud.values()) > 0.05, loud


def test_a_single_blow_is_heard_in_the_middle_of_its_sentence():
    assert library._sounds("feet 0-1 .5; blow 1.5 .8") == [["feet", 0, 1, .5], ["blow", 1.5, 1, .8]]
    scene = dict(cues=[[.15, 1.15, "One."], [2.0, 4.0, "Two."]], dur=5.0, sounds=[["blow", 1.5, 1, 1.0], ["blow", 1, 1, 1.0]])
    assert [round(a, 2) for _, a, _, _ in sound.heard(scene)] == [2.88, 1.9]
    with pytest.raises(library.Mistake):
        library._sounds("feet 1.5")


def test_a_planned_scene_is_drawn_again_only_when_its_own_set_changes(monkeypatch):
    job = render.make_job("alesia", size=(1080, 1920), short="alesia_chain")
    before = render.fingerprint(job, 0, "engine")
    monkeypatch.setattr(render, "stage_print", lambda name: "new")
    assert render.fingerprint(render.make_job("alesia", size=(1080, 1920), short="alesia_chain"), 0, "engine") != before


def test_a_battle_file_cannot_ask_for_a_planned_scene_or_sound_that_is_not_there():
    text = (library.BATTLES / "alesia.txt").read_text(encoding="utf-8")
    for old, wrong in (("[board hook", "[board nowhere"), ("| fight 0-2;", "| singing 0-1 .8;"), ("| fight 0-2;", "| fight one;")):
        assert old in text
        with pytest.raises(library.Mistake):
            library.build("alesia", text.replace(old, wrong))
    with pytest.raises(ValueError, match="cannot be heard"):
        episode = types.SimpleNamespace(**vars(ep("alesia")))
        episode.SEGMENTS, episode.BEATS = [(("board", "alesia", "hook", [["fight", 0, 9, 1.0]]), "One. Two.")], [[]]
        render.scenes_for(episode, dict(scenes={}, order=[]))


def test_motion_tells_a_still_picture_from_a_moving_one(tmp_path):
    import motion
    still, moving = tmp_path / "still.mp4", tmp_path / "moving.mp4"
    for out, source in ((still, "color=gray:s=108x192:d=4"), (moving, "testsrc=s=108x192:d=4,scroll=h=0.02")):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", source, str(out)], check=True)
    (a, _), (b, _) = (motion.measure(motion.pictures_of(v, False)) for v in (still, moving))
    assert a < 1 < 10 < b


def test_enemies_do_not_run_through_each_other(tmp_path):
    """Two fighters who overlap are moved apart, the lighter one most of it, and whoever stands clear stays where he is."""
    web = tmp_path / "web"
    shot_lists(tmp_path, [])
    script = tmp_path / "apart.mjs"
    script.write_text("""
import { apart } from './web/battle.js';
const man = (x, z, h, side, kind) => ({ x, z, h, side, kind, dx: 0, dz: 0 });
const men = [man(0, 0, 0, 0, 'foot'), man(.2, .1, Math.PI, 1, 'foot'), man(20, 0, 0, 0, 'horse'), man(20.3, .8, 0, 1, 'foot'), man(50, 0, 0, 0, 'foot'), man(50.2, 0, 0, 0, 'foot')];
apart(men); console.log(JSON.stringify(men.map(m => [m.x, m.z])));
""")
    r = subprocess.run(["node", str(script)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    a, b, horse, man, c, d = (np.array(p) for p in json.loads(r.stdout))
    assert np.hypot(*(b - a)) > .55
    assert np.hypot(*(horse - (20, 0))) < .15 < .4 < np.hypot(*(man - (20.3, .8)))
    assert list(c) == [50, 0] and list(d) == [50.2, 0]      # comrades may stand close


def test_whoever_waits_far_away_is_not_filmed_while_others_fight(tmp_path):
    job = render.make_job("agincourt")
    shots = shot_lists(tmp_path, [job])[0]
    for s, seg in zip(shots, job["scenes"]):
        if seg.get("phase") == "crush" and seg["kind"] == "battle":
            assert "k3" not in [x["key"] for x in s]


def test_a_film_opens_on_somebody_who_moves(tmp_path):
    names = ["munda", "teutoburg", "grunwald"]
    caesar, *others = [s[0][0] for s in shot_lists(tmp_path, [render.make_job(n) for n in names])]
    assert (caesar["type"], caesar["key"]) == ("star", "_caesar")      # "This man is running at a whole army"
    assert [s["type"] for s in others] == ["chase", "chase"]


def test_the_ready_made_movements_fit_the_soldiers():
    """moves.js and the shader that reads it: every movement the shader asks for is there, feet stand on the ground, and a blow lands in the middle, where the knock of a mallet is counted."""
    web = Path(render.__file__).parent / "web"
    text, shader = (web / "moves.js").read_text(encoding="utf-8"), (web / "figures.js").read_text(encoding="utf-8")
    joints, clips = (json.loads(re.search(rf"export const {n} = (.*);\n", text)[1]) for n in ("JOINTS", "CLIPS"))
    table = np.frombuffer(base64.b64decode(re.search(r"DATA = '(.*)'", text)[1]), "<i2").reshape(-1, len(joints), 2, 4) / 8191
    assert set(re.findall(r"\bM_([a-z_]+)", shader)) == set(clips) and set(re.findall(r"\bJ_([a-z_]+)", shader)) <= set(joints)
    assert len(table) == sum(c["frames"] for c in clips.values())
    assert abs(np.linalg.norm(table[:, :, 0], axis=-1) - 1).max() < .002
    at = {n: table[c["first"]:c["first"] + c["frames"], :, 1, :3] for n, c in clips.items()}
    foot = [list(joints).index(f) for f in ("foot_l", "foot_r")]
    for n in ("idle", "ready"):
        assert at[n][:, foot, 1].min(1).max() < .16, n                       # an ankle is .09 above the ground, more when he is on his toes
    q, place = (table[clips["knock"]["first"]:, list(joints).index("hand_r"), k][:clips["knock"]["frames"]] for k in (0, 1))
    v = np.broadcast_to([0, .66, .17], (len(q), 3))
    t = 2 * np.cross(q[:, :3], v)
    head = (place[:, :3] + v + q[:, 3:] * t + np.cross(q[:, :3], t))[:, 1]
    assert abs(head[24] - .92) < .06 and head[18] > 1.9
    for n in ("walk", "walk_b", "run", "run_b"):                                # a foot that stands goes back as fast as the man goes forward, or he slides
        i, frames, metres = foot[0], clips[n]["frames"], clips[n]["metres"]
        q = table[clips[n]["first"]:clips[n]["first"] + frames, i, 0]
        points = np.stack([at[n][:, i] + v + q[:, 3:] * t + np.cross(q[:, :3], t) for v in np.array([(0, -.09, -.07), (0, -.09, .05), (0, -.09, .17)])
                           for t in [2 * np.cross(q[:, :3], np.broadcast_to(v, (frames, 3)))]], 1)
        low = points[:-1, :, 1].argmin(1)
        k = np.arange(frames - 1)
        back = (points[k, low, 2] - points[k + 1, low, 2]) * (frames - 1)
        stands = points[k, low, 1] < points[..., 1].min() + .03
        assert np.abs(np.diff(points[:, 1, 1])).max() < .22, n                 # and no foot jumps from one place to another
        assert stands.sum() >= 2 and abs(np.median(back[stands]) - metres) < .12 * metres, n


def test_the_breaking_wall_keeps_to_what_heavy_things_can_do():
    """web/stage/alesia_fall.js, worked out by physics/alesia_wall.mjs: few pieces, nothing under the ground or flung away, no jump between two pictures, and at the end it lies still."""
    text = (HERE / "web/stage/alesia_fall.js").read_text(encoding="utf-8")
    pieces, hits = (json.loads(re.search(rf"{name} = (\[.*?\]);", text)[1]) for name in ("PIECES", "HITS"))
    raw = np.frombuffer(base64.b64decode(re.search(r"DATA = '([^']+)'", text)[1]), dtype="<i2").reshape(-1, len(pieces), 7) / 32767
    at, start = raw[:, :, :3] * 16, float(re.search(r"START = (-?[\d.]+)", text)[1])
    assert len(pieces) <= 50 and len(text) < 160_000
    assert at[:, :, 1].min() > 0 and np.abs(at).max() < 12
    assert np.linalg.norm(np.diff(at, axis=0), axis=2).max() < .6, "a piece jumps: faster than 18 m a second"
    assert np.linalg.norm(at[-1] - at[-6], axis=1).max() < .25, "it still slides about at the end"
    assert hits == sorted(hits) and all(0 < t < start + len(raw) / 30 + .1 and 0 < hard <= 1 for t, _, _, hard in hits)


def test_a_loud_blow_never_covers_a_word():
    n = sound.SR * 2
    t = np.arange(n) / sound.SR
    speech, noise = (0.1 * np.sin(2 * np.pi * 300 * t)).astype(np.float32) * (t < 1), np.stack([0.5 * np.sin(2 * np.pi * 90 * t)] * 2).astype(np.float32)
    out = sound.below(noise, speech, [(0.0, 1.0, "A word.")])
    said, silent = slice(sound.SR // 4, sound.SR * 3 // 4), slice(sound.SR * 5 // 4, n - 2000)
    assert abs(20 * np.log10(sound.rms(out[0, said]) / sound.rms(speech[said])) - sound.UNDER) < 0.5
    assert np.allclose(out[:, silent], noise[:, silent])


def test_a_breath_between_two_words_makes_no_hole_in_the_noise():
    n = sound.SR * 2
    t = np.arange(n) / sound.SR
    speech = (0.1 * np.sin(2 * np.pi * 300 * t)).astype(np.float32) * ((t < 0.8) | (t > 1.15))
    noise = np.stack([0.06 * np.sin(2 * np.pi * 90 * t)] * 2).astype(np.float32)
    out = sound.below(noise, speech, [(0.0, 2.0, "A word, and one more.")])
    steps = [20 * np.log10(sound.rms(out[0, i:i + 1764])) for i in range(4410, n - 6000, 1764)]
    assert max(steps) - min(steps) < 1.5, steps


def test_the_two_blows_in_the_gap_are_heard_when_they_are_seen():
    """The picture counts the blows itself (duel() in stage.js), the text says when they are heard: both have to mean the same moment."""
    stage, alesia = ((HERE / "web" / "stage" / f).read_text(encoding="utf-8") for f in ("stage.js", "alesia.js"))
    turn, felled = float(re.search(r"\bTURN = ([\d.]+)", stage)[1]), float(re.search(r"\bFELLED = ([\d.]+)", alesia)[1])
    scene = next(s for s in render.make_job("alesia", size=(1080, 1920), short="alesia_chain")["scenes"] if s.get("board") == "trapped")
    starts = scene["cues"][3][0] - 0.12
    heard = sorted(a - starts for what, a, _, _ in sound.heard(scene) if what == "blow" and a > starts)
    assert heard == pytest.approx([felled - turn, felled], abs=0.02)


def test_a_road_on_the_map_comes_when_its_name_is_spoken():
    layers = [*library._map_items("route Rome > Coast > Town blue plan; route Rome > Forks > Town red; mark Rome | The Romans | red; mark Coast | Long road | blue; mark Forks | Short road | red", "")]
    cues = [[.15, 2.2, "The long road is safe."], [2.5, 5.9, "The short road runs between the mountains."]]
    long, short, romans, *_ = atlas_layers.items(layers, cues, 6.1, dict(Rome=(0, 0), Coast=(0, 1), Town=(1, 0), Forks=(1, 1)))
    assert long["plan"] and not short["plan"]
    assert long["t0"] < .5 and romans["t0"] < .5 and 2.3 < short["t0"] < 2.8
