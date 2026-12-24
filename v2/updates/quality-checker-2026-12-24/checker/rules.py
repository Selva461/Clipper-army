"""Turns the numbers into findings. `block` stops the video; `note` is written down and counted, but does not stop it alone.

Where a limit comes from is said beside it: STANDARD (published), OURS (measured on our own good and bad videos, 24 Dec 2026)
or JUDGEMENT (sensible, not yet tested against views). Never loosen a limit to let a video through: fix the video."""
from __future__ import annotations

from dataclasses import asdict, dataclass

SHORT_MAX = 180


@dataclass
class Finding:
    rule: str
    block: bool
    text: str
    at: float | None = None
    known: bool = False                    # a mistake that was already on the list: a bad mistake

    def dict(self) -> dict:
        return asdict(self)


def spans(pairs, limit=4) -> str:
    return ", ".join(f"{a:g}-{b:g} s" for a, b in pairs[:limit]) + (f" and {len(pairs) - limit} more" if len(pairs) > limit else "")


def times(at, limit=6) -> str:
    return ", ".join(f"{t:g} s" for t in at[:limit]) + (f" and {len(at) - limit} more" if len(at) > limit else "")


def but_the_end(pairs, secs: float, allowed: float) -> list:
    """All stretches, except one that is simply how the video ends: it touches the end and is short."""
    return [p for p in pairs if not (p[1] >= secs - 0.5 and p[1] - p[0] <= allowed)]


def picture(m: dict) -> list[Finding]:
    out, secs, wide = [], m["seconds"], m["width"] > m["height"]
    add = lambda rule, block, text, at=None: out.append(Finding(rule, block, text, at))
    if min(m["width"], m["height"]) < 1080:
        add("size", True, f"the picture is {m['width']}x{m['height']}, smaller than full HD")                                  # OURS, runbook R9.1
    inside = but_the_end(m["black"], secs, 1.0)
    if inside:
        add("black", True, f"black picture at {spans(inside)}", inside[0][0])                                                   # STANDARD practice in broadcast checking
    still = but_the_end(m["frozen"], secs, 2.5)                                                                              # an end card may stand still
    if still:
        add("frozen", True, f"the picture freezes at {spans(still)}", still[0][0])
    flash = [p for p in m["flashes"] if p[1] - p[0] >= 0.5]
    if flash:
        add("flashing", True, f"strong flashing at {spans(flash)} (can trigger seizures)", flash[0][0])                         # STANDARD: WCAG 2.3.1, 3 flashes a second
    if m["glitches"]:
        add("wrong_frame", len(m["glitches"]) >= 2, f"a single wrong picture flashes by at {times(m['glitches'])}", m["glitches"][0])
    share = 60 * len(m["stutters"]) / max(secs, 1)
    if share >= 6:                                                                                                          # OURS: good videos 0-3 a minute, stuttering one 80
        add("stutter", share >= 20, f"the motion stutters: {len(m['stutters'])} repeated pictures, first at {times(m['stutters'], 3)}", m["stutters"][0])
    rush = sum(b - a for a, b in m["rushing"])
    if m["rushing"]:
        add("rushing", rush >= 0.10 * secs, f"things rush past too fast to see at {spans(m['rushing'])}", m["rushing"][0][0])    # OURS
    dead = sum(b - a for a, b in m["dead"])
    if dead >= 3:
        add("dead_picture", dead >= 0.4 * secs, f"almost nothing moves for {dead:.0f} of {secs:.0f} s, at {spans(m['dead'])}", m["dead"][0][0])
    if m["motion"] < 8 and dead < 0.4 * secs:                                                                               # OURS: Segment Zero's Shorts 19-45, ours 4-13
        add("little_motion", False, f"little movement overall ({m['motion']}; the strong 3D channels have 19-45)")
    if m["first_second"] < 0.3:
        add("still_start", False, "the first second hardly moves", 0.0)                                                      # JUDGEMENT, animation rule 13
    limit = 15 if wide else 10
    if m["longest_shot"] > limit and m["motion"] < 8:
        add("long_shot", False, f"one shot stays {m['longest_shot']:.0f} s without much movement")                           # JUDGEMENT, animation rule 18
    flicks = [b for a, b in zip([0, *m["cuts"]], m["cuts"]) if 0 < b - a < 0.4]
    if flicks:
        add("flick_cut", len(flicks) >= 3, f"shots shorter than 0.4 s end at {times(flicks)}", flicks[0])                     # JUDGEMENT
    return out


