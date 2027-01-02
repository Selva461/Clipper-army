"""Reads one character's lines for several Reels in a single request, because the free voice plan counts requests, not words.

    python batch.py today newyear_barricade newyear_wheelie ...     asks for the readings of the set "today" that are missing

Each reading is kept as assets/voices/batch-<set>-<who>-<n>.wav with a .plan.json beside it: which Reel and which line every part is.
`unbatch.py` cuts it into the usual assets/voices/<episode>-<who>.wav. A character of a Reel that already has its own reading is left out.
"""
import argparse
import json

import voices

MOST = 13                                        # lines in one request; much longer readings drift away from the character


def plan(names):
    """[(who, [(episode, line), ...]), ...]: a Reel is never split, and goes into the first request of its speaker that has room."""
    out = []
    for who in voices.CAST:
        groups = []
        for name in names:
            episode = json.loads((voices.HERE / "cues" / f"{name}.json").read_text(encoding="utf-8"))
            said = [] if voices.reading(name, who).is_file() else [(name, v) for v in voices.lines(episode, who)]
            if not said:
                continue
            room = next((g for g in groups if len(g) + len(said) <= MOST), None)
            if room is None:
                groups.append(room := [])
            room += said
        out += [(who, g) for g in groups]
    return out


def record(label, names):
    if "-" in label:
        raise ValueError(f"no hyphen in the set name {label}: unbatch.py reads the speaker between hyphens")
    voices.READINGS.mkdir(parents=True, exist_ok=True)
    count = {}
    for who, group in plan(names):
        n = count[who] = count.get(who, 0) + 1
        f = voices.READINGS / f"batch-{label}-{who}-{n}.wav"
        about = [{"episode": name, "text": v["text"]} for name, v in group]
        beside = f.with_suffix(".plan.json")
        if f.is_file():
            if json.loads(beside.read_text(encoding="utf-8")) != about:
                raise RuntimeError(f"{f.name} holds other lines than asked for now: move it away first")
            continue
        voice, person = voices.CAST[who]
        parts = [(v["text"] + (f" {voices.PAUSE}" if i < len(group) - 1 else ""), f"{person}. Now: {v['style']}.") for i, (_, v) in enumerate(group)]
        sound, model = voices.gemini_voice.ask(parts, voice)
        beside.write_text(json.dumps(about, ensure_ascii=False, indent=1), encoding="utf-8")
        f.write_bytes(sound)
        print(f"{f.name}: {len(group)} lines, {voice}, {model}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("set", help="a name of your own for these Reels, without a hyphen; run the most urgent set first")
    ap.add_argument("episode", nargs="+")
    asked = ap.parse_args()
    record(asked.set, asked.episode)
