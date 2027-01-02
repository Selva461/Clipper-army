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
import shutil
import subprocess
import sys
import threading
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .common import DATA_DIR, ROOT, ClipperError, env, read_json, write_json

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


class _Log(deque):
    """The panel's run log: every line starts with the laptop's local date and time (IST)."""

    def append(self, text: str) -> None:
        import time
        super().append(f"{time.strftime('%d %b %H:%M:%S')} {text}")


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
        self.log = _Log(maxlen=2000)
        self.make, self.post = Lane("make", self.log), Lane("post", self.log)
        self.edit = Lane("edit", self.log)  # caption/hook re-renders: never wait behind a 30-min clip run
        self.name = ""

    def lane(self, action: str) -> Lane:
        return self.post if action in self.POSTING else self.make

    def note(self, text: str):
        self.log.append(text)

    def stop(self):
        self.make.stop()
        self.post.stop()
        self.edit.stop()

    def running(self) -> bool:
        return bool(self.make.current or self.post.current or self.edit.current)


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


def originality(folder: Path, platform: str, post: dict) -> str | None:
    """YouTube (1 Oct 2026) cuts reach for re-uploads: a clip needs YOUR voice take, or a text layer that adds
    context plus a creative edit (zoom / reframe / replay cutaway). Warns at approval when it has neither."""
    if post.get("voice_take"):
        return None
    try:
        segs = read_json(folder / f"edl_{platform}.json").get("segments") or []
    except (OSError, ValueError, AttributeError):
        segs = []
    edit = any(float(sg.get("zoom") or 1) > 1.0 or sg.get("replay") or sg.get("layout") == "fill" for sg in segs)
    if (post.get("hook") or "").strip() and edit:
        return None
    return ("Originality: no voice take" + ("" if edit else " and no zoom/reframe/replay") +
            ". Record a take before approving, or YouTube may treat it as a re-upload.")


def broadcast(folder: Path, post: dict) -> str | None:
    """Copyright: a re-streamed TV sports broadcast (league footage gets Content ID claims). Warns at approval."""
    from .safety import tv_broadcast
    speech = ""
    for f in folder.glob("*.transcript.json"):
        try:
            speech += " " + " ".join(w.get("text", "") for w in read_json(f).get("words") or [])
        except (OSError, ValueError, AttributeError):
            pass
    why = tv_broadcast(" | ".join([post.get("hook") or ""] + list(post.get("crowd_titles") or [])), speech)
    return f"Copyright: {why}. Likely claimed; skip it unless the footage is the streamer's own." if why else None


def stale_video(folder: Path, platform: str, streamer: str = "") -> str:
    """Why this platform's video shows text that is out of date or breaks the text rules (it needs
    'Edit on-screen text' -> Save to re-render), else "". Avles 1 Dec: a badge, so old text never posts unseen."""
    import re
    from .hooks import tidy_case
    video, ep = folder / f"{platform}.mp4", folder / f"edl_{platform}.json"
    try:
        edl = read_json(ep)
        if video.exists() and ep.stat().st_mtime > video.stat().st_mtime + 2:
            return "the video is older than its last edit"
    except (OSError, ValueError):
        return ""
    hook, angle = (edl.get("hook_text") or "").strip(), edl.get("angle_text") or ""
    if re.search(r"pause the exact second|most rewatched", hook, re.I):
        return "the hook on the video is an old stock line"
    if re.search(r"most-clipped|clipped this|\d+ people|\d[\d.,]*[KM]? (views|likes)", hook + " " + angle, re.I):
        return "the video shows a count or the old 'most-clipped' banner"
    if hook and tidy_case(hook, [streamer]) != hook:
        return "the hook on the video has wrong capitals"
    return ""


