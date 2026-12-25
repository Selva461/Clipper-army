// What stands about on every planned set: posts and rails, the pieces of a wall that breaks, earth banks, towers, tents, stakes, tufts of grass, splinters.
import * as THREE from 'three';
import { smooth, hash } from './stage.js';
import { Ruin } from './ruin.js';
import * as FALL from './alesia_fall.js';

export const box = (w, h, d, x = 0, y = 0, z = 0) => new THREE.BoxGeometry(w, h, d).translate(x, y, z), cyl = (a, b, h, n, y = 0) => new THREE.CylinderGeometry(a, b, h, n).translate(0, y, 0);
export const THINGS = ['posts', 'rails', 'post', 'stump', 'top', 'rail', 'banks', 'towers', 'tents', 'pegs', 'stakes', 'tufts', 'bits'];
export const afraid = h => (Math.floor(h * 29) + .62 + .36 * ((h * 29) % 1)) / 29.1;     // figures.js: the men with worried brows
export function buildThings(S, { roof = '#b8281f', knob = '#e02b24' } = {}) {
  const wood = '#8a5f33';
  S.posts = S.kit([[cyl(.21, .23, 3.5, 7, 1.75), wood, { vary: .4 }], [new THREE.ConeGeometry(.21, .6, 7).translate(0, 3.8, 0), '#d2a566', { vary: .3 }]], 2300);
  S.rails = S.kit([[box(2.1, .16, .12, 0, 2.6, -.26), '#6b4726', { vary: .3 }], [box(2.1, .16, .12, 0, 1.1, -.26), '#6b4726', { vary: .3 }]], 520);
  // the pieces of the wall that breaks: their middle in the middle, one metre long
  const post = [cyl(.21, .23, .86, 7, -.07), wood, { vary: .4 }], tip = [new THREE.ConeGeometry(.21, .14, 7).translate(0, .43, 0), '#d2a566', { vary: .3 }], torn = y => [new THREE.ConeGeometry(.2, .3, 5).translate(.03, y, .02), '#e8c48a', { vary: .3 }];
  S.post = S.kit([post, tip], 40); S.stump = S.kit([[cyl(.21, .23, 1, 7), wood, { vary: .4 }], torn(.55)], 20); S.top = S.kit([post, tip, torn(-.5)], 20); S.rail = S.kit([[box(2.1, .16, .12), '#6b4726', { vary: .3 }]], 40); S.fall = new Ruin(FALL);
  S.banks = S.kit([[new THREE.CylinderGeometry(.75, 1.9, 1.2, 4, 1).rotateY(Math.PI / 4).scale(3.1, 1, 1).translate(0, .3, 0), '#8c6d3f', { vary: .15 }]], 300);
  const legs = [[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([x, z]) => [box(.32, 7, .32, 1.5 * x, 3.5, 1.5 * z), '#6d4a28', { vary: .2 }]);
  S.towers = S.kit([...legs, [box(3.8, .28, 3.8, 0, 5.2, 0), wood], [box(3.8, .95, .16, 0, 5.8, 1.85), '#a0733f'], [box(3.8, .95, .16, 0, 5.8, -1.85), '#a0733f'], [box(.16, .95, 3.8, 1.85, 5.8, 0), '#a0733f'], [box(.16, .95, 3.8, -1.85, 5.8, 0), '#a0733f'], [new THREE.ConeGeometry(3.1, 1.9, 4).rotateY(Math.PI / 4).translate(0, 8.6, 0), roof, { vary: .1 }]], 40);
  S.tents = S.kit([[new THREE.ConeGeometry(2.3, 2.2, 4).rotateY(Math.PI / 4).translate(0, 1.1, 0), '#ecdcb6', { vary: .2 }], [box(.9, 1.3, .1, 0, .6, 1.25).rotateX(-.42), '#6b4a2a'], [new THREE.SphereGeometry(.14, 6, 5).translate(0, 2.25, 0), knob]], 160);
  S.pegs = S.kit([[cyl(.075, .05, 1.5, 7, -.75), '#d9ab66', { vary: .3 }]], 40);     // stakes that are being driven in: `place` says where their top is
  S.stakes = S.kit([[new THREE.ConeGeometry(.085, 1.15, 6).translate(0, .45, 0), '#e0b876', { vary: .3 }]], 900);
  S.tufts = S.kit([[(() => { const g = [], add = (a, l) => { const c = new THREE.ConeGeometry(.018, l, 3).translate(0, l / 2, 0).rotateZ(.28 * Math.cos(a)).rotateX(.28 * Math.sin(a)).translate(.09 * Math.cos(a), 0, .09 * Math.sin(a)); g.push(c.toNonIndexed()); }; for (let k = 0; k < 9; k++) add(k * 2.4, .42 + .3 * hash(k, 4)); const n = g.reduce((m, q) => m + q.attributes.position.count, 0), p = new Float32Array(n * 3), q = new Float32Array(n * 3); let o = 0; for (const c of g) { p.set(c.attributes.position.array, o * 3); q.set(c.attributes.normal.array, o * 3); o += c.attributes.position.count; } const out = new THREE.BufferGeometry(); out.setAttribute('position', new THREE.BufferAttribute(p, 3)); out.setAttribute('normal', new THREE.BufferAttribute(q, 3)); return out; })(), '#7f9434', { vary: .5, shadow: false }]], 4200);
  S.bits = S.kit([[box(.09, .09, 1.0), '#c4965a', { vary: .4 }]], 260);
}

// where a piece of the broken wall really hits the ground, the dust jumps out from under it, and a little of it stands there for a while. u: seconds since it gave way; at: where its middle stands
export function fallDust(S, u, [X, Z]) {
  for (const [n, [at, x, z, hard]] of FALL.HITS.entries()) for (let j = 0; j < (hard < 1 ? 2 : 6); j++) { const slow = j > 3, k = (u - at - .03 * hash(n, j, 1)) / (slow ? 1.3 + .9 * hash(n, j, 7) : .55 + .4 * hash(n, j, 7)); if (k <= 0 || k >= 1) continue; const go = 1 - (1 - k) ** (slow ? 2.4 : 3), b = hash(n, j, 5) * 6.2832, far = (slow ? .8 : 1.7) * go; S.puff(X + x + Math.sin(b) * far, .15 + (slow ? 1.2 : .7) * hash(n, j, 6) * go, Z + z + .9 * hash(n, j, 3) + Math.cos(b) * far, (.45 + (slow ? 2 : 1.5) * go) * (.6 + .4 * hard), (slow ? .2 : .4) * (1 - k) ** 1.5 * smooth(k * 10), k, hash(n, j, 4)); }
}
export const HIT = FALL.HITS[FALL.HITS.length >> 1][0], WIDE = FALL.WIDE;      // when most of the wall lies down; how far to each side it breaks
const G = 9.8;
export const chips = (S, u, n, x0, z0, spread, seed = 0) => { if (u <= 0) return; for (let i = 0; i < n; i++) { // splinters: up, down, one small bounce, and still
  const a = -Math.PI + (hash(i, seed, 1) - .5) * 2.2, up = 1 + 2.6 * hash(i, seed, 3), y0 = .5 + 1.4 * hash(i, seed, 7), land = (up + Math.sqrt(up * up + 2 * G * y0)) / G, hop = .22 * up, end = land + 2 * hop / G, T = Math.min(u, end), v = (2 + 4.5 * hash(i, seed, 2)) * (T < land ? T : land + (T - land) * .5), x = x0 + (hash(i, seed, 4) - .5) * spread + Math.sin(a) * v, z = z0 + Math.cos(a) * v;
  const y = T < land ? y0 + up * T - G * T * T / 2 : hop * (T - land) - G * (T - land) ** 2 / 2, spin = 1 - T / end; S.bits.place(x, S.height(x, z) + .07 + Math.max(0, y), z, a + 3 * T, .3 + .8 * hash(i, seed, 5) ** 2, 9 * spin * hash(i, seed, 6)); } };
