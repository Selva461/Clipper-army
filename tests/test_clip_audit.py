"""1 Dec audit: re-render badge, stream titles kept out of hooks/captions, AI 429 rest, clear skip reasons."""
import json
import os
import time
from unittest import mock

import pytest

from clipper import app, daily, hooks, llm
from clipper.common import ClipperError


def _clip(tmp_path, hook="Kai froze", angle="", edl_newer=False):
    d = tmp_path / "c"
    d.mkdir(exist_ok=True)
    (d / "edl_instagram.json").write_text(json.dumps({"hook_text": hook, "angle_text": angle}), encoding="utf-8")
    (d / "instagram.mp4").write_bytes(b"x")
    t = time.time()
    os.utime(d / "instagram.mp4", (t, t))
    os.utime(d / "edl_instagram.json", (t + (60 if edl_newer else -60),) * 2)
    return d


@pytest.mark.parametrize("kw,want", [
    ({}, ""),
    ({"hook": "Jynxzi: UHHH WHAT ????"}, "capitals"),
    ({"hook": "Pause the exact second Kai reacts"}, "stock"),
    ({"angle": "One of the most-clipped Kai moments ever (2026)"}, "most-clipped"),
    ({"edl_newer": True}, "older than its last edit"),
])
def test_stale_video(tmp_path, kw, want):
    why = app.stale_video(_clip(tmp_path, **kw), "instagram", "Kai Cenat")
    assert (want in why) if want else why == ""


def test_stale_video_without_edl_is_quiet(tmp_path):
    assert app.stale_video(tmp_path, "instagram") == ""


def test_stream_titles_never_become_hooks():
    m = {"streamer": "Agent 00", "type": "reaction",
         "crowd_titles": ["UNLOCKED ALL GTA 6 CHEATS 😈 + ELITE REACTS + BACK FROM AMSTERDAM", "Agent fell off the roof"]}
    texts = [o["text"] for o in hooks.options(m, use_llm=False)]
    assert not any("AMSTERDAM" in t.upper() for t in texts)
    assert any("fell off the roof" in t for t in texts)


def test_ai_provider_rests_after_429(monkeypatch):
    calls = []
    def fake(p, *a):
        calls.append(p)
        if p == "gemini":
            raise ClipperError("HTTP 429 from https://generativelanguage.googleapis.com")
        return "ok"
    monkeypatch.setattr(llm, "_COOL", {})
    with mock.patch.object(llm, "providers", return_value=["gemini", "groq"]), \
         mock.patch.object(llm, "_call", side_effect=fake), \
         mock.patch.object(llm, "_cache_file", return_value=None), \
         mock.patch.object(llm, "_count"), mock.patch.object(llm, "used_today", return_value=0):
        assert llm.ask("s", "one") == "ok" and llm.ask("s", "two") == "ok"
    assert calls == ["gemini", "groq", "groq"]  # gemini asked once, then rested


def test_skip_reason_is_kept(capsys):
    daily._skip(7, "dead window (still picture)")
    assert daily._SKIPS.pop(7) == "dead window (still picture)"
    assert "- skipped: dead window" in capsys.readouterr().out
