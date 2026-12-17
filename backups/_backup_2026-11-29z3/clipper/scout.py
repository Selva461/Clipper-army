"""Moment Scout (skills/viral-moment-scout.md) for VODs and live streams, driven by the Moment Radar.

Signals (radar.py fuses them; crowd votes outrank the streamer's own loudness):
  crowd    : chat velocity, emote-mix shift (laugh / hype / shock / ...), copypasta, unique chatters,
             viewer clips + their views, YouTube Most Replayed, live viewer jumps, clips made live
  streamer : loudness spikes; what they said (faster-whisper, only on candidate windows)
Then each candidate window is judged: the reaction is pinned to the loudest half-second, the
quote that set it off is pulled from the transcript, and Claude (the scout skill) or a heuristic
returns beats + type + hook.

VOD mode writes data/scout/<name>/moments.json (+ radar.json with every signal). Live mode keeps
a rolling buffer on disk and cuts each flagged moment to moment_*.mp4 within seconds.
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

from . import radar
from .common import (DATA_DIR, SKILLS_DIR, ClipperError, env, fmt_tc, iso, load_config, parse_dt, parse_tc, slug, utcnow,
                     write_json)

HOP = 0.5
SKILL = "viral-moment-scout.md"


# ------------------------------------------------------------------ signal maths
def loudness_curve(path: str | Path, hop: float = HOP) -> tuple[np.ndarray, np.ndarray]:
    from .media import iter_audio_blocks
    dbs = []
    for blk in iter_audio_blocks(path, 16000, 120.0):
        n = len(blk) // int(16000 * hop)
        if n:
            fr = blk[: n * int(16000 * hop)].reshape(n, -1)
            dbs.append(20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9))
    db = np.concatenate(dbs) if dbs else np.zeros(0)
    return np.arange(len(db)) * hop, db


def find_spikes(t: np.ndarray, db: np.ndarray, *, baseline_s: float = 120.0, spike_db: float = 10.0,
                min_len: float = 1.0, hop: float = HOP) -> list[dict]:
    """Sustained loudness >= baseline + spike_db for >= min_len. Baseline = rolling median of the past."""
    if len(db) < 10:
        return []
    k = max(3, int(baseline_s / hop))
    base = np.empty_like(db)
    for i in range(len(db)):
        lo = max(0, i - k)
        base[i] = np.median(db[lo:i]) if i - lo >= 6 else np.median(db[: max(6, i + 1)])
    above = db >= base + spike_db
    out, i = [], 0
    while i < len(above):
        if above[i]:
            j = i
            while j < len(above) and above[j]:
                j += 1
            if (j - i) * hop >= min_len:
                out.append({"t": float(t[i]), "dur": round((j - i) * hop, 1),
                            "strength": round(float((db[i:j] - base[i:j]).mean()), 1)})
            i = j
        else:
            i += 1
    return out


def chat_spikes(msg_times: list[float], bin_s: float = 5.0, ratio: float = 3.0, min_rate: float = 1.0) -> list[dict]:
    """Simple velocity-only spikes (kept for quick checks; the radar does the full version)."""
    if len(msg_times) < 20:
        return []
    arr = np.array(sorted(msg_times))
    bins = np.arange(0, arr[-1] + bin_s, bin_s)
    counts, _ = np.histogram(arr, bins)
    rate = counts / bin_s
    out = []
    for i in range(len(rate)):
        past = rate[max(0, i - 24):i]
        med = float(np.median(past)) if len(past) >= 6 else float(np.median(rate))
        if rate[i] >= min_rate and rate[i] >= ratio * max(med, 0.2):
            out.append({"t": float(bins[i]), "rate": round(float(rate[i]), 2), "ratio": round(float(rate[i] / max(med, 0.2)), 1)})
    return out


def merge_signals(loud: list[dict], chat: list[dict], window: float = 20.0) -> list[dict]:
    cands = [{"t": s["t"], "loud": s, "chat": None} for s in loud]
    for c in chat:  # chat reacts a few seconds AFTER the moment
        near = [x for x in cands if -5 <= c["t"] - x["t"] <= window]
        if near:
            best = min(near, key=lambda x: abs(c["t"] - x["t"]))
            if not best["chat"] or c["ratio"] > best["chat"]["ratio"]:
                best["chat"] = c
        else:
            cands.append({"t": max(0.0, c["t"] - 6.0), "loud": None, "chat": c})
    cands.sort(key=lambda x: x["t"])
    merged = []
    for c in cands:
        if merged and c["t"] - merged[-1]["t"] < window:
            m = merged[-1]
            m["loud"] = m["loud"] or c["loud"]
            m["chat"] = m["chat"] or c["chat"]
        else:
            merged.append(c)
    return merged


def signal_score(c: dict) -> float:
    loud = float(np.clip(((c["loud"] or {}).get("strength", 0) - 6) / 2, 0, 4))
    chat = float(np.clip(((c["chat"] or {}).get("ratio", 0) - 1), 0, 3))
    return round(loud + chat + (1.0 if c["loud"] and c["chat"] else 0.0), 2)


def keyword_score(lines: list[dict]) -> tuple[float, list[str]]:
    """Small bonus for stakes / reaction / laugh words in what the streamer said."""
    sp = load_config("moment_lexicon.json")["speech"]
    text = " ".join(ln["text"].lower() for ln in lines)
    hits = sorted({w for cat in ("stakes", "reaction", "laugh") for w in sp[cat] if w in text})
    words = sum(len(ln["text"].split()) for ln in lines)
    span = max(1.0, (lines[-1]["end"] - lines[0]["start"]) if lines else 1.0)
    return min(3.0, len([h for h in hits if h in sp["stakes"]]) + 0.5 * min(2, len([h for h in hits if h in sp["laugh"]]))) \
        + (1.0 if words / span > 1.0 else 0.0), hits


# ------------------------------------------------------------------------- chat
def _twitch_downloader_chat(url: str) -> list[dict] | None:
    """Fast path for long Twitch VODs if TwitchDownloaderCLI (github.com/lay295/TwitchDownloader)
    is on PATH: it downloads the whole chat in parallel. Untested here (no network) — falls back."""
    exe = shutil.which("TwitchDownloaderCLI") or shutil.which("TwitchDownloaderCLI.exe")
    m = re.search(r"twitch\.tv/videos/(\d+)", url)
    if not exe or not m:
        return None
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "chat.json"
        try:
            subprocess.run([exe, "chatdownload", "--id", m.group(1), "-o", str(out)], capture_output=True, timeout=3600)
            data = json.loads(out.read_text(encoding="utf-8"))
        except (OSError, subprocess.TimeoutExpired, ValueError):
            return None
    return [{"t": float(c["content_offset_seconds"]), "text": (c.get("message") or {}).get("body", ""),
             "author": ((c.get("commenter") or {}).get("name") or "").lower()}
            for c in data.get("comments", []) if c.get("content_offset_seconds") is not None] or None


def chat_replay_messages(url: str, max_minutes: float = 15.0) -> list[dict] | None:
    """[{'t': seconds into the VOD, 'text', 'author'}] from a YouTube/Twitch chat replay, or None.
    Replays of huge streams hold millions of messages, so chat-downloader stops after max_minutes
    (then only the first part of the VOD has chat). TwitchDownloaderCLI, if installed, gets it all."""
    fast = _twitch_downloader_chat(url)
    if fast:
        return fast
    try:
        from chat_downloader import ChatDownloader
    except ImportError:
        print("  (chat replay skipped: pip install chat-downloader)")
        return None
    out = []
    try:
        try:
            chat = ChatDownloader().get_chat(url, timeout=max_minutes * 60)
        except TypeError:  # older chat-downloader without `timeout`
            chat = ChatDownloader().get_chat(url)
        for m in chat:
            if m.get("time_in_seconds") is not None:
                out.append({"t": float(m["time_in_seconds"]), "text": m.get("message") or "",
                            "author": ((m.get("author") or {}).get("name") or "").lower()})
    except Exception as e:  # noqa: BLE001 - third-party scraper, many failure modes
        print(f"  (chat replay stopped: {e})")
    return out or None


def chat_replay_times(url: str, max_minutes: float = 15.0) -> list[float] | None:
    msgs = chat_replay_messages(url, max_minutes)
    return [m["t"] for m in msgs] if msgs else None


def vod_clips(url: str, platform: str) -> list[dict] | None:
    """Viewer clips of this VOD with their offsets (Twitch exact, Kick estimated). None if unavailable."""
    from .platforms import stream_source
    try:
        if platform == "twitch" and env("TWITCH_CLIENT_ID"):
            m = re.search(r"twitch\.tv/videos/(\d+)", url)
            got = stream_source("twitch").vod_by_id(m.group(1)) if m else None
            return stream_source("twitch").clips_for(*got) if got else None
        if platform == "kick":
            m = re.search(r"kick\.com/([\w-]+)/videos/([\w-]+)", url)
            if not m:
                return None
            ks = stream_source("kick")
            from datetime import datetime, timezone
            vod = next((v for v in ks.vods(m.group(1), datetime(2000, 1, 1, tzinfo=timezone.utc)) if v.vod_id == m.group(2)), None)
            return ks.clips_for(vod, m.group(1)) if vod else None
    except ClipperError as e:
        print(f"  (viewer clips unavailable: {e})")
    return None


# ----------------------------------------------------------------- judge windows
def window_lines(audio_file: Path, t: float, before: float = 30.0, after: float = 8.0,
                 prompt: str | None = None) -> list[dict]:
    """Transcript of [t-before, t+after] in FILE time (only this window is transcribed)."""
    from .captions import transcribe
    from .media import run
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "w.wav"
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0.0, t - before):.2f}", "-i", str(audio_file),
             "-t", f"{before + after:.2f}", "-vn", "-ac", "1", "-ar", "16000", str(wav)])
        lines = transcribe(wav, cache=False, prompt=prompt)["lines"]
    off = max(0.0, t - before)
    return [{"start": ln["start"] + off, "end": ln["end"] + off, "text": ln["text"]} for ln in lines]


def refine_reaction(t: np.ndarray, db: np.ndarray, cand: dict) -> float:
    """Pin the reaction to the onset of the loudest burst near the radar's 5 s-bin guess (stream time).
    When the radar only had chat (anchor = chat_lag_estimate), search the 35 s before the spike."""
    guess, spike = float(cand["t"]), float(cand.get("spike_t", cand["t"]))
    back = 35.0 if cand.get("anchor") == "chat_lag_estimate" else 6.0
    lo, hi = cand.get("search") or (min(guess, spike) - back, max(guess, spike) + 4.0)
    sel = (t >= lo) & (t <= hi)
    if not sel.any():
        return guess
    ctx = db[(t >= lo - 60) & (t <= hi)]
    ts, ds = t[sel], db[sel]
    j = int(np.argmax(ds))
    if ds[j] - float(np.median(ctx)) < 6.0:
        return guess
    while j > 0 and ds[j - 1] >= ds[j] - 6.0 and ds[j - 1] - float(np.median(ctx)) >= 6.0:
        j -= 1  # the reaction BEGINS here (onset), not at its loudest half-second
    return float(ts[j])


MAX_SETUP_S = 25.0   # never start more than this before the reaction
RUN_GAP_S = 3.0      # speech lines closer than this belong to one conversation


def premise_start(lines: list[dict], reaction: float, clip_start: float | None = None) -> float | None:
    """Where the CONTEXT starts: walk back from the reaction through the conversation that leads to it
    (lines less than RUN_GAP_S apart), and never start later than where viewers started their own clip
    of it (they chose the context). Snapped to the start of a sentence."""
    floor = reaction - MAX_SETUP_S
    prev = [ln for ln in lines if floor <= ln["start"] <= reaction]
    start = None
    for ln in reversed(prev):
        if start is not None and start - ln["end"] > RUN_GAP_S:
            break
        start = ln["start"]
    if clip_start is not None and floor <= clip_start < (start if start is not None else reaction):
        covering = [ln for ln in lines if ln["start"] <= clip_start + 0.5 and ln["end"] >= clip_start]
        start = covering[0]["start"] if covering else clip_start
    return start


GENERIC_TITLE = re.compile(r"^(a |the |another )?((random|funny|crazy|insane|best|new|cool|good)\s+)*"
                           r"(clip|moment|video|highlight|stream)s?(\s+(of|from)\s+[\w' ]{1,24})?"
                           r"(\s*(part|pt\.?)\s*\d+)?$", re.I)


def crowd_hook(titles: list[str] | None, streamer: str = "") -> str | None:
    """The best viewer clip title / timestamp comment as the context line ("Speed Discovers Hulk in GTA 6").
    Needs 3+ words, isn't just the streamer's name or a generic label ("a random clip of speed"), max 70 chars."""
    import unicodedata
    for t in titles or []:
        t = unicodedata.normalize("NFKC", t or "")
        if sum(ch.isascii() for ch in t) >= 0.8 * max(1, len(t)):  # "Dòllàrs" -> "Dollars" (filter-dodging accents)
            t = "".join(ch for ch in unicodedata.normalize("NFKD", t) if not unicodedata.combining(ch))
        if len(TIMECODE.findall(t)) >= 2 or (t.count("\n") >= 1 and TIMECODE.search(t)):
            continue  # a timestamp list ("1-0 goal 2:06:15 / Full-time 2:14:55"), not a title
        t = TIMECODE.sub(" ", t)  # stream clock anywhere in the title
        if CLOCK_WORDS.search(t):
            continue  # "full-time whistle", "half time": match admin, not the moment
        t = MATCH_CLOCK.sub(" ", t)  # goal minutes ("in the 90+1'")
        t = re.sub(r"https?://\S+", "", t)
        t = re.sub(r"\s+", " ", t).strip(" -–|")
        if GENERIC_TITLE.match(t.strip(" !?.")):
            continue
        if len(re.findall(r"[A-Za-z]{2,}", t)) >= 3 and len(t) <= 70 and t.lower() != (streamer or "").lower():
            return t
    return match_name(titles)


TIMECODE = re.compile(r"\(?\b\d{1,2}(?::\d{2}){1,2}\b\)?")
MATCH_CLOCK = re.compile(r"(?:\b(?:in|at) (?:the )?)?\b\d{1,3}(?:\+\d{1,2})?['’′]", re.I)
CLOCK_WORDS = re.compile(r"\b(?:full[- ]?time|half[- ]?time|kick[- ]?off|extra time|stoppage time)\b", re.I)
VS = re.compile(r"\b([A-Z][A-Za-z.]+(?: [A-Z][A-Za-z.]+)?)\s+(?:vs\.?|v\.?|versus)\s+([A-Z][A-Za-z.]+(?: [A-Z][A-Za-z.]+)?)\b")


def match_name(titles: list[str] | None) -> str | None:
    """Sports fallback when every viewer title is a timestamp list: just the match ("Portugal vs Spain")."""
    for t in titles or []:
        m = VS.search(t or "")
        if m:
            return f"{m.group(1)} vs {m.group(2)}"
    return None


def heuristic_moment(c: dict, lines: list[dict]) -> dict:
    """No LLM: reaction = pinned peak; the clip starts where the context starts (the conversation that
    leads to the reaction, or where viewers started their clips); the context line on screen is the
    best viewer clip title. For funny moments the quote is the last real line before the laugh."""
    stakes_kw = load_config("moment_lexicon.json")["speech"]["stakes"]
    reaction = float(c["t"])
    before = [ln for ln in lines if ln["start"] <= reaction + 0.5 and ln["end"] >= reaction - 12]
    quote_ln = next((ln for ln in reversed(before) if len(ln["text"].split()) >= 4), before[-1] if before else None)
    start = premise_start(lines, reaction, c.get("clip_start"))
    if c.get("type") == "funny" and quote_ln:
        payoff = min(quote_ln["start"], reaction)
    else:
        payoff = max(reaction - 1.5, start if start is not None else reaction - 8.0)
    if start is None:
        start = next((ln["start"] for ln in lines if reaction - 25 <= ln["start"] <= reaction and
                      any(k in ln["text"].lower() for k in stakes_kw)), max(0.0, reaction - 8.0))
    stakes = min(start, payoff)
    from .styles import context_line
    hook, hook_source = context_line(c.get("streamer", ""), crowd_hook(list(c.get("crowd_titles") or []) + ([c["vod_title"]] if c.get("vod_title") else []),
                                                c.get("streamer", "")),
                                     quote_ln["text"] if quote_ln else None, c.get("type"))
    after = [ln["end"] for ln in lines if reaction - 0.5 <= ln["start"] <= reaction + 4.0]
    return {"speech_after": fmt_tc(max(after)) if after else None, "timestamp": fmt_tc(stakes), "setup_start": fmt_tc(max(0.0, stakes - 3)), "stakes_t": fmt_tc(stakes),
            "payoff": fmt_tc(payoff), "reaction": fmt_tc(reaction), "type": c.get("type"),
            "quote": quote_ln["text"].strip() if quote_ln else None, "hook": hook,
            "hook_source": hook_source, "why_viral": None,
            "beats_source": "heuristic — check the cut before posting"}


def llm_judge(c: dict, lines: list[dict], streamer: str, platform: str) -> list[dict]:
    from .llm import ask, parse_json
    skill = (SKILLS_DIR / SKILL).read_text(encoding="utf-8")
    tx = "\n".join(f"[{fmt_tc(ln['start'])}] {ln['text']}" for ln in lines) or "(no speech found)"
    sig = {"radar_type": c.get("type"), "radar_score": c.get("score"), "reaction_peak_at": fmt_tc(c["t"]),
           "crowd_spike_at": fmt_tc(c.get("spike_t", c["t"])), "anchor": c.get("anchor"),
           "signals": c.get("parts"), "fame": c.get("fame"), "chat_said": c.get("chat_said", []),
           "crowd_clip_titles": c.get("crowd_titles", []),
           "classic": bool(c.get("classic")), "original_date": c.get("source_date")}
    msg = (f"Streamer: {streamer} ({platform}). Window around {fmt_tc(c['t'])}.\n\nSIGNALS\n{json.dumps(sig)}\n\n"
           f"TRANSCRIPT\n{tx}\n\nReturn the JSON exactly as the skill specifies.")
    return [m for m in parse_json(ask(skill, msg, max_tokens=1500)).get("moments", []) if m.get("flag")]


def judge_window(audio: Path, file_offset: float, cand: dict, *, streamer: str, platform: str, use_llm: bool,
                 use_transcript: bool = True, loud: tuple | None = None) -> list[dict]:
    """One radar candidate (stream time) -> judged moment(s) with beats. `audio` is a full VOD
    (file_offset 0) or a downloaded window (file_offset = where it starts in the stream)."""
    from .captions import whisper_prompt
    from .llm import available
    t, db = loud if loud is not None else loudness_curve(audio)
    c = {**cand, "t": refine_reaction(np.asarray(t) + file_offset, np.asarray(db), cand), "streamer": streamer}
    lines: list[dict] = []
    if use_transcript:
        try:
            lines = [{**ln, "start": ln["start"] + file_offset, "end": ln["end"] + file_offset}
                     for ln in window_lines(audio, c["t"] - file_offset, prompt=whisper_prompt(
                         streamer, crowd_hook(c.get("crowd_titles"), streamer)))]
        except ClipperError as e:
            print(f"  (transcript off: {e})")
    ks, hits = keyword_score(lines) if lines else (0.0, [])
    if c.get("type") in (None, "crowd", "unknown"):  # crowd/replay windows have no chat: read the speech
        laugh = load_config("moment_lexicon.json")["speech"]["laugh"]
        near = " ".join(ln["text"].lower() for ln in lines if c["t"] - 10 <= ln["start"] <= c["t"] + 4)
        c["type"] = "funny" if any(w in near for w in laugh) else "reaction"
    base = {"type": c.get("type"), "fame": c.get("fame", {}), "keywords": hits,
            "radar": {k: c.get(k) for k in ("score", "parts", "anchor", "spike_t", "chat_said") if c.get(k) is not None},
            "score": round(float(c.get("score") or 0) + ks, 2)}
    if use_llm and available():
        out = []
        for m in llm_judge(c, lines, streamer, platform):
            llm = float(m.get("score") or 7)
            out.append({**base, **m, "llm_score": llm, "score": round(base["score"] * llm / 7.0, 2), "beats_source": "llm",
                        "hook_source": "llm" if m.get("hook") else None})
        return [flag_unsafe(m, lines) for m in out]
    return [flag_unsafe({**base, **heuristic_moment(c, lines)}, lines)]


def flag_unsafe(m: dict, lines: list[dict]) -> dict:
    """Mark a moment that must not be posted (a hate slur said inside the clip)."""
    from .safety import unsafe_in
    try:
        a = parse_tc(m.get("setup_start") or m.get("stakes_t") or m.get("timestamp")) - 2.0
        b = parse_tc(m.get("reaction") or m.get("payoff") or m.get("timestamp")) + 5.0
    except (TypeError, ValueError):
        return m
    why = unsafe_in(lines, a, b)
    return {**m, "unsafe": why} if why else m


# ---------------------------------------------------------------------- VOD scan
def scan_vod(src: str, *, streamer: str = "", stream_platform: str = "", top: int = 8, use_chat: bool = True,
             use_transcript: bool = True, use_llm: bool = False, out_dir: Path | None = None,
             clips: list[dict] | None = None, heatmap: list[dict] | None = None,
             duration: float | None = None) -> list[dict]:
    """duration (the VOD length) enables the fast path: when chat / viewer clips / Most Replayed exist, only
    ~1 min of audio around each crowd peak is downloaded, instead of the whole stream's audio."""
    from .media import download
    out_dir = out_dir or DATA_DIR / "scout" / slug(f"{streamer}-{Path(src).stem if Path(src).exists() else src[-24:]}")
    out_dir.mkdir(parents=True, exist_ok=True)
    is_url = not Path(src).exists()
    # the cheap crowd signals first (text and small JSON, no audio)
    msgs = chat_replay_messages(src) if use_chat and is_url and stream_platform in ("youtube", "twitch") else None
    if clips is None and is_url:
        clips = vod_clips(src, stream_platform)
    if heatmap is None and is_url and stream_platform == "youtube":
        heatmap = radar.youtube_heatmap(src)
    if is_url and duration and (msgs or clips or heatmap):
        return _scan_windows(src, duration, msgs, clips, heatmap, streamer=streamer, stream_platform=stream_platform,
                             top=top, use_transcript=use_transcript, use_llm=use_llm, out_dir=out_dir)
    audio = Path(src) if not is_url else download(src, out_dir / "vod_audio", audio_only=True)
    print(f"  radar: loudness over {audio.name} ...")
    t, db = loudness_curve(audio)
    duration = float(t[-1]) if len(t) else 0.0
    res = radar.scan_signals(duration, loud=(t, db), msgs=msgs, clips=clips, heatmap=heatmap, top=top * 3)
    print(f"  radar: {len(msgs or [])} chat msgs, {len(clips or [])} viewer clips, "
          f"Most Replayed {'yes' if heatmap else 'no'} -> {len(res['moments'])} candidates")
    for c in res["moments"][:10]:
        print("   ", radar.describe(c))
    radar.save_curve(out_dir / "radar.json", res)
    moments = []
    for c in res["moments"]:
        for m in judge_window(audio, 0.0, c, streamer=streamer, platform=stream_platform, use_llm=use_llm,
                              use_transcript=use_transcript, loud=(t, db)):
            moments.append({"streamer": streamer, "stream_platform": stream_platform,
                            "stream_url": src if is_url else None, **m})
        if len(moments) >= top * 2 and not use_llm:
            break
    moments.sort(key=lambda m: -float(m["score"] or 0))
    moments = moments[:top]
    if is_url and audio.exists():
        audio.unlink()  # VOD audio can be GBs; the picked moments are re-downloaded as short windows
    write_json(out_dir / "moments.json", {"source": src, "scanned_at": iso(utcnow()), "signals_used": res["signals_used"],
                                          "moments": moments})
    for m in moments:
        q = f'  "{m["quote"][:60]}"' if m.get("quote") else ""
        print(f"  [{m['timestamp']}] {m.get('type') or '':8} score {m['score']}  {m.get('hook') or ''}{q}  {m['beats_source']}")
    print(f"  wrote {out_dir / 'moments.json'}")
    return moments


