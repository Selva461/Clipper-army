"""Offline test with the IShowSpeed 98% save example (only the user-supplied timestamps; no network).

Runs Part 2 (window from the known timestamp), Part 3 (annotated Edit DNA), Part 4B (auto-cut
plan with the editor rules) and Part 5 (retention fix for the 0:04 drop -> Instagram EDL).
"""
from __future__ import annotations

from argparse import Namespace

from .common import ROOT, fmt_tc, read_json, write_json, write_text

EX = ROOT / "examples" / "ishowspeed_98_save"


def run(_args=None) -> dict:
    from .cutter import plan_cut
    from .edit_dna import from_beats, to_markdown
    from .retention_fixer import apply_fix, plan_fix, report
    from .stream_finder import find_stream

    spec = read_json(EX / "beats.json")
    out = EX / "output"
    out.mkdir(exist_ok=True)
    print("\n== PART 2  stream finder (known timestamp, offline)")
    st = find_stream(spec["caption"], "ishowspeed", streamer="ishowspeed", platform="youtube",
                     timestamp=spec["clip_start"])
    st["notes"] = [n for n in st["notes"] if "not set" not in n] + [
        "Offline run: VOD lookup skipped. With YOUTUBE_API_KEY set, find-stream lists Speed's VOD parts; add "
        "--clip-url ... --refine and the audio check picks the part that contains this moment."]
    write_json(out / "stream.json", st)
    print(f"   timestamp {st['timestamp']}  window {st['window']['start']} -> {st['window']['end']}")

    print("\n== PART 3  edit DNA from the user's beats (annotated mode)")
    dna = from_beats(spec)
    write_json(out / "edit_dna.json", dna)
    write_text(out / "edit_dna.md", to_markdown(dna))
    for b in dna["beats"]:
        print(f"   {b['clip_t']:>5.1f}s  {b['src_tc']}  {b['role']:9} {b['what']}")
    for c in dna["rule_checks"]:
        print(f"   check: {c['rule']}: {c['detail']}")

    print("\n== PART 4B  auto-cut plan (short-form-clip-editor rules, timestamps only)")
    edl, rep = plan_cut(spec, platform="youtube", hook_text=spec.get("hook"))
    write_json(out / "edl_v2_youtube.json", edl)
    for r in rep:
        print(f"   {r}")

    print("\n== PART 5  retention fix: v1 started at 03:28:08 and dropped at 0:04")
    v1 = {"schema": "edl/1", "platform": "tiktok", "segments": [{"src_in": spec["clip_start"], "src_out": None}],
          "beats": spec["beats"], "source": {"streamer": spec["streamer"]}}
    write_json(out / "edl_v1_tiktok.json", v1)
    plan = plan_fix(v1, 4.0, lead=0.5)
    txt = report(plan, "0:04.0 (given by the user)")
    ig = apply_fix(v1, plan, "instagram")
    write_json(out / "edl_v1_instagram_fixed.json", ig)
    write_json(out / "retention_plan.json", plan)
    write_text(out / "retention_plan.txt", txt + "\n")
    print("   " + txt.replace("\n", "\n   "))
    print(f"   (your 2.1 s = lead 0.6 s: trim {plan_fix(v1, 4.0, lead=0.6)['trim']}s)")
    print(f"\n   new Instagram in-point: {fmt_tc(ig['segments'][0]['src_in'])}; outputs in {out}")
    return {"stream": st, "dna": dna, "edl": edl, "plan": plan}


__all__ = ["run", "Namespace"]
