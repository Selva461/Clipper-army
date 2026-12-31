"""The sounds of a Reel: every cue in cues/<episode>.json, mixed and mastered. A file assets/sfx/<tag>.wav (or .ogg) is used
when it is there; otherwise the sound is made here from its `fallback_synth`, so there is nothing to license or claim."""
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve, resample_poly

import music                                    # modern kuthu, trap and club beds
import sound                                    # v2/invent: filters, plucked string and hand drum
import voices

HERE = Path(__file__).resolve().parent
SR = sound.SR
band = sound.band


def clock(dur):
    return np.arange(int(dur * SR)) / SR


def sweep(f0, f1, dur, curve=1.0):
    """A tone that slides from f0 to f1."""
    k = np.linspace(0, 1, int(dur * SR)) ** curve
    return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** k) / SR)


def hiss(dur, rng, lo=None, hi=None):
    return band(rng.normal(0, 1, int(dur * SR)), lo, hi)


def bell(freqs, dur, decay=5.0):
    t = clock(dur)
    return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * decay * (1 + i * 0.35)) / (1 + i * 0.6) for i, f in enumerate(freqs))


def sharp_click(rng):
    t = clock(0.12)
    return hiss(0.12, rng, 1800, 9000) * np.exp(-t * 160) + np.sin(2 * np.pi * 240 * t) * np.exp(-t * 60) * 0.8 + np.roll(hiss(0.12, rng, 2500, 8000) * np.exp(-t * 220), int(0.028 * SR)) * 0.6


def heavy_thud(rng):
    t = clock(0.55)
    return sweep(125, 42, 0.55, 0.45) * np.exp(-t * 8) + hiss(0.55, rng, hi=420) * np.exp(-t * 16) * 1.4


def horror_sting(rng):
    t = clock(1.9)
    strings = sum(np.sin(2 * np.pi * f * t * (1 + 0.004 * np.sin(2 * np.pi * (5 + i) * t)) + i) + 0.45 * np.sin(4 * np.pi * f * t + i) for i, f in enumerate((233, 247, 330, 349, 494, 523)))
    return strings * 0.16 * np.minimum(1, t / 0.012) * np.exp(-t * 1.7) + sweep(95, 34, 1.9, 0.5) * np.exp(-t * 2.2) * 1.1 + hiss(1.9, rng, 300, 3500) * np.exp(-t * 9) * 0.5


def sonic_boom(rng):
    t = clock(1.3)
    return np.tanh(3 * sweep(170, 30, 1.3, 0.35) * np.exp(-t * 4)) + hiss(1.3, rng, hi=2600) * np.exp(-t * 6) * 1.2 + hiss(1.3, rng, lo=3000) * np.exp(-t * 40)


def cartoon_sprint(rng):
    out = np.zeros(int(3.8 * SR))
    for i in range(26):                        # two slaps a turn, in step with the legs (3.4 turns a second)
        t = clock(0.07)
        sound.put(out, (hiss(0.07, rng, 500, 3200) * np.exp(-t * 60) + np.sin(2 * np.pi * (330 if i % 2 else 415) * t) * np.exp(-t * 55)) * (0.8 + 0.2 * rng.random()), i / 6.8)
    return out


def magic_shield(rng):
    out = np.zeros(int(1.9 * SR))
    for i, f in enumerate((523, 659, 784, 1047, 1319, 1568)):
        sound.put(out, bell((f, f * 2.01, f * 3.0), 1.4, 3.2), i * 0.055, 0.5)
    return out + sweep(180, 700, 1.9, 0.6) * np.exp(-clock(1.9) * 3) * 0.3


