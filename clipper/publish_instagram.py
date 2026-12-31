"""OPTIONAL: publish Reels to YOUR Instagram professional account with Meta's official API.

Route: "Instagram API with Facebook Login for Business" — the route Meta documents for uploading a
LOCAL file (resumable upload to rupload.facebook.com). It needs: an Instagram Business/Creator
account linked to a Facebook Page, a Meta app with the Instagram content-publishing permission,
and a long-lived user token. Meta caps API publishing per account per 24 h (its docs say 100 in
one place and 50 in another), so the live quota is checked before every post.

Test with ONE post first. If anything here disagrees with Meta's current docs, the docs win:
https://developers.facebook.com/docs/instagram-platform/content-publishing/
"""
from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from .common import DATA_DIR, ClipperError, env, http_json, read_json, require_env, write_json

# The working token per Instagram account, made by `publish-instagram --refresh-token` (panel: Check Instagram).
# A Page token made from a long-lived login doesn't expire; a long-lived user token lasts ~60 days.
TOKEN_FILE = DATA_DIR / "instagram_token.json"
EXPIRED = re.compile(r"Error validating access token|Session has expired|has been invalidated|\"code\":\s*190", re.I)
FIX = ("Instagram login expired. Fix: Meta Graph API Explorer -> pick your app -> Generate Access Token "
       "(instagram_basic, instagram_content_publish, pages_show_list, pages_read_engagement, business_management) "
       "-> put it in .env as IG_ACCESS_TOKEN -> press Check Instagram in the panel.")


class ReconnectNeeded(ClipperError):
    """The Instagram token is dead: retrying won't help until you log in again."""


class TrialRefused(ClipperError):
    """Instagram would not create a Trial Reel: nothing was posted, so a normal reel is safe to try."""


def _now() -> int:
    return int(time.time())


def _cache() -> dict:
    try:
        return read_json(TOKEN_FILE)
    except (OSError, ValueError):
        return {}


def _fp() -> str:
    """Short fingerprint of the .env token, so a NEW token in .env clears an old 'expired' state."""
    return hashlib.sha256((env("IG_ACCESS_TOKEN") or "").encode()).hexdigest()[:12]


def _save(ig_id: str, **kw) -> None:
    c = _cache()
    c[ig_id] = {**(c.get(ig_id) or {}), **kw, "checked_at": _now()}
    write_json(TOKEN_FILE, c)


def token() -> str:
    """The saved long-lived token for this account if it still works, else IG_ACCESS_TOKEN from .env."""
    e = _cache().get(env("IG_USER_ID") or "") or {}
    if e.get("token") and not e.get("error") and not (e.get("expires_at") and e["expires_at"] < _now()):
        return e["token"]
    return require_env("IG_ACCESS_TOKEN", "Long-lived token with instagram_content_publish (see README).")


def _call(method: str, url: str, **kw):
    """http_json, but a dead token becomes ReconnectNeeded (and is remembered for the panel banner)."""
    try:
        return http_json(method, url, **kw)
    except ClipperError as e:
        if EXPIRED.search(str(e)) and not isinstance(e, ReconnectNeeded):
            if env("IG_USER_ID"):
                _save(env("IG_USER_ID"), error="expired", error_msg=str(e)[:200], src=_fp())
            raise ReconnectNeeded(FIX) from e
        raise


def status() -> dict:
    """For the panel (no network): ok / expires soon / expired, from the last check or post."""
    ig = env("IG_USER_ID") or ""
    e = _cache().get(ig) or {}
    if not ig or not env("IG_ACCESS_TOKEN"):
        return {"state": "missing"}
    if e.get("src") and e["src"] != _fp():
        return {"state": "unchecked", "msg": "New Instagram token found in .env: press Check Instagram once."}
    if e.get("error"):
        return {"state": "expired", "msg": FIX}
    if not e.get("token"):
        return {"state": "unchecked", "msg": "Press Check Instagram once: it swaps your token for a long-lasting one."}
    exp = e.get("expires_at")
    if exp:
        days = (exp - _now()) / 86400
        if days < 0:
            return {"state": "expired", "msg": FIX}
        if days < 7:
            return {"state": "soon", "days": round(days, 1), "msg": f"Instagram login expires in {days:.0f} days: "
                    "press Check Instagram (or make a new token if that fails)."}
        return {"state": "ok", "days": round(days), "kind": e.get("kind")}
    return {"state": "ok", "days": None, "kind": e.get("kind")}


