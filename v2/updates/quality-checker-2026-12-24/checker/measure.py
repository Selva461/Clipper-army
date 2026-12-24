"""Numbers read straight from a finished video file, with ffmpeg and numpy. No AI, no internet, no judgement: rules.py judges.

The picture is read once, every frame, at 72x128 (or 128x72). That is enough for black, frozen, flashing, stuttering
and cut detection, and an 11 minute film fits in memory because only a few numbers per frame are kept."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np

SMALL = 128                    # the long side of the small picture
BLACK = 0.004                  # average relative luminance of a black picture
FLASH_STEP, FLASH_DARK, FLASH_AREA = 0.10, 0.80, 0.25    # WCAG 2.2 "general flash": change >= 10%, darker side < 80%, over 25% of the picture
REPEAT = 0.2                   # a repeated frame: this small a part of the change around it. Encoding alone leaves 0.15 (ffmpeg 9)
CUT_MIN, CUT_RATIO = 12.0, 3.0  # a cut: this much change in one frame, and this many times the change around it
QUARTER = 0.25                 # seconds between samples for `motion`, the measure used for the rivals' videos on 24 Dec


NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)      # Windows: never flash a black window over someone's work


def run(args: list[str], text: bool = True):
    r = subprocess.run(args, capture_output=True, text=text, creationflags=NO_WINDOW, **({"encoding": "utf-8", "errors": "replace"} if text else {}))
    if r.returncode:
        raise RuntimeError(f"{args[0]} failed: {(r.stderr if text else r.stderr.decode(errors='replace'))[-400:]}")
    return r


def probe(path: Path) -> dict:
    p = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]).stdout)
    v = next((s for s in p["streams"] if s["codec_type"] == "video"), None)
    if v is None:
        raise RuntimeError(f"{path.name} has no picture")
    a, b = (v.get("avg_frame_rate") or "0/1").split("/")
    return {"width": int(v["width"]), "height": int(v["height"]), "fps": float(a) / max(float(b), 1),
            "seconds": float(p["format"]["duration"]), "has_audio": any(s["codec_type"] == "audio" for s in p["streams"])}


class Flashes:
    """Counts light-dark-light swings per spot of the picture, over the last second."""

    def __init__(self, first: np.ndarray, fps: int):
        self.top, self.low, self.up = first.copy(), first.copy(), np.zeros(first.shape, np.int8)
        self.window = np.zeros((fps, *first.shape), bool)
        self.count = np.zeros(first.shape, np.int16)
        self.n = 0

    def add(self, y: np.ndarray) -> float:
        """Share of the picture that swung more than 6 times (3 whole flashes) in the last second."""
        self.top, self.low = np.maximum(self.top, y), np.minimum(self.low, y)
        fell = (self.up >= 0) & (self.top - y >= FLASH_STEP) & (y < FLASH_DARK)
        rose = (self.up <= 0) & (y - self.low >= FLASH_STEP) & (self.low < FLASH_DARK) & ~fell
        turned = fell | rose
        self.up[fell], self.up[rose] = -1, 1
        self.top[turned] = self.low[turned] = y[turned]
        slot = self.n % len(self.window)
        self.count += turned.astype(np.int16) - self.window[slot]
        self.window[slot] = turned
        self.n += 1
        return float((self.count > 6).mean())


def coarse(y: np.ndarray, block: int = 16) -> np.ndarray:
    """Average light of big areas, so texture sliding past a moving camera does not count as a flash."""
    h, w = (n // block * block for n in y.shape)
    return y[:h, :w].reshape(h // block, block, w // block, block).mean((1, 3))


def picture(path: Path, info: dict) -> dict:
    """Per frame: light, change from the frame before, change from two frames before, flashing area. Plus the quarter-second changes."""
    k = SMALL / max(info["width"], info["height"])
    w, h = (max(2, round(info[s] * k / 2) * 2) for s in ("width", "height"))
    fps = round(info["fps"])
    linear = (np.where((c := np.arange(256) / 255) <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)).astype(np.float32)
    weights = np.array([0.2126, 0.7152, 0.0722], np.float32)
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", f"scale={w}:{h}:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=NO_WINDOW)
    size, step = w * h * 3, max(1, round(fps * QUARTER))
    light, change, change2, flashing, rushing, quarter = [], [0.0], [0.0, 0.0], [], [], []
    prev = prev2 = kept = areas = detail = None
    while len(raw := proc.stdout.read(size)) == size:
        f = np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.int16)
        y = linear[f] @ weights
        big = coarse(y)
        areas, detail = areas or Flashes(big, fps), detail or Flashes(y, fps)
        flashing.append(areas.add(big))
        rushing.append(detail.add(y))
        light.append(float(y.mean()))
        if prev is not None:
            change.append(float(np.abs(f - prev).mean()))
        if prev2 is not None:
            change2.append(float(np.abs(f - prev2).mean()))
        if (len(light) - 1) % step == 0:
            if kept is not None:
                quarter.append(float(np.abs(f - kept).mean()))
            kept = f
        prev, prev2 = f, prev
    said = proc.stderr.read().decode(errors="replace")
    if proc.wait() or not light:
        raise RuntimeError(f"ffmpeg could not read {path.name}: {said[-400:]}")
    n = len(light)
    return {"fps": fps, "light": np.array(light), "change": np.array(change[:n]), "change2": np.array(change2[:n]),
            "flashing": np.array(flashing), "rushing": np.array(rushing), "quarter": np.array(quarter)}


def around(x: np.ndarray, reach: int) -> np.ndarray:
    """The middle value of the frames on both sides of each frame, without the frame itself."""
    p = np.pad(x, reach, mode="edge")
    v = np.lib.stride_tricks.sliding_window_view(p, 2 * reach + 1)
    return np.median(np.delete(v, reach, axis=1), axis=1)


def cuts(pic: dict) -> list[int]:
    """Frames where a new shot starts."""
    d, base = pic["change"], around(pic["change"], 5)
    return [i for i in range(1, len(d)) if d[i] >= CUT_MIN and d[i] >= CUT_RATIO * base[i] and d[i] == d[max(0, i - 2):i + 3].max()]


def glitches(pic: dict) -> list[int]:
    """Single wrong frames: the frame differs from both neighbours, and the neighbours look like each other."""
    d, d2 = pic["change"], pic["change2"]
    return [i for i in range(1, len(d) - 1) if min(d[i], d[i + 1]) >= CUT_MIN and d2[i + 1] < 0.4 * min(d[i], d[i + 1])]


def runs(mask: np.ndarray, at_least: int) -> list[tuple[int, int]]:
    """(first, end) of every stretch of True that is long enough."""
    edge = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(np.int8), [0]])))
    return [(int(a), int(b)) for a, b in zip(edge[::2], edge[1::2]) if b - a >= at_least]


def stutters(pic: dict, cut: list[int]) -> list[int]:
    """Frames that repeat the one before while the picture around them is moving. Frames beside a cut are left out."""
    d, base = pic["change"], around(pic["change"], 4)
    near = {i + k for i in cut for k in range(-4, 5)}
    return [i for i in range(1, len(d) - 1) if i not in near and base[i] >= 1.0 and d[i] < REPEAT * base[i]]


def sound(path: Path, seconds: float) -> dict:
    """Loudness, true peak, quiet stretches and how the sound begins and ends."""
    said = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128=peak=true,silencedetect=n=-45dB:d=0.4", "-f", "null", "-"]).stderr
    end = said[said.rindex("Summary:"):]
    number = lambda pattern: float(m[1].replace("-inf", "-99")) if (m := re.search(pattern, end)) else -99.0
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", said)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", said)] + [seconds]
    raw = run(["ffmpeg", "-v", "error", "-sseof", "-0.3", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], text=False).stdout
    tail = np.frombuffer(raw[:len(raw) // 2 * 2], np.int16)[-320:].astype(np.float64) / 32768      # the last 20 ms
    return {"loudness": number(r"I:\s+(-?[\d.]+|-inf) LUFS"), "range": number(r"LRA:\s+(-?[\d.]+) LU"), "peak": number(r"Peak:\s+(-?[\d.]+|-inf) dBFS"),
            "quiet": [(max(a, 0.0), b) for a, b in zip(starts, ends)],
            "end_db": round(float(20 * np.log10(max(np.sqrt((tail ** 2).mean()), 1e-5))), 1) if len(tail) else -99.0}


def measure(path: Path) -> dict:
    path = Path(path)
    info = probe(path)
    pic = picture(path, info)
    fps, d = pic["fps"], pic["change"]
    cut = cuts(pic)
    calm = around(pic["quarter"], 2) if len(pic["quarter"]) else np.zeros(0)
    dead = runs(calm < 3.0, round(3 / QUARTER))                                        # almost no movement for 3 s or more
    longest = max([b - a for a, b in zip([0, *cut], [*cut, len(d)])]) / fps
    secs = lambda pairs: [(round(a / fps, 1), round(b / fps, 1)) for a, b in pairs]
    return {**info, "frames": len(d),
            "black": secs(runs(pic["light"] < BLACK, max(2, fps // 10))),
            "frozen": secs(runs(d < 0.02, fps)),
            "dead": [(a * QUARTER, b * QUARTER) for a, b in dead],
            "flashes": secs(runs(pic["flashing"] >= FLASH_AREA, 1)),
            "rushing": secs(runs(pic["rushing"] >= FLASH_AREA, fps // 2)),
            "glitches": [round(i / fps, 2) for i in glitches(pic)],
            "stutters": [round(i / fps, 2) for i in stutters(pic, cut)],
            "cuts": [round(i / fps, 2) for i in cut],
            "smears": secs(runs(np.convolve(d >= 16, np.ones(fps) / fps, "same") > 0.5, 2 * fps)),
            "motion": round(float(np.median(pic["quarter"])), 1) if len(pic["quarter"]) else 0.0,
            "first_second": round(float(np.median(d[1:fps])), 2) if len(d) > 2 else 0.0,
            "longest_shot": round(longest, 1),
            "sound": sound(path, info["seconds"]) if info["has_audio"] else None}
