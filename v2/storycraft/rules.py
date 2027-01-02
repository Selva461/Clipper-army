"""Fixed rules from the storytelling playbook (docs/research/storytelling-playbook-2026-12-16.md).

Every number here is a playbook rule or a finding from our 15 Dec outlier study.
Change a number here, not inside the checks.
"""

# Avles's banned robotic words (handbook 6.4). Matched as whole words or phrases.
BANNED_PHRASES = (
    "delve", "furthermore", "moreover", "in conclusion", "unlock", "game-changer",
    "game changer", "revolutionize", "elevate", "embark", "tapestry", "landscape",
    "crucial", "pivotal", "in today's digital age",
)

# Endings the playbook forbids (rule 11): no question, no sequel bait, no outro.
BAD_ENDING_PHRASES = (
    "part 2", "part two", "to be continued", "what would you do", "comment below",
    "let me know", "like and subscribe", "follow for", "stay tuned", "who was wrong",
    "am i wrong", "was i wrong",
)

# Local words a worldwide viewer may not know (rule 12), with a plain swap.
LOCAL_TERMS = {
    "hoa": "the neighborhood committee",
    "homeowners association": "the neighborhood committee",
    "dmv": "the vehicle office",
    "irs": "the tax office",
    "401k": "retirement savings",
    "401(k)": "retirement savings",
    "sat score": "exam score",
    "freshman": "first-year student",
    "sophomore": "second-year student",
    "thanksgiving": "a big family dinner",
    "super bowl": "a big football final",
    "venmo": "a payment app",
    "zelle": "a payment app",
    "cvs": "the pharmacy",
    "walmart": "the supermarket",
    "uni": "university",
}

# Words that mark a turn or reveal (rule 9). Heuristic only.
TURN_MARKERS = ("but", "turns out", "suddenly", "except", "instead", "until", "it was", "only")

# Pace and length. Winners: 155-180 s at 260-335 wpm (OURS, 15 Dec study).
DEFAULT_WPM = 245          # our current Kokoro pace after the 15 Dec speed-up
TARGET_SECONDS = (155, 180)
SHORTS_HARD_CAP_SECONDS = 180

SENTENCE_MAX_WORDS = 15    # sentences mostly under 15 words (handbook 6.4)
SHORT_SENTENCE_SHARE = 0.85
TURN_WINDOW_SECONDS = 30   # a turn at least every 30 s (rule 9)
HOOK_MAX_WORDS = 20

# Score sheet (playbook section 8). 12 items, each 0-2; ship at 18 or more.
SHEET = {
    "hook": "Line 1 is the title, concrete, and hides the last twist",
    "causality": "Every beat joins with therefore or but, never and then",
    "sides": "Hero liked and villain disliked through actions within 20 s",
    "stakes": "Stakes rise in at least three steps, with numbers or pictures",
    "twists": "At least two twists, each with a plant shown earlier",
    "turns": "A turn or new question at least every 30 s",
    "two_falls": "Two falls, with the lowest point around 60-70%",
    "own_action": "The hero escapes through their own earlier action, not luck",
    "justice": "Justice equals the crime",
    "callback_end": "Last line is a callback punchline, then stop",
    "scenes": "Scenes with time, place, objects, dialogue; no summary",
    "worldwide": "Understandable worldwide: no unexplained local terms",
}
PASS_SCORE = 18
