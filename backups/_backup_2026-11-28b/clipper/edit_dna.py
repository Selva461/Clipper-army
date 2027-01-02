"""PART 3 — Edit DNA Extractor: what did the human editor keep, cut, reorder, zoom, caption?

Two modes:
  * measured  (--clip + --source): audio alignment (kept/cut/reordered/inserted audio),
    crop/zoom/layout tracking, loudness, optional transcripts, then an optional Claude pass
    (prompts/edit_dna_prompt.md) that explains WHY, beat by beat.
  * annotated (--beats): human timestamps only. Computes everything timestamps can tell
    (beat timing, gaps, rule checks) and marks the rest as unknown — nothing is invented.

Outputs: edit_dna.json, edit_dna.md, human_edit.edl.json (the editor's cut, re-renderable),
prompt.md (+ contact sheet) for pasting into Claude when no API key is set.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .common import (PROMPTS_DIR, ClipperError, fmt_clip, fmt_tc, parse_tc, read_json, write_json, write_text)

HOOK_WINDOW = 1.5
MAX_REACTION_HOLD = 4.0


# ------------------------------------------------------------------ annotated mode
def from_beats(spec: dict, clip_duration: float | None = None) -> dict:
    """Human-labelled beats (stream time) -> DNA. Assumes no internal cuts (stated in 'assumptions')."""
    start = parse_tc(spec["clip_start"])
    beats = sorted(({**b, "src": parse_tc(b["t"])} for b in spec["beats"]), key=lambda b: b["src"])
    for b in beats:
        b["clip_t"] = round(b["src"] - start, 2)
    role = {b["role"]: b for b in beats}
    stakes, payoff, reaction = role.get("stakes"), role.get("payoff"), role.get("reaction")
    gaps = [{"from": a["label"], "to": b["label"], "seconds": round(b["src"] - a["src"], 2)} for a, b in zip(beats, beats[1:])]
    checks = []
    if stakes:
        late = round(stakes["clip_t"] - HOOK_WINDOW, 2)
        checks.append({"rule": "stakes visible <= 1.5 s", "pass": stakes["clip_t"] <= HOOK_WINDOW,
                       "detail": f"stakes at {fmt_clip(stakes['clip_t'])}" + (f": {late}s late; trim >= {late}s of setup or open cold"
                                                                             if late > 0 else "")})
    checks.append({"rule": "no dead air in setup", "pass": None, "detail": "needs the clip/source audio to measure"})
    if reaction:
        checks.append({"rule": "ends on reaction (<= 4 s)", "pass": None if clip_duration is None
                       else clip_duration - reaction["clip_t"] <= MAX_REACTION_HOLD,
                       "detail": "clip end unknown (needs the clip file)" if clip_duration is None
                       else f"ends {clip_duration - reaction['clip_t']:.1f}s after the reaction starts"})
    if payoff and reaction and reaction["src"] - payoff["src"] > 3.0:
        checks.append({"rule": "payoff -> reaction gap", "pass": None,
                       "detail": f"{reaction['src'] - payoff['src']:.1f}s between payoff and reaction: check it's "
                                 "visible processing, not dead air (needs footage)"})
    edits = [{"clip_t": b["clip_t"], "src_tc": fmt_tc(b["src"]), "edit": b["edit"], "label": b["label"]}
             for b in beats if b.get("edit")]
    return {
        "schema": "edit-dna/1", "mode": "annotated", "provenance": spec.get("provenance"),
        "assumptions": ["clip starts at clip_start and has no internal cuts (only measurable with the clip file)"],
        "setup_start": {"clip_t": 0.0, "src_tc": fmt_tc(start), "why": "first frame of the clip"},
        "stakes": stakes and {"clip_t": stakes["clip_t"], "src_tc": fmt_tc(stakes["src"]), "what": stakes["label"]},
        "payoff": payoff and {"clip_t": payoff["clip_t"], "src_tc": fmt_tc(payoff["src"]), "what": payoff["label"]},
        "reaction": reaction and {"clip_t": reaction["clip_t"], "src_tc": fmt_tc(reaction["src"]), "what": reaction["label"]},
        "end": {"clip_t": clip_duration, "why": None if clip_duration is None else "end of clip"},
        "beats": [{"clip_t": b["clip_t"], "src_tc": fmt_tc(b["src"]), "role": b["role"], "what": b["label"],
                   "edit": b.get("edit", [])} for b in beats],
        "gaps": gaps, "framing_edits": edits,
        "kept": None, "cut": None, "reordered": None, "captions": None, "sfx": None,
        "unknown": ["kept/cut/reordered (needs the viral clip file + source window)",
                    "crop/zoom positions, captions, SFX (needs the clip file)", "end time (needs the clip file)"],
        "rule_checks": checks,
    }


# -------------------------------------------------------------------- measured mode
def contact_sheet(clip: Path, out: Path, fps: float = 2.0, cols: int = 6) -> Path | None:
    from .media import probe, run
    dur = probe(clip)["duration"]
    rows = max(1, int(np.ceil(dur * fps / cols)))
    vf = (f"fps={fps},scale=180:-2,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=16:fontcolor=white:"
          f"box=1:boxcolor=black@0.6,tile={cols}x{rows}")
    try:
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(clip), "-vf", vf, "-frames:v", "1", str(out)])
    except ClipperError:
        return None
    return out


def loud_peaks(audio: np.ndarray, sr: int = 16000, top: int = 3) -> list[dict]:
    from .media import rms_db
    t, db = rms_db(audio, sr, 0.1)
    if not len(db):
        return []
    sm = np.convolve(db, np.ones(5) / 5, mode="same")
    peaks = []
    for i in np.argsort(sm)[::-1]:
        if all(abs(t[i] - p["clip_t"]) > 2.0 for p in peaks):
            peaks.append({"clip_t": round(float(t[i]), 2), "db": round(float(sm[i]), 1)})
        if len(peaks) >= top:
            break
    return sorted(peaks, key=lambda p: p["clip_t"])


def added_audio(audio: np.ndarray, unmatched: list[dict], sr: int = 16000) -> list[dict]:
    """Unmatched clip audio that isn't silence = inserted SFX / music / meme / voiceover (possible)."""
    from .media import rms_db
    t, db = rms_db(audio, sr, 0.1)
    if not len(db):
        return []
    floor = float(np.percentile(db, 30))
    out = []
    for u in unmatched:
        sel = (t >= u["clip_in"]) & (t < u["clip_out"])
        if sel.any() and float(db[sel].mean()) > floor:
            out.append({"clip_t": round(u["clip_in"], 2), "seconds": round(u["clip_out"] - u["clip_in"], 2),
                        "what": "audio not in the source (likely SFX / music / meme insert)", "confidence": "possible"})
    return out


