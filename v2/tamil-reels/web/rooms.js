// Three more places for the family: the office behind a video call, a gym that is all promises, and the kitchen at two at night.
import * as THREE from 'three';
import { V, TAU, tone, glow, group, mesh, slab, rod, ring, ball, rng } from './kit.js';
import { clamp } from './moves.js';
import { floor, wall } from './set.js';
import { label, words, dumbbell } from './props.js';

const flat = (w, h, material, at, turn = [0, 0, 0]) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), material); m.position.set(...at); m.rotation.set(...turn); m.receiveShadow = true; return m; };
const TEAK = tone(0x7a4526, .5);

// ---- the office: one wall, because that is all a video call ever shows
export function buildOffice() {
  const g = group(flat(7, 4, tone(0x3f7fb8, .9), [0, 2, -1.3]), flat(7, 1.0, tone(0x2d5f8e, .8), [0, .5, -1.29]), flat(7, 4, tone(0x3a4150, .95), [0, 0, .7], [-Math.PI / 2, 0, 0]));
  const motto = label(1.5, .62, 900, 372, (c, w, h) => { c.fillStyle = '#fff8e6'; c.fillRect(0, 0, w, h); c.strokeStyle = '#d8862a'; c.lineWidth = 18; c.strokeRect(16, 16, w - 32, h - 32); words(c, 'நாம எல்லாரும்', w / 2, 128, 92, '#1d3a5e', 'center', w - 90); words(c, 'ஒரே குடும்பம் ♥', w / 2, 248, 108, '#c4261c', 'center', w - 90); }); motto.position.set(-.05, 2.5, -1.26); g.add(slab(1.58, .7, .04, tone(0x8a5a30, .5), [-.05, 2.5, -1.285], undefined, .01), motto);
  const pot = group(mesh(new THREE.CylinderGeometry(.17, .12, .3, 24), tone(0xf2efe6, .5), [0, .15, 0])), r = rng(31); for (let i = 0; i < 12; i++) { const a = i / 12 * TAU, leaf = mesh(new THREE.SphereGeometry(.13, 12, 8), tone(i % 2 ? 0x2f8a47 : 0x45a356, .6), [Math.cos(a) * .16, .5 + r() * .45, Math.sin(a) * .1], [.3, a, .5]); leaf.scale.set(.42, 1.8, .2); pot.add(leaf); } pot.position.set(-1.05, .85, -.95); g.add(pot, slab(.5, .85, .4, tone(0x9aa3ad, .5, .3), [-1.05, .42, -.98], undefined, .02));
  for (let i = 0; i < 3; i++) g.add(slab(.52, 1.5, .03, tone(0xbfe0f5, .15, 0, { emissive: 0x9fd0f0, emissiveIntensity: .35 }), [1.25 + i * .6, 2.05, -1.27], undefined, .01), slab(.05, 1.6, .06, tone(0xe8ecf0, .5), [.95 + i * .6, 2.05, -1.25], undefined, .01));
  for (let i = 0; i < 7; i++) g.add(slab(.2, .3 + r() * .7, .01, tone(0x6f97b5, .8), [1.12 + i * .27, 1.55, -1.245], undefined, .004));
  return g;
}
// The frame of the call: a dark edge, a name, and a red button that somebody else will press.
export const callFrame = (ui, name) => ui.after.push(g => { g.save(); g.strokeStyle = '#14171d'; g.lineWidth = 44; g.strokeRect(6, 6, ui.w - 12, ui.h - 12); g.strokeStyle = '#38d06a'; g.lineWidth = 8; g.strokeRect(30, 30, ui.w - 60, ui.h - 60); g.fillStyle = 'rgba(12,14,20,.82)'; g.beginPath(); g.roundRect(64, 1500, 330, 82, 20); g.fill(); words(g, name, 96, 1544, 46, '#fff', 'left', 270); g.fillStyle = '#e8332a'; g.beginPath(); g.arc(540, 1690, 62, 0, 7); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 17; g.lineCap = 'round'; g.beginPath(); g.arc(540, 1716, 34, Math.PI * 1.15, Math.PI * 1.85); g.stroke(); g.restore(); });

