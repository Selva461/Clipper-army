// More ready scenes, for the stories that need a place or a thing of their own: rivers, city walls, wagons, long spears, charges on horses and elephants, bread, wells, signals.
// The same rules as in scenes.js: `a` is the army the picture belongs to, `b` its enemy, metres, `a` stands at z < 0 and looks towards +z.
import * as THREE from 'three';
import { TAU, back, turnTo, beat, clamp, lerp, smooth, hash, glide } from './stage.js';
import { box, cyl, afraid } from './things.js';
import { act, flame, ranks, flagOf, leader, wall, dust, fell, step, on, hitAt, built, half } from './scenes.js';

const PI = Math.PI, RIVER = -72, WADE = 8, SHORE = 62, CITY = 17, RING = -21;     // where the river runs, how far it reaches to each side, where the sea begins, where the city wall and the middle of the wagons are
export const PLACE_KITS = ['foam', 'wagons', 'loaves', 'wells', 'pits', 'pools', 'blaze', 'blocks', 'houses', 'earth', 'horns', 'wheels', 'drops', 'crates'];
export const LAND = { river: (x, z, y) => y - 2.1 * smooth((WADE - Math.abs(z - RIVER - 3 * Math.sin(x * .05))) / 5), coast: (x, z, y) => lerp(y, -3, smooth((z - SHORE) / 14)) };     // what the river and the sea make of the ground

const disc = (r, y) => new THREE.CylinderGeometry(r, r, .06, 18).translate(0, y, 0), wheel = (x, z, r = .55) => [new THREE.CylinderGeometry(r, r, .13, 14).rotateZ(PI / 2).translate(x, r, z), '#5a3a1f', { vary: .2 }], hub = (x, z, r = .55) => [new THREE.CylinderGeometry(.14, .14, .2, 8).rotateZ(PI / 2).translate(x, r, z), '#d2a566'];
export function buildPlaces(S) {
  const rock = '#b9a988', dark = '#1c140e', sea = '#2f8fa8';
  S.foam = S.kit([[new THREE.IcosahedronGeometry(.42, 1).scale(1, .42, 1), '#f2fbff', { vary: .08, shadow: false }]], 900); S.drops = S.kit([[new THREE.IcosahedronGeometry(.07, 0), '#dff4ff', { shadow: false }]], 260);
  S.wagons = S.kit([[box(1.7, .7, 3.4, 0, 1.15, 0), '#8a5a2f', { vary: .35 }], ...[-1, 0, 1].map(i => [new THREE.TorusGeometry(.95, .09, 6, 12, PI).translate(0, 1.4, i * 1.3), '#6b4726']), [new THREE.CylinderGeometry(.93, .93, 3.1, 14, 1, false, PI / 2, PI).rotateX(PI / 2).rotateZ(PI).scale(1, 1, 1).translate(0, 1.42, 0), '#e9dbb8', { vary: .25 }], ...[-.95, .95].flatMap(x => [-1.15, 1.15].flatMap(z => [wheel(x, z), hub(x, z)]))], 60);
  S.loaves = S.kit([[new THREE.SphereGeometry(.2, 12, 9).scale(1.35, .75, .95), '#dc9a3f', { vary: .3, flat: false }], ...[-.11, 0, .11].map(x => [box(.025, .03, .2, x, .14, 0), '#f4d79a'])], 200);
  S.wells = S.kit([[new THREE.CylinderGeometry(1.15, 1.25, .95, 14, 1, true).translate(0, .47, 0), rock, { vary: .1 }], [new THREE.TorusGeometry(1.12, .15, 6, 16).rotateX(PI / 2).translate(0, .95, 0), '#cdbd9c'], [disc(1.05, .72), sea, { rough: .15, vary: 0 }], [box(.13, 2.5, .13, 1.15, 1.25, 0), '#6b4726'], [box(.13, 2.5, .13, -1.15, 1.25, 0), '#6b4726'], [cyl(.09, .09, 2.6, 8).rotateZ(PI / 2).translate(0, 2.45, 0), '#8a5f33'], [cyl(.02, .02, .7, 4, 2.1), '#d8c59a'], [cyl(.24, .18, .36, 10, 1.6), '#8a5a2f']], 3);
  S.pits = S.kit([[disc(1.15, 0), dark, { vary: 0, shadow: false }], [new THREE.TorusGeometry(1.4, .34, 6, 16).rotateX(PI / 2).scale(1, .8, 1), '#c9a262', { vary: .2 }]], 12); S.pools = S.kit([[disc(1.12, 0), '#4cc4e0', { rough: .08, vary: 0, shadow: false }]], 120);
  S.blaze = S.kit(flame(1.4), 90); for (const m of S.blaze.meshes) { m.material.emissive.set(m.material.color); m.material.emissiveIntensity = 1; m.castShadow = false; }
  S.blocks = S.kit([[box(4.02, 8, 2.2, 0, 4, 0), '#c8a873', { vary: .12 }], [box(4.02, .5, 2.5, 0, 6.2, 0), '#a98853'], ...[-1.35, 0, 1.35].map(x => [box(.8, .9, .5, x, 8.4, -.85), '#d6b885'])], 60);
  S.houses = S.kit([[box(3.4, 3, 3.4, 0, 1.5, 0), '#e2cfa2', { vary: .25 }], [new THREE.ConeGeometry(3, 1.7, 4).rotateY(PI / 4).translate(0, 3.8, 0), '#b5522e', { vary: .3 }], [box(.8, 1.4, .1, 0, .7, -1.72), '#5b3a1d']], 90);
  S.earth = S.kit([[new THREE.IcosahedronGeometry(1.7, 1).scale(1.3, .95, 1.35), '#9a7142', { vary: .3 }]], 160); S.crates = S.kit([[box(.9, .7, .7, 0, .35, 0), '#a0733f', { vary: .3 }]], 40);
  S.horns = S.kit([[new THREE.CircleGeometry(.185, 12).translate(0, 0, 1.312), '#6e430d', { vary: 0 }], [new THREE.CylinderGeometry(.03, .035, .95, 8).rotateX(PI / 2).translate(0, 0, .55), '#ffc940', { metal: .5, rough: .35, vary: 0 }], [new THREE.CylinderGeometry(.2, .035, .32, 12).rotateX(-PI / 2).scale(1, 1, -1).translate(0, 0, 1.15), '#ffc940', { metal: .5, rough: .35, vary: 0 }]], 4); for (const m of S.horns.meshes) m.material.side = THREE.DoubleSide;
  S.wheels = S.kit([[new THREE.TorusGeometry(2.5, .13, 6, 26).rotateY(PI / 2).translate(-.5, 0, 0), '#6b4726'], [new THREE.TorusGeometry(2.5, .13, 6, 26).rotateY(PI / 2).translate(.5, 0, 0), '#6b4726'], ...Array.from({ length: 4 }, (_, i) => [box(.1, 5, .16).rotateX(i * PI / 4), '#8a5f33']), ...Array.from({ length: 10 }, (_, i) => [box(1.15, .5, .5, 0, 2.5, 0).rotateX(i * TAU / 10), i % 2 ? '#c98a3f' : '#b0742f']), [cyl(.16, .16, 1.9, 10).rotateZ(PI / 2), '#3d2a18']], 2);
  // water: one sheet that lies still in the river or the sea, and one that can rise
  const sheet = (w, d, color) => { const m = new THREE.MeshStandardMaterial({ color, roughness: .16, metalness: 0, envMapIntensity: .9 }); m.onBeforeCompile = s => { Object.assign(s.uniforms, S.w.skyU); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform sampler2D tNoise; uniform float uTime;').replace('#include <normal_fragment_maps>', 'vec3 a=texture2D(tNoise,vW.xz*.05+vec2(uTime*.035,uTime*.012)).rgb, b=texture2D(tNoise,vW.xz*.13-vec2(uTime*.05,uTime*.018)).gbr; normal=normalize(normal+(viewMatrix*vec4((a.r+b.r-1.)*.3,0.,(a.g+b.g-1.)*.3,0.)).xyz); diffuseColor.rgb*=.8+.55*smoothstep(.45,.75,a.g*.5+b.r*.5);'); };
    const o = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-PI / 2), m); o.receiveShadow = true; o.frustumCulled = false; o.visible = false; S.group.add(o); return o; };
  const land = S.job.set.land; S.tide = sheet(400, 200, '#2f8aa5'); S.still = land === 'river' ? sheet(900, 26, sea) : land === 'coast' ? sheet(4000, 3000, sea) : null;
  if (S.still) { S.still.position.set(0, -.42, land === 'river' ? RIVER : SHORE + 1504); S.still.visible = true; }
  for (const T of S.team) { const L = S.job.looks[S.job.units[T.foot[0]]]; S.crowd(`pick ${T.n}`, { ...L, mount: undefined, shield: null, weapon: 'axe' }, 60); S.crowd(`eater ${T.n}`, { ...L, mount: undefined, shield: null, weapon: null, helmet: undefined, plume: undefined }, 120); S.crowd(`horn ${T.n}`, { ...L, mount: undefined, shield: null, weapon: null }, 4); }
}
export const resetPlaces = S => { for (const k of PLACE_KITS) S[k].begin(); S.tide.visible = false; }, finishPlaces = S => { for (const k of PLACE_KITS) S[k].end(); };

