"""PART 4B runner — auto-cut a moment into an EDL with the short-form-clip-editor rules.

Rules (skills/short-form-clip-editor.md): hook <= 1.5 s, no dead air in the setup, keep tension lines,
end on the reaction (<= 4 s), 9:16 with captions + safe zone. Learned taste
(data/taste_profile.json from `taste`) can replace the default numbers.

Works with timestamps only (no footage: it plans, and says what it couldn't measure) or with
the source window file (then it measures dead air, the reaction hold, and the face position).
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

import numpy as np

from .common import (DATA_DIR, ClipperError, fmt_clip, fmt_tc, parse_tc, read_json, write_json)

DEFAULTS = {"hook_lead": 1.0, "hook_window": 1.5, "reaction_hold": 2.5, "reaction_hold_min": 1.0,
            "reaction_hold_max": 4.0, "min_silence": 0.7, "silence_pad": 0.15, "beat_guard": 0.3,
            "punch_in_zoom": 2.0}
STAKES_ROLES = ("stakes", "hook")


# --------------------------------------------------------------------------- inputs
def moment_beats(m: dict) -> list[dict]:
    """beats.json ({'beats': [...]}) or a scout moment ({'stakes_t','payoff','reaction'...}) -> beats."""
    if m.get("beats"):
        beats = [{**b, "t": parse_tc(b["t"] if "t" in b else b["tc"])} for b in m["beats"]]
    else:
        beats = [{"t": parse_tc(m[k]), "role": role, "label": role}
                 for k, role in (("stakes_t", "stakes"), ("timestamp", "stakes"), ("payoff", "payoff"),
                                 ("reaction", "reaction")) if m.get(k)]
        seen, uniq = set(), []
        for b in beats:  # 'timestamp' duplicates 'stakes_t' in scout output
            if b["role"] not in seen:
                seen.add(b["role"])
                uniq.append(b)
        beats = uniq
    if not beats:
        raise ClipperError("No beats: need at least a stakes moment (and ideally payoff + reaction).")
    return sorted(beats, key=lambda b: b["t"])


def load_taste(path: str | Path | None = None) -> dict:
    p = Path(path) if path else DATA_DIR / "taste_profile.json"
    if not p.exists():
        return {}
    t = read_json(p).get("stats", {})
    learned = {}
    if t.get("stakes_t", {}).get("median") is not None:
        learned["hook_lead"] = float(np.clip(t["stakes_t"]["median"], 0.3, DEFAULTS["hook_window"]))
    if t.get("reaction_hold", {}).get("median") is not None:
        learned["reaction_hold"] = float(np.clip(t["reaction_hold"]["median"], 1.0, 4.0))
    return learned


# --------------------------------------------------------------------------- audio
def _db_curve(audio: np.ndarray, sr: int, hop: float = 0.05):
    from .media import rms_db
    t, db = rms_db(audio, sr, hop)
    if len(db) >= 3:
        db = np.convolve(db, np.ones(3) / 3, mode="same")
    return t, db


def silence_spans(audio: np.ndarray, a: float, b: float, guards: list[float], sr: int = 16000,
                  min_len: float = 0.7, pad: float = 0.15, guard: float = 0.3) -> list[tuple[float, float]]:
    """Dead air inside [a, b] (file time): quiet runs >= min_len, minus padding, never near a beat."""
    t, db = _db_curve(audio, sr)
    sel = (t >= a) & (t < b)
    if sel.sum() < 4:
        return []
    floor = max(float(np.median(db[sel])) - 18.0, -50.0)
    quiet = sel & (db < floor)
    spans, start = [], None
    for i, q in enumerate(quiet):
        if q and start is None:
            start = t[i]
        if (not q or i == len(quiet) - 1) and start is not None:
            end = t[i]
            if end - start >= min_len:
                s, e = start + pad, end - pad
                for g in guards:  # keep beats intact
                    if s - guard < g < e + guard:
                        if g - guard - s >= 0.3:
                            spans.append((s, g - guard))
                        s = g + guard
                if e - s >= 0.3:
                    spans.append((s, e))
            start = None
    return spans


def measure_hold(audio: np.ndarray, t_react: float, sr: int = 16000, lo: float = 1.0, hi: float = 4.0,
                 drop_db: float = 15.0) -> tuple[float, str]:
    """How long to hold the reaction: until the loud part has faded `drop_db` below its peak."""
    t, db = _db_curve(audio, sr, 0.1)
    w = (t >= t_react) & (t <= t_react + hi + 1.0)
    if w.sum() < 5:
        return DEFAULTS["reaction_hold"], "default (no audio around the reaction)"
    tt, dd = t[w], db[w]
    k = int(np.argmax(dd[: min(len(dd), 25)]))
    peak = dd[k]
    for j in range(k, len(dd) - 3):
        if tt[j] - t_react >= lo and (dd[j:j + 4] < peak - drop_db).all():
            return float(np.clip(tt[j] - t_react + 0.2, lo, hi)), "measured: reaction faded"
    return hi, "measured: still loud at the 4 s cap"


def face_framing(source: Path, t_local: float) -> dict | None:
    """Largest frontal face at t (OpenCV Haar cascade) -> fill framing centred on it."""
    try:
        import cv2
    except ImportError:
        return None
    xml = Path(getattr(getattr(cv2, "data", None), "haarcascades", "") or ".") / "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(str(xml)) if xml.exists() else None
    if cascade is None or cascade.empty():  # opencv 5 dropped the bundled cascades; 4.x has them
        return None
    from .media import save_frame
    with tempfile.TemporaryDirectory() as d:
        img = cv2.imread(str(save_frame(source, t_local, Path(d) / "f.jpg", width=960)))
    if img is None:
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(40, 40))
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    gh, gw = gray.shape
    return {"layout": "fill", "cx": round((x + w / 2) / gw, 3), "cy": round((y + h / 2) / gh, 3),
            "zoom": round(float(np.clip(gh / (h * 3.5), 1.0, 3.0)), 2)}


# ---------------------------------------------------------------------- metadata
def post_metadata(hook: str | None, streamer: str, stream_platform: str | None, hashtags: list[str],
                  platform: str, *, quote: str | None = None, moment_type: str | None = None) -> dict:
    """Title / caption with credit. Without an LLM hook, a short quote of what the streamer said
    becomes the title ('Speed: "..."'); otherwise '<streamer> <type> moment'."""
    tag = re.sub(r"\W", "", (streamer or "").lower())
    extra = {"funny": "funny", "hype": "hype", "shock": "unexpected", "sad": "fail", "cringe": "awkward"}.get(moment_type or "")
    base = [h.lstrip("#") for h in hashtags] + ([tag] if tag else []) + ([stream_platform] if stream_platform else []) \
        + ([extra] if extra else [])
    tags = " ".join(f"#{h}" for h in dict.fromkeys(base))  # de-duplicated, order kept
    credit = f"🎥 {streamer} on {stream_platform.capitalize()}" if stream_platform else f"🎥 {streamer}"
    q = (quote or "").strip().strip('"')
    said = f'{streamer}: "{q[:70]}{"…" if len(q) > 70 else ""}"' if q and len(q.split()) >= 3 else None
    if platform == "youtube":
        title = (hook or said or f"{streamer} {moment_type or 'stream'} moment").strip()[:95]
        return {"title": title, "description": f"{credit}\n\n{tags}"}
    return {"caption": f"{(hook or said or '').strip()}\n\n{credit}\n\n{tags}".strip()}


# --------------------------------------------------------------------------- core
def plan_cut(moment: dict, *, source: str | Path | None = None, file_offset: float = 0.0,
             platform: str = "youtube", layout: str = "fit", facecam: dict | None = None,
             taste: dict | None = None, hook_text: str | None = None) -> tuple[dict, list[str]]:
    d = {**DEFAULTS, **(taste or {})}
    beats = moment_beats(moment)
    report: list[str] = []
    stakes = next((b for b in beats if b.get("role") in STAKES_ROLES), beats[0])
    payoff = next((b for b in beats if b.get("role") == "payoff"), None)
    reaction = next((b for b in reversed(beats) if b.get("role") == "reaction"), None)

    audio, dur, src = None, None, Path(source) if source else None
    if src:
        from .media import decode_audio, probe
        audio, dur = decode_audio(src), probe(src)["duration"]
    off = file_offset

    # 1. hook: stakes on screen by hook_window
    lead = float(np.clip(d["hook_lead"], 0.0, d["hook_window"]))
    t_in = stakes["t"] - lead
    if src and t_in < off:
        t_in = off
        report.append("hook: source file starts later than the ideal in-point; clip starts at the file start")
    report.append(f"1 hook: start {fmt_tc(t_in)} -> stakes at {fmt_clip(stakes['t'] - t_in)} "
                  f"(rule <= {d['hook_window']}s; lead {lead:.1f}s{' from taste profile' if taste else ''})")

    # 4. reaction: end on face + sound
    if reaction:
        hold, how = measure_hold(audio, reaction["t"] - off) if audio is not None else (d["reaction_hold"], "default, no footage")
        t_out = reaction["t"] + hold
        report.append(f"4 reaction: hold {hold:.1f}s after {fmt_tc(reaction['t'])} ({how}); no outro")
    else:
        anchor = payoff or stakes
        t_out = anchor["t"] + d["reaction_hold"]
        report.append(f"4 reaction: no reaction beat given — ending {d['reaction_hold']}s after {anchor.get('role')}")
    if src and dur and t_out > off + dur:
        t_out = off + dur
        report.append("reaction: source file ends early; clip ends at the file end")

    # 2. setup: cut dead air before the payoff
    cuts: list[tuple[float, float]] = []
    if audio is not None:
        end_setup = (payoff or reaction or {"t": t_out})["t"]
        spans = silence_spans(audio, t_in - off, end_setup - off, [b["t"] - off for b in beats],
                              min_len=d["min_silence"], pad=d["silence_pad"], guard=d["beat_guard"])
        cuts = [(a + off, b + off) for a, b in spans]
        report.append(f"2 setup: removed {len(cuts)} dead-air span(s), {sum(b - a for a, b in cuts):.1f}s total")
    else:
        report.append("2 setup: dead-air pass skipped (needs the source file)")
    report.append("3 dialogue: all speech kept (line-level trimming is the LLM step; see skills/short-form-clip-editor.md)")

    keep, cur = [], t_in
    for a, b in sorted(cuts):
        if a > cur:
            keep.append((cur, a))
        cur = max(cur, b)
    if cur < t_out:
        keep.append((cur, t_out))

    # framing changes at beats (hard punch-ins), reaction framing
    changes = [(t_in, {"layout": layout})]
    for i, b in enumerate(beats):
        wants_zoom = "zoom" in (b.get("edit") or []) or b.get("zoom")
        if wants_zoom and b.get("cx") is not None and b.get("cy") is not None:
            changes.append((b["t"], {"layout": "fill", "zoom": float(b.get("zoom") or d["punch_in_zoom"]),
                                     "cx": float(b["cx"]), "cy": float(b["cy"])}))
            nxt = beats[i + 1]["t"] if i + 1 < len(beats) else None
            if nxt:
                changes.append((nxt, {"layout": layout}))
            report.append(f"framing: punch-in x{b.get('zoom') or d['punch_in_zoom']} at {fmt_tc(b['t'])} ({b.get('label', '')})")
        elif wants_zoom:
            report.append(f"framing: '{b.get('label', '')}' wants a punch-in but its position isn't known — kept "
                          f"'{layout}'. Add cx/cy (0-1) to the beat to enable it.")
    if reaction:
        rf = None
        if facecam:
            rf = {"layout": "split"}
        elif src:
            rf = face_framing(src, reaction["t"] - off + 0.3)
        if rf:
            changes.append((reaction["t"], rf))
            report.append(f"framing: reaction framed as {rf['layout']}" + (" on the detected face" if rf.get("cx") else ""))
        else:
            report.append("framing: reaction keeps the gameplay framing (no facecam rect / no face found)")
    changes.sort(key=lambda c: c[0])

    segments = []
    for a, b in keep:
        bounds = [a] + [t for t, _ in changes if a < t < b] + [b]
        for s, e in zip(bounds, bounds[1:]):
            if e - s < 0.05:
                continue
            frame = [f for t, f in changes if t <= s + 1e-6][-1] if any(t <= s + 1e-6 for t, _ in changes) else {"layout": layout}
            segments.append({"src_in": round(s, 3), "src_out": round(e, 3), **frame})

    total = sum(s["src_out"] - s["src_in"] for s in segments)
    report.append(f"5 format: 9:16 1080x1920, captions auto, {platform} safe zone; length {total:.1f}s")
    edl = {"schema": "edl/1", "platform": platform,
           "source": {"file": str(src) if src else None, "file_offset_sec": off,
                      "streamer": moment.get("streamer"), "stream_platform": moment.get("stream_platform"),
                      "stream_url": moment.get("stream_url")},
           "layout": layout, "facecam": facecam, "split_ratio": 0.4, "segments": segments,
           "beats": [{"t": round(b["t"], 3), "role": b.get("role"), "label": b.get("label")} for b in beats],
           "hook_text": hook_text or moment.get("hook"), "hook_until": 2.5,
           "captions": {"mode": "auto", "uppercase": True}}
    return edl, report


# ----------------------------------------------------------------------------- cli
def add_args(p) -> None:
    p.add_argument("--beats", required=True, help="beats.json or a scout moment .json")
    p.add_argument("--source", help="source window video (enables dead-air, reaction-hold and face measurement)")
    p.add_argument("--file-offset", help="stream time where the source file starts, e.g. 03:27:38")
    p.add_argument("--platform", choices=["youtube", "instagram", "tiktok"], default="youtube")
    p.add_argument("--layout", choices=["fit", "fill", "split"], default="fit")
    p.add_argument("--facecam", help="facecam rect x,y,w,h (0-1) for split layout reactions")
    p.add_argument("--taste", help="taste_profile.json (default data/taste_profile.json if present)")
    p.add_argument("--hook", help="hook line shown at the top for 2.5 s")
    p.add_argument("--out", help="edl.json path")
    p.add_argument("--render", action="store_true", help="render right away (needs --source)")


def run(args) -> dict:
    moment = read_json(args.beats)
    off = parse_tc(args.file_offset) if args.file_offset else float(moment.get("file_offset_sec") or 0.0)
    fc = None
    if args.facecam:
        x, y, w, h = (float(v) for v in args.facecam.split(","))
        fc = {"x": x, "y": y, "w": w, "h": h}
    taste = load_taste(args.taste)
    edl, report = plan_cut(moment, source=args.source, file_offset=off, platform=args.platform, layout=args.layout,
                           facecam=fc, taste=taste, hook_text=args.hook)
    out = Path(args.out) if args.out else Path(args.beats).with_name("edl.json")
    write_json(out, edl)
    print("\n".join("  " + r for r in report))
    print(f"\n  wrote {out}")
    if args.render:
        if not args.source:
            raise ClipperError("--render needs --source")
        from .render import print_qa, render
        print_qa(render(edl, args.source, out.with_name(f"{out.stem}_{args.platform}.mp4"), platform=args.platform))
    return edl
