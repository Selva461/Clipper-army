"""The soundtrack: narration, an original score that follows the scenes, and battle sound. Almost everything is synthesised here;
blades, steps and breaking wood have real recordings on top (sounds/, all CC0), so nothing has to be licensed.

`build(scenes, texts, out, battle)` writes one mastered WAV (-14 LUFS, -1 dBTP) for any list of scenes, long film or Short.
"""
import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

import voice

SR, LEAD = 48000, 0.15
METRES = 0.22                       # one diagram pixel, as in web/battle.js
UNDER = -8         # the noise, however loud, stays this far under a word
MUSIC_DB, SFX_DB, HIT_DB = -20, -19, 4         # under the voice (runbook: music 18 to 24 dB under); HIT_DB: the top of a blow, 8 dB under the tops of the voice
MOUNTED = ("horse", "elephant", "chariot")
CHORDS = [(38, 45, 50, 53), (34, 41, 50, 53), (31, 43, 50, 58), (33, 45, 52, 57),          # Dm  Bb  Gm  Am
          (38, 45, 50, 57), (36, 43, 52, 55), (34, 46, 50, 53), (33, 45, 49, 52)]          # Dm  C   Bb  A
TUNE = [(0, 62, 3), (3, 65, 1), (4, 64, 2), (6, 57, 2), (8, 58, 3), (11, 57, 1), (12, 55, 1.5), (13.5, 57, 2.5)]


def hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def band(x, lo=None, hi=None, order=2):
    if lo and hi:
        sos = butter(order, [lo, hi], "bandpass", fs=SR, output="sos")
    else:
        sos = butter(order, lo or hi, "highpass" if lo else "lowpass", fs=SR, output="sos")
    return sosfilt(sos, x).astype(np.float32)


def put(bus, x, at, gain=1.0, pan=0.0):
    """Add a mono sound to a stereo bus at a time in seconds."""
    i = max(0, int(at * SR))
    x = x[: max(0, bus.shape[1] - i)]
    if len(x):
        bus[0, i:i + len(x)] += x * gain * math.cos((pan + 1) * math.pi / 4) * 1.414
        bus[1, i:i + len(x)] += x * gain * math.sin((pan + 1) * math.pi / 4) * 1.414


def db(v):
    return 10 ** (v / 20)


def rms(x):
    loud = np.abs(x) > 1e-4
    return float(np.sqrt(np.mean(x[loud] ** 2))) if loud.any() else 1.0


# ------------------------------------------------------------------ instruments
def envelope(n, attack, release):
    t = np.arange(n) / SR
    return (np.clip(t / attack, 0, 1) * np.clip((n / SR - t) / release, 0, 1)).astype(np.float32)


def strings(note, dur, rng, bright=1.0):
    """A small section: five detuned bowed voices with a slow vibrato."""
    n, f = int(dur * SR), hz(note)
    t, out = np.arange(n, dtype=np.float32) / SR, np.zeros(n, np.float32)
    for _ in range(5):
        vib = 0.0035 * np.sin(2 * np.pi * (4.6 + rng.random()) * t + rng.random() * 6)
        ph = 2 * np.pi * f * (1 + rng.normal(0, 0.0028)) * (t + np.cumsum(vib) / SR) + rng.random() * 6
        for h in range(1, 9):
            if f * h < 7000:
                out += np.sin(ph * h) / h ** (1.9 - 0.5 * bright)
    return out * envelope(n, min(1.4, dur / 3), min(1.8, dur / 3)) / 5


def choir(note, dur, rng):
    n = int(dur * SR)
    t, f, raw = np.arange(n, dtype=np.float32) / SR, hz(note), np.zeros(n, np.float32)
    for _ in range(4):
        ph = 2 * np.pi * f * (1 + rng.normal(0, 0.004)) * t + 0.35 * np.sin(2 * np.pi * (4.8 + rng.random()) * t) + rng.random() * 6
        for h in range(1, 13):
            raw += np.sin(ph * h) / h
    out = band(raw, 480, 780) + 0.55 * band(raw, 950, 1250) + 0.15 * band(raw, 2300, 2900)      # an open "ah"
    return out * envelope(n, min(1.8, dur / 3), min(2.0, dur / 3)) / 4


def horn(note, dur):
    n, f = int(dur * SR), hz(note)
    t = np.arange(n, dtype=np.float32) / SR
    swell = np.clip(t / 0.18, 0, 1) * (0.7 + 0.3 * np.clip(t / 1.2, 0, 1))
    ph = 2 * np.pi * f * t + 0.05 * np.sin(2 * np.pi * 5 * t) * np.clip(t - 0.4, 0, 1)
    out = sum(np.sin(ph * h) * swell ** (1 + h * 0.35) / h ** 1.25 for h in range(1, 10))
    return (out * envelope(n, 0.09, min(0.5, dur / 3))).astype(np.float32) * 0.5


