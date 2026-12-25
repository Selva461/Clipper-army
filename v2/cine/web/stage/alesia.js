// Alesia, 52 BC: a town on a steep hill, a wall round it, a second wall behind the builders' backs, and a giant army outside that.
// Angles: 0 is south, where the giant army comes from. Rings in metres from the middle of the town. (Caesar 7.69, 7.72-74, 7.87-88)
import * as THREE from 'three';
import { TAU, polar, back, turnTo, beat, duel, jolt, keys, glide, clamp, lerp, smooth, hash, ribbon } from './stage.js';
import { THINGS, HIT, WIDE, box, cyl, afraid, chips, buildThings, fallDust } from './things.js';

const TOP = 21, FOOT = 45, RISE = 22, IN = 62, OUT = 88;            // the hill, the wall round the town, the wall against the giant army
const GATE = 1.75, HOLE = .035;                                      // where the riders leave; where the outer wall breaks
const rideR = k => lerp(OUT + 6, 190, smooth(k * 2.4)) - 26 * smooth((k - .84) / .16), LENGTH = 300;      // the long way round, outside everybody
const near = (a, b) => Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b)));

const NIGHT = { az: 28, el: 40, sun: [.95, 1.25, 1.9], sky: [.02, .04, .10], hor: [.07, .11, .19], amb: .95, fog: .0018, cloud: .4, expo: 1.9 };
const GOLD = { az: 236, el: 21, sun: [5.3, 4.0, 2.6], sky: [.14, .29, .62], hor: [1.0, .74, .50], amb: 1.25, fog: .0009, cloud: .5, expo: 1.18 };
const NOON = { az: 40, el: 40, sun: [5.0, 4.25, 3.2], sky: [.09, .30, .78], hor: [.66, .77, .86], amb: 1.2, fog: .0009, cloud: .45, expo: .98 };
const STORM = { az: 70, el: 24, sun: [4.3, 3.1, 2.1], sky: [.10, .13, .19], hor: [.62, .47, .34], amb: 1.05, fog: .0034, cloud: .95, expo: 1.06 };      // both walls attacked: dust and a dark sky, the sun just under the clouds
const BURST = { az: 12, el: 9, sun: [6.0, 4.1, 2.3], sky: [.16, .28, .56], hor: [1.15, .78, .46], amb: 1.15, fog: .0024, cloud: .6, expo: 1.1 };      // the riders come out of the low sun
const HIGHSUN = { ...GOLD, el: 38 };
const HEAT = { az: 62, el: 26, sun: [5.0, 3.9, 2.7], sky: [.15, .33, .68], hor: [.94, .80, .58], amb: 1.15, fog: .0016, cloud: .5, expo: 1.0 };

