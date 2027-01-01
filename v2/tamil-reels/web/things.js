// Small things of the house that the Reels of January need, and how somebody lies in the bed.
import * as THREE from 'three';
import { group, mesh, slab, rod, ball, ring, tone, TAU, rng } from './kit.js';
import { lathe } from './home.js';
import { STAND } from './people.js';
import { label, words } from './props.js';
import { PASI } from './apps.js';

export const steelPlate = () => { const steel = tone(0xd5dade, .18, .9); return group(mesh(new THREE.CylinderGeometry(.2, .17, .025, 40), steel, [0, 0, 0]), ring(.2, .01, steel, [0, .014, 0], [Math.PI / 2, 0, 0])); };
export function moneyPot() {                                       // the clay money box: a slot on top, "SAVINGS" on the belly
  const clay = tone(0xb5562a, .8), g = group(lathe([[.001, 0], [.09, 0], [.155, .07], [.17, .15], [.14, .23], [.07, .275], [.045, .29], [.001, .3]], clay), slab(.07, .012, .014, tone(0x1b0d08, .9), [0, .297, 0], undefined, .003), ring(.163, .008, tone(0xffd23f, .6), [0, .11, 0], [Math.PI / 2, 0, 0])), sign = label(.2, .075, 400, 150, (c, w, h) => { c.fillStyle = '#fff6dc'; c.beginPath(); c.roundRect(0, 0, w, h, 26); c.fill(); words(c, 'SAVINGS', w / 2, h / 2 + 6, 88, '#8a2a10', 'center', w - 30); });
  sign.position.set(0, .165, .175); g.add(sign); return g;
}
export const coin = () => mesh(new THREE.CylinderGeometry(.035, .035, .008, 28), tone(0xe8b73a, .25, .8), [0, 0, 0]);
export function foodBag() {                                        // brown paper, the orange sign of an app that does not exist
  const paper = tone(0xc99b62, .95), g = group(slab(.27, .33, .16, paper, [0, .165, 0], undefined, .012), slab(.27, .05, .012, paper, [0, .345, .07], [.35, 0, 0], .004), slab(.27, .05, .012, paper, [0, .345, -.07], [-.35, 0, 0], .004)), sign = label(.2, .15, 400, 300, (c, w, h) => { c.fillStyle = PASI.color; c.fillRect(0, 0, w, h); words(c, 'பசி', w / 2, 120, 170, '#fff', 'center'); words(c, '60% OFF', w / 2, 244, 66, '#fff', 'center'); });
  sign.position.set(0, .17, .083); g.add(sign); return g;
}
export function snot() {                                           // the bubble at a sleeper's nose; k 0 to 1
  const m = mesh(new THREE.SphereGeometry(.09, 28, 20), new THREE.MeshStandardMaterial({ color: 0xcdeeff, transparent: true, opacity: .45, roughness: .05, metalness: .1, depthWrite: false })); m.castShadow = false;
  return { g: m, set(k) { m.visible = k > .03; m.scale.setScalar(Math.max(k, .01)); m.position.set(.05 + .06 * k, -.06 + .02 * k, .3 + .07 * k); } };
}
export function wildHair() { const g = group(), grey = tone(0x3a3634, .8), r = rng(17); for (const x of [-1, 1]) for (let i = 0; i < 9; i++) { const c = mesh(new THREE.ConeGeometry(.026, .2 + r() * .1, 8), grey, [x * (.235 + r() * .03), .02 + i * .022, -.06 - r() * .1], [(r() - .5) * 1.4, 0, x * (-1.2 - r() * .7)]); g.add(c); } return g; }       // a night without sleep, both sides of a bald head
export const bags = color => [-1, 1].map(x => { const m = mesh(new THREE.TorusGeometry(.052, .012, 8, 20, Math.PI), tone(color, .8), [x * .1, -.028, .262], [-.1, x * .22, Math.PI]); m.castShadow = false; return m; });       // under tired eyes

// On his back in the bed of buildHome: head on the pillow, the sheet over the rest. `up` 0 lies, 1 sits.
export function inBed(home, who, more = {}, hands = {}) { who.root.visible = true; who.at(0, .6, -2.5, 0); who.root.rotation.set(-Math.PI / 2, 0, 0); home.sheet(.9); return who.pose({ ...STAND, lh: [.3, .82, .2], rh: [-.3, .82, .2], ...more }, hands); }
export const overBed = (S, k = 0, side = 0, close = 0) => S.cam([.1 + side, 2.85 - .25 * k - .5 * close, -1.55 - .2 * k - .9 * close], [side * .25, .78, -3.75 - .2 * close], 40, 0);

