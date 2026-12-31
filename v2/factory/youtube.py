"""YouTube for one channel: its own sign-in file, upload with a scheduled publish time, upload list, numbers.

The old uploader kept one sign-in per process in module globals, so v2 swapped them per channel at run time.
Here each channel is its own object, so two channels can never share a login by accident.
Free official APIs only: YouTube Data API v3 (upload = 1 unit in its own 100/day bucket per project, Google quota
page 3 Dec 2026) and YouTube Analytics API (needs the yt-analytics scope at sign-in).
"""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

from clipper.common import ClipperError, http_json

from .blame import blame
from .signin import ends_in_days
from clipper import publish_youtube as old  # only its stateless pieces: client id, token form, sign-in scopes

API = "https://www.googleapis.com/youtube/v3"
ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"


class AuthBroken(ClipperError):
    """The saved sign-in no longer works (Google answers invalid_grant): only a new sign-in fixes it."""


class Refused(ClipperError):
    """YouTube refused to start the upload: nothing was created on the channel."""


class UploadLimit(Refused):
    """The channel's own daily upload limit (uploadLimitExceeded)."""


class Blocked(ClipperError):
    """The upload could not start for a reason that is not this video's: an outage, a dropped connection, a spent
    API quota (quota=True) or a channel-wide 401/403. Nothing was created; the video keeps all its tries."""
    def __init__(self, msg: str, quota: bool = False):
        super().__init__(msg)
        self.quota = quota


