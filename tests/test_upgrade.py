"""Upgrade 28 Nov: angle layer, bleep, length cap, lint, caption fixes, visual dedupe, lessons labels."""
import unittest

from clipper import bleep, lengthcap, lessons, lint, overlays, vhash
from clipper.captions import apply_fixes


class Upgrade(unittest.TestCase):
    def test_angle_from_facts_only(self):
        self.assertIsNone(overlays.auto_angle({"fame": {"clips": 37}}))  # no clip counts on screen (Avles 30 Nov)
        self.assertEqual(overlays.auto_angle({"angle": "He bet his car on this"}), "He bet his car on this")
        self.assertIsNone(overlays.auto_angle({"fame": {}}))
        self.assertIn("2021", overlays.auto_angle({"source_kind": "archive", "source_date": "2021-05-01",
                                                   "streamer": "IShowSpeed", "fame": {"clips": 5}}))

    def test_chat_lines_mask_and_drop(self):
        out = overlays.chat_lines({"chat_said": [["LMAOOO", 40], ["W SPEED", 22], ["nigger", 9], ["retard", 3]]})
        self.assertEqual(out[0], "LMAOOO  x40")
        self.assertEqual(len(out), 3)
        self.assertTrue(out[2].startswith("r*"))

    def test_bleep_spans(self):
        ev = [{"words": [{"start": 1.0, "end": 1.3, "text": "you"}, {"start": 1.3, "end": 1.6, "text": "retard"}]}]
        frag, n = bleep.bleep_graph(ev, 10.0, "[ac]", "[ab]")
        self.assertEqual(n, 1)
        self.assertIn("between(t,1.220,1.680)", frag)
        self.assertEqual(bleep.bleep_graph([{"words": [{"start": 0, "end": 1, "text": "hi"}]}], 5, "[a]", "[b]"), ("", 0))

    def test_length_cap_keeps_the_story(self):
        edl = {"segments": [{"src_in": 0, "src_out": 70}, {"src_in": 60, "src_out": 66, "speed": 0.5, "replay": True}],
               "beats": [{"role": "stakes", "t": 5}, {"role": "reaction", "t": 60}]}
        notes = lengthcap.cap(edl, 59)
        self.assertEqual(len(edl["segments"]), 1)
        self.assertGreaterEqual(edl["segments"][0]["src_in"], 4.6)
        self.assertLessEqual(edl["segments"][0]["src_in"], 4.8)
        self.assertGreaterEqual(edl["segments"][0]["src_out"], 61.5)
        self.assertTrue(notes)

    def test_lint(self):
        post = {"streamer": "IShowSpeed", "source_kind": "archive", "angle": None,
                "files": {"instagram": {"caption": "Speed live right now #a #b #c #d #e #f", "qa_passed": True},
                          "youtube": {"title": "IShowSpeed loses it", "description": "credit IShowSpeed", "qa_passed": True}}}
        e, w = lint.check(post, "instagram")
        self.assertTrue(any("old clip" in x for x in e))
        self.assertTrue(any("hashtags" in x for x in e))
        e, w = lint.check(post, "youtube")
        self.assertEqual(e, [])
        self.assertTrue(any("angle" in x for x in w))

    def test_caption_fixes(self):
        tx = {"words": [{"start": 0, "end": .2, "text": "kai"}, {"start": .2, "end": .5, "text": "sennat,"},
                        {"start": .5, "end": .7, "text": "Chad"}], "lines": [{"start": 0, "end": 1, "text": "kai sennat, Chad"}]}
        out = apply_fixes(tx)
        self.assertEqual([w["text"] for w in out["words"]], ["Kai Cenat,", "chat"])
        self.assertEqual(out["lines"][0]["text"], "Kai Cenat, chat")

    def test_vhash_similarity(self):
        import random
        random.seed(1)
        a = [random.getrandbits(64) for _ in range(20)]
        b = [x ^ 0b101 for x in a[5:15]]  # same pictures, re-encoded, shifted
        share, ov = vhash.similarity(a, b)
        self.assertGreaterEqual(share, 0.99)
        self.assertEqual(ov, 10)
        self.assertIsNone(vhash.check_and_add(a, "x", "first"))
        self.assertEqual(vhash.check_and_add(b, "x", "second")["label"], "first")
        self.assertTrue(vhash.is_static([7] * 10))

    def test_lessons_labels(self):
        self.assertEqual(lessons.label(10, 1.5, 0.8), "PROVEN")
        self.assertEqual(lessons.label(3, 3.0, 1.0), "HUNCH")
        self.assertEqual(lessons.label(7, 0.6, 0.2), "REFUTED")
        self.assertAlmostEqual(lessons.score("instagram", {"shares": 30, "reach": 10000}), 3.0)
