"""Control panel: Clipper Army with buttons. Double-click START_HERE.bat (or `python -m clipper app`).

It opens a page in your browser (only on this laptop, http://127.0.0.1) where you can:
  make today's clips, watch each clip, fix a title, approve / skip / post now, connect YouTube,
  see the 48-hour scoreboard, and set the daily schedule. Every button runs the same commands as
  before, so the scheduled tasks and the command line keep working exactly as they did.
"""
from __future__ import annotations

import csv
import json
import os
import secrets
import subprocess
import sys
import threading
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .common import DATA_DIR, ROOT, env, read_json, write_json

VERSION = "panel v6 (new/old tabs)"
PROBLEMS = ROOT / "posts" / "_problems.log"  # Claude can read this file to fix things
TOKEN = secrets.token_urlsafe(24)  # stops other websites from pressing your buttons
POSTS = ROOT / "posts"
SETTINGS = DATA_DIR / "app_settings.json"
DEFAULTS = {"require_approval": False, "make_at": "07:00", "slots_youtube": "15:30,19:30", "slots_instagram": "12:30,18:30"}
ACTIONS = {  # button -> the same command you would type
    "run_today": ["today"],
    "make": ["daily"],
    "preview": ["daily", "--dry-run"],
    "post_next": ["autopost", "--yes"],
    "schedule_ahead": ["ahead", "--yes"],
    "scoreboard": ["autopost", "--scoreboard"],
    "connect_youtube": ["publish-youtube", "--login"],
    "check_instagram": ["publish-instagram", "--refresh-token"],
    "doctor": ["doctor"],
}


def problem(name: str, args: list[str], lines: list[str]):
    """Append one problem to posts/_problems.log (and the panel's Problems box)."""
    import time
    rec = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "job": name, "command": "python -m clipper " + " ".join(args),
           "output": [l for l in lines if l.strip()]}
    try:
        with PROBLEMS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def problems(n: int = 30) -> list[dict]:
    try:
        return [json.loads(l) for l in PROBLEMS.read_text(encoding="utf-8").splitlines() if l.strip()][-n:][::-1]
    except (OSError, ValueError):
        return []


class Lane:
    """A queue of commands that run one after another. Two lanes (making / posting) run side by side,
    so posting never waits for a long clip-making run. Pressing the same button twice queues it once."""

    def __init__(self, tag: str, log: deque):
        self.tag, self.log, self.lock = tag, log, threading.Lock()
        self.proc, self.name, self.current, self.pending = None, "", None, deque()
        threading.Thread(target=self._worker, daemon=True).start()

    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, name: str, args: list[str]) -> str | None:
        with self.lock:
            if args == self.current or any(args == a for _, a in self.pending):
                return f"'{name}' is already queued"
            self.pending.append((name, args))
        return None

    def _worker(self):
        import time
        while True:
            with self.lock:
                job = self.pending.popleft() if self.pending else None
            if job is None:
                time.sleep(0.5)
                continue
            name, args = job
            self.name, self.current = name, args
            self.log.append(f"[{self.tag}] > {name}: python -m clipper {' '.join(args)}")
            envv = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
            try:
                self.proc = subprocess.Popen([sys.executable, "-m", "clipper", *args], cwd=ROOT, env=envv, text=True,
                                             encoding="utf-8", errors="replace", stdout=subprocess.PIPE,
                                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
                lines = []
                for line in self.proc.stdout:
                    lines.append(line.rstrip())
                    self.log.append(f"[{self.tag}] {line.rstrip()}")
                code = self.proc.wait()
                bad = [l for l in lines if "FAILED" in l or "Traceback" in l or "error:" in l.lower()]
                if code != 0 or bad:
                    problem(name, args, lines[-40:])
                self.log.append(f"[{self.tag}] [{name}: {'done' if code == 0 else 'error, see above'}]")
            except OSError as e:
                self.log.append(f"[{self.tag}] [{name}: could not start: {e}]")
                problem(name, args, [f"could not start: {e}"])
            self.current = None

    def stop(self):
        with self.lock:
            dropped = len(self.pending)
            self.pending.clear()
        if self.running():
            self.proc.terminate()
        self.log.append(f"[{self.tag}] [stopped; {dropped} queued job(s) cleared]")

    def status(self) -> dict:
        return {"running": self.name if self.current else "", "queued": [n for n, _ in self.pending]}


class Jobs:
    POSTING = {"post_next", "schedule_ahead", "post_clip", "scoreboard", "connect_youtube", "check_instagram"}

    def __init__(self):
        self.log = deque(maxlen=2000)
        self.make, self.post = Lane("make", self.log), Lane("post", self.log)
        self.name = ""

    def lane(self, action: str) -> Lane:
        return self.post if action in self.POSTING else self.make

    def note(self, text: str):
        self.log.append(text)

    def stop(self):
        self.make.stop()
        self.post.stop()

    def running(self) -> bool:
        return bool(self.make.current or self.post.current)


JOB = Jobs()


def _approval_lock() -> dict:
    """You approve every clip until the nudity model exists AND you've marked it trusted
    (data/models/nsfw.trusted). Tested 28 Nov: it caught 1 of 2 real nudity clips, so it is not trusted yet."""
    from .nsfw import MODEL
    ok = MODEL.exists() and (MODEL.parent / "nsfw.trusted").exists()
    return {} if ok else {"require_approval": True, "approval_locked": True}


def settings() -> dict:
    try:
        return {**DEFAULTS, **read_json(SETTINGS)}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def lint_title(title: str, streamer: str) -> list[str]:
    """Quick checks borrowed from title linters: length, shouting, saying who it is."""
    out = []
    if len(title) > 100:
        out.append("over 100 characters: YouTube will refuse it")
    elif len(title) > 70:
        out.append("long: may be cut off on phones")
    if sum(1 for w in title.split() if len(w) > 2 and w.isupper()) > 3:
        out.append("too many CAPS words")
    if streamer and streamer.split()[0].lower() not in title.lower():
        out.append("doesn't name the streamer")
    return out


def _nsfw_fail(folder: Path, platform: str) -> str:
    """The failed nudity check of this clip's latest render ('' if it passed or wasn't run)."""
    try:
        rep = read_json(folder / f"{platform}.qa.json")
    except (OSError, ValueError):
        return ""
    return next((c.get("detail") or "failed" for c in rep.get("checks", [])
                 if str(c.get("check", "")).startswith("no nudity") and not c.get("ok")), "")


def nudity_override(day: str, folder: str) -> str:
    """Your click: this clip may post even though the nudity model flagged it. Logged in posts/_overrides.log."""
    import time
    d = (POSTS / day / folder).resolve()
    if POSTS.resolve() not in d.parents or not (d / "post.json").exists():
        return "clip not found"
    rec = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "clip": f"{day}/{folder}",
           "flag": {p: _nsfw_fail(d, p) for p in ("youtube", "instagram")}}
    write_json(d / "nudity_override.json", rec)
    with (POSTS / "_overrides.log").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return "Nudity check overridden for this clip (logged). It still needs Approve."


