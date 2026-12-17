"""EDL -> vertical 1080x1920 MP4 in one ffmpeg pass, then a QA gate.

EDL (edl/1) = the edit as data, in STREAM time:
{
  "schema": "edl/1", "platform": "youtube" | "instagram" | "tiktok",
  "source": {"file": "source.mp4", "file_offset_sec": 12458.0, "stream_url": "...", "streamer": "IShowSpeed"},
  "layout": "fit" | "fill" | "split",          # default for segments
  "facecam": {"x": .., "y": .., "w": .., "h": ..}, "split_ratio": 0.4,   # for split (normalized rect)
  "segments": [{"src_in": 12490.0, "src_out": 12495.5, "layout": "fill", "zoom": 2.0, "cx": 0.5, "cy": 0.45}],
  "beats": [{"t": 12491.5, "role": "stakes", "label": "98% save highlighted"}],
  "hook_text": "...", "hook_until": 2.5, "tag_text": "\"a short quote\"" | null,
  "style": "seam_block" | "seam_captions" | "karaoke" | "meme_box" | null,   (clipper/styles.py)
  "captions": {"mode": "auto" | "none" | "file", "file": null, "uppercase": true}
}
layouts: fit = whole frame over a blurred fill (readable game UI); fill = 9:16 crop/zoom (punch-in);
split = facecam on top + gameplay below; letterbox = whole frame on black (meme_box style).
A reframe = a new segment (hard punch-in cut).
With a style, the context block (hook_text) is drawn for the whole clip where the style puts it,
and captions follow the style (none / outlined / karaoke).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import styles
from .common import ClipperError, fmt_clip, load_config, parse_tc, read_json, write_json, write_text
from .media import need, probe, run

W, H, OUT_FPS = 1080, 1920, 30


def presets() -> dict:
    return load_config("platform_presets.json")


def norm_segments(edl: dict) -> list[dict]:
    segs = []
    for s in edl.get("segments", []):
        if s.get("src_out") is None:
            raise ClipperError("A segment has no out-point (src_out is null). Set it from the footage or run `cut` "
                               "with the source file so it can measure the reaction.")
        segs.append({**s, "src_in": parse_tc(s["src_in"]), "src_out": parse_tc(s["src_out"])})
    if not segs:
        raise ClipperError("EDL has no segments")
    return segs


def seg_len(s: dict) -> float:
    return (s["src_out"] - s["src_in"]) / float(s.get("speed") or 1.0)


def src_to_out(t: float, segs: list[dict]) -> float | None:
    acc = 0.0
    for s in segs:
        if s["src_in"] <= t <= s["src_out"] and not s.get("replay"):
            return acc + (t - s["src_in"]) / float(s.get("speed") or 1.0)
        acc += seg_len(s)
    return None


def _even(x: float) -> int:
    return max(2, int(round(x / 2.0)) * 2)


def crop_rect(sw: int, sh: int, zoom: float, cx: float, cy: float, aspect: float) -> tuple[int, int, int, int]:
    """Crop (w,h,x,y) of the given aspect, `zoom` x tighter than full height, centred on (cx,cy)."""
    h = sh / max(zoom, 1e-6)
    w = h * aspect
    if w > sw:
        w, h = sw, sw / aspect
    w, h = min(_even(w), sw - sw % 2), min(_even(h), sh - sh % 2)
    x = int(min(max(cx * sw - w / 2, 0), sw - w)) // 2 * 2
    y = int(min(max(cy * sh - h / 2, 0), sh - h)) // 2 * 2
    return w, h, x, y


def letterbox_window(sw: int, sh: int, facecam: dict | None, aspect: float | None = None) -> tuple[int, int, int]:
    """meme_box: the stream cut to 4:3 (bigger on the phone than full 16:9, like the reference clips),
    slid sideways so a webcam overlay stays in the picture. Returns (crop width, crop x, output height)."""
    cw = min(sw - sw % 2, _even(sh * float(aspect or 4 / 3)))
    x = (sw - cw) / 2
    if facecam:
        fx0, fx1 = facecam["x"] * sw, (facecam["x"] + facecam["w"]) * sw
        x = min(max(x, fx1 - cw), fx0)
    x = int(max(0, min(x, sw - cw))) // 2 * 2
    return cw, x, min(H, _even(W * sh / cw))


def video_chain(i: int, a: float, b: float, seg: dict, edl: dict, sw: int, sh: int, look: dict | None = None) -> str:
    layout = seg.get("layout") or edl.get("layout", "fit")
    zoom, cx, cy = float(seg.get("zoom", 1.0)), float(seg.get("cx", 0.5)), float(seg.get("cy", 0.5))
    sp = float(seg.get("speed") or 1.0)
    base = f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=(PTS-STARTPTS)/{sp:.3f}"
    tail = f"setsar=1,fps={OUT_FPS},format=yuv420p[v{i}]"
    if layout == "letterbox":
        cw, cx0, vh = letterbox_window(sw, sh, seg.get("facecam") or edl.get("facecam"), edl.get("letterbox_aspect"))
        vy = int((look or {}).get("video_y", (H - vh) // 2))
        return (f"{base},crop={cw}:{sh - sh % 2}:{cx0}:0,scale={W}:{vh}:flags=lanczos,"
                f"pad={W}:{H}:0:{min(max(0, vy), H - vh)}:black,{tail}")
    if layout == "fill":
        w, h, x, y = crop_rect(sw, sh, zoom, cx, cy, W / H)
        return f"{base},crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=lanczos,{tail}"
    if layout == "fit":
        w, h, x, y = crop_rect(sw, sh, zoom, cx, cy, sw / sh)
        return (f"{base},split=2[f{i}][b{i}];"
                f"[b{i}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=20:2,"
                f"eq=brightness=-0.12[bg{i}];[f{i}]crop={w}:{h}:{x}:{y},scale={W}:-2:flags=lanczos[fg{i}];"
                f"[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2,{tail}")
    if layout == "split":
        fc = seg.get("facecam") or edl.get("facecam")
        if not fc:
            raise ClipperError("layout 'split' needs a facecam rect (add 'facecam' to the streamer in config/streamers.json)")
        fh = _even(H * float(edl.get("split_ratio", 0.4)))
        gh = H - fh
        fw, fhh = _even(fc["w"] * sw), _even(fc["h"] * sh)
        fx, fy = min(_even(fc["x"] * sw), sw - fw), min(_even(fc["y"] * sh), sh - fhh)
        gw_, gh_, gx, gy = crop_rect(sw, sh, zoom, cx, cy, W / gh)
        if "cx" not in seg:  # keep the webcam out of the gameplay half (no face twice), centre still in view
            fx0, fx1, mid = fc["x"] * sw, (fc["x"] + fc["w"]) * sw, sw / 2
            if fx1 <= mid:
                gx = int(min(max(gx, fx1), mid))
            elif fx0 >= mid:
                gx = int(max(min(gx, fx0 - gw_), mid - gw_))
            gx = max(0, min(gx, sw - gw_)) // 2 * 2
        return (f"{base},split=2[t{i}][g{i}];"
                f"[t{i}]crop={fw}:{fhh}:{fx}:{fy},scale={W}:{fh}:force_original_aspect_ratio=increase,crop={W}:{fh}[top{i}];"
                f"[g{i}]crop={gw_}:{gh_}:{gx}:{gy},scale={W}:{gh}:flags=lanczos[bot{i}];[top{i}][bot{i}]vstack,{tail}")
    raise ClipperError(f"unknown layout '{layout}' (use fit, fill, split or letterbox)")


def audio_chain(i: int, a: float, b: float, has_audio: bool, speed: float = 1.0) -> str:
    d = (b - a) / speed
    fmt = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
    if not has_audio:
        return f"anullsrc=channel_layout=stereo:sample_rate=48000,atrim=duration={d:.3f},{fmt}[a{i}]"
    tempo = f"atempo={speed:.3f}," if abs(speed - 1.0) > 1e-3 else ""
    return (f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,{tempo}aresample=48000,{fmt},"
            f"afade=t=in:st=0:d=0.02,afade=t=out:st={max(0.0, d - 0.03):.3f}:d=0.03[a{i}]")


def safezone_boxes(p: dict) -> str:
    return ",".join([f"drawbox=x=0:y=0:w=iw:h={p['top']}:color=red@0.35:t=fill",
                     f"drawbox=x=0:y=ih-{p['bottom']}:w=iw:h={p['bottom']}:color=red@0.35:t=fill",
                     f"drawbox=x=iw-{p['right']}:y=0:w={p['right']}:h=ih:color=red@0.35:t=fill",
                     f"drawbox=x=0:y=0:w={p['left']}:h=ih:color=red@0.35:t=fill"])


# --------------------------------------------------------------------------- look
def plan_look(edl: dict, preset: dict, sw: int, sh: int, work: Path) -> dict | None:
    """Where the style puts the context block, the captions and the video; renders the block PNG."""
    name = edl.get("style")
    st = styles.get(name)
    if not st:
        return None
    text = styles.strip_end_emoji((edl.get("hook_text") or "").strip())
    tag = (edl.get("tag_text") or "").strip() or None
    b = st["block"]
    at = b["at"]
    split = edl.get("layout") == "split"
    seam = int(H * float(edl.get("split_ratio", 0.4))) if split else None
    look: dict = {"style": name, "seam": seam, "text": text}
    png, bw, bh = None, 0, 0
    m = 18 if b.get("shadow") else 0  # the PNG has a shadow margin around the boxes
    if text:
        got = styles.block_png(text, work / "block.png", b, tag=tag if st.get("tag") else None, tag_spec=st.get("tag"),
                               align="left" if at == "top_left" else "center")
        if got:
            png, (bw, bh) = work / "block.png", got
            bw, bh = bw - 2 * m, bh - 2 * m  # geometry uses the boxes; the overlay goes m px up-left
        else:
            m, bh = 0, styles.estimate_block_h(text, b)
    top_safe = preset["top"] + 16
    cap = st.get("captions")
    if edl.get("layout") == "letterbox":
        vh = letterbox_window(sw, sh, edl.get("facecam"), edl.get("letterbox_aspect"))[2]
        lift = bh + 30 if bh else 0
        band = int(cap["size"] * 1.7) if cap and cap.get("at") == "below_video" else 0
        room = H - preset["bottom"] - top_safe  # box + video + captions sit inside the app's safe area
        y0 = top_safe + max(0, (room - lift - vh - band) // 2)
        look["block_y"], look["video_y"] = y0, y0 + lift
        look["video_bottom"] = y0 + lift + vh
    elif at == "top_left":
        look["block_y"] = top_safe
    else:  # on the seam between facecam and gameplay (or where the seam would be)
        look["block_y"] = max(top_safe, (seam or int(H * 0.4)) - bh // 2)
    look["block_x"] = preset["left"] + 10 if at == "top_left" else (W - bw) // 2
    look.update(png=png, block_w=bw, block_h=bh, png_x=look["block_x"] - m, png_y=look["block_y"] - m)
    if cap:
        if cap.get("at") == "seam":
            cy = seam or preset["caption_y"]
        elif cap.get("at") == "below_video" and look.get("video_bottom"):
            cy = look["video_bottom"] + int(cap["size"] * 0.85)
        else:
            cy = look["block_y"] + bh + int(cap["size"] * 0.95)
        look["caption"] = {**cap, "y": int(min(cy, H - preset["bottom"] - cap["size"] // 2)),
                           "family": styles.font_family(cap.get("font", "black"))}
    if st.get("divider") and seam:
        look["divider"] = "0x" + styles.accent((edl.get("source") or {}).get("stream_platform")).lstrip("#")
    meme = edl.get("meme") or {}
    if edl.get("layout") == "letterbox" and (meme.get("file") or meme.get("emoji")):
        # sticker over the gameplay, on the side away from the webcam
        cw, cx0, vh = letterbox_window(sw, sh, edl.get("facecam"), edl.get("letterbox_aspect"))
        mw = int(W * 0.52)
        cx = W // 2
        fc = edl.get("facecam")
        if fc:
            fcx = ((fc["x"] + fc["w"] / 2) * sw - cx0) / cw * W
            cx = int(W * 0.62) if fcx < W / 2 else int(W * 0.38)
        look["meme"] = {**meme, "box_w": mw, "box_h": int(vh * 0.62), "cx": cx, "cy": look["video_y"] + vh // 2,
                        "win_y": look["video_y"], "win_h": vh}
        if not meme.get("file") and meme.get("emoji"):
            # no meme picture: a small emoji, about caption size, never a screen-filling sticker
            es = int(W * 0.11)
            look["meme"]["png"] = styles.emoji_png(meme["emoji"], work / "meme_emoji.png", es)
            look["meme"].update(box_w=es, box_h=es, cy=look["video_y"] + int(vh * 0.18))
    if text and not png:  # no Pillow: same block as an ASS box (no emoji, square corners)
        look["ass_block"] = {"text": styles.ass_wrap(text.upper() if b.get("upper") else text, b),
                             "family": styles.font_family(b.get("font", "bold")), "size": int(b.get("size", 50)),
                             "fg": b.get("fg", "#000000"), "bg": b.get("bg", "#FFFFFF"),
                             "an": 7 if at == "top_left" else 8, "x": look["block_x"] if at == "top_left" else W // 2,
                             "y": look["block_y"]}
    return look


# ------------------------------------------------------------------------- captions
def _retime(e: dict) -> dict:
    """Edited caption text keeps the word-by-word reveal: same word count -> the original word timings,
    otherwise the words are spread evenly over the caption's time."""
    toks, ws = e["text"].split(), e.get("words") or []
    if len(ws) == len(toks):
        e["words"] = [{**w, "text": t} for w, t in zip(ws, toks)]
    else:
        a, b = float(e["start"]), float(e["end"])
        step = (b - a) / max(1, len(toks))
        e["words"] = [{"text": t, "start": a + i * step, "end": a + (i + 1) * step} for i, t in enumerate(toks)]
    return e


