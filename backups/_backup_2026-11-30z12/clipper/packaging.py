"""Packaging: title + thumbnail/cover + caption, chosen TOGETHER (Creator Cloning / MrBeast rule: the
title and thumbnail ARE the idea, so they must not say the same thing twice).

  title      from the hook options: streamer named in the first 5 words (CLIP DROP), <= 60 characters so
             the Shorts feed doesn't cut it, cut at a word boundary, never mid-word.
  cover text 3-5 big words that ADD to the title instead of repeating it: chat's own top reaction,
             the crowd's clip count, the last words the streamer said, or "<name> LOST IT" by moment type.
  cover      the best frame around the reaction (biggest face + sharpest, OpenCV's built-in face finder),
             text in the top safe zone (Instagram covers the top 14% and bottom 35% with buttons).
             YouTube gets it as the custom thumbnail; Instagram's API only takes a frame time, so the
             reel cover is that same frame (cover_ms).
  caption    Instagram: first line = the hook (works before "more"), then a SEND line, because sends per
             reach is Instagram's top signal for reaching non-followers (Mosseri).
"""
from __future__ import annotations

import re
from pathlib import Path

W, H = 1080, 1920
STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "at", "is", "it", "this", "that", "for", "with",
        "his", "her", "their", "he", "she", "they", "was", "be", "by", "from", "as", "just", "so"}
TYPE_LINE = {"funny": "{N} LOST IT", "rage": "{N} SNAPPED", "shock": "{N} DIDN'T SEE IT COMING", "hype": "CHAT WENT WILD",
             "fail": "IT WENT WRONG", "sad": "IT WENT WRONG", "wholesome": "{N} WAS NOT READY", "reaction": "{N}'S FACE",
             "cringe": "THE SILENCE AFTER"}
SEND_LINE = {"funny": "Send this to the friend who laughs exactly like this 😭", "hype": "Send this to someone who'd lose it too",
             "fail": "Send this to someone who needs to see this", "shock": "Send this to someone who won't believe it",
             "rage": "Send this to the friend who rages like this", "wholesome": "Send this to someone who needs a smile"}


