"""Overnight fixes of 26 Dec 2026: each test failed (or crashed the stage) before its fix."""
import json
import time
from datetime import timedelta
from pathlib import Path

import pytest

from test_factory import FakeIG, FakeYT, IG, cfg, clip, env, make_folder  # noqa: F401  (fixtures and fakes)
from clipper.common import ClipperError
from factory import media, runner, stages
from factory import youtube as yt_mod
from factory.blame import blame
from factory.ledger import Ledger, iso, now


# ------------------------------------------------------------------ one tick at a time
def test_a_run_that_outlived_its_lease_never_frees_the_next_runs_lease(tmp_path):
    first, second, third = (Ledger(tmp_path / "l.db") for _ in range(3))
    assert first.lease("tick", 60)
    first.db.execute("UPDATE leases SET until=?", (time.time() - 1,))   # first ran past its lease
    assert second.lease("tick", 60)                                       # so the next tick rightly took over
    first.unlock("tick")                                                  # first finishes late
    assert not third.lease("tick", 60)                                    # second's lease still stands


def test_a_long_tick_keeps_its_lease(tmp_path, monkeypatch):
    l = Ledger(tmp_path / "l.db")
    monkeypatch.setattr(runner, "BEAT_S", 0.05)
    monkeypatch.setattr(runner, "LEASE_S", 0.3)
    seen = {}

    def slow(l_, c, d):
        time.sleep(0.8)                                                  # longer than the lease itself
        seen["other"] = Ledger(tmp_path / "l.db").lease("tick", 60)     # a second tick tries to start
        return 1
    monkeypatch.setattr(runner, "ORDER", [("slow", slow)])
    runner.tick(l, {}, stages.Deps(work=tmp_path, data=tmp_path, youtube=None, instagram=None, log=lambda m: None))
    assert seen["other"] is False
    assert not l.q("SELECT * FROM leases")                               # freed at the end


# ------------------------------------------------------------------ sign-in tokens
def test_youtube_access_token_is_refreshed_before_its_hour_ends(tmp_path, monkeypatch):
    tf = tmp_path / "yt.json"
    tf.write_text('{"refresh_token": "r"}')
    monkeypatch.setenv("YT_CLIENT_ID", "id")
    monkeypatch.setenv("YT_CLIENT_SECRET", "s")
    calls = []
    monkeypatch.setattr(yt_mod.old, "_form", lambda data: calls.append(1) or {"access_token": f"a{len(calls)}",
                                                                             "expires_in": 3600})
    clock = [1000.0]
    monkeypatch.setattr(yt_mod.time, "time", lambda: clock[0])
    ch = yt_mod.Channel(tf)
    assert ch.access() == "a1" and ch.access() == "a1"                   # cached within the hour
    clock[0] += 3500                                                      # a long render later
    assert ch.access() == "a2" and len(calls) == 2


# ------------------------------------------------------------------ network errors are outages
@pytest.mark.parametrize("mod", ["instagram", "facebook"])
def test_a_dropped_connection_while_sending_a_reel_is_an_outage(tmp_path, monkeypatch, mod):
    import requests
    from factory import facebook, instagram
    m = {"instagram": instagram, "facebook": facebook}[mod]
    f = tmp_path / "v.mp4"
    f.write_bytes(b"x" * 10)
    monkeypatch.setenv("IG_ACCESS_TOKEN", "t")

    def boom(*a, **k):
        raise requests.ConnectionError("reset by peer")
    monkeypatch.setattr(requests, "post", boom)
    c = m.Client("")
    monkeypatch.setattr(c, "token", lambda: "t")
    with pytest.raises(ClipperError) as e:
        c.send("c1", f)
    assert blame(str(e.value)) == "outage"                                # retried later, no try used up


def test_a_dropped_connection_mid_upload_leaves_the_post_for_reconcile(tmp_path, monkeypatch):
    import requests

    class R:
        status_code, text, headers = 200, "", {"Location": "https://up"}
    monkeypatch.setattr(requests, "post", lambda *a, **k: R())

    def boom(*a, **k):
        raise requests.ReadTimeout("no answer")
    monkeypatch.setattr(requests, "put", boom)
    ch = yt_mod.Channel(tmp_path / "x.json")
    monkeypatch.setattr(ch, "access", lambda: "tok")
    f = tmp_path / "v.mp4"
    f.write_bytes(b"x")
    with pytest.raises(ClipperError):                                    # not a raw requests error any more
        ch.upload(f, "T", "D", now() + timedelta(days=1), [])


