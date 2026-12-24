"""Gemini watches the finished file (free key, nothing public). Three steps, each a new conversation:

    faults   every fault with its time, by area, and a yes/no answer for every past mistake
    confirm  only if that found something serious: the few seconds around it again, many pictures a second
    rate     the unchanged question of cine/rate.py, so scores compare with every earlier rating

Why confirm: video models are weak at judging motion and physics and sometimes report things that are not there (TRAVL 2025,
Physion-Eval 2026). A fault stops a video only when a second look at the very moment agrees."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

RATE = Path(__file__).resolve().parents[1] / "cine" / "rate.py"
AROUND = 2.0                                      # seconds before and after a fault in the second look
CLOSE = 12                                        # pictures a second in the second look
AROUND_WORDS, CLOSE_WORDS = 6.0, 4                # is the voice about something else than the picture: whole sentences, fewer pictures
WORDS = {"story", "narration", "pictures match words"}    # areas that need the longer look
EYES = ("gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-3-flash-preview")   # steps 2 and 3, first one that answers.
#   The free plan gives each model 20 questions a day, so the scoring model of rate.py is kept for scores only
CLIPS = 8                                         # second looks in one call (Gemini takes at most 10 videos)

AREAS = {
    "opening": "first 2 seconds: is there action or a question that makes a stranger stay?",
    "story": "clear, each step follows from the one before, builds up, answers its question, right ending",
    "narration": "voice clear, natural, right names, good pace, no missing or repeated words",
    "pictures match words": "what is said is seen at that moment",
    "character animation": "weight, steps that match the ground, bodies that bend and follow through, faces that act",
    "motion": "smooth, no jumps, jitter, sudden speed changes or things passing through each other",
    "camera": "main thing easy to see, no shaking, no blocked view, no aimless drifting",
    "transitions": "cuts and wipes smooth, no confusing jumps in place or direction",
    "who is who": "sides and main people easy to tell apart",
    "captions": "readable, in time, inside the picture, not over faces, spelled right",
    "music and effects": "never cover the voice, fit the mood, hits land with the picture",
    "look": "light, colour, sharpness, broken models, flicker, holes",
}
FAULTS = """You check animated videos before they are published. Watch and listen to all of it.

List every real fault you can see or hear, at most 12, the worst first. For each: at, the second it happens; area, one of the areas below; what, what exactly is wrong, in one plain sentence that someone who has not seen the video understands; question, a yes/no question that would find the same fault in any other video, without names or places from this one, where yes means the fault is there; severity: 1 small, only an expert notices; 2 a normal viewer notices; 3 a normal viewer would stop watching or it looks broken. Only report what is really there. An empty list is a good answer. A simple cartoon look is chosen on purpose and is not a fault.

Areas:
{areas}

Then answer each of these questions about the whole video with yes, no or unsure; for yes give the second (at) where it is clearest, otherwise -1:
{lessons}

