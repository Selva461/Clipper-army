"""Tests for the dashboard's Make videos page (dashboard/make_page.py) and its installer. No graphics card, no factory:
make_all.py and the factory are replaced by small stand-ins here. Run from v2:  python -m pytest -q tests/test_make_page.py"""
import importlib
import json
import sys
import time
from pathlib import Path

import pytest

V2_REAL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2_REAL / "dashboard"))


@pytest.fixture
def mp(tmp_path, monkeypatch):
    """make_page pointed at an empty v2 folder with three battles and two batches."""
    monkeypatch.setenv("MAKE_PAGE_V2", str(tmp_path))
    cine = tmp_path / "cine"
    (cine / "battles").mkdir(parents=True)
    (cine / "queues").mkdir()
    (cine / "episodes").mkdir()
    for b, t in (("tarain1", "One Soldier Carried a Sultan"), ("panipat", "One Arrow"), ("zama", "")):
        (cine / "battles" / f"{b}.txt").write_text(f"# Opening\n## Short: x | hook | {t}\n" if t else "# Opening\n", encoding="utf-8")
    (cine / "queues" / "india.txt").write_text("# India: 2 Shorts, one per battle (25 Dec 2026)\ntarain1\npanipat  # the arrow\n", encoding="utf-8")
    (cine / "queues" / "all.txt").write_text("# All of them\nqueues/india.txt\nzama\n", encoding="utf-8")
    (cine / "queue.txt").write_text("# PAUSED on 24 Dec: only Alesia. More here.\nzama:zama_chain\n", encoding="utf-8")
    import make_page
    m = importlib.reload(make_page)
    yield m


def test_batches_expand_nested_files_and_read_their_labels(mp):
    got = {b["id"]: b for b in mp.batches()}
    assert got["queues/india.txt"] == {"id": "queues/india.txt", "label": "India: 2 Shorts, one per battle", "count": 2}
    assert got["queues/all.txt"]["count"] == 3
    assert got["queue.txt"]["label"] == "Usual order (queue.txt): PAUSED on 24 Dec: only Alesia"
    assert mp.words_of(mp.CINE / "queues" / "all.txt") == ["tarain1", "panipat", "zama"]


def test_start_refuses_unknown_battles_empty_batches_and_outside_files(mp):
    (mp.CINE / "queues" / "bad.txt").write_text("tarain1\nnosuch\n", encoding="utf-8")
    (mp.CINE / "queues" / "empty.txt").write_text("# nothing\n", encoding="utf-8")
    with pytest.raises(ValueError, match="nosuch"):
        mp.start("queues/bad.txt")
    with pytest.raises(ValueError, match="empty"):          # make_all.py with no names would draw every battle
        mp.start("queues/empty.txt")
    with pytest.raises(ValueError, match="not found"):
        mp.start("../../etc/passwd")
    assert not mp.RUN.exists()


def test_start_runs_make_all_with_the_batch_names_then_stop_ends_it(mp, monkeypatch):
    (mp.CINE / "make_all.py").write_text(
        "import sys, time\nprint('making ' + sys.argv[1] + ' - progress in nowhere.log', flush=True)\n"
        "print('args', ' '.join(sys.argv[1:]), flush=True)\ntime.sleep(30)\n", encoding="utf-8")
    monkeypatch.setenv("CINE_PYTHON", sys.executable)
    assert "Started 2" in mp.start("queues/india.txt")
    for _ in range(50):
        if "args" in mp.RUN_LOG.read_text(encoding="utf-8"):
            break
        time.sleep(0.1)
    assert "args tarain1 panipat" in mp.RUN_LOG.read_text(encoding="utf-8")
    assert mp.running() == (True, True)
    assert "already being made" in mp.start("queues/india.txt")
    assert "Stopped" in mp.stop()
    assert mp.running()[0] is False
    assert "Nothing is being made" in mp.stop()


def _hand_run(mp, names):
    return dict(pid=1, names=names, batch="queues/india.txt", started=time.time() - 60, mine=False)


