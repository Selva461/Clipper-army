// Queue 6: the Goa plan of two friends, and the Goa plan of 1995.
import * as THREE from 'three';
import { group, mesh, slab, tone } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, SIT, mixFace } from './people.js';
import { smartphone } from './set.js';
import { buildFx } from './fx.js';
import { glass, label, words, clear, put, inHand, newspaper } from './props.js';
import { buildTeaStall, stallBench } from './places.js';
import { shades } from './toxic_detox.js';

export const HITS = [], CUTS = [2.45, 4.4, 6.35, 8.25, 11.15, 13.5, 15.8, 18.0];
export const MAP = { at: 6.35, from: 'stall', to: 'goa', back: true };                 // the nearest they ever get to Goa
const travelBag = (color, text) => { const g = group(slab(.62, .34, .28, tone(color, .7), [0, .19, 0], undefined, .07), slab(.3, .025, .03, tone(0x2a1c14, .6), [0, .42, 0], undefined, .01)); for (const x of [-.14, .14]) g.add(slab(.025, .09, .03, tone(0x2a1c14, .6), [x, .38, 0], undefined, .008)); const s = label(.5, .2, 500, 200, (c, w, h) => { c.fillStyle = '#fff6dc'; c.fillRect(0, 0, w, h); words(c, text, w / 2, h / 2 + 8, 128, '#b3261e', 'center', w - 30); }); s.position.set(0, .2, .146); g.add(s); return g; };
const sunHat = () => { const straw = tone(0xe0b866, .9), g = group(mesh(new THREE.CylinderGeometry(.47, .5, .025, 48), straw, [0, .17, 0]), mesh(new THREE.SphereGeometry(.3, 36, 18, 0, Math.PI * 2, 0, Math.PI / 2), straw, [0, .17, 0]), mesh(new THREE.CylinderGeometry(.302, .305, .06, 40, 1, true), tone(0xd8226a, .6), [0, .215, 0])); g.rotation.x = -.14; return g; };

