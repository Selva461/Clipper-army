"""29 Nov research adds: feeling in hooks, 2 new templates, 6-second hold."""
from unittest import mock

from clipper import hooks, lessons

F = {"who": "IShowSpeed", "short": "Speed", "numbers": set(), "archive": False}


def test_feeling_scores_higher():
    a, why = hooks.score("Speed froze when the boat started moving", F, "ai")
    b, _ = hooks.score("Speed watched when the boat started moving", F, "ai")
    assert a > b and "+ names a feeling" in why


def test_new_templates_are_followed():
    T = hooks.hook_templates()
    assert hooks.follows_template("Speed said one line and chat lost it", T)
    assert hooks.follows_template("Speed got rescued by a dog on a jet ski", T)


def test_hold_6s_from_retention_curve():
    curve = [(i / 100, 1.0 - i / 200) for i in range(1, 101)]
    with mock.patch("clipper.publish_youtube.retention_curve", return_value=curve):
        h = lessons.hold_6s("v", {"averageViewDuration": 15, "averageViewPercentage": 50})  # 30 s video
    assert h == round(1.0 - 20 / 200, 3)  # 6 s of 30 s = 20 %
    assert lessons.score("youtube", {"hold_6s": 0.9, "views": 16}) > lessons.score("youtube", {"hold_6s": 0.5, "views": 16})


def test_hold_6s_none_without_analytics():
    assert lessons.hold_6s("v", {}) is None
