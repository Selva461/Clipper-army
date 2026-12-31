"""New story format (Avles said yes 15 Dec to the research report "What makes story Shorts go viral").
One complete story per Short, 160-178 s, voice at about 280 words a minute, the title spoken as line 1, written as
scenes (dialogue, exact details), a punchline ending, then the channel's Verdict host gives a short opinion.
  a  Plot Twist Daily  everyday drama, 1 in 4 is "Two sides" (same fight told by both people)
  b  Peak Stream       revenge and rule loopholes
  c  ChatClipIt        group-chat drama: the chat fills the screen message by message, one voice per person
Two-stage writing (Avles's method): the model first picks an angle, a hook pattern and 3 beats, then writes the
story from those beats only. Banned words and short drafts go back for a rewrite.
  python v2/v3.py a|b|c [n]   -> v2/work/<dir>_v3/<nnn>/final.mp4 + meta.json
"""
from __future__ import annotations

import json
import random
import re
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core import FONTS, H, W, WORK, dur, line_words, llm, load, run, safety, save, tts_start, unlabel
from story import CH, GOSSIP_STYLE, KINDS, audio_track, card, render, speed_of
from bgsat import montage

V2 = Path(__file__).parent
TEMPO = 1.5           # Kokoro is clean at 1.1x; ffmpeg's atempo then speeds it up without changing the pitch
TEMPO_MIN = 1.15      # slowest speed-up for short stories: ~225 wpm (1.5 measured 291 wpm on 20 Dec)
TARGET_MIN_S = 155    # storycraft's target starts at 155 s (rules.TARGET_SECONDS)
MIN_S, MAX_S = 140, 178.5  # YouTube Shorts end at 3:00; Instagram shows Reels over 3 min only to followers
BANNED = ["delve", "furthermore", "moreover", "in conclusion", "unlock", "game-changer", "game changer",
          "revolutionize", "elevate", "embark", "tapestry", "landscape", "crucial", "pivotal",
          "in today's digital age"]
HOOKS = ["first-person conflict with one shocking, specific detail (may stop mid-sentence with ...)",
         "AskReddit-style question, then one person's answer told as their story",
         "a clever rule loophole someone used fairly", "a scary or rude person who turns out kind"]
# one named host per channel: tells the story and gives a short verdict in their own voice and opinion
# 27-28 Dec: Rex was am_michael and Jules af_nicole (Kokoro's whispery headphone voice); every channel now speaks
# story.CH[ch]["voice_style"] ("clean"), see tts.py
# 28 Dec: each host speaks in the channel's one voice (story.CH[ch]["voice"]); Peak Stream's host was Rex (male) and
# is now Roxy, because the channel's voice is Bella (female) and the host tells the story in first person
HOSTS = {"a": {"name": "Maya", "sex": "f", "voice": CH["a"].get("voice", "af_heart"), "take": "warm, fair, a little sarcastic"},
         "b": {"name": "Roxy", "sex": "f", "voice": CH["b"].get("voice", "am_fenrir"), "take": "blunt, loves a clever comeback"},
         "c": {"name": "Jules", "sex": "f", "voice": CH["c"].get("voice", "af_bella"), "take": "playful, calls out drama queens"}}
TOPICS = {"a": KINDS + ["a family that always favoured the golden child", "a relative who demanded something huge",
                        "a wedding or in-law blowup", "a money fight between siblings"],
          "b": ["a petty revenge on a rude neighbour", "malicious compliance at work", "a school rule loophole",
                "a landlord who got outsmarted", "a cheating ex who got exposed", "a work rule used fairly against "
                "a bad boss", "a contest or exam loophole", "a HOA that met its match"],
          "c": ["a family group chat where a secret slips out", "roommates arguing over a bill", "a friend group "
                "planning a trip that falls apart", "a wedding group chat meltdown", "coworkers covering a shift",
                "siblings planning a surprise party that goes wrong"]}
# chat cast voices, best-graded first (27 Dec: am_adam F+, af_river D and af_sky C- out; was
# f: af_bella af_sarah af_sky af_nova af_river, m: am_adam am_echo am_eric am_liam am_onyx)
VOICES = {"f": ["af_bella", "af_sarah", "af_kore", "af_aoede", "af_nova"],
          "m": ["am_puck", "am_michael", "am_fenrir", "am_eric", "am_liam"]}

