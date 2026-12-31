// Eight scenes any battle can use without new code: march, clash, flank, siege, ambush, flight, camp, speech.
// A battle file asks for them sentence by sentence: `[scene march.low, march.above, clash.run]`. What happens is one story per kind (`act`), told in seconds; a view only says where the camera stands,
// so two views of the same kind show the same men at the same moment and the camera can fly from one to the other.
// `a` is the army the picture belongs to, `b` its enemy (`march.low them`: the other way round). Metres; the armies meet at z = 0; `a` stands at z < 0 and looks towards +z.
import * as THREE from 'three';
import { TAU, back, turnTo, beat, duel, clamp, lerp, smooth, hash, glide, ribbon } from './stage.js';
import { LAND, buildPlaces, resetPlaces, finishPlaces, PLACE_ACTS, PLACE_VIEWS, PLACE_ALONE, PLACE_MOMENT, PLACE_MOOD, PLACE_EXTRA } from './places.js';
import { THINGS, HIT, WIDE, box, cyl, afraid, chips, buildThings, fallDust } from './things.js';

const PI = Math.PI, KITS = [...THINGS, 'flagA', 'flagB', 'logs', 'fire', 'trunks', 'stones', 'gate', 'sheep'];
const land = S => S.job.set.land;
export const half = S => land(S) === 'valley' ? 21 : 42;      // how far the armies reach to each side
const height = S => (x, z) => { const r = Math.hypot(x, z), base = S.land(x, z) * lerp(.2, 1, smooth((r - 90) / 160)), side = Math.abs(x) + 3 * Math.sin(z * .045 + 1) + 2 * Math.sin(z * .11);
  if (land(S) === 'valley') return base + 19 * smooth((side - 25) / 42) * (1 - .8 * smooth((Math.abs(z) - 150) / 160)); if (land(S) === 'hill') return base + 15 * smooth((z - 8) / 62) * (1 - smooth((r - 150) / 120)); return LAND[land(S)]?.(x, z, base) ?? base; };
const bareFor = S => (x, z) => Math.abs(z) < 150 && Math.abs(x) < (land(S) === 'valley' ? 27 : 60);

// ------------------------------------------------------------------ who and what is there
const teams = S => { const { looks, units, set, tags, leaders, sides } = S.job; return S.team ??= [set.us, set.them].map((keys, n) => {
    const foot = keys.filter(k => !looks[units[k]].mount), horse = keys.filter(k => looks[units[k]].mount), side = sides[keys[0]], beasts = horse.filter(k => looks[units[k]].mount === 'elephant'); return { n, side, foot: foot.length ? foot : keys, horse: horse.filter(k => !beasts.includes(k)), beasts, color: tags[keys[0]], hero: Object.keys(leaders).filter(k => sides[k] === side) }; }); };
function build(S) {
  const { looks, units } = S.job; teams(S);
  buildThings(S, { roof: S.team[0].color, knob: S.team[0].color });
  for (const T of S.team) { for (const k of new Set([...T.foot, ...T.horse, ...T.beasts])) S.crowd(k, looks[units[k]], looks[units[k]].mount ? 420 : 2600); for (const k of T.hero) S.crowd(k, looks[units[k]], 2);
    const L = looks[units[T.foot[0]]]; S.crowd(`worker ${T.n}`, { ...L, mount: undefined, shield: null, weapon: 'mallet' }, 60); const me = T.hero[0], look = me && looks[units[me]]; if (look && !look.mount) S.crowd(`digger ${T.n}`, { ...look, shield: null, weapon: 'mallet' }, 1); }
  const flag = color => S.kit([[cyl(.05, .07, 6.4, 6, 3.2), '#5b3a1d'], [box(1.5, 2.1, .06, .8, 5.1, 0), color, { vary: .2 }], [box(1.1, .22, .1, .8, 5.1, 0), '#f0e2ba']], 160); S.flagA = flag(S.team[0].color); S.flagB = flag(S.team[1].color);
  S.logs = S.kit([[cyl(.09, .1, 1.3, 7).rotateZ(PI / 2), '#4a2f18'], [cyl(.09, .1, 1.3, 7).rotateX(PI / 2).translate(0, .14, 0), '#5b3a1d']], 30);
  S.fire = S.kit(flame(), 30); for (const m of S.fire.meshes) { m.material.emissive.set(m.material.color); m.material.emissiveIntensity = 1; m.castShadow = false; }
  S.trunks = S.kit([[cyl(.26, .4, 7.5, 8).rotateZ(PI / 2), '#6b4a2c', { vary: .3 }], ...[[-2.2, .5], [-.6, -.7], [1.1, .6], [2.6, -.5]].map(([x, a]) => [cyl(.05, .12, 1.7, 5, .85).rotateX(a).rotateZ(.5).translate(x, .1, 0), '#5b3a1d']), [new THREE.IcosahedronGeometry(.62, 1).scale(1.5, .8, 1).translate(-3.9, .15, 0), '#5f7340', { vary: .3 }]], 60);
  S.stones = S.kit([[new THREE.IcosahedronGeometry(.8, 0).scale(1.2, .85, 1), '#9a958a', { vary: .3 }]], 60);
  S.gate = S.kit([[cyl(.05, .06, 2, 6, 1).translate(-.85, 0, 0), '#6b4726'], [cyl(.05, .06, 2, 6, 1).translate(.85, 0, 0), '#6b4726'], [cyl(.05, .05, 2.3, 6).rotateZ(PI / 2).translate(0, 1.55, 0), '#8a5f33']], 2);
  const wool = new THREE.IcosahedronGeometry(.42, 1).scale(.85, .82, 1.2).translate(0, .72, 0), hoof = [[.17, .3], [-.17, .3], [.17, -.3], [-.17, -.3]].map(([x, z]) => [cyl(.045, .045, .45, 5, .22).translate(x, 0, z), '#2b2320']);
  S.sheep = S.kit([[wool, '#f4efe2', { vary: .12 }], [new THREE.IcosahedronGeometry(.18, 1).scale(.8, 1, 1.25).translate(0, .92, .58), '#2b2320'], ...[-1, 1].map(s => [new THREE.IcosahedronGeometry(.035, 1).translate(.1 * s, .99, .72), '#ffffff']), ...hoof], 12);
  S.crowd('shepherd', { tunic: '#8a6a3f', skin: looks[units[S.team[1].foot[0]]].skin, hair: '#5a3a1e', beard: '#5a3a1e', helmet: 'kettle', straw: true, helmetColor: '#d9b65c', armor: 'none', weapon: 'staff', legs: '#5d4a33' }, 2);
  for (const T of S.team) S.crowd(`bare ${T.n}`, { ...looks[units[T.foot[0]]], mount: undefined, shield: null, weapon: null, armor: undefined, helmet: undefined, plume: undefined, cape: undefined, greaves: undefined }, 200);
  const W = 21, way = Array.from({ length: 40 }, (_, i) => { const q = i / 39, a = lerp(-PI * .82, 0, q); return [Math.sin(a) * W, 4 - Math.cos(PI + a) * lerp(30, 26, q)]; }); S.way = ribbon(way, 6, S.team[0].color, S.height, .9); S.group.add(S.way); S.wayLine = way; buildPlaces(S);
}
function reset(S) { for (const k of KITS) S[k].begin(); S.way.visible = false; resetPlaces(S); }
function finish(S, t) { for (const k of KITS) S[k].end(); S.way.material.uniforms.uTime.value = t; finishPlaces(S); }

