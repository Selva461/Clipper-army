"""A YouTube chat replay that keeps failing must give up after a few short retries, not hang the run."""
import sys
import types
from unittest import mock

from clipper import scout


def test_chat_replay_uses_short_retries_and_keeps_what_it_got(monkeypatch):
    seen = {}

    def get_chat(self, url, **kw):
        seen.update(kw)

        def gen():
            yield {"time_in_seconds": 5, "message": "hi", "author": {"name": "A"}}
            raise RuntimeError("Maximum number of retries has been reached (3).")
        return gen()
    fake = types.SimpleNamespace(ChatDownloader=type("CD", (), {"get_chat": get_chat}))
    monkeypatch.setitem(sys.modules, "chat_downloader", fake)
    with mock.patch.object(scout, "_twitch_downloader_chat", return_value=None):
        got = scout.chat_replay_messages("https://www.youtube.com/watch?v=abcdefghijk")
    assert got == [{"t": 5.0, "text": "hi", "author": "a"}]
    assert seen["max_attempts"] == 3 and seen["retry_timeout"] == 5 and seen["interruptible_retry"] is False


def test_twitch_chat_is_twitchdownloader_only_with_a_90s_limit(monkeypatch, tmp_path):
    import subprocess
    monkeypatch.setitem(sys.modules, "chat_downloader", None)  # would raise if chat-downloader were tried
    with mock.patch.object(scout, "_twitch_downloader_chat", return_value=None):
        assert scout.chat_replay_messages("https://www.twitch.tv/videos/1") is None  # clip clusters carry it
    monkeypatch.setattr(scout.shutil, "which", lambda n: "TDCLI")
    seen = {}

    def run(cmd, **kw):
        seen.update(kw)
        raise subprocess.TimeoutExpired(cmd, kw["timeout"])
    monkeypatch.setattr(scout.subprocess, "run", run)
    assert scout._twitch_downloader_chat("https://www.twitch.tv/videos/123") is None and seen["timeout"] == 90
