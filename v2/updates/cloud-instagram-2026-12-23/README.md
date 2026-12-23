# Posting without the laptop (23 Dec 2026)

Asked by Avles on 23 Dec: free cloud options, keys may be stored in a private cloud service. Emperors at War first.

## What goes where

| Job | With the laptop off | How |
|---|---|---|
| YouTube uploads | keeps going for as many days as were uploaded ahead | YouTube holds each video until its publish time. `buffer_days` goes from 3 to 7. No cloud needed |
| Facebook Reels | the same | Facebook holds them too, and `_fb_ahead` already copies YouTube's times |
| Instagram Reels | the cloud script posts them from Drive | Its API can't schedule, and an upload expires after 24 h, so something must be awake |
| View counts (24 h, 72 h, 7 d) | the cloud script takes them | YouTube's % watched is not included: it still comes from the laptop |
| Making videos | stops | Not part of this change |

Seven days and not more, because our YouTube access can't edit or remove a video that is already uploaded.

## Why Google Apps Script

- Free with the Google account the channel already has: no new account, no card, no server.
  [Limits](https://developers.google.com/apps-script/guides/services/quotas): 90 minutes of timer runs a day, 6 minutes a run,
  50 MB per call. We use a run every 10 minutes that is normally a few seconds. Reels over 45 MB are left out and shown.
- The Instagram key stays in that account's private script storage. It is the only key that leaves the laptop: the YouTube
  and Google sign-ins stay there.
- GitHub Actions was not used: its [terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features)
  bar work on its machines that isn't about building or publishing the repository's software, and this repository is public.
- Cloudflare Workers was not used: 10 ms of computing per run on the free plan, one more account, and the videos are in Drive anyway.

## Never twice

Handing a Reel over is a ledger row (`instagram`, state `cloud`), and the laptop never posts a video that has a row. The script
writes `state.json` before its first call to Instagram, and checks a Reel's status before publishing it. A Reel pulled on the
dashboard leaves the queue at once and goes back to the laptop only after 10 minutes, if the script never started it.

## Install on the laptop

1. Back up `v2/factory`, which includes the channel settings (`channels.json`).
2. Copy `factory/cloud.py` to `v2/factory/`, `script/` to `v2/factory/cloud_script/`, `tests/*` to `v2/tests/`.
3. `git apply --check factory.patch`, then `git apply --ignore-whitespace factory.patch` (`--reject` where files moved on; some laptop files have Windows line ends). It was made against the
   newest copies in this repository. The laptop's `runner.py`, `__main__.py`, `stages.py` may be newer: keep its order of picking
   videos by moving the laptop's own query into `next_reels`, and put the `cloud` stage just before `instagram`.
4. Emperors at War only, in `channels.json`: `"instagram": {..., "cloud": true, "ahead": 42}` and `"youtube": {..., "buffer_days": 7}`.
5. Dashboard: show the post state `cloud` as "Waiting in the cloud" and the health row `cloud:<channel>`.
6. `python -m pytest -q tests/test_cloud.py tests/test_factory.py`, then `python -m factory tick cloud`. This makes the Drive folder
   "Emperors at War cloud posting" and hands over no Reel yet. The laptop goes on posting until the script has run once.

## One-time setup in the channel's Google account

In the laptop's built-in browser, signed in as the Emperors at War account:

1. script.google.com > New project, named "Emperors at War cloud posting". Paste `Code.gs`; in Project Settings turn on
   "Show appsscript.json" and paste that file too.
2. Choose `setup` and press Run. **Avles** presses Allow on Google's page. Google warns that the app isn't verified, which is
   normal for a script you own.
3. Run `python -m factory tick cloud` twice, 10 minutes apart: the first hands over the key and the queue, the second deletes
   `key.json` from Drive. The health row must say "Reels waiting in the cloud".

To stop: set `cloud` to false. Reels the script hasn't started come back to the laptop. To remove the key, delete the script project.

## Checked and not checked

`tests/test_cloud.py` runs the real `Code.gs` in Node against a pretend Drive and Instagram: hand-over, pace, crash halfway, lost
answer, outage, refusal, dropped upload, dead key, pulled Reel, numbers. **Not checked:** the real Drive, the real Instagram and
Google's permission page. The first real Reel is that test.
