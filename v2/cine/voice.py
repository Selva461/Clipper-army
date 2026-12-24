"""Narration with Kokoro (free, local). Audio is cached by voice, speed and text, so a re-cut only voices what changed."""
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


@lru_cache(None)
def _kokoro():
    from kokoro_onnx import Kokoro
    return Kokoro(str(MODELS / "kokoro-v1.0.fp16.onnx"), str(MODELS / "voices-v1.0.bin"))


def path(text):
    return CACHE / (hashlib.sha1(f"{VOICE}|{SPEED}|{text}".encode()).hexdigest()[:12] + ".wav")


def split_beats(text):
    """"{BIG WORDS} Spoken words." -> the words to speak, and [(sentence number, BIG WORDS)] to show on screen."""
    spoken, beats = "", []
    for i, part in enumerate(re.split(r"\{([^{}]*)\}", text)):
        if i % 2:
            beats.append((len(sentences(spoken)), part.strip()))
        else:
            spoken += part if not spoken else " " + part.strip() if part.strip() else ""
    return re.sub(r"\s+", " ", spoken).strip(), beats


def sentences(text):
    return [s for s in re.split(r"(?<=[.?!:])\s+", text.strip()) if s.strip()]


def say(text):
    """Voice one narration segment, sentence by sentence, and remember when each sentence is spoken."""
    import numpy as np
    import soundfile as sf
    f = path(text)
    if f.exists() and f.with_suffix(".json").exists():
        return f
    parts, spans, t, sr = [], [], 0.0, 24000
    for s in sentences(text):
        a, sr = _kokoro().create(s, voice=VOICE, speed=SPEED, lang="en-gb")
        spans.append([round(t, 3), round(t + len(a) / sr, 3), s])
        parts += [a, np.zeros(int(GAP_S * sr), np.float32)]
        t += len(a) / sr + GAP_S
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
