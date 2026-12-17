# Clipper Army

Finds the **famous, viral and funny moments** of big streamers on **Twitch, YouTube and Kick** —
the thing they said that made chat explode, the fail, the win, the reaction — learns **why** the
best human clip editors cut such moments the way they do, and cuts new ones in that style. Every
morning it leaves a folder of **ready-to-post YouTube Shorts + Instagram Reels**: two platform
versions of each clip, with a title, caption, hashtags and a credit line.

Preloaded watchlist (edit `config/streamers.json`): IShowSpeed, Kai Cenat, xQc, Adin Ross, Jynxzi,
CaseOh. Add anyone with `add-streamer`.

```
┌─────────── learn (weekly) ───────────┐      ┌──────────────── daily (autopilot) ─────────────────┐
outliers → find-stream → fetch → dna → taste  →  Moment Radar → judge → cut → render YT + IG → post pack
 Part 1      Part 2               Part 3   ↑     (crowd + streamer)  Part 4A   Part 4B   QA gate   posts/<date>/
                                           └──── retention (Part 5) + track: learn from YOUR posts ─────┘
```

---

## How it finds moments: the Moment Radar

The audience has already voted on every moment of a stream: with its chat, the clips it made and
what it rewatched. The radar reads those votes first and the streamer's own voice second, on 5 s
bins, and fuses them (`clipper/radar.py`, weights in `config/radar.json`).

| signal | what it measures | where | weight |
|---|---|---|---|
| **viewer clips** | how many viewers clipped this moment, weighted by the clips' views | Twitch (exact offset), Kick (estimated) | 3 |
| **Most Replayed** | where YouTube viewers rewatch (multiplies the score) | YouTube VODs | ×1.6 |
| **chat velocity** | unique chatters per 5 s vs this stream's last 2 min, and bigger than chance | Twitch, YouTube replays; Twitch + Kick live | 2 |
| **laughter / hype / shock** | how much the **emote mix shifts** vs this chat's own baseline (KEKW / LUL / 💀 walls, Pog / W, ??? / monkaS …) | same | 1.5 / 1 / 1 |
| **"clip it"** | chat literally asking for a clip | same | 1.5 |
| **copypasta** | one message suddenly making up much of a busy chat | same | 1 |
| **loudness** | the streamer screaming or laughing vs their last 2 min | every source | 1 |
| **viewer jump** | concurrent viewers jumping in one minute (raids ignored) | live only | 1.5 |