# ------------------------------------------------------------------ one channel's trouble stays with it
def two_channels(**over):
    c = cfg(**over)
    c["channels"]["u"] = {**c["channels"]["t"], "name": "Other", "yt_token": "yt_u.json", "folders": ["u_v3/*"]}
    return c


def test_a_surprise_error_on_one_channel_does_not_stop_the_others_uploading(env, clip):
    l, d, yt, work = env
    (d.data / "yt_u.json").write_text('{"refresh_token": "x"}')

    class Broken(FakeYT):
        def upload(self, *a, **k):
            raise KeyError("id")                                          # an answer nobody expected
    broken = Broken()
    d.youtube = lambda p: broken if p.name == "yt_t.json" else yt
    c = two_channels()
    make_folder(work, "t_v3/001", clip, title="On the broken channel")
    make_folder(work, "u_v3/001", clip, title="On the good channel")
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    stages.youtube(l, c, d)                                               # used to raise KeyError here
    assert [t for t, _ in yt.sent] == ["On the good channel"]
    assert not l.health("yt:t")["ok"] and "KeyError" in l.health("yt:t")["detail"]


def test_a_file_that_cannot_be_encoded_holds_that_video_only(env, clip, monkeypatch):
    l, d, yt, work = env
    make_folder(work, "t_v3/001", clip, title="Bad file")
    make_folder(work, "t_v3/002", clip, title="Good file")
    stages.import_videos(l, cfg(), d)
    stages.check(l, cfg(), d)
    real = media.deliverable

    def flaky(final, profile, always_encode):
        if "001" in str(final):
            raise RuntimeError("encode failed: moov atom not found")
        return real(final, profile, always_encode)
    monkeypatch.setattr(media, "deliverable", flaky)
    stages.youtube(l, cfg(), d)
    assert l.video("t_v3/001")["state"] == "held" and "could not be prepared" in l.video("t_v3/001")["reason"]
    assert [t for t, _ in yt.sent] == ["Good file"]


def test_a_reel_whose_encode_fails_uses_a_try_instead_of_stopping_every_channel(env, clip, monkeypatch):
    l, d, _, work = env
    d.instagram = FakeIG([])
    make_folder(work, "t_v3/001", clip, title="Reel")
    stages.import_videos(l, cfg(instagram=IG), d)
    stages.check(l, cfg(instagram=IG), d)

    def broken(*a, **k):
        raise RuntimeError("encode failed")
    monkeypatch.setattr(media, "deliverable", broken)
    stages.instagram(l, cfg(instagram=IG), d)                             # used to raise RuntimeError
    p = l.post("t_v3/001", "instagram")
    assert p["state"] == "container" and p["attempts"] == 1 and "could not be prepared" in p["last_error"]


# ------------------------------------------------------------------ meta.json
def test_one_cut_off_meta_json_does_not_stop_the_other_imports(env, clip):
    l, d, _, work = env
    make_folder(work, "t_v3/001", clip, title="Half written")
    (work / "t_v3/001/meta.json").write_text('{"title": "Half', encoding="utf-8")
    make_folder(work, "t_v3/002", clip, title="Fine")
    assert stages.import_videos(l, cfg(), d) == 1                         # used to raise and import nothing
    assert l.video("t_v3/002") and l.video("t_v3/001") is None
    stages.import_videos(l, cfg(), d)
    assert len(l.q("SELECT * FROM events WHERE kind='import:unreadable'")) == 1   # noted once, not every tick
    (work / "t_v3/001/meta.json").write_text('{"title": "Half written", "status": "ready"}', encoding="utf-8")
    assert stages.import_videos(l, cfg(), d) == 1                         # imported once it is whole


def test_meta_json_is_replaced_whole_and_a_missing_folder_is_only_noted(tmp_path):
    folder = tmp_path / "v"
    folder.mkdir()
    (folder / "meta.json").write_text('{"title": "T"}', encoding="utf-8")
    v = {"id": "v", "folder": str(folder)}
    stages.mirror(v, "youtube", id="Y1")
    assert json.loads((folder / "meta.json").read_text())["youtube"]["id"] == "Y1"
    assert not list(folder.glob("*.part"))
    l = Ledger(tmp_path / "l.db")
    stages.mirror_safely(l, {"id": "gone", "folder": str(tmp_path / "gone")}, "youtube", id="Y2")
    assert l.q("SELECT * FROM events WHERE kind='youtube:mirror'")


