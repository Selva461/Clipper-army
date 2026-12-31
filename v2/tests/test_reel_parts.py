"""27 Dec: Reels too long for one post go up as parts; Facebook's length refusal re-cuts; failed Reels can be reopened;
a dropped upload is sent smaller; numbers problems clear once numbers come in."""
import json
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest

from test_factory import FakeIG, IG, cfg, clip, env, make_folder  # noqa: F401  (fixtures and fakes)
from factory import media, parts, plan, stages
from factory.ledger import iso, now

REAL_DUE = plan.instagram_due


def _clip(path: Path, secs: float, gaps=()) -> Path:
    """A vertical test video; gaps = [(start, end), ...] of silence in its sound."""
    path.parent.mkdir(parents=True, exist_ok=True)
    vol = "*".join(f"(1-between(t\\,{a}\\,{b}))" for a, b in gaps) or "1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=blue:s=540x960:r=30:d={secs}",
                    "-f", "lavfi", "-i", f"aevalsrc=0.5*sin(440*2*PI*t)*{vol}:s=48000:d={secs}", "-shortest",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-movflags", "+faststart", str(path)], check=True)
    return path


@pytest.fixture(scope="module")
def long_clip(tmp_path_factory):
    return _clip(tmp_path_factory.mktemp("long") / "long.mp4", 50, gaps=[(16.0, 17.0), (33.5, 34.5)])


class PartsIG(FakeIG):
    """Records the file and caption of every Reel."""

    def __init__(self, statuses=(), send="sent"):
        super().__init__(statuses, send=send)
        self.files, self.captions = [], []

    def create(self, caption, *, ai_label, trial):
        self.captions.append(caption)
        return super().create(caption, ai_label=ai_label, trial=trial)

    def send(self, cid, f):
        self.files.append(Path(f))
        return self.send_answer


LONG_IG = {**IG, "trial": False, "max_part_s": 22}    # 22 s Reels, so a 50 s test video needs 3 parts


def _setup(env, clip, monkeypatch, conf=LONG_IG, platform="instagram"):
    l, d, _, work = env
    make_folder(work, "t_v3/001", clip, title="Long one", description="The whole story.")
    c = cfg(**{platform: conf}, policy={"min_s": 1, "max_s": 900, "needs_ok": False})
    monkeypatch.setattr(plan, "instagram_due", lambda *a, **k: True)  # pace is tested on its own below
    fake = PartsIG()
    setattr(d, platform, fake)
    stages.import_videos(l, c, d)
    stages.check(l, c, d)
    return l, d, c, fake


def test_cuts_are_near_equal_fit_the_limit_and_land_on_pauses():
    cuts = parts.cut_points(530.0, 180.0, quiet=[174.0, 180.5, 352.0, 360.2])
    assert len(cuts) == 4 and cuts[0] == 0 and cuts[-1] == 530.0          # 530 s -> 3 parts, not 2
    assert cuts[1:3] == [174.0, 352.0]       # moved to pauses near the thirds (180.5 would leave 2 parts too long)
    assert all(b - a <= 178.0 for a, b in zip(cuts, cuts[1:]))
    assert parts.cut_points(170.0, 180.0, quiet=[]) == [0.0, 170.0]        # fits: posted whole


def test_a_cut_never_makes_a_part_too_long_even_next_to_a_pause():
    cuts = parts.cut_points(350.0, 180.0, quiet=[160.0])                   # the pause would leave 190 s after it
    assert all(b - a <= 178.0 for a, b in zip(cuts, cuts[1:]))


def test_a_video_too_long_for_one_reel_is_not_held_and_goes_up_as_parts_in_order(env, long_clip, monkeypatch):
    l, d, c, fake = _setup(env, long_clip, monkeypatch)
    assert l.video("t_v3/001")["state"] == "ready"                         # before: held or failed as too long
    for _ in range(4):
        stages.instagram(l, c, d)
    rows = {r["platform"]: r["state"] for r in l.q("SELECT platform, state FROM posts")}
    assert rows == {"instagram": "published", "instagram:2": "published", "instagram:3": "published"}
    assert [f.name for f in fake.files] == ["part_1_of_3.mp4", "part_2_of_3.mp4", "part_3_of_3.mp4"]
    assert fake.captions[0].startswith("Part 1/3 · The whole story.") and "Part 2 is next" in fake.captions[0]
    assert fake.captions[2].startswith("Part 3/3 ·") and "is next" not in fake.captions[2]
    lens = [float(media.probe(f)["format"]["duration"]) for f in fake.files]
    assert all(l_ <= 22 for l_ in lens) and abs(sum(lens) - 50) < 1      # nothing lost, nothing too long
    assert all(not media.problems(f, "reels") for f in fake.files)
    cuts = parts.get(l, "t_v3/001", "instagram")["cuts"]
    assert 15.5 <= cuts[1] <= 17.5 and 33 <= cuts[2] <= 35                 # cut in the pauses, not mid-word
    m = json.loads((Path(l.video("t_v3/001")["folder"]) / "meta.json").read_text(encoding="utf-8"))
    assert "instagram" in m and "instagram:3" in m                         # older tools see every part as posted


