// Where is the cake? A new car, a cake knife, and a father with a bad memory. Every action and its reason: scripts/car-cake.md
import * as THREE from 'three';
import { V, group, slab, tone } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay } from './moves.js';
import { person, STAND, SIT, walk, mixFace } from './people.js';
import { buildFx } from './fx.js';
import { clear, inHand, offHand, put, confetti } from './props.js';
import { buildShowroom, buildCar, buildCake, trolley, cakeKnife, rolledMat, perfume, lemon, idliPhoto } from './showroom.js';

export const HITS = [], CUTS = [4.93, 7.75, 11.91, 15.97, 20.05, 21.8];

const SHOTS = [0, 3.7, 6.9, 9.9, 13.3, 15.9, 17.7, 25.5], [, A, B, C, D, F, G] = SHOTS, FILM = [0, ...CUTS, 31.36];          // the acting keeps its own clock; the voices decide how long each shot lasts
const acted = now => { const i = CUTS.filter(c => now >= c).length; return mix(SHOTS[i], SHOTS[i + 1], Math.min(.9999, ramp(now, FILM[i], FILM[i + 1]))); };
const HIPS = { lh: [.3, .98, .02], le: [1, 0, -.4], rh: [-.3, .98, .02], re: [-1, 0, -.4] }, SPOT = [.1, -1.15, .42];        // where the car stands in the shop, and its turn

