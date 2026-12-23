"""Clips end when the conversation ends (not right on the reaction), capped, and only when asked."""
import json
import shutil
import tempfile
from pathlib import Path

from clipper.cutter import plan_cut
from tests.test_media_pipeline import OFF, make_source

TMP = Path(tempfile.mkdtemp())
SRC = TMP / "source.mp4"
make_source(SRC)
M = {"beats": [{"t": OFF + 5, "role": "stakes"}, {"t": OFF + 21, "role": "payoff"},
               {"t": OFF + 23, "role": "reaction"}], "streamer": "Synthetic"}


def with_talk(lines):
    src = TMP / f"s{len(lines)}_{abs(hash(str(lines)))}.mp4"
    shutil.copy(SRC, src)
    Path(str(src) + ".transcript.json").write_text(json.dumps(
        {"words": [], "lines": [{"start": a, "end": b, "text": "x"} for a, b in lines]}))
    return src


def end(edl):
    return edl["segments"][-1]["src_out"] - OFF


def test_off_by_default_ends_on_reaction():
    edl, rep = plan_cut(M, source=with_talk([(24, 30), (30.5, 36)]), file_offset=OFF)
    assert end(edl) < 27.1 and "talk-extended" not in rep


def test_conversation_runs_to_its_last_line():
    edl, rep = plan_cut(M, source=with_talk([(24, 30), (30.5, 36)]), file_offset=OFF, follow_talk=45)
    assert abs(end(edl) - 36.5) < 0.05 and "talk-extended" in rep


def test_stops_at_a_real_pause():
    edl, _ = plan_cut(M, source=with_talk([(24, 30), (34, 38)]), file_offset=OFF, follow_talk=45)
    assert abs(end(edl) - 30.5) < 0.05


def test_never_cuts_mid_line_at_the_cap():
    edl, _ = plan_cut(M, source=with_talk([(24, 30), (30.5, 39)]), file_offset=OFF, follow_talk=10)
    assert abs(end(edl) - 30.5) < 0.05  # second line would pass reaction+10 -> stop after the first
