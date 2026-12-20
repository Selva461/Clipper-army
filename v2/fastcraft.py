"""Fast story writer: the same storycraft plan, rules and checks, with far fewer AI calls.

Why (17 Dec, read from v3.write_storycraft + storycraft.writer): every story makes its own plan, script and judge
calls, then up to 5 rounds of "fix the length" + judge + rewrite, and is tried 3 times. That is up to ~45 free-tier
calls for one story, each resending the whole script, and most of the wait is 429/503 back-off, not writing.
Three changes remove almost all of it:
  1. One call writes a complete story (plan + script + verdict) and one call judges up to 3 stories. Sizes fit
     Groq's free plan (8,000 tokens a minute, input plus output, and 100 requests a day since 14 Dec 2026), the
     first model core.llm tries; a 3-story write (17 Dec live run) went over it and came back with no JSON.
  2. Length is never sent back to the AI. The voice is sped up per story anyway (v3.speed_up), so each story is
     checked at the pace it will be read (PACE_WPM), and only a story too long even at the fastest pace fails.
  3. Stories are banked ahead (`bank`), so the 9 AM posting run voices and renders from stock with no AI wait.
A rewrite round is one call per 2 failing stories, plus one judge call. A reply cut off mid-list keeps every
complete story before the cut. The 24-point sheet and the ship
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
from storycraft.writer import PLAN_PROMPT, _problems

V2 = Path(__file__).parent
BANK = V2 / "data"
WRITE_TOKENS = 4500   # one story's plan + script + verdict is ~2,300 tokens; gpt-oss also spends some on reasoning
JUDGE_GROUP, JUDGE_TOKENS = 3, 3000      # 3 scripts in (~3,300 tokens) + 36 scored items out stays under 8,000
REWRITE_GROUP, REWRITE_TOKENS = 2, 3500  # 2 scripts in and 2 out
PACE_WPM = (230, 300)  # Kokoro stays natural up to ~260-270 wpm after atempo; winners ran 260-335 (15 Dec study)

BATCH_PROMPT = """{plan_rules}
Do the steps above for the seed below, then write the story's narration.

Seed: {seed}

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
Reply with JSON only, one entry per story, every item key in "scores", each score an object exactly like this:
{{"stories": [{{"id": 1, "scores": {shape}, "weakest_fix": "the single most useful rewrite, one sentence"}}]}}

{stories}"""

BATCH_REWRITE = """Rewrite each story script below to fix the problems listed under it. Keep line 1 (the title) word
for word, the plot and the last line, unless a problem names them. Keep each script {lo_w}-{hi_w} words.
Never use: {banned}.
Reply with JSON only: {{"stories": [{{"id": 1, "script": "the full new script"}}]}}, one entry per story.