def make_captions(edl: dict, segs: list[dict], source: Path, file_offset: float, preset: dict, duration: float,
                  look: dict | None = None) -> str | None:
    from .captions import build_ass, chunk_words, map_to_timeline, retime_stragglers, transcribe, whisper_prompt
    cap = edl.get("captions") or {"mode": "auto"}
    mode = cap.get("mode", "auto")
    if look is not None and not look.get("caption"):
        mode = "none"  # this style has no word captions (the context block does the explaining)
    events: list[dict] = []
    if look is not None:
        if mode == "list" and cap.get("items"):  # captions you edited in the panel: used as written
            events = [_retime(dict(e)) for e in cap["items"] if (e.get("text") or "").strip()]
        elif mode == "auto":
            try:
                src = edl.get("source") or {}
                tx = transcribe(source, prompt=whisper_prompt(src.get("streamer"), edl.get("hook_text")))
                words = retime_stragglers(tx["words"], tx.get("lines") or [])
                if edl.get("facecam") and edl.get("speaker_filter", True):  # only the streamer's own words
                    from .speaker import label_lines, streamer_words
                    words = streamer_words(words, label_lines(source, edl["facecam"], tx.get("lines") or []))
                kept = map_to_timeline(words, segs, file_offset)
                from .safety import slur
                bad = next((slur(w["text"]) for w in kept if slur(w["text"])), None)
                if bad:
                    edl["_slur"] = bad
                events = chunk_words(kept, max_words=int((look.get("caption") or {}).get("max_words", 3)))
            except ClipperError as e:
                print(f"  ! captions skipped: {e}")
                edl["_captions_missing"] = True
        edl["_events"] = events  # saved next to the video so the panel can edit them
        if not events and not look.get("ass_block"):
            return None
        return build_ass(events, preset, duration=duration, uppercase=cap.get("uppercase", True),
                         cap=look.get("caption"), block=look.get("ass_block"))
    if mode == "auto":
        try:
            src = edl.get("source") or {}
            prompt = whisper_prompt(src.get("streamer"), edl.get("hook_text"))
            words = transcribe(source, prompt=prompt)["words"]
            events = chunk_words(map_to_timeline(words, segs, file_offset))
        except ClipperError as e:  # keep producing clips; QA flags the missing captions
            print(f"  ! captions skipped: {e}")
            edl["_captions_missing"] = True
    elif mode == "list":
        events = cap.get("items", [])
    elif mode == "file":
        return Path(cap["file"]).read_text(encoding="utf-8")
    if not events and not edl.get("hook_text"):
        return None
    split = any((s.get("layout") or edl.get("layout")) == "split" for s in edl.get("segments", []))
    return build_ass(events, preset, hook=edl.get("hook_text"), hook_until=edl.get("hook_until", 2.5),
                     duration=duration, uppercase=cap.get("uppercase", True),
                     hook_y=int(H * float(edl.get("split_ratio", 0.4))) if split else None)


