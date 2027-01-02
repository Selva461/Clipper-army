// New Year 3: Appa has promised not to shout. Bala finds out how strong a promise is.
import { V } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob, clamp } from './moves.js';
import { buildHome, NEW_YEAR } from './set.js';
import { person, SIT, STAND, blend, mixFace } from './people.js';
import { buildFx } from './fx.js';

export const HITS = [], CUTS = [3.05, 4.95, 7.5, 9.05, 10.75, 12.25, 13.3, 14.7, 16.0];
const DIAL = V(2.5, 1.28, 3.675), ROCKER = V(2.5, 1.46, 3.515);
const PRAY = { ...STAND, lh: [.035, 1.16, .34], rh: [-.035, 1.16, .34], le: [1, -.5, 0], re: [-1, -.5, 0], head: [-.08, 0, 0] };
const speed = t => t < 3.9 ? 5 : t < 15.0 ? mix(5, 17, ease(t, 3.9, 4.8)) : mix(17, 0, ramp(t, 15.0, 16.2)), turned = t => { let a = 0; for (let s = 0; s < t; s += 1 / 60) a += speed(s) / 60; return a; };

export default function (S, ui) {
  const home = buildHome(NEW_YEAR), hero = person('hero'), appa = person('appa'), fx = buildFx(); S.scene.add(home.g, hero.root, appa.root, fx.g);
  const praying = (t, anger, at = [0, 0, 2.6], turn = 0) => { const shiver = anger * .012; return appa.at(...at, turn).pose({ ...PRAY, head: [-.08 + .1 * anger + wob(t * 2.3, 1) * shiver * 2, wob(t * 2, 4) * shiver * 2, 0], lh: [.035 + wob(t * 3, 2) * shiver, 1.16, .34], rh: [-.035 + wob(t * 3, 2) * shiver, 1.16, .34], hip: [0, .8 + .008 * Math.sin(t * 2), 0] }); };

  return t => {
    home.reset(); fx.reset(); home.phone.g.visible = false; hero.root.visible = appa.root.visible = true; hero.squash(1); appa.squash(1); hero.root.rotation.set(0, 0, 0); hero.flap.rotation.x = 0; hero.point('r', 0); appa.head.specs('#fff', 0); ui.glow = .4; ui.dark = .3;
    const lit = t >= 8.7 && t < 15.0, windy = t > 4 && t < 15.5; home.clock.set(12, t < 13.3 ? 0 : 1); home.lights(lit ? 1 : 0); home.board.set(lit, t < 3.9 ? 2 : mix(2, 5, clamp(outBack(ramp(t, 3.9, 4.05)), 0, 1.08))); home.fan.set(turned(t), { blur: windy ? 1 : 0 }); S.mood('DAY_BRIGHT', [0, 0, 3]); if (windy) appa.cloth.rotation.x = .04 * Math.sin(t * 19);

    if (t < 3.05) {                                                // a new man
      const k = ramp(t, 0, 3.05); hero.root.visible = false; praying(t, 0).face(mixFace('bliss', 'relieved', .15)); appa.head.g.parent.rotation.z = .05 * Math.sin(t * 1.6); S.cam([.25 - .3 * k, 1.35, 6.0 - .5 * k], [0, 1.62, 2.6], 40, 0); ui.glow = .7;
    } else if (t < 4.95) {                                         // first test
      const reach = ease(t, 3.1, 3.55), snap = clamp(outBack(ramp(t, 3.88, 4.05)), 0, 1.1); appa.root.visible = false; hero.at(1.78, 0, 4.3, 2.5).pose({ hip: [0, .78, 0], chest: [.15, 0, 0], rh: DIAL.clone().add(V(mix(-.5, -.07, reach), .02, mix(.5, .08, reach))), head: [0, mix(.15, 1.1, ease(t, 4.15, 4.4)) , 0] }, { rhR: [1.5, 0, 1.2 + .7 * snap] }).face('smug', [.3 + .4 * snap, 0]);
      S.cam([mix(.3, .55, snap), 1.45, mix(2.5, 2.65, snap)], [2.05, 1.4, 3.98], 52, -.05 * snap); S.shake(decay(t, 3.92, .3) * .5, t); fx.sparks([2.45, 1.3, 3.67], t - 3.9, .22);
    } else if (t < 7.5) {                                          // calm. Entirely calm.
      const k = ramp(t, 4.95, 7.5), tic = pulse(t, 5.25, .18) + pulse(t, 6.1, .18) + pulse(t, 6.6, .3); hero.root.visible = false; praying(t, .3 + .5 * k).face(strained(.25 + .3 * k + .4 * tic), [.5 * tic, .5 * tic]); appa.head.specs('#ff2010', .35 * tic); S.cam([.05, 1.55, 5.0 - .55 * k], [0, 1.63, 2.6], 34, .03 * tic); S.shake(.1 * tic, t);
    } else if (t < 9.05) {                                         // second test
      const press = ease(t, 8.45, 8.7), smile = ease(t, 8.75, 8.95); appa.root.visible = false; hero.at(1.78, 0, 4.2, 2.45).pose({ hip: [0, .8, 0], chest: [.08, 0, .05 * Math.sin(t * 9)], rh: ROCKER.clone().add(V(mix(-.45, -.05, press), .02, mix(.45, .03, press))), head: [0, 1.1, .1 * Math.sin(t * 9)] }, { rhR: [1.5, 0, 1.2] }).face('smug', [.7, 0]); hero.point('r', 1);
      S.cam([.55, 1.5, 2.65], [2.05, 1.45, 3.98], 51, .05); ui.flash('#fff', .35 * decay(t, 8.7, .15)); hero.root.position.y = .03 * smile * Math.abs(Math.sin(t * 9));
    } else if (t < 10.75) {                                        // the kettle
      const k = ramp(t, 9.05, 10.75), tic = pulse(t, 9.25, .2) + pulse(t, 9.95, .2) + pulse(t, 10.35, .35); hero.root.visible = false; S.mood('BOSS_RED', [0, 0, 2.7], .55 + .35 * k); praying(t, 1.4 + k).squash(1 - .05 * k + .01 * wob(t * 3)).face(mixFace('panicked', 'angry', .8), [.4 * wob(t * 2, 1), .2]); appa.head.specs('#ff2010', .3 + .4 * tic); fx.dust([-.27, 1.72, 2.6], (t * 1.3) % .7, .28); S.cam([-.1, 1.5, 5.3 - .5 * k], [0, 1.5, 2.6], 34, -.04); S.shake(.05 + .12 * k, t); ui.glow = .6;
    } else if (t < 12.25) {                                        // one step too far
      const k = ramp(t, 10.75, 12.25), sway = Math.sin(t * 5); appa.root.visible = false; S.mood('HALL_TUBE_ON', [0, 0, 3.4], .85); hero.at(0, 0, 3.4, 0).pose({ hip: [.02 * sway, .8, 0], hipR: [0, .1 * sway, 0], chest: [0, .12 * sway, 0], head: [-.12, 0, .16 + .04 * sway], lh: [.05, 1.12, .32], rh: [-.05, 1.12, .32], le: [1, -.5, 0], re: [-1, -.5, 0] }).face(mixFace('relieved', 'calm', .6), [0, .6]); S.cam([0, 1.75, 5.7 - .35 * k], [0, 1.5, 3.4], 37, 0);
    } else if (t < 13.3) {                                         // nothing at all happens. That is the worst part.
      const k = ramp(t, 12.25, 13.3), open = ease(t, 12.75, 12.95); hero.root.visible = false; S.mood('BOSS_RED', [0, 0, 2.7], .4 + .6 * open); praying(t, 0).face(mixFace('bliss', 'angry', open), [0, .1]); appa.head.specs('#ff2010', .95 * open); S.cam([0, 1.6, 4.5 - 1.05 * k * k], [0, 1.66, 2.6], 34, .05 * k); S.shake(.25 * open * k, t); ui.dark = .55; ui.glow = .7;
    } else if (t < 16.0) {                                         // happy new year
      const a = t - 13.3, blow = a < 1.4 ? outBack(ramp(a, 0, .25)) : 1 - ease(t, 15.2, 15.7), loud = Math.max(0, 1 - ramp(t, 15.1, 15.7)); const wide = t >= 14.7;
      appa.at(-.74, 0, 2.7, .95).pose({ hip: [0, .82, .05], hipR: [.1, 0, 0], chest: [.16 * blow, 0, 0], head: [-.16 * blow, 0, .03 * wob(t * 2, 2)], lh: [.62, .95, -.25], rh: [-.62, .95, -.25], lf: [.2, 0, .2], rf: [-.2, 0, -.15] }).squash(1 + .06 * blow).face(FURY, [.2, 0]); appa.head.specs('#ff2010', .7 * loud); if (appa.talk === null && loud > .2) appa.face([1.4, .5, 0, -.02, .8, 1.3, 1.15 * loud, -.6], [.2, 0]);
      const back = .3 * ease(t, 13.3, 14.4), up = .14 * blow * (1 + .3 * Math.sin(t * 18)); hero.at(.28 + back, up, 3.1, -1.75).pose({ hip: [0, .8, 0], hipR: [-.3 * blow, 0, 0], chest: [-.2 * blow, 0, .05 * wob(t, 3)], head: [-.05 * blow, 0, .1 * wob(t, 4)], lh: [.5, 1.2 + .1 * Math.sin(t * 31), -.42 * blow], rh: [-.5, 1.25 + .1 * Math.sin(t * 27), -.42 * blow], lf: [.16, .12 * blow, .42 * blow], rf: [-.16, .2 * blow, .3 * blow] }).face(mixFace('horrified', 'panicked', .5 + .5 * Math.sin(t * 23)), [0, 0]); hero.flap.rotation.x = 1.1 * blow + .2 * Math.sin(t * 34);
      home.chair.position.set(1.7 + .5 * back, .25 * blow * Math.abs(Math.sin(t * 9)), 4.4); home.chair.rotation.set(-.5 * blow, 2 + t * 1.2 * loud, .3 * wob(t, 6) * blow);
      S.mood(t < 13.38 ? 'BOSS_RED' : 'HALL_TUBE_ON', [0, 0, 3], t > 15.0 ? .6 : 1); if (wide) S.cam([.05, 1.5, 7.9 - .3 * ramp(t, 14.7, 16)], [.1, 1.35, 2.9], 40, -.05); else S.cam([.15 - .2 * a, .95, 7.0], [0, 1.42, 2.9], 45, .08); S.shake((.45 + .3 * wob(t, 1)) * loud, t); ui.speed(t, .8 * loud, [300, 760]); ui.flash('#fff', .8 * decay(t, 13.3, .15)); ui.flash('#fff', .4 * decay(t, 15.0, .12));
    } else {                                                       // peace returns
      const k = ramp(t, 16, 18), dizzy = t * 7; praying(t, 0, [-.62, 0, 1.7], .12).face(mixFace('bliss', 'relieved', .1)); hero.at(.42, 0, 3.35, -.1).pose({ ...SIT, hip: [0, .14, 0], hipR: [-.1, 0, 0], head: [.05 * Math.sin(t * 3), .1 * Math.sin(t * 2.3), .2 * Math.sin(t * 2.6)], lh: [.36, .1, .2], rh: [-.3, .55 + .12 * ease(t, 17.0, 17.3), .35], lf: [.24, .03, .72], rf: [-.24, .03, .72], lk: [.2, 1, 0], rk: [-.2, 1, 0] }).face(mixFace('horrified', 'relieved', .45), [.8 * Math.cos(dizzy), .8 * Math.sin(dizzy)]); hero.head.g.rotation.x = 0; hero.flap.rotation.x = 0;
      home.chair.position.set(1.7, .25, 4.0); home.chair.rotation.set(-1.45, .7, 0); S.cam([.05, 1.0, 6.9 - .35 * k], [0, 1.02, 2.8], 40, 0);
    }
  };
}
const strained = k => mixFace('relieved', 'angry', clamp(k)), FURY = [1.35, .55, 0, -.04, .85, 1.35, 1.1, -.7];
