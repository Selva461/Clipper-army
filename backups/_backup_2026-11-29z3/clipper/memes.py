"""Meme inserts for the meme_box style: a reaction meme for a split second, right on the twist.

How clippers use them (reference reels, Nov 2026): on the punchline the video cuts to a reaction
meme for about a second, then back to the clip. The memes come from template packs: reels of
memes back to back (stop / exit / side-eye reactions, celebrations, flash + explosion "rage").

Your library is the `memes` folder, one folder per mood:
    memes/funny  memes/fail  memes/shock  memes/hype  memes/rage  memes/wholesome  memes/any
Drop single meme pictures or short clips there, or whole template reels and cut them up with
    python -m clipper memes split memes/hype/pack.mp4
(one file per meme, Instagram's end card dropped; delete the bad cuts). With no memes for a mood,
a big emoji pops instead, which is original and always safe to post.

Rights: memes are other people's pictures and clips. One-second reaction cuts are everyday practice
on Shorts/Reels, but clips from TV shows, films and sports broadcasts can be matched by Content ID;
still pictures are safer. You decide what goes in the folder.
"""
from __future__ import annotations

import hashlib
import json
import random
import subprocess
from pathlib import Path

import numpy as np

from .common import DATA_DIR, ROOT, ClipperError, write_text

MEME_DIR = ROOT / "memes"
STATE = DATA_DIR / "meme_state.json"
MOODS = ["funny", "fail", "shock", "hype", "rage", "wholesome", "any"]
MOOD_BY_TYPE = {"funny": "funny", "funny_quote": "funny", "reaction": "funny", "fail": "fail", "big_loss": "fail",
                "cringe": "fail", "shock": "shock", "shocking": "shock", "rare_event": "shock", "hype": "hype",
                "win": "hype", "rage": "rage", "wholesome": "wholesome", "sad": "wholesome"}
IMAGES = {".png", ".jpg", ".jpeg", ".webp"}
CLIPS = {".mp4", ".mov", ".webm", ".mkv", ".gif"}
INSERT_S = 0.9  # how long a meme stays on screen
import threading as _threading
_LOCK = _threading.Lock()  # parallel clips pick memes one at a time


def ensure_library(root: Path = MEME_DIR) -> Path:
    for m in MOODS:
        (root / m).mkdir(parents=True, exist_ok=True)
    readme = root / "README.txt"
    if not readme.exists():
        write_text(readme, (__doc__ or "").strip() + "\n")
    return root


def files(mood: str, root: Path = MEME_DIR) -> list[Path]:
    """Single memes for a mood (+ the 'any' folder). Long videos are template reels: split them first."""
    out = []
    for folder in dict.fromkeys([mood, "any"]):
        for f in sorted((root / folder).glob("*")) if (root / folder).is_dir() else []:
            ext = f.suffix.lower()
            if ext in IMAGES or (ext in CLIPS and _duration(f) <= 4.0):
                out.append(f)
    return out


def pick(moment_type: str | None, seed: str, root: Path = MEME_DIR) -> Path | None:
    """A meme for this moment's mood, not one used in the last 20 picks when there's a choice."""
    pool = files(MOOD_BY_TYPE.get(moment_type or "", "funny"), root)
    if not pool:
        return None
    with _LOCK:
        return _pick(pool, seed)


def _pick(pool: list[Path], seed: str) -> Path:
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"recent": []}
    rng = random.Random(int(hashlib.md5(seed.encode()).hexdigest()[:8], 16))
    order = rng.sample(pool, len(pool))
    choice = next((f for f in order if f.name not in state["recent"]), order[0])
    state["recent"] = ([choice.name] + [r for r in state["recent"] if r != choice.name])[:20]
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state), encoding="utf-8")
    return choice


def insert_at(beats: list[dict], clip_start: float) -> float | None:
    """Stream time for the meme: the moment the streamer reacts (the funny moment). It pops up as a
    sticker over the gameplay, away from the webcam, so the twist and the reaction stay visible.
    None when the reaction is right at the start (nothing has happened yet)."""
    reaction = next((float(b["t"]) for b in reversed(beats) if b.get("role") == "reaction"), None)
    if reaction is None or reaction < clip_start + 1.5:
        return None
    return round(reaction, 3)


# ------------------------------------------------------------------ template reels -> single memes
def _duration(f: Path) -> float:
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        return float(out or 0)
    except (subprocess.SubprocessError, ValueError):
        return 0.0


