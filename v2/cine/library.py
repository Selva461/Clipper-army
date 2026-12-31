"""The battle library: a whole new battle from one short text file, `battles/<name>.txt`. No code, no AI calls.

The file names the two armies, the main characters and the blocks of men, says in a few words how they move, and tells the
story. Looks, formations, camera, arrows, labels, maps, Shorts and the checks all come from here and from the engine.
README.md ("A new battle") explains the format; `battles/marathon.txt` is an example.
"""
import re
import types
from pathlib import Path

import casting
import voice

BATTLES = Path(__file__).resolve().parent / "battles"
STAGES = Path(__file__).resolve().parent / "web" / "stage"
SOUNDS = ("fight", "feet", "hooves", "hammer", "crack", "horn", "whoosh", "knock", "horde", "rocks", "crunch", "blow", "laugh", "water", "fire", "elephants")          # what a planned scene can ask for, by sentence
MOMENTS = ("crunch", "blow", "laugh")          # over at once, so they may say when: `blow 2.9` is heard when nine tenths of the third sentence are spoken
CREAM, GOLD, IRON = "#f0e2ba", "#ffd05a", "#d8dde2"
TEAM = {"red": "#e02b24", "blue": "#2f6fe8", "green": "#1c9a52", "purple": "#9a35d6", "orange": "#e8791c", "teal": "#159a9a"}
SIDE_COLOR = {"red": "rome", "blue": "carthage", "purple": "macedon", "green": "persia", "orange": "gold", "teal": "persia"}       # colour words a map line may use
FIELD_X = {"far-left": 230, "left": 480, "mid-left": 720, "middle": 960, "mid-right": 1200, "right": 1440, "far-right": 1690}


def shade(color, k):
    """k below 1 darkens, above 1 lightens."""
    v = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(c * k) if k <= 1 else round(c + (255 - c) * (k - 1)) for c in v)


def _shield(shape):
    return lambda c: casting.sh(shape, c, CREAM)


