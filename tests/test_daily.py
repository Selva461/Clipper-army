"""Daily autopilot wiring, end to end, with the network parts mocked.

A SYNTHETIC 'VOD' (test pattern + generated audio) stands in for a real stream; scout and the
VOD lookup are mocked to return one moment. Everything after that runs for real: section 'download'
(a copy), cut, YouTube + Instagram renders, QA, post pack, queue and state.
"""
import csv
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from clipper import daily
from clipper.platforms import Vod
from tests.test_media_pipeline import make_source


class DailyAutopilot(unittest.TestCase):
    def test_daily_produces_post_pack(self):
        tmp = Path(tempfile.mkdtemp())
        src = tmp / "vod.mp4"
        make_source(src)  # stream time == file time here (offset 0)
        vod = Vod("youtube", "SYNTHVOD", "synthetic vod", "https://www.youtube.com/watch?v=SYNTHVOD",
                  datetime(2026, 11, 25, tzinfo=timezone.utc), 40.0)
        moment = {"timestamp": "00:00:05.0", "stakes_t": "00:00:05.0", "payoff": "00:00:21.0",
                  "reaction": "00:00:23.0", "score": 8, "hook": "SYNTHETIC: he had one shot",
                  "streamer": "Synthetic", "stream_platform": "youtube", "beats_source": "llm"}

        def fake_download(url, out_stem, section=None, audio_only=False, max_height=1080):
            a, b = section
            out = Path(f"{out_stem}.mp4")
            import subprocess
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", str(src), "-t", str(b - a),
                            "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", str(out)], check=True)
            return out

        cfg = {"streamers": ["synthetic"], "clips_per_day": 1, "max_clips_per_vod": 1, "platforms": ["youtube", "instagram"],
               "lookback_hours": 30, "layout": "fit", "use_llm": False, "hashtags": ["clips"], "window_before_s": 4,
               "window_after_s": 4, "include_live_moments": False, "instagram_autopublish": False,
               "sources": ["vod_radar"]}
        streamers = {"synthetic": {"display": "Synthetic", "channels": {"youtube": "@synthetic"}}}
        with mock.patch.object(daily, "ROOT", tmp), mock.patch.object(daily, "STATE", tmp / "state.json"), \
                mock.patch.object(daily, "load_config", side_effect=lambda n: cfg if n == "daily.json" else streamers), \
                mock.patch("clipper.stream_finder.candidate_vods", return_value=[vod]), \
                mock.patch("clipper.scout.scan_vod", return_value=[moment]), \
                mock.patch("clipper.media.download", side_effect=fake_download), \
                mock.patch("clipper.render.make_captions", return_value=None):
            results = daily.run_daily(day="2026-11-26")
        self.assertEqual(len(results), 1)
        folder = Path(results[0]["folder"])
        for plat in ("youtube", "instagram"):
            self.assertTrue((folder / f"{plat}.mp4").exists())
            self.assertTrue(results[0]["files"][plat]["qa_passed"], results[0]["files"][plat])
        self.assertIn("title", results[0]["files"]["youtube"])
        self.assertIn("#clips", results[0]["files"]["instagram"]["caption"])
        self.assertIn("#synthetic", results[0]["files"]["instagram"]["caption"])
        self.assertTrue((tmp / "posts" / "2026-11-26" / "README.md").exists())
        rows = list(csv.DictReader((tmp / "posts" / "2026-11-26" / "queue.csv").open()))
        self.assertEqual({r["platform"] for r in rows}, {"youtube", "instagram"})
        shutil.rmtree(tmp, ignore_errors=True)

    def test_crowd_clips_become_judged_cuts(self):
        """Twitch viewer clips (mocked API) -> cluster -> audio-only window -> radar judge pins the
        reaction from the audio -> video window -> both renders. Network parts mocked."""
        tmp = Path(tempfile.mkdtemp())
        src = tmp / "vod.mp4"
        make_source(src)  # loud reaction at 23-25.5 s
        calls = []

        def fake_download(url, out_stem, section=None, audio_only=False, max_height=1080):
            calls.append((url, section, audio_only))
            a, b = section or (0, 40)
            out = Path(f"{out_stem}.{'m4a' if audio_only else 'mp4'}")
            import subprocess
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", str(src), "-t", str(b - a)]
                           + (["-vn", "-c:a", "aac"] if audio_only else ["-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac"])
                           + [str(out)], check=True)
            return out

        clips = [{"title": "HE REALLY DID THAT", "url": "https://clips.twitch.tv/A", "views": 40000, "offset": 6.0,
                  "duration": 20.0, "video_id": "123", "exact": True},
                 {"title": "no way", "url": "https://clips.twitch.tv/B", "views": 900, "offset": 9.0,
                  "duration": 15.0, "video_id": "123", "exact": True}]
        twitch = mock.Mock()
        twitch.top_clips.return_value = clips
        cfg = {"streamers": ["synthetic"], "clips_per_day": 1, "max_clips_per_vod": 1, "platforms": ["youtube", "instagram"],
               "lookback_hours": 30, "layout": "fit", "use_llm": False, "hashtags": [], "window_before_s": 4,
               "window_after_s": 4, "include_live_moments": False, "sources": ["crowd_clips"], "judge_pad_s": 6}
        streamers = {"synthetic": {"display": "Synthetic", "channels": {"twitch": "synthetic"}}}
        with mock.patch.object(daily, "ROOT", tmp), mock.patch.object(daily, "STATE", tmp / "state.json"), \
                mock.patch.object(daily, "load_config", side_effect=lambda n: cfg if n == "daily.json" else streamers), \
                mock.patch.dict("os.environ", {"TWITCH_CLIENT_ID": "x", "TWITCH_CLIENT_SECRET": "y"}), \
                mock.patch("clipper.platforms.stream_source", return_value=twitch), \
                mock.patch("clipper.scout.window_lines", return_value=[]), \
                mock.patch("clipper.media.download", side_effect=fake_download), \
                mock.patch("clipper.render.make_captions", return_value=None):
            results = daily.run_daily(day="2026-11-26")
        self.assertEqual(len(results), 1)
        r = results[0]
        self.assertEqual((r["source_kind"], r["fame"]["views"], r["fame"]["clips"]), ("crowd_clips", 40900, 2))
        self.assertEqual(r["stream_url"], "https://www.twitch.tv/videos/123")
        post = json.loads((Path(r["folder"]) / "post.json").read_text(encoding="utf-8"))
        self.assertEqual(post["timestamp"], "00:00:06.0")  # context starts where viewers started their clip (6.0 s)
        # the viewer's title becomes the on-screen context line: who + what + emoji
        # hook engine (upgrade): the viewer title, layered with the crowd's own view count, wins on score
        self.assertTrue(post["hook"].startswith("Synthetic: He really did that"))  # sentence case (Avles 30 Nov)
        self.assertIn("Synthetic: He really did that", [o["text"] for o in post["hook_options"]])
        # the test pattern has no webcam overlay, so whatever style was picked falls back to meme_box
        edl = json.loads((Path(r["folder"]) / "edl_youtube.json").read_text(encoding="utf-8"))
        self.assertEqual((post["style"], edl["layout"]), ("meme_box", "letterbox"))
        self.assertTrue(calls[0][2] and not calls[1][2])  # judged from audio only, then the video window
        for plat in ("youtube", "instagram"):
            self.assertTrue(r["files"][plat]["qa_passed"], r["files"][plat])
        self.assertIn("HE REALLY DID THAT", (Path(r["folder"]) / "post.md").read_text(encoding="utf-8"))
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()