def electric_spark(rng):
    t = clock(0.5)
    gate = rng.random(len(t) // 260 + 1).repeat(260)[: len(t)] > 0.45
    return (hiss(0.5, rng, lo=2200) * gate + np.sign(np.sin(2 * np.pi * 118 * t)) * 0.35 * gate) * np.exp(-t * 7)


def phone_ping(rng):
    out = np.zeros(int(0.9 * SR))
    for at, f in ((0, 1175), (0.11, 1568)):
        sound.put(out, bell((f, f * 2), 0.75, 7), at)
    return out


def radar_ping(rng):
    t, out = clock(0.7), np.zeros(int(1.1 * SR))
    ping = np.sin(2 * np.pi * 880 * t) * np.exp(-t * 6)
    for at, k in ((0, 1), (0.22, 0.4), (0.4, 0.18)):
        sound.put(out, ping, at, k)
    return out


def helicopter_roar(rng):
    t = clock(6.7)
    chop = np.abs(np.sin(np.pi * np.cumsum(np.interp(t, (0, 1.5, 6.7), (7, 15, 19))) / SR)) ** 5
    swell = np.interp(t, (0, 1.2, 6.45, 6.7), (0.15, 1, 1, 0.9))
    return (hiss(6.7, rng, 60, 900) * chop * 2.2 + hiss(6.7, rng, 900, 5000) * 0.18 + np.sin(2 * np.pi * 74 * t) * 0.3) * swell


def lightsaber_hum(rng):
    t = clock(4.1)
    hum = sum(np.sin(2 * np.pi * f * t + 0.7 * np.sin(2 * np.pi * 5.5 * t)) for f in (92, 138.5, 184)) * 0.3
    fire = sweep(120, 900, 4.1, 0.05) * np.exp(-t * 9) + hiss(4.1, rng, lo=1500) * np.exp(-t * 14)
    return np.tanh(1.6 * hum) * np.minimum(1, t / 0.15) * np.minimum(1, (4.1 - t) / 0.2) * 0.7 + fire


def power_down(rng):
    t = clock(1.1)
    return (sweep(620, 45, 1.1, 0.7) + 0.5 * np.sign(sweep(310, 22, 1.1, 0.7))) * np.exp(-t * 1.6) * 0.7


def power_up(rng):
    t = clock(0.9)
    return (sweep(60, 720, 0.9) + 0.4 * np.sign(sweep(30, 360, 0.9))) * (t / 0.9) ** 1.5 * np.minimum(1, (0.9 - t) / 0.02) * 0.7


def whoosh(rng):
    return sound.whoosh(rng)


def boing(rng):
    t = clock(0.5)
    return np.sin(2 * np.pi * np.cumsum(260 + 340 * t + 120 * np.exp(-t * 5) * np.sin(2 * np.pi * 21 * t)) / SR) * np.exp(-t * 6)


def cloth_snap(rng):
    t = clock(0.3)
    return hiss(0.3, rng, 700, 6000) * (np.exp(-((t - 0.05) / 0.03) ** 2) + 0.4 * np.exp(-((t - 0.13) / 0.05) ** 2))


def creak(rng):
    t = clock(0.9)
    return np.sign(np.sin(2 * np.pi * np.cumsum(38 + 26 * np.sin(2 * np.pi * 0.9 * t)) / SR)) * band(rng.normal(0, 1, len(t)), 500, 2400) * np.sin(np.pi * t / 0.9) * 0.8


def glide(rng):
    t = clock(0.7)
    return (sweep(392, 523, 0.7) + 0.3 * sweep(784, 1046, 0.7)) * np.sin(np.pi * t / 0.7) * (1 + 0.25 * np.sin(2 * np.pi * 7 * t)) * 0.6


def slurp(rng):
    t = clock(0.55)
    return hiss(0.55, rng, 900, 4200) * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(24 + 50 * t) / SR)) * np.sin(np.pi * t / 0.55) + sweep(500, 1500, 0.55) * np.sin(np.pi * t / 0.55) * 0.12


def plate_spin(rng):
    """A steel plate that dances on the tiles, faster and faster, until it lies still."""
    out, at, gap = np.zeros(int(1.5 * SR)), 0.0, 0.16
    while at < 1.15:
        sound.put(out, bell((1810, 2930, 4170), 0.25, 18), at, 0.35 + 0.65 * (1 - at / 1.15))
        at, gap = at + gap, max(0.022, gap * 0.86)
    return out


SYNTHS = {f.__name__: f for f in (sharp_click, heavy_thud, horror_sting, sonic_boom, cartoon_sprint, magic_shield, electric_spark, phone_ping, radar_ping, helicopter_roar, lightsaber_hum, power_down,
                                  power_up, whoosh, boing, cloth_snap, creak, glide, slurp, plate_spin)}


# ---- music beds, all ours
def sneak(dur, rng):
    """Tiptoe music: short plucked notes and a soft drum."""
    out = np.zeros(int(dur * SR))
    for i in range(int(dur / 0.24)):
        if i % 8 != 7:
            t = clock(0.2)
            sound.put(out, sound.pluck((0, 3, 7, 3, 6, 3, 5, 0)[i % 8], 0.2, rng) * np.exp(-t * 14), i * 0.24, 0.9)
        if i % 4 == 0:
            sound.put(out, sound.drum("low", rng), i * 0.24, 0.35)
    return out


def drone(dur, rng):
    t = clock(dur)
    return sum(np.sin(2 * np.pi * f * t + 1.5 * np.sin(2 * np.pi * 0.23 * t + i)) for i, f in enumerate((55, 58.3, 82.4))) * 0.4 + hiss(dur, rng, 200, 700) * 0.12 * (1 + np.sin(2 * np.pi * 0.7 * t))