RULES = """Writing rules (stage 2, the human rewrite):
- Contractions, short spoken sentences (most under 15 words; dialogue can run longer), present-tense dialogue.
- At least 6 lines of quoted dialogue and at least 3 exact details (money amounts, ages, places, times).
- A new turn or reveal every 40 to 50 words. One rhetorical question somewhere in the middle.
- Show actions, never explain feelings ("I realized I'd let fear..." is banned).
- Use only the 3 planned beats: no random new plot turns.
- Never use these words: delve, furthermore, moreover, in conclusion, unlock, game-changer, revolutionize,
  elevate, embark, tapestry, landscape, crucial, pivotal, "in today's digital age".
- Read it aloud in your head and rewrite any sentence that sounds like a blog post.
- Original fiction only: invented first names, no real people, brands or viral posts. No slurs, no sex, no
  self-harm, no child abuse, violence stays off-screen.
- Proper sentence casing. Each sentence gets a mood: calm, excited, shocked, sad, angry, suspense, funny, curious.
- Never use stock lines like "you won't believe", "wait for it", "plot twist", "stay tuned", "like and subscribe".""" + "\n- " + GOSSIP_STYLE.replace("\n", " ")

STORY = """You write one complete original story for a short-video story channel.
Stage 1 (plan): pick an angle and the hook pattern you were given, then write 3 beats: setup conflict, turn, payoff.
Stage 2 (write): write the full story from those beats, first person, the narrator is {sex}.
Length: 780 to 850 words in "lines" (this is read in under 3 minutes at a fast pace). Count them.
"title": 70 to 110 characters, first person, one shocking specific detail (or the AskReddit question). It is read
aloud as the very first line, so "lines" must NOT repeat it; lines start right after the title.
The last line is a punchline of under 10 words that lands the payoff. Never end on a question.
{extra}
"verdict": the host {host} ({take}) gives their opinion in 1 or 2 sentences, under 25 words, starting "Verdict:".
{rules}
Reply with JSON only: {{"angle": "...", "beats": ["...", "...", "..."], "title": "...", "alt_titles": ["...", "..."],
 "lines": [{{"text": "one sentence", "mood": "..."}}], "verdict": "Verdict: ..."}}"""

TWO_SIDES = ("Format: TWO SIDES. The same fight told twice: first by person A (about 400 words), then the line "
             "'Now here's her side.' or 'Now here's his side.', then person B (about 400 words) with details A "
             "left out. In this format only, the last line is 'So... who's wrong?'.")

CHAT = """You write one original group-chat drama for a short-video channel. The story is told only through the
messages of a group chat, which appear on screen one by one and are read aloud, each person in their own voice.
Stage 1 (plan): pick an angle and 3 beats: setup conflict, turn, payoff.
Stage 2 (write): 3 to 5 people, invented first names, one of them is "me" (the person whose phone we see).
45 to 70 messages, 620 to 720 words in total (read in under 3 minutes at a fast pace). Count them.
Messages are short like real texts, but in full words (no emoji, no "lol"-only lines), each with a mood.
"title": 70 to 110 characters, first person, one shocking specific detail. It is read aloud first.
"group": the chat's name (max 24 characters). The last message is a punchline under 10 words.
"verdict": the host {host} ({take}) gives their opinion in 1 or 2 sentences, under 25 words, starting "Verdict:".
{rules}
Reply with JSON only: {{"angle": "...", "beats": ["...", "...", "..."], "title": "...", "alt_titles": ["...", "..."],
 "group": "...", "cast": [{{"name": "Me", "sex": "f"}}, {{"name": "...", "sex": "m"}}],
 "messages": [{{"from": "...", "text": "...", "mood": "..."}}], "verdict": "Verdict: ..."}}"""


def count(s: dict) -> int:
    return sum(len(x["text"].split()) for x in s.get("lines") or s.get("messages") or [])