export default function (S, ui) {
  const shop = buildShowroom(), car = buildCar(), cake = buildCake(), cart = trolley(), knife = cakeKnife(), mat = rolledMat(), photo = idliPhoto(), rain = confetti(), appa = person('appa'), seller = person('seller'), hero = person('hero'), amma = person('amma'), cast = [appa, seller, hero, amma], fx = [buildFx(), buildFx()];
  const free = [[-.34, 1.02, -.68, .1], [.3, 1.0, -.7, -.12], [.0, 1.12, -.66, .05], [-.24, 1.3, -.7, -.06], [.28, 1.32, -.68, .08]].map(([x, y, z, a], i) => { const o = rolledMat(.56, [0x3a3d46, 0x6b3038, 0x2f4a63][i % 3]); o.position.set(x, y, z); o.rotation.set(0, 0, Math.PI / 2 + a); return o; }), scents = [-.66, -.05].map(x => { const o = perfume(); o.position.set(x, .97, .67); return o; }), load = group(...free, ...scents, slab(.46, .16, .46, tone(0x6b3038, .95), [.36, .63, .08], undefined, .03)), black = tone(0x1a1b20, .7), belt = group(slab(.05, .92, .012, black, [0, 0, 0], [0, 0, .6], .004), slab(.62, .05, .012, black, [0, -.07, .012], undefined, .004), slab(.075, .1, .03, tone(0xf0522a, .4), [-.2, -.07, .03], undefined, .01)); belt.position.set(.36, 1.02, .42); car.body.add(load, belt);
  const fruit = [0, 1].map(() => lemon()), things = [shop.g, car.g, cake, cart, knife, mat, photo, rain.g, ...fruit]; S.scene.add(...things, ...cast.map(w => w.root), ...fx.map(f => f.g));

  const standing = (who, x, z, turn, more, hands) => { who.root.visible = true; return who.at(x, 0, z, turn).pose({ ...STAND, ...more }, hands); };
  const room = t => { shop.g.visible = true; shop.plants.forEach((p, i) => p.set(0, t + i)); S.mood('DAY_BRIGHT', [0, 0, 1.5]); ui.glow = .3; ui.dark = .22; };
  const parked = () => { put(car.g, [SPOT[0], 0, SPOT[1]], [0, SPOT[2], 0]); car.roll(0); car.bow.visible = car.strip.visible = true; load.visible = belt.visible = false; fruit.forEach((o, i) => { const p = V(i ? -.74 : .74, 0, 1.235).applyAxisAngle(V(0, 1, 0), SPOT[2]).add(V(SPOT[0], 0, SPOT[1])); put(o, p.toArray()); }); };
  const blade = (who, side, turn) => { inHand(knife, who, side, [0, -.06, .02], turn); who.grip(side, .95); };
  const offered = (lift = 0, z = 0) => { const h = { lh: [.2, 1.02 + lift, .42 + z], rh: [-.2, 1.02 + lift, .42 + z], le: [1, -.5, 0], re: [-1, -.5, 0] }; return h; };
  const onPalms = () => { const [l, r] = ['l', 'r'].map(s => { const h = seller.arms[s].end; h.updateWorldMatrix(true, false); return h.localToWorld(V(0, -.07, .0)); }), d = l.clone().sub(r); put(mat, l.add(r).multiplyScalar(.5).add(V(0, .1, 0)).toArray(), [0, -Math.atan2(d.z, d.x), 0]); };

  return now => {
    const t = acted(now);
    fx.forEach(f => f.reset()); clear(cast, things); cast.forEach(w => { for (const s of ['l', 'r']) { w.point(s, 0); w.grip(s, 0); } }); rain.set([0, 0, 0], -1); room(t);

    if (t < A) {                                                   // everything is there but one thing
      const k = ramp(t, 0, 3.7), ask = .72 + .28 * ease(t, 2.6, 2.85); parked(); standing(appa, -.34, 1.25, mix(.12, .62, ask), { chest: [.03, 0, 0], head: [0, mix(-.05, .15, ask), .05 * ask], rh: [-.34, mix(1.32, 1.5, ask), .26], re: [-1, -.4, .1], lh: [mix(.34, .3, ask), mix(1.16, .98, ask), mix(.24, .02, ask)], le: [1, -.2, -.3 * ask] }).face(mixFace('smug', 'angry', ask), [.6 * ask, 0]); blade(appa, 'r', [.1, 0, .16 + .08 * Math.sin(t * 7) * (1 - ask)]);
      standing(seller, .62, .9, -.5, { ...offered(.1, -.12), chest: [.04, 0, 0], head: [.02, -.1, .04 * Math.sin(t * 4)] }).face(mixFace('relieved', 'horrified', ask), [-.6 * ask, 0]); fx[0].sweat([.62, 1.72, .95], t, ask); S.cam([.06, 1.5, 6.3 - .45 * k], [.06, 1.2, .2], 39, .015); S.shake(decay(t, 2.8, .3) * .5, t);
    } else if (t < B) {                                            // two gifts, and neither has candles
      const k = ramp(t, 3.7, 6.9), give = outBack(ramp(t, 4.5, 4.85)), sniff = pulse(t, 5.7, .5); parked(); standing(seller, .46, 1.3, -.42, { ...offered(.02 + .12 * give, .02 + .1 * give), chest: [.1 * give, 0, 0], head: [-.05, -.1, .05 * Math.sin(t * 6)] }).face(mixFace('panicked', 'relieved', give), [-.6, 0]); seller.root.updateWorldMatrix(true, true); onPalms(); fx[0].sweat([.46, 1.72, 1.3], t, 1);
      standing(appa, -.5, 1.05, .7, { ...HIPS, rh: [-.3, 1.2, .3], re: [-1, -.4, 0], head: [.06 + .05 * sniff, .1, 0] }).face('deadpan', [.6, -.35 * give]); blade(appa, 'r', [.1, 0, .2]); S.cam([.1, 1.5, 5.9 - .4 * k], [.04, 1.22, .6], 37, -.015);
    } else if (t < C) {                                            // he measures the mat like a birthday cake
      const k = ramp(t, 6.9, 9.9), aim = ease(t, 7.2, 7.6), saw = .05 * Math.sin(t * 9) * aim; parked(); standing(seller, .46, 1.3, -.42, { ...offered(.1, .1), chest: [-.06 * aim, 0, 0], head: [-.06, -.1, .02 * Math.sin(t * 22)] }).face(mixFace('relieved', 'horrified', aim), [-.5, -.3]); seller.root.updateWorldMatrix(true, true); onPalms(); fx[0].sweat([.46, 1.72, 1.3], t, 1);
      const over = mat.position.clone().add(V(-.245, .285, .02 + saw * .7)); standing(appa, -.44, 1.42, 1.0, { ...HIPS, chest: [.1 * aim, 0, 0], head: [.1, .05, .06 * aim] }, { rh: V(-.42, 1.25, 1.98).lerp(over, aim) }).face(mixFace('deadpan', 'smug', .35 * aim), [.5, mix(0, -.3, aim) + .6 * ease(t, 8.5, 8.8)]); blade(appa, 'r', [mix(.1, 0, aim), 0, mix(.2, -3.0, aim)]); S.cam([.02, 1.55, 5.1 - .4 * k], [.02, 1.26, .9], 37, .02);
    } else if (t < D) {                                           // the family archive
      const k = ramp(t, 9.9, 13.3), show = outBack(ramp(t, 11.3, 11.7)), seen = ease(t, 11.7, 12.0); parked(); standing(hero, -.5, 1.4, .5, { chest: [.03, 0, 0], head: [-.04, .1, .07 * Math.sin(t * 3)], lh: [mix(.26, .14, show), mix(.8, 1.16, show), mix(.1, .46, show)], le: [1, -.5, 0], rh: [-.3, .78, .06] }).face(mixFace('calm', 'smug', .6), [.5, .05]); hero.grip('l', .6); hero.root.updateWorldMatrix(true, true); if (show > .02) offHand(photo, hero, 'l', [-.02, .17, .05], [-.06, .12, .03]);
      standing(appa, .5, 1.15, -.45, { ...HIPS, rh: [-.3, 1.0, .2], head: [.05 * seen, -.1, 0] }).face(mixFace('smug', 'horrified', seen), [-.7, -.25 * seen]); blade(appa, 'r', [.2, 0, .2]); S.cam([.02, 1.5, 5.9 - .5 * k], [.0, 1.22, .9], 37, -.02); S.shake(decay(t, 11.72, .3) * .5, t);
    } else if (t < F) {                                           // the knife goes behind his back
      const k = ramp(t, 13.3, 15.9), hide = ease(t, 13.5, 13.9), firm = ease(t, 14.3, 14.6); parked(); standing(hero, -.66, 1.0, .75, { ...HIPS, head: [0, .05, .05] }).face('deadpan', [.6, 0]); standing(appa, .22, 1.35, -.12, { chest: [-.03, 0, 0], head: [.0, mix(.35 * Math.sin(t * 5), -.2, firm), 0], rh: [mix(-.3, -.27, hide), mix(1.05, .86, hide), mix(.22, -.2, hide)], re: [-1, 0, -.5], lh: [mix(.3, .2, firm), mix(.8, 1.42, firm), mix(.06, .36, firm)], le: [1, -.5, 0] }).face(mixFace('panicked', 'focused', firm), [mix(.7 * Math.sin(t * 5), -.5, firm), 0]); blade(appa, 'r', [.2, 0, mix(.2, .5, hide)]); appa.point('l', firm); fx[0].sweat([.22, 1.74, 1.35], t, 1); S.cam([.1, 1.5, 4.9 - .35 * k], [.0, 1.3, 1.0], 36, .015);
    } else if (t < G) {                                           // the seller ends it, and health is forgotten
      const k = ramp(t, 15.9, 17.7), roll = 1 - (1 - ramp(t, 15.9, 16.7)) ** 2, x = mix(1.45, .2, roll), see = ease(t, 16.45, 16.7); parked(); put(cart, [x, 0, 1.45], [0, -Math.PI / 2 + .5, 0]); put(cake, [x, .735, 1.45]); cake.flame(t); cart.updateWorldMatrix(true, true); const bar = s => cart.localToWorld(V(s * .2, .97, -.33)); standing(seller, x + .56, 1.1, -Math.PI / 2 + .5, { ...walk(t * (roll < 1 ? 1 : 0), 1.3, .2 * (1 - roll)), chest: [.16, 0, 0], head: [-.1, .2, 0], le: [1, -.3, 0], re: [-1, -.3, 0] }, { lh: bar(1), rh: bar(-1) }).face(mixFace('panicked', 'relieved', see), [-.5, 0]);
      standing(appa, -.5, 1.2, .55, { chest: [.06 * see, 0, 0], head: [-.02, .1, .1 * Math.sin(t * 6) * see], rh: [-.34, mix(.9, 1.5, see), .28], re: [-1, -.3, 0], lh: [.3, mix(.9, 1.3, see), .34], le: [1, -.4, 0] }).face(mixFace('focused', 'relieved', see), [.7, -.15]); blade(appa, 'r', [.1, 0, .16]); rain.set([0, 2.9, 1.3], t - 16.6); S.cam([.02, 1.5, 5.7 - .45 * k], [.02, 1.2, .9], 38, -.015);
    } else {                                                         // one seat is free, and it has a belt
      const k = ramp(t, 17.7, 25), go = ease(t, 23.3, 25.4) * 1.15, turn = ease(t, 19.5, 19.8), off = ramp(t, 23.2, 23.5), nod = .05 * Math.sin(t * 5); put(car.g, [0, 0, go]); car.roll(go); car.bow.visible = car.strip.visible = true; car.strip.visible = false; load.visible = belt.visible = true; car.hub.rotation.z = .15 * Math.sin(t * 2) * off; put(cake, [.36, .72, go + .1], [0, 0, 0], 1.12); cake.flame(t);
      fruit.forEach((o, i) => { const z = 1.235, flatAs = ease(go, .1, .32); put(o, [i ? -.74 : .74, 0, z]); o.scale.set(1 + .5 * flatAs, 1 - .88 * flatAs, 1 + .5 * flatAs); });
      appa.root.visible = true; appa.at(-.36, .06, go + .02, 0).pose({ ...SIT, hip: [0, .55, 0], lf: [.1, .32, .5], rf: [-.1, .32, .5], chest: [.06, 0, 0], head: [nod * .5, mix(0, .5, turn * (1 - ease(t, 21.2, 21.5))), nod], le: [1, -.5, 0], re: [-1, -.5, 0] }, { lh: V(-.36 + .16, 1.0, go + .5), rh: V(-.36 - .16, 1.0, go + .5) }).face(mixFace('bliss', 'smug', ease(t, 19.3, 19.6)), [.5 * turn * (1 - ease(t, 21.2, 21.5)), .0]); appa.grip('l', .9); appa.grip('r', .9);
      standing(hero, 1.06, .35, -.55, { chest: [.12, 0, .05], head: [.05, -.15, 0], rh: [-.16, mix(.9, 1.15, ease(t, 18.0, 18.3) * (1 - off)), .34], re: [-1, -.4, 0], lh: [.3, .8, .08] }).face(mixFace('panicked', 'horrified', ease(t, 21.5, 21.9)), [-.6, -.05]); standing(amma, -1.1, .2, .5, { ...HIPS, head: [.02, .1, .04] }).face('deadpan', [.6, 0]); fx[0].sweat([1.06, 1.72, .35], t, .8);
      S.cam([0, 1.95, 6.5 - .35 * k + go * .9], [0, 1.02, .3 + go * .5], 38, 0);
    }
  };
}
