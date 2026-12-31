"""Post Shorts to YOUR YouTube channel with Google's official, free YouTube Data API. No third party.

One-time setup (free, ~10 min, you do the clicks and the login yourself):
  1. console.cloud.google.com -> new project -> enable "YouTube Data API v3"
  2. OAuth consent screen: External, add your own Gmail as a test user
  3. Credentials -> Create OAuth client ID -> "Desktop app" -> copy the client ID + secret into .env:
       YT_CLIENT_ID=...   YT_CLIENT_SECRET=...
  4. python -m clipper publish-youtube --login   (a browser opens: sign in to the channel's account, allow)
The login is saved in data/youtube_token.json (keep it private, never share or commit it).

Google's rule: videos uploaded by an API project that Google hasn't audited are locked PRIVATE. Uploading
still works (you can check every clip in Studio); to post publicly from here, request the free audit:
https://support.google.com/youtube/contact/yt_api_form . Until then use --privacy private.
"""
from __future__ import annotations

import base64
import hashlib
import http.server
import json
import secrets
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

from .common import DATA_DIR, ClipperError, http_json, require_env

TOKEN = DATA_DIR / "youtube_token.json"
PAUSE = DATA_DIR / "youtube_pause.json"  # YouTube said "upload limit reached": no uploads until "until"
PAUSE_HOURS = 24


class UploadLimit(ClipperError):
    """YouTube's daily upload limit for the channel is used up (uploadLimitExceeded). Not a clip problem."""


