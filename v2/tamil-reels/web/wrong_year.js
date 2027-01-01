// Queue 20: the cheque is from last year. So is the stamp that says so.
import * as THREE from 'three';
import { group, mesh, slab, rod, tone } from './kit.js';
import { skinOf } from './cloth.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, LOOKS, mixFace } from './people.js';
import { buildFx } from './fx.js';
import { clear, put, inHand } from './props.js';
import { buildBank, stamp, cheque } from './places.js';

export const HITS = [], CUTS = [1.05, 1.95, 3.9, 5.3, 6.65, 7.95, 9.2, 11.25, 13.2, 14.35, 15.75];
const pen = () => group(rod(.008, .16, tone(0x1746d8, .3), [0, 0, 0], undefined, 12), rod(.009, .03, tone(0xf4f4f4, .4), [0, -.085, 0], undefined, 12));

export default function (S, ui) {
  const bank = buildBank(), hero = person('hero'), clerk = person('uncle'), friend = person('friend'), fx = [buildFx(), buildFx()], paper = cheque(.46), seal = stamp(), ink = pen(), cast = [hero, clerk, friend], things = [paper.g, seal, ink];
  S.scene.add(bank, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g)); const AT = { clerk: [.72, 0, -.1, -1.0], hero: [-.52, 0, .1, 1.0] };
  const places = () => { hero.root.visible = clerk.root.visible = true; hero.at(...AT.hero); clerk.at(...AT.clerk); };
  // In close-up somebody holds the slip: a fore-arm from below, the fingers behind the paper, the thumb in front of it.
  const grip = who => { const palm = who.arms.r.end.clone(true), arm = who.arms.r.low.clone(true); palm.position.set(0, 0, 0); palm.rotation.set(0, 0, Math.PI); arm.position.set(0, -.02, 0); arm.quaternion.identity(); arm.scale.set(1, 2, 1); const g = group(palm, arm, mesh(new THREE.CapsuleGeometry(.02, .05, 6, 12), skinOf(LOOKS[who === hero ? 'hero' : 'uncle'].skin), [.02, .03, .1], [0, 0, -.25])); S.scene.add(g); return g; };
  const grips = [grip(clerk), grip(hero), grip(hero)];          // the third one writes
  const close = (k, t, lift = 0, x = .2, size = 1.65) => { put(paper.g, [0, 1.5, 2.2], [-.05, 0, .02 * wob(t, 2)], size); put(grips[t < 6.65 ? 0 : 1], [size > 1.2 ? .06 : .03, 1.475 - .121 * size, 2.1], [0, 0, .02 * wob(t, 2)], 1.25); S.cam([x, 1.5 + lift, 3.45 - .12 * k], [x, 1.5 + lift, 2.2], 42, .03); };       // the cheque fills the picture

  return t => {
    fx.forEach(f => f.reset()); clear(cast, things); grips.forEach(g => { g.visible = false; }); paper.g.scale.setScalar(1); S.mood('HALL_TUBE_ON', [0, 0, .2]); ui.glow = .35; ui.dark = .28; paper.set({ seven: t < 6.65 ? 0 : ease(t, 6.95, 7.6), no: t > 9.95 ? 1 : 0 });

    if (t < 1.05) { paper.set({ year: ease(t, .3, .75) }); close(ramp(t, 0, 1.05), t, .1); S.shake(decay(t, .75, .2) * .4, t); }          // the problem itself
    else if (t < 1.95) {                                           // over the glasses
      const push = ease(t, 1.05, 1.3); places(); clerk.pose({ ...STAND, rh: [mix(-.2, -.02, push), 1.16, mix(.34, .62, push)], re: [-1, -.3, 0], lh: [.24, 1.14, .34], le: [1, -.3, 0], chest: [.14, 0, 0], head: [.22, 0, 0] }).face(mixFace('deadpan', 'focused', .3), [0, .55]); put(paper.g, [mix(.3, .06, push), 1.095, .12], [-Math.PI / 2, 0, .5]); hero.pose({ ...STAND, lh: [.2, 1.12, .3], rh: [-.2, 1.12, .3], head: [.05, 0, 0] }).face('calm', [.2, -.2]); S.cam([.16, 1.5, 4.9 - .3 * ramp(t, 0, 1.95)], [.08, 1.43, 0], 38, .02);
    } else if (t < 3.9) {                                          // a man without doubts
      const up = outBack(ramp(t, 2.1, 2.4)); places(); hero.at(-.42, 0, .1, .45).pose({ ...STAND, rh: [-.34, mix(1.0, 1.42, up), .36], re: [-1, -.3, 0], lh: [.28, 1.0, .02], le: [1, 0, -.4], chest: [-.1, 0, 0], head: [-.12, .2, .05 * Math.sin(t * 5)] }).face(mixFace('smug', 'relieved', .2), [.4, 0]); hero.point('r', up); clerk.pose({ ...STAND, head: [.1, 0, 0] }).face('deadpan', [0, 0]); S.cam([-.05, 1.3, 3.6 - .2 * ramp(t, 1.95, 3.9)], [-.32, 1.42, .1], 38, -.04);
    } else if (t < 5.3) {                                          // a man without hope
      const k = ramp(t, 3.9, 5.3); places(); clerk.at(.72, 0, -.1, -.55).pose({ ...STAND, lh: [.32, 1.5 + .05 * Math.sin(t * 9), .34], le: [1, -.3, 0], rh: [-.2, 1.34, .42], re: [-1, -.3, 0], chest: [.06, 0, 0], head: [-.08, 0, .1 * Math.sin(t * 7)] }).face(mixFace('deadpan', 'angry', .45), [-.3, .3 * Math.sin(t * 3)]); inHand(paper.g, clerk, 'r', [0, -.09, .06], [0, -.5, .05 * Math.sin(t * 12)]); hero.pose(STAND).face('calm', [0, 0]); S.cam([.4, 1.68, 3.7 - .25 * k], [.56, 1.65, -.1], 38, .04);
    } else if (t < 6.65) { paper.set({ year: ease(t, 5.45, 5.95) }); close(ramp(t, 5.3, 6.65), t, .1); S.shake(decay(t, 5.95, .2) * .4, t); }
    else if (t < 7.95) {                                           // engineering
      close(ramp(t, 6.65, 7.95), t, .1); const a = ease(t, 6.95, 7.2), b = ease(t, 7.2, 7.6), off = ease(t, 7.62, 7.9), x = mix(mix(.27, .325, a), .305, b) + .5 * off, y = mix(1.632, 1.585, b) + .25 * off;          // the tip draws the seven: across, then down
      put(ink, [x + .099, y + .142, 2.3], [.5, 0, -.55], 1.9); put(grips[2], [x + .125, y + .11, 2.34], [0, 0, 1.05], .8); S.shake(.05 * pulse(t, 6.95, .65), t);
    } else if (t < 9.2) {                                          // adjust!
      const up = outBack(ramp(t, 8.0, 8.25)); places(); hero.at(-.42, 0, .1, .4).pose({ ...STAND, rh: [-.3, mix(.95, 1.1, up), .44], re: [-1, -.3, 0], lh: [.34, 1.3, .34], le: [1, -.3, 0], hipR: [.1, 0, 0], head: [-.05, .1, .14 * Math.sin(t * 6)] }).face(mixFace('relieved', 'panicked', .2), [.5, 0]); inHand(paper.g, hero, 'r', [0, -.06, .07], [0, .1, .06 * Math.sin(t * 10)]); clerk.pose({ ...STAND, head: [.1, 0, 0] }).face('deadpan', [.3, 0]); S.cam([0, 1.5, 4.1 - .2 * ramp(t, 7.95, 9.2)], [-.12, 1.55, .05], 38, .03); hero.head.specs('#fff', 0);
    } else if (t < 11.25) {                                        // the law falls from the sky
      const lift = ease(t, 9.3, 9.7), slam = ease(t, 9.86, 9.95), y = mix(mix(1.3, 2.1, lift), 1.13, slam); places(); put(paper.g, [.1, 1.095, .15], [-Math.PI / 2, 0, .35]); clerk.at(.78, 0, -.1, -.85).pose({ ...STAND, rh: [-.14, y + .12 - .0, mix(.1, .62, slam)], re: [-1, .2, 0], lh: [.3, 1.14, .3], le: [1, -.3, 0], chest: [mix(-.12 * lift, .25, slam), 0, 0], head: [mix(-.1, .12, slam), 0, 0] }).face(mixFace('focused', 'angry', .6), [0, slam ? -.3 : .2]); inHand(seal, clerk, 'r', [0, -.16, .0]); seal.scale.setScalar(1.3);
      hero.pose({ ...STAND, hip: [0, .8 + .12 * pulse(t, 9.95, .25), 0], lh: [.34, mix(1.1, 1.3, slam), .25], rh: [-.34, mix(1.1, 1.3, slam), .25] }).face(slam ? 'horrified' : 'panicked', [.3, -.4]); fx[0].dust([.1, 1.1, .2], t - 9.95, .7); S.cam([.1, 1.5, 4.8 - .4 * ramp(t, 9.2, 11.25)], [.1, 1.42, 0], 40, -.04 * slam); S.shake(decay(t, 9.95, .4) * 2.0, t); ui.flash('#fff', .4 * decay(t, 9.95, .12)); ui.speed(t, .5 * decay(t, 9.95, .8), [560, 980]); bank.rotation.z = 0;
    } else if (t < 13.2) {                                         // next!
      const k = ramp(t, 11.25, 13.2), go = ease(t, 12.0, 13.2); places(); clerk.at(.78, 0, -.1, -.35).pose({ ...STAND, rh: [-.44, 1.62, .1], re: [-.6, -.4, -.3], lh: [.28, 1.1, .3], head: [0, -.3, 0] }).face(mixFace('deadpan', 'angry', .3), [-.6, 0]); clerk.point('r', 1); hero.at(-.45 - .25 * go, 0, .35 + .5 * go, mix(1.0, -.5, go)).pose({ ...STAND, hip: [0, .76, 0], chest: [.22, 0, 0], head: [.35, 0, 0], rh: [-.12, 1.12, .34], lh: [.12, 1.1, .34] }).face(mixFace('panicked', 'deadpan', .5), [0, -.5]); inHand(paper.g, hero, 'r', [.1, -.06, .05], [-.5, -.5 * go, 0]); S.cam([.1, 1.45, 5.1 - .25 * k], [.08, 1.35, 0], 40, 0);
    } else if (t < 14.35) {                                        // wait
      const see = outBack(ramp(t, 13.5, 13.75)), k = ramp(t, 13.2, 14.35); hero.root.visible = clerk.root.visible = true; clerk.at(...AT.clerk).pose(STAND).face('deadpan'); hero.at(-.45, 0, .9, .15).pose({ ...STAND, rh: [-.25, mix(1.0, 1.16, see), .42], lh: [.25, mix(1.0, 1.16, see), .42], re: [-1, -.4, 0], le: [1, -.4, 0], head: [mix(.35, .02, see), 0, .1 * see] }).face(see > .5 ? mixFace('smug', 'panicked', .3) : 'deadpan', [0, mix(-.6, -.25, see)]); put(paper.g, [-.38, mix(.97, 1.13, see), 1.345], [-.12, .15, 0]); S.cam([-.3, 1.4, 4.0 - .3 * k], [-.42, 1.4, .9], 38, .04 * see); S.shake(decay(t, 13.5, .2) * .5, t);
    } else if (t < 15.75) { paper.set({ seven: 1, no: 1, own: ease(t, 14.7, 15.15) }); close(ramp(t, 14.35, 15.75), t, -.02, 0, 1.06); S.shake(decay(t, 15.15, .2) * .5, t); }
    else {                                                         // the same rule for everybody
      const k = ramp(t, 15.75, 17), inn = ease(t, 15.75, 16.35); places(); friend.root.visible = true; clerk.at(.78, 0, -.1, -.45).pose({ ...STAND, rh: [-.16, 1.14, .46], re: [-1, -.3, 0], lh: [.34, 1.2, .3], head: [.2, 0, .03 * wob(t * 2, 1)] }).face('horrified', [0, -.45]); inHand(seal, clerk, 'r', [0, -.08, .05], [2.4, .3, 0]); seal.scale.setScalar(1.5); fx[0].sweat([.78, 1.7, 0], t, 1);
      hero.at(-.42, 0, .1, .8).pose({ ...STAND, hipR: [.25 * inn, 0, 0], rh: [-.1, 1.25, .5], re: [-1, -.3, 0], lh: [.3, 1.15, .4], head: [-.15, 0, .06 * Math.sin(t * 8)] }).face(mixFace('smug', 'relieved', .4), [.4, 0]); hero.point('r', 1); friend.at(mix(-1.9, -.92, inn), .03 * Math.abs(Math.sin(t * 16)) * (1 - inn), -.5, .8).pose({ ...STAND, hipR: [.3 * inn, 0, 0], lh: [.3, 1.1, .3], rh: [-.3, 1.1, .3], head: [-.2, 0, -.1] }).face('relieved', [.5, 0]); S.cam([.1, 1.45, 5.0 - .2 * k], [.08, 1.38, 0], 40, .03); S.shake(decay(t, 15.95, .2) * .4, t); ui.speed(t, .4, [760, 760]);
    }
  };
}
