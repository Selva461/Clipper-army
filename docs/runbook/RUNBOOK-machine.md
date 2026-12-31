# Clipper Army master runbook: machine version

Version 1.23, 25 Dec 2026. Owner: Avles. Readers: Claude sessions, project threads, any coding agent.
Plain-English twin: `docs/runbook/RUNBOOK-plain.md` (same steps, same numbers, written for Avles to check).

---

## R0. How to use this runbook (read first, every session)

R0.1 **This runbook is the process.** Every create / script / voice / render / check / post / measure / learn step
follows the step here. Do not improvise a step that exists here, and do not "improve" a step silently.
(STANDING, Avles 20 Dec 2026.)

R0.2 **Precedence**, highest first:
1. Avles's newest message in the current thread (his words beat everything below it).
2. Hard limits (R1.1). Nothing overrides them, including Avles's "go crazy" rule.
3. This runbook.
4. Project memory `/channel_private/` notes and research docs (`docs/research/`). They feed the runbook; where they
   disagree with it, the runbook wins until the runbook is changed.
5. Your own judgment.

R0.3 **Unknown step procedure** (when a task needs a step that is not written here):
1. Search this runbook, then memory (`memory_list /channel_private/ include_preview`), then repo `docs/research/`,
   then the research handbook. Reuse what is already known. Never re-research a settled fact.
2. If still unknown: research how the best creators do it. Rule from `bold-bets-rule.md`: study outliers (10x+
   their own channel median), not averages. Prefer official pages (YouTube Help, Meta docs) for rules.
3. Copy the method, adapt it to our system, tag every claim VERIFIED / UNVERIFIED / MODELLED / DECIDED.
4. Do the task with the new step.
5. Add the step to BOTH runbook versions (same PR), add a line to R22 change log, save the finding to memory
   (summary) and repo `docs/research/` (full doc).

R0.4 **Changing the runbook.** Only Avles changes a step, or a step is added via R0.3. Every change: edit both
versions, bump the version, add a change-log line (date, what, why, who). A step marked PROPOSED is not in force
until Avles says yes; a step marked CURRENT is in force.

R0.5 **Tags:** VERIFIED = official page or our own measured data. UNVERIFIED = third-party/single source.
MODELLED = our maths. DECIDED = Avles's choice. CURRENT = in force now. PROPOSED = not yet approved.

R0.6 **Before you change more than 2 files**: re-read `AGENTS.md` / `CLAUDE.md` (project quality rule).

---

## R1. Hard limits and standing rules

### R1.1 Hard limits (never broken, by anyone)
- Nothing that risks a ban/strike: no reused/others' content, no copyright music or footage, no fake engagement,
  no spam, no mass-identical uploads. One terminated channel bars the owner from every channel (VERIFIED, YT).
