"""Campaigns: Eddie Cumberbatch's Propaganda Media system, sized for one person with a laptop.

What Propaganda does (from your research paper; CNN, July 2026: "43,000 clips ... 318 million views"):
  volume x hit rate x review. One clip is a lottery ticket, thousands are a portfolio (~7-8K views per
  approved clip on their own numbers). Each campaign gets a BRIEF before launch: 3 locked formats, living
  guidelines (do's, don'ts, hooks), a rate per 1,000 views. Every clip is reviewed before it goes out and
  denials come with a reason. Formats are tested weekly; the loser is replaced. Twice-weekly reports.
  Dedicated pages per campaign. Speed: 12 h setup, 72 h launch.

What this file gives you:
  config/campaigns.json   one brief per campaign: streamers, formats (max 3), rate_per_1k, guidelines
                          (must_include e.g. "#ad" or the campaign tag, banned_words), accounts (its pages)
  daily / batch           a campaign streamer's clips use ONLY the campaign's 3 formats; its required
                          tags are added to the caption; lint blocks a post that breaks the brief
  review                  python -m clipper review posts/<day>                    list clips to review
                          python -m clipper review posts/<day> --approve 3        approve clip 3
                          python -m clipper review posts/<day> --deny 4 --why "hook doesn't match"
                          (denial reasons are counted in the report: your own coaching notes)
  report                  python -m clipper report     per campaign: clips, approval rate, views, money
                          earned at its rate, the weakest format to replace this week, and the links
                          to submit (Content Rewards wants them within ~30 min of posting)
Not copied: the fake-scale parts. One clip goes to ONE of your accounts (see accounts.py).
"""
from __future__ import annotations

import csv
import re
from datetime import datetime, timezone
from pathlib import Path

from .common import CONFIG_DIR, ROOT, ClipperError, read_json, write_text, median


def load() -> list[dict]:
    f = CONFIG_DIR / "campaigns.json"
    if not f.exists():
        return []
    d = read_json(f)
    out = [c for c in (d.get("campaigns") if isinstance(d, dict) else d) if c.get("enabled", True)]
    for c in out:
        if len(c.get("formats") or []) > 3:
            raise ClipperError(f"campaign {c['name']}: lock it to 3 formats max (Propaganda rule), got {len(c['formats'])}")
    return out


