"""ffmpeg / ffprobe / yt-dlp helpers. All media IO goes through here."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from .common import ClipperError, env, fmt_tc

INSTALL_HINT = {
    "ffmpeg": "Install ffmpeg: Windows `winget install Gyan.FFmpeg`, macOS `brew install ffmpeg`, "
              "Linux `sudo apt install ffmpeg`. Then reopen the terminal.",
    "ffprobe": "ffprobe ships with ffmpeg — install ffmpeg (see README).",
}


def need(binary: str) -> str:
    path = shutil.which(binary)
    if not path:
        raise ClipperError(f"{binary} not found on PATH. {INSTALL_HINT.get(binary, '')}")
    return path


def run(cmd: list[str], *, cwd: str | Path | None = None, capture: bool = True) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, cwd=cwd, check=True, capture_output=capture)
    except subprocess.CalledProcessError as e:
        err = (e.stderr or b"").decode(errors="ignore")[-2000:]
        raise ClipperError(f"Command failed: {' '.join(cmd[:6])} ...\n{err}") from None


def mix_voice(video: str | Path, voice: str | Path, out: str | Path, max_s: float = 8.0) -> Path:
    """Your own voice over the start of a clip (Avles 30 Nov): the stream audio ducks under it while you
    talk (sidechain), then comes back. The picture is copied, not re-encoded."""
    need("ffmpeg")
    out = Path(out)
    tmp = out.with_name(out.stem + ".voice_tmp.mp4")
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(video), "-i", str(voice), "-filter_complex",
         (f"[1:a]atrim=0:{max_s},aresample=48000,volume=1.6,asplit=2[v1][v2];[0:a]aresample=48000[s];"
          "[s][v1]sidechaincompress=threshold=0.02:ratio=12:attack=15:release=350[duck];"
          "[duck][v2]amix=inputs=2:duration=first:normalize=0[a]"),
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp)])
    tmp.replace(out)
    return out


# ---------------------------------------------------------------------------- probe
def probe(path: str | Path) -> dict:
    need("ffprobe")
    out = run(["ffprobe", "-v", "error", "-show_entries",
               "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", str(path)]).stdout
    info = json.loads(out)
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    num, _, den = (v.get("r_frame_rate") or "30/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    return {"width": v.get("width"), "height": v.get("height"), "fps": fps,
            "duration": float(info.get("format", {}).get("duration") or 0), "has_audio": a is not None,
            "has_video": bool(v)}


# ---------------------------------------------------------------------------- audio
def decode_audio(path: str | Path, sr: int = 16000, start: float | None = None,
                 duration: float | None = None) -> np.ndarray:
    """Mono float32 PCM via ffmpeg."""
    need("ffmpeg")
    cmd = ["ffmpeg", "-nostdin", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{max(0.0, start):.3f}"]
    cmd += ["-i", str(path)]
    if duration is not None:
        cmd += ["-t", f"{duration:.3f}"]
    cmd += ["-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    return np.frombuffer(run(cmd).stdout, dtype=np.float32).copy()


def iter_audio_blocks(path: str | Path, sr: int = 16000, block_s: float = 120.0):
    """Stream long files (multi-hour VODs) without loading them into RAM."""
    need("ffmpeg")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    nbytes = int(sr * block_s) * 4
    try:
        while True:
            buf = proc.stdout.read(nbytes)
            if not buf:
                break
            yield np.frombuffer(buf[: len(buf) - len(buf) % 4], dtype=np.float32).copy()
    finally:
        proc.stdout.close()
        proc.wait()


def rms_db(audio: np.ndarray, sr: int, hop_s: float = 0.1) -> tuple[np.ndarray, np.ndarray]:
    """Loudness curve (dBFS) per hop. Returns (times, db)."""
    hop = max(1, int(sr * hop_s))
    n = len(audio) // hop
    if n == 0:
        return np.zeros(0), np.zeros(0)
    frames = audio[: n * hop].reshape(n, hop)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-9)
    return np.arange(n) * hop_s, db


# --------------------------------------------------------------------------- frames
def read_frames(path: str | Path, fps: float, width: int, *, start: float | None = None,
                duration: float | None = None, gray: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Decode frames at a fixed rate. Returns (times_in_file, frames[N,H,W(,3)])."""
    info = probe(path)
    if not info["has_video"]:
        raise ClipperError(f"No video stream in {path}")
    height = int(round(width * info["height"] / info["width"] / 2) * 2)
    cmd = ["ffmpeg", "-nostdin", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{max(0.0, start):.3f}"]
    cmd += ["-i", str(path)]
    if duration is not None:
        cmd += ["-t", f"{duration:.3f}"]
    cmd += ["-vf", f"fps={fps},scale={width}:{height}", "-f", "rawvideo", "-pix_fmt", "gray" if gray else "bgr24", "-"]
    raw = run(cmd).stdout
    ch = 1 if gray else 3
    n = len(raw) // (width * height * ch)
    frames = np.frombuffer(raw[: n * width * height * ch], dtype=np.uint8)
    frames = frames.reshape((n, height, width) if gray else (n, height, width, 3))
    times = (start or 0.0) + np.arange(n) / fps
    return times, frames


def save_frame(path: str | Path, t: float, out: str | Path, width: int = 540) -> Path:
    need("ffmpeg")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    # full-range pixels + relaxed strictness: newer Windows ffmpeg builds refuse limited-range JPEGs
    # ("Non full-range YUV is non-standard"), which failed a clip on 2026-11-27
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0.0, t):.3f}", "-i", str(path),
         "-frames:v", "1", "-vf", f"scale={width}:-2:out_range=full,format=yuvj420p", "-strict", "-1",
         "-q:v", "3", str(out)])
    return out


