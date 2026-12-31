# How a video gets posted today (v2 story channels)

Checked against the code and this laptop on 17 Dec 2026. The channels are Plot Twist Daily (`story`), Peak Stream (`story_b`), ChatClipIt (`chatclipit`) and Emperors at War (`emperors`, nothing made yet).

## The short version

1. At 9 AM, a Windows task makes new videos and posts them.
2. YouTube gets each video as a private upload with a go-live time.
3. ChatClipIt also posts one Instagram Reel per run, and it goes live right away.
4. You don't approve anything. The **My Channels** screen is where you veto: you can pull a video or change its title before its time.

## Step by step

| # | Step | What happens | Files / functions | You act? |
|---|---|---|---|---|
| 1 | Script | The AI writes the story. Plot Twist Daily uses the storycraft writer: stories are banked first (`fastcraft.py bank a 3`), then each one is drafted, judged and rewritten. Peak Stream uses the plain single-story writer. A slur in the text drops the story. | `v3.py` `write` / `write_storycraft`; `story.py` `write`; `fastcraft.py` `fill` | No |
| 2 | Voice | Kokoro reads every line on the GPU (it runs in `v2/.venv`). | `core.py` `tts_start`, `tts.py` | No |
| 3 | Render | A single ffmpeg pass builds the video: background, the white "Story Time" title card from the first frame, word-by-word captions, the voice and a fixed +4.8 dB. The output is `final.mp4`, with `meta.json` beside it holding the title, the description and `status: ready`. ChatClipIt v3 videos are chat-style instead. | `story.py` `render`, `card`; `v3.py` `render_chat`, `meta`, `make` | No |
| 4 | Queue | `post.queue(ch)` decides the order: new-format (v3) videos first, then singles of 60 s or more, then long "full story" videos. Part Shorts never post. During the A/B test, each arm posts only its own format. | `post.py` `queue`, `AB` | No |
| 5 | Preview and veto | The **My Channels** screen (127.0.0.1:8765) plays every queued video in the page, using its title card as the cover. Each video shows its upload time. You can **Pull** it (with a reason), **Edit title** (the card on the video is redrawn), or press **Undo pull**. | `v2/dashboard/read.py` `queue_rows`; `act.py` `pull`, `restore`, `edit`, `redraw`, `ok_sample` | Only to veto |
| 6 | Pre-post check | Just before upload, storycraft checks stories that came with a plan. A must-fix problem sets `status: held`, and the video never posts until it is remade. | `post.py` `precheck`, `run` | No |
| 7 | 9 AM daily task | The **Clipper v2 daily post** task runs `v2/post_daily.bat`: it banks stories, makes 2 Plot Twist Daily (v3) and 2 Peak Stream videos, then runs `post.py run <ch> 2` for story, story_b and chatclipit. | `post_daily.bat`, `post.py` `run` | No |
| 8 | YouTube slot | Each video is uploaded **private, with a publishAt time**: the first goes live 30 min after the run and the second 3 h later. The title-card frame is set as the thumbnail. `meta.json` gets the YouTube id, and its status becomes `posted`. | `post.py` `run`, `cover`; `clipper/publish_youtube.py` `upload_short` (unchanged) | No |
| 9 | Instagram Reel (ChatClipIt only) | Once a video is on YouTube, one Reel per run is posted. It is a smaller libx264 copy (`ig3.mp4`) and carries Instagram's **AI label** (`is_ai_generated=true`). The label is read back afterwards to confirm it. A Reel that fails is retried on the next run. | `post.py` `ig_labelled`, `run`; `clipper/publish_instagram.py` `publish_reel` | No |
| 10 | Numbers | The screen asks YouTube every 20 min for privacy, views and % watched. | `read.py` `live_youtube` | No |

## Where you have to act

- **Plot Twist Daily has not started its A/B test.** The test arm posts nothing until you OK its first new-format video. Use the **OK: let it post** button on the Sample card.
- **YouTube sign-in.** It expires every 7 days while the Google OAuth consent screen is set to "Testing". The fix is `python v2\post.py login <channel>`, or press "Publish app" on the consent screen once.
- **YouTube Analytics.** The login has no Analytics permission (403), so **% watched is missing everywhere**. The 30% kill line can't be judged until you sign in again with Analytics allowed.
- **Thumbnails.** YouTube refuses custom thumbnails until the channel's phone number is verified in Studio (seen on Peak Stream: "403: verify your phone").

## What is broken or risky

1. **The 9 AM task has never run.** Its last result is 0x41303 ("has not yet run") and `v2/data/post_daily.log` doesn't exist. Every post so far came from a manual run. The next run is Fri 18 Dec at 9:00 AM. Check that it fires (the laptop must be on and awake).
2. **Veto gap.** The 9 AM run makes new videos and posts them in the same run, 30 min later. When the queue is short (Plot Twist Daily has 0 ready), a fresh video skips your 11 PM review completely. The fix is a minimum age before upload, so that only videos made the day before post. That changes `post.py` in the middle of the A/B test, so it was not done here. Say the word if you want it.
3. **Instagram ProcessingFailedError on big files.** Reels of about 55 MB failed. `post.run` now sends a ~1.8 Mb/s copy (`ig3.mp4`). The last ChatClipIt attempt (17 Dec, 09:20 UTC) ended with "media is still being processed", so no Reel has gone up yet. A failed Reel is retried on the next run, and the reason now shows on the screen.
4. **0 views on every video, on every channel.** This is a reach problem, not a posting problem: the videos do go public.
5. **No nudity scan on stories.** Only `clips.py` (streamer clips, which you rejected) runs `clipper.nsfw.scan`. Story videos are generated text over gameplay or Pixabay footage. A nudity-flagged video still never posts, because nothing flags these videos in the first place.
6. **Storage:** 30.6 GB used (warning on).

## The old panel v6 (for streamer clips) vs the new screen

| Panel v6 feature | Decision | Why |
|---|---|---|
| Inline video preview | **Kept** | Plays in the page, with the title card as the cover, the hook, the caption and the pinned comment |
| Approve / Skip with reasons | **Merged into Pull + reason chips** | Videos auto-post by default; Pull is the veto. Reasons go to `v2/data/review_log.jsonl` |
| Edit title / on-screen text with live re-render | **Kept** | Edit title redraws the title card on the video (about 5 s on the GPU) and updates YouTube if the video is already scheduled |
| Needs re-render badge | **Kept** | Shows "Re-rendering…" while the card is redrawn and "Needs re-render" with the reason if that fails |
| Title lint | **Kept** | Flags titles over 100 or 70 characters and too many CAPS words. The streamer-name check is dropped (stories have no streamer) |
| Nudity block / override | **Dropped here** | Stories have no nudity scan (see risk 5). The old app keeps its own |
| Post now | **Dropped** | Posting stays in `post.py` and the 9 AM task. A dashboard that uploads would bypass the A/B gate and the queue order |
| IG / YT clocks | **Merged** | "Next auto-post run" and a time on every video. Panel v6's own posting clock was not brought over |
| Calendar | **Kept** | 7 days: live, scheduled on YouTube, and planned from the queue |
| Storage banner | **Kept** | From `data/storage.json` |
| YouTube pause / sign-in | **Kept** | Red banner, with the exact command to run |
| Make clips, voice take, cut swap, Posted by me | **Dropped** | Streamer-clip tools. Story channels make their videos in the 9 AM task |
| 48-hour scoreboard | **Merged** | "Last posts" with views and % watched, plus the A/B test panel |
