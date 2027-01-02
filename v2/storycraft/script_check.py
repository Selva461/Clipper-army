"""Checks that need no AI: they read the script text and count things.

They cover the parts of the score sheet that text alone can show. Parts that need
judgement (do we like the hero? is the justice fair?) are left to judge.py.
"""

import re
from dataclasses import dataclass

from . import rules

STOPWORDS = frozenset("""
a an the and or but so to of in on at for with from by is was were be been am are it its
this that these those i me my we our you your he him his she her they them their there here
then than just very not no yes do did does done have has had will would can could should
what who when where why how all any some one two up down out over into about after before
again only also as if because while said says say like get got go went going back off now
""".split())


@dataclass
class Check:
    item: str          # a rules.SHEET key, or an extra check name
    score: int         # 0, 1 or 2
    note: str
    hard_fail: bool = False


def words(text):
    return re.findall(r"[A-Za-z0-9']+(?:-[A-Za-z0-9']+)*", text)


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if words(p)]


def lines(text):
    return [ln.strip() for ln in text.splitlines() if words(ln)]


def content_words(text):
    return {w.lower().strip("'") for w in words(text)
            if len(w) >= 4 and w.lower() not in STOPWORDS}


def _has_phrase(text_lower, phrase):
    return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", text_lower) is not None


def check_hook(script, title):
    first = lines(script)[0] if lines(script) else ""
    norm = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()
    if title and norm(first) != norm(title):
        return Check("hook", 0, f"Line 1 must be the title word for word. Line 1: {first!r}", True)
    n = len(words(first))
    concrete = bool(re.search(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|"
                              r"eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand)\b",
                              first.lower()))
    if n > rules.HOOK_MAX_WORDS:
        return Check("hook", 1, f"Hook is {n} words; keep it under {rules.HOOK_MAX_WORDS}.")
    if not concrete:
        return Check("hook", 1, "Hook has no number. Concrete hooks beat vague ones.")
    return Check("hook", 2, "Line 1 is the title, short and concrete.")


def check_spoiler(title, final_twist_words):
    """Fails if the title gives away the final twist (spoiler studies, playbook section 2)."""
    if not final_twist_words:
        return None
    leaked = sorted(content_words(title) & {w.lower() for w in final_twist_words})
    if leaked:
        return Check("hook", 0, f"Title gives away the final twist: {', '.join(leaked)}", True)
    return None


def check_and_then(script):
    n = len(re.findall(r"\band then\b", script.lower()))
    if n == 0:
        return Check("causality", 2, "No 'and then' chains.")
    if n == 1:
        return Check("causality", 1, "One 'and then'. Make it 'therefore' or 'but'.")
    return Check("causality", 0, f"{n} 'and then' chains. Beats must cause or block each other.")


def check_turns(script, wpm):
    """A turn marker, a question or a 1-4 word reveal line in every 30 s window."""
    sents = sentences(script)
    per_window = max(1, int(wpm * rules.TURN_WINDOW_SECONDS / 60))
    windows, count, has_turn = [], 0, False
    for s in sents:
        low = s.lower()
        if (any(_has_phrase(low, m) for m in rules.TURN_MARKERS) or s.endswith("?")
                or len(words(s)) <= 4):
            has_turn = True
        count += len(words(s))
        if count >= per_window:
            windows.append(has_turn)
            count, has_turn = 0, False
    if count and windows and count < per_window / 2:
        windows[-1] = windows[-1] or has_turn   # a short tail belongs to the last window
    elif count:
        windows.append(has_turn)
    empty = [i for i, ok in enumerate(windows) if not ok]
    if not empty:
        return Check("turns", 2, f"A turn in each of {len(windows)} windows of 30 s.")
    spots = ", ".join(f"{i * 30}-{(i + 1) * 30} s" for i in empty)
    return Check("turns", 0 if len(empty) > 1 else 1, f"No turn in: {spots}.")


