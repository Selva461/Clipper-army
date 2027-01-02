"""The comic voices of a Reel. The lines are in cues/<episode>.json under `voices`; they are read by Gemini's stock voices, never by a copy of a real person.

    python voices.py pilot01_hall_sprint        asks for the readings that are missing: one request for each character in the episode,
                                                then prints the pieces of each reading, from which every line's `take` is written down

Each reading is kept as assets/voices/<episode>-<who>.wav. Needs the Gemini key (see ../invent/gemini_voice.py); mixing a Reel does not.
"""
import argparse
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "invent"))
import gemini_voice  # noqa: E402
import sound  # noqa: E402

SR = sound.SR

READINGS = HERE / "assets" / "voices"
CAST = {                                         # stock voice, and who is speaking
    "hero": ("Fenrir", "A skinny 19-year-old Chennai boy in a comedy sketch, everyday spoken Tamil, big cartoon reactions"),
    "appa": ("Algenib", "A stern 55-year-old Tamil father in a comedy sketch, everyday spoken Tamil, dry as dust and never in a hurry"),
    "monster": ("Charon", "A huge ghost in a Tamil comedy sketch, everyday spoken Tamil, deep and hollow, but with very ordinary household worries"),
    "friend": ("Puck", "A loud 19-year-old Chennai boy, the hero's best friend, in a comedy sketch, everyday spoken Tamil, always too excited"),
    "amma": ("Kore", "A sharp 45-year-old Tamil mother in a comedy sketch, everyday spoken Tamil, sees everything, calm until she is not"),
    "police": ("Rasalgethi", "A tired middle-aged Tamil traffic policeman in a comedy sketch, everyday spoken Tamil, stern at first but soft-hearted"),
    "news": ("Erinome", "A Tamil late-night television newsreader in a comedy sketch, everyday spoken Tamil, far too dramatic about small things"),
    "manager": ("Sadaltager", "A cheerful Chennai office manager in a comedy sketch, everyday spoken Tamil with office English, his smile never stops, whatever he says"),
    "thangachi": ("Leda", "A clever, dramatic 12-year-old Chennai girl in a comedy sketch, everyday spoken Tamil with English words, sweet when she wants something"),
    "divya": ("Aoede", "A quick-witted 22-year-old Chennai woman in a comedy sketch, everyday spoken Tamil, cool when everybody else panics"),
    "paati": ("Gacrux", "A tiny 78-year-old Tamil grandmother in a comedy sketch, everyday spoken Tamil, slow, sweet and shaky, and enjoying the trouble she starts"),
    "seller": ("Sadaltager", "A young Chennai car salesman in a comedy sketch, everyday spoken Tamil with English words, very polite, proud of his free gifts, nervous in front of this customer"),
    "mama": ("Orus", "A loud, warm 40-year-old Tamil uncle in a comedy sketch, everyday spoken Tamil, takes every small thing very personally and is easily hurt"),
    "uncle": ("Schedar", "A bored middle-aged Chennai man behind a counter in a comedy sketch, everyday spoken Tamil, has seen everything twice"),
}
PAUSE = "<long pause>"
COMIC = {                                        # what makes a stock voice a cartoon: pitch in semitones, then a room or a cave
    "hero": (2.0, "highpass=f=130,acompressor=threshold=-20dB:ratio=4:attack=4:release=90"),
    "friend": (3.0, "highpass=f=140,acompressor=threshold=-20dB:ratio=4:attack=4:release=90"),
    "amma": (0.5, "highpass=f=120,acompressor=threshold=-20dB:ratio=3:attack=5:release=120"),
    "appa": (-1.0, "highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120"),
    "police": (-0.5, "highpass=f=100,acompressor=threshold=-20dB:ratio=3:attack=5:release=120"),
    "thangachi": (1.5, "highpass=f=140,acompressor=threshold=-20dB:ratio=3:attack=4:release=100"),
    "mama": (0.5, "highpass=f=110,acompressor=threshold=-20dB:ratio=3:attack=5:release=120"),
    "uncle": (-0.5, "highpass=f=100,acompressor=threshold=-20dB:ratio=3:attack=5:release=120"),
    "divya": (0.5, "highpass=f=130,acompressor=threshold=-20dB:ratio=3:attack=4:release=100"),
    "paati": (1.0, "highpass=f=130,acompressor=threshold=-20dB:ratio=3:attack=5:release=120"),
    "news": (0.0, "highpass=f=320,lowpass=f=3600,acompressor=threshold=-22dB:ratio=5:attack=3:release=80"),        # out of a small TV
    "manager": (1.0, "highpass=f=240,lowpass=f=5200,acompressor=threshold=-22dB:ratio=5:attack=3:release=80"),     # over a video call
    "seller": (1.5, "highpass=f=130,acompressor=threshold=-20dB:ratio=3:attack=4:release=100"),
    "monster": (-3.5, "bass=g=5:f=140,aecho=0.8:0.6:55|110:0.32|0.18,acompressor=threshold=-20dB:ratio=3"),
}
BREATH = 0.07
FASTEST = 1.4                                    # beyond this a line sounds like a tape, not like a person in a hurry


def lines(episode, who):
    return [v for v in episode["voices"] if v["who"] == who]


def reading(name, who):
    return READINGS / f"{name}-{who}.wav"