{stories}"""


# The single-story judge prompt's reply shape is cut off with its "Reply with JSON only" line, so the batch prompt
# spells it out: without it (17-20 Dec) models answered "hook": 2, parse_reply rejected every story, all PARTIAL.
SCORE_SHAPE = json.dumps({k: {"score": 0, "why": "one short sentence"} for k in rules.SHEET})


@dataclass
class Draft:
    plan: dict
    script: str
    verdict: str
    report: object = None
    wpm: int = rules.DEFAULT_WPM
    topic: str = ""


def items(reply: str, key: str = "stories") -> list[dict]:
    """Every complete object in the reply's `key` list, in order. A reply cut off mid-list keeps the objects before
    the cut; a reply that is one bare object (no list) counts as one item. Fences and chatter around it are skipped."""
    dec, out = json.JSONDecoder(), []
    i = reply.find(f'"{key}"')
    j = reply.find("[", i) + 1 if i >= 0 else 0
    if j > 0:
        while True:
            while j < len(reply) and reply[j] in " \t\r\n,":
                j += 1
            if j >= len(reply) or reply[j] != "{":
                return out
            try:
                obj, j = dec.raw_decode(reply, j)
            except json.JSONDecodeError:
                return out
            out.append(obj)
    start = reply.find("{")
    try:
        obj = dec.raw_decode(reply, start)[0] if start >= 0 else None
    except json.JSONDecodeError:
        obj = None
    return [obj] if isinstance(obj, dict) and key not in obj else []


def _chunks(xs: list, n: int) -> list[list]:
    return [xs[i:i + n] for i in range(0, len(xs), n)]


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
    """One AI call per JUDGE_GROUP drafts; each draft gets its full report (text + plan + judge checks)."""
    for group in _chunks(drafts, JUDGE_GROUP):
        _judge_group(group, ask)


def _judge_group(drafts: list[Draft], ask) -> None:
    one = JUDGE_PROMPT.split("Reply with JSON only")[0].replace("{items}", "\n".join(
        f"- {k}: {t}" for k, t in rules.SHEET.items())).replace("{{", "{").replace("}}", "}")
    body = "\n\n".join(f"=== STORY {i} ===\nTITLE: {d.plan['title']}\nSCRIPT:\n{d.script}"
                       for i, d in enumerate(drafts, 1))
    reply = ask(BATCH_JUDGE.format(instructions=one, stories=body, shape=SCORE_SHAPE), JUDGE_TOKENS)
    by_id = {int(e.get("id", 0)): e for e in items(reply)}
    for i, d in enumerate(drafts, 1):
        d.wpm = pace(d.script)
        text = check_script(d.script, title=d.plan["title"], wpm=d.wpm,
                            final_twist_words=d.plan.get("final_twist_words", ()))
        try:
            judged, fix = parse_reply(json.dumps(by_id[i]))
        except (KeyError, ValueError) as e:  # the judge skipped or mangled this story: it can't pass unjudged
            judged, fix = [], f"judge gave no valid scores ({e})"
            print(f"  fastcraft: judge reply unusable for story {i} ({e}); reply starts {reply[:300]!r}")
        d.report = build(text, check_plan(d.plan), judged, weakest_fix=fix)


def write_drafts(channel: str, seeds: list[str], ask, host: dict) -> list[Draft]:
    """One AI call per seed; returns the well-formed drafts, not yet judged.
    `ask(prompt, max_tokens) -> str` is any text model (v2: core.llm with raw=True)."""
    lo_w, hi_w = word_range()
    plan_rules = PLAN_PROMPT.format(channel=channel, topic="one per seed below")
    drafts = []
    for seed in seeds:
        reply = ask(BATCH_PROMPT.format(plan_rules=plan_rules, lo_w=lo_w, hi_w=hi_w, banned=", ".join(rules.BANNED_PHRASES),
                                        seed=seed, host=host["name"], take=host["take"]), WRITE_TOKENS)
        got = items(reply)
        if not got:  # what the model sent, for diagnosis (story text only, never keys)
            print(f"  fastcraft: no story in a {len(reply)}-character reply: {reply[:160]!r}")
            continue
        st = got[0]
        plan = {k: v for k, v in st.items() if k not in ("script", "verdict")}
        if validate(plan) or not st.get("script") or not str(st.get("verdict", "")).startswith("Verdict:"):
            print(f"  fastcraft: dropped a malformed story ({'; '.join(validate(plan)) or 'no script/verdict'})")
            continue
        plan = _hide_twist(plan)
        drafts.append(Draft(plan, keep_title(st["script"], plan["title"]), st["verdict"].strip(), topic=seed))
    return drafts


def review(drafts: list[Draft], ask, rewrites: int = 1) -> list[Draft]:
    """Judge drafts in groups, rewrite the failures in pairs, judge those again. Returns only PASS drafts."""
    if not drafts:
        return []
    lo_w, hi_w = word_range()
    _judge_all(drafts, ask)
    for _ in range(rewrites):
        failing = [d for d in drafts if d.report.verdict != "PASS"]
        if not failing:
            break
        for pair in _chunks(failing, REWRITE_GROUP):
            body = "\n\n".join(f"=== STORY {i} ===\nPROBLEMS:\n{_problems(d.report)}\nSCRIPT:\n{d.script}"
                               for i, d in enumerate(pair, 1))
            new = items(ask(BATCH_REWRITE.format(lo_w=lo_w, hi_w=hi_w, banned=", ".join(rules.BANNED_PHRASES),
                                                 stories=body), REWRITE_TOKENS))
            by_id = {int(e.get("id", 0)): e.get("script", "") for e in new}
            for i, d in enumerate(pair, 1):
                if by_id.get(i):
                    d.script = keep_title(by_id[i], d.plan["title"])
        _judge_all(failing, ask)
    for d in drafts:
        if d.report.verdict != "PASS":
            print(f"  fastcraft held ({d.report.verdict}, {d.report.total}/24): {d.plan['title']}")
    return [d for d in drafts if d.report.verdict == "PASS"]


def write_batch(channel: str, seeds: list[str], ask, host: dict, rewrites: int = 1) -> list[Draft]:
    """Write one story per seed, judge them in groups, rewrite the failures in pairs. Returns only PASS drafts."""
    return review(write_drafts(channel, seeds, ask, host), ask, rewrites)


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


def park_dir(ch: str) -> Path:
    """Written but not yet judged stories: kept when a run stops mid-way (quota spent), judged first next run."""
    return BANK / f"bank_{ch}_unjudged"


def _next(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    n = max((int(p.stem) for p in folder.glob("*.json")), default=0) + 1
    return folder / f"{n:03d}.json"


def put(ch: str, story: dict) -> Path:
    out = _next(bank_dir(ch))
    out.write_text(json.dumps(story, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def park(ch: str, d: Draft) -> Path:
    out = _next(park_dir(ch))
    out.write_text(json.dumps({"plan": d.plan, "script": d.script, "verdict": d.verdict, "topic": d.topic},
                              indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def parked(ch: str) -> list[tuple[Path, Draft]]:
    out = []
    for f in sorted(park_dir(ch).glob("*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        out.append((f, Draft(x["plan"], x["script"], x["verdict"], topic=x.get("topic", ""))))
    return out


def take(ch: str) -> dict | None:
    """Oldest banked story for this channel, removed from the bank; None when the bank is empty."""
    files = sorted(bank_dir(ch).glob("*.json"))
    if not files:
        return None
    story = json.loads(files[0].read_text(encoding="utf-8"))
    files[0].unlink()
    return story


def bank_round(ch: str, want: int, channel: str, topics: list[str], ask, host: dict) -> int:
    """Write stories until `want` are parked (each saved the moment it's written), then judge every parked story.
    PASS -> bank; anything judged -> leaves the park. Returns how many were banked. Quota errors propagate with
    the written stories still parked."""
    import random
    need = want - len(parked(ch))
    for seed in random.sample(topics, max(0, min(need, len(topics)))):
        for d in write_drafts(channel, [seed], ask, host):
            park(ch, d)
    batch = parked(ch)
    passed = review([d for _, d in batch], ask)
    for d in passed:
        print(f"  banked {put(ch, to_story(d, d.topic)).name}: {d.report.total}/24 {d.plan['title']}")
    for f, _ in batch:
        f.unlink()
    return len(passed)


def brief(ch: str) -> tuple[str, dict, list[str]]:
    """(channel description for the writer, host, topic seeds) for channel a or b; already-used plots are named so
    the model doesn't repeat them."""
    from v3 import HOSTS, TOPICS, load
    host = HOSTS[ch]
    name = {"a": "Plot Twist Daily (everyday drama)", "b": "Peak Stream (revenge and rule loopholes)"}[ch]
    used = [d["title"] for d in load(f"v3_{ch}.json", [])] + \
        [json.loads(p.read_text(encoding="utf-8"))["title"] for p in bank_dir(ch).glob("*.json")]
    channel = (f"{name}. Narrator is {'female' if host['sex'] == 'f' else 'male'}. "
               f"Don't repeat these plots: {'; '.join(used[-15:]) or 'none'}")
    return channel, host, TOPICS[ch]


def fill(ch: str, n: int, batch: int = 3) -> int:
    """Bank n PASS stories for channel a or b. Laptop only (needs the v2 venv and .env keys).
    Stops cleanly when every model's daily quota is spent; written stories stay parked for the next run."""
    from core import QuotaSpent, llm
    ask = lambda p, tokens: re.sub(r"^\s*(?:#+\s*)?\*\*(.+?)\*\*\s*$", r"\1",
                                   llm("", p, max_tokens=tokens, raw=True), flags=re.M)
    channel, host, topics = brief(ch)
    got, rounds = 0, 0
    while got < n and rounds < 2 * n + 1:  # bounded: free models can keep failing all day
        rounds += 1
        try:
            got += bank_round(ch, min(batch, n - got), channel, topics, ask, host)
        except QuotaSpent as e:
            print(f"  fastcraft: stopping, {str(e)[:300]}. {len(parked(ch))} written stories are kept for the next run.")
            break
        except RuntimeError as e:  # models busy even after the per-minute waits: the next round tries again
            print(f"  fastcraft: {str(e)[:300]}")
    return got


if __name__ == "__main__":
    if sys.argv[1:2] != ["bank"] or sys.argv[2:3] not in (["a"], ["b"]):
        sys.exit(__doc__)
    print(f"  {fill(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3)} stories banked")
