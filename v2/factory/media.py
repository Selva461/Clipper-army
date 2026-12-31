"""What a file must be before a platform gets it, checked before posting instead of retried after a failure.

Root cause of the old Instagram fixes (a libx264 copy made at post time, waits and retries): files went to Meta
without being checked against Meta's published spec. Now every file is probed first; Instagram always gets one
deterministic encode made to its spec (closed GOP can't be read back cheaply, so we make sure by encoding), and a
file that still fails is held with the reason, not retried.
Specs: Meta IG User media reference (Reels: MP4/MOV, H.264/HEVC, AAC <= 48 kHz, 23-60 fps, width <= 1920,
<= 25 Mbps, 3 s-15 min, <= 300 MB, moov atom first, closed GOP); YouTube Shorts: vertical, up to 3 minutes.
"""
from __future__ import annotations

import json
import subprocess
from fractions import Fraction
from pathlib import Path

PROFILES = {
    # max_bytes 19 MB: Meta's upload host answers ProcessingFailedError on files over ~20-25 MB and the container
    # never finishes (21 Dec: a 15 MB 90 s Reel reached FINISHED in 20 s; every 50-500 MB one stayed IN_PROGRESS).
    # 180 s: Reels over 3 min are not recommended, and 19 MB over more time is too few bits to look good.
    "reels": {"codecs": {"h264", "hevc"}, "max_width": 1920, "fps": (23, 60), "audio": "aac", "max_rate": 48000,
              "seconds": (3, 180), "max_bytes": 19 * 1024 * 1024, "max_bps": 25_000_000},
    # after Meta dropped an upload, the next tries send this smaller file (27 Dec: three Reels failed that way)
    "reels_small": {"codecs": {"h264", "hevc"}, "max_width": 1920, "fps": (23, 60), "audio": "aac", "max_rate": 48000,
                    "seconds": (3, 180), "max_bytes": 12 * 1024 * 1024, "max_bps": 25_000_000},
    "shorts": {"codecs": {"h264"}, "max_width": 1920, "fps": (23, 60), "audio": "aac", "max_rate": 48000,
               "seconds": (1, 180), "max_bytes": 2 * 1024 ** 3, "max_bps": 50_000_000},
    # regular (not Shorts) YouTube video: landscape, made only by factory/longs.py, never re-encoded here
    "long": {"codecs": {"h264"}, "max_width": 3840, "fps": (23, 60), "audio": "aac", "max_rate": 48000,
             "seconds": (60, 12 * 3600), "max_bytes": 128 * 1024 ** 3, "max_bps": 50_000_000, "landscape": True},
}
ENCODE = ["-map", "0:v:0", "-map", "0:a:0", "-vf",
          "scale=1080:1920:force_original_aspect_ratio=decrease:out_range=tv,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1",
          "-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
          "-r", "30", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-flags", "+cgop",
          "-crf", "20", "-maxrate", "8M", "-bufsize", "16M",
          "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
          "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart"]


