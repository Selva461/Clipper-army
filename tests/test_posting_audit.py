"""1 Dec audit: Instagram posts on its own while the panel is open, casing without AI, no 'most-clipped' line."""
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import mock

from clipper import app, hooks, overlays, schedule


def test_tidy_case_fixes_shouting_keeps_names_and_acronyms():
    t = hooks.tidy_case
    assert t("Jynxzi: UHHH WHAT ????") == "Jynxzi: Uhhh what?"
    assert t("LosPollosTV loses IT!") == "LosPollosTV loses it!"
    assert t("Agent00: W STREAMER") == "Agent00: W streamer"
    assert t("kai froze in GTA 6", ["Kai Cenat"]) == "Kai froze in GTA 6"
    assert t("Lacy: No way NICKEH30 did this") == "Lacy: No way NICKEH30 did this"
    assert t("Lacy: 1 of 1 Ashtan Genty") == "Lacy: 1 of 1 Ashtan Genty"


def test_options_are_tidied():
    m = {"streamer": "Jynxzi", "crowd_titles": ["UHHH WHAT ????"], "type": "reaction"}
    for o in hooks.options(m, use_llm=False):
        assert "????" not in o["text"] and "UHHH" not in o["text"]


def test_no_most_clipped_angle():
    a = overlays.auto_angle({"source_kind": "archive", "streamer": "Kai Cenat", "source_date": "2026-07-15",
                             "fame": {"views": 1_319_639, "clips": 9, "comment_likes": 99}})
    assert a == "Classic Kai moment from 2026"
    assert overlays.auto_angle({"fame": {"most_replayed": 0.9}}) is None
    assert overlays.auto_angle({"fame": {"outlier_score": 7}}) == "This moment is blowing up right now"


def _due(now, last=None, published=(), ready=True, lint=(), cfg=None):
    acc = {"id": "instagram", "platform": "instagram"}
    row = {"folder": "x", "platform": "instagram"}
    c = {**schedule.DEFAULT, **(cfg or {})}
    with mock.patch.object(schedule, "cfg", return_value=c), \
         mock.patch("clipper.accounts.for_platform", return_value=[acc]), \
         mock.patch("clipper.accounts.can_post", return_value=(True, "")), \
         mock.patch("clipper.ahead.last_post", return_value=last), \
         mock.patch("clipper.ahead._mine", return_value=list(published)), \
         mock.patch("clipper.autopost.configured", return_value=True), \
         mock.patch("clipper.autopost.ready", return_value=[(None, [], row)] if ready else []), \
         mock.patch("clipper.autopost._lint_errors", return_value=list(lint)):
        return schedule.instagram_due(now)


def test_instagram_due_rules():
    night = datetime(2026, 12, 1, 0, 30)
    assert _due(night)                                              # inside 23:00-01:00, clip ready
    assert not _due(datetime(2026, 12, 1, 14, 0))                   # outside the window
    assert not _due(night, last=night - timedelta(minutes=10))      # 30 min gap not passed
    assert _due(night, last=night - timedelta(minutes=40))
    assert not _due(night, published=[night - timedelta(minutes=40 + i) for i in range(5)])  # 5 tonight already
    assert not _due(night, ready=False)                             # nothing approved
    assert not _due(night, lint=["QA failed"])                      # only blocked clips
    assert not _due(night, cfg={"panel_autopost": False})


def test_instagram_clock_starts_one_post():
    lane = SimpleNamespace(current=None, pending=[], start=mock.Mock())
    with mock.patch.object(app, "JOB", SimpleNamespace(post=lane, note=mock.Mock())), \
         mock.patch("clipper.schedule.instagram_due", return_value=True):
        app.instagram_clock(every_s=0, rest_s=600, rounds=3)
    lane.start.assert_called_once_with("Instagram slot", ["autopost", "--yes", "--platform", "instagram"])


def test_caption_rerender_has_its_own_lane():
    """1 Dec: a caption edit waited behind a 30-min clip-making run. Re-renders now run in the edit lane."""
    import inspect
    assert app.JOB.edit is not app.JOB.make and app.JOB.edit is not app.JOB.post
    src = inspect.getsource(app.Handler.do_POST)
    assert 'JOB.edit.start(f"re-render' in src and 'JOB.make.start(f"re-render' not in src


def test_clock_schedules_youtube_when_instagram_not_due():
    lane = SimpleNamespace(current=None, pending=[], start=mock.Mock())
    with mock.patch.object(app, "JOB", SimpleNamespace(post=lane, note=mock.Mock())), \
         mock.patch("clipper.schedule.instagram_due", return_value=False), \
         mock.patch("clipper.schedule.youtube_due", return_value=True):
        app.instagram_clock(every_s=0, rounds=3)
    lane.start.assert_called_once_with("schedule YouTube", ["ahead", "--yes"])


def test_youtube_due_rules():
    row = {"folder": "x", "platform": "youtube"}
    base = {**schedule.DEFAULT}
    def due(items, paused=None, lint=(), c=base):
        with mock.patch.object(schedule, "cfg", return_value=c), \
             mock.patch("clipper.ahead.plan", return_value=items), \
             mock.patch("clipper.autopost.configured", return_value=True), \
             mock.patch("clipper.autopost._lint_errors", return_value=list(lint)), \
             mock.patch("clipper.publish_youtube.paused", return_value=paused):
            return schedule.youtube_due()
    assert due([{"row": row}])
    assert not due([])                                   # nothing approved or no free slot
    assert not due([{"row": row}], paused={"msg": "x"})  # daily upload limit hit
    assert not due([{"row": row}], lint=["QA failed"])
    assert not due([{"row": row}], c={**base, "schedule_ahead": False})
