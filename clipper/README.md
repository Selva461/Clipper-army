# ChatClipIt cutter

1. `./fetch.sh` downloads only each pick's section into `sources/` (needs yt-dlp; run on the laptop).
2. `python3 make_clips.py` renders each source into `out/<id>.mp4`: 1080x1920, 30 fps, blurred fill behind the 16:9 stream, context text at the top, small ChatClipIt mark, normal speed. It also writes `out/<id>.post.txt` with the title, caption and source.
3. Watch every clip before posting. Nothing here posts anything.

Picks, timestamps, titles and captions live in `picks.json`. Picks 2 to 5 come from a published video summary and pick 7 is a chapter start, so check those timestamps before rendering.
