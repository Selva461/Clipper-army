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
            "punch_in_zoom": 2.0, "auto_split": True, "hook_hold": "full",
            "replay": False, "replay_before": 1.6, "replay_after": 0.5, "replay_speed": 0.6}  # replay off (your call)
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


def visual_jump(source: Path, a: float, b: float, fps: float = 10.0) -> float | None:
    """First hard visual jump (game-camera whip, scene cut) in [a, b] file time, or None. Used to stop a
    clip just BEFORE the camera swings away instead of ending mid-swing."""
    from .media import read_frames
    try:
        t, fr = read_frames(source, fps, 64, start=max(0.0, a), duration=max(0.2, b - a))
    except ClipperError:
        return None
    if len(fr) < 4:
        return None
    d = np.abs(np.diff(fr.astype(np.float32), axis=0)).mean(axis=(1, 2))
    thr = max(18.0, 3.0 * float(np.median(d)))
    j = next((i for i, v in enumerate(d) if v > thr), None)
    return float(t[j + 1]) if j is not None else None  # read_frames times are already file time


def face_framing(source: Path, t_local: float) -> dict | None:
    """A BIG face (IRL / camera stream) that stays put across 3 frames at the reaction -> gentle punch-in on it.
    Single-frame detection was dropped: in gameplay it found 'faces' in the scenery and zoomed into them."""
    try:
        import cv2
    except ImportError:
        return None
    xml = Path(getattr(getattr(cv2, "data", None), "haarcascades", "") or ".") / "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(str(xml)) if xml.exists() else None
    if cascade is None or cascade.empty():  # opencv 5 dropped the bundled cascades; 4.x has them
        return None
    from .media import save_frame
    found = []
    with tempfile.TemporaryDirectory() as d:
        for i, dt in enumerate((0.0, 0.5, 1.0)):
            img = cv2.imread(str(save_frame(source, t_local + dt, Path(d) / f"f{i}.jpg", width=960)))
            if img is None:
                return None
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            gh, gw = gray.shape
            faces = [f for f in cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(60, 60))
                     if f[3] / gh >= 0.12]
            if not faces:
                return None
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            found.append(((x + w / 2) / gw, (y + h / 2) / gh, h / gh))
    if max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in found for b in found) > 0.08:
        return None  # it moved around: probably not a face
    cx, cy, fh = (float(np.median([f[k] for f in found])) for k in range(3))
    return {"layout": "fill", "cx": round(cx, 3), "cy": round(cy, 3), "zoom": round(float(np.clip(0.3 / fh, 1.0, 1.6)), 2)}