def drum(f0=58, decay=0.55, slap=0.25, seed=0):
    n = int(decay * 4 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.1 * np.exp(-t * 26))) / SR) * np.exp(-t / decay * 2.4)
    skin = band(np.random.default_rng(seed).standard_normal(n).astype(np.float32), 180, 1400) * np.exp(-t * 34)
    return np.tanh((body + slap * skin) * 1.4).astype(np.float32)


def boom():
    n = int(5 * SR)
    t = np.arange(n) / SR
    low = np.sin(2 * np.pi * np.cumsum(34 + 40 * np.exp(-t * 7)) / SR) * np.exp(-t * 1.1)
    brass = sum(np.sin(2 * np.pi * 73.4 * h * d * t) / h for h in range(1, 14) for d in (0.997, 1.0, 1.004))
    return np.tanh(low * 1.6 + band(brass.astype(np.float32), hi=900) * 0.28 * np.exp(-t * 1.5) * np.clip(t / 0.03, 0, 1)).astype(np.float32)


def riser(dur, rng):
    n = int(dur * SR)
    k = np.linspace(0, 1, n, dtype=np.float32)
    x = rng.standard_normal(n).astype(np.float32)
    return band(x, 300, 1200) * k ** 3 * (1 - k) + band(x, 1500, 6000) * k ** 4


def room(bus, seconds=2.6, wet=0.3, seed=5):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = bus.copy()
    for ch in range(2):
        ir = band(rng.standard_normal(n).astype(np.float32), 120, 5200) * np.exp(-t * 6.0 / seconds)
        ir /= np.sqrt(np.sum(ir ** 2))
        out[ch] += wet * fftconvolve(bus[ch], ir)[: bus.shape[1]].astype(np.float32)
    return out


# ------------------------------------------------------------------ battle sounds
@lru_cache(maxsize=None)
def recordings(kind):
    return [wavfile.read(f)[1].astype(np.float32) / 32768 for f in sorted((Path(__file__).parent / "sounds").glob(f"{kind}_*.wav"))]


def recorded(rng, kind, slow=1.0):
    """One of our recordings, each time at another speed (so another pitch), or the ear hears the same sound twice. slow: over 1 makes it deeper and heavier."""
    x = recordings(kind)[int(rng.integers(len(recordings(kind))))]
    return np.interp(np.arange(0, len(x) - 1, rng.uniform(0.86, 1.16) / slow), np.arange(len(x)), x).astype(np.float32)


def layered(n, *layers):
    """Sounds on top of each other in n samples: (second it begins, the sound, how loud), the loudest point at 1."""
    out = np.zeros(n, np.float32)
    for at, x, g in layers:
        i = int(at * SR)
        out[i:i + len(x)] += x[: n - i] * g
    return out / np.abs(out).max()


def blade(rng):
    n = int(rng.uniform(0.25, 0.7) * SR)
    t, f = np.arange(n) / SR, rng.uniform(1300, 3000)
    ring = sum(np.sin(2 * np.pi * f * m * t + rng.random() * 6) * np.exp(-t * (9 + 5 * k)) / (k + 1) for k, m in enumerate((1, 1.71, 2.43, 3.19, 4.6)) if f * m < 15000)
    return (ring * 0.5 + rng.standard_normal(n) * np.exp(-t * 150) * 0.6).astype(np.float32)


def thud(rng):
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    return (band(rng.standard_normal(n).astype(np.float32), 90, 700) * np.exp(-t * 32) * 3 + np.sin(2 * np.pi * rng.uniform(80, 130) * t) * np.exp(-t * 26)).astype(np.float32)


def hoof(rng):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * rng.uniform(70, 110) * t) * np.exp(-t * 45) + band(rng.standard_normal(n).astype(np.float32), 200, 900) * np.exp(-t * 55)).astype(np.float32)


