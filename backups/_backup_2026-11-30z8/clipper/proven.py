"""Proven moments: the moments other channels' biggest Shorts are built on, cut fresh from the stream.

Never their video. Their success only tells us WHERE in the stream the gold is:
  1. find the most-viewed recent Shorts about each streamer (YouTube search, sorted by views);
  2. fingerprint each Short's audio, in 4-second pieces (edits, zooms and meme sounds break one
     long match, but most pieces still match the stream);
  3. find where those pieces sit in the streamer's original stream (VOD fingerprints are cached,
     so one VOD is downloaded once no matter how many Shorts point into it);
  4. hand that stretch of the ORIGINAL stream to the normal pipeline: our own cut, look, captions.
Several Shorts landing on the same moment add their views together: that moment is proven famous.

Costs: one YouTube search per streamer per day (100 quota units of the 10,000 free daily), the
Shorts' audio (small), and each matched VOD's audio once (a few hundred MB for a long stream).
"""
from __future__ import annotations

import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import numpy as np

from .common import DATA_DIR, ClipperError, fmt_tc, utcnow
from . import fingerprint as fp

CACHE = DATA_DIR / "cache" / "vodprints"
DEFAULTS = {"enabled": True, "days": 7, "shorts_per_streamer": 8, "min_views": 50000, "vod_lookback_h": 72,
            "max_vods_per_short": 2, "boost": 1.4, "piece_s": 4.0}
_VOD_LOCKS: dict[str, threading.Lock] = {}
_VOD_FAILED: dict[str, str] = {}  # this run: VODs whose fingerprint failed (or are too long) -> never retried
_GUARD = threading.Lock()
_NEW_LEFT: list[int | None] = [None]  # this run: how many more uncached VODs may be fingerprinted (None = no limit)


class NewVodLimit(ClipperError):
    """This run already fingerprinted its max_new_vods long streams: the Short waits for the next run."""


def proven_cfg(cfg: dict) -> dict:
    return {**DEFAULTS, **(cfg.get("proven") or {})}


def pieces(bits: np.ndarray, piece_s: float = 4.0, step_s: float = 2.0) -> list[tuple[float, np.ndarray]]:
    n, st = int(piece_s * fp.FPS), int(step_s * fp.FPS)
    return [(i / fp.FPS, bits[i:i + n]) for i in range(0, max(1, len(bits) - n + 1), st) if len(bits[i:i + n]) == n]


def match_short(short_bits: np.ndarray, vod_bits: np.ndarray, piece_s: float = 4.0) -> dict | None:
    """Where a Short was shot in a stream: pieces that agree on one alignment (stream time minus Short
    time) within 1.5 s. Returns {"t0", "t1", "pieces", "matched", "ber"} in stream seconds, or None."""
    hits = []
    for t_short, pc in pieces(short_bits, piece_s):
        got = fp.locate(pc, vod_bits, min_overlap_s=piece_s * 0.9)
        if got:
            hits.append((t_short, got[0], got[1]))
    if not hits:
        return None
    shifts = np.array([v - s for s, v, _ in hits])
    best = max(range(len(hits)), key=lambda i: int(np.sum(np.abs(shifts - shifts[i]) < 1.5)))
    agree = [h for h in hits if abs((h[1] - h[0]) - shifts[best]) < 1.5]
    if len(agree) < 2:  # one lucky piece isn't proof
        return None
    lo, hi = min(v for _, v, _ in agree), max(v for _, v, _ in agree) + piece_s
    # jump cuts inside the Short shift the alignment: pieces landing just around the moment still belong to it
    agree += [h for h in hits if h not in agree and lo - 30 <= h[1] <= hi + 60]
    return {"t0": round(min(v for _, v, _ in agree), 2), "t1": round(max(v for _, v, _ in agree) + piece_s, 2),
            "pieces": len(pieces(short_bits, piece_s)), "matched": len(agree),
            "ber": round(float(np.mean([r for _, _, r in agree])), 3)}


