import json
import tempfile
import unittest
from pathlib import Path

import fastcraft
from storycraft import rules

FIX = Path(__file__).parent / "fixtures"
SCRIPT = (FIX / "gary_after.txt").read_text(encoding="utf-8")
PLAN = json.loads((FIX / "gary_after_plan.json").read_text(encoding="utf-8"))
HOST = {"name": "Maya", "take": "warm"}


def story(script=SCRIPT, **kw):
    return {**PLAN, "script": script, "verdict": "Verdict: fair.", **kw}


def judged(ids, score):
    return json.dumps({"stories": [{"id": i, "scores": {k: {"score": score, "why": "x"} for k in rules.SHEET},
                                    "weakest_fix": "Sharper hook."} for i in ids]})


class FakeAI:
    """Answers each prompt kind in turn and counts calls."""

    def __init__(self, *replies):
        self.replies, self.prompts, self.budgets = list(replies), [], []

    def __call__(self, prompt, max_tokens):
        self.prompts.append(prompt)
        self.budgets.append(max_tokens)
        return self.replies.pop(0)


class WriteBatch(unittest.TestCase):
    def test_three_good_stories_take_one_write_each_and_one_judge(self):
        one = json.dumps({"stories": [story()]})
        ai = FakeAI(one, one, one, judged([1, 2, 3], 2))
        got = fastcraft.write_batch("Plot Twist Daily", ["a", "b", "c"], ai, HOST)
        self.assertEqual(len(got), 3)
        self.assertEqual(len(ai.prompts), 4)
        self.assertTrue(all(d.report.verdict == "PASS" for d in got))

    def test_failures_are_rewritten_together_in_one_call(self):
        one = json.dumps({"stories": [story()]})
        ai = FakeAI(one, one,
                    json.dumps({"stories": [json.loads(judged([1], 2))["stories"][0],
                                            json.loads(judged([2], 0))["stories"][0] | {"id": 2}]}),
                    json.dumps({"stories": [{"id": 1, "script": SCRIPT}]}), judged([1], 2))
        got = fastcraft.write_batch("x", ["a", "b"], ai, HOST)
        self.assertEqual(len(ai.prompts), 5)
        self.assertIn("=== STORY 1 ===", ai.prompts[3])
        self.assertNotIn("=== STORY 2 ===", ai.prompts[3])
        self.assertEqual(len(got), 2)

    def test_story_the_judge_skipped_is_held(self):
        one = json.dumps({"stories": [story()]})
        ai = FakeAI(one, one, judged([1], 2), json.dumps({"stories": []}), judged([], 2))
        got = fastcraft.write_batch("x", ["a", "b"], ai, HOST)
        self.assertEqual(len(got), 1)

    def test_malformed_story_is_dropped_without_a_judge_call(self):
        bad = dict(story(), beats=[{"text": "x", "join": "and then", "kind": "setup"}])
        ai = FakeAI(json.dumps({"stories": [bad]}), json.dumps({"stories": [story(verdict="no prefix")]}))
        self.assertEqual(fastcraft.write_batch("x", ["a", "b"], ai, HOST), [])
        self.assertEqual(len(ai.prompts), 2)

    def test_every_call_fits_groq_free_8000_tokens_a_minute(self):
        one = json.dumps({"stories": [story()]})
        ai = FakeAI(one, one, one, judged([1, 2, 3], 0), json.dumps({"stories": []}), json.dumps({"stories": []}),
                    judged([1, 2, 3], 0))
        fastcraft.write_batch("Plot Twist Daily", ["a", "b", "c"], ai, HOST)
        for prompt, budget in zip(ai.prompts, ai.budgets):
            self.assertLess(len(prompt) / 3.5 + budget, 8000)  # ~3.5-4 characters per token in English

    def test_reworded_title_line_is_put_back(self):
        loose = "Gary Blocked My Driveway\n" + "\n".join(SCRIPT.splitlines()[1:])
        ai = FakeAI(json.dumps({"stories": [story(script=loose)]}), judged([1], 2))
        got = fastcraft.write_batch("x", ["a"], ai, HOST)
        self.assertEqual(got[0].script.splitlines()[0], PLAN["title"])


class Items(unittest.TestCase):
    def test_cut_off_reply_keeps_complete_stories(self):
        full = json.dumps({"stories": [{"id": 1, "script": "a"}, {"id": 2, "script": "b"}]})
        self.assertEqual([e["id"] for e in fastcraft.items(full[:full.rfind("{") + 12])], [1])

    def test_fenced_bare_object_counts_as_one(self):
        self.assertEqual(fastcraft.items('Here:\n```json\n{"title": "t", "script": "s"}\n```'),
                         [{"title": "t", "script": "s"}])

    def test_no_json_gives_nothing(self):
        self.assertEqual(fastcraft.items("Sorry, I can't."), [])


class Pace(unittest.TestCase):
    def test_pace_is_clamped(self):
        self.assertEqual(fastcraft.pace("w " * 100), fastcraft.PACE_WPM[0])
        self.assertEqual(fastcraft.pace("w " * 5000), fastcraft.PACE_WPM[1])

    def test_word_range_fits_the_target_at_both_paces(self):
        lo, hi = fastcraft.word_range()
        self.assertGreaterEqual(lo / fastcraft.PACE_WPM[0] * 60, rules.TARGET_SECONDS[0])
        self.assertLessEqual(hi / fastcraft.PACE_WPM[1] * 60, rules.TARGET_SECONDS[1])


class Bank(unittest.TestCase):
    def test_take_returns_oldest_then_empties(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, fastcraft.BANK = fastcraft.BANK, Path(tmp)
            try:
                fastcraft.put("a", {"title": "one"})
                fastcraft.put("a", {"title": "two"})
                self.assertEqual(fastcraft.take("a")["title"], "one")
                self.assertEqual(fastcraft.take("a")["title"], "two")
                self.assertIsNone(fastcraft.take("a"))
            finally:
                fastcraft.BANK = old


if __name__ == "__main__":
    unittest.main()