WIN_BEFORE, WIN_AFTER = 45.0, 15.0  # audio kept around a crowd peak (judge_window reads 30 s before, 8 s after)


def _scan_windows(src: str, duration: float, msgs, clips, heatmap, *, streamer: str, stream_platform: str, top: int,
                  use_transcript: bool, use_llm: bool, out_dir: Path) -> list[dict]:
    """Fast path of scan_vod: rank by the crowd signals, then download and judge only a short audio window
    per candidate. Same judging as the full scan; the stream's own loudness is measured inside each window."""
    from .media import download
    res = radar.scan_signals(duration, msgs=msgs, clips=clips, heatmap=heatmap, top=top * 3)
    print(f"  radar (fast): {len(msgs or [])} chat msgs, {len(clips or [])} viewer clips, "
          f"Most Replayed {'yes' if heatmap else 'no'} -> {len(res['moments'])} candidates; "
          f"downloading only ~{WIN_BEFORE + WIN_AFTER:.0f} s of audio per candidate, not the whole stream")
    for c in res["moments"][:10]:
        print("   ", radar.describe(c))
    radar.save_curve(out_dir / "radar.json", res)
    moments = []
    for i, c in enumerate(res["moments"]):
        a, b = max(0.0, c["t"] - WIN_BEFORE), min(duration, c["t"] + WIN_AFTER)
        try:
            win = download(src, out_dir / f"win_{i:02d}", section=(a, b), audio_only=True)
        except ClipperError as e:
            print(f"  window {fmt_tc(c['t'])} skipped ({str(e)[:100]})")
            continue
        try:
            for m in judge_window(win, a, c, streamer=streamer, platform=stream_platform, use_llm=use_llm,
                                  use_transcript=use_transcript):
                moments.append({"streamer": streamer, "stream_platform": stream_platform, "stream_url": src, **m})
        finally:
            win.unlink(missing_ok=True)
        if len(moments) >= top * 2 and not use_llm:
            break
    moments.sort(key=lambda m: -float(m["score"] or 0))
    moments = moments[:top]
    write_json(out_dir / "moments.json", {"source": src, "scanned_at": iso(utcnow()), "signals_used": res["signals_used"],
                                          "moments": moments, "fast": True})
    for m in moments:
        q = f'  "{m["quote"][:60]}"' if m.get("quote") else ""
        print(f"  [{m['timestamp']}] {m.get('type') or '':8} score {m['score']}  {m.get('hook') or ''}{q}  {m['beats_source']}")
    return moments


