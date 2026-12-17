"""Streamer channel: today's top Twitch clips retold as short stories.

hook freeze + slam text -> voice sets the scene over the lead-in -> punch zoom on the peak -> freeze + reaction line
-> slow-mo replay -> aftermath -> closing line. Our voice and edits carry the clip, so it isn't a reupload.
  python v2/clips.py make            pick the best unused clip, render it into v2/work/clips/<id>/final.mp4
  python v2/clips.py make <clip_id>
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from core import WORK, ass, burn, dur, llm, load, run, safety, save, tts, words

LOGINS = ["kaicenat", "jynxzi", "caseoh_", "lacy", "fanum", "jasontheween", "plaqueboymax", "stableronaldo",
          "agent00", "ishowspeed", "xqc", "zackrawrr", "extraemily", "summit1g"]
DISPLAY = {k: v.get("display", k) for k, v in __import__("json").loads(
    (Path(__file__).parent.parent / "config" / "streamers.json").read_text(encoding="utf-8")).items() if isinstance(v, dict)}
FG_Y, FG_H = 560, 760  # where the 16:9 clip sits in the 9:16 frame
CAP_Y, SLAM_Y = 1490, 330
VO_COLOR, CLIP_COLOR = "&H009DE52E&", "&H0000FFFF&"  # narrator words green, streamer words yellow
SEG = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def candidates() -> list[dict]:
    from clipper.platforms.twitch import TwitchAPI
    api, used = TwitchAPI(), set(load("used_clips.json", []))
    end = datetime.now(timezone.utc)
    out = []
    for login in LOGINS:
        try:
            cs = api.clips(login, end - timedelta(hours=36), end, max_pages=1)
        except Exception as e:
            print(f"  {login}: {e}")
            continue
        out += [dict(c, login=login) for c in cs if c["id"] not in used and 12 <= c["duration"] <= 60
                and c.get("language", "en").startswith("en") and c["view_count"] >= 300]
    return sorted(out, key=lambda c: -c["view_count"])


CAM: dict | None = None  # facecam box of the clip being made (fractions of the frame); set in make()
CAM_H, GAME_H = 760, 1160


def facecam(src: Path, login: str) -> dict | None:
    """The streamer's webcam box: the old app's saved box if it still holds a face, else a small face found
    in the same spot on most sampled frames. Big faces (IRL / full-screen cam) -> None (plain layout)."""
    import cv2
    from clipper import layouts
    total = dur(src)
    rect = layouts.saved(login.strip("_"))
    if rect and layouts.verify(src, rect, 0, total):
        return rect
    casc = cv2.CascadeClassifier(str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"))
    hits = []
    for i, t in enumerate(np.linspace(0.5, total - 0.5, 8)):
        f = WORK / "cam.jpg"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-vf", "scale=1280:-2", f])
        g = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2GRAY)
        fh, fw = g.shape
        fs = casc.detectMultiScale(g, scaleFactor=1.08, minNeighbors=6, minSize=(28, 28))
        fs = [(x / fw, y / fh, w / fw, h / fh) for x, y, w, h in fs if h / fh < 0.22]
        if fs:
            hits.append(max(fs, key=lambda b: b[3]))
    if len(hits) < 4:
        return None
    x, y, w, h = np.median(np.array(hits), axis=0)
    near = [b for b in hits if abs(b[0] - x) < 0.05 and abs(b[1] - y) < 0.05]
    if len(near) < 4:
        return None
    ch = min(1.0, h * 3.2)
    cw = min(1.0, ch * (fh / fw) * (1080 / CAM_H))  # same shape as the top panel
    return {"x": float(np.clip(x + w / 2 - cw / 2, 0, 1 - cw)), "y": float(np.clip(y + h / 2 - ch * 0.45, 0, 1 - ch)),
            "w": float(cw), "h": float(ch)}


def layout(z: str, frame_eval: bool = False) -> str:
    """16:9 source -> 9:16. With a facecam: cam on top, gameplay below. Without: blurred fill, clip across the
    middle. z = zoom (an ffmpeg expression)."""
    ev = ":eval=frame" if frame_eval else ""
    if CAM:
        c = CAM
        return (f"[0:v]split[a][b];[a]crop=iw*{c['w']:.4f}:ih*{c['h']:.4f}:iw*{c['x']:.4f}:ih*{c['y']:.4f},"
                f"scale='trunc(1080*({z})/2)*2':'trunc({CAM_H}*({z})/2)*2'{ev},crop=1080:{CAM_H}[cam];"
                f"[b]scale=-2:'trunc({GAME_H}*({z})/2)*2'{ev},crop=1080:{GAME_H}[g];"
                f"[cam][g]vstack,fps=30,format=yuv420p,setsar=1[v]")
    return (f"[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"gblur=sigma=28,eq=brightness=-0.13[bg];[b]scale=-2:'trunc({FG_H}*({z})/2)*2'{ev},crop=1080:{FG_H}[fg];"
            f"[bg][fg]overlay=0:{FG_Y}:shortest=1,fps=30,format=yuv420p,setsar=1[v]")


def play(src: Path, a: float, b: float, out: Path, z: float = 1.0, speed: float = 1.0,
         vo: Path | None = None, duck: float = 0.0) -> float:
    """Source [a, b] at `speed`; with `vo`, the voice plays on top and the clip audio dips under it for `duck` s."""
    af = f"[0:a]atempo={speed}" + (f",volume=0.22:enable='lt(t,{duck:.2f})'" if vo else "") + "[ca]"
    fc = layout(str(z)).replace("[0:v]split", f"[0:v]setpts=(PTS-STARTPTS)/{speed},split") + ";" + af
    ins = ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src]
    if vo:
        ins += ["-i", vo]
        fc += ";[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.6[vo];[ca][vo]amix=inputs=2:duration=first:normalize=0[a]"
    else:
        fc += ";[ca]anull[a]"
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", *SEG, out])
    return dur(out)


def freeze(src: Path, t: float, vo: Path, out: Path, z0: float, z1: float) -> float:
    """Still frame at t with a slow push-in while the voice talks."""
    png = out.with_suffix(".png")
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", png])
    d = dur(vo) + 0.35
    fc = layout(f"{z0}+({z1 - z0})*t/{d:.3f}", frame_eval=True) + \
        ";[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.6,apad[a]"
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", f"{d:.3f}", "-i", png, "-i", vo, "-filter_complex", fc,
         "-map", "[v]", "-map", "[a]", "-t", f"{d:.3f}", *SEG, out])
    return dur(out)


def loud_peak(src: Path) -> float:
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw[: len(raw) // 2 * 2], np.int16).astype(np.float32)
    if not len(x):
        return 0.0
    hop = 800  # 0.1 s
    rms = np.sqrt(np.convolve(x[: len(x) // hop * hop].reshape(-1, hop).var(1), np.ones(5) / 5, "same"))
    return float(np.argmax(rms) * 0.1)


SYSTEM = """You write the voice-over for a YouTube Short that retells one Twitch clip as a tiny story.
A narrator (a friend telling you what happened, casual, quick, a bit funny) talks over the clip.
Write lines SPECIFIC to what happens in this clip. Never use stock phrases like "wait for it", "you won't believe",
"watch till the end", "nobody expected", "this is crazy". No hashtags, no emojis. Proper sentence casing.
Lean on the streamer's face and reaction: that's what people watch. If nothing clearly funny, shocking or impressive
happens (menus, loading screens, chatting with no moment), or the clip has no clear moment, is gambling, nudity, a re-streamed TV/sports broadcast, or only makes sense with
context you don't have, set "skip" to the reason.
The narrator talks ABOUT the streamer in third person (never "me"/"I" as the streamer).
Good example (Jynxzi gets spawn-killed three times in a row):
 hook "Jynxzi was one kill away from the win.", slam "One Kill Away", context "Last round, he's alone against three, and chat is already
 laughing.", react "Look at his face. He knew.", payoff "Has a game ever done you this dirty?"