def clips(days: int = 14) -> list[dict]:
    out = []
    from .autopost import _queues
    for qf in _queues(days):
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
                "voice": bool(post.get("voice_take")), "cut_shared": post.get("cut_shared") or "",
                "platforms": {}})
            meta = (post.get("files") or {}).get(r["platform"], {})
            text = meta.get("title") if r["platform"] == "youtube" else meta.get("caption")
            c["platforms"][r["platform"]] = {
                "status": r["status"], "qa": _qa_ok(r), "url": r.get("posted_url", ""), "at": r.get("posted_at", ""),
                "error": r.get("error", ""), "views": r.get("views_48h", ""), "text": text or "",
                "desc": meta.get("description") or "" if r["platform"] == "youtube" else "",
                "video": str((folder / r["video"]).relative_to(POSTS)) if (folder / r["video"]).exists() else "",
                "v": int((folder / r["video"]).stat().st_mtime) if (folder / r["video"]).exists() else 0,
                "nsfw": _nsfw_fail(folder, r["platform"]), "override": (folder / "nudity_override.json").exists(),
                "stale": stale_video(folder, r["platform"], c["streamer"]) if r["status"] not in ("published", "scheduled", "skipped") else "",
                "warnings": (lint_title(text or "", c["streamer"]) if r["platform"] == "youtube" else [])
                            + list(meta.get("warnings") or [])
                            + [w for w in [originality(folder, r["platform"], post), broadcast(folder, post)] if w]}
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
    for lane in (JOB.make, JOB.edit):
        mark_render(lane.current)
        for _, a in list(lane.pending):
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
                          "ig": _ig_status(), "yt_pause": _yt_pause(), "storage": _storage()},
            "last_run": read_json(last[-1]) if last else None, "calendar": _calendar(),
            "job": {"make": JOB.make.status(), "post": JOB.post.status(), "edit": JOB.edit.status(),
                    "running": JOB.running(),
                    "log": list(JOB.log)[-400:]}}


def _posting_now() -> set[tuple[str, str]]:
    """(folder, platform) of every Post now that is queued or running ('' platform = both)."""
    lane = JOB.post
    with lane.lock:
        jobs = [a for _, a in lane.pending] + ([lane.current] if lane.current and lane.running() else [])
    out = set()
    for a in jobs:
        if "--only" in a:
            out.add((a[a.index("--only") + 1], a[a.index("--platform") + 1] if "--platform" in a else ""))
    return out


def _calendar() -> list[dict]:
    """The plan, minus clips you pressed Post now on: they leave their slot at once and the rest move up
    (Avles 30 Nov: no manual refresh). YouTube uploads already scheduled keep their time (changing it costs API quota)."""
    try:
        from .schedule import calendar
        return calendar(skip=_posting_now())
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


def _storage() -> dict | None:
    """The last daily size check (data/storage.json), only when it is over the limit."""
    try:
        s = read_json(DATA_DIR / "storage.json")
        return s if s.get("warn") else None
    except (OSError, ValueError, AttributeError):
        return None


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


