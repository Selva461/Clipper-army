"""Cannae, 216 BC: Hannibal against the biggest army Rome had ever sent. About 11 minutes.

Facts follow Polybius, Histories book 3 (3.11, 3.56, 3.106-118) and Livy, books 22 and 23 (22.44-22.61, 23.12).
Where the two disagree, the narration gives both. Told in everyday words; see zama.py for {HEADLINES} and {^FROM ABOVE}.
Battle screen: Romans at the top facing south, Hannibal's army at the bottom facing north.
"""
from episodes.cannae_battle import BATTLE  # noqa: F401

TITLE = "Rome Sent 86,000 Men to Crush Hannibal \u2014 Until He Let Them Win the Middle"

MED = (9.0, 40.5, 2900)
ITALY = (12.8, 42.0, 1250)
SOUTH = (15.6, 41.4, 420)


def ch(n, name):
    return (("chapter", f"Chapter {n}: {name}"), "")


SEGMENTS = [
    (("battle", "coldopen"),
     "{EVERYONE THINKS RED IS WINNING} Look at this fight. Red is Rome. Blue is Hannibal. Eighty thousand Roman soldiers are pushing forward, and blue is going backwards, step by step. "
     "{^THE BLUE LINE IS BENDING} The Romans can feel it. One more push, and they win."),
    (("battle", "coldopen_trap"),
     "{IT IS A TRAP} But it's a trap. Look at the two sides. {^BLUE IS WAITING ON BOTH SIDES} Hannibal's best men are standing there, waiting. And behind the Romans, his horses are coming. "
     "{NOBODY WILL GET OUT} In a few hours, the biggest army Rome has ever sent into one battle will be gone."),
    (("hero", "hannibal", "HANNIBAL", "He leads Carthage, the blue army", "deploy_carthage_cav"),
     "This is the man who planned it. Hannibal. He is about thirty years old. He is far from home, and he has only about half as many soldiers as the Romans. {HE HAS A PLAN} So he can't win by being stronger. He has to be smarter."),
    (("map", ITALY, [("tint", "rome_italy", "rome"), ("pulse", "Cannae"), ("title", "CANNAE", "2 August 216 BC")]),
     "It happened in the south of Italy, near a small town called Cannae, more than two thousand years ago. And people who study war still talk about it today. So, how did he do it?"),

    ch(1, "The promise"),
    (("map", MED, [("tint", "carthage_africa", "carthage"), ("tint", "rome_italy", "rome"), ("mark", "Carthage", "Carthage", "carthage"), ("mark", "Rome", "Rome", "rome")]),
     "{TWO CITIES, ONE SEA} There were two great cities. Rome, in Italy. And Carthage, in Africa, just across the sea. They both wanted to be in charge. So they had a long war, and Carthage lost. "
     "{ONE MAN WOULD NOT FORGET} But one of its generals was called Hamilcar, and he never forgave Rome. He went to Spain to build a new army. And he had a little boy."),
    (("quote", "Promise me you will never be a friend of Rome.", "retold from Polybius 3.11"),
     "Before they left, the father took his son to an altar. The boy was nine years old. And he made him promise that he would never, ever, be a friend of Rome. "
     "That boy was Hannibal. Polybius, a Greek writer from long ago, says Hannibal told this story himself when he was old."),

    ch(2, "Elephants in the snow"),
    (("map", MED, [("tint", "rome_italy", "rome"), ("tint", "barcid_spain", "carthage"), ("mark", "New Carthage", "Hannibal starts here", "carthage", "l"),
                   ("route", ["New Carthage", (-0.3, 39.2), "Ebro", "Pyrenees", (3.4, 43.3), "Rhone", (5.7, 44.6), "Alps", "Taurini", "Placentia"], "carthage")]),
     "{A NEW WAR STARTS} Hannibal grew up, and war came again. Rome thought, this is easy. We have the ships. We will go to him. "
     "{HE GOES THE LONG WAY ROUND} But Hannibal did something nobody expected. He walked. From Spain, all the way to Italy, with a whole army, and with elephants. When they came to a wide river, they floated the elephants across on rafts."),
    (("map", ITALY, [("tint", "rome_italy", "rome"), ("route", [(3.6, 43.5), "Rhone", (5.7, 44.6), "Alps", "Taurini", "Placentia"], "carthage"), ("mark", "Alps", "The Alps", "carthage")]),
     "{THEN CAME THE MOUNTAINS} Then came the Alps, some of the highest mountains in Europe. There was already snow on the path. People up there attacked them, and men and animals slipped off the ice. It took them fifteen days to get across. "
     "{HE IS IN ITALY} Many did not make it. But Hannibal did. And now he was in Italy, in Rome's own back yard, with no easy way home."),

    ch(3, "Two traps"),
    (("map", ITALY, [("tint", "rome_italy", "rome"), ("swords", "Trebia", "Trap 1: the river"), ("route", ["Placentia", (10.4, 44.4), (10.7, 43.95), "Arno", (11.6, 43.4), "Trasimene"], "carthage"),
                     ("swords", "Trasimene", "Trap 2: the lake")]),
     "Rome sent an army to stop him. {TRAP 1: HIDE BEHIND THEM} On a freezing day in December, Hannibal hid two thousand men by a small river. When the Romans came to fight, they jumped out from behind. Most of that army was lost. "
     "{TRAP 2: HIDE EVERYONE} So Rome sent another one. This time, he hid his whole army in the hills above a lake, on a foggy morning. The Romans walked right underneath, in a long thin line. About fifteen thousand of them died. "
     "{TWO ARMIES. GONE.} Two armies. Two traps. Rome was scared."),

    ch(4, "The man who waited"),
    (("map", ITALY, [("tint", "rome_italy", "rome"), ("mark", "Rome", "Rome", "rome"), ("route", ["Trasimene", "Picenum", (14.6, 42.3), "Arpi", "Gerunium", "Campania"], "carthage")]),
     "Then one old Roman, called Fabius, had a clever idea. {DON'T FIGHT HIM} Don't fight Hannibal at all. Just follow him, stay up in the hills, and take away his food. "
     "{IT WORKED, BUT PEOPLE HATED IT} And it was working. But it was slow, and people were angry. Hannibal was burning their farms, and their army was just watching. They called Fabius the Delayer. It was not a nice name. {ROME WANTS ONE BIG FIGHT} They wanted one big fight, to end it all."),
    (("map", SOUTH, [("mark", "Cannae", "Cannae", "carthage"), ("route", [(15.2, 41.75), (15.75, 41.5), (16.0, 41.38)], "rome")]),
     "So Rome built a monster. {THE BIGGEST ARMY ROME EVER MADE} About eighty thousand men on foot, and six thousand on horses. Hannibal had about forty thousand on foot. But he had more horses, about ten thousand. Remember that. "
     "{HE TOOK THEIR FOOD} Then he took a small town called Cannae, where the Romans kept their grain. He was eating their lunch. So the giant army came after him, to a wide, flat field, next to a river. Just the kind of place he wanted."),

    ch(5, "The strange line"),
    (("battle", "deploy_rome"),
     "{ROME'S PLAN: PUSH} Here come the Romans. Their plan is simple. Normally they stand in a wide line. Today they squeeze together, into one giant, deep block. "
     "{^ONE GIANT RED BLOCK} It is like a huge red hammer. They want to smash straight through the middle, and it is hard to see how anyone could stop it."),
    (("battle", "deploy_rome_cav"),
     "{ROME'S HORSES ON BOTH SIDES} They put their riders on the two sides, to protect the block. One group is squeezed in next to the river. That is going to be a problem."),
    (("battle", "deploy_carthage"),
     "Now look at Hannibal. {^HIS LINE IS BENT} His line looks wrong. It is not straight. The middle sticks out, towards the Romans, like a banana. And in the middle, he does not put his best soldiers. {THE WEAKER MEN GO IN FRONT} He puts the men from Gaul and Spain there, right in front of the hammer. Why would anyone do that?"),
    (("battle", "deploy_africans"),
     "{HIS BEST MEN HIDE AT THE SIDES} Because his best men are somewhere else. They are standing at the two ends, a little bit back, where the Romans don't really notice them. They are even wearing Roman armour, taken from the armies he already beat."),
    (("battle", "deploy_carthage_cav"),
     "{AND THEN, THE HORSES} And outside them, he puts his riders. The heavy ones go next to the river. The fast ones, from North Africa, go on the other side. {HANNIBAL STANDS IN THE MIDDLE} And Hannibal himself? He stands in the middle, in the most dangerous spot on the field, so that his men will not run."),

    ch(6, "The horses"),
    (("battle", "cav_clash"),
     "{THE HORSES GO FIRST} It starts with the horses. Hannibal's heavy riders charge at the Roman riders, right next to the river. There is no room to turn. It is so tight that men jump off their horses and fight on foot."),
    (("battle", "cav_rout"),
     "{ROME'S RIDERS RUN} And the Roman riders lose. They run away along the river. Now, most riders would chase them, and miss the rest of the battle. {BLUE DOES NOT CHASE THEM} But these ones stop, and get back in line. They have another job to do."),
    (("battle", "cav_ride"),
     "{^THEY RIDE ALL THE WAY ROUND} They ride all the way around the back of the Roman army, to the other side. The Roman riders over there see them coming, and they run too. {ROME HAS NO HORSES LEFT} So now Rome has no horses at all. And the men in the big red block have no idea."),

    ch(7, "The middle bends"),
    (("battle", "center_push"),
     "{THE HAMMER HITS} In the middle, the hammer hits. The men from Gaul and Spain fight hard, but there are too many Romans, and they have to step back. {^THE BANANA IS PUSHED FLAT} The bent line is pushed flat. And then it starts to bend the other way."),
    (("battle", "center_sag"),
     "This is the moment from the start of our story. {ROME THINKS IT IS WINNING} The Romans think they are winning. So everybody runs forward, into the middle, where the enemy is falling back. "
     "{^THEY SQUEEZE INTO THE HOLE} And they get squeezed. Tighter, and tighter. Have you ever been stuck in a big crowd? It is like that, but with swords and shields. Soon, they can hardly lift their arms."),
    (("battle", "center_sag_hold"),
     "{THIS IS THE SCARY PART} And this is the scary part for Hannibal. If his middle breaks now, he loses everything. So he is right there with them. They step back, slowly. They bend, and they bend. {BEND, BUT DON'T BREAK} But they do not break."),

    ch(8, "The trap closes"),
    (("battle", "africans_turn"),
     "{^NOW LOOK AT THE SIDES} Now look where the Romans are. They have walked right in between Hannibal's best men. {HIS BEST MEN TURN} The signal comes. The best men on both sides turn, and they charge into the Romans from the left and from the right."),
    (("battle", "rear_charge"),
     "{THE HORSES SHUT THE DOOR} And then the horses come back. They hit the Romans from behind, and the door is shut. {^RED IS SURROUNDED} Front, back, left, and right. A smaller army has surrounded a bigger one."),
    (("battle", "encircled"),
     "{NOWHERE TO GO} The men in the middle can't even reach the enemy. They can only wait. The old writers say it went on until it got dark."),
    (("quote", "Go and tell Rome to close its gates.", "the consul Paullus, retold from Livy 22.49", "paullus"),
     "Livy, a Roman writer, tells this story. One of the two Roman leaders, Paullus, was hurt, and he was sitting on a rock. A young officer stopped, and said, take my horse. Paullus said no. "
     "Use it to ride home, and tell Rome to get ready. Then he stayed with his men, and he died there."),

    ch(9, "The city that would not quit"),
    (("map", MED, [("tint", "rome_italy", "rome"), ("tint", "carthage_africa", "carthage"), ("route", ["Cannae", (17.2, 39.0), (16.0, 37.3), (12.8, 37.0), "Carthage"], "gold"),
                   ("mark", "Carthage", "Carthage", "carthage"), ("mark", "Cannae", "Cannae", "ink")]),
     "{ONE OF THE WORST DAYS EVER} How many people died? Polybius says about seventy thousand Romans. Livy says about forty eight thousand. Either way, it was one of the bloodiest days of the ancient world. Hannibal lost about six thousand. "
     "{A PILE OF GOLD RINGS} Only important Romans wore gold rings. So Hannibal's brother took their rings home to Carthage, and poured them out on the floor. It made a big pile."),
    (("map", ITALY, [("tint", "rome_italy", "rome"), ("tint", "south_defect", "carthage", "grow"), ("mark", "Capua", "Capua", "carthage", "l"), ("mark", "Rome", "Rome", "rome")]),
     "{NOW ROME MUST GIVE UP, RIGHT?} Any other city would give up now. Many of Rome's friends in the south switched to Hannibal's side. He sent men to Rome to talk. {ROME SAID NO} And Rome said, no. We are not talking. "
     "They went back to the old plan. Don't fight him. Follow him. Wait. {FABIUS WAS RIGHT} And Fabius, the Delayer? Now people said that name with respect."),
    (("map", MED, [("tint", "carthage_africa", "carthage"), ("tint", "rome_italy", "rome"), ("route", ["Lilybaeum", (11.2, 37.6), (10.4, 37.1)], "rome"), ("mark", "Carthage", "Carthage", "carthage"), ("swords", "Zama", "Zama, 202 BC")]),
     "{ONE BOY GOT AWAY} And there was one young Roman who got out of Cannae alive. He was about nineteen. His name was Scipio. He never forgot what he saw that day. Fourteen years later, he met Hannibal again, and he used the same trick on him. But that is another story."),
    (("battle", "coldopen"),
     "{HOW DID HANNIBAL WIN?} So how did Hannibal win? He did not stop the Romans. {^HE LET THEM WIN THE MIDDLE} He let them win. Just the middle. One step at a time, until they were standing exactly where he wanted them. "
     "{WATCH OUT FOR EASY WINS} So the next time something feels too easy, look to your left, and look to your right."),
    (("map", ITALY, [("tint", "rome_italy", "rome"), ("pulse", "Rome"), ("title", "NEXT: ZAMA", "Hannibal's 80 elephants against Scipio's trick")]),
     "Next time, eighty elephants run straight at the Romans. And Scipio stops them with an idea so simple that you could have had it. Subscribe, so you don't miss it."),
]