def probe(path: str | Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    if out.returncode:
        raise RuntimeError(f"ffprobe could not read {Path(path).name}: {out.stderr[-300:]}")
    return json.loads(out.stdout)


def moov_first(path: str | Path) -> bool:
    """True when the MP4's index (moov) comes before the media (mdat): 'faststart', required by Meta."""
    with open(path, "rb") as f:
        while True:
            head = f.read(8)
            if len(head) < 8:
                return False
            size, kind = int.from_bytes(head[:4], "big"), head[4:]
            if kind == b"moov":
                return True
            if kind == b"mdat":
                return False
            if size == 1:
                size = int.from_bytes(f.read(8), "big") - 8
            elif size == 0:
                return False
            f.seek(size - 8, 1)


def problems(path: str | Path, profile: str) -> list[str]:
    """Every way the file breaks the platform's spec; [] means it may be sent."""
    spec, p = PROFILES[profile], probe(path)
    v = next((s for s in p["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
    fmt, bad = p["format"], []
    if v is None:
        return ["no video stream"]
    if v["codec_name"] not in spec["codecs"]:
        bad.append(f"video codec {v['codec_name']}")
    if v.get("pix_fmt") != "yuv420p":
        bad.append(f"pixel format {v.get('pix_fmt')}")
    w, h = int(v["width"]), int(v["height"])
    if spec.get("landscape"):
        if w > spec["max_width"] or w <= h:
            bad.append(f"size {w}x{h} (needs landscape, width <= {spec['max_width']})")
    elif w > spec["max_width"] or h <= w:
        bad.append(f"size {w}x{h} (needs vertical, width <= {spec['max_width']})")
    fps = float(Fraction(v.get("avg_frame_rate") or "0/1")) if v.get("avg_frame_rate") not in (None, "0/0") else 0
    if not spec["fps"][0] <= fps <= spec["fps"][1]:
        bad.append(f"{fps:.1f} fps")
    if a is None:
        bad.append("no audio stream")
    else:
        if a["codec_name"] != spec["audio"]:
            bad.append(f"audio codec {a['codec_name']}")
        if int(a.get("sample_rate", 0)) > spec["max_rate"]:
            bad.append(f"audio {a['sample_rate']} Hz")
    secs = float(fmt.get("duration", 0))
    if not spec["seconds"][0] <= secs <= spec["seconds"][1]:
        bad.append(f"{secs:.1f} s (allowed {spec['seconds'][0]}-{spec['seconds'][1]} s)")
    size = int(fmt.get("size", 0))
    if size > spec["max_bytes"]:
        bad.append(f"{size / 1e6:.0f} MB")
    if int(fmt.get("bit_rate", 0)) > spec["max_bps"]:
        bad.append(f"{int(fmt['bit_rate']) / 1e6:.1f} Mbps")
    if not moov_first(path):
        bad.append("index (moov) not at the start")
    return bad


def fit(seconds: float, max_bytes: int) -> list[str]:
    """Encode settings that keep a file under max_bytes: a video bitrate from the byte budget (10% kept for the
    container and audio), at 720x1280 when that bitrate is too low for 1080p to look sharp."""
    kbps = int(max_bytes * 8 * 0.9 / max(seconds, 1) / 1000) - 128
    size = "1080:1920" if kbps >= 4000 else "720:1280"
    kbps = min(kbps, 8000)
    return ["-vf", f"scale={size}:force_original_aspect_ratio=decrease:out_range=tv,pad={size}:(ow-iw)/2:(oh-ih)/2,setsar=1",
            "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k"]


def conform(src: str | Path, dst: str | Path, profile: str = "reels") -> Path:
    """One deterministic encode made to the profile's spec. Written beside, then renamed, so a crash never leaves a
    half file under the final name."""
    dst = Path(dst)
    tmp = dst.with_name(dst.stem + ".part.mp4")
    args = list(ENCODE)
    spec = PROFILES[profile]
    if spec["max_bytes"] < 1024 ** 3:  # a size-capped platform: bitrate from the byte budget, not a quality level
        secs = float(probe(src)["format"].get("duration", 0))
        size_args = fit(secs, spec["max_bytes"])
        i = args.index("-vf")
        args[i + 1] = size_args[1]
        j = args.index("-crf")
        args[j:j + 6] = size_args[2:]  # -crf 20 -maxrate 8M -bufsize 16M -> fitted bitrate
    run = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), *args, str(tmp)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    if run.returncode:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"encode failed: {run.stderr[-500:]}")
    tmp.replace(dst)
    return dst


def deliverable(final: Path, profile: str, always_encode: bool) -> tuple[Path | None, list[str]]:
    """The file to send for this profile and the problems left ([] = ready). Re-uses an earlier encode."""
    if not always_encode and not problems(final, profile):
        return final, []
    out = final.with_name(f"deliver_{profile}.mp4")
    if not out.exists() or out.stat().st_mtime < final.stat().st_mtime or problems(out, profile):
        conform(final, out, profile)  # also redone when the spec changed since the last encode
    left = problems(out, profile)
    return (None, left) if left else (out, [])
