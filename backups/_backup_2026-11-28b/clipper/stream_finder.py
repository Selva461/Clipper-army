"""PART 2 — Original Stream Finder (Twitch, YouTube, Kick).

viral clip (caption + creator [+ posted time] [+ clip file/URL])
  -> which streamer (creator handle or caption alias; clip pages are usually not the streamer)
  -> candidate VODs on every platform the streamer uses, live before the clip was posted
  -> timestamp evidence, strongest first:
       1. a source link/timestamp written in the caption (YouTube / Twitch / Kick links)
       2. platform clips whose title matches the caption
            Twitch: exact `vod_offset`;  Kick: estimated from clip creation time
       3. YouTube VOD comments with timestamps that mention the caption keywords
       4. (optional) audio alignment of the clip against the VOD -> exact second,
          which also picks the right part of a multi-part marathon
  -> stream URL, exact timestamp, window = timestamp -30 s / +30 s, ready-made download command
"""
from __future__ import annotations

import math
import re
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from .common import DATA_DIR, ClipperError, env, fmt_tc, load_config, parse_dt, parse_tc, slug, utcnow, write_json
from .platforms import STREAM_PLATFORMS, Vod, stream_source

TS_RE = re.compile(r"(?<![\d:])(\d{1,2}:\d{2}:\d{2}|\d{1,3}:\d{2})(?![\d:])")
STOP = set("""the a an and or but if of to in on at for with is was are were be been it its this that these those
i you he she they we my your his her their our me him them us so just bro lol lmao omg fyp foryou foryoupage
viral trending clip clips clipped stream streamer streams live gaming gamer funny moment moments hilarious insane crazy
part follow like comment share subscribe shorts reels reel tiktok instagram youtube twitch kick""".split())
KEYS_NEEDED = {"youtube": ("YOUTUBE_API_KEY",), "twitch": ("TWITCH_CLIENT_ID", "TWITCH_CLIENT_SECRET"), "kick": ()}


def channels_of(streamer: dict) -> dict[str, str]:
    """{'youtube': '@IShowSpeed', 'twitch': 'ishowspeed', 'kick': ...} (also reads older flat keys)."""
    ch = dict(streamer.get("channels") or {})
    for plat, legacy in (("youtube", "youtube_handle"), ("twitch", "twitch_login"), ("kick", "kick_slug")):
        if streamer.get(legacy) and plat not in ch:
            ch[plat] = streamer[legacy]
    return {k: v for k, v in ch.items() if v and k in STREAM_PLATFORMS}


# ------------------------------------------------------------------ text helpers
def resolve_streamer(caption: str, creator: str, explicit: str | None = None) -> tuple[str | None, dict | None]:
    cfg = load_config("streamers.json")
    if explicit:
        key = explicit.lower().lstrip("@")
        if key not in cfg:
            raise ClipperError(f"Streamer '{explicit}' is not in config/streamers.json — add it there first.")
        return key, cfg[key]
    handle = (creator or "").lower().lstrip("@")
    for key, s in cfg.items():
        if handle == key or handle in [a.lower() for a in s.get("aliases", [])]:
            return key, s
    text = (caption or "").lower()
    for key, s in cfg.items():
        for alias in sorted([key] + s.get("aliases", []), key=len, reverse=True):
            if re.search(rf"(?<![a-z0-9]){re.escape(alias.lower())}(?![a-z0-9])", text):
                return key, s
    return None, None


def caption_keywords(caption: str, drop: set[str] = frozenset(), limit: int = 8) -> list[str]:
    text = re.sub(r"https?://\S+", " ", (caption or "").lower()).replace("#", " ")
    pcts = [p.replace(" ", "") for p in re.findall(r"\b\d{1,3}(?:\.\d+)?\s?%", text)]
    words = [w for w in re.findall(r"[a-z][a-z0-9']{2,}", text) if w not in STOP and w not in drop]
    return list(dict.fromkeys(pcts + words))[:limit]


def stem(k: str) -> str:
    return k if len(k) <= 5 or k.endswith("%") else k[: max(4, len(k) - 3)]


def keyword_hits(text: str, kws: list[str]) -> int:
    t = text.lower()
    return sum(1 for k in kws if stem(k) in t)


