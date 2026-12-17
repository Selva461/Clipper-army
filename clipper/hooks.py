"""Hook engine: several hook lines per clip, scored, the best one goes on screen from frame 0.

Where each rule comes from (your research files):
  McKeaveney 5-layer hook   base claim + BOLD claim + PAYOFF + NUMBER + CREDIBILITY. Each layer is scored.
                            Over-stacking (4+ layers) loses points: his own comments said simple sometimes wins.
  Hormozi 50-5-3            8 verbal hook types (label, question, conditional, command, statement, list,
                            narrative, exclamation); "no generic lines"; "no fake numbers"; 12 words max;
                            if two hooks are the same angle, keep one. 40 proven : 10 experimental, so every
                            5th clip tries a hook TYPE your lessons haven't proven yet (explore vs exploit).
  Creator Cloning           tension in the title; packaging first: a clip with no decent hook is skipped.
  $4M Prediction / lessons  hook types your own numbers PROVE get a boost, REFUTED ones get a penalty.

Honesty rule (hard): a hook may only use numbers and claims that are in the moment's own facts
(clip counts, views, rewatch data, year, what was said). A number that isn't in the facts = -4 points,
which in practice means it never wins.

  python -m clipper hooks posts/2026-11-29/01_speed_...            list the scored options of a clip
  python -m clipper hooks posts/2026-11-29/01_speed_... --use 2    re-render with option 2 (second run /
                                                                  trial reel with a new first line, CLIP DROP)
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import DATA_DIR, ClipperError, read_json, write_json

TYPES = ("label", "question", "conditional", "command", "statement", "list", "narrative", "exclamation", "quote")
GENERIC = re.compile(r"\b(you won'?t believe|wait for it|wait till the end|watch till the end|crazy moment|insane "
                     r"moment|must watch|gone wrong|omg|so funny|funny moment|best moment|epic moment|not clickbait)\b", re.I)
TENSION = re.compile(r"\b(vs\.?|versus|bet|bets|almost|nearly|first time|finally|caught|refuses?|can'?t|won'?t|"
                     r"never|lost|loses|wins?|fails?|breaks?|banned|exposed|confronts?|challenge[sd]?|tries|tried|"
                     r"accident(ally)?|instead|but|until|after|before|realizes?|wrong|right)\b", re.I)
BOLD = re.compile(r"\b(best|most|worst|first|only|never|ever|biggest|craziest|fastest|hardest|every)\b", re.I)
PAYOFF = re.compile(r"\b(wins?|loses?|gets?|breaks?|finds?|catches?|beats?|saves?|ends?|cries|screams|explodes|"
                    r"crashes|escapes?|meets?|reacts?|discovers?|scores?|finishes|dies)\b", re.I)
CRED = re.compile(r"\b(clipped|clips|watched|rewatched|viewers|chat|replayed|million|views)\b", re.I)


# ----------------------------------------------------------------------------- facts
def facts(m: dict) -> dict:
    fame = m.get("fame") or {}
    who = (m.get("streamer") or "").strip()
    short = who.split()[0] if who else ""
    if short.lower() in ("ishowspeed",):
        short = "Speed"
    nums = {str(int(v)) for v in fame.values() if isinstance(v, (int, float)) and v >= 1}
    nums |= {_fmt(v) for v in fame.values() if isinstance(v, (int, float)) and v >= 1000}
    year = (m.get("source_date") or "")[:4]
    text = " ".join([*(m.get("crowd_titles") or []), m.get("quote") or "", m.get("hook") or "", m.get("why") or ""])
    nums |= set(re.findall(r"\d+(?:\.\d+)?[KkMm]?", text))
    if year:
        nums.add(year)
    return {"who": who, "short": short or who, "type": m.get("type") or "", "fame": fame, "year": year,
            "archive": m.get("source_kind") == "archive",
            "titles": [t for t in (m.get("crowd_titles") or []) if t and not stream_title(t, m.get("vod_title"))],
            "quote": (m.get("quote") or "").strip().strip('"'),
            "quote_ok": "lip-sync" in (m.get("hook_source") or "") or bool(m.get("quote_checked")), "llm_hook": (m.get("hook") or "").strip()
            if m.get("hook_source") == "llm" else "", "numbers": nums, "text": text}


# a viewer clip named after the whole STREAM, not the moment (1 Dec: "UNLOCKED ALL GTA 6 CHEATS 😈 + ELITE REACTS +
# BACK FROM AMSTERDAM" became an Instagram caption): "+"/"|" chains, [689/730], @ / w/ / !commands, Day 12, Ep 3
STREAM_TITLE = re.compile(r"\s[+|]\s|\[\d+/\d+\]|(?<!\w)@\w|\bw/\s|(?<!\w)!\w|\b(day|ep|episode)\s*\d+", re.I)


def stream_title(t: str, vod_title: str | None = None) -> bool:
    t = " ".join((t or "").split())
    return bool(STREAM_TITLE.search(t)) or len(t) > 70 or bool(vod_title and t.lower() == " ".join(vod_title.split()).lower())


def _fmt(n: float) -> str:
    n = float(n)
    return f"{n / 1e6:.1f}M".replace(".0M", "M") if n >= 1e6 else f"{n / 1e3:.1f}K".replace(".0K", "K")


def htype(h: str) -> str:
    s = h.strip()
    low = s.lower()
    if s.startswith('"') or re.match(r"^[\w .']{2,24}: \"", s):
        return "quote"
    if s.endswith("?"):
        return "question"
    if re.match(r"^\d", s):
        return "list"
    if low.startswith("if "):
        return "conditional"
    if re.match(r"^(stop|watch|never|don'?t|look|listen)\b", low):
        return "command"
    if s.endswith("!"):
        return "exclamation"
    if re.match(r"^(when|so|this is what happens|the day|that time)\b", low):
        return "narrative"
    if re.match(r"^[\w .']{2,24}: ", s) or re.match(r"^[\w .']{2,24} in \d{4}:", s):
        return "label"
    return "statement"


# --------------------------------------------------------------------------- scoring
def _lesson_boost(kind: str) -> tuple[float, str | None]:
    f = DATA_DIR / "lessons.json"
    if not f.exists():
        return 0.0, None
    try:
        rows = [t for v in read_json(f).values() if isinstance(v, dict) for t in v.get("features", [])]
    except Exception:
        return 0.0, None
    for t in rows:
        if t.get("feature") == f"hook type {kind}":
            if t["label"] == "PROVEN":
                return 1.5, f"your numbers: {kind} hooks are PROVEN ({t['lift']}x)"
            if t["label"] == "REFUTED":
                return -1.5, f"your numbers: {kind} hooks are REFUTED ({t['lift']}x)"
    return 0.0, None


def niche_patterns() -> dict:
    """Creator Cloning / Propaganda 'tear down the winners': which hook TYPES the outlier clips in your
    niche use (data/outliers.csv from `python -m clipper outliers` / `learn`), vs the rest. Copies the
    structure, never the words."""
    import csv as _csv
    f = DATA_DIR / "outliers.csv"
    rows = []
    if f.exists():
        try:
            rows = list(_csv.DictReader(f.open(encoding="utf-8")))
        except Exception:
            rows = []
    def first(r):
        return re.split(r"[\n#]", r.get("caption") or "")[0].strip()[:90]
    hot = [r for r in rows if float(r.get("outlier_score") or 0) >= 3 and first(r)]
    rest = [r for r in rows if float(r.get("outlier_score") or 0) < 3 and first(r)]
    hot, rest = hot + _ref("winner"), rest + _ref("flop")
    if len(hot) < 5 or len(rest) < 5:
        return {"boost": {}, "examples": [first(r) for r in hot[:10]]}
    boost = {}
    for t in TYPES:
        a = sum(htype(first(r)) == t for r in hot) / len(hot)
        b = sum(htype(first(r)) == t for r in rest) / len(rest)
        if a >= 0.15 and a >= 1.5 * max(b, 0.02):
            boost[t] = round(a / max(b, 0.02), 1)
    hot.sort(key=lambda r: -float(r.get("outlier_score") or 0))
    return {"boost": boost, "examples": [first(r) for r in hot[:10]]}


_NICHE = None


def _ref(kind: str) -> list[dict]:
    """Your Meta AI research (config/reference_reels.json): winners vs flops, likes as the stand-in for views."""
    from .common import CONFIG_DIR
    f = CONFIG_DIR / "reference_reels.json"
    if not f.exists():
        return []
    try:
        return [{"caption": r.get("caption") or r["first_text"], "outlier_score": 3 if kind == "winner" else 0}
                for r in read_json(f).get("reels", []) if r.get("kind") == kind and (r.get("caption") or r.get("first_text"))]
    except Exception:
        return []


def reference_structures() -> tuple[list[str], list[str]]:
    from .common import CONFIG_DIR
    f = CONFIG_DIR / "reference_reels.json"
    try:
        d = read_json(f) if f.exists() else {}
    except Exception:
        d = {}
    return d.get("winner_structures") or [], d.get("flop_structures") or []


EMOTION = re.compile(r"\b(froze|panick\w*|terrified|scared|shocked|shook|lost it|broke down|crie[sd]|crying|"
                     r"rage[ds]?|raging|furious|mad|angry|screamed|screaming|begg\w*|regret\w*|embarrass\w*|"
                     r"nervous|heartbroken|speechless|couldn'?t stop laughing|losing it|freaked|freaking|"
                     r"desperate|devastated|humiliat\w*|stunned)\b", re.I)


def score(h: str, f: dict, source: str = "template") -> tuple[float, list[str]]:
    from .safety import slur
    from .styles import names_streamer
    why: list[str] = []
    s = 5.0
    words = re.findall(r"[\w'’]+", h)
    n = len(words)
    if slur(h):
        return -99.0, ["slur"]
    if f["who"] and names_streamer(f["who"], " ".join(h.split()[:2])):
        s += 0.5; why.append("+ name first (most winners in your Meta AI research lead with the name)")
    if re.match(r"^\s*(top\s*\d+|ranking)\b", h, re.I):
        s -= 1.0; why.append("- 'Top N / Ranking' is the most common flop in your research (saturated)")
    if f["who"] and names_streamer(f["who"], h):
        s += 1.5; why.append("+ says who")
    else:
        s -= 1.0; why.append("- doesn't say who")
    if 4 <= n <= 10:
        s += 1.5; why.append("+ 4-10 words")
    elif n <= 12:
        s += 0.5
    elif n > 14:
        s -= 2.0; why.append("- too long to read in 1.5 s")
    if n < 3:
        s -= 2.0; why.append("- too short to say anything")
    if TENSION.search(h):
        s += 1.5; why.append("+ tension")
    if EMOTION.search(h):  # Adley Kinsman: every hook = curiosity gap + an emotional response
        s += 1.0; why.append("+ names a feeling")
    h_nogame = re.sub(r"\bgta\s*\d+\b", "GTA", h, flags=re.I)
    layers = [k for k, rx in (("bold", BOLD), ("payoff", PAYOFF), ("number", re.compile(r"\d")), ("credibility", CRED))
              if rx.search(h_nogame)]
    s += 0.75 * len(layers)
    if layers:
        why.append("+ layers: " + ", ".join(layers))
    if len(layers) >= 4:
        s -= 1.0; why.append("- over-stacked")
    caps_words = [w for w in words[1:] if w[:1].isupper() and w.lower() not in (f["short"] or "").lower()]
    if caps_words or re.search(r"\d", h):
        s += 1.0; why.append("+ specific")
    if GENERIC.search(h):
        s -= 3.0; why.append("- generic phrase")
    fake = [x for x in re.findall(r"\d+(?:\.\d+)?[KkMm]?", h)
            if x not in f["numbers"] and x.upper() not in f["numbers"] and not re.search(rf"gta\s*{x}\b", h, re.I)]
    if fake:
        s -= 4.0; why.append(f"- number not in the facts ({', '.join(fake)})")
    letters = [c for c in h if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        s -= 1.0; why.append("- all caps")
    if len(h) > 60:
        s -= 1.0; why.append("- over 60 characters")
    if source in ("viewer title", "layered"):
        s += 1.0; why.append("+ built on what a viewer wrote")
        if not TENSION.search(h):
            s -= 1.5; why.append("- reads like a label (no tension)")
    if re.search(r"\b\d{1,2}:\d{2}\b|\b\d{1,3}(?:\+\d{1,2})?['’′]|\b(full|half)[- ]?time\b", h, re.I):
        s -= 4.0; why.append("- stream clock / match minute (not a hook)")
    if f["archive"] and re.search(r"\b(today|just|live|now)\b", h, re.I):
        s -= 4.0; why.append("- old clip worded as new")
    global _NICHE
    if _NICHE is None:
        _NICHE = niche_patterns()
    if htype(h) in _NICHE["boost"]:
        s += 0.75; why.append(f"+ outliers in your niche use {htype(h)} hooks ({_NICHE['boost'][htype(h)]}x)")
    b, note = _lesson_boost(htype(h))
    if b:
        s += b; why.append(("+ " if b > 0 else "- ") + note)
    return round(s, 2), why


# ---------------------------------------------------------------------------- options
def _clean(t: str) -> str:
    from .captions import _fixes
    for k, v in [kv for kv in _fixes().items() if " " in kv[0]]:  # "gta 6" -> "GTA 6", "kai cenet" -> "Kai Cenat" (config/caption_fixes.json)
        t = re.sub(rf"\b{re.escape(k)}\b", v, t or "", flags=re.I)
    t = re.sub(r"\bgta\b", "GTA", t or "", flags=re.I)
    t = re.sub(r"https?://\S+", "", t or "")
    t = re.sub(r"^\s*\(?\d{1,2}(:\d{2}){1,2}\)?\s*[-–:|]*\s*", "", t)
    t = re.sub(r"\(?\b\d{1,2}(?::\d{2}){1,2}\b\)?", " ", t)  # no stream clock anywhere in a hook
    t = re.sub(r"\s+", " ", t).strip(" -–|")
    return t[:1].upper() + t[1:] if t else t


def templates(f: dict) -> list[tuple[str, str]]:
    """Layered hooks built only from facts. (text, source)"""
    out: list[tuple[str, str]] = []
    who, fame = f["short"], f["fame"]
    from .styles import names_streamer
    for t in f["titles"][:4]:
        t = _clean(t)
        if not t or len(t.split()) < 3:
            continue
        base = t if names_streamer(f["who"], t) else f"{who}: {t}"
        out.append((base, "viewer title"))
        # no "(N people clipped it)" / "(X views on the clips)": a count is a label, not tension (Avles 30 Nov)
        if f["archive"] and f["year"]:
            out.append((f"{who} in {f['year']}: {t}", "layered"))
    if f["quote"] and f["quote_ok"] and 4 <= len(f["quote"].split()) <= 14:  # only lip-sync-checked quotes
        out.append((f'{who}: "{f["quote"]}"', "quote"))
    # no "Pause the exact second X reacts" / "The most rewatched X moment" (Avles 30 Nov): the same line on every
    # clip says nothing about THIS moment. Every hook must name the specific thing that happens.
    if f["llm_hook"]:
        out.append((f["llm_hook"], "ai"))
    return out


LLM_SYSTEM = """You write the on-screen hook line for a short vertical clip of a livestream moment.
The hook is NOT a label or a summary: it sets up tension so the viewer has to watch to see what happens.
Good: "Speed thought he was safe on his own boat" / "Ronaldo fan Speed watches Spain vs Portugal" /
"xQc had no idea who was in that car". Bad: "Finnish leech and his crew snipe speed on a boat" (tells it all),
"IShowSpeed: 1-0 Merino goal 2:06:15 Full-time whistle 2:14:55" (a timestamp list).
Rules:
- Use ONLY the facts given. Never invent numbers, quotes, results or claims. If a fact is missing, don't use it.
- 5-10 words. It must make sense with the sound OFF. Name the streamer (short name is fine). The strange or
  tense part (the stake) must come in the FIRST 6-7 words, not at the end. Specific, with tension (what's at stake, what goes wrong,
  who vs who, what they don't know yet).
- Do NOT reveal the punchline: the viewer must watch to see it.
- No timestamps, no stream clock, no goal minutes, no "full time" / "half time". For sports, name only the match
  ("Spain vs Portugal") and only if the facts say who played.
- No generic lines ("you won't believe", "wait for it", "crazy moment", "insane").
- One hook per type: label, question, conditional, statement, list, narrative, exclamation, command.
  Skip a type if it would need an invented fact. Two hooks with the same angle: keep one.
- Each hook needs a curiosity gap AND a feeling (froze, panicked, lost it, begged, regretted...) when the facts
  support it. Never invent a feeling the clip doesn't show.
- TEMPLATES: every hook must be one of the templates you are given, with its [slots] filled from the facts.
  You may change at most 2-3 other words so it reads naturally. Never write a hook from scratch.
- Every hook must be a complete, natural English sentence. If a template does not fit the facts, skip it.
  Never paste a viewer title into a slot; say what happens in your own words.
Return JSON: {"hooks": [{"template": "...", "type": "...", "text": "..."}]}"""


# Your fixed hook templates (Avles: "always a generic template, slightly edited by AI"). The AI picks one,
# fills the [slots] from the facts and may change a couple of words; anything that drifts away is dropped.
# Edit config/hook_templates.json to change them.
HOOK_TEMPLATES = [
    "[who] thought [situation]",
    "[who] had no idea [what was coming]",
    "[who] wasn't ready for [thing]",
    "Nobody warned [who] about [thing]",
    "[who] tried to [action]",
    "[who] didn't expect [thing]",
    "[fan/role] [who] watches [match or event]",
    "This is why [who] [does something]",
    "[who] vs [opponent]",
    "[who] got caught [doing something]",
]


def hook_templates() -> list[str]:
    from .common import CONFIG_DIR
    f = CONFIG_DIR / "hook_templates.json"
    try:
        t = [x for x in read_json(f).get("templates", []) if isinstance(x, str) and x.strip()]
        return t or HOOK_TEMPLATES
    except (OSError, ValueError, AttributeError):
        return HOOK_TEMPLATES


def _fixed_words(t: str) -> list[str]:
    return [w for w in re.findall(r"[a-z']+", re.sub(r"\[[^\]]*\]", " ", t.lower()))]


def follows_template(h: str, templates: list[str]) -> str | None:
    """The template this hook is a light edit of (most of its fixed words kept, in order), else None."""
    words = re.findall(r"[a-z']+", h.lower())
    best, best_share = None, 0.0
    for t in templates:
        fw = _fixed_words(t)
        if not fw:
            continue
        i, kept = 0, 0
        for w in fw:  # in order
            try:
                i = words.index(w, i) + 1
                kept += 1
            except ValueError:
                pass
        share = kept / len(fw)
        if share > best_share:
            best, best_share = t, share
    return best if best_share >= 0.6 else None


# Slots after these words need a full clause ("Speed thought HE WAS safe"), not a noun ("...thought changing the score").
CLAUSE_AFTER = ("thought", "idea", "when", "if", "after", "why")
_VERBISH = re.compile(r"^(is|was|were|are|am|be|been|had|has|have|did|does|do|could|would|will|can|can't|won't|"
                      r"didn't|wasn't|weren't|isn't|got|went|came|saw|said|left|lost|won|ran|fell|took|made)$|ed$")


def broken_hook(text: str, template: str, titles: list[str]) -> str | None:
    """Why an AI hook should be dropped (bad grammar in a clause slot, or a viewer title pasted in), else None."""
    words = re.findall(r"[a-z0-9']+", text.lower())
    fixed = _fixed_words(template)
    slot = [w for w in words if w not in fixed]
    last_fixed = next((w for w in reversed(fixed) if w in words), None)
    if last_fixed in CLAUSE_AFTER and template.rstrip().endswith("]"):
        tail = words[len(words) - words[::-1].index(last_fixed):]
        if not any(_VERBISH.search(w) for w in tail):
            return "not a full sentence"
    body = slot[1:] if slot else []  # the first slot word is usually the streamer's name
    if not body:
        return "names no specific moment"
    if len(body) >= 3:
        for t in titles:
            tw = " ".join(re.findall(r"[a-z0-9']+", t.lower()))
            run = " ".join(body)
            if run and (run in tw or sum(w in tw.split() for w in body) / len(body) >= 0.8):
                return "copies a viewer title"
    return None


# Hook templates already used in this run (one daily run = one batch): each one ONCE per batch (Avles 30 Nov).
_TEMPLATE_USES: dict[str, int] = {}
MAX_TEMPLATE_USES = 1


def llm_options(f: dict) -> list[tuple[str, str]]:
    from .llm import ask, available, parse_json
    if not available():
        return []
    facts_txt = (f"Streamer: {f['who']} (short name {f['short']})\nMoment type: {f['type'] or '?'}\n"
                 f"Old classic from: {f['year'] if f['archive'] else 'no, it is from this week'}\n"
                 f"What viewers titled their clips: {' | '.join(f['titles'][:5]) or '-'}\n"
                 f"What the streamer said just before: {f['quote'] or '-'}\n"
                 f"Numbers you may use: {', '.join(sorted(f['numbers'])) or 'none'}\n"
                 f"Crowd facts: {f['fame'] or '-'}")
    tpls = hook_templates()
    facts_txt += "\n\nTEMPLATES (use one per hook, fill the [slots]):\n" + "\n".join(f"- {t}" for t in tpls)
    win, flop = reference_structures()
    if win:
        facts_txt += ("\n\nStructures that won on clip pages this month: " + " | ".join(win[:8]) +
                      "\nStructures that flopped (avoid): " + " | ".join(flop[:4]))
    ex = niche_patterns()["examples"]
    if ex:  # Creator Cloning: keep the STRUCTURE and tension of what's winning now, swap every word
        facts_txt += ("\n\nOpening lines of this week's outlier clips in the niche (copy the STRUCTURE only, "
                      "never the words or their facts):\n" + "\n".join(f"- {e}" for e in ex[:8]))
    try:
        got = parse_json(ask(LLM_SYSTEM, facts_txt, max_tokens=2000))
        out = []
        for h in got.get("hooks") or []:
            text = str(h.get("text") or "").strip().strip('"')
            t = follows_template(text, tpls) if text else None
            if not t:  # drifted away from every template -> dropped
                continue
            why = broken_hook(text, t, f.get("titles") or [])
            if why:
                print(f"  (AI hook dropped, {why}: {text!r})")
                continue
            out.append((text, "ai"))
        return out
    except ClipperError as e:
        print(f"  (AI hooks skipped: {str(e)[:80]})")
        return []


def _same_angle(a: str, b: str) -> bool:
    wa = {w for w in re.findall(r"[a-z0-9]+", a.lower()) if len(w) > 3}
    wb = {w for w in re.findall(r"[a-z0-9]+", b.lower()) if len(w) > 3}
    return bool(wa and wb) and len(wa & wb) / min(len(wa), len(wb)) >= 0.8


KEEP_CAPS = {"GTA", "NBA", "NFL", "UFC", "WWE", "USA", "UK", "AI", "TV", "IRL", "CEO", "OG", "NPC", "FPS", "ID", "DJ",
             "MVP", "GOAT", "ESPN", "FIFA", "PC", "VR", "RP", "OK", "LA", "NYC", "POV", "MMA"}


def tidy_case(text: str, names=()) -> str:
    """Casing without AI (Avles 30 Nov: proper capitals, sentence case): SHOUTED words go lower case
    (capital again at the start or after ':'), streamer names get their own spelling, '????' -> '?'.
    Acronyms (GTA, NBA), words with digits (N3on, NICKEH30) and single letters (W, I) are kept."""
    text = re.sub(r"\s+([?!])", r"\1", re.sub(r"([?!])\1+", r"\1", text))
    proper = {w.lower(): w for n in names if n for w in str(n).split()}

    def fix(mt):
        w = mt.group(0)
        if w.lower() in proper:
            return proper[w.lower()]
        if len(w) < 2 or not w.isupper() or w in KEEP_CAPS or any(c.isdigit() for c in w):
            return w
        before = text[:mt.start()].rstrip()
        return w.lower().capitalize() if not before or before[-1] in ":.!?" else w.lower()
    return re.sub(r"[^\W_]+", fix, text)


def options(m: dict, use_llm: bool = True) -> list[dict]:
    f = facts(m)
    raw = templates(f) + (llm_options(f) if use_llm else [])
    out: list[dict] = []
    for text, src in raw:
        text = tidy_case(re.sub(r"\s+", " ", text).strip(), [m.get("streamer")])
        if not text:
            continue
        sc, why = score(text, f, src)
        if src == "ai":  # only template-following AI hooks get here (llm_options drops the rest)
            sc, why = round(sc + 2.0, 2), why + ["+ your hook template, filled by AI"]
        opt = {"text": text, "type": htype(text), "source": src, "score": sc, "why": why}
        dup = next((o for o in out if o["text"].lower() == text.lower()
                    or (src == "ai" and o["source"] == "ai" and _same_angle(o["text"], text))), None)
        if dup:
            if sc > dup["score"]:
                out[out.index(dup)] = opt
            continue
        out.append(opt)
    out.sort(key=lambda o: -o["score"])
    return stranger_check(out) if use_llm else out


STRANGER = ("Each numbered line is the on-screen text of a short clip, seen by someone who has never watched this "
            "streamer, with the sound off. Mark a line unclear if that person would not understand it: inside jokes, "
            "community slang, made-up or misspelled words, unexplained numbers or percentages, game jargon. "
            "Also fix capital letters: names of people, streamers, games, teams and places capitalised, the rest "
            "sentence case. Change ONLY letter case, never a word, letter or symbol; leave lines that are fine out. "
            'Reply only JSON: {"unclear": {"id": "short reason"}, "case": {"id": "the line with fixed capitals"}}')
UNCLEAR = 4.0


def recase(old: str, new: str) -> str:
    """The AI's capitalisation of `old`, only if it changed nothing but letter case and isn't SHOUTING."""
    new = str(new or "")
    if new == old or new.lower() != old.lower() or len(new) != len(old):
        return old
    letters = [c for c in new if c.isalpha()]
    caps = sum(c.isupper() for c in letters) / max(len(letters), 1)
    return old if caps > 0.6 and caps > sum(c.isupper() for c in old if c.isalpha()) / max(len(letters), 1) else new


def stranger_check(opts: list[dict]) -> list[dict]:
    """ONE AI call: hooks a stranger wouldn't get ("Jynxzi's bottom 4% Krillion run", Avles 30 Nov) lose
    UNCLEAR points, so a clear option wins, and names get proper capitals ("1 of 1 ashtan genty" ->
    "1 of 1 Ashtan Genty"). Never drops or rewords a hook; no AI or a bad answer = unchanged."""
    from .llm import ask, available, parse_json
    if not opts or not available():
        return opts
    try:
        got = parse_json(ask(STRANGER, "\n".join(f"{i}. {o['text']}" for i, o in enumerate(opts)), max_tokens=300))
        bad = {int(k): str(v)[:60] for k, v in (got.get("unclear") or {}).items() if 0 <= int(k) < len(opts)}
        case = {int(k): v for k, v in (got.get("case") or {}).items() if 0 <= int(k) < len(opts)}
    except (ClipperError, AttributeError, TypeError, ValueError) as e:
        print(f"  (stranger check skipped: {str(e)[:80]})")
        return opts
    out = [dict(o, score=round(o["score"] - UNCLEAR, 2), why=[*o["why"], f"- a stranger wouldn't get it ({why})"])
           if (why := bad.get(i)) is not None else o for i, o in enumerate(opts)]
    out = [dict(o, text=recase(o["text"], case[i])) if i in case else o for i, o in enumerate(out)]
    return sorted(out, key=lambda o: -o["score"])


def choose(m: dict, idx: int, cfg: dict) -> tuple[str | None, list[dict], str]:
    """-> (hook, all options best first, 'best' | 'experimental' | 'none')."""
    opts = options(m, use_llm=cfg.get("hook_llm", cfg.get("use_llm", True)))  # hooks can use AI while the judge stays off
    if not opts:
        return None, [], "none"
    def tpl(o):
        return follows_template(o["text"], hook_templates()) if o["source"] == "ai" else None
    fresh = [o for o in opts if not tpl(o) or _TEMPLATE_USES.get(tpl(o), 0) < MAX_TEMPLATE_USES]
    opts = fresh + [o for o in opts if o not in fresh]  # an overused template goes to the back, never lost
    best = opts[0]
    every = int(cfg.get("hook_explore_every", 5) or 0)  # Hormozi 40:10 -> 1 in 5 tries an unproven type
    if every and idx % every == 0:
        proven = {t["feature"][10:] for v in (read_json(DATA_DIR / "lessons.json").values()
                                             if (DATA_DIR / "lessons.json").exists() else []) if isinstance(v, dict)
                  for t in v.get("features", []) if t["feature"].startswith("hook type ") and t["label"] == "PROVEN"}
        alt = next((o for o in opts[1:] if o["type"] != best["type"] and o["type"] not in proven
                    and o["score"] >= best["score"] - 2.0), None)
        if alt:
            if tpl(alt):
                _TEMPLATE_USES[tpl(alt)] = _TEMPLATE_USES.get(tpl(alt), 0) + 1
            return alt["text"], opts, "experimental"
    if tpl(best):
        _TEMPLATE_USES[tpl(best)] = _TEMPLATE_USES.get(tpl(best), 0) + 1
    return best["text"], opts, "best"


# -------------------------------------------------------------------------------- cli
def add_args(p) -> None:
    p.add_argument("folder", help="a clip folder (posts/<day>/<clip>)")
    p.add_argument("--use", type=int, help="re-render this clip with hook option N (1 = best)")
    p.add_argument("--fresh", action="store_true", help="write new options now (AI if a key is in .env) and save them")


def run(args):
    folder = Path(args.folder)
    post = read_json(folder / "post.json")
    opts = post.get("hook_options") or []
    if getattr(args, "fresh", False):
        from .llm import describe
        print(f"  AI: {describe()}")
        opts = options(post, use_llm=True)
        post["hook_options"] = opts
        write_json(folder / "post.json", post)
    if not opts:
        raise ClipperError("this clip has no hook options (made before the hook engine)")
    if not args.use:
        print(f"  on screen now: {post.get('hook')}")
        for i, o in enumerate(opts, 1):
            print(f"  {i}. [{o['score']:>5}] {o['type']:11} {o['text']}\n        {'; '.join(o['why'])}")
        return opts
    o = opts[args.use - 1]
    from .render import render
    for plat in [p for p in (post.get("files") or {}) if getattr(args, "platform", None) in (None, p)]:
        edl = read_json(folder / f"edl_{plat}.json")
        edl["hook_text"] = o["text"]
        out = folder / f"{plat}_hook{args.use}.mp4"
        render(edl, edl["source"]["file"] if Path(edl["source"]["file"]).is_absolute() else folder / edl["source"]["file"],
               out, platform=plat)
        print(f"  {out}")
    post.setdefault("reruns", []).append({"hook": o["text"], "option": args.use})
    write_json(folder / "post.json", post)
    print("  post it as a Trial Reel / second run: same moment, new first line (CLIP DROP rule)")
    return o