# ---------------------------------------------------------------------- live
class LiveWatcher(threading.Thread):
    """One live stream: rolling 10 s segments on disk + chat + viewer count + clips being made,
    fused by the radar every few seconds; each moment is cut from the buffer immediately."""

    def __init__(self, url: str, streamer: str, platform: str, handle: str, out_dir: Path, stop: threading.Event,
                 use_llm: bool = False, keep_segments: int = 42, pre: float = 40.0, post: float = 10.0):
        super().__init__(daemon=True)
        self.url, self.streamer, self.platform, self.handle = url, streamer, platform, handle
        self.out, self.stop, self.use_llm = out_dir, stop, use_llm
        self.keep, self.pre, self.post = keep_segments, pre, post
        self.lock = threading.Lock()
        self.msgs: list[dict] = []
        self.viewers: list[tuple[float, int]] = []
        self.clips: dict[str, dict] = {}

    def _feed(self, t0: float):
        from .platforms import chat_reader

        def on_msg(ev: dict):
            with self.lock:
                self.msgs.append({**ev, "t": ev["t"] - t0})
        reader = chat_reader(self.platform)
        if reader:
            threading.Thread(target=reader, args=(self.handle, on_msg, self.stop), daemon=True).start()
        threading.Thread(target=self._poll, args=(t0,), daemon=True).start()

    def _poll(self, t0: float):
        """Every minute: concurrent viewers; every 2 minutes: clips viewers just made."""
        from .platforms import stream_source, viewer_count
        n = 0
        while not self.stop.wait(60):
            v = viewer_count(self.platform, self.handle)
            if v:
                with self.lock:
                    self.viewers.append((time.time() - t0, v))
            n += 1
            if n % 2 or self.platform not in ("twitch", "kick"):
                continue
            try:
                rows = stream_source(self.platform).top_clips(self.handle, hours=0.5)
            except Exception:  # noqa: BLE001 - polling is best-effort
                rows = []
            for c in rows:
                created = parse_dt(c.get("created_at"))
                if created:
                    with self.lock:
                        self.clips[c["url"]] = {**c, "offset": created.timestamp() - t0 - float(c["duration"])}

    def run(self):
        from .media import decode_audio, need, ytdlp_base
        need("ffmpeg")
        live_min = float(radar.cfg().get("live_min_score", 6.0))
        while not self.stop.is_set():
            buf = self.out / "buffer"
            buf.mkdir(parents=True, exist_ok=True)
            for f in buf.glob("*"):
                f.unlink()
            yt = subprocess.Popen(ytdlp_base() + ["-q", "-o", "-", "-f", "best", self.url], stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL)
            ff = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-i", "pipe:0", "-c", "copy", "-f", "segment",
                                   "-segment_time", "10", "-segment_wrap", str(self.keep), "-segment_list",
                                   str(buf / "list.csv"), "-segment_list_type", "csv", "-reset_timestamps", "1",
                                   str(buf / "seg_%03d.ts")], stdin=yt.stdout)
            t0 = time.time()
            self._feed(t0)
            print(f"  live: watching {self.streamer} on {self.platform} ({self.url})")
            seen, ts, dbs, flagged = 0, [], [], []
            while not self.stop.is_set() and ff.poll() is None:
                time.sleep(3)
                rows = list(csv.reader((buf / "list.csv").open())) if (buf / "list.csv").exists() else []
                for name, start, end in rows[seen:]:
                    a = decode_audio(buf / name)
                    n = len(a) // 8000
                    if n:
                        fr = a[: n * 8000].reshape(n, -1)
                        dbs += list(20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9))
                        ts += list(float(start) + np.arange(n) * HOP)
                seen = len(rows)
                if len(ts) < 120:
                    continue
                ts, dbs = ts[-1200:], dbs[-1200:]  # the last 10 minutes
                with self.lock:
                    self.msgs = [m for m in self.msgs if m["t"] >= ts[0] - 5]
                    self.viewers = [v for v in self.viewers if v[0] >= ts[0] - 300]
                    msgs, viewers, clips = list(self.msgs), list(self.viewers), list(self.clips.values())
                res = radar.scan_signals(ts[-1], t_offset=ts[0], loud=(np.array(ts), np.array(dbs)), msgs=msgs,
                                         clips=clips, viewers=viewers, top=5, min_score=live_min)
                for c in res["moments"]:
                    if ts[-1] >= c["spike_t"] + self.post and all(abs(c["t"] - f) > 45 for f in flagged):
                        flagged.append(c["t"])
                        self._save_moment(c, rows)
            for p in (ff, yt):
                p.kill()
            if not self.stop.is_set():
                print(f"  live: {self.streamer} not live / stream ended — retrying in 5 min")
                self.stop.wait(300)

    def _save_moment(self, c: dict, rows: list[list[str]]):
        from .media import run
        a, b = min(c["window"][0], c["t"] - self.pre), max(c["window"][1], c["t"] + self.post)
        use = [r for r in rows[-self.keep:] if float(r[2]) > a and float(r[1]) < b]
        if not use:
            return
        stamp = time.strftime("%Y%m%d-%H%M%S")
        lst = self.out / f"concat_{stamp}.txt"
        lst.write_text("".join(f"file '{(self.out / 'buffer' / r[0]).as_posix()}'\n" for r in use))
        clip = self.out / f"moment_{stamp}.mp4"
        try:
            run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(clip)])
        finally:
            lst.unlink(missing_ok=True)
        off = float(use[0][1])
        m = {"streamer": self.streamer, "stream_platform": self.platform, "live_url": self.url, "file": str(clip),
             "file_offset_sec": off, "detected_at": iso(utcnow()), "source_kind": "live"}
        judged = judge_window(clip, off, c, streamer=self.streamer, platform=self.platform, use_llm=self.use_llm)
        if not judged:  # the judge rejected it
            clip.unlink(missing_ok=True)
            return
        m.update(judged[0])
        write_json(clip.with_suffix(".json"), m)
        print(f"  live: MOMENT {self.streamer} {m.get('type')} at {fmt_tc(c['t'])} -> {clip.name}  {m.get('hook') or ''}")


