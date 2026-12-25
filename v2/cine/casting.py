"""Who the coloured blocks of each battle are: figure looks, sides, light and the few moves a rectangle can't say.

An episode file holds the script, the map layers and the block states. This file dresses them. A new battle needs one
CAST entry here; if it has none, `default_cast` picks looks from the block colours and labels so it still renders.
"""

SKIN, BRONZE, STEEL = "#b8927a", "#a3834f", "#b9bdc0"


def look(tunic, *, skin=SKIN, armor="none", armorColor="#8f9296", helmet=None, helmetColor=BRONZE, plume=None, shield=None,
         weapon="sword", flag=None, **more):
    d = dict(tunic=tunic, skin=skin, armor=armor, armorColor=armorColor, helmet=helmet, helmetColor=helmetColor, plume=plume,
             shield=shield, weapon=weapon, flag=flag, **more)
    return {k: v for k, v in d.items() if v is not None}


def sh(shape, color, trim, **kw):
    return dict(shape=shape, color=color, trim=trim, **kw)


RED, CREAM = "#c4201c", "#f0e2ba"
BLUE, NAVY, SKY = "#2458c4", "#173a8c", "#4a86e0"
LOOKS = {
    # Rome, about 200 BC: feathered Montefortino helmets, mail, long oval shields
    "hastati": look(RED, armor="mail", helmet="monte", plume="#7d1613", shield=sh("oval", "#a8221d", CREAM), flag="#a01c18"),
    "principes": look(RED, armor="mail", helmet="monte", plume="#231a18", shield=sh("oval", RED, "#f0c860"), flag=RED),
    "triarii": look(RED, armor="mail", helmet="monte", plume="#f4ecd8", shield=sh("oval", "#9c1814", CREAM), greaves=BRONZE, weapon="spear", flag=RED),
    "velites": look("#e0604a", helmet="monte", helmetColor="#8a6a48", shield=sh("small", RED, CREAM), weapon="javelin"),
    "roman_horse": look(RED, armor="mail", helmet="monte", plume="#7d1613", shield=sh("round", "#a8221d", CREAM), weapon="spear", mount="horse", coat="#5a3820", cloth="#8c1c1a", cape="#8c1c1a"),
    "allied_horse": look("#b0563a", armor="mail", helmet="monte", plume="#e9e2d0", shield=sh("round", "#b0563a", CREAM), weapon="spear", mount="horse", coat="#7a5232", cloth="#94462e"),
    # Carthage and its allies
    "veteran": look(NAVY, skin="#94705a", armor="mail", helmet="thracian", plume="#e9c050", shield=sh("round", NAVY, "#e9c050"), weapon="spear", greaves=BRONZE, beard="#1c120c", flag=NAVY),
    "libyan": look(BLUE, skin="#94705a", armor="linen", armorColor="#e4dcc6", helmet="conic", shield=sh("round", BLUE, CREAM), weapon="spear", beard="#1c120c", flag=BLUE),
    "gaul": look(SKY, skin="#c49c80", legs="trousers", legColor="#4b4a3c", helmet="conic", helmetColor=STEEL, shield=sh("oval", SKY, CREAM), beard="#a8692e", hair="#a8692e", sleeves=True, flag=SKY),
    "spaniard": look("#3b74dc", skin="#a07b62", helmet="monte", helmetColor="#6b5a48", hair="#1c120c", shield=sh("oval", BLUE, "#e6d6ae"), beard="#1c120c", flag=BLUE),
    "numidian": look(SKY, skin="#6f4c3a", shield=sh("small", BLUE, CREAM), weapon="javelin", mount="horse", coat="#8a6a48", cloth=BLUE, mane="#2a1c14"),
    "numidian_rome": look("#d8452e", skin="#6f4c3a", shield=sh("small", RED, CREAM), weapon="javelin", mount="horse", coat="#a88a66", cloth=RED, mane="#3a281c"),
    "carth_horse": look(BLUE, skin="#94705a", armor="scale", armorColor=BRONZE, helmet="thracian", plume="#e9c050", shield=sh("round", NAVY, "#e9c050"), weapon="spear", mount="horse", coat="#5a3a26", cloth=NAVY, cape=BLUE),
    "elephant": look(SKY, skin="#6f4c3a", weapon="javelin", mount="elephant", cloth=BLUE, clothTrim="#e9c050"),
    # Macedon
    "phalangite": look("#8a2fc0", armor="linen", armorColor="#ded3b4", helmet="thracian", plume="#8a2fc0", shield=sh("small", "#c9a04a", "#8a2fc0"), weapon="sarissa", greaves=BRONZE, flag="#8a2fc0"),
    "hypaspist": look("#a04fd8", armor="linen", armorColor="#e4dcc6", helmet="thracian", plume="#e9e2d0", shield=sh("round", "#c9a04a", "#8a2fc0"), weapon="spear", greaves=BRONZE, flag="#a04fd8"),
    "companion": look("#7a2ab4", armor="linen", armorColor="#efe6d2", helmet="thracian", plume="#e9e2d0", weapon="spear", mount="horse", coat="#3a2418", cloth="#d8a94e", cape="#8a2fc0"),
    "thessalian": look("#a04fd8", armor="linen", armorColor="#e4dcc6", helmet="thracian", weapon="spear", mount="horse", coat="#7a5232", cloth="#a04fd8", cape="#a04fd8"),
    # Persia
    "persian_foot": look("#1f8f50", skin="#9c7458", armor="scale", armorColor="#a08452", legs="trousers", legColor="#7d4a52", helmet="cap", helmetColor="#cbb894", shield=sh("wicker", "#b98e4c", "#5a3a1e"), weapon="spear", sleeves=True, beard="#17100a", flag="#1f8f50"),
    "persian_horse": look("#2fa863", skin="#9c7458", armor="scale", armorColor="#a89058", legs="trousers", legColor="#8a4a7a", helmet="cap", helmetColor="#d6c7a6", weapon="spear", mount="horse", coat="#8a6240", cloth="#1f8f50", sleeves=True, beard="#17100a"),
    "chariot": look("#1f8f50", skin="#9c7458", armor="scale", armorColor="#a08452", legs="trousers", legColor="#7d4a52", helmet="cap", helmetColor="#cbb894", weapon="spear", mount="chariot", coat="#6a4a30", cloth="#1f8f50", sleeves=True, beard="#17100a"),
    # Main characters. Each one has a look nobody else in any army wears, readable from far away and the same in every video:
    # one shape on the head, one armour, one cape, one horse. A test keeps it that way.
    "scipio": look(RED, star=True, skin="#c99a78", armor="plate", armorColor="#ffd05a", badge="#e02b24", hair="#5a3216", curls=True, crown="laurel", cape="#d81e1e", capeTrim="#ffd05a",
                   greaves="#ffd05a", mount="horse", coat="#f4efe6", mane="#ffffff", cloth=RED, oneCoat=True),
    "hannibal": look("#1c4fc0", star=True, skin="#94705a", armor="plate", armorColor="#23262e", trim="#ffc83a", badge="#3f8cff", hair="#17100c", curls=True, beard="#17100c", eyepatch=True, crown="band", gem="#3f8cff",
                     cape="#1746b4", capeTrim="#ffc83a", fur="#cfc8bc", greaves="#23262e", mount="horse", coat="#15110f", mane="#050404", cloth="#1c4fc0", oneCoat=True),
    "masinissa": look("#ff8a1e", star=True, skin="#8d6248", hair="#120c09", curls=True, crown="feathers", bandColor="#ffc83a", plume="#ff7a1a", shield=sh("small", "#ff8a1e", "#fff0c8"), weapon="javelin",
                      cape="#e8b04a", spots=True, mount="horse", coat="#d9b27c", mane="#5a3a20", cloth="#ff8a1e", oneCoat=True),
    "laelius": look("#a81616", star=True, skin="#d2a283", armor="plate", armorColor="#e4e9ee", trim="#c4201c", badge="#c4201c", helmet="monte", helmetColor="#e4e9ee", crest="side", plume="#ff3a2a", hair="#8a4a1e",
                    cape="#f4efe6", capeTrim="#c4201c", greaves="#e4e9ee", mount="horse", coat="#7a3414", mane="#2a120a", cloth="#f4efe6", oneCoat=True),
    "paullus": look("#f4efe6", star=True, skin="#c99a78", armor="plate", armorColor="#c98a4a", badge="#f4efe6", hair="#d9d5cc", curls=True, beard="#d9d5cc", crown="band", gem="#e02b24", cape="#7c1414", capeTrim="#f4efe6",
                    greaves="#c98a4a", mount="horse", coat="#8f8a84", mane="#4a4744", cloth="#7c1414", oneCoat=True),
    "alexander": look("#8a2fc0", star=True, skin="#d2a283", armor="plate", armorColor="#ffd05a", badge="#8a2fc0", helmet="thracian", helmetColor="#ffd05a", crest="lion", hair="#d9962e", weapon="spear", cape="#a63ae0", capeTrim="#ffd05a",
                      greaves="#ffd05a", mount="horse", coat="#0e0c0c", mane="#000000", cloth="#ffd05a", oneCoat=True),
    "parmenion": look("#5a2a80", star=True, skin="#c99a78", armor="plate", armorColor="#d8dde2", trim="#8a2fc0", badge="#8a2fc0", helmet="monte", helmetColor="#d8dde2", crest="wings", hair="#e6e2da", beard="#e6e2da", shield=sh("round", "#d8dde2", "#8a2fc0"),
                      weapon="spear", cape="#e6e2da", capeTrim="#8a2fc0", greaves="#d8dde2", mount="horse", coat="#a8a29a", mane="#e6e2da", cloth="#8a2fc0", oneCoat=True),
    "darius": look("#0f7a40", star=True, skin="#9c7458", armor="scale", armorColor="#ffc83a", legs="trousers", legColor="#ffc83a", hair="#17100a", curls=True, beard="#17100a", crown="tiara", weapon="spear", cape="#0b5c30", capeTrim="#ffc83a", fur="#ffc83a",
                   mount="chariot", coat="#f4efe6", mane="#ffffff", cloth="#ffc83a", sleeves=True, oneCoat=True),
}


