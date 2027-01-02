"""The angle layer: what ChatClipIt adds on top of the stream, so a clip is ours and not a re-upload.

Two overlays, both drawn from facts we already have (no invented claims):

  angle line   a small banner with WHY this moment matters, shown from the reaction to the end.
               Written by you in the panel (post.json "angle"), else by the AI judge ("why"),
               else built from the crowd's own numbers: "Chat clipped this 37 times",
               "The most rewatched moment of the stream", "One of the most-clipped Speed moments ever".
  chat reacts  up to 3 of the messages chat spammed most at that moment pop in as chat bubbles
               at the reaction (the radar already counts them). Slurs are masked.

YouTube's own list of what is NOT reused content includes "edited footage with a storyline and
commentary"; Instagram counts reactions and new context as material edits. Captions and a credit
line alone do not count. These overlays are the cheapest honest step toward "meaningfully changed".
Both are additions: turn them off with "angle": false / "chat_overlay": false in config/daily.json.
"""
from __future__ import annotations

import math
from pathlib import Path

W, H = 1080, 1920

ANGLE_SPEC = {"font": "montserrat_black", "size": 38, "fg": "#FFFFFF", "bg": "#E5243B", "upper": False, "max_w": 900}
CHAT_SPEC = {"font": "bold", "size": 34, "fg": "#FFFFFF", "bg": "#18181B", "max_w": 620}


def _fmt_n(n: float) -> str:
    n = float(n)
    if n >= 1e6:
        return f"{n / 1e6:.1f}M".replace(".0M", "M")
    if n >= 1e3:
        return f"{n / 1e3:.1f}K".replace(".0K", "K")
    return str(int(n))


def auto_angle(m: dict) -> str | None:
    """A factual 'why it matters' line from the moment's own evidence. None when there's nothing true to say."""
    for k in ("angle", "why", "why_travel", "angle_line"):
        v = (m.get(k) or "").strip() if isinstance(m.get(k), str) else ""
        if v:
            return v[:90]
    fame = m.get("fame") or {}
    who = (m.get("streamer") or "").split()[0] if m.get("streamer") else "this streamer"
    if m.get("source_kind") == "archive":
        when = (m.get("source_date") or "")[:4]
        if fame.get("clips", 0) >= 3 or fame.get("views", 0) >= 50_000:
            return f"One of the most-clipped {who} moments ever" + (f" ({when})" if when else "")
        if fame.get("comment_likes", 0) >= 20:
            return f"Viewers still timestamp this one: {_fmt_n(fame['comment_likes'])} likes"
        return f"Classic {who} moment" + (f" from {when}" if when else "")
    if fame.get("clips", 0) >= 3:
        return f"Chat clipped this {int(fame['clips'])} times"
    if fame.get("views", 0) >= 10_000:
        return f"{_fmt_n(fame['views'])} people watched the clips of this live"
    if fame.get("most_replayed", 0) >= 0.6:
        return "The most rewatched moment of the stream"
    if fame.get("outlier_score"):
        return f"This moment is blowing up right now ({float(fame['outlier_score']):.0f}x normal)"
    return None


def chat_lines(m: dict, n: int = 3) -> list[str]:
    from .safety import mask, slur
    out = []
    for item in m.get("chat_said") or (m.get("radar") or {}).get("chat_said") or []:
        msg, k = (item[0], item[1]) if isinstance(item, (list, tuple)) else (item.get("text"), item.get("n", 1))
        msg = " ".join(str(msg or "").split())[:40]
        if not msg or slur(msg):
            continue
        out.append(f"{mask(msg)}" + (f"  x{int(k)}" if k and int(k) > 1 else ""))
        if len(out) >= n:
            break
    return out


def _png(text: str, out: Path, spec: dict) -> tuple[Path, int, int] | None:
    from .styles import block_png
    got = block_png(text, out, spec, max_w=spec.get("max_w", 900))
    return (out, got[0], got[1]) if got else None


def build(edl: dict, look: dict | None, preset: dict, total: float, reaction_out: float | None, work: Path,
          first_input: int, in_label: str) -> tuple[list[str], str, str, list[str]]:
    """-> (extra ffmpeg input args, filter-graph fragment (starts with ';' or is empty), output label, notes)."""
    inputs: list[str] = []
    parts: list[str] = []
    notes: list[str] = []
    k = first_input
    cur = in_label
    start = reaction_out if reaction_out is not None else total * 0.55
    start = max(0.6, min(start, total - 1.2))

    angle = (edl.get("angle_text") or "").strip()
    if angle and total > 3:
        got = _png(angle, work / "angle.png", ANGLE_SPEC)
        if got:
            png, w, h = got
            y = H - preset["bottom"] - 40 - h
            cap_y = ((look or {}).get("caption") or {}).get("y")
            if cap_y and abs(cap_y - (y + h / 2)) < 140:  # captions live there in this style: go up top
                y = (look or {}).get("block_y", preset["top"]) + (look or {}).get("block_h", 0) + 24 \
                    if (look or {}).get("block_y", 9999) < H * 0.3 else preset["top"] + 20
            inputs += ["-loop", "1", "-t", f"{total:.2f}", "-i", str(png)]
            parts.append(f"[{k}:v]format=rgba,fade=t=in:st={start:.2f}:d=0.18:alpha=1[ang];"
                         f"{cur}[ang]overlay=x=(W-w)/2:y={int(y)}:enable='gte(t,{start:.2f})'[o_ang]")
            cur, k = "[o_ang]", k + 1
            edl["_angle_at"] = round(start, 2)
            notes.append(f"angle line at {start:.1f}s: {angle}")

    lines = edl.get("chat_lines") or []
    if lines and total > 3:
        bubbles = []
        for i, ln in enumerate(lines[:3]):
            got = _png(ln, work / f"chat_{i}.png", CHAT_SPEC)
            if got:
                bubbles.append(got)
        if bubbles:
            # stacked on the right, above the bottom UI, popping in 0.35 s apart, gone after ~2.6 s
            stack_h = sum(h for _, _, h in bubbles) + 10 * (len(bubbles) - 1)
            y0 = int(min(H * 0.62, H - preset["bottom"] - 140 - stack_h))
            x_right = W - preset["right"] - 10
            y = y0
            end = min(total, start + 2.6)
            for i, (png, w, h) in enumerate(bubbles):
                t0 = start + 0.35 * i
                if t0 >= end:
                    break
                inputs += ["-loop", "1", "-t", f"{total:.2f}", "-i", str(png)]
                parts.append(f"[{k}:v]format=rgba,colorchannelmixer=aa=0.92[cb{i}];"
                             f"{cur}[cb{i}]overlay=x={x_right - w}:y={y}:enable='between(t,{t0:.2f},{end:.2f})'[o_cb{i}]")
                cur, k, y = f"[o_cb{i}]", k + 1, y + h + 10
            edl["_chat_at"] = round(start, 2)
            notes.append(f"chat reacts at {start:.1f}s: " + " | ".join(lines))
    if not parts:
        return [], "", in_label, notes
    return inputs, ";" + ";".join(parts), cur, notes


def sanity(_x: float) -> float:  # tiny helper kept for tests of the timing math
    return math.floor(_x * 100) / 100
