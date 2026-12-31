// New Year 9: the city was meant to vanish in the smoke. Only the new tyre did.
import { V, group } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, SIT, mixFace } from './people.js';
import { wall, plasticChair } from './set.js';
import { buildFx } from './fx.js';
import { nightSky, buildRoad, buildBike, buildFront, helmet } from './outside.js';
import { smoke, fogger, glass, clear, put, inHand } from './props.js';

export const HITS = [], CUTS = [2.2, 4.15, 6.75, 9.15, 11.35, 13.2, 15.85];
const X = -.7, TURN = .75, REAR = [X - .62 * Math.sin(TURN), .12, -.62 * Math.cos(TURN)];

export default function (S, ui) {
  const night = group(), road = buildRoad(), sky = nightSky([.5, 2.9], Math.PI - .15), bike = buildBike(0x1d5fa8), front = buildFront(wall), chair = plasticChair(), hero = person('hero'), friend = person('friend'), appa = person('appa'), fx = [buildFx(), buildFx()], puff = smoke(90, 0xe2e4ea, .5), fog = smoke(110, 0xf1f1ec, .42), gun = fogger(), tea = glass(), hats = [helmet(0xf2b51d), helmet(0xd8344a)], cast = [hero, friend, appa], things = [bike.g, gun, tea, chair];
  night.add(sky.g, road.g); S.scene.add(night, front.g, puff.g, fog.g, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g)); hero.head.g.add(hats[0]); friend.head.g.add(hats[1]); front.draw(1, 0);
  // Soot is a tint: every material of a boy keeps its own colour and gets darker.
  const dirt = [hero, friend].map(w => { const all = new Map(); w.root.traverse(o => { if (o.isMesh && o.material.color) all.set(o.material, o.material.color.clone()); }); return k => { for (const [m, c] of all) m.color.copy(c).multiplyScalar(mix(1, .34, k)); }; });
  const ride = (more, t) => { bike.g.visible = true; bike.g.position.set(X, .012 * wob(t * 3), 0); bike.g.rotation.set(0, TURN, 0); hero.root.visible = true; hero.at(X, bike.g.position.y, 0, TURN).pose({ hip: [0, .97, -.12], hipR: [.12, 0, 0], chest: [.1, 0, 0], lf: [.2, .33, .14], rf: [-.34, .06, .1], lk: [.5, .2, 1], rk: [-.5, .2, 1], lh: [.35, 1.12, .28], rh: [-.35, 1.12, .28], ...more }); };

  return t => {
    const street = t < 15.85; fx.forEach(f => f.reset()); clear(cast, things); puff.off(); fog.off(); night.visible = street; front.g.visible = !street; hats.forEach(h => { h.visible = street; }); dirt.forEach(d => d(t < 6.3 ? 0 : street ? 1 : 0)); road.scroll(0, t); road.stone.visible = false; sky.set(t); bike.lights(1); bike.hang(1.25);
    S.mood(street ? 'NIGHT_ROAD' : 'DAWN', street ? [X, 0, 0] : [0, 0, .5]); ui.glow = street ? .5 : .35; ui.dark = street ? .32 : .2; if (street) { const { k, color } = sky.light(t); S.hemi.color.lerp(color, k * .4); }

    if (t < 2.2) {                                                 // the crowd goes wild, all one of it
      const k = ramp(t, 0, 2.2), a = t * 12, rev = Math.max(0, Math.sin(t * 9)); ride({ head: [-.05 + .08 * rev, .1, 0], chest: [.1 + .05 * rev, 0, 0] }, t); hero.face('smug', [.2, 0]); bike.spin(t * 9); puff.set(REAR, .35 + .4 * k, t, [.3, .1, .3], [-.9, .7, -.7], .7);
      friend.root.visible = true; friend.at(X + .98, .17 * Math.abs(Math.sin(a * .5)), .15, -.55).pose({ ...STAND, lh: [.42, 1.68 + .12 * Math.sin(a), .12], rh: [-.42, 1.68 - .12 * Math.sin(a), .12], head: [-.1, 0, .1 * Math.sin(a * .5)] }).face(mixFace('panicked', 'smug', .4), [-.4, 0]);
      S.cam([X + .75 - .2 * k, .85, 4.7 - .4 * k], [X + .36, 1.12, 0], 42, .05 * Math.sin(t * 1.7)); S.shake(.06 + .05 * rev, t); ui.speed(t, .3 * rev, [470, 880]);
    } else if (t < 4.15) {                                         // he explains the science
      const k = ramp(t, 2.2, 4.15), wide = outBack(ramp(t, 2.5, 2.9)); ride({ rh: [mix(-.35, -.62, wide), mix(1.12, 1.5, wide), .25], re: [-1, -.3, 0], head: [-.08, -.35, .06 * Math.sin(t * 3)] }, t); hero.face('smug', [-.1, 0]); bike.spin(t * 9); puff.set(REAR, .7, t, [.3, .1, .3], [-.9, .7, -.7], .8); S.cam([X + 1.35, 1.05, 3.1 - .35 * k], [X + .08, 1.32, 0], 42, -.06); S.shake(.05, t);
    } else if (t < 6.75) {                                         // the city vanishes, then the tyre
      const burst = t - 6.3, k = ramp(t, 4.15, 6.2), after = burst > 0; ride({ head: [after ? .1 : -.05, .15, .05 * wob(t * 3)], chest: [.12, 0, .04 * wob(t * 4)] }, t); hero.face(after ? 'horrified' : mixFace('smug', 'panicked', ease(t, 5.5, 6.2)), [0, 0]); bike.spin(t * 46); if (after) bike.g.position.y = hero.root.position.y = -.06; puff.set(REAR, .75 + .25 * k, t * 1.5, [.4 + 1.2 * k, .1 + .4 * k, .4 + 1.0 * k], [-.8 + .7 * k, 1.1, -.5 + .5 * k], .9 + 1.1 * k);
      friend.root.visible = true; friend.at(X + 1.0, .1 * Math.abs(Math.sin(t * 8)), .1, -.6).pose({ ...STAND, lh: [.4, 1.6, .1], rh: [-.4, 1.6, .1] }).face(after ? 'horrified' : 'panicked', [-.4, -.3]); fx[0].sparks(REAR, (t * 3) % .33, 1.0); fx[1].boom([REAR[0], .35, REAR[2] + .3], 0, burst); ui.flash('#fff4d8', decay(t, 6.3, .3) * .9);
      S.cam([X + 1.6 - .3 * k, .55, 3.9 - .3 * k], [X + .2, .95, -.1], 46, .07); S.shake(.08 + .1 * k + decay(t, 6.3, .4) * 1.4, t);
    } else if (t < 9.15) {                                         // two statues of coal
      const cough = pulse(t % 1.1, .2, .3), blinkOn = t < 7.3; hero.root.visible = friend.root.visible = true; hero.at(X - .4, 0, .2, .15).pose({ ...STAND, lh: [.3, .82, .06], rh: [-.3, .82, .06], chest: [.12 * cough, 0, 0], head: [.1 * cough, .3 * ease(t, 7.6, 7.9), 0] }).face(blinkOn ? 'deadpan' : 'horrified', [ease(t, 7.6, 7.9) * .5, 0]); friend.at(X + .42, 0, .15, -.15).pose({ ...STAND, rh: [-.1, 1.36, .3], re: [-1, -.4, 0], lh: [.5, mix(.8, .95, cough), .35], chest: [.18 * cough, 0, 0], head: [.12 * cough, -.2, 0] }).face(blinkOn ? 'deadpan' : 'panicked', [-.3, 0]);
      puff.set([X, .5, -.9], mix(1, .7, ramp(t, 6.75, 9)), t, [2.6, .8, .6], [.4, 1.0, 0], 1.5); fx[0].dust([X - .4, 1.95, .2], t - 6.95, .5); fx[1].dust([X + .42, 1.95, .2], t - 7.1, .5); S.cam([X + .1, 1.35, 4.5 - .35 * ramp(t, 6.75, 9.15)], [X, 1.22, .2], 40, .02);
    } else if (t < 11.35) {                                        // something with glasses is in the smoke
      const come = ease(t, 8.9, 10.1), k = ramp(t, 9.15, 11.35); appa.root.visible = true; appa.at(X, 0, mix(-1.8, .2, come), 0).pose({ ...STAND, lh: [.12, .95, -.2], rh: [-.12, .95, -.2], le: [1, 0, -.4], re: [-1, 0, -.4], head: [.06, 0, 0] }).face('deadpan', [0, 0]); appa.head.specs('#ffe9b0', .9 * (1 - ease(t, 10.0, 10.5))); puff.set([X, .6, mix(-.2, -.9, come)], 1, t, [2.4, 1.0, .8], [.3 + 1.2 * come, .8, 0], 1.6); S.cam([X + .05, .95, 4.1 - .5 * k], [X, 1.38, .1], 40, 0); S.key.intensity *= .55 + .45 * come;
    } else if (t < 13.2) {                                         // the city hero, actual size
      const k = ramp(t, 11.35, 13.2); hero.root.visible = appa.root.visible = true; hero.root.scale.setScalar(1); hero.at(X + .28, 0, .3, -.45).pose({ ...STAND, hip: [0, .66, 0], chest: [-.05, 0, .03 * wob(t * 3)], lh: [.16, 1.1, .26], rh: [-.16, 1.1, .26], le: [1, -.4, -.2], re: [-1, -.4, -.2], head: [-.3, 0, .03 * wob(t * 3, 1)] }).face(mixFace('horrified', 'panicked', .4), [-.3, .5]); appa.at(X - .5, 0, .1, .7).pose({ ...STAND, lh: [.27, 1.0, .02], rh: [-.27, 1.0, .02], le: [1, 0, -.4], re: [-1, 0, -.4], head: [.2, .1, 0] }).face('deadpan', [.3, -.3]); puff.set([X, .5, -1.2], .8, t, [2.8, .8, .5], [.4, .9, 0], 1.5); fx[0].sweat([X + .28, 1.45, .35], t, 1); S.cam([X + .2 - .1 * k, 1.75, 4.6], [X - .06, 1.18, .2], 38, -.03);
    } else if (t < 15.85) {                                        // everybody gets the smoke they asked for
      const give = outBack(ramp(t, 14.3, 14.7)), k = ramp(t, 13.2, 15.85); hero.root.visible = appa.root.visible = true; appa.at(X - .45, 0, .1, .5).pose({ ...STAND, lh: [.25, mix(.9, 1.16, give), mix(.15, .5, give)], rh: [-.02, mix(.9, 1.1, give), mix(.15, .42, give)], head: [-.02, .1, .05 * Math.sin(t * 4)] }).face(mixFace('smug', 'relieved', .3 * give), [.3, 0]); hero.at(X + .52, 0, .15, -.6).pose({ ...STAND, hip: [0, .78, 0], lh: [.2, .85, .1], rh: [-.2, .85, .1], head: [.05 + .2 * give, 0, .1 * give] }).face(mixFace('panicked', 'deadpan', give), [-.4, -.5 * give]);
      if (give > .02) { const p = V(.12, 1.16, .5).applyAxisAngle(V(0, 1, 0), .5).add(appa.root.position); put(gun, [p.x + .0, mix(.6, p.y + .02, give), p.z], [0, 1.25, .0], .72); } puff.set([X, .5, -1.4], .6, t, [2.8, .8, .5], [.4, .9, 0], 1.4); S.cam([X + .1, 1.35, 4.5 - .4 * k], [X, 1.24, .1], 40, .02);
    } else {                                                       // the whole street says thank you
      const a = t * 4.4, w = mix(-.75, .75, .5 - .5 * Math.cos((t - 15.85) * 1.35)), dir = Math.sin((t - 15.85) * 1.35) >= 0 ? 1 : -1, cough = pulse(t % .9, .1, .3); hero.root.visible = friend.root.visible = appa.root.visible = chair.visible = true; const step = { lf: [.1, .1 * Math.max(0, Math.sin(a)), .16 * Math.cos(a)], rf: [-.1, .1 * Math.max(0, -Math.sin(a)), -.16 * Math.cos(a)] };
      hero.at(w, 0, .75, .5 * dir).pose({ ...STAND, ...step, lh: [.16, 1.08, .42], rh: [-.1, 1.02, .2], chest: [.1, 0, 0], head: [.05, 0, .05 * Math.sin(a)] }).face('deadpan', [0, 0]); inHand(gun, hero, 'l', [-.06, -.1, .1], [.18, .5 * dir + .5 * dir, 0]); gun.scale.setScalar(.72); friend.at(w - .62 * dir, 0, .35, .5 * dir).pose({ ...STAND, ...step, rh: [-.06, 1.36, .28], re: [-1, -.4, 0], lh: [.42, .9 + .15 * cough, .2], chest: [.15 + .2 * cough, 0, 0], head: [.15 * cough, 0, 0] }).face(mixFace('panicked', 'bliss', .5 * cough), [0, -.3]);
      fog.set([w + .9 * dir, .75, 1.15], 1, t * 1.2, [.7, .4, .5], [1.0 * dir, .9, .3], 1.15); chair.position.set(-1.2, 0, -1.0); chair.rotation.y = .5; appa.at(-1.2, 0, -.96, .5).pose({ ...SIT, hip: [0, .53, 0], rh: [-.12, 1.2 + .06 * Math.sin(t * 2), .34], re: [-1, -.4, 0], lh: [.24, .78, .25], head: [-.03, .1, .05 * Math.sin(t * 2.3)] }).face('bliss'); inHand(tea, appa, 'r', [0, -.09, .05]); S.cam([.25, 1.4, 5.9 - .4 * ramp(t, 15.85, 19)], [-.12, 1.12, .2], 42, .01);
    }
  };
}
