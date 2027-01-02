"""Combine all checks into one report and an honest verdict.

What the score means: it rates how well a story follows craft rules that research
links to attention and enjoyment. It does NOT predict views. Before posting, the
biggest known driver of views is the account's own audience size (TikTok
popularity studies, 2022 and 2026), which a script can't change. Once our own
retention data is in (calibrate.py), the report also shows what our past videos
with a similar score actually kept.
"""

from dataclasses import dataclass, field

from . import rules


@dataclass
class Report:
    sheet: dict                    # sheet key -> (score or None, notes)
    extras: list                   # non-sheet checks (length, banned words, video)
    hard_fails: list
    weakest_fix: str = ""
    calibration: dict = field(default_factory=dict)

    @property
    def checked(self):
        return [k for k, (s, _) in self.sheet.items() if s is not None]

    @property
    def total(self):
        return sum(s for s, _ in self.sheet.values() if s is not None)

    @property
    def complete(self):
        return len(self.checked) == len(rules.SHEET)

    @property
    def verdict(self):
        if self.hard_fails:
            return "FIX"
        if not self.complete:
            return "PARTIAL"
        return "PASS" if self.total >= rules.PASS_SCORE else "REWRITE"

    def expected_retention(self):
        cal = self.calibration
        if not self.complete or cal.get("n", 0) < cal.get("min_n", 20):
            return None
        return cal["slope"] * self.total + cal["intercept"]

    def text(self):
        out = [f"Verdict: {self.verdict}   Craft score: {self.total}/{2 * len(self.checked)}"
               f" ({len(self.checked)} of {len(rules.SHEET)} sheet items checked; ship at {rules.PASS_SCORE}/24)"]
        for key, label in rules.SHEET.items():
            score, notes = self.sheet[key]
            mark = "--" if score is None else f"{score}/2"
            out.append(f"  [{mark}] {label}" + (f": {' | '.join(notes)}" if notes else ""))
        if self.extras:
            out.append("Other checks:")
            out += [f"  [{c.score}/2] {c.item}: {c.note}" for c in self.extras]
        if self.hard_fails:
            out.append("Must fix before posting:")
            out += [f"  - {c.item}: {c.note}" for c in self.hard_fails]
        if self.weakest_fix:
            out.append(f"Best single fix: {self.weakest_fix}")
        exp = self.expected_retention()
        if exp is not None:
            cal = self.calibration
            out.append(f"Our past videos with this score kept about {exp:.0f}% average viewed "
                       f"(fit on {cal['n']} videos, r = {cal['r']:.2f}). An estimate, not a promise.")
        else:
            out.append("No view estimate yet: it needs 20+ of our own posted videos with retention data.")
        out.append("This rates story craft. It can't guarantee views: reach also depends on the "
                   "account's audience, timing and luck.")
        return "\n".join(out)


def build(text_checks=(), plan_checks=(), judge_checks=(), other_checks=(), weakest_fix="",
          calibration=None):
    """Each sheet item takes the LOWEST score any source gave it (strict on purpose)."""
    sheet = {k: (None, []) for k in rules.SHEET}
    extras, hard = [], []
    for c in [*text_checks, *plan_checks, *judge_checks, *other_checks]:
        if c.hard_fail:
            hard.append(c)
        if c.item in sheet:
            score, notes = sheet[c.item]
            sheet[c.item] = (c.score if score is None else min(score, c.score), notes + [c.note])
        else:
            extras.append(c)
    return Report(sheet, extras, hard, weakest_fix, calibration or {})
