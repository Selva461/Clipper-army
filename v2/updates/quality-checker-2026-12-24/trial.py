"""One-off: the checker on videos whose faults we already know. Changes no list and no bar. Writes trial.json here."""
import json, os, shutil, sys, time
from pathlib import Path
V2 = Path(r"C:\clipper-army\v2"); sys.path[:0] = [str(V2), str(V2.parent)]
import core
from checker import gate, lessons
from checker.hear import hear
W, A, B = V2 / "work", V2 / "cine/build/all", V2 / "cine/build/ratings"
CASES = {   # name: (video, folder with captions, what we know)
 "one_step": (B / "one_step_before.mp4", W / "emperors/048", "our best: Gemini 8.0 and 7.5; chariot turns on the spot 43 s"),
 "chase_old": (W / "emperors/046/final.mp4", W / "emperors/046", "BAD: floating Darius head"),
 "coldopen_zama": (W / "emperors/019/final.mp4", W / "emperors/019", "BAD: ends on a promise"),
 "family_map": (W / "emperors/028/final.mp4", W / "emperors/028", "BAD: one still map"),
 "marathon0": (W / "emperors/020a/final.mp4", W / "emperors/020a", "unknown, already live"),
 "hattin0": (A / "emperors/film_hattin_part0/final.mp4", A / "emperors/film_hattin_part0", "unknown, new look, not posted"),
 "old_look": (W / "emperors/010/final.mp4", W / "emperors/010", "old look, no captions file"),
 "attila_long": (B / "attila_before.mp4", W / "emperors_brief/005", "BAD: doll, death not shown; Gemini 6.5"),
 "agincourt_old": (W / "emperors_brief/006/final.mp4", W / "emperors_brief/006", "BAD: trees flash past"),
 "pharsalus": (A / "emperors_long/film_pharsalus_brief/final.mp4", A / "emperors_long/film_pharsalus_brief", "BAD: wrong men 159 s, 203 s"),
}
OUT = Path(__file__).with_name("trial.json")
got = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
for name in sys.argv[1:] or CASES:
    video, words, known = CASES[name]
    if got.get(name, {}).get("answer") in ("pass", "fail"):
        continue
    t = time.time(); d = W / f"_trial_{name}" / name; d.mkdir(parents=True, exist_ok=True)
    try:
        if not (d / "final.mp4").exists(): os.link(video, d / "final.mp4")
        for f in ("captions.srt", "meta.json"):
            if (words / f).exists(): shutil.copy(words / f, d / f)
        copy = Path(d.parent) / "lessons.json"; shutil.copy(lessons.FILE, copy)
        bars = Path(d.parent) / "bar.json"; shutil.copy(gate.BAR_FILE, bars)
        r = gate.judge(d, "emperors", hear=hear, lessons_file=copy, bar_file=bars, count=False)
        m = r.pop("measured")
        r["numbers"] = {k: m[k] for k in ("seconds", "motion", "rushing", "dead", "flashes", "stutters", "glitches", "longest_shot", "first_second", "sound")} | {"cuts": len(m["cuts"])}
        kept = r["answer"] == "wait"
        got[name] = r | {"known": known, "took": round(time.time() - t)}
    except Exception as e:
        got[name] = {"answer": "error", "why": [f"{type(e).__name__}: {e}"], "known": known}
        kept = False
    if not kept: shutil.rmtree(d.parent)      # after "wait" the folder stays, so the next run goes on where this one stopped
    OUT.write_text(json.dumps(got, indent=1, ensure_ascii=False), encoding="utf-8")
    print(name, got[name]["answer"], got[name].get("score"), got[name]["why"], got[name].get("took"), flush=True)