def vod_bits(vod, work: Path, max_h: float | None = None) -> np.ndarray:
    """The whole VOD's fingerprint, cached (downloaded once, audio deleted right after)."""
    from .media import download
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{vod.platform}_{vod.vod_id}.npy"
    with _GUARD:
        lock = _VOD_LOCKS.setdefault(f.name, threading.Lock())
    with lock:  # two Shorts of the same stream: the second waits and reuses the print
        if f.exists():
            return np.load(f)
        if f.name in _VOD_FAILED:
            raise ClipperError(f"skipped (already failed this run: {_VOD_FAILED[f.name]})")
        if max_h and (vod.duration_s or 0) > max_h * 3600:
            _VOD_FAILED[f.name] = f"longer than {max_h:g} h"
            raise ClipperError(f"VOD is {vod.duration_s / 3600:.1f} h, longer than the {max_h:g} h limit (vod_radar_max_hours)")
        with _GUARD:
            if _NEW_LEFT[0] is not None:
                if _NEW_LEFT[0] <= 0:
                    raise NewVodLimit("new-stream limit for this run reached (proven.max_new_vods)")
                _NEW_LEFT[0] -= 1
        print(f"  proven: fingerprinting {vod.platform} VOD {vod.title[:50]} ({vod.duration_s / 3600:.1f} h, audio only)")
        audio = None
        try:
            audio = download(vod.url, work / f"vod_{vod.vod_id}", audio_only=True)
            bits = fp.of_stream(audio)
        except Exception as e:
            _VOD_FAILED[f.name] = f"{type(e).__name__}: {str(e)[:80]}"
            raise ClipperError(f"fingerprint failed: {_VOD_FAILED[f.name]}") from e
        finally:
            if audio:
                Path(audio).unlink(missing_ok=True)
        np.save(f, bits)
        return bits


def top_shorts(api, query: str, days: int, n: int, min_views: int, skip_channels: set[str]) -> list:
    since = utcnow() - timedelta(days=days)
    # one search per streamer per DAY (100 quota units each): later runs the same day reuse it, so
    # top-ups and many streamers don't eat the quota YouTube uploads need (1,600 units each)
    import json
    from datetime import date
    cache = CACHE.parent / f"shorts_search_{date.today().isoformat()}.json"
    try:
        seen = json.loads(cache.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    key = f"{query}|{days}|{n}"
    if key in seen:
        ids = seen[key]
    else:
        ids = api.search_short_ids(query, n * 2, since)
        seen[key] = ids
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(seen), encoding="utf-8")
        except OSError:
            pass
    posts = [api.to_post(v) for v in api.videos(ids)] if ids else []
    posts = [p for p in posts if (p.views or 0) >= min_views and p.creator not in skip_channels
             and (p.creator_name or "").lower() not in skip_channels]
    return sorted(posts, key=lambda p: -(p.views or 0))[:n]


