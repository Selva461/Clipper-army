# Clipper Army: how we do everything (plain version)

Version 1.23, 25 Dec 2026. This is the version for Avles to read and check. Claude follows a more detailed twin
(`RUNBOOK-machine.md`) with the exact commands and file names. Both say the same thing. If you change a step here,
Claude changes it in both.

## 1. The ground rules

- **Claude follows these steps every time.** No making it up as it goes. A step only changes when you say so.
- **If a step is missing,** Claude first checks what we already researched. If it's still unknown, it studies how the
  best creators do it (the outliers, not the average), copies the method and fits it to our setup, then writes the new
  step into both versions and tells you.
- **Your newest message always wins.** Then the hard limits below. Then this runbook. Then old notes.
- **Hard limits nobody breaks:** nothing that can get a channel banned (no other people's clips, music or footage, no
  fake engagement, no copy-paste videos), nothing illegal, nudity means skip, no paid services or card details, keys
  stay in the .env file, no phone or remote-control apps, no war videos except on Emperors at War.
- **Go crazy, with a stop line.** Every new idea aims high, has a clear "if it does worse than X by day Y, we kill it"
  line, and we run several at once.

## 2. What we have

| Channel | What it posts | Status |
|---|---|---|
| Emperors at War | **The money channel.** History battles, facts only. One wide whole-battle video a day when ready (3-5 min first, the 8-13 min film 3+ days later), 2 Shorts and 6 Reels a day, most Reels in the US evening and night (your call, 25 Dec) | Posts without asking once checks pass |
| Peak Stream | Stories stopped. Next: English "how machines work" films made the same way as the Tamil invention films | Starts after you approve the first Tamil films; no separate pilot |
| Plot Twist Daily | Stories stopped. The channel rests | Gets a new format after the Peak Stream machines films are judged |
| ChatClipIt | Rests on every platform (125 views on 46 YouTube videos, nothing left to post) | No new posts until a new format is chosen |

You gave Claude the choice of content per channel on 23 Dec, with one goal: money. Story videos already scheduled still go out. The Plot Twist Daily vs Peak Stream test ended on 24 Dec with no winner (21 videos with 5 views in total, and 19 with 3), so both stopped.

Everything runs on the laptop in `C:\clipper-army\v2`. One program (the "factory") does all the steps and keeps one
record book of every video. The dashboard "My Channels" (Desktop shortcut) shows it all and never needs a refresh.

## 3. Every day, automatically

1. Every 30 minutes while the laptop is on (and right after you log in), the factory runs once.
2. It writes new stories, turns them into videos, checks them, and schedules YouTube and Facebook uploads up to 10 days
   ahead (it was **3 days ahead** before 24 Dec), so they keep posting even when the laptop is off. Emperors
   Instagram Reels post from a small Google script that holds up to 42 Reels. Other channels' Instagram waits until the
   laptop is back on.
3. It collects the numbers for each video at 1 day, 3 days and 7 days.
3b. Once a video is live on every platform, it is saved to that channel's own Google Drive (folder "<channel> archive"
   with an index of titles, dates and links). Only when the Drive copy is checked is the video deleted from the laptop.
   Scripts, captions and thumbnails stay, so any video can be made again. There is no separate cleanup job.
4. Before Claude does any posting work, it checks the dashboard first: is there 3 days of videos queued, is anything
   stuck, has any login expired. It fixes the real cause, not a quick patch.

## 4. Finding ideas

- Stories are written by our own AI writer, never copied from Reddit.
- 70% of new stories copy the *ingredients* of our best-performing videos (setting, kind of twist, kind of villain).
  30% are wild new ideas. We never re-post or re-cut the same story, except proven winners (section 10b).
- Every story's ingredients are logged, and the same combination can't repeat within 30 stories or across channels.
  This matters because YouTube refuses to pay channels whose stories "only differ on the surface".
- Each channel has its own voice, background style and title style, so they don't look like a copy-paste network.
- When you ask for a reel script by hand, Claude uses your 2-stage method: a data pack first (5 angles, 5 hooks, 3
  key points), stop and show you, then the final script with 2 backup hooks and none of the banned robot words.

## 5. Writing a 3-minute story Short

1. The writer decides the **ending and the final twist first**, then plans the beats, then writes.
2. **The title is the first spoken line.** It has a number, a person and a strange fact, and never gives away the twist.
   Example: "My neighbor parked across my driveway for 41 days. On day 42, I found out why."
