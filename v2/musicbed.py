"""Quiet background music for the story channels (28 Dec, Avles: "simple background music that does not interfere with
the concentration of the playable audio ... something different than others"). NOT installed until he picks a style.

Every bed is composed fresh by code for each video (seeded by the video, so a re-render sounds the same): key, tempo,
chord order and pattern change from video to video, so it never loops audibly and the channels don't sound alike.
Instruments are real recordings from VS Chamber Orchestra Community Edition (CC0, the film-sound package's
orchestra folder; credit "Orchestra samples: VS Chamber Orchestra Community Edition by Versilian Studios" welcome),
or pure code synthesis for the "tick" style. No vocals, no lead melody.
Styles:
  tiptoe   sneaky pizzicato strings (violin + cello plucks), light and mischievous
  harp     soft harp arpeggios over a faint viola pad, gentle
  pulse    low cello spiccato pulse, double-bass drones, a soft timpani at chord changes: tension
  tick     code-made: muted pluck, soft sub bass, quiet clock-like ticks
The bed reacts to the story: it thins out to a faint low drone for the beat before each reveal (a "shocked" line)
and through the reveal, then comes back; it fades out at the end. It sits about 18 LU under the voice, with a dip
where speech is clearest (2-4 kHz) and gentle ducking from the voice itself.
  python v2/musicbed.py <style> <vo.wav> <lines.json> <out.wav> [seed]
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
_HERE = Path(__file__).resolve().parent
# the film-sound package's CC0 folder: it installs to v2\cine\orchestra (one copy, shared with the Emperors score)
ORCH = next((p for p in (_HERE / "cine" / "orchestra", _HERE / "orchestra") if p.exists()), _HERE / "cine" / "orchestra")
UNDER_LU = 18.0      # bed loudness under the voice (28 Dec samples: 18; Avles asked "Music louder": medium 12, loud 8)
KEYS = [57, 59, 60, 62, 64, 65]   # A B C D E F (minor keys)
PROGS = [[0, 8, 3, 10], [0, 5, 8, 7], [0, 10, 8, 7], [0, 3, 8, 10], [0, 8, 5, 7]]  # i VI III VII etc. (semitones)
MINOR = [0, 3, 7]
MAJOR = [0, 4, 7]
_cache: dict = {}


def bank(inst: str) -> dict[int, list[np.ndarray]]:
    if inst not in _cache:
        notes: dict[int, list] = {}
        for p in sorted((ORCH / inst).glob("*.flac")):
            m = re.search(r"_(\d+)_v\d+\.flac$", p.name)
            a, sr = sf.read(p, dtype="float32", always_2d=True)
            notes.setdefault(int(m.group(1)) if m else -1, []).append(a.mean(1))  # -1: unpitched hits (timp_00 ...)
        _cache[inst] = notes
    return _cache[inst]


def note(inst: str, n: int, dur: float | None = None, rng=random) -> np.ndarray:
    """One recorded note, pitch-shifted from the nearest recorded one (at most a couple of semitones)."""
    b = bank(inst)
    if list(b) == [-1]:  # unpitched: any take, as recorded
        return rng.choice(b[-1])
    src = min(b, key=lambda k: abs(k - n))
    a = rng.choice(b[src])
    ratio = 2 ** ((n - src) / 12)
    idx = np.arange(0, len(a) - 1, ratio)
    out = np.interp(idx, np.arange(len(a)), a).astype(np.float32)
    if dur:
        L = int(dur * SR)
        out = out[:L]
        f = min(len(out), int(0.08 * SR))
        if f:
            out[-f:] *= np.linspace(1, 0, f)
    return out


def synth(freq: float, dur: float, kind: str = "pluck") -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    if kind == "pluck":
        w = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t) + 0.1 * np.sin(6 * np.pi * freq * t)
        return (w * np.exp(-t * 7)).astype(np.float32)
    if kind == "sub":
        return (np.sin(2 * np.pi * freq * t) * np.minimum(1, t * 20) * np.exp(-t * 1.2)).astype(np.float32)
    noise = np.random.default_rng(int(freq * 1000) % 99991).standard_normal(len(t))   # tick
    hp = np.diff(noise, prepend=0)
    return (hp * np.exp(-t * 90) * 0.5).astype(np.float32)


def add(buf: np.ndarray, sig: np.ndarray, at: float, gain: float) -> None:
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def compose(style: str, seconds: float, seed: int) -> tuple[np.ndarray, int]:
    rng = random.Random(seed)
    key = rng.choice(KEYS)
    prog = rng.choice(PROGS)
    bpm = {"tiptoe": rng.uniform(96, 108), "harp": rng.uniform(70, 82), "pulse": rng.uniform(84, 96),
           "tick": rng.uniform(104, 116)}[style]
    beat = 60 / bpm
    bar = 4 * beat
    buf = np.zeros(int((seconds + 4) * SR), np.float32)
    nbar = int(seconds / bar) + 2
    for b in range(nbar):
        t0 = b * bar
        root = key + prog[b % len(prog)] - 12
        tri = MINOR if prog[b % len(prog)] in (0, 5) else MAJOR
        intro = b < 2  # thinner first two bars
        if style == "tiptoe":
            add(buf, note("vc_pizz", root, rng=rng), t0, 0.9)
            add(buf, note("vc_pizz", root + 7, rng=rng), t0 + 2 * beat, 0.7)
            pat = [0.5, 1.5, 2.5, 3.5] if not intro else [1.5, 3.5]
            for k, pos in enumerate(pat):
                n = root + 12 + tri[(k + b) % 3] + (12 if rng.random() < 0.3 else 0)
                add(buf, note("vln_pizz", n, rng=rng), t0 + pos * beat + rng.uniform(-0.01, 0.01), 0.45)
        elif style == "harp":
            add(buf, note("vla_sus", root + 12, dur=bar * 1.05, rng=rng), t0, 0.12)
            steps = 8 if not intro else 4
            for k in range(steps):
                n = root + 12 + [0, 7, 12, tri[1] + 12, 19, tri[1] + 12, 12, 7][k % 8]
                add(buf, note("harp", n, rng=rng), t0 + k * bar / steps, 0.5)
        elif style == "pulse":
            add(buf, note("cb_sus", root - 12 if root - 12 >= 28 else root, dur=bar, rng=rng), t0, 0.35)
            if not intro:
                for k in range(8):
                    add(buf, note("vc_spic", root + (7 if k % 4 == 3 else 0), rng=rng), t0 + k * beat / 2,
                        0.42 if k % 2 == 0 else 0.3)
                    # an octave up on viola, so the pulse still carries on phone speakers (they drop the low cello)
                    add(buf, note("vla_spic", root + 12 + (7 if k % 4 == 3 else 0), rng=rng), t0 + k * beat / 2,
                        0.22 if k % 2 == 0 else 0.15)
            if b % 2 == 0:
                add(buf, note("timp", root, rng=rng), t0, 0.25)
        elif style == "tick":
            f = 440 * 2 ** ((root - 69) / 12)
            add(buf, synth(f / 2, bar, "sub"), t0, 0.5)
            for k in range(8):
                if intro and k % 2:
                    continue
                n = root + 12 + tri[(k * 2 + b) % 3]
                add(buf, synth(440 * 2 ** ((n - 69) / 12), 0.4, "pluck"), t0 + k * beat / 2, 0.22)
            for k in range(16):
                add(buf, synth(1000 + k, 0.05, "tick"), t0 + k * beat / 4, 0.25 if k % 4 == 0 else 0.12)
    return buf[: int(seconds * SR)], key


def shape(bed: np.ndarray, spans: list[dict], lines: list[dict], seconds: float, low: np.ndarray) -> np.ndarray:
    """Thin out to the low drone before and through each reveal, fade in and out."""
    g = np.ones(len(bed), np.float32)

    def ramp(a: float, b: float, v0: float, v1: float):
        i, j = int(a * SR), int(b * SR)
        i, j = max(0, i), min(len(g), j)
        if j > i:
            g[i:j] = np.minimum(g[i:j], np.linspace(v0, v1, j - i))

    for ln, sp in zip(lines, spans):
        t = ln["text"].strip()
        reveal = ln.get("mood") == "shocked" or (t.endswith("!") and len(t.split()) <= 9)
        if reveal:
            s, e = sp["start"], sp["end"]
            ramp(s - 0.9, s - 0.35, 1, 0)       # drops away just before the reveal
            g[int(max(0, s - 0.35) * SR):int(e * SR)] = 0
            ramp(e, e + 1.2, 0, 1)               # comes back after it
    ramp(0, 0.6, 0, 1)
    ramp(seconds - 1.5, seconds, 1, 0)
    drone = low * (1 - g) * 0.6                  # a faint low note holds the space while the bed is out
    return bed * g + drone


def lufs(path: Path) -> float:
    out = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", out)[-1])


def make(style: str, vo: Path, lines: list[dict], out: Path, seed: int = 1, spans: list[dict] | None = None,
         keep_bed: bool = False, under_lu: float | None = None) -> Path:
    """vo.wav + a bed of `style` -> out.wav (48 kHz stereo). The voice is left exactly as it is."""
    spans = spans or json.loads(vo.with_suffix(".json").read_text(encoding="utf-8"))
    secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(vo)], capture_output=True, text=True).stdout) + 0.6
    files = STYLES.get(style, {}).get("files")
    if files:  # one of his own tracks, looped under the voice (a 1 s cross-fade at each repeat)
        tracks = sorted(p for p in (Path(__file__).resolve().parent / files).glob("*") if p.suffix.lower() in
                        (".mp3", ".wav", ".flac", ".m4a", ".ogg"))
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(random.Random(seed).choice(tracks)), "-ac", "1", "-ar",
                            str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
        t = np.frombuffer(r.stdout, np.float32).copy()
        bed, xf = t, SR
        while len(bed) < secs * SR and len(t) > 2 * xf:
            fade = np.linspace(0, 1, xf, dtype=np.float32)
            bed = np.concatenate([bed[:-xf], bed[-xf:] * (1 - fade) + t[:xf] * fade, t[xf:]])
        bed, key = bed[: int(secs * SR)], KEYS[seed % len(KEYS)]
    else:
        bed, key = compose(style, secs, seed)
    rng = random.Random(seed)
    low = note("cb_sus", key - 24 if key - 24 >= 28 else key - 12, dur=None, rng=rng)
    low = np.tile(low, int(np.ceil(len(bed) / max(1, len(low)))))[: len(bed)] * 0.5
    bed = shape(bed, spans, lines, secs, low)
    raw = out.with_suffix(".bed.wav")
    sf.write(raw, np.clip(bed / max(1e-6, np.abs(bed).max()) * 0.8, -1, 1), SR)
    # where speech is clearest the bed steps back; level set from the voice's own loudness
    target = lufs(vo) - (under_lu if under_lu is not None else STYLES.get(style, {}).get("under_lu", UNDER_LU))
    eq = out.with_suffix(".bedeq.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                    "highpass=f=80,equalizer=f=600:t=q:w=1.2:g=2,"  # less sub bass, more of what phones play
                    "equalizer=f=3000:t=q:w=1.2:g=-6,equalizer=f=1200:t=q:w=1.5:g=-3,"
                    f"loudnorm=I={target:.1f}:TP=-6:LRA=11,aresample={SR}", "-ac", "2", eq], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vo, "-i", eq, "-filter_complex",
                    f"[0:a]aresample={SR},aformat=channel_layouts=stereo,apad=pad_dur=0.6,asplit=2[v][key];"
                    "[1:a][key]sidechaincompress=threshold=0.03:ratio=3:attack=20:release=300[b];"
                    "[v][b]amix=inputs=2:duration=first:normalize=0[a]", "-map", "[a]", out], check=True)
    raw.unlink(missing_ok=True)
    if not keep_bed:
        eq.unlink(missing_ok=True)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    lines = json.loads(Path(a[2]).read_text(encoding="utf-8"))
    print(make(a[0], Path(a[1]), lines, Path(a[3]), int(a[4]) if len(a) > 4 else 1))


# ------------------------------------------------------------------ which style for which story (28 Dec)
# Avles: "According to scenarios, I have a few samples which we can rotate in use." Edit this list freely: a style
# fits the scenarios named here; drop a style he rejects; his own tracks can be added as a style whose "files" is a
# folder of audio files, e.g. "mine": {"fits": ["gossip"], "files": "music/mine"} for v2/music/mine/*.mp3, and one
# track is picked per video and looped under the voice instead of a composed bed (same level, drop and ducking).
# under_lu: how far under the voice the music sits (Avles 28 Dec, by ear: "pizzicato loud, soft harp medium, low strings
# tension medium. Ticking pulse medium." loud = 8, medium = 12; bigger is quieter)
STYLES = {
    "tiptoe": {"fits": ["gossip", "petty", "funny", "mischief"], "under_lu": 8},
    "harp": {"fits": ["warm", "family", "sad", "wholesome"], "under_lu": 12},
    "pulse": {"fits": ["revenge", "tense", "cheating", "scam"], "under_lu": 12},
    "tick": {"fits": ["mystery", "work", "loophole", "money"], "under_lu": 12},
}
SCENARIOS = {  # words in the title or story -> scenario (lower case, whole words or word starts)
    "revenge": ["revenge", "payback", "got even", "exposed", "karma", "outsmart", "malicious", "own medicine",
                "flipped the script", "taught", "backfired"],
    "cheating": ["cheat", "affair", "ex ", "boyfriend", "girlfriend", "husband", "wife"],
    "scam": ["scam", "fraud", "stole", "steal", "fake", "lied", "lie "],
    "tense": ["furious", "screamed", "threat", "police", "fight", "fired"],
    "gossip": ["group chat", "secret", "whisper", "rumor", "rumour", "drama", "text"],
    "petty": ["petty", "entitled", "karen", "neighbour", "neighbor", "hoa", "roommate"],
    "funny": ["laugh", "prank", "funny", "ridiculous", "awkward"],
    "family": ["mom", "dad", "mother", "father", "sister", "brother", "grandma", "aunt", "uncle", "family", "wedding"],
    "warm": ["gift", "kind", "thank", "hug", "surprise", "help"],
    "sad": ["cried", "funeral", "lost", "alone", "sick"],
    "work": ["boss", "coworker", "office", "manager", "job", "interview", "shift"],
    "loophole": ["rule", "policy", "loophole", "contract", "lease", "letter", "exam"],
    "money": ["$", "dollars", "rent", "loan", "borrow", "paid", "check", "bill"],
    "mystery": ["found out", "discovered", "realized", "mystery", "hidden", "garage"],
}
MOOD_SCENARIO = {"angry": "tense", "funny": "funny", "sad": "sad", "suspense": "mystery", "shocked": "gossip",
                 "excited": "gossip", "curious": "mystery"}
RECENT = Path(__file__).resolve().parent / "data" / "music_recent.json"
import threading  # noqa: E402
_LOCK = threading.Lock()  # renders run in parallel threads


def scenarios(title: str, lines: list[dict]) -> dict[str, float]:
    text = " " + (title + " " + " ".join(ln["text"] for ln in lines)).lower() + " "
    score: dict[str, float] = {}
    for sc, words in SCENARIOS.items():
        n = sum(text.count(w if w.endswith(" ") or w == "$" else " " + w) for w in words)
        if n:
            score[sc] = score.get(sc, 0) + n
    for ln in lines:
        sc = MOOD_SCENARIO.get(ln.get("mood"))
        if sc:
            score[sc] = score.get(sc, 0) + 0.5
    return score


def pick(channel: str, video: str, title: str, lines: list[dict], keep: int = 2, record: bool = True) -> dict:
    """{"style", "seed", "why"}: the best-fitting style for this story, but not one of the channel's last `keep`
    picks when another style fits too (neighbouring videos then don't sound alike). Offline, no AI call."""
    with _LOCK:
        return _pick(channel, video, title, lines, keep, record)


def _pick(channel: str, video: str, title: str, lines: list[dict], keep: int, record: bool) -> dict:
    sc = scenarios(title, lines)
    fit = {st: sum(sc.get(s, 0) for s in v["fits"]) for st, v in STYLES.items()}
    recent = json.loads(RECENT.read_text(encoding="utf-8")) if RECENT.exists() else {}
    last = recent.get(channel, [])[-keep:]
    ranked = sorted(fit, key=lambda st: (-fit[st], st))
    good = [st for st in ranked if fit[st] > 0 and fit[st] >= 0.5 * fit[ranked[0]]] or ranked[:1]
    # rotate only between styles that fit well; never repeat the very last one if any other fits at all
    choice = next((st for st in good if st not in last), None) or \
        next((st for st in ranked if fit[st] > 0 and st != (last[-1] if last else None)), good[0])
    seed = int.from_bytes(video.encode("utf-8")[-8:].rjust(8, b"\0"), "big") % 1_000_003
    if record:
        recent[channel] = (recent.get(channel, []) + [choice])[-10:]
        RECENT.parent.mkdir(exist_ok=True)
        RECENT.write_text(json.dumps(recent, indent=1), encoding="utf-8")
    top = sorted(sc.items(), key=lambda kv: -kv[1])[:3]
    return {"style": choice, "seed": seed, "why": ", ".join(f"{k} {v:g}" for k, v in top),
            "rotated": choice != ranked[0]}


def ready() -> bool:
    """The recorded instruments are there (film-sound installed). Without them only "tick" and own tracks can play."""
    return (ORCH / "harp").exists()


def for_video(channel: str, folder: Path, title: str, lines: list[dict]) -> Path:
    """story.render's way in: vo.wav + the picked style -> vo_music.wav next to it (the voice itself untouched).
    Returns vo.wav itself when the music can't be made, so a video is never lost over its music."""
    vo = folder / "vo.wav"
    try:
        part = re.search(r"part(\d+)$", folder.name)
        series = folder.name == "long" or part is not None
        if series:  # every part and the full-length video of a series share one style (picked once, kept at its root)
            root = folder.parent / "music.json"
            with _LOCK:
                if root.exists():
                    p = json.loads(root.read_text(encoding="utf-8"))
                else:
                    p = _pick(channel, f"{channel}/{folder.parent.name}", title, lines, 2, True)
                    root.write_text(json.dumps(p, indent=1), encoding="utf-8")
            p = dict(p, seed=p["seed"] + (int(part.group(1)) if part else 0))
        else:
            p = pick(channel, f"{channel}/{folder.name}", title, lines)
        style = p["style"]
        if not ready() and style not in ("tick",) and not STYLES[style].get("files"):
            style = "tick"
        out = make(style, vo, lines, folder / "vo_music.wav", p["seed"])
        (folder / "music.json").write_text(json.dumps(dict(p, style=style), indent=1), encoding="utf-8")
        return out
    except Exception as e:  # noqa: BLE001
        print(f"  music skipped for {folder.name}: {e}", file=sys.stderr)
        return vo
