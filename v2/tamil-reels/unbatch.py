"""Cuts the readings of batch.py into the usual assets/voices/<episode>-<who>.wav, one per Reel and character.

    python unbatch.py            cuts every batch reading and writes the `take` of every line into its cue file
    python unbatch.py today      only the readings of that set
    python unbatch.py second --pauses batch-second-hero-2      that reading by its pauses alone, when Whisper took Tamil for English
    python unbatch.py second --at batch-second-hero-2 3.9,9.4  that reading at these times, one in the pause behind each line but the last

It goes by the .heard.json that listen.py puts beside a reading (the words with their times): a line ends where the next one
starts. A line is found by its words, not by its place alone, so a reading that skipped a line stops here instead of in the film.
"""
import argparse
import difflib
import json
import re
import subprocess

import numpy as np
import soundfile as sf

import voices

SR = voices.gemini_voice.SR
GAP = np.zeros(int(0.4 * SR), np.float32)        # between two lines of a character, so that `pieces` can tell them apart
CLEAR = 1.3                                      # the shortest pause between lines against the longest one inside a line
ALIKE = 0.3                                      # Whisper spells spoken Tamil its own way: the worst true match so far was 0.41
LOANS = {"friday": "ஃப்ரைடே", "monday": "மண்டே", "flow": "ஃப்ளோ", "february": "பிப்ரவரி", "busy": "பிசி", "full": "ஃபுல்", "savings": "சேவிங்ஸ்",
         "millionaire": "மில்லியனர்", "mindset": "மைண்ட்செட்", "offer": "ஆஃபர்", "off": "ஆஃப்", "fake": "ஃபேக்", "friend": "ஃப்ரெண்ட்",
         "120": "நூத்தி இருபது", "60": "சிக்ஸ்டி", "%": "பர்சன்ட்", "pure": "பியோர்", "calm": "காம்",
         "small": "ஸ்மால்", "habits": "ஹேபிட்ஸ்", "create": "க்ரியேட்", "big": "பிக்"}             # what Whisper writes in English letters or digits
SOUNDS = str.maketrans({c: tamil for tamil, row in zip("கசடதப", ("कखगघ", "चछजझ", "टठडढ", "तथदध", "पफबभ")) for c in row})

# Middle pitch in Hz of each character in the first Reels. Another model, or another day, reads the same voice much higher or lower;
# a reading outside is moved to the nearer edge, or the family would change its voices from one Reel to the next.
HEIGHT = {"hero": (170, 296), "appa": (102, 168), "amma": (165, 206), "friend": (225, 265), "police": (105, 140)}
MOST_MOVED = 5                                   # semitones; further than this a voice turns artificial


def height(wav):
    """The middle pitch of a reading in Hz, from every loud 40 ms that has a clear pitch."""
    n, lo, hi, out = int(0.04 * SR), SR // 450, SR // 70, []
    for i in range(0, len(wav) - n, int(0.03 * SR)):
        x = wav[i:i + n] - wav[i:i + n].mean()
        if np.sqrt(np.mean(x ** 2)) < 0.03:
            continue
        a = np.fft.irfft(np.abs(np.fft.rfft(x * np.hanning(n), 4 * n)) ** 2)
        k = lo + int(np.argmax(a[lo:hi]))
        if a[k] > 0.45 * a[0]:
            out.append(SR / k)
    return float(np.median(out))


def to_move(wav, who):
    """Semitones that bring a reading to the character's usual height; 0 when it is there, or for a character without one yet."""
    if who not in HEIGHT:
        return 0.0
    now = height(wav)
    moved = float(np.clip(12 * np.log2(np.clip(now, *HEIGHT[who]) / now), -MOST_MOVED, MOST_MOVED))
    return moved if abs(moved) >= 0.3 else 0.0


def moved(wav, semitones):
    """The same sound higher or lower; the timing stays. Moved up, a voice keeps its colour, or it would squeak."""
    if not semitones:
        return wav
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af",
                          f"rubberband=pitch={2 ** (semitones / 12):.4f}:formant={'preserved' if semitones > 0 else 'shifted'}", "-f", "f32le", "-"],
                         input=wav.astype(np.float32).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    out = np.frombuffer(raw, np.float32)
    if abs(len(out) - len(wav)) > 0.05 * SR:
        raise RuntimeError(f"the reading went from {len(wav) / SR:.2f} to {len(out) / SR:.2f} s")
    return out


def plain(text):
    """The letters alone. Whisper sometimes writes Tamil speech in Hindi letters; those lie in the same order in Unicode."""
    for word, tamil in LOANS.items():
        text = re.sub(rf"(?i){re.escape(word)}", tamil, text)
    text = "".join(chr(ord(c) + 0x280) if "\u0900" <= c <= "\u097f" else c for c in text.translate(SOUNDS))
    return "".join(c for c in text if c.isalpha() or "\u0b80" <= c <= "\u0bff")


def alike(a, b):
    return difflib.SequenceMatcher(None, plain(a), plain(b), autojunk=False).ratio()


def lines_at(said, heard, pauses):
    """[(first piece, last piece), ...] for the lines in `said`: the cut into neighbouring runs of pieces that sounds most like them.

    `heard` holds the words in every piece of sound, `pauses` the silence after each; a long silence counts a little for a cut."""
    n, m = len(said), len(heard)
    best = np.full((n + 1, m + 1), -np.inf)
    back = np.zeros((n + 1, m + 1), int)
    best[0, 0] = 0
    for i in range(1, n + 1):
        for b in range(i, m + 1) if i < n else [m]:
            for a in range(max(i - 1, b - 14), b):
                if best[i - 1, a] == -np.inf:
                    continue
                k = best[i - 1, a] + alike(said[i - 1], " ".join(heard[a:b])) * len(plain(said[i - 1])) + 2 * min(pauses[b - 1], 1)
                if k > best[i, b]:
                    best[i, b], back[i, b] = k, a
    if best[n, m] == -np.inf:
        raise RuntimeError(f"{n} lines but only {m - 1} pauses in the reading")
    out, b = [], m
    for i in range(n, 0, -1):
        out.append((back[i, b], b - 1))
        b = back[i, b]
    return out[::-1]


