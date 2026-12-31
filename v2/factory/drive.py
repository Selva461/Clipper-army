"""Google Drive backup: once a video is live on every platform it goes to, its big files go to that channel's own
Google Drive (folder "<channel name> archive"), the copy is checked by size, and only then deleted from the laptop.
Small files (scripts, voice timing, captions, thumbnails, meta) stay, so any video can be re-made.

Scope drive.file: the app sees only the files it made, nothing else in the Drive. The sign-in is made together with the
YouTube one (signin.py) and kept in its own file (drive_<channel>.json)."""
from __future__ import annotations

import json
import secrets
import time
from contextlib import contextmanager
from pathlib import Path

from clipper.common import ClipperError
from clipper import publish_youtube as old  # only its stateless pieces: client id/secret and the token form

SCOPE = "https://www.googleapis.com/auth/drive.file"
API = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
BIG = ("*.mp4", "*.mov", "*.mkv")  # deleted after the copy is checked; voice (.wav) and scripts stay for re-runs (R14A.9)


class Drive:
    def __init__(self, token_file: Path):
        self.token_file = token_file
        self._token = ""
        self._token_until = 0.0

    def _h(self) -> dict:
        # refreshed before Google's one-hour access token ends: ten big archive uploads can take longer than that
        if not self._token or time.time() >= self._token_until:
            if not self.token_file.exists():
                raise ClipperError(f"Drive not signed in ({self.token_file.name} missing)")
            cid, secret = old._client()
            rt = json.loads(self.token_file.read_text(encoding="utf-8"))["refresh_token"]
            tok = old._form({"client_id": cid, "client_secret": secret, "refresh_token": rt,
                             "grant_type": "refresh_token"})
            self._token = tok["access_token"]
            self._token_until = time.time() + max(60, int(tok.get("expires_in") or 3600) - 300)
        return {"Authorization": f"Bearer {self._token}"}

    def _ok(self, r, what: str):
        if r.status_code >= 400:
            raise ClipperError(f"Drive {what} failed: HTTP {r.status_code} {r.text[:300]}")
        return r.json()

    def folder(self, name: str, parent: str = "") -> str:
        """Id of the folder with this name (made by this app), created if missing."""
        import requests
        q = f"name = '{name.replace(chr(39), chr(92) + chr(39))}' and mimeType = 'application/vnd.google-apps.folder' " \
            f"and trashed = false" + (f" and '{parent}' in parents" if parent else "")
        found = self._ok(requests.get(API, params={"q": q, "fields": "files(id)"}, headers=self._h(), timeout=60),
                         "folder lookup").get("files", [])
        if found:
            return found[0]["id"]
        meta = {"name": name, "mimeType": "application/vnd.google-apps.folder", **({"parents": [parent]} if parent else {})}
        return self._ok(requests.post(API, json=meta, headers=self._h(), timeout=60), "folder create")["id"]

    def upload(self, path: Path, name: str, parent: str, mime: str = "video/mp4") -> dict:
        """Resumable upload of one file; returns {id, size, webViewLink} as Drive reports them."""
        import requests
        size = path.stat().st_size
        r = requests.post(UPLOAD, params={"uploadType": "resumable", "fields": "id,size,webViewLink"},
                          json={"name": name, "parents": [parent]}, timeout=60,
                          headers={**self._h(), "X-Upload-Content-Type": mime, "X-Upload-Content-Length": str(size)})
        if r.status_code >= 400:
            raise ClipperError(f"Drive upload start failed: HTTP {r.status_code} {r.text[:300]}")
        with open(path, "rb") as f:
            up = requests.put(r.headers["Location"], data=f, timeout=3600, headers={"Content-Type": mime})
        return self._ok(up, "upload")

    def size(self, file_id: str) -> int:
        import requests
        return int(self._ok(requests.get(f"{API}/{file_id}", params={"fields": "size,trashed"}, headers=self._h(),
                                         timeout=60), "size check").get("size", -1))

    def download(self, file_id: str, dest: Path) -> int:
        """Bring an archived file back (27 Dec: a failed Reel given another go needs its video, which the archive
        had already moved to Drive). Written beside and renamed, checked by size. Returns the bytes."""
        import requests
        want = self.size(file_id)
        tmp = dest.with_name(dest.name + ".part")
        try:
            with requests.get(f"{API}/{file_id}", params={"alt": "media"}, headers=self._h(), stream=True,
                              timeout=3600) as r:
                if r.status_code >= 400:
                    raise ClipperError(f"Drive download failed: HTTP {r.status_code} {r.text[:300]}")
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        except requests.RequestException as e:
            tmp.unlink(missing_ok=True)
            raise ClipperError(f"Drive download: network error ({type(e).__name__})") from e
        got = tmp.stat().st_size
        if got != want:
            tmp.unlink(missing_ok=True)
            raise ClipperError(f"Drive download incomplete: {got} of {want} bytes")
        tmp.replace(dest)
        return want

    @contextmanager
    def public_link(self, path: Path, folder: str):
        """A direct link anyone can fetch, for a Reel about to go public: a temporary copy, deleted again at the end."""
        import requests
        fid = self.upload(path, "reel-link.mp4", self.folder(folder))["id"]
        try:
            self._ok(requests.post(f"{API}/{fid}/permissions", json={"role": "reader", "type": "anyone"},
                                   headers=self._h(), timeout=60), "share")
            yield f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t"
        finally:
            r = requests.delete(f"{API}/{fid}", headers=self._h(), timeout=60)
            if r.status_code >= 400 and r.status_code != 404:
                raise ClipperError(f"Drive delete failed: HTTP {r.status_code} {r.text[:200]}")

    def put_text(self, name: str, parent: str, text: str) -> None:
        """Create or replace a small text file (the index) in a folder."""
        import requests
        q = f"name = '{name}' and '{parent}' in parents and trashed = false"
        found = self._ok(requests.get(API, params={"q": q, "fields": "files(id)"}, headers=self._h(), timeout=60),
                         "index lookup").get("files", [])
        body = text.encode("utf-8")
        if found:
            r = requests.patch(f"{UPLOAD}/{found[0]['id']}", params={"uploadType": "media"}, data=body, timeout=60,
                               headers={**self._h(), "Content-Type": "text/csv"})
        else:
            boundary = "clipperarmy" + secrets.token_hex(8)
            meta = json.dumps({"name": name, "parents": [parent], "mimeType": "text/csv"})
            payload = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
                       f"--{boundary}\r\nContent-Type: text/csv\r\n\r\n").encode() + body + f"\r\n--{boundary}--".encode()
            r = requests.post(UPLOAD, params={"uploadType": "multipart"}, data=payload, timeout=60,
                              headers={**self._h(), "Content-Type": f"multipart/related; boundary={boundary}"})
        self._ok(r, "index write")


def big_files(folder: Path) -> list[Path]:
    return sorted({p for pat in BIG for p in folder.glob(pat)})