# --------------------------------------------------------------------------- yt-dlp
def ytdlp_base() -> list[str]:
    try:
        import yt_dlp
        del yt_dlp
    except ImportError:
        raise ClipperError('yt-dlp is not installed: pip install "yt-dlp[default]"') from None
    cmd = [sys.executable, "-m", "yt_dlp", "--no-playlist", "--no-simulate", "--newline"]
    if env("YTDLP_COOKIES_FROM_BROWSER"):  # e.g. chrome / firefox — Instagram usually needs this
        cmd += ["--cookies-from-browser", env("YTDLP_COOKIES_FROM_BROWSER")]
    if env("YTDLP_JS_RUNTIMES"):  # e.g. node — YouTube needs a JS runtime (Deno is auto-detected)
        cmd += ["--js-runtimes", env("YTDLP_JS_RUNTIMES")]
    return cmd


def ytdlp_info(url: str, timeout: float = 180) -> dict | None:
    """yt-dlp metadata only (no download): heatmap (YouTube Most Replayed), concurrent_view_count
    (live), duration ... None if yt-dlp fails."""
    import json
    base = [a for a in ytdlp_base() if a not in ("--no-simulate", "--newline")]
    try:
        out = subprocess.run(base + ["-J", "--skip-download", url], capture_output=True, timeout=timeout)
        return json.loads(out.stdout or b"{}") or None
    except (subprocess.TimeoutExpired, ValueError, OSError):
        return None


def download(url: str, out_stem: str | Path, *, section: tuple[float, float] | None = None,
             audio_only: bool = False, max_height: int = 1080) -> Path:
    """Download a clip, or only [start, end] seconds of a long VOD. Returns the final file path."""
    need("ffmpeg")
    out_stem = Path(out_stem)
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    cmd = ytdlp_base() + ["-o", f"{out_stem}.%(ext)s", "--print", "after_move:filepath"]
    if audio_only:  # analysis only needs the smallest audio track; no re-encode
        cmd += ["-f", "wa/ba/w"]
    else:
        cmd += ["-f", f"bv*[height<={max_height}]+ba/b[height<={max_height}]/b", "--merge-output-format", "mp4"]
    if section:
        a, b = section
        cmd += ["--download-sections", f"*{fmt_tc(a, 2)}-{fmt_tc(b, 2)}", "--force-keyframes-at-cuts"]
    cmd.append(url)
    print(f"  downloading {url}" + (f" [{fmt_tc(section[0])} -> {fmt_tc(section[1])}]" if section else ""))
    out = run(cmd).stdout.decode(errors="ignore").strip().splitlines()
    paths = [Path(line.strip()) for line in out if line.strip() and Path(line.strip()).exists()]
    if not paths:
        cands = sorted(out_stem.parent.glob(out_stem.name + ".*"))
        if not cands:
            raise ClipperError(f"yt-dlp finished but no file found for {url}")
        return cands[-1]
    return paths[-1]


def section_cmd(url: str, start: float, end: float, out: str = "source.mp4") -> str:
    """Copy-paste yt-dlp command for a VOD window (shown to the user)."""
    return (f'yt-dlp --download-sections "*{fmt_tc(start, 0)}-{fmt_tc(end, 0)}" --force-keyframes-at-cuts '
            f'-f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o {out} "{url}"')
