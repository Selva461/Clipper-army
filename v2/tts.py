"""Kokoro voice (free, local). Runs in v2/.venv.
  python tts.py <voice> <speed> <out.wav> [style] < text | JSON [{"text", "mood"}]
  python tts.py batch < {"jobs": [{"voice", "speed", "out", "lines": [{"text", "mood"}], "style"?, "pause"?}]}
Each line is spoken at its mood's pace (and in its own "voice" if given, for chat stories), loudness and pause (Kokoro has no emotion control of its own).
Next to every out.wav goes out.json: [{"start", "end"}] of each line's speech, so captions need no Whisper pass.
Batch mode loads the model once for many videos.

style (27 Dec, Avles: the story voices sounded "like they're whispering"; he wants fast, high rhythm, addictive):
  "old"    the first setup, unchanged: soft moods (suspense 0.7x, sad 0.75x loudness) and long pauses. Default, so
           anything that doesn't ask for "punchy" (Emperors, old scripts) sounds exactly as before.
  "gossip" punchy + acting (27 Dec, Avles: "no emotion ... doesn't even feel like a gossip"): each mood also moves
           the pitch (up for excited/shocked/funny, down a touch for sad/suspense), a real pause before a shocked
           line (the reveal) and after a suspense line (the cliffhanger), quoted speech said in a raised, quicker
           "doing the voice" tone like a friend retelling it, and a tiny pitch drift line to line so no two
           sentences sound stamped out the same. Kokoro has no emotion control: these are the levers it has.
  "clean"  (28 Dec, Avles on the gossip samples: "in between AI generated and human ... should be fully AI generated
           and somewhat pleasant to hear") the engine's own natural reading, nothing changed after it: no pitch, no
           EQ, no compressor, no speed-up per mood. Only every line at the same loudness, a short beat before a
           reveal and after a cliffhanger, and the whole voice set to the renders' loudness. Pace comes from the
           channel's speed (about 180-200 words a minute).
  "punchy" every line levelled to the same loudness first (no quiet lines), moods only nudge pace and loudness,
           short pauses, then one "radio" master pass: low rumble cut, presence lift where speech is clear, fast
           compressor, landed at -18.8 LUFS so the renders' fixed +4.8 dB still reaches YouTube's -14.
voice can be a blend, "af_bella:60+af_heart:40" (Kokoro voices are style vectors, so a weighted mix is a new voice).
"""
import hashlib
import json
import re
import shutil
import subprocess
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
# punchy: never slower than the base pace, never quieter than 0.95, pauses only where a beat lands
PUNCHY = {"calm": (1.0, 1.0, 0.0, 0.10), "excited": (1.08, 1.06, 0.0, 0.06), "shocked": (1.0, 1.06, 0.12, 0.16),
          "sad": (0.97, 0.97, 0.05, 0.14), "angry": (1.06, 1.08, 0.0, 0.08), "suspense": (0.98, 0.98, 0.10, 0.18),
          "funny": (1.05, 1.02, 0.0, 0.10), "curious": (1.02, 1.0, 0.04, 0.10)}
# gossip: mood -> (speed factor, loudness, pause before s, pause after s, pitch factor)
GOSSIP = {"calm": (1.0, 1.0, 0.0, 0.08, 1.0), "excited": (1.10, 1.08, 0.0, 0.05, 1.06),
          "shocked": (1.0, 1.12, 0.32, 0.18, 1.09), "sad": (0.95, 0.95, 0.05, 0.16, 0.97),
          "angry": (1.06, 1.10, 0.0, 0.08, 1.04), "suspense": (0.96, 0.98, 0.10, 0.38, 0.98),
          "funny": (1.06, 1.04, 0.0, 0.10, 1.05), "curious": (1.03, 1.0, 0.04, 0.10, 1.03)}
# clean: mood -> (speed factor, loudness, pause before s, pause after s): pace untouched, only the beats
CLEAN = {"calm": (1.0, 1.0, 0.0, 0.14), "excited": (1.0, 1.0, 0.0, 0.12), "shocked": (1.0, 1.0, 0.28, 0.18),
         "sad": (1.0, 1.0, 0.0, 0.16), "angry": (1.0, 1.0, 0.0, 0.12), "suspense": (1.0, 1.0, 0.0, 0.32),
         "funny": (1.0, 1.0, 0.0, 0.14), "curious": (1.0, 1.0, 0.0, 0.16)}
CLEAN_AF = f"highpass=f=60,loudnorm=I={-18.8}:TP=-2:LRA=11"  # loudness only
QUOTE = (1.05, 1.07)  # gossip: quoted speech a little quicker and higher, the storyteller "doing the voice"
QUOTES = re.compile(r'([“"][^”"]+[”"])')
LINE_RMS = 0.085          # punchy: every line is brought to this level (about -21 dBFS) before its mood nudge
MASTER_LUFS = -18.8       # where the renders expect the voice (story.render / v3.render_chat add a fixed +4.8 dB)
# ffmpeg chain: rumble cut, a little less boxiness, presence + air lift, fast compressor, steady loudness
MASTER_AF = ("highpass=f=85,equalizer=f=320:t=q:w=1.1:g=-2.5,equalizer=f=2800:t=q:w=1.0:g=3.5,"
             "equalizer=f=7500:t=q:w=1.2:g=2.5,acompressor=threshold=-22dB:ratio=4:attack=4:release=60:makeup=4,"
             f"loudnorm=I={MASTER_LUFS}:TP=-2:LRA=6")
_STYLE_CACHE: dict[str, object] = {}