3. The story is about 2:35-3:00 long, one complete story, told as scenes with real details and short dialogue.
4. Shape: we take sides in the first 20 seconds, a twist by 25 seconds, a new question around a minute, a second twist,
   the lowest moment about two-thirds in, the hero wins by something **they** did earlier (never luck), the villain gets
   exactly what he deserved (not more), and it ends on a punchline that calls back to the start. Then it stops. No
   moral, no "part 2", no question.
5. An AI judge scores each story on 12 points (0-2 each). 18 out of 24 or more, with no zero, goes in the queue. Lower
   gets rewritten twice at most, then dropped.
6. The score measures craft, not views. Only real numbers tell us what works.

## 6. Long videos and Emperors at War

- **Since 23 Dec only Emperors makes long videos** (3-5 min whole battle first, then an 8-13 min film). The story long videos below are stopped.
- **Long videos (8-12 min, like normal animated videos; you said 20-40 min is too long)** are where the money is. Each one is a single complete story, not a playlist.
- It opens on the most intense scene, then "to understand why, let's go back...". 5-8 named chapters. A slower voice
  (150-170 words a minute). It ends by calling back to the opening.
- Peak Stream: 8-12 min drama with a different voice for each character. Plot Twist Daily: 8-12 min first-person story.
  Emperors: 10-15 min per battle, with animated maps and old paintings. ChatClipIt: no long videos.
- Every long video must be a different kind of story (YouTube stopped paying for "same situation, same outcome").
- At most 1 long video per channel per day, a full story-style description, and auto-dubbing turned on.
- **No "made with AI" line:** captions and descriptions never say how the video was made (AI voice, 3D scenes, music). The
  sources stay, and so does the AI label switch that Instagram and YouTube have in their own settings.
- **Emperors facts:** every number, name and date must come from a source listed in the description. Where old sources
  disagree, the video says so. No legends presented as fact, no gore, no modern politics. Since 23 Dec it posts without asking you once it passes the checks.
- **Easy for anyone (your rule, 22 Dec):** a person who knows no history must get it the first time. Everyday words, short
  sentences, one idea at a time with a few big words on screen, two team colours, and only the names that matter. The picture
  always shows what the voice is talking about. Simple and fun, but still true.
- **Main characters stand out (your rule, 22 Dec):** the hero and every other important person has their own armor, headwear, cape
  and horse that nobody else wears, a name tag, and a close shot when they are named. Ordinary people differ from each other too.
