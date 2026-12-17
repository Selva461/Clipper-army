"""Fast story writer: the same storycraft plan, rules and checks, with far fewer AI calls.

Why (17 Dec, read from v3.write_storycraft + storycraft.writer): every story makes its own plan, script and judge
calls, then up to 5 rounds of "fix the length" + judge + rewrite, and is tried 3 times. That is up to ~45 free-tier
calls for one story, each resending the whole script, and most of the wait is 429/503 back-off, not writing.
Three changes remove almost all of it:
  1. One call writes several complete stories (plan + script + verdict), and one call judges all of them.
  2. Length is never sent back to the AI. The voice is sped up per story anyway (v3.speed_up), so each story is
     checked at the pace it will be read (PACE_WPM), and only a story too long even at the fastest pace fails.
  3. Stories are banked ahead (`bank`), so the 9 AM posting run voices and renders from stock with no AI wait.
A rewrite round is still one call for every failing story, plus one judge call. The 24-point sheet and the ship
bar (rules.PASS_SCORE) are unchanged.
  python v2/fastcraft.py bank a|b [n]   -> v2/data/bank_<ch>/<nnn>.json, PASS stories ready to voice
"""
from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from storycraft import rules
from storycraft.judge import JUDGE_PROMPT, parse_reply
from storycraft.plan_check import check_plan, validate
from storycraft.report import build
from storycraft.script_check import check_script
from storycraft.writer import PLAN_PROMPT, _json, _problems

V2 = Path(__file__).parent
BANK = V2 / "data"
PACE_WPM = (230, 300)  # Kokoro stays natural up to ~260-270 wpm after atempo; winners ran 260-335 (15 Dec study)

BATCH_PROMPT = """{plan_rules}
Do the steps above for {k} DIFFERENT stories, one per seed below, then write each story's narration.

Seeds:
{seeds}

Narration rules for "script":
- Line 1 is the title, word for word. Then the story, one or more sentences per line.
- {lo_w} to {hi_w} words. Follow the beats in order. Write SCENES: a time, a place, an object, short dialogue in quotes.
- First person, past tense; present tense for the big moments. Sentences mostly under 15 words. Use contractions.
- Never use: {banned}.
- The last line is exactly the planned ending. Nothing after it. No question, no moral, no "part 2".
"verdict": the channel host {host} ({take}) gives an opinion in 1 or 2 sentences, under 25 words, starting "Verdict:".

Reply with JSON only: {{"stories": [{{"angles": [...], "ending": "...", "final_twist_words": [...], "beats": [...],
 "plants": {{...}}, "hooks": [...], "title": "...", "alt_hooks": [...], "script": "...", "verdict": "Verdict: ..."}}]}}"""

BATCH_JUDGE = """Score EACH story below separately, exactly as these instructions say for one story.
{instructions}
Reply with JSON only: {{"stories": [{{"id": 1, "scores": {{...}}, "weakest_fix": "..."}}]}}, one entry per story.

{stories}"""

BATCH_REWRITE = """Rewrite each story script below to fix the problems listed under it. Keep line 1 (the title) word
for word, the plot and the last line, unless a problem names them. Keep each script {lo_w}-{hi_w} words.
Never use: {banned}.
Reply with JSON only: {{"stories": [{{"id": 1, "script": "the full new script"}}]}}, one entry per story.

{stories}"""


@dataclass
class Draft:
    plan: dict
    script: str
    verdict: str
    report: object = None
    wpm: int = rules.DEFAULT_WPM


def keep_title(script: str, title: str) -> str:
    """Line 1 must be the plan's title word for word (free models reword it); a reworded title line is replaced."""
    rows = script.strip().splitlines()
    if rows and rows[0].strip() != title:
        reworded = rows[0].strip() and len(rows[0].split()) <= 22 and not rows[0].rstrip().endswith(".")
        rows = [title] + (rows[1:] if reworded else rows)
    return "\n".join(rows)


def pace(script: str) -> int:
    """The pace this script will be read at: the middle of the target length, clamped to PACE_WPM."""
    lo, hi = rules.TARGET_SECONDS
    want = len(script.split()) / ((lo + hi) / 2) * 60
    return round(min(max(want, PACE_WPM[0]), PACE_WPM[1]))


