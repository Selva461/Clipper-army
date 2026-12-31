// Pilot 3: the clothes on the chair at 3 AM.
import * as THREE from 'three';
import { V, group, mesh, rod } from './kit.js';
import { clamp, mix, ramp, ease, outExpo, outBack, inBack, pop, pulse, decay, stop, wob, lerp3 } from './moves.js';
import { buildHome, shirts, chappal } from './set.js';
import { person, SIT, LIMP, STAND, blend, mixFace, walk } from './people.js';
import { buildFx } from './fx.js';

const HITS = [9.2, 13.4, 22.0], CORNER = [1.78, 0, -.95], TO_BED = Math.atan2(-1.78, -2.5), LOOM = { ...LIMP, hip: [0, .56, 0], chest: [.02, 0, 0], head: [.08, 0, 0], lh: [.34, .42, .1], rh: [-.34, .42, .1] };
const BED = { hip: [0, .14, 0], hipR: [0, 0, 0], chest: [.05, 0, 0], lh: [.36, .14, .28], rh: [-.36, .14, .28], lf: [.12, .02, .66], rf: [-.12, .02, .66], lk: [.2, 1, 0], rk: [-.2, 1, 0] };

export default function (S, ui) {
  const home = buildHome(), hero = person('hero'), pile = person('laundry'), folded = shirts(), fx = buildFx(), slipper = chappal(0x2f7de0); home.chair.add(folded); S.scene.add(home.g, hero.root, pile.root, fx.g, slipper);
  const cyan = new THREE.Color(0x19d8ff), core = mesh(new THREE.CapsuleGeometry(.032, .78, 8, 18), new THREE.MeshBasicMaterial({ color: 0xe8fdff }), [0, .03, .62], [Math.PI / 2, 0, 0]), aura = mesh(new THREE.CapsuleGeometry(.062, .8, 8, 18), new THREE.MeshBasicMaterial({ color: cyan, transparent: true, opacity: .5, depthWrite: false }), [0, .03, .62], [Math.PI / 2, 0, 0]), lamp = new THREE.PointLight(cyan, 0, 4, 1.4), blade = group(core, aura, lamp); core.castShadow = aura.castShadow = false; lamp.position.set(0, .1, .6); slipper.add(blade);
  const saber = k => { blade.visible = k > .02; blade.scale.set(1, 1, Math.max(k, .01)); lamp.intensity = k * 2.6; };
  const monster = (pose, { scale = 1.28, eyes = 0, at = CORNER, turn = TO_BED, limp = 0 } = {}) => { pile.at(...at, turn).squash(1).pose(pose); pile.root.scale.setScalar(scale); pile.head.glow(eyes); pile.limp(limp); };
  const inBed = (more = {}, hands = {}) => { home.sheet(1, 0, 0, 0, 1); return hero.at(0, .55, -3.95, 0).pose({ ...BED, ...more }, hands); };
  const inHand = (turn = [0, 0, 0]) => { hero.arms.r.end.updateWorldMatrix(true, false); slipper.visible = true; hero.arms.r.end.localToWorld(slipper.position.set(0, -.07, .02)); slipper.rotation.set(...turn); };
  const onFoot = side => { pile.legs[side].end.updateWorldMatrix(true, false); slipper.visible = true; slipper.position.setFromMatrixPosition(pile.legs[side].end.matrixWorld); slipper.quaternion.setFromRotationMatrix(pile.legs[side].end.matrixWorld.clone().extractRotation(pile.legs[side].end.matrixWorld)); slipper.scale.setScalar(1.7); };

  return raw => {
    const t = stop(raw, HITS); home.reset(); fx.reset(); home.phone.g.visible = false; home.lights(0); home.clock2.set(3, t < 23 ? 3 : 4, .7); home.chair.position.set(...CORNER); home.chair.rotation.y = TO_BED; home.chair.scale.setScalar(1.15); hero.root.visible = pile.root.visible = true; hero.show(); hero.squash(1); slipper.visible = false; slipper.scale.setScalar(1.25); saber(0); ui.glow = .5; ui.dark = .4;
    S.mood('HORROR_DARK', [0, 0, -3], 1.15); monster(LOOM); const breathe = 1 + .03 * Math.sin(t * 2.6);

    if (t < 4.0) {                                              // 3:03 AM. Bolt upright, then the head turns by itself
      const up = clamp(outBack(ramp(t, -.06, .26)), 0, 1.15), turn = ease(t, 1.9, 2.9), zoom = outBack(ramp(t, 1.15, 1.35)) * (1 - ease(t, 1.9, 2.3)), side = ease(t, 2.0, 3.2); inBed({ hipR: [mix(-1.35, .05, up), 0, 0], head: [mix(-.2, 0, up), turn * 1.35, .03 * wob(t, 1)] }).face(mixFace('panicked', 'horrified', ease(t, 2.6, 3.0)), [turn * .8, 0]); fx.sweat([0, 1.55, -3.9], t, up); pile.root.visible = home.chair.visible = false;
      S.cam([mix(.0, 1.5, side) , mix(1.62, 1.55, zoom), mix(-1.55, -2.35, zoom) + side * .15], [mix(0, .05, side), mix(1.42, 1.5, zoom), -4.0], mix(46, 34, zoom), .05 * Math.sin(t * 1.3)); S.shake(decay(t, .1, .5) * .7, raw);
    } else if (t < 6.4) {                                       // past his shoulder: somebody is there
      const k = ramp(t, 4.0, 6.4); inBed({ head: [0, .55, .02 * wob(t * 2, 2)], lh: [.3, .3, .2], rh: [-.3, .3, .2] }).face('horrified', [.5, 0]); hero.body.position.x = .006 * wob(t * 3, 1); monster({ ...LOOM, head: [.08, 0, .05 * Math.sin(t)] }, { scale: 1.28 * breathe });
      S.beam([-2.4, 2.6, -2.4], [1.7, .9, -.9], 34, .42); S.cam([mix(.02, .14, k), 1.66, mix(-4.55, -4.4, k)], [1.62, mix(1.2, 1.3, k), -1.0], 52 - 8 * k, -.05); S.shake(.05, raw);
    } else if (t < 7.3) { hero.root.visible = false; const k = ramp(t, 6.4, 7.3); S.beam([-2.4, 2.6, -2.4], [1.7, .9, -.9], 34, .42); monster(LOOM, { scale: 1.28 * breathe }); S.cam([.62 + .22 * k, .75, -2.55 + .25 * k], [1.78, 1.42, -.95], 46, .1); }
    else if (t < 8.5) { const k = ramp(t, 7.3, 8.5); inBed({ head: [0, .5, .06 * wob(t * 2.2, 3)], lh: [.12, .5, .22], rh: [-.12, .5, .22] }).face('horrified', [.2 + .2 * wob(t, 2), 0]); fx.sweat([0, 1.55, -3.9], t, 1.2); S.cam([.62, 1.45, -2.7 - .25 * k], [.0, 1.42, -3.95], 40, .06); S.shake(.12, raw); }
    else if (t < 13.4) {                                        // the chappal. It ignites.
      const draw = ease(t, 8.7, 9.1), lit = clamp(outBack(ramp(t, 9.2, 9.42)), 0, 1.1), swing = pulse(t, 10.95, .45), swing2 = pulse(t, 11.5, .45), aim = ease(t, 12.2, 12.6), hand = lerp3(lerp3([-.34, .15, -.25], [-.42, .72, .34], draw), [.0, .6, .64], clamp(swing + swing2)); inBed({ chest: [.05, .25 * swing - .25 * swing2, 0], rh: lerp3(hand, [-.42, .95, .1], aim), lh: lerp3([.36, .14, .28], [.24, .68, .52], aim), head: [0, .42 * aim, 0], re: [-.6, -1, -.2] }).face(mixFace('horrified', 'focused', ease(t, 8.5, 8.8)), [.35 * aim, 0]);
      if (t > 8.7) inHand([-1.25 + swing * 1.1 + swing2 * 1.0 - .2 * aim, .15 + 1.3 * swing - 1.4 * swing2, .0]); saber(lit * (1 + .03 * Math.sin(t * 50))); if (aim > .2) { home.phone.g.visible = true; home.phone.set('idle', .5); hero.arms.l.end.updateWorldMatrix(true, false); hero.arms.l.end.localToWorld(home.phone.g.position.set(0, -.08, .03)); home.phone.g.rotation.set(0, Math.PI + .5, 0); }
      const cut = t < 10.4 ? 0 : t < 12.1 ? 1 : 2, k = ramp(t, [8.5, 10.4, 12.1][cut], [10.4, 12.1, 13.4][cut]); if (cut === 0) S.cam([-.25, 1.12, -2.2 - .15 * k], [-.12, 1.62, -3.95], 50, -.08 + .08 * k); else if (cut === 1) S.cam([mix(.9, -.9, k), .95, -2.35], [-.05, 1.55, -3.95], 54, .16 * (1 - 2 * k)); else S.cam([.85, 1.5, -2.15 - .15 * k], [.06, 1.42, -3.95], 46, .04);
      S.shake(decay(t, 9.2, .4) * .9 + (swing + swing2) * .25, raw); ui.flash('#9df3ff', raw >= 9.2 && raw < 9.27 ? .8 : 0); ui.speed(raw, clamp(swing + swing2) * .7, [540, 800], '150,240,255'); ui.glow = .75;
    } else if (t < 14.5) {                                      // click. Oh.
      hero.root.visible = false; const k = ramp(t, 13.4, 14.5); S.mood('FLASHLIGHT_BEAM', [1.5, 0, -1.2], 1); S.beam([.35, 1.5, -3.3], [1.78, .72, -.9], 20 * (raw < 13.44 ? .3 : 1), .32); monster(LIMP, { scale: 1.0, limp: 1 }); home.chair.scale.setScalar(1); S.cam([.55 + .15 * k, 1.35, -3.05 + .25 * k], [1.78, .74, -.95], 42, 0); ui.flash('#fff', raw >= 13.4 && raw < 13.47 ? .7 : 0); S.shake(decay(t, 13.4, .3) * .4, raw);
    } else if (t < 16.35) {                                     // the blade dies, embarrassed
      const off = t < 14.62 ? 1 : t < 14.72 ? .35 : t < 14.84 ? .85 : t < 14.92 ? .15 : t < 15.0 ? .4 : 0, sigh = pulse(t, 15.2, 1.0); inBed({ chest: [.05 - sigh * .12, 0, 0], head: [.1 * sigh, .3 * (1 - ease(t, 14.7, 15)) , .1 * Math.sin(t * 2)], rh: [-.42, mix(.85, .5, ease(t, 14.9, 15.4)), .34], lh: [.36, .3, .4], re: [-.6, -1, -.2] }).squash(1 + sigh * .06).face(mixFace('horrified', 'relieved', ease(t, 14.75, 15.05)), [0, mix(0, -.3, ease(t, 14.5, 14.8))]); inHand([-1.25 + .9 * ease(t, 14.95, 15.4), .15, 0]); saber(off);
      S.mood('HORROR_DARK', [0, 0, -3], 1.5); S.cam([.3, 1.45, -2.05 - .3 * ramp(t, 14.5, 16.3)], [-.06, 1.42, -3.95], 46, 0); ui.glow = .6;
    } else if (t < 17.15) {                                     // the chappal goes on the floor
      const fall = Math.min(1, ((t - 16.35) / .25) ** 2), hop = Math.abs(Math.sin((t - 16.6) * 14)) * .12 * decay(t, 16.6, .35); hero.root.visible = false; home.sheet(1, 0, 0, 0, 1); slipper.visible = true; slipper.position.set(.98, t < 16.6 ? mix(1.0, 0, fall) : hop, -2.75); slipper.rotation.set(t < 16.6 ? 2 * (1 - fall) : hop * 2, -.7, 0); S.mood('HORROR_DARK', [0, 0, -3], 1.4); S.cam([1.5, .42, -1.55], [.95, .12, -2.75], 44, .04); S.shake(decay(t, 16.6, .2) * .3, raw);
    } else if (t < 18.15) {                                     // good night
      const k = clamp(outBack(ramp(t, 17.15, 17.45)), 0, 1.1), dark = t > 18.0; S.mood('HORROR_DARK', [0, 0, -3], dark ? .8 : 1.5); home.sheet(1, t, .004 * (1 - k)); hero.show('head'); hero.at(0, mix(.75, .28, k), -4.05, 0).pose({ hip: [0, 0, 0], chest: [0, 0, 0], head: [mix(0, -.1, k), 0, .12 * k] }).face('bliss'); S.cam([.25, 1.5, -2.3], [0, .95, -4.1], 42, .03); S.shake(decay(t, 17.4, .25) * .4, raw);
    } else if (t < 20.75) {                                     // nothing moves ... and then it does
      const k = ramp(t, 18.15, 19.5), up = ease(t, 19.55, 20.35), tall = outBack(up); hero.root.visible = false; S.beam([-2.4, 2.6, -2.4], [1.7, .9, -.9], 34, .46); const rise = blend(LIMP, { ...STAND, hip: [0, .8, .22], lf: [.12, 0, .25], rf: [-.12, 0, .25], lh: [.36, .72, .25], rh: [-.36, .72, .25] }, tall); monster(rise, { scale: mix(1, 1.34, up), limp: 1 - clamp(tall), eyes: clamp(outBack(ramp(t, 20.0, 20.2)), 0, 1.2) }); home.chair.scale.setScalar(1);
      S.cam([mix(.35, .5, k) - .35 * up, mix(1.1, .62, up), mix(-3.1, -2.75, k) - .75 * up], [1.72, mix(.72, 1.46, clamp(tall)), -.95], mix(44, 56, clamp(tall)), .1 * up); S.shake(up * .1 + decay(t, 20.0, .4) * .6, raw); ui.dark = .55;
    } else if (t < 21.45) {                                     // it comes to the bed without a step
      const k = ease(t, 20.75, 21.4); hero.root.visible = false; monster({ ...STAND, lh: [.36, .72, .05], rh: [-.36, .72, .05], head: [.35 * k, 0, 0] }, { scale: 1.34, eyes: 1, at: [mix(1.7, 1.2, k), 0, mix(-1.0, -2.35, k)], turn: mix(TO_BED, -Math.PI + .1, k) }); slipper.visible = true; slipper.position.set(.98, 0, -2.75); slipper.rotation.y = -.7; S.cam([1.2, .28, -4.2], [mix(1.4, 1.15, k), mix(.95, 1.2, k), -1.8], 62, .06); home.sheet(1); ui.dark = .5;
    } else if (t < 21.95) {                                     // it puts the chappal on
      const k = ease(t, 21.5, 21.75); hero.root.visible = false; home.sheet(1); monster({ ...STAND, lf: [.16, 0, -.12], rf: [-.1, .07 + .2 * (1 - k), .05] }, { scale: 1.34, eyes: 1, at: [1.08, 0, -2.8], turn: 0 }); if (k < .98) { slipper.visible = true; slipper.position.set(.95, 0, -2.74); slipper.rotation.y = 0; slipper.scale.setScalar(1.7); } else onFoot('r'); S.cam([1.4, .5, -1.35], [.93, .06, -2.78], 44, .03); S.shake(decay(t, 21.75, .2) * .4, raw);
    } else if (t < 22.75) {                                     // a crisp salute
      const k = clamp(outBack(ramp(t, 21.95, 22.05)), 0, 1.15) * (1 - ease(t, 22.55, 22.7)); hero.root.visible = false; home.sheet(1); monster({ ...STAND, hip: [0, .82, 0], chest: [-.06, 0, 0], head: [-.05, 0, 0], rh: lerp3(STAND.rh, [-.27, 1.74, .22], k), re: [-1, .1, .1], lh: [.26, .74, .04] }, { scale: 1.3, eyes: 1, at: [.62, 0, -1.75], turn: .0 }); onFoot('r'); S.cam([.5, 1.2, 1.35 - .25 * ramp(t, 22.05, 22.7)], [.62, 1.22, -1.75], 46, 0); home.g.children.forEach(o => { if (o !== home.bed) o.visible = false; }); S.shake(decay(t, 22.0, .35) * 1.2, raw); ui.flash('#fff', raw >= 22.0 && raw < 22.07 ? .5 : 0); ui.speed(raw, decay(t, 22, .4), [540, 800]);
    } else if (t < 23.3) {                                      // and out of the door
      const u = t - 22.75; hero.root.visible = false; home.sheet(1); const w = walk(u, 1.9, .3); monster(w, { scale: 1.2, eyes: 0, at: [0, 0, mix(-1.3, .5, u / .55)], turn: 0 }); onFoot('r'); S.cam([.35, 1.15, -4.2], [0, 1.0, 0], 46, .02); home.cot.visible = false;
    } else {                                                    // 3:04 AM
      const up = clamp(outBack(ramp(t, 23.3, 23.48)), 0, 1.15); pile.root.visible = home.chair.visible = false; inBed({ hipR: [mix(-1.35, .05, up), 0, 0], head: [mix(-.2, 0, up), 0, .04 * wob(t * 2, 1)] }).face('panicked', [0, 0]); fx.sweat([0, 1.55, -3.9], t, up); S.cam([0, 1.62, -1.55 - .1 * ramp(t, 23.3, 24)], [0, 1.42, -4.0], 46, .05); S.shake(decay(t, 23.4, .4) * .8, raw);
    }
    if (t < 22.75 || t >= 23.3) home.cot.visible = true;
  };
}
