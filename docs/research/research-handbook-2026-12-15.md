# Clipper Army research handbook

Dec 15, 2026 @Avles

This handbook collects everything Clipper Army has researched, built and decided from 28 Nov to 15 Dec 2026 in one place. Nothing here is new research: it joins the project notes, reports, briefs and audits into chapters.

## How to read this handbook

**The short version.** The old stream-clipping app worked technically but hit originality walls on both platforms. On 10 Dec the project pivoted to original written stories voiced by AI (the "v2" pipeline). Research since then says the money is in long-form video, that our biggest risk is YouTube's mass-production rule, and that the strongest new idea is a 3D "how machines work" channel.

**Tags used throughout.**

| Tag | Meaning |
| --- | --- |
| VERIFIED | Checked on an official page (YouTube Help, Instagram Help, Meta developer docs, government sites) |
| UNVERIFIED | From third-party blogs, creator forums or a single source |
| MODELLED | Our own maths or an estimate built on data |
| DECIDED | A choice Avles made; it stands until he changes it |

**Where the full reports live.** Each chapter is a summary. The full, sourced reports are:

| Report | Date | Where |
| --- | --- | --- |
| Clipping playbook (old app strategy, 30-day plan) | 28 Nov | [artifact](https://claude.ai/artifact/6aNE6LAHCxrQvQ3iNCZd14) |
| Code audit of the old app | 29 Nov | project files: audit/AUDIT-2026-11-29.md |
| Gemini and Meta reviews of the clip process | 30 Nov | project files: briefs/ |
| Free video tools on GitHub | 3 Dec | project files: research/github-video-tools-2026-12-03.md |
| Story Shorts viral study and safety report | 15 Dec | [artifact](https://claude.ai/artifact/Qbzjy9gihAwAM1ZkYw4gMR) |
| Video-to-money map (28 sections, 18k words) | 15 Dec | [artifact](https://claude.ai/artifact/QzvxGhxofCuNwdo3VamJPC), repo docs/research/video-to-money-map.md |
| Best faceless channel ideas | 15 Dec | [artifact](https://claude.ai/artifact/Ei8ttbiAA7Z4545rFwC1zu), repo docs/research/faceless-channel-ideas-2026-12-15.md |
| Storytelling playbook (12 rules, beat sheet, twist and ending toolkits, before/after rewrite) | 16 Dec | repo docs/research/storytelling-playbook-2026-12-16.md |

Facts age quickly. Anything older than about 30 days should be re-checked before a big decision.

## 1. Goals, accounts and channels

The goal today is money from views: 100k views and 1k likes as the near target, and YouTube Partner Program (YPP) income as the real one. Avles has been told honestly that no view count can be guaranteed.

### 1.1 How the goal changed

| Date | Goal | Notes |
| --- | --- | --- |
| 28 Nov | 1B views, 50k followers | Original wish. Research showed 1B needs 5.5-11M views a day; the top clip channel did about 111M a month (MODELLED) |
| 28 Nov | 10-50M views and 2 paying clients in 6 months | Reset goal Avles accepted. Money first: "as long as I'm paid, anything is fine" |
| 1 Dec | Retention-first testing | IG and YT became test accounts. Post many unique clips, read retention graphs, aim for about 50% retention; below 30% never goes to a main page |
| 10 Dec | New setup, "anything goes" | Stream clips dropped. Original written stories voiced by AI. Up to 10 accounts, any laptop storage |
| 15 Dec | 100k views + 1k likes, then YPP money | Full posting access given at 12:54 IST |

### 1.2 Accounts today

| Account | Platform | Content | Status (15 Dec) |
| --- | --- | --- | --- |
| Plot Twist Daily | YouTube | Everyday drama stories | Created, connected, about 4 posts a day |
| Peak Stream | YouTube | Revenge and "was I wrong" stories | Created, connected, about 4 posts a day |
| ChatClipIt (@ChatClipIt) | YouTube | Was stream clips, now stories and group-chat drama | About 4 posts a day |
| thechatclipit | Instagram | Was stream clips, now story Reels | Profile flagged "Unoriginal content" since 2 Dec |

The two new channels sit on separate Google accounts (plottwistdaily16 and peakstream27). Instagram for the new channels waits for 3 days of YouTube data.

### 1.3 The multi-account vision

Avles wants about 10 accounts, each with its own niche that never overlaps another, and every video unique to one channel (DECIDED, 28 Nov). Research on 15 Dec added a warning: YouTube's spam rule covers "coordinated networks of channels", and one terminated channel bars the owner from all channels (VERIFIED). So new channels should launch one at a time and look genuinely different, not like shades of one format.

### 1.4 Things Avles wants later, not now

AI-made Reddit-style story videos (now partly done in v2), horror stories and confession channels were listed as future ideas on 28 Nov. Horror was later marked as a niche to avoid (chapter 8).

## 2. The old clip app (v1) and what we learned

The v1 app found funny moments in big streamers' streams, cut them into vertical clips and posted them, but both platforms treated the clips as reused content, so views stayed near zero. It still runs on the laptop, untouched, at C:\\clipper-army.

### 2.1 What it does, step by step

1. **Find streams.** 17 sources on YouTube, Twitch and Kick (Speed, Kai Cenat, Adin Ross, N3on, Lacy, CaseOh, Jynxzi and others). xQc paused; casino streams skipped.
2. **Find moments (Moment Radar).** Chat speed, emote spikes, existing clips and YouTube "Most Replayed" mark candidate moments. Merit = views divided by the streamer's median, so good streamers get more clips without a fixed cap.
3. **Transcribe and cut.** Whisper speech-to-text (GPU since 30 Nov). Clips follow the conversation, open with a 1 s flash of the peak, then the setup.
4. **Two renders per moment.** Instagram 20-30 s, YouTube 18-45 s with a 59 s hard cap.
5. **Hooks, captions, safety.** AI (Gemini Flash first, Groq backup) writes hooks with real tension; stock hooks are banned. Proper capital letters on names. Slurs masked and bleeped; a hard-R slur rejects the clip; nudity means skip.
6. **Manual approval.** Avles approves every clip in the panel. Skip asks "why" so the app learns.
7. **Post.** YouTube by API into 10 slots (04:30-07:30 IST, which is 6-9 PM US Eastern). Instagram by the Graph API.

### 2.2 How it was built

The code grew through backups named k to z21 between 28 Nov and 2 Dec, each installed and checked file by file. A code audit on 29 Nov found and fixed queue, double-post and lock problems (project files: audit/AUDIT-2026-11-29.md). All code follows Karpathy's four rules (think first, keep it simple, change only what is asked, test first) plus the Ponytail skill (DECIDED, 29 Nov).

### 2.3 Why it stopped working

| Problem | What happened | Tag |
| --- | --- | --- |
| Instagram "Unoriginal content" | Whole profile flagged on 2 Dec. Non-followers no longer see posts. Deleting posts does not lift it; recovery needs a large share of the last 30 days to be original | VERIFIED (in-app status) |
| YouTube Shorts reach | Shorts got 0-30 views. Since 1 Oct 2026 channels that mainly re-upload others' clips get less reach; template edits don't count as original | VERIFIED |
| Reused-content rule | Blocks YouTube money even with the streamer's permission | VERIFIED |
| Clipping campaigns crowded | Kai Cenat's GTA 6 pool had 5,043 clippers at about $0.10 per 1,000 views effective | UNVERIFIED |
| Daily upload limit | YouTube channels hit a limit of about 10 uploads a day | Seen by us, not documented |

### 2.4 Lessons carried forward

- Raw clips with captions are not original. Own voice, commentary or storytelling is (VERIFIED, TeamYouTube 1 Oct 2026).
- Memes or an AI filter on top of someone else's footage are superficial and probably still "unoriginal".
- Avles rejected two quick tests: a code-drawn flat cartoon (3 Dec, "shit") and streamer commentary Reels (10 Dec). Do not make either again.
- The panel must never need a manual refresh, and working code is never overwritten without a backup in C:\\clipper-army\\backups\\ (DECIDED).

## 3. The v2 story pipeline

The v2 setup (built from 10 Dec, in C:\\clipper-army\\v2) turns original written stories into finished vertical videos in about 10 seconds each, with no paid services. By 15 Dec it had 110 videos rendered and queued for three channels.

### 3.1 How a video is made

1. **Story.** An AI writes an original Reddit-style story (Reddit itself blocks scraping, so nothing is copied). Avles's two-stage method is built in: a "data pack" of viral angles and hooks first, then a human-sounding rewrite with banned robotic words and a read-aloud check.
2. **Voice.** Kokoro, a free text-to-speech model (Apache licence), reads it with pauses that follow the mood.
3. **Captions.** Word-by-word captions synced to the voice.
4. **Background.** Free-to-use gameplay such as Minecraft parkour or Steep, muted.
5. **Render.** ffmpeg builds the 1080x1920 video. Speed went from 72 s to 10.4 s per video (floor about 4.5 s).
6. **Queue and post.** Videos go into a per-channel queue and post about 4 a day, 3 hours apart (chapter 4).

### 3.2 Formats in the queue

| Format | Length | Where |
| --- | --- | --- |
| Single story Short | 48-90 s | All three channels |
| 4-part cliffhanger series | Parts of about 60 s | All three |
| Full story | 4-10 min | All three |
| New-format samples (v3) | About 2:57 each | Waiting for Avles's verdict: ChatClipIt group-chat drama, Plot Twist Daily and Peak Stream samples in C:\\clipper-army\\v2\\work\\ |

### 3.3 Where it falls short (from the 15 Dec research)

| Today | What winners do | Tag |
| --- | --- | --- |
| 48-90 s stories | 155-180 s complete stories (26 of 32 outliers) | UNVERIFIED pattern from our own sample |
| About 146 words at 181 words a minute | 780-960 words at 260-335 wpm. Kokoro sounds natural up to about 250-270 wpm | UNVERIFIED (one thesis) |
| Hook differs from title | Title spoken word for word as line 1 | Observed |
| Ends on a question, 4-part cliffhangers | One complete story with a punchline ending | Observed |
| Minecraft parkour recorded by others | Satisfying close-up clips cutting every 2-3 s; our own footage or Pexels/Pixabay | VERIFIED licence risk |
| Same voice, captions and background on 3 channels | Distinct theme and look per channel | VERIFIED spam-rule risk |

Avles said yes to all the proposed changes on 15 Dec. Not all are built yet (chapter 11).

### 3.4 Technical specs to use

- **Audio:** -14 LUFS loudness, -1 dBTP peak, music 18-24 dB under the voice. YouTube Audio Library is the only Content-ID-safe music source (VERIFIED for the library; -14 LUFS is observed, not published).
- **Export:** 1080x1920, 30 fps, H.264 High, closed GOP 15, BT.709, AAC 48 kHz, faststart.
- **Safe zone:** keep text inside x 65-888 and y 288-1248 on a 1080x1920 frame.
- **Kokoro safety:** its Hugging Face account was taken over in Nov 2026 (a demo, no bad weights found). Pin the version and check the file's SHA-256 hash.

## 4. Posting and scheduling

Posting runs from the laptop through the official YouTube and Instagram APIs, about 4 videos a day per YouTube channel, 3 hours apart. The laptop is the bottleneck: Avles is at it only after 11 PM IST and it is often off by day.

### 4.1 YouTube

- **API limits (VERIFIED, since 1 Jun 2026):** uploads and searches each get their own 100 calls a day; other calls share 10,000 units. The old "6 uploads a day" maths is obsolete.
- **Channel upload limit:** about 10 a day, hit on 1 Dec. Not in any official page we found.
- **Sign-in tokens:** the Google OAuth app "ChatClipIt Poster" is in Testing mode, so sign-ins expire every 7 days and posting stops silently. Fix: set it to "In production" (personal use under 100 users needs no Google review, VERIFIED). Both new channel emails were added as Test users on 15 Dec; Publish stays greyed out until the Branding page is filled in.
- **Timing:** v1 used 10 slots at 04:30-07:30 IST (6-9 PM US Eastern). Re-check from our own Studio data after 2 weeks.
- **Verification:** intermediate features on; advanced features video check submitted 1 Dec.

### 4.2 Instagram

- **Token:** the long-lived token expires 27 Jan 2027 (reminder set for 20 Jan). On any "session expired" error, repeat the token steps: Graph Explorer, extend, paste into .env, Check Instagram.
- **Big Reels bug:** since mid-Nov 2026 the API often reports ProcessingFailedError on Reels over about 30-45 s, yet many still process. Fix: poll the container status and publish if it says FINISHED (UNVERIFIED, community reports).
- **AI label:** set automatically through the API (is\_ai\_generated=true) since 15 Dec.
- **Schedule file:** C:\\clipper-army\\config\\schedule.json overrides the defaults (20 a day, any hour since 2 Dec). Delete it to return to 5 a night.

### 4.3 Posting rules Avles set

| Rule | Date | Status |
| --- | --- | --- |
| Manual approval of every v1 clip | 28 Nov | DECIDED |
| No phone or remote access through Tailscale, Telegram, ntfy or similar | 28 Nov | DECIDED |
| No paid services; keys only in .env, never pasted in chat | 28 Nov | DECIDED |
| Post every approved clip during the test phase | 30 Nov | DECIDED |
| "Hold" on all posting | 15 Dec morning | Lifted 12:54 IST the same day |
| Daily auto-post task on the laptop | 15 Dec | Waiting for Avles's OK |

### 4.4 What to read after posting

Every 72 hours and again at day 7, per video: "Stayed to watch" (aim 70%+), average percentage viewed (aim 60%+ for videos over 60 s), where retention drops, US share and click-through by source. On Instagram: skip rate and sends per reach. A 72-hour report on the new channels is due around 18 Dec (UNVERIFIED targets from 1of10; metrics VERIFIED in YouTube Help).

## 5. Platform rules: YouTube, Instagram, AI labels, originality

The single biggest risk to all future income is YouTube's mass-production rule, because our current setup closely matches YouTube's own example of it. Everything else in this chapter is fixable in a day or less.

### 5.1 YouTube: mass production and inauthentic content

- **Spam policy (VERIFIED):** it bans using AI "to churn out high volumes of similar content with minimal changes". Its example: "Channels that use the exact same background music and repetitive AI generated imagery across many videos, with each video reading out an AI-generated script." It covers "coordinated networks of channels".
- **Termination spreads (VERIFIED):** a terminated owner may not use or create any other YouTube channel, and this applies to all existing channels.
- **YPP inauthentic content (VERIFIED):** content must not be "mass-produced, generic, repetitive". TeamYouTube's own example: "A channel that uploads narrated stories with only superficial differences between them." AI use itself is allowed.
- **What reviewers look at (VERIFIED):** main theme, most-viewed and newest videos, the biggest share of watch time, titles, thumbnails, descriptions and the About section.
- **July 2026 clarification:** three buckets: generic or repetitive, off-putting, and AI personas on health, legal, finance or politics. A shared intro and recurring characters are fine if each video has a distinct storyline (VERIFIED paraphrase).

**Fixes (MODELLED, tied to the rule text):** give each channel a distinct theme or merge Plot Twist Daily and Peak Stream; cut volume to 1-3 unique Shorts a day; keep a variation log per story (setting, twist, outcome); rotate music and visuals; add a host voice such as the "Verdict" persona; write a real About section; never upload the same video to two of our channels.

### 5.2 YouTube: reused content and originality

- Re-uploading others' clips gets less Shorts reach since 1 Oct 2026; template edits do not count (VERIFIED).
- Own voice, commentary, storytelling or point of view counts as original (VERIFIED).
- Reusing our own Shorts inside our own long videos is allowed (VERIFIED).
- Shorts over 60 s with any Content ID claim are blocked worldwide (VERIFIED).

### 5.3 Instagram: originality flag

- Instagram demotes unoriginal content; captions, credits and borders do not make a repost original (VERIFIED).
- thechatclipit was flagged on 2 Dec for the whole profile. The fix: delete flagged reposts, appeal false flags, post only originals for 30 rolling days, check Account Status weekly, then press Review after about 2 weeks. Only the in-app Account Status is authoritative.
- Instagram publishes no percentage for "significant" original share, and no appeal timeline.

### 5.4 AI labels

| Platform | Rule | Our action | Tag |
| --- | --- | --- | --- |
| Instagram | Realistic AI audio (a Reel narrated with a realistic AI voice) must be labelled. Since 2 Dec 2026, unlabelled realistic AI is not recommended, and repeat cases hit the whole profile. The label itself is not penalised | Label set automatically via API since 15 Dec | VERIFIED |
| YouTube | Disclosure not needed for AI-written scripts; ticking it is harmless. No page says TTS fiction needs it | Optional | VERIFIED / open question |

### 5.5 Instagram content traps

- Text montages, slideshows and static images can't be monetised. The ChatClipIt group-chat format is at risk: animate it, keep the chat under half the frame, add motion and commentary (VERIFIED rule, no published threshold).
- "Comment PART 2" counts as comment bait. A comment-to-DM for a real resource is fine (VERIFIED).
- Reels over 3 minutes are not recommended to non-followers (VERIFIED).
- Max 5 hashtags. Sends per reach is the top signal for non-followers (VERIFIED, Mosseri).

## 6. What makes videos go viral (findings)

The clearest finding: winning story Shorts tell one complete story in about 2.5-3 minutes, fast, with the title as the first spoken line. Most of this chapter comes from our own 15 Dec study, so it is a strong pattern but not proof (UNVERIFIED).

### 6.1 The 15 Dec story Shorts study

**Method.** 18 story channels, 30 newest Shorts each. An outlier was posted since 1 Dec, had 25,000+ views and 5x the channel's median. That gave 32 outliers, read through their transcripts.

| Pattern | Winners |
| --- | --- |
| Length | One complete story of 155-180 s (26 of 32) |
| Words | 780-960 words at 260-335 words a minute |
| Opening | The title spoken word for word as line 1 |
| Visuals | Satisfying close-ups cutting every 2-3 s; no Minecraft |
| Captions | One word at a time |
| Writing | Scenes and dialogue, not summary |
| Ending | A punchline, no "Part 1" |
| Description | Empty |
| Volume | 3-6 posts a day |

### 6.2 Length

Avoid the 31-90 s "dead zone", which has the lowest median views (UNVERIFIED, Returbe). For stories, use 155-180 s. Instagram v1 research said 20-30 s, or 12-18 s for a punchline clip (Meta research), and YouTube 18-45 s for stream clips.

### 6.3 Hooks and openings (from the v1 work)

- Open with a 1 s flash of the peak, then the setup already in motion.
- Put tension in the first 6-7 words and the turn by 5-10 s.
- Every hook must name the moment. Banned stock hooks: "Pause the exact second X reacts", "The most rewatched X moment" (DECIDED, 30 Nov).
- Proper capital letters: names right, the rest in sentence case, e.g. "Lacy: 1 of 1 Ashtan Genty" (DECIDED).
- Make it pass the mute test: the captions alone must carry it.

### 6.4 Script method (Avles's two-stage method)

1. **Data pack:** 5 viral angles, 5 hook patterns with a 5-10 word fill and why each works, exactly 3 core points. Stop and show.
2. **Final script:** hook under 2 s, the 3 points in order, one rhetorical question in the middle, contractions, short sentences, 2 alternative hooks.
3. **Banned words:** delve, furthermore, moreover, in conclusion, unlock, game-changer, revolutionize, elevate, embark, tapestry, landscape, crucial, pivotal, in today's digital age.

For the 3-minute stories it is adapted: 3 story beats and sentences mostly under 15 words. Its 25 s / 12-word limits are not used there (DECIDED, 15 Dec).

### 6.5 Other studies

- **Togi's AI reels (2 Dec):** fully AI-made Pixar-style films of his own true stories, 1.2 s a shot, money number in the first 2 s, a real-footage reveal at the end. Original because the story and the visuals are his own.
- **Adley's retention reel (1 Dec):** claims of 1B views a month and 50-60% retention are unverified; "page health" is creator slang.
- **3D low-poly comedy dossier (15 Dec):** claimed 69.5M views and about EUR 10,223 in 6 weeks (about EUR 147 per 1M views). UNVERIFIED. A 30 s prototype was built (chapter 8).

### 6.6 Creative formats proposed

Verdict host persona, group-chat drama, evidence pop-ups, loophole stories, two sides of one story, a "same building" anthology, multi-voice drama and an AskReddit-question format. None has data yet.

### 6.7 Storytelling craft (16 Dec playbook)

Full report: docs/research/storytelling-playbook-2026-12-16.md. It explains why stories hold people and gives rules for our scripts. Nothing in the pipeline has changed yet.

- **Three engines:** suspense (delay the outcome), curiosity (show a strange result first), surprise (an unexpected event). Adding a surprise raised liking and memory most (VERIFIED, peer-reviewed).
- **Don't spoil the twist in the hook:** three of four spoiler studies found spoilers reduce enjoyment (VERIFIED).
- **More turns win:** the most downloaded books had two or more ups and downs, not one (VERIFIED, downloads as proxy).
- **Equal justice:** endings where the punishment fits the crime are liked most; too much revenge makes the villain sympathetic (VERIFIED).
- **Therefore or but, never "and then"** between beats (Parker and Stone; craft advice).
- **Plant and pay off; luck can get the hero into trouble, never out** (Pixar; craft advice).
- **Worldwide:** "reward good, punish bad" is the pattern shared across cultures; explain or swap local terms such as "HOA" (VERIFIED, folktale research).
- **Score sheet:** 12 checks, ship at 18 of 24. The 30 s Gary script scored 9; the playbook rewrite scored 22 (our own score, to be tested on retention graphs).

## 7. Money and monetisation

Long-form video is the money engine: it earns 10-35 times more per view than Shorts, and it is the only realistic way into YPP for channels started in December. Clipping campaigns are the fastest cash, but they build nothing of our own.

### 7.1 YPP rules from 1 Feb 2027 (VERIFIED, YouTube blog 10 Aug 2026)

| Requirement | Number |
| --- | --- |
| New applicants | 1,000 subscribers plus either 8,000 public long-form watch hours in 365 days, or 20M engaged Shorts views in 90 days |
| Shorts ad revenue (all channels) | 10M Shorts views in 90 days |
| Activity rule | 1,000 hours in 365 days, or 1M Shorts views in 90 days, or 2 long videos / 5 Shorts in 90 days |
| New terms | Accept by 31 Jan 2027 |
| Fan-funding tier (memberships, Super Thanks) | 500 subscribers, unchanged |

Only channels already in YPP are grandfathered. Applying before 1 Feb under the old 4,000-hour bar is very unlikely for December channels. Check around 20-25 Jan and apply the same day only if 1,000 subs and 4,000 hours are met.

### 7.2 Route maths (MODELLED)

| Route | Views needed per day |
| --- | --- |
| 20 min long-form (25% average view) | About 263 |
| 30 min long-form (19%) | About 175 |
| 3 h compilation | About 38 |
| Shorts (20M in 90 days) | About 222,000 |

### 7.3 Rates

| Source | Rate | Tag |
| --- | --- | --- |
| Long-form story RPM | About $2-4 per 1,000 views | MODELLED |
| Education and Science RPM | $10.22 median | UNVERIFIED (AIR data) |
| All long-form median RPM | $2.30 | UNVERIFIED (AIR data) |
| Shorts RPM, US viewers | About $0.08-0.33 | UNVERIFIED |
| Shorts RPM, India viewers | About $0.008 | UNVERIFIED |
| January RPM | About 34% below November | UNVERIFIED |
| Instagram per view (India) | About $0 | VERIFIED (no program) |

### 7.4 Recommended posting mix (MODELLED)

- **Long-form story sets:** 3-5 a week, 20-40 min, 3-6 new stories each, Verdict host linking them, chapters and mid-rolls at story breaks.
- **Sleep compilation:** 1 a week of 2-3 h, built from our own stories with fresh narration.
- **Shorts:** 1-3 a day, each unique, with the "Related video" link set to the long video (YouTube calls it the most effective bridge, VERIFIED).
- **Instagram Reels:** same master, AI label on, 3 min or less.

### 7.5 Other money, by time to first dollar

| # | Stream | Time | Key facts |
| --- | --- | --- | --- |
| 1 | Clipping campaigns (Content Rewards on Whop, clipping.net) | Days | $0.50-1.50 per 1,000 views; 10% fee; India supported (UNVERIFIED). Lacy had a $25k pool to 21 Dec (needs 1M approved views) |
| 2 | Digital products | Weeks | Payhip 5%; new Gumroad India accounts paid via PayPal only; Lemon Squeezy closed to new sellers (VERIFIED) |
| 3 | Affiliate | Weeks-months | Amazon US pays Indians only by gift card or cheque; ClickBank and PartnerStack pay Indian banks (VERIFIED) |
| 4 | Services | Weeks | Script writing or pipelines for others, paid via Wise/Skydo/Payoneer |
| 5 | Fan funding at 500 subs | 2-6 months | Available in India; small for faceless channels |
| 6 | YPP ads | 4-12+ months | Section 7.1 |
| 7 | Sponsorships | After steady views | Median about $36 per 1,000 projected views under 100k subs (UNVERIFIED). Estimate $300-700 per deal at 20k average views |
| 8 | Instagram Gifts / Marketplace / Subscriptions | 500 / 1k / 10k followers | VERIFIED thresholds |

### 7.6 Getting paid in India

1. AdSense with the name matching PAN. Payment by bank wire only, $100 threshold, a PIN letter takes about 3 weeks.
2. W-8BEN tax form with PAN: 15% tax on US earnings only. Without it, Google can withhold 24% of worldwide earnings (VERIFIED).
3. Income-tax Act 2025 (from 1 Apr 2026): presumptive tax is now section 58(2), Form 44 replaces Form 67. GST registration at Rs 20 lakh turnover; export under LUT. Business vs profession classification is contested: ask a CA (UNVERIFIED).

## 8. New channel ideas

The pick is a global 3D "how machines work" channel: animated cutaways of everyday, giant and extreme machines, never weapons. It is the safest kind of original content and the leaders in the niche barely upload.

### 8.1 The pick: 3D "how machines work" (DECIDED direction, 15 Dec)

- **Why:** pictures explain across languages; Jared Owen has 4.4M subs and Animagraffs 1.94M with about 4.7M views a video while uploading only about 0.6 times a month; Discover Inside started May 2026 and has 106k subs (UNVERIFIED third-party stats).
- **Format:** 12-25 min long videos, plus 30-50 s Shorts that show one "aha" moment and point to the long video.
- **First topics:** escalator, elevator safety brakes, jet engine, ATM, Panama Canal locks, tunnel boring machine, container ship, mechanical watch, nuclear power plant, Mars rover, combine harvester, Bagger 288.
- **Recipe (free):** Blender driven by Python, CC0 models and textures (Kenney, Quaternius, Poly Haven), labels in Manim or HyperFrames, Qwen3-TTS or Kokoro voice, YouTube Audio Library music.
- **Expected RPM:** $3-8 (estimate).
- **Risks:** quality bar set by the leaders, 1-2 videos a week at most, engineers will spot mistakes, may attract kids (mark not made for kids).
- **30-day test:** 4 long videos and 8-12 Shorts. Pass = CTR 5%+, average view 40%+, one long video over 10k views, one Short over 100k, 300+ watch hours. Stop if CTR is under 3% on all four.
- **Next step:** one escalator sample before posting anything.

### 8.2 Runners-up

| Rank | Idea | Notes |
| --- | --- | --- |
| 1 (US list) | Aviation and engineering accident breakdowns | From public NTSB files; worldwide version can use UK AAIB (OGL) and Australia ATSB (CC BY); France BEA needs a licence |
| 2 | Sea, ice and mountain disasters with maps | Highest narrative view median (24k) |
| 3 | Data autopsies of dead chains and malls | SEC filings, census maps |
| 4 | "Every X explained" and hour-by-hour science sims | NASA/USGS data, Manim |
| 5 | Money mechanics | Narrator only, never an AI "expert" |
| Also | Megaprojects, global brand rise and fall | Global re-rank |

**Avoid:** sleep history, horror, motivation, kids, lofi, quiz Shorts, what-if cartoons, state-ranking maps, bodycam true crime, and any war content (Avles, 15 Dec).

### 8.3 3D low-poly comedy Shorts (prototype built)

A 30 s test was made in the cloud for free (three.js, Kokoro voice, ffmpeg): "Gary blocks my driveway, so I build a garage around his truck and lock it". It takes about 20 min to render in the cloud. Not posted; waiting for Avles's verdict. Known weak shot at 9.5 s. Files: project files lowpoly-prototype/.

### 8.4 Other proposals

- "Same building" story anthology on a new YouTube account, and a wholesome-twist Instagram account (proposed 15 Dec).
- Earlier US-first plan: a shared data-documentary pipeline and an aviation channel with a 30-day test. Replaced by the global 3D pick.
- Standing rule: Avles's ideas are inputs, not orders. A better idea may replace, merge or become a new account rather than replace a working channel (DECIDED, 15 Dec).

## 9. Tools and licences

The business is commercial, so every tool must allow commercial use. Everything in use today is free; no paid service or card is used (DECIDED).

### 9.1 Tools in use or tested

| Tool | Job | Licence | Status |
| --- | --- | --- | --- |
| Kokoro TTS | Voice | Apache | In use (v2). Pin version, check hash |
| Whisper / faster-whisper | Speech to text | MIT | In use (v1, GPU) |
| ffmpeg | Render | LGPL/GPL build | In use |
| Gemini Flash, Groq gpt-oss-120b | AI writing | Free API tiers | In use; keys in .env |
| pycaps | Animated word captions | MIT | Tested 3 Dec |
| MoviePy 2 | Freeze, zoom, replay edits | MIT | Tested 3 Dec |
| HyperFrames | Motion-graphics video from HTML | Apache | Tested 3 Dec (about 3 min render) |
| three.js + headless Chromium | 3D low-poly scenes | MIT | Prototype 15 Dec |
| Qwen3-TTS | Directable voice | Apache | Ranked best; needs 4-8 GB GPU memory |
| auto-editor | Dead-air cuts | Public domain | Tested; cut nothing on stadium audio |
| Wan 2.2 TI2V-5B | 5 s AI video cutaways | Apache | Not tested; about 8 GB GPU memory |
| Blender, Manim | 3D and labels | GPL (output is yours) / MIT | Planned for the 3D channel |

### 9.2 Rejected tools

- **Non-commercial:** SupoClip, F5-TTS, XTTS.
- **AGPL (would force us to publish our code):** Clips Kitty, NudeNet, Ultralytics YOLO, VideoDuplicateFinder, Video2X, OpenCaptions.
- **Other:** Chatterbox (retired Aug 2026, watermark), LTX-2.5 (needs 32 GB), RagikeSo93/live-autoclipper (likely malware).

### 9.3 Footage, images and data

| Source | Can we use it? | Tag |
| --- | --- | --- |
| Pexels, Pixabay | Yes, in monetised video | VERIFIED |
| Our own Minecraft recording | Yes, Minecraft allows monetised video of your own play | VERIFIED |
| Minecraft parkour recorded by others | No: licensing hole | VERIFIED risk |
| GTA footage | Non-commercial only | VERIFIED |
| Steep | OK muted | From research |
| YouTube Audio Library | Only Content-ID-safe music source | VERIFIED |
| NTSB, NOAA, USGS, Census, BLS | Public domain | VERIFIED |
| OpenSky, ADS-B Exchange | Need a commercial licence | VERIFIED |
| Google Earth Studio | No commercial licence | VERIFIED |
| ESA imagery | Editorial only by default | VERIFIED |

The Pixabay key is in .env; the Pexels key is paused.

## 10. Decisions log

Every standing decision Avles has made, newest first. These stand until he changes them.

| Date | Decision |
| --- | --- |
| 15 Dec | Ideas he sends are inputs, not orders: judge them, merge, replace or suggest a new account |
| 15 Dec | Answer questions from research already done; save findings to memory and full docs to the repo (docs/research/) and laptop C:\\clipper-army\\docs\\research\\ |
| 15 Dec | Research in saved chunks so work resumes after a usage limit without redoing it |
| 15 Dec | Every reel script uses his two-stage method (data pack, then final script) |
| 15 Dec | No war videos. Topics must work worldwide. One idea built out: 3D machines |
| 15 Dec | Said yes to all pending story changes; full posting access given at 12:54 IST |
| 15 Dec | Quality rules: no stubs or TODOs, never weaken tests, re-read CLAUDE.md before big edits |
| 10 Dec | Old process dropped; new setup, "anything goes", up to 10 accounts. Streamer commentary Reels rejected |
| 3 Dec | No code-drawn flat cartoon reels |
| 2 Dec | Clips transformed by default (own voice, edits). Don't press Instagram Review yet |
| 1 Dec | Retention-first testing; no reused variations of one clip |
| 30 Nov | Proper capital letters on all on-screen text; banned stock hooks; each hook template once per run |
| 30 Nov | Panel never needs a manual refresh |
| 30 Nov | Storage: do nothing until C:\\clipper-army passes 15-20 GB; cleanup plan is a draft only |
| 30 Nov | Two renders per moment (Instagram 20-30 s, YouTube 18-45 s, cap 59 s) |
| 29 Nov | Code follows Karpathy guidelines and Ponytail; backups go in backups\\ |
| 28 Nov | No phone or remote access apps; no paid services; keys only in .env |
| 28 Nov | Manual approval of every clip; nudity = skip; hard-R slur rejects a clip |
| 28 Nov | Mix 80% new / 20% old clips; never overwrite working code |
| 28 Nov | Audience = whoever pays (US and other high-paying markets preferred) |

## 11. Open items and next steps

The most urgent item is the mass-production risk: three similar story channels posting about 12 videos a day closely match YouTube's own example of spam. The rest is listed by who has to act.

### 11.1 Waiting on Avles

- [ ] Verdict on the three v3 samples (group chat, Plot Twist Daily, Peak Stream)
- [ ] Verdict on the 3D low-poly prototype (Gary's driveway)
- [ ] OK for the daily auto-post task on the laptop
- [ ] Click Enable for YouTube Analytics
- [ ] Fill in the OAuth Branding page, then set the app to "In production" (stops 7-day sign-in expiry)
- [ ] Decide whether to merge Plot Twist Daily and Peak Stream

### 11.2 For Claude to build or check

- [ ] 72-hour report on the new channels (around 18 Dec)
- [ ] 155-180 s single stories, title as line 1, punchline endings, about 250-270 wpm
- [ ] Replace other people's Minecraft parkour with Pexels/Pixabay or our own footage; rotate music and visuals
- [ ] Variation log per story; real About sections
- [ ] Long-form story sets (20-40 min) with chapters and Related video links on Shorts
- [ ] One 3D escalator sample for the machines channel
- [ ] Instagram: delete flagged reposts, post originals only, press Review after about 2 weeks
- [ ] Check YPP status around 20-25 Jan; accept new terms by 31 Jan 2027
- [ ] Instagram token renewal by 27 Jan 2027 (reminder 20 Jan)
- [ ] Set up AdSense and W-8BEN once YPP gets close

### 11.3 Not verified anywhere

- Whether an application filed before 1 Feb but reviewed after uses the old bar.
- How many seconds make an "engaged view".
- How YouTube links channels for enforcement (account, device or IP).
- The 10-uploads-a-day limit and whether phone verification raises it.
- Instagram's "significant percentage" original threshold and appeal timeline.
- RPM by story sub-niche (revenge vs AITA vs wedding).
- One-word vs 2-4-word captions; best words per minute for our audience.
- Indian tax classification of creator income (needs a CA).

## Sources

- [Clipping playbook](https://claude.ai/artifact/6aNE6LAHCxrQvQ3iNCZd14)
- [Story Shorts viral study and safety report](https://claude.ai/artifact/Qbzjy9gihAwAM1ZkYw4gMR)
- [Video-to-money map](https://claude.ai/artifact/QzvxGhxofCuNwdo3VamJPC)
- [Faceless channel ideas](https://claude.ai/artifact/Ei8ttbiAA7Z4545rFwC1zu)
- [YouTube spam policy](https://support.google.com/youtube/answer/2801973)
- [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392)
- [Instagram original content guidelines](https://creators.instagram.com/original-content-guidelines)
- Project files: audit/AUDIT-2026-11-29.md, briefs/, research/, lowpoly-prototype/
- Repo: [Selva461/Clipper-army](https://github.com/Selva461/Clipper-army) docs/research/
