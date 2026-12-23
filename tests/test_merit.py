"""Merit allocation: no per-streamer cap, a minimum each, every good moment made (clips_per_day is a floor)."""
import os

from clipper import daily

ST = {"moments_done": []}


def crowd(who, views, i):
    return {"streamer": who, "streamer_key": who, "source_kind": "crowd_clips", "clip_url": f"{who}-{i}",
            "timestamp": f"0:{i:02d}:00", "fame": {"views": views}, "score": 1}


def day():
    # speed: 8 big moments + 2 ordinary; kai: 6 moments; xqc: 4 flat ones
    ms = [crowd("speed", 10000, i) for i in range(8)] + [crowd("speed", 1000, i) for i in range(8, 10)]
    ms += [crowd("kai", v, i) for i, v in enumerate([3000, 2500, 2000, 2000, 400, 300])]
    ms += [crowd("xqc", v, i) for i, v in enumerate([900, 800, 700, 100])]
    return ms


CFG = {"clips_per_day": 15, "spare_candidates": 0, "allocation": "merit", "archive": {"enabled": False}}


def test_merit_is_relative_to_the_streamers_normal():
    ms = [crowd("a", 100, 0), crowd("a", 300, 1), crowd("a", 100, 2)]
    daily.add_merit(ms)
    assert [m["merit"] for m in ms] == [1.0, 3.0, 1.0]


def test_strong_streamer_gets_all_its_good_clips_and_others_keep_a_minimum():
    got = daily.pick_moments(day(), CFG, ST)
    per = {}
    for m in got:
        per[m["streamer"]] = per.get(m["streamer"], 0) + 1
    assert per["speed"] >= 8          # no cap of 3
    assert per["kai"] >= 2 and per["xqc"] >= 2


def test_weak_moments_never_fill():
    got = daily.pick_moments(day(), CFG, ST)
    assert all(m["merit"] >= 0.5 for m in got)
    assert not any(m["streamer"] == "xqc" and m["fame"]["views"] == 100 for m in got)


def test_good_clips_go_past_clips_per_day():
    cfg = {**CFG, "clips_per_day": 5}
    lanes = daily.plan_lanes(day(), cfg, ST)
    good = [m for m in lanes["fresh"] if m["tier"] != "fill"]
    assert len(good) > 5 and lanes["fresh_target"] == len(good) == lanes["day_max"]


def test_hard_ceiling():
    lanes = daily.plan_lanes(day(), {**CFG, "clips_per_day": 5, "max_clips_per_day_hard": 7}, ST)
    assert lanes["fresh_target"] == 7 and len(lanes["fresh"]) <= 7


def test_cap_mode_unchanged_by_default():
    os.environ.pop("CLIPPER_ALLOCATION", None)
    got = daily.pick_moments(day(), {"clips_per_day": 15, "max_clips_per_streamer": 3, "spare_candidates": 0}, ST)
    assert max(sum(1 for m in got if m["streamer"] == w) for w in ("speed", "kai", "xqc")) <= 3
    assert all("tier" not in m for m in got)


def arch(who, i):
    return {"streamer": who, "streamer_key": who, "source_kind": "archive", "clip_url": f"a-{who}-{i}",
            "timestamp": None, "score": 16.0}


def test_classics_take_turns_between_streamers():
    ms = [arch("xqc", i) for i in range(9)] + [arch("speed", i) for i in range(5)] + [arch("kai", i) for i in range(4)]
    lanes = daily.plan_lanes(ms, {**CFG, "archive": {"enabled": True, "fill_when_quiet": True}}, ST)
    names = [m["streamer"] for m in lanes["classics"]]
    assert names[:3] == ["xqc", "speed", "kai"] and names[3:6] == ["xqc", "speed", "kai"]
    assert names.count("xqc") <= 5


def test_look_back_until_enough_fresh(monkeypatch):
    calls = []

    def crowd_src(cfg, state, streamers, notes):
        calls.append(cfg["lookback_hours"])
        return [crowd("speed", 1000, 40 + i + len(calls) * 5) for i in range(3)]
    monkeypatch.setitem(daily.SOURCES, "crowd_clips", crowd_src)
    cfg = {**CFG, "clips_per_day": 5, "lookback_hours": 30, "min_per_streamer": 2}
    ms = [crowd("kai", 500, 1)]
    lanes = daily.plan_lanes(ms, cfg, ST)
    ms2, lanes2 = daily.look_back(ms, lanes, cfg, ST, {}, [], ["crowd_clips"])
    assert calls == [54, 78] and len(lanes2["fresh"]) == 7
    calls.clear()
    daily.look_back(ms2, lanes2, cfg, ST, {}, [], ["crowd_clips"])
    assert calls == []  # enough already: no extra lookups


def test_kai_bonus_for_amp_crew():
    ms = [{**crew_m, "crowd_titles": t} for crew_m, t in
          [(crowd("fanum", 1000, 1), ["Fanum and Kai fight"]), (crowd("fanum", 1000, 2), ["Fanum alone"])]]
    daily.add_merit(ms)
    daily.kai_bonus(ms, {"kai_bonus": {"crew": ["fanum"], "x": 1.25}})
    assert ms[0]["merit"] == 1.25 and ms[1]["merit"] == 1.0
