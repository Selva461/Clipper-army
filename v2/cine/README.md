# Cine: the Emperors at War film engine

Turns an episode file (script, map layers, block positions) into a 3D battle film, its vertical Shorts, thumbnail,
captions, soundtrack and description. **It makes no AI calls**: rendering costs no tokens.

## Install (Windows laptop)

Needs ffmpeg, the Kokoro models in `v2\models`, Chrome or Edge, and its own small Python setup:

    cd C:\clipper-army\v2\cine
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install numpy scipy soundfile pillow kokoro_onnx pytest
    .venv\Scripts\python.exe -m pytest -q tests
    .venv\Scripts\python.exe render.py zama --still 20:11     # one picture, in build\zama\stills

Measured on the laptop's graphics card: 6.6 full-quality vertical frames a second, so a 74 second Short takes about 6 minutes.

## Use

`python` below means `.venv\Scripts\python.exe`.

    python make.py zama --list                    what one battle gives (1 long film, about 10 Shorts)
    python make.py zama --only zama_elephants     one Short
    python make.py zama --only shorts             every Short
    python make.py zama                           everything

Results land in `v2\work\emperors\film_*` and `v2\work\emperors_long\film_*`, the folders the factory imports. The factory
holds them until `python -m factory ok <id>`. Nothing is posted from here.

If the laptop is switched off mid-render, run the same command again. Finished scenes are kept, and only the rest is drawn.
The first run needs the internet for map relief and coastlines; they are cached in `build\atlas`.

## A new battle

1. Write `episodes/<name>.py` (same format as `zama.py`), every fact with its source. Write it so that someone with no history
   knowledge follows it: everyday words, short sentences, one idea at a time, questions to the viewer. Put the big on-screen words
   in braces in front of the sentence they belong to: `{THE TRICK: LEAVE GAPS} So Scipio has an idea.` A `^` in front (`{^THE TRICK}`) shows that moment from above.
2. Add a `CAST` entry in `casting.py`: which look each block wears, who stands in the north, which spoken words point at which
   block. Without one, `default_cast` picks looks from the labels.
   **Main characters stand out (Avles's rule).** Everybody the story is about gets their own `star` look in `LOOKS`: a head, armour,
   cape and horse that nobody else wears, true to what the sources say about them where they say anything (Hannibal lost an eye). List
   them under `characters` with the unit each one `leads`; they then ride in front of it with a gold ring and name tag, the camera goes
   to them when the voice names them, and no two people may look alike (`test_main_characters_look_like_nobody_else`).
3. Add extra Shorts and the thumbnail moment to `SHORTS` and `THUMBS`.
4. `python make.py <name>`.

## Files

| File | Job |
| --- | --- |
| `make.py` | the one command |
| `render.py` | episode to job, headless browser, ffmpeg, resume |
| `casting.py` | looks, sides, light, Shorts, thumbnails |
| `voice.py` | Kokoro narration, cached |
| `sound.py` | score, battle sound, mastering to -14 LUFS |
| `atlas_layers.py` | campaign map data |
| `web/` | the 3D engine: figures, battle and its director, maps, light and film look, titles |

Settings: `CINE_BROWSER` (browser path), `CINE_BUILD` (cache folder), `CINE_WORK` (output folder), `KOKORO_DIR` (voice models),
`CINE_SOFTWARE=1` (no graphics card, very slow, for tests).

three.js is MIT licensed (`web/vendor/LICENSE`). Cinzel and EB Garamond are under the SIL Open Font License.
