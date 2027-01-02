"""Archive source (all-time favourites from old streams) and the fresh/classic daily lanes.
Network parts are mocked with SYNTHETIC rows; nothing here is real data."""
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
import tempfile

from clipper import daily, radar
from clipper.platforms import Vod

NOW = datetime(2026, 11, 26, tzinfo=timezone.utc)


def clip(i, views, days_ago, offset=None, video_id=None):
    return {"title": f"synthetic clip {i}", "url": f"https://clips.twitch.tv/S{i}", "views": views,
            "offset": offset, "duration": 30.0, "video_id": video_id,
            "created_at": (NOW - timedelta(days=days_ago)).isoformat().replace("+00:00", "Z"), "exact": True}


class Archive(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def run_archive(self, streamers, sources_map, cfg_extra=None):
        cfg = {"streamers": list(streamers), "clips_per_day": 4, "judge_pad_s": 25,
               "archive": {"skip_most_viewed": 1, "max_candidates_per_streamer": 3, "min_age_days": 7, **(cfg_extra or {})}}
        env = {"TWITCH_CLIENT_ID": "x", "TWITCH_CLIENT_SECRET": "y", "YOUTUBE_API_KEY": "z"}
        with mock.patch.dict("os.environ", env), mock.patch.object(daily, "DATA_DIR", self.tmp), \
                mock.patch("clipper.platforms.stream_source", side_effect=lambda p: sources_map[p]), \
                mock.patch.object(daily, "utcnow", return_value=NOW):
            notes = []
            return daily.collect_archive_moments(cfg, {"moments_done": []}, streamers, notes), notes

    def test_twitch_all_time_clips_skip_recent_and_most_reposted(self):
        tw = mock.Mock()
        tw.archive_clips.return_value = [clip(1, 9_000_000, 900), clip(2, 2_000_000, 400), clip(3, 800_000, 300),
                                         clip(4, 500_000, 2), clip(5, 300_000, 200, offset=1200.0, video_id="777")]
        ms, notes = self.run_archive({"kai": {"display": "Kai", "channels": {"twitch": "kai"}}}, {"twitch": tw})
        urls = [m["clip_url"] for m in ms]
        self.assertNotIn("https://clips.twitch.tv/S1", urls)  # the single most-viewed classic is skipped
        self.assertNotIn("https://clips.twitch.tv/S4", urls)  # 2 days old = fresh, not a classic
        self.assertEqual(urls, ["https://clips.twitch.tv/S2", "https://clips.twitch.tv/S3", "https://clips.twitch.tv/S5"])
        vod_one = ms[2]
        self.assertEqual((vod_one["source_kind"], vod_one["vod_url"]), ("archive", "https://www.twitch.tv/videos/777"))
        self.assertIsNone(ms[0]["window"])  # VOD gone: the viewer clip itself will be the source
        self.assertTrue(ms[0]["source_date"].startswith("2025"))

    def test_old_youtube_stream_comment_votes_and_replays(self):
        vod = Vod("youtube", "OLDVOD00001", "synthetic old stream", "https://www.youtube.com/watch?v=OLDVOD00001",
                  NOW - timedelta(days=400), 4 * 3600.0)
        yt = mock.Mock()
        yt.archive_vods.return_value = [vod]
        yt.api.comments.return_value = [
            {"text": "1:02:03 bro really said that 💀", "likes": 900},
            {"text": "1:02:05 LMAOOO", "likes": 120},
            {"text": "2:30:00 the ending", "likes": 40},
            {"text": "0:05 first", "likes": 1}]
        hm = [{"start_time": i * 144.0, "end_time": (i + 1) * 144.0, "value": v}
              for i, v in enumerate([1.0, 0.9] + [0.2] * 23 + [0.95] + [0.2] * 74)]  # peak covers 1:00:00-1:02:24
        with mock.patch("clipper.radar.youtube_heatmap", return_value=hm):
            ms, notes = self.run_archive({"spd": {"display": "Speed", "channels": {"youtube": "@spd"}}}, {"youtube": yt})
        top = ms[0]
        self.assertEqual((top["source_kind"], top["timestamp"]), ("archive", "01:02:03.0"))
        self.assertEqual(top["fame"]["comment_likes"], 1020)
        self.assertIn("most_replayed", top["fame"])  # the comment group sits inside the replay peak
        self.assertTrue(any(m["timestamp"] == "02:30:00.0" for m in ms))
        self.assertTrue((self.tmp / "cache" / "archive_yt_spd.json").exists())  # 100-unit lookup is cached

    def test_timestamp_votes_take_the_earliest_liked_stamp(self):
        g = radar.timestamp_votes([{"t": 65.0, "likes": 10, "text": "a"}, {"t": 60.0, "likes": 300, "text": "b"},
                                   {"t": 62.0, "likes": 200, "text": "c"}, {"t": 900.0, "likes": 3, "text": "d"}])
        self.assertEqual((g[0]["t"], g[0]["n"], g[0]["likes"]), (60.0, 3, 510))


class Lanes(unittest.TestCase):
    def moments(self, n_fresh, n_classic):
        f = [{"streamer_key": f"s{i}", "source_kind": "crowd_clips", "clip_url": f"f{i}", "score": 20 - i} for i in range(n_fresh)]
        c = [{"streamer_key": "s0", "source_kind": "archive", "clip_url": f"c{i}", "score": 30 - i} for i in range(n_classic)]
        return f + c

    def test_one_classic_a_day_by_default(self):
        lanes = daily.plan_lanes(self.moments(6, 3), {"clips_per_day": 4, "spare_candidates": 0}, {"moments_done": []})
        self.assertEqual((lanes["fresh_target"], lanes["classic_target"]), (3, 1))
        self.assertTrue(all(m["source_kind"] != "archive" for m in lanes["fresh"]))  # high-scoring classics don't jump the fresh lane

    def test_no_classics_means_all_fresh(self):
        lanes = daily.plan_lanes(self.moments(6, 0), {"clips_per_day": 4}, {"moments_done": []})
        self.assertEqual((lanes["fresh_target"], lanes["classic_target"]), (4, 0))

    def test_quiet_day_is_filled_with_classics(self):
        """Only 1 fresh moment: 1 fresh + (1 classic slot + 2 unfilled fresh slots) classics are produced."""
        made = []

        def fake_produce(m, idx, day_dir, cfg, streamer):
            made.append(m["source_kind"])
            return {"folder": str(day_dir / f"{idx}"), "files": {}, "streamer": "x", "hook": None, "score": m["score"]}

        tmp = Path(tempfile.mkdtemp())
        cfg = {"streamers": [], "clips_per_day": 4, "sources": ["archive"], "include_live_moments": False}
        with mock.patch.object(daily, "ROOT", tmp), mock.patch.object(daily, "STATE", tmp / "state.json"), \
                mock.patch.object(daily, "load_config", side_effect=lambda n: cfg if n == "daily.json" else {}), \
                mock.patch.dict(daily.SOURCES, {"archive": lambda *a: self.moments(1, 5)}), \
                mock.patch.object(daily, "produce", side_effect=fake_produce):
            daily.run_daily(day="2026-11-26")
        self.assertEqual(made, ["crowd_clips", "archive", "archive", "archive"])


if __name__ == "__main__":
    unittest.main()