// ---- the gym
export function buildGym() {
  const dark = tone(0x2b2f3c, .9), orange = tone(0xff7a1f, .6), g = group(flat(8, 4, dark, [0, 2, -1.6]), flat(8, .22, orange, [0, 1.25, -1.59]), flat(8, .06, orange, [0, 1.05, -1.59])), rubber = tone(0x4a4f5c, .85); g.add(flat(12, 12, rubber, [0, 0, 2], [-Math.PI / 2, 0, 0])); for (let i = -5; i <= 5; i++) g.add(flat(.02, 12, tone(0x363a45, .9), [i * .9, .003, 2], [-Math.PI / 2, 0, 0]), flat(12, .02, tone(0x363a45, .9), [0, .003, i * .9 + 2], [-Math.PI / 2, 0, 0]));
  const sign = label(1.7, .6, 1020, 360, (c, w, h) => { c.fillStyle = '#101218'; c.fillRect(0, 0, w, h); c.strokeStyle = '#ffd22e'; c.lineWidth = 16; c.strokeRect(14, 14, w - 28, h - 28); words(c, 'இரும்பு GYM', w / 2, 128, 138, '#ffd22e', 'center', w - 80); words(c, '1 வருஷம் ₹12,000', w / 2, 266, 92, '#fff', 'center', w - 80); }, true); sign.position.set(0, 2.98, -1.55); g.add(sign);
  const rack = group(slab(1.5, .07, .4, tone(0x8d939b, .35, .6), [0, .75, 0], [.12, 0, 0], .01), slab(1.5, .07, .4, tone(0x8d939b, .35, .6), [0, .35, 0], [.12, 0, 0], .01)); for (const x of [-.72, .72]) rack.add(slab(.07, .95, .38, tone(0x3a3e48, .5, .4), [x, .47, 0], undefined, .01)); for (let i = 0; i < 3; i++) for (const y of [.86, .46]) { const d = dumbbell(.8); d.position.set(-.45 + i * .45, y, .04); d.rotation.y = Math.PI / 2; rack.add(d); } rack.position.set(1.3, 0, -1.2); g.add(rack);
  const bag = group(mesh(new THREE.CapsuleGeometry(.2, .75, 10, 28), tone(0xb3202a, .45), [0, 0, 0]), rod(.012, .9, tone(0xb8bcc2, .3, .8), [0, 1.0, 0]), ring(.203, .012, tone(0xf4f1e6, .5), [0, .2, 0], [Math.PI / 2, 0, 0])); bag.position.set(-1.45, 1.55, -.95); g.add(bag);
  return { g, sign, bag };
}
export function bench() { const g = group(slab(1.5, .1, .4, tone(0x1b1d24, .5), [0, .45, 0], undefined, .04)); for (const x of [-.55, .55]) g.add(slab(.06, .42, .34, tone(0x9aa0aa, .3, .7), [x, .21, 0], undefined, .01)); return g; }
// Biryani: rice in three colours, a leg piece, an egg. `left` 1 to 0 is how much is still there.
export function biryani() {
  const steel = tone(0xd5dade, .2, .85), hill = group(), g = group(rod(.19, .02, steel, [0, 0, 0], undefined, 36), ring(.19, .014, steel, [0, .014, 0], [Math.PI / 2, 0, 0]), hill), r = rng(17), rice = [0xf6e3a8, 0xf0a93a, 0xfff6dc].map(c => tone(c, .8)); hill.add(mesh(new THREE.SphereGeometry(.15, 28, 14, 0, TAU, 0, Math.PI / 2), tone(0xe9b455, .85))); hill.children[0].scale.y = .62;
  for (let i = 0; i < 150; i++) { const a = r() * TAU, e = Math.acos(r()) , o = mesh(new THREE.CapsuleGeometry(.006, .02, 3, 6), rice[i % 3], [Math.cos(a) * Math.sin(e) * .15, Math.cos(e) * .095, Math.sin(a) * Math.sin(e) * .15], [r() * 3, r() * 3, r() * 3]); hill.add(o); }
  const egg = group(ball(.045, tone(0xfffdf4, .4)), ball(.022, tone(0xffb21f, .5), [0, 0, .032])); egg.position.set(-.07, .085, .08); hill.add(egg, legPiece()); hill.children.at(-1).position.set(.05, .11, .05); hill.children.at(-1).rotation.set(0, 0, -1.0);
  return { g, left(k) { hill.scale.set(.5 + .5 * k, Math.max(k, .02), .5 + .5 * k); } };
}
export function legPiece(color = 0x9a4a1c) { const meat = mesh(new THREE.SphereGeometry(.058, 20, 16), tone(color, .45), [0, 0, 0]); meat.scale.set(1, 1.35, .95); return group(meat, rod(.012, .11, tone(0xf6eedc, .5), [0, .11, 0], undefined, 12), ball(.018, tone(0xf6eedc, .5), [-.01, .165, 0]), ball(.018, tone(0xf6eedc, .5), [.012, .165, 0])); }