def human_edit_edl(al: dict, crops: list[dict], file_offset: float, source: Path) -> dict:
    """The editor's cut as our EDL, with framing from crop tracking (median per segment)."""
    segs = []
    for s in al["segments"]:
        inside = [c for c in crops if c.get("ok") and s["clip_in"] <= c["t"] < s["clip_out"]]
        frame = {"layout": "fit"}
        if inside:
            lay = max(set(c["layout"] for c in inside), key=lambda L: sum(c["layout"] == L for c in inside))
            if lay == "fill":
                frame = {"layout": "fill", "zoom": float(np.median([c["zoom"] for c in inside])),
                         "cx": float(np.median([c["cx"] for c in inside])), "cy": float(np.median([c["cy"] for c in inside]))}
            elif lay in ("fit", "split"):
                frame = {"layout": lay}
        segs.append({"src_in": s["src_in"], "src_out": s["src_out"], **frame})
    return {"schema": "edl/1", "platform": "youtube", "source": {"file": str(source), "file_offset_sec": file_offset},
            "layout": "fit", "segments": segs, "captions": {"mode": "auto"},
            "note": "reconstructed from the viral clip; split layouts need a facecam rect before rendering"}


def extract(clip: str | Path, source: str | Path, file_offset: float, *, beats: dict | None = None,
            transcribe: bool = False, llm: bool = False, out_dir: str | Path = ".") -> dict:
    from .align import align_audio
    from .media import decode_audio, probe

    clip, source, out_dir = Path(clip), Path(source), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ca, sa = decode_audio(clip), decode_audio(source)
    al = align_audio(ca, sa, ref_offset=file_offset)
    if not al["segments"]:
        raise ClipperError("The clip's audio doesn't match this source window. Wrong VOD part or window? "
                           "Widen the window (find-stream --before/--after) or check the timestamp.")
    try:
        from .crop_track import crop_events, track_crops
        crops = track_crops(clip, source, al["segments"], file_offset)
        cev = crop_events(crops)
    except ImportError:
        crops, cev = [], [{"note": "opencv not installed: crop/zoom tracking skipped"}]
    info = probe(clip)
    dur = info["duration"]
    segs = al["segments"]
    kept = [{"clip": [s["clip_in"], s["clip_out"]], "src": [fmt_tc(s["src_in"]), fmt_tc(s["src_out"])],
             "seconds": round(s["src_out"] - s["src_in"], 2)} for s in segs]
    cuts = [e for e in al["events"] if e["type"] == "cut"]
    reorders = [e for e in al["events"] if e["type"] in ("reorder", "replay", "cold_open")]
    peaks = loud_peaks(ca)
    measured = {
        "clip_duration": round(dur, 2), "vertical": (info["width"], info["height"]) == (1080, 1920) or
        (info["height"] or 0) > (info["width"] or 0), "speed": al["speed"], "coverage": al["coverage"],
        "kept": kept, "cuts": [{**c, "removed_src": [fmt_tc(x) for x in c["removed_src"]]} for c in cuts],
        "reordered": reorders, "unmatched_audio": al["unmatched"], "added_audio": added_audio(ca, al["unmatched"]),
        "crop_events": cev, "crop_samples": crops, "loudness_peaks": peaks,
        "source_used": [fmt_tc(min(s["src_in"] for s in segs)), fmt_tc(max(s["src_out"] for s in segs))],
        "source_removed_s": round(sum(c["removed_s"] for c in cuts), 2),
    }
    transcripts = {}
    if transcribe:
        from .captions import transcribe as tr
        transcripts = {"clip": tr(clip)["lines"], "source": [{**ln, "src_tc": fmt_tc(ln["start"] + file_offset)}
                                                               for ln in tr(source)["lines"]]}
    dna = {"schema": "edit-dna/1", "mode": "measured", "clip": str(clip), "source": str(source),
           "file_offset_sec": file_offset, "measured": measured, "transcripts": transcripts or None}
    if beats:  # human labels, mapped into clip time through the alignment
        mapped = []
        for b in beats.get("beats", []):
            t = parse_tc(b["t"])
            ct = next((s["clip_in"] + (t - s["src_in"]) / al["speed"] for s in segs if s["src_in"] <= t <= s["src_out"]), None)
            mapped.append({**b, "clip_t": None if ct is None else round(ct, 2), "in_clip": ct is not None})
        dna["beats"] = mapped
        stakes = next((b for b in mapped if b.get("role") == "stakes" and b["in_clip"]), None)
        react = next((b for b in mapped if b.get("role") == "reaction" and b["in_clip"]), None)
        dna["rule_checks"] = [
            {"rule": "stakes visible <= 1.5 s", "pass": bool(stakes and stakes["clip_t"] <= HOOK_WINDOW),
             "detail": f"stakes at {fmt_clip(stakes['clip_t'])}" if stakes else "stakes beat not in clip"},
            {"rule": "ends on reaction (<= 4 s)", "pass": bool(react and dur - react["clip_t"] <= MAX_REACTION_HOLD),
             "detail": f"{dur - react['clip_t']:.1f}s after reaction" if react else "no reaction beat in clip"}]
    else:
        dna["heuristic_beats"] = {"reaction_candidates": peaks,
                                  "note": "loudest moments; label beats with --beats or the LLM pass"}

    edl = human_edit_edl(al, crops, file_offset, source)
    write_json(out_dir / "human_edit.edl.json", edl)
    sheet = contact_sheet(clip, out_dir / "contact_clip.jpg")
    compact = {k: v for k, v in measured.items() if k != "crop_samples"}
    prompt = (PROMPTS_DIR / "edit_dna_prompt.md").read_text(encoding="utf-8")
    import json
    prompt = (prompt.replace("{MEASURED}", "```json\n" + json.dumps(compact, indent=1) + "\n```")
              .replace("{TRANSCRIPTS}", "```json\n" + json.dumps(transcripts, indent=1) + "\n```" if transcripts
                       else "(not transcribed — run with --transcribe)")
              .replace("{BEATS}", "```json\n" + json.dumps(dna.get("beats"), indent=1) + "\n```" if beats else "(none)"))
    write_text(out_dir / "prompt.md", prompt)
    if llm:
        from .llm import ask, image_block, parse_json
        blocks = [{"type": "text", "text": prompt}] + ([image_block(sheet)] if sheet else [])
        dna["llm_analysis"] = parse_json(ask("You reverse-engineer short-form video edits. JSON only.", blocks))
    write_json(out_dir / "edit_dna.json", dna)
    write_text(out_dir / "edit_dna.md", to_markdown(dna))
    return dna


