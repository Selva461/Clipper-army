# Clipper Army system design (17 Dec 2026)

**The answer in one line:** turn the laptop from "a script that posts when it happens to be on" into a small **content factory with one ledger**: every video is a row in one local database, YouTube gets **3 days of videos scheduled ahead** so posting never stops when the laptop is off, and every posted video's **retention graph flows back into the writer** so each batch is bred from the last batch's winners.

Status of facts: **VERIFIED** = checked on an official page today, **UNVERIFIED** = our best guess, **DECIDED** = Avles already chose it.

## 1. What the system must do (requirements)

**Must do**
1. Make unique videos for up to ~10 channels, each with its own niche, look and voice (DECIDED: no video ever on two channels).
2. Steps: idea → script → voice → visuals → render → quality check → queue → post (YouTube + Instagram) → measure → learn.
3. Keep posting on schedule even when the laptop is off for a day.
4. Read each video's retention (how many seconds people watch) and use it to make the next videos better (DECIDED: retention-first; aim ~50% watched, under 30% = kill).
5. Show everything on one screen (the "My Channels" dashboard on 127.0.0.1:8765).
6. Back up code daily.

**Rules it must never break**
- $0: free AI tiers (Gemini, Groq), free local voice (Kokoro), the laptop's own GPU. No card details.
- Keys only in `.env`. No phone/remote-control tools (Tailscale, ntfy, Telegram etc.).
- Nothing that risks a ban: no reused content, no copyrighted backgrounds/music, no fake engagement, no spam patterns.
- Bold-bets rule: every channel and format is a bet with a target and a kill line.

**Size of the job (back-of-envelope)**
| Item | Number | Source |
|---|---|---|
| Videos per day at 10 channels x 2 Shorts | 20 | plan |
| YouTube uploads allowed per API project per day | 100 (1 unit each) | VERIFIED, Google quota page, updated 3 Dec 2026 |
| YouTube uploads per channel per day before "upload limit" | ~10 | VERIFIED on our own channel 1 Dec |
| Instagram API posts per account per 24 h | 50 or 100 (Meta pages disagree; read live value) | VERIFIED, Meta docs |
| Instagram Reel file limit | 300 MB, 3 s to 15 min | VERIFIED, Meta media reference |
| Disk per 3-min video | ~25-55 MB | our files |
| Disk per month at 20/day | ~15-30 GB | math |
| AI calls per day with fastcraft (3 stories per call + 1 judge call) | ~15 | PR #5 design, not yet measured |

So the limits that bite are **not** YouTube quota or GPU. They are: (a) the laptop being off, (b) free-AI rate limits, (c) disk, and above all (d) **looking like a spam network** to YouTube.

## 2. Diagram: the target loop

Live doc with the drawn diagram: https://claude.ai/artifact/U4CJT4xNpiGkxUoLQKAMTV

```mermaid
flowchart TD
  I[1 Idea bank: topics + winning genes] --> W[2 Write + story gate: fastcraft, storycraft]
  W --> V[3 Voice + visuals: Kokoro, channel identity kit]
  V --> R[4 Render + checks: GPU, spec, originality]
  R --> Q[5 Queue: 3 days scheduled ahead]
  Q --> P[6 Post: YouTube scheduled ahead, Instagram trial Reels]
  P --> M[7 Measure: retention curve, % watched at 24h/72h/7d, IG reach + shares]
  M --> L[8 Learn: score genes, 70% children of top 20%, 30% wild, kill dead bets]
  L --> I
  DB[(Ledger: one SQLite file - every step reads its job and writes back)]
  OPS[Ops + dashboard: boot catch-up, token watchdog, backups]
```

## 3. Current state: what exists and where it breaks

What runs today (v2, `C:\clipper-army\v2`): `fastcraft.py`/`v3.py` + `storycraft/` write and gate stories, `tts.py` (Kokoro) voices them, `core.py` burns captions with the GPU, `bgsat.py` fetches Pixabay backgrounds, `post.py` uploads (YouTube scheduled 3 h apart, Instagram live), `stats.py` pulls basic numbers, a 9 AM daily task posts and backs up to GitHub branch `laptop-backup`. State lives in one `meta.json` per video folder.

