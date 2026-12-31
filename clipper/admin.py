"""`doctor` (health check), `add-streamer`, and the one-time `setup` wizard that installs the daily schedule."""
from __future__ import annotations

import getpass
import importlib
import json
import os
import platform as pyplatform
import shutil
import subprocess
import sys

from .common import CONFIG_DIR, DATA_DIR, ROOT, ClipperError, env, hidden_task, load_config, load_env, read_json, write_json

KEYS = [  # (name, what for, required?)
    ("YOUTUBE_API_KEY", "YouTube VOD search + Shorts stats (free key)", True),
    ("GEMINI_API_KEY", "FREE AI judge for moments + hooks (aistudio.google.com)", False),
    ("GROQ_API_KEY", "FREE AI judge, backup (console.groq.com)", False),
    ("OPENROUTER_API_KEY", "FREE AI judge, backup (openrouter.ai, :free models only)", False),
    ("ANTHROPIC_API_KEY", "Claude judge (paid, optional)", False),
    ("TWITCH_CLIENT_ID", "Twitch VODs + clips (free app)", False),
    ("TWITCH_CLIENT_SECRET", "Twitch app secret", False),
    ("APIFY_TOKEN", "TikTok/Instagram stats (outliers, learn, track)", False),
    ("YT_CLIENT_ID", "YouTube autopost: OAuth Desktop client (free, Google Cloud)", False),
    ("YT_CLIENT_SECRET", "YouTube autopost: OAuth client secret", False),
    ("IG_USER_ID", "Instagram auto-publish (optional)", False),
    ("IG_ACCESS_TOKEN", "Instagram auto-publish token (optional)", False),
]


# ------------------------------------------------------------------------- doctor
def _has(mod: str) -> bool:
    try:
        importlib.import_module(mod)
        return True
    except ImportError:
        return False


def doctor(verbose: bool = True) -> bool:
    load_env()
    rows = []

    def row(ok, name, hint=""):
        rows.append((ok, name, hint))

    row(sys.version_info >= (3, 10), f"Python {pyplatform.python_version()} (need 3.10+)")
    row(bool(shutil.which("ffmpeg")) and bool(shutil.which("ffprobe")), "ffmpeg + ffprobe on PATH",
        "Windows: winget install Gyan.FFmpeg | macOS: brew install ffmpeg | Linux: apt install ffmpeg")
    row(_has("yt_dlp"), "yt-dlp (downloads)", 'pip install -U "yt-dlp[default]"')
    js = shutil.which("deno") or shutil.which("node")
    row(bool(js), "JS runtime for YouTube downloads (deno or node)",
        "install Deno (recommended by yt-dlp) or Node 20+; with Node set YTDLP_JS_RUNTIMES=node in .env")
    row(_has("numpy") and _has("requests"), "numpy + requests", "pip install -r requirements.txt")
    row(_has("cv2"), "opencv (crop tracking, face framing)", "pip install opencv-python-headless")
    row(_has("faster_whisper"), "faster-whisper (captions, transcripts)", "pip install -r requirements-optional.txt")
    row(_has("PIL"), "Pillow (context boxes with emoji)", "pip install pillow")
    from .llm import available, describe
    row(True, f"AI judge: {describe()}" + ("" if available() else " - optional, add a free GEMINI_API_KEY"), "")
    row(_has("chat_downloader"), "chat-downloader (VOD chat spikes)", "pip install chat-downloader")
    row(_has("curl_cffi"), "curl_cffi (Kick API through Cloudflare)", "pip install curl_cffi")
    for name, why, req in KEYS:
        if name.startswith("IG_") or name == "TWITCH_CLIENT_SECRET":
            continue
        rows.append((bool(env(name)) or not req, f"{name}: {'set' if env(name) else 'not set'} — {why}"
                     + ("" if env(name) or req else " (optional)"), "run `python -m clipper setup`" if not env(name) else ""))
    cfg = load_config("daily.json")
    streamers = load_config("streamers.json")
    row(all(s in streamers for s in cfg["streamers"]), f"daily watchlist: {', '.join(cfg['streamers'])}",
        "add with `python -m clipper add-streamer`")
    free_gb = shutil.disk_usage(ROOT).free / 1e9
    row(free_gb > 5, f"disk free: {free_gb:.0f} GB (VOD audio + clips need a few GB)")
    ok = all(r[0] for r in rows[:5])
    if verbose:
        for good, name, hint in rows:
            print(f"  {'ok ' if good else '!! '} {name}" + (f"\n       -> {hint}" if (not good and hint) else ""))
        print(f"\n  {'Ready.' if ok else 'Fix the !! lines above (the first five are required).'}")
    return ok


