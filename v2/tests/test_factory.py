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
from factory import ai as ai_mod, media, plan, runner, signin, stages  # noqa: E402
from factory.ledger import Ledger, StaleMove, iso, now  # noqa: E402
from factory.youtube import AuthBroken, Channel, UploadLimit  # noqa: E402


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
    (f / "meta.json").write_text(json.dumps({"title": meta.pop("title", rel), "description": meta.pop("description", "d"), "status": "ready",
                                             **meta}), encoding="utf-8")
    return f


class FakeYT:
    ends_in = None

    def __init__(self, limit_after=99, uploads=()):
        self.sent, self.limit_after, self.uploads = [], limit_after, list(uploads)

    def access(self):
        return "tok"

    def upload(self, f, title, desc, at, tags, category="24", titles=None):
        if len(self.sent) >= self.limit_after:
            raise UploadLimit("uploadLimitExceeded")
        self.sent.append((title, at))
        self.titles = titles
        return f"y{len(self.sent)}"

    def recent_uploads(self):
        return self.uploads

    def channel(self):
        return ("UC_T", "Test")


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


def test_translated_titles_go_up_with_the_video_and_a_bad_one_never_stops_it(env, clip):
    l, d, yt, work = env
    _ready(env, clip, 1)
    f = work / "t_v3/000/titles.json"
    assert stages.world_titles(l, l.video("t_v3/000")) == {}
    f.write_text("not json", encoding="utf-8")
    assert stages.world_titles(l, l.video("t_v3/000")) == {}
    f.write_text(json.dumps({"es": "¿Por qué?", "hi": "x" * 101, "de": "a <b>", "fr": " "}), encoding="utf-8")
    assert stages.youtube(l, cfg(), d) == 1
    assert yt.titles == {"es": "¿Por qué?"}
    assert "hi, de, fr" in l.q("SELECT detail FROM events WHERE kind='youtube:titles' ORDER BY rowid DESC")[0]["detail"]


@pytest.mark.parametrize("titles", [None, {"es": "Hola"}])
def test_upload_request_carries_localizations_only_when_there_are_some(tmp_path, monkeypatch, titles):
    import requests
    from factory.youtube import Channel
    f, seen = tmp_path / "v.mp4", {}
    f.write_bytes(b"x")
    ok = lambda **kw: type("R", (), {"status_code": 200, "text": "", "headers": {"Location": "u"}, "json": lambda s: {"id": "Y"}})()
    monkeypatch.setattr(requests, "post", lambda url, **kw: seen.update(kw) or ok())
    monkeypatch.setattr(requests, "put", lambda url, **kw: ok())
    ch = Channel(tmp_path / "token.json")
    monkeypatch.setattr(ch, "access", lambda: "tok")
    assert ch.upload(f, "T", "D", now(), ["a"], titles=titles) == "Y"
    body = seen["json"]
    if titles:
        assert seen["params"]["part"] == "snippet,status,localizations"
        assert body["snippet"]["defaultLanguage"] == "en"
        assert body["localizations"] == {"es": {"title": "Hola", "description": "D"}}
    else:
        assert seen["params"]["part"] == "snippet,status" and "defaultLanguage" not in body["snippet"]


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

    def broken(*a, **kw):
        raise AuthBroken("invalid_grant")
    yt.upload = broken
    stages.youtube(l, cfg(), d)
    assert not l.health("yt:t")["ok"] and "login" in l.health("yt:t")["detail"]
    assert l.q("SELECT COUNT(*) n FROM posts")[0]["n"] == 0


# ------------------------------------------------------------------ instagram stage
class FakeIG:
    def client(self, conf):  # one fake account serves every channel
        return self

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
        assert f.name.startswith("deliver_reels")  # deliver_reels_small.mp4 after Meta dropped an upload (27 Dec)
        return self.send_answer

    def state(self, cid):
        return (self.statuses.pop(0) if self.statuses else "FINISHED"), ""

    def publish(self, cid, caption="", at=None):
        self.published.append(cid)
        self.at = at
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
    assert l.cooling("ig:trial:t")  # trial refused: normal Reels for a week, then trials are asked again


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
    assert stages.render(l, c, d) == 1 and len(list(fastcraft.bank_dir("a").glob("*.json"))) == 1  # one per tick
    assert stages.render(l, c, d) == 1 and not list(fastcraft.bank_dir("a").glob("*.json"))


