// Queue 14: pure calm, until somebody honks 0.2 seconds after green. It is Appa.
import * as THREE from 'three';
import { tyres } from './physics.js';
import { group, mesh, slab, rod, ball, glow, ring, tone, TAU } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, mixFace } from './people.js';
import { buildHome, NEW_YEAR } from './set.js';
import { buildFx } from './fx.js';
import { buildBike, helmet } from './outside.js';
import { clear, put, smoke } from './props.js';
import { LOTUS } from './green_tea.js';

export const HITS = [], CUTS = [3.2, 4.5, 6.9, 9.6, 11.95, 14.1];
const RIDE = { hip: [0, .9, -.1], hipR: [.06, 0, 0], chest: [.05, 0, 0], lf: [.26, .07, .05], rf: [-.26, .07, .05], lk: [.5, .2, 1], rk: [-.5, .2, 1], lh: [.35, 1.12, .28], rh: [-.35, 1.12, .28] };

function signal() { const g = group(rod(.045, 2.7, tone(0x30343c, .5), [0, 1.35, 0], undefined, 18), slab(.3, .78, .18, tone(0x1b1e25, .5), [0, 2.75, 0], undefined, .04)), lamps = [0xff2a1a, 0xffb52e, 0x2dff6a].map((c, i) => { const m = glow(c, 3), b = mesh(new THREE.SphereGeometry(.09, 24, 16), m, [0, 3.0 - i * .24, .08]); b.scale.z = .4; g.add(b); return [m, new THREE.Color(c)]; }); return { g, set(n) { lamps.forEach(([m, c], i) => { m.emissiveIntensity = i === n ? .8 : .0; m.color.copy(c).multiplyScalar(i === n ? 1 : .14); }); } }; }
// Appa's scooter of 1987: a shield, a round seat, and its rear-view mirrors have seen everything.
function scooter() { const cream = tone(0xd8cfa8, .35), dark = tone(0x1a1a1e, .6), g = group(slab(.5, .78, .07, cream, [0, .72, .46], [-.14, 0, 0], .08), slab(.3, .07, .62, cream, [0, .33, .12], undefined, .03), slab(.46, .42, .62, cream, [0, .55, -.45], undefined, .14), slab(.3, .1, .66, dark, [0, .8, -.42], undefined, .05), rod(.03, .62, dark, [0, 1.16, .4], [0, 0, Math.PI / 2], 16), rod(.1, .08, glow(0xfff2cc, 1.8), [0, 1.14, .5], [Math.PI / 2, 0, 0], 28), slab(.2, .2, .3, cream, [0, 1.08, .42], undefined, .07)); for (const z of [.55, -.55]) { const w = group(mesh(new THREE.TorusGeometry(.19, .07, 14, 32), dark, [0, 0, 0], [0, Math.PI / 2, 0]), rod(.12, .09, tone(0xcfd4da, .2, .8), [0, 0, 0], [0, 0, Math.PI / 2], 24)); w.position.set(0, .26, z); g.add(w); tyres.push({ o: w, r: .19, tube: .07, name: 'scooter' }); } for (const x of [-1, 1]) g.add(rod(.007, .2, dark, [x * .25, 1.27, .38], undefined, 8), ring(.055, .012, tone(0xcfd4da, .2, .8), [x * .25, 1.4, .38])); return g; }