const wet = (S, x, z, y, r, t) => { for (let j = 0; j < 3; j++) { const g = r * 9 + j * 2.1 + t * .6; S.foam.place(x + Math.sin(g) * .42, y, z + Math.cos(g) * .42, g, .5 + .22 * Math.sin(t * 3 + j * 2 + r * 20)); } };     // white water round somebody who stands in it
const splash = (S, x, y, z, u, n, r) => { for (let j = 0; j < n; j++) { const T = .75, k = (u / T + hash(j, r, 1)) % 1, a = hash(j, r, 2) * TAU, v = .5 + .9 * hash(j, r, 3); S.drops.place(x + Math.sin(a) * v * k, y + 3.2 * k * (1 - k), z + Math.cos(a) * v * k, a, 1 - .5 * k); } };
const flames = (S, x, z, t, s, i) => { const y = S.height(x, z); for (let j = 0; j < 3; j++) { const q = 1 + .22 * Math.sin(t * 12 + i * 3 + j * 2) + .12 * Math.sin(t * 21 + i + j); S.blaze.place(x + (j - 1) * .5 * s, y, z + .25 * (j % 2) * s, t * 2 + i + j, s * (.7 + .3 * hash(i, j)), .1 * Math.sin(t * 8 + i + j), 0, s * q * (.75 + .4 * hash(i, j, 2))); } };
const smoke = (S, x, z, t, s, i, n = 5) => { const y = S.height(x, z); for (let j = 0; j < n; j++) { const k = (t * .33 + j / n + hash(i, j)) % 1; S.puff(x + 2.4 * k * s, y + (1.4 + 6 * k) * s, z + .6 * k, (.8 + 3 * k) * s, .3 * Math.min(1, k * 5) * (1 - k), k, hash(i, j)); } };
const carts = (S, n, R, [X, Z], shape = 1) => { for (let i = 0; i < n; i++) { const g = (i + .5) / n * TAU, x = X + Math.sin(g) * R, z = Z + Math.cos(g) * R * shape; S.wagons.place(x, S.height(x, z), z, g + PI / 2 + .12 * (hash(i, 3) - .5), 1.12); } };
// where the hands of a man are who holds something (movement 8 in figures.js): how high, how far in front of him
const inHands = u => { const s = 1.2 * u, a = s + .25 * u; return [1.4 - .27 * Math.cos(s) + .255 * Math.sin(a), .045 + .27 * Math.sin(s) + .255 * Math.cos(a)]; };
const eat = (S, name, x, z, h, r, t, { bite = 1, size = 1, loaf = .95 } = {}) => { const chew = smooth(Math.sin(t * 1.7 + r * 30) * 2) * bite, part = .82 * chew, hand = inHands(part), up = (hand[0] + .1 * loaf) * size, d = (hand[1] + .04) * size; S.man(name, { x, z, h, r, size, same: true, keep: true, fight: 19 + part }); S.loaves.place(x + Math.sin(h) * d, S.height(x, z) + up, z + Math.cos(h) * d, h, loaf, -.4 * chew); };

