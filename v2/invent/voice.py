"""The narration. Voices are free: Gemini's (natural, a few requests a day) and Indic Tiny TTS (runs here; CC-BY-4.0, so it must be credited).

    python voice.py motor_ta                        voice every line, then write build/<film>/voice.wav and timeline.json
    python voice.py motor_ta --voice gemini-puck    the same film in another voice, in build/<film>-<voice>/
    python voice.py motor_ta --draft                no voice: timings guessed from the length of the words, silence instead of speech

What has been voiced is kept in build/voice, so nothing is voiced twice.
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

import gemini_voice

HERE = Path(__file__).resolve().parent
MODELS = {"ta": "sulabhkatiyar/indic-tiny-tts-tamil"}
TINY = "Voice: Indic Tiny TTS by Sulabh Katiyar, trained on AI4Bharat Rasa (CC BY 4.0)"
GEMINI = {"gemini-leda": "Leda", "gemini-aoede": "Aoede", "gemini-sulafat": "Sulafat", "gemini-puck": "Puck", "gemini-achird": "Achird", "gemini-charon": "Charon"}
DUO = {"duo": ("gemini-leda", "gemini-puck")}                         # two people take turns, a scene each
VOICES = ("female", "male", *GEMINI, *DUO)
SR, SPEED, SEED = 24000, 1.12, 7
LEAD, LINE_GAP, SCENE_GAP, TAIL = 0.12, 0.16, 0.30, 1.3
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
    return np.zeros(int(SR * (len(gemini_voice.VOWELS.findall(text)) / SYLLABLES_PER_S + 0.1 * len(re.findall(r"[,.!?]", text)))), np.float32)


def credit(voice):
    return TINY if voice in ("female", "male") else "Voice: AI voice made with Google Gemini"


def read(name, voice):
    """The film in one voice: a list of sounds for every scene."""
    story = film(name)
    scenes = [[said for _, said in scene["lines"]] for scene in story["scenes"]]
    if voice in DUO:
        both = [[[level(wav) for wav in scene] for scene in read(name, v)] for v in DUO[voice]]
        return [both[i % 2][i] for i in range(len(scenes))]
    if voice in GEMINI:
        clips = iter(gemini_voice.read([said for scene in scenes for said in scene], story["lang"], GEMINI[voice]))
        return [[trim(next(clips)) for _ in scene] for scene in scenes]
    chosen = takes(name) if voice == story["voice"] else {}
    return [[speak(said, story["lang"], voice, chosen.get(said, SEED)) for said in scene] for scene in scenes]


def level(wav, target=0.08):
    """Bring a clip to the same loudness as every other one, so two people sound as if they share a room."""
    return wav * min(target / float(np.sqrt(np.mean(wav[np.abs(wav) > 0.01] ** 2))), 0.97 / float(np.abs(wav).max()))


def build(name, draft=False, voice=None):
    story, t, parts, scenes = film(name), LEAD, [np.zeros(int(LEAD * SR), np.float32)], []
    voice = voice or story["voice"]
    clips = [[guess(said) for _, said in scene["lines"]] for scene in story["scenes"]] if draft else read(name, voice)
    for scene, wavs in zip(story["scenes"], clips):
        start, lines = t, []
        for i, ((shown, _), wav) in enumerate(zip(scene["lines"], wavs)):
            gap = SCENE_GAP if i == len(scene["lines"]) - 1 else LINE_GAP
            lines.append(dict(t0=round(t, 3), t1=round(t + len(wav) / SR, 3), text=shown))
            parts += [wav, np.zeros(int(gap * SR), np.float32)]
            t += (len(wav) + int(gap * SR)) / SR
        scenes.append(dict(key=scene["key"], sound=scene.get("sound"), t0=round(start, 3), t1=round(t, 3), lines=lines))
    scenes[0]["t0"], scenes[-1]["t1"] = 0.0, round(t + TAIL, 3)
    parts.append(np.zeros(int(TAIL * SR), np.float32))
    made_as = name if voice == story["voice"] else f"{name}-{voice}"
    out = HERE / "build" / made_as
    out.mkdir(parents=True, exist_ok=True)
    sf.write(out / "voice.wav", np.concatenate(parts), SR)
    timeline = dict(id=made_as, voice=voice, world=story["world"], hook=story["hook"], draft=draft, dur=scenes[-1]["t1"], scenes=scenes)
    (out / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=1), encoding="utf-8")
    return timeline


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--voice", choices=VOICES)
    a = ap.parse_args()
    made = build(a.film, a.draft, a.voice)
    print(made["id"], "draft" if a.draft else "voiced", made["dur"], "s")