def refresh() -> dict:
    """Swap IG_ACCESS_TOKEN (short or long) for the longest-lasting token Meta gives, check it, save it."""
    ig = require_env("IG_USER_ID", "see README")
    app_id = require_env("IG_APP_ID", "Meta app dashboard -> App settings -> Basic -> App ID (put it in .env)")
    secret = require_env("IG_APP_SECRET", "Meta app dashboard -> App settings -> Basic -> App secret (put it in .env)")
    src = require_env("IG_ACCESS_TOKEN", "see README")
    ex = _call("GET", f"{graph()}/oauth/access_token", params={"grant_type": "fb_exchange_token", "client_id": app_id,
                                                               "client_secret": secret, "fb_exchange_token": src})
    best, kind = ex["access_token"], "user (about 60 days)"
    try:  # a Page token made from a long-lived login doesn't expire
        pages = _call("GET", f"{graph()}/me/accounts", params={"fields": "access_token,instagram_business_account",
                                                               "access_token": best}, retries=1)
        for p in pages.get("data", []):
            if (p.get("instagram_business_account") or {}).get("id") == ig and p.get("access_token"):
                best, kind = p["access_token"], "page (no expiry)"
    except ClipperError as e:
        print(f"  page token not available ({str(e)[:120]}), using the 60-day token")
    exp = None
    try:
        dbg = _call("GET", f"{graph()}/debug_token", params={"input_token": best, "access_token": f"{app_id}|{secret}"},
                    retries=1).get("data", {})
        exp = dbg.get("expires_at") or None  # 0 = never
    except ClipperError:
        exp = _now() + int(ex.get("expires_in") or 0) if ex.get("expires_in") else None
    q = quota(ig, best)  # proves the token can reach this Instagram account
    _save(ig, token=best, kind=kind, expires_at=exp, error=None, error_msg=None, src=_fp())
    when = datetime.fromtimestamp(exp, timezone.utc).strftime("%d %b %Y") if exp else "never"
    print(f"  Instagram OK: {kind} token saved, expires {when}. Quota: {q}")
    return status()


def graph() -> str:
    return f"https://graph.facebook.com/{env('IG_GRAPH_VERSION', 'v25.0')}"


def quota(ig_id: str, token: str) -> dict:
    data = _call("GET", f"{graph()}/{ig_id}/content_publishing_limit",
                     params={"fields": "quota_usage,config", "access_token": token}).get("data", [{}])
    return data[0] if data else {}


def publish_reel(video: str | Path, caption: str, *, wait_s: int = 900, cover_ms: int | None = None,
                 trial: bool = False) -> dict:
    """trial=True: a Trial Reel shown to non-followers first, auto-shared to followers if it performs
    (graduation_strategy SS_PERFORMANCE). If the account can't post trials, it posts a normal Reel."""
    if trial:
        try:
            return _publish(video, caption, wait_s, cover_ms, trial=True)
        except TrialRefused as e:  # only then: any later error may mean it was posted, and must not post twice
            print(f"  trial reel refused ({str(e)[:120]}), posting a normal reel")
    return _publish(video, caption, wait_s, cover_ms, trial=False)


