// Queue 19: a new habit cannot start on a Friday. Nor on a weekend. Nor on that Monday. Appa has seen the calendar.
import * as THREE from 'three';
import { V, group, slab, ring, rod, tone } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, SIT, blend, mixFace } from './people.js';
import { buildHome, NEW_YEAR } from './set.js';
import { buildFx } from './fx.js';
import { calendar, clear, put, inHand, offHand } from './props.js';
import { legPiece, bowl } from './rooms.js';

export const HITS = [], CUTS = [3.8, 5.1, 7.8, 9.0, 11.5, 14.05, 15.9, 18.6, 20.2];
const DAYS = { fri: ['JANUARY', '1', 'FRIDAY'], sat: ['JANUARY', '2', 'SATURDAY'], sun: ['JANUARY', '3', 'SUNDAY'], mon: ['JANUARY', '4', 'MONDAY'], feb: ['FEBRUARY', '1', 'MONDAY'] };
const IN_BED = { hip: [0, .14, 0], hipR: [0, 0, 0], chest: [.05, 0, 0], lh: [.36, .14, .28], rh: [-.36, .14, .28], lf: [.12, .02, .66], rf: [-.12, .02, .66], lk: [.2, 1, 0], rk: [-.2, 1, 0] };

// A banana, peeled down to where he has got.
function banana() { const skin = tone(0xf2cf3a, .6), g = group(), bend = [0, 1, 2, 3].map(i => { const m = slab(.045, .06, .045, i < 2 ? skin : tone(0xfff3cf, .7), [.012 * i * i * .5, i * .05, 0], [0, 0, -.12 * i], .02); g.add(m); return m; }); for (const a of [0, 2.1, 4.2]) g.add(slab(.03, .09, .008, skin, [Math.sin(a) * .045, .055, Math.cos(a) * .045], [Math.cos(a) * 2.3, 0, -Math.sin(a) * 2.3], .003)); return { g, bend }; }

