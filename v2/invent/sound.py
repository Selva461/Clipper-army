"""The soundtrack: narration over an original score and machine sounds. Everything is synthesised here, so there is nothing to
license and nothing for Content ID to match. The score is a plucked string and a hand drum in a five-note scale (Mohanam)."""
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter, resample_poly, sosfilt

SR, BPM = 48000, 104
SCALE = [0, 2, 4, 7, 9]
BANG_AT = 0.42                               # web/cooker.js bursts the pot at the same moment
MUSIC_DB, SFX_DB = -20, -17                 # under the voice (runbook R9.1: music 18 to 24 dB under)


def band(x, lo=None, hi=None):
    kind = "bandpass" if lo and hi else "highpass" if lo else "lowpass"
    return sosfilt(butter(2, [lo, hi] if lo and hi else lo or hi, kind, fs=SR, output="sos"), x)


def pluck(note, dur, rng):
    f, n = 146.83 * 2 ** (note / 12), int(dur * SR)
    p = int(SR / f)
    x = np.zeros(n)
    x[:p] = band(rng.uniform(-1, 1, p), hi=5200)
    a = np.zeros(p + 2)                      # a string: each round trip comes back a little duller and quieter
    a[0], a[p], a[p + 1] = 1, -0.497, -0.497
    return lfilter([1], a, x) * np.minimum(1, (n - np.arange(n)) / (0.05 * SR))


def drum(kind, rng):
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    if kind == "low":
        return np.sin(2 * np.pi * (72 * t + 5.5 * (1 - np.exp(-t * 22)))) * np.exp(-t * 11)
    return (np.sin(2 * np.pi * 392 * t) + 0.6 * np.sin(2 * np.pi * 790 * t)) * np.exp(-t * 26) * 0.6 + band(rng.normal(0, 1, n), lo=2500) * np.exp(-t * 90) * 0.35


def put(bus, x, at, gain=1.0):
    i = int(at * SR)
    x = x[: max(0, len(bus) - i)]
    bus[i:i + len(x)] += x * gain


def score(dur, rng):
    bus, beat = np.zeros(int(dur * SR)), 60 / BPM
    bars = int(dur / (4 * beat)) + 1
    for b in range(bars):
        root = [0, 0, 9 - 12, 7 - 12][b % 4]
        for k in range(8):
            at = (b * 4 + k / 2) * beat
            if at >= dur:
                break
            if k in (0, 3, 6):
                put(bus, drum("low", rng), at, 0.8)
            if k in (2, 4, 5, 7) and b:
                put(bus, drum("high", rng), at + 0.004 * rng.random(), 0.34 if k != 4 else 0.5)
            if k in (0, 2, 3, 5, 6):
                step = SCALE[(b * 2 + k * 3) % 5] + (12 if (b + k) % 3 else 0)
                put(bus, pluck(step + (root if k == 0 else 0), 1.6, rng), at, 0.55)
    return bus


def machine(kind, dur, rng):
    n = int(dur * SR)
    t, noise = np.arange(n) / SR, rng.normal(0, 1, n)
    if kind == "fan":
        return band(noise, 180, 900) * (0.55 + 0.45 * np.sin(2 * np.pi * 2.1 * t))
    if kind == "swirl":
        return band(noise, 500, 2200) * (0.4 + 0.6 * np.sin(np.pi * 0.43 * t) ** 2) * 0.5
    if kind == "motor":
        return (np.sin(2 * np.pi * 96 * t) + 0.5 * np.sin(2 * np.pi * 192 * t)) * 0.4 + band(noise, 900, 3000) * (np.sin(2 * np.pi * 7 * t) > 0.75) * 0.5
    if kind == "water":
        return band(noise, 250, 1400) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.8 * t) ** 2)
    if kind == "sparks":
        return band(noise * (rng.random(n) > 0.9985).astype(float) * 14, lo=1800) + band(noise, lo=3500) * (rng.random(n // 480 + 1).repeat(480)[:n] > 0.8) * 0.5
    if kind == "steam":
        return band(noise, 2200, 9000) * (0.35 + 0.65 * np.clip(np.sin(2 * np.pi * 0.55 * t), 0, 1))
    if kind == "grind":
        return sum(np.sin(2 * np.pi * 172 * h * t + 0.6 * np.sin(2 * np.pi * 3 * t)) / h for h in (1, 2, 3, 5)) * 0.35 + band(noise, 700, 5000) * 0.6
    if kind == "burst":                      # a rising rattle, then the bang BANG_AT of the way through
        bang = BANG_AT * dur
        return band(noise, 300, 1500) * np.clip(t / bang, 0, 1) ** 2 * (t < bang) * 0.4 + (t >= bang) * np.exp(-np.maximum(0, t - bang) * 5) * (np.sin(2 * np.pi * 55 * t) * 2 + band(noise, hi=3000) * 3)
    if kind == "scratch":
        return band(noise, 1500, 6000) * np.abs(np.sin(2 * np.pi * 2.55 * t))
    return sum(np.sin(2 * np.pi * 100 * h * t) / h for h in (1, 2, 3)) * 0.5


def whoosh(rng):
    n = int(0.42 * SR)
    t = np.linspace(0, 1, n)
    return band(rng.normal(0, 1, n), 400, 4200) * np.sin(np.pi * t) ** 3


def rms(x):
    loud = np.abs(x) > 1e-3
    return float(np.sqrt(np.mean(x[loud] ** 2))) if loud.any() else 1.0


def level(x, db, ref):
    return x / rms(x) * ref * 10 ** (db / 20)


def mix(folder, timeline):
    """build/<film>/voice.wav + timeline.json -> build/<film>/mix.wav, mastered to -14 LUFS with peaks under -1 dB."""
    folder, rng = Path(folder), np.random.default_rng(11)
    raw, sr = sf.read(folder / "voice.wav")
    n = int(timeline["dur"] * SR)
    voice = np.resize(np.concatenate([resample_poly(raw, SR, sr), np.zeros(n)]), n)
    ref = 0.1 if timeline["draft"] else rms(voice)
    fx = np.zeros(n)
    for i, s in enumerate(timeline["scenes"]):
        if s.get("sound"):
            x = machine(s["sound"], s["t1"] - s["t0"], rng)
            fade = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / (0.12 * SR))
            put(fx, level(x, SFX_DB - 6, ref) * fade, s["t0"])
        if i:
            put(fx, level(whoosh(rng), SFX_DB, ref), s["t0"] - 0.2)
    music = level(score(timeline["dur"], rng), MUSIC_DB, ref)
    out = (voice + fx + music) * np.minimum(1, (n - np.arange(n)) / (0.7 * SR))
    sf.write(folder / "premix.wav", (out / max(1.0, np.abs(out).max())).astype(np.float32), SR)
    measured = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(folder / "premix.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    m = dict(re.findall(r'"(\w+)" : "([-\d.a-z]+)"', measured))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(folder / "premix.wav"), "-af",
                    f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}",
                    "-ar", str(SR), "-ac", "2", str(folder / "mix.wav")], check=True)
    return folder / "mix.wav"
