# Tamil comedy Reels

Short 3D comedies about one Tamil family: 17 to 75 s, 1080x1920, 30 frames a second, comic Tamil voices, big captions, our own sounds.
They come from the handoff pack in the Gemini chat "Tamil 3D Reel Prompts" (31 Dec 2026). Nothing here posts.

    python reel.py pilot01_hall_sprint --preview-frames     six check pictures on one sheet
    python reel.py pilot01_hall_sprint --stills 1,4.5       pictures at those seconds
    python reel.py pilot01_hall_sprint --workers 4          the finished video in build/<episode>/

Without a graphics card set `INVENT_SOFTWARE=1` (10 to 15 minutes a Reel with four workers, because fast moments are drawn up to 16 times for motion blur).

| File | What it holds |
|---|---|
| `cues/<episode>.json` | captions, check times and sounds. `sfx` is the pack's list; `extra_sfx`, `beds` (music) and `voices` are ours |
| `web/<episode>.js` | the scenes: one function that draws any moment from its time alone |
| `web/set.js` | hall, doorway, bedroom, props, bedsheet, dome, the endless hall |
| `web/outside.js`, `web/night.js` | front of the house with a kolam, ECR, bike, beach, night sky; fireworks |
| `web/rooms.js` | the office behind a video call, the gym, the kitchen at night, and what belongs in them |
| `web/apps.js`, `web/things.js` | a phone big enough to read (alarms, invented food app, bill, stars); household things, how somebody lies in bed, a plain bright room |
| `noises.py` | sounds of a house: alarm, snoring, steel plate, doorbell, stomach |
| `web/people.js` | hero, Appa, Amma, the friend, the laundry; faces and poses |
| `web/stage.js`, `web/fx.js`, `web/overlay.js` | light moods and camera; boom, sparks, sweat, wind; glow, speed lines, captions |
| `web/life.js` | what bodies do by themselves: springs for hair, hands, strings and cloth, stretch at speed, blinks |
| `web/film.js` | motion blur, shade in corners, film tones |
| `web/cloth.js` | skin, cloth and plaster |
| `sfx.py` | makes every sound; a file `assets/sfx/<tag>.wav` or `.ogg` replaces the made one |
| `art.py`, `web/art.js` | the channel's profile picture and banner, into `build/art/` |
| `voices.py` | the five characters: which stock voice reads them, how it becomes a cartoon, how it fits its place, how far mouths open |

The engine underneath (browser farm, encoder, shapes, font, drum and string) is `../invent`. Its `draw` and `encode` take a
list of web folders since this module exists; nothing else there changed.

Springs need a past, so for each picture `web/main.js` plays the last third of a second again without drawing it. A frame still depends on
its number alone. An episode must therefore list its shot changes in `CUTS`, or movement would smear across a cut.

