"""Daily code backup to GitHub (Avles 17 Dec: "automate"). Mirrors C:\\clipper-army into a clone at
C:\\Users\\ranjj\\clipper-army-github, without keys, logins, state, videos, models or caches, and pushes branch
laptop-backup to Selva461/Clipper-army. Stops without pushing if anything that looks like a secret slips in.
  python tools/backup_github.py
"""
import fnmatch
import os
import re
import shutil
import subprocess
import sys
from datetime import date

SRC = r"C:\clipper-army"
REPO = os.path.expanduser(r"~\clipper-army-github")
BRANCH = "laptop-backup"
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".hypothesis", "posts", "_private", "logs",
             "work", "bg", "bg_b", "bg_raw", "bg_sat", "models", "cache", "ai_cache", "scout", "dashboard_data"}
SKIP_FILES = [".env", "*.mp4", "*.mkv", "*.webm", "*.wav", "*.mp3", "*.m4a", "*.onnx", "*.bin", "*.pt", "*.exe",
              "*.part", "*.bak", "*token*.json", "yt_*.json", "client_secret*.json", "*.lock", "*.pyc", "*.zip",
              "*.jpg", "*.png"]
SECRET = re.compile(r"AIza[0-9A-Za-z_-]{30}|gsk_[0-9A-Za-z]{20}|sk-ant-[0-9A-Za-z_-]{20}|EAA[A-Za-z0-9]{40}|ya29\.|"
                    r"GOCSPX-|ghp_[0-9A-Za-z]{30}|github_pat_|\"refresh_token\"\s*:\s*\"1//")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(gmail|outlook|yahoo|hotmail)\.com")


def skipped(name: str) -> bool:
    return (any(fnmatch.fnmatch(name.lower(), p) for p in SKIP_FILES) and name != ".env.example")


def mirror() -> int:
    for entry in os.listdir(REPO):  # start clean so deleted files disappear from the backup too
        if entry != ".git":
            p = os.path.join(REPO, entry)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    n = 0
    for root, dirs, files in os.walk(SRC):
        rel = os.path.relpath(root, SRC).replace("\\", "/")
        if rel.split("/")[0] == "data" or rel.startswith("v2/data"):
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            s = os.path.join(root, f)
            if skipped(f) or os.path.getsize(s) > 20_000_000:
                continue
            d = os.path.join(REPO, rel, f)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)
            n += 1
            try:
                t = open(d, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue  # binary file: nothing to scan
            if SECRET.search(t):
                sys.exit(f"STOPPED, nothing pushed: {rel}/{f} looks like it holds a key or token")
            if EMAIL.search(t):
                open(d, "w", encoding="utf-8").write(EMAIL.sub("<channel-email>", t))
    return n


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], check=True, capture_output=True, text=True).stdout


if __name__ == "__main__":
    git("checkout", "-B", BRANCH)
    files = mirror()
    git("add", "-A")
    if not git("status", "--porcelain").strip():
        print("backup: no changes")
        sys.exit(0)
    git("-c", "user.name=Avles (laptop)", "-c", "user.email=Selva461@users.noreply.github.com",
        "commit", "-q", "-m", f"Daily laptop backup {date.today()} ({files} files; no videos or keys)")
    git("push", "-q", "-f", "-u", "origin", BRANCH)  # the backup branch only ever mirrors the laptop
    print(f"backup: pushed {files} files to {BRANCH}")