export const flagOf = (S, T) => T.n ? S.flagB : S.flagA;
// a flame like a leaning drop, pale at the foot and red at the tip, with two small tongues beside it
const drop = (rings, x, z, size, lean) => { const g = new THREE.LatheGeometry(rings.map(([y, r]) => new THREE.Vector2(r, y)), 10), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setX(i, p.getX(i) + lean * .3 * p.getY(i) * Math.sin(p.getY(i) * 3.2)); return g.scale(size, size, size).translate(x, 0, z); };
const GLOW = [['#ffd84a', [0, .16], [.2, .29]], ['#ffc038', [.2, .29], [.38, .33]], ['#ffa42a', [.38, .33], [.56, .29]], ['#ff861d', [.56, .29], [.74, .21]], ['#fb6714', [.74, .21], [.94, .12]], ['#e84c0c', [.94, .12], [1.3, 0]]];
export const flame = (big = 1) => GLOW.flatMap(([color, ...rings]) => [[0, 0, 1, .5], [.3, .1, .6, -.6], [-.27, -.12, .7, .4]].map(([x, z, size, lean]) => [drop(rings, x * big, z * big, size * big, lean), color]));
const kindOf = (T, col, row, horse) => { const list = horse ? T.horse : T.foot; return list[Math.floor(hash(Math.floor(col / 9), Math.floor(row / 4), 5) * list.length)]; };
const dipped = (S, o) => { const c = S.w.camera.position; return 6.6 * smooth((6.5 - Math.hypot(o.x + .5 - c.x, o.z - c.z)) / 2.5); };     // a banner is lowered before its pole can cross the picture
// ranks of men. place(m) says where one is and what he does; m: x (across), d (how deep behind the first rank), r, h (other chances)
export function ranks(S, T, { cols, rows, dx = 1.35, dz = 1.75, horse, seed = 0, flags = 90, gap = 0 }, place) {
  if (horse && !T.horse.length) horse = false; for (let i = 0; i < cols * rows; i++) { const col = i % cols, row = Math.floor(i / cols), q = i + seed * 7919, r = hash(q, 1), m = { i, col, row, r, h: k => hash(q, k + 10), x: (col - (cols - 1) / 2) * dx + (gap ? Math.floor(col / gap) - Math.floor(cols / gap) / 2 : 0) * 1.6 + (hash(q, 2) - .5) * .5, d: row * dz + (hash(q, 3) - .5) * .7 };
    const o = place(m); if (!o) continue; S.man(kindOf(T, col, row, horse), { r, ...o }); if (i % flags === Math.floor(flags / 2) && !o.fall && !S.high) flagOf(S, T).place(o.x + .5, S.height(o.x, o.z) + (o.up || 0) - dipped(S, o), o.z, o.h, 1, .05 * Math.sin(S.now * 3 + i), .06 * Math.sin(S.now * 1.7 + i)); }
}
// the men of `a` and `b` who fight each other in front of the lines, two by two
// a heap of trees and great stones right across the road at z; side: where the stones lie
const barrier = (S, z0, side) => { const W = land(S) === 'valley' ? 24 : 15; for (let i = 0; i < 26; i++) { const x = (hash(i, 51) - .5) * 2 * W, y = .35 + .75 * Math.floor(i / 10), z = z0 + 1.5 * hash(i, 52) + .3 * (i % 3), Z = z0 + 1.2 * side + 1.2 * hash(i, 57); S.trunks.place(x, S.height(x, z) + y, z, (hash(i, 53) - .5) * .7, .85 + .3 * hash(i, 54), 6 * hash(i, 55), (hash(i, 56) - .5) * .22); if (i < 22) S.stones.place(x * .93 + 1, S.height(x, Z) + .35, Z, 6 * hash(i, 58), .6 + .9 * hash(i, 59)); } };
const poles = (S, k) => S.job.looks[S.job.units[k]].weapon === 'spear', reachOf = (S, p, q) => { const [P, Q] = [poles(S, p), poles(S, q)]; return { gap: P && Q ? 1.9 : P || Q ? 1.6 : 1.3, pole: P && Q ? 1 : 0 }; };
export function duels(S, a, b, t, { front = 0, wide = 13, seed = 7, free = () => false } = {}) {
  const A = a.foot, B = b.foot; for (let i = 0; i < Math.floor(wide / 1.15) + 1; i++) { const x = -wide + 2.3 * i + (hash(i, seed) - .5) * .7, r = hash(i, seed, 1), turn = hash(i, seed, 2) < .5, m = turn ? [B, A] : [A, B], [p, q] = m.map((list, n) => list[Math.floor(hash(i, seed, 3 + n) * list.length)]), z = front + (hash(i, seed, 5) - .5) * 1.3; if (free(x, z)) continue;
    duel(S, p, q, { x, z, h: (turn ? PI : 0) + (hash(i, seed, 6) - .5) * 1.5, t, r, rb: hash(i, seed, 8), ...reachOf(S, p, q), end: hash(i, seed, 9) < .55 ? .5 + 5 * hash(i, seed, 10) : 1e6 }); }
}
export function leader(S, T, o, pose = [0, 0, 0, 0], feel = [.2, .4, 1], who) { const k = who || T.hero[0]; if (!k) return false; const c = S.crowds[k]; c.pose.set(...pose); c.feel.set(...feel); S.man(k, { r: .5, same: true, keep: true, size: 1.08, ...o }); return true; }
export const dust = (S, x, z, k, i, size = 2.4, a = .18) => S.puff(x, S.height(x, z) + .4, z, size, a * (1 - .3 * k), k, hash(i, 41));
export const fell = (t, len = .85) => clamp(t / len), step = (t, a, b) => smooth((t - a) / (b - a));

