"""Zama, 202 BC: Scipio against Hannibal. About 12 minutes.

Facts follow Polybius, Histories books 10, 11, 14 and 15 (10.14, 11.20-24, 14.1-5, 15.1-19) and Livy books 22, 26-30.
Where a detail rests on one source, the narration says so. Numbers not given by Polybius are avoided.
Battle screen: Romans at the top facing south, Carthaginians at the bottom facing north.
"""
from render_common import CARTH_C, ROME_C

TITLE = "Hannibal Sent 80 War Elephants at Scipio — Until Scipio Opened Lanes in His Army"

PLACES = {"Utica": (10.06, 37.06), "Hadrumetum": (10.64, 35.83), "Zama": (9.45, 36.3), "Ilipa": (-5.95, 37.45),
          "Tarraco": (1.25, 41.12), "Cirta": (6.61, 36.36), "Bithynia": (29.9, 40.6)}
REGIONS = {
    "numidia": [[(4.6, 37.0), (8.2, 37.1), (8.7, 35.2), (4.6, 35.0)]],
}
MAP_LABELS = [("NUMIDIA", (6.2, 35.6), 34)]

MED = (9.0, 40.5, 2900)
SPAIN = (-2.5, 39.0, 1300)
AFRICA = (9.8, 36.5, 520)

R = (175, 36, 36)
S0 = {
    "rh1": (760, 330, 120, 55, 0), "rh2": (960, 330, 120, 55, 0), "rh3": (1160, 330, 120, 55, 0),
    "rp1": (760, 255, 120, 55, 0), "rp2": (960, 255, 120, 55, 0), "rp3": (1160, 255, 120, 55, 0),
    "rt1": (760, 180, 120, 55, 0), "rt2": (960, 180, 120, 55, 0), "rt3": (1160, 180, 120, 55, 0),
    "vel1": (860, 255, 34, 200, 0), "vel2": (1060, 255, 34, 200, 0), "mas": (400, 300, 170, 80, 0), "lae": (1520, 300, 170, 80, 0),
    "el": (960, 560, 700, 40, 0), "c1": (960, 650, 760, 56, 0), "c2": (960, 740, 760, 56, 0), "c3": (960, 840, 760, 70, 0),
    "cnum": (400, 690, 170, 80, 0), "ccav": (1520, 690, 170, 80, 0), "han": (960, 950, 0, 0, 0),
}


def st(base=None, **kw):
    s = dict(base or S0)
    s.update(kw)
    return s


def on(s, *keys):
    return {k: s[k][:4] + (1,) for k in keys}


CARTH = st(**on(S0, "el", "c1", "c2", "c3", "cnum", "ccav", "han"))
ROMAN_KEYS = ("rh1", "rh2", "rh3", "rp1", "rp2", "rp3", "rt1", "rt2", "rt3", "mas", "lae")
FULL = st(CARTH, **on(S0, *ROMAN_KEYS, "vel1", "vel2"))
ELE = st(FULL, el=(960, 300, 300, 40, 0.0), vel1=(860, 255, 34, 200, 0.5), vel2=(1060, 255, 34, 200, 0.5), cnum=(400, 690, 170, 80, 0.4))
CAVGONE = st(ELE, mas=(250, 1000, 170, 80, 0), lae=(1680, 1000, 170, 80, 0), cnum=(120, 1040, 150, 70, 0), ccav=(1820, 1040, 150, 70, 0), vel1=(860, 255, 34, 200, 0), vel2=(1060, 255, 34, 200, 0))
CLASH1 = st(CAVGONE, rh1=(800, 560, 150, 55, 1), rh2=(960, 560, 150, 55, 1), rh3=(1120, 560, 150, 55, 1),
            c1=(960, 640, 760, 56, 1), rp1=(800, 480, 150, 55, 1), rp2=(960, 480, 150, 55, 1), rp3=(1120, 480, 150, 55, 1),
            rt1=(800, 400, 150, 55, 1), rt2=(960, 400, 150, 55, 1), rt3=(1120, 400, 150, 55, 1))