def test_crowd_clips_look_48h_back_and_keep_small_clips(monkeypatch):
    """Viewer clips: a 48 h window (look-back can widen it further) and a 20-view floor."""
    from clipper import daily
    seen = []

    class Src:
        def top_clips(self, handle, hours):
            seen.append(hours)
            return [{"id": "a", "views": 25, "t": 100.0}]
    monkeypatch.setattr("clipper.platforms.stream_source", lambda plat: Src())
    monkeypatch.setattr("clipper.stream_finder.channels_of", lambda s: {"twitch": "x"})
    monkeypatch.setattr("clipper.stream_finder.KEYS_NEEDED", {"twitch": []})
    monkeypatch.setattr("clipper.radar.cluster_clips", lambda clips: [{"views": 25, "clips": clips}])
    monkeypatch.setattr(daily, "clip_moment", lambda cl, *a: {"views": cl["views"]})
    cfg = {"streamers": ["x"], "lookback_hours": 30, "crowd_lookback_hours": 48, "min_crowd_views": 20,
           "clips_per_day": 15, "allocation": "merit"}
    assert daily.collect_crowd_moments(cfg, {}, {"x": {}}, []) == [{"views": 25}]
    daily.collect_crowd_moments({**cfg, "lookback_hours": 78}, {}, {"x": {}}, [])
    assert seen == [48, 78]


def test_most_replayed_reads_long_streams_up_to_3_days_old(monkeypatch):
    from clipper import daily
    asked = []
    monkeypatch.setattr("clipper.stream_finder.channels_of", lambda s: {"youtube": "@x"})
    monkeypatch.setattr("clipper.stream_finder.candidate_vods",
                        lambda s, at, hours, plat, notes: asked.append(hours) or [mock.Mock(url=f"u{i}") for i in range(5)])
    monkeypatch.setattr("clipper.radar.youtube_heatmap", lambda url: None)
    notes = []
    daily.collect_replay_moments({"streamers": ["x"], "lookback_hours": 30, "replay_lookback_hours": 78,
                                  "replay_max_vods": 3}, {}, {"x": {}}, notes)
    assert asked == [78] and len(notes) == 3
