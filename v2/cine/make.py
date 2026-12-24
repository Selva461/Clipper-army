"""One command from script to finished videos. Uses no AI calls, so a new battle costs only the writing of its episode file.

    python make.py zama                      long film, thumbnail, captions and every Short, placed where the factory finds them
    python make.py zama --only long          just the long film
    python make.py zama --only zama_elephants     just one Short
    python make.py zama --list               what would be made

Everything is resumable: after a shutdown, run the same command again and only the missing scenes are drawn.
Nothing is posted from here. The factory holds each new Emperors video until it gets an OK.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import atlas_layers  # noqa: E402
import casting  # noqa: E402
import render  # noqa: E402
import sound  # noqa: E402

WORK = Path(os.environ.get("CINE_WORK", HERE.parent / "work"))
VOICE_NOTE = "Narration voice is AI-generated (Kokoro). Battle scenes are a 3D reconstruction. Music and sound made for this channel."


def stamp(t):
    m, s = divmod(int(t), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def chapters(episode, scenes):
    starts, _ = sound.timeline(scenes)
    rows = [(0.0, episode.COLD_OPEN)] + [(t, s["name"]) for s, t in zip(scenes, starts) if s["kind"] == "chapter"]
    return "Chapters\n" + "\n".join(f"{stamp(t)} {name}" for t, name in rows)


def long_text(episode, scenes):
    return "\n\n".join([episode.BLURB, chapters(episode, scenes), "Sources\n" + episode.SOURCES, atlas_layers.CREDIT, VOICE_NOTE, episode.TAGS]) + "\n"


def short_text(episode, short):
    said = " ".join(episode.SEGMENTS[i][1] for i in short["scenes"])
    lead = said if len(said) <= 420 else said[: said.rfind(".", 0, 420) + 1]
    return "\n\n".join([lead, "The full battle is on the channel.", "Sources\n" + episode.SOURCES, VOICE_NOTE, "#shorts " + episode.TAGS]) + "\n"


def join(files, wav, seconds, out):
    """Scenes are already encoded alike, so they are joined without touching the picture again."""
    lst, part = out.with_suffix(".txt"), out.with_suffix(".part.mp4")
    lst.write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in files), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{seconds:.3f}", "-movflags", "+faststart", str(part)], check=True)
    os.replace(part, out)
    lst.unlink()


def recipe(files, texts):
    h = hashlib.sha1((HERE / "sound.py").read_bytes() + json.dumps(texts).encode())
    for f in files:
        h.update(f.with_suffix(".id").read_bytes())
    return h.hexdigest()


def finish(files, job, episode, folder, meta, cover=None, was=None):
    """Picture + sound + captions + meta.json. meta.json goes last: the factory only looks at folders that have one.
    `was`: the same meta with its former description. A video finished with that one only gets the new text, its file stays untouched."""
    folder.mkdir(parents=True, exist_ok=True)
    texts, final, mark = [t for _, t in episode.SEGMENTS], folder / "final.mp4", folder / "recipe.id"
    now = recipe(files, [texts, meta])
    if final.exists() and mark.exists() and mark.read_text() == now:
        return print("up to date:", folder, flush=True)
    if was and final.exists() and mark.exists() and mark.read_text() == recipe(files, [texts, was]):
        note = folder / "meta.json"
        note.write_text(json.dumps({**json.loads(note.read_text(encoding="utf-8")), **meta}, indent=1, ensure_ascii=False), encoding="utf-8")
        mark.write_text(now)
        return print("new description:", folder, flush=True)
    wav = render.BUILD / f"{folder.name}.wav"
    spoken, seconds = sound.build(job["scenes"], texts, wav, job["battle"])
    join(files, wav, seconds, final)
    sound.srt(spoken, folder / "captions.srt")
    if cover:
        cover(folder / "cover.jpg")
    old = folder / "meta.json"
    kept = json.loads(old.read_text(encoding="utf-8")) if old.exists() else {}          # never lose a record of a post
    old.write_text(json.dumps({**kept, **meta, "seconds": round(seconds, 1)}, indent=1, ensure_ascii=False), encoding="utf-8")
    mark.write_text(now)
    wav.unlink()
    print("ready:", final, round(seconds, 1), "s", round(final.stat().st_size / 1e6, 1), "MB", flush=True)


def thumbnail(ep_name, episode, out, which=0):
    """Cover: a battle's `which`th poster (the last one if it has fewer), or its big words over one scene if it has none."""
    posters, job = casting.POSTERS.get(ep_name), render.make_job(ep_name, "film", (1280, 720))
    if posters:
        hero, phase, words, at = posters[min(which, len(posters) - 1)]
        k = next(i for i, s in enumerate(job["scenes"]) if s["kind"] == "battle" and s["phase"] == phase)
        job["scenes"][k]["poster"] = dict(hero=hero, words=words, at=at)
        os.replace(render.stills(job, [(k, 1.0)], render.BUILD / ep_name / "thumb")[0], out)
        return
    k, sec = casting.THUMBS.get(ep_name) or next((i, 5.0) for i, (vis, _) in enumerate(episode.SEGMENTS) if vis[0] == "battle")
    job["scenes"][k]["thumb"] = [[t, size, "#%02x%02x%02x" % tuple(c)] for t, size, c in episode.THUMB["lines"]]
    os.replace(render.stills(job, [(k, sec)], render.BUILD / ep_name / "thumb")[0], out)