BROKEN = st(CLASH1, c1=(960, 700, 900, 40, 0), c2=(960, 760, 900, 40, 0), rh1=(800, 640, 150, 55, 1), rh2=(960, 640, 150, 55, 1), rh3=(1120, 640, 150, 55, 1))
REFORM = st(BROKEN, rh1=(840, 640, 120, 55, 1), rh2=(960, 640, 120, 55, 1), rh3=(1080, 640, 120, 55, 1),
            rp1=(480, 640, 120, 55, 1), rp2=(600, 640, 120, 55, 1), rp3=(720, 640, 120, 55, 1),
            rt1=(1200, 640, 120, 55, 1), rt2=(1320, 640, 120, 55, 1), rt3=(1440, 640, 120, 55, 1))
MEET = st(REFORM, **{k: (v[0], 750, v[2], v[3], 1) for k, v in REFORM.items() if k[:2] in ("rh", "rp", "rt")}, c3=(960, 840, 1020, 70, 1))
REAR = st(MEET, mas=(560, 920, 300, 60, 1), lae=(1360, 920, 300, 60, 1))
END = st(REAR, c3=(960, 845, 900, 60, 0.35))

PHASES = {
    "z_coldopen": (BROKEN, REFORM, [], [("Scipio stops his army and rebuilds it", 0.1)]),
    "z_coldopen_trap": (MEET, REAR, [([(250, 200), (250, 800), (560, 915)], 0.1, 0.7, ROME_C), ([(1680, 200), (1680, 800), (1360, 915)], 0.1, 0.7, ROME_C)],
                        [("The Roman cavalry come back", 0.3)]),
    "z_deploy_c": (S0, CARTH, [], [("Elephants, then three lines of infantry", 0.2)]),
    "z_deploy_r": (CARTH, FULL, [], [("Scipio's maniples in columns, with lanes between", 0.2)]),
    "z_lanes": (FULL, FULL, [([(860, 150), (860, 450)], 0.1, 0.6, (240, 236, 210)), ([(1060, 150), (1060, 450)], 0.1, 0.6, (240, 236, 210))],
                [("Open lanes, filled with light troops", 0.15)]),
    "z_elephants": (FULL, ELE, [([(860, 540), (860, 120)], 0.1, 0.7, CARTH_C), ([(1060, 540), (1060, 120)], 0.1, 0.7, CARTH_C),
                                ([(700, 560), (420, 680)], 0.3, 0.8, CARTH_C)], [("The elephants run down the lanes, or turn back", 0.2)]),
    "z_cavalry": (ELE, CAVGONE, [([(400, 300), (250, 1000)], 0.0, 0.6, ROME_C), ([(1520, 300), (1680, 1000)], 0.0, 0.6, ROME_C)],
                  [("Both Carthaginian cavalry wings are chased off the field", 0.2)]),
    "z_clash": (CAVGONE, CLASH1, [([(960, 340), (960, 520)], 0.0, 0.5, ROME_C)], [("Hastati against the mercenaries", 0.2)]),
    "z_break": (CLASH1, BROKEN, [([(600, 700), (300, 860)], 0.2, 0.7, CARTH_C), ([(1320, 700), (1620, 860)], 0.2, 0.7, CARTH_C)],
                [("The first two lines break; the veterans let no one through", 0.15)]),
    "z_reform": (BROKEN, REFORM, [], [("One long line: hastati centre, principes and triarii on the wings", 0.1)]),
    "z_meet": (REFORM, MEET, [], [("Veteran against veteran", 0.2)]),
    "z_rear": (MEET, REAR, [([(250, 200), (250, 800), (560, 915)], 0.0, 0.6, ROME_C), ([(1680, 200), (1680, 800), (1360, 915)], 0.0, 0.6, ROME_C)],
               [("Masinissa and Laelius strike from behind", 0.2)]),
    "z_end": (REAR, END, [], [("Hannibal's last army is destroyed", 0.2)]),
}
LABELS = {"rh2": "HASTATI", "rp2": "PRINCIPES", "rt2": "TRIARII", "mas": "Masinissa", "lae": "Laelius",
          "el": "80+ ELEPHANTS", "c1": "Mercenaries", "c2": "Carthaginians & Libyans", "c3": "HANNIBAL'S VETERANS FROM ITALY",
          "cnum": "Numidians", "ccav": "Carthaginian cav."}
COLORS = {"el": (90, 80, 70), "c1": (90, 110, 160), "c2": (60, 84, 150), "c3": (30, 40, 80), "cnum": (70, 100, 170), "ccav": (40, 62, 140),
          "mas": (200, 120, 50), "lae": (150, 40, 36), "vel1": (230, 200, 170), "vel2": (230, 200, 170),
          **{k: R for k in ("rh1", "rh2", "rh3", "rp1", "rp2", "rp3", "rt1", "rt2", "rt3")}}
