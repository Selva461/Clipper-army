# Disney's 12 animation principles, rewritten as rules for our Shorts (17 Dec 2026)

**Source:** the "12 basic principles of animation" come from Disney animators Frank Thomas and Ollie Johnston in
*The Illusion of Life: Disney Animation* (1981). People often remember it as being from the 90s. Disney used these
rules for hand-drawn characters. Below, each one is turned into a rule a renderer or a checker can test on our
videos: the 3D low-poly / cartoon story Shorts, the history battle Shorts, captions, title cards and background
montages. The second table adds what the 1981 book couldn't cover: a 9:16 phone feed where people swipe away.

Tags: DECIDED = a rule we choose. UNVERIFIED = a sensible guess that our retention data hasn't tested yet.

## The 12, as rules

| # | Disney principle | What it means | Our rule (checkable) |
|---|---|---|---|
| 1 | Squash and stretch | Objects keep their volume but deform when they move or hit something | Every impact (slam, punch, door, car stop, caption pop) has a 2-4 frame squash of 10-20% on its axis, and volume is kept (x times y stays about 1). Caption words pop in at 120%, then settle to 100% over 4 frames. |
| 2 | Anticipation | A small move the other way before the big one | Every big action (throw, charge, reveal, zoom) starts with 4-8 frames going the opposite way. A camera push-in on a reveal starts with a short pull back. |
| 3 | Staging | Show one idea at a time, as clearly as possible | One subject per shot, centred in the safe zone (x 65-888, y 288-1248). The subject reads as a clear silhouette at phone size (test: a 135x240 thumbnail). Nothing else moves while the key line is spoken. |
| 4 | Straight ahead and pose to pose | Draw frame by frame, or set key poses and fill in between | Pose to pose by default: 2-4 key poses per beat, eased in between by code. Fire, dust, crowds and water are simulated straight ahead. |
| 5 | Follow-through and overlapping action | Loose parts (hair, cape, flag) keep moving after the body stops, and parts move at different times | Capes, flags, banners and hair settle 6-12 frames after the body. Head, arms and torso never start or stop on the same frame (2-4 frame offset). Text lines slide in 3 frames apart, not all together. |
| 6 | Slow in and slow out | Motion speeds up and slows down instead of jumping | No linear motion. Every move uses ease-in-out (cubic or stronger). Camera moves ease in over at least 8 frames. |
| 7 | Arcs | Natural movement follows curves | Limbs, thrown objects, arrows, spears and camera orbits move on arcs, never straight lines. Exceptions: lasers and bullets. |
| 8 | Secondary action | A smaller action that supports the main one | Each shot has one supporting motion (breathing, dust, a flag, an eye blink, background troops) at about 20-30% of the main action's speed. It must never pull the eye away. |
| 9 | Timing | The number of frames sets the weight and mood | Heavy things (armies, elephants, doors) move over 12-24 frames. Light things (hands, birds, captions) move over 3-6. A shot cuts every 2-3 s, matching our background rule. |
| 10 | Exaggeration | Push past real life so the point reads clearly | Key poses are about 20-30% bigger than real life: faces, recoils and army sizes. History stays factual: we exaggerate the motion, never the facts. |
| 11 | Solid drawing | Shapes have weight, volume and 3D form | Low-poly models are lit with key, fill and rim light, so the form reads. Nothing is ever shown flat to the camera, and the camera sits 10-30 degrees off-axis. Characters' heads are 1.3-1.5 times real size (already in rig.js). |
| 12 | Appeal | Characters people want to watch | Each character has one simple shape idea (round = friendly, angular = villain), a bright accent colour and big readable eyes. The hero and villain are told apart by silhouette alone. |

## Better: 8 rules the 1981 book couldn't have

| # | Rule | Why | Check |
|---|---|---|---|
| 13 | Motion in frame 1 | Swipers decide in under a second | Something is already moving on frame 0. No fade-in from black. The title card animates in, already in motion. |
| 14 | Watchable on mute | Avles's standing rule: the background must entertain on its own | Turn the sound off and watch 10 s: there's a new visual event at least every 2-3 s. |
| 15 | Sound on the frame | A hit that lands one frame late feels cheap | Every impact has a sound effect within ±1 frame (33 ms at 30 fps). Caption words appear on the spoken word (Kokoro spans), never before it. |
| 16 | Story drives the camera | Disney staged for one viewer in a theatre; a phone needs the camera to explain | Calm beat: wide shot. Twist: fast push-in on a face or object. Low point: slow drift. Payoff: a whip-pan or smash cut. |
| 17 | Phone readability | 9:16 on a 6-inch screen | Captions at least 64 px high, 3 words at most on screen, with a 6 px stroke. Key objects take up at least 15% of the frame. |
| 18 | One idea per 2-3 s shot | Matches the cut rhythm of story Shorts that hit 5x their channel's median views (15 Dec study) | One beat of narration equals one shot. A shot never holds over 4 s unless the camera keeps moving. |
| 19 | Loopable last frame | Shorts replay, and a loop lifts average view duration (UNVERIFIED for us) | The last frame matches the first frame's colour and framing, so the replay feels continuous. |
| 20 | Same look on every channel's videos, different look between channels | Avoids YouTube's "mass-produced, only superficial differences" signal and keeps each channel recognisable | Each channel has its own fixed palette, shape style and camera grammar, saved in one style file. |

## How we use this

- The renderer reads one style file per channel, with the frame counts and easing from rows 1-12.
- `storycraft/video_check.py` can test rows 13, 15, 17 and 18 automatically on every render (frame-0 motion, sound-to-hit offset, caption size, shot length). Rows 3, 11 and 12 need a human look, so Avles checks those once per new style.
- Kill line, from the bold-bets rule: if a style keeps under 30% average watched after about 10 posts, we drop it the same day.
