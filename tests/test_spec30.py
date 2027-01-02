"""30 Nov build spec: gambling skip, cold open."""
from clipper.captions import map_to_timeline
from clipper.cutter import plan_cut
from clipper.platforms import twitch
from clipper.platforms.base import is_gambling
from clipper.render import src_to_out


def test_gambling_categories_are_recognised():
    assert is_gambling("Slots & Casino") and is_gambling({"name": "x", "slug": "slots-casino"})
    assert is_gambling([{"name": "Just Chatting"}, {"name": "Slots"}])
    assert not is_gambling("Just Chatting") and not is_gambling(None) and not is_gambling({"name": "GTA VI"})


def test_twitch_drops_clips_from_gambling_categories():
    s = twitch.TwitchStreams.__new__(twitch.TwitchStreams)
    s.api = type("A", (), {"gambling_ids": lambda self: {"498566"}})()
    rows = [twitch.clip_row({"game_id": "498566", "view_count": 9}), twitch.clip_row({"game_id": "509658", "view_count": 1})]
    assert [r["game_id"] for r in s._no_gambling(rows)] == ["509658"]


def test_cold_open_flashes_the_peak_first_without_captions():
    m = {"stakes_t": "00:00:10", "payoff": "00:00:20", "reaction": "00:00:22"}
    edl, rep = plan_cut(m, cold_open=1.5)
    first = edl["segments"][0]
    assert first["flash"] and first["replay"] and abs(first["src_in"] - 19.7) < 0.01 and abs(first["src_out"] - 21.2) < 0.01
    assert any("cold open" in r for r in rep)
    # the flash carries no captions and the main cut still maps the payoff after it
    words = [{"start": 20.0, "end": 20.4, "text": "no"}]
    out = map_to_timeline(words, edl["segments"], 0.0)
    assert len(out) == 1 and out[0]["start"] > 1.5
    assert src_to_out(20.0, edl["segments"]) > 1.5
    # off by default, and never when the peak is already at the start
    assert not any(s.get("flash") for s in plan_cut(m)[0]["segments"])
    near = {"stakes_t": "00:00:10", "payoff": "00:00:11", "reaction": "00:00:12"}
    assert not any(s.get("flash") for s in plan_cut(near, cold_open=1.5)[0]["segments"])


def test_three_viewers_clipping_one_minute_is_a_moment():
    from clipper.radar import cluster_clips
    clips = [{"offset": 100 + i * 10, "duration": 20, "views": 2, "clipper": f"v{i % 3}", "video_id": "9"} for i in range(4)]
    g = cluster_clips(clips)[0]
    assert g["clippers"] == 3 and g["views"] < 20
    assert cluster_clips([{"offset": 100, "duration": 20, "views": 2, "clipper": "a"},
                          {"offset": 110, "duration": 20, "views": 2, "clipper": "a"}])[0]["clippers"] == 1


def test_proven_matches_a_short_by_its_spoken_phrases():
    from clipper.proven import match_phrases, phrases
    lines = ["yo what", "bro the cops are chasing the lambo again", "he jumped off the bridge in the boat",
             "chat clip that right now", "ok"]
    phr = phrases(lines)
    assert len(phr) == 3 and "lambo" in phr[0]
    filler = [(float(i), w) for i, w in enumerate(("random words here " * 200).split())]
    said = "bro the cops are chasing the lambo again and then he jumped off the bridge in a boat".split()
    vod = filler + [(700.0 + i, w) for i, w in enumerate(said)] + [(900.0 + i, w) for i, (_, w) in enumerate(filler[:50])]
    got = match_phrases(phr, vod)
    assert got and 698 <= got["t0"] <= 712 and got["matched"] >= 2
    assert match_phrases(phr, filler) is None  # never said: no match


def test_voice_take_mixes_in_keeps_a_clean_copy_and_can_be_removed(tmp_path, monkeypatch):
    import base64
    import csv
    import json
    import subprocess

    from clipper import app
    from clipper.media import probe
    d = tmp_path / "2026-12-01" / "01_kai"
    d.mkdir(parents=True)
    for name, src in (("youtube.mp4", "testsrc=s=320x240:d=6"), ("voice.webm", None)):
        if src:
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", src, "-f", "lavfi", "-i", "sine=f=300:d=6",
                            "-shortest", "-c:v", "libx264", "-c:a", "aac", str(d / name)], check=True)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=800:d=2", "-c:a", "libopus",
                            str(d / name)], check=True)
    (d / "post.json").write_text(json.dumps({"streamer": "Kai"}))
    with (d.parent / "queue.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["folder", "platform", "video", "status"])
        w.writeheader()
        w.writerow({"folder": str(d), "platform": "youtube", "video": "youtube.mp4", "status": "approved"})
    monkeypatch.setattr(app, "POSTS", tmp_path)
    clean = (d / "youtube.mp4").read_bytes()
    audio = "data:audio/webm;base64," + base64.b64encode((d / "voice.webm").read_bytes()).decode()
    assert "mixed in" in app.voice_take("2026-12-01", "01_kai", audio)
    assert (d / "youtube_novoice.mp4").read_bytes() == clean and (d / "youtube.mp4").read_bytes() != clean
    assert abs(probe(d / "youtube.mp4")["duration"] - 6.0) < 0.2
    assert json.loads((d / "post.json").read_text())["voice_take"] is True
    assert "removed" in app.voice_take("2026-12-01", "01_kai", None)
    assert (d / "youtube.mp4").read_bytes() == clean and not (d / "youtube_novoice.mp4").exists()


def test_no_take_on_a_clip_that_is_already_scheduled(tmp_path, monkeypatch):
    import csv

    from clipper import app
    d = tmp_path / "2026-12-01" / "02_x"
    d.mkdir(parents=True)
    with (d.parent / "queue.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["folder", "platform", "video", "status"])
        w.writeheader()
        w.writerow({"folder": str(d), "platform": "youtube", "video": "youtube.mp4", "status": "scheduled"})
    monkeypatch.setattr(app, "POSTS", tmp_path)
    assert app.voice_take("2026-12-01", "02_x", "abc").startswith("Not changed")