BATTLE = dict(phases=PHASES, labels=LABELS, colors=COLORS, big=(), crescent=False, river=None, leader="Hannibal", darken=("z_end",))


def ch(n, name):
    return (("chapter", f"Chapter {n}: {name}"), "")


SEGMENTS = [
    (("battle", "z_coldopen"),
     "Autumn, two hundred and two B C. A plain in North Africa, a few days' march from Carthage. "
     "The ground between two armies is so thick with bodies and blood that the Roman soldiers cannot keep their ranks. "
     "So the Roman general does something almost unheard of in the middle of a battle. He stops. "
     "He pulls his front line back, moves his second and third lines out to the wings, and rebuilds his whole army into one long line, while the enemy watches."),
    (("battle", "z_coldopen_trap"),
     "In front of him stand the best soldiers Carthage has left, veterans who have fought in Italy for fifteen years under the man who destroyed the Romans at Cannae. "
     "The two lines meet, and for a long time neither gives way. What decides it is a cloud of dust behind the Carthaginians. "
     "The Roman cavalry, who had chased the enemy horsemen off the field, are coming back."),
    (("map", AFRICA, [("mark", "Carthage", "Carthage", "carthage"), ("pulse", "Zama"), ("title", "ZAMA", "202 BC"), ("date", "202 BC")]),
     "The Roman general was Publius Cornelius Scipio. His enemy was Hannibal. Fourteen years earlier, Scipio had been a young officer at Cannae and had survived it. "
     "This is the story of the battle of Zama, and of how the student finally beat the teacher."),

    ch(1, "The survivor"),
    (("map", MED, [("tint", "rome_italy", "rome"), ("mark", "Cannae", "Cannae", "rome"), ("date", "216 BC")]),
     "After Cannae, Livy says, a group of young Roman nobles talked about abandoning Italy altogether. "
     "A military tribune of about twenty, Publius Scipio, walked into the room with his sword drawn and made them swear they would never desert Rome. "
     "His father and his uncle were Roman commanders fighting the Carthaginians in Spain."),
    (("map", SPAIN, [("tint", "barcid_spain", "carthage"), ("mark", "New Carthage", "New Carthage", "carthage", "l"), ("mark", "Tarraco", "Tarraco", "rome"), ("date", "211 BC")]),
     "In two hundred and eleven, both of them were killed there, in separate battles, within a few weeks. Rome's war in Spain collapsed. "
     "The next year, the Roman people gave command of what was left to the son, who was then only about twenty five, younger than any Roman who had held such a command."),
    (("map", SPAIN, [("tint", "barcid_spain", "carthage"), ("route", ["Tarraco", (0.4, 40.2), (-0.6, 38.6), "New Carthage"], "rome"), ("pulse", "New Carthage"), ("date", "209 BC")]),
     "Scipio struck where nobody expected. He marched straight at New Carthage, the Carthaginian capital in Spain, with its treasury and its harbour. "
     "Polybius says he had learned from fishermen that the lagoon behind the city walls became shallow at low tide. "
     "While his main army attacked the front, a column waded through the lagoon and climbed the undefended wall behind. The city fell in a single day."),

    ch(2, "Hannibal's own tricks"),
    (("map", SPAIN, [("tint", "barcid_spain", "carthage"), ("swords", "Ilipa", "Ilipa, 206 BC"), ("date", "206 BC")]),
     "Scipio had studied his enemy. At Ilipa, in southern Spain, he faced a larger Carthaginian army. For days he drew up his army the same way, with his best Roman troops in the centre. "
     "Then, on the day of battle, he swapped them. His Spanish allies went in the middle, his Roman legions on the wings, and he attacked early, before the enemy had eaten. "
     "The Carthaginian army was broken, and Carthage lost Spain for good."),
    (("map", AFRICA, [("mark", "Carthage", "Carthage", "carthage"), ("route", [(11.6, 37.6), "Utica"], "rome"), ("mark", "Utica", "Utica", "rome", "l"), ("mark", "Cirta", "Masinissa's Numidia", "gold", "r"), ("date", "204 - 203 BC")]),
     "In two hundred and four, Scipio landed in Africa, near the city of Utica. He found an ally in Masinissa, a Numidian prince and one of the finest cavalry leaders of the age. "
     "One night in two hundred and three, Scipio's men set fire to the reed-and-wood camps of the two armies sent against him. Polybius says thousands died in the flames and the panic. "
     "Carthage had only one card left. It called Hannibal home."),

    ch(3, "Two generals"),
    (("map", MED, [("tint", "rome_italy", "rome"), ("route", [(16.5, 39.0), (14.0, 37.0), "Hadrumetum"], "carthage"), ("mark", "Hadrumetum", "Hadrumetum", "carthage", "l"), ("date", "203 BC")]),
     "Hannibal had been in Italy for fifteen years. He had won almost every battle he fought there, and he had never taken Rome. "
     "In two hundred and three he sailed home and landed at Hadrumetum, on the coast south of Carthage. Some of the men who stepped off the ships with him had been fighting at his side since the Alps."),
    (("quote", "Hannibal offered to give up Spain, Sicily, Sardinia and every island between Italy and Africa. Scipio refused.",
      "the meeting before the battle, after Polybius 15.6-8"),
     "Before the battle, the two generals met in the open ground between their armies, each with an interpreter. Polybius records the conversation. "
     "Hannibal offered peace. Carthage would give up Spain, Sicily, Sardinia and every island between Italy and Africa. "
     "Scipio refused. Carthage had already broken one truce that year by seizing Roman supply ships. Tomorrow, he said, they would fight."),

    ch(4, "Elephants and lanes"),
    (("battle", "z_deploy_c"),
     "Hannibal drew up his army in three lines, with more than eighty war elephants in front of them. The first line was mercenaries: Ligurians, Gauls, Balearic slingers and Moors. "
     "The second was newly raised Carthaginians and Libyans. The third, held back more than a stade behind the others, was the army he had brought from Italy. "
     "His Carthaginian cavalry stood on his right, his Numidian horsemen on his left."),
    (("battle", "z_deploy_r"),
     "Scipio placed his heavy infantry in its usual three lines: the young hastati in front, the principes behind them, the veteran triarii at the back. "
     "But he did not stagger the units in the usual chequerboard. He placed each maniple directly behind the one in front of it, "
     "so that clear lanes ran from the front of his army all the way to the back."),
    (("battle", "z_lanes"),
     "He filled those lanes with his light troops, the velites, and told them what to do when the elephants came. "
     "Masinissa and his Numidians took the right wing. Scipio's friend Gaius Laelius took the Italian cavalry on the left."),

    ch(5, "The charge"),
    (("battle", "z_elephants"),
     "The battle began with the elephants. As they moved forward, Polybius says, the Romans blew trumpets and horns all along the line. "
     "Some of the elephants panicked at the noise and turned back, straight into Hannibal's own Numidian cavalry on his left. "
     "Others charged the Roman line and found the lanes. The velites ran in front of them, threw javelins into their flanks, and ducked aside, and the animals thundered through the gaps and out the back."),
    (("battle", "z_cavalry"),
     "Masinissa charged the disordered Numidians on Hannibal's left. Laelius charged the Carthaginian cavalry on the right. "
     "Both wings of Hannibal's cavalry were driven off the field, and both wings of Roman cavalry rode after them, out of sight. "
     "It is the opposite of Cannae. This time it is Hannibal who has lost his horsemen."),

    ch(6, "The three lines"),
    (("battle", "z_clash"),
     "Now the infantry met. The hastati crashed into Hannibal's mercenaries, and Polybius describes the Romans shouting together and clashing swords on shields as they pushed forward. "
     "The mercenaries fought well at first, but the second line of Carthaginians and Libyans did not move up to help them."),
    (("battle", "z_break"),
     "The mercenaries believed they had been abandoned, and Polybius says they turned and attacked the second line. "
     "Both lines broke, and the fugitives ran back towards the third line. Hannibal's veterans lowered their spears and would not let them through. "
     "The survivors scattered to the wings and away."),

    ch(7, "The field of bodies"),
    (("battle", "z_reform"),
     "This is where our story began. Between the Romans and Hannibal's last line lay a field of dead and wounded men, slippery with blood. "
     "A charge across it would arrive in pieces. So Scipio stopped. He had the wounded carried to the rear, pulled the hastati back, "
     "and sent the principes and the triarii out to either side, until his whole army stood in one long line."),
    (("battle", "z_meet"),
     "Then the two best infantry forces of the age advanced over the bodies and met. Polybius says they were equal in numbers, in courage and in weapons, "
     "and that the fight went on for a long time without either side giving way."),

    ch(8, "The return"),
    (("battle", "z_rear"),
     "Then, as Polybius puts it, Laelius and Masinissa arrived at just the right moment. Their cavalry came back from the chase and charged Hannibal's veterans from behind. "
     "It was the move that had won Cannae, done to the man who invented it."),
    (("battle", "z_end"),
     "Most of the veterans died where they stood. Polybius says more than twenty thousand Carthaginians were killed and almost as many captured, "
     "and that about fifteen hundred Romans died. Hannibal escaped with a few horsemen to Hadrumetum. He told the Carthaginian senate there was no choice now but to make peace."),

    ch(9, "Africanus"),
    (("map", MED, [("tint", "rome_italy", "rome"), ("tint", "carthage_africa", "carthage"), ("box", ["Peace of 201 BC (Polybius 15.18):", "10,000 talents over 50 years", "all but 10 warships, all elephants", "no war without Rome's consent"]), ("date", "201 BC")]),
     "The peace of two hundred and one stripped Carthage bare. It paid ten thousand talents of silver over fifty years. It handed over its war elephants and all but ten of its warships. "
     "And it could no longer make war on anyone without Rome's permission. Scipio came home to a triumph and a new name: Africanus."),
    (("map", MED, [("mark", "Carthage", "Carthage", "carthage"), ("mark", "Bithynia", "Bithynia", "ink", "l"), ("date", "c. 183 BC")]),
     "Hannibal did not disappear. He became the chief magistrate of Carthage, was driven into exile by Roman pressure, and spent his last years advising Rome's enemies in the east. "
     "Around one hundred and eighty three, cornered in Bithynia, he took poison rather than be handed over. Scipio, sidelined at home, died at around the same time."),
    (("battle", "z_lanes"),
     "At Zama, Scipio beat Hannibal by learning from him. He took away the cavalry advantage that had won Cannae, gave the elephants somewhere harmless to go, "
     "and kept his nerve long enough to rebuild his army in the middle of the fight."),
    (("map", (40.0, 36.5, 2200), [("title", "NEXT: GAUGAMELA", "Alexander and the battlefield Darius built for him")]),
     "Next time on Emperors at War: a king who flattened a whole plain so his chariots could win, and the young man who simply refused to fight on it. "
     "Subscribe so you don't miss it."),
]