BATTLE_CHAPTERS = ("Chapter 6: The horses", "Chapter 7: The middle bends", "Chapter 8: The trap closes")

# Shorts cut from this episode: (name, scenes, on-screen hook)
SHORTS = [("cannae_trap", [0, 1, 2], "Can you spot the trap?"), ("cannae_paullus", [32, 33], "He gave away his only way out")]

COLD_OPEN = "The trap at Cannae"
BLURB = ("On 2 August 216 BC, beside the river Aufidus in southern Italy, the largest army Rome had ever sent into a single battle, "
         "about 80,000 infantry and 6,000 cavalry, marched straight at Hannibal's centre. And the centre gave way. Step by step, "
         "Hannibal's Gauls and Spaniards bent backwards, until the Roman column had pushed itself into a hollow, with African veterans "
         "waiting on both sides and Hasdrubal's cavalry riding round behind. By nightfall Rome had lost tens of thousands of men: "
         "70,000 by Polybius's count, about 48,000 by Livy's.\n\n"
         "This episode follows the road to Cannae: Hamilcar's oath, the march over the Alps, the Trebia and Lake Trasimene, "
         "Fabius the Delayer, the cavalry fight by the river, the double envelopment, and why Rome refused to surrender.")
SOURCES = ("Polybius, The Histories, book 3 (3.11, 3.56, 3.106-118)\n"
           "Livy, History of Rome, books 22 and 23 (22.44-22.61, 23.12)\n"
           "Where the two ancient sources disagree, both figures are given. Troop numbers and losses are ancient estimates.")
TAGS = "#history #ancientrome #hannibal #cannae #punicwars"
THUMB = dict(crop=(0, 0, 1371, 771), lines=[("86,000 MEN", 120, (245, 236, 210)), ("WALKED INTO", 84, (245, 236, 210)), ("A TRAP", 130, (220, 50, 40))])
