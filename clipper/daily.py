"""The daily autopilot — what the scheduled task runs every morning.

For each streamer on your watchlist it collects candidate moments from these sources (config/daily.json
"sources"), cheapest and most crowd-proven first:

  crowd_clips    Twitch / Kick: the most-viewed viewer clips of the last ~30 h. The audience already
                 scanned the whole stream for us; clips of the same moment are merged and ranked by views.
  most_replayed  YouTube: the "Most Replayed" peaks of the streamer's recent live VODs.
  vod_radar      the full Moment Radar over a VOD (chat + emotes + clips + loudness) — slower, used as
                 the fallback for streamers the crowd sources found nothing for (or "always").
  live           moments the live watcher already cut from the rolling buffer.
  trending       (off by default) clips of the streamer going viral on TikTok/IG/YouTube right now
                 -> original VOD + timestamp -> our own cut. Costs Apify credits / YouTube quota.
  archive        all-time favourites from OLD streams: Twitch/Kick most-viewed clips ever, and the
                 Most Replayed peaks + liked timestamp comments of the streamer's most-viewed past
                 YouTube livestreams. Gets its own daily slot ("archive.per_day") and fills the
                 day when the fresh sources come up short ("archive.fill_when_quiet").

Every crowd/replay/trending candidate is a WINDOW: only its audio is downloaded, the radar judge
pins the reaction and pulls the quote, then only the final cut window is downloaded as video.
Then: cut with the editor rules + your taste profile -> YouTube Shorts and Instagram Reels versions
-> QA -> posts/<date>/ with titles, captions, hashtags, credit lines and a checklist.
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

from .common import (DATA_DIR, ROOT, ClipperError, env, fmt_tc, iso, load_config, parse_dt, parse_tc, read_json, slug, utcnow,
                     write_json, write_text)

STATE = DATA_DIR / "daily_state.json"
DEFAULT_SOURCES = ["proven", "crowd_clips", "most_replayed", "vod_radar"]
ARCHIVE_DEFAULTS = {"enabled": True, "per_day": 1, "share": 0.2, "fill_when_quiet": True, "skip_most_viewed": 0,
                    "max_candidates_per_streamer": 6, "youtube_top_vods": 10, "min_age_days": 7, "cache_days": 7}


def load_state() -> dict:
    return read_json(STATE) if STATE.exists() else {"vods_done": [], "moments_done": []}


def moment_key(m: dict) -> str:
    t = m.get("stakes_t") or m.get("timestamp") or "0"
    src = m.get("vod_id") or m.get("file") or m.get("clip_url") or m.get("streamer")
    return f"{src}@{int(parse_tc(t) // 30)}"


def precheck(moments: list[dict], state: dict, notes: list[str]) -> list[dict]:
    """Cheap checks BEFORE anything is downloaded: within 60 s of a moment already made, a hate slur in
    the viewers' titles, a gambling title (slots / casino) or a TV sports broadcast -> dropped (Avles 30 Nov)."""
    from .platforms.base import is_gambling
    from .safety import slur, tv_broadcast
    done = set(state.get("moments_done") or [])
    out, why = [], {}
    for m in moments:
        src, _, b = moment_key(m).rpartition("@")
        titles = " | ".join([m.get("hook") or "", m.get("vod_title") or ""] + list(m.get("crowd_titles") or []))
        r = ("made" if any(f"{src}@{int(b) + d}" in done for d in (-2, -1, 1, 2)) else
             "slur" if slur(titles) else "gambling" if is_gambling(titles) else
             "TV sports" if tv_broadcast(titles) else None)
        if r:
            why[r] = why.get(r, 0) + 1
        else:
            out.append(m)
    if why:
        notes.append("before download: skipped " + ", ".join(f"{n} ({r})" for r, n in why.items()))
    return out


GATE_PROMPT = ("You pick livestream moments for short clips aimed at people who have never watched this streamer. "
               "For each numbered moment decide: would a stranger get it with no context, and is there a clear angle "
               "(a stake, a turn, a reaction) a hook can name? Then rank the ones that pass, best first, comparing "
               "them head to head. Use only the facts given. Reply only JSON: "
               '{"rank": [ids best first], "drop": {"id": "short reason"}}')


def ai_gate(moments: list[dict], notes: list[str], most: int = 20) -> list[dict]:
    """ONE AI call over today's shortlist (Meta 4.2 + Gemini rerank, 30 Nov): moments a stranger wouldn't get
    are dropped, the rest re-ordered best first. No AI, an error or a bad answer = the list unchanged."""
    from .llm import ask, available, parse_json
    if len(moments) < 2 or not available():
        return moments
    head, tail = moments[:most], moments[most:]
    facts = "\n".join(f"{i}. {m.get('streamer')} ({m.get('type') or '?'}): hook {m.get('hook') or '-'} | "
                      f"said {(m.get('quote') or '-')[:100]} | viewers called it: "
                      f"{'; '.join((m.get('crowd_titles') or [])[:3])[:200] or '-'}" for i, m in enumerate(head))
    try:
        got = parse_json(ask(GATE_PROMPT, facts, max_tokens=300)) or {}
        rank = [int(i) for i in got.get("rank") or [] if 0 <= int(i) < len(head)]
        drop = {int(k): str(v)[:60] for k, v in (got.get("drop") or {}).items() if 0 <= int(k) < len(head)}
    except Exception as e:  # noqa: BLE001 - the gate is a helper: never lose the day's list over it
        notes.append(f"AI gate skipped ({str(e)[:80]})")
        return moments
    if len(drop) > len(head) // 2:  # a gate that throws out most of the day is wrong, not strict
        notes.append(f"AI gate ignored: it wanted to drop {len(drop)} of {len(head)}")
        drop = {}
    order = list(dict.fromkeys([i for i in rank if i not in drop] + [i for i in range(len(head)) if i not in drop]))
    if drop:
        notes.append("AI gate dropped: " + "; ".join(f"{head[i].get('streamer')} ({why})" for i, why in drop.items()))
    return [head[i] for i in order] + tail


def _display(s: dict, key: str) -> str:
    return s.get("display", key)


# ------------------------------------------------------------------- sources
def collect_crowd_moments(cfg: dict, state: dict, streamers: dict, notes: list[str]) -> list[dict]:
    from .platforms import stream_source
    from .radar import cluster_clips
    from .stream_finder import KEYS_NEEDED, channels_of
    out = []
    for key in cfg["streamers"]:
        s = streamers.get(key) or {}
        for plat, handle in channels_of(s).items():
            if plat not in ("twitch", "kick"):
                continue
            if any(not env(k) for k in KEYS_NEEDED[plat]):
                notes.append(f"{plat} keys not set: skipped crowd clips for {_display(s, key)}")
                continue
            try:
                clips = stream_source(plat).top_clips(handle, hours=max(cfg["lookback_hours"], cfg.get("crowd_lookback_hours", 0)))
            except ClipperError as e:
                notes.append(f"crowd clips {plat}/{handle}: {e}")
                continue
            groups = cluster_clips(clips)
            top = max((g["views"] for g in groups), default=0)
            floor = max(cfg.get("min_crowd_views", 100), cfg.get("min_share_of_top", 0.05) * top)
            # 3+ different viewers clipping the same 60 s = a moment, whatever its views (Avles 30 Nov)
            crowd = int(cfg.get("cluster_min_clippers", 3))
            keep = [g for g in groups if g["views"] >= floor or g.get("clippers", 0) >= crowd]
            weak = len(groups) - len(keep)
            if weak:
                notes.append(f"{_display(s, key)} {plat}: skipped {weak} weak crowd moment(s) under {int(floor)} views")
            per = cfg["clips_per_day"] if allocation(cfg) == "merit" else cfg.get("max_clips_per_streamer", 3)
            for cl in keep[: per * 2]:
                out.append(clip_moment(cl, clips, plat, s, key, cfg, "crowd_clips"))
    return out