export const PLACE_ACTS = {
  // `a` wades through a river that reaches up to the men's chests, and climbs out dripping and shaking with cold
  river(S, a, b, t) {
    const go = 9 + 1.15 * t, level = -.42, cold = (z, r, i) => z > RIVER + WADE - 1 ? .035 * Math.sin(t * 38 + i) : 0, afoot = m => { const z = RIVER - WADE - m.d + go, x = m.x + cold(z, m.r, m.i), dip = S.height(x, z) < level - .35; if (dip && !S.high) { wet(S, x, z, level + .02, m.r, t); if (m.i % 5 === 0) splash(S, x, level, z, t, 3, m.i); } return z > -46 ? null : { x, z, h: (m.h(1) - .5) * .3, r: afraid(m.r), speed: 1.15, dist: go }; };
    ranks(S, a, { cols: 15, rows: 26, dx: 1.45, dz: 1.75, seed: 51, flags: 26 }, afoot); leader(S, a, { x: 5.2, z: RIVER + WADE + 5.5, h: .8 + .2 * Math.sin(t) }, [1, 1.2 + .3 * Math.sin(t * 4), .3, .2], [.3, .6, 1.2]);
  },
  // `a` stands with its back to the river and cannot go any further back
  'river.trapped'(S, a, b, t) {
    leader(S, a, { x: 0, z: -40, h: .5 * Math.sin(t * 1.3) }, [0, 0, .4, .5 * Math.sin(t * 1.6)], [-.9, .8, 1.4]);
    ranks(S, a, { cols: 40, rows: 11, dx: 1.35, dz: 1.75, seed: 52, flags: 40 }, m => { const look = smooth(Math.sin(t * .8 + m.r * 30) * 4 - 2.4), z = -43.5 - m.d; return { x: m.x, z, h: turnTo((m.h(1) - .5) * .4, PI * (m.h(2) < .5 ? .8 : -.8), look), r: m.h(3) < .7 ? afraid(m.r) : m.r }; });
  },
  // high city walls that no horse can climb: `a` rides up to them and has to turn round, the men of `b` stand on top and shoot
  city(S, a, b, t) {
    city(S, b, t); const v = 9, off = m => Math.max(0, 30 + m.d * .5 - v * t - 8 * m.h(1));
    ranks(S, a, { cols: 20, rows: 7, dx: 2.3, dz: 3.2, horse: true, seed: 53, flags: 34 }, m => { const far = off(m), z = CITY - 6.5 - m.d - far, still = far <= 0, w = t * .8 + m.r * 20, side = m.h(3) < .5 ? 1 : -1; return { x: m.x + (still ? side * .8 * Math.sin(w) : 0), z, h: still ? side * (1.3 + .5 * Math.sin(w)) : 0, speed: still ? 1.2 : v, dist: still ? t * 1.2 : -far }; });
    leader(S, a, { x: 0, z: CITY - 13.5, h: .5 * Math.sin(t * 1.1) }, [0, 0, .5, -.6], [.9, .4, 1.2]);
    for (let i = 0; i < 34; i++) { const T = 1.7, k = (t + hash(i, 1) * T) % T / 1.15, x = (hash(i, 2) - .5) * 34; S.shot([x, 9.4, CITY - 1], [x + (hash(i, 3) - .5) * 5, .15, CITY - 7 - 12 * hash(i, 4)], k, .06, 1.1); }
  },
  // `a` heaps up a long bank of earth, and behind it the river climbs
  'city.bank'(S, a, b, t) {
    city(S, b, t); const rise = x => built(x, t + 1.2); for (let i = 0; i < 46; i++) { const x = (i - 23) * 1.5, k = rise(x * .55); if (k > 0) S.earth.place(x, S.height(x, 1) - 1.6 + 1.75 * back(k), 1 + .5 * hash(i, 1), hash(i, 2) * 6, .8 + .25 * hash(i, 3)); }
    tide(S, lerp(-.5, .95, smooth(t / 5)), 1 - 100); diggers(S, a, t, 18, i => [-13 + i * 1.55, 4.1 + .5 * hash(i, 4), PI + .4 * (hash(i, 5) - .5)]);
    leader(S, a, { x: 3.2, z: 7.4, h: PI + .8 * Math.sin(t * .8) }, [1, 1.3 + .2 * Math.sin(t * 5), .2, .2], [.2, .8, 1.3]);
  },
  // the bank gives way in the middle, and the whole river comes through the hole
  'city.burst'(S, a, b, t) {
    city(S, b, t); const u = t - .5, gone = x => Math.abs(x) < 7 * smooth(u / .5); tide(S, .95 - .3 * smooth(u / 3), 1 - 100);
    for (let i = 0; i < 46; i++) { const x = (i - 23) * 1.5; if (!gone(x)) S.earth.place(x, S.height(x, 1) + .15 + .05 * Math.sin(t * 34 + i) * smooth(1 - Math.abs(x) / 12) * (u < .6 ? 1 : 0), 1 + .5 * hash(i, 1), hash(i, 2) * 6, .8 + .25 * hash(i, 3)); else { const w = Math.max(0, u - .5 * Math.abs(x) / 7), v = 5 + 3 * hash(i, 6), z = 1.4 + v * w, y = Math.max(-.5, .5 + 3 * w - 4.9 * w * w); S.earth.place(x * (1 + .3 * w), S.height(x, z) + y, z, i, .62, w * 4, w * 3); } }
    for (let i = 0; i < 420; i++) { const q = (t * (.9 + .4 * hash(i, 1)) + hash(i, 2)) % 1, w = u - q * 1.1; if (w < 0) continue; const s = hash(i, 3) - .5, z = 1 + 15 * q, x = s * (9 + 15 * q), r = hash(i, 4); S.foam.place(x, S.height(x, z) + .95 * (1 - q) ** 2 + .15 + .3 * r * Math.sin(q * 20 + i), z, r * 6 + t * 3, .2 + .3 * r); if (i % 4 === 0) S.pools.place(x * .9, S.height(x, z) + .1 + .55 * (1 - q) ** 2, z, r * 6, .9 + 1.5 * q); if (i % 5 === 0) splash(S, x, .7 * (1 - q), z, t, 2, i); }
    ranks(S, { ...a, foot: [`bare ${a.n}`] }, { cols: 16, rows: 3, dx: 1.7, dz: 2, seed: 74, flags: 1e6 }, m => { const run = Math.max(0, u + .1 - .3 * m.h(1)) * (4.5 + m.h(2)), out = Math.sign(m.x || 1) * .5 * run; return { x: m.x + out, z: 6 + m.d + run, h: turnTo(PI, Math.sign(m.x || 1) * .45, smooth(run * 1.5)), r: afraid(m.r), speed: run ? 5 : 0, dist: run }; });
  },
  // one man of `a` rides alone up to the gate of the city, only to talk
  'city.envoy'(S, a, b, t) { city(S, b, t); const go = 1.8 * t, z = -3 + go, k = a.horse[0] || a.foot[0]; S.man(k, { x: 0, z, h: .06 * Math.sin(t), r: .4, speed: 1.8, dist: go, keep: true, size: 1.05 }); flagOf(S, a).place(.55, S.height(0, z) + .1, z, .3 * Math.sin(t * 2), .8); },
  // the water stands round the houses and climbs, and `b` stands on the wall and looks down at it
  'city.water'(S, a, b, t) { city(S, b, t, true); tide(S, lerp(.1, 2.1, smooth(t / 7)), 0, 1); for (let i = 0; i < 26; i++) { const x = (hash(i, 1) - .5) * 60, z = -14 + 60 * hash(i, 2); if (Math.abs(z - CITY) > 3) S.crates.place(x + t * .7, S.tide.position.y - .3 + .08 * Math.sin(t * 2 + i), z, i + t * .2, .9, .12 * Math.sin(t * 1.7 + i), .12 * Math.sin(t * 1.3 + i)); } },
  // a wave comes into the camp of `a`: tents float, everybody runs
  'city.flood'(S, a, b, t) {
    const front = 9 - 6.5 * Math.max(0, t), deep = .95; S.tide.visible = true; S.tide.position.set(0, deep - .06, front + 100);
    for (let i = 0; i < 150; i++) { const x = (i - 75) * .62, r = hash(i, 1), z = front - .4 + .9 * Math.sin(x * .35 + t * 2) + .5 * r; S.foam.place(x, .25 + .75 * r, z, r * 6 + t * 3, 1.1 + 1.3 * hash(i, 2)); if (i % 3 === 0) splash(S, x, .9, z - .4, t * .9, 3, i); }
    for (let i = 0; i < 40; i++) { const x = (i % 8 - 3.5) * 6.4 + 2 * (hash(i, 1) - .5), z0 = 16 - Math.floor(i / 8) * 9; if (Math.abs(x) < 4) continue; const u = Math.max(0, (z0 - front) / 6.5), f = smooth(u * 1.3), z = z0 - 1.5 * u; S.tents.place(x, S.height(x, z) + f * (deep - .55 + .1 * Math.sin(t * 2 + i)), z, hash(i, 2) + .25 * u, 1.1, f * .3 * Math.sin(t * 1.4 + i), f * .3 * Math.cos(t * 1.1 + i)); }
    for (let i = 0; i < 14; i++) { const x = (hash(i, 3) - .5) * 24, z0 = 12 - 26 * hash(i, 4), u = Math.max(0, (z0 - front) / 6.5); S.crates.place(x, u > 0 ? deep - .45 + .08 * Math.sin(t * 2 + i) : S.height(x, z0), z0 - 1.6 * u, i, .9, u > 0 ? .3 * Math.sin(t * 1.6 + i) : 0); }
    const flee = (m, z0, v) => { const hit = z0 - front > -1.5, z = z0 - v * Math.max(0, t) * (hit ? .8 : 1); if (z > front && !S.high && m.i % 2 === 0) { wet(S, m.x, z, deep, m.r, t); splash(S, m.x, deep, z, t, 2, m.i); } return { x: m.x, z, h: PI + (m.h(4) - .5) * .5, r: afraid(m.r), speed: v, dist: t * v }; };
    ranks(S, { ...a, foot: [`bare ${a.n}`] }, { cols: 20, rows: 9, dx: 1.9, dz: 3, seed: 54, flags: 1e6 }, m => flee(m, 22 - m.d, 3.6 + 1.4 * m.h(6)));
    leader(S, a, { x: -1.6, z: -9 - 4.4 * t, h: PI + .3 * Math.sin(t * 2), speed: 7, dist: t * 4.4 }, [.8, .6, 0, 0], [-1, .9, .6]);
  },
  // a ring of wagons with `a` inside; `b` comes over the open ground
  wagons(S, a, b, t) {
    carts(S, 26, 19, [0, RING]); carts(S, 9, 8, [0, RING - 1]); ranks(S, a, { cols: 14, rows: 12, dx: 2.2, dz: 2.3, seed: 55, flags: 24 }, m => { const x = m.x, z = RING + 13 - m.d; return Math.hypot(x, z - RING) > 16.4 || Math.abs(Math.hypot(x, z - RING + 1) - 8) < 1.8 ? null : { x, z, h: (m.h(1) - .5) * 1.4 }; });
    for (let i = 0; i < 17; i++) { const g = (i - 8) * .2, x = Math.sin(g) * 16.8, z = RING + Math.cos(g) * 16.8; S.man(a.foot[i % a.foot.length], { x, z, h: g, r: hash(i, 5), up: 0, fight: 0 }); }
    const go = 1.4 * t; ranks(S, b, { cols: 34, rows: 14, dx: 1.5, dz: 1.9, seed: 56, flags: 50 }, m => { const z = 34 + m.d - go; return { x: m.x + .12 * Math.sin(t * 2 + m.i), z, h: PI + (m.h(1) - .5) * .3, r: m.h(2) < .75 ? afraid(m.r) : m.r, speed: 1.4, dist: go }; });
  },
  // the men of `a` burn the dry grass so that the wind blows heat and smoke at `b`
  'wagons.fire'(S, a, b, t) {
    carts(S, 26, 19, [0, RING]); for (let i = 0; i < 22; i++) { const x = (i - 10.5) * 2.1 + hash(i, 1), z = 3.2 + 1.4 * hash(i, 2) + .7 * Math.sin(i); flames(S, x, z, t, .75 + .55 * hash(i, 3), i); smoke(S, x, z + 1, t, 1.1, i, 5); }
    for (let i = 0; i < 9; i++) { const x = (i - 4) * 3.1 + hash(i, 4), walk = Math.sin(t * .9 + i); S.man(a.foot[0], { x, z: .4 + .3 * walk, h: .5 * walk, r: hash(i, 6), fight: 0 }); } ranks(S, a, { cols: 22, rows: 4, dx: 1.8, dz: 1.9, seed: 57, flags: 20 }, m => ({ x: m.x, z: -4.2 - m.d * .7, h: (m.h(1) - .5) * .5 }));
    ranks(S, b, { cols: 34, rows: 12, dx: 1.5, dz: 1.8, seed: 58, flags: 60 }, m => ({ x: m.x, z: 14 + m.d - .5 * Math.min(t, 2), h: PI + (m.h(1) - .5) * .7, r: afraid(m.r), low: m.h(2) < .3 ? -.25 : 0 }));
  },
  // `a` stands behind five rows of very long spears; `b` runs in with short swords and cannot get near. From `open` on the wall tears apart, and `b` runs into the gaps
  pikes(S, a, b, t, { open = 1e6 } = {}) {
    const u = t - open, apart = smooth(u / 2.2), block = 12, shift = n => { const s = hash(n, 71) - .5; return { x: (n - 1.5) * 4.6 * apart, z: 5.5 * s * apart, turn: .3 * s * apart }; };
    ranks(S, a, { cols: 48, rows: 12, dx: 1.02, dz: 1.15, seed: 59, flags: 90 }, m => { const n = Math.floor(m.col / block), o = shift(n), push = .22 * Math.sin(t * 1.9 + m.r * 5), late = u > 0 && (m.col % block < 2 || m.col % block > block - 3) ? smooth((u - 1.6 - m.h(1)) * 2) : 0, f = late && m.h(2) < .5 ? fell(u - 2.4 - 1.4 * m.h(3)) : 0; return { x: m.x + o.x, z: o.z - m.d + push, h: o.turn + (late ? (m.col % block < 6 ? -1 : 1) * 1.2 * late : (m.h(4) - .5) * .04), low: m.row < 5 ? 1 - late : 0, speed: u > 0 && u < 2.2 ? .8 : 0, dist: t * .6, r: late ? afraid(m.r) : m.r, fall: f }; });
    ranks(S, b, { cols: 44, rows: 7, dx: 1.25, dz: 1.7, seed: 60, flags: 70 }, m => { const T = 2.1, w = (t + m.r * T) % T / T, dart = m.row < 2 ? Math.sin(PI * clamp(w * 1.6)) * 1.5 : 0, z0 = 7.2 + m.d, gap = Math.abs((m.x / 4.6 / 3.7 + 10.5) % 1 - .5) < .27, run = u > 0 ? Math.max(0, u - .9 - .06 * m.d - .4 * m.h(1)) * 5.5 : 0, g = Math.round(m.x / 16.8) * 16.8, into = gap ? Math.min(run, 11 + m.d * .6 + 3 * m.h(2)) : 0, k = clamp(into / 6), going = into > 0 && into === run;
      return { x: lerp(m.x, g + (m.x - g) * .55, k), z: z0 - dart - into, h: PI + (m.h(3) - .5) * .3, speed: going ? 5.5 : m.row < 2 && !into ? 1.6 : 0, dist: into || dart, fight: into && !going ? 1 : m.row < 2 && w > .25 && w < .6 ? 1 : 0, r: into || m.h(4) > .7 ? m.r : afraid(m.r) }; });
  },
  // the riders or elephants of `a` run into the line of `b` at `hit` seconds
  charge(S, a, b, t, { hit = 2, beasts } = {}) {
    const u = t - hit, big = beasts && a.beasts.length, v = big ? 6.5 : 12, mates = { ...a, horse: big ? a.beasts : a.horse }, foe = b.horse.length && !big ? { ...b, foot: b.horse } : b, wide = foe !== b, cols = big ? 11 : 20;
    ranks(S, mates, { cols, rows: big ? 2 : 4, dx: big ? 5.2 : 2.3, dz: big ? 9 : 4, horse: true, seed: 61, flags: big ? 5 : 40 }, m => { const far = v * -u - m.d - 2 * m.h(1), z = far < 0 || u < 0 ? (u < 0 ? -v * -u - m.d - 2 * m.h(1) : Math.min(v * u - m.d, 9 * (1 - Math.exp(-u * .8)) - m.d * .7)) : 0, on = u < .6; if (m.i % 2 === 0 || big) dust(S, m.x, z - 1.8, .5, m.i, big ? 3.4 : 2.6, .2); return { x: m.x, z, h: (m.h(2) - .5) * .12, speed: on ? v : big ? 3 : 1, dist: z, fight: on ? 0 : 1 }; });
    ranks(S, foe, { cols: wide ? 20 : 46, rows: wide ? 4 : 11, dx: wide ? 2.3 : 1.3, dz: wide ? 4 : 1.7, horse: wide, seed: 62, flags: big ? 1e6 : 60 }, m => { const near = big ? Math.abs((m.x / 5.2 + .5 * (cols % 2 ? 1 : 0) + 100) % 1 - .5) < .33 : m.h(3) < .55, met = u - m.d / (big ? 9 : 11), f = near && met > 0 && m.h(4) < (big ? .85 : .6) ? fell(met) : 0, scared = smooth((u + 1.1 - m.h(5)) * 3), run = !f && met > .25 ? (met - .25) * (wide ? 6 : 3.4) : 0;
      return { x: m.x + (f ? (m.h(6) - .5) * 2.2 * f : 0), z: 2.4 + m.d + (met > 0 ? 1.5 * (1 - Math.exp(-met * 4)) : 0) + run, up: f ? .9 * Math.sin(PI * clamp(met / .5)) : 0, h: turnTo(PI + (m.h(7) - .5) * .25, (m.h(8) - .5) * .5, run > 0 ? smooth(run) : 0), r: scared > .5 ? afraid(m.r) : m.r, speed: run > 0 ? 3.6 : 0, dist: run, fall: f, fight: 0 }; });
  },
  // elephants in front, the long line behind them, riders on both sides: `a` is ready
  'charge.wait'(S, a, b, t) {
    ranks(S, { ...a, horse: a.beasts.length ? a.beasts : a.horse }, { cols: 11, rows: 1, dx: 5.2, dz: 9, horse: true, seed: 75, flags: 1e6 }, m => ({ x: m.x, z: -1 - m.d + .3 * Math.sin(t * .8 + m.i), h: (m.h(1) - .5) * .25 })); ranks(S, a, { cols: 50, rows: 9, dx: 1.35, dz: 1.7, seed: 76, flags: 40 }, m => ({ x: m.x, z: -13 - m.d, h: (m.h(1) - .5) * .15 }));
    for (const s of [-1, 1]) ranks(S, a, { cols: 9, rows: 8, dx: 2.3, dz: 3.6, horse: true, seed: 77 + s, flags: 30 }, m => ({ x: s * 45 + m.x, z: -3 - m.d, h: (m.h(1) - .5) * .2 })); leader(S, a, { x: 2.6, z: 4.5, h: .5 * Math.sin(t * .9) }, [1, 1 + .3 * Math.sin(t * 4), .3, .2], [.3, .7, 1.3]);
  },
  // `a` marches with its elephants
  'march.elephants'(S, a, b, t) { const go = 1.6 * t, road = z => 2.5 * Math.sin(z * .03); ranks(S, { ...a, horse: a.beasts }, { cols: 1, rows: 9, dz: 9.5, horse: true, seed: 79, flags: 1e6 }, m => { const z = 2 - m.d + go; dust(S, m.x, z - 2.5, (t * .5 + m.r) % 1, m.i, 3, .14); return { x: road(z), z, h: .08 * Math.cos(z * .03), speed: 1.6, dist: go }; });
    for (const s of [-1, 1]) ranks(S, a, { cols: 3, rows: 60, dx: 1.25, dz: 1.8, seed: 80 + s, flags: 30 }, m => { const z = 7 - m.d + go; return { x: road(z) + s * 5 + m.x, z, h: (m.h(1) - .5) * .12, speed: 1.6, dist: go }; }); },
  // `a` stands safe on a hill, and `b` waits for it on the plain
  hill(S, a, b, t, { down } = {}) {
    const go = down ? 2.6 * t : 0, up = (x, z) => ({ x, z: Math.max(-40, z - go), h: PI, speed: go ? 2.6 : 0, dist: go }); ranks(S, a, { cols: 52, rows: 12, dx: 1.45, dz: 1.9, seed: 83, flags: 36 }, m => ({ ...up(m.x, 25 + m.d), h: PI + (m.h(1) - .5) * .2 }));
    if (a.beasts.length) ranks(S, { ...a, horse: a.beasts }, { cols: 7, rows: 1, dx: 7, dz: 9, horse: true, seed: 84, flags: 1e6 }, m => up(m.x, 20)); leader(S, a, up(down ? -1.5 : 3, down ? 13.5 : 15), [down ? 1 : 0, down ? 1.2 : 0, .3, .4 * Math.sin(t * 1.4)], down ? [.4, .6, 1.2] : [-.5, .8, 1.2]);
    ranks(S, b, { cols: 46, rows: 8, dx: 1.45, dz: 1.8, seed: 85, flags: 40 }, m => ({ x: m.x, z: -34 - m.d, h: (m.h(1) - .5) * .2 }));
  },
  // two trumpets sound in the camp of `a`, one after the other
  signal(S, a, b, t) {
    act.camp(S, { ...a, hero: [] }, b, t); const name = `horn ${a.n}`; S.crowds[name].pose.set(0, 1.9, 1.9, -.2); S.crowds[name].feel.set(.3, 1, 0);
    for (const [i, x] of [-.92, .92].entries()) { const go = step(t, .1 + .9 * i, .45 + .9 * i), z = 3.6 - .5 * i, h = [.3, -.62][i], y = S.height(x, z); S.man(name, { x, z, h, r: .3 + .3 * i, same: true, keep: true, size: 1.1 }); S.horns.place(x + Math.sin(h) * .2, y + 1.62, z + Math.cos(h) * .2, h, 1.15, lerp(.7, -.28 + .02 * Math.sin(t * 30), go)); if (go > .9) for (let j = 0; j < 4; j++) { const k = (t * 1.3 + j / 4) % 1; S.puff(x + Math.sin(h) * (1.5 + k), y + 2 + .4 * k, z + 1.5 + k, .15 + .5 * k, .12 * (1 - k), k, j / 4); } }
  },
  // the men of `a` stand round their fires and eat; `sad`: one crumb is left for each
  bread(S, a, b, t, { sad = 0 } = {}) {
    act.camp(S, { ...a, hero: [], foot: a.foot }, b, t); const name = `eater ${a.n}`; S.crowds[name].pose.set(sad ? 0 : .5, 0, 0, .3); S.crowds[name].feel.set(sad ? -.8 : -.2, .8, 0);
    for (const [i, [x, z, h]] of [[-1.3, 3.5, .45], [-.1, 3.1, .05], [1.2, 3.5, -.4]].entries()) eat(S, name, x, z, h, sad ? afraid(.2 + .3 * i) : .2 + .3 * i, t + i, { size: 1.06, loaf: sad ? .38 : .95 }); for (let i = 0; i < (sad ? 0 : 9); i++) S.loaves.place(-.5 + .33 * (i % 4) + .1 * hash(i, 1), S.height(0, 4.4) + .1 + .17 * Math.floor(i / 4), 4.5 + .25 * hash(i, 2), hash(i, 3) * 6);
  },
  // `a` digs roots out of the ground, because there is nothing left to eat
  'bread.roots'(S, a, b, t) { diggers(S, a, t, 15, i => [(i % 5 - 2) * 2.6 + .8 * hash(i, 1), 1 - Math.floor(i / 5) * 3.4 + hash(i, 2), .6 * (hash(i, 3) - .5)], .72); for (let i = 0; i < 26; i++) { const x = (hash(i, 4) - .5) * 13, z = 3.4 - 9 * hash(i, 5); S.pegs.place(x, S.height(x, z) + .1, z, i, .45, 1.4, i); } ranks(S, a, { cols: 26, rows: 5, dx: 1.5, dz: 1.9, seed: 63, flags: 30 }, m => ({ x: m.x, z: -13 - m.d, h: (m.h(1) - .5) * .8, r: afraid(m.r) })); },
  // loaves fly over the wall of `a`, down among the men of `b`
  'bread.throw'(S, a, b, t) {
    wall(S, 48, () => 1); for (const k of a.foot) S.crowds[k].pose.set(.6, 0, 0, 0);
    ranks(S, a, { cols: 40, rows: 2, dx: 1.7, dz: 1.8, seed: 64, flags: 30 }, m => ({ x: m.x, z: -2.6 - m.d, up: m.row ? 0 : .7, h: (m.h(1) - .5) * .3, fight: m.row ? 0 : .9 }));
    ranks(S, b, { cols: 40, rows: 12, dx: 1.45, dz: 1.8, seed: 65, flags: 50 }, m => { const shy = smooth(Math.sin(t * 2.2 + m.r * 30) * 3 - .8); return { x: m.x, z: 8.5 + m.d + .5 * shy, h: PI + (m.h(1) - .5) * .5, r: afraid(m.r), low: -.18 * shy }; });
    for (let i = 0; i < 46; i++) { const T = 2.7, q = t + hash(i, 1) * T, c = Math.floor(q / T), w = q % T, x0 = (hash(i, c, 2) - .5) * 30, x1 = x0 + (hash(i, c, 3) - .5) * 5, z1 = 6.2 + 5 * hash(i, c, 4), F = 1.6, k = Math.min(1, w / F), y0 = 3.4, y = lerp(y0, .15, k) + 4.9 * F * F * k * (1 - k), hop = w > F ? Math.max(0, .5 * Math.sin(PI * clamp((w - F) / .3))) : 0; S.loaves.place(lerp(x0, x1, k), S.height(x1, z1) + y + hop * .5, lerp(-1.5, z1, k) + (w > F ? .7 * clamp((w - F) / .3) : 0), i, 1.75, w < F ? w * 7 : F * 7); }
    for (let i = 0; i < 24; i++) { const x = (hash(i, 7) - .5) * 26, z = 6 + 4 * hash(i, 8); S.loaves.place(x, S.height(x, z) + .2, z, i, 1.75); }
  },
  // the leader of `a` holds a loaf in his hand, and at `hidden` seconds he puts it out of sight
  'bread.hide'(S, a, b, t, { hidden = 1e6 } = {}) {
    const hide = step(t, hidden, hidden + .6), look = Math.sin(t * 5) * hide, up = leaderSeat(S, a); leader(S, a, { x: 0, z: 0, h: .1 + .15 * look }, [1, 1.5 * (1 - hide), 1.5, .5 * look], [-.9, 1.2, 1.4]);
    if (hide < .95) S.loaves.place(lerp(.56, .3, hide), S.height(0, 0) + lerp(1.3, .9, hide) + up, lerp(.5, .1, hide), .4, 1.1, -.3);
    for (const [i, x] of [-1.75, 1.75].entries()) S.man(a.foot[0], { x, z: -1.1, h: -.5 * Math.sign(x), r: [.62, .3][i], keep: true }); ranks(S, a, { cols: 30, rows: 12, dx: 1.4, dz: 1.7, seed: 66, flags: 40 }, m => ({ x: m.x + Math.sign(m.x || 1) * 1.4, z: -5 - m.d, h: (m.h(1) - .5) * .5 }));
  },
  // the enemy's wheel lifts sea water and sends it down a channel to the drinking water of `b`
  well(S, a, b, t) {
    for (const [i, x] of [-3.4, 3.4].entries()) { const z = SHORE - 1, y = S.height(x, SHORE - 5) + 1.7; S.wheels.place(x, y, z, 0, 1, t * 1.1 + i); for (const s of [-1.35, 1.35]) S.posts.place(x + s, y - 2.6, z, 0, 1); for (let j = 0; j < 14; j++) { const k = (t * 1.2 + j / 14) % 1; S.drops.place(x + (hash(j, i) - .5) * .9, y + 2.3 - 3.2 * k * k, z - 1 - 2.2 * k, 0, 1.8); }
      for (let j = 0; j < 4; j++) S.man(`eater ${a.n}`, { x: x + (j - 1.5) * .75, z: z - 4.2 - (j % 2) * .4, h: 0, r: hash(i, j, 3), fight: 2, keep: true }); }
    S.tide.visible = true; S.tide.scale.set(.011, 1, 1); S.tide.position.set(0, S.height(0, 40) + .14, SHORE - 104); for (let i = 0; i < 40; i++) for (const s of [-1, 1]) S.rail.place(s * 2.3, S.height(0, 40) + .12, SHORE - 5 - i * 2, PI / 2, 1);
    leader(S, a, { x: -1.6, z: SHORE - 10.5, h: PI + .3 * Math.sin(t) }, [1, .9 + .3 * Math.sin(t * 3), .4, .2], [.5, .9, 1.3]); ranks(S, a, { cols: 30, rows: 4, dx: 1.5, dz: 1.8, seed: 67, flags: 24 }, m => Math.abs(m.x) < 7.5 ? null : { x: m.x, z: SHORE - 8 - m.d, h: (m.h(1) - .5) });
  },
  // `a` drinks from its well, and it tastes horrible
  'well.bad'(S, a, b, t) {
    S.wells.place(0, S.height(0, 0), 0, .3, 1.1); const name = `eater ${a.n}`; S.crowds[name].pose.set(1, 1.5, 1.7, .6); S.crowds[name].feel.set(.7, 1.2, 0);
    for (let i = 0; i < 7; i++) { const g = -1.9 + i * .63, d = 2.1 + .8 * smooth(Math.sin(t * 2.4 + i) * 2), x = Math.sin(g + PI) * d, z = Math.cos(g + PI) * d + .2, r = afraid(hash(i, 5)); S.man(name, { x, z, h: (Math.sin(t * 5 + i * 2) > .4 ? .7 : 0) + .25 * Math.sin(t * 9 + i), r, keep: true, low: i % 3 === 1 ? -(.3 + .3 * Math.abs(Math.sin(t * 3 + i))) : 0 }); if (i % 2 === 0) for (let j = 0; j < 5; j++) { const k = (t * 1.6 + j / 5 + i * .3) % 1; S.drops.place(x + .05 * j, S.height(x, z) + 1.45 - 1.5 * k * k, z + .3 + .8 * k, 0, 1); } }
    ranks(S, a, { cols: 26, rows: 8, dx: 1.5, dz: 1.8, seed: 68, flags: 30 }, m => ({ x: m.x, z: -6 - m.d, h: (m.h(1) - .5) * .8, r: afraid(m.r) }));
  },
  // they dig, one hole beside the other
  'well.dig'(S, a, b, t) { pits(S); diggers(S, a, t, 21, i => { const n = i % 7, g = Math.floor(i / 7) * 2.1 + n, [x, z] = PITS[n]; return [x + Math.sin(g) * 1.75, z + Math.cos(g) * 1.75, g + PI]; }); torches(S, t); around(S, a, true); },
  // and the holes fill with clear water: everybody cheers
  'well.found'(S, a, b, t) {
    pits(S); for (const [i, [x, z]] of PITS.entries()) { S.pools.place(x, S.height(x, z) + lerp(.02, .24, smooth(t * .8 - i * .1)), z, 0, 1); splash(S, x, S.height(x, z) + .3, z, t * .8, 16, i); } const name = `eater ${a.n}`; S.crowds[name].cheer.value = 1; S.crowds[name].pose.x = 1; S.crowds[name].feel.set(-.5, .6, 0);
    for (let i = 0; i < 28; i++) { const n = i % 7, g = Math.floor(i / 7) * 1.57 + n * .7, [x0, z0] = PITS[n], x = x0 + Math.sin(g) * 1.95, z = z0 + Math.cos(g) * 1.95; S.man(name, { x, z, h: turnTo(g + PI, 0, .45), r: hash(i, 7), up: .16 * Math.abs(Math.sin(t * 5 + i)) }); } torches(S, t); around(S, a, false);
  },
};
PLACE_ACTS['charge.lines'] = PLACE_ACTS['charge.wait']; PLACE_ACTS['bread.look'] = PLACE_ACTS['bread.hide'];
const leaderSeat = (S, a) => a.hero[0] && S.job.looks[S.job.units[a.hero[0]]].mount ? 1.02 : 0;
const PITS = [[0, .4], [-3.9, -1.4], [3.9, -1.2], [-7.6, .8], [7.6, .6], [-2.2, -5.4], [2.6, -5.6]], pits = S => { for (const [x, z] of PITS) S.pits.place(x, S.height(x, z) + .04, z, 0, 1); }, torches = (S, t) => { for (const [i, [x, z]] of [[-2, 3], [2.4, 3.2], [-5.7, -2.6], [5.8, -2.8], [0, -3]].entries()) flames(S, x, z, t, .42, i); };
const around = (S, a, worried) => { for (const k of a.foot) S.crowds[k].cheer.value = worried ? 0 : .9; ranks(S, a, { cols: 28, rows: 8, dx: 1.5, dz: 1.8, seed: 69, flags: 30 }, m => ({ x: m.x, z: -10 - m.d, h: (m.h(1) - .5) * .6, r: worried ? afraid(m.r) : m.r })); };
const diggers = (S, a, t, n, at, size = 1) => { for (let i = 0; i < n; i++) { const [x, z, h] = at(i), r = hash(i, 81), q = (beat(r, S.w.shared.uTime.value) % 1 - .5) / .45; S.man(`pick ${a.n}`, { x, z, h, r, fight: 2 }); if (q > 0 && q < 1) for (let j = 0; j < 2; j++) S.puff(x + Math.sin(h) * .8 + .3 * j, S.height(x, z) + .2 + 1.1 * q * (1 - .5 * q), z + Math.cos(h) * .8, (.3 + .6 * q) * size, .5 * (1 - q), q, hash(i, j)); } };
const tide = (S, y, z, sx = 1) => { S.tide.visible = true; S.tide.scale.set(sx, 1, 1); S.tide.position.set(0, y, z); };
// the walls in front, houses behind them, `b` on top
function city(S, b, t, inside) {
  for (let i = 0; i < 26; i++) { const x = (i - 12.5) * 4; S.blocks.place(x, S.height(x, CITY) - .4, CITY, 0, 1); } if (inside) for (const s of [-1, 1]) for (let i = 1; i < 14; i++) S.blocks.place(s * 50, S.height(s * 50, CITY + i * 4) - .4, CITY + i * 4, PI / 2, 1);
  for (let i = 0; i < 60; i++) { const x = (i % 10 - 4.5) * 9 + 2.5 * hash(i, 1), z = CITY + 9 + Math.floor(i / 10) * 8 + 2 * hash(i, 2); S.houses.place(x, S.height(x, z), z, (hash(i, 3) - .5) * .5, .9 + .5 * hash(i, 4)); }
  for (let i = 0; i < 62; i++) { const x = (i - 30.5) * 1.35; S.man(b.foot[i % b.foot.length], { x, z: CITY - .1, up: 7.6, h: PI + .5 * (hash(i, 5) - .5), r: inside ? afraid(hash(i, 6)) : hash(i, 6) }); }
}

