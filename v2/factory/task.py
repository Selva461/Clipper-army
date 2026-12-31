"""The Windows scheduled task that runs `tick`.

Root cause of the 9 AM task that never ran: posting hung on one clock time on a laptop that is usually off then.
This task runs at every log-on and every 30 minutes while the laptop is on, catches up when a start was missed, and
never starts twice. Posting itself no longer needs the laptop: YouTube holds 3 days of scheduled videos.
"""
from __future__ import annotations

import subprocess
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

NAME = "Clipper Army factory"


def xml(python: Path, workdir: Path, user: str) -> str:
    start = f"{date.today().isoformat()}T00:00:00"
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Clipper Army: one factory tick (post, write, render, measure)</Description></RegistrationInfo>
  <Triggers>
    <LogonTrigger><Enabled>true</Enabled><UserId>{escape(user)}</UserId><Delay>PT2M</Delay></LogonTrigger>
    <CalendarTrigger>
      <StartBoundary>{start}</StartBoundary><Enabled>true</Enabled>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
      <Repetition><Interval>PT30M</Interval><Duration>P1D</Duration><StopAtDurationEnd>false</StopAtDurationEnd></Repetition>
    </CalendarTrigger>
  </Triggers>
  <Principals><Principal id="Author"><UserId>{escape(user)}</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <IdleSettings><StopOnIdleEnd>false</StopOnIdleEnd><RestartOnIdle>false</RestartOnIdle></IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand><Enabled>true</Enabled><Hidden>false</Hidden>
    <WakeToRun>false</WakeToRun><ExecutionTimeLimit>PT3H</ExecutionTimeLimit><Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec><Command>{escape(str(python))}</Command><Arguments>-m factory tick</Arguments><WorkingDirectory>{escape(str(workdir))}</WorkingDirectory></Exec>
  </Actions>
</Task>
"""


def legacy(names: list[str]) -> list[str]:
    """Older Clipper Army tasks (the 9 AM v2 task, ClipperArmyDaily, ClipperArmy_youtube_1, the old `today` task):
    left on, they post the same channels a second way. Every task with 'clipper' in its name but this one."""
    return [n for n in names if "clipper" in n.lower() and n.strip("\\").lower() != NAME.lower()]


def _disable_legacy() -> list[str]:
    import csv
    r = subprocess.run(["schtasks", "/Query", "/FO", "CSV", "/NH"], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"schtasks could not list tasks: {r.stderr.strip() or r.stdout.strip()}")
    names = sorted({row[0] for row in csv.reader(r.stdout.splitlines()) if row})
    off = []
    for n in legacy(names):  # disabled, not deleted: `schtasks /Change /TN <name> /ENABLE` brings one back
        d = subprocess.run(["schtasks", "/Change", "/TN", n, "/DISABLE"], capture_output=True, text=True)
        if d.returncode:
            raise RuntimeError(f"could not switch off old task {n}: {d.stderr.strip() or d.stdout.strip()}")
        off.append(n)
    return off


def install(v2: Path) -> str:
    """Write the task file and register it (Windows only). Returns what was done."""
    import getpass
    root = v2.parent
    python = root / ".venv" / "Scripts" / "pythonw.exe"  # pythonw: no console window every 30 minutes
    out = v2 / "data" / "factory-task.xml"
    out.write_text(xml(python, v2, getpass.getuser()), encoding="utf-16")
    if sys.platform != "win32":
        return f"task file written to {out} (register it on Windows with: schtasks /Create /TN \"{NAME}\" /XML \"{out}\" /F)"
    r = subprocess.run(["schtasks", "/Create", "/TN", NAME, "/XML", str(out), "/F"], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"schtasks refused: {r.stderr.strip() or r.stdout.strip()}")
    off = _disable_legacy()
    return (f"registered '{NAME}': runs at log-on and every 30 minutes, catches up missed starts"
            + (f"; switched off older tasks: {', '.join(off)}" if off else "; no older Clipper Army tasks found"))
