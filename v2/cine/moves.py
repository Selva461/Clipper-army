"""Turn the KayKit animations into web/moves.js: ready-made movements on our own soldiers.

    python moves.py <folder of the unpacked "KayKit Character Animations 1.1">

Source: Kay Lousberg, www.kaylousberg.com, CC0 1.0 (free to use, change and pass on). Not needed for drawing: moves.js is in the repository.
What is ours: the joints of our own bodies, feet that stand on the ground, and the timing of every blow (a slow wind-up, a fast strike, a stop when it lands).
"""
import base64, json, struct, sys
from pathlib import Path
import numpy as np

FPS = 30
UP = 2.2                                                                    # their legs are this much shorter than ours: how far the hips move
# our joints, standing upright: name, their bone, the joint it hangs on, where it turns (metres)
JOINTS = [("pelvis", "hips", None, (0, .92, 0)), ("chest", "chest", "pelvis", (0, 1.0, 0)), ("head", "head", "chest", (0, 1.52, 0)),
          ("upper_l", "upperarm.l", "chest", (.22, 1.4, 0)), ("fore_l", "lowerarm.l", "upper_l", (.265, 1.13, .045)),
          ("upper_r", "upperarm.r", "chest", (-.22, 1.4, 0)), ("fore_r", "lowerarm.r", "upper_r", (-.265, 1.13, .045)), ("hand_r", "hand.r", "fore_r", (-.265, 1.09, .3)),
          ("thigh_l", "upperleg.l", "pelvis", (.1, .92, 0)), ("shin_l", "lowerleg.l", "thigh_l", (.1, .5, 0)), ("foot_l", "foot.l", "shin_l", (.1, .09, 0)),
          ("thigh_r", "upperleg.r", "pelvis", (-.1, .92, 0)), ("shin_r", "lowerleg.r", "thigh_r", (-.1, .5, 0)), ("foot_r", "foot.r", "shin_r", (-.1, .09, 0))]
# our arms hang down with the forearm forward, theirs are stretched out sideways: columns say where our x, y and z point there
STRETCH = {"upper_r": [(0, -1, 0), (1, 0, 0), (0, 0, 1)], "upper_l": [(0, 1, 0), (-1, 0, 0), (0, 0, 1)],
           "fore_r": [(0, -1, 0), (0, 0, 1), (-1, 0, 0)], "fore_l": [(0, 1, 0), (0, 0, 1), (1, 0, 0)]}
STRETCH["hand_r"] = STRETCH["fore_r"]
# name: file, clip, kind. loop: a circle; step: a circle that begins on the left foot; blow: our timing, the strike lands in the middle; knock: the same for work, one knock out of the two in the clip; once: from beginning to end
CLIPS = {"idle": ("General", "Idle_A", "loop"), "walk": ("MovementBasic", "Walking_A", "step"), "walk_b": ("MovementBasic", "Walking_B", "step"), "run": ("MovementBasic", "Running_A", "step"), "run_b": ("MovementBasic", "Running_B", "step"), "ready": ("CombatMelee", "Melee_Blocking", "loop"),
         "chop": ("CombatMelee", "Melee_1H_Attack_Chop", "blow"), "slice": ("CombatMelee", "Melee_1H_Attack_Slice_Diagonal", "blow"), "sweep": ("CombatMelee", "Melee_1H_Attack_Slice_Horizontal", "blow"),
         "stab": ("CombatMelee", "Melee_1H_Attack_Stab", "blow"), "heave": ("CombatMelee", "Melee_2H_Attack_Chop", "blow"), "blocked": ("CombatMelee", "Melee_Block_Hit", "once"), "hit": ("General", "Hit_A", "once"),
         "fall": ("General", "Death_A", "once"), "fall_b": ("General", "Death_B", "once"), "knock": ("Tools", "Pickaxing", "knock"), "cheer": ("Simulation", "Cheering", "loop")}

STEP = {"wal": 1.5, "run": 3.9}                                             # metres in a whole double step


def mul(a, b):
    x, y, z, w = np.moveaxis(a, -1, 0); X, Y, Z, W = np.moveaxis(b, -1, 0)
    return np.stack([w*X + x*W + y*Z - z*Y, w*Y - x*Z + y*W + z*X, w*Z + x*Y - y*X + z*W, w*W - x*X - y*Y - z*Z], -1)


def inv(q):
    return q * np.array([-1, -1, -1, 1])