def test_a_failing_stage_is_recorded_and_the_rest_still_run(env, clip, monkeypatch):
    l, d, yt, work = env
    make_folder(work, "t_v3/000", clip, title="One")
    monkeypatch.setattr(runner, "ORDER", [("import", stages.import_videos),
                                          ("boom", lambda *a: (_ for _ in ()).throw(RuntimeError("x"))),
                                          ("check", stages.check), ("youtube", stages.youtube)])
    out = runner.tick(l, cfg(), d)
    assert out["boom"].startswith("error") and out["youtube"] == 1
    assert not l.health("stage:boom")["ok"] and l.lease("tick", 1)  # lease was released



# ------------------------------------------------------------------ sabotage audit (17 Dec): root-cause fixes
def test_scheduled_task_without_a_console_still_runs(tmp_path):
    """pythonw.exe (the scheduled task) has sys.stdout/sys.stderr = None: the run must not die on import."""
    code = ("import sys, runpy; sys.stdout = None; sys.stderr = None; sys.argv = ['factory', '--help']; "
            "runpy.run_module('factory', run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", code], cwd=V2, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "python -m factory" in (V2 / "data" / "factory.console.log").read_text(encoding="utf-8")


def test_a_broken_provider_ends_the_ask_instead_of_looping(tmp_path):
    l, clock, calls = Ledger(tmp_path / "l.db"), Clock(), []

    def call(p, system, prompt, mt):
        calls.append(p)
        raise ClipperError("HTTP 404: models/gemini-x-flash is not found")
    a = ai_mod.AI(l, {}, ["groq", "gemini"], call=call, clock=clock, sleep=clock.sleep)
    with pytest.raises(ai_mod.BudgetSpent):
        a.ask("hi", 10)
    assert calls == ["groq", "gemini"]  # each tried once, then the tick moves on
    assert not l.health("ai:gemini")["ok"]


def test_a_key_shared_with_another_app_stops_after_three_minute_refusals(tmp_path):
    l, clock, calls = Ledger(tmp_path / "l.db"), Clock(), []

    def call(p, system, prompt, mt):
        calls.append(p)
        raise ClipperError("HTTP 429: Rate limit reached on tokens per minute (TPM)")
    a = ai_mod.AI(l, {}, ["groq"], call=call, clock=clock, sleep=clock.sleep)
    with pytest.raises(ai_mod.BudgetSpent):
        a.ask("hi", 10)
    assert len(calls) == ai_mod.MINUTE_HITS


def test_late_numbers_are_filed_under_their_true_age_only():
    pub = datetime(2026, 12, 1, tzinfo=timezone.utc)
    assert plan.metric_ages(pub, pub + timedelta(hours=10), set()) == []
    assert plan.metric_ages(pub, pub + timedelta(hours=30), set()) == ["24h"]
    assert plan.metric_ages(pub, pub + timedelta(days=8), set()) == ["7d"]  # laptop off all week: no fake 24h/72h
    assert plan.metric_ages(pub, pub + timedelta(days=4), {"72h"}) == []


@pytest.mark.parametrize("err,who", [
    ("Network error calling https://x: timed out", "outage"), ("HTTP 503 from x: backend error", "outage"),
    ("HTTP 429 from x: slow down", "outage"), ("HTTP 403 from x: quotaExceeded", "account"),
    ("HTTP 401 from x: invalid credentials", "account"), ("HTTP 400 from x: invalidTitle", "item")])
def test_failures_are_blamed_on_the_right_thing(err, who):
    from factory.blame import blame
    assert blame(err) == who


def test_youtube_outage_or_spent_quota_never_holds_a_video(env, clip):
    from factory.youtube import Blocked
    l, d, yt, _ = env
    _ready(env, clip, 2)

    def down(*a, **kw):
        raise Blocked("YouTube refused the upload: HTTP 403 quotaExceeded", quota=True)
    yt.upload = down
    for _ in range(5):  # five bad ticks: before the fix the third one held the video for good
        l.db.execute("DELETE FROM cooldowns")
        stages.youtube(l, cfg(), d)
    assert l.video("t_v3/000")["state"] == "ready" and l.cooling("yt:t")  # video kept, channel rests to the reset
    assert not l.health("yt:t")["ok"] and "quota" in l.health("yt:t")["detail"]


def test_instagram_outage_does_not_use_up_a_reels_tries(env, clip):
    l, d, _, work = env
    ig = FakeIG([])
    ig.send = lambda cid, f: (_ for _ in ()).throw(ClipperError("Network error calling rupload: reset"))
    d.instagram = ig
    c = cfg(instagram=IG)
    make_folder(work, "t_v3/000", clip, title="Reel")
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    for _ in range(6):
        stages.instagram(l, c, d)
        l.db.execute("UPDATE posts SET next_try_at=''")
    p = l.post("t_v3/000", "instagram")
    assert p["state"] == "container" and p["attempts"] == 0