class Channel:
    def __init__(self, token_file: Path):
        self.token_file = token_file
        self._token: str | None = None
        self._token_until = 0.0  # Google access tokens last an hour (expires_in); refreshed 5 minutes before
        self.ends_in: float | None = None  # days until Google ends the sign-in; None = no end date (signin.py)

    def access(self) -> str:
        """A working access token. One Channel object lives for a whole tick, and a tick with a long render runs
        well past the hour Google's access token lasts: the late stages (numbers, health) then got 401 and
        showed the sign-in as broken. So the token is refreshed shortly before it ends (26 Dec)."""
        if self._token and time.time() < self._token_until:
            return self._token
        if not self.token_file.exists():
            raise AuthBroken(f"not signed in ({self.token_file.name} missing)")
        cid, secret = old._client()
        rt = json.loads(self.token_file.read_text(encoding="utf-8"))["refresh_token"]
        try:
            tok = old._form({"client_id": cid, "client_secret": secret, "refresh_token": rt,
                             "grant_type": "refresh_token"})
        except ClipperError as e:
            if "invalid_grant" in str(e) or "expired" in str(e).lower() or "revoked" in str(e).lower():
                raise AuthBroken(f"sign-in expired or revoked: {str(e)[:200]}") from e
            raise
        self._token, self.ends_in = tok["access_token"], ends_in_days(tok)
        self._token_until = time.time() + max(60, int(tok.get("expires_in") or 3600) - 300)
        return self._token

    def _h(self) -> dict:
        return {"Authorization": f"Bearer {self.access()}"}

    def channel(self) -> tuple[str, str]:
        """(id, title) of the channel this sign-in uploads to (1 unit)."""
        items = http_json("GET", f"{API}/channels", params={"part": "snippet", "mine": "true"}, headers=self._h()).get("items") or []
        return (items[0]["id"], items[0]["snippet"]["title"]) if items else ("", "no channel")

    def upload(self, video: Path, title: str, description: str, publish_at: datetime, tags: list[str],
               category: str = "24", titles: dict[str, str] | None = None) -> str:
        """Resumable upload as private with a publish time; YouTube makes it public at that minute even while
        the laptop is off. `titles` {language code: title} are shown to viewers in those languages (runbook
        R12A.4). Returns the video id."""
        import requests
        meta = {"snippet": {"title": title[:100], "description": description[:5000], "tags": tags, "categoryId": category},
                "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                           "publishAt": publish_at.strftime("%Y-%m-%dT%H:%M:%SZ")}}
        if titles:  # YouTube refuses localizations without snippet.defaultLanguage
            meta["snippet"]["defaultLanguage"] = "en"
            meta["localizations"] = {lang: {"title": t, "description": description[:5000]} for lang, t in titles.items()}
        size = video.stat().st_size
        try:
            r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
                              params={"uploadType": "resumable", "part": ",".join(meta)}, json=meta, timeout=60,
                              headers={**self._h(), "X-Upload-Content-Type": "video/mp4",
                                       "X-Upload-Content-Length": str(size)})
        except requests.RequestException as e:
            raise Blocked(f"Network error starting the upload: {e}") from e
        if r.status_code >= 400:
            if "uploadLimitExceeded" in r.text or "exceeded the number of videos" in r.text:
                raise UploadLimit(r.text[:300])
            msg = f"YouTube refused the upload: HTTP {r.status_code} {r.text[:300]}"
            whose = blame(msg)
            if whose != "item":
                raise Blocked(msg, quota="quotaexceeded" in r.text.lower())
            raise Refused(msg)
        try:
            with open(video, "rb") as f:
                up = requests.put(r.headers["Location"], data=f, timeout=1800,
                                  headers={**self._h(), "Content-Type": "video/mp4"})
        except requests.RequestException as e:
            # the file may or may not have arrived: a ClipperError keeps the post 'uploading', and _reconcile settles
            # it from the channel's own upload list on a later tick (before, the raw network error stopped the stage)
            raise ClipperError(f"Network error during the upload (YouTube may have it): {type(e).__name__}") from e
        if up.status_code >= 400:
            raise ClipperError(f"YouTube upload failed: HTTP {up.status_code} {up.text[:300]}")
        return up.json()["id"]

    def thumbnail(self, video_id: str, image: Path) -> None:
        """Custom thumbnail (needs a phone-verified channel). Raises ClipperError when YouTube says no."""
        import requests
        try:
            with open(image, "rb") as f:
                r = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": video_id},
                                  data=f, timeout=120, headers={**self._h(), "Content-Type": "image/jpeg"})
        except requests.RequestException as e:
            raise ClipperError(f"thumbnail not sent: network error {type(e).__name__}") from e
        if r.status_code >= 400:
            raise ClipperError(f"thumbnail refused: HTTP {r.status_code} {r.text[:300]}")

    def recent_uploads(self, limit: int = 50) -> list[dict]:
        """[{id, title, published}] newest first, from the channel's uploads playlist (1 unit per call). Used to
        settle a crash mid-upload: if the video is there, it was uploaded and must not be uploaded again."""
        ch = http_json("GET", f"{API}/channels", params={"part": "contentDetails", "mine": "true"}, headers=self._h())
        items = ch.get("items") or []
        if not items:
            return []
        pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        got = http_json("GET", f"{API}/playlistItems", params={"part": "snippet", "playlistId": pl,
                                                               "maxResults": min(limit, 50)}, headers=self._h())
        return [{"id": i["snippet"]["resourceId"]["videoId"], "title": i["snippet"]["title"],
                 "published": i["snippet"].get("publishedAt", "")} for i in got.get("items", [])]

    def status(self, ids: list[str]) -> dict[str, dict]:
        """{id: {privacy, publish_at, views, likes, comments}} for up to 50 ids (1 unit)."""
        if not ids:
            return {}
        got = http_json("GET", f"{API}/videos", params={"part": "status,statistics", "id": ",".join(ids[:50])},
                        headers=self._h())
        return {v["id"]: {"privacy": v["status"].get("privacyStatus"), "publish_at": v["status"].get("publishAt"),
                          "views": int(v.get("statistics", {}).get("viewCount", 0)),
                          "likes": int(v.get("statistics", {}).get("likeCount", 0)),
                          "comments": int(v.get("statistics", {}).get("commentCount", 0))} for v in got.get("items", [])}

    def watch(self, video_id: str, start: str) -> tuple[dict, list[list[float]]]:
        """(totals, retention curve) from YouTube Analytics. Totals: views, averageViewDuration (s),
        averageViewPercentage, shares, likes, subscribersGained. Curve: [[share of video, audience ratio], ...]."""
        end = datetime.now().date().isoformat()
        base = {"ids": "channel==MINE", "startDate": start, "endDate": end, "filters": f"video=={video_id}"}
        tot = http_json("GET", ANALYTICS, params={**base, "metrics": "views,averageViewDuration,averageViewPercentage,"
                                                                     "shares,likes,subscribersGained"},
                        headers=self._h(), retries=1)
        cols = [c["name"] for c in tot.get("columnHeaders", [])]
        rows = tot.get("rows") or []
        totals = dict(zip(cols, rows[0])) if rows else {}
        cur = http_json("GET", ANALYTICS, params={**base, "dimensions": "elapsedVideoTimeRatio",
                                                  "metrics": "audienceWatchRatio"}, headers=self._h(), retries=1)
        return totals, [[float(r[0]), float(r[1])] for r in cur.get("rows") or []]