def voice_of(k: Kokoro, v: str):
    """'af_bella' or a blend 'af_bella:60+af_heart:40' -> what Kokoro.create takes."""
    if "+" not in v and ":" not in v:
        return v
    if v not in _STYLE_CACHE:
        parts = [p.split(":") for p in v.split("+")]
        w = np.array([float(p[1]) if len(p) > 1 else 1.0 for p in parts], np.float32)
        vecs = [np.asarray(k.get_voice_style(p[0]), np.float32) for p in parts]
        _STYLE_CACHE[v] = sum(x * (wi / w.sum()) for x, wi in zip(vecs, w)).astype(np.float32)
    return _STYLE_CACHE[v]


def _level(audio: np.ndarray) -> np.ndarray:
    """Same speech loudness for every line: RMS over the voiced part only (silence doesn't pull it down)."""
    a = np.asarray(audio, np.float32)
    voiced = a[np.abs(a) > 0.02]
    rms = float(np.sqrt(np.mean(voiced ** 2))) if voiced.size > 200 else float(np.sqrt(np.mean(a ** 2)) or 1.0)
    return a * (LINE_RMS / max(rms, 1e-4))


def pitch(audio: np.ndarray, p: float, sr: int = 24000) -> np.ndarray:
    """Pitch times p, length kept (ffmpeg asetrate + atempo; no extra Python packages)."""
    if abs(p - 1.0) < 0.004 or not shutil.which("ffmpeg"):
        return audio
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af",
                        f"asetrate={sr * p:.1f},aresample={sr},atempo={1 / p:.5f}", "-f", "f32le", "-"],
                       input=np.asarray(audio, np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)


def mood_of(ln: dict) -> str:
    """gossip: the writers often leave "calm" (fastcraft guesses moods from end punctuation only), so read the line."""
    m, t = ln.get("mood") or "calm", ln["text"].strip()
    if m not in ("calm", "curious"):
        return m
    if t.endswith("!") and len(t.split()) <= 9:
        return "shocked"          # a short exclaimed line is the reveal
    if t.endswith("!"):
        return "excited"
    if t.endswith(("...", "…")):
        return "suspense"
    return "curious" if t.endswith("?") else m


def say(k: Kokoro, text: str, voice, speed: float, p: float) -> tuple[np.ndarray, int]:
    """gossip: one line, with any quoted speech in the raised "doing the voice" tone."""
    parts = [x for x in QUOTES.split(text) if x.strip()]
    out, sr = [], 24000
    for x in parts:
        q = QUOTES.fullmatch(x.strip()) is not None
        a, sr = k.create(x.strip(), voice=voice, speed=min(1.5, speed * (QUOTE[0] if q else 1.0)), lang="en-us")
        out += [pitch(_level(a), p * (QUOTE[1] if q else 1.0), sr), np.zeros(int(0.04 * sr), np.float32)]
    return np.concatenate(out[:-1]) if out else np.zeros(1, np.float32), sr


def master(out: str, af: str | None = None) -> None:
    """In place: the radio-style pass for "punchy"/"gossip", loudness only for "clean" (timing unchanged)."""
    if not shutil.which("ffmpeg"):
        print("tts: ffmpeg not found, voice left unmastered", file=sys.stderr)
        return
    tmp = str(Path(out).with_suffix(".m.wav"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out, "-af", af or MASTER_AF, "-ar", "24000", "-ac", "1", tmp],
                   check=True)
    Path(tmp).replace(out)


def speak(k: Kokoro, voice: str, speed: float, out: str, lines: list[dict], pause: float = 1.0,
          style: str = "old") -> None:
    gossip, clean = style == "gossip", style == "clean"
    punchy = style == "punchy" or gossip or clean  # all three level every line
    table = CLEAN if clean else GOSSIP if gossip else PUNCHY if punchy else MOODS
    parts, spans, t, sr = [], [], 0.0, 24000
    for ln in lines:
        sp, gain, pre, post, *pp = table.get(mood_of(ln) if gossip or clean else ln.get("mood"), table["calm"])
        pre, post = pre * pause, post * pause  # pause < 1: tighter pacing for the fast 3-minute format
        v = voice_of(k, ln.get("voice", voice))
        if gossip:  # +-1.5% drift, fixed per sentence so a re-render sounds the same
            drift = 1 + (int(hashlib.md5(ln["text"].encode()).hexdigest()[:4], 16) / 65535 - 0.5) * 0.03
            audio, sr = say(k, ln["text"], v, speed * sp, pp[0] * drift)
        else:
            audio, sr = k.create(ln["text"], voice=v, speed=min(1.5, speed * sp), lang="en-us")
        if punchy:
            audio = _level(audio)
        t += pre
        spans.append({"start": round(t, 3), "end": round(t + len(audio) / sr, 3)})
        t += len(audio) / sr + post
        parts += [np.zeros(int(pre * sr)), np.clip(audio * gain, -1, 1), np.zeros(int(post * sr))]
    sf.write(out, np.concatenate(parts).astype(np.float32), sr)
    if punchy:
        master(out, CLEAN_AF if clean else None)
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
            speak(k, j["voice"], j["speed"], j["out"], j["lines"], j.get("pause", 1.0), j.get("style", "old"))
        return
    lines = json.loads(text) if text.startswith("[") else [{"text": text, "mood": "calm"}]
    speak(k, sys.argv[1], float(sys.argv[2]), sys.argv[3], lines, style=sys.argv[4] if len(sys.argv) > 4 else "old")


if __name__ == "__main__":
    main()