def test_events_are_indexed_by_video(tmp_path):
    l = Ledger(tmp_path / "l.db")
    plan = " ".join(r[3] for r in l.q("EXPLAIN QUERY PLAN SELECT COUNT(*) FROM events WHERE video_id=? AND kind=?", "a", "b"))
    assert "events_by_video" in plan


# ------------------------------------------------------------------ story bank
def test_a_cut_off_bank_file_is_set_aside_and_the_next_story_renders(env, monkeypatch, tmp_path):
    import fastcraft
    l, d, _, _ = env
    monkeypatch.setattr(fastcraft, "BANK", tmp_path / "bank")
    fastcraft.put("a", {"title": "S0"})
    fastcraft.put("a", {"title": "S1"})
    (fastcraft.bank_dir("a") / "001.json").write_text('{"title": "S', encoding="utf-8")   # cut off mid-write
    d.render = lambda ch, stories: [Path(f"/x/{s['title']}") for s in stories]
    monkeypatch.setattr(stages, "_title", lambda p: p.name)
    assert stages.render(l, cfg(writer="a"), d) == 1                      # used to raise on 001 every tick
    assert (fastcraft.bank_dir("a") / "unreadable" / "001.json").exists()
    assert l.q("SELECT * FROM events WHERE kind='render:unreadable'")


def test_a_cut_off_parked_story_never_stops_writing(monkeypatch, tmp_path):
    import fastcraft
    monkeypatch.setattr(fastcraft, "BANK", tmp_path / "bank")
    fastcraft.park_dir("a").mkdir(parents=True)
    (fastcraft.park_dir("a") / "001.json").write_text("{", encoding="utf-8")
    assert fastcraft.parked("a") == []                                   # used to raise JSONDecodeError
    assert (fastcraft.park_dir("a") / "unreadable" / "001.json").exists()
    assert fastcraft._title_of(tmp_path / "missing.json") == ""


def test_bank_files_are_written_whole(monkeypatch, tmp_path):
    import fastcraft
    monkeypatch.setattr(fastcraft, "BANK", tmp_path / "bank")
    out = fastcraft.put("a", {"title": "Whole"})
    assert json.loads(out.read_text())["title"] == "Whole" and not list(out.parent.glob("*.part"))
    (out.parent / "notes.json").write_text("{}")                          # a hand-named file
    assert fastcraft._next(out.parent).name == "002.json"                # used to raise ValueError


def test_a_story_without_its_plan_is_held_alone(env, clip):
    l, d, _, work = env
    bad = make_folder(work, "t_v3/001", clip, title="No plan")
    (bad / "story.txt").write_text("a story", encoding="utf-8")
    make_folder(work, "t_v3/002", clip, title="Fine")

    def precheck(folder):
        if (folder / "story.txt").exists():
            json.loads((folder / "plan.json").read_text(encoding="utf-8"))   # what factory.precheck does first
        return None
    d.precheck = precheck
    stages.import_videos(l, cfg(), d)
    l.db.execute("UPDATE videos SET state='new'")
    stages.check(l, cfg(), d)                                             # used to raise FileNotFoundError
    assert l.video("t_v3/001")["state"] == "held" and "could not check" in l.video("t_v3/001")["reason"]
    assert l.video("t_v3/002")["state"] == "ready"


# ------------------------------------------------------------------ the dashboard's Pull button
def test_a_video_pulled_on_the_dashboard_is_not_posted_and_undo_brings_it_back(env, clip):
    l, d, yt, work = env
    f = make_folder(work, "t_v3/001", clip, title="Vetoed")
    stages.import_videos(l, cfg(), d)
    stages.check(l, cfg(), d)
    m = json.loads((f / "meta.json").read_text())
    (f / "meta.json").write_text(json.dumps({**m, "was": "ready", "status": "pulled", "pull_reason": "Boring hook"}))
    stages.import_videos(l, cfg(), d)                                     # every tick reads meta.json again
    stages.youtube(l, cfg(), d)
    assert yt.sent == []                                                  # used to upload it anyway
    assert l.video("t_v3/001")["state"] == "held" and "Boring hook" in l.video("t_v3/001")["reason"]
    (f / "meta.json").write_text(json.dumps({**m, "status": "ready"}))    # Undo pull
    stages.import_videos(l, cfg(), d)
    stages.youtube(l, cfg(), d)
    assert [t for t, _ in yt.sent] == ["Vetoed"]


