"""Audio alignment: for every moment of a clip, where did it come from in the stream?

Method (classic, no ML):
  1. Log-energy in 24 log-spaced bands, 50 frames/s, high-passed in time + z-normalized
     (robust to volume changes and re-encoding).
  2. Slide 1.5 s windows of the clip over the source with normalized cross-correlation (FFT).
     A window counts as matched only if its peak is far above the noise (z-score).
  3. Viterbi over candidate offsets + an "unmatched" state gives frame-accurate segments:
     kept / cut / jumped back (reorder or replay) / unmatched (inserted SFX, music, memes).
  4. Optional speed search (clippers often speed up 1.1-1.25x).

Limits: pitch-shifted speedups and audio fully covered by music won't align. The
unmatched regions tell you where that happened.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

SR = 16000
FPS = 50


# ------------------------------------------------------------------------ features
def _band_matrix(win: int, sr: int, n_bands: int, fmin: float, fmax: float) -> np.ndarray:
    freqs = np.fft.rfftfreq(win, 1.0 / sr)
    edges = np.geomspace(fmin, min(fmax, sr / 2 * 0.95), n_bands + 1)
    M = np.zeros((len(freqs), n_bands), np.float32)
    for b in range(n_bands):
        sel = (freqs >= edges[b]) & (freqs < edges[b + 1])
        if not sel.any():
            sel[np.argmin(np.abs(freqs - (edges[b] + edges[b + 1]) / 2))] = True
        M[sel, b] = 1.0
    return M


def _win_hop(sr: int, fps: int) -> tuple[int, int]:
    hop = int(round(sr / fps))
    win = 1
    while win < 2 * hop:
        win *= 2
    return win, hop


def band_features(audio: np.ndarray, sr: int = SR, fps: int = FPS, n_bands: int = 24,
                  fmin: float = 80.0, fmax: float = 7000.0) -> np.ndarray:
    """Raw log10 band energies, shape (frames, bands). Frame i starts at i/fps seconds."""
    win, hop = _win_hop(sr, fps)
    audio = np.asarray(audio, np.float32)
    if len(audio) < win:
        audio = np.pad(audio, (0, win - len(audio)))
    frames = np.lib.stride_tricks.sliding_window_view(audio, win)[::hop]
    window = np.hanning(win).astype(np.float32)
    M = _band_matrix(win, sr, n_bands, fmin, fmax)
    out = np.empty((len(frames), n_bands), np.float32)
    for s in range(0, len(frames), 4096):
        p = np.abs(np.fft.rfft(frames[s:s + 4096] * window, axis=1)) ** 2
        out[s:s + 4096] = np.log10(p.astype(np.float32) @ M + 1e-10)
    return out


def stream_features(blocks, sr: int = SR, fps: int = 10, n_bands: int = 12) -> np.ndarray:
    """band_features over an iterator of audio blocks (multi-hour VODs), frame-continuous."""
    win, hop = _win_hop(sr, fps)
    carry = np.zeros(0, np.float32)
    feats = []
    for blk in blocks:
        buf = np.concatenate([carry, blk])
        n = (len(buf) - win) // hop + 1 if len(buf) >= win else 0
        if n > 0:
            feats.append(band_features(buf[: (n - 1) * hop + win], sr, fps, n_bands))
            carry = buf[n * hop:]
        else:
            carry = buf
    return np.vstack(feats) if feats else np.zeros((0, n_bands), np.float32)


def whiten(F: np.ndarray, fps: int = FPS, smooth_s: float = 1.0) -> np.ndarray:
    """Remove slow loudness trends per band, then z-normalize each band."""
    k = max(3, int(fps * smooth_s) | 1)
    pad = k // 2
    Fp = np.pad(F.astype(np.float64), ((pad, pad), (0, 0)), mode="edge")
    cs = np.vstack([np.zeros((1, F.shape[1])), np.cumsum(Fp, 0)])
    G = F - (cs[k:] - cs[:-k])[: len(F)] / k
    G = (G - G.mean(0)) / (G.std(0) + 1e-6)
    return G.astype(np.float32)


def fingerprint(F: np.ndarray, fps: int = FPS, env_weight: float = 2.0) -> np.ndarray:
    """Matching features: spectral *shape* per frame (frame loudness removed, no temporal
    smoothing so nothing leaks across cuts) + one high-passed loudness channel. Shape is far
    more distinctive than loudness alone (in tests: 2-3x larger peak margin)."""
    S = F - F.mean(1, keepdims=True)
    S = (S - S.mean(0)) / (S.std(0) + 1e-6)
    env = whiten(F, fps).mean(1, keepdims=True)
    return np.hstack([S, env / (env.std() + 1e-6) * env_weight]).astype(np.float32)


def local_corr(A: np.ndarray, B: np.ndarray, w: int) -> np.ndarray:
    """Pearson correlation of A and B (T x D) over a sliding window of w frames, per frame.
    Rows of B that are NaN (out of range) give -1."""
    bad = np.isnan(B).any(1)
    B = np.where(np.isnan(B), 0.0, B)
    T = len(A)

    def wsum(X):
        cs = np.vstack([np.zeros((1,) + X.shape[1:]), np.cumsum(X, 0)])
        lo = np.clip(np.arange(T) - w // 2, 0, T)
        hi = np.clip(np.arange(T) + w // 2 + 1, 0, T)
        return cs[hi] - cs[lo], (hi - lo)[:, None]

    (SA, n), (SB, _), (SAB, _), (SAA, _), (SBB, _) = (wsum(A), wsum(B), wsum(A * B), wsum(A * A), wsum(B * B))
    cov = (SAB - SA * SB / n).sum(1)
    va = (SAA - SA * SA / n).sum(1)
    vb = (SBB - SB * SB / n).sum(1)
    r = cov / np.sqrt(np.maximum(va * vb, 1e-12))
    badw, _ = wsum(bad.astype(float)[:, None])
    r[badw[:, 0] > 0] = -1.0
    return r


def resample_time(F: np.ndarray, factor: float) -> np.ndarray:
    """Stretch a feature sequence in time by `factor` (undo a clip speed-up)."""
    if abs(factor - 1.0) < 1e-6 or len(F) < 2:
        return F
    n = len(F)
    x = np.linspace(0, n - 1, int(round(n * factor)))
    i0 = np.floor(x).astype(int)
    i1 = np.minimum(i0 + 1, n - 1)
    w = (x - i0)[:, None]
    return (F[i0] * (1 - w) + F[i1] * w).astype(np.float32)


# ---------------------------------------------------------------------- matching
class RefIndex:
    """Pre-computed FFT of the reference so thousands of window searches stay cheap."""

    def __init__(self, ref: np.ndarray, max_query: int):
        self.n, B = ref.shape
        r = ref.astype(np.float64)
        self.nfft = 1 << int(np.ceil(np.log2(max(2, self.n + max_query))))
        self.R = np.fft.rfft(r, n=self.nfft, axis=0)
        z = np.zeros((1, B))
        self.cs1 = np.vstack([z, np.cumsum(r, 0)])
        self.cs2 = np.vstack([z, np.cumsum(r * r, 0)])

    def ncc(self, q: np.ndarray) -> np.ndarray:
        """Normalized cross-correlation of query q (m x B) at every reference offset."""
        m = len(q)
        if m < 2 or m > self.n:
            return np.zeros(0)
        qz = q.astype(np.float64) - q.mean(0)
        qn = np.sqrt((qz * qz).sum())
        if qn < 1e-9:
            return np.zeros(self.n - m + 1)
        Q = np.fft.rfft(qz[::-1], n=self.nfft, axis=0)
        num = np.fft.irfft((self.R * Q).sum(1), n=self.nfft)[m - 1:self.n]  # bands summed in freq domain
        S1 = self.cs1[m:] - self.cs1[:-m]
        S2 = self.cs2[m:] - self.cs2[:-m]
        var = np.maximum((S2 - S1 * S1 / m).sum(1), 1e-9)
        return num / (qn * np.sqrt(var))


@dataclass
class Match:
    t_clip: float
    t_ref: float | None
    score: float
    margin: float


def peak(c: np.ndarray, guard: int) -> tuple[int, float, float]:
    """Best offset, its score, and margin over the best score outside +-guard frames."""
    k = int(np.argmax(c))
    best = float(c[k])
    mask = np.ones(c.size, bool)
    mask[max(0, k - guard):k + guard + 1] = False
    second = float(c[mask].max()) if mask.any() else -1.0
    return k, best, best - second


def match_windows(clip_F: np.ndarray, ref_F: np.ndarray, fps: int = FPS, win_s: float = 1.5,
                  hop_s: float = 0.25, min_score: float = 0.3, min_margin: float = 0.12) -> list[Match]:
    m = max(4, int(round(win_s * fps)))
    h = max(1, int(round(hop_s * fps)))
    if len(clip_F) < m or len(ref_F) < m:
        return []
    idx = RefIndex(ref_F, m)
    last = len(clip_F) - m
    starts = list(range(0, last + 1, h))
    if starts[-1] != last:
        starts.append(last)
    out = []
    for s in starts:
        c = idx.ncc(clip_F[s:s + m])
        if c.size == 0:
            out.append(Match(s / fps, None, 0.0, 0.0))
            continue
        k, best, margin = peak(c, guard=fps)
        ok = best >= min_score and margin >= min_margin
        out.append(Match(s / fps, k / fps if ok else None, best, margin))
    return out


def candidate_offsets(matches: list[Match], win_s: float, tol: float = 0.12) -> list[dict]:
    """Group consecutive matched windows with the same offset -> candidate segments."""
    groups: list[dict] = []
    cur = None
    for mt in matches:
        if mt.t_ref is None:
            continue
        off = mt.t_ref - mt.t_clip
        if cur and abs(off - cur["offs"][-1]) <= tol and mt.t_clip - cur["last"] <= win_s:
            cur["offs"].append(off)
            cur["last"] = mt.t_clip
        else:
            cur = {"first": mt.t_clip, "last": mt.t_clip, "offs": [off]}
            groups.append(cur)
    return [{"offset": float(np.median(g["offs"])), "clip_in": g["first"], "clip_out": g["last"] + win_s,
             "n": len(g["offs"])} for g in groups if len(g["offs"]) >= 2]


def _smooth(x: np.ndarray, k: int = 5) -> np.ndarray:
    return np.convolve(x, np.ones(k) / k, mode="same") if len(x) >= k else x


# ----------------------------------------------------------------------- segments
@dataclass
class Segment:
    clip_in: float
    clip_out: float
    src_in: float
    src_out: float
    offset: float
    sim: float

    def as_dict(self) -> dict:
        return {k: round(v, 3) for k, v in asdict(self).items()}


def merge_candidates(cands: list[dict], reach_s: float = 2.0) -> list[dict]:
    """Merge near-identical offsets (the same source run found twice)."""
    merged: list[dict] = []
    for c in sorted(cands, key=lambda c: c["clip_in"]):
        for mm in merged:
            if abs(mm["offset"] - c["offset"]) < 0.08 and c["clip_in"] <= mm["clip_out"] + reach_s:
                mm["clip_out"] = max(mm["clip_out"], c["clip_out"])
                mm["clip_in"] = min(mm["clip_in"], c["clip_in"])
                break
        else:
            merged.append(dict(c))
    return merged


def viterbi_segments(clip_F: np.ndarray, ref_F: np.ndarray, cands: list[dict], fps: int = FPS,
                     unmatched_level: float = 0.3, switch_penalty: float = 3.0, reach_s: float = 2.0,
                     corr_win_s: float = 0.4, min_seg_s: float = 0.2) -> tuple[list[Segment], list[dict]]:
    """Frame-accurate labelling: each clip frame -> one candidate offset, or 'unmatched'.
    Emission = local Pearson correlation (0.4 s) between clip and source under that offset."""
    T = len(clip_F)
    if T == 0:
        return [], []
    merged = merge_candidates(cands, reach_s)
    K = len(merged)
    E = np.full((K + 1, T), -np.inf)
    E[K] = unmatched_level
    w = max(3, int(corr_win_s * fps) | 1)
    for k, c in enumerate(merged):
        lo = max(0, int((c["clip_in"] - reach_s) * fps))
        hi = min(T, int((c["clip_out"] + reach_s) * fps) + 1)
        f = np.arange(lo, hi)
        r = f + int(round(c["offset"] * fps))
        ok = (r >= 0) & (r < len(ref_F))
        B = np.full((len(f), ref_F.shape[1]), np.nan)
        B[ok] = ref_F[r[ok]]
        E[k, lo:hi] = local_corr(clip_F[lo:hi].astype(np.float64), B, w)
    # Viterbi (maximize emissions - switch_penalty * switches)
    S = K + 1
    score = E[:, 0].copy()
    back = np.zeros((S, T), np.int32)
    for t in range(1, T):
        best_prev = int(np.argmax(score))
        stay = score
        switch = score[best_prev] - switch_penalty
        take_switch = switch > stay
        back[:, t] = np.where(take_switch, best_prev, np.arange(S))
        score = np.where(take_switch, switch, stay) + E[:, t]
    state = np.zeros(T, np.int32)
    state[-1] = int(np.argmax(score))
    for t in range(T - 1, 0, -1):
        state[t - 1] = back[state[t], t]
    # runs -> segments / unmatched
    segs: list[Segment] = []
    unmatched: list[dict] = []
    start = 0
    for t in range(1, T + 1):
        if t == T or state[t] != state[start]:
            k = int(state[start])
            a, b = start / fps, t / fps
            if k == K or (b - a) < min_seg_s:
                if unmatched and abs(unmatched[-1]["clip_out"] - a) < 1e-6:
                    unmatched[-1]["clip_out"] = b
                else:
                    unmatched.append({"clip_in": a, "clip_out": b})
            else:
                off = merged[k]["offset"]
                segs.append(Segment(a, b, a + off, b + off, off, float(np.mean(E[k, start:t]))))
            start = t
    unmatched = [u for u in unmatched if u["clip_out"] - u["clip_in"] >= min_seg_s]
    return segs, unmatched


def classify_transitions(segs: list[Segment], tol: float = 0.15, speed: float = 1.0) -> list[dict]:
    """cut = source skipped forward; replay = source already shown is shown again;
    reorder = jumps back to source not shown yet (the clip showed a later moment first);
    continuous = same source run, only interrupted by unmatched audio (silence, overlaid SFX)."""
    events = []
    if segs and segs[0].src_in > min(s.src_in for s in segs) + tol:
        events.append({"type": "cold_open", "at_clip": 0.0,
                       "note": "clip opens on a later moment of the stream, then goes back to the setup"})
    for i, (a, b) in enumerate(zip(segs, segs[1:])):
        expected = a.src_out + (b.clip_in - a.clip_out) * speed  # where the source would be with no cut
        if abs(b.src_in - expected) <= tol:
            events.append({"type": "continuous", "at_clip": round(b.clip_in, 2),
                           "note": "same source run; the gap is unmatched audio (silence or overlaid sound)"})
            continue
        gap = b.src_in - a.src_out
        if gap > tol:
            events.append({"type": "cut", "at_clip": round(b.clip_in, 2),
                           "removed_src": [round(a.src_out, 2), round(b.src_in, 2)], "removed_s": round(gap, 2)})
        elif gap < -tol:
            shown = any(min(b.src_out, e.src_out) - max(b.src_in, e.src_in) > tol for e in segs[: i + 1])
            events.append({"type": "replay" if shown else "reorder", "at_clip": round(b.clip_in, 2),
                           "jump_back_s": round(-gap, 2),
                           "note": "content shown again (instant replay / repeat)" if shown
                           else "jumps back to unseen earlier footage (setup after a flash-forward)"})
        else:
            events.append({"type": "continuous", "at_clip": round(b.clip_in, 2),
                           "note": "same source run, interrupted by inserted audio"})
    return events


def merge_continuous(segs: list[Segment], tol: float = 0.15, speed: float = 1.0, max_gap_s: float = 3.0) -> list[Segment]:
    """Join pieces of one source run that were split only by unmatched audio (e.g. a silent pause)."""
    out: list[Segment] = []
    for s in segs:
        if out:
            a = out[-1]
            expected = a.src_out + (s.clip_in - a.clip_out) * speed
            if abs(s.src_in - expected) <= tol and s.clip_in - a.clip_out <= max_gap_s:
                out[-1] = Segment(a.clip_in, s.clip_out, a.src_in, s.src_out, a.offset, (a.sim + s.sim) / 2)
                continue
        out.append(s)
    return out


# --------------------------------------------------------------------------- api
def estimate_speed(clip_F: np.ndarray, ref_F: np.ndarray, fps: int = FPS,
                   candidates: tuple[float, ...] = (1.0, 1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.5)) -> tuple[float, float]:
    m = int(3.0 * fps)
    idx = RefIndex(ref_F, int(m * 1.0) + 1)
    best = (1.0, -1.0)
    for f in candidates:
        G = resample_time(clip_F, f)
        if len(G) < m:
            continue
        scores = [idx.ncc(G[s:s + m]).max() for s in np.linspace(0, len(G) - m, 8).astype(int)]
        sc = float(np.median(scores)) if scores else -1.0
        if sc > best[1] + 0.02:  # prefer 1.0x unless another speed is clearly better
            best = (f, sc)
    return best


def align_audio(clip_audio: np.ndarray, ref_audio: np.ndarray, sr: int = SR, fps: int = FPS,
                ref_offset: float = 0.0, speeds: tuple[float, ...] | None = (1.0, 1.1, 1.2, 1.25),
                win_s: float = 1.5, hop_s: float = 0.25) -> dict:
    """Align a clip to a source window. Source times are returned in stream time
    (ref_offset = stream time where the source file starts)."""
    cF = fingerprint(band_features(clip_audio, sr, fps), fps)
    rF = fingerprint(band_features(ref_audio, sr, fps), fps)
    speed, speed_score = estimate_speed(cF, rF, fps, speeds) if speeds else (1.0, None)
    G = resample_time(cF, speed)
    matches = match_windows(G, rF, fps, win_s=win_s, hop_s=hop_s)
    cands = candidate_offsets(matches, win_s)
    segs, unmatched = viterbi_segments(G, rF, cands, fps)
    # second pass: short pieces (< window length, e.g. a 0.8 s replay) inside unmatched gaps
    short_w, extra = win_s / 2, []
    for u in unmatched:
        a = max(0, int((u["clip_in"] - 0.25) * fps))
        b = min(len(G), int((u["clip_out"] + 0.25) * fps))
        if (b - a) / fps < short_w + 0.1:
            continue
        sub = match_windows(G[a:b], rF, fps, win_s=short_w, hop_s=hop_s / 2, min_margin=0.15)
        for c in candidate_offsets(sub, short_w):
            c["offset"] -= a / fps
            c["clip_in"] += a / fps
            c["clip_out"] += a / fps
            extra.append(c)
    if extra:
        segs, unmatched = viterbi_segments(G, rF, cands + extra, fps)
    segs = merge_continuous(segs)  # in resampled time the source runs at 1x
    unmatched = [u for u in unmatched if not any(s.clip_in < (u["clip_in"] + u["clip_out"]) / 2 < s.clip_out for s in segs)]
    for s in segs:  # back to real clip time + stream time
        s.clip_in, s.clip_out = s.clip_in / speed, s.clip_out / speed
        s.src_in, s.src_out = s.src_in + ref_offset, s.src_out + ref_offset
        s.offset = s.src_in - s.clip_in
    for u in unmatched:
        u["clip_in"], u["clip_out"] = round(u["clip_in"] / speed, 3), round(u["clip_out"] / speed, 3)
    clip_dur = len(clip_audio) / sr
    covered = sum(s.clip_out - s.clip_in for s in segs)
    return {
        "speed": speed, "speed_score": speed_score, "clip_duration": round(clip_dur, 3),
        "coverage": round(covered / clip_dur, 3) if clip_dur else 0.0,
        "segments": [s.as_dict() for s in segs], "unmatched": unmatched,
        "events": classify_transitions(segs),
        "matched_windows": sum(1 for m in matches if m.t_ref is not None), "windows": len(matches),
    }


def locate(clip_F: np.ndarray, ref_F: np.ndarray, fps: int, win_s: float = 4.0, n_windows: int = 8,
           min_margin: float = 0.12) -> dict | None:
    """Coarse search of a clip inside a long VOD (features from fingerprint()).
    Returns the earliest confident source time and the hits that support it."""
    m = int(win_s * fps)
    if len(clip_F) < m or len(ref_F) < m:
        return None
    idx = RefIndex(ref_F, m)
    hits = []
    for s in np.unique(np.linspace(0, len(clip_F) - m, n_windows).astype(int)):
        c = idx.ncc(clip_F[s:s + m])
        k, best, margin = peak(c, guard=fps * 2)
        if margin >= min_margin and best >= 0.3:
            hits.append({"clip_t": s / fps, "src_t": k / fps, "score": best, "margin": margin})
    if not hits:
        return None
    # cluster on the source position (clips cut within a short span of the stream)
    hits.sort(key=lambda h: h["src_t"])
    clusters, cur = [], [hits[0]]
    for h in hits[1:]:
        if h["src_t"] - cur[-1]["src_t"] <= 120:
            cur.append(h)
        else:
            clusters.append(cur)
            cur = [h]
    clusters.append(cur)
    best = max(clusters, key=lambda c: (len(c), sum(h["margin"] for h in c)))
    return {"earliest_src": min(h["src_t"] - h["clip_t"] for h in best),
            "latest_src": max(h["src_t"] + win_s for h in best), "hits": best, "clusters": len(clusters)}
