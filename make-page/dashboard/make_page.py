"""The dashboard's "Make videos" page (27 Dec 2026): http://127.0.0.1:8765/make

Start, watch and stop cine/make_all.py, play what it made, and send a finished video to posting with one OK.
It only runs what Avles would type himself:

    cine\\.venv\\Scripts\\python.exe make_all.py <the batch's battle names>       (Start)
    taskkill /PID <its process> /T /F                                          (Stop)
    python -m factory tick import  and  python -m factory ok <id>              (OK to post)

Nothing posts from here unless he presses OK on that video: an OK'd video is copied into work\\<channel> with
"status": "held" in its meta.json, so the factory imports it as held even on a channel that doesn't wait for an OK,
and `factory ok` then makes it ready. make_all.py itself writes only to cine\\build\\all, never to the posting folders.

server.py calls get() and post(); everything else is here, so the page works with the 25 Dec and the 26 Dec server.py.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs

HERE = Path(__file__).resolve().parent
V2 = Path(os.environ.get("MAKE_PAGE_V2") or HERE.parent)
CINE = V2 / "cine"
OUT = CINE / "build" / "all"                 # where make_all.py puts videos, REPORT.txt and one log per battle
WORK = V2 / "work"                           # the factory's folders
RUN = OUT / "page_run.json"                  # the run this page started: process, batch, names
RUN_LOG = OUT / "page_run.log"               # make_all.py's own output for that run
SENT = OUT / "page_sent.json"                # videos sent to posting from this page
MUTEX = "EmperorsAtWarVideos"                # make_all.py holds this while it runs (also when started by hand)
MEDIA = {".mp4": "video/mp4", ".jpg": "image/jpeg", ".png": "image/png"}
CHANNELS = ("emperors", "emperors_long", "emperors_brief")
WIN = os.name == "nt"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_lock = threading.Lock()                     # one button at a time


# ------------------------------------------------------------------------------------------------ batches
def battle_names() -> set[str]:
    """What make_all.py accepts: the old Python episodes and every battles/*.txt."""
    eps = {f.stem for f in (CINE / "episodes").glob("*.py") if not f.stem.startswith("_") and not f.stem.endswith("_battle")}
    return eps | {f.stem for f in (CINE / "battles").glob("*.txt")}


def words_of(file: Path, seen: frozenset = frozenset()) -> list[str]:
    """The words in a queue file without its # notes; `queues/x.txt` inside one stands for that file's words."""
    if file in seen:
        raise ValueError(f"{file.name} includes itself.")
    out = []
    for line in file.read_text(encoding="utf-8").splitlines():
        for w in line.split("#")[0].split():
            out += words_of(CINE / w, seen | {file}) if w.endswith(".txt") else [w]
    return out


def label_of(file: Path) -> str:
    """The first # line of a queue file, without a date in brackets; else its name."""
    for line in file.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("#"):
            text = re.sub(r"\s*\(\d{1,2} \w{3} \d{4}\)\s*$", "", line.strip("# ").strip())
            return text or file.stem
        if line.strip():
            break
    return file.stem.replace("_", " ").capitalize()


def batches() -> list[dict]:
    out = []
    files = ([CINE / "queue.txt"] if (CINE / "queue.txt").exists() else []) + sorted((CINE / "queues").glob("*.txt"))
    for f in files:
        rel = f.relative_to(CINE).as_posix()
        try:
            n = len(words_of(f))
        except (OSError, ValueError):
            continue
        name = "Usual order (queue.txt)" if rel == "queue.txt" else label_of(f)
        if rel == "queue.txt" and label_of(f).upper().startswith("PAUSED"):
            name += ": " + label_of(f).split(". ")[0]
        out.append(dict(id=rel, label=name[:110], count=n))
    return out


# ------------------------------------------------------------------------------------------------ the run
def _read(f: Path, default):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(f: Path, data) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(f)


def _alive(pid: int) -> bool:
    if not pid:
        return False
    if WIN:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return code.value == 259                        # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:                                                # a finished child we started is a zombie until reaped
        return os.waitpid(pid, os.WNOHANG) == (0, 0)
    except ChildProcessError:
        return True


def _mutex_held() -> bool:
    """True while any make_all.py runs, even one started by hand in PowerShell (it holds a named Windows mutex)."""
    if not WIN:
        return False
    import ctypes
    k = ctypes.windll.kernel32
    k.OpenMutexW.restype = ctypes.c_void_p
    h = k.OpenMutexW(0x00100000, False, MUTEX)         # SYNCHRONIZE
    if h:
        k.CloseHandle(ctypes.c_void_p(h))
        return True
    return False


def _script_runs() -> list[dict]:
    """make_all.py runs started by hand (PowerShell, a .bat): [{pid, args, started}]. Read only; nothing is changed."""
    found = []
    if WIN:
        if not _mutex_held():
            return []
        ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $_.CommandLine -like '*make_all.py*' } | "
              "ForEach-Object { [pscustomobject]@{pid=$_.ProcessId; ppid=$_.ParentProcessId; cmd=$_.CommandLine; "
              "started=[DateTimeOffset]::new($_.CreationDate).ToUnixTimeSeconds()} } | ConvertTo-Json -Compress")
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True,
                                 timeout=20, creationflags=NO_WINDOW).stdout.strip()
            rows = json.loads(out) if out else []
        except (OSError, ValueError, subprocess.TimeoutExpired):
            rows = []
        rows = [rows] if isinstance(rows, dict) else rows
        pids = {r["pid"] for r in rows}
        for r in rows:
            if r.get("ppid") in pids:            # a venv python.exe starts the real one as its child: keep the outer one
                continue
            import shlex
            args = shlex.split(r["cmd"].replace("\\", "/"), posix=True)
            found.append(dict(pid=r["pid"], args=args, started=float(r.get("started") or 0)))
    else:
        for d in Path("/proc").glob("[0-9]*"):
            try:
                args = (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")[:-1]
                if any(Path(x).name == "make_all.py" for x in args) and _alive(int(d.name)):
                    found.append(dict(pid=int(d.name), args=args, started=_linux_start(int(d.name))))
            except OSError:
                continue
        pids = {f["pid"] for f in found}
        found = [f for f in found if _parent(f["pid"]) not in pids]
    for f in found:
        f["words"] = f["args"][next(i for i, x in enumerate(f["args"]) if Path(x).name == "make_all.py") + 1:]
    return found


def _linux_start(pid: int) -> float:
    """When a process started, in seconds since 1970 (Linux; used for tests in the cloud)."""
    boot = next(float(x.split()[1]) for x in Path("/proc/stat").read_text().splitlines() if x.startswith("btime"))
    ticks = int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19])
    return boot + ticks / os.sysconf("SC_CLK_TCK")


def _parent(pid: int) -> int:
    try:
        return int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
    except (OSError, IndexError, ValueError):
        return 0


_cache: dict = {}


def live_run() -> dict | None:
    """The make_all.py run going on now, from this page or by hand: {pid, names, batch, started, mine}; None if none."""
    run = _read(RUN, {})
    if _alive(run.get("pid", 0)) and not run.get("ended"):
        return dict(pid=run["pid"], names=run.get("names") or [], batch=run.get("batch") or "", started=run.get("started", 0), mine=True)
    age = time.time() - _cache.get("t", 0)                     # asking Windows for command lines takes a second, so not on every look
    if not WIN or age > 10 or (age > 3 and not _cache.get("runs") and _mutex_held()):
        _cache.update(t=time.time(), runs=_script_runs())
    runs = [r for r in _cache["runs"] if _alive(r["pid"])]
    if not runs:
        return {"pid": 0, "names": [], "batch": "started by hand", "started": 0, "mine": False} if _mutex_held() else None
    r = runs[0]
    names, batch = [], " ".join(r["words"]) or "queue.txt"
    try:
        names = queue_names(r["words"])
    except (OSError, ValueError):
        pass
    return dict(pid=r["pid"], names=names, batch=batch, started=r["started"], mine=False)


def queue_names(words: list[str]) -> list[str]:
    """What make_all.py makes for these words: queue.txt with none, a queues/x.txt stands for its names."""
    if not words:
        return words_of(CINE / "queue.txt")
    out = []
    for w in words:
        out += words_of(CINE / w.replace("\\", "/")) if w.endswith(".txt") else [w]
    return out


def running() -> tuple[bool, bool]:
    """(something is making videos, this page started it)."""
    r = live_run()
    return r is not None, bool(r and r["mine"])


def python_for_cine() -> str:
    for p in (CINE / ".venv" / "Scripts" / "python.exe", CINE / ".venv" / "bin" / "python"):
        if p.exists():
            return str(p)
    return os.environ.get("CINE_PYTHON") or sys.executable


def python_for_factory() -> str:
    """The dashboard runs from the factory's .venv (pythonw.exe); its python.exe sits beside it."""
    p = Path(sys.executable).with_name("python.exe")
    return str(p) if WIN and p.exists() else sys.executable


def start(batch: str) -> str:
    with _lock:
        busy, _ = running()
        if busy:
            return "Videos are already being made. Press Stop first if you want another batch."
        f = (CINE / batch).resolve()
        if CINE.resolve() not in f.parents or f.suffix != ".txt" or not f.is_file():
            raise ValueError("That batch was not found.")
        names = words_of(f)
        if not names:
            raise ValueError("That batch is empty. make_all.py would then draw every battle, so nothing was started.")
        unknown = sorted({w.partition(":")[0] for w in names} - battle_names())
        if unknown:
            raise ValueError(f"No battle file for {', '.join(unknown[:8])}. Copy the 25 Dec battle files into cine\\battles first.")
        OUT.mkdir(parents=True, exist_ok=True)
        log = RUN_LOG.open("w", encoding="utf-8")
        kw = dict(creationflags=NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP) if WIN else dict(start_new_session=True)
        p = subprocess.Popen([python_for_cine(), "make_all.py", *names], cwd=CINE, stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}, **kw)
        log.close()
        _write(RUN, dict(pid=p.pid, batch=batch, names=names, started=time.time()))
        threading.Thread(target=_wait, args=(p,), daemon=True).start()
        return f"Started {len(names)} from {batch}. The first one is being drawn now."


def _wait(p: subprocess.Popen) -> None:
    code = p.wait()
    run = _read(RUN, {})
    if run.get("pid") == p.pid:
        run.update(ended=time.time(), code=code)
        _write(RUN, run)


def stop() -> str:
    with _lock:
        r = live_run()
        if not r:
            return "Nothing is being made."
        if not r["pid"]:
            return "Videos are being made, but I couldn't find that run to stop it. Close its PowerShell window instead."
        pid = r["pid"]
        if WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=NO_WINDOW)
        else:
            try:
                os.killpg(pid, signal.SIGTERM) if r["mine"] else os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        for _ in range(50):
            if not _alive(pid):
                break
            time.sleep(0.1)
        _cache.clear()
        if r["mine"]:
            run = _read(RUN, {})
            run.update(ended=time.time(), code="stopped")
            _write(RUN, run)
        return "Stopped. Press Start again to carry on: finished scenes are kept."


# ------------------------------------------------------------------------------------------------ progress
SCENE = re.compile(r"scene \S+ done, (\d+)/(\d+) frames, ([\d.]+) a second")


def _tail(f: Path, n: int = 12, limit: int = 40_000) -> list[str]:
    try:
        with f.open("rb") as fh:
            fh.seek(max(0, f.stat().st_size - limit))
            return fh.read().decode("utf-8", "replace").splitlines()[-n:]
    except OSError:
        return []


def _titles() -> dict[str, str]:
    """battle -> a title for the "now making" line: its first Short's title from the battle file."""
    if time.time() - _cache.get("titles_t", 0) < 300:
        return _cache["titles"]
    out = {}
    for f in (CINE / "battles").glob("*.txt"):
        try:
            found = re.findall(r"^##\s*Short:\s*([^|]*)\|[^|]*\|\s*(.+)$", f.read_text(encoding="utf-8"), re.M)
        except OSError:
            continue
        for name, title in found:
            out[f"{f.stem}_{name.strip()}"] = out[name.strip()] = title.strip()
        if found:
            out.setdefault(f.stem, found[0][1].strip())
    _cache.update(titles=out, titles_t=time.time())
    return out


BUILD = Path(os.environ.get("CINE_BUILD") or CINE / "build")   # render.py's folder: scene files, voice cache, sound
STEP_TEXT = {
    "voice": "Writing the voice and timing every scene",
    "draw": "Drawing the frames on the graphics card",
    "sound": "Mixing voice, music and battle sound, and joining picture and sound",
    "check": "Checking the finished video (size, length, loudness, smeared shots)",
}


def _born(f: Path) -> float:
    st = f.stat()
    return getattr(st, "st_birthtime", 0) or (st.st_ctime if WIN else 0) or st.st_mtime


def _newest(folder: Path, pattern: str) -> Path | None:
    try:
        files = [f for f in folder.glob(pattern) if f.is_file()]
    except OSError:
        return None
    return max(files, key=lambda f: f.stat().st_mtime, default=None)


def _log_for(word: str) -> Path:
    name, _, part = word.partition(":")
    return OUT / f"{name}_{part}.log" if part else OUT / f"{name}.log"


def progress(run: dict) -> tuple[dict | None, int, str]:
    """(what is happening now, its place in the batch, which step of the strip to light). Read from what the engine
    leaves on disk, so it works the same for a run started here and one started in PowerShell:
      build\\all\\<battle>.log      make.py's lines: "scene 3 done, 900/2200 frames, 6.6 a second", "ready: ..."
      build\\voice\\*.wav            a new voice line is being written
      build\\<battle>\\<short>\\scene_NN.part   the scene being drawn now
      build\\film_<short>.wav       voice, music and sound being mixed, then joined to the picture"""
    now, names, started = time.time(), run.get("names") or [], run.get("started") or 0
    logs = [(w, _log_for(w)) for w in names] if names else \
        [(f.stem, f) for f in OUT.glob("*.log") if f.name != RUN_LOG.name] if OUT.exists() else []
    logs = [(w, f) for w, f in logs if f.exists() and f.stat().st_mtime >= started - 5]
    if run.get("mine"):                                         # this page's run: make_all.py says which one it is on
        said = [m[1] for line in _tail(RUN_LOG, 400, 200_000) if (m := re.match(r"^making (\S+) - progress in", line))]
        logs = [(w, f) for w, f in logs if said and (f.stem == said[-1] or w == said[-1])]
    if not logs:
        return dict(step="voice", text="Starting: reading the battle file", what=names[0] if names else "", title="", log=[],
                    frames_done=0, frames_total=0, fps=None, eta_s=None, scene=None, elapsed_s=round(now - started) if started else None), 0, "voice"
    word, log = max(logs, key=lambda x: x[1].stat().st_mtime)
    battle = word.partition(":")[0]
    index = names.index(word) if word in names else 0
    tail = _tail(log, 400, 200_000)
    since = max((i for i, line in enumerate(tail) if line.startswith(("ready:", "up to date:", "new description:"))), default=-1)
    part_now = tail[since + 1:]                                 # the lines of the video being made now (a battle can make several)
    scenes = [m for line in part_now if (m := SCENE.search(line))]
    done = total = 0
    fps = None
    if scenes:
        done, total, fps = int(scenes[-1][1]), int(scenes[-1][2]), float(scenes[-1][3])
    part = _newest(BUILD / battle, "**/*.part")
    mixing = _newest(BUILD, "film_*.wav")
    voice = _newest(BUILD / "voice", "*.wav")
    short = part.parent.name if part else ""
    if part and now - part.stat().st_mtime < 60:
        step = "draw"
    elif mixing and now - mixing.stat().st_mtime < 900 and mixing.stat().st_mtime >= log.stat().st_mtime - 600:
        step, short = "sound", mixing.stem.removeprefix("film_")
    elif voice and now - voice.stat().st_mtime < 30:
        step = "voice"
    elif since >= 0 and not part_now:
        step = "check"
    elif not scenes:
        step = "voice"
    else:
        step = "draw" if done < total else "sound"
    live = done
    if step == "draw" and fps and total:                        # between two "scene done" lines: frames drawn since, at the same speed
        live = min(total - 1, done + int(fps * max(0.0, now - log.stat().st_mtime)))
    titles = _titles()
    cur = dict(step=step, text=STEP_TEXT[step], what=word, short=short,
               title=titles.get(short) or titles.get(battle) or "",
               frames_done=live, frames_total=total, fps=fps, eta_s=round((total - live) / fps) if fps and total and step == "draw" else None,
               scene=(int(SCENE_K.search(scenes[-1].string)[1]) + (2 if step == "draw" else 1)) if scenes else (1 if step == "draw" else None),
               voices=sum(1 for f in (BUILD / "voice").glob("*.wav") if f.stat().st_mtime >= _born(log)) if step == "voice" else None,
               elapsed_s=round(now - _born(log)), log=tail[-14:])
    return cur, index, step