def clip_moment(cl: dict, clips: list[dict], plat: str, s: dict, key: str, cfg: dict, kind: str) -> dict:
    """One cluster of viewer clips -> a candidate window (VOD time), or the clip itself when the VOD is gone."""
    from .radar import fame_score
    vod_url = None
    if cl["video_id"]:
        vod_url = (f"https://www.twitch.tv/videos/{cl['video_id']}" if plat == "twitch"
                   else next((c.get("vod_url") for c in clips if c.get("video_id") == cl["video_id"]), None))
    created = next((c.get("created_at") for c in clips if c.get("url") == cl["urls"][0]), None)
    m = {"streamer": _display(s, key), "streamer_key": key, "stream_platform": plat, "source_kind": kind,
         "needs_judging": True, "score": fame_score(cl["views"], cl["n_clips"]),
         "fame": {"views": cl["views"], "clips": cl["n_clips"]}, "crowd_titles": cl["titles"],
         "clip_url": cl["urls"][0], "type": None, "source_date": (created or "")[:10] or None}
    if vod_url and cl["t"] is not None:
        pad = cfg.get("judge_pad_s", 25)
        m.update(vod_url=vod_url, vod_id=cl["video_id"], t=cl["t"], timestamp=fmt_tc(cl["t"]), clip_start=cl["t0"],
                 window=[max(0.0, cl["t0"] - pad), cl["t1"] + pad / 2], search=[max(0.0, cl["t0"] - 5), cl["t1"] + 5])
    else:  # VOD gone or not archived yet: the viewer clip itself is the source
        m.update(t=None, timestamp=None, window=None)
    return m


def collect_replay_moments(cfg: dict, state: dict, streamers: dict, notes: list[str]) -> list[dict]:
    from .radar import heatmap_peaks, youtube_heatmap
    from .stream_finder import candidate_vods, channels_of
    out = []
    for key in cfg["streamers"]:
        s = streamers.get(key) or {}
        if "youtube" not in channels_of(s):
            continue
        # long streams from the last 1-3 days: Most Replayed only appears once a VOD has had a day of views
        hours = max(cfg["lookback_hours"], cfg.get("replay_lookback_hours", 0))
        for v in candidate_vods(s, None, hours, "youtube", notes)[: int(cfg.get("replay_max_vods", 2))]:
            hm = youtube_heatmap(v.url)
            if not hm:
                notes.append(f"no Most Replayed yet for {v.url} (YouTube shows it only once a video has enough views)")
                continue
            for p in heatmap_peaks(hm, top=cfg.get("max_clips_per_vod", 3)):
                a, b = p["start"], p["end"]
                if b - a > 420:  # never judge more than ~7 minutes of audio per peak
                    mid = (a + b) / 2
                    a, b = mid - 210, mid + 210
                out.append({"streamer": _display(s, key), "streamer_key": key, "stream_platform": "youtube",
                            "source_kind": "most_replayed", "needs_judging": True, "vod_url": v.url, "vod_id": v.vod_id,
                            "vod_title": v.title, "t": (a + b) / 2, "timestamp": fmt_tc((a + b) / 2),
                            "window": [max(0.0, a - 10), b + 10], "search": [a, b],
                            "score": round(10 * p["value"], 2), "fame": {"most_replayed": round(p["value"], 2)}, "type": None})
    return out


def collect_vod_moments(cfg: dict, state: dict, streamers: dict, notes: list[str], only: set[str] | None = None) -> list[dict]:
    from .scout import scan_vod
    from .stream_finder import candidate_vods
    out = []
    for key in cfg["streamers"]:
        if only is not None and key not in only:
            continue
        s = streamers.get(key)
        if not s:
            notes.append(f"streamer '{key}' missing from config/streamers.json")
            continue
        vods = [v for v in candidate_vods(s, None, cfg["lookback_hours"], "auto", notes) if v.vod_id not in state["vods_done"]]
        seen = set()
        for v in vods[:2]:
            if (v.title, round(v.duration_s, -2)) in seen:  # multistream duplicate of the same broadcast
                continue
            seen.add((v.title, round(v.duration_s, -2)))
            if v.duration_s > cfg.get("vod_radar_max_hours", 8) * 3600:
                notes.append(f"vod_radar skipped {v.url}: {v.duration_s / 3600:.1f} h > vod_radar_max_hours "
                             "(crowd clips / Most Replayed cover long streams more cheaply)")
                continue
            print(f"\n  radar: {_display(s, key)} — {v.platform} VOD {v.title[:60]} ({fmt_tc(v.duration_s, 0)})")
            try:
                ms = scan_vod(v.url, streamer=_display(s, key), stream_platform=v.platform,
                              top=cfg["max_clips_per_vod"] * 2, use_llm=cfg.get("use_llm", True),
                              out_dir=DATA_DIR / "scout" / slug(f"{key}-{v.vod_id}"), duration=v.duration_s)
            except ClipperError as e:
                notes.append(f"scout failed for {v.url}: {e}")
                continue
            for m in ms[: cfg["max_clips_per_vod"]]:
                m.update(vod_id=v.vod_id, vod_url=v.url, vod_title=v.title, streamer_key=key, source_kind="vod_radar")
                out.append(m)
            state["vods_done"].append(v.vod_id)
    return out


def collect_live_moments(day: str) -> list[dict]:
    files = glob.glob(str(DATA_DIR / "live" / "*" / day / "*" / "moment_*.json"))
    return [{**read_json(f), "streamer_key": Path(f).parents[2].name, "source_kind": "live"} for f in files]


def collect_trending_moments(cfg: dict, state: dict, streamers: dict, notes: list[str]) -> list[dict]:
    """Clips of your streamers that are outliers on TikTok/IG/YouTube right now -> original VOD +
    timestamp (stream finder, audio-refined) -> a window we judge and cut ourselves."""
    from . import outlier_finder
    from .radar import fame_score
    from .stream_finder import find_stream, resolve_streamer
    t = cfg.get("trending") or {}
    terms = ",".join(_display(streamers[k], k).replace(" ", "").lower() for k in cfg["streamers"] if k in streamers)
    p = argparse.ArgumentParser()
    outlier_finder.add_args(p)
    args = p.parse_args(["--search", terms, "--platforms", t.get("platforms", "youtube"),
                         "--per-search", str(t.get("per_search", 30)), "--out", str(DATA_DIR / "trending_outliers.csv")])
    try:
        rows = outlier_finder.run(args)
    except ClipperError as e:
        notes.append(f"trending: {e}")
        return []
    out = []
    for r in [r for r in rows if float(r.get("outlier_score") or 0) >= t.get("min_score", 5.0)][: t.get("max_checked", 6)]:
        key, s = resolve_streamer(r.get("caption") or "", r.get("creator") or "")
        if key not in cfg["streamers"]:
            continue
        try:
            fs = find_stream(r.get("caption") or "", r.get("creator") or "", streamer=key, posted_at=r.get("posted_at_utc"),
                             clip_url=r.get("url"), refine=True)
        except ClipperError as e:
            notes.append(f"trending {r.get('url')}: {e}")
            continue
        if fs.get("timestamp_sec") is None or not fs.get("stream_url"):
            notes.append(f"trending {r.get('url')}: original stream/timestamp not found ({fs.get('method')})")
            continue
        ts = float(fs["timestamp_sec"])
        out.append({"streamer": _display(s, key), "streamer_key": key, "stream_platform": fs["platform"],
                    "source_kind": "trending", "needs_judging": True, "vod_url": fs["stream_url"], "vod_id": fs["vod_id"],
                    "t": ts, "timestamp": fmt_tc(ts), "window": [max(0.0, ts - 25), ts + 35], "search": [ts - 5, ts + 30],
                    "score": round(fame_score(float(r.get("views") or 0)) + min(5.0, float(r["outlier_score"]) / 2), 2),
                    "fame": {"outlier_score": r["outlier_score"], "views": r.get("views"), "viral_on": r.get("platform")},
                    "trending_from": r.get("url"), "type": None})
    return out


def archive_cfg(cfg: dict) -> dict:
    return {**ARCHIVE_DEFAULTS, **(cfg.get("archive") or {})}


def _archive_vods(handle: str, a: dict, notes: list[str]):
    """Most-viewed past YouTube livestreams, cached (the lookup costs 100 of your 10k daily quota units)."""
    from .platforms import Vod, stream_source
    cache = DATA_DIR / "cache" / f"archive_yt_{slug(handle)}.json"
    if cache.exists():
        c = read_json(cache)
        if (utcnow() - parse_dt(c["fetched_at"])).days < a["cache_days"]:
            return [Vod(v["platform"], v["vod_id"], v["title"], v["url"], parse_dt(v["started_at"]), v["duration_s"])
                    for v in c["vods"]]
    vods = stream_source("youtube").archive_vods(handle, a["youtube_top_vods"])
    write_json(cache, {"fetched_at": iso(utcnow()),
                       "vods": [{**v.__dict__, "started_at": iso(v.started_at)} for v in vods]})
    return vods