def chase(dur, rng):
    """A fast street-drum beat, the kind that chases people."""
    out, beat = np.zeros(int(dur * SR)), 60 / 168
    for i in range(int(dur / (beat / 2)) + 1):
        k = i % 12
        if k in (0, 3, 6, 8, 10):
            sound.put(out, sound.drum("low", rng), i * beat / 2, 1.0)
        if k in (1, 2, 4, 5, 7, 9, 11):
            sound.put(out, sound.drum("high", rng), i * beat / 2, 0.55 if k % 2 else 0.8)
        if k in (0, 6):
            sound.put(out, sound.pluck(-12 + (0 if k == 0 else 3), 0.4, rng), i * beat / 2, 0.8)
    return out


def glow(dur, rng):
    t = clock(dur)
    return sum(np.sin(2 * np.pi * f * t) * (0.7 + 0.3 * np.sin(2 * np.pi * (0.5 + i * 0.13) * t)) for i, f in enumerate((261.6, 329.6, 392, 523.3))) * 0.3


BEDS = {f.__name__: f for f in (sneak, drone, chase, glow)}


def recorded(tag):
    f = next((p for p in (HERE / "assets" / "sfx" / f"{tag}{ext}" for ext in (".wav", ".ogg")) if p.is_file()), None)
    if f is None:
        return None
    x, sr = sf.read(f, always_2d=True)
    return resample_poly(x.mean(axis=1), SR, sr)


def cue_sound(cue, rng):
    """The sound of one cue at full level, and whether it is a recording."""
    x = recorded(cue["tag"])
    real = x is not None
    if not real:
        x = SYNTHS[cue["fallback_synth"]](rng)
    return x / np.abs(x).max(), real


def tracks(ep):
    """All cues on one track, all beds on another, before mastering."""
    rng, n = np.random.default_rng(7), int(ep["duration_sec"] * SR)
    hits, beds, used = np.zeros(n), np.zeros(n), []
    for cue in sorted(ep["sfx"] + ep["extra_sfx"], key=lambda c: c["time"]):
        x, real = cue_sound(cue, rng)
        sound.put(hits, x, cue["time"], cue["volume"] * 0.8)
        used.append(dict(time=cue["time"], tag=cue["tag"], source="recording" if real else cue["fallback_synth"]))
    for bed in ep["beds"]:
        dur = bed["end"] - bed["start"]
        x = music.BEDS[bed["kind"]](dur, bed.get("tune", 0)) if bed["kind"] in music.BEDS else BEDS[bed["kind"]](dur, rng)
        fade = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / (0.06 * SR))
        sound.put(beds, x / np.abs(x).max() * fade, bed["start"], bed["volume"] * 0.42)
    return hits, beds, used


def speech(ep):
    """All spoken lines on one track, and how far everything else steps back for them (0 not at all, 1 fully)."""
    n = int(ep["duration_sec"] * SR)
    said, talking = np.zeros(n), np.zeros(n)
    for v, x in voices.spoken(ep["episode_id"]):
        at = int(v["start"] * SR)
        sound.put(said, x, v["start"], v.get("gain", 1.0))
        talking[at:at + len(x)] = 1
    soft = np.hanning(int(0.16 * SR))
    return said, np.clip(fftconvolve(talking, soft / soft.sum(), mode="same"), 0, 1)


def mix(ep, folder):
    """build/<episode>/mix.wav at -14 LUFS, and sounds.json: which cue used a recording and which was made here."""
    hits, beds, used = tracks(ep)
    rng = np.random.default_rng(3)
    t = clock(0.5)
    room = rng.normal(0, 1, (len(t), 2)) * np.exp(-t * 11)[:, None]          # a small tiled hall
    said, talking = speech(ep)
    others = hits * (1 - 0.45 * talking) + beds * (1 - 0.5 * talking)
    dry = others + said * 1.4
    wet = np.stack([fftconvolve(others + said * 0.5, room[:, c])[: len(dry)] for c in (0, 1)], axis=1)
    out = np.tanh((dry[:, None] + wet / np.abs(wet).max() * 0.16) * 1.1)
    out *= np.minimum(1, np.arange(len(out))[::-1] / (0.03 * SR))[:, None]
    premix = Path(folder) / "premix.wav"
    sf.write(premix, (out / np.abs(out).max() * 0.95).astype(np.float32), SR)
    (Path(folder) / "sounds.json").write_text(json.dumps(used, indent=1), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(premix), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", str(Path(folder) / "mix.wav")], check=True)
    return Path(folder) / "mix.wav"
