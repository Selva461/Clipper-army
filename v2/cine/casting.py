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


RED, CREAM = "#a3201c", "#e6d6ae"
LOOKS = {
    # Rome, about 200 BC: feathered Montefortino helmets, mail, long oval shields
    "hastati": look(RED, armor="mail", helmet="monte", plume="#7d1613", shield=sh("oval", "#a8221d", CREAM), flag="#a01c18"),
    "principes": look("#8f2a20", armor="mail", helmet="monte", plume="#231a18", shield=sh("oval", "#8c1c1a", "#d9b25a"), flag="#8c1c1a"),
    "triarii": look("#7a231c", armor="mail", helmet="monte", plume="#e9e2d0", shield=sh("oval", "#701614", "#e6d6ae"), greaves=BRONZE, weapon="spear", flag="#701614"),
    "velites": look("#d8c8a4", helmet="monte", helmetColor="#8a6a48", shield=sh("small", "#a8221d", CREAM), weapon="javelin"),
    "roman_horse": look(RED, armor="mail", helmet="monte", plume="#7d1613", shield=sh("round", "#a8221d", CREAM), weapon="spear", mount="horse", coat="#5a3820", cloth="#8c1c1a", cape="#8c1c1a"),
    "allied_horse": look("#b0563a", armor="mail", helmet="monte", plume="#e9e2d0", shield=sh("round", "#b0563a", CREAM), weapon="spear", mount="horse", coat="#7a5232", cloth="#94462e"),
    # Carthage and its allies
    "veteran": look("#e4dcc6", skin="#94705a", armor="mail", helmet="thracian", plume="#22366e", shield=sh("round", "#1f3a7d", "#d9b25a"), weapon="spear", greaves=BRONZE, beard="#1c120c", flag="#1f3a7d"),
    "libyan": look("#dfe3ea", skin="#94705a", armor="linen", armorColor="#d8d2be", helmet="conic", shield=sh("round", "#31559c", "#e6e0cc"), weapon="spear", beard="#1c120c", flag="#31559c"),
    "gaul": look("#3f6a8a", skin="#c49c80", legs="trousers", legColor="#5b5a3c", helmet="conic", helmetColor=STEEL, shield=sh("oval", "#3d6f8e", "#d8b25c"), beard="#a8692e", hair="#a8692e", sleeves=True, flag="#3d6f8e"),
    "spaniard": look("#efe6d2", skin="#a07b62", helmet="monte", helmetColor="#6b5a48", hair="#1c120c", shield=sh("oval", "#6a4a86", "#e6d6ae"), beard="#1c120c", flag="#6a4a86"),
    "numidian": look("#e9e0c8", skin="#6f4c3a", shield=sh("small", "#b08a58", "#6a4a2a"), weapon="javelin", mount="horse", coat="#8a6a48", cloth="#8a6a48", mane="#2a1c14"),
    "numidian_rome": look("#e9e0c8", skin="#6f4c3a", shield=sh("small", "#c4703a", "#efe0bc"), weapon="javelin", mount="horse", coat="#a88a66", cloth="#b4602e", mane="#3a281c"),
    "carth_horse": look("#dfe3ea", skin="#94705a", armor="scale", armorColor=BRONZE, helmet="thracian", plume="#22366e", shield=sh("round", "#1f3a7d", "#d9b25a"), weapon="spear", mount="horse", coat="#3a261a", cloth="#1f3a7d", cape="#1f3a7d"),
    "elephant": look("#dfe3ea", skin="#6f4c3a", weapon="javelin", mount="elephant", cloth="#22408c", clothTrim="#d9b25a"),
    # Macedon
    "phalangite": look("#7d2a6c", armor="linen", armorColor="#ded3b4", helmet="thracian", plume="#7d2a6c", shield=sh("small", "#c9a04a", "#7d2a6c"), weapon="sarissa", greaves=BRONZE, flag="#7d2a6c"),
    "hypaspist": look("#8a3a7c", armor="linen", armorColor="#e4dcc6", helmet="thracian", plume="#e9e2d0", shield=sh("round", "#c9a04a", "#7d2a6c"), weapon="spear", greaves=BRONZE, flag="#8a3a7c"),
    "companion": look("#6a2160", armor="linen", armorColor="#efe6d2", helmet="thracian", plume="#e9e2d0", weapon="spear", mount="horse", coat="#3a2418", cloth="#d8a94e", cape="#7d2a6c"),
    "thessalian": look("#8a3a7c", armor="linen", armorColor="#e4dcc6", helmet="thracian", weapon="spear", mount="horse", coat="#7a5232", cloth="#8a3a7c", cape="#8a3a7c"),
    # Persia
    "persian_foot": look("#2f7a56", skin="#9c7458", armor="scale", armorColor="#a08452", legs="trousers", legColor="#7d4a52", helmet="cap", helmetColor="#cbb894", shield=sh("wicker", "#b98e4c", "#5a3a1e"), weapon="spear", sleeves=True, beard="#17100a", flag="#2f7a56"),
    "persian_horse": look("#3a8a64", skin="#9c7458", armor="scale", armorColor="#a89058", legs="trousers", legColor="#8a4a7a", helmet="cap", helmetColor="#d6c7a6", weapon="spear", mount="horse", coat="#8a6240", cloth="#2f7a56", sleeves=True, beard="#17100a"),
    "chariot": look("#2f7a56", skin="#9c7458", armor="scale", armorColor="#a08452", legs="trousers", legColor="#7d4a52", helmet="cap", helmetColor="#cbb894", weapon="spear", mount="chariot", coat="#6a4a30", cloth="#2c6a50", sleeves=True, beard="#17100a"),
    # leaders
    "hannibal": look("#efe6d2", skin="#94705a", armor="scale", armorColor=BRONZE, helmet="thracian", plume="#1f3a7d", shield=sh("round", "#1f3a7d", "#e2b84a"), mount="horse", coat="#1c1410", cloth="#1f3a7d", cape="#27479a", beard="#1c120c", oneCoat=True),
    "scipio": look("#efe6d2", armor="scale", armorColor=BRONZE, helmet="monte", plume="#e9e2d0", shield=sh("round", "#a8221d", "#e2b84a"), mount="horse", coat="#e6ddcc", cloth="#a01c18", cape="#a01c18", oneCoat=True),
    "alexander": look("#6a2160", armor="linen", armorColor="#f4ecd8", helmet="thracian", helmetColor="#e2c06a", plume="#f4ecd8", weapon="spear", mount="horse", coat="#120e0c", cloth="#d8a94e", cape="#8c2a78", oneCoat=True),
    "darius": look("#6a2f7a", skin="#9c7458", legs="trousers", legColor="#e2b84a", hair="#17100a", crown=True, weapon="spear", mount="chariot", coat="#e6ddcc", cloth="#6a2f7a", sleeves=True, beard="#17100a"),
}


