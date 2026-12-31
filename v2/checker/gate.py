"""One video in, one answer out: pass, fail or wait. The answer and all numbers are kept beside the video in quality.json.

    pass  it may be posted
    fail  a known mistake, a confirmed serious fault, a broken file, or a score under the bar: held, with the reason
    wait  Gemini could not answer now: asked again later, never posted unchecked

Good mistakes and bad mistakes (Avles, 24 Dec 2026): a mistake that is already on the list is a bad one and always stops the
video. A new one is written on the list, so it can only happen once. Videos made to try something ("test" in meta.json) get
TEST_ROOM under the bar, because new things are allowed to be a little rough; the list of past mistakes still counts for them."""
from __future__ import annotations

import json
import statistics
import time
from pathlib import Path
from typing import Callable

from . import lessons as past, rules, words
from .measure import measure
from .rules import Finding
from .watch import WORDS, Busy, Gemini

BAR_FILE = Path(__file__).resolve().parent / "bar.json"
CLOSE_CALL = 0.5          # a score this near the bar is asked a second time; the middle of both counts
TEST_ROOM = 1.0
PART_FLOOR = 4.0          # no single part may be this bad, however good the rest is
RAISE_AFTER = 5           # this many passed videos in a row at least half a point over the bar move it up half a point
WHOLE_VIDEO = {"promise-without-answer"}      # can't be judged from a 4 second clip: a yes needs `answered` to be empty too


def bar(file: Path = BAR_FILE) -> dict:
    return json.loads(file.read_text(encoding="utf-8"))


def raise_bar(score: float, file: Path = BAR_FILE) -> dict:
    """Remember a passed score; when we are clearly better than the bar, the bar moves up. It never moves down."""
    b = bar(file)
    b["recent"] = (b["recent"] + [score])[-RAISE_AFTER:]
    if len(b["recent"]) == RAISE_AFTER and min(b["recent"]) >= b["bar"] + 0.5 and b["bar"] < b["goal"]:
        b["bar"], b["recent"] = min(b["goal"], b["bar"] + 0.5), []
    part = file.with_suffix(".part")
    part.write_text(json.dumps(b, indent=1) + "\n", encoding="utf-8")
    part.replace(file)
    return b


