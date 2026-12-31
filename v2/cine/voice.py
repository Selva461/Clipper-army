"""Narration with Kokoro (free, local). Audio is cached by voice, speed, style and text, so a re-cut only voices what changed.

Two styles (27 Dec 2026):
  native   names are said the way people of that culture say them (pronounce.txt), and each sentence gets its own pace and
           pause from the scene's mood, so tension, reveals and endings land differently. This is the default.
  classic  exactly the voice before 27 Dec: one speed, one gap, names as espeak reads them. Set CINE_VOICE_STYLE=classic
           (or voice.STYLE = "classic") to get it back; its cached audio is still used.

Moods: a battle file may put <tense>, <calm>, <fast>, <slow>, <sad>, <reveal>, <ending> or <hook> before a sentence in the
narration; it holds from there to the end of that scene's words. Without them the mood is guessed from the words, so old
battle files improve without edits. The marks never reach the screen, the captions or the descriptions.
"""
import hashlib
import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
VOICE, SPEED, GAP_S = "bm_george", 0.95, 0.32
USUAL = SPEED                  # a battle file can ask for another speed; render.make_job sets it for the battle it draws
CACHE = Path(os.environ.get("CINE_BUILD", HERE / "build")) / "voice"
MODELS = Path(os.environ.get("KOKORO_DIR", HERE.parent / "models"))
STYLE = os.environ.get("CINE_VOICE_STYLE", "native")
BLEND = os.environ.get("CINE_VOICE_BLEND", "")    # e.g. "bm_george:0.75,hm_psi:0.25" mixes voices; empty = VOICE alone
LEXICON = Path(os.environ.get("CINE_PRONOUNCE", HERE / "pronounce.txt"))
LANG = "en-gb"

# mood: (speed factor, gap after each sentence in seconds, the last sentence's own speed factor, extra pause before it,
#        pitch shift in semitones, loudness in dB, how much the melody of the voice is widened)
MOODS = {
    "calm": (0.98, 0.30, 1.0, 0.0, 0.0, -1.0, 1.15),
    "tense": (1.07, 0.16, 1.0, 0.0, 1.0, 2.0, 1.35),
    "fast": (1.12, 0.14, 1.0, 0.0, 1.5, 2.5, 1.35),
    "slow": (0.94, 0.34, 1.0, 0.0, -0.5, -1.0, 1.2),
    "sad": (0.91, 0.40, 0.95, 0.15, -1.5, -3.0, 1.1),
    "reveal": (0.97, 0.24, 0.90, 0.40, -1.0, -1.5, 1.3),
    "ending": (0.97, 0.28, 0.90, 0.40, -1.0, 0.0, 1.25),
    "hook": (0.98, 0.32, 1.0, 0.0, 0.5, 1.0, 1.4),
}
PLAIN = (1.0, 0.26, 1.0, 0.0, 0.0, 0.0, 1.25)
ANIMATE = os.environ.get("CINE_VOICE_ANIMATE", "0") != "0"     # widen the melody with pyworld when it is installed
# who tells each region's battles; a battle file may name its own with a line `narrator: hm_psi:0.7,bm_fable:0.3`
NARRATORS = {"default": "bm_george"}       # 28 Dec: Avles chose panipat_2_native_names, which is this voice with its plain melody, for every region
_NARRATOR = [""]
MARK = re.compile(r"\s*<(" + "|".join(MOODS) + r")>\s*", re.I)
TENSE = re.compile(r"\b(charg\w*|smash\w*|arrows?|falls?|fell|kill\w*|dies|died|dead|break|breaks|broke|run|runs|ran|flee\w*|"
                   r"panic\w*|fire|burn\w*|crash\w*|trap\w*|surround\w*|attack\w*|stab\w*|slaughter\w*|rout\w*)\b", re.I)
SAD = re.compile(r"\b(sorry|weep\w*|wept|mourn\w*|grief|grieved|ashamed|regret\w*)\b", re.I)
_MARKED = {}                   # spoken text -> [(sentence number, mood)] from the marks split_beats took out


@lru_cache(None)
def _kokoro():
    from kokoro_onnx import Kokoro
    return Kokoro(str(MODELS / "kokoro-v1.0.fp16.onnx"), str(MODELS / "voices-v1.0.bin"))


@lru_cache(None)
def _lexicon():
    """pronounce.txt -> {name: phonemes}. A line is `Name = phonemes   # note`; a leading ? only marks a guess."""
    names = {}
    if LEXICON.exists():
        for line in LEXICON.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if "=" in line:
                name, ph = (p.strip() for p in line.split("=", 1))
                name = name.lstrip("?").strip()
                if name and ph:
                    names[name] = ph
    return names


@lru_cache(None)
def _lexicon_re():
    names = sorted(_lexicon(), key=len, reverse=True)
    if not names:
        return None
    return re.compile(r"(?<![\w'’-])(" + "|".join(map(re.escape, names)) + r")(['’]s)?(?![\w'’-])")


