// Queue 11: a monk, a green cup, and a plant with taste.
import * as THREE from 'three';
import { group, mesh, slab, rod, ring, ball, glow, tone } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, SIT, mixFace } from './people.js';
import { buildHome, NEW_YEAR } from './set.js';
import { buildFx } from './fx.js';
import { glass, label, table, words, clear, put, inHand } from './props.js';
import { buildTeaStall, stallBench, pottedPlant, samosa } from './places.js';

export const HITS = [], CUTS = [3.15, 5.0, 6.85, 9.7, 11.95, 13.3];
export const MAP = { at: 6.85, from: 'home', to: 'stall' };
export const LOTUS = { hip: [0, .2, 0], hipR: [0, 0, 0], chest: [0, 0, 0], lf: [-.16, .05, .3], rf: [.16, .07, .36], lk: [1, .25, .5], rk: [-1, .25, .5] };

export const JOKES = [[0, 3.15, 'float', 'he levitates'], [6.85, 9.7, 'float', 'the menu hangs on the stall']];        // rules of physics.js that are broken on purpose, in scene time
export default function (S, ui) {
  const home = buildHome(NEW_YEAR), stall = buildTeaStall({ signY: 2.42, signSize: .7 }), hero = person('hero'), fx = [buildFx(), buildFx()], china = tone(0x9ccf52, .35, 0, { side: THREE.DoubleSide }), cup = group(mesh(new THREE.CylinderGeometry(.078, .055, .11, 30, 1, true), china), rod(.055, .01, china, [0, -.05, 0], undefined, 26)), tea = glass(), plant = pottedPlant(), bites = [samosa(), samosa()], seat = stallBench(1.3), robe = group(), cast = [hero];
  cup.add(rod(.072, .006, tone(0x7fc02a, .2, 0, { emissive: 0x4a8a10, emissiveIntensity: .5 }), [0, .045, 0], undefined, 24), ring(.032, .009, china, [.095, 0, 0])); const saffron = tone(0xf08a1a, .9), beads = group(); for (let i = 0; i < 17; i++) { const a = i / 16 * Math.PI * 1.3 - Math.PI * 1.15; beads.add(ball(.022, tone(0x5a2a14, .5), [Math.cos(a) * .13, .4 + Math.sin(a) * .2, .165])); }
  robe.add(mesh(new THREE.TorusGeometry(.235, .05, 12, 40), saffron, [0, .18, 0], [Math.PI / 2, -.75, 0]), slab(.16, .5, .03, saffron, [.1, .2, .19], [0, 0, -.55], .01), beads); hero.chest.add(robe);
  const mat = group(slab(1.15, .025, .9, tone(0x6a4bb0, .9), [0, .012, 0], undefined, .01)), sticks = group(rod(.05, .05, tone(0xc89a2a, .3, .7), [0, .025, 0])), stream = mesh(new THREE.CylinderGeometry(.018, .013, 1, 14).translate(0, -.5, 0), tone(0x8fd03a, .1, 0, { emissive: 0x4a8a10, emissiveIntensity: .5 })); for (const x of [-.02, .02]) sticks.add(rod(.005, .3, tone(0x8a4a2a, .8), [x, .18, 0], [0, 0, -x * 5], 8), ball(.009, glow(0xff5a1a, 2.5), [x * 1.8, .33, 0]));
  const menu = label(.5, .62, 500, 620, (c, w, h) => { c.fillStyle = '#1d2b24'; c.fillRect(0, 0, w, h); ['இஞ்சி டீ  ₹12', 'சமோசா  ₹10', 'க்ரீன் டீ  ???'].forEach((s, i) => words(c, s, w / 2, 130 + i * 180, 74, i === 2 ? '#8fe06a' : '#fff', 'center', w - 40)); });
  const stand = table(.42, .42, .4), things = [stand, cup, tea, plant.g, ...bites, seat, mat, sticks, stream, menu]; S.scene.add(home.g, stall, ...things, hero.root, ...fx.map(f => f.g));

  return t => {
    const inside = t < 6.85; home.reset(); fx.forEach(f => f.reset()); clear(cast, things); home.g.visible = inside; stall.visible = !inside; robe.visible = true; home.phone.g.visible = home.chair.visible = false; home.lights(0); home.fan.set(t * 2); home.clock.set(6, 0); hero.root.visible = true; S.mood('DAWN', [0, 0, inside ? 3 : 1]); ui.glow = .45; ui.dark = .28; cup.scale.setScalar(1.35); tea.scale.setScalar(1.3); plant.set(0, t);

    if (t < 3.15) {                                                // enlightenment
      const k = ramp(t, 0, 3.15), air = .28 + .06 * Math.sin(t * 2.2); put(mat, [0, 0, 3]); put(sticks, [.62, 0, 3.3]); hero.at(0, air, 3, 0).pose({ ...LOTUS, rh: [mix(-.34, -.1, ease(t, 1.9, 2.3)), mix(.5, .7, ease(t, 1.9, 2.3)), .42], re: [-1, -.3, 0], lh: [.42, .36, .34], le: [1, -.2, 0], chest: [-.04, 0, .03 * Math.sin(t * 1.6)], head: [-.06, 0, .04 * Math.sin(t * 1.6)] }).face(t < 1.9 ? mixFace('bliss', 'relieved', .1) : mixFace('smug', 'relieved', .3), [0, .2]); inHand(cup, hero, 'r', [0, -.1, .07]); S.cam([.25 - .25 * k, .75, 6.3 - .7 * k], [0, 1.0 + air * .6, 3], 38, 0); ui.glow = .75; ui.speed(t, .22, [540, 820], '255,235,180');
    } else if (t < 5.0) {                                          // three drops
      const k = ramp(t, 3.15, 5), sip = ease(t, 3.25, 3.7), bad = ease(t, 4.1, 4.3), q = .02 * wob(t * 4, 1) * bad; hero.at(0, 0, 3, 0).pose({ ...LOTUS, rh: [-.02 + q, mix(.72, .84 - .12 * bad, sip), mix(.44, .36 + .1 * bad, sip)], re: [-1, -.3, 0], lh: [.34, .4, .34], head: [-.14 * sip * (1 - bad) + .06 * bad, 0, q * 3] }).face(bad ? [1.5 - .3 * Math.sin(t * 30) * bad, .35, 0, .1, -.5, .35, .02, -1] : 'bliss', [0, 0]); inHand(cup, hero, 'r', [0, -.06, .07], [-.5 * sip * (1 - bad), 0, 0]); S.cam([0, 1.05, 5.7 - .6 * k], [0, 1.1, 3], 36, .05 * bad); S.shake(decay(t, 4.1, .3) * .9 + .1 * bad, t); ui.dark = .28 + .25 * bad; if (bad) { S.hemi.color.lerp(new THREE.Color(0x8fe06a), .55 * bad); S.key.color.lerp(new THREE.Color(0xb8f08a), .45 * bad); }
    } else if (t < 6.85) {                                         // he insists
      const q = .018 * wob(t * 4, 2), thumb = ease(t, 5.2, 5.5); hero.at(0, 0, 3, .08).pose({ ...LOTUS, rh: [-.3 + q, mix(.5, .98, thumb), .4], re: [-1, -.3, 0], lh: [.24, .7 - q, .4], le: [1, -.3, 0], head: [.04, 0, q * 4] }).face([1.3, .55, .1, .12, -.6, 1.1, .02, t < 6.45 ? 1 : -.9], [.05 * wob(t * 3, 4), .1]); hero.point('r', thumb); inHand(cup, hero, 'l', [0, -.06, .07], [0, 0, q * 5]); fx[0].sweat([0, 1.15, 3.15], t * 1.3, 1); S.cam([.1, 1.1, 5.1], [0, 1.02, 3], 36, -.03); S.shake(.1, t); S.hemi.color.lerp(new THREE.Color(0x8fe06a), .35);
    } else if (t < 9.7) {                                          // five minutes later
      const k = ramp(t, 6.85, 9.7), inn = outBack(ramp(t, 6.9, 7.2)), fing = ease(t, 8.3, 8.5); put(menu, [.71, 1.85, -.72]); hero.at(mix(-1.5, -.1, inn), 0, .55, mix(1.2, .1, inn)).pose({ ...STAND, hipR: [.1, 0, 0], rh: [mix(-.42, -.3, fing), mix(1.45, 1.6, fing) + .05 * Math.sin(t * 15), .35], re: [-1, -.3, 0], lh: [.42, 1.45 - .05 * Math.sin(t * 15), .35], le: [1, -.3, 0], head: [-.08, 0, .07 * Math.sin(t * 9)] }).face(mixFace('panicked', 'horrified', .2), [.2, .2]); hero.point('r', fing); fx[0].dust([-.3, .05, .7], t - 7.1, .8); S.cam([.15, 1.3, 4.9 - .4 * k], [-.02, 1.42, .4], 40, .03); S.shake(decay(t, 7.1, .25) * .8, t); ui.streaks(t, .6 * (1 - ramp(t, 6.9, 7.25)));
    } else if (t < 11.95) {                                        // first aid
      const k = ramp(t, 9.7, 11.95), gulp = Math.max(0, Math.sin(t * 8)), calm = ease(t, 11.5, 11.8); put(seat, [0, 0, .9]); hero.at(0, 0, .9, 0).pose({ ...SIT, hip: [0, .6, 0], rh: [-.08, 1.12 + .14 * gulp, .4], re: [-1, -.3, 0], lh: [mix(.3, .1, 1 - gulp), 1.0 + .16 * (1 - gulp), .42], le: [1, -.3, 0], head: [-.14 * gulp, 0, .05 * Math.sin(t * 8)] }).face([1.1, .8, .2 + .6 * calm, .08, -.4, 1.1, .15 + .5 * Math.abs(Math.sin(t * 13)) * (1 - calm), .7], [0, .1]); inHand(tea, hero, 'r', [0, -.08, .05], [-.7 * gulp, 0, 0]); inHand(bites[0], hero, 'l', [0, -.12, .05]); bites[0].scale.setScalar(1.4); put(bites[1], [.5, .58, .95], [0, .6, 0], 1.3); put(cup, [-.5, .59, .95]); S.cam([.1, 1.25, 4.5 - .4 * k], [0, 1.3, .9], 38, -.02); ui.glow = .65;
    } else {                                                       // the plant knew
      const near = t < 13.3, pour = ease(t, 12.0, 12.15) * (1 - ease(t, 12.7, 12.85)), droop = outBack(ramp(t, 12.75, 13.2)), k = ramp(t, 11.95, 15), drop = ramp(t, 14.45, 14.6); put(plant.g, [.33, .42, 1.24], [0, 0, 0], 1.3); put(stand, [.33, 0, 1.24]); plant.set(droop, t); put(seat, [-.62, 0, .75]); const shock = ease(t, 12.95, 13.15);
      hero.at(-.3, 0, 1.0, .75).pose({ ...STAND, hip: [0, .76, -.05], hipR: [.15 - .15 * shock, 0, 0], chest: [.1, 0, 0], rh: [mix(.02, -.36, shock), mix(1.42, 1.3, shock), mix(.62, .2, shock)], re: [-1, .2, 0], lh: [.34, mix(.9, 1.25, shock), .25], head: [.1, .1, 0] }).face(mixFace('smug', 'horrified', shock), [.5, -.5]); inHand(cup, hero, 'r', [0, -.06, .07], [0, 0, -1.9 * pour]); if (pour > .5) { const lip = cup.localToWorld(new THREE.Vector3(.07, .05, 0)); put(stream, lip.toArray()); stream.scale.y = Math.max(.05, lip.y - .83); }
      S.cam(near ? [.12, 1.15, 5.2] : [.16, 1.1, 5.0 - .4 * ramp(t, 13.3, 15)], [.08, 1.08, 1.0], 38, near ? 0 : .05); S.shake(decay(t, 12.95, .2) * .5, t); ui.glow = .4; if (drop) fx[1].dust([.5, .05, 1.3], t - 14.55, .7); ui.dark = .28 + .15 * shock;
    }
  };
}
