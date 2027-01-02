// Pilot 2: fan speed 5 in a Tamil house.
import { V, group, rod, tone, TAU } from './kit.js';
import { clamp, mix, ramp, ease, outExpo, outBack, inBack, pop, pulse, decay, stop, wob, lerp3 } from './moves.js';
import { buildHome, plasticChair } from './set.js';
import { person, SIT, STAND, blend, mixFace, flail } from './people.js';
import { buildFx } from './fx.js';

export const HITS = [1.2, 13.2, 15.5], CLICKS = [7.95, 8.6, 9.2, 9.75, 10.25, 10.7, 11.1, 11.45, 11.75, 12.0, 12.22, 12.42, 12.6], DIAL = V(2.5, 1.28, 3.675);
const SEAT = { ...SIT, hip: [0, .57, 0], hipR: [-.35, 0, 0], chest: [.05, 0, 0], lh: [.42, .6, .1], rh: [-.42, .6, .1], lf: [.2, 0, .5], rf: [-.2, 0, .5] };
const step = t => t < 1.2 ? 2 : t < 6.2 ? 5 : t < 7.95 ? 2 : t < 13.2 ? (CLICKS.filter(c => c <= t).length % 2 ? 5 : 2) : 5;
const speed = t => t < 1.2 ? 5 : t < 6.2 ? mix(5, 17, ease(t, 1.2, 2.2)) : t < 7.95 ? mix(17, 5, ease(t, 6.2, 6.8)) : t < 13.2 ? 10 : t < 21.2 ? mix(10, 46, ease(t, 13.2, 14.4)) : mix(46, 0, ramp(t, 21.2, 22.4));
const turned = t => { let a = 0; for (let s = 0; s < t; s += 1 / 60) a += speed(s) / 60; return a; };

export const CUTS = [.72, 1.5, 2, 3.5, 4.55, 5.2, 7, 7.6, 8.45, 9.35, 10.7, 11.45, 12.7, 13.2, 13.98, 14.75, 15.5, 17.3, 18.6, 19.8, 21.2, 23];       // where one shot ends and the next begins