def test_trial_refusal_from_an_outage_does_not_turn_trials_off(monkeypatch):
    from factory import instagram as fig
    monkeypatch.setattr(fig.Client, "account", lambda self: "1")
    monkeypatch.setattr(fig.ig, "token", lambda: "t")
    monkeypatch.setattr(fig.ig, "graph", lambda: "https://graph")

    def boom(*a, **k):
        raise ClipperError("HTTP 500 from graph: An unexpected error has occurred")
    monkeypatch.setattr(fig.ig, "_call", boom)
    with pytest.raises(ClipperError) as e:
        fig.client({}).create("c", ai_label=True, trial=True)
    assert not isinstance(e.value, TrialRefused)


def test_unreadable_file_gets_more_tries_before_it_is_held(env, tmp_path):
    l, d, _, work = env
    f = work / "t_v3/000"
    f.mkdir(parents=True)
    (f / "final.mp4").write_bytes(b"not a video yet")  # e.g. still being written
    (f / "meta.json").write_text(json.dumps({"title": "Half", "status": "ready"}))
    stages.import_videos(l, cfg(), d)
    stages.check(l, cfg(), d)
    assert l.video("t_v3/000")["state"] == "new"
    for _ in range(stages.CHECK_TRIES):
        stages.check(l, cfg(), d)
    assert l.video("t_v3/000")["state"] == "held"


def test_stories_the_renderer_skips_are_kept_not_deleted(env, clip, monkeypatch):
    import fastcraft
    l, d, _, work = env
    bank = work.parent / "bank"
    monkeypatch.setattr(fastcraft, "bank_dir", lambda w: bank)
    bank.mkdir()
    for i, title in enumerate(["Long one", "Too short"]):
        (bank / f"{i:03d}.json").write_text(json.dumps({"title": title}))

    def render(w, stories):
        if stories[0]["title"] != "Long one":
            return []  # voiced too short: the renderer skips it
        f = make_folder(work, "t_v3/000", clip, title="Long one")
        return [f / "final.mp4"]
    d.render = render
    assert stages.render(l, cfg(writer="a"), d) == 1
    assert stages.render(l, cfg(writer="a"), d) == 0
    assert not list(bank.glob("*.json")) and [p.name for p in (bank / "not_rendered").glob("*.json")] == ["001.json"]


def test_install_switches_off_every_older_clipper_task():
    from factory import task
    names = ["\\ClipperArmyDaily", "\\ClipperArmy_youtube_1", "\\Clipper Army factory", "\\Clipper Army 9 AM",
             "\\GoogleUpdateTask"]
    assert task.legacy(names) == ["\\ClipperArmyDaily", "\\ClipperArmy_youtube_1", "\\Clipper Army 9 AM"]


def test_each_channel_reads_its_own_instagram_account(monkeypatch):
    from factory import instagram as fig
    monkeypatch.setenv("IG_ACCESS_TOKEN_STORY", "tok-story")
    monkeypatch.setenv("IG_USER_ID_STORY", "42")
    c = fig.client({"account": "STORY"})
    assert (c.token(), c.account()) == ("tok-story", "42")
    assert fig.client({}).suffix == ""  # ChatClipIt keeps the original IG_ACCESS_TOKEN / IG_USER_ID


def test_ig_setup_writes_long_token_and_account_to_env(tmp_path, monkeypatch):
    from factory import instagram as fig
    env_file = tmp_path / ".env"
    env_file.write_text("A=1\nIG_ACCESS_TOKEN_STORY=short\n", encoding="utf-8")
    for k, v in {"IG_APP_ID": "app", "IG_APP_SECRET": "sec", "IG_ACCESS_TOKEN_STORY": "short"}.items():
        monkeypatch.setenv(k, v)
    replies = {"/oauth/access_token": {"access_token": "long"},
               "/me": {"name": "Plot Twist Daily", "instagram_business_account": {"id": "77", "username": "ptd"}},
               "/debug_token": {"data": {"expires_at": 0}}}
    monkeypatch.setattr(fig.ig, "graph", lambda: "https://g")
    monkeypatch.setattr(fig.ig, "_call", lambda m, url, **k: replies[url[len("https://g"):]])
    monkeypatch.setattr(fig.Client, "room", lambda self: (0, 100))
    out = fig.setup("STORY", env_file)
    text = env_file.read_text(encoding="utf-8")
    assert "IG_ACCESS_TOKEN_STORY=long" in text and "IG_USER_ID_STORY=77" in text and "short" not in text
    assert "long" not in out and "@ptd" in out