def test_progress_reads_the_step_frames_speed_and_time_left_from_the_logs_and_files(mp):
    mp.OUT.mkdir(parents=True)
    run = _hand_run(mp, ["tarain1", "panipat"])
    (mp.OUT / "tarain1.log").write_text("scene 0 done, 900/900 frames, 6.0 a second\nready: x 70 s 40 MB\n", encoding="utf-8")
    import os
    os.utime(mp.OUT / "tarain1.log", (time.time() - 30, time.time() - 30))         # finished half a minute ago
    log = mp.OUT / "panipat.log"
    log.write_text("", encoding="utf-8")
    (mp.BUILD / "voice").mkdir(parents=True)
    (mp.BUILD / "voice" / "a1.wav").write_bytes(b"")
    cur, index, step = mp.progress(run)
    assert (index, step, cur["what"]) == (1, "voice", "panipat")                    # a new voice line, no scene yet
    old = time.time() - 120
    os.utime(mp.BUILD / "voice" / "a1.wav", (old, old))
    part = mp.BUILD / "panipat" / "panipat_x" / "scene_01.part"
    part.parent.mkdir(parents=True)
    part.write_bytes(b"x")
    log.write_text("scene 0 done, 600/1200 frames, 6.0 a second\n", encoding="utf-8")
    cur, index, step = mp.progress(run)
    assert (step, cur["short"], cur["title"], cur["frames_total"], cur["scene"]) == ("draw", "panipat_x", "One Arrow", 1200, 2)
    assert 600 <= cur["frames_done"] < 1200 and cur["eta_s"] <= 100
    part.unlink()
    (mp.BUILD / "film_panipat_x.wav").write_bytes(b"")
    log.write_text("scene 1 done, 1200/1200 frames, 6.0 a second\n", encoding="utf-8")
    assert mp.progress(run)[2] == "sound"
    (mp.BUILD / "film_panipat_x.wav").unlink()
    log.write_text(log.read_text() + "ready: x 70 s 40 MB\n", encoding="utf-8")
    assert mp.progress(run)[2] == "check"


@pytest.mark.skipif(sys.platform == "win32", reason="on Windows a run started by hand is found through its mutex and PowerShell")
def test_a_run_started_by_hand_is_found_shown_and_can_be_stopped(mp):
    import subprocess
    (mp.CINE / "make_all.py").write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    p = subprocess.Popen([sys.executable, "make_all.py", "queues/india.txt"], cwd=mp.CINE)
    try:
        time.sleep(0.5)
        r = mp.live_run()
        assert r and (r["pid"], r["names"], r["batch"], r["mine"]) == (p.pid, ["tarain1", "panipat"], "queues/india.txt", False)
        assert mp.state()["by_hand"] is True
        assert "already being made" in mp.start("queues/india.txt")                # never a second run beside it
        assert "Stopped" in mp.stop()
        assert p.wait(5) is not None and mp.live_run() is None
    finally:
        p.kill()


def _finished(mp, name="film_tarain1_x"):
    d = mp.OUT / "emperors" / name
    d.mkdir(parents=True)
    (d / "final.mp4").write_bytes(b"\0" * 1000)
    (d / "meta.json").write_text(json.dumps({"title": "One Soldier", "seconds": 71.2}), encoding="utf-8")
    (d / "check.json").write_text(json.dumps({"recipe": "r", "seconds": 71.2, "mb": 40.0, "problems": ["peak -0.5 dBFS"]}), encoding="utf-8")
    return d


def test_finished_lists_each_video_with_its_check(mp):
    _finished(mp)
    (mp.OUT / "emperors" / "film_half").mkdir()
    (mp.OUT / "emperors" / "film_half" / "final.mp4").write_bytes(b"")   # no meta.json yet: still being made
    [v] = mp.finished()
    assert (v["id"], v["title"], v["seconds"], v["problems"], v["sent"]) == ("emperors/film_tarain1_x", "One Soldier", 71.2, ["peak -0.5 dBFS"], None)
    assert v["video"].startswith("/make/media?p=emperors/film_tarain1_x/final.mp4")