def trumpet_elephant(rng):
    n = int(rng.uniform(1.1, 1.8) * SR)
    t = np.arange(n) / SR
    k = t / t[-1]
    f = rng.uniform(330, 430) * (1 + 0.9 * np.sin(np.pi * k) ** 0.7) * (1 + 0.03 * np.sin(2 * np.pi * 27 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR + 0.8 * band(rng.standard_normal(n).astype(np.float32), hi=90) * 4
    x = sum(np.sin(ph * h) / h ** 0.8 for h in range(1, 12)).astype(np.float32)
    return np.tanh(band(x, 500, 3800) * 1.2) * envelope(n, 0.06, 0.35)


def roar(n, rng):
    """Thousands of men shouting: noise through moving vowel bands, never a single voice."""
    x, t = rng.standard_normal(n).astype(np.float32), np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for lo, hi, g in ((260, 520, 1.0), (560, 900, 0.8), (1000, 1500, 0.35)):
        swell = 0.6 + 0.4 * np.sin(2 * np.pi * rng.uniform(0.11, 0.27) * t + rng.random() * 6) * np.sin(2 * np.pi * rng.uniform(0.4, 0.8) * t + rng.random() * 6)
        out += band(x, lo, hi) * swell.astype(np.float32) * g
    return out


def clash(rng):
    """One blow close to the camera: two blades, the shield behind them and the weight of the man."""
    return layered(int(0.8 * SR), (0, recorded(rng, "clash", 1.35), 0.85), (0.004, recorded(rng, "metal", 0.8), 0.35), (0.012, blade(rng), 0.22), (0.01, recorded(rng, "wood", 1.3), 0.5),
                   (0.02, thud(rng), 1.0), (0.05, drum(74, 0.12, 0.6, int(rng.integers(99))), 0.55), (0.12, recorded(rng, "leather"), 0.15))


def step(rng):
    """One man's foot on dry ground."""
    return recorded(rng, "step", 1.1)


def shout(rng, dur=0.7, men=14):
    """A line of men shouting one "ha!" together: many throats, each with its own pitch and moment."""
    n = int((dur + 0.3) * SR)
    t, out = np.arange(n) / SR, np.zeros(n, np.float32)
    for _ in range(men):
        late, length, f0 = rng.uniform(0, 0.12), dur * rng.uniform(0.6, 1.0), rng.uniform(115, 230)
        k = np.clip((t - late) / length, 0, 1)
        pitch = f0 * (1 + 0.22 * np.sin(np.pi * np.sqrt(k)) - 0.25 * k) * (1 + 0.012 * np.sin(2 * np.pi * rng.uniform(5, 8) * t))
        throat = (np.cumsum(pitch) / SR) % 1.0 * 2 - 1
        out += (throat * np.clip((t - late) / 0.03, 0, 1) * (1 - k) ** 0.6).astype(np.float32)
    out += rng.standard_normal(n).astype(np.float32) * np.abs(out) * 0.35
    vowel = band(out, 550, 950) + 0.8 * band(out, 1050, 1500) + 0.3 * band(out, 2300, 3100)
    return vowel / (np.abs(vowel).max() + 1e-9)


def laugh(rng):
    """Hundreds of men laughing: ha, ha, ha, ha, each a little lower and softer, and nobody quite together."""
    out = np.zeros(int(2.2 * SR), np.float32)
    for late, g in ((0, 1.0), (0.11, 0.7), (0.27, 0.5)):
        for k in range(6):
            x = shout(rng, 0.13, 9) * g * 0.86 ** k
            i = int((late + k * 0.215 + rng.uniform(0, 0.03)) * SR)
            out[i:i + len(x)] += x[: len(out) - i]
    return out / np.abs(out).max()


def knock(rng):
    """A mallet on a wooden post."""
    n = int(0.3 * SR)
    t, f = np.arange(n) / SR, rng.uniform(210, 330)
    wood = sum(np.sin(2 * np.pi * f * m * t) * np.exp(-t * d) * g for m, d, g in ((1, 26, 1.0), (2.76, 40, 0.5), (5.4, 70, 0.25)))
    return (wood + band(rng.standard_normal(n).astype(np.float32), 700, 3500) * np.exp(-t * 170) * 1.2).astype(np.float32) * 0.6 + layered(n, (0, recorded(rng, "wood", 1.1), 1.0)) * 0.55


def crunch(rng):
    """A foot comes down on something sharp: a few dry splinters at once, and the weight behind them."""
    n = int(0.45 * SR)
    out = np.zeros(n, np.float32)
    for at, g in ((0, 1.0), (0.012, 0.8), (0.03, 0.9), (0.052, 0.6), (0.085, 0.45), (0.13, 0.25)):
        m = int(rng.uniform(0.02, 0.06) * SR)
        i = int(at * SR)
        out[i:i + m] += band(rng.standard_normal(m).astype(np.float32), rng.uniform(500, 900), rng.uniform(3500, 6500)) * np.exp(-np.arange(m) / SR * rng.uniform(70, 120)) * g
    return layered(n, (0, out, 1.0), (0, recorded(rng, "twigs", 1.2), 0.7), (0, thud(rng), 0.9))


def crack(rng):
    """Thick posts bend, split and come down: a run of snaps that gets faster, then the weight of it."""
    n = int(2.2 * SR)
    out = np.zeros(n, np.float32)
    for k in range(34):
        at = 0.55 * (k / 33) ** 0.6 + (0.5 * rng.random() ** 2 if k > 24 else 0)
        m = int(rng.uniform(0.03, 0.12) * SR)
        t = np.arange(m) / SR
        snap = band(rng.standard_normal(m).astype(np.float32), rng.uniform(250, 700), rng.uniform(2200, 5200)) * np.exp(-t * rng.uniform(40, 110))
        i = int(at * SR)
        out[i:i + m] += snap * rng.uniform(0.4, 1.4)
    for at, f0 in ((0.52, 40), (0.72, 52), (0.95, 46)):
        x = drum(f0, 0.3, 0.6, int(f0))
        i = int(at * SR)
        x = x[: n - i]
        out[i:i + len(x)] += x * 0.8
    return layered(n, (0, out, 1.0), (0, recorded(rng, "creak", 1.7), 1.1), (0.25, recorded(rng, "twigs", 1.8), 1.2), (0.42, recorded(rng, "wood", 1.8), 1.3), (0.6, recorded(rng, "wood", 2.0), 1.1), (0.9, recorded(rng, "creak", 1.9), 0.6))


def chant(rng):
    """One beat of a war cry: thousands of low voices on the same syllable, and their spears on their shields."""
    n = int(0.9 * SR)
    t, x = np.arange(n) / SR, rng.standard_normal(n).astype(np.float32)
    voices = sum(np.sin(2 * np.pi * np.cumsum(f * (1 - 0.18 * t / 0.9)) / SR + rng.random() * 6) for f in rng.uniform(84, 150, 40)).astype(np.float32) / 9
    cry = band(np.tanh(voices * 1.5) + 0.5 * x, 160, 950) * envelope(n, 0.05, 0.6)
    shields = np.zeros(n, np.float32)
    for late in np.abs(rng.normal(0, 0.022, 16)):
        hit = thud(rng)[: n - int(late * SR)]
        shields[int(late * SR):int(late * SR) + len(hit)] += hit * 0.2
    return cry + shields


def rocks(bus, hits, start, dur, k, rng):
    """Heavy rocks roll down a hill: the ground growls, they hit it again and again, and the last one comes right past you."""
    n = min(int((dur + 0.3) * SR), bus.shape[1] - int(start * SR))
    i, t = int(start * SR), np.arange(n) / SR
    grow = (0.2 + 0.8 * np.clip(t / dur, 0, 1) ** 1.5) * envelope(n, 0.2, 0.3)
    for ch in range(2):
        x = rng.standard_normal(n).astype(np.float32)
        bus[ch, i:i + n] += (band(x, 35, 170) * 2.2 + band(x, 170, 600) * 0.7 * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t))) * grow * k
    for m in range(int(7 * dur)):
        at = dur * (m + rng.random()) / int(7 * dur)
        put(hits, thud(rng), start + at, k * (0.25 + 0.6 * (at / dur) ** 2) * rng.uniform(0.6, 1), rng.uniform(-0.8, 0.8))
    put(hits, drum(42, 0.5, 0.6), start + dur - 0.42, 0.8 * k)