def check_scenes(script):
    n_words = max(1, len(words(script)))
    quotes = len(re.findall(r"[\"“][^\"”]+[\"”]", script))
    numbers = len(re.findall(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|"
                             r"twelve|fifteen|twenty|thirty|forty|fifty|hundred|thousand|"
                             r"a\.m\.|p\.m\.|monday|tuesday|wednesday|thursday|friday|"
                             r"saturday|sunday|night|morning)\b", script.lower()))
    need_quotes = max(2, round(4 * n_words / 500))
    need_numbers = max(2, n_words // 60)
    score = (quotes >= need_quotes) + (numbers >= need_numbers)
    return Check("scenes", score,
                 f"{quotes} lines of dialogue (want {need_quotes}+), "
                 f"{numbers} concrete times or numbers (want {need_numbers}+).")


def check_ending(script):
    ls = lines(script)
    if not ls:
        return Check("callback_end", 0, "Empty script.", True)
    last = ls[-1]
    low = " ".join(ls[-2:]).lower()
    bad = [p for p in rules.BAD_ENDING_PHRASES if _has_phrase(low, p)]
    if last.rstrip().endswith("?") or bad:
        why = "ends on a question" if last.rstrip().endswith("?") else f"uses {bad[0]!r}"
        return Check("callback_end", 0, f"Ending {why}. End on a punchline and stop.", True)
    opening = " ".join(ls[: max(2, len(ls) // 4)])
    shared = sorted(content_words(" ".join(ls[-2:])) & content_words(opening))
    if shared:
        return Check("callback_end", 2, f"Ending calls back to the opening ({', '.join(shared[:3])}).")
    return Check("callback_end", 1, "No callback: reuse a word or image from the first 20 s.")


def check_worldwide(script):
    low = script.lower()
    found = [t for t in rules.LOCAL_TERMS if _has_phrase(low, t)]
    if not found:
        return Check("worldwide", 2, "No local-only terms found.")
    swaps = "; ".join(f"{t} -> {rules.LOCAL_TERMS[t]}" for t in found)
    return Check("worldwide", 0, f"Local terms: {swaps}.")


def check_banned(script):
    low = script.lower()
    found = [p for p in rules.BANNED_PHRASES if _has_phrase(low, p)]
    if found:
        return Check("banned_words", 0, f"Banned words: {', '.join(found)}.", True)
    return Check("banned_words", 2, "No banned words.")


def check_sentences(script):
    sents = sentences(script)
    if not sents:
        return Check("sentences", 0, "No sentences.", True)
    short = sum(len(words(s)) <= rules.SENTENCE_MAX_WORDS for s in sents) / len(sents)
    contractions = len(re.findall(r"\b\w+'(s|t|re|ve|ll|d|m)\b", script.lower()))
    score = (short >= rules.SHORT_SENTENCE_SHARE) + (contractions >= 3)
    return Check("sentences", score,
                 f"{short:.0%} of sentences are {rules.SENTENCE_MAX_WORDS} words or fewer; "
                 f"{contractions} contractions.")


def check_length(script, wpm, target=rules.TARGET_SECONDS):
    seconds = len(words(script)) / wpm * 60
    lo, hi = target
    if seconds > rules.SHORTS_HARD_CAP_SECONDS:
        return Check("length", 0, f"About {seconds:.0f} s: over the {rules.SHORTS_HARD_CAP_SECONDS} s Shorts cap.", True)
    if lo <= seconds <= hi:
        return Check("length", 2, f"About {seconds:.0f} s at {wpm} wpm.")
    return Check("length", 1, f"About {seconds:.0f} s at {wpm} wpm; target is {lo}-{hi} s.")


def check_script(script, title=None, wpm=rules.DEFAULT_WPM, final_twist_words=(),
                 target=rules.TARGET_SECONDS):
    """Run every text check. Returns a list of Check."""
    title = title if title is not None else (lines(script)[0] if lines(script) else "")
    checks = [check_hook(script, title)]
    spoiler = check_spoiler(title, final_twist_words)
    if spoiler:
        checks[0] = spoiler
    checks += [
        check_and_then(script),
        check_turns(script, wpm),
        check_scenes(script),
        check_ending(script),
        check_worldwide(script),
        check_banned(script),
        check_sentences(script),
        check_length(script, wpm, target),
    ]
    return checks