def _norm(x: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", (x or "").lower())


def for_streamer(streamer: str | None, manual: bool = False) -> dict | None:
    """The campaign this streamer's clip belongs to. A campaign with "footage" (only one stream / episode is
    allowed) has auto: false: the daily autopilot cuts fresh VODs, which that brief rejects, so daily clips are
    NOT tagged for it. Cut those clips by hand from the allowed footage (find-stream / cut) instead."""
    who = _norm(streamer)
    if not who:
        return None
    for c in load():
        if c.get("auto") is False and not manual:
            continue
        if any(_norm(s) and (_norm(s) in who or who in _norm(s)) for s in c.get("streamers") or []):
            return c
    return None


def caption_tags(camp: dict | None) -> str:
    if not camp:
        return ""
    need = (camp.get("guidelines") or {}).get("must_include") or []
    return " ".join(need)


# ---------------------------------------------------------------------------- review
def _rows(day: Path) -> list[dict]:
    qf = day / "queue.csv"
    if not qf.exists():
        raise ClipperError(f"no queue.csv in {day}")
    return list(csv.DictReader(qf.open(encoding="utf-8")))


def add_review_args(p) -> None:
    p.add_argument("day", help="posts/<day>")
    p.add_argument("--approve", type=int, nargs="*", help="clip numbers to approve")
    p.add_argument("--deny", type=int, nargs="*", help="clip numbers to deny")
    p.add_argument("--why", default="", help="reason for the denial (kept for your report)")


def run_review(args):
    from .autopost import update_row
    from .lint import check
    day = Path(args.day)
    rows = _rows(day)
    folders = list(dict.fromkeys(r["folder"] for r in rows))
    for verb, nums in (("approved", args.approve or []), ("denied", args.deny or [])):
        for n in nums:
            fo = folders[n - 1]
            for plat in {r["platform"] for r in rows if r["folder"] == fo}:
                update_row(day / "queue.csv", fo, plat, {"status": "approved" if verb == "approved" else "skipped",
                                                         "review": verb, "deny_reason": args.why if verb == "denied" else ""},
                           only_if=("ready", "approved", "skipped", "failed"))
            print(f"  {verb} {n}: {Path(fo).name}" + (f"  ({args.why})" if verb == "denied" and args.why else ""))
    if args.approve or args.deny:
        return
    for i, fo in enumerate(folders, 1):
        post = read_json(Path(fo) / "post.json")
        camp = for_streamer(post.get("streamer"))
        print(f"\n  {i}. {Path(fo).name}   campaign: {camp['name'] if camp else '-'}   look: {post.get('style')}")
        print(f"     hook:  {post.get('hook')}")
        pk = post.get("packaging") or {}
        print(f"     title: {pk.get('title')}   cover: {pk.get('cover_text')}")
        for plat in post.get("files") or {}:
            e, w = check(post, plat)
            print(f"     {plat}: " + ("BLOCKED " + "; ".join(e) if e else "ok") + (f"  (warn: {'; '.join(w)})" if w else ""))


# ---------------------------------------------------------------------------- report
def add_report_args(p) -> None:
    p.add_argument("--days", type=int, default=7)


def run_report(args):
    camps = {c["name"]: c for c in load()}
    now = datetime.now(timezone.utc)
    per: dict[str, dict] = {}
    submit = []
    for qf in sorted((ROOT / "posts").glob("*/queue.csv"), reverse=True)[: max(1, args.days)]:
        for r in csv.DictReader(qf.open(encoding="utf-8")):
            try:
                post = read_json(Path(r["folder"]) / "post.json")
            except (OSError, ValueError):
                continue
            c = for_streamer(post.get("streamer"))
            name = c["name"] if c else "(no campaign)"
            d = per.setdefault(name, {"clips": 0, "posted": 0, "approved": 0, "denied": 0, "views": 0,
                                      "reasons": {}, "formats": {}})
            d["clips"] += 1
            d["approved"] += r.get("review") == "approved"
            d["denied"] += r.get("review") == "denied"
            if r.get("deny_reason"):
                d["reasons"][r["deny_reason"]] = d["reasons"].get(r["deny_reason"], 0) + 1
            if r.get("status") == "published":
                d["posted"] += 1
                v = int(r["views_48h"]) if (r.get("views_48h") or "").isdigit() else 0
                d["views"] += v
                d["formats"].setdefault(post.get("style") or "-", []).append(v)
                try:
                    age_h = (now - datetime.fromisoformat(r["posted_at"])).total_seconds() / 3600
                except (KeyError, ValueError):
                    age_h = 999
                if c and age_h <= 24 and not r.get("submitted"):
                    submit.append(f"- [{name}] {r.get('posted_url')}  (posted {age_h:.1f} h ago)")
    L = [f"# Campaign report, {now.date().isoformat()} (last {args.days} days)", "",
         "| campaign | clips made | posted | approved / denied | views (48h) | earned at its rate |", "|---|---|---|---|---|---|"]
    advice = []
    for name, d in per.items():
        rate = float((camps.get(name) or {}).get("rate_per_1k") or 0)
        L.append(f"| {name} | {d['clips']} | {d['posted']} | {d['approved']} / {d['denied']} | {d['views']:,} | "
                 + (f"${d['views'] / 1000 * rate:,.2f} at ${rate}/1K |" if rate else "- |"))
        fm = {k: median(v) for k, v in d["formats"].items() if len(v) >= 3}
        if len(fm) >= 2:
            worst = min(fm, key=fm.get)
            advice.append(f"- {name}: weakest format this week is `{worst}` (median {fm[worst]:,.0f} views vs best "
                          f"{max(fm.values()):,.0f}). Replace it with one new format; keep the other two.")
        if d["reasons"]:
            advice.append(f"- {name}: denied for " + ", ".join(f"'{k}' x{v}" for k, v in d["reasons"].items()))
    L += ["", "## This week's changes (Propaganda rule: test formats weekly, replace the loser)", "", *(advice or ["- not enough posted clips yet (need 3+ per format)"])]
    L += ["", "## Submit these links now (campaigns pay only for submitted clips; ~30 min window)", "", *(submit or ["- none"])]
    out = ROOT / "reports" / f"campaign-report-{now.date().isoformat()}.md"
    write_text(out, "\n".join(L) + "\n")
    print("\n".join(L))
    print(f"\n  saved {out}")
    return per
