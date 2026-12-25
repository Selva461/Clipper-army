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
    "z_coldopen": (CLASH1, REFORM, [], [("Scipio stops his army and rebuilds it", 0.1)]),
    "z_coldopen_trap": (MEET, REAR, [([(250, 200), (250, 800), (560, 915)], 0.1, 0.7, ROME_C), ([(1680, 200), (1680, 800), (1360, 915)], 0.1, 0.7, ROME_C)],
                        [("The Roman cavalry come back", 0.3)]),
    "z_deploy_c": (S0, CARTH, [], [("Elephants, then three lines of infantry", 0.2)]),
    "z_deploy_r": (CARTH, FULL, [], [("Scipio's maniples in columns, with lanes between", 0.2)]),
    "z_lanes": (FULL, FULL, [([(860, 150), (860, 450)], 0.1, 0.6, (240, 236, 210)), ([(1060, 150), (1060, 450)], 0.1, 0.6, (240, 236, 210))],
                [("Open lanes, filled with light troops", 0.15)]),
    "z_rush": (st(FULL, el=(960, 560, 420, 40, 1)), st(FULL, el=(960, 430, 420, 40, 1)), [], [("The elephants attack", 0.2)]),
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


# Written so that anyone can follow it: everyday words, short sentences, one idea at a time. {WORDS IN BRACES} are not spoken:
# they appear big on screen from the sentence they stand in front of until the next ones.
# A ^ in front shows that moment from high above, for ideas that are easiest to see as a plan.
SEGMENTS = [
    (("battle", "z_coldopen"),
     "{THE MIDDLE OF A HUGE BATTLE} Two giant armies are fighting. Red is Rome. Blue is Hannibal, the most feared general alive. "
     "{^THEN ROME STOPS} And right in the middle of the fight, the Roman general does something crazy. He tells his army to stop. "
     "{^HE MOVES EVERYONE AROUND} Not to run away. To move everyone around, like pieces on a chess board, while the enemy stands there and watches."),
    (("battle", "z_coldopen_trap"),
     "{NOBODY IS WINNING} Then the two armies crash together, and nobody can win. They push, and push, and push. "
     "{WHAT IS THAT DUST?} And then Hannibal's men see dust rising behind them. It is horses. Thousands of them. {ARE THEY FRIENDS OR ENEMIES?} And in a moment, they will find out whose side those riders are on."),
    (("hero", "scipio", "SCIPIO", "He leads Rome, the red army", "z_deploy_r"),
     "To understand this, you only need to know two people. This is Scipio. He leads the Romans. He is about thirty four, he is clever, and he has one big thing in his favour. {HE LEARNS FROM HIS ENEMY} He has spent years studying the man he has to beat."),
    (("hero", "hannibal", "HANNIBAL", "He leads Carthage, the blue army", "z_deploy_c"),
     "And this is Hannibal. He leads the army of Carthage, a rich city in Africa. Years ago he took elephants over the snowy Alps, and he beat the Romans again and again. {ROME'S WORST NIGHTMARE} To Rome, he is the monster under the bed."),
    (("map", AFRICA, [("mark", "Carthage", "Carthage", "carthage"), ("pulse", "Zama"), ("title", "ZAMA", "202 BC")]),
     "They met here, in North Africa, more than two thousand years ago, near a place called Zama. And this is the story of how the student finally beat the teacher."),

    ch(1, "The boy who would not quit"),
    (("map", MED, [("tint", "rome_italy", "rome"), ("mark", "Cannae", "Cannae", "rome")]),
     "Let's go back fourteen years. {ROME'S WORST DAY} At a place called Cannae, Hannibal surrounded a giant Roman army and destroyed it in one day. Scipio was there. He was about nineteen, and he got out alive. "
     "{SOME WANTED TO GIVE UP} Soon after, a writer called Livy tells us, a few young nobles wanted to give up and leave Italy for good. {SCIPIO SAID NO} Scipio walked in, pulled out his sword, and made every one of them promise to stay and fight."),
    (("map", SPAIN, [("tint", "barcid_spain", "carthage"), ("mark", "New Carthage", "New Carthage", "carthage", "l"), ("mark", "Tarraco", "Tarraco", "rome")]),
     "Then it got worse for him. {HE LOST HIS FATHER} His father and his uncle were fighting in Spain, and within a few weeks, both of them were killed. The Roman army in Spain was nearly finished. Who would want that job now? "
     "{HE TOOK THE JOB AT 25} Scipio did. He was only about twenty five, and Rome had never trusted a job that big to someone so young."),
    (("map", SPAIN, [("tint", "barcid_spain", "carthage"), ("route", ["Tarraco", (0.4, 40.2), (-0.6, 38.6), "New Carthage"], "rome"), ("pulse", "New Carthage")]),
     "{HIS TARGET: THE ENEMY'S MAIN CITY} So what did he do first? He went straight for the enemy's most important city in Spain. It had big walls on one side, and water on the other. Nobody guarded the water. Why would they? "
     "{THE SECRET: THE WATER GETS SHALLOW} But Scipio had talked to the local fishermen, and they told him a secret. At certain times, that water gets so low that you can walk through it. "
     "{THEY WALKED IN THE BACK} So while his army made lots of noise at the front, a small group walked through the water and climbed in at the back. The city fell in one day."),

    ch(2, "Stealing Hannibal's tricks"),
    (("map", SPAIN, [("tint", "barcid_spain", "carthage"), ("swords", "Ilipa", "Ilipa, 206 BC")]),
     "Scipio loved a good trick. {DAY AFTER DAY, THE SAME PLAN} In his biggest battle in Spain, he lined up his army the same way every day. Best soldiers in the middle. Every single day. So the enemy got used to it, and put their best men in the middle too. "
     "{THEN HE SWAPPED THEM} Then one morning he came out very early, before the enemy had eaten breakfast, and he had swapped everyone around. Now his best soldiers were on the sides, facing the enemy's weaker men. "
     "{SPAIN WAS HIS} It worked, and Carthage lost Spain for good."),
    (("map", AFRICA, [("mark", "Carthage", "Carthage", "carthage"), ("route", [(11.6, 37.6), "Utica"], "rome"), ("mark", "Utica", "Utica", "rome", "l"), ("mark", "Cirta", "Masinissa", "gold", "r")]),
     "{HE TOOK THE WAR TO AFRICA} Next, Scipio sailed to Africa, right next to Carthage itself. That is like walking up to someone's front door. {HIS NEW FRIEND: MASINISSA} There he made a friend, a prince called Masinissa, who had some of the best horse riders in the world. Remember him. He is going to matter. "
     "{ONE NIGHT, TWO CAMPS ON FIRE} Two armies came to stop Scipio. They slept in huts made of wood and dry reeds. So one night, his men set the huts on fire, and both armies were ruined. "
     "{CARTHAGE CALLED FOR HELP} Carthage was scared now. There was only one man left to call. Hannibal."),

    ch(3, "Face to face"),
    (("map", MED, [("tint", "rome_italy", "rome"), ("route", [(16.5, 39.0), (14.0, 37.0), "Hadrumetum"], "carthage"), ("mark", "Hadrumetum", "Hannibal lands", "carthage", "l")]),
     "{15 YEARS FAR FROM HOME} Hannibal had been fighting in Italy for fifteen years. Fifteen years, far from home, winning battle after battle, but never taking the city of Rome. Now he got on a ship and sailed back to Africa. Some of the men with him had been at his side since the very start."),
    (("quote", "Hannibal asked for peace. Scipio said no.",
      "the meeting before the battle, retold from Polybius 15.6-8", "hannibal"),
     "And then something amazing happened. Before the battle, the two generals walked out between their armies and talked. Just the two of them, and their translators. "
     "Hannibal said, let's have peace. You can keep Spain, and all the islands. But Scipio said no. Carthage had already broken one promise that year, and he did not trust them with another. So there was only one way left to settle it."),

    ch(4, "80 elephants"),
    (("battle", "z_deploy_c"),
     "This is Hannibal's army. {80 WAR ELEPHANTS} Right at the front, he puts more than eighty war elephants. Each one is as heavy as a small truck, and they are all pointing at the Romans. "
     "{^HIS BEST MEN WAIT AT THE BACK} Behind the elephants stand three lines of soldiers. First, hired fighters. Then, new soldiers. And at the very back, his best men, the ones who came home with him from Italy. On both sides, he has his riders."),
    (("battle", "z_deploy_r"),
     "Now, imagine you are Scipio. Eighty elephants are about to run at you. What do you do? You can't stop them. They are too big. "
     "{^THE TRICK: LEAVE GAPS} So Scipio has an idea, and it is beautifully simple. Don't stop them. Let them through. Romans normally stand like a chess board, with every gap covered. This time, he leaves long, straight, empty paths, all the way through his army."),
    (("battle", "z_lanes"),
     "{HIDE THE GAPS} Then he hides those paths. He fills them with light soldiers who are quick on their feet, so from the front, Hannibal can't see a thing. "
     "{^HORSES ON BOTH SIDES} And on the two ends, he puts his riders. Masinissa is on one side. On the other is Laelius, Scipio's best friend."),

    ch(5, "The charge"),
    (("battle", "z_elephants"),
     "{HERE THEY COME} Here come the elephants. The ground is shaking. But elephants have a weakness. They hate loud noise. {THE ROMANS MAKE NOISE} So the Romans blow every trumpet they have. "
     "{SOME TURN BACK} Some of the elephants panic, turn around, and run straight into Hannibal's own riders. {^THE REST RUN INTO THE GAPS} The others keep coming, and then they see the empty paths. And what would you do, if you were an elephant? You would take the easy way. "
     "The light soldiers jump aside, and the elephants run through the gaps, and out the back. {80 ELEPHANTS. ONE SIMPLE TRICK.} Hannibal's scariest weapon is gone."),
    (("battle", "z_cavalry"),
     "{NOW THE HORSES} Now Scipio sends in his horses. Masinissa charges on one side. Laelius charges on the other. Hannibal's riders are already in a mess, because their own elephants just ran into them. So they turn and run. "
     "{^THE ROMAN HORSES ARE GONE TOO} But here is the problem. Scipio's riders chase after them, and they all disappear. Now Scipio has no horses either. Will they come back in time?"),

    ch(6, "Hannibal's army breaks"),
    (("battle", "z_clash"),
     "{FOOT SOLDIERS CRASH TOGETHER} So now it is down to the men on foot. The Roman front line runs forward, shouting, banging their swords on their shields. They crash into Hannibal's hired fighters. "
     "{NOBODY COMES TO HELP} The hired fighters are good. They hold on. But they look behind them for help, and the new soldiers in the second line are just standing there."),
    (("battle", "z_break"),
     "{THEY FEEL BETRAYED} How would you feel? They feel betrayed. {^BLUE FIGHTS BLUE} They get so angry that they turn around and attack their own side. Now Hannibal's army is fighting itself. "
     "Both lines fall apart, and everyone runs for safety, back to Hannibal's best men. {HANNIBAL'S BEST MEN SAY NO} But his best men point their spears and say, no. You are not bringing that mess in here. Go around."),

    ch(7, "The strangest move of the day"),
    (("battle", "z_reform"),
     "This is the moment from the start of our story. {HANNIBAL'S BEST MEN ARE STILL FRESH} Hannibal's best men have not fought yet. They are not even tired. The Romans are. And the ground between them is a terrible mess. If the Romans run across it, they will arrive in little groups, and lose. "
     "{SO SCIPIO STOPS} So Scipio stops. He helps the wounded to the back. He keeps his front line in the middle, and moves the lines behind it out to the left and to the right. {^THREE SHORT LINES BECOME ONE LONG LINE} Three short lines become one long line. Now he is ready."),
    (("battle", "z_meet"),
     "{THE BEST AGAINST THE BEST} And now it is the best against the best. Polybius, a writer who talked to men who were there, says the two sides were equal. Same number of men. Same courage. Same weapons. {NOBODY MOVES BACK} For a long time, nobody takes a single step back. Somebody needs a miracle."),

    ch(8, "The dust cloud"),
    (("battle", "z_rear"),
     "{LOOK BEHIND HANNIBAL} And then, dust. Behind Hannibal. The riders are back. But whose riders? {^THEY ARE ROMAN} It is Masinissa and Laelius, and they hit Hannibal's best men from behind. "
     "{HANNIBAL'S OWN TRICK} Do you remember Cannae, Rome's worst day? That is exactly how Hannibal won it, with horses from behind. Scipio just beat him with his own trick."),
    (("battle", "z_end"),
     "{THE BATTLE IS OVER} It is over. Polybius says more than twenty thousand of Hannibal's men died, and almost as many were captured. Rome lost about fifteen hundred. {HANNIBAL GETS AWAY} Hannibal gets away with a few riders. And when he gets home, he tells his leaders the truth. We lost. It is time to make peace."),

    ch(9, "What happened next"),
    (("map", MED, [("tint", "rome_italy", "rome"), ("tint", "carthage_africa", "carthage"), ("box", ["What Carthage had to do:", "pay Rome for 50 years", "give up its elephants", "give up almost all its warships", "ask Rome before any war"])]),
     "Carthage had to pay Rome a mountain of silver, every year, for fifty years. It had to give up its elephants and almost all of its warships. And it could not start a war unless Rome said yes. "
     "{A NEW NAME: AFRICANUS} Scipio went home a hero, and people gave him a new name. Scipio Africanus. Scipio, the man who won Africa."),
    (("map", MED, [("mark", "Carthage", "Carthage", "carthage"), ("mark", "Bithynia", "Hannibal's last home", "ink", "l")]),
     "And Hannibal? {HANNIBAL NEVER STOPPED} He became a leader in Carthage, and he was good at it. So good that Rome got nervous, and he had to run. For years he moved from king to king, helping anyone who stood up to Rome. "
     "When the Romans finally found him, he took poison, so that they could never catch him. {THEY DIED AT ABOUT THE SAME TIME} And Scipio, the man who finally beat him, died at around the same time."),
    (("battle", "z_lanes"),
     "{HOW DO YOU BEAT A GENIUS?} So how do you beat a genius? Scipio showed us three things. {1. LEARN HIS TRICKS} One, learn from him. {^2. MAKE ROOM FOR THE ELEPHANTS} Two, if something is too big to stop, get out of its way. {3. STAY CALM} And three, when everybody else is rushing, stay calm and fix your plan."),
    (("map", (40.0, 36.5, 2200), [("title", "NEXT: GAUGAMELA", "Alexander against the biggest army he ever faced")]),
     "Next time, a king makes a whole field flat, just so his chariots can go faster. And one young man beats him, by not standing where he is supposed to. Subscribe, so you don't miss it."),
]

BATTLE_CHAPTERS = ("Chapter 5: The charge", "Chapter 6: Hannibal's army breaks", "Chapter 7: The strangest move of the day", "Chapter 8: The dust cloud")
SHORTS = [("zama_elephants", [16, 17, 18, 20], "How do you stop 80 elephants?")]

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