def test_a_pulled_scheduled_video_is_not_marked_public_when_its_old_time_passes(env, clip):
    l, d, yt, work = env
    past = iso(now() - timedelta(hours=1))
    f = make_folder(work, "t_v3/001", clip, title="Pulled", youtube={"id": "Y1", "publish_at": iso(now() + timedelta(days=1))})
    stages.import_videos(l, cfg(), d)
    l.db.execute("UPDATE posts SET publish_at=?", (past,))
    m = json.loads((f / "meta.json").read_text())
    (f / "meta.json").write_text(json.dumps({**m, "status": "pulled", "pull_reason": "Bad title"}))
    stages.import_videos(l, cfg(), d)
    stages.youtube(l, cfg(), d)
    assert l.post("t_v3/001", "youtube")["state"] == "scheduled"         # private with no date on YouTube
    later = iso(now() + timedelta(hours=1))
    (f / "meta.json").write_text(json.dumps({**m, "status": "posted", "youtube": {"id": "Y1", "publish_at": later}}))
    stages.import_videos(l, cfg(), d)
    p = l.post("t_v3/001", "youtube")
    assert p["state"] == "scheduled" and p["publish_at"] == later and l.video("t_v3/001")["state"] == "ready"


def test_a_folder_pulled_before_import_is_held_at_once(env, clip):
    l, d, yt, work = env
    make_folder(work, "t_v3/001", clip, title="Pulled early", status="pulled", pull_reason="Weak story")
    stages.import_videos(l, cfg(), d)
    assert l.video("t_v3/001")["state"] == "held"


# ------------------------------------------------------------------ voice process
def test_a_chatty_voice_process_cannot_block_the_render(monkeypatch, tmp_path):
    import subprocess
    import sys
    import core
    real = subprocess.Popen
    noisy = tmp_path / "noisy.py"
    noisy.write_text("import sys\nsys.stdin.read()\nsys.stderr.write('w' * 300000)\nsys.exit(3)\n")
    monkeypatch.setattr(core.subprocess, "Popen", lambda cmd, **kw: real([sys.executable, str(noisy)], **kw))
    p = core.tts_start([{"voice": "x", "speed": 1, "out": tmp_path / "a.wav", "lines": []}])
    rc = p.wait(timeout=20)                     # with stderr on a pipe this never returned (300 KB > the pipe)
    assert rc == 3 and len(p.stderr.read()) == 300000


def test_a_reel_meta_dropped_goes_again_by_link(env, clip):
    from contextlib import contextmanager

    from test_factory import FakeDrive, FakeIG

    class ByLink(FakeIG):
        links = []

        def create(self, caption, *, ai_label, trial, link=""):
            self.links.append(link)
            return super().create(caption, ai_label=ai_label, trial=trial)

    class Shares(FakeDrive):
        open = 0

        @contextmanager
        def public_link(self, path, folder):
            Shares.open += 1
            yield "https://link/" + path.name
            Shares.open -= 1
    l, d, yt, work = env
    c = cfg(instagram={"per_day": 2, "min_gap_h": 4, "trial": False, "ai_label": True})
    make_folder(work, "t_v3/001", clip)
    stages.import_videos(l, c, d)
    d.instagram, d.drive = ByLink([]), lambda token: Shares()
    (d.data / f"drive_{c['channels']['t']['yt_token']}").write_text("{}")
    l.claim("t_v3/001", "instagram", "retry")
    l.db.execute("UPDATE posts SET last_error='Meta dropped the upload; sending it again'")
    stages.instagram(l, c, d)
    assert d.instagram.links == ["https://link/deliver_reels.mp4"] and Shares.open == 0
    assert l.post("t_v3/001", "instagram")["state"] == "processing" and not d.instagram.published
    stages.instagram(l, c, d)
    assert l.post("t_v3/001", "instagram")["state"] == "published" and d.instagram.published == ["c1"]
