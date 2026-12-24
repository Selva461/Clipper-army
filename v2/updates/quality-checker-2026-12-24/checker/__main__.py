"""python -m checker <command>     (from C:\\clipper-army\\v2 with the app's .venv)

  check <folder> [channel]       check one video folder and print the answer (writes quality.json, posts nothing)
  measure <folder or .mp4 ...>   only the free measurements, no Gemini, writes nothing
  report                         every answer so far: what failed and why, passed scores, the mistakes list
  learn "<what went wrong>" --ask "<yes/no question>" [--where emperors] [--video x] [--fix "..."]
  learn "<what went wrong>" --rule <rule in rules.py> [...]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(V2), str(V2.parent)]
import core  # noqa: E402  (loads .env)

from . import gate, lessons, rules  # noqa: E402
from .hear import hear  # noqa: E402
from .measure import measure  # noqa: E402


def text(r: dict) -> str:
    lines = [f"{r['answer'].upper():5}{r['video']}  {'score ' + format(r['score'], 'g') if r['score'] is not None else 'no score'}  {r['title']}"]
    lines += [f"       stops: {w}" for w in r["why"]]
    lines += [f"       note:  {f['text']}" + (f" ({f['at']:g} s)" if f["at"] is not None else "") for f in r["found"] if not f["block"]]
    return "\n".join(lines)


def report() -> str:
    got = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(core.WORK.glob("*/*/quality.json"))]
    b = gate.bar()
    lines = [f"{len(got)} checked: " + ", ".join(f"{sum(r['answer'] == a for r in got)} {a}" for a in ("pass", "fail", "wait")) + f". Bar {b['bar']:g}, goal {b['goal']:g}."]
    lines += [f"{r['answer'].upper():5}{r['video']:22}{'' if r['score'] is None else format(r['score'], 'g'):5}{'; '.join(r['why'])[:260]}" for r in sorted(got, key=lambda r: (r["answer"], r["video"]))]
    lines += ["", "Past mistakes, times caught again:"]
    lines += [f"{x['caught']:3} {x['state']:9}{x['where']:10}{x['what']}" for x in sorted(lessons.load(), key=lambda x: -x["caught"])]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "measure", "report", "learn"])
    ap.add_argument("what", nargs="*")
    for name in ("ask", "rule", "where", "video", "fix"):
        ap.add_argument(f"--{name}", default="all" if name == "where" else "")
    ap.add_argument("--words", action="store_true", help="the question is about what the voice says")
    a = ap.parse_args()
    if a.command == "report":
        print(report())
    elif a.command == "learn":
        all_ = lessons.load()
        new = lessons.add(all_, " ".join(a.what), ask=a.ask, rule=a.rule, where=a.where, video=a.video, fix=a.fix, words=a.words)
        lessons.save(all_)
        print(f"on the list: {new['id']}")
    elif a.command == "check":
        folder = Path(a.what[0]).resolve()
        print(text(gate.judge(folder, a.what[1] if len(a.what) > 1 else folder.parent.name, hear=hear)))
    else:
        for w in map(Path, a.what):
            m = measure(w / "final.mp4" if w.is_dir() else w)
            found = rules.picture(m) + rules.sounds(m)
            print(f"{w}: motion {m['motion']}, {len(m['cuts'])} cuts, {m['sound'] and m['sound']['loudness']} LUFS")
            for f in found:
                print(f"   {'STOP' if f.block else 'note'}  {f.text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