// ------------------------------------------------------------------ where the camera stands
export const PLACE_VIEWS = {
  hill: { wait: (S, k, t, m) => ({ from: on(S, m * lerp(9, 6.5, k), lerp(-13, -10, k), lerp(2.2, 2.6, k)), to: [0, lerp(4.5, 5.2, k), 24], fov: 52, focus: 26 }),
    down: (S, k, t, m) => ({ from: on(S, m * lerp(4.4, 3, k), lerp(3, -4, k), lerp(2.0, 2.4, k)), to: [0, lerp(4, 3, k), lerp(20, 13, k)], fov: 52, focus: 13 }) },
  river: { cross: (S, k, t, m) => ({ from: on(S, m * lerp(3.4, 2, k), lerp(-55.5, -57.5, k), lerp(1.5, 1.2, k)), to: [0, -.1, RIVER], fov: 50, focus: 11 }),
    above: (S, k, t, m) => ({ from: [m * lerp(22, 17, k), lerp(22, 17, glide(k)), lerp(-46, -50, k)], to: [0, 0, RIVER - 2], fov: 46 }),
    trapped: (S, k, t, m) => ({ from: [m * lerp(4, 2, k), lerp(3.2, 8.5, smooth(k * 1.1)), lerp(-33.5, -31, k)], to: [0, lerp(1.6, .5, k), lerp(-44, -56, k)], fov: 50, focus: 11 }) },
  city: { wall: (S, k, t, m) => ({ from: on(S, m * lerp(10, 7, k), lerp(-6, -3, k), lerp(2.6, 3.4, k)), to: [-m * 2, lerp(3.4, 4.8, k), CITY], fov: 56, focus: 14 }),
    bank: (S, k, t, m) => ({ from: on(S, m * lerp(10, 7.5, k), lerp(11, 9.5, k), lerp(3.6, 4.4, k)), to: [-m * 3, .6, -1], fov: 54, focus: 10 }),
    water: (S, k, t, m) => ({ from: [m * lerp(26, 20, k), lerp(17, 24, glide(k)), lerp(-17, -14, k)], to: [0, 2, lerp(20, 24, k)], fov: 50 }),
    burst: (S, k, t, m) => ({ from: on(S, m * lerp(8.5, 7, k), lerp(15, 17, k), lerp(4.6, 6, k)), to: [0, .8, 1], fov: 54, focus: 14, shake: 1 + 7 * hitAt(t, .5) }),
    envoy: (S, k, t, m) => ({ from: on(S, m * lerp(2.3, 1.7, k), lerp(-10.5, -9, k), lerp(2.6, 2.9, k)), to: [0, lerp(3.2, 4, k), CITY - 4], fov: 52, focus: 9 }),
    flood: (S, k, t, m) => ({ from: on(S, m * lerp(3, 1.6, k), lerp(-13, -19, k), lerp(2.6, 4.2, k)), to: [0, 1.2, 6], fov: 54, focus: 14, shake: 1.6 }) },
  wagons: { ring: (S, k, t, m) => ({ from: [m * lerp(24, 17, k), lerp(34, 27, glide(k)), lerp(22, 17, k)], to: [0, 0, lerp(-13, -11, k)], fov: 50 }),
    low: (S, k, t, m) => ({ from: on(S, m * lerp(4.5, 2.5, k), lerp(9, 7.2, k), lerp(1.7, 2.1, k)), to: [0, 1.7, RING + 10], fov: 48, focus: 11 }),
    fire: (S, k, t, m) => ({ from: on(S, m * lerp(5.5, 3.6, k), lerp(12.4, 11.2, k), lerp(2.3, 2.6, k)), to: [-m * 1.2, 1.5, 1], fov: 50, focus: 9 }) },
  pikes: { front: (S, k, t, m) => ({ from: on(S, m * lerp(3.4, 2.2, k), lerp(11.4, 10.4, k), lerp(2.9, 2.5, k)), to: [-m * .4, 1.5, 0], fov: 50, focus: 8 }),
    side: (S, k, t, m) => ({ from: on(S, m * lerp(29.5, 28.6, k), lerp(5.4, 4.6, k), lerp(1.6, 1.8, k)), to: [m * 18, 1.2, 4.6], fov: 60, focus: 8 }),
    gaps: (S, k, t, m) => ({ from: [m * lerp(15, 11, k), lerp(13, 9, glide(k)), lerp(23, 18, k)], to: [0, 0, lerp(1, -1, k)], fov: 50 }) },
  charge: { low: (S, k, t, m, e, u) => ({ from: on(S, m * lerp(4.4, 3, k), lerp(9.4, 8, k), lerp(4.5, 4, k)), to: [0, 1.7, -7], fov: 52, focus: 12, shake: 1 + 9 * hitAt(u, e) }),
    elephants: (S, k, t, m, e, u) => ({ from: on(S, m * lerp(6.4, 5.2, k), lerp(15, 13.2, k), lerp(4.1, 3.7, k)), to: [0, 1.9, lerp(-2, 2, k)], fov: 52, focus: 12, shake: 1.6 + 10 * hitAt(u, e) }),
    lines: (S, k, t, m) => ({ from: [m * lerp(30, 20, k), lerp(44, 54, glide(k)), lerp(42, 38, k)], to: [0, 0, -9], fov: 56 }),
    wait: (S, k, t, m) => ({ from: [m * lerp(8, 13, k), lerp(4.4, 15, smooth(k)), lerp(17, 25, k)], to: [0, lerp(2.6, 0, k), -6], fov: 54, focus: 18 }),
    side: (S, k, t, m, e, u) => ({ from: on(S, m * lerp(27, 23, k), lerp(-1, 4, k), lerp(4.6, 5.4, k)), to: [m * 8, 1.6, lerp(-1, 4, k)], fov: 52, focus: 15, shake: .8 + 6 * hitAt(u, e) }) },
  signal: { horns: (S, k, t, m) => ({ from: on(S, m * lerp(1.1, .5, k), lerp(9.9, 8.9, k), lerp(1.4, 1.5, k)), to: [0, 1.75, 3], fov: 46, focus: 4.6 }) },
  bread: { eat: (S, k, t, m) => ({ from: on(S, m * lerp(1.2, .5, k), lerp(7.6, 6.8, k), lerp(1.6, 1.75, k)), to: [0, 1.25, 3], fov: 44, focus: 4.2 }),
    hungry: (S, k, ...now) => PLACE_VIEWS.bread.eat(S, k, ...now),
    roots: (S, k, t, m) => ({ from: on(S, m * lerp(3.4, 2.4, k), lerp(8, 6.8, k), lerp(2.6, 2.3, k)), to: [0, .8, -1], fov: 50, focus: 7 }),
    throw: (S, k, t, m) => ({ from: on(S, m * lerp(7.5, 5.5, k), lerp(19, 17.5, k), lerp(3.6, 3.2, k)), to: [-m, 2.7, 1], fov: 52, focus: 12 }),
    look: (S, k, ...now) => PLACE_VIEWS.bread.hide(S, k, ...now),
    hide: (S, k, t, m, e, u, a) => ({ from: on(S, m * lerp(1.4, .7, k), lerp(5, 4.2, glide(k)), lerp(1.8, 2, k)), to: [0, S.height(0, 0) + 1.35 + leaderSeat(S, a), 0], fov: 48, focus: 4.4 }) },
  well: { salt: (S, k, t, m) => ({ from: on(S, m * lerp(8, 6.4, k), lerp(SHORE - 17, SHORE - 15.5, k), lerp(3.4, 4, k)), to: [0, 1.7, SHORE - 1], fov: 54, focus: 13 }),
    bad: (S, k, t, m) => ({ from: on(S, m * lerp(1.6, .8, k), lerp(7, 6, k), lerp(1.9, 2.1, k)), to: [0, 1.1, 0], fov: 50, focus: 6 }),
    dig: (S, k, t, m) => ({ from: on(S, m * lerp(4, 2.8, k), lerp(9.6, 8.2, k), lerp(3.4, 3, k)), to: [0, .7, -1.5], fov: 52, focus: 8 }),
    found: (S, k, t, m) => ({ from: on(S, m * lerp(1.2, 2.4, k), lerp(7.4, 8.6, k), lerp(1.7, 3.4, k)), to: [0, 1, -1], fov: 52, focus: 7 }) },
};
export const PLACE_ALONE = new Set(['river.trapped', 'city.bank', 'city.water', 'city.flood', 'wagons.fire', 'bread.roots', 'bread.throw', 'bread.hungry', 'city.burst', 'city.envoy', 'charge.wait', 'hill.down', 'well.bad', 'well.dig', 'well.found']);
export const PLACE_MOMENT = { bread: { hide: .22 }, pikes: { gaps: .02 }, charge: { low: .5, elephants: .5, side: .4 } }, PLACE_MOOD = { river: 'storm', wagons: 'day', signal: 'dawn', bread: 'dusk' };
export const PLACE_EXTRA = { pikes: (e, view) => ({ open: e ?? 1e6 }), charge: (e, view, k, u, len, S, a) => ({ hit: e ?? 2, beasts: view === 'elephants' || !a.horse.length }), bread: (e, view) => ({ sad: view === 'hungry', hidden: e }), hill: (e, view) => ({ down: view === 'down' }) };
