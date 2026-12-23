"""Visual dedupe: the audio fingerprint misses re-clips where someone swapped the sound for music,
or the same moment comes from a different VOD/mirror with other audio. This compares the PICTURES.

One 64-bit difference hash (dHash, 9x8 grey) per second of the moment. Two moments match when, at the
best time shift, >= 60% of at least 6 overlapping seconds are within 10 bits of each other.
This is the same idea as vPDQ (Meta's video hash) in plain numpy: no new package, nothing to licence.
Stored in data/vhashes.json (last 600 clips). Turn off with "dedupe_visual": false.
"""
from __future__ import annotations

import threading
from pathlib import Path

import numpy as np

from .common import DATA_DIR, read_json, write_json
from .media import read_frames

STORE = DATA_DIR / "vhashes.json"
NEAR_BITS, MIN_SECS, MIN_SHARE = 10, 6, 0.6
_LOCK = threading.Lock()


def _dhash(f: np.ndarray) -> int:
    import cv2
    small = cv2.resize(f, (9, 8), interpolation=cv2.INTER_AREA).astype(np.int16)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def _pop(x: int) -> int:
    return bin(x).count("1")


def of_file(path: str | Path, start: float = 0.0, dur: float | None = None) -> list[int]:
    _, frames = read_frames(path, 1.0, 160, start=start, duration=dur, gray=True)
    # crop the middle 80%: overlays, borders and watermarks live at the edges
    out = []
    for f in frames:
        h, w = f.shape
        mid = f[int(h * .1):int(h * .9), int(w * .1):int(w * .9)]
        out.append(_dhash(mid) if mid.std() >= 8 else 0)  # flat / dark frames say nothing: 0 = ignored
    return out


def is_static(hashes: list[int]) -> bool:
    """A talking head or a still menu looks the same in every moment of that stream, so a visual
    match would mean nothing. Leave those to the audio fingerprint."""
    d = sorted(_pop(a ^ b) for a, b in zip(hashes, hashes[1:]))
    return not d or d[len(d) // 2] <= 4


def similarity(a: list[int], b: list[int]) -> tuple[float, int]:
    """(best share of near-identical seconds, overlap seconds) over all time shifts."""
    best = (0.0, 0)
    if not a or not b:
        return best
    for shift in range(-len(b) + MIN_SECS, len(a) - MIN_SECS + 1):
        pairs = [(a[i], b[i - shift]) for i in range(max(0, shift), min(len(a), len(b) + shift))]
        if len(pairs) < MIN_SECS:
            continue
        near = sum(1 for x, y in pairs if _pop(x ^ y) <= NEAR_BITS)
        share = near / len(pairs)
        if share > best[0]:
            best = (share, len(pairs))
    return best


def check_and_add(hashes: list[int], streamer: str | None, label: str, keep: int = 600) -> dict | None:
    """Return the earlier clip that shows the same pictures, or register this one and return None."""
    flat = [h for h in hashes if h not in (0, (1 << 64) - 1)]  # black / white frames say nothing
    if len(flat) < MIN_SECS or is_static(flat):
        return None
    with _LOCK:
        store = read_json(STORE) if STORE.exists() else []
        for rec in store:
            if streamer and rec.get("streamer") and rec["streamer"] != streamer:
                continue
            share, ov = similarity(flat, [int(x, 16) for x in rec["h"]])
            if share >= MIN_SHARE and ov >= MIN_SECS:
                return {"label": rec["label"], "share": round(share, 2), "overlap_s": ov}
        store.append({"streamer": streamer, "label": label, "h": [f"{x:016x}" for x in flat]})
        STORE.parent.mkdir(parents=True, exist_ok=True)
        write_json(STORE, store[-keep:])
    return None
