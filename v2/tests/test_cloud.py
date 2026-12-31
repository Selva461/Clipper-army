"""The hand-over to the cloud script, with the real script/Code.gs run by Node against a folder on disk and a pretend
Instagram: nothing here reaches the internet. CLOUD_SCRIPT points at Code.gs when it isn't next to the tests."""
import json
import os
import shutil
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1]), str(HERE)]
from factory import cloud, stages  # noqa: E402
from factory.ledger import iso, now, parse  # noqa: E402
from test_factory import cfg, clip, env, make_folder  # noqa: E402,F401

SCRIPT = Path(os.environ.get("CLOUD_SCRIPT", HERE.parent / "factory" / "cloud_script" / "Code.gs"))
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node.js runs the script")
IG = {"per_day": 6, "min_gap_h": 3, "trial": False, "ai_label": True, "cloud": True, "ahead": 60}


class Box:
    """cloud.Folder on a local directory."""
    def __init__(self, root: Path):
        self.dir = root / "Test cloud posting"
        self.dir.mkdir(parents=True, exist_ok=True)

    def files(self):
        return {f.name: {"id": f.name, "size": f.stat().st_size} for f in self.dir.iterdir()}

    def read(self, i):
        return (self.dir / i).read_text(encoding="utf-8")

    def write(self, name, body, file_id="", mime=""):
        assert not (self.dir / name).exists() or file_id == name  # a second file of the same name would stop the script
        (self.dir / name).write_bytes(body)

    def delete(self, i):
        (self.dir / i).unlink()


class Account:
    user, key = "42", "SECRETKEY"

    def client(self, conf):
        return self

    def account(self):
        return self.user

    def token(self):
        return self.key

    def room(self):
        return 0, 50

    def create(self, *a, **k):
        raise AssertionError("the laptop must not start a Reel that is the cloud's")


@pytest.fixture
def world(env, clip, tmp_path, monkeypatch):  # noqa: F811
    l, d, _, work = env
    drive, wf, clock = tmp_path / "drive", tmp_path / "world.json", [now()]
    drive.mkdir()
    wf.write_text(json.dumps({"containers": {}, "posts": [], "calls": [], "props": {}, "key": "SECRETKEY"}))
    d.cloud, d.instagram = (lambda token, name: Box(drive)), Account()
    for m in ("factory.cloud", "factory.stages", "factory.ledger"):
        monkeypatch.setattr(f"{m}.now", lambda: clock[0])

    class W:
        ledger, deps, conf, box = l, d, cfg(instagram=dict(IG)), Box(drive)

        def add(self, *ids):
            for i in ids:
                make_folder(work, i, clip)
            stages.import_videos(l, self.conf, d)
            stages.check(l, self.conf, d)

        def laptop(self):
            stages.cloud(l, self.conf, d)
            stages.instagram(l, self.conf, d)

        def script(self, minutes=10, ok=(0,), **change):
            clock[0] += timedelta(minutes=minutes)
            if change:
                wf.write_text(json.dumps({**self.meta, **change}))
            p = subprocess.run(["node", str(HERE / "run_script.js"), str(SCRIPT), str(drive), str(wf), iso(clock[0])],
                               capture_output=True, text=True)
            assert p.returncode in ok, p.stderr
            return p.stderr

        @property
        def meta(self):
            return json.loads(wf.read_text())

        @property
        def state(self):
            return json.loads(self.box.read("state.json"))

        def laptop_cloud_only(self):
            stages.cloud(l, self.conf, d)

        def on(self):
            """First contact: folder made, script runs once, key handed over, queue filled."""
            self.laptop_cloud_only()
            self.script()
            self.laptop()
    return W()


