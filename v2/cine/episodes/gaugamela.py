"""Gaugamela, 331 BC: Alexander against Darius III. About 11 minutes.

Facts follow Arrian, Anabasis of Alexander, books 2-3 (2.11-12, 2.25, 3.7-15, 3.21-22), with Plutarch's Life of Alexander 6, 18, 31-33.
Arrian's army sizes for the Persians are not believed by modern historians; the narration says so.
Battle screen: Persians at the top facing south, Macedonians at the bottom facing north (Alexander's right = screen right).
"""
from render_common import MACE_C, PERSIA_C

TITLE = "Darius Built the Perfect Battlefield — Until Alexander Walked Off the Edge of It"

PLACES = {"Gordium": (31.99, 39.65), "Pella": (22.52, 40.75), "Hellespont": (26.4, 40.2), "Granicus": (27.3, 40.25), "Issus": (36.2, 36.85),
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
     "{PURPLE AGAINST GREEN} Two armies on a big, flat field. Green is Persia, the biggest empire in the world. Purple is a young king called Alexander. Green has far more soldiers. "
     "{^LOOK. A GAP.} And then, just for a moment, a hole opens in the green line. And Alexander sees it."),
    (("battle", "g_coldopen_flee"),
     "{HE GOES STRAIGHT FOR IT} He turns his horses, and he races straight into the gap, straight at the king of Persia. {THE KING RUNS} And the most powerful man in the world turns his chariot around, and runs away."),
    (("hero", "alexander", "ALEXANDER", "He leads the purple army", "g_deploy_m"),
     "This is Alexander. He is twenty five years old, and he is king of a small country called Macedon, north of Greece. {HE ALWAYS GOES FIRST} When there is a fight, he does not watch from a hill. He rides in front."),
    (("hero", "darius", "DARIUS", "He leads the green army", "g_deploy_p"),
     "And this is Darius. He is the king of kings. His empire once went all the way from Egypt almost to India. {HE HAS EVERYTHING} He has more land, more gold, and many more soldiers. So how does he lose?"),
    (("map", MESO, [("tint", "persia", "persia"), ("pulse", "Gaugamela"), ("title", "GAUGAMELA", "1 October 331 BC")]),
     "They met in what is now the north of Iraq, at a place called Gaugamela. Darius had built the perfect battlefield. And Alexander beat him with one very simple idea. He did not stand where he was supposed to."),

    ch(1, "The king who would not stop"),
    (("quote", "The horse was afraid of its own shadow.", "Alexander and Bucephalus, retold from Plutarch, Life of Alexander 6", "alexander"),
     "First, one story, so you know who he is. When Alexander was a boy, somebody brought his father a beautiful, wild horse. Nobody could ride it. All the grown men tried, and it threw every one of them off. "
     "But Alexander noticed something. The horse was afraid of its own shadow. So he gently turned it to face the sun, and the shadow was gone. Then he jumped on, and rode away. "
     "He called the horse Bucephalus, and he was still riding him at Gaugamela."),
    (("map", EAST, [("tint", "persia", "persia"), ("tint", "macedon", "macedon"), ("mark", "Pella", "Alexander's home", "macedon", "l"),
                    ("route", ["Pella", "Hellespont", "Granicus"], "macedon"), ("swords", "Granicus", "First win")]),
     "{A SMALL KING ATTACKS A GIANT} Three years before this, Alexander crossed the sea from Europe into Asia, to attack the Persian Empire. It was like a small dog running at a bear. "
     "{WIN NUMBER ONE} The first Persian army was waiting for him behind a river. He rode straight through the water, and won."),
    (("map", EAST, [("tint", "persia", "persia"), ("route", ["Granicus", (29.5, 38.0), "Gordium"], "macedon"), ("mark", "Gordium", "The knot", "macedon")]),
     "{THE KNOT NOBODY COULD OPEN} Then he came to a town with a famous old knot. People said that whoever opened it would rule all of Asia. Many people had tried, and pulled, and given up. "
     "{HE CUT IT} The story goes that Alexander looked at it, pulled out his sword, and just cut it in half. Remember that. When a game is too hard, he changes the rules."),
    (("map", EAST, [("tint", "persia", "persia"), ("route", ["Granicus", (31.0, 38.6), (34.5, 37.3), "Issus"], "macedon"), ("swords", "Issus", "Second win")]),
     "{WIN NUMBER TWO} The next year, Darius came himself, with a huge army. Alexander charged right at him, and Darius ran. "
     "{HE LEFT HIS FAMILY BEHIND} He ran so fast that he left his family behind. His mother, his wife, and his children. Arrian, an old writer, says Alexander treated them kindly."),
    (("map", EAST, [("tint", "persia", "persia"), ("tint", "alex_west", "macedon", "grow"), ("route", ["Issus", "Tyre", "Gaza", "Memphis"], "macedon"),
                    ("mark", "Tyre", "Tyre", "ink", "l"), ("mark", "Alexandria", "Alexandria", "macedon", "l")]),
     "{HE DID NOT CHASE THE KING} Alexander did not run after him. First, he took all the cities by the sea. One of them, Tyre, was on an island. So what did he do? {HE BUILT A ROAD ACROSS THE WATER} He built a road across the water to reach it. It took him seven months. "
     "Then Egypt opened its doors, and he started a city there, and named it after himself. Alexandria. It is still there today."),
    (("quote", "\"I would say yes, if I were you.\" \"So would I, if I were you.\"",
      "Parmenion and Alexander, retold from Arrian 2.25 and Plutarch", "parmenion"),
     "Now Darius was worried, and he offered a deal. A mountain of silver, a huge part of his empire, and his daughter to marry. Just stop. "
     "Alexander had an old general, called Parmenion. He said, if I were Alexander, I would say yes. And Alexander said, so would I, if I were Parmenion. The answer was no."),

    ch(2, "The perfect battlefield"),
    (("map", MESO, [("tint", "persia", "persia"), ("route", ["Thapsacus", (40.5, 36.6), (42.6, 36.9), "Gaugamela"], "macedon"),
                    ("mark", "Babylon", "Babylon", "persia", "l"), ("mark", "Arbela", "Arbela", "persia", "r")]),
     "{DARIUS GETS READY} So Darius got ready for one last, giant fight. He called soldiers from every corner of his empire. And this time, he picked the place. {THE MOON WENT DARK} While Alexander was marching there, the moon went dark in the night sky. It was an eclipse. "
     "And because we can work out when that happened, we know the date of this battle almost to the day."),
    (("map", FIELD, [("mark", "Gaugamela", "Gaugamela", "persia"), ("mark", "Arbela", "Arbela", "persia", "l")]),
     "{HE MADE THE GROUND FLAT} Darius had a secret weapon. Two hundred chariots, with long blades on the wheels. But chariots hate bumps. So he made the whole field flat for them, like a race track. "
     "{A MILLION SOLDIERS?} Arrian says Darius had a million soldiers. Nobody believes that today. But his army was much bigger. Alexander had about forty seven thousand."),
    (("battle", "g_deploy_p"),
     "{THIS LINE IS TOO LONG} Look how long the green line is. That is the danger. If you have more men, you can reach around the other army, on both sides, and hug it to death. "
     "{BLADES ON THE WHEELS} And in front of them all stand the chariots, waiting for their nice flat road. On this field, Darius should win."),

    ch(3, "The night before"),
    (("map", FIELD, [("mark", "Gaugamela", "Gaugamela", "persia"), ("pulse", "Gaugamela")]),
     "{ATTACK IN THE DARK?} The night before, Parmenion said, let's attack now, while it is dark. Alexander said no. I will not steal my victory. "
     "{ONE ARMY SLEPT. ONE DID NOT.} But Darius was afraid he would do exactly that. So he made his whole army stand there all night, wide awake, holding their weapons. In the morning, one army had slept. The other one had not."),
    (("quote", "It feels like we have already won.", "retold from Plutarch, Life of Alexander 32", "alexander"),
     "And when the sun came up, Alexander was still in bed. He was sleeping so well that Parmenion had to walk into his tent and call his name. How can you sleep like that, he asked, before the biggest fight of your life? "
     "Alexander smiled. He said it felt like they had already won. Because at last, he did not have to run after Darius. Darius was right there."),
    (("battle", "g_deploy_m"),
     "Here is Alexander's army. {A WALL OF LONG SPEARS} In the middle, he puts a wall of men with giant spears, longer than a car. Parmenion is on the left. {ALEXANDER IS ON THE RIGHT} Alexander is on the right, with his best riders. "
     "{^A SECOND LINE, JUST IN CASE} And behind them all, he puts a second line, with one job. If the enemy gets behind us, turn around."),

    ch(4, "Walking sideways"),
    (("battle", "g_oblique"),
     "The battle starts. And Alexander does something odd. He does not go forward. {^HE WALKS SIDEWAYS} He walks his army sideways, to the right. Why? Because over there, the ground is not flat. If he gets there, the chariots can't use their race track. "
     "{DARIUS HAS TO FOLLOW} Darius can see it happening. So he has to stretch his line, to keep up."),
    (("battle", "g_chariots"),
     "{SEND THE CHARIOTS} Darius can't wait any longer. He sends the chariots. Two hundred of them, blades spinning, straight at the wall of spears. {STEP ASIDE} And Alexander's men just step aside. They open their lines, and let them through. "
     "Others throw spears at the drivers, and grab the horses. {THE SECRET WEAPON FAILS} The secret weapon is finished, and it did almost nothing."),
    (("battle", "g_gap"),
     "{STRETCH, STRETCH, STRETCH} But Alexander keeps moving right. And the Persian riders keep following him. The green line stretches, and stretches, like a rubber band. {^SNAP. THERE IS THE GAP.} And then it snaps. A gap opens, right next to the middle."),

    ch(5, "Into the gap"),
    (("battle", "g_wedge"),
     "This is the moment from the start of our story. {THIS IS WHAT HE WAITED FOR} Alexander has been waiting for this all day. He puts his riders in the shape of an arrow, with himself near the tip. {STRAIGHT AT THE KING} And he charges into the gap. Not at the soldiers. At the king."),
    (("battle", "g_flee"),
     "{DARIUS SEES HIM COMING} Darius is standing in his chariot, and he sees them coming, closer and closer. {HE RUNS. AGAIN.} And for the second time, he turns around and leaves. And if you see your own king running away, what do you do? The middle of the Persian army starts to fall apart."),

    ch(6, "The hardest choice"),
    (("battle", "g_crisis"),
     "{BUT THE LEFT SIDE IS LOSING} But wait. It is not over. On the other side of the field, Parmenion is in big trouble. There are green riders everywhere. {GREEN BREAKS THROUGH} Some of them ride straight through the line, all the way to the camp at the back. "
     "{^THE SECOND LINE TURNS AROUND} Do you remember the second line, the one with one job? They turn around, and they do it."),
    (("battle", "g_return"),
     "Parmenion sends for help. {CATCH THE KING, OR SAVE HIS FRIENDS?} And now Alexander has to choose. He can keep chasing Darius. That is what he has wanted for years. Or he can go back, and save his friends. {HE GOES BACK} He goes back. "
     "And on the way he runs into the hardest horse fight of the whole day. About sixty of his best riders die there. But his army is saved."),

    ch(7, "King of everything"),
    (("battle", "g_end"),
     "{THE BATTLE IS WON} By the evening, the giant army is gone. Alexander rides all night after Darius. He finds his chariot, his bow, and his gold. {DARIUS GOT AWAY} But not the king. Darius got away."),
    (("map", MESO, [("tint", "persia", "macedon", "grow"), ("route", ["Gaugamela", "Arbela", "Babylon", "Susa", "Persepolis"], "macedon"),
                    ("mark", "Babylon", "Babylon", "macedon", "l"), ("mark", "Persepolis", "Persepolis", "macedon")]),
     "{THE CITIES OPEN THEIR GATES} It didn't matter any more. Babylon, one of the greatest cities in the world, just opened its gates. Then came the next city, and the next, full of treasure. "
     "{THE END OF DARIUS} And Darius? The next summer, his own officers killed him, while he was still running. And Alexander, still in his twenties, ruled it all."),
    (("battle", "g_oblique"),
     "{WHY DID THE BIGGER ARMY LOSE?} So why did the bigger army lose? Darius did a lot of things right. He had more men. He picked the field. He even made it flat. {1. DON'T PLAY HIS GAME} But Alexander did not play his game. He just walked away from it. "
     "{^2. WAIT FOR THE GAP} Then he waited for one mistake. {3. GO ALL IN} And when it came, he was ready."),
    (("map", (9.0, 40.5, 2900), [("title", "NEXT: CANNAE", "How do you beat an army twice your size?")]),
     "Next time, a general lets the enemy win, on purpose. And it turns into one of the most famous traps in history. Subscribe, so you don't miss it."),
]