def horde(bus, hits, start, dur, k, rng):
    """A sea of men on the move: the ground shakes and the war cry comes nearer, from a murmur behind the hills to all around you."""
    n = min(int((dur + 0.4) * SR), bus.shape[1] - int(start * SR))
    i, near = int(start * SR), np.linspace(0.25, 1, n, dtype=np.float32) ** 1.6
    edge = envelope(n, 0.25, 0.5) * near * k
    for ch in range(2):
        bus[ch, i:i + n] += (roar(n, rng) * 0.4 + band(rng.standard_normal(n).astype(np.float32), 28, 95) * 1.1) * edge
    for t in np.arange(0.15, dur - 0.3, 0.92):
        g = 0.25 + 0.75 * (t / dur) ** 1.4
        put(hits, band(chant(rng), hi=500 + 5000 * g * g), start + t, 1.15 * k * g, rng.uniform(-0.25, 0.25))


def whoosh(dur, rng):
    n = int(dur * SR)
    k = np.linspace(0, 1, n, dtype=np.float32)
    x = rng.standard_normal(n).astype(np.float32)
    return (band(x, 180, 700) * np.sin(np.pi * k) ** 2 + band(x, 900, 3800) * np.sin(np.pi * k) ** 5 * 0.8) * 0.9


def rush(dur, rng):
    """Water that runs by: a wide low noise that swells, and a bright one that gurgles."""
    n = int(max(.4, dur) * SR)
    t, x = np.arange(n, dtype=np.float32) / SR, rng.standard_normal(n).astype(np.float32)
    ends = np.minimum(1, np.minimum(t, t[::-1]) / .15)
    return (band(x, 120, 700) * (.8 + .2 * np.sin(1.7 * t)) + band(x, 900, 4200) * (.35 + .25 * np.sin(5.3 * t + 2 * np.sin(1.1 * t)))) * ends * .55