// ---- the kitchen corner: a counter, a gas stove, steel pots, and a shelf that Amma can count with her eyes shut
export function buildKitchen() {
  const steel = tone(0xd0d5da, .22, .85), g = group(floor(6, 6, [0, 0, 2.6]), wall(6, [0, 0, -.4], 0, 4.2), slab(2.3, .07, .62, tone(0x2b2b30, .25), [0, .86, 0], undefined, .012), slab(2.24, .83, .54, tone(0xe6d3ac, .8), [0, .42, -.02], undefined, .01)); for (const x of [-.72, 0, .72]) g.add(slab(.64, .66, .03, TEAK, [x, .42, .26], undefined, .015), ball(.022, tone(0xe0b040, .3, .8), [x + .22, .5, .29]));
  g.add(slab(.62, .09, .4, tone(0x1f2228, .3, .4), [-.72, .94, 0], undefined, .02)); for (const x of [-.86, -.58]) g.add(ring(.085, .012, tone(0x101114, .5, .5), [x, 1.0, 0], [Math.PI / 2, 0, 0])); g.add(mesh(new THREE.CylinderGeometry(.14, .11, .17, 32), steel, [-.86, 1.1, 0]), ring(.14, .01, steel, [-.86, 1.185, 0], [Math.PI / 2, 0, 0]));
  g.add(slab(2.2, .05, .28, TEAK, [0, 1.95, -.1], undefined, .01)); const hue = [0xd9552f, 0x2f8c7a, 0xe0a52a, 0x6a4bb0, 0xc84a7a]; for (let i = 0; i < 9; i++) { const x = -.98 + i * .245, h = .16 + (i % 3) * .05; g.add(i % 2 ? rod(.075, h, steel, [x, 1.98 + h / 2, -.1], undefined, 28) : rod(.07, h, tone(hue[i % 5], .4), [x, 1.98 + h / 2, -.1], undefined, 28), rod(.076, .025, tone(0xc4c9ce, .3, .7), [x, 1.99 + h, -.1], undefined, 28)); }
  return g;
}
export const bowl = (inside = 0xf4efe0) => group(mesh(new THREE.CylinderGeometry(.13, .08, .1, 32), tone(0xd5dade, .2, .85), [0, .05, 0]), rod(.12, .008, tone(inside, .4), [0, .1, 0], undefined, 32), ring(.13, .008, tone(0xd5dade, .2, .85), [0, .1, 0], [Math.PI / 2, 0, 0]));
export function ladle() { const steel = tone(0xd5dade, .2, .85); const cup = mesh(new THREE.SphereGeometry(.07, 22, 12, 0, TAU, Math.PI / 2, Math.PI / 2), tone(0xd5dade, .2, .85, { side: THREE.DoubleSide }), [0, .56, .05]); return group(rod(.012, .55, steel, [0, .28, 0], undefined, 12), cup); }
// A hundred rupees of the family's own bank: no real note is copied.
export const note = () => label(.3, .15, 480, 240, (c, w, h) => { c.fillStyle = '#b9a6d8'; c.fillRect(0, 0, w, h); c.strokeStyle = '#6a4f9a'; c.lineWidth = 12; c.strokeRect(12, 12, w - 24, h - 24); words(c, '₹100', w / 2, h / 2 - 16, 104, '#4a2f7a', 'center'); words(c, 'அப்பா பேங்க்', w / 2, h - 46, 40, '#4a2f7a', 'center'); });
// The rat on the wall. It chews with `bite`; the ears are a towel, but nobody knows that yet.
export function ratShadow() {
  const m = new THREE.MeshBasicMaterial({ color: 0x070b18, transparent: true, opacity: 1, depthWrite: false, side: THREE.DoubleSide }), part = (rx, ry, at, z = 0) => { const s = new THREE.Mesh(new THREE.CircleGeometry(1, 40), m); s.scale.set(rx, ry, 1); s.position.set(...at, z); return s; };
  const ear = (x, y, lean) => { const e = part(.09, .2, [x, y]); e.rotation.z = lean; return e; }, body = part(.62, .66, [0, .5]), head = group(part(.36, .33, [0, 0]), ear(-.24, .36, .5), ear(.14, .4, -.4), part(.2, .11, [-.36, -.04])), jaw = part(.17, .07, [-.34, -.16]), loaf = part(.085, .085, [-.6, -.06]); head.add(jaw, loaf); head.position.set(-.16, 1.18, 0);
  for (const [x, y] of [[-.5, .02], [-.52, -.02], [-.5, -.06]]) { const w = new THREE.Mesh(new THREE.PlaneGeometry(.34, .012), m); w.position.set(x - .02, y, 0); w.rotation.z = (y - 0) * 6; head.add(w); }
  const tail = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(.5, .16, 0), V(.85, .1, 0), V(1.0, .35, 0), V(1.2, .3, 0)]), 30, .035, 6), m); const g = group(body, head, tail);
  return { g, set(bite, sway) { jaw.position.y = -.14 - .07 * bite; loaf.position.x = -.62 + .08 * bite; head.rotation.z = .06 * sway; tail.rotation.z = .12 * sway; } };
}