def frame_size(w, h, quality):
    return (w, h) if quality == "film" else (w // 2, h // 2)


def make_long(ep_name, episode, quality):
    job = render.make_job(ep_name, quality, frame_size(1920, 1080, quality))
    files = render.render(job, render.BUILD / ep_name / "scenes")
    meta = dict(title=episode.TITLE, description=long_text(episode, job["scenes"]), kind="battle", format="film3d", episode=ep_name)
    finish(files, job, episode, WORK / "emperors_long" / f"film_{ep_name}", meta, lambda out: thumbnail(ep_name, episode, out, 1))


def make_brief(ep_name, episode, quality):
    """3 to 5 minutes, wide. Nearly all its scenes are the long film's own files, so there is little left to draw."""
    title, picks = casting.BRIEFS[ep_name]
    full = render.make_job(ep_name, quality, frame_size(1920, 1080, quality))
    job, root = render.brief_of(full, picks), render.BUILD / ep_name
    files = render.render(full, root / "scenes", set(picks[:-1]))
    last = render.render(job, root / "brief", {len(picks) - 1})[-1]
    text = "\n\n".join([episode.BLURB.split("\n\n")[0], "Sources\n" + episode.SOURCES, VOICE_NOTE, episode.TAGS]) + "\n"
    meta = dict(title=title, description=text, kind="battle", format="film3d", episode=ep_name)
    first, rest = text.split("\n\n", 1)
    was = {**meta, "description": f"{first}\n\nThe full story is on the channel.\n\n{rest}"}       # until 24 Dec 2026 it promised a long film that may not be there yet
    finish([files[i] for i in picks[:-1]] + [last], job, episode, WORK / "emperors_long" / f"film_{ep_name}_brief", meta, lambda out: thumbnail(ep_name, episode, out), was)


def make_short(ep_name, episode, short, quality):
    job = render.make_job(ep_name, quality, frame_size(1080, 1920, quality), short["name"])
    files = render.render(job, render.BUILD / ep_name / short["name"])
    episode, scenes = render.asked(ep_name, episode, short["name"])
    short = {**short, "scenes": scenes}
    meta = dict(title=short["title"], description=short_text(episode, short), hook=short["hook"], kind="battle", format="film3d", episode=ep_name)
    finish(files, job, episode, WORK / "emperors" / f"film_{short['name']}", meta)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    ap.add_argument("--only", help="'long', 'brief', 'shorts', 'covers' (new covers for wide videos that are finished) or the name of one Short")
    ap.add_argument("--quality", default="film", choices=("film", "draft"), help="draft = half size, fast, for checking only")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.quality == "draft" and "CINE_WORK" not in os.environ:
        sys.exit("draft videos must not reach the posting folders: set CINE_WORK to a scratch folder first")
    episode = render.load(a.episode)
    shorts = render.shorts_of(a.episode, episode)
    if a.list:
        return print("\n".join((["long: " + episode.TITLE] if getattr(episode, "LONG", True) else []) + (["brief: " + casting.BRIEFS[a.episode][0]] if a.episode in casting.BRIEFS else []) + [f"{s['name']}: {s['title']}" for s in shorts]))
    if a.only == "brief" and a.episode not in casting.BRIEFS:
        sys.exit(f"{a.episode} has no brief: line")
    if a.only == "covers":
        for which, end in enumerate(("_brief", "")):
            folder = WORK / "emperors_long" / f"film_{a.episode}{end}"
            if (folder / "meta.json").exists():
                thumbnail(a.episode, episode, folder / "cover.jpg", which)
                print("new cover:", folder / "cover.jpg", flush=True)
        return
    if a.only not in (None, "long", "brief", "shorts"):
        shorts = [s for s in shorts if s["name"] == a.only]
        if not shorts:
            sys.exit(f"no Short called {a.only}; see --list")
    if a.only not in ("long", "brief"):                                 # Shorts first: they are quick and feed the daily slots
        for s in shorts:
            make_short(a.episode, episode, s, a.quality)
    if a.only in (None, "long") and getattr(episode, "LONG", True):
        make_long(a.episode, episode, a.quality)
    if a.only in (None, "brief") and a.episode in casting.BRIEFS:
        make_brief(a.episode, episode, a.quality)


if __name__ == "__main__":
    main()
