"""Command line.

  python -m storycraft check SCRIPT.txt [--plan PLAN.json] [--video VIDEO.mp4] [--wpm 245]
  python -m storycraft calibrate LOG.jsonl RETENTION.csv [--out calibration.json]

The command-line check runs without AI (text, plan and video checks only). The
pipeline calls writer.check(script, llm=...) to add the AI judge.
"""

import argparse
import json
import sys
from pathlib import Path

from . import calibrate as cal
from . import rules
from .plan_check import check_plan
from .report import build
from .script_check import check_script
from .video_check import check_video


def main(argv=None):
    ap = argparse.ArgumentParser(prog="storycraft")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("script")
    c.add_argument("--plan")
    c.add_argument("--video")
    c.add_argument("--wpm", type=int, default=rules.DEFAULT_WPM)
    c.add_argument("--calibration")
    k = sub.add_parser("calibrate")
    k.add_argument("log")
    k.add_argument("retention_csv")
    k.add_argument("--out")
    args = ap.parse_args(argv)

    if args.cmd == "calibrate":
        print(json.dumps(cal.calibrate(args.log, args.retention_csv, args.out), indent=2))
        return 0

    script = Path(args.script).read_text(encoding="utf-8")
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8")) if args.plan else None
    report = build(
        check_script(script, title=(plan or {}).get("title"), wpm=args.wpm,
                     final_twist_words=(plan or {}).get("final_twist_words", ())),
        check_plan(plan) if plan else [],
        other_checks=check_video(args.video) if args.video else [],
        calibration=cal.load(args.calibration) if args.calibration else None,
    )
    print(report.text())
    return 0 if report.verdict in ("PASS", "PARTIAL") else 1


if __name__ == "__main__":
    sys.exit(main())
