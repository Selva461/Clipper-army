"""Cuts the readings of batch.py into the usual assets/voices/<episode>-<who>.wav, one per Reel and character.

    python unbatch.py            cuts every batch reading and writes the `take` of every line into its cue file

It goes by the .heard.json that listen.py puts beside a reading (the words with their times): a line ends where the next one
starts. A line is found by its words, not by its place alone, so a reading that skipped a line stops here instead of in the film.
"""
import difflib
import json

import numpy as np
import soundfile as sf

import voices

SR = voices.gemini_voice.SR
GAP = np.zeros(int(0.4 * SR), np.float32)        # between two lines of a character, so that `pieces` can tell them apart
ALIKE = 0.3                                      # Whisper spells spoken Tamil its own way: the worst true match so far was 0.41
SOUNDS = str.maketrans({c: tamil for tamil, row in zip("கசடதப", ("कखगघ", "चछजझ", "टठडढ", "तथदध", "पफबभ")) for c in row})


def plain(text):
    """The letters alone. Whisper sometimes writes Tamil speech in Hindi letters; those lie in the same order in Unicode."""
    text = "".join(chr(ord(c) + 0x280) if "\u0900" <= c <= "\u097f" else c for c in text.translate(SOUNDS))
    return "".join(c for c in text if c.isalpha() or "\u0b80" <= c <= "\u0bff")


def alike(a, b):
    return difflib.SequenceMatcher(None, plain(a), plain(b), autojunk=False).ratio()


def lines_at(said, words, breaks):
    """[(first word, last word), ...] for the lines in `said`: the cut into neighbouring runs of words that sounds most like them.

    A line may only end before a word in `breaks`, the words that have a silence in front of them."""
    n, m = len(said), len(words)
    best = np.full((n + 1, m + 1), -np.inf)
    back = np.zeros((n + 1, m + 1), int)
    best[0, 0] = 0
    for i in range(1, n + 1):
        for b in sorted({*breaks, m}) if i < n else [m]:
            for a in range(max(i - 1, b - 24), b):
                if best[i - 1, a] == -np.inf:
                    continue
                k = best[i - 1, a] + alike(said[i - 1], " ".join(w["word"] for w in words[a:b])) * len(plain(said[i - 1]))
                if k > best[i, b]:
                    best[i, b], back[i, b] = k, a
    out, b = [], m
    for i in range(n, 0, -1):
        out.append((back[i, b], b - 1))
        b = back[i, b]
    return out[::-1]


def cut(wav, words, plan):
    """{episode: [sound of a line, ...]} from one batch reading; every line with the silence around it."""
    breaks = {i: at for i in range(1, len(words)) if (at := quietest(wav, words[i - 1]["end"], words[i]["start"]))}
    if len(breaks) < len(plan) - 1:
        raise RuntimeError(f"{len(plan)} lines but only {len(breaks)} pauses in the reading")
    spans = lines_at([p["text"] for p in plan], words, breaks)
    edges = [0.0] + [breaks[a] for a, _ in spans[1:]] + [len(wav) / SR]
    out = {}
    for p, (a, b), start, end in zip(plan, spans, edges, edges[1:]):
        heard = " ".join(w["word"] for w in words[a:b + 1])
        if alike(p["text"], heard) < ALIKE:
            raise RuntimeError(f"{p['episode']}: wanted “{p['text']}”, heard “{heard}”")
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


def quietest(wav, a, b):
    """The middle of the longest silence between two words, in seconds; None when the reader ran on."""
    a, b = min(a, b) - 0.15, max(a, b) + 0.15
    gaps = [(min(y / SR, b) - max(x / SR, a), (max(x / SR, a) + min(y / SR, b)) / 2) for x, y in voices.gemini_voice.silences(wav) if y / SR > a and x / SR < b]
    return max(gaps)[1] if gaps else None


if __name__ == "__main__":
    for f in sorted(voices.READINGS.glob("batch-*.plan.json")):
        base = f.name.removesuffix(".plan.json")
        who = base.split("-")[1]
        wav = sf.read(f.with_name(f"{base}.wav"), dtype="float32")[0]
        words = json.loads(f.with_name(f"{base}.heard.json").read_text(encoding="utf-8"))
        for name, sounds in cut(wav, words, json.loads(f.read_text(encoding="utf-8"))).items():
            sound, takes = joined(sounds)
            sf.write(voices.reading(name, who), sound, SR)
            cues = voices.HERE / "cues" / f"{name}.json"
            episode = json.loads(cues.read_text(encoding="utf-8"))
            for v, take in zip(voices.lines(episode, who), takes, strict=True):
                v["take"] = take
                print(f"{name} {who}: {sum(b - a for a, b in take):.2f} s for {v['end'] - v['start']:.2f} s  {v['text']}", flush=True)
            cues.write_text(json.dumps(episode, ensure_ascii=False, indent=1), encoding="utf-8")
