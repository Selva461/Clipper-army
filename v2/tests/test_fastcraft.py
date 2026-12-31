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


def written(script=SCRIPT, verdict="Verdict: fair.", **plan):
    """A writer reply in the prompted two-part shape: plan JSON, then the plain-text script."""
    return json.dumps({**PLAN, "verdict": verdict, **plan}) + "\n=== SCRIPT ===\n" + script


def rewritten(*scripts):
    return "".join(f"=== STORY {i} ===\n{s}\n" for i, s in enumerate(scripts, 1))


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
        one = written()
        ai = FakeAI(one, one, one, judged([1, 2, 3], 2))
        got = fastcraft.write_batch("Plot Twist Daily", ["a", "b", "c"], ai, HOST)
        self.assertEqual(len(got), 3)
        self.assertEqual(len(ai.prompts), 4)
        self.assertTrue(all(d.report.verdict == "PASS" for d in got))

    def test_failures_are_rewritten_together_in_one_call(self):
        one = written()
        ai = FakeAI(one, one,
                    json.dumps({"stories": [json.loads(judged([1], 2))["stories"][0],
                                            json.loads(judged([2], 0))["stories"][0] | {"id": 2}]}),
                    rewritten(SCRIPT), judged([1], 2))
        got = fastcraft.write_batch("x", ["a", "b"], ai, HOST)
        self.assertEqual(len(ai.prompts), 5)
        self.assertIn("=== STORY 1 ===\nPROBLEMS", ai.prompts[3])
        self.assertNotIn("=== STORY 2 ===\nPROBLEMS", ai.prompts[3])
        self.assertEqual(len(got), 2)

    def test_story_the_judge_skipped_is_held(self):
        one = written()
        ai = FakeAI(one, one, judged([1], 2), "", judged([], 2), "", judged([], 2))
        got = fastcraft.write_batch("x", ["a", "b"], ai, HOST)
        self.assertEqual(len(got), 1)

    def test_malformed_story_is_dropped_without_a_judge_call(self):
        bad = written(beats=[{"text": "x", "join": "and then", "kind": "setup"}])
        ai = FakeAI(bad, written(verdict="no prefix"))
        self.assertEqual(fastcraft.write_batch("x", ["a", "b"], ai, HOST), [])
        self.assertEqual(len(ai.prompts), 2)

    def test_every_call_fits_groq_free_8000_tokens_a_minute(self):
        one = written()
        ai = FakeAI(one, one, one, judged([1, 2, 3], 0), "", "", judged([1, 2, 3], 0), "", "", judged([1, 2, 3], 0))
        fastcraft.write_batch("Plot Twist Daily", ["a", "b", "c"], ai, HOST)
        for prompt, budget in zip(ai.prompts, ai.budgets):
            self.assertLess(len(prompt) / 3.5 + budget, 8000)  # ~3.5-4 characters per token in English

    def test_reworded_title_line_is_put_back(self):
        loose = "Gary Blocked My Driveway\n" + "\n".join(SCRIPT.splitlines()[1:])
        ai = FakeAI(written(script=loose), judged([1], 2))
        got = fastcraft.write_batch("x", ["a"], ai, HOST)
        self.assertEqual(got[0].script.splitlines()[0], PLAN["title"])


class JudgePrompt(unittest.TestCase):
    def test_batch_judge_prompt_shows_the_score_object_shape_for_every_item(self):
        seen = []
        d = fastcraft.Draft(PLAN, SCRIPT, "Verdict: x")
        fastcraft._judge_all([d], lambda p, t: seen.append(p) or judged([1], 2))
        for key in rules.SHEET:
            self.assertIn(f'"{key}": {{"score": 0, "why":', seen[0])

    def test_reply_in_the_prompted_shape_is_fully_scored(self):
        seen = []
        d = fastcraft.Draft(PLAN, SCRIPT, "Verdict: x")
        fastcraft._judge_all([d], lambda p, t: seen.append(p) or judged([1], 2))
        shape = json.loads(seen[0].split('"scores": ', 1)[1].rsplit(', "weakest_fix"', 1)[0])
        answer = json.dumps({"stories": [{"id": 1, "scores": shape, "weakest_fix": "x"}]})
        fastcraft._judge_all([d], lambda p, t: answer)
        self.assertTrue(d.report.complete)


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


class Quota(Exception):
    pass


