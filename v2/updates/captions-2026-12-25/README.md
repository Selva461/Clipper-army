# Captions without the "how it was made" note (25 Dec 2026)

Avles: "no need to show this in the videos that its ai generated". `import_videos` now drops the note ("Narration voice is
AI-generated (Kokoro). Battle scenes are a 3D reconstruction. Music and sound made for this channel." and its two older forms) from
every description, new or already waiting, so Instagram, YouTube and Facebook all get the caption without it. Sources and hashtags stay.
The platforms' own AI label (`ai_label` in channels.json) is a separate setting and is unchanged.

`captions.patch` applies to the laptop's `v2/factory/stages.py` and `v2/tests/test_factory.py` (Windows line ends: use
`git apply --ignore-whitespace`). Installed on the laptop on 25 Dec 2026. Videos already uploaded keep their old text: our YouTube access
can't edit, and Instagram's API can only switch comments on or off.