def old_vod_moments(v, s: dict, key: str, a: dict) -> list[dict]:
    """One old YouTube livestream -> candidate windows from liked timestamp comments ("3:28:08 💀")
    and Most Replayed peaks; a comment group inside a replay peak gets both votes."""
    import math
    from .platforms import stream_source
    from .radar import heatmap_peaks, timestamp_votes, youtube_heatmap
    from .stream_finder import comment_timestamps
    peaks = heatmap_peaks(youtube_heatmap(v.url), top=3)
    try:
        comments = stream_source("youtube").api.comments(v.vod_id, max_pages=2)
    except ClipperError:
        comments = []
    out, used = [], set()
    base = {"streamer": _display(s, key), "streamer_key": key, "stream_platform": "youtube", "source_kind": "archive",
            "needs_judging": True, "vod_url": v.url, "vod_id": v.vod_id, "vod_title": v.title, "type": None,
            "source_date": iso(v.started_at)[:10]}
    for g in timestamp_votes(comment_timestamps(comments, v.duration_s))[:3]:
        if g["likes"] < 5 and g["n"] < 2:
            continue
        hit = next((i for i, p in enumerate(peaks) if p["start"] - 15 <= g["t"] <= p["end"] + 15), None)
        fame = {"comment_likes": g["likes"], "comments": g["n"]}
        if hit is not None:
            used.add(hit)
            fame["most_replayed"] = round(peaks[hit]["value"], 2)
        score = 3 * math.log10(10 + g["likes"]) + min(g["n"], 5) + 10 * fame.get("most_replayed", 0)
        out.append({**base, "t": g["t"], "timestamp": fmt_tc(g["t"]), "window": [max(0.0, g["t"] - 25), g["t"] + 25],
                    "search": [max(0.0, g["t"] - 5), g["t"] + 20], "score": round(score, 2), "fame": fame,
                    "crowd_titles": g["texts"]})
    for i, p in enumerate(peaks):
        if i in used:
            continue
        a0, b0 = p["start"], p["end"]
        if b0 - a0 > 420:  # never judge more than ~7 minutes of audio per peak
            mid = (a0 + b0) / 2
            a0, b0 = mid - 210, mid + 210
        out.append({**base, "t": (a0 + b0) / 2, "timestamp": fmt_tc((a0 + b0) / 2), "window": [max(0.0, a0 - 10), b0 + 10],
                    "search": [a0, b0], "score": round(10 * p["value"], 2), "fame": {"most_replayed": round(p["value"], 2)}})
    return out


def collect_archive_moments(cfg: dict, state: dict, streamers: dict, notes: list[str]) -> list[dict]:
    """All-time favourites from OLD streams (older than archive.min_age_days)."""
    from .platforms import stream_source
    from .radar import cluster_clips
    from .stream_finder import KEYS_NEEDED, channels_of
    a = archive_cfg(cfg)
    if not a["enabled"]:
        return []
    cutoff = utcnow() - timedelta(days=a["min_age_days"])
    out = []
    for key in cfg["streamers"]:
        s = streamers.get(key) or {}
        for plat, handle in channels_of(s).items():
            if any(not env(k) for k in KEYS_NEEDED[plat]):
                notes.append(f"{plat} keys not set: skipped archive for {_display(s, key)}")
                continue
            try:
                if plat in ("twitch", "kick"):
                    clips = [c for c in stream_source(plat).archive_clips(handle)
                             if (parse_dt(c.get("created_at")) or utcnow()) <= cutoff]
                    skip, n = a["skip_most_viewed"], a["max_candidates_per_streamer"]
                    for cl in cluster_clips(clips)[skip: skip + n]:
                        out.append(clip_moment(cl, clips, plat, s, key, cfg, "archive"))
                else:
                    got = []
                    for v in _archive_vods(handle, a, notes):
                        if v.started_at <= cutoff:
                            got += old_vod_moments(v, s, key, a)
                    out += sorted(got, key=lambda m: -m["score"])[: a["max_candidates_per_streamer"]]
            except ClipperError as e:
                notes.append(f"archive {plat}/{handle}: {e}")
    return out


def collect_proven(cfg: dict, state: dict, streamers: dict, notes: list[str]) -> list[dict]:
    from .proven import collect_proven_moments
    return collect_proven_moments(cfg, state, streamers, notes)


SOURCES = {"crowd_clips": collect_crowd_moments, "most_replayed": collect_replay_moments,
           "trending": collect_trending_moments, "archive": collect_archive_moments, "proven": collect_proven}


# ------------------------------------------------------------------- produce
def judge_remote(m: dict, folder: Path, cfg: dict) -> dict | None:
    """Crowd / replay / trending window -> download its AUDIO only (or the viewer clip) -> radar judge."""
    from .media import download, probe
    from .scout import judge_window, loudness_curve
    if m.get("vod_url") and m.get("window"):
        a, b = m["window"]
        audio = download(m["vod_url"], folder / "judge_audio", section=(a, b), audio_only=True)
        off = a
    else:
        audio = download(m["clip_url"], folder / "clip_source")  # whole viewer clip; also the cut source
        off = 0.0
        dur = probe(audio)["duration"]
        m = {**m, "file": str(audio), "file_offset_sec": 0.0, "t": 0.65 * dur, "search": [0.0, dur], "clip_start": 0.0}
    cand = {"t": m["t"], "spike_t": m["t"], "anchor": m["source_kind"], "type": m.get("type"), "score": m.get("score"),
            "fame": m.get("fame"), "crowd_titles": m.get("crowd_titles"), "search": m.get("search"),
            "classic": m.get("source_kind") == "archive", "source_date": m.get("source_date"),
            "clip_start": m.get("clip_start")}
    judged = judge_window(audio, off, cand, streamer=m.get("streamer") or "", platform=m.get("stream_platform") or "",
                          use_llm=cfg.get("use_llm", True), loud=loudness_curve(audio))
    if not judged:
        return None
    if m.get("vod_url") and Path(audio).exists():
        Path(audio).unlink()
    out = {**m, **judged[0], "score": judged[0].get("score", m.get("score")), "needs_judging": False}
    out["fame"] = {**(m.get("fame") or {}), **(judged[0].get("fame") or {})}
    return out


def _streamer_said(src: Path, facecam: dict | None, quote: str | None) -> str | None:
    """The quote, if lip-sync says the streamer said it; None otherwise (or when nobody can tell)."""
    if not facecam or not quote:
        return None
    from .captions import transcribe
    from .speaker import label_lines
    try:
        lines = transcribe(src).get("lines") or []
    except ClipperError:
        return None
    q = " ".join(quote.lower().split())[:40]
    line = next((ln for ln in lines if q[:25] in " ".join(ln["text"].lower().split())), None)
    if not line:
        return None
    lab = label_lines(src, facecam, [line]) or []
    return quote.strip().strip('"') if lab and lab[0].get("streamer") else None


def plat_len(cfg: dict, plat: str, m: dict) -> tuple[float, float]:
    """(min, max) seconds for this platform's cut (Avles 30 Nov: each platform as its own research says).
    Instagram 20-30 s, 12-18 s for a one-punchline funny moment (Meta); YouTube 18-45 s (Gemini; 59 s cap after).
    A multi-beat story keeps story_max_len_s on both."""
    lo, hi = float(cfg.get("min_len_s", 20)), float(cfg.get("max_len_s", 90))
    b = (cfg.get("len_by_platform") or {}).get(plat) or {}
    lo, hi = float(b.get("min", lo)), float(b.get("max", hi))
    if m.get("beats"):
        return lo, float(cfg.get("story_max_len_s", 90))
    if m.get("type") == "funny" and b.get("punchline_max"):
        return float(b.get("punchline_min", 12)), float(b["punchline_max"])
    return lo, hi


_SKIPS: dict[int, str] = {}  # clip number -> why produce() skipped it (for run.json notes)


def _skip(idx: int, why: str) -> None:
    _SKIPS[idx] = why
    print(f"  - skipped: {why}")