def turn(q, v):
    v = np.broadcast_to(np.asarray(v, float), q.shape[:-1] + (3,)); t = 2 * np.cross(q[..., :3], v)
    return v + q[..., 3:] * t + np.cross(q[..., :3], t)


def quat(columns):
    """A turn given by where x, y and z point, as x y z w."""
    m = np.array(columns, float).T; k = np.array([[m[0, 0]-m[1, 1]-m[2, 2], 0, 0, 0], [m[0, 1]+m[1, 0], m[1, 1]-m[0, 0]-m[2, 2], 0, 0], [m[0, 2]+m[2, 0], m[1, 2]+m[2, 1], m[2, 2]-m[0, 0]-m[1, 1], 0], [m[2, 1]-m[1, 2], m[0, 2]-m[2, 0], m[1, 0]-m[0, 1], m[0, 0]+m[1, 1]+m[2, 2]]]) / 3
    return np.linalg.eigh(k)[1][:, -1]


class Glb:
    def __init__(self, path):
        d = Path(path).read_bytes(); n = struct.unpack("<I", d[12:16])[0]
        self.g, self.bin = json.loads(d[20:20 + n]), d[28 + n:]
        self.nodes = self.g["nodes"]; self.parent = {c: i for i, x in enumerate(self.nodes) for c in x.get("children", [])}
        self.name = {x["name"]: i for i, x in enumerate(self.nodes)}

    def read(self, i):
        a = self.g["accessors"][i]; v = self.g["bufferViews"][a["bufferView"]]; size = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        if a["componentType"] != 5126 or v.get("byteStride"): raise SystemExit("unexpected kind of number in the file")
        return np.frombuffer(self.bin, "<f4", a["count"] * size, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, size).astype(float)

    def sample(self, clip):
        """World turn of every bone and place of the hips, at FPS."""
        a = next(x for x in self.g["animations"] if x["name"] == clip); tracks, end = {}, 0
        for c in a["channels"]:
            s = a["samplers"][c["sampler"]]; t = self.read(s["input"])[:, 0]; end = max(end, t[-1])
            if s.get("interpolation", "LINEAR") == "CUBICSPLINE": raise SystemExit("unexpected curves in the file")
            tracks[c["target"]["node"], c["target"]["path"]] = t, self.read(s["output"])
        n = max(1, round(end * FPS)) + 1; T = np.linspace(0, end, n)
        def track(i, path, still):
            if (i, path) not in tracks: return np.repeat(np.array([still], float), n, 0)
            t, v = tracks[i, path]
            if path == "rotation":
                v = v.copy()
                for k in range(1, len(v)): v[k] *= -1 if v[k] @ v[k - 1] < 0 else 1
            out = np.stack([np.interp(T, t, v[:, k]) for k in range(v.shape[1])], -1)
            return out / np.linalg.norm(out, axis=-1, keepdims=True) if path == "rotation" else out
        world = {}
        def solve(i):
            if i in world: return world[i]
            q, p = track(i, "rotation", self.nodes[i].get("rotation") or (0, 0, 0, 1)), track(i, "translation", self.nodes[i].get("translation") or (0, 0, 0))
            if i in self.parent: Q, P = solve(self.parent[i]); q, p = mul(Q, q), P + turn(Q, p)
            world[i] = q, p; return world[i]
        return {b: solve(i) for b, i in self.name.items() if not b.startswith("Mannequin")}


def ours(world, rest):
    """The same movement on our joints: a turn (x y z w) and a place for each, so that a point p of the standing body goes to turn(q, p - joint) + place."""
    q, at = {}, {}
    for name, bone, parent, pivot in JOINTS:
        d = mul(world[bone][0], inv(rest[bone][0][:1])); q[name] = mul(d, quat(STRETCH[name])[None]) if name in STRETCH else d
        if parent: at[name] = at[parent] + turn(q[parent], np.subtract(pivot, next(j[3] for j in JOINTS if j[0] == parent)))
        else: at[name] = np.array(pivot) + (world[bone][1] - rest[bone][1][:1]) * UP
    return q, at


def soles(q, at):
    """Heights and places of heel and toe of both feet: frames x feet x points x 3."""
    return np.stack([np.stack([at[f] + turn(q[f], np.subtract(p, (0, .09, 0))) for p in ((0, 0, -.07), (0, 0, .17))], 1) for f in ("foot_l", "foot_r")], 1)


