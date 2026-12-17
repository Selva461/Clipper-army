"""Moment Radar — find famous, viral and funny moments by fusing CROWD and STREAMER signals.

What existing tools do (researched Nov 2026) and what this module takes from each:
  * chat velocity vs the stream's own baseline, in short windows; chat reacts AFTER the moment,
    so the clip starts well before the spike (OpusClip's chat-replay workflow)
  * which emotes explode: KEKW/LUL walls = laughter, Pog/W = hype, ???/monkaS = shock (Eklipse;
    the "VOD Highlight Analyzer" userscript's weighted emote lexicon)
  * copypasta + unique chatters, so a spike must come from many different people (Klypra)
  * viewer clips and their views: the audience already voted (Twitch "top clips")
  * YouTube "Most Replayed": where viewers rewatch (yt-dlp exposes it as `heatmap`)
  * the streamer's own loudness spike (every energy-based clipper)
  * live only: concurrent-viewer jumps and clips being made right now

What it adds on top:
  * emote MIX SHIFT against this stream's own baseline, not raw counts — a chat that always spams
    KEKW isn't always laughing, and mega-streams in slow/emote-only mode can't spike in volume
  * chat says WHAT happened, audio says WHEN: a chat-driven peak is pinned to the streamer's
    loudest moment in the 35 s before it (else backdated by a typical chat lag)
  * raids filtered out of viewer jumps; repeated-word spam and few-account bursts damped
  * every candidate carries its type (funny / hype / shock / sad / cringe / reaction / crowd),
    "fame" evidence (clips, views, replays) and what the crowd actually typed

Every signal is a strength curve on 5 s bins (0 = nothing, 5 = huge); config/radar.json weights
them; the strongest separated peaks become candidates for the judge (LLM skill or heuristic).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

from .common import fmt_tc, load_config

EMOTIONS = ("laugh", "hype", "shock", "sad", "cringe", "clip_call")
CHAT_PARTS = ("chat_velocity", "copypasta") + EMOTIONS
LAUGH_RE = re.compile(r"(?<![a-z])(?:(?:ha){2,}h?|(?:he){3,}|(?:ja){2,}|lo+l|lmf?a+o+|kek+w*|xd+)(?![a-z])")
KICK_EMOTE = re.compile(r"\[emote:\d+:([^\]]+)\]")


def cfg() -> dict:
    return load_config("radar.json")


@dataclass
class Signal:
    name: str
    v: np.ndarray  # strength per bin


# ----------------------------------------------------------------------- helpers
def n_bins(duration: float, bin_s: float) -> int:
    return max(1, int(np.ceil(max(duration, 0.0) / bin_s)) + 1)


def past_median(x: np.ndarray, k: int, floor: float = 0.0) -> np.ndarray:
    """Median of the previous k bins (causal baseline; early bins use the first bins)."""
    out = np.empty(len(x), dtype=float)
    for i in range(len(x)):
        lo = max(0, i - k)
        seg = x[lo:i] if i - lo >= 4 else x[: min(len(x), max(4, i + 1))]
        out[i] = max(float(np.median(seg)), floor)
    return out


def _squeeze(w: str) -> str:
    return re.sub(r"(.)\1+", r"\1", w)


def norm_msg(text: str) -> str:
    """Lowercase, Kick emote codes -> names, 3+ repeated chars -> 2, repeated words -> one."""
    t = KICK_EMOTE.sub(r"\1", text or "").lower()
    t = re.sub(r"(.)\1{2,}", r"\1\1", t)
    words = t.split()
    out = [w for i, w in enumerate(words) if i == 0 or w != words[i - 1]]
    return " ".join(out).strip()


def message_emotions(text: str, lexicon: dict) -> dict[str, float]:
    """Max lexicon weight per category for one chat message.
    Words of <= 4 letters match whole words only (so 'w' isn't in 'what', 'f' isn't in 'fun')."""
    t = norm_msg(text)
    toks = re.findall(r"[\w']+", t)
    words = set(toks) | {_squeeze(w) for w in toks}
    only_q = bool(re.fullmatch(r"[?¿\s]+", t))
    out: dict[str, float] = {}
    for cat, entries in lexicon.items():
        best = 0.0
        for key, w in entries.items():
            k = key.lower()
            if k == "?":
                hit = only_q
            elif " " in k:
                hit = re.search(rf"(?<![\w']){re.escape(k)}(?![\w'])", t) is not None
            elif re.fullmatch(r"[\w']+", k):
                hit = (k in words or _squeeze(k) in words) if len(k) <= 4 else any(k in x for x in words)
            else:  # emoji / symbols
                hit = k in t
            if hit:
                best = max(best, float(w))
        if best:
            out[cat] = best
    if "laugh" in lexicon and LAUGH_RE.search(t):
        out["laugh"] = max(out.get("laugh", 0.0), 0.6)
    return out


# --------------------------------------------------------------------- crowd: chat
# Sub trains, gift subs, bits and raid announcements: many "chatters" at once, but no moment (Meta research 3.6)
NOTICE = re.compile(r"\b(gifted (?:a|\d+)|gifting \d+|subscribed (?:at|with|for)|resubscribed|is raiding|raided|"
                    r"raiders?|sub ?train|cheer\d+|just subscribed|tier [123] sub)", re.IGNORECASE)


def chat_signals(msgs: list[dict], duration: float, bin_s: float = 5.0) -> dict[str, Signal]:
    """msgs: [{'t': s, 'author': str, 'text': str}] -> velocity, emotion-shift and copypasta curves.
    When authors are known, each person counts once per bin: a spike needs many different people,
    so a few accounts spamming can't fake one."""
    lex = load_config("moment_lexicon.json")["chat"]
    nb = n_bins(duration, bin_s)
    count = np.zeros(nb)
    emo = {c: np.zeros(nb) for c in EMOTIONS}
    texts: list[Counter] = [Counter() for _ in range(nb)]
    seen: set[tuple[int, str]] = set()
    for m in msgs:
        if m.get("kind", "msg") != "msg" or NOTICE.search(m.get("text") or ""):
            continue
        i = int(float(m["t"]) // bin_s)
        if not 0 <= i < nb:
            continue
        who = m.get("author")
        if who:
            if (i, who) in seen:
                continue
            seen.add((i, who))
        count[i] += 1
        txt = m.get("text") or ""
        if txt:
            texts[i][norm_msg(txt)[:60]] += 1
            for c, w in message_emotions(txt, lex).items():
                emo[c][i] += w
    k = max(4, int(120 / bin_s))  # 2-minute baseline
    base = past_median(count, k, floor=0.5)
    ratio = count / base
    z = (count - base) / np.sqrt(base)  # Poisson-ish: is the jump bigger than chance?
    velocity = np.minimum(np.clip(ratio - 1.0, 0, 5), np.clip((z - 3.0) / 2.0, 0, 5))
    busy = np.clip(0.5 + 0.5 * (ratio - 1.0), 0.5, 1.0)  # emote shifts count even when chat can't get faster
    out = {"chat_velocity": Signal("chat_velocity", velocity)}
    safe = np.maximum(count, 1)
    for c in EMOTIONS:
        share = emo[c] / safe
        excess = share - past_median(share, k)
        out[c] = Signal(c, np.clip(excess * 6.0, 0, 5) * busy * (count >= 3))
    top = np.array([t.most_common(1)[0][1] / c if c >= 8 and t else 0.0 for t, c in zip(texts, count)])
    surge = np.clip((ratio - 1.0) / 1.0, 0, 1)  # a copypasta WAVE comes with more chatters than usual
    out["copypasta"] = Signal("copypasta", np.clip((top - past_median(top, k)) * 8.0, 0, 5) * surge)
    out["_count"] = Signal("_count", count)
    out["_texts"] = Signal("_texts", np.array(texts, dtype=object))
    return out


def chat_sample(chat: dict | None, t0: float, t1: float, bin_s: float, n: int = 6) -> list[list]:
    """What the crowd typed most in [t0, t1]: [[message, count], ...] — the judge reads this."""
    if not chat or "_texts" not in chat:
        return []
    c: Counter = Counter()
    for i in range(max(0, int(t0 // bin_s)), min(len(chat["_texts"].v), int(t1 // bin_s) + 1)):
        c.update(chat["_texts"].v[i])
    return [[m, k] for m, k in c.most_common(n) if k >= 2]


# ------------------------------------------------------------- crowd: clips, replays
def clip_signal(clips: list[dict], duration: float, bin_s: float = 5.0) -> Signal:
    """Viewer clips -> votes on the bins they cover, weighted by their views (log scale)."""
    v = np.zeros(n_bins(duration, bin_s))
    for c in clips:
        if c.get("offset") is None:
            continue
        a = float(c["offset"])
        b = a + float(c.get("duration") or 30.0)
        w = np.log10(10 + float(c.get("views") or 0))  # 1 for an unseen clip, ~4 for 10k views
        i0, i1 = int(a // bin_s), int(b // bin_s) + 1
        v[max(0, i0):max(0, min(len(v), i1))] += w
    return Signal("clips", np.clip(v, 0, 5))


def cluster_clips(clips: list[dict], gap_s: float = 20.0) -> list[dict]:
    """Viewer clips of the same moment -> one crowd moment, ranked by total views.
    Twitch's default clip ends when the viewer pressed the button, so the moment sits late in it."""
    with_t = sorted([c for c in clips if c.get("offset") is not None], key=lambda c: float(c["offset"]))
    groups: list[list[dict]] = []
    for c in with_t:
        a = float(c["offset"])
        if groups and a <= max(float(g["offset"]) + float(g.get("duration") or 30) for g in groups[-1]) + gap_s:
            groups[-1].append(c)
        else:
            groups.append([c])
    out = []
    for g in groups:
        views = [max(1.0, float(c.get("views") or 0)) for c in g]
        t = float(np.average([float(c["offset"]) + 0.65 * float(c.get("duration") or 30) for c in g], weights=views))
        out.append({"t": round(t, 1), "t0": min(float(c["offset"]) for c in g),
                    "t1": max(float(c["offset"]) + float(c.get("duration") or 30) for c in g),
                    "views": int(sum(views)), "n_clips": len(g), "exact": all(c.get("exact", True) for c in g),
                    "titles": [c.get("title", "") for c in sorted(g, key=lambda c: -float(c.get("views") or 0))][:3],
                    "urls": [c.get("url") for c in sorted(g, key=lambda c: -float(c.get("views") or 0))],
                    "video_id": next((c.get("video_id") for c in g if c.get("video_id")), None),
                    "clippers": max(len({c.get("clipper") for c in g if c.get("clipper")
                                         and float(x["offset"]) <= float(c["offset"]) <= float(x["offset"]) + 60})
                                    for x in g)})  # most different viewers clipping inside one 60 s window
    out += [{"t": None, "t0": None, "t1": None, "views": int(c.get("views") or 0), "n_clips": 1, "exact": False,
             "titles": [c.get("title", "")], "urls": [c.get("url")], "video_id": None,
             "duration": float(c.get("duration") or 30)}
            for c in clips if c.get("offset") is None]  # VOD gone / still live: the clip itself is the source
    return sorted(out, key=lambda m: -m["views"])


def fame_score(views: float, n_clips: int = 1) -> float:
    """Comparable-ish rank for crowd moments: 3 x log10(views) + clips, capped like radar parts."""
    return round(3.0 * float(np.clip(np.log10(10 + views), 1, 5)) + min(n_clips, 5), 2)


def timestamp_votes(stamps: list[dict], gap_s: float = 40.0) -> list[dict]:
    """Old-VOD crowd votes: comments like "3:28:08 bro deleted it 💀", grouped per moment and
    weighted by likes. People type the time when the moment STARTS, so the group's time is its
    earliest well-liked stamp. -> [{t, likes, n, texts}] strongest first."""
    if not stamps:
        return []
    s = sorted(stamps, key=lambda x: x["t"])
    groups, cur = [], [s[0]]
    for x in s[1:]:
        if x["t"] - cur[-1]["t"] > gap_s:
            groups.append(cur)
            cur = []
        cur.append(x)
    groups.append(cur)
    out = []
    for g in groups:
        top = max(x["likes"] for x in g)
        t = min(x["t"] for x in g if x["likes"] >= 0.5 * top)
        out.append({"t": t, "likes": int(sum(x["likes"] for x in g)), "n": len(g),
                    "w": float(sum(np.log(2 + x["likes"]) for x in g)),
                    "texts": [x["text"] for x in sorted(g, key=lambda x: -x["likes"])][:3]})
    return sorted(out, key=lambda g: -g["w"])


def youtube_heatmap(url: str) -> list[dict] | None:
    """YouTube 'Most Replayed' [{start_time, end_time, value 0-1}] via yt-dlp, None if not shown yet.
    YouTube splits a video into ~100 segments, so on a 10 h VOD each one spans ~6 min."""
    from .media import ytdlp_info
    info = ytdlp_info(url)
    hm = (info or {}).get("heatmap")
    return hm if isinstance(hm, list) and hm else None


def heatmap_curve(points: list[dict] | None, duration: float, bin_s: float = 5.0) -> np.ndarray | None:
    if not points:
        return None
    v = np.zeros(n_bins(duration, bin_s))
    for p in points:
        i0, i1 = int(float(p["start_time"]) // bin_s), int(float(p["end_time"]) // bin_s) + 1
        lo, hi = max(0, i0), max(0, min(len(v), i1))
        v[lo:hi] = np.maximum(v[lo:hi], float(p["value"]))
    return v


def heatmap_peaks(points: list[dict] | None, top: int = 3, min_value: float = 0.55) -> list[dict]:
    """Local maxima of Most Replayed, highest first (the opening minutes are skipped: everyone
    'replays' the start). Each peak is a region to search, not an exact second."""
    if not points:
        return []
    pts = sorted(points, key=lambda p: float(p["start_time"]))
    vals = [float(p["value"]) for p in pts]
    cands = []
    for i, p in enumerate(pts):
        left = vals[i - 1] if i else -1
        right = vals[i + 1] if i + 1 < len(vals) else -1
        if vals[i] >= min_value and vals[i] >= left and vals[i] >= right and i > 1:
            cands.append({"start": float(p["start_time"]), "end": float(p["end_time"]), "value": vals[i]})
    return sorted(cands, key=lambda c: -c["value"])[:top]


# --------------------------------------------------------------------- streamer
def loudness_signal(t: np.ndarray, db: np.ndarray, duration: float, bin_s: float = 5.0) -> Signal:
    nb = n_bins(duration, bin_s)
    peak = np.full(nb, -90.0)
    idx = np.clip((np.asarray(t) // bin_s).astype(int), 0, nb - 1)
    np.maximum.at(peak, idx, np.asarray(db, dtype=float))
    base = past_median(peak, max(4, int(120 / bin_s)), floor=-90.0)
    return Signal("loudness", np.clip((peak - base - 6.0) / 3.0, 0, 5))  # +6 dB -> 0, +21 dB -> 5


def viewers_signal(samples: list[tuple[float, int]], duration: float, bin_s: float = 5.0,
                   raids: list[float] | None = None) -> Signal:
    """Live only: (t, concurrent viewers) -> jump vs the previous sample; jumps within 3 min after a
    raid are ignored (a raid brings viewers, not a moment)."""
    v = np.zeros(n_bins(duration, bin_s))
    raids = raids or []
    for (t0, a), (t1, b) in zip(samples, samples[1:]):
        if not a or t1 - t0 > 300 or any(0 <= t1 - r <= 180 for r in raids):
            continue
        i = int(t1 // bin_s)
        if 0 <= i < len(v):
            v[i] = max(v[i], float(np.clip((b - a) / a * 100 / 4.0, 0, 5)))  # +20% in one poll -> 5
    return Signal("viewers", v)


# ------------------------------------------------------------------------ fusion
def fuse(signals: list[Signal], heat: np.ndarray | None = None) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    c = cfg()
    w = c["weights"]
    parts = {s.name: np.asarray(s.v, dtype=float) for s in signals if not s.name.startswith("_")}
    n = max(len(v) for v in parts.values())
    score = np.zeros(n)
    for name, v in parts.items():
        score[: len(v)] += w.get(name, 1.0) * v
    if heat is not None:
        score[: len(heat)] *= 1.0 + c["heatmap_boost"] * heat[: n]
    score = np.convolve(score, np.ones(3) / 3, mode="same")  # a 10-15 s burst = one peak
    return score, parts


def moment_type(at: dict[str, float]) -> str:
    emo = {k: at.get(k, 0.0) for k in ("laugh", "hype", "shock", "sad", "cringe")}
    k, v = max(emo.items(), key=lambda kv: kv[1])
    if v >= 0.8:
        return "funny" if k == "laugh" else k
    if at.get("loudness", 0) >= 1:
        return "reaction"
    return "crowd" if at.get("clips", 0) or at.get("chat_velocity", 0) else "unknown"


def peaks(score: np.ndarray, parts: dict[str, np.ndarray], bin_s: float, *, top: int = 20,
          heat: np.ndarray | None = None, chat: dict | None = None, min_score: float | None = None) -> list[dict]:
    c = cfg()
    s = score.copy()
    gap = max(1, int(c["peak_gap_s"] / bin_s))
    floor = max(min_score if min_score is not None else c["min_score"],
                c.get("min_rel", 3.0) * float(np.median(score)))
    loud = parts.get("loudness")
    look = int(c.get("lookback_s", 35) / bin_s)
    out = []
    while len(out) < top:
        i = int(np.argmax(s))
        if s[i] < floor:
            break
        lo, hi = max(0, i - 1), min(len(score), i + 2)  # parts summed over the smoothing window
        at = {k: round(float(v[lo:hi].max()) if lo < len(v) else 0.0, 2) for k, v in parts.items()}
        spike_t = i * bin_s
        chat_part = sum(at.get(k, 0.0) for k in CHAT_PARTS)
        anchor = "loudness"
        t = spike_t
        if chat_part > at.get("loudness", 0.0) and not at.get("clips"):
            j0 = max(0, i - look)
            if loud is not None and len(loud) > i and loud[j0:i + 1].max() >= 0.5:
                t = (j0 + int(np.argmax(loud[j0:i + 1]))) * bin_s  # chat says WHAT, audio says WHEN
                anchor = "loudness_before_chat"
            else:
                t = max(0.0, spike_t - c["chat_lag_s"])
                anchor = "chat_lag_estimate"
        fame = {"clips": at["clips"]} if at.get("clips") else {}
        if heat is not None and i < len(heat) and heat[i] > 0:
            fame["most_replayed"] = round(float(heat[i]), 2)
        p = {"t": round(t, 1), "spike_t": spike_t, "score": round(float(score[i]), 2), "type": moment_type(at),
             "anchor": anchor, "parts": {k: v for k, v in at.items() if v}, "fame": fame,
             "window": [max(0.0, t - c["window_before_s"]), max(t, spike_t) + c["window_after_s"]]}
        said = chat_sample(chat, spike_t - 10, spike_t + 15, bin_s)
        if said:
            p["chat_said"] = said
        out.append(p)
        s[max(0, i - gap):i + gap + 1] = -1
    return out


def scan_signals(duration: float, *, t_offset: float = 0.0, loud: tuple | None = None, msgs: list[dict] | None = None,
                 clips: list[dict] | None = None, heatmap: list[dict] | None = None,
                 viewers: list[tuple[float, int]] | None = None, top: int = 20, min_score: float | None = None) -> dict:
    """All available signals for one VOD / live buffer -> fused score + ranked candidate moments.
    Times in and out are stream seconds; t_offset is where this window starts (live: last 10 min)."""
    bin_s = float(cfg()["bin_s"])
    dur = duration - t_offset
    sigs: list[Signal] = []
    chat = None
    if loud is not None and len(loud[0]):
        sigs.append(loudness_signal(np.asarray(loud[0]) - t_offset, loud[1], dur, bin_s))
    if msgs:
        shifted = [{**m, "t": float(m["t"]) - t_offset} for m in msgs]
        chat = chat_signals(shifted, dur, bin_s)
        sigs += list(chat.values())
    if clips:
        sigs.append(clip_signal([{**c, "offset": None if c.get("offset") is None else float(c["offset"]) - t_offset}
                                 for c in clips], dur, bin_s))
    if viewers:
        raids = [float(m["t"]) - t_offset for m in (msgs or []) if m.get("kind") == "raid"]
        sigs.append(viewers_signal([(t - t_offset, v) for t, v in viewers], dur, bin_s, raids))
    if not [s for s in sigs if not s.name.startswith("_")]:
        return {"moments": [], "signals_used": [], "bin_s": bin_s}
    hm = [{**p, "start_time": float(p["start_time"]) - t_offset, "end_time": float(p["end_time"]) - t_offset}
          for p in heatmap] if heatmap else None
    heat = heatmap_curve(hm, dur, bin_s)
    score, parts = fuse(sigs, heat)
    moments = peaks(score, parts, bin_s, top=top, heat=heat, chat=chat, min_score=min_score)
    for m in moments:
        m["t"] = round(m["t"] + t_offset, 1)
        m["spike_t"] = round(m["spike_t"] + t_offset, 1)
        m["window"] = [round(m["window"][0] + t_offset, 1), round(m["window"][1] + t_offset, 1)]
    used = sorted(k for k, v in parts.items() if np.any(v > 0)) + (["most_replayed"] if heat is not None else [])
    return {"moments": moments, "signals_used": used, "bin_s": bin_s}


def describe(p: dict) -> str:
    bits = [f"{k} {v}" for k, v in sorted(p["parts"].items(), key=lambda kv: -kv[1])[:4]]
    fame = ", ".join(f"{k} {v}" for k, v in p["fame"].items())
    said = "  chat: " + " | ".join(f"{m} x{k}" for m, k in p.get("chat_said", [])[:3]) if p.get("chat_said") else ""
    return (f"{fmt_tc(p['t'])} {p['type']:8} score {p['score']:5.1f}  [{'; '.join(bits)}]"
            + (f"  fame: {fame}" if fame else "") + said)


def save_curve(path, result: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, default=str)