class BankRound(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old, fastcraft.BANK = fastcraft.BANK, Path(self.tmp.name)

    def tearDown(self):
        fastcraft.BANK = self.old
        self.tmp.cleanup()

    def test_written_story_survives_a_judge_failure_and_is_judged_first_next_run(self):
        one = written()
        ai = FakeAI(one)
        ai.replies.append(Quota())  # judging hits the daily quota

        def ask(prompt, tokens):
            r = ai(prompt, tokens)
            if isinstance(r, Exception):
                raise r
            return r
        with self.assertRaises(Quota):
            fastcraft.bank_round("a", 1, "x", ["seed"], ask, HOST)
        self.assertEqual(len(fastcraft.parked("a")), 1)
        ai2 = FakeAI(judged([1], 2))  # next run: no write call, straight to judging
        self.assertEqual(fastcraft.bank_round("a", 1, "x", ["seed"], ai2, HOST), 1)
        self.assertEqual(len(ai2.prompts), 1)
        self.assertEqual(fastcraft.parked("a"), [])
        self.assertEqual(fastcraft.take("a")["topic"], "seed")

    def test_held_story_leaves_the_park(self):
        one = written()
        ai = FakeAI(one, judged([1], 0), "", judged([1], 0), "", judged([1], 0))
        self.assertEqual(fastcraft.bank_round("a", 1, "x", ["seed"], ai, HOST), 0)
        self.assertEqual(fastcraft.parked("a"), [])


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


class Titles(unittest.TestCase):
    def test_listicle_and_tagged_titles_are_rejected(self):
        for bad in ("5 Ways My Entitled Neighbour Tried to Steal My Garden – He Got Caught!",
                    "3 things my landlord hid", "Here's how I beat my boss"):
            self.assertFalse(fastcraft.title_ok(bad, PLAN), bad)
        self.assertTrue(fastcraft.title_ok("My sister sold my car for $900 while I was at her wedding.", PLAN))

    def test_listicle_title_is_swapped_for_a_story_hook(self):
        hook = "My neighbour charged me $40 to park in my own driveway."
        ai = FakeAI(written(title="5 Ways My Neighbour Stole My Driveway", alt_hooks=[hook]), judged([1], 2))
        got = fastcraft.write_batch("x", ["a"], ai, HOST)
        self.assertEqual(got[0].plan["title"], hook)
        self.assertEqual(got[0].script.splitlines()[0], hook)

    def test_only_listicle_titles_drop_the_story_before_judging(self):
        ai = FakeAI(written(title="5 Ways My Neighbour Stole My Driveway", alt_hooks=[], hooks=["7 reasons I moved"]))
        self.assertEqual(fastcraft.write_batch("x", ["a"], ai, HOST), [])
        self.assertEqual(len(ai.prompts), 1)

    def test_rewrite_can_replace_a_weak_hook(self):
        new = "Gary blocked my driveway for 41 days, and his excuse was always five minutes."
        body = "\n".join(SCRIPT.splitlines()[1:])
        weak_hook = json.loads(judged([1], 1))
        weak_hook["stories"][0]["scores"]["hook"]["score"] = 0
        ai = FakeAI(written(), json.dumps(weak_hook), rewritten(new + "\n" + body), judged([1], 2))
        got = fastcraft.write_batch("x", ["a"], ai, HOST)
        self.assertEqual(got[0].plan["title"], new)
        self.assertEqual(got[0].script.splitlines()[0], new)


class PlanGate(unittest.TestCase):
    def test_plan_that_cannot_reach_the_bar_is_dropped_before_judging(self):
        flat = [{"text": "x", "join": "start", "kind": "setup"}] + \
            [{"text": "y", "join": "start", "kind": "rise"} for _ in range(5)]
        ai = FakeAI(written(beats=flat))
        self.assertEqual(fastcraft.write_batch("x", ["a"], ai, HOST), [])
        self.assertEqual(len(ai.prompts), 1)


def test_rewrite_labels_and_stars_are_not_read_aloud():
    import fastcraft
    got = fastcraft._scripts("=== STORY 1 ===\n**Title:** *The $150 Rent Heist*  \n**Hook:** I handed Ravi the keys.\nThen it rained.")
    assert got[1].splitlines() == ["The $150 Rent Heist", "I handed Ravi the keys.", "Then it rained."]
