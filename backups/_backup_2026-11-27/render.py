"""EDL -> vertical 1080x1920 MP4 in one ffmpeg pass, then a QA gate.

EDL (edl/1) = the edit as data, in STREAM time:
{
  "schema": "edl/1", "platform": "youtube" | "instagram" | "tiktok",
  "source": {"file": "source.mp4", "file_offset_sec": 12458.0, "stream_url": "...", "streamer": "IShowSpeed"},
  "layout": "fit" | "fill" | "split",          # default for segments
  "facecam": {"x": .., "y": .., "w": .., "h": ..}, "split_ratio": 0.4,   # for split (normalized rect)
  "segments": [{"src_in": 12490.0, "src_out": 12495.5, "layout": "fill", "zoom": 2.0, "cx": 0.5, "cy": 0.45}],
  "beats": [{"t": 12491.5, "role": "stakes", "label": "98% save highlighted"}],
  "hook_text": "...", "hook_until": 2.5,
  "captions": {"mode": "auto" | "none" | "file", "file": null, "uppercase": true}
}
layouts: fit = whole frame over a blurred fill (readable game UI); fill = 9:16 crop/zoom (punch-in);
split = facecam on top + gameplay below.  A reframe = a new segment (hard punch-in cut).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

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


def src_to_out(t: float, segs: list[dict]) -> float | None:
    acc = 0.0
    for s in segs:
        if s["src_in"] <= t <= s["src_out"]:
            return acc + t - s["src_in"]
        acc += s["src_out"] - s["src_in"]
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


def video_chain(i: int, a: float, b: float, seg: dict, edl: dict, sw: int, sh: int) -> str:
    layout = seg.get("layout") or edl.get("layout", "fit")
    zoom, cx, cy = float(seg.get("zoom", 1.0)), float(seg.get("cx", 0.5)), float(seg.get("cy", 0.5))
    base = f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS"
    tail = f"setsar=1,fps={OUT_FPS},format=yuv420p[v{i}]"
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
        return (f"{base},split=2[t{i}][g{i}];"
                f"[t{i}]crop={fw}:{fhh}:{fx}:{fy},scale={W}:{fh}:force_original_aspect_ratio=increase,crop={W}:{fh}[top{i}];"
                f"[g{i}]crop={gw_}:{gh_}:{gx}:{gy},scale={W}:{gh}:flags=lanczos[bot{i}];[top{i}][bot{i}]vstack,{tail}")
    raise ClipperError(f"unknown layout '{layout}' (use fit, fill or split)")


def audio_chain(i: int, a: float, b: float, has_audio: bool) -> str:
    d = b - a
    fmt = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
    if not has_audio:
        return f"anullsrc=channel_layout=stereo:sample_rate=48000,atrim=duration={d:.3f},{fmt}[a{i}]"
    return (f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,aresample=48000,{fmt},"
            f"afade=t=in:st=0:d=0.02,afade=t=out:st={max(0.0, d - 0.03):.3f}:d=0.03[a{i}]")


def safezone_boxes(p: dict) -> str:
    return ",".join([f"drawbox=x=0:y=0:w=iw:h={p['top']}:color=red@0.35:t=fill",
                     f"drawbox=x=0:y=ih-{p['bottom']}:w=iw:h={p['bottom']}:color=red@0.35:t=fill",
                     f"drawbox=x=iw-{p['right']}:y=0:w={p['right']}:h=ih:color=red@0.35:t=fill",
                     f"drawbox=x=0:y=0:w={p['left']}:h=ih:color=red@0.35:t=fill"])


# ------------------------------------------------------------------------- captions
def make_captions(edl: dict, segs: list[dict], source: Path, file_offset: float, preset: dict, duration: float) -> str | None:
    from .captions import build_ass, chunk_words, map_to_timeline, transcribe
    cap = edl.get("captions") or {"mode": "auto"}
    mode = cap.get("mode", "auto")
    events: list[dict] = []
    if mode == "auto":
        try:
            words = transcribe(source)["words"]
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
    return build_ass(events, preset, hook=edl.get("hook_text"), hook_until=edl.get("hook_until", 2.5),
                     duration=duration, uppercase=cap.get("uppercase", True))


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
    if (edl.get("captions") or {}).get("mode", "auto") != "none":
        add("captions on", not edl.get("_captions_missing"),
            "burned in" if not edl.get("_captions_missing") else "missing: install faster-whisper", "warn")
    beats = sorted(({**b, "t": parse_tc(b["t"])} for b in edl.get("beats", []) if b.get("t") is not None),
                   key=lambda b: b["t"])
    stakes = next((b for b in beats if b.get("role") in ("stakes", "hook")), None)
    if stakes:
        t = src_to_out(stakes["t"], segs)
        add("stakes visible <= 1.5 s (hook)", t is not None and t <= 1.5, f"stakes at {fmt_clip(t)}" if t is not None
            else "stakes beat was cut out", "warn")
    reaction = next((b for b in reversed(beats) if b.get("role") == "reaction"), None)
    if reaction:
        t = src_to_out(reaction["t"], segs)
        if t is not None:
            add("ends on the reaction (<= 4 s after)", dur - t <= 4.0, f"{dur - t:.1f}s after reaction starts", "warn")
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
    parts, total = [], 0.0
    for i, s in enumerate(segs):
        a, b = s["src_in"] - off, s["src_out"] - off
        if a < -0.05 or b > src_dur + 0.25 or b <= a:
            raise ClipperError(f"segment {i} [{s['src_in']:.2f}-{s['src_out']:.2f}] is outside the source file "
                               f"(file covers {off:.2f}-{off + src_dur:.2f} in stream time)")
        a, b = max(0.0, a), min(b, src_dur)
        parts.append(video_chain(i, a, b, s, edl, sw, sh))
        parts.append(audio_chain(i, a, b, info["has_audio"]))
        total += b - a
    n = len(segs)
    graph = ";".join(parts) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]"
    last = "[vc]"
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="render_"))
    ass = make_captions(edl, segs, source, off, preset, total)
    if ass:
        write_text(work / "captions.ass", ass)
        graph += f";{last}subtitles=filename=captions.ass[vs]"
        last = "[vs]"
    if debug_safezone:
        graph += f";{last}{safezone_boxes(preset)}[vd]"
        last = "[vd]"
    tmp_out = work / "out.mp4"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source), "-filter_complex", graph, "-map", last,
           "-map", "[ac]", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-r", str(OUT_FPS), "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", str(tmp_out)]
    run(cmd, cwd=work)  # cwd so the subtitles filter gets a plain relative filename (Windows-safe)
    shutil.move(str(tmp_out), out)
    if ass:
        write_text(out.with_suffix(".ass"), ass)
    report = qa_check(out, edl, segs, preset)
    report.update(output=str(out), platform=platform, segments=n)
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