def _content(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9']+", (text or "").lower()) if w not in STOP and len(w) > 1}


def fit_title(text: str, who: str, short: str, limit: int = 60) -> str:
    from .styles import names_streamer
    t = re.sub(r"\s+", " ", text).strip()
    if who and not names_streamer(who, " ".join(t.split()[:2])):  # name FIRST: search-style title (30 Nov)
        t = f"{short}: {t}"
    if len(t) > limit:
        t = re.sub(r"\s*\([^)]*\)\s*$", "", t)  # drop a trailing "(37 people clipped it)" first
    if len(t) > limit:
        cut = t[:limit + 1].rsplit(" ", 1)[0].rstrip(",:;-–")
        t = cut if len(cut) >= 20 else t[:limit]
    return t


def cover_candidates(m: dict, short: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    said = m.get("chat_said") or (m.get("radar") or {}).get("chat_said") or []
    from .safety import slur
    for item in said[:4]:
        msg = item[0] if isinstance(item, (list, tuple)) else (item or {}).get("text")
        msg = re.sub(r"[^\w' !?]", "", str(msg or "")).strip()
        if msg and 1 <= len(msg.split()) <= 4 and not slur(msg) and len(msg) <= 22:
            out.append((msg.upper(), "chat"))
    fame = m.get("fame") or {}
    if int(fame.get("clips") or 0) >= 3:
        out.append((f"{int(fame['clips'])} PEOPLE CLIPPED THIS", "number"))
    q = (m.get("quote") or "").strip().strip('"')
    if q and len(q.split()) >= 3 and ("lip-sync" in (m.get("hook_source") or "") or m.get("quote_checked")):
        tail = " ".join(q.split()[-4:]).strip(" ,.")
        out.append((f'"{tail.upper()}"', "quote"))
    tl = TYPE_LINE.get(m.get("type") or "")
    if tl:
        out.append((tl.replace("{N}", short.upper()), "type"))
    return out


def pick_pair(hook_opts: list[dict], m: dict) -> dict:
    who = (m.get("streamer") or "").strip()
    short = who.split()[0] if who else ""
    if short.lower() == "ishowspeed":
        short = "Speed"
    titles = []
    for o in hook_opts[:6] or [{"text": m.get("hook") or f"{short} {m.get('type') or 'stream'} moment", "score": 0}]:
        t = fit_title(o["text"], who, short)
        if t not in [x["title"] for x in titles]:
            titles.append({"title": t, "score": o.get("score", 0), "cut": len(o["text"]) > len(t) + 2})
    covers = cover_candidates(m, short)
    best = None
    for ti in titles:
        tw = _content(ti["title"])
        for text, src in covers or [("", "none")]:
            cw = _content(text)
            overlap = len(tw & cw)
            n = len(text.split())
            sc = ti["score"] - 2.0 * overlap + (1.0 if src == "chat" else 0.5 if src == "number" else 0) \
                + (0.5 if 2 <= n <= 5 else -0.5 if text else -2) - (0.5 if ti["cut"] else 0)
            if best is None or sc > best["score"]:
                best = {"title": ti["title"], "cover_text": text, "cover_source": src, "score": round(sc, 2),
                        "overlap": sorted(tw & cw)}
    best["title_options"] = [t["title"] for t in titles]
    best["cover_options"] = [c[0] for c in covers]
    return best


FAMILIES = {  # from your "Combined Reels Research" caption library, only the families that fit stream clips
    "pov": "POV: you were in {short}'s chat when this happened",
    "loop": "Blink, and you missed it.",
    "plot": "This was not the plan.",
}
# Not used on purpose: "comment X / fight me in comments" (Instagram doesn't recommend comment bait),
# "wait for it / watch till the end" (generic, and the clip ends on the reaction anyway),
# save bait (for tutorials, not clips), "No context needed." (a repeated template line, dropped 30 Nov).


def ig_caption(hook: str, m: dict, credit_and_tags: str, *, alt: str | None = None, idx: int = 0) -> tuple[str, str]:
    """Search line + one context line + ONE call to action (send) + credit + 3-5 hashtags. Returns (caption, family).
    Line 1 is what someone would search: the streamer's name first, plain words, under 80 characters
    (Gemini + Meta research, 30 Nov). It must NOT repeat the on-screen hook, so it uses another hook
    option when there is one."""
    who = (m.get("streamer") or "").strip()
    short = "Speed" if who.lower().startswith("ishowspeed") else (who.split()[0] if who else "the streamer")
    from .styles import names_streamer
    first = (alt if alt and alt.strip().lower() != (hook or "").strip().lower() else hook or "").strip()
    if who and first and not names_streamer(who, " ".join(first.split()[:2])):
        first = f"{short}: {first}"
    if len(first) > 79:
        first = first[:80].rsplit(" ", 1)[0].rstrip(",:;-–")
    fam = list(FAMILIES)[idx % len(FAMILIES)]
    line2 = FAMILIES[fam].format(short=short)
    send = SEND_LINE.get(m.get("type") or "", "Send this to someone who has to see this")
    return f"{first}\n{line2}\n\n{send}\n\n{cap_tags(credit_and_tags)}".strip(), fam


def cap_tags(text: str, most: int = 5) -> str:
    """Keep only the first `most` hashtags (research: 3-5 relevant ones, never 30)."""
    seen: list[str] = []

    def keep(m):
        seen.append(m.group())
        return m.group() if len(seen) <= most else ""
    return re.sub(r"[ \t]{2,}", " ", re.sub(r"#\w+", keep, text or "")).strip()


# ------------------------------------------------------------------------------ cover
def best_frame(video: Path, around: float, span: tuple[float, float] = (-0.6, 1.4)) -> tuple[float, "object"]:
    import cv2
    from .media import read_frames
    start = max(0.0, around + span[0])
    times, frames = read_frames(video, 8, 540, start=start, duration=span[1] - span[0], gray=False)
    if not len(frames):
        raise ValueError("no frames")
    face = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    best, bt, bs = None, float(times[0]), -1.0
    for t, f in zip(times, frames):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        sharp = float(cv2.Laplacian(g, cv2.CV_64F).var())
        faces = face.detectMultiScale(g, 1.15, 5, minSize=(40, 40)) if not face.empty() else []
        area = max((w * h for (_, _, w, h) in faces), default=0) / (g.shape[0] * g.shape[1])
        s = area * 400 + min(sharp, 800) / 100
        if s > bs:
            best, bt, bs = f, float(t), s
    return bt, best


def make_cover(video: Path, t_react: float, text: str, out: Path) -> float:
    """Writes a 1080x1920 JPEG cover; returns the chosen frame time (for Instagram's cover_ms)."""
    from PIL import Image, ImageDraw, ImageFont
    from .media import save_frame
    from .styles import font_file
    try:
        t, _ = best_frame(video, t_react)
    except Exception:
        t = t_react
    tmp = out.with_suffix(".raw.jpg")
    save_frame(video, t, tmp, width=W)
    img = Image.open(tmp).convert("RGB").resize((W, H))
    tmp.unlink(missing_ok=True)
    if text:
        d = ImageDraw.Draw(img, "RGBA")
        ff = font_file("montserrat_black")
        size = 120
        words = text.split()
        while True:
            font = ImageFont.truetype(str(ff), size) if ff else ImageFont.load_default()
            lines, cur = [], ""
            for w in words:  # wrap to 900 px
                trial = f"{cur} {w}".strip()
                if d.textlength(trial, font=font) <= 900 or not cur:
                    cur = trial
                else:
                    lines.append(cur); cur = w
            lines.append(cur)
            if (len(lines) <= 3 and max(d.textlength(x, font=font) for x in lines) <= 940) or size <= 56 or not ff:
                break
            size -= 8
        lh = int(size * 1.12)
        y0 = int(H * 0.16)
        d.rectangle([0, y0 - 30, W, y0 + lh * len(lines) + 30], fill=(0, 0, 0, 150))
        for i, ln in enumerate(lines):
            w = d.textlength(ln, font=font)
            col = (255, 214, 0) if i == len(lines) - 1 and len(lines) > 1 else (255, 255, 255)
            d.text(((W - w) / 2, y0 + i * lh), ln, font=font, fill=col, stroke_width=max(4, size // 14),
                   stroke_fill=(0, 0, 0))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=90)
    return round(t, 2)
