"""Passage check: WHERE in a posted clip people left, and what to do about it.
From the $4M Content Prediction doc: cut the clip into 2-3 s passages, map each passage's spoken words
to the retention lost in it, compare with YOUR usual loss at that point, and give ONE decision per
passage in fixed words: KEEP / CHANGE / CUT, each with the exact action.

YouTube gives the real curve through the Analytics API (same free login). Instagram's API has no curve,
so Instagram clips are judged on sends per reach in LESSONS.md instead.

Decisions for a stream clip (we can't re-shoot the streamer, so the levers are the edit and the text):
  hook passage (0-2.5 s) lost more than usual -> CHANGE the hook line to the next option
                                                 (`python -m clipper hooks <clip> --use 2`)
  a passage before the stakes                  -> CUT setup (`python -m clipper retention --drop-at`)
  a passage with almost no words (dead air)    -> CUT the pause
  the tail after the reaction / the replay     -> CUT the tail / turn the replay off
  anything else that lost more than usual      -> KEEP, the drop is in the story itself (noted, not acted on)
  normal loss                                  -> KEEP
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .common import DATA_DIR, read_json, write_json

CURVES = DATA_DIR / "retention_curves.json"
STEP = 2.5


def _at(curve: list[tuple[float, float]], dur: float, t: float) -> float:
    xs = np.array([0.0] + [c[0] for c in curve]) * dur
    ys = np.array([1.0] + [c[1] for c in curve])
    return float(np.interp(t, xs, ys))


def passages(dur: float, events: list[dict]) -> list[dict]:
    out, a = [], 0.0
    while a < dur - 0.4:
        b = min(dur, a + STEP)
        words = [w["text"] for e in events for w in e.get("words") or [] if a <= w["start"] < b]
        out.append({"a": round(a, 2), "b": round(b, 2), "words": " ".join(words)})
        a = b
    return out


def analyse(rows: list[dict], fetch=None) -> list[dict]:
    """rows: published YouTube queue rows. Returns one report per clip (newest last)."""
    cache = read_json(CURVES) if CURVES.exists() else {}
    if fetch is None:
        from .publish_youtube import retention_curve as fetch
    clips = []
    for r in rows:
        if r["platform"] != "youtube":
            continue
        vid, folder = r["post_id"], Path(r["folder"])
        if vid not in cache:
            from .accounts import for_platform, get, use
            try:
                acc = get(r["account"]) if r.get("account") else for_platform("youtube")[0]
            except (Exception,):
                acc = {"id": "youtube", "platform": "youtube"}
            with use(acc):
                cur = fetch(vid)
            if cur:
                cache[vid] = cur
        if vid not in cache:
            continue
        try:
            qa = read_json(folder / "youtube.qa.json")
            dur = float(qa["duration"])
        except (OSError, KeyError, ValueError):
            continue
        try:
            events = read_json(folder / "youtube.captions.json")
        except (OSError, ValueError):
            events = []
        try:
            edl = read_json(folder / "edl_youtube.json")
        except (OSError, ValueError):
            edl = {}
        clips.append({"row": r, "folder": folder, "dur": dur, "curve": cache[vid], "events": events, "edl": edl})
    write_json(CURVES, cache)
    # your usual loss per second at each relative point of a clip (the baseline)
    base: dict[int, list[float]] = {}
    for c in clips:
        for p in passages(c["dur"], c["events"]):
            k = int(10 * p["a"] / c["dur"])
            loss = (_at(c["curve"], c["dur"], p["a"]) - _at(c["curve"], c["dur"], p["b"])) / max(0.5, p["b"] - p["a"])
            base.setdefault(k, []).append(loss)
    hooks_hold = [_at(c["curve"], c["dur"], 3.0) for c in clips]
    med_hold = float(np.median(hooks_hold)) if hooks_hold else None
    reports = []
    for c in clips:
        from .render import norm_segments, src_to_out
        from .common import parse_tc
        segs, beats = [], {}
        try:
            segs = norm_segments(c["edl"])
            beats = {b["role"]: src_to_out(parse_tc(b["t"]), segs) for b in c["edl"].get("beats", []) if b.get("t") is not None}
        except Exception as e:  # noqa: BLE001
            print(f"  ! beats not read for {c['folder'].name}: {e}")
        stakes, react = beats.get("stakes") or beats.get("hook"), beats.get("reaction")
        main_end = sum((s["src_out"] - s["src_in"]) / float(s.get("speed") or 1) for s in segs if not s.get("replay")) or c["dur"]
        post = {}
        try:
            post = read_json(c["folder"] / "post.json")
        except (OSError, ValueError):
            pass
        hold = _at(c["curve"], c["dur"], 3.0)
        lines = []
        for p in passages(c["dur"], c["events"]):
            loss = (_at(c["curve"], c["dur"], p["a"]) - _at(c["curve"], c["dur"], p["b"])) / max(0.5, p["b"] - p["a"])
            usual = float(np.median(base.get(int(10 * p["a"] / c["dur"]), [loss])))
            bad = loss > usual + 0.01 and loss > usual * 1.5 and len(clips) >= 3
            span = f"{p['a']:.1f}-{p['b']:.1f}s"
            said = f' "{p["words"][:60]}"' if p["words"] else " (no words)"
            pts = f"lost {loss * 100:.1f} pts/s vs your usual {usual * 100:.1f}"
            if not bad:
                lines.append(f"KEEP {span}{said}: {pts}")
            elif p["a"] < 2.5:
                alt = (post.get("hook_options") or [{}, {}])[1:2]
                alt_txt = alt[0].get("text") if alt and alt[0] else None
                lines.append(f"CHANGE {span} hook{said}: {pts}. Replace the hook line"
                             + (f' with "{alt_txt}" (`python -m clipper hooks "{c["folder"]}" --use 2`)' if alt_txt else ""))
            elif stakes is not None and p["b"] <= stakes + 0.3:
                lines.append(f"CUT {span} setup before the stakes{said}: {pts}. "
                             f"`python -m clipper retention --edl \"{c['folder'] / 'edl_youtube.json'}\" --drop-at {p['a']:.1f} --target youtube`")
            elif p["a"] >= main_end - 0.2 or (react is not None and p["a"] >= react + 2.5):
                lines.append(f"CUT {span} tail after the reaction{said}: {pts}. End sooner / set \"replay\": false for this streamer")
            elif len(p["words"].split()) <= 1:
                lines.append(f"CUT {span} dead air{said}: {pts}. Trim the pause in the panel")
            else:
                lines.append(f"KEEP {span}{said}: {pts}. The drop is in the story itself; noted, not acted on")
        reports.append({"clip": c["folder"].name, "post_id": c["row"]["post_id"], "hook": post.get("hook"),
                        "hook_hold_3s": round(hold * 100, 1),
                        "usual_hold_3s": round(med_hold * 100, 1) if med_hold is not None else None, "decisions": lines})
    return reports


def markdown(reports: list[dict]) -> list[str]:
    if not reports:
        return ["## Passage check (YouTube retention)", "",
                "No retention curves yet (needs published Shorts + `publish-youtube --login` once for Analytics).", ""]
    L = ["## Passage check (YouTube retention): KEEP / CHANGE / CUT", "",
         "One decision per 2.5 s passage, against YOUR usual loss at that point of a clip. Only CHANGE and CUT need action.", ""]
    for r in reports[-10:]:
        L += [f"### {r['clip']}", "", f"Hook: {r['hook']}  ·  still watching at 3 s: {r['hook_hold_3s']}% "
              f"(your usual {r['usual_hold_3s']}%)", ""]
        L += [f"- {d}" for d in r["decisions"]] + [""]
    return L