def detect_facecam(source: Path, t_a: float, t_b: float, n: int = 6) -> dict | None:
    """Find a streamer's webcam OVERLAY: a small face that sits in the same place in most sampled
    frames (game characters move around; the facecam doesn't). Returns a normalized rect around it,
    or None (IRL streams: the face is big and moves, so it's not an overlay)."""
    try:
        import cv2
    except ImportError:
        return None
    xml = Path(getattr(getattr(cv2, "data", None), "haarcascades", "") or ".") / "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(str(xml)) if xml.exists() else None
    if cascade is None or cascade.empty():
        return None
    from .media import save_frame
    hits = []  # (frame index, cx, cy, w, h) normalized
    frames: dict[int, np.ndarray] = {}
    with tempfile.TemporaryDirectory() as d:
        for i, t in enumerate(np.linspace(t_a + 0.5, max(t_a + 0.6, t_b - 0.5), n)):
            img = cv2.imread(str(save_frame(source, float(t), Path(d) / f"f{i}.jpg", width=1920)))
            if img is None:
                continue
            g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            frames[i] = g
            H, W = g.shape
            for x, y, w, h in cascade.detectMultiScale(g, scaleFactor=1.08, minNeighbors=5, minSize=(28, 28)):
                if h / H < 0.25:
                    hits.append((i, (x + w / 2) / W, (y + h / 2) / H, w / W, h / H))
    best, seen = None, set()
    for _, cx0, cy0, _, _ in hits:
        group = [h for h in hits if abs(h[1] - cx0) < 0.04 and abs(h[2] - cy0) < 0.05]
        idxs = frozenset(h[0] for h in group)
        cx, cy, fw, fh = (float(np.median([h[k] for h in group])) for k in (1, 2, 3, 4))
        key = (round(cx, 2), round(cy, 2))
        if key in seen:
            continue
        seen.add(key)
        if fh < MIN_FACE_H:
            continue  # too small to be the streamer: game UI avatars, faces in the crowd
        if 0.3 <= cx <= 0.7 and 0.2 <= cy <= 0.8:
            continue  # webcam overlays sit at the edges; a face mid-screen is the game (or a full-screen cam)
        if len(idxs) < (3 if fh >= 0.08 else max(3, n // 2 + 1)):
            continue  # big faces count with 3 hits: streamers turn their heads and the detector misses some
        if face_motion(cv2, frames, idxs, cx, cy, fw, fh) < STATIC_FACE:
            continue  # a face that never moves is a picture (avatar, poster, emote), not a webcam
        score = (len(idxs), fh)  # seen in the most frames first, then the bigger face
        if best is None or score > best[0]:
            best = (score, cx, cy, fw, fh)
    if best is None:
        return None
    _, cx, cy, fw, fh = best
    k = float(np.interp(fh, [0.08, 0.2], [3.4, 2.4]))  # small overlay: head + shoulders; close-up cam: tighter
    w, h = min(1.0, fw * k * 1.32), min(1.0, fh * k)  # head-and-shoulders box around the face
    x, y = min(max(cx - w / 2, 0.0), 1.0 - w), min(max(cy - h / 2, 0.0), 1.0 - h)
    return {"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4), "auto": True}


STATIC_FACE = 2.5  # mean grey-level change between samples; webcams move far more, pictures ~0-1.5
MIN_FACE_H = 0.04  # of the frame height (~43 px at 1080p)


def face_motion(cv2, frames: dict, idxs: set, cx: float, cy: float, fw: float, fh: float) -> float:
    """How much the face area changes between the sampled frames (median of consecutive mean abs diffs)."""
    crops = []
    for i in sorted(idxs):
        g = frames.get(i)
        if g is None:
            continue
        H, W = g.shape
        x0, x1 = int(max(0.0, cx - fw / 2) * W), int(min(1.0, cx + fw / 2) * W)
        y0, y1 = int(max(0.0, cy - fh / 2) * H), int(min(1.0, cy + fh / 2) * H)
        if x1 - x0 >= 8 and y1 - y0 >= 8:
            crops.append(cv2.resize(g[y0:y1, x0:x1], (32, 32)).astype(np.float32))
    if len(crops) < 2:
        return 0.0
    return float(np.median([np.abs(a - b).mean() for a, b in zip(crops, crops[1:])]))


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
    said = f'{streamer}: "{q[:70]}{"…" if len(q) > 70 else ""}"' if q and len(q.split()) >= 4 else None
    if platform == "youtube":
        title = (hook or said or f"{streamer} {moment_type or 'stream'} moment").strip()[:99]
        from .styles import names_streamer
        if hook and streamer and not names_streamer(streamer, " ".join(hook.split()[:2])):
            title = f"{streamer}: {hook}"[:99]  # name FIRST, search-style: the viewer doesn't know who it is yet
        return {"title": title, "description": f"{credit}\n\n{tags}"}
    return {"caption": f"{(hook or said or '').strip()}\n\n{credit}\n\n{tags}".strip()}


# --------------------------------------------------------------------------- core
def _speech_lines(src: Path) -> list[tuple[float, float]]:
    """(start, end) of each spoken line from <source>.transcript.json (file time), if one was made."""
    try:
        t = read_json(Path(str(src) + ".transcript.json"))
        return [(float(x["start"]), float(x["end"])) for x in (t.get("lines") or [])]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def plan_cut(moment: dict, *, source: str | Path | None = None, file_offset: float = 0.0,
             platform: str = "youtube", layout: str = "fit", facecam: dict | None = None,
             taste: dict | None = None, hook_text: str | None = None, style: str | None = None,
             min_len: float = 0.0, follow_talk: float = 0.0, max_len: float = 90.0,
             cold_open: float = 0.0) -> tuple[dict, list[str]]:
    """min_len: if the cut comes out shorter, pull the start back into the setup (to a sentence start)
    until it reaches min_len, as far as the source file allows. The end (the reaction) never moves.
    style (clipper/styles.py): the look. Split styles need a webcam overlay (configured or detected);
    without one the clip falls back to meme_box (whole frame on black, context box above)."""
    from . import styles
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
        speech_end = moment.get("speech_after")
        if "still loud" in how and speech_end:  # game noise never fades: end on the last words instead
            t_out = float(np.clip(parse_tc(speech_end) + 0.5, reaction["t"] + 1.5, reaction["t"] + d["reaction_hold_max"]))
            how = "game audio stays loud, so it ends 0.5 s after the last words"
        if src:
            jump = visual_jump(src, t_out - off - 1.5, t_out - off)
            if jump is not None and jump + off - 0.1 >= reaction["t"] + 1.0:
                t_out = jump + off - 0.1
                how += "; stopped before a camera swing"
        report.append(f"4 reaction: ends {t_out - reaction['t']:.1f}s after {fmt_tc(reaction['t'])} ({how}); no outro")
    else:
        anchor = payoff or stakes
        t_out = anchor["t"] + d["reaction_hold"]
        report.append(f"4 reaction: no reaction beat given — ending {d['reaction_hold']}s after {anchor.get('role')}")
    # 4b. let the conversation finish: keep going while the talking carries on (gaps <= talk_gap s),
    # up to follow_talk s past the reaction and max_len s in all; always end after a whole line
    if follow_talk and src and reaction:
        from .captions import transcribe
        try:
            talk = sorted((float(x["start"]) + off, float(x["end"]) + off) for x in (transcribe(src).get("lines") or []))
        except (ClipperError, OSError, ValueError, KeyError, TypeError):
            talk = []
        gap, stop = float(d.get("talk_gap", 1.5)), min(reaction["t"] + follow_talk, t_in + max_len)
        cur = t_out
        for a, b in talk:
            if b <= cur:
                continue
            if a > cur + gap or b > stop:
                break
            cur = b
        if cur > t_out + 0.5:
            report.append(f"4b talk: the conversation runs on, so the clip ends {cur + 0.5 - t_out:.1f}s later, "
                          "after the last line")
            t_out = cur + 0.5
            report.append("talk-extended")
    if src and dur and t_out > off + dur:
        t_out = off + dur
        report.append("reaction: source file ends early; clip ends at the file end")

    # 2. setup: cut dead air before the payoff (and, below min_len, give the story its setup back)
    cuts: list[tuple[float, float]] = []
    floor = off if src else t_in
    lines = _speech_lines(src) if (src and min_len) else []
    for _ in range(4):
        cuts = []
        if audio is not None:
            end_setup = (payoff or reaction or {"t": t_out})["t"]
            spans = silence_spans(audio, t_in - off, end_setup - off, [b["t"] - off for b in beats],
                                  min_len=d["min_silence"], pad=d["silence_pad"], guard=d["beat_guard"])
            cuts = [(a + off, b + off) for a, b in spans]
        kept = (t_out - t_in) - sum(b - a for a, b in cuts)
        if not min_len or kept >= min_len - 0.3 or t_in <= floor + 0.05:
            break
        want = max(floor, t_in - (min_len - kept))
        # never start mid-sentence: back up to the start of the line that's playing at `want`
        inside = [a + off for a, b in lines if a + off <= want < b + off + 0.3]
        new_in = max(floor, min(inside) if inside else want)
        report.append(f"min length {min_len:.0f}s: cut was {kept:.1f}s, start moved back {t_in - new_in:.1f}s "
                      "to show the setup" + (" (to a sentence start)" if inside else ""))
        t_in = new_in
    if t_in < stakes["t"] - lead - 0.05:
        report.append(f"hook: the stakes now land at {fmt_clip(stakes['t'] - t_in)}, so the on-screen title "
                      "carries the hook from the first frame")
    if min_len and kept < min_len - 0.3:
        report.append(f"min length {min_len:.0f}s: still {kept:.1f}s (the source has no more setup)")
    if audio is not None:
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

    # framing: a detected webcam overlay -> facecam on top, gameplay below, for the whole clip
    if facecam is None and src and d.get("auto_split", True) and layout == "fit":
        facecam = detect_facecam(src, t_in - off, t_out - off)
        if facecam:
            layout = "split"
            report.append(f"framing: facecam overlay found at x={facecam['x']:.2f} y={facecam['y']:.2f} -> split "
                          "(facecam top, gameplay bottom) for the whole clip")
    st = styles.get(style)
    if st and st["layout"] == "split" and facecam:
        layout = "split"  # configured or detected webcam overlay: facecam top, gameplay bottom
    elif st and st["layout"] == "split":
        report.append(f"style: '{style}' needs a webcam overlay and none was found -> meme_box")
        style, st = "meme_box", styles.get("meme_box")
    if st and st["layout"] == "letterbox":
        layout = "letterbox"  # the whole 16:9 frame, no crops or punch-ins
    if st:
        report.append(f"style: {style}")
    letterbox = layout == "letterbox"
    changes = [(t_in, {"layout": layout})]
    for i, b in enumerate(beats):
        if letterbox:
            break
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
    if reaction and not letterbox:
        rf = None
        if facecam and layout == "split":
            rf = None  # already split: face and game both visible
        elif facecam:
            rf = {"layout": "split"}
        elif src:
            rf = face_framing(src, reaction["t"] - off + 0.3)
        if rf:
            changes.append((reaction["t"], rf))
            report.append(f"framing: reaction framed as {rf['layout']}" + (" on the detected face" if rf.get("cx") else ""))
        elif layout == "split":
            pass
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
    if d.get("replay") and reaction and segments and total < 55:
        # instant replay of the punchline in slow motion: the payoff lands twice, and the clip gets an edit
        # beat that isn't in the stream (practitioner technique; no published retention data)
        r0 = max(segments[0]["src_in"], reaction["t"] - float(d["replay_before"]))
        r1 = min(segments[-1]["src_out"], reaction["t"] + float(d["replay_after"]))
        if r1 - r0 >= 1.0:
            last = {k: v for k, v in segments[-1].items() if k not in ("src_in", "src_out")}
            segments.append({**last, "src_in": round(r0, 3), "src_out": round(r1, 3),
                             "speed": float(d["replay_speed"]), "replay": True})
            total += (r1 - r0) / float(d["replay_speed"])
            report.append(f"6 replay: {r1 - r0:.1f}s of the punchline again at {d['replay_speed']}x speed")
    peak = payoff or reaction
    if cold_open and peak and segments and peak["t"] - segments[0]["src_in"] > 3.0:
        # cold open: a short flash of the peak first, then the setup (Avles 30 Nov). No captions on it.
        f0 = max(segments[0]["src_in"], peak["t"] - 0.3)
        f1 = min(segments[-1]["src_out"], f0 + cold_open)
        if f1 - f0 >= 1.0:
            frame = next((s for s in segments if s["src_in"] <= f0 < s["src_out"]), segments[-1])
            keep_keys = {k: v for k, v in frame.items() if k not in ("src_in", "src_out", "speed", "replay")}
            segments.insert(0, {**keep_keys, "src_in": round(f0, 3), "src_out": round(f1, 3),
                                "replay": True, "flash": True})
            total += f1 - f0
            report.append(f"cold open: {f1 - f0:.1f}s flash of the {peak.get('role')} first, then the setup")
    report.append(f"5 format: 9:16 1080x1920, captions auto, {platform} safe zone; length {total:.1f}s")
    edl = {"schema": "edl/1", "platform": platform,
           "source": {"file": str(src) if src else None, "file_offset_sec": off,
                      "streamer": moment.get("streamer"), "stream_platform": moment.get("stream_platform"),
                      "stream_url": moment.get("stream_url")},
           "layout": layout, "facecam": facecam, "split_ratio": 0.4, "segments": segments,
           "beats": [{"t": round(b["t"], 3), "role": b.get("role"), "label": b.get("label")} for b in beats],
           "hook_text": hook_text or moment.get("hook"), "tag_text": moment.get("tag"), "style": style,
           "hook_until": None if d.get("hook_hold") == "full" else float(d.get("hook_hold") or 2.5),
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
    p.add_argument("--style", choices=["seam_block", "seam_captions", "karaoke", "meme_box"],
                   help="edit style (context block + captions look); see clipper/styles.py")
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
                           facecam=fc, taste=taste, hook_text=args.hook, style=getattr(args, "style", None))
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
