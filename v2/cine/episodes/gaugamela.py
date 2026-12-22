"""Gaugamela, 331 BC: Alexander against Darius III. About 11 minutes.

Facts follow Arrian, Anabasis of Alexander, books 2-3 (2.11-12, 2.25, 3.7-15, 3.21-22), with Plutarch's Life of Alexander 31-33.
Arrian's army sizes for the Persians are not believed by modern historians; the narration says so.
Battle screen: Persians at the top facing south, Macedonians at the bottom facing north (Alexander's right = screen right).
"""
from render_common import MACE_C, PERSIA_C

TITLE = "Darius Built the Perfect Battlefield — Until Alexander Walked Off the Edge of It"

PLACES = {"Pella": (22.52, 40.75), "Hellespont": (26.4, 40.2), "Granicus": (27.3, 40.25), "Issus": (36.2, 36.85),
          "Tyre": (35.2, 33.27), "Gaza": (34.45, 31.5), "Memphis": (31.25, 29.85), "Alexandria": (29.92, 31.2),
          "Thapsacus": (38.2, 35.9), "Gaugamela": (43.4, 36.55), "Arbela": (44.01, 36.19), "Babylon": (44.42, 32.54),
          "Susa": (48.25, 32.19), "Persepolis": (52.89, 29.93), "Ecbatana": (48.5, 34.8)}
REGIONS = {
    "persia": [[(26.5, 40.3), (30, 41.2), (36, 41.6), (41, 41.5), (45, 41.2), (50, 40), (58, 38), (60, 30), (57, 25), (50, 28), (48, 30),
                (44, 29), (37, 28), (33, 27), (30, 29.5), (25.5, 31.2), (25.8, 32.2), (29, 31.6), (32, 31.3), (34.5, 32.6), (35.5, 35.6),
                (31, 36.6), (28, 36.6), (26.4, 38.3)]],
    "macedon": [[(20.6, 39.8), (21.0, 41.2), (23.0, 41.6), (24.8, 41.3), (24.4, 40.6), (23.0, 40.2), (22.0, 39.6)],
                [(19.5, 37.0), (24.0, 38.0), (24.2, 39.5), (22.3, 40.0), (20.2, 39.5)]],
    "alex_west": [[(26.5, 40.3), (30, 41.2), (36, 41.6), (37.5, 37.5), (36.6, 36.2), (35.5, 35.6), (36.4, 33.5), (34.9, 29.5), (33, 27),
                   (30, 29.5), (25.5, 31.2), (25.8, 32.2), (29, 31.6), (32, 31.3), (34.5, 32.6), (35.5, 35.6), (31, 36.6), (28, 36.6), (26.4, 38.3)]],
}
MAP_LABELS = [("ASIA MINOR", (32.5, 38.9), 38), ("MESOPOTAMIA", (42.8, 34.2), 36), ("PERSIS", (52.5, 31.0), 36), ("EGYPT", (30.5, 27.5), 38),
              ("ARABIA", (41.0, 29.0), 38), ("MACEDONIA", (22.3, 41.7), 30), ("Black Sea", (35.0, 43.0), 40)]

EAST = (37.0, 35.5, 2800)
MESO = (42.5, 35.2, 1100)
FIELD = (43.6, 36.4, 160)

S0 = {
    "plc": (1580, 250, 400, 70, 0), "pc": (960, 250, 600, 80, 0), "prc": (330, 250, 320, 70, 0), "ch": (960, 370, 900, 26, 0),
    "*Darius": (960, 190, 0, 0, 0),
    "phal": (900, 730, 520, 90, 0), "hyp": (1210, 730, 120, 80, 0), "comp": (1385, 730, 190, 80, 0), "thess": (470, 730, 190, 80, 0),
    "res": (900, 860, 520, 36, 0), "fgr": (1530, 800, 80, 140, 0), "fgl": (330, 800, 80, 140, 0),
    "*Alexander": (1380, 650, 0, 0, 0), "brk": (680, 400, 200, 60, 0),
}


def st(base=None, **kw):
    s = dict(base or S0)
    s.update(kw)
    return s


def on(s, *keys):
    return {k: s[k][:4] + (1,) for k in keys}