def test_the_next_part_waits_for_the_channels_pace(env, long_clip, monkeypatch):
    l, d, c, fake = _setup(env, long_clip, monkeypatch)
    monkeypatch.setattr(plan, "instagram_due", REAL_DUE)
    stages.instagram(l, c, d)
    stages.instagram(l, c, d)
    assert [r["platform"] for r in l.q("SELECT platform FROM posts")] == ["instagram"]   # 4 h gap before part 2


def test_a_failed_part_stops_the_series_and_archive_counts_it_done(env, long_clip, monkeypatch):
    l, d, c, fake = _setup(env, long_clip, monkeypatch)
    stages.instagram(l, c, d)
    l.claim("t_v3/001", "instagram:2", "failed")
    assert parts.next_part(l, "t", "instagram") is None
    assert parts.finished(l, "t_v3/001", "instagram")
    l.db.execute("DELETE FROM posts WHERE platform='instagram:2'")
    assert not parts.finished(l, "t_v3/001", "instagram")                  # part 2 and 3 still to go


def test_facebook_refusing_the_length_re_cuts_into_shorter_parts(env, long_clip, monkeypatch):
    monkeypatch.setattr(parts, "FB_SHORT", 25.0)
    l, d, c, fake = _setup(env, long_clip, monkeypatch, conf={**IG, "trial": False}, platform="facebook")
    fake.statuses = ["ERROR"]
    fake.state = lambda cid, s=fake: ((s.statuses.pop(0), "(#1363128) duration that isn't supported")
                                      if s.statuses else ("FINISHED", ""))
    stages.facebook(l, c, d)                                               # sent whole: Facebook refuses the length
    assert l.post("t_v3/001", "facebook")["state"] == "retry"
    assert parts.total(l, "t_v3/001", "facebook") == 3
    for _ in range(4):
        stages.facebook(l, c, d)
    assert fake.files[0].name == "final.mp4" or fake.files[0].name.startswith("deliver")
    assert [f.name for f in fake.files[1:]] == ["part_1_of_3.mp4", "part_2_of_3.mp4", "part_3_of_3.mp4"]
    assert {r["platform"]: r["state"] for r in l.q("SELECT platform, state FROM posts")} == {
        "facebook": "published", "facebook:2": "published", "facebook:3": "published"}


def test_facebook_gets_scheduled_parts_one_gap_apart(env, long_clip, monkeypatch):
    l, d, c, fake = _setup(env, long_clip, monkeypatch, conf={**LONG_IG, "min_gap_h": 3}, platform="facebook")
    at = now() + timedelta(days=1)
    l.claim("t_v3/001", "youtube", "scheduled", remote_id="y1", publish_at=iso(at))
    monkeypatch.setattr(plan, "instagram_due", lambda *a, **k: False)     # only the hand-over ahead
    for _ in range(3):
        stages.facebook(l, c, d)
    got = {r["platform"]: (r["state"], r["publish_at"]) for r in l.q("SELECT * FROM posts WHERE platform LIKE 'facebook%'")}
    assert [got[k][0] for k in ("facebook", "facebook:2", "facebook:3")] == ["scheduled"] * 3
    assert [got[k][1] for k in ("facebook", "facebook:2", "facebook:3")] == [
        iso(at), iso(at + timedelta(hours=3)), iso(at + timedelta(hours=6))]


