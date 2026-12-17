"""Scout signal maths, retention drop detection, platform adapters (SYNTHETIC inputs only)."""
import unittest

import numpy as np

from clipper.platforms import clip_platform_of, normalize_row, post_to_row
from clipper.platforms.kick import clip_to_post
from clipper.retention_fixer import find_drops
from clipper.scout import chat_spikes, find_spikes, merge_signals, signal_score


class Signals(unittest.TestCase):
    def test_loudness_spike_found_once(self):
        t = np.arange(0, 600, 0.5)
        db = np.full_like(t, -30.0)
        db[(t >= 300) & (t < 303)] = -12.0  # a 3 s scream, 18 dB over baseline
        sp = find_spikes(t, db)
        self.assertEqual(len(sp), 1)
        self.assertAlmostEqual(sp[0]["t"], 300.0)
        self.assertGreater(sp[0]["strength"], 15)

    def test_chat_spike_and_merge(self):
        rng = np.random.default_rng(1)
        msgs = list(rng.uniform(0, 600, 300)) + list(rng.uniform(305, 315, 120))  # burst after the moment
        cs = chat_spikes(msgs)
        self.assertTrue(any(300 <= c["t"] <= 315 for c in cs))
        merged = merge_signals([{"t": 300.0, "dur": 3, "strength": 18}], cs)
        top = max(merged, key=signal_score)
        self.assertAlmostEqual(top["t"], 300.0)
        self.assertIsNotNone(top["chat"])

    def test_retention_drop(self):
        t = np.arange(0, 15)
        r = np.array([100, 82, 78, 75, 58, 56, 54, 52, 50, 48, 47, 45, 44, 42, 40], float)
        d = find_drops(t, r)[0]
        self.assertEqual((d["start"], d["end"]), (3.0, 4.0))


class Platforms(unittest.TestCase):
    def test_url_routing(self):
        self.assertEqual(clip_platform_of("https://www.youtube.com/shorts/abcdefghijk"), "youtube")
        self.assertEqual(clip_platform_of("https://kick.com/xqc/clips/clip_01ABC"), "kick")
        self.assertEqual(clip_platform_of("https://www.tiktok.com/@a/video/1"), "tiktok")
        self.assertIsNone(clip_platform_of("https://kick.com/xqc"))

    def test_kick_clip_shapes(self):
        raw = {"id": "clip_01SYNTH", "title": "synthetic", "views": 1200, "likes": 5, "duration": 30,
               "created_at": "2026-11-20T10:00:00Z", "livestream_id": 1, "channel": {"slug": "xqc", "username": "xQc"}}
        p = clip_to_post(raw)
        self.assertEqual((p.platform, p.creator, p.views, p.url), ("kick", "xqc", 1200,
                                                                     "https://kick.com/xqc/clips/clip_01SYNTH"))
        apify_shape = {"type": "clip", "id": "clip_01SYNTH2", "slug": "xqc", "title": "t", "views": 9,
                       "durationSeconds": 30, "createdAt": "2026-11-20T10:00:00Z"}
        self.assertEqual(normalize_row(apify_shape).creator, "xqc")

    def test_post_row_roundtrip(self):
        p = clip_to_post({"id": "clip_01X", "views": 3, "created_at": "2026-11-20T10:00:00Z", "channel": {"slug": "a"}})
        q = normalize_row(post_to_row(p))
        self.assertEqual((q.key, q.views, q.posted_at), (p.key, p.views, p.posted_at))


if __name__ == "__main__":
    unittest.main()