PERS = st(**on(S0, "plc", "pc", "prc", "ch", "*Darius"))
FULL = st(PERS, **on(S0, "phal", "hyp", "comp", "thess", "res", "fgr", "fgl", "*Alexander"))


def shift(s, dx, keys):
    return {k: (s[k][0] + dx,) + s[k][1:] for k in keys}


MAC = ("phal", "hyp", "comp", "thess", "res", "fgr", "fgl", "*Alexander")
OBL = st(FULL, **shift(FULL, 150, MAC), plc=(1660, 280, 380, 70, 1))
CHAR = st(OBL, ch=(1100, 620, 600, 26, 0))
GAP = st(CHAR, plc=(1700, 380, 340, 70, 1), fgr=(1700, 700, 80, 140, 1), pc=(900, 250, 560, 80, 1))
WEDGE = st(GAP, comp=(1270, 340, 170, 110, 1), hyp=(1270, 480, 130, 90, 1), **{"*Alexander": (1270, 265, 0, 0, 1)})
FLEE = st(WEDGE, **{"*Darius": (900, -40, 0, 0, 1)}, pc=(900, 230, 560, 80, 0.35), comp=(1100, 250, 170, 110, 1), **{"*Alexander": (1100, 180, 0, 0, 1)})
CRISIS = st(FLEE, prc=(470, 560, 260, 70, 1), thess=(470, 700, 190, 80, 1), brk=(200, 880, 200, 60, 1), res=(900, 900, 520, 36, 1))
RETURN = st(CRISIS, comp=(620, 470, 170, 90, 1), **{"*Alexander": (620, 400, 0, 0, 1)}, prc=(330, 420, 260, 60, 0.5), brk=(200, 960, 200, 60, 0))
END = st(RETURN, prc=(300, 80, 200, 60, 0), plc=(1840, 120, 180, 60, 0), pc=(900, 100, 300, 60, 0))

M, P = MACE_C, PERSIA_C
PHASES = {
    "g_coldopen": (GAP, WEDGE, [([(1530, 650), (1290, 420)], 0.1, 0.6, M)], [("Alexander turns his cavalry into the gap", 0.1)]),
    "g_coldopen_flee": (WEDGE, FLEE, [([(1270, 300), (1020, 230)], 0.0, 0.5, M), ([(900, 180), (900, -40)], 0.35, 0.9, P)], [("Darius flees", 0.4)]),
    "g_deploy_p": (S0, PERS, [], [("Darius's line, chariots in front, on levelled ground", 0.2)]),
    "g_deploy_m": (PERS, FULL, [], [("Alexander's army, with a second line facing backwards if needed", 0.2)]),
    "g_oblique": (FULL, OBL, [([(1380, 600), (1600, 600)], 0.0, 0.6, M), ([(1580, 330), (1680, 330)], 0.3, 0.8, P)],
                  [("Alexander edges right, off the levelled ground", 0.2)]),
    "g_chariots": (OBL, CHAR, [([(960, 390), (1100, 600)], 0.0, 0.5, P)], [("The scythed chariots charge, and fail", 0.2)]),
    "g_gap": (CHAR, GAP, [([(1600, 300), (1720, 360)], 0.0, 0.5, P)], [("Darius's left stretches to follow, and a gap opens", 0.2)]),
    "g_wedge": (GAP, WEDGE, [([(1530, 650), (1290, 420)], 0.0, 0.6, M)], [("The wedge drives into the gap", 0.2)]),
    "g_flee": (WEDGE, FLEE, [([(1270, 300), (1020, 230)], 0.0, 0.5, M), ([(900, 180), (900, -40)], 0.3, 0.9, P)], [("Darius turns his chariot and flees", 0.3)]),
    "g_crisis": (FLEE, CRISIS, [([(470, 280), (470, 540)], 0.0, 0.5, P), ([(680, 330), (680, 800), (290, 870)], 0.2, 0.8, P)],
                 [("Parmenion's wing is in trouble", 0.15)]),
    "g_return": (CRISIS, RETURN, [([(1100, 260), (800, 330), (640, 450)], 0.0, 0.6, M)], [("Alexander turns back to save his left", 0.2)]),
    "g_end": (RETURN, END, [], [("The Persian army dissolves", 0.2)]),
}
LABELS = {"plc": "Bactrians & Scythians", "pc": "Royal Guard & Greek mercenaries", "prc": "Mazaeus's cavalry", "ch": "200 SCYTHED CHARIOTS",
          "phal": "PHALANX", "hyp": "Hypaspists", "comp": "COMPANIONS", "thess": "Parmenion", "res": "second line", "fgr": "", "fgl": "",
          "brk": "Persian horse"}