def by_pauses(wav, plan):
    """{episode: [sound of a line, ...]} from a reading whose pauses between lines are clearly longer than those inside them."""
    sounds = voices.pieces(wav)
    gaps = sorted(((b[0] - a[1], float(a[1] + b[0]) / 2) for a, b in zip(sounds, sounds[1:])), reverse=True) + [(0.0, 0.0)]
    n = len(plan) - 1
    if len(gaps) <= n or gaps[n - 1][0] < CLEAR * gaps[n][0]:
        raise RuntimeError(f"the pauses do not show where {n + 1} lines end: {[round(float(g), 2) for g, _ in gaps[:n + 2]]}")
    edges, out = [0.0, *sorted(at for _, at in gaps[:n]), len(wav) / SR], {}
    for p, start, end in zip(plan, edges, edges[1:]):
        out.setdefault(p["episode"], []).append(wav[int(start * SR):int(end * SR)])
    return out


def by_hand(wav, plan, ends):
    """{episode: [sound of a line, ...]}, when neither the words nor the pauses decide: `ends` says in which pause each line but the last is over."""
    sounds = voices.pieces(wav)
    if len(ends) != len(plan) - 1 or any(a < at < b for at in ends for a, b in sounds):
        raise ValueError(f"{len(plan)} lines need {len(plan) - 1} times, each inside a pause: {ends}")
    edges, out = [0.0, *ends, len(wav) / SR], {}
    for p, start, end in zip(plan, edges, edges[1:]):
        out.setdefault(p["episode"], []).append(wav[int(start * SR):int(end * SR)])
    return out


def cut(wav, words, plan):
    """{episode: [sound of a line, ...]} from one batch reading; every line with the silence around it.

    A word goes to the piece of sound it covers most: Whisper hangs the pause before or behind a word on the word."""
    sounds = voices.pieces(wav)
    heard = [""] * len(sounds)
    for w in words:
        covered = [min(w["end"], b) - max(w["start"], a) for a, b in sounds]
        heard[int(np.argmax(covered))] += " " + w["word"]
    ends = [b for _, b in sounds]
    starts = [a for a, _ in sounds[1:]] + [len(wav) / SR]
    spans = lines_at([p["text"] for p in plan], heard, [a - b for a, b in zip(starts, ends)])
    edges = [0.0] + [(ends[a - 1] + starts[a - 1]) / 2 for a, _ in spans[1:]] + [len(wav) / SR]
    out = {}
    for p, (a, b), start, end in zip(plan, spans, edges, edges[1:]):
        got = " ".join(heard[a:b + 1])
        if alike(p["text"], got) < ALIKE:
            raise RuntimeError(f"{p['episode']}: wanted “{p['text']}”, heard “{got}”")
        out.setdefault(p["episode"], []).append(wav[int(start * SR):int(end * SR)])
    return out


def joined(sounds):
    """The lines of one Reel as one reading, and the `take` of each: its stretches of sound, without the long pauses."""
    out, takes, at = [], [], 0.0
    for x in sounds:
        loud = np.flatnonzero(np.abs(x) > 0.012)
        x = x[max(0, loud[0] - SR // 50):loud[-1] + SR // 20]
        takes.append([[round(a + at, 2), round(b + at, 2)] for a, b in voices.pieces(x)])
        out += [x, GAP]
        at = sum(map(len, out)) / SR
    return np.concatenate(out), takes


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("set", nargs="?", default="*")
    cli.add_argument("--pauses", nargs="*", default=[], metavar="READING")
    cli.add_argument("--at", nargs=2, action="append", default=[], metavar=("READING", "TIMES"), help="the lines end at these seconds: 3.9,9.4")
    args = cli.parse_args()
    hand = {name: [float(x) for x in times.split(",")] for name, times in args.at}
    for f in sorted(voices.READINGS.glob(f"batch-{args.set}-*.plan.json")):
        base = f.name.removesuffix(".plan.json")
        who = base.split("-")[2]
        plan = json.loads(f.read_text(encoding="utf-8"))
        wav = sf.read(f.with_name(f"{base}.wav"), dtype="float32")[0]
        semitones = to_move(wav, who)
        print(f"{base}: {height(wav):.0f} Hz, moved by {semitones:+.1f} semitones", flush=True)
        if base in hand:
            found = by_hand(wav, plan, hand[base])
        elif base in args.pauses:
            found = by_pauses(wav, plan)
        else:
            found = cut(wav, json.loads(f.with_name(f"{base}.heard.json").read_text(encoding="utf-8")), plan)
        for name, sounds in found.items():
            sound, takes = joined(sounds)
            sf.write(voices.reading(name, who), moved(sound, semitones), SR)
            cues = voices.HERE / "cues" / f"{name}.json"
            episode = json.loads(cues.read_text(encoding="utf-8"))
            for v, take in zip(voices.lines(episode, who), takes, strict=True):
                v["take"] = take
                print(f"{name} {who}: {sum(b - a for a, b in take):.2f} s for {v['end'] - v['start']:.2f} s  {v['text']}", flush=True)
            cues.write_text(json.dumps(episode, ensure_ascii=False, indent=1), encoding="utf-8")