def word_range() -> tuple[int, int]:
    lo, hi = rules.TARGET_SECONDS
    return math.ceil(PACE_WPM[0] * lo / 60), round(PACE_WPM[1] * hi / 60 * 0.95)


def _hide_twist(plan: dict) -> dict:
    """Swap in an alt hook when the title gives the final twist away (a hard fail the AI can't be trusted to fix)."""
    twist = [w.lower() for w in plan.get("final_twist_words", [])]
    if any(w in plan["title"].lower() for w in twist):
        plan["title"] = next((h for h in plan.get("alt_hooks", []) if not any(w in h.lower() for w in twist)),
                             plan["title"])
    return plan


def _judge_all(drafts: list[Draft], ask) -> None:
    """One AI call scores every draft; each draft gets its full report (text + plan + judge checks)."""
    one = JUDGE_PROMPT.split("Reply with JSON only")[0].replace("{items}", "\n".join(
        f"- {k}: {t}" for k, t in rules.SHEET.items())).replace("{{", "{").replace("}}", "}")
    body = "\n\n".join(f"=== STORY {i} ===\nTITLE: {d.plan['title']}\nSCRIPT:\n{d.script}"
                       for i, d in enumerate(drafts, 1))
    reply = _json(ask(BATCH_JUDGE.format(instructions=one, stories=body)))
    by_id = {int(e.get("id", 0)): e for e in reply.get("stories", []) if isinstance(e, dict)}
    for i, d in enumerate(drafts, 1):
        d.wpm = pace(d.script)
        text = check_script(d.script, title=d.plan["title"], wpm=d.wpm,
                            final_twist_words=d.plan.get("final_twist_words", ()))
        try:
            judged, fix = parse_reply(json.dumps(by_id[i]))
        except (KeyError, ValueError) as e:  # the judge skipped or mangled this story: it can't pass unjudged
            judged, fix = [], f"judge gave no valid scores ({e})"
        d.report = build(text, check_plan(d.plan), judged, weakest_fix=fix)


def write_batch(channel: str, seeds: list[str], ask, host: dict, rewrites: int = 1) -> list[Draft]:
    """Plan + write len(seeds) stories in one call, judge them in one call, rewrite the failures together.
    Returns only PASS drafts. `ask(prompt) -> str` is any text model (v2: core.llm with raw=True)."""
    lo_w, hi_w = word_range()
    banned = ", ".join(rules.BANNED_PHRASES)
    plan_rules = PLAN_PROMPT.format(channel=channel, topic="one per seed below")
    reply = _json(ask(BATCH_PROMPT.format(plan_rules=plan_rules, k=len(seeds), lo_w=lo_w, hi_w=hi_w, banned=banned,
                                          seeds="\n".join(f"{i}. {s}" for i, s in enumerate(seeds, 1)),
                                          host=host["name"], take=host["take"])))
    drafts = []
    for st in reply.get("stories", []):
        plan = {k: v for k, v in st.items() if k not in ("script", "verdict")} if isinstance(st, dict) else None
        if validate(plan) or not st.get("script") or not str(st.get("verdict", "")).startswith("Verdict:"):
            print(f"  fastcraft: dropped a malformed story ({'; '.join(validate(plan)) or 'no script/verdict'})")
            continue
        plan = _hide_twist(plan)
        drafts.append(Draft(plan, keep_title(st["script"], plan["title"]), st["verdict"].strip()))
    if not drafts:
        return []
    _judge_all(drafts, ask)
    for _ in range(rewrites):
        failing = [d for d in drafts if d.report.verdict != "PASS"]
        if not failing:
            break
        body = "\n\n".join(f"=== STORY {i} ===\nPROBLEMS:\n{_problems(d.report)}\nSCRIPT:\n{d.script}"
                           for i, d in enumerate(failing, 1))
        new = _json(ask(BATCH_REWRITE.format(lo_w=lo_w, hi_w=hi_w, banned=banned, stories=body)))
        by_id = {int(e.get("id", 0)): e.get("script", "") for e in new.get("stories", []) if isinstance(e, dict)}
        for i, d in enumerate(failing, 1):
            if by_id.get(i):
                d.script = keep_title(by_id[i], d.plan["title"])
        _judge_all(failing, ask)
    for d in drafts:
        if d.report.verdict != "PASS":
            print(f"  fastcraft held ({d.report.verdict}, {d.report.total}/24): {d.plan['title']}")
    return [d for d in drafts if d.report.verdict == "PASS"]