def links_in_caption(caption: str) -> list[dict]:
    """YouTube / Twitch VOD links (with optional t=) written in a caption or passed as --vod-url."""
    out = []
    for m in re.finditer(r"(?:youtube\.com/(?:watch\?v=|live/)|youtu\.be/)([\w-]{11})(\S*)", caption or ""):
        t = re.search(r"[?&]t=([\dhms]+)", m.group(2))
        out.append({"platform": "youtube", "vod_id": m.group(1), "t": parse_tc(t.group(1)) if t else None})
    for m in re.finditer(r"twitch\.tv/videos/(\d+)(\S*)", caption or ""):
        t = re.search(r"[?&]t=([\dhms]+)", m.group(2))
        out.append({"platform": "twitch", "vod_id": m.group(1), "t": parse_tc(t.group(1)) if t else None})
    for m in re.finditer(r"kick\.com/(?:([\w-]+)/videos|video)/([0-9a-f]{8}-[0-9a-f-]{27})(\S*)", caption or ""):
        t = re.search(r"[?&]t=([\dhms]+)", m.group(3))
        out.append({"platform": "kick", "vod_id": m.group(2), "channel": m.group(1) or "video",
                    "t": parse_tc(t.group(1)) if t else None})
    return out


def vod_from_link(link: dict) -> Vod:
    if link["platform"] == "youtube":
        url = f"https://www.youtube.com/watch?v={link['vod_id']}"
    elif link["platform"] == "twitch":
        url = f"https://www.twitch.tv/videos/{link['vod_id']}"
    else:
        ch = link.get("channel") or "video"
        url = f"https://kick.com/{ch}/videos/{link['vod_id']}" if ch != "video" else f"https://kick.com/video/{link['vod_id']}"
    return Vod(link["platform"], link["vod_id"], "", url, utcnow(), float("inf"))


def comment_timestamps(comments: list[dict], max_t: float) -> list[dict]:
    out, seen = [], set()
    for c in comments:
        if c["text"] in seen:  # the same comment comes back from several searches
            continue
        seen.add(c["text"])
        for m in TS_RE.finditer(c["text"]):
            t = parse_tc(m.group(1))
            if 0 < t <= max_t:
                out.append({"t": t, "text": c["text"][:200], "likes": c.get("likes", 0)})
    return out


def weighted_median(values: list[float], weights: list[float]) -> float:
    pairs = sorted(zip(values, weights))
    half, acc = sum(weights) / 2, 0.0
    for v, w in pairs:
        acc += w
        if acc >= half:
            return v
    return pairs[-1][0]


def best_cluster(stamps: list[dict], kws: list[str], gap_s: float = 45.0) -> dict | None:
    """Group comment timestamps; the winning group is the one keyword-matching, liked comments agree on."""
    if not stamps:
        return None
    for s in stamps:
        s["hits"] = keyword_hits(s["text"], kws)
        s["w"] = (1 + 2 * s["hits"]) * math.log(2 + s["likes"])
    stamps = sorted(stamps, key=lambda s: s["t"])
    clusters, cur = [], [stamps[0]]
    for s in stamps[1:]:
        if s["t"] - cur[-1]["t"] > gap_s:
            clusters.append(cur)
            cur = []
        cur.append(s)
    clusters.append(cur)

    def strength(cl):
        return sum(s["w"] for s in cl if s["hits"]) + 0.1 * sum(s["w"] for s in cl)

    best = max(clusters, key=strength)
    matched = [s for s in best if s["hits"]]
    if not matched:
        return None
    # people timestamp the start of a moment: earliest strongly-supported stamp, not the middle
    top = max(s["w"] for s in matched)
    t = min(s["t"] for s in matched if s["w"] >= 0.5 * top)
    conf = "high" if len(matched) >= 3 else "medium" if len(matched) >= 1 and best[0]["likes"] >= 5 else "low"
    return {"t": t, "confidence": conf, "support": len(matched),
            "evidence": [{"t": fmt_tc(s["t"], 0), "likes": s["likes"], "text": s["text"][:140]} for s in matched[:5]]}