// The smell of nine days: soft green clouds with wavy lines rising out of them.
export function stink(n = 34) {
  const paint = (w, h, f) => { const c = Object.assign(document.createElement('canvas'), { width: w, height: h }); f(c.getContext('2d')); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }, r = rng(23);
  const puff = paint(128, 128, g => { for (const [x, y, q] of [[64, 64, 60], [44, 54, 38], [84, 58, 36], [62, 86, 36]]) { const b = g.createRadialGradient(x, y, 0, x, y, q); b.addColorStop(0, 'rgba(122,160,38,.6)'); b.addColorStop(1, 'rgba(122,160,38,0)'); g.fillStyle = b; g.fillRect(0, 0, 128, 128); } });
  const wave = paint(64, 256, g => { g.lineCap = 'round'; for (let y = 8; y < 248; y += 2) { const k = Math.sin(y / 256 * Math.PI); g.strokeStyle = `rgba(84,124,14,${k})`; g.lineWidth = 5 + 8 * k; g.beginPath(); g.moveTo(32 + 17 * Math.sin(y * .05), y); g.lineTo(32 + 17 * Math.sin((y + 2) * .05), y + 2); g.stroke(); } });
  const g = group(), all = [...Array(n)].map((_, i) => { const line = i % 4 === 3, m = new THREE.Sprite(new THREE.SpriteMaterial({ map: line ? wave : puff, transparent: true, depthWrite: false, opacity: 0 })); g.add(m); return { m, line, q: [r(), r(), r(), r()] }; });
  return { g, off() { all.forEach(({ m }) => { m.visible = false; }); }, set([x, y, z], k, t, [w, h, d], size = 1) { all.forEach(({ m, line, q: [a, b, c, e] }, i) => { const u = (t * (.2 + .15 * e) + a) % 1; m.visible = i / n < k; m.position.set(x + (b - .5) * w + .06 * Math.sin(t * 3 + a * 9), y + u * h, z + (c - .5) * d); const s = size * (line ? .3 : .45 + .5 * u); m.scale.set(line ? s * .42 : s, line ? s * 1.5 : s, 1); m.material.opacity = Math.sin(Math.PI * u) * (line ? .8 : .4); }); } };
}
// Water that hits something: drops fly out in a ring and fall. `age` in seconds.
export function splash(n = 34) { const r = rng(41), m = tone(0x8fd6ff, .1, 0, { emissive: 0x2a8ad0, emissiveIntensity: .3 }), all = [...Array(n)].map(() => ({ o: ball(.03, m), a: r() * TAU, v: .5 + r() * 1.3, up: .4 + r() * 1.6, s: .5 + r() })), g = group(...all.map(q => q.o)); return { g, set([x, y, z], age) { all.forEach(({ o, a, v, up, s }) => { o.visible = age > 0 && age < .8; o.position.set(x + Math.cos(a) * v * age, y + up * age - 4.5 * age * age, z + Math.sin(a) * v * age); o.scale.setScalar(s * clamp(1.2 - age)); }); } }; }