def paused() -> dict | None:
    """{"until": local time text, "msg": ...} while uploads are paused, else None."""
    from datetime import datetime, timezone
    try:
        p = json.loads(PAUSE.read_text(encoding="utf-8"))
        until = datetime.fromisoformat(p["until"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if until <= datetime.now(timezone.utc):
        return None
    when = until.astimezone().strftime("%a %d %b %H:%M")
    return {"until": when, "msg": f"YouTube's daily upload limit is reached. Uploads are paused until {when}; "
                                  "clips wait in the queue and nothing is lost."}


def _pause(reason: str) -> str:
    from datetime import datetime, timedelta, timezone
    until = datetime.now(timezone.utc) + timedelta(hours=PAUSE_HOURS)
    PAUSE.write_text(json.dumps({"until": until.isoformat(timespec="seconds"), "reason": reason[:300]}), encoding="utf-8")
    return paused()["msg"]
AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPES = ("https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly "
          "https://www.googleapis.com/auth/yt-analytics.readonly")  # analytics: run --login once more after the upgrade
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"


def _form(data: dict) -> dict:
    """Token endpoint call with a form body (secrets stay out of URLs and error messages)."""
    import requests
    r = requests.post(TOKEN_URL, data=data, timeout=60)
    if r.status_code >= 400:
        raise ClipperError(f"Google sign-in error HTTP {r.status_code}: {r.json().get('error_description', r.text[:200])}")
    return r.json()


def _client() -> tuple[str, str]:
    how = "Google Cloud -> Credentials -> OAuth client ID (Desktop app). See clipper/publish_youtube.py."
    return require_env("YT_CLIENT_ID", how), require_env("YT_CLIENT_SECRET", how)


def login(token_file: Path | None = None, login_hint: str = "") -> None:
    """Browser sign-in (PKCE, loopback). You type your password into Google, never into this tool.
    token_file: where this channel's sign-in is kept (default: the old app's one channel). login_hint: the
    channel's Google account, so the account chooser shows the right one first."""
    token_file = token_file or TOKEN
    cid, secret = _client()
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state, got = secrets.token_urlsafe(16), {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get("state") == state:
                got.update(q)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Clipper Army: YouTube connected. You can close this tab.")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    redirect = f"http://127.0.0.1:{srv.server_port}"
    url = AUTH + "?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": SCOPES, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256", "access_type": "offline",
        "prompt": "select_account consent", **({"login_hint": login_hint} if login_hint else {})})
    print(f"  opening the Google sign-in page (if it doesn't open, paste this into your browser):\n  {url}\n")
    webbrowser.open(url)
    t = threading.Thread(target=lambda: [srv.handle_request() for _ in range(5) if "code" not in got and "error" not in got])
    t.start()
    t.join(timeout=300)
    srv.server_close()
    if "code" not in got:
        raise ClipperError(f"YouTube sign-in didn't finish ({got.get('error', 'timed out')})")
    tok = _form({"code": got["code"], "client_id": cid, "client_secret": secret, "redirect_uri": redirect,
                 "grant_type": "authorization_code", "code_verifier": verifier})
    if not tok.get("refresh_token"):
        raise ClipperError("Google gave no refresh token; run --login again")
    token_file.parent.mkdir(parents=True, exist_ok=True)
    token_file.write_text(json.dumps({"refresh_token": tok["refresh_token"]}), encoding="utf-8")
    ch = http_json("GET", "https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                   headers={"Authorization": f"Bearer {tok['access_token']}"}).get("items", [])
    print(f"  connected: {ch[0]['snippet']['title'] if ch else 'your channel'} (login saved in {token_file})")


def _access() -> str:
    if not TOKEN.exists():
        raise ClipperError("YouTube not connected: run  python -m clipper publish-youtube --login")
    cid, secret = _client()
    rt = json.loads(TOKEN.read_text(encoding="utf-8"))["refresh_token"]
    return _form({"client_id": cid, "client_secret": secret, "refresh_token": rt,
                  "grant_type": "refresh_token"})["access_token"]


def upload_short(video: str | Path, title: str, description: str, *, thumbnail: str | Path | None = None,
                 privacy: str = "public", tags: list[str] | None = None, category: str = "20",
                 publish_at=None) -> dict:
    """Resumable upload, then the custom thumbnail (needs a phone-verified channel; skipped with a note if refused)."""
    import requests
    token = _access()
    from .styles import tidy_punct
    title = tidy_punct(title)
    meta = {"snippet": {"title": title[:100], "description": description[:5000], "tags": tags or [],
                        "categoryId": category},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    if publish_at is not None:  # YouTube makes it public at this minute (only allowed while private)
        meta["status"].update(privacyStatus="private",
                              publishAt=publish_at.strftime("%Y-%m-%dT%H:%M:%SZ") if hasattr(publish_at, "strftime") else str(publish_at))
    data = Path(video).read_bytes()
    r = requests.post(f"{UPLOAD}/videos", params={"uploadType": "resumable", "part": "snippet,status"}, json=meta,
                      headers={"Authorization": f"Bearer {token}", "X-Upload-Content-Type": "video/mp4",
                               "X-Upload-Content-Length": str(len(data))}, timeout=60)
    if r.status_code >= 400:
        if "uploadLimitExceeded" in r.text or "exceeded the number of videos" in r.text:
            raise UploadLimit(_pause(r.text))
        raise ClipperError(f"YouTube upload refused: HTTP {r.status_code} {r.text[:300]}")
    for attempt in range(4):
        up = requests.put(r.headers["Location"], data=data, timeout=1800,
                          headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4"})
        if up.status_code < 500:
            break
        time.sleep(5 * 2 ** attempt)
    if up.status_code >= 400:
        raise ClipperError(f"YouTube upload failed: HTTP {up.status_code} {up.text[:300]}")
    vid = up.json()
    out = {"id": vid["id"], "url": f"https://youtube.com/shorts/{vid['id']}",
           "privacy": vid.get("status", {}).get("privacyStatus"), "thumbnail": None}
    if thumbnail and Path(thumbnail).exists():
        t = requests.post(f"{UPLOAD}/thumbnails/set", params={"videoId": vid["id"]}, data=Path(thumbnail).read_bytes(),
                          headers={"Authorization": f"Bearer {token}", "Content-Type": "image/jpeg"}, timeout=120)
        out["thumbnail"] = "set" if t.status_code < 400 else f"refused ({t.status_code}: verify your phone in Studio)"
    out["publish_at"] = vid.get("status", {}).get("publishAt")
    if publish_at is not None and not out["publish_at"]:
        out["note"] = "YouTube did not keep the scheduled time: check it in YouTube Studio"
    elif publish_at is None and out["privacy"] != privacy:
        out["note"] = f"YouTube made it {out['privacy']} (unaudited API project, see the file header)"
    return out


def add_args(p) -> None:
    p.add_argument("--login", action="store_true", help="connect your channel (browser sign-in, once)")
    p.add_argument("--video", help="upload this file")
    p.add_argument("--title", default="")
    p.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    p.add_argument("--yes", action="store_true", help="really upload (otherwise just check the login)")


def run(args):
    if args.login:
        return login()
    if not args.yes or not args.video:
        _access()
        print("  YouTube login works. To post: python -m clipper autopost --yes  (or --video FILE --title ... --yes)")
        return None
    res = upload_short(args.video, args.title or Path(args.video).stem, "", privacy=args.privacy)
    print(f"  uploaded -> {res}")
    return res


def update_title(video_id: str, title: str) -> None:
    """Change the title of an uploaded (e.g. scheduled) video. 51 quota units. The on-screen text can't
    be changed after upload: that needs a new render and a new upload."""
    from .styles import tidy_punct
    h = {"Authorization": f"Bearer {_access()}"}
    got = http_json("GET", "https://www.googleapis.com/youtube/v3/videos", params={"part": "snippet", "id": video_id},
                    headers=h).get("items") or []
    if not got:
        raise ClipperError(f"YouTube video {video_id} not found on your channel")
    sn = got[0]["snippet"]
    body = {"id": video_id, "snippet": {"title": tidy_punct(title)[:100], "categoryId": sn.get("categoryId", "20"),
                                        "description": sn.get("description", ""), "tags": sn.get("tags", [])}}
    http_json("PUT", "https://www.googleapis.com/youtube/v3/videos", params={"part": "snippet"}, json_body=body, headers=h)


def stats(video_ids: list[str]) -> dict[str, dict]:
    """Views / likes / comments for your uploads (works for private videos too, through your login)."""
    if not video_ids:
        return {}
    data = http_json("GET", "https://www.googleapis.com/youtube/v3/videos",
                     params={"part": "statistics", "id": ",".join(video_ids[:50])},
                     headers={"Authorization": f"Bearer {_access()}"})
    return {v["id"]: {"views": int(v["statistics"].get("viewCount", 0)), "likes": int(v["statistics"].get("likeCount", 0)),
                      "comments": int(v["statistics"].get("commentCount", 0))} for v in data.get("items", [])}


def analytics(video_ids: list[str], start: str = "2026-01-01") -> dict[str, dict]:
    """Watch-time numbers from the YouTube Analytics API (free, same login, needs the yt-analytics scope:
    run `python -m clipper publish-youtube --login` once after this upgrade). {} if not allowed yet."""
    if not video_ids:
        return {}
    import datetime as _dt
    try:
        data = http_json("GET", "https://youtubeanalytics.googleapis.com/v2/reports",
                         params={"ids": "channel==MINE", "startDate": start,
                                 "endDate": _dt.date.today().isoformat(), "dimensions": "video",
                                 "metrics": "views,averageViewDuration,averageViewPercentage,shares,likes,subscribersGained",
                                 "filters": "video==" + ",".join(video_ids[:200])},
                         headers={"Authorization": f"Bearer {_access()}"}, retries=0)
    except ClipperError as e:
        print(f"  YouTube Analytics not available ({str(e)[:80]}): run publish-youtube --login again")
        return {}
    cols = [c["name"] for c in data.get("columnHeaders", [])]
    return {r[0]: dict(zip(cols[1:], r[1:])) for r in data.get("rows", []) or []}


def retention_curve(video_id: str, start: str = "2026-01-01") -> list[tuple[float, float]]:
    """[(share of the video 0.01..1.0, viewers still watching as a ratio)] from YouTube Analytics
    (audienceWatchRatio by elapsedVideoTimeRatio, one video per call). [] if not available yet."""
    import datetime as _dt
    try:
        data = http_json("GET", "https://youtubeanalytics.googleapis.com/v2/reports",
                         params={"ids": "channel==MINE", "startDate": start, "endDate": _dt.date.today().isoformat(),
                                 "dimensions": "elapsedVideoTimeRatio", "metrics": "audienceWatchRatio",
                                 "filters": f"video=={video_id}"},
                         headers={"Authorization": f"Bearer {_access()}"}, retries=0)
    except ClipperError:
        return []
    return [(float(r[0]), float(r[1])) for r in data.get("rows", []) or []]