SCENE_K = re.compile(r"scene (\d+) done")


def batch_eta(run: dict, index: int) -> int | None:
    """Time left for the whole batch: time spent so far per finished Short, times the Shorts still to make."""
    names, started = run.get("names") or [], run.get("started") or 0
    if not names or not started or index < 1:
        return None
    return round((time.time() - started) / index * (len(names) - index))


def report() -> dict:
    f = OUT / "REPORT.txt"
    try:
        return dict(text=f.read_text(encoding="utf-8"))
    except OSError:
        return dict(text="")


# ------------------------------------------------------------------------------------------------ finished videos
def finished() -> list[dict]:
    sent = _read(SENT, {})
    out = []
    for final in OUT.glob("emperors*/film_*/final.mp4") if OUT.exists() else []:
        d = final.parent
        meta, check = _read(d / "meta.json", {}), _read(d / "check.json", {})
        if not meta:
            continue                                                 # meta.json is written last: not finished yet
        rel = f"{d.parent.name}/{d.name}"
        pic = next((p for p in (d / "cover.jpg", OUT / "sheets" / f"{d.parent.name}_{d.name}.jpg") if p.exists()), None)
        out.append(dict(id=rel, channel=d.parent.name, title=meta.get("title") or d.name, seconds=meta.get("seconds") or check.get("seconds"),
                        mb=check.get("mb") or round(final.stat().st_size / 1e6, 1), problems=check.get("problems", []),
                        checked=bool(check), wide=d.parent.name != "emperors",
                        thumb=f"/make/media?p={pic.relative_to(OUT).as_posix()}&t={int(pic.stat().st_mtime)}" if pic else "",
                        video=f"/make/media?p={rel}/final.mp4&t={int(final.stat().st_mtime)}", sent=sent.get(rel), at=final.stat().st_mtime))
    return sorted(out, key=lambda v: -v["at"])


