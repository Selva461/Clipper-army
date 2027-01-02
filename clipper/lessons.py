"""Lessons loop: your own numbers decide what the app does more of. Run weekly (or after autopost).

  python -m clipper lessons            pull numbers for every published clip, write LESSONS.md

What it measures, per clip:
  Instagram   sends per reach (shares / reach). Mosseri: the top signal for reaching non-followers.
  YouTube     average % viewed (Analytics API) and views.
Each feature of a clip (look, moment type, streamer, found-by, has angle line, has chat reacts, length
band, hook source, old vs new) gets a lift = median score of clips WITH it / median of all clips.

Labels (honest, so one lucky clip can't rewrite your strategy):
  PROVEN     8+ clips, lift >= 1.3 and 65%+ of them beat the median
  SUPPORTED  4+ clips, lift >= 1.2
  REFUTED    6+ clips, lift <= 0.8   (stop doing it)
  HUNCH      everything else         (keep testing, don't act on it)
Results: LESSONS.md (read it) and data/lessons.json (for the panel / future auto-tuning).
"""
from __future__ import annotations

import csv
from pathlib import Path

from .common import DATA_DIR, ROOT, ClipperError, read_json, write_json, write_text, median

CACHE = DATA_DIR / "lessons_stats.json"
OUT = DATA_DIR / "lessons.json"


def _rows() -> list[dict]:
    rows = []
    for qf in sorted((ROOT / "posts").glob("*/queue.csv")):
        for r in csv.DictReader(qf.open(encoding="utf-8")):
            if r.get("status") == "published" and r.get("post_id") and _age_h(r) >= MIN_AGE_H:
                rows.append(r)
    return rows


MIN_AGE_H = 48  # younger clips are still being tested by the platform: their numbers would mislead


def _age_h(r: dict) -> float:
    from datetime import datetime, timezone
    try:
        t = datetime.fromisoformat(r["posted_at"])
        t = t if t.tzinfo else t.astimezone()
        return (datetime.now(timezone.utc) - t).total_seconds() / 3600
    except (KeyError, ValueError, TypeError):
        return 0.0


def _features(r: dict) -> list[str]:
    try:
        post = read_json(Path(r["folder"]) / "post.json")
    except Exception:
        post = {}
    qa = {}
    try:
        qa = read_json(Path(r["folder"]) / (Path(r.get("video") or f"{r['platform']}.mp4").stem + ".qa.json"))
    except Exception:
        pass
    dur = float(qa.get("duration") or 0)
    band = "len <18s" if dur < 18 else "len 18-45s" if dur < 45 else "len 45-60s" if dur < 60 else "len 60s+"
    f = [f"look {post.get('style') or 'classic'}", f"type {post.get('type') or '?'}",
         f"streamer {post.get('streamer') or '?'}", f"found by {post.get('source_kind') or '?'}",
         f"hook from {post.get('hook_source') or '?'}", f"age {post.get('age') or 'new'}",
         f"build {post.get('build') or 'before 1 Dec'}",
         "angle line " + ("yes" if post.get("angle") else "no"), "meme " + ("yes" if post.get("meme") else "no")]
    if post.get("hook_type"):
        f.append(f"hook type {post['hook_type']}")
    if post.get("hook_pick"):
        f.append(f"hook pick {post['hook_pick']}")
    for o in post.get("hook_options") or []:
        if o.get("text") == post.get("hook"):
            f.append(f"hook from {o.get('source')}")
            if any("layers" in w for w in o.get("why", [])):
                n = len(next(w for w in o["why"] if "layers" in w).split(":", 1)[1].split(","))
                f.append(f"hook layers {min(n, 3)}{'+' if n >= 3 else ''}")
            break
    if post.get("caption_family"):
        f.append(f"caption family {post['caption_family']}")
    pk = post.get("packaging") or {}
    if pk.get("cover_source"):
        f.append(f"cover text from {pk['cover_source']}")
    if dur:
        f.append(band)
    from datetime import datetime
    try:  # item H (30 Nov): which posting hours work, from your own numbers, not one study
        t = datetime.fromisoformat(r["posted_at"])
        f.append(f"posted {(t.astimezone() if t.tzinfo else t):%H}:00 your time")
    except (KeyError, TypeError, ValueError):
        pass
    return f