def problems(s: dict, low: int) -> list[str]:
    body = " ".join(x["text"] for x in s.get("lines") or s.get("messages") or []) + " " + s.get("title", "")
    out = [f"it is only {count(s)} words; it must be at least {low}: add scenes, dialogue and detail"] \
        if count(s) < low else []
    used = [b for b in BANNED if re.search(rf"\b{re.escape(b)}\b", body, re.I)]
    if used:
        out.append(f"remove these banned words: {', '.join(used)}")
    if safety.slur(body):
        out.append("remove the slur")
    return out


def mood_of(t: str) -> str:
    return "suspense" if t.endswith("...") else "excited" if t.endswith("!") else "curious" if t.endswith("?") else "calm"


SC_WORDS = (630, 700)  # 155-171 s at 245 wpm: inside storycraft's 155-180 s target with room for the verdict


def keep_title(script: str, title: str) -> str:
    """Line 1 must be the plan's title word for word; free models reword it on every rewrite (17 Dec: 9 of 12 FIX)."""
    rows = script.strip().splitlines()
    if rows and rows[0].strip() != title:
        rows = rows[1:] if (rows[0].strip() and len(rows[0].split()) <= 22 and not rows[0].rstrip().endswith(".")) else rows
        rows = [title] + rows
    return "\n".join(rows)


def polish(plan, script, report, ask, tries: int = 4):
    """storycraft's own rewrite loop, plus the mechanical guards free models need (17 Dec diagnosis): the title stays
    line 1 and never names the final twist, the length stays in SC_WORDS, and banned words are asked out."""
    from storycraft import writer
    from storycraft.rules import BANNED_PHRASES
    lo, hi = SC_WORDS
    twist = [w.lower() for w in plan.get("final_twist_words", [])]
    if any(w in plan["title"].lower() for w in twist):  # pick a planned hook that hides the twist, if there is one
        plan["title"] = next((h for h in plan.get("alt_hooks", []) if not any(w in h.lower() for w in twist)),
                             plan["title"])
    title = plan["title"]
    for i in range(tries + 1):
        script = keep_title(script, title)
        n = len(script.split())
        if not lo <= n <= hi:  # fix length first: an over-long script is an automatic FIX
            script = keep_title(ask(f"{'Cut' if n > hi else 'Expand'} this story script to {lo}-{hi} words "
                                    f"(it is {n}). Keep line 1 exactly, the plot, every twist and the last line. "
                                    f"Reply with the full script only.\n\n{script}"), title)
        report = writer.check(script, ask, plan)
        if report.verdict == "PASS" or i == tries:  # the last rewrite is always checked before returning
            break
        script = ask(writer.REWRITE_PROMPT.format(problems=writer._problems(report) +
                                                  f"\n- Keep it {lo}-{hi} words and keep line 1 exactly: {title}"
                                                  f"\n- Never use these words: {', '.join(BANNED_PHRASES)}",
                                                  script=script))
    return plan, script, report