def test_reopen_gives_too_long_and_dropped_reels_another_go_and_touches_nothing_posted(env, long_clip):
    l, d, _, work = env
    for i in range(1, 5):
        make_folder(work, f"t_v3/00{i}", long_clip, title=f"V{i}")
    stages.import_videos(l, cfg(), d)
    l.claim("t_v3/001", "instagram", "failed")
    l.db.execute("UPDATE posts SET last_error='530 MB' WHERE video_id='t_v3/001'")
    l.claim("t_v3/002", "facebook", "failed")
    l.db.execute("UPDATE posts SET last_error='351.7 s (allowed 3-180 s)' WHERE video_id='t_v3/002'")
    l.claim("t_v3/003", "instagram", "failed")
    l.db.execute("UPDATE posts SET last_error='Meta dropped the upload; sending it again' WHERE video_id='t_v3/003'")
    l.claim("t_v3/004", "instagram", "failed")
    l.db.execute("UPDATE posts SET last_error='caption refused' WHERE video_id='t_v3/004'")
    l.claim("t_v3/004", "facebook", "published", remote_id="f4")
    listed = parts.reopen(l, dry_run=True)
    assert len(listed) == 3 and len(l.q("SELECT * FROM posts")) == 5      # a dry run changes nothing
    parts.reopen(l)
    left = {(r["video_id"], r["platform"]) for r in l.q("SELECT * FROM posts")}
    assert left == {("t_v3/004", "instagram"), ("t_v3/004", "facebook")}  # another reason, or posted: kept
    parts.reopen(l, "t_v3/004")                                            # named by hand: any failed reason
    assert {(r["video_id"], r["platform"]) for r in l.q("SELECT * FROM posts")} == {("t_v3/004", "facebook")}


def test_after_meta_drops_an_upload_the_next_try_sends_a_smaller_file(env, monkeypatch, tmp_path):
    clip = _clip(tmp_path / "c.mp4", 8)
    l, d, c, fake = _setup(env, clip, monkeypatch, conf={**IG, "trial": False})
    fake.send_answer = "processing_failed"
    fake.statuses = ["IN_PROGRESS"] * 3
    stages.instagram(l, c, d)
    l.db.execute("UPDATE posts SET updated_at='2020-01-01T00:00:00Z'")
    stages.instagram(l, c, d)                                              # dropped: a fresh container
    fake.send_answer = "sent"
    stages.instagram(l, c, d)
    stages.instagram(l, c, d)
    assert [f.name for f in fake.files] == ["deliver_reels.mp4", "deliver_reels_small.mp4"]
    assert l.post("t_v3/001", "instagram")["state"] == "published"


def test_numbers_use_the_channels_own_instagram_account_and_clear_an_old_problem(env, monkeypatch, tmp_path):
    clip = _clip(tmp_path / "c.mp4", 5)
    l, d, _, work = env
    make_folder(work, "t_v3/001", clip)
    c = cfg(instagram={**IG, "account": "STORY"})
    stages.import_videos(l, c, d)
    l.claim("t_v3/001", "instagram", "published", remote_id="18000000000000001",
            publish_at=iso(now() - timedelta(hours=25)))
    l.set_health("ig:t:numbers", False, "(#100) Tried accessing nonexisting field (like_count)")

    class Acct:
        def client(self, conf):
            assert conf["account"] == "STORY"
            return self

        def stats(self, rid):
            return {"views": 9, "likes": 2, "asked": rid}
    d.instagram = Acct()
    stages.collect(l, c, d)
    got = json.loads(l.q("SELECT data FROM metrics WHERE platform='instagram'")[0]["data"])
    assert got["asked"] == "18000000000000001" and got["views"] == 9
    assert l.health("ig:t:numbers")["ok"] == 1                            # no longer on "Needs attention"


def test_instagram_stats_asks_with_the_channels_key_and_keeps_counts_if_insights_fail(monkeypatch):
    from clipper.common import ClipperError
    from factory import instagram
    asked = []

    def call(method, url, params=None, **kw):
        asked.append((url.rsplit("/", 1)[-1], params["access_token"]))
        if url.endswith("/insights"):
            raise ClipperError("(#100) metric renamed")
        return {"like_count": 3, "comments_count": 1}
    monkeypatch.setattr(instagram.ig, "_call", call)
    monkeypatch.setattr(instagram.ig, "graph", lambda: "https://graph.facebook.com/v25.0", raising=False)
    c = instagram.Client("STORY")
    monkeypatch.setattr(c, "token", lambda: "story-key")
    out = c.stats("1800")
    assert out["likes"] == 3 and out["comments"] == 1 and "insights_error" in out
    assert asked == [("1800", "story-key"), ("insights", "story-key")]