# Kinds of soldier. Every one of them takes the colour of the army he is in, so one kind serves any battle.
SOLDIERS = {
    "hoplite": dict(armor="linen", armorColor="#e4dcc6", helmet="thracian", plume="team", shield=_shield("round"), weapon="spear", greaves=casting.BRONZE),
    "legionary": dict(armor="mail", helmet="monte", plume="#7d1613", shield=_shield("oval")),
    "spearman": dict(helmet="conic", helmetColor=casting.STEEL, shield=_shield("oval"), weapon="spear", sleeves=True, legs="trousers", legColor="#6a5a44", beard="#1c120c"),
    "guard": dict(armor="scale", armorColor="#e0b050", helmet="conic", helmetColor="#e0b050", shield=_shield("round"), weapon="spear", sleeves=True, legs="trousers", legColor="#8a5a2c", beard="#17100a"),
    "swordsman": dict(helmet="conic", helmetColor=casting.STEEL, shield=_shield("round"), legs="trousers", legColor="#4b4a3c", beard="#a8692e", hair="#a8692e", sleeves=True),
    "pikeman": dict(armor="linen", armorColor="#ded3b4", helmet="thracian", shield=_shield("small"), weapon="sarissa", greaves=casting.BRONZE),
    "light": dict(shield=_shield("small"), weapon="javelin", hair="#3a2114"),
    "rider": dict(armor="linen", armorColor="#efe6d2", helmet="thracian", weapon="spear", mount="horse", coat="#7a5232"),
    "light_rider": dict(shield=_shield("small"), weapon="javelin", hair="#17100c", mount="horse", coat="#a88a66"),
    "chariot": dict(weapon="spear", mount="chariot", coat="#5a3a26"),
    "elephant": dict(weapon="javelin", mount="elephant", clothTrim="#e9c050"),
    "tribesman": dict(shield=_shield("round"), weapon="spear", legs="trousers", legColor="#5b4a34", beard="#7a4a22", hair="#c08a4a"),
    "noble": dict(armor="mail", helmet="monte", helmetColor=casting.STEEL, shield=_shield("oval"), legs="trousers", legColor="#5b4a34", beard="#a8692e", sleeves=True),
    "noble_rider": dict(armor="mail", helmet="monte", helmetColor=casting.STEEL, weapon="spear", legs="trousers", legColor="#5b4a34", beard="#a8692e", mount="horse", coat="#8a6a48"),
    "archer": dict(helmet="kettle", helmetColor="#8d9094", weapon="bow", legs="trousers", legColor="#4a4238", sleeves=True, hair="#4a2f1c"),
    "footman": dict(armor="mail", armorColor="#8f9296", helmet="kettle", helmetColor=casting.STEEL, shield=_shield("heater"), weapon="spear", legs="trousers", legColor="#4a4238", sleeves=True),
    "knight": dict(armor="scale", armorColor="#b9bec4", helmet="visor", helmetColor="#c4c9cf", plume="team", weapon="sword", legs="trousers", legColor="#9aa0a6", sleeves=True, greaves="#b9bec4"),
    "horse_knight": dict(armor="mail", armorColor="#a4a9ae", helmet="visor", helmetColor="#c4c9cf", plume="team", shield=_shield("heater"), weapon="spear", legs="trousers", legColor="#9aa0a6", sleeves=True, mount="horse", coat="#5a4634"),
    "turban": dict(armor="scale", armorColor="#a8874e", helmet="turban", helmetColor="#f2e8d0", shield=_shield("round"), weapon="spear", legs="trousers", legColor="#8a7350", beard="#17100a", sleeves=True),
    "horse_archer": dict(helmet="turban", helmetColor="#f2e8d0", weapon="bow", legs="trousers", legColor="#8a7350", beard="#17100a", sleeves=True, mount="horse", coat="#a88458"),
    "cataphract": dict(armor="scale", armorColor="#c9ced4", helmet="visor", helmetColor="#d4d9de", weapon="spear", legs="trousers", legColor="#9aa0a6", sleeves=True, mount="horse", coat="#6a5a4c", barding="#c9ced4"),
    "camel": dict(mount="horse", coat="#c79a5e", camel=True, oneCoat=True),
    "steppe_rider": dict(armor="scale", armorColor="#6b4a30", helmet="conic", helmetColor="#8d9094", fur="#6a4526", weapon="bow", legs="trousers", legColor="#4a3a2c", beard="#17100a", sleeves=True, mount="horse", coat="#8a5f3a"),
}
# What can stand on the field, and how its place is written: across, then down (0 is the far edge, 1080 the near one).
PROPS = {"forest": r"(\d+-\d+ \d+-\d+)", "wall": r"(\d+-\d+ \d+)", "stakes": r"(\d+-\d+ \d+) (?P<face>north|south)", "wagons": r"(\d+-\d+ \d+-\d+)", "tent": r"(\d+ \d+)(?: (?P<color>#\w{6}))?", "fire": r"(\d+-\d+ \d+)", "stream": r"(\d+-\d+)", "loaves": r"(\d+-\d+ \d+-\d+)"}
MOODS = ("dawn", "day", "haze", "dusk", "storm", "mist", "night", "thunder")


# The eight scenes any battle can use (web/stage/scenes.js): from where they can be seen, and what is heard unless the file says otherwise.
SCENES = {"march": {"low": ("feet", .8), "side": ("feet", .8), "above": ("feet", .5), "blocked": ("feet", .6), "shut": ("horde", .8), "yoke": ("horde", .4), "home": ("feet", .8), "guide": ("hush", 1.0), "elephants": ("elephants", .6)}, "clash": {"run": ("horde", .8), "close": ("fight", 1.0), "above": ("fight", .7), "falls": ("fight", 1.0), "deep": ("feet", .5), "thin": ("feet", .6), "hammer": ("horde", 1.0)}, "flank": {"above": ("hooves", .8), "low": ("hooves", 1.0)},
          "siege": {"above": ("horde", .5), "build": ("hammer", 1.0), "wall": ("fight", .8), "breaks": ("crack", 1.0)}, "ambush": {"quiet": ("feet", .4), "rush": ("horde", 1.0)}, "flight": {"faces": ("feet", 1.0), "panic": ("feet", .9), "above": ("feet", .6)},
          "camp": {"fires": ("hammer", .25), "above": ("hammer", .25)}, "speech": {"leader": ("hush", 1.0), "pair": ("hush", 1.0), "laugh": ("laugh", 1.0), "men": ("horde", .5), "spy": ("horde", .5)},
          "river": {"cross": ("water", 1.0), "above": ("water", .8), "trapped": ("water", .6)}, "city": {"wall": ("hooves", .8), "bank": ("hammer", .7), "burst": ("water", 1.0), "envoy": ("hush", 1.0), "water": ("water", .8), "flood": ("water", 1.0)},
          "wagons": {"ring": ("feet", .4), "low": ("feet", .5), "fire": ("fire", 1.0)}, "pikes": {"front": ("fight", .6), "side": ("fight", .7), "gaps": ("horde", .8)},
          "charge": {"low": ("hooves", 1.0), "elephants": ("elephants", 1.0), "side": ("hooves", .9), "wait": ("elephants", .5), "lines": ("elephants", .4)}, "hill": {"wait": ("hush", 1.0), "down": ("feet", 1.0)}, "signal": {"horns": ("horn", 1.0)},
          "bread": {"eat": ("fire", .4), "hungry": ("hush", 1.0), "roots": ("hammer", .4), "throw": ("horde", .5), "look": ("hush", 1.0), "hide": ("hush", 1.0)},
          "well": {"salt": ("water", .8), "bad": ("horde", .3), "dig": ("hammer", .8), "found": ("water", .8)}}