def test_ig_setup_with_a_user_token_picks_the_named_pages_token(tmp_path, monkeypatch):
    from factory import instagram as fig
    env_file = tmp_path / ".env"
    env_file.write_text("IG_ACCESS_TOKEN_STORY=short\n", encoding="utf-8")
    for k, v in {"IG_APP_ID": "app", "IG_APP_SECRET": "sec", "IG_ACCESS_TOKEN_STORY": "short"}.items():
        monkeypatch.setenv(k, v)

    def call(m, url, **k):
        path = url[len("https://g"):]
        if path == "/me":
            raise ClipperError("HTTP 400: (#100) Tried accessing nonexisting field (instagram_business_account)")
        return {"/oauth/access_token": {"access_token": "user-long"},
                "/me/accounts": {"data": [
                    {"name": "PTD", "access_token": "page-ptd", "instagram_business_account": {"id": "7", "username": "ptd"}},
                    {"name": "CCI", "access_token": "page-cci", "instagram_business_account": {"id": "8", "username": "cci"}}]},
                "/debug_token": {"data": {"expires_at": 0}}}[path]
    monkeypatch.setattr(fig.ig, "graph", lambda: "https://g")
    monkeypatch.setattr(fig.ig, "_call", call)
    monkeypatch.setattr(fig.Client, "room", lambda self: (0, 100))
    with pytest.raises(ClipperError):  # two Pages, no handle: refuses to guess
        fig.setup("STORY", env_file)
    fig.setup("STORY", env_file, "ptd")
    text = env_file.read_text(encoding="utf-8")
    assert "IG_ACCESS_TOKEN_STORY=page-ptd" in text and "IG_USER_ID_STORY=7" in text


def test_facebook_reel_goes_through_the_shared_steps(env, clip):
    l, d, _, work = env
    make_folder(work, "t_v3/001", clip)
    d.facebook = FakeIG(["IN_PROGRESS", "FINISHED", "FINISHED"])
    c = cfg(facebook=IG)
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    for _ in range(3):
        stages.facebook(l, c, d)
    assert l.post("t_v3/001", "facebook")["state"] == "published" and d.facebook.published == ["c1"]
    assert l.post("t_v3/001", "instagram") is None  # each platform is its own post


def test_facebook_status_phases_map_to_shared_codes(monkeypatch):
    from factory import facebook as fb
    replies = iter([{"status": {"video_status": "processing", "uploading_phase": {"status": "in_progress"}}},
                    {"status": {"uploading_phase": {"status": "complete"}, "publishing_phase": {"status": "not_started"}}},
                    {"status": {"publishing_phase": {"status": "complete"}}},
                    {"status": {"video_status": "error"}}])
    monkeypatch.setattr(fb.ig, "_call", lambda *a, **k: next(replies))
    monkeypatch.setattr(fb.Client, "token", lambda self: "t")
    c = fb.client({"account": "STORY"})
    assert [c.state("v")[0] for _ in range(4)] == ["IN_PROGRESS", "FINISHED", "PUBLISHED", "ERROR"]



def test_lease_left_by_a_dead_run_is_taken(tmp_path):
    import os
    import subprocess
    import sys
    from factory.ledger import Ledger, alive
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    assert alive(os.getpid()) and not alive(p.pid)
    l = Ledger(tmp_path / "l.db")
    l.db.execute("INSERT INTO leases VALUES ('tick', ?, ?)", (f"{p.pid}@1", 9e12))  # killed by a reboot mid-tick
    assert l.lease("tick", 60)
    assert not l.lease("tick", 60)  # held by this live process


def test_reel_encode_fits_metas_upload_size_limit():
    from factory import media as m
    a = m.fit(156, m.PROFILES["reels"]["max_bytes"])  # a 2:36 story
    kbps = int(a[a.index("-b:v") + 1][:-1])
    assert "720:1280" in a[1] and (kbps + 128) * 1000 * 156 / 8 < m.PROFILES["reels"]["max_bytes"]
    assert "1080:1920" in m.fit(20, m.PROFILES["reels"]["max_bytes"])[1]  # short clips keep full size


def test_full_range_video_is_encoded_to_standard_range(tmp_path):
    src = tmp_path / "final.mp4"  # title cards from PNGs give full-range yuvj420p, which YouTube's check rejects
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=540x960:r=30:d=2",
                    "-f", "lavfi", "-i", "sine=d=2", "-shortest", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuvj420p", "-c:a", "aac", str(src)], check=True)
    assert any("yuvj420p" in p for p in media.problems(src, "shorts"))
    out, left = media.deliverable(src, "shorts", always_encode=False)
    assert left == [] and out.name == "deliver_shorts.mp4"


class FakeDrive:
    def __init__(self, lose_bytes=False):
        self.files, self.lose_bytes, self.index = {}, lose_bytes, ""

    def folder(self, name, parent=""):
        return "F"

    def upload(self, path, name, parent):
        n = path.stat().st_size - (1 if self.lose_bytes else 0)
        self.files[name] = n
        return {"id": name, "size": str(n), "webViewLink": "https://drive/" + name}

    def size(self, fid):
        return self.files[fid]

    def put_text(self, name, parent, text):
        self.index = text