def clips(days: int = 14) -> list[dict]:
    out = []
    for qf in sorted(POSTS.glob("*/queue.csv"), reverse=True)[:days]:
        rows = list(csv.DictReader(qf.open(encoding="utf-8")))
        by_folder: dict[str, dict] = {}
        for r in rows:
            folder = Path(r["folder"])
            try:
                post = read_json(folder / "post.json")
            except (OSError, ValueError):
                continue
            c = by_folder.setdefault(folder.name, {
                "day": qf.parent.name, "folder": folder.name, "streamer": post.get("streamer") or "",
                "hook": post.get("hook") or "", "style": post.get("style") or "",
                "age": post.get("age") or ("old" if post.get("source_kind") == "archive" else "new"), "harmony": (post.get("harmony") or {}).get("score"),
                "platforms": {}})
            meta = (post.get("files") or {}).get(r["platform"], {})
            text = meta.get("title") if r["platform"] == "youtube" else meta.get("caption")
            c["platforms"][r["platform"]] = {
                "status": r["status"], "qa": _qa_ok(r), "url": r.get("posted_url", ""), "at": r.get("posted_at", ""),
                "error": r.get("error", ""), "views": r.get("views_48h", ""), "text": text or "",
                "video": str((folder / r["video"]).relative_to(POSTS)) if (folder / r["video"]).exists() else "",
                "v": int((folder / r["video"]).stat().st_mtime) if (folder / r["video"]).exists() else 0,
                "nsfw": _nsfw_fail(folder, r["platform"]), "override": (folder / "nudity_override.json").exists(),
                "warnings": (lint_title(text or "", c["streamer"]) if r["platform"] == "youtube" else [])
                            + list(meta.get("warnings") or [])}
        out += by_folder.values()
    return out


def state() -> dict:
    from .common import load_env
    from .llm import describe
    load_env()  # keys added to .env while the panel is open show up without a restart
    from .publish_youtube import TOKEN as YT_TOKEN
    last = sorted(POSTS.glob("*/run.json"))
    cl = clips()
    waiting = {}  # (folder, platform) -> "queued" / "sending"

    def mark(args, label):
        if args and "--only" in args:
            f = args[args.index("--only") + 1]
            plats = [args[args.index("--platform") + 1]] if "--platform" in args else ["youtube", "instagram"]
            for pl in plats:
                waiting.setdefault((f, pl), label)
    rendering = set()  # (folder, platform) being re-rendered or waiting to be

    def mark_render(args):
        if args and args[0] == "render" and "--edl" in args and "--platform" in args:
            rendering.add((Path(args[args.index("--edl") + 1]).parent.name, args[args.index("--platform") + 1]))
    mark_render(JOB.make.current)
    for _, a in list(JOB.make.pending):
        mark_render(a)
    mark(JOB.post.current, "sending")
    for _, a in list(JOB.post.pending):
        mark(a, "queued")
    for c in cl:
        for pl, x in c["platforms"].items():
            x["rendering"] = (c["folder"], pl) in rendering
            w = waiting.get((c["folder"], pl))
            if w and x["status"] not in ("published",):
                x["status"] = "posting" if w == "sending" or x["status"] == "posting" else "queued"
    return {"settings": {**settings(), **_approval_lock()}, "clips": cl, "problems": problems(), "version": VERSION,
            "connected": {"youtube": YT_TOKEN.exists() and bool(env("YT_CLIENT_ID")),
                          "youtube_keys": bool(env("YT_CLIENT_ID") and env("YT_CLIENT_SECRET")),
                          "instagram": bool(env("IG_USER_ID") and env("IG_ACCESS_TOKEN")), "ai": describe(),
                          "ig": _ig_status(), "yt_pause": _yt_pause()},
            "last_run": read_json(last[-1]) if last else None, "calendar": _calendar(),
            "job": {"make": JOB.make.status(), "post": JOB.post.status(), "running": JOB.running(),
                    "log": list(JOB.log)[-400:]}}


def _calendar() -> list[dict]:
    try:
        from .schedule import calendar
        return calendar()
    except Exception:  # noqa: BLE001 - the panel must load even if the plan can't be worked out
        return []


