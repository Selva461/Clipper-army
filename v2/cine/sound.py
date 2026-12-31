"""The soundtrack: narration, an original score that follows the scenes, and battle sound. Almost everything is synthesised here;
blades, steps and breaking wood have real recordings on top (sounds/, all CC0), so nothing has to be licensed.

`build(scenes, texts, out, battle)` writes one mastered WAV (-14 LUFS, -1 dBTP) for any list of scenes, long film or Short.
"""
import json
import math
import re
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
SCORE = "film"     # "classic" brings back the earlier, fully synthesised soundtrack. Changing this line remakes the sound of every video on the next run.
FILM_MUSIC_DB, FILM_LIFT = -19, 6.5        # the film score sits 19 dB under the voice and rises 6.5 dB where nobody speaks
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
    """One mastered WAV for a list of scenes. Plays the film score unless SCORE (or CINE_SCORE) says classic or the orchestra is missing."""
    mode = os.environ.get("CINE_SCORE", SCORE)
    if mode == "film" and orchestra_ready():
        return build_film(scenes, texts, out, battle)
    if mode == "film":
        print("soundtrack: orchestra/ not found, playing the classic score", flush=True)
    return build_classic(scenes, texts, out, battle)


def build_classic(scenes, texts, out, battle):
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


# ====================================================================== the film score (SCORE = "film")
# Real orchestra recordings from the VS Chamber Orchestra: Community Edition (CC0, Versilian Studios), picked and tuned
# into `orchestra/` (see orchestra/LICENCE.txt). Each region gets its own scale, theme, lead instrument and drums.
# The music follows the scenes: calm, tension, battle, climax, and an ending, with hits and swells on the cuts.
import os                                                    # noqa: E402

ORCH = Path(os.environ.get("CINE_ORCHESTRA", Path(__file__).resolve().parent / "orchestra"))
_SAMPLES = {}


def orchestra_ready():
    return (ORCH / "index.json").exists()


def _index():
    if "index" not in _SAMPLES:
        _SAMPLES["index"] = json.loads((ORCH / "index.json").read_text())
    return _SAMPLES["index"]


def _load(rel):
    """One sample as a (2, n) float32 array at SR, levelled so that instruments start equal."""
    if rel not in _SAMPLES:
        import soundfile as sf
        x, sr = sf.read(str(ORCH / rel), dtype="float32", always_2d=True)
        x = x.T
        if sr != SR:
            idx = np.arange(int(x.shape[1] * SR / sr)) * sr / SR
            x = np.stack([np.interp(idx, np.arange(x.shape[1]), c) for c in x]).astype(np.float32)
        head = x[:, : int(1.5 * SR)]
        x = x / (np.sqrt(np.mean(head ** 2)) + 1e-6) * 0.1
        _SAMPLES[rel] = x.astype(np.float32)
    return _SAMPLES[rel]


def _repitch(x, ratio, n):
    """Resample a (2, m) sample so it sounds `ratio` higher (ratio may be an array: a glide), `n` samples long."""
    pos = np.cumsum(np.broadcast_to(np.asarray(ratio, np.float64), (n,))) - (ratio if np.isscalar(ratio) else ratio[0])
    pos = pos[pos < x.shape[1] - 1]
    i = pos.astype(np.int64)
    f = (pos - i).astype(np.float32)
    return (x[:, i] * (1 - f) + x[:, i + 1] * f).astype(np.float32)


def note(inst, midi, dur, vel=0.7, glide=None, release=0.35):
    """One note of a recorded instrument: nearest sample, soft or loud layer by `vel`, tuned by resampling.
    `glide`: an array of semitones over time added to the pitch (slides and ornaments)."""
    rows = _index()[inst]
    near = min(abs(r["midi"] - midi) for r in rows)
    pick = [r for r in rows if abs(r["midi"] - midi) == near]
    soft, loud = min(pick, key=lambda r: r["vel"]), max(pick, key=lambda r: r["vel"])
    n = int((dur + release) * SR)
    out = None
    for r, w in ((soft, 1 - vel), (loud, vel)) if soft is not loud else ((loud, 1.0),):
        if w < 0.02:
            continue
        src = _load(r["file"])
        semis = midi - r["midi"] + (glide[: n] if glide is not None else 0)
        if glide is not None and len(semis) < n:
            semis = np.concatenate([semis, np.full(n - len(semis), semis[-1])])
        y = _repitch(src, 2 ** (np.asarray(semis) / 12), n)
        out = y * w if out is None else _add(out, y * w)
    if out is None or out.shape[1] == 0:
        return np.zeros((2, 1), np.float32)
    m = out.shape[1]
    t = np.arange(m) / SR
    tail = np.clip((dur + release - t) / release, 0, 1) ** 1.5 if m > int(dur * SR) else np.ones(m)
    return (out * tail * (0.35 + 0.65 * vel)).astype(np.float32)


def _add(a, b):
    if a.shape[1] < b.shape[1]:
        a, b = b, a
    a = a.copy()
    a[:, : b.shape[1]] += b
    return a


def hit(inst, vel=0.8, rr=0, pitch=None):
    """A percussion sample; `pitch`: semitones to shift (drums tuned down sound bigger)."""
    rows = sorted(_index()[inst], key=lambda r: r["vel"])
    r = rows[min(len(rows) - 1, int(vel * len(rows)))] if len(rows) > 2 else rows[rr % len(rows)]
    x = _load(r["file"])
    if pitch:
        x = _repitch(x, 2 ** (pitch / 12), int(x.shape[1] / 2 ** (pitch / 12)))
    return x * (0.4 + 0.6 * vel)


def put2(bus, x, at, gain=1.0, pan=0.0, width=1.0):
    """Add a stereo sound; `pan` moves it, `width` < 1 narrows it."""
    i = max(0, int(at * SR))
    x = x[:, : max(0, bus.shape[1] - i)]
    if not x.shape[1]:
        return
    mid, side = (x[0] + x[1]) / 2, (x[0] - x[1]) / 2 * width
    l, r = mid + side, mid - side
    gl, gr = math.cos((pan + 1) * math.pi / 4) * 1.414, math.sin((pan + 1) * math.pi / 4) * 1.414
    bus[0, i:i + len(l)] += l * gain * gl
    bus[1, i:i + len(r)] += r * gain * gr