def sounds(m: dict) -> list[Finding]:
    s, secs = m["sound"], m["seconds"]
    if s is None:
        return [Finding("no_sound", True, "there is no sound track")]
    out = []
    if not -16 <= s["loudness"] <= -12:                                                                                      # OURS, runbook R9.1: -14 LUFS
        out.append(Finding("loudness", True, f"loudness is {s['loudness']:g} LUFS, it should be -14"))
    if s["peak"] > -0.5:                                                                                                     # runbook -1 dBTP; AAC adds a little
        out.append(Finding("peak", True, f"the sound peaks at {s['peak']:g} dB and can crackle"))
    quiet = [p for p in but_the_end(s["quiet"], secs, 1.5) if p[1] - p[0] >= 1.0]
    if quiet:
        out.append(Finding("silence", any(b - a >= 2.5 for a, b in quiet), f"complete silence at {spans([(round(a, 1), round(b, 1)) for a, b in quiet])}", quiet[0][0]))
    if s["quiet"] and s["quiet"][0][0] < 0.05 and s["quiet"][0][1] > 0.5:
        out.append(Finding("late_sound", True, f"the first {s['quiet'][0][1]:.1f} s are silent", 0.0))
    if s["end_db"] > -20:
        out.append(Finding("cut_off", False, "the sound is chopped off at the end", round(secs, 1)))
    return out


def speech(pace: dict, heard: dict | None, reading: dict | None, secs: float, wide: bool) -> list[Finding]:
    out = []
    add = lambda rule, block, text, at=None: out.append(Finding(rule, block, text, at))
    if pace["words"] < 5:
        return [Finding("no_voice", heard is not None, "no narration could be heard")]
    top = 200 if wide else 300                                                                                               # runbook R7.2: Shorts up to 290, long 150-170
    if pace["wpm"] > top:
        add("too_fast", True, f"the voice speaks {pace['wpm']} words a minute, more than {top}")
    if pace["starts"] > (3.0 if wide else 1.5):
        add("late_voice", not wide, f"the voice starts only at {pace['starts']} s", 0.0)
    if pace["pause"][0] > 4:
        add("long_pause", False, f"nobody speaks for {pace['pause'][0]} s", pace["pause"][1])
    if heard:
        if heard["understood"] < 0.85:
            add("unclear_voice", True, f"only {heard['understood']:.0%} of the words can be understood: the voice is unclear or the music covers it")
        for x in heard["lost"][:4]:
            add("lost_words", len(x["words"].split()) >= 5, f"written but not heard: \"{x['words']}\"", x["at"])
        if abs(heard["late"]) > 0.4:
            add("captions_off", True, f"the captions are {abs(heard['late'])} s {'early' if heard['late'] > 0 else 'late'}")
    if reading:
        if reading["quick"]:                                                                                                 # STANDARD: Netflix 20 a second; speech-paced captions get 25
            q = reading["quick"]
            add("quick_captions", len(q) >= 3, f"{len(q)} captions are too quick to read, first \"{q[0]['text'][:40]}\"", q[0]["at"])
        if reading["overlap"]:
            add("caption_overlap", True, f"captions overlap at {times(reading['overlap'])}", reading["overlap"][0])
        if reading["ends"] > secs + 0.3:
            add("captions_past_end", True, "the captions go on after the video ends")
    return out
