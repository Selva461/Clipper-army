"""Where is the camera in the vertical clip? Crop, zoom and layout tracking.

For sampled clip frames, ORB keypoints are matched against the source frame at the same stream
moment (from the audio alignment) and a similarity transform is fitted with RANSAC. Projecting
the whole source frame into the clip tells us the layout (fit band / full fill / split), and
projecting the clip back into the source tells us the crop window and zoom.
"""
from __future__ import annotations

import numpy as np

from .media import probe, read_frames


def _map_clip_to_src(t: float, segments: list[dict]) -> float | None:
    for s in segments:
        if s["clip_in"] <= t < s["clip_out"]:
            speed = (s["src_out"] - s["src_in"]) / max(1e-6, s["clip_out"] - s["clip_in"])
            return s["src_in"] + (t - s["clip_in"]) * speed
    return None  # unmatched audio here (inserted sound, or video we can't place by audio)


def layout_guess(band_h: float, band_y0: float, src_w: float) -> str:
    if band_h >= 0.85:
        return "fill"
    if band_h <= 0.45 and src_w >= 0.85:
        return "fit"
    if band_y0 >= 0.25 and 0.45 < band_h <= 0.8:
        return "split"
    return "custom"


def track_crops(clip_path, source_path, segments: list[dict], file_offset: float, fps: float = 2.0) -> list[dict]:
    import cv2

    ct, cframes = read_frames(clip_path, fps, 540)
    srcs = [m for m in (_map_clip_to_src(t, segments) for t in ct) if m is not None]
    if not srcs:
        return [{"t": round(float(t), 2), "ok": False} for t in ct]
    sinfo = probe(source_path)
    start = max(0.0, min(srcs) - file_offset - 1.0)
    # source frames at higher resolution than the clip frames: a 2-3x punch-in then still has
    # enough pixels to match, and ORB's 12-level pyramid covers the remaining scale gap
    st, sframes = read_frames(source_path, 4.0, min(1280, sinfo["width"] or 1280), start=start,
                              duration=max(srcs) - min(srcs) + 2.0)
    orb = cv2.ORB_create(3000, scaleFactor=1.2, nlevels=12)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    ch, cw = cframes.shape[1:3]
    sh, sw = sframes.shape[1:3] if len(sframes) else (0, 0)
    src_kp = {}
    out = []
    for t, cf in zip(ct, cframes):
        src_t = _map_clip_to_src(t, segments)
        rec = {"t": round(float(t), 2), "ok": False}
        if src_t is None or not len(sframes):
            out.append(rec)
            continue
        k = int(np.argmin(np.abs(st - (src_t - file_offset))))
        if k not in src_kp:
            src_kp[k] = orb.detectAndCompute(sframes[k], None)
        kp2, d2 = src_kp[k]
        kp1, d1 = orb.detectAndCompute(cf, None)
        if d1 is None or d2 is None or len(kp1) < 10 or len(kp2) < 10:
            out.append(rec)
            continue
        good = [m for m, n in (p for p in bf.knnMatch(d1, d2, k=2) if len(p) == 2) if m.distance < 0.75 * n.distance]
        if len(good) < 15:
            out.append(rec)
            continue
        p1 = np.float32([kp1[m.queryIdx].pt for m in good])
        p2 = np.float32([kp2[m.trainIdx].pt for m in good])
        M, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=5.0)
        if M is None or inl is None or inl.sum() < 12:
            out.append(rec)
            continue
        A = np.vstack([M, [0, 0, 1]])
        try:
            Ainv = np.linalg.inv(A)
        except np.linalg.LinAlgError:  # a degenerate match (scale ~0): skip this frame instead of crashing
            out.append(rec)
            continue
        # where does the whole source frame land in the clip?
        corners = np.array([[0, 0, 1], [sw, 0, 1], [sw, sh, 1], [0, sh, 1]], float).T
        pc = (Ainv @ corners)[:2]
        x0, x1 = np.clip([pc[0].min(), pc[0].max()], 0, cw)
        y0, y1 = np.clip([pc[1].min(), pc[1].max()], 0, ch)
        # which part of the source is visible in that band?
        vis = np.array([[x0, y0, 1], [x1, y0, 1], [x1, y1, 1], [x0, y1, 1]], float).T
        ps = (A @ vis)[:2]
        sx0, sx1 = np.clip([ps[0].min() / sw, ps[0].max() / sw], 0, 1)
        sy0, sy1 = np.clip([ps[1].min() / sh, ps[1].max() / sh], 0, 1)
        band_h, src_w, src_h = (y1 - y0) / ch, sx1 - sx0, max(1e-3, sy1 - sy0)
        rec.update(ok=True, inliers=int(inl.sum()), band=[round(y0 / ch, 3), round(y1 / ch, 3)],
                   src_rect=[round(sx0, 3), round(sy0, 3), round(src_w, 3), round(src_h, 3)],
                   zoom=round(1.0 / src_h, 2), cx=round((sx0 + sx1) / 2, 3), cy=round((sy0 + sy1) / 2, 3),
                   layout=layout_guess(band_h, y0 / ch, src_w))
        out.append(rec)
    return out


def crop_events(samples: list[dict], zoom_ratio: float = 1.35, move: float = 0.12) -> list[dict]:
    """Layout changes, punch-ins/outs and crop moves, comparing each matched sample with the last
    matched one (single unmatched samples are usually just feature-poor frames, so ignored)."""
    ev, last_ok, miss_run = [], None, 0
    for s in samples:
        if not s.get("ok"):
            miss_run += 1
            if miss_run == 2:
                ev.append({"t": s["t"], "type": "unmatched_frames",
                           "note": "frames not found in source (graphic/text card/other footage, or too feature-poor)"})
            continue
        miss_run = 0
        if last_ok:
            if s["layout"] != last_ok["layout"]:
                ev.append({"t": s["t"], "type": "layout_change", "from": last_ok["layout"], "to": s["layout"]})
            r = s["zoom"] / max(last_ok["zoom"], 1e-3)
            if r >= zoom_ratio or r <= 1 / zoom_ratio:
                ev.append({"t": s["t"], "type": "zoom_in" if r > 1 else "zoom_out",
                           "from": float(last_ok["zoom"]), "to": float(s["zoom"])})
            elif abs(s["cx"] - last_ok["cx"]) > move or abs(s["cy"] - last_ok["cy"]) > move:
                ev.append({"t": s["t"], "type": "crop_move", "to": [float(s["cx"]), float(s["cy"])]})
        last_ok = s
    return ev