def test_a_reel_is_handed_over_posted_once_and_comes_back_with_its_link_and_numbers(world):
    world.add("t_v3/001")
    world.on()
    assert world.ledger.post("t_v3/001", "instagram")["state"] == "cloud"
    for _ in range(4):
        world.script()
    assert len(world.meta["posts"]) == 1
    assert world.meta["containers"]["c1"]["is_ai_generated"] == "true"
    assert not (world.box.dir / "t_v3_001.mp4").exists()  # posted: Drive space is free again
    world.script(25 * 60)
    world.script(50 * 60)
    world.laptop()
    p = world.ledger.post("t_v3/001", "instagram")
    assert (p["state"], p["remote_id"], p["url"]) == ("published", "m1", "https://instagram.com/reel/m1")
    got = {r["age"]: json.loads(r["data"]) for r in world.ledger.q("SELECT * FROM metrics")}
    # the 24 h numbers would have been lost with the laptop off; 72 h is still open, so the laptop takes it itself
    assert list(got) == ["24h"] and got["24h"]["views"] == 900 and got["24h"]["avg_watch_ms"] == 21000
    assert 24 <= got["24h"]["hours"] < 26


def test_the_laptop_keeps_posting_until_the_script_has_run(world):
    world.add("t_v3/001")
    world.deps.instagram.create = lambda *a, **k: (_ for _ in ()).throw(cloud.ClipperError("laptop tried to post"))
    world.laptop()
    assert "laptop tried" in world.ledger.health("ig:t")["detail"] and world.ledger.post("t_v3/001", "instagram") is None
    assert not (world.box.dir / "key.json").exists()  # the key isn't sent before there is a script to take it
    assert not world.ledger.health("cloud:t")["ok"]


def test_the_key_leaves_drive_once_the_script_has_it_and_a_new_key_replaces_it(world):
    world.add("t_v3/001")
    world.on()
    assert (world.box.dir / "key.json").exists()
    world.script()
    world.laptop()
    assert not (world.box.dir / "key.json").exists()
    assert "SECRETKEY" not in "".join(f.read_text(errors="ignore") for f in world.box.dir.glob("*.json"))
    world.deps.instagram.key = "NEWKEY"
    world.laptop()
    world.script(key="NEWKEY")
    world.laptop()
    assert not (world.box.dir / "key.json").exists() and world.state["problem"] == ""


def test_pace_counts_the_gap_the_day_and_posts_made_elsewhere(world):
    world.conf["channels"]["t"]["instagram"].update(per_day=2)
    world.add(*(f"t_v3/00{i}" for i in range(4)))
    world.on()
    begun = []
    for _ in range(40):  # 10 hours
        world.script(15)
        begun = [i["started_at"] for i in world.state["items"].values()]
    assert len(begun) == 2 and parse(begun[1]) - parse(begun[0]) >= timedelta(hours=3)
    world.script(24 * 60, used=2)  # a new day, but Meta has counted two posts made by hand
    assert len(world.state["items"]) == 2
    world.script(used=0)
    assert len(world.state["items"]) == 3


def test_posting_times_get_one_reel_each_however_long_instagram_takes(world):
    slots = ["01:00", "03:00", "05:00", "13:00", "18:00", "23:00"]
    world.conf["channels"]["t"]["instagram"].update(per_day=6, min_gap_h=2, slots_utc=slots)
    world.add(*(f"t_v3/00{i}" for i in range(9)))
    world.on()
    for _ in range(26 * 4):  # 26 hours; Meta counts six posts in 24 h all along, its own limit is 50
        world.script(15, used=6)
    begun = sorted(parse(i["started_at"]) for i in world.state["items"].values())[1:]  # the first came at hand-over
    assert len(begun) in (6, 7)
    for t in begun:
        assert min((t - t.replace(hour=int(s[:2]), minute=0, second=0, microsecond=0)) % timedelta(days=1)
                   for s in slots) < timedelta(minutes=15)
    assert len({t.strftime("%d %H") for t in begun}) == len(begun)


def test_posting_times_still_stop_at_metas_own_limit_and_missed_ones_are_not_made_up(world):
    world.conf["channels"]["t"]["instagram"].update(slots_utc=["01:00", "13:00"])
    world.add(*(f"t_v3/00{i}" for i in range(5)))
    world.on()
    world.script(used=50)
    n = len(world.state["items"])
    world.script(24 * 60)
    assert len(world.state["items"]) == n
    world.script(3 * 24 * 60, used=0)  # three days without a run: one Reel now, not six
    world.script(1)
    assert len(world.state["items"]) == n + 1