BATTLE_CHAPTERS = ("Chapter 5: The charge", "Chapter 6: The three lines", "Chapter 7: The field of bodies", "Chapter 8: The return")
SHORTS = [("zama_coldopen", [0, 1, 2], "He stopped the battle in the middle"), ("zama_elephants", [15, 16, 18], "80 war elephants vs one simple trick")]

COLD_OPEN = "The general who stopped the battle"
BLURB = ("Zama, North Africa, 202 BC. Hannibal, undefeated in Italy for fifteen years, faced Publius Cornelius Scipio with 80 war elephants "
         "in front of his army. Scipio did not try to stop them. He lined his maniples up behind one another and left open lanes through his own "
         "army, and filled them with light troops who drove the elephants down the corridors and out the back. Then, with the field choked with "
         "bodies, he halted the battle, rebuilt his whole army into a single line, and waited for his cavalry to come back.\n\n"
         "This episode follows the man who survived Cannae: Scipio's rise in Spain, how he copied Hannibal's own tricks, the meeting of the two "
         "generals before the battle, the elephants and the lanes, the three Carthaginian lines, the return of Masinissa and Laelius, "
         "and how Scipio became Africanus.")
SOURCES = ("Polybius, The Histories, books 10, 11, 14 and 15 (10.14, 11.20-24, 14.1-5, 15.1-19)\n"
           "Livy, History of Rome, books 28-30 (30.29-35)\n"
           "Troop numbers and losses are ancient estimates. Where the ancient sources disagree, the episode says so.")
TAGS = "#history #ancientrome #hannibal #scipio #zama #punicwars"
THUMB = dict(crop=(0, 150, 1371, 921), lines=[("80 WAR", 120, (245, 236, 210)), ("ELEPHANTS", 120, (245, 236, 210)), ("VS ONE TRICK", 84, (220, 50, 40))])
