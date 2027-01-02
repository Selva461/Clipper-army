"""One-off (Avles 30 Nov): clips still waiting in the queue get the new on-screen rules.
- drop "(N people clipped it)" / "(X views on the clips)" from the hook, fix capital letters (AI, case only)
- covers that say "N PEOPLE CLIPPED THIS" get the type line instead ("LACY'S FACE")
- "Pause the exact second X reacts" / "The most rewatched X moment" hooks are swapped for the clip's best other
  hook option; a clip with no other option is listed as NEEDS YOUR HOOK (edit it in the panel)
Re-renders only clips whose text changed; the old video is kept as <platform>.mp4.bak by captions_save.
Rows already posted, scheduled on YouTube, or skipped are never touched.
Run:  .venv\\Scripts\\python.exe tools\\fix_pending_text_30nov.py          (dry run: prints the plan)
      .venv\\Scripts\\python.exe tools\\fix_pending_text_30nov.py --do     (does it)
"""
import csv
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from clipper import hooks, packaging
from clipper.app import captions_save
from clipper.autopost import reaction_time
from clipper.common import read_json, write_json

COUNT = re.compile(r"\s*\(\s*[\d.,]+\s*[KkMm]?\s*(people clipped it|views on the clips)\s*\)", re.IGNORECASE)
DO = "--do" in sys.argv
POSTS = ROOT / "posts"
cased: dict[str, str] = {}
recover: set[Path] = set()


STOCK = re.compile(r"^\s*(pause the exact second|the most rewatched)", re.IGNORECASE)


def fixed(hook: str, post: dict) -> str | None:
    h = COUNT.sub("", hook).strip()
    if STOCK.match(h):
        h = next((t for o in post.get("hook_options") or [] if (t := COUNT.sub("", o.get("text") or "").strip())
                  and not STOCK.match(t)), None)
        if not h:
            return None
    if h not in cased:
        cased[h] = hooks.stranger_check([{"text": h, "score": 0.0, "why": []}])[0]["text"] if h else h
    return cased[h]


changed = 0
for day in sorted(p for p in POSTS.iterdir() if p.is_dir() and (p / "queue.csv").exists()):
    try:
        if date.fromisoformat(day.name[:10]) < date.today() - timedelta(days=14):
            continue
    except ValueError:
        continue
    rows = list(csv.DictReader((day / "queue.csv").open(encoding="utf-8")))
    for r in rows:
        if r["status"] not in ("ready", "approved", "failed"):
            continue
        folder, plat = Path(r["folder"]), r["platform"]
        ep = folder / f"edl_{plat}.json"
        if not ep.exists():
            continue
        old = (read_json(ep).get("hook_text") or "").strip()
        post = read_json(folder / "post.json")
        new = fixed(old, post)
        if new is None:
            print(f"{day.name}/{folder.name} [{plat}]: NEEDS YOUR HOOK ({old!r} has no other option)")
            continue
        pk = post.get("packaging") or {}
        cover_bad = "PEOPLE CLIPPED" in (pk.get("cover_text") or "").upper() or folder in recover
        if new == old and not cover_bad:
            continue
        changed += 1
        print(f"{day.name}/{folder.name} [{plat}]: {old!r} -> {new!r}" + ("  + new cover" if cover_bad else ""))
        if not DO:
            continue
        if new != old:
            cmd = captions_save(day.name, folder.name, plat, new, None)
            res = subprocess.run([sys.executable, "-m", "clipper", *cmd], cwd=ROOT, capture_output=True, text=True, check=False)
            print("   render", "ok" if res.returncode == 0 else "FAILED: " + (res.stderr or res.stdout)[-300:])
        if cover_bad:
            short = (post.get("streamer") or "").split()[0] if post.get("streamer") else ""
            short = "Speed" if short.lower() == "ishowspeed" else short
            line = packaging.TYPE_LINE.get(post.get("type") or "", "{N}'S FACE").replace("{N}", short.upper())
            try:
                pk.setdefault("cover_t", {})[plat] = packaging.make_cover(
                    folder / f"{plat}.mp4", reaction_time(folder, plat), line, folder / f"cover_{plat}.jpg")
                pk["cover_text"], pk["cover_source"] = line, "type"
                recover.add(folder)  # cover_text is shared: the clip's other platform still needs its cover
                post = {**read_json(folder / "post.json"), "packaging": pk}
                write_json(folder / "post.json", post)
                print(f"   cover -> {line}")
            except Exception as e:  # noqa: BLE001 - one bad cover must not stop the rest
                print(f"   cover FAILED: {str(e)[:120]}")
print(f"{changed} clip version(s) {'fixed' if DO else 'to fix (dry run; add --do)'}")
