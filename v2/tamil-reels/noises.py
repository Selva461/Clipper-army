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


NOISES = {f.__name__: f for f in (alarm, snore, plate_clang, doorbell, stomach)}