def write_storycraft(ch: str, done: list[str]) -> dict | None:
    """Plot Twist Daily / Peak Stream: the storycraft playbook writer (Avles approved 16 Dec). It plans, writes,
    checks and rewrites; only a PASS story is used. The host's verdict is added after the story's last line."""
    import storycraft
    host, topic = HOSTS[ch], random.choice(TOPICS[ch])
    # free models wrap the title line in markdown (**Title**), which the checker rightly reads as a different line 1
    ask = lambda p: re.sub(r"^\s*(?:#+\s*)?\*\*(.+?)\*\*\s*$", r"\1", llm("", p, max_tokens=4000, raw=True), flags=re.M)
    name = {"a": "Plot Twist Daily (everyday drama)", "b": "Peak Stream (revenge and rule loopholes)"}[ch]
    try:
        plan, script, report = storycraft.write_story(f"{name}. Narrator is {'female' if host['sex'] == 'f' else 'male'}. "
                                                      f"Don't repeat: {'; '.join(done[-15:]) or 'none'}", topic, ask,
                                                      max_rewrites=0)
    except (ValueError, RuntimeError) as e:  # no valid plan after the retry: skip this story
        print(f"  storycraft: {e}")
        return None
    try:
        plan, script, report = polish(plan, script, report, ask)
    except RuntimeError as e:  # every free model busy (Gemini 503 + Groq limit): skip, the next run tries again
        print(f"  storycraft: {e}"[:200])
        return None
    if report.verdict != "PASS":
        print(f"  storycraft held a story ({report.verdict}, {report.total}/24): {plan.get('title')}")
        print("    " + "; ".join(f"{c.item}: {c.note}" for c in report.hard_fails))
        return None
    rows = [r.strip() for r in script.splitlines() if r.strip()]
    body = [t for r in rows[1:] for t in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'])", r) if t.strip()]
    v = llm(f"You are {host['name']}, a story-channel host: {host['take']}.",
            'Give your verdict on this story in 1 or 2 sentences, under 25 words, starting "Verdict:". '
            'Reply with JSON only: {"verdict": "..."}\n\n' + script, max_tokens=300)
    return {"title": unlabel(plan["title"]).replace("\u2011", "-").replace("\u2013", "-"), "alt_titles": plan.get("alt_hooks", []), "beats": plan.get("beats"),
            "lines": [{"text": t, "mood": mood_of(t)} for t in body], "verdict": v["verdict"],
            "topic": topic, "hook": "storycraft", "format": "story",
            "storycraft": {"plan": plan, "script": script, "report": report.text(), "score": report.total}}


def write(ch: str, done: list[str]) -> dict | None:
    if ch in ("a", "b"):
        import fastcraft  # 17 Dec: stories banked by the daily batch writer (2-4 AI calls per 3), oldest first
        s = fastcraft.take(ch)
        if s:
            return s
        # one slow-path try only: it can spend ~20-57 AI calls and Groq's free plan allows 100 requests a day (17 Dec)
        return write_storycraft(ch, done)
    host = HOSTS[ch]
    topic, hook = random.choice(TOPICS[ch]), random.choice(HOOKS)
    two = ch == "a" and random.random() < 0.25
    if ch == "c":
        system, low = CHAT.format(host=host["name"], take=host["take"], rules=RULES), 560
    else:
        system, low = STORY.format(sex="female" if host["sex"] == "f" else "male", host=host["name"],
                                   take=host["take"], rules=RULES, extra=TWO_SIDES if two else ""), 660
    ask = (f"Topic seed: {topic}. Hook pattern: {hook}. Titles already used, don't repeat their plot: "
           f"{'; '.join(done[-30:]) or 'none yet'}")
    s = llm(system, ask, max_tokens=4000)
    key = "messages" if ch == "c" else "lines"
    for _ in range(3):  # too short: keep everything but the ending and have the model write the middle onward again
        if count(s) >= low or len(s.get(key) or []) < 6:
            break
        keep = s[key][:-max(2, len(s[key]) // 4)]
        more = llm(system, ask + f"\n\nHere is the {'chat' if ch == 'c' else 'story'} so far, ending mid-way. "
                   f"Continue it from exactly where it stops with about {low - count({key: keep}) + 120} more words "
                   f"(more back-and-forth, reactions and exact details) through the turn and payoff to the punchline. "
                   f'Reply with JSON only: {{"{key}": [...the NEW items only...], "verdict": "Verdict: ..."}}\n'
                   + json.dumps({key: keep}, ensure_ascii=False), max_tokens=4000)
        if more.get(key):
            s = dict(s, **{key: keep + more[key]}, verdict=more.get("verdict") or s.get("verdict"))
    for _ in range(3):  # send it back with what's wrong, at most 3 times (Groq tends to write short)
        p = problems(s, low)
        if not p:
            break
        print(f"  rewrite: {'; '.join(p)}")
        s = llm(system, ask + "\n\nYour draft had problems: " + "; ".join(p) +
                ". Fix them and return the full JSON again.\nDraft: " + json.dumps(s, ensure_ascii=False),
                max_tokens=4000)
    if problems(s, low):
        print(f"  story dropped: {'; '.join(problems(s, low))}")
        return None
    s["title"] = s["title"].replace("\u2011", "-").replace("\u2013", "-")  # card font lacks these dashes
    s.update(topic=topic, hook=hook, format="chat" if ch == "c" else ("two_sides" if two else "story"))
    return s


def end_mark(t: str) -> str:
    t = t.strip()
    return t if re.search(r"[.!?…]$", t) else t + "."


def lines_for(ch: str, s: dict) -> list[dict]:
    """Everything that is spoken, in order: title (host), the story or chat, then the verdict (host)."""
    host = HOSTS[ch]
    first = [{"text": end_mark(s["title"]), "mood": "curious", "voice": host["voice"], "who": "title"}]
    last = [{"text": end_mark(s["verdict"]), "mood": "calm", "voice": host["voice"], "who": "verdict"}]
    if ch != "c":
        return first + [dict(ln, voice=host["voice"], who="story") for ln in s["lines"]] + last
    sex = {c["name"]: c.get("sex", "f") for c in s["cast"]}
    pool = {k: [v for v in vs if v != host["voice"]] for k, vs in VOICES.items()}
    random.shuffle(pool["f"]), random.shuffle(pool["m"])
    voice = {}
    for name, sx in sex.items():
        voice[name] = pool.get(sx, pool["f"]).pop(0) if pool.get(sx, pool["f"]) else random.choice(VOICES["m"])
    return first + [{"text": m["text"], "mood": m.get("mood", "calm"), "voice": voice.get(m["from"], VOICES["m"][0]),
                     "who": m["from"]} for m in s["messages"]] + last


def tempo_for(raw: float) -> float:
    """The atempo that lands a voice-over of `raw` seconds in the Shorts window: TEMPO when that already fits,
    slower (down to TEMPO_MIN) when a short story would end under TARGET_MIN_S, faster when it would pass 176 s.
    20 Dec: a fixed floor of 1.5 turned ~600-word stories into 125-131 s videos, under MIN_S, and they were skipped."""
    target = min(max(raw / TEMPO, TARGET_MIN_S), 176.0)  # 176: never over 3:00 with the outro pad
    return max(raw / target, TEMPO_MIN)


def speed_up(folder: Path, tempo: float) -> float:
    """vo.wav -> faster vo.wav (pitch kept), line spans scaled to match."""
    raw = folder / "vo_raw.wav"
    (folder / "vo.wav").replace(raw)
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", f"atempo={tempo:.4f}", folder / "vo.wav"])
    spans = json.loads((folder / "vo.json").read_text(encoding="utf-8"))
    (folder / "vo.json").write_text(json.dumps([{k: round(v / tempo, 3) for k, v in sp.items()} for sp in spans]),
                                    encoding="utf-8")
    return dur(folder / "vo.wav")


# ---------- group-chat look (our own design: not a copy of any messaging app) ----------
BG, PANEL, ME, THEM, INK, SUB = (17, 19, 28), (28, 31, 44), (255, 196, 61), (44, 48, 66), (245, 246, 250), (150, 156, 180)
NAME_COLORS = [(255, 122, 122), (110, 200, 255), (150, 230, 140), (210, 150, 255), (255, 170, 90)]


def _font(name: str, size: int):
    return ImageFont.truetype(str(next(FONTS.glob(f"{name}*.ttf"))), size)


def _wrap(d: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            out.append(cur)
            cur = w
    return out + [cur]


def chat_frames(s: dict, spoken: list[dict], spans: list[dict], folder: Path, title_end: float) -> list[tuple]:
    """One PNG per new message (the newest at the bottom, older ones scroll up). Returns [(png, start)]."""
    f_msg, f_name, f_head, f_sub = _font("Montserrat-ExtraBold", 44), _font("Montserrat-Black", 30), _font("Archivo", 50), _font("Montserrat-ExtraBold", 30)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    me = next((c["name"] for c in s["cast"] if c["name"].lower() == "me"), s["cast"][0]["name"])
    colors = {c["name"]: NAME_COLORS[i % len(NAME_COLORS)] for i, c in enumerate(s["cast"])}
    bubbles = []  # (who, wrapped lines, height)
    frames = []
    top, bottom = 300, H - 230
    for i, (ln, sp) in enumerate(zip(spoken, spans)):
        if ln["who"] in ("title", "verdict"):
            continue
        lines = _wrap(tmp, safety.mask(ln["text"]) if hasattr(safety, "mask") else ln["text"], f_msg, 700)
        h = len(lines) * 56 + 44 + (0 if ln["who"] == me else 40)
        bubbles.append((ln["who"], lines, h))
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        y = bottom
        for who, wl, bh in reversed(bubbles):  # newest first, going up
            y -= bh + 22
            if y + bh < top:
                break
            bw = max(d.textlength(x, font=f_msg) for x in wl) + 60
            mine = who == me
            x0 = W - 60 - bw if mine else 60
            d.rounded_rectangle((x0, y, x0 + bw, y + bh), 34, fill=ME if mine else THEM)
            ty = y + 22
            if not mine:
                d.text((x0 + 30, ty - 4), who, font=f_name, fill=colors.get(who, SUB))
                ty += 40
            for x in wl:
                d.text((x0 + 30, ty), x, font=f_msg, fill=(25, 22, 10) if mine else INK)
                ty += 56
        d.rectangle((0, 0, W, 260), fill=PANEL)  # header drawn last so scrolled bubbles slide under it
        d.text((W // 2, 120), s.get("group", "Group chat")[:24], font=f_head, fill=INK, anchor="mm")
        d.text((W // 2, 190), f"{len(s['cast'])} people", font=f_sub, fill=SUB, anchor="mm")
        d.rectangle((0, H - 200, W, H), fill=PANEL)
        d.rounded_rectangle((60, H - 160, W - 60, H - 70), 45, fill=THEM)
        d.text((100, H - 115), "Message", font=f_sub, fill=SUB, anchor="lm")
        p = folder / f"f{len(frames):03d}.png"
        img.save(p)
        frames.append((p, max(sp["start"] - 0.05, title_end)))
    return frames


def render_chat(ch: str, folder: Path, s: dict, spoken: list[dict]) -> Path:
    spans = json.loads((folder / "vo.json").read_text(encoding="utf-8"))
    d = dur(folder / "vo.wav")
    title_end = spans[0]["end"] + 0.1
    card(s["title"], folder / "card.png")
    frames = chat_frames(s, spoken, spans, folder, title_end)
    # title card over the chat's first frame, then each frame until the next message
    first = Image.new("RGB", (W, H), BG)
    first.paste(Image.open(folder / "card.png").convert("RGB"), ((W - Image.open(folder / "card.png").width) // 2, 700))
    first.save(folder / "f_title.png")
    seq = [("f_title.png", title_end)] + [(p.name, (frames[i + 1][1] if i + 1 < len(frames) else d + 0.6) - t)
                                          for i, (p, t) in enumerate(frames)]
    seq[0] = ("f_title.png", frames[0][1] if frames else d)
    lst = "".join(f"file '{n}'\nduration {max(t, 0.04):.3f}\n" for n, t in seq) + f"file '{seq[-1][0]}'\n"
    (folder / "frames.txt").write_text(lst, encoding="utf-8")
    verdict = next(ln for ln, sp in zip(spoken, spans) if ln["who"] == "verdict")
    vs = spans[spoken.index(verdict)]
    from core import ass
    ass([{"kind": "slam", "text": "VERDICT", "start": vs["start"], "end": d + 0.6, "y": 900}], folder / "subs.ass")
    fonts = Path(__import__("os").path.relpath(V2 / "fonts", folder)).as_posix()
    audio = audio_track(CH[ch], folder, {"title": s["title"], "lines": [{"text": x["text"], "mood": x["mood"]}
                                                                    for x in spoken]})
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "frames.txt", "-i", audio,
         "-filter_complex", f"[0:v]fps=30,ass=subs.ass:fontsdir={fonts},format=yuv420p[v];"
         "[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,volume=4.8dB,alimiter=limit=0.89[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{d + 0.6:.2f}", "-c:v", "h264_nvenc", "-preset", "p1", "-b:v", "6M",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "final.mp4"], cwd=folder)
    for p in folder.glob("f*.png"):
        p.unlink()
    if audio != "vo.wav":
        (folder / audio).unlink(missing_ok=True)
    return folder / "final.mp4"


def meta(folder: Path, ch: str, s: dict, secs: float) -> None:
    c = CH[ch]
    bg = "" if ch == "c" else ("\nBackground: Pixabay clips." if ch == "a" and c.get("bg_mode") != "one"
                               else f"\nBackground: {c['credit']}.")
    desc = (f"{s['title']}\n\nAn original story written for this channel (fiction). Voices are AI-generated."
            f"{bg}\n\n#shorts {c['tag']}")
    m = {"title": s["title"][:100], "alt_titles": s.get("alt_titles", []), "kind": "v3", "format": s["format"],
         "host": HOSTS[ch]["name"], "topic": s["topic"], "hook": s["hook"], "beats": s.get("beats"),
         "seconds": round(secs, 1), "status": "ready", "description": desc,
         "pinned_comment": "Was the verdict right?"}
    (folder / "meta.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    sc = s.pop("storycraft", None)
    (folder / "story.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    if sc:  # what the pre-post check reads again (post.py)
        (folder / "plan.json").write_text(json.dumps(sc["plan"], indent=1, ensure_ascii=False), encoding="utf-8")
        (folder / "story.txt").write_text(sc["script"], encoding="utf-8")
        (folder / "report.txt").write_text(sc["report"], encoding="utf-8")


def make(ch: str, n: int = 1) -> list[Path]:
    done = load(f"v3_{ch}.json", [])
    return render_stories(ch, [s for s in (write(ch, [d["title"] for d in done]) for _ in range(n)) if s])


def render_stories(ch: str, stories: list[dict]) -> list[Path]:
    """Voice and render already-written stories (from write() or the fastcraft bank) into new numbered folders.
    No AI call happens here, so rendering never waits on a model's rate limit."""
    if not stories:
        return []
    t0, c = time.perf_counter(), CH[ch]
    log = f"v3_{ch}.json"
    done = load(log, [])
    base = WORK / f"{c['dir']}_v3"
    jobs, plan = [], []
    # number after the highest folder on disk, never reuse one: counting the log reused 004 and overwrote a
    # finished video on 20 Dec (skipped stories leave folders the log doesn't count)
    top = max([int(p.name) for p in base.glob("[0-9][0-9][0-9]")] + [0])
    for i, s in enumerate(stories):
        f = base / f"{top + i + 1:03d}"
        f.mkdir(parents=True, exist_ok=False)
        (f / "vo.json").unlink(missing_ok=True)
        spoken = lines_for(ch, s)
        clean = c.get("voice_style") == "clean"
        jobs.append({"voice": HOSTS[ch]["voice"], "speed": speed_of(HOSTS[ch]["voice"]) if clean else 1.1,
                     "out": f / "vo.wav", "pause": 0.5,
                     "style": c.get("voice_style", "old"),
                     "lines": [{"text": x["text"], "mood": x["mood"], "voice": x["voice"]} for x in spoken]})
        plan.append((f, s, spoken))
    proc = tts_start(jobs)
    if proc.wait():
        raise RuntimeError(f"voice failed: {proc.stderr.read().decode(errors='replace')[-800:]}")
    outs = []
    for f, s, spoken in plan:
        raw = dur(f / "vo.wav")
        secs = speed_up(f, tempo_for(raw))
        if secs < MIN_S:
            print(f"  skip {f.name}: {secs:.0f} s is under {MIN_S} s")
            continue
        if ch == "c":
            out = render_chat(ch, f, s, spoken)
        else:
            lines = [{"text": x["text"], "mood": x["mood"]} for x in spoken]
            # Plot Twist Daily tests the satisfying-clip montage; Peak Stream keeps its gameplay (A/B, research change 10)
            # 27 Dec: Plot Twist Daily's montage only while its bg_mode isn't "one" (render makes the one background)
            bg = montage(secs + 1, f / "bg.mp4") if ch == "a" and c.get("bg_mode") != "one" else None
            out = render(c, f, {"title": s["title"], "lines": lines}, per_cap=1, bg=bg)
            if bg:
                bg.unlink()
        meta(f, ch, s, dur(out))
        done.append({"n": int(f.name), "title": s["title"]})
        outs.append(out)
        wpm = sum(len(x["text"].split()) for x in spoken) / secs * 60
        print(f"  {f.name}: {dur(out):.0f} s, {wpm:.0f} wpm, {s['format']}: {s['title']}")
    save(log, done)
    print(f"  {len(outs)} videos in {time.perf_counter() - t0:.0f}s")
    return outs


if __name__ == "__main__":
    make(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