def test_live_video_is_saved_to_drive_then_deleted_and_unproven_copy_is_kept(env, clip):
    l, d, yt, work = env
    c = cfg()
    f = make_folder(work, "t_v3/001", clip)
    (f / "vo.wav").write_bytes(b"x" * 10)
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    stages.youtube(l, c, d)
    vid = "t_v3/001"
    l.move_post(vid, "youtube", "scheduled", "published")
    d.drive = lambda p: drv
    drv = FakeDrive(lose_bytes=True)
    assert stages.archive(l, c, d) == 0  # no sign-in yet
    (d.data / "drive_yt_t.json").write_text('{"refresh_token": "x"}')
    assert stages.archive(l, c, d) == 0 and (f / "final.mp4").exists()  # Drive copy short: laptop file kept
    drv = FakeDrive()
    assert stages.archive(l, c, d) == 1
    assert not (f / "final.mp4").exists() and (f / "vo.wav").exists() and (f / "meta.json").exists()
    assert l.post(vid, "drive")["state"] == "published" and vid in drv.index
    assert stages.archive(l, c, d) == 0  # saved once only


def test_winner_needs_3x_median_views_and_median_watch(tmp_path):
    l = Ledger(tmp_path / "l.db")
    for i, (views, pct) in enumerate([(100, 50), (120, 40), (90, 60), (110, 55), (400, 52), (500, 30)]):
        vid = f"s/{i}"
        l.add_video(id=vid, channel="c", folder=str(tmp_path / vid), title=vid)
        l.db.execute("INSERT INTO metrics VALUES (?,?,?,?,?,?)",
                     (vid, "youtube", "72h", json.dumps({"views": views, "averageViewPercentage": pct}), "[]", "t"))
    # median views 115 (x3 = 345), median % watched 51: s/4 wins, s/5 has views but people left early
    assert stages.winners(l) == ["s/4"] and l.video("s/4")["winner"] == 1
    assert stages.winners(l) == []  # marked once


def test_no_winner_on_a_channel_with_no_views(tmp_path):
    l = Ledger(tmp_path / "l.db")
    for i in range(6):
        l.add_video(id=f"z/{i}", channel="z", folder=str(tmp_path / str(i)), title=str(i))
        l.db.execute("INSERT INTO metrics VALUES (?,?,?,?,?,?)",
                     (f"z/{i}", "youtube", "72h", json.dumps({"views": 0, "averageViewPercentage": 0}), "[]", "t"))
    assert stages.winners(l) == []


def test_facebook_gets_youtube_scheduled_videos_ahead_with_the_same_time(env, clip):
    l, d, yt, work = env
    make_folder(work, "t_v3/001", clip)
    d.facebook = FakeIG(["FINISHED", "FINISHED"])
    c = cfg(facebook={**IG, "per_day": 0})  # pacing would allow nothing now: only the hand-over can post it
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    stages.youtube(l, c, d)
    yt_at = l.post("t_v3/001", "youtube")["publish_at"]
    for _ in range(2):
        stages.facebook(l, c, d)
    fb = l.post("t_v3/001", "facebook")
    assert fb["state"] == "scheduled" and fb["publish_at"] == yt_at and d.facebook.at.isoformat().startswith(yt_at[:16])
    l.db.execute("UPDATE posts SET publish_at=? WHERE video_id='t_v3/001'", (iso(now() - timedelta(minutes=1)),))
    stages.youtube(l, c, d)  # its time passed: now it is public
    assert l.post("t_v3/001", "facebook")["state"] == "published"


def test_a_reel_stuck_after_processing_failed_gets_a_new_container_not_a_24h_wait(env, clip):
    # 23 Dec: after Meta's ProcessingFailedError the container stays IN_PROGRESS until it EXPIREs a day later; a
    # fresh upload of the same file at another moment finishes (probe: emperors/003 FINISHED on the next try)
    l, d, _, work = env
    d.instagram = FakeIG(["IN_PROGRESS"] * 3, send="processing_failed")
    c = cfg(instagram=IG)
    make_folder(work, "t_v3/000", clip, title="Reel")
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    stages.instagram(l, c, d)
    stages.instagram(l, c, d)
    assert l.post("t_v3/000", "instagram")["state"] == "processing"  # still inside the wait
    l.db.execute("UPDATE posts SET updated_at='2020-01-01T00:00:00Z' WHERE platform='instagram'")
    stages.instagram(l, c, d)
    assert l.post("t_v3/000", "instagram")["state"] == "retry"
    d.instagram.send_answer = "sent"
    stages.instagram(l, c, d)
    p = l.post("t_v3/000", "instagram")
    assert p["state"] == "published" and d.instagram.published == ["c2"]