def use(battle):
    """Pick the narrator for one battle: its own `narrator:` line, else its region's (from queues/), else the default."""
    _NARRATOR[0] = NARRATORS["default"]
    f = HERE / "battles" / f"{battle}.txt"
    if f.exists():
        own = re.search(r"^narrator:\s*(.+)$", f.read_text(encoding="utf-8"), re.M)
        if own:
            _NARRATOR[0] = own.group(1).strip()
            return _NARRATOR[0]
    for q in sorted((HERE / "queues").glob("*.txt")):
        if q.stem in NARRATORS and battle in q.read_text(encoding="utf-8").split():
            _NARRATOR[0] = NARRATORS[q.stem]
    return _NARRATOR[0]


def _voice_name():
    return BLEND or _NARRATOR[0] or NARRATORS["default"]


def _animating():
    if not ANIMATE:
        return False
    try:
        import pyworld  # noqa: F401
        return True
    except ImportError:
        return False


def _signature():
    if STYLE == "classic":
        return ""
    lex = hashlib.sha1(LEXICON.read_bytes()).hexdigest()[:8] if LEXICON.exists() else "-"
    return f"|{STYLE}|{lex}|{_voice_name()}|{int(_animating())}|m2"


def path(text):
    return CACHE / (hashlib.sha1(f"{VOICE}|{SPEED}|{text}{_signature()}".encode()).hexdigest()[:12] + ".wav")


def split_beats(text):
    """"{BIG WORDS} Spoken words." -> the words to speak, and [(sentence number, BIG WORDS)] to show on screen.
    Mood marks like <tense> are taken out here and remembered for the voice, so nothing else ever sees them."""
    spoken, beats, marks = "", [], []
    for i, part in enumerate(re.split(r"\{([^{}]*)\}", text)):
        if i % 2:
            beats.append((len(sentences(spoken)), part.strip()))
        else:
            for j, bit in enumerate(MARK.split(part)):
                if j % 2:
                    marks.append((len(sentences(spoken)), bit.lower()))
                else:
                    spoken += bit if not spoken else " " + bit.strip() if bit.strip() else ""
    spoken = re.sub(r"\s+", " ", spoken).strip()
    if marks:
        _MARKED[spoken] = marks
    return spoken, beats


def sentences(text):
    return [s for s in re.split(r"(?<=[.?!:])\s+", MARK.sub(" ", text).strip()) if s.strip()]


def _marks_for(text):
    """Marks left in the text itself, or remembered by split_beats (also when a Short puts its question in front)."""
    if MARK.search(text):
        spoken, _ = split_beats(text)
        return spoken, _MARKED.get(spoken, [])
    if text in _MARKED:
        return text, _MARKED[text]
    for key, marks in _MARKED.items():
        if text.endswith(" " + key):
            extra = len(sentences(text)) - len(sentences(key))
            return text, [(n + extra, m) for n, m in marks]
    return text, []


def _moods(text, said):
    """One mood (or None) per sentence: the marks first, else a guess from the words."""
    _, marks = _marks_for(text)
    if marks:
        out, mood = [], None
        for n in range(len(said)):
            for at, m in marks:
                if at == n:
                    mood = m
            out.append(mood)
        return out
    whole = " ".join(said)
    if len(said) > 1 and re.match(r"So\b", said[-2]) and said[-2].endswith("?"):
        mood = "ending"                      # "So can one arrow decide...? This one did."
    elif SAD.search(whole):
        mood = "sad"
    elif len(TENSE.findall(whole)) >= 2:
        mood = "tense"
    else:
        mood = None
    out = [mood] * len(said)
    if said and said[0].endswith("?") and mood != "ending":
        out[0] = "hook"                       # an opening question gets room to land
    return out


def _plan(text):
    """[(sentence, speed, pause before, gap after)] for the native style."""
    said = sentences(text)
    moods, plan = _moods(text, said), []
    for i, (s, mood) in enumerate(zip(said, moods)):
        fac, gap, last_fac, before, shift, gain, widen = MOODS.get(mood, PLAIN)
        is_last = i == len(said) - 1 and len(said) > 1
        f = fac * (last_fac if is_last else 1.0)
        words = len(re.findall(r"[\w'’]+", s))
        if s.endswith("?"):
            f, gap, widen = f * 0.98, gap + 0.10, widen + 0.15     # questions slow a touch and leave a beat after
        elif s.endswith("!"):
            f, shift, gain, widen = f * 0.96, shift + 1.0, gain + 1.5, widen + 0.1
        if is_last and mood in ("reveal", "ending"):
            shift, gain = shift - 0.5, gain - 1.0                    # the answer comes lower and quieter
        if words <= 3 and not (is_last and last_fac < 1):
            f, gap = f * 0.95, gap + 0.06     # a short line is a punch: slower, with air after it
        plan.append([s, max(0.6, min(1.6, SPEED * f)), before if is_last else 0.0, gap, shift, gain, widen])
    for i in range(1, len(plan)):              # a punch also gets a breath before it
        if len(re.findall(r"[\w'’]+", plan[i][0])) <= 3:
            plan[i][2] = max(plan[i][2], 0.08)
    return plan