def names(prefix, n, look_name):
    return {f"{prefix}{i}": look_name for i in range(1, n + 1)}


CAST = {
    "zama": dict(
        ground="dry", hills=1.0, seed=7,
        units={**names("rh", 3, "hastati"), **names("rp", 3, "principes"), **names("rt", 3, "triarii"), **names("vel", 2, "velites"),
               "mas": "numidian_rome", "lae": "roman_horse", "el": "elephant", "c1": "gaul", "c2": "libyan", "c3": "veteran",
               "cnum": "numidian", "ccav": "carth_horse", "han": "hannibal"},
        north={"rh1", "rh2", "rh3", "rp1", "rp2", "rp3", "rt1", "rt2", "rt3", "vel1", "vel2", "mas", "lae"},
        leaders={"han": "Hannibal"},
        alias={"elephant": "el", "animals": "el", "hastati": "rh2", "principes": "rp2", "triarii": "rt2", "velites": "vel1", "light troops": "vel1", "lanes": "vel1",
               "mercenar": "c1", "first line": "c1", "second line": "c2", "third": "c3", "veterans": "c3", "best soldiers": "c3", "numidian": "cnum", "masinissa": "mas",
               "laelius": "lae", "carthaginian cavalry": "ccav", "roman cavalry": "lae", "scipio placed": "rh2", "front line": "rh2"},
        scenes={
            "z_deploy_c": dict(mood="dawn"), "z_deploy_r": dict(mood="dawn"), "z_lanes": dict(mood="day"),
            "z_elephants": dict(mood="day", exit={"el": "flow", "vel1": "flow", "vel2": "flow", "cnum": "rout"},
                                flows={"el": [[(860, 540), (860, 350), (860, 40)], [(1060, 540), (1060, 350), (1060, 40)], [(700, 560), (540, 630), (330, 760)]]}),
            "z_cavalry": dict(mood="day"), "z_clash": dict(mood="haze"), "z_break": dict(mood="haze", exit={"c2": "rout"}),
            "z_reform": dict(mood="haze"), "z_meet": dict(mood="haze"), "z_rear": dict(mood="dusk"), "z_end": dict(mood="dusk"),
            "z_coldopen": dict(mood="haze", after="z_break"), "z_coldopen_trap": dict(mood="dusk", after="z_meet")},
        order=["z_elephants", "z_cavalry", "z_clash", "z_break", "z_reform", "z_meet", "z_rear", "z_end"], quote="z_deploy_r"),
    "cannae": dict(
        ground="dust", hills=.7, seed=3,
        units={"rinf": "hastati", "rcav": "roman_horse", "acav": "allied_horse", "hcav": "carth_horse", "ncav": "numidian", "afl": "veteran", "afr": "veteran",
               "han": "hannibal", **{f"cres{i}": ("gaul" if i % 2 == 0 else "spaniard") for i in range(11)}},
        north={"rinf", "rcav", "acav"}, leaders={"han": "Hannibal"},
        labels={"cres5": "Gauls & Spaniards"},
        alias={"romans": "rinf", "legion": "rinf", "roman infantry": "rinf", "gauls": "cres5", "spaniards": "cres6", "centre": "cres5", "crescent": "cres5", "african": "afl",
               "hasdrubal": "hcav", "numidian": "ncav", "allied cavalry": "acav", "roman cavalry": "rcav", "paullus": "rinf"},
        scenes={
            "deploy_rome": dict(mood="dawn"), "deploy_rome_cav": dict(mood="dawn"), "deploy_carthage": dict(mood="dawn"), "deploy_africans": dict(mood="day"),
            "deploy_carthage_cav": dict(mood="day"), "cav_clash": dict(mood="day"), "cav_rout": dict(mood="day"),
            "cav_ride": dict(mood="day", paths={"hcav": [(520, 110), (1000, 70)]}), "center_push": dict(mood="haze"), "center_sag": dict(mood="haze"),
            "center_sag_hold": dict(mood="haze"), "africans_turn": dict(mood="haze"), "rear_charge": dict(mood="dusk"), "encircled": dict(mood="dusk"),
            "coldopen": dict(mood="haze"), "coldopen_trap": dict(mood="dusk")},
        order=["cav_clash", "cav_rout", "cav_ride", "center_push", "center_sag", "center_sag_hold", "africans_turn", "rear_charge", "encircled"], quote="deploy_rome"),
    "gaugamela": dict(
        ground="dust", hills=.45, seed=11,
        units={"plc": "persian_horse", "pc": "persian_foot", "prc": "persian_horse", "ch": "chariot", "*Darius": "darius", "phal": "phalangite", "hyp": "hypaspist",
               "comp": "companion", "thess": "thessalian", "res": "hypaspist", "fgr": "thessalian", "fgl": "thessalian", "*Alexander": "alexander", "brk": "persian_horse"},
        north={"plc", "pc", "prc", "ch", "*Darius", "brk"}, leaders={"*Darius": "Darius", "*Alexander": "Alexander"},
        alias={"chariot": "ch", "phalanx": "phal", "companion": "comp", "heavy cavalry": "comp", "wedge": "comp", "bactrian": "plc", "scythian": "plc", "parmenion": "thess",
               "mazaeus": "prc", "hypaspist": "hyp", "guard": "pc", "second line": "res", "persian line": "pc", "darius": "pc", "alexander": "comp"},
        scenes={"g_deploy_p": dict(mood="dawn"), "g_deploy_m": dict(mood="dawn"), "g_oblique": dict(mood="day"), "g_chariots": dict(mood="day"), "g_gap": dict(mood="day"),
                "g_wedge": dict(mood="haze"), "g_flee": dict(mood="haze"), "g_crisis": dict(mood="haze", exit={"pc": "rout"}), "g_return": dict(mood="dusk"), "g_end": dict(mood="dusk"),
                "g_coldopen": dict(mood="haze"), "g_coldopen_flee": dict(mood="haze")},
        order=["g_chariots", "g_gap", "g_wedge", "g_flee", "g_crisis", "g_return", "g_end"], quote="g_deploy_p"),
}


