"""Proven: at most max_new_vods new long streams per run; Shorts that hit the limit come back next run."""
from types import SimpleNamespace
from unittest import mock

import numpy as np
import pytest

from clipper import proven


def _vod(i):
    return SimpleNamespace(platform="kick", vod_id=f"v{i}", url=f"u{i}", title="t", duration_s=3600, started_at=None)


def test_only_n_new_streams_cached_ones_are_free(tmp_path, monkeypatch):
    monkeypatch.setattr(proven, "CACHE", tmp_path)
    np.save(tmp_path / "kick_v0.npy", np.zeros(4))  # already fingerprinted earlier
    proven._VOD_FAILED.clear()
    monkeypatch.setattr(proven, "_NEW_LEFT", [2])
    with mock.patch("clipper.media.download", return_value=str(tmp_path / "a.m4a")), \
         mock.patch.object(proven.fp, "of_stream", return_value=np.zeros(4)) as fps:
        proven.vod_bits(_vod(0), tmp_path)
        proven.vod_bits(_vod(1), tmp_path)
        proven.vod_bits(_vod(2), tmp_path)
        with pytest.raises(proven.NewVodLimit):
            proven.vod_bits(_vod(3), tmp_path)
        assert fps.call_count == 2


def test_short_that_hit_the_limit_is_not_marked_done(tmp_path, monkeypatch):
    shorts = [SimpleNamespace(post_id=f"s{i}", url=f"y{i}", views=v, posted_at=None, caption="c")
              for i, v in enumerate((9_000_000, 5_000_000, 1_000_000))]
    vods = {"s0": [_vod(10)], "s1": [_vod(11)], "s2": [_vod(12)]}
    seen = []

    def bits(v, work, max_h=None):
        seen.append(v.vod_id)
        with proven._GUARD:  # the real budget check, without downloading
            if proven._NEW_LEFT[0] <= 0:
                raise proven.NewVodLimit("limit")
            proven._NEW_LEFT[0] -= 1
        return np.zeros(4)
    monkeypatch.setattr(proven, "top_shorts", lambda *a: list(shorts))
    monkeypatch.setattr(proven, "vod_bits", bits)
    monkeypatch.setattr(proven, "match_short", lambda *a: None)
    monkeypatch.setattr(proven, "DATA_DIR", tmp_path)
    monkeypatch.setattr(proven, "_NEW_LEFT", [None])
    monkeypatch.setattr(proven.fp, "of_file", lambda a: np.zeros(4))
    monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    state = {}
    order = iter([vods["s0"], vods["s1"], vods["s2"]])
    with mock.patch("clipper.media.download", return_value=str(tmp_path / "s.m4a")), \
         mock.patch("clipper.platforms.youtube.YouTubeAPI"), \
         mock.patch("clipper.stream_finder.candidate_vods", side_effect=lambda *a: next(order)):
        proven.collect_proven_moments({"streamers": ["kai"], "workers": 1, "proven": {"max_new_vods": 2}},
                                      state, {"kai": {"display": "Kai"}}, [])
    assert seen == ["v10", "v11", "v12"]  # biggest Shorts got the 2 new-stream slots
    assert state["shorts_done"] == ["s0", "s1"]  # s2 is tried again next run


def _dry(tmp_path, monkeypatch, n_fresh):
    from clipper import daily
    calls = []
    moment = lambda i: {"streamer": "Kai", "streamer_key": "kai", "source_kind": "crowd", "score": 5.0,  # noqa: E731
                        "views": 1000, "timestamp": "00:01:00", "vod_id": f"v{i}", "t": 60.0 + i * 300}
    monkeypatch.setattr(daily, "SOURCES", {
        "crowd_clips": lambda *a: [moment(i) for i in range(n_fresh)],
        "proven": lambda *a: calls.append("proven") or []})
    cfg = {"streamers": ["kai"], "clips_per_day": 3, "sources": ["crowd_clips"], "use_llm": False, "styles": False,
           "lookback_fallback_hours": [], "archive": {"enabled": False}}
    monkeypatch.setattr(daily, "DATA_DIR", tmp_path)
    monkeypatch.setattr(daily, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(daily, "load_config", lambda n: dict(cfg) if n == "daily.json" else {"kai": {"display": "Kai"}})
    daily.run_daily(dry_run=True, day="2026-11-30")
    return calls


def test_famous_shorts_only_when_the_day_is_short(tmp_path, monkeypatch):
    assert _dry(tmp_path, monkeypatch, n_fresh=5) == []           # enough normal clips: no long-stream work
    assert _dry(tmp_path, monkeypatch, n_fresh=1) == ["proven"]   # short: famous Shorts fill the day


def test_out_of_time_shorts_wait_for_the_next_run(tmp_path, monkeypatch):
    shorts = [SimpleNamespace(post_id="s0", url="y0", views=9, posted_at=None, caption="c")]
    monkeypatch.setattr(proven, "top_shorts", lambda *a: list(shorts))
    monkeypatch.setattr(proven, "DATA_DIR", tmp_path)
    monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    state, notes = {}, []
    with mock.patch("clipper.media.download") as dl, mock.patch("clipper.platforms.youtube.YouTubeAPI"):
        proven.collect_proven_moments({"streamers": ["kai"], "workers": 1, "proven": {"time_limit_min": -1}},
                                      state, {"kai": {"display": "Kai"}}, notes)
    assert dl.call_count == 0 and state["shorts_done"] == []
    assert any("time limit" in n for n in notes)
