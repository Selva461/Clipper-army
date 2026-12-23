"""Your approve / skip decisions, with the reason you gave, so the app learns what you reject.

Every Approve and Skip in the panel is logged to data/review_log.jsonl with the clip's facts (streamer,
style, source, length, scores). Used by:
  - daily.py: a caption style you skip most of the time (>= 60% of at least 5 reviews) leaves the rotation;
  - lessons: a "What you skip and why" section in LESSONS.md.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .common import DATA_DIR, read_json

LOG = DATA_DIR / "review_log.jsonl"
REASONS = ["boring / no payoff", "too short", "too long", "bad caption / hook", "bad framing", "audio bad",
           "nudity / unsafe", "already posted / repost", "wrong streamer"]


def log(folder: Path, platform: str, status: str, reason: str | None = None) -> None:
    try:
        p = read_json(folder / "post.json")
    except (OSError, ValueError):
        p = {}
    row = {"at": datetime.now().isoformat(timespec="seconds"), "day": folder.parent.name, "folder": folder.name,
           "platform": platform, "status": status, "reason": (reason or "").strip()[:300],
           "streamer": p.get("streamer"), "style": p.get("style"), "source_kind": p.get("source_kind"),
           "age": p.get("age"), "score": p.get("score"), "harmony": (p.get("harmony") or {}).get("score"),
           "short": bool(p.get("short")), "hook": p.get("hook")}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def rows() -> list[dict]:
    if not LOG.exists():
        return []
    out = []
    for line in LOG.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    last = {}  # latest decision per clip+platform (you may change your mind)
    for r in out:
        last[(r.get("folder"), r.get("platform"))] = r
    return list(last.values())


def skip_rate(key: str) -> dict[str, tuple[int, int]]:
    """value of key -> (skipped, reviewed)."""
    out: dict = {}
    for r in rows():
        k = r.get(key) or "?"
        s, n = out.get(k, (0, 0))
        out[k] = (s + (r["status"] == "skipped"), n + 1)
    return out


def disliked_styles(min_n: int = 5, rate: float = 0.6) -> set[str]:
    return {k for k, (s, n) in skip_rate("style").items() if n >= min_n and s / n >= rate}


def markdown() -> list[str]:
    rs = rows()
    if not rs:
        return []
    L = ["", "## What you skip and why (panel reviews)", "",
         f"{sum(r['status'] == 'skipped' for r in rs)} skipped of {len(rs)} reviewed.", ""]
    reasons: dict = {}
    for r in rs:
        if r["status"] == "skipped" and r.get("reason"):
            reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
    if reasons:
        L += ["| reason | times |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(reasons.items(), key=lambda x: -x[1])] + [""]
    for key in ("style", "streamer", "age"):
        L += [f"| {key} | skipped / reviewed |", "|---|---|"] + \
             [f"| {k} | {s} / {n} |" for k, (s, n) in sorted(skip_rate(key).items(), key=lambda x: -x[1][1])] + [""]
    bad = disliked_styles()
    if bad:
        L.append(f"Out of the rotation (you skip them most of the time): {', '.join(sorted(bad))}")
    return L
