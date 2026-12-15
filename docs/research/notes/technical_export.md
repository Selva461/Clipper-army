# Technical export and upload settings: YouTube Shorts, YouTube long-form, Instagram Reels (as of Dec 2026)

Context: faceless AI-story channel. Renders with ffmpeg on a Windows laptop. Uploads through the YouTube Data API v3 and Instagram Graph API (Reels).
Labels: **VERIFIED** means confirmed on an official Google or Meta page fetched 12–15 Dec 2026. **UNVERIFIED** means it comes from a third-party source or is my own inference.

## 1. Video encoding (resolution, fps, codec, bitrate, GOP, pixel format, color, audio, faststart)

### Takeaway
One master file meets YouTube's and Instagram's published specs: MP4, H.264 High, yuv420p, BT.709, closed GOP of half the frame rate, 2 B-frames, AAC-LC 48 kHz, faststart. Use 1080x1920 at 30 fps and about 12–16 Mbps VBR, and keep the file under Instagram's 25 Mbps and 300 MB caps. For long-form, use 1920x1080 at 30 fps and about 10–12 Mbps. 60 fps is pointless for still-image or slow-pan AI-story visuals.

### Cited Findings
**YouTube (VERIFIED, [YouTube recommended upload encoding settings](https://support.google.com/youtube/answer/1722171))**
- Container: MP4, no edit lists, moov atom at the front of the file (Fast Start).
- Audio: AAC-LC (Opus and Eclipsa Audio also accepted), stereo or stereo + 5.1, 48 kHz. Recommended bitrates are 128 kbps mono, 384 kbps stereo and 512 kbps 5.1.
- Video: H.264, progressive scan, High Profile, 2 consecutive B-frames, CABAC, variable bitrate with no cap required.
- GOP: closed, half the frame rate (15 frames at 30 fps, 30 frames at 60 fps).
- Chroma subsampling 4:2:0. Upload at the frame rate the content was made at. Common rates are 24/25/30/48/50/60.
- SDR bitrates (standard fps 24–30 / high fps 48–60):

| Resolution | 24/25/30 fps | 48/50/60 fps |
|---|---|---|
| 4K (2160p) | 35–45 Mbps | 53–68 Mbps |
| 1440p | 16 Mbps | 24 Mbps |
| 1080p | 8 Mbps | 12 Mbps |
| 720p | 5 Mbps | 7.5 Mbps |

- Color space for SDR: BT.709 transfer, primaries and matrix. The page advises against RGB color matrices.
- The page does not mention HEVC, VP9 or AV1 as recommended upload codecs. H.264 High is the documented recommendation.

**Instagram Reels via the Graph API (VERIFIED, [IG User Media reference](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media))**
- Container: MOV or MP4, no edit lists, moov atom at the front.
- Video: HEVC or H.264, progressive, closed GOP, 4:2:0.
- Frame rate: 23–60 fps.
- Resolution: maximum 1920 horizontal pixels. Aspect ratio 0.01:1 to 10:1, with 9:16 recommended "to avoid cropping or blank space."
- Bitrate: VBR, **25 Mbps maximum**.
- Duration: 3 seconds to 15 minutes (API limit). File size: **300 MB maximum**.
- Audio: AAC, 48 kHz maximum, mono or stereo, **128 kbps**.

### Inferences
- Use **1080x1920 at 30 fps** for both Shorts and Reels (UNVERIFIED best practice). The visuals are mostly stills or Ken Burns moves, so 60 fps would double the bitrate needed per YouTube's table for no visible gain.
- **H.264 rather than HEVC** (inference). H.264 is the only codec YouTube's page recommends, and Instagram accepts both. HEVC encoding on a laptop CPU is slow, and HEVC brings no quality benefit because both platforms re-encode anyway.
- **Bitrate**: YouTube's 1080p figure (8 Mbps) is a minimum, and the 1440p figures go higher. A practical master is CRF 18 with `-maxrate 20M -bufsize 40M` (under Instagram's 25 Mbps cap). As a check: a 3-minute Short at about 12 Mbps is about 270 MB, which is under 300 MB. For Reels longer than about 3 minutes, cap at about 10 Mbps, or compute the bitrate from the 300 MB limit.
- **Audio**: Instagram documents 128 kbps and YouTube recommends 384 kbps stereo. One file can serve both: 48 kHz AAC-LC at 192 kbps stereo is a reasonable compromise (UNVERIFIED). For strict compliance with the Instagram spec, encode the Reels copy at 128k. A mono voice-only track at 128k satisfies both.
- **4K / 1440p upscaling for long-form**: YouTube's 4K page says 4K uploads "consistently achieve higher watchtime on TVs" ([Create and upload in 4K, VERIFIED](https://support.google.com/youtube/answer/16597617?hl=en)). The long-standing creator belief is that 1440p+ uploads get the higher-quality VP9/AV1 encode, which raises the bitrate of the 1080p playback rendition. Google does not document this; it is UNVERIFIED and comes from community testing (e.g. [ProVideo Coalition](https://www.provideocoalition.com/uploading-to-youtube-is-4k-worth-it/)). Upscaling to 2560x1440 (long-form) or 1440x2560 (Shorts) for YouTube only is cheap insurance. Do not send 1440x2560 to Instagram: it exceeds the 1920 px horizontal maximum only if the video is landscape, but stay at 1080x1920 for Instagram to be safe.

### ffmpeg recipes (Windows, ffmpeg 6/7; use `^` for line continuation in cmd or a backtick in PowerShell)
**A. Master for Shorts + Reels (1080x1920, 30 fps, H.264 High, faststart)**
```
ffmpeg -i in.mp4 -vf "scale=1080:1920:flags=lanczos,format=yuv420p" -r 30 ^
 -c:v libx264 -profile:v high -level 4.2 -preset slow -crf 18 -maxrate 20M -bufsize 40M ^
 -g 15 -keyint_min 15 -sc_threshold 0 -bf 2 -flags +cgop ^
 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv ^
 -c:a aac -b:a 192k -ar 48000 -ac 2 ^
 -movflags +faststart out_vertical.mp4
```
- `-g 15` (half of 30 fps) plus `+cgop` gives YouTube's closed GOP. `-sc_threshold 0` keeps keyframes regular. `-bf 2` gives 2 B-frames, and CABAC is the libx264 default for High profile.
- If the source frames are RGB PNGs (e.g. AI images), the `scale` filter needs `out_color_matrix=bt709` to convert with the correct matrix: `scale=1080:1920:out_color_matrix=bt709:flags=lanczos,format=yuv420p`.
- Strict Instagram copy: change to `-b:a 128k`.

**B. Long-form 1080p30 (or upscaled to 1440p for YouTube)**
```
ffmpeg -i in.mp4 -vf "scale=2560:1440:flags=lanczos,format=yuv420p" -r 30 ^
 -c:v libx264 -profile:v high -level 5.1 -preset slow -crf 17 -maxrate 24M -bufsize 48M ^
 -g 15 -keyint_min 15 -sc_threshold 0 -bf 2 -flags +cgop ^
 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv ^
 -c:a aac -b:a 384k -ar 48000 -ac 2 -movflags +faststart out_long.mp4
```
- On an NVIDIA laptop, faster alternative: `-c:v h264_nvenc -preset p6 -rc vbr -cq 19 -b:v 12M -maxrate 20M -bufsize 40M -profile:v high -g 15 -bf 2` (UNVERIFIED tuning).
- Check the output with `ffprobe -v error -show_entries stream=codec_name,profile,pix_fmt,color_space,r_frame_rate,bit_rate -of default=nw=1 out.mp4`.

### Gaps
- No official Google statement on whether 1440p/4K uploads get VP9/AV1 or higher bitrates at 1080p playback.
- Instagram's own re-encode targets and bitrates are not published.

## 2. Instagram Graph API Reels publishing specifics

### Takeaway
Upload a spec-compliant MP4 with `media_type=REELS` (use `video_url` or a resumable upload). Poll `status_code` until it is FINISHED, then call `media_publish`. Cover images are JPEG, 8 MB or less, 9:16. `cover_url` overrides `thumb_offset`.

### Cited Findings
- REELS parameters (VERIFIED, [IG User Media](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)):
  - `cover_url`: public URL of the cover image. It overrides `thumb_offset` if both are sent.
  - `thumb_offset`: frame position in milliseconds. Default 0.
  - `share_to_feed`: true means the reel can appear in Feed and Reels, false means Reels only. Neither guarantees placement.
  - `audio_name`: can be renamed only once.
  - `collaborators`: up to 3 usernames.
  - `upload_type=resumable`: upload to the rupload endpoint with `offset` and `file_size` headers.
- Cover image spec (VERIFIED, same page): JPEG, 8 MB maximum, sRGB, 9:16 recommended. A non-9:16 image is cropped to the middle-most 9:16. For the feed, the middle-most 1:1 is used.
- Publishing flow (VERIFIED, [Content Publishing guide](https://developers.facebook.com/docs/instagram-platform/content-publishing)):
  - Limit of 100 API-published posts per rolling 24 hours. Check `/<IG_ID>/content_publishing_limit`. The carousel section of the page says 50, which conflicts.
  - Containers expire after 24 hours (EXPIRED). Statuses are IN_PROGRESS, FINISHED, ERROR, EXPIRED and PUBLISHED. Poll once per minute for no more than 5 minutes.
  - Resumable upload is only available for apps using Facebook Login for Business. Media must be publicly reachable when it is fetched.
  - Published reels report `media_type=VIDEO`, so use `media_product_type` to tell them apart.
  - Trial reels: `trial_params.graduation_strategy` set to MANUAL or SS_PERFORMANCE.
  - Permissions: `instagram_business_basic` + `instagram_business_content_publish` (Instagram Login), or `instagram_basic` + `instagram_content_publish` + `pages_read_engagement` (Facebook Login).
- Known processing errors (VERIFIED, [IG error codes](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/error-codes)):
  - 2207026 "video format is not supported": re-export to the spec.
  - 2207003: download took too long, retry.
  - 2207052: URI not publicly fetchable.
  - 2207020: container expired.
  - 2207027: not ready, wait for FINISHED.
  - 2207053: unknown upload error, re-create the container.
  - 2207057: invalid `thumb_offset`.
  - 2207042: daily publish limit reached.
  - 2207050: account restricted.
  - 2207001 / 2207032: server error, retry.
- Community threads show 2207026 is commonly triggered by non-compliant files (wrong codec or audio, bitrate too high, moov at the end) (UNVERIFIED, [Make community](https://community.make.com/t/instagram-reels-error-media-upload-has-failed-with-error-code-2207026/27213)).

### Inferences
- On Windows, the simplest route is a resumable upload of the local file (no public hosting needed), if the app uses Facebook Login for Business. Otherwise the file has to be hosted at a public HTTPS URL (S3, R2, etc.).
- Set `share_to_feed=true` so the reel also appears on the profile grid and in Feed.

### Gaps
- Meta does not say whether the in-app Reels length limit (now longer than 90 s) differs from the API's 15 minutes in reach or Reels-tab eligibility.

## 3. YouTube API upload: Shorts classification, thumbnails, metadata flags

### Takeaway
There is no "isShort" API flag. A video uploaded on or after 15 Oct 2024 that is 3 minutes or shorter with a square or vertical aspect ratio is categorized as a Short automatically. Custom Short thumbnails can be set with `thumbnails.set` once processing has succeeded. AI disclosure is `status.containsSyntheticMedia`.

### Cited Findings
- Shorts classification (VERIFIED, [Understand three-minute Shorts](https://support.google.com/youtube/answer/15424877?hl=en)):
  - Videos with "a square or vertical aspect ratio up to three minutes in length" are Shorts for uploads on or after 15 Oct 2024 (8 Dec 2025 for Official Artist Channels).
  - Shorts over 1 minute with any active Content ID claim are blocked globally.
  - The page does not mention the API. Classification is automatic, so API uploads are treated the same way (inference).
- `thumbnails.set` (VERIFIED, [thumbnails.set](https://developers.google.com/youtube/v3/docs/thumbnails/set)):
  - The method applies to YouTube Shorts. For a Short, call it only after `processingDetails.processingStatus` is `succeeded`, or the custom thumbnail may not be applied.
  - Maximum 50 MiB (2 MiB for the Movies category). MIME types image/jpeg, image/png.
  - Costs 50 quota units ([quota cost table](https://developers.google.com/youtube/v3/determine_quota_cost)).
- Thumbnail specs (VERIFIED, [Add video thumbnails](https://support.google.com/youtube/answer/72431)):
  - Custom thumbnails require a verified account.
  - Long-form: 16:9, recommended 3840x2160, minimum 640 px wide.
  - Shorts: 9:16, recommended 2160x3840, minimum 640 px tall.
  - JPG or PNG, file limit now 50 MB on desktop.
  - Shorts thumbnails can also be set in Studio (Content > Shorts > edit).
  - The old "1280x720, under 2 MB, JPG/GIF/PNG" spec has been superseded on this page.
- `videos` resource fields (VERIFIED, [videos resource](https://developers.google.com/youtube/v3/docs/videos)):
  - `status.containsSyntheticMedia` lets the owner disclose realistic altered or synthetic content.
  - `status.selfDeclaredMadeForKids` is set on insert/update. `madeForKids` is read-only.
  - `status.publishAt` can be set only when `privacyStatus=private` and the video has never been published.
  - `status.license` is `youtube` or `creativeCommon`.
  - `privacyStatus` defaults to `public` if omitted.
  - `snippet.categoryId`, `snippet.defaultLanguage` (language of title/description), `snippet.defaultAudioLanguage` (spoken language).
- AI disclosure rules (VERIFIED, [Disclosing GenAI content](https://support.google.com/youtube/answer/14328491)):
  - Disclosure is required for realistic AI content.
  - Not required for clearly unrealistic or fully animated content, or for AI-assisted scripts, thumbnails, captions, or cloning your own voice.
  - Persistent non-disclosure can lead to labels applied by YouTube, content removal or YPP suspension. Disclosure itself does not limit reach or monetization.
- AI label update (VERIFIED, [YouTube blog, 27 May 2026](https://blog.youtube/news-and-events/improving-ai-labels-viewers-creators/)):
  - Photorealistic AI labels sit below the player on long-form and as an on-video overlay on Shorts.
  - Non-realistic or animated content gets the disclosure in the expanded description.
  - From May 2026 YouTube auto-applies labels when it detects significant photorealistic AI that was not disclosed. C2PA "fully generative" metadata makes the label permanent.
- Quota (VERIFIED, [quota costs](https://developers.google.com/youtube/v3/determine_quota_cost)):
  - `videos.insert` costs 1 unit but has its own bucket of 100 calls per day.
  - `thumbnails.set` 50, `videos.update` 50, `captions.insert` 400.
  - Default 10,000 units per day, reset at midnight Pacific.

### Inferences (recommended insert body)
- `snippet.categoryId`: "24" (Entertainment) or "22" (People & Blogs). "1" (Film & Animation) is an option for animated stories. These are standard YouTube category IDs; confirm with `videoCategories.list` for the region.
- `snippet.defaultLanguage` and `defaultAudioLanguage`: e.g. "en".
- `status`: `privacyStatus: "private"` with `publishAt` (ISO 8601 UTC) for scheduling, `selfDeclaredMadeForKids: false` (story content for adults or a general audience; "made for kids" disables comments and personalized ads), `license: "youtube"`.
- `status.containsSyntheticMedia`: set to true when visuals or voices are photorealistic (realistic AI people or scenes). Stylized or animated art does not strictly require it, but because YouTube now auto-detects and labels, disclosing realistic content proactively avoids penalties.
- Use a resumable upload (`uploadType=resumable`) for reliability on a laptop connection.

### Gaps
- No official confirmation that an API-uploaded vertical video between 61 and 180 s is always classified as a Short (YouTube's page mentions only the app and Studio). Community reports indicate the classification is automatic. Verify on the first uploads by checking the youtube.com/shorts/ URL.
- Some API projects reportedly need an audit before uploads can be public (unaudited projects' uploads are locked private). I did not re-verify this in this session; see the YouTube API Services audit docs.

## 4. Loudness

### Takeaway
Target **-14 LUFS integrated, -1 dBTP true peak** for all three platforms. Use ffmpeg two-pass loudnorm with `linear=true`, resample to 48 kHz afterwards, and keep music beds about 15–20 dB under the narration.

### Cited Findings
- YouTube normalizes playback to about -14 LUFS and turns loud content down. It is not documented to boost quiet content (UNVERIFIED, third-party: [Production Advice](https://productionadvice.co.uk/youtube-loudness/), [Fora Soft 2026 platform table](https://www.forasoft.com/learn/audio-for-video/articles-audio/lufs-targets-per-platform-2026)). Fora Soft notes YouTube "publishes no number," so the -14 figure is observed.
- Instagram/Meta has no published target. It is described as "adaptive loudness" (xHE-AAC), roughly -14 internally, with -1 dBTP advised (UNVERIFIED, [Fora Soft](https://www.forasoft.com/learn/audio-for-video/articles-audio/lufs-targets-per-platform-2026)).
- loudnorm two-pass (UNVERIFIED blog, [dev.to guide](https://dev.to/javidjamae/ffmpeg-loudnorm-filter-ebu-r128-loudness-normalization-guide-15d4)):
  - Defaults are I=-24, TP=-2, LRA=7.
  - Pass 1 uses `print_format=json`. Pass 2 feeds back `measured_I`, `measured_TP`, `measured_LRA`, `measured_thresh` and `offset` with `linear=true`.
  - Running two passes without `linear=true` "defeats the purpose."
- Background: EBU R128 / ITU-R BS.1770 define LUFS and true peak. Broadcast uses -23 LUFS, but streaming platforms use about -14.

### ffmpeg recipe
Pass 1 (measure):
```
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null NUL
```
Pass 2 (apply the JSON values):
```
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1:LRA=11:measured_I=<input_i>:measured_TP=<input_tp>:measured_LRA=<input_lra>:measured_thresh=<input_thresh>:offset=<target_offset>:linear=true,aresample=48000 -c:a pcm_s16le mix_norm.wav
```
- loudnorm upsamples internally (to 192 kHz), so always add `aresample=48000` or `-ar 48000` (widely documented ffmpeg behavior; UNVERIFIED in this session).
- If the measured input is very quiet, loudnorm can't reach -14 in linear mode without exceeding TP and falls back to dynamic mode. Fix this by pre-gaining or compressing the voice first.
- Voice vs music (UNVERIFIED best practice): narration peaks around -6 to -3 dBFS before normalization, and music bed about -18 to -24 dB under the voice. A sidechain duck works: `[music][voice]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300`.
- Measure the final MP4 with `ffmpeg -i out.mp4 -af ebur128=peak=true -f null NUL`.

### Gaps
- No official YouTube or Meta document states a LUFS target.
- I found no official statement on whether Shorts are normalized differently from long-form.

## 5. Does upload quality affect ranking or HD processing?

### Takeaway
Google does not say that upload quality affects ranking directly. Higher-resolution uploads (4K) are officially linked to higher watch time on TVs, and through that, indirectly to performance.

### Cited Findings
- "Videos uploaded in 4K consistently achieve higher watchtime on TVs compared to lower resolutions" (VERIFIED, [YouTube 4K help](https://support.google.com/youtube/answer/16597617?hl=en)).
- The claim that 1440p+ uploads trigger VP9 or AV1 and a better 1080p rendition comes from community testing (UNVERIFIED, [ProVideo Coalition](https://www.provideocoalition.com/uploading-to-youtube-is-4k-worth-it/)).

### Inferences
- For long-form (watched on TV a lot), uploading at 1440p or 4K is worth the extra render time. For Shorts (phones), 1080x1920 is enough. Upscaling to 1440x2560 is optional.
- HD and 4K renditions appear after the SD rendition. Schedule with `publishAt` (private first) so the video goes live with all renditions processed (inference).

### Gaps
- No primary-source data on ranking effects of bitrate or resolution.

## 6. Thumbnails and covers

### Takeaway
Long-form thumbnails: 16:9 JPG/PNG, render at 1920x1080 or larger (Google now recommends 3840x2160), up to 50 MB. Shorts: 9:16 custom thumbnail through `thumbnails.set` after processing. Reels covers: 1080x1920 JPEG, sRGB, 8 MB or less, with key elements inside the centre 3:4 (grid) and 1:1 (feed) areas.

### Cited Findings
- YouTube specs: see Section 3 (VERIFIED, [answer 72431](https://support.google.com/youtube/answer/72431); [thumbnails.set](https://developers.google.com/youtube/v3/docs/thumbnails/set)).
- Instagram cover cropping: middle 9:16 for Reels, middle 1:1 for the feed share (VERIFIED, [IG User Media](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)).
- Instagram's profile grid changed from 1:1 to 3:4 in early 2025 and center-crops tiles (UNVERIFIED, [Kapwing](https://www.kapwing.com/resources/instagrams-new-grid-layout-size-and-dimensions-2025/); also [Buffer](https://buffer.com/resources/instagram-image-size/), [Planoly](https://planoly.com/blog/guide-to-instagrams-new-vertical-grid)).

### Inferences
- On a 1080x1920 cover, the centre 3:4 crop is 1080x1440 (y = 240–1680) and the centre 1:1 crop is 1080x1080 (y = 420–1500). Put the title text and focal subject inside the 1:1 box so it survives every crop.
- Use 2160x3840 (or at least 1080x1920) for the Shorts thumbnail. Keep in mind the shelf and feed may show cropped versions.
- To make the cover a frame of the video, extract one and save it as a JPEG cover: `ffmpeg -ss 2.5 -i out_vertical.mp4 -frames:v 1 -q:v 2 cover.jpg`. Or pass `thumb_offset=2500` to Instagram.
- Instagram requires `cover_url` to be a public URL. Without hosting, burn a title-card frame into the video and use `thumb_offset`.

### Gaps
- Meta does not officially document the 3:4 grid crop for Reels covers in its developer docs.

## 7. Captions (SRT) via API and SEO value

### Takeaway
Upload SRT through `captions.insert`. It costs 400 quota units, so at the default 10,000-unit quota it limits throughput. Captions improve accessibility and give YouTube text signals, but I found no official statement that they increase reach.

### Cited Findings
- `captions.insert` (VERIFIED, [captions.insert](https://developers.google.com/youtube/v3/docs/captions/insert)):
  - Requires `snippet.videoId`, `snippet.language` and `snippet.name`. `isDraft` is optional.
  - Maximum 20 MiB. The file must contain timing, because the `sync` auto-timing option is deprecated.
  - MIME types `application/octet-stream` or `*/*`.
- Cost: 400 units per call (VERIFIED, [quota table](https://developers.google.com/youtube/v3/determine_quota_cost)).

### Inferences
- Per-video cost: insert (1, separate bucket) + thumbnail (50) + caption (400) + optional update (50) is about 500 units. That allows about 20 fully captioned uploads per day on the default quota, which is enough for this use case.
- The ffmpeg/TTS pipeline already has the script and timings, so generating an accurate SRT costs almost nothing. It gives better accuracy than auto-captions and helps non-English viewers through auto-translate (UNVERIFIED benefit).
- Burned-in captions (common in faceless Shorts and Reels) help retention when viewers watch muted. Instagram's API has no caption-file parameter, so burned-in text is the only way to get captions on Reels.

### Gaps
- No primary Google source quantifying the SEO or reach benefit of uploaded closed captions.
