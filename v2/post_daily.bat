@echo off
rem Daily 9 AM. A/B test 17-24 Dec (docs\research\ab-test-2026-12-17.md):
rem   Plot Twist Daily = TEST, new storycraft stories (2:40-3:00, lively backgrounds, title card as cover)
rem   Peak Stream = CONTROL, current single stories. 2 Shorts a day each.
rem fastcraft banks only for Plot Twist Daily: Peak Stream's control format does not use v3, so banking b would waste AI calls.
rem Then ChatClipIt (2 Shorts + 1 Reel) and the GitHub code backup. Failed posts stay "ready" and retry next run.
cd /d C:\clipper-army\v2
..\.venv\Scripts\python.exe fastcraft.py bank a 3 >> data\post_daily.log 2>&1
..\.venv\Scripts\python.exe v3.py a 2 >> data\post_daily.log 2>&1
..\.venv\Scripts\python.exe story.py b 2 >> data\post_daily.log 2>&1
for %%c in (story story_b chatclipit) do ..\.venv\Scripts\python.exe post.py run %%c 2 >> data\post_daily.log 2>&1
cd /d C:\clipper-army
.venv\Scripts\python.exe tools\backup_github.py >> v2\data\post_daily.log 2>&1