def test_a_new_title_in_meta_is_used_until_something_is_posted(env, clip):
    l, d, yt, work = env
    f = make_folder(work, "t_v3/000", clip, title="Old")
    stages.import_videos(l, cfg(), d)
    (f / "meta.json").write_text(json.dumps({"title": "New?", "description": "d2"}), encoding="utf-8")
    stages.import_videos(l, cfg(), d)
    assert l.video("t_v3/000")["title"] == "New?"
    stages.check(l, cfg(), d)
    stages.youtube(l, cfg(), d)
    (f / "meta.json").write_text(json.dumps({"title": "Later", "description": "d2"}), encoding="utf-8")
    stages.import_videos(l, cfg(), d)
    assert l.video("t_v3/000")["title"] == "New?" and yt.sent[0][0] == "New?"  # posted: never changed here


def test_numbers_come_from_each_platforms_own_call_and_a_drive_copy_is_never_asked(env, clip, monkeypatch):
    from clipper import publish_instagram as old_ig
    from factory import facebook as fb
    l, d, _, work = env
    make_folder(work, "t_v3/001", clip)
    d.facebook = fb
    c = cfg(instagram=IG, facebook={**IG, "account": "STORY"})
    stages.import_videos(l, c, d)
    for platform, rid in (("instagram", "ig1"), ("facebook", "fb1"), ("drive", "dr1")):
        l.claim("t_v3/001", platform, "published", remote_id=rid, publish_at=iso(now() - timedelta(hours=25)))
    asked = []

    def call(method, url, **kw):
        asked.append((url.split("/v", 1)[1].split("/", 1)[1], kw["params"]["access_token"]))
        return {"data": [{"name": "fb_reels_total_plays", "values": [{"value": 12}]},
                         {"name": "post_video_likes_by_reaction_type", "values": [{"value": {"REACTION_LIKE": 2, "REACTION_LOVE": 1}}]},
                         {"name": "post_video_social_actions", "values": [{"value": {"COMMENT": 4, "SHARE": 5}}]}]}
    monkeypatch.setattr(fb.ig, "_call", call)
    monkeypatch.setattr(fb.Client, "token", lambda self: "page")
    monkeypatch.setattr(old_ig, "stats", lambda rid: {"views": 7, "asked": rid})
    stages.collect(l, c, d)
    got = {r["platform"]: json.loads(r["data"]) for r in l.q("SELECT platform, data FROM metrics")}
    assert asked == [("fb1/video_insights", "page")] and set(got) == {"instagram", "facebook"}
    assert got["instagram"]["asked"] == "ig1"
    assert [got["facebook"][k] for k in ("views", "likes", "comments", "shares")] == [12, 3, 4, 5]


# ---------------------------------------------------------------------------------------------- one sign-in
ALL = "https://www.googleapis.com/auth/"
SCOPES = " ".join(ALL + s for s in ("youtube.upload", "youtube.readonly", "yt-analytics.readonly", "drive.file"))


@pytest.fixture
def google(monkeypatch):
    """Google as signin.py sees it; change `reply` / `who` to change what it answers."""
    g = {"reply": {"access_token": "a", "refresh_token": "new", "scope": SCOPES},
         "who": {"id": "UC1", "snippet": {"title": "Test", "customUrl": "@test"}}, "opened": []}
    monkeypatch.setenv("YT_CLIENT_ID", "id")
    monkeypatch.setenv("YT_CLIENT_SECRET", "s")

    def browser(url):  # the person presses Allow: Google sends the browser back to our address with a code
        import threading
        import urllib.parse
        import urllib.request
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        g["opened"].append(q)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        threading.Thread(target=lambda: opener.open(f"{q['redirect_uri']}/?code=c&state={q['state']}")).start()
    monkeypatch.setattr(signin.webbrowser, "open", browser)
    monkeypatch.setattr(signin.old, "_form", lambda data: g["reply"])
    monkeypatch.setattr(signin, "http_json", lambda *a, **k: {"items": [g["who"]]})
    return g


CH = {"name": "Test", "yt_token": "yt_t.json", "links": {"youtube": "https://www.youtube.com/channel/UC1"}}


def test_one_google_page_signs_in_youtube_and_drive(google, tmp_path):
    msg = signin.sign_in(CH, tmp_path)
    assert len(google["opened"]) == 1 and set(google["opened"][0]["scope"].split()) == set(SCOPES.split())
    for f in ("yt_t.json", "drive_yt_t.json"):
        assert json.loads((tmp_path / f).read_text())["refresh_token"] == "new"
    assert "no end date" in msg


