"""Instagram Reels as separate steps the ledger remembers: make container -> send file -> (Meta processes) -> publish.

Root cause of the old ProcessingFailedError handling: one call made the container, sent the file, then blocked up to
15 minutes polling, and anything unexpected was retried as a whole, which could post twice or never. Now each step
is one short call, its result is saved, and the next tick continues from it: a slow Meta is simply polled again later.
Meta answers ProcessingFailedError on longer Reels but often processes them anyway (Meta bug since mid-Nov 2026), so
that answer moves the post to "processing", never to a re-send. Only Meta's own status ERROR (nothing published)
allows a fresh container.
"""
from __future__ import annotations

import re
from pathlib import Path

from clipper import publish_instagram as ig
from clipper.common import ClipperError, env, require_env

from .blame import blame

MAX_TAGS = 5  # Instagram's own limit per post; YouTube and Facebook get the whole list


def five_tags(caption: str) -> str:
    """The caption with only its first five hashtags: descriptions put the most specific ones first."""
    seen = 0

    def keep(m):
        nonlocal seen
        seen += 1
        return m[0] if seen <= MAX_TAGS else ""
    return re.sub(r"[ \t]*(?<!\w)#\w+", keep, caption)


class Client:
    """One Instagram account. Each channel posts to its own account (20 Dec: Plot Twist Daily got one): channels.json
    "account": "STORY" reads IG_ACCESS_TOKEN_STORY and IG_USER_ID_STORY from .env; no "account" is ChatClipIt's
    original IG_ACCESS_TOKEN / IG_USER_ID."""

    def __init__(self, suffix: str = ""):
        self.suffix = suffix

    def token(self) -> str:
        if not self.suffix:
            return ig.token()
        return require_env(f"IG_ACCESS_TOKEN_{self.suffix}", "this channel's Page token with instagram_content_publish")

    def account(self) -> str:
        if not self.suffix:
            return require_env("IG_USER_ID", "Your Instagram professional account ID (see README).")
        return require_env(f"IG_USER_ID_{self.suffix}", "this channel's Instagram professional account ID")

    def room(self) -> tuple[int, int | None]:
        """(posts used in the last 24 h, Meta's live limit) from content_publishing_limit."""
        q = ig.quota(self.account(), self.token())
        return int(q.get("quota_usage", 0)), (q.get("config") or {}).get("quota_total")

    def create(self, caption: str, *, ai_label: bool, trial: bool, link: str = "") -> str:
        """A resumable Reels container. ai_label: Instagram's 'AI info' label (required since 2 Dec 2026 on realistic
        AI voices; is_ai_generated is in the publishing API since 22 Jun 2026). thumb_offset: the title card, shown
        from the first frame, is the cover (Avles 17 Dec). link: Meta fetches the file from there, no send() needed."""
        from clipper.styles import tidy_punct
        params = {"media_type": "REELS", "upload_type": "resumable", "caption": tidy_punct(five_tags(caption)),
                  "share_to_feed": "true", "thumb_offset": "300", "access_token": self.token()}
        if link:
            del params["upload_type"]
            params["video_url"] = link
        if ai_label:
            params["is_ai_generated"] = "true"
        if trial:
            params["trial_params"] = '{"graduation_strategy":"SS_PERFORMANCE"}'
        try:
            return ig._call("POST", f"{ig.graph()}/{self.account()}/media", params=params, retries=0)["id"]
        except ig.ReconnectNeeded:
            raise
        except ClipperError as e:
            # an outage or account block is not Instagram saying no to trials: it is retried as it is
            raise (ig.TrialRefused(str(e)) if trial and blame(str(e)) == "item" else e) from e

    def send(self, container: str, video: Path) -> str:
        """Upload the file into the container. 'sent' normally; 'processing_failed' for Meta's ProcessingFailedError
        (the file arrived; its status decides)."""
        import requests
        tok = self.token()
        uri = f"https://rupload.facebook.com/ig-api-upload/{env('IG_GRAPH_VERSION', 'v25.0')}/{container}"
        size = video.stat().st_size
        try:
            with open(video, "rb") as f:
                r = requests.post(uri, data=f, timeout=900, headers={"Authorization": f"OAuth {tok}", "offset": "0",
                                                                     "file_size": str(size)})
        except requests.RequestException as e:
            # "network error" makes blame() call it an outage: retried later without using one of the Reel's tries
            raise ClipperError(f"Instagram upload: network error ({type(e).__name__})") from e
        if r.status_code < 400:
            return "sent"
        if ig.EXPIRED.search(r.text):
            raise ig.ReconnectNeeded(ig.FIX)
        if "ProcessingFailedError" in r.text:
            return "processing_failed"
        raise ClipperError(f"Instagram upload failed: HTTP {r.status_code} {r.text[:300]}")

    def state(self, container: str) -> tuple[str, str]:
        """(status_code, detail): IN_PROGRESS, FINISHED, ERROR, EXPIRED or PUBLISHED."""
        st = ig._call("GET", f"{ig.graph()}/{container}", params={"fields": "status_code,status",
                                                                   "access_token": self.token()}, retries=1)
        return st.get("status_code") or "", str(st.get("status") or "")

    def publish(self, container: str, caption: str = "") -> str:  # caption: set at create on Instagram
        """Publish a FINISHED container. retries=0: a repeated publish after a timeout could post twice."""
        return ig._call("POST", f"{ig.graph()}/{self.account()}/media_publish",
                        params={"creation_id": container, "access_token": self.token()}, retries=0)["id"]

    def permalink(self, media_id: str) -> str:
        try:
            return ig._call("GET", f"{ig.graph()}/{media_id}", params={"fields": "permalink",
                                                                       "access_token": self.token()}).get("permalink") or ""
        except ClipperError:  # it is published; the link is only for the dashboard and is read again by `collect`
            return ""


    def stats(self, media_id: str) -> dict:
        """A Reel's own counters with this channel's own key (27 Dec). The old call (clipper's stats) asked with
        ChatClipIt's key and failed on every account with "(#100) Tried accessing nonexisting field (like_count)",
        which Meta answers when the id is not an Instagram post (for example a Facebook video id). That answer is
        passed on as it is, so collect() can stop asking for that post."""
        got = ig._call("GET", f"{ig.graph()}/{media_id}", params={
            "fields": "like_count,comments_count,media_product_type", "access_token": self.token()}, retries=1)
        out = {"likes": got.get("like_count"), "comments": got.get("comments_count")}
        try:  # views, shares and saves come from insights; a metric Meta renamed must not lose the counts above
            ins = ig._call("GET", f"{ig.graph()}/{media_id}/insights", params={
                "metric": "views,reach,shares,saved,ig_reels_avg_watch_time", "access_token": self.token()}, retries=1)
            val = {m["name"]: (m.get("values") or [{}])[0].get("value") for m in ins.get("data", [])}
            out.update({"views": val.get("views"), "reach": val.get("reach"), "shares": val.get("shares"),
                        "saves": val.get("saved"), "avg_watch_ms": val.get("ig_reels_avg_watch_time")})
        except ClipperError as e:
            out["insights_error"] = str(e)[:200]
        return out