LANDS = ("plain", "valley", "hill", "river", "coast")


def _scene(rest, line, heroes=()):
    """`march.low, clash.run them storm 2 | sound 0-1 .8`: one picture after another, each from its sentence on: whose picture it is (ours if not said), the light, and the sentence, if it is not simply the next one."""
    views, sounds = (_parts(rest, 1, line) + [""])[:2]
    seen = []
    for i, part in enumerate(views.split(",")):
        name, *words = part.split()
        kind, _, view = name.partition(".")
        if view not in SCENES.get(kind, {}):
            raise Mistake(f"scenes are {', '.join(f'{k}.{v}' for k, vs in SCENES.items() for v in vs)}: {part.strip()!r}")
        for w in words:
            if w != "them" and w not in MOODS and w not in heroes and not re.fullmatch(r"\d+(\.\d+)?", w):
                raise Mistake(f"after a scene comes 'them' or a main character's name, the light ({', '.join(MOODS)}) or the number of its sentence: {part.strip()!r}")
        seen.append((float(next((w for w in words if w[0].isdigit()), i)), kind, view))
    if [s for s, *_ in seen] != sorted({s for s, *_ in seen}) or seen[0][0] != 0:
        raise Mistake(f"the first picture starts with sentence 0, and each later one after the one before it: {line!r}")
    heard = _sounds(sounds) if sounds else [[*SCENES[k][v][:1], int(s), int(max(s, (seen[i + 1][0] - .01) if i + 1 < len(seen) else s)), SCENES[k][v][1]] for i, (s, k, v) in enumerate(seen)]
    return ("board", "scenes", re.sub(r"\s+", " ", views.strip()), heard)


def _board(battle, rest, line):
    """`name | sound 0-1 .8; sound 2`: a scene of the planned set in web/stage/<battle>.js, and what is heard from which sentence to which."""
    name, sounds = (_parts(rest, 1, line) + [""])[:2]
    script = STAGES / f"{battle}.js"
    if not script.exists() or not re.search(rf"^  {re.escape(name)}: \[$", script.read_text(encoding="utf-8"), re.M):
        raise Mistake(f"web/stage/{battle}.js has no scene called {name!r}: {line!r}")
    return ("board", battle, name, _sounds(sounds))


def _sounds(sounds):
    heard = []
    for part in filter(None, (s.strip() for s in sounds.split(";"))):
        m = re.fullmatch(r"(\w+) (\d+)(\.\d+)?(?:-(\d+))?(?: (\d*\.\d+|1))?", part)
        if not m or m[1] not in (*SOUNDS, "hush"):          # a hush takes sound away
            raise Mistake(f"a sound is one of {', '.join(SOUNDS)}, hush, then its sentences and how strong (0 to 1), like `fight 0-1 .8`: {part!r}")
        if m[3] and (m[1] not in MOMENTS or m[4]):
            raise Mistake(f"only {' and '.join(MOMENTS)} can be heard in the middle of a sentence: {part!r}")
        heard.append([m[1], float(m[2] + m[3]) if m[3] else int(m[2]), int(m[4] or m[2]), float(m[5] or 1)])
    return heard


def dress(kind, color, skin=None):
    parts = dict(SOLDIERS[kind])
    if skin:                                                    # `north: Name | colour | skin=#8a5a3c`: the whole army's skin (25 Dec)
        parts["skin"] = skin
    if "shield" in parts:
        parts["shield"] = parts["shield"](color)
    if parts.get("plume") == "team":
        parts["plume"] = shade(color, .7)
    if parts.get("mount"):
        parts["cloth"] = shade(color, .75)
    return casting.look(color, flag=None if parts.get("mount") else color, **parts)