def test_sign_in_says_when_google_will_end_it(google, tmp_path):
    google["reply"]["refresh_token_expires_in"] = 604799
    assert "ends it in 7 days" in signin.sign_in(CH, tmp_path)


@pytest.mark.parametrize("break_it, says", [
    (lambda g: g["reply"].update(scope=SCOPES.replace(ALL + "drive.file", "").strip()), "drive.file"),
    (lambda g: g["who"].update(id="UC2", snippet={"title": "Other", "customUrl": "@other"}), "That was Other")])
def test_bad_sign_in_keeps_the_old_one(google, tmp_path, break_it, says):
    (tmp_path / "yt_t.json").write_text('{"refresh_token": "old"}')
    break_it(google)
    with pytest.raises(ClipperError, match=says):
        signin.sign_in(CH, tmp_path)
    assert "old" in (tmp_path / "yt_t.json").read_text() and not (tmp_path / "drive_yt_t.json").exists()


def test_channel_link_by_handle_or_id():
    who = {"id": "UC1", "snippet": {"customUrl": "@thechatclipit"}}
    assert signin._same_channel(who, "https://www.youtube.com/@theChatClipIt")
    assert not signin._same_channel(who, "https://www.youtube.com/@other")


@pytest.mark.parametrize("left, ok, says", [(None, True, "no end date"), (6 * 86400, True, "6.0 days"),
                                            (86400, False, "1.0 days")])
def test_health_warns_before_google_ends_a_sign_in(env, monkeypatch, left, ok, says):
    l, d, _ = env[:3]
    monkeypatch.setenv("YT_CLIENT_ID", "id")
    monkeypatch.setenv("YT_CLIENT_SECRET", "s")
    monkeypatch.setattr(signin.old, "_form", lambda data: {"access_token": "a", **(
        {} if left is None else {"refresh_token_expires_in": left})})
    d.clients.clear()
    d.youtube = Channel
    stages.health(l, cfg(), d)
    h = l.health("yt:t:signin")
    assert bool(h["ok"]) is ok and says in h["detail"]


def test_a_video_with_not_before_waits_for_a_later_slot_and_others_go_first(env, clip):
    l, d, yt, work = env
    make_folder(work, "t_v3/000", clip, title="Later", not_before=iso(now() + timedelta(days=2)))
    make_folder(work, "t_v3/001", clip, title="Now")
    stages.import_videos(l, cfg(), d)
    stages.check(l, cfg(), d)
    stages.youtube(l, cfg(), d)
    at = {t: a for t, a in yt.sent}
    assert at["Later"] >= now() + timedelta(days=2) > at["Now"]


def test_sign_in_refuses_another_channel_when_the_id_is_stored(google, tmp_path):
    google["who"].update(id="UC_PTD", snippet={"title": "Plot Twist Daily", "customUrl": "@theChatClipIt"})
    with pytest.raises(ClipperError, match="That was Plot Twist Daily"):
        signin.sign_in({**CH, "youtube": {"channel_id": "UC_CCI"}}, tmp_path)
    assert not (tmp_path / "yt_t.json").exists()


def test_upload_refused_when_the_sign_in_is_another_channel(env, clip):
    l, d, yt, work = env
    make_folder(work, "t_v3/000", clip)
    c = cfg(youtube={"slots_utc": ["10:00"], "buffer_days": 3, "max_uploads_24h": 8, "channel_id": "UC_OTHER"})
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    stages.youtube(l, c, d)
    assert yt.sent == [] and "signed in as Test, not Test" in l.health("yt:t")["detail"]
    stages.youtube(l, cfg(youtube={**c["channels"]["t"]["youtube"], "channel_id": "UC_T"}), d)
    assert len(yt.sent) == 1