def _fetch(rows: list[dict]) -> dict:
    """Numbers for every published clip, each through the login of the account that posted it."""
    cache = read_json(CACHE) if CACHE.exists() else {}
    from .accounts import for_platform, get, use
    from .autopost import configured
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r.get("account") or f"_default_{r['platform']}", []).append(r)
    for key, rs in groups.items():
        plat = rs[0]["platform"]
        try:
            acc = get(key) if not key.startswith("_default_") else for_platform(plat)[0]
        except (ClipperError, IndexError):
            continue
        with use(acc):
            if not configured(plat):
                continue
            if plat == "youtube":
                ids = [r["post_id"] for r in rs]
                try:
                    from .publish_youtube import analytics, stats
                    basic, deep = stats(ids), analytics(ids)
                    for vid in ids:
                        cache[vid] = {**cache.get(vid, {}), **basic.get(vid, {}), **deep.get(vid, {})}
                        h6 = hold_6s(vid, deep.get(vid, {}))
                        if h6 is not None:
                            cache[vid]["hold_6s"] = h6
                except (ClipperError, OSError) as e:
                    print(f"  YouTube numbers for {key} not available: {str(e)[:100]}")
            else:
                from .publish_instagram import stats
                for r in rs:
                    try:
                        cache[r["post_id"]] = {**cache.get(r["post_id"], {}), **stats(r["post_id"])}
                    except (ClipperError, OSError) as e:
                        print(f"  Instagram numbers for {r['post_id']} not available: {str(e)[:80]}")
    write_json(CACHE, cache)
    return cache


def hold_6s(vid: str, deep: dict) -> float | None:
    """Share of viewers still watching at 6 s (Adley Kinsman's main number; top clips keep ~90%).
    From the YouTube Analytics retention curve; None until the yt-analytics login is done."""
    try:
        dur = float(deep["averageViewDuration"]) / (float(deep["averageViewPercentage"]) / 100.0)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None
    from .publish_youtube import retention_curve
    curve = retention_curve(vid)
    if not curve or dur <= 0:
        return None
    x = min(1.0, 6.0 / dur)
    return round(min(curve, key=lambda p: abs(p[0] - x))[1], 3)


def score(plat: str, st: dict) -> float | None:
    def num(k):
        try:
            return float(st.get(k))
        except (TypeError, ValueError):
            return None
    if plat == "instagram":
        sh, reach = num("shares"), num("reach")
        if sh is not None and reach:
            return 1000.0 * sh / reach  # sends per 1,000 reached
        return num("views")
    pct, views = num("averageViewPercentage"), num("views")
    h6 = num("hold_6s")
    if h6 is not None and views is not None:
        return 100.0 * h6 * (views ** 0.25)  # 6-second hold first, a little credit for scale
    if pct is not None and views is not None:
        return pct * (views ** 0.25)  # retention first, a little credit for scale
    return views


def label(n: int, lift: float, beat: float) -> str:
    if n >= 8 and lift >= 1.3 and beat >= 0.65:
        return "PROVEN"
    if n >= 6 and lift <= 0.8:
        return "REFUTED"
    if n >= 4 and lift >= 1.2:
        return "SUPPORTED"
    return "HUNCH"


