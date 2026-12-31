"""Tamil comedy Reels: draws an episode, writes its captions and mixes its sounds. No AI calls, and it never posts.

    python reel.py pilot01_hall_sprint --preview-frames      six pictures on one sheet, build/<episode>/qa_contact.png
    python reel.py pilot01_hall_sprint --stills 1,4.5        pictures at those seconds, build/<episode>/stills
    python reel.py pilot01_hall_sprint --workers 4           the finished Reel, build/<episode>/<episode>.mp4
"""
import argparse
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
INVENT = HERE.parent / "invent"                  # our 3D engine: browser farm, encoder, three.js, font, shapes
sys.path.insert(0, str(INVENT))
import render  # noqa: E402

import sfx  # noqa: E402
import voices  # noqa: E402

WEB = (HERE / "web", INVENT / "web")


def episode(name):
    return dict(json.loads((HERE / "cues" / f"{name}.json").read_text(encoding="utf-8")), talk=voices.mouths(name))


def pictures(name, seconds, workers=1):
    got = {}
    ep = episode(name)
    draw_at = [round(s * ep["fps"]) for s in seconds]
    render.draw(ep, draw_at, lambda f, body: got.__setitem__(f, body), workers, WEB)
    return [got[f] for f in draw_at]


def stills(name, seconds, workers=1):
    out = HERE / "build" / name / "stills"
    out.mkdir(parents=True, exist_ok=True)
    for s, body in zip(seconds, pictures(name, seconds, workers)):
        (out / f"{s:05.2f}.jpg").write_bytes(body)
    return out


def contact(name, workers=1):
    """The six check pictures with their times and the zones that Instagram and YouTube cover with buttons."""
    ep = episode(name)
    w, h, k = 540, 960, 0.5
    sheet = Image.new("RGB", (w * 3, h * 2))
    font = ImageFont.load_default(26)
    for i, (s, body) in enumerate(zip(ep["preview_timestamps"], pictures(name, ep["preview_timestamps"], workers))):
        tile = Image.open(io.BytesIO(body)).resize((w, h))
        pen = ImageDraw.Draw(tile)
        for line in ((0, 220 * k, w, 220 * k), (0, 1480 * k, w, 1480 * k), (880 * k, 0, 880 * k, h)):
            pen.line(line, fill=(0, 255, 170), width=1)
        pen.text((12, 10), f"{s:.1f} s", fill="white", font=font, stroke_width=3, stroke_fill="black")
        sheet.paste(tile, (w * (i % 3), h * (i // 3)))
    out = HERE / "build" / name / "qa_contact.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def reel(name, workers=1):
    ep, folder = episode(name), HERE / "build" / name
    folder.mkdir(parents=True, exist_ok=True)
    audio = sfx.mix(ep, folder)
    return render.encode(ep, audio, round(ep["duration_sec"] * ep["fps"]), folder, name, workers, WEB)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--preview-frames", action="store_true")
    ap.add_argument("--stills")
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    print(contact(a.episode, a.workers) if a.preview_frames else stills(a.episode, [float(s) for s in a.stills.split(",")], a.workers) if a.stills else reel(a.episode, a.workers))
