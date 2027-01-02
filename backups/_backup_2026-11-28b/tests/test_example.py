"""The IShowSpeed 98% save example, end to end, offline. Uses only the user-supplied timestamps."""
import unittest

from clipper import example


class IShowSpeedExample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.run()

    def test_part2_window(self):
        st = self.r["stream"]
        self.assertEqual((st["timestamp"], st["window"]["start"], st["window"]["end"]),
                         ("03:28:08.0", "03:27:38.0", "03:28:38.0"))
        self.assertIsNone(st["stream_url"])  # not invented offline

    def test_part3_beats_and_hook_check(self):
        dna = self.r["dna"]
        self.assertEqual([b["clip_t"] for b in dna["beats"]], [3.5, 5.5, 9.0, 13.5])
        hook = dna["rule_checks"][0]
        self.assertFalse(hook["pass"])
        self.assertIn("2.0s late", hook["detail"])

    def test_part4_cut_plan(self):
        seg = self.r["edl"]["segments"][0]
        self.assertAlmostEqual(seg["src_in"], 12490.5)  # 03:28:10.5 -> stakes at 1.0 s
        self.assertAlmostEqual(self.r["edl"]["segments"][-1]["src_out"], 12504.0)  # reaction + 2.5 s default

    def test_part5_retention(self):
        p = self.r["plan"]
        self.assertEqual(p["trim"], 2.0)
        self.assertEqual(p["key_beat"]["label"], "overwrite warning framed for phone")
        self.assertTrue(p["hook_check"]["pass"])


if __name__ == "__main__":
    unittest.main()
