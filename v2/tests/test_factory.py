"""The factory: ledger moves, import, checks, YouTube buffer, Instagram steps, AI budget, render hand-off, tick."""
import json
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

V2 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(V2), str(V2.parent)]
from clipper.common import ClipperError  # noqa: E402
from clipper.publish_instagram import ReconnectNeeded, TrialRefused  # noqa: E402
from factory import ai as ai_mod, media, plan, runner, stages  # noqa: E402
from factory.ledger import Ledger, StaleMove, iso, now  # noqa: E402
from factory.youtube import AuthBroken, UploadLimit  # noqa: E402


def _video(path: Path, secs: float = 4, faststart: bool = True) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=blue:s=540x960:r=30:d={secs}",
                    "-f", "lavfi", "-i", f"sine=f=440:d={secs}", "-shortest", "-c:v", "libx264", "-preset",
                    "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100",
                    *(["-movflags", "+faststart"] if faststart else []), str(path)], check=True)
    return path


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    return _video(tmp_path_factory.mktemp("clip") / "final.mp4")


def cfg(**over):
    ch = {"name": "Test", "yt_token": "yt_t.json", "folders": ["t_v3/*", "t/*"], "writer": None, "bank_target": 0,
          "youtube": {"slots_utc": ["10:00", "20:00"], "buffer_days": 3, "max_uploads_24h": 8}, "instagram": None,
          "policy": {"min_s": 1, "max_s": 180, "needs_ok": False}}
    ch.update(over)
    return {"ai": {"order": [], "limits": {}}, "channels": {"t": ch}}


def make_folder(work: Path, rel: str, clip: Path, **meta) -> Path:
    f = work / rel
    f.mkdir(parents=True)
    (f / "final.mp4").write_bytes(clip.read_bytes())
    (f / "meta.json").write_text(json.dumps({"title": meta.pop("title", rel), "description": "d", "status": "ready",
                                             **meta}), encoding="utf-8")
    return f


class FakeYT:
    def __init__(self, limit_after=99, uploads=()):
        self.sent, self.limit_after, self.uploads = [], limit_after, list(uploads)

    def access(self):
        return "tok"

    def upload(self, f, title, desc, at, tags):
        if len(self.sent) >= self.limit_after:
            raise UploadLimit("uploadLimitExceeded")
        self.sent.append((title, at))
        return f"y{len(self.sent)}"

    def recent_uploads(self):
        return self.uploads


@pytest.fixture
def env(tmp_path):
    work, data = tmp_path / "work", tmp_path / "data"
    data.mkdir()
    (data / "yt_t.json").write_text('{"refresh_token": "x"}')
    l = Ledger(data / "ledger.db")
    yt = FakeYT()
    d = stages.Deps(work=work, data=data, youtube=lambda p: yt, instagram=None, log=lambda m: None)
    yield l, d, yt, work
    l.close()


# ------------------------------------------------------------------ ledger
def test_a_video_can_only_get_one_post_per_platform(tmp_path):
    l = Ledger(tmp_path / "l.db")
    l.add_video(id="a", channel="t", folder="f", title="A")
    l.claim("a", "youtube", "uploading")
    with pytest.raises(sqlite3.IntegrityError):
        l.claim("a", "youtube", "uploading")
    with pytest.raises(StaleMove):
        l.move_post("a", "youtube", "scheduled", "published")  # it is uploading, not scheduled
    with pytest.raises(ValueError):
        l.move_post("a", "youtube", "uploading", "container")  # not an allowed move


def test_lease_blocks_a_second_tick_until_released(tmp_path):
    l = Ledger(tmp_path / "l.db")
    assert l.lease("tick", 60) and not l.lease("tick", 60)
    l.unlock("tick")
    assert l.lease("tick", 60)