@pytest.mark.parametrize("runs_before, saved", [(0, '"state":"start"'), (1, '"state":"publishing"')])
def test_a_run_that_dies_halfway_never_posts_twice(world, runs_before, saved):
    world.add("t_v3/001")
    world.on()
    for _ in range(runs_before):
        world.script()
    world.script(ok=(3,), die_after=saved)
    world.script(die_after="")
    for _ in range(3):
        world.script()
    assert len(world.meta["posts"]) == 1 and world.state["items"]["t_v3/001"]["state"] == "published"


def test_published_but_the_answer_was_lost_is_found_again_not_reposted(world):
    world.add("t_v3/001")
    world.on()
    world.script()
    m = world.meta  # Instagram published it, then the connection broke before the answer
    m["containers"]["c1"]["status"] = "PUBLISHED"
    s = world.state
    m["posts"].append({"id": "m1", "caption": m["containers"]["c1"]["caption"], "timestamp": s["items"]["t_v3/001"]["started_at"]})
    world.script(**m)
    assert len(world.meta["posts"]) == 1 and world.state["items"]["t_v3/001"]["media_id"] == "m1"


def test_an_outage_costs_nothing_a_refusal_gives_up_after_four(world):
    world.add("t_v3/001")
    world.on()
    down = {"url": "/media", "code": 503, "body": {}}
    for _ in range(6):
        world.script(script=[down])
    assert world.state["items"]["t_v3/001"]["refusals"] == 0
    bad = {"url": "/media", "code": 400, "body": {"error": {"code": 100, "message": "bad caption"}}}
    for _ in range(4):
        world.script(script=[bad])
    assert world.state["items"]["t_v3/001"]["state"] == "failed"
    world.laptop()
    p = world.ledger.post("t_v3/001", "instagram")
    assert p["state"] == "failed" and "bad caption" in p["last_error"]


def test_metas_dropped_upload_is_sent_again_after_40_minutes(world):
    world.add("t_v3/001")
    world.on()
    drop = {"url": "rupload", "code": 400, "body": {"debug_info": {"type": "ProcessingFailedError"}}}
    world.script(next_status="IN_PROGRESS", script=[drop])
    world.script(30)
    assert len(world.meta["containers"]) == 1
    world.script(20, next_status="FINISHED")
    for _ in range(3):
        world.script()
    assert len(world.meta["containers"]) == 2 and len(world.meta["posts"]) == 1


def test_a_dead_key_is_reported_and_stops_only_the_posting(world):
    world.add("t_v3/001")
    world.on()
    assert "sign-in ended" in world.script(ok=(2,), key="OTHER")
    world.laptop()
    h = world.ledger.health("cloud:t")
    assert not h["ok"] and "sign-in ended" in h["detail"]


def test_a_pulled_reel_is_taken_back_but_one_already_started_is_not(world):
    world.add("t_v3/001", "t_v3/002")
    world.on()
    world.script()  # starts 001
    for v in ("t_v3/001", "t_v3/002"):
        world.ledger.move_video(v, "ready", "held", "Avles pulled it")
    world.laptop()
    assert [q["id"] for q in json.loads(world.box.read("plan.json"))["queue"]] == ["t_v3/001"]
    assert world.ledger.post("t_v3/002", "instagram")["state"] == "cloud"  # not yet: a run may still hold the old queue
    world.script()
    world.script()
    world.laptop()
    assert world.ledger.post("t_v3/002", "instagram") is None and not (world.box.dir / "t_v3_002.mp4").exists()
    assert world.ledger.post("t_v3/001", "instagram")["state"] == "published"


def test_a_lost_state_file_stops_the_hand_over(world):
    world.add("t_v3/001")
    world.on()
    world.box.delete("state.json")
    world.laptop()
    assert "state.json is gone" in world.ledger.health("cloud:t")["detail"]
    world.script()  # and the script posts nothing without it
    assert world.meta["posts"] == []