// ------------------------------------------------------------------ what happens
const road = S => land(S) === 'valley' ? z => 3.2 * Math.sin(z * .06) : z => 7 * Math.sin(z * .035);      // how the road bends
export const act = {
  // a long column on a road. `ahead`: where its first men are
  march(S, a, b, t, { ahead = 6, speed = 1.55 } = {}) {
    const bend = road(S), go = ahead + t * speed;
    const men = o => m => { const z = go - o - m.d; if (z < -190 || z > 90) return null; const x = bend(z) - bend(6) + m.x, h = Math.atan2(bend(z + .5) - bend(z), .5); return { x, z, h: h + (m.h(1) - .5) * .12, speed, dist: go }; };
    const led = leader(S, a, { x: bend(go) - bend(6), z: go, h: Math.atan2(bend(go + .5) - bend(go), .5), speed: 1.9, dist: go }); ranks(S, a, { cols: 5, rows: 96, dx: 1.15, dz: 1.8, flags: 40, seed: 1 }, men(led ? 5 : 0)); S.cloud(34, 4, t, (j, c) => [bend(go - 150 * hash(j, c, 1)) - bend(6) + 5 * (hash(j, c, 2) - .5), go - 150 * hash(j, c, 1)], 2.2, .1, 2);
  },
  // the road is closed with trees and stones. They stand still, look round, and turn back
  blocked(S, a, b, t, { stop = 1.6, turn = 3 } = {}) {
    barrier(S, 3.6, -1);
    const v = 1.9, k = smooth((t - stop) * 3), who = (z, r) => { const wait = Math.max(0, t - stop), back = Math.max(0, t - turn - .5 * r - Math.max(0, -z) * .03); return { z: z - v * Math.max(0, stop - t) - 1.6 * back * smooth(back * 2), turned: smooth(back * 2.2), look: k * .8 * Math.sin(t * 1.5 + r * 40) * (1 - smooth(back * 2)), speed: wait <= 0 ? v : back > .1 ? 1.6 : 0, dist: t < stop ? t * v : back * 1.6 }; };
    const one = (x, z0, r, more = {}) => { const q = who(z0, r); return { x, z: q.z, h: q.look * .7 + PI * q.turned * (r < .5 ? 1 : -1), speed: q.speed, dist: q.dist, ...more }; }; const led = leader(S, a, one(0, 1.2, .1), [.5 * k, 0, .5 * k, 0], [-.8 * k, .8 * k, .6]);
    ranks(S, a, { cols: 9, rows: 44, dx: 1.35, dz: 1.8, seed: 14, flags: 50 }, m => led && m.row < 1 && Math.abs(m.x) < 1.5 ? null : one(m.x, -.4 - m.d, m.r, { r: m.h(1) < .6 ? afraid(m.r) : m.r }));
  },
  // ... and the way back is closed as well: `a` stands between two heaps of trees, and `b` behind the second one and on the slopes
  shut(S, a, b, t) {
    act.blocked(S, a, b, t + 6, { stop: 0, turn: 1e6 }); barrier(S, -86, -1); const W = half(S);
    for (const k of b.foot) S.crowds[k].cheer.value = .7;     // nobody stands in the road behind the trees: the closed road reads first, the enemy waits on the slopes (25 Dec)
    for (const s of [-1, 1]) ranks(S, b, { cols: 46, rows: 3, dx: 1.7, dz: 2, seed: 93 + s, flags: 34 }, m => ({ x: s * (W + 3 + m.d), z: m.x - 34, h: -s * PI / 2 + (m.h(1) - .5) * .4 }));
  },
  home(S, a, b, t) { act.yoke(S, a, b, t, { walked: 34 }); },      // the gate is behind them, and the way home is long
  // `a` has lost: without weapons they bow and walk under a low gate of spears, and `b` stands on both sides and laughs
  yoke(S, a, b, t, { walked = 0 } = {}) {
    S.gate.place(0, S.height(0, 0), 0, 0, 1); const go = t * 1.05 + walked; for (const n of [`bare ${a.n}`]) S.crowds[n].feel.set(-.7, .5, 0);
    for (let i = 0; i < 46; i++) { const z = 5 - i * 1.55 + go; if (z > 40) continue; const x = z > 2 ? 1.1 * smooth((z - 2) / 9) * (i % 2 ? 1 : -1) : 0; S.man(`bare ${a.n}`, { x, z, h: z > 2 ? .12 * (i % 2 ? 1 : -1) : 0, r: afraid(hash(i, 81)), speed: 1.05, dist: go, low: -(.22 + .75 * Math.exp(-(((z + .15) / 1.15) ** 2))) }); }
    for (const k of b.foot) { S.crowds[k].cheer.value = .8; S.crowds[k].pose.x = .9; } for (const s of [-1, 1]) ranks(S, b, { cols: 30, rows: 6, dx: 1.25, dz: 1.3, seed: 15 + s, flags: 40 }, m => { const x = 2.7 + m.d, z = m.x - 13; return { x: s * x, z, h: -s * PI / 2 + (m.h(1) - .5) * .5 }; });
    leader(S, b, { x: 4.6, z: 4.6, h: -2.2 }, [.9, 0, .5 + .5 * Math.sin(t * 3), .3], [.5, 1, 1]);
  },
  // a shepherd stands at the road with his sheep and shows the leader of `a` which way to go
  guide(S, a, b, t) {
    const point = smooth((t - .3) * 4), nod = Math.sin(t * 3.1); S.crowds.shepherd.pose.set(1, 0, 1.5 * point + .15 * Math.sin(t * 7) * point, .5 * nod); S.crowds.shepherd.feel.set(-.1, .8 + .4 * nod, 1.3);
    S.man('shepherd', { x: .8, z: .2, h: -.35 + .12 * nod, r: .5, same: true, keep: true }); flock(S, [[1.75, .7], [2.2, -.6], [2.2, 1.7], [3.0, .5], [2.6, -1.9]], t);
    const led = leader(S, a, { x: -.8, z: -.1, h: .65 + .3 * smooth((t - .7) * 3) }, [0, 0, 0, .35 * Math.sin(t * 2.2)], [.1, .9, 1.5]); if (!led) S.man(a.foot[0], { x: -1.0, z: -.1, h: .9, r: .3, keep: true });
    ranks(S, a, { cols: 7, rows: 40, dx: 1.35, dz: 1.8, seed: 17, flags: 40 }, m => ({ x: m.x - 1.4, z: -2.6 - m.d, h: (m.h(1) - .5) * .5 + .25 }));
  },
  // the shepherd again: he belongs to `a`. He stands beside their leader, with their army behind him, and waves
  spy(S, a, b, t) {
    act.speech(S, a, b, t, { talk: 0 }); const wave = .5 + .5 * Math.sin(t * 9), x = a.hero[0] && S.job.looks[S.job.units[a.hero[0]]].mount ? 1.5 : 1.15; S.crowds.shepherd.pose.set(.5, 0, 1.1 + .5 * wave, .25 * Math.sin(t * 3)); S.crowds.shepherd.feel.set(.25, 1, 1.3);
    S.man('shepherd', { x, z: 1.1, h: .1 * Math.sin(t * 2), r: .5, same: true, keep: true, size: 1.05 }); flock(S, [[x + 1.2, 1.5], [x + .75, .1]], t);
  },
  // two armies run at each other, meet at `hit` seconds, and fight; from then on `a` slowly pushes `b` back
  clash(S, a, b, t, { hit = -4, push = .35 } = {}) {
    const u = t - hit, front = push * Math.max(0, u - .8), W = Math.floor(half(S) / 1.4 * 2), V = 6.2, pairs = hit < 0 ? 13 : 0;     // they have been at it for a while: in front man fights man
    if (pairs) duels(S, a, b, t, { front, wide: pairs });
    for (const [T, s] of [[a, -1], [b, 1]]) ranks(S, T, { cols: W, rows: 15, dx: 1.4, dz: 1.7, seed: 3 + T.n, gap: 15 }, m => {
      const late = m.h(1) * .22 + m.d * .012, stop = hit + late, wall = .75 + m.d * .92 + .5 * m.h(2), before = Math.max(0, stop - t), off = Math.min(12, V * before), runs = before > 0 && V * before < 12, press = m.row ? .35 * Math.exp(-Math.max(0, t - stop) * 2.2) * m.h(3) : -.35 * Math.exp(-Math.max(0, t - stop) * 5), z = s * (wall + press + off) + front, deadAt = hit + .25 + 11 * m.h(4), dies = !pairs && m.row < 2 && m.h(5) < (s > 0 ? .4 : .2), f = dies ? fell(t - deadAt) : 0;
      if (pairs && m.row < 1 && Math.abs(m.x) < pairs + 1) return null;
      return { x: m.x, z: z + (pairs && Math.abs(m.x) < pairs + 1 ? s * 1.1 : 0), h: (s < 0 ? 0 : PI) + (m.h(6) - .5) * .25, speed: runs ? V : 0, dist: -off, fight: before > 0 || f ? 0 : (m.row < 2 ? 1 : m.row < 4 ? .5 * smooth((t - stop) * 2) : 0) * smooth((t - stop) * 4), fall: f, r: s > 0 && m.h(7) < .5 ? afraid(m.r) : m.r }; });
    for (let j = 0; j < 90; j++) { const x = (hash(j, 1) - .5) * 2 * half(S), k = (u - .25 * hash(j, 2)) / (.8 + .6 * hash(j, 3)); if (k > 0 && k < 1) dust(S, x + (hash(j, 4) - .5) * 2 * k, front + (hash(j, 5) - .5) * 3, k, j, .8 + 2.6 * Math.sqrt(k), .42 * (1 - k)); } if (u > 0) S.cloud(46, 2.6, t, (j, c) => [(hash(j, c, 1) - .5) * 2 * half(S), front + (hash(j, c, 2) - .5) * 5], 2.6, .12 * smooth(u), 5);
    if (u < 0) S.cloud(50, 1.8, t, (j, c) => [(hash(j, c, 1) - .5) * 2 * half(S), (j % 2 ? 1 : -1) * (6 + V * -u + 16 * hash(j, c, 2))], 2.6, .15, 6);
  },
  // the same fight, from the side: two men right in front of us, others behind them, their armies left and right. At `end` one of the two goes down
  close(S, a, b, t, { end = 1e6 } = {}) {
    const me = a.hero[0], mine = me && !S.job.looks[S.job.units[me]].mount && S.crowds[me], c = S.w.camera.position; if (mine) { mine.pose.set(.8, 0, 0, 0); mine.feel.set(.3, .6, 1); }
    duels(S, a, b, t, { wide: 24, seed: 9, free: (x, z) => Math.abs(x) < 1.7 || Math.hypot(x - c.x, z - c.z) < 4.2 }); const p = mine ? me : a.foot[0], q = b.foot[0]; duel(S, p, q, { x: 0, z: 0, h: 0, t, r: .37, ra: mine ? .5 : .23, rb: .81, end, size: 1.1, ...reachOf(S, p, q) });
    for (const [T, s] of [[a, -1], [b, 1]]) ranks(S, T, { cols: 44, rows: 12, dx: 1.35, dz: 1.6, seed: 87 + T.n, flags: 50 }, m => { const z = s * (3.4 + m.d + .4 * Math.sin(t * .8 + m.r * 20)); return Math.hypot(m.x - c.x, z - c.z) < 4 ? null : { x: m.x, z, h: (s < 0 ? 0 : PI) + (m.h(1) - .5) * .5, fight: m.row < 1 ? .6 : 0, r: s > 0 && m.h(2) < .4 ? afraid(m.r) : m.r }; });
    S.cloud(26, 2.4, t, (j, n) => [-4 - 22 * hash(j, n, 1), (hash(j, n, 2) - .5) * 5], 2.2, .12, 8);
  },
  // while they fight, the riders of `a` go all the way round and hit `b` from behind at `hit`
  flank(S, a, b, t, { hit = 4, arrow } = {}) {
    const u = t - hit, L = S.wayLine, W = 21, deep = 13;
    ranks(S, a, { cols: W, rows: 9, dx: 1.4, dz: 1.7, seed: 3, gap: 15 }, m => ({ x: m.x, z: -(.75 + m.d * .92 + .5 * m.h(2)), h: (m.h(6) - .5) * .25, fight: m.row < 2 ? 1 : 0 }));
    ranks(S, b, { cols: W, rows: deep, dx: 1.4, dz: 1.7, seed: 4, gap: 15 }, m => { const back = deep - 1 - m.row, saw = m.row > 5 ? smooth((u + 1.1 - .5 * m.h(8) - back * .12) * 3) : 0, blow = u - back * .17 - .12 * m.h(1), z0 = .75 + m.d * .92 + .5 * m.h(2), inWay = back < 4 && blow > 0, f = inWay && m.h(4) < .55 ? fell(blow) : 0;
      return { x: m.x, z: z0 - (inWay ? (f ? 1.9 : 1.1) * (1 - Math.exp(-blow * 5)) : 0), h: turnTo(PI + (m.h(6) - .5) * .25, (m.h(7) - .5) * .5, saw), r: m.row > 5 ? afraid(m.r) : m.r, fight: f ? 0 : m.row < 2 ? 1 : inWay ? smooth(blow * 3) : 0, fall: f }; });
    const v = 13, line = (deep - 1) * 1.7 * .92 + 1.6, horse = a.horse.length > 0;     // they arrive side by side
    ranks(S, a, { cols: horse ? 17 : 24, rows: 5, dx: horse ? 2.0 : 1.3, dz: horse ? 3.6 : 2, horse: true, seed: 9, flags: 60 }, m => { const z = Math.max(line + m.row * (horse ? 2.6 : 1.6) + 1.2 * m.h(5), line + m.d + v * -u); if (z > 95) return null; const on = z > line + m.row * 2.6 + 1.3; if (on && m.i % 2) dust(S, m.x, z + 1.8, .5, m.i, 2.6, .2); return { x: m.x, z, h: PI + (m.h(1) - .5) * .12, speed: on ? v : 0, dist: -z, fight: on ? 0 : 1, size: 1.08 }; });
    if (arrow !== undefined) { S.way.visible = true; S.way.material.uniforms.uHead.value = clamp(arrow); S.way.material.uniforms.uA.value = 1; const n = L.length - 1; for (let i = 0; i < 90; i++) { const s = clamp(arrow) * n - i * .07 - .4; if (s < 0) break; const j = Math.min(n - 1, Math.floor(s)), k = s - j, [x0, z0] = L[j], [x1, z1] = L[j + 1], h = Math.atan2(x1 - x0, z1 - z0), side = (i % 4 - 1.5) * 1.7, K = a.horse.length ? a.horse[0] : a.foot[0]; S.man(K, { x: lerp(x0, x1, k) + Math.cos(h) * side, z: lerp(z0, z1, k) - Math.sin(h) * side, h, r: hash(i, 3), speed: v, dist: s * 2 }); } }
  },
  // a wall of posts, `a` behind it, `b` in front of it. rise(x): how far a post is out of the ground; breaks: seconds since it gave way
  siege(S, a, b, t, { rise, breaks } = {}) {
    const W = half(S) + 6; wall(S, W, rise || (() => 1), breaks, 0, !rise); if (rise) return; const u = breaks ?? -9;     // while it is being built nobody attacks
    ranks(S, b, { cols: Math.floor(W / 1.4 * 2), rows: 24, dx: 1.4, dz: 1.8, seed: 5, gap: 17 }, m => { const hole = Math.abs(m.x) < WIDE + .4, z0 = 1.5 + m.d; if (!hole || u < 0) return { x: m.x, z: z0, h: PI + (m.h(6) - .5) * .3, fight: m.row < 1 ? 1 : 0 };
      const go = Math.max(0, u - .5 - m.d * .02) * 9, stop = -5.6 + 5 * m.h(5) ** 1.6 - 2.3 * step(u, 1.35, 2.1) - 1.2 * step(u, 2.1, 5), z = Math.max(stop + m.row * .35, z0 - go), on = go > 0 && z > stop + m.row * .35; return { x: lerp(m.x, m.x * .75, clamp((5 - z) / 5)), z, h: PI + (m.h(6) - .5) * .4, speed: on ? 9 : 0, dist: go, fight: on ? 0 : go > 0 ? 1 : m.row < 1 ? 1 : 0 }; });
    ranks(S, a, { cols: Math.floor(W / 1.7 * 2), rows: 2, dx: 1.7, dz: 1.7, seed: 6, flags: 30 }, m => { const near = Math.abs(m.x) < WIDE + 1, x = m.x, z0 = -1.5 - m.d; if (!near || breaks === undefined) return { x, z: z0, h: (m.h(1) - .5) * .4, fight: m.row ? 0 : .7 };
      const run = u + .1 - .16 * m.h(2) - m.row * .12, went = clamp(run / .85), go = went * went * (1.7 - .7 * went), met = u - 1.5 - .12 * m.h(5) - .12 * m.row, turn = run <= 0 ? 0 : went < 1 ? smooth(run / .2) : 1 - smooth((run - .85) / .26), f = m.h(4) < .3 ? fell(met - .3 * m.h(6)) : 0, z1 = -7.4 - m.d;
      return { x: lerp(x, x * .9, go), z: lerp(z0 + .5, z1, go) - (met > 0 ? .7 * (1 - Math.exp(-met * 5)) : 0), h: turnTo((m.h(3) - .5) * .3, PI + (m.h(7) - .5) * .5, turn), r: m.h(8) < .6 ? afraid(m.r) : m.r, speed: went > 0 && went < 1 ? 7 : 0, dist: (turn > .5 ? 1 : -1) * 6 * go, fight: f ? 0 : run <= 0 ? .35 : smooth((run - .95) * 5), fall: f }; });
    if (breaks !== undefined) { fallDust(S, u, [0, 0]); chips(S, u - .3, 26, 0, -.5, 11, 1); }
    for (let i = 0; i < 14; i++) { const T = 2, v = (t + hash(i, 65) * T) % T, x = (hash(i, 66) - .5) * 30; S.shot([x, 2.4, 16], [x * .8, .2, -8 - 6 * hash(i, 67)], v / 1.2, .2, 1.2); }
  },
  // `a` walks along the road and thinks of nothing. `b` lies in the grass on both sides. At `rush` they jump up and run down
  ambush(S, a, b, t, { rush = 1e6 } = {}) {
    const u = t - rush, go = 1.35 * Math.min(t, rush + .25), valley = land(S) === 'valley', far = valley ? 24 : 17;
    ranks(S, a, { cols: 4, rows: 56, dx: 1.25, dz: 1.9, seed: 11, flags: 50 }, m => { const z = 48 - m.d + go - 10, s = m.col < 2 ? -1 : 1, seen = smooth((u - .15 - .5 * m.h(1)) * 4), fear = u > 0, met = u - far / 8.5 - .5 * m.h(2), f = met > 0 && m.h(3) < .45 ? fell(met - 1.5 * m.h(4)) : 0; return { x: m.x + s * .3 * seen, z, h: turnTo((m.h(5) - .5) * .15, s * PI / 2 + (m.h(6) - .5) * .5, seen), speed: u < .25 ? 1.5 : 0, dist: go, r: fear ? afraid(m.r) : m.r, fight: f ? 0 : smooth(met * 3), fall: f }; });
    for (const s of [-1, 1]) ranks(S, b, { cols: 58, rows: 7, dx: 1.7, dz: 1.8, seed: 12 + s, flags: u > 0 ? 60 : 1e6 }, m => { const wake = u + .55 - .5 * m.h(1), up = back(clamp(wake / .35)), start = u - .1 - .45 * m.h(2), v = 8.5, x1 = 2.9 + m.row * 1.15 + .7 * m.h(3), x0 = far + m.d + 2.5 * Math.sin(m.x * .3), run = Math.max(0, start) * v, x = Math.max(x1, x0 - run), on = start > 0 && x > x1, peep = .3 * smooth(Math.sin(t * .9 + m.r * 40) * 3 - 1.6), c = S.w.camera.position, close = Math.hypot(s * x0 - c.x, m.x - c.z);
      for (let j = 0, n = close < 26 ? 6 : 1; j < n; j++) { const g = j / n * TAU + m.r * 9, d = .34 + .3 * hash(m.i, j, 7), X = s * x0 + Math.sin(g) * d, Z = m.x + Math.cos(g) * d; if (Math.hypot(X - c.x, Z - c.z) > 1.9) S.tufts.place(X, S.height(X, Z) - .03, Z, g, 1.7 + .6 * hash(m.i, j, 8), 0, 0, 1.5 + .7 * hash(m.i, j, 9)); }      // each has his own tall grass round him
      if (on && m.i % 5 === 0) dust(S, s * (x + 1), m.x, .5, m.i, 1.9, .14); return { x: s * x, z: m.x, up: u < 0 && wake < .35 ? -1.62 * (1 - up) + (wake < 0 ? peep : 0) : 0, h: -s * PI / 2 + (m.h(4) - .5) * .3, speed: on ? v : 0, dist: run, fight: start > 0 && !on ? 1 : 0 }; });
    for (let i = 0; i < 860; i++) { const s = i % 2 ? 1 : -1, x = s * (far - 1.2 + 13 * hash(i, 71)), q = 2 * hash(i, 72) - 1, z = 52 * q * Math.abs(q) ** 1.2; S.tufts.place(x, S.height(x, z) - .03, z, hash(i, 73) * 6, 2.2 + 1.2 * hash(i, 74), 0, 0, 1.6 + .7 * hash(i, 75)); }     // the tall grass they hide in
  },
  // everybody of `a` runs, towards +z, and `b` comes after them
  flight(S, a, b, t, { chased = true } = {}) {
    ranks(S, a, { cols: 30, rows: 30, dx: half(S) / 16, dz: 1.9, seed: 21, flags: 1e6 }, m => { const v = 5 + 3.2 * m.h(1), trip = m.h(2) < .07 ? 2.4 * m.h(3) : 1e6, w = Math.min(t, trip + .3), z = 16 - m.d + (w - .6) * v, x = m.x + (m.h(4) - .5) * 5 + .5 * Math.sin(z * .5 + m.i), f = fell(t - trip, .8); return { x: x + Math.sign(x || 1) * 1.9 * Math.exp(-Math.abs(x) / 2.5 - ((z - 25) / 8) ** 2), z, h: .28 * Math.cos(z * .5 + m.i) + .25 * (m.h(5) - .5), r: afraid(m.r), speed: f ? 0 : v, dist: (w + 9) * v, fall: f }; });
    if (chased) ranks(S, b, { cols: 22, rows: 4, dx: half(S) / 12, dz: 3.4, horse: true, seed: 22, flags: 44 }, m => { const z = -47 - m.d + t * 9.5, x = m.x + (m.h(1) - .5) * 2; if (m.i % 2) dust(S, x, z - 2, .5, m.i, 2.8, .2); return { x, z, h: 0, speed: 9.5, dist: z }; }); S.cloud(60, 2.4, t, (j, c) => [(hash(j, c, 1) - .5) * 2 * half(S), -40 + 60 * hash(j, c, 2) + 5 * t], 3.2, .13, 7);
  },
  // tents in rows, fires, men round them; two walk up and down; `work`: some drive posts in
  camp(S, a, b, t) {
    const W = Math.min(26, half(S)); for (let i = 0; i < 40; i++) { const x = (i % 8 - 3.5) * W / 4 + (hash(i, 1) - .5), z = -6 - Math.floor(i / 8) * 7.5; if (Math.abs(x) < 2.6) continue; S.tents.place(x, S.height(x, z), z, (hash(i, 2) - .5) * .25, 1.1); }
    for (const [n, [x, z]] of [[-4.6, 1.2], [4.9, .4], [-12, 2.6], [12.5, 3], [0, -9.5]].entries()) { const y = S.height(x, z); S.logs.place(x, y + .1, z, n, 1); const q = 1 + .16 * Math.sin(t * 13 + n * 3) + .1 * Math.sin(t * 23 + n); S.fire.place(x, y + .05, z, t * 2 + n, 1, .06 * Math.sin(t * 9 + n), 0, q); for (let j = 0; j < 5; j++) { const k = (t * .4 + j / 5 + hash(n, j)) % 1; S.puff(x + .5 * k, y + 1.2 + 3.4 * k, z, .5 + 1.5 * k, .13 * (1 - k), k, hash(n, j)); }
      for (let i = 0; i < 7; i++) { const g = i / 7 * TAU + n; if (Math.cos(g) > .75 || Math.abs(x + Math.sin(g) * 1.85 - 2.6 * Math.sign(x)) < 1.3 && z + Math.cos(g) * 1.85 > .8 && Math.abs(x) < 6) continue; const d = 1.75 + .25 * hash(i, n), X = x + Math.sin(g) * d, Z = z + Math.cos(g) * d; S.man(a.foot[0], { x: X, z: Z, h: g + PI + .3 * Math.sin(t * .5 + i * 2 + n), r: hash(i, n, 3) }); } }
    for (const s of [-1, 1]) { const w = (t * 1.3 + 12 + s * 5) % 24, x = s * (w < 12 ? w - 6 : 18 - w), z = -2.6 + s * .8; S.man(a.foot[0], { x, z, h: (w < 12 ? s : -s) * PI / 2, r: .3 + .2 * s, speed: 1.3, dist: t * 1.3 }); }
    leader(S, a, { x: 2.6 * Math.sign(S.w.camera.position.x || 1), z: 3.0, h: .3 * Math.sin(t * .8) }, [0, 0, 0, .7 * Math.sin(t * 1.3)], [-.5, 1.1, 1.5]);     // the leader looks over his shoulder
    wall(S, W + 14, () => 1, undefined, -46); for (let i = 0; i < 6; i++) { const x = (i - 2.5) * W / 3; flagOf(S, a).place(x, S.height(x, -3), -3, .3 * Math.sin(t * 2 + i), 1); }
  },
  // the front of `a` is very deep in one place and thin everywhere else, and the thin part stays behind; `b` stands in one long line
  deep(S, a, b, t, { hit = 1e6 } = {}) {
    const u = t - hit, v = 4.6, go = u < 0 ? Math.max(-26, v * Math.min(0, u)) : 1.7 * u, BLOCK = 18;
    ranks(S, a, { cols: BLOCK, rows: 50, dx: 1.15, dz: 1.3, seed: 71, flags: 60 }, m => ({ x: m.x - 9, z: -1 - m.d + go, h: (m.h(1) - .5) * .12, speed: hit > 1e5 ? 0 : u < 0 ? v : 1.7, dist: go, fight: u > 0 && m.row < 2 ? 1 : 0 }));
    ranks(S, a, { cols: 40, rows: 4, dx: 1.35, dz: 1.7, seed: 72, flags: 40 }, m => ({ x: m.x + 31, z: -24 - m.d - (hit > 1e5 ? 0 : .8 * t), h: (m.h(1) - .5) * .12, speed: hit > 1e5 ? 0 : -.8, dist: -.8 * t }));
    ranks(S, b, { cols: 66, rows: 12, dx: 1.3, dz: 1.5, seed: 73, flags: 60 }, m => { const x = m.x + 12, near = Math.abs(x + 9) < BLOCK * .62, met = near ? u - m.d / 3.2 : -1, f = met > 0 && m.h(2) < .55 ? fell(met) : 0, back = met > 0 ? 1.7 * met : 0; return { x, z: 1.1 + m.d + back, h: PI + (m.h(1) - .5) * .2, fall: f, r: near && u > -.5 ? afraid(m.r) : m.r, speed: back && !f ? 1.7 : 0, dist: -back, fight: near && u > 0 && m.row < 3 && !f ? 1 : 0 }; });
  },
  hammer: (S, a, b, t, o) => act.deep(S, a, b, t, o),
  thin: (S, a, b, t) => act.deep(S, a, b, t, { hit: 1e5 }),
  // in the middle of the fight the leader of `a` is hit and falls at `hit`
  falls(S, a, b, t, { hit = 1 } = {}) { act.clash(S, b, a, t, { hit: -5, push: .25 }); const u = t - hit; leader(S, a, { x: 0, z: 5.2 + .8 * (1 - Math.exp(-Math.max(0, u) * 5)), h: PI, fight: u < -.1 ? .8 : 0, fall: fell(u, 1), size: 1.15 }, [1, 0, 0, 0], [-1, 1.2, 0]); },
  // the leader of `a` and the other main character of his side, next to each other
  pair(S, a, b, t) { act.speech(S, a, b, t, { talk: .5 }); const k = a.hero[1]; if (k) leader(S, a, { x: 1.35, z: .1, h: -.35 + .2 * Math.sin(t * 1.1) }, [.8, .3, .7 + .4 * Math.sin(t * 2.3), .3], [-.4, .9, 1.3], k); else if (b.hero[0]) leader(S, b, { x: 1.6, z: .2, h: -PI / 2 + .15 * Math.sin(t * 1.1) }, [.6, .3, .6 + .4 * Math.sin(t * 2.1), .2], [-.2, .7, 1.1], b.hero[0]); },     // no second main character on this side: the other side's leader stands there, as at a meeting (25 Dec)
  // the leader of `a` in front of his men. cheers: 0-1
  speech(S, a, b, t, { cheers = 0, talk = 1, laughs } = {}) {
    const who = a.hero[0], m = Math.sin(t * 1.9), g = .5 + .5 * Math.sin(t * 2.6); if (laughs) leader(S, a, { x: 0, z: 0, h: .12 * Math.sin(t * 2), up: .05 * Math.abs(Math.sin(t * 11)) }, [2.1, .5 + .12 * Math.sin(t * 22), .7, .25 * Math.sin(t * 2.4)], [-.9, .6, 1.3]);     // his shoulders shake
    else leader(S, a, { x: 0, z: 0, h: .25 * Math.sin(t * .9) }, [talk, talk * (.25 + .5 * g), talk * .5 * (1 - g), .5 * m * talk], [.3, .5 + .3 * m, 1.3]); if (!who) S.man(a.foot[0], { x: 0, z: 0, h: 0, r: .3, keep: true });
    for (const k of a.foot) S.crowds[k].cheer.value = cheers; ranks(S, a, { cols: 30, rows: 16, dx: 1.3, dz: 1.6, seed: 31, flags: 48 }, q => ({ x: q.x + Math.sign(q.x || 1) * 1.5 * Math.exp(-q.row * .5), z: -7.5 - q.d, h: Math.atan2(-q.x * .4, 6 + q.d) }));
    ranks(S, a, { cols: 26, rows: 10, dx: 1.3, dz: 1.6, seed: 32, flags: 60 }, q => ({ x: q.x, z: 8.4 + q.d, h: PI + Math.atan2(-q.x, 9 + q.d) * -1 }));
  },
};
const flock = (S, at, t) => at.forEach(([x, z], i) => { const hop = Math.max(0, Math.sin(t * 2.4 + i * 2.1)) ** 8; S.sheep.place(x, S.height(x, z) + .1 * hop, z, 2.2 * hash(i, 1) - 1.1 + .25 * Math.sin(t * .9 + i), .95 + .2 * hash(i, 2), .05 * Math.sin(t * 2 + i)); });
// a straight wall of posts along x at z = Z, with its broken middle if `breaks` says so
export function wall(S, W, rise, breaks, Z = 0, towers = true) {
  if (breaks !== undefined) S.fall.play(breaks, x => ({ x, z: Z, turn: 0 }), S.height, S); const gone = x => breaks !== undefined && Math.abs(x) < WIDE;
  for (let i = 0, n = Math.floor(W * 4); i < n; i++) { const x = (i + .5) * .5 - W, k = rise(x); if (k <= 0 || gone(x)) continue; S.posts.place(x, S.height(x, Z) + .75 - 4.6 * (1 - back(k)), Z, (hash(i, 6) - .5) * .2, .94 + .1 * hash(i, 8), 0, (hash(i, 3) - .5) * .06, .93 + .16 * hash(i, 2)); }
  for (let i = 0, n = Math.floor(W); i < n; i++) { const x = i * 2 + 1 - W, k = rise(x); if (k < 1 || gone(x)) continue; S.rails.place(x, S.height(x, Z) + .75, Z, 0); }
  for (let i = 0, n = Math.floor(W / 2); i < n; i++) { const x = i * 4 + 2 - W, k = rise(x); if (k > 0) S.banks.place(x, S.height(x, Z) - 1.4 * (1 - smooth(k)), Z, 0, 1); }
  for (let x = -W + 6; x < W && towers; x += 24) if (rise(x) >= 1 && (breaks === undefined || Math.abs(x) > WIDE + 3)) S.towers.place(x, S.height(x, Z), Z, 0, 1);
}