# More vertical Shorts from the same narration: name, scenes, on-screen hook, title. Each one starts and ends on whole
# sentences and makes sense alone. Hooks only say what the narration (and its source) says.
SHORTS = {
    "zama": [
        ("betrayed", [21, 22], "Hannibal's army turned on itself", "Hannibal's Own Men Attacked Each Other at Zama"),
        ("own_trick", [25, 27], "Beaten by his own invention", "Hannibal Lost to the Trick He Invented"),
        ("fire", [9, 11], "Two army camps burned in one night", "Scipio Burned Two Army Camps in One Night"),
        ("lagoon", [5, 6], "He took a city by wading through a lagoon", "The City That Fell Because of the Tide"),
        ("sword", [4], "He drew his sword on Rome's own nobles", "The Young Officer Who Refused to Abandon Rome"),
        ("switch", [8], "He fooled them for days, then switched", "The Oldest Trick in War, Done Perfectly"),
        ("meeting", [11, 12], "The two generals met face to face", "Hannibal and Scipio Met Before the Battle"),
        ("poison", [31], "How Hannibal's story really ended", "Hannibal's Last Choice")],
    "cannae": [
        ("crescent", [20, 21, 28], "He let the enemy push his centre back", "Why Hannibal Bent His Own Battle Line"),
        ("alps", [8, 9], "War elephants, rafts, then the Alps", "Hannibal's March Over the Alps"),
        ("ambush", [11], "He hid his whole army in the hills", "Hannibal Hid an Entire Army Above a Road"),
        ("oath", [5], "He was nine when he swore this oath", "The Oath a 9 Year Old Hannibal Swore"),
        ("ride", [24, 25, 26], "The cavalry ride that sealed Cannae", "The Ride Behind the Roman Army"),
        ("ring", [31, 32, 33], "Surrounded by an army half their size", "How 80,000 Romans Were Surrounded"),
        ("refused", [37], "Rome lost its army and still said no", "Rome Refused to Talk Peace After Cannae")],
    "gaugamela": [
        ("family", [5], "The king ran and left his family behind", "Darius Fled and Left His Family Behind"),
        ("offer", [7], "He was offered half an empire", "Alexander's Answer to a Peace Offer"),
        ("plain", [10, 11], "He levelled a whole plain to win", "Darius Built the Perfect Battlefield"),
        ("night", [13], "He refused to attack in the dark", "Alexander Would Not Steal His Victory"),
        ("sideways", [16, 18], "He walked his army sideways on purpose", "Alexander Marched Sideways and Broke an Empire"),
        ("rescue", [23, 24], "He gave up the chase to save his army", "The Message That Turned Alexander Around"),
        ("chase", [26], "He rode all night after a king", "Alexander Rode Through the Night After Darius")],
}
# which moment makes the thumbnail: scene, seconds
THUMBS = {"zama": (18, 13.0), "cannae": (28, 14.0), "gaugamela": (20, 6.0)}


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
    return dict(units=units, north=north, leaders={k: k[1:] for k in first if k.startswith("*")}, alias=alias, scenes={}, order=list(phases))
