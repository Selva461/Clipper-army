"""Words that must never be burned into a clip, and moments that must never be posted.

A hate slur in a clip can get the account struck (and it hurts people), so a moment whose
speech contains one is skipped, and QA fails any render whose captions still contain one.
Softer words that big streamers use all the time are only masked in the captions ("N****"),
the way most clip channels handle them. The audio is untouched: the clip is either clean
enough to post, or it isn't made at all.
"""
from __future__ import annotations

import re

# skip the clip: slurs used as hate (variants with repeated letters / digit swaps included)
REJECT = [r"n+[i1!]+g+[e3]+r+s?", r"n+[i1!]+g{2,}[e3]+r+[sz]?", r"f+[a@]+g+[o0]+t+s?", r"f+[a@]+g{2,}[o0]+t+s?",
          r"k+[i1]+k+[e3]+s?", r"ch+[i1]+n+k+s?(?!\s+in\s+\w+\s+armou?r)", r"sp+[i1]+c+s?", r"wetbacks?",
          r"tr+[a@]+n+n+(?:y|ies)",
          r"g+[o0]{2,}k+s?", r"ragheads?", r"towelheads?", r"beaners?"]
# mask in captions only
MASK = [r"n+[i1!]+g+(?:g+)?(?:a+h?|uh|az|as)s?", r"retard(?:ed|s)?", r"dykes?"]

_reject = re.compile(r"\b(?:" + "|".join(REJECT) + r")\b", re.I)
_any = re.compile(r"\b(?:" + "|".join(REJECT + MASK) + r")\b", re.I)


def slur(text: str | None) -> str | None:
    """The first hate slur in the text, masked (for logs), or None."""
    m = _reject.search(text or "")
    return mask(m.group()) if m else None


def mask(text: str | None) -> str:
    return _any.sub(lambda m: m.group()[0] + "*" * (len(m.group()) - 1), text or "")


def unsafe_in(lines: list[dict], a: float, b: float) -> str | None:
    """Why the stretch [a, b] (stream time) must not be posted, or None."""
    for ln in lines:
        if ln["end"] >= a and ln["start"] <= b:
            w = slur(ln["text"])
            if w:
                return f"a slur ({w}) is said in the clip"
    return None
