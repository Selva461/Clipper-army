# Quality checker: only good videos are posted (24 Dec 2026)

Avles, 24 Dec: check every video on everything, few tokens, post only good ones, and never repeat a corrected mistake.
Why the checks and limits are what they are: `docs/research/video-quality-checker-2026-12-24.md`.

| Part | What it does | Cost |
|---|---|---|
| `checker/measure.py`, `rules.py` | picture and sound measured with ffmpeg: size, black, freezes, flashing, stutter, wrong frames, rushing, still pictures, loudness, silence | none, about 5 s a Short |
| `checker/hear.py`, `words.py` | the app's own Whisper listens; the words are compared with the captions | none |
| `checker/watch.py` | Gemini scores it (unchanged question of `cine/rate.py`), lists faults, answers the past mistakes, then looks a second time at 4 seconds around each serious fault | free Gemini key |
| `checker/lessons.json` | every corrected mistake, as a measured rule or a yes/no question. A known mistake always stops the video; a newly confirmed one is added by itself | none |
| `checker/bar.json` | starts at 7, moves up half a point when five passed videos in a row are half a point over it, up to 9, never down | none |
| `checker/gate.py` | the answer: pass, fail or wait, kept in `quality.json` beside the video | |
| `factory.patch` | the posting system: new state `waiting`, new stage `quality`. Pass goes to the queue, fail is held with the reason, wait is asked again an hour later. Nothing unchecked is posted | |

Commands, from `C:\clipper-army\v2`: `python -m checker check <folder>`, `measure <folder>`, `report`, `learn`.

## Install (in this order)
1. Back up to `backups\`, copy `checker/` to `v2\checker` and `tests/test_checker.py` to `v2\tests`. Nothing uses it yet.
2. Run `trial.py`: videos with known faults, and our best ones. It changes no list and no bar.
   Go on only if the good ones pass and the bad ones fail for the right reason.
3. Apply `factory.patch`, run `python -m pytest -q tests`. From then on every unposted video is checked.

State on 24 Dec, 14:40 UTC: step 1 done for an earlier version, so compare the files first. Step 2 half done: on ten real videos,
without scores, five of six known-bad ones were stopped, and the two best had no serious faults. Pharsalus was missed; the longer second
look for voice faults is meant to fix that and is not tried yet. Scores are missing, because Gemini's free daily limit was used up.
Step 3 not done: nothing is connected to posting.
