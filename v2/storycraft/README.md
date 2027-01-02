# storycraft

Playbook-based story writer and pre-post checker for the Clipper Army story channels.
Rules and sources: `docs/research/storytelling-playbook-2026-12-16.md`. Python 3.10+, standard library only, plus `ffmpeg`/`ffprobe` for the video checks.

## What it does

| Part | File | Needs AI? |
| --- | --- | --- |
| Writer: plan (angles, ending, twists, therefore/but beats, plants, 5 hooks) -> script -> check -> rewrite up to 2 times | `writer.py` | yes, any `llm(prompt) -> str` |
| Text checks: title = line 1, concrete hook, spoiler in title, "and then", a turn every 30 s, dialogue and concrete details, callback ending, no question ending, local terms, banned words, sentence length, length | `script_check.py` | no |
| Beat plan checks: joins, planted twists, two falls with the low point at 55-80%, hero saved by own earlier action | `plan_check.py` | no |
| AI judge for the judgement items (sides, stakes, justice...) | `judge.py` | yes |
| Video checks: length, 1080x1920, black first frame, sound starts by 0.5 s, loudness near -14 LUFS | `video_check.py` | no |
| Report: lowest score per item wins; verdict PASS (18+/24, no must-fix), REWRITE, FIX or PARTIAL | `report.py` | no |
| Calibration: log scores per posted video, fit them against YouTube Studio retention once 20+ videos exist | `calibrate.py` | no |

## Honest limits

The score rates story craft. It does not predict views. Studies that predict short-video popularity before posting find the account's own audience size is the strongest signal, and content features add less. So the checker's job is to stop weak scripts, not to promise hits. After 20+ posted videos, `calibrate` shows how our own scores line up with our own retention, and which rules matter for us.

## Use

```
python -m storycraft check story.txt --plan plan.json --video final.mp4
python -m storycraft calibrate scores.jsonl retention.csv --out calibration.json
python -m unittest tests.test_storycraft
```

In the pipeline: `plan, script, report = storycraft.write_story(channel, topic, llm)`; post only when `report.verdict == "PASS"`, then `calibrate.log_scores(log, video_id, report)`.
