"""Asks Gemini to rate finished videos, always with the same question, before they are posted.

    python rate.py build/all/emperors/film_x/final.mp4 [more.mp4 ...]     two ratings each, by default
    python rate.py --table                                                every rating so far, newest question first

It sends the video file itself, so nothing has to be public. Each rating is a new conversation that knows nothing of earlier scores or of
any target. QUESTION is the measuring stick: changing a word of it starts a new series (`sheet`), because the scores no longer compare.
Needs GEMINI_API_KEY in the environment or in a .env file above this folder. The free plan is enough; Google may use what is sent on it.
"""
import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = "https://generativelanguage.googleapis.com"
MODEL = "gemini-3.8-flash"
RATINGS = HERE / "build" / "ratings"
PARTS = ["first_2_seconds", "story", "animation", "camera", "who_is_who", "captions", "sound", "ending", "overall"]
QUESTION = """Watch this animated history video with its sound. It was made for YouTube by a small channel. A viewer sees it between other videos and can leave at any second.

Score each part from 1 to 10, in half points if needed. Use the whole scale: 1 is unwatchable, 5 is an average upload, 7 is good, 9 is as good as the best animated history videos on YouTube, 10 could not be better. Do not flatter and do not be harsh for effect: score what is in the video.

first_2_seconds: would a stranger stay?
story: is it clear, does it build up, does it answer what it asks?
animation: do people and things move and act as the words say?
camera: framing, cuts, variety.
who_is_who: can you always tell the sides and the main people apart?
captions: can the words on screen be read, and do they help?
sound: voice, music and effects.
ending: is it satisfying, and does it stop at the right moment?
overall: the video as a whole, not an average.

Also give: seen, what is on screen at 1 second, in the middle and in the last second; worst, the 4 weakest moments, each with its time and what exactly is wrong; fixes, the 3 changes that would raise the overall score most, the most important first; keep, 2 things that work."""

TEXTS = {"type": "ARRAY", "items": {"type": "STRING"}}
SHAPE = {"type": "OBJECT", "required": [*PARTS, "seen", "worst", "fixes", "keep"],
         "properties": {**{p: {"type": "NUMBER"} for p in PARTS}, "seen": TEXTS, "worst": TEXTS, "fixes": TEXTS, "keep": TEXTS}}
SHEET = hashlib.sha1(f"{MODEL}{QUESTION}{json.dumps(SHAPE)}".encode()).hexdigest()[:8]


def key():
    """The Gemini key, from the environment or the nearest .env above this folder. It is never printed."""
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    for folder in HERE.parents:
        env = folder / ".env"
        for line in env.read_text(encoding="utf-8-sig").splitlines() if env.is_file() else []:
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY" and value.strip():
                return value.strip().strip("\"'")
    sys.exit("no GEMINI_API_KEY in the environment or in a .env file above this folder")


