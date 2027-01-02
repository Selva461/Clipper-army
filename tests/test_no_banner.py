"""The red angle banner: off for new clips via "angle": false; the lint stays quiet about it."""
from clipper import lint


def test_lint_quiet_when_banner_off():
    _, warns = lint.check({"angle_off": True, "files": {}}, "youtube")
    assert not any("angle" in w for w in warns)