HEROES = tuple(n for n, l in LOOKS.items() if l.get("star"))        # the main characters: own look, own introduction, always named and lit up in battle


def names(prefix, n, look_name):
    return {f"{prefix}{i}": look_name for i in range(1, n + 1)}


CAST = {
    "zama": dict(
        ground="dry", hills=1.0, seed=7, teams=[("Romans", "#e02b24"), ("Hannibal's army", "#2f6fe8")],
        units={**names("rh", 3, "hastati"), **names("rp", 3, "principes"), **names("rt", 3, "triarii"), **names("vel", 2, "velites"),
               "mas": "numidian_rome", "lae": "roman_horse", "el": "elephant", "c1": "gaul", "c2": "libyan", "c3": "veteran",
               "cnum": "numidian", "ccav": "carth_horse"},
        north={"rh1", "rh2", "rh3", "rp1", "rp2", "rp3", "rt1", "rt2", "rt3", "vel1", "vel2", "mas", "lae"},
        characters={"sci": dict(name="Scipio", look="scipio", leads="rh2"), "han": dict(name="Hannibal", look="hannibal", leads="c3"),
                    "masi": dict(name="Masinissa", look="masinissa", leads="mas"), "lael": dict(name="Laelius", look="laelius", leads="lae")},
        labels={**names("rh", 3, None), **names("rp", 3, None), **names("rt", 3, None), "rh2": "Roman front line", "rp2": "Second line", "rt2": "Old soldiers",
                "vel1": "Light soldiers", "vel2": None, "mas": "Masinissa's riders", "lae": "Laelius's riders", "el": "80 elephants", "c1": "Hired fighters", "c2": "New soldiers",
                "c3": "Hannibal's best men", "cnum": "Hannibal's riders", "ccav": "Hannibal's riders"},
        alias={"some of the elephants": "el#2", "panic": "el#2", "the others keep": "el#0", "empty paths": "el#0", "run through the gaps": "el#0", "light soldiers jump": "el#0", "elephant": "el", "light soldiers": "vel1", "paths": "vel1", "gaps": "vel1", "hired": "c1", "new soldiers": "c2", "second line": "c2", "best men": "c3", "hannibal's men": "c3",
               "his own riders": "cnum", "hannibal's own riders": "cnum", "hannibal's riders": "ccav", "masinissa": "masi", "laelius": "lael", "scipio(?!')": "sci", "imagine you are scipio": "sci", "red is rome": "rh2", "blue is": "han", "the roman general": "sci", "he tells his army": "sci", "hannibal(?!')": "han", "his riders": "ccav", "the riders": "mas", "thousands of them": "mas",
               "front line": "rh2", "roman": "rh2", "he leaves long": "rp2", "three short lines": "rh2", "one long line": "rh2", "twenty thousand": "c3"},
        scenes={
            "z_deploy_c": dict(mood="dawn"), "z_deploy_r": dict(mood="dawn"), "z_lanes": dict(mood="day"),
            "z_elephants": dict(mood="day", exit={"el": "flow", "vel1": "flow", "vel2": "flow", "cnum": "rout"},
                                flows={"el": [[(860, 440), (860, 330), (860, 40)], [(1060, 440), (1060, 330), (1060, 40)], [(700, 560), (540, 630), (330, 760)]]}),
            "z_cavalry": dict(mood="day"), "z_clash": dict(mood="haze"), "z_break": dict(mood="haze", exit={"c2": "rout"}),
            "z_reform": dict(mood="haze"), "z_meet": dict(mood="haze"), "z_rear": dict(mood="dusk"), "z_end": dict(mood="dusk"),
            "z_coldopen": dict(mood="haze", after="z_clash", exit={"c1": "rout", "c2": "rout"}), "z_coldopen_trap": dict(mood="dusk", after="z_meet", secret=["mas", "lae", "masi", "lael"])},
        order=["z_elephants", "z_cavalry", "z_clash", "z_break", "z_reform", "z_meet", "z_rear", "z_end"], quote="z_deploy_r", only={"z_rush": "zama_chain"}),
    "cannae": dict(
        ground="dry", hills=.7, seed=3, teams=[("Romans", "#e02b24"), ("Hannibal's army", "#2f6fe8")],
        units={"rinf": "hastati", "rcav": "roman_horse", "acav": "allied_horse", "hcav": "carth_horse", "ncav": "numidian", "afl": "veteran", "afr": "veteran",
               **{f"cres{i}": ("gaul" if i % 2 == 0 else "spaniard") for i in range(11)}},
        north={"rinf", "rcav", "acav"}, characters={"han": dict(name="Hannibal", look="hannibal", leads="cres5"), "paul": dict(name="Paullus", look="paullus", leads="rinf")},
        labels={"rinf": "Romans", "rcav": "Roman riders", "acav": "Roman riders", "hcav": "Hannibal's heavy riders", "ncav": "Hannibal's fast riders",
                "afl": "Hannibal's best men", "afr": "Hannibal's best men", "cres5": "Men from Gaul and Spain"},
        alias={"hannibal(?!')": "han", "he stands in the middle": "han", "he is right there": "han", "roman riders over there": "acav", "roman rider": "rcav", "one group": "rcav", "heavy": "hcav", "hannibal's heavy riders": "hcav", "these ones": "hcav", "his riders": "hcav", "ride all the way": "hcav",
               "horses come back": "hcav", "his horses": "hcav", "fast ones": "ncav", "best men": "afl", "best soldiers": "cres5", "two ends": "afl", "gaul": "cres5", "his middle": "cres5", "his line": "cres5", "the bent line": "cres5",
               "they step back": "cres5", "hammer": "rinf", "block": "rinf", "roman": "rinf", "red is rome": "rinf", "blue is": "cres5", "the men in the middle": "rinf"},
        scenes={
            "deploy_rome": dict(mood="dawn"), "deploy_rome_cav": dict(mood="dawn"), "deploy_carthage": dict(mood="dawn"), "deploy_africans": dict(mood="day"),
            "deploy_carthage_cav": dict(mood="day"), "cav_clash": dict(mood="day"), "cav_rout": dict(mood="day"),
            "cav_ride": dict(mood="day", paths={"hcav": [(520, 110), (1000, 70)]}), "center_push": dict(mood="haze"), "center_sag": dict(mood="haze"),
            "center_sag_hold": dict(mood="haze"), "africans_turn": dict(mood="haze"), "rear_charge": dict(mood="dusk"), "encircled": dict(mood="dusk"),
            "coldopen": dict(mood="haze"), "coldopen_trap": dict(mood="dusk")},
        order=["cav_clash", "cav_rout", "cav_ride", "center_push", "center_sag", "center_sag_hold", "africans_turn", "rear_charge", "encircled"], quote="deploy_rome"),
    "gaugamela": dict(
        ground="dry", hills=.45, seed=11, teams=[("Darius's army", "#1c9a52"), ("Alexander's army", "#9a35d6")],
        units={"plc": "persian_horse", "pc": "persian_foot", "prc": "persian_horse", "ch": "chariot", "phal": "phalangite", "hyp": "hypaspist",
               "comp": "companion", "thess": "thessalian", "res": "hypaspist", "fgr": "thessalian", "fgl": "thessalian", "brk": "persian_horse"},
        north={"plc", "pc", "prc", "ch", "brk", "*Darius"}, characters={"*Darius": dict(name="Darius", look="darius"), "*Alexander": dict(name="Alexander", look="alexander"),
                    "parm": dict(name="Parmenion", look="parmenion", leads="thess")},
        labels={"plc": "Persian riders", "pc": "Darius's guards", "prc": "Persian riders", "ch": "200 chariots", "phal": "Wall of spears", "hyp": "Alexander's guards", "comp": "Alexander's best riders",
                "thess": "Parmenion's riders", "res": "The second line", "brk": "Persian riders"},
        alias={"chariot": "ch", "wall of": "phal", "alexander's men": "phal", "his horses": "comp", "best riders": "comp", "his riders": "comp", "alexander(?!')": "*Alexander", "he turns his horses": "*Alexander", "he goes back": "*Alexander", "alexander has to choose": "*Alexander", "the persian riders": "plc", "green riders": "prc", "straight through the line": "brk",
               "parmenion": "parm", "second line": "res", "green line": "pc", "green is persia": "pc", "green has": "pc", "the king of persia": "*Darius", "the most powerful man": "*Darius", "at the king": "*Darius", "the middle of the persian": "pc", "darius(?!')": "*Darius", "purple": "comp"},
        scenes={"g_deploy_p": dict(mood="dawn"), "g_deploy_m": dict(mood="dawn"), "g_oblique": dict(mood="day"), "g_chariots": dict(mood="day", lanes={"phal": 4, "res": 4}, through={"ch": "phal"}), "g_gap": dict(mood="day"),
                "g_wedge": dict(mood="haze"), "g_flee": dict(mood="haze"), "g_crisis": dict(mood="haze", exit={"pc": "rout"}), "g_return": dict(mood="dusk"), "g_end": dict(mood="dusk"),
                "g_coldopen": dict(mood="haze"), "g_coldopen_flee": dict(mood="haze")},
        order=["g_chariots", "g_gap", "g_wedge", "g_flee", "g_crisis", "g_return", "g_end"], quote="g_deploy_m"),
}


