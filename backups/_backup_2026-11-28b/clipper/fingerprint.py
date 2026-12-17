"""Audio fingerprints: never post the same moment twice, even when it's cut or framed differently.

Picture matching breaks when a clip is re-cropped into a new layout; the sound doesn't change. So
every clip we make leaves a fingerprint of its source audio, and a new clip whose audio matches one
we already made (same streamer, any finder, any day) is skipped.

Method: the classic robust audio hash (Haitsma & Kalker, the idea behind Shazam-style matchers):
energy in 17 frequency bands every ~46 ms, and one bit per band pair saying whether the energy
difference rose or fell compared with the previous frame. 16 bits per frame. Two clips match when,
at the best time offset, at least 3 s overlap and fewer than ~25% of the bits differ (unrelated
audio sits near 50%).
"""
from __future__ import annotations

import base64
import threading
from pathlib import Path

import numpy as np

from .common import DATA_DIR, read_json, write_json

STORE = DATA_DIR / "fingerprints.json"
SR, N_FFT, HOP = 11025, 2048, 512
BANDS = np.geomspace(300, 3000, 18)
MATCH_BER = 0.25
MIN_OVERLAP_S = 3.0
_LOCK = threading.Lock()  # parallel clips register prints one at a time


def _energies(audio: np.ndarray) -> np.ndarray:
    """Log energy in 17 bands for every full frame (frame k starts at sample k*HOP)."""
    if len(audio) < N_FFT:
        return np.zeros((0, len(BANDS) - 1))
    win = np.hanning(N_FFT)
    frames = np.lib.stride_tricks.sliding_window_view(audio, N_FFT)[::HOP] * win
    spec = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    freqs = np.fft.rfftfreq(N_FFT, 1 / SR)
    idx = np.searchsorted(freqs, BANDS)
    e = np.stack([spec[:, a:max(a + 1, b)].sum(axis=1) for a, b in zip(idx[:-1], idx[1:])], axis=1)
    return np.log(e + 1e-9)


def _bits(e: np.ndarray) -> np.ndarray:
    if len(e) < 3:
        return np.zeros(0, np.uint16)
    d = e[:, :-1] - e[:, 1:]  # 16 band differences
    bits = (d[1:] - d[:-1]) > 0
    return np.packbits(bits, axis=1, bitorder="little").view(np.uint16).ravel()


def bits_of(audio: np.ndarray, sr: int = SR) -> np.ndarray:
    """uint16 per frame (~46 ms). audio: mono float."""
    if sr != SR:  # simple resample by interpolation (only used on short windows)
        n = int(len(audio) * SR / sr)
        audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio)
    return _bits(_energies(audio))


def of_file(path: Path, start: float = 0.0, dur: float | None = None) -> np.ndarray:
    from .media import decode_audio
    y = decode_audio(path, SR)
    a = int(max(0.0, start) * SR)
    b = len(y) if dur is None else min(len(y), a + int(dur * SR))
    return bits_of(y[a:b])


FPS = SR / HOP


def ber(x: np.ndarray, y: np.ndarray, min_overlap_s: float = MIN_OVERLAP_S) -> tuple[float, float]:
    """(best bit error rate, overlap seconds) over every time offset with enough overlap."""
    r, ov, _ = best_match(x, y, min_overlap_s)
    return r, ov