def lessons() -> dict:
    rows = _rows()
    if not rows:
        print("  lessons: nothing published yet")
        return {}
    stats = _fetch(rows)
    out = {}
    L = ["# Lessons from your own numbers", "",
         "Instagram score = shares per 1,000 reached. YouTube score = average % viewed x views^0.25.",
         "Only PROVEN and REFUTED lines should change what you do. HUNCH = keep testing.", ""]
    scored: list[tuple[str, float, dict]] = []
    for plat in ("instagram", "youtube"):
        pts = []
        for r in rows:
            if r["platform"] != plat:
                continue
            s = score(plat, stats.get(r["post_id"], {}))
            if s is not None:
                pts.append((s, _features(r)))
                scored.append((plat, s, r))
        if len(pts) < 3:
            L += [f"## {plat.capitalize()}", "", f"Only {len(pts)} clip(s) with numbers. Need 3+.", ""]
            continue
        base = median([p[0] for p in pts]) or 1e-9
        feats: dict[str, list[float]] = {}
        for s, fs in pts:
            for f in fs:
                feats.setdefault(f, []).append(s)
        table = []
        for f, vs in feats.items():
            lift = (median(vs) or 0) / base
            beat = sum(1 for v in vs if v > base) / len(vs)
            table.append({"feature": f, "n": len(vs), "lift": round(lift, 2), "beat_median": round(beat, 2),
                          "label": label(len(vs), lift, beat)})
        table.sort(key=lambda t: (-{"PROVEN": 3, "SUPPORTED": 2, "REFUTED": 1, "HUNCH": 0}[t["label"]], -t["lift"]))
        out[plat] = {"clips": len(pts), "median_score": round(base, 3), "features": table}
        from datetime import date
        today = date.today().isoformat()
        L += [f"## {plat.capitalize()} ({len(pts)} clips, median score {base:.2f})", "",
              "| ID | lesson | evidence | status | last checked |", "|---|---|---|---|---|"]
        for i, t in enumerate(table, 1):
            verb = "beats" if t["lift"] >= 1 else "trails"
            t["id"] = f"{plat[:2].upper()}-{i:03d}"
            L.append(f"| {t['id']} | Clips with **{t['feature']}** {verb} your median ({t['lift']}x) | "
                     f"{t['n']} clips, {int(t['beat_median'] * 100)}% above median | {t['label']} | {today} |")
        L.append("")
    try:
        from .passages import analyse, markdown
        reps = analyse([r for r in rows if r["platform"] == "youtube"]) if any(r["platform"] == "youtube" for r in rows) else []
    except Exception as e:  # the curve is a bonus: never lose the lessons over it
        print(f"  passage check skipped: {str(e)[:100]}")
        reps = []
    L += markdown(reps)
    L += hormozi(scored)
    try:
        L += rerun_winners(scored)
    except Exception as e:  # noqa: BLE001 - a bonus step: never lose the lessons over it
        print(f"  winner re-runs skipped: {str(e)[:120]}")
    try:
        from .feedback import markdown as review_md
        L += review_md()
    except Exception as e:  # noqa: BLE001
        print(f"  review notes skipped: {str(e)[:100]}")
    out["passages"] = reps
    write_json(OUT, out)
    weights = finder_weights(out)
    write_json(DATA_DIR / "source_weights.json", weights)
    if not weights:
        L += [("Finder weights stay frozen at 1.0 until 100 clips are scored on a platform, 30+ per finder. "
               "The 'found by' rows above still show how each finder is doing."), ""]
    write_text(ROOT / "LESSONS.md", "\n".join(L) + "\n")
    print(f"  lessons: wrote LESSONS.md ({sum(v['clips'] for k, v in out.items() if k != 'passages')} clips scored)")
    for plat, v in out.items():
        if plat == "passages":
            continue
        for t in v["features"]:
            if t["label"] in ("PROVEN", "REFUTED"):
                print(f"    {plat:9} {t['label']:9} {t['feature']}  ({t['lift']}x, {t['n']} clips)")
    return out


def ig_followers() -> int:
    from .common import env
    from .publish_instagram import _call, graph, token
    return int(_call("GET", f"{graph()}/{env('IG_USER_ID')}", params={"fields": "followers_count",
                                                                     "access_token": token()}).get("followers_count") or 0)