# ------------------------------------------------------------------ the cloud script posts parts too (27 Dec)
from test_cloud import world  # noqa: E402,F401  (runs the real Code.gs with Node)


@pytest.mark.skipif(not __import__("shutil").which("node"), reason="Node.js runs the script")
def test_the_cloud_posts_a_long_video_as_parts_in_order_and_the_ledger_gets_each_one(world, long_clip):
    world.conf["channels"]["t"]["instagram"]["max_part_s"] = 22
    world.conf["channels"]["t"]["policy"]["max_s"] = 900
    make_folder(Path(world.deps.work), "t_v3/001", long_clip, description="The whole story.")
    stages.import_videos(world.ledger, world.conf, world.deps)
    stages.check(world.ledger, world.conf, world.deps)
    world.on()
    rows = {r["platform"]: r["state"] for r in world.ledger.q("SELECT platform, state FROM posts")}
    assert rows == {"instagram": "cloud", "instagram:2": "cloud", "instagram:3": "cloud"}
    queue = json.loads(world.box.read("plan.json"))["queue"]
    assert [q["id"] for q in queue] == ["t_v3/001", "t_v3/001#2", "t_v3/001#3"]
    assert queue[1]["caption"].startswith("Part 2/3 ·") and queue[1]["video"] == "t_v3_001_part2.mp4"
    for _ in range(3):                       # one Reel per pace window (min_gap_h 3), each part a Reel of its own
        for _ in range(4):
            world.script()
        world.script(3 * 60)
    world.laptop()
    rows = {r["platform"]: r["state"] for r in world.ledger.q("SELECT platform, state FROM posts")}
    assert rows == {"instagram": "published", "instagram:2": "published", "instagram:3": "published"}
    assert len(world.meta["posts"]) == 3                                  # each part once, never twice
    assert len({r["remote_id"] for r in world.ledger.q("SELECT remote_id FROM posts")}) == 3


def test_a_reopened_reel_gets_its_video_back_from_the_drive_archive(env, tmp_path):
    clip = _clip(tmp_path / "c.mp4", 5)
    l, d, _, work = env
    f = make_folder(work, "t_v3/001", clip)
    c = cfg(instagram=IG)
    stages.import_videos(l, c, d)
    l.claim("t_v3/001", "drive", "published", remote_id="drv1")
    (f / "final.mp4").unlink()                                             # the archive moved it to Drive
    asked = []

    class FakeDrive:
        def __init__(self, token):
            asked.append(token.name)

        def download(self, fid, dest):
            asked.append(fid)
            dest.write_bytes(clip.read_bytes())
            return dest.stat().st_size
    msg = parts.restore(l, "t_v3/001", FakeDrive, d.data, c)
    assert msg.startswith("video brought back") and (f / "final.mp4").exists()
    assert asked == ["drive_yt_t.json", "drv1"]
    assert parts.restore(l, "t_v3/001", FakeDrive, d.data, c) == "video is on the laptop"


def test_drive_download_is_checked_by_size_and_never_leaves_a_half_file(tmp_path, monkeypatch):
    import requests
    from clipper.common import ClipperError
    from factory import drive as drive_mod
    dv = drive_mod.Drive(tmp_path / "t.json")
    monkeypatch.setattr(dv, "_h", lambda: {})
    monkeypatch.setattr(dv, "size", lambda fid: 10)

    class R:
        status_code = 200

        def __init__(self, body):
            self.body = body

        def iter_content(self, n):
            yield self.body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(requests, "get", lambda *a, **k: R(b"x" * 4))
    dest = tmp_path / "final.mp4"
    with pytest.raises(ClipperError):
        dv.download("f1", dest)
    assert not dest.exists() and not (tmp_path / "final.mp4.part").exists()
    monkeypatch.setattr(requests, "get", lambda *a, **k: R(b"x" * 10))
    assert dv.download("f1", dest) == 10 and dest.read_bytes() == b"x" * 10


def test_instagram_gets_five_hashtags_the_others_get_all():
    from factory.instagram import five_tags
    text = "Story #1 of 2.\n\nSources\nLivy\n\n"
    tags = " ".join(f"#t{i}" for i in range(12))
    assert five_tags("Sources\nLivy\n\n" + tags + "\n") == "Sources\nLivy\n\n#t0 #t1 #t2 #t3 #t4\n"
    assert five_tags("no tags, C#sharp") == "no tags, C#sharp"
    assert five_tags(text + "#a #b").endswith("#a #b")
