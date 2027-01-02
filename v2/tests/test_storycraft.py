import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from storycraft import calibrate, rules
from storycraft.judge import parse_reply
from storycraft.plan_check import check_plan
from storycraft.report import build
from storycraft.script_check import (check_and_then, check_ending, check_hook, check_script,
                                     check_spoiler, check_turns, check_worldwide)
from storycraft.video_check import check_video
from storycraft.writer import write_story

FIX = Path(__file__).parent / "fixtures"
AFTER = (FIX / "gary_after.txt").read_text(encoding="utf-8")
BEFORE = (FIX / "gary_before.txt").read_text(encoding="utf-8")
PLAN = json.loads((FIX / "gary_after_plan.json").read_text(encoding="utf-8"))


def judge_reply(score):
    return json.dumps({"scores": {k: {"score": score, "why": "x"} for k in rules.SHEET},
                       "weakest_fix": "Sharpen the hook."})


def scores(checks):
    return {c.item: c.score for c in checks}


class ScriptChecks(unittest.TestCase):
    def test_rewrite_passes_every_text_and_plan_check(self):
        report = build(check_script(AFTER, title=PLAN["title"],
                                    final_twist_words=PLAN["final_twist_words"]),
                       check_plan(PLAN))
        self.assertEqual(report.hard_fails, [])
        self.assertEqual({k: s for k, (s, _) in report.sheet.items() if s is not None},
                         {k: 2 for k in report.checked})

    def test_before_script_has_no_number_and_no_dialogue(self):
        got = scores(check_script(BEFORE))
        self.assertEqual(got["hook"], 1)
        self.assertLess(got["scenes"], 2)

    def test_title_must_be_line_one(self):
        c = check_hook("Something else first.\nMore.", "My title with 3 words")
        self.assertTrue(c.hard_fail)

    def test_title_that_spoils_the_twist_fails(self):
        c = check_spoiler("My neighbor's truck was stolen", ["stolen"])
        self.assertTrue(c.hard_fail)

    def test_and_then_chain_scores_zero(self):
        self.assertEqual(check_and_then("I asked, and then he laughed, and then I left.").score, 0)

    def test_question_ending_is_a_hard_fail(self):
        self.assertTrue(check_ending("Line one.\nWas I wrong?").hard_fail)
        self.assertTrue(check_ending("Line one.\nPart 2 tomorrow.").hard_fail)

    def test_callback_ending_scores_two(self):
        text = "He said five minutes.\nMiddle.\nMore middle.\nNobody comes out in five minutes."
        self.assertEqual(check_ending(text).score, 2)

    def test_local_terms_are_flagged_with_a_swap(self):
        c = check_worldwide("I went to the HOA meeting.")
        self.assertEqual(c.score, 0)
        self.assertIn("neighborhood committee", c.note)

    def test_flat_middle_has_no_turns(self):
        flat = " ".join(["I walked to the shop and I bought some bread for the house today."] * 60)
        self.assertEqual(check_turns(flat, 245).score, 0)


class PlanChecks(unittest.TestCase):
    def test_twist_without_plant_is_caught(self):
        plan = {"title": "t", "ending": "e", "beats": [
            {"text": "a", "join": "start", "kind": "setup"},
            {"text": "b", "join": "but", "kind": "twist"},
            {"text": "c", "join": "but", "kind": "twist", "pays_off": ["x"]}]}
        c = scores(check_plan(plan))
        self.assertEqual(c["twists"], 1)
        self.assertEqual(c["own_action"], 0)

    def test_bad_join_word_is_a_format_error(self):
        plan = {"title": "t", "ending": "e", "beats": [{"text": "a", "join": "and then", "kind": "setup"}]}
        self.assertTrue(check_plan(plan)[0].hard_fail)


class JudgeAndReport(unittest.TestCase):
    def test_lowest_score_wins_per_item(self):
        judge, fix = parse_reply("Sure! " + judge_reply(1))
        report = build(check_script(AFTER, title=PLAN["title"]), check_plan(PLAN), judge, weakest_fix=fix)
        self.assertEqual(report.total, 12)
        self.assertEqual(report.verdict, "REWRITE")

    def test_full_marks_pass(self):
        judge, _ = parse_reply(judge_reply(2))
        report = build(check_script(AFTER, title=PLAN["title"]), check_plan(PLAN), judge)
        self.assertEqual(report.verdict, "PASS")
        self.assertIn("can't guarantee views", report.text())

    def test_missing_item_in_judge_reply_raises(self):
        with self.assertRaises(ValueError):
            parse_reply(json.dumps({"scores": {"hook": {"score": 2}}}))


class Writer(unittest.TestCase):
    def test_rewrites_until_pass(self):
        replies = iter([json.dumps(PLAN), BEFORE, judge_reply(1), AFTER, judge_reply(2)])
        prompts = []

        def llm(prompt):
            prompts.append(prompt)
            return next(replies)

        plan, script, report = write_story("Plot Twist Daily", "neighbor parking", llm, max_rewrites=2)
        self.assertEqual(script, AFTER.strip())
        self.assertEqual(report.verdict, "PASS")
        self.assertIn("PROBLEMS", prompts[3])


class Calibration(unittest.TestCase):
    def test_fit_recovers_a_linear_relation(self):
        with tempfile.TemporaryDirectory() as d:
            log, csv_path = Path(d) / "log.jsonl", Path(d) / "ret.csv"
            judge, _ = parse_reply(judge_reply(2))
            rows = ["Video,Average percentage viewed (%)"]
            for i in range(25):
                report = build(judge_checks=judge)
                report.sheet["hook"] = (i % 3, [])
                calibrate.log_scores(log, f"v{i}", report)
                rows.append(f"v{i},{report.total * 2 + 10}")
            csv_path.write_text("\n".join(rows), encoding="utf-8")
            result = calibrate.calibrate(log, csv_path)
        self.assertEqual(result["n"], 25)
        self.assertAlmostEqual(result["slope"], 2.0, places=6)
        self.assertAlmostEqual(result["r"], 1.0, places=6)


class VideoChecks(unittest.TestCase):
    def test_black_silent_opening_is_caught(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "v.mp4")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y",
                            "-f", "lavfi", "-i", "color=black:s=1080x1920:d=2",
                            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                            "-t", "2", "-shortest", "-c:v", "libx264", "-c:a", "aac", path], check=True)
            got = scores(check_video(path))
        self.assertEqual(got["first_frame"], 0)
        self.assertEqual(got["video_format"], 2)
        self.assertEqual(got["sound_start"], 0)


if __name__ == "__main__":
    unittest.main()