def best_match(x: np.ndarray, y: np.ndarray, min_overlap_s: float = MIN_OVERLAP_S) -> tuple[float, float, float]:
    """(best bit error rate, overlap seconds, offset seconds of y inside x). All offsets at once: bit
    agreements per offset come from FFT cross-correlation of the 16 bit planes."""
    fps = FPS
    min_n = int(min_overlap_s * fps)
    nx, ny = len(x), len(y)
    if nx < min_n or ny < min_n:
        return 1.0, 0.0, 0.0
    xb = np.unpackbits(x.view(np.uint8)).reshape(nx, 16).astype(np.float64)
    yb = np.unpackbits(y.view(np.uint8)).reshape(ny, 16).astype(np.float64)
    L = 1 << int(np.ceil(np.log2(nx + ny)))
    fx, fy = np.fft.rfft(xb, L, axis=0), np.fft.rfft(yb, L, axis=0)
    corr = np.fft.irfft((fx * np.conj(fy)).sum(axis=1), L)  # corr[off] = sum_t x[t+off]·y[t]  (off may be <0)
    offs = np.arange(-(ny - 1), nx)
    both = np.round(corr[offs % L])                       # bits that are 1 in both
    cx = np.concatenate([[0], np.cumsum(xb.sum(axis=1))])  # ones per prefix
    cy = np.concatenate([[0], np.cumsum(yb.sum(axis=1))])
    a0, b0 = np.maximum(0, offs), np.maximum(0, -offs)
    n = np.minimum(nx - a0, ny - b0)
    ok = n >= min_n
    if not ok.any():
        return 1.0, 0.0, 0.0
    ones_x = cx[a0 + n] - cx[a0]
    ones_y = cy[b0 + n] - cy[b0]
    rate = (ones_x + ones_y - 2 * both) / np.maximum(1, 16 * n)
    rate[~ok] = 1.0
    i = int(np.argmin(rate))
    return float(rate[i]), float(n[i] / fps), float(offs[i] / fps)


def of_stream(path: Path, block_s: float = 600.0) -> np.ndarray:
    """Fingerprint a multi-hour file without loading it into memory; identical to of_file's result."""
    from .media import iter_audio_blocks
    parts, tail = [], np.zeros(0, np.float32)
    for blk in iter_audio_blocks(path, SR, block_s):
        y = np.concatenate([tail, blk])
        e = _energies(y)
        if len(e):
            parts.append(e)
            tail = y[len(e) * HOP:]  # the next frame starts here
        else:
            tail = y
    return _bits(np.concatenate(parts)) if parts else np.zeros(0, np.uint16)


def locate(piece: np.ndarray, long: np.ndarray, chunk: int = 30000, max_ber: float = 0.25,
           min_overlap_s: float = 3.0) -> tuple[float, float] | None:
    """Where a short piece of audio sits inside a long recording: (start seconds, bit error rate), or None.
    The long print is searched in overlapping chunks so memory stays small on 8-hour streams."""
    best = None
    step = max(1, chunk - len(piece))
    for c0 in range(0, max(1, len(long) - len(piece) + 1), step):
        part = long[c0:c0 + chunk]
        if len(part) < len(piece) * 0.5:
            break
        r, ov, off = best_match(part, piece, min(min_overlap_s, len(piece) / FPS * 0.9))
        if ov >= min(min_overlap_s, len(piece) / FPS * 0.9) and r < max_ber and (best is None or r < best[1]):
            best = (c0 / FPS + off, r)
    return best


def _enc(b: np.ndarray) -> str:
    return base64.b64encode(b.astype(np.uint16).tobytes()).decode()


def _dec(s: str) -> np.ndarray:
    return np.frombuffer(base64.b64decode(s), np.uint16)


def _load() -> list[dict]:
    return read_json(STORE) if STORE.exists() else []


def seen_before(prints: np.ndarray, streamer: str | None, store: list[dict] | None = None) -> dict | None:
    """The earlier clip this audio matches (same streamer), or None."""
    for rec in (store if store is not None else _load()):
        if streamer and rec.get("streamer") and rec["streamer"] != streamer:
            continue
        r, ov = ber(prints, _dec(rec["bits"]))
        if r < MATCH_BER and ov >= MIN_OVERLAP_S:
            return {**{k: v for k, v in rec.items() if k != "bits"}, "ber": round(r, 3), "overlap_s": round(ov, 1)}
    return None


def check_and_add(prints: np.ndarray, streamer: str | None, label: str, keep: int = 600) -> dict | None:
    """Atomically: return the earlier match, or register this clip and return None."""
    with _LOCK:
        store = _load()
        hit = seen_before(prints, streamer, store)
        if hit:
            return hit
        store.append({"streamer": streamer, "label": label, "bits": _enc(prints)})
        STORE.parent.mkdir(parents=True, exist_ok=True)
        write_json(STORE, store[-keep:])
        return None
