"""The quality checker: every video is measured, watched and compared with past mistakes before it may be posted.

    measure.py   numbers from the file (ffmpeg, no AI)
    words.py     narration and captions: what is heard against what was written (Whisper, on this laptop)
    rules.py     which numbers are wrong, and how badly
    watch.py     Gemini watches (free key): scores, faults with times, past mistakes; every serious fault gets a second, closer look
    lessons.py   the list of past mistakes (lessons.json): each one is checked in every later video
    gate.py      puts it together: pass, fail or wait
"""
