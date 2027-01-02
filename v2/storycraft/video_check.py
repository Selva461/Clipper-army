"""Checks on the finished video file with ffmpeg: length, opening frame, sound start, loudness.

These catch technical reasons viewers swipe away in the first second. They say
nothing about whether the story is good.
"""

import json
import re
import subprocess

from . import rules
from .script_check import Check

LOUDNESS_TARGET = -14.0     # LUFS, what our mixes aim for
LOUDNESS_TOLERANCE = 2.0
SOUND_START_MAX = 0.5       # seconds of silence allowed at the start
FORMAT = (1080, 1920)


def _run(args):
    return subprocess.run(args, capture_output=True, text=True, check=False)


def probe(path):
    out = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
                "-show_streams", path])
    if out.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path}: {out.stderr.strip()}")
    return json.loads(out.stdout)


def check_video(path, target=rules.TARGET_SECONDS):
    info = probe(path)
    checks = []
    duration = float(info["format"]["duration"])
    lo, hi = target
    if duration > rules.SHORTS_HARD_CAP_SECONDS:
        checks.append(Check("video_length", 0, f"{duration:.0f} s is over the Shorts cap.", True))
    else:
        checks.append(Check("video_length", 2 if lo <= duration <= hi else 1,
                            f"{duration:.0f} s (target {lo}-{hi} s)."))

    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        return checks + [Check("video_format", 0, "No video stream.", True)]
    size = (int(video["width"]), int(video["height"]))
    checks.append(Check("video_format", 2 if size == FORMAT else 0,
                        f"{size[0]}x{size[1]}" + ("" if size == FORMAT else f", want {FORMAT[0]}x{FORMAT[1]}") + "."))

    black = _run(["ffmpeg", "-hide_banner", "-t", "1", "-i", path, "-vf",
                  "blackdetect=d=0.1:pix_th=0.10", "-an", "-f", "null", "-"]).stderr
    starts_black = re.search(r"black_start:0(\.0+)?\b", black) is not None
    checks.append(Check("first_frame", 0 if starts_black else 2,
                        "Opens on a black frame." if starts_black else "Opens on a picture."))

    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    if not has_audio:
        return checks + [Check("sound", 0, "No audio stream.", True)]
    sil = _run(["ffmpeg", "-hide_banner", "-t", "3", "-i", path, "-af",
                "silencedetect=n=-45dB:d=0.2", "-vn", "-f", "null", "-"]).stderr
    first = re.search(r"silence_start: (-?[\d.]+)\s.*?silence_end: ([\d.]+)", sil, re.S)
    gap = float(first.group(2)) if first and float(first.group(1)) <= 0.05 else 0.0
    checks.append(Check("sound_start", 2 if gap <= SOUND_START_MAX else 0,
                        f"Voice or sound starts at {gap:.1f} s."))

    loud = _run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-vn", "-f", "null", "-"]).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)
    if m:
        lufs = float(m[-1])
        ok = abs(lufs - LOUDNESS_TARGET) <= LOUDNESS_TOLERANCE
        checks.append(Check("loudness", 2 if ok else 1, f"{lufs:.1f} LUFS (target {LOUDNESS_TARGET:.0f})."))
    return checks
