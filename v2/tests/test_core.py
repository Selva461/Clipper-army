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


def test_llm_skips_a_reply_cut_off_at_the_token_cap_and_asks_gemini_low_thinking(monkeypatch):
    from clipper import llm as L
    import core
    calls = []

    def fake_call(p, system, blocks, max_tokens, model, thinking=None):
        calls.append((p, max_tokens, thinking))
        L.LAST.clear()
        L.LAST.update(provider=p, model="m", finish="length" if p == "groq" else "STOP")
        return "cut" if p == "groq" else '{"ok": 1}'

    monkeypatch.setattr(L, "providers", lambda: ["gemini", "groq"])
    monkeypatch.setattr(L, "_call", fake_call)
    assert core.llm("", "hi", max_tokens=1000) == {"ok": 1}
    assert calls == [("groq", 1000, None), ("gemini", 3000, "low")]


def test_limit_kind_reads_groq_and_gemini_429s():
    from core import limit_kind
    assert limit_kind("HTTP 429: Rate limit reached for model openai/gpt-oss-120b on requests per day (RPD)") == "day"
    assert limit_kind("HTTP 429: Rate limit reached ... on tokens per minute (TPM): Limit 8000") == "minute"
    assert limit_kind('HTTP 429: quota "GenerateRequestsPerDayPerProjectPerModel-FreeTier"') == "day"
    assert limit_kind("HTTP 429: You exceeded your current quota") == "minute"
    assert limit_kind("HTTP 503: overloaded") is None


def _fake(monkeypatch, errors):
    from clipper import llm as L
    import core
    monkeypatch.setattr(core, "_SPENT", set())
    monkeypatch.setattr(L, "providers", lambda: ["gemini", "groq"])
    calls = []

    def fake_call(p, system, blocks, max_tokens, model, thinking=None):
        calls.append(p)
        err = errors[p].pop(0) if errors[p] else None
        if err:
            raise RuntimeError(err)
        L.LAST.clear()
        L.LAST.update(finish="STOP")
        return '{"ok": 1}'
    monkeypatch.setattr(L, "_call", fake_call)
    return core, calls


def test_llm_stops_with_quota_spent_when_every_daily_quota_is_gone(monkeypatch):
    import pytest
    core, calls = _fake(monkeypatch, {"groq": ["429 requests per day (RPD)"], "gemini": ["429 PerDay quota"]})
    with pytest.raises(core.QuotaSpent):
        core.llm("", "hi")
    with pytest.raises(core.QuotaSpent):  # later calls in the same run don't knock again
        core.llm("", "hi")
    assert calls == ["groq", "gemini"]


def test_llm_waits_out_a_per_minute_limit(monkeypatch):
    core, calls = _fake(monkeypatch, {"groq": ["429 tokens per minute (TPM)"], "gemini": ["429 per minute"]})
    slept = []
    monkeypatch.setattr(core.time, "sleep", slept.append)
    assert core.llm("", "hi") == {"ok": 1}
    assert slept == [core.MINUTE_WAIT_S] and calls == ["groq", "gemini", "groq"]