def state() -> dict:
    r = live_run()
    run = _read(RUN, {})
    cur, index, stage = progress(r) if r else (None, 0, "batch")
    fin = finished()
    if not r and fin:
        stage = "ok"
    last = None
    if run.get("ended") and not r and run.get("code") not in (0, "stopped"):
        tail = _tail(RUN_LOG, 12)
        last = dict(code=run["code"], msg=next((line for line in reversed(tail) if line.strip()), "see page_run.log"), log=tail)
    jobs = len(r["names"]) if r and r["names"] else (index + 1 if r else 0)
    return dict(running=bool(r), mine=bool(r and r["mine"]), by_hand=bool(r and not r["mine"]), batch=(r or run).get("batch") or "",
                batches=batches(), jobs=jobs, index=index, stage=stage, current=cur, batch_eta_s=batch_eta(r, index) if r else None,
                finished=fin, report=report(), last=last)


# ------------------------------------------------------------------------------------------------ OK to post
def _factory(*args: str, timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run([python_for_factory(), "-m", "factory", *args], cwd=V2, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, creationflags=NO_WINDOW)


def ok(rel: str) -> str:
    """Copy one finished video into the factory's folder as held, import it, then give it Avles's OK."""
    with _lock:
        src = (OUT / str(rel)).resolve()
        if OUT.resolve() not in src.parents or src.parent.name not in CHANNELS or not (src / "final.mp4").is_file() \
                or not (src / "meta.json").is_file():
            raise ValueError("That video was not found.")
        ch, name = src.parent.name, src.name
        vid = f"{ch}/{name}"
        dst = WORK / ch / name
        sent = _read(SENT, {})
        if dst.exists() and vid not in sent:
            raise ValueError(f"work\\{ch}\\{name} already exists, so it was left alone. It may have been posted before.")
        if not dst.exists():
            tmp = WORK / ch / f".{name}.copying"
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.copytree(src, tmp, ignore=shutil.ignore_patterns("meta.json", "check.json", "*.tmp"))
            tmp.rename(dst)
            meta = json.loads((src / "meta.json").read_text(encoding="utf-8"))
            meta["status"] = "held"                                  # imported as held, whatever the channel's policy says
            meta["held_for"] = "Avles's OK on the Make videos page"
            m = dst / "meta.json.tmp"                                # meta.json last: the factory only imports folders that have one
            m.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
            m.replace(dst / "meta.json")
        sent[vid] = dict(state="held", at=time.strftime("%d %b %H:%M"))
        _write(SENT, sent)
        imp = _factory("tick", "import")
        if "another tick is running" in (imp.stdout + imp.stderr):
            return "Copied and held. The factory is busy right now, so press Finish OK again in a few minutes."
        got = _factory("ok", vid, timeout=120)
        if got.returncode:
            why = (got.stdout + got.stderr).strip().splitlines()[-1:] or ["no reason given"]
            return f"Copied and held, but the OK didn't go through ({why[0][:160]}). Press Finish OK again later."
        sent[vid] = dict(state="ready", at=time.strftime("%d %b %H:%M"))
        _write(SENT, sent)
        return "Your OK is saved. The factory posts it on the channel's schedule."


# ------------------------------------------------------------------------------------------------ web
def local_host(headers, port: int) -> bool:
    host = str(headers.get("Host") or "").strip().lower()
    return host in {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}


def _media(handler, rel: str) -> None:
    f = (OUT / rel).resolve() if rel else None
    if not f or OUT.resolve() not in f.parents or f.suffix.lower() not in MEDIA or not f.is_file():
        return handler.send_error(404)
    size, rng = f.stat().st_size, handler.headers.get("Range")
    start, end = 0, size - 1
    if rng:
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip())
        if not m or not (m[1] or m[2]):
            start = -1
        elif not m[1]:
            start = max(0, size - int(m[2]))
        else:
            start, end = int(m[1]), min(int(m[2]), size - 1) if m[2] else size - 1
        if not 0 <= start <= end:
            handler.send_response(416)
            handler.send_header("Content-Range", f"bytes */{size}")
            handler.send_header("Content-Length", "0")
            return handler.end_headers()
    handler.send_response(206 if rng else 200)
    handler.send_header("Content-Type", MEDIA[f.suffix.lower()])
    handler.send_header("Accept-Ranges", "bytes")
    handler.send_header("Content-Length", str(end - start + 1))
    handler.send_header("Cache-Control", "no-store")
    if rng:
        handler.send_header("Content-Range", f"bytes {start}-{end}/{size}")
    handler.end_headers()
    with f.open("rb") as fh:
        fh.seek(start)
        left = end - start + 1
        while left > 0:
            chunk = fh.read(min(1 << 20, left))
            if not chunk:
                break
            try:
                handler.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                return
            left -= len(chunk)