Voices: `python voices.py <episode>` reads the missing lines, one request for each character (it needs the Gemini key, so it runs on the
laptop), saves `assets/voices/<episode>-<who>.wav` and prints the pieces of sound in it. Write the pieces of every line into its `take`.
A line is sped up at most 1.4 times to fit between `start` and `end`; beyond that the mix stops with an error. While somebody speaks, sounds
and music step back; mouths (and the laundry's red eyes) follow the loudness. Stock voices only: never copy a real person's voice or
take sound from somebody's video. Why the lines are as they are: `docs/research/tamil-comic-voices-2026-12-31.md`.

Before a new episode: read `FAMILY.md`. Only the family, their relatives and friends appear; every action needs a written reason and a joke;
one small hint at somebody's secret.

New episode: one cue file and one scene file of the same name. Poses are lists of points in metres, see the top of `people.js`.

## Calm timing and real physics (Avles, 1 January 2027: standing rules)

1. **Every line finishes.** `python pace.py <episode>` runs after the voices are cut: every line at the reader's own speed, at least 0.45 s of silence before the cut, 0.3 s between two lines, 0.7 s at the end, no shot under 1.5 s, captions on screen long enough to read. The scene keeps its own times; where a shot needs longer its clock runs slower, and `pace` in the cue file holds the pairs [film time, scene time]. Falls, throws and hits keep their real speed when they are listed first in the cue file: `"quick": [[6.5, 7.9]]`, in scene time. Afterwards all times in the cue file are film times. It can be run again at any time.
2. **Nothing sinks, floats or stretches.** `python reel.py <episode> --physics` measures six moments a second in a few seconds: tyres on the road, soles on the floor, people and things that hang in the air, arms and legs pulled too long, hands inside a head or a body. Fix what it prints. A joke that breaks a rule on purpose goes into the scene with its reason: `export const JOKES = [[0, 3.2, 'float', 'he levitates']]`. Whoever builds a wheel adds it to `tyres` (web/physics.js); main.js then keeps it on the road while the bike above it bounces.
3. **Watch movement, not only stills**: eight pictures over the second around every cut, and every shot in which something falls, rides or is thrown.
4. **Every post invites an answer**: a friend to tag, a question to reply to.

Where it differs from the pack: captions are drawn with the picture, not burned in by FFmpeg, so the check pictures show
exactly what the video shows and no font has to be installed. They are at most 680 px wide, because 820 px centred would
reach under the like and share buttons at x = 880.

Recordings in `assets/sfx` are CC0: `bolts_pop`, `bedsheet_snap`, `pillow_flop`, `chappal_slip_on`, `chappal_drop` and
`head_creak`, all from "RPG sounds" by Kenney, https://opengameart.org/content/50-rpg-sound-effects.


## Review before voices, review before sending

Every new Reel goes through these two steps (asked for by Avles, 1 January 2027):

1. **Script review, before a voice is read.** A fresh reviewer who has not seen how the script came about gets all new scripts,
   `FAMILY.md` and the owner's wishes, and judges them as a tough Tamil comedy editor: hook in the first two seconds, spoken Chennai
   Tamil, spelling, set-up before punchline, the biggest laugh last, a line to tag a friend with, a reason for every action, nothing
   repeated between Reels, and at most about six syllables a second. The reviewer writes better lines, not remarks. The owner's own
   words change only where the language is wrong.
2. **Film review, before the file is sent.** Look at one frame of every shot, check that each joke sound sits on its joke and that
   the music has stopped before it, and measure length and loudness.

## Moving to another place over the map

When a story really moves to another place, the scene can fly there: up over the roof in three steps, across our own map, down into the next place (`web/mapzoom.js`). One line in the scene file, at a time that is one of its `CUTS`:

    export const MAP = { at: 6.85, from: 'home', to: 'stall' };

Places: `home`, `stall`, `pump`, `bank`, `goa`; a new one is one line in `PLACES` and one `roof(...)`. The scene keeps its own times. In the cue file everything behind `at` moves by 1.5 s (`duration_sec`, captions, voices, beds, sounds), and the music of the trip is the cue `map_zoom` at `at`. With `back: true` the trip stops above the target and is pulled home (2.02 s, cue `map_trip`, and a `record_scratch` 1.7 s in).

## Before a Reel is posted

1. A fresh reviewer, who is not told the intent, looks at two pictures per second next to the script: does the first picture explain itself, does anything float or end in the air, is any text cut off or under the app's buttons, does the picture show what the words say.
2. The spoken words are compared with what Whisper hears on the laptop. Nobody here can hear the voices, so how natural they sound is never claimed.
3. Faults are fixed and the new file gets its own name (`9-wheelie-v2.mp4`), so that the old one cannot be posted by mistake.

`voices.py` lifts the quiet words of every line, and `sfx.mix` lets music and effects step back under speech.

## Many lines from one reading

`python unbatch.py <set> [--pauses READING ...]` cuts the readings of a set into lines, writes the takes and levels the pitch of each character. It looks for the words that Whisper heard; `--pauses` names a reading that is better cut at its silences.

`--at READING 3.9,9.4` cuts a reading at times you give, one in the pause behind each line but the last. `breath` in a line of the cue file is the longest pause kept inside that line (seconds; 0.07 unless given). A Reel may last at most 75 s (`LONGEST`; 32 until Avles asked for longer, clearer stories on 2 January 2027).

Bodies: `who.fold()` after `at()` tucks a veshti up to the knees for riding and pushing; sitting down needs nothing, the cloth then lies over the thighs by itself. Paati (`paati`, voice Gacrux) has a body since the demo ad. `head.eyes(x, y, cross)` can squint at the nose.
