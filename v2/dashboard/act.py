"""The dashboard's buttons: Avles's veto on videos that would otherwise auto-post. Pull (with a reason), Undo pull,
and Edit title (saved here, on YouTube if already scheduled, and redrawn on the video's title card).
Nothing here uploads: posting stays in post.py / the 9 AM task. Every change is to one video's meta.json."""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import read
from read import post

LOG = post.DATA / "review_log.jsonl"  # every pull, with its reason: what the writer should stop doing
REASONS = ["Boring hook", "Bad title", "Weak story", "Wrong voice", "Bad background", "Too long", "Other"]


def now() -> datetime:
    return datetime.now(timezone.utc)


def _folder(rel: str) -> tuple[str, Path, dict]:
    """(channel, folder, meta) of one video under post.WORK, or ValueError for anything else."""
    d = (post.WORK / str(rel)).resolve()
    if post.WORK.resolve() not in d.parents or not (d / "meta.json").is_file():
        raise ValueError("That video was not found.")
    top = d.relative_to(post.WORK.resolve()).parts[0]
    ch = next((c for c, p in post.DIRS.items() if re.sub(r"_(series|v3)$", "", top) == p.name), None)
    if ch is None:
        raise ValueError("That video belongs to no channel.")
    return ch, d, json.loads((d / "meta.json").read_text(encoding="utf-8"))


def _save(d: Path, m: dict) -> None:
    (d / "meta.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")


def _not_live(m: dict) -> bool:
    at = read.parse_t((m.get("youtube") or {}).get("publish_at") or "")
    return not m.get("youtube") or bool(at and at > now())


def set_publish(ch: str, video_id: str, at: datetime | None) -> None:
    """Scheduled upload -> private with no date (at=None), or back on a date. Same login and API as the uploader."""
    from clipper import publish_youtube as yt
    from clipper.common import http_json
    post.use(ch)
    h = {"Authorization": f"Bearer {yt._access()}"}
    got = http_json("GET", "https://www.googleapis.com/youtube/v3/videos", params={"part": "status", "id": video_id},
                    headers=h).get("items") or []
    if not got:
        raise ValueError("YouTube doesn't have this video any more.")
    # a PUT resets every status field it leaves out, so send back what is there and change only these two
    keep = ("privacyStatus", "publishAt", "license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids",
            "containsSyntheticMedia")
    status = {k: v for k, v in got[0]["status"].items() if k in keep}
    status["privacyStatus"] = "private"
    status.pop("publishAt", None)
    if at:
        status["publishAt"] = at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    http_json("PUT", "https://www.googleapis.com/youtube/v3/videos", params={"part": "status"},
              json_body={"id": video_id, "status": status}, headers=h)


def pull(rel: str, reason: str) -> str:
    ch, d, m = _folder(rel)
    if m.get("status") == "pulled":
        return "Already pulled."
    if not _not_live(m):
        raise ValueError("It is already public, so it can't be pulled. Delete it in YouTube Studio if needed.")
    if (m.get("youtube") or {}).get("id"):
        set_publish(ch, m["youtube"]["id"], None)  # stays uploaded, but private with no date: never goes live
    m.update(was=m.get("status"), status="pulled", pull_reason=reason)
    _save(d, m)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"time": now().isoformat(timespec="seconds"), "channel": ch, "folder": rel,
                            "title": m.get("title"), "action": "pulled", "reason": reason}, ensure_ascii=False) + "\n")
    return f"Pulled: it won't post. Reason saved: {reason}."


def restore(rel: str) -> str:
    ch, d, m = _folder(rel)
    if m.get("status") != "pulled":
        return "It isn't pulled."
    msg = "Back in the queue."
    if (m.get("youtube") or {}).get("id"):
        at = now() + timedelta(hours=1)
        set_publish(ch, m["youtube"]["id"], at)
        m["youtube"]["publish_at"] = at.strftime("%Y-%m-%dT%H:%M:%SZ")
        msg = f"Back on YouTube's schedule: it goes live {read.fmt_t(at)}."
    m["status"] = m.pop("was", None) or "ready"
    m.pop("pull_reason", None)
    _save(d, m)
    return msg


