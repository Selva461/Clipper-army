"""Tamil narration with Indic Tiny TTS (free, runs on the processor; CC-BY-4.0, so the description must credit it).

    python voice.py motor_ta            voice every line, then write build/<film>/voice.wav and timeline.json
    python voice.py motor_ta --draft    no voice: timings guessed from the length of the words, silence instead of speech

Lines are cached by voice, speed and text, so changing one line voices only that line.
"""
import argparse
import hashlib
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
MODELS = {"ta": "sulabhkatiyar/indic-tiny-tts-tamil"}
CREDIT = "Voice: Indic Tiny TTS by Sulabh Katiyar, trained on AI4Bharat Rasa (CC BY 4.0)"
SR, SPEED, SEED = 24000, 1.12, 7
LEAD, LINE_GAP, SCENE_GAP, TAIL = 0.12, 0.16, 0.30, 1.3
VOWELS = re.compile(r"[\u0B85-\u0B94\u0B95-\u0BB9](?!\u0BCD)")       # a Tamil letter not silenced by a pulli carries one syllable
SYLLABLES_PER_S = 7.6


def film(name):
    return json.loads((HERE / "films" / f"{name}.json").read_text(encoding="utf-8"))


@lru_cache(None)
def _tts(lang):
    from huggingface_hub import snapshot_download
    folder = snapshot_download(MODELS[lang], ignore_patterns=["*.safetensors", "samples/*"])
    sys.path.insert(0, folder)
    from indic_tiny_tts import TinyTTSOnnx
    return TinyTTSOnnx.from_pretrained(folder)


def trim(wav, floor=0.012, keep=0.03):
    """Cut the silence the model leaves before and after a line, so our own pauses decide the rhythm."""
    loud = np.flatnonzero(np.abs(wav) > floor)
    if not len(loud):
        raise ValueError("the voice came out silent")
    pad = int(keep * SR)
    return wav[max(0, loud[0] - pad): loud[-1] + pad]


def takes(name):
    """The seeds that takes.py picked for lines the usual one says unclearly: {spoken text: seed}."""
    f = HERE / "takes" / f"{name}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def speak(text, lang, voice, seed=SEED):
    f = HERE / "build" / "voice" / (hashlib.sha1(f"{MODELS[lang]}|{voice}|{SPEED}|{seed}|{text}".encode()).hexdigest()[:16] + ".wav")
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        wav = np.asarray(_tts(lang).synthesize(text, voice=voice, speed=SPEED, seed=seed), np.float32).reshape(-1)
        sf.write(f, trim(wav), SR)
    return sf.read(f, dtype="float32")[0]


def guess(text):
    return np.zeros(int(SR * (len(VOWELS.findall(text)) / SYLLABLES_PER_S + 0.1 * len(re.findall(r"[,.!?]", text)))), np.float32)


def build(name, draft=False):
    story, chosen, t, parts, scenes = film(name), takes(name), LEAD, [np.zeros(int(LEAD * SR), np.float32)], []
    for scene in story["scenes"]:
        start, lines = t, []
        for i, (shown, said) in enumerate(scene["lines"]):
            wav = guess(said) if draft else speak(said, story["lang"], story["voice"], chosen.get(said, SEED))
            gap = SCENE_GAP if i == len(scene["lines"]) - 1 else LINE_GAP
            lines.append(dict(t0=round(t, 3), t1=round(t + len(wav) / SR, 3), text=shown))
            parts += [wav, np.zeros(int(gap * SR), np.float32)]
            t += (len(wav) + int(gap * SR)) / SR
        scenes.append(dict(key=scene["key"], sound=scene.get("sound"), t0=round(start, 3), t1=round(t, 3), lines=lines))
    scenes[0]["t0"], scenes[-1]["t1"] = 0.0, round(t + TAIL, 3)
    parts.append(np.zeros(int(TAIL * SR), np.float32))
    out = HERE / "build" / name
    out.mkdir(parents=True, exist_ok=True)
    sf.write(out / "voice.wav", np.concatenate(parts), SR)
    timeline = dict(id=name, world=story["world"], hook=story["hook"], draft=draft, dur=scenes[-1]["t1"], scenes=scenes)
    (out / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=1), encoding="utf-8")
    return timeline


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    made = build(a.film, a.draft)
    print(a.film, "draft" if a.draft else "voiced", made["dur"], "s")