def rerun_winners(scored: list[tuple[str, float, dict]], followers=ig_followers) -> list[str]:
    """Hormozi's re-run, done for you: once Instagram has rerun_min_followers (200), its winners (top 10%,
    2+ weeks old, never re-run) get a new first line (hook option 2), Instagram only, as a Trial Reel.
    They land in posts/<today>-rerun for your approval like any other clip."""
    from datetime import date, datetime, timezone
    from types import SimpleNamespace

    from .common import load_config
    need = int(load_config("daily.json").get("rerun_min_followers", 200))
    if need <= 0:
        return ["Winner re-runs are off (rerun_min_followers is 0 in daily.json).", ""]
    n = followers()
    if n < need:
        return [f"Winner re-runs start at {need} Instagram followers (now {n}).", ""]
    rows = sorted([(s, r) for p, s, r in scored if p == "instagram"], key=lambda x: -x[0])
    now, picked = datetime.now(timezone.utc), []
    for s, r in rows[: max(1, len(rows) // 10)]:
        try:
            t = datetime.fromisoformat(r["posted_at"])
            age = (now - (t if t.tzinfo else t.astimezone())).days
            post = read_json(Path(r["folder"]) / "post.json")
        except (KeyError, ValueError, OSError):
            continue
        if age >= 14 and not post.get("reruns") and len(post.get("hook_options") or []) >= 2:
            picked.append(r)
    if not picked:
        return []
    from .autopost import _QueueLock, _save
    from .hooks import run as hooks_run
    day_dir = ROOT / "posts" / f"{date.today().isoformat()}-rerun"
    day_dir.mkdir(parents=True, exist_ok=True)
    new = []
    for r in picked:
        try:
            hooks_run(SimpleNamespace(folder=r["folder"], use=2, fresh=False, platform="instagram"))
        except Exception as e:  # noqa: BLE001 - e.g. its source video was deleted: skip that one
            print(f"  re-run of {Path(r['folder']).name} skipped: {str(e)[:120]}")
            continue
        new.append({"folder": r["folder"], "platform": "instagram", "video": "instagram_hook2.mp4",
                    "qa_passed": r.get("qa_passed") or "True", "status": "ready", "posted_url": "",
                    "style": r.get("style") or "", "account": r.get("account") or ""})
    if not new:
        return []
    qf = day_dir / "queue.csv"
    with _QueueLock():
        old = list(csv.DictReader(qf.open(encoding="utf-8"))) if qf.exists() else []
        _save(qf, old + new)
    print(f"  re-run {len(new)} Instagram winner(s) with a new first line: {day_dir.name}, waiting for your approval")
    return [f"Re-ran {len(new)} Instagram winner(s) with a new first line, in {day_dir.name} for your approval.", ""]


def finder_weights(out: dict, min_posts: int = 100, min_n: int = 30) -> dict:
    """How much each finder's clips beat your median, for the daily shared score (stage 2). Frozen (no
    weights) until a platform has min_posts scored clips and the finder has min_n of them (Avles 30 Nov);
    kept between 0.5x and 2x so one week can't switch a finder off."""
    lifts: dict[str, list[float]] = {}
    for plat, v in out.items():
        if plat == "passages" or v.get("clips", 0) < min_posts:
            continue
        for t in v["features"]:
            if t["feature"].startswith("found by ") and t["label"] != "HUNCH" and t.get("n", 0) >= min_n:
                lifts.setdefault(t["feature"][len("found by "):], []).append(t["lift"])
    return {k: round(min(2.0, max(0.5, sum(v) / len(v))), 2) for k, v in lifts.items()}


def add_args(p) -> None:
    pass


def run(args):
    return lessons()


# ------------------------------------------------------------------ Hormozi's loop
def hormozi(scored: list[tuple[str, float, dict]]) -> list[str]:
    """Three habits from Hormozi's $4M / 40-month content run (The Game ep. 750, Sep 2024; ep. 824):
    1. post-mortem: his 12 strongest vs 12 weakest recent videos, side by side, openings first;
    2. the content accordion: add volume while quality is low, then cut back to the top-10% formats;
    3. re-run the winners weeks later with new packaging (new first line), to a fresh slice of the feed."""
    from datetime import datetime, timezone
    L = ["## Hormozi loop", ""]
    for plat in ("instagram", "youtube"):
        rows = sorted([(s, r) for p, s, r in scored if p == plat], key=lambda x: -x[0])
        if len(rows) < 6:
            continue
        k = min(12, len(rows) // 2)

        def desc(r):
            try:
                post = read_json(Path(r["folder"]) / "post.json")
            except (OSError, ValueError):
                post = {}
            return (f"{(post.get('hook') or '?')[:55]} | {post.get('hook_type') or '?'} | {post.get('style') or '-'} | "
                    f"{post.get('type') or '?'} | {(post.get('packaging') or {}).get('cover_text') or '-'}")
        L += [f"### {plat.capitalize()}: strongest {k} vs weakest {k} (read the hooks first)", "",
              "| | score | hook | hook type | look | moment | cover |", "|---|---|---|---|---|---|---|"]
        L += [f"| top | {s:.2f} | {desc(r)} |" for s, r in rows[:k]]
        L += [f"| bottom | {s:.2f} | {desc(r)} |" for s, r in rows[-k:]]
        top_f = [f for _, r in rows[:k] for f in _features(r)]
        bot_f = [f for _, r in rows[-k:] for f in _features(r)]
        diff = sorted({f for f in top_f + bot_f}, key=lambda f: -(top_f.count(f) - bot_f.count(f)))
        more = [f"{f} ({top_f.count(f)} vs {bot_f.count(f)})" for f in diff[:4] if top_f.count(f) - bot_f.count(f) >= 2]
        less = [f"{f} ({top_f.count(f)} vs {bot_f.count(f)})" for f in diff[::-1][:4] if bot_f.count(f) - top_f.count(f) >= 2]
        L += ["", f"Top clips have more: {', '.join(more) or 'no clear pattern yet'}.",
              f"Bottom clips have more: {', '.join(less) or 'no clear pattern yet'}.", ""]
        # accordion: posts per day vs median score, last 7 days against the 7 before
        now = datetime.now(timezone.utc)

        def window(a, b):
            xs = []
            for s, r in rows:
                try:
                    age = (now - datetime.fromisoformat(r["posted_at"])).days
                except (KeyError, ValueError):
                    continue
                if a <= age < b:
                    xs.append(s)
            return len(xs) / 7.0, (median(xs) if xs else None), sum(xs)
        (n1, m1, t1), (n0, m0, t0) = window(0, 7), window(7, 14)
        if m1 is not None and m0 is not None:
            if n1 > n0 and t1 > t0 * 1.15:
                adv = (f"EXPAND: {n0:.1f} -> {n1:.1f} posts/day lifted the total score {t0:.0f} -> {t1:.0f}. "
                       "Volume is working: raise clips_per_day by 2.")
            elif n1 > n0:
                adv = (f"NARROW: more posts ({n0:.1f} -> {n1:.1f}/day) but the total didn't grow. Cut to your top formats: "
                       "set \"styles\" in daily.json to the looks in the top table above, keep volume.")
            else:
                adv = (f"HOLD then EXPAND: {n1:.1f} posts/day. Short-form feeds take 5-10 a day; "
                       "add 2 clips/day for a week and run lessons again.")
            L += [f"Accordion: {adv}", ""]
        # winners to re-run (Instagram trial reels: same moment, new first line)
        if plat == "instagram":
            old = []
            for s, r in rows[: max(1, len(rows) // 10)]:
                try:
                    age = (now - datetime.fromisoformat(r["posted_at"])).days
                except (KeyError, ValueError):
                    continue
                if age >= 14:
                    old.append(f'- `python -m clipper hooks "{r["folder"]}" --use 2` then post it as a Trial Reel '
                               f'({age} days old, score {s:.2f})')
            if old:
                L += ["Re-run these winners with a new first line (top 10%, 2+ weeks old):", "", *old, ""]
    return L if len(L) > 2 else []