def blaze(dur, rng):
    """Dry grass that burns: a soft roar and many small cracks."""
    n = int(max(.4, dur) * SR)
    t, x = np.arange(n, dtype=np.float32) / SR, rng.standard_normal(n).astype(np.float32)
    out = band(x, 90, 500) * (.5 + .15 * np.sin(2.9 * t))
    for at in rng.integers(0, max(1, n - 900), int(22 * dur) + 1):
        out[at:at + 900] += band(rng.standard_normal(900).astype(np.float32), 1500, 7000) * np.exp(-np.arange(900, dtype=np.float32) / 130) * rng.uniform(.3, 1.4)
    return out * np.minimum(1, np.minimum(t, t[::-1]) / .15) * .6


QUIET = dict(fight=0, feet=0, hooves=0, elephants=0)


def heard(scene):
    """A planned scene says itself what is heard, by sentence: (what, from, to, how strong) in seconds of the scene."""
    cues = scene["cues"]

    def start(first):
        if isinstance(first, list):                                  # [sentence, seconds after its picture appears]
            return (cues[first[0]][0] - 0.12 if first[0] else 0.0) + first[1]
        i, late = int(first), first % 1
        return cues[i][0] - 0.12 + late * (cues[i][1] - cues[i][0]) if late else 0.0 if i == 0 else cues[i][0] - 0.1          # the same sum as in stage.js, so that sound and picture meet

    return [(what, start(first), scene["dur"] if last == len(cues) - 1 else cues[last][1] + 0.15, k) for what, first, last, k in scene["sounds"]]


def planned_sound(bus, hits, start, scene, rng):
    for what, a, b, k in heard(scene):
        if what in QUIET:
            battle_sound(bus, hits, start + a, b - a, {**QUIET, what: k}, rng)
        elif what == "rocks":
            rocks(bus, hits, start + a, b - a, k, rng)
        elif what == "horde":
            horde(bus, hits, start + a, b - a, k, rng)
        elif what == "hammer":                                       # many mallets, and one close by that keeps time
            for t in start + a + rng.random(int(11 * (b - a))) * (b - a):
                put(hits, knock(rng), t, 0.22 * k * rng.uniform(0.4, 1), rng.uniform(-0.9, 0.9))
            for t in np.arange(start + a + 0.1, start + b, 0.31):
                put(hits, knock(rng), t, 0.55 * k, 0.25)
        elif what == "crack":
            put(hits, crack(rng), start + a + 0.1, 1.1 * k)
            put(hits, drum(40, 0.9, 0.5), start + a + 0.62, 0.8 * k)            # the ground feels it
        elif what == "horn":
            for note, late in ((50, 0), (57, 0.04), (62, 0.09)):
                put(hits, horn(note, min(2.6, b - a)), start + a + late, 0.38 * k, 0.2)
        elif what == "whoosh":
            put(hits, whoosh(min(1.6, b - a), rng), start + a, 0.5 * k)
        elif what == "laugh":
            put(hits, laugh(rng), start + a, 2.0 * k)
        elif what in ("water", "fire"):
            put(hits, (rush if what == "water" else blaze)(b - a, rng), start + a, 1.0 * k)
        elif what == "crunch":
            put(hits, crunch(rng), start + a, 2.2 * k)
        elif what == "blow":                                         # one blow close by: iron on a shield, and the ground under it
            put(hits, clash(rng), start + a, 1.1 * k)
            put(hits, drum(52, 0.35, 0.5), start + a, 0.8 * k)
        elif what == "knock":
            put(hits, thud(rng), start + a + 0.95, 0.9 * k)
            put(hits, knock(rng), start + a + 0.95, 0.9 * k)


def action(battle, name):
    """What can be heard in a battle scene: fighting, marching feet, hooves, elephants (0 to 1 each)."""
    ph, sides, units, looks = battle["phases"][name], battle["sides"], battle["units"], battle["looks"]
    a, b = ph["a"], ph["b"]
    mounts = {k: looks[units[k]].get("mount") for k in a if k in units}
    feet = hooves = elephants = 0.0
    for k, mount in mounts.items():
        if max(a[k][4], b[k][4]) < 0.05:
            continue
        moved = math.hypot(b[k][0] - a[k][0], b[k][1] - a[k][1]) * METRES
        if k in ph.get("flows", {}) or k in ph.get("paths", {}) or a[k][4] < 0.05:
            moved = max(moved, 40)
        if mount == "elephant":
            elephants = max(elephants, min(1, 0.35 + moved / 50))
        elif mount in MOUNTED:
            hooves = max(hooves, min(1, moved / 45))
        else:
            feet = max(feet, min(1, moved / 25))
    fight = 0.0
    for state in (a, b):
        for k in mounts:
            for j in mounts:
                if sides[k] == 0 and sides[j] == 1 and min(state[k][4], state[j][4]) > 0.12 and min(state[k][2], state[j][2]) > 0:
                    p, q = state[k], state[j]
                    gap = math.hypot(max(0, abs(p[0] - q[0]) - (p[2] + q[2]) / 2), max(0, abs(p[1] - q[1]) - (p[3] + q[3]) / 2)) * METRES
                    if gap < 9:
                        fight = max(fight, min(1, 0.55 + min(p[2], q[2]) / 900))
    return dict(fight=fight, feet=feet, hooves=hooves, elephants=elephants)


