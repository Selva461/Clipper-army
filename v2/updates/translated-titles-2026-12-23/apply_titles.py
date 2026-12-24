"""Give the finished battle videos their question titles and the 10 translated ones.

  python apply_titles.py C:\\clipper-army\\v2\\cine\\build\\all          shows what would change
  python apply_titles.py C:\\clipper-army\\v2\\cine\\build\\all --write  changes it

For each video in world_titles.json ("films") found under that folder it sets "title" in meta.json (the first
original is kept as meta.before-titles.json) and writes titles.json, which the YouTube upload reads."""
import json
import shutil
import sys
from pathlib import Path

TITLES = Path(__file__).with_name("world_titles.json")


def apply(root: Path, films: dict, write: bool) -> list[str]:
    """Returns one line per video; changes files only when `write` is true."""
    out = []
    for name, new in films.items():
        folder = root / name
        meta_f = folder / "meta.json"
        if not meta_f.exists():
            out.append(f"MISSING  {name}")
            continue
        meta = json.loads(meta_f.read_text(encoding="utf-8"))
        out.append(f"{'SET' if write else 'WOULD SET'}  {name}: {meta['title']} -> {new['title']}")
        if not write:
            continue
        backup = folder / "meta.before-titles.json"
        if not backup.exists():
            shutil.copy2(meta_f, backup)
        meta["title"] = new["title"]
        meta_f.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
        (folder / "titles.json").write_text(json.dumps(new["titles"], indent=1, ensure_ascii=False), encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    films = json.loads(TITLES.read_text(encoding="utf-8"))["films"]
    print("\n".join(apply(Path(sys.argv[1]), films, "--write" in sys.argv[2:])))