def watch_live(targets: list[dict], hours: float | None, use_llm: bool) -> None:
    stop = threading.Event()
    day = time.strftime("%Y-%m-%d")
    workers = [LiveWatcher(t["url"], t["streamer"], t["platform"], t["handle"],
                           DATA_DIR / "live" / slug(t["streamer"]) / day / t["platform"], stop, use_llm) for t in targets]
    for w in workers:
        w.start()
    try:
        stop.wait(hours * 3600 if hours else None)
    except KeyboardInterrupt:
        pass
    stop.set()
    print("  live: stopping")


# ----------------------------------------------------------------------------- cli
def add_args(p) -> None:
    p.add_argument("--vod", help="VOD URL (YouTube/Twitch/Kick) or a local video/audio file")
    p.add_argument("--streamer", default="", help="streamer name for labels")
    p.add_argument("--stream-platform", default="", choices=["", "youtube", "twitch", "kick"])
    p.add_argument("--top", type=int, default=8)
    p.add_argument("--no-chat", action="store_true")
    p.add_argument("--no-transcript", action="store_true")
    p.add_argument("--llm", action="store_true", help="Claude judges each window with the scout skill")
    p.add_argument("--live", nargs="*", help="watch live: URLs, or nothing to use --streamers")
    p.add_argument("--streamers", help="comma list of streamer keys from config/streamers.json (live mode)")
    p.add_argument("--hours", type=float, help="stop live watching after N hours")