def test_facebook_sign_in_writes_each_channels_page_token_only_with_read_insights(tmp_path, monkeypatch):
    from factory import fblogin
    env_file = tmp_path / ".env"
    env_file.write_text("IG_USER_ID_A=1\nIG_ACCESS_TOKEN_A=old\nIG_USER_ID=2\nIG_ACCESS_TOKEN=old0\n")
    for k, v in {"IG_APP_ID": "app", "IG_APP_SECRET": "s", "IG_USER_ID_A": "1", "IG_USER_ID": "2"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(fblogin, "_ask", lambda app: ("code", "http://localhost/"))
    granted = set(fblogin.SCOPES.split(","))

    def call(method, url, params=None, **k):
        if url.endswith("/oauth/access_token"):
            return {"access_token": "user"}
        if url.endswith("/me/permissions"):
            return {"data": [{"permission": p, "status": "granted"} for p in granted]}
        if url.endswith("/debug_token"):
            return {"data": {"scopes": sorted(granted)}}
        if url.endswith(("/1", "/2")):
            return {"id": url[-1]}
        return {"data": [{"name": "Page A", "access_token": "pageA", "instagram_business_account": {"id": "1"}},
                         {"name": "Page 0", "access_token": "page0", "instagram_business_account": {"id": "2"}}]}
    monkeypatch.setattr(fblogin.ig, "_call", call)
    assert "Page A, Page 0" in fblogin.sign_in(env_file, ["A", ""])
    assert "IG_ACCESS_TOKEN_A=pageA" in env_file.read_text() and "IG_ACCESS_TOKEN=page0" in env_file.read_text()
    assert "IG_ACCESS_TOKEN_A=old" in next(tmp_path.glob(".env.before-fb-login-*")).read_text()  # old tokens kept
    granted.discard("read_insights")
    env_file.write_text("IG_ACCESS_TOKEN_A=keep\n")
    with pytest.raises(ClipperError, match="read_insights"):
        fblogin.sign_in(env_file, ["A"])
    assert env_file.read_text() == "IG_ACCESS_TOKEN_A=keep\n"


def test_channels_on_one_youtube_account_share_slots(env, clip):
    l, d, yt, work = env
    make_folder(work, "t_v3/000", clip, title="Long")
    make_folder(work, "t/000", clip, title="Brief")
    c = cfg(folders=["t_v3/*"], youtube={"slots_utc": ["18:30"], "buffer_days": 3, "max_uploads_24h": 8})
    c["channels"]["b"] = {**c["channels"]["t"], "folders": ["t/*"]}
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    stages.youtube(l, c, d)
    at = sorted(a for _, a in yt.sent)
    assert len(at) == 2 and at[0] != at[1]  # same account: never two at 18:30 on one day


@pytest.mark.parametrize("title, desc", [("**Title:** Midnight Bass", "d"), ("Midnight Bass", "Description: x"),
                                         ("Why Did Rome **Win**?", "d")])
def test_a_writers_label_in_title_or_description_holds_the_video(env, clip, title, desc):
    l, d, yt, work = env
    f = make_folder(work, "t_v3/000", clip, title=title)
    m = json.loads((f / "meta.json").read_text(encoding="utf-8")); m["description"] = desc
    (f / "meta.json").write_text(json.dumps(m), encoding="utf-8")
    stages.import_videos(l, cfg(), d)
    v = l.video("t_v3/000")
    assert v["state"] == "held" and "label" in v["reason"]


def test_unlabel_strips_markdown_labels():
    import core
    assert core.unlabel("**Title:** Midnight Bass and the Cactus Clause") == "Midnight Bass and the Cactus Clause"
    assert core.unlabel("Why Did Alexander Oversleep? Gaugamela, 331 BC") == "Why Did Alexander Oversleep? Gaugamela, 331 BC"


NOTE = "Narration voice is AI-generated (Kokoro). Battle scenes are a 3D reconstruction. Music and sound made for this channel."


@pytest.mark.parametrize("written, seen", [
    (f"Story.\n\nSources\nLivy, book 22\n\n{NOTE}\n\n#history\n", "Story.\n\nSources\nLivy, book 22\n\n#history\n"),
    ("Story.\n\nMaps drawn from Natural Earth (public domain). Narration voice is AI-generated (Kokoro). Music composed "
     "for this channel.\n#history", "Story.\n\nMaps drawn from Natural Earth (public domain).\n#history"),
    ("Story.\n\nNarrated with an AI voice; visuals are maps and illustrations made with code.\n\n#rome", "Story.\n\n#rome"),
    ("An AI voice fooled a bank.\n\n\nMusic made in 1920.", "An AI voice fooled a bank.\n\n\nMusic made in 1920."),
])
def test_captions_do_not_say_how_the_video_was_made(written, seen):
    assert stages.caption(written) == seen


def test_the_note_is_dropped_from_new_videos_and_from_rows_already_waiting(env, clip):
    l, d, yt, work = env
    make_folder(work, "t_v3/001", clip, title="A", description=f"Story.\n\n{NOTE}\n\n#rome")
    stages.import_videos(l, cfg(), d)
    assert l.video("t_v3/001")["description"] == "Story.\n\n#rome"
    l.db.execute("UPDATE videos SET description=?", (f"Story.\n\n{NOTE}\n\n#rome",))  # as rows were before
    l.claim("t_v3/001", "instagram", "cloud")
    stages.import_videos(l, cfg(), d)
    assert l.video("t_v3/001")["description"] == "Story.\n\n#rome"
    assert not l.q("SELECT 1 FROM events WHERE kind='video:retitled'")