| # | Breakage / bottleneck | Real cause | Fix in target design |
|---|---|---|---|
| 1 | **YouTube: 0 views since 3 Dec** on all story uploads | UNVERIFIED. Likely mix: new channels, 12 of 22 uploads were 4-9 min (not Shorts), 3 channels with the same template + same AI voice look like the "mass-produced / reading an AI script" pattern YouTube names in its spam policy | Channel identity kits + originality gate (section 4), Shorts under 3 min, slow ramp per new channel, measure impressions before judging |
| 2 | **Instagram ProcessingFailedError** on 55 MB story reels | Not the size: limit is 300 MB (VERIFIED). Known Meta bug since mid-Nov on longer Reels; often processes anyway | Encode to Meta's exact spec, poll status and publish if FINISHED, re-encode ladder, failed-post queue |
| 3 | **YouTube sign-in dies every 7 days** | Google OAuth app is in "Testing", which gives 7-day tokens (VERIFIED earlier) | Avles fills the Branding page and presses Publish app (one-time); token watchdog warns 2 days before any expiry |
| 4 | **Laptop off = no posting** | Posting happens only while code runs | Upload 3 days ahead with YouTube's scheduled publish time; catch-up run at every boot |
| 5 | **Free AI rate limits (429/503)** | Up to ~57 AI calls per story before fastcraft | fastcraft batches (3 per call), provider ladder Gemini 3.8 → 3.7 → 3.5 → Groq, story bank written days ahead |
| 6 | **No single source of truth** | Status spread over hundreds of `meta.json` files | One SQLite ledger (free, built into Python); meta.json kept as a copy |
| 7 | **No learning loop** | `LESSONS.md` says "only 2 clips with numbers"; YouTube Analytics scope not granted on new channels | Collector pulls retention curve at 24 h / 72 h / 7 d; learner feeds winners back |
| 8 | **Disk will fill** (~15-30 GB/month) | No cleanup | Janitor: delete posted video files after 14 days, keep scripts + numbers forever |
| 9 | **One ban hits every channel** (same owner) | YouTube terminates all channels of a terminated owner (VERIFIED in research handbook) | Bulkheads: each channel differs in format, voice, visuals, schedule; no cross-posting |

## 4. Target design: the parts

