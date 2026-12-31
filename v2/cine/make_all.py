"""Make every battle video and check it, offline and with no AI calls. Nothing is posted.

    python make_all.py                    the order in queue.txt; without that file every battle in episodes/ and battles/
    python make_all.py zama cannae        only these, in this order
    python make_all.py zama:brief         one part: long, brief, shorts, or the name of one Short

Runs make.py for one battle after another, then measures each finished video and writes REPORT.txt: one line per video,
OK or what is wrong. sheets/ holds one small picture per video for a quick look. Videos go to build/all, never to the
posting folders. Run it again after a shutdown: finished scenes and finished checks are kept.
"""
import ctypes
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

import library

HERE = Path(__file__).resolve().parent
OUT = HERE / "build" / "all"
FPS = 30
SMEAR, SMEAR_S = 16, 2          # measured on two real videos: a smeared shot changes 17 to 19 a frame for seconds, normal shots stay below


def episodes():
    return sorted(f.stem for f in (HERE / "episodes").glob("*.py") if not f.stem.startswith("_") and not f.stem.endswith("_battle")) + library.names()


def queue(words, file=HERE / "queue.txt"):
    """What to make, in order, as (battle, part) pairs; part is None for the whole battle."""
    if not words and file.exists():
        words = [w for line in file.read_text(encoding="utf-8").splitlines() for w in line.split("#")[0].split()]
    while any(w.endswith(".txt") for w in words):                    # `queues/india.txt` stands for the names in that file (25 Dec)
        words = [x for w in words for x in ([y for line in (HERE / w).read_text(encoding="utf-8").splitlines() for y in line.split("#")[0].split()] if w.endswith(".txt") else [w])]
    return [(name, part or None) for name, _, part in (w.partition(":") for w in words or episodes())]


def smears(change):
    """Seconds where the picture changes too much from frame to frame for too long: (start, end) pairs."""
    fast = [statistics.median(change[i:i + FPS]) >= SMEAR for i in range(0, len(change), FPS)]
    out, start = [], None
    for sec, f in enumerate(fast + [False]):
        if f and start is None:
            start = sec
        elif not f and start is not None:
            if sec - start >= SMEAR_S:
                out.append((start, sec))
            start = None
    return out


def problems(m):
    """What is wrong with one measured video, in plain words."""
    out = []
    if (m["w"], m["h"]) not in ((1080, 1920), (1920, 1080)) or m["fps"] != "30/1":
        out.append(f"picture is {m['w']}x{m['h']} at {m['fps']}")
    if abs(m["seconds"] - m["planned"]) > 0.5:
        out.append(f"length {m['seconds']:.1f} s, planned {m['planned']:.1f} s")
    if not -15 <= m["loudness"] <= -13:
        out.append(f"loudness {m['loudness']} LUFS")
    if m["peak"] > -1:
        out.append(f"peak {m['peak']} dBFS")
    return out + [f"look at {a}-{b} s: picture may be smeared" for a, b in smears(m["change"])]


def measure(final):
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(final)],
                                      capture_output=True, text=True, check=True).stdout)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(final), "-vf", "scale=270:-2,signalstats,metadata=print:key=lavfi.signalstats.YDIF:file=-",
                        "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    v, end = probe["streams"][0], r.stderr[r.stderr.rindex("Summary:"):]
    return dict(w=v["width"], h=v["height"], fps=v["r_frame_rate"], seconds=float(probe["format"]["duration"]),
                planned=json.loads((final.parent / "meta.json").read_text(encoding="utf-8"))["seconds"],
                loudness=float(re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", end)[1]), peak=float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", end)[1]),
                change=[float(x) for x in re.findall(r"YDIF=([\d.]+)", r.stdout)])


def sheet(final, seconds, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(final), "-vf", f"fps={12 / seconds:.5f},scale=240:-2,tile=6x2", "-frames:v", "1", str(out)], check=True)


def check(final):
    """Problems of one video; the answer is kept until the video itself changes."""
    note, recipe = final.parent / "check.json", (final.parent / "recipe.id").read_text()
    if note.exists():
        old = json.loads(note.read_text(encoding="utf-8"))
        if old["recipe"] == recipe:
            return old
    m = measure(final)
    sheet(final, m["seconds"], OUT / "sheets" / f"{final.parent.parent.name}_{final.parent.name}.jpg")
    new = dict(recipe=recipe, seconds=round(m["seconds"], 1), mb=round(final.stat().st_size / 1e6, 1), problems=problems(m))
    note.write_text(json.dumps(new), encoding="utf-8")
    return new


def report(failed):
    lines, bad = [], len(failed)
    for final in sorted(OUT.glob("emperors*/film_*/final.mp4")):
        c = check(final)
        bad += bool(c["problems"])
        lines.append(f"{'CHECK' if c['problems'] else 'OK':6}{final.parent.parent.name}/{final.parent.name}  {c['seconds']} s  {c['mb']} MB  {'; '.join(c['problems'])}".rstrip())
    lines += [f"FAILED {name}: see {log}" for name, log in failed]
    text = f"{len(lines)} results, {bad} need a look\n" + "\n".join(lines) + "\n"
    (OUT / "REPORT.txt").write_text(text, encoding="utf-8")
    return text, bad


def only_one(name="EmperorsAtWarVideos"):
    """A mark in Windows that only one run can hold; None if another run has it. Windows removes it when the last process holding it
    ends, however it ends, so nothing is left behind by a crash. The video being drawn holds it too, in case this program dies first."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype, kernel.CreateMutexW.argtypes = ctypes.c_void_p, (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    mark = kernel.CreateMutexW(None, False, name)
    if not mark:
        raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error() == 183:                                  # ERROR_ALREADY_EXISTS
        kernel.CloseHandle(mark)
        return None
    os.set_handle_inheritable(mark, True)
    return mark


def main():
    jobs = queue(sys.argv[1:])
    unknown = {name for name, _ in jobs} - set(episodes())
    if unknown:
        sys.exit(f"no battle called {', '.join(sorted(unknown))}; there are: {', '.join(episodes())}")
    OUT.mkdir(parents=True, exist_ok=True)
    share = None
    if os.name == "nt":
        mark = only_one()
        if not mark:
            sys.exit("the videos are already being made; two runs would get in each other's way")
        share = subprocess.STARTUPINFO(lpAttributeList={"handle_list": [mark]})
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)      # no sleep while this runs; ends with the program
    failed, bad = [], 0
    for name, part in jobs:
        what = f"{name}_{part}" if part else name
        log = OUT / f"{what}.log"
        print("making", what, "- progress in", log, flush=True)
        with log.open("w", encoding="utf-8") as f:
            code = subprocess.run([sys.executable, str(HERE / "make.py"), name, *(["--only", part] if part else [])], cwd=HERE, stdout=f, stderr=subprocess.STDOUT, startupinfo=share,
                                  env={**os.environ, "CINE_WORK": str(OUT), "PYTHONIOENCODING": "utf-8"}).returncode
        if code:
            failed.append((what, log))
        text, bad = report(failed)
        print(text, "FAILED" if code else "finished", what, flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
