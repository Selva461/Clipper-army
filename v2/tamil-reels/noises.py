"""Noises of a house that is awake: alarm clocks, snoring, a steel plate, the doorbell and an empty stomach. All made here."""
import numpy as np

import sound                                    # v2/invent

SR = sound.SR


def clock(dur):
    return np.arange(int(dur * SR)) / SR


def alarm(rng):
    """Two rounds of the beeping nobody hears."""
    t = clock(1.3)
    gate = ((t % 0.65 < 0.42) & (t % 0.105 < 0.06)).astype(float)
    gate = np.convolve(gate, np.ones(96) / 96, mode="same")
    return (np.sin(2 * np.pi * 1975 * t) + 0.5 * np.sin(2 * np.pi * 2637 * t) + 0.25 * np.sin(2 * np.pi * 3950 * t)) * gate


def snore(rng):
    """In through the nose, out as a whistle."""
    t = clock(1.7)
    rattle = np.clip(np.sin(2 * np.pi * np.cumsum(27 + 5 * np.sin(2 * np.pi * 0.9 * t)) / SR), 0, 1) ** 3
    breath = np.where(t < 0.95, np.sin(np.pi * np.clip(t / 0.95, 0, 1)) ** 0.7, 0)
    out = sound.band(rng.normal(0, 1, len(t)), 90, 900) * rattle * breath
    blow = np.where(t > 1.0, np.sin(np.pi * np.clip((t - 1.0) / 0.68, 0, 1)), 0)
    return out / np.abs(out).max() + blow * 0.22 * np.sin(2 * np.pi * np.cumsum(np.interp(t, (1.0, 1.7), (900, 620))) / SR)


def plate_clang(rng):
    """A ladle on a steel plate, the alarm that works."""
    t = clock(0.9)
    ring = sum(np.sin(2 * np.pi * f * (1 + 0.002 * np.sin(2 * np.pi * 6 * t)) * t) * np.exp(-t * d) * a for f, d, a in ((820, 5, 1), (1370, 6, 0.8), (2210, 7, 0.7), (3480, 9, 0.5), (5120, 13, 0.3)))
    return ring + sound.band(rng.normal(0, 1, len(t)), 2500, 9000) * np.exp(-t * 90) * 2


def doorbell(rng):
    """Ding, dong."""
    out = np.zeros(int(1.5 * SR))
    for at, f in ((0, 659.3), (0.42, 523.3)):
        t = clock(1.05)
        sound.put(out, sum(np.sin(2 * np.pi * f * m * t) * np.exp(-t * d) * a for m, d, a in ((1, 3.2, 1), (2.76, 6, 0.35), (5.4, 11, 0.15))), at)
    return out


def stomach(rng):
    """It has not eaten since the vow."""
    t = clock(1.15)
    f = 74 + 26 * np.sin(2 * np.pi * 1.7 * t + 0.4) + 14 * np.sin(2 * np.pi * 4.3 * t)
    body = np.tanh(2.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.55 + 0.45 * np.sin(2 * np.pi * 11 * t)))
    return (sound.band(body, 60, 700) + sound.band(rng.normal(0, 1, len(t)), 100, 420) * 0.4) * np.sin(np.pi * t / 1.15) ** 0.6


STEPS = (0, 0.22, 0.44, 0.98, 1.2)                # when the camera of web/mapzoom.js jumps: three times up, twice down
SLIDE = (0.55, 0.95)


def map_notes(steps, dur, rng, land):
    """The music of the map: a drum and a brighter chord for every jump up, a rush of air across, and the chords back down."""
    t, out = clock(dur), np.zeros(int(dur * SR))
    for i, at in enumerate(steps):
        k = np.maximum(t - at, 0)
        on = t >= at
        root = 220 * 2 ** ((0, 3, 7, 7, 3)[i] / 12)
        out += on * np.sin(2 * np.pi * (48 * k + 9 * (1 - np.exp(-k * 28)) / 2.8)) * np.exp(-k * 13) * 1.0                                       # the drum
        out += on * sum(np.sin(2 * np.pi * root * m * k) / m for m in (1, 1.5, 2, 3)) * np.exp(-k * 7) * np.minimum(1, k / 0.004) * 0.3          # the chord
        out += on * sound.band(rng.normal(0, 1, len(t)), 2500, 9000) * np.exp(-k * 40) * 0.35                                                     # the jump itself
    air = np.exp(-(((t - sum(SLIDE) / 2) / 0.16) ** 2))
    out += sound.band(rng.normal(0, 1, len(t)), 400, 3200) * air * 0.9
    if land:
        k = np.maximum(t - land, 0)
        out += (t >= land) * (np.sin(2 * np.pi * (42 * k + 4 * (1 - np.exp(-k * 20)))) * 1.3 + sum(np.sin(2 * np.pi * f * k) for f in (220, 330, 440, 660)) * 0.16) * np.exp(-k * 6)
    return out * np.minimum(1, (dur - t) / 0.03)


def map_zoom(rng):
    """Up over the town, across, and down into the next place, where it lands."""
    return map_notes(STEPS, 2.1, rng, 1.5)


def map_trip(rng):
    """The trip that is called back: it hangs over the target and never lands."""
    return map_notes(STEPS, 1.7, rng, 0)


def caw(rng):
    """Two rough calls of a crow that has found a good statue."""
    t = clock(0.85)
    out = np.zeros(len(t))
    for at, f in ((0.0, 560), (0.42, 520)):
        k = np.clip((t - at) / 0.3, 0, 1)
        voice = np.sign(np.sin(2 * np.pi * f * (1 + 0.12 * np.sin(np.pi * k)) * (t - at))) * (0.6 + 0.4 * np.sin(2 * np.pi * 62 * t))
        out += voice * np.sin(np.pi * k) ** 0.6 * (t >= at)
    return sound.band(out + 0.25 * rng.normal(0, 1, len(t)) * np.abs(out), 700, 3600)


NOISES = {f.__name__: f for f in (caw, alarm, snore, plate_clang, doorbell, stomach, map_zoom, map_trip)}
