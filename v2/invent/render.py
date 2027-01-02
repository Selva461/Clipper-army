"""Draws a film's frames in headless Chrome or Edge and joins them with the sound. No AI calls.

    python render.py motor_ta --stills 1,5,12.5      pictures at those seconds, build/<film>/stills
    python render.py motor_ta                        the whole video, build/<film>/<film>.mp4
"""
import argparse
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
TYPES = {".html": "text/html", ".js": "text/javascript", ".woff2": "font/woff2"}


def browser_path():
    roots = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    spots = [os.environ.get("INVENT_BROWSER")] + [str(Path(r) / s) for r in roots if r for s in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")]
    spots += [shutil.which(n) for n in ("google-chrome", "chromium")] + ["/opt/pw-browsers/chromium"]
    found = next((s for s in spots if s and Path(s).is_file()), None)
    if not found:
        raise RuntimeError("No Chrome or Edge found. Set INVENT_BROWSER to the browser's path.")
    return found


def draw(timeline, frames, keep, workers=1, web=(HERE / "web",)):
    """Give every frame number to a pool of browser windows; keep(frame, jpeg) receives them in order. The page's files come from the first folder in `web` that has them."""
    todo, done, wanted = queue.Queue(), {}, threading.Condition()
    ahead = threading.Semaphore(workers * 12)                 # so finished pictures never pile up in memory
    failed = []
    job = json.dumps(dict(timeline=timeline, w=W, h=H, fps=FPS)).encode()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def reply(self, body, kind="text/plain", code=200):
            self.send_response(code)
            for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/job.json":
                return self.reply(job, "application/json")
            if path == "/next":
                try:
                    return self.reply(json.dumps(todo.get(timeout=20)).encode(), "application/json")
                except queue.Empty:
                    return self.reply(b"-1", "application/json")
            f = next((q for q, root in ((root / (path.lstrip("/") or "index.html"), root) for root in web) if root in q.resolve().parents and q.is_file()), None)
            if not f:
                return self.reply(b"not found", code=404)
            self.reply(f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"))

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            with wanted:
                if self.path == "/error":
                    failed.append(body.decode(errors="replace"))
                else:
                    done[int(self.path.rsplit("/", 1)[1])] = body
                wanted.notify_all()
            self.reply(b"ok")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.handle_error = lambda *a: None if isinstance(sys.exc_info()[1], ConnectionError) else ThreadingHTTPServer.handle_error(server, *a)     # a browser hanging up is normal
    threading.Thread(target=server.serve_forever, daemon=True).start()
    soft = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"] if os.environ.get("INVENT_SOFTWARE") else []
    profiles = [tempfile.mkdtemp(prefix="invent-") for _ in range(workers)]
    open_ = [subprocess.Popen([browser_path(), "--headless=new", f"--user-data-dir={p}", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--ignore-gpu-blocklist",
                               "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--mute-audio", *soft, f"http://127.0.0.1:{server.server_port}/index.html?farm=1"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for p in profiles]

    def feed():
        for f in frames:
            ahead.acquire()
            todo.put(f)
    threading.Thread(target=feed, daemon=True).start()
    try:
        for f in frames:
            end = time.time() + 180
            with wanted:
                while f not in done:
                    if failed:
                        raise RuntimeError("the page stopped: " + failed[0])
                    if time.time() > end or all(p.poll() is not None for p in open_):
                        raise RuntimeError(f"no picture for frame {f}")
                    wanted.wait(2)
                body = done.pop(f)
            keep(f, body)
            ahead.release()
    finally:
        for p in open_:
            p.terminate()
        for p in open_:
            p.wait(20)
        server.shutdown()
        for p in profiles:
            shutil.rmtree(p, ignore_errors=True)


def stills(name, seconds, workers=1):
    out = HERE / "build" / name / "stills"
    out.mkdir(parents=True, exist_ok=True)
    timeline = json.loads((HERE / "build" / name / "timeline.json").read_text(encoding="utf-8"))
    draw(timeline, [round(s * FPS) for s in seconds], lambda f, b: (out / f"{f / FPS:06.2f}.jpg").write_bytes(b), workers)
    return out


def film(name, workers=1):
    import sound
    folder = HERE / "build" / name
    timeline = json.loads((folder / "timeline.json").read_text(encoding="utf-8"))
    return encode(timeline, sound.mix(folder, timeline), round(timeline["dur"] * FPS), folder, name, workers)


def encode(timeline, audio, n, folder, name, workers=1, web=(HERE / "web",)):
    out, part, started = folder / f"{name}.mp4", folder / f"{name}.part.mp4", time.time()
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-i", str(audio), "-map", "0:v", "-map", "1:a",
                            "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "21", "-maxrate", "6M", "-bufsize", "12M",
                            "-g", "15", "-flags", "+cgop", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", str(n / FPS), str(part)], stdin=subprocess.PIPE)

    def keep(f, body):
        enc.stdin.write(body)
        if f % 300 == 0:
            print(f"  frame {f}/{n}, {time.time() - started:.0f} s", flush=True)
    draw(timeline, range(n), keep, workers, web)
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed")
    part.replace(out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("--stills")
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    print(stills(a.film, [float(s) for s in a.stills.split(",")], a.workers) if a.stills else film(a.film, a.workers))
