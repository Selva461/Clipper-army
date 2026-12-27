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
    python make.py zama --only covers             new covers for wide videos that are finished (10 s each)
    python make.py zama                           everything

Results land in `v2\work\emperors\film_*` and `v2\work\emperors_long\film_*`, the folders the factory imports. The factory
holds them until `python -m factory ok <id>`. Nothing is posted from here.

If the laptop is switched off mid-render, run the same command again. Finished scenes are kept, and only the rest is drawn.
The first run needs the internet for map relief and coastlines; they are cached in `build\atlas`.

## A new battle

Write one text file, `battles/<name>.txt` (copy `battles/marathon.txt`, about 90 lines), then `python make.py <name>`. Nothing else.
The library supplies the looks, formations, moves, arrows, labels, name tags, maps, camera and Shorts, and stops with a plain message
that names the wrong line if there is a mistake.

- **Facts:** every fact needs a source line. Everyday words, short sentences, one idea at a time, questions to the viewer.
- **Armies:** `north: Greeks | blue` and `south: ...`. Colours: red, blue, green, purple, orange, teal.
- **Blocks of men:** `unit: key | north/south | kind | label | place | words the voice uses for them`. Kinds: hoplite, legionary, spearman,
  guard, swordsman, pikeman, light, rider, light_rider, chariot, elephant, tribesman, noble, noble_rider, archer, footman, knight, horse_knight,
  turban, horse_archer, steppe_rider, cataphract (rider and horse in steel), camel (carries arrows, nobody rides it). Places: far-left, left, mid-left, middle, mid-right, right,
  far-right, then `row 1` (nearest the enemy) and a size such as `420x60`. Left and right are as seen on screen.
- **Main characters:** `hero: Name | unit he leads | card line | look`. Give every one a different helmet or crown, crest, armour, cape and horse:
  `helmet=monte|thracian|conic crest=side|wings|lion crown=laurel|band|feathers|tiara armor=plate|scale cape=#.. coat=#.. beard=#.. curls=yes eyepatch=yes fur=#..`.
  A test fails if two people look alike. `| on foot` after the look takes his horse away and gives him a shield. `mount=elephant` puts him on an elephant. `queen=yes weapon=no` with `| on foot` gives a woman long hair and a long gown in `armorColor`, and nothing in her hands. `same` as the look gives somebody from an older film (Hannibal, Scipio, Alexander) his own look back.
- **Things on the field** (positions run 0-1920 across and 0-1080 down; row 1 stands at 360 and 700): `forest: 10-400 60-1040`,
  `wall: 160-1760 665`, `stakes: 440-760 575 north`, `tent: 960 880`, `stream: 450-630` (a river from left to right, between those two lines; whoever crosses it sinks in to the chest), `loaves: 420-1500 700-470` (bread thrown from the first line to the second), `fire: 420-1500 470`, `wagons: 700-1220 60-330` (a closed ring).
  `lake: 880` makes everything south of that line water. `ridge: 400 660 8` puts the north army on a hill: top edge, foot, height in metres. Add ` in phase, phase` to show one only then.
- **What happens:** `phase name mood: order; order`. Moods: dawn, day, haze, dusk, storm (grey, with rain), mist (you see about 100 metres), night (moonlight), thunder (rain at night). Orders: `a meets b`, `a behind b`, `a left-of b`, `a right-of b`,
  `a forward 90`, `a back 90`, `a left 90`, `a right 90`, `a enters`, `a flees`, `a falls 40` (40 of 100 stay), `a gone` (not there in this phase), `a home`, `a becomes 300x60`.
  `al takes axe on drop`: from that word on, and in later phases, these soldiers carry axes. A hero scene whose voice says "hits so hard" shows an enemy stepping up and striking.
  `theodoric falls`: a main character is thrown down when the voice says falls, fell, dies, died or is killed, and is not there in later phases.
  `a back 190 on runs`: the unit waits until the voice says that word in the scene, then goes at full speed (`on almost|runs`: whichever comes first).
  `a+b` moves both. Each phase starts where the last one ended, or `phase x day from y`.
