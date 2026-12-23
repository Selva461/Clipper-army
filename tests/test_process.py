"""The new process: finders side by side under a time limit, one shared score, lessons feed the weights."""
import time

from clipper import daily, lessons


def test_finders_run_side_by_side_and_a_slow_one_is_left_behind():
    notes = []
    t0 = time.time()
    got = daily.run_sources({"fast": lambda: [{"a": 1}], "slow": lambda: time.sleep(5) or [{"b": 1}],
                             "broken": lambda: 1 / 0}, {"source_time_limit_min": 0.02}, notes)
    assert got == [{"a": 1}] and time.time() - t0 < 3
    assert any("slow: out of time" in n for n in notes) and any("broken: ZeroDivisionError" in n for n in notes)


def test_shared_score_crowd_beats_chat_beats_loudness(tmp_path, monkeypatch):
    monkeypatch.setattr(daily, "WEIGHTS", tmp_path / "w.json")
    ms = [{"source_kind": "crowd_clips", "merit": 1.0},
          {"source_kind": "vod_radar", "merit": 1.0, "radar": {"parts": {"chat_velocity": 2, "loudness": 3}}},
          {"source_kind": "vod_radar", "merit": 1.0, "radar": {"parts": {"loudness": 3}}}]
    daily.add_shared_score(ms, {})
    assert [m["merit"] for m in ms] == [1.0, 0.8, 0.6]
    (tmp_path / "w.json").write_text('{"crowd_clips": 1.5}')
    m = {"source_kind": "crowd_clips", "merit": 1.0}
    daily.add_shared_score([m], {})
    assert m["merit"] == 1.5


def test_lessons_turn_finder_results_into_weights():
    out = {"instagram": {"features": [{"feature": "found by crowd_clips", "lift": 1.4, "label": "SUPPORTED"},
                                      {"feature": "found by vod_radar", "lift": 0.2, "label": "REFUTED"},
                                      {"feature": "found by archive", "lift": 3.0, "label": "HUNCH"}]},
           "passages": []}
    assert lessons.finder_weights(out) == {}  # frozen: under 100 clips
    out["instagram"]["clips"] = 120
    for t in out["instagram"]["features"]:
        t["n"] = 30
    assert lessons.finder_weights(out) == {"crowd_clips": 1.4, "vod_radar": 0.5}
    out["instagram"]["features"][0]["n"] = 29
    assert lessons.finder_weights(out) == {"vod_radar": 0.5}


def test_instagram_winners_rerun_with_a_new_first_line(tmp_path, monkeypatch):
    import csv
    import json
    from unittest import mock
    monkeypatch.setattr(lessons, "ROOT", tmp_path)
    monkeypatch.setattr("clipper.common.load_config", lambda name: {"rerun_min_followers": 200})
    clip = tmp_path / "posts" / "2026-11-01" / "01_kai"
    clip.mkdir(parents=True)
    (clip / "post.json").write_text(json.dumps({"hook_options": [{"text": "a"}, {"text": "b"}]}))
    row = {"folder": str(clip), "platform": "instagram", "posted_at": "2026-11-01T10:00:00+00:00", "qa_passed": "True"}
    assert "start at 200" in lessons.rerun_winners([("instagram", 5.0, row)], followers=lambda: 50)[0]
    with mock.patch("clipper.hooks.run") as hr:
        lessons.rerun_winners([("instagram", 5.0, row)], followers=lambda: 250)
    assert hr.call_args.args[0].platform == "instagram" and hr.call_args.args[0].use == 2
    q = next((tmp_path / "posts").glob("*-rerun/queue.csv"))
    r = list(csv.DictReader(q.open()))
    assert [(x["platform"], x["video"], x["status"]) for x in r] == [("instagram", "instagram_hook2.mp4", "ready")]
    monkeypatch.setattr("clipper.common.load_config", lambda name: {"rerun_min_followers": 0})
    assert "off" in lessons.rerun_winners([("instagram", 5.0, row)], followers=lambda: 10**6)[0]
