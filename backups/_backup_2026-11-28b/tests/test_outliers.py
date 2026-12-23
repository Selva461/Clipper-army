"""Part 1 math checks.

SYNTHETIC FIXTURES: the rows below are shaped like real Apify output (field names from the
actor pages) but the numbers are made up to make the arithmetic easy to verify by hand.
They are not real posts and never leave this test file.
"""
import unittest
from datetime import datetime, timezone

from clipper.outlier_finder import baselines_from_input, normalize, score_posts, to_posts, to_rows

NOW = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)


def tt(post_id, creator, views, hours_ago):
    ts = NOW.timestamp() - hours_ago * 3600
    return {"id": post_id, "webVideoUrl": f"https://www.tiktok.com/@{creator}/video/{post_id}",
            "authorMeta": {"name": creator}, "playCount": views, "diggCount": 1, "commentCount": 1,
            "shareCount": 1, "createTime": ts, "text": "synthetic gta 6 test"}


class OutlierMath(unittest.TestCase):
    def test_normalize_tiktok_and_instagram_shapes(self):
        p = normalize(tt("1", "SynthA", 1000, 10))
        self.assertEqual((p.platform, p.creator, p.views), ("tiktok", "syntha", 1000))
        ig = normalize({"shortCode": "ABC", "ownerUsername": "SynthB", "videoPlayCount": 500,
                        "videoViewCount": 300, "likesCount": -1, "commentsCount": 2,
                        "timestamp": "2026-11-26T10:00:00.000Z", "caption": "x"})
        self.assertEqual((ig.platform, ig.views, ig.likes, ig.views_field), ("instagram", 500, None, "videoPlayCount"))
        self.assertEqual(ig.url, "https://www.instagram.com/reel/ABC/")
        flat = normalize({"authorMeta.name": "c", "playCount": "1,200", "createTimeISO": "2026-11-25T12:00:00.000Z",
                          "webVideoUrl": "https://www.tiktok.com/@c/video/9"})  # CSV export shape
        self.assertEqual((flat.creator, flat.views), ("c", 1200))

    def test_pph_outlier_and_crazy_flag(self):
        # creator A: three baseline posts at 100 PPH, one clip at 1000 PPH -> 10x CRAZY
        raw = [tt("b1", "a", 4800, 48), tt("b2", "a", 2400, 24), tt("b3", "a", 7200, 72), tt("x", "a", 10000, 10)]
        posts, _ = to_posts(raw)
        rows = to_rows(score_posts(posts, baselines_from_input(posts), NOW), "median")
        top = rows[0]
        self.assertEqual(top["url"].split("/")[-1], "x")
        self.assertEqual(top["plays_per_hour"], 1000.0)
        self.assertEqual(top["creator_baseline_pph"], 100.0)  # leave-one-out: clip not in its own baseline
        self.assertEqual(top["outlier_score"], 10.0)
        self.assertEqual(top["flag"], "CRAZY OUTLIER")

    def test_exactly_5x_is_not_crazy(self):
        raw = [tt("b1", "a", 2400, 24), tt("b2", "a", 2400, 24), tt("x", "a", 6000, 12)]  # 500 vs 100 PPH
        posts, _ = to_posts(raw)
        rows = to_rows(score_posts(posts, baselines_from_input(posts), NOW), "median")
        x = next(r for r in rows if r["url"].endswith("/x"))
        self.assertEqual(x["outlier_score"], 5.0)
        self.assertEqual(x["flag"], "")

    def test_median_vs_mean_baseline(self):
        # one viral baseline post inflates the mean, not the median
        raw = [tt("b1", "a", 2400, 24), tt("b2", "a", 2400, 24), tt("b3", "a", 240000, 24), tt("x", "a", 12000, 12)]
        posts, _ = to_posts(raw)
        med = {r["url"][-1]: r for r in to_rows(score_posts(posts, baselines_from_input(posts), NOW, method="median"), "median")}
        avg = {r["url"][-1]: r for r in to_rows(score_posts(posts, baselines_from_input(posts), NOW, method="mean"), "mean")}
        self.assertEqual(med["x"]["outlier_score"], 10.0)            # 1000 / 100
        self.assertAlmostEqual(avg["x"]["outlier_score"], 0.29, 2)   # 1000 / 3400
        self.assertEqual(med["x"]["flag"], "CRAZY OUTLIER")
        self.assertEqual(avg["x"]["flag"], "")

    def test_sorted_and_notes(self):
        raw = [tt("b1", "a", 100, 100), tt("x", "a", 5000, 2), tt("solo", "b", 999, 30)]
        posts, _ = to_posts(raw)
        rows = to_rows(score_posts(posts, baselines_from_input(posts), NOW), "median")
        scores = [r["outlier_score"] for r in rows if r["outlier_score"] is not None]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertIsNone(rows[-1]["outlier_score"])  # creator with no other posts sorts last
        self.assertIn("no baseline posts", rows[-1]["notes"])
        x = next(r for r in rows if r["url"].endswith("/x"))
        self.assertIn("young", x["notes"])


if __name__ == "__main__":
    unittest.main()
