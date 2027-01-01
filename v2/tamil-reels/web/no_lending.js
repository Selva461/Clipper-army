// Queue 10: the bank of Bala is closed. The camera is the mirror, and mirrors show who stands behind you.
import * as THREE from 'three';
import { group, slab, mesh, ball, tone } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, mixFace } from './people.js';
import { buildHome, smartphone, NEW_YEAR } from './set.js';
import { buildFx } from './fx.js';
import { buildBike } from './outside.js';
import { label, words, clear, put, inHand } from './props.js';
import { buildPump } from './places.js';
import { note } from './rooms.js';

export const HITS = [], CUTS = [2.9, 5.3, 8.6, 10.3, 13.0, 14.35];
export const MAP = { at: 5.3, from: 'home', to: 'pump' };
const NO = [3.05, 3.6, 4.15];

export const JOKES = [[0, 5.3, 'float', 'the frame of the mirror'], [14.35, 18, 'float', 'the frame of the mirror']];        // rules of physics.js that are broken on purpose, in scene time
export default function (S, ui) {
  const home = buildHome(NEW_YEAR), pump = buildPump({ signAt: [-.58, 2.68, 0], signSize: .7 }), bike = buildBike(0x1f9e96), hero = person('hero'), friend = person('friend'), appa = person('appa'), fx = [buildFx(), buildFx()], phone = smartphone(), phone2 = smartphone(), cast = [hero, friend, appa], notes = [note(), note(), note(), note(), note()];
  const towel = group(slab(.09, .42, .04, tone(0xf4f1e8, .95), [-.13, .22, .17], [-.05, 0, .06], .02), slab(.09, .42, .04, tone(0xf4f1e8, .95), [.13, .22, .17], [-.05, 0, -.06], .02), slab(.36, .09, .09, tone(0xf4f1e8, .95), [0, .47, -.06], undefined, .04)); hero.chest.add(towel);
  const frame = group(), teak = tone(0x8a4a22, .35); for (const x of [-1, 1]) frame.add(slab(.09, 1.72, .06, teak, [x * .47, 0, 0], undefined, .02)); for (const y of [-1, 1]) frame.add(slab(1.03, .09, .06, teak, [0, y * .84, 0], undefined, .02)); for (const x of [-1, 1]) for (const y of [-1, 1]) frame.add(ball(.05, tone(0xe0b040, .3, .8), [x * .47, y * .84, .02])); const shineM = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .07, depthWrite: false }); for (const [x, w] of [[-.16, .12], [.02, .05]]) { const q = new THREE.Mesh(new THREE.PlaneGeometry(w, 2.1), shineM); q.position.set(x, 0, -.01); q.rotation.z = -.5; frame.add(q); }
  const ice = group(mesh(new THREE.ConeGeometry(.05, .16, 20), tone(0xd99a4a, .8), [0, 0, 0], [Math.PI, 0, 0]), ball(.065, tone(0xff9ac0, .5), [0, .11, 0]), ball(.05, tone(0xfff3d8, .5), [0, .19, 0])), book = group(slab(.3, .4, .03, tone(0x8a1420, .6), [0, 0, -.02], undefined, .01), label(.27, .37, 540, 740, (c, w, h) => { c.fillStyle = '#fff8e6'; c.fillRect(0, 0, w, h); words(c, 'கடன்', w / 2, 90, 110, '#c3141c', 'center'); c.fillStyle = '#c3141c'; c.fillRect(40, 160, w - 80, 6); words(c, 'BALA', w / 2, 290, 130, '#1b1d26', 'center'); words(c, '₹500', w / 2, 450, 170, '#c3141c', 'center'); words(c, '2024-ல இருந்து', w / 2, 630, 62, '#1b1d26', 'center', w - 60); }));
  const things = [phone.g, phone2.g, ...notes, frame, ice, book]; S.scene.add(home.g, pump, bike.g, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g));
  const mirror = (x, y, z, look) => { S.cam([x, y, z], look, 40, 0); put(frame, [x, y + (look[1] - y) * (1.2 / (z - look[2])), z - 1.2], [0, 0, 0]); frame.scale.set(.56, .56, 1); };
  const boxing = (t, hit) => { const j = Math.sin(t * 13); hero.at(0, .04 * Math.abs(Math.sin(t * 9)), 3, 0).pose({ ...STAND, hip: [.03 * Math.sin(t * 9), .77, 0], lh: [.2, 1.24, .34 + .16 * Math.max(0, j)], rh: [-.2, 1.24, .34 + .16 * Math.max(0, -j) + .3 * hit], le: [1, -.5, 0], re: [-1, -.5, 0], chest: [.08, .12 * j, 0], head: [.05 - .1 * hit, .04 * j, 0], lf: [.16, 0, .12], rf: [-.16, 0, -.1] }); };

  return t => {
    const away = t >= 5.3 && t < 10.3; home.reset(); fx.forEach(f => f.reset()); clear(cast, things); home.g.visible = !away; pump.visible = bike.g.visible = away; home.phone.g.visible = home.chair.visible = false; home.lights(0); home.fan.set(t * 6); home.clock.set(9, 30); S.mood('DAY_BRIGHT', [0, 0, away ? 1 : 3]); ui.glow = .4; ui.dark = .28; phone.g.scale.setScalar(1.3); phone2.g.scale.setScalar(1.3); towel.visible = true;

    if (t < 2.9) {                                                 // round one, against himself
      const k = ramp(t, 0, 2.9); hero.root.visible = true; boxing(t, 0); hero.face(mixFace('focused', 'angry', .6), [0, 0]); mirror(0, 1.42, 6.1 - .3 * k, [0, 1.42, 3]); fx[0].sweat([0, 1.65, 3.1], t, .8); S.shake(.04, t);
    } else if (t < 5.3) {                                          // no, no, no
      const n = NO.filter(a => t >= a).length, at = NO[n - 1] ?? 2.9, hit = n ? decay(t, at, .45) : 0, soft = ease(t, 4.9, 5.15); hero.root.visible = true; boxing(t * .6, hit); hero.face(mixFace('angry', 'focused', .2), [soft * .5, -soft * .3]); hero.point('r', 1); mirror(0, 1.45, 5.5 - .28 * n - .12 * hit, [0, 1.5, 3]); S.shake(hit * .9, t); ui.speed(t, .7 * hit, [540, 760], '255,200,170'); if (n) ui.sticker('NO!', [[250, 830, 540][n - 1], [520, 560, 420][n - 1]], 150 * outBack(ramp(t, at, at + .14)) * (1 - ease(t, at + .42, at + .54)), '#ff3b2e', [-.15, .15, 0][n - 1]);
    } else if (t < 10.3) {                                         // the victim
      const near = t >= 8.6, k = near ? ramp(t, 8.6, 10.3) : ramp(t, 5.3, 8.6), lick = near ? Math.max(0, Math.sin((t - 8.6) * 5)) * (t > 9.7 ? 1 : .3) : 0, sob = .03 * Math.sin(t * 14); put(pump, [.78, 0, -.5]); bike.g.position.set(-1.05, 0, .1); bike.g.rotation.set(0, .5, 0); friend.root.visible = true; friend.at(.02, 0, 1.2, .05).pose({ ...STAND, lh: [.25, 1.52, .06], le: [1, -.5, .2], rh: [mix(-.34, -.1, lick), mix(1.12, 1.36, lick), mix(.36, .38, lick)], re: [-1, -.4, 0], chest: [.05 + sob, 0, 0], head: [-.06, -.08, -.08 + sob] }).face(near ? mixFace('smug', 'relieved', .3 + .5 * lick) : [1.2, .95, .1, .1, -.7, .8, .2, -.9], [near ? -.3 : 0, near ? 0 : .35]); inHand(phone2.g, friend, 'l', [0, -.02, .05], [0, -1.2, .1]); inHand(ice, friend, 'r', [0, -.06, .05]); ice.scale.setScalar(1.35); if (!near) fx[0].sweat([0, 1.6, 1.3], t, .5);
      if (near) S.cam([-.05, 1.45, 3.9 - .2 * k], [0, 1.45, 1.2], 38, .04); else S.cam([.2, 1.3, 5.6 - .6 * k], [.02, 1.36, 1.1], 40, -.02); S.shake(decay(t, 5.32, .2) * .3, t);
    } else if (t < 13.0) {                                         // butter
      const k = ramp(t, 10.3, 13), melt = outBack(ramp(t, 10.4, 10.8)), sent = t - 11.95; hero.root.visible = true; towel.visible = false; hero.at(0, 0, 3, .08).pose({ ...STAND, hip: [0, .78, 0], hipR: [0, 0, .06 * Math.sin(t * 4)], rh: [-.04, 1.22 + .04 * Math.sin(t * 20) * pulse(t, 11.6, .4), .44], re: [-1, -.3, 0], lh: [.16, 1.14, .4], le: [1, -.3, 0], head: [.06, 0, .16 * melt * Math.sin(t * 3)] }).face(mixFace('angry', 'relieved', melt), [0, -.2]); inHand(phone.g, hero, 'l', [0, -.07, .05], [-.5, Math.PI, 0]); notes.forEach((n, i) => { const a = (sent - i * .1) / .9; if (a > 0 && a < 1) { put(n, [mix(.15, [-.95, .95, -.7, .75, .85][i], a ** .35), mix(1.15, 2.9, a), mix(3.45, 4.1, a)], [0, .4 * Math.sin(t * 9 + i), .5 * Math.sin(t * 12 + i)], 1.1); } }); S.cam([.1, 1.35, 5.9 - .5 * k], [0, 1.45, 3], 38, .03); S.shake(decay(t, 11.95, .2) * .5, t); ui.glow = .6;
    } else if (t < 14.35) {                                        // the other hand knows better
      const slap = ease(t, 13.12, 13.22), b = decay(t, 13.22, .35); hero.root.visible = true; towel.visible = false; hero.at(0, 0, 3, .1).pose({ ...STAND, hip: [0, .78 - .05 * b, 0], rh: [mix(-.5, -.06, slap), mix(1.5, 1.62, slap), mix(.3, .36, slap)], re: [-1, -.2, 0], lh: [.28, 1.0, .1], chest: [-.1 * b, 0, 0], head: [-.25 * b + .12, 0, .05] }).face(slap ? 'bliss' : 'panicked', [0, 0]); hero.head.face([1, 1, .97, -.03, .2, 1, .05, -1]); fx[1].sparks([-.02, 1.66, 3.4], t - 13.22, .5); S.cam([-.05, 1.45, 5.2 - .2 * ramp(t, 13, 14.35)], [0, 1.45, 3], 38, -.03 * slap); S.shake(b * 1.3, t);
    } else {                                                       // who else is in the mirror
      const k = ramp(t, 14.35, 18), rise = ease(t, 14.45, 15.0), turn = ease(t, 16.4, 16.7); hero.root.visible = appa.root.visible = true; towel.visible = false; hero.at(-.27, 0, 3, 0).pose({ ...STAND, lh: [.2, .85, .2], rh: [-.24, 1.1, .3], head: [0, 0, .02 * wob(t * 2, 1)] }).face(mixFace('panicked', 'horrified', ease(t, 14.9, 15.2)), [.6, .2]); appa.at(mix(1.35, .27, rise), .02 * Math.abs(Math.sin(t * 14)) * (1 - rise), 2.35, -.06).pose({ ...STAND, lh: [mix(.3, .15, turn), mix(.9, 1.0, turn), mix(.3, .56, turn)], le: [1, -.3, 0], rh: [-.28, .98, .02], re: [-1, 0, -.4], head: [.06, -.1, .05 * Math.sin(t * 1.8)] }).face(mixFace('deadpan', 'smug', .35 * turn), [-.35, 0]); appa.head.specs('#fff', .6 * pulse(t, 15.0, .5)); if (turn > .02) put(book, [.17, mix(.5, 1.13, turn), 2.9], [0, -.05, .04 * Math.sin(t * 5)]); fx[0].sweat([-.45, 1.6, 3.1], t, rise * (1 - turn)); mirror(0, 1.45, 6.0 - .5 * k, [0, 1.48, 3]); S.shake(decay(t, 14.9, .25) * .5, t); ui.dark = .28 + .2 * rise;
    }
  };
}
