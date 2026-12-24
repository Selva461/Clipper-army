"""The list of past mistakes, lessons.json. Every mistake that was corrected once is looked for in every later video.

words: true = it is about what the voice says, so the second look is longer. A lesson is either measured (`rule` names a rule in rules.py that now catches it) or seen (`ask`, a yes/no question Gemini answers).
state: "active" = proven real. "watching" = found by Gemini once and confirmed on a second look; it becomes active when a second
video has it, or when a person confirms it. Nothing is ever removed automatically."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

FILE = Path(__file__).resolve().parent / "lessons.json"
ASKED = 30                                            # questions in one Gemini call; more makes the answers worse


def load(file: Path = FILE) -> list[dict]:
    return json.loads(file.read_text(encoding="utf-8"))


def save(all_: list[dict], file: Path = FILE) -> None:
    tmp = file.with_suffix(".part")
    tmp.write_text(json.dumps(all_, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(file)


def to_ask(all_: list[dict], channel: str) -> list[dict]:
    """The questions for this channel: active first, then the ones caught most often."""
    mine = [x for x in all_ if x.get("ask") and (x["where"] == "all" or channel.startswith(x["where"]))]
    return sorted(mine, key=lambda x: (x["state"] != "active", -x["caught"]))[:ASKED]


def caught(all_: list[dict], id_: str, video: str) -> None:
    """Another video had this mistake."""
    x = next(x for x in all_ if x["id"] == id_)
    if video not in x["videos"]:
        x["videos"].append(video)
        x["caught"] += 1
        if x["state"] == "watching":
            x["state"] = "active"


def add(all_: list[dict], what: str, *, ask: str = "", rule: str = "", where: str = "all", video: str = "", state: str = "active", fix: str = "",
        words: bool = False) -> dict:
    """Write a new mistake down. The same question or rule twice is one lesson."""
    if bool(ask) == bool(rule):
        raise ValueError("a lesson needs either a yes/no question (ask) or the name of a measured rule (rule)")
    same = next((x for x in all_ if (ask and x.get("ask") == ask) or (rule and x.get("rule") == rule and x["what"] == what)), None)
    if same:
        return same
    base = re.sub(r"[^a-z0-9]+", "-", what.lower()).strip("-")[:40].strip("-")
    id_, n = base, 2
    while any(x["id"] == id_ for x in all_):
        id_, n = f"{base}-{n}", n + 1
    new = {"id": id_, "what": what, "where": where, "state": state, "since": date.today().isoformat(), "caught": 0, "videos": [video] if video else [], "fix": fix,
           **({"ask": ask} if ask else {"rule": rule}), **({"words": True} if words else {})}
    all_.append(new)
    return new
