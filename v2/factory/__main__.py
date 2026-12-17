"""python -m factory <command>   (run from C:\\clipper-army\\v2 with the app's .venv)

  tick [stage ...]   run every stage once (what the scheduled task does); or only the named stages
  status [--json]    buffer days per channel, held videos, problems, failed posts
  ok <video id>      Avles's OK for a held video (e.g. Emperors at War)
  hold <video id> <reason>
  login <channel>    sign this channel's YouTube in (browser); LOGIN_HINT_<CHANNEL> in .env pre-picks the account
  budget             AI calls and tokens used per provider, and when each has room again
  install-task       register the Windows task (log-on + every 30 min, catches up missed starts)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
CONSOLE = V2 / "data" / "factory.console.log"


def _no_console_output() -> None:
    """The scheduled task runs pythonw.exe, which has no console: sys.stdout and sys.stderr are None, so the first
    print or reconfigure killed every run before it could log anything. Send both to a file instead, so prints,
    warnings and a crash's traceback are all kept."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    CONSOLE.parent.mkdir(parents=True, exist_ok=True)
    if CONSOLE.exists() and CONSOLE.stat().st_size > 2_000_000:
        CONSOLE.replace(CONSOLE.with_suffix(".old.log"))
    out = open(CONSOLE, "a", encoding="utf-8", errors="replace", buffering=1)
    sys.stdout = sys.stdout or out
    sys.stderr = sys.stderr or out


_no_console_output()
sys.path.insert(0, str(V2))
import core  # noqa: E402  (loads .env, puts the old app on the path)

from . import config, instagram, runner, stages, status, task  # noqa: E402
from .ledger import Ledger  # noqa: E402

LOG = core.DATA / "factory.log"


def log(msg: str) -> None:
    print(msg)
    if LOG.exists() and LOG.stat().st_size > 2_000_000:
        LOG.replace(LOG.with_suffix(".old.log"))
    with LOG.open("a", encoding="utf-8") as f:
        f.write(msg + "\n")


def precheck(folder: Path):
    """storycraft's no-AI check (text, beat plan, video) for stories written with a plan; else None."""
    if not (folder / "story.txt").exists():
        return None
    from storycraft.plan_check import check_plan
    from storycraft.report import build
    from storycraft.script_check import check_script
    from storycraft.video_check import check_video
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    return build(check_script((folder / "story.txt").read_text(encoding="utf-8"), title=plan.get("title"),
                              final_twist_words=plan.get("final_twist_words", ())),
                 check_plan(plan), other_checks=check_video(str(folder / "final.mp4")))


def deps(l: Ledger, cfg: dict) -> stages.Deps:
    from clipper import llm
    from .ai import AI
    from .youtube import Channel

    def render(ch: str, stories: list[dict]):
        import v3
        return v3.render_stories(ch, stories)
    order = [p for p in cfg["ai"]["order"] if p in llm.providers()]
    return stages.Deps(work=core.WORK, data=core.DATA, youtube=Channel, instagram=instagram, render=render,
                       ai=AI(l, cfg["ai"]["limits"], order) if order else None, precheck=precheck, log=log)


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    cfg = config.load()
    l = Ledger(core.DATA / "ledger.db")
    try:
        if cmd == "tick":
            log(f"tick {time.strftime('%Y-%m-%d %H:%M:%S')}")
            out = runner.tick(l, cfg, deps(l, cfg), only=set(args) or None)
            log(f"  done: {out}")
        elif cmd == "status":
            s = status.summary(l, cfg)
            print(json.dumps(s, indent=1) if "--json" in args else status.text(s))
        elif cmd in ("ok", "hold"):
            v = l.video(args[0])
            if v is None:
                print(f"no video {args[0]!r}")
                return 1
            if cmd == "ok":
                l.move_video(v["id"], v["state"], "ready", "OK from Avles")
            else:
                l.move_video(v["id"], v["state"], "held", " ".join(args[1:]) or "held by hand")
            print(f"{v['id']}: {cmd}")
        elif cmd == "login":
            from clipper import publish_youtube
            from clipper.common import env
            ch = cfg["channels"][args[0]]
            publish_youtube.login(core.DATA / ch["yt_token"], env(f"LOGIN_HINT_{args[0].upper()}"))
        elif cmd == "budget":
            from .ai import budget_report
            d = deps(l, cfg)
            print(json.dumps(budget_report(d.ai), indent=1) if d.ai else "no AI provider configured in .env")
        elif cmd == "install-task":
            print(task.install(V2))
        else:
            print(__doc__)
            return 2
    finally:
        l.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
