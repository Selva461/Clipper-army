// Small things of the house that the Reels of January need, and how somebody lies in the bed.
import * as THREE from 'three';
import { group, mesh, slab, rod, ball, ring, tone, rng } from './kit.js';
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
  const paper = tone(0xc99b62, .95), g = group(slab(.27, .33, .16, paper, [0, .165, 0], undefined, .012), slab(.27, .05, .012, paper, [0, .345, .07], [.35, 0, 0], .004), slab(.27, .05, .012, paper, [0, .345, -.07], [-.35, 0, 0], .004)), sign = label(.2, .15, 400, 300, (c, w, h) => { c.fillStyle = PASI.color; c.beginPath(); c.roundRect(0, 0, w, h, 40); c.fill(); words(c, 'பசி', w / 2, 120, 170, '#fff', 'center'); words(c, '60% OFF', w / 2, 244, 66, '#fff', 'center'); });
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
