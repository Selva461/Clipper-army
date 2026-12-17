"""`today`: one click, catch-up after the laptop was off, staggered slots, weekly reviews, pitch plan."""
import json
from datetime import date, datetime
from unittest import mock

from clipper import accounts, schedule

C = {**schedule.DEFAULT}
ACC = {"id": "ig_kai", "platform": "instagram", "lane": "kai"}


def test_slots_are_staggered_per_lane():
    s0 = schedule.slots_for(ACC, 0, C, date(2026, 11, 29))
    s2 = schedule.slots_for(ACC, 2, C, date(2026, 11, 29))
    assert [f"{s:%H:%M}" for s in s0] == ["05:30", "08:00"]
    assert [f"{s:%H:%M}" for s in s2] == ["05:42", "08:12"]
    own = schedule.slots_for({**ACC, "slots": ["07:00"]}, 5, C, date(2026, 11, 29))
    assert [f"{s:%H:%M}" for s in own] == ["07:00"]


def test_catch_up_one_post_per_run():
    late = datetime(2026, 11, 29, 14, 0)  # laptop opened at 2 PM: both slots missed
    assert schedule.due_posts(ACC, 0, C, late, posted_today=0) == 1  # spread, not dumped
    assert schedule.due_posts(ACC, 0, C, late, posted_today=1) == 1
    assert schedule.due_posts(ACC, 0, C, late, posted_today=2) == 0
    assert schedule.due_posts(ACC, 0, C, datetime(2026, 11, 29, 5, 0), 0) == 0  # before the first slot
    assert schedule.due_posts(ACC, 0, {**C, "late_posts": "hold"}, late, 0) == 0  # hold: wait for tomorrow
    assert schedule.due_posts(ACC, 0, {**C, "max_posts_per_run": 3}, late, 0) == 2


def test_weekly_catch_up():
    sun, mon, tue = date(2026, 11, 29), date(2026, 11, 30), date(2026, 12, 1)
    assert schedule.weekly_due(None, sun, ["Sun"], 7)
    assert not schedule.weekly_due("2026-11-29", sun, ["Sun"], 7)  # once a day only
    assert not schedule.weekly_due("2026-11-29", tue, ["Sun"], 7)
    assert schedule.weekly_due("2026-11-22", mon, ["Sun"], 7)  # laptop was off on Sunday -> Monday
    assert schedule.weekly_due("2026-11-26", mon, ["Mon", "Thu"], 4)


def test_pitch_plan_steps():
    c = {**C, "pitch": {"streamer": "somebody", "start": "2026-11-29", "free_days": 21}}
    assert "Pick ONE" in schedule.pitch_today(c, date(2026, 11, 29))
    assert "Send the pitch" in schedule.pitch_today(c, date(2026, 12, 17))
    assert schedule.pitch_today(c, date(2026, 12, 25)) is None
    assert schedule.pitch_today(C, date(2026, 11, 29)) is None


def test_task_xml_catches_up():
    x = schedule.task_xml(schedule.ROOT / "run_today.bat", datetime(2026, 11, 28))
    assert "<StartWhenAvailable>true</StartWhenAvailable>" in x and "PT30M" in x and "<LogonTrigger>" in x
    assert "<WakeToRun>false</WakeToRun>" in x and "<DisallowStartIfOnBatteries>false" in x


def test_today_makes_once_then_posts_due(tmp_path, monkeypatch):
    monkeypatch.setattr(schedule, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(schedule, "CONFIG_DIR", tmp_path)
    (tmp_path / "schedule.json").write_text('{"instagram_window": null}')  # any hour: this test pins catch-up
    cfgdir = tmp_path / "acc"
    cfgdir.mkdir()
    (cfgdir / "accounts.json").write_text(json.dumps({
        "lanes": {"speed": {"streamers": ["ishowspeed"]}, "kai": {"streamers": ["kaicenat"]}},
        "accounts": [{"id": "ig_speed", "platform": "instagram", "lane": "speed"},
                     {"id": "ig_kai", "platform": "instagram", "lane": "kai"},
                     {"id": "yt_speed", "platform": "youtube", "lane": "speed"}]}))
    monkeypatch.setattr(accounts, "CONFIG_DIR", cfgdir)
    made, posted = [], []
    with mock.patch("clipper.daily.run_daily", side_effect=lambda **k: made.append(k) or []), \
         mock.patch("clipper.autopost._run_account", side_effect=lambda a, *x: posted.append(a["id"])), \
         mock.patch("clipper.lessons.run"), mock.patch("clipper.campaigns.run_report"), \
         mock.patch.object(schedule, "pending_submits", return_value=[]), \
         mock.patch("clipper.ahead.youtube", return_value=[]) as ahead_yt, mock.patch("clipper.ahead.promote"), \
         mock.patch("clipper.ahead.last_post", return_value=None):
        did = schedule.today(now=datetime(2026, 11, 29, 6, 10))  # a Sunday, after the first slots
        assert [m["day"] for m in made] == ["2026-11-29-speed", "2026-11-29-kai"]
        assert made[0]["streamers_only"] == ["ishowspeed"] and made[0]["clips"] == 2
        assert sorted(posted) == ["ig_kai", "ig_speed"]  # YouTube: uploaded ahead, YouTube publishes at the slot
        assert ahead_yt.call_args[0][0] is True
        assert "lessons" in did["weekly"]
        made.clear()
        schedule.today(now=datetime(2026, 11, 29, 6, 40))
        assert made == []  # made once a day
        assert json.loads((tmp_path / "state.json").read_text())["lessons"] == "2026-11-29"


def test_timetable_lists_every_account(tmp_path, monkeypatch):
    monkeypatch.setattr(accounts, "CONFIG_DIR", tmp_path)
    ex = json.loads((schedule.ROOT / "config" / "accounts.example.json").read_text())
    (tmp_path / "accounts.json").write_text(json.dumps(ex))
    t = schedule.table(C)
    for a in ex["accounts"]:
        assert a["id"] in t
    assert "Pitch plan" in t and "04:30-09:30" in t