def _mood(t: str) -> str:
    return "suspense" if t.endswith("...") else "excited" if t.endswith("!") else "curious" if t.endswith("?") else "calm"


def to_story(d: Draft, topic: str) -> dict:
    """The dict v3.make expects from v3.write (same keys as v3.write_storycraft)."""
    rows = [r.strip() for r in d.script.splitlines() if r.strip()]
    body = [t for r in rows[1:] for t in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'])", r) if t.strip()]
    return {"title": d.plan["title"].replace("\u2011", "-").replace("\u2013", "-"),
            "alt_titles": d.plan.get("alt_hooks", []), "beats": d.plan.get("beats"),
            "lines": [{"text": t, "mood": _mood(t)} for t in body], "verdict": d.verdict,
            "topic": topic, "hook": "storycraft", "format": "story", "wpm": d.wpm,
            "storycraft": {"plan": d.plan, "script": d.script, "report": d.report.text(), "score": d.report.total}}


def bank_dir(ch: str) -> Path:
    return BANK / f"bank_{ch}"


def put(ch: str, story: dict) -> Path:
    folder = bank_dir(ch)
    folder.mkdir(parents=True, exist_ok=True)
    n = max((int(p.stem) for p in folder.glob("*.json")), default=0) + 1
    out = folder / f"{n:03d}.json"
    out.write_text(json.dumps(story, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def take(ch: str) -> dict | None:
    """Oldest banked story for this channel, removed from the bank; None when the bank is empty."""
    files = sorted(bank_dir(ch).glob("*.json"))
    if not files:
        return None
    story = json.loads(files[0].read_text(encoding="utf-8"))
    files[0].unlink()
    return story


def fill(ch: str, n: int, batch: int = 3) -> int:
    """Bank n PASS stories for channel a or b. Laptop only (needs the v2 venv and .env keys)."""
    import random
    from core import llm
    from v3 import HOSTS, TOPICS, load
    host = HOSTS[ch]
    name = {"a": "Plot Twist Daily (everyday drama)", "b": "Peak Stream (revenge and rule loopholes)"}[ch]
    used = [d["title"] for d in load(f"v3_{ch}.json", [])] + \
        [json.loads(p.read_text(encoding="utf-8"))["title"] for p in bank_dir(ch).glob("*.json")]
    ask = lambda p: re.sub(r"^\s*(?:#+\s*)?\*\*(.+?)\*\*\s*$", r"\1", llm("", p, max_tokens=16000, raw=True),
                           flags=re.M)
    channel = (f"{name}. Narrator is {'female' if host['sex'] == 'f' else 'male'}. "
               f"Don't repeat these plots: {'; '.join(used[-15:]) or 'none'}")
    got, rounds = 0, 0
    while got < n and rounds < max(3, n):  # bounded: free models can keep failing all day
        rounds += 1
        topics = random.sample(TOPICS[ch], min(batch, n - got, len(TOPICS[ch])))
        try:
            passed = write_batch(channel, topics, ask, host)
        except (ValueError, RuntimeError) as e:  # no JSON, or every free model busy: next round tries again
            print(f"  fastcraft: {str(e)[:200]}")
            continue
        for d, topic in zip(passed, topics):
            print(f"  banked {put(ch, to_story(d, topic)).name}: {d.report.total}/24 {d.plan['title']}")
            got += 1
    return got


if __name__ == "__main__":
    if sys.argv[1:2] != ["bank"] or sys.argv[2:3] not in (["a"], ["b"]):
        sys.exit(__doc__)
    print(f"  {fill(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3)} stories banked")
