"""Checks on the beat plan the writer makes before the script (playbook rules 1, 2, 6, 7, 8).

Plan format (JSON):
{
  "title": "...",
  "ending": "the last line, written first",
  "final_twist_words": ["stolen", "framed"],
  "plants": {"camera": "she buys a camera to fight the fine"},
  "beats": [
    {"text": "...", "join": "start", "kind": "setup", "plants": ["nose_in"]},
    {"text": "...", "join": "but", "kind": "twist", "pays_off": ["nose_in"]},
    {"text": "...", "join": "therefore", "kind": "low"},
    {"text": "...", "join": "but", "kind": "payoff", "pays_off": ["camera"], "hero_action": true}
  ]
}
join: start | therefore | but.  kind: setup | rise | twist | fall | low | payoff | justice | punchline.
"""

from .script_check import Check

KINDS = {"setup", "rise", "twist", "fall", "low", "payoff", "justice", "punchline"}
JOINS = {"start", "therefore", "but"}


def validate(plan):
    """Return a list of format problems (empty when the plan is well formed)."""
    problems = []
    if not isinstance(plan, dict):
        return ["Plan must be a JSON object."]
    for key in ("title", "ending", "beats"):
        if not plan.get(key):
            problems.append(f"Missing {key!r}.")
    for i, beat in enumerate(plan.get("beats") or []):
        if beat.get("join") not in JOINS:
            problems.append(f"Beat {i + 1}: join must be one of {sorted(JOINS)}.")
        if beat.get("kind") not in KINDS:
            problems.append(f"Beat {i + 1}: kind must be one of {sorted(KINDS)}.")
    return problems


def check_plan(plan):
    problems = validate(plan)
    if problems:
        return [Check("plan_format", 0, " ".join(problems), True)]
    beats = plan["beats"]
    checks = []

    loose = [i + 1 for i, b in enumerate(beats[1:], 1) if b["join"] == "start"]
    checks.append(Check("causality", 0 if loose else 2,
                        f"Beats {loose} don't join with therefore/but." if loose
                        else "Every beat joins with therefore or but."))

    planted, unplanted_twists, twists = set(), [], 0
    for i, b in enumerate(beats):
        for p in b.get("pays_off", []):
            if p not in planted:
                unplanted_twists.append(f"beat {i + 1} pays off {p!r} before it is planted")
        if b["kind"] == "twist":
            twists += 1
            if not b.get("pays_off"):
                unplanted_twists.append(f"twist at beat {i + 1} has no plant")
        planted.update(b.get("plants", []))
    unused = sorted(planted - {p for b in beats for p in b.get("pays_off", [])})
    score = 2 if twists >= 2 and not unplanted_twists else (1 if twists >= 1 else 0)
    note = f"{twists} twists."
    if unplanted_twists:
        note += " " + "; ".join(unplanted_twists) + "."
    if unused:
        note += f" Plants never paid off: {', '.join(unused)}."
    checks.append(Check("twists", score, note))

    falls = [i for i, b in enumerate(beats) if b["kind"] in ("fall", "low", "twist") and b["join"] == "but"]
    lows = [i for i, b in enumerate(beats) if b["kind"] == "low"]
    if len(falls) >= 2 and lows:
        pos = (lows[-1] + 0.5) / len(beats)
        ok = 0.55 <= pos <= 0.8
        checks.append(Check("two_falls", 2 if ok else 1,
                            f"{len(falls)} falls; lowest point at {pos:.0%} of the story"
                            + ("." if ok else " (aim for 60-70%).")))
    else:
        checks.append(Check("two_falls", 0, "Needs two 'but' falls and one beat marked 'low'."))

    payoffs = [b for b in beats if b["kind"] == "payoff"]
    if not payoffs:
        checks.append(Check("own_action", 0, "No payoff beat."))
    elif any(b.get("hero_action") and b.get("pays_off") for b in payoffs):
        checks.append(Check("own_action", 2, "The hero is saved by a planted action of their own."))
    else:
        checks.append(Check("own_action", 0, "The rescue isn't the hero's own planted action (luck rescue)."))
    return checks
