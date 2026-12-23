# Gemini Pro reviews the Emperors reels (23 Dec 2026)

Gemini Pro watches public YouTube links for real (it described correct frames at four given seconds). One link per message.

## Rating: Alexander oversleeps (002, old look): 4/10
First 2 s 4, story 6, acting 2.5, camera 5, who is who 4.5, captions 6.5, sound 4, ending 3. One model's opinion, not audience data.

## What it said, and what we did
| Point | Verdict | Done |
|---|---|---|
| Statues with no faces | accepted | mouth, blink, nods, gestures, idle sway, shouting crowds |
| Long still shots, too much map | accepted | Shorts cut about every 3 s, map is a glance |
| Picture does not show what the voice says | accepted | camera stays on whoever is being talked about |
| Shorts cut out of the long film start slowly | accepted, to be tested | `casting.TOLD`; first one: `gaugamela_one_step`, 57 s |
| 12 s of map in a 45 s Short | rejected | contradicts its own pacing advice |
| Cuts of 1.0-1.8 s | partly | about 3 s average; try faster only if retention says so |
| Our made-up sound effects sound cheap | open | not touched: editing sound.py remixes every finished film |

Its numbers come with no retention curves. Compare views and % watched of new and old Shorts before calling anything a rule.

## Bug found
Darius's head floated off his body in his chariot (seen in film_gaugamela_sideways, about 20-24 s). Fixed; files made before this change need drawing again.

## All four ratings
| Reel | Look | Overall | Story | Acting | Camera | Who is who | Sound | Ending |
|---|---|---|---|---|---|---|---|---|
| Alexander oversleeps | old | 4 | 6 | 2.5 | 5 | 4.5 | 4 | 3 |
| Cyrus and the camels | old | 4 | 7 | 2 | 4 | 3 | 4 | 4 |
| Actium | old | 3 | 7 | 2 | 3 | 2 | 4 | 5 |
| Zama, "He stopped in the middle of a battle" | new, before PR 14 | 4 | 4 | 3 | 5 | 7 | 5 | 3 |

The new look helps (who is who, first 2 seconds, sound), but this Short was only the long film's opening: it asks a question, spends 35 of 80 seconds
introducing two people, and stops without an answer. Gemini would rather keep watching Cyrus, "because it actually finishes its story".

**Rule taken from this: a Short never ends on a promise.** The three film openings are no longer Shorts. `casting.TOLD` has a complete story for each instead:
`zama_full_stop` (56 s), `cannae_lose_the_middle` (53 s), `gaugamela_one_step` (57 s). The text-file battles have the same weakness in `_part0`, and often in `_part1`.

## Not done yet
Watch the written Shorts as moving video at full quality, and compare their views and % watched with the older ones.
