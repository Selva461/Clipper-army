// Twenty-seven missed calls, and nobody is in hospital. It was about coriander.
import * as THREE from 'three';
import { V, group, mesh, rod, slab, tone, glow, rng, TAU } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, sprint, sprintFeet, mixFace } from './people.js';
import { buildFx } from './fx.js';
import { buildRoad, nightSky } from './outside.js';
import { buildKitchen, ladle } from './rooms.js';
import { clear, label, offHand, put, words } from './props.js';

export const JOKES = [[0, 3.6, 'float', 'a sprint leaves the ground between two steps']];
export const HITS = [], CUTS = [3.6, 8.05, 10.6, 13.35, 16.4, 18.7];                 // each cut waits until its line is over

const SPOON = [0, .14, .02], X = -1.35, FRIDGE = [1.42, 0, .02];

// Mint is dark with fat leaves, coriander is pale and feathery: everybody can see the difference except a man.
function herbs(mint, seed) {
  const g = group(), r = rng(seed), stem = tone(mint ? 0x4f7a3a : 0x8fc25a, .7), leaf = tone(mint ? 0x1f6b35 : 0x6cc43a, .75); for (let i = 0; i < 11; i++) { const a = i / 11 * TAU, d = .03 + r() * .05, top = .2 + r() * .08, s = rod(.0045, top + .1, stem, [Math.cos(a) * d * .5, top / 2 - .05, Math.sin(a) * d * .5], [Math.sin(a) * d * 2.4, 0, -Math.cos(a) * d * 2.4], 6); g.add(s);
    for (let k = 0; k < (mint ? 4 : 6); k++) { const b = r() * TAU, q = mint ? .045 : .055, o = mesh(new THREE.SphereGeometry(mint ? .042 : .024, 10, 7), leaf, [Math.cos(a) * d * 1.7 + Math.cos(b) * q, top * (mint ? .62 + k * .15 : .8 + k * .07), Math.sin(a) * d * 1.7 + Math.sin(b) * q], [r() * 1.2, r() * 3, r()]); o.scale.set(1, .3, mint ? .68 : 1); g.add(o); } }
  g.add(mesh(new THREE.TorusGeometry(.03, .009, 8, 20), tone(0xe0352a, .6), [0, .0, 0], [Math.PI / 2, 0, 0])); return g;
}

function phone() {                                                   // no real app: a name and a number that means trouble
  const g = group(slab(.17, .33, .02, tone(0x14161c, .3, .4), [0, 0, 0], undefined, .018)), face = label(.152, .305, 300, 600, (c, w, h) => { c.fillStyle = '#7a0f1c'; c.fillRect(0, 0, w, h); words(c, 'அம்மா', w / 2, 110, 72, '#fff', 'center'); words(c, '27', w / 2, 300, 250, '#ffe14a', 'center'); words(c, 'MISSED', w / 2, 455, 70, '#fff', 'center'); words(c, 'CALLS', w / 2, 530, 70, '#fff', 'center'); }, true); face.position.z = .0115; g.add(face); return g;
}

function fridge() {
  const shell = tone(0xa31f35, .3, .15), white = tone(0xf3f6f8, .5), g = group(slab(.06, 1.6, .58, shell, [-.33, .86, 0], undefined, .02), slab(.06, 1.6, .58, shell, [.33, .86, 0], undefined, .02), slab(.72, .07, .58, shell, [0, 1.66, 0], undefined, .02), slab(.72, .1, .58, shell, [0, .09, 0], undefined, .02), slab(.64, 1.55, .03, white, [0, .87, -.27]));
  for (const y of [.5, .88, 1.26]) g.add(slab(.6, .015, .46, tone(0xcfe3ee, .2), [0, y, -.02])); const lamp = new THREE.PointLight(0xeaf6ff, 0, 2.2, 1.4); lamp.position.set(0, 1.5, .2); const bulb = slab(.2, .03, .1, glow(0xf4fbff, 2), [0, 1.61, 0]); g.add(lamp, bulb);
  const door = group(slab(.72, 1.62, .06, shell, [-.36, .86, .03], undefined, .025), slab(.6, 1.45, .02, white, [-.36, .86, -.008]), rod(.016, .42, tone(0xd5dade, .2, .9), [-.64, 1.05, .085]), slab(.11, .11, .015, tone(0xffd34a, .5), [-.3, 1.35, .066], [0, 0, .1]), slab(.09, .13, .015, tone(0x3aa3d8, .5), [-.47, 1.2, .066], [0, 0, -.14])); door.position.set(.36, 0, .29); g.add(door);
  const old = [[-.19, .51], [.02, .51], [.21, .51], [-.2, .89], [.2, .89], [-.18, 1.27], [.17, 1.27]].map(([x, y], i) => { const h = herbs(true, 30 + i); h.position.set(x, y + .05, -.06); h.scale.setScalar(.86); g.add(h); return h; });       // she has won this argument before
  return { g, old, open(k) { door.rotation.y = 1.95 * k; lamp.intensity = 1.1 * k; bulb.visible = k > .02; } };
}

