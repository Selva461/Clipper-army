"""One command per video: voice, picture, sound, checks and the upload text.

    python make.py motor_ta --voice gemini-puck     the same film in another voice
    python make.py motor_ta             finished video in build/<film>/, with upload.json and REPORT.txt
    python make.py motor_ta --draft     same picture, silent timings, to look at before the voice exists

It never posts anything.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import render
import voice

HERE = Path(__file__).resolve().parent
TAGS = {"ta": "#Tamil #TamilScience #தமிழ்"}
LONGEST_S = 176


def upload_text(story, voice_name):
    body = " ".join(shown for scene in story["scenes"][:2] for shown, _ in scene["lines"])
    sources = "\n".join(f"- {url}" for url in dict.fromkeys(story["sources"].values()))
    return dict(title=story["title"], description=f"{body}\n\n{TAGS[story['lang']]}\n\nSources:\n{sources}\n\n{voice.credit(voice_name)}", language=story["lang"], ai_voice=True)


def problems(name, timeline):
    """What is wrong with the finished file, in plain words. Empty when it is ready."""
    f, bad = HERE / "build" / name / f"{name}.mp4", []
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", str(f)], capture_output=True, text=True, check=True).stdout)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    if (video["width"], video["height"], video["r_frame_rate"]) != (render.W, render.H, f"{render.FPS}/1"):
        bad.append(f"picture is {video['width']}x{video['height']} at {video['r_frame_rate']}")
    length = float(info["format"]["duration"])
    if abs(length - timeline["dur"]) > 0.2 or length > LONGEST_S:
        bad.append(f"it is {length:.1f} s long, the story is {timeline['dur']:.1f} s")
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-vf", "scale=270:-2,blackdetect=d=0.1:pix_th=0.06", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    if "black_start" in heard:
        bad.append("some of the picture is black")
    loud, peak = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", heard)[-1])
    if abs(loud + 14) > 1 or peak > -0.9:
        bad.append(f"loudness is {loud} LUFS with peaks at {peak} dB")
    if timeline["draft"]:
        bad.append("DRAFT: it has no voice yet")
    return bad


def make(film, draft=False, workers=1, voice_name=None):
    timeline = voice.build(film, draft, voice_name)
    name = timeline["id"]
    folder = HERE / "build" / name
    render.film(name, workers)
    (folder / "upload.json").write_text(json.dumps(upload_text(voice.film(film), timeline["voice"]), ensure_ascii=False, indent=1), encoding="utf-8")
    bad = problems(name, timeline)
    (folder / "REPORT.txt").write_text(f"{name}: " + ("OK" if not bad else "CHECK: " + "; ".join(bad)) + "\n", encoding="utf-8")
    return folder / "REPORT.txt"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--voice", choices=voice.VOICES)
    a = ap.parse_args()
    print(make(a.film, a.draft, a.workers, a.voice).read_text(encoding="utf-8"), end="")