def test_ok_copies_as_held_with_meta_last_then_imports_and_oks(mp, monkeypatch):
    src = _finished(mp)
    calls = []

    def factory(*args, timeout=0):
        calls.append(args)
        if args[0] == "tick":         # what the factory sees when it imports: meta.json says held
            assert json.loads((mp.WORK / "emperors" / "film_tarain1_x" / "meta.json").read_text(encoding="utf-8"))["status"] == "held"
        return type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})()
    monkeypatch.setattr(mp, "_factory", factory)
    assert "OK is saved" in mp.ok("emperors/film_tarain1_x")
    assert calls == [("tick", "import"), ("ok", "emperors/film_tarain1_x")]
    dst = mp.WORK / "emperors" / "film_tarain1_x"
    assert (dst / "final.mp4").read_bytes() == (src / "final.mp4").read_bytes() and not (dst / "check.json").exists()
    assert not list((mp.WORK / "emperors").glob(".*"))
    assert mp.finished()[0]["sent"]["state"] == "ready"


def test_ok_says_so_when_the_factory_is_busy_and_finishes_on_the_next_press(mp, monkeypatch):
    _finished(mp)
    out = {"tick": "  another tick is running; this one stops"}
    monkeypatch.setattr(mp, "_factory", lambda *a, timeout=0: type("P", (), {"returncode": 0, "stdout": out.get(a[0], ""), "stderr": ""})())
    assert "busy" in mp.ok("emperors/film_tarain1_x")
    assert mp.finished()[0]["sent"]["state"] == "held"
    out.clear()
    assert "OK is saved" in mp.ok("emperors/film_tarain1_x")         # the folder is ours: no "already exists"


def test_ok_never_overwrites_a_folder_it_did_not_make_and_refuses_other_paths(mp, monkeypatch):
    _finished(mp)
    monkeypatch.setattr(mp, "_factory", lambda *a, **k: pytest.fail("the factory must not run"))
    (mp.WORK / "emperors" / "film_tarain1_x").mkdir(parents=True)
    with pytest.raises(ValueError, match="already exists"):
        mp.ok("emperors/film_tarain1_x")
    for bad in ("../../work/emperors/film_tarain1_x", "sheets", "emperors/nosuch", ""):
        with pytest.raises(ValueError, match="not found"):
            mp.ok(bad)


# ---------------------------------------------------------------------------------------------- the installer
SERVER = '''import read  # noqa: E402

        def do_GET(self):
            path, _, q = self.path.partition("?")
            if path == "/api/state":
                pass

        def do_POST(self):
            pass
'''


@pytest.mark.parametrize("nl", ["\n", "\r\n"])
def test_installer_adds_five_lines_keeps_line_endings_and_undo_puts_back(tmp_path, nl):
    inst = V2_REAL / "install_make_page.py"
    if not inst.exists():
        pytest.skip("the installer sits beside the package, not in v2")
    sys.path.insert(0, str(inst.parent))
    import install_make_page as im
    dash = tmp_path / "dashboard"
    dash.mkdir()
    before = SERVER.replace("\n", nl).encode()
    (dash / "server.py").write_bytes(before)
    (dash / "index.html").write_bytes(f"<body>{nl}<h1>x</h1>{nl}</body>{nl}".encode())
    im.install(tmp_path)
    im.install(tmp_path)                                           # twice: no second copy of the lines
    s = (dash / "server.py").read_bytes().decode()
    assert s.count("make_page") == 3 and ("\r\n" in s) == (nl == "\r\n") and ("\n" not in s.replace("\r\n", "")) == (nl == "\r\n")
    assert (dash / "index.html").read_text().count("make-videos-link") == 1
    im.undo(tmp_path)
    assert (dash / "server.py").read_bytes() == before and not (dash / "make_page.py").exists()
