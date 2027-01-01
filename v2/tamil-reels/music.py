"""Modern Tamil background music, played by this file note by note: kuthu drums (parai, thavil) over today's bass, claps and
synths. No recording and no song is in it, the tunes are written here, so nobody can claim it. See `BEDS` for what is on offer.

    python music.py out.wav kuthu 8 [tune]     writes one bed to listen to
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "invent"))

import sound  # noqa: E402

SR = sound.SR
ROOT = 146.83                                                    # D
# Tunes are steps of a folk scale; None rests, "-" holds the note before it. Each Reel names the one it wants with `tune`.
SCALE = (0, 2, 3, 5, 7, 9, 10)                                   # flat third, flat seventh
JUMPY = (                                                        # twelve to a bar, two bars
    (4, None, 4, 5, None, 4, 2, None, 3, 4, None, None, 6, None, 5, 4, None, 2, 3, "-", None, 0, None, None),
    (0, None, 2, 4, "-", None, 4, None, 2, 0, None, None, 3, None, 5, 4, "-", 2, 1, None, 2, 0, None, None),
    (7, "-", 6, 4, None, None, 7, "-", 6, 5, None, None, 4, None, 5, 6, None, 4, 2, "-", 3, 4, None, None),
    (2, None, 2, 0, None, None, 4, None, 4, 2, None, None, 5, "-", 4, 5, None, 7, 6, "-", 4, 5, None, None),
)
SWAGGER = (                                                      # sixteen to a bar, two bars
    (0, "-", "-", 2, "-", None, 4, "-", "-", "-", 3, 2, 0, "-", None, None, 6, "-", "-", 4, "-", None, 5, "-", 4, "-", 2, 1, 0, "-", "-", None),
    (4, "-", 4, None, 6, "-", "-", "-", 7, "-", 6, "-", 4, "-", None, None, 3, "-", 4, None, 2, "-", "-", "-", 1, "-", 2, "-", 0, "-", "-", None),
)
SLY = (
    (0, None, None, 4, None, None, 3, None, 0, None, None, 2, None, 1, None, None, 0, None, None, 4, None, None, 6, None, 5, None, 4, None, 2, None, None, None),
    (4, None, 2, None, None, 0, None, None, 5, None, 3, None, None, 1, None, None, 4, None, 6, None, None, 4, None, 2, 0, None, None, None, 0, None, None, None),
)


def clock(dur):
    return np.arange(int(dur * SR)) / SR


def pitch(step, octave=0):
    return ROOT * 2 ** ((SCALE[step % 7] + 12 * (step // 7)) / 12 + octave)


def noise(dur, lo, hi, seed=1):
    return sound.band(np.random.default_rng(seed).normal(0, 1, int(dur * SR)), lo, hi)


# ---- the band
@lru_cache(None)
def kick():
    t = clock(.32)
    return np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(46 + 150 * np.exp(-t * 38)) / SR) * np.exp(-t * 11)) + noise(.32, 2500, 9000) * np.exp(-t * 400) * .4


@lru_cache(None)
def clap():
    t = clock(.24)
    return noise(.24, 900, 7000) * (sum(np.exp(-np.clip(t - d, 0, None) * 190) * (t >= d) for d in (0, .011, .023)) * .5 + np.exp(-t * 24) * .5)


@lru_cache(None)
def hat(long=False):
    t = clock(.2 if long else .05)
    return noise(len(t) / SR, 7000, 15000, 2) * np.exp(-t * (18 if long else 90))


@lru_cache(None)
def parai(low):
    """The frame drum of every Tamil street: a dry crack from the thin stick, a bark from the thick one."""
    t, f = clock(.22), 215 if low else 420
    skin = sum(k * np.sin(2 * np.pi * np.cumsum(f * m * (1 + .35 * np.exp(-t * 60))) / SR) * np.exp(-t * d) for m, k, d in ((1, 1, 20), (1.59, .6, 28), (2.14, .4, 36), (2.65, .3, 44)))
    return np.tanh(1.6 * (skin + noise(.22, 1400, 7500, 3) * np.exp(-t * (120 if low else 85)) * 1.1))


@lru_cache(None)
def block():
    t = clock(.09)
    return np.sin(2 * np.pi * 1150 * t) * np.exp(-t * 70) + .5 * np.sin(2 * np.pi * 1730 * t) * np.exp(-t * 90)


def tuba(f, dur):
    """The instrument that walks behind every fool."""
    t = clock(dur)
    p = 2 * np.pi * np.cumsum(f * (1 - .12 * np.exp(-t * 45))) / SR
    return waves(p, (1, .8, .55, .4, .22, .12)) * np.minimum(1, t / .015) * np.exp(-t * 3.5) * np.minimum(1, (dur - t) / .05) * .4


def sub(f, dur, slide=1.0):
    """The long 808 bass; `slide` bends it toward another note."""
    t = clock(dur)
    y = np.sin(2 * np.pi * np.cumsum(f * slide ** np.clip((t / dur - .45) * 3, 0, 1) * (1 + 1.6 * np.exp(-t * 55))) / SR)
    return np.tanh(2.6 * y * np.exp(-t * 2.2)) * np.minimum(1, (dur - t) / .02)


def tune(steps, step, dur, octave=0):
    """A tune as (pitch curve, loudness curve, time since the note began): notes that touch slide into each other."""
    n = int(dur * SR)
    f, on, age, last = np.full(n, pitch(0, octave)), np.zeros(n), np.zeros(n), None
    for i in range(int(np.ceil(dur / step))):
        s, a, b = steps[i % len(steps)], int(i * step * SR), min(n, int((i + 1) * step * SR))
        if s is None:
            f[a:] = f[max(0, a - 1)]
            continue
        if s != "-":
            last = a
            f[a:] = pitch(s, octave)
        on[a:b] = 1 if steps[(i + 1) % len(steps)] == "-" else np.minimum(1, np.arange(b - a)[::-1] / (.3 * (b - a)))
        age[a:b] = (np.arange(a, b) - (last or 0)) / SR
    smooth = np.exp(-np.arange(int(.06 * SR)) / (.012 * SR))
    f = np.exp(fftconvolve(np.concatenate([np.full(len(smooth), np.log(f[0])), np.log(f)]), smooth / smooth.sum())[len(smooth):len(smooth) + n])
    soft = np.hanning(int(.012 * SR))
    return f, np.clip(fftconvolve(on, soft / soft.sum(), mode="same"), 0, 1), age


def waves(phase, strengths):
    return sum(k * np.sin((h + 1) * phase) for h, k in enumerate(strengths))


def reed(steps, step, dur, octave=1):
    """A nadaswaram made of electricity: bright reed, notes that shake once they are held."""
    f, on, age = tune(steps, step, dur, octave)
    f = f * 2 ** (.45 / 12 * np.sin(2 * np.pi * 6.2 * age) * np.clip((age - .1) / .1, 0, 1))
    strengths = [(.35 + np.exp(-((ROOT * 2 * h - 1250) / 600) ** 2) + .6 * np.exp(-((ROOT * 2 * h - 2900) / 700) ** 2)) / h ** .35 for h in range(1, 15)]
    return np.tanh(.6 * waves(2 * np.pi * np.cumsum(f) / SR, strengths)) * on * (.75 + .25 * np.exp(-age * 14))


def synth(steps, step, dur, octave=1, decay=5.0):
    """Three saw waves a hair apart: the lead of every club track."""
    f, on, age = tune(steps, step, dur, octave)
    return sum(waves(2 * np.pi * np.cumsum(f * d) / SR + p, [1 / h for h in range(1, 12)]) for d, p in ((1, 0), (1.007, 2), (.993, 4))) * on * np.exp(-age * decay) * .4


def bell(steps, step, dur, octave=1):
    """A short, round pluck."""
    f, _, age = tune([s if s != "-" else None for s in steps], step, dur, octave)
    on = tune(steps, step, dur, octave)[1]
    p = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(p + 2.2 * np.exp(-age * 30) * np.sin(3 * p)) * on * np.exp(-age * 11)


def pad(chords, each, dur):
    out = np.zeros(int(dur * SR))
    for i in range(int(np.ceil(dur / each))):
        t = clock(each)
        y = sum(waves(2 * np.pi * pitch(s) * d * t + s, [1 / h ** 1.5 for h in range(1, 7)]) for s in chords[i % len(chords)] for d in (.997, 1.004))
        sound.put(out, y * np.minimum(1, t / .03) * np.minimum(1, (each - t) / .03), i * each, .2)
    return out


def play(out, hits, step, shape, level):
    """`hits` is a bar as text: X loud, x soft, . nothing."""
    for i in range(int(np.ceil(len(out) / SR / step))):
        k = {"X": 1, "x": .5}.get(hits[i % len(hits)], 0)
        if k:
            sound.put(out, shape, i * step, k * level)


def pump(x, beat, depth=.55):
    """Everything ducks under the kick, which is what makes a club track breathe."""
    t = np.arange(len(x)) / SR % beat
    return x * (1 - depth * np.exp(-t * 11))


def finish(x):
    """For phone speakers, which play nothing under 150 Hz: drums and tune forward, the bass heard through its overtones."""
    x = x / np.abs(x).max()
    return np.tanh(1.5 * (.45 * x + 1.7 * sound.band(x, 380, 6500) + .35 * sound.band(np.tanh(6 * sound.band(x, 40, 160)), 160, 900)))


def roll(out, step):
    """A drum roll into the silence before a punchline."""
    dur = len(out) / SR
    if dur > 2.6:
        for i in range(6):
            sound.put(out, parai(i % 2 == 0), dur - (6 - i) * step, .35 + .12 * i)
    return out


# ---- the music, one function per mood
def kuthu(dur, which=0):
    """132 beats a minute, three to a beat: the dance everybody knows, with a club bass under it."""
    step = 60 / 132 / 3
    drums, rest = np.zeros(int(dur * SR)), np.zeros(int(dur * SR))
    play(drums, "X..X..X..X..", step, kick(), 1.0)
    play(drums, "...X.....X..", step, clap(), .55)
    play(drums, "X.xX.xX.xXxx" "X.xX.xXxXXxX", step, parai(True), .5)
    play(drums, "..X.xX..X.XX", step, parai(False), .5)
    play(drums, ".xX", step, hat(), .28)
    for i, (at, s) in enumerate([(b * 12 + k, s) for b in range(int(dur / step / 12) + 1) for k, s in ((0, 0), (5, 0), (6, 3), (9, 4 if b % 2 else 6))]):
        sound.put(rest, sub(pitch(s, -1 if s < 5 else -2), step * 3, 1.0 if i % 4 else 1.12), at * step, .62)
    rest += synth(JUMPY[which % len(JUMPY)], step, dur) * .5 + reed(JUMPY[which % len(JUMPY)], step, dur) * .28
    return finish(roll(drums + pump(rest, step * 3), step))


def mass(dur, which=0):
    """The slow, heavy entrance of a man who pays the current bill: 808s, rolling hats and the reed."""
    step = 60 / 144 / 4
    drums, rest = np.zeros(int(dur * SR)), np.zeros(int(dur * SR))
    play(drums, "X.....x...X.....", step, kick(), 1.0)
    play(drums, "........X.......", step, clap(), .9)
    play(drums, "........X.....xX", step, parai(True), .7)
    play(drums, "..x..x....x..x..", step, parai(False), .4)
    play(drums, "X.x.X.xxX.x.XxXx", step, hat(), .32)
    for b in range(int(dur / step / 16) + 1):
        for k, n, s, slide in ((0, 6, 0, 1), (6, 4, 0, 1), (10, 6, 6 if b % 2 else 3, .84)):
            sound.put(rest, sub(pitch(s, -1 if s < 5 else -2), n * step, slide), (b * 16 + k) * step, .85)
    rest += reed(SWAGGER[which % len(SWAGGER)], step, dur) * .6
    return finish(roll(drums + pump(rest, step * 8, .35), step))


def sly(dur, which=0):
    """Somebody is up to something: a fat tuba on tiptoe, plucks between its steps and a wood block."""
    step = 60 / 104 / 4
    out = np.zeros(int(dur * SR))
    walk = (0, 4, 1, 4, 2, 4, 3, 1) if which % 2 == 0 else (4, 0, 3, 0, 2, 0, 1, 0)
    for i in range(int(dur / step / 4) + 1):
        sound.put(out, tuba(pitch(walk[i % 8], -1), step * 2.2), i * 4 * step, .9)
    play(out, "..x...x...x..xx.", step, block(), .3)
    return finish(out + bell(SLY[which % len(SLY)], step, dur, 2) * .45)


def news(dur, which=0):
    """Breaking news from a channel that has none."""
    step = 60 / 128 / 4
    out, rest = np.zeros(int(dur * SR)), pad(((0, 2, 4), (3, 5, 7), (4, 6, 8), (0, 4, 7)), step * 8, dur) * .5
    play(out, "X...X...X...X...", step, kick(), .8)
    play(out, "X.xX.xX.X.xX.xXx", step, parai(which % 2 == 0), .4)
    play(out, "..X...X...X...X.", step, hat(), .3)
    rest += bell((7, None, 7, 7, None, 7, None, 4, 7, None, 7, 7, None, 8, None, 9), step, dur, 2) * .4
    return finish(out + pump(rest, step * 4))


def dream(dur, which=0):
    """The big hopeful chorus of a life that will not happen."""
    step = 60 / 126 / 4
    chords = ((2, 4, 6), (3, 5, 7), (0, 2, 4), (6, 8, 10))
    drums, rest = np.zeros(int(dur * SR)), pad(chords, step * 8, dur) * .8
    play(drums, "X...X...X...X...", step, kick(), 1.0)
    play(drums, "....X.......X...", step, clap(), .7)
    play(drums, "X..X..X...X.X.xx", step, parai(True), .35)
    play(drums, "..X...X...X...X.", step, hat(True), .3)
    for i in range(int(dur / step / 8) + 1):
        for k in (2, 6):
            sound.put(rest, sub(pitch(chords[i % 4][0], -1), step * 2), (i * 8 + k) * step, .6)
    rest += synth((4, "-", "-", 6, "-", "-", 7, "-", 8, "-", "-", 7, "-", 6, 4, None, 5, "-", "-", 4, "-", "-", 2, "-", 4, "-", "-", "-", 6, "-", 7, None), step, dur, 1, 1.5) * .3
    return finish(roll(drums + pump(rest, step * 4, .7), step))


def sad(dur, which=0):
    """A hero in tears: slow reed, soft pads, a heartbeat."""
    step = 60 / 76 / 4
    out = pad(((0, 2, 4), (6, 8, 10), (5, 7, 9), (4, 6, 8)), step * 8, dur) * .7
    play(out, "X.........X.....", step, kick(), .5)
    play(out, "........x.......", step, clap(), .4)
    return finish(out + reed((7, "-", "-", "-", 6, "-", 5, "-", 4, "-", "-", "-", "-", "-", 3, 2, 4, "-", "-", "-", 2, "-", 1, "-", 0, "-", "-", "-", "-", "-", None, None), step, dur, 0) * .4)


OLD = (                                                          # steps of a bright five-note scale, six to a bar; written here, no film song
    ((0, 2), (1, 1), (2, 3), (4, 2), (3, 1), (2, 3), (3, 2), (4, 1), (5, 4), (4, 2), (3, 2), (2, 1), (1, 2), (0, 1), (1, 3), (-1, 3)),
    ((5, 3), (4, 1), (5, 2), (7, 4), (6, 2), (5, 2), (4, 1), (3, 3), (4, 2), (2, 1), (3, 3), (1, 2), (2, 1), (0, 4), (-1, 2)),
)


def oldies(dur, which=0):
    """A sad, proud tune the way films sounded sixty years ago: a wailing reed that slides into every note, trembling strings, tabla, a worn record."""
    t, step, five = clock(dur), .185, (0, 2, 4, 7, 9)
    song = OLD[which % len(OLD)]
    note = lambda s: ROOT * 2 * 2 ** ((five[s % 5] + 12 * (s // 5)) / 12)
    f, loud, at, i = np.zeros(len(t)), np.zeros(len(t)), 0.0, 0
    while at < dur:
        s, n = song[i % len(song)]
        on = (t >= at) & (t < at + n * step)
        k = t[on] - at
        if s >= 0:
            f[on] = note(s) * (1 - .11 * np.exp(-k * 22)) * (1 + .016 * np.sin(2 * np.pi * 5.6 * k) * np.minimum(1, k / .25))
            loud[on] = np.minimum(1, k / .03) * np.minimum(1, (n * step - k) / .03) * (.75 + .25 * np.exp(-k * 5))
        at, i = at + n * step, i + 1
    lead = waves(2 * np.pi * np.cumsum(f) / SR, (.7, 1, .8, .5, .42, .25, .18, .1)) * loud
    bars = np.floor(t / (step * 12)).astype(int) % 4
    root = ROOT * np.array([1, 1, 2 ** (-3 / 12), 2 ** (-5 / 12)])[bars]
    strings = sum(waves(2 * np.pi * np.cumsum(root * m * (1 + .004 * np.sin(2 * np.pi * 6.3 * t + m))) / SR, (1, .5, .35, .25, .15)) for m in (1, 1.5, 2)) * (.72 + .28 * np.sin(2 * np.pi * 7.5 * t))
    drums = np.zeros(len(t) + SR)
    for j in range(int(dur / step) + 1):
        hit, level = {0: (tabla(True), 1), 2: (tabla(False), .5), 3: (tabla(False), .8), 4: (tabla(True), .45), 5: (tabla(False), .6)}.get(j % 6, (None, 0))
        if level:
            a = int(j * step * SR)
            drums[a:a + len(hit)] += hit * level
    r = np.random.default_rng(1960)
    dust = np.zeros(len(t))
    dust[r.integers(0, len(t), int(dur * 9))] = r.uniform(-1, 1, int(dur * 9))
    record = sound.band(lead * .5 + strings * .1 + drums[:len(t)] * .5, 190, 3600)
    return finish(np.tanh(1.5 * record) + sound.band(dust, 900, 6000) * .5 + noise(dur, 300, 4000, 9) * .006)


@lru_cache(None)
def tabla(deep):
    """The left drum bends upwards under the palm, the right one rings."""
    t = clock(.3)
    if deep:
        return np.sin(2 * np.pi * np.cumsum(82 + 46 * np.minimum(1, t / .16)) / SR) * np.exp(-t * 10)
    return (np.sin(2 * np.pi * 392 * t) + .45 * np.sin(2 * np.pi * 784 * t)) * np.exp(-t * 17) * .6 + noise(.3, 1500, 5000, 4) * np.exp(-t * 130) * .5


BEDS = {f.__name__: f for f in (oldies, kuthu, mass, sly, news, dream, sad)}


if __name__ == "__main__":
    out, kind, dur = sys.argv[1], sys.argv[2], float(sys.argv[3])
    x = BEDS[kind](dur, int(sys.argv[4]) if len(sys.argv) > 4 else 0)
    sf.write(out, (x / np.abs(x).max() * .8).astype(np.float32), SR)
