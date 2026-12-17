"""Packaging linter: checks the title / caption before anything is posted. Errors block the post,
warnings are printed (and shown in the panel).

  python -m clipper lint posts/2026-11-28          check every clip of a day

Rules (each one is a platform rule or a lesson from the research, not taste):
  error  YouTube title over 100 characters (the API rejects it)
  error  a hate slur in the title or caption
  error  no credit: the streamer's name is not in the caption/description
  error  an old (archive) clip worded as if it is happening now ("live", "today", "just")
  error  more than 5 hashtags on Instagram (the cap since 2025)
  warn   title over 60 characters (cut off on the Shorts feed)
  warn   mostly CAPITALS (reads as spam)
  warn   no "why it matters" angle line on the video (originality: re-upload demotion)
  warn   QA failed or had warnings
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import ClipperError, read_json

BAIT = re.compile(r"\b(comment|type|drop)\s+(?:a\s+|the\s+word\s+)?[\"'“]?[\w🔥😂]{1,12}[\"'”]?\s+(?:below|if|for|to)\b", re.I)
NOW_WORDS = re.compile(r"\b(live|today|tonight|just now|just happened|right now|breaking)\b", re.I)


def check(post: dict, plat: str) -> tuple[list[str], list[str]]:
    from .safety import slur
    f = (post.get("files") or {}).get(plat) or {}
    errors, warns = [], []
    title = (f.get("title") or "").strip()
    body = (f.get("caption") or f.get("description") or "").strip()
    text = f"{title}\n{body}"
    if plat == "youtube":
        if len(title) > 100:
            errors.append(f"title is {len(title)} characters (YouTube max 100)")
        elif len(title) > 60:
            warns.append(f"title is {len(title)} characters: the end is cut off on the Shorts feed")
    if slur(text):
        errors.append(f"slur in the text ({slur(text)})")
    who = (post.get("streamer") or "").strip()
    if who and who.split()[0].lower() not in text.lower():
        errors.append(f"no credit: '{who}' is not named")
    if post.get("source_kind") == "archive" and NOW_WORDS.search(text):
        errors.append(f"old clip worded as new: '{NOW_WORDS.search(text).group()}'")
    if BAIT.search(text):  # Instagram won't recommend "comment X below" engagement bait (Pause Challenge dossier 11.1)
        errors.append(f"engagement bait: '{BAIT.search(text).group()}'")
    camp = None
    try:
        from .campaigns import for_streamer
        camp = for_streamer(post.get("streamer"))
    except Exception as e:  # noqa: BLE001
        print(f"  ! campaigns not read ({e}): lint runs without them")
    if camp:
        g = camp.get("guidelines") or {}
        for w in g.get("must_include") or []:
            if w.lower() not in text.lower():
                errors.append(f"campaign {camp['name']}: must include '{w}'")
        for w in g.get("banned_words") or []:
            if re.search(rf"\b{re.escape(w)}\b", text, re.I):
                errors.append(f"campaign {camp['name']}: banned word '{w}'")
    tags = re.findall(r"(?<!\w)#\w+", text)
    if plat == "instagram" and len(tags) > 5:
        errors.append(f"{len(tags)} hashtags (Instagram allows 5)")
    letters = [c for c in title or body[:80] if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        warns.append("mostly CAPITALS")
    if not post.get("angle") and not post.get("angle_off"):
        warns.append("no angle line on the video (add one in the panel: why this moment matters)")
    if f.get("qa_passed") is False:
        errors.append("QA failed")
    elif f.get("warnings"):
        warns.append("QA warnings: " + ", ".join(f["warnings"][:4]))
    return errors, warns


def check_folder(folder: Path, plat: str) -> tuple[list[str], list[str]]:
    return check(read_json(Path(folder) / "post.json"), plat)


def gate(folder: Path, plat: str) -> None:
    """Raise if the packaging has an error (called by autopost before every post)."""
    errors, warns = check_folder(folder, plat)
    for w in warns:
        print(f"  ~ lint {plat}: {w}")
    if errors:
        raise ClipperError(f"lint blocked the {plat} post: " + "; ".join(errors) + " (fix it in post.json / the panel)")


def add_args(p) -> None:
    p.add_argument("day", help="a day folder (posts/YYYY-MM-DD) or one clip folder")


def run(args):
    root = Path(args.day)
    folders = [root] if (root / "post.json").exists() else sorted(p.parent for p in root.glob("*/post.json"))
    bad = 0
    for fo in folders:
        post = read_json(fo / "post.json")
        for plat in post.get("files") or {}:
            e, w = check(post, plat)
            bad += bool(e)
            mark = "FAIL" if e else ("warn" if w else "ok  ")
            print(f"  {mark} {fo.name} [{plat}]" + "".join(f"\n       !! {x}" for x in e) + "".join(f"\n       ~  {x}" for x in w))
    print(f"  {len(folders)} clip(s), {bad} blocked")
