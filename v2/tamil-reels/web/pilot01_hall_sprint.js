// Pilot 1: switching off the hall light at 12:30 AM.
import { V } from './kit.js';
import { clamp, mix, ramp, ease, outExpo, outBack, inBack, pop, pulse, decay, stop, wob, lerp3 } from './moves.js';
import { buildHome, shirts, endlessHall, clawArm } from './set.js';
import { person, CROUCH, DIVE, STAND, LIMP, blend, mixFace, sprint, sprintFeet } from './people.js';
import { buildFx } from './fx.js';

export const HITS = [4.2, 8.0, 14.0, 16.2], SWITCH = V(2.52, 1.47, 3.68), START = [1.2, 0, 3.4];

export const CUTS = [1.35, 2.75, 4, 4.55, 7.8, 8.3, 9.7, 10.9, 12.2, 13.98, 15, 17.2, 18.8, 21.8, 22.75];       // where one shot ends and the next begins

export default function (S, ui) {
  const home = buildHome(), hero = person('hero'), pile = person('laundry'), folded = shirts(), fx = buildFx(), run = endlessHall(), claws = [clawArm(), clawArm()]; home.chair.add(folded); S.scene.add(home.g, hero.root, pile.root, fx.g, run, ...claws);

  // The laundry on its chair by the sofa. `alive` 0 is washing, 1 is a monster.
  const laundry = (alive, t, more = {}) => {
    const risen = { ...LIMP, hip: [0, .56, .02], chest: [.05, 0, 0], head: [-.05, .1 * Math.sin(t * 2), 0], lh: [.75, 1.45 + .06 * Math.sin(t * 9), .25], rh: [-.75, 1.45 + .06 * Math.sin(t * 8 + 1), .25] };
    pile.at(-1.95, 0, 4.85, 2.5).squash(1).pose({ ...blend(LIMP, risen, alive), ...more }); pile.limp(1 - alive); pile.head.glow(alive);
  };
  const crouch = (t, arm, wag = 0) => { const b = Math.sin(t * 9) * .02, s = Math.sin(t * 17) * wag; return hero.at(...START, Math.PI).squash(1 + b * .6 - .06 * wag).pose({ ...CROUCH, hip: [.09 * s, .6 + b + .05 * wag * Math.abs(Math.cos(t * 17)), -.12 - .05 * wag], hipR: [.75, .28 * s, .22 * s], chest: [.25 + .12 * wag, -.2 * s, 0], head: [-.8 - .12 * wag, -.05 * s, 0], ...arm }, { lfR: [-.1, 0, 0], rfR: [.9, 0, 0] }); };

  return raw => {
    const t = stop(raw, HITS); home.reset(); fx.reset(); hero.root.visible = pile.root.visible = true; hero.show(); hero.point('l', 0); hero.point('r', 0); run.visible = false; claws.forEach(c => { c.visible = false; }); folded.visible = true; ui.glow = .45; laundry(0, t);

    if (t < 1.35) {                                             // the finger, two inches from the switch, and the face behind it
      S.mood('HALL_TUBE_ON', [1.4, 0, 3.6]); const tremble = wob(t * 1.6, 2) * (.008 + .016 * ramp(t, .2, 1.3)), k = ease(t, 0, 1.2), gulp = pulse(t, .3, .32), peep = ease(t, .62, .74) * (1 - ease(t, .98, 1.08));
      hero.at(1.98, 0, 4.22, 2.72).pose({ hip: [0, .78 - .02 * gulp, -.03 * peep], chest: [.12 + .05 * k, .12 * peep, 0], head: [.1 + .2 * gulp - .08 * peep, -.35 + .5 * peep, .03 * Math.sin(t * 20)], rh: V(2.44 - .03 * k, 1.5 + tremble, 3.75 + tremble), lh: [.3, .95, .3] }, { rhR: [1.45, 0, 1.45] }).face(mixFace('focused', 'panicked', .22 + .1 * Math.sin(t * 12) + .4 * peep), [mix(-.7, .95, peep), .1]).point('r'); fx.sweat([1.86, 1.62, 4.2], t, .8);
      S.cam([1.72 - .04 * k, 1.5, 2.42 + .2 * k], [2.27, 1.36, 3.9], 56, .05); home.phone.set('idle', .8);
    } else if (t < 2.75) {                                      // whip out: an Olympic start, phone and laundry waiting behind
      const k = outExpo((t - 1.35) * 1.6); S.mood('HALL_TUBE_ON', [.6, 0, 3.4]); crouch(t, { rh: SWITCH, lh: [.24, .06, .5] }, .35 * ramp(t, 1.9, 2.6)).face('focused', [0, -.1]); home.phone.set('ping', .8 + .5 * Math.sin(t * 7)); fx.sweat([1.2, .95, 3.0], t, 1);
      S.cam([mix(1.9, 2.25, k), mix(1.3, .6, k), mix(3.0, .75, k)], [mix(2.1, -.1, k), mix(1.2, .85, k), 3.95], mix(40, 64, k), mix(.2, -.04, k)); ui.speed(t, 1 - ramp(t, 1.35, 1.75));
    } else if (t < 4.0) {                                       // behind his heels: the dark door is very far away
      const k = ramp(t, 2.75, 4.0); S.mood('HALL_TUBE_ON', [1, 0, 2.6]); crouch(t, { rh: SWITCH, lh: [.24, .06, .5] }, 1 - .85 * ease(t, 3.62, 3.75)).face('focused', [0, 0]);
      S.cam([.42 + .16 * k, .5 - .08 * k, 5.7 - .95 * k], [1.0, .82, 1.4], 50 + 6 * k, .03 - .05 * k); fx.sweat([1.2, .95, 3.0], t);
    } else if (t < 4.55) {                                      // SLAP. flicker. dark.
      const on = t < 4.2 ? 1 : t < 4.26 ? .1 : t < 4.31 ? 1 : t < 4.36 ? .05 : t < 4.4 ? .8 : 0, press = ramp(t, 4.09, 4.18) ** 2, back = pulse(t, 3.98, .16); S.mood(on > .5 ? 'HALL_TUBE_ON' : 'HORROR_DARK', [1.4, 0, 3.6]); home.lights(on); home.board.set(t < 4.18, 2);
      hero.at(1.8, 0, 4.4, 2.6).pose({ hip: [0, .78 - .06 * press, 0], chest: [.2 + .12 * press, -.25 * back, 0], rh: V(mix(2.2, 2.47, press) - .1 * back, mix(1.75, 1.41, press) + .14 * back, 3.72) }, { rhR: [1.3, 0, 1.3] }).face('focused', [-.6, 0]); S.cam([1.92, 1.55, 2.95], [2.42, 1.42, 3.72], 40, .06); S.shake(decay(t, 4.18, .4) * 1.4, raw); ui.flash('#fff', raw >= 4.2 && raw < 4.27 ? .85 : 0);
    } else if (t < 7.8) {                                       // the thing behind him wakes up
      const wake = ease(t, 4.9, 5.5), rise = ease(t, 4.7, 6.0), look = pulse(t, 5.5, 1.0), zoom = outBack(ramp(t, 6.55, 6.8)), slow = ramp(t, 4.55, 7.8); S.mood('HORROR_DARK', [0, 0, 4]); home.lights(0); laundry(rise, t); home.phone.set('idle', .5);
      home.shadow.set(ease(t, 4.6, 5.2), { at: [-.42, 0, 5.97], turn: Math.PI, size: mix(.7, 1.52, outBack(rise)), arms: outBack(ramp(t, 5.0, 5.7)) + .08 * Math.sin(t * 5), eyes: wake });
      hero.at(.36, 0, 2.7, Math.PI).pose({ hip: [0, .76 + wob(t, 1) * .006, 0], chest: [.05, 0, 0], head: [-.05, look * 1.5, wob(t * 1.4, 4) * .04], lh: [.3, 1.0, .2 + wob(t, 5) * .012], rh: [-.3, 1.0, .2 + wob(t, 6) * .012] }).face(mixFace('focused', 'panicked', ease(t, 4.9, 5.3)), [look + (t > 6.9 ? .7 * Math.sign(Math.sin(t * 13)) * clamp((7.75 - t) * 9) : 0), 0]); fx.sweat([.36, 1.6, 2.7], t);
      S.cam([mix(.05, .32, zoom), mix(1.15, 1.6, zoom) + .04 * slow, mix(.15, 1.45, zoom)], [mix(.0, .36, zoom), mix(1.42, 1.58, zoom), 3.2], mix(52, 44, zoom), -.21); S.shake(decay(t, 4.55, .8) * .9 + zoom * .12, raw); if (t < 6.55) ui.dark = .5;
    } else if (t < 8.3) {                                       // squash, stretch, bang
      const down = ease(t, 7.8, 7.97), go = ramp(t, 8.0, 8.3), z = -Math.max(0, t - 8.0) * 9; run.visible = true; home.g.visible = pile.root.visible = false; S.mood('HORROR_DARK', [0, 0, -2]);
      hero.at(0, 0, -2 + z, Math.PI).squash(go ? 1.32 - go * .3 : 1 - .36 * down).pose(go ? sprint(t) : { ...CROUCH, hip: [0, .55, 0], lh: [.35, .7, -.4], rh: [-.35, .6, .4] }, go ? sprintFeet(t) : {}).face('panicked', [0, 0]); fx.boom([0, .85, -1.9], 0, t - 8.0); fx.dust([0, 0, -1.9], t - 8.0, 1.5);
      S.cam([1.08, .75, -4.6 + z * .75], [-.05, .9, -1.9 + z * .98], 62, .08); S.shake(decay(t, 8.0, .4) * 1.6, raw); ui.flash('#fff', raw >= 8.0 && raw < 8.07 ? .8 : 0);
    } else if (t < 12.2) {                                      // 99 km/h down a hall that never ends
      const z = -4.7 - (t - 8.3) * 10, cut = t < 9.7 ? 0 : t < 10.9 ? 1 : 2, u = t - [8.3, 9.7, 10.9][cut], sway = Math.sin(t * 3) * .12; run.visible = true; home.g.visible = pile.root.visible = false; S.mood('HORROR_DARK', [0, 0, z], 1.1);
      hero.at(sway, 0, z, Math.PI + .16 * Math.cos(t * 3)); hero.root.rotation.z = -.13 * Math.cos(t * 3); hero.squash(1 + .07 * Math.sin(t * 43)).pose(sprint(t), sprintFeet(t)).face(mixFace('panicked', 'horrified', .5 + .5 * Math.sin(t * 9)), [Math.sin(t * 5) * .3, 0]); hero.flap.rotation.x = -.7 + .5 * Math.sin(t * 38); fx.dust([sway, 0, z + .5], (t * 2.7 % 1) * .5, .8); fx.sweat([sway, 1.35, z + .1], t * 2, 1.2);
      if (cut === 0) { claws.forEach((c, i) => { c.visible = true; const s = i ? 1 : -1, grab = .5 + .5 * Math.sin(t * 7 + i * 2); c.position.set(s * 1.2, 1.75, z + 1.0 + (1 - grab) * .5); c.rotation.set(0, 0, i ? Math.PI - .35 - grab * .25 : -(-.35 - grab * .25) * -1); c.scale.set(.62, i ? -.8 : .8, 1); }); S.cam([sway * .5, .7, z - 2.75 + .35 * u], [sway, 1.0, z], 54, .1 * Math.sin(t * 6)); ui.speed(raw, .9, [540, 800]); }
      else if (cut === 1) { S.cam([1.24, .62, z - .95 + u * .8], [-.1, .9, z - .12], 90, -.1); ui.streaks(raw, .9); }
      else { S.cam([sway * .3 + .2, .5, z + 2.7 - u * .3], [0, 1.0, z - 3], 58, .14 * Math.sin(t * 7)); ui.speed(raw, .8, [540, 830]); }
      S.shake(.2, raw * .8);
    } else if (t < 13.98) {                                     // the slow dive through the door, claws right behind
      const k = ramp(t, 12.2, 13.98), slow = .5 * ease(k, 0, .35) * .5 + .75 * k ** 1.5, z = mix(-.2, -2.75, slow), y = .25 + Math.sin(Math.min(1, slow * 1.05) * Math.PI * .8) * .75 - .15 * k; S.mood('HORROR_DARK', [0, 0, -2.2], 1.2); home.lights(0); pile.root.visible = false; home.sheet(0);
      hero.at(0, y - .1, z, Math.PI).squash(1).pose({ ...DIVE, lf: [.14, .95 + .1 * Math.sin(t * 9), -.78], rf: [-.14, .82 + .1 * Math.cos(t * 9), -.74] }, { lfR: [1.6, 0, 0], rfR: [1.7, 0, 0], lhR: [-1.6, 0, 0], rhR: [-1.6, 0, 0] }).face(mixFace('horrified', 'panicked', .5), [0, -.1]);
      claws.forEach((c, i) => { const s = i ? 1 : -1; c.visible = true; c.position.set(s * 1.0, 1.55 + s * .2, mix(.1, -1.6, k)); c.rotation.set(0, 0, i ? Math.PI - .3 + .2 * Math.sin(t * 6) : -.35 + .2 * Math.sin(t * 5)); c.scale.set(.62, i ? -.9 : .9, 1); });
      S.cam([mix(.5, .25, k), mix(1.3, 1.35, k), -4.3], [0, y + .72, z - .5], mix(48, 62, k), mix(-.08, .06, k)); ui.speed(raw, .45 * (1 - k * .5), [540, 780]);
    } else if (t < 15.0) {                                      // belly flop, and the sheet snaps shut
      const age = t - 14.0, lump = clamp(outBack(ramp(t, 14.3, 14.55)), 0, 1.15), dent = Math.max(0, Math.cos(age * 22)) * decay(t, 14, .5); S.mood('HORROR_DARK', [0, 0, -3], 1.25); home.lights(0); pile.root.visible = false; home.bounce(dent * .8 + .1 * (t < 14.4)); home.sheet(lump, t, .012);
      hero.root.visible = t < 14.42; hero.at(0, -.24 + Math.abs(Math.sin(age * 11)) * .28 * decay(t, 14, .4), -2.95, Math.PI).squash(1).pose({ ...DIVE, hip: [0, .9, 0], hipR: [1.55, 0, 0], head: [-.7, 0, 0], lf: [.24, .92 + .4 * decay(t, 14, .4), -.72], rf: [-.24, .92 + .5 * decay(t, 14, .4), -.7], lh: [.42, .92, .8], rh: [-.42, .92, .8] }, { lfR: [1.6, 0, 0], rfR: [1.6, 0, 0] }).face('horrified'); fx.dust([0, .45, -3.2], age, 1.15);
      S.cam([1.75, 1.45, -1.35], [0, .62, -3.3], 46, -.06); S.shake(decay(t, 13.98, .5) * 1.5 + pulse(t, 14.3, .25) * .3, raw); ui.flash('#fff', raw >= 14 && raw < 14.07 ? .75 : 0);
    } else if (t < 17.2) {                                      // the armour, and the arm that bounces off it
      const k = clamp(outBack(ramp(t, 15.0, 15.35)), 0, 1.2), hit = decay(t, 16.2, .5); S.mood('HORROR_DARK', [0, 0, -3], .85); home.lights(0); pile.root.visible = false; hero.root.visible = false; home.sheet(1 + .03 * Math.sin(t * 8) - .3 * hit * Math.cos((t - 16.2) * 26), t, .003 + .006 * pulse(t, 15.6, .6)); home.dome.set(k + .09 * hit * Math.cos((t - 16.2) * 30), t, hit);
      const arm = claws[0], reach = t < 16.2 ? inBack(ramp(t, 15.7, 16.2)) : 1 - outExpo((t - 16.2) * 1.6) * 1.5; arm.visible = t > 15.55 && t < 17.15; arm.position.set(-.62 - (1 - reach) * .5, 3.12 + (1 - reach) * .62 + .03 * Math.sin(t * 9), -2.9); arm.rotation.set(0, 0, -1.25 + (t > 16.2 ? .9 * outExpo((t - 16.2) * 1.4) : 0)); arm.scale.set(.85, 1.25, 1); fx.sparks([-.15, 1.62, -2.8], t - 16.2, 1.8);
      const jump = outBack(ramp(t, 16.2, 16.36)); S.cam([.3 - .5 * ramp(t, 15, 17.2), 1.4 - .08 * jump, .75 - .6 * ramp(t, 15, 16.2) - .35 * jump], [0, 1.05, -3.3], 50 - 5 * jump, .05 - .09 * ramp(t, 15, 17.2)); home.g.children.forEach(o => { if (o !== home.bed) o.visible = false; }); S.shake(decay(t, 15.0, .4) * .7 + hit, raw); ui.flash('#ffd34d', decay(t, 15.0, .25) * .8); ui.flash('#fff', raw >= 16.2 && raw < 16.27 ? .45 : 0); ui.glow = .7;
    } else if (t < 18.8) {                                      // inside: the calmest person in Chennai
      const k = ramp(t, 17.2, 18.8); S.mood('HORROR_DARK', [0, 0, -3], .7); home.lights(0); pile.root.visible = false; home.dome.set(1, t, 0); home.dome.g.children[0].visible = false; home.dome.lamp.intensity *= .55; peek(t, mixFace('smug', 'relieved', pulse(t, 17.95, .5)), [.5 * pulse(t, 17.55, .5) - .5 * pulse(t, 18.3, .5), 0], outBack(ramp(t, 17.2, 17.5)) * .28); S.cam([.1, 1.32 - .06 * k, -2.35 - .12 * k], [0, 1.0, -4.1], 40, .03 * Math.sin(t * 2)); ui.glow = .65;
    } else if (t < 20.6) {                                      // moonlight: it is a chair
      const k = ease(t, 18.8, 20.4); S.mood('HORROR_DARK', [-1.6, 0, 4.4], 1.9); home.lights(0); hero.root.visible = false; home.phone.set('idle', .15); { const f = clamp((t - 19.55) / .22) ** 2, w = decay(t, 19.77, .8) * Math.sin((t - 19.77) * 16); laundry(0, t, { rh: [mix(-.27, -.33, f), mix(.52, .2, f) , mix(.24, .1, f) + .1 * w], head: [.5 + .1 * f, .1, .15 + .03 * w] }); } S.cam([mix(.9, .15, k), mix(1.55, 1.15, k), mix(2.6, 3.0, k)], [-1.85, .72, 4.75], mix(44, 34, k)); ui.dark = .4;
    } else if (t < 21.8) {                                      // ... and the phone is out there
      const k = ease(t, 20.6, 20.95), ping = t > 21.05 ? 1 : 0; S.mood('HORROR_DARK', [-1.6, 0, 4.4], 1.0); home.lights(0); hero.root.visible = false; home.phone.set(ping ? 'ping' : 'idle', ping ? 1.6 + 1.2 * decay(t, 21.05, .4) : .1); home.phone.g.rotation.z = 2.3 + ping * .05 * Math.sin(t * 70) * decay(t, 21.05, .5); laundry(0, t);
      S.cam([mix(.15, -1.2, k), mix(1.15, 1.75, k), mix(3.0, 3.5, k)], [mix(-1.85, -1.98, k), .7, mix(4.75, 4.26, k)], mix(34, 30 - 4 * ramp(t, 21, 21.8), k), .05); ui.speed(raw, pulse(t, 20.6, .35) * .5);
    } else if (t < 22.75) {                                     // two enormous eyes
      const k = pop(t, 21.85, .22); S.mood('HORROR_DARK', [0, 0, -3], 1.5); home.lights(0); pile.root.visible = false; peek(t, 'horrified', [wob(t, 1) * .12, .05], .13 * k); S.cam([0, 1.18, -2.45 - .3 * ramp(t, 22.2, 22.4)], [0, .98, -4.1], 38, -.05); S.shake(.12, raw);
    } else {                                                    // the hoodie picks it up
      const u = t - 22.75, grab = ease(u, 0, .22), lift = ease(u, .2, .5), ok = u > .72, phoneAt = lerp3([-1.98, .73, 4.24], [-1.62, 1.12, 4.42], lift); S.mood('HORROR_DARK', [-1.6, 0, 4.4], .9); home.lights(0); hero.root.visible = false;
      const mode = u < .5 ? 'ping' : ok ? 'ok' : 'lock'; home.phone.set(mode, 1.7, 0); home.phone.g.position.set(...phoneAt); home.phone.g.rotation.set(mix(-Math.PI / 2, -.12, lift), mix(0, -.42, lift), mix(2.3, .06, lift)); const thumb = V(phoneAt[0] + .0, phoneAt[1] - .1 * lift, phoneAt[2] + .02);
      laundry(0, t, { hip: [0, .55 + .03 * pulse(u, .1, .2), .02], chest: [mix(.5, .16, lift), 0, 0], head: [mix(.5, .12, lift), mix(.1, -.35, lift), ok ? .12 * outBack(ramp(u, .72, .9)) : 0], lh: grab ? thumb.clone().lerp(V(-1.75, .5, 4.75), 1 - grab) : LIMP.lh, rh: [-.24, .56, .3] }); pile.limp(1 - lift); if (ok) pile.head.glow(outBack(ramp(u, .74, .86)));
      S.cam([mix(-1.0, -1.05, lift), mix(1.4, 1.28, lift), 2.95], [-1.8, mix(.88, 1.08, lift), 4.75], 42 - 4 * ramp(u, .5, 1.2), .05); ui.tick([330, 700], pop(u, .72, .2)); ui.flash('#28e06a', decay(u, .72, .2) * .35);
    }

    // The hero wrapped to the nose, with only his head and fingertips showing above the sheet.
    function peek(at, face, look, up) { home.sheet(1, at, .002, .6); hero.show('head'); hero.at(0, .02 + up, -4.02, 0).squash(1).pose({ hip: [0, .0, 0], chest: [0, 0, 0], head: [.04, wob(at * .6, 3) * .05, 0] }).face(face, look); }
  };
}