def test_youtube_is_counted_in_the_cloud_for_windows_the_laptop_missed(world):
    world.add("t_v3/001")
    world.ledger.claim("t_v3/001", "youtube", "published", remote_id="yt1", publish_at=iso(cloud.now() - timedelta(hours=1)))
    world.on()
    world.script(25 * 60)
    world.script(50 * 60)
    world.laptop()
    got = {(r["platform"], r["age"]): json.loads(r["data"]) for r in world.ledger.q("SELECT * FROM metrics")}
    assert got[("youtube", "24h")]["views"] == 460 and ("youtube", "72h") not in got


def test_one_reel_that_cannot_be_counted_does_not_stop_the_rest(world):
    world.add("t_v3/001")
    world.ledger.claim("t_v3/001", "youtube", "published", remote_id="yt1", publish_at=iso(cloud.now()))
    world.on()
    for _ in range(3):
        world.script()
    world.script(25 * 60, script=[{"url": "/insights", "code": 400, "body": {"error": {"code": 100, "message": "gone"}}}])
    assert "gone" in world.state["items"]["t_v3/001"]["count_error"] and "24h" in world.state["youtube"]["yt1"]
    world.script()
    assert world.state["items"]["t_v3/001"]["metrics"]["24h"]["views"] == 900


def test_a_channel_can_use_another_channels_drive(world):
    world.conf["channels"]["host"] = {**cfg()["channels"]["t"], "yt_token": "yt_host.json", "folders": []}
    world.conf["channels"]["t"]["instagram"]["cloud_drive"] = "host"
    seen, box = [], world.deps.cloud
    world.deps.cloud = lambda token, name: seen.append((token.name, name)) or box(token, name)
    world.laptop_cloud_only()
    assert seen == [("drive_yt_host.json", "Test cloud posting")]


def test_drive_upload_is_one_multipart_request_and_the_name_is_only_set_once(monkeypatch, tmp_path):
    import requests
    sent = []

    class R:
        status_code, text = 200, ""
    monkeypatch.setattr(requests, "request", lambda method, url, **k: sent.append((method, url, k)) or R())
    f = cloud.Folder.__new__(cloud.Folder)
    f.id, f._h = "F1", lambda: {"Authorization": "Bearer x"}
    f.write("a.mp4", b"\x00\r\n--\xff", mime="video/mp4")
    f.write("plan.json", b"{}", "id9")
    edge = sent[0][2]["headers"]["Content-Type"].split("boundary=")[1].encode()
    head, body = sent[0][2]["data"].split(b"--" + edge)[1:3]
    assert json.loads(head.split(b"\r\n\r\n")[1]) == {"name": "a.mp4", "parents": ["F1"]}
    assert body.split(b"\r\n\r\n", 1)[1] == b"\x00\r\n--\xff\r\n" and sent[0][0] == "POST"
    assert sent[1][0] == "PATCH" and sent[1][1].endswith("/id9") and b"plan.json" not in sent[1][2]["data"]


def test_folder_is_made_with_the_real_http_json_signature(monkeypatch):
    # 24 Dec: Folder passed json= to http_json, whose argument is json_body, so the first real run failed
    from factory import cloud
    sent = []

    def http_json(method, url, *, params=None, headers=None, json_body=None, timeout=60, retries=4):
        sent.append((method, json_body))
        return {"files": []} if method == "GET" else {"id": "F1"}
    monkeypatch.setattr(cloud, "http_json", http_json)
    monkeypatch.setattr(cloud, "Channel", lambda f: type("G", (), {"access": lambda self: "t"})())
    assert cloud.Folder(Path("x.json"), "Emperors at War cloud posting").id == "F1"
    assert sent[-1] == ("POST", {"name": "Emperors at War cloud posting", "mimeType": "application/vnd.google-apps.folder"})