export const JOKES = [[0, 3.2, 'float', 'he levitates']];        // rules of physics.js that are broken on purpose, in scene time
export default function (S, ui) {
  const home = buildHome(NEW_YEAR), street = group(), bike = buildBike(0xb3141c), old = scooter(), hero = person('hero'), appa = person('appa'), fx = [buildFx(), buildFx()], light = signal(), hat = helmet(0xf2f0e6), mat = group(slab(1.15, .025, .9, tone(0x6a4bb0, .9), [0, .012, 0], undefined, .01)), sticks = group(rod(.05, .05, tone(0xc89a2a, .3, .7), [0, .025, 0])), cast = [hero, appa]; for (const x of [-.02, .02]) sticks.add(rod(.005, .3, tone(0x8a4a2a, .8), [x, .18, 0], [0, 0, -x * 5], 8), ball(.009, glow(0xff5a1a, 2.5), [x * 1.8, .33, 0]));
  const earth = mesh(new THREE.PlaneGeometry(40, 60), tone(0x4a4e57, .95), [0, 0, 0], [-Math.PI / 2, 0, 0]), back = mesh(new THREE.PlaneGeometry(70, 30), new THREE.MeshBasicMaterial({ color: 0xa8dcf6, toneMapped: false }), [0, 10, -16]); earth.castShadow = back.castShadow = false; street.add(earth, back, light.g); light.g.position.set(1.02, 0, -.6); for (let i = 0; i < 7; i++) street.add(slab(.22, .004, 1.1, tone(0xf4f1e8, .8), [-1.9 + i * .64, .004, 2.1], undefined, .001)); for (let i = 0; i < 10; i++) { const h = 2.6 + (i * 7 % 5) * .7; street.add(slab(1.7, h, .8, tone([0xe8b87a, 0xd98f7a, 0x8fc0b0, 0xe6d3a0, 0xb0a0d0][i % 5], .9), [(i - 4.5) * 1.75, h / 2, -12], undefined, .02), slab(.6, .5, .05, tone(0x5f7f9a, .3), [(i - 4.5) * 1.75, h * .6, -11.58], undefined, .01)); }
  appa.head.g.add(hat); const steam = ['l', 'r'].map(() => smoke(26, 0xffffff, .6)), things = [bike.g, old, mat, sticks]; S.scene.add(home.g, street, ...things, ...steam.map(q => q.g ?? q), ...cast.map(w => w.root), ...fx.map(f => f.g));
  const onBike = (more, hands) => { hero.root.visible = true; bike.g.visible = true; bike.g.position.set(-.12, 0, .2); bike.g.rotation.set(0, 0, 0); return hero.at(-.12, 0, .2, 0).pose({ ...RIDE, ...more }, { lfR: [.3, 0, 0], rfR: [.3, 0, 0], ...hands }); };
  const behind = more => { appa.root.visible = true; put(old, [.5, 0, -1.35], [0, -.22, 0]); return appa.at(.5, 0, -1.35, -.22).pose({ ...STAND, hip: [0, .98, -.35], lf: [.17, .38, .12], rf: [-.17, .38, .12], lk: [.4, .2, 1], rk: [-.4, .2, 1], lh: [.28, 1.18, .36], rh: [-.28, 1.18, .36], ...more }); };
  const sitting = (y, z) => hero.at(z ? -.12 : 0, y, z ? .05 : 3, 0);

  return t => {
    const inside = t < 3.2; home.reset(); fx.forEach(f => f.reset()); clear(cast, things); home.g.visible = inside; street.visible = !inside; home.phone.g.visible = home.chair.visible = false; home.lights(0); home.clock.set(6, 0); home.fan.set(t * 2); light.set(t < 4.1 ? 0 : 2); S.mood(inside ? 'DAWN' : 'DAY_BRIGHT', [0, 0, inside ? 3 : .6]); ui.glow = .4; ui.dark = .28; hat.visible = true; steam.forEach(q => q.off());

    if (t < 3.2) {                                                 // a lake without a wave
      const k = ramp(t, 0, 3.2), air = .025; put(mat, [0, 0, 3]); put(sticks, [-.62, 0, 3.3]); hero.root.visible = true; sitting(air, 0).pose({ ...LOTUS, rh: [-.42, .38, .36], re: [-1, -.2, 0], lh: [.42, .38, .36], le: [1, -.2, 0], chest: [-.05, 0, .02 * Math.sin(t * 1.5)], head: [-.05, 0, .04 * Math.sin(t * 1.5)] }).face(t > .8 && t < 1.7 ? mixFace('smug', 'relieved', .3) : 'bliss', [.3, .1]); S.cam([.2 - .2 * k, .8, 6.3 - .7 * k], [0, .86, 3], 38, 0); ui.glow = .75; ui.speed(t, .2, [540, 820], '255,235,180');
    } else if (t < 4.5) {                                          // green. and 0.2 seconds
      const honk = t > 4.3; behind({ rh: [-.28, 1.18, .36] }); appa.face('deadpan', [-.3, 0]); onBike({ head: [-.04, 0, 0] }).face(honk ? [1.5, .5, 0, .1, .2, .5, .02, -.6] : 'bliss', [0, 0]); S.cam([.25, 1.45, 5.2 - .2 * ramp(t, 3.2, 4.5)], [.16, 1.55, 0], 42, 0); if (honk) { ui.sticker('PAAAAM!', [540, 430], 120 * outBack(ramp(t, 4.3, 4.4)), '#ffe500', .12); S.shake(.9 * decay(t, 4.3, .4), t); }
    } else if (t < 9.6) {                                          // the volcano, twice
      const near = t >= 6.9, k = near ? ramp(t, 6.9, 9.6) : ramp(t, 4.5, 6.9), v = near ? 1 : outBack(ramp(t, 4.5, 4.75)), jab = Math.sin(t * 17); S.mood('DAWN', [0, 0, .6], 1); behind({ head: [0, -.15, 0] }); appa.face('deadpan', [-.4, 0]); onBike(near ? { rh: [-.36 + .05 * jab, 1.86 + .06 * jab, .1], re: [-1, 0, -.2], lh: [.45, 1.72 - .06 * jab, .1], le: [1, 0, -.2], chest: [-.1, 0, 0], head: [-.15, 0, .05 * jab], hip: [0, .93, -.1] } : { chest: [.04, .5 * v, 0], head: [0, .45 * v, .05 * jab], rh: [-.36, 1.5 + .12 * jab, .42], re: [-1, -.3, 0], lh: [.42, 1.35 - .1 * jab, .2] }).face([1.3, .5, .1, -.06, .9, 1.1, .6, -.9], [near ? 0 : .3, near ? .5 : 0]); hero.point('r', 1);
      steam.forEach((q, i) => { q.set([(i ? .2 : -.44), 1.68, .1], 1, t * 3, [.05, .03, .05], [i ? .5 : -.5, .3, 0], .32); }); S.cam(near ? [0, .95, 4.3 - .5 * k] : [-.15, 1.5, 4.1 - .3 * k], [-.1, near ? 1.66 : 1.6, .1], 42, near ? .07 : -.06); S.shake(.18 + decay(t, near ? 6.95 : 4.55, .4), t); ui.speed(t, .75, [500, 700], '255,180,120'); ui.dark = .4;
    } else if (t < 11.95) {                                        // the quiet voice
      const k = ramp(t, 9.6, 11.95), lean = ease(t, 9.8, 10.2); behind({ head: [.1, -.1 - .1 * lean, .12 * lean], chest: [.1 * lean, 0, 0] }); appa.face('deadpan', [-.1, 0]); S.cam([.3, 1.45, 2.7 - .35 * k], [.48, 1.5, -1.35], 38, 0); ui.dark = .4; appa.head.specs('#fff', .6 * pulse(t, 10.0, .5)); S.shake(0, t);
    } else {                                                       // the lake again, but the water shakes
      const near = t >= 14.1, k = ramp(t, 11.95, 15), q = .014 * wob(t * 4, 3); behind({ rh: [-.3, mix(1.18, 1.66, ease(t, 14.15, 14.4)), .4], head: [.05, -.15, 0] }); appa.face(near ? mixFace('deadpan', 'smug', .5) : 'deadpan', [-.4, 0]); bike.g.visible = true; bike.g.position.set(-.12, 0, .2); hero.root.visible = true; hero.at(-.12 + q, .68, .08, 0).pose({ ...LOTUS, rh: [-.07, .78 + q, .36], re: [-1, -.5, 0], lh: [.07, .78 + q, .36], le: [1, -.5, 0], chest: [0, 0, q * 3], head: [.04, 0, q * 5] }).face([1, 1, t > 13.0 && t < 13.5 ? .3 : .97, .1, -.7, 1.1, .02, .9], [.9, .2]); fx[0].sweat([-.42, 1.6, .25], t * 1.3, 1); S.cam([.3 - .1 * k, 1.5, 5.3 - .5 * k], [.16, 1.48, 0], 41, .02); S.shake(.05, t); if (near) ui.sticker('PAAAAM!', [540, 430], 110 * outBack(ramp(t, 14.15, 14.27)), '#ffe500', .1);
    }
  };
}
