# Plan for the battle animation engine (25 December 2026)

Decided by Claude (architect) after asking Gemini Pro to attack the plan. Avles asked for a vision before more is rebuilt.

**Vision:** small toy armies with real weight, where every picture tells the story even with the sound off.

## What the engine must be able to do
1. People move with weight: feet stay where they are put down, blows start in the body, falls drop.
2. Every spoken sentence is visible at the moment it is spoken.
3. Up to 5,000 men, a 60 second Short drawn in about 5 minutes on the laptop, any frame in any order.
4. A new battle is mostly a text file.

## Steps, how each is measured, and when we stop
| Step | What | Free tool and licence | It worked if | Stop at |
|---|---|---|---|---|
| 1 | Own movement, second version (built 25 Dec) | none | movement 7.5 or more in both ratings | two drawings |
| 2 | Ready-made movement for about 12 actions, stored in a table the engine reads for every man | KayKit Character Animations (CC0, 161 movements for toy figures), proposed 25 Dec, not tested; second choice Mesh2Motion (CC0, without the clips tagged quaternius); CMU motion capture (free for commercial use, may not be resold as data); Blender to convert (GPL, output is ours) | movement 8.5 or more; drawing time not above 5 minutes | 12 actions |
| 3 | Eight reusable scenes: march, clash, flank, siege, ambush, flight, camp, speech | none | a new Short from text to finished file with no new scene code | 8 scenes |
| 4 | Real physics, worked out once and stored, for heavy things only: walls, carts, gates | Rapier, deterministic build (Apache 2.0) | no rater calls a thing weightless | 50 things per scene |
| 5 | Acting for the few people near the camera: where they look, what they hold | none | no rater says "stiff" about a close picture | 10 people per film |

Tests go along with every step instead of being a step: men stand on the ground, nobody appears during a camera flight, enough space between men. A look at a contact sheet before every full drawing.

## Where Claude and Gemini differed
- Gemini wanted the automatic checker deleted as a trap. Agreed for a general checker; the few cheap tests above stay, because they already work.
- Gemini wanted eyebrows dropped. Kept: they exist, cost nothing, and scared or sad faces made scenes readable (bread cart, flight).
- Gemini put reusable scenes before physics. Agreed: that is what makes more videos.

## Biggest risk in step 2
Gaps at shoulders and hips when recorded movement turns stiff toy parts, and sliding feet. Answer: convert to our own body parts beforehand, round overlapping joints, and drive each step by the distance walked. First test: one walking man beside the present one, before anything else is converted.

## Lessons of 25 December that led here
- The "mechanical" look had one clear cause: arm and leg of the same side swung together.
- Repairing a disliked moment did not raise the score (PR 34, 7.5 and 7.5). Telling the sentence with another action is the new rule.
- Do not use: LAFAN1, Bandai-Namco motion data (non-commercial). Mixamo is allowed in videos, but the files may not be passed on, and our repository is public.

- Quaternius: its licence of 28 August 2026 forbids passing the files on, and our repository is public. Dropped.

Sources: kaylousberg.itch.io/kaykit-character-animations, github.com/Mesh2Motion, quaternius.com/license.html, rapier.rs/docs (licence, determinism), mocap.cs.cmu.edu (home page and FAQ), blender.org/about/license.

## What the engine still lacks (evening of 25 December)
Gemini Pro (Neon, high) was asked for gaps and free resources; Claude judged the answers and read the pages named below. Weak parts in the ratings: animation 4 to 4.5 and sound 5 to 7 (strict model).

| Gap | Decision | Why |
|---|---|---|
| Sound is all computed, no recording | **Add recorded blows, wood and steps**: Kenney Impact Sounds (130 files) and RPG Audio (50 files), kenney.nl; Tinysized SFX on OpenGameArt (96 files, 13.2 MB). All three pages say CC0 | Fixes the second lowest score, costs no drawing time |
| Blows without weight | Own code: hold 2 to 3 frames at contact, the hit man recoils in the same frame | No download does this; costs no drawing time |
| Camera without punch | Own code: a short shake that fades after each big impact | Same |
| Faces | Already there (brows, mouths); widen, don't replace | A picture atlas would change our style |
| Crowd in step | Not `@three.ez/instanced-mesh` | We already read baked movement per man from a table on the graphics card |
| Dust and sparks | Not three.quarks | It simulates live; our frames are computed from time, in any order |
| Props | Not Kenney Mini Arena or Castle Kit for now | Another style, and medieval castles are wrong for ancient battles |
| More sound packs | Not SpritePilot, SFXMint, Soundza | Kenney and OpenGameArt cover the need; who recorded the others is less clear or already the same sources |