# --------------------------------------------------------------------------- report
def to_markdown(dna: dict) -> str:
    L = [f"# Edit DNA ({dna['mode']})", ""]
    if dna["mode"] == "annotated":
        if dna.get("provenance"):
            L += [f"> {dna['provenance']}", ""]
        L += ["| clip time | stream time | role | what | edit |", "|---|---|---|---|---|"]
        L += [f"| {fmt_clip(b['clip_t'])} | {b['src_tc']} | {b['role']} | {b['what']} | {', '.join(b['edit'])} |"
              for b in dna["beats"]]
        L += ["", "**Gaps**", ""] + [f"- {g['from']} → {g['to']}: {g['seconds']}s" for g in dna["gaps"]]
        L += ["", "**Unknown without the clip file**", ""] + [f"- {u}" for u in dna["unknown"]]
    else:
        m = dna["measured"]
        L += [f"- duration {m['clip_duration']}s, speed {m['speed']}x, {int(m['coverage'] * 100)}% of the audio found in the source",
              f"- source used {m['source_used'][0]} → {m['source_used'][1]}, {m['source_removed_s']}s cut out", "",
              "| kept (clip) | from stream | seconds |", "|---|---|---|"]
        L += [f"| {fmt_clip(k['clip'][0])}–{fmt_clip(k['clip'][1])} | {k['src'][0]}–{k['src'][1]} | {k['seconds']} |" for k in m["kept"]]
        L += ["", "**Cuts / reorders**", ""] + [f"- {fmt_clip(c['at_clip'])}: cut {c['removed_s']}s ({c['removed_src'][0]}–{c['removed_src'][1]})" for c in m["cuts"]]
        L += [f"- {fmt_clip(r['at_clip'])}: {r['type']} — {r.get('note', '')}" for r in m["reordered"]]
        L += ["", "**Framing**", ""] + [f"- {fmt_clip(e['t'])}: {e['type']} {e.get('from', '')}→{e.get('to', '')}" for e in m["crop_events"] if "t" in e]
        L += ["", "**Added audio (possible SFX/music)**", ""] + [f"- {fmt_clip(a['clip_t'])} for {a['seconds']}s" for a in m["added_audio"]]
        L += ["", "**Loudest moments (reaction candidates)**", ""] + [f"- {fmt_clip(p['clip_t'])} ({p['db']} dB)" for p in m["loudness_peaks"]]
    if dna.get("rule_checks"):
        L += ["", "**Rule checks**", ""]
        L += [f"- {'PASS' if c['pass'] else ('FAIL' if c['pass'] is False else '??  ')} {c['rule']}: {c['detail']}" for c in dna["rule_checks"]]
    if dna.get("llm_analysis"):
        la = dna["llm_analysis"]
        L += ["", "## Why (Claude)", ""] + [f"- {fmt_clip(b.get('clip_t'))} **{b.get('role')}**: {b.get('what')} — {b.get('why')}" for b in la.get("beats", [])]
        L += ["", "**Rules learned**", ""] + [f"- {r}" for r in la.get("rules_learned", [])]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------ cli
