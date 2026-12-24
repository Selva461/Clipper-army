# Segment Zero and BuildBruhh: picture and sound (24 Dec 2026)

## How this was measured
- Each video was stepped through every 0.25 s in the browser. A "scene change" is a picture jump that stands out from the frames around it (code below). "Motion" is the middle value of how much the picture changes between two samples (0-255 scale). Fast wipes count as scene changes. Brightness and texture affect motion, so compare it only roughly.
- Gemini Pro described 5 videos. It was not reliable on cuts (see "Gemini check" below), so every cut number here is measured. Sound notes are Gemini's only and were not checked by ear.
- Views are public YouTube counts on 24 Dec. Watch time is unknown. This shows what goes together, not what causes views.

## Segment Zero, recent style (the rival stories, from "Why This Town Removed Every Traffic..." / train sand era on)
| Video | Views | Scene changes per minute | Motion |
|---|---|---|---|
| Train sand | 5.1M | 9 | 22 |
| Czech tank trap | 4.8M | 5 | 26 |
| Tank in a ditch | 4.6M | 11 | 25 |
| Trains climb a hill | 4.2M | 12 | 21 |
| Tiger vs tractor | 3.1M | 8 | 30 |
| Trains idle all night | 1.6M | 6 | 34 |
| Truck vs little post | 1.2M | 10 | 45 |
| Bismarck vs biplane | 384K | 18 | 22 |
| Airbag leak | 141K | 13 | 25 |
| Train hoses | 87K | 19 | 35 |
| Bus jumps bridge | 64K (newest) | 14 | 33 |
| Old radar | 51K | 28 | 23 |
| Paris potatoes | 45K | 24 | 34 |
| Stolen sand | 45K | 23 | 19 |
| Winged tank | 40K | 17 | 24 |

All 7 hits (1M+) have 5-12 a minute; all 8 weak ones (under 400K) have 13-28. The pattern was found on the first 8 and then checked on others with the same code: it held for all 7 further recent ones.

## Where it does NOT hold
- Older Segment Zero style: Empty lawn 3.6M has 34 a minute; Gym class tunnel 4.2M has 14; Bats 43K has 17.
- BuildBruhh: the 6.8M treehouse Reel has about 20 a minute (Gemini counted 52 cuts in 160 s, not hand checked); the weak pet dinosaur video has almost none.
- Most weak recent videos are newer than the hits, and topic differs too, so age and topic are mixed in.

## Ours (Emperors at War on YouTube)
| Video | Views | Scene changes per minute | Motion |
|---|---|---|---|
| Zama "He stopped in the middle of a battle" (new engine) | 293 | 7 | 6 |
| 300 Spartans (older) | 364 | 9 | 8 |

We already cut as rarely as their hits, but our picture moves about a third as much as any video of theirs (19-45). After about 40 s, Zama is close to a still picture. Their weak videos also move a lot, so motion alone does not make a hit.

## Seen in the hits (checked on stills)
- One main place for most of the story, with the camera gliding through it. Train sand has no full-picture jump for its first 15.75 s.
- Problem on screen in the first frame, already happening: sand being poured, a tank nose-down in a ditch.
- Season or weather changes the colour of the same place (summer green, fog, autumn).
- See-through "x-ray" view, glowing cyan and gold, at the moment of the answer: train sand 52 s, tank trap 52-54 s.
- A short everyday comparison just before the answer: socks on a kitchen floor (42 s), stepping on a toy jack (44 s), roller coaster (46-48 s). NOT proof: the weak hoses video does it too (a bus, 40 s).
- Captions 1-3 words, white, low centre; same in hits and weak ones, so not a difference.

## Sound (Gemini only)
- Segment Zero: folk-style music the whole way, a small sound for each object that moves, never fully silent. Same in hits and weak ones.
- BuildBruhh treehouse: music stops completely at 2:23 for the emotional ending, then slow piano.

## Gemini check, train sand
Its cuts at 16, 41 and 45 s and wipes at 20, 24, 28 and 35 s match the frames. Its "hard cuts" at 5, 7, 12, 13, 14, 49 and 59 s show no matching full-picture jump at the 60-point level; two of those (near 53 and 60 s) are smaller jumps the rule counts.

## Proposed test for Emperors (not applied)
One Short: 12 or fewer scene changes a minute AND the camera or crowd always moving (motion 20+), one battlefield whose light changes, an x-ray view at the answer. Judge at 72 h against the median of the other new Shorts.

## Scene-change rule
36x64 frames every 0.25 s; q = mean RGB difference; scene change if q >= 44, q > 1.55 x median of the 5 samples on each side, and q is the largest within 3 samples.
