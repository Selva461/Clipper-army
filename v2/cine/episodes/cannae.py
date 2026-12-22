"""Cannae, 216 BC: the ~12.5-minute cut (Avles 21 Dec: shorter than 20 min).

Built from the full script (cannae_full.py) by keeping its strongest segments; two new bridge segments
replace the cut background. Facts: Polybius book 3, Livy books 22-23.
"""
from episodes.cannae_battle import BATTLE  # noqa: F401
from episodes.cannae_full import SEGMENTS as FULL

TITLE = "Rome Sent 86,000 Men to Crush Hannibal — Until He Let Them Win the Middle"

ROAD = ("The oath", "Over the Alps", "Two ambushes", "The Delayer", "The field by the river", "The crescent",
        "The fight by the river", "The centre bends", "The trap closes", "The city that would not break")


def ch(n):
    return (("chapter", f"Chapter {n}: {ROAD[n - 1]}"), "")


BRIDGE_OATH = (("map", (9.0, 40.5, 2900), ["carthage", "rome", "spain_barcid", "hamilcar"]),
               "To understand Cannae, go back to a war Rome and Carthage had already fought. Carthage was the great trading city of North Africa. "
               "In the first war between them, which ended in two hundred and forty one B C, Carthage lost Sicily to Rome. "
               "One Carthaginian commander, Hamilcar Barca, never accepted that defeat. He took an army to Spain to build Carthage a new empire there. "
               "And Polybius, a Greek historian who spoke to men who had lived through these wars, tells a story about Hamilcar's son.")
BRIDGE_AMBUSH = (("map", (12.8, 42.0, 1250), ["trebia", "trasimene_hit"]),
                 "Rome sent its armies against him. In December, at the river Trebia, Hannibal hid his brother Mago with two thousand men in a stream bed "
                 "and caught a Roman army from behind. The next June, at Lake Trasimene, he hid his whole army in the hills above a lakeside road "
                 "and destroyed another, killing about fifteen thousand Romans and the consul Flaminius. Two battles, two armies gone, "
                 "both on ground Hannibal had chosen.")

SEGMENTS = (
    [FULL[0], FULL[1], FULL[2]]
    + [ch(1), BRIDGE_OATH, FULL[7], FULL[8]]
    + [ch(2), FULL[11], FULL[12]]
    + [ch(3), BRIDGE_AMBUSH]
    + [ch(4), FULL[20], FULL[23], FULL[25]]
    + [ch(5), FULL[28], FULL[29]]
    + [ch(6), FULL[32], FULL[33], FULL[34]]
    + [ch(7), FULL[37], FULL[38], FULL[39]]
    + [ch(8), FULL[41], FULL[42]]
    + [ch(9), FULL[45], FULL[46], FULL[47], FULL[48], FULL[50]]
    + [ch(10), FULL[55], FULL[57], FULL[58], FULL[59]]
)

BATTLE_CHAPTERS = (ch(7)[0][1], ch(8)[0][1], ch(9)[0][1])

# Shorts cut from this episode: (name, first segment, last segment, on-screen hook)
SHORTS = [("cannae_trap", [0, 1, 2], "80,000 Romans walked into this trap"), ("cannae_paullus", [34, 35], "The consul who refused to run")]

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