- **How Emperors Shorts are written (your rule, 24 Dec: "copy that strategies"):** about half of new Emperors Shorts use
  this shape, not all, because it wears out (another page's first big one got 24.6M views, its newest only 120-275K). Openings
  and titles change each time. One problem that keeps getting worse until
  it's solved, told as "If you... But... So...", 5-7 steps. Something is already going wrong in the first second. The obvious
  answer fails before the trick works. One everyday comparison, and the ending brings back the opening with a new meaning.
  About 50-70 seconds, with the picture changing every 2-3 seconds. Titles ask "How" or "Why" about the trick. We copy the
  method only, never their scripts, characters or pictures, and we never invent people or quotes. We may use our own made-up "unlucky soldier" who tries each idea first and
  fails, but he is clearly a story character, never shown as a real person from history.
  Proof so far: Shorts built this way on other channels got 10-37M views, but plain copies of that style are now getting far
  fewer views, so we use it on battles. Three test Shorts (Alesia, Zama elephants, Agincourt) are compared after 3 days with our
  question-style Shorts: if 2 of 3 do better, this stays the normal way; if none does, we drop it.
- **New Emperors look (you OK'd it on 22 Dec):** 3D cartoon armies made on your laptop, with no AI cost for each video. One command
  makes the long film and 9-10 Shorts, and it carries on by itself if the laptop was shut down.

- **Invention Shorts in Tamil, then Hindi (your idea, 24 Dec):** 3D Shorts on how everyday things were invented and what people
  fixed along the way, plus "build it at home" Shorts. Tamil first. Each film is one story file with a source for every fact, and
  the script is written in Tamil from the start, never translated. One command makes the checked video and its upload text, and it
  never posts by itself. The channel doesn't exist yet, so nothing posts until you create it. The first 10 Shorts are a test: if
  most are under 30% watched or none passes 1,000 views 3 days after the 10th, we stop.

## 6b. Your rules from 23 Dec, and Gemini as the worker

- **Posting without asking (your OK, 23 Dec).** Every video that passes our checks posts on every channel without asking you first, Emperors included. New styles are still shown to you, but posting doesn't wait. The checks and hard limits stay.
- **One click for you.** Anything you have to do in the dashboard is a single button. You never copy or run a command.
- **Every error gets fixed.** However small, every error is checked and fixed each time it shows up.
- **Focus now: Emperors at War, especially Instagram.** Its first Reel got 1,387 views and people watched about 47 seconds on average, while the story channels are getting almost no views.
- **Gemini does the bulk work, Claude is the brain.** Gemini (in its notebook "Battle Shorts worker") translates titles and writes many variations fast. Claude picks the jobs, writes the final titles and checks every fact. The free Gemini got years and sources wrong and still called them "solid", so its own label is never trusted. Gemini Pro (on the Prince Ranjan account) is used first now: it got 10 of 10 history checks right, so it does a first fact check, but Claude still checks the sources before a video.

## 7. Voice, pictures and the finished video

- Voice: Kokoro (free, on the laptop). Each channel has its own voice. Shorts are fast but natural; long videos slower.
- Instagram gets the "AI" label on every Reel automatically, because Instagram requires it for AI voices.
- Backgrounds must be fun to watch **with the sound off**, changing every 2-3 seconds.
- **New (24 Dec): pick moments people understand with the sound off and without English** (action, faces, a clear
  result). The most-viewed Shorts channels of 2026 are mostly this kind, and it helps us reach the whole world.
- Only footage we're allowed to use: Pexels, Pixabay, our own recordings, free 3D models, public-domain paintings,
  maps and our own animations. Never other people's Minecraft parkour or GTA footage.
- Story look: cartoon style, comic as backup. Every story Short opens with our title card, which is also its cover.
- Captions: one word at a time, inside the safe area, names properly capitalised.
- Before anything is queued, a checker looks at length, picture, sound level and blank frames. If it fails, the video
  is held with a reason and the cause gets fixed. We never lower the bar to let it through.
- Any brand-new style or format: Claude makes 1-3 samples and shows you before switching a channel to it.

## 8. Posting

- **YouTube:** 2 Shorts a day per story channel, spread over Asia, Europe and Americas evenings (section 8b), plus at most 1 long video. Never the same video
  on two of our channels. Each Short links to the channel's newest long video.
- **New: title and thumbnail testing.** For every long video, Claude prepares 3 titles and 3 thumbnails. YouTube's own
  "Test & compare" tool (in Studio, on a computer) shows them to different viewers and keeps the one people watch
  longest. It takes a few days to 2 weeks and doesn't work for Shorts or through the API, so it's set in Studio.
- **New: thumbnails.** In a big July 2026 study of 500 breakout videos, most top thumbnails had a face. For us that means
  a cartoon character face with a clear emotion (or one bold object for Emperors), a bright subject on a dark
  background, and at most 5 words that add to the title.
- **New: small habits copied from winning battle channels (24 Dec, a test on Emperors long videos).** One shouting face in front of the
  battle from above, with up to 3 words. Before picking a battle, Claude checks YouTube: if many small channels posted it this month
  and got few views, we skip it and pick one few people have told, with one odd trick. The video opens on the strangest moment, talks a
  bit faster, and ends by naming the next video. Chapters, a pinned comment, an end screen and a filled-in channel page go around it.
  The next 4 long videos do all of this. After 72 hours: if 2 of 4 pass 200 views and people watch at least 35%, it stays. If all four
  stay under 50 views, we change which battles we pick.
- **Instagram:** Reels up to 3 minutes, max 5 hashtags, AI label on, no "comment for part 2". Meta sometimes says
  "processing failed" but posts anyway, so the system keeps checking. ChatClipIt: only original posts for 30 days, then
  you press Review.
- **Facebook:** Reels on each channel's Page.

## 8b. Reaching the whole world (new, 21 Dec)

You changed the target from the US to the whole world. This is how every channel now reaches it:

- **Stories written for everyone.** Still in English, but plain English with no slang and no US-only things (like HOAs or Thanksgiving) unless explained. Character names come from many cultures.
- **YouTube dubbing on.** YouTube can dub our videos into 20 languages for free (Spanish, Portuguese, Hindi, Indonesian, Arabic, French and more). You or Claude switch it on once per channel in Studio. Our long videos qualify. Our fast Shorts may be "too fast to dub", so we test slower ones.
- **Our own dubs for winners.** For our best videos, Claude makes Spanish, Portuguese or Hindi voice tracks with our free voice and adds them in Studio. Viewers hear their own language automatically.
- **Translated titles and descriptions** on every YouTube upload, in 10 languages, so people see the title in their language.
- **Instagram and Facebook** have free "Meta AI translations" for Reels. We switch it on where we can.
- **Posting times cover three evenings:** Asia (about 7 PM India), Europe and the Americas. Each posting channel uses two different ones (Plot Twist Daily is resting since 23 Dec).
- **What we measure:** top countries and which audio language people watched in.
- **Honest money note:** a view from India pays much less than a view from the US, but every country's views and hours count toward YouTube paying us. More countries = faster to that line.
- **New bets:** dubbing slower Shorts, our own dubs on the top 3 videos per channel, and later maybe a channel written in Spanish, Portuguese or Hindi (you'd create that account).

## 9. Measuring

- At 1 day, 3 days and 7 days, for every video.
- For Shorts, two numbers only YouTube Studio shows: **"Shown in feed"** (did YouTube show it?) and **"Stayed to watch"**
  (did people stay? aim for 70%+). If it wasn't shown, the problem is the channel, not the video. If it was shown but
  people swiped, the opening is the problem.
- **New (24 Dec): for Shorts we judge "engaged views", how much people watched, and new subscribers, never the public
  view count alone.** Since March 2025 YouTube counts a public view every time a Short starts or replays, even for one
  second. Money and monetization use engaged views.
- For long videos: how many are still watching at 30 seconds, the average watch time (stop line 25%), and the dips.
- **New: reading the retention graph.** A drop early = the opening didn't match the title. A dip in the middle = that
  part was boring, so we cut that kind of beat in future stories. A bump = people rewatched (great, or confusing). A
  slow slide is normal, so we add a new question every 20-30 seconds. Fixes go into the *next* videos; we never
  re-upload the same one.
- You get a short report every 3 days and a weekly summary.

## 10. Learning and bets

- Before each new experiment: what we're betting on, the target, the stop line, and the day we judge it.
- Default stop line: under 30% watched, or nothing above our usual views after about 10 posts or 3 days. Killed the same
  day, lesson written down, next idea started.
- After about 20 measured videos per channel, the system learns which ingredients hold people and makes more of them.
- Running now: Emperors long videos (checked after 3 days). The Plot Twist Daily vs Peak Stream test is over: no winner, both stopped.

## 10b. Winner re-run (new, 21 Dec)

When one of our videos gets popular, we post it again on the same channel with real changes, like Cadel and Mia do with their own skits.

- **Only our own videos**, never other people's footage, and only on the same channel.
- **When:** after 3 days the video has 3x the channel's usual views and people watched it at least as long as usual.
- **Each repost changes at least 3 things:** a new opening, new hook text, a new title and caption, different music, a re-edit or new background. The story stays the same.
- **New (24 Dec): the opening, the cover and the title always change.** Changing only the title is never a repost, and we
  never copy the big channels' 20-40 identical uploads a day: that is what YouTube's spam rules target.
- **Never tricks** like speeding it up, flipping it or cropping it to fool YouTube. YouTube bans that as spam.
- **How many:** 3 reposts, at least a week apart. Reposts stay under a fifth of a channel's videos. More only if the numbers hold.
- **Stop at once** if YouTube or Instagram shows any warning, if two reposts in a row get under half the original's views, or if the channel's other videos start dropping.
- **No Butter.** Its many-accounts, "bypass shadowbans" and proxy approach is exactly what YouTube's spam rules ban.
- No reposts on ChatClipIt's Instagram while its "unoriginal" flag is on.

## 11. New channels, logins and fixing problems

- **New channel:** pick a different, high-ceiling idea, give it its own name, voice, look and avatar (you make
  illustrated avatars in Gemini), you create the account, Claude connects it and shows samples first, then 1 a day.
- **Logins:** the Google app is now "In production" (23 Dec) and stays that way. Nobody presses "Back to testing", because
  that brings back the 7-day limit. Each channel has one Google sign-in page for YouTube, Analytics and Drive. Your rule:
  sign in once, never again. You're only asked if Google has really ended a sign-in, and then it's one Login button in the
  dashboard. Whether today's sign-ins are now permanent is still being checked. Custom thumbnails need the channel phone-verified (youtube.com/verify). Instagram/Facebook share one token in
  .env; if it expires, you redo the token steps.
- **When something breaks,** Claude looks it up in the machine runbook's fix table (for example: a login expired, a
  daily upload limit hit, Meta "processing failed", stories coming out too short) and fixes the cause.
- **Code changes:** backup first, smallest complete fix, tested, no shortcuts.

## 12. Money

| Step | What it takes |
| --- | --- |
| Fan funding and Shopping | 500 subscribers + 3,000 watch hours in a year, or 3M Shorts views in 90 days |
| YouTube ads (until 31 Jan 2027) | 1,000 subscribers + 4,000 watch hours in 12 months, or 10M Shorts views in 90 days |
| YouTube ads (new channels from 1 Feb 2027) | 1,000 subscribers + 8,000 watch hours in a year, or 20M Shorts views in 90 days |
| Facebook | By invitation only, after 30 days |

- **Only long (wide) videos build watch hours.** Shorts views don't count toward the hours.
- A person at YouTube reviews the channel. Template-looking AI channels are refused, and a problem on one channel can switch money off on all of yours. That's why the weak story channels stopped.
- Emperors goal: 1,000 subscribers and 4,000 hours by 31 Jan. It's a long shot (roughly 70,000-120,000 long-video views). If missed, the hours keep counting toward 8,000 in 2027.

- Accept YouTube's new terms by 31 Jan 2027; check status around 20-25 Jan.
- When it gets close: AdSense in your PAN name, the W-8BEN tax form (15% on US earnings), bank wire.
- No one can promise views or money. The plan is to test fast and keep what the numbers prove.

## Waiting on you (updated 23 Dec)

1. Only if the dashboard shows a Login button: click it and sign in once.
2. Turn on auto-dubbing in YouTube Studio.

Done: the Google app is published (23 Dec) and Emperors at War is verified (21 Dec).

## What changed

| Date | Version | Change |
|---|---|---|
| 25 Dec 2026 | 1.23 | Captions and descriptions no longer say how the video was made |
| 25 Dec 2026 | 1.22 | Emperors Instagram back to 6 Reels a day, most in the US evening and night |
| 25 Dec 2026 | 1.21 | Emperors Instagram now 3 Reels a day instead of 6 |
| 24 Dec 2026 | 1.20 | With the laptop off, YouTube and Facebook post up to 10 days ahead and Emperors Instagram posts from a Google script |
| 24 Dec 2026 | 1.19 | Reposts always get a new opening, cover and title; Shorts judged on engaged views; pick moments that work muted and without English |
| 24 Dec 2026 | 1.18 | Plot Twist Daily vs Peak Stream test closed with no winner; Peak Stream's machines films come after the Tamil ones |
| 24 Dec 2026 | 1.17 | Small habits copied from winning battle channels, and new covers for Emperors |
| 24 Dec 2026 | 1.16 | New: Invention Shorts in Tamil (Hindi later); waits until you create the channel |
| 24 Dec 2026 | 1.15 | The problem chain is now used for about half of Emperors Shorts, with varied openings and titles, plus an optional made-up "unlucky soldier" |
| 24 Dec 2026 | 1.14 | How Emperors Shorts are written: the "If you... But... So..." problem chain, with a 3-day test |
| 23 Dec 2026 | 1.13 | ChatClipIt rests too |
| 23 Dec 2026 | 1.12 | New channel plan: Emperors is the money channel, stories stopped, Peak Stream tries machines, ChatClipIt group-chat only; money bars added |
| 23 Dec 2026 | 1.11 | Logins: Google app in production, one sign-in page per channel, sign in once |
| 23 Dec 2026 | 1.10 | Videos that pass the checks post without asking; Gemini Pro used first |
| 23 Dec 2026 | 1.9 | Section 6b: one-click rule, fix every error, Emperors focus, Gemini as the worker |
| 22 Dec 2026 | 1.8 | You OK'd the new Emperors look; the next battle is always the one with the most proven YouTube views |
| 22 Dec 2026 | 1.7 | A new battle is one short text file; your laptop makes and checks the videos without Claude |
| 22 Dec 2026 | 1.6 | Section 6: "Main characters stand out" rule |
| 22 Dec 2026 | 1.5 | Joined the two 1.4 changes below into one version |
| 22 Dec 2026 | 1.4a | Posted videos are saved to Drive, then deleted from the laptop |
| 22 Dec 2026 | 1.4b | Section 6: "Easy for anyone" rule, and the new Emperors look (waiting for your OK) |
| 21 Dec 2026 | 1.3 | New section 10b: Winner re-run |
| 21 Dec 2026 | 1.2 | Long videos shortened: stories 8-12 min, Emperors 10-15 min per battle |
| 21 Dec 2026 | 1.1 | Target is now the whole world: new section 8b |
| 20 Dec 2026 | 1.0 | First version, from all research so far, plus 3 new steps: title/thumbnail testing, thumbnail recipe, reading the retention graph |