# More vertical Shorts from the same narration: name, scenes, on-screen hook, title. Each one starts and ends on whole
# sentences and makes sense alone. Hooks only say what the narration (and its source) says.
# The whole battle in 3 to 5 minutes, as a wide video: its title, and which scenes of the long film it is made of
BRIEFS = {
    "zama": ("Zama 202 BC: How Rome Beat 80 War Elephants in One Day", [0, 2, 16, 17, 20, 21, 26, 29, 30]),
    "cannae": ("Cannae 216 BC: Hannibal's Perfect Trap in 4 Minutes", [0, 16, 18, 19, 22, 23, 24, 26, 27, 30, 31, 32, 38]),
    "gaugamela": ("Gaugamela 331 BC: The Gap That Beat an Empire", [0, 2, 3, 15, 19, 21, 22, 23, 25, 26, 28, 29, 33]),
}

SHORTS = {
    "zama": [
        ("betrayed", [23, 24], "Hannibal's army turned on itself", "Hannibal's Own Men Attacked Each Other at Zama"),
        ("own_trick", [27, 29], "Beaten by his own invention", "Hannibal Lost to the Trick He Invented"),
        ("fire", [11, 13], "Two army camps burned in one night", "Scipio Burned Two Army Camps in One Night"),
        ("lagoon", [7, 8], "He took a city by wading through a lagoon", "The City That Fell Because of the Tide"),
        ("sword", [6], "He drew his sword on Rome's own nobles", "The Young Officer Who Refused to Abandon Rome"),
        ("switch", [10], "He fooled them for days, then switched", "The Oldest Trick in War, Done Perfectly"),
        ("meeting", [13, 14], "The two generals met face to face", "Hannibal and Scipio Met Before the Battle"),
        ("poison", [33], "How Hannibal's story really ended", "Hannibal's Last Choice")],
    "cannae": [
        ("crescent", [18, 19, 28], "He let the enemy push his centre back", "Why Hannibal Bent His Own Battle Line"),
        ("alps", [8, 9], "War elephants, rafts, then the Alps", "Hannibal's March Over the Alps"),
        ("ambush", [11], "He hid his whole army in the hills", "Hannibal Hid an Entire Army Above a Road"),
        ("oath", [5, 6], "He was nine when he swore this oath", "The Oath a 9 Year Old Hannibal Swore"),
        ("ride", [22, 23, 24], "The horse ride that sealed Cannae", "The Ride Behind the Roman Army"),
        ("ring", [30, 31, 32], "Surrounded by an army half their size", "How 80,000 Romans Were Surrounded"),
        ("refused", [36], "Rome lost its army and still said no", "Rome Refused to Talk Peace After Cannae")],
    "gaugamela": [
        ("family", [9], "The king ran and left his family behind", "Darius Fled and Left His Family Behind"),
        ("offer", [11], "He was offered half an empire", "Alexander's Answer to a Peace Offer"),
        ("plain", [14, 15], "He levelled a whole plain to win", "Darius Built the Perfect Battlefield"),
        ("night", [17, 18], "He refused to attack in the dark", "Alexander Would Not Steal His Victory"),
        ("sideways", [21, 23], "He walked his army sideways on purpose", "Alexander Marched Sideways and Broke an Empire"),
        ("rescue", [28, 29], "He gave up the chase to save his army", "The Message That Turned Alexander Around"),
        ("chase", [31, 32], "He rode all night after a king", "Alexander Rode Through the Night After Darius")],
}
# Shorts written for the phone from the first word, not cut out of the long film: name, scenes, on-screen hook, title.
# Shape: the odd fact as a question (0-5 s), why it matters, the trick, the clash, the collapse, and a last line that leads back into the question.
# A Short never ends on a promise. The openings of the long films used to be Shorts too, and asked a question nobody answered.
# Gaugamela: Arrian, Anabasis 3.8 (ground levelled, 200 chariots), 3.13 (sideways, ranks opened), 3.14 (the gap, Darius the first to run).
# Zama: Polybius 15.14 (bugle, wounded to the rear, one line, equal in numbers and bravery, riders back at the right moment), 15.15 (Hannibal gets away), 15.16 (he tired the Romans first).
# Zama, `chain`: Polybius 15.9 (straight roads, fast men in them with orders to fight and then fall back down the roads), 15.12 (horns, some turn on their own riders, the rest cost the fast men dearly, then leave by the gaps).
# The `chain` Shorts (Zama, Alesia, Agincourt) are a test since 24 Dec 2026: one problem after the other, "But... So...", told to "you". Compare them with the other Shorts before writing more.
# Cannae: Polybius 3.113-114 (crescent, 80,000 against about 40,000 on foot), 3.115 (centre gives way, Africans turn in), 3.116 (riders from behind).
TOLD = {
    "zama": [
        ("full_stop", [
            (("battle", "z_clash"), "Who stops in the middle of a battle? Red is Rome. Blue is Hannibal. And the Roman general, Scipio, is about to do it."),
            (("battle", "z_break"), "{HANNIBAL'S PLAN} Hannibal sends his weaker men first, to make the Romans tired. His best men wait at the back, and rest."),
            (("battle", "z_reform"), "{STOP!} So Scipio blows a horn, and calls his men back. {^ONE LONG LINE} The hurt men go to the back. The tired men stay in the middle. The fresh men go to the sides."),
            (("battle", "z_meet"), "{THE BEST AGAINST THE BEST} Now the two lines crash together. Same numbers, same courage. Nobody takes a step back."),
            (("battle", "z_rear"), "{LOOK BEHIND HANNIBAL} And then, horses. The riders of Rome are back, and they hit him from behind."),
            (("battle", "z_end"), "{HANNIBAL LOSES} Hannibal gets away, but his army does not. So who stops in the middle of a battle? Scipio. And he wins it."),
        ], "Who stops in the middle of a battle?", "He Stopped in the Middle of a Battle, and Beat Hannibal"),
        ("chain", [
            (("battle", "z_rush"), "Eighty war elephants are running at your army. What do you do? You stand close together, and hold up your shields."),
            (("battle", "z_deploy_r"), "{TOO HEAVY} But an elephant is as heavy as a truck. It walks right through a shield. {^LEAVE A ROAD} So you leave empty roads, all the way through your own army."),
            (("battle", "z_lanes"), "{SOMEBODY HAS TO GO FIRST} But an elephant does not know about your road. So you put your fastest men in it. They fight, and then they run back, down the road."),
            (("battle", "z_elephants"), "{MAKE SOME NOISE} But now the elephants are coming. So everybody blows a horn, all at once. {WRONG WAY} Some of them panic, and run into their own riders. The others hit your fast men hard. {^THE OPEN DOOR} But then they see the empty roads. And out they go."),
            (("battle", "z_clash"), "{THE ELEPHANTS OF HANNIBAL} That is how Rome beat the elephants of Hannibal. You cannot stop an elephant. {SCIPIO OF ROME} So Scipio held the door open."),
        ], "80 elephants. What do you do?", "Never Try to Stop an Elephant. Do This Instead.")],
    "cannae": [
        ("lose_the_middle", [
            (("battle", "coldopen"), "Why does Hannibal want the middle of his army to lose? Red is Rome, with eighty thousand men on foot. Blue has about half."),
            (("battle", "deploy_africans"), "{^LOOK AT THE SHAPE} Look at his line. It bends towards the Romans, like a bow. And his best men stand at the two ends, and wait."),
            (("battle", "center_push"), "{THE MIDDLE GIVES WAY} The Romans push the middle back, and back. They think they are winning. So they all run in."),
            (("battle", "africans_turn"), "{^NOW} And now Hannibal's best men are on both sides of them. They turn, and they attack."),
            (("battle", "rear_charge"), "{AND THE DOOR SHUTS} Then his riders hit the Romans from behind. Front, back, left, right. There is no way out."),
            (("battle", "encircled"), "{THE BIGGER ARMY LOSES} Most of the biggest army Rome had ever sent is gone in one day. That is why Hannibal wanted the middle to lose."),
        ], "Why does he want to lose the middle?", "Hannibal Let Rome Push Him Back. It Was a Trap.")],
    "gaugamela": [
        ("one_step", [
            (("battle", "g_chariots"), "Two hundred chariots are racing at you, with blades on the wheels. What do you do? {THE KING'S SECRET WEAPON} The king of Persia even made the whole field flat, just for them."),
            (("battle", "g_oblique"), "{^WALK AWAY} So Alexander walks sideways, off the flat ground. Now the king has to follow him."),
            (("battle", "g_chariots"), "And here come the chariots. {^STEP ASIDE} Alexander's men just take one step aside. Most of the chariots race straight through the holes, and hit nobody."),
            (("battle", "g_gap"), "{^LOOK AT THE GREEN LINE} Now watch the green line. It stretches to follow him, and it breaks."),
            (("battle", "g_wedge"), "{STRAIGHT AT THE KING} Alexander turns, and rides into the hole. Not at the soldiers. At the king."),
            (("battle", "g_flee"), "{THE KING RUNS} And Darius runs. One old writer says he was the first to run. His giant army falls apart. So, what do you do?"),
            (("battle", "g_chariots"), "{^ONE STEP TO THE SIDE} You take one step to the side, and let them drive past."),
        ], "200 chariots are coming. What do you do?", "How Do You Stop 200 Chariots With Blades? One Step.")],
}
# which moment makes the thumbnail: scene, seconds
THUMBS = {"zama": (20, 13.0), "cannae": (27, 14.0), "gaugamela": (25, 6.0)}
# YouTube covers: whose face, which phase lies behind it, up to three true words, how far into the phase. The first is for the 3 to 5 minute version, the second for the long film.
POSTERS = {
    "zama": [("scipio", "z_elephants", "STEP ASIDE", .5), ("hannibal", "z_rear", "BEHIND HIM", .6)],
    "cannae": [("hannibal", "africans_turn", "IT'S A TRAP", .7), ("hannibal", "encircled", "NO WAY OUT", .6)],
    "gaugamela": [("alexander", "g_wedge", "STRAIGHT AT HIM", .6), ("darius", "g_flee", "HE RAN", .6)],
}