# ------------------------------------------------------------------------------ QA
def qa_check(out: Path, edl: dict, segs: list[dict], preset: dict) -> dict:
    info = probe(out)
    checks = []

    def add(name, ok, detail, level="error"):
        checks.append({"check": name, "ok": bool(ok), "level": level, "detail": detail})

    dur = info["duration"]
    add("vertical 1080x1920", (info["width"], info["height"]) == (W, H), f"{info['width']}x{info['height']}")
    add(f"length <= {preset['max_s']}s ({preset['label']})", dur <= preset["max_s"], f"{dur:.1f}s")
    add("tight length (<= 90 s)", dur <= 90, f"{dur:.1f}s", "warn")
    add("has audio", info["has_audio"], "audio stream present" if info["has_audio"] else "no audio")
    err = subprocess.run(["ffmpeg", "-nostdin", "-i", str(out), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                         capture_output=True).stderr.decode(errors="ignore")
    mx = re.search(r"max_volume: (-?[\d.]+) dB", err)
    mn = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    if mx:
        add("no clipping (peak < -0.1 dB)", float(mx.group(1)) < -0.1, f"peak {mx.group(1)} dB", "warn")
    if mn:
        add("not silent (mean > -40 dB)", float(mn.group(1)) > -40, f"mean {mn.group(1)} dB")
    err = subprocess.run(["ffmpeg", "-nostdin", "-t", "1.5", "-i", str(out), "-vf", "blackdetect=d=0.3:pic_th=0.98",
                          "-an", "-f", "null", "-"], capture_output=True).stderr.decode(errors="ignore")
    add("no black opening", "black_start:0" not in err.replace(" ", ""), "first 1.5 s checked", "warn")
    if edl.get("_nsfw"):
        add("no nudity / sexual frames", False, f"{edl['_nsfw']}: skip this clip (a blur is not enough)")
    if edl.get("_nsfw_review"):
        add("nudity check (rough)", False, edl["_nsfw_review"] + ": look before posting", "warn")
    if edl.get("_bleeped"):
        add("bad words beeped", True, f"{edl['_bleeped']} word(s) beeped", "warn")
    if edl.get("_angle_at") is not None:
        add("angle line on screen", True, f"from {edl['_angle_at']}s", "warn")
    elif edl.get("angle", True):
        add("angle line on screen", False, "no 'why it matters' line: write one in the panel (originality)", "warn")
    if edl.get("_slur"):
        add("no hate slurs in the speech", False, f"heard {edl['_slur']}: don't post this clip")
    if edl.get("style"):
        add("context block on screen", bool((edl.get("hook_text") or "").strip()),
            f"style {edl['style']}" if (edl.get("hook_text") or "").strip() else "no context text for this clip", "warn")
    if (edl.get("captions") or {}).get("mode", "auto") != "none" and not (edl.get("style") and edl.get("_no_captions")):
        add("captions on", not edl.get("_captions_missing"),
            "burned in" if not edl.get("_captions_missing") else "missing: install faster-whisper", "warn")
    beats = sorted(({**b, "t": parse_tc(b["t"])} for b in edl.get("beats", []) if b.get("t") is not None),
                   key=lambda b: b["t"])
    stakes = next((b for b in beats if b.get("role") in ("stakes", "hook")), None)
    if stakes:
        t = src_to_out(stakes["t"], segs)
        flash = sum(seg_len(g) for g in segs[:1] if g.get("flash"))  # the cold open already hooks
        add("stakes visible <= 1.5 s (hook)", t is not None and t <= 1.5 + flash, f"stakes at {fmt_clip(t)}" if t is not None
            else "stakes beat was cut out", "warn")
    reaction = next((b for b in reversed(beats) if b.get("role") == "reaction"), None)
    if reaction:
        t = src_to_out(reaction["t"], segs)
        if t is not None:
            main_end = sum(seg_len(g) for g in segs if not g.get("replay"))  # the replay is an extra beat
            add("ends on the reaction (<= 4 s after)", main_end - t <= 4.0, f"{main_end - t:.1f}s after reaction starts", "warn")
    return {"passed": all(c["ok"] for c in checks if c["level"] == "error"), "duration": round(dur, 2), "checks": checks}


# -------------------------------------------------------------------------- render
def render(edl: dict, source: str | Path, out: str | Path, *, platform: str | None = None,
           debug_safezone: bool = False, crf: int = 20) -> dict:
    need("ffmpeg")
    source, out = Path(source).resolve(), Path(out).resolve()
    if not source.exists():
        raise ClipperError(f"source file not found: {source}")
    platform = platform or edl.get("platform", "youtube")
    preset = presets()[platform]
    info = probe(source)
    if not info["has_video"]:
        raise ClipperError(f"{source} has no video")
    sw, sh, src_dur = info["width"], info["height"], info["duration"]
    off = float((edl.get("source") or {}).get("file_offset_sec") or 0.0)
    segs = norm_segments(edl)
    work = Path(tempfile.mkdtemp(prefix="render_"))
    look = plan_look(edl, preset, sw, sh, work)
    if look is not None and not look.get("caption"):
        edl["_no_captions"] = True
    parts, total = [], 0.0
    for i, s in enumerate(segs):
        a, b = s["src_in"] - off, s["src_out"] - off
        if a < -0.05 or b > src_dur + 0.25 or b <= a:
            raise ClipperError(f"segment {i} [{s['src_in']:.2f}-{s['src_out']:.2f}] is outside the source file "
                               f"(file covers {off:.2f}-{off + src_dur:.2f} in stream time)")
        a, b = max(0.0, a), min(b, src_dur)
        parts.append(video_chain(i, a, b, s, edl, sw, sh, look))
        parts.append(audio_chain(i, a, b, info["has_audio"], float(s.get("speed") or 1.0)))
        total += (b - a) / float(s.get("speed") or 1.0)
    n = len(segs)
    graph = ";".join(parts) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]"
    last = "[vc]"
    out.parent.mkdir(parents=True, exist_ok=True)
    inputs = ["-i", str(source)]
    react = next((float(parse_tc(b["t"])) for b in reversed(edl.get("beats") or []) if b.get("role") == "reaction"), None)
    r_out = src_to_out(react, segs) if react is not None else None
    if edl.get("punch", True) and r_out is not None and r_out + 0.3 < total:
        # punch-in on the reaction: the frame jumps 12% closer for 0.7 s (a decision, not a timer)
        z, e = 1.12, min(total, r_out + 0.7)
        graph += (f";{last}split[pz0][pz1];[pz1]crop=iw/{z}:ih/{z}:(iw-iw/{z})/2:(ih-ih/{z})/2,scale={W}:{H},"
                  f"setsar=1[pz2];[pz0][pz2]overlay=0:0:enable='between(t,{r_out:.3f},{e:.3f})'[vpz]")
        last = "[vpz]"
        edl["_punch_at"] = round(r_out, 2)
    acc = 0.0
    for sg in segs:
        if sg.get("replay") and not sg.get("flash"):  # the cold-open flash gets no REPLAY tag
            fonts_tag = styles.font_file("montserrat_black")
            if fonts_tag:
                shutil.copy(fonts_tag, work / "replay.ttf")
                graph += (f";{last}drawtext=fontfile=replay.ttf:text='REPLAY':fontsize=64:fontcolor=white:"
                          f"borderw=6:bordercolor=black:x=(w-tw)/2:y=h*0.08:enable='between(t,{acc:.3f},{acc + seg_len(sg):.3f})'[vrp]")
                last = "[vrp]"
            edl["_replay_at"] = round(acc, 2)
        acc += seg_len(sg)
    if look and look.get("divider"):
        graph += f";{last}drawbox=x=0:y={look['seam'] - 3}:w=iw:h=6:color={look['divider']}:t=fill[vdv]"
        last = "[vdv]"
    if look and look.get("png"):
        inputs += ["-i", str(look["png"])]
        graph += f";{last}[1:v]overlay=x={look['png_x']}:y={look['png_y']}:format=auto[vbk]"
        last = "[vbk]"
    mm = (look or {}).get("meme")
    if mm:
        at = src_to_out(parse_tc(mm["at"]), segs) if mm.get("at") is not None else None
        dur = float(mm.get("dur", 0.9))
        art = mm.get("file") or mm.get("png")
        if at is not None and art and at + 0.3 < total:
            dur = min(dur, total - at)
            k = inputs.count("-i")  # index of the input about to be added
            still = Path(art).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            inputs += (["-loop", "1", "-t", f"{dur:.2f}", "-i", str(art)] if still
                       else ["-ss", "0.05", "-t", f"{dur:.2f}", "-i", str(art)])
            border = 0 if mm.get("png") else 8
            trim = "" if mm.get("png") else "crop=iw*0.86:ih*0.86,"  # template accounts' watermarks sit at the edges
            graph += (f";[{k}:v]{trim}scale=w={mm['box_w'] - 2 * border}:h={mm['box_h'] - 2 * border}:"
                      f"force_original_aspect_ratio=decrease,"
                      + (f"pad=iw+{2 * border}:ih+{2 * border}:{border}:{border}:white," if border else "")
                      + f"fps={OUT_FPS},format=yuva420p,setpts=PTS-STARTPTS+{at:.3f}/TB[mm];"
                      f"{last}[mm]overlay=x={mm['cx']}-w/2:y={mm['cy']}-h/2:enable='between(t,{at:.3f},{at + dur:.3f})':"
                      f"eof_action=pass"
                      + ("" if mm.get("png") else  # a small emoji pops in without the white flash
                         f",drawbox=x=0:y={mm['win_y']}:w=iw:h={mm['win_h']}:color=white@0.85:t=fill:"
                         f"enable='between(t,{at:.3f},{at + 0.07:.3f})'") + "[vmm]")
            last = "[vmm]"
            edl["_meme_at"] = round(at, 2)
    if edl.get("angle_text") or edl.get("chat_lines"):  # the angle layer: why this moment matters + chat reacts
        from . import overlays
        o_in, o_frag, o_last, o_notes = overlays.build(edl, look, preset, total, r_out, work,
                                                       inputs.count("-i"), last)
        inputs += o_in
        graph += o_frag
        last = o_last
        edl["_overlay_notes"] = o_notes
    ass = make_captions(edl, segs, source, off, preset, total, look)
    a_chain = "[ac]"
    if edl.get("bleep", True) and edl.get("_events"):  # beep the masked words in the audio, not just the captions
        from .bleep import bleep_graph
        bf, nb = bleep_graph(edl["_events"], total, "[ac]", "[ab]")
        if bf:
            graph += ";" + bf
            a_chain = "[ab]"
            edl["_bleeped"] = nb
    graph += f";{a_chain}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]"  # Shorts/Reels play around -14 LUFS
    if edl.get("_events") is not None:
        write_json(out.with_name(out.stem + ".captions.json"),
                   [{k: e[k] for k in e if k in ("start", "end", "text", "words")} for e in edl["_events"]])
    if ass:
        write_text(work / "captions.ass", ass)
        fonts = ""
        if styles.ASSET_FONTS.is_dir():
            shutil.copytree(styles.ASSET_FONTS, work / "fonts", dirs_exist_ok=True)
            fonts = ":fontsdir=fonts"
        graph += f";{last}subtitles=filename=captions.ass{fonts}[vs]"
        last = "[vs]"
    if debug_safezone:
        graph += f";{last}{safezone_boxes(preset)}[vd]"
        last = "[vd]"
    tmp_out = work / "out.mp4"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", last,
           "-map", "[aout]", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-r", str(OUT_FPS), "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", str(tmp_out)]
    run(cmd, cwd=work)  # cwd so the subtitles filter gets a plain relative filename (Windows-safe)
    shutil.move(str(tmp_out), out)
    if ass:
        write_text(out.with_suffix(".ass"), ass)
    if edl.get("nsfw_check", True):
        from .nsfw import scan
        hit = scan(out)
        if hit.get("fail"):
            edl["_nsfw"] = hit["fail"]
        if hit.get("review"):
            edl["_nsfw_review"] = hit["review"]
    report = qa_check(out, edl, segs, preset)
    report.update(output=str(out), platform=platform, segments=n, style=edl.get("style"))
    write_json(out.with_suffix(".qa.json"), report)
    shutil.rmtree(work, ignore_errors=True)
    return report