def produce(m: dict, idx: int, day_dir: Path, cfg: dict, streamer: dict) -> dict | None:
    from .cutter import load_taste, plan_cut, post_metadata
    from .media import download
    from .render import render
    from .styles import pick
    tmp = day_dir / f"_work_{idx:02d}"
    tmp.mkdir(parents=True, exist_ok=True)
    if m.get("needs_judging"):
        m = judge_remote(m, tmp, cfg)
        if m is None:
            _SKIPS.setdefault(idx, "the AI judge said no")
            return None
    if m.get("unsafe"):
        _skip(idx, f"{m['unsafe']} (posting it risks a strike)")
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
        return None
    quote_ok = len((m.get("quote") or "").split()) >= 4  # may become the context line if the streamer said it
    if cfg.get("require_context", True) and not (m.get("hook") or "").strip() and not quote_ok:
        _skip(idx, "nothing to tell the viewer what's going on (no viewer title, no clear quote)")
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
        return None
    from .campaigns import for_streamer as _camp_for
    camp = _camp_for(m.get("streamer_key") or m.get("streamer"))
    names = (camp or {}).get("formats") or cfg.get("styles")
    if not (camp or {}).get("formats"):  # drop the looks you keep skipping in the panel
        from .feedback import disliked_styles
        from .styles import DEFAULT_ROTATION
        names = [n for n in (names if isinstance(names, list) else DEFAULT_ROTATION) if n not in disliked_styles()] or None
    style = pick(idx - 1, names, day_dir.name) if cfg.get("styles", True) else None
    hook = m.get("hook")
    hook_opts, hook_pick = [], None
    if cfg.get("hooks", True):  # hook engine: several hooks, scored, best on screen (clipper/hooks.py)
        from . import hooks as hook_engine
        h, hook_opts, hook_pick = hook_engine.choose(m, idx, cfg)
        if h:
            if h != hook:
                m["hook_source"] = next((o["source"] for o in hook_opts if o["text"] == h), "hook engine")
            hook = m["hook"] = h
        top = hook_opts[0]["score"] if hook_opts else None
        if top is not None and top < float(cfg.get("min_hook_score", 3.0)) and not (m.get("quote") or "").strip():
            _skip(idx, f"no hook worth posting (best {top}: {hook_opts[0]['text']!r}). Packaging first.")
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
            return None
    label = hook or m.get("quote") or m.get("type") or m.get("timestamp") or "moment"
    folder = day_dir / f"{idx:02d}_{slug(m.get('streamer') or 'clip', 16)}_{slug(label, 32)}"
    if folder.exists():
        import shutil
        shutil.rmtree(folder)
    tmp.rename(folder)
    stakes = parse_tc(m.get("stakes_t") or m["timestamp"])
    end = parse_tc(m.get("reaction") or m.get("payoff") or m["timestamp"]) + 4.0
    if m.get("file"):  # live moment (rolling buffer) or a whole viewer clip
        src = Path(m["file"])
        if not src.exists():
            src = folder / Path(m["file"]).name
        off = float(m.get("file_offset_sec") or 0.0)
    else:
        a, b = max(0.0, stakes - cfg["window_before_s"]), end + cfg["window_after_s"]
        src, off = download(m["vod_url"], folder / "source", section=(a, b)), a
    taste = load_taste()
    result = {"folder": str(folder), "hook": hook, "hook_source": m.get("hook_source"), "quote": m.get("quote"), "type": m.get("type"),
              "streamer": m.get("streamer"), "score": m.get("score"), "source_kind": m.get("source_kind"),
              "fame": m.get("fame") or {}, "beats_source": m.get("beats_source"),
              "stream_url": m.get("vod_url") or m.get("live_url") or m.get("clip_url"), "timestamp": m.get("timestamp"),
              "crowd_titles": m.get("crowd_titles"), "source_date": m.get("source_date"), "tag": m.get("tag"),
              "age": "old" if m.get("source_kind") == "archive" else "new", "build": cfg.get("build"),
              "files": {}, "hook_options": hook_opts, "hook_pick": hook_pick, "campaign": (camp or {}).get("name"),
              "hook_type": __import__("clipper.hooks", fromlist=["htype"]).htype(hook) if hook else None}
    tags = list(cfg.get("hashtags") or []) + list(streamer.get("hashtags") or [])
    meme = None
    who = m.get("streamer_key") or m.get("streamer")
    facecam = streamer.get("facecam")
    if facecam is None:  # this streamer's saved webcam box, if it checks out across this clip
        from .layouts import saved, verify
        rect = saved(who)
        if rect and verify(src, rect, max(0.0, stakes - off - 2), end - off):
            facecam = {**rect, "auto": True, "saved": True}
    for n_plat, plat in enumerate(cfg["platforms"]):
        min_s, max_s = plat_len(cfg, plat, m)
        edl, rep = plan_cut(m, source=src, file_offset=off, platform=plat, layout=cfg.get("layout", "fit"),
                            facecam=facecam, taste=taste, hook_text=hook, style=style,
                            min_len=min_s, follow_talk=float(cfg.get("follow_talk_s", 0)), max_len=max_s,
                            cold_open=float(cfg.get("cold_open_s", 0)))
        result.setdefault("len_rule", {})[plat] = [min_s, max_s]
        style = edl.get("style") or style  # the same look on both platforms (after any fallback)
        result["style"] = edl.get("style")
        if n_plat == 0 and not (hook or "").strip():
            # no viewer title: the transcript quote may carry the context, but only if the STREAMER said it
            # (lip-sync check), never a game character or a TTS donation
            said = _streamer_said(src, edl.get("facecam"), m.get("quote"))
            if said and cfg.get("require_context", True):
                hook = f'{m.get("streamer")}: "{said}"'
                edl["hook_text"], result["hook"], result["hook_source"] = hook, hook, "streamer quote (lip-sync checked)"
            elif cfg.get("require_context", True):
                _skip(idx, "no viewer title, and the quote isn't the streamer's own words")
                import shutil
                shutil.rmtree(folder, ignore_errors=True)
                return None
        if n_plat == 0:
            if edl.get("facecam") and edl["facecam"].get("auto"):
                from .layouts import remember
                remember(who, edl["facecam"])
                facecam = edl["facecam"]  # same box for the other platform, no second detection
            main = [g for g in edl["segments"] if not g.get("replay")]
            a0, b0 = main[0]["src_in"] - off, main[-1]["src_out"] - off
            if cfg.get("harmony", True):  # nothing happens on screen and nobody reacts? no edit saves it
                from .harmony import cascade
                try:
                    hc = cascade(src, edl.get("facecam"), a0, b0)
                except Exception as e:  # never lose a clip to the checker itself
                    hc = {"dead": False, "why": f"check failed: {e}"}
                result["harmony"] = hc
                if hc.get("dead"):
                    _skip(idx, f"dead window ({hc['why']})")
                    import shutil
                    shutil.rmtree(folder, ignore_errors=True)
                    return None
                # payoff in the last 3-10 s: the streamer's biggest reaction came long before the end -> end on it
                tail = b0 - hc["reaction"] if hc.get("reaction") is not None else 0.0
                if tail > float(cfg.get("payoff_tail_max_s", 10)) and (hc.get("reaction_peak") or 0) >= 3.0 \
                        and not m.get("beats") and "talk-extended" not in rep:  # a running conversation is not dead tail
                    new_r = hc["reaction"] + off
                    m["reaction"] = fmt_tc(new_r)
                    if m.get("payoff") and parse_tc(m["payoff"]) > new_r:
                        m["payoff"] = fmt_tc(hc["trigger"] + off) if hc.get("trigger") is not None else None
                    edl, rep = plan_cut(m, source=src, file_offset=off, platform=plat, layout=cfg.get("layout", "fit"),
                                        facecam=facecam, taste=taste, hook_text=hook, style=style,
                                        min_len=min_s, max_len=max_s,  # trim = no talk to follow
                                        cold_open=float(cfg.get("cold_open_s", 0)))
                    rep.append(f"payoff: the biggest reaction was {tail:.0f}s before the end -> the clip now ends on it")
                    main = [g for g in edl["segments"] if not g.get("replay")]
                    a0, b0 = main[0]["src_in"] - off, main[-1]["src_out"] - off
                    result["payoff_trim"] = round(tail, 1)
                    print(f"  payoff: ended {tail:.0f}s of dead tail early (clip now ends on the reaction)")
                # short clip (the source has no more setup): only keep it if the moment itself is strong:
                # a clear on-screen event AND a big streamer reaction right after it
                main_len = sum(g["src_out"] - g["src_in"] for g in main)
                need = min_s
                if main_len < need - 0.3:
                    strong = (hc.get("score") or 0) >= float(cfg.get("short_min_cascade", 12)) and \
                        (hc.get("reaction_peak") or 0) >= float(cfg.get("short_min_reaction", 3.0)) or \
                        str(hc.get("why") or "").startswith("check failed")  # never lose a clip to the checker
                    result["short"] = {"len": round(main_len, 1), "kept_because_strong": strong}
                    if not strong:
                        _skip(idx, f"only {main_len:.0f}s and not strong enough to stand alone "
                              f"(cascade {hc.get('score')}, reaction {hc.get('reaction_peak')})")
                        import shutil
                        shutil.rmtree(folder, ignore_errors=True)
                        return None
                    print(f"  short clip ({main_len:.0f}s) kept: strong event + reaction "
                          f"(cascade {hc.get('score')}, reaction {hc.get('reaction_peak')})")
            if cfg.get("dedupe_audio", True):  # same moment already made (any finder, any day)? skip it
                from .fingerprint import check_and_add, of_file
                hit = check_and_add(of_file(src, a0, b0 - a0), who, folder.name)
                if hit:
                    _skip(idx, f"same audio as {hit['label']} (already made)")
                    import shutil
                    shutil.rmtree(folder, ignore_errors=True)
                    return None
            if cfg.get("dedupe_visual", True):  # same pictures with different sound (music swap, mirror VOD)
                from . import vhash
                try:
                    vhit = vhash.check_and_add(vhash.of_file(src, a0, b0 - a0), who, folder.name)
                except Exception as e:  # a broken check must not stop the day
                    print(f"  ! visual dedupe skipped: {e}")
                    vhit = None
                if vhit:
                    _skip(idx, f"same pictures as {vhit['label']} ({int(vhit['share'] * 100)}% of {vhit['overlap_s']}s)")
                    import shutil
                    shutil.rmtree(folder, ignore_errors=True)
                    return None
        if edl.get("style") == "meme_box" and cfg.get("memes", True):
            if meme is None:  # one meme per clip, the same on both platforms
                from .memes import ensure_library, insert_at, pick
                from .styles import TYPE_EMOJI
                ensure_library()
                at = insert_at(edl["beats"], next(g for g in edl["segments"] if not g.get("replay"))["src_in"])
                f = pick(m.get("type"), folder.name) if at is not None else None
                meme = {"file": str(f) if f else None, "emoji": TYPE_EMOJI.get(m.get("type") or "", "😂")[:1],
                        "at": at, "dur": 0.9} if at is not None else {}
                result["meme"] = (f.name if f else f"emoji {meme['emoji']}") if meme else None
            if meme:
                edl["meme"] = meme
        from .lengthcap import cap

        # each platform's own length (Avles 30 Nov); YouTube never over 59 s
        limit = min(max_s, float(cfg.get("youtube_max_s", 59) or max_s)) if plat == "youtube" else max_s
        for note in cap(edl, limit):
            rep.append(note)
        if cfg.get("angle", True):  # why this moment matters, on screen (originality, not a re-upload)
            from .overlays import auto_angle
            edl["angle_text"] = auto_angle(m)
            result["angle"] = edl["angle_text"]
        else:
            edl["angle"] = False  # switched off on purpose: no "write an angle line" warning
            result["angle_off"] = True
        if cfg.get("chat_overlay", True):
            from .overlays import chat_lines
            edl["chat_lines"] = chat_lines(m)
        edl["bleep"] = cfg.get("bleep", True)
        edl["nsfw_check"] = cfg.get("nsfw_check", True)
        write_json(folder / f"edl_{plat}.json", edl)
        qa = render(edl, src, folder / f"{plat}.mp4", platform=plat)
        meta = post_metadata(hook, m.get("streamer") or "", m.get("stream_platform"), tags, plat,
                             quote=m.get("quote"), moment_type=m.get("type"))
        if cfg.get("packaging", True):  # title + cover chosen together (clipper/packaging.py)
            from . import packaging
            if "packaging" not in result:
                result["packaging"] = packaging.pick_pair(hook_opts or [{"text": hook or "", "score": 0}],
                                                          {**m, "hook": hook})
            pk = result["packaging"]
            if plat == "youtube":
                meta["title"] = pk["title"]
            elif "caption" in meta:
                rest = meta["caption"].split("\n\n", 1)[1] if "\n\n" in meta["caption"] else ""
                alt = next((o["text"] for o in hook_opts if o["text"] != hook and o["score"] >= 5), None)
                meta["caption"], result["caption_family"] = packaging.ig_caption(hook or "", m, rest, alt=alt, idx=idx)
            from .campaigns import caption_tags
            extra = caption_tags(camp)
            if extra:  # the campaign brief's required tags (e.g. #ad on paid campaigns)
                key = "caption" if "caption" in meta else "description"
                if extra.lower() not in meta[key].lower():
                    meta[key] = f"{meta[key]}\n{extra}"
            try:
                from .autopost import reaction_time
                ct = packaging.make_cover(folder / f"{plat}.mp4", reaction_time(folder, plat), pk["cover_text"],
                                          folder / f"cover_{plat}.jpg")
                pk.setdefault("cover_t", {})[plat] = ct
            except Exception as e:  # a cover problem must not lose the clip
                print(f"  ! cover skipped: {str(e)[:100]}")
        result["files"][plat] = {"video": f"{plat}.mp4", "qa_passed": qa["passed"], **meta,
                                 "warnings": [c["check"] for c in qa["checks"] if not c["ok"]]}
        result.setdefault("cut_report", rep)
    write_json(folder / "post.json", result)
    write_text(folder / "post.md", post_markdown(result))
    return result


