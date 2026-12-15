# Long-form pays: mapping AI story channels to money

**Bottom line.** For an India-based creator with near-zero subscribers on 15 Dec 2026, the realistic money path is **one strong long-form story channel**, with Shorts and Reels used as free advertising for it. It is not three Shorts channels posting 12 videos a day. Three facts drive this. First, from **1 Feb 2027** a new channel needs **1,000 subscribers plus 8,000 public long-form watch hours in 365 days, or 20M Shorts views in 90 days** to join the YouTube Partner Program (YPP). That is about **38–263 long-form views a day** versus **about 222,000 Shorts views a day** [VERIFIED] ([YouTube Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en)). Second, long-form story videos earn roughly **$2–4 per 1,000 views** for US-heavy audiences [MODELLED], while Shorts earn **about $0.08–0.33** [UNVERIFIED] ([AIR Media-Tech](https://air.io/en/monetization/what-rpm-can-you-expect-from-shorts-in-2026); [ReelsBot](https://reelsbot.co/blog/what-shorts-pay-2026)). Third, and most dangerous: YouTube's own spam-policy example of banned "automated mass-production" describes our current pipeline almost word for word: same background music, repetitive AI imagery, an AI-written script read aloud [VERIFIED] ([YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)). The policy also covers "coordinated networks of channels", and a termination bars the owner from all other channels [VERIFIED] ([YouTube Help 2802168](https://support.google.com/youtube/answer/2802168)). Instagram pays an Indian creator almost nothing per view. Use it as a funnel, for brand-deal eligibility and for testing, and only after fixing two things: the missing AI label (Kokoro counts as a "realistic AI-generated voiceover") and the unoriginal-content flag. Applying before 1 Feb 2027 under the old 4,000-hour rule would be valuable, but for channels created 10–15 Dec it is very unlikely. Do not bend the strategy around it.

This report builds on the earlier published report on viral story Shorts ([artifact](https://claude.ai/artifact/Qbzjy9gihAwAM1ZkYw4gMR)). Its findings are summarised here, not repeated: one complete story of 155–180 s, 780–960 words at 260–335 wpm, the title spoken word for word as line 1, satisfying close-up backgrounds cut every 2–3 s (no Minecraft), one-word captions, scene-and-dialogue writing, a punchline ending, no "Part 1", 3–6 posts a day. Where new evidence disagrees with it (speech speed, posting volume, caption word count), this report says so.

---

## Table of contents

1. [How to read the tags](#1-how-to-read-the-tags)
2. [Long-form earns 10–35x more per view than Shorts](#2-long-form-earns-1035x-more-per-view-than-shorts)
3. [Which YPP route is realistic for us](#3-which-ypp-route-is-realistic-for-us)
4. [Mass-production rules are the single biggest threat](#4-mass-production-rules-are-the-single-biggest-threat)
5. [Niche and channel portfolio: split by audience, not by shade](#5-niche-and-channel-portfolio-split-by-audience-not-by-shade)
6. [Script: three loops, a callback ending, a variation log](#6-script-three-loops-a-callback-ending-a-variation-log)
7. [Voice: Kokoro af_heart near 250–270 wpm, labelled on Instagram](#7-voice-kokoro-af_heart-near-250270-wpm-labelled-on-instagram)
8. [Music, SFX and loudness: −14 LUFS, beds 18–24 dB under the voice](#8-music-sfx-and-loudness-14-lufs-beds-1824-db-under-the-voice)
9. [Captions and safe zones: keep text inside x 65–888, y 288–1248](#9-captions-and-safe-zones-keep-text-inside-x-65888-y-2881248)
10. [Backgrounds: other people's Minecraft clips are a licensing hole](#10-backgrounds-other-peoples-minecraft-clips-are-a-licensing-hole)
11. [Editing pace and length: avoid the 31–90 s dead zone](#11-editing-pace-and-length-avoid-the-3190-s-dead-zone)
12. [Export settings: one H.264 master, ready-to-use ffmpeg](#12-export-settings-one-h264-master-ready-to-use-ffmpeg)
13. [Thumbnails and covers: big words, one subject, readable at 168 px](#13-thumbnails-and-covers-big-words-one-subject-readable-at-168-px)
14. [Titles, descriptions, tags, hashtags and chapters](#14-titles-descriptions-tags-hashtags-and-chapters)
15. [Posting: API quotas, OAuth, frequency and US timing from India](#15-posting-api-quotas-oauth-frequency-and-us-timing-from-india)
16. [Algorithms and analytics: what to read every 72 hours](#16-algorithms-and-analytics-what-to-read-every-72-hours)
17. [Branding, playlists and community](#17-branding-playlists-and-community)
18. [Cross-posting: one clean master, posted natively](#18-cross-posting-one-clean-master-posted-natively)
19. [What Instagram is for us](#19-what-instagram-is-for-us)
20. [Asking viewers if they want Part 2](#20-asking-viewers-if-they-want-part-2)
21. [Policy and licensing quick reference](#21-policy-and-licensing-quick-reference)
22. [Getting paid from India: AdSense, PIN, W-8BEN, tax, GST](#22-getting-paid-from-india-adsense-pin-w-8ben-tax-gst)
23. [Other money streams, ranked by time to first dollar](#23-other-money-streams-ranked-by-time-to-first-dollar)
24. [Verifying the user's two dossiers](#24-verifying-the-users-two-dossiers)
25. [(a) Component-by-component checklist](#25-a-component-by-component-checklist)
26. [(b) Top 15 gaps ranked by money impact](#26-b-top-15-gaps-ranked-by-money-impact)
27. [Open questions / not verified](#27-open-questions--not-verified)
28. [Conclusion](#28-conclusion)

---

## 1. How to read the tags

Every factual claim carries one tag and a link.

| Tag | Meaning |
|---|---|
| **[VERIFIED]** | Official source: YouTube/Google Help or Blog, Instagram/Meta Help or developer docs, a statement from a platform executive, a government tax page, or an official licence page. |
| **[UNVERIFIED]** | Third-party source: creator data, vendor study, blog, press, or a secondary quote of an official page that we could not open. |
| **[MODELLED]** | Third-party analytics estimate (vidIQ, Social Blade, AIR Media-Tech, TubeMind and similar). "Earnings" there are estimates built from view counts, not real income. |
| **Inference** | Our own reasoning or arithmetic from tagged facts. Never presented as a platform rule. |

Dates matter here. Several big platform changes landed in 2025–2026: the view-count redefinition (Aug 2026), Shorts originality ranking (Oct 2026), the YPP changes from Feb 2027, the API private-lock reversal (Nov 2026) and Instagram's AI-label enforcement (Dec 2026). Older guides online are often out of date.

---

## 2. Long-form earns 10–35x more per view than Shorts

**Shorts revenue is pooled and small.** Shorts-feed ad revenue goes into a monthly pool per country. If a Short uses one licensed music track, half of its share goes to music licensing; with two tracks, two-thirds. With no music, it all goes to the pool. Creators keep **45%** of their allocation either way [VERIFIED] ([YouTube Help 12504220](https://support.google.com/youtube/answer/12504220?hl=en)). Views from non-original content, artificial views and non-advertiser-friendly content are excluded [VERIFIED] (same page). From 1 Feb 2027, a channel must hold **10M qualified Shorts views in the trailing 90 days** to get any Shorts pool money that month. The window is "the 90 days ending on the 15th of the preceding month" [VERIFIED] (same page).

**What a view is worth.** Third-party data puts US Shorts RPM at **$0.328** and Indian Shorts RPM at **$0.008** per 1,000 views, so a US view is worth about 40 Indian views. Most niches sit at a median of **$0.07–0.20** [UNVERIFIED] ([AIR Media-Tech, Nov 2026](https://air.io/en/monetization/what-rpm-can-you-expect-from-shorts-in-2026)). Creator-reported Shorts RPM has a median of **$0.081**. The same creators' long-form paid a median **35x more per view** (32 pairs) [UNVERIFIED] ([ReelsBot](https://reelsbot.co/blog/what-shorts-pay-2026)). Shorts RPM is about **3–14% of long-form RPM** in nearly every niche [MODELLED] ([AIR](https://air.io/en/air-data-findings/youTube-shorts-rpm-vs-long-form-how-much-do-shorts-earn-in-2026)).

**Long-form story RPM.** No platform publishes RPM by niche. The estimates for Reddit-style and story content cluster at **$2–4**, with outliers.

| Source | Niche | RPM (per 1,000 views) | Tag |
|---|---|---|---|
| AIR Media-Tech, 300 channels, "Entertainment" (incl. Reddit stories, horror) | Long-form | median **$2.43**; middle half $0.88–5.02 | [MODELLED] ([ReelsMakerAI citing AIR](https://reelsmakerai.com/blog/how-much-do-faceless-youtube-channels-make)) |
| TubeMind (data to 10 Dec 2026) | Reddit stories | $1.26–3.10 | [MODELLED] ([TubeMind](https://tubemind.io/advanced/niches/reddit-stories)) |
| Channel.farm, 28 monetised channels | Reddit stories | $2.40–4.97 | [MODELLED] ([Channel.farm](https://channel.farm/tools/niche-finder/reddit-stories)) |
| Channel.farm, 287 channels | Scary stories | $3.30–5.94 | [MODELLED] ([Channel.farm](https://channel.farm/tools/niche-finder/scary-stories)) |
| vidIQ revenue ÷ views: rSlash, Oz's Vault, Mark Narrations | Reddit narration | about $2.2, $2.0, $2.9 | [MODELLED] ([rSlash](https://vidiq.com/youtube-stats/channel/@rslash), [Oz's Vault](https://vidiq.com/youtube-stats/channel/@oz_/), [Mark Narrations](https://vidiq.com/youtube-stats/channel/@marknarrations)) |
| @PhedEU 50-niche chart | Reddit stories | $7.34 (risk score 8.9/10) | [UNVERIFIED] ([Fyre Interactive](https://fyreinteractive.co/blog/faceless-youtube-niches-2026/)) |
| OutlierKit, quoted | "Reddit-style revenge" | about $12.80 | [UNVERIFIED] ([EditLogic](https://editlogic.io/reddit-story-videos-youtube-faceless)) |

Real Studio screenshots from six faceless creators show long-form at $0.22, $1.86, $1.90 and $6.18, and Shorts at $0.08 and $0.11 per 1,000 [UNVERIFIED] ([makeviral.ai](https://www.makeviral.ai/blog/how-much-do-faceless-youtube-channels-make)). **Plan at $2–4 long-form and $0.08–0.33 Shorts.** Treat $7+ as an outlier. The niches that report it are also the ones flagged as highest risk for inauthentic-content reviews.

**Mid-rolls need 8 minutes.** Ads in the middle of a video are only possible on monetised videos **8 minutes or longer** [VERIFIED] ([YouTube Help 6175006](https://support.google.com/youtube/answer/6175006?hl=en)). Using manual plus automatic slots gave "an average 5% increase in revenue" in YouTube's tests. Slots at natural pauses are more likely to serve an ad [VERIFIED] ([YouTube Blog, Mar 2025](https://blog.youtube/creator-and-artist-stories/mid-roll-ads-updates-explained)).

**Shorts dilute the blended number.** On the same channels, Entertainment RPM was **$4.58 in months without Shorts and $1.84 in months with Shorts** [MODELLED] ([VidPuff citing AIR](https://vidpuff.com/blog/youtube-shorts-vs-long-form)). That is dilution by cheap views, not a penalty on long-form. YouTube says "Shorts performance doesn't negatively impact long form video recommendations" [UNVERIFIED secondary quote of Help] ([ShortShort](https://www.shortshort.io/learn/do-youtube-shorts-help-long-videos)).

**Where the viewer lives sets the pay, not where we live.** Earnings follow viewer country. Google withholds US tax only on US-viewer earnings, which shows revenue is tracked by viewer location [VERIFIED] ([YouTube Help 10391362](https://support.google.com/youtube/answer/10391362?hl=en)). The channel country setting decides YPP eligibility [VERIFIED] ([YouTube Help 2976814](https://support.google.com/youtube/answer/2976814?hl=en)). Keep it set to **India**: setting it to the US would misstate residence and would not raise RPM (inference).

**A reality check on outcomes.** One estimate says **74% of faceless channels earn under $300 a month** and the top 3.1% take about 71% of revenue. Its own author calls it "illustrative", so treat it as weak [UNVERIFIED] ([reelsmakerai](https://reelsmakerai.com/we-analyzed-10000-faceless-youtube-channels)). Every success story we found was published by a tool vendor or a channel marketplace. That is survivorship bias. No neutral month-by-month dataset exists.

---

## 3. Which YPP route is realistic for us

### 3.1 The rules, with exact numbers

| Rule | Until 31 Jan 2027 | From 1 Feb 2027 | Tag |
|---|---|---|---|
| Ads tier (new applicants) | 1,000 subs + **4,000** public long-form hours / 12 months, or **10M** Shorts views / 90 days | 1,000 subs + **8,000** qualified hours / 365 days, or **20M** qualified Shorts views / 90 days | [VERIFIED] ([Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en); [YouTube Blog 10 Aug 2026](https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn/)) |
| Shorts earning floor (all partners) | none | **10M** qualified Shorts views / 90 days, or no Shorts pool revenue that month. Long-form keeps earning. | [VERIFIED] ([Team YouTube post](https://support.google.com/youtube/blog/451804019/updates-to-the-youtube-partner-program-new-earning-opportunities-and-changes-to-eligibility?hl=en)) |
| Fan-funding tier | 500 subs + 3 uploads/90 d + 3,000 h / 12 mo or 3M Shorts / 90 d | **unchanged** | [VERIFIED] ([Help 13429240](https://support.google.com/youtube/answer/13429240?hl=en); [Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en)) |
| Activity rule | Old rule: monetisation may be turned off after 6 months with no uploads | "Active" if **any** of: 1,000 qualified hours / 365 d, **or** 1M qualified Shorts views / 90 d, **or** 2 long-form videos **or** 5 Shorts uploaded every 90 d. Below that, a 90-day window to recover via hours or views. | [VERIFIED] ([Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en)); old rule [UNVERIFIED] ([SEJ](https://www.searchenginejournal.com/youtube-updates-partner-program-terms-shorts-payout-rules/585331)) |
| Terms deadline | — | Existing partners must accept new terms by **31 Jan 2027** or stop earning on 1 Feb | [VERIFIED] ([Help 72851](https://support.google.com/youtube/answer/72851?hl=en)) |
| Review time | "typically about 1 month" | same | [VERIFIED] ([Help 72851](https://support.google.com/youtube/answer/72851?hl=en)) |

**What counts as "qualified"** [VERIFIED] ([YouTube Blog: qualified views](https://blog.youtube/news-and-events/youtube-monetization-qualified-watch-hours-shorts-views/)):
- Watch hours come only from **public long-form videos** (including podcasts) and archived livestreams. **Shorts watch time never counts.** Private, unlisted and deleted videos do not count.
- Shorts views must be **public, engaged views**: "the viewer stayed to watch past the initial seconds, and does not include any loops". YouTube gives no number of seconds. Any "3 seconds" figure you see is not from YouTube [UNVERIFIED] ([NoobClaw](https://noobclaw.com/blog/what-counts-as-qualified-shorts-view-2026)).
- **Never delete or unlist old uploads before applying.** That removes their hours and views (inference from the definition).

### 3.2 Daily math for the long-form route (8,000 hours in 365 days)

8,000 hours = 480,000 minutes a year = **about 1,315 watch-minutes a day**. Retention benchmarks: average percentage viewed (APV) is **25% for 15–60-minute videos** and **19% for videos over an hour**. The top quarter of videos reaches 32% and 29% [MODELLED] ([AIR retention benchmark, 13,784 videos](https://my.air.io/tools/youtube-retention-benchmark)).

| Video type | APV used | Minutes watched per view | Views/day to hit 8,000 h in 12 months | Views/day in 6 months | Views/day for old 4,000 h rule in 12 months |
|---|---|---|---|---|---|
| 20-min story set | 25% | 5.0 | **263** | 526 | 132 |
| 30-min story set | 25% | 7.5 | **175** | 351 | 88 |
| 45-min compilation | 25% | 11.25 | **117** | 234 | 58 |
| 3-hour "to fall asleep to" compilation | 19% | about 34 | **38** | 77 | 19 |

(Inference: arithmetic from the thresholds and benchmarks.) A 3-hour video gives about **4.5x the watch hours per view** of a 30-minute one. This is why channels like iReddit for Sleeping (writes its own stories, 3-hour compilations chaptered "Story 1–8") and Redditor exist. Redditor's two biggest outliers are sleep compilations: 1.3M and 967K views [VERIFIED channel page] ([iReddit for Sleeping](https://www.youtube.com/@iRedditforSleeping-u1m)); [MODELLED] ([vidIQ Redditor](https://vidiq.com/youtube-stats/channel/@redditor)). **Warning:** the floor is low. A small channel posting 1–4-hour sleep compilations ("Reddit Storytime for Sleep", 66 subs, 91 videos) gets **5–143 views per video** [VERIFIED channel page] ([YouTube](https://www.youtube.com/@RedditStorytimeforSleep)). Long compilations are not magic. They multiply hours only once people click.

**What the long-form route earns once you are in.** The 30-min row is only about 64,000 views a year: about **$130–260** of ads at $2–4 RPM (inference). The money comes from scaling past the bar: **1M long-form views a month ≈ $2,000–4,000 a month** at the same RPMs (inference).

### 3.3 Daily math for the Shorts route (20M in 90 days)

- **20M / 90 days = 222,222 qualified Shorts views every day for 90 days.**
- Then **10M / 90 days = 111,111 a day**, forever, just to keep Shorts money flowing.
- 20M Shorts views pay about **$1,600** at the $0.081 median, or about **$6,600** at the US $0.328 rate, per 90 days (inference from [ReelsBot](https://reelsbot.co/blog/what-shorts-pay-2026) and [AIR](https://air.io/en/monetization/what-rpm-can-you-expect-from-shorts-in-2026)).
- The Shorts route needs roughly **850–5,800 times more daily views** than the long-form route (inference).

The Shorts route only fits channels that already pull hundreds of millions of views, such as His Story: 7.76M subs, 775M views in Nov 2026, with an implied RPM of about $0.10 [MODELLED] ([vidIQ](https://vidiq.com/youtube-stats/channel/@HisYTStory/)). That channel uses custom animation, not gameplay footage.

### 3.4 Applying before 1 Feb 2027: worth a lot, but is it realistic?

**Why it is worth a lot.** A channel accepted under the old bar never faces the doubled bar. It still needs the 10M/90-day Shorts floor for Shorts money, but long-form ads flow regardless [VERIFIED] ([YouTube Blog](https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn/)).

**The numbers from today (15 Dec 2026).** There are **48 days** until 31 Jan 2027.
- **Old long-form route:** 4,000 h = 240,000 min ÷ 48 days = **5,000 watch-minutes a day**. That is about **1,000 views/day** on 20-min videos, **667/day** on 30-min, or **146/day** on 3-hour compilations, starting immediately. You also need **1,000 subscribers**.
- **Old Shorts route:** 10M engaged Shorts views in what is effectively 48 days = **about 208,000 a day**, plus 1,000 subs.
- **Subscribers:** at **0.5–3 subs per 1,000 Shorts views** [UNVERIFIED] ([OverseerOS](https://www.overseeros.com/blog/youtube-subscriber-conversion-rate); [ICG](https://ichelonconsulting.com/reports/youtube-shorts-vs-long-form-healthcare-india-study-2026)), 1,000 subs needs **about 330,000 to 2M Shorts views**. At 10–30 per 1,000 on long-form, it needs about 33,000–100,000 long-form views. (Inference.)

**The unknown.** YouTube has not said whether an application still **in review** on 1 Feb is judged on the old bar [UNVERIFIED] ([CreatorWarden](https://creatorwarden.com/guide/ypp-terms-2027)). Review takes "about 1 month" [VERIFIED] ([Help 72851](https://support.google.com/youtube/answer/72851?hl=en)).

**Verdict (inference).** For channels created 10–15 Dec with near-zero subs, **hitting either old bar by 31 Jan is very unlikely**. Do the cheap moves that help both the old and new bars. Publish public long-form now (hours count for 365 days, so nothing is wasted). Put 2–3-hour compilations of our own stories up early. Check Studio around **20–25 Jan**: if one channel is unexpectedly near 1,000 subs + 4,000 h, apply that day. Do not burn quality or policy safety to chase this date.

### 3.5 Recommendation: posting mix

(Inference, built on the evidence above and in sections 4, 11 and 16.)

| Format | Cadence (main channel) | Spec | Job |
|---|---|---|---|
| Long-form story set | **3–5 a week** | 20–40 min, 3–6 **new** stories each, new linking narration ("Verdict" host between stories), chapters per story, mid-rolls at story breaks | The money engine. Watch hours. |
| Sleep compilation | **1 a week** at first, then test | 2–3 h of our own catalogue, fresh intro/outro and connective narration, calmer visuals | Watch-hour multiplier (about 4.5x per view) |
| Shorts | **1–3 a day**, each unique | 155–180 s complete story (per earlier report), **Related video** link to the long-form that contains that story or its sequel | Discovery and topic testing |
| Reels (Instagram) | Same Shorts master, AI label on | ≤180 s | Funnel, brand eligibility, Trial Reels tests |

This mix lands near AIR's correlational sweet spot of **25–40% Shorts by upload count**. Performance reportedly drops above 55%, and in entertainment long-only channels had higher median subs [MODELLED] ([AIR, 18,000 channels](https://air.io/en/audience-growth/do-youtube-shorts-help-your-long-form-videos-grow-data-from-18000-channels)). It also matches successful channels: Oz's Vault grew from about 0.6M to 5.75M views a month on 29 long uploads in 28 days, and Mark Narrations posts twice-daily ~26-min episodes [MODELLED] ([vidIQ Oz's Vault](https://vidiq.com/youtube-stats/channel/@oz_/); [vidIQ Mark Narrations](https://vidiq.com/youtube-stats/channel/@marknarrations)).

**The Shorts-to-long-form bridge.** YouTube calls the Shorts **Related video** link "the most effective tool" for moving Shorts viewers to long-form. It warns that "Shorts-Only viewers… may never naturally click on a 10-minute video", and advises a CTA in the last 5 seconds with the long video paying off the promise in its first 5–10 seconds [VERIFIED] ([YouTube Blog, 14 Jul 2026](https://blog.youtube/creator-and-artist-stories/youtube-related-videos-traffic-guide)). Links in Shorts descriptions are not clickable [VERIFIED] ([Help 14075157](https://support.google.com/youtube/answer/14075157?hl=en)). Expect a small flow. One analyst says the link sends "a few hundred viewers per 100,000 Short views" [UNVERIFIED] ([OutlierKit](https://outlierkit.com/resources/youtube-shorts-to-long-form)). Another claims conversion rose from 0.04% to 0.5% with the link plus a spoken CTA [UNVERIFIED] ([AIR](https://air.io/en/audience-growth/do-youtube-shorts-help-your-long-form-videos-grow-data-from-18000-channels)). So the main value of Shorts is **testing which stories hit**, then building long-form around the winners.

**Reusing our own Shorts inside long-form is allowed.** "You won't be penalized for using your content in a video clip or Short" [VERIFIED] ([Help 15824265](https://support.google.com/youtube/answer/15824265?hl=en)). The reused-content policy is about other people's material. But a 20-minute stack of templated Shorts can still fail the "generic or repetitive" test. Add a layer that joins them: host commentary, a theme and new narration [UNVERIFIED] ([Umbrella Creators](https://umbrellacreators.com/blog/how-to-edit-faceless-shorts-into-long-form)).

---

## 4. Mass-production rules are the single biggest threat

### 4.1 What the rules say

**Spam Policy, item 6** [VERIFIED] ([YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)): "**Automated or synthetic mass-production:** Using automated tools or AI to churn out high volumes of similar content with minimal changes… we don't allow use of these tools to flood our platform with repetitive content. This includes coordinated mass-production… **Example:** Channels that use the exact same background music and repetitive AI generated imagery across many videos, with each video reading out an AI-generated script."

- The policy covers "unlisted and private content… thumbnails, and **coordinated networks of channels**".
- Consequence: "we may suspend your monetization or **terminate your channel or account**".
- Strikes: a first violation usually brings a warning, which can expire after 90 days with policy training. **3 strikes in 90 days** can end the channel [VERIFIED] (same page).

**Termination spreads** [VERIFIED] ([Help 2802168](https://support.google.com/youtube/answer/2802168)): "If your YouTube channel is terminated, you are prohibited from using, possessing, or creating any other YouTube channels… This applies to all of your existing channels." Termination can follow "a single case of severe abuse (such as… spam…)". One creator reports all their channels were demonetised after the main channel was flagged for inauthentic content [UNVERIFIED] ([r/aitubers](https://www.reddit.com/r/aitubers/comments/1q65n5b/channel_suspended_from_ypp_for_inauthentic/nyee6n0?sort=new)).

**YPP "inauthentic content"** [VERIFIED] ([Channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en)):
- Renamed from "repetitious" on 15 Jul 2025. Content must "Not be mass-produced, generic, repetitive, or manipulative".
- Reviewers look at the **main theme, most-viewed videos, newest videos, biggest share of watch time, metadata (titles, thumbnails, descriptions) and the About section**.
- TeamYouTube's example of mass-produced content: "**A channel that uploads narrated stories with only superficial differences between them**". It also says "Channels that use AI in their content remain eligible to monetize" [VERIFIED] ([TeamYouTube, Jul 2025](https://support.google.com/youtube/blog/356734251/response-to-creator-questions-july-2025?hl=en)).

**The July 2026 clarification** created three buckets: Generic/Repetitive, Unsatisfying/Off-putting, and AI personas on sensitive topics [VERIFIED paraphrase of the live page] ([Help 1311392](https://support.google.com/youtube/answer/1311392?hl=en)). Allowed: a shared intro/outro, and recurring characters "as long as each video has a distinct storyline". YouTube's wording as quoted in the press names "videos where characters are put in the same situation over and over again with the same outcome", "templated storylines", and content that "relies heavily on emotionally manipulative formulas" [UNVERIFIED] ([Tubefilter, 13 Jul 2026](https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/); [TechCrunch, 20 Jul 2026](https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/)). YouTube VP Matt Halprin: "Any YouTube channel that has too much of any of these three types of content will not be able to monetize" [UNVERIFIED] (TechCrunch, same).

**Shorts ranking since 1 Oct 2026** favours original content. YouTube warns against "minor technical edits or template-based changes" [VERIFIED] ([TeamYouTube post](https://support.google.com/youtube/blog/470890423?hl=en)).

**Real cases.** An AI storytelling channel (one scrolling-text video a day, ElevenLabs voice) was suspended with "over $13k usd" withheld. A human-voiced Reddit narration channel with 30–40% commentary was also demonetised in April 2026 [UNVERIFIED] ([r/aitubers](https://www.reddit.com/r/aitubers/comments/1q65n5b/channel_suspended_from_ypp_for_inauthentic/nyee6n0?sort=new); [r/YouTubeCreators](https://www.reddit.com/r/YouTubeCreators/comments/1sriqq7/im_the_latest_to_join_the_demonetization_train?sort=new)). In January 2026, 16 large AI "slop" channels with 4.7B views between them disappeared [UNVERIFIED] ([MilX](https://milx.app/en/trends/youtube-monetization-requirements-for-2026)).

### 4.2 How our setup maps onto this

Today: 3 YouTube channels on one Google account, one laptop app, the same Kokoro voice, the same caption style, the same type of gameplay background, about 12 uploads a day in total, and 110 videos queued. (Inference) That is close to the textbook example. Running many channels is not itself a problem: "You can manage up to 100 channels from one Google Account" [VERIFIED] ([Help 3046356](https://support.google.com/youtube/answer/3046356?co=GENIE.Platform%3DDesktop&hl=en)). And one AdSense account may pay several channels [VERIFIED] ([Help 9914702](https://support.google.com/youtube/answer/9914702)). Sameness is the problem, not the number.

### 4.3 Fixes that map to the official wording

(Inference, each tied to the rule text above.)
1. **Give each channel a distinct main theme and format**, or merge them. YouTube's own advice: if the same viewers would watch both, keep one channel [UNVERIFIED summary of YouTube Creator Insider] ([OutlierKit](https://outlierkit.com/resources/youtube-second-channel-or-same-channel)). Everyday drama and revenge/loophole stories probably share one audience.
2. **Cut volume.** Fewer, more varied videos look safer and probably earn more per video (see section 15).
3. **Keep a variation log** per story: setting, relationship, twist type, outcome, who wins. No same-situation-same-outcome runs.
4. **Rotate visuals and music** per video. The spam example names "exact same background music" and "repetitive AI generated imagery".
5. **Add a creator's perspective.** The proposed "Verdict" host persona fits: a consistent voice that comments and judges. An AI persona must not present as a human expert on health, legal, financial or political topics [VERIFIED paraphrase] ([Help 1311392](https://support.google.com/youtube/answer/1311392?hl=en)).
6. **Make the most-viewed and newest videos the least templated**, since reviewers look there first.
7. **Write a real About section** and honest, varied metadata.
8. **Never upload the same video to two of our channels.** That is duplicate content across a network.

---

## 5. Niche and channel portfolio: split by audience, not by shade

**Sub-niches and ad safety.** No source ranks revenge, AITA, wedding or inheritance stories against each other by RPM. Only the umbrella "Reddit stories" niche has numbers (section 2). The difference between sub-niches is ad risk:

| Rule (Advertiser-friendly guidelines) | Effect | Tag |
|---|---|---|
| Strong profanity in the first 7 s of the video | Full ads allowed since 29 Jul 2025 | [VERIFIED] ([TeamYouTube](https://support.google.com/youtube/thread/361565353/update-to-our-advertiser-friendly-guidelines-for-profanity-in-videos?hl=en)) |
| Moderate profanity ("shit", "asshole") used often in the video | Full ads | [VERIFIED] ([Help 6162278](https://support.google.com/youtube/answer/6162278)) |
| Moderate profanity in title/thumbnail | Limited ads | [VERIFIED] (same) |
| F-word in title/thumbnail; slurs anywhere | No ads | [VERIFIED] (same) |
| Profanity in most sentences | Limited ads | [VERIFIED] (same) |
| Bleeped or starred words | Count as "obscured": can earn full ads | [VERIFIED] (same) |
| Dramatised violence "in the course of a larger narrative" | Can earn | [VERIFIED] (same) |
| Graphic game violence in thumbnail or first 7 s | No ads. Seconds 8–15 allowed since Sep 2026. | [VERIFIED] ([Help 9725604](https://support.google.com/youtube/answer/9725604?hl=en)) |
| Highly sexualised title, thumbnail or theme (incl. AI visuals) | Not suitable | [VERIFIED] ([Help 6162278](https://support.google.com/youtube/answer/6162278)) |
| Young-appearing subjects in distress with gore | No ads (Mar 2026) | [VERIFIED] ([Help 9725604](https://support.google.com/youtube/answer/9725604?hl=en)) |

(Inference) The **lowest-risk** story themes are AITA, entitled people, workplace, wedding, inheritance, malicious compliance and loopholes. The **highest-risk** are revenge that dwells on injury, cheating stories drifting into sexual detail, horror with gore, and true crime involving children. Keep titles and thumbnails clean.

**Validate demand with the outlier ratio**, not keyword volume. "reddit stories" gets only about 15K Google searches a month [MODELLED] ([TubeMind](https://tubemind.io/advanced/niches/reddit-stories)). This is a recommendation-driven niche.
- Method: filter YouTube search to "This week" or "This month". For each top result, divide its views by the channel's average over its last 10–20 uploads. **3x is worth a look, 10x+ is a trend** [UNVERIFIED] ([1of10](https://1of10.com/blog/trending-on-youtube)).
- Base rate: **9.96%** of 912,069 videos hit 5x their channel's typical views, and **5.35%** hit 10x [MODELLED] ([TubeMind outlier study](https://tubemind.io/blog/youtube-outlier-rate-by-niche)).
- In Reddit stories, **14 channels under 10K subs had a 5x+ video in the last 30 days**, but the **top 10 channels hold 87% of views** [MODELLED] ([TubeMind](https://tubemind.io/advanced/niches/reddit-stories)).
- Commit to a sub-niche only if you see at least 3 small-channel outliers a month (inference). The free vidIQ extension shows an Outlier Score on every video [VERIFIED vendor help] ([vidIQ Help](https://support.vidiq.com/en/articles/13928456-features-credits-by-plan)).

**Portfolio rule.** Operators advise against launching channel N+1 until channel N is in YPP and earning about $1,000 a month [UNVERIFIED] ([BecomeViral](https://becomeviral.com/blog/faceless-youtube-portfolio-multiple-channels)). For us (inference): merge Plot Twist Daily and Peak Stream into one drama/revenge channel. Give ChatClipIt a genuinely different format, such as the animated group-chat drama (see section 19 for its risks). Or pause it. A horror or true-crime channel is a different audience and could justify a split later.

**Title patterns seen in winners** [MODELLED] ([TubeMind](https://tubemind.io/advanced/niches/reddit-stories)): "her baby" (8.3x average), "off wedding" (3.3x), "mom told" (2.5x). Successful channels also use subreddit-category prefixes ("r/OhNoConsequences…") and "N Hours of Reddit Stories To Fall Asleep To". **Caution:** "r/…" prefixes imply a real Reddit post. Our stories are original fiction, so use "Reddit-style" framing instead (section 21).

---

## 6. Script: three loops, a callback ending, a variation log

The earlier report's format still stands: one complete story, the title as line 1, scene-and-dialogue writing, a punchline ending. New detail:

- **Three loops** [UNVERIFIED] ([PicsArt retention guide](https://tessl.io/registry/skills/github/PicsArt/gen-ai-skills/retention-hooks)): a hook in the first 2 s; an intensifier (raised stakes) before about 15 s; a **re-hook** (a new question, not the hook again) at 35–60% of the runtime. For a 160–180 s Short that means stakes by about word 70 and a re-hook around words 300–500, for example "and that's when I found the second receipt" (inference).
- **Speak immediately.** In Shorts that spoke, the median first word came at **0.1 s**, and 76% spoke within 0.5 s [UNVERIFIED vendor data] ([ViralMint](https://viralmint.net/blog/viral-hooks-data-study)). The same study found hook *templates* (a question, "you", a number) equally common in hits and flops. The story idea matters more than the opening formula.
- **Endings.** Story Shorts "loop poorly because the viewer already knows the ending" [UNVERIFIED] ([Prepublish](https://prepublish.ai/guides/youtube-shorts-retention)). The best ending for a complete story is a **callback**: an early detail returns with new meaning [UNVERIFIED] ([AutoAIShorts](https://www.autoaishorts.com/blog/shorts-ending-techniques)). An open question ("Was she wrong?") is a legitimate ending and comment prompt. But our current "ends on a question" should be a callback or punchline first, with the question at most as a final beat (inference). Note that vidIQ found **titles** ending in a question performed at 0.82x. That is about titles, not endings [UNVERIFIED] ([vidIQ title study](https://vidiq.com/research/youtube-title-formulas-study/)).
- **Long-form.** The first 30 s is a median 6% of runtime but loses **33% of all viewers** [UNVERIFIED small dataset] ([VidCC](https://vidcc.com/research/first-30-seconds-decide-retention)). Re-engage around minute 3 and minute 6, put the strongest story just past halfway, and never signal the end [UNVERIFIED] ([Virlo, citing MrBeast memo](https://virlo.ai/blog/short-form-video-script-frameworks)).
- **No rage farming.** Conflict is fine. Engineered fury risks the "emotionally manipulative" bucket [UNVERIFIED interpretation] ([VClip](https://www.getvclip.com/faceless-channel-ideas/reddit-stories)).
- **Story #30 at 146 words is far too short** for the 155–180 s format (780–960 words). At our current ~181 wpm it runs about 48 s, which sits in the weakest length band (section 11) (inference).
- **Cliffhanger series.** Our 4-part cliffhanger series conflict with the earlier report's "no Part 1" finding. They also risk Meta's clickbait rule against "withholding crucial information" [VERIFIED] ([Meta engagement bait](https://www.facebook.com/business/help/259911614709806)). Keep every episode a satisfying unit with its own payoff. Use series only where the next part already exists, and link them (sections 17 and 20).

No credible data exists on dialogue ratio or reading level for story scripts. Treat those as things to A/B test.

---

## 7. Voice: Kokoro af_heart near 250–270 wpm, labelled on Instagram

**Voice choice** [UNVERIFIED independent measurements; grades from the official VOICES.md] ([InkSlop](https://inkslop.com/blog/every-kokoro-voice); [Gronkagent](https://gronkagent.com/guides/kokoro-tts-voices)):

| Voice | Official grade | wpm at speed 1.0 | Note |
|---|---|---|---|
| af_heart | **A** | 198 | Best overall; pauses at sentence ends |
| af_bella | A− | 189 | |
| bf_emma | B− | 214 | Best British |
| am_michael | C+ | 185 | Best US male, but artifacts at speed |
| am_fenrir / am_puck | C+ | 204 / 210 | |
| am_adam | F+ | — | Lowest of 28; avoid |

**Speed is a real conflict with the earlier report.** An Uppsala thesis tested Kokoro (af_heart and am_michael). Naturalness stayed just above 3.5/5 until speech passed **6 syllables per second**, then dropped sharply toward 2. Artifacts appeared sooner in the male voice [VERIFIED academic study] ([Uppsala DiVA 2025](https://uu.diva-portal.org/smash/get/diva2:1979649/FULLTEXT01)). English averages about 1.4–1.5 syllables a word, so 6 syll/s ≈ **240–260 wpm**. The earlier report's 260–335 wpm needs Kokoro speed ≈1.31–1.69 on af_heart, at or past the quality cliff (inference). Our current 1.1x with pauses gives about 181 wpm, which is slower than both.

**Recommendation (inference):** af_heart at **speed ≈1.25–1.35 (≈250–270 wpm)**. A/B test it against one faster version, watching "Stayed to watch" and APV. For a male narrator, test am_michael or am_puck at a lower multiplier. Voice choice changes length more than the speed knob does: the same line ran 3.05–4.88 s across voices at speed 1.0 [UNVERIFIED] ([Gronkagent](https://gronkagent.com/guides/kokoro-tts-voices)). Speeding up afterwards with ffmpeg `atempo` might keep quality better than the model multiplier (untested inference).

**Pronunciation and pauses** [VERIFIED official repo] ([misaki GitHub](https://github.com/hexgrad/misaki); [kokoro issue #42](https://github.com/hexgrad/kokoro/issues/42)):
- Inline fix: `[Kokoro](/kˈOkəɹO/)`. Or override the lexicon: `pipeline.g2p.lexicon.golds['word'] = '...'`.
- Install **espeak-ng**, or unknown words get spelled out letter by letter.
- Chunk at about 100–250 tokens at sentence boundaries. Pad 1–2-word lines with context.
- Put a hard sentence break before the twist line so the voice does not run through the beat (inference).
- Kokoro returns **word timestamps**, which is what drives word-by-word captions [UNVERIFIED] ([Gronkagent](https://gronkagent.com/guides/kokoro-tts-voices)).

**Licence.** Kokoro-82M is **Apache-2.0**. The authors say it has "been deployed in numerous projects and commercial APIs. We welcome the deployment of the model in real use cases." It was trained on permissive or non-copyrighted audio [VERIFIED] ([hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)). VOICES.md sets no separate voice terms [VERIFIED] ([VOICES.md](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)).

**Audience attitude.** In an Adobe survey of 850 people, 77% trust human voices most and about 3 in 4 think AI voice should be disclosed [UNVERIFIED vendor survey] ([Adobe](https://www.adobe.com/express/learn/blog/ai-audio-consumer-trust)). Human news voice-overs were rated more credible than AI clones (3.64 vs 3.28) [UNVERIFIED thesis] ([Tilburg](http://arno.uvt.nl/show.cgi?fid=178379)). Quality matters more than AI vs human: 92% found a high-quality AI voice professional [UNVERIFIED vendor study] ([TechSmith](https://www.techsmith.com/blog/ai-voices-avatars-in-training-videos)). The human-voiced horror channel Dr. NoSleep brands itself "no AI stories or voices", which shows AI voice can be a market weakness [MODELLED/channel page] ([vidIQ](https://vidiq.com/youtube-stats/channel/@drnosleep)).

**AI disclosure.**

| Platform | Rule | What we do | Tag |
|---|---|---|---|
| YouTube | Disclose *realistic* AI: a real person saying something they didn't, altered real events, a realistic scene that never happened, AI music central to the video. **Not** required for AI-assisted scripts, captions, thumbnails, gameplay footage, or cloning your own voice. TTS is not named. Disclosure "won't limit a video's audience or impact its eligibility to earn money." API field: `status.containsSyntheticMedia`. | Optional for TTS fiction over gameplay or stock. Ticking it costs nothing. **Mandatory** if we add photorealistic AI people or scenes. | [VERIFIED] ([Help 14328491](https://support.google.com/youtube/answer/14328491); [videos resource](https://developers.google.com/youtube/v3/docs/videos)) |
| YouTube (May 2026) | Auto-detection of photorealistic AI; overlay label on Shorts, below the player on long-form; "will not impact… recommendations or… monetization" | — | [VERIFIED] ([YouTube Blog](http://blog.youtube/news-and-events/improving-ai-labels-viewers-creators)) |
| Instagram | "**A reel narrated with a realistic AI-generated voiceover**" requires the label. Since **2 Dec 2026**, unlabeled realistic AI content that is detected loses recommendations; repeat offenders can lose them account-wide. "AI content labels are neutral… Instagram does not penalize content on the basis of an AI label." API: `is_ai_generated=true` on the media container (since 22 Jun 2026). | **Label every Kokoro reel.** | [VERIFIED] ([Instagram Help 761121959519495](https://help.instagram.com/761121959519495/); [Instagram Creators, 2 Dec 2026](https://creators.instagram.com/blog/evolving-our-approach-to-labeling-ai-generated-content?locale=en_US); [Meta changelog](https://developers.facebook.com/documentation/instagram-platform/changelog?filter=September+28%2C+2026)) |
| India (IT Rules 2026) | Large platforms must make users declare "synthetically generated information" and label it. SGI means content that appears real and depicts a person or event as real. | Answer platform AI declarations truthfully. TTS fiction is arguably not SGI. | [VERIFIED] ([MeitY IT Rules](https://www.meity.gov.in/static/uploads/2026/04/93820275c4f00a64fd82884731b6dec4.pdf); [MeitY FAQ](https://www.meity.gov.in/static/uploads/2026/02/49d4c4b42fc2d3dce00e0fdcf7ed1389.pdf)) |

Do **not** turn on Instagram's separate "AI-generated profile" label unless the account features a recurring AI *person* [VERIFIED] ([Meta Transparency Center](https://transparency.meta.com/enforcement/taking-action/transparency-for-ai-generated-media)).

## 8. Music, SFX and loudness: −14 LUFS, beds 18–24 dB under the voice

**Shorts over 1 minute with any active Content ID claim are blocked worldwide and cannot be monetised** [VERIFIED] ([Help 15424877](https://support.google.com/youtube/answer/15424877?co=GENIE.Platform%3DAndroid&hl=en)). This matters a lot for 155–180 s Shorts. One risky track, or gameplay with game music, can make the whole Short unplayable. YouTube also warns: "Music that's safe to use in a Short that's less than 60 seconds may not be safe to use in a longer video" [VERIFIED] ([Help 15577610](https://support.google.com/youtube/answer/15577610)).

| Music source | Safe? | Rules | Tag |
|---|---|---|---|
| **YouTube Audio Library** | Safest on YouTube | "copyright-safe… won't be claimed… through the Content ID system"; monetisable; Creative Commons tracks need credit in the description, so filter for "Attribution not required" | [VERIFIED] ([Help 3376882](https://support.google.com/youtube/answer/3376882?hl=en-GB)) |
| Pixabay music | Licensed, but may get claimed | "some contributors… register their tracks with Content ID… automated claims even when the track is used legally" | [VERIFIED] ([Pixabay FAQ](https://pixabay.com/service/faq/)) |
| NCS | Free for creators, credit needed | Credit in long-form descriptions; tag @nocopyrightsounds #ncs on Shorts/Reels; AI videos allowed; "can't promise a video will never be claimed" | [VERIFIED] ([NCS usage policy](https://ncs.io/usage-policy); [NCS Terms](https://ncs.io/usage-policy/terms)) |
| Instagram licensed library | Personal, non-commercial; some Business accounts have none | Use a **Creator** account, or Meta Sound Collection (14,000+ royalty-free, commercial use on Meta) | [VERIFIED] ([Instagram Help 402084904469945](https://help.instagram.com/402084904469945)) |
| In-game audio (GTA, Steep) | Risky | GTA radio is licensed music; Ubisoft advises turning off licensed in-game music because "it may result in a copyright strike" | [VERIFIED] ([Ubisoft Help](https://www.ubisoft.com/en-us/help/connectivity-and-performance/article/posting-copyrighted-ubisoft-material/000062649)) |

**Should Shorts use music at all?** Licensed music-partner tracks shrink the pool, but the creator's own 45% share is the same with or without music [VERIFIED] ([Help 12504220](https://support.google.com/youtube/answer/12504220?hl=en)). Audio Library tracks are not music-partner tracks (inference from the Audio Library page). So a quiet Audio Library bed is fine. **Rotate tracks per video**: the spam example names "exact same background music" (section 4).

**Bed level.** Measured narrated documentary channels sit at about **24 dB and 31 dB** under the narration (LUFS), with short SFX hits about 10 dB under the voice [UNVERIFIED] ([Umbrella Creators](https://umbrellacreators.com/blog/background-music-volume-under-voiceover)). Starting ranges: **18–24 dB under** for general narration, 15–20 dB for emotional stories with sparse music [UNVERIFIED] ([OverseerOS](https://www.overseeros.com/blog/background-music-volume-under-voiceover)). With ducking: 15–20 dB under while speaking, 6–10 dB under in pauses [UNVERIFIED] ([StoryCut](https://www.storycut.com/blog/how-loud-should-background-music-be)). SFX: whooshes on cuts at about −10 dB relative to the voice; use risers before the twist sparingly (inference).

**Loudness target.** YouTube turns uploads louder than about **−14 LUFS** down and **does not raise quiet ones**. Files measured at −24 LUFS played about 6 dB quieter than others. YouTube publishes no number [UNVERIFIED measurement] ([Umbrella Creators](https://umbrellacreators.com/blog/how-to-normalize-audio-for-youtube); [Production Advice](https://productionadvice.co.uk/youtube-loudness/)). Instagram publishes no target either; it is described as adaptive, roughly −14, with −1 dBTP advised [UNVERIFIED] ([Fora Soft](https://www.forasoft.com/learn/audio-for-video/articles-audio/lufs-targets-per-platform-2026)).

### Loudness block (ready to use)

Target: **−14 LUFS integrated, −1 dBTP true peak, LRA 11, 48 kHz.** Windows cmd syntax (`NUL`, `^`). [UNVERIFIED method] ([dev.to loudnorm guide](https://dev.to/javidjamae/ffmpeg-loudnorm-filter-ebu-r128-loudness-normalization-guide-15d4)); values are our inference.

```bat
:: 0) Optional: duck the music bed under the voice, then mix (bed starts about 20 dB down)
ffmpeg -i voice.wav -i music.wav -filter_complex ^
 "[1:a]volume=-20dB[bed];[bed][0:a]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[ducked];[0:a][ducked]amix=inputs=2:duration=first:normalize=0[mix]" ^
 -map "[mix]" -ar 48000 mix.wav

:: 1) Pass 1 - measure (read input_i, input_tp, input_lra, input_thresh, target_offset from the JSON)
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null NUL

:: 2) Pass 2 - apply in linear mode, then resample back to 48 kHz (loudnorm upsamples internally)
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1:LRA=11:measured_I=<input_i>:measured_TP=<input_tp>:measured_LRA=<input_lra>:measured_thresh=<input_thresh>:offset=<target_offset>:linear=true,aresample=48000 -c:a pcm_s16le mix_norm.wav

:: 3) Check the final MP4
ffmpeg -i out_vertical.mp4 -af ebur128=peak=true -f null NUL
```

Notes:
- Two passes without `linear=true` defeats the purpose.
- If the input is very quiet, loudnorm cannot reach −14 in linear mode without breaking the peak limit, and falls back to dynamic mode. Fix it by pre-gaining or compressing the voice first.
- Aim for narration peaks around −6 to −3 dBFS before normalisation.

---

## 9. Captions and safe zones: keep text inside x 65–888, y 288–1248

**Style** [UNVERIFIED vendor data and guides]:
- About 80% of 13.5M clips use captions, and 78.6% use animated ones [UNVERIFIED vendor primary data] ([OpusClip](https://www.opus.pro/research/best-caption-strategy-short-form)).
- **Montserrat** appears in 61% of about 2M short videos. Size the main line at **7–9% of frame height (≈130–170 px on 1920)**, white with a black stroke ([Sycamore](https://www.sycamore.to/blog/best-fonts-for-captions-on-shorts-reels-and-tiktok)).
- Stroke about **10–15% of letter height** plus a soft shadow; one font per video ([Caption Plug](https://www.captionplug.com/blog/best-fonts-for-video-captions)).
- Accent colour on about **10–15% of words**, with 4.5:1 contrast ([Highstyle](https://www.highstyle.ai/insights/how-to-caption-short-form-videos)).
- Use **SIL OFL fonts** (Montserrat, Anton, Bebas Neue, Archivo Black, Poppins). Komika Axis and The Bold Font are "free for personal use" only (inference from licence labels).

**One word vs 2–4 words is unresolved.** The earlier report found one-word captions in winners. Vendors argue that 2–4 words feel less choppy ([EditBuddy](https://editbuddy.app/blog/best-caption-styles-youtube-shorts-2026)) [UNVERIFIED]. No A/B data exists either way. Keep one-word (our current setup) and test 2–3 words on a batch.

**Captions do not make content original.** Instagram lists "Subtitle transcripts in the same language as the audio" as an **immaterial** edit [VERIFIED] ([Instagram Original Content Guidelines](https://creators.instagram.com/original-content-guidelines?_fb_noscript=1)). Originality has to come from the story, narration and edit.

**Safe zones on 1080×1920** (official numbers exist only for ads):

| Platform | Keep clear | Safe box | Tag |
|---|---|---|---|
| YouTube Shorts (Google vertical ads overlay) | top 288, bottom 672, left 48, right 192 px | x 48–887, y 288–1247 | [VERIFIED, measured from official asset] ([Koldflux](https://koldflux.com/tools/youtube-shorts/safe-zone)) |
| Instagram Reels (Meta Ads Guide) | top 14% (269), bottom 35% (672), sides 6% (65) | x 65–1015, y 269–1248 | [VERIFIED, Meta spec quoted] ([AdCheckLab](https://adchecklab.com/articles/instagram-reels-safe-zone-template)) |
| **Both combined** | top 288, bottom 672, left 65, right 192 | **x 65–888, y 288–1248** | [VERIFIED derived] ([Mellow](https://www.mellow.world/hub/tools/reels-safe-zone)) |

(Inference) Place word captions with their centre at **y ≈ 1000–1150**. Place the hook text at **y ≈ 300–500**. A progress bar, if used, fits only in a thin band at y ≈ 290–300. No data exists on whether progress bars help.

**ASS caption style for ffmpeg** (inference from the numbers above; PlayResX=1080, PlayResY=1920; bottom-centre alignment, so MarginV=770 puts the baseline at y≈1150; yellow accent #FFE000 is `&H0000E0FF` in ASS BGR):

```
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,Montserrat Black,160,&H00FFFFFF,&H0000E0FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,12,3,2,65,192,770,1
```
Burn in with `-vf "subtitles=words.ass:fontsdir=fonts"` inside the master encode (section 12).

---

## 10. Backgrounds: other people's Minecraft clips are a licensing hole

| Source | Can we monetise it? | Key wording | Tag |
|---|---|---|---|
| **Minecraft recorded by us** | Yes, with enough of our own content (narration counts) | "You can add your own audio commentary to footage of your gameplay. You can't just include your logo, web address, or overlays on top of our **or someone else's** gameplay" | [VERIFIED] ([Minecraft Usage Guidelines](https://www.minecraft.net/en-us/usage-guidelines)) |
| **Minecraft parkour recorded by others** (our current setup) | **No clean right** | Mojang's permission covers *you* playing; the person who recorded the clip owns that recording and can claim it. A "no copyright" label is only the uploader's statement and does not change reused-content rules. | [UNVERIFIED analysis] ([AutoAIShorts](https://www.autoaishorts.com/blog/minecraft-parkour-background-legal); [MakeViral](https://www.makeviral.ai/tools/minecraft-parkour-video-generator)) |
| GTA (Rockstar/Take-Two) | **Outside their tolerance** | "'Non-commercial' means that you don't make money through the game footage you post… Take-Two… reserves the right to have its copyrighted material taken down at any time" | [VERIFIED] ([Rockstar policy](https://support.rockstargames.com/articles/7bNaeoMFTV0iUDGhStTXvz/rockstar-games-video-policy)) |
| **Steep** (Ubisoft; our current setup) | Yes, but not a perfect fit | "You are free to monetize your videos via the YouTube partner program"; but "non-dynamic in-game footage is not in keeping with the spirit"; "keep your videos focused on our games". Mute licensed music. | [VERIFIED] ([Ubisoft Video Policy](https://www.ubisoft.com/legal/documents/VideoPolicy)) |
| Pexels | Yes, no attribution | Must not show identifiable people "in a bad light"; must not imply endorsement; no use as a trademark or business name | [VERIFIED] ([Pexels License](https://www.pexels.com/license/)) |
| Pixabay | Yes, no attribution | No "misleading or deceptive" use; no immoral use of recognisable people; no commercial use of visible trademarks | [VERIFIED] ([Pixabay License](https://pixabay.com/service/license-summary/)) |

More rules that apply:
- YouTube: monetising game content needs commercial rights from the publisher's licence [VERIFIED] ([Help 2490020](https://support.google.com/youtube/answer/2490020?hl=en-See)).
- The reused-content FAQ flags "Compilations or clips edited together with little or no narrative (examples include… gameplay)" [VERIFIED] ([TeamYouTube FAQ](https://support.google.com/youtube/community-guide/271248162?hl=en&msgid=318224601)).
- Content ID itself excludes gameplay as non-exclusive [VERIFIED] ([Help 1311402](https://support.google.com/youtube/answer/1311402?hl=en)). Claims on gameplay clips are less likely to come through Content ID, but manual takedowns are still possible (inference).

**The "bad light" trap (inference).** A drama story about a cheater, abuser or thief must not show an identifiable stock person while the narration accuses them. That breaks Pexels and Pixabay terms. For character moments, use faceless b-roll, hands, objects and places.

**Recommendation (inference).** Replace other people's parkour clips first. Record our own Minecraft runs: F1 hides the HUD; mute the game. Or use Pexels/Pixabay close-ups, matching the earlier report's "satisfying close-ups cut every 2–3 s". Keep Steep with the game audio muted as a secondary source. Never use GTA. **Rotate backgrounds per video**: the July 2026 "generic or repetitive" wording covers templated visuals. Instagram's originality test also treats bare footage you did not film as the weak link (section 19).

---

## 11. Editing pace and length: avoid the 31–90 s dead zone

**Length limits** [VERIFIED]:
- **Shorts:** up to **3 min** for square or vertical uploads (since 15 Oct 2024). Classification is automatic, and there is no "isShort" API flag ([Help 15424877](https://support.google.com/youtube/answer/15424877?hl=en)).
- **Reels:** can run up to 20 min, but "Reels over 3 minutes won't be recommended to new audiences" ([About Instagram](https://about.instagram.com/features/reels); [Creators FAQ](https://creators.instagram.com/faq)). The API accepts 3 s to 15 min ([IG User Media](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)).
- **Mid-rolls:** 8 min+ ([Help 6175006](https://support.google.com/youtube/answer/6175006?hl=en)).

**Shorts length data** (vendor studies; they disagree):

| Study | Finding | Tag |
|---|---|---|
| Returbe, 48,804 Shorts | Median views: ≤10 s 29.7K; 31–45 s 10.4K; 46–60 s 6.1K; **61–90 s 4.5K**; **91–180 s 6.9K** with a 15.1% 3x-outlier rate (vs 10.7% at 61–90 s) | [UNVERIFIED vendor data] ([Returbe](https://returbe.com/blog/how-long-should-a-youtube-short-be)) |
| Virlo, 10,827 Shorts | vs similar Shorts: <15 s 1.08x; 90 s–3 min 1.04x; 30–60 s 0.96x; 60–90 s 0.95x | [UNVERIFIED vendor data] ([Virlo](https://virlo.ai/data/how-long-should-a-youtube-short-be)) |
| OverseerOS, 16,537 Shorts | 121–180 s second-highest median; within-channel results inconclusive | [UNVERIFIED vendor data] ([OverseerOS](https://www.overseeros.com/blog/best-youtube-shorts-length)) |
| quso, 108,138 Shorts | Shorter is always better (conflicts with the others) | [UNVERIFIED vendor data] ([quso](https://quso.ai/research/youtube-shorts-length)) |
| Buffer, 2.7M Reels | Reach vs own baseline: **90–179 s +7.4%**; 30–59 s +2.7%; **180 s+ −49.3%** | [UNVERIFIED] ([Buffer](https://buffer.com/resources/instagram-reels-length/)) |

**Verdict (inference).** For stories, keep **155–180 s** (earlier report), which fits the 91–180 s rebound. **Our 48–90 s Shorts sit in the weakest band.** Never exceed 3:00 on Reels.

**Long-form lengths in the niche:**
- Winning Reddit-story videos run about **36 min** [MODELLED] ([TubeMind](https://tubemind.io/advanced/niches/reddit-stories)); typical **24–42 min** [MODELLED] ([NoodleTomato](https://www.noodletomato.com/niches/entertainment-pop-culture/reddit-stories-narrated)).
- Channel medians: rSpace 16:39, Updoot 23:57, rSteven 31:20 [MODELLED] ([vidIQ](https://vidiq.com/youtube-stats/channel/@rspaceyt/videos/)).
- Sleep compilations run 3–6 h [UNVERIFIED] ([Umbrella Creators](https://umbrellacreators.com/blog/how-to-edit-reddit-story-videos)).
- Our current **4–10 min "full stories" are below the 8-min mid-roll line** when under 8 min, and far below where the niche wins (inference).

**Pace.** Creator consensus is a new "beat" (cut, zoom, text pop or SFX) every **2–3 s** on Shorts. That matches the earlier report but has no platform data behind it [UNVERIFIED] ([Prepublish](https://prepublish.ai/guides/youtube-shorts-retention)). Long-form, and sleep compilations especially, should run calmer: continuous footage, fewer SFX (inference). A face on screen made no difference to Shorts views (0.99x vs 1.01x, n≈10K) [UNVERIFIED vendor data] ([Virlo](https://virlo.ai/data/youtube-shorts-algorithm)).

---

## 12. Export settings: one H.264 master, ready-to-use ffmpeg

**Official specs:**

| Item | YouTube | Instagram Reels (API) | Tag |
|---|---|---|---|
| Container | MP4, moov at front (faststart), no edit lists | MOV/MP4, moov at front, no edit lists | [VERIFIED] ([YouTube 1722171](https://support.google.com/youtube/answer/1722171); [IG User Media](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)) |
| Video codec | H.264 High, progressive, CABAC, **2 B-frames**, **closed GOP = half the frame rate**, 4:2:0 | H.264 or HEVC, progressive, closed GOP, 4:2:0 | [VERIFIED] (same) |
| Frame rate | Upload at native rate (24–60) | 23–60 fps | [VERIFIED] (same) |
| Bitrate | 1080p30: 8 Mbps; 1440p30: 16 Mbps; 4K30: 35–45 Mbps (VBR, no cap needed) | VBR, **25 Mbps max** | [VERIFIED] (same) |
| Size/length | — | **300 MB max**, 3 s–15 min | [VERIFIED] (same) |
| Colour | BT.709 primaries, transfer, matrix | — | [VERIFIED] (same) |
| Audio | AAC-LC, 48 kHz, stereo 384 kbps (mono 128) | AAC, 48 kHz max, **128 kbps** | [VERIFIED] (same) |
| 4K benefit | "Videos uploaded in 4K consistently achieve higher watchtime on TVs" | — | [VERIFIED] ([Help 16597617](https://support.google.com/youtube/answer/16597617?hl=en)) |

(Inference) Use **1080×1920 at 30 fps** for Shorts and Reels: AI-story visuals are stills, pans and gameplay, so 60 fps doubles the bitrate for no gain. Upscaling long-form to **2560×1440** for YouTube is cheap insurance. The belief that 1440p+ uploads get a better VP9/AV1 encode is community testing, not a Google statement [UNVERIFIED] ([ProVideo Coalition](https://www.provideocoalition.com/uploading-to-youtube-is-4k-worth-it/)). A 3-minute Short at about 12 Mbps is about 270 MB, which is under Instagram's 300 MB cap.

### ffmpeg settings block (ready to use, Windows cmd)

Recipes are [UNVERIFIED] practical settings built on the [VERIFIED] specs above.

```bat
:: A) MASTER for Shorts + Reels: 1080x1920, 30 fps, H.264 High, closed GOP 15, BT.709, faststart
::    (burns in ASS word captions; uses the loudness-normalised mix from section 8)
ffmpeg -i edit.mp4 -i mix_norm.wav -map 0:v -map 1:a ^
 -vf "scale=1080:1920:out_color_matrix=bt709:flags=lanczos,subtitles=words.ass:fontsdir=fonts,format=yuv420p" -r 30 ^
 -c:v libx264 -profile:v high -level 4.2 -preset slow -crf 18 -maxrate 20M -bufsize 40M ^
 -g 15 -keyint_min 15 -sc_threshold 0 -bf 2 -flags +cgop ^
 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv ^
 -c:a aac -b:a 128k -ar 48000 -ac 2 ^
 -movflags +faststart -shortest out_vertical.mp4

:: B) LONG-FORM for YouTube: upscaled to 2560x1440, 30 fps
ffmpeg -i long_edit.mp4 -i long_mix_norm.wav -map 0:v -map 1:a ^
 -vf "scale=2560:1440:out_color_matrix=bt709:flags=lanczos,format=yuv420p" -r 30 ^
 -c:v libx264 -profile:v high -level 5.1 -preset slow -crf 17 -maxrate 24M -bufsize 48M ^
 -g 15 -keyint_min 15 -sc_threshold 0 -bf 2 -flags +cgop ^
 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv ^
 -c:a aac -b:a 384k -ar 48000 -ac 2 -movflags +faststart -shortest out_long.mp4

:: C) Faster on an NVIDIA laptop (replace the libx264 line)
:: -c:v h264_nvenc -preset p6 -rc vbr -cq 19 -b:v 12M -maxrate 20M -bufsize 40M -profile:v high -g 15 -bf 2

:: D) Verify the file
ffprobe -v error -show_entries stream=codec_name,profile,pix_fmt,color_space,r_frame_rate,bit_rate -of default=nw=1 out_vertical.mp4

:: E) Cover frame for a Reel (or pass thumb_offset=2500 in the API)
ffmpeg -ss 2.5 -i out_vertical.mp4 -frames:v 1 -q:v 2 cover.jpg
```

Notes:
- Audio at **128k** satisfies Instagram's documented spec and is fine for a voice track on YouTube. Use 384k on long-form if music matters.
- Reels longer than about 3 min need a lower bitrate cap (about 10 Mbps) to stay under 300 MB.
- `-flags +cgop` gives a closed GOP. `-sc_threshold 0` keeps keyframes regular.
- Instagram error **2207026** ("video format is not supported") usually means a non-compliant file: wrong codec or audio, too high a bitrate, or moov at the end [VERIFIED error list] ([IG error codes](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/error-codes)); [UNVERIFIED cause] ([Make community](https://community.make.com/t/instagram-reels-error-media-upload-has-failed-with-error-code-2207026/27213)).
- Do not add YouTube, TikTok or CapCut watermarks. Instagram shows watermarked reels less (section 18).

---

## 13. Thumbnails and covers: big words, one subject, readable at 168 px

**Official specs** [VERIFIED] ([Help 72431](https://support.google.com/youtube/answer/72431)):
- Long-form: **3840×2160** recommended (16:9), minimum 640 px wide, JPG/PNG, up to **50 MB**.
- Shorts: **2160×3840** (9:16), minimum 640 px tall.
- **Custom thumbnails need a verified account.** There is a daily upload limit, and repeat violations can remove the privilege for 30 days.
- Vertical videos with 16:9 custom thumbnails get an auto 4:5 thumbnail on Home.
- API: `thumbnails.set` costs **50 quota units**. For a Short, call it only after `processingDetails.processingStatus = succeeded` [VERIFIED] ([thumbnails.set](https://developers.google.com/youtube/v3/docs/thumbnails/set)).
- "90% of the best-performing videos have custom thumbnails" [VERIFIED] ([Help 12340300](https://support.google.com/youtube/answer/12340300?co=GENIE.Platform%3DDesktop&hl=en)).

**Thumbnail policy** [VERIFIED] ([Help 9229980](https://support.google.com/youtube/answer/9229980?hl=en)) bans:
- sexual imagery and nudity
- "Violent imagery that intends to shock or disgust"
- blood or gore
- vulgar language
- "**A thumbnail that misleads viewers** to think they're about to view something that's not in the video"

**What the data says:**

| Finding | Source | Tag |
|---|---|---|
| Colour and contrast barely matter: a big jump in colourfulness +1.2%, in contrast +1.9% (1.5M videos) | [Hitfactor Labs](https://docs.hitfactorapp.com/labs/2026-thumbnail-color-contrast) | [UNVERIFIED] |
| Breakout vs flop thumbnails had near-identical brightness, contrast and saturation; text averaged about 7 words; 62% ALL CAPS; only 6% repeated the title | [Eden, 507,478 videos](https://eden.so/blog/what-makes-a-good-youtube-thumbnail/) | [UNVERIFIED] |
| Face or high contrast in **89%** of 500 breakouts; median text **5 words**; 28% had no text | [vidIQ](https://vidiq.com/research/youtube-thumbnail-study/) | [UNVERIFIED] |
| Big words + big face won 85/100 head-to-heads; 6+ words won only 54/100; 2+ faces 47/100 | [CollabPals](https://www.collabpals.com/research/youtube-thumbnail-tests) | [UNVERIFIED, preference votes] |
| Legibility at 168×94 was the biggest weakness on 38% of 4,921 thumbnails | [ThumbnailPeak](https://thumbnailpeak.com/blog/what-makes-a-good-youtube-thumbnail) | [UNVERIFIED] |
| Phone thumbnails are about 393×221; smallest 160×90 and 100×56; duration badge 20 px tall bottom-right; keep the bottom-right 350×200 (on 1280×720) clear | [ThumbnailPeak sizes](https://thumbnailpeak.com/blog/how-big-is-a-youtube-thumbnail); [safe zone](https://thumbnailpeak.com/blog/youtube-thumbnail-safe-zone) | [UNVERIFIED] |
| Text must be ≥52 px tall on 1280×720 (≈79 px at 1080p, ≈157 px at 4K) to read on a phone; dark-mode background #0f0f0f | [Umbrella Creators](https://umbrellacreators.com/tools/youtube-thumbnail-readability-checker) | [UNVERIFIED] |
| Faceless story patterns: a recurring illustrated character with one emotion, an object plus a question, before/after, a lone figure from behind; red circles are stale | [Thumbeast](https://thumbeast.com/ideas/faceless-channel-youtube-thumbnail-ideas); [ThumbAPI](https://thumbapi.dev/blog/faceless-thumbnail-strategy-2026) | [UNVERIFIED] |
| Thumbnail and title as "two halves of a question" (thumbnail "3 AM"; title "The Neighbour Who Only Knocked at Night") | [TaleFrame](https://taleframeai.com/blog/thumbnails-and-titles-for-faceless-story-channels.html) | [UNVERIFIED] |

**Pipeline spec (inference).**
- Render at 1920×1080 or 3840×2160 JPG.
- One heavy free font (Bebas Neue, Anton, Montserrat Black, Oswald Bold; Impact is not freely redistributable).
- **2–4 words**, cap height ≥7% of canvas height, a 6–10 px dark stroke.
- One lit subject (an illustrated character with a clear emotion, or a story object) on a darker field.
- Keep the bottom-right ≈27%×28% clear.
- Auto-check by downscaling to 168×94 and 160×90, plus a greyscale copy.
- **Vary the design per episode**, not a template with one word swapped: thumbnails are covered by the spam policy too.

**Test & Compare** (free, long-form only) tests up to 3 titles and/or thumbnails. It picks the winner by **watch time share, not CTR**, takes up to 2 weeks, works on desktop Studio only, and needs advanced features [VERIFIED] ([Help 16391400](https://support.google.com/youtube/answer/16391400?hl=en)). Upload variants at ≥1280×720 or they are downscaled. Run it on every long-form upload.

**Shorts thumbnails** matter mainly on the channel Shorts tab, search and shelves, because most Shorts viewing is the full-screen swipe feed. Custom upload expanded to all creators in late 2026 [UNVERIFIED] ([Social Media Today](https://www.socialmediatoday.com/news/youtube-enables-custom-shorts-thumbnails/)). Shorts cannot be A/B tested [VERIFIED] ([Help 16391400](https://support.google.com/youtube/answer/16391400?hl=en)).

**Instagram Reel covers.** API cover: JPEG ≤8 MB, sRGB, 9:16; `cover_url` overrides `thumb_offset` [VERIFIED] ([IG User Media](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)). The profile grid moved to tall tiles in Jan 2025 [VERIFIED] ([Mosseri](https://www.instagram.com/p/DFBmKBBy24A)), measured at **3:4** (centre 1080×1440 of 1080×1920) [UNVERIFIED] ([Mark Studios](https://www.markstudios.com/tools/instagram-reel-cover-template)). Feed shares use the middle 1:1 [VERIFIED] (IG User Media). (Inference) Put title text and the subject inside the **centre 1080×1080 (y 420–1500)** so it survives every crop. Covers help profile visitors binge; no source measures a reach effect.

---

## 14. Titles, descriptions, tags, hashtags and chapters

**Titles.**
- Hard limit **100 characters** [VERIFIED] ([YouTube Data API / Help 57404](https://developers.google.com/youtube/v3/docs/videos)).
- YouTube says viewers "may only see part of your title" [VERIFIED] ([Help 12340300](https://support.google.com/youtube/answer/12340300?co=GENIE.Platform%3DDesktop&hl=en)).
- Measured visibility: about 70–89 characters on phone feeds, 35–72 in the Up next sidebar, all 100 in desktop search, about 40 on Shorts shelves [UNVERIFIED] ([Zebracat](https://www.zebracat.ai/calculator/youtube-title-checker); [Livecounts](https://livecounts.nl/youtube-title-length-checker/); [VidTraffic](https://vidtraffic.com/blog/youtube-title-character-limit)).
- (Inference) Keep the hook in the **first 40 characters** and the full title **≤70**. Avoid ALL CAPS, which truncates sooner.

**Title frames that work** [UNVERIFIED] ([vidIQ, 4M+ videos](https://vidiq.com/research/youtube-title-formulas-study/)): "caught on camera" over 4x baseline; "Turning X into Y" over 3x; duration frames ("X days/years") about 1.5x; specific superlatives over 1.5x; **question-ending titles 0.82x**; "I was wrong" under 0.5x. AI-generated titles are fine if they follow these frames. On Shorts, the earlier report's rule stands: **the title is spoken word for word as line 1, and the on-screen hook text matches it**. Our current "hook text ≠ title" breaks that.

**Descriptions and tags.**
- Tags "play a minimal role"; they mainly help with misspellings [VERIFIED] ([Help 146402](https://support.google.com/youtube/answer/146402)).
- Up to **3 hashtags** show above the title; **more than 60 hashtags means YouTube ignores all of them** [VERIFIED] ([Help 6390658](https://support.google.com/youtube/answer/6390658?hl=en)).
- Misleading metadata now sits under "Malicious clickbait" in the Spam Policy [VERIFIED] ([Spam Policy](https://support.google.com/youtube/answer/2801973)).
- (Inference) Write a 2–3 sentence keyword summary, chapters, 2–3 relevant hashtags, a link to the series playlist, and a one-line fiction note (section 21). `#shorts` is optional, since classification is automatic.

**Chapters** [VERIFIED] ([Help 9884579](https://support.google.com/youtube/answer/9884579?hl=en)): first timestamp 00:00, at least 3 timestamps, each ≥10 s. Use one chapter per story ("Story 1: …").

**Instagram captions.**
- Up to **5 hashtags** per post since Dec 2025 [VERIFIED via Instagram statement] ([Social Media Today](https://www.socialmediatoday.com/news/instagram-implements-new-limits-on-hashtag-use/808309/)).
- Mosseri: hashtags label a post but don't raise reach [UNVERIFIED] ([Virev](https://virev.ai/blog/instagram-algorithm)).
- Public professional-account reels can be indexed by Google (account 18+, setting on) [VERIFIED] ([Instagram Help 147542625391305](https://help.instagram.com/147542625391305)).
- Search ranks accounts on username and profile name [UNVERIFIED quote of Meta Transparency Center] ([Creobee](https://www.creobee.com/blog/instagram-bio-optimization)).
- (Inference) Put a genre keyword in the name field, e.g. "ChatClipIt | Drama Stories" (about 30 characters), and keywords in the first caption line.

**Recommended API insert body (YouTube)** [VERIFIED fields] ([videos resource](https://developers.google.com/youtube/v3/docs/videos)):
- `snippet.categoryId` "24" (Entertainment); `defaultLanguage` and `defaultAudioLanguage` "en".
- `status.privacyStatus` "private" with `publishAt` (ISO 8601 UTC) for scheduling. `publishAt` only works while private and never published.
- `selfDeclaredMadeForKids` false; `license` "youtube".
- `containsSyntheticMedia` true when anything is photorealistic AI.
- Use resumable upload.

**Captions file.** `captions.insert` costs **400 units** and needs a timed file (auto-sync is deprecated) [VERIFIED] ([captions.insert](https://developers.google.com/youtube/v3/docs/captions/insert)). Our pipeline already has word timings, so an accurate SRT is nearly free. Per upload: insert (1, own bucket) + thumbnail 50 + captions 400 + update 50 ≈ 500 units, so about 20 fully dressed uploads a day on the default 10,000 (inference). No official source says uploaded captions raise reach.

---

## 15. Posting: API quotas, OAuth, frequency and US timing from India

**YouTube Data API** [VERIFIED] ([Quota and audits](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits); [Revision history](https://developers.google.com/youtube/data/revision_history)):
- `videos.insert` has its **own bucket of 100 calls a day** per project. Everything else shares 10,000 units a day. Quota resets at midnight Pacific.
- Since **2 Nov 2026**, uploads from unverified API projects are **no longer locked to private**.
- Unaudited projects can schedule with `publishAt` [VERIFIED Google staff] ([Issue 572863050](https://issuetracker.google.com/issues/572863050)).
- 12 uploads a day across 3 channels is far below the API limit. The "~10/day" limit we hit before is a channel-level limit, not the API (see Open questions).

**OAuth in "Testing" mode = refresh tokens that expire in 7 days** [VERIFIED] ([Google OAuth 2.0](https://developers.google.com/identity/protocols/oauth2)). Testing allows at most 100 test users. A personal-use app (under 100 users) does not need verification. Switching to **"In production"** shows an "unverified app" screen but removes the 7-day expiry [VERIFIED] ([App states](https://developers.google.com/identity/protocols/oauth2/production-readiness/overview); [When verification is not needed](https://support.google.com/cloud/answer/13464323?hl=en&ref_topic=13460882)). (Inference) Switch to In production. Otherwise the pipeline silently stops every week.

**Instagram API** [VERIFIED] ([Content Publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing)):
- 100 API posts per rolling 24 h (the docs also say 50 elsewhere). Containers expire after 24 h.
- Poll `status_code` until FINISHED, then `media_publish`.
- Resumable upload of a local file needs Facebook Login for Business. Otherwise the file must sit at a public URL.
- `share_to_feed=true` puts the reel on the grid.
- `audio_name` can be set (renamed once). Name the original audio after the series.

**Frequency: what the evidence says.**
- YouTube's Shorts lead says there is no unlock at "five video or 10 short threshold per day" [VERIFIED] ([Creator Insider via OutlierKit](https://outlierkit.com/resources/youtube-shorts-algorithm)).
- View growth "is not correlated with time between uploads"; one weak video doesn't hurt the channel [VERIFIED] ([Help 141805](https://support.google.com/youtube/answer/141805)).
- Deleting and re-uploading a Short carries "a risk there that that gets seen as spam in our systems" [VERIFIED] (Creator Insider, same source).
- Metricool (799,718 videos): per-Short performance peaked at **2–4 Shorts a week**; channels posting 35+ a month fell back to the no-Shorts level. Long-form peaked at 2–4 a week and fell above 7 [UNVERIFIED, correlational] ([Metricool PDF](https://metricool.com/wp-content/uploads/youtube-study-2026-EN.pdf); [Tubefilter](https://www.tubefilter.com/2026/08/03/youtube-shorts-long-form-study-metricool)).
- vidIQ (10.2M channels): 12+ posts a month grew views fastest, with no decline at higher frequency [UNVERIFIED] ([Umbrella Creators summary](https://umbrellacreators.com/answers/how-often-should-i-upload-to-youtube-2026)).
- Volume does buy outlier chances: 86.5% of new Shorts channels hit 1,000 views on at least one of their first 10 uploads [UNVERIFIED vendor data] ([vidIQ](https://vidiq.com/research/youtube-first-10-videos-study)).
- Instagram: "the more you post the more people you'll reach", but quality first; posting "nine things in a day" frustrates followers [VERIFIED Mosseri] ([Mosseri reel](https://www.instagram.com/reel/DFDVhsivBGa/); [Luan Wise transcript](https://www.luanwise.co.uk/mosseri-ask-me-anything-instagram-updates-march2025)).

**Verdict (inference, and a change from the earlier report's 3–6 a day).** Volume is not penalised by ranking itself. But 4 a day per channel × 3 near-identical channels is exactly the "high volumes of similar content" pattern. Move to **1–3 unique Shorts a day on the main channel, plus 3–5 long-form a week** (section 3.5). Never delete under-performers. Schedulers and APIs do not hurt reach on either platform [VERIFIED] (Mosseri: "I schedule posts all the time", [ZoomSphere](https://www.zoomsphere.com/blog/instagram-algorithm-2026-what-actually-gets-reach); no official source penalises API uploads).

**Timing.** YouTube: "Publish time is not known to impact a video's long-term performance" [VERIFIED] ([Help 141805](https://support.google.com/youtube/answer/141805)). Timing helps only the early test audience. Studies disagree:
- YoTrends (27,344 Shorts): best 10 PM–11 AM ET, worst 1–6 PM ET, effect "a few points" [UNVERIFIED] ([YoTrends](https://yotrends.ai/en/best-time-to-post-youtube-shorts/)).
- Buffer: Shorts peak 6–11 PM local; long-form best Sunday 10 AM [UNVERIFIED] ([Buffer](https://buffer.com/resources/best-time-to-post-on-youtube)).
- Instagram: Reels 8 PM–midnight beat the account's typical reel 52.9% of the time [UNVERIFIED] ([Sociality](https://sociality.io/blog/best-time-to-post-on-instagram)).
- Best vs worst 3-hour slot on Instagram differs only about 7% [UNVERIFIED] ([Virev](https://virev.ai/blog/instagram-algorithm)).

**US time in India (IST)** (inference; arithmetic). US winter (early Nov to early Mar): IST = ET + 10:30. US summer: IST = ET + 9:30.

| US Eastern time | IST in winter (now) | IST in summer |
|---|---|---|
| 8 AM ET (US morning) | 6:30 PM | 5:30 PM |
| 11 AM ET | 9:30 PM | 8:30 PM |
| 6 PM ET (Reels evening start) | 4:30 AM next day | 3:30 AM |
| 10 PM ET (YoTrends peak) | 8:30 AM next day | 7:30 AM |
| Weak window 1–6 PM ET | 11:30 PM–4:30 AM | 10:30 PM–3:30 AM |
| YouTube quota reset (midnight PT) | 1:30 PM | 12:30 PM |

A good default (inference): schedule Shorts for 6:30 PM–9:30 PM IST (US morning) and 4:30–8:30 AM IST (US evening and night) using `publishAt`. Spread uploads 2–4 hours apart. Upload long-form private first so HD renditions finish before it goes public.

---

## 16. Algorithms and analytics: what to read every 72 hours

**How each surface ranks:**

| Surface | Main signals | Tag |
|---|---|---|
| YouTube Shorts | Seed-audience test: "find a set of people that may enjoy your video and depending on how that goes, it may get a lot more traffic"; "Stayed to watch" (viewed vs swiped), watch share, likes, surveys; normalised for length; no ideal length; time of day not optimised | [VERIFIED] ([Creator Insider via OutlierKit](https://outlierkit.com/resources/youtube-shorts-algorithm); [Fliki summary](https://fliki.ai/blog/youtube-shorts-algorithm)) |
| YouTube long-form | Clicks, **absolute** watch time (relative matters more for short videos), likes, surveys ("valued watch time"); a video competes against everything else a viewer might watch | [VERIFIED] ([Help 141805](https://support.google.com/youtube/answer/141805); [Help 7628154](https://support.google.com/youtube/answer/7628154)) |
| Instagram Reels | Top three: **watch time, likes per reach, sends per reach**. Sends matter more for non-followers. Plus originality, recency, "breaking" auditions for small accounts. Tested on small non-follower groups, then widened. | [VERIFIED] ([Mosseri, Jan 2025](https://www.instagram.com/reel/DFFyRp-pINJ/); [Instagram Creators, Feb 2025](https://creators.instagram.com/blog/helping-creators-of-all-sizes-break-through)) |

**View definitions changed.** Since 31 Mar 2025, a Shorts "view" counts every play or replay. "Engaged views" is the old metric, and YPP and revenue use it [VERIFIED] ([Help 10059070](https://support.google.com/youtube/answer/10059070?hl=en-GB)). From 24 Aug 2026, all formats count views from the first frame; analytics stay anchored on engaged views [VERIFIED] ([YouTube Blog](https://blog.youtube/inside-youtube/engaged-views-youtube-explained/)). **RPM is per 1,000 engaged views** [VERIFIED] ([Help 9314357](https://support.google.com/youtube/answer/9314357?hl=en)). Compare like with like.

**Benchmarks** (YouTube publishes none; compare against your own last 10–20 videos):

| Metric | Weak | Working | Strong | Tag |
|---|---|---|---|---|
| Shorts "Stayed to watch" | <60% "rarely performed well" | 70–79% | 80%+ | [UNVERIFIED] ([Paddy Galloway](https://x.com/PaddyG96/status/1646898368495382528); [1of10](https://1of10.com/blog/youtube-shorts-analytics/)) |
| Shorts APV, 60 s+ | — | 60–75% | 75%+ | [UNVERIFIED] ([1of10](https://1of10.com/blog/youtube-shorts-analytics/)) |
| Shorts likes per view | — | 3–5% | — | [UNVERIFIED] (same) |
| Long-form APV, 15–60 min | — | 25% | 32% (top quarter) | [MODELLED] ([AIR](https://my.air.io/tools/youtube-retention-benchmark)) |
| Long-form APV, >1 h | — | 19% | 29% | [MODELLED] (same) |
| Long-form impressions CTR | — | half of all channels sit at 2–10% | — | [VERIFIED] ([Help 7628154](https://support.google.com/youtube/answer/7628154)) |
| Long-form CTR, 13 channels | — | median 4.8% (Home 5.8, Search 5.4, Suggested 3.5) | — | [UNVERIFIED] ([Koch Consulting](https://kochconsulting.co/blog/what-is-a-good-youtube-ctr)) |
| Subs per 1,000 views | Shorts <0.3 | Shorts 0.5–3; long-form 10–30 | Shorts 2%+ | [UNVERIFIED] ([Retensis](https://retensis.com/blog/youtube-shorts-subscriber-conversion-rate-2026); [ICG](https://ichelonconsulting.com/reports/youtube-shorts-vs-long-form-healthcare-india-study-2026)) |
| IG skip rate (left in first 3 s) | average 60.5–65.5% | — | ≤45% median for reels that doubled; ≤31% top 10% | [VERIFIED definition] ([Meta Insights ref](https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/insights)); [UNVERIFIED benchmark] ([CreatorTribune](https://creatortribune.com/instagram-skip-rate/)) |
| IG sends per reach | — | 1–2% strong | 3%+ "viral tier" | [UNVERIFIED] ([CreatorLane](https://creatorlanehq.com/blog/instagram-algorithm-2026-mosseri-vs-measured)) |

YouTube calls clickbait "high CTR but low average view duration and lower than expected Impressions" [VERIFIED quoted] ([Topfluencers](https://topfluencers.co/blog/youtube-analytics-metrics-explained)).

**Timing of results.** The median Short had **80.7% of its day-30 views by day 7**, but 21.3% at least doubled after week one [UNVERIFIED] ([OverseerOS](https://www.overseeros.com/blog/youtube-shorts-views-after-7-days)). Shorts under 1,000 views after 30 days rarely recover [UNVERIFIED] ([OverseerOS](https://www.overseeros.com/blog/do-youtube-shorts-get-views-after-30-days)). So the planned **72-hour report is a good first read; confirm at day 7**.

**Retention review routine** (inference):
1. **Low Stayed to watch / high skip rate** → the first frame or first line failed. Rewrite the hook: open on conflict, speak at 0.1 s, no fade-in.
2. **Good stay, low APV** → the body sags. Find the steepest drop on the retention graph and cut setup at that timestamp.
3. **Long-form: the 0:30 mark** predicts the rest (ρ=0.83) [UNVERIFIED] ([VidCC](https://vidcc.com/research/first-30-seconds-decide-retention)). Fix the first 30 s first.
4. **Geography**: Studio → Audience → Geography. If US share is low, push US settings, spelling, money ($), places and posting hours.
5. **Traffic source** (long-form): judge CTR per source, not globally.
6. **Instagram**: per reel, track skip rate, average watch time, sends/reach, likes/reach and follows in Insights or the Edits app (60-day insights, compares up to 3 reels) [VERIFIED] ([Edits help](https://help.instagram.com/1001426818487184)).
7. Log every result against the variation log (section 6), so we learn which story types win.

---

## 17. Branding, playlists and community

**Channel specs** [VERIFIED]:

| Item | Spec | Source |
|---|---|---|
| Banner | Min 2048×1152 (16:9); text-safe area 1235×338 at that size; recommended 2560×1440; ≤6 MB | [Help 10456525](https://support.google.com/youtube/answer/10456525?hl=en&ref_topic=9257884) |
| Avatar | Renders at 98×98; ≤15 MB; no animated GIF | same |
| Watermark | ≥150×150 square, <1 MB [UNVERIFIED quote]; display for whole video, last 15 s or custom start | same; [ThecontentpilotAI](https://www.thecontentpilotai.com/specs/youtube) |
| Channel description | 1,000 characters; keywords 500 characters | [YouTube Data API channels](https://developers.google.com/youtube/data/reference/rest/v3/channels) |
| Links | Up to 14; first shown by the subscribe button | [Help 2657964](http://support.google.com/youtube/answer/2657964) |
| Handle | 3–30 characters | [Help 11585688](https://support.google.com/youtube/answer/11585688?hl=en&ref_topic=9257109) |
| Trailer | For non-subscribers; featured video for returning subs; up to 12 Home sections | [Help 3219384](https://support.google.com/youtube/answer/3219384?hl=en&rd=1&visit_id=639200454707050906-1191301101) |
| End screens | Last 5–20 s; up to 4 elements; video must be ≥25 s; not on Shorts | [Help 6388789](https://support.google.com/youtube/answer/6388789?co=GENIE.Platform=Desktop&hl=en) |
| Cards | Up to 5 per video | [Help 6140493](https://support.google.com/youtube/answer/6140493?hl=en) |

**Why branding matters for money (inference).** YPP reviewers read the **About section** and metadata (section 4). A clear About text ("Original fiction stories written for entertainment, narrated by an AI voice. New full story sets every…") supports the "original and authentic" test. A recurring character or host persona and a consistent visual identity give viewers a reason to subscribe. One faceless story test got 15,807 views but only **1 new follower**: "A faceless story earns attention; it doesn't give anyone a reason to follow unless you build one in" [UNVERIFIED] ([MentorshipBoss](https://www.mentorshipboss.com/blog/do-faceless-story-reels-work)).

**Phone verification limit.** Custom thumbnails and series playlists require a verified account [VERIFIED] ([Help 72431](https://support.google.com/youtube/answer/72431); [Help 6084043](https://support.google.com/youtube/answer/6084043?hl=en)). Reportedly "a phone number can only be associated with 2 channels per year" [UNVERIFIED] ([Abondy](https://abondy.app/guides/how-many-youtube-channels-can-you-have)). Another reason to focus on fewer channels.

**Playlists, series and Shows** [VERIFIED]:
- **Series playlist:** "other videos in the playlist [are] featured and recommended when someone is viewing a video in the series". Needs a verified account; a video can be in only one series ([Help 6084043](https://support.google.com/youtube/answer/6084043?hl=en)).
- **Shows (July 2026):** turns playlists into seasons and episodes. A **Shorts series** (Shorts only, ≤180 s each) gets a "watch series" button and swipe navigation between episodes ([Help 16590581](https://support.google.com/youtube/answer/16590581?hl=en-75)). Rollout started with YPP creators [UNVERIFIED] ([MilX](https://milx.app/en/guidelines/how-to-create-playlists-that-increase-watch-time-and-session-duration)), so use series playlists before monetisation.
- Point long-form end screens at the **playlist** element, so autoplay stays inside our catalogue [UNVERIFIED] ([TubeBuddy](https://www.tubebuddy.com/blog/outube-playlists-more-views)).

**Comments and CTAs.**
- YouTube does not list comments as a ranking signal. A YouTube staffer said in 2022: "If you have fewer comments, it's not gonna hurt your video's performance" [UNVERIFIED via press] ([Social Media Today](https://www.socialmediatoday.com/news/youtube-answers-common-questions-about-its-recommendation-algorithms-to-hel/620209/)).
- Hearting, pinning and replying may notify the commenter, which pulls them back [VERIFIED] ([Help 6000964](https://support.google.com/youtube/answer/6000964?co=GENIE.Platform%3DDesktop&hl=en)). Pin a comment linking the next episode or the playlist. Pinning needs advanced features.
- Instagram: "Like or authentically reply to comments on your reel within the first 7 days" [VERIFIED] ([Creators FAQ](https://creators.instagram.com/faq?locale=en_GB)).
- A **mid-video subscribe ask right after the first payoff** ran at 1.37x the creator's normal views, versus 0.96x for end-of-video CTAs [UNVERIFIED, correlational] ([The Content Labs](https://thecontentlabs.app/blog/call-to-action-data-study)). YouTube allows asking: "It's okay to ask viewers to like, comment, or subscribe" [VERIFIED] ([Spam Policy](https://support.google.com/youtube/answer/2801973)).
- **YouTube Posts** (text, image, poll, quiz) have no subscriber threshold on the current help page, and image posts can appear in the Shorts feed [VERIFIED] ([Help 9409631](https://support.google.com/youtube/answer/9409631?hl=en)).

---

## 18. Cross-posting: one clean master, posted natively

- **Instagram penalises other apps' watermarks, not cross-posting.** "Ditch the watermark! The 3rd party watermark on your reel may be impacting its reach" [VERIFIED] ([Creators FAQ](https://creators.instagram.com/faq?_fb_noscript=1)). Your own logo is fine [VERIFIED Mosseri] ([Social Media Today](https://www.socialmediatoday.com/news/instagram-clarifies-that-including-your-own-logo-on-a-reel-is-ok/730852)). "We don't demote content for being created with other apps" [VERIFIED quote via secondary] ([ZoomSphere](https://www.zoomsphere.com/blog/instagram-algorithm-2026-what-actually-gets-reach)).
- Instagram's duplicate check targets content **already on Instagram**. "Your trial reel may get limited reach if Instagram detects that you've previously shared the same content" [VERIFIED] ([Help 1013292530224018](https://help.instagram.com/1013292530224018)). The same file on YouTube and Instagram is fine (inference). The same file on two Instagram accounts is not.
- **Facebook**: Instagram reels can be auto-shared to Facebook Reels [VERIFIED] ([About Instagram](https://about.instagram.com/features/igtv)). Facebook Content Monetization is **invite-only**, lists India, needs reels ≥10 s, and allows content cross-posted from your own Instagram [VERIFIED] ([Meta: About FCM](https://www.facebook.com/business/help/1049081556813520?id=2520940424820218); [country list](https://www.facebook.com/business/help/267128784014981)). Facebook's originality rules (Mar 2026) treat "simply describing… via voiceover", "adding subtitle transcripts" and "basic compilations" as unoriginal [VERIFIED] ([About Meta](https://about.fb.com/news/2026/03/rewarding-original-creators-on-facebook)). Our own stories with our own narration should pass, but our recorded footage needs to be ours.
- **Between our own YouTube channels: never post the same video twice** (section 4).
- **Snapchat** lists India for payouts, but the current program is invite-only, needs 50,000 followers, and excludes "content assembled by simple automation" [VERIFIED country list] ([Snapchat Support](https://help.snapchat.com/hc/en-us/articles/7012298096788-In-what-countries-and-regions-are-Snapchatters-eligible-for-a-payout)); [VERIFIED thresholds] ([Snap Newsroom](https://newsroom.snap.com/snapchat-new-creator-monetization?lang=bn-IN)); [UNVERIFIED automation clause] ([Quso](https://quso.ai/blog/snapchat-spotlight)). Not worth effort yet.
- **TikTok** is banned in India. This was the caller's premise and was not re-verified.
- **Content Protection** (Nov 2026): eligible original creators get automatic matching of re-uploads across Instagram and Facebook [VERIFIED] ([Instagram Creators](https://creators.instagram.com/blog/introducing-content-protection)). Enrol once eligible; story pages get re-uploaded often.

## 19. What Instagram is for us

### 19.1 It pays about $0 per view in India

| Instagram money tool | Requirement | India? | Tag |
|---|---|---|---|
| Per-view pay / Reels bonus | Invite-only; creator must be located and taxed in **US, Japan or South Korea** | **No** | [UNVERIFIED summary of creators.instagram.com/bonuses] ([Musubiclip](https://musubiclip.com/blog/does-instagram-pay-for-reels-india)) |
| **Gifts** | Professional account, 18+, **500+ followers**, Partner Monetization Policies; **$0.01 per Star**; not on collab posts | Yes | [VERIFIED] ([Instagram Help 738469380549477](https://help.instagram.com/738469380549477)) |
| **Creator Marketplace** (brand deals) | **1,000+ followers**, 18+, public professional account | Yes (Feb 2024 expansion) | [UNVERIFIED] ([Rahii](https://rahii.in/blog/instagram-monetization-in-india); [instantdm](https://instantdm.com/blog/how-to-make-money-on-instagram)) |
| Broadcast Channels | >1,000 followers | Rolling out | [UNVERIFIED quote of Help] ([Kadenzo](https://kadenzo.app/blog/instagram-broadcast-channels)) |
| Affiliate product tags in Reels | Rolling out in US, Brazil, **India**, Indonesia, Thailand since Mar 2026; Flipkart/Myntra need >2,000 followers | Yes | [UNVERIFIED] ([instantdm](https://instantdm.com/blog/how-to-make-money-on-instagram)) |
| **Subscriptions** | **10,000+ followers**, 18+ | Yes | [VERIFIED] ([Instagram Help 478012211024479](https://help.instagram.com/478012211024479)) |
| Badges in Live | — | No | [UNVERIFIED] ([Rahii](https://rahii.in/blog/instagram-monetization-in-india)) |
| Payouts | $100 minimum by wire outside the US, around the 21st; earnings forfeited if no payout account within 6 months | — | [VERIFIED] ([Instagram Help 217939383051653](https://help.instagram.com/217939383051653)) |

### 19.2 Its role for us (inference)

1. **Audience funnel.** Send viewers to YouTube (where AdSense pays) and to off-platform offers (section 23).
2. **Brand deals.** Creator Marketplace at 1,000 followers; sponsors also look at combined reach.
3. **Free A/B testing via Trial Reels.** Trials go to non-followers only. Eligibility: **public professional account with 200+ followers**, and the account must be **eligible for recommendations**. Insights arrive within 24 h. Trials don't affect normal reels [VERIFIED] ([Help 1013292530224018](https://help.instagram.com/1013292530224018?locale=en_GB)). The API supports them: `trial_params.graduation_strategy` = `MANUAL` or `SS_PERFORMANCE` [VERIFIED] ([Meta Content Publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing)). Trials "almost always" get less reach, so compare trials only with trials [UNVERIFIED quote of Mosseri] ([Hookstudio citing Buffer](https://www.hookstudio.ai/guides/instagram-trial-reels)).
4. Instagram is also the **highest-leverage place for collabs**: collab reels got 1.52x usual views, and nano creators (1K–10K) **1.89x** [UNVERIFIED] ([Virev, 138,773 creators](https://virev.ai/blog/instagram-collab-posts)). Swap original stories with similar-sized story pages.
5. **Linked reels series** let Part 1 point to Part 2 with a button. The link title must be over 15 characters, and links can be added after posting [VERIFIED via Instagram statement] ([TechCrunch](https://techcrunch.com/2025/08/21/instagram-now-lets-creators-link-multiple-reels-in-a-series)); [UNVERIFIED details] ([Indian Express](https://indianexpress.com/article/technology/instagram-rolls-out-feature-for-creators-to-link-reels-into-series-heres-how-to-use-it-10205315)).
6. Use a **Creator** account, not Business, to keep wider music access [VERIFIED] ([Help 402084904469945](https://help.instagram.com/402084904469945)).

### 19.3 Fixing the "unoriginal content" flag on thechatclipit

**How it works** [VERIFIED]:
- An "account not eligible" status means "**none of your content will be recommended**". Followers still see posts ([Help 653964212890722](https://help.instagram.com/653964212890722)).
- Recovery: "you can become eligible again when a significant percentage of your recently posted reels, photos, and carousels are considered original in a 30-day period… calculated on a rolling basis… option to appeal" ([Original Content Guidelines](https://creators.instagram.com/original-content-guidelines)).
- In Account Status "you can remove the content in question or appeal our decision" ([Instagram Creators, 30 Apr 2026](http://creators.instagram.com/blog/rewarding-original-creators-on-instagram/)).
- The old "10 or more reposts in 30 days" number was removed from the creators page around Oct 2026; now it says "repeatedly" or "significant percentage" [UNVERIFIED archive analysis] ([Aubrium](https://aubrium.com/blog/instagram-war-on-reposts)).
- **While flagged, the account loses Trial Reels** [VERIFIED] ([Help 1013292530224018](https://help.instagram.com/1013292530224018)).

**What counts as original** [VERIFIED] ([Original Content Guidelines](https://creators.instagram.com/original-content-guidelines?_fb_noscript=1)):
- Original: "content you designed… a visual story". Content "narrated with a new voiceover" is treated as significantly changed ([Instagram Creators](https://creators.instagram.com/recommendations-and-originality)).
- **Immaterial** (does not make content original): purely descriptive captions or text summaries, same-language subtitle transcripts, borders, logos or watermarks, attribution, unrelated stickers.
- The test: "if someone could remove your contribution… and the content would virtually be the same, it probably needs more of you in it".

**Fix path (inference from the rules above):**
1. Open **Account Status** → Recommendations. List every flagged post.
2. **Delete** the old reposted streamer clips, flagged ones first. Archiving may not count; no official statement exists.
3. **Appeal** anything that was actually original.
4. Post **only original story reels for at least 30 rolling days**, with AI label on, no third-party watermarks, and backgrounds we filmed or licensed. Not downloaded parkour.
5. Check Account Status weekly. Once eligible and at 200+ followers, start Trial Reels.
6. **Keep the account; don't start a new one.** A flagged account is not *disabled*, so a new account would not be ban evasion. But the official recovery path exists, and the handle can be rebranded [VERIFIED policy text via secondary] ([Creator Tribune](https://creatortribune.com/instagram-integrity-ban-fix/)). Agencies agree: keep posting on the same account [UNVERIFIED] ([iimagined.ai](https://iimagined.ai/blog/instagram-account-help-hub)).

Gifts require Partner Monetization Policy compliance, so clearing the flag comes before any Instagram money (inference).

### 19.4 AI label: required for Kokoro

Instagram Help names "**A reel narrated with a realistic AI-generated voiceover**" as needing the label. Since 2 Dec 2026, undisclosed realistic AI content loses recommendations once detected, and repeat offenders lose them account-wide. The label itself is "neutral" [VERIFIED] ([Help 761121959519495](https://help.instagram.com/761121959519495/); [Instagram Creators, 2 Dec 2026](https://creators.instagram.com/blog/evolving-our-approach-to-labeling-ai-generated-content?locale=en_US)). **Set `is_ai_generated=true` on every Reels container** (works with Facebook Login and Instagram Login) [VERIFIED] ([Meta changelog, 22 Jun 2026](https://developers.facebook.com/documentation/instagram-platform/changelog?filter=September+28%2C+2026)). An account-level AI block stacked on the originality flag would make the account useless. This is a 5-minute code change.

### 19.5 The ChatClipIt group-chat format: text-montage risk

**Two separate risks:**
- **Monetisation.** Meta's Content Monetization Policies list as prohibited formats: "**Text montages**: Content that primarily displays still or moving images with overlaid text", "Static videos", "Slideshows of images" and "Static image polls" [VERIFIED] ([Meta: CMP for Instagram](https://www.facebook.com/business/help/1286728785043413)).
- **Reach.** Instagram shows reels less when they "Have the majority of the image covered by text" [VERIFIED] ([Instagram Help 1525585517644948](https://help.instagram.com/1525585517644948/)). On YouTube, "scrolling text with minimal or no narrative" is named under generic or repetitive content [UNVERIFIED secondary quote] ([Meowplaybook](https://meowplaybook.com/blog/youtube-inauthentic-content-policy)).

A text-message screen with a TTS voice reading the bubbles hits both risks. Meta publishes no numeric threshold.

**How to keep it clear (inference, not a Meta guarantee):**
1. Keep the chat UI to **under about half the frame**. Fill the rest with real motion: our own gameplay, b-roll or animated characters.
2. **Animate** the chat: typing indicators, scrolling, zoom and push-ins on key messages, reaction pop-ups, cut-aways to "scene" visuals.
3. Use a **narrator persona who comments**, so the narration adds to the messages instead of reading them out word for word. Reading what is on screen is "minor editorialization" under Meta's rules [VERIFIED] ([Meta original content guidelines](https://www.facebook.com/business/help/262834734651607)).
4. Write every chat from scratch. Vary the template across posts.
5. Avoid Reddit and real-app logos or UI copies (section 21).

### 19.6 "Comment X" CTAs vs comment-to-DM

- Meta lists "**Comment baiting**: Asking people to comment with specific answers: words, numbers, phrases or emojis" and "**Vote baiting**". "Posts and Pages that use this tactic will receive less distribution" [VERIFIED] ([Meta: Avoid engagement bait](https://www.facebook.com/business/help/259911614709806)).
- Instagram's own advice: content asking "to comment with a specific word, number, or emoji" won't be recommended [UNVERIFIED reported statement] ([Social Media Today, 5 Jun 2024](https://www.socialmediatoday.com/news/instagram-clarifies-advice-single-word-ctas-longer-reels/718151)).
- **But** Instagram clarified that ManyChat-style comment-to-DM used "to connect personally, generate leads, or drive conversions is not considered to be engagement bait" (same source).

(Inference) "Comment PART 2" has no deliverable beyond engagement, so it is comment-baiting. **"Comment STORY and I'll DM you the free story pack"** for a **real resource** (an ebook, a full-story link) is the case Instagram called acceptable. Use comment-to-DM only when we actually send something useful.

---

## 20. Asking viewers if they want Part 2

Background: the project owner wants a "vote in the reel" for the next part. Here is what each platform allows.

| Tool | Platform | How | Automatable? | Tag |
|---|---|---|---|---|
| **Shorts Poll sticker** | YouTube | In the app: Sticker → Poll; **2 options**; stays open while the Short is published; viewers can change votes; **not on unlisted or private Shorts**; creators see % and totals | **No.** The Data API cannot add stickers. The new `posts.insert` is a limited pilot and supports only text and image posts, not polls. | [VERIFIED] ([Help 16215842](https://support.google.com/youtube/answer/16215842?co=GENIE.Platform%3DiOS&hl=en); [posts.insert](https://developers.google.com/youtube/data/reference/rest/v3/posts/insert)) |
| YouTube Posts poll | YouTube | Up to 4 options × 65 characters; "Text posts can't be combined with polls" | Manual (API pilot only, no polls) | [VERIFIED] ([Help 7124474](https://support.google.com/youtube/answer/7124474)) |
| **IG caption poll** | Instagram | `poll_attachment` with 2–4 options (1–25 characters each); the caption becomes the question; default 3 days, or `is_poll_duration_extended=true` for indefinite; write-once at creation; read with `GET /<IG_MEDIA_ID>/poll_attachment`; check `caption_add_on_attachment_status` because the post can publish even if the poll fails | **Yes**, via the API, since 28 Sep 2026. **Only with Facebook Login.** | [VERIFIED] ([Meta changelog](https://developers.facebook.com/docs/instagram-platform/changelog/); [Caption Add-ons](https://developers.facebook.com/documentation/instagram-platform/content-publishing/caption-add-ons)) |
| IG poll sticker on the video | Instagram | Help says "not all stickers are available to everyone or available for reels"; may be unavailable in Japan and Europe | **No** (stickers not supported via API); account-dependent, so check in the app | [VERIFIED] ([Instagram Help 151273688993748](https://help.instagram.com/151273688993748)); [VERIFIED API limit] ([IG User Media](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media?version=v22.0)) |

**Is it bait?**
- YouTube itself suggests the Poll sticker for "What video should I make next, A or B?" [VERIFIED] ([YouTube Blog, 7 Jul 2026](https://blog.youtube/creator-and-artist-stories/grow-youtube-channel-interactive-shorts)).
- YouTube's spam policy does ban "high volumes of low-effort, repetitive polls… multiple times a day" [VERIFIED] ([Spam Policy](https://support.google.com/youtube/answer/2801973?hl=en)).
- "It's okay to ask viewers to like, comment, or subscribe". What is banned is coercion, rewards, bots, and content that "solely exists to incentivize viewers for engagement" [VERIFIED] ([Spam Policy](https://support.google.com/youtube/answer/2801973?hl=en); [Fake engagement](https://support.google.com/youtube/answer/3399767)).
- On Meta, "vote baiting" means voting via reactions, comments or shares [VERIFIED] ([Meta](https://www.facebook.com/business/help/259911614709806)). A native poll is a sanctioned tool, not a request to "comment X" (inference).

**Rules for us (inference):**
1. Use the **native poll** (YouTube Poll sticker by hand; Instagram `poll_attachment` in the pipeline) on **selected** cliffhanger episodes. Not every post, and not with identical wording each time.
2. Spoken or on-screen line: "Want Part 2? Vote in the poll." It works on both platforms.
3. **Never** use "1,000 likes = Part 2" or any reward or threshold. That reads as coercion or incentivisation.
4. **Never withhold the payoff completely.** Each episode must satisfy on its own.
5. Avoid "comment PART 2" on Instagram (comment baiting). On YouTube it isn't banned in itself, but the poll keeps one master clean for both platforms.

**Best compliant demand signals, strongest first (inference):**
1. Retention to the end: "Stayed to watch", APV, engaged views (YouTube); skip rate and average watch time (Instagram).
2. Sends per reach (Instagram).
3. Organic "part 2?" comments, **counted, not prompted**.
4. Native poll results.
5. Clicks on the Shorts **Related video** link to Part 2.
6. Subscribers or follows gained per post.
7. Trial Reels A/B tests of endings with non-followers.
8. A YouTube Posts poll for "which story next" (up to 4 options).

Neither platform says whether poll votes are a ranking signal.

---

## 21. Policy and licensing quick reference

| Topic | Rule | What it means for us | Tag |
|---|---|---|---|
| Reddit posts | Authors keep ownership and license only Reddit and its partners. Users may not "commercially exploit… or prepare derivative works" of Content without Reddit's written agreement; scraping is banned. | Our AI-original stories are fine. Never paste or lightly paraphrase real posts. | [VERIFIED] ([Reddit User Agreement](https://redditinc.com/policies/user-agreement)) |
| "Readings of other materials" | "Content that exclusively features readings of other materials you did not originally create" is not monetisable | Same: write originals | [UNVERIFIED quote of YouTube] ([channelterminated](https://channelterminated.com/channel-types/reddit-stories)) |
| "r/AITA" titles | Imply a real post and a Reddit association | Use "Reddit-style" framing; no Reddit logos or UI. Reddit brand rules not checked. | inference |
| Fiction framing | No YouTube rule requires a fiction disclaimer. "Malicious clickbait" and deceptive narratives are banned. | Add to About and descriptions: "Stories are fictional and written for entertainment; any resemblance to real persons is coincidental." Avoid "TRUE STORY" claims, real names and real companies. | [VERIFIED] ([Spam Policy](https://support.google.com/youtube/answer/2801973)); disclaimer is inference |
| Detection evasion | "Technical manipulation (such as speeding up audio, heavy filters, cropping) designed to bypass abuse detection" is spam | Never use speed or crop tricks to disguise reused footage | [VERIFIED] ([Spam Policy](https://support.google.com/youtube/answer/2801973)) |
| Copyright of AI output (US) | "Copyright does not extend to purely AI-generated material"; prompts alone aren't enough; human selection, arrangement and edits can be protected. The Supreme Court denied cert in Thaler on 2 Mar 2026. | Hard to stop re-uploads of pure AI parts. Keep drafts and edit logs. Content ID is unlikely (it needs exclusive rights); use the Copyright Match Tool once in YPP and the takedown webform. | [VERIFIED] ([US Copyright Office Part 2](https://copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf); [Help 1311402](https://support.google.com/youtube/answer/1311402?hl=en)); [UNVERIFIED] ([National Constitution Center](https://constitutioncenter.org/blog/supreme-court-denies-artificial-intelligence-authorship-claim-for-artwork-copyright)) |
| Multiple channels | Up to 100 per Google account; one AdSense per payee; AdSense link changeable once per 32 days | Allowed; sameness is the risk | [VERIFIED] ([Help 3046356](https://support.google.com/youtube/answer/3046356?co=GENIE.Platform%3DDesktop&hl=en); [Help 9914702](https://support.google.com/youtube/answer/9914702)) |
| Appeals (YPP) | Appeal "within 21 days", decided "within 14 days" | Keep a clean, varied catalogue before applying | [VERIFIED] ([TeamYouTube FAQ](https://support.google.com/youtube/community-guide/271248162/faq-reused-content-youtube-s-partner-program?hl=en)) |
| Sponsored content | YouTube "paid promotion" box; FTC: US law applies "if it's reasonably foreseeable that the post will affect U.S. consumers"; disclosure in the video, not just the description; ASCI: label durations, and **virtual influencers must disclose they are not a real human** (clause 1.4) | If the "Verdict" AI host ever reads an ad, add an "AI host, not a real person" note | [VERIFIED] ([YouTube 17596007](https://support.google.com/youtube/answer/17596007?hl=en); [FTC](https://www.ftc.gov/influencer); [ASCI Code book](https://www.ascionline.in/wp-content/uploads/guidelines/ASCI_Codes_Guidelines_Book.pdf)) |
| Instagram India tuning | Stricter filtering of sexually suggestive and violent content from recommendations in India (Nov 2026) | Keep horror visuals mild | [VERIFIED] ([About Meta](https://about.fb.com/news/2026/11/an-update-on-the-content-we-recommend-on-instagram-in-india)) |

---

## 22. Getting paid from India: AdSense, PIN, W-8BEN, tax, GST

### 22.1 Setup order (do steps 1–3 as soon as YPP is close)

| Step | Detail | Tag |
|---|---|---|
| 1. Link AdSense for YouTube | Studio → Earn. Legal name exactly as on PAN and bank. One AdSense per payee; it can pay all our channels. | [VERIFIED] ([Help 9914702](https://support.google.com/youtube/answer/9914702)) |
| 2. **US tax info (W-8BEN)** | AdSense → Payments → Manage settings → Payments profile → United States tax info. Use **PAN as the foreign TIN** and claim the India treaty. YPP income is "Other Copyright Royalties". Forms expire at the end of the 3rd full calendar year. English letters only; no PO Box. | [VERIFIED] ([Help 10391362](https://support.google.com/youtube/answer/10391362?hl=en); [AdSense Help 10735961](https://support.google.com/adsense/answer/10735961?hl=en)) |
| Why it matters | Google's own India example, $1,000 total with $100 from US viewers: **no tax info → $240 withheld** (24% of worldwide); **with treaty → $15** (15% of the US part); without treaty → $30. Submit by **10 Dec** each year to affect that year. | [VERIFIED] ([Help 10391362](https://support.google.com/youtube/answer/10391362?hl=en)) |
| 3. Identity + address PIN | At **$10** earned: verify identity (documents within 45 days [UNVERIFIED]); a 6-digit PIN arrives by post in about 3 weeks (no tracking); request a new one after 3 weeks; 3 wrong entries stop ads; enter it within 4 months | [VERIFIED] ([AdSense Help 157667](https://support.google.com/adsense/answer/157667?hl=en)); 45 days [UNVERIFIED] ([lilachbullock](https://www.lilachbullock.com/adsense-payments-in-india)) |
| 4. Bank | India = **wire transfer only**, in USD; the bank converts at its own rate. Give account name, bank, IFSC, SWIFT, account number; leave intermediary fields blank unless the bank says otherwise. | [VERIFIED] ([Help 1714397](https://support.google.com/youtube/answer/1714397?hl=en)); details [UNVERIFIED] ([xflowpay](https://www.xflowpay.com/blog/get-paid-from-adsense-in-india)) |
| 5. Thresholds and timing | Verification $10, payment **$100**. Earnings final by the 3rd; added to the balance on the 7th–12th; fix holds by the 20th; paid **21st–26th**. | [VERIFIED] ([Help 14727140](https://support.google.com/youtube/answer/14727140?hl=en); [AdSense Help 7164703](https://support.google.com/adsense/answer/7164703?hl=en)) |
| 6. Paper trail | Google issues no FIRA. **Ask the bank for a FIRA or e-FIRC for each credit.** HDFC: FIRC ₹200 + GST; GST on currency conversion 0.18% (min ₹45, max ₹180) up to ₹1 lakh. | [UNVERIFIED] ([easylancing](https://easylancing.in/youtubers-and-creators); [adityashah.blog](https://adityashah.blog/receive-payments-in-india-via-wise-without-any-fees)) |
| Purpose code | RBI has no YouTube code; sources disagree: **P1007** (advertising) most cited; DGFT maps online video content to P1101/P1104. Avoid personal codes like P1301. Ask the bank. | [UNVERIFIED] ([easylancing](https://easylancing.in/youtubers-and-creators); [serviceexportguide](https://www.serviceexportguide.com/blog/purpose-code-for-youtube-income)) |
| Other levies | No Indian TDS on AdSense; the equalisation levy is abolished (online-ads levy ended 1 Apr 2025) | [UNVERIFIED] ([Mint](https://www.livemint.com/money/personal-finance/earning-income-from-youtube-heres-how-indian-creators-should-calculate-tax-and-file-itr-11786635103701.html); [krystal7](https://krystal7.com/insights/equalisation-levy-abolished-digital-services-tax-india)) |

(Inference) The first rupee usually arrives **6–10 weeks after the month in which we cross $100**. A Shorts-only channel at cent-level RPMs may take months just to reach $100.

### 22.2 Indian income tax (Income-tax Act 2025, in force from 1 Apr 2026)

- **Presumptive scheme, Section 58(2)** (replaces old 44AD/44ADA) [VERIFIED] ([incometaxindia Section 58](https://www.incometaxindia.gov.in/w/section-58-138); [FAQ](https://www.incometaxindia.gov.in/documents/d/guest/faqs-on-tax-on-presumptive-taxation-scheme)):
  - Table S.No.1 "any business": deemed profit **6% of digital receipts** (8% of the rest), up to ₹2 crore (₹3 crore if cash ≤5%).
  - S.No.3 "specified profession": 50% of receipts, up to ₹50 lakh (₹75 lakh).
  - **Commission or brokerage income is excluded** from S.No.1. That matters for affiliate income.
  - Lock-in: declaring below the presumptive rate within 5 years bars the scheme for the next 5.
- **Which scheme applies is contested.** In Dec 2026 the ITAT set aside an officer's attempt to force the 50% professional scheme on a YouTuber [UNVERIFIED] ([Business Today](https://www.businesstoday.in/personal-finance/story/earning-rs-50-lakh-from-youtube-why-your-taxable-income-could-be-rs-3-lakh-or-rs-25-lakh-571135-2026-12-04)). Most practitioners treat creators as a business at 6%/8% [UNVERIFIED] ([caakhilesh](https://caakhilesh.in/blog/content-creator-freelancer-tax-guide-india-2026-27)). **Ask a CA.**
- **Advance tax** is due if tax is ₹10,000+. Presumptive taxpayers pay it all **by 15 March** (s.408(2)). Interest at 1% a month applies on shortfalls (s.424/425) [VERIFIED] ([Section 408](https://www.incometaxindia.gov.in/w/section-408-6); [Section 424](https://www.incometaxindia.gov.in/w/section-424-6)).
- **Foreign tax credit** for the 15% US withholding: **Form 44** (formerly Form 67); accountant verification needed if foreign tax ≥ ₹1 lakh [VERIFIED] ([Form 44 brochure](https://www.incometaxindia.gov.in/documents/d/guest/6-form-no44-foreign-tax-pdf)). Google issues Form 1042-S by 14 April [UNVERIFIED] ([lilachbullock](https://www.lilachbullock.com/youtube-tax-in-india)).
- Under the new regime, the rebate means no tax up to ₹12 lakh taxable income [UNVERIFIED] ([takehomehub](https://takehomehub.com/guides/tax/india)).
- **ITR form:** ITR-4 (presumptive) vs ITR-3 (books, cleaner for Form 44 FTC); the form numbering for filings in 2027 is unconfirmed [VERIFIED ITR-4 FAQ for AY 2026-27] ([incometax.gov.in](https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/itr%204-faqs)); [UNVERIFIED] ([caakhilesh](https://caakhilesh.in/blog/content-creator-freelancer-tax-guide-india-2026-27)).

### 22.3 GST

- Registration is needed above **₹20 lakh** aggregate turnover (₹10 lakh in special-category states) [VERIFIED] ([Telangana GST Handbook](https://www.tgct.gov.in/tgportal/GST/GstHandbook/Handbook_on_Registration_under_GST_November(3rd)_2025_Edition.pdf)).
- AdSense from Google Singapore is treated in practice as a **zero-rated export**. It counts toward the ₹20 lakh. Once registered, file an **LUT (RFD-11)**. There is no CBIC circular on YouTubers ("practice, not a ruling") [UNVERIFIED] ([ahalyaassociates](https://www.ahalyaassociates.in/blog/gst-youtube-adsense-income-registration-lut-india); [ClearTax](https://cleartax.in/s/gst-on-youtube-income)).
- Indian brand deals attract **18% GST** [UNVERIFIED] ([remotemunshi](https://remotemunshi.com/blog/gst-for-youtubers-and-influencers-in-india)).

---

## 23. Other money streams, ranked by time to first dollar

(Ranking is inference; facts are tagged.)

| # | Stream | Time to first $ | Key facts | Tag |
|---|---|---|---|---|
| 1 | **Clipping campaigns** (Whop Content Rewards etc.) | Days | Typically $0.50–1.50 per 1,000 views; on 30 Nov 2026, 513 of 523 campaigns paid the same rate for India views; paid in 7-day rounds + 3-day hold; reported 10% Whop fee. Builds no channel of our own. | [UNVERIFIED] ([Content Rewards](https://contentrewards.com/articles/clipping-campaigns-india); [clipspeed](https://www.clipspeed.ai/blog/whop-content-rewards-clipping-guide.html)) |
| 2 | **Digital products** (story packs, script or prompt templates) | Weeks | Payhip free plan: 5% per sale + PayPal/Stripe. Gumroad: 10% + $0.50; **new India accounts are paid only via PayPal** (2% fee, $100 minimum). Stripe India is invite-only. PayPal all-in cost about 7–8%. | [VERIFIED] ([Payhip Help](https://help.payhip.com/article/396-resolve-payment-issues-as-a-seller); [Gumroad Help](https://gumroad.com/help/article/13-getting-paid); [Stripe](https://docs.stripe.com/india-accept-international-payments)); PayPal cost [UNVERIFIED] ([serviceexportguide](https://www.serviceexportguide.com/blog/receive-usd-payments-in-india)) |
| 3 | **Affiliate (USD)** | Weeks–months | **Amazon.com Associates**: 3 qualifying sales in 180 days or rejection; social accounts usually need about 500 organic followers; India can't use bank transfer, only an Amazon gift card ($10–2,000) or a cheque ($100 min, fee waived); W-8BEN tax interview mandatory; disclosure "As an Amazon Associate I earn from qualifying purchases". **ClickBank** pays direct deposit to India ($5/payout). **PartnerStack** pays India via Airwallex ($4 + 1%). | [VERIFIED] ([Amazon review process](https://affiliate-program.amazon.com/help/node/topic/G8TW5AE9XL2VX9VM); [Fx4Cash](https://affiliate-program.amazon.com/help/node/topic/G8VUMS6GTBCR9RGV); [payment types](https://affiliate-program.amazon.com/help/node/topic/GGD9H76RMDDNEWAE); [ClickBank](https://support.clickbank.com/en/articles/10535128); [PartnerStack](https://support.partnerstack.com/hc/en-us/articles/360009377934-Adding-a-Payment-Provider)) |
| 4 | Services (ghost-writing scripts, building TTS pipelines for others) | Weeks | Receive via Skydo/Wise/Payoneer at about 1–2% with a free FIRA | [UNVERIFIED] ([adityashah.blog](https://adityashah.blog/receive-payments-in-india-via-wise-without-any-fees); [publisha](https://publisha.in/articles/payoneer-vs-wise-skydo-paypal-fees-indian-freelancers)) |
| 5 | YouTube fan funding (500 subs tier) | 2–6+ months | Memberships, Super Thanks, Shopping; available in India; small for faceless channels | [VERIFIED] ([Help 13429240](https://support.google.com/youtube/answer/13429240?hl=en)) |
| 6 | **YouTube ads (YPP)** | 4–12+ months | Section 3 | [VERIFIED] |
| 7 | **Sponsorships** | After steady views | Closed deals: median **$36 per 1,000 projected views** under 100K subs (median $600/deal); entertainment CPM **$8–15**; a sponsored Short ≈ 0.25–0.5x an integration. YouTube Creator Partnerships is available in India but needs YPP. ThoughtLeaders and Passionfroot are free for creators. Betting brands are 39% of tracked sponsorships. | [UNVERIFIED] ([ThoughtLeaders](https://thoughtleaders.ai/blog/2026-10-15-youtube-sponsorship-cost-2026); [growthclub](https://growthclub.ai/youtube-sponsorship-rates); [babbl-labs](https://www.babbl-labs.com/top-youtube-sponsors)); [VERIFIED] ([Help 9385307](https://support.google.com/youtube/answer/9385307?co=GENIE.CountryCode%3DIN&hl=en)) |
| 8 | Instagram Gifts / Marketplace / Subscriptions | After 500 / 1K / 10K followers | Section 19 | [VERIFIED]/[UNVERIFIED] |
| 9 | Facebook Content Monetization | Unpredictable | Invite-only; interest form doesn't guarantee an invite; India listed | [VERIFIED] ([Meta](https://www.facebook.com/business/help/1049081556813520)) |
| 10 | Snapchat | Far | 50K followers + very high view thresholds | [VERIFIED] ([Snap Newsroom](https://newsroom.snap.com/snapchat-new-creator-monetization?lang=bn-IN)) |

(Inference) At 20K average long-form views, a faceless story channel could ask about **$300–700 per integration**. Clipping is the bootstrap that brings in cash this month. The project already has clipping research (from project memory, 15 Dec 2026). Affiliate commissions are "commission" income for Indian tax, which can knock out the presumptive business scheme (section 22). Keep them in separate books.

**Benchmarks from the wild** (all third-party): a horror channel built with AI scripts (human-edited), ElevenLabs voice and bot editing reportedly reached about $25K a month and sold for $300K in Nov 2024 [UNVERIFIED, marketplace marketing] ([Flippa](https://flippa.com/blog/how-a-faceless-youtube-channel-sold-for-300k)). One channel's first three monetised months were $632, $654 and $2,120 [UNVERIFIED] ([makeviral.ai](https://www.makeviral.ai/blog/how-much-do-faceless-youtube-channels-make)). Selling channels was not researched; YouTube's terms generally bar transferring accounts (background knowledge, not sourced).

## 24. Verifying the user's two dossiers

### 24.1 YPP rules dossier

Only **rule #1 is an actual YouTube rule**. Items #2–13 are **strategy advice**, not platform rules. Judge each against the evidence in this report, not as policy.

| Claim | Verdict | Source |
|---|---|---|
| #1 From 1 Feb 2027, new applicants need 1,000 subs + 8,000 qualified watch hours / 365 d or 20M qualified Shorts views / 90 d | **TRUE** [VERIFIED]. The subscriber bar stays at 1,000. | [Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en); [YouTube Blog 10 Aug 2026](https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn/) |
| Existing partners keep YPP status | **TRUE** [VERIFIED] | same |
| 10M qualified Shorts views / 90 d needed to earn Shorts pool revenue (all partners) | **TRUE** [VERIFIED]; measured over the 90 days ending the 15th of the previous month; long-form keeps earning below it | [Team YouTube post](https://support.google.com/youtube/blog/451804019/updates-to-the-youtube-partner-program-new-earning-opportunities-and-changes-to-eligibility?hl=en); [Help 12504220](https://support.google.com/youtube/answer/12504220?hl=en) |
| New "active channel" rule: 1,000 h / 365 d, or 1M Shorts / 90 d, or 2 long-form or 5 Shorts per 90 d | **TRUE** [VERIFIED]; a 90-day recovery window applies; uploads are not listed as a recovery route | [Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en) |
| 500-sub fan-funding tier unchanged (3,000 h or 3M Shorts) | **TRUE** [VERIFIED] | same |
| Accept new terms by 31 Jan 2027 | **TRUE** [VERIFIED] | [Help 72851](https://support.google.com/youtube/answer/72851?hl=en) |
| "Qualified" = public long-form hours (Shorts time excluded); engaged, public, Shorts-feed views (no loops) | **TRUE** [VERIFIED]. No official number of seconds for "engaged". | [YouTube Blog: qualified](https://blog.youtube/news-and-events/youtube-monetization-qualified-watch-hours-shorts-views/) |
| Narrowly targeted Shorts ads (≤5 channels) pay a direct 45% | **TRUE** [VERIFIED] | [Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en) |
| An application pending on 1 Feb is judged on the old bar | **UNKNOWN**; YouTube hasn't said | [CreatorWarden](https://creatorwarden.com/guide/ypp-terms-2027) [UNVERIFIED] |
| #2–13 (strategy items) | **Strategy, not rules.** Where they push long-form, original writing, variety, US targeting and fewer cloned channels, the evidence here supports them. Where they push volume or Shorts-first, it doesn't (sections 3, 4, 15). | this report |

### 24.2 Instagram 2026 dossier

| Claim | Verdict | Source |
|---|---|---|
| (a) Reels can be up to 20 min, but >3 min aren't recommended to new audiences | **TRUE** [VERIFIED] | [About Instagram Reels](https://about.instagram.com/features/reels); [Creators FAQ](https://creators.instagram.com/faq) |
| (b) "Your Algorithm" topic controls | **TRUE** [VERIFIED]: Reels 10 Dec 2025 (US first), Explore 15 Apr 2026, all of Instagram (Feed, Reels, Explore) globally in English 10 Jun 2026. The Help Center still says "in testing". | [About Instagram](https://about.instagram.com/blog/announcements/reels-algorithm-control); [The Verge](https://www.theverge.com/news/841399/instagram-reels-tune-algorithm-feature); [Help 1941193210111174](https://help.instagram.com/1941193210111174/) |
| (c) 75% of US recommendations now come from original posts; unoriginal rules extended to photos and carousels | **TRUE** [VERIFIED] (30 Apr 2026) | [Instagram Creators blog](http://creators.instagram.com/blog/rewarding-original-creators-on-instagram/) |
| (d) Text montages are banned | **TRUE for monetisation** [VERIFIED]: the CMP lists "Text montages", "Static videos", "Slideshows of images", "Static image polls". For reach, a separate rule applies: "majority of the image covered by text" is shown less. | [Meta CMP for Instagram](https://www.facebook.com/business/help/1286728785043413); [Help 1525585517644948](https://help.instagram.com/1525585517644948/) |
| (e) "Comment X" CTAs are engagement bait | **DEPENDS ON INTENT** [VERIFIED / UNVERIFIED]: comment and vote baiting lose distribution; comment-to-DM for leads or conversions "is not considered to be engagement bait" | [Meta engagement bait](https://www.facebook.com/business/help/259911614709806); [Social Media Today](https://www.socialmediatoday.com/news/instagram-clarifies-advice-single-word-ctas-longer-reels/718151) |
| AI label required for realistic AI voiceovers; enforcement since 2 Dec 2026 | **TRUE** [VERIFIED] | [Help 761121959519495](https://help.instagram.com/761121959519495/); [Instagram Creators](https://creators.instagram.com/blog/evolving-our-approach-to-labeling-ai-generated-content?locale=en_US) |
| Hashtag cap of 5 | **TRUE** [VERIFIED via Instagram statement] | [Social Media Today](https://www.socialmediatoday.com/news/instagram-implements-new-limits-on-hashtag-use/808309/) |
| YouTube: "comment PART 2" / "like if you want part 2" is spam | **FALSE as stated** [VERIFIED]: "It's okay to ask viewers to like, comment, or subscribe". Rewards, coercion and engagement-only content are what's banned. | [Spam Policy](https://support.google.com/youtube/answer/2801973?hl=en) |

---

## 25. (a) Component-by-component checklist

Current status comes from project memory as of 15 Dec 2026. "Unknown" means memory does not say.

| Component | Best practice (numbers) | Our current status | Note |
|---|---|---|---|
| Channel portfolio | 1 channel per distinct audience; don't add channel N+1 before N is monetised and earning ≈$1K/mo | **Wrong** | 3 similar YouTube channels on one Google account, ~2 weeks old. Merge drama + revenge; give ChatClipIt a different format or pause it. |
| Mass-production risk | Distinct storyline per video; vary music, visuals and outcome; no cloned channels | **Wrong** | Matches the spam-policy example; termination spreads to all channels (section 4) |
| Niche validation | Outlier ratio ≥3–5x on small channels; ≥3 small-channel outliers a month | **Unknown** | Use the vidIQ free extension |
| Story originality | AI-original fiction; no copied Reddit text | **Good** | Keep a variation log |
| Fiction / About disclosure | One-line fiction note in About and descriptions | **Missing** | Reviewers read About |
| Shorts script length | 780–960 words, 155–180 s | **Wrong** | 48–90 s; story #30 = 146 words |
| Hook / line 1 | Title spoken word for word as line 1; first word at ≈0.1 s; on-screen hook = title | **Wrong** | Hook text ≠ title |
| Mid-story structure | Stakes by ≈15 s; re-hook at 35–60% | **Unknown** | |
| Ending | Callback or punchline; question optional as a last beat | **Partly wrong** | Ends on a question |
| Series | Each part satisfying; link parts (IG linked reels, YouTube series playlist) | **Wrong** | 4-part cliffhangers; no links |
| Voice model | af_heart (A) or af_bella (A−); avoid am_adam | **Unknown** | Which Kokoro voice is used isn't recorded |
| Voice speed | Test ≈250–270 wpm (speed ≈1.25–1.35); quality drops above ≈6 syll/s | **Wrong** (too slow vs format) | ~181 wpm at 1.1x |
| Pronunciation / pauses | espeak-ng installed; misaki phoneme overrides; hard break before twist | **Partly good** | Mood pauses exist; espeak-ng status unknown |
| YouTube AI disclosure | Optional for TTS fiction; mandatory for photorealistic AI | **Unknown** | `containsSyntheticMedia` not tracked |
| Instagram AI label | `is_ai_generated=true` on every Kokoro reel | **Missing** | Asked user; 5-minute fix |
| Music bed | YouTube Audio Library, 18–24 dB under the voice, rotated per video | **Unknown** | |
| Game audio | Muted | **Unknown** | GTA radio and Ubisoft music risk claims |
| Loudness | −14 LUFS integrated, −1 dBTP, 2-pass linear | **Unknown** | Use the loudness block |
| Captions | Word-by-word, Montserrat/Anton, 7–9% of frame height, 10–15% stroke, accent on 10–15% of words | **Good** (style details unknown) | Test 2–3-word groups |
| Caption placement | Centre y≈1000–1150; inside x 65–888, y 288–1248 | **Unknown** | |
| Backgrounds | Self-recorded or Pexels/Pixabay; rotate; no GTA | **Wrong** | Minecraft parkour recorded by others; Steep is OK with audio muted |
| Edit pace | A beat every 2–3 s on Shorts; calmer on long-form | **Unknown** | |
| Long-form presence | 20–40-min sets 3–5/week + weekly 2–3 h compilations | **Missing / Wrong** | Some 4–10-min "full stories" only |
| Mid-rolls | Videos ≥8 min; manual + auto slots at story breaks | **Missing** | |
| Chapters | 00:00 start, ≥3, each ≥10 s; one per story | **Missing** | |
| Export video | H.264 High, 1080×1920@30, CRF 18, maxrate 20M, GOP 15 closed, 2 B-frames, BT.709, faststart | **Unknown** | 1080×1920 confirmed; rest unknown |
| Export audio | AAC-LC 48 kHz; 128k (IG spec) | **Unknown** | |
| Long-form resolution | 2560×1440 upload for YouTube | **Missing** | |
| Long-form thumbnails | Custom; 2–4 words; one subject; readable at 168×94; Test & Compare | **Missing** | Needs a verified channel |
| Shorts thumbnails | Custom 9:16 via `thumbnails.set` after processing | **Missing** | |
| IG covers | 1080×1920; text in centre 1080×1080 | **Missing** | |
| Titles | Hook in first 40 chars; ≤70 total; no question endings; no ALL CAPS | **Unknown** (AI-generated) | Add rules to the title prompt |
| Descriptions | 2–3 sentence keyword summary, chapters, 2–3 hashtags, playlist link, fiction note | **Missing** | |
| Tags | Minimal; misspellings only | **Unknown** | Low value |
| Instagram hashtags / keywords | ≤5 hashtags; keywords in first caption line and name field | **Unknown** | |
| Playlists / series | One series playlist per arc; Shows once in YPP | **Missing** | |
| Related video links | On every Short, pointing to the matching long-form | **Missing** | Needs advanced features |
| End screens | Last 5–20 s, ≤4 elements, point at playlist | **Missing** | |
| Pinned comments | Pin next-episode or playlist link | **Missing** | |
| Branding | Banner 2560×1440 (safe 1546×423); avatar readable at 98 px; watermark ≥150×150 | **Unknown** | |
| Channel description | ≤1,000 chars, clear theme, fiction note; keywords ≤500 | **Unknown** | |
| Phone verification | Needed for custom thumbnails and series; reportedly 2 channels per phone per year | **Unknown** | |
| Posting volume | 1–3 unique Shorts/day + 3–5 long-form/week on the main channel | **Wrong** | 4/day × 3 channels, 3 h apart |
| Posting time | US morning 6:30–9:30 PM IST; US evening/night 4:30–8:30 AM IST (winter) | **Unknown** | 3-hour spacing is fine |
| API quota | `videos.insert` 100/day bucket; 10,000 units for the rest | **Good** | 12/day fits |
| OAuth status | "In production" (no 7-day expiry) | **Wrong** | Testing mode → tokens expire weekly |
| Channel upload limit | Unknown channel-level daily cap | **Unknown** | ~10/day was hit before |
| Instagram unoriginal flag | Delete flagged reposts; 30 days original-only; appeal | **Wrong** (flagged) | Blocks all recommendations and Trial Reels |
| Instagram account type | Creator (music access) | **Unknown** | |
| Trial Reels | 200+ followers, recommendation-eligible | **Missing** (not eligible) | |
| ChatClipIt group-chat format | Chat <½ frame, motion, commentary narrator | **Not built** | Text-montage risk |
| Part-2 ask | Native polls (YouTube sticker by hand; IG `poll_attachment`); no "comment PART 2" | **Missing** | |
| Facebook cross-post | IG → FB auto-share; FCM interest form | **Missing** | |
| Analytics routine | 72-h and day-7 review: stay %, APV, retention drop, geography, CTR by source | **Missing** (72-h report planned ~18 Dec) | |
| Variation log | Track setting, twist, outcome per story | **Missing** | |
| YPP plan | Long-form route; check Studio ~20–25 Jan for the old bar | **Missing** | |
| AdSense | Linked at YPP; name = PAN/bank | **Missing** | Not needed until YPP is close |
| W-8BEN | Treaty claim, PAN as TIN | **Missing** | Without it: 24% of worldwide earnings withheld |
| Indian tax / GST | Section 58(2) via a CA; advance tax by 15 Mar; GST only above ₹20 lakh | **Missing** | Not urgent at $0 |
| Other income | Clipping now; products and affiliates at hundreds of followers | **Missing** | Clipping research exists |
| Brand deals | Creator Marketplace (1K IG); ThoughtLeaders/Passionfroot | **Missing** | Later |
| Host persona ("Verdict") | Consistent commentary host; no human-expert persona on finance/legal/health | **Proposed** | Strengthens the originality case |

---

## 26. (b) Top 15 gaps ranked by money impact

Effort: **S** = under a day, **M** = a few days, **L** = a week or more.

| Rank | Gap | Why it matters (money) | Fix (concrete) | Effort | Sources |
|---|---|---|---|---|---|
| 1 | **3 near-identical channels mass-producing on one Google account** | Can zero *all* future income: the spam policy names this pipeline; it covers "coordinated networks"; termination bars every channel we own | Merge Plot Twist Daily + Peak Stream into one channel. Give ChatClipIt a different format or pause it. Cut to 1–3 unique Shorts/day. Variation log. Rotate music and visuals. Real About text. Never cross-upload between our channels. | M | [VERIFIED] ([Spam Policy](https://support.google.com/youtube/answer/2801973); [Help 2802168](https://support.google.com/youtube/answer/2802168); [TeamYouTube](https://support.google.com/youtube/blog/356734251/response-to-creator-questions-july-2025?hl=en)) |
| 2 | **No long-form engine** | The only realistic YPP route after 1 Feb 2027 (38–263 views/day vs 222K Shorts/day); 10–35x more per view; mid-rolls at 8 min+ | Build 20–40-min sets of 3–6 new stories (3–5/week), chapters per story, mid-rolls at breaks, Verdict host links; plus a weekly 2–3 h sleep compilation | L | [VERIFIED] ([Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en); [Help 6175006](https://support.google.com/youtube/answer/6175006?hl=en)); [MODELLED] ([AIR](https://my.air.io/tools/youtube-retention-benchmark)) |
| 3 | **Backgrounds recorded by others (Minecraft parkour)** | Claims can block >1-min Shorts globally; reused-content and IG unoriginal risk; weak legal ground | Record our own Minecraft (F1, muted) or use Pexels/Pixabay close-ups; keep Steep muted; never GTA; rotate per video; no identifiable stock people "in a bad light" | M | [VERIFIED] ([Minecraft guidelines](https://www.minecraft.net/en-us/usage-guidelines); [Help 15424877](https://support.google.com/youtube/answer/15424877?hl=en); [Rockstar](https://support.rockstargames.com/articles/7bNaeoMFTV0iUDGhStTXvz/rockstar-games-video-policy)) |
| 4 | **Shorts in the 31–90 s dead zone, cliffhanger series** | Lowest median views band; withheld payoffs risk clickbait rules; fewer outliers to feed long-form | Move to 155–180 s complete stories (780–960 words), title = line 1 = hook text, callback/punchline ending; series only as linked, self-contained episodes | M | [UNVERIFIED] ([Returbe](https://returbe.com/blog/how-long-should-a-youtube-short-be)); [VERIFIED] ([Meta bait](https://www.facebook.com/business/help/259911614709806)) |
| 5 | **No Related video links, playlists or end screens** | Shorts viewers rarely find long-form unaided; series playlists recommend the next episode | Set Related video on every Short (Studio, manual) to the long-form with that story; one series playlist per arc; end screens → playlist; pin next-part comment | S | [VERIFIED] ([YouTube Blog](https://blog.youtube/creator-and-artist-stories/youtube-related-videos-traffic-guide); [Help 6084043](https://support.google.com/youtube/answer/6084043?hl=en)) |
| 6 | **Apply-before-1-Feb-2027 reality check** | Old bar is half the new one; but channels are ~2 weeks old | Publish long-form now (hours count for 365 days); check ~20–25 Jan; apply the same day only if ≥1,000 subs + 4,000 h; don't distort strategy | S | [VERIFIED] ([Help 12843009](https://support.google.com/youtube/answer/12843009?hl=en)); [UNVERIFIED] ([CreatorWarden](https://creatorwarden.com/guide/ypp-terms-2027)) |
| 7 | **No long-form thumbnails / title rules** | CTR decides whether long-form gets impressions; 90% of top videos use custom thumbnails | Verify the channel by phone; 2–4-word thumbnails, one subject, 168-px test; Test & Compare on every upload; title hook in first 40 chars, ≤70 total | M | [VERIFIED] ([Help 12340300](https://support.google.com/youtube/answer/12340300?co=GENIE.Platform%3DDesktop&hl=en); [Help 16391400](https://support.google.com/youtube/answer/16391400?hl=en)) |
| 8 | **Instagram AI label off** | Undisclosed realistic AI audio → recommendations removed, possibly account-wide, on top of the existing flag | Add `is_ai_generated=true` to every Reels container now | S | [VERIFIED] ([Help 761121959519495](https://help.instagram.com/761121959519495/); [Meta changelog](https://developers.facebook.com/documentation/instagram-platform/changelog?filter=September+28%2C+2026)) |
| 9 | **Instagram unoriginal flag** | No non-follower reach, no Trial Reels, likely no Gifts/Marketplace until fixed | Account Status → delete flagged reposts → appeal false flags → 30 days original-only with our own footage → check weekly; switch to a Creator account | M | [VERIFIED] ([Original Content Guidelines](https://creators.instagram.com/original-content-guidelines); [Help 653964212890722](https://help.instagram.com/653964212890722)) |
| 10 | **OAuth app in Testing mode** | Tokens expire every 7 days, so uploads silently stop and the schedule breaks | Set the OAuth consent screen to "In production" (personal use, <100 users, no verification needed) | S | [VERIFIED] ([Google OAuth 2.0](https://developers.google.com/identity/protocols/oauth2); [verification not needed](https://support.google.com/cloud/answer/13464323?hl=en&ref_topic=13460882)) |
| 11 | **Voice too slow / grade unknown** | Retention: 181 wpm drags; above ≈260 wpm Kokoro sounds unnatural | af_heart at speed ≈1.25–1.35 (≈250–270 wpm); A/B test vs faster; espeak-ng; misaki overrides for names | S | [VERIFIED] ([Uppsala](https://uu.diva-portal.org/smash/get/diva2:1979649/FULLTEXT01)); [UNVERIFIED] ([InkSlop](https://inkslop.com/blog/every-kokoro-voice)) |
| 12 | **Audio: loudness and music unknown** | Quiet uploads play quieter (YouTube doesn't boost); claimed music blocks >1-min Shorts | Loudness block (−14 LUFS / −1 dBTP); YouTube Audio Library bed 18–24 dB under, rotated; mute game audio | S | [VERIFIED] ([Help 3376882](https://support.google.com/youtube/answer/3376882?hl=en-GB)); [UNVERIFIED] ([Umbrella Creators](https://umbrellacreators.com/blog/how-to-normalize-audio-for-youtube)) |
| 13 | **AdSense / W-8BEN not ready** | Without tax info Google may withhold 24% of worldwide earnings instead of 15% of the US share; PIN takes ~3 weeks | At YPP approval: AdSense with PAN-matching name → W-8BEN treaty claim → ID + PIN → wire details → e-FIRC per credit | S | [VERIFIED] ([Help 10391362](https://support.google.com/youtube/answer/10391362?hl=en); [AdSense 157667](https://support.google.com/adsense/answer/157667?hl=en)) |
| 14 | **No analytics routine** | Without it we can't tell which stories to expand into long-form, which is where the money is | 72-h + day-7 review per video: Stayed to watch (target 70%+), APV (60%+ for 60 s+), retention drop, US share, CTR by source; IG skip rate and sends/reach | S | [UNVERIFIED] ([1of10](https://1of10.com/blog/youtube-shorts-analytics/)); [VERIFIED] ([Help 7628154](https://support.google.com/youtube/answer/7628154)) |
| 15 | **Branding / About / metadata blank** | Reviewers check About and metadata; no reason to subscribe without identity | Distinct name, avatar (98 px test), banner (2560×1440), watermark, About with theme + fiction note, description template, Verdict host persona | S | [VERIFIED] ([Help 1311392](https://support.google.com/youtube/answer/1311392?hl=en); [Help 10456525](https://support.google.com/youtube/answer/10456525?hl=en&ref_topic=9257884)) |

Just outside the top 15: clipping campaigns for cash now (S, [UNVERIFIED](https://contentrewards.com/articles/clipping-campaigns-india)); native Part-2 polls (S); ChatClipIt text-montage design (M); Facebook cross-posting (S).

---

## 27. Open questions / not verified

1. **Pending applications on 1 Feb 2027.** Is an application filed before 1 Feb but reviewed after it judged on the old bar? YouTube hasn't said.
2. **"Engaged view" length.** YouTube gives no number of seconds.
3. **Old 6-month inactivity rule.** Does it survive alongside the new activity rule? Unstated.
4. **Linked enforcement.** Beyond "coordinated networks" and the termination clause, YouTube doesn't publish whether it links channels by Google account, device or IP. Creator reports suggest it does.
5. **Channel daily upload limit.** The "~10/day" limit we hit is not documented in our sources. Whether phone verification raises it is unverified. The "2 channels per phone number per year" claim is [UNVERIFIED].
6. **TTS and YouTube disclosure.** No official page names TTS narration of fiction as needing YouTube's disclosure. Kokoro's detectability by Instagram is unknown.
7. **Instagram thresholds.** No published percentage for "significant percentage" original. No official statement on whether archiving (not deleting) old reposts counts. No appeal timeline.
8. **Text-montage threshold.** Meta publishes no numeric line for "majority of the image covered by text" or for how much motion avoids a "text montage" finding.
9. **IG poll sticker on Reels** is account-dependent and undated. Neither platform says if poll votes are a ranking signal.
10. **Sub-niche RPM.** No dataset ranks revenge vs AITA vs wedding vs horror. RPM figures disagree up to 5x.
11. **Sleep compilations.** No data on whether multi-hour compilations have lower RPM (sleeping viewers) or on the ideal mid-roll density.
12. **Shorts → long-form click-through** for story content: no primary data.
13. **Captions.** One-word vs 2–4-word captions: no A/B data.
14. **Wpm.** Kokoro naturalness above ≈6 syll/s comes from one thesis. Retention at 250–270 vs 300+ wpm for our audience is untested.
15. **1440p/4K upload benefit** (VP9/AV1 encode) is community testing, not Google.
16. **Loudness.** Neither YouTube nor Meta publishes a LUFS target. −14 is observed.
17. **Indian tax classification.** Business (6%) vs profession (50%) for creators is contested. The ITR form for 2027 filings, GST treatment (no CBIC circular) and purpose codes all need a CA and the bank.
18. **Wire arrival time** (3 vs 7 vs 15 business days) and whether ID verification is always required for India.
19. **Amazon Associates via Payoneer US details** for Indians: unconfirmed.
20. **Shows / YPP gating** and the exact current Channels (broadcast) threshold rest on secondary reporting.
21. **Steep/Ubisoft fit.** "Keep your videos focused on our games" conflicts in spirit with using Steep purely as a backdrop. Enforcement risk is unknown and probably low.
22. **SYBO (Subway Surfers) video policy:** not found.
23. **Reddit trademark and UI rules** for "Reddit-style" framing were not checked.
24. **TikTok's India ban** was taken as given, not re-verified.

**Note on memory:** the "current state" in sections 25–26 and the existence of earlier clipping research came from project memory (15 Dec 2026), as relayed in the assignment. Nothing in memory asked for actions outside the task.

---

## 28. Conclusion

The research changes the question. It is no longer "how do we make Shorts go viral?" It is "how do we make each story pay three times?" A story first runs as a 160–180 s Short that tests the idea for free. It then lives inside a 30-minute set that earns mid-roll money from US viewers. Finally it ends up in a 3-hour sleep compilation that collects watch hours at about 4.5x the rate. The Feb 2027 rules punish Shorts-only channels hard: about 222,000 Shorts views a day to qualify versus about 40–260 long-form views. So our biggest lever is not posting more. It is turning each good story into long-form inventory.

The other side of the same coin is that our current advantage, a fast automated pipeline, is exactly what YouTube now names as spam when it outputs look alike. The way out is not less automation but more visible authorship: one channel per audience, a host with opinions, our own footage, rotated music, a variation log, honest fiction framing and fewer, better uploads. Those same moves fix Instagram's originality flag, satisfy Meta's AI-label rule and make the content sellable to sponsors. Done well, compliance and earnings stop pulling in opposite directions.
