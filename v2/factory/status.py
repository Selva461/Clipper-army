"""One summary of the whole factory, for the command line and for the dashboard (`python -m factory status --json`)."""
from __future__ import annotations

from datetime import timedelta

from .ledger import Ledger, now, parse


def summary(l: Ledger, cfg: dict) -> dict:
    t = now()
    out = {"at": t.isoformat(timespec="seconds"), "channels": {}, "problems": [], "failed": []}
    for key, ch in cfg["channels"].items():
        states = {r["state"]: r["n"] for r in l.q("SELECT state, COUNT(*) n FROM videos WHERE channel=? GROUP BY state", key)}
        last = l.q("SELECT MAX(p.publish_at) m FROM posts p JOIN videos v ON v.id=p.video_id WHERE v.channel=? AND "
                   "p.platform='youtube' AND p.state='scheduled'", key)[0]["m"]
        until = parse(last) if last else None
        out["channels"][key] = {
            "name": ch["name"], "videos": states,
            "youtube_buffer_days": round(max(0.0, (until - t) / timedelta(days=1)), 1) if until else 0.0,
            "youtube_scheduled_until": last or "",
            "ready_not_on_youtube": l.q("SELECT COUNT(*) n FROM videos v WHERE channel=? AND state='ready' AND NOT EXISTS "
                                        "(SELECT 1 FROM posts p WHERE p.video_id=v.id AND p.platform='youtube')", key)[0]["n"],
            "held": [{"id": r["id"], "title": r["title"], "reason": r["reason"]} for r in
                     l.q("SELECT id, title, reason FROM videos WHERE channel=? AND state='held' ORDER BY id", key)],
        }
    out["problems"] = [{"what": r["key"], "detail": r["detail"], "at": r["checked_at"]}
                       for r in l.q("SELECT * FROM health WHERE ok=0 ORDER BY key")]
    out["failed"] = [{"video": r["video_id"], "platform": r["platform"], "error": r["last_error"]}
                     for r in l.q("SELECT * FROM posts WHERE state='failed' ORDER BY updated_at DESC LIMIT 20")]
    tick = l.health("tick")
    out["last_tick"] = tick["checked_at"] if tick else ""
    return out


def text(s: dict) -> str:
    lines = [f"Clipper Army factory, {s['at']} (last tick {s['last_tick'] or 'never'})"]
    for key, c in s["channels"].items():
        flag = "" if c["youtube_buffer_days"] >= 2 else "  <-- buffer low"
        lines.append(f"  {c['name']}: YouTube scheduled {c['youtube_buffer_days']} days ahead, "
                     f"{c['ready_not_on_youtube']} ready, videos {c['videos']}{flag}")
        lines += [f"      held {h['id']}: {h['reason']}" for h in c["held"][:5]]
    if s["problems"]:
        lines.append("  Needs attention:")
        lines += [f"    {p['what']}: {p['detail']}" for p in s["problems"]]
    if s["failed"]:
        lines.append("  Failed posts:")
        lines += [f"    {f['platform']} {f['video']}: {f['error'][:160]}" for f in s["failed"]]
    return "\n".join(lines)