// ------------------------------------------------------------------ where the camera stands. m: 1 or -1, so that the same view is not always from the same side
// k: 0-1 through the picture, t: its seconds, u: seconds since the story began, e: when its great moment comes
export const on = (S, x, z, up) => [x, S.height(x, z) + up, z];
const VIEWS = {
  march: { low: (S, k, t, m, e, u) => { const z = 6 + 1.55 * u, x = road(S)(z) - road(S)(6); return { from: on(S, x + m * lerp(2.6, 1.7, k), z + lerp(8.4, 6.2, k), lerp(1.0, 1.5, k)), to: [x - m * .3, lerp(1.7, 1.6, k), z - 3], fov: 44, focus: 8 }; },
    elephants: (S, k, t, m) => ({ from: on(S, m * lerp(9.5, 7.5, k), lerp(13, 11, k), lerp(1.7, 2.1, k)), to: [0, 2.4, lerp(-3, -1, k)], fov: 52, focus: 13 }),
    side: (S, k, t, m) => ({ from: on(S, m * 9.5, lerp(-9, 1, k), 1.8), to: [0, 1.5, lerp(-7, 3.5, k)], fov: 44 }),
    blocked: (S, k, t, m) => ({ from: on(S, m * lerp(2.6, 1.4, k), lerp(10.6, 9.4, k), lerp(4.1, 3.6, k)), to: [0, 1.1, -1], fov: 48, focus: 9 }),
    guide: (S, k, t, m) => ({ from: on(S, lerp(.9, .4, k), lerp(7.0, 6.0, k), lerp(1.9, 1.75, k)), to: [.2, 1.35, 0], fov: 46, focus: 6.4 }),
    shut: (S, k, t, m) => ({ from: on(S, m * lerp(9, 7, k), lerp(-100, -98, k), lerp(5, 10, glide(k))), to: [0, lerp(1, 0, k), lerp(-84, -68, glide(k))], fov: 54, focus: 20 }),
    home: (S, k, t, m) => ({ from: [m * lerp(7, 10, k), lerp(3, 8.5, glide(k)), lerp(46, 52, k)], to: [0, .8, lerp(34, 18, glide(k))], fov: 46, focus: 14 }),
    yoke: (S, k, t, m) => ({ from: on(S, -lerp(2.3, 1.7, k), lerp(8, 6.6, k), lerp(1.5, 1.75, k)), to: [.1, 1.15, -1], fov: 44, focus: 8 }),
    above: (S, k, t, m) => ({ from: [m * lerp(30, 24, k), lerp(32, 21, glide(k)), lerp(28, 14, k)], to: [land(S) === 'valley' ? -2 : -5, 0, lerp(-24, -16, k)], fov: 42 }) },
  clash: { run: (S, k, t, m, e, u) => ({ from: on(S, m * lerp(13, 9.5, k), lerp(-1.6, -2.4, k), lerp(2.2, 6.4, smooth(k * 1.25))), to: [-m * lerp(7, 3, k), lerp(1.6, .6, k), lerp(0, 1, k)], fov: 58, focus: 13, shake: 1 + 9 * hitAt(u, e) }),
    close: (S, k, t, m, e, u) => ({ from: on(S, lerp(6.5, 5.7, k), m * lerp(-1.5, .5, k), lerp(1.75, 1.5, k)), to: [0, 1.15, .1], fov: 48, focus: 5.4, shake: 1.2 + 6 * hitAt(u, e) }),
    above: (S, k, t, m) => ({ from: [m * lerp(26, 20, k), lerp(36, 30, glide(k)), lerp(-30, -34, k)], to: [0, 0, 1], fov: 44 }),
    deep: (S, k, t, m) => m > 0 ? { from: [lerp(30, 24, k), lerp(74, 64, glide(k)), lerp(-64, -58, k)], to: [0, 0, lerp(-20, -16, k)], fov: 52 } : { from: [lerp(-24, -20, k), lerp(74, 64, glide(k)), lerp(40, 34, k)], to: [-3, 0, lerp(-16, -19, k)], fov: 52 },
    thin: (S, k, t, m) => ({ from: [lerp(12, 15, k), lerp(5.5, 7.5, k), lerp(-15, -17, k)], to: [30, 1.2, lerp(-26, -30, k)], fov: 52, focus: 20 }),
    falls: (S, k, t, m, e, u, a) => ({ from: on(S, m * lerp(3.4, 2.6, k), lerp(-1.4, -.6, k), lerp(4.4, 3.8, k)), to: [0, lerp(2.2, 1, smooth(k * 1.4)), 5.4], fov: 52, focus: 7.5, shake: 1.2 + 6 * hitAt(u, e) }),
    hammer: (S, k, t, m, e, u) => ({ from: [lerp(17, 14, k), lerp(9, 7, k), lerp(-1, 4, k)], to: [-8, 1.2, lerp(0, 5, k)], fov: 52, focus: 18, shake: .8 + 9 * hitAt(u, e) }) },
  flank: { above: (S, k, t, m) => ({ from: [lerp(-12, -4, k), lerp(104, 94, glide(k)), lerp(-52, -42, k)], to: [-2, 0, 4], fov: 44 }),
    low: (S, k, t, m, e, u) => ({ from: on(S, m * lerp(5, 3.2, k), lerp(8.5, 7.4, k), lerp(3.4, 3.1, k)), to: [0, 2.0, 24], fov: 52, focus: 12, shake: 1 + 8 * hitAt(u, e) }) },
  siege: { above: (S, k, t, m) => ({ from: [m * lerp(26, 18, k), lerp(44, 56, glide(k)), lerp(-40, -48, k)], to: [0, 0, lerp(14, 20, k)], fov: 50 }),
    build: (S, k, t, m) => ({ from: on(S, m * lerp(9, 7.5, k), lerp(-10, -9, k), lerp(2.0, 2.4, k)), to: [-m * lerp(4, 1, k), 1.8, -.5], fov: 50, focus: 10 }),
    wall: (S, k, t, m) => ({ from: on(S, m * lerp(8.5, 6.8, k), lerp(-9.5, -8.4, k), lerp(6.0, 7.2, k)), to: [-m * 2, 1.6, 5], fov: 54, focus: 10, shake: .8 }),
    breaks: (S, k, t, m, e, u) => ({ from: on(S, m * lerp(10.5, 8.6, step(k, .15, .75)), lerp(-7.6, -11.8, step(k, .15, .75)), lerp(3.0, 3.6, k)), to: [m * lerp(.6, -.6, k), lerp(2.2, 1.6, k), -1.6], fov: 54, focus: 13, blur: .012, shake: 1.2 + 11 * hitAt(u, e + HIT) }) },
  ambush: { quiet: (S, k, t, m) => { const f = land(S) === 'valley' ? 30 : 23; return { from: on(S, m * lerp(f, f - 1.6, k), lerp(-7, -3, k), 2.1), to: [0, 0, lerp(3, 6, k)], fov: 50, focus: 12 }; },
    rush: (S, k, t, m, e, u) => ({ from: on(S, m * lerp(2.5, .6, k), lerp(47, 50, k), lerp(6.4, 4.6, glide(k))), to: [0, 1.6, 26], fov: 56, focus: 18, shake: 1 + 4 * hitAt(u, e + (land(S) === 'valley' ? 2.8 : 2)) }) },
  flight: { faces: (S, k, t, m) => ({ from: on(S, m * lerp(1.6, .4, k), lerp(23, 27, k), lerp(2.3, 2.9, k)), to: [0, 1.4, -12], fov: 50, focus: 12, shake: 1 }),
    panic: (S, k, t, m) => ({ from: on(S, -m * lerp(2.6, .8, k), lerp(20, 25.5, k), lerp(1.7, 3.2, k)), to: [0, 1.4, -10], fov: 54, focus: 9, shake: 1.6 }),
    above: (S, k, t, m) => ({ from: [m * lerp(24, 18, k), lerp(30, 36, glide(k)), lerp(46, 52, k)], to: [0, 0, lerp(2, 12, k)], fov: 46 }) },
  camp: { fires: (S, k, t, m) => ({ from: on(S, m * lerp(1.2, 2.4, k), lerp(8.6, 7.2, k), lerp(1.7, 2.1, k)), to: [m * lerp(3.6, 4.2, k), 1.5, 0], fov: 50, focus: 7 }),
    above: (S, k, t, m) => ({ from: [m * lerp(20, 15, k), lerp(25, 21, glide(k)), lerp(24, 20, k)], to: [0, 0, -15], fov: 48 }) },
  speech: { leader: (S, k, t, m, e, u, a) => ({ from: on(S, m * lerp(1.5, .7, k), lerp(5.4, 4.3, glide(k)), lerp(2.0, 2.25, k)), to: [0, S.height(0, 0) + (mounted(S, a) ? 2.55 : 1.6), 0], fov: mounted(S, a) ? 52 : 44, focus: 4.6 }),
    pair: (S, k, t, m, e, u, a) => ({ from: on(S, lerp(.9, .5, k), lerp(6.6, 5.6, glide(k)), lerp(1.9, 2.1, k)), to: [.55, S.height(0, 0) + (mounted(S, a) ? 2.0 : 1.45), 0], fov: mounted(S, a) ? 54 : 46, focus: 5.6 }),
    laugh: (S, k, ...now) => VIEWS.speech.leader(S, k, ...now),
    men: (S, k, t, m, e, u, a) => ({ from: on(S, m * lerp(2.0, 1.5, k), lerp(-5.4, -4.7, k), mounted(S, a) ? 4.3 : 3.0), to: [-m * .5, 1.9, 9], fov: 52, focus: 11 }),
    spy: (S, k, t, m, e, u, a) => ({ from: on(S, lerp(1.6, 1.2, k), lerp(6.6, 5.9, glide(k)), lerp(1.7, 1.8, k)), to: [mounted(S, a) ? .8 : .6, 1.7, .6], fov: 48, focus: 4.3 }) },
};
export const mounted = (S, a) => !!a.hero[0] && !!S.job.looks[S.job.units[a.hero[0]]].mount;
export const hitAt = (t, at) => t < at ? 0 : Math.exp(-(t - at) * 6);
Object.assign(VIEWS, PLACE_VIEWS);
const ALONE = { build: 1, close: 1, blocked: 1, shut: 1, yoke: 1, home: 1, guide: 1, spy: 1, deep: 1, thin: 1, hammer: 1, falls: 1, pair: 1, elephants: 1 }, alone = s => ALONE[s.view] || PLACE_ALONE.has(`${s.kind}.${s.view}`);      // views with a story of their own
const PLACE = { ...PLACE_MOMENT, march: { blocked: .3 }, clash: { run: .5, close: .6, hammer: .42, falls: .35 }, flank: { low: .45 }, siege: { breaks: .32 }, ambush: { rush: .16 } };      // the great moment: in which view, and how far through it
const MOOD = { ...PLACE_MOOD, camp: 'dusk', speech: 'dawn', ambush: 'haze', siege: 'haze' };
const extra = {
  ...PLACE_EXTRA,
  march: (e, view, k, u, len) => view === 'blocked' ? { stop: e, turn: e + .3 * len } : {}, camp: () => ({}), flight: (e, view) => ({ chased: view !== 'panic' }), clash: (e, view) => ['deep', 'thin'].includes(view) ? {} : view === 'close' ? { end: e } : { hit: e ?? -4 }, ambush: e => ({ rush: e ?? 1e6 }),
  flank: (e, view, k) => ({ hit: e ?? 1e6, ...(view === 'above' ? { arrow: .08 + 1.0 * k } : {}) }), siege: (e, view, k, u) => view === 'build' ? { rise: x => built(x, u) } : { breaks: e === undefined ? undefined : u - e },
  speech: (e, view, k) => ({ talk: view === 'leader' ? 1 : .6, laughs: view === 'laugh', cheers: view === 'laugh' ? .9 : view === 'men' ? smooth((k - .35) * 4) : 0 }),
};

