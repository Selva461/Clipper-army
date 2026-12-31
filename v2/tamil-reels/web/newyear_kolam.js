// New Year 6: Bala sneaks home at half past five. Amma has been up since four.
import * as THREE from 'three';
import { V, group, mesh, ball, rod, tone, glow } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob, clamp, lerp3 } from './moves.js';
import { person, STAND, blend, mixFace, chappal, walk } from './people.js';
import { wall } from './set.js';
import { buildFx } from './fx.js';
import { buildFront } from './outside.js';

export const HITS = [], CUTS = [2.65, 4.95, 6.8, 9.35, 11.8, 12.45, 13.25, 15.4, 15.95];
const BEND = { hip: [0, .78, -.12], hipR: [1.2, 0, 0], chest: [.3, 0, 0], head: [-.35, 0, 0], lh: [.2, .56, .3], le: [.6, .2, -1], re: [-.6, .2, -1], lf: [.13, 0, 0], rf: [-.13, 0, 0] };

export default function (S, ui) {
  const front = buildFront(wall), hero = person('hero'), amma = person('amma'), fx = buildFx(), shoe = chappal(0x7a2f1d), pair = [chappal(0x2f7de0), chappal(0x2f7de0)], powder = group(mesh(new THREE.CylinderGeometry(.09, .07, .09, 24), tone(0xd9dde2, .25, .8), [0, 0, 0]), mesh(new THREE.SphereGeometry(.075, 18, 10), tone(0xffffff, .9), [0, .035, 0])), cup = group(rod(.04, .1, tone(0xcfd6dc, .2, .9)), rod(.036, .006, tone(0x5a3014, .6), [0, .05, 0]));
  const hat = group(mesh(new THREE.ConeGeometry(.17, .42, 28), tone(0xff3d7f, .4), [0, .2, 0]), ball(.05, glow(0xffe14a, 1.2), [0, .42, 0])); for (let i = 0; i < 3; i++) hat.add(mesh(new THREE.TorusGeometry(.145 - i * .042, .014, 8, 30), glow(0xffe14a, .6), [0, .06 + i * .11, 0], [Math.PI / 2, 0, 0])); hero.head.g.add(hat);
  S.scene.add(front.g, hero.root, amma.root, fx.g, shoe, ...pair, powder, cup); hero.slip.l.visible = hero.slip.r.visible = false;
  const tiptoe = (t, rate = 1.7) => { const a = t * rate * Math.PI, s = Math.sin(a); return { hip: [0, .7 + .06 * Math.abs(s), 0], hipR: [.18, 0, 0], chest: [.12, .12 * s, 0], head: [-.1, 0, .08 * s], lh: [.34, 1.18, .3], rh: [-.34, 1.18, .3], lf: [.11, .06 + .26 * Math.max(0, s), .1 * s], rf: [-.11, .06 + .26 * Math.max(0, -s), -.1 * s] }; };
  const carry = () => { ['l', 'r'].forEach((side, i) => { const h = hero.arms[side].end; h.updateWorldMatrix(true, false); pair[i].visible = true; h.localToWorld(pair[i].position.set(0, -.1, .02)); pair[i].rotation.set(1.3, hero.root.rotation.y, 0); }); };
  const drawing = (t, more = {}) => { const a = t * 3.2, p = V(-.05 + .3 * Math.sin(a), .07, .5 + .14 * Math.cos(a * 1.3)); amma.at(0, 0, -.12, 0).pose({ ...BEND, ...more }, { rh: p, ...(more.hands ?? {}) }); const h = amma.arms.l.end; h.updateWorldMatrix(true, false); powder.visible = true; h.localToWorld(powder.position.set(0, -.1, .02)); };

  return t => {
    fx.reset(); S.mood('DAWN', [0, 0, 0]); ui.glow = .35; ui.dark = .22; for (const w of [hero, amma]) { w.root.visible = true; w.root.rotation.set(0, 0, 0); w.squash(1); w.flap.rotation.x = 0; w.point('r', 0); } for (const o of [shoe, powder, cup, ...pair]) o.visible = false; amma.slip.r.visible = true; hat.position.set(.03, .3, .02); hat.rotation.set(0, 0, -.12); hat.scale.setScalar(.85);
    front.draw(t < 11.95 ? .55 + .03 * t : t < 15.95 ? .92 : 1, t < 11.95 ? 0 : 1);

    if (t < 2.65) {                                                // nobody will ever know
      const k = ramp(t, 0, 2.65); amma.root.visible = false; hero.at(mix(1.75, .95, k), 0, mix(2.2, 1.75, k), -.55).pose(tiptoe(t)).face(mixFace('smug', 'panicked', .3), [.7 * Math.sin(t * 2.4), 0]); carry(); S.cam([.5, 1.1, 6.2 - .3 * k], [mix(1.15, .75, k), 1.35, 1.9], 41, .03);
    } else if (t < 4.95) {                                         // ah
      const stopped = t < 3.75, go = ramp(t, 3.75, 4.95), k = ramp(t, 2.65, 4.95); drawing(t); amma.face('calm', [0, -.6]); if (stopped) hero.at(1.15, 0, 1.2, -1.0).pose({ ...tiptoe(.3), chest: [-.12, 0, 0], head: [-.05, 0, 0] }).face(mixFace('panicked', 'horrified', .7), [-.7, -.3]); else hero.at(mix(1.15, 1.02, go), 0, mix(1.2, -.95, go), Math.PI + .1).pose(tiptoe(t, 2.1)); carry(); S.cam([.25, 1.55, 6.2 - .25 * k], [.3, .98, .2], 42, 0); S.shake(decay(t, 2.8, .3) * .3, t);
    } else if (t < 6.8) {                                          // she did not look up
      const k = ramp(t, 4.95, 6.8); drawing(t < 5.0 ? t : 5.0 + (t - 5) * .8, { head: [-.75, 0, 0] }); amma.face('deadpan', [0, -.55]); hero.at(.92, 0, -1.3, Math.PI).pose({ ...tiptoe(.3), lh: [.4, 1.35, .15], rh: [-.4, 1.35, .15], chest: [-.05, 0, .03 * wob(t * 2, 1)] }); carry(); S.cam([.12 - .1 * k, .42, 2.75 - .25 * k], [.13, .92, -.1], 42, .02);
    } else if (t < 9.35) {                                         // the fastest liar in the street
      const w = walk(t, 1.9, .16), k = ramp(t, 6.8, 9.35), turn = outBack(ramp(t, 6.8, 7.0)); amma.root.visible = false; hero.at(.92, 0, -1.3, mix(Math.PI, 0, turn)).pose({ ...w, hip: [0, w.hip[1], 0], lh: [.34, 1.05, .1 + w.lh[2]], rh: [-.34, 1.05, .1 + w.rh[2]], chest: [-.06, w.chest[1], 0], head: [0, 0, .1 * Math.sin(t * 5)] }).face(mixFace('smug', 'panicked', .55 + .15 * Math.sin(t * 8)), [.5 * Math.sin(t * 6), 0]); carry(); fx.sweat([.92, 1.6, -1.3], t, 1); S.cam([.7, 1.4, 2.4 - .35 * k], [.9, 1.42, -1.3], 40, -.03);
    } else if (t < 11.8) {                                         // she looks up
      const up = ease(t, 9.4, 9.95), back = ease(t, 10.6, 11.75), k = ramp(t, 9.35, 11.8); amma.at(-.42, 0, -.2, mix(0, 1.05, up)).pose(blend(BEND, { ...STAND, lh: [.27, .98, .02], rh: [-.27, .98, .02], le: [1, 0, -.4], re: [-1, 0, -.4], head: [.04, .1, .12 * pulse(t, 10.2, 1.4)] }, up)).face('deadpan', [.3, .35 * pulse(t, 10.1, .6)]);
      hero.at(mix(.85, .72, back), 0, mix(-.55, .28, back), -1.05).pose({ ...(back > 0 && back < 1 ? { ...tiptoe(t, 1.4) } : STAND), lh: [.3, 1.0, .3], rh: [-.3, 1.0, .3], chest: [-.12, 0, 0], head: [-.05, 0, 0] }).face(mixFace('horrified', 'smug', .35 * (1 - ease(t, 10.4, 10.8))), [-.5, .1]); carry(); hat.rotation.z = -.12 - .1 * Math.sin(t * 6) * ease(t, 9.5, 9.8); S.cam([.2, 1.3, 5.3 - .3 * k], [.16, 1.2, -.1], 40, 0);
    } else if (t < 12.45) {                                        // squish
      const down = Math.min(1, ((t - 11.8) / .15) ** 2), slide = ease(t, 11.95, 12.2) * .07; amma.root.visible = false; hero.at(.62, 0, .5, -1.05).pose({ hip: [0, .78, -.05], rf: [-.12, mix(.3, .0, down), -.02], lf: [.12, 0, .32], lh: [.3, 1.2, .2], rh: [-.3, 1.2, .2] }, { rfR: [.1 * (1 - down), 0, 0] }); hero.root.position.x -= slide; fx.dust([.56, .03, .42], t - 11.95, .7); S.cam([.95, .5, 2.0], [.5, .08, .45], 38, .05); S.shake(decay(t, 11.95, .25) * .5, t);
    } else if (t < 13.25) {                                        // slowly, he looks down
      const k = ramp(t, 12.45, 13.25); amma.root.visible = false; hero.at(.62, 0, .5, -.1).pose({ ...STAND, lh: [.42, 1.25, .2], rh: [-.42, 1.25, .2], head: [.28 * ease(t, 12.5, 12.8) - .3 * ease(t, 13.0, 13.2), 0, .03 * wob(t * 2, 1)] }).face('horrified', [-.1, t < 13.0 ? -.8 : .5]); carry(); fx.sweat([.62, 1.6, .5], t, 1); S.cam([.5, 1.55, 3.7 - .5 * k], [.62, 1.55, .5], 38, .04);
    } else if (t < 15.4) {                                         // same old chappal
      const rise = outBack(ramp(t, 13.95, 14.35)), k = ramp(t, 13.25, 15.4); hero.root.visible = false; S.mood('BOSS_RED', [0, 0, 0], .35 + .35 * rise); S.hemi.intensity += .4; amma.at(0, 0, -.2, .1).pose({ ...STAND, hip: [0, .8, 0], lh: [.27, .98, .02], le: [1, 0, -.4], rh: lerp3([-.3, .7, .15], [-.42, 1.86, .1], rise), re: [-1, -.2, -.1], chest: [-.06 * rise, -.1 * rise, 0], head: [.1 - .14 * rise, 0, .02 * wob(t, 2)] }).face(mixFace('deadpan', 'angry', rise), [0, 0]); const h = amma.arms.r.end; h.updateWorldMatrix(true, false); shoe.visible = true; h.localToWorld(shoe.position.set(0, -.08, .02)); shoe.rotation.set(-.9 + .1 * wob(t, 3), .3, 0); shoe.scale.setScalar(1.25); amma.slip.r.visible = false;
      S.cam([.1, .62, 4.0 - .55 * k], [-.05, 1.42, -.2], 42, .06 * rise); S.shake(.06 * rise + decay(t, 14.15, .3) * .4, t); ui.speed(t, .5 * rise, [540, 700], '255,200,160'); ui.dark = .4;
    } else if (t < 15.95) {                                        // it never misses
      const fly = ramp(t, 15.4, 15.75), hit = t > 15.75, b = Math.max(0, t - 15.75), run = tiptoe(t, 4); amma.at(-1.0, 0, -.1, 1.2).pose({ ...STAND, chest: [.35, .3, 0], rh: [-.1, 1.2, .6] }).face('angry'); hero.at(mix(.45, .72, ramp(t, 15.4, 15.95)), .05, .35, 1.35).pose({ ...run, chest: [.3 + .3 * pulse(t, 15.75, .3), 0, 0], lh: [.5, 1.6, .1], rh: [-.5, 1.6, .1] }).face('horrified'); hat.position.x += b * .4; hat.position.y += b * 1.6; hat.rotation.z -= b * 6; shoe.visible = true; shoe.scale.setScalar(1.35); const p = V(-.6, 1.3, .15).lerp(V(.52, 1.82, .33), fly); if (hit) p.add(V(-b * 1.4, b * 1.2 - 4 * b * b, 0)); shoe.position.copy(p); shoe.rotation.set(0, 0, -t * 22); fx.sparks([.58, 1.82, .33], b - (hit ? 0 : 1), .35); S.cam([.1, 1.2, 6.1], [.02, 1.22, 0], 42, -.05); S.shake(decay(t, 15.75, .3) * .9 * hit, t); ui.streaks(t, .6);
    } else {                                                       // his first job of the year
      const k = ramp(t, 15.95, 18), dot = V(-.2 + .16 * Math.sin(t * 3), .07 + .05 * Math.abs(Math.sin(t * 6)), .72), sip = pulse(t, 17.15, .7); amma.at(.62, 0, -.5, -.25).pose({ ...STAND, lh: [.27, .98, .02], le: [1, 0, -.4], rh: [-.16, mix(1.16, 1.4, sip), .34], re: [-1, -.4, 0], head: [.12 - .15 * sip, -.15, 0] }).face(sip > .5 ? 'bliss' : mixFace('deadpan', 'smug', .6), [-.4, -.4]); const h = amma.arms.r.end; h.updateWorldMatrix(true, false); cup.visible = true; h.localToWorld(cup.position.set(0, -.08, .05));
      hero.at(-.45, 0, .12, .25).pose({ hip: [0, .34, -.05], hipR: [.35, 0, 0], chest: [.35, 0, 0], head: [-.3, 0, .06 * Math.sin(t * 4)], lh: [.2, .5, .42], lf: [.17, .02, .14], rf: [-.17, .02, .1], lk: [.7, .4, 1], rk: [-.7, .4, 1] }, { rh: dot }).face(mixFace('horrified', 'relieved', .5), [0, -.5]); hat.rotation.set(-.2, 0, .45); hat.position.x = -.08; S.cam([.05, 1.75, 5.5 - .3 * k], [.06, .84, .1], 40, 0);
    }
  };
}
