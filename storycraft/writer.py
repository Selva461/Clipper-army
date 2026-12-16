"""Story writer that follows the playbook: plan first (ending and twists), then script,
then check and rewrite until it passes or runs out of tries.

Avles's two-stage method is kept: stage 1 is the data pack (angles, hooks, beats),
stage 2 is the human-tone script with banned words, short sentences and 2 alt hooks.
"""

import json
import re

from . import rules
from .judge import judge
from .plan_check import check_plan, validate
from .report import build
from .script_check import check_script

PLAN_PROMPT = """You plan original first-person stories for a faceless YouTube Shorts channel.
Channel: {channel}. Topic or seed: {topic}.
Audience: worldwide English speakers. Avoid local-only words (say "the neighborhood committee", not "HOA").

Work in this order and reply with JSON only.
1. "angles": 5 different viral angles for this seed (one line each).
2. Pick the strongest angle. Write the ENDING first: "ending" is the final spoken line, a punchline that calls back to something from the first 20 seconds.
3. "final_twist_words": 2-4 words that would give away the final twist. The title must not contain them.
4. "beats": 8-12 beats. The first has "join": "start"; every other beat joins with "therefore" (it follows from the last) or "but" (it blocks the hero). Never "and then".
   Each beat: {{"text": "...", "join": "...", "kind": "setup|rise|twist|fall|low|payoff|justice|punchline", "plants": [ids], "pays_off": [ids], "hero_action": true|false}}.
   Rules: at least 2 twists, each paying off a plant shown in an EARLIER beat; two "but" falls; one beat of kind "low" about 60-70% of the way through; the payoff beat pays off something the hero did earlier ("hero_action": true), never luck; the justice fits the crime exactly (no illegal or cruel revenge by the hero).
   The hero is likeable through an action in beat 1-2; the villain is unfair through an action we see.
5. "plants": {{"id": "what it is"}} for every plant id.
6. "hooks": 5 title options. Each: under 20 words, contains a number, a person and a strange fact, and hides the final twist.
7. "title": the best hook. "alt_hooks": 2 other good hooks.
"""

SCRIPT_PROMPT = """Write the narration for this story plan. Reply with the script text only.

Rules:
- Line 1 is the title, word for word: {title}
- About {words} words (it will be read at {wpm} words a minute; target {lo}-{hi} seconds).
- Follow the beats in order. Write SCENES: a time, a place, an object, short lines of dialogue in quotes. No summary sentences like "he did something weird".
- First person, past tense; present tense for the big moments.
- Sentences mostly under 15 words. Use contractions. Read it aloud in your head.
- Never use: {banned}.
- The last line is exactly the planned ending. Nothing after it. No question, no moral, no "part 2".

PLAN:
{plan}
"""

REWRITE_PROMPT = """Rewrite this story script to fix the problems listed. Keep line 1 (the title), the plot and the ending unless a problem names them.
Reply with the full new script text only.

PROBLEMS:
{problems}

SCRIPT:
{script}
"""


def _json(reply):
    match = re.search(r"\{.*\}", reply, re.S)
    if not match:
        raise ValueError("Writer reply has no JSON object.")
    return json.loads(match.group(0))


def _problems(report):
    lines = [f"- {c.item}: {c.note}" for c in report.hard_fails]
    for key, (score, notes) in report.sheet.items():
        if score is not None and score < 2:
            lines.append(f"- {rules.SHEET[key]}: {' | '.join(notes)}")
    lines += [f"- {c.item}: {c.note}" for c in report.extras if c.score < 2 and not c.hard_fail]
    if report.weakest_fix:
        lines.append(f"- Most important: {report.weakest_fix}")
    return "\n".join(lines)


def check(script, llm=None, plan=None, wpm=rules.DEFAULT_WPM, calibration=None):
    """Full check of one script. Uses the AI judge only when llm is given."""
    title = plan.get("title") if plan else None
    text = check_script(script, title=title, wpm=wpm,
                        final_twist_words=(plan or {}).get("final_twist_words", ()))
    plan_checks = check_plan(plan) if plan else []
    judge_checks, fix = ([], "")
    if llm is not None:
        judge_checks, fix = judge(script, title or script.splitlines()[0], llm)
    return build(text, plan_checks, judge_checks, weakest_fix=fix, calibration=calibration)


def write_story(channel, topic, llm, wpm=rules.DEFAULT_WPM, max_rewrites=2, calibration=None):
    """Plan, write, check, rewrite. Returns (plan, script, report).

    The plan is retried once if it is malformed. The script is rewritten up to
    max_rewrites times while the report is not PASS. The last report is returned
    either way, so the caller can hold back a story that never passed.
    """
    plan = None
    for _ in range(2):
        plan = _json(llm(PLAN_PROMPT.format(channel=channel, topic=topic)))
        if not validate(plan):
            break
    if validate(plan):
        raise ValueError("Writer could not produce a valid plan: " + " ".join(validate(plan)))

    lo, hi = rules.TARGET_SECONDS
    script = llm(SCRIPT_PROMPT.format(
        title=plan["title"], words=round(wpm * (lo + hi) / 2 / 60), wpm=wpm, lo=lo, hi=hi,
        banned=", ".join(rules.BANNED_PHRASES), plan=json.dumps(plan, indent=1))).strip()
    report = check(script, llm, plan, wpm, calibration)
    for _ in range(max_rewrites):
        if report.verdict == "PASS":
            break
        script = llm(REWRITE_PROMPT.format(problems=_problems(report), script=script)).strip()
        report = check(script, llm, plan, wpm, calibration)
    return plan, script, report
