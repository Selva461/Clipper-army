"""Reels that are too long for one post go up as parts: "Part 1/3", "Part 2/3", ... (Avles 27 Dec: "if it's a huge
video that is not getting uploaded, split the videos or make it so that it can be uploaded").

Root cause of the failures it fixes: a video longer than one Reel may be (the ChatClipIt series' long versions run 6-9
minutes, 350-530 MB) was sent whole, so Instagram and Facebook failed it ("351.7 s (allowed 3-180 s)", "530 MB") and
it never posted there at all. Now such a video is cut at quiet moments into near-equal parts that each fit, every part
is encoded to the Reel spec on its own (factory.media), and the parts go up one after another at the channel's own pace.

The ledger: part 1 is the video's normal post row ("instagram" / "facebook"), so pace, Pull, numbers, archive and the
dashboard work as before. Part k > 1 is the row "<platform>:<k>". The primary key (video, row) still makes a double post
impossible. The cut plan is saved in the table reel_parts the first time, so a restart never re-cuts differently.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path

from . import media

# Longest single Reel the factory sends, in seconds. Instagram's API allows 15 min / 300 MB, but every Reel over
# ~20 MB stayed IN_PROGRESS at Meta (media.py, 21 Dec), so Reels are kept to 180 s at <= 19 MB. Facebook's Reels
# Publishing API page says 3-90 s (checked 27 Dec 2026); the laptop's 60-180 s Facebook Reels have been going up, so
# 180 stays the default, and a Reel Facebook refuses for its length is re-cut into 90 s parts by itself (stages.py).
LIMITS = {"instagram": 180.0, "facebook": 180.0}
FB_SHORT = 90.0          # Facebook's documented Reel length, used once Facebook refuses a longer one
MARGIN = 2.0             # seconds kept free below the limit (encode rounding, AAC padding)
MIN_PART = 20.0          # never a part shorter than this, except a whole video that is short
MAX_PARTS = 8            # a video needing more parts than this is not split (it fails as before, with the reason)

SCHEMA = """CREATE TABLE IF NOT EXISTS reel_parts (
  video_id TEXT NOT NULL, platform TEXT NOT NULL, total INTEGER NOT NULL, cuts TEXT NOT NULL, max_s REAL NOT NULL,
  made_at TEXT NOT NULL, PRIMARY KEY (video_id, platform))"""


def key(platform: str, k: int) -> str:
    """The post row of part k: part 1 is the platform's own row."""
    return platform if k == 1 else f"{platform}:{k}"


def split(row_key: str) -> tuple[str, int]:
    """'instagram:3' -> ('instagram', 3); 'instagram' -> ('instagram', 1)."""
    base, _, k = row_key.partition(":")
    return base, int(k) if k.isdigit() else 1


def family(platform: str) -> tuple[str, str]:
    """SQL condition args for every row of one platform (all parts): use with "(p.platform=? OR p.platform LIKE ?)"."""
    return platform, f"{platform}:%"


def _table(l) -> None:
    l.db.execute(SCHEMA)


def limit(platform: str, conf: dict | None) -> float:
    """Longest Reel for this channel and platform: channels.json "max_part_s" (in the platform's block) can lower it,
    never raise it past what factory.media checks."""
    top = min(LIMITS[platform], float(media.PROFILES["reels"]["seconds"][1]))
    want = float((conf or {}).get("max_part_s") or top)
    return max(MIN_PART + MARGIN, min(want, top))


def get(l, vid: str, platform: str) -> dict | None:
    """The saved plan: {"total": n, "cuts": [0, t1, ..., end], "max_s": x}, or None for a video posted whole."""
    _table(l)
    r = l.q("SELECT * FROM reel_parts WHERE video_id=? AND platform=?", vid, platform)
    if not r:
        return None
    return {"total": r[0]["total"], "cuts": json.loads(r[0]["cuts"]), "max_s": r[0]["max_s"]}


def total(l, vid: str, platform: str) -> int:
    p = get(l, vid, platform)
    return p["total"] if p else 1


def silences(path: Path) -> list[float]:
    """Middles of the quiet moments (pauses between sentences), from ffmpeg's silencedetect."""
    run = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                          "silencedetect=noise=-32dB:d=0.25", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", run.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", run.stderr)]
    return [max(0.0, (s + e) / 2) for s, e in zip(starts, ends)]