def battle_sound(bus, hits, start, dur, act, rng):
    """The noise of the many goes on `bus`, everything that is one blow, step or cry on `hits`, so neither can bury the other."""
    n = int((dur + 0.6) * SR)
    edge = envelope(n, 0.35, 0.7)
    for ch in range(2):
        i = int(start * SR)
        bed = roar(n, rng) * (0.05 + 0.5 * act["fight"] + 0.12 * act["feet"])
        rumble = band(rng.standard_normal(n).astype(np.float32), 32, 110) * (0.9 * act["hooves"] + 0.7 * act["elephants"] + 0.35 * act["feet"])
        x = (bed + rumble) * edge
        x = x[: bus.shape[1] - i]
        bus[ch, i:i + len(x)] += x
    count = lambda rate: rng.poisson(rate * dur)  # noqa: E731
    when = lambda m: start + rng.random(m) * dur  # noqa: E731
    if act["fight"]:
        for t in when(count(9 * act["fight"])):
            put(hits, blade(rng) if rng.random() < 0.4 else recorded(rng, "metal" if rng.random() < 0.3 else "clash", 1.25), t, 0.05 + 0.20 * rng.random() ** 3, rng.uniform(-0.9, 0.9))
        for t in when(count(14 * act["fight"])):
            put(hits, thud(rng), t, 0.10 + 0.35 * rng.random() ** 2, rng.uniform(-0.8, 0.8))
        for i, t in enumerate(np.arange(start + 0.1, start + dur - 0.3, 0.62)):          # single blows near the camera stand out of the noise; the first is the lines meeting
            put(hits, clash(rng), t + rng.uniform(0, 0.3) * (i > 0), (1.0 if i == 0 else rng.uniform(0.4, 0.8)) * act["fight"], rng.uniform(-0.6, 0.6))
        for t in np.arange(start + 0.15, start + dur - 0.8, 2.9):
            put(hits, shout(rng), t + rng.uniform(0, 0.8), 0.6 * act["fight"], rng.uniform(-0.6, 0.6))
    if act["feet"] and not act["fight"]:
        for beat in np.arange(start + 0.2, start + dur, 0.54):
            for _ in range(9):
                put(hits, thud(rng), beat + rng.normal(0, 0.028), 0.08 * act["feet"], rng.uniform(-0.8, 0.8))
                put(hits, step(rng), beat + rng.normal(0, 0.035), 0.12 * act["feet"], rng.uniform(-0.8, 0.8))
    if act["hooves"]:
        for _ in range(int(3 + 9 * act["hooves"])):
            t, pan = start + rng.random() * 0.5, rng.uniform(-0.9, 0.9)
            while t < start + dur:
                for beat in (0, 0.10, 0.21):
                    put(hits, hoof(rng), t + beat + rng.normal(0, 0.008), 0.16 * act["hooves"], pan)
                t += 0.47 + rng.normal(0, 0.02)
        t = start + 0.1
        while t < start + dur:                                                              # one horse close by, over the many
            for beat, g in ((0, 0.8), (0.11, 0.65), (0.22, 1.0)):
                put(hits, hoof(rng), t + beat + rng.normal(0, 0.006), 0.4 * g * act["hooves"], 0.5 * math.sin(t))
            t += 0.46 + rng.normal(0, 0.012)
    if act["elephants"]:
        for i, t in enumerate(np.arange(start + 0.25, start + dur - 1.5, 5.5)):
            put(hits, trumpet_elephant(rng), t + rng.random() * 1.6 * (i > 0), 0.6 * act["elephants"], rng.uniform(-0.6, 0.6))
        for t in np.arange(start + 0.1, start + dur, 0.42):                                  # one heavy foot after the other
            put(hits, drum(44, 0.16, 0.5, int(rng.integers(99))), t + rng.normal(0, 0.02), 0.6 * act["elephants"], rng.uniform(-0.4, 0.4))


