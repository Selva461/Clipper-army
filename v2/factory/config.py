"""Channel settings live in factory/channels.json (numbers and times), never in code."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = HERE.parent
REQUIRED = {"name", "yt_token", "folders", "writer", "bank_target", "youtube", "instagram", "policy"}


def load(path: Path | None = None) -> dict:
    cfg = json.loads((path or HERE / "channels.json").read_text(encoding="utf-8"))
    for key, ch in cfg["channels"].items():
        missing = REQUIRED - ch.keys()
        if missing:
            raise ValueError(f"channels.json: channel {key} is missing {', '.join(sorted(missing))}")
        if ch["writer"] not in (None, "a", "b"):
            raise ValueError(f"channels.json: channel {key}: writer must be null, \"a\" or \"b\" (the fastcraft banks)")
    return cfg