Bad: "Watch this epic moment", "Whoa, that's detailed!" (vague, could fit any clip).
Reply with JSON only:
{"skip": null, "keep": [start, end], "peak": t, "hook": "...", "slam": "...", "context": "...", "react": "...",
 "payoff": "...", "title": "..."}
keep: source seconds to show, at most 34 s and at least 10 s long, starting a little before the setup. peak: the second the funny/big
thing happens (inside keep). hook: spoken first, max 11 words, makes you need to see what happens. slam: 2 to 4 words
shown big on screen during the hook, Title Case. context: max 18 words, the setup a stranger needs. react: max 10 words,
said over the freeze right after the peak. payoff: max 12 words, a closing line or a question people will answer in
comments. title: max 60 characters, includes the streamer's name, no clickbait caps."""


def plan(c: dict, folder: Path, src: Path, ws: list[dict]) -> dict:
    total = dur(src)
    frames = []
    for i, t in enumerate(np.linspace(0.5, total - 0.5, 6)):
        f = folder / f"f{i}.jpg"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-vf", "scale=480:-2", f])
        frames.append((t, f))
    speech = " ".join(f"[{w['start']:.1f}] {w['text']}" for w in ws) or "(no speech)"
    name = DISPLAY.get(c.get("login", "").strip("_"), c["broadcaster_name"])
    text = (f"Streamer: {name} (always call them this). Facecam shown: {'yes' if CAM else 'no'}. Clip title by viewers: {c['title']!r}. Views: {c['view_count']}. "
            f"Length: {total:.1f} s. Loudest moment at {loud_peak(src):.1f} s.\n"
            f"Frames attached at seconds: {', '.join(f'{t:.1f}' for t, _ in frames)}.\nSpeech with timestamps:\n{speech}")
    p = llm(SYSTEM, text, [f for _, f in frames])
    if not p.get("skip"):
        a, b = map(float, p["keep"])
        a, b = max(0.0, a), min(total, b, a + 36)
        p.update(keep=[a, b], peak=min(max(float(p["peak"]), a + 1.0), b - 0.3))
    return p