- **Story:** `# Chapter | hook | Short title | Question?` starts a chapter; the first is the opening. Every chapter with a hook becomes a Short (15 to 180 s).
  The voice opens the Short (not the long film) with the question: something odd that somebody famous did, in words a child knows. After it, one sentence can say
  when and where we are, because nobody has seen the chapter before.
  After the opening, `## The whole battle in one minute` starts scenes of their own for the opening's Short: the question, what happens, the end and the answer,
  in under 60 seconds (about 130 words). Shapes that work, and never the same one twice in a row, because one formula wears out:
  a chain of problems ("But... So...", often told to "you"), a plan that looks stupid and is proved right, somebody who is trusted and should not be.
  Danger in the first picture, one everyday comparison, and a last line that brings the beginning back. Say the hero's name when the camera should find him. Without it, that Short is only the opening of the film, which stops before anything is answered.
  `## Short: name | hook | title`, at the end of the file, starts one more Short with scenes and words of its own (`film_<battle>_<name>`), under the same rules.
  Scenes: `[battle phase]`, `[hero name phase]`, `[quote name | words | source]`, `[map lon lat km: mark Place | Label | blue; route A > B red; route A > C blue plan (a road nobody walks); swords Place; pulse Place]`.
  `[board name | fight 0-1 .8; crack 2]` shows a scene of a planned set, for the one Short that has to be as good as we can make it: `web/stage/<battle>.js` builds the
  place and says what is seen, sentence by sentence (`say: 2` starts a shot with the third sentence, `at: .5` half way through it). After the bar: what is heard, from
  which sentence to which (counted from 0), and how strong. Sounds: water, fire, elephants, fight, feet, hooves, hammer, crack, horn, whoosh, knock, horde (a huge army coming nearer: war cry and shaking ground), rocks (rolling down a hill), laugh, crunch (a foot on something sharp) and blow (iron on a shield; the last three may say when: `blow 2.9` is heard when nine tenths of the third sentence are spoken), hush (music and noise fall away, single sounds stay). `web/stage/alesia.js` is the example.
  `[scene march.low, march.above 2 | feet 0-1 .8]` is the same without writing any code: ready scenes (`web/stage/scenes.js` and, where a story needs a place or a thing of its own, `web/stage/places.js`), one picture after another, each with its own movement.
  Behind a name stands the sentence it starts with, counted from 0 (`1.4` = 0.4 of the way through the second one; left out, the pictures take one sentence each), `them` if the other army does it or the name of a main character if the picture is about that one (`speech.leader arsinoe`), and a light if it is not the usual one.
  Real recordings (`sounds/`, CC0) lie on top of the computed ones: `recorded(rng, 'clash')` in `sound.py` takes another one each time, at another speed. A new file is called `<kind>_<number>.wav`: mono, 48 kHz, 16 bit, the hit at its start.
  Left without sounds, every scene brings its own. The scenes:
  march (low, side, above, elephants, blocked: the road is closed and they turn back, shut: the way back is closed as well, slopes: we look up from between the trapped men, and `them` stands on the hill, yoke: beaten men walk under a low gate, home: and walk home, guide: a shepherd shows the leader the way) · clash (run, close: two men fight right in front of us, above, deep: one part of the line is very deep, thin: the rest stays back, hammer: the deep part strikes, falls: their leader goes down) · flank (above, low) · siege (build, wall, breaks, above) ·
  ambush (quiet, rush) · flight (faces, above, panic: nobody is behind them yet) · camp (fires, above) · speech (leader, men, laugh: leader and men laugh, spy: the shepherd stands beside their leader, pair: two leaders side by side) ·
  hill (wait, down) · river (cross, above, trapped) · city (wall, bank, water, flood, burst, envoy) · wagons (ring, low, fire) · pikes (front, side, gaps) · charge (low, side, wait, lines, elephants) · signal (horns) ·
  bread (eat, hungry, roots, throw, look, hide) · well (salt, bad, dig, found). The river scenes need `river` as the land, well.salt and the sieges by the sea `coast`.
  Who is in them stands once at the top of the file: `set: ra rb | sa sb sc | valley`, our units, their units (as in `units:`; the first on foot fills the ranks), and plain, valley, hill, river or coast.
  `battles/caudine.txt` is the example. The heavy things in them (posts, tents, towers) come from `web/stage/things.js`, the breaking wall from `web/stage/ruin.js`.
  From one picture to the next the camera flies (`fly: .7`, seconds, when both show the same place) or turns its head (`whip: [.28, 0]`, sideways and up, when they do not), so the film never stops or jumps.
  `{BIG WORDS}` appear on screen with the sentence after them, `{^BIG WORDS}` also show that moment from above, `{*BIG WORDS}` the wall or the stakes that stand there, from near.
- `poster: saladin | sting | NO WATER | .6` is the YouTube cover: a shouting face in front, that phase seen from above behind it, up to three words in
  capitals (what happens, true, never "the whole battle"), and how far into the phase (.6 if not said). The first `poster:` line is for the 3 to 5 minute
  version, a second one for the long film. For the three Python battles they are in `casting.POSTERS`. Without one, the `thumb` words are used.