const sidesOf = (S, s) => { const [a, b] = s.them ? [...teams(S)].reverse() : teams(S); return [s.who ? { ...a, hero: [s.who, ...a.hero.filter(k => k !== s.who)] } : a, b]; };
// `march.low, march.above, clash.run them storm 2`: view, then in any order whose picture it is, the light, and the sentence it starts with (its own place in the list if not said)
export function compose(spec, S) { // a main character's name instead of `them`: the picture belongs to him and his army
  const list = spec.split(',').map((part, i) => { const [name, ...words] = part.trim().split(/\s+/), [kind, view] = name.split('.'), n = words.find(w => /^[\d.]+$/.test(w)); return { kind, view, who: words.map(w => `_${w}`).find(w => w in S.job.leaders), light: words.find(w => /^[a-z]+$/.test(w) && w !== 'them' && !(`_${w}` in S.job.leaders)), say: n ? Math.floor(+n) : i, at: n ? +(+n % 1).toFixed(3) : 0, them: words.includes('them') }; }).map(s => s.who ? { ...s, them: !teams(S)[0].hero.includes(s.who) } : s);
  const seed = [...spec].reduce((n, c) => (n * 31 + c.charCodeAt(0)) % 9973, 7);
  return list.map((s, i) => {
    let first = i; while (first && !alone(s) && !alone(list[first - 1]) && list[first - 1].kind === s.kind && list[first - 1].them === s.them && list[first - 1].who === s.who) first--; const same = first < i, m = hash(seed, first, 3) < .5 ? -1 : 1;     // one story, more than one picture of it
    const clock = (S, seg) => { const shots = S.shotsOf(seg), t0 = shots[first].t0, j = list.findIndex((q, n) => n >= first && (n === first || !alone(s) && !alone(q)) && q.kind === s.kind && q.them === s.them && PLACE[s.kind]?.[q.view]), q = shots[j]; return { t0, e: j < 0 ? undefined : q.t0 + PLACE[s.kind][list[j].view] * (q.t1 - q.t0) - t0 }; };
    return { say: s.say, at: s.at, ...(same && s.kind !== 'ambush' ? { fly: .8 } : { whip: [(i % 2 ? -1 : 1) * .28, 0] }), mood: s.light || MOOD[s.kind] || 'day',
      camera(k, t, S, seg, now) { const { t0, e } = clock(S, seg); return VIEWS[s.kind][s.view](S, k, t, m, e, now - t0, sidesOf(S, s)[0]); },
      show(k, t, S, c) { const { t0, e } = clock(S, c.seg), u = c.t - t0, [a, b] = sidesOf(S, s); S.now = c.t; (act[`${s.kind}.${s.view}`] ?? act[s.view in act && ALONE[s.view] ? s.view : s.kind])(S, a, b, u, extra[s.kind]?.(e, s.view, k, u, c.len, S, a) ?? {}); if (s.kind === 'siege' && s.view === 'build') builders(S, a, u, m); } };
  });
}
export const reach = (x, u) => u * 4.5 - 4 - x, built = (x, u) => clamp(reach(x, u) / 3);      // the posts come out of the ground one after another
function builders(S, a, u, m = 1) { // they drive the posts in one after another; who is not on yet comes with the next one. The main character, if he is on foot, does the same work in the middle of the picture; if he rides, he shows them where
  const me = a.hero[0], digs = me && S.crowds[`digger ${a.n}`], mine = .4 * m, work = (name, x, r, o = {}) => { const z = -1.15, near = reach(x, u), k = clamp((near + 2.6) / 2.6), z0 = z - 3.2 * (1 - k); S.man(name, { x, z: z0, h: 0, r, speed: k > 0 && k < 1 ? 2.4 : 0, dist: 3.2 * k, fight: near > 1.1 ? 2 : 0, ...o }); if (near <= 1.1) return; const b = beat(r, S.w.shared.uTime.value), q = (b % 1 - .5) / .3; if (q > 0 && q < 1) S.puff(x, .3 + .3 * q, -.4, .3 + .7 * q, .35 * (1 - q), q, r); };
  for (let i = 0; i < 16; i++) { const x = -13 + i * 1.75 + .4 * hash(i, 1); if (!digs || Math.abs(x - mine) > 1.5) work(`worker ${a.n}`, x, hash(i, 2)); }
  if (digs) { S.crowds[`digger ${a.n}`].feel.set(-.3, .6, 1.2); work(`digger ${a.n}`, mine, .5, { same: true, keep: true, size: 1.12 }); }
  else { const at = -13 + 1.75 * clamp((u * 4.5 - 4 + 13) / 1.75, 0, 15); leader(S, a, { x: at + 1.3, z: -4.6, h: PI * .75 + .5 * Math.sin(u * 1.7), speed: at < 13 ? 2 : 0, dist: at }, [1, 1.1 + .25 * Math.sin(u * 5), 0, .3], [-.1, .9, 1.3]); }
  ranks(S, a, { cols: 24, rows: 3, dx: 1.5, dz: 1.8, seed: 41, flags: 36 }, m => ({ x: m.x, z: -17 - m.d, h: (m.h(1) - .5) * .4 }));
}

Object.assign(act, PLACE_ACTS);
export default { height, build, bareFor, reset, finish, scenes: {}, compose };
