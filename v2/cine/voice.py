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
CACHE = Path(os.environ.get("CINE_BUILD", HERE / "build")) / "voice"
MODELS = Path(os.environ.get("KOKORO_DIR", HERE.parent / "models"))


@lru_cache(None)
def _kokoro():
    from kokoro_onnx import Kokoro
    return Kokoro(str(MODELS / "kokoro-v1.0.fp16.onnx"), str(MODELS / "voices-v1.0.bin"))


def path(text):
    return CACHE / (hashlib.sha1(f"{VOICE}|{SPEED}|{text}".encode()).hexdigest()[:12] + ".wav")


def say(text):
    """Voice one narration segment, sentence by sentence, and remember when each sentence is spoken."""
    import numpy as np
    import soundfile as sf
    f = path(text)
    if f.exists() and f.with_suffix(".json").exists():
        return f
    parts, spans, t, sr = [], [], 0.0, 24000
    for s in (s for s in re.split(r"(?<=[.?!:])\s+", text) if s.strip()):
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
    import importlib
    sys.path.insert(0, str(HERE))
    ep = importlib.import_module(f"episodes.{sys.argv[1]}")
    print(round(sum(duration(t) for _, t in ep.SEGMENTS if t) / 60, 2), "minutes")