- Nothing illegal. No race-bait or humiliation-by-race shock (DECIDED 20 Dec).
- Nudity: skip the item. A blur is never enough. Hard-R slur rejects the item; other slurs masked + bleeped.
- No paid services, no card details. Keys only in `C:\clipper-army\.env`. Never print, log or ask Avles to paste a key.
- No phone/remote-access apps (Tailscale, ntfy, Telegram...). GitHub is allowed ONLY for code backup and docs.
- Never overwrite working code: back up first into `C:\clipper-army\backups\_backup_<date><letter>\`; never paste
  an older copy over a newer file.
- No war content outside the Emperors at War history channel; topics must work worldwide (DECIDED 15 Dec).

### R1.2 Standing decisions (in force until Avles changes them)
| Rule | Source |
|---|---|
| Go crazy: pick the highest-ceiling option, run 3-5 bets in parallel, each with a kill line; never fall back to a "safe" version | bold-bets-rule.md, 17 Dec |
| /sharpen or /in-your-own-words from Avles = act immediately, craziest option for every [your call] | 17 Dec |
| Avles's ideas are inputs: judge, merge, replace, or open a new account; don't replace a working channel blindly | 15 Dec |
| Rebuild on good system design; fix root causes, never stack patches | 17 Dec |
| Answer from existing research first; save findings to memory + repo docs/research + laptop docs/research | 15 Dec |
| Research in saved chunks so a usage-limit stop loses nothing | 15 Dec |
| Code: Karpathy guidelines + Ponytail + no stubs/TODOs + never weaken tests (AGENTS.md) | 29 Nov, 10 Dec |
| Proper capitals on all on-screen text (names right, rest sentence case) | 30 Nov |
| Story backgrounds must be watchable muted on their own | 17 Dec |
| Reddit-style title card is the thumbnail/cover of every story Short/Reel | 17 Dec |
| 3D/animated story house style = cartoon look, comic as backup; code-drawn flat icons/cartoons rejected | 3, 17, 20 Dec |
| Panel/dashboard never needs a manual refresh | 30 Nov |
| Storage (Avles 21 Dec, replaces the 30 Nov rule): no scheduled cleanup job. Per video, once it is live on every platform it goes to (YT published + IG/FB published or failed), the factory `archive` stage uploads final.mp4 to that channel's own Google Drive ("<channel> archive" + index.csv), checks the Drive size equals the laptop size, then deletes only the big files (*.mp4, *.wav). Scripts, captions, thumbnails, meta stay (remake sources; R14A.9). Never delete code, .env, sign-ins, models, backups, docs. Emperors finals likewise: Drive first, never deleted before the copy is proven | 21 Dec |
| Emperors at War: facts only (per-video OK replaced 23 Dec by the standing posting OK below) | 16 Dec |
| **Channel content is Claude's call** (Avles 23 Dec: "I give you every freedom. Just push it to monetization and make me money"). Current plan: R2.3 + `/mnt/project-files/plans/channel-monetization-plan-2026-12-23.md` (PR 16). Replaces "at least 2 a day per channel" for PTD, Peak Stream and ChatClipIt, and the story long-form lane | 23 Dec |
| **Standing posting OK** (Avles 23 Dec: "Posting, you don't need to ask me. Just if it goes for views, you push it"): every video that passes our checks (R9.3/R9.4) posts on every channel without asking first. Checks and hard limits stay. channels.json `needs_ok` = false for all channels | 23 Dec |
| Anything Avles has to do in the dashboard is ONE button click, never a command to copy or run. Missing button = build it | 23 Dec |
| Every error, however small, is checked and fixed (root cause) each time it appears; never ignored as noise | 23 Dec |
| Current focus: Emperors at War, Instagram especially (IG Emperors/002: 1,387 views, 46.6 s avg watch in 24 h vs story channels ~0 views) | 23 Dec |
| Every reel script Avles asks for by hand uses his 2-stage method (R4.6) | 15 Dec |
| **Audience = the whole world, not US-first** (replaces "US/high-paying preferred"). Every channel follows R12A | 21 Dec |

---

## R2. System map (where everything is)

### R2.1 Machines
- **Laptop** (Windows, `RANJJAN-M1QNLOSS`), root `C:\clipper-army`. Mostly off overnight; Avles at it after 11 PM IST.
  The laptop thread "Build a new clip posting setup" OWNS laptop code. Other threads send laptop work there
  (via the coordinator) instead of editing the laptop themselves.
- **Cloud sessions**: can't reach youtube.com pages, Wikimedia, Hugging Face. Use the laptop's built-in browser for
  reading YouTube pages (transcript panel in the UI, videos played MUTED).
- **Repo** `Selva461/Clipper-army`: docs (research, runbook) via PRs into `main`; laptop code backup branch
  `laptop-backup` pushed by the laptop task (laptop git authed as Selva461).

### R2.2 Laptop layout (CURRENT)
| Path | What |
|---|---|
| `v2\` | Story system. Run commands from here with `..\.venv\Scripts\python.exe` |
| `v2\factory\` | The factory: `python -m factory tick|status|ok|hold|login|budget|install-task` |
| `v2\factory\channels.json` | All per-channel numbers (slots UTC, buffer, policy, AI limits). Change numbers here, not in code |
| `v2\data\ledger.db` | SQLite ledger: videos, posts, metrics, retention, bets, genes, events, tokens. Single source of truth |
| `v2\data\factory.log`, `factory.console.log` | Run logs (console log = scheduled pythonw runs) |
| `v2\data\bank_<a|b>\` (+ `_unjudged`, `not_rendered`) | Written stories waiting to render |
| `v2\data\yt_story.json`, `yt_story_b.json`, `yt_chatclipit.json`, `yt_emperors.json` | YouTube logins |
| `v2\fastcraft.py`, `v2\v3.py`, `v2\storycraft\` | Writer, renderer, checker |
| `v2\work\emperors\inbox\` | Drop folder for Emperors episodes |
| `v2\dashboard\` | "My Channels" dashboard, http://127.0.0.1:8765 (Desktop shortcut) |
| `docs\research\`, `docs\runbook\` | Laptop copies of research and this runbook |
| `docs\posting-process.md` | Older posting process note (superseded by R10-R12 of this runbook) |
| `backups\` | All backups |
| `clipper\` | Old v1 stream-clip app (left running untouched; v1 rules in R1.1 still apply to it) |
| `.env` | Keys: Gemini, Groq, `IG_ACCESS_TOKEN_STORY`, Pixabay, `LOGIN_HINT_<CHANNEL>` |

### R2.3 Channels (CURRENT, 20 Dec)
| Key | Name | Account email | Content | Platforms |
|---|---|---|---|---|
| `story` | Plot Twist Daily (PTD) | plottwistdaily16 | Stories STOPPED 23 Dec; channel RESTS (already-scheduled videos still go out). PTD vs Peak Stream test CLOSED 24 Dec: no winner (PTD 21 public videos, 5 views; Peak 19, 3 views). Gets a format only after the Peak Stream machines films are judged | YT, IG, FB |
| `story_b` | Peak Stream | peakstream27 | Stories STOPPED 23 Dec. Next: English "how machines work" films on the v2/invent engine (R8.3B), started only after Avles approves the first Tamil films. No separate pilot. Stop: after 5, none >500 views or <30% watched → next idea | YT, IG, FB |
| `chatclipit` | ChatClipIt | main account | RESTS on every platform since 23 Dec (125 views on 46 YT videos, nothing left to post). No new posts until a new format is chosen | YT, IG, FB |
| `emperors` | Emperors at War (@EmperorsAtWarHQ, UC1VfaeGRTQf-yOWHpTO3V2g) | Worldhistory0007 | THE MONEY CHANNEL. History battles, facts only. One wide whole-battle video/day when ready (3-5 min version first, the 8-13 min film 3+ days later), 2 Shorts + 6 Reels/day, most Reels in the US evening and night (about 23:00-07:00 UTC = 6 PM-2 AM ET) (Avles 25 Dec 11:54 UTC: "insta keep posting normallly in us time at night post more", overruling the 3/day cut made earlier that day). Stop rule: 5 wide videos <100 views each at 72 h → change title, thumbnail, opening before changing subject | YT, IG, FB |

### R2.4 Pipeline states (ledger)
`idea → scripted → gated → voiced → rendered → checked → queued → scheduled/posted → live → measured(24h/72h/7d) → scored`.
`failed` after 3 tries that are the item's fault. Outages, quota and account problems never use up an item's tries
(`factory/blame.py`).

---

## R3. Daily operating loop (CURRENT)

R3.1 The Windows task runs `python -m factory tick` at log-on and every 30 min (StartWhenAvailable catches up missed
runs). One tick order: import new folders → check → YouTube (keep 3 days scheduled ahead) → Instagram (one step per
Reel) → Facebook → write (fastcraft bank within AI budget) → render → import/check → collect numbers → health.
A lease stops two ticks overlapping.

R3.2 Each Claude session that touches posting starts with:
1. `cd C:\clipper-army\v2` → `..\.venv\Scripts\python.exe -m factory status`.
2. Read: buffer days per channel (target ≥3), held videos + reasons, failed posts, sign-in ages, AI budget.
3. Fix anything red using R19 (recovery). Root cause, not patch.
4. Only then do the task you were asked.

R3.3 Laptop off = YouTube and Facebook publish from videos uploaded up to 10 days ahead; Emperors Instagram Reels are posted
by the Google Apps Script 'Clipper Army cloud posting' from its Drive queue (up to 42 Reels). Other channels' Instagram pauses
until the laptop is back. (VERIFIED 24 Dec: the script's own record shows it published emperors/012 with the laptop off. Code
in PR #19, not merged as of 24 Dec.)
R3.3a Drive backup needs each channel's Drive sign-in once: `python -m factory drive-login <channel>` (scope drive.file,
      sees only files the app made; token `data/drive_<yt_token>`). Until signed in, posted files stay on the laptop.

R3.4 Never run a second posting path (old 9 AM task, `ClipperArmyDaily`, `post.py` loops). `install-task` disables
every other task with "clipper" in its name. `post.py` is manual-only.

---

## R4. Ideas and premises

R4.1 **Story Shorts (PTD, Peak Stream, ChatClipIt).** Premise sources, in order:
1. Our own retention winners (top 20% by % watched): new stories with the same "genes" (setting, twist type,
   villain type), never re-cuts or variations of the same story, EXCEPT proven winners via R14A Winner re-run (Avles 21 Dec).
2. Outlier patterns from `story-shorts-viral-research.md`: universal settings (neighbors, family, work, weddings,
   money, inheritance, school), a number + person + strange fact.
3. 30% wild cards: premises unlike anything we've posted (evolution rule: 70% children of top 20% + 30% wild).
4. Never scrape Reddit (blocked + not ours). Stories are written original by our writer.

R4.2 **Variation log (anti-spam, mandatory).** Every story stores setting, villain type, twist type (R5.6 toolkit),
outcome type. The writer must not reuse the same (setting, twist, outcome) triple within the last 30 stories of that
channel, and no two channels may share a premise. Reason: YT YPP "narrated stories with only superficial
differences" and July 2026 "same situation, same outcome" (VERIFIED).

R4.3 **Channel lanes must look different:** different voice, background family, caption look, title style per
channel (VERIFIED spam-network risk).

R4.4 **Emperors at War:** pick battles with a clear underdog/turn, exact numbers, and public-domain imagery.
Series parts allowed (one empire/war per series). Topic must have ≥2 reliable sources (R6.3).

R4.5 **New channels**: see R15.

R4.6 **Avles's hand-asked reel scripts** (2-stage method, @ajaydhisone): ask niche/topic/length/audience if missing →
DATA PACK (5 viral angles, 5 hook patterns with why + 5-10 word fill, exactly 3 core points) → STOP and show →
FINAL SCRIPT (hook <2 s, 3 points in order, one mid rhetorical question, contractions, sentences <12 words, no
facts outside the 3 points) + 2 alternate hooks. Banned words (all scripts): delve, furthermore, moreover, in
conclusion, unlock, game-changer, revolutionize, elevate, embark, tapestry, landscape, crucial, pivotal,
in today's digital age. For automated 3-min stories the method is merged (3 beats, sentences mostly <15 words);
its 25 s / 12-word limits do not apply.

---

## R5. Scripting a story Short (CURRENT)

R5.1 **Tooling.** `python v2/fastcraft.py bank a|b N` writes N stories into `v2/data/bank_<ch>/` (factory's write stage
does this automatically to `bank_target` in channels.json). 1 story per write call (~4.5K tokens), judge 3 per call,
rewrite 2 per call, 2 rewrite rounds. Groq first, Gemini second (`channels.json ai.order`).
Story writing is stopped on all channels (PTD vs Peak Stream test closed 24 Dec, no winner); this tooling is kept for reference only.

R5.2 **Order of writing** (storycraft/playbook): ending + final twist FIRST → beat plan (therefore/but joins, plants
listed) → script → text checks → AI judge → rewrite weak items → bank.

R5.3 **Spec** (PTD test format, playbook):
- One complete story, 155-180 s spoken (policy min 140 s, cap 176-180 s). ~750-850 words.
- Line 1 = the title, spoken word for word: number + person + strange fact; hides the last twist.
- Scenes with time/place/objects/dialogue, not summary. First person, past tense; present tense for big moments.
- 2-3 named characters max. A catchphrase to call back.
- Ends on a callback punchline, then hard stop. No moral, no question, no "Part 2", no "follow for more".

R5.4 **Beat sheet (3-min Short)**: 0-3 s title line | 3-20 s hero & villain by actions + first plant | 20-30 s twist 1
(the obvious fix fails) | 30-60 s hero acts, cost rises, plant 2 | 50-70 s re-hook (new question) | 70-100 s twist 2
recontextualises | 100-125 s lowest point (~65%) | 125-150 s payoff by hero's own earlier action | 150-170 s equal
justice + reward | last 3-5 s callback punchline, stop.

R5.5 **The 12 rules** (check each): 1 therefore/but never "and then"; 2 ending first; 3 hook = concrete question not a
label; 4 sides taken by actions in 20 s; 5 stakes rise in steps with numbers; 6 two falls, lowest ~60-70%; 7 every twist
planted earlier; 8 luck may cause trouble, never rescue; 9 a turn every 20-30 s; 10 scenes not summary; 11 equal
justice then callback punchline; 12 understandable worldwide (explain local terms in 4 words or swap: "neighborhood
committee" not just "HOA").

R5.6 **Twist toolkit** (rotate, log in variation log): hidden role | hidden motive | reversal (hero blamed) | plant pays
off | ironic justice (villain's own rule) | wholesome turn (villain had a kind reason, no punishment).

R5.7 **Score sheet** (judge, 0-2 each, ship ≥18/24 AND no item at 0): title line concrete & hides twist | therefore/but |
sides by actions in 20 s | stakes ≥3 steps | ≥2 planted twists | turn every 30 s | two falls, low ~60-70% | hero
escapes by own action | justice = crime | callback punchline + stop | scenes not summary | worldwide.
Verdicts: PASS → bank; REWRITE (<18) → rewrite round (max 2) → still <18 → drop, log reason; PARTIAL/malformed → re-ask
once, then drop.

R5.8 **Title rules**: no listicles ("5 ways"), no twist leaks (`title_ok` guard), ≤45 chars for Shorts where possible
(PROPOSED from critique-merge; currently a target not a gate), proper capitals.

R5.9 **Honest framing**: the score measures craft, not views. Views are decided by R13 data.

---

## R6. Long-form and Emperors scripting

R6.1 **Long-form lane.** UPDATE 23 Dec (v1.12): the story long-form rows below (Peak Stream, PTD) are STOPPED; Emperors wide videos = 3-5 min whole battle first, then the 8-13 min film 3+ days later (R2.3). Kept for reference: (v1.2 21 Dec) LENGTH RULE (Avles 21 Dec): match normal animated-video lengths, never 20-40 min. Stories 8-12 min, Emperors battles 10-15 min (laptop research: docs/research/animated-video-lengths-2026-12-21.md). The 20 Dec outlier study's 22-35 min finding is overruled.
Common: ONE complete story per video (no multi-story sets, no sleep compilations); cold open = the peak scene in the
first 20-45 s, then an explicit rewind line ("To understand why, go back…"); 5-8 named chapters as
description timestamps; 150-170 wpm (NOT the Shorts pace); a new twist or question every 2-3 min; ending = callback
to the cold open + one-line moral, or next-part tease (history); every video a different premise AND arc.
| Channel | Length | Format | Title pattern |
|---|---|---|---|
| Peak Stream | 8-12 min | Multi-voice dialogue drama, one Kokoro voice per character, minimal narrator | `[Villain] [did X] — Unaware/Until [reveal]` (vary arcs) |
| PTD | 8-12 min | First-person, other characters voiced in dialogue | `My [Relative] [Did X] And Texted, "[Q]" — I Replied, "[Q]"` |
| Emperors | 10-15 min per battle (no 60-90 min full docs) | Animated maps + PD paintings, series parts | `[Side] Mocked/Ignored [X] — Until [Y]`; `They Found [N] [Thing]…` |
| ChatClipIt | none | Shorts only | - |
Max 1 long video/day/channel. Description: 600+ char blurb (names, place, stakes) + chapters + 10 specific tags.
Turn on auto-dubbing (Studio; manual for Avles if no API).

R6.2 **Don't copy the humiliation-reveal template every time** (YT July 2026 "emotionally manipulative formulas"):
alternate arcs (revenge, mystery, wholesome, redemption, comedy of errors).

R6.3 **Emperors fact rules (CURRENT):**
1. (Source list added 20 Dec.) Every number, name, date and place in narration/caption/description must trace to a source listed in the
   description (prefer academic/encyclopedic: Britannica, Livius.org, primary ancient authors via Perseus/Lacus Curtius).
2. Where ancient sources disagree (troop numbers), say so in one line ("Ancient writers claim…; modern historians
   estimate…"). Never present a legend as fact.
3. No modern politics, no glorifying atrocity, no gore detail.
4. No per-video OK since 23 Dec (standing posting OK, R1.2): a video that passes the fact rules and R9.3/R9.4 checks posts.
   `python -m factory hold <id> <reason>` still stops one.
5. Captions/descriptions top quality, facts only (DECIDED 16 Dec).
   Never write how the video was made (DECIDED, Avles 25 Dec: "no need to show this in the videos that its ai generated"): no
   "Narration voice is AI-generated (Kokoro). Battle scenes are a 3D reconstruction. Music and sound made for this channel."
   or similar, in any caption or description. `caption()` in `v2/factory/stages.py` strips it at import. The Sources lines and
   licence credits stay, and so do the platforms' own AI label settings (R11.3).

R6.4 **Easy for anyone (STANDING, Avles 22 Dec 2026).** His words: "it is very easy to understand", "the storytelling should be
easy, attractive. Even kids should like it." Applies to every animated video, all channels. It means simple and fun for a general
audience; do NOT target or label videos as made for kids (YouTube limits those). Checks:
1. Someone with no history knowledge follows it on first hearing. Everyday words, average sentence under 13 words, no unit
   names or jargon (hastati, maniple, cavalry), only the names the story needs (normally 2-4 people).
2. One idea at a time, and each idea gets one on-screen headline of 2-7 words. Compare new things with daily life
   ("as heavy as a small truck", "like a rubber band").
3. Two clear team colours for the whole video, the same in figures, labels, maps and headline words. Introduce the main people
   by face in the first minute.
4. The picture always shows who or what the voice is naming at that second. Ideas that are a plan are shown from above.
5. Ask the viewer questions they can answer, and end with a lesson they can repeat. They should feel smart without effort.
6. Simple never means wrong: R6.3 fact rules still apply.

R6.5 **Main characters stand out (STANDING, Avles 22 Dec 2026: "main hero should be unique armor or something. Same for other
people ... Every character should not be the same. Remember that from now on").** Every video, every channel. Checks:
1. Each person the story is about has one look (headwear, outfit, cape or colour, horse or prop) that nobody else in any video
   wears, recognisable from far away and the same every time they return. Take real details from the sources when there are any.
2. They are introduced alone by name and face, and are visibly inside the action afterwards, with a name tag.
3. The picture goes to them when the voice names them; nobody blocks them.
4. Ordinary people differ from each other too (face, hair, skin tone, height).
In the Emperors engine: `star` looks and `characters` in `casting.py`; a test fails if two main characters look alike.

---

R6.6 **Emperors Shorts: the "problem chain" shape (CURRENT, Avles 24 Dec 04:20 UTC: "Copy that strategies for our channel").**
ABOUT HALF of new Emperors at War Shorts are written this way (changed in 1.15; "half" is a judgement, not evidence).
The other half use our other Short shapes (question Shorts etc.). Vary openings and titles across chain Shorts: never the same
first line or title pattern twice in a row. EVIDENCE the shape wears out: We Make Build's first big chain Reel 24.6M views, its
six newest 120K-275K. Research: `docs/research/animation-pages-2026-12-24.md` (PR #20), memory
`animation-pages-research`. Copy the METHOD only: never their scripts, characters, titles, artwork or invented quotes.
1. **One problem that keeps getting worse until it is solved.** Told to "you": "If you [do the obvious thing]... But [it fails
   / a new danger]... So [the trick]... But... So...", 5-7 links, each worse than the last. EVIDENCE: You Made It / Liam3d
   chain Shorts 10M-37M (Cu Chi 37M, Tunnel Base 20.5M, Suit of Armor 10M); BuildBruhh's one hit 6.8M on IG.
2. **Start inside the danger:** something is already going wrong in frame 0. No title card, no intro. Line 1 is the "If you..."
   setup. EVIDENCE: BuildBruhh hit (danger at second 0). GUESS that it is the cause (its other videos with the same chain stayed
   at 10K-40K).
3. **Show the failure before the fix.** The obvious answer is tried and fails on screen first.
4. **Optional doubter, only if real:** Segment Zero's hits use "a rival mocks a stupid-looking idea and is proved wrong" (14
   Shorts since 17 Nov, 10 ≥1M, median 2.3M vs 2 of 11 ≥1M, median 86K for other stories; hand-sorted, topic and age
   confounded = strong pattern, not proof). We use it ONLY when a source names a real person who doubted the plan (R6.3:
   no invented rivals or quotes).
5. **One everyday comparison** at the moment that explains the trick ("as heavy as a small truck"; fits R6.4).
6. **Callback ending:** bring back the first image or line with a new meaning, then stop. Emotional turn allowed if sourced.
7. **Pick tricks people don't know** over famous endings (Troy, same chain: 86K; GUESS: known outcome kills the suspense).
8. **Length and pacing:** about 50-71 s (Segment Zero hits 52-71 s; Zama draft ~50 s); view/beat change every 2-3 s
   (BuildBruhh stills, OBSERVED); one link of the chain per 7-10 s.
9. **Titles:** a "How/Why" question naming the trick and the stakes, e.g. "Why Can't a Tank Crush This Czech Trap?" style
   (theirs: 4.6-5.2M), never their exact titles. Cover: 2-3 big words (white/yellow), one part circled (OBSERVED on
   Segment Zero covers; effect not measured).
10. **Optional unlucky soldier (story device):** our OWN invented character who tries each idea first and fails, then the
    real trick works. Must read clearly as a story device (generic name or none, e.g. "the unlucky soldier"); never presented
    as a real historical person, never given a made-up historical claim, quote or deed. Real events stay sourced (R6.3).
11. **Facts:** every link is checked against the named source before it is drawn (R6.3). Don't make a costly trick look easy
    if the source says it cost lives.
WARNING (EVIDENCE): the plain "hole becomes a bunker" version is crowded: Liam3d's 9 oldest listed Shorts median 8.5M, newest
14 median 46K. Use the shape on battles; don't open a copycat page.
**Test that confirms or drops it:** three chain Shorts (Alesia: Caesar Gallic War 7.69-74; Zama elephants: Polybius 15.9-12;
Agincourt stakes: 1415 chronicles). At 72 h compare with the median of our already-posted "question" Shorts on views and %
watched: 2 of 3 above → the chain is the normal shape (keep R6.6); none above → drop R6.6 and log the lesson; 1 of 3 → run
3 more before deciding.

## R7. Voice

R7.1 Kokoro TTS (Apache, free, local GPU). Pin the version and check the model file SHA-256 (its HF account was hijacked
Nov 2026). Model files live in `v2\models`.
R7.2 Pace: Shorts 225-290 wpm; `v3.tempo_for(raw)` uses 1.5x if the story fits, else slows to ≥1.15x (~225 wpm) to reach
155 s, cap 176 s. Natural ceiling ~250-270 wpm (above it sounds robotic). Long-form 150-170 wpm (e.g. bm_george 0.95 ≈151).
R7.3 One voice per channel (different from every other channel). Long-form drama: one voice per character.
R7.4 IG: every Reel with Kokoro voice is posted with `is_ai_generated=true` (VERIFIED requirement since 2 Dec 2026).
YT: AI disclosure optional for TTS fiction; tick "altered/synthetic" for realistic AI actors/voices in long-form.

---

## R8. Visuals and backgrounds

R8.1 **Watchable muted** test (STANDING): a muted viewer must stay for the visuals alone. Cut/change every 2-3 s
(Shorts), 3-5 s (long-form scenes).
R8.1a **Works without sound and without English (new 24 Dec, MrBeast-leaderboard dossier):** when choosing a Short's
moment or beat, prefer one a viewer understands with the sound off and no English (action, faces, a visible result).
The top views-gained channels of 2026 are mostly visual couple/family Shorts. Fits R12A. Research:
`docs/research/high-volume-shorts-channels-2026-12-24.md`.
R8.2 **Allowed sources only**: Pexels, Pixabay (key in .env), our own recorded gameplay (incl. our own Minecraft), CC0
models (Quaternius, Kenney, KayKit, Poly Haven), public-domain archival/paintings, Natural Earth maps, code-rendered
graphics. **Banned**: others' Minecraft parkour, GTA footage (non-commercial), Google Earth Studio, any clip we did not
make or license. Steep OK muted (our recording).
R8.3 House styles: story 3D/animated = cartoon look, comic backup (DECIDED 17 Dec). Emperors = animated maps with date
badge + PD paintings with slow pan. Code-drawn flat icons/cartoons are rejected (do not make).
R8.3A **Emperors film engine (BUILT 22 Dec; look OK'd by Avles 22 Dec 13:43 UTC, posts under the standing OK once checks pass).** Repo
`v2/cine/` (PR #11), laptop `C:\clipper-army\v2\cine` with its own `.venv`. 3D armies, maps, headlines, music and sound, rendered
on the laptop's graphics card with no AI calls. `python make.py <episode>` gives the long film, thumbnail, text and 9-10 vertical
Shorts; `--only <name>` gives one; rerun the same command after a shutdown and it continues. It never posts. Steps for a new battle,
in this order and nothing else (token rule, Avles 22 Dec): (1) write ONE text file `battles/<name>.txt`, copied from
`battles/marathon.txt`, with sources and narration per R6.4 and characters per R6.5; (2) `python -m pytest -q tests` and
`python make.py <name> --list`; (3) on the laptop double-click `Make battle videos.bat`: it renders everything offline and checks
it; (4) read only `build\all\REPORT.txt`, look only at videos marked CHECK. Do not read the engine or inspect frames one by one.
Format: `v2/cine/README.md`, "A new battle". Which battle next: highest proven YouTube demand first, checked on real view counts
(22 Dec: Hattin, Agincourt, Caesar, Sparta), never on an AI's word; long films carry the money, Shorts the reach.
R8.4 Animation quality: follow `docs/research/animation-principles-2026-12-17.md` (Disney's 12 as render checks + 8 phone
rules).
R8.5 Title card: our own-brand Reddit-style title card is the first frame and the cover/thumbnail of every story
Short/Reel (STANDING 17 Dec). (Critique-merge PROPOSED: own-brand card, not a fake Reddit UI.)
R8.6 Captions: word-by-word, synced, inside safe zone x 65-888, y 288-1248 (1080x1920). Proper capitals.
ChatClipIt group-chat: chat UI under half the frame + motion underneath (IG "text montage" not-monetisable rule).

---

R8.3B **Invention Shorts, Tamil first, Hindi later (Avles 24 Dec 04:22 UTC: "something in Tamil and Hindi... how motor was
invented... what people improved along the way... First make Tamil ones").** STATUS: the channel does NOT exist yet. Do NOT add it
to channels.json and do NOT post until Avles has created it (planned name Kandupudi, @kandupudi, unconfirmed). Hindi starts after
Tamil's bet result.
1. Engine `v2/invent` (PR #22, branch claude/project-thread-4o0fq8, not merged as of 24 Dec). No AI calls, no paid services.
2. One story file per film, `films/<name>.json`: each line `[shown on screen, spoken]`, opening words, title, and a source for
   every fact and date (museum, university or government page).
3. Script written in the language from the start, never translated. Spoken text only in that language's letters; years written
   the way people say them (a test checks this for Tamil). Shape: strange fact, first version, what went wrong, fix, what went
   wrong, fix, the one in your home.
4. `python make.py <film>` (`--draft` for a quick look) gives `build/<film>/` video, `upload.json` (title, description, sources,
   voice credit, AI-voice flag) and `REPORT.txt` (OK or what is wrong). It never posts. Run `python -m pytest -q tests` first.
5. Voice credit (Indic Tiny TTS, CC BY 4.0) in every description; AI voice declared where the platform asks.
6. Rules: `v2/invent/README.md`. Channel kit, first 10 Shorts and stop rule: `v2/invent/channels/tamil.md` (10 Shorts, 1/day,
   5 inventions + 5 home builds; kill 72 h after the 10th if most are under 30% watched or none above 1,000 views; the kind with
   the higher median gets two thirds of the next 10; numbers are a judgement). Research:
   `docs/research/tamil-hindi-invention-channels-2026-12-24.md`.

## R9. Render, export and pre-post checks

R9.1 Export spec: 1080x1920 (long-form 1920x1080), 30 fps, H.264 High, closed GOP 15, BT.709, AAC 48 kHz, `+faststart`.
YT 1080p ≈8 Mbps. Audio −14 LUFS integrated, −1 dBTP peak, music 18-24 dB under voice. Music only from YT Audio Library
or our own synthesized score.
R9.2 Rendering: `v3.render_stories(ch, stories)` from the bank; no AI calls inside render. `factory/media.py` checks every
file against spec and makes ONE spec encode if needed.
R9.3 Pre-post gate (automatic, in tick): storycraft `precheck` (script_check + plan_check + video_check: length,
format, black frames, sound starts at 0, LUFS) → report verdict. Policy from channels.json (`min_s`, `max_s`,
`needs_ok`). Anything failing → `held` with reason; fix the cause, never lower the gate.
R9.4 Safety gate: nudity → skip; slur rules (R1.1); copyright words in speech → hold.
R9.5 Sample before scale (since 23 Dec: show, don't wait; the standing posting OK covers it): any NEW format/look is rendered as 1-3 samples, shown to Avles (file attached), and only
then switched on for a channel. Exception: /sharpen and /in-your-own-words tasks (act now, show after).

---

## R10. Posting on YouTube (CURRENT)

R10.1 Factory keeps 3 days of uploads scheduled ahead per channel (`publishAt`), slots in channels.json (UTC):
see R12A.6 for the worldwide slot plan (current US-evening slots: PTD 23:00, 02:00 | Peak 23:30, 02:30 | ChatClipIt
00:00, 03:00 | Emperors 14:00). Volume per channel is set by R2.3 (since 23 Dec: Emperors 2 Shorts + 1 wide/day when ready; ChatClipIt rests; PTD rests; Peak Stream: nothing until its v2/invent machines films start). Long-form max 1/day/channel.
R10.2 Limits: API videos.insert = own bucket, 100 uploads/day per project (VERIFIED). Channel cap ~10 uploads/day
(observed). `max_uploads_24h` in channels.json.
R10.3 Upload fields: title (R5.8 / R6.1), description (Shorts: empty or one line; long: R6.1 blurb), not made for kids,
category Entertainment (Emperors: Education; added 20 Dec, confirm the factory sets it), Shorts → set "Related video" to that channel's newest long video once
it exists (YT calls it the best Shorts→long bridge, VERIFIED). Custom thumbnail for long-form (needs phone-verified
channel).
R10.4 One post per (video, platform) is a ledger primary key. Never upload the same video to two of our channels.
R10.5 **Title/thumbnail test (new step, researched 20 Dec, VERIFIED YT Help 16391400):** every long-form video gets
YouTube Studio "Test & compare": up to 3 titles and/or thumbnails, winner chosen by watch-time share, runs a few days
to 2 weeks; not for Shorts, made-for-kids, age-restricted or private; needs advanced features; desktop Studio only, no
API. So: the factory writes 3 title options + 3 thumbnails into the video folder; Avles (or a laptop session in the
built-in browser) sets the test in Studio. Don't edit title/thumbnail during a test (it stops it). Log the winner as
a gene.
R10.6 **Thumbnail recipe for long-form (new step, researched 20 Dec):** vidIQ July 2026 study of 500 breakout videos:
faces in 69-80% of top thumbnails; text median 5 words, 28% none; high contrast is baseline only (UNVERIFIED third-party).
For our faceless channels: a character face from our own cartoon/comic style showing clear emotion, OR one bold object
(Emperors: map/army shape), bright subject on darker background, ≤5 words that add to the title (never repeat it),
avoid YouTube red/white/black. Test 3 versions via R10.5.
Emperors since 24 Dec: `poster:` lines in the battle file (or `casting.POSTERS`) draw it: shouting main character cut out in front, the
moment from above with big arrows, ≤3 true words saying what happens (never "the whole battle", never a quote nobody said).
`python make.py <battle> --only covers` redraws covers of finished wide videos. Look at each cover small (320 px) before posting.
R10.7 **Small habits of the winning battle channels (new step, researched 24 Dec, `docs/research/winning-battle-channels-2026-12-24.md`;
Emperors wide videos, a test).** Evidence is what hits share; flops share some of it too, so cause is not proven.
1. *Pick:* before a new wide battle, search it on YouTube with "this month". >10 small-channel uploads with most under 2K views =
   crowded: skip it, or only make Shorts. Prefer a battle few have told with one ordinary object or odd trick that beat an army
   (next: Hydaspes noise, Masada ramp, Syracuse, Tyre causeway, Leuctra). This filters R8.3A's "highest proven demand". Never copy a hit's title.
2. *Title:* "How ...?" with the odd object or two numbers, then "| Battle of X".
3. *Open:* the odd concrete moment first, stakes, the reversal hinted within 20-40 s, no greeting. Backstory ≤20 s at a time, then an event.
4. *Speak:* 160-170 wpm for NEW wide battles (films already drawn keep 0.95: a new speed means drawing them again).
5. *End:* strongest last picture, or the lesson in one line, then the exact name of the next video.
6. *Around it:* chapters start at 0:00, ≥3, each ≥10 s, and are checked on the public page; description = small story + sources + 3 hashtags;
   pinned comment that links the next video or asks something people argue about; end screen with 1-2 chosen videos, and old
   videos' end screens moved to the newest hit. Pinning and end screens are Studio only.
7. *Channel page:* picture, description, links filled in before anything else.
Test: next 4 wide battles do all of it. 72 h after posting: 2 of 4 over 200 views with ≥35% watched = normal way; all under 50 =
change the topic choice. Few impressions = topic/channel, impressions but <3% clicks = cover. (Bars are Claude's judgement.)

---

## R11. Posting on Instagram (CURRENT)

R11.1 One user token `IG_ACCESS_TOKEN_STORY` covers all 4 IG accounts + FB Pages (Page tokens derived, never expire).
Old ChatClipIt IG long-lived token expires 27 Jan 2027 (reminder 20 Jan).
R11.2 Steps, one per tick (`factory/instagram.py`): create container (`is_ai_generated=true`, trial Reel where enabled)
→ send → poll status → publish when FINISHED. ProcessingFailedError on Reels > ~30-45 s is a Meta bug since mid-Nov
2026; keep polling, many still finish. Only Meta's own ERROR status allows a new container. Outages don't use tries.
R11.3 Rules: Reels ≤3 min (longer not recommended to non-followers; skip very long videos), max 5 hashtags, no
"comment PART 2" bait, AI label always on. Limits: read `content_publishing_limit` (50-100/24h, Meta pages disagree).
R11.4 ChatClipIt "Unoriginal" profile: post only originals; 30 rolling days original; check Account Status weekly;
press Review only after ~2 weeks of clean originals (Avles presses it). Trial Reels: after a real refusal rest 7 days.
R11.5 Sends-per-reach is IG's top signal for non-followers (VERIFIED Mosseri): end lines/titles that people want to send.

## R12. Posting on Facebook (CURRENT since 20 Dec)
R12.1 FB Reels per channel Page via the derived Page token (needs `pages_manage_posts` on the token). Same video
as YT/IG for that channel only. 1/day/channel unless channels.json says otherwise.

---

## R12A. Reaching the whole world (CURRENT, Avles 21 Dec 2026)

Goal: every video can be found, understood and enjoyed in any country. Researched 21 Dec; tags per line.

R12A.1 **One English master per video, written for the world.** English stays the master language (largest second-
language audience). Plain global English: no idioms or slang, no US-only systems (HOA, 401k, SSN, Thanksgiving, grade
names, tipping rules) unless explained in 4 words; names drawn from many cultures, not all-American every story;
settings anyone has (family, work, neighbours, weddings, money, inheritance, school). Story rule 12 and score item 12
enforce this; the judge fails a story with an unexplained local term.

R12A.2 **YouTube auto-dubbing ON for every channel** (VERIFIED, YT Help 15569972). Studio on a computer → Settings →
Channel → Dubbing and languages → "Allow automatic dubbing" (publish automatically). From English it dubs into 20
languages incl. Spanish, Portuguese, Hindi, Indonesian, Arabic, French, German, Japanese, Korean, Russian, Bengali,
Tamil, Telugu. NOT dubbed: videos >120 min, little speech, copyright claims, or "speech too fast for a listenable dub".
Our long-form (150-170 wpm) qualifies; our Shorts (225-290 wpm) may be refused as too fast (UNVERIFIED threshold) →
log which videos got dubs; if Shorts get none, run the bet in R12A.9.
Avles or a laptop browser session flips the switch once per channel (Studio-only, no API).

R12A.3 **Our own dubs for winners (bet).** Multi-language audio tracks: any channel with advanced features may upload
its own tracks to a video OR a Short (VERIFIED, YT Help 13338784); file = audio-only, about the video's length; an
existing auto-dub in that language must be deleted first; viewers get the track matching their language. Upload is a
Studio step (API support not found). Kokoro speaks Spanish, Portuguese (BR), Hindi, French, Italian, Japanese,
Mandarin → for a video in our top 20% by % watched, render Kokoro dubs (AI-translated script, translation checked
by a second AI pass for twist leaks and names) in the top 3 languages from that channel's geography report. Better
pacing than auto-dub; costs a manual upload.

R12A.4 **Translated titles and descriptions on every YouTube upload** (VERIFIED: YT Help 6300772 shows them to viewers
in their language; API `videos.insert/update` part `localizations` + `snippet.defaultLanguage="en"`). Factory writes
translations for: es, pt, hi, id, ar, fr, de, ja, ru, bn (match the auto-dub languages). Checks: no twist leak, names
unchanged, length ≤100 chars. Shorts: localizations allowed by the API (behaviour on Shorts not documented).

R12A.5 **Instagram and Facebook: Meta AI translations** (VERIFIED, Meta newsroom Oct 2025 + 2026 updates): free; all
public IG accounts, FB creators with 1,000+ followers; languages incl. English, Spanish, Hindi, Portuguese, Bengali,
Tamil, Telugu, Marathi, Kannada, and on IG French, German, Italian, Japanese, Korean. Reels are labelled "Translated
with Meta AI". Turned on per Reel in the app (API switch not found) → laptop browser/app step; check once whether the
Graph API exposes it before making it manual.

R12A.6 **Posting times cover three evenings, not one.** Windows (UTC): Asia evening 13:30-14:30 (7-8 PM IST), Europe/
Africa evening 18:30-19:30, Americas evening 00:30-01:30. Each channel's 2 daily Shorts go in two DIFFERENT windows and
the four channels together cover all three:
| Channel | Slots UTC | When |
|---|---|---|
| ChatClipIt | (rests since 23 Dec, R2.3) | - |
| Emperors at War | 14:00 (keep) | now |
| Plot Twist Daily | (rests since 23 Dec, R2.3) | - |
| Peak Stream | 14:00, 01:00 for the machines videos when they start | when ready |
Long-form: 18:30 UTC (Europe evening, Americas afternoon, Asia late night). After 14 days per channel, re-set slots from
Studio "When your viewers are on YouTube" + geography report.

R12A.7 **Burned-in captions stay English** (they drive retention). Known clash: a dubbed viewer sees English words. YT
on-screen text translation is experimental (select channels). Track: if a channel's dubbed-audio views exceed 30%,
test a captions-light version on new videos (PROPOSED).

R12A.8 **Measure the world.** 7-day report adds per channel: top 10 countries, audio-language split (YT Insights shows
views and watch time by audio language), share of views from outside the US. Honest money note: worldwide views pay
less per view (Shorts RPM US ~$0.08-0.33 vs India ~$0.008, UNVERIFIED), but YPP's 1,000 subs / 8,000 hours / 20M
Shorts views count every country, so worldwide reach gets us to YPP faster; long-form + dubs is still the money route.

R12A.9 **Worldwide bets (bold-bets, each with a kill line):**
- W1 Auto-dub Shorts: 5 Shorts per channel at ~200-225 wpm to see if YouTube dubs them; kill if none get dubs in 7 days.
- W2 Own Kokoro dubs on the top 3 videos per channel; kill if dubbed-audio views <5% of their views after 14 days.
- W3 Native-language story channel (Spanish or Portuguese or Hindi): stories WRITTEN in that language (not uploads of
  our English videos, which would be duplicate content), Kokoro native voice, own identity → new channel via R15,
  needs Avles to create the account. Kill line per R14.2.

---

## R13. Measuring

R13.1 Snapshots per video at 24 h, 72 h, 7 d (ledger `metrics`, true age stored in `hours`). Laptop-off late numbers
fill only the window the video is in.
R13.2 **Read for every Short (Studio-only, not in the API):** Shown in feed, Stayed to watch (target ≥70%), % viewed.
API has views, engagedViews, AVD, avg % viewed. Until a Studio reader exists, a laptop session reads Studio in the
built-in browser (Avles signed in) once per 72 h report.
R13.2a **Judge Shorts on engaged views, % watched (Stayed to watch) and subscribers gained, never public views alone**
(new 24 Dec). VERIFIED: since 31 Mar 2025 a public Shorts view counts every start or replay with no minimum watch time;
YPP eligibility and Shorts revenue use engaged views (YT Help 10059070). Bars, kill lines and winner triggers that say
"views" mean engaged views for Shorts where the API or Studio has them. Public totals and "views gained" leaderboards
also swing when videos are deleted or privated (Cadel and Mia: about 4,300 public videos and 9.4B public views gone 17-21
Dec 2026; cause unknown).
R13.3 **Long-form**: intro = % still watching at 30 s (VERIFIED definition, YT Help 9314415); key moments (top moments,
spikes, dips) show only for videos ≥60 s with ≥100 views. AVD target ≥25% (kill line), CTR ≥5% good (3D test bar).
R13.4 **Retention diagnosis (new step, from YT Help 9314415):**
| Graph shows | Means | Action in the next videos (never re-upload the same video) |
|---|---|---|
| Low intro (big drop before 30 s) | Title/thumbnail promise ≠ opening | Open on the exact thing the title promises; start mid-motion |
| Early top moment late in video | Best part buried | Move that kind of beat earlier (cold open) |
| Spike | Rewatched/shared, or confusing | Check which: if confusing, simplify that beat type |
| Dip | Skipped / lost interest | Find the beat type at that second; cut or replace it in future scripts |
| Gradual decline | Normal | Add re-hooks every 20-30 s (Shorts) / 2-3 min (long) |
| Shorts: low "Shown in feed" vs views | Distribution problem (not the video) | Check channel health/originality, not the script |
| Shorts: shown but low "Stayed to watch" | First 1-2 s lose people | Change hook pattern / first frame |
R13.5 Map drop seconds to beats: the ledger holds the beat plan + word timings, so a drop at second X = beat Y. Log it.
R13.6 Report cadence: 72 h report per test, 7-day summary, per channel and platform. Plain words, numbers, one next step.

## R14. Learning loop and bets

R14.1 **Bet card before every new swing** (bold-bets rule): bet name, channel, ceiling target (views/retention/money),
kill line, data source, start date, judge date. Store in ledger `bets` + memory.
R14.2 **Default kill line**: <30% watched, OR no post above our channel median after ~10 posts / 3 days. Long-form: after
5 videos or 7 days, AVD <25% or no video beats the channel's Shorts median. Emperors: <100 views in 72 h on a long
video → swap visual bet before killing topic. IG trial lab: reach <100 after 10.
R14.3 Kill the same day the line is hit; log the lesson (memory + `docs/research/`); start the next crazy bet. Never
fall back to a safer version.
R14.4 Genes: every video tagged (hook pattern, twist type, setting, length, wpm, voice, background family, title
pattern, thumbnail). After ≥20 measured videos per channel, fit genes vs % watched (`storycraft/calibrate.py`); next
batch = 70% children of the top 20% + 30% wild. Kill the learner if no +10 pt % watched lift after 60 videos.
R14.5 **Active tests (24 Dec):** Emperors wide videos (72 h: views, avg time watched, subs gained). CLOSED 24 Dec: PTD vs Peak
Stream, no winner, both stopped. Peak Stream machines = English v2/invent films after the first Tamil films are approved (no pilot).
R14.6 Running 3-5 bets at once is the default. Candidate next bets (critique-merge): B1 Studio eyes, B2 manual vs API
upload control, B3 45-60 s cartoon/chat burner at ~200 wpm, B4 local LLM on laptop GPU, B5 Avles's own voice ×10 (needs
his yes); 3D "how machines work" channel; "same building" anthology; wholesome-twist IG.

## R14A. Winner re-run (CURRENT, Avles 21 Dec 2026)

Re-post a proven winner on the same channel with real changes, the way Cadel and Mia re-post their own skits. Full analysis:
`docs/research/winner-rerun-2026-12-21.md`. YT spam policy: "posting a few variations of a video is ok", flooding with
repetitive content is not, and technical tricks "designed to bypass abuse detection" are banned (VERIFIED 21 Dec).

R14A.1 **Only our own original videos.** Never other people's footage, never stream clips. Shorts/Reels only.
R14A.2 **Trigger** (checked by the 72 h snapshot): views ≥3x the channel's median AND % watched (Stayed to watch for Shorts)
at or above the channel median. Mark the video `winner` in the ledger.
R14A.3 **Same channel only.** Never to another of our channels, never via Butter or any multi-account/proxy tool. Original
stays live.
R14A.4 **Every re-run changes at least 3 of these** (substantive, not cosmetic): new opening 2-3 s (re-cut or re-voiced
first line), new on-screen hook text angle, new title and caption angle, different music bed, re-edited structure (new cold
open / beat order), new background footage. The story itself stays.
**Always required in every re-run (new 24 Dec): a new opening, a new cover AND a new title.** A title or call-to-action
change alone is never a re-run: it is the high-spam-risk pattern (inauthentic content, renamed from "repetitious" 15 Jul
2025, YT Help 1311392). Never copy the 20-40 identical uploads a day of the big Shorts farms.
**Banned changes** (detection evasion = spam policy): speed-up/pitch shift, mirror/flip, crop/zoom to dodge matching, heavy
filters, noise overlays, metadata-only changes.
R14A.5 **Dose:** start with 3 re-runs per winner, at least 7 days apart, never 2 re-runs of the same video in one day.
Re-runs ≤20% of a channel's uploads in any 30 days (our cap, MODELLED, so the channel never looks like one template).
Scale to more re-runs only if R14A.7 shows each held up.
R14A.6 **Instagram/Facebook:** same rules; Instagram only recommends the original among identical items, so the R14A.4
changes are mandatory. No re-runs on ChatClipIt IG while its "Unoriginal" flag stands.
R14A.7 **Measure each re-run** (24 h/72 h): views vs the original's 72 h views, % watched, shares; channel median of
non-re-run videos. Log which change set (hook, title, music...) won: these are genes for R14.4.
R14A.8 **Kill** (stop all re-runs on that channel the same day): any reused/inauthentic/spam/recommendation warning in
Studio or IG Account Status; two re-runs in a row under 50% of the original's 72 h views; the channel's non-re-run median
drops >30% vs the 14 days before re-runs began; comments calling out reposts.
R14A.9 **Keep sources:** a `winner` keeps its script, voice, background and project files (exempt from any storage cleanup)
so re-runs can be re-made properly.

## R15. Launching a new channel
1. Pick the idea by the bold-bets rule (outlier ceiling, why others don't do it) from `faceless-niches-research.md`
   / research; must be a different format/look from every existing channel (spam-network rule).
2. Write the bet card (R14.1) and identity kit: name, voice, visual style, caption look, title style, About text.
3. Avles creates the Google account + YT channel (and IG/FB if wanted); adds the email as OAuth Test user (until the
   app is published). Profile images: Pinterest-style illustrated character avatars (Avles makes them in Gemini);
   code-drawn icons rejected.
4. `python -m factory login <channel>` (LOGIN_HINT in .env), add the channel to channels.json, 1-3 samples → Avles verdict.
5. Ramp: 1/day → 2/day after the channel's first 1k views. Add channels one at a time.

## R16. Accounts, tokens, logins
| Item | Rule / fix |
|---|---|
| Google OAuth app "ChatClipIt Poster" | **In production since 23 Dec 2026 and must stay so.** NEVER press "Back to testing" (brings back the 7-day sign-in limit). Don't add a logo (triggers brand review). Owner teamchatclipit, project thechatclipit. Google's "unverified app" warning at sign-in is normal (under 100 users, no review) |
| Sign in once, never again (STANDING, Avles 23 Dec) | Each channel uses ONE combined Google sign-in page for YouTube + Analytics + Drive (`v2/factory/signin.py`). Never ask Avles for a sign-in unless Google has really ended one (health row `yt:<channel>:signin` shows it, and the dashboard shows a Login button: one click, R1.2). Whether the 23 Dec sign-ins (made just before publishing) are now permanent is STILL BEING CHECKED; see `/channel_private/google-sign-ins.md`. Proof of permanent: token replies no longer carry `refresh_token_expires_in` |
| YT login really ended | Dashboard Login button for that channel (combined page); pick "Use another account" if it lands on ChatClipIt. Fallback for Claude only: `python -m factory login <channel>` |
| YT custom thumbnails refused | Channel not phone-verified: Avles verifies at youtube.com/verify signed in as that channel |
| IG/FB token | `IG_ACCESS_TOKEN_STORY` in .env (Graph Explorer → needed permissions incl. pages_manage_posts → generate → extend → .env). Any session-expired error → tell Avles to repeat |
| Keys | Only in .env; never ask Avles to paste a key in chat |

## R17. Changing code
1. Read AGENTS.md (R0.6). Laptop code changes go through the laptop thread.
2. Back up every file you change into `backups\_backup_<date><letter>\`.
3. Smallest complete change, root cause; test that reproduces a bug first; run only the changed tests.
4. No stubs, TODOs, mocked logic, empty catches; never weaken tests.
5. Cloud-side code goes into the repo via PR (assign Selva461). Laptop task pushes backups to `laptop-backup`.

## R18A. Gemini as the worker (CURRENT, 23 Dec 2026)

Added via R0.3 by the thread "Use Gemini as the worker". Full notes: `/mnt/project-files/gemini-worker/gemini-worker-2026-12-23.md`, PR #12.
Gemini does bulk work; Claude picks the job, writes final titles, checks every fact and fixes.

R18A.1 **Where:** laptop built-in browser (Claude app). FIRST: Gemini Pro on the Prince Ranjan account, the second account
there (gemini.google.com/u/1), notebook "Battle Shorts worker":
https://gemini.google.com/u/1/notebook/636ab8ad-9241-4e3d-9a03-38033e3c2031 . BACKUP: free Avles account (u/0, "Auto"
model only), notebook `/notebook/560f2a59-5eec-4de2-97d5-96cf38b4e997`. House rules are saved in each notebook, so a prompt
is only the job. One tab, jobs one after another (30-50 s each).
R18A.2 **Use it for:** translations (38 titles × 10 languages in ~90 s; ~7% needed fixes) and bulk variants (hook/caption
options). **Don't use it for:** final titles (wrong years, glued tags), facts or sources (19 of 40 ideas had UNSURE sources,
12 of those still labelled SOLID). Never trust its "SOLID"/"verified" label.
Gemini Pro (23 Dec test): judged 10 of 10 history claims correctly, one chapter number slightly off → may do a FIRST fact
check; sources are still checked by Claude (R6.3) before any video.
R18A.3 **Format:** ask for `id|lang|text` lines in ONE code block (JSON comes back as a slow collapsible tree). Read big
answers cheaply: JavaScript returns the last `<code>` text padded so the tool saves it to a file; parse the file with a script.
R18A.4 **Check every output:** Claude reviews; a review prompt naming the known problems lets Gemini redo its own lines;
Claude rewrites what's still wrong. Every fact (dates, numbers, names) is checked against the sources in R6.3 before use.
R18A.5 Translated titles go to `titles.json` in the video folder; the uploader sends them as `localizations` with
`snippet.defaultLanguage` (R12A.4). Already-uploaded videos need the wider YouTube scope (`youtube`, not only
`youtube.upload`) before their stored title sets can be applied.

## R18. Research and saving it
1. Check existing research first (R0.3). Research outliers, official pages for rules.
2. Save: summary → memory file (one per subject, <4 KB) + index pointer; full doc → repo `docs/research/<topic>-<date>.md`
   via PR; copy → laptop `C:\clipper-army\docs\research\` when online; update the research handbook section.
3. Work in chunks; save each chunk before the next (usage limits reset every 5 h).

## R19. Recovery (symptom → cause → fix)
| Symptom | Likely cause | Fix |
|---|---|---|
| Nothing posts, buffer <3 days | Task not running / laptop off / lease stuck | `schtasks /query` for the factory task; run `factory tick` by hand; read factory.console.log |
| YT 401/403 | Login expired (Testing app) or Analytics scope missing | R16 login; push Avles to publish the OAuth app |
| YT quotaExceeded / uploadLimitExceeded | Daily cap | Nothing: blame.py rests channel to reset; never retry in a loop |
| 0 views on YT Shorts | Undiagnosed: read Shown in feed first (R13.4) | Distribution → originality/health; swipe → hook |
| IG ProcessingFailedError | Meta bug on longer Reels | Keep polling container; publish if FINISHED; check file meets spec |
| IG "Unoriginal" | Reused/template content | R11.4 |
| FB can't post | Token lacks pages_manage_posts | Avles regenerates token with it (R16) |
| AI writer returns 0 banked | Quota (Groq 8K TPM/100 RPD; Gemini quota), malformed JSON, judge shape lost | `factory budget`; check logs for 429/finish reason; fix prompt shape, never loop |
| Gemini replies cut short | Thinking tokens count toward maxOutputTokens | thinking low + bigger budget (already in core.llm) |
| Stories too short (<140 s) | Tempo too high | v3.tempo_for slows to ≥1.15x |
| Video held "file still writing" | ffprobe failed once | Auto-retries 3 ticks; then inspect |
| Two systems posting | Old tasks enabled | `factory install-task` (disables others) |
| Dashboard stale | Must never need refresh | Bug: fix the dashboard, don't tell Avles to refresh |
| Disk >15 GB | Storage rule | Remind Avles; no auto-delete |

## R20. Talking to Avles
Strict honest teacher, one next step at a time, flag anything unverified, concise (he's often on mobile), lead with the
result, times in IST, never promise views or money. He's only at the laptop after 11 PM IST. Show samples as files, not
mockups. Keep threads lean on tokens.

## R21. Money milestones
**Bars (VERIFIED 23 Dec, from PR 16 plan):**
| Step | Needs |
|---|---|
| Fan funding + Shopping | 500 subs + 3,000 watch hours/365 d, or 3M Shorts views/90 d |
| YPP ads until 31 Jan 2027 | 1,000 subs + 4,000 watch hours/12 months, or 10M Shorts views/90 d |
| YPP ads, new channels from 1 Feb 2027 | 1,000 subs + 8,000 watch hours/365 d, or 20M Shorts views/90 d |
| Shorts ad money from 1 Feb 2027 | 10M Shorts views in the last 90 days, every month |
| Facebook Content Monetization | Invite only, 30 days of presence, India eligible |
**Only wide (non-Shorts) videos build watch hours; Shorts-feed watch time does not.** A person reviews the channel: template-like
AI mass production is refused, and a violation can switch monetisation off on all of the owner's accounts, so weak template
channels endanger Emperors. Emperors goal: 1,000 subs + 4,000 h by 31 Jan 2027 (long shot: ~69k-120k wide views, MODELLED); if
missed, 8,000 h in 2027. Check 20 Jan; apply same day if the old bar is met.
**Stop rules:** per channel in R2.3.
- YPP from 1 Feb 2027: 1k subs + 8,000 public long-form hours/365 d OR 20M engaged Shorts views/90 d; Shorts ad revenue
  needs 10M/90 d. Accept new terms by 31 Jan 2027. Check status 20-25 Jan; apply same day only if old bar met.
- Long-form is the money engine (RPM ~$2-4 story, MODELLED); Shorts are ads for the long videos.
- Audience is worldwide (R12A): lower pay per view outside rich markets, but every country counts toward YPP.
- When YPP gets close: AdSense (name = PAN), W-8BEN with PAN (15% on US earnings), bank wire, $100 threshold.
- Fastest cash outside YT: clipping campaigns, digital products, services (video-to-money-map).

## R22. Open items (20 Dec) and change log
Open, waiting on Avles: publish OAuth app; YT re-login with Analytics; phone-verify Emperors (thumbnails); verdict on
Cannae long-form sample and v3 samples; Emperors IG confirmation; auto-dubbing on in Studio.
Open, Claude: Studio reader (Shown in feed); engagedViews in factory; single-story long videos for PTD/Peak; stop very
long ChatClipIt items going to IG; Related-video links; Test & compare titles/thumbnails written per long video.

| Date | Version | Change | Who |
|---|---|---|---|
| 25 Dec 2026 | 1.23 | Captions and descriptions never say how the video was made (AI voice, 3D, music); Sources and platform AI labels stay | Claude, asked by Avles |
| 25 Dec 2026 | 1.22 | Emperors Instagram back to 6 Reels/day, most in the US evening/night (Avles overruled the 3/day) | Claude, asked by Avles via coordinator |
| 25 Dec 2026 | 1.21 | Emperors Instagram 3 Reels/day, not 6 (Gemini's decision, Avles: follow it) | Claude, asked via coordinator |
| 24 Dec 2026 | 1.20 | R3.3 laptop-off posting: YT + FB scheduled up to 10 days ahead, Emperors IG Reels from the Apps Script Drive queue (up to 42), other IG pauses (PR #19) | Claude, from thread "Run posting without the laptop" |
| 24 Dec 2026 | 1.19 | From the MrBeast-leaderboard dossier: re-runs always change opening, cover and title (R14A.4); Shorts judged on engaged views, % watched, subs gained (R13.2a); prefer moments that work muted and without English (R8.1a); 25/day identical uploads rejected | Claude, asked by Avles via coordinator |
| 24 Dec 2026 | 1.18 | PTD vs Peak Stream test closed (no winner, both stopped); Peak Stream machines = English v2/invent films after Avles approves the first Tamil films, no separate pilot | Claude, from channel plan thread |
| 24 Dec 2026 | 1.17 | New R10.7 small habits of winning battle channels (topic crowding check, opening, speed, ending, pinned comment, end screen, channel page; 4-video test); R10.6 Emperors covers drawn by the engine | Claude, asked by Avles |
| 24 Dec 2026 | 1.16 | New R8.3B Invention Shorts in Tamil (Hindi later), engine v2/invent PR #22; channel not created yet, not in channels.json | Claude, asked by Avles via coordinator |
| 24 Dec 2026 | 1.15 | R6.6 now about half of new Emperors Shorts (shape wears out: We Make Build 24.6M first, newest 120-275K), varied openings/titles, optional invented unlucky soldier as a clear story device | Claude, asked via coordinator |
| 24 Dec 2026 | 1.14 | New R6.6 Emperors Shorts problem-chain shape (Segment Zero / BuildBruhh methods, evidence vs guess marked, 72 h three-Short test) | Claude, asked by Avles |
| 23 Dec 2026 | 1.13 | ChatClipIt rests on every platform (was group-chat 1/day in 1.12) | Claude (channel plan thread), asked by Avles |
| 23 Dec 2026 | 1.12 | Channel plan (Avles gave Claude the content decision, goal monetization): Emperors = money channel; PTD rests; Peak Stream → machines pilot; ChatClipIt group-chat only 1/day; story long-form stopped; R21 bars + stop rules | Claude (channel plan thread), asked by Avles |
| 23 Dec 2026 | 1.11 | R16: Google app in production (never back to testing), one combined sign-in per channel, sign in once never again; permanence still being checked | Claude, asked by Avles |
| 23 Dec 2026 | 1.10 | Standing posting OK (no per-video OK, Emperors included; R9.5 show-don't-wait); R18A Gemini Pro on Prince Ranjan account first, free account backup, Pro may do a first fact check | Claude, asked by Avles |
| 23 Dec 2026 | 1.9 | New R18A Gemini as the worker; standing rules: dashboard = one button click, fix every error, focus on Emperors (Instagram) | Claude, asked by Avles |
| 22 Dec 2026 | 1.8 | R8.3A: look approved by Avles; how to pick the next battle | Claude, asked by Avles |
| 22 Dec 2026 | 1.7 | R8.3A: a new battle is one text file; rendering and checks run offline (fewest tokens) | Claude, asked by Avles |
| 22 Dec 2026 | 1.6 | R6.5 Main characters stand out (Avles's standing rule) | Claude, asked by Avles |
| 22 Dec 2026 | 1.5 | Merged two parallel 1.4 edits (1.4a Drive-then-delete from the laptop thread, 1.4b R6.4 + R8.3A from the animation thread); no rule changed | Claude, asked by the coordinator |
| 22 Dec 2026 | 1.4a | Storage: per-video Drive-then-delete after a video is live everywhere (no daily cleanup job); R3.3a Drive sign-in | Claude, asked by Avles |
| 22 Dec 2026 | 1.4b | R6.4 Easy for anyone (Avles's rule on storytelling); R8.3A Emperors film engine, look awaiting his OK | Claude, asked by Avles |
| 21 Dec 2026 | 1.3 | New R14A Winner re-run (Avles's Cadel and Mia method, judged vs YT/IG policy; Butter rejected); R4.1 exception | Claude, asked by Avles |
| 21 Dec 2026 | 1.2 | Long-form shortened (Avles): stories 8-12 min, Emperors 10-15 min per battle, no 60-90 min docs; cold open 20-45 s, 5-8 chapters | Laptop thread + Claude, asked by Avles |
| 21 Dec 2026 | 1.1 | Audience changed to the whole world (Avles /sharpen): new R12A (global English, auto-dubbing, own Kokoro dubs, translated titles, Meta AI translations, 3-window posting plan, world measurement, bets W1-W3) | Claude, asked by Avles |
| 20 Dec 2026 | 1.0 | First runbook built from all research to date + 3 new steps (R10.5 Test & compare, R10.6 thumbnails, R13.4 retention diagnosis) | Claude, asked by Avles |

## Sources
Memory: bold-bets-rule, system-design, storytelling-playbook, story-shorts-viral-research, long-form-outliers,
video-to-money-map, critique-merge, pipeline-speed-and-animation, faceless-niches-research, MEMORY.md.
Repo: docs/research/* (handbook, playbook, system design, long-form outliers, critique merge, animation), v2/factory/README.md,
AGENTS.md. New 20 Dec: [YT Help: A/B test titles & thumbnails](https://support.google.com/youtube/answer/16391400),
[YT Help: key moments for audience retention](https://support.google.com/youtube/answer/9314415),
[vidIQ thumbnail study, July 2026](https://vidiq.com/research/youtube-thumbnail-study/).
New 21 Dec: [YT Help: automatic dubbing](https://support.google.com/youtube/answer/15569972), [YT Help: multi-language audio](https://support.google.com/youtube/answer/13338784),
[YT Help: localizing video metadata](https://support.google.com/youtube/answer/6300772), [YT API videos.update](https://developers.google.com/youtube/v3/docs/videos/update),
[Meta: Reels with Meta AI translation](https://about.fb.com/news/2025/10/discover-reels-around-world-meta-ai-translation/).