# ---------------------------------------------------------------------- streamers
def add_streamer(key: str, *, display: str | None = None, youtube: str | None = None, twitch: str | None = None,
                 kick: str | None = None, aliases: str = "", facecam: str | None = None, verify: bool = False) -> dict:
    path = CONFIG_DIR / "streamers.json"
    data = read_json(path)
    key = key.lower().strip().lstrip("@")
    s = data.get(key, {"display": display or key, "aliases": [key], "channels": {}})
    s.setdefault("channels", {})
    if display:
        s["display"] = display
    for plat, handle in (("youtube", youtube), ("twitch", twitch), ("kick", kick)):
        if handle:
            s["channels"][plat] = handle if plat != "youtube" or handle.startswith("@") else "@" + handle
    s["aliases"] = sorted(set(s.get("aliases", [])) | {a.strip().lower() for a in aliases.split(",") if a.strip()} | {key})
    if facecam:
        x, y, w, h = (float(v) for v in facecam.split(","))
        s["facecam"] = {"x": x, "y": y, "w": w, "h": h}
    if verify:
        from .platforms import stream_source
        for plat, handle in s["channels"].items():
            try:
                if plat == "youtube":
                    stream_source("youtube").api.channel(handle)
                elif plat == "twitch":
                    stream_source("twitch").api.user_id(handle)
                else:
                    stream_source("kick").api.channel(handle)
                print(f"  ok  {plat}: {handle}")
            except ClipperError as e:
                print(f"  !!  {plat}: {handle} — {e}")
    data[key] = s
    write_json(path, data)
    print(f"  saved '{key}' -> {s['channels']}")
    return s


# -------------------------------------------------------------------------- setup
def _ask(prompt: str, default: str = "", secret: bool = False) -> str:
    q = f"  {prompt}" + (f" [{default}]" if default and not secret else "") + ": "
    val = getpass.getpass(q) if secret else input(q)
    return val.strip() or default