export default function (S, ui) {
  const road = buildRoad(), sky = nightSky([0, 9, 18], Math.PI - .15), kitchen = buildKitchen(), cold = fridge(), hero = person('hero'), amma = person('amma'), appa = person('appa'), cast = [hero, amma, appa], fx = [buildFx(), buildFx()], calls = phone(), hers = phone(), spoon = ladle(), mintA = herbs(true, 3), mintB = herbs(true, 8), green = herbs(false, 5), things = [calls, hers, spoon, mintA, mintB, green];
  S.scene.add(road.g, sky.g, kitchen, cold.g, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g)); kitchen.add(rod(.13, .006, tone(0xc9662a, .35), [-.86, 1.186, 0], undefined, 32)); put(cold.g, FRIDGE, [0, -.12, 0]);
  const outdoors = (t, d) => { road.g.visible = sky.g.visible = true; kitchen.visible = cold.g.visible = false; road.stone.visible = false; road.scroll(d, t); sky.set(t + 20); S.mood('NIGHT_ROAD', [X, 0, 0]); S.hemi.intensity *= 1.5; ui.glow = .45; ui.dark = .28; };
  const indoors = () => { road.g.visible = sky.g.visible = false; kitchen.visible = cold.g.visible = true; cold.open(0); S.mood('DAY_BRIGHT', [.3, 0, 1]); ui.glow = .32; ui.dark = .24; };
  const atEar = (who, side, o, size) => { offHand(o, who, side, [side === 'l' ? .015 : -.015, .035, .01], [-.15, side === 'l' ? 1.05 : -1.05, side === 'l' ? .12 : -.12]); o.scale.setScalar(size); };
  const sniffing = (k, t, x = .05) => ({ rh: [-x - .05, mix(1.12, 1.27, k), mix(.42, .37, k)], re: [-1, -.4, 0], lh: [.3, .98, .02], le: [1, 0, -.4], head: [.1 * k, -.1, .03 * Math.sin(t * 22) * k] });

  return t => {
    fx.forEach(f => f.reset()); clear(cast, things); cast.forEach(w => { w.point('r', 0); w.point('l', 0); w.grip('r', 0); w.grip('l', 0); }); appa.head.specs('#fff', 0); things.forEach(o => o.scale.setScalar(1));

    if (t < 3.6) {                                                   // somebody must have died
      const ear = ease(t, 1.0, 1.35), k = ramp(t, 0, 3.6), run = sprint(t, 3.1); outdoors(t, 6.4 * t + 3); hero.root.visible = true; hero.at(X, -Math.max(0, Math.min(run.lf[1], run.rf[1]) - .15), 0, 0).pose({ ...run, ...sprintFeet(t, 3.1), chest: [.22, 0, .06 * Math.sin(t * 19)], head: [-.12, mix(.12, .05, ear), .05 * wob(t, 1)], lh: [mix(.44, .33, ear), mix(1.28, 1.42, ear), mix(.5, .2, ear)], le: [1, -.5, 0] }).face(mixFace('horrified', 'panicked', .5 + .5 * Math.sin(t * 6)), [.35 * (1 - ear), 0]);
      hero.grip('l', .8); if (ear < .5) { offHand(calls, hero, 'l', [0, .09, .04], [0, -.1, .06]); calls.scale.setScalar(1.25); } else atEar(hero, 'l', calls, mix(1.25, .8, ear)); fx[0].sweat([X, 1.72, .1], t, 1); S.cam([X + .2, 1.3, 4.4 - .5 * k], [X + .06, 1.16, 0], 37, .035 * Math.sin(t * 6)); S.shake(.05, t); ui.speed(t, .22, [540, 860]);
    } else if (t < 8.05) {                                           // nobody has died
      const k = ramp(t, 3.6, 8.05), a = t * 2.6, nod = pulse(t, 6.0, .5); indoors(); amma.root.visible = true; amma.at(-.42, 0, .58, -.75).pose({ ...STAND, lh: [.37, 1.5, .07], le: [1, -.5, -.2], head: [.03 + .12 * nod, .45, -.12], chest: [.03, .1, 0] }, { rh: V(-.84 + .04 * Math.cos(a), 1.5, .03 + .05 * Math.sin(a)) }).face(mixFace('calm', 'bliss', .15), [.3 + .3 * Math.sin(t * .9), .1]);
      amma.grip('l', .8); amma.grip('r', 1); atEar(amma, 'l', hers, .8); offHand(spoon, amma, 'r', SPOON, [Math.PI, 0, 0]); S.cam([-.2 - .1 * k, 1.62, 5.1 - .4 * k], [-.46, 1.18, .4], 38, .01);
    } else if (t < 10.6) {                                           // the brakes of a good son
      const slide = 1 - (1 - ramp(t, 8.05, 8.45)) ** 2, k = ramp(t, 8.05, 10.6), look = ease(t, 8.45, 8.75), lean = 1 - ease(t, 8.3, 8.6); outdoors(t, 54 + 2.2 * slide); hero.root.visible = true; hero.at(X, 0, 0, .05).pose({ ...STAND, hip: [0, .8 - .1 * lean, -.12 * lean], lf: [.13, 0, .3 * lean], rf: [-.13, 0, .12 * lean], chest: [-.2 * lean + .04, 0, 0], lh: [mix(.4, .3, look), mix(1.42, 1.22, look), mix(.15, .42, look)], le: [1, -.5, 0], rh: [-.34, mix(1.1, .86, look), .12], head: [.05 * look, .3 * look, .05 * look] }).face(mixFace('horrified', 'deadpan', ease(t, 9.3, 9.8)), [.5 * look, -.2 * look]);
      hero.grip('l', .8); offHand(calls, hero, 'l', [0, .09, .04], [0, -.1, .05]); calls.scale.setScalar(1.25); fx[0].dust([X, .05, .25], t - 8.08, .9); S.cam([X + .2, 1.38, 4.0 - .35 * k], [X + .1, 1.16, 0], 37, -.03); S.shake(decay(t, 8.08, .3) * .6, t);
    } else if (t < 13.35) {                                          // the expert opens the case
      const k = ramp(t, 10.6, 13.35), sniff = ease(t, 10.75, 11.0), no = ease(t, 11.75, 12.0); indoors(); amma.root.visible = hero.root.visible = true; amma.at(-.28, 0, .85, .2).pose({ ...STAND, ...sniffing(sniff * (1 - no), t), ...(no > 0 ? { head: [0, mix(-.1, .45, no), .06 * no] } : {}) }).face(mixFace('focused', 'deadpan', no), [.5 * no, -.35 * (1 - no)]); amma.grip('r', 1); offHand(mintA, amma, 'r', [0, .0, .02], [.1, 0, .1]);
      hero.at(.55, 0, .85, -.35).pose({ ...STAND, chest: [.18 + .03 * Math.sin(t * 9), 0, 0], lh: [.26, .76, .24], rh: [-.25, .78, .24], head: [-.15, -.15, 0] }).face(mixFace('smug', 'horrified', no), [-.5, .1]); fx[0].sweat([.55, 1.62, .9], t, .8); S.cam([.1, 1.5, 4.9 - .35 * k], [.13, 1.2, .6], 38, -.015);
    } else if (t < 16.4) {                                           // he has not run since 1994
      const k = ramp(t, 13.35, 16.4), come = ease(t, 13.35, 13.8), hold = outBack(ramp(t, 14.5, 14.85)), pant = .035 * Math.sin(t * 11); indoors(); amma.root.visible = hero.root.visible = appa.root.visible = true; amma.at(-.62, 0, .95, .7).pose({ ...STAND, rh: [-.2, .98, .34], re: [-1, -.4, 0], lh: [.3, .98, .02], le: [1, 0, -.4], head: [0, .25, 0] }).face('calm', [.7, 0]); amma.grip('r', 1); offHand(mintA, amma, 'r', [0, 0, .02], [.1, 0, .1]);
      hero.at(-.02, 0, .45, .8).pose({ ...STAND, head: [0, .2, 0] }).face(mixFace('deadpan', 'relieved', .5 * hold), [.7, 0]); appa.at(mix(1.6, .84, come), 0, 1.0, mix(-1.4, -.45, come)).pose({ ...STAND, hip: [0, .78 + pant * .3, 0], chest: [.2 + pant, 0, 0], head: [-.2, -.05, 0], rh: [-.3, mix(.9, 1.14, hold), mix(.25, .44, hold)], re: [-1, -.4, 0], lh: [.26, .72, .26] }).face(mixFace('panicked', 'horrified', .5), [-.5, .1]); appa.grip('r', 1); offHand(mintB, appa, 'r', [0, 0, .02], [.1, 0, .1]);
      fx[0].sweat([appa.root.position.x, 1.6, 1.2], t, 1); S.cam([.05, 1.5, 6.1 - .3 * k], [.1, 1.14, .7], 40, .02); S.shake(decay(t, 13.4, .3) * .5, t);
    } else if (t < 18.7) {                                           // exhibit B
      const k = ramp(t, 16.4, 18.7), sniff = 1 - ease(t, 16.9, 17.15), no = 1 - sniff; indoors(); cast.forEach(w => { w.root.visible = true; }); amma.at(0, 0, 1.1, .0).pose({ ...STAND, ...sniffing(sniff, t), lh: [.34, mix(1.0, 1.1, no), .34], le: [1, -.4, 0], head: [.05 * sniff, .0, .05 * no] }).face(mixFace('focused', 'deadpan', no), [0, -.35 * sniff]); amma.grip('r', 1); amma.grip('l', 1); offHand(mintB, amma, 'r', [0, 0, .02], [.1, 0, .1]); offHand(mintA, amma, 'l', [0, 0, .02], [.1, 0, -.1]);
      hero.at(-.72, 0, .5, .55).pose({ ...STAND, head: [.1, .1, 0] }).face(mixFace('deadpan', 'horrified', .5 * no), [.5, 0]); appa.at(.78, 0, .5, -.55).pose({ ...STAND, head: [.1, -.1, 0] }).face(mixFace('panicked', 'deadpan', no), [-.5, 0]); S.cam([0, 1.5, 4.9 - .6 * k], [0, 1.2, .8], 37, 0);
    } else {                                                         // it was here all along, beside the mint of every other evening
      const open = ease(t, 18.85, 19.35), take = ease(t, 20.1, 20.5), show = ease(t, 20.5, 20.9), turn = ease(t, 21.9, 22.3), out = ease(t, 22.5, 22.9), k = ramp(t, 18.7, 24.7); indoors(); cold.open(open); cast.forEach(w => { w.root.visible = true; });
      const shelf = V(FRIDGE[0] - .13, .98, .3); amma.at(.9, 0, .8, mix(.8, .55, show)).pose({ ...STAND, head: [.04 * (1 - show), .1, .05 * Math.sin(t * 3) * show] , rh: [-.3, .98, .02], re: [-1, 0, -.4] }, { lh: V(1.0, 1.1, .62).lerp(shelf, pulse(t, 19.5, 1.2)).lerp(V(1.26, 1.34, 1.1), show) }).face(mixFace('calm', 'relieved', show), [.3 * (1 - show), -.1]); amma.grip('l', take);
      if (take < .5) put(green, [shelf.x, .94, shelf.z - .05], [0, 0, 0], .95); else offHand(green, amma, 'l', [0, 0, .02], [.1, 0, -.1]);
      const sag = .1 * out; hero.at(-.52, 0, 1.15, mix(1.1, .5, turn)).pose({ ...STAND, hip: [0, .8 - sag, 0], chest: [.02 + .22 * out, 0, 0], head: [.0, .35 * turn, .1 * out] }).face(mixFace('horrified', 'deadpan', turn), [.8, 0]); appa.at(.06, 0, .6, mix(.95, .1, turn)).pose({ ...STAND, hip: [0, .8 - sag, 0], chest: [.02 + .15 * out, 0, 0], head: [0, -.45 * turn, -.08 * out], lh: [.34, .74, .1], rh: [-.34, .74, .1] }).face(mixFace('horrified', 'deadpan', turn), [mix(.8, -.8, turn), 0]); if (turn > .95) appa.head.specs('#ffffff', .8 * decay(t, 22.3, .5));
      S.cam([mix(.42, .3, turn), 1.55, 6.5 - .2 * k], [mix(.48, .38, turn), 1.1, .5], 43, .01);
    }
  };
}
