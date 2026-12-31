"""Finds a clear reading of every line: Whisper listens, and a line it can't follow is spoken again with other seeds.

    python takes.py motor_ta            writes takes/<film>.json (the chosen seeds) and build/<film>/heard.json
    python takes.py motor_ta --check gemini-puck    only listens to a finished reading: does every line say its own words?

Needs faster-whisper. Whisper is weak at English words in Tamil, so a low score means "listen to this line", not "wrong".
"""
import argparse
import json
import re
from difflib import SequenceMatcher
from functools import lru_cache

import numpy as np

import voice

SEEDS = (voice.SEED, 8, 9, 10, 11, 12)
CLEAR = 0.85                              # good enough to stop looking for a better reading
NOT_TAMIL = re.compile(r"[^\u0B80-\u0BFF]")


@lru_cache(None)
def _ears():
    from faster_whisper import WhisperModel
    return WhisperModel("large-v3-turbo", device="cpu", compute_type="int8")


def hear(wav, lang):
    n = round(len(wav) * 16000 / voice.SR)
    at16k = np.interp(np.arange(n) * voice.SR / 16000, np.arange(len(wav)), wav).astype(np.float32)
    at16k = np.pad(at16k, 4800)
    return " ".join(s.text.strip() for s in _ears().transcribe(at16k, language=lang, beam_size=5, condition_on_previous_text=False)[0])


def score(said, heard):
    return SequenceMatcher(None, NOT_TAMIL.sub("", said), NOT_TAMIL.sub("", heard), autojunk=False).ratio()


def best(said, story):
    tried = []
    for seed in SEEDS:
        heard = hear(voice.speak(said, story["lang"], story["voice"], seed), story["lang"])
        tried.append(dict(said=said, heard=heard, seed=seed, score=round(score(said, heard), 2)))
        if tried[-1]["score"] >= CLEAR:
            break
    return max(tried, key=lambda q: q["score"])


def choose(name):
    story = voice.film(name)
    lines = [best(said, story) for scene in story["scenes"] for _, said in scene["lines"]]
    for folder, file, data in (("takes", f"{name}.json", {q["said"]: q["seed"] for q in lines if q["seed"] != voice.SEED}), (f"build/{name}", "heard.json", lines)):
        out = voice.HERE / folder
        out.mkdir(parents=True, exist_ok=True)
        (out / file).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return lines


def check(name, voice_name):
    return [dict(said=said, heard=(heard := hear(wav, story["lang"])), seed="-", score=round(score(said, heard), 2))
            for story in [voice.film(name)] for scene, wavs in zip(story["scenes"], voice.read(name, voice_name)) for (_, said), wav in zip(scene["lines"], wavs)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("--check", choices=voice.VOICES)
    a = ap.parse_args()
    for q in sorted(check(a.film, a.check) if a.check else choose(a.film), key=lambda q: q["score"]):
        print(f"{q['score']:.2f} seed {q['seed']}: {q['said']}  <- {q['heard']}")