# ------------------------------------------------------------------ regions
REGION_WORDS = {
    "india": "india indian delhi rajput maratha mughal hindu ganges indus punjab ajmer chauhan prithviraj akbar babur shivaji ashoka kalinga maurya vijayanagara deccan panipat tarain haldighati rana chola golconda bengal assam ahom kamrup gupta harsha pulakeshin raja maharaja sultan of delhi chandragupta talikota narmada parushni vedic rigveda samudragupta",
    "china": "china chinese han qin chu zhao wei shu wu tang song ming yuan cao cao liu bei sun quan xiang yu yangtze yellow river dynasty emperor of china warring states three kingdoms xiongnu luoyang chang'an kaifeng mongol genghis khan tangut xia zhuge",
    "japan_korea": "japan japanese samurai shogun daimyo nobunaga ieyasu tokugawa hideyoshi takeda uesugi minamoto taira kyoto edo korea korean goryeo goguryeo silla baekje joseon yi sun-sin khitan sui ninja katana",
    "middle_east": "persia persian arab arabs caliph muslim islam saladin crusader crusaders jerusalem egypt egyptian pharaoh ramesses assyria assyrian babylon hittite mesopotamia seljuk byzantine byzantium sassanid parthian parthia damascus baghdad anatolia mamluk ottoman sultan cyrus darius xerxes khalid acre antioch nile thutmose megiddo kadesh lachish",
    "greece_rome": "rome roman romans legion legions caesar scipio hannibal carthage carthaginian greek greeks athens sparta spartan macedon macedonian alexander philip phalanx consul senate gaul gauls pompey hoplite pyrrhus italy",
    "europe": "england english france french norman normans viking vikings scots scotland saxon saxons knight knights king of england duke frankish franks teutonic polish poland lithuania holy roman swiss flanders burgundy ireland irish serbia hungary bohemia medieval castle william wallace bruce charlemagne",
    "africa": "africa african mali ghana songhai sundiata kush kushite nubia nubian ethiopia aksum zulu berber berbers numidia numidian kirina dongola makuria",
}


def battle_file(texts):
    """The battle file these narration texts come from (the soundtrack is not told the battle's name, so it finds it by its words)."""
    here = Path(__file__).resolve().parent / "battles"
    probes = [re.sub(r"\{[^{}]*\}", "", t).strip()[:60] for t in texts if t and len(re.sub(r"\{[^{}]*\}", "", t).strip()) > 30][:4]
    if not probes or not here.is_dir():
        return None
    for f in sorted(here.glob("*.txt")):
        body = f.read_text(encoding="utf-8", errors="replace")
        if sum(p in body for p in probes) >= min(2, len(probes)):
            return body
    return None


ROMAN = re.compile(r"\b(rome|roman|romans|legion|legions|caesar|consul|carthage|carthaginian|hannibal|scipio|pompey|greek|greeks|sparta|spartan|athens|athenian|macedon|macedonian|phalanx|hoplite|pyrrhus)\b")
ARAB = re.compile(r"\b(arab|arabs|caliph|muslim|islam|umayyad|berber|berbers|saladin|crusader|crusaders|sultan|persian|persians)\b")


def region_of(texts, battle=None):
    """Which music suits a battle: its own `// music: india` line if it has one, otherwise where its map places lie
    (the middle of them), with the story's words deciding between Rome and the land around it."""
    body = battle_file(texts)
    words = " ".join(t or "" for t in texts).lower()
    if body:
        said = re.search(r"^//\s*music:\s*([a-z_]+)", body, re.M)
        if said and said.group(1) in PALETTE:
            return said.group(1)
        words += " " + body.lower()
        spots = [(float(lon), float(lat)) for lon, lat in re.findall(r"^place:[^,\n]*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)", body, re.M)]
        if spots:
            lon, lat = float(np.median([p[0] for p in spots])), float(np.median([p[1] for p in spots]))
            roman, arab = len(ROMAN.findall(words)), len(ARAB.findall(words))
            if 124 <= lon <= 147 and 30 <= lat <= 46 or (118 <= lon < 124 and re.search(r"\b(goguryeo|korea|korean|silla|baekje)\b", words)):
                return "japan_korea"
            if 98 <= lon <= 135 and 18 <= lat <= 55:
                return "china"
            if 60 <= lon < 98 and 5 <= lat <= 37:
                return "india"
            if lat < 21 and -20 <= lon <= 52:
                return "africa"
            if 24 <= lon <= 63 and 12 <= lat <= 42:
                return "greece_rome" if roman > 2 * arab + 6 and lon < 45 else "middle_east"
            if -12 <= lon < 24 and 20 <= lat < 38:
                return "middle_east" if arab > roman else "greece_rome"
            if 6 <= lon <= 30 and 34 <= lat <= 47:
                return "europe" if re.search(r"\b(serb|serbs|serbian|ottoman|ottomans|knight|knights|crusade|venice|hungarian)\b", words) else "greece_rome"
            if -12 <= lon <= 45 and lat >= 38:
                return "greece_rome" if roman >= 4 else "europe"
            if 45 < lon < 98 and lat > 37:
                return "china" if re.search(r"\b(mongol|mongols|khan|genghis)\b", words) else "middle_east"
    score_ = {r: sum(words.count(" " + w + " ") for w in vocab.split()) for r, vocab in REGION_WORDS.items()}
    best = max(score_, key=score_.get)
    return best if score_[best] >= 2 else "greece_rome"