def hero_look(color, words):
    """A main character: gold plate armour, a cape and a horse, changed by whatever `key=value` words the file gives."""
    d = dict(star=True, armor="plate", armorColor=GOLD, badge=color, cape=color, capeTrim=GOLD, greaves=GOLD, mount="horse", coat="#5a3820", cloth=color, oneCoat=True)
    for w in words.split():
        k, _, v = w.partition("=")
        d[k] = {"yes": True, "no": None}.get(v, v)
    return casting.look(d.pop("tunic", color), **d)


class Mistake(ValueError):
    pass


def _parts(text, n, line):
    p = [x.strip() for x in text.split("|")]
    if len(p) < n:
        raise Mistake(f"needs {n} parts between '|': {line!r}")
    return p


def _size(word):
    m = re.fullmatch(r"(\d+)x(\d+)", word)
    return (int(m[1]), int(m[2])) if m else None


def _place(words, north, line):
    """`middle row 2 700x56` -> x, y, w, h. Row 1 is the one nearest the enemy."""
    x, row, size = 960, 1, (420, 60)
    ws = words.split()
    for i, w in enumerate(ws):
        if w in FIELD_X:
            x = FIELD_X[w]
        elif w == "row":
            row = int(ws[i + 1])
        elif _size(w):
            size = _size(w)
        elif not (w.isdigit() and i and ws[i - 1] == "row"):
            raise Mistake(f"unknown place {w!r} in {line!r}")
    return (x, (360 - 95 * (row - 1)) if north else (700 + 95 * (row - 1)), *size, 1)


def _move(state, start, key, words, north, line):
    """One order, such as `front meets c1` or `riders behind c3`. Returns the block after it, and whether it runs away."""
    if key not in state:
        raise Mistake(f"no unit called {key!r} in {line!r}")
    x, y, w, h, a = state[key]
    ws, ahead, flees = words.split(), 1 if key in north else -1, False
    verb = ws.pop(0) if ws else ""
    arg = ws[0] if ws else ""
    if verb in ("meets", "behind", "left-of", "right-of") and arg not in state:
        raise Mistake(f"{verb} whom? {line!r}")
    if verb == "enters":
        a = 1
    elif verb == "meets":                                       # stand face to face, close enough to fight
        t = state[arg]
        y = t[1] - ahead * ((t[3] + h) / 2 + 22)
    elif verb == "behind":                                      # ride round to the enemy's back
        t = state[arg]
        x, y = t[0] + (x - t[0]) * .5, t[1] + ahead * ((t[3] + h) / 2 + 24)
        w = min(w * 1.4, max(w, t[2] * .4))
    elif verb in ("left-of", "right-of"):                       # close in on the end of a line
        t = state[arg]
        x, y = t[0] + (-1 if verb == "left-of" else 1) * ((t[2] + w) / 2 + 20), t[1]
    elif verb in ("forward", "back"):
        y += (ahead if verb == "forward" else -ahead) * int(arg)
    elif verb in ("left", "right"):
        x += (-1 if verb == "left" else 1) * int(arg)
    elif verb == "home":
        x, y, w, h, _ = start[key]
    elif verb == "flees":
        y, a, flees = y - ahead * 330, 0, True
    elif verb == "gone":
        a = 0
    elif verb == "falls":                                       # `falls 40` leaves 40 of every 100 standing
        a = int(arg) / 100
    elif verb != "becomes":
        raise Mistake(f"unknown order {verb!r} in {line!r}")
    size = next((s for s in map(_size, ws) if s), None)         # any order may end with a new size
    w, h = size or (w, h)
    return (round(x), round(min(1050, max(30, y))), round(w), round(h), a), flees


def _map_items(text, line):
    out = []
    for item in filter(None, (i.strip() for i in text.split(";"))):
        kind, _, rest = item.partition(" ")
        if kind == "title":
            out.append(("title", *_parts(rest, 2, line)))
        elif kind == "route":
            m = re.fullmatch(r"(.+) (\w+)", rest)
            stops = [tuple(map(float, s.split(","))) if re.match(r"-?[\d.]+,", s) else s for s in (x.strip() for x in m[1].split(">"))]
            out.append(("route", stops, SIDE_COLOR.get(m[2], m[2])))
        elif kind in ("mark", "swords", "pulse"):
            p = [x.strip() for x in rest.split("|")]
            out.append((kind, p[0], *(p[1:2] or ([] if kind == "pulse" else [p[0]])), *([SIDE_COLOR.get(p[2], p[2])] if len(p) > 2 else [])))
        else:
            raise Mistake(f"unknown map item {kind!r} in {line!r}")
    return out


