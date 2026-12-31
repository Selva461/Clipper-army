"""Dashboard readers: each account's posted / scheduled / stock / failed in plain words, and the overview."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
import read  # noqa: E402

NOW = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc)


def _meta(folder: Path, secs: float, **m):
    folder.mkdir(parents=True)
    (folder / "meta.json").write_text(json.dumps({"status": "ready", "title": folder.name, **m}), encoding="utf-8")
    (folder / "final.mp4").write_text(str(secs))


def _setup(tmp_path, monkeypatch, ch="story"):
    monkeypatch.setattr(read.post, "AB", {})  # dashboard logic tests run outside the 17-24 Dec A/B test arms
    monkeypatch.setattr(read.post, "WORK", tmp_path)
    monkeypatch.setattr(read.post, "DIRS", {ch: tmp_path / "stories"})
    monkeypatch.setattr(read, "_real_dur", lambda p: float(Path(p).read_text()))
    yt = lambda vid, at: {"youtube": {"id": vid, "url": f"https://youtu.be/{vid}", "publish_at": at}}
    _meta(tmp_path / "stories/001", 80, status="posted", **yt("old", "2026-12-15T08:00:00Z"))
    _meta(tmp_path / "stories/002", 80, status="posted", **yt("soon", "2026-12-17T12:00:00Z"))
    _meta(tmp_path / "stories/003", 80, status="posted", **yt("gone", "2026-12-15T09:00:00Z"))
    _meta(tmp_path / "stories/004", 80, status="held")
    (tmp_path / "stories/004/report.txt").write_text("FIX: the twist is given away in the title\nmore", encoding="utf-8")
    _meta(tmp_path / "stories/005", 80)  # ready: stock
    _meta(tmp_path / "stories/006", 45)  # too short: post.queue never posts it, so not stock
    _meta(tmp_path / "stories_series/001/part1", 70, kind="part")  # parts are never posted: not stock
    _meta(tmp_path / "stories_series/001/long", 260, kind="long")  # stock
    live = {"error": None, "paused": None, "videos": {
        "old": {"privacy": "public", "upload": "processed", "rejected": None, "publish_at": None, "views": 12, "likes": 1},
        "soon": {"privacy": "private", "upload": "uploaded", "rejected": None,
                 "publish_at": "2026-12-17T12:00:00Z", "views": 0, "likes": 0}}}
    return read.local(ch), live


def test_youtube_tab_sorts_every_video(tmp_path, monkeypatch):
    loc, live = _setup(tmp_path, monkeypatch)
    t = read.tab("story", "youtube", loc, live, autopost=True, now=NOW)
    assert [r["title"] for r in t["posted"]] == ["001"] and t["posted"][0]["views"] == 12
    assert [r["title"] for r in t["scheduled"]] == ["002"]
    assert t["stock"] == {"count": 2, "per_day": 2, "days": 1.0}  # post_daily.bat posts 2 a day, not post.run's 4
    whys = {f["what"]: f["why"] for f in t["failed"]}
    assert "doesn't have this video any more" in whys["003"]  # asked YouTube, it was not there
    assert whys["004"].endswith("FIX: the twist is given away in the title")
    assert t["color"] == "amber" and "Running low" in t["headline"] and t["todo"] == []


def test_nothing_posts_by_itself_is_red_and_asks_avles(tmp_path, monkeypatch):
    loc, live = _setup(tmp_path, monkeypatch)
    live["videos"]["soon"]["publish_at"] = "2026-12-16T12:00:00Z"
    live["videos"]["soon"]["privacy"] = "public"
    t = read.tab("story", "youtube", loc, live, autopost=False, now=NOW)
    assert t["color"] == "red" and t["headline"].startswith("Nothing is posting")
    assert t["stock"]["days"] is None  # no posting rate to count days with
    assert "start posting Plot Twist Daily" in t["todo"][0]


def test_expired_signin_is_the_first_thing_to_do(tmp_path, monkeypatch):
    loc, _ = _setup(tmp_path, monkeypatch)
    t = read.tab("story", "youtube", loc, {"videos": {}, "error": "HTTP 400 invalid_grant: Token has been expired"},
                 autopost=True, now=NOW)
    assert t["color"] == "red" and "expired" in t["headline"]
    assert "press the button" in t["todo"][0] and "terminal" not in t["todo"][0]  # one click, no commands (23 Dec)
    o = read.overview([t], NOW)
    assert "press the button" in o["next"]


def test_zero_views_everywhere_and_new_account_tab(tmp_path, monkeypatch):
    loc, live = _setup(tmp_path, monkeypatch, ch="brand_new")
    for i in range(3):
        live["videos"][f"z{i}"] = {"privacy": "public", "upload": "processed", "rejected": None,
                                   "publish_at": f"2026-12-14T0{i}:00:00Z", "views": 0, "likes": 0}
        loc["videos"].append({"folder": f"z{i}", "title": f"z{i}", "kind": "single", "status": "posted",
                              "yt": {"id": f"z{i}", "url": None, "publish_at": None}, "ig": None, "why": None})
    live["videos"]["old"]["views"] = 0
    t = read.tab("brand_new", "youtube", loc, live, autopost=True, now=NOW)
    assert t["name"] == "Brand New YouTube"  # an account added to post.DIRS gets a tab with no code change
    assert t["headline"].startswith("Nobody is seeing these videos. 4 have been public")
    o = read.overview([t], NOW)
    assert o["winner"].startswith("Too early to tell") and "0 views" in o["next"]
    assert o["perday"]["Brand New YouTube"][o["days"].index("Mon 14")] == 3


def test_instagram_tab_reports_reels_that_never_went_up(tmp_path, monkeypatch):
    loc, live = _setup(tmp_path, monkeypatch, ch="chatclipit")
    assert read.platforms("chatclipit") == (["youtube", "instagram"] if read.post.IG_ON else ["youtube"])
    t = read.tab("chatclipit", "instagram", loc, live, autopost=False, now=NOW)
    assert t["name"] == "ChatClipIt Instagram" and t["stock"]["count"] == 1  # long videos never go to Instagram
    assert sum("never on Instagram" in f["why"] for f in t["failed"]) == 3


# --- 17 Dec upgrade: one main screen with the queue, previews, veto (pull / edit) and the A/B test ---
import act  # noqa: E402
import server  # noqa: E402


def test_autopost_reads_channels_from_the_daily_bat(tmp_path, monkeypatch):
    bat = tmp_path / "post_daily.bat"
    bat.write_text("for %%c in (story story_b chatclipit) do ..\\.venv\\Scripts\\python.exe post.py run %%c 2\n")
    out = f"TaskName: \\Clipper v2 daily post\nNext Run Time: 18-12-2026 09:00:00 AM\nTask To Run: {bat} \n"
    monkeypatch.setattr(read.subprocess, "run", lambda *a, **k: type("P", (), {"stdout": out})())
    got = read.schedule_info()
    assert got["channels"] == {"story", "story_b", "chatclipit"}
    assert got["next_run"] == datetime(2026, 12, 18, 9, 0).astimezone().isoformat()


def test_queue_shows_preview_slots_and_lint(tmp_path, monkeypatch):
    loc, live = _setup(tmp_path, monkeypatch)
    (tmp_path / "stories/005/card.png").write_text("png")
    m = json.loads((tmp_path / "stories/005/meta.json").read_text())
    (tmp_path / "stories/005/meta.json").write_text(json.dumps(dict(m, title="X" * 101, description="d")))
    loc = read.local("story")
    q = read.queue_rows("story", loc, next_run=datetime(2026, 12, 18, 3, 30, tzinfo=timezone.utc))
    assert [r["folder"] for r in q] == ["stories/005", "stories_series/001/long"]
    assert q[0]["video"] == "stories/005/final.mp4" and q[0]["poster"] == "stories/005/card.png"
    assert q[0]["slot"] == "2026-12-18T04:00:00+00:00" and q[1]["slot"] == "2026-12-18T07:00:00+00:00"
    assert any("Over 100 characters" in w for w in q[0]["lint"])


def test_pull_takes_it_out_of_the_queue_and_undo_puts_it_back(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(act, "LOG", tmp_path / "review_log.jsonl")
    assert len(read.local("story")["stock"]) == 2
    msg = act.pull("stories/005", "Boring hook")
    assert msg.startswith("Pulled") and len(read.local("story")["stock"]) == 1
    assert "Boring hook" in (tmp_path / "review_log.jsonl").read_text()
    assert [r["folder"] for r in read.local("story")["pulled"]] == ["stories/005"]
    act.restore("stories/005")
    assert len(read.local("story")["stock"]) == 2


def test_pull_refuses_public_and_outside_paths(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    import pytest
    with pytest.raises(ValueError):
        act.pull("../../etc", "x")
    with pytest.raises(ValueError):
        act.pull("stories/001", "x")  # posted already: too late to pull


def test_pull_of_scheduled_youtube_video_unschedules_it(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(act, "LOG", tmp_path / "review_log.jsonl")
    monkeypatch.setattr(act, "now", lambda: NOW)
    seen = []
    monkeypatch.setattr(act, "set_publish", lambda ch, vid, at: seen.append((ch, vid, at)))
    act.pull("stories/002", "Bad title")  # scheduled for 12:00 today, not public yet
    assert seen == [("story", "soon", None)]
    act.restore("stories/002")
    assert seen[1][:2] == ("story", "soon") and seen[1][2] > NOW


def test_edit_title_saves_and_asks_for_a_redraw(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    f = tmp_path / "stories/005/meta.json"
    f.write_text(json.dumps({"status": "ready", "title": "Old title", "description": "Old title\n\n#shorts"}))
    msg = act.edit("stories/005", "  New title  ")
    m = json.loads(f.read_text())
    assert m["title"] == "New title" and m["description"] == "New title\n\n#shorts" and m["redraw"] == "needed"
    assert "redraw" in msg.lower()
    import pytest
    with pytest.raises(ValueError):
        act.edit("stories/005", "x" * 101)


def test_card_end_time_from_subs_or_chat_frames(tmp_path):
    (tmp_path / "subs.ass").write_text("[Events]\nDialogue: 1,0:00:03.80,0:00:04.00,Cap,,0,0,0,,hi\n")
    assert act.card_until(tmp_path) == (520, 3.9)
    (tmp_path / "frames.txt").write_text("file 'f_title.png'\nduration 4.467\nfile 'f000.png'\n")
    assert act.card_until(tmp_path) == (700, 4.467)


def test_server_needs_token_and_serves_only_work_media(tmp_path, monkeypatch):
    monkeypatch.setattr(read.post, "WORK", tmp_path)
    (tmp_path / "a").mkdir()
    (tmp_path / "a/final.mp4").write_text("v")
    (tmp_path / "a/meta.json").write_text("{}")
    assert server.media_path("a/final.mp4") == (tmp_path / "a/final.mp4").resolve()
    for bad in ("../secret.mp4", "a/meta.json", "C:/Windows/win.ini", ""):
        assert server.media_path(bad) is None
    assert server.authed({"X-Token": server.TOKEN}) and not server.authed({}) and not server.authed({"X-Token": "no"})


def test_ab_test_block(tmp_path, monkeypatch):
    monkeypatch.setattr(read.post, "AB_GO", tmp_path / "missing")
    at = "2026-12-18T04:00:00+00:00"
    tabs = [{"channel": "story", "platform": "youtube", "posted": [
                {"views": 10, "kept": 25.0, "at": at, "kind": "v3"},
                {"views": 99, "kept": 90.0, "at": at, "kind": "long"},  # not the test format: not counted
                {"views": 99, "kept": 90.0, "at": at, "kind": "single"}]},
            {"channel": "story_b", "platform": "youtube", "posted": [
                {"views": 4, "kept": None, "at": at, "kind": "single"}, {"views": 50, "kept": None, "at": at, "kind": "long"}]}]
    ab = read.ab_test(tabs, NOW)
    assert ab["approved"] is False and ab["days_left"] == 7
    assert ab["arms"][0]["posts"] == 1 and ab["arms"][1]["posts"] == 1 and ab["arms"][1]["views"] == 4
    assert ab["arms"][0]["kept"] == 25.0 and ab["arms"][0]["kill"] is True
    assert ab["arms"][1]["kept"] is None and ab["arms"][1]["kill"] is None


def test_sample_shows_in_queue_and_ok_starts_the_test_arm(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(read.post, "AB", {"story": "test"})
    monkeypatch.setattr(read.post, "AB_GO", tmp_path / "ab_ok")
    _meta(tmp_path / "stories_v3/001", 170, kind="v3", status="sample")
    q = read.queue_rows("story", read.local("story"), next_run=NOW)
    assert q[0]["sample"] and q[0]["slot"] is None and "OK" in q[0]["when"]
    act.ok_sample("stories_v3/001")
    assert (tmp_path / "ab_ok").exists()
    q = read.queue_rows("story", read.local("story"), next_run=NOW)
    assert not q[0]["sample"] and q[0]["slot"] == "2026-12-17T09:30:00+00:00"


def test_unschedule_keeps_other_status_fields(monkeypatch):
    from clipper import common, publish_youtube as yt
    calls = []
    monkeypatch.setattr(yt, "_access", lambda: "t")
    monkeypatch.setattr(read.post, "use", lambda ch: None)

    def http(method, url, **kw):
        calls.append((method, kw))
        return {"items": [{"status": {"privacyStatus": "private", "publishAt": "2026-12-18T04:00:00Z",
                                      "containsSyntheticMedia": True, "uploadStatus": "processed"}}]}
    monkeypatch.setattr(common, "http_json", http)
    act.set_publish("story", "abc", None)
    sent = calls[1][1]["json_body"]["status"]
    assert sent == {"privacyStatus": "private", "containsSyntheticMedia": True}


def test_edit_swaps_hyphens_the_card_font_lacks(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    act.edit("stories/005", "A 9\u2011Hour Shift")
    assert json.loads((tmp_path / "stories/005/meta.json").read_text())["title"] == "A 9-Hour Shift"


def test_pipeline_shows_each_platform_from_the_ledger(tmp_path):
    from factory.ledger import Ledger
    l = Ledger(tmp_path / "l.db")
    with l.tx():
        l.add_video(id="stories_v3/005", channel="story", folder="f", title="Rabbit", state="ready", seconds=156)
        l.claim("stories_v3/005", "youtube", "scheduled", url="https://youtu.be/x", publish_at="2099-01-01T00:00:00Z")
        l.set_health("fb:story", False, "no pages_manage_posts")
    rows = {c["channel"]: c for c in read.pipeline(tmp_path / "l.db")}["story"]["rows"]
    cells = rows[0]["cells"]
    assert cells["youtube"]["status"] == "scheduled" and cells["instagram"]["status"] == "queued"
    with l.tx():
        l.claim("stories_v3/005", "instagram", "cloud")
    cell = {c["channel"]: c for c in read.pipeline(tmp_path / "l.db")}["story"]["rows"][0]["cells"]["instagram"]
    assert cell["status"] == "scheduled" and cell["text"].startswith("Waiting in the cloud")
    assert cells["facebook"]["status"] == "blocked" and "pages_manage_posts" in cells["facebook"]["text"]


def test_wrong_channel_signin_shows_the_sign_in_button(tmp_path, monkeypatch):
    loc, _ = _setup(tmp_path, monkeypatch)
    t = read.tab("story", "youtube", loc, {"videos": {}, "error": "wrong channel: signed in as Plot Twist Daily"},
                 autopost=True, now=NOW)
    assert t["color"] == "red" and "another channel's Google account" in t["headline"]
    assert "press the button" in t["todo"][0]


def test_sign_in_with_an_end_date_asks_for_the_last_permanent_sign_in(tmp_path, monkeypatch):
    loc, _ = _setup(tmp_path, monkeypatch)
    t = read.tab("story", "youtube", loc, {"videos": {}, "error": None, "permanent": True}, autopost=True, now=NOW)
    assert t["permanent"] is True
    t = read.tab("story", "youtube", loc, {"videos": {}, "error": None, "permanent": False}, autopost=True, now=NOW)
    assert t["permanent"] is False


def test_dashboard_refuses_other_host_names_and_bad_ranges():
    # 26 Dec: DNS rebinding (another site's name pointed at 127.0.0.1) could read the page and its button token
    assert server.local_host({"Host": "127.0.0.1:8765"}, 8765) and server.local_host({"Host": "localhost:8765"}, 8765)
    for bad in ("evil.example:8765", "127.0.0.1.evil.example:8765", "", "localhost:9999"):
        assert not server.local_host({"Host": bad}, 8765)
    assert server.byte_range(None, 100) == (0, 99)
    assert server.byte_range("bytes=10-", 100) == (10, 99)
    assert server.byte_range("bytes=10-500", 100) == (10, 99)
    assert server.byte_range("bytes=-20", 100) == (80, 99)
    for bad in ("bytes=abc-", "bytes=200-", "bytes=50-10", "items=0-1", "bytes=0-1,5-6"):
        assert server.byte_range(bad, 100) is None
