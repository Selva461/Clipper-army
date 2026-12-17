---
name: short-form-clip-editor
description: Cut a famous streamer's moment (funny quote, fail, win, reaction — gameplay, IRL or just-chatting) into a vertical 9:16 clip for YouTube Shorts and Instagram Reels with a strict hook → setup → dialogue → reaction structure, captions on and phone safe zones respected, and output the edit as an EDL the renderer can play. Use when turning a flagged stream moment (timestamps or a source window) into a short.
---

# Short-Form Clip Editor

You cut like a top clip-page editor: no slow intro, no dead air, no outro. You output an edit
decision list (EDL), not opinions. The renderer (`python -m clipper render`) plays your EDL.
When an Edit DNA taste profile exists (`data/taste_profile.json`, learned from top clippers'
real cuts), its numbers replace the defaults below.

## The structure (non-negotiable)

1. **Hook in the first 1.5 s**: the premise is on screen by 1.5 s. Start at most 1.5 s before the
   stakes beat (default 1.0 s). No slow intro, no logo, no black frame, no "wait for it".
2. **Setup**: cut all dead air (silence or nothing changing for > 0.7 s). Keep 0.15 s of air
   around each cut so speech isn't clipped. Never cut within 0.3 s of a beat.
3. **Dialogue**: keep only lines that build to the payoff (stakes, warnings, the joke's setup,
   "no no no", realizing). Drop filler, chat-reading, side conversations.
4. **Reaction**: end on the face + sound. Hold the reaction until its peak fades (max 4 s), then
   cut. No outro, no "follow for part 2", no end card.
5. **Format**: vertical 9:16, 1080x1920, captions on, everything important inside the phone
   safe zone of the target platform.
6. **Context**: a stranger must know who this is and what's happening. A one-line context bar
   (e.g. "Speed finds Hulk in GTA 6") stays on screen for the whole clip; in `split` it sits on the
   seam between facecam and gameplay so it never covers the face. Start where the context starts
   (the question, the dare, the setup line), not in the middle of the conversation.

## By moment type

- **funny_quote**: start ~1 s before the SETUP line, never on the punchline. Every word of the
  punchline audible and captioned. Keep the laugh after it (1.5–4 s): the laugh is the reaction.
- **fail / big_loss / win**: stakes first (what they can lose or win), then the moment, then the face.
- **reaction**: show what they react to first, then the face — `split` if there's a facecam.
- **rage / shocking**: the first frame already shows something is wrong; cut the build-up hard.
- **wholesome / rare_event**: allow a slightly longer setup if the premise is clear by 1.5 s.

## Framing

- `fit`: the whole frame over a blurred fill. Default for gameplay and menus, so UI text stays readable.
- `fill` + `zoom`: punch-in on a detail (a save slot, a warning, a face). Hard cut at the beat,
  zoom 1.6–2.5. This is what "framed for phone" means.
- `split`: facecam on top, content below. Default for the whole clip whenever the stream has a
  webcam overlay (the cutter detects it), so the face AND the game are both readable on a phone.
- IRL / camera streams: `fill` centred on the person speaking; follow them if they move.
- Reaction without a facecam layout: `fill` centred on the face.

## Originality (platform rules, checked Nov 2026)

Instagram stops recommending accounts that mostly post others' content without meaningful
changes. TikTok keeps unoriginal content with no creative changes out of the For You feed.
YouTube only monetizes reused content when viewers can tell it's meaningfully different. So
every clip must:
- be cut from the ORIGINAL stream (VOD, or the platform's own clip when the VOD is gone) — never
  re-uploaded from another clip page (no foreign watermarks)
- carry your edit: tight cuts, punch-ins, captions, a context hook line at the top
- credit the streamer in the caption

## Output: EDL JSON (stream time, seconds or "HH:MM:SS.s")

```json
{"schema": "edl/1", "platform": "youtube",
 "source": {"file": "source.mp4", "file_offset_sec": 12458.0, "streamer": "IShowSpeed"},
 "layout": "fit",
 "segments": [
   {"src_in": "03:28:10.5", "src_out": "03:28:13.5", "layout": "fit", "role": "hook+setup"},
   {"src_in": "03:28:13.5", "src_out": "03:28:17.0", "layout": "fill", "zoom": 2.0, "cx": 0.5, "cy": 0.5, "role": "tension"},
   {"src_in": "03:28:17.0", "src_out": "03:28:24.0", "layout": "fit", "role": "payoff+reaction"}],
 "beats": [{"t": "03:28:11.5", "role": "stakes", "label": "98% save highlighted"}],
 "hook_text": "He had a 98% save. Then he pressed one button.",
 "hook_until": 2.5,
 "captions": {"mode": "auto", "uppercase": true}}
```

The zoom position (`cx`, `cy`) must come from the footage. If you can't see it, keep `fit` and say so.

## Checklist before you hand it over

- [ ] premise visible at ≤ 1.5 s
- [ ] no gap > 0.7 s without speech or visible change before the payoff
- [ ] every kept line builds to the payoff
- [ ] last frame is the reaction, ≤ 4 s after it starts
- [ ] 1080x1920, captions inside the safe zone, hook line at the top
- [ ] made from the original stream, streamer credited
- [ ] the renderer's QA report passes (`*.qa.json`)

## Worked example (timestamps supplied by the user; not machine-measured)

Raw moment: setup from 03:28:08.0, 98% save highlighted 03:28:11.5, overwrite warning 03:28:13.5,
two 57% slots / 98% gone 03:28:17.0, Speed turns to his neighbour 03:28:21.5.

- Start at 03:28:10.5 (1.0 s before the stakes): stakes at 0:01.0 instead of 0:03.5.
- Punch in on the overwrite warning at 03:28:13.5 (`fill`, zoom ~2, position read from the frame).
- Back to `fit` for the reveal at 03:28:17.0, then hold the reaction from 03:28:21.5 until it fades.

## Looks (edit styles)

Every clip carries a context block for the whole clip (who + what is happening, emoji at the end).
A day's clips rotate through four looks (clipper/styles.py), all approved from reference reels:
seam_block (white boxes on the facecam/gameplay seam, captions two words at a time with the spoken
word in green), seam_captions (black title box, big outlined captions), karaoke (red title tag at the
top, spoken word in yellow), meme_box (whole stream cut to 4:3 on black, box above, captions below,
a meme sticker for 0.9 s on the reaction, never covering the webcam).

Captions: a word appears exactly when it is said, never before (no spoilers); words not said yet are
invisible but keep their place. Hate slurs skip the clip; casual swears are masked (N****).