def build(name, text):
    """Text file -> (episode, cast, shorts, thumbnail moment)."""
    head, units, heroes, looks, phases, places, labels, alias, teams, props = {}, {}, {}, {}, {}, {}, {}, {}, {}, {}
    start, state, north, scenes, segments, chapters = {}, None, set(), {}, [], []
    color = lambda k: TEAM[teams["north" if k in north else "south"][1]]
    skins = {}
    skin = lambda k: skins.get("north" if k in north else "south")
    last = None
    lines, story = text.splitlines(), next((i for i, l in enumerate(text.splitlines()) if l.startswith("# ")), None)
    if story is None:
        raise Mistake("no story: start it with a '# ' line")
    for line in lines[:story]:
        if not line.strip() or line.startswith("//"):
            continue
        key, sep, rest = line.partition(":")
        key, rest = key.strip(), rest.strip()
        if not sep:
            raise Mistake(f"no ':' in {line!r}")
        if key in ("north", "south"):
            n, c, *more = _parts(rest, 2, line)
            if c not in TEAM:
                raise Mistake(f"team colours are {', '.join(TEAM)}: {line!r}")
            if more and not re.fullmatch(r"skin=#[0-9a-fA-F]{6}", more[0]):
                raise Mistake(f"after the colour, only skin=#rrggbb may follow (the army's skin): {line!r}")
            teams[key] = (n, c)
            skins[key] = more[0][5:] if more else None
        elif key == "unit":
            k, side, kind, label, place, *say = _parts(rest, 5, line)
            if kind not in SOLDIERS:
                raise Mistake(f"soldiers are {', '.join(SOLDIERS)}: {line!r}")
            if side == "north":
                north.add(k)
            start[k] = _place(place, side == "north", line)
            units[k], looks[f"{name}_{k}"], labels[k] = f"{name}_{k}", dress(kind, color(k), skin(k)), label or None
            alias.update({w.strip().lower(): k for w in (say[0].split(",") if say else []) + [label] if w.strip()})
        elif key == "hero":
            who, leads, line_, words, *extra = _parts(rest, 4, line)
            if leads not in units:
                raise Mistake(f"{who} leads nobody: {line!r}")
            k = who.lower().replace(" ", "_")
            heroes[f"_{k}"] = dict(name=who, look=k, leads=leads, line=line_)
            if extra and extra != ["on foot"]:
                raise Mistake(f"after the look, only 'on foot' may follow: {line!r}")
            if extra:
                heroes[f"_{k}"]["afoot"] = color(leads)
            if words.strip() == "same":                         # somebody the older films already show
                if not casting.LOOKS.get(k, {}).get("star"):
                    raise Mistake(f"nobody called {who} has a look yet: {line!r}")
                looks[k] = casting.LOOKS[k]
            else:
                looks[k] = hero_look(color(leads), words)
            alias[re.escape(who.lower()) + "(?!')"] = f"_{k}"
        elif key == "place":
            n, lon, lat = _parts(rest.replace(",", "|"), 3, line)
            places[n] = (float(lon), float(lat))
        elif key == "ridge":                                    # `ridge: 400 660 8`: the far army stands on a hill; it begins and ends there, and is 8 m high
            top, foot, rise = (float(v) for v in rest.split())
            if not 0 <= top < foot <= 1080 or not 0 < rise <= 15:
                raise Mistake(f"a ridge is top edge, foot and height in metres (up to 15): {line!r}")
            head["ridge"] = [top, foot, rise]
        elif key == "lake":                                     # `lake: 880`: everything south of that line is water
            if not rest.isdigit() or not 780 <= int(rest) <= 1080:
                raise Mistake(f"a lake is the line where the water begins, 780 to 1080: {line!r}")
            head["lake"] = int(rest)
        elif key in PROPS:                                      # `forest: 60-560 90-300`, `wall: 200-1700 470 in siege, attack`
            where, _, moments = rest.partition(" in ")
            m = re.fullmatch(PROPS[key], where.strip())
            if not m:
                raise Mistake(f"a {key} needs its place, as in the README: {line!r}")
            props.setdefault(key, []).append(dict(at=[int(v) for v in re.findall(r"\b\d+\b", m[1])], **{k: v for k, v in m.groupdict().items() if v},
                                                  phases=[p.strip() for p in moments.split(",")] if moments else None))
        elif key.startswith("phase "):
            _, p, *hints = key.split()
            state = dict(state or start)
            if "from" in hints:                                 # `phase rerun day from ring`: starts where that phase ended
                src = hints[hints.index("from") + 1]
                if src not in phases:
                    raise Mistake(f"no phase {src!r} above {line!r}")
                state = dict(phases[src][1])
            a, b, routs, waits, down = dict(state), dict(state), {}, {}, []
            earlier = scenes.get(hints[hints.index("from") + 1] if "from" in hints else last, {})
            lost, takes = set(earlier.get("lost", ())), {k: [w, ""] for k, (w, _) in earlier.get("takes", {}).items()}
            for order in filter(None, (o.strip() for o in rest.split(";"))):
                who, _, words = order.partition(" ")
                words, _, cue = words.partition(" on ")             # `hu back 200 on runs`: not before the voice says that word, and then at full speed; `on almost|runs` takes the word that comes first
                if words.startswith("takes "):                      # `al takes axe on drop`: from that word on, and in the phases after this one
                    if who not in units or words[6:] != "axe":
                        raise Mistake(f"a unit of soldiers can take an axe: {line!r}")
                    takes[who] = ["axe", cue.strip()]
                    continue
                if words == "falls" and f"_{who}" in heroes:        # `theodoric falls`: a main character is thrown down, and is not there afterwards
                    down.append(f"_{who}")
                    continue
                for k in who.split("+"):
                    if words.split()[:1] == ["enters"]:
                        a[k] = (*a[k][:4], 0)
                    elif words.split()[:1] == ["gone"]:                         # not there at all, so nobody falls or runs
                        a[k] = b[k] = (*b[k][:4], 0)
                        continue
                    b[k], flees = _move(b, start, k, words, north, line)
                    if cue:
                        waits[k] = cue.strip()
                    if flees:
                        routs[k] = "rout"
            arrows = [([a[k][:2], b[k][:2]], .05, .65, tuple(int(color(k)[i:i + 2], 16) for i in (1, 3, 5))) for k in a if a[k][4] and b[k][4] and abs(a[k][0] - b[k][0]) + abs(a[k][1] - b[k][1]) > 150]
            phases[p], state = (a, b, arrows, []), b
            scenes[p] = dict(mood=next((h for h in hints if h in MOODS), "day"), **({"exit": routs} if routs else {}), **({"on": waits} if waits else {}), **({"down": down} if down else {}), **({"takes": takes} if takes else {}), **({"lost": sorted(lost | set(down))} if lost or down else {}))
            last = p
        else:
            head[key] = f"{head[key]}\n{rest}" if key in head else rest
    for need in ("title", "opening", "about", "source", "tags", "thumb", "thumb scene"):
        if need not in head:
            raise Mistake(f"missing line '{need}: ...'")
    if set(teams) != {"north", "south"} or not phases:
        raise Mistake("needs a north and a south army, and at least one phase")

    vis, words, tale, own = None, [], None, {}

    def close():
        if vis:
            if vis[0] == "map" and any(i[0] == "title" for i in vis[2]) and any("{" in w for w in words):
                raise Mistake(f"a map has either a title or {{BIG WORDS}}, they would cover each other: {words[0]!r}")
            if tale is not None:
                tale.append((vis, " ".join(words)))
            else:
                segments.append((vis, " ".join(words)))
                chapters[-1]["scenes"].append(len(segments) - 1)
    for line in lines[story:] + ["# "]:
        s = line.strip()
        if s.startswith("#"):
            close()
            vis, words = None, []
            if s == "#":
                break
            if s.startswith("## Short:"):                       # one more Short with scenes and words of its own; the long film does not show it
                short, hook, title = _parts(s[len("## Short:"):], 3, line)
                if not short.isidentifier() or short in own:
                    raise Mistake(f"a Short of its own has a short name that nobody else has: {line!r}")
                own[short] = (hook, title, [])
                tale = own[short][2]
                continue
            if s.startswith("##"):                              # what the opening's Short tells instead: the whole battle, with its end
                if len(chapters) != 1 or not chapters[0]["ask"] or "tale" in chapters[0]:
                    raise Mistake(f"the one minute story stands once, after the opening, and the opening has a question: {line!r}")
                tale = chapters[0]["tale"] = []
                continue
            tale = None
            title, hook, short, ask = (_parts(s[1:], 1, line) + ["", "", ""])[:4]
            if ask and "?" not in ask:
                raise Mistake(f"the last part of a chapter line is the question its Short opens with: {ask!r}")
            chapters.append(dict(scenes=[], hook=hook, title=short, ask=ask))
            if len(chapters) > 1:                               # the first one is the opening and has no title card
                segments.append((("chapter", f"Chapter {len(chapters) - 1}: {title}"), ""))
        elif s.startswith("["):
            close()
            words = []
            kind, _, rest = s.strip("[]").partition(" ")
            if kind == "battle":
                vis = ("battle", rest)
            elif kind == "hero":
                k, p = rest.split()
                vis = ("hero", k, k.replace("_", " ").upper(), heroes.get(f"_{k}", {}).get("line"), p)
            elif kind == "quote":
                k, said, source = _parts(rest, 3, line)
                vis = ("quote", said, source, k)
            elif kind == "map":
                view, _, items_ = rest.partition(":")
                vis = ("map", tuple(float(v) for v in view.split()), _map_items(items_, line))
            elif kind == "board":
                vis = _board(name, rest, line)
            elif kind == "scene":
                vis = _scene(rest, line, [k[1:] for k in heroes])
            else:
                raise Mistake(f"scenes are battle, scene, board, hero, quote and map: {line!r}")
            if kind in ("hero", "quote") and f"_{k}" not in heroes:
                raise Mistake(f"no hero called {k!r}: {line!r}")
            if kind in ("battle", "hero") and vis[-1] not in phases:
                raise Mistake(f"no phase called {vis[-1]!r}: {line!r}")
        elif s and not s.startswith("//"):
            words.append(s)
    order = list(phases)
    cast = dict(ground=head.get("ground", "dry"), hills=float(head.get("hills", .8)), seed=sum(map(ord, name)) % 97, teams=[(teams[s][0], TEAM[teams[s][1]]) for s in ("north", "south")],
                units=units, north=north, characters=heroes, labels=labels, alias=alias, scenes=scenes, order=order, quote=order[0])
    for thing in (t for things in props.values() for t in things):
        if set(thing["phases"] or []) - set(phases):
            raise Mistake(f"no phase called {', '.join(set(thing['phases']) - set(phases))}: something stands there")
    wet = [p for p in order if scenes[p]["mood"] in ("storm", "thunder")]
    if wet:
        props["rain"] = wet
    cast.update({k: head[k] for k in ("ridge", "lake") if k in head})
    us, them, land = (_parts(head.get("set", " | | plain"), 3, "set: " + head.get("set", "")))[:3]      # `set: ra ca | sa | valley`: who fights in the eight scenes, ours first, and where
    sets = dict(us=us.split() or [k for k in units if k not in north], them=them.split() or [k for k in units if k in north], land=land)
    if any(v[:2] == ("board", "scenes") for v, _ in [*segments, *(chapters[0].get("tale") or []), *(s for *_, story_ in own.values() for s in story_)]):
        cast["set"] = sets                                      # only films with such scenes know about it, so no other film is drawn again
    if land not in LANDS or not set(sets["us"]) <= set(units) - north or not set(sets["them"]) <= north:
        raise Mistake(f"set: units of the south | units of the north | {', '.join(LANDS)}: {head.get('set')!r}")
    if props or any(looks[n].get("weapon") == "bow" for n in units.values()):
        cast["props"] = props
    whole = chapters[0].get("tale")
    if whole == []:
        raise Mistake("the one minute story after the opening has no scenes")
    seen = {(k, p) for k in ("wall", "stakes") for thing in props.get(k, []) for p in thing["phases"] or order}
    for vis_, text_ in [*segments, *(whole or []), *(s for *_, story_ in own.values() for s in story_)]:
        if "{*" in text_ and (vis_[0] != "battle" or not any((k, vis_[1]) in seen for k in ("wall", "stakes"))):
            raise Mistake(f"{{*WORDS}} show a wall or stakes from near, and none stand in {vis_[-1]!r}: {text_[:60]!r}")
    for p in order:
        told = " ".join(t for v, t in [*segments, *(whole or []), *(s for *_, story_ in own.values() for s in story_)] if v == ("battle", p))
        for cue in (w for words in [*scenes[p].get("on", {}).values(), *(c for _, c in scenes[p].get("takes", {}).values() if c)] for w in words.split("|")):
            if not re.search(rf"\b{re.escape(cue)}\b", told, re.I):
                raise Mistake(f"phase {p!r} waits for the word {cue!r}, and nobody says it there")
    empty = [n for n, (*_, story_) in own.items() if not story_]
    if empty:
        raise Mistake(f"a Short without scenes: {', '.join(empty)}")
    cut = {f"part{i}": c for i, c in enumerate(chapters) if c["title"] and "tale" not in c}
    shorts = [(n, c["scenes"], c["hook"], c["title"]) for n, c in cut.items()]
    moment, sec = head["thumb scene"].split()
    brief = None
    if "brief" in head:                                         # `brief: Title | 0 3 7 8`: the scenes of the 3 to 5 minute version
        title, picks = _parts(head["brief"], 2, "brief: " + head["brief"])
        brief = (title, [int(n) for n in picks.split()])
        if any(n >= len(segments) or segments[n][0][0] == "chapter" for n in brief[1]):
            raise Mistake(f"brief: names a scene that is not there or is a title card: {picks}")
    ep = types.SimpleNamespace(TITLE=head["title"], COLD_OPEN=head["opening"], BLURB=head["about"].replace("\n", "\n\n"), SOURCES=head["source"], TAGS=head["tags"], PLACES=places, REGIONS={},
                               MAP_LABELS=[], SEGMENTS=segments, SHORTS=[], LONG=head.get("long", "yes") != "no", SPEED=float(head.get("speed", voice.USUAL)), BRIEF=brief, ASKS={f"{name}_{n}": c["ask"] for n, c in cut.items() if c["ask"]},
                               TOLD=[*([("part0", [(whole[0][0], f"{chapters[0]['ask']} {whole[0][1]}"), *whole[1:]], chapters[0]["hook"], chapters[0]["title"])] if whole else []),
                                     *((n, tale_, hook, title) for n, (hook, title, tale_) in own.items())], THUMB=dict(lines=[(t.strip(), n, c) for t, n, c in zip(head["thumb"].split("/"), (120, 120, 84), ((245, 236, 210), (245, 236, 210), (220, 50, 40)))]),
                               BATTLE=dict(phases=phases, labels=labels, colors={}, big=(), crescent=False, river=None))
    thumb = next((i for i, (v, _) in enumerate(segments) if v == ("battle", moment)), None)
    if thumb is None:
        raise Mistake(f"thumb scene {moment!r} is not a battle scene of the story")
    ep.MOVING = {f"{name}_{n.strip()}" for n in head.get("moving", "").split(",") if n.strip()}        # Shorts whose camera never stands still
    ep.POSTERS = [_poster(line, heroes, segments) for line in head.get("poster", "").splitlines()]
    return ep, cast, looks, shorts, (thumb, float(sec))