def _json(handler, code: int, data) -> None:
    body = json.dumps(data).encode()
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def get(handler, path: str, query: str, token: str) -> bool:
    """True if this was the page's request (and it was answered)."""
    if path not in ("/make", "/make/", "/make/media", "/api/make/state"):
        return False
    if not local_host(handler.headers, handler.server.server_address[1]):
        _json(handler, 403, {"msg": "Not allowed."})
    elif path == "/api/make/state":
        _json(handler, 200, state())
    elif path == "/make/media":
        _media(handler, parse_qs(query).get("p", [""])[0])
    else:
        body = (HERE / "make.html").read_text(encoding="utf-8").replace("__TOKEN__", token).encode()
        handler.send_response(200)
        handler.send_header("Content-Type", "text/html; charset=utf-8")
        handler.send_header("Content-Length", str(len(body)))
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        handler.wfile.write(body)
    return True


def post(handler, token: str) -> bool:
    if handler.path != "/api/make":
        return False
    import secrets
    if not secrets.compare_digest(str(handler.headers.get("X-Token") or ""), token) or \
            not local_host(handler.headers, handler.server.server_address[1]):
        _json(handler, 403, {"msg": "Not allowed."})
        return True
    try:
        n = int(handler.headers.get("Content-Length") or 0)
    except ValueError:
        n = -1
    if not 0 <= n <= 100_000:
        _json(handler, 400, {"msg": "Bad request."})
        return True
    try:
        a = json.loads(handler.rfile.read(n) or b"{}")
        do = a.get("do")
        if do == "start":
            msg = start(str(a.get("batch") or "queue.txt"))
        elif do == "stop":
            msg = stop()
        elif do == "ok":
            msg = ok(str(a.get("id") or ""))
        else:
            raise ValueError("Unknown button.")
        good = True
    except ValueError as e:
        msg, good = str(e), False
    except Exception as e:  # noqa: BLE001 - shown on the page, the button can be pressed again
        msg, good = f"That didn't work: {str(e)[:200]}", False
    _json(handler, 200, {"ok": good, "msg": msg, "state": state()})
    return True
