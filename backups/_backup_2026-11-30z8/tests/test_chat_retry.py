"""A Twitch chat replay that keeps failing must give up after a few short retries, not hang the run."""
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
        got = scout.chat_replay_messages("https://www.twitch.tv/videos/1")
    assert got == [{"t": 5.0, "text": "hi", "author": "a"}]
    assert seen["max_attempts"] == 3 and seen["retry_timeout"] == 5 and seen["interruptible_retry"] is False
