"""One Google sign-in per channel: YouTube, YouTube Analytics and the Drive backup on the same consent page.

It used to be two pages per channel (YouTube, then Drive), and Google ended both after 7 days. The end date is
Google's rule for apps whose publishing status is "Testing", not something code can lift: once the app is published
("In production") a sign-in has no end date. Google says which one we got (`refresh_token_expires_in` is only sent
for a sign-in that will end), so `ends_in_days` is Google's answer, not our guess.
Rules read 23 Dec 2026: https://developers.google.com/identity/protocols/oauth2#expiration
"""
from __future__ import annotations

import base64
import hashlib
import http.server
import json
import secrets
import time
import urllib.parse
import webbrowser
from pathlib import Path

from clipper.common import ClipperError, http_json
from clipper import publish_youtube as old  # only its stateless pieces: client id/secret, token form, YouTube scopes

from .drive import SCOPE as DRIVE

WAIT_S = 300
SOON_DAYS = 2  # ask for a new sign-in this long before Google ends the old one, so posting never stops


def ends_in_days(token_reply: dict) -> float | None:
    """Days until Google ends this sign-in, or None when it has no end date."""
    left = token_reply.get("refresh_token_expires_in")
    return None if left is None else int(left) / 86400


def _ask(client_id: str, challenge: str, hint: str) -> tuple[str, str]:
    """(code, redirect address) from Google's own sign-in page. The password is typed into Google, never here."""
    state, got = secrets.token_urlsafe(16), {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get("state") == state:
                got.update(q)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Clipper Army got Google's answer. You can close this tab; My Channels shows the result.")

        def log_message(self, *a):
            pass

    with http.server.HTTPServer(("127.0.0.1", 0), H) as srv:
        srv.timeout = 1
        redirect = f"http://127.0.0.1:{srv.server_port}"
        webbrowser.open(old.AUTH + "?" + urllib.parse.urlencode({
            "client_id": client_id, "redirect_uri": redirect, "response_type": "code", "state": state,
            "scope": f"{old.SCOPES} {DRIVE}", "code_challenge": challenge, "code_challenge_method": "S256",
            "access_type": "offline", "prompt": "select_account consent", **({"login_hint": hint} if hint else {})}))
        end = time.monotonic() + WAIT_S
        while not ("code" in got or "error" in got) and time.monotonic() < end:
            srv.handle_request()
    if "code" not in got:
        raise ClipperError(f"Google sign-in didn't finish ({got.get('error', 'timed out')})")
    return got["code"], redirect


def _same_channel(item: dict, link: str) -> bool:
    """Is the signed-in channel the one this link points to (/channel/<id> or /@handle)?"""
    want = link.rstrip("/").rsplit("/", 1)[-1]
    return want == item["id"] or want.lower() == item["snippet"].get("customUrl", "").lower()


def sign_in(ch: dict, data: Path, hint: str = "") -> str:
    """Sign one channel in for everything and save both files the factory reads (yt_*.json, drive_yt_*.json).
    Nothing is saved when a box was left unticked or another channel was picked: the old sign-in stays."""
    cid, secret = old._client()
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    code, redirect = _ask(cid, challenge, hint)
    tok = old._form({"code": code, "client_id": cid, "client_secret": secret, "redirect_uri": redirect,
                     "grant_type": "authorization_code", "code_verifier": verifier})
    if not tok.get("refresh_token"):
        raise ClipperError("Google gave no lasting sign-in; press the button again")
    missing = {*old.SCOPES.split(), DRIVE} - set(tok.get("scope", "").split())
    if missing:
        raise ClipperError("Not every box was ticked on Google's page (missing: "
                           + ", ".join(sorted(s.rsplit("/", 1)[-1] for s in missing)) + "). Press the button again and tick all")
    items = http_json("GET", "https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                      headers={"Authorization": f"Bearer {tok['access_token']}"}).get("items") or []
    if not items:
        raise ClipperError(f"That Google account has no YouTube channel. Pick {ch['name']}'s account")
    want = ch.get("youtube", {}).get("channel_id")
    link = ch.get("links", {}).get("youtube", "")
    if (items[0]["id"] != want) if want else (link and not _same_channel(items[0], link)):
        raise ClipperError(f"That was {items[0]['snippet']['title']}, not {ch['name']}. Press the button again and "
                           f"pick {ch['name']}'s account")
    data.mkdir(parents=True, exist_ok=True)
    for name in (ch["yt_token"], f"drive_{ch['yt_token']}"):
        part = data / f"{name}.part"
        part.write_text(json.dumps({"refresh_token": tok["refresh_token"]}), encoding="utf-8")
        part.replace(data / name)
    left = ends_in_days(tok)
    return f"{items[0]['snippet']['title']}: YouTube and Drive connected, " + (
        "no end date" if left is None else f"but Google ends it in {left:.0f} days (the Google app is still in Testing)")
