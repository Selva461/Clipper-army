"""Reads a whole script aloud with Gemini's speech model, then cuts the reading into its lines.

One request per script and voice: the free plan allows few requests a day, and a script read in one breath sounds like one person
telling one story. Google may use what is sent on the free plan, so only scripts meant for the public go here.
"""
import base64
import hashlib
import io
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")          # the second one when the first has no requests left today
SR = 24000
STYLE = {"ta": "A young storyteller from Chennai telling a friend something amazing. Everyday spoken Tamil, never a newsreader. Smiling, curious, lively and quick; "
               "voice goes up at questions, drops for secrets, real surprise at the surprises. A clear half-second pause between paragraphs."}
MOST_JOINED, MOST_SKIPPED = 4, 7                                        # phrases said in one breath, pauses inside one phrase
QUIET_S = 0.14                                                          # a silence this long may be the gap between two lines
VOWELS = re.compile(r"[\u0B85-\u0B94\u0B95-\u0BB9](?!\u0BCD)")


def key():
    """The Gemini key, from the environment or the nearest .env above this folder. It is never printed."""
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    for folder in HERE.parents:
        env = folder / ".env"
        for line in env.read_text(encoding="utf-8-sig").splitlines() if env.is_file() else []:
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY" and value.strip():
                return value.strip().strip("'\"")
    raise RuntimeError("no GEMINI_API_KEY in the environment or in a .env file above this folder")


def ask(parts, voice, tries=3):
    """One reading of all parts, each a text and the way to say it."""
    body = json.dumps({"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}} for text, style in parts]}],
                       "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}}}).encode()
    why = ""
    for model in MODELS:
        for wait in range(tries):
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", body, {"Content-Type": "application/json", "x-goog-api-key": key()})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    answer = json.load(r)
                part = next((p for c in answer.get("candidates", []) for p in c.get("content", {}).get("parts", []) if "inlineData" in p), None)
                if part:
                    return base64.b64decode(part["inlineData"]["data"]), model
                why = f"{model} sent no sound"
            except urllib.error.HTTPError as e:
                why = f"{model}: {e.code} {e.read().decode(errors='replace')[:400]}"
                if e.code == 429:
                    break
                if e.code not in (500, 502, 503, 504):
                    raise RuntimeError(why) from None
            time.sleep(8 * (wait + 1))
    raise RuntimeError(why)


def silences(wav, floor=0.012):
    """(start, end) in samples of every quiet stretch inside the reading, longest gaps between lines included."""
    step = SR // 100
    level = np.array([np.abs(wav[i:i + step]).max() for i in range(0, len(wav), step)])
    quiet = np.flatnonzero(np.diff(np.concatenate([[0], (level < floor).astype(int), [0]])))
    return [(a * step, b * step) for a, b in zip(quiet[::2], quiet[1::2]) if (b - a) * step >= QUIET_S * SR and a > 0 and b < len(level)]


def cut(wav, lines):
    """Split one reading into its lines.

    A reader may rush from one line into the next and stop longest in the middle of a line, so the length of a pause proves little.
    Instead every phrase between two punctuation marks is matched to the sound between two pauses, and the match that fits best as a whole wins.
    """
    phrases = [(p, i) for i, line in enumerate(lines) for p in re.findall(r"[^,.!?]+[,.!?]*", line) if p.strip()]
    line_ends = {k for k in range(len(phrases)) if k == len(phrases) - 1 or phrases[k][1] != phrases[k + 1][1]}
    size = np.concatenate([[0], np.cumsum([len(VOWELS.findall(p)) + 0.5 for p, _ in phrases])])
    gaps = silences(wav)
    if len(gaps) < len(lines) - 1:
        raise RuntimeError(f"{len(lines)} lines but only {len(gaps)} pauses in the reading")
    pause = np.array([0.0] + [(b - a) / SR for a, b in gaps] + [0.0])
    end = np.array([0] + [a for a, _ in gaps] + [len(wav)]) / SR                              # point j: the j-th pause; the first and last are the edges
    start = np.array([0] + [b for _, b in gaps] + [len(wav)]) / SR
    quiet = np.concatenate([[0], np.cumsum(pause)])
    rate = size[-1] / (len(wav) / SR - pause.sum())
    best = {(0, 0): (0.0, None)}                                                              # (phrases said, pause reached): (cost, where it came from)
    for said in range(len(phrases)):
        for at in range(len(end) - 1):
            if (said, at) not in best:
                continue
            cost = best[said, at][0]
            for to in range(said + 1, min(said + MOST_JOINED, len(phrases)) + 1):
                if any(k in line_ends for k in range(said, to - 1)):
                    break
                joined = sum(0.25 if phrases[k][0].rstrip()[-1] == "," else 0.7 for k in range(said, to - 1))         # no pause at a comma is common, at a full stop rare
                for j in range(at + 1, min(at + MOST_SKIPPED, len(end))):
                    if (to == len(phrases)) != (j == len(end) - 1):
                        continue
                    skipped = quiet[j] - quiet[at + 1]                                        # pauses inside this stretch that no mark explains
                    spoken = end[j] - start[at] - skipped
                    c = cost + joined + 2.5 * skipped + 2 * np.log(max(spoken, 0.05) * rate / (size[to] - size[said])) ** 2
                    if (to, j) not in best or c < best[to, j][0]:
                        best[to, j] = (c, (said, at))
    spot = (len(phrases), len(end) - 1)
    if spot not in best:
        raise RuntimeError("the pauses in the reading don't fit the script")
    points = []
    while spot != (0, 0):
        points.append(spot)
        spot = best[spot][1]
    cuts = [j for said, j in reversed(points) if said - 1 in line_ends]
    starts = [0] + [round(start[j] * SR) for j in cuts[:-1]]
    return [wav[a:round(end[j] * SR)] for a, j in zip(starts, cuts)]


def read(lines, lang, voice):
    """One sound per line. The whole reading is kept on disk, so asking again for the same words costs nothing."""
    text = "\n\n".join(lines)
    f = HERE / "build" / "voice" / ("gemini-" + hashlib.sha1(f"{voice}|{STYLE[lang]}|{text}".encode()).hexdigest()[:16] + ".wav")
    if not f.exists():
        sound, model = ask([(text, STYLE[lang])], voice)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(sound)
        print(f"  {voice}: read by {model}", flush=True)
    wav, sr = sf.read(io.BytesIO(f.read_bytes()), dtype="float32")
    if sr != SR:
        raise RuntimeError(f"the reading is at {sr} Hz, not {SR}")
    return cut(wav, lines)