def post_gap_error(platform: str) -> str | None:
    """Post now is blocked when this account went public under min_post_gap_min (60) minutes ago."""
    from .schedule import minutes_since_post
    need = float(settings().get("min_post_gap_min", 60) or 60)
    for p in (["youtube", "instagram"] if platform in (None, "", "all") else [platform]):
        try:
            m = minutes_since_post(p)
        except Exception:  # noqa: BLE001
            m = None
        if m is not None and m < need:
            return (f"{p.capitalize()} posted {m:.0f} min ago. Wait {need - m:.0f} min (at least "
                    f"{need:.0f} min between posts on one account, so posts don't bunch up).")
    return None


def _qa_ok(row: dict) -> bool:
    try:
        from .autopost import qa_ok
        return qa_ok(row)
    except Exception:  # never let this break the panel
        return row.get("qa_passed") == "True"


def _yt_pause() -> dict | None:
    try:
        from .publish_youtube import paused
        return paused()
    except Exception:  # never let this break the panel
        return None


def _ig_status() -> dict:
    try:
        from .publish_instagram import status
        return status()
    except Exception as e:  # never let this break the panel
        return {"state": "unknown", "msg": str(e)[:120]}


def set_clip(day: str, folder: str, platform: str, status: str | None, text: str | None, reason: str | None = None) -> str:
    from .autopost import update_row
    qf = POSTS / day / "queue.csv"
    rows = list(csv.DictReader(qf.open(encoding="utf-8")))
    hit = [r for r in rows if Path(r["folder"]).name == folder and (platform == "all" or r["platform"] == platform)]
    if not hit:
        return "clip not found"
    for r in hit:
        if status:
            update_row(qf, r["folder"], r["platform"], {"status": status},
                       only_if=("ready", "approved", "skipped", "failed"))  # never touch posted / posting rows
            if status in ("approved", "skipped"):
                try:  # learn from your decisions (data/review_log.jsonl)
                    from .feedback import log
                    log(Path(r["folder"]), r["platform"], status, reason)
                except Exception:  # noqa: BLE001
                    pass
        if text is not None:
            pj = Path(r["folder"]) / "post.json"
            post = read_json(pj)
            key = "title" if r["platform"] == "youtube" else "caption"
            post["files"][r["platform"]][key] = text.strip()[:100] if key == "title" else text.strip()
            write_json(pj, post)
            if r["platform"] == "youtube" and r["status"] == "scheduled" and r.get("post_id"):
                try:  # already uploaded for later: change the title on YouTube too
                    from .publish_youtube import update_title
                    update_title(r["post_id"], text.strip())
                    return "saved, and the scheduled YouTube title is updated"
                except Exception as e:  # noqa: BLE001
                    return f"saved here, but YouTube refused the new title: {e}"
    return "saved"


def captions_get(day: str, folder: str, platform: str) -> dict:
    d = POSTS / day / folder
    edl = read_json(d / f"edl_{platform}.json")
    side = d / f"{platform}.captions.json"
    items = read_json(side) if side.exists() else None
    return {"hook": edl.get("hook_text") or "", "items": items, "edited": (edl.get("captions") or {}).get("mode") == "list"}


def captions_save(day: str, folder: str, platform: str, hook: str, items: list | None) -> list[str]:
    """Write the edited text into the clip's EDL and return the render command that rebuilds the video."""
    d = POSTS / day / folder
    ep = d / f"edl_{platform}.json"
    edl = read_json(ep)
    if not (d / f"{platform}.mp4.bak").exists() and (d / f"{platform}.mp4").exists():
        import shutil
        shutil.copy2(d / f"{platform}.mp4", d / f"{platform}.mp4.bak")  # the original render, kept once
    from .styles import tidy_punct
    old, new = (edl.get("hook_text") or "").strip(), tidy_punct(hook.strip())
    edl["hook_text"] = new
    try:  # the card title and the YouTube title / Instagram first line follow the on-screen text
        post = read_json(d / "post.json")
        olds = {o for o in (old, (post.get("hook") or "").strip()) if o}
        if new and new not in olds:
            post["hook"] = new
            for f in (post.get("files") or {}).values():
                if (f.get("title") or "").strip() in olds:
                    f["title"] = new
                cap = f.get("caption") or ""
                for o in olds:
                    if cap.startswith(o):
                        f["caption"] = new + cap[len(o):]
                        break
            write_json(d / "post.json", post)
    except (OSError, ValueError):
        pass
    if items is not None:
        edl["captions"] = {**(edl.get("captions") or {}), "mode": "list", "items": items}
    write_json(ep, edl)
    return ["render", "--edl", str(ep), "--platform", platform, "--out", str(d / f"{platform}.mp4")]