def _plural(ph):
    return ph + ("ɪz" if ph[-1:] in "szʃʒʧʤ" else "s" if ph[-1:] in "ptkfθ" else "z")


def phonemes(sentence):
    """The sentence as Kokoro phonemes, with every name in pronounce.txt said its own way and the rest read by espeak."""
    k, rx = _kokoro(), _lexicon_re()
    if rx is None:
        return k.tokenizer.phonemize(sentence, LANG)
    out, at = [], 0
    for m in rx.finditer(sentence):
        out.append(k.tokenizer.phonemize(sentence[at:m.start()], LANG) if re.search(r"[\w\d]", sentence[at:m.start()]) else
                   "".join(c for c in sentence[at:m.start()] if c in ",.;:!?"))
        ph = _lexicon()[m.group(1)]
        out.append(_plural(ph) if m.group(2) else ph)
        at = m.end()
    tail = sentence[at:]
    out.append(k.tokenizer.phonemize(tail, LANG) if re.search(r"[\w\d]", tail) else "".join(c for c in tail if c in ",.;:!?"))
    joined = " ".join(p.strip() for p in out if p and p.strip())
    return re.sub(r"\s+([,.;:!?])", r"\1", joined).strip()


@lru_cache(None)
def _blend(spec):
    import numpy as np
    if ":" not in spec and "," not in spec:
        return spec
    k, total, parts = _kokoro(), 0.0, []
    for bit in spec.split(","):
        name, _, w = bit.partition(":")
        parts.append((k.get_voice_style(name.strip()), float(w or 1)))
        total += float(w or 1)
    return sum(v * (w / total) for v, w in parts).astype(np.float32)


def _style():
    return _blend(_voice_name())


def _animate(a, sr, shift, gain, widen):
    """Widen the voice's melody around its middle, move it up or down, and make it louder or softer (pyworld, offline)."""
    import numpy as np
    if _animating() and (abs(widen - 1) > 0.01 or shift):
        import pyworld as pw
        x = a.astype(np.float64)
        f0, t = pw.harvest(x, sr, frame_period=5.0)
        sp, ap = pw.cheaptrick(x, f0, t, sr), pw.d4c(x, f0, t, sr)
        v = f0 > 0
        if v.sum() > 10:
            lf = np.log2(f0[v])
            mid = np.median(lf)
            f0[v] = 2 ** (mid + (lf - mid) * widen + shift / 12)
            y = pw.synthesize(f0, sp, ap, sr, 5.0).astype(np.float32)
            a = y[: len(a)] if len(y) >= len(a) else np.pad(y, (0, len(a) - len(y)))
    a = a * (10 ** (gain / 20))
    peak = float(np.abs(a).max()) if len(a) else 0.0
    return a / peak * 0.97 if peak > 0.97 else a


def _speak(s, speed):
    k = _kokoro()
    try:
        return k.create(phonemes(s), voice=_style(), speed=speed, lang=LANG, is_phonemes=True)
    except TypeError:                          # a kokoro_onnx too old for phonemes: say it the old way
        return k.create(s, voice=_style(), speed=speed, lang=LANG)


def say(text):
    """Voice one narration segment, sentence by sentence, and remember when each sentence is spoken."""
    import numpy as np
    import soundfile as sf
    f = path(text)
    if f.exists() and f.with_suffix(".json").exists():
        return f
    parts, spans, t, sr = [], [], 0.0, 24000
    if STYLE == "classic":
        plan = [(s, SPEED, 0.0, GAP_S, 0, 0, 1) for s in sentences(text)]
    else:
        plan = _plan(text)
    for s, speed, before, gap, shift, gain, widen in plan:
        if STYLE == "classic":
            a, sr = _kokoro().create(s, voice=VOICE, speed=SPEED, lang=LANG)
        else:
            a, sr = _speak(s, speed)
            a = _animate(a, sr, shift, gain, widen)
        if before:
            parts.append(np.zeros(int(before * sr), np.float32))
            t += before
        spans.append([round(t, 3), round(t + len(a) / sr, 3), s])
        parts += [a, np.zeros(int(gap * sr), np.float32)]
        t += len(a) / sr + gap
    f.parent.mkdir(parents=True, exist_ok=True)
    sf.write(f, np.concatenate(parts), sr)
    f.with_suffix(".json").write_text(json.dumps(spans))
    return f


def duration(text):
    import soundfile as sf
    return sf.info(say(text)).duration


def spans(text):
    return json.loads(say(text).with_suffix(".json").read_text())


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    import render
    print(round(sum(duration(t) for _, t in render.load(sys.argv[1]).SEGMENTS if t) / 60, 2), "minutes")