**One rule ties it together: every step reads its job from the ledger and writes its result back.** If the laptop dies mid-step, the next run picks up exactly there. Nothing is ever posted twice, because the publisher checks the ledger (and the channel's own upload list) before uploading.

| Part | Job | Built from (existing code first) |
|---|---|---|
| **Ledger** | One SQLite file `v2/data/ledger.db`: tables `videos`, `posts`, `metrics`, `retention`, `bets`, `genes`, `events`, `tokens` | new, small; imports every existing meta.json once |
| **Idea bank** | Topics, outlier research, and "winning genes" from the learner | `story.py` KINDS, research docs, learner output |
| **Writer** | Writes 3 stories per AI call, judged in 1 call, title = first line | `fastcraft.py` (PR #5) |
| **Story gate** | Rejects weak scripts before any voice/render time is spent | `storycraft/` (PR #3), ship at 18/24 or better |
| **Originality gate** | Blocks a script too similar to any earlier one on any channel (word-overlap check) and blocks a render whose look matches another channel's kit | new |
| **Voice** | Kokoro, per-channel voice cast, ~260-280 words/min | `tts.py`, `v3.speed_up` |
| **Visuals** | Per-channel kit: satisfying backgrounds, 3D cartoon (house style), group chat, history map | `bgsat.py`, cartoon prototype, `v3.render_chat` |
| **Render + spec check** | GPU encode, then ffprobe check: 1080x1920, H.264 High, 30 fps, AAC 48 kHz, -14 LUFS, faststart, captions in safe zone | `core.burn` + new check |
| **Scheduler** | Keeps each channel's YouTube buffer at **3 days** of scheduled uploads; spreads Instagram posts over laptop-on hours | `post.run` (already uses publish time) |
| **Publishers** | YouTube: upload with publish time. Instagram: resumable upload → poll status → publish; trial-Reel mode | `publish_youtube.py`, `publish_instagram.py` (already polls + has trial flag) |
| **Collector** | Views, likes, shares, avg % watched, **retention curve** per video at 24 h, 72 h, 7 d | `stats.py` + YouTube Analytics |
| **Learner** | Scores each "gene" (topic, hook type, length, voice, background, format) by retention lift; writes winners back to the idea bank; marks bets alive/killed | new |
| **Dashboard** | Buffer days per channel, today's funnel, failures, token health, bet scoreboard | existing `v2/dashboard` |
| **Ops** | Task Scheduler (9 AM + at every boot, "run if missed"), token watchdog, disk janitor, daily GitHub code backup, daily ledger copy to `backups\` | existing daily task |

**Life of one video (states in the ledger):** idea → scripted → gated → voiced → rendered → checked → queued → scheduled (YouTube) / posted (Instagram) → live → measured 24 h → 72 h → 7 d → scored. A failure at any step parks the video in `failed` with the reason, shown on the dashboard; it is retried up to 3 times, then left for a human.

## 5. Failure modes and what the system does

| What fails | What the system does |
|---|---|
| Laptop off 1-2 days | YouTube keeps publishing from the 3-day buffer. Instagram pauses. At boot, a catch-up run refills everything |
| Laptop off 4+ days | Buffer runs dry; dashboard shows "0 days left" in red at next boot |
| Free AI quota hit | Next provider in the ladder; if all are down, writing waits and the 7-day story bank keeps renders going |
| YouTube token expired | That channel's uploads pause (others continue); dashboard shows "sign in again: channel X" |
| YouTube "upload limit" | Stop that channel for the day, retry tomorrow |
| Instagram ProcessingFailedError | Poll for 15 min, publish if FINISHED; else re-encode at lower bitrate and retry once; else park in failed queue |
| Script/visual too similar to an earlier one | Blocked at the originality gate, rewritten |
| A channel gets a strike or "reused content" warning | **Freeze that channel and every channel sharing its format** for 48 h, show Avles, no auto-retry |
| Crash mid-upload | Ledger says "uploading"; next run checks the channel's uploads list before trying again (no double posts) |
| Disk under 20 GB free | Janitor runs early |

## 6. How it grows to ~10 channels

1. **Each channel is a bet**, stored in the `bets` table: format, target, kill line, start date. Default kill line (bold-bets rule): under 30% watched, or no post above our median after ~10 posts / 3 days.
2. **Ramp per new channel:** week 1 = 1 Short/day, then 2/day once one video passes 1,000 views, max 4/day. Fast starts on brand-new channels are a spam signal (UNVERIFIED but cheap insurance).
3. **Identity kit per channel** (voice cast, colours, font, background family, format, host persona, posting hours). The originality gate refuses two channels with the same kit.
4. **Add one channel at a time**, only when the buffer for all existing channels has stayed at 3 days for a week.
5. A killed channel's slot goes to the next crazy format, same day.

## 7. The crazy bets built into the design

| Bet | Why the ceiling is high | Kill line |
|---|---|---|
| **Evolution engine**: every video carries "genes" (topic, hook type, twist type, length, words/min, voice, background, format). Each new batch is 70% children of the top 20% videos, 30% wild mutations | Finds formats we would never guess; compounding | After 60 measured videos, no gene lifts % watched by 10 points → back to hand-picked formats |
| **Instagram trial-Reel lab**: post new stories as trial Reels (shown to non-followers first) and let winners graduate | Free A/B test on fresh audiences without hurting the account; fits "burner = test" goal | Average reach under 100 after 10 trial Reels |
| **10-channel portfolio, every channel a different format** (3D cartoon stories, Emperors at War history, group chat drama, two-sides, loophole stories...) | 10 shots at a 10x outlier instead of 1 | Per-channel kill line above |
| **Binge machine**: auto-build 1-3 h compilations from a channel's own best stories | Long-form watch hours are the 2027 YPP route (8,000 h) | Under 2 min average view after 5 compilations |

All four stay inside the hard limits: own original content only, no reuse across channels, no fake engagement.

## 8. Build plan (phased)

**Phase 0: Avles, ~15 min at the laptop (unblocks everything)**
1. Google Cloud console → OAuth consent screen → fill Branding → **Publish app** (ends the 7-day sign-in death).
2. Sign in again on each YouTube channel, ticking the Analytics permission.
3. Create the Emperors at War channel (pending).

**Phase 1, week 1: never stop posting**
1. Ledger (`ledger.db`) + one-time import of all meta.json files.
2. Scheduler keeps a 3-day YouTube buffer per channel; Task Scheduler "at every boot" catch-up.
3. Instagram publisher: spec encode, poll-then-publish, re-encode retry, failed queue.
4. Token watchdog + dashboard "buffer days" and "failed" panels.
5. fastcraft wired into the daily task (story bank 7 days ahead).
*Done when:* 7 days in a row with every channel at 3 days buffer, 0 double posts, Instagram success 90%+.

**Phase 2, week 2: measure everything**
1. Collector: retention curve + avg % watched per video at 24 h / 72 h / 7 d; Instagram reach, avg watch time, shares.
2. Gene tags written on every new video.
3. Bets table + dashboard scoreboard with kill lines.
*Done when:* every video posted 7+ days ago has a retention row.

**Phase 3, weeks 3-4: evolve and grow**
1. Learner + evolution engine feeding fastcraft.
2. Originality gate + identity kits; channel ramp rules.
3. Instagram trial-Reel lab.
4. Add channels one at a time toward 10.
*Done when:* 60 measured videos; first gene lift measured (or the bet is killed).

**Phase 4: money**: binge machine compilations, YPP tracking against the Feb 2027 rules, disk janitor on full auto.

## 9. What is still unknown

- Why YouTube shows 0 views (UNVERIFIED). Phase 2 data (impressions vs views) will tell if it is distribution or the videos.
- Instagram's real daily cap for our account (read it live from the API).
- Whether a brand-new channel ramp actually matters (UNVERIFIED; kept because it is free).
