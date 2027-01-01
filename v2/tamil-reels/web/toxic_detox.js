// Queue 8: Nila throws the fake people out at midnight. One of them has a father with a car.
import * as THREE from 'three';
import { group, mesh, slab, rod, ball, glow, tone } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, SIT, mixFace } from './people.js';
import { buildHome, smartphone, NEW_YEAR } from './set.js';
import { lathe } from './home.js';
import { clothOf } from './cloth.js';
import { buildFx } from './fx.js';
import { table, label, words, clear, put, inHand } from './props.js';

export const HITS = [], CUTS = [3.75, 6.6, 8.45, 11.1, 13.2, 15.85];
const SOFA = [-1.98, 0, 0], FACING = Math.PI / 2;

export function shades() { const black = tone(0x0d0e12, .15, .4), g = group(slab(.07, .022, .02, black, [0, .05, .31], undefined, .006)); for (const x of [-1, 1]) g.add(slab(.19, .13, .022, black, [x * .118, .03, .305], [0, 0, x * -.06], .045), slab(.012, .018, .26, black, [x * .262, .05, .18], undefined, .004)); return g; }

export const JOKES = [[0, 3.75, 'float', 'her post as big as a board']];        // rules of physics.js that are broken on purpose, in scene time
export default function (S, ui) {
  const home = buildHome(NEW_YEAR), nila = person('thangachi'), hero = person('hero'), fx = [buildFx(), buildFx()], phone = smartphone('4:02'), phone2 = smartphone('4:02'), cool = shades(), cool2 = shades(), cast = [nila, hero];
  const candle = group(rod(.035, .16, tone(0xf4ead2, .7), [0, .08, 0]), rod(.07, .015, tone(0xc89a2a, .3, .7), [0, .005, 0])), flame = mesh(new THREE.SphereGeometry(.026, 14, 12), glow(0xffb03a, 3), [0, .2, 0]), light = new THREE.PointLight(0xffa04a, 1.6, 4, 1.4); light.position.set(0, .3, .1); candle.add(flame, light);
  const post = label(.86, .62, 860, 620, (g, w, h) => { g.fillStyle = '#fff'; g.beginPath(); g.roundRect(6, 6, w - 12, h - 12, 54); g.fill(); g.fillStyle = '#d8226a'; g.beginPath(); g.arc(86, 92, 48, 0, 7); g.fill(); words(g, 'N', 86, 98, 62, '#fff', 'center'); words(g, 'Nila', 158, 72, 54, '#1b1d26'); words(g, '12:01 AM', 158, 124, 36, '#8a90a0'); words(g, 'FAKE PEOPLE: OUT.', w / 2, 262, 90, '#1b1d26', 'center', w - 70); words(g, 'PROTECTING', w / 2, 384, 92, '#d8226a', 'center', w - 70); words(g, 'MY PEACE.', w / 2, 490, 92, '#d8226a', 'center', w - 70); }, true);
  const comb = group(slab(.17, .035, .012, tone(0x1c1d22, .4), [0, 0, 0], undefined, .005)); for (let i = 0; i < 12; i++) comb.add(slab(.005, .05, .008, tone(0x1c1d22, .4), [-.075 + i * .0136, -.035, 0], undefined, .002));
  const stool = table(.34, .34, 1.0); nila.head.g.add(cool); hero.head.g.add(cool2); const things = [phone.g, phone2.g, candle, post, comb, stool]; S.scene.add(home.g, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g));
  // Seated, the skirt lies over both thighs and hangs from the knees.
  const cloth = clothOf(0x24427c, { side: THREE.DoubleSide }), lap = ['l', 'r'].flatMap(side => { const thigh = lathe([[.001, .06], [.13, .05], [.15, 0], [.155, -.2], [.15, -.36], [.11, -.43], [.001, -.45]], cloth), shin = lathe([[.001, .08], [.1, .06], [.135, 0], [.15, -.14], [.165, -.24], [.155, -.245]], cloth); nila.legs[side].up.add(thigh); nila.legs[side].low.add(shin); return [thigh, shin]; });
  const sits = (z, turn, more) => nila.at(SOFA[0] + .05, .1, z, FACING + turn).pose({ ...SIT, hip: [0, .6, 0], lf: [.11, .18, .46 ], rf: [-.11, .18, .46], ...more }), onSofa = (z, turn, more) => hero.at(SOFA[0], 0, z, FACING + turn).pose({ ...SIT, hip: [0, .58, 0], ...more });

  return t => {
    home.reset(); fx.forEach(f => f.reset()); clear(cast, things); home.phone.g.visible = false; home.chair.visible = false; home.lights(0); home.fan.set(t * 6); home.clock.set(t < 3.75 ? 12 : 4, t < 3.75 ? 1 : 2); cool.visible = cool2.visible = false; lap.forEach(m => { m.visible = t >= 3.75 && t < 13.2; }); phone.g.scale.setScalar(1.25); phone2.g.scale.setScalar(1.25); S.mood('DAY_BRIGHT', [0, 0, 3]); ui.glow = .4; ui.dark = .3;

    if (t < 3.75) {                                                // a decree, by candlelight
      const k = ramp(t, 0, 3.75), send = outBack(ramp(t, 1.75, 2.05)), wind = .05 * Math.sin(t * 9); S.mood('HORROR_DARK', [0, 0, 3], 1.5); S.hemi.intensity += .25; nila.root.visible = true; put(candle, [-.42, 1.02, 3.3]); flame.scale.set(1, 1.6 + .3 * wob(t * 2, 1), 1); light.intensity = 2.2 + .3 * wob(t * 2, 2); put(stool, [-.42, 0, 3.3]);
      nila.at(-.14, 0, 2.9, .1).pose({ ...STAND, rh: [mix(-.14, -.42, send), mix(1.18, 1.95, send), mix(.4, .22, send)], re: [-1, -.3, 0], lh: [.28, 1.0, .02], le: [1, 0, -.4], chest: [-.08, 0, 0], head: [-.12, .1 * Math.sin(t * 2), wind] }).face(mixFace('focused', 'angry', .35 + .2 * Math.sin(t * 4)), [.2, .2]); inHand(phone.g, nila, 'r', [0, -.1, .07], [0, -.2, 0]); phone.set('feed', 1, 0);
      if (send > .02) put(post, [.56, mix(1.3, 1.72, send), 2.6], [0, -.1, .03 * Math.sin(t * 3)], Math.max(.01, .8 * send)); S.cam([.26, 1.05, 6.6 - .5 * k], [.2, 1.46, 2.9], 40, .03); S.shake(decay(t, 1.85, .35) * .9, t); ui.speed(t, .4 * send, [700, 620], '255,190,120'); ui.flash('#ffd9a0', .4 * decay(t, 1.8, .2));
    } else if (t < 8.45) {                                         // sixteen hours later
      const near = t > 6.6, k = near ? ramp(t, 6.6, 8.45) : ramp(t, 3.75, 6.6), giggle = .03 * Math.sin(t * 22) * pulse(t % 1.3, .1, .8), kick = Math.sin(t * 6); nila.root.visible = true; sits(3.35, near ? .1 : -.15, { lf: [.11, .2 + .07 * kick, .5], rf: [-.11, .2 - .07 * kick, .5], lh: [.27, 1.52, .04], le: [1, -.5, .2], rh: [-.34, 1.24 + .12 * Math.sin(t * 7), .28], re: [-1, -.3, 0], chest: [giggle, 0, .05 * Math.sin(t * 3)], head: [giggle, .1, -.16 + .06 * Math.sin(t * 4)] }).face(mixFace('relieved', 'bliss', .25 + .2 * Math.sin(t * 3)), [.5 * Math.sin(t * 1.7), .3]); inHand(phone.g, nila, 'l', [.0, -.02, .05], [0, FACING - 1.2, .1]); phone.set('idle', .6);
      if (near) S.cam([.35 - .2 * k, 1.5, 3.75], [-1.95, 1.3, 3.35], 36, -.03); else S.cam([.95 - .25 * k, 1.25, 4.1], [-1.95, 1.05, 3.35], 42, .03); ui.glow = .6;
    } else if (t < 11.1) {                                         // the other end of the sofa has a memory
      const k = ramp(t, 8.45, 11.1), slow = ease(t, 8.6, 9.1); nila.root.visible = hero.root.visible = true; sits(3.02, .35, { lh: [.27, 1.52, .04], le: [1, -.5, .2], rh: [-.2, 1.1, .3], head: [0, mix(-.1, -.5, ease(t, 10.3, 10.6)), -.1] }).face(t < 10.3 ? 'bliss' : mixFace('panicked', 'angry', .4), [t < 10.3 ? 0 : -.7, 0]); inHand(phone.g, nila, 'l', [0, -.02, .05], [0, FACING - 1.2, .1]);
      onSofa(3.82, -.1, { lh: [.16, .98, .34], rh: [mix(-.16, -.36, slow), mix(.98, 1.3, slow), .46], re: [-1, -.3, 0], head: [.02, mix(0, .42, slow), .12 * slow] }).face(mixFace('calm', 'focused', slow), [.6 * slow, 0]); hero.point('r', slow); inHand(phone2.g, hero, 'l', [.06, -.1, .03], [-.5, FACING, 0]); S.cam([1.35 - .3 * k, 1.35, 3.4], [-1.95, 1.15, 3.36], 42, .02);
    } else if (t < 13.2) {                                         // shh!
      const jab = outBack(ramp(t, 11.15, 11.4)), horn = Math.max(pulse(t, 11.95, .25), pulse(t, 12.3, .4)); nila.root.visible = hero.root.visible = true; sits(3.3, .42, { hipR: [.12, 0, 0], rh: [mix(-.3, -.04, jab), mix(1.0, 1.36, jab), .4], re: [-1, -.3, 0], lh: [.2, 1.12, .36], le: [1, -.3, 0], head: [.06, -.1, .04 * wob(t * 2, 1)] }).face(mixFace('angry', 'panicked', .3), [-.3, 0]); nila.point('r', jab); inHand(phone.g, nila, 'l', [.06, -.1, .03], [0, FACING, 0]);
      onSofa(3.92, -.35, { lh: [.34, 1.1, .2], rh: [-.34, 1.1, .2], head: [-.12, .45, 0], hipR: [-.2 * jab, 0, 0] }).face('panicked', [.5, 0]); S.cam([1.1 - .15 * ramp(t, 11.1, 13.2), 1.4, 3.5], [-1.95, 1.2, 3.53], 42, -.05); S.side.color.set(0xfff0c0); S.side.intensity += 3.5 * horn; S.shake(decay(t, 11.15, .25) * .6 + .15 * horn, t); ui.flash('#fff3c8', .28 * horn);
    } else if (t < 15.85) {                                        // the philosophy
      const k = ramp(t, 13.2, 15.85), on = outBack(ramp(t, 13.95, 14.2)), up = outBack(ramp(t, 14.4, 14.65)); nila.root.visible = true; cool.visible = on > .02; cool.position.y = .5 * (1 - on); nila.at(0, 0, 3, .05).pose({ ...STAND, rh: [mix(-.3, -.38, up), mix(1.0, 1.66, up), .25], re: [-1, -.3, 0], lh: [.28, 1.0, .02], le: [1, 0, -.4], chest: [-.06, .1 * Math.sin(t * 2.4), 0], head: [-.05, 0, .09 * Math.sin(t * 4)] }).face(mixFace('smug', 'relieved', .25), [0, 0]);  S.cam([.2 - .25 * k, 1.1, 5.6 - .4 * k], [0, 1.3, 3], 38, .04 * (1 - k)); S.shake(decay(t, 14.15, .2) * .5, t); ui.glow = .6; ui.speed(t, .4 * decay(t, 14.4, 1), [540, 760], '255,220,140');
    } else {                                                       // room for one more hypocrite
      const k = ramp(t, 15.85, 18), inn = outBack(ramp(t, 15.88, 16.2)), hair = Math.sin(t * 9); nila.root.visible = hero.root.visible = true; cool.visible = cool2.visible = true; cool.position.y = 0; hero.at(mix(-1.6, -.3, inn), .04 * Math.abs(Math.sin(t * 9)), 3.25, .25).pose({ ...STAND, rh: [-.24, 1.9 + .05 * hair, .12 + .1 * hair], re: [-1, 0, -.1], lh: [.3, 1.2, .3], le: [1, -.3, 0], chest: [.05, 0, .05 * hair], head: [.05, .25, .08 * hair] }).face(mixFace('relieved', 'smug', .4), [.5, -.2]); inHand(comb, hero, 'r', [0, -.1, .03], [0, 0, .2 * hair]); comb.scale.setScalar(1.3);
      const slow = ease(t, 17.0, 17.4); nila.at(.48, 0, 2.95, -.2).pose({ ...STAND, lh: [.28, 1.0, .02], rh: [-.28, 1.0, .02], le: [1, 0, -.4], re: [-1, 0, -.4], head: [.02, -.55 * slow, 0] }).face('deadpan', [0, 0]); S.cam([.02, 1.3, 6.9 - .3 * k], [.02, 1.36, 3.05], 41, -.02); S.shake(decay(t, 16.1, .25) * .5, t); ui.streaks(t, .5 * (1 - ramp(t, 15.85, 16.2)));
    }
  };
}