def make(clip_id: str | None = None) -> Path | None:
    from clipper.nsfw import scan
    cands = candidates()
    if clip_id:
        cands = [c for c in cands if c["id"] == clip_id] or [{"id": clip_id, "url": f"https://clips.twitch.tv/{clip_id}",
                                                               "broadcaster_name": "", "title": "", "view_count": 0}]
    used = load("used_clips.json", [])
    for c in cands[:8]:
        used.append(c["id"])
        save("used_clips.json", used)  # tried once = never retried, so no clip is ever posted twice
        folder = WORK / "clips" / c["id"]
        folder.mkdir(parents=True, exist_ok=True)
        print(f"- {c['broadcaster_name']}: {c['title']} ({c['view_count']} views)")
        src = folder / "src.mp4"
        if not src.exists():
            run([sys.executable, "-m", "yt_dlp", "-q", "-f", "b[height<=1080]/b", "-o", src, c["url"]])
        nude = scan(src)
        if nude["fail"] or nude["review"]:
            print(f"  skip: {nude['fail'] or nude['review']}")
            continue
        ws = words(src, prompt=c["broadcaster_name"])
        said = " ".join(w["text"] for w in ws)
        bad = safety.slur(said) or safety.tv_broadcast(c["title"])
        if bad:
            print(f"  skip: {bad}")
            continue
        global CAM
        CAM = facecam(src, c.get("login", ""))
        print(f"  facecam: {CAM}")
        p = plan(c, folder, src, ws)
        if p.get("skip"):
            print(f"  skip: {p['skip']}")
            continue
        if any(safety.slur(p[k]) for k in ("hook", "context", "react", "payoff", "title")):
            continue
        out = render(c, folder, src, ws, p)
        save_meta(folder, c, p)
        return out
    print("no usable clip right now")
    return None


