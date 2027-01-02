"""AI judge for the parts of the score sheet that need judgement.

`llm` is any function that takes a prompt string and returns the model's text,
for example the v2 pipeline's Gemini-then-Groq helper. Nothing here calls a
network itself, so the checks still run when no AI is available.
"""

import json
import re

from . import rules
from .script_check import Check

JUDGE_PROMPT = """You are a strict story editor scoring a short narrated story for YouTube Shorts.
Score each item 0, 1 or 2. 2 = clearly done, 1 = partly, 0 = missing. Be harsh: most first drafts score 12-16.

Items:
{items}

Rules behind the items:
- Viewers must like the hero and dislike the villain because of what each one DOES on screen, within the first 20 seconds.
- Stakes must rise in steps the viewer can picture (money, a job, reputation, freedom), each one costing the hero more.
- Every twist must be planted earlier in plain sight. A twist with no earlier clue scores 0.
- The hero must escape through something they did earlier, never luck, coincidence or a stranger's rescue.
- Justice must fit the crime: too little or too much punishment scores 0. Illegal or cruel revenge by the hero scores 0.
- The last line should call back to an earlier line or image and land as a punchline; then the story stops.

Reply with JSON only, no other text, in this shape:
{{"scores": {{"<item key>": {{"score": 0, "why": "one short sentence"}}}}, "weakest_fix": "the single most useful rewrite, one sentence"}}

TITLE: {title}

SCRIPT:
{script}
"""


def build_prompt(script, title):
    items = "\n".join(f"- {key}: {text}" for key, text in rules.SHEET.items())
    return JUDGE_PROMPT.format(items=items, title=title, script=script)


def parse_reply(reply):
    """Pull the JSON object out of a model reply. Raises ValueError if there is none."""
    match = re.search(r"\{.*\}", reply, re.S)
    if not match:
        raise ValueError("Judge reply has no JSON object.")
    data = json.loads(match.group(0))
    scores = data.get("scores")
    if not isinstance(scores, dict):
        raise ValueError("Judge reply has no 'scores' object.")
    checks = []
    for key in rules.SHEET:
        entry = scores.get(key)
        if not isinstance(entry, dict) or entry.get("score") not in (0, 1, 2):
            raise ValueError(f"Judge reply has no valid score for {key!r}.")
        checks.append(Check(key, int(entry["score"]), str(entry.get("why", "")).strip()))
    return checks, str(data.get("weakest_fix", "")).strip()


def judge(script, title, llm):
    """Ask the AI to score all 12 sheet items. Returns (checks, weakest_fix)."""
    return parse_reply(llm(build_prompt(script, title)))