def print_qa(rep: dict) -> None:
    print(f"\n  {'PASS' if rep['passed'] else 'FAIL'}  {rep['output']}  ({rep['duration']}s, {rep['platform']})")
    for c in rep["checks"]:
        mark = "ok " if c["ok"] else ("!! " if c["level"] == "error" else "~  ")
        print(f"   {mark} {c['check']:38} {c['detail']}")


# ----------------------------------------------------------------------------- cli
def add_args(p) -> None:
    p.add_argument("--edl", required=True, help="edl.json")
    p.add_argument("--source", help="source video (defaults to the EDL's source.file)")
    p.add_argument("--out", help="output .mp4 (default next to the EDL)")
    p.add_argument("--platform", choices=["youtube", "instagram", "tiktok"], help="override the EDL platform preset")
    p.add_argument("--captions", choices=["auto", "none"], help="override caption mode")
    p.add_argument("--debug-safezone", action="store_true", help="paint the UI-covered areas red to check framing")


def run_cli(args) -> dict:
    edl_path = Path(args.edl)
    edl = read_json(edl_path)
    if args.captions:
        edl["captions"] = {**(edl.get("captions") or {}), "mode": args.captions}
    src = args.source or (edl.get("source") or {}).get("file")
    if not src:
        raise ClipperError("No source video: pass --source or set source.file in the EDL")
    src_path = Path(src) if Path(src).is_absolute() or Path(src).exists() else edl_path.parent / src
    plat = args.platform or edl.get("platform", "youtube")
    out = Path(args.out) if args.out else edl_path.with_name(f"{edl_path.stem}_{plat}.mp4")
    rep = render(edl, src_path, out, platform=plat, debug_safezone=args.debug_safezone)
    print_qa(rep)
    return rep
