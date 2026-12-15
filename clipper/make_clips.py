#!/usr/bin/env python3
"""ChatClipIt cutter: turns each pick's source section into a 1080x1920 Short.

Usage:
  python3 make_clips.py                 # all picks with a file in sources/
  python3 make_clips.py 01-rdj-ends-kai-stream
  python3 make_clips.py --full          # sources/ hold whole streams: cut start..end here

sources/<id>.<ext> is the pick's section only (from fetch.sh), unless --full.
Rules built in: normal speed only (no slow motion), context text never ends in an emoji.
"""
import json, subprocess, sys, textwrap, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 1080, 1920


def secs(t):
    s = 0
    for part in t.split(":"):
        s = s * 60 + float(part)
    return s


def check_text(text):
    last = text.rstrip()[-1]
    if unicodedata.category(last) in ("So", "Sk", "Cs") or ord(last) > 0x2600:
        raise ValueError(f"context text ends in an emoji or symbol: {text!r}")


def render(pick, full):
    src = next((p for p in (ROOT / "sources").glob(pick["id"] + ".*")), None)
    if src is None:
        print(f"skip {pick['id']}: no source in sources/")
        return None
    check_text(pick["text"])
    tf = ROOT / "out" / (pick["id"] + ".txt")
    tf.write_text("\n".join(textwrap.wrap(pick["text"], 22)))
    out = ROOT / "out" / (pick["id"] + ".mp4")
    length = secs(pick["end"]) - secs(pick["start"])
    cut = ["-ss", str(secs(pick["start"])), "-t", str(length)] if full else ["-t", str(length)]
    vf = (
        f"[0:v]split[a][b];"
        f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=30,eq=brightness=-0.25[bg];"
        f"[b]scale={W}:-2[fg];"
        f"[bg][fg]overlay=0:(H-h)/2,"
        f"drawtext=fontfile={FONT}:textfile={tf}:fontsize=64:fontcolor=white:line_spacing=14:"
        f"box=1:boxcolor=black@0.65:boxborderw=28:x=(w-text_w)/2:y=300,"
        f"drawtext=fontfile={FONT}:text=ChatClipIt:fontsize=34:fontcolor=white@0.6:x=(w-text_w)/2:y=h-220,"
        f"fps=30,format=yuv420p[v]"
    )
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *cut, "-i", str(src),
           "-filter_complex", vf, "-map", "[v]", "-map", "0:a?",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    (ROOT / "out" / (pick["id"] + ".post.txt")).write_text(
        f"Title: {pick['title']}\nCaption: {pick['caption']}\nSource: {pick['url']} ({pick['start']} to {pick['end']})\n")
    print(f"made {out.name}")
    return out


def main():
    args = sys.argv[1:]
    full = "--full" in args
    ids = [a for a in args if not a.startswith("--")]
    picks = json.loads((ROOT / "picks.json").read_text())
    (ROOT / "out").mkdir(exist_ok=True)
    for p in picks:
        if not ids or p["id"] in ids:
            render(p, full)


if __name__ == "__main__":
    main()