def post_markdown(r: dict) -> str:
    L = [f"# {r['hook'] or r.get('quote') or 'Clip'}", "",
         f"Streamer: {r['streamer']} — source: {r['stream_url']} at {r['timestamp']}",
         f"Found by: {r.get('source_kind') or '?'}  ·  type: {r.get('type') or '?'}  ·  fame: "
         + (", ".join(f"{k} {v}" for k, v in (r.get("fame") or {}).items()) or "-"), ""]
    if r.get("source_kind") == "archive":
        L += [f"> Classic from {r.get('source_date') or 'an old stream'}. Don't caption it as if it happened today.", ""]
    if r.get("crowd_titles"):
        L += ["What viewers said about it: " + " / ".join(f"“{t[:120]}”" for t in r["crowd_titles"] if t), ""]
    if r.get("style"):
        L += [f"Look: `{r['style']}` (edit style; see clipper/styles.py)"
              + (f" · meme on the reaction: {r['meme']}" if r.get("meme") else ""), ""]
    if r.get("hook_source") == "viewer clip title":
        L += ["> The context line on screen is a viewer's clip title. Check it describes the clip and reads well.", ""]
    elif r.get("hook_source") == "quote":
        L += ["> The context line on screen is the streamer's own line from the transcript. Check it's what they said.", ""]
    if (r.get("beats_source") or "").startswith("heuristic"):
        L += ["> ⚠ Beats were found by the radar heuristic (no LLM judge). Watch it once before posting, "
              "and read the quote — it is the streamer's words, unfiltered.", ""]
    for plat, f in r["files"].items():
        L += [f"## {plat.capitalize()} — `{f['video']}` — QA {'PASS' if f['qa_passed'] else 'FAIL'}", ""]
        if plat == "youtube":
            L += ["**Title**", "", f"    {f['title']}", "", "**Description**", "", *[f"    {x}" for x in f["description"].splitlines()], ""]
        else:
            L += ["**Caption**", "", *[f"    {x}" for x in f["caption"].splitlines()], ""]
        if f["warnings"]:
            L += [f"QA warnings: {', '.join(f['warnings'])}", ""]
    L += ["## Edit notes", "", *[f"- {x}" for x in r.get("cut_report", [])]]
    return "\n".join(L) + "\n"


