import v3


def test_keep_title_restores_reworded_title_line():
    t = "My Boss Took Credit for 3 Months"
    assert v3.keep_title("Boss Took Credit\nI sat down.\nThe end.", t).splitlines()[:2] == [t, "I sat down."]


def test_keep_title_keeps_story_when_title_missing():
    t = "My Boss Took Credit for 3 Months"
    assert v3.keep_title("I sat down at 9 a.m. with my coffee.\nEnd.", t).splitlines()[:2] == [t, "I sat down at 9 a.m. with my coffee."]


def test_polish_swaps_title_that_names_the_twist_and_fixes_length(monkeypatch):
    from types import SimpleNamespace
    from storycraft import writer
    monkeypatch.setattr(writer, "check", lambda s, llm, plan: SimpleNamespace(verdict="PASS"))
    plan = {"title": "The Drone That Exposed My Sister", "final_twist_words": ["drone"],
            "alt_hooks": ["My Sister's Wedding Had 1 Uninvited Guest"]}
    body = " ".join(["word"] * 650)
    asked = []
    ask = lambda p: asked.append(p) or "Some Other Title\n" + body
    plan, script, _ = v3.polish(plan, "Some Title\n" + " ".join(["w"] * 900), None, ask)
    assert plan["title"] == "My Sister's Wedding Had 1 Uninvited Guest"
    assert script.splitlines()[0] == plan["title"] and asked and asked[0].startswith("Cut")


def test_tempo_for_keeps_every_story_inside_the_shorts_window():
    assert v3.tempo_for(240) == v3.TEMPO                      # 160 s at 1.5: fits, unchanged
    short = 195.0                                             # ~600 words: 130 s at 1.5, under MIN_S
    assert abs(short / v3.tempo_for(short) - v3.TARGET_MIN_S) < 1e-6
    assert v3.tempo_for(120) == v3.TEMPO_MIN                  # very short: slowest allowed, render may still skip it
    assert 300 / v3.tempo_for(300) <= 176 + 1e-6              # long: sped up to stay under 3:00


def test_render_never_reuses_a_folder(tmp_path, monkeypatch):
    for n in ("001", "004"):
        (tmp_path / "stories_v3" / n).mkdir(parents=True)
    monkeypatch.setattr(v3, "WORK", tmp_path)
    monkeypatch.setattr(v3, "load", lambda name, default: [{"n": 1, "title": "x"}])  # log counts fewer than disk
    made = []
    monkeypatch.setattr(v3, "lines_for", lambda ch, s: made.append(1) or [])

    class Stop(Exception):
        pass

    monkeypatch.setattr(v3, "tts_start", lambda jobs: (_ for _ in ()).throw(Stop([j["out"].parent.name for j in jobs])))
    try:
        v3.render_stories("a", [{"title": "t"}, {"title": "u"}])
    except Stop as e:
        assert e.args[0] == ["005", "006"]