# Each region: tonic, mode, tempo, the theme (semitones over the tonic, beats), the chords per mood (semitones over the tonic),
# the lead instrument, whether a drone sounds, and its drum pattern (16 steps a bar: instrument, step, strength).
D = 38
PALETTE = {
    "greece_rome": dict(tonic=D, bpm=100, lead="horn", drone=False,
                        theme=[(0, 1.5), (7, .5), (5, 1), (3, 1), (2, 1.5), (3, .5), (0, 2), (0, 1), (3, 1), (5, 1), (7, 1), (8, 1.5), (7, .5), (5, 2)],
                        chords={0: [(0, 3, 7), (-4, 0, 3)], 1: [(0, 3, 7), (0, 3, 7), (-4, 0, 3), (-2, 2, 5)], 2: [(0, 3, 7), (-4, 0, 3), (3, 7, 10), (-2, 2, 5)], 3: [(-4, 0, 3), (-2, 2, 5), (0, 3, 7), (0, 3, 7)]},
                        drums="march"),
    "europe": dict(tonic=D, bpm=92, lead="horn", drone=True,
                   theme=[(0, 1), (2, 1), (3, 2), (5, 1), (3, 1), (2, 1), (0, 1), (-2, 1.5), (0, .5), (3, 2), (2, 2)],
                   chords={0: [(0, 7, 12), (-2, 5, 10)], 1: [(0, 3, 7), (0, 3, 7), (-2, 2, 5), (-4, 0, 3)], 2: [(0, 3, 7), (-2, 2, 5), (-4, 0, 3), (-5, -2, 2)], 3: [(-4, 0, 3), (-2, 2, 5), (0, 3, 7), (0, 3, 7)]},
                   drums="march"),
    "india": dict(tonic=D, bpm=96, lead="shehnai", drone=True,
                  theme=[(7, 1), (8, .5), (7, .5), (5, 1), (4, 1), (1, 1.5), (0, 2.5), (4, .5), (5, .5), (7, 1), (8, 1), (11, 1), (12, 3)],
                  chords={0: [(0, 7, 12), (1, 5, 8)], 1: [(0, 4, 7), (0, 4, 7), (1, 5, 8), (0, 4, 7)], 2: [(0, 4, 7), (1, 5, 8), (5, 8, 12), (0, 4, 7)], 3: [(1, 5, 8), (5, 8, 12), (0, 4, 7), (0, 4, 7)]},
                  drums="dhol"),
    "middle_east": dict(tonic=D, bpm=98, lead="duduk", drone=True,
                        theme=[(0, 1), (1, .5), (4, .5), (5, 1), (7, 1), (8, .5), (7, .5), (5, 1), (4, 1), (1, 1), (0, 3), (-2, 1), (0, 3)],
                        chords={0: [(0, 7, 12), (1, 5, 8)], 1: [(0, 4, 7), (0, 4, 7), (1, 5, 8), (0, 4, 7)], 2: [(0, 4, 7), (1, 5, 8), (-2, 1, 5), (0, 4, 7)], 3: [(5, 8, 12), (1, 5, 8), (0, 4, 7), (0, 4, 7)]},
                        drums="davul"),
    "china": dict(tonic=D, bpm=94, lead="dizi", drone=False,
                  theme=[(7, 1), (10, .5), (12, .5), (10, 1), (7, 1), (5, 1.5), (3, .5), (0, 2), (3, 1), (5, 1), (7, 2), (10, 1), (7, 1), (5, 2)],
                  chords={0: [(0, 7, 12), (-2, 5, 10)], 1: [(0, 7, 10), (0, 7, 10), (-2, 5, 10), (-5, 0, 7)], 2: [(0, 7, 10), (-2, 5, 10), (-5, 0, 7), (3, 10, 15)], 3: [(-2, 5, 10), (3, 10, 15), (0, 7, 12), (0, 7, 12)]},
                  drums="zhangu"),
    "japan_korea": dict(tonic=D, bpm=88, lead="shakuhachi", drone=False,
                        theme=[(0, 1.5), (1, .5), (5, 2), (7, 1), (8, 1), (7, 1), (5, 1), (1, 3), (0, 1), (-4, 1), (0, 3)],
                        chords={0: [(0, 7, 12), (1, 5, 12)], 1: [(0, 7, 12), (0, 7, 12), (1, 5, 8), (0, 5, 7)], 2: [(0, 7, 12), (1, 5, 8), (-4, 0, 5), (0, 5, 7)], 3: [(1, 5, 8), (-4, 0, 5), (0, 7, 12), (0, 7, 12)]},
                        drums="taiko"),
    "africa": dict(tonic=D, bpm=104, lead="flute", drone=False,
                   theme=[(12, 1), (10, .5), (7, .5), (10, 1), (7, 1), (5, 1), (3, 1), (0, 2), (3, .5), (5, .5), (7, 1), (10, 1), (12, 2)],
                   chords={0: [(0, 7, 12), (-2, 5, 10)], 1: [(0, 3, 7), (0, 3, 7), (-2, 2, 5), (-4, 0, 3)], 2: [(0, 3, 7), (-4, 0, 3), (-2, 2, 5), (0, 3, 7)], 3: [(-4, 0, 3), (-2, 2, 5), (0, 3, 7), (0, 3, 7)]},
                   drums="djembe"),
}
LEADS = {   # sample, semitones over the theme (which sits from D3), how long it slides between notes, ornament depth, tone filter
    "horn": ("hn_sus", 12, 0.0, 0.0, None),
    "shehnai": ("oboe", 24, 0.14, 0.35, (700, 6500)),
    "duduk": ("oboe", 12, 0.10, 0.2, (300, 3600)),
    "dizi": ("flute", 24, 0.08, 0.25, (500, None)),
    "shakuhachi": ("flute_nv", 24, 0.12, 0.45, (250, 5000)),
    "flute": ("flute", 24, 0.04, 0.1, None),
}
# 16 steps a bar. Each line: instrument, pitch shift in semitones, then strengths per step ("." silent, 1-9 loud)
GROOVES = {
    "march": {"bdrum": (0, "9...5...7...5..."), "snare": (0, "..3...3...3.5.6."), "timp": (-2, "7.......6......."), "tumba": (-4, "....4.......4.2.")},
    "dhol": {"bdrum": (-2, "9..6..7.9..6..7."), "tumba": (-5, "..4..5.3..4..5.3"), "conga": (-3, ".3..3...3..3.3.."), "timp": (-1, "8.......7.......")},
    "davul": {"bdrum": (-2, "9.....6.7......."), "tumba": (-4, "...5..5....5.5.."), "conga": (-2, ".2.2.2.2.2.2.2.2"), "timp": (-1, "7.......6.......")},
    "zhangu": {"bdrum": (-2, "9...6...8...6.6."), "tumba": (-4, "..5...5...5...55"), "logdrum": (0, "3.3.3.3.3.3.3.3."), "timp": (-2, "8.......7.......")},
    "taiko": {"bdrum": (-3, "9.....7...8....."), "tumba": (-6, "...6..6.....6.66"), "timp": (-3, "8.......8.....7."), "logdrum": (0, "4...4...4...4...")},
    "djembe": {"bdrum": (-1, "8..5..8..5..8.5."), "conga": (0, ".4.3.4.3.4.3.4.3"), "quinto": (0, "...5....5.5...5."), "tumba": (-3, "5...5...5...5...")},
}


