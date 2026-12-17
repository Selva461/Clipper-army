# ChatGPT + Gemini pipeline critiques, merged and judged (17 Dec 2026)

Inputs: "Faceless Shorts Pipeline Audit" (ChatGPT, .docx) and "Faceless YouTube Shorts & Reels Pipeline Critique" (Gemini, .pdf), both answering our 10-role story-pipeline brief.
Judged against: system-design (PR #6/#7), bold-bets rule, story-shorts-viral-research, storytelling-playbook, video-to-money-map.
Tags: VERIFIED (checked on an official page today), OUR DATA, OPINION (critic's claim, untested), DECIDED-PROPOSED (my call, not yet approved by Avles).

## 1. Verdict in one paragraph

Both critiques land on the same core point and it is right: we built a factory before we built eyes. We have never once read **Shown in feed** or **Stayed to watch** for a single story Short, so we do not know whether our 0 views is "YouTube never showed it" or "people swiped". Every creative change before that number is a guess. Second-strongest shared point: our videos look like one template with swapped nouns (Reddit card, stock b-roll, Kokoro at ~270 wpm, same 12-rule beat sheet), which is exactly the profile YouTube's inauthentic-content rule and its 1 Oct 2026 "prioritise original Shorts" update target. Gemini's #1 claim (API uploads from an unverified project are the cause) is **outdated and thrown out**. Gemini's "one channel, manual upload every 48 h" is safe-mode and is rejected under the bold-bets rule, but a cheap manual-upload control is kept as a test.

## 2. Facts checked today

| Claim | Status |
|---|---|
| Studio has "Shown in feed" and "Stayed to watch / How many chose to view / Viewed vs swiped away" per Short | VERIFIED (YouTube Help 12942217, 12220281) |
| Shorts views = every start/replay since 31 Mar 2025; all formats from 24 Aug 2026; YPP money and eligibility use engaged views | VERIFIED (Data API revision history) |
| Unverified API projects force uploads to Private | **FALSE since 2 Nov 2026** (Data API revision history; Google issue 572863050). Gemini is out of date. |
| YouTube is reducing Shorts reach for non-original / template content | VERIFIED (TeamYouTube blog "Prioritizing original content on Shorts", 1 Oct 2026) |
| YPP rejects "narrated stories with only superficial differences" | VERIFIED earlier (15 Dec) |
| Shorts over 1 min with an active Content ID claim are blocked worldwide | VERIFIED (Shorts 3-min help page) |
| "Shown in feed" is in the Analytics API | NOT FOUND. The API has `engagedViews`; Shown in feed / Stayed to watch appear Studio-only. Treat as unverified until tested. |
| New channels + API uploads look like a spam network | OPINION, no source given |
| Normal speech 140-160 wpm, fast creators 180-205 | OPINION; OUR DATA: 32 outliers measured at 260-335 wpm (but from established channels) |

## 3. Kept (both agree, or one is clearly right)

1. **Eyes before more factory.** Collector must store, per video: shown_in_feed, stayed_to_watch %, engaged views, views, avg view duration, avg % viewed, retention curve, shares, subs gained. Code gap found: `v2/factory/youtube.py watch()` asks for views/AVD/APV/shares/likes/subs but **not `engagedViews`**, and nothing reads Shown in feed. Fix: add `engagedViews` to the API call; get Shown in feed + Stayed to watch from Studio (laptop built-in browser read of the Shorts Content tab, or Avles's 2-minute screenshot) until an API route is proven.
2. **First check, today:** open Studio > Analytics > Content > Shorts on PTD, Peak Stream, ChatClipIt. If Shown in feed is ~0 the problem is distribution, and the script/voice/visual changes below wait. If it is hundreds with low Stayed to watch, it is the opening.
3. **Breed on relative scores with a minimum sample, not raw views.** Fitness = stayed-to-watch and APV versus the channel's own median, only for videos with >= N shown-in-feed (start N = 500). Both critics; matches our design's intent, makes it explicit.
4. **Post-publish verification.** After upload record: video id, URL resolves under /shorts/, privacy Public, processing finished, rejection/restrictions, duration <= 180 s, vertical. `status()` today only reads privacy + counts. Would have caught the 12 long 4-9 min uploads.
5. **Shorts UI safe-zone check** in media.py: captions clear of bottom ~25% and right ~15%.
6. **Stop forcing one beat sheet.** Writer picks one of several structures per premise (mystery / moral-choice / revenge / kishotenketsu twist-without-conflict). The 12-rule craft judge stays as a rewrite helper but **can no longer approve publication alone**; add a hook gate on the first ~40 words (tension in sentence 1, no stock AI phrases, a visual conflict by second 5).
7. **Visuals must show the story.** Generic stock b-roll is the weakest link for both views and YPP. Primary visual paths: 3D cartoon (Avles picked this look 17 Dec) and ChatClipIt animated chat UI. Stock only as a last-resort filler.
8. **SFX on turns, reveals and punchlines only**, not every cut.
9. **Dec 24 PTD vs Peak Stream test** = directional only, not proof (different channels). Keep it running, it costs nothing; do not kill or switch a channel on it alone.
10. **Don't claim fiction is a real Reddit post.** A fake Reddit card on an invented story implies false provenance. Card should read as our own brand ("Plot Twist Daily story"), not a Reddit screenshot.
11. **Keep production evidence** (drafts, scene files, voice sources, licences) per video. The ledger already holds most; add a folder pointer per video id.

## 4. Thrown out (useless, wrong, or already done)

- Gemini "API publishing is the #1 cause of 0 views / unverified projects stuck Private" -> outdated (see section 2) and our videos already show Public.
- Gemini "consolidate to 1 channel, 1 manual upload per 48 h for 14 days" -> safe-mode, contradicts the standing bold-bets rule. Replaced by a cheap control test (bet B2).
- Gemini "log 3 metrics in a spreadsheet" -> the ledger + collector already does this better; the only missing piece is the Studio-only numbers.
- ChatGPT "reorganise into 7 departments" / Gemini "collapse to 6 stages" -> renaming boxes, zero effect on views.
- ChatGPT "-14 LUFS isn't magic" -> true and irrelevant; it's a loudness safety check, not a growth lever.
- ChatGPT "same story at 215 vs 240 wpm on the same channel" -> **rejected**: two near-identical uploads is exactly "narrated stories with only superficial differences" and breaks Avles's no-variations rule. Use different stories, one variable alternated across batches, compare medians.
- Gemini "drop the story judge entirely" -> partly rejected: keep it as rewrite help, only remove its veto power (item 6).
- "Respect AI disclosure" -> already done (IG AI label auto-set via API; YT toggle not needed for stylised/fictional).
- "Freeze genetic tagging" -> half-kept: keep tagging every video (free), but the learner may not act until it has the minimum sample (item 3).

## 5. Where they disagree with our measured data (settle by test, not by opinion)

| Lever | Our outlier data (15 Dec) | ChatGPT | Gemini | Decision |
|---|---|---|---|---|
| Length | 155-180 s (26/32 winners) | let premise decide, test 45-60 / 75-100 / 120-170 | 45-65 s | Test. Our winners were established channels (survivorship), critics' point stands for cold start. |
| Voice speed | 260-335 wpm | test 190/215/240 | 175-205 + 150-300 ms beat pauses | Test 200 vs 270 alternating batches. |
| Title | spoken word-for-word as line 1 | specific conflict titles | <45 chars, NOT a copy of line 1 | Keep line-1 title (measured), cap at 45 chars so it isn't truncated. |
| Frame 1 | title card | (title card isn't a thumbnail) | delete card, action + 3-5 word banner | Test card-first vs action-first. Standing rule "card = cover" stays for the IG cover / channel grid. |

## 6. Crazy bets that come out of this (bold-bets format)

| # | Bet | Target | Kill line | Data |
|---|---|---|---|---|
| B1 | **Read the eyes now**: Shown in feed + Stayed to watch on all existing story Shorts | Know which of the two problems we have | n/a (diagnosis, 10 min) | Studio Shorts tab |
| B2 | **Manual-vs-API control**: 2 Shorts uploaded by hand in Studio app on one channel, same day as 2 API uploads | Prove or kill the "API = 0 reach" theory | If manual also gets ~0 shown in feed, theory dead | Shown in feed at 48 h |
| B3 | **Cold-start sprint format**: 45-60 s cartoon-3D or chat-UI stories at ~200 wpm, action frame 1, new burner channel | Stayed to watch > channel median, APV > 80% | < 30% APV or no post above median after 10 posts | Studio per-Short |
| B4 | **Local LLM on the laptop RTX** (Qwen/Llama 8-14B quantised) as the drafting engine; Gemini/Groq only for the judge | Zero 429s, unlimited drafts | If drafts score < 18/24 on our judge in 10 tries | ledger AI log |
| B5 | **Avles's own voice on one channel** for 10 videos (biggest originality signal, IG "Unoriginal" flag history) | Stayed to watch +10 pts vs Kokoro | No lift after 10 | Studio |

B4 needs a check of the laptop GPU's VRAM before building; B5 needs Avles's yes (it's his voice).

## 7. Changes to hand to the system-design build (PR #6/#7)

1. youtube.watch(): add `engagedViews`; store in metrics.
2. New stage `verify` after upload: videos.list part=status,processingDetails,contentDetails; check uploadStatus, rejectionReason, duration <= 180 s, privacy; resolve /shorts/<id>; mark failed otherwise.
3. Studio reader: laptop built-in browser job that reads Shown in feed + Stayed to watch per Short into metrics (until an API source is proven).
4. media.py: safe-zone assertion; SFX-on-turns rule.
5. Learner: fitness = relative to channel median, min 500 shown-in-feed; no action below sample.
6. Writer: structure chosen per premise; hook gate replaces craft-score-only ship gate.
7. Packager: title <= 45 chars; Reddit card replaced by own-brand card.

None of section 7 is built yet. Proposed, waiting for Avles's "go" on the order (B1 first).
