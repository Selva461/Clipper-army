"""The automatic checker must catch the faults we have really seen, and leave good videos alone."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import make_all  # noqa: E402

GOOD = dict(w=1080, h=1920, fps="30/1", seconds=80.7, planned=80.7, loudness=-14.0, peak=-1.2, change=[4.0] * 300)


def test_a_good_video_has_no_problems():
    assert make_all.problems(GOOD) == []


def test_a_smeared_shot_is_found_and_a_quick_cut_is_not():
    smeared = [4.0] * 90 + [18.0] * 120 + [4.0] * 60
    assert make_all.smears(smeared) == [(3, 7)]
    assert make_all.smears([4.0] * 90 + [18.0] * 30 + [4.0] * 60) == []
    assert make_all.smears([4.0] * 30 + [18.0] * 60) == [(1, 3)]            # up to the very end


def test_wrong_size_length_and_sound_are_named():
    found = " ".join(make_all.problems({**GOOD, "w": 540, "seconds": 60.0, "loudness": -20.0, "peak": 0.3}))
    assert all(word in found for word in ("540", "length", "loudness", "peak"))


def test_the_order_comes_from_the_command_or_from_the_file(tmp_path):
    f = tmp_path / "queue.txt"
    assert make_all.queue([], f) == [(n, None) for n in make_all.episodes()]          # no file: everything
    f.write_text("attila:brief  # short wide versions first\n\nhattin:long hattin\n", encoding="utf-8")
    assert make_all.queue([], f) == [("attila", "brief"), ("hattin", "long"), ("hattin", None)]
    assert make_all.queue(["zama"], f) == [("zama", None)]


@pytest.mark.skipif(os.name != "nt", reason="the mark is a Windows one")
def test_two_runs_never_overlap_and_a_dead_one_leaves_nothing_behind():
    name, here = f"test_{os.getpid()}", str(Path(make_all.__file__).parent)
    # a run that holds the mark, starts a "video" that shares it, tells us both, and waits
    run = f"""import subprocess, sys, make_all
m = make_all.only_one({name!r})
v = subprocess.Popen([sys.executable, '-c', 'input()'], stdin=subprocess.PIPE, startupinfo=subprocess.STARTUPINFO(lpAttributeList={{'handle_list': [m]}}))
print(v.pid, flush=True); input()"""
    p = subprocess.Popen([sys._base_executable, "-c", run], cwd=here, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    video = int(p.stdout.readline())
    assert make_all.only_one(name) is None                                  # somebody is drawing
    p.kill()
    p.wait()
    seen = None
    for _ in range(100):                                                    # the video lost its starter and ends, and the mark goes with it
        if seen := make_all.only_one(name):
            break
        make_all.time.sleep(.1)
    assert seen, video


def test_every_battle_is_found_and_its_helper_files_are_not():
    names = make_all.episodes()
    assert {"zama", "cannae", "gaugamela", "marathon"} <= set(names) and "cannae_battle" not in names and len(names) == len(set(names))
    assert names.index("marathon") > names.index("zama")                    # text-file battles come after the older ones
