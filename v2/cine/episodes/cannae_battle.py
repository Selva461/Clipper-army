"""Cannae battle diagram: unit positions per phase (screen: north up, Romans at the top facing south, river Aufidus on the left)."""
from render_common import CARTH_C, ROME_C

# unit state: x, y (centre), w, h, alpha
S0 = {
    "rinf": (960, 300, 700, 210, 0), "rcav": (440, 300, 150, 90, 0), "acav": (1480, 300, 190, 90, 0),
    "hcav": (440, 760, 170, 90, 0), "ncav": (1480, 760, 190, 90, 0),
    "afl": (610, 700, 120, 190, 0), "afr": (1310, 700, 120, 190, 0),
    "cres": (960, 700, 0, 0, 0), "bulge": (110, 0, 0, 0, 0), "han": (960, 735, 0, 0, 0),
}


def st(**kw):
    s = dict(S0)
    s.update(kw)
    return s


FULL = dict(rinf=(960, 300, 480, 300, 1), rcav=(440, 300, 150, 90, 1), acav=(1480, 300, 190, 90, 1), hcav=(440, 760, 170, 90, 1),
            ncav=(1480, 760, 190, 90, 1), afl=(610, 700, 120, 190, 1), afr=(1310, 700, 120, 190, 1), cres=(960, 700, 0, 0, 1),
            bulge=(110, 0, 0, 0, 0), han=(960, 735, 0, 0, 1))
PUSH = dict(FULL, rinf=(960, 480, 470, 300, 1), bulge=(20, 0, 0, 0, 0), rcav=(440, 300, 150, 90, 0), acav=(1480, 300, 190, 90, 0),
            hcav=(1250, 130, 170, 90, 1), ncav=(1650, 250, 190, 90, 0.0))
SAG = dict(PUSH, rinf=(960, 590, 400, 320, 1), bulge=(-120, 0, 0, 0, 0), hcav=(1250, 130, 170, 90, 1))
TRAP = dict(SAG, afl=(700, 600, 120, 230, 1), afr=(1220, 600, 120, 230, 1), hcav=(960, 385, 380, 80, 1))
RING = dict(TRAP, rinf=(960, 595, 360, 300, 1), afl=(725, 600, 110, 260, 1), afr=(1195, 600, 110, 260, 1), hcav=(960, 405, 360, 70, 1), cres=(960, 700, 0, 0, 1))