def make_window(t: float, before: float, after: float) -> dict:
    a, b = max(0.0, t - before), t + after
    return {"start": fmt_tc(a), "end": fmt_tc(b), "start_sec": round(a, 2), "end_sec": round(b, 2)}


# -------------------------------------------------------------------------- core
def candidate_vods(streamer: dict, posted_at: datetime | None, lookback_h: float, platform: str,
                   notes: list[str]) -> list[Vod]:
    since = (posted_at or utcnow()) - timedelta(hours=lookback_h)
    until = posted_at or utcnow()
    vods: list[Vod] = []
    for plat, handle in channels_of(streamer).items():
        if platform not in ("auto", plat):
            continue
        missing = [k for k in KEYS_NEEDED[plat] if not env(k)]
        if missing:
            notes.append(f"{'/'.join(missing)} not set: skipped {plat} VOD search")
            continue
        try:
            vods += stream_source(plat).vods(handle, since)
        except ClipperError as e:
            notes.append(f"{plat}: {e}")
    # live before the clip was posted, and not ended before the lookback window
    return sorted([v for v in vods if v.started_at <= until and v.ended_at >= since],
                  key=lambda v: v.started_at, reverse=True)


def evidence_for(vod: Vod, kws: list[str], streamer: dict) -> dict | None:
    handle = channels_of(streamer).get(vod.platform, "")
    src = stream_source(vod.platform)
    if vod.platform in ("twitch", "kick"):
        best = None
        for c in src.clips_for(vod, handle):
            hits = keyword_hits(c["title"], kws)
            if hits:
                score = hits * 10 + math.log(2 + (c["views"] or 0))
                if not best or score > best[0]:
                    best = (score, c, hits)
        if not best:
            return None
        c, hits = best[1], best[2]
        conf = ("high" if hits >= 2 else "medium") if c["exact"] else "medium"
        return {"t": c["offset"], "method": f"{vod.platform}_clip" + ("" if c["exact"] else "_estimate"),
                "confidence": conf, "evidence": [{"clip": c["url"], "title": c["title"], "views": c["views"]}]}
    found = best_cluster(comment_timestamps(src.comments_for(vod, kws), vod.duration_s), kws)
    if found:
        found["method"] = "youtube_comments"
    return found


def refine_with_audio(vod_url: str, t: float, clip_path: Path, pad: float = 180.0) -> dict | None:
    """Download only [t-pad, t+pad] of the VOD's audio and align the clip to it."""
    from .align import align_audio
    from .media import decode_audio, download
    with tempfile.TemporaryDirectory() as d:
        start = max(0.0, t - pad)
        src = download(vod_url, Path(d) / "vod_window", section=(start, t + pad), audio_only=True)
        res = align_audio(decode_audio(clip_path), decode_audio(src), ref_offset=start)
    if not res["segments"]:
        return None
    return {"t": min(s["src_in"] for s in res["segments"]), "t_end": max(s["src_out"] for s in res["segments"]),
            "coverage": res["coverage"], "speed": res["speed"], "segments": res["segments"]}


def full_scan(vod: Vod, clip_path: Path) -> float | None:
    """Last resort: download the whole VOD's audio and search the clip in it (big download)."""
    from .align import band_features, fingerprint, locate, stream_features
    from .media import decode_audio, download, iter_audio_blocks
    print(f"  full scan of {vod.url} ({fmt_tc(vod.duration_s, 0)}) — downloading the whole audio track, this is large")
    with tempfile.TemporaryDirectory() as d:
        audio = download(vod.url, Path(d) / "vod_full", audio_only=True)
        ref = fingerprint(stream_features(iter_audio_blocks(audio), fps=10, n_bands=12), fps=10)
    clip = fingerprint(band_features(decode_audio(clip_path), fps=10, n_bands=12), fps=10)
    hit = locate(clip, ref, fps=10)
    return hit["earliest_src"] if hit else None