export function tumbler() { const steel = tone(0xd5dade, .2, .85, { side: THREE.DoubleSide }), g = group(mesh(new THREE.CylinderGeometry(.055, .042, .13, 30, 1, true), steel, [0, .065, 0]), ring(.056, .006, steel, [0, .13, 0], [Math.PI / 2, 0, 0])), fill = color => { const m = mesh(new THREE.CylinderGeometry(.05, .045, .1, 30), tone(color, .35), [0, .06, 0]); return m; }; const drink = fill(0x8a5630); g.add(drink); return { g, pour(color) { drink.material.color.set(color); } }; }
export function steamCloud(n = 14, color = 0xffffff) { const r = rng(23), all = [...Array(n)].map(() => { const m = mesh(new THREE.SphereGeometry(.05, 12, 10), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: .3, depthWrite: false })); m.castShadow = false; return { m, a: r() * TAU, s: .6 + r(), u: r() }; }), g = group(...all.map(q => q.m)); return { g, set([x, y, z], t, k = 1, size = 1) { g.visible = k > .01; all.forEach(({ m, a, s, u }) => { const p = (t * .55 * s + u) % 1; m.position.set(x + (Math.cos(a) * .05 + Math.sin(p * 5 + a) * .05) * size, y + p * .5 * size, z + Math.sin(a) * .05 * size); m.scale.setScalar((.4 + p * 1.5) * size); m.material.opacity = .055 * k * Math.sin(p * Math.PI); }); } }; }
export function book(title, color = 0x1c3f8f, pages = 900) { const g = group(slab(.34, .46, .13, tone(0xf4ecd6, .9), [.01, 0, 0], undefined, .005), slab(.37, .49, .016, tone(color, .6), [0, 0, .07], undefined, .006), slab(.37, .49, .016, tone(color, .6), [0, 0, -.07], undefined, .006), slab(.02, .49, .15, tone(color, .6), [-.18, 0, 0], undefined, .008)), face = label(.33, .44, 420, 560, (c, w, h) => { c.fillStyle = `#${color.toString(16).padStart(6, '0')}`; c.fillRect(0, 0, w, h); c.strokeStyle = '#ffd23f'; c.lineWidth = 12; c.strokeRect(20, 20, w - 40, h - 40); title.forEach((s, i) => words(c, s, w / 2, h / 2 + (i - (title.length - 1) / 2) * 120, 104, i ? '#ffd23f' : '#fff', 'center', w - 70)); }); face.position.z = .081; g.add(face); return g; }
export function remote() { const g = group(slab(.07, .24, .03, tone(0x1a1c22, .5), [0, 0, 0], undefined, .014), rod(.012, .012, tone(0xe0352a, .4), [0, .09, .016], [Math.PI / 2, 0, 0], 16)); for (let i = 0; i < 9; i++) g.add(slab(.013, .013, .01, tone(0xdfe3ea, .5), [(i % 3 - 1) * .019, .045 - Math.floor(i / 3) * .028, .015], undefined, .003)); return g; }
export function milk() { const g = mesh(new THREE.SphereGeometry(.13, 28, 20), tone(0xf7fbff, .25), [0, 0, 0]); g.scale.set(.85, 1.05, .42); const sign = label(.15, .11, 300, 220, (c, w, h) => { c.fillStyle = '#1d6fd8'; c.fillRect(0, 0, w, h); words(c, 'பால்', w / 2, h / 2 + 4, 120, '#fff', 'center'); }); sign.position.set(0, 0, .058); return group(g, sign); }
export const page = (w, h, draw) => group(slab(w, h, .006, tone(0xfffdf4, .9), [0, 0, 0], undefined, .002), (() => { const m = label(w * .97, h * .97, Math.round(w * 1400), Math.round(h * 1400), draw); m.position.z = .005; return m; })());
export function schoolBag() { const g = group(slab(.4, .46, .2, tone(0x24427c, .8), [0, .18, -.25], undefined, .07), slab(.28, .2, .06, tone(0x335aa4, .8), [0, .08, -.36], undefined, .03)); for (const x of [-1, 1]) g.add(slab(.055, .46, .03, tone(0x1a305c, .8), [x * .13, .24, .155], [-.1, 0, 0], .012), slab(.055, .03, .34, tone(0x1a305c, .8), [x * .13, .47, 0], undefined, .012)); return g; }

// A plain bright room of our own: a floor, three walls and a window with the morning in it. The back wall stands at z = 0.
export function buildRoom(floor, wall) {
  const g = group(floor(5.2, 6, [0, 0, 3]), wall(5.2, [0, 0, 0], 0), wall(6, [-2.6, 0, 3], Math.PI / 2), wall(6, [2.6, 0, 3], -Math.PI / 2)), lid = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 6), tone(0xf5efdf, .95)); lid.position.set(0, 3, 3); lid.rotation.x = Math.PI / 2; g.add(lid);
  const teak = tone(0x7a4526, .5), pane = new THREE.Mesh(new THREE.PlaneGeometry(.95, 1.05), new THREE.MeshBasicMaterial({ color: 0xcfeaff })), win = group(pane); for (const x of [-.5, 0, .5]) win.add(slab(.06, 1.16, .07, teak, [x, 0, .02], undefined, .01)); for (const y of [-.55, .55]) win.add(slab(1.1, .07, .07, teak, [0, y, .02], undefined, .01)); win.position.set(-1.05, 1.85, .03); g.add(win); return { g, win };
}