def _poster(line, heroes, segments):
    """`poster: saladin | sting | NO WATER | .6`: a face, the phase behind it, up to three words, how far into the phase (.6 if not said)."""
    k, phase, words, *at = _parts(line, 3, f"poster: {line}")
    if f"_{k}" not in heroes or not any(v[:2] == ("battle", phase) for v, _ in segments):
        raise Mistake(f"a poster needs a hero and a battle scene of this story: {line!r}")
    if len(words.split()) > 3 or words != words.upper():
        raise Mistake(f"a poster has up to three words, in capitals: {line!r}")
    return k, phase, words, float(at[0]) if at else .6


def names():
    return sorted(p.stem for p in BATTLES.glob("*.txt"))


def load(name):
    """Read a battle file and hand its cast to the engine."""
    ep, cast, looks, shorts, thumb = build(name, (BATTLES / f"{name}.txt").read_text(encoding="utf-8"))
    taken = {k for k in looks if k in casting.LOOKS and casting.LOOKS[k] != looks[k]}
    if taken:
        raise Mistake(f"already somebody else's look: {', '.join(taken)}")
    casting.LOOKS.update(looks)
    casting.HEROES = tuple(n for n, l in casting.LOOKS.items() if l.get("star"))
    casting.CAST[name], casting.SHORTS[name], casting.THUMBS[name] = cast, shorts, thumb
    if ep.POSTERS:
        casting.POSTERS[name] = ep.POSTERS
    if ep.TOLD:
        casting.TOLD[name] = ep.TOLD
    if ep.BRIEF:
        casting.BRIEFS[name] = ep.BRIEF
    return ep
