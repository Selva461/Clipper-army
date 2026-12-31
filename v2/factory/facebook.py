"""Facebook Page Reels with the same steps as factory.instagram: start (container) -> send file -> wait until the
upload is processed -> finish (publish). The Page token comes from `factory ig-setup` (the same Page that owns the
channel's Instagram), so each channel posts to its own Page. Needs pages_manage_posts on that token."""
from __future__ import annotations

from pathlib import Path

from clipper import publish_instagram as ig
from clipper.common import ClipperError, env

from .instagram import Client as _IGClient


class Client:
    def __init__(self, suffix: str = ""):
        self.ig = _IGClient(suffix)
        self._page = ""

    def token(self) -> str:
        return self.ig.token()

    def page(self) -> str:
        if not self._page:  # a Page token's /me is the Page itself
            self._page = ig._call("GET", f"{ig.graph()}/me", params={"fields": "id", "access_token": self.token()})["id"]
        return self._page

    def room(self) -> tuple[int, None]:
        return 0, None  # Facebook publishes no Reels quota number; our own per_day pace is the limit

    def create(self, caption: str, *, ai_label: bool, trial: bool) -> str:
        """Start an upload session; the caption is given at finish. ai_label/trial: no Page Reels API field."""
        return ig._call("POST", f"{ig.graph()}/{self.page()}/video_reels",
                        params={"upload_phase": "start", "access_token": self.token()}, retries=0)["video_id"]

    def send(self, container: str, video: Path) -> str:
        import requests
        uri = f"https://rupload.facebook.com/video-upload/{env('IG_GRAPH_VERSION', 'v25.0')}/{container}"
        try:
            with open(video, "rb") as f:
                r = requests.post(uri, data=f, timeout=900, headers={
                    "Authorization": f"OAuth {self.token()}", "offset": "0", "file_size": str(video.stat().st_size)})
        except requests.RequestException as e:  # an outage for blame(): no try used up
            raise ClipperError(f"Facebook upload: network error ({type(e).__name__})") from e
        if r.status_code < 400:
            return "sent"
        if ig.EXPIRED.search(r.text):
            raise ig.ReconnectNeeded(ig.FIX)
        raise ClipperError(f"Facebook upload failed: HTTP {r.status_code} {r.text[:300]}")

    def state(self, container: str) -> tuple[str, str]:
        """Facebook's phases mapped onto Instagram's codes, so one state machine serves both."""
        st = ig._call("GET", f"{ig.graph()}/{container}", params={"fields": "status", "access_token": self.token()},
                      retries=1).get("status") or {}
        phases = {k: (st.get(k) or {}).get("status") for k in ("uploading_phase", "processing_phase", "publishing_phase")}
        if st.get("video_status") == "error" or "error" in phases.values():
            return "ERROR", str(st)[:300]
        if phases["publishing_phase"] == "complete":
            return "PUBLISHED", ""
        if phases["uploading_phase"] == "complete":
            return "FINISHED", ""
        return "IN_PROGRESS", str(st.get("video_status") or "")

    def publish(self, container: str, caption: str = "", at=None) -> str:
        """retries=0: a repeated finish after a timeout could post twice. at: a time 11 min to 28 days ahead makes
        Facebook post it then by itself (laptop on or off); otherwise it goes live now."""
        import time
        from clipper.styles import tidy_punct
        when = int(at.timestamp()) if at is not None and 11 * 60 < at.timestamp() - time.time() < 28 * 86400 else 0
        ig._call("POST", f"{ig.graph()}/{self.page()}/video_reels", params={
            "upload_phase": "finish", "video_id": container, "video_state": "SCHEDULED" if when else "PUBLISHED",
            **({"scheduled_publish_time": str(when)} if when else {}),
            "description": tidy_punct(caption), "access_token": self.token()}, retries=0)
        return container

    def permalink(self, media_id: str) -> str:
        try:
            link = ig._call("GET", f"{ig.graph()}/{media_id}", params={"fields": "permalink_url",
                                                                       "access_token": self.token()}).get("permalink_url") or ""
        except ClipperError:  # published; the link is only for the dashboard
            return ""
        return link if link.startswith("http") else f"https://www.facebook.com{link}" if link else ""

    def stats(self, media_id: str) -> dict:
        """A Reel's own counters, under the names Instagram's stats use. Facebook's Reels have no like_count field;
        their numbers come from video_insights with the Page's token (needs read_insights)."""
        got = ig._call("GET", f"{ig.graph()}/{media_id}/video_insights", params={
            "metric": "fb_reels_total_plays,post_video_avg_time_watched,post_video_likes_by_reaction_type,"
                      "post_video_social_actions", "access_token": self.token()}, retries=1)
        val = {m["name"]: (m.get("values") or [{}])[0].get("value") for m in got.get("data", [])}
        social = val.get("post_video_social_actions") or {}
        return {"views": val.get("fb_reels_total_plays"), "avg_watch_ms": val.get("post_video_avg_time_watched"),
                "likes": sum((val.get("post_video_likes_by_reaction_type") or {}).values()),
                "comments": social.get("COMMENT", 0), "shares": social.get("SHARE", 0)}


def client(conf: dict) -> Client:
    return Client(conf.get("account", ""))
