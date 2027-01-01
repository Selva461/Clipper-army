"""Tamil comedy Reels: draws an episode, writes its captions and mixes its sounds. No AI calls, and it never posts.

    python reel.py pilot01_hall_sprint --preview-frames      six pictures on one sheet, build/<episode>/qa_contact.png
    python reel.py pilot01_hall_sprint --stills 1,4.5        pictures at those seconds, build/<episode>/stills
    python reel.py pilot01_hall_sprint --physics             wheels off the road, feet in the floor, things nobody holds: with times and centimetres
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


def physics(name, workers=1, rate=6):
    """What breaks a rule of web/physics.js, as (kind, who, from, to, worst in cm), measured `rate` times a second."""
    ep, seen = dict(episode(name), measure=True), {}
    every = ep["fps"] // rate
    render.draw(ep, range(0, round(ep["duration_sec"] * ep["fps"]), every), lambda f, body: [seen.setdefault((kind, who), []).append((f, cm, at)) for kind, who, cm, at in json.loads(body)], workers, WEB)
    out = []
    for (kind, who), marks in seen.items():
        runs = []
        if kind == "float":                      # what jumps or is thrown moves; what hangs in the air is the fault
            marks = [m for i, m in enumerate(marks) if any(abs(o[0] - m[0]) == every and max(abs(p - q) for p, q in zip(o[2], m[2])) < 3 for o in marks[max(0, i - 1):i + 2])]
        for f, cm, _ in marks:
            if runs and f - runs[-1][-1][0] <= every:
                runs[-1].append((f, cm))
            else:
                runs.append([(f, cm)])
        out += [(kind, who, round(r[0][0] / ep["fps"], 2), round(r[-1][0] / ep["fps"], 2), max((cm for _, cm in r), key=abs)) for r in runs]
    return sorted(out, key=lambda q: q[2])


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
    ap.add_argument("--physics", action="store_true", help="wheels, feet, held things and hands, measured")
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    if a.physics:
        for kind, who, start, end, cm in physics(a.episode, a.workers):
            print(f"{start:6.2f}-{end:5.2f}  {kind:8} {cm:6.1f} cm  {who}")
        sys.exit()
    print(contact(a.episode, a.workers) if a.preview_frames else stills(a.episode, [float(s) for s in a.stills.split(",")], a.workers) if a.stills else reel(a.episode, a.workers))
