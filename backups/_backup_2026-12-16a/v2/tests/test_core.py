"""v2 word timing without Whisper. Run: ..\\.venv\\Scripts\\python.exe -m pytest v2\\tests -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import line_words, sentence_case  # noqa: E402


def test_line_words_fill_each_line_span_in_order():
    lines = [{"text": "i found the cash."}, {"text": "What now?"}]
    ws = line_words(lines, [{"start": 0.0, "end": 2.0}, {"start": 2.5, "end": 3.5}])
    assert [w["text"] for w in ws] == ["I", "found", "the", "cash.", "What", "now?"]
    assert ws[0]["start"] == 0.0 and abs(ws[3]["end"] - 2.0) < 1e-3   # first line exactly fills its span
    assert ws[4]["start"] == 2.5 and abs(ws[5]["end"] - 3.5) < 1e-3   # second line starts after the pause
    assert all(a["end"] <= b["start"] + 1e-6 for a, b in zip(ws, ws[1:]))  # no overlaps
    assert ws[3]["end"] - ws[3]["start"] > ws[2]["end"] - ws[2]["start"]  # longer word, longer time


def test_sentence_case_fixes_lowercase_speech():
    ws = sentence_case([{"text": t} for t in ["so", "i'm", "out.", "bye"]])
    assert [w["text"] for w in ws] == ["So", "I'm", "out.", "Bye"]
