"""What can be heard in a video: the app's own Whisper, on the processor, so a battle film being drawn keeps the graphics card."""
from __future__ import annotations

import os
from pathlib import Path


def hear(final: Path, names: str = "") -> list[dict]:
    """[{start, end, text}] for every word. names: spellings Whisper should expect."""
    os.environ.setdefault("WHISPER_DEVICE", "cpu")
    from clipper.captions import transcribe
    return transcribe(final, cache=False, prompt=names or None)["words"]