def mark_posted(day: str, folder: str, platform: str, url: str = "") -> str:
    """You uploaded this clip yourself (YouTube Studio / Meta Business Suite): mark it published so the app
    never posts it again. A YouTube link gives the video id, so the lessons can count its views."""
    import re
    from datetime import datetime, timezone

    from .autopost import update_row
    qf = POSTS / day / "queue.csv"
    row = next((r for r in csv.DictReader(qf.open(encoding="utf-8"))
                if Path(r["folder"]).name == folder and r["platform"] == platform), None)
    if row is None:
        return "clip not found"
    m = re.search(r"(?:shorts/|youtu\.be/|[?&]v=)([\w-]{11})", url) if platform == "youtube" else None
    ok = update_row(qf, row["folder"], platform, {"status": "published", "posted_url": url.strip(),
                                                   "post_id": m.group(1) if m else "", "posted_by": "me",
                                                   "posted_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
                    only_if=("ready", "approved", "failed", "skipped"))
    return f"Marked as posted by you on {platform}: the app won't post it" if ok else \
        "Not changed: the app is already posting or has scheduled/posted this clip"


TAKE_PROMPT = ("You write what a clip channel's host says out loud over the first 3-5 seconds of a stream clip, "
               "in their own voice. Give 3 different lines, at most 12 words each: one opinion, one bit of backstory, "
               "one reaction. Never describe what is on screen. No hashtags, no emojis. "
               'Reply as JSON: {"lines": ["...", "...", "..."]}')


def take_lines(day: str, folder: str) -> dict:
    """3 short lines you could say over the clip's start (Groq). You read one aloud, or skip."""
    from . import llm
    post = read_json(POSTS / day / folder / "post.json")
    ctx = (f"Streamer: {post.get('streamer')}. On-screen hook: {post.get('hook')}. "
           f"Viewer clip titles: {'; '.join(post.get('crowd_titles') or [])}. Quote: {post.get('quote') or ''}")
    if not llm.available():
        return {"lines": [], "error": "no AI key: say your own line"}
    try:
        got = llm.parse_json(llm.ask(TAKE_PROMPT, ctx, max_tokens=300)) or {}
    except Exception as e:  # noqa: BLE001 - the AI is a helper: you can still record your own line
        return {"lines": [], "error": f"AI didn't answer ({str(e)[:80]}): say your own line"}
    return {"lines": [str(x).strip() for x in (got.get("lines") or []) if str(x).strip()][:3]}


def voice_take(day: str, folder: str, audio_b64: str | None) -> str:
    """Mix your recorded take into this clip's videos (stream audio ducks under it). None = remove it.
    The clip without your voice is kept as <video>_novoice.mp4."""
    import base64
    d = POSTS / day / folder
    rows = [r for r in csv.DictReader((d.parent / "queue.csv").open(encoding="utf-8")) if Path(r["folder"]).name == folder]
    busy_rows = [r["platform"] for r in rows if r["status"] in ("posting", "scheduled", "published")]
    if not rows or busy_rows:
        return f"Not changed: already {'/'.join(busy_rows)} posted or scheduled" if busy_rows else "clip not found"
    vids = [d / (r.get("video") or f"{r['platform']}.mp4") for r in rows]
    post = read_json(d / "post.json")
    mixed = post.get("voice_mtimes") or {}  # a video changed since our mix (re-rendered) is the new clean copy
    if audio_b64 is None:
        for v in vids:
            keep = v.with_name(v.stem + "_novoice.mp4")
            if keep.exists() and mixed.get(v.name) == v.stat().st_mtime:
                keep.replace(v)
        mixed = {}
        msg = "Your take is removed"
    else:
        from .media import mix_voice
        raw = d / "voice_take.webm"
        raw.write_bytes(base64.b64decode(audio_b64.split(",")[-1]))
        for v in vids:
            keep = v.with_name(v.stem + "_novoice.mp4")
            if not keep.exists() or mixed.get(v.name) != v.stat().st_mtime:
                shutil.copyfile(v, keep)
            mix_voice(keep, raw, v)
            mixed[v.name] = v.stat().st_mtime
        msg = "Your take is mixed in: the stream audio ducks under your voice"
    post["voice_take"] = audio_b64 is not None
    post["voice_mtimes"] = mixed
    write_json(d / "post.json", post)
    return msg


def use_cut(day: str, folder: str, source: str) -> str:
    """Post ONE platform's cut on both (Avles 30 Nov). source = "instagram" / "youtube", or "own" to go back.
    The other platform's own cut is kept as <video>_own.mp4. YouTube still never gets a cut over 59 s."""
    d = POSTS / day / folder
    rows = {r["platform"]: r for r in csv.DictReader((d.parent / "queue.csv").open(encoding="utf-8"))
            if Path(r["folder"]).name == folder}
    if len(rows) < 2:
        return "This clip has only one platform's cut"
    busy = [p for p, r in rows.items() if r["status"] in ("posting", "scheduled", "published")]
    if busy:
        return f"Not changed: already {'/'.join(busy)} posted or scheduled"
    post = read_json(d / "post.json")
    if post.get("voice_take"):
        return "Remove your take first, pick the cut, then record your take again"
    vid = {p: d / (r.get("video") or f"{p}.mp4") for p, r in rows.items()}

    def qa(v: Path) -> Path:
        return v.with_name(v.stem + ".qa.json")

    def own(v: Path, ext: str = ".mp4") -> Path:
        return v.with_name(v.stem + "_own" + ext)
    if source == "own":
        for v in vid.values():
            if own(v).exists():
                own(v).replace(v)
                if own(v, ".qa.json").exists():
                    own(v, ".qa.json").replace(qa(v))
        post.pop("cut_shared", None)
        write_json(d / "post.json", post)
        return "Each platform has its own cut again"
    if source not in vid:
        return "unknown platform"
    src = own(vid[source]) if own(vid[source]).exists() else vid[source]  # always copy the platform's OWN cut
    src_qa = own(vid[source], ".qa.json") if own(vid[source]).exists() else qa(vid[source])
    if "youtube" in vid and source != "youtube":
        try:
            dur = float(read_json(src_qa).get("duration") or 0)
        except (OSError, ValueError):
            dur = 0.0
        from .common import load_config
        cap = float(load_config("daily.json").get("youtube_max_s", 59) or 0)
        if cap and dur > cap:
            return f"Not changed: that cut is {dur:.0f}s, YouTube's limit here is {cap:.0f}s"
    for p, v in vid.items():
        if p == source:
            continue
        if not own(v).exists():
            shutil.copyfile(v, own(v))
            if qa(v).exists():
                shutil.copyfile(qa(v), own(v, ".qa.json"))
        shutil.copyfile(src, v)
        if src_qa.exists():
            shutil.copyfile(src_qa, qa(v))
    if src != vid[source]:  # the source platform had someone else's cut: give it its own back
        src.replace(vid[source])
        if src_qa.exists() and src_qa != qa(vid[source]):
            src_qa.replace(qa(vid[source]))
    post["cut_shared"] = source
    write_json(d / "post.json", post)
    return f"The {'Instagram' if source == 'instagram' else 'YouTube'} cut is now used on both"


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
                except Exception as e:  # noqa: BLE001
                    print(f"  ! review log not written: {e}")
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
                from .schedule import cfg as schedule_cfg
                # YouTube on schedule-ahead goes out at its 6-9 PM ET slots, never live at a random hour
                plats = ["instagram"] if schedule_cfg().get("schedule_ahead") else ["youtube", "instagram"]
                free = [p for p in plats if not post_gap_error(p)]
                if not free:
                    return self._json({"ok": False, "error": post_gap_error(plats[0] if len(plats) == 1 else None)})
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
                    err = JOB.edit.start(f"re-render {body['folder']} ({body['platform']})", args)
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
        if u.path == "/api/take_lines":
            return self._json(take_lines(body["day"], body["folder"]))
        if u.path == "/api/voice":
            try:
                return self._json({"msg": voice_take(body["day"], body["folder"], body.get("audio"))})
            except (OSError, ValueError, ClipperError) as e:
                return self._json({"msg": f"take not mixed: {str(e)[:200]}"})
        if u.path == "/api/use_cut":
            try:
                return self._json({"msg": use_cut(body["day"], body["folder"], body.get("source") or "")})
            except (OSError, ValueError) as e:
                return self._json({"msg": f"not changed: {str(e)[:200]}"})
        if u.path == "/api/posted":
            return self._json({"msg": mark_posted(body["day"], body["folder"], body["platform"], body.get("url") or "")})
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


def instagram_clock(every_s: int = 60, rest_s: int = 600, rounds: int | None = None, yt_rest_s: int = 7200) -> None:
    """While the panel is open: start the normal Instagram post when one is due (schedule.instagram_due:
    11 PM-1 AM window, 30+ min apart, per_day a night), and upload approved YouTube clips into their free
    6-9 PM ET slots (schedule.youtube_due). Waits rest_s / yt_rest_s after each start, so a failing post
    can't retry every minute."""
    import time
    from .schedule import instagram_due, youtube_due
    last_start, last_yt, last_err, n = 0.0, 0.0, "", 0
    while rounds is None or n < rounds:
        n += 1
        time.sleep(every_s)
        try:
            idle = not JOB.post.current and not JOB.post.pending
            if idle and time.time() - last_start >= rest_s and instagram_due():
                JOB.post.start("Instagram slot", ["autopost", "--yes", "--platform", "instagram"])
                last_start = time.time()
            elif idle and time.time() - last_yt >= yt_rest_s and youtube_due():
                JOB.post.start("schedule YouTube", ACTIONS["schedule_ahead"])
                last_yt = time.time()
            last_err = ""
        except Exception as e:  # noqa: BLE001 - the clock must never stop the panel
            if str(e) != last_err:
                JOB.note(f"Instagram clock: {e}")
            last_err = str(e)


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
    threading.Thread(target=instagram_clock, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/"
    print(f"\n  Clipper Army control panel: {url}\n  Keep this window open while you use it. Close it to stop the panel.\n")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


PAGE = (Path(__file__).parent / "panel.html").read_text(encoding="utf-8")  # the panel page (HTML + JS)