def cut_points(length: float, max_s: float, quiet: list[float]) -> list[float]:
    """[0, t1, ..., length]: the fewest near-equal parts that each stay under max_s - MARGIN, each cut moved to the
    nearest quiet moment when one is close enough, so no part ends mid-word."""
    room = max_s - MARGIN
    n = max(1, math.ceil(length / room))
    if n == 1:
        return [0.0, length]
    step = length / n
    window = min(15.0, 0.2 * step)
    cuts = [0.0]
    for i in range(1, n):
        ideal = i * step
        best = ideal
        near = sorted((q for q in quiet if abs(q - ideal) <= window), key=lambda q: abs(q - ideal))
        rest = n - i  # parts still to come after this cut
        for q in near:
            # this part, and every part after it (split evenly), must still fit; no part may be too short
            if MIN_PART <= q - cuts[-1] <= room and (length - q) / rest <= room and (length - q) / rest >= MIN_PART:
                best = q
                break
        cuts.append(round(best, 3))
    cuts.append(round(length, 3))
    return cuts


def plan(l, vid: str, platform: str, final: Path, conf: dict | None, *, max_s: float | None = None,
         replace: bool = False) -> int:
    """How many parts this video goes up as on this platform (1 = whole), saving the cut plan the first time.
    replace=True re-cuts (only before anything of it is posted, e.g. Facebook refused the length)."""
    from .ledger import iso, now
    _table(l)
    have = get(l, vid, platform)
    if have and not replace:
        return have["total"]
    cap = max_s or limit(platform, conf)
    length = float(media.probe(final)["format"].get("duration", 0))
    if length <= cap - MARGIN + 0.5 and not replace:
        return 1
    cuts = cut_points(length, cap, silences(final))
    n = len(cuts) - 1
    if n > MAX_PARTS:
        return 1  # posted whole: it then fails with the file's own reason, as before
    l.db.execute("INSERT OR REPLACE INTO reel_parts VALUES (?,?,?,?,?,?)",
                 (vid, platform, n, json.dumps(cuts), cap, iso(now())))
    l.event(f"{platform}:parts", f"{length:.0f} s goes up as {n} parts of at most {cap:.0f} s: {cuts}", vid, platform)
    return n


def needs_parts(final: Path, platform: str, conf: dict | None) -> bool:
    """True when this file is longer than one Reel may be (used by the check, so it doesn't hold such a video)."""
    return float(media.probe(final)["format"].get("duration", 0)) > limit(platform, conf) - MARGIN + 0.5


def caption(description: str, k: int, n: int) -> str:
    """The video's caption with its part number first, and a pointer to the next part on all but the last."""
    if n <= 1:
        return description
    nxt = f"\n\nPart {k + 1} is next on our page." if k < n else ""
    return f"Part {k}/{n} · {description.strip()}{nxt}"


FONTS = [Path("C:/Windows/Fonts/arialbd.ttf"), Path("C:/Windows/Fonts/segoeuib.ttf"),
         Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]


def _label(k: int, n: int) -> str:
    """A "Part k/n" tag in the top corner for the first 4 seconds, when a font is found (else no tag, caption only)."""
    font = next((f for f in FONTS if f.exists()), None)
    if font is None:
        return ""
    path = font.as_posix().replace(":", r"\:")
    return (f",drawtext=fontfile='{path}':text='Part {k}/{n}':fontsize=54:fontcolor=white:borderw=4:bordercolor=black"
            f":x=(w-tw)/2:y=h*0.06:enable='lt(t,4)'")


def part_file(final: Path, vid_plan: dict, k: int, platform: str, max_bytes: int | None = None) -> Path:
    """Part k's Reel file, encoded to the Reel spec on its own byte budget. Made once and reused; made again when the
    video or the cut plan changed. Written beside, then renamed."""
    cuts, n = vid_plan["cuts"], vid_plan["total"]
    start, end = cuts[k - 1], cuts[k]
    folder = final.parent / "reel_parts" / platform
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"part_{k}_of_{n}.mp4"
    stamp = folder / f"part_{k}_of_{n}.json"
    want = {"src_mtime": final.stat().st_mtime, "src_size": final.stat().st_size, "start": start, "end": end,
            "max_bytes": max_bytes}
    if out.exists() and stamp.exists():
        try:
            if json.loads(stamp.read_text(encoding="utf-8")) == want:
                return out
        except ValueError:
            pass
    budget = max_bytes or media.PROFILES["reels"]["max_bytes"]
    fitted = media.fit(end - start, budget)
    args = list(media.ENCODE)
    i = args.index("-vf")
    j = args.index("-crf")
    args[j:j + 6] = fitted[2:]  # bitrate from the byte budget instead of a quality level
    tmp = out.with_name(out.stem + ".part.mp4")
    for tag in (_label(k, n), ""):  # with the tag; if that encode fails (font, escaping), without it
        args[i + 1] = fitted[1] + tag
        run = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-i", str(final),
                              "-t", f"{end - start:.3f}", *args, str(tmp)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if run.returncode == 0:
            break
        tmp.unlink(missing_ok=True)
        if not tag:
            raise RuntimeError(f"part {k}/{n} encode failed: {run.stderr[-500:]}")
    tmp.replace(out)
    stamp.write_text(json.dumps(want), encoding="utf-8")
    return out


