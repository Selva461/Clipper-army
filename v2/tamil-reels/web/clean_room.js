// Queue 16: the clean room. Everything he owns is behind one door, and Amma has her hand on it.
import * as THREE from 'three';
import { V, group, mesh, slab, rod, ball, ring, tone, TAU, rng } from './kit.js';
import { clamp, mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, sprint, sprintFeet, mixFace, chappal } from './people.js';
import { floor, wall } from './set.js';
import { buildFx } from './fx.js';
import { bundle } from './home.js';
import { table, clear, put, inHand, label, words } from './props.js';
import { buildRoom } from './things.js';

export const HITS = [], CUTS = [2.8, 5.1, 6.95, 8.45, 10.05, 12.65, 14.2];

// A steel cupboard with two doors. open 0 to 1, full 0 to 1 pushes the doors out.
function cupboard() {
  const steel = tone(0x6f8fa8, .4, .35), dark = tone(0x1b2530, .8), g = group(slab(1.2, .07, .6, steel, [0, 2.1, 0]), slab(1.2, .1, .6, steel, [0, .1, 0]), slab(.05, 2.05, .6, steel, [-.58, 1.1, 0]), slab(.05, 2.05, .6, steel, [.58, 1.1, 0]), slab(1.15, 2.0, .04, dark, [0, 1.1, -.27])), doors = [-1, 1].map(x => { const d = group(slab(.57, 1.95, .035, steel, [-x * .285, 0, 0], undefined, .02), slab(.4, .62, .012, tone(0x86a6be, .4, .3), [-x * .285, .5, .02], undefined, .02), slab(.4, .62, .012, tone(0x86a6be, .4, .3), [-x * .285, -.4, .02], undefined, .02), slab(.025, .2, .04, tone(0xe8e2d2, .3, .7), [-x * .5, .03, .04], undefined, .01)); d.position.set(x * .575, 1.12, .3); g.add(d); return d; });
  return { g, set(open, full = 0, t = 0) { doors.forEach((d, i) => { const s = i ? 1 : -1; d.rotation.y = s * (open * 1.95 + full * (.1 + .025 * Math.sin(t * 31 + i * 2))); d.position.z = .3 + full * .02; }); } };
}
// Everything he owns: one pile inside the cupboard, one heap on the floor and the way between the two.
function belongings(n = 110) {
  const r = rng(44), hue = [0x3f5f8f, 0x2f4e7e, 0xc2263c, 0xe8a13a, 0x3aa38b, 0xe9e4d8, 0x7c4a9a, 0xd9552f], make = i => {
    const c = tone(hue[Math.floor(r() * hue.length)], .9), kind = i % 11;
    if (kind < 4) return bundle(hue[Math.floor(r() * hue.length)], .13 + r() * .07, i + 1);                                              // a shirt in a ball
    if (kind < 6) { const w = .12 + r() * .03; return group(slab(w, .5, .05, tone(0x35507c, .9), [-.08, 0, 0], [0, 0, -.1], .03), slab(w, .5, .05, tone(0x35507c, .9), [.08, 0, 0], [0, 0, .1], .03), slab(.3, .14, .07, tone(0x2c436a, .9), [0, .28, 0], undefined, .03)); }        // jeans
    if (kind < 8) return group(slab(.085, .24, .035, c, [0, .08, 0], undefined, .03), slab(.085, .17, .035, c, [.05, -.07, 0], [0, 0, 1.1], .03), slab(.09, .03, .04, tone(0xffffff, .9), [0, .19, 0], undefined, .01));        // one sock, never two
    if (kind === 8) return slab(.2, .27, .06, tone(r() > .5 ? 0xffb62e : 0xe2331f, .35, .1), [0, 0, 0], undefined, .03);                      // chips
    if (kind === 9) return ball(.1, tone(0xd21a24, .5), [0, 0, 0]);
    return chappal(hue[Math.floor(r() * hue.length)]);
  };
  const all = [...Array(n)].map((_, i) => { const o = make(i), a = r() * TAU, d = Math.sqrt(r()), x = Math.cos(a) * d * 1.05, z = Math.sin(a) * d * .75, y = .1 + (1 - d * .92) * .82 * (.35 + .65 * r()); return { o, in: [(r() - .5) * .95, .2 + 1.8 * (i / n), (r() - .5) * .3], to: [x, y, z], at: (1 - i / n) * .5 + r() * .22, spin: [r() * 6, r() * 6, r() * 6], up: .25 + r() * .5 }; });
  const willow = tone(0xe2c48c, .6), bat = group(slab(.11, .56, .05, willow, [0, .1, 0], undefined, .02), rod(.018, .3, tone(0x2456b8, .7), [0, .52, 0])); all.push({ o: bat, in: [.3, 1.1, 0], to: [.52, .72, .28], at: .5, spin: [.3, .2, 2.6], up: .6 }); const g = group(...all.map(q => q.o));
  // `age` since the doors opened, `c` where the cupboard stands, `h` the middle of the heap; `lift` shakes the top.
  return { g, set(age, c, h, lift = 0, t = 0) { g.visible = true; all.forEach(({ o, in: a, to: b, at, spin, up }, i) => { const k = clamp((age - at) / .5), j = lift * b[1] * .07 * Math.sin(t * 21 + i); o.position.set(mix(c[0] + a[0], h[0] + b[0], k), mix(a[1], b[1], k * k) + up * Math.sin(k * Math.PI) * .6 + j, mix(c[2] + a[2], h[2] + b[2], k)); o.rotation.set(spin[0] * (k ** .6) + .3 * spin[2], spin[1] * k, spin[2] * (.3 + k)); }); } };
}