def run(args):
    if args.vod:
        from .platforms import stream_platform_of
        plat = args.stream_platform or (stream_platform_of(args.vod) or "")
        return scan_vod(args.vod, streamer=args.streamer, stream_platform=plat, top=args.top,
                        use_chat=not args.no_chat, use_transcript=not args.no_transcript, use_llm=args.llm)
    if args.live is not None:
        from .platforms import live_url, stream_platform_of
        from .stream_finder import channels_of
        def handle_of(u: str) -> str:
            m = re.search(r"youtube\.com/(@[\w.-]+)", u)
            return m.group(1) if m else u.rstrip("/").split("/")[-1].lstrip("@")
        targets = [{"url": u, "streamer": args.streamer or handle_of(u).lstrip("@"),
                    "platform": stream_platform_of(u) or "", "handle": handle_of(u)} for u in args.live]
        if args.streamers:
            cfg = load_config("streamers.json")
            for key in [s.strip() for s in args.streamers.split(",") if s.strip()]:
                if key not in cfg:
                    raise ClipperError(f"{key} not in config/streamers.json (add it with `add-streamer`)")
                for plat, handle in channels_of(cfg[key]).items():
                    targets.append({"url": live_url(plat, handle), "streamer": cfg[key].get("display", key),
                                    "platform": plat, "handle": handle})
        if not targets:
            raise ClipperError("Give live URLs or --streamers")
        return watch_live(targets, args.hours, args.llm)
    raise ClipperError("Use --vod URL|FILE or --live [URLS] [--streamers a,b]")
