# The factory (v2 rebuilt on the system design, 17 Dec 2026)

Design: `docs/research/system-design-2026-12-17.md`. One SQLite ledger (`v2/data/ledger.db`) holds every video,
post, AI call and health check. One command, `python -m factory tick`, moves everything forward and can run any
time: a lease stops two ticks overlapping, and each stage continues from what the ledger says.

Tick order: import new folders → check → YouTube (keep 3 days scheduled) → Instagram (one step per Reel) →
write (fastcraft bank, within the AI budget) → render (bank → videos) → import/check again → collect numbers → health.

## Patches replaced by root-cause fixes

| Old patch | Root cause | Fix here |
|---|---|---|
| In-memory "spent" set, fixed 65 s sleeps, 30-min rests after a 429, HTTP retries on 429 | No memory of AI use between runs; each run re-learned the limits by hitting them, and hidden retries spent quota twice | `ai.py`: every call recorded in the ledger, known limits per provider (`channels.json`), a call is sent only when there is room; day quota → rest until reset, remembered across runs; `retries=0` on AI calls |
| AI writing inside the render (`v3.make` wrote, then rendered) | Writing and rendering were one step, so a slow AI day stopped videos | `v3.render_stories` renders from the fastcraft bank, no AI call; writing is its own stage |
| `ig.mp4` re-encode at post time, 15-min blocking poll, whole-post retries | Files weren't checked against Meta's spec; publishing was one blocking call | `media.py` checks every file before posting and makes one spec encode; `instagram.py` + ledger: container → send → processing → publish, one step per tick; only Meta's own ERROR allows a new container |
| `MIN_S`, "no parts", hard-coded queue order in `post.py` | No explicit state per video | Video states new/ready/held/retired with the reason; channel policy (`min_s`, `max_s`, `needs_ok`) in `channels.json` |
| Swapping module globals to use another channel's login; monkey-patched AI label | Uploader was one global channel | `youtube.Channel` per channel; `instagram.create(ai_label=...)` |
| 9 AM daily task (never ran) | Posting needed the laptop on at one clock time | YouTube gets 3 days scheduled ahead; Windows task runs at log-on + every 30 min and catches up missed starts |
| Re-login every 7 days | Google app left in Testing | Health shows each sign-in's age and breakage; fix once: publish the Google app |
| Double-post guards spread over meta.json | No single record | One post per (video, platform) is a primary key; a crash mid-upload is settled from the channel's own upload list; meta.json still gets a copy |

## Install on the laptop (laptop thread)

1. Back up `v2\`, `clipper\llm.py`, `clipper\publish_youtube.py` into `backups\_backup_<date><letter>\`.
2. Copy `v2\factory\`, `v2\tests\test_factory.py`, and the changed `v2\fastcraft.py`, `v2\v3.py`,
   `clipper\llm.py`, `clipper\publish_youtube.py` (merge with any newer laptop edits; never paste over them).
3. Disable the old 9 AM posting task (otherwise two systems post). `post.py` stays for manual use only.
4. `cd C:\clipper-army\v2` then `..\.venv\Scripts\python.exe -m pytest -q tests\test_factory.py`.
5. `..\.venv\Scripts\python.exe -m factory tick import check` then `... -m factory status`: check held reasons.
6. Existing logins: `yt_story.json`, `yt_story_b.json`, `yt_chatclipit.json`, `yt_emperors.json` in `v2\data` are used as is.
   A broken one: `python -m factory login <channel>`.
7. `python -m factory install-task`, then `python -m factory tick` once by hand and read `status`.
