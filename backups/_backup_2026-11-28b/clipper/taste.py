"""Copy human taste: aggregate many Edit DNA files into one taste profile.

The cutter reads data/taste_profile.json to replace its default numbers (hook lead, reaction
hold) with what the best human editors actually did. With fewer than ~10 clips the medians are
noisy, so the profile says how many clips it rests on.
"""
from __future__ import annotations

import glob
from pathlib import Path

import numpy as np

from .common import DATA_DIR, iso, read_json, utcnow, write_json


def _num(x):
    return float(x) if isinstance(x, (int, float)) else None


def features(dna: dict) -> dict:
    f: dict = {}
    if dna.get("mode") == "measured":
        m = dna["measured"]
        f["duration"] = m["clip_duration"]
        f["cuts"] = len(m["cuts"])
        f["cuts_per_10s"] = 10 * len(m["cuts"]) / max(m["clip_duration"], 1)
        f["mean_shot_s"] = float(np.mean([k["seconds"] for k in m["kept"]])) if m["kept"] else None
        f["zooms"] = sum(1 for e in m["crop_events"] if e.get("type") == "zoom_in")
        f["speed"] = m["speed"]
        f["source_removed_s"] = m["source_removed_s"]
        f["added_audio"] = len(m["added_audio"])
        beats = {b.get("role"): b for b in dna.get("beats", []) if b.get("clip_t") is not None}
        la = dna.get("llm_analysis") or {}
        for b in la.get("beats", []):
            beats.setdefault(b.get("role"), b)
        dur = m["clip_duration"]
    else:
        beats = {b["role"]: b for b in dna.get("beats", [])}
        dur = _num((dna.get("end") or {}).get("clip_t"))
        f["duration"] = dur
    for role in ("stakes", "tension", "payoff", "reaction"):
        if role in beats and _num(beats[role].get("clip_t")) is not None:
            f[f"{role}_t"] = float(beats[role]["clip_t"])
    if "reaction_t" in f and dur:
        f["reaction_hold"] = dur - f["reaction_t"]
    return f


def build_profile(paths: list[str]) -> dict:
    rows = []
    for p in paths:
        try:
            rows.append({"file": p, **features(read_json(p))})
        except (KeyError, ValueError) as e:
            print(f"  skip {p}: {e}")
    keys = sorted({k for r in rows for k in r if k != "file"})
    stats = {}
    for k in keys:
        vals = np.array([r[k] for r in rows if isinstance(r.get(k), (int, float))], float)
        if len(vals):
            stats[k] = {"n": int(len(vals)), "median": round(float(np.median(vals)), 2),
                        "p25": round(float(np.percentile(vals, 25)), 2), "p75": round(float(np.percentile(vals, 75)), 2)}
    n = len(rows)
    return {"generated_at": iso(utcnow()), "clips": n, "reliable": n >= 10,
            "note": "medians of what human editors did; the cutter uses stakes_t (hook lead) and reaction_hold"
                    + ("" if n >= 10 else f" — only {n} clip(s), treat as a hint, not a rule"),
            "stats": stats, "rows": rows}


def add_args(p) -> None:
    p.add_argument("files", nargs="*", help="edit_dna.json files (default: data/clips/*/edit_dna.json)")
    p.add_argument("--out", default=str(DATA_DIR / "taste_profile.json"))


def run(args) -> dict:
    files = args.files or glob.glob(str(DATA_DIR / "clips" / "*" / "edit_dna.json"))
    prof = build_profile(files)
    write_json(args.out, prof)
    print(f"  {prof['clips']} clip(s) -> {args.out}  ({'reliable' if prof['reliable'] else 'hint only, <10 clips'})")
    for k in ("stakes_t", "payoff_t", "reaction_t", "reaction_hold", "duration", "cuts_per_10s", "mean_shot_s", "zooms"):
        if k in prof["stats"]:
            s = prof["stats"][k]
            print(f"   {k:16} median {s['median']:>6}   (p25 {s['p25']}, p75 {s['p75']}, n={s['n']})")
    return prof


__all__ = ["build_profile", "features", "Path"]