def flesh(q, at):
    """Points on the skin that must not go through the ground."""
    piv = {j[0]: j[3] for j in JOINTS}
    pts = [("chest", (0, 1.3, -.17)), ("chest", (0, 1.3, .17)), ("chest", (.2, 1.4, -.08)), ("chest", (-.2, 1.4, -.08)), ("pelvis", (0, .9, -.16)), ("pelvis", (0, .9, .16)), ("head", (0, 1.8, -.2)), ("head", (0, 1.8, .2)), ("head", (0, 2.0, 0)), ("shin_l", (.1, .5, .08)), ("shin_r", (-.1, .5, .08)), ("hand_r", (-.265, 1.05, .3))]
    return np.stack([at[j] + turn(q[j], np.subtract(p, piv[j])) for j, p in pts], 1)


def align(a, b):
    """The shortest turn from direction a to direction b."""
    a, b = (v / np.linalg.norm(v, axis=-1, keepdims=True) for v in (a, b)); q = np.concatenate([np.cross(a, b), 1 + (a * b).sum(-1, keepdims=True)], -1); return q / np.linalg.norm(q, axis=-1, keepdims=True)


def plant(q, at, metres):
    """Feet that stand do not slide: while a foot is on the ground it goes back exactly as fast as the man goes forward, `metres` in a whole double step. The leg reaches for it; in the air the foot comes back to its own way."""
    n = len(q["pelvis"]) - 1; u = np.arange(n + 1) / n; ground = soles(q, at)
    for k, side in enumerate("lr"):
        y = ground[:, k, :, 1].min(1); on = np.flatnonzero(y[:-1] < y.min() + .05); gap = np.diff(np.append(on, on[0] + n)); start = on[(np.argmax(gap) + 1) % len(on)]; long = (on[np.argmax(gap)] - start) % n      # the longest time in the air says where the step begins
        thigh, shin, foot = (f"{b}_{side}" for b in ("thigh", "shin", "foot")); ankle, hip, knee = at[foot], at[thigh], at[shin]
        since = (np.arange(n + 1) - start) % n; middle = (start + long // 2) % n
        rel, low = ground[:, k, :, 2] - ankle[:, 2:], ground[:, k, :, 1].argmin(1); i = np.arange(n)                     # he rolls from the heel to the toes: the point that touches the ground stands, not the ankle
        step = np.roll(-metres / n - (rel[i + 1, low[:-1]] - rel[i, low[:-1]]), -start); way = np.concatenate([[0], np.cumsum(step)]); way = way - way[long // 2]
        want = ankle[middle, 2] + way[np.minimum(since, n)]; off = np.stack([-y, want - ankle[:, 2]], 1); a, b = off[(start + long) % n], off[start]
        back = np.clip((since - long) / (n - long), 0, 1)[:, None]; back = back * back * (3 - 2 * back); off = np.where((since <= long)[:, None], off, a * (1 - back) + b * back)
        goal = ankle + np.concatenate([off[:, :1] * 0, off], 1); d = goal - hip; far = np.linalg.norm(d, axis=1, keepdims=True); l1, l2 = np.linalg.norm(knee - hip, axis=1, keepdims=True), np.linalg.norm(ankle - knee, axis=1, keepdims=True)
        reach = np.clip(far, abs(l1 - l2) + .01, l1 + l2 - .002); d = d / far; goal = hip + d * reach; out = knee - hip; out = out - (out * d).sum(1, keepdims=True) * d + [0, 0, .02]; out /= np.linalg.norm(out, axis=1, keepdims=True)
        along = (l1 ** 2 + reach ** 2 - l2 ** 2) / (2 * reach); bend = hip + d * along + out * np.sqrt(np.maximum(l1 ** 2 - along ** 2, 0))
        q[thigh], q[shin] = mul(align(knee - hip, bend - hip), q[thigh]), mul(align(ankle - knee, goal - bend), q[shin]); at[shin], at[foot] = bend, goal


def strike(q, at):
    """The frame in which the blow lands: just after the hand moves fastest."""
    hand = at["hand_r"] + turn(q["hand_r"], (0, .6, 0)); v = np.linalg.norm(np.diff(hand, axis=0), axis=-1); return min(len(v), int(np.argmax(v)) + 2)


def retime(q, at, frames):
    n = len(next(iter(q.values()))); f = np.clip(frames, 0, n - 1); a = np.floor(f).astype(int); b = np.minimum(a + 1, n - 1); k = (f - a)[:, None]
    def mix(v):
        w = np.where((v[a] * v[b]).sum(-1, keepdims=True) < 0, -1, 1) if v.shape[1] == 4 else 1
        o = v[a] * (1 - k) + v[b] * w * k; return o / np.linalg.norm(o, axis=-1, keepdims=True) if v.shape[1] == 4 else o
    return {j: mix(v) for j, v in q.items()}, {j: mix(v) for j, v in at.items()}


def convert(folder):
    files, clips, rows = {}, {}, []
    for name, (file, clip, kind) in CLIPS.items():
        g = files.setdefault(file, Glb(folder / "Animations" / "gltf" / "Rig_Medium" / f"Rig_Medium_{file}.glb"))
        q, at = ours(g.sample(clip), g.sample("T-Pose")); info = {}
        if kind == "knock":
            half = (len(q["pelvis"]) - 1) // 2; k = strike(*({j: v[:half] for j, v in d.items()} for d in (q, at))) - half // 2; q, at = ({j: np.take(v[:half], np.arange(k, k + half + 1) % half, 0) for j, v in d.items()} for d in (q, at))
        if kind in ("blow", "knock"):                                                  # 49 frames, the strike lands in the 25th: wind up and wait, hit, stand in it for three frames, come back
            hit, n = strike(q, at) + 2 * (kind == "knock"), len(q["pelvis"]) - 1; up = max(1, hit - 5)
            q, at = retime(q, at, np.interp(np.arange(49), [0, 16, 20, 24, 27, 48], [0, up, up + .6, hit, min(hit + .5, n), n]))
        low = soles(q, at)[..., 1].min((1, 2))
        if kind == "step": lift = -low if name.startswith("walk") else -np.full_like(low, low.min())      # a run has both feet in the air now and then
        elif name.startswith("fall"):                               # in the air he stays in the air; who lies there lies on the ground, with his heels a little in the grass
            skin = flesh(q, at)[..., 1].min(1); lies = np.clip((.75 - at["pelvis"][:, 1]) / .3, 0, 1) * (np.arange(len(low)) > len(low) / 2); lift = -np.minimum(np.minimum(low, skin), 0) * (1 - lies) - np.minimum(low + .12, skin) * lies
        else: lift = -low
        for j in at: at[j] = at[j] + np.stack([lift * 0, lift, lift * 0], -1)
        if kind == "step":                                                  # it begins when the left foot is furthest ahead
            for d in (q, at):                                               # the source jumps from pose to pose here and there: round it off over three frames
                for j, v in d.items():
                    c = v[:-1].copy(); c = sum(w * np.where((np.roll(c, k, 0) * c).sum(1, keepdims=True) < 0, -1, 1) ** (c.shape[1] == 4) * np.roll(c, k, 0) for k, w in ((-2, .08), (-1, .24), (0, .36), (1, .24), (2, .08))); c = np.concatenate([c, c[:1]]); d[j] = c / np.linalg.norm(c, axis=1, keepdims=True) if c.shape[1] == 4 else c
            info["metres"] = STEP[name[:3]]; plant(q, at, info["metres"])
            k = int(np.argmax(at["foot_l"][:-1, 2])); q, at = ({j: np.concatenate([v[k:-1], v[:k + 1]]) for j, v in d.items()} for d in (q, at))
        n = len(low); clips[name] = {"first": len(rows), "frames": n, **info}
        for i in range(n): rows.append([[*q[j][i], *at[j][i], 0] for j, *_ in JOINTS])
    return clips, np.array(rows)                                            # frames x joints x (turn, place of the joint, 0)


if __name__ == "__main__":
    clips, rows = convert(Path(sys.argv[1]))
    if abs(rows).max() >= 4: raise SystemExit("a movement goes further than the table can hold")
    data = base64.b64encode(np.round(rows * 8191).astype("<i2").tobytes()).decode()
    out = Path(__file__).parent / "web" / "moves.js"
    out.write_text("// Made by moves.py: do not change by hand. Movements by Kay Lousberg (www.kaylousberg.com), CC0 1.0, fitted to our soldiers and timed by us.\n"
                   f"export const JOINTS = {json.dumps({j[0]: j[3] for j in JOINTS})};\nexport const CLIPS = {json.dumps(clips)};\nexport const DATA = '{data}';\n", encoding="utf-8")
    print(len(rows), "frames,", round(out.stat().st_size / 1024), "KB;", {k: v["metres"] for k, v in clips.items() if "metres" in v})
