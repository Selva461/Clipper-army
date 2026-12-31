// New Year 11: no water, so everybody works from home. Bala hears only one thing: no bath.
import * as THREE from 'three';
import { V, group, tone } from './kit.js';
import { clamp, mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, SIT, mixFace } from './people.js';
import { buildHome, plasticChair, wall, NEW_YEAR } from './set.js';
import { buildFx } from './fx.js';
import { buildFront } from './outside.js';
import { television, PICTURES, bucket, laptop, table, clothespin, smoke, flies, rain, clear, put, inHand, words } from './props.js';

export const HITS = [], CUTS = [2.6, 4.9, 6.0, 7.1, 8.5, 11.05, 13.1, 15.9];

export default function (S, ui) {
  const home = buildHome(NEW_YEAR), front = buildFront(wall), hero = person('hero'), appa = person('appa'), amma = person('amma'), fx = [buildFx(), buildFx(), buildFx()], tv = television(), desk = table(), seat = plasticChair(), pc = laptop(), stink = smoke(46, 0x9fd046, .42), swarm = flies(14), storm = rain(), pails = [bucket(0x2f7de0), bucket(0xd8344a), bucket(0xf2b51d)], pin = clothespin(), stand = table(1.7, .42, .5), cast = [hero, appa, amma], things = [tv.g, desk, seat, pc.g, stand, ...pails], puddle = new THREE.Mesh(new THREE.CircleGeometry(2.6, 48), new THREE.MeshStandardMaterial({ color: 0x6f8fb0, roughness: .08, metalness: .3, transparent: true, opacity: .5 }));
  puddle.rotation.x = -Math.PI / 2; puddle.position.set(0, .016, .6); S.scene.add(home.g, front.g, stink.g, swarm.g, storm.g, puddle, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g)); pin.position.set(0, .0, .315); amma.head.g.add(pin); front.draw(1, 0);
  const news = (picture, line, t) => { put(stand, [0, 0, 1.0]); put(tv.g, [0, 1.11, 1.0]); tv.show(PICTURES[picture], line, t); };
  const office = (t, dirty, more = {}) => { put(desk, [0, 0, 3.35]); put(seat, [0, 0, 2.62]); put(pc.g, [.0, .725, 3.35], [0, Math.PI, 0], 1.1); pc.open(1); pc.screen.draw((g, w, h) => { g.fillStyle = '#eef3fb'; g.fillRect(0, 0, w, h); }); hero.root.visible = true; hero.at(0, 0, 2.66, 0).pose({ ...SIT, hip: [0, .55, 0], lh: [.13, .8 + .02 * Math.sin(t * 17), .5], rh: [-.13, .8 - .02 * Math.sin(t * 17), .5], head: [.02, 0, .05 * Math.sin(t * 2)], ...more }); if (dirty) { stink.set([0, 1.1, 2.6], clamp(dirty), t, [1.0, .4, .4], [.1, .9, .1], .75 + .35 * dirty); swarm.set([0, 1.6, 2.7], dirty, t); } };

  return t => {
    const yard = t >= 15.9; home.reset(); fx.forEach(f => f.reset()); clear(cast, things); stink.off(); swarm.set([0, -60, 0], 0, 0); storm.set(t, 0); storm.g.visible = puddle.visible = yard; home.g.visible = !yard; front.g.visible = yard; pin.visible = !yard; home.phone.g.visible = home.chair.visible = false; home.fan.set(t * 9); tv.lamp.intensity = 0; home.clock.set(9, 0); S.mood(yard ? 'DAWN' : 'DAY_BRIGHT', [0, 0, yard ? .5 : 3]); ui.glow = .32; ui.dark = .22;

    if (t < 2.6) {                                                 // official: stay at home
      const k = ramp(t, 0, 2.6); news('reader', 'தண்ணி இல்ல! வீட்லயே வேலை!', t); S.cam([.06, 1.18, 4.3 - .45 * k], [0, .92, 1], 44, .015 * Math.sin(t)); S.shake(decay(t, .05, .3) * .7, t);
    } else if (t < 4.9) {                                          // the best news of his life
      const jump = t > 3.0 ? Math.abs(Math.sin((t - 3.0) * 4.6)) : 0, k = ramp(t, 2.6, 4.9), up = outBack(ramp(t, 2.95, 3.2)); hero.root.visible = true; hero.at(0, .42 * jump, 2.7, .12 * Math.sin(t * 4)).pose({ ...STAND, hip: [0, .86 - .06 * (1 - jump) * up, 0], lh: [mix(.28, .5, up), mix(.95, 1.78, up), .1], rh: [mix(-.28, -.5, up), mix(.95, 1.78, up), .1], lf: [.14, .12 * jump, -.12 * jump], rf: [-.14, .2 * jump, -.25 * jump], head: [-.12 * up, 0, .08 * Math.sin(t * 9)] }).face(t < 3.0 ? 'panicked' : mixFace('relieved', 'smug', .3), [0, .1]); S.cam([.15, 1.15, 6.2 - .4 * k], [0, 1.35, 2.7], 42, .04 * Math.sin(t * 3)); ui.speed(t, .3 * up, [540, 760], '255,240,180');
    } else if (t < 8.5) {                                          // day 1, day 4, day 9
      const day = t < 6.0 ? 0 : t < 7.1 ? 1 : 2, since = t - [4.9, 6.0, 7.1][day]; office(t, [0, .45, 1][day], day === 2 ? { chest: [.12, 0, .04], head: [.08, 0, .12] } : {}); hero.face([mixFace('smug', 'relieved', .4), 'smug', mixFace('smug', 'bliss', .4)][day], [0, -.2]); S.cam([[-.1, .15, 0][day], 1.3, 5.7 - .25 * since - day * .1], [0, 1.18, 2.8], 40, [0, .02, -.03][day]); S.shake(decay(since, 0, .16) * .5, t);
      if (day) { const green = day === 2 ? .16 : .07; ui.after.push(g => { g.fillStyle = `rgba(120,170,30,${green})`; g.fillRect(0, 0, ui.w, ui.h); }); }
    } else if (t < 11.05) {                                        // the smell has reached number 14
      const k = ramp(t, 8.5, 11.05), arrive = ease(t, 8.5, 8.95), a = t * 9; amma.root.visible = true; amma.at(mix(.7, .05, arrive), 0, mix(1.0, 2.2, arrive), mix(-.4, 0, arrive)).pose({ ...STAND, rh: [mix(-.3, -.5, arrive), 1.34 + .1 * Math.sin(t * 8) * arrive, .36], re: [-1, -.3, 0], lh: [.27, .98, .02], le: [1, 0, -.4], lf: [.1, .1 * Math.max(0, Math.sin(a)) * (1 - arrive), 0], rf: [-.1, .1 * Math.max(0, -Math.sin(a)) * (1 - arrive), 0], head: [.04, 0, .06 * Math.sin(t * 8)] }).face('angry', [0, 0]); amma.point('r', 1); stink.set([-.9, .8, 3.0], .7, t, [.8, .8, .4], [1.0, .5, 0], .8); S.cam([.1, 1.35, 5.1 - .4 * k], [.02, 1.34, 2.2], 38, .02); S.shake(decay(t, 8.95, .25) * .6, t);
    } else if (t < 13.1) {                                         // the camera has no nose
      const shut = ease(t, 12.72, 12.95); office(t, .8, { rh: [mix(-.13, -.5, ease(t, 11.2, 11.5)), 1.28, .3], re: [-1, -.3, 0], head: [-.06, -.1, .05 * Math.sin(t * 3)] }); hero.face(t < 12.9 ? 'smug' : 'horrified', [0, t < 12.8 ? 0 : -.6]); pc.open(1 - shut); S.cam([-.55 + .2 * ramp(t, 11.05, 13.1), 1.35, 5.3], [0, 1.12, 2.85], 38, -.03); S.shake(decay(t, 12.95, .25) * .8, t); fx[0].dust([0, .75, 3.35], t - 12.95, .5);
    } else if (t < 15.9) {                                         // even the weather has feelings
      news('cloud', 'மேகத்துக்கும் மூக்கு இருக்கு!', t); S.cam([-.05, 1.18, 4.2 - .4 * ramp(t, 13.1, 15.9)], [0, .92, 1], 44, 0); S.shake(decay(t, 13.12, .2) * .5, t);
    } else {                                                       // thank you, son
      const k = ramp(t, 15.9, 19.5), b = t * 7.4, spin = Math.sin(t * 2.2); S.key.intensity *= .72; S.hemi.color.lerp(new THREE.Color(0xa9c6ff), .5); storm.set(t, 1); fx.forEach((f, i) => { const a = (t * 1.0 + i * .33) % .9; f.sparks([[-.9, .3, 1.1][i], .03, [1.4, 1.1, .6][i]], a, .45); });
      hero.root.visible = appa.root.visible = amma.root.visible = true; hero.at(0, .16 * Math.abs(Math.sin(b * .5)), .85, .5 * spin).pose({ ...STAND, lh: [.46, 1.72 + .08 * Math.sin(b), .1], rh: [-.46, 1.72 - .08 * Math.sin(b), .1], hipR: [0, 0, .12 * Math.sin(b * .5)], head: [-.25, 0, .08 * Math.sin(b * .5)] }).face(mixFace('relieved', 'bliss', .4), [0, .4]); amma.at(-.78, .1 * Math.abs(Math.sin(b * .5 + .6)), .35, .35).pose({ ...STAND, lh: [.22, 1.86, .16], rh: [-.22, 1.86, .16], head: [-.06, .15, .1 * Math.sin(b * .5)] }).face(mixFace('relieved', 'smug', .3), [.3, -.1]); put(pails[1], [amma.root.position.x + .04, 1.82 + amma.root.position.y, .52], [.1, 0, .1 * Math.sin(b * .5)]); appa.at(.82, .07 * Math.abs(Math.sin(b * .5 + 1.2)), .3, -.35).pose({ ...STAND, lh: [.2, 1.0, .4], rh: [-.2, 1.0, .4], head: [-.05, 0, .09 * Math.sin(b * .5 + 1)] }).face(mixFace('smug', 'relieved', .5), [-.2, .1]); put(pails[0], [.7, .94 + appa.root.position.y, .74], [0, .4, .05 * Math.sin(b)]); put(pails[2], [-.32, 0, 1.75], [0, 1, 0]); S.cam([.12 * Math.sin(t), 1.15, 6.3 - .5 * k], [0, 1.18, .5], 42, .02 * Math.sin(t * 2)); ui.flash('#eaf2ff', decay(t, 15.92, .25) * .7);
    }
  };
}