What this copies from existing tools, and what it adds:
- **Copied**: chat velocity against a per-channel baseline, with the clip starting well before the
  spike because chat reacts after the moment (OpusClip's chat-replay workflow, Klypra); laughter /
  hype / shock keyword groups (the VOD Highlight Analyzer userscript); merging spikes within ~20 s
  and ranking by Most Replayed (OpusClip); viewer clips as votes (Twitch's own top clips).
- **Added**:
  - The **emote shift** is measured against *this* chat's normal mix, not raw counts. A chat that
    always spams KEKW isn't always laughing, and mega-streams in slow or emote-only mode can't get any faster.
  - **Each chatter counts once per 5 s**, so a few accounts spamming can't fake a moment.
  - **Chat says what happened, audio says when**: a chat peak is pinned to the streamer's loudest
    burst in the 35 s before it (else backdated ~15 s), then to the burst's onset at 0.5 s precision.
  - **Funny quotes**: for a laugh moment, the last line said before the laugh is the quote, and the
    clip starts on the line that set it up. Without an LLM, the quote becomes the title (`Speed: "..."`).
  - **The crowd's own words go to the judge**: what chat typed most during the spike and the titles
    viewers gave their clips. These often name the moment.
  - Each candidate comes with a **type** (funny / hype / shock / sad / cringe / reaction) and
    **fame** evidence (clips, views, replay value) that ends up in `post.md`.

Then the **judge** (`skills/viral-moment-scout.md`) runs on each candidate window. That's Claude
with your rules when `ANTHROPIC_API_KEY` is set, else a heuristic. It rejects what won't hold a
stranger: inside jokes, unreadable payoffs, humiliating bystanders, slurs.

**Honest limits.**
- The weights are starting points taken from how these tools describe their methods, not
  measured on real streams. The tests use synthetic chat and audio.
- autoclip.dev claims chat density finds clippable moments at about 0.85 precision in VTuber VODs.
  That's their number for their niche, not ours.
- YouTube shows Most Replayed only once a video has enough views (one scraper's docs say 50K; not official).
- Most Replayed has about 100 segments per video, so on a 10 h VOD it points to a ~6 min region and
  the radar finds the second inside it.
- Kick VOD chat replay isn't read yet. Kick does have a chat-history endpoint; that's the next thing to add.

## Where the daily moments come from (`config/daily.json` → `sources`)

| source | how | cost |
|---|---|---|
| `crowd_clips` | Twitch/Kick top clips of the last ~30 h, merged per moment, ranked by views | cheap: API calls + one short audio window each |
| `most_replayed` | Most Replayed peaks of the streamer's recent YouTube live VODs | cheap: one metadata call + a ≤7 min audio window each |
| `vod_radar` | the full radar over a VOD (chat replay + clips + loudness) | heavy: whole VOD audio + chat; by default only for streamers the cheaper sources found nothing for, and VODs under 8 h |
| `live` | moments the live watcher already cut from its rolling buffer | free once `scout --live` runs |
| `archive` | **all-time favourites from old streams**: Twitch/Kick most-viewed clips ever; for YouTube, the streamer's most-viewed past livestreams → liked timestamp comments ("1:02:03 💀") + Most Replayed peaks | cheap: API calls (the YouTube lookup is 100 quota units, cached for a week) |
| `trending` | (off by default) clips of your streamers going viral on TikTok/IG/YouTube → original VOD + timestamp → **our own** cut | Apify credits / YouTube quota |

**Fresh first, classics on a quota.**
- Classics get `archive.per_day` slots (default 1). On quiet days they also fill the slots fresh
  moments couldn't (`fill_when_quiet`).
- Each streamer's `skip_most_viewed` (default 20) most-viewed clips are skipped. Everyone has
  reposted those, and Instagram only recommends the original among identical copies. That default
  is my guess; change it.
- Anything newer than `min_age_days` (7) belongs to the fresh sources.
- `python -m clipper archive --streamers kaicenat` lists the candidates without downloading anything.
- Kick's "all time" clip sort is assumed, not verified. If Kick rejects it, the code falls back to the last month.

Crowd, replay and trending candidates are **windows**: only their audio is downloaded to judge
them, then only the final cut window is downloaded as video. When a Twitch VOD is gone (or not
archived yet), the viewer clip itself becomes the source.

## The 10 settings that matter (`config/daily.json`)

| Key | Now | What it does |
|---|---|---|
| `streamers` | 17 keys | Who gets clipped (handles live in `config/streamers.json`). |
| `paused_streamers` | `["xqc"]` | Skipped completely, live included. |
| `clips_per_day` | 15 | Soft target. Every strong moment is made anyway, up to 25. |
| `allocation` | `"merit"` | `"merit"` = best clips win; `"cap"` = the old 3 per streamer. |
| `max_topups` | 4 | Extra runs per day (`-more1..4` folders) when the target isn't met. |
| `lookback_fallback_hours` | `[54, 78]` | Looks back 2-3 days when today has too few clips. |
| `follow_talk_s` / `max_len_s` | 45 / 90 | Clips run on to the end of the conversation, up to 90 s. |
| `angle` | `false` | The red "most-clipped" banner (off). |
| `proven` | 1M+ views, 30 days, 3 streamers a day | Famous Shorts re-cut from the source stream (uses YouTube quota). |
| `archive` | 1 a day | Old classics (the 20% "old" share). |

---

## 1. Setup — once, about 10 minutes (Windows commands; macOS/Linux in brackets)

1. **Install the tools**
   - Python 3.10+ from python.org (tick "Add to PATH")
   - ffmpeg: `winget install Gyan.FFmpeg`  [`brew install ffmpeg` / `sudo apt install ffmpeg`]
   - Deno, which yt-dlp needs for YouTube since version 2025.11.12: `winget install DenoLand.Deno` [`brew install deno`].
     Already have Node 20+? Then put `YTDLP_JS_RUNTIMES=node` in `.env` instead.
   - Optional, for long Twitch VODs: [TwitchDownloaderCLI](https://github.com/lay295/TwitchDownloader) on PATH downloads a whole VOD's chat much faster than chat-downloader (untested here).
2. **Install the project** (in this folder):
   ```
   python -m venv .venv
   .venv\Scripts\activate            [source .venv/bin/activate]
   pip install -r requirements.txt -r requirements-optional.txt
   ```
3. **Get the keys** (the wizard asks for them and hides what you type):
   | key | needed for | where |
   |---|---|---|
   | `YOUTUBE_API_KEY` | **required**: YouTube VODs, comments, Shorts stats | Google Cloud Console → enable *YouTube Data API v3* → Credentials → API key |
   | `TWITCH_CLIENT_ID` / `_SECRET` | **strongly recommended**: Twitch VODs, viewer clips (the best crowd signal), live viewer counts | dev.twitch.tv/console/apps (free) |
   | `ANTHROPIC_API_KEY` | recommended: Claude judges moments + writes hooks | console.anthropic.com |
   | `APIFY_TOKEN` | TikTok/Instagram stats (Part 1, `learn`, `track`, `trending`) | console.apify.com → Settings → Integrations |
4. **Run the wizard**: `python -m clipper setup`
   It checks your install, saves keys to `.env`, lets you add streamers, sets clips-per-day, and
   **installs the daily schedule** (Windows Task Scheduler task `ClipperArmyDaily` / cron). Your PC must be on at that time.
5. **Check the watchlist**: `python -m clipper add-streamer kaicenat --verify` (repeat per streamer). The
   handles came from public stream-stats sites, not from the platform APIs.
6. **Test it**: `python -m clipper daily --dry-run` (finds and ranks moments, prints notes), then `python -m clipper daily`.

Health check any time: `python -m clipper doctor`

## 2. Your daily 5 minutes

Open `posts/<today>/README.md`. It has a table with the streamer, the **type** (funny, hype …),
**found by** (crowd clips, Most Replayed …), the hook or quote, and QA. Each clip has a folder with:

- `youtube.mp4`, `instagram.mp4`: 1080x1920, captions burned in, hook line on top, each platform's safe zone
- `post.md`: YouTube title + description and the Instagram caption (hashtags, streamer credit), plus
  the fame evidence and **what viewers titled their own clips**
- `*.qa.json`: the QA gate (format, length, audio, black frames, hook ≤ 1.5 s, ends on the reaction)

Then:
1. Watch each clip once. If `post.md` says **"found by the radar heuristic"**, check the cut and read the quote (no Claude key = no judge).
2. **YouTube Studio** (desktop) → Upload → select the `youtube.mp4` files → paste the titles → schedule them a few hours apart.
3. **Meta Business Suite** → Create reel → `instagram.mp4` → paste the caption → schedule.

Why not fully automatic posting? Uploads through YouTube's API from an unaudited project are
locked private, and the same goes for TikTok's API until the app passes an audit. Instagram's
official API *can* post to your own account; see [Instagram auto-publish](#instagram-auto-publish-optional).

**Be first.** For famous streamers, many clip pages race for the same moment. `scout --live` cuts
a moment from the rolling buffer seconds after the radar fires, so you can post while it's still fresh.

## 3. Weekly: copy the best editors' taste

```
python -m clipper learn --top 10 --llm          # default search = your watchlist's names
```
This finds this week's outlier clips of your streamers and locates each one's original stream.
Then it downloads the viral clip plus only the matching stream window, and extracts the **Edit DNA**:
- what was kept, cut and reordered
- where the zooms, crops and inserted sounds are

With `--llm`, Claude also writes the beat-by-beat *why*. It all rolls up into
`data/taste_profile.json`, which the daily cutter uses for its hook timing and reaction hold.
Fewer than 10 studied clips = a hint, not a rule.

---

## The five parts

### Part 1: Outlier Finder: `outliers`
```
python -m clipper outliers --search "kaicenat,ishowspeed" --platforms tiktok,instagram,youtube
python -m clipper outliers --urls my_urls.txt                 # TikTok / IG Reels / Shorts / Kick clip URLs
python -m clipper outliers --input apify_export.json          # an export you already have
python -m clipper outliers --kick-channels xqc,adinross       # Kick has no hashtags: top channel clips
```
- **Plays Per Hour** = views / hours since posted. **Outlier Score** = PPH / the creator's baseline PPH (their *other* recent posts on the same platform).
- **CRAZY OUTLIER** = score > 5x. Output: `data/outliers.csv` (+ `.json`), sorted highest first.
- The baseline is the **median** by default, because one viral post drags a mean up and hides the next outlier. Use `--baseline mean` for the literal "average" formula.
- Heads-up: views pile up fastest early, so a 6-hour-old clip has an inflated PPH. Such rows get a `young` note. `views_multiple` (views / creator median views) is the age-proof cross-check.

### Part 2: Original Stream Finder: `find-stream`
```
python -m clipper find-stream --caption "IShowSpeed 98% save deletion" --creator houseofhighlights --posted-at <when the clip was posted, ISO>
python -m clipper find-stream --from-csv data/outliers.csv --top 5 --refine
```
1. Works out *which streamer* from the creator handle or a caption alias. Clip pages are rarely the streamer.
2. Lists that streamer's VODs on **YouTube, Twitch and Kick** that were live before the clip was posted (every part of a split marathon).
3. Timestamp evidence, strongest first: a VOD link in the caption → **Twitch clips** (exact `vod_offset`) → **Kick clips** (estimated) → **YouTube comments** with timestamps that mention the caption's keywords.
4. `--refine` downloads ±3 min of VOD audio and **audio-matches the clip**: the exact second, and the right VOD part.
5. Returns the stream URL, the exact timestamp, the **−30 s / +30 s window**, and a ready `yt-dlp --download-sections` command.

### Part 3: Edit DNA Extractor: `dna` (+ prompt in `prompts/edit_dna_prompt.md`)
```
python -m clipper fetch --stream data/streams/<x>.json            # downloads clip + source window
python -m clipper dna --dir data/clips/<x> --transcribe --llm
python -m clipper dna --beats examples/ishowspeed_98_save/beats.json   # timestamps only
```
- **Audio fingerprint alignment** maps every moment of the clip to stream time: kept segments, **cuts**, **reorders / cold opens / replays**, **inserted audio** (SFX, music).
- **Frame matching** (ORB + RANSAC) gives the **layout** (fit / fill / split), **zoom level** and **crop moves**.
- Outputs `edit_dna.json` / `.md`, `human_edit.edl.json` (the editor's cut, re-renderable), `prompt.md` + a contact sheet.
- **Annotated mode** (beats only) computes what timestamps can tell you and lists what needs the clip file. It never invents the rest.

### Part 4: Two skills + their runners
- `skills/viral-moment-scout.md` → `python -m clipper scout`
  ```
  python -m clipper scout --vod "https://www.twitch.tv/videos/..." --streamer "Kai Cenat" --llm
  python -m clipper scout --live --streamers kaicenat,xqc,ishowspeed --hours 6 --llm   # several live streams at once
  ```
  - **VOD**: the radar over loudness + chat replay + viewer clips + Most Replayed. Writes `moments.json` and `radar.json` (every signal, for checking).
  - **Live**: a rolling 7-minute buffer on disk plus Twitch IRC / Kick chat (authors, raids), viewer
    counts every minute and clips viewers just made every 2 minutes. Each moment is cut to
    `moment_*.mp4` seconds after it happens.
  - **Judging**: Claude with the skill as its rules returns type, quote, beats, **why it will travel**, and a one-line hook.
- `skills/short-form-clip-editor.md` → `python -m clipper cut` → `python -m clipper render`
  ```
  python -m clipper cut --beats moment.json --source source.mp4 --file-offset 03:27:38 --platform youtube --render
  ```
  - **Hook:** premise on screen by 1.5 s. For funny quotes it starts on the setup line, never the punchline.
  - **Setup:** dead air cut (audio-loudness method, as in auto-editor).
  - **Reaction:** held until it fades (max 4 s), no outro.
  - **Format:** 9:16, captions, platform safe zone, hook banner.
  - **Layouts:** `fit`, `fill` + zoom (punch-in), `split` (facecam on top; set `facecam` per streamer).

### Part 5: Retention Fixer: `retention`
```
python -m clipper retention --edl edl_v1.json --drop-at 0:04 --target instagram
python -m clipper retention --edl edl_v1.json --retention tiktok_curve.csv --source source.mp4
```
It finds the drop, finds the key beat viewers never reached, and trims setup so that beat lands
before the drop (default 0.5 s lead, a heuristic; change it with `--lead`). Then it writes an
Instagram EDL and renders it if you give the source. It never trims the stakes, payoff or reaction.

### Also
- `track --youtube @you --instagram you`: your own outliers vs your own median, plus views gained since yesterday
- `add-streamer jynxzi --twitch jynxzi --youtube @... --kick ... --aliases "jynxzi" --verify`
- `render --edl edl.json --debug-safezone` paints the UI-covered areas red, so you can check the safe zones against a real phone screenshot (the presets are approximate)

### Instagram auto-publish (optional)
Meta documents local-file uploads only for the **Instagram API with Facebook Login for Business**.
That route needs an Instagram Business/Creator account linked to a Facebook Page, a Meta app with
content-publishing permission, and a long-lived token (`IG_USER_ID`, `IG_ACCESS_TOKEN` in `.env`).
- **Test one post:** `python -m clipper publish-instagram --video posts/<day>/01_x/instagram.mp4 --caption "..." --yes`
- **Turn it on:** set `"instagram_autopublish": true` in `config/daily.json` and schedule `publish-instagram --next --yes` every few hours.

---

## Test: IShowSpeed 98% save (`python -m clipper example`)

**Verified from public reporting (Nov 2026):** Speed's GTA 6 marathon ran 52h31m on YouTube
(multistreamed to Twitch); a few minutes after the credits he overwrote a 98% save; House of
Highlights posted a clip of it.

**From you (not machine-measured):** 03:28:08 and the four beats. **Not yet confirmed:** which VOD
part 03:28:08 belongs to. `find-stream --streamer ishowspeed --timestamp 03:28:08 --clip-url <the clip> --refine`
settles it by audio once your YouTube key is in.

| part | result (from `examples/ishowspeed_98_save/output/`) |
|---|---|
| 2 | window 03:27:38 → 03:28:38, plus the download command once the VOD part is known |
| 3 | beats at 0:03.5 / 0:05.5 / 0:09.0 / 0:13.5. Hook check **FAILS**: stakes are 2.0 s late |
| 4 | auto-cut starts at 03:28:10.5 → stakes at 0:01.0, ends 2.5 s after the reaction (default until footage is measured) |
| 5 | drop at 0:04 → **trim 2.0 s** → stakes at 0:01.5 (hook passes). Your "2.1 s" = a 0.6 s lead (`--lead 0.6`) |

## Upgrade 28 Nov 2026: angle layer, safety gate, dedupe, lessons

See `CHANGELOG.md`. Short version: every clip gets a factual "why it matters" banner + chat-reacts bubbles
(originality), masked words are beeped, a nudity gate runs after each render, YouTube cuts stay <= 59 s,
repeats are caught by picture as well as sound, `python -m clipper lessons` turns your numbers into
PROVEN / REFUTED lessons, and `python -m clipper lint` (also run before every autopost) blocks bad packaging.

Round 2: `hooks`, `review`, `report`, `accounts`, `batch` commands; see `CHANGELOG.md` and `RESEARCH-MAP.md`.

## Tests
`python -m pytest -q`: 47 tests, about 4 min. They cover:
- the **Moment Radar** on synthetic chat + audio:
  - a laugh wall is typed `funny` and pinned to the audio 10 s before the chat peak
  - two-account spam and an always-KEKW chat produce no moment
  - viewer jumps right after a raid are ignored
  - clips are clustered by moment and ranked by views
  - Most Replayed peaks are found
  - the live-window offsets come out right
- the Twitch IRC (tags, raids) and Kick chat parsers
- the outlier math, the aligner (cuts, inserts, replays, music, speed-up, lossy AAC), and the stream finder against mocked API responses
- a **render → Edit DNA round trip**: a known edit is recovered
- the **archive**: all-time clips (recent and most-reposted ones skipped), old YouTube streams' liked timestamp comments merged with Most Replayed, and the daily lanes (1 classic a day; quiet days filled with classics)
- the **daily autopilot** end to end, network mocked:
  - VOD radar → cut → both renders → QA → post pack
  - viewer clips → audio-only judge window → reaction pinned at 23.0 s from the audio → video window → both renders

All test inputs are synthetic or yours. No real metrics are made up anywhere.

**Not testable from where this was built (no network access):** live Twitch / YouTube / Kick /
Apify calls, real downloads, chat replays, Whisper models, and the Instagram API. Run
`daily --dry-run` first and read the notes it prints.

## Folder structure
```
clipper/            the package (python -m clipper <command>)
  platforms/        one adapter per platform: apify_sources (TikTok/IG), youtube, twitch, kick
  radar.py          Moment Radar: crowd + streamer signals -> typed, ranked candidates
  scout.py          VOD scan + live watcher + window judge (Part 4A)
  outlier_finder.py Part 1   stream_finder.py Part 2   edit_dna.py + crop_track.py + align.py Part 3
  cutter.py + render.py + captions.py Part 4B   retention_fixer.py Part 5
  daily.py autopilot   learn.py weekly loop   track.py your stats   publish_instagram.py   admin.py setup/doctor
skills/             viral-moment-scout.md, short-form-clip-editor.md (also the LLM rules used by the code)
prompts/            edit_dna_prompt.md
config/             streamers.json (watchlist), daily.json, radar.json (weights), moment_lexicon.json (emotes + words),
                    apify_actors.json, platform_presets.json
examples/           ishowspeed_98_save/ (beats + outputs)
tests/              47 tests
data/  posts/       created at run time (git-ignored)
```
To use the skills in Claude Code, copy each into `.claude/skills/<name>/SKILL.md`.
Tune the radar for your streamers by adding their channel emotes to `config/moment_lexicon.json`.

## Platform rules that decide your reach (checked Nov 2026)
- **Instagram:** accounts that mostly post others' content without meaningful changes are no longer recommended to non-followers. Eligibility comes back when most posts in a rolling 30 days are original.
- **TikTok:** unoriginal or reproduced content with no new creative changes is ineligible for the For You feed.
- **YouTube:** reused clips can be monetized only if viewers can tell your version is meaningfully different. Mass-produced, repetitive uploads fall under its "inauthentic content" rules.

So this system always cuts from the **original stream** (never re-uploads another clip page's video
or watermark) and adds its own edit, captions, a context hook and a streamer credit. Whether that's
"enough" is the platforms' call. Adding your own commentary or voice makes it unambiguous.

**Rights and money, honestly:** clipping a famous streamer without permission can get videos
claimed or taken down. Content Rewards (formerly "Whop clipping") runs streamer campaigns that give
permission and pay per 1,000 verified views. Its own index listed a median of about $1.09 per 1K
across 707 campaigns (Nov 10, 2026), so 1M views ≈ $1K. Popularity first: post daily, check `track`,
and copy your own winners.

## Credits: ideas borrowed (no code copied)
- **Libraries used:** xenova/chat-downloader (chat replays), yt-dlp (downloads, Most Replayed heatmap, live viewer counts).
- **Moment detection:**
  - OpusClip's published agent workflows: chat-velocity spikes, Most Replayed spikes, merging spikes ~20 s apart
  - Klypra: a per-channel chat baseline, clipping live
  - the VOD Highlight Analyzer userscript: laughter / hype / shock keyword groups
  - Eklipse's write-up on why single-trigger detection fires on noise, which is why the radar fuses signals
  - autoclip.dev: chat density beats audio when the streamer is quiet
  - nirvagold/stream-clipper: TwitchDownloader chat JSON as a chat source
- **Editing:**
  - WyattBlue/auto-editor: dead air cut by loudness with a margin
  - PedroRodriguesS5/stream-clipper: a rolling live buffer and a facecam-on-top layout
  - gaur-adi/clip-studio: a quality gate before export
  - alokbaraii/streamclipper: setup → payoff → reaction with a hook in the first 2 s
  - saifk6717/ClippingShorts: one worker per live stream

## Sources
- OpusClip, chat-spike workflow: https://www.opus.pro/mcp/inspiration/clip-the-moments-your-live-chat-exploded
- OpusClip, Most Replayed workflow: https://www.opus.pro/mcp/inspiration/clip-the-exact-moments-your-viewers-rewatch-most
- Klypra (per-channel chat baseline): https://similarlabs.com/p/klypra-twitch-vod-highlights-clipper
- VOD Highlight Analyzer userscript: https://greasyfork.org/scripts/581599-vod-highlight-analyzer
- Eklipse on trigger-and-window detection: https://blog.eklipse.gg/streaming-tips/gameplay-intelligence.html
- autoclip.dev on chat density vs audio (their own numbers): https://autoclip.dev/blog/vtuber-stream-archive-mining-techniques
- Chat velocity in 10 s buckets (tutorial): https://dev.to/devil_scrapes/charting-twitch-chat-velocity-hype-curve-analysis-for-esports-vods-5fbc
- yt-dlp `heatmap` (Most Replayed) extraction: https://github.com/yt-dlp/yt-dlp/pull/7100
- Most Replayed view threshold (third-party scraper docs): https://apify.com/karamelo/youtube-most-replayed-scraper-heatmap-extractor
- Twitch clips sorted by views: https://discuss.dev.twitch.tv/t/top-clips-for-a-game-or-broadcaster-are-now-available-in-the-new-twitch-api/15393
- Twitch `vod_offset` and when it's null: https://dev.twitch.tv/docs/api/clips/
- Twitch IRC tags / commands capabilities: https://dev.twitch.tv/docs/chat/irc/
- Kick v2 channel `livestream.viewer_count` (unofficial API): https://docs.rs/kick-api/0.1.8/src/kick_api/live_chat.rs.html
- Why the most-viewed clips are often bad moments for the people in them: https://kotaku.com/twitchs-most-watched-clips-have-almost-nothing-to-do-wi-1842038158
- yt-dlp JS runtime requirement: https://github.com/yt-dlp/yt-dlp/issues/15012
- Instagram originality: https://creators.instagram.com/blog/rewarding-original-creators-on-instagram
- TikTok For You eligibility: https://www.tiktok.com/community-guidelines/integrity-authenticity/
- YouTube reused content: https://support.google.com/youtube/answer/1311392
- YouTube upload API private lock: https://developers.google.com/youtube/v3/docs/videos/insert
- TikTok Content Posting API (unaudited = private): https://developers.tiktok.com/docs/en/content-sharing-guidelines
- Instagram content publishing: https://developers.facebook.com/docs/instagram-platform/content-publishing/
- Clipper pay rates: https://contentrewards.com/articles/how-much-do-clippers-make
- Speed's marathon and the 98% save: https://www.itsbizkit.com/ishowspeed-beats-gta-6-story-52-hours/