// ------------------------------------------------------------------ what stands there
function build(S) {
  buildThings(S);
  const wood = '#8a5f33', L = S.job.looks, red = '#e02b24';
  S.banners = S.kit([[cyl(.10, .14, 9, 6, 4.5), '#6b4726'], [box(2.6, 3.4, .08, 1.4, 6.9, 0), red], [box(2.0, .3, .12, 1.4, 6.9, 0), '#ffcf5a'], [new THREE.SphereGeometry(.3, 8, 6).translate(0, 9.1, 0), '#ffcf5a']], 420);
  S.standards = S.kit([[cyl(.05, .07, 6.4, 6, 3.2), '#5b3a1d'], [box(1.5, 2.1, .06, .8, 5.1, 0), '#2f6fe8', { vary: .25 }], [box(1.1, .22, .1, .8, 5.1, 0), '#f0e2ba']], 160);
  // the town: round huts under straw, a wall of pale stone, one tall blue flag
  const huts = S.kit([[cyl(1.75, 1.8, 1.7, 12, .85), '#d9c39a', { vary: .15 }], [new THREE.ConeGeometry(2.6, 2.7, 12).translate(0, 2.95, 0), '#c9973f', { vary: .25 }], [box(.8, 1.25, .2, 0, .62, 1.75), '#3b2616']], 40);
  huts.begin(); huts.place(0, S.height(0, 0), 0, 0, 1.7); for (const [n, r] of [[6, 7.4], [11, 13.6]]) for (let i = 0; i < n; i++) { const a = (i + .5 * hash(i, r)) / n * TAU, [x, z] = polar(a, r); huts.place(x, S.height(x, z), z, a, .88 + .22 * hash(i, 7)); } huts.end();
  const stone = S.kit([[box(1.75, 2.7, 1.1, 0, .85, 0), '#cbbd9c', { vary: .3 }], [box(.8, .7, 1.1, -.4, 2.5, 0), '#d6c9aa', { vary: .3 }]], 100);
  stone.begin(); const n = Math.round(TAU * TOP / 1.68); for (let i = 0; i < n; i++) { const a = i / n * TAU, [x, z] = polar(a, TOP - .4); if (near(a, 0) < .07) continue; stone.place(x, S.height(x, z) - .1, z, a); } stone.end();
  S.pole = S.many(cyl(.09, .13, 9, 6, 4.5), '#5b3a1d', 1); S.pole.setMatrixAt(0, new THREE.Matrix4().makeTranslation(0, S.height(0, 0) + 6.5, 0)); S.pole.count = 1;
  const cloth = new THREE.PlaneGeometry(5.2, 3, 16, 6).translate(2.7, 0, 0); S.flagU = { value: 0 };
  const fm = new THREE.MeshStandardMaterial({ color: '#2f6fe8', side: THREE.DoubleSide, roughness: .9 }); fm.onBeforeCompile = s => { s.uniforms.uT = S.flagU; s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed=position; transformed.z+=sin(position.x*1.5-uT*5.)*.13*position.x; transformed.y-=position.x*.07;'); };
  S.flag = new THREE.Mesh(cloth, fm); S.flag.position.set(0, S.height(0, 0) + 13.8, 0); S.flag.castShadow = true; S.group.add(S.flag);
  // a cart full of bread
  const wheel = (x, z) => [new THREE.CylinderGeometry(.62, .62, .14, 14).rotateZ(Math.PI / 2).translate(x, .62, z), '#4a2f18'];
  S.cart = S.kit([[box(1.7, .16, 2.9, 0, .95, 0), wood], [box(.12, .62, 2.9, .85, 1.3, 0), '#a3763f'], [box(.12, .62, 2.9, -.85, 1.3, 0), '#a3763f'], [box(1.7, .62, .12, 0, 1.3, -1.42), '#a3763f'], [box(.1, .1, 2.2, .5, .95, 2.3), '#6b4726'], [box(.1, .1, 2.2, -.5, .95, 2.3), '#6b4726'], wheel(.98, .55), wheel(-.98, .55), wheel(.98, -.8), wheel(-.98, -.8)], 6);
  S.bread = S.kit([[new THREE.SphereGeometry(.3, 10, 8).scale(1.25, .72, .9), '#dc9a3f', { vary: .35 }]], 160);
  // people
  S.crowd('roman', L.alesia_line, 1500); S.crowd('worker', { ...L.alesia_line, shield: null, weapon: 'mallet' }, 90); S.crowd('rider', { ...L.alesia_horse, armorColor: red, cloth: red }, 260); S.crowd('farmer', { ...L.alesia_rl, shield: null, weapon: null }, 80); S.crowd('caesar', L.caesar, 2);
  S.crowd('gaulA', L.alesia_relief, 5200); S.crowd('gaulB', L.alesia_rl, 5200); S.crowd('jumper', { ...L.alesia_rl, weapon: 'axe', beard: '#c9702a', hair: '#c9702a' }, 2);
  for (const [name, weapon] of [['chief', 'sword'], ['beaten', null]]) S.crowd(name, { ...L.vercingetorix, mount: undefined, shield: null, weapon }, 2);      // the leader of the town, before and after he gives up his sword
  S.sword = S.kit([[box(.075, .92, .025, 0, .62, 0), '#dfe6ee', { metal: .6, rough: .3, vary: 0 }], [box(.3, .06, .07, 0, .15, 0), '#ffc940'], [box(.055, .24, .055, 0, .02, 0), '#4a2f18']], 2);
  // the giant army, once and for all: who stands where
  S.host = []; for (let r = OUT + 5, row = 0; r < 226; r += 2.2, row++) { const n = Math.floor(2.7 * r / 1.95); for (let i = 0; i < n; i++) { const a = -1.35 + 2.7 * (i + .5) / n, arc = a * r, col = Math.floor((arc + 400) / 19), rank = Math.floor((r - OUT) / 27); if (((arc + 400) % 19) > 17.6 || ((r - OUT) % 27) > 25.4) continue; const j = S.host.length, e = hash(col, rank, 5); if (e < .10 && rank > 1) continue; S.host.push({ a: a + (hash(j, 1) - .5) * .9 / r, r: r + (hash(j, 2) - .5) * 1.1, look: hash(col, rank, 3) < .5 ? 'gaulA' : 'gaulB', q: hash(j, 4), late: hash(col, rank, 9) }); } }
  const pts = (a0, a1, r) => Array.from({ length: 34 }, (_, i) => polar(lerp(a0, a1, i / 33), typeof r === 'function' ? r(i / 33) : r));
  S.ride = ribbon(pts(GATE, .16, k => rideR(k)), 12, '#ffb400', S.height, .9);
  S.group.add(S.ride);
}
// nothing grows where the armies stand
const bare = (x, z) => Math.hypot(x, z) < 245 && !(z < -100 && Math.hypot(x, z) > 130);
const height = S => { const wave = (x, z) => (hash(Math.round(x * 3), Math.round(z * 3), 5) - .5) * .02;
  return (x, z) => { const r = Math.hypot(x, z), base = S.land(x, z) * lerp(.22, 1, smooth((r - 110) / 160)), k = 1 - smooth((r - TOP) / (FOOT - TOP)), a = Math.atan2(x, z), crag = k > 0 && k < 1 ? (.5 - Math.abs(k - .5)) * 1.6 * Math.sin(a * 13 + r * .5) : 0; return lerp(base, RISE, k) + 15 * smooth((r - OUT - 4) / 120) + crag + wave(x, z) * (k > .99 ? 0 : 1); }; };

const KITS = [...THINGS, 'cart', 'sword', 'bread', 'banners', 'standards'];
function reset(S) { for (const k of KITS) S[k].begin(); S.ride.visible = false; S.flag.material.color.set('#2f6fe8'); S.flag.position.y = S.height(0, 0) + 13.8; }
function finish(S, t) { for (const k of KITS) S[k].end(); S.flagU.value = t; S.ride.material.uniforms.uTime.value = t; for (let i = 0; i < 3; i++) { const [x, z] = polar(i * 2.1 + .4, 8); S.cloud(9, 6, t, () => [x, z, S.height(x, z) + 4.4], 3.2, .16, 60 + i); } }

// ------------------------------------------------------------------ pieces of picture
// a ring of posts. rise(a): how far out of the ground (0-1). breaks: seconds since the part at the hole gave way (it is pushed before that). gate: open there
function wall(S, R, rise, { breaks, gate, shake = 0, t = 0 } = {}) {
  const n = Math.round(TAU * R / .5), inward = R === OUT, m = Math.round(TAU * R / 2.05), b = Math.round(TAU * R / 4), w = Math.round(TAU * R / (inward ? 26 : 24.5));
  const open = a => gate !== undefined && near(a, gate) * R < 4.5 || breaks !== undefined && near(a, HOLE) * R < WIDE;
  if (breaks !== undefined) S.fall.play(breaks, d => { const a = HOLE + d / R, [x, z] = polar(a, R); return { x, z, turn: a }; }, (x, z) => S.height(x, z), S);
  for (let i = 0; i < n; i++) { const a = i / n * TAU, k = rise(a); if (k <= 0 || open(a)) continue; const [x, z] = polar(a, R), s = shake * smooth(1 - near(a, HOLE) * R / 9) * Math.sin(t * 31 + i) * .06; S.posts.place(x, S.height(x, z) + .75 - 4.6 * (1 - back(k)), z, a + (hash(i, 6) - .5) * .2, .94 + .1 * hash(i, 8), -s, (hash(i, 3) - .5) * .06, .93 + .16 * hash(i, 2)); }
  for (let i = 0; i < m; i++) { const a = (i + .5) / m * TAU, k = rise(a); if (k < .98 || open(a)) continue; const [x, z] = polar(a, R); S.rails.place(x, S.height(x, z) + .75, z, a + (inward ? 0 : Math.PI)); }
  for (let i = 0; i < b; i++) { const a = (i + .5) / b * TAU, k = rise(a); if (k <= 0 || gate !== undefined && near(a, gate) * R < 4.5) continue; const [x, z] = polar(a, R); S.banks.place(x, S.height(x, z) - 1.4 * (1 - smooth(k)), z, a, 1); }
  for (let i = 0; i < w; i++) { const a = (i + .5) / w * TAU, k = rise(a); if (k <= 0 || near(a, HOLE) * R < 12 && inward) continue; const [x, z] = polar(a, R);     // it stands astride the wall
    const q = clamp((k - .72) / .28), sit = k < 1 ? 1 - .2 * Math.sin(Math.PI * Math.min(1, q * 1.5)) * (1 - q) : 1; S.towers.place(x, S.height(x, z) - 10 * (1 - back(k)), z, a, 1, 0, 0, sit); if (q > 0 && q < 1) for (let j = 0; j < 8; j++) { const b = j / 8 * TAU; S.puff(x + Math.sin(b) * (1.8 + 2.6 * q), S.height(x, z) + .4 + q, z + Math.cos(b) * (1.8 + 2.6 * q), 1 + 2.4 * q, .5 * (1 - q), q, hash(i, j)); } }
}
function tents(S, k = 1, keep = () => true) { for (let i = 0; i < 74; i++) { const a = (i + .5) / 74 * TAU, r = 75 + 2.6 * (i % 2 ? 1 : -1); if (near(a, 0) < .3 || near(a, GATE) < .16 || !keep(a)) continue; const [x, z] = polar(a, r); if (k > 0) S.tents.place(x, S.height(x, z) - 3 * (1 - k), z, a + .3 * (hash(i, 5) - .5), 1.15); } }
function stakesRing(S, R, n, k = 1) { for (let i = 0; i < n; i++) { const a = (i + hash(i, 21)) / n * TAU, [x, z] = polar(a, R + (hash(i, 22) - .5) * 6.5); S.stakes.place(x, S.height(x, z) - .8 * (1 - k), z, a, 1, (R > 80 ? .5 : -.5)); } }
// Romans along a ring. face: 1 looks out, -1 looks in
function guards(S, R, n, face, { fight = 0, a0 = 0, a1 = TAU, seed = 0, keep, ...more } = {}) { for (let i = 0; i < n; i++) { const a = a0 + (i + .25 + .5 * hash(i, seed, 31)) / n * (a1 - a0), r = R + (hash(i, seed, 32) - .5) * 1.4; if (keep && !keep(a, i)) continue; const [x, z] = polar(a, r), f = typeof fight === 'function' ? fight(a, i) : fight; S.man('roman', { x, z, h: a + (face < 0 ? Math.PI : 0) + (hash(i, seed, 33) - .5) * .5, r: hash(i, seed, 34), fight: f, ...more }); } }
// the giant army. off: metres it still has to come. fight(m): 0-1. Everyone looks at the town
function host(S, { off = 0, speed = 0, dist = 0, thin = 1, fight, move, max = 226, plain } = {}) {
  for (let i = 0; i < S.host.length; i++) { const m = S.host[i]; if (thin < 1 && hash(i, 77) > thin || m.r > max) continue; const r = m.r + off * (1 + .25 * m.late); let [x, z] = polar(m.a, r), o = { x, z, h: m.a + Math.PI, r: m.q, dist, speed, fight: fight ? fight(m) : 0 }; if (move) { o = move(m, o, i); if (!o) continue; } S.man(m.look, o); if (i % 70 === 0 && !o.fall && !S.high && !plain) S.standards.place(o.x + .5, S.height(o.x, o.z), o.z, o.h + .35 * Math.sin(S.w.shared.uTime.value * 2.3 + i), 1, .05 * Math.sin(S.w.shared.uTime.value * 3 + i), .06 * Math.sin(S.w.shared.uTime.value * 1.7 + i)); }
}
// the town's warriors on the hill and below it. k: how far down they have come
function townsmen(S, k, { a0 = -1.5, a1 = 1.5, n = 420, speed = 0, dist = 0, fight = 0 } = {}) {
  for (let i = 0; i < n; i++) { const row = Math.floor(i / 60), a = a0 + (i % 60 + .5 + .6 * (hash(i, 41) - .5)) / 60 * (a1 - a0), r0 = 24 + row * 1.6, r1 = IN - 3.2 - row * 2.1, r = lerp(r0, r1, clamp(k * 1.25 - .25 * hash(i, 42))), [x, z] = polar(a, r), there = k * 1.25 - .25 * hash(i, 42) >= 1; S.man(i % 3 ? 'gaulB' : 'gaulA', { x, z, h: a + (hash(i, 43) - .5) * .4, r: hash(i, 44), speed: there ? 0 : speed, dist, fight: there && row < 2 ? fight : 0 }); }
}
function rampart(S, { a0 = 0, a1 = TAU, n = 70, throwAt = 0, t = 0 } = {}) { for (let i = 0; i < n; i++) { const a = a0 + (i + .5) / n * (a1 - a0), [x, z] = polar(a, TOP - 1.5); S.man(i % 2 ? 'gaulA' : 'gaulB', { x, z, up: 1.75, h: a, r: hash(i, 51), fight: throwAt * (hash(i, 52) < .6 ? 1 : 0) }); } }
function caesar(S, x, z, h, { speed = 0, dist = 0, pose = [0, 0, 0, 0], feel = [.25, .5, 1], size = 1.08, low = 0 } = {}) { const c = S.crowds.caesar; c.pose.set(...pose); c.feel.set(...feel); S.man('caesar', { x, z, h, speed, dist, size, low, r: .5, same: true, keep: true }); }
const behind = (S, seg) => S.cue(seg, 1, .69) - S.cue(seg, 1) + .12;      // when "and an army behind" is said, in seconds of its shot
const impact = (at, t) => t < at ? 0 : Math.exp(-(t - at) * 6);      // twelve frames of shaking
const s0 = (S, seg) => S.shotsOf(seg)[2].t0;                        // when the picture of the breaking wall starts
const circle = (c, r, a, y) => [c[0] + Math.sin(a) * r, y, c[1] + Math.cos(a) * r];
const UP = () => 1, SPOT = [0, 75], LONELY = 3.0627;                                  // where Caesar stands between his walls

// ------------------------------------------------------------------ the pictures, sentence by sentence
const scenes = {
  // You are Julius Caesar, with an army in front of you, and an army behind you. | How did you get here? | You only wanted one little town.
  hook: [
    { say: 0, mood: STORM, // once round Caesar: the town's army over his shoulder, then the giant one behind his back
      camera(k, t, S, seg) { const [turn, r, y, ty, f] = keys([[0, .32, 4.6, 2.7, 2.3, 46], [S.cue(seg, 0, .26), -.25, 5.0, 2.6, 2.4, 46], [S.cue(seg, 0, .34), -1.1, 5.4, 2.7, 2.9, 48], [S.cue(seg, 0, .46), -2.95, 6.6, 3.2, 3.9, 52], [S.cue(seg, 0, .64), -3.35, 7.8, 3.6, 4.6, 52], [S.cue(seg, 0, .95), -6.0, 8.6, 6.6, 2.6, 52], [S.cue(seg, 1), -6.4, 8.8, 7.2, 2.6, 52]], t); return { from: circle(SPOT, r, Math.PI + turn, y), to: circle(SPOT, 1.5, turn, ty), fov: f, focus: r, blur: .02, light: 60, shake: .5 }; },
      show(k, t, S, c) { trapped(S, c.t, { lean: 1 }); const start = volley(S, t); caesar(S, ...SPOT, turnTo(Math.PI + .5 * start, .25, smooth((c.t - S.cue(c.seg, 0, .74)) / .7)), { feel: [.4, .9, 1.4], pose: [0, -1.5, .4 * smooth((k - .5) * 4), 0], low: 1, speed: .55 + 1.5 * Math.abs(start), dist: .5 * Math.sin(t * 2.1) + 1.2 * start }); } },
    { say: 1, fly: .35, mood: STORM, // straight up into the sky: now you see it. Then everything runs backwards, down to one little town
      camera(k, t, S) { const u = k, [y, back0, ty, tz, f] = keys([[0, 7.2, -8.6, 2.6, 75, 52], [.10, 26, 10, 0, 72, 52], [.36, 330, 95, 0, 22, 52], [.58, 340, 100, 2, 16, 52], [1.12, 42, 74, RISE + 1, 0, 40]], u), a = lerp(0, .55, smooth(u)), z = lerp(75, 0, smooth(u * 3)); return { from: [Math.sin(a) * back0, y, z + Math.cos(a) * back0], to: [0, ty, lerp(tz, tz, u)], fov: f, blur: .004 }; },
      show(k, t, S, c) { const b = smooth((k - .50) / .28), inner = a => 1 - clamp(b * 1.5 - .25), outer = a => 1 - clamp(b * 2.2); if (b < .02) { trapped(S, c.t, { lean: 1 }); caesar(S, ...SPOT, .25); return; }
        wall(S, IN, inner); wall(S, OUT, outer); if (k > .7) storm(S, t - c.len + .4, c); tents(S, 1 - clamp(b * 1.6)); rampart(S); if (b < .95) { host(S, { off: 190 * b * b, speed: 4, dist: c.t * -4, thin: 1 - b * .6 }); guards(S, IN + 3, Math.round(190 * (1 - b)), -1); guards(S, OUT - 3, Math.round(260 * (1 - b)), 1); } } },
  ],
  // But the town sits on a steep hill. | You cannot just run up.
  hill: [
    { say: 0, fly: .9, mood: NOON, // from the foot of the hill, looking up
      camera(k, t, S) { const a = lerp(-.30, .02, k), [r, y] = [lerp(82, 72, k), lerp(10, 2.8, glide(k))]; const [x, z] = polar(a, r); return { from: [x, y, z], to: [0, lerp(17, 20, k), 0], fov: 46, blur: .006 }; },
      show(k, t, S, c) { rampart(S); storm(S, c.t + .4, c); } },
    { say: 1, fly: .7, mood: NOON, // they stand behind their shields, and then they run: down again
      camera(k, t, S) { const x = lerp(4.6, 2.4, k), z = lerp(47, 49, k); return { from: [x, S.height(x, z) + lerp(2.4, 1.9, k), z], to: [-1.0, S.height(-1, 36) + lerp(.8, .3, k), 36], fov: 52, focus: 8, blur: .03, shake: 1.2 + 2.5 * smooth((k - .4) / .6), light: 40 }; },
      show(k, t, S, c) { rampart(S, { a0: -.9, a1: .9, n: 40, throwAt: 1 }); storm(S, c.t + .4, c); } },
  ],
  // So you build a wall around it. | All the way around. | Now no food gets in. | But the wall is sixteen kilometres long. | You have too few Romans for that. | So you hide sharp sticks in the grass, like toy bricks on a dark floor.
  wall: [
    { say: 0, whip: [-.28, 0], mood: 'day', // post after post jumps out of the ground, faster than you can run
      camera(k, t, S) { const a = lerp(-.30, .16, k), [x, z] = polar(a, IN + lerp(12, 10.5, k)), [X, Z] = polar(a + .17, IN + .6); return { from: [x, S.height(x, z) + lerp(4.6, 3.6, k), z], to: [X, 2.0, Z], fov: 52, focus: 12, blur: .02, shake: .6, light: 45 }; },
      show(k, t, S, c) { const edge = lerp(-.17, .47, k), rise = a => clamp((edge - Math.atan2(Math.sin(a), Math.cos(a))) * 7); wall(S, IN, a => near(a, 0) > 1.3 ? 0 : rise(a)); rampart(S); builders(S, c.t, edge); } },
    { say: 1, fly: .8, mood: 'day', // and the same from high above: the ring closes
      camera(k, t, S) { const a = lerp(.05, 1.0, glide(k)), r = 100, [x, z] = polar(a, r); return { from: [x, lerp(185, 235, k), z], to: [0, 2, 0], fov: 50, blur: 0 }; },
      show(k, t, S, c) { const edge = lerp(.47, TAU + .4, clamp(t / Math.max(1, c.len - .35)) ** 1.15); wall(S, IN, a => clamp((edge - (a < 0 ? a + TAU : a)) * 5)); rampart(S); const low = t < .5; if (low) builders(S, c.t, .47); guards(S, IN + 4, 260, -1, { keep: a => a < edge && !(low && near(a, .25) < .42) });     // the men who build are there until we are high above them
        tents(S, 1, a => a < edge - .3); } },
    { say: 2, fly: .8, mood: 'day', // the bread stops here
      camera(k, t, S) { return { from: [lerp(10.6, 8.4, glide(k)), lerp(3.4, 2.4, k), IN + lerp(9.6, 9.0, k)], to: [0, 1.5, IN + lerp(4.6, 5.0, k)], fov: 52, focus: 11, blur: .035, shake: .5 + 2 * impact(.86, t), light: 34 }; },
      show(k, t, S, c) { wall(S, IN, UP); rampart(S); tents(S); bread(S, t, c); } },
    { say: 3, fly: .95, mood: NOON, // the wall goes on, and on, and on
      camera(k, t, S) { const a = lerp(.35, 2.643, Math.pow(k, 1.12)), y = lerp(5.4, 6.4, Math.sin(k * 5) * .5 + .5), [x, z] = polar(a, IN + 8.2), [X, Z] = polar(a + .34, IN + 1.5); return { from: [x, S.height(x, z) + y, z], to: [X, 2.4, Z], fov: 62, roll: -.12, blur: 0, light: 70 }; },
      show(k, t, S, c) { wall(S, IN, UP); rampart(S); tents(S); if (t < .6) { const [, , last, now] = S.shotsOf(c.seg); bread(S, now.t0 - last.t0 + t, { ...c, len: now.t0 - last.t0 }); } else guards(S, IN + 3, 26, -1); c.count = [16 * smooth(clamp((t - .35) / (c.len - .9))), smooth((t - .3) * 5) * smooth((c.len - t) * 6)];
        for (let i = 0; i < 9; i++) { const a = .85 + i * .21, [x, z] = polar(a, IN + 2.2 + 1.2 * hash(i, 3)); if (i % 3 === 0) for (let j = 0; j < 3; j++) { const [X, Z] = polar(a + j * .026, IN + 1.8); knock(S, X, Z, a + Math.PI, hash(i, j)); } else if (i % 3 === 1) { const A = a + t * 5.4 / (IN + 2.8), [X, Z] = polar(A, IN + 2.8); S.man('roman', { x: X, z: Z, h: A + Math.PI / 2, r: hash(i, 5), speed: 5.4, dist: t * 5.4 }); } else carry(S, a - t * .02, IN + 3.6, -1, t * 1.3, i); } } },
    { say: 4, fly: .82, mood: NOON, // and then one man, for all of that
      camera(k, t, S) { const a = LONELY, [d, y, ty, f] = keys([[0, 3.6, 1.75, 1.45, 44], [.42, 4.3, 2.0, 1.45, 44], [.68, 17, 9, 1.2, 46], [1, 58, 31, 1.5, 48]], k), [x, z] = polar(a - Math.min(.16, d * .004), IN + 3.1 + d * .9), [X, Z] = polar(a, IN + 3.1); return { from: [x, S.height(x, z) + y, z], to: [X, ty, Z], fov: f, focus: Math.hypot(d, y), blur: .02 * (1 - k), light: 30 + d * 1.6 }; },
      show(k, t, S, c) { wall(S, IN, UP); rampart(S); S.crowds.roman.feel.set(-.5, 1.1, 1.5); S.crowds.roman.pose.set(.35, 0, 0, 0); // he looks left, he looks right, and he starts to run, this way, no, that way
        for (let i = -4; i <= 4; i++) { // and so do the few others, each with far too much wall to himself
          const own = LONELY + i * .135, u = Math.max(0, t - 1.1 + .5 * hash(i, 5) * (i ? 1 : 0)), p = (u / .75) % 2, one = p < 1, q = one ? p : 2 - p, run = u > 0 ? smooth(q * 5) * smooth((1 - q) * 5) : 0, way = u > 0 ? 2.6 * smooth(q) : 0, a = own + way / (IN + 3.1), [x, z] = polar(a, IN + 3.1), look = Math.sin(t * 5.2 + i) * smooth(t * 4) * (1 - smooth(u * 6)); S.man('roman', { x, z, h: a + look + (one ? 1 : -1) * Math.PI / 2 * run, r: afraid(.4 + .1 * i), r2: .3 + .07 * i, speed: 5 * run, dist: 5.2 * smooth(q), size: 1.12 + .9 * smooth((k - .55) * 3) }); } } },
    { say: 5, whip: [0, -.22], mood: HEAT, // sharp sticks go into the grass
      camera(k, t, S) { const [x, z] = [lerp(3.4, -1.0, k), lerp(57.4, 55.6, k)]; return { from: [x, S.height(x, z) + lerp(2.6, 1.15, glide(k)), z], to: [x * .3 - .3, S.height(0, 51) + .55, 50.6], fov: 48, focus: 5.4, blur: .03, light: 26 }; },
      show(k, t, S, c) { wall(S, IN, UP); rampart(S); garden(S, a => back(clamp(t * 2.4 - a * 1.3)), true); planters(S, t); } },
    { say: 6, whip: [0, .2], mood: NIGHT, // one sharp stick, deep in the dark grass. We back away from it, and a whole line comes running through the dark and finds the others, one after the other
      camera(k, t, S) { const m = glide(clamp(t / 1.5)), q = clamp((t - 1) / 2.1), g = S.height(0, 54); return { from: [lerp(.25, lerp(1.6, .7, q), m), g + lerp(.3, lerp(1.05, 1.25, q), m), lerp(52.3 - .2 * k, lerp(55.4, 54.4, q), m)], to: [lerp(-.35, lerp(.2, .8, smooth(q * 1.4)), m), lerp(S.height(-.35, 50.9) + .42, S.height(0, 49) + 1.25, m), lerp(50.9, 49, m)], fov: 54, focus: lerp(1.5, 6, m), blur: .02, shake: .5 + .8 * clamp((t - 1) * 3) * clamp((1.95 - t) * 4), light: 26 }; },
      show(k, t, S, c) { garden(S, UP, false, 1.45); rampart(S); ouch(S, t - .97); } },
  ],
  // Then a giant army comes to save the town. | So you build another wall, behind your back.
  army: [
    { say: 0, whip: [0, .22], mood: HEAT, // over the shoulders of the men on the wall: the whole horizon turns blue
      camera(k, t, S) { const x = lerp(-3.2, 1.2, k); return { from: [x, keys([[0, 4.0], [.4, 5.2], [1, 15]], k)[0], keys([[0, 64.4], [.4, 65], [1, 66]], k)[0]], to: [x * .3, keys([[0, 2.4], [.4, 4], [1, 5]], k)[0], keys([[0, 78], [.4, 110], [1, 128]], k)[0]], fov: 50, blur: .004 }; },
      show(k, t, S, c) { const o = 62 * (1 - smooth(k * 1.3)); wall(S, IN, UP); host(S, { off: o + 4, speed: 3.4, dist: t * 5 }); wake(S, c.t, o); const turn = smooth((t - .5) * 2); guards(S, 80, 60, 1, { a0: -.6, a1: .6, seed: 4 }); guards(S, 83, 60, 1, { a0: -.6, a1: .6, seed: 5 }); caesar(S, -1.6, 74, turnTo(Math.PI * .8, 0, turn), { feel: [.3, 1, 1.5] }); } },
    { say: 1, whip: [-.28, 0], mood: HEAT, // the second ring, between them and him
      camera(k, t, S) { const a = lerp(-.35, .25, k), r = keys([[0, 128], [1, 178]], k)[0], [x, z] = polar(a, r * .75); return { from: [x, lerp(62, 300, glide(k)), z + 14], to: [0, 2, lerp(74, 20, glide(k))], fov: 52, blur: 0 }; },
      show(k, t, S, c) { const e = clamp(t / Math.max(1, c.len - .5)); wall(S, IN, UP); wall(S, OUT, a => clamp((e * (Math.PI + .5) - near(a, 0)) * 4)); tents(S); rampart(S); host(S, { off: 8 - 6 * k, speed: 1, dist: t * 1.4 }); townsmen(S, smooth(k * 2 - 1), { n: 360, speed: 5, dist: t * 5 }); guards(S, IN + 3, 200, -1); guards(S, OUT - 3.2, 250, 1); } },
  ],
  // Now you are locked in, too. | And they attack from both sides. | The wall is breaking. | Man against man.
  trapped: [
    { say: 0, fly: .95, mood: STORM, // the corridor: a wall on the left, a wall on the right
      camera(k, t, S) { const a = lerp(-.40, -.10, k), [x, z] = polar(a, 74.5), [X, Z] = polar(a + .22, 75.5); return { from: [x, S.height(x, z) + lerp(12, 4.4, glide(k)), z], to: [X, lerp(1.5, 2.6, k), Z], fov: 62, focus: 14, blur: .01, shake: .4 }; },
      show(k, t, S, c) { trapped(S, c.t, { lean: .6 }); caesar(S, ...polar(.02, 75), -Math.PI / 2 + 1.1 * Math.sin(t * 2.4), { feel: [.3, .9, 1.4] }); } },
    { say: 1, fly: .7, mood: STORM, // from above: blue on both sides, a thin red ring in the middle
      camera(k, t, S) { const a = lerp(.25, -.12, k), [x, z] = polar(a, lerp(150, 118, k)); return { from: [x, lerp(74, 30, glide(k)), z], to: [0, 1, lerp(70, 74, k)], fov: 50, blur: 0, shake: .8 }; },
      show(k, t, S, c) { trapped(S, c.t, { lean: 1.2 }); caesar(S, ...SPOT, 0); } },
    { say: 1, at: .74, whip: [.28, 0], mood: STORM, // the posts bend, crack and come down on us, and they pour in
      camera(k, t, S, seg) { const u = t + s0(S, seg) - seg.cues[2][0], q = .4 * k + .6 * smooth((k - .15) / .6); return { from: [lerp(10.5, 8.6, q), lerp(3.0, 3.6, q), lerp(OUT - 7.6, OUT - 11.8, q)], to: [lerp(.6, .5, q), lerp(2.2, 1.5, q), OUT - 1.6], fov: 54, focus: 13, blur: .012, shake: 1.2 + 11 * impact(HIT, u) + 4 * impact(-1.1, u) + 5 * impact(-.5, u), light: 40 }; },
      show(k, t, S, c) { breach(S, c.t, c.t - S.cue(c.seg, 2), c); } },
    { say: 3, whip: [-.28, 0], mood: STORM, // in the hole itself, from the side: the wall on the right, the camp on the left, and between them two by two
      camera(k, t, S) { return { from: [lerp(10.0, 9.4, k), lerp(1.8, 1.5, k), MELEE + lerp(-.8, -.6, k)], to: [2, lerp(1.35, 1.0, k), MELEE + lerp(.35, -1.3, smooth((t - FELLED) / .5))], fov: 48, focus: 7.6, blur: .012, shake: 1.2 + 3.5 * jolt(t, .37, FELLED) + 7 * impact(FELLED, t), light: 40 }; },
      show(k, t, S, c) { melee(S, c.t, t, c.t - S.cue(c.seg, 2)); } },
  ],
  // So your riders go the long way around. | Now the enemy has an army in front, and an army behind. | They run. | You wanted one little town. | Now you have almost all of Gaul.
  riders: [
    { say: 0, whip: [-.28, 0], mood: GOLD, // out of the gate, right past us
      camera(k, t, S) { const o = polar(GATE - .055, OUT + lerp(18, 20, k)), T = polar(GATE + .012, OUT + 1); return { from: [o[0], S.height(...o) + 1.3 + 5.2 * smooth((k - .3) / .8), o[1]], to: [T[0], 1.9, T[1]], fov: 50, focus: 12, blur: .012, shake: .7, light: 40 }; },
      show(k, t, S, c) { trapped(S, c.t, { gate: GATE, depth: 165 }); riders(S, t * 13 + 14, 13, c.t); } },
    { say: 0, at: .5, fly: .7, mood: HIGHSUN, // the long way round, seen from the sky
      camera(k, t, S) { const a = lerp(1.25, .8, k), [x, z] = polar(a, 235); return { from: [x, lerp(225, 250, k), z], to: [polar(.9, 112)[0], 0, polar(.9, 112)[1]], fov: 56, blur: 0 }; },
      show(k, t, S, c) { trapped(S, c.t, { gate: GATE, depth: 165 }); riders(S, lerp(38, LENGTH - 8, k), 13, c.t, 1.25); S.ride.visible = true; S.ride.material.uniforms.uHead.value = clamp((lerp(38, LENGTH - 8, k) + 14) / LENGTH); S.ride.material.uniforms.uA.value = smooth(t * 4) * smooth((c.len - t) * 4); } },
    { say: 1, fly: .7, mood: BURST, // in the middle of the giant army: the wall in front ... and a quick turn of the head: hooves
      camera(k, t, S, seg) { const w = smooth((t - behind(S, seg) + .45) / .5), a = lerp(Math.PI + .12, .02, w) + .2 * (k - .5), x = lerp(1.5, 8, k), z = lerp(130, 121, w) - 4 * k * (1 - w), y = S.height(x, z) + lerp(lerp(5.2, 4.0, k), lerp(3.2, 4.2, k), w); return { from: [x, y, z], to: [x + Math.sin(a) * 28, lerp(3.4, S.height(x, 150) + 2.6, w), z + Math.cos(a) * 28], fov: 54, focus: 26, blur: .004, shake: 1.2, light: 60 }; },
      show(k, t, S, c) { charge(S, c.t, t - behind(S, c.seg) + 1.7); } },
    { say: 2, whip: [.28, 0], mood: GOLD, // and the whole army runs, right over us
      camera(k, t, S) { return { from: [lerp(-14, -11, k), S.height(-14, 160) + lerp(2.7, 3.3, k), lerp(157, 160, k)], to: [-3, 1.2, 118], fov: 50, focus: 14, blur: .02, shake: 2, light: 45 }; },
      show(k, t, S, c) { flight(S, c.t, t); } },
    { say: 3, whip: [-.24, 0], mood: GOLD, // the leader of the town comes out to him and throws his sword down
      camera(k, t, S) { const g = glide(k), out = smooth((k - .72) / .28); return { from: [lerp(2.1, 1.8, g), lerp(3.1, 5.6, out), lerp(78.6, 77.6, g) + 4 * out], to: [lerp(.1, 0, out), lerp(1.75, 5.2, out), lerp(65.6, 52, out)], fov: lerp(40, 48, out), focus: lerp(9, 12, out), blur: .014, light: 60 }; },
      show(k, t, S, c) { after(S, c.t); caesar(S, 0, 70, Math.PI, { feel: [.1, .5, 1], pose: [0, 0, 0, .3 * Math.sin(t * 2)] }); surrender(S, t); } },
    { say: 4, fly: .5, mood: GOLD, // ... and gets a whole country
      camera(k, t, S) { const u = smooth(k * 1.05), a = lerp(.12, .6, u), [y, r, ty, tz] = keys([[0, 6, 80, 8, 40], [.22, 30, 105, 8, 20], [.7, 175, 270, 2, 6], [1, 205, 300, 2, 4]], k); return { from: [Math.sin(a) * r, y, Math.cos(a) * r], to: [0, ty, tz], fov: lerp(48, 52, k), blur: 0 }; },
      show(k, t, S, c) { after(S, c.t); caesar(S, 0, 70, Math.PI); surrender(S, 9); const up = back((t - .42) / .4), down = smooth(t / .3); S.flag.material.color.set(t < .36 ? '#2f6fe8' : '#e02b24'); S.flag.position.y -= 7.4 * (t < .36 ? down : 1 - up); flags(S, t - .45); } },
  ],
};

// ------------------------------------------------------------------ crowded scenes used more than once
function trapped(S, t, { lean = 1, gate, depth } = {}) { // both walls under attack at once
  wall(S, IN, UP); wall(S, OUT, UP, { gate, shake: lean, t }); tents(S); rampart(S, { n: 40 });
  townsmen(S, 1, { fight: 1, n: 360 }); host(S, { max: depth, fight: m => m.r < OUT + 10 ? 1 : 0 }); torrent(S, t);
  for (let i = 0; i < 110; i++) { const s = i % 2 ? 1 : -1, a = ((hash(i, 81) * 2.4 + s * t * .055 + 9) % 2.4) - 1.2, r = 69 + 12 * hash(i, 82); if (near(a, 0) < .075 && Math.abs(r - 75) < 5) continue; const [x, z] = polar(a, r); S.man('roman', { x, z, h: a + s * Math.PI / 2, r: hash(i, 83), speed: 4.2, dist: t * 4.2 }); }     // the reserves run to wherever it is worst
  const post = gate === undefined ? undefined : a => near(a, gate) * OUT > 8;
  guards(S, IN + 2.6, 330, -1, { fight: a => near(a, 0) < 1.5 ? 1 : 0, seed: 1 }); guards(S, OUT - 2.8, 400, 1, { fight: a => near(a, 0) < 1.4 ? 1 : 0, seed: 2, keep: post }); guards(S, OUT - 5.4, 150, 1, { a0: -1.3, a1: 1.3, seed: 3 });
  // some climb the wall, some fall off it; spears in the air
  for (let i = 0; i < 34; i++) { const T = 2.4 + hash(i, 61), u = ((t + hash(i, 62) * 9) % T) / T, a = (hash(i, 63) - .5) * 2.4, [x, z] = polar(a, OUT + 1.1), up = u < .55 ? 2.9 * smooth(u / .55) : 2.9 * (1 - smooth((u - .6) / .12)), off = u > .58 ? 1.4 * smooth((u - .58) / .15) : 0; const [X, Z] = polar(a, OUT + 1.1 + off); S.man('gaulB', { x: X, z: Z, up, h: a + Math.PI, r: hash(i, 64), speed: u < .55 ? 2 : 0, dist: t * 2, fall: u > .58 ? clamp((u - .58) / .35) : 0, keep: false }); }
  for (let i = 0; i < 90; i++) { const T = 2.2, u = (t + hash(i, 65) * T) % T, a = (hash(i, 66) - .5) * 2.2, out = i % 2, p = polar(a, out ? OUT - 5 : OUT + 14 + 9 * hash(i, 67)), q = polar(a + .03, out ? OUT + 11 + 10 * hash(i, 67) : OUT - 6 - 8 * hash(i, 68)); S.shot([p[0], 2.2, p[1]], [q[0], S.height(...q) + .2, q[1]], u / 1.25, .22, 1.25); }
  S.cloud(60, 3.2, t, (j, c) => { const a = (hash(j, c, 1) - .5) * 2.2; return polar(a, OUT + 2 + 6 * hash(j, c, 2)); }, 3.0, .13, 1); S.cloud(30, 3.2, t, (j, c) => polar((hash(j, c, 3) - .5) * 2.4, IN - 3 * hash(j, c, 4)), 2.4, .12, 2);
}
function volley(S, t) { // the first second: spears come down all round Caesar, and his horse shies. Returns how far it turns away
  for (let i = 0; i < 16; i++) { const at = i === 0 ? .42 : .12 + 1.5 * hash(i, 91), a = i === 0 ? 2.45 : hash(i, 92) * TAU, r = i === 0 ? 1.75 : 2.3 + 4.5 * hash(i, 93), x = SPOT[0] + Math.sin(a) * r, z = SPOT[1] + Math.cos(a) * r, y = S.height(x, z);
    S.shot([x + 9 * (hash(i, 94) - .5), 7, z + 24], [x, y + .35, z], Math.min(1.4, 1 + (t - at) / .55), .10, 1.25); for (let j = 0; j < 4; j++) { const k = (t - at) / .7 - .1 * j; if (k > 0 && k < 1) S.puff(x + (hash(i, j, 1) - .5) * .5, y + .15 + .7 * k, z, .4 + 1.3 * k, .45 * (1 - k), k, hash(i, j)); } }
  for (let i = 0; i < 18; i++) { const at = .1 + 2.2 * hash(i, 95), a = (hash(i, 96) - .5) * .5, [x, z] = polar(a, OUT - .3), y = 1.6 + 2 * hash(i, 97); S.shot([x + 3 * (hash(i, 98) - .5), y + 1, IN + 6], [x, y, z], Math.min(1, (t - at) / .3), .03, 1.1); }      // the town's arrows go into the wood behind him
  const u = t - .42; return u > 0 ? Math.exp(-u * 2.2) * Math.sin(Math.min(1, u * 5) * Math.PI / 2) : 0;
}
function torrent(S, t) { for (let i = 0; i < 230; i++) { const T = 7.2, u = ((t + hash(i, 71) * T) % T) / T, a = (hash(i, 72) - .5) * 2.3, r = lerp(TOP + .5, IN - 7, u), [x, z] = polar(a, r); S.man(i % 2 ? 'gaulA' : 'gaulB', { x, z, h: a, r: hash(i, 73), speed: 5, dist: u * T * 5 }); } }     // the town's men pour down the hill
function flags(S, t) { for (let i = 0; i < 400; i++) { const r = 100 + 620 * Math.pow(hash(i, 1), .8), a = i * 2.39996, k = clamp((t - .35 - r / 330) * 2.5), [x, z] = polar(a, r); if (k > 0) S.banners.place(x, S.height(x, z), z, .5 + .5 * Math.sin(t * 2 + i) * .3, (.8 + r / 170) * back(k)); } }     // his flags go up over the whole country
// The hill wins without touching most of them: they run, the slope takes their speed, they stop behind their shields under the spears, and then they run back down, the first ones into the next
function climbers(S) {
  return S.climb ??= Array.from({ length: 240 }, (_, i) => {
    const row = Math.floor(i / 34), a = (i % 34 / 33 - .5) * 1.25 + (hash(i, 1) - .5) * .04, late = row * .3 + hash(i, 2) * .25, top = lerp(29, 33, hash(i, 3)) + row * 1.7;
    return { a, late, top, turn: 3.4 + .12 * row + .55 * hash(i, 12) ** 2 };
  });
}
function storm(S, t, c) { // t: 0 when the first men reach the slope
  climbers(S).forEach(({ a, late, top, turn }, i) => {
    const far = 64 - top, up = u => far * (1 - Math.exp(-Math.max(0, u) * 8.6 / far * (1 + .5 * clamp(u / 2.6)))), u = t - late + 1.9, gone = up(u), v = (up(u + .04) - up(u - .04)) / .08;
    const f = t - turn, down = f > .2 ? 7.2 * ((f - .2) - .35 * (1 - Math.exp(-(f - .2) / .35))) : 0, r = 64 - gone + down, fast = down ? 7.2 * (1 - Math.exp(-(f - .2) / .35)) : 0;
    const [x, z] = polar(a, r), brave = smooth((1.6 - v) / 1.2) * (1 - smooth(f * 6)), h = turnTo(a + Math.PI, a + (hash(i, 16) - .5) * .5, smooth(f / .32));
    S.man('roman', { x, z, h, r: i % 3 ? afraid(hash(i, 4)) : hash(i, 4), speed: down ? fast : v > .5 ? v : 0, dist: gone + down, fight: brave * .9 });
    if (down) for (let j = 0; j < 2; j++) { const k = (f * 2.4 + j * .5 + hash(i, 8)) % 1; S.puff(x - Math.sin(a) * 1.4 * k, S.height(x, z) + .12 + .4 * k, z - Math.cos(a) * 1.4 * k, .4 + 1.5 * k, .3 * (1 - k) * smooth(f * 2), k, hash(i, j)); } });     // heels in the dry slope
  for (let i = 0; i < 70; i++) { const T = 1.5, u = (t + 20 + hash(i, 7) * T) % T, n = Math.floor((t + 20 + hash(i, 7) * T) / T), a = (hash(i, n, 8) - .5) * 1.0, p = polar(a, TOP - 1), q = polar(a + .04 * (hash(i, 9) - .5), 27 + 11 * hash(i, n, 10)), k = u / .85; S.shot([p[0], RISE + 3, p[1]], [q[0], S.height(...q) + .25, q[1]], Math.min(1, k), .12, 1.15); if (k > 1) { const g = (k - 1) / .7; if (g < 1) S.puff(q[0], S.height(...q) + .2 + .4 * g, q[1], .4 + 1.0 * g, .35 * (1 - g), g, hash(i, 3)); } }
  S.cloud(30, 2.2, t + 20, (j, n) => polar((hash(j, n, 1) - .5) * .9, 32 + 14 * hash(j, n, 2)), 2.2, .12, 5);
}
const STRUCK = [-.22, .92, 1.18];      // where a mallet lands: to his left, up, in front of him
function knock(S, x, z, h, r, size = 1) { // a man drives a stake in: it stands exactly where his mallet lands, goes down a little with every blow, and the dust jumps
  const n = beat(r, S.w.shared.uTime.value) - .5, hits = Math.floor(n) - Math.floor(beat(r, S.seg.clock) - .5), since = (n - Math.floor(n)) / (.5 + .22 * r) / 1.5, [a, up, b] = STRUCK.map(v => v * size), X = x + Math.cos(h) * a + Math.sin(h) * b, Z = z - Math.sin(h) * a + Math.cos(h) * b, y = S.height(x, z);
  S.man('worker', { x, z, h, r, fight: 2, size }); S.pegs.place(X, y + up + .05 * Math.max(0, 2 - hits) + .02 * Math.exp(-since * 14) * Math.sin(since * 90), Z, h, 1);
  if (hits > 0) for (let j = 0; j < 4; j++) { const k = since / .45, q = j * 1.6 + r * 9; if (k < 1) S.puff(X + Math.sin(q) * .4 * k, y + up + .1 + .25 * k * (1 - k), Z + Math.cos(q) * .4 * k, .12 + .4 * k, .5 * (1 - k), k, hash(j, 7)); }
}
function carry(S, a, R, way, dist, i) { // two men with a trunk on their shoulders. way: 1 with the angle, -1 against it
  for (const j of [-1, 1]) { const b = a + j * 1.15 / R, [x, z] = polar(b, R); S.man('worker', { x, z, h: b + way * Math.PI / 2, r: hash(i, j, 5), speed: 1.3, dist, size: 1.05 }); }
  const [x, z] = polar(a, R - .3), y = S.height(x, z) + 1.4 + .03 * Math.sin(dist * 9); S.posts.place(x - way * 1.75 * Math.cos(a), y, z + way * 1.75 * Math.sin(a), a + way * Math.PI / 2, .72, Math.PI / 2, 0, .95);
}
function builders(S, t, edge) { // a row of men knock the new posts in, and behind them the next trunks come
  for (let i = 0; i < 17; i++) { const a = edge - .10 + i * .022 - .12, [x, z] = polar(a, IN + 1.75 + .2 * (i % 2)); knock(S, x, z, a + Math.PI + (i % 2 ? .25 : -.2), .06 + i * .055); }
  for (let i = 0; i < 13; i++) { const a = -.62 + i * .075 + t * 1.9 / (IN + 4), R = IN + 3.1 + 1.3 * (i % 3); if (a > edge - .02) continue; carry(S, a, R, 1, t * 1.9, i); }
  for (let j = 0; j < 14; j++) { const a = edge - .02 - j * .012, [x, z] = polar(a, IN + .5), k = j / 14; S.puff(x, S.height(x, z) + .4, z, .7 + 1.5 * k, .32 * (1 - k), k, hash(j, 1)); }
}
function bread(S, t, c) { // a farmer's cart comes to the wall. Two Romans step into its way, shield to shield; it stops, and they shove it back
  cart(S, t, c); guards(S, IN + 3, 150, -1, { keep: a => near(a, 0) > .07 });
  for (const q of [-1, 1]) { const go = smooth(t / .62), x = q * lerp(2.9, .62, go), push = shove(t), z = IN + lerp(1.5, 2.0, go) - .10 * Math.exp(-(((t - .92) / .07) ** 2)) - .22 * smooth((t - .92) / .14) * (1 - smooth(push * 4)) + push; S.man('roman', { x, z, h: turnTo(-q * Math.PI / 2, -q * .08, smooth((t - .4) / .22)), r: q < 0 ? .2 : .7, size: 1.1, speed: Math.max(4.4 * (1 - smooth((t - .45) / .2)), 1.9 * smooth((t - SHOVE) * 6) * (1 - smooth((t - SHOVE - .95) / .3))), dist: 2.3 * go + 1.4 * push, low: -.62 * smooth((t - .62) / .2) * (1 - smooth((t - SHOVE - 1.05) / .3)) }); }
}
const SHOVE = 1.0, shove = t => 2.1 * smooth((t - SHOVE) / 1.2);      // the two Romans put their shoulders behind their shields and send the cart back where it came from
function cart(S, t, c) {
  const stop = .86, u = t - stop, z0 = IN + 5.0 + 5.6 * (1 - Math.min(1, t / stop)) ** 1.7, shoved = Math.max(0, t - SHOVE), away = shove(t), rock = u < -.3 ? 0 : u < 0 ? .085 * smooth((u + .3) / .3) : .085 * Math.cos(u * 13) * Math.exp(-u * 5.5) - .1 * Math.sin(Math.PI * clamp(shoved / .5)), z = z0 + away, y = S.height(0, z);      // the load wants to go on: nose down, back, and still
  S.cart.place(0, y, z - .05 * Math.sin(Math.min(1, Math.max(0, u) * 5) * Math.PI), Math.PI, 1, rock);
  for (let i = 0; i < 44; i++) { const x = (hash(i, 1) - .5) * 1.2, back = (hash(i, 2) - .5) * 2.2, layer = Math.floor(i / 15), slip = .16 * (.4 + layer * .5) * smooth((u + .2) / .25); S.bread.place(x, y + 1.18 + .24 * layer + (back - slip) * Math.sin(rock), z + back - slip, i, 1); }
  { const slide = .85 * smooth((shoved - .02) / .2), w = Math.max(0, shoved - .14), land = .58, T = Math.min(w, land), roll = Math.max(0, w - land), out = 1.3 * T + .7 * (1 - Math.exp(-roll * 2.6)), hop = roll > 0 && roll < .16 ? .10 * Math.sin(Math.PI * roll / .16) : 0, X = .25 + slide + out, Z = z0 + shove(SHOVE + Math.min(shoved, .14)) - .45 - .15 * slide + .35 * out;
    S.bread.place(X, S.height(X, Z) + .2 + Math.max(0, 1.72 - 9.8 * T * T / 2) + hop, Z, .4, 1, 0, -.45 * slide - out / .22); }      // one loaf falls off
  for (let j = 0; j < 12; j++) { const k = (t - stop + .32 - .05 * (j % 4) - .05 * hash(j, 1)) / .8; if (k > 0 && k < 1) S.puff((j % 2 ? .85 : -.85) + .5 * (hash(j, 2) - .5), y + .12 + .4 * k, z + .2 - .8 * k * hash(j, 3), .4 + 1.3 * Math.sqrt(k), .38 * (1 - k) ** 1.5, k, hash(j, 4)); }      // from under the wheels
  const no = smooth((t - .95) / .3); S.crowds.farmer.feel.set(-.6 * no, .9 * no, .6 * no); S.crowds.farmer.pose.set(.9 * no, .55 * no, .9 * no, .5 * no);
  for (const q of [-1, 1]) { const back = Math.max(0, t - SHOVE - .05), gone = shove(t) + .25 * smooth(back * 3), v = 2.9 * smooth(back * 5) * (1 - smooth((back - .9) * 4)); S.man('farmer', { x: q * (.55 + .35 * smooth(back * 3)), z: z0 + 2.02 + .12 * smooth(u * 5) + gone, h: Math.PI - q * .25 * no, r: afraid(q < 0 ? .31 : .77), speed: t < stop ? 5.2 * (1 - (t / stop) ** 3) : v > .4 ? v * .6 : 0, dist: t < SHOVE ? -z0 * 1.2 : -(z0 * 1.2 + gone), low: t < 1.0 ? 1 : 0 }); }      // they stumble backwards with it, and beg
}
const PLANT = Array.from({ length: 7 }, (_, i) => [-4.8 + i * 1.7, 48.2 + 1.2 * hash(i, 1)]);
function garden(S, k, men = false, tall = 1) { // the ground between the wall and the hill, in front of the camera
  for (let i = 0; i < 230; i++) { const x = (hash(i, 1) - .5) * 15, z = 46.8 + 7.6 * hash(i, 2), u = k((x + 7.5) / 15); if (Math.abs(x + .35) < .22 && Math.abs(z - 50.6) < .3 || u <= 0 || men && PLANT.some(([X, Z]) => Math.abs(x - X) < .55 && z < Z + 1.7 && z > Z - 1.2)) continue; S.stakes.place(x, S.height(x, z) - .75 * (1 - u) - .12, z, i, tall > 1 ? .56 : .9, -.42 + .2 * hash(i, 3), .3 * (hash(i, 4) - .5)); }
  S.stakes.place(-.35, S.height(-.35, 50.9) - .12, 50.9, 0, tall > 1 ? .72 : .9, -.25);
  for (let i = 0; i < 1500; i++) { const x = (hash(i, 5) - .5) * 17, z = 45.6 + 9.4 * Math.sqrt(hash(i, 6)), c = S.w.camera.position; if (Math.hypot(x - c.x, z - c.z) < 2.6 || Math.hypot(x + .35, z - 51.2) < .75) continue; S.tufts.place(x, S.height(x, z) - .03, z, i, tall * (.55 + .45 * hash(i, 7)), .08 * Math.sin(i + S.w.shared.uTime.value * 1.8)); }
}
function planters(S, t) { for (let i = 0; i < 7; i++) { const [x, z] = PLANT[i]; knock(S, x, z, .2 + .6 * (hash(i, 2) - .5), striker(S.w.shared.uTime.value - t - [0, .8, .35, 1.2, .55, .15, .95][i])); } }     // each at his own moment: the raters saw them strike together
const LINE = Array.from({ length: 15 }, (_, i) => ({ x: (i - 7) * .82 + .3 * (hash(i, 31) - .5) + .4 * Math.sign(i - 8), back: 1.5 * hash(i, 32) + .12 * Math.abs(i - 7), r: afraid([.02, .16, .26, .54, .61, .78][i % 6]), when: .16 + .11 * Math.abs(i - 6) + .1 * hash(i, 33) }));
const LEFT = 8, SEES = .62;      // who is still standing at the end, and when he notices
function ouch(S, t) { // a whole line comes running through the dark. One after the other finds a stick and is gone in the pit it stands in, until only one is left. Then he steps on one himself, hops with pain, and limps home
  for (const n of ['gaulA', 'gaulB']) S.crowds[n].feel.set(0, 1.1, 0); { const hurt = smooth((t - SEES) / .12); S.crowds.jumper.feel.set(-hurt, 1.2, hurt); S.crowds.jumper.pose.set(hurt, .55 * hurt, .9 * hurt, .4 * hurt); }     // he throws up his arms and screams
  LINE.forEach(({ x, back, r, when }, i) => {
    const v = 3.6, last = i === LEFT, stop = last ? SEES : when, go = v * (Math.min(t, stop) + (t > stop ? .16 * (1 - Math.exp(-(t - stop) / .16)) : 0)), f = last ? 0 : clamp((t - when) / .95), drop = last ? 0 : Math.max(0, t - when - .14), home = last ? Math.max(0, t - SEES - .8) : 0, away = 4.8 * Math.max(0, home - .15 * (1 - Math.exp(-home / .15))), ow = last ? t - SEES : -1, hop = ow > 0 ? .95 * Math.abs(Math.sin(ow * 7.85)) * Math.exp(-ow * .9) : 0, look = ow > 0 ? .35 * Math.sin(ow * 19) * Math.exp(-ow * 3) : 0, z = 47.0 - back + go - away;
    S.man(last ? 'jumper' : i % 2 ? 'gaulA' : 'gaulB', { x, z, h: last ? look + Math.PI * smooth(home * 4) : .25 * (hash(i, 34) - .5), r, speed: t < stop ? v : away > .1 ? 4.8 : 0, dist: go + away, fall: f, up: last ? hop : -.5 * smooth((t - when) / .2) - Math.min(2.1, 5.5 * drop * drop), size: last ? 1.06 : 1 });
    for (let j = 0; j < 7 && !last; j++) { const k = (t - when - .46 - .02 * j) / (.45 + .3 * hash(i, j, 6)), a = hash(i, j, 4) * TAU, out = .9 * (1 - (1 - k) ** 2.2); if (k > 0 && k < 1) S.puff(x + Math.sin(a) * out, S.height(x, z) + .15 + .5 * hash(i, j, 5) * k, z + .5 + Math.cos(a) * out, .25 + .9 * Math.sqrt(k), .4 * (1 - k) ** 1.4, k, hash(i, j)); }      // where he lands
  });
}
function wake(S, t, off) { S.cloud(110, 4, t, (j, c) => polar((hash(j, c, 1) - .5) * 2.5, 112 + off + 60 * hash(j, c, 2)), 7, .13, 3); }
// who he must be for his blow from above to land at the second `at` of the clock
const striker = at => { const T = Math.round(at * 100) / 100; for (let r = .2; r < .4; r += .0005) if (Math.abs(beat(r, T) % 1 - .5) < .02) return r; return .3; };
const BLOW = 1.62, FIRST = 9;      // the first Gaul through the hole jumps at this Roman, and his blow lands now
const UNDER = 7, BESIDE = 8;      // a post comes down where the first of them ran, so he starts sooner; one rolls to a halt where the other stood, so he goes further back
function firstBlow(S, u, x) { // u: seconds since the wall gave way
  const from = OUT + .5, to = OUT - 5.2, k = clamp((u - BLOW + .95) / .95), z = lerp(from, to, k), leap = clamp((u - BLOW + .36) / .36), w = u - BLOW; if (u < BLOW - .95) return;
  S.crowds.jumper.feel.set(-1, 1.2, .8); S.crowds.jumper.pose.set(1, 0, 0, 0); S.man('jumper', { x: x + .12, z: z - .5 * smooth(w * 3), h: Math.PI, r: striker(S.w.shared.uTime.value - w), up: .62 * Math.sin(Math.PI * leap) * (leap < 1 ? 1 : 0), speed: w < 0 ? 6.4 : 0, dist: 6.4 * k, fight: u > BLOW - .6 ? 2 : 0, size: 1.2, keep: true });
  for (let j = 0; j < 12; j++) { const p = (w - .012 * (j % 4)) / (.35 + .25 * hash(j, 26)), a = j * 2.4; if (p > 0 && p < 1) S.puff(x + Math.sin(a) * .9 * p, 1.25 + (.7 * Math.cos(a) + .2) * p, to - .75 - .5 * p, .18 + .7 * p, .5 * (1 - p), p, hash(j, 27)); }
  chips(S, w, 9, x, to - .8, 1, 1);
}
const MELEE = OUT - 7, FELLED = 1.5;      // where they stand against each other, and when the Roman right in front of us goes down
function melee(S, clock, t, u) { // the wall is open: man against man in the gap
  wall(S, IN, UP); wall(S, OUT, UP, { breaks: u }); tents(S); const c = S.w.camera.position, clear = (x, z, far) => Math.hypot(x - c.x, z - c.z) > far;
  host(S, { move: (m, o, i) => { const x = Math.sin(m.a) * m.r; if (Math.abs(x) > 7.5 || m.r > 135) return o; const z = Math.max(MELEE + 2.6 + 5 * hash(i, 5), m.r - 14); return clear(x * .85, z, 4) ? { ...o, x: x * .85, z, h: Math.PI + (hash(i, 6) - .5) * .5, fight: z < MELEE + 4.5 ? 1 : 0 } : null; } });
  for (let i = 0; i < 120; i++) { const x = -26 + (i % 30) * 1.3 + .5 * hash(i, 31), z = MELEE - 2.9 - Math.floor(i / 30) * 1.6 - .8 * hash(i, 32) + .25 * Math.sin(clock * 1.3 + i); if (clear(x, z, 3.6)) S.man('roman', { x, z, h: (hash(i, 33) - .5) * .5, r: hash(i, 34) < .5 ? afraid(hash(i, 35)) : hash(i, 35), fight: i < 30 ? .7 : 0 }); }
  duel(S, 'gaulA', 'roman', { x: 2, z: MELEE, h: Math.PI, t, r: .37, ra: .23, rb: afraid(.7), end: FELLED, size: 1.12 });
  for (let i = 0; i < 18; i++) { const x = .2 - i * 1.5 + .4 * hash(i, 41), z = MELEE + (hash(i, 42) - .5) * 2.4; if (Math.abs(x - 2) < 2.4) continue; const us = hash(i, 43) < .5; duel(S, us ? 'roman' : i % 2 ? 'gaulA' : 'gaulB', us ? i % 2 ? 'gaulB' : 'gaulA' : 'roman', { x, z, h: (us ? 0 : Math.PI) + (hash(i, 44) - .5) * 1.2, t: clock, r: hash(i, 45), rb: hash(i, 46), end: i % 3 ? 1e6 : clock - t + .3 + 1.6 * hash(i, 47) }); }
  chips(S, u - .5, 34, HOLE * OUT, OUT - .8, 12, 1); S.cloud(26, 2.4, clock, (j, n) => [6 - 26 * hash(j, n, 1), MELEE + (hash(j, n, 2) - .4) * 6], 2.2, .13, 8);
  for (let i = 0; i < 12; i++) { const T = 2.0, v = (clock + hash(i, 65) * T) % T, x = (hash(i, 66) - .5) * 26; S.shot([x, 2.4, OUT + 16], [x * .8, .2, 80 + 5 * hash(i, 67)], v / 1.2, .2, 1.2); }
}
function breach(S, t, u, c) { // u: 0 when the posts give way. Before that the crowd behind them pushes, three times, harder and harder
  const slam = Math.max(0, u - HIT);
  const push = k => k > 0 && k < 1 ? Math.sin(Math.PI * k) ** 1.5 : 0, heave = .13 * push((u + 1.35) / .5) + .22 * push((u + .75) / .5) + .3 * smooth((u + .2) / .2) * (u < .8 ? 1 : 0);
  wall(S, IN, UP); wall(S, OUT, UP, { breaks: u }); tents(S);
  host(S, { fight: m => m.r < OUT + 10 ? 1 : 0, move: (m, o, i) => { const x = Math.sin(m.a) * m.r; if (Math.abs(x) > 7.5 || m.r > 135) return o; const start = .44 + (m.r - OUT - 5) * .02, v = 9.5, go = Math.max(0, u - start) * v, r = m.r - go; const hole = clamp((OUT + 7 - r) / 5), px = lerp(x, x * .72, hole) + (r < OUT - 6 ? Math.sign(x || 1) * (OUT - 6 - r) * .22 * hash(i, 3) : 0); const stop = OUT - 5.9 + 5.5 * hash(i, 5) ** 1.6 - 2.3 * smooth((u - 1.35) / .7), z = Math.max(stop, r); return { ...o, x: px, z, h: Math.PI + (hash(i, 6) - .5) * .4, speed: go > 0 && z > stop ? v : 0, dist: go, fight: z <= stop ? 1 : go > 0 ? 0 : o.fight }; } });
  guards(S, OUT - 2.8, 400, 1, { fight: 1, seed: 2, keep: a => near(a, HOLE) * OUT > 7.5 });
  for (let i = 0; i < 17; i++) { // they hold it with their shoulders; it gives, they run from under it, turn round, close up, and take the blow
    const row = Math.floor(i / 10), x0 = -6 + (i % 10) * 1.3 + .4 * (hash(i, 1) - .5) + row * .6, run = u + (i === UNDER ? .34 : .12) - .16 * hash(i, 2) - row * .12, line = OUT - 6.9 - row * 1.7 - (i === BESIDE ? .85 : 0), z0 = OUT - 1.25 - row * 1.5 - 2.4 * heave * smooth(1.15 - Math.abs(x0) / 9), went = run > 0 ? Math.min(1, run / .82) : 0, go = went * went * (1.7 - .7 * went), z = lerp(z0, line, go), x = lerp(x0, x0 * .92, go);
    const met = u - 1.72 - .12 * hash(i, 5) - .12 * row, turn = run <= 0 ? 0 : went < 1 ? smooth(run / .2) : 1 - smooth((run - .82) / .26), first = i === FIRST, falls = first || [2, 15].includes(i), f = first ? clamp((u - BLOW - .03) / .8) : falls ? clamp((met - .12 * hash(i, 6)) / .85) : 0, flung = first ? Math.max(0, u - BLOW) : 0;     // the first blow, once the Gauls are there, throws a few of them off their feet
    if (first) firstBlow(S, u, x); S.man('roman', { x: x - .5 * (1 - Math.exp(-flung * 6)), z: z - .8 * (1 - Math.exp(-flung * 6)) - (met > 0 && !first ? (falls ? 1.1 : .6) * (1 - Math.exp(-met * 5)) : 0), h: turnTo((hash(i, 3) - .5) * .3, Math.PI + (hash(i, 7) - .5) * .5, turn), r: afraid(falls ? [.19, .215, .31, .43][i % 4] : hash(i, 4)), speed: went > 0 && went < 1 ? 7 * smooth(run * 6) : 0, dist: (z0 - z) * (turn > .5 ? 1 : -1), fight: f > 0 ? 0 : run <= 0 ? .35 : smooth((run - .95) * 5), fall: f });
  }
  for (let j = 0; j < 24; j++) { const k = (slam - .55 - .25 * hash(j, 21)) / (.7 + .4 * hash(j, 22)); if (k > 0 && k < 1) S.puff(-6 + 13 * hash(j, 23), .2 + .5 * k, OUT - 7.5 - 3 * hash(j, 24), .5 + 1.6 * Math.sqrt(k), .4 * (1 - k) ** 1.5, k, hash(j, 25)); }      // from under their heels
  chips(S, u - .12, 26, HOLE * OUT, OUT - .4, 9, 1); chips(S, u - .5, 34, HOLE * OUT, OUT - .8, 12, 1);
  fallDust(S, u, [HOLE * OUT, OUT]);
  for (let i = 0; i < 16; i++) { const T = 2.0, v = (t + hash(i, 65) * T) % T, x = (hash(i, 66) - .5) * 26; S.shot([x, 2.4, OUT + 16], [x * .8, .2, 80 + 5 * hash(i, 67)], v / 1.2, .2, 1.2); }
}
const path = s => { const k = clamp(s / LENGTH), a = lerp(GATE, .16, k), r = rideR(k); return s < 0 ? polar(GATE, OUT + 6 + s) : polar(a, r); };
function riders(S, head, v, t, size = 1) { // two hundred horses on one long curve; `head`: how far the first has come
  for (let i = 0; i < 132; i++) { const lane = (i % 4 - 1.5) * 2.3 + (hash(i, 1) - .5) * .9, s = head - Math.floor(i / 4) * 3.5 - hash(i, 2) * 1.6 - 1; if (s < -26) continue; const p = path(s), q = path(s + 1.5), h = Math.atan2(q[0] - p[0], q[1] - p[1]), sq = s < 4 ? .62 : 1, x = p[0] + Math.cos(h) * lane * sq, z = p[1] - Math.sin(h) * lane * sq; S.man('rider', { x, z, h, r: hash(i, 3), speed: v, dist: s * 1.05, size }); if (i % 2) S.puff(x - Math.sin(h) * 1.6, S.height(x, z) + .5, z - Math.cos(h) * 1.6, 2.2 * size, .16, hash(i, 4), hash(i, 5)); }
}
function charge(S, t, u) { // the giant army from behind: riders come over the grass, blue men turn round
  trapped(S, t); for (const n of ['gaulA', 'gaulB']) S.crowds[n].cheer.value = .85 * smooth((1.5 - u) * 1.4); S.crowds.gaulA.begin();     // they shout at the wall, each in his own way, and the last ones are the first to hear something behind them
  S.crowds.gaulB.begin(); S.standards.begin(); townsmen(S, 1, { fight: 1, n: 240 });
  const START = 170, front = START - Math.max(0, u) * 15;     // where the first horses are
  host(S, { plain: u > 1.15, fight: m => m.r < OUT + 10 ? 1 : 0, move: (m, o, i) => { const x = o.x, z = o.z; if (z < 118) return o; const hitAt = (START - (z + 1.5)) / 15, d = u - hitAt - .1 * hash(i, 8), inWay = x > -31 && x < 46 && z > 124; if (z > 143 && x > -55 && x < 75) return null; const saw = smooth((u + .5 - 1.3 * hash(i, 7) - Math.max(0, 143 - z) / 38 * .5) * 3.4), mind = hash(i, 11), shakes = smooth(Math.sin(t * (1.1 + mind) + i * 2.4) * 3), press = mind < .45 ? 1 - saw : 0; o.h = turnTo(o.h + (hash(i, 12) - .5) * .5, 0, saw * (z > 120 ? 1 : 0)); if (u < 1.7) { o.fight = Math.max(mind > .7 ? 1 - .6 * saw : shakes * .9 * (1 - saw), .4 * saw) * smooth((1.7 - u) * 3); if (press) { o.speed = 1.4 * press; o.dist = t * 1.4; o.fight = 0; o.z -= 1.0 * u * press; } } if (inWay && d > 0) { const f = clamp(d / .85); if (hash(i, 9) < .72) { o.fall = f; o.x += (hash(i, 6) - .5) * 3 * f; o.z -= 3.4 * f; o.up = 1.0 * Math.sin(Math.PI * clamp(d / .55)); } else { o.z -= 5 * d; o.speed = 5; o.dist = 5 * d; o.h = Math.PI; } } return o; } });
  for (let i = 0; i < 140; i++) { const row = Math.floor(i / 35), x = -30 + (i % 35) * 2.15 + (hash(i, 1) - .5) * .8, z = Math.max(121 + row * 3 + 5 * hash(i, 5), front + row * 4.2 + hash(i, 2) * 2.4), moving = z > 121.5 + row * 3 + 5 * hash(i, 5); S.man('rider', { x, z, h: Math.PI + (hash(i, 6) - .5) * .12, r: hash(i, 3), speed: moving ? 14 : 0, dist: (START - z) * 1.05, fight: moving ? 0 : 1, size: 1.2 }); if (moving) S.puff(x, S.height(x, z) + .5, z + 2, 2.8, .20, hash(i, 4), hash(i, 7)); }
}
function flight(S, t, u) { // everybody runs away, past the camera, screaming
  S.crowds.gaulA.pose.set(1, .55, .8, 0); S.crowds.gaulB.pose.set(.7, 0, 0, 0);     // some with their arms in the air, the others with their heads down
  wall(S, IN, UP); wall(S, OUT, UP); tents(S); guards(S, OUT - 2.8, 300, 1, { seed: 2 }); rampart(S, { n: 40 });
  const eye = lerp(-14, -11, clamp(u / 1.35));
  for (let i = 0; i < 1150; i++) { // no ranks any more: fast ones and slow ones, each on his own crooked way, and a few who trip
    const q = hash(i, 9), v = 5.2 + 3.4 * hash(i, 2), z0 = 104 + 54 * hash(i, 3) ** (q < .85 ? 1.35 : .5), trip = hash(i, 5) < .07 ? 1.1 * hash(i, 6) : 9, w = Math.min(u, trip + .3), z = z0 + (w + .4) * v, x0 = -42 + 58 * hash(i, 1), side = x0 < -12 ? -1 : 1;
    const weave = .55 * Math.sin(z * .55 + i), by = Math.exp(-(((z - 158) / 5) ** 2)), wide = x0 + side * u * .9 + weave - eye, x = eye + (wide + Math.sign(wide || 1) * 2.1 * by * Math.exp(-Math.abs(wide) / 2.5)), h = side * .13 + .3 * Math.cos(z * .55 + i) + .25 * (hash(i, 4) - .5);
    const f = clamp((u - trip) / .8); S.man(i % 2 ? 'gaulA' : 'gaulB', { x, z, h, r: afraid(hash(i, 7)), speed: f ? 0 : v, dist: (w + 9) * v, fall: f, size: .9 + .2 * hash(i, 8) });
  }
  for (let i = 0; i < 70; i++) { const x = -34 + 62 * hash(i, 11), z = 99 + 14 * hash(i, 12) + u * 11.5; S.man('rider', { x, z, h: 0, r: hash(i, 13), speed: 12, dist: u * 12 + i }); S.puff(x, S.height(x, z) + .5, z - 2, 2.8, .2, hash(i, 14), hash(i, 15)); }
  S.cloud(60, 2.4, t, (j, c) => [-34 + 62 * hash(j, c, 1), 112 + 50 * hash(j, c, 2)], 3.4, .14, 7);
}
const THROWS = .85, LANDS = .75;      // he throws it high, so that everybody sees it fly
function surrender(S, t) { // t: seconds of the picture. He walks up to Caesar, throws his sword into the grass and bows
  const go = 2.2 * (1 - (1 - clamp(t / .9)) ** 1.6), x = .95, z = 64.1 + go, w = t - THROWS, gone = w > .08, name = gone ? 'beaten' : 'chief', c = S.crowds[name], bow = smooth((w - .7) / .5); c.pose.set(0, gone ? 1.1 * (1 - smooth((w - .3) / .4)) : 1.5 * smooth((t - .6) / .3), gone ? .5 * bow : 0, .5); c.feel.set(-1, .5, .3);
  S.man(name, { x, z, h: -.1, r: .5, same: true, keep: true, size: 1.12, speed: t < .8 ? 2.2 : 0, dist: go, low: gone && bow > 0 ? -.6 * bow : 0 });
  const k = clamp((w - .08) / LANDS), X = x + lerp(-.3, -.5, k), Z = z + lerp(.45, 1.7, k), y = S.height(X, Z); if (gone) S.sword.place(X, y + lerp(1.3, .07, k) + 3.4 * k * (1 - k), Z, .6, 1.25, lerp(-.4, 4.71 + 2 * Math.PI, k));
  for (let j = 0; j < 5; j++) { const p = (w - .08 - LANDS) / .4, g = j * 1.26; if (p > 0 && p < 1) S.puff(X + Math.sin(g) * .4 * p, y + .1 + .15 * p, Z + Math.cos(g) * .4 * p, .12 + .4 * p, .4 * (1 - p), p, hash(j, 9)); }
}
function after(S, t) { // the field is his
  wall(S, IN, UP); wall(S, OUT, UP); tents(S); S.crowds.roman.cheer.value = 1; guards(S, IN + 3, 230, -1, { seed: 1, keep: a => near(a, 0) > .05 }); guards(S, OUT - 3, 280, 1, { seed: 2 });
  for (let i = 0; i < 480; i++) { const c = i % 6, a0 = -.62 + c * .25, row = Math.floor(i / 6 / 10), col = Math.floor(i / 6) % 10, r = OUT + 8 + row * 2.4, a = a0 + (col - 4.5) * 1.8 / r, [x, z] = polar(a, r); S.man('roman', { x, z, h: a + Math.PI, r: hash(i, 3) }); }
  for (let i = 0; i < 90; i++) { const r = OUT + 50 + (i % 5) * 3, a = -.6 + i / 90 * 1.2, [x, z] = polar(a, r); S.man('rider', { x, z, h: a + Math.PI, r: hash(i, 5) }); }
  S.crowds.farmer.pose.set(0, .5, 0, 1.4); S.crowds.farmer.feel.set(-.6, .5, 0);
  for (let i = 0; i < 64; i++) { const [x, z] = polar(((hash(i, 2) - .5) * .3 + .1 * Math.sin(Math.floor(i / 4) * 2.4)) * smooth((i * .5 + (t - 9.7) * .9 + 3) / 14), 22 + i * .5 + 2.2 * hash(i, 3) + (t - 9.7) * .9); S.man('farmer', { x, z, h: .25 * (hash(i, 8) - .5), r: afraid(hash(i, 7)), speed: .9, dist: t * .9 + i, low: 1 }); }      // through one gate, and then in small groups down the hill, without a weapon, heads down
}

export default { height, build, bare, reset, finish, scenes };
