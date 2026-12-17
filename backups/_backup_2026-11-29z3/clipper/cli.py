"""python -m clipper <command> — one entry point for every part."""
from __future__ import annotations

import argparse
import sys

from .common import ClipperError, load_env

COMMANDS = {
    # name: (module, add_args, run, help)
    "setup": ("admin", None, "setup", "one-time wizard: keys, streamers, daily schedule"),
    "doctor": ("admin", None, "doctor", "check tools, libraries and keys"),
    "add-streamer": ("admin", "add_streamer_args", "run_add_streamer", "add/update a streamer (YouTube/Twitch/Kick)"),
    "ahead": ("ahead", "add_args", "run", "laptop-off posting: schedule approved YouTube clips at the US slots; --instagram = schedule pack"),
    "today": ("schedule", "add_args", "run", "ONE CLICK: make today's clips per lane, post due slots, weekly reviews (catches up)"),
    "daily": ("daily", "add_args", "run", "AUTOPILOT: scout yesterday's VODs -> YouTube + Instagram post pack"),
    "archive": ("daily", "add_archive_args", "run_archive", "list all-time favourite moments from old streams"),
    "outliers": ("outlier_finder", "add_args", "run", "PART 1: rank viral clips by outlier score"),
    "find-stream": ("stream_finder", "add_args", "run", "PART 2: original VOD + timestamp + -/+30 s window"),
    "fetch": ("learn", "add_fetch_args", "run_fetch", "download a viral clip + its source window"),
    "dna": ("edit_dna", "add_args", "run", "PART 3: beat-by-beat edit DNA of a viral clip"),
    "taste": ("taste", "add_args", "run", "aggregate edit DNA into the taste profile"),
    "learn": ("learn", "add_learn_args", "run_learn", "weekly loop: outliers -> streams -> DNA -> taste"),
    "scout": ("scout", "add_args", "run", "PART 4A: flag moments in VODs or live streams (multi-stream)"),
    "cut": ("cutter", "add_args", "run", "PART 4B: auto-cut a moment into an EDL"),
    "render": ("render", "add_args", "run_cli", "render an EDL to a 9:16 MP4 + QA report"),
    "memes": ("memes", "add_args", "run", "meme library: split template reels into single memes, list moods"),
    "retention": ("retention_fixer", "add_args", "run", "PART 5: fix the retention drop, make the IG version"),
    "track": ("track", "add_args", "run", "your own accounts: outliers + views gained"),
    "publish-instagram": ("publish_instagram", "add_args", "run", "optional: post Reels via Meta's API"),
    "publish-youtube": ("publish_youtube", "add_args", "run", "connect your channel / upload Shorts (Google's API)"),
    "app": ("app", "add_args", "run", "control panel with buttons (opens in your browser)"),
    "autopost": ("autopost", "add_args", "run", "post the next ready clip to YouTube + Instagram (schedulable)"),
    "lessons": ("lessons", "add_args", "run", "your numbers -> what works (PROVEN / REFUTED) -> LESSONS.md"),
    "accounts": ("accounts", "add_args", "run", "your accounts: logins, niches, today's posts and quota"),
    "batch": ("accounts", "add_batch_args", "run_batch", "make N clips now and spread them over your accounts"),
    "review": ("campaigns", "add_review_args", "run_review", "review a day's clips: approve / deny with a reason"),
    "report": ("campaigns", "add_report_args", "run_report", "campaign report: views, money, weakest format, links to submit"),
    "hooks": ("hooks", "add_args", "run", "a clip's scored hook options; --use N re-renders with another"),
    "no-banner": ("unbanner", "add_args", "run", "remove the red angle banner from clips still waiting to post"),
    "lint": ("lint", "add_args", "run", "check titles/captions before posting (credit, slurs, length)"),
    "example": ("example", None, "run", "offline IShowSpeed 98%%-save test"),
}


def main(argv: list[str] | None = None) -> int:
    load_env()
    ap = argparse.ArgumentParser(prog="python -m clipper", description="Clipper Army: famous streamer moments -> daily Shorts & Reels")
    sub = ap.add_subparsers(dest="cmd", required=True)
    import importlib
    for name, (mod, add, _run, hlp) in COMMANDS.items():
        p = sub.add_parser(name, help=hlp)
        if add:
            getattr(importlib.import_module(f"clipper.{mod}"), add)(p)
    args = ap.parse_args(argv)
    mod, _add, run, _hlp = COMMANDS[args.cmd]
    fn = getattr(importlib.import_module(f"clipper.{mod}"), run)
    try:
        if args.cmd in ("setup", "doctor"):
            fn()
        else:
            fn(args)
    except ClipperError as e:
        print(f"\n  error: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    return 0