def render(c: dict, folder: Path, src: Path, ws: list[dict], p: dict) -> Path:
    a, b = p["keep"]
    pk = p["peak"]
    hit = min(pk + 0.9, b)
    vo = {k: folder / f"vo_{k}.wav" for k in ("hook", "context", "react", "payoff")}
    for k, f in vo.items():
        tts([{"text": p[k], "mood": {"hook": "excited", "context": "calm", "react": "shocked", "payoff": "curious"}[k]}], f)
    segs, events, G = [], [], 0.0  # G = where the next segment starts in the final video

    def vo_words(k, at):
        return [dict(w, start=w["start"] + at, end=w["end"] + at) for w in words(vo[k], script=p[k])]

    def add(path, d, src_range=None, speed=1.0, vo_key=None):
        nonlocal G
        if src_range:
            s0, s1 = src_range
            events.extend(dict(w, start=G + (w["start"] - s0) / speed, end=G + (w["end"] - s0) / speed)
                          for w in ws if s0 <= w["start"] < s1)
        if vo_key:
            events.extend(dict(w, vo=True) for w in vo_words(vo_key, G))
        segs.append(path)
        G += d

    d = freeze(src, pk, vo["hook"], folder / "s1.mp4", 1.12, 1.3)
    slam = {"kind": "slam", "text": p["slam"], "start": 0.0, "end": d, "y": CAM_H if CAM else SLAM_Y}
    add(folder / "s1.mp4", d, vo_key="hook")
    lead = max(a, pk - 0.25)
    if lead - a > 0.5:
        add(folder / "s2.mp4", play(src, a, lead, folder / "s2.mp4", vo=vo["context"], duck=dur(vo["context"]) + 0.2),
            (a, lead), vo_key="context")
    add(folder / "s3.mp4", play(src, lead, hit, folder / "s3.mp4", z=1.3), (lead, hit))
    add(folder / "s4.mp4", freeze(src, hit, vo["react"], folder / "s4.mp4", 1.3, 1.55), vo_key="react")
    r0 = max(a, pk - 1.4)
    add(folder / "s5.mp4", play(src, r0, hit, folder / "s5.mp4", z=1.45, speed=0.6))  # replay: no repeat captions
    if b - hit > 1.0:
        add(folder / "s6.mp4", play(src, hit, b, folder / "s6.mp4"), (hit, b))
    add(folder / "s7.mp4", freeze(src, b - 0.05, vo["payoff"], folder / "s7.mp4", 1.0, 1.12), vo_key="payoff")
    if G > 58.5:
        raise RuntimeError(f"too long ({G:.1f} s)")

    (folder / "list.txt").write_text("".join(f"file '{s.name}'\n" for s in segs), encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "joined.mp4"], cwd=folder)
    spans = [(w["start"], w["end"]) for w in events if w.get("vo")]
    clip_w = [w for w in events if not w.get("vo") and not any(s - 0.1 < w["end"] and w["start"] < e + 0.1 for s, e in spans)]
    vo_w = [w for w in events if w.get("vo")]
    subs = ass([slam, {"kind": "words", "words": vo_w, "y": CAP_Y, "color": VO_COLOR},
                {"kind": "words", "words": clip_w, "y": CAP_Y, "color": CLIP_COLOR}], folder / "subs.ass")
    return burn(folder / "joined.mp4", subs, folder / "final.mp4", bleep_words=clip_w)


def save_meta(folder: Path, c: dict, p: dict) -> None:
    import json
    desc = f"{p['context']}\n\nOriginal stream: {c['broadcaster_name']} on Twitch ({c.get('url', '')})\n\n#shorts #twitch"
    (folder / "meta.json").write_text(json.dumps({"title": p["title"], "description": desc, "plan": p, "clip": c,
                                                  "status": "ready"}, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]:
        print(make(sys.argv[2] if len(sys.argv) > 2 else None))
