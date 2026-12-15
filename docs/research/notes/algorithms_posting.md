# How YouTube Shorts, YouTube Long-Form and Instagram Reels Rank Content; Posting Time/Frequency; Analytics; Multi-Channel/API/Cross-Posting Rules (as of Dec 2026)

Context: faceless AI-story channels (original Reddit-style stories, TTS voice), creator in India targeting US viewers, ~4 uploads/day per channel via API on 3 YouTube channels + 1 Instagram account currently flagged for "unoriginal content".

Labels: **VERIFIED** = official platform statement (help page, official blog, staff/exec on record). **UNVERIFIED** = creator/third-party data or interpretation.

Note on source dates: several big platform changes landed in 2025-2026 (view-count redefinition Aug 2026, Shorts originality ranking Oct 2026, YPP Shorts revenue threshold Feb 2027, API private-lock reversal Nov 2026). Older guides found online are often stale.

---

## 1. YouTube Shorts ranking

### Takeaway
Shorts are tested on a small "seed audience" and pushed further or dropped depending on whether viewers choose to watch rather than swipe ("Stayed to watch", once called "viewed vs swiped away") and how much they watch. YouTube publishes no threshold for any metric. Time of day and daily volume are officially not ranking factors. Deleting and re-posting can look like spam. Since Oct 1, 2026 the Shorts feed also favours original content. That helps original AI stories, but YouTube's separate "mass-produced"/inauthentic rules are the bigger risk for this format (section 7).