def _frames(f: Path, fps: int = 10, w: int = 64, h: int = 114) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def cut_points(f: Path, fps: int = 10) -> tuple[list[float], float]:
    """(cut times, end of real content): cuts where the picture changes a lot between frames; the
    content ends where the static end card (Instagram logo over a dimmed frame) begins."""
    fr = _frames(f, fps)
    if len(fr) < 3:
        return [], len(fr) / fps
    diff = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    end = len(fr)
    while end > 1 and diff[end - 2] < 1.2:  # trailing frames that barely change
        end -= 1
    end_t = (end - 1) / fps if (len(fr) - end) / fps >= 1.0 else len(fr) / fps  # frame end-1 is the first card frame
    thr = max(12.0, 4.0 * float(np.median(diff)))
    cuts = [round((i + 1) / fps, 2) for i, d in enumerate(diff) if d > thr and (i + 1) / fps < end_t - 0.3]
    merged: list[float] = []
    for c in cuts:  # one cut per transition (flashes/zooms fire several frames in a row)
        if not merged or c - merged[-1] >= 0.35:
            merged.append(c)
    return merged, end_t


def split(reel: Path, out_dir: Path | None = None, min_len: float = 0.6, whole: bool = False) -> list[Path]:
    """Cut a template reel into one file per meme (letterbox bars cropped, end card dropped).
    whole=True: the reel is ONE meme (a flash + explosion effect): only trim the end card and bars."""
    reel = Path(reel)
    if not reel.exists():
        raise ClipperError(f"not found: {reel}")
    out_dir = Path(out_dir or reel.parent)
    out_dir.mkdir(parents=True, exist_ok=True)
    cuts, end_t = cut_points(reel)
    if whole:
        cuts = []
    bounds = [0.0] + cuts + [end_t]
    segs = [(a, b) for a, b in zip(bounds, bounds[1:])]
    merged: list[list[float]] = []
    for a, b in segs:  # short bits (transitions) join the meme after them
        if merged and merged[-1][1] - merged[-1][0] < min_len:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    if len(merged) > 1 and merged[-1][1] - merged[-1][0] < min_len:
        merged[-2][1] = merged.pop()[1]
    made = []
    for n, (a, b) in enumerate(merged, 1):
        a2, b2 = a + 0.1, min(b - 0.12, a + (4.0 if whole else 2.5))  # skip transition frames at the ends
        if b2 - a2 < 0.4:
            continue
        crop = _cropdetect(reel, a2, b2)
        out = out_dir / f"{reel.stem}_{n:02d}.mp4"
        vf = (f"{crop}," if crop else "") + "scale=trunc(iw/2)*2:trunc(ih/2)*2"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a2:.2f}", "-i", str(reel), "-t", f"{b2 - a2:.2f}",
                        "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac",
                        "-b:a", "128k", str(out)], check=True)
        made.append(out)
    return made


def _cropdetect(f: Path, a: float, b: float) -> str | None:
    """The picture inside black letterbox bars (template reels put memes in the middle of a 9:16 frame)."""
    err = subprocess.run(["ffmpeg", "-v", "info", "-ss", f"{a:.2f}", "-i", str(f), "-t", f"{max(0.2, b - a):.2f}",
                          "-vf", "cropdetect=limit=24:round=2:reset=1", "-an", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    found = [ln.split("crop=")[-1].strip() for ln in err.splitlines() if "crop=" in ln]
    if not found:
        return None
    from collections import Counter
    w, h, x, y = (int(v) for v in Counter(found).most_common(1)[0][0].split(":"))  # one stray frame can't spoil it
    return f"crop={w}:{h}:{x}:{y}" if w > 100 and h > 100 else None


# ---------------------------------------------------------------------------------- cli
def add_args(p) -> None:
    sub = p.add_subparsers(dest="memes_cmd", required=True)
    s = sub.add_parser("split", help="cut template reels into single memes (next to the reel)")
    s.add_argument("files", nargs="+")
    s.add_argument("--whole", action="store_true", help="the reel is one meme/effect: only trim end card + bars")
    sub.add_parser("list", help="how many memes each mood has")


def run(args) -> list:
    ensure_library()
    if args.memes_cmd == "split":
        made = []
        for f in args.files:
            got = split(Path(f), whole=args.whole)
            print(f"  {f}: {len(got)} meme(s) -> {Path(f).parent}  (delete the bad cuts, then you can delete the reel)")
            made += got
        return made
    for m in MOODS:
        print(f"  {m:10} {len(files(m)) - (len(files('any')) if m != 'any' else 0):3d}")
    return []