export default function (S, ui) {
  const home = buildHome(), hero = person('hero'), appa = person('appa'), fx = buildFx(), cup = group(rod(.036, .085, tone(0xcfd6dc, .2, .9)), rod(.033, .006, tone(0x5a3014, .6), [0, .042, 0])); appa.arms.r.end.add(cup); cup.position.set(0, -.09, .06); S.scene.add(home.g, hero.root, appa.root, fx.g);

  // Everything the fan has sucked up circles below it: `i` is the place in the queue.
  const whirl = (i, t) => { const up = ease(t, 15.55 + i * .12, 17.2 + i * .15), a = i * 2.2 - 3.8 + (Math.min(t, 17.3) - 15.5) * 1.5 + Math.max(0, t - 17.3) * 3.3, r = mix(1.7, .9 + (i % 3) * .08, up); return { p: [Math.cos(a) * r, up * (.4 + (i % 3) * .13) + .12 * Math.sin(t * 5 + i), 3 + Math.sin(a) * r], a, up }; };
  const storm = t => {
    const blow = clamp((t - 14.2) * 1.2); home.fan.set(turned(t), { blur: 1, drop: .55 * ease(t, 15.5, 16.1) + .1 * Math.sin(t * 4) * (t > 15.5), tilt: .2 * Math.sin(t * 2.3) * (t > 15.5), swing: .22 * Math.sin(t * 3.1) * (t > 15.5) + .03 * Math.sin(t * 60) * blow, x: .25 * Math.sin(t * 2) * ease(t, 15.5, 16.5) });
    fx.vortex([0, 2.1, 3], t, blow); if (t < 15.5) return;
    const s = whirl(0, t); home.sofa.position.set(...s.p); home.sofa.rotation.set(.35 * Math.sin(t * 3) * s.up, -s.a, .5 * Math.sin(t * 2.2) * s.up); const c = whirl(1, t); home.chair.position.set(...c.p); home.chair.rotation.set(t * 3.1 * c.up, t * 2, c.up * t * 1.7);
    home.pads.forEach((p, i) => { p.userData.home ??= [p.position.clone(), p.rotation.clone()]; if (i % 2 === 0) { const q = whirl(3 + i, t); home.sofa.updateMatrixWorld(); p.position.copy(home.sofa.worldToLocal(V(...q.p))); p.rotation.set(t * 5, t * 3 + i, 0); } });
  };
  const flying = t => { const q = whirl(2, t); hero.at(q.p[0], q.p[1], q.p[2], -q.a + Math.PI / 2).pose(flail(t), { lfR: [.5 * Math.sin(t * 15), 0, 0], rfR: [-.5 * Math.sin(t * 15), 0, 0] }).face(mixFace('panicked', 'horrified', .5 + .5 * Math.sin(t * 6)), [Math.sin(t * 9) * .6, Math.cos(t * 9) * .4]); hero.root.rotation.z = .5 * Math.sin(t * 2.7); hero.root.rotation.x = .35 * Math.sin(t * 3.3); return q; };

  return raw => {
    const t = stop(raw, HITS); home.reset(); fx.reset(); home.phone.g.visible = false; hero.show(); hero.root.visible = appa.root.visible = true; hero.squash(1); appa.squash(1); hero.point('r', 0); appa.point('l', 0); cup.visible = false; appa.head.specs('#fff', 0); hero.root.rotation.set(0, 0, 0); ui.glow = .4; ui.dark = .3;
    home.pads.forEach(p => { if (p.userData.home) { p.position.copy(p.userData.home[0]); p.rotation.copy(p.userData.home[1]); } }); home.lights(0); home.fan.body.visible = home.sofa.visible = true; home.clock.set(1, 30); home.board.set(true, step(t)); home.fan.set(turned(t)); S.mood('DAY_BRIGHT', [0, 0, 3]);
    const sitting = (turn = 0) => hero.at(-2.02, 0, 3.3, Math.PI / 2 + turn);

    if (t < .72) {                                              // melting on the sofa, then up like a spring
      const up = ramp(t, .5, .72), sink = Math.sin(t * 9) * .012; appa.root.visible = false; sitting().squash(up ? mix(.72, 1.25, up) : .94 + sink - .18 * ease(t, .32, .5)).pose(blend(SEAT, { ...STAND, hip: [0, .95, .35], lh: [.6, 1.3, .3], rh: [-.35, 1.5, .7], lf: [.2, .2, .1], rf: [-.2, .3, -.1] }, up)).face(up ? 'focused' : mixFace('horrified', 'relieved', .45), [0, .3]); fx.sweat([-1.95, 1.3, 3.3], t * .9 + .3, 1.5, Math.PI / 2);
      hero.head.g.parent.rotation.x = up ? 0 : -.18 + .06 * Math.sin(t * 6); S.cam([.5, 1.2 + up * .35, 3.55], [-2, 1.12 + up * .55, 3.3], 48, .04);
    } else if (t < 1.5) {                                       // the dial: 2 to 5, crash zoom
      const k = outBack(ramp(t, 1.14, 1.3)), press = ramp(t, .72, .95); appa.root.visible = false; hero.at(1.78, 0, 4.3, 2.5).pose({ hip: [0, .78, 0], chest: [.15, 0, 0], rh: DIAL.clone().add(V(mix(-.4, -.07, press), .02, mix(.5, .08, press))) }, { rhR: [1.5, 0, 1.2 + (t > 1.14 ? .7 : 0)] }).face('focused', [-.5, 0]); home.board.set(true, mix(2, 5, clamp(k, 0, 1.08)));
      S.cam([mix(1.55, 2.02, k), 1.42, mix(3.3, 3.5, k)], [2.55, mix(1.36, 1.3, k), mix(3.72, 3.66, k)], mix(46, 34, k), -.06 * k); S.shake(decay(t, 1.18, .3) * .8, raw); ui.speed(raw, pulse(t, 1.1, .35), [540, 900]); fx.sparks([2.45, 1.3, 3.67], t - 1.2, .25);
    } else if (t < 2.0) { appa.root.visible = hero.root.visible = false; const k = ramp(t, 1.5, 2); S.cam([.5 - .2 * k, .9, 3.9], [0, 2.6, 3], 58, .2 - .3 * k); fx.vortex([0, 2.4, 3], t, .8 * k, 1.8); }
    else if (t < 3.5) {                                         // bliss
      const land = decay(t, 2.0, .4); appa.root.visible = false; sitting().squash(1 - land * .3).pose({ ...SEAT, lh: [.68, .95, -.05 + .03 * Math.sin(t * 14)], rh: [-.68, .95, -.05 + .03 * Math.sin(t * 13)], chest: [-.06 - .03 * Math.sin(t * 3), 0, .06 * Math.sin(t * 2.4)], head: [-.28, .16 * Math.sin(t * 2.7), .12 * Math.sin(t * 2.4)] }).face('bliss'); hero.flap.rotation.x = -.25 + .2 * Math.sin(t * 26); home.sofa.position.y = -.02 * land; fx.vortex([-1.9, 2.4, 3.3], t, .6, 1.6);
      S.cam([.35 - .5 * ramp(t, 2, 3.5), 1.2, 3.6], [-2, 1.0, 3.3], 46, -.04); S.shake(land * .4, raw);
    } else if (t < 4.55) {                                      // Appa. His electricity bill radar
      const boss = t > 3.75, k = ramp(t, 3.5, 4.55), zoom = outBack(ramp(t, 3.75, 3.95)); hero.root.visible = false; appa.at(0, 0, .75, 0).pose({ lh: [.33, .74, .06], rh: [-.33, .74, .06], head: [-.08 * zoom, 0, 0] }).face('deadpan', [0, .25]); if (boss) { S.mood('BOSS_RED', [0, 0, .8]); appa.head.specs('#ff2010', .85 + .15 * Math.sin(t * 20)); fx.radar([0, 1.63, 1.05], 0, t - 3.75, 1); }
      S.cam([.0, mix(1.35, 1.5, zoom), mix(3.6, 2.75, zoom) - .2 * k], [0, mix(1.25, 1.55, zoom), .75], 42, .05 * zoom); S.shake(decay(t, 3.75, .5) * .8, raw); ui.glow = boss ? .7 : .4;
    } else if (t < 5.2) {                                       // locked on the fan
      const k = outBack(ramp(t, 4.55, 4.85)); S.mood('BOSS_RED', [0, 0, 3]); appa.root.visible = hero.root.visible = false; S.cam([0, 1.55, .9], [0, 2.52, 3], mix(60, 44, k), .06); ui.target(S.toScreen([0, 2.5, 3]), mix(620, 210, k), t * 2, 1); ui.target(S.toScreen([0, 2.5, 3]), mix(400, 120, k), -t * 3, .9); ui.glow = .7;
    } else if (t < 7.0) {                                       // he does not walk. He arrives.
      const there = ease(t, 5.3, 6.05), back = ease(t, 6.55, 7.0) ** 2, arm = outBack(ramp(t, 6.0, 6.18)) * (1 - ease(t, 6.4, 6.6)), k = there - back * 1.1; hero.root.visible = false;
      appa.at(mix(-.9, 1.86, k), 0, mix(1.5, 3.35, k), -.12).pose({ lh: V(2.4, 1.3, 3.66).lerp(V(mix(-.9, 1.86, k) + .33, .75, mix(1.5, 3.35, k)), 1 - arm), rh: [-.33, .74, .06], chest: [.3 * pulse(t, 5.32, .6) - .16 * pulse(t, 6.0, .28) - .25 * pulse(t, 6.55, .4), 0, .05 * Math.sin(k * 14)], hip: [0, .8 + .03 * Math.abs(Math.sin(k * 14)), 0], head: [0, -.12 + .5 * pulse(t, 6.22, .3), 0] }, arm > .3 ? { lhR: [1.5, 0, -1.4] } : {}).face('deadpan', [0, 0]); S.cam([mix(.4, -.1, ease(t, 5.4, 6.1)), 1.4, 6.5], [mix(.1, 1.85, ease(t, 5.4, 6.1)), 1.15, 3.2], 46 - 6 * ease(t, 6.05, 6.25), 0); S.shake(decay(t, 6.2, .25) * .5, raw);
    } else if (t < 7.6) {                                       // the wind stops. Eyes open.
      const k = pop(t, 7.25, .15); appa.root.visible = false; sitting().pose({ ...SEAT, head: [mix(-.28, .1, clamp(k)), 0, 0] }).face(mixFace('bliss', 'angry', clamp(k)), [0, 0]); fx.sweat([-1.95, 1.3, 3.3], t, k, Math.PI / 2); S.cam([mix(-.1, -.85, k), 1.35, 3.3], [-2, 1.28, 3.3], 42, .08 * k); S.shake(.12 * k, raw); ui.speed(raw, k * .6, [540, 760]);
    } else if (t < 13.98) {                                     // the regulator duel
      const n = CLICKS.filter(c => c <= t).length, last = n ? CLICKS[n - 1] : 7.6, next = CLICKS[n] ?? 13.2, age = t - last, mine = n % 2 === 1, hit = decay(t, last, .18) * (n > 0), wind = ease(t, next - .16, next), force = t > 12.7, snap = t >= 13.2;
      const jab = (own) => own ? clamp(1 - age * 5) : wind, reach = (own, z) => DIAL.clone().add(V(-.06, .02, z)).lerp(V(2.08, 1.02 + .05 * Math.sin(t * 9), 3.67 + z * 3.2), 1 - Math.max(jab(own), force && !own && z < 0 ? 0 : 0)), heat = ramp(t, 7.6, 12.6);
      const both = force ? DIAL.clone().add(V(-.06, .05, .05)) : null, strain = force && !snap ? wob(t * 3, 1) * .02 : 0;
      hero.at(1.72, 0, 4.24, 2.75).pose({ hip: [0, .72, 0], chest: [.12 + .22 * (force ? 1 : jab(mine)) - .12 * (mine ? 0 : wind), force ? .3 : .45 * jab(mine), 0], rh: both ?? reach(mine, .06), lh: both ? DIAL.clone().add(V(-.06, -.07, .07)) : [.35, 1.0, .25], lf: [.2, 0, .25], rf: [-.2, 0, -.25], head: [strain * 3, .1, strain * 4] }, { rhR: [1.4, 0, 1.3] }).squash(force && !snap ? .92 + strain : 1).face(force ? (snap ? 'panicked' : 'angry') : mixFace('angry', 'focused', .4 + .3 * Math.sin(t * 8)), [-.5, 0]);
      appa.at(1.78, 0, 2.96, .4).pose({ lh: force ? [.33, .74, .06] : reach(!mine, -.06), rh: [-.33, .74, .06], chest: [.04 + .1 * (force ? 0 : jab(!mine)), -.3 * (force ? 0 : jab(!mine)), 0], head: [0, .25 + (force ? .35 : 0), 0] }, force ? {} : { lhR: [1.4, 0, -1.3] }).face('deadpan', [.5, 0]); fx.sweat([1.72, 1.55, 4.15], t, t < 10.7 || t > 11.45 ? 1 : 0);
      if (snap) { home.board.set(true, 5 + outExpo((t - 13.2) * 1.4) * 13.3); home.board.nine(clamp(outBack(ramp(t, 13.42, 13.62)), 0, 1.3) * (1 + .06 * Math.sin(t * 25))); } else if (force) home.board.set(true, 5 + .35 * ramp(t, 12.7, 13.2) + strain * 4);
      fx.sparks([2.42, 1.3, 3.67], snap ? t - 13.2 : age, snap ? 1.1 : .35 + heat * .5); S.shake(hit * (.35 + heat * .5) + (snap ? decay(t, 13.2, .6) * 1.5 + .1 : force ? .15 : 0), raw);
      const shot = t < 8.45 ? 0 : t < 9.35 ? 1 : t < 10.7 ? 2 : t < 11.45 ? 3 : t < 12.7 ? 0 : t < 13.2 ? 2 : 1;
      if (shot === 0) { const z = 3.58, push = t > 11.4 ? 1.5 * ramp(t, 11.45, 12.7) : 0; S.cam([-2.4 + push, 1.3, z], [2.2, 1.2, z], 44 + push * 7, .05 * Math.sin(n * 2.1)); ui.speed(raw, heat * .8, [540, 860]); } else if (shot === 1) { hero.head.g.visible = false; S.cam([1.32 + (snap ? .25 * outExpo((t - 13.2) * 2) : 0), 1.42, 3.62], [2.55, snap ? 1.44 : 1.3, 3.64], snap ? 48 : 54, (mine ? .07 : -.07) * (snap ? .3 : 1)); } else if (shot === 2) S.cam([1.25, 1.2, 2.95 + (force ? .15 : 0)], [1.8, 1.42, 4.24], force ? 50 : 54, -.1); else { hero.root.visible = false; S.cam([2.3, 1.38, 4.4], [1.8, 1.5, 2.96], 46 - 6 * ramp(t, 10.7, 11.45), -.03); }
      if (hit > .3) ui.flash('#fff6c8', hit * .22 * (.5 + heat)); ui.flash('#fff', raw >= 13.2 && raw < 13.27 ? .85 : 0); if (snap) { S.mood('BLACKOUT', [1.4, 0, 3.6], 3.2); ui.glow = .6; }
    } else if (t < 15.5) {                                      // everybody looks up
      const k = ramp(t, 13.98, 15.5); storm(t); if (t < 14.75) { hero.root.visible = appa.root.visible = false; S.cam([.35, .7, 4.5], [0, 2.5, 3], 58 - 10 * k, -.1 + .25 * k); S.shake(.2 + .5 * k, raw); ui.speed(raw, .7 * k, [540, 760]); }
      else { appa.root.visible = false; hero.at(.55, 0, 3.6, 0).pose({ hip: [0, .72, 0], head: [-.45, 0, wob(t, 2) * .08], lh: [.55, .95 + .05 * Math.sin(t * 30), .1], rh: [-.55, .95 + .05 * Math.sin(t * 28), .1] }).face('panicked', [0, .7]); hero.flap.rotation.x = -1.2 + .3 * Math.sin(t * 40); S.cam([.45, .75, 5.75], [.45, 1.45, 3.4], 44 - 8 * ramp(t, 14.75, 15.5), .08); S.shake(.3, raw); ui.speed(raw, .6, [540, 700]); }
    } else if (t < 19.8) {                                      // take-off
      storm(t); appa.root.visible = false; const q = flying(t); fx.sparks([0, 2.95, 3], t - 15.5, 1.2);
      if (t < 17.3) { S.cam([.5 * Math.sin(t * .8), .22, 7.0], [0, 1.6, 3], 62, .12 * Math.sin(t * 1.7)); } else if (t < 18.6) { const out = [Math.cos(q.a), Math.sin(q.a)]; hero.root.rotation.set(.2 * Math.sin(t * 3.3), Math.atan2(-out[0], -out[1]), .3 * Math.sin(t * 2.7)); hero.root.updateMatrixWorld(); const m = hero.root.localToWorld(V(0, 1.15, 0)); S.cam([m.x - out[0] * 2.3, m.y - .1, m.z - out[1] * 2.3], [m.x, m.y, m.z], 60, .2 * Math.sin(t * 2.2)); home.fan.body.visible = false; home.sofa.visible = false; ui.streaks(raw, .7); } else S.cam([-.3, 2.75, 6.7], [0, 1.35, 3], 56, .25 * Math.sin((t - 18.6) * 2.4));
      S.shake(.22 + decay(t, 15.5, .6), raw); ui.flash('#fff', raw >= 15.5 && raw < 15.57 ? .8 : 0);
    } else if (t < 21.2) {                                      // Appa finishes his coffee first
      storm(t); flying(t); const sip = pulse(t, 20.25, .75), go = ease(t, 20.95, 21.18); cup.visible = true; home.phone.g.visible = false;
      appa.at(.42, 0, 1.0, .0).pose({ rh: V(.42 - mix(.2, .03, clamp(sip * 1.6)), mix(1.12, 1.46, clamp(sip * 1.6)), 1.0 + mix(.34, .4, clamp(sip * 1.6))), re: [-1, -.4, 0], lh: V(.75, .75, 1.05).lerp(V(.97, 1.5 - .16 * ramp(t, 21.05, 21.2), .28), go), chest: [-.05 * sip, .12 * go, 0], head: [-.16 * sip, go * .5 + .3 * pulse(t, 19.85, .4), .04 * Math.sin(t * 2)] }, { rhR: [mix(0, -.5, sip), 0, 0] }).face(sip > .5 ? 'bliss' : 'deadpan', [go * .6, 0]); home.lever.rotation.x = 1.5 * ramp(t, 21.08, 21.2);
      S.cam([.36, 1.02, 3.55 - .25 * ramp(t, 19.8, 21.2)], [.55, 1.28, 1.0], 42, 0); for (const o of [hero.root, home.chair]) { o.position.z = .55; o.position.y += .35; } home.sofa.visible = false; S.shake(.08, raw);
    } else {                                                    // the main switch. Gravity comes back in the dark.
      const crash = t - 21.8, fall = clamp(1 - ((t - 21.2) / .6) ** 2, 0, 1); S.mood('BLACKOUT', [0, 0, 3], 1); ui.dark = .6; ui.glow = .6; home.lever.rotation.x = 1.5; home.fan.set(turned(t), { drop: mix(1.85, .6, fall), tilt: .5 * (1 - fall), x: .3 }); home.sofa.position.set(-.55, mix(.42, 1.2, fall), 2.7); home.sofa.rotation.set(0, 1.2, mix(2.5, 1.2, fall)); home.chair.position.set(.75, mix(0, 1.8, fall), 2.5); home.chair.rotation.set(mix(1.5, 3, fall), .5, 0);
      const dizzy = t * 9; hero.at(.05, mix(-.42, 1.0, fall), 3.35, 0).squash(1 - .35 * decay(t, 21.8, .4)).pose({ ...SIT, hip: [0, .55, 0], head: [.0, .15 * Math.sin(t * 3), .22 * Math.sin(t * 3.4)], lh: [.45, .5, .3], rh: [-.45, .5, .3], lf: [.3, .42, .5], rf: [-.3, .42, .5] }).face(mixFace('horrified', 'panicked', .3), [Math.cos(dizzy) * .9, Math.sin(dizzy) * .9]); fx.dust([0, 0, 3.2], crash, 2.4);
      const eyes = t > 21.95 ? 1 : 0; for (const o of glowEyes(hero)) o.emissiveIntensity = eyes ? .75 : .1;
      if (t < 23.0) { appa.root.visible = false; S.cam([.05, 1.0, 5.9 - .5 * ramp(t, 21.8, 23)], [.05, .85, 3.3], 40, .04); }
      else { const lit = pop(t, 23.06, .12); cup.visible = true; hero.at(.5, -.42, 1.75, -.2).pose({ ...SIT, hip: [0, .55, 0], head: [-.2, .35, .2 * Math.sin(t * 3.4)] }).face('horrified', [Math.cos(dizzy) * .9, Math.sin(dizzy) * .9]); appa.at(-.12, 0, 1.2, .06).pose({ lh: [.25, 1.08, .42], rh: [-.16, 1.2 + .24 * ease(t, 23.35, 23.6), .36], re: [-1, -.4, 0] }).face('bliss'); home.phone.g.visible = true; home.phone.set('torch', 5 * clamp(lit)); home.phone.g.position.set(.16, 1.16, 1.66); home.phone.g.rotation.set(-.5, Math.PI + .5, 0); home.phone.lamp.intensity = .7 * clamp(lit); home.phone.lamp.position.z = -.12; home.sofa.position.set(-1.3, .4, .7); S.cam([.2, 1.2, 4.1 - .25 * ramp(t, 23, 24)], [.18, 1.2, 1.2], 42, 0); }
      S.shake(decay(t, 21.8, .7) * 2, raw); fx.sweat([.05, 1.0, 3.35], t, t > 22.6 && t < 23 ? 1 : 0);
    }
    if (t < 21.2) for (const o of glowEyes(hero)) o.emissiveIntensity = .12; if (t < 23) home.phone.lamp.position.z = .16;
  };
}
const glowEyes = who => who.whites ??= (() => { const out = new Set(); who.head.g.traverse(o => { if (o.material?.emissiveIntensity && o.material.color.getHex() === 0xffffff && o.material.roughness === .25) out.add(o.material); }); return [...out]; })();
