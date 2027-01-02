"""Who is talking: the streamer, or the game / a TTS donation? No AI: lip-sync measurement.

When the streamer talks, his mouth moves in time with the voice band of the audio. When a game
character, a cutscene or a TTS donation talks, the sound is there but his mouth doesn't follow it.
So for each transcript line: correlate mouth movement (in the webcam box, minus head movement)
with voice-band loudness, over the line, allowing the mouth to lead the sound by up to 0.2 s.
Measured on real clips (Nov 2026): the streamer's lines scored 0.45-0.56, game dialogue -0.24-0.23.

Used for: captions show only the streamer's words (games caption their own dialogue), and a line
of transcript may become the on-screen quote only if the streamer said it.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

from .common import read_json, write_json

FPS = 15
SYNC_MIN = 0.3  # above: the streamer's own words


def _face_frames(src: Path, fc: dict, w: int = 160) -> np.ndarray:
    from .media import probe
    info = probe(src)
    W, H = info["width"], info["height"]
    x, y = int(fc["x"] * W), int(fc["y"] * H)
    cw, ch = max(16, int(fc["w"] * W) // 2 * 2), max(16, int(fc["h"] * H) // 2 * 2)
    h = max(16, int(w * ch / cw) // 2 * 2)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(src), "-vf",
                          f"crop={cw}:{ch}:{x}:{y},fps={FPS},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8)[: len(raw) // (w * h) * w * h].reshape(-1, h, w).astype(np.float32)


def _face_box(frames: np.ndarray):
    try:
        import cv2
        casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    except (ImportError, AttributeError):
        return None
    boxes = []
    for f in frames[:: max(1, len(frames) // 30)]:
        fs = casc.detectMultiScale(f.astype(np.uint8), 1.08, 4, minSize=(24, 24))
        if len(fs):
            boxes.append(max(fs, key=lambda b: b[2] * b[3]))
    return np.median(np.array(boxes), axis=0).astype(int) if boxes else None


def mouth_motion(frames: np.ndarray, box) -> np.ndarray:
    """Per frame: how much the mouth moves beyond what the whole head does."""
    x, y, w, h = box
    mouth = (slice(y + int(h * 0.62), min(frames.shape[1], y + int(h * 1.02))), slice(x + int(w * 0.22), x + int(w * 0.78)))
    upper = (slice(y + int(h * 0.15), y + int(h * 0.45)), slice(x + int(w * 0.15), x + int(w * 0.85)))
    d = np.abs(np.diff(frames, axis=0))
    m, u = d[:, mouth[0], mouth[1]].mean(axis=(1, 2)), d[:, upper[0], upper[1]].mean(axis=(1, 2))
    return np.concatenate([[0.0], np.maximum(0.0, m - 0.8 * u)])


def voice_energy(audio: np.ndarray, sr: int, n: int) -> np.ndarray:
    hop = sr // FPS
    out = np.full(n, -90.0)
    f = np.fft.rfftfreq(hop, 1 / sr)
    band = (f > 250) & (f < 3500)
    for i in range(min(n, len(audio) // hop)):
        sp = np.abs(np.fft.rfft(audio[i * hop:(i + 1) * hop] * np.hanning(hop))) ** 2
        out[i] = 10 * np.log10(sp[band].sum() + 1e-9)
    return out


def sync(mm: np.ndarray, ve: np.ndarray, t0: float, t1: float) -> float | None:
    a, b = int(t0 * FPS), int(t1 * FPS)
    if b - a < 6:
        return None
    best = None
    for lag in range(4):  # the mouth leads or matches the sound by up to ~0.2 s
        x, y = mm[a:b], ve[a + lag:b + lag]
        n = min(len(x), len(y))
        if n >= 6 and np.std(x[:n]) > 1e-6 and np.std(y[:n]) > 1e-6:
            c = float(np.corrcoef(x[:n], y[:n])[0, 1])
            best = c if best is None else max(best, c)
    return best


def label_lines(src: Path, facecam: dict | None, lines: list[dict], cache: bool = True) -> list[dict] | None:
    """lines (file time) + "sync" score + "streamer": True/False/None (None: too short to tell).
    None overall when there's no webcam box or no face in it (then nobody can tell)."""
    if not facecam or not lines:
        return None
    src = Path(src)
    cf = src.with_suffix(src.suffix + ".speakers.json")
    key = [round(facecam[k], 3) for k in ("x", "y", "w", "h")]
    if cache and cf.exists():
        got = read_json(cf)
        if got.get("facecam") == key:
            return got["lines"]
    frames = _face_frames(src, facecam)
    box = _face_box(frames) if len(frames) > 10 else None
    if box is None:
        return None
    from .media import decode_audio
    mm = mouth_motion(frames, box)
    ve = voice_energy(decode_audio(src, 16000), 16000, len(mm))
    out = []
    for ln in lines:
        s = sync(mm, ve, ln["start"], ln["end"])
        out.append({**ln, "sync": None if s is None else round(s, 3), "streamer": None if s is None else s >= SYNC_MIN})
    if cache:
        write_json(cf, {"facecam": key, "lines": out})
    return out


def streamer_words(words: list[dict], labeled: list[dict] | None) -> list[dict]:
    """Keep the words the streamer said (and words on lines too short to judge)."""
    if not labeled:
        return words
    other = [(ln["start"], ln["end"]) for ln in labeled if ln.get("streamer") is False]
    return [w for w in words if not any(a <= (w["start"] + w["end"]) / 2 <= b for a, b in other)]
