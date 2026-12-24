"""Narration and captions: is what the viewer hears the same as what was written, in time, at a pace people can follow?"""
from __future__ import annotations

import re
import statistics
from difflib import SequenceMatcher
from pathlib import Path

NUMBER = set("""zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen
twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million and""".split())


def cues(srt: Path) -> list[dict]:
    """[{start, end, text}] from a .srt file."""
    out = []
    for block in re.split(r"\n\s*\n", srt.read_text(encoding="utf-8-sig").replace("\r", "").strip()):
        lines = block.split("\n")
        at = next((i for i, x in enumerate(lines) if "-->" in x), None)
        if at is None:
            continue
        a, b = (sum(float(x) * k for x, k in zip(re.split("[:]", t.strip().replace(",", ".")), (3600, 60, 1))) for t in lines[at].split("-->"))
        out.append({"start": a, "end": b, "text": " ".join(lines[at + 1:]).strip()})
    return out


def plain(text: str) -> list[str]:
    """Words to compare. Numbers are dropped: "200" and "two hundred" are the same thing said two ways."""
    return [w for w in re.sub(r"[^\w\s]", "", text.lower().replace("-", " ")).split() if w not in NUMBER and not w[0].isdigit()]


def alike(a: str, b: str) -> bool:
    """Names are often heard with another spelling (Thorismund, Torismund)."""
    return a == b or SequenceMatcher(None, a, b).ratio() >= 0.7


def heard(written: list[dict], spoken: list[dict]) -> dict:
    """written: caption lines with times; spoken: Whisper's words with times. How much was understood, which stretches
    of three or more words were not, and how far the captions are from the voice."""
    # only a line whose first word is compared can tell the timing: "Two hundred chariots" is compared from "chariots"
    want = [(w, c, i == 0 and plain(c["text"].split()[0]) != []) for c in written for i, w in enumerate(plain(c["text"]))]
    got = [(w, s) for s in spoken for w in plain(s["text"])]
    a, b = [w for w, _, _ in want], [w for w, _ in got]
    ok, late = [False] * len(a), []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        for i in range(i1, i2):
            near = range(j1, j2) if op != "equal" else [j1 + i - i1]
            j = next((j for j in near if alike(a[i], b[j])), None)
            joined = op != "equal" and a[i] in "".join(b[j1:j2])                     # "every one" heard as "everyone"
            ok[i] = j is not None or joined
            if want[i][2] and op == "equal":
                late.append(got[j][1]["start"] - want[i][1]["start"])
    lost, i = [], 0
    while i < len(ok):
        k = i
        while k < len(ok) and not ok[k]:
            k += 1
        if k - i >= 3:
            lost.append({"at": round(want[i][1]["start"], 1), "words": " ".join(a[i:k])})
        i = max(k, i + 1)
    return {"understood": round(sum(ok) / len(ok), 3) if ok else 1.0, "lost": lost,
            "late": round(statistics.median(late), 2) if late else 0.0}


def pace(spoken: list[dict]) -> dict:
    """Words a minute while the voice is talking, when it starts, and its longest pause."""
    if not spoken:
        return {"words": 0, "wpm": 0, "starts": None, "pause": (0.0, 0.0)}
    gaps = [(b["start"] - a["end"], a["end"]) for a, b in zip(spoken, spoken[1:])] or [(0.0, 0.0)]
    talking = spoken[-1]["end"] - spoken[0]["start"] - sum(g for g, _ in gaps if g > 0.6)
    length, at = max(gaps)
    return {"words": len(spoken), "wpm": round(len(spoken) / max(talking, 0.1) * 60), "starts": round(spoken[0]["start"], 2), "pause": (round(length, 1), round(at, 1))}


def reading(written: list[dict]) -> dict:
    """Caption lines that are too quick to read, and lines that overlap."""
    quick = [{"at": round(c["start"], 1), "text": c["text"], "cps": round(len(c["text"]) / max(c["end"] - c["start"], 0.01), 1)} for c in written]
    return {"quick": [q for q in quick if q["cps"] > 25], "overlap": [round(b["start"], 1) for a, b in zip(written, written[1:]) if b["start"] < a["end"] - 0.05],
            "ends": written[-1]["end"] if written else 0.0}
