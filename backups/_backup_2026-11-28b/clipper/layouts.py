"""Remembered webcam layouts: each streamer's facecam box, saved once and re-checked on every clip.

Streamers keep their overlay in the same place for months. Detecting it from scratch on every
clip is where "the streamer isn't in the clip" comes from (a missed or wrong detection). So once a
webcam box is found, it's saved per streamer (data/facecam_layouts.json), and every later clip
first checks that box at several points across the WHOLE clip: a real, moving face inside it in
at least half the samples, and the saved box is used. If the check fails (new overlay, a scene
without the cam), the clip falls back to fresh detection, and a new box replaces the old one
after it has been confirmed on two clips.
"""
from __future__ import annotations

import tempfile
import threading
from pathlib import Path

import numpy as np

from .common import DATA_DIR, read_json, write_json

STORE = DATA_DIR / "facecam_layouts.json"
_LOCK = threading.Lock()


def _load() -> dict:
    return read_json(STORE) if STORE.exists() else {}


def saved(streamer_key: str | None) -> dict | None:
    rec = _load().get(streamer_key or "")
    return rec.get("rect") if rec and rec.get("confirmed", 0) >= 1 else None


def verify(source: Path, rect: dict, t_a: float, t_b: float, n: int = 5) -> bool:
    """Is there a real (moving) face inside rect at >= half of n points across [t_a, t_b] (file time)?"""
    try:
        import cv2
    except ImportError:
        return False
    xml = Path(getattr(cv2, "data", None).haarcascades if hasattr(cv2, "data") else "") / "haarcascade_frontalface_default.xml"
    if not xml.exists():
        return False
    cascade = cv2.CascadeClassifier(str(xml))
    from .media import save_frame
    hits, crops = 0, []
    with tempfile.TemporaryDirectory() as d:
        for i, t in enumerate(np.linspace(t_a + 0.3, max(t_a + 0.4, t_b - 0.3), n)):
            img = cv2.imread(str(save_frame(source, float(t), Path(d) / f"v{i}.jpg", width=1920)))
            if img is None:
                continue
            g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            H, W = g.shape
            x0, y0 = int(rect["x"] * W), int(rect["y"] * H)
            x1, y1 = int((rect["x"] + rect["w"]) * W), int((rect["y"] + rect["h"]) * H)
            roi = g[max(0, y0):y1, max(0, x0):x1]
            if roi.size < 400:
                continue
            crops.append(cv2.resize(roi, (48, 48)).astype(np.float32))
            if len(cascade.detectMultiScale(roi, scaleFactor=1.08, minNeighbors=4, minSize=(24, 24))):
                hits += 1
    moving = len(crops) >= 2 and float(np.median([np.abs(a - b).mean() for a, b in zip(crops, crops[1:])])) > 2.5
    return hits * 2 >= n and moving


def remember(streamer_key: str | None, rect: dict | None) -> None:
    """Count a detected box; it becomes the saved layout once seen on 2 clips (or confirms the saved one)."""
    if not streamer_key or not rect:
        return
    rect = {k: round(float(rect[k]), 4) for k in ("x", "y", "w", "h")}
    with _LOCK:
        store = _load()
        rec = store.get(streamer_key) or {}
        same = rec.get("candidate") and all(abs(rec["candidate"][k] - rect[k]) < 0.04 for k in rect)
        if rec.get("rect") and all(abs(rec["rect"][k] - rect[k]) < 0.04 for k in rect):
            rec["confirmed"] = rec.get("confirmed", 0) + 1
        elif same:
            rec.update(rect=rect, confirmed=1, candidate=None)
        else:
            rec["candidate"] = rect
        store[streamer_key] = rec
        STORE.parent.mkdir(parents=True, exist_ok=True)
        write_json(STORE, store)