def client(conf: dict) -> Client:
    return Client(conf.get("account", ""))


def write_env(env_file: Path, pairs: list[tuple[str, str]]) -> None:
    """Set each KEY=value in .env (replace or append) and in this process. Prints nothing."""
    import os
    import re
    text = env_file.read_text(encoding="utf-8")
    for key, val in pairs:
        line = f"{key}={val}"
        text, n = re.subn(rf"(?m)^{key}=.*$", lambda _: line, text)
        if not n:
            text = text.rstrip("\n") + f"\n{line}\n"
        os.environ[key] = val
    env_file.write_text(text, encoding="utf-8")


def setup(suffix: str, env_file: Path, handle: str = "") -> str:
    """After Avles pastes a Graph Explorer Page token as IG_ACCESS_TOKEN_<SUFFIX> in .env: swap it for a Page token
    that doesn't expire, find the linked Instagram account, and write both back to .env. Prints no token."""
    import re
    app_id, secret = require_env("IG_APP_ID", "Meta app ID"), require_env("IG_APP_SECRET", "Meta app secret")
    short = require_env(f"IG_ACCESS_TOKEN_{suffix}", "paste the Page token from Graph API Explorer into .env")
    ex = ig._call("GET", f"{ig.graph()}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret, "fb_exchange_token": short})
    tok = ex["access_token"]
    try:  # a Page token: the Page itself
        me = ig._call("GET", f"{ig.graph()}/me", params={"fields": "name,instagram_business_account{username}",
                                                          "access_token": tok})
    except ClipperError as e:
        if "nonexisting field" not in str(e):
            raise
        # a user token (Graph Explorer's default): its Pages' tokens, made from a long-lived login, don't expire
        pages = ig._call("GET", f"{ig.graph()}/me/accounts", params={
            "fields": "name,access_token,instagram_business_account{username}", "access_token": tok}).get("data", [])
        pages = [p for p in pages if (p.get("instagram_business_account") or {}).get("id")]
        pick = [p for p in pages if p["instagram_business_account"].get("username") == handle] if handle else pages
        if len(pick) != 1:
            names = ", ".join(p["instagram_business_account"].get("username", "?") for p in pages) or "none"
            raise ClipperError(f"name the Instagram handle to connect (ig-setup {suffix} <handle>); linked: {names}")
        me, tok = pick[0], pick[0]["access_token"]
    acct = me.get("instagram_business_account") or {}
    if not acct.get("id"):
        raise ClipperError(f"the Page '{me.get('name')}' has no Instagram linked: Page Settings -> Linked accounts")
    dbg = ig._call("GET", f"{ig.graph()}/debug_token", params={"input_token": tok, "access_token": f"{app_id}|{secret}"})
    exp = (dbg.get("data") or {}).get("expires_at") or 0
    write_env(env_file, [(f"IG_ACCESS_TOKEN_{suffix}", tok), (f"IG_USER_ID_{suffix}", acct["id"])])
    Client(suffix).room()  # proves the token can publish-check this account
    return f"@{acct.get('username')} on Page '{me.get('name')}', token expires {'never' if not exp else exp}"