### Cited Findings
**View definitions**
- VERIFIED: Since Mar 31, 2025, a Shorts "view" counts every time a Short starts to play or replay, with no minimum watch time. The old metric is now "Engaged views". YPP eligibility and Shorts revenue sharing are based on engaged views, so earnings did not change. — [YouTube Help: Get started creating Shorts](https://support.google.com/youtube/answer/10059070?hl=en-GB)
- VERIFIED: From Aug 24, 2026, all formats (Shorts, long-form, podcasts, live) count views from the first frame. An "engaged view" means clicking to watch or watching past the first few seconds. "The vast majority of analytics remain anchored on engaged views", so CTR, AVD and retention are calculated the same way, and there is "no change to recommendations" or YPP. — [YouTube Blog, Aug 19 2026](https://blog.youtube/inside-youtube/engaged-views-youtube-explained/)
- VERIFIED (glossary): "Stayed to watch" = "the percentage of times viewers stayed to watch past the initial seconds of a Short". Engaged views = stays past the initial seconds, not counting loops. Average percentage viewed = average share of the video watched among those who stayed. — YouTube Help [answer/12220281](https://support.google.com/youtube/answer/12220281), quoted in [Prepublish](https://prepublish.ai/blog/viewed-vs-swiped-away-youtube-shorts)
- VERIFIED: Shorts analytics define "Shown in feed" (times the Short appeared in the Shorts feed) and "How many chose to view" (% viewed vs swiped away). — [YouTube Help: Shorts analytics](https://support.google.com/youtube/answer/12942217?hl=en&co=YOUTUBE._YTVideoType%3Dshorts) (via [OutlierKit](https://outlierkit.com/resources/youtube-shorts-algorithm))
- UNVERIFIED (secondary report): since Nov 2026, public view counts also include estimated TV "co-views", while engaged views do not. — [PostNext](https://postnext.io/blog/youtube-shorts-algorithm)

**How Shorts are tested and distributed**
- VERIFIED (YouTube staff, Todd Sherman, Shorts product lead, Creator Insider, Aug 23 2023): YouTube tries to "find a set of people that may enjoy your video and depending on how that goes, it may get a lot more traffic or it may kind of taper off"; "The audience is the algorithm." Early views are "exploratory". — [Creator Insider video](https://youtube.com/watch?v=n3jsYK_-aRU) via [OutlierKit transcript](https://outlierkit.com/resources/youtube-shorts-algorithm)
- VERIFIED (Sherman): time of day is "not something that we think about optimizing for". Posting more does not unlock anything: "There is nothing in our systems that's like when you hit the five video or 10 short threshold per day that you somehow unlock a secret." There is no ideal length. — same source
- VERIFIED (Sherman): deleting and re-uploading a Short is risky: "There is a risk there that that gets seen as spam in our systems." His advice: "learn from it and move forward and try again." — same source
- VERIFIED (YouTube staff, per Fliki summary of interviews): Sherman called viewed vs swiped away "a great metric". Todd Beaupré said no single metric decides ranking: clicks, absolute and relative watch time, likes, comments and survey responses are all used, with weights that vary by viewer. Recommendations try to normalise for duration, so a 15-second Short is not automatically beaten by a 60-second one. — [Fliki](https://fliki.ai/blog/youtube-shorts-algorithm) (secondary summary of staff statements)
- VERIFIED: the Shorts Feed is personalised using watch history, search history, likes, "Not interested" and satisfaction surveys. — summarised from YouTube Help/Blog by [Creativital](https://creativital.space/blog/youtube-shorts-algorithm)
- VERIFIED: Oct 1, 2026, "Prioritizing original content on Shorts": recommendations will "further prioritize original content and reduce the reach of content re-uploaded from other creators without adding anything of your own". YouTube warns against "minor technical edits or template-based changes simply to alter a video". — [YouTube Community post, Oct 1 2026](https://support.google.com/youtube/blog/470890423?hl=en)
- VERIFIED (Rene Ritchie, YouTube Creator Liaison): added value must be more than "VO descriptions of what's happening on screen, minor technical edits, or template-based bulk changes." Also: "If your channel was previously aggregating or re-uploading and you shift towards original content, the recommendation system will re-evaluate reach." — [Search Engine Journal, Oct 1 2026](https://www.searchenginejournal.com/youtube-original-shorts-reposted-clips-reach/591774)
- VERIFIED: Shorts can be up to 3 minutes long (square or vertical videos, since Oct 15, 2024). — [YouTube Help](https://support.google.com/youtube/answer/10059070?hl=en-GB); date via [OutlierKit](https://outlierkit.com/resources/youtube-shorts-algorithm)
- VERIFIED: viewers find Shorts in the Shorts tab/feed, search, Home, channel pages, Subscriptions and notifications. YouTube does not describe hashtags as a ranking factor. — [Creativital summary of YouTube Help](https://creativital.space/blog/youtube-shorts-algorithm)
- UNVERIFIED (2026 changelog, secondary): the dislike button was removed from the Shorts player (Jun 25, 2026) and custom thumbnail uploads for Shorts arrived (Jul 2026). — [OutlierKit](https://outlierkit.com/resources/youtube-shorts-algorithm)

**Early vs late performance (creator data)**
- UNVERIFIED: in 160 Shorts tracked from day 7 to day 30, the median Short already had 80.7% of its day-30 views by day 7, yet 21.3% at least doubled after week one (11 tripled, 5 grew five-fold). — [OverseerOS, Oct 2026](https://www.overseeros.com/blog/youtube-shorts-views-after-7-days)
- UNVERIFIED: in 9,982 Shorts older than 30 days, those with under 1,000 views gained a median of 1 more view over about 8 days, while Shorts with 1M+ views gained a median of 60k+. Late growth mostly goes to Shorts that already performed. — [OverseerOS, Nov 2026](https://www.overseeros.com/blog/do-youtube-shorts-get-views-after-30-days)
- UNVERIFIED, conflicting: Socialinsider (9.8M brand Shorts, 2025) reports average views spiking at days 5-10, dipping, then peaking again at days 25-30. — [Socialinsider](https://www.socialinsider.io/blog/how-long-does-it-take-for-yt-shorts-to-get-views)
- UNVERIFIED: Metricool's 2026 study says 83% of interactions arrive in the first 10 days. — [Metricool YouTube Study 2026 PDF](https://metricool.com/wp-content/uploads/youtube-study-2026-EN.pdf)

**Posting frequency (Shorts)**
- VERIFIED: YouTube's analyses found growth in views "is not correlated with time between uploads". One under-performing video doesn't hurt the channel. What hurts is viewers no longer watching most of your videos when they are recommended. — [YouTube Help: Performance FAQ](https://support.google.com/youtube/answer/141805)
- UNVERIFIED: Metricool (799,718 videos, 2026) found the best per-Short performance at 2-4 Shorts a week. Channels posting about 5 Shorts a month had long-form videos averaging 46% more views. Channels posting 35+ Shorts a month fell back to the no-Shorts level. Correlational. — [PostEase summary of Metricool](https://postease.co/blog/youtube-shorts-strategy-explained); [Metricool PDF](https://metricool.com/wp-content/uploads/youtube-study-2026-EN.pdf)
- UNVERIFIED: vidIQ (10.2M channels) found channels posting 12+ times a month grew views fastest, with no decline as frequency rose. Correlational. — [Umbrella Creators summary](https://umbrellacreators.com/answers/how-often-should-i-upload-to-youtube-2026); [Glock Media](https://www.glockmedia.com/Glock-Media-Blog/how-often-should-you-post-on-youtube-and-tiktok)
- UNVERIFIED: Metricool's 2026 study reports the average Short is watched for about 16 seconds (down about 67% year on year) and that Shorts with hashtags got about 10% fewer views but about 9% more engagement. — [PostEase](https://postease.co/blog/youtube-shorts-strategy-explained)

### Inferences
- About 120 uploads a month per channel (~360 across the 3 channels) is far above the 2-4/week range where per-Short performance peaked in Metricool's data. The volume isn't penalised by ranking itself (VERIFIED: no frequency threshold), but each weak Short spends seed-audience tests. More importantly, near-identical template output is exactly what the spam and inauthentic-content policies target (section 7). Fewer, more varied Shorts look safer and probably earn more.
- Don't delete under-performers to "clean up" the channel. The only official guidance says delete-and-repost can look like spam, and an under-performer doesn't hurt the channel. Better to leave it, learn from it and improve the next one.
- Original AI-written stories are not "re-uploads", so the Oct 2026 originality ranking should not hit them directly. The narrower risk is that "template-based bulk changes" also describes mass-produced story channels.

### Gaps
- No official statement on how long the seed test lasts (first hour vs 48 hours), or on how Shorts search ranking works beyond titles and topic relevance.
- No official numeric threshold for Stayed to watch or APV.

---

## 2. YouTube long-form ranking

### Takeaway
Long-form recommendations weigh clicks, absolute watch time (relative watch time matters more for short videos), likes/dislikes, surveys ("valued watch time") and per-viewer fit. YouTube's only published CTR benchmark: half of channels and videos fall between 2% and 10%. Publish time and upload gaps are officially not long-term factors.

### Cited Findings
- VERIFIED: "Half of all channels and videos on YouTube have an impressions CTR that can range between 2% and 10%." New videos or channels, or videos under 100 views, can range wider. CTR is naturally lower when a video gets lots of Home impressions. — [YouTube Help: Impressions & CTR FAQs](https://support.google.com/youtube/answer/7628154)
- VERIFIED: YouTube ranks each video "against all the other videos a viewer might watch", so a video can have high CTR and AVD yet few impressions. — same source
- VERIFIED: "Our discovery system uses absolute and relative watch time as signals... relative watch time is more important for short videos and absolute watch time is more important for longer videos." — [YouTube Help: Performance FAQ](https://support.google.com/youtube/answer/141805)
- VERIFIED: "Publish time is not known to impact a video's long-term performance." Posting when your audience is active can help early viewership only. YouTube "found no correlation between break length and changes in views". — same source
- VERIFIED: YouTube describes clickbait as "high CTR but low average view duration and lower than expected Impressions". — quoted in [Topfluencers](https://topfluencers.co/blog/youtube-analytics-metrics-explained)
- VERIFIED: satisfaction surveys feed "valued watchtime" (Cristos Goodrow, YouTube Blog, 2021). — summarised by [Creativital](https://creativital.space/blog/youtube-shorts-algorithm)
- VERIFIED: viewer definitions: new, casual (watched at least once a month for 1-5 months of the past year), regular (6+ months), returning. Under 1% regular viewers is common for Shorts-heavy channels. — YouTube Help as quoted by [Topfluencers](https://topfluencers.co/blog/youtube-analytics-metrics-explained)
- VERIFIED: the retention report compares a video with all YouTube videos of similar length, and its "typical retention" line compares it with your own 10 latest videos of similar length. — [Topfluencers](https://topfluencers.co/blog/youtube-analytics-metrics-explained) quoting YouTube Help
- UNVERIFIED: in a 13-channel 2026 review, median CTR was 4.8% (Home 5.8%, Search 5.4%, Suggested 3.5%). Returning viewers clicked about 1.36x more often than new viewers. — [Koch Consulting](https://kochconsulting.co/blog/what-is-a-good-youtube-ctr)
- UNVERIFIED: Metricool 2026 found long-form views up 76% year on year but engagement down 45% and ad impressions down 51%. Best per-video long-form results came at 2-4 videos a week, and above 7 a week monthly views fell. — [Tubefilter](https://www.tubefilter.com/2026/08/03/youtube-shorts-long-form-study-metricool); [Glock Media](https://www.glockmedia.com/Glock-Media-Blog/how-often-should-you-post-on-youtube-and-tiktok)
- UNVERIFIED: vidIQ puts a good APV for 6-9 minute long-form at about 30%. Its own Shorts averaged 73.6% APV. — [VidPal citing vidIQ](https://www.vidpal.ai/blog/good-retention-rate-for-youtube-shorts-benchmarks-2026)

### Inferences
- Long-form story compilations (e.g., 10-20 minute multi-story videos) earn far more per view than Shorts (see RPM in section 6). For them, absolute watch time and CTR are the levers. Judge CTR by traffic source, not against one global number.

### Gaps
- No official browse-vs-suggested benchmarks. No official numeric AVD target.

---

## 3. Instagram Reels ranking

### Takeaway
Mosseri names watch time, likes and sends (DM shares) as the top three signals: sends matter slightly more for non-followers, likes for followers. Reels are tested on small non-follower groups and widened in stages. Unoriginal or watermarked content, Reels over 3 minutes, and accounts flagged as aggregators lose recommendation eligibility (followers can still see their posts). An account flagged as unoriginal recovers when "most"/"a significant percentage" of its posts in a rolling 30-day window are original. It loses access to Trial Reels while flagged and can appeal through Account Status.

### Cited Findings
**Signals**
- VERIFIED (Adam Mosseri, Jan 21 2025): "the top three signals that matter most for ranking are watch time, likes and sends... pay close attention to average watch time, likes per reach, and sends per reach... likes are slightly more important for connected content, and sends are slightly more important for unconnected content." — [Mosseri on Instagram](https://www.instagram.com/reel/DFFyRp-pINJ/); [Facebook mirror](https://www.facebook.com/adam/videos/im-going-to-break-down-how-ranking-works-in-instagram-in-a-series-of-videos-in-a/933200272236175)
- VERIFIED (Mosseri, Oct 23 2026 Stories AMA): "We actually focus a lot more on finding reels and photos that you might send to a friend than you would post to everybody or comment on." — quoted by [Zoomsphere](https://www.zoomsphere.com/blog/instagram-algorithm-2026-what-actually-gets-reach) (secondary transcript)
- VERIFIED (Mosseri ranking series, Sep 2025): beyond engagement, ranking also values "originality, recency, breaking content". — [Mosseri Facebook video list](https://www.facebook.com/adam/videos/im-going-to-break-down-how-ranking-works-in-instagram-in-a-series-of-videos-in-a/933200272236175)
- VERIFIED: Reels ranking predicts how likely you are to reshare, watch to the end, like, and visit the audio page. Signals are your activity, your history with the poster, information about the reel, and information about the poster. Watermarked, low-resolution, muted, bordered, majority-text or already-posted Reels are made less visible. — [Instagram Ranking Explained (2023)](https://about.instagram.com/blog/announcements/instagram-ranking-explained)
- VERIFIED: distribution to non-followers is staged: first "a small audience", then the best performers go to a wider audience, and so on. Signals include watch time, retention, shares, likes and comments, plus audience-matching. — [Instagram for Creators, Feb 26 2025](https://creators.instagram.com/blog/helping-creators-of-all-sizes-break-through)
- VERIFIED (Creators FAQ): make the first 3 seconds engaging; reply to comments within the first 7 days; trending audio can affect distribution; "Ditch the watermark"; don't share unoriginal content; "We recommend videos to unconnected audiences that are 3 minutes or less." — [Instagram Creators FAQ](https://creators.instagram.com/faq)

**Originality / unoriginal flag**
- VERIFIED: original content guidelines: "If your account primarily posts unoriginal reels, photos or carousels that you didn't create or edit in a material way, your account may not be seen in recommendations to new audiences... you can become eligible again when a significant percentage of your recently posted reels, photos and carousels are considered original in a 30-day period. This is calculated on a rolling basis." Appeals go through Account Status. Following-feed distribution is not affected. — [Instagram Original Content Guidelines](https://creators.instagram.com/original-content-guidelines)
- VERIFIED (Apr 30 2026): aggregator rules extended from Reels to photos and carousels. An ineligible account "can become eligible again when most of their recently posted photos, carousels, and reels are considered original in a 30-day period." Remedy: "remove the content in question or appeal". 75% of US recommendations now come from original posts. — [Instagram for Creators: Rewarding original creators](http://creators.instagram.com/blog/rewarding-original-creators-on-instagram/)
- VERIFIED: if an account is not eligible for recommendations, "none of your content will be recommended". Professional accounts can check eligibility in Account Status. — [Instagram Help: Recommendation eligibility](https://help.instagram.com/653964212890722)
- UNVERIFIED (secondary summary of the 2024 rule): accounts that repost others' content 10+ times in 30 days are removed from recommendations. — [Zoomsphere](https://www.zoomsphere.com/blog/instagram-algorithm-2026-what-actually-gets-reach); [Kontentino](https://www.kontentino.com/blog/does-scheduling-instagram-posts-hurt-reach/)
- VERIFIED: other apps' watermarks reduce reach (Instagram has said so in at least seven places since Feb 2021). Your own logo is fine (Mosseri, Oct 2024: "What we try to do is not recommend Reels with logos from other apps, but if it's your own logo, don't worry about it."). — [Social Media Today](https://www.socialmediatoday.com/news/instagram-clarifies-that-including-your-own-logo-on-a-reel-is-ok/730852); [Aubrium list](https://aubrium.com/blog/watermark-penalty)
- VERIFIED (Mosseri, Oct 30 2026, secondary transcript): "We don't demote content for being created with other apps other than ours" (CapCut etc. is fine without a watermark). Removing a post "is not going to affect the reach of anything else you post." — [Zoomsphere](https://www.zoomsphere.com/blog/instagram-algorithm-2026-what-actually-gets-reach)

**Trial Reels**
- VERIFIED: Trial Reels go to non-followers first and stay off the profile grid until shared to everyone. Eligibility: public account plus 200 followers (professional) or 1,000 (personal). "If your public account is ineligible to appear in recommendations, you will also lose access to trial reels." Insights arrive within 24 hours. Trials "are evaluated independently... and don't affect the performance or ranking of your standard Reels". Reach may be limited "if Instagram detects that you've previously shared the same content". — [Instagram Help: About trial reels](https://help.instagram.com/1013292530224018?locale=en_GB)
- UNVERIFIED (secondary): the Content Publishing API has accepted trial reel settings since Dec 3, 2025, and scheduling trial reels was announced in Apr 2026. — [Editorop](https://editorop.com/blog/instagram-trial-reels)
- VERIFIED (Mosseri, via Buffer Feb 2025): a trial "is going to get less reach, almost always", so compare trials only with other trials. — [Hookstudio citing Buffer](https://www.hookstudio.ai/guides/instagram-trial-reels)

**Frequency / scheduling**
- VERIFIED (Mosseri, Jan 20 2025): "Prioritize quality over quantity, but in general, the more you post the more people you'll reach." Use Trial Reels to ramp up. — [Mosseri reel](https://www.instagram.com/reel/DFDVhsivBGa/)
- VERIFIED (Mosseri AMAs Mar 2025, third-party transcript): posting frequency "can affect your reach, but it isn't the most important thing". Posting "nine things in a day" can frustrate followers. Not posting for months hurts because ranking has no recent data. A second Reel "should not affect" a Reel that is taking off. Schedulers "will not affect your reach one way or the other" (repeated Mar 2026, Aug 2026 and Oct 23 2026: "I schedule posts all the time"). — [Luan Wise transcript](https://www.luanwise.co.uk/mosseri-ask-me-anything-instagram-updates-march2025); [Kontentino](https://www.kontentino.com/blog/does-scheduling-instagram-posts-hurt-reach/); [Zoomsphere](https://www.zoomsphere.com/blog/instagram-algorithm-2026-what-actually-gets-reach)
- UNVERIFIED (secondary citing Meta developer docs): the Content Publishing API allows 100 API-published posts per account per 24 hours. — [InstantDM](https://instantdm.com/blog/how-often-to-post-on-instagram)
- UNVERIFIED: Buffer (2.1M posts) found the biggest jump going from 1-2 posts a week to 3-5. Weeks with no posts fell below the account's normal growth. — [InstantDM summary of Buffer](https://instantdm.com/blog/how-often-to-post-on-instagram)

### Inferences
- For the flagged IG account: (1) check Account Status. (2) Delete or archive anything not wholly original: reposts, clips with another app's watermark, and probably exact duplicates of what is posted elsewhere on Instagram. Instagram says already-posted content is made less visible. (3) Post only original, clean-export Reels for at least 30 rolling days. (4) Appeal if the content was original. (5) Trial Reels are unavailable until eligibility returns. Note that "minor edits" such as adding captions or changing speed don't count as material edits.
- TTS stories over stock/AI visuals, uploaded identically across many accounts, could be what triggered the flag. Instagram's originality check is about who created the work, so the same video on IG and YT is not itself "unoriginal" on IG. A video already on Instagram (e.g., posted to a second IG account) is.

### Gaps
- Instagram doesn't say what share of posts counts as "most/significant" or how long re-evaluation takes after 30 days. No official guidance on AI-voice content specifically in IG originality rules.

---

## 4. Posting time for US audiences from India; frequency; batch vs spaced

### Takeaway
Both platforms officially say timing isn't a long-term ranking factor (YouTube) or that scheduling doesn't affect reach (Instagram). Third-party studies disagree sharply on the "best time" for Shorts. Converted to India time, US evening and morning windows fall at roughly 3:30-9:30 AM IST (US evening) and 6:30-9:30 PM IST (US morning).

### Cited Findings
- VERIFIED: YouTube: "Publish time is not known to impact a video's long-term performance." — [YouTube Help](https://support.google.com/youtube/answer/141805). Sherman on Shorts: time of day is "not something that we think about optimizing for". — [OutlierKit](https://outlierkit.com/resources/youtube-shorts-algorithm)
- VERIFIED: YouTube API daily quotas reset at midnight Pacific Time. — [YouTube Data API Quota Calculator](https://developers.google.com/youtube/data/determine_quota_cost?hl=en)
- UNVERIFIED: Buffer (1.8M videos, Jul 2026): best Shorts slots Friday 4, 6 and 7 PM; Shorts peak 6-11 PM; best long-form slot Sunday 10 AM; publish long-form 1-2 hours before the audience peak. Times are local to the poster. — [Buffer](https://buffer.com/resources/best-time-to-post-on-youtube)
- UNVERIFIED, conflicting: YoTrends (27,344 Shorts, 945 US channels, Sep-Dec 2026, each Short compared with its own channel): best 10 PM-11 AM ET (54% beat the channel median vs 50% average; 10 PM ET peak at 59.9%); worst 1-6 PM ET (47%), which is also when 36.1% of Shorts are posted; Saturday best. "Timing moves the odds by a few points." — [YoTrends](https://yotrends.ai/en/best-time-to-post-youtube-shorts/)
- UNVERIFIED, conflicting: FeedHive (8,000 Shorts): 8 AM-noon +18% and 2-4 PM +24% vs typical; late night -20%. Iconosquare (88k videos): "Shorts show no clear pattern". — [FeedHive](https://www.feedhive.com/blog/best-time-to-post-on-youtube); [Iconosquare](https://www.iconosquare.com/blog/best-time-to-post-on-youtube)
- UNVERIFIED: Instagram: Sociality (335k posts) found Reels posted 8 PM-midnight beat the account's typical Reel 52.9% of the time (Sunday 8 PM-midnight 58.9%). Other studies (Buffer, Sprout, Hootsuite, Later, SocialPilot) disagree widely. — [Sociality](https://sociality.io/blog/best-time-to-post-on-instagram); [inDM comparison](https://indm.social/blog/best-time-to-post-on-instagram)

### Inferences (IST conversion, arithmetic)
- In December (US on standard time): IST = ET + 10h30m = PT + 13h30m. During US daylight time (2nd Sunday of March to 1st Sunday of November): IST = ET + 9h30m = PT + 12h30m.
  - 7 PM ET → 5:30 AM IST (winter) / 4:30 AM IST (summer)
  - 10 PM ET → 8:30 AM IST (winter) / 7:30 AM IST (summer)
  - 8 AM ET → 6:30 PM IST (winter) / 5:30 PM IST (summer)
  - 11 AM ET → 9:30 PM IST (winter) / 8:30 PM IST (summer)
  - The weak 1-6 PM ET window = 11:30 PM-4:30 AM IST (winter).
  - YouTube quota reset at midnight PT = 1:30 PM IST (winter) / 12:30 PM IST (summer).
- Since timing is officially not a long-term factor, its main value is giving the seed test a US-heavy audience in the early hours. Spacing uploads (e.g., 2-4 hours apart within the US 6 AM-11 PM ET window) is a reasonable hedge, but no data or official source shows batch uploading is penalised. Scheduled API uploads with `status.publishAt` work even from unaudited projects (section 8).

### Gaps
- No official data on whether upload time affects the geographic mix of a Short's seed audience.

---

## 5. Analytics to read and benchmarks

### Takeaway
Shorts: read Stayed to watch first (the hook), then APV/retention (the body), engaged views vs views, traffic source and audience geography. Creator rules of thumb: under 60% stayed rarely works, 70-80% works, 80-90% is breakout. APV of 80-90%+ for Shorts under 35 seconds (over 100% means loops). All UNVERIFIED. YouTube says to compare against your own typical performance. Instagram: skip rate (share leaving in the first 3 seconds), average watch time, and shares/likes per reach.

### Cited Findings
- VERIFIED: YouTube publishes no "good" Stayed-to-watch value. — [Prepublish](https://prepublish.ai/blog/viewed-vs-swiped-away-youtube-shorts); [Creativital](https://creativital.space/blog/youtube-shorts-algorithm)
- UNVERIFIED: Paddy Galloway (3.3B views studied, 2023): Shorts under 60% viewed-vs-swiped "rarely performed well". The best were typically 70-90%. — [Paddy Galloway on X](https://x.com/PaddyG96/status/1646898368495382528)
- UNVERIFIED: 1of10 community ranges: stayed 70-79% "working", 80%+ "strong". APV for Shorts under 35 s: 80-90% working, 90%+ strong (looping past 100%). APV for 60 s+: 60-75% working, 75%+ strong. Likes per view 3-5%. — [1of10](https://1of10.com/blog/youtube-shorts-analytics/)
- UNVERIFIED: one 500-subscriber channel (60 Shorts): 70-80% stayed gave a median of 9,258 views vs 1,065 for under 40%. APV over 110% gave a median of 16,359. — [VadayVerse](https://vadayverse.com/blog/youtube-shorts-swipe-rate)
- VERIFIED: AVD and APV are computed only over engaged views ("among those who stayed to watch"). — YouTube Help quoted by [Topfluencers](https://topfluencers.co/blog/youtube-analytics-metrics-explained)
- VERIFIED: RPM is calculated per 1,000 engaged views. — [YouTube Help: ad revenue analytics](https://support.google.com/youtube/answer/9314357?hl=en)
- VERIFIED (Meta developer docs): Instagram `reels_skip_rate` = views that skipped in the first 3 seconds ÷ initial views. Marked "estimated and in development". Replaced View Rate in Aug 2025, with a retention chart added alongside. — [CreatorTribune citing Meta docs](https://creatortribune.com/instagram-skip-rate/); [Meta Insights reference](https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/insights)
- UNVERIFIED: average Reels skip rate was 60.5-65.5% across follower tiers (Socialinsider, 140k business Reels, H1 2026). Reels that doubled their usual views had a median skip rate of 45% or lower, the top 10% at 31% or lower, but skip rate alone barely predicted performance. Average watch time of breakout Reels: about 8-11 s for ~30 s Reels, 13-17 s for 30-60 s, about 18 s for 60-90 s. — [CreatorTribune](https://creatortribune.com/instagram-skip-rate/); [OwlStat citing heyDominik](https://owlstat.io/blog/instagram-reels-analytics)
- VERIFIED: Instagram Help: Views count every start or replay. Average watch time = total watch time ÷ first plays. Reel insights are available for 2 years. — [Instagram Help](https://help.instagram.com/202865988324236/) via [Editorop](https://editorop.com/blog/instagram-trial-reels)

### Inferences (using retention to fix scripts)
- Low Stayed to watch or high skip rate: the first frame or first line failed. Rewrite the hook (open on the conflict or payoff line of the Reddit story, no slow title card, no black or fade-in first frame).
- Good stayed but low APV: the body sags. Find the steepest drop on the retention graph and cut the setup or exposition at that timestamp.
- APV under 100%: endings that loop back into the opening line can push it past 100%.
- Compare each Short with the channel's median of the last 10-20 Shorts, never with old view counts from before Mar 2025 or Aug 2026. Use engaged views for those comparisons.

### Gaps
- No official benchmarks from either platform.

---

## 6. Audience geography: tilting toward US; does channel country affect RPM?

### Takeaway
Channel country sets YPP eligibility (and works alongside tax info). Earnings follow where viewers are. US Shorts RPM is roughly 40x India's in third-party data. YouTube says location settings aren't used for recommendations, so geography is driven by language, topics, cultural references and who engages in the seed test.

### Cited Findings
- VERIFIED: "Eligibility for the YouTube Partner Program is based on the country/region setting you choose here." The setting is not described as affecting audience or reach. — [YouTube Help: Manage channel settings](https://support.google.com/youtube/answer/2976814?hl=en)
- UNVERIFIED (secondary paraphrase, primary not retrieved): YouTube says channel location settings aren't used to decide how videos are recommended. — [PlacementGraph](https://www.placementgraph.com/resources/youtube-channel-country)
- VERIFIED: all YPP creators must submit US tax info. Non-US creators face 0-30% withholding on earnings from US viewers, depending on tax treaty status. Without tax info, 24% of worldwide earnings may be withheld. This shows earnings are tracked by viewer country. — [YouTube Help: US tax requirements](https://support.google.com/youtube/answer/10391362?hl=en)
- UNVERIFIED: Shorts revenue is pooled per viewer country. AIR Media-Tech 2025 Shorts RPM averages: US $0.328, UK $0.166, Canada $0.165, Germany $0.163, India $0.008 per 1,000 views. — [Rushilo](https://rushilo.com/blog/youtube-shorts-rpm-by-country)

### Inferences
- Setting the channel country to the US when the creator lives in India would misstate residence (YPP terms require living in an eligible country) and doesn't change RPM. Keep it India and submit a W-8BEN to claim the India-US treaty rate.
- To tilt toward the US: US English spelling and idioms in titles and voice, US settings (dollars, US places, US workplace, school and family norms), a US-accented TTS voice, posting during US waking hours, and checking Audience → Geography in Studio.

### Gaps
- No official YouTube statement directly saying "channel country doesn't change RPM". The conclusion rests on how the revenue pools and tax withholding work.

---

## 7. Multi-channel rules: one Google account, spam/mass-produced policy, AI content

### Takeaway
Running 3 channels from one Google account is explicitly supported (up to 100 Brand Account channels). The real risk is policy: the Spam policy (Community Guidelines, which can lead to removal or termination) and the "inauthentic content" monetisation policy (renamed Jul 15, 2025) both name AI-narrated, templated story channels as examples of violations.

### Cited Findings
- VERIFIED: "You can manage up to 100 channels from one Google Account." You can only use one channel at a time. — [YouTube Help: Switch channels](https://support.google.com/youtube/answer/3046356?co=GENIE.Platform%3DDesktop&hl=en). Each Brand Account holds one channel. — [YouTube Help: Manage channels](https://support.google.com/youtube/answer/4642409?hl=en)
- UNVERIFIED (secondary quoting YouTube Help): "a phone number can only be associated with 2 channels per year" for verification. Several channels can share one AdSense for YouTube account (only one AdSense account per payee). — [Abondy](https://abondy.app/guides/how-many-youtube-channels-can-you-have)
- VERIFIED: the Spam policy applies to "coordinated networks of channels". It prohibits "Automated or synthetic mass-production: Using automated tools or AI to churn out high volumes of similar content with minimal changes... we don't allow use of these tools to flood our platform with repetitive content." Example: "Channels that use the exact same background music and repetitive AI generated imagery across many videos, with each video reading out an AI-generated script." Consequence: suspended monetisation or channel/account termination. — [YouTube Help: Spam policy](https://support.google.com/youtube/answer/2801973)
- VERIFIED: Jul 15, 2025, "repetitious content" was renamed "inauthentic content" and clarified to include "repetitive or mass-produced" content. Content must "Not be mass-produced, generic, repetitive, or manipulative". Reviewers look at the main theme, most viewed, newest, biggest watch time share, metadata and About section. — [YouTube Help: Channel monetization policies](https://support.google.com/youtube/answer/1311392)
- VERIFIED (TeamYouTube, Jul 10 2025): mass-produced examples include "A channel that uploads narrated stories with only superficial differences between them" and "slideshows that all have the same narration". "Channels that use AI in their content remain eligible to monetize", and realistic altered or synthetic content must be disclosed. — [YouTube Community: YPP policy response](https://support.google.com/youtube/blog/356734251/response-to-creator-questions-july-2025?hl=en)
- VERIFIED (secondary quoting the policy page): allowed: "Same intro and outro for your videos, but the bulk of your content is different". Recurring-character series where each video has its own storyline are fine. — [CreatorWarden](https://creatorwarden.com/guide/inauthentic-content)
- VERIFIED: YPP changes from Feb 1, 2027: Shorts ad/Premium revenue requires maintaining 10M qualified Shorts views in the last 90 days, checked monthly. New YPP applicants need 8,000 qualified watch hours in 365 days or 20M qualified Shorts views in 90 days (existing members are not removed). Inactive channels get a 90-day window to reach 1,000 hours or 1M Shorts views. New Shorts incentive programmes include (Oct 15, 2026) a guaranteed monthly bonus for consistent Shorts uploads for eligible YPP creators. — [YouTube Blog Aug 10 2026](https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn); [YouTube Community post](https://support.google.com/youtube/blog/451804019/updates-to-the-youtube-partner-program-new-earning-opportunities-changes-to-eligibility?hl=en-AU)
- VERIFIED (current, before Feb 2027): ad revenue needs 1,000 subscribers plus 4,000 watch hours in 365 days or 10M Shorts views in 90 days. — [YouTube Help: How to earn money](https://support.google.com/youtube/answer/72857?hl=en)

### Inferences
- Three channels uploading about 12 near-identical TTS story Shorts a day, with the same voice, music and visual template, matches YouTube's own spam example almost word for word. Because the policy covers "coordinated networks of channels", one enforcement action could reach all three linked channels. Ways to lower the risk: give each channel a distinct format, voice, visual style and story structure; vary music and visuals per video; cut volume; add real editorial value (original writing, characters, series arcs); and disclose realistic synthetic content where required.
- The Feb 2027 Shorts threshold (10M qualified views in 90 days per channel) means splitting effort across 3 small channels may leave all of them below the Shorts revenue line. Concentrating effort, or leaning on long-form, may pay more.

### Gaps
- No official statement on whether YouTube links enforcement across channels sharing a Google account, beyond "coordinated networks" in the Spam policy and the circumvention clauses in termination policy (not retrieved here).

---

## 8. YouTube Data API: quota, audit, private-lock, OAuth Testing 7-day tokens

### Takeaway
As of Dec 2026, uploads cost 1 unit each in their own bucket of 100 uploads/day per project. Unaudited projects can now upload public or scheduled videos (the 2020 private-lock was reversed Nov 2, 2026). An OAuth app left in "Testing" gets refresh tokens that expire after 7 days. Personal-use apps (under 100 users) don't need verification, but a "Testing" app keeps the 7-day expiry.

### Cited Findings
- VERIFIED: default quota: 100 `search.list` calls, 100 `videos.insert` calls, and 10,000 units/day for all other endpoints combined. Quota reset is at midnight PT. More quota requires a compliance audit. — [Quota and Compliance Audits](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits); [Quota Calculator](https://developers.google.com/youtube/data/determine_quota_cost?hl=en)
- VERIFIED: Dec 4, 2025, upload cost dropped from about 1,600 to about 100 units. Jun 1, 2026, separate quota buckets for `videos.insert` and `search.list`. — [Revision History](https://developers.google.com/youtube/data/revision_history)
- VERIFIED: Nov 2, 2026: "Videos uploaded through the videos.insert method from unverified API projects are no longer restricted to private viewing mode. This change reverses the policy announced on July 28, 2020." `privacyStatus` defaults to public. — [Revision History](https://developers.google.com/youtube/data/revision_history); [videos.insert reference](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert?x=20261026)
- VERIFIED (Google staff on Issue Tracker): an unaudited project can schedule releases with `status.publishAt`. Audits are still needed for quota extensions. Some older doc pages are stale. — [Issue 572863050](https://issuetracker.google.com/issues/572863050); [Issue 572902667](https://issuetracker.google.com/issues/572902667)
- VERIFIED: "A Google Cloud Platform project with an OAuth consent screen configured for an external user type and a publishing status of 'Testing' is issued a refresh token expiring in 7 days" (unless only basic identity scopes are requested). Limit of 100 refresh tokens per Google Account per client ID, after which the oldest is silently invalidated. — [Google OAuth 2.0 docs](https://developers.google.com/identity/protocols/oauth2)
- VERIFIED: Testing status allows at most 100 test users. Published but unverified apps that request sensitive or restricted scopes show an unverified-app warning and have a 100-user lifetime cap. Verification is not needed for personal use (fewer than 100 users) or for dev/testing projects. — [OAuth app state overview](https://developers.google.com/identity/protocols/oauth2/production-readiness/overview); [When verification is not needed](https://support.google.com/cloud/answer/13464323?hl=en&ref_topic=13460882); [Sensitive scope verification](https://developers.google.com/identity/protocols/oauth2/production-readiness/sensitive-scope-verification?hl=en)

### Inferences
- 4 uploads/day × 3 channels = 12 `videos.insert` calls/day, well under 100/day, so one project is enough. Thumbnail sets (50 units each) and playlist inserts (50) come from the 10,000-unit pool.
- To stop weekly re-authorisation: switch the OAuth app's publishing status to "In production". As a personal-use app it doesn't need verification, though it shows the "unverified app" screen and has the 100-user cap. The 7-day expiry rule is tied only to "Testing" status. Or re-authorise every 7 days.
- API uploads aren't a ranking penalty in any official source. The risk lies in volume and similarity of content (section 7), not the upload method.

### Gaps
- I didn't confirm whether `youtube.upload` is classed as a sensitive or restricted scope (it is generally treated as sensitive). Not verified in this session.

---

## 9. Cross-posting: YT Shorts ↔ IG Reels, Facebook Reels, Snapchat Spotlight (TikTok banned in India)

### Takeaway
Posting the same clean (unwatermarked) file to YouTube and Instagram is fine. Instagram penalises other apps' watermarks, not cross-platform posting. IG-to-Facebook cross-posts are eligible for Facebook Content Monetization (invite-only, and India is eligible). Snapchat's Monetization Program (invite-only, India listed) is a further outlet, but Snap and Facebook have their own originality rules against templated or automated content.

### Cited Findings
- VERIFIED: Instagram makes Reels with third-party watermarks or logos less visible. Your own logo is fine. — [Social Media Today](https://www.socialmediatoday.com/news/instagram-clarifies-that-including-your-own-logo-on-a-reel-is-ok/730852); [Instagram Creators FAQ](https://creators.instagram.com/faq)
- VERIFIED: Facebook Content Monetization is invite-only. India is on the list of eligible countries. Reels must be at least 10 s, and content with under 5 s watch time doesn't qualify. Content cross-posted by a Page you don't own is excluded, but "This does not apply to content you've crossposted from Instagram." Reels mixing languages may not be eligible. — [Meta: About Content Monetization](https://www.facebook.com/business/help/1049081556813520?id=2520940424820218); [Meta: Country availability](https://www.facebook.com/business/help/267128784014981)
- VERIFIED: Facebook unoriginal-content crackdown (Jul 14 2025): accounts that repeatedly reuse others' content lose monetisation and get reduced distribution, and duplicate videos are demoted. "You can share the same content across any of your Pages or profiles." Adding your watermark or stitching clips is not meaningful enhancement. — [Facebook for Creators](https://creators.facebook.com/blog/combating-unoriginal-content)
- VERIFIED (Meta, Mar 13 2026): narrating what's already on screen, stitching clips, adding borders or captions, or changing speed counts as unoriginal and is deprioritised. Repeat offenders may be made non-recommendable and demonetised. — [About Meta: Rewarding original creators on Facebook](https://about.fb.com/news/2026/03/rewarding-original-creators-on-facebook)
- UNVERIFIED (secondary): "coordinated sharing and high-volume crossposting" count as inflating reach under Facebook monetisation rules. — [Distillfy](https://distillfy.com/guides/facebook-reels-monetization)
- VERIFIED: Snapchat lists India among countries eligible for payouts (Spotlight Reward Program list). — [Snapchat Support](https://help.snapchat.com/hc/en-us/articles/7012298096788-In-what-countries-and-regions-are-Snapchatters-eligible-for-a-payout). Note: the old Spotlight Submission & Revenue Terms ended Jan 31, 2025. — [Snap Spotlight terms](https://www.snap.com/terms/spotlight-terms)
- UNVERIFIED (secondary summary of Snap pages): the current Snap Monetization Program is invite-only: 50,000 followers, 15,000 hours of view time in 28 days (3,000 from Spotlight), Snap Star status, Spotlight videos of 30 s+ to earn. Snap's policy excludes "content assembled by simple automation" and "repetitive or template-based content". — [Quso](https://quso.ai/blog/snapchat-spotlight); [Clip-Short](https://www.clip-short.com/guides/snapchat-monetization)

### Inferences
- Export one master file per story with no app logos and post it natively to each platform. Don't download the YouTube copy and upload it to IG, since UI overlays or watermarks risk the penalty.
- IG-to-Facebook cross-posting is low-effort and monetisable if invited. An India-based creator qualifies, but Facebook earnings also depend on viewer location.

### Gaps
- TikTok remains banned in India. I didn't re-verify this in this session (it is the caller's premise).