def day_readme(day: str, results: list[dict], notes: list[str]) -> str:
    L = [f"# Post pack — {day}", "", f"{len(results)} clip(s). Each folder has `youtube.mp4`, `instagram.mp4` and `post.md` "
         "(title / caption / hashtags / credit, ready to paste).", "",
         "## Your 5 minutes", "",
         "1. Watch each clip once (QA already checked format, length, audio, hook timing).",
         "2. **YouTube Studio** (desktop) → Create → Upload videos → select today's `youtube.mp4` files → paste each title/description from `post.md` → schedule them a few hours apart.",
         "3. **Meta Business Suite** (desktop) → Create reel → upload `instagram.mp4` → paste the caption → schedule.",
         "4. Tomorrow: `python -m clipper track ...` shows which ones beat your own average.", "",
         "| # | streamer | type | found by | look | context on screen | score | YouTube QA | Instagram QA |",
         "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(results, 1):
        f = r["files"]
        L.append(f"| {i} | {r['streamer']} | {r.get('type') or '-'} | {r.get('source_kind') or '-'} | "
                 f"{r.get('style') or '-'} | {(r['hook'] or r.get('quote') or '-')[:60]} | {r['score']} | "
                 f"{'PASS' if f.get('youtube', {}).get('qa_passed') else '-'} | "
                 f"{'PASS' if f.get('instagram', {}).get('qa_passed') else '-'} |")
    if notes:
        L += ["", "## Notes", "", *[f"- {n}" for n in notes]]
    return "\n".join(L) + "\n"


def allocation(cfg: dict) -> str:
    """'cap' (old: at most max_clips_per_streamer each) or 'merit' (daily.json "allocation": "merit")."""
    return os.environ.get("CLIPPER_ALLOCATION") or cfg.get("allocation", "cap")


def _strength(m: dict) -> float:
    f = m.get("fame") or {}
    v = f.get("views")
    return float(v) if v else float(m.get("score") or 0)


def add_merit(moments: list[dict]) -> None:
    """merit = how big this moment is FOR THIS STREAMER: its crowd views (or score, when a finder has no
    views) divided by the median of that streamer's candidates from the same finder today. A small streamer's
    huge moment beats a big streamer's ordinary one; 1.0 = that streamer's normal."""
    import statistics
    groups: dict[tuple, list[float]] = {}
    for m in moments:
        groups.setdefault((m.get("streamer_key") or m.get("streamer"), m.get("source_kind")), []).append(_strength(m))
    for m in moments:
        base = statistics.median(groups[(m.get("streamer_key") or m.get("streamer"), m.get("source_kind"))]) or 1.0
        m["merit"] = round(_strength(m) / base, 2)



def kai_bonus(moments: list[dict], cfg: dict) -> None:
    """Optional: an AMP-crew moment (Duke, Fanum, Agent) where Kai is in it or named gets merit x kai_bonus.x."""
    kb = cfg.get("kai_bonus") or {}
    crew, x = set(kb.get("crew") or []), float(kb.get("x", 1.0))
    if not crew or x == 1.0:
        return
    for m in moments:
        if (m.get("streamer_key") or m.get("streamer")) in crew:
            text = " ".join(str(t) for t in [m.get("quote"), m.get("hook"), *(m.get("crowd_titles") or [])]).lower()
            if "kai" in text and m.get("merit") is not None:
                m["merit"] = round(m["merit"] * x, 2)
                m["kai_in_it"] = True


WEIGHTS = DATA_DIR / "source_weights.json"  # written by the weekly lessons from your own numbers


def signal_kind(m: dict) -> str:
    """crowd (viewer clips, Most Replayed, famous Shorts) > chat > loudness: what the moment was found on."""
    parts = (m.get("radar") or {}).get("parts") or m.get("signals") or {}
    if m.get("source_kind") not in ("vod_radar", "live") or parts.get("clips") or m.get("fame"):
        return "crowd"
    return "chat" if any(k.startswith("chat") or k in ("emotes", "laugh", "hype", "shock") for k in parts) else "loudness"


def add_shared_score(moments: list[dict], cfg: dict) -> None:
    """One scale for every finder: merit x how much this kind of signal counts (signal_weights in daily.json)
    x what the weekly lessons learned about this finder (data/source_weights.json, 1.0 until there is data)."""
    w = {"crowd": 1.0, "chat": 0.8, "loudness": 0.6, **(cfg.get("signal_weights") or {})}
    try:
        learned = read_json(WEIGHTS) if WEIGHTS.exists() else {}
    except Exception:  # noqa: BLE001 - a bad file must not stop the day
        learned = {}
    for m in moments:
        x = float(w.get(signal_kind(m), 1.0)) * float(learned.get(m.get("source_kind") or "", 1.0))
        m["merit"] = round(m["merit"] * x, 2)


def pick_merit(fresh: list[dict], cfg: dict, target: int) -> list[dict]:
    """No per-streamer cap. 1) every streamer gets min_per_streamer (its best, never below merit_fill_min);
    2) EVERY moment at or above merit_min is taken, even past clips_per_day (up to max_clips_per_day_hard);
    3) if that is still short of target, the next-best down to merit_fill_min fill it. Below that: never.
    Each pick carries tier "min" / "good" / "fill"."""
    add_merit(fresh)
    add_shared_score(fresh, cfg)
    kai_bonus(fresh, cfg)
    bar = float(cfg.get("merit_min", 0.8))
    low = float(cfg.get("merit_fill_min", 0.5))
    mins = int(cfg.get("min_per_streamer", 2))
    hard = int(cfg.get("max_clips_per_day_hard", 25))
    gap = float(cfg.get("merge_gap_s", 90))
    ranked = sorted([m for m in fresh if m["merit"] >= low], key=lambda m: (-m["merit"], -float(m.get("score") or 0)))
    picked, keys, spots, per = [], set(), [], {}

    def take(m, tier) -> bool:
        k, who = moment_key(m), m.get("streamer_key") or m.get("streamer")
        src = m.get("vod_id") or m.get("vod_url") or m.get("file")
        t = parse_tc(m.get("stakes_t") or m.get("timestamp") or "0")
        if k in keys or (src and any(src == s2 and abs(t - t2) < gap for s2, t2 in spots)):
            return False
        if src:
            spots.append((src, t))
        keys.add(k)
        per[who] = per.get(who, 0) + 1
        m["tier"] = tier
        picked.append(m)
        return True
    for m in ranked:  # 1) the guaranteed minimum, each streamer's best
        if per.get(m.get("streamer_key") or m.get("streamer"), 0) < mins and len(picked) < hard:
            take(m, "min")
    for m in ranked:  # 2) every good moment, whoever it is
        if m["merit"] >= bar and len(picked) < hard and m not in picked:
            take(m, "good")
    for m in ranked:  # 3) only when short of target: the next best, never below merit_fill_min
        if len(picked) >= min(hard, target):
            break
        if m not in picked:
            take(m, "fill")
    order = {"min": 0, "good": 0, "fill": 1}
    return sorted(picked, key=lambda m: (order[m["tier"]], -m["merit"]))


def pick_moments(moments: list[dict], cfg: dict, state: dict, limit: int | None = None) -> list[dict]:
    """Best first, one per 30 s of stream, at most max_clips_per_streamer each."""
    fresh = [m for m in moments if moment_key(m) not in state["moments_done"]]
    if allocation(cfg) == "merit" and cfg.get("_lane") != "classics":
        return pick_merit(fresh, cfg, limit if limit is not None else cfg["clips_per_day"] + cfg.get("spare_candidates", 2))
    picked, keys, per = [], set(), {}
    cap = cfg.get("max_clips_per_streamer", cfg["clips_per_day"])
    limit = limit if limit is not None else cfg["clips_per_day"] + cfg.get("spare_candidates", 2)
    spots: list[tuple[str, float]] = []
    gap = float(cfg.get("merge_gap_s", 90))
    for m in sorted(fresh, key=lambda m: -float(m.get("score") or 0)):
        k, who = moment_key(m), m.get("streamer_key") or m.get("streamer")
        if k in keys or per.get(who, 0) >= cap:
            continue
        src = m.get("vod_id") or m.get("vod_url") or m.get("file")
        t = parse_tc(m.get("stakes_t") or m.get("timestamp") or "0")
        if src and any(src == s2 and abs(t - t2) < gap for s2, t2 in spots):
            continue  # another finder already has this moment (viewer clips + chat spike + heatmap)
        if src:
            spots.append((src, t))
        keys.add(k)
        per[who] = per.get(who, 0) + 1
        picked.append(m)
        if len(picked) >= limit:
            break
    return picked


def take_turns(items: list[dict], who) -> list[dict]:
    """Round robin by streamer, each streamer's own order kept (best first)."""
    queues: dict = {}
    for m in items:
        queues.setdefault(who(m), []).append(m)
    out = []
    while any(queues.values()):
        for q in queues.values():
            if q:
                out.append(q.pop(0))
    return out


def plan_lanes(moments: list[dict], cfg: dict, state: dict) -> dict:
    """Fresh moments first; classics get archive.per_day slots and, when fill_when_quiet is on, also
    the slots the fresh sources couldn't fill. Both queues carry spares for cuts the judge rejects."""
    a = archive_cfg(cfg)
    spare = cfg.get("spare_candidates", 2)
    fresh = pick_moments([m for m in moments if m.get("source_kind") != "archive"], cfg, state)
    old = [m for m in moments if m.get("source_kind") == "archive"]
    who = lambda m: m.get("streamer_key") or m.get("streamer")  # noqa: E731
    n = max(1, len({who(m) for m in old}))
    classics = pick_moments(old, {**cfg, "max_clips_per_streamer": max(1, -(-(cfg["clips_per_day"] + spare) // n)),
                                  "_lane": "classics"}, state, limit=cfg["clips_per_day"] + spare)
    classics = take_turns(classics, who)  # Speed, Kai, Adin, Speed... so a fill day isn't one streamer
    # old iconic clips get a fixed share of the day (20% = 2 of every 10); at least 1 when there are any
    want = max(1, round(cfg["clips_per_day"] * float(a.get("share", 0.2)))) if a.get("share") is not None else a["per_day"]
    per_day = min(want, cfg["clips_per_day"]) if (a["enabled"] and classics) else 0
    fresh_target = cfg["clips_per_day"] - per_day
    if allocation(cfg) == "merit":  # clips_per_day is a floor, not a ceiling: every good moment gets made
        good = sum(1 for m in fresh if m.get("tier") != "fill")
        fresh_target = min(int(cfg.get("max_clips_per_day_hard", 25)) - per_day, max(fresh_target, good))
    return {"fresh": fresh, "classics": classics, "fresh_target": fresh_target,
            "classic_target": per_day, "fill": bool(a["enabled"] and a["fill_when_quiet"]),
            "day_max": fresh_target + per_day}


def look_back(moments, lanes, cfg, state, streamers, notes, sources, paused=()):
    """Too few fresh clips today: look at yesterday's streams, then up to 3 days back (lookback_fallback_hours).
    Still short after that, the classics (each streamer's most famous clips) fill the day as before."""
    for hours in cfg.get("lookback_fallback_hours", [54, 78]):
        if len(lanes["fresh"]) >= lanes["fresh_target"] or hours <= cfg.get("lookback_hours", 30) \
                or not ({"crowd_clips", "most_replayed"} & set(sources)):
            continue
        print(f"\n  only {len(lanes['fresh'])}/{lanes['fresh_target']} fresh clip(s): looking back {hours} h")
        older, seen = {**cfg, "lookback_hours": hours}, {moment_key(m) for m in moments}
        for name in ("crowd_clips", "most_replayed"):
            if name not in sources or name not in SOURCES:
                continue
            try:
                got = SOURCES[name](older, state, streamers, notes)
            except Exception as e:  # noqa: BLE001
                notes.append(f"{name} ({hours} h): {type(e).__name__}: {e}")
                got = []
            moments = moments + precheck([m for m in got if moment_key(m) not in seen
                                          and (m.get("streamer_key") or m.get("streamer")) not in paused], state, notes)
        lanes = plan_lanes(moments, cfg, state)
    return moments, lanes


class _RunLock:
    """One daily run at a time (Run today in the panel + the scheduled task). The OS frees the lock
    when the process ends, so a crash never leaves it stuck."""

    def __enter__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.f = (DATA_DIR / "daily.lock").open("a+")
        try:
            if os.name == "nt":
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.f.close()
            raise ClipperError("another clip-making run is still going: wait for it to finish") from None
        return self

    def __exit__(self, *a):
        self.f.close()  # closing releases the lock


def run_sources(jobs: dict, cfg: dict, notes: list[str]) -> list[dict]:
    """Every finder at the same time, each under source_time_limit_min: one slow finder (a hung chat replay,
    a huge VOD) can no longer hold up the rest. A finder that runs out of time is left behind, its results unused."""
    import threading
    got: dict[str, list] = {}

    def one(name, fn):
        try:
            got[name] = fn()
        except Exception as e:  # noqa: BLE001 - one platform being down must not stop the autopilot
            notes.append(f"{name}: {type(e).__name__}: {e}")
            got[name] = []
    threads = {}
    for name, fn in jobs.items():
        print(f"\n  source: {name}")
        threads[name] = threading.Thread(target=one, args=(name, fn), daemon=True)
        threads[name].start()
    limit = 60 * float(cfg.get("source_time_limit_min", 10))
    end, out = time.time() + limit, []
    for name, th in threads.items():
        th.join(max(0.0, end - time.time()))
        if th.is_alive():
            notes.append(f"{name}: out of time after {limit / 60:g} min, its moments not used today")
            print(f"  {name}: out of time ({limit / 60:g} min), going on without it")
            continue
        print(f"  {name}: {len(got[name])} candidate(s)")
        out += got[name]
    return out


def run_daily(*a, **kw) -> list[dict]:
    from .common import keep_awake
    with _RunLock(), keep_awake():  # 30 Nov run stalled ~7 h while the laptop slept / lost the network
        out = _run_daily(*a, **kw)
    try:
        storage_check()
    except OSError as e:  # a size check must never fail a run
        print(f"  (storage check skipped: {e})")
    return out


STORAGE_WARN_GB = 15  # Avles 30 Nov: remind me at 15-20 GB; delete nothing


def storage_check(root: Path | None = None, today: str | None = None) -> dict:
    """At most once a day: size of the app folder without .venv -> data/storage.json. Never deletes anything."""
    root, today = root or ROOT, today or datetime.now().date().isoformat()
    f = root / "data" / "storage.json"
    try:
        prev = read_json(f)
        if prev.get("day") == today:
            return prev
    except (OSError, ValueError, AttributeError):
        pass
    size = sum(p.stat().st_size for p in root.rglob("*") if ".venv" not in p.relative_to(root).parts and p.is_file())
    rec = {"day": today, "gb": round(size / 1e9, 1), "warn": size / 1e9 >= STORAGE_WARN_GB}
    f.parent.mkdir(parents=True, exist_ok=True)
    write_json(f, rec)
    if rec["warn"]:
        print(f"  ! Clipper Army is using {rec['gb']} GB. Time to plan a cleanup (nothing was deleted).")
    return rec


def _run_daily(dry_run: bool = False, day: str | None = None, redo: bool = False, clips: int | None = None,
               streamers_only: list[str] | None = None) -> list[dict]:
    """redo: ignore the done-lists so moments already made get cut again with the current rules,
    into posts/<day>-redo (the old folder stays for comparison; the history is kept).
    clips / streamers_only: one-off overrides (the batch command uses them)."""
    cfg = load_config("daily.json")
    if clips:
        cfg["clips_per_day"] = int(clips)
        cfg["max_clips_per_streamer"] = max(int(cfg.get("max_clips_per_streamer", 3)), -(-int(clips) // max(1, len(cfg["streamers"]))))
    if streamers_only:
        cfg["streamers"] = streamers_only
    streamers = load_config("streamers.json")
    saved = load_state()
    state = {"vods_done": [], "moments_done": []} if redo else saved
    day = day or datetime.now().strftime("%Y-%m-%d")
    day_dir = ROOT / "posts" / (f"{day}-redo" if redo else day)
    notes: list[str] = []
    t0 = time.time()
    from .llm import available
    from .styles import pillow_ok
    if cfg.get("styles", True) and not pillow_ok():
        msg = "Pillow is missing, so the context boxes fall back to plain boxes without emoji: pip install pillow"
        print(f"\n  ! {msg}")
        notes.append(msg)
    if cfg.get("use_llm", True) and available():
        from .llm import describe
        print(f"\n  AI judge: {describe()}")
    if cfg.get("use_llm", True) and not available():
        msg = ("AI judge is OFF (fine): context lines come from viewer clip titles or the streamer's own words. "
               "Free upgrade: GEMINI_API_KEY (aistudio.google.com) or GROQ_API_KEY in .env, or Ollama on this laptop.")
        print(f"\n  ! {msg}")
        notes.append(msg)
    sources = list(cfg.get("sources") or DEFAULT_SOURCES)
    if "proven" not in sources and (cfg.get("proven") or {}).get("enabled", True):
        sources.append("proven")  # on unless daily.json says "proven": {"enabled": false}
    # proven is slow (long streams): only when the day is still short, after the look-back below
    moments = run_sources({name: (lambda n=name: SOURCES[n](cfg, state, streamers, notes)) for name in sources
                           if name != "proven" and name in SOURCES
                           and (name != "trending" or (cfg.get("trending") or {}).get("enabled", True))}, cfg, notes)
    if "vod_radar" in sources and cfg.get("vod_radar", "fallback") != "never":
        found = {m.get("streamer_key") for m in moments if m.get("source_kind") != "archive"}
        only = None if cfg.get("vod_radar") == "always" else {k for k in cfg["streamers"] if k not in found}
        if only is None or only:  # the full stream scan, for the streamers the crowd finders found nothing for
            moments += run_sources({"vod_radar": lambda: collect_vod_moments(cfg, state, streamers, notes, only)},
                                   cfg, notes)
    if "live" in sources or cfg.get("include_live_moments"):
        yday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        moments += collect_live_moments(day) + collect_live_moments(yday)
    paused = set(cfg.get("paused_streamers") or [])
    if paused:  # e.g. the live watcher still records them: no new clips of a paused streamer
        moments = [m for m in moments if (m.get("streamer_key") or m.get("streamer")) not in paused]
    moments = precheck(moments, state, notes)
    lanes = plan_lanes(moments, cfg, state)
    moments, lanes = look_back(moments, lanes, cfg, state, streamers, notes, sources, paused)
    if "proven" in sources and len(lanes["fresh"]) < lanes["fresh_target"]:
        print(f"\n  only {len(lanes['fresh'])}/{lanes['fresh_target']} fresh clip(s): source: proven (famous Shorts)")
        try:
            got = SOURCES["proven"](cfg, state, streamers, notes)
        except Exception as e:  # noqa: BLE001
            notes.append(f"proven: {type(e).__name__}: {e}")
            got = []
        print(f"  proven: {len(got)} candidate(s)")
        moments += precheck([m for m in got if (m.get("streamer_key") or m.get("streamer")) not in paused], state, notes)
        lanes = plan_lanes(moments, cfg, state)
    lanes["fresh"] = ai_gate(lanes["fresh"], notes)
    print(f"\n  {len(moments)} candidate moment(s): {len(lanes['fresh'])} fresh + {len(lanes['classics'])} classic queued"
          f" (targets: {lanes['fresh_target']} fresh, {lanes['classic_target']} classic"
          f"{', classics fill gaps' if lanes['fill'] else ''})")
    if dry_run:
        for n in notes:
            print(f"   note: {n}")
        for lane in ("fresh", "classics"):
            for m in lanes[lane]:
                print(f"   - [{lane}] {m.get('streamer')} [{m.get('source_kind')}] {m.get('timestamp')} score {m.get('score')} "
                      + (f"merit {m['merit']} {m.get('tier', '')} " if m.get("merit") is not None else "")
                      + f"{m.get('hook') or m.get('quote') or (m.get('crowd_titles') or [''])[0][:70]}")
        return []
    results: list[dict] = []

    import threading
    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
    lock = threading.Lock()
    counter = [max([int(x.name[:2]) for x in day_dir.glob("[0-9][0-9]_*") if x.is_dir()] or [0])]  # 2nd run same day: no name clash
    workers = max(1, int(cfg.get("workers", 3)))
    print(f"  working on {workers} clips at a time")

    def run_lane(queue: list[dict], target: int) -> int:
        """Several clips at once (downloads, judging, renders overlap); a finished or skipped clip frees
        its slot for the next moment in the queue, until the lane has its target."""
        made = 0
        todo = list(queue)
        running: dict = {}
        with ThreadPoolExecutor(max_workers=workers) as ex:
            def fill() -> None:
                while (todo and len(running) < workers and made + len(running) < target
                       and len(results) + len(running) < lanes.get("day_max", cfg["clips_per_day"])):
                    m = todo.pop(0)
                    with lock:
                        counter[0] += 1
                        i = counter[0]
                    running[ex.submit(produce, m, i, day_dir, cfg, streamers.get(m.get("streamer_key"), {}))] = (m, i)
            fill()
            while running:
                done, _ = wait(list(running), return_when=FIRST_COMPLETED)
                for f in done:
                    m, i = running.pop(f)
                    with lock:
                        state["moments_done"].append(moment_key(m))
                    try:
                        r = f.result()
                    except Exception as e:  # noqa: BLE001 - log it, move on to the next clip
                        notes.append(f"clip {i} ({m.get('streamer')} {m.get('timestamp')}) failed: {type(e).__name__}: {e}")
                        print(f"  ! clip {i} failed: {e}")
                        continue
                    if r is None:
                        why = _SKIPS.pop(i, "judge said no, no context line, a slur, or already made")
                        notes.append(f"{m.get('streamer')} {m.get('source_kind')} {m.get('timestamp')}: skipped ({why})")
                        continue
                    results.append(r)
                    made += 1
                    print(f"  + clip {len(results)}/{lanes.get('day_max', cfg['clips_per_day'])} ready: {Path(r['folder']).name}")
                fill()
        return made

    made_fresh = run_lane(lanes["fresh"], lanes["fresh_target"])
    classic_target = lanes["classic_target"] + (lanes["fresh_target"] - made_fresh if lanes["fill"] else 0)
    run_lane(lanes["classics"], classic_target)
    for w in day_dir.glob("_work_*"):
        import shutil
        shutil.rmtree(w, ignore_errors=True)
    if redo:  # keep the full history: a redo must not make tomorrow repeat old moments
        for k in ("vods_done", "moments_done"):
            saved[k] = list(dict.fromkeys(list(saved.get(k, [])) + state[k]))
        state = saved
    write_json(STATE, state)
    write_text(day_dir / "README.md", day_readme(day, results, notes))
    from .autopost import _QueueLock, _save
    new_folders = {r["folder"] for r in results}
    qf = day_dir / "queue.csv"
    with _QueueLock():  # a Post now at this moment must not have its "published" overwritten
        # a second run on the same day keeps the first run's rows (approved / posted ones included)
        old = [r for r in csv.DictReader(qf.open(encoding="utf-8")) if r.get("folder") not in new_folders] \
            if qf.exists() else []
        _save(qf, old + [{"folder": r["folder"], "platform": plat, "video": fi["video"], "qa_passed": fi["qa_passed"],
                          "status": "ready", "posted_url": "", "style": r.get("style") or "", "account": ""}
                         for r in results for plat, fi in r["files"].items()])
    try:  # several accounts? give each clip to ONE account per platform (config/accounts.json)
        from .accounts import assign
        assign(day_dir)
    except Exception as e:
        print(f"  ! account assignment skipped: {e}")
    write_json(day_dir / "run.json", {"day": day, "finished_at": iso(utcnow()), "minutes": round((time.time() - t0) / 60, 1),
                                      "clips": len(results), "sources": sources, "notes": notes})
    print(f"\n  done: {len(results)} clip(s) in {day_dir}  ({(time.time() - t0) / 60:.1f} min)")
    if cfg.get("instagram_autopublish") and results:
        print("  instagram_autopublish is on: the 'publish-instagram --next' task posts them one at a time")
    return results


def add_args(p) -> None:
    p.add_argument("--dry-run", action="store_true", help="find and rank moments, don't download/render")
    p.add_argument("--day", help="label for the output folder (default today)")
    p.add_argument("--redo", action="store_true",
                   help="re-cut moments that were already made (after an update) into posts/<day>-redo")


def run(args):
    return run_daily(dry_run=args.dry_run, day=args.day, redo=getattr(args, "redo", False))


def add_archive_args(p) -> None:
    p.add_argument("--streamers", help="comma list of streamer keys (default: daily.json streamers)")
    p.add_argument("--top", type=int, default=20)


def run_archive(args) -> list[dict]:
    """List the all-time favourites the archive source would pick (no downloads)."""
    cfg = load_config("daily.json")
    if args.streamers:
        cfg = {**cfg, "streamers": [s.strip() for s in args.streamers.split(",") if s.strip()]}
    notes: list[str] = []
    ms = sorted(collect_archive_moments(cfg, load_state(), load_config("streamers.json"), notes),
                key=lambda m: -float(m.get("score") or 0))
    for n in notes:
        print(f"   note: {n}")
    for m in ms[: args.top]:
        where = f"{m['vod_url']} @ {m['timestamp']}" if m.get("vod_url") else m.get("clip_url")
        said = (m.get("crowd_titles") or [""])[0][:70]
        print(f"  {m['score']:6.1f}  {m['streamer']:12} {m.get('source_date') or '?':10}  {where}  “{said}”")
    print(f"\n  {len(ms)} classic candidate(s). The daily run posts archive.per_day of them (config/daily.json).")
    return ms