# ------------------------------------------------------------------ import + check
def test_import_records_old_posts_and_retires_a_repeated_title(env, clip):
    l, d, _, work = env
    later = (now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    make_folder(work, "t_v3/001", clip, title="Gary", youtube={"id": "Y1", "publish_at": later})
    make_folder(work, "t_v3/002", clip, title="Gary")
    make_folder(work, "t/001", clip, title="Old", status="held")
    assert stages.import_videos(l, cfg(), d) == 3
    assert l.post("t_v3/001", "youtube")["state"] == "scheduled"
    assert l.video("t_v3/002")["state"] == "retired" and "t_v3/001" in l.video("t_v3/002")["reason"]
    assert l.video("t/001")["state"] == "held"
    assert stages.import_videos(l, cfg(), d) == 0  # already known


def test_check_holds_with_the_reason_and_passes_good_files(env, clip, tmp_path):
    l, d, _, work = env
    make_folder(work, "t_v3/001", clip, title="Fine")
    make_folder(work, "t_v3/002", clip, title="Too short")
    stages.import_videos(l, cfg(), d)
    c = cfg(policy={"min_s": 1, "max_s": 180, "needs_ok": False})
    l.db.execute("UPDATE videos SET state='new'")
    (work / "t_v3/002/final.mp4").write_bytes(_video(tmp_path / "s.mp4", secs=0.5).read_bytes())
    stages.check(l, c, d)
    assert l.video("t_v3/001")["state"] == "ready"
    held = l.video("t_v3/002")
    assert held["state"] == "held" and "outside" in held["reason"]


def test_needs_ok_channel_waits_for_avles(env, clip):
    l, d, _, work = env
    make_folder(work, "t_v3/001", clip, title="Alexander")
    c = cfg(policy={"min_s": 1, "max_s": 180, "needs_ok": True})
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    assert l.video("t_v3/001")["state"] == "held" and "OK" in l.video("t_v3/001")["reason"]


# ------------------------------------------------------------------ media
def test_file_without_faststart_is_caught_and_the_encode_fixes_it(tmp_path):
    bad = _video(tmp_path / "final.mp4", faststart=False)
    assert "index (moov) not at the start" in media.problems(bad, "reels")
    out, left = media.deliverable(bad, "reels", always_encode=True)
    assert left == [] and out.name == "deliver_reels.mp4" and media.moov_first(out)


# ------------------------------------------------------------------ plan
def test_youtube_slots_fill_the_buffer_and_skip_used_times():
    t = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
    used = [datetime(2026, 12, 17, 20, 0, tzinfo=timezone.utc)]
    got = plan.youtube_slots(t, used, slots_utc=["10:00", "20:00"], buffer_days=2)
    assert [s.strftime("%d %H") for s in got] == ["18 10", "18 20", "19 10"]


def test_instagram_pace_and_meta_limit():
    t = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
    assert plan.instagram_due(t, [], per_day=2, min_gap_h=4, meta_used=0, meta_limit=50)
    assert not plan.instagram_due(t, [t - timedelta(hours=1)], per_day=2, min_gap_h=4, meta_used=0, meta_limit=50)
    assert not plan.instagram_due(t, [], per_day=2, min_gap_h=4, meta_used=50, meta_limit=50)


# ------------------------------------------------------------------ youtube stage
def _ready(env, clip, n):
    l, d, _, work = env
    for i in range(n):
        make_folder(work, f"t_v3/{i:03d}", clip, title=f"Story {i}")
    stages.import_videos(l, cfg(), d)
    stages.check(l, cfg(), d)


def test_youtube_keeps_the_buffer_full_and_mirrors_into_meta(env, clip):
    l, d, yt, work = env
    _ready(env, clip, 10)
    sent = stages.youtube(l, cfg(), d)
    assert sent in (5, 6, 7)  # 2 slots a day for 3 days, depending on the time of day the test runs
    times = [at for _, at in yt.sent]
    assert times == sorted(times) and len(set(times)) == len(times)
    assert stages.youtube(l, cfg(), d) == 0  # buffer full: nothing more
    meta = json.loads((work / "t_v3/000/meta.json").read_text())
    assert meta["youtube"]["id"] == "y1" and meta["status"] == "posted"


def test_upload_limit_releases_the_video_and_rests_the_channel(env, clip):
    l, d, yt, _ = env
    yt.limit_after = 1
    _ready(env, clip, 4)
    assert stages.youtube(l, cfg(), d) == 1
    assert l.cooling("yt:t") and l.q("SELECT COUNT(*) n FROM posts WHERE state='uploading'")[0]["n"] == 0
    assert stages.youtube(l, cfg(), d) == 0  # resting


def test_crash_mid_upload_is_settled_from_the_channel_upload_list(env, clip):
    l, d, yt, _ = env
    _ready(env, clip, 2)
    old = iso(now() - timedelta(hours=1))
    for i in range(2):
        l.claim(f"t_v3/{i:03d}", "youtube", "uploading", publish_at=iso(now() + timedelta(days=1, hours=i)),
                started_at=old)
    yt.uploads = [{"id": "Y9", "title": "Story 0", "published": ""}]
    yt.limit_after = 0  # no new uploads in this test
    stages.youtube(l, cfg(), d)
    assert l.post("t_v3/000", "youtube")["remote_id"] == "Y9"
    assert l.post("t_v3/001", "youtube") is None  # not on YouTube: released, posted later


def test_broken_sign_in_is_shown_and_nothing_is_left_half_done(env, clip):
    l, d, yt, _ = env
    _ready(env, clip, 2)

    def broken(*a):
        raise AuthBroken("invalid_grant")
    yt.upload = broken
    stages.youtube(l, cfg(), d)
    assert not l.health("yt:t")["ok"] and "login" in l.health("yt:t")["detail"]
    assert l.q("SELECT COUNT(*) n FROM posts")[0]["n"] == 0


# ------------------------------------------------------------------ instagram stage
class FakeIG:
    def __init__(self, statuses, trial_ok=True, send="sent"):
        self.statuses, self.trial_ok, self.send_answer = list(statuses), trial_ok, send
        self.created, self.published = [], []

    def room(self):
        return 0, 50

    def create(self, caption, *, ai_label, trial):
        if trial and not self.trial_ok:
            raise TrialRefused("no trials")
        self.created.append((ai_label, trial))
        return f"c{len(self.created)}"

    def send(self, cid, f):
        assert f.name == "deliver_reels.mp4"
        return self.send_answer

    def state(self, cid):
        return (self.statuses.pop(0) if self.statuses else "FINISHED"), ""

    def publish(self, cid):
        self.published.append(cid)
        return "M1"

    def permalink(self, m):
        return "https://instagram.com/reel/x"


IG = {"per_day": 2, "min_gap_h": 4, "trial": True, "ai_label": True}


def test_processing_failed_answer_waits_for_meta_and_publishes_once(env, clip):
    l, d, _, work = env
    d.instagram = FakeIG(["IN_PROGRESS", "FINISHED", "FINISHED"], send="processing_failed")
    c = cfg(instagram=IG)
    make_folder(work, "t_v3/000", clip, title="Reel")
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    stages.instagram(l, c, d)
    assert l.post("t_v3/000", "instagram")["state"] == "processing"
    stages.instagram(l, c, d)
    p = l.post("t_v3/000", "instagram")
    assert p["state"] == "published" and p["remote_id"] == "M1" and d.instagram.published == ["c1"]
    assert d.instagram.created == [(True, True)]  # AI label on, trial Reel


def test_meta_error_gets_a_fresh_container_then_gives_up(env, clip):
    l, d, _, work = env
    d.instagram = FakeIG(["ERROR", "ERROR", "ERROR"], trial_ok=False)
    c = cfg(instagram=IG)
    make_folder(work, "t_v3/000", clip, title="Reel")
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    for _ in range(4):
        stages.instagram(l, c, d)
    p = l.post("t_v3/000", "instagram")
    assert p["state"] == "failed" and len(d.instagram.created) == 3 and not d.instagram.published
    assert not l.health("ig:trial")["ok"]  # trial refused once: normal Reels from then on


def test_expired_instagram_login_is_shown(env, clip):
    l, d, _, work = env
    ig = FakeIG([])
    ig.room = lambda: (_ for _ in ()).throw(ReconnectNeeded("Instagram login expired"))
    d.instagram = ig
    stages.instagram(l, cfg(instagram=IG), d)
    assert not l.health("ig:t")["ok"]


# ------------------------------------------------------------------ AI budget
class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def test_budget_is_remembered_between_runs_and_spent_day_quota_is_not_retried(tmp_path):
    l, clock, calls = Ledger(tmp_path / "l.db"), Clock(), []

    def call(p, system, prompt, mt):
        calls.append(p)
        if p == "groq" and len(calls) > 1:
            raise ClipperError("HTTP 429: Rate limit reached on requests per day (RPD)")
        return "ok", "stop", 100
    limits = {"groq": {"rpd": 100}, "gemini": {"rpd": 2, "day_reset": "08:00Z"}}
    a = ai_mod.AI(l, limits, ["groq", "gemini"], call=call, clock=clock, sleep=clock.sleep)
    assert a.ask("hi", 10) == "ok" and calls == ["groq"]
    assert a.ask("hi", 10) == "ok" and calls == ["groq", "groq", "gemini"]  # groq day spent -> gemini
    b = ai_mod.AI(l, limits, ["groq", "gemini"], call=call, clock=clock, sleep=clock.sleep)  # a new run
    b.ask("hi", 10)
    assert calls[-1] == "gemini"  # groq not knocked again: its cooldown is in the ledger
    with pytest.raises(ai_mod.BudgetSpent):
        b.ask("hi", 10)  # gemini's own rpd of 2 is used, groq rests until tomorrow
    assert calls.count("groq") == 2


def test_per_minute_limit_waits_exactly_until_there_is_room(tmp_path):
    l, clock, calls = Ledger(tmp_path / "l.db"), Clock(), []
    a = ai_mod.AI(l, {"groq": {"rpm": 1}}, ["groq"], call=lambda *x: (calls.append(1) or "ok", "stop", 10),
                  clock=clock, sleep=clock.sleep)
    start = clock.t
    a.ask("a", 10)
    a.ask("b", 10)
    assert len(calls) == 2 and 59 <= clock.t - start <= 61


def test_cut_off_reply_tries_the_next_provider(tmp_path):
    l, clock = Ledger(tmp_path / "l.db"), Clock()

    def call(p, *x):
        return ("half", "MAX_TOKENS", 10) if p == "groq" else ("whole", "STOP", 10)
    a = ai_mod.AI(l, {}, ["groq", "gemini"], call=call, clock=clock, sleep=clock.sleep)
    assert a.ask("x", 10) == "whole"


def test_next_reset_is_the_coming_utc_time():
    t = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc).timestamp()
    assert datetime.fromtimestamp(ai_mod.next_reset(t, "08:00Z"), timezone.utc).day == 18