def edit(rel: str, title: str) -> str:
    """New title: meta.json, the description's first line, YouTube (if scheduled there); the title card is
    redrawn by redraw() for videos not uploaded yet."""
    ch, d, m = _folder(rel)
    title = re.sub(r"\s+", " ", title.replace("\u2011", "-").replace("\u2010", "-")).strip()  # the card font has no U+2011
    if not title or len(title) > 100:
        raise ValueError("The title must be 1 to 100 characters.")
    if not _not_live(m):
        raise ValueError("It is already public. Change the title in YouTube Studio.")
    old = m.get("title", "")
    m["title"] = title
    if old and (m.get("description") or "").startswith(old):
        m["description"] = title + m["description"][len(old):]
    vid = (m.get("youtube") or {}).get("id")
    if vid:
        from clipper import publish_youtube as yt
        post.use(ch)
        yt.update_title(vid, title)
        _save(d, m)
        return "Saved, and the scheduled YouTube title is changed. The uploaded video keeps its old title card."
    m["redraw"] = "needed"
    m.pop("redraw_error", None)
    _save(d, m)
    return "Saved. Redrawing the title card on the video now."


def ok_sample(rel: str) -> str:
    """Avles's OK on a sample (the first new-format video): it becomes ready, and on the A/B test arm this is the
    approval post.run waits for (post.AB_GO). It then posts in the next daily run, like every other video."""
    ch, d, m = _folder(rel)
    if m.get("status") != "sample":
        return "It isn't a sample."
    m["status"] = "ready"
    _save(d, m)
    if post.AB.get(ch) == "test":
        post.AB_GO.write_text(f"{now().isoformat(timespec='seconds')} {rel}\n", encoding="utf-8")
        return "OK saved. The A/B test can start: it posts in the next daily run."
    return "OK saved. It posts in the next daily run."


def card_until(d: Path) -> tuple[int, float]:
    """(y of the title card, second it disappears), the same as the render made it. ChatClipIt's chat videos show
    the card on the first frame (frames.txt); the others until the first caption (subs.ass, story.render)."""
    fr = d / "frames.txt"
    if fr.exists():
        return 700, float(re.search(r"duration\s+([\d.]+)", fr.read_text(encoding="utf-8")).group(1))
    t = re.search(r"Dialogue:\s*\d+,(\d+):(\d+):([\d.]+),", (d / "subs.ass").read_text(encoding="utf-8"))
    if not t:
        raise ValueError("this video has no captions to time the card by")
    return 520, round(int(t[1]) * 3600 + int(t[2]) * 60 + float(t[3]) + 0.1, 3)  # captions start ~0.1 s before it ends


def redraw(rel: str) -> None:
    """Draw the new title card over the original render (kept once as final.orig.mp4), padded to the old card's
    height so no old text shows. One NVENC pass, audio copied. Clears the cover and Reel copies made from it."""
    from PIL import Image, ImageDraw

    from story import card
    from core import run
    _, d, m = _folder(rel)
    try:
        orig, ocard = d / "final.orig.mp4", d / "card.orig.png"
        if not orig.exists():
            shutil.copy2(d / "final.mp4", orig)
        if not ocard.exists():
            shutil.copy2(d / "card.png", ocard)
        y, until = card_until(d)
        card(m["title"], d / "card.png")
        new, h = Image.open(d / "card.png"), Image.open(ocard).height
        pad = Image.new("RGBA", (new.width, max(new.height, h)), (0, 0, 0, 0))
        ImageDraw.Draw(pad).rounded_rectangle((0, 0, new.width - 1, pad.height - 1), 36, fill=(255, 255, 255, 255))
        pad.alpha_composite(new)
        pad.save(d / "card_pad.png")
        run(["ffmpeg", "-y", "-v", "error", "-i", orig, "-i", d / "card_pad.png", "-filter_complex",
             f"[0:v][1:v]overlay=(W-w)/2:{y}:enable='lt(t,{until})',format=yuv420p[v]", "-map", "[v]", "-map", "0:a",
             "-c:v", "h264_nvenc", "-preset", "p1", "-b:v", "8M", "-c:a", "copy", "-movflags", "+faststart",
             d / "final.tmp.mp4"])
        (d / "final.tmp.mp4").replace(d / "final.mp4")
        for stale in ("cover.jpg", "ig3.mp4", "card_pad.png"):
            (d / stale).unlink(missing_ok=True)
        m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        m.pop("redraw", None)
        m.pop("redraw_error", None)
    except Exception as e:  # shown as a "Needs re-render" badge with the reason; the original video is untouched
        m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        m["redraw_error"] = str(e)[:200]
    _save(d, m)
