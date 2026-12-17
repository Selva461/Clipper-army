"""Optional Claude calls (Messages API over plain HTTPS, no SDK needed).

Only used when ANTHROPIC_API_KEY is set. Everything else in the pipeline works without it;
LLM steps then write their prompt to a file you can paste into Claude yourself.
Model IDs change over time — see https://docs.claude.com/en/docs/about-claude/models
"""
from __future__ import annotations

import base64
import json
import re
from pathlib import Path

from .common import ClipperError, env, http_json

API = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-sonnet-5-5"


def available() -> bool:
    return bool(env("ANTHROPIC_API_KEY"))


def image_block(path: str | Path) -> dict:
    data = base64.b64encode(Path(path).read_bytes()).decode()
    media = "image/png" if str(path).lower().endswith(".png") else "image/jpeg"
    return {"type": "image", "source": {"type": "base64", "media_type": media, "data": data}}


def ask(system: str, content: str | list, *, max_tokens: int = 4000, model: str | None = None) -> str:
    key = env("ANTHROPIC_API_KEY")
    if not key:
        raise ClipperError("ANTHROPIC_API_KEY not set (optional — only the LLM steps need it).")
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
    body = {"model": model or env("CLIPPER_MODEL", DEFAULT_MODEL), "max_tokens": max_tokens, "system": system,
            "messages": [{"role": "user", "content": blocks}]}
    data = http_json("POST", API, headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                                           "content-type": "application/json"}, json_body=body, timeout=300)
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")


def parse_json(text: str):
    """First JSON object/array in a model reply (tolerates ```json fences and chatter)."""
    m = re.search(r"```(?:json)?\s*(.+?)```", text, re.S)
    if m:
        text = m.group(1)
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise ClipperError(f"No JSON in model reply: {text[:200]}")
    start = min(starts)
    for end in range(len(text), start, -1):
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            continue
    raise ClipperError(f"Couldn't parse JSON from model reply: {text[:200]}")