- `moving: part3` is a test of 24 Dec 2026: in that Short the camera never stands still.
- `speed: 1.08` makes the voice a little faster in this battle (0.95 without it, about 140 words a minute; 1.08 is about 160). Set it before the first drawing.
- `long: no` makes Shorts only.
- `brief: Title | 0 3 7 8` also makes the whole battle as a 3 to 5 minute wide video out of those scenes of the long film (count from 0, title cards included).
  Scene 0 opens on danger, asks a question in the first two sentences and shows it in big words, and does not say who loses; the last scene says what the battle changed.
  They must tell the story on their own. Almost nothing is drawn again. For the three Python battles the lines are in `casting.BRIEFS`.

The first three battles are older Python files in `episodes/` with their cast in `casting.py`.

**Main characters stand out (Avles's rule).** Everybody the story is about gets their own `star` look in `LOOKS`: a head, armour,
cape and horse that nobody else wears, true to what the sources say about them where they say anything (Hannibal lost an eye). List
them under `characters` with the unit each one `leads`; they then ride in front of it with a gold ring and name tag, the camera goes
to them when the voice names them, and no two people may look alike (`test_main_characters_look_like_nobody_else`).

## Files

| File | Job |
| --- | --- |
| `make.py` | the one command |
| `render.py` | episode to job, headless browser, ffmpeg, resume |
| `library.py`, `battles/` | a whole battle from one text file |
| `casting.py` | looks, sides, light, Shorts, thumbnails |
| `voice.py` | Kokoro narration, cached |
| `sound.py` | score, battle sound, mastering to -14 LUFS |
| `atlas_layers.py` | campaign map data |
| `web/` | the 3D engine: figures, battle and its director, maps, light and film look, titles |

Settings: `CINE_BROWSER` (browser path), `CINE_BUILD` (cache folder), `CINE_WORK` (output folder), `KOKORO_DIR` (voice models),
`CINE_SOFTWARE=1` (no graphics card, very slow, for tests).

three.js is MIT licensed (`web/vendor/LICENSE`). Cinzel and EB Garamond are under the SIL Open Font License. The movements of the men on foot are made from KayKit Character Animations by Kay Lousberg (www.kaylousberg.com), CC0 1.0.

## How bodies move

`animate()` in `web/figures.js` moves every man, horse, elephant and cart on the graphics card. `iAct` holds the gait, the fight and the fall of each one.
Fight below 1 is a normal fight, 2 is hammering on something, and 3 or more is a duel: `duel()` in `web/stage/stage.js` gives two men their blows, blocks, hits and the loser's fall; `duels()` in `scenes.js` fills a front with such pairs. Film them from the side.

Men on foot use ready-made movements: `moves.py` turns the KayKit files into `web/moves.js` (a place and a turn for 14 joints, frame by frame), and the shader blends what a man is in the middle of: idle, walk, run, five blows with a guard between them, a parry, a hit, cheering, two ways to fall, and `fight: 2` for work with a mallet. What we add ourselves: the timing of a blow (slow wind-up, strike in four frames, a stop when it lands), feet that stand still while they are on the ground (`plant()`; `STEP` says how long a step is), shields that stay in front, levelled spears, faces, and arms that point. A new movement: one line in `CLIPS` in `moves.py`, run it, and `take(M_name, ...)` in the shader. Riders and animals keep movements of their own: a trunk that bends and turns, and a gallop with a bending back.

Heavy things that break are worked out once with real physics (Rapier, Apache 2.0) and only played back: `physics/alesia_wall.mjs` gives every post and rail its weight, lets the crowd push, and writes where each piece is, 30 times a second, and when it hits the ground to `web/stage/alesia_fall.js` (113 KB). `web/stage/ruin.js` plays any such file. At most 50 pieces; Rapier itself is never needed to draw a video.

Faces act by themselves (`faces` in the shader of `web/figures.js`): who flees is scared and looks over his shoulder, who strikes grits his teeth, who is hit or falls opens his eyes and mouth wide, everybody blinks and looks about. Two men in five have worried brows (`worried`, `afraid()` in `alesia.js` picks them). Mouths are only on the 160 men nearest to the camera.
`apart()` in `web/battle.js` keeps bodies from standing in each other.

## Rating a finished video

`python rate.py build/all/emperors/film_x/final.mp4` sends the file to Gemini (free plan, key from `.env`) and asks for nine scores, twice, each time in a new conversation. `python rate.py --table` lists every rating so far. The goal for a video is 9 overall. Never change `QUESTION` to get a better number: a changed question starts a new series, and its scores do not compare with the old ones. Gemini's score is one AI's opinion, so check it against views and % watched.
