"""One continuous background video per Short (Avles 27 Dec: the 2-3 s montage "makes it boring"; a cooking video
should run start to end, and part 2 of a series should carry on with the same video where part 1 stopped).

Library: v2/bg_long/<category>/<name>.mp4 (1080x1920, 30 fps, full length) + v2/bg_long/index.json, one entry per
clip: {"file", "category", "seconds", "source", "licence", "page", "cuts": [scene-change times], "used"}.
  python v2/bgone.py fetch smoothie [n]         Pixabay (free key in .env), longest clips first, licence recorded
  python v2/bgone.py add <video> <category> "<source>" "<licence>"   register a clip you own or already have
  python v2/bgone.py list                         what's in the library, longest cut-free stretch of each
  python v2/bgone.py sample <seconds> <out.mp4> [category]   try one

How a background is made for a video of N seconds:
1. Every clip's scene cuts are found once (ffmpeg scene score) and cached, so a clip that is itself an edited
   compilation is only used inside one uninterrupted stretch.
2. A clip whose uninterrupted stretch is at least N seconds is used as it is, from a random start in the slack.
   Among those, the least used is picked (no two videos in a row on the same clip when there's a choice).
3. Too short everywhere: the longest stretch is slowed down, at most STRETCH_MAX (slow motion suits pours and
   blenders), and if that still isn't enough it loops back to its own start with a soft 0.8 s cross-fade.
   No jump to another video, ever.
A series keeps one clip: part k starts where part k-1 ended, and the full-length video plays the same stretch
from the same start (state in data/bg_series.json, so a re-render later lands on the same footage).
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import sys
import threading
from pathlib import Path

V2 = Path(__file__).resolve().parent
DIR = V2 / "bg_long"
INDEX = DIR / "index.json"
STATE = V2 / "data" / "bg_series.json"
STRETCH_MAX = 1.35   # slowest playback (1.35x longer): still looks natural for liquids and food
XFADE = 0.8          # loop seam
SCENE = 0.35         # ffmpeg scene score that counts as a cut
CATEGORIES = {       # Pixabay queries per category; the first ones are the best matches
    "smoothie": ["smoothie", "smoothie making", "blender fruit", "fruit smoothie", "blender", "milkshake",
                 "juice pouring", "fruit cutting"],
    "cooking": ["cooking", "chef cooking", "frying pan", "cooking food", "street food", "wok", "baking",
                "pancakes", "cake decorating", "pizza making"],
    "satisfying": ["kinetic sand", "soap cutting", "slime", "pottery wheel", "paint mixing", "honey pouring",
                   "chocolate pouring", "latte art"],
}
_lock = threading.RLock()  # re-entrant: make() holds it while choose() records use


def _run(cmd: list, cwd=None) -> str:
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if p.returncode:
        raise RuntimeError(f"{Path(str(cmd[0])).name} failed (exit {p.returncode}): {p.stderr[-1500:]}")
    return p.stdout + p.stderr


def dur(path) -> float:
    return float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())


def _encode(args_in: list, vf_or_fc: list, out: Path) -> None:
    """GPU encoder on the laptop, libx264 where there is no NVIDIA card (the cloud)."""
    base = ["ffmpeg", "-y", "-v", "error", *args_in, *vf_or_fc, "-an"]
    try:
        _run(base + ["-c:v", "h264_nvenc", "-preset", "p1", "-b:v", "8M", "-pix_fmt", "yuv420p", out])
    except RuntimeError:  # no NVIDIA encoder here: the same cut on the CPU
        _run(base + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out])


# ------------------------------------------------------------------ library
def load_index() -> list[dict]:
    return json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else []


def save_index(ix: list[dict]) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(json.dumps(ix, indent=1, ensure_ascii=False), encoding="utf-8")


def path_of(e: dict) -> Path:
    p = Path(e["file"])
    return p if p.is_absolute() else V2 / p


def cuts(p: Path) -> list[float]:
    """Times where the picture jumps to another shot (an edited clip). Plain takes return []."""
    out = _run(["ffmpeg", "-v", "info", "-i", p, "-vf", f"scale=160:-2,select='gt(scene,{SCENE})',showinfo",
                "-an", "-f", "null", "-"])
    return [round(float(m), 2) for m in re.findall(r"pts_time:([\d.]+)", out)]


def windows(e: dict) -> list[tuple[float, float]]:
    """Uninterrupted stretches (start, end), longest first."""
    edges = [0.0] + [c for c in e.get("cuts", []) if 0 < c < e["seconds"]] + [e["seconds"]]
    w = [(a + 0.1, b - 0.1) for a, b in zip(edges, edges[1:]) if b - a > 1.0]
    return sorted(w, key=lambda ab: ab[0] - ab[1])


def add(video: Path, category: str, source: str, licence: str, page: str = "", copy: bool = True,
        session: str = "", order=None) -> dict:
    """Register a clip. copy=True converts it into bg_long/<category>/ (1080x1920, 30 fps); copy=False uses it
    where it is (already converted backgrounds such as v2/bg/*.mp4)."""
    ix = load_index()
    if copy:
        out = DIR / category / (re.sub(r"[^\w.-]+", "_", Path(video).stem) + ".mp4")
        out.parent.mkdir(parents=True, exist_ok=True)
        _encode(["-i", video], ["-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,"
                                       "scale=out_range=tv"], out)  # out_range=tv: as story.render, for YouTube
    else:
        out = Path(video).resolve()
    rel = out.relative_to(V2).as_posix() if out.is_relative_to(V2) else str(out)
    e = {"file": rel, "category": category, "seconds": round(dur(out), 2), "source": source, "licence": licence,
         "page": page, "cuts": cuts(out), "used": 0}
    if session:  # clips from one shoot: chained in `order` when no single clip is long enough
        e.update(session=session, order=order)
    ix = [x for x in ix if x["file"] != rel] + [e]
    save_index(ix)
    return e


def fetch(category: str, n: int = 12, min_s: float = 25.0) -> int:
    """Longest Pixabay clips for a category. Pixabay's licence: free for commercial use, no credit needed, edits
    allowed (pixabay.com/service/license-summary). The page link and uploader go into the index anyway."""
    import requests
    sys.path.insert(0, str(V2.parent))
    from clipper.common import require_env
    key = require_env("PIXABAY_API_KEY", "free key from pixabay.com/api/docs")
    have = {e.get("page") for e in load_index()}
    hits = {}
    for q in CATEGORIES.get(category, [category]):
        for page in (1, 2):
            r = requests.get("https://pixabay.com/api/videos/", params={"key": key, "q": q, "per_page": 100,
                             "page": page, "safesearch": "true"}, timeout=30)
            if r.status_code == 400:  # past the last page
                break
            r.raise_for_status()
            for h in r.json().get("hits", []):
                if h["duration"] >= min_s and h["pageURL"] not in have:
                    hits[h["id"]] = h
    # one shoot = same uploader, ids close together (Pixabay numbers uploads in order)
    sess, prev = {}, None
    for h in sorted(hits.values(), key=lambda h: (h.get("user_id", 0), h["id"])):
        same = prev and prev.get("user_id") == h.get("user_id") and h["id"] - prev["id"] <= 400
        sess[h["id"]] = sess[prev["id"]] if same else f"pixabay_{h.get('user_id', 0)}_{h['id']}"
        prev = h
    top = sorted(hits.values(), key=lambda h: -h["duration"])[:n]
    keep = {sess[h["id"]] for h in top}  # the rest of each chosen shoot comes too, so it can be chained
    top += [h for h in hits.values() if sess[h["id"]] in keep and h not in top][:2 * n]
    got = 0
    for h in top:
        v = h["videos"].get("large") or {}
        v = v if v.get("url") else h["videos"]["medium"]
        raw = DIR / category / f"pixabay_{h['id']}.raw"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(requests.get(v["url"], timeout=300).content)
        try:
            add(raw, category, f"Pixabay, by {h.get('user', '?')}", "Pixabay Content License", h["pageURL"],
                session=sess[h["id"]], order=h["id"])
            got += 1
            print(f"  {category}: pixabay {h['id']} {h['duration']} s")
        except RuntimeError as e:
            print(f"  skip {h['id']}: {str(e)[:150]}")
        finally:
            raw.unlink(missing_ok=True)
    return got


# ------------------------------------------------------------------ choosing and cutting
def _pick_least_used(items: list, key) -> object:
    low = min(key(x) for x in items)
    return random.choice([x for x in items if key(x) == low])


def choose(need: float, cats: list[str]) -> dict:
    """The footage a video of `need` seconds plays: {"pieces": [{"file", "a", "b"}], "start", "stretch"}.
    start is a position in source seconds along the pieces; they loop round (cross-faded) only if they run out.
    Order of preference: one uncut stretch long enough > one shoot (same uploader, same session: the same smoothie
    or dish filmed from a few angles, in the order it was shot) long enough > the longest of those, slowed and looped."""
    ix = [e for e in load_index() if e["category"] in cats and path_of(e).exists() and windows(e)]
    if not ix:
        raise RuntimeError(f"no backgrounds in {cats}: run `python v2/bgone.py fetch {cats[0]}` first")
    used = lambda e: e.get("used", 0)  # noqa: E731
    singles = [(e, windows(e)[0]) for e in ix]
    fits = [(e, w) for e, w in singles if w[1] - w[0] >= need]
    if fits:
        e, (a, b) = _pick_least_used(fits, lambda x: used(x[0]))
        plan = {"pieces": [{"file": e["file"], "a": round(a, 2), "b": round(b, 2)}],
                "start": round(random.uniform(a, b - need), 2), "stretch": 1.0}
        picked = [e]
    else:
        shoots: dict[str, list] = {}
        for e, w in singles:
            shoots.setdefault(e.get("session") or e["file"], []).append((e, w))
        def length(g):  # noqa: E306
            return sum(w[1] - w[0] for _, w in g) - XFADE * (len(g) - 1)
        whole = [g for g in shoots.values() if length(g) >= need]
        g = _pick_least_used(whole, lambda g: min(used(e) for e, _ in g)) if whole else \
            max(shoots.values(), key=length)
        g = sorted(g, key=lambda x: x[0].get("order", x[0]["file"]))
        L = length(g)
        stretch = 1.0 if L >= need else round(min(STRETCH_MAX, need / L), 3)
        plan = {"pieces": [{"file": e["file"], "a": round(w[0], 2), "b": round(w[1], 2)} for e, w in g],
                "start": round(g[0][1][0], 2), "stretch": stretch}
        picked = [e for e, _ in g]
    with _lock:
        names = {e["file"] for e in picked}
        full = load_index()
        for x in full:
            if x["file"] in names:
                x["used"] = x.get("used", 0) + 1
        save_index(full)
    return plan


def segments(plan: dict, offset: float, seconds: float) -> list[tuple[str, float, float]]:
    """(file, from, to) source pieces for `seconds` of output that starts `offset` output-seconds into the plan.
    Consecutive pieces are joined with an XFADE cross-fade, so each join borrows XFADE seconds of footage."""
    s, P = plan["stretch"], plan["pieces"]
    xf = XFADE / s
    # where does the plan's start fall, then walk forward offset/s source seconds (pieces repeat in order)
    i = next((k for k, p in enumerate(P) if p["a"] <= plan["start"] < p["b"]), 0)
    pos = max(plan["start"], P[i]["a"])
    walk = offset / s
    guard = 0
    while walk > 0 and guard < 10000:
        room = P[i]["b"] - pos
        if walk < room:
            pos += walk
            walk = 0
        else:
            walk -= room - xf  # the next piece starts during the fade
            i = (i + 1) % len(P)
            pos = P[i]["a"]
        guard += 1
    out, left = [], seconds / s
    while left > 0.01:
        take = min(left, P[i]["b"] - pos)
        out.append((P[i]["file"], round(pos, 3), round(pos + take, 3)))
        left -= take
        if left > 0.01:
            left += xf
            i = (i + 1) % len(P)
            pos = P[i]["a"]
    return out


def render(plan: dict, offset: float, seconds: float, out: Path) -> Path:
    s = plan["stretch"]
    segs = segments(plan, offset, seconds)
    slow = f",setpts=PTS*{s:.4f}" if abs(s - 1) > 1e-3 else ""
    ins, fc = [], []
    for k, (f, a, b) in enumerate(segs):
        ins += ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", path_of({"file": f})]
        fc.append(f"[{k}:v]setpts=PTS-STARTPTS{slow},fps=30,scale=1080:1920,setsar=1,format=yuv420p[p{k}]")
    last, t = "[p0]", (segs[0][2] - segs[0][1]) * s
    for k in range(1, len(segs)):
        fc.append(f"{last}[p{k}]xfade=transition=fade:duration={XFADE}:offset={max(t - XFADE, 0):.3f}[x{k}]")
        last = f"[x{k}]"
        t += (segs[k][2] - segs[k][1]) * s - XFADE
    _encode(ins, ["-filter_complex", ";".join(fc), "-map", last, "-t", f"{seconds:.3f}"], out)
    return out


def make(seconds: float, out: Path, cats: list[str], series: str | None = None, offset: float = 0.0,
         series_need: float | None = None) -> Path:
    """The background for one video. series: a key like "stories_c_series/004"; offset: where this video starts
    inside the series (0 for part 1 and for the full-length video); series_need: the whole series' estimated
    length, used once to pick a clip long enough for every part."""
    if not series:
        return render(choose(seconds, cats), 0.0, seconds, out)
    with _lock:
        state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
        plan = state.get(series)
        if plan and not all(path_of(p).exists() for p in plan["pieces"]):
            plan = None  # its footage was removed from bg_long since: pick again
        if plan is None:
            plan = choose(max(seconds + offset, series_need or 0), cats)
            state[series] = plan
            STATE.parent.mkdir(exist_ok=True)
            STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")
    return render(plan, offset, seconds, out)


def credit(cats: list[str]) -> str:
    """For the description: where this channel's backgrounds come from."""
    srcs = sorted({e["source"].split(",")[0] for e in load_index() if e["category"] in cats})
    return ", ".join(srcs) or "free stock footage"


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["fetch"]:
        print(f"  {fetch(a[1], int(a[2]) if len(a) > 2 else 12)} new clips")
    elif a[:1] == ["add"]:  # --keep: use the file where it is (already 1080x1920), e.g. the old v2/bg clips
        print(add(Path(a[1]), a[2], a[3], a[4], copy="--keep" not in a))
    elif a[:1] == ["list"]:
        for e in sorted(load_index(), key=lambda e: (e["category"], -e["seconds"])):
            w = windows(e)
            print(f"  {e['category']:10s} {e['seconds']:7.1f} s  longest uncut {w[0][1] - w[0][0] if w else 0:6.1f} s"
                  f"  used {e.get('used', 0)}  {e['source']}  {e['file']}")
    elif a[:1] == ["sample"]:
        print(make(float(a[1]), Path(a[2]), [a[3]] if len(a) > 3 else ["smoothie", "cooking"]))
    else:
        print(__doc__)
