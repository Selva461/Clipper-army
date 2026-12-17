"""Instagram Reels as separate steps the ledger remembers: make container -> send file -> (Meta processes) -> publish.

Root cause of the old ProcessingFailedError handling: one call made the container, sent the file, then blocked up to
15 minutes polling, and anything unexpected was retried as a whole, which could post twice or never. Now each step
is one short call, its result is saved, and the next tick continues from it: a slow Meta is simply polled again later.
Meta answers ProcessingFailedError on longer Reels but often processes them anyway (Meta bug since mid-Nov 2026), so
that answer moves the post to "processing", never to a re-send. Only Meta's own status ERROR (nothing published)
allows a fresh container.
"""
from __future__ import annotations

from pathlib import Path

from clipper import publish_instagram as ig
from clipper.common import ClipperError, env, require_env

from .blame import blame


def account() -> str:
    return require_env("IG_USER_ID", "Your Instagram professional account ID (see README).")


def room() -> tuple[int, int | None]:
    """(posts used in the last 24 h, Meta's live limit) from content_publishing_limit."""
    q = ig.quota(account(), ig.token())
    return int(q.get("quota_usage", 0)), (q.get("config") or {}).get("quota_total")


def create(caption: str, *, ai_label: bool, trial: bool) -> str:
    """A resumable Reels container. ai_label: Instagram's 'AI info' label (required since 2 Dec 2026 on realistic AI
    voices; is_ai_generated is in the publishing API since 22 Jun 2026)."""
    from clipper.styles import tidy_punct
    params = {"media_type": "REELS", "upload_type": "resumable", "caption": tidy_punct(caption),
              "share_to_feed": "true", "access_token": ig.token()}
    if ai_label:
        params["is_ai_generated"] = "true"
    if trial:
        params["trial_params"] = '{"graduation_strategy":"SS_PERFORMANCE"}'
    try:
        return ig._call("POST", f"{ig.graph()}/{account()}/media", params=params, retries=0)["id"]
    except ig.ReconnectNeeded:
        raise
    except ClipperError as e:
        # an outage or account block is not Instagram saying no to trials: it is retried as it is
        raise (ig.TrialRefused(str(e)) if trial and blame(str(e)) == "item" else e) from e


def send(container: str, video: Path) -> str:
    """Upload the file into the container. 'sent' normally; 'processing_failed' for Meta's ProcessingFailedError
    (the file arrived; its status decides)."""
    import requests
    tok = ig.token()
    uri = f"https://rupload.facebook.com/ig-api-upload/{env('IG_GRAPH_VERSION', 'v25.0')}/{container}"
    size = video.stat().st_size
    with open(video, "rb") as f:
        r = requests.post(uri, data=f, timeout=900, headers={"Authorization": f"OAuth {tok}", "offset": "0",
                                                             "file_size": str(size)})
    if r.status_code < 400:
        return "sent"
    if ig.EXPIRED.search(r.text):
        raise ig.ReconnectNeeded(ig.FIX)
    if "ProcessingFailedError" in r.text:
        return "processing_failed"
    raise ClipperError(f"Instagram upload failed: HTTP {r.status_code} {r.text[:300]}")


def state(container: str) -> tuple[str, str]:
    """(status_code, detail): IN_PROGRESS, FINISHED, ERROR, EXPIRED or PUBLISHED."""
    st = ig._call("GET", f"{ig.graph()}/{container}", params={"fields": "status_code,status",
                                                               "access_token": ig.token()}, retries=1)
    return st.get("status_code") or "", str(st.get("status") or "")


def publish(container: str) -> str:
    """Publish a FINISHED container. retries=0: a repeated publish after a timeout could post twice."""
    return ig._call("POST", f"{ig.graph()}/{account()}/media_publish",
                    params={"creation_id": container, "access_token": ig.token()}, retries=0)["id"]


def permalink(media_id: str) -> str:
    try:
        return ig._call("GET", f"{ig.graph()}/{media_id}", params={"fields": "permalink",
                                                                   "access_token": ig.token()}).get("permalink") or ""
    except ClipperError:  # it is published; the link is only for the dashboard and is read again by `collect`
        return ""