def test_a_new_folder_is_made_listed_and_emptied_through_the_real_http_code(monkeypatch):
    # Only the network is pretend, so a wrong argument anywhere between Folder and requests fails here.
    import inspect

    import requests
    real, calls = inspect.signature(requests.Session.request), []
    pages = {"": {"files": [{"id": "1", "name": "a.mp4", "size": "7"}], "nextPageToken": "p2"},
             "p2": {"files": [{"id": "2", "name": "state.json"}]}}

    class R:
        status_code, headers, text, url = 200, {}, "", ""

        def __init__(self, body):
            self.body, self.content = body, json.dumps(body).encode()

        def json(self):
            return self.body

    def request(method, url, **k):
        real.bind(None, method, url, **k)
        calls.append((method, url, k))
        assert k["headers"] == {"Authorization": "Bearer t"}
        if method == "POST":
            return R({"id": "F1"})
        if method == "DELETE":
            return R({})
        if url.endswith("/2"):
            return R({"items": {}})
        q = k["params"]["q"]
        return R(pages[k["params"].get("pageToken", "")] if q.startswith("'F1' in parents") else {"files": []})
    monkeypatch.setattr(requests, "request", request)
    monkeypatch.setattr(requests, "get", lambda url, **k: request("GET", url, **k))
    monkeypatch.setattr(requests, "delete", lambda url, **k: request("DELETE", url, **k))
    monkeypatch.setattr(cloud.Channel, "access", lambda self: "t")
    f = cloud.Folder(Path("x.json"), "Test cloud posting")
    assert f.id == "F1" and calls[-1][2]["json"]["name"] == "Test cloud posting"
    assert f.files() == {"a.mp4": {"id": "1", "size": 7}, "state.json": {"id": "2", "size": 0}}
    assert json.loads(f.read("2")) == {"items": {}}
    f.delete("1")
    assert calls[-1][:2] == ("DELETE", cloud.FILES + "/1")


def test_a_cut_off_recall_file_does_not_stop_the_hand_over(world):
    # 26 Dec: data/cloud_<channel>.json was written in place; a cut-off one stopped this channel's cloud stage every tick
    world.add("t_v3/001")
    (world.deps.data / "cloud_t.json").write_text('{"t_v3/0', encoding="utf-8")
    world.laptop_cloud_only()
    assert "JSONDecodeError" not in (world.ledger.health("cloud:t")["detail"] or "")
    assert json.loads((world.deps.data / "cloud_t.json").read_text(encoding="utf-8")) == {}


def with_song(world):
    world.conf["channels"]["t"]["instagram"]["songs"] = {"volume": 5, "reels": {"t_v3/001": "77"}}
    world.add("t_v3/001")
    world.on()


def test_a_reel_with_a_song_goes_by_link_and_the_link_is_closed_again(world):
    with_song(world)
    for _ in range(3):
        world.script()
    world.laptop()
    c = world.meta["containers"]["c1"]
    assert json.loads(c["audio_configuration"]) == {"audio_id": "77", "audio_volume": 5, "video_volume": 100}
    assert "id=t_v3_001.mp4" in c["video_url"] and "upload_type" not in c
    assert len(world.meta["posts"]) == 1 and world.meta["shared"] == {"t_v3_001.mp4": "private"}
    assert [e["detail"] for e in world.ledger.q("SELECT detail FROM events WHERE kind='instagram:song'")] == ["77"]


@pytest.mark.parametrize("trouble", ["refused", "error", "stuck"])
def test_a_song_that_fails_is_left_out_and_the_reel_still_posts_once(world, trouble):
    if trouble == "refused":
        world.script(script=[{"url": "/media", "code": 400, "body": {"error": {"code": 100, "message": "no such song"}}}])
    else:
        world.script(next_status="ERROR" if trouble == "error" else "IN_PROGRESS")
    with_song(world)
    world.script()
    world.script(next_status="FINISHED")
    for _ in range(4):
        world.script()
    sent = list(world.meta["containers"].values())
    assert len(world.meta["posts"]) == 1 and world.meta["shared"] == {"t_v3_001.mp4": "private"}
    assert "audio_configuration" not in sent[-1] and sent[-1]["upload_type"] == "resumable"
    assert world.state["items"]["t_v3/001"]["no_song"]