def _publish(video, caption: str, wait_s: int, cover_ms: int | None, trial: bool) -> dict:
    from .styles import tidy_punct
    caption = tidy_punct(caption)
    import requests
    ig_id = require_env("IG_USER_ID", "Your Instagram professional account ID (see README → Instagram auto-publish).")
    tok = token()
    q = quota(ig_id, tok)
    total = (q.get("config") or {}).get("quota_total")
    if total is not None and q.get("quota_usage", 0) >= total:
        raise ClipperError(f"Instagram publishing quota used up ({q['quota_usage']}/{total} in 24 h)")
    try:
        c = _call("POST", f"{graph()}/{ig_id}/media", params={
            "media_type": "REELS", "upload_type": "resumable", "caption": caption, "share_to_feed": "true",
            "access_token": tok, **({"thumb_offset": str(int(cover_ms))} if cover_ms is not None else {}),
            **({"trial_params": '{"graduation_strategy":"SS_PERFORMANCE"}'} if trial else {})})
    except ReconnectNeeded:
        raise
    except ClipperError as e:
        raise (TrialRefused(str(e)) if trial else e) from e
    cid = c["id"]
    uri = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{env('IG_GRAPH_VERSION', 'v25.0')}/{cid}"
    data = Path(video).read_bytes()
    r = requests.post(uri, data=data, timeout=900, headers={"Authorization": f"OAuth {tok}", "offset": "0",
                                                            "file_size": str(len(data))})
    if r.status_code >= 400:
        if EXPIRED.search(r.text):
            _save(ig_id, error="expired", error_msg=r.text[:200])
            raise ReconnectNeeded(FIX)
        if "ProcessingFailedError" not in r.text:
            raise ClipperError(f"Instagram upload failed: HTTP {r.status_code} {r.text[:300]}")
        # Meta bug since mid-Nov 2026: reels over ~30 s get this 400 but often still process.
        # Never re-send to the same container; wait for its status below instead (Meta forum, 16 Nov).
        print(f"  upload answered {r.status_code} ProcessingFailedError - waiting to see if Instagram processes it anyway")
    deadline = time.time() + wait_s
    while True:
        st = _call("GET", f"{graph()}/{cid}", params={"fields": "status_code,status", "access_token": tok})
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED") or time.time() > deadline:
            raise ClipperError(f"Instagram processing ended with {code}: {st.get('status')}")
        time.sleep(20)
    # retries=0: a retried publish after a 5xx can post the reel twice
    pub = _call("POST", f"{graph()}/{ig_id}/media_publish", params={"creation_id": cid, "access_token": tok},
                retries=0)
    link = None
    try:  # it IS posted now: never raise from here on, or autopost would post it again
        if (_cache().get(ig_id) or {}).get("error"):  # a new token in .env worked: clear the red banner
            _save(ig_id, error=None, error_msg=None, token=tok, kind="from .env (press Check Instagram)", expires_at=None)
        link = _call("GET", f"{graph()}/{pub['id']}", params={"fields": "permalink", "access_token": tok}).get("permalink")
    except (ClipperError, OSError) as e:
        print(f"  posted (id {pub['id']}), but the link lookup failed: {str(e)[:120]}")
    return {"media_id": pub["id"], "permalink": link, "trial": trial}


def stats(media_id: str) -> dict:
    """Public counters (always available) + insights (if the token allows; names change, so best effort)."""
    tok = token()
    out = _call("GET", f"{graph()}/{media_id}", params={"fields": "like_count,comments_count",
                                                             "access_token": tok})
    res = {"likes": out.get("like_count"), "comments": out.get("comments_count")}
    try:
        ins = _call("GET", f"{graph()}/{media_id}/insights", params={"metric": "views,reach,saved,shares",
                                                                         "access_token": tok}, retries=0)
        res.update({d["name"]: (d.get("values") or [{}])[0].get("value") for d in ins.get("data", [])})
    except ClipperError:
        pass
    try:  # rewatch signal (Pause Challenge dossier): average watch time vs clip length. Separate call: if Meta
        # renames it, the main numbers above still arrive.
        ins = _call("GET", f"{graph()}/{media_id}/insights", params={"metric": "ig_reels_avg_watch_time",
                                                                         "access_token": tok}, retries=0)
        for d in ins.get("data", []):
            res["avg_watch_ms"] = (d.get("values") or [{}])[0].get("value")
    except ClipperError:
        pass
    return res


def add_args(p) -> None:
    p.add_argument("--next", action="store_true", help="publish the next approved clip (same as autopost --platform instagram)")
    p.add_argument("--video", help="publish this file")
    p.add_argument("--caption", default="", help="caption for --video")
    p.add_argument("--yes", action="store_true", help="really publish (otherwise dry run)")
    p.add_argument("--refresh-token", action="store_true",
                   help="swap IG_ACCESS_TOKEN for a long-lasting token and check it (needs IG_APP_ID + IG_APP_SECRET)")


def run(args):
    if getattr(args, "refresh_token", False):
        return refresh()
    if not args.yes:
        print("  dry run: add --yes to publish. Checking credentials and quota only.")
        ig_id = require_env("IG_USER_ID", "see README")
        print(f"  quota: {quota(ig_id, token())}")
        return None
    if args.video:
        res = publish_reel(args.video, args.caption)
        print(f"  published -> {res['permalink']}")
        return res
    from .autopost import run_once  # approval, QA, queue lock and retries all live there
    return run_once(True, "public", ("instagram",))