export default function (S, ui) {
  const home = buildHome(NEW_YEAR), hero = person('hero'), friend = person('friend'), appa = person('appa'), fx = [buildFx(), buildFx()], leaf = calendar(), fruit = banana(), leg = legPiece(), dish = bowl(0xc8641e), band = group(ring(.283, .034, tone(0xffe14a, .8), [0, 0, 0], [Math.PI / 2, 0, 0])), cast = [hero, friend, appa], box = group(slab(.72, .2, .5, tone(0x8a5a34, .8), [0, .1, 0], undefined, .02)), strings = group(...[-.17, .17].map(x => rod(.005, 1.6, tone(0x5a4632, .8), [x, .84, 0], undefined, 8))), things = [leaf.g, fruit.g, leg, dish, box]; leaf.g.add(strings);
  band.position.set(0, .185, -.02); hero.head.g.add(band); S.scene.add(home.g, ...cast.map(w => w.root), ...fx.map(f => f.g), ...things);
  const hold = (who, turn = 0, swing = 0) => { inHand(leaf.g, who, 'l', [0, -.06, .05], [0, turn, swing]); };
  // Guna, his banana and the next page: the same picture twice, because he asks the same question twice.
  const asks = (t, at, now, was) => {
    const flip = ease(t, at + .1, at + .42), chew = Math.abs(Math.sin(t * 9)); friend.root.visible = hero.root.visible = true;
    friend.at(.12, 0, 3.0, .05).pose({ ...STAND, lh: [.34, 1.62, .34], le: [1, -.4, 0], rh: flip < 1 ? [mix(-.1, .2, flip), mix(1.2, 1.75, flip), .42] : [-.26, 1.28 + .05 * chew, .34], re: [-1, -.3, 0], head: [0, .18, .12 * ease(t, at + .4, at + .7)] }).face(mixFace('calm', 'relieved', .3), [.35, 0]);
    leaf.set(now, was, flip); hold(friend, 0, .05 * decay(t, at + .4, .4) * Math.sin(t * 40)); leaf.g.scale.setScalar(1.1); leaf.g.position.x += .16; inHand(fruit.g, friend, 'r', [0, -.06, .03]); fruit.bend[3].visible = now !== DAYS.sun;
    hero.at(-.62, 0, 2.75, .45).pose({ ...STAND, rh: [-.16, 1.18, .34], lh: [.2, 1.02, .24], head: [0, .45, 0] }).face('focused', [.8, 0]); S.cam([.36, 1.45, 6.6 - .3 * ramp(t, at, at + 1.2)], [.33, 1.35, 3], 40, .02); S.shake(decay(t, at + .4, .2) * .35, t);
  };

  return t => {
    home.reset(); fx.forEach(f => f.reset()); clear(cast, things); strings.visible = false; home.phone.g.visible = false; home.chair.visible = false; home.lights(0); home.clock.set(7, 5); home.fan.set(t * 6); leaf.g.scale.setScalar(1); leaf.g.rotation.order = 'XYZ'; band.visible = t < 5.1 || (t > 11.5 && t < 14.05); S.mood('DAY_BRIGHT', [0, 0, 3]); ui.glow = .4; ui.dark = .3;

    if (t < 3.8) {                                                 // a champion warms up, and then he reads
      const k = ramp(t, 0, 3.8), hop = t < 1.05 ? Math.abs(Math.sin(t * 12)) : 0, seen = ease(t, 1.0, 1.2), no = ease(t, 2.2, 2.45) * (1 - .0 * t); hero.root.visible = true; put(leaf.g, [.62, 2.02, 2.0]); leaf.set(DAYS.fri); leaf.g.scale.setScalar(1.45); strings.visible = true;
      hero.at(-.3, .09 * hop, 2.7, mix(0, .35, seen)).pose({ ...STAND, lh: [mix(.42, .3, seen), mix(1.2 + .25 * Math.sin(t * 12), 1.0, seen), .25], rh: [mix(-.42, -.24, no), mix(mix(1.2 - .25 * Math.sin(t * 12), 1.0, seen), 1.5, no), mix(.25, .42, no)], re: [-1, -.3, 0], lf: [.12, .16 * Math.max(0, Math.sin(t * 12)) * (1 - seen), 0], rf: [-.12, .16 * Math.max(0, -Math.sin(t * 12)) * (1 - seen), 0], chest: [-.05 * seen, 0, 0], head: [-.05, .3 * seen * (1 - no), .12 * Math.sin(t * 9) * no] }).face(seen < .5 ? mixFace('focused', 'angry', .3) : mixFace('smug', 'panicked', .5 * (1 - no)), [.7 * seen * (1 - no), .3 * seen * (1 - no)]); hero.point('r', no);
      S.cam([.25 - .1 * k, 1.35, 6.3 - .5 * k], [.1, 1.45, 2.6], 40, .02); S.shake(decay(t, 1.05, .3) * .7, t); ui.speed(t, .4 * (1 - seen), [430, 860], '255,220,140');
    } else if (t < 5.1) asks(t, 3.8, DAYS.sat, DAYS.fri);
    else if (t < 7.8) {                                            // on a weekend? is he an animal?
      const k = ramp(t, 5.1, 7.8), up = outBack(ramp(t, 5.15, 5.45)), shudder = .03 * wob(t * 2, 1); hero.root.visible = friend.root.visible = true; hero.at(-2.0, 0, 3.05, Math.PI / 2 - .5).pose({ ...SIT, hip: [0, .58, 0], hipR: [-.25 * up, 0, 0], lh: [.42, mix(.8, 1.35, up) + shudder, .3], rh: [-.42, mix(.8, 1.35, up) - shudder, .3], lf: [.16, .0, .5], rf: [-.16, 0, .5], head: [.02, .2, .1 * Math.sin(t * 6)] }).face(mixFace('horrified', 'panicked', .5), [.2, 0]);
      friend.at(-1.9, 0, 3.75, Math.PI / 2 + .2).pose({ ...SIT, hip: [0, .58, 0], lh: [.3, .7, .3], rh: [-.12, 1.2 + .05 * Math.abs(Math.sin(t * 9)), .3], head: [0, .55, .1] }).face('calm', [.6, 0]); inHand(fruit.g, friend, 'r', [0, -.06, .03]); S.cam([1.15 - .25 * k, 1.35, 4.3], [-1.95, 1.05, 3.35], 42, -.03); S.shake(decay(t, 5.15, .3) * .6, t);
    } else if (t < 9.0) asks(t, 7.8, DAYS.sun, DAYS.sat);
    else if (t < 11.5) {                                           // the law of the land
      const k = ramp(t, 9, 11.5), lift = outBack(ramp(t, 9.05, 9.3)); hero.root.visible = true; hero.at(-.05, 0, 3.0, 0).pose({ ...STAND, rh: [-.36, mix(1.0, 1.5, lift), .32], re: [-1, -.3, 0], lh: [.26, 1.08, .4], le: [1, -.4, 0], chest: [-.05, 0, .04 * Math.sin(t * 5)], head: [-.05, -.1, .1 * Math.sin(t * 5)] }).face([1, 1, .35, .05, -.25, 1.05, .2 + .4 * Math.abs(Math.sin(t * 11)), .8], [-.5, .35]); offHand(leg, hero, 'r', [.05, .24, .03], [0, 0, Math.PI]); leg.scale.setScalar(2.0); offHand(dish, hero, 'l', [0, -.03, .03]); dish.scale.setScalar(1.3);
      S.cam([.12, 1.25, 5.9 - .4 * k], [-.02, 1.42, 3], 38, -.04); ui.glow = .6; ui.speed(t, .35 * decay(t, 9.1, 1.2), [400, 700], '255,220,120');
    } else if (t < 14.05) {                                        // the oath
      const k = ramp(t, 11.5, 14.05), vow = outBack(ramp(t, 11.6, 11.9)), hit = decay(t, 12.9, .5); S.mood('BOSS_RED', [0, 0, 3], .55); S.hemi.intensity += .3; hero.root.visible = friend.root.visible = true; put(box, [-.13, 0, 2.93], [0, .1, 0]); hero.at(-.15, .22, 2.9, 0).pose({ ...STAND, rh: [-.34, mix(1.0, 1.9, vow), .12], re: [-1, 0, -.2], lh: [.28, .98, .04], le: [1, 0, -.4], chest: [-.1, 0, 0], head: [-.16, .1, 0], lf: [.24, 0, .1], rf: [-.2, 0, -.1] }).face(mixFace('focused', 'angry', .45), [.1, .4]);
      friend.at(.62, 0, 2.7, -.45).pose({ ...STAND, lh: [.2, 1.2 + .07 * Math.sin(t * 18), .32], rh: [-.02, 1.2 - .05 * Math.sin(t * 18), .32], head: [-.1, -.15, .08 * Math.sin(t * 4)] }).face('relieved', [-.5, .3]); S.cam([.35 - .3 * k, .55, 5.9 - .6 * k], [.05, 1.5, 2.9], 44, .06 - .1 * k); S.shake(.04 + hit * .8, t); ui.speed(t, .55, [470, 700], '255,190,150'); ui.flash('#fff', .5 * decay(t, 12.9, .15));
    } else if (t < 18.6) {                                         // Monday
      const late = t > 15.9, peek = late ? outBack(ramp(t, 16.0, 16.25)) * (1 - ease(t, 18.1, 18.4)) : 0, k = late ? ramp(t, 15.9, 18.6) : ramp(t, 14.05, 15.9); S.mood('DAY_BRIGHT', [0, 0, -3]); friend.root.visible = true; leaf.set(DAYS.mon); home.clock2.set(late ? 11 : 10, late ? 40 : 5);
      friend.at(.98, 0, -2.95, -.75).pose({ ...STAND, rh: [-.34, 1.66, .36], re: [-1, -.4, 0], lh: [.3, 1.25 + .08 * Math.sin(t * 11), .3], head: [.12, -.2, .06 * Math.sin(t * 8)] }).face(late ? mixFace('deadpan', 'calm', .3) : 'relieved', [-.5, -.3]); inHand(leaf.g, friend, 'r', [0, -.06, .06], [0, -.35, .04 * Math.sin(t * 12)]); leaf.g.scale.setScalar(1.05); leaf.g.position.x -= late ? 0 : .14;
      home.sheet(1, t, .004 * wob(t, 1) * (1 - peek), .6 * peek); if (late && peek > .02) { hero.root.visible = true; hero.show('head'); hero.at(-.2, mix(.1, .42, peek), -4.02, .25).pose({ hip: [0, 0, 0], chest: [0, 0, 0], head: [-.1, .3 * Math.sin(t * 2.2), .14] }).face(mixFace('deadpan', 'smug', .5), [.6 * Math.sin(t * 2.2), .1]); }
      if (late) S.cam([.42, 1.55, -.85 - .15 * k], [.36, 1.1, -3.6], 47, .03); else S.cam([.6 - .1 * k, 1.55, -.55], [.5, 1.12, -3.4], 47, -.03); S.shake(decay(t, 14.08, .25) * .4, t);
    } else {                                                       // the man who reads calendars
      const near = t > 20.2, k = near ? ramp(t, 20.2, 21.5) : ramp(t, 18.6, 20.2), turn = outBack(ramp(t, 18.75, 19.05)); S.mood('DAY_BRIGHT', [0, 0, -3]); home.sheet(1, 0, 0, 0, 1); appa.root.visible = hero.root.visible = true; leaf.set(DAYS.feb, DAYS.mon, ease(t, 18.65, 19.0));
      hero.at(-.2, .55, -3.95, .2).pose({ ...IN_BED, head: [-.1, .5, .02 * wob(t * 2, 2)], lh: [.2, .5, .3], rh: [-.2, .5, .3] }).face(t < 19.9 ? 'panicked' : 'horrified', [.7, .3]); fx[0].sweat([-.2, 1.5, -3.9], t, near ? 0 : ease(t, 19.7, 20.0));
      appa.at(.98, 0, -2.95, -.55).pose({ ...STAND, rh: [mix(-.3, -.33, turn), mix(1.5, 1.66, turn), .38], re: [-1, -.4, 0], lh: [.27, .98, .0], le: [1, 0, -.5], head: [.08, near ? .1 : -.25, 0] }).face(near ? mixFace('deadpan', 'smug', .55 * ease(t, 20.6, 21)) : 'deadpan', near ? [.3, 0] : [-.5, -.1]); inHand(leaf.g, appa, 'r', [0, -.06, .06], [0, -.3, 0]); leaf.g.scale.setScalar(1.1); leaf.g.position.x -= .04; appa.head.specs('#e8f2ff', .8 * pulse(t, 20.65, .5));
      if (near) { const p = V(1.0, 1.55, -2.9); S.cam([.78 - .04 * k, 1.5, -.55 - .1 * k], [p.x - .18, 1.42, p.z], 41, 0); } else S.cam([.5, 1.5, -.35 - .15 * k], [.52, 1.2, -3.4], 49, .02); S.shake(decay(t, 18.65, .25) * .5 + decay(t, 20.22, .2) * .5, t); ui.speed(t, .4 * decay(t, 20.2, .8), [600, 800]);
    }
  };
}