# ------------------------------------------------------------------ the score
def score(scenes, starts, total, acts):
    rng = np.random.default_rng(3)
    bus, dry = np.zeros((2, int(total * SR) + SR), np.float32), np.zeros((2, int(total * SR) + SR), np.float32)
    heat = lambda t: next((acts[i]["heat"] for i in range(len(scenes) - 1, -1, -1) if starts[i] <= t + 0.01), 0.3)  # noqa: E731
    bar, k = 8.0, 0
    pads = {}
    for t in np.arange(0, total, bar):
        chord, h = CHORDS[k % len(CHORDS)], heat(t + 1)
        for j, note in enumerate(chord):
            key = (note, j == 0)
            if key not in pads:
                pads[key] = strings(note, bar + 3, rng, 1.2 if j == 0 else 0.8)
            put(bus, pads[key], t, (0.55 if j == 0 else 0.3) * (0.8 + 0.4 * h), (-0.5, 0.5, -0.2, 0.3)[j])
        if h > 0.55 or k % 4 == 3:
            for j, note in enumerate(chord[1:]):
                key = (note, "choir")
                if key not in pads:
                    pads[key] = choir(note + 12, bar + 3, rng)
                put(bus, pads[key], t, 0.8 * (0.4 + h), (-0.4, 0.4, 0)[j])
        if h > 0.7:                                   # a driving low-string figure under the fighting
            for s in np.arange(0, bar, 0.25):
                key = (chord[0] + 12, "short")
                if key not in pads:
                    pads[key] = strings(chord[0] + 12, 0.3, rng, 1.6)
                put(dry, pads[key], t + s, 0.42 if s % 1 else 0.62, -0.25)
        k += 1
    for t in np.arange(bar * 2, total - 18, bar * 6):          # the theme returns every 48 s
        for at, note, length in TUNE:
            put(bus, horn(note - (0 if heat(t) > 0.5 else 12), length), t + at, 0.30, 0.15)
    kit = [drum(52, 0.75, 0.2, 1), drum(68, 0.45, 0.35, 2), drum(96, 0.22, 0.5, 3)]
    for i, s in enumerate(scenes):
        h, t0, end = acts[i]["heat"], starts[i], starts[i] + s["dur"]
        if s["kind"] == "chapter":
            put(bus, boom(), t0 + 0.12, 1.5)
        if i + 1 < len(scenes) and scenes[i + 1]["kind"] == "chapter":
            put(bus, riser(2.2, rng), end - 2.1, 0.9)
        elif s["kind"] == "battle" and i and scenes[i - 1]["kind"] != "battle":
            put(bus, drum(40, 1.4, 0.1, 9), t0, 1.1)
        if h < 0.45:
            continue
        for b, t in enumerate(np.arange(t0 + 0.3, end - 0.3, 0.5)):
            step = b % 8
            hits = {0: (0, 1.0), 3: (0, 0.7), 4: (1, 0.7), 6: (1, 0.55)} if h < 0.7 else {0: (0, 1.0), 1: (2, 0.3), 2: (1, 0.5), 3: (0, 0.8), 4: (0, 0.9), 5: (2, 0.35), 6: (1, 0.7), 7: (1, 0.45)}
            if step in hits:
                d, g = hits[step]
                put(bus, kit[d], t + rng.normal(0, 0.006), g * (0.35 + 0.6 * h), (0, 0.3, -0.35)[d])
                if h > 0.85 and step % 2 == 0:
                    put(bus, kit[2], t + 0.25, 0.3, 0.4)
    return room(bus + dry, 3.0, 0.38)


def narration(scenes, starts, texts, total):
    import soundfile as sf
    out, spoken = np.zeros(int(total * SR) + SR, np.float32), []
    for s, t0 in zip(scenes, starts):
        text = texts[s["index"]]
        if not text:
            continue
        a, sr = sf.read(voice.say(text), dtype="float32")
        a = np.interp(np.arange(int(len(a) * SR / sr)) / SR, np.arange(len(a)) / sr, a).astype(np.float32)
        i = int((t0 + LEAD) * SR)
        out[i:i + len(a)] += a[: len(out) - i]
        spoken += [(t0 + LEAD + b, t0 + LEAD + e, line) for b, e, line in voice.spans(text)]
    return band(out, 70), spoken


