"""Read-only test (30 Nov): how many spoken words each Whisper setting catches on real clips.
Usage: .venv\\Scripts\\python.exe tools\\whisper_bench_30nov.py <clip folder> [<clip folder> ...]
Writes nothing; prints words caught, time, and words the current setting missed."""
import difflib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faster_whisper import WhisperModel

from clipper.captions import _cuda_dlls, whisper_opts, whisper_prompt
from clipper.media import decode_audio

LOOSE_VAD = {"threshold": 0.25, "min_silence_duration_ms": 1000, "speech_pad_ms": 800}
CONFIGS = {  # name: (model, transcribe kwargs)
    "now (turbo, VAD default)": ("large-v3-turbo", {"vad_filter": True}),
    "turbo, loose VAD": ("large-v3-turbo", {"vad_filter": True, "vad_parameters": LOOSE_VAD}),
    "turbo, no VAD": ("large-v3-turbo", {"vad_filter": False}),
    "turbo, loose VAD, no prev-text": ("large-v3-turbo", {"vad_filter": True, "vad_parameters": LOOSE_VAD,
                                                         "condition_on_previous_text": False}),
    "large-v3, loose VAD": ("large-v3", {"vad_filter": True, "vad_parameters": LOOSE_VAD}),
}
opts = whisper_opts()
if opts["device"] == "cuda":
    _cuda_dlls()
models: dict[str, WhisperModel] = {}


def words(model_name, kw, audio, prompt):
    if model_name not in models:
        models.clear()  # one model in GPU memory at a time (4 GB card)
        try:  # never downloads: a model not already on this laptop is skipped
            models[model_name] = WhisperModel(model_name, local_files_only=True, **opts)
        except Exception as e:  # noqa: BLE001
            return None, str(e)[:60]
    t = time.time()
    segs = models[model_name].transcribe(audio, word_timestamps=True, language="en", initial_prompt=prompt,
                                         beam_size=5, **kw)[0]
    out = [w.word.strip() for s in segs for w in (s.words or []) if w.word.strip()]
    return out, time.time() - t


for folder in map(Path, sys.argv[1:]):
    edl = json.loads((folder / "edl_youtube.json").read_text(encoding="utf-8"))
    off = float(edl["source"].get("file_offset_sec") or 0)
    segs = [s for s in edl["segments"] if not s.get("replay")]
    a, b = min(s["src_in"] for s in segs) - off, max(s["src_out"] for s in segs) - off
    src = Path(edl["source"]["file"])
    audio = decode_audio(src, 16000)[int(a * 16000):int(b * 16000)]
    prompt = whisper_prompt(edl["source"].get("streamer"))
    print(f"\n=== {folder.name}  ({b - a:.1f} s of audio)")
    got = {}
    for name, (m, kw) in CONFIGS.items():
        w, dt = words(m, kw, audio, prompt)
        if w is None:
            print(f"  {name:34s} skipped (model not on this laptop: {dt})")
            continue
        got[name] = w
        print(f"  {name:34s} {len(w):4d} words  {dt:5.1f} s")
    base = [re.sub(r"\W", "", x.lower()) for x in got["now (turbo, VAD default)"]]
    best = max(got, key=lambda k: len(got[k]))
    other = [re.sub(r"\W", "", x.lower()) for x in got[best]]
    missed = [other[j] for op, _, _, j1, j2 in difflib.SequenceMatcher(None, base, other).get_opcodes()
              if op in ("insert", "replace") for j in range(j1, j2)]
    print(f"  words '{best}' caught that 'now' missed ({len(missed)}): {' '.join(missed)[:400]}")