def next_part(l, channel: str, platform: str, *, after_scheduled: bool = False) -> tuple | None:
    """(video row, k) of the next part to start on this channel: the oldest split video whose part k-1 is live and
    whose part k has no row yet. after_scheduled=True: only those whose part k-1 is scheduled with a time (Facebook,
    which then gets part k for a later time). A failed or pulled part stops that video's series."""
    _table(l)
    for r in l.q("SELECT v.*, rp.total FROM reel_parts rp JOIN videos v ON v.id=rp.video_id WHERE v.channel=? AND "
                 "rp.platform=? AND v.state='ready' ORDER BY v.lane, v.id", channel, platform):
        got = {p["platform"]: p["state"] for p in l.q(
            "SELECT platform, state FROM posts WHERE video_id=? AND (platform=? OR platform LIKE ?)", r["id"],
            *family(platform))}
        for k in range(2, r["total"] + 1):
            prev, this = got.get(key(platform, k - 1)), got.get(key(platform, k))
            if this is not None:
                continue
            if prev == ("scheduled" if after_scheduled else "published"):
                return r, k
            break  # the part before isn't up (still posting, failed or not started): wait
    return None


def finished(l, vid: str, platform: str) -> bool:
    """Is nothing more of this video going to this platform? (archive may then delete the laptop copy)"""
    n = total(l, vid, platform)
    got = {p["platform"]: p["state"] for p in l.q(
        "SELECT platform, state FROM posts WHERE video_id=? AND (platform=? OR platform LIKE ?)", vid, *family(platform))}
    for k in range(1, n + 1):
        st = got.get(key(platform, k))
        if st == "failed":
            return True  # the series stopped here; nothing later will be started
        if st != "published":
            return False
    return True


REOPEN = re.compile(r"allowed 3-\d+ s|^\d+ MB|; \d+ MB| MB$|Meta dropped the upload|duration|1363128", re.I)


def reopen(l, vid: str | None = None, platform: str | None = None, *, dry_run: bool = False,
           only: set | None = None) -> list[str]:
    """Give failed Reels another go: delete their failed rows so the next ticks post them again (as parts when they
    are too long). Without a video: only Reels that failed for their length or size, or because Meta dropped the
    upload. Never touches a row that is posted or still posting, so nothing can be posted twice."""
    rows = l.q("SELECT p.*, v.state AS vstate FROM posts p JOIN videos v ON v.id=p.video_id WHERE p.state='failed' AND "
               "(p.platform LIKE 'instagram%' OR p.platform LIKE 'facebook%')" + (" AND p.video_id=?" if vid else ""),
               *([vid] if vid else []))
    done = []
    for r in rows:
        base, _ = split(r["platform"])
        if platform and base != platform:
            continue
        if vid is None and not REOPEN.search(r["last_error"] or ""):
            continue
        if only is not None and r["video_id"] not in only:
            continue
        done.append(f"{r['platform']} {r['video_id']}: {(r['last_error'] or '')[:100]}")
        if not dry_run:
            l.db.execute("DELETE FROM posts WHERE video_id=? AND platform=? AND state='failed'",
                         (r["video_id"], r["platform"]))
            l.event(f"{r['platform']}:reopened", f"failed Reel given another go: {r['last_error'][:300]}",
                    r["video_id"], base)
    return done


def restore(l, vid: str, drive_factory, data: Path, cfg: dict) -> str:
    """Put final.mp4 back from the channel's Drive archive when the archive already moved it there, so a reopened
    Reel has its video. Returns what was done, in a few words."""
    v = l.video(vid)
    final = Path(v["folder"]) / "final.mp4"
    if final.exists():
        return "video is on the laptop"
    d = l.post(vid, "drive")
    if d is None or not d["remote_id"]:
        return "video is missing and has no Drive copy: re-render it first"
    ch = cfg["channels"][v["channel"]]
    got = drive_factory(data / f"drive_{ch['yt_token']}").download(d["remote_id"], final)
    l.event("drive:restored", f"{got / 1e6:.0f} MB back from Drive for another Reel try", vid, "drive")
    return f"video brought back from Drive ({got / 1e6:.0f} MB)"