def collect_proven_moments(cfg: dict, state: dict, streamers: dict, notes: list[str]) -> list[dict]:
    from .common import env
    from .media import download
    from .platforms.youtube import YouTubeAPI
    from .radar import fame_score
    from .stream_finder import candidate_vods
    pc = proven_cfg(cfg)
    if not pc["enabled"]:
        return []
    if not env("YOUTUBE_API_KEY"):
        notes.append("proven: YOUTUBE_API_KEY not set, skipped")
        return []
    api = YouTubeAPI()
    done = set(state.setdefault("shorts_done", []))
    skip = {c.lower() for c in cfg.get("own_channels") or []}
    work = DATA_DIR / "cache" / "proven_work"
    work.mkdir(parents=True, exist_ok=True)
    found: list[dict] = []
    lock = threading.Lock()

    def search(key: str) -> list[tuple]:
        s = streamers.get(key) or {}
        who = s.get("display") or key
        try:
            return [(key, s, who, p) for p in top_shorts(api, who, pc["days"], pc["shorts_per_streamer"],
                                                         pc["min_views"], skip) if p.post_id not in done]
        except Exception as e:  # noqa: BLE001
            with lock:
                notes.append(f"proven: Shorts search for {who} failed: {type(e).__name__}: {e}")
            return []

    def one_short(job: tuple) -> None:
        key, s, who, p = job
        hit, waits = None, False
        if time.time() > deadline:  # out of time: this Short is not marked done, so the next run tries it
            with lock:
                notes.append(f"proven: {p.url} waits for the next run (time limit)")
            return
        try:
            a = download(p.url, work / f"short_{p.post_id}", audio_only=True)
            sb = fp.of_file(a)
            Path(a).unlink(missing_ok=True)
            vods = candidate_vods(s, p.posted_at, pc["vod_lookback_h"], "auto", notes)[: pc["max_vods_per_short"]]
            for v in vods:
                if time.time() > deadline:
                    waits = True
                    break
                try:
                    bits = vod_bits(v, work, float(cfg.get("vod_radar_max_hours") or 0) or None)
                except NewVodLimit:
                    waits = True
                    continue
                except ClipperError as e:
                    with lock:
                        notes.append(f"proven: {v.url}: {e}")
                    continue
                got = match_short(sb, bits, pc["piece_s"])
                if got:
                    hit = (v, got)
                    break
        except (ClipperError, OSError, ValueError) as e:
            with lock:
                notes.append(f"proven: {p.url}: {e}")
            return
        with lock:
            if not hit:
                if waits:  # not checked against every stream yet: try it again next run (not marked done)
                    notes.append(f"proven: {p.url} waits for the next run (new-stream or time limit)")
                else:
                    state["shorts_done"].append(p.post_id)
                return
            state["shorts_done"].append(p.post_id)
            v, got = hit
            found.append({"streamer": who, "streamer_key": key, "stream_platform": v.platform,
                          "source_kind": "proven", "needs_judging": True, "vod_url": v.url, "vod_id": v.vod_id,
                          "t0": got["t0"], "t1": got["t1"], "views": p.views or 0, "titles": [p.caption.split("\n")[0]],
                          "shorts": [p.url], "source_date": v.started_at.date().isoformat() if v.started_at else None,
                          "match": got})
            print(f"  proven: {who} Short {p.views:,} views -> {v.platform} VOD at {fmt_tc(got['t0'])} "
                  f"({got['matched']}/{got['pieces']} pieces match)")

    keys = [k for k in cfg["streamers"] if k in streamers]
    cap = int(pc.get("max_streamers", 6))
    if cap and len(keys) > cap:  # a few streamers a day, in turn: keeps the YouTube quota for uploads
        from datetime import date
        start = (date.today().toordinal() * cap) % len(keys)
        keys = (keys[start:] + keys[:start])[:cap]
    deadline = time.time() + 60 * float(pc.get("time_limit_min") or 1e6)  # a top-up must not eat the evening
    mx = pc.get("max_new_vods")
    _NEW_LEFT[0] = None if mx is None else int(mx)
    with ThreadPoolExecutor(max_workers=max(1, int(cfg.get("workers", 3)))) as ex:
        jobs = [j for js in ex.map(search, keys) for j in js]
        # biggest Shorts first, all streamers mixed: they get the new-stream slots, and the downloads overlap
        list(ex.map(one_short, sorted(jobs, key=lambda j: -(j[3].views or 0))))
    _NEW_LEFT[0] = None
    shutil.rmtree(work, ignore_errors=True)

    # several Shorts of one moment = one moment with their views added up
    merged: list[dict] = []
    for f in sorted(found, key=lambda f: -f["views"]):
        same = next((m for m in merged if m["vod_id"] == f["vod_id"] and abs(m["t0"] - f["t0"]) < 60), None)
        if same:
            same.update(views=same["views"] + f["views"], titles=same["titles"] + f["titles"],
                        shorts=same["shorts"] + f["shorts"], t0=min(same["t0"], f["t0"]), t1=max(same["t1"], f["t1"]))
        else:
            merged.append(dict(f))
    pad = cfg.get("judge_pad_s", 25)
    out = []
    for f in merged:
        t = f["t0"] + 0.75 * (f["t1"] - f["t0"])  # the payoff sits late in a Short; the judge refines it
        out.append({k: f[k] for k in ("streamer", "streamer_key", "stream_platform", "source_kind", "needs_judging",
                                      "vod_url", "vod_id", "source_date")}
                   | {"score": round(fame_score(f["views"], len(f["shorts"])) * pc["boost"], 2),
                      "fame": {"views": f["views"], "shorts": len(f["shorts"])}, "crowd_titles": f["titles"],
                      "proven_from": f["shorts"], "type": None, "t": t, "timestamp": fmt_tc(t), "clip_start": f["t0"],
                      "window": [max(0.0, f["t0"] - pad), f["t1"] + pad / 2], "search": [max(0.0, f["t0"] - 5), f["t1"] + 5]})
    if found:
        notes.append(f"proven: {len(out)} moment(s) located from {len(found)} top Short(s)")
    return out
