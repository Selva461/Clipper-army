# Clipper Army upgrade, 28 Nov 2026

Built on your 28 Nov version (the one on your laptop), not the 25 Nov zip. Nothing that works was removed.
Every new feature is ON by default and has an off switch in `config/daily.json`.

## Install (2 minutes)

1. Close the panel if it's open.
2. Unzip this into `C:\clipper-army` and say **Yes / Replace** to the overwrite question.
   It only contains new and changed code files. Your `.env`, `data\`, `posts\`, fonts and your own
   `config\daily.json` are not in the zip, so they stay exactly as they are.
3. Run `python -m clipper publish-youtube --login` once (adds the free YouTube Analytics permission).
4. Optional: run `python -m pytest tests\test_upgrade.py` (8 quick checks).

## What's new

**1. Angle layer (the originality fix).** Every clip now gets a red banner at the reaction saying WHY the
moment matters, written from real facts only: "Chat clipped this 37 times", "The most rewatched moment of
the stream", "One of the most-clipped Speed moments ever (2021)". Plus up to 3 of chat's top messages pop
in as chat bubbles ("LMAOOO x40"). This is new commentary on top of the stream, which is what YouTube and
Instagram count as "changed", unlike captions and credits. If there is nothing true to say, no banner.
Off: `"angle": false`, `"chat_overlay": false`.

**2. Audio bleep.** Words the captions already star out (soft slurs, "retard") are now beeped in the
sound too. Hard-R still kills the clip like before. Off: `"bleep": false`.

**3. Nudity gate.** Every render is checked frame by frame. With the optional model (below) explicit
frames FAIL the clip so it's never posted. Without it, a rough skin check only warns you to look.
Off: `"nsfw_check": false`.

**4. 59 s YouTube cap.** Shorts over 60 s with any copyright claim are blocked worldwide. YouTube cuts
now stay at 59 s: it drops the replay first, then trims the lead-in, then the tail, never cutting the
stakes or the reaction. Instagram keeps the full cut. Change: `"youtube_max_s": 90` (0 = off).

**5. Visual dedupe.** The audio fingerprint already skips repeats. Now the pictures are checked too, so a
moment re-clipped with music on top, or from a mirror VOD, is skipped as well. Still talking-head
footage is left to the audio check (it would look like everything). Off: `"dedupe_visual": false`.

**6. Lessons loop.** `python -m clipper lessons` pulls your real numbers (Instagram shares per reach,
YouTube % viewed) and writes `LESSONS.md`: which look, streamer, length, moment type and angle line
actually win. Labels are strict: PROVEN needs 8+ clips, REFUTED means stop doing it, HUNCH means keep testing.

**7. Packaging linter.** Before every autopost: blocks posts with no streamer credit, a slur in the
title/caption, an old clip worded as "live/today", over 5 Instagram hashtags, or a YouTube title over 100
characters. Warns on long titles, ALL CAPS and missing angle line. Check a day by hand:
`python -m clipper lint posts\2026-11-29`. Off: `"lint": false`.

**8. Caption spelling fixes.** `config\caption_fixes.json`: "chad" -> "chat", "kai sennat" -> "Kai Cenat"
and so on. Applies to old cached transcripts too. Add any name Whisper keeps getting wrong.

## Optional: the nudity model
No new package needed to run it (OpenCV already does). To create the file once:
GantMan/nsfw_model (MIT licence) on GitHub -> download the MobileNet v2 SavedModel from its releases ->
`pip install tensorflow tf2onnx` -> `python -m tf2onnx.convert --saved-model <folder> --output data\models\nsfw.onnx`.
Not used on purpose: NudeNet and Ultralytics YOLO (AGPL licence, not safe for a paid business).

## Files
New: `clipper/overlays.py, bleep.py, nsfw.py, vhash.py, lengthcap.py, lessons.py, lint.py`,
`config/caption_fixes.json`, `tests/test_upgrade.py`.
Changed: `clipper/render.py, daily.py, autopost.py, captions.py, publish_youtube.py, cli.py`,
`tests/conftest.py`, `README.md`.

## Tested here
78 of your 83 existing tests pass, plus the 8 new ones. Of the other 5, four need the `examples\` video
folder (not in the upload) and one fails inside the edit-DNA crop tracker, which this upgrade doesn't touch
(likely a numpy version difference in my test machine; run it on your laptop to confirm). One real render checked by eye:
banner and chat bubbles land at the reaction, beeps work, QA passes.

---

# Round 2 (same day): the creative side + scale

**Hook engine** (`hooks.py`). Every clip gets 3-10 hook lines (viewer titles, layered versions with the
crowd's real numbers, AI options if you have a free key), each scored on: names the streamer, 4-10 words,
tension, McKeaveney's layers, specific, no generic phrase, no number that isn't in the facts, your own
PROVEN/REFUTED hook types, and the hook types your niche's outliers use. The best one goes on screen from
frame 0; every 5th clip tests an unproven type. `python -m clipper hooks <clip>` shows the options with reasons;
`--use 2` re-renders with option 2 for a second run.

**Packaging** (`packaging.py`). Title and cover text chosen together so they never repeat each other;
title names the streamer in the first 5 words and fits 60 characters. Cover = the sharpest, biggest-face
frame at the reaction with big text (chat's own reaction, the clip count, or "<name> LOST IT").
YouTube gets it as the thumbnail; Instagram gets that frame. Instagram captions now carry a "Send this to..."
line (sends per reach is Instagram's top signal).

**Retention** (`passages.py`). After posting, `lessons` pulls each Short's real retention curve, splits it
into 2.5 s passages with the words said, compares with your usual loss, and writes KEEP / CHANGE / CUT with
the exact command. Lessons now has a Lessons Table (IDs, status, date) and a Hormozi loop: your 12 best vs
12 worst clips, EXPAND/NARROW volume advice, and winners to re-run with a new first line.

**Accounts + batch** (`accounts.py`). `config/accounts.json` (start from `accounts.example.json`): many
YouTube channels and Instagram accounts, each with its own login, niche, daily cap and schedule.
`python -m clipper batch --clips 30` makes 30 clips now and gives each to ONE account per platform.
Autopost stops at YouTube's API units (about 6 uploads a day per Google project in total) instead of failing.

**Campaigns** (`campaigns.py`, Eddie Cumberbatch's Propaganda system). `config/campaigns.json` brief per
campaign: streamers, 3 locked formats, rate per 1K, must-include tags (#ad), banned words. `review` approves
or denies clips with a reason; `report` shows views, money earned at the rate, the weakest format to replace
this week, and the links to submit now.

**Also**: lint blocks "comment X below" bait; the chat bubbles now really read the radar's chat (bug fixed).

Tests: 96 of 100 pass here. The 4 others need the `examples\` folder (the offline IShowSpeed test clips),
which wasn't in the upload; they run on your laptop. Also fixed: the edit-DNA crop tracker crashed on a
rare "degenerate" frame match (seen with a newer OpenCV); it now skips that frame. See `RESEARCH-MAP.md` for every research file and where it lives.

---

# Round 3: your Meta AI research loaded

- `config/reference_reels.json`: 26 real clip-page Reels from your Meta AI reports (19 winners, 7 flops,
  links kept) plus the winning/losing hook structures. Views weren't visible, so likes stand in.
  Spot check: 3 of 3 links exist; 1 like count was wrong (Meta AI said 140K, the Reel shows 34.5K).
- Hook engine: +0.5 for name-first hooks (how most winners open), -1 for "Top 5 / Ranking" (your research's
  most common flop), and the winning structures go into the AI hook prompt (structure only, never wording).
  With only 26 rows the hook-type boost stays off until there's more data (run more Meta AI slices or `outliers`).
- Instagram captions now follow your caption system: line 1 = a DIFFERENT hook option than the on-screen text,
  line 2 = a rotating family (POV / "No context needed." / "Blink, and you missed it." / "This was not the plan."),
  then ONE call to action (Send). `lessons` scores each family so you can keep your best 3.
- Left out on purpose: comment bait, "wait for it", save bait (rules or fit; see RESEARCH-MAP.md).

---

# Round 4: one lane per channel

- `config/accounts.json` now has **lanes**: one lane = one channel brand (its Instagram + its YouTube if it has
  one). A streamer can be in ONE lane only; the app refuses to start if two lanes share a streamer, if two
  accounts on the same platform sit in the same lane, or if several accounts on a platform have no niche.
- `python -m clipper batch --clips 10` now works lane by lane: each lane's clips come only from its own
  streamers, so every clip belongs to exactly one channel and no two channels ever post the same clip.
- `config/accounts.example.json`: a ready 10-channel setup (Speed, Kai, xQc, Adin, N3on, CaseOh,
  Duke + Fanum, Jynxzi, Sketch, GTA RP) with 10 Instagram accounts and YouTube on 3 lanes (the shared
  YouTube upload quota, ~6/day total, can't feed 10 channels until Google grants more).
- Reddit stories, horror stories and confessions are in the file as planned lanes, switched off. The lane
  system accepts other sources; the AI-video maker for them isn't built yet, and the app says so if you turn one on.
- Each lane's streamers must also be added once with `python -m clipper add-streamer` so the app knows their channels.

# Round 5: the plan, the timetable, one click a day

**New command: `python -m clipper today`** (also the big "Run today" button in the control panel). Each run does whatever is due:
1. Makes today's clips if they aren't made yet: 2 per lane, each lane only from its own streamers. If one lane fails, the others carry on.
2. Posts every slot that is due. The posting window is 04:30–09:30 IST, which is the US evening. Each lane is 6 minutes behind the one before it.
3. On Sunday it runs `lessons`. On Monday and Thursday it runs the campaign `report`.
4. Prints **SUBMIT NOW** with each campaign link posted in the last 24 h, and flags any older than 30 min.
5. Prints today's pitch-plan step if you set a pitch streamer.

**Catch-up for a laptop that's mostly off.** Run `python -m clipper today --install` once. It installs one Windows task that runs every 30 min and 2 min after logon. With "run missed task as soon as possible" (StartWhenAvailable) on, a run missed while the laptop was off starts when it's back on.
- Missed posts go out one per account per run. If you set `late_posts: "hold"`, they wait for tomorrow's window instead.
- A missed Sunday review runs on Monday.
- It never wakes the laptop.
- You can delete the old per-platform autopost tasks.

**`python -m clipper today --show`** prints the timetable and saves it to reports/timetable.md. **`--dry-run`** shows what is due and changes nothing.

**Lanes swapped toward money**, using the campaigns open on 28 Nov:
- CaseOh → **lacy** (Lacy GTA 6 pool, $12.5K).
- Jynxzi → **sypherpk** ($2/1K, cap $500).
- gta_rp gains **arthurtv** ($1.50/1K).
- `config/campaigns.example.json` now lists the 6 real open campaigns: Speed/Expedia, N3on R3born Ep 2, SypherPK, Lacy pool, Sketch pool, ArthurTV GTA. Each entry has its rate, cap, allowed footage and where to submit.

**Footage-locked campaigns** (Speed: only the 6 Nov stream; N3on: only Ep 2; Lacy: only the marathon) are set to `auto: false`. The autopilot cuts fresh streams, which those briefs reject, so daily clips are not tagged #ad for them. Cut those clips by hand from the allowed footage with `find-stream` / `cut`, then submit them.

**New streamers** in streamers.json (n3on, lacy, sypherpk, sketch, dukedennis, fanum, summit1g, buddha, arthurtv) are marked NOT verified. Run `python -m clipper add-streamer KEY --verify` for each one before its lane goes live.

New files:
- clipper/schedule.py
- config/schedule.example.json
- tests/test_schedule.py (7 tests: stagger, catch-up, weekly catch-up, pitch steps, task XML, make-once-then-post, timetable)

Changed files:
- cli.py
- app.py
- campaigns.py
- config/accounts.example.json
- config/campaigns.example.json
- config/streamers.json

The playbook artifact has a new "30 days, 10 lanes, one click a day" section.