def call(method, url, data=None, headers=None, tries=5):
    """(answer body, answer headers). Waits and asks again when Gemini is busy or the per-minute limit is reached."""
    for n in range(tries):
        if hasattr(data, "seek"):
            data.seek(0)
        req = urllib.request.Request(url, data=data, method=method, headers={"x-goog-api-key": key(), **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return r.read(), r.headers
        except urllib.error.HTTPError as e:
            said = e.read().decode(errors="replace")       # looked through whole: "PerDay" comes late in it
            if e.code not in (429, 500, 503) or "PerDay" in said or n == tries - 1:
                raise RuntimeError(f"Gemini answered {e.code}{' (daily limit reached)' if 'PerDay' in said else ''}: {said[:600]}") from None
            time.sleep(30 * (n + 1))


def upload(path):
    """Send the video. Google deletes it after 48 hours; `rate` deletes it right after the last rating."""
    size = path.stat().st_size
    _, head = call("POST", f"{API}/upload/v1beta/files", json.dumps({"file": {"display_name": "video"}}).encode(),
                   {"X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start", "X-Goog-Upload-Header-Content-Length": str(size),
                    "X-Goog-Upload-Header-Content-Type": "video/mp4", "Content-Type": "application/json"})
    with path.open("rb") as f:
        body, _ = call("POST", head["X-Goog-Upload-URL"], f, {"Content-Length": str(size), "X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"})
    file = json.loads(body)["file"]
    for _ in range(120):
        if file["state"] == "ACTIVE":
            return file
        if file["state"] != "PROCESSING":
            break
        time.sleep(5)
        file = json.loads(call("GET", f"{API}/v1beta/{file['name']}")[0])
    raise RuntimeError(f"Gemini could not read {path}: {file['state']}")


def seconds(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout)


def ask(file, fps):
    """One rating, in a conversation of its own."""
    body = {"contents": [{"role": "user", "parts": [{"fileData": {"mimeType": "video/mp4", "fileUri": file["uri"]}, "videoMetadata": {"fps": fps}}, {"text": QUESTION}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseSchema": SHAPE}}
    answer = json.loads(call("POST", f"{API}/v1beta/models/{MODEL}:generateContent", json.dumps(body).encode(), {"Content-Type": "application/json"})[0])
    try:
        said = json.loads("".join(p.get("text", "") for p in answer["candidates"][0]["content"]["parts"] if not p.get("thought")))
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        raise RuntimeError(f"no rating in Gemini's answer: {json.dumps(answer)[:600]}") from e
    if not all(isinstance(said.get(p), (int, float)) and 1 <= said[p] <= 10 for p in PARTS):
        raise RuntimeError(f"scores missing or off the scale: {said}")
    return said


def name_of(path):
    return path.parent.name if path.stem == "final" else path.stem


def rate(path, times):
    """Rate one video `times` times and keep every answer in build/ratings, under the fingerprint of the file."""
    print_ = hashlib.sha1(path.read_bytes()).hexdigest()[:8]
    fps = 4 if seconds(path) <= 90 else 2                               # fast cuts need more than Gemini's one picture a second
    out = RATINGS / f"{name_of(path)}_{print_}_{SHEET}.json"
    said = json.loads(out.read_text(encoding="utf-8"))["ratings"] if out.exists() else []
    file = upload(path)
    try:
        for _ in range(times):                                          # kept one by one: the daily limit may stop the next
            said.append(ask(file, fps))
            RATINGS.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(dict(video=name_of(path), file=print_, sheet=SHEET, model=MODEL, at=time.time(), ratings=said), indent=1, ensure_ascii=False), encoding="utf-8")
    finally:
        call("DELETE", f"{API}/v1beta/{file['name']}")
    return out


def table():
    """One line per video file: the middle score of its ratings, and how far apart the overall scores were."""
    rows = [json.loads(f.read_text(encoding="utf-8")) for f in RATINGS.glob("*.json")]
    lines = [f"{'video':38}{'file':10}{'sheet':10}{'n':>2} " + "".join(f"{p[:9]:>10}" for p in PARTS) + "  spread"]
    for r in sorted(rows, key=lambda r: (r["sheet"] != SHEET, -r["at"])):
        got = r["ratings"]
        over = [g["overall"] for g in got]
        lines.append(f"{r['video'][:37]:38}{r['file']:10}{r['sheet']:10}{len(got):>2} " + "".join(f"{statistics.median(g[p] for g in got):>10g}" for p in PARTS) + f"{max(over) - min(over):>8g}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", nargs="*", type=Path)
    ap.add_argument("--times", type=int, default=2)
    ap.add_argument("--table", action="store_true")
    a = ap.parse_args()
    if not a.videos and not a.table:
        ap.error("name a video, or use --table")
    for v in a.videos:
        out = rate(v, a.times)
        for g in json.loads(out.read_text(encoding="utf-8"))["ratings"][-a.times:]:
            print(json.dumps(g, indent=1, ensure_ascii=False))
    print(table())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