COLORS = {"plc": (70, 130, 100), "pc": (40, 100, 70), "prc": (70, 130, 100), "ch": (120, 100, 60), "phal": M, "hyp": (170, 70, 140),
          "comp": (120, 30, 100), "thess": (170, 70, 140), "res": (130, 60, 110), "fgr": (150, 90, 140), "fgl": (150, 90, 140), "brk": (70, 130, 100)}
BATTLE = dict(phases=PHASES, labels=LABELS, colors=COLORS, big="phal", crescent=False, river=None, darken=("g_end",),
              features=[(380, 150, 1540, 450, "ground levelled for the chariots")])


def ch(n, name):
    return (("chapter", f"Chapter {n}: {name}"), "")


SEGMENTS = [
    (("battle", "g_coldopen"),
     "The first of October, three hundred and thirty one B C. A wide plain in what is now northern Iraq. "
     "The Persian king has spent days flattening this ground so his chariots can run on it. His line is far longer than the enemy's. "
     "And on the far right of the enemy line, a young king has just found a hole in it."),
    (("battle", "g_coldopen_flee"),
     "He turns his heavy cavalry into a wedge and drives it straight through the gap, towards the centre of the Persian line, "
     "towards the king himself. And the king of kings, ruler of the largest empire the world had yet seen, turns his chariot around and runs."),
    (("map", MESO, [("tint", "persia", "persia"), ("pulse", "Gaugamela"), ("title", "GAUGAMELA", "1 October 331 BC"), ("date", "331 BC")]),
     "The Persian king was Darius the Third. The young king was Alexander of Macedon, twenty five years old. "
     "This is the story of the battle of Gaugamela, and of how Darius built the perfect battlefield, and Alexander simply refused to fight on it."),

    ch(1, "A king who would not stop"),
    (("map", EAST, [("tint", "persia", "persia"), ("tint", "macedon", "macedon"), ("mark", "Pella", "Pella", "macedon", "l"),
                    ("route", ["Pella", "Hellespont", "Granicus"], "macedon"), ("swords", "Granicus", "Granicus, 334 BC"), ("date", "334 BC")]),
     "To understand Gaugamela, go back three years. In three hundred and thirty four, Alexander crossed the Hellespont from Europe into Asia "
     "with an army of Macedonians and Greeks, to make war on the Persian Empire, which stretched from Egypt and the Aegean to the borders of India. "
     "At the river Granicus, he led his cavalry across the water into the Persian line and won his first battle in Asia."),
    (("map", EAST, [("tint", "persia", "persia"), ("route", ["Granicus", (31.0, 38.6), (34.5, 37.3), "Issus"], "macedon"), ("swords", "Issus", "Issus, 333 BC"), ("date", "333 BC")]),
     "A year later, at Issus, on the coast where Turkey meets Syria, he met Darius himself. Alexander charged towards the king, and Darius fled the field, "
     "leaving behind his chariot, his bow, and, Arrian says, his mother, his wife and his children, who were taken prisoner and treated with honour."),
    (("map", EAST, [("tint", "persia", "persia"), ("tint", "alex_west", "macedon", "grow"), ("route", ["Issus", "Tyre", "Gaza", "Memphis"], "macedon"),
                    ("mark", "Tyre", "Tyre", "ink", "l"), ("mark", "Alexandria", "Alexandria", "macedon", "l"), ("date", "332 - 331 BC")]),
     "Alexander did not chase him. He turned south and took the whole coast first. The island city of Tyre held out for seven months, until he built a causeway out to it. "
     "Egypt surrendered without a fight, and he founded a city there that still carries his name, Alexandria."),
    (("quote", "\"If I were Alexander, I would accept.\" \"So would I, if I were Parmenion.\"",
      "Parmenion and Alexander, after Arrian 2.25 and Plutarch"),
     "Darius offered peace: ten thousand talents, every land west of the Euphrates, and his daughter in marriage. "
     "Arrian says the old general Parmenion told Alexander that if he were Alexander, he would accept. Alexander replied that so would he, if he were Parmenion."),

    ch(2, "The battlefield Darius built"),
    (("map", MESO, [("tint", "persia", "persia"), ("route", ["Thapsacus", (40.5, 36.6), (42.6, 36.9), "Gaugamela"], "macedon"),
                    ("mark", "Babylon", "Babylon", "persia", "l"), ("mark", "Arbela", "Arbela", "persia", "r"), ("date", "September 331 BC")]),
     "Darius used the time to gather an army from every corner of his empire, and to choose his ground. Alexander crossed the Euphrates and then the Tigris. "
     "A few nights later, Arrian records, there was an eclipse of the moon, which astronomers today date to the twentieth of September, three hundred and thirty one."),
    (("map", FIELD, [("mark", "Gaugamela", "Gaugamela", "persia"), ("mark", "Arbela", "Arbela", "persia", "l"),
                     ("box", ["Arrian's figures for Darius:", "40,000 cavalry, 1,000,000 infantry", "200 scythed chariots, 15 elephants"]), ("date", "September 331 BC")]),
     "Darius waited on a broad plain near a village called Gaugamela. He had the ground levelled so that his two hundred scythed chariots, with blades fixed to their wheels, "
     "could charge at full speed. Arrian gives him forty thousand cavalry and a million infantry. No modern historian believes that number. "
     "But his army was certainly far larger than Alexander's, which Arrian puts at about forty thousand infantry and seven thousand cavalry."),
    (("battle", "g_deploy_p"),
     "On a plain like this, the bigger army should win. It can stretch its line beyond the enemy's ends, wrap around them, and strike from behind. "
     "Every Persian advantage, the numbers, the chariots, the horsemen, worked best on exactly this flat ground."),

    ch(3, "The night before"),
    (("map", FIELD, [("mark", "Gaugamela", "Gaugamela", "persia"), ("date", "30 September 331 BC")]),
     "The night before the battle, Parmenion urged Alexander to attack in the dark. Arrian says Alexander answered that he would not steal his victory. "
     "Darius, afraid of exactly that night attack, kept his whole army standing in its ranks until dawn. The Persians went into battle having had no sleep."),
    (("battle", "g_deploy_m"),
     "Alexander drew up his army with the phalanx of Macedonian pikemen in the centre, the elite infantry called the hypaspists beside them, "
     "and himself with the Companion cavalry on the right. Parmenion held the left with the Thessalian horse. "
     "And behind the whole army he placed a second line, with orders to turn around and face backwards if the Persians got behind them."),

    ch(4, "Walking off the edge"),
    (("battle", "g_oblique"),
     "When the battle began, Alexander did not advance straight ahead. He led his army forward and to the right, at an angle, edging along the Persian line. "
     "Darius moved his own left to keep pace. The Macedonians were drifting towards the edge of the ground Darius had levelled, where his chariots would be useless."),
    (("battle", "g_chariots"),
     "Darius could not let that happen. He sent his cavalry from the left to stop the movement, and launched the scythed chariots. "
     "They did little harm. Light infantry in front of Alexander's line threw javelins at the horses and pulled the drivers down. "
     "Where chariots did reach the line, the soldiers opened their ranks, let them through, and the grooms behind caught them."),
    (("battle", "g_gap"),
     "To keep up with Alexander, more and more Persian horsemen rode out to the left. The Persian line stretched, and stretched, "
     "until a gap opened in it, between the cavalry on the left and the infantry in the centre."),

    ch(5, "The wedge"),
    (("battle", "g_wedge"),
     "This is the moment our story began. Alexander turned the Companion cavalry into a wedge, with part of the phalanx following, "
     "and drove straight into the gap, heading for the centre, where Darius stood in his chariot."),
    (("battle", "g_flee"),
     "Arrian says that Darius, who had been afraid since the start, was the first to turn and flee. For the second time in two years, the Persian king left his army on the field. "
     "Around him, the centre of the Persian line began to come apart."),

    ch(6, "The left wing"),
    (("battle", "g_crisis"),
     "But the battle was not over. On the Macedonian left, Parmenion was being pressed hard by the Persian right under Mazaeus. "
     "Persian and Indian horsemen broke through a gap in the Macedonian line and rode for the baggage camp behind it. "
     "The second line turned around, as it had been told to, and attacked them from behind."),
    (("battle", "g_return"),
     "Parmenion sent riders to Alexander asking for help. Alexander gave up the chase and turned back. On the way he ran into a mass of Persian cavalry trying to escape, "
     "and Arrian calls what followed the fiercest cavalry fight of the day. About sixty Companions were killed, and his closest friend, Hephaestion, was wounded."),

    ch(7, "The empire falls"),
    (("battle", "g_end"),
     "By evening the Persian army had dissolved. Alexander rode through the night after Darius, as far as Arbela, more than a hundred kilometres away, "
     "and captured his chariot, his bow and his treasure. Darius himself escaped. Arrian's figures for the dead are not believed by anyone: "
     "about a hundred Macedonians, and three hundred thousand Persians."),
    (("map", MESO, [("tint", "persia", "macedon", "grow"), ("route", ["Gaugamela", "Arbela", "Babylon", "Susa", "Persepolis"], "macedon"),
                    ("mark", "Babylon", "Babylon", "macedon", "l"), ("mark", "Persepolis", "Persepolis", "macedon"), ("date", "331 - 330 BC")]),
     "Babylon opened its gates. Susa surrendered its treasury. Persepolis, the ceremonial capital, was taken and burned. "
     "The next summer, Darius was murdered by his own officers while still running east. The empire he ruled now belonged to Alexander."),
    (("battle", "g_oblique"),
     "Darius did everything right before the battle. He chose the ground, levelled it, and brought the bigger army. "
     "Alexander won by refusing to stand where Darius wanted him, and by waiting for the one moment the bigger army would stretch too far."),
    (("map", (9.0, 40.5, 2900), [("title", "NEXT ON EMPERORS AT WAR", "Subscribe so you don't miss it")]),
     "Next time on Emperors at War: another general who won by refusing the fight his enemy wanted. Subscribe so you don't miss it."),
]

