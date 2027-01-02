"""Radar fast path: with crowd signals, only short audio windows are downloaded, never the whole VOD."""
import shutil
import subprocess
from unittest import mock

from clipper import scout


def _wav(path, dur=60, loud_at=45):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=220:d={dur}", "-f", "lavfi", "-i",
                    f"sine=f=440:d=3", "-filter_complex", f"[0]volume=0.05[a];[1]adelay={loud_at * 1000}|{loud_at * 1000},"
                    "volume=1.5[b];[a][b]amix=inputs=2:duration=first", str(path)], check=True)


def test_fast_path_downloads_windows_only(tmp_path):
    src = tmp_path / "w.wav"
    _wav(src)
    calls = []

    def fake_download(url, stem, section=None, audio_only=False, **k):
        calls.append(section)
        out = stem.with_suffix(".wav")
        shutil.copy(src, out)
        return out
    msgs = [{"t": 1000 + i * 0.2, "text": "LMAOOO", "author": f"u{i}"} for i in range(150)] + \
           [{"t": t, "text": "hi", "author": "x"} for t in range(0, 3600, 20)]
    with mock.patch("clipper.media.download", side_effect=fake_download), \
         mock.patch.object(scout, "chat_replay_messages", return_value=msgs), \
         mock.patch.object(scout, "vod_clips", return_value=[]):
        scout.scan_vod("https://www.twitch.tv/videos/1", streamer="Speed", stream_platform="twitch", top=2,
                       use_transcript=False, out_dir=tmp_path / "o", duration=3600.0)
    assert calls and all(s is not None for s in calls)  # never the whole stream
    assert all(b - a <= scout.WIN_BEFORE + scout.WIN_AFTER for a, b in calls)
    assert any(a <= 1000 <= b for a, b in calls)  # the chat peak's window was fetched
    assert not list((tmp_path / "o").glob("win_*"))  # windows are deleted after judging


def test_no_crowd_signals_keeps_full_scan(tmp_path):
    with mock.patch("clipper.media.download", side_effect=RuntimeError("full")) as d, \
         mock.patch.object(scout, "chat_replay_messages", return_value=[]), \
         mock.patch.object(scout, "vod_clips", return_value=[]):
        try:
            scout.scan_vod("https://www.twitch.tv/videos/1", stream_platform="twitch", out_dir=tmp_path, duration=3600.0)
        except RuntimeError:
            pass
    assert d.call_args.kwargs.get("section") is None  # the old full-audio path, unchanged
