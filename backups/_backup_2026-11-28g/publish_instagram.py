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

import csv
import time
from pathlib import Path

from .common import ROOT, ClipperError, env, http_json, read_json, require_env


def graph() -> str:
    return f"https://graph.facebook.com/{env('IG_GRAPH_VERSION', 'v25.0')}"


def quota(ig_id: str, token: str) -> dict:
    data = http_json("GET", f"{graph()}/{ig_id}/content_publishing_limit",
                     params={"fields": "quota_usage,config", "access_token": token}).get("data", [{}])
    return data[0] if data else {}


def publish_reel(video: str | Path, caption: str, *, wait_s: int = 900, cover_ms: int | None = None,
                 trial: bool = False) -> dict:
    """trial=True: a Trial Reel shown to non-followers first, auto-shared to followers if it performs
    (graduation_strategy SS_PERFORMANCE). If the account can't post trials, it posts a normal Reel."""
    if trial:
        try:
            return _publish(video, caption, wait_s, cover_ms, trial=True)
        except ClipperError as e:
            print(f"  trial reel refused ({str(e)[:120]}), posting a normal reel")
    return _publish(video, caption, wait_s, cover_ms, trial=False)


def _publish(video, caption: str, wait_s: int, cover_ms: int | None, trial: bool) -> dict:
    from .styles import tidy_punct
    caption = tidy_punct(caption)
    import requests
    ig_id = require_env("IG_USER_ID", "Your Instagram professional account ID (see README → Instagram auto-publish).")
    token = require_env("IG_ACCESS_TOKEN", "Long-lived token with instagram_content_publish (see README).")
    q = quota(ig_id, token)
    total = (q.get("config") or {}).get("quota_total")
    if total is not None and q.get("quota_usage", 0) >= total:
        raise ClipperError(f"Instagram publishing quota used up ({q['quota_usage']}/{total} in 24 h)")
    c = http_json("POST", f"{graph()}/{ig_id}/media", params={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption, "share_to_feed": "true",
        "access_token": token, **({"thumb_offset": str(int(cover_ms))} if cover_ms is not None else {}),
        **({"trial_params": '{"graduation_strategy":"SS_PERFORMANCE"}'} if trial else {})})
    cid = c["id"]
    uri = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{env('IG_GRAPH_VERSION', 'v25.0')}/{cid}"
    data = Path(video).read_bytes()
    r = requests.post(uri, data=data, timeout=900, headers={"Authorization": f"OAuth {token}", "offset": "0",
                                                            "file_size": str(len(data))})
    if r.status_code >= 400:
        raise ClipperError(f"Instagram upload failed: HTTP {r.status_code} {r.text[:300]}")
    deadline = time.time() + wait_s
    while True:
        st = http_json("GET", f"{graph()}/{cid}", params={"fields": "status_code,status", "access_token": token})
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED") or time.time() > deadline:
            raise ClipperError(f"Instagram processing ended with {code}: {st.get('status')}")
        time.sleep(20)
    pub = http_json("POST", f"{graph()}/{ig_id}/media_publish", params={"creation_id": cid, "access_token": token})
    link = http_json("GET", f"{graph()}/{pub['id']}", params={"fields": "permalink", "access_token": token})
    return {"media_id": pub["id"], "permalink": link.get("permalink"), "trial": trial}


def stats(media_id: str) -> dict:
    """Public counters (always available) + insights (if the token allows; names change, so best effort)."""
    token = require_env("IG_ACCESS_TOKEN", "see README")
    out = http_json("GET", f"{graph()}/{media_id}", params={"fields": "like_count,comments_count",
                                                             "access_token": token})
    res = {"likes": out.get("like_count"), "comments": out.get("comments_count")}
    try:
        ins = http_json("GET", f"{graph()}/{media_id}/insights", params={"metric": "views,reach,saved,shares",
                                                                         "access_token": token}, retries=0)
        res.update({d["name"]: (d.get("values") or [{}])[0].get("value") for d in ins.get("data", [])})
    except ClipperError:
        pass
    try:  # rewatch signal (Pause Challenge dossier): average watch time vs clip length. Separate call: if Meta
        # renames it, the main numbers above still arrive.
        ins = http_json("GET", f"{graph()}/{media_id}/insights", params={"metric": "ig_reels_avg_watch_time",
                                                                         "access_token": token}, retries=0)
        for d in ins.get("data", []):
            res["avg_watch_ms"] = (d.get("values") or [{}])[0].get("value")
    except ClipperError:
        pass
    return res


def publish_next(day_dir: Path | None = None) -> dict | None:
    """Post the next 'ready' Instagram clip in the newest posts/<date>/queue.csv (for a scheduled task)."""
    days = sorted((ROOT / "posts").glob("*/queue.csv")) if day_dir is None else [day_dir / "queue.csv"]
    for qf in reversed(days):
        rows = list(csv.DictReader(qf.open(encoding="utf-8")))
        for row in rows:
            if row["platform"] == "instagram" and row["status"] == "ready" and row["qa_passed"] == "True":
                post = read_json(Path(row["folder"]) / "post.json")
                res = publish_reel(Path(row["folder"]) / row["video"], post["files"]["instagram"]["caption"])
                row.update(status="published", posted_url=res["permalink"] or res["media_id"])
                with qf.open("w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                    w.writeheader()
                    w.writerows(rows)
                print(f"  published {row['folder']} -> {row['posted_url']}")
                return res
    print("  nothing ready to publish")
    return None


def add_args(p) -> None:
    p.add_argument("--next", action="store_true", help="publish the next ready clip from the newest queue")
    p.add_argument("--video", help="publish this file")
    p.add_argument("--caption", default="", help="caption for --video")
    p.add_argument("--yes", action="store_true", help="really publish (otherwise dry run)")


def run(args):
    if not args.yes:
        print("  dry run: add --yes to publish. Checking credentials and quota only.")
        ig_id = require_env("IG_USER_ID", "see README")
        print(f"  quota: {quota(ig_id, require_env('IG_ACCESS_TOKEN', 'see README'))}")
        return None
    if args.video:
        res = publish_reel(args.video, args.caption)
        print(f"  published -> {res['permalink']}")
        return res
    return publish_next()