BATTLE_CHAPTERS = ("Chapter 4: Walking off the edge", "Chapter 5: The wedge", "Chapter 6: The left wing")
SHORTS = [("gaugamela_coldopen", [0, 1, 2], "He found the one gap in a giant army"), ("gaugamela_chariots", [16, 17, 18], "200 scythed chariots vs Alexander")]

COLD_OPEN = "The gap in a giant army"
BLURB = ("Gaugamela, northern Mesopotamia, 1 October 331 BC. Darius III chose the battlefield himself. He had the ground levelled so his 200 "
         "scythed chariots could charge at full speed, and he lined up an army so wide that it overlapped Alexander's on both ends. "
         "Alexander's answer was to march his whole army sideways, to the right, off the ground Darius had prepared. As the Persian line stretched "
         "to follow him, a gap opened in it, and Alexander led his Companion cavalry in a wedge straight through it towards the king.\n\n"
         "This episode follows Alexander from Macedon to the Tigris: the victories at the Granicus and Issus, Darius's peace offers, "
         "the chariots, the wedge, the crisis on Parmenion's left wing, and why Alexander turned back instead of chasing Darius.")
SOURCES = ("Arrian, The Anabasis of Alexander, books 2 and 3 (3.7-3.15)\n"
           "Plutarch, Life of Alexander (31-33)\n"
           "Persian army sizes in the ancient sources run into the hundreds of thousands; modern historians do not believe them, "
           "and the episode says so. All numbers are ancient estimates.")
TAGS = "#history #alexanderthegreat #gaugamela #persia #ancienthistory"
THUMB = dict(crop=(300, 80, 1671, 851), lines=[("HE FOUND", 96, (245, 236, 210)), ("ONE GAP", 140, (220, 50, 40)), ("IN A GIANT ARMY", 72, (245, 236, 210))])
