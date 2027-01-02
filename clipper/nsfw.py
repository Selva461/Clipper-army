"""Nudity gate. Your rule: nudity = skip the clip. A blur is not enough.

Two levels:
  model     if data/models/nsfw.onnx exists (an ONNX export of GantMan/nsfw_model, MIT licence,
            224x224 input, classes drawings/hentai/neutral/porn/sexy), every 0.5 s frame is scored.
            porn+hentai >= 0.6 on 2+ frames  -> QA FAIL (clip is not posted).
            sexy >= 0.7 on 3+ frames         -> warning, look before posting.
  rough     no model: a skin-colour check flags clips where most of the frame is skin for several
            frames. It never fails a clip on its own (facecam close-ups are skin too); it only warns.

Get the model once: see README "Nudity model". It runs on the CPU through OpenCV (already installed),
so no new package is needed. NudeNet is AGPL and Ultralytics YOLO is AGPL, so neither is used here.
"""
from __future__ import annotations

import threading
from pathlib import Path

import numpy as np

from .common import DATA_DIR
from .media import read_frames

MODEL = DATA_DIR / "models" / "nsfw.onnx"
_net = None
_lock = threading.Lock()  # parallel renders share one cv2 Net, which is not thread-safe (wrong scores, heap crash)


def _load():
    global _net
    with _lock:
        if _net is None and MODEL.exists():
            import cv2
            _net = cv2.dnn.readNetFromONNX(str(MODEL))
    return _net


def _scores(frames_bgr: np.ndarray) -> np.ndarray:
    import cv2
    net = _load()
    blob = cv2.dnn.blobFromImages([cv2.resize(f, (224, 224)) for f in frames_bgr], 1 / 255.0, (224, 224),
                                  swapRB=True, crop=False)
    with _lock:
        try:  # Keras exports take NHWC
            net.setInput(blob.transpose(0, 2, 3, 1).copy())
            out = net.forward()
        except Exception:
            net.setInput(blob)
            out = net.forward()
    out = np.asarray(out).reshape(len(frames_bgr), -1)
    if out.shape[1] != 5:
        raise ValueError(f"nsfw.onnx gives {out.shape[1]} outputs, expected 5")
    return out


def _skin_ratio(f: np.ndarray) -> float:
    import cv2
    ycc = cv2.cvtColor(f, cv2.COLOR_BGR2YCrCb)
    m = cv2.inRange(ycc, (0, 135, 85), (255, 180, 135))
    return float(m.mean() / 255.0)


def scan(path: str | Path, step: float = 0.5) -> dict:
    """{'fail': reason|None, 'review': reason|None}. Never raises: a broken check must not stop a render.
    A check that could not run FAILS the clip (look at it, then 'Override nudity check' if it is clean)."""
    try:
        _, frames = read_frames(path, 1 / step, 320, gray=False)
    except Exception as e:
        return {"fail": f"nudity check could not read frames ({e})", "review": None}
    if not len(frames):
        return {"fail": None, "review": None}
    if _load() is not None:
        try:
            sc = np.concatenate([_scores(frames[i:i + 16]) for i in range(0, len(frames), 16)])
            hard = sc[:, 1] + sc[:, 3]
            n_hard, n_soft = int((hard >= 0.6).sum()), int((sc[:, 4] >= 0.7).sum())
            if n_hard >= 2:
                return {"fail": f"nudity model: {n_hard} explicit frames (peak {hard.max():.2f})", "review": None}
            if n_soft >= 3:
                return {"fail": None, "review": f"nudity model: {n_soft} suggestive frames"}
            return {"fail": None, "review": None}
        except Exception as e:
            return {"fail": f"nudity model failed ({str(e)[:120]})", "review": None}
    skin = [_skin_ratio(f) for f in frames]
    many = sum(1 for s in skin if s >= 0.45)
    if many >= 4:
        return {"fail": None, "review": f"rough check: {many} frames are mostly skin (no model installed)"}
    return {"fail": None, "review": None}