Also give asked: the question or promise in the opening, and answered: how the video answers it, or an empty text if it does not."""
CONFIRM = """Each clip below is a few seconds from one animated video, followed by a claim about it. First describe in a few words what really happens in the clip, then say whether the claim is true: yes, no or unsure. Many of the claims are wrong, so judge only by what you see and hear."""

TEXT, NUMBER = {"type": "STRING"}, {"type": "NUMBER"}
SAID = {"type": "STRING", "enum": ["yes", "no", "unsure"]}


def rows(fields: dict) -> dict:
    return {"type": "ARRAY", "items": {"type": "OBJECT", "required": list(fields), "properties": fields}}


FAULT_SHAPE = {"type": "OBJECT", "required": ["faults", "lessons", "asked", "answered"], "properties": {
    "faults": rows({"at": NUMBER, "area": {"type": "STRING", "enum": list(AREAS)}, "what": TEXT, "question": TEXT, "severity": {"type": "INTEGER"}}),
    "lessons": rows({"id": TEXT, "seen": SAID, "at": NUMBER}), "asked": TEXT, "answered": TEXT}}
CONFIRM_SHAPE = {"type": "OBJECT", "required": ["clips"], "properties": {"clips": rows({"clip": {"type": "INTEGER"}, "really": TEXT, "true": SAID})}}


class Busy(RuntimeError):
    """Gemini could not answer now (limit reached or an outage). The video waits; this says nothing about the video."""


def rater():
    spec = importlib.util.spec_from_file_location("cine_rate", RATE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Gemini:
    """One uploaded video and the questions about it. Use as `with Gemini(path, seconds) as g:`; the file is deleted after."""

    def __init__(self, path: Path, seconds: float):
        self.path, self.seconds, self.api = path, seconds, rater()

    def __enter__(self):
        try:
            self.file = self.api.upload(self.path)
        except (RuntimeError, OSError, SystemExit) as e:                        # SystemExit: rate.py found no key
            raise Busy(str(e)) from e
        return self

    def __exit__(self, *_):
        try:
            self.api.call("DELETE", f"{self.api.API}/v1beta/{self.file['name']}")
        except (RuntimeError, OSError) as e:
            print(f"  Gemini deletes {self.file['name']} by itself in 48 hours ({str(e)[:80]})")

    @property
    def fps(self) -> float:
        return 4 if self.seconds <= 90 else 2 if self.seconds <= 400 else 1

    def rate(self) -> dict:
        try:
            return self.api.ask(self.file, 4 if self.seconds <= 90 else 2)      # as in rate.py, or the scores would not compare
        except (RuntimeError, OSError) as e:
            raise Busy(str(e)) from e

    def _ask(self, parts: list[dict], shape: dict) -> dict:
        body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": shape, "temperature": 0}}
        why = []
        for model in EYES:
            try:
                answer = json.loads(self.api.call("POST", f"{self.api.API}/v1beta/models/{model}:generateContent", json.dumps(body).encode(),
                                                  {"Content-Type": "application/json"}, tries=1)[0])
                return json.loads("".join(p.get("text", "") for p in answer["candidates"][0]["content"]["parts"] if not p.get("thought")))
            except (RuntimeError, OSError, KeyError, IndexError, ValueError) as e:
                why.append(f"{model} {type(e).__name__}: {' '.join(str(e).split())[:120]}")
        raise Busy("; ".join(why))

    def _video(self, fps: float, start: float | None = None, end: float | None = None) -> dict:
        cut = {} if start is None else {"startOffset": f"{start:.2f}s", "endOffset": f"{end:.2f}s"}
        return {"fileData": {"mimeType": "video/mp4", "fileUri": self.file["uri"]}, "videoMetadata": {"fps": fps, **cut}}

    def faults(self, lessons: list[dict]) -> dict:
        text = FAULTS.format(areas="\n".join(f"- {k}: {v}" for k, v in AREAS.items()), lessons="\n".join(f"- {x['id']}: {x['ask']}" for x in lessons) or "(none)")
        got = self._ask([self._video(self.fps), {"text": text}], FAULT_SHAPE)
        got["faults"] = [f for f in got["faults"] if 0 <= f["at"] <= self.seconds + 1]       # a time outside the video is made up
        return got

    def confirm(self, claims: list[dict]) -> list[bool]:
        """claims: [{at, claim, words}]. True where a close look at that moment agrees; words: it is about what is said."""
        out = []
        for k in range(0, len(claims), CLIPS):
            some, parts = claims[k:k + CLIPS], [{"text": CONFIRM}]
            for n, c in enumerate(some, 1):
                reach, fps = (AROUND_WORDS, CLOSE_WORDS) if c["words"] else (AROUND, CLOSE)
                a = min(max(0.0, c["at"] - reach), max(0.0, self.seconds - 2 * reach))
                parts += [{"text": f"Clip {n}:"}, self._video(fps, a, min(self.seconds, a + 2 * reach)), {"text": f"Claim {n}: {c['claim']}"}]
            said = {c["clip"]: c["true"] for c in self._ask(parts, CONFIRM_SHAPE)["clips"]}
            out += [said.get(n) == "yes" for n in range(1, len(some) + 1)]
        return out
