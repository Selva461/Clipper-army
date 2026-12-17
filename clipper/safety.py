"""Words that must never be burned into a clip, and moments that must never be posted.

A hate slur in a clip can get the account struck (and it hurts people), so a moment whose
speech contains one is skipped, and QA fails any render whose captions still contain one.
Softer words that big streamers use all the time are only masked in the captions ("N****"),
the way most clip channels handle them, and bleep.py beeps the same words in the audio.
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


# Re-streamed TV sports (Avles 30 Nov: Jynxzi watching Man Utd v Brentford highlights). League footage is
# Content ID'd within minutes, so a broadcast in the titles = skip before download; in the speech = warn.
LEAGUE = re.compile(r"\b(premier league|champions league|europa league|la ?liga|serie a|bundesliga|ligue 1|"
                    r"fa cup|carabao cup|mls|nfl|nba|nhl|mlb|world cup|copa am[eé]rica|super bowl)\b", re.IGNORECASE)
SHOWN = re.compile(r"\b(highlights?|full match|full game|watch ?party|watch ?along|live ?stream of|"
                   r"re-?broadcast|co-?stream(?:ing)?)\b", re.IGNORECASE)
CLUB = re.compile(r"\b(arsenal|aston villa|bournemouth|brentford|brighton|burnley|chelsea|crystal palace|everton|"
                  r"fulham|leeds|liverpool|man(?:chester)? city|man(?:chester)? united|man utd|newcastle|"
                  r"nottingham forest|sunderland|tottenham|west ham|wolves|real madrid|barcelona|atletico|bayern|"
                  r"dortmund|psg|juventus|inter milan|ac milan|napoli|benfica|ajax|celtic|inter miami|al nassr)\b", re.IGNORECASE)
CALL = re.compile(r"\b(free kick|corner kick|yellow card|red card|offside|penalty kick|goal kick|stoppage time|"
                  r"injury time|equali[sz]er|goalkeeper|kick-?off|touchdown|field goal|first down|three-pointer)\b", re.IGNORECASE)


def tv_broadcast(titles: str | None, speech: str | None = None) -> str | None:
    """Why this looks like a re-streamed TV sports broadcast, else None.
    Titles: a league or club named next to 'highlights' / 'full match' / 'watch party'.
    Speech: commentary - two leagues/clubs, or one plus a referee/commentator call."""
    t = titles or ""
    if SHOWN.search(t) and (LEAGUE.search(t) or CLUB.search(t)):
        return f"TV sports broadcast in the title ({(LEAGUE.search(t) or CLUB.search(t)).group(0)})"
    s = speech or ""
    named = {m.group(0).lower() for rx in (LEAGUE, CLUB) for m in rx.finditer(s)}
    if len(named) >= 2 or (named and CALL.search(s)):
        return "sounds like TV sports commentary (" + ", ".join(sorted(named)[:3]) + ")"
    return None