# ------------------------------------------------------------------ render hand-off + tick
def test_banked_stories_are_removed_only_after_the_render_returns(env, clip, monkeypatch, tmp_path):
    import fastcraft
    l, d, _, _ = env
    monkeypatch.setattr(fastcraft, "BANK", tmp_path / "bank")
    for i in range(2):
        fastcraft.put("a", {"title": f"S{i}"})
    c = cfg(writer="a")

    def crash(ch, stories):
        raise RuntimeError("voice failed")
    d.render = crash
    with pytest.raises(RuntimeError):
        stages.render(l, c, d)
    assert len(list(fastcraft.bank_dir("a").glob("*.json"))) == 2
    d.render = lambda ch, stories: [Path(f"/x/{s['title']}") for s in stories]
    assert stages.render(l, c, d) == 2 and not list(fastcraft.bank_dir("a").glob("*.json"))


def test_a_failing_stage_is_recorded_and_the_rest_still_run(env, clip, monkeypatch):
    l, d, yt, work = env
    make_folder(work, "t_v3/000", clip, title="One")
    monkeypatch.setattr(runner, "ORDER", [("import", stages.import_videos),
                                          ("boom", lambda *a: (_ for _ in ()).throw(RuntimeError("x"))),
                                          ("check", stages.check), ("youtube", stages.youtube)])
    out = runner.tick(l, cfg(), d)
    assert out["boom"].startswith("error") and out["youtube"] == 1
    assert not l.health("stage:boom")["ok"] and l.lease("tick", 1)  # lease was released
