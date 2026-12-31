"""Shared helpers: .env loading, timecodes, dates, HTTP with retries, JSON IO."""
from __future__ import annotations

import json
import os
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
SKILLS_DIR = ROOT / "skills"
PROMPTS_DIR = ROOT / "prompts"
DATA_DIR = ROOT / "data"


class ClipperError(RuntimeError):
    """Expected, user-facing error (bad input, missing key, failed download...)."""


# --------------------------------------------------------------------------- env
def load_env(path: Path | None = None) -> None:
    """Minimal .env loader (no dependency). Existing environment variables win."""
    path = path or ROOT / ".env"
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        key = key.strip()
        if val and not os.environ.get(key):  # a filled-in line wins over an empty one (e.g. a blank copied from .env.example)
            os.environ[key] = val


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def require_env(name: str, how_to_get: str) -> str:
    val = env(name)
    if not val:
        raise ClipperError(f"Missing {name}. {how_to_get}\nAdd it to .env (copy .env.example).")
    return val


# ----------------------------------------------------------------------- timecodes
_COLON_TC = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{1,2}(?:\.\d+)?)$")
_HMS_TC = re.compile(r"^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s)?$")


def parse_tc(value: Any) -> float:
    """'03:28:08', '3:28:08.5', '0:04', '3h28m8s', '12488', 12488 -> seconds (float)."""
    if value is None:
        raise ValueError("timecode is None")
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().lower()
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        return float(s)
    m = _COLON_TC.match(s)
    if m:
        h, mnt, sec = m.groups()
        return int(h or 0) * 3600 + int(mnt) * 60 + float(sec)
    m = _HMS_TC.match(s)
    if m and any(m.groups()):
        h, mnt, sec = m.groups()
        return int(h or 0) * 3600 + int(mnt or 0) * 60 + float(sec or 0)
    raise ValueError(f"Can't parse timecode: {value!r}")


def fmt_tc(sec: float | None, decimals: int = 1) -> str | None:
    """12488.0 -> '03:28:08.0' (stream time)."""
    if sec is None:
        return None
    sign = "-" if sec < 0 else ""
    total = round(abs(sec), decimals)
    h = int(total // 3600)
    m = int((total - h * 3600) // 60)
    s = total - h * 3600 - m * 60
    if decimals:
        return f"{sign}{h:02d}:{m:02d}:{s:0{3 + decimals}.{decimals}f}"
    return f"{sign}{h:02d}:{m:02d}:{int(round(s)):02d}"


def fmt_clip(sec: float | None) -> str | None:
    """5.5 -> '0:05.5' (clip-relative time)."""
    if sec is None:
        return None
    sign = "-" if sec < 0 else ""
    sec = round(abs(sec), 1)
    return f"{sign}{int(sec // 60)}:{sec % 60:04.1f}"


def fmt_twitch_t(sec: float) -> str:
    sec = int(round(sec))
    return f"{sec // 3600}h{(sec % 3600) // 60:02d}m{sec % 60:02d}s"


def parse_iso_duration(s: str | None) -> float | None:
    """YouTube 'PT3H28M8S' / 'P2DT4H31M11S' -> seconds."""
    if not s:
        return None
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?", s)
    if not m:
        return None
    d, h, mi, se = m.groups()
    return int(d or 0) * 86400 + int(h or 0) * 3600 + int(mi or 0) * 60 + float(se or 0)


# ---------------------------------------------------------------------------- dates
def parse_dt(value: Any) -> datetime | None:
    """ISO string / epoch seconds / epoch ms -> aware UTC datetime (None if unparseable)."""
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, (int, float)):
        v = float(value)
        if v > 1e12:  # milliseconds
            v /= 1000.0
        return datetime.fromtimestamp(v, tz=timezone.utc)
    s = str(value).strip()
    if re.fullmatch(r"\d{9,13}(?:\.\d+)?", s):
        return parse_dt(float(s))
    s = s.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


# ----------------------------------------------------------------------------- http
_SECRET_RE = re.compile(r"((?:token|key|client_secret|access_token)=)[^&\s]+", re.I)


def redact(text: str) -> str:
    return _SECRET_RE.sub(r"\1***", text)


def http_json(method: str, url: str, *, params: dict | None = None, headers: dict | None = None,
              json_body: Any = None, timeout: float = 60, retries: int = 4) -> Any:
    """JSON HTTP call with backoff on 429/5xx. Raises ClipperError with a readable message."""
    import requests  # local import keeps offline commands dependency-light

    last_err = ""
    for attempt in range(retries + 1):
        try:
            r = requests.request(method, url, params=params, headers=headers, json=json_body, timeout=timeout)
        except requests.RequestException as e:  # network trouble
            last_err = str(e)
            if attempt == retries:
                break
            time.sleep(2 ** attempt)
            continue
        if r.status_code in (429, 500, 502, 503, 504) and attempt < retries:
            wait = r.headers.get("Retry-After")
            time.sleep(min(float(wait) if wait and wait.isdigit() else 2 ** attempt, 60))
            continue
        if r.status_code >= 400:
            raise ClipperError(f"HTTP {r.status_code} from {redact(r.url)}: {redact(r.text[:2000])}")  # 2000: quota type sits deep in 429 bodies
        return r.json() if r.content else {}
    raise ClipperError(f"Network error calling {redact(url)}: {redact(last_err)}")


# ------------------------------------------------------------------------------- io
def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class keep_awake:
    """While a run works, Windows must not sleep (Balanced plan: 3 min on battery, 3 h on AC). The screen may
    still turn off. No-op elsewhere. Uses the OS's own SetThreadExecutionState, nothing installed."""
    def __enter__(self):
        if os.name == "nt":
            try:
                import ctypes
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # CONTINUOUS | SYSTEM_REQUIRED
            except (OSError, AttributeError):
                pass
        return self

    def __exit__(self, *exc):
        if os.name == "nt":
            try:
                import ctypes
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)  # back to normal
            except (OSError, AttributeError):
                pass
        return False


def write_json(path: str | Path, obj: Any) -> Path:
    return write_text(path, json.dumps(obj, indent=2, ensure_ascii=False, default=str) + "\n")


def tmp_for(p: Path) -> Path:
    return p.with_name(f".{p.name}.{os.getpid()}.tmp")


def replace_file(tmp: Path, p: Path) -> None:
    """os.replace, so a crash mid-write never leaves half a file. Retried: on Windows it fails while
    another process has the file open for reading."""
    for i in range(50):
        try:
            return os.replace(tmp, p)
        except PermissionError:
            if i == 49:
                raise
            time.sleep(0.1)


def write_text(path: str | Path, text: str) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = tmp_for(p)
    tmp.write_text(text, encoding="utf-8")
    replace_file(tmp, p)
    return p


def load_config(name: str) -> dict:
    data = read_json(CONFIG_DIR / name)
    return {k: v for k, v in data.items() if not k.startswith("_")}


# ---------------------------------------------------------------------------- stats
def median(xs: Iterable[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def mean(xs: Iterable[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def hidden_task(bat: Path) -> tuple[str, str]:
    """(program, arguments) for a Windows scheduled task that runs a .bat without opening a window."""
    return str(Path(sys.executable).with_name("pythonw.exe")), f'"{ROOT / "tools" / "hidden.py"}" "{bat}"'


def slug(text: str, max_len: int = 48) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:max_len] or "item"
