"""How much the picture of a finished video moves, and how often it changes completely.

    python motion.py path/to/final.mp4 [more.mp4 ...]

One small picture (36x64, or 64x36 for wide videos) every quarter of a second. Motion is the middle value of the mean RGB difference between
neighbours. A scene change is a difference of 44 or more that stands out from the five on each side and is the largest within three.
Same rule as in the research of 24 Dec 2026, so the numbers can be compared: Segment Zero has 19 to 45 motion, its recent hits 5 to 12 changes a minute."""
import statistics
import subprocess
import sys

import numpy as np


def measure(pictures):
    q = [float(np.abs(a - b).mean()) for a, b in zip(pictures, pictures[1:])]
    cuts = [i for i, v in enumerate(q) if v >= 44 and v == max(q[max(0, i - 3):i + 4]) and v > 1.55 * statistics.median(q[max(0, i - 5):i] + q[i + 1:i + 6])]
    return round(statistics.median(q), 1), round(len(cuts) / (len(q) * .25 / 60), 1)


def pictures_of(video, wide):
    w, h = (64, 36) if wide else (36, 64)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps=4,scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.float32)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        motion, changes = measure(pictures_of(path, "_long" in path))
        print(f"motion {motion}, scene changes a minute {changes}: {path}")