export default function (S, ui) {
  const room = buildRoom(floor, wall), hero = person('hero'), amma = person('amma'), fx = [buildFx(), buildFx()], box = cupboard(), stuff = belongings(), desk = table(.8, .45, .7), pot = group(rod(.07, .12, tone(0xfaf7ef, .5), [0, .06, 0]), ball(.06, tone(0x3f9a3a, .7), [0, .17, 0])), shoe = chappal(0x7a2f1d), sock = group(slab(.085, .26, .07, tone(0xc2487a, .95), [0, 0, 0], undefined, .034), slab(.085, .17, .075, tone(0xc2487a, .95), [.05, -.13, 0], [0, 0, 1.25], .036), slab(.095, .05, .078, tone(0xf4efe4, .95), [0, .11, 0], undefined, .02));
  const gold = tone(0xe8b23a, .25, .8); for (let i = 0; i < 3; i++) amma.arms.r.low.add(ring(.062, .011, gold, [0, -.14 - i * .03, 0], [Math.PI / 2, 0, 0]));
  const motto = label(.8, .5, 800, 500, (c, w, h) => { c.fillStyle = '#fffdf6'; c.fillRect(0, 0, w, h); c.strokeStyle = '#22252e'; c.lineWidth = 14; c.strokeRect(20, 20, w - 40, h - 40); words(c, 'LESS', w / 2, 190, 200, '#22252e', 'center'); words(c, 'IS MORE', w / 2, 360, 130, '#22252e', 'center'); }); motto.position.set(.02, 2.5, .03); room.g.add(motto);
  const cast = [hero, amma], things = [box.g, stuff.g, desk, pot, shoe, sock], C = [.85, 0, .5], H = [.28, 0, 1.55]; S.scene.add(room.g, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g));
  const shine = (t, spots) => ui.after.push(g => spots.forEach(([x, y], i) => { const k = Math.max(0, Math.sin(t * 5 + i * 1.9)), s = 46 * k; if (s < 3) return; g.fillStyle = `rgba(255,255,255,${.95 * k})`; g.beginPath(); for (let j = 0; j < 8; j++) { const a = j * TAU / 8, d = j % 2 ? s * .18 : s; g.lineTo(x + Math.cos(a) * d, y + Math.sin(a) * d); } g.fill(); }));

  // What is left of Amma: one arm out of the heap, the chappal held at its heel. `swing` throws it.
  const armUp = (rise, aim, swing, armed) => { amma.root.visible = true; amma.at(H[0] + .02, mix(-1.35, -.56, rise), H[2], .1).pose({ ...STAND, rh: [-.12 + .3 * swing, 1.93 - .22 * swing, .1 + .05 * aim + .42 * swing], re: [-1, 0, 0] }); amma.show('head'); amma.chest.visible = false; amma.arms.r.up.visible = amma.arms.r.low.visible = amma.arms.r.end.visible = true; if (armed) { inHand(shoe, amma, 'r', [0, -.1, .03], [Math.PI / 2 - .2, 0, .25 * aim - .35]); shoe.position.y += .13; shoe.position.x += .03; shoe.scale.setScalar(1.3); } };
  return t => {
    fx.forEach(f => f.reset()); clear(cast, things); put(box.g, C); box.set(0, 0, t); put(desk, [-1.0, 0, .75]); t < 10.05 ? put(pot, [-1.0, .725, .75]) : put(pot, [H[0] - .1, .8, H[2] + .1], [.2, 0, .3]); ui.glow = .34; ui.dark = .24; S.mood('DAY_BRIGHT', [0, 0, 2.4]);

    if (t < 2.8) {                                                 // welcome to the museum
      const k = ramp(t, 0, 2.8), turn = Math.sin(t * 2.4); hero.root.visible = true; hero.at(0, 0, 2.3, .15 * turn).pose({ ...STAND, chest: [-.08, 0, .04 * turn], rh: [mix(-.5, -.62, k), 1.3 + .14 * Math.sin(t * 4.4), .2], re: [-1, -.2, -.2], lh: [.56, 1.25 - .12 * Math.sin(t * 4.4), .2], le: [1, -.2, -.2], head: [-.08, .14 * turn, .04 * Math.sin(t * 5)] }).face(mixFace('smug', 'relieved', .5), [-.4 * turn, .2]); box.set(0, .35 * pulse(t, 1.7, .5), t); S.cam([-.35 + .5 * k, 1.1, 6.9 - .6 * k], [0, 1.35, 1.6], 42, .03 - .05 * k); S.shake(decay(t, .05, .25) * .5, t); shine(t, [[250, 1180], [860, 760], [200, 660], [700, 1560], [420, 500]]);
    } else if (t < 5.1) {                                          // she has waited 22 years for this
      const k = ramp(t, 2.8, 5.1), look = Math.sin(t * 1.9); amma.root.visible = true; amma.at(-.1, 0, 2.2, .1 * look).pose({ ...STAND, lh: [.16, 1.5, .3], rh: [-.16, 1.5, .3], le: [1, -.5, 0], re: [-1, -.5, 0], chest: [-.05, 0, 0], head: [-.08, .3 * look, .08] }).face([1.3, 1.35, .08, .12, -.45, 1.1, .2, .9], [.5 * look, .2]); box.set(0, .5 * pulse(t, 4.3, .5), t); S.cam([.1, 1.35, 5.3 - .5 * k], [0, 1.42, 2.1], 38, -.02); shine(t, [[240, 700], [840, 620], [780, 1150]]);
    } else if (t < 6.95) {                                         // just a small look inside
      const k = ramp(t, 5.1, 6.95), full = .35 + .65 * k; amma.root.visible = true; box.set(.0, full, t); put(sock, [C[0], 1.5, C[2] + .35], [-.06, 0, .12 * Math.sin(t * 9)], 1.15); amma.at(.28, 0, 1.45, .25).pose({ ...STAND, head: [.02, -.15, .12] }, { lh: new THREE.Vector3(C[0] - .09, 1.16, C[2] + .42) }).face(mixFace('smug', 'relieved', .6), [-.7, .1]); S.cam([-.25 + .1 * k, 1.35, 5.2 - .5 * k], [.5, 1.3, 1.0], 38, .03 * k); S.shake(.04 * full, t);
    } else if (t < 8.45) {                                         // no, no, no
      const k = ramp(t, 6.95, 8.45), a = t * 15, wave = Math.sin(t * 17); hero.root.visible = true; hero.at(0, 0, mix(1.6, 2.5, k), 0).pose({ ...STAND, hip: [0, .78, 0], chest: [.18, .1 * wave, 0], lh: [.3 + .16 * wave, 1.42, .42], rh: [-.3 + .16 * wave, 1.42, .42], le: [1, -.3, 0], re: [-1, -.3, 0], lf: [.12, .14 * Math.max(0, Math.sin(a)), .1 * Math.cos(a)], rf: [-.12, .14 * Math.max(0, -Math.sin(a)), -.1 * Math.cos(a)], head: [0, .32 * wave, 0] }).face('horrified', [.5, 0]); fx[0].sweat([0, 1.6, hero.root.position.z], t, 1); box.g.visible = false; S.cam([.1, 1.3, 5.7], [0, 1.4, 1.8], 38, .04 * Math.sin(t * 9)); S.shake(.06, t); ui.speed(t, .5, [540, 760], '255,90,60');
    } else if (t < 10.05) {                                        // minimalism, all of it, at once
      const age = t - 8.5, open = outBack(ramp(t, 8.47, 8.68)), sink = ease(t, 8.95, 9.45); amma.root.visible = sink < .99; amma.at(H[0] - .05, -1.25 * sink, H[2] + .05, .1).pose({ ...STAND, lh: [.42, 1.6, .2], rh: [-.42, 1.6, .2], le: [1, -.2, 0], re: [-1, -.2, 0], chest: [-.15, 0, .1 * Math.sin(t * 20)], head: [-.1, 0, 0] }).face('horrified', [0, .4]); box.set(Math.max(0, open), 1 - clamp(open), t); stuff.set(age, C, H); hero.root.visible = true; hero.at(-.85, 0, 1.3, .9).pose({ ...STAND, lh: [.2, 1.5, .2], rh: [-.2, 1.5, .2], le: [1, 0, 0], re: [-1, 0, 0], chest: [-.1, 0, 0] }).face('horrified', [.6, 0]); fx[0].dust([H[0], .2, H[2] + .4], t - 9.1, 1.7); S.cam([-.3, 1.5, 6.3 - .2 * ramp(t, 8.45, 10)], [.1, 1.1, 1.1], 42, -.04); S.shake(decay(t, 8.5, .9) * 1.1, t); ui.flash('#fff', .5 * decay(t, 8.48, .15));
    } else if (t < 12.65) {                                        // it is a system. He is leaving it.
      const k = ramp(t, 10.05, 12.65), a = t * 6; box.set(1, 0, t); stuff.set(9, C, H, .25 + .5 * pulse(t, 11.6, .5), t); hero.root.visible = true; hero.at(mix(-.5, -.86, k), 0, mix(2.5, 2.75, k), .5).pose({ ...STAND, lh: [.3, 1.2 + .05 * Math.sin(t * 7), .36], le: [1, -.3, 0], rh: [-.3, 1.2 - .05 * Math.sin(t * 7), .36], re: [-1, -.3, 0], lf: [.11, .07 * Math.max(0, Math.sin(a)), 0], rf: [-.11, .07 * Math.max(0, -Math.sin(a)), 0], chest: [-.06, 0, 0], head: [-.04, .1, .08 * Math.sin(t * 4)] }).face(mixFace('panicked', 'smug', .6), [.5, -.1]); fx[0].sweat([hero.root.position.x, 1.6, 2.7], t, 1); S.cam([.1, 1.5, 7.0 - .25 * k], [-.14, 1.0, 1.9], 41, .02);
    } else if (t < 14.2) {                                         // the heap has an opinion
      const k = ramp(t, 12.65, 14.2), rise = outBack(ramp(t, 13.0, 13.35)), aim = Math.sin(t * 7); box.set(1, 0, t); stuff.set(9, C, H, .6 + .8 * pulse(t, 12.8, .5), t); armUp(rise, aim, 0, true); S.cam([.1, 1.2, 4.9 - .5 * k], [H[0] - .05, 1.05, H[2]], 38, .04); S.shake(decay(t, 13.05, .3) * .7, t); fx[0].dust([H[0], .85, H[2]], t - 13.02, .7);
    } else {                                                       // run; it was a direct hit
      const k = ramp(t, 14.2, 15.1), swing = ease(t, 14.42, 14.58), fly = ramp(t, 14.55, 15.08), hit = t > 15.08, run = sprint(t, 3.6), fall = ease(t, 15.12, 15.5), back = ramp(t, 15.08, 15.62); box.set(1, 0, t); stuff.set(9, C, H, 1, t); armUp(1, hit ? Math.sin(t * 14) : 0, hit ? 0 : swing, t < 14.55); hero.root.visible = true; hero.at(mix(-.5, -.18, k), 0, mix(2.2, 3.5, k), 0).pose(hit ? { ...STAND, hip: [0, mix(.74, .13, fall), 0], lh: [mix(.4, .36, fall), mix(1.2, .1, fall), mix(.2, .12, fall)], rh: [mix(-.4, -.36, fall), mix(1.2, .1, fall), mix(.2, .12, fall)], lf: [.18, .02 * fall, .72 * fall], rf: [-.18, .02 * fall, .72 * fall], chest: [-.04, 0, .05 * wob(t, 2)], head: [-.05, 0, .14 * Math.sin(t * 7) * fall] } : { ...run, head: [-.1, .1 * Math.sin(t * 9), 0] }, hit ? {} : sprintFeet(t, 3.6)).face(fall > .9 ? [1.25, .5, .3, .05, -.5, .9, .15, -.5] : 'horrified', [hit ? .8 * Math.sin(t * 9) : 0, hit ? .8 * Math.cos(t * 9) : .2]);
      if (t >= 14.55) { const head = back < 1 ? [0, 0, 0] : [.3, 1.57, 0]; put(shoe, hit ? [-.18, mix(1.62, 1.14, back ** 2) + .8 * Math.sin(back * Math.PI), mix(3.3, 3.5, back)] : [mix(H[0], -.18, fly), 1.45 + .4 * Math.sin(fly * Math.PI), mix(H[2] + .3, 3.25, fly)], back < 1 ? [t * 16, 0, .4] : head, 1.5); if (back === 1) { hero.head.g.updateWorldMatrix(true, false); hero.head.g.localToWorld(shoe.position.set(0, .32, 0)); shoe.rotation.set(0, 1.2, .14 * Math.sin(t * 7)); } }
      if (hit) fx[0].sparks([-.18, 1.66, 3.5], t - 15.08, .5); fx[1].dust([hero.root.position.x, 0, hit ? 3.7 : hero.root.position.z - .5], hit ? t - 15.46 : (t * 1.7) % .8, hit ? 1.4 : .8); S.cam([.1, mix(1.0, 1.35, fall), 7.3], [0, mix(1.15, .95, fall), 2.4], 42, .05 * Math.sin(t * 8) * (1 - fall)); S.shake(decay(t, 15.08, .3) * .9 + decay(t, 15.46, .3) * .8, t); ui.speed(t, .4 * (1 - fall), [540, 820]);
    }
  };
}
