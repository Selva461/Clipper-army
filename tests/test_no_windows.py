"""Background jobs must never open a console window: it takes the keyboard focus while Avles types (23 Dec)."""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from clipper import common, schedule

ROOT = common.ROOT
PYTHONW = Path(sys.executable).with_name("pythonw.exe")
windows = pytest.mark.skipif(sys.platform != "win32", reason="consoles are a Windows thing")
NO_WINDOW = 0x08000000


@windows
@pytest.mark.parametrize("module", ["core", "read"])  # what the factory task and the dashboard import first
def test_children_of_a_windowless_process_get_no_window(tmp_path, module):
    out = tmp_path / "flags.json"
    code = f"""
import json, subprocess, sys
sys.stdout = sys.stderr = open({str(tmp_path / "log.txt")!r}, "w")
sys.path[:0] = [{str(ROOT / "v2")!r}, {str(ROOT / "v2" / "dashboard")!r}]
import {module}
real, seen = subprocess._winapi.CreateProcess, []
def spy(*a):
    seen.append(a[5])
    return real(*a[:5], a[5] | {NO_WINDOW}, *a[6:])  # a broken fix fails the test without flashing a window
subprocess._winapi.CreateProcess = spy
subprocess.run([{sys.executable!r}, "-c", "pass"])
subprocess.Popen([{sys.executable!r}, "-c", "pass"], creationflags=subprocess.CREATE_NEW_PROCESS_GROUP).wait()
json.dump(seen, open({str(out)!r}, "w"))
"""
    subprocess.run([PYTHONW, "-c", code], cwd=ROOT / "v2", timeout=120, check=True)
    flags = json.loads(out.read_text())
    assert len(flags) == 2 and all(f & NO_WINDOW for f in flags), flags
    assert flags[1] & subprocess.CREATE_NEW_PROCESS_GROUP  # the caller's own flags are kept


@windows
def test_a_process_with_a_console_keeps_its_childrens_output():
    r = subprocess.run([sys.executable, "-c", "import clipper, subprocess, sys; "
                        "print(subprocess.Popen.__init__.__name__, flush=True); "
                        "subprocess.run([sys.executable, '-c', 'print(7)'])"],
                       cwd=ROOT, capture_output=True, text=True, creationflags=NO_WINDOW)
    assert r.stdout.split() == ["__init__", "7"], r.stderr


@windows
def test_hidden_launcher_runs_a_bat_and_returns_its_exit_code(tmp_path):
    bat = tmp_path / "a b.bat"
    bat.write_text(f'@echo off\necho ran> "{tmp_path / "out.txt"}"\nexit /b 3\n')
    assert subprocess.call([PYTHONW, ROOT / "tools" / "hidden.py", bat]) == 3
    assert (tmp_path / "out.txt").read_text().strip() == "ran"


def test_scheduled_tasks_run_through_the_hidden_launcher():
    xml = schedule.task_xml(ROOT / "run_today.bat", datetime(2026, 12, 23))
    assert "pythonw.exe</Command>" in xml and "hidden.py" in xml and "run_today.bat" in xml
    for f in ("admin.py", "autopost.py"):
        src = (ROOT / "clipper" / f).read_text(encoding="utf-8")
        assert src.count('"/TR"') == src.count(".format(*hidden_task(bat))") == 1, f
    assert 'root / ".venv" / "Scripts" / "pythonw.exe"' in (ROOT / "v2/factory/task.py").read_text(encoding="utf-8")


def test_no_code_goes_around_subprocess_or_asks_for_a_window():
    """The fix sits in subprocess.Popen, so nothing may start programs another way or ask for a new console."""
    files = [f for d in ("clipper", "tools", "v2/factory", "v2/dashboard", "v2/storycraft") for f in (ROOT / d).rglob("*.py")]
    files += (ROOT / "v2").glob("*.py")
    bad = [f"{f.relative_to(ROOT)}:{n}" for f in files
           for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
           if re.search(r"os\.(system|popen|spawn\w+)\(|DETACHED_PROCESS|CREATE_NEW_CONSOLE", line)]
    assert not bad, bad


def test_windowless_programs_load_the_fix():
    """Each program started with pythonw must import clipper (through core), or its children open windows again."""
    launchers = [*ROOT.glob("*.bat"), *(ROOT / "v2").glob("*.bat"), *(ROOT / "v2/dashboard").glob("*.bat")]
    started = {m for f in launchers for m in re.findall(r'pythonw\.exe"?\s+"?([^"\r\n]+)', f.read_text(encoding="utf-8"))}
    assert started and all(s.endswith(r"v2\dashboard\server.py") for s in started), started
    assert "import read" in (ROOT / "v2/dashboard/server.py").read_text(encoding="utf-8")
    assert "import core" in (ROOT / "v2/dashboard/read.py").read_text(encoding="utf-8")
    assert "import core" in (ROOT / "v2/factory/__main__.py").read_text(encoding="utf-8")