def stamp(final: Path) -> list[int]:
    s = final.stat()
    return [s.st_size, s.st_mtime_ns // 1_000_000]


def answer(folder: Path) -> dict | None:
    """The kept answer, if it is about the file that is there now. A redrawn video is a new video."""
    f, final = folder / "quality.json", folder / "final.mp4"
    if not f.exists():
        return None
    old = json.loads(f.read_text(encoding="utf-8"))
    return old if not final.exists() or old["file"] == stamp(final) else None


def write(folder: Path, result: dict) -> dict:
    part = folder / "quality.part"
    part.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    part.replace(folder / "quality.json")
    return result


def approve(folder: Path) -> dict:
    """A person watched it and said yes: that counts as a pass for this very file."""
    old = json.loads(f.read_text(encoding="utf-8")) if (f := folder / "quality.json").exists() else {"video": f"{folder.parent.name}/{folder.name}", "title": "", "found": [], "score": None}
    return write(folder, {**old, "file": stamp(folder / "final.mp4"), "answer": "pass", "why": [], "ok_by": "Avles"})


def listen(folder: Path, m: dict, hear: Callable | None) -> list[Finding]:
    """Narration and captions against each other. Without a .srt only pace and pauses are checked."""
    if hear is None or m["sound"] is None:
        return []
    srt = folder / "captions.srt"
    written = words.cues(srt) if srt.exists() else None
    names = " ".join(sorted({w for c in written or [] for w in c["text"].split()[1:] if w[:1].isupper()}))[:200]
    spoken = hear(folder / "final.mp4", names)
    return rules.speech(words.pace(spoken), words.heard(written, spoken) if written else None, words.reading(written) if written else None,
                        m["seconds"], m["width"] > m["height"])


def seen(g: Gemini, asked: list[dict], all_: list[dict], video: str, where: str) -> list[Finding]:
    """Gemini's faults and past mistakes, after the second look."""
    got = g.faults(asked)
    known = {x["id"]: x for x in asked}
    yes = [a for a in got["lessons"] if a["seen"] == "yes" and a["id"] in known]
    out = [Finding(a["id"], True, known[a["id"]]["what"], known=True) for a in yes if a["id"] in WHOLE_VIDEO and not got["answered"].strip()]
    near = [a for a in yes if a["id"] not in WHOLE_VIDEO and a["at"] >= 0]
    serious = [f for f in got["faults"] if f["severity"] >= 3]
    claims = [{"at": a["at"], "claim": f"The answer to this question is yes: {known[a['id']]['ask']}", "words": known[a["id"]].get("words", False)} for a in near] + [{"at": f["at"], "claim": f["what"], "words": f["area"] in WORDS} for f in serious]
    agreed = g.confirm(claims) if claims else []
    for a, ok in zip(near, agreed):
        out.append(Finding(a["id"], ok, known[a["id"]]["what"] + ("" if ok else " (not seen on a second look)"), round(a["at"], 1), known=ok))
    taken = [a["at"] for a, ok in zip(near, agreed) if ok]
    for f, ok in zip(serious, agreed[len(near):]):
        if ok and any(abs(t - f["at"]) <= 1.5 for t in taken):
            continue                                                      # the same moment is already reported as a past mistake
        out.append(Finding("new: " + f["area"], ok, f["what"] + ("" if ok else " (not seen on a second look)"), round(f["at"], 1)))
        if ok:
            past.add(all_, f["what"], ask=f["question"], where=where, video=video, state="watching", words=f["area"] in WORDS)
    out += [Finding(f["area"], False, f["what"], round(f["at"], 1)) for f in got["faults"] if f["severity"] < 3]
    return out


def judge(folder: Path, channel: str = "", *, hear: Callable | None = None, gemini=Gemini, lessons_file: Path = past.FILE, bar_file: Path = BAR_FILE,
          count: bool = True) -> dict:
    """Check one folder (final.mp4, and if there: captions.srt, meta.json). count=False: a trial that changes no list and no bar."""
    folder = Path(folder)
    final = folder / "final.mp4"
    old, meta_f = answer(folder), folder / "meta.json"
    if old and old["answer"] != "wait":
        return old
    meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    name, all_ = f"{folder.parent.name}/{folder.name}", past.load(lessons_file)
    result = {"video": name, "title": meta.get("title", ""), "file": stamp(final), "at": time.strftime("%Y-%m-%d %H:%M"), "answer": "", "why": [], "score": None}
    looked, scores = False, []
    if old:                                                               # Gemini was busy last time: what is done stays done
        m, found, looked, scores = old["measured"], [Finding(**f) for f in old["found"]], old["looked"], old["scores"]
    else:
        m = measure(final)
        found = rules.picture(m) + rules.sounds(m) + listen(folder, m, hear)
        by_rule = {x["rule"]: x for x in all_ if x.get("rule")}
        for f in found:
            f.known = f.block and f.rule in by_rule
    result["measured"], result["found"] = m, [f.dict() for f in found]
    if not any(f.block for f in found):                                   # a broken file is not worth a Gemini call
        b = bar(bar_file)
        need = b["bar"] - (TEST_ROOM if meta.get("test") else 0)
        try:
            with gemini(final, m["seconds"]) as g:
                if not looked:
                    found += seen(g, past.to_ask(all_, channel), all_, name, channel.split("_")[0] or "all")
                    looked = True
                if not count or not any(f.block for f in found):          # scores are scarce: none for a video that is stopped already
                    if not scores:
                        scores.append(g.rate())
                    if len(scores) == 1 and abs(scores[0]["overall"] - need) <= CLOSE_CALL:
                        scores.append(g.rate())
        except Busy as e:
            if count:
                past.save(all_, lessons_file)
            return write(folder, {**result, "found": [f.dict() for f in found], "looked": looked, "scores": scores,
                                  "answer": "wait", "why": [f"Gemini could not answer yet: {e}"[:600]]})
        if scores:
            parts = {k: statistics.median(s[k] for s in scores) for k, v in scores[0].items() if isinstance(v, (int, float))}
            result |= {"score": parts["overall"], "parts": parts, "bar": need, "fixes": scores[0].get("fixes", [])}
            if parts["overall"] < need:
                found.append(Finding("score", True, f"score {parts['overall']:g} of 10, the bar is {need:g}. First fix: {(result['fixes'] or ['-'])[0]}"))
            low = [f"{k.replace('_', ' ')} {v:g}" for k, v in parts.items() if v < PART_FLOOR]
            if low:
                found.append(Finding("weak_part", True, f"too weak: {', '.join(low)}"))
    stops = [f for f in found if f.block]
    result |= {"answer": "fail" if stops else "pass", "found": [f.dict() for f in found],
               "why": [("KNOWN MISTAKE AGAIN: " if f.known else "") + f.text + (f" ({f.at:g} s)" if f.at is not None and f"{f.at:g}" not in f.text else "") for f in sorted(stops, key=lambda f: not f.known)]}
    if count:
        for f in stops:
            x = next((x for x in all_ if x["id"] == f.rule or x.get("rule") == f.rule), None)
            if x:
                past.caught(all_, x["id"], name)
        past.save(all_, lessons_file)
        if not stops:
            raise_bar(result["score"], bar_file)
    return write(folder, result)