def _theme_notes(theme, tonic, start, beat, upto, octave=12):
    """The theme as (time, midi, beats) from `start`, repeated until `upto`."""
    out, t = [], start
    while t < upto - beat:
        for semis, beats in theme:
            if t >= upto - beat * 0.5:
                break
            out.append((t, tonic + octave + semis, min(beats, (upto - t) / beat)))
            t += beats * beat
        t += 2 * beat
    return out


def _lead(bus, pal, notes, beat, vel, rng):
    inst, octv, slide, orn, tone = LEADS[pal["lead"]]
    layer = np.zeros_like(bus)
    prev = None
    for t, midi, beats in notes:
        dur = beats * beat * 0.98
        n = int((dur + 0.4) * SR)
        g = np.zeros(n)
        if prev is not None and slide:                                     # a slide in from the last note (meend)
            k = int(slide * SR)
            g[:k] = (prev - midi) * (1 - np.linspace(0, 1, k)) ** 2
        if orn and dur > 0.6:                                              # a turn on the long notes (gamak, shakuhachi bend)
            tt = np.arange(n) / SR
            g += orn * np.sin(2 * np.pi * 5.5 * tt) * np.clip((tt - 0.35) / 0.4, 0, 1) * (0.5 if pal["lead"] != "shakuhachi" else 0)
            if pal["lead"] == "shakuhachi":
                g -= orn * 1.6 * np.exp(-tt * 9)                           # it begins under the note and rises into it
        x = note(inst, midi + octv, dur, vel, glide=g)
        if pal["lead"] == "shakuhachi":                                    # breath in the tone
            m = x.shape[1]
            air = band(rng.standard_normal(m).astype(np.float32), hz(midi + octv) * 0.8, hz(midi + octv) * 4) * envelope(m, 0.04, 0.3)
            x = x + air * 0.06
        put2(layer, x, t, 1.0, 0.1 if inst == "hn_sus" else -0.05, 0.6)
        if inst == "hn_sus":                                               # horns in octaves: the heroic sound
            put2(layer, note("hn_sus", midi + octv - 12, dur, vel), t, 0.6, -0.3, 0.6)
        prev = midi
    if tone:
        lo, hi = tone
        for c in range(2):
            layer[c] = band(layer[c], lo, hi) if hi else band(layer[c], lo)
    bus += layer


def _drone(bus, tonic, start, end, vel):
    """A drone that never stops: tonic and fifth, and the low string under them."""
    t = start
    while t < end - 0.5:
        d = min(8.0, end - t)
        for m, g, inst in ((tonic, 0.9, "cb_sus"), (tonic + 12, 0.5, "vc_sus"), (tonic + 19, 0.28, "vla_sus")):
            put2(bus, note(inst, m, d + 1.0, vel, release=1.2), t, g, 0.25, 0.8)
        t += d
    return bus


def _tanpura(bus, tonic, start, end, rng):
    """The tanpura's four strings, plucked again and again: Pa, Sa, Sa, low Sa, with the buzzing bridge."""
    t, k = start, 0
    while t < end:
        for midi, at in ((tonic + 19, 0), (tonic + 24, .55), (tonic + 24, 1.1), (tonic + 12, 1.65)):
            n = int(2.6 * SR)
            tt = np.arange(n) / SR
            f = hz(midi)
            x = np.zeros(n, np.float32)
            for h in range(1, 28):
                if f * h > 9000:
                    break
                buzz = 1 + 0.9 * np.exp(-((h - 6 - 4 * np.sin(2 * np.pi * 0.45 * tt + k)) ** 2) / 6)           # the jawari sweep
                x += (np.sin(2 * np.pi * f * h * tt * (1 + rng.normal(0, 0.0004))) * buzz / h ** 0.9 * np.exp(-tt * (0.8 + 0.15 * h))).astype(np.float32)
            put(bus, x * 0.05, t + at, 1.0, (-0.4, 0.4, 0.3, -0.3)[int(at / .55) % 4])
        t += 2.2
        k += 1


def _chord_tones(tonic, chord, lo, hi):
    """Spread a chord (semitones over the tonic) over a register."""
    out = []
    for octave in range(-24, 49, 12):
        for s in chord:
            m = tonic + s + octave
            if lo <= m <= hi:
                out.append(m)
    return sorted(set(out))


def levels_of(scenes, acts):
    """0 calm, 1 tension, 2 battle, 3 climax, for every scene, shaped as an arc: it pulls you in, climbs to one climax
    (the fiercest scene, the later one on a tie), then lets the last words land on the theme."""
    n = len(scenes)
    if not n:
        return []
    heat = [a["heat"] for a in acts]
    lo, hi = min(heat), max(heat)
    rel = [(h - lo) / (hi - lo) if hi > lo + 0.02 else 0.5 for h in heat]
    fierce = [i for i, s in enumerate(scenes) if s["kind"] in ("battle", "board")] or list(range(n))
    pool = [i for i in fierce if i != n - 1 or n < 3] or fierce
    top = max(pool, key=lambda i: (round(heat[i], 2), i))
    lv = []
    for i, s in enumerate(scenes):
        quiet = any(w == "hush" for w, *_ in s.get("sounds", ())) if s["kind"] == "board" else False
        if i == top:
            lv.append(3)
        elif i == n - 1 and n > 1:
            lv.append(0)
        elif i < top:
            lv.append(1 if i == 0 or quiet or s["kind"] not in ("battle", "board") or rel[i] < 0.55 else 2)
        else:
            lv.append(2 if s["kind"] in ("battle", "board") else 1)
    if top >= 2 and lv[top - 1] == 1 and scenes[top - 1]["kind"] == "battle":
        lv[top - 1] = 2                                           # the scene before the climax already fights
    for i in range(1, top):                                       # never fall back on the way up, apart from a planned hush
        if lv[i] < lv[i - 1] and not (scenes[i]["kind"] == "board" and any(w == "hush" for w, *_ in scenes[i].get("sounds", ()))):
            lv[i] = lv[i - 1]
    return lv


