# invent: "how was it invented" and "build it yourself" Shorts

Draws a vertical 3D Short with a regional-language voice from one story file. No paid services, and it never posts. The only thing that goes online is the script, when a Gemini voice reads it.

    python -m venv .venv
    .venv\Scripts\python.exe -m pip install numpy soundfile onnxruntime huggingface_hub
    python make.py motor_ta                 # voice, picture, sound, checks
    python make.py motor_ta --voice gemini-puck   # the same film in another voice, in build/motor_ta-gemini-puck/
    python make.py motor_ta --draft         # same picture with guessed timings and no voice

Needs ffmpeg and Chrome or Edge. The result is in `build/<film>/`: the video, `upload.json` (title, description, sources, voice credit, AI-voice flag) and `REPORT.txt`, which says OK or what is wrong. Without a graphics card set `INVENT_SOFTWARE=1`.

| File | What it does |
|---|---|
| `films/<name>.json` | The story. Each line is `[shown on screen, spoken]`, plus the opening words, the title and a source for every fact |
| `voice.py` | The voices (`voice.VOICES`) and the timing: writes `voice.wav` and `timeline.json`. `duo` lets two people take turns, a scene each |
| `gemini_voice.py` | Has Gemini read the whole script in one go (free plan, key from `.env`), keeps the reading, and cuts it into lines at the pauses |
| `takes.py` | Optional, needs `faster-whisper`: listens to every line and re-speaks unclear ones; the chosen seeds go in `takes/<film>.json`, which `voice.py` follows. `--check gemini-puck` only listens: every line should say its own words, which also proves the cuts are right |
| `render.py` | Draws the frames in browser windows and joins them with the sound. `--stills 1,5` gives single pictures |
| `sound.py` | Music, machine sounds and loudness (-14 LUFS), all generated here |
| `web/` | The 3D scenes: `parts.js` holds reusable objects, `home.js` people, cloth, water, steam and flames, and the other files one function per scene of a film |

## A new film

1. Pick a thing people touch every day. Get every fact and date from a museum, university or government page and put it in `sources`.
2. Write `films/<name>.json`. Write the script in that language from the start; never translate another language's script. Shape: strange fact, first version, what went wrong, fix, what went wrong, fix, the one in your home.
   A scene's `sound` is one of the machines in `sound.py`.
3. The spoken text uses only that language's letters. The voice guesses at English words and reads years as plain numbers, so write them the way people say them. A test checks this for Tamil.
4. Draw each scene `key` as a function in `web/<world>.js`. It gets the studio and returns `{ group, update(now), words(ui, now, camera) }`: `now.t` is seconds into the scene, `now.line(i)` is when line `i` starts and `now.since(i)` is how long ago that was. Reuse `parts.js`.
5. `python -m pytest -q tests`, then `make.py --draft`, look at a contact sheet, then `make.py`.

A new language needs a voice in `voice.MODELS`, hashtags in `make.TAGS` and a font in `web/vendor`.

## Credits

Voice: Indic Tiny TTS (Tamil) by Sulabh Katiyar, CC BY 4.0, trained on AI4Bharat Rasa. `gemini-*` and `duo` are Google Gemini speech voices. The right credit goes into every description. Font: Anek, OFL. 3D: three.js, MIT. Licences are in `web/vendor`.