PHASES = {
    # name: (start state, end state, arrows [(points, start_p, end_p, colour)], captions [(text, start_p)])
    "coldopen": (PUSH, SAG, [([(960, 300), (960, 470)], 0.0, 0.6, ROME_C)], [("The Roman centre pushes forward", 0.05)]),
    "coldopen_trap": (SAG, TRAP, [([(610, 700), (690, 580)], 0.1, 0.45, CARTH_C), ([(1310, 700), (1230, 580)], 0.1, 0.45, CARTH_C),
                                  ([(1250, 130), (1100, 220), (960, 290)], 0.45, 0.9, CARTH_C)], [("The trap closes", 0.3)]),
    "deploy_rome": (st(rinf=(960, 300, 900, 120, 0)), st(rinf=(960, 300, 480, 300, 1)), [], [("Roman infantry: deep, narrow, about 80,000", 0.2)]),
    "deploy_rome_cav": (st(rinf=(960, 300, 480, 300, 1)), st(rinf=(960, 300, 480, 300, 1), rcav=(440, 300, 150, 90, 1), acav=(1480, 300, 190, 90, 1)), [],
                        [("Roman cavalry by the river, allied cavalry on the open flank", 0.25)]),
    "deploy_carthage": (st(rinf=(960, 300, 480, 300, 1), rcav=(440, 300, 150, 90, 1), acav=(1480, 300, 190, 90, 1)),
                        st(rinf=(960, 300, 480, 300, 1), rcav=(440, 300, 150, 90, 1), acav=(1480, 300, 190, 90, 1), cres=(960, 700, 0, 0, 1), bulge=(110, 0, 0, 0, 0)),
                        [], [("Gauls and Spaniards in a forward crescent", 0.3)]),
    "deploy_africans": (dict(FULL, afl=(610, 700, 120, 190, 0), afr=(1310, 700, 120, 190, 0), hcav=(440, 760, 170, 90, 0), ncav=(1480, 760, 190, 90, 0), han=(960, 735, 0, 0, 0)),
                        dict(FULL, hcav=(440, 760, 170, 90, 0), ncav=(1480, 760, 190, 90, 0), han=(960, 735, 0, 0, 0)), [], [("African veterans, held back at each end", 0.25)]),
    "deploy_carthage_cav": (dict(FULL, hcav=(440, 760, 170, 90, 0), ncav=(1480, 760, 190, 90, 0), han=(960, 735, 0, 0, 0)), FULL, [],
                            [("Hasdrubal's heavy cavalry (left), Numidians (right)", 0.2)]),
    "cav_clash": (FULL, dict(FULL, hcav=(440, 430, 170, 90, 1), rcav=(440, 360, 150, 90, 1)), [([(440, 715), (440, 480)], 0.1, 0.5, CARTH_C)],
                  [("Cavalry clash by the river", 0.2)]),
    "cav_rout": (dict(FULL, hcav=(440, 430, 170, 90, 1), rcav=(440, 360, 150, 90, 1)), dict(FULL, hcav=(440, 330, 170, 90, 1), rcav=(330, 40, 120, 70, 0)),
                 [([(440, 340), (340, 80)], 0.05, 0.5, ROME_C)], [("Roman cavalry broken", 0.3)]),
    "cav_ride": (dict(FULL, hcav=(440, 330, 170, 90, 1), rcav=(330, 40, 120, 70, 0)),
                 dict(FULL, hcav=(1330, 230, 170, 90, 1), rcav=(330, 40, 120, 70, 0), acav=(1700, 60, 150, 70, 0), ncav=(1700, 180, 190, 90, 0.6)),
                 [([(440, 330), (600, 110), (1000, 90), (1330, 210)], 0.0, 0.6, CARTH_C), ([(1480, 300), (1750, 80)], 0.55, 0.9, (90, 60, 40))],
                 [("Hasdrubal rides behind the Roman army", 0.1)]),
    "center_push": (dict(FULL, hcav=(1330, 230, 170, 90, 1), rcav=(330, 40, 120, 70, 0), acav=(1700, 60, 150, 70, 0), ncav=(1700, 180, 190, 90, 0)),
                    dict(PUSH, hcav=(1250, 130, 170, 90, 1)), [([(960, 300), (960, 430)], 0.0, 0.7, ROME_C)], [("The crescent is pushed flat, then hollow", 0.3)]),
    "center_sag": (dict(PUSH, hcav=(1250, 130, 170, 90, 1)), SAG, [([(960, 420), (960, 530)], 0.0, 0.6, ROME_C)], [("The Romans crowd into the hollow", 0.25)]),
    "center_sag_hold": (SAG, SAG, [], [("The crescent bends but does not break", 0.2)]),
    "africans_turn": (SAG, dict(SAG, afl=(700, 600, 120, 230, 1), afr=(1220, 600, 120, 230, 1)),
                      [([(610, 700), (690, 580)], 0.1, 0.5, CARTH_C), ([(1310, 700), (1230, 580)], 0.1, 0.5, CARTH_C)], [("The Africans turn inwards", 0.2)]),
    "rear_charge": (dict(SAG, afl=(700, 600, 120, 230, 1), afr=(1220, 600, 120, 230, 1)), TRAP, [([(1250, 130), (1100, 220), (960, 290)], 0.1, 0.6, CARTH_C)],
                    [("Hasdrubal strikes the Roman rear", 0.2)]),
    "encircled": (TRAP, RING, [], [("Surrounded", 0.2)]),
}

LABELS = {"rinf": "ROMANS", "rcav": "Roman cav.", "acav": "Allied cav.", "hcav": "Hasdrubal", "ncav": "Numidians", "afl": "Africans", "afr": "Africans"}



COLORS = {"afl": (34, 40, 64), "afr": (34, 40, 64), "hcav": (40, 62, 140), "ncav": (70, 100, 170), "rcav": (150, 40, 36), "acav": (170, 70, 60), "rinf": ROME_C}
BIG = "rinf"  # the block drawn with a grid of maniples
BATTLE = dict(phases=PHASES, labels=LABELS, colors=COLORS, big=BIG, crescent=True, river="Aufidus")
