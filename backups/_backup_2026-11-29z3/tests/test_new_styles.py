"""The three new caption looks render and pass QA."""
import json
import shutil
import tempfile
from pathlib import Path

import pytest

from clipper.cutter import plan_cut
from clipper.render import render
from tests.test_media_pipeline import OFF, make_source

TMP = Path(tempfile.mkdtemp())
SRC = TMP / "source.mp4"
make_source(SRC)
Path(str(SRC) + ".transcript.json").write_text(json.dumps({"words": [
    {"start": 6.0 + i * 0.4, "end": 6.35 + i * 0.4, "text": w} for i, w in enumerate("no way he just did that bro".split())],
    "lines": [{"start": 6.0, "end": 8.8, "text": "no way he just did that bro"}]}))


@pytest.mark.parametrize("style", ["yellow_pop", "cyan_pop", "pink_pop"])
def test_style_renders(style):
    m = {"beats": [{"t": OFF + 5, "role": "stakes"}, {"t": OFF + 21, "role": "payoff"},
                   {"t": OFF + 23, "role": "reaction"}], "streamer": "Synthetic"}
    edl, _ = plan_cut(m, source=SRC, file_offset=OFF, style=style, hook_text="Speed thought he was safe",
                      facecam={"x": 0.0, "y": 0.0, "w": 0.3, "h": 0.3})
    assert edl["style"] == style
    qa = render(edl, SRC, TMP / f"{style}.mp4", platform="instagram")
    assert qa["passed"], [c for c in qa["checks"] if not c["ok"]]