BATTLE_CHAPTERS = ("Chapter 4: Walking sideways", "Chapter 5: Into the gap", "Chapter 6: The hardest choice")
SHORTS = [("gaugamela_coldopen", [0, 1, 2, 3], "He found the one gap in a giant army"), ("gaugamela_chariots", [22, 23], "200 chariots with blades vs Alexander")]

COLD_OPEN = "The gap in a giant army"
BLURB = ("Gaugamela, northern Mesopotamia, 1 October 331 BC. Darius III chose the battlefield himself. He had the ground levelled so his 200 "
         "scythed chariots could charge at full speed, and he lined up an army so wide that it overlapped Alexander's on both ends. "
         "Alexander's answer was to march his whole army sideways, to the right, off the ground Darius had prepared. As the Persian line stretched "
         "to follow him, a gap opened in it, and Alexander led his Companion cavalry in a wedge straight through it towards the king.\n\n"
         "This episode follows Alexander from Macedon to the Tigris: the victories at the Granicus and Issus, Darius's peace offers, "
         "the chariots, the wedge, the crisis on Parmenion's left wing, and why Alexander turned back instead of chasing Darius.")
SOURCES = ("Arrian, The Anabasis of Alexander, books 2 and 3 (3.7-3.15)\n"
           "Plutarch, Life of Alexander (6, 18, 31-33)\n"
           "Persian army sizes in the ancient sources run into the hundreds of thousands; modern historians do not believe them, "
           "and the episode says so. All numbers are ancient estimates.")
TAGS = "#history #alexanderthegreat #gaugamela #persia #ancienthistory"
THUMB = dict(crop=(300, 80, 1671, 851), lines=[("HE FOUND", 96, (245, 236, 210)), ("ONE GAP", 140, (220, 50, 40)), ("IN A GIANT ARMY", 72, (245, 236, 210))])