def write_env(values: dict) -> None:
    p = ROOT / ".env"
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else \
        (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    done = set()
    for i, line in enumerate(lines):
        k = line.split("=", 1)[0].strip()
        if k in values and values[k]:
            lines[i] = f"{k}={values[k]}"
            done.add(k)
    lines += [f"{k}={v}" for k, v in values.items() if v and k not in done]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def install_schedule(at: str = "07:00", track_args: str = "") -> str:
    py = sys.executable
    logs = DATA_DIR / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        bat = ROOT / "run_daily.bat"
        bat.write_text(f'@echo off\ncd /d "{ROOT}"\n"{py}" -m clipper daily >> "{logs / "daily.log"}" 2>&1\n'
                       + (f'"{py}" -m clipper track {track_args} >> "{logs / "track.log"}" 2>&1\n' if track_args else ""),
                       encoding="utf-8")
        cmd = ["schtasks", "/Create", "/SC", "DAILY", "/ST", at, "/TN", "ClipperArmyDaily", "/TR", '"{}" {}'.format(*hidden_task(bat)), "/F"]
        subprocess.run(cmd, check=True)
        return f"Windows Task Scheduler: 'ClipperArmyDaily' every day at {at} (runs {bat})"
    hh, mm = at.split(":")
    line = (f'{int(mm)} {int(hh)} * * * cd "{ROOT}" && "{py}" -m clipper daily >> "{logs / "daily.log"}" 2>&1'
            + (f' ; "{py}" -m clipper track {track_args} >> "{logs / "track.log"}" 2>&1' if track_args else ""))
    current = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
    kept = "\n".join(x for x in current.splitlines() if "clipper daily" not in x)
    subprocess.run(["crontab", "-"], input=(kept + "\n" + line + "\n").lstrip(), text=True, check=True)
    return f"cron: every day at {at}"


def setup() -> None:
    print("\n  Clipper Army — one-time setup. Press Enter to keep a default; secrets are hidden as you type.\n")
    load_env()
    if not doctor(verbose=True):
        print("\n  Install the missing required pieces above, then run setup again.")
        return
    print("\n  1) API keys (only YOUTUBE_API_KEY is required for the daily autopilot)")
    vals = {}
    for name, why, req in KEYS:
        if env(name):
            print(f"     {name}: already set")
            continue
        vals[name] = _ask(f"{name} — {why}{' (required)' if req else ' (Enter to skip)'}", secret=True)
    if any(vals.values()):
        write_env(vals)
        load_env()
    print("\n  2) Streamers to clip (config/streamers.json)")
    streamers = load_config("streamers.json")
    print("     configured: " + ", ".join(f"{k} {v.get('channels') or {}}" for k, v in streamers.items()))
    while _ask("Add a streamer? (y/N)", "n").lower().startswith("y"):
        key = _ask("short name, e.g. kaicenat")
        add_streamer(key, display=_ask("display name", key), youtube=_ask("YouTube handle (@...) or Enter") or None,
                     twitch=_ask("Twitch login or Enter") or None, kick=_ask("Kick slug or Enter") or None,
                     aliases=_ask("other names people use in captions, comma-separated", ""), verify=True)
    streamers = load_config("streamers.json")
    cfg_path = CONFIG_DIR / "daily.json"
    cfg = read_json(cfg_path)
    print("\n  3) Daily autopilot")
    cfg["streamers"] = [s.strip() for s in _ask("streamers to watch daily", ",".join(cfg["streamers"])).split(",")
                        if s.strip() in streamers]
    cfg["clips_per_day"] = int(_ask("clips per day", str(cfg["clips_per_day"])))
    cfg["use_llm"] = True  # used only when a free key, Ollama or a paid key is present
    write_json(cfg_path, cfg)
    print("\n  4) Schedule (your PC must be on at that time)")
    if _ask("Install the daily schedule now? (Y/n)", "y").lower().startswith("y"):
        at = _ask("run at (24h HH:MM)", "07:00")
        track = []
        yt = _ask("your YouTube handle for daily stats (@... or Enter)")
        ig = _ask("your Instagram username for daily stats (needs APIFY_TOKEN; Enter to skip)")
        if yt:
            track.append(f"--youtube {yt}")
        if ig:
            track.append(f"--instagram {ig}")
        print("   " + install_schedule(at, " ".join(track)))
    print("\n  Done. Test it now:  python -m clipper daily --dry-run   (then: python -m clipper daily)")
    print("  Each morning open posts/<date>/README.md — it tells you exactly what to upload where.\n")


def add_streamer_args(p) -> None:
    p.add_argument("key", help="short name, e.g. kaicenat")
    p.add_argument("--display")
    p.add_argument("--youtube", help="@handle")
    p.add_argument("--twitch", help="login")
    p.add_argument("--kick", help="slug")
    p.add_argument("--aliases", default="", help="comma-separated names used in captions")
    p.add_argument("--facecam", help="x,y,w,h of the facecam overlay (0-1) for split layouts")
    p.add_argument("--verify", action="store_true", help="check each handle exists via the APIs")


def run_add_streamer(args) -> dict:
    return add_streamer(args.key, display=args.display, youtube=args.youtube, twitch=args.twitch, kick=args.kick,
                        aliases=args.aliases, facecam=args.facecam, verify=args.verify)


__all__ = ["doctor", "setup", "add_streamer", "install_schedule", "json"]