def duck(spoken, n, amount=5.0):
    """Lift music and effects by a few dB where nobody is speaking."""
    step = SR // 100
    lift = np.ones(n // step + 2, np.float32)
    for b, e, _ in spoken:
        lift[int((b - 0.12) * 100):int((e + 0.15) * 100)] = 0
    k = np.hanning(41)
    lift = np.convolve(np.pad(lift, 20, "edge"), k / k.sum(), "valid")
    return np.interp(np.arange(n), np.arange(len(lift)) * step, 10 ** (lift * amount / 20)).astype(np.float32)


def below(noise, speech, spoken):
    """Holds the noise down for as long as it would cover a word: it stays `UNDER` the loudest sound of the last and the next syllable.
    In a breath between two words it goes on as it was, without a hole. Where nobody speaks it is as loud as it likes."""
    step = SR // 100
    m = noise.shape[1] // step
    power = lambda x: np.sqrt(np.mean(x[: m * step].reshape(m, step) ** 2, 1) + 1e-12)  # noqa: E731
    widest = lambda x, w: np.lib.stride_tricks.sliding_window_view(np.pad(x, w, "edge"), 2 * w + 1)  # noqa: E731
    voiced, level = power(speech), rms(speech)
    words = np.maximum(widest(voiced, 20).max(1), level * db(-5))             # a word said softly does not silence a battle
    held = np.minimum(1, words * db(UNDER) / np.maximum(power(noise[0]), power(noise[1])))
    says = np.zeros(m, bool)
    for b, e, _ in spoken:
        says[max(0, int(b * 100)):int(e * 100) + 1] = True
    now, at = np.arange(m), np.flatnonzero(says & (voiced > level * db(-18)))
    if len(at):
        held = np.where(says, np.interp(now, at, held[at]), 1)
    k = np.hanning(9)
    gain = np.convolve(np.pad(widest(np.where(says, held, 1), 3).min(1), 4, "edge"), k / k.sum(), "valid")
    return noise * np.interp(np.arange(noise.shape[1]), now * step + step / 2, gain).astype(np.float32)


def hushed(scenes, starts, n):
    """Where a planned scene asks for a `hush`, music and noise fall away, so that one small thing is alone in the world."""
    gain = np.ones(n, np.float32)
    for s, t0 in zip(scenes, starts):
        for what, a, b, k in heard(s) if s["kind"] == "board" else ():
            if what == "hush":
                x = np.arange(n) / SR - t0
                gain *= 1 - 0.97 * k * (np.clip((x - a) / 0.2, 0, 1) * np.clip((b - x) / 0.12, 0, 1)).astype(np.float32)
    return gain


def timeline(scenes):
    starts, t = [], 0.0
    for s in scenes:
        starts.append(t)
        t += s["dur"]
    return starts, t


def build(scenes, texts, out, battle):
    import soundfile as sf
    starts, total = timeline(scenes)
    n, rng = int(total * SR) + SR, np.random.default_rng(11)
    acts = []
    for s in scenes:
        act = action(battle, s["phase"]) if s["kind"] == "battle" else dict(QUIET)
        for what, _, _, k in heard(s) if s["kind"] == "board" else ():
            act[what] = max(act.get(what, 0), k)
        act["heat"] = 0.28 if s["kind"] not in ("battle", "board") else 0.5 + 0.45 * max(act["fight"], 0.8 * act["hooves"], 0.8 * act["elephants"], 0.8 * act.get("horde", 0))
        acts.append(act)
    speech, spoken = narration(scenes, starts, texts, total)
    fx, hits = np.zeros((2, n), np.float32), np.zeros((2, n), np.float32)
    for ch in range(2):
        fx[ch] += band(rng.standard_normal(n).astype(np.float32), 150, 600) * 0.05        # open air, so silence is never digital
    for s, t0, act in zip(scenes, starts, acts):
        if s["kind"] == "battle":
            battle_sound(fx, hits, t0, s["dur"], act, rng)
        elif s["kind"] == "board":
            planned_sound(fx, hits, t0, s, rng)
    fx, hits, music = room(fx, 1.1, 0.22), room(hits, 1.1, 0.22), score(scenes, starts, total, acts)
    level, gain, quiet = rms(speech), duck(spoken, n), hushed(scenes, starts, n)
    mix = np.stack([speech, speech])
    mix += below((music / rms(music) * level * db(MUSIC_DB) + fx / rms(fx) * level * db(SFX_DB)) * gain * quiet + hits * level * db(HIT_DB) * np.sqrt(gain), speech, spoken)     # single blows are loud already, so a pause lifts them half as much
    out = Path(out)
    raw = out.with_suffix(".raw.wav")
    sf.write(raw, (mix[:, : int(total * SR)] / max(1.0, float(np.abs(mix).max()))).T, SR, subtype="PCM_24")
    master(raw, out)
    raw.unlink()
    return spoken, total


def master(src, dst):
    """Two passes, so the loudness lands on target without pumping."""
    want = "loudnorm=I=-14:TP=-1.2:LRA=11"
    squeeze = "acompressor=threshold=-20dB:ratio=2.2:attack=8:release=160:makeup=1.5,alimiter=limit=0.7:attack=3:release=60:level=false"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", f"{squeeze},{want}:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    seen = f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", f"{squeeze},{want}:{seen}", "-ar", str(SR), "-c:a", "pcm_s16le", str(dst)], check=True)


def srt(spoken, path):
    def stamp(x):
        ms = round(x * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    Path(path).write_text("\n".join(f"{k}\n{stamp(b)} --> {stamp(e)}\n{text}\n" for k, (b, e, text) in enumerate(spoken, 1)), encoding="utf-8")