export const JOKES = [[8.25, 11.15, 'float', 'a message as big as a board']];        // rules of physics.js that are broken on purpose, in scene time
export default function (S, ui) {
  const stall = buildTeaStall(), hero = person('hero'), friend = person('friend'), appa = person('appa'), fx = [buildFx(), buildFx()], phone = smartphone(), teas = [glass(), glass(), glass()], seat = stallBench(1.5), seat2 = stallBench(1.1), kit = travelBag(0x2f8c7a, 'GOA'), kit2 = travelBag(0xe0832a, 'GOA!!'), old = travelBag(0x7a5a3a, 'GOA 1995'), paper = newspaper(), cool = shades(), hat = sunHat(), cast = [hero, friend, appa];
  const chat = label(.95, .5, 950, 500, (c, w, h) => { c.fillStyle = '#fff'; c.beginPath(); c.roundRect(8, 8, w - 16, h - 16, 60); c.fill(); c.fillStyle = '#1f8a5b'; c.beginPath(); c.arc(110, 120, 62, 0, 7); c.fill(); words(c, 'அ', 110, 126, 76, '#fff', 'center'); words(c, 'அம்மா', 200, 120, 78, '#1f8a5b'); words(c, 'கோவால மழை.', w / 2, 264, 104, '#1b1d26', 'center', w - 70); words(c, 'வீட்ல இரு!', w / 2, 396, 120, '#c3141c', 'center', w - 70); }, true);
  chat.material.alphaTest = .5; appa.head.g.add(cool, hat); appa.head.worn.visible = false; const things = [phone.g, ...teas, seat, seat2, kit, kit2, old, paper, chat]; S.scene.add(stall, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g));
  const pair = () => { hero.root.visible = friend.root.visible = true; put(seat, [-.1, 0, 1.1]); put(kit, [-.95, 0, 1.45], [0, .35, 0]); put(kit2, [.72, 0, 1.5], [0, -.3, 0]); };
  const flat = f => { f[3] = Math.min(f[3], -.02); return f; };          // raised eyebrows would come through the hat
  const sits = (who, x, turn, more) => who.at(x, 0, 1.1, turn).pose({ ...SIT, hip: [0, .6, 0], ...more });

  return t => {
    fx.forEach(f => f.reset()); clear(cast, things); cool.visible = hat.visible = false; S.mood('DAWN', [0, 0, 1]); ui.glow = .5; ui.dark = .28; phone.g.scale.setScalar(1.3); teas.forEach(g => g.scale.setScalar(1.25));

    if (t < 2.45) {                                                // cheers
      const k = ramp(t, 0, 2.45), up = outBack(ramp(t, .1, .4)), clink = decay(t, .95, .35), meet = ease(t, .7, .95); pair(); sits(friend, .28, -.45, { rh: [mix(-.3, -.16, meet), mix(1.1, 1.62, up), mix(.3, .46, meet)], re: [-1, -.3, 0], lh: [.5, 1.35 + .1 * Math.sin(t * 9), .1], head: [-.1, -.1, .08 * Math.sin(t * 7)], hip: [0, .6 + .05 * Math.abs(Math.sin(t * 9)), 0] }).face(mixFace('relieved', 'panicked', .2), [-.3, .2]);
      sits(hero, -.46, .45, { lh: [mix(.3, .16, meet), mix(1.1, 1.62, up), mix(.3, .46, meet)], le: [1, -.3, 0], rh: [-.5, 1.3 - .1 * Math.sin(t * 9), .1], head: [-.1, .1, .08 * Math.sin(t * 7 + 1)] }).face('relieved', [.3, .2]); inHand(teas[0], friend, 'r', [0, -.09, .05]); inHand(teas[1], hero, 'l', [0, -.09, .05]); fx[0].sparks([-.1, 1.62, 1.6], t - .95, .5); S.cam([.1, 1.1, 5.6 - .5 * k], [-.1, 1.32, 1], 40, .03); S.shake(clink * .7, t); ui.speed(t, .35 * up, [520, 620], '255,230,170');
    } else if (t < 6.35) {                                         // leave! tickets!
      const mine = t < 4.4, at = mine ? 2.45 : 4.4, who = mine ? hero : friend, k = ramp(t, at, at + 1.95), rise = outBack(ramp(t, at + .05, at + .35)), type = .04 * Math.sin(t * 34); pair(); const other = mine ? friend : hero; sits(other, mine ? .3 : -.48, mine ? -.5 : .5, { lh: [.4, 1.3 + .1 * Math.sin(t * 12), .2], rh: [-.4, 1.3 - .1 * Math.sin(t * 12), .2] }).face('relieved', [mine ? -.4 : .4, .3]);
      who.at(mine ? -.42 : .22, .5 * rise, mine ? 1.1 : 1.1, mine ? .15 : -.15).pose({ ...STAND, hip: [0, .78, 0], rh: [-.1 + type, 1.3, .42], lh: [.16, 1.28, .44], re: [-1, -.3, 0], le: [1, -.3, 0], chest: [-.05, 0, .05 * Math.sin(t * 10)], head: [.12, 0, .06 * Math.sin(t * 11)], lf: [.2, 0, 0], rf: [-.2, 0, 0] }).face(mixFace('focused', mine ? 'relieved' : 'angry', .4), [0, -.4]); inHand(phone.g, who, 'l', [0, -.09, .05], [-.4, Math.PI + .1, 0]); S.cam([mine ? -.1 : 0, 1.25, 5.3 - .5 * k], [mine ? -.3 : .1, 1.72, 1], 40, mine ? -.05 : .05); S.shake(decay(t, at + .2, .25) * .8, t); ui.speed(t, .55, [540, 560], '255,220,150');
    } else if (t < 8.25) {                                         // the message
      const buzz = pulse(t, 6.4, .3), k = ramp(t, 6.35, 8.25), pale = ease(t, 6.7, 7.1); pair(); sits(friend, .32, -.4, { lh: [.35, 1.2, .25], rh: [-.35, 1.2, .25] }).face(mixFace('relieved', 'panicked', ease(t, 7.3, 7.6)), [-.5, 0]); sits(hero, -.42, .1, { rh: [-.12, 1.22 + .01 * wob(t * 3, 1) * pale, .42], re: [-1, -.3, 0], lh: [.28, .75, .25], head: [.1, 0, 0] }).face(mixFace('relieved', 'horrified', pale), [-.1, -.35]); inHand(phone.g, hero, 'r', [.01 * wob(t * 4, 2) * buzz, -.08, .05], [-.3, Math.PI, 0]); fx[0].sweat([-.42, 1.5, 1.2], t, pale); S.cam([-.05 - .1 * k, 1.35, 4.9 - .5 * k], [-.25, 1.36, 1.1], 38, .03); S.shake(buzz * .4, t); ui.dark = .28 + .25 * pale; S.key.intensity *= 1 - .25 * pale;
    } else if (t < 11.15) {                                        // the weather report
      const k = ramp(t, 8.25, 11.15), pop = outBack(ramp(t, 8.35, 8.65)); pair(); sits(friend, .3, -.15, { lh: [.28, .75, .25], rh: [-.28, .75, .25], head: [-.12, -.05, .06 * wob(t, 1)] }).face('horrified', [-.1, .7]); sits(hero, -.46, .15, { lh: [.28, .75, .25], rh: [-.28, .75, .25], head: [-.12, .05, 0] }).face('horrified', [.1, .7]); put(chat, [-.08, mix(1.9, 2.32, pop) + .02 * Math.sin(t * 2), 1.2], [0, 0, .015 * Math.sin(t * 3)], Math.max(.01, 1.05 * pop)); S.cam([0, 1.45, 5.7 - .25 * k], [-.08, 1.55, 1.1], 40, 0); S.shake(decay(t, 8.5, .2) * .5, t);
    } else if (t < 13.5) {                                         // no pain at all
      const shrug = pulse(t, 11.5, .8), k = ramp(t, 11.15, 13.5); pair(); sits(friend, .28, -.3, { lh: [.5, 1.0 + .22 * shrug, .25], rh: [-.33, 1.0 + .2 * shrug, .4], re: [-.3, -1, 0], chest: [.05 - .1 * shrug, 0, 0], head: [0, -.25, .15 * shrug] }).face(mixFace('calm', 'relieved', .6), [-.4, 0]); sits(hero, -.46, .35, { lh: [.28, .78, .25], rh: [-.28, .78, .25], head: [.1 * Math.sin(t * 8), .15, 0] }).face(mixFace('calm', 'relieved', ease(t, 12, 12.5)), [.4, 0]); S.cam([.12, 1.3, 5.0 - .3 * k], [-.08, 1.25, 1.1], 38, -.03);
    } else if (t < 15.8) {                                         // two more teas
      const k = ramp(t, 13.5, 15.8), up = outBack(ramp(t, 13.6, 13.85)), come = ease(t, 14.7, 15.1); pair(); sits(friend, .28, -.1, { rh: [-.42, mix(1.1, 1.78, up) + .04 * Math.sin(t * 14), .15], re: [-1, -.2, 0], lh: [.14, 1.05 + .1 * come, .42], le: [1, -.3, 0], head: [-.08, .2, .07 * Math.sin(t * 7)] }).face('relieved', [.2, .1]); sits(hero, -.46, .15, { rh: [-.14, 1.05 + .1 * come, .42], re: [-1, -.3, 0], head: [0, .1, .06 * Math.sin(t * 7 + 2)] }).face('bliss', [0, 0]); inHand(teas[0], friend, 'l', [0, -.09, .05]); inHand(teas[1], hero, 'r', [0, -.09, .05]);          // the teas of the first cheers are still in their hands
      S.cam([-.1, 1.3, 5.4 - .3 * k], [-.1, 1.38, 1.1], 40, .02); ui.glow = .6;
    } else {                                                       // the next bench
      const near = t >= 18.0, k = near ? ramp(t, 18, 21) : ramp(t, 15.8, 18), drop = near ? 1 : ease(t, 16.5, 17.1); appa.root.visible = true; cool.visible = hat.visible = true; put(seat2, [0, 0, 1.2]); appa.at(0, 0, 1.2, .05).pose({ ...SIT, hip: [0, .6, 0], lh: [.34, mix(1.42, .98, drop), .44], rh: [-.34, mix(1.42, .98, drop), .44], le: [1, -.3, 0], re: [-1, -.3, 0], chest: [-.04 * drop, 0, 0], head: [-.08 * drop, near ? .2 * Math.sin(t * .9) : 0, near ? .05 * Math.sin(t * 1.3) : 0] }).face(near ? flat(mixFace('bliss', 'relieved', .5)) : flat(mixFace('deadpan', 'smug', drop)), [0, .2]); put(paper, [0, mix(1.46, .99, drop), 1.68], [mix(0, -.55, drop), 0, 0], .95); appa.head.specs('#fff', 0);
      put(teas[2], [.42, .56, 1.25]); if (near) { const show = outBack(ramp(t, 18.15, 18.45)); put(old, [-.52, 0, 1.75], [0, .25, 0], .01 + .99 * show); fx[0].dust([-.5, .1, 1.9], t - 18.3, 1.0); S.cam([-.28 + .1 * k, .95, 5.2 - .25 * k], [-.14, 1.08, 1.3], 41, -.03); S.shake(decay(t, 18.3, .25) * .5, t); } else S.cam([.05, 1.35, 4.9 - .4 * k], [0, 1.28, 1.2], 38, 0); ui.glow = .3; S.key.intensity *= .62;
      const gust = near ? ramp(t, 19.2, 21) : 0; if (gust) ui.speed(t, .3 * gust, [500, 560], '255,225,160');
    }
  };
}