def find_stream(caption: str, creator: str = "", *, streamer: str | None = None, posted_at=None,
                platform: str = "auto", lookback_h: float = 72.0, before: float = 30.0, after: float = 30.0,
                clip_file: str | None = None, clip_url: str | None = None, refine: bool = False,
                scan: bool = False, timestamp: str | float | None = None, vod_url: str | None = None) -> dict:
    notes: list[str] = []
    key, s = resolve_streamer(caption, creator, streamer)
    if not s:
        raise ClipperError("Can't tell which streamer this clip is from. Pass --streamer NAME "
                           "(and add them to config/streamers.json).")
    kws = caption_keywords(caption, drop={a.lower() for a in [key] + s.get("aliases", [])})
    posted = parse_dt(posted_at) if posted_at else None
    result = {"streamer": s.get("display", key), "caption": caption, "creator": creator, "keywords": kws,
              "platform": None, "vod_id": None, "vod_title": None, "stream_url": None, "timestamp": None,
              "timestamp_sec": None, "url_at_timestamp": None, "window": None, "method": None,
              "confidence": None, "evidence": [], "candidates": [], "download_cmd": None, "notes": notes}

    t, vod, vods = None, None, []
    if timestamp is not None:  # you already know the timestamp
        t = parse_tc(timestamp)
        result.update(method="user_supplied", confidence="as given")
    if vod_url:
        links = links_in_caption(vod_url)
        if not links:
            raise ClipperError(f"Not a YouTube/Twitch VOD URL: {vod_url}")
        vod = vod_from_link(links[0])
        if t is None and links[0]["t"] is not None:
            t = links[0]["t"]
            result.update(method="vod_url_t", confidence="as given")
    for link in links_in_caption(caption):  # 1. a source link in the caption
        if vod is None:
            vod = vod_from_link(link)
        if t is None and link["t"] is not None and link["vod_id"] == vod.vod_id:
            t = link["t"]
            result.update(method="caption_link", confidence="high")

    if vod is None:  # 2-3. search the streamer's VODs
        vods = candidate_vods(s, posted, lookback_h, platform, notes)
        result["candidates"] = [v.brief() for v in vods[:8]]
        if t is None:
            rank, best = {"high": 3, "medium": 2, "low": 1}, None
            for v in vods[:6]:
                ev = evidence_for(v, kws, s)
                if ev and (not best or rank[ev["confidence"]] > rank[best[1]["confidence"]]):
                    best = (v, ev)
            if best:
                vod, ev = best
                t = ev["t"]
                result.update(method=ev["method"], confidence=ev["confidence"], evidence=ev.get("evidence", []))
        elif len(vods) == 1:
            vod = vods[0]

    clip_path = Path(clip_file) if clip_file else None
    if (refine or scan) and (clip_path or clip_url) and (vod or vods):
        from .media import download
        if not clip_path:
            clip_path = download(clip_url, Path(tempfile.mkdtemp()) / "clip", audio_only=True)
        if t is None and scan:  # 5. no evidence at all -> scan whole VODs
            for v in ([vod] if vod else vods[:3]):
                hit = full_scan(v, clip_path)
                if hit is not None:
                    vod, t = v, hit
                    result.update(method="audio_full_scan", confidence="medium")
                    break
        if t is not None:  # 4. exact second (also picks the right part of a multi-part marathon)
            for v in ([vod] if vod else vods[:4]):
                fine = refine_with_audio(v.url, t, clip_path)
                if fine:
                    vod, t = v, fine["t"]
                    result["content_span"] = {"start": fmt_tc(fine["t"]), "end": fmt_tc(fine["t_end"])}
                    result["audio_match"] = {"coverage": fine["coverage"], "speed": fine["speed"]}
                    result["method"] = (result["method"] or "") + "+audio"
                    result["confidence"] = "high" if fine["coverage"] >= 0.5 else "medium"
                    break
            else:
                notes.append("audio check found no match within 3 min of the timestamp in the candidate VOD(s)")
    if vod is None and len(vods) > 1 and t is not None:
        notes.append(f"{len(vods)} VOD parts were live in the window and a timestamp alone can't say which one "
                     "it belongs to. Add --clip-url ... --refine (audio picks the part) or pass --vod-url.")

    if t is not None:
        result.update(timestamp=fmt_tc(t), timestamp_sec=round(t, 2), window=make_window(t, before, after))
    if vod:
        result.update(platform=vod.platform, vod_id=vod.vod_id, vod_title=vod.title or None, stream_url=vod.url)
        if t is not None:
            from .media import section_cmd
            result["url_at_timestamp"] = vod.url_at(t)
            result["download_cmd"] = section_cmd(vod.url, max(0.0, t - before), t + after)
    if t is None:
        notes.append("No timestamp evidence found. Try --clip-url with --refine against a candidate VOD, "
                     "or check the VOD comments manually.")
    return result