STEMS = {}          # the last score's parts, for tests and listening checks


def film_score(scenes, starts, total, acts, region, rng=None):
    """The whole score, scene by scene: (music, hits) as stereo buses. Hits (booms, cymbals, gongs) are kept apart so the mix can place them."""
    rng = rng or np.random.default_rng(7)
    pal = PALETTE.get(region, PALETTE["greece_rome"])
    tonic, beat = pal["tonic"], 60.0 / pal["bpm"]
    n = int(total * SR) + 2 * SR
    strings_, brass, lead, perc, hits, colour = (np.zeros((2, n), np.float32) for _ in range(6))
    lv = levels_of(scenes, acts)
    bar = 4 * beat
    chord_k = 0
    theme_at = 0
    if pal["drone"]:
        _drone(colour, tonic, 0, total, 0.35)
        if region == "india":
            _tanpura(colour, tonic, 0, total, rng)
    for i, (s, t0) in enumerate(zip(scenes, starts)):
        L, end = lv[i], t0 + s["dur"]
        last = i == len(scenes) - 1
        nxt = lv[i + 1] if i + 1 < len(scenes) else 0
        rise = i == 0 or L > lv[i - 1]
        # -------- the cut: a hit when the music climbs, a soft swell when it calms
        if rise and L >= 2 or i == 0:
            put2(hits, hit("bdrum", 0.95), t0, 1.3 if L >= 2 else 0.8)
            put2(hits, hit("timp", 0.9, pitch=-6), t0, 1.0)
            put2(hits, hit("gong" if L == 3 else "crash", 0.8), t0 + 0.01, 0.55 if L == 3 else 0.35, 0, 1)
            put2(hits, (boom() * 0.6)[None].repeat(2, 0), t0, 0.5)
            if L >= 2:                                                    # the whole orchestra on the cut, short
                for m in _chord_tones(tonic, pal["chords"][L][0], 26, 50):
                    put2(brass, note("tbn_stac" if m >= 34 else "tuba_stac", m, 0.4, 0.95), t0, 0.7, 0.3)
                for m in _chord_tones(tonic, pal["chords"][L][0], 41, 62):
                    put2(brass, note("hn_stac", m, 0.4, 0.95), t0, 0.6, -0.3)
        # -------- harmony: one chord a bar (calm: every two bars)
        prog = pal["chords"][min(L, 3)]
        per = 2 if L == 0 else 1
        k = 0
        for b0 in np.arange(t0, end - 0.3, bar * per):
            chord = prog[(chord_k + k) % len(prog)]
            d = min(bar * per, end - b0) + (0.6 if b0 + bar * per >= end else 0.15)
            v = (0.35, 0.5, 0.75, 0.95)[L]
            root = tonic + (chord[0] % 12) - (12 if chord[0] % 12 > 7 else 0)          # one bass note, in the octave under D3
            put2(strings_, note("cb_sus", root, d, v), b0, 0.55, 0.45, 0.6)
            for m in [root + 12, root + 19][: 1 + (L >= 1)]:
                put2(strings_, note("vc_sus", m, d, v), b0, 0.5, 0.35, 0.7)
            for m in _chord_tones(tonic, chord, 55, 67)[:2]:
                put2(strings_, note("vla_sus", m, d, v), b0, 0.45, 0.1, 0.8)
            for m in _chord_tones(tonic, chord, 64 if L < 3 else 69, 81)[-2:]:
                put2(strings_, note("vln_trem" if L == 1 else "vln_sus", m, d, v), b0, (0.3, 0.5, 0.7, 0.85)[L], -0.4, 0.8)
            if L >= 2:                                                    # brass chords: horns, trombones, and the tuba at the climax
                for m in _chord_tones(tonic, chord, 53, 69)[:3]:
                    put2(brass, note("hn_sus", m, d, v * 0.95), b0, 0.55, -0.25, 0.6)
                for m in [root + 12, root + 19]:
                    put2(brass, note("tbn_sus", m, d, v * 0.9), b0, 0.42, 0.25, 0.6)
                if L == 3:
                    put2(brass, note("tuba_sus", root, d, v), b0, 0.35, 0.15, 0.5)
            if L == 3:
                for m in _chord_tones(tonic, chord, 62, 74)[:2]:
                    put2(brass, note("tpt_sus", m, d, 0.85), b0, 0.4, 0.05, 0.5)
            k += 1
        chord_k += k
        # -------- the pulse: low strings, short and driving
        if L >= 1 and not (last and L < 3):
            step = beat / (2 if L == 1 else 4)
            figure = (0, 0, 0, 0, 0, 0, 0, 0) if L == 1 else (0, 0, 12, 0, 0, 0, 7, 0, 0, 0, 12, 0, 7, 0, 12, 0)
            j = 0
            for t in np.arange(t0, end - 0.15, step):
                chord = prog[(chord_k - k + int((t - t0) // (bar * per))) % len(prog)]
                root = tonic + chord[0]
                accent = 0.95 if j % 4 == 0 else 0.6
                put2(strings_, note("vc_spic", root + 12 + figure[j % len(figure)] * (L >= 2), step * 1.1, accent * (0.55 + 0.15 * L), release=0.08), t, 0.55, 0.35, 0.6)
                put2(strings_, note("cb_spic", root, step * 1.1, accent * (0.55 + 0.15 * L), release=0.08), t, 0.45, 0.45, 0.5)
                if L >= 2:
                    put2(strings_, note("vla_spic", root + 24 + figure[(j + 2) % len(figure)], step * 1.1, accent * 0.7, release=0.08), t, 0.35, 0.05, 0.6)
                j += 1
        # -------- drums
        if L >= 2:
            groove = GROOVES[pal["drums"]]
            sixteenth = beat / 4
            for inst, (shift, pattern) in groove.items():
                for j, t in enumerate(np.arange(t0, end - 0.1, sixteenth)):
                    c = pattern[j % 16]
                    if c == "." or (L == 2 and inst in ("logdrum", "quinto") and j % 2):
                        continue
                    v = int(c) / 9
                    put2(perc, hit(inst, v, rr=j, pitch=shift), t + rng.normal(0, 0.004), (0.5 + 0.5 * v) * (0.85 if L == 2 else 1.0), rng.uniform(-0.35, 0.35), 0.8)
            if L == 3:                                                    # the climax: cymbal on every bar
                for t in np.arange(t0 + bar, end - 0.5, bar * 2):
                    put2(hits, hit("crash", 0.7), t, 0.25, rng.uniform(-0.5, 0.5))
        elif L == 1:                                                      # tension: a heartbeat on the big drum and the timpani
            for t in np.arange(t0, end - 0.2, beat * 2):
                put2(perc, hit("bdrum", 0.45, pitch=-3), t, 0.55)
                put2(perc, hit("timp", 0.4, pitch=-6), t + beat, 0.35)
        # -------- the theme: never far away. Calm and the end: the lead instrument alone. Tension: it answers softly in the
        # second half. Battle: the horns take it (with the regional voice). Climax: everybody, violins an octave up.
        if L == 1 and i > 0 and s["dur"] < 5:
            pass
        else:
            v = (0.6, 0.5, 0.8, 0.95)[L] if not last else 0.6
            begin = t0 + (beat if L != 1 or i == 0 else max(beat, s["dur"] / 2))
            notes = _theme_notes(pal["theme"][theme_at:] + pal["theme"][:theme_at], tonic, begin, beat, end - 0.3)
            if L >= 2 and not last:
                _lead(lead, {**pal, "lead": "horn"}, notes, beat, v, rng)
                if pal["lead"] != "horn":
                    _lead(lead, pal, notes, beat, 0.75, rng)
            else:
                _lead(lead, pal, notes, beat, v, rng)
            if L == 3:                                                    # violins double it an octave up
                for t, m, beats in notes:
                    put2(strings_, note("vln_sus", m + 24, beats * beat, 0.8), t, 0.4, -0.45, 0.6)
            theme_at = (theme_at + len(notes)) % len(pal["theme"])
        # -------- into the next scene: a swell when the music climbs
        if i + 1 < len(scenes) and nxt > L and nxt >= 2:
            sw = hit("sus_cresc", 0.8)
            put2(hits, sw, end - sw.shape[1] / SR + 0.05, 0.45, 0, 1)
            roll = hit("timp_roll", 0.8)
            put2(perc, roll[:, : int(min(2.5, s["dur"]) * SR)] * np.linspace(0.1, 1, int(min(2.5, s["dur"]) * SR))[None, : roll.shape[1]], end - min(2.5, s["dur"]), 0.5)
            put2(perc, hit("snare_roll", 0.7)[:, : int(1.6 * SR)] * np.linspace(0.05, 1, int(1.6 * SR))[None], end - 1.6, 0.25, 0.1)
        if last:                                                          # the end: one last stroke under the final words, and the chord rings out
            fin = end - 0.15
            put2(hits, hit("gong", 0.9), max(t0, fin - 3.5), 0.4)
            put2(hits, hit("timp_roll", 0.9)[:, : int(2 * SR)] * np.linspace(0.1, 1, int(2 * SR))[None], max(t0, fin - 5.5), 0.35)
    STEMS.update(strings=strings_, brass=brass, lead=lead, colour=colour, perc=perc, hits=hits, levels=lv)
    music = strings_ + brass * 0.9 + lead * 1.9 + colour * 0.55
    return polish(music, air=0.5), polish(perc, mud=0.2) * 0.8, hits


def polish(x, mud=0.35, air=0.3):
    """Mixing EQ: nothing under 32 Hz, less boom around 250 Hz where an orchestra clouds, a little more air above 4 kHz."""
    out = np.empty_like(x)
    for c in range(2):
        y = band(x[c], 32)
        out[c] = y - mud * band(y, 160, 380) + air * band(y, 4000)
    return out


def hall(bus, seconds=2.8, wet=0.28, predelay=0.022, seed=9, lo=180, hi=7000):
    """A concert hall: separate tails for left and right, so the sound opens around the head."""
    rng = np.random.default_rng(seed)
    m = int(seconds * SR)
    t = np.arange(m) / SR
    out = bus.copy()
    pre = int(predelay * SR)
    for ch in range(2):
        ir = band(rng.standard_normal(m).astype(np.float32), lo, hi) * np.exp(-t * 6.9 / seconds) * np.clip(t / 0.03, 0, 1)
        ir /= np.sqrt(np.sum(ir ** 2))
        y = fftconvolve(bus[ch], ir)[: bus.shape[1] - pre].astype(np.float32)
        out[ch, pre:] += wet * y
    return out


# ------------------------------------------------------------------ battle sound around the head
HEAD = 0.00066           # seconds: how much later a sound from the side reaches the far ear


def put3(bus, x, at, gain=1.0, az=0.0, dist=1.0):
    """A mono sound at an angle (degrees, - left, + right) and a distance (1 = close): the far ear hears it later,
    softer and duller, and far sounds lose their top, as they do outdoors."""
    i = max(0, int(at * SR))
    if i >= bus.shape[1]:
        return
    s = math.sin(math.radians(max(-90, min(90, az))))
    g = gain / max(0.6, dist)
    if dist > 1.6:
        x = band(x, hi=min(16000, 12000 / dist ** 0.8))
    lag = int(abs(s) * HEAD * SR)
    shade = band(x, hi=max(1800, 9000 * (1 - abs(s)) + 1800))
    far = (1 - 0.55 * abs(s)) * ((1 - abs(s)) * x + abs(s) * shade)
    near = x * (1 + 0.25 * abs(s))
    l, r = (far, near) if s > 0 else (near, far)
    for ch, y, d in ((0, l, lag if s > 0 else 0), (1, r, lag if s < 0 else 0)):
        j = i + d
        y = y[: max(0, bus.shape[1] - j)]
        bus[ch, j:j + len(y)] += y * g


def sweep3(bus, x, at, az0, az1, gain=1.0, dist0=2.0, dist1=2.0):
    """A mono sound that moves from one angle to another while it plays (riders going by, an arrow overhead)."""
    i = max(0, int(at * SR))
    x = x[: max(0, bus.shape[1] - i - 64)]
    m = len(x)
    if not m:
        return
    k = np.linspace(0, 1, m)
    az = np.radians(np.clip(az0 + (az1 - az0) * k, -90, 90))
    dist = dist0 + (dist1 - dist0) * k
    closest = np.minimum(dist, 1 + 2 * np.abs(np.sin(np.pi * k) - 1)) if dist0 == dist1 else dist
    s = np.sin(az)
    g = gain / np.maximum(0.6, closest)
    lagL, lagR = np.clip(s, 0, 1) * HEAD * SR, np.clip(-s, 0, 1) * HEAD * SR
    idx = np.arange(m, dtype=np.float64)
    for ch, lag, side in ((0, lagL, s > 0), (1, lagR, s < 0)):
        y = np.interp(idx - lag, idx, x, left=0)
        y = y * np.where(side, 1 - 0.55 * np.abs(s), 1 + 0.25 * np.abs(s))
        bus[ch, i:i + m] += (y * g).astype(np.float32)


def screen_az(x):
    """A place on the battle diagram (0-1920 across) as an angle around the listener."""
    return (x / 1920 - 0.5) * 130


def arrow_volley(bus, hits, start, dur, k, rng, az=0.0):
    """Arrows: the bows let go far off, a thousand shafts hiss over your head, then they come down all around."""
    t = start
    while t < start + dur - 1.2:
        for _ in range(int(5 + 10 * k)):                                  # the release: many strings at once, far away
            put3(hits, band(rng.standard_normal(int(0.05 * SR)).astype(np.float32), 700, 3000) * np.exp(-np.arange(int(0.05 * SR)) / SR * 80), t + rng.uniform(0, 0.15), 0.2 * k, az + rng.uniform(-30, 30), 3.5)
        flight = rng.uniform(1.0, 1.4)
        for _ in range(int(8 + 14 * k)):                                  # the hiss passes overhead, front to back, spread wide
            m = int(rng.uniform(0.45, 0.8) * SR)
            kk = np.linspace(0, 1, m)
            hiss = band(rng.standard_normal(m).astype(np.float32), rng.uniform(1800, 2600), rng.uniform(4500, 7500)) * np.sin(np.pi * kk) ** 3
            a0 = az + rng.uniform(-50, 50)
            sweep3(bus, hiss * 0.5, t + 0.25 + rng.uniform(0, flight * 0.6), a0, -a0 * 0.4 + rng.uniform(-40, 40), 0.18 * k, 2.5, 1.2)
        for _ in range(int(10 + 25 * k)):                                 # they land: wood, shields, earth
            at = t + 0.3 + flight + rng.uniform(0, 0.5)
            put3(hits, thud(rng) * rng.uniform(0.2, 0.7), at, 0.35 * k, rng.uniform(-85, 85), rng.uniform(1.0, 3.0))
        t += rng.uniform(3.0, 4.2)


def riders_by(bus, hits, start, dur, k, rng, az0=-70, az1=70):
    """A troop of riders gallops past: hooves come in from one side, pass close, and go out the other."""
    span = min(dur, 3.2)
    for rider in range(int(4 + 6 * k)):
        late, lane = rng.uniform(0, max(0.1, dur - span)), rng.uniform(1.0, 2.8)
        m = int(span * SR)
        x = np.zeros(m, np.float32)
        t = rng.uniform(0, 0.3)
        while t < span - 0.15:
            for beat_, g in ((0, 0.8), (0.1, 0.6), (0.21, 1.0)):
                h = hoof(rng)
                j = max(0, int((t + beat_ + rng.normal(0, 0.006)) * SR))
                h = h[: max(0, m - j)]
                x[j:j + len(h)] += h * g
            t += 0.45 + rng.normal(0, 0.01)
        sweep3(hits, x, start + late, az0 + rng.uniform(-15, 15), az1 + rng.uniform(-15, 15), 0.3 * k, lane, lane)


def unit_spots(battle, name):
    """Where each moving unit is in a phase, start and end (across the screen), and how near the camera (0 far, 1 near)."""
    ph, units, looks = battle["phases"][name], battle["units"], battle["looks"]
    out = {}
    for key, p in ph["a"].items():
        if key not in units or key not in ph["b"]:
            continue
        q = ph["b"][key]
        if max(p[4], q[4]) < 0.05:
            continue
        out[key] = dict(x0=p[0], x1=q[0], near=(p[1] + q[1]) / 2160, mount=looks.get(units[key], {}).get("mount"),
                        moved=math.hypot(q[0] - p[0], q[1] - p[1]) * METRES)
    return out


def battle_sound3(bus, hits, start, dur, act, rng, battle=None, phase=None):
    """The battle around the head: the crowd in three layers (far, middle, close), each blow and hoof at the side of the screen it happens on."""
    n = int((dur + 0.6) * SR)
    i = int(start * SR)
    edge = envelope(n, 0.35, 0.7)
    for layer, (gain, lo, hi) in enumerate(((0.55, 120, 900), (0.35, 200, 1800), (0.18, 300, 3200))):
        for ch in range(2):
            bed = band(roar(n, rng), lo, hi) * gain * (0.05 + 0.5 * act["fight"] + 0.12 * act["feet"])
            rumble = band(rng.standard_normal(n).astype(np.float32), 28, 110) * (0.9 * act["hooves"] + 0.7 * act["elephants"] + 0.35 * act["feet"]) * (layer == 0)
            x = ((bed + rumble) * edge)[: bus.shape[1] - i]
            bus[ch, i:i + len(x)] += x
    spots = unit_spots(battle, phase) if battle and phase else {}
    side = lambda: rng.uniform(-80, 80)  # noqa: E731
    if act["fight"]:
        meet = [screen_az((s["x0"] + s["x1"]) / 2) for s in spots.values()] or [0]
        centre = float(np.mean(meet))
        count = lambda rate: rng.poisson(rate * dur)  # noqa: E731
        for t in start + rng.random(count(10 * act["fight"])) * dur:
            put3(hits, blade(rng), t, 0.05 + 0.2 * rng.random() ** 3, centre + rng.uniform(-60, 60), rng.uniform(1.2, 4))
        for t in start + rng.random(count(16 * act["fight"])) * dur:
            put3(hits, thud(rng), t, 0.1 + 0.35 * rng.random() ** 2, centre + rng.uniform(-70, 70), rng.uniform(1.0, 3.5))
        for j, t in enumerate(np.arange(start + 0.1, start + dur - 0.3, 0.62)):
            put3(hits, clash(rng), t + rng.uniform(0, 0.3) * (j > 0), (1.0 if j == 0 else rng.uniform(0.4, 0.8)) * act["fight"], centre + rng.uniform(-55, 55), rng.uniform(0.9, 1.6))
        for t in np.arange(start + 0.15, start + dur - 0.8, 2.4):
            put3(hits, shout(rng), t + rng.uniform(0, 0.8), 0.6 * act["fight"], side(), rng.uniform(1.0, 2.5))
    if act["feet"] and not act["fight"]:
        foot = [screen_az(s["x1"]) for s in spots.values() if not s["mount"] and s["moved"] > 5] or [-30, 30]
        for step in np.arange(start + 0.2, start + dur, 0.54):
            for _ in range(9):
                put3(hits, thud(rng), step + rng.normal(0, 0.028), 0.13 * act["feet"], rng.choice(foot) + rng.uniform(-25, 25), rng.uniform(1.2, 3))
    if act["hooves"]:
        movers = [s for s in spots.values() if s["mount"] in ("horse", "chariot") and s["moved"] > 10]
        if movers:
            for s in movers[:3]:
                riders_by(bus, hits, start, dur, act["hooves"], rng, screen_az(s["x0"]), screen_az(s["x1"]) + (40 if s["x1"] > s["x0"] else -40))
        else:
            riders_by(bus, hits, start, dur, act["hooves"], rng)
    if act["elephants"]:
        el = [screen_az(s["x1"]) for s in spots.values() if s["mount"] == "elephant"] or [0]
        for j, t in enumerate(np.arange(start + 0.25, start + dur - 1.5, 5.5)):
            put3(hits, trumpet_elephant(rng), t + rng.random() * 1.6 * (j > 0), 0.6 * act["elephants"], rng.choice(el) + rng.uniform(-20, 20), 1.6)
        for t in np.arange(start + 0.1, start + dur, 0.42):
            put3(hits, drum(44, 0.16, 0.5, int(rng.integers(99))), t + rng.normal(0, 0.02), 0.6 * act["elephants"], rng.choice(el) + rng.uniform(-30, 30), 1.4)
    if battle and phase and battle["phases"][phase].get("arrows"):
        arrow_volley(bus, hits, start, dur, max(0.5, act["fight"]), rng)


def planned_sound3(bus, hits, start, scene, rng):
    """Planned scenes as before, but the battle parts come from all around."""
    for what, a, b, k in heard(scene):
        if what in QUIET:
            battle_sound3(bus, hits, start + a, b - a, {**QUIET, what: k}, rng)
        else:
            planned_sound(bus, hits, start, {**scene, "sounds": [s for s in scene["sounds"] if s[0] == what]}, rng)


def carve(x, spoken, n, depth=-4.5, lo=1000, hi=4200):
    """While the narrator speaks, make a little room in the band where words live (1-4 kHz), so the music can stay big without covering a word."""
    step = SR // 100
    g = np.ones(n // step + 2, np.float32)
    for b, e, _ in spoken:
        g[max(0, int((b - 0.08) * 100)):int((e + 0.1) * 100)] = db(depth)
    w = np.hanning(15)
    g = np.convolve(np.pad(g, 7, "edge"), w / w.sum(), "valid")
    gain = np.interp(np.arange(x.shape[1]), np.arange(len(g)) * step, g).astype(np.float32)
    out = x.copy()
    for c in range(2):
        mid = band(x[c], lo, hi)
        out[c] = x[c] - mid + mid * gain
    return out


def build_film(scenes, texts, out, battle, region=None):
    """The film soundtrack: the same narration, timing and loudness rules as the classic build, with the orchestral score and the battle around the head."""
    import soundfile as sf
    starts, total = timeline(scenes)
    n, rng = int(total * SR) + SR, np.random.default_rng(11)
    region = region or os.environ.get("CINE_REGION") or region_of(texts, battle)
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
        fx[ch] += band(rng.standard_normal(n).astype(np.float32), 150, 600) * 0.05
    for s, t0, act in zip(scenes, starts, acts):
        if s["kind"] == "battle":
            battle_sound3(fx, hits, t0, s["dur"], act, rng, battle, s["phase"])
        elif s["kind"] == "board":
            planned_sound3(fx, hits, t0, s, rng)
    fx, hits = hall(fx, 1.6, 0.25, 0.012, 21, 150, 5000), hall(hits, 1.3, 0.2, 0.008, 23, 150, 6000)
    music, perc, stabs = film_score(scenes, starts, total, acts, region, rng)
    music = hall(music[:, :n] + perc[:, :n] * 0.9, 2.8, 0.3, 0.024, 9)
    stabs = hall(stabs[:, :n], 3.2, 0.35, 0.02, 13)
    level, gain, quiet = rms(speech), duck(spoken, n, FILM_LIFT), hushed(scenes, starts, n)
    music = carve(music, spoken, n)
    fx = carve(fx, spoken, n, -3.0)
    hits = carve(hits, spoken, n, -4.0)              # single blows and elephants step back in the word band too
    bed = music / rms(music) * level * db(FILM_MUSIC_DB) + stabs / rms(music) * level * db(FILM_MUSIC_DB) + fx / rms(fx) * level * db(SFX_DB)
    mix = np.stack([speech, speech])
    mix += below(bed * gain * quiet + hits * level * db(HIT_DB) * np.sqrt(gain), speech, spoken)
    out = Path(out)
    raw = out.with_suffix(".raw.wav")
    sf.write(raw, (mix[:, : int(total * SR)] / max(1.0, float(np.abs(mix).max()))).T, SR, subtype="PCM_24")
    master(raw, out)
    raw.unlink()
    print(f"soundtrack: film score, {region}", flush=True)
    return spoken, total
