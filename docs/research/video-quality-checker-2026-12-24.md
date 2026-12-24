# What makes an animated video good, and how a machine can check it (24 Dec 2026)

Asked by Avles: a checker for every video, on everything, with few tokens. The code is in `v2/updates/quality-checker-2026-12-24/`.

**In short:** measure what can be measured, let Gemini judge only what needs eyes, make it look twice before a fault counts,
and write every corrected mistake on a list that is checked on every later video.

Labels: PUBLISHED = a standard or study. OURS = measured on our own videos. JUDGEMENT = sensible, not tested against views.

## 1. Limits used

| Thing | Limit | Label and source |
|---|---|---|
| Flashing | more than 3 large flashes a second stops the video | PUBLISHED, WCAG 2.3.1, https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold |
| Captions | 20 characters a second for adults, shown at least about 0.8 s. We allow 25, because ours follow the voice | PUBLISHED, Netflix style guides (backlothelp.netflix.com 217350977, 360051554394); 25 is JUDGEMENT |
| Voice over music | speech 20 dB above the background is the standard. We test the result: at least 85% of the words must be understood by speech recognition | PUBLISHED, WCAG G56; 85% is JUDGEMENT |
| Loudness | -14 LUFS, give or take 2 | runbook R9.1 |
| Stutter | 20 or more repeated pictures a minute stops it, 6 is noted | OURS: clean videos 0-3, the stuttering story sample about 80 |
| Overall movement | noted under 8 | OURS: Segment Zero's Shorts 19-45, ours 4-13 |
| Nothing moves | 40% of the video or more stops it | JUDGEMENT, set after the two still-map videos below |
| Things rushing past | 10% of the video or more stops it | JUDGEMENT, set after the Agincourt trees |

## 2. What professionals look at

- **Order of importance in editing** (Walter Murch, "rule of six"): feeling first, then story, rhythm, where the eye looks, and
  only then the exact place of things. A perfect cut does not save a story that leaves people cold.
- **Common faults in 3D animation** (teaching critique lists, Animation Apprentice, Game Developer): sliding feet, no weight,
  no settling after a move, everything moving at once and evenly, both sides of a body doing the same, stiff straight paths,
  a pose that can't be read as a silhouette. "Floaty" mostly means weak contact with the ground and no follow-through.
- **Explaining with pictures** (Mayer's experiments, average effect sizes): show it at the moment it is said (1.31), leave out
  decoration that does not help (0.86), put words next to what they describe (0.82), point at what matters (0.70), a human voice
  beats a machine voice (0.74), conversational language beats formal (1.00). These are learning tests, not view counts.
- **Broadcast quality control** (EBU) separates checks a machine can settle from checks that need a person. We do the same.

## 3. Why Gemini is not trusted alone

Studies of video models find them weak at judging movement and physics (TRAVL, arXiv 2510.07550; Physion-Eval, arXiv 2603.19607).
So motion is measured by code, and a serious fault from Gemini stops a video only if it is confirmed in a second look at 4 seconds
around it, at 12 pictures a second. Gemini accepts such clips and picture rates through its API
(https://ai.google.dev/gemini-api/docs/video-understanding).

## 4. What the measurements already found in our own videos

| Video | Found |
|---|---|
| Plot Twist Daily sample 035 | stutters: 25 a second clips in a 30 a second video, about 185 repeated pictures |
| Gaugamela "family" Short | one nearly still map for 22 s, no cuts |
| Gaugamela "chariots" Short of 21 Dec | a still picture for the whole minute |
| Gaugamela "one step" (Gemini 8.0 and 7.5) | movement 12.7, 19 cuts, some rushing at 24-27 s and 37-39 s |

Limits were set while looking at these few videos, so they fit them by design. They need the trial on other videos.

## 5. Good mistakes and bad mistakes

- Bad: the same mistake twice. Each corrected mistake is on the list and always stops a video. It started with 13 real ones.
- Good: a new idea that comes out a bit rough. Test videos may score one point under the bar.
- A new serious fault, once confirmed, is added to the list by the checker itself.

## 6. Not proven yet

- That a higher score means more views. After about 30 checked videos with 72 hour numbers, compare the two and drop checks that tell nothing.
- How often Gemini is wrong on our videos.
- How many videos a day fit the free limit. Seen on the laptop: `gemini-3.7-flash` stops at 20 questions a day, and Google counts
  per project and per model, with the day ending at midnight Pacific (https://ai.google.dev/gemini-api/docs/rate-limits). So the
  scoring model is used only for scores, only for videos nothing else has stopped, and the fault hunt goes to the first of four
  other models that answers.
- The bar of 7: our best rated video has 8.0 and 7.5, old-look Shorts got 3-4 in the Gemini app (another question), so many of those may be held.
