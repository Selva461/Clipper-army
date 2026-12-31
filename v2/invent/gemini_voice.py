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


def ask(text, lang, voice, tries=3):
    body = json.dumps({"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": STYLE[lang]}}]}],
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
                why = f"{model}: {e.code} {e.read().decode(errors='replace')[:4000]}"
                if e.code == 429:
                    print(why, flush=True)                              # the second model's answer would hide this one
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
    """Split one reading into its lines. The cuts are the pauses that are long and that leave every line about as long as its text says."""
    gaps, size = silences(wav), np.array([len(VOWELS.findall(s)) + 1.0 for s in lines])
    if len(gaps) < len(lines) - 1:
        raise RuntimeError(f"{len(lines)} lines but only {len(gaps)} pauses in the reading")
    talk = np.concatenate([[0], np.cumsum([b - a for a, b in gaps])])                         # silence passed by the time each gap ends
    speech = len(wav) - talk[-1]
    want = size / size.sum() * speech
    longest = max((b - a for a, b in gaps), default=1)
    ends = [(a, b, a - talk[i]) for i, (a, b) in enumerate(gaps)] + [(len(wav), len(wav), speech)]     # where a line may end, on the clock of speech alone
    best = {-1: (0.0, [])}                                                                     # gap that ended the last line: (cost, cuts)
    for n, w in enumerate(want):
        step = {}
        for prev, (cost, cuts) in best.items():
            since = 0 if prev < 0 else ends[prev][2]
            for j in range(prev + 1, len(ends)):
                if (j == len(ends) - 1) != (n == len(want) - 1):
                    continue
                a, b, at = ends[j]
                c = cost + ((at - since - w) / w) ** 2 + (0 if j == len(ends) - 1 else 0.6 * (1 - (b - a) / longest))
                if j not in step or c < step[j][0]:
                    step[j] = (c, cuts + [j])
        best = step
    cuts = best[len(ends) - 1][1]
    starts = [0] + [ends[j][1] for j in cuts[:-1]]
    return [wav[s:ends[j][0]] for s, j in zip(starts, cuts)]


def read(lines, lang, voice):
    """One sound per line. The whole reading is kept on disk, so asking again for the same words costs nothing."""
    text = "\n\n".join(lines)
    f = HERE / "build" / "voice" / ("gemini-" + hashlib.sha1(f"{voice}|{STYLE[lang]}|{text}".encode()).hexdigest()[:16] + ".wav")
    if not f.exists():
        sound, model = ask(text, lang, voice)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(sound)
        print(f"  {voice}: read by {model}", flush=True)
    wav, sr = sf.read(io.BytesIO(f.read_bytes()), dtype="float32")
    if sr != SR:
        raise RuntimeError(f"the reading is at {sr} Hz, not {SR}")
    return cut(wav, lines)
