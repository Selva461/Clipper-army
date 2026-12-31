"""Main screen for the v2 channels: http://127.0.0.1:8765 (this laptop only, never the network).
  pythonw v2/dashboard/server.py [port]   starts it and opens the browser; if it is already running, just opens it.
Local files are re-read every minute and right after every button; YouTube is asked every 20 minutes."""
from __future__ import annotations

import json
import secrets
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
if sys.stdout is None:  # pythonw has no console; core.py (imported by read) reconfigures stdout, so give it a log file
    sys.stdout = sys.stderr = open(HERE / "dashboard.log", "a", encoding="utf-8", buffering=1)
sys.path.insert(0, str(HERE))
import read  # noqa: E402
import make_page  # noqa: E402  (the Make videos page, 27 Dec)

PORT = 8765
LOCAL_S, LIVE_S = 60, 20 * 60
TOKEN = secrets.token_urlsafe(24)  # stops other websites from pressing the buttons (any page can POST to 127.0.0.1)
MEDIA = {".mp4": "video/mp4", ".jpg": "image/jpeg", ".png": "image/png"}


def authed(headers) -> bool:
    return secrets.compare_digest(str(headers.get("X-Token") or ""), TOKEN)


def local_host(headers, port: int) -> bool:
    """Only this laptop's own names. A web page can point its own domain at 127.0.0.1 ("DNS rebinding") and then
    read this page, token included, and press the buttons; such a request still carries that domain as its Host
    header, so it is refused (26 Dec)."""
    host = str(headers.get("Host") or "").strip().lower()
    return host in {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"} or \
        (port == 80 and host in {"127.0.0.1", "localhost", "[::1]"})


def byte_range(header: str | None, size: int) -> tuple[int, int] | None:
    """(start, end) for a Range header, the whole file without one; None for a range that can't be served."""
    if not header:
        return 0, size - 1
    if not header.startswith("bytes=") or "," in header:
        return None
    a, _, b = header[6:].partition("-")
    try:
        if not a:  # "bytes=-500": the last 500 bytes
            n = int(b)
            return (max(0, size - n), size - 1) if n > 0 and size else None
        start, end = int(a), min(int(b), size - 1) if b else size - 1
    except ValueError:
        return None
    return (start, end) if 0 <= start <= end else None


def media_path(rel: str) -> Path | None:
    """A video or picture inside v2/work, else None."""
    if not rel:
        return None
    f = (read.post.WORK / rel).resolve()
    ok = read.post.WORK.resolve() in f.parents and f.suffix.lower() in MEDIA and f.is_file()
    return f if ok else None


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    url = f"http://127.0.0.1:{port}/"
    try:
        sock = socket.create_server(("127.0.0.1", port))
    except OSError:  # already running: just show it
        webbrowser.open(url)
        return
    import act

    snap = {"json": json.dumps({"loading": True}).encode()}
    live: dict[str, dict] = {}
    lock = threading.Lock()

    def refresh() -> None:
        with lock:
            try:
                snap["json"] = json.dumps(read.state(live)).encode()
            except Exception as e:  # keep the last good screen and say what broke
                print(f"{time.ctime()} refresh failed: {e!r}", flush=True)
                old = json.loads(snap["json"])
                old["error"] = f"The last refresh failed: {str(e)[:150]}"
                snap["json"] = json.dumps(old).encode()

    def loop() -> None:
        last_live = 0.0
        while True:
            if time.time() - last_live > LIVE_S:
                for ch in read.post.DIRS:
                    try:
                        live[ch] = read.live_youtube(ch)
                    except Exception as e:  # noqa: BLE001 - one channel's login must not blank the others
                        live[ch] = {"videos": {}, "error": str(e)[:200], "paused": None}
                last_live = time.time()
            refresh()
            time.sleep(LOCAL_S)

    def redraw(folder: str) -> None:
        act.redraw(folder)
        refresh()  # the card's badge and video update without a reload

    def login(ch: str) -> str:
        """One button: the factory's one Google page (YouTube and Drive together), then a fresh check so the banner clears."""
        if ch not in read.post.DIRS:
            raise ValueError("Unknown channel.")
        if signing.get(ch):
            return "The Google sign-in page is already open for this channel."
        signing[ch] = True

        def run() -> None:
            try:
                p = subprocess.run([str(Path(sys.executable).with_name("python.exe")), "-m", "factory", "login", ch], cwd=HERE.parent, timeout=600,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, text=True,
                                   encoding="utf-8", errors="replace")
                live[ch] = read.live_youtube(ch)
                if p.returncode:  # wrong account, a box left unticked, page closed: say it instead of doing nothing
                    live[ch]["signin_error"] = (p.stderr.strip().splitlines() or ["no reason given"])[-1].split("ClipperError: ")[-1][:300]
            except Exception as e:  # noqa: BLE001 - shown on the screen, the button can be pressed again
                live[ch] = {"videos": {}, "error": str(e)[:200], "paused": None}
            finally:
                signing[ch] = False
                refresh()
        threading.Thread(target=run, daemon=True).start()
        return "A Google page is opening in your browser. Pick this channel's account, tick every box and press Allow."

    signing: dict[str, bool] = {}

    def fb_login() -> str:
        """One button: Facebook's own page renews every Page token with read_insights (factory fb-login)."""
        if signing.get("facebook"):
            return "The Facebook sign-in page is already open."
        signing["facebook"] = True

        def run() -> None:
            try:
                # the result goes to data/factory.log; Facebook numbers then show at the next collect
                subprocess.run([str(Path(sys.executable).with_name("python.exe")), "-m", "factory", "fb-login"], cwd=HERE.parent,
                               timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True)
            finally:
                signing["facebook"] = False
                refresh()
        threading.Thread(target=run, daemon=True).start()
        return "A Facebook page is opening in your browser. Allow every permission for all your Pages."
    threading.Thread(target=loop, daemon=True).start()
    page = (HERE / "index.html").read_text(encoding="utf-8")

    class H(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, kind: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not local_host(self.headers, port):
                return self._send(403, b'{"msg": "Not allowed."}')
            path, _, q = self.path.partition("?")
            if make_page.get(self, path, q, TOKEN):  # /make, its pictures and its state
                return
            if path == "/api/state":
                return self._send(200, snap["json"])
            if path in ("/", "/index.html"):
                return self._send(200, page.replace("__TOKEN__", TOKEN).encode(), "text/html; charset=utf-8")
            if path == "/media":
                from urllib.parse import parse_qs
                f = media_path(parse_qs(q).get("p", [""])[0])
                return self._file(f) if f else self.send_error(404)
            self.send_error(404)

        def _file(self, f: Path) -> None:  # panel v6's Range handler: the <video> tag seeks without loading 180 MB
            size = f.stat().st_size
            rng = self.headers.get("Range")
            got = byte_range(rng, size)
            if got is None:  # a bad or out-of-file range used to crash the request (and send a negative length)
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            start, end = got
            self.send_response(206 if rng else 200)
            self.send_header("Content-Type", MEDIA[f.suffix.lower()])
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Cache-Control", "no-store")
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
            if make_page.post(self, TOKEN):  # the Make videos page's buttons
                return
            if self.path != "/api/act" or not authed(self.headers) or not local_host(self.headers, port):
                return self._send(403, b'{"msg": "Not allowed."}')
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if not 0 <= n <= 1_000_000:  # a negative length read until the connection closed: a stuck thread
                return self._send(400, b'{"msg": "Bad request."}')
            try:
                a = json.loads(self.rfile.read(n) or b"{}")
                do, folder = a.get("do"), str(a.get("folder") or "")
                if do == "pull":
                    msg = act.pull(folder, str(a.get("reason") or "Other")[:80])
                elif do == "restore":
                    msg = act.restore(folder)
                elif do == "edit":
                    msg = act.edit(folder, str(a.get("title") or ""))
                    if "Redrawing" in msg:
                        threading.Thread(target=redraw, args=(folder,), daemon=True).start()
                elif do == "ok":
                    msg = act.ok_sample(folder)
                elif do == "fb_login":
                    msg = fb_login()
                elif do == "login":
                    msg = login(str(a.get("channel") or ""))
                elif do == "redraw":
                    threading.Thread(target=redraw, args=(folder,), daemon=True).start()
                    msg = "Redrawing the title card now."
                else:
                    raise ValueError("Unknown button.")
                ok = True
            except ValueError as e:
                msg, ok = str(e), False
            except Exception as e:  # noqa: BLE001 - YouTube refusals etc. are shown on the card, not a crash
                msg, ok = f"That didn't work: {str(e)[:200]}", False
            refresh()
            self._send(200, json.dumps({"ok": ok, "msg": msg, "state": json.loads(snap["json"])}).encode())

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", port), H, bind_and_activate=False)
    srv.socket.close()
    srv.socket = sock
    webbrowser.open(url)
    srv.serve_forever()


if __name__ == "__main__":
    main()