def add_args(p) -> None:
    p.add_argument("--clip", help="the viral clip file")
    p.add_argument("--source", help="source window file (from `fetch` / find-stream download_cmd)")
    p.add_argument("--file-offset", help="stream time where the source file starts, e.g. 03:27:38")
    p.add_argument("--dir", help="a folder made by `fetch` (has clip.*, source.*, meta.json)")
    p.add_argument("--beats", help="human beats JSON (annotated mode, or to label a measured run)")
    p.add_argument("--transcribe", action="store_true", help="add transcripts (faster-whisper)")
    p.add_argument("--llm", action="store_true", help="ask Claude for the beat-by-beat 'why' (ANTHROPIC_API_KEY)")
    p.add_argument("--out", help="output folder")


def run(args) -> dict:
    beats = read_json(args.beats) if args.beats else None
    clip, source, off = args.clip, args.source, parse_tc(args.file_offset) if args.file_offset else None
    if args.dir:
        d = Path(args.dir)
        meta = read_json(d / "meta.json")
        clip = clip or meta["clip_file"]
        source = source or meta["source_file"]
        off = off if off is not None else meta["file_offset_sec"]
    out = Path(args.out or args.dir or (Path(args.beats).parent if args.beats else "."))
    if clip and source:
        dna = extract(clip, source, off or 0.0, beats=beats, transcribe=args.transcribe, llm=args.llm, out_dir=out)
    elif beats:
        dna = from_beats(beats)
        write_json(out / "edit_dna.json", dna)
        write_text(out / "edit_dna.md", to_markdown(dna))
    else:
        raise ClipperError("Give --clip + --source (+ --file-offset), or --dir, or --beats")
    print(to_markdown(dna))
    print(f"  wrote {out / 'edit_dna.json'}")
    return dna
