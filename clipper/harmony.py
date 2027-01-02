"""Reaction cascade: does something HAPPEN on screen, and does the streamer REACT? No AI: signal processing.

A great stream moment is a cascade in a fixed order: an event on screen (the trigger), the streamer's
face and voice reacting 0.15-2.5 s later, chat exploding 5-25 s later (the Moment Radar already measures
that last part). Dead windows (a static menu, an album cover, a still chat screen) have no trigger and
no reaction, and no edit saves them.

Trigger = visual "Bayesian surprise" (after Itti & Baldi, "Bayesian Surprise Attracts Human Attention",
NIPS 2005): the gameplay picture is split into a 6x6 grid, each cell keeps a running belief (a smoothed
brightness histogram), and surprise is how far each new frame moves those beliefs (KL divergence, in
nats), summed over cells. Cuts, explosions, death screens and jump scares light it up; a static screen
or a slow camera pan does not. Reaction = the streamer's voice-band loudness plus webcam motion, as
robust z-scores. Cascade = the strongest (surprise at t) x (reaction at t + lag) pair.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

FPS = 10
GRID, BINS = 6, 16
EVENT_KL = 1.0     # one frame moving the scene belief by >= 1 nat is a visual event (cut, flash, explosion)
ALIVE_KL = 0.01    # median frame surprise below this = a still picture
ALIVE_MOTION = 2.0  # mean grey-level change per frame that counts as "moving"


def _gray(src: Path, crop: tuple[int, int, int, int] | None, w: int = 192, t_a: float = 0.0,
          dur: float | None = None) -> np.ndarray:
    from .media import probe
    info = probe(src)
    x, y, cw, ch = crop or (0, 0, info["width"], info["height"])
    h = max(GRID * 2, int(w * ch / cw) // 2 * 2)
    cut = ["-ss", f"{t_a:.2f}"] + (["-t", f"{dur:.2f}"] if dur else [])
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *cut, "-i", str(src), "-vf",
                          f"crop={cw}:{ch}:{x}:{y},fps={FPS},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8)[: len(raw) // (w * h) * w * h].reshape(-1, h, w)


def robust_z(x: np.ndarray) -> np.ndarray:
    med = np.median(x)
    return (x - med) / (np.median(np.abs(x - med)) * 1.4826 + 1e-6)


def surprise(frames: np.ndarray, alpha: float = 0.25) -> np.ndarray:
    """Per-frame surprise in nats: KL(belief after frame || belief before), summed over the grid cells."""
    n, h, w = frames.shape
    ch, cw = h // GRID, w // GRID
    k = GRID * GRID
    cells = frames[:, : ch * GRID, : cw * GRID].reshape(n, GRID, ch, GRID, cw).transpose(0, 1, 3, 2, 4).reshape(n, k, -1)
    idx = (cells // (256 // BINS)).astype(np.int64) + BINS * np.arange(k)[None, :, None] + BINS * k * np.arange(n)[:, None, None]
    hist = np.bincount(idx.ravel(), minlength=n * k * BINS).reshape(n, k, BINS).astype(np.float64) + 1.0
    hist /= hist.sum(axis=2, keepdims=True)
    belief, out = hist[0].copy(), np.zeros(n)
    for i in range(1, n):
        post = (1 - alpha) * belief + alpha * hist[i]
        out[i] = float(np.sum(post * np.log(post / belief)))
        belief = post
    return out


def _gameplay_crop(W: int, H: int, facecam: dict | None):
    """The larger side of the picture beside the webcam box, so the streamer's face doesn't count as gameplay."""
    if not facecam:
        return None
    x0, x1 = facecam["x"] * W, (facecam["x"] + facecam["w"]) * W
    crop = (int(x1), 0, int(W - x1) // 2 * 2, H) if W - x1 >= x0 else (0, 0, int(x0) // 2 * 2, H)
    return crop if crop[2] >= W * 0.4 else None


def reaction(src: Path, facecam: dict | None, n: int, t_a: float = 0.0) -> np.ndarray:
    """Streamer reaction per frame: voice-band (250-3500 Hz) loudness, mixed with webcam motion when known."""
    from .media import decode_audio, probe
    a = decode_audio(src, 16000)[int(t_a * 16000):]
    hop = 16000 // FPS
    m = min(n, len(a) // hop)
    voice = np.full(n, -90.0)
    if m:
        f = np.fft.rfftfreq(hop, 1 / 16000)
        band = (f > 250) & (f < 3500)
        sp = np.abs(np.fft.rfft(a[: m * hop].reshape(m, hop) * np.hanning(hop), axis=1)) ** 2
        voice[:m] = 10 * np.log10(sp[:, band].sum(axis=1) + 1e-9)
    r = robust_z(voice)
    if facecam:
        info = probe(src)
        W, H = info["width"], info["height"]
        box = (int(facecam["x"] * W), int(facecam["y"] * H), int(facecam["w"] * W) // 2 * 2, int(facecam["h"] * H) // 2 * 2)
        face = _gray(src, box, 96, t_a, n / FPS).astype(np.float32)
        if len(face) > 2:
            mo = robust_z(np.concatenate([[0], np.abs(np.diff(face, axis=0)).mean(axis=(1, 2))]))[:n]
            r[: len(mo)] = 0.5 * r[: len(mo)] + 0.5 * mo
    return np.clip(r, -3, 12)


def cascade(src: Path, facecam: dict | None = None, t_a: float = 0.0, t_b: float | None = None,
            lag: tuple[float, float] = (0.15, 2.5)) -> dict:
    """Score the window [t_a, t_b] (file seconds). "dead" = nothing happens on screen and nobody reacts."""
    from .media import probe
    info = probe(src)
    frames = _gray(src, _gameplay_crop(info["width"], info["height"], facecam), t_a=t_a,
                   dur=None if t_b is None else t_b - t_a)
    n = len(frames)
    if n < FPS * 3:
        return {"score": 0.0, "dead": True, "why": "too short to judge", "trigger": None, "reaction": None}
    s = surprise(frames)
    motion = np.abs(np.diff(frames.astype(np.float32), axis=0)).mean(axis=(1, 2))
    r = reaction(src, facecam, n, t_a)
    lo, hi = int(lag[0] * FPS), int(lag[1] * FPS)
    best, bt, br = 0.0, None, None
    for t in np.flatnonzero(s >= EVENT_KL / 4):
        win = r[t + lo: t + hi + 1]
        if len(win):
            k = int(np.argmax(win))
            v = float(np.log1p(s[t] / 0.1) * max(win[k], 0.0))
            if v > best:
                best, bt, br = v, int(t), int(t) + lo + k
    flat = float(s.max()) < EVENT_KL
    quiet = float(r.max()) < 3.0
    still = float(np.median(s)) < ALIVE_KL and float(np.mean(motion > ALIVE_MOTION)) < 0.15 and quiet
    why = "still picture" if still else "no visual event and no reaction" if flat and quiet else None
    return {"score": round(best, 2), "dead": why is not None, "why": why,
            "trigger": None if bt is None else round(t_a + bt / FPS, 2),
            "reaction": None if br is None else round(t_a + br / FPS, 2),
            "event_peak": round(float(s.max()), 2), "liveliness": round(float(np.median(s)), 4),
            "reaction_peak": round(float(r.max()), 1)}