# ---------------------------------------------------------------------------- cli
def add_args(p) -> None:
    p.add_argument("--caption", help="viral clip caption")
    p.add_argument("--creator", default="", help="account that posted the clip")
    p.add_argument("--posted-at", help="when the clip was posted (ISO); narrows the VOD search")
    p.add_argument("--streamer", help="streamer key from config/streamers.json (if it can't be inferred)")
    p.add_argument("--platform", choices=["auto", *STREAM_PLATFORMS], default="auto")
    p.add_argument("--lookback-hours", type=float, default=72.0)
    p.add_argument("--timestamp", help="known timestamp, e.g. 03:28:08 (skips the search)")
    p.add_argument("--vod-url", help="known VOD URL")
    p.add_argument("--clip-url", help="viral clip URL (for --refine)")
    p.add_argument("--clip-file", help="viral clip file (for --refine)")
    p.add_argument("--refine", action="store_true", help="match the clip's audio against the VOD for the exact second")
    p.add_argument("--full-scan", action="store_true",
                   help="if nothing else finds it, download whole VOD audio and search it (large download)")
    p.add_argument("--before", type=float, default=30.0)
    p.add_argument("--after", type=float, default=30.0)
    p.add_argument("--from-csv", help="outliers CSV from `outliers`: look up the top rows")
    p.add_argument("--top", type=int, default=5)
    p.add_argument("--out", help="output JSON (default data/streams/<slug>.json)")


def print_result(r: dict) -> None:
    print(f"\n  streamer   {r['streamer']}   keywords {r['keywords']}")
    print(f"  stream     {r['stream_url'] or '(not found yet)'}  {r.get('vod_title') or ''}")
    print(f"  timestamp  {r['timestamp'] or '-'}   method {r['method'] or '-'}   confidence {r['confidence'] or '-'}")
    if r["window"]:
        print(f"  window     {r['window']['start']} -> {r['window']['end']}")
    if r["url_at_timestamp"]:
        print(f"  open       {r['url_at_timestamp']}")
    if r["download_cmd"]:
        print(f"  download   {r['download_cmd']}")
    for c in r["candidates"][:4]:
        print(f"  candidate  {c['platform']:7} {c['started_at']}  {c['duration']}  {c['title'][:60]}")
    for n in r["notes"]:
        print(f"  note       {n}")


def run(args) -> list[dict]:
    jobs = []
    if args.from_csv:
        import csv
        with open(args.from_csv, encoding="utf-8") as f:
            for row in list(csv.DictReader(f))[: args.top]:
                jobs.append({"caption": row["caption"], "creator": row["creator"], "posted_at": row["posted_at_utc"],
                             "clip_url": row["url"]})
    elif args.caption or args.timestamp:
        jobs.append({"caption": args.caption or "", "creator": args.creator, "posted_at": args.posted_at,
                     "clip_url": args.clip_url})
    else:
        raise ClipperError("Give --caption (and --creator), or --from-csv data/outliers.csv")
    results = []
    for j in jobs:
        try:
            r = find_stream(j["caption"], j["creator"], streamer=args.streamer, posted_at=j["posted_at"],
                            platform=args.platform, lookback_h=args.lookback_hours, before=args.before,
                            after=args.after, clip_file=args.clip_file, clip_url=j["clip_url"], refine=args.refine,
                            scan=args.full_scan, timestamp=args.timestamp, vod_url=args.vod_url)
        except ClipperError as e:
            r = {"caption": j["caption"], "creator": j["creator"], "error": str(e)}
            print(f"\n  ! {j['caption'][:60]}: {e}")
        else:
            r["clip_url"] = j["clip_url"]
            print_result(r)
        results.append(r)
    out = Path(args.out) if args.out else DATA_DIR / "streams" / f"{slug(jobs[0]['caption'] or 'stream')}.json"
    write_json(out, results if len(results) > 1 else results[0])
    print(f"\n  wrote {out}")
    return results
