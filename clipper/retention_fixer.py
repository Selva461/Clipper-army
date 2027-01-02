"""PART 5 — Retention Fixer.

TikTok/Shorts/Reels retention (from the app's analytics) -> the second viewers drop -> the key
beat they never saw -> how much setup to trim so that beat lands BEFORE the drop -> a new EDL for
the next platform (Instagram by default), rendered if you have the source.

Input: a retention curve (CSV/JSON: second, % still watching) typed from TikTok Studio — I found
no export button for the per-second graph, so reading it off the graph is the honest route —
or just the drop second (--drop-at 0:04).

Rule: new_beat_time <= drop_time - lead (default lead 0.5 s, a heuristic: give people a moment
to read the warning before the point where they used to leave). Cuts only come from setup
before the stakes beat (or dead air if the source is available); the stakes/payoff/reaction
are never trimmed.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import numpy as np

from .common import ClipperError, fmt_clip, fmt_tc, parse_tc, read_json, write_json, write_text

KEY_ROLES = ("tension", "stakes", "payoff")


# ------------------------------------------------------------------------- curve
def load_curve(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    text = Path(path).read_text(encoding="utf-8-sig")
    rows: list[tuple[float, float]] = []
    if Path(path).suffix.lower() == ".json":
        data = json.loads(text)
        data = data.get("points", data) if isinstance(data, dict) else data
        for i, p in enumerate(data):
            if isinstance(p, (int, float)):
                rows.append((float(i), float(p)))
            else:
                rows.append((parse_tc(p.get("second", p.get("t", p.get("time")))),
                             float(str(p.get("retention", p.get("pct", p.get("value")))).rstrip("%"))))
    else:
        rd = csv.DictReader(io.StringIO(text))
        tk = next(k for k in rd.fieldnames if k.strip().lower() in ("second", "seconds", "t", "time", "sec"))
        vk = next(k for k in rd.fieldnames if k != tk)
        rows = [(parse_tc(r[tk]), float(str(r[vk]).strip().rstrip("%"))) for r in rd if r[tk].strip()]
    rows.sort()
    t, r = np.array([x for x, _ in rows]), np.array([y for _, y in rows])
    if r.max() <= 1.0:  # fractions -> percent
        r = r * 100
    return t, r


def find_drops(t: np.ndarray, r: np.ndarray, ignore_first: float = 1.0, k: float = 2.0,
               min_loss: float = 1.5) -> list[dict]:
    """Steep losses (pct-points per second) well above the curve's typical decay.
    The first second is skipped: some swipe-away there is normal on every short."""
    if len(t) < 3:
        return []
    loss = -np.diff(r) / np.maximum(np.diff(t), 1e-6)
    tt = t[1:]
    ok = tt > ignore_first
    if not ok.any():
        return []
    base = float(np.median(loss[ok]))
    steep = ok & (loss >= max(k * base, min_loss))
    drops, i = [], 0
    while i < len(steep):
        if steep[i]:
            j = i
            while j < len(steep) and steep[j]:
                j += 1
            drops.append({"start": float(t[i]), "end": float(t[j]), "lost_pct": round(float(r[i] - r[j]), 1),
                          "rate": round(float(loss[i:j].max()), 1)})
            i = j
        else:
            i += 1
    return sorted(drops, key=lambda d: -d["lost_pct"])


# ------------------------------------------------------------------------- plan
def clip_beats(edl: dict) -> tuple[list[dict], float]:
    from .render import src_to_out
    segs = [{**s, "src_in": parse_tc(s["src_in"]), "src_out": parse_tc(s["src_out"]) if s.get("src_out") is not None
             else None} for s in edl["segments"]]
    if segs[0]["src_out"] is None:  # end unknown: map relative to the in-point only
        out = [{**b, "src": parse_tc(b["t"]), "clip_t": parse_tc(b["t"]) - segs[0]["src_in"]} for b in edl.get("beats", [])]
    else:
        out = [{**b, "src": parse_tc(b["t"]), "clip_t": src_to_out(parse_tc(b["t"]), segs)} for b in edl.get("beats", [])]
    return sorted([b for b in out if b["clip_t"] is not None], key=lambda b: b["clip_t"]), segs[0]["src_in"]


def plan_fix(edl: dict, drop_t: float, *, lead: float = 0.5, hook_window: float = 1.5,
             min_pre_stakes: float = 0.0) -> dict:
    beats, t_in = clip_beats(edl)
    if not beats:
        raise ClipperError("The EDL has no beats (t + role) to compare with the drop.")
    after = [b for b in beats if b["clip_t"] >= drop_t - 1e-6 and b.get("role") in KEY_ROLES]
    stakes = next((b for b in beats if b.get("role") in ("stakes", "hook")), None)
    plan = {"drop_t": drop_t, "lead": lead, "t_in_old": t_in, "old_beats": [
        {"label": b.get("label"), "role": b.get("role"), "clip_t": round(b["clip_t"], 2)} for b in beats]}
    if not after:
        payoff = next((b for b in beats if b.get("role") == "payoff"), None)
        plan.update(kind="after_payoff", trim=0.0,
                    advice=("Viewers leave after the payoff: the ending runs long. End sooner on the reaction "
                            "(<= 4 s) and cut anything after it." if payoff and payoff["clip_t"] < drop_t
                            else "No key beat after this drop — check the curve or label more beats."))
        return plan
    key = after[0]
    need = key["clip_t"] - (drop_t - lead)
    hook_need = (stakes["clip_t"] - hook_window) if stakes else 0.0
    available = (stakes["clip_t"] - min_pre_stakes) if stakes else key["clip_t"]
    trim = round(max(need, 0.0), 2)
    plan.update(kind="move_beat_earlier", key_beat={"label": key.get("label"), "role": key.get("role"),
                                                   "clip_t": round(key["clip_t"], 2)},
                needed_for_drop=round(need, 2), needed_for_hook=round(max(hook_need, 0.0), 2), available=round(available, 2))
    if trim > available + 1e-6:
        plan.update(trim=round(available, 2), short_by=round(trim - available, 2),
                    advice=f"Only {available:.1f}s of setup sits before the stakes. Trim that, and open cold on "
                           f"'{key.get('label')}' (flash-forward) to gain the missing {trim - available:.1f}s.")
    else:
        plan["trim"] = trim
    plan["t_in_new"] = round(t_in + plan["trim"], 3)
    plan["new_beats"] = [{"label": b.get("label"), "role": b.get("role"), "clip_t": round(b["clip_t"] - plan["trim"], 2)}
                         for b in beats]
    if stakes:
        st = stakes["clip_t"] - plan["trim"]
        plan["hook_check"] = {"stakes_at": round(st, 2), "pass": st <= hook_window}
    return plan


def apply_fix(edl: dict, plan: dict, target: str) -> dict:
    new = json.loads(json.dumps(edl))
    new["platform"] = target
    if plan.get("trim", 0) > 0:
        first = new["segments"][0]
        first["src_in"] = round(parse_tc(first["src_in"]) + plan["trim"], 3)
        if first.get("src_out") is not None and parse_tc(first["src_out"]) - first["src_in"] < 0.2:
            new["segments"].pop(0)
    new["retention_fix"] = {"from_drop_at": plan["drop_t"], "trimmed_s": plan.get("trim", 0.0), "kind": plan["kind"]}
    return new


def report(plan: dict, drop_desc: str) -> str:
    L = [f"Drop: {drop_desc}"]
    if plan["kind"] == "after_payoff":
        return "\n".join(L + [f"Fix: {plan['advice']}"])
    k = plan["key_beat"]
    L.append(f"Next key beat: '{k['label']}' at {fmt_clip(k['clip_t'])} — viewers leave "
             f"{k['clip_t'] - plan['drop_t']:.1f}s before it.")
    L.append(f"Fix: trim {plan['trim']:.1f}s from the setup (in-point {fmt_tc(plan['t_in_old'])} -> "
             f"{fmt_tc(plan['t_in_new'])}) so it lands at {fmt_clip(k['clip_t'] - plan['trim'])}, "
             f"{plan['lead']}s before the old drop.")
    if plan.get("advice"):
        L.append(f"Note: {plan['advice']}")
    L.append("New timings: " + " | ".join(f"{b['label']} {fmt_clip(b['clip_t'])}" for b in plan["new_beats"]))
    if plan.get("hook_check"):
        h = plan["hook_check"]
        L.append(f"Hook rule (stakes <= 1.5 s): {'PASS' if h['pass'] else 'FAIL'} ({fmt_clip(h['stakes_at'])})")
    L.append("Caveat: this moves the beat before the OLD drop; the new version gets its own curve — check it after posting.")
    return "\n".join(L)


# --------------------------------------------------------------------------- cli
def add_args(p) -> None:
    p.add_argument("--edl", required=True, help="EDL of the version you posted (with beats)")
    p.add_argument("--retention", help="retention curve CSV/JSON (second, percent)")
    p.add_argument("--drop-at", help="known drop second, e.g. 0:04 (instead of a curve)")
    p.add_argument("--lead", type=float, default=0.5, help="land the beat this many seconds before the drop")
    p.add_argument("--target", default="instagram", choices=["instagram", "youtube", "tiktok"])
    p.add_argument("--source", help="source window video: render the new version right away")
    p.add_argument("--out", help="new EDL path (default <edl>_<target>_fixed.json)")


def run(args) -> dict:
    edl = read_json(args.edl)
    if args.drop_at:
        drop_t, desc = parse_tc(args.drop_at), f"{fmt_clip(parse_tc(args.drop_at))} (given)"
    elif args.retention:
        t, r = load_curve(args.retention)
        drops = find_drops(t, r)
        if not drops:
            raise ClipperError("No drop steeper than the curve's normal decay — nothing to fix by trimming.")
        d0 = drops[0]
        drop_t = d0["start"]
        desc = f"{fmt_clip(d0['start'])}-{fmt_clip(d0['end'])}, lost {d0['lost_pct']} pts (steepest of {len(drops)})"
    else:
        raise ClipperError("Give --retention CURVE or --drop-at SECOND")
    plan = plan_fix(edl, drop_t, lead=args.lead)
    txt = report(plan, desc)
    new = apply_fix(edl, plan, args.target)
    out = Path(args.out) if args.out else Path(args.edl).with_name(f"{Path(args.edl).stem}_{args.target}_fixed.json")
    write_json(out, new)
    write_json(out.with_suffix(".plan.json"), plan)
    write_text(out.with_suffix(".plan.txt"), txt + "\n")
    print(txt)
    print(f"\n  wrote {out}")
    if args.source:
        from .render import print_qa, render
        print_qa(render(new, args.source, out.with_suffix(".mp4"), platform=args.target))
    elif new["segments"][-1].get("src_out") is None:
        print("  (end point unknown — set src_out from the footage or let `cut` measure it before rendering)")
    return plan
