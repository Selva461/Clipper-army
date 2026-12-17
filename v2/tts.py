"""Kokoro voice (free, local). Runs in v2/.venv.
  python tts.py <voice> <speed> <out.wav> < text | JSON [{"text", "mood"}]
  python tts.py batch < {"jobs": [{"voice", "speed", "out", "lines": [{"text", "mood"}]}]}
Each line is spoken at its mood's pace (and in its own "voice" if given, for chat stories), loudness and pause (Kokoro has no emotion control of its own).
Next to every out.wav goes out.json: [{"start", "end"}] of each line's speech, so captions need no Whisper pass.
Batch mode loads the model once for many videos."""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

M = Path(__file__).parent / "models"
# mood -> (speed factor, loudness, pause before s, pause after s)
MOODS = {"calm": (1.0, 0.9, 0.0, 0.22), "excited": (1.12, 1.15, 0.0, 0.12), "shocked": (0.94, 1.1, 0.35, 0.4),
         "sad": (0.88, 0.75, 0.15, 0.45), "angry": (1.08, 1.2, 0.0, 0.18), "suspense": (0.9, 0.7, 0.25, 0.5),
         "funny": (1.06, 1.0, 0.0, 0.25), "curious": (0.98, 0.95, 0.1, 0.2)}


def speak(k: Kokoro, voice: str, speed: float, out: str, lines: list[dict], pause: float = 1.0) -> None:
    parts, spans, t, sr = [], [], 0.0, 24000
    for ln in lines:
        sp, gain, pre, post = MOODS.get(ln.get("mood"), MOODS["calm"])
        pre, post = pre * pause, post * pause  # pause < 1: tighter pacing for the fast 3-minute format
        audio, sr = k.create(ln["text"], voice=ln.get("voice", voice), speed=min(1.5, speed * sp), lang="en-us")
        t += pre
        spans.append({"start": round(t, 3), "end": round(t + len(audio) / sr, 3)})
        t += len(audio) / sr + post
        parts += [np.zeros(int(pre * sr)), np.clip(audio * gain, -1, 1), np.zeros(int(post * sr))]
    sf.write(out, np.concatenate(parts).astype(np.float32), sr)
    Path(out).with_suffix(".json").write_text(json.dumps(spans), encoding="utf-8")


def model() -> Kokoro:
    """On the GPU when CUDA loads (about 10x faster), else the CPU."""
    import onnxruntime as rt
    try:
        rt.preload_dlls()
    except (OSError, AttributeError) as e:  # CUDA DLLs missing: the session below falls back to the CPU
        print(f"tts: CUDA libraries not loaded ({e}); using the CPU", file=sys.stderr)
    opts = rt.SessionOptions()
    opts.log_severity_level = 3  # hide CUDA's harmless memcpy warnings
    # measured 10 Dec on 34 s of speech: fp32 on GPU 3.3 s, fp16 on GPU 4.6 s, fp16 on CPU ~7 s, fp32 on CPU 17.5 s
    gpu = "CUDAExecutionProvider" in rt.get_available_providers()
    sess = rt.InferenceSession(str(M / ("kokoro-v1.0.onnx" if gpu else "kokoro-v1.0.fp16.onnx")), opts,
                               providers=["CUDAExecutionProvider", "CPUExecutionProvider"] if gpu else ["CPUExecutionProvider"])
    return Kokoro.from_session(sess, str(M / "voices-v1.0.bin"))


def main():
    k = model()
    text = sys.stdin.buffer.read().decode("utf-8").strip()
    if sys.argv[1] == "batch":
        for j in json.loads(text)["jobs"]:
            speak(k, j["voice"], j["speed"], j["out"], j["lines"], j.get("pause", 1.0))
        return
    lines = json.loads(text) if text.startswith("[") else [{"text": text, "mood": "calm"}]
    speak(k, sys.argv[1], float(sys.argv[2]), sys.argv[3], lines)


if __name__ == "__main__":
    main()