def _match(label, table):
    low = label.lower()
    return next((v for words, v in table if any(w in low for w in words)), None)


def default_cast(battle):
    """A usable cast for an episode nobody has dressed yet: sides from where blocks start, looks from their labels."""
    phases, labels = battle["phases"], battle["labels"]
    first = {}
    for a, b, *_ in phases.values():
        for s in (a, b):
            for k, v in s.items():
                if v[4] > 0.05:
                    first.setdefault(k, v)
    north = {k for k, v in first.items() if v[1] < 540}
    units = {}
    for k, v in first.items():
        label = labels.get(k) or k
        riding = _match(label, [(("elephant",), "elephant"), (("chariot",), "chariot"), (("cav", "horse", "numid", "rider", "knight"), "horse")])
        if k.startswith("*"):
            units[k] = "scipio" if k in north else "hannibal"
        elif riding == "horse":
            units[k] = "roman_horse" if k in north else "carth_horse"
        else:
            units[k] = riding or ("hastati" if k in north else "veteran")
    alias = {w.lower(): k for k in first for w in (labels.get(k) or "").replace("&", " ").split() if len(w) > 4}
    return dict(units=units, north=north, characters={k: dict(name=k[1:], look=units[k]) for k in first if k.startswith("*")}, alias=alias, scenes={}, order=list(phases))
