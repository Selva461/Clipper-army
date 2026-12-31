# Make videos page for the v2 dashboard (27 Dec 2026)

A page on the existing dashboard, http://127.0.0.1:8765/make, where Avles picks a batch of Emperors at War Shorts,
presses Start, watches which one is being drawn (progress, speed, time left, the engine's log), plays each finished
video, and presses OK to send it to posting. It is the same work as typing the commands in PowerShell:

| On the page | What it runs |
| --- | --- |
| Start | `cine\.venv\Scripts\python.exe make_all.py <the battle names in the batch file>`, from `v2\cine`, no window |
| Stop | `taskkill /PID <that run> /T /F` (make_all.py and everything it started) |
| Start again after a shutdown | the same Start: finished scenes and checks are kept, so it carries on |
| OK to post (tap twice) | copy `cine\build\all\emperors\film_x` to `work\emperors\film_x` with `"status": "held"` in meta.json (written last), then `python -m factory tick import` and `python -m factory ok emperors/film_x` |

**Started from the page or from PowerShell, it shows the same.** The page reads what the engine leaves on disk, so a
run typed by hand (`.venv\Scripts\python.exe make_all.py queues\india.txt`) shows up too, with its batch and place in it.
It finds that run through the Windows mutex `EmperorsAtWarVideos` that make_all.py holds and the command line Windows
reports for it (PowerShell `Get-CimInstance Win32_Process`, read only, every 10 seconds at most). It never restarts or
changes a running run: Start is refused while any run is going, and only Stop ends one (by its process, as above).

**The step shown is the step happening now**, worked out from files, with no change to the engine:

| Step on the page | How the page knows |
| --- | --- |
| 2 Voice: writing the voice and timing every scene | a new file in `cine\build\voice\` in the last 30 s, or no "scene" line yet in the battle's log |
| 3 Draw: scene N, frames, speed, time left | a growing `scene_NN.part` in `cine\build\<battle>\<short>\`; frames and speed from `build\all\<battle>.log` ("scene 3 done, 900/2200 frames, 6.6 a second"), and between two such lines the frames drawn since at that speed |
| 4 Sound: mixing voice, music and battle sound, joining picture and sound | `cine\build\film_<short>.wav` exists (make.py writes it, then deletes it once the video is joined) |
| 5 Check: measuring the finished file | the log's last line is "ready:" and no new video has started |
| Whole batch: N of 20 done, time left | the battle names of the run, the newest battle log, and the time spent per finished Short so far |

Nothing posts unless OK is pressed on that video. make_all.py writes only to `cine\build\all`, never to the posting
folders. In the cloud copy of `factory\channels.json`, the Emperors channels have `"needs_ok": false`, so a folder simply
dropped into `work\emperors` would be posted by the next tick. That is why the page copies each video in as held:
the factory imports it as held on any channel, and only `factory ok` makes it ready. A folder that already exists in
`work\emperors` is never overwritten.

## Files

| File | Job |
| --- | --- |
| `dashboard/make_page.py` | the page's server side: batches, start/stop, progress from the logs, finished videos, OK |
| `dashboard/make.html` | the page itself (opens in a preview mode with sample Shorts when not served by the dashboard) |
| `install_make_page.py` | copies the two files and adds 5 lines to `dashboard\server.py` and a Make videos button to `index.html` |
| `patches/server.py-25dec.patch`, `patches/server.py-26dec-fixes.patch` | the same 5 lines as a patch, for each server.py |
| `tests/test_make_page.py` | 11 tests, no graphics card or factory needed |

The page keeps its own small files in `cine\build\all`: `page_run.json` (the run it started), `page_run.log`
(make_all.py's output) and `page_sent.json` (videos sent to posting).

## Install by hand (about 2 minutes)

1. Unzip `make-page.zip` to `C:\clipper-army\make-page`.
2. In PowerShell:

       cd C:\clipper-army\make-page
       C:\clipper-army\.venv\Scripts\python.exe install_make_page.py C:\clipper-army\v2

   It prints what it changed. `server.py` and `index.html` are kept first as `server.py.before-make-page` and
   `index.html.before-make-page`.
3. Restart the dashboard. Stop the one that is running:

       Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object CommandLine -like '*dashboard*server.py*' | ForEach-Object { Stop-Process -Id $_.ProcessId }

   then start it the way you always do (or `C:\clipper-army\.venv\Scripts\pythonw.exe C:\clipper-army\v2\dashboard\server.py`).
4. Press **Make videos** at the bottom right of the dashboard, or open http://127.0.0.1:8765/make.

To take it out again: `C:\clipper-army\.venv\Scripts\python.exe install_make_page.py C:\clipper-army\v2 --undo`, then restart the dashboard.

## For Claude Code on the laptop

- Run the installer as above, or apply the patch that matches `dashboard\server.py` (check for `local_host` in it:
  present means the 26 Dec fixes are in). Never paste over `server.py`, `index.html` or anything Avles may have edited.
- The installer works on both server.py versions and keeps Windows line endings. If the 26 Dec fixes replace
  `server.py` after this page is in, run the installer again: it adds the 5 lines to the new file.
- The batches menu lists `cine\queue.txt` and every `cine\queues\*.txt`. The region batches (India, China, ... All
  100) come with the 25 Dec cine update (`v2_update_2026-12-25.zip`): its `queues\` folder and battle files must be in
  `cine\` for them to show and start. The page expands `queues/x.txt` names itself, so it works with the old and the
  new make_all.py. `queue.txt` is paused on Alesia only (24 Dec), so it is not the batch to pick for the 100 Shorts.
- Check: `cd C:\clipper-army\make-page` then `C:\clipper-army\.venv\Scripts\python.exe -m pytest -q tests\test_make_page.py` (11 passed in the cloud; the test of a run started by hand is skipped on Windows).
- Avles may be running `make_all.py queues\india.txt` from PowerShell while you install. Installing and restarting the
  dashboard don't touch that run (it is its own process); after the restart the page shows it.

## What was tested in the cloud, and what was not

Tested on a copy of v2 with the 26 Dec factory fixes and the 25 Dec cine update, with the patched 26 Dec `server.py`
running:

- Start ran the real `make_all.py` on a 2-battle batch. Only `make.py` was a stand-in (the cloud has no graphics card):
  it printed the real progress lines and made a 2-second real video and meta.json per Short. The page showed the
  battle, its Short's title, frames, speed and time left; `make_all.py` measured both videos, wrote REPORT.txt and the
  preview pictures, and the page listed them with their check.
- A run started by hand (`python make_all.py queues/test2.txt` from `cine`, as in PowerShell) was found and shown
  with its batch, its place in it and each step in turn (voice, drawing with scene and frames, sound), a Start beside it
  was refused, and Stop ended it. For this the stand-in make.py also wrote the same files the real one writes (voice
  lines, scene `.part` files, the mixing `.wav`). In the cloud the run is found through `/proc`; on Windows through the
  mutex and PowerShell, which could not be tried here.
- A second Start while running was refused; videos played with seeking (Range); paths outside `cine\build\all`
  got 404; a wrong token and other Host names got 403.
- OK on one video ran the real factory (`tick import`, then `ok`, with the cloud's test stand-in for the laptop-only
  `clipper` package): the ledger shows it imported as held, then ready with "OK from Avles". A later
  `tick import check` left it ready. The other video stayed out of the factory.
- The existing `tests/test_dashboard.py` (21) still pass with the 5 lines added; the 25 Dec server.py patches and compiles.

Not testable here: the Windows-only parts (the mutex check, finding a hand-started run with PowerShell, `taskkill`,
`CREATE_NO_WINDOW`, the process check) and a real render on the graphics card. The first real run on the laptop is the test for those.

## Noticed, not changed

- In the cloud copy, `make.py` puts the 3 to 5 minute version in `work\emperors_long\film_<battle>_brief`, while the
  factory's `emperors_brief` channel reads `work\emperors_brief\*`. The page copies a video to the folder named like
  the one it was made in, so a brief would go to `emperors_long`. Shorts are not affected.
