"""One Facebook sign-in for every Page: the same Page tokens as before, plus read_insights so Facebook Reel
numbers can be read (23 Dec: video_insights answered 403 without it). Tokens go only to .env, never printed."""
from __future__ import annotations

import http.server
import secrets
import shutil
import time
import urllib.parse
import webbrowser
from pathlib import Path

from clipper import publish_instagram as ig
from clipper.common import ClipperError, require_env

from .instagram import write_env

SCOPES = ("instagram_basic,instagram_content_publish,instagram_manage_insights,pages_show_list,pages_read_engagement,"
          "pages_manage_posts,business_management,read_insights")
PORT = 8766  # fixed: Meta only sends the answer back to an address it knows
WAIT_S = 300


def _ask(app_id: str) -> tuple[str, str]:
    """(code, redirect address) from Facebook's own sign-in page. The password is typed into Facebook, never here."""
    state, got, redirect = secrets.token_urlsafe(16), {}, f"http://localhost:{PORT}/"

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get("state") == state:
                got.update(q)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Clipper Army got Facebook's answer. You can close this tab; My Channels shows the result.")

        def log_message(self, *a):
            pass

    with http.server.HTTPServer(("127.0.0.1", PORT), H) as srv:
        srv.timeout = 1
        webbrowser.open(f"https://www.facebook.com/{ig.graph().rsplit('/', 1)[-1]}/dialog/oauth?" + urllib.parse.urlencode({
            "client_id": app_id, "redirect_uri": redirect, "state": state, "scope": SCOPES, "auth_type": "rerequest"}))
        end = time.monotonic() + WAIT_S
        while not ("code" in got or "error" in got) and time.monotonic() < end:
            srv.handle_request()
    if "code" not in got:
        raise ClipperError(f"Facebook sign-in didn't finish ({got.get('error_description') or got.get('error', 'timed out')})")
    return got["code"], redirect


def _prove(page: dict, app_id: str, secret: str) -> None:
    """A new Page token is used only once it works: it reads its own Instagram account and carries read_insights."""
    ig._call("GET", f"{ig.graph()}/{page['instagram_business_account']['id']}", params={
        "fields": "id", "access_token": page["access_token"]})
    scopes = (ig._call("GET", f"{ig.graph()}/debug_token", params={"input_token": page["access_token"],
                        "access_token": f"{app_id}|{secret}"}).get("data") or {}).get("scopes", [])
    if "read_insights" not in scopes:
        raise ClipperError(f"Facebook's new token for {page['name']} lacks read_insights. Nothing was changed")


def sign_in(env_file: Path, suffixes: list[str]) -> str:
    """New Page tokens (with read_insights) for every Instagram account named in channels.json."""
    app_id, secret = require_env("IG_APP_ID", "Meta app ID"), require_env("IG_APP_SECRET", "Meta app secret")
    code, redirect = _ask(app_id)
    short = ig._call("GET", f"{ig.graph()}/oauth/access_token", params={
        "client_id": app_id, "client_secret": secret, "redirect_uri": redirect, "code": code})["access_token"]
    user = ig._call("GET", f"{ig.graph()}/oauth/access_token", params={  # long-lived: its Page tokens don't expire
        "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret, "fb_exchange_token": short})["access_token"]
    granted = {p["permission"] for p in ig._call("GET", f"{ig.graph()}/me/permissions", params={"access_token": user})["data"]
               if p.get("status") == "granted"}
    missing = set(SCOPES.split(",")) - granted
    if missing:
        raise ClipperError("Not every box was ticked on Facebook's page (missing: " + ", ".join(sorted(missing))
                           + "). Press the button again and allow all. Nothing was changed")
    pages = ig._call("GET", f"{ig.graph()}/me/accounts", params={
        "fields": "name,access_token,instagram_business_account", "limit": 100, "access_token": user}).get("data", [])
    by_ig = {(p.get("instagram_business_account") or {}).get("id"): p for p in pages}
    pairs, done, lost = [], [], []
    for s in suffixes:
        key = f"_{s}" if s else ""
        p = by_ig.get(require_env(f"IG_USER_ID{key}", "this account's Instagram ID"))
        if p:
            _prove(p, app_id, secret)
            pairs.append((f"IG_ACCESS_TOKEN{key}", p["access_token"]))
            done.append(p["name"])
        else:
            lost.append(s or "ChatClipIt (original)")
    if not pairs:
        raise ClipperError("That Facebook account manages none of the channels' Pages. Nothing was changed")
    backup = env_file.with_name(f".env.before-fb-login-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(env_file, backup)  # the old tokens stay recoverable
    write_env(env_file, pairs)
    return f"Facebook connected with numbers for: {', '.join(done)}" + (f". Not found: {', '.join(lost)}" if lost else "")