def schedule(s: dict):
    """Install the daily run + the posting slots (same Windows tasks the commands make)."""
    try:
        from .admin import install_schedule
        from .autopost import install
        JOB.note(install_schedule(s["make_at"]))
        install([f"youtube={s['slots_youtube']}", f"instagram={s['slots_instagram']}"])
        JOB.note(f"posting slots set: YouTube {s['slots_youtube']}, Instagram {s['slots_instagram']}")
    except Exception as e:  # show the reason on the page instead of crashing the panel
        JOB.note(f"schedule failed: {e}")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code: int, body: bytes, ctype: str = "application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode())

    def _authed(self, q: dict) -> bool:
        return self.headers.get("X-Token") == TOKEN or q.get("t", [""])[0] == TOKEN

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/":
            return self._send(200, PAGE.replace("__TOKEN__", TOKEN).encode(), "text/html; charset=utf-8")
        if not self._authed(q):
            return self._json({"error": "forbidden"}, 403)
        if u.path == "/api/state":
            return self._json(state())
        if u.path == "/media":  # a clip video, only from the posts folder
            f = (POSTS / q.get("p", [""])[0]).resolve()
            if POSTS.resolve() not in f.parents or not f.is_file():
                return self._json({"error": "not found"}, 404)
            return self._file(f)
        self._json({"error": "unknown"}, 404)

    def _file(self, f: Path):
        size = f.stat().st_size
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            start, end = int(a or 0), int(b) if b else size - 1
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", "video/mp4" if f.suffix == ".mp4" else "image/jpeg")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with f.open("rb") as fh:
            fh.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = fh.read(min(1 << 20, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(chunk)

    def do_POST(self):
        u = urlparse(self.path)
        if not self._authed({}):
            return self._json({"error": "forbidden"}, 403)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if u.path == "/api/run":
            a = body.get("action")
            if a == "stop":
                JOB.stop()
                return self._json({"ok": True})
            if a == "post_clip":
                gap_err = post_gap_error(body.get("platform"))
                if gap_err:
                    return self._json({"ok": False, "error": gap_err})
                args = ["autopost", "--yes", "--only", body["folder"]] + (["--platform", body["platform"]]
                                                                          if body.get("platform") in ("youtube", "instagram") else [])
                set_clip(body["day"], body["folder"], body.get("platform") or "all", "approved", None)
                err = JOB.post.start(f"post {body['folder']} to {body.get('platform') or 'both'}", args)
            elif a == "post_next":  # same 1-hour gap as Post now: only the platforms that are free
                free = [p for p in ("youtube", "instagram") if not post_gap_error(p)]
                if not free:
                    return self._json({"ok": False, "error": post_gap_error(None)})
                err = JOB.post.start("post next", ACTIONS[a] + (["--platform", free[0]] if len(free) == 1 else []))
            elif a in ACTIONS:
                err = JOB.lane(a).start(a.replace("_", " "), ACTIONS[a])
            else:
                err = "unknown button"
            return self._json({"ok": err is None, "error": err})
        if u.path == "/api/captions":
            try:
                if body.get("save"):
                    args = captions_save(body["day"], body["folder"], body["platform"], body.get("hook", ""),
                                         body.get("items"))
                    err = JOB.make.start(f"re-render {body['folder']} ({body['platform']})", args)
                    return self._json({"ok": err is None, "error": err})
                return self._json(captions_get(body["day"], body["folder"], body["platform"]))
            except (OSError, ValueError, KeyError) as e:
                return self._json({"error": f"can't open this clip's captions: {e}"})
        if u.path == "/api/problems_clear":
            try:
                PROBLEMS.rename(PROBLEMS.with_name(f"_problems_{__import__('time').strftime('%Y%m%d_%H%M%S')}.log"))
            except OSError:
                pass
            return self._json({"ok": True})
        if u.path == "/api/nudity_override":
            return self._json({"msg": nudity_override(body["day"], body["folder"])})
        if u.path == "/api/clip":
            return self._json({"msg": set_clip(body["day"], body["folder"], body["platform"], body.get("status"),
                                               body.get("text"), body.get("reason"))})
        if u.path == "/api/settings":
            s = {**settings(), **{k: body[k] for k in DEFAULTS if k in body}}
            write_json(SETTINGS, s)
            if body.get("install"):
                threading.Thread(target=schedule, args=(s,), daemon=True).start()
            return self._json({"ok": True})
        self._json({"error": "unknown"}, 404)


def shortcuts():
    """A double-click launcher in the project folder and on the Desktop (Windows)."""
    if os.name != "nt":
        return
    bat = f'@echo off\r\ncd /d "{ROOT}"\r\n"{sys.executable}" -m clipper app\r\n'
    for d in (ROOT, Path.home() / "Desktop", Path.home() / "OneDrive" / "Desktop"):
        f = d / "Clipper Army.bat"
        if d.is_dir() and not f.exists():
            try:
                f.write_text(bat, encoding="utf-8")
                print(f"  shortcut: {f}")
            except OSError:
                pass


def add_args(p) -> None:
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")


def run(args):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    shortcuts()
    for port in range(args.port, args.port + 20):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            if port == args.port:
                print("  ! Another Clipper Army panel is already open (an older black window?).\n"
                      "    Close that window and its browser tab, or you'll be clicking the old version.")
            continue
    url = f"http://127.0.0.1:{srv.server_port}/"
    print(f"\n  Clipper Army control panel: {url}\n  Keep this window open while you use it. Close it to stop the panel.\n")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Clipper Army</title><style>
:root{--bg:#0f1115;--card:#181b22;--line:#2a2f3a;--txt:#e8eaf0;--mut:#9aa3b2;--acc:#3dff5a;--warn:#ffcc33;--bad:#ff5c5c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.4 system-ui,Segoe UI,sans-serif}
header{padding:16px 20px;border-bottom:1px solid var(--line);display:flex;gap:12px;align-items:center;flex-wrap:wrap}
h1{font-size:20px;margin:0 12px 0 0}.chip{padding:4px 10px;border-radius:99px;font-size:13px;border:1px solid var(--line)}
.ok{color:var(--acc);border-color:#2c6b36}.bad{color:var(--bad);border-color:#6b2c2c}
#ytbanner{display:none;background:#3a3014;border:1px solid #6b5a2c;color:#ffe9b0;padding:12px 16px;border-radius:10px;margin:12px 16px 0}#igbanner{display:none;background:#3a1414;border:1px solid var(--bad);color:#ffd6d6;padding:12px 16px;border-radius:10px;margin:12px 16px 0}.no{color:var(--warn);border-color:#6b5a2c}
main{max-width:1100px;margin:auto;padding:16px}section{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:16px}
h2{font-size:16px;margin:0 0 12px}.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
button{background:#232836;color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:10px 14px;font-size:14px;cursor:pointer}
button:hover{border-color:var(--acc)}button.big{background:var(--acc);color:#071;font-weight:700;border:0;font-size:16px;padding:14px 20px}
button.small{padding:6px 10px;font-size:13px}button.red{color:var(--bad)}
pre{background:#0a0c10;border-radius:8px;padding:10px;max-height:260px;overflow:auto;font-size:12px;white-space:pre-wrap;margin:10px 0 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.clip{border:1px solid var(--line);border-radius:10px;padding:10px;background:#12151b}
video{width:100%;max-height:420px;background:#000;border-radius:8px}
textarea{width:100%;background:#0a0c10;color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:6px;font:13px system-ui;resize:vertical}
.mut{color:var(--mut);font-size:13px}.warn{color:var(--warn);font-size:12px}.st{font-weight:700}
.published{color:#3dff5a}.queued{color:#ffd400}.posting{color:#ff9a1f}.failed{color:#ff4d4d}.approved{color:#7fd3ff}button:disabled{opacity:.5;cursor:wait}.skipped{color:var(--mut)}.failed{color:var(--bad)}.approved{color:#7fd3ff}
input[type=text]{background:#0a0c10;color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:8px;width:150px}
a{color:#7fd3ff}.tabs button.on,.tabs2 button.on{border-color:var(--acc)}
.cal{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}.cal .day{border:1px solid var(--line);border-radius:10px;padding:8px}
.cal .ev{border-left:4px solid #7fd3ff;background:#141821;border-radius:6px;padding:6px 8px;margin:6px 0;font-size:13px}.cal .ev.instagram{border-color:#ff4fa3}.cal .ev.fixed{opacity:.6}
</style></head><body>
<header><h1>Clipper Army</h1><span class="mut" id="ver"></span><span id="chips" class="row"></span></header><div id="igbanner"></div><div id="ytbanner"></div><main>
<section><h2>1. Make clips</h2><div class="row">
<button class="big" onclick="run('run_today')">Run today (make + post what's due)</button>
<button onclick="run('make')">Make today's clips only</button>
<button onclick="run('preview')">Preview moments only</button>
<button onclick="run('doctor')">Check setup</button>
<button class="red" onclick="run('stop')">Stop all</button></div>
<div class="mut" id="jobname"></div><pre id="log">Nothing running.</pre></section>
<section><h2>2. Review &amp; post</h2><div class="row">
<button class="big" onclick="run('post_next')">Post next clip now</button>
<button onclick="run('scoreboard')">48-hour scoreboard</button>
<button onclick="run('schedule_ahead')">Upload YouTube backlog (posts by itself, laptop can be off)</button>
<label class="row mut"><input type="checkbox" id="appr" onchange="saveSettings(false)"> Only post clips I approve <span id="apprlock" style="display:none">(locked ON until the nudity check is trusted)</span></label></div>
<p class="mut">Each clip: watch it, fix the title if needed, then Approve (posts at the next slot), Skip (never posts) or Post now.</p>
<div class="row tabs" style="margin-bottom:10px"><button class="small on" onclick="filt('all',this)">All</button><button class="small" onclick="filt('new',this)">New</button><button class="small" onclick="filt('old',this)">Old classics</button></div>
<div class="row tabs2" style="margin-bottom:10px"><button class="small on" onclick="sfilt('todo',this)">To do</button><button class="small" onclick="sfilt('posted',this)">Posted</button><button class="small" onclick="sfilt('every',this)">All</button>
<select id="dayf" onchange="DAY=this.value;applyFilt()" style="width:auto;background:#1b1f27;color:#e8e8e8;border:1px solid #3a4150;border-radius:8px;padding:6px 8px"><option value="">Any date</option></select></div>
<div class="grid" id="clips"></div><p class="mut" id="nofilt" style="display:none">No clips match this filter.</p></section>
<section><h2>Calendar: what posts when</h2>
<p class="mut">Approved clips in posting order (laptop time, posts go out when the laptop is on). Post now takes a clip out and the next one moves up. Grey = YouTube upload already scheduled.</p>
<div class="cal" id="cal"></div></section>
<section><h2>3. Accounts</h2><div class="row">
<button onclick="run('connect_youtube')">Connect YouTube</button>
<button onclick="run('check_instagram')">Check Instagram</button></div>
<p class="mut" id="acct"></p></section>
<section><h2>4. Autopilot schedule</h2><div class="row">
<label>Make clips daily at <input type="text" id="make_at"></label>
<label>YouTube posts at <input type="text" id="slots_youtube"></label>
<label>Instagram posts at <input type="text" id="slots_instagram"></label>
<button class="big" onclick="saveSettings(true)">Save &amp; turn on autopilot</button></div>
<p class="mut">Times are 24-hour on this laptop's clock, comma-separated. The laptop must be on (sleep is OK if it wakes) at those times.</p></section>
<section><h2>5. Problems <span class="mut" id="pcount"></span></h2>
<p class="mut">Every error lands here and in <b>posts\_problems.log</b>. Tell Claude "check problems" and it reads that file and fixes the cause.</p>
<div class="row"><button onclick="copyProblems()">Copy problems</button><button onclick="clearProblems()">Mark all as fixed</button></div>
<div id="problems"></div></section>
</main><div id="whym" style="display:none;position:fixed;inset:0;background:#000a;z-index:9">
<div style="max-width:520px;margin:60px auto;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px">
<h2>Why skip this one? <span class="mut">(optional, it teaches the app)</span></h2><div class="row" id="whyr"></div>
<textarea id="whyt" rows="2" placeholder="Anything else (optional)"></textarea>
<div class="row" style="margin-top:10px"><button class="big" onclick="skipGo()">Skip it</button><button onclick="document.getElementById('whym').style.display='none';typing=false">Cancel</button></div></div></div>
</main><div id="modal" style="display:none;position:fixed;inset:0;background:#000a;z-index:8;overflow:auto">
<div style="max-width:720px;margin:30px auto;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px">
<h2 id="mtitle">Edit on-screen text</h2>
<label class="mut">Context box (top of the video)</label><textarea id="mhook" rows="2"></textarea>
<p class="mut" id="mnote"></p><div id="mitems"></div>
<div class="row" style="margin-top:12px"><button class="big" onclick="saveCaps()">Save &amp; re-render video</button><button onclick="closeCaps()">Cancel</button></div>
<p class="mut">Re-rendering takes about a minute (watch section 1). Your original video is kept as a .bak copy.</p></div></div>
<script>
const T="__TOKEN__";let S={};let typing=false;let lastClips="";
const api=(p,b)=>fetch(p,{method:b?"POST":"GET",headers:{"X-Token":T,"Content-Type":"application/json"},body:b?JSON.stringify(b):undefined}).then(r=>r.json());
function esc(s){return (s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
async function run(a,extra){const r=await api("/api/run",Object.assign({action:a},extra||{}));if(r.error)toast(r.error);else if(a!=="stop")toast("Added to queue");refresh()}
function toast(t){const d=document.createElement("div");d.textContent=t;d.style.cssText="position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:#232836;border:1px solid #3dff5a;padding:10px 16px;border-radius:10px;z-index:9";document.body.appendChild(d);setTimeout(()=>d.remove(),1800)}

async function saveText(day,folder,platform,id){await api("/api/clip",{day,folder,platform,text:document.getElementById(id).value});typing=false;toast("Text saved");refresh()}
async function saveSettings(install){const b={require_approval:document.getElementById("appr").checked,install};
 for(const k of ["make_at","slots_youtube","slots_instagram"])b[k]=document.getElementById(k).value.trim();
 await api("/api/settings",b);if(install)alert("Turning on autopilot - watch the log in section 1.");refresh()}
function chips(c){const ch=(ok,t)=>`<span class="chip ${ok?"ok":"no"}">${t}</span>`;
 return ch(c.youtube,"YouTube "+(c.youtube?"connected":"not connected"))+igchip(c)+ch(c.ai!=="off (signals only)","AI: "+c.ai)}
function igchip(c){const g=c.ig||{},s=g.state;
 if(!c.instagram)return `<span class="chip no">Instagram not connected</span>`;
 if(s=="expired")return `<span class="chip bad">Instagram: LOGIN EXPIRED</span>`;
 if(s=="soon")return `<span class="chip no">Instagram: expires in ${Math.round(g.days)} days</span>`;
 if(s=="unchecked")return `<span class="chip no">Instagram: press Check Instagram</span>`;
 return `<span class="chip ok">Instagram connected${g.days?" ("+g.days+" days left)":g.kind?" (no expiry)":""}</span>`}
function igbanner(c){const g=c.ig||{},b=document.getElementById("igbanner");const on=g.state=="expired"||g.state=="soon";
 b.style.display=on?"block":"none";if(on&&b.textContent!==g.msg)b.textContent=(g.state=="expired"?"🔴 Instagram posting STOPPED. ":"🟡 ")+g.msg}
function ytbanner(c){const p=c.yt_pause,b=document.getElementById("ytbanner");b.style.display=p?"block":"none";
 if(p&&b.textContent!=="🟡 "+p.msg)b.textContent="🟡 "+p.msg}
function rid(c,p){return (c.folder+p).replace(/\W/g,"")}
function cid(c){return c.folder.replace(/\W/g,"")}
function warns(x){return x.warnings.map(w=>`<div class="warn">• ${esc(w)}</div>`).join("")}
function vsrc(c){const x=c.platforms.youtube||c.platforms.instagram||{};return x.video?`/media?t=${T}&p=${encodeURIComponent(x.video)}&v=${x.v||0}`:""}
const LABEL={ready:"ready to post",approved:"approved - posts at next slot",skipped:"skipped - will not post",
 queued:"🟡 in queue",scheduled:"🕒 scheduled",posting:"🟠 posting now...",published:"🟢 PUBLISHED",failed:"🔴 error - will retry"};
function rowState(c,p,x){const id=rid(c,p);
 if(x.rendering)return [`<span class="st posting">${p}: re-rendering with your new text... (updates by itself)</span>`,""];
 let h=`<span class="st ${x.status}">${p}: ${LABEL[x.status]||x.status}</span>${x.qa?"":" <span class='warn'>failed quality check, won't post</span>"}`;
 if(x.url)h+=` · <a href="${esc(x.url.split(" ")[0])}" target="_blank">open</a>`;
 if(x.views)h+=` · ${esc(x.views)} views at 48h`;
 if(x.error&&x.status=="failed")h+=`<div class="warn">${esc(x.error)}</div>`;
 if(x.nsfw)h+=x.override?`<div class="mut">Nudity check overridden by you (logged). It posts only after Approve.</div>`:
  `<div class="warn">Nudity check FAILED: ${esc(x.nsfw)}. Default: Skip. <button class="small red" onclick="overrideNsfw(this,'${c.day}','${c.folder}')">Override nudity check</button></div>`;
 if(x.status=="scheduled"&&x.at)h+=` · goes public ${esc(new Date(x.at).toLocaleString([], {weekday:"short",hour:"2-digit",minute:"2-digit"}))}`;
 const can=!["published","posting","queued","scheduled"].includes(x.status);
 const b=`<div class="row" style="margin-top:4px"><button class="small" onclick="saveText('${c.day}','${c.folder}','${p}','${id}')">Save text</button>`+
  (can?`<button class="small" onclick="editCaps('${c.day}','${c.folder}','${p}')">Edit on-screen text</button>`:"")+
  (can?`<button class="small" onclick="act(this,'${c.day}','${c.folder}','${p}','approved')">Approve</button>
  <button class="small" onclick="skipWhy('${c.day}','${c.folder}','${p}')">Skip</button>
  <button class="small" onclick="postNow(this,'${c.day}','${c.folder}','${p}')">Post now</button>`:"")+`</div>`;
 return [h,b]}
function clipCard(c){let h=`<div class="clip" data-age="${c.age}" id="card-${c.folder.replace(/\W/g,"")}"><div class="mut"><b style="color:${c.age=="old"?"#c9a0ff":"#3dff5a"}">${c.age=="old"?"OLD CLASSIC":"NEW"}</b> · ${esc(c.day)} · ${esc(c.style)}${c.harmony!=null?" · action score "+c.harmony:""}</div><b id="ttl-${cid(c)}">${esc(c.hook||c.folder)}</b>`;
 const v=vsrc(c);if(v)h+=`<video id="vid-${cid(c)}" controls preload="none" src="${v}"></video>`;
 for(const [p,x] of Object.entries(c.platforms)){const id=rid(c,p);const [st,bt]=rowState(c,p,x);
  h+=`<div style="margin-top:8px"><div id="st-${id}">${st}</div>
  <textarea id="${id}" rows="${p=="youtube"?2:3}" onfocus="typing=true" onblur="setTimeout(()=>typing=false,300)">${esc(x.text)}</textarea>
  <div id="wr-${id}">${warns(x)}</div><div id="bt-${id}">${bt}</div></div>`}
 return h+"</div>"}
function patchClips(cl){for(const c of cl){
  const t=document.getElementById("ttl-"+cid(c));if(t&&t.textContent!==(c.hook||c.folder))t.textContent=c.hook||c.folder;
  const vd=document.getElementById("vid-"+cid(c)),ns=vsrc(c);
  const xr=(c.platforms.youtube||c.platforms.instagram||{}).rendering;
  if(vd&&ns&&!xr&&vd.getAttribute("src")!==ns&&vd.paused){vd.setAttribute("src",ns);vd.load();toast("Video updated: "+(c.hook||c.folder).slice(0,40))}}
 for(const c of cl)for(const [p,x] of Object.entries(c.platforms)){const id=rid(c,p);const [st,bt]=rowState(c,p,x);
  const w=document.getElementById("wr-"+id);if(w&&w.innerHTML!==warns(x))w.innerHTML=warns(x);
  const a=document.getElementById("st-"+id),b=document.getElementById("bt-"+id);if(a&&a.innerHTML!==st)a.innerHTML=st;if(b&&b.innerHTML!==bt)b.innerHTML=bt;
  const t=document.getElementById(id);if(t&&document.activeElement!==t&&t.value!==x.text)t.value=x.text}}
function busy(btn,txt){const row=btn.parentElement;row.querySelectorAll("button").forEach(b=>b.disabled=true);btn.textContent=txt}
async function overrideNsfw(btn,day,folder){if(!confirm("Override the nudity check for this clip? Only do this if you checked the video yourself and it has no nudity. It will still need Approve."))return;
 busy(btn,"Saving...");const r=await api("/api/nudity_override",{day,folder});toast(r.msg||"Done");refresh()}
async function act(btn,day,folder,platform,status){busy(btn,status=="skipped"?"Skipping...":"Approving...");await api("/api/clip",{day,folder,platform,status});toast(status=="skipped"?"Skipped - it will not post":"Approved");refresh()}
const WHY=["boring / no payoff","too short","too long","bad caption / hook","bad framing","audio bad","nudity / unsafe","already posted / repost","wrong streamer"];let SK=null,WR="";
function skipWhy(day,folder,platform){SK={day,folder,platform};WR="";typing=true;document.getElementById("whyt").value="";
 document.getElementById("whyr").innerHTML=WHY.map(w=>`<button class="small" onclick="WR=this.textContent;document.querySelectorAll('#whyr button').forEach(b=>b.classList.remove('on'));this.classList.add('on')">${w}</button>`).join("");
 document.getElementById("whym").style.display="block"}
async function skipGo(){const t=document.getElementById("whyt").value.trim(),reason=[WR,t].filter(Boolean).join(": ");
 document.getElementById("whym").style.display="none";typing=false;await api("/api/clip",Object.assign({status:"skipped",reason},SK));toast("Skipped - it will not post");refresh()}
async function postNow(btn,day,folder,platform){busy(btn,"Queued...");const r=await api("/api/run",{action:"post_clip",day,folder,platform});toast(r.error||"Added to posting queue");refresh()}
var refresh=async function(){S=await api("/api/state");document.getElementById("chips").innerHTML=chips(S.connected);igbanner(S.connected);ytbanner(S.connected);
 const j=S.job;const q=(l,t)=>(l.running?t+": running "+l.running:"")+(l.queued.length?" (next: "+l.queued.join(", ")+")":"");
 document.getElementById("jobname").textContent=[q(j.make,"Making"),q(j.post,"Posting")].filter(x=>x).join("  |  ")||"Idle";
 const lg=document.getElementById("log");const atEnd=lg.scrollTop+lg.clientHeight>=lg.scrollHeight-20;
 lg.textContent=j.log.length?j.log.join("\n"):"Nothing running.";if(atEnd)lg.scrollTop=lg.scrollHeight;
 const playing=[...document.querySelectorAll("video")].some(v=>!v.paused);const keys=S.clips.map(c=>c.folder).join("|");
 if(keys!==lastClips&&!playing&&!typing){lastClips=keys;document.getElementById("clips").innerHTML=S.clips.length?S.clips.map(clipCard).join(""):"<p class='mut'>No clips yet. Press Make today's clips.</p>"}
 else patchClips(S.clips);
 if(!typing){
  for(const k of ["make_at","slots_youtube","slots_instagram"]){const e=document.getElementById(k);if(document.activeElement!==e)e.value=S.settings[k]}
  document.getElementById("appr").checked=!!S.settings.require_approval;document.getElementById("appr").disabled=!!S.settings.approval_locked;document.getElementById("apprlock").style.display=S.settings.approval_locked?"":"none"}
 const c=S.connected;document.getElementById("acct").textContent=(c.youtube_keys?"":"YouTube: add YT_CLIENT_ID and YT_CLIENT_SECRET to .env first, then press Connect YouTube. ")+
  (c.instagram?"":"Instagram: add IG_USER_ID and IG_ACCESS_TOKEN to .env (we'll do this together).")}
let AGE="all",STAT="todo",DAY="";function filt(a,b){AGE=a;document.querySelectorAll(".tabs button").forEach(x=>x.classList.remove("on"));b.classList.add("on");applyFilt()}
function sfilt(a,b){STAT=a;document.querySelectorAll(".tabs2 button").forEach(x=>x.classList.remove("on"));b.classList.add("on");applyFilt()}
function posted(c){const ps=Object.values(c.platforms);return ps.length>0&&ps.every(x=>["published","scheduled","skipped"].includes(x.status))&&ps.some(x=>x.status!="skipped")}
function dayOpts(){const e=document.getElementById("dayf");if(!e||!S||!S.clips)return;const ds=[...new Set(S.clips.map(c=>c.day.slice(0,10)))].sort().reverse();
 const want=["<option value=''>Any date</option>"].concat(ds.map(d=>`<option value="${d}">${d} (${S.clips.filter(c=>c.day.slice(0,10)==d).length})</option>`)).join("");
 if(e.dataset.k!==want){e.dataset.k=want;e.innerHTML=want;e.value=ds.includes(DAY)?DAY:"";DAY=e.value}}
function applyFilt(){dayOpts();let shown=0;const by={};(S&&S.clips||[]).forEach(c=>by["card-"+c.folder.replace(/\W/g,"")]=c);
 document.querySelectorAll("#clips .clip").forEach(el=>{const c=by[el.id];const ok=c&&(AGE=="all"||c.age==AGE)&&(!DAY||c.day.slice(0,10)==DAY)&&
  (STAT=="every"||(STAT=="posted")==posted(c));el.style.display=ok?"":"none";if(ok)shown++});
 const n=document.getElementById("nofilt");if(n)n.style.display=(S&&S.clips&&S.clips.length&&!shown)?"":"none"}
let CAP=null;
async function editCaps(day,folder,platform){const r=await api("/api/captions",{day,folder,platform});if(r.error){toast(r.error);return}
 CAP={day,folder,platform,items:r.items};typing=true;document.getElementById("mtitle").textContent="Edit on-screen text - "+platform;
 document.getElementById("mhook").value=r.hook;
 document.getElementById("mnote").textContent=r.items?"Captions (one box per caption, times in seconds). Clear a box to remove that caption.":
  "This clip was made before caption editing existed. Save once (it re-renders and records its captions), then open this again to edit them.";
 document.getElementById("mitems").innerHTML=(r.items||[]).map((e,i)=>`<div class="row" style="margin:4px 0"><span class="mut" style="width:90px">${(+e.start).toFixed(1)}-${(+e.end).toFixed(1)}s</span><input type="text" id="ci${i}" style="flex:1;width:auto" value="${esc(e.text)}"></div>`).join("");
 document.getElementById("modal").style.display="block"}
function closeCaps(){document.getElementById("modal").style.display="none";typing=false}
async function saveCaps(){const items=CAP.items?CAP.items.map((e,i)=>Object.assign({},e,{text:document.getElementById("ci"+i).value.trim()})):null;
 const r=await api("/api/captions",{save:1,day:CAP.day,folder:CAP.folder,platform:CAP.platform,hook:document.getElementById("mhook").value,items});
 closeCaps();toast(r.error||"Saved - re-rendering the video now");refresh()}
function renderProblems(){const P=S.problems||[];document.getElementById("pcount").textContent=P.length?"("+P.length+")":"(none)";
 document.getElementById("problems").innerHTML=P.map(p=>`<div class="clip" style="border-color:#ff4d4d;margin-top:8px"><b class="failed">🔴 ${esc(p.job)}</b> <span class="mut">${esc(p.time)}</span><pre>${esc(p.output.slice(-12).join("\n"))}</pre></div>`).join("")}
function copyProblems(){navigator.clipboard.writeText(JSON.stringify(S.problems||[],null,1)).then(()=>toast("Copied - paste it to Claude"))}
async function clearProblems(){await api("/api/problems_clear",{});toast("Cleared (old ones kept in a backup file)");refresh()}
const _r=refresh;refresh=async function(){await _r();applyFilt();document.getElementById("ver").textContent=S.version||"";renderProblems();renderCal()};
function renderCal(){const E=S.calendar||[],el=document.getElementById("cal");if(!E.length){el.innerHTML='<p class="mut">Nothing approved in the queue.</p>';return}
 const by={};E.forEach(e=>{(by[e.at.slice(0,10)]=by[e.at.slice(0,10)]||[]).push(e)});
 el.innerHTML=Object.keys(by).map(d=>`<div class="day"><b>${new Date(d+"T00:00").toLocaleDateString([], {weekday:"short",day:"numeric",month:"short"})}</b>`+
 by[d].map(e=>`<div class="ev ${e.platform}${e.fixed?" fixed":""}"><b>${e.at.slice(11,16)}</b> ${e.platform=="youtube"?"YouTube":"Instagram"} &middot; ${esc(e.streamer)}<br>${esc(e.hook).slice(0,70)}`+
 (e.fixed?"":`<br><button class="small" onclick="postNow(this,'${e.day}','${e.folder}','${e.platform}')">Post now</button>`)+`</div>`).join("")+`</div>`).join("")}
refresh();setInterval(refresh,3000);
</script></body></html>"""