def record(name):
    episode = json.loads((HERE / "cues" / f"{name}.json").read_text(encoding="utf-8"))
    READINGS.mkdir(parents=True, exist_ok=True)
    for who, (voice, person) in CAST.items():
        said, f = lines(episode, who), reading(name, who)
        if not said:
            continue
        if f.is_file():
            print(f.name, pieces(sf.read(f, dtype="float32")[0]))
            continue
        parts = [(v["text"] + (f" {PAUSE}" if v is not said[-1] else ""), f"{person}. Now: {v['style']}.") for v in said]
        sound, model = gemini_voice.ask(parts, voice)
        f.write_bytes(sound)
        print(f"{f.name}: {voice}, {model}", pieces(sf.read(f, dtype="float32")[0]), flush=True)


def pieces(wav, sr=gemini_voice.SR):
    """The stretches of sound between the silences of a reading, in seconds: what a line's `take` is put together from."""
    quiet = [e / sr for gap in gemini_voice.silences(wav) for e in gap]
    edges = [0.0, *quiet, len(wav) / sr]
    return [(round(a, 2), round(b, 2)) for a, b in zip(edges[::2], edges[1::2]) if b - a > 0.09]


def taken(wav, take, sr=gemini_voice.SR, lift=(), breath=BREATH):
    """One line: its pieces of the reading, joined with a short breath instead of the reader's long pauses.

    `breath` is the longest pause that stays between two pieces, `lift` makes single pieces louder, in dB."""
    out = []
    for i, (a, b) in enumerate(take):
        x = wav[int(a * sr):int(b * sr)] * np.float32(10 ** ((lift[i] if i < len(lift) else 0) / 20))
        if not len(x) or b * sr > len(wav) + sr / 50:
            raise RuntimeError(f"no sound at {a} to {b} s in a reading of {len(wav) / sr:.2f} s")
        edge = min(len(x) // 2, sr // 200)
        x[:edge] *= np.linspace(0, 1, edge)
        x[-edge:] *= np.linspace(1, 0, edge)
        pause = min(breath, take[i + 1][0] - b) if i + 1 < len(take) else 0
        out += [x, np.zeros(int(pause * sr), np.float32)]
    return np.concatenate(out[:-1])


def taken_length(take, breath=BREATH):
    """Seconds such a line lasts at the reader's own speed."""
    return sum(b - a for a, b in take) + sum(min(breath, b[0] - a[1]) for a, b in zip(take, take[1:]))


def played(wav, who, room):
    """One line in its cartoon voice, sped up only as far as its place in the film needs."""
    speed = max(1.0, len(wav) / gemini_voice.SR / room)
    if speed > FASTEST:
        raise RuntimeError(f"{who}: a line of {len(wav) / gemini_voice.SR:.2f} s does not fit into {room:.2f} s")
    pitch, room_sound = COMIC[who]
    chain = f"rubberband=tempo={speed:.4f}:pitch={2 ** (pitch / 12):.4f}:formant=shifted,{room_sound},aresample={SR}"
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(gemini_voice.SR), "-ac", "1", "-i", "-", "-af", chain, "-f", "f32le", "-"],
                         input=wav.astype(np.float32).tobytes(), stdout=subprocess.PIPE, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    loud = np.abs(x) > 0.1 * np.abs(x).max()
    return even(x / np.sqrt(np.mean(x[loud] ** 2)) * 0.2)


def even(x):
    """Lifts the quiet words of a line, up to three times, so that the music cannot cover them. Breath and silence stay as they are."""
    soft = np.hanning(int(0.15 * SR))
    level = np.sqrt(np.maximum(fftconvolve(x ** 2, soft / soft.sum(), mode="same"), 1e-12))
    lift = np.where(level > 0.01, np.clip((0.15 / level) ** 0.7, 1, 3), 1)
    return x * np.clip(fftconvolve(lift, soft / soft.sum(), mode="same"), 1, 3)


@lru_cache(None)
def spoken(name):
    """Every line of an episode that has a reading: (line, sound at SR). Cartoon voices that have no reading yet stay silent."""
    episode = json.loads((HERE / "cues" / f"{name}.json").read_text(encoding="utf-8"))
    out = []
    for who in CAST:
        said, f = lines(episode, who), reading(name, who)
        if said and f.is_file():
            wav, sr = sf.read(f, dtype="float32")
            if sr != gemini_voice.SR:
                raise RuntimeError(f"{f.name} is at {sr} Hz, not {gemini_voice.SR}")
            out += [(v, played(taken(wav, v["take"], lift=v.get("lift", ()), breath=v.get("breath", BREATH)), who, v["end"] - v["start"])) for v in said]
    return sorted(out, key=lambda q: q[0]["start"])


def mouths(name, fps=60):
    """How far each mouth is open, 0 to 1, for every sixtieth of a second; None where that person is silent."""
    episode = json.loads((HERE / "cues" / f"{name}.json").read_text(encoding="utf-8"))
    out = {who: [None] * round(episode["duration_sec"] * fps) for who in CAST}
    for v, x in spoken(name):
        step, first = SR // fps, round(v["start"] * fps)
        level = np.array([np.sqrt(np.mean(x[i:i + 2 * step] ** 2)) for i in range(0, len(x) - step, step)])
        for i, k in enumerate(np.clip(level / np.percentile(level, 92), 0, 1)):
            if first + i < len(out[v["who"]]):
                out[v["who"]][first + i] = round(float(k), 2)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", nargs="+")
    for each in ap.parse_args().episode:
        record(each)
