// New Year 4: sparks from the centre stand on ECR. The bike is Appa's. So is the last word.
import { V } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob, clamp } from './moves.js';
import { person, STAND, mixFace, walk } from './people.js';
import { buildFx } from './fx.js';
import { nightSky, buildRoad, buildBike, helmet } from './outside.js';
import { smartphone } from './set.js';
import { onRoad } from './physics.js';

export const HITS = [], CUTS = [2.55, 3.4, 4.3, 6.7, 8.0, 10.05, 13.05, 15.3, 17.4];
const X = -.7, FALL = 6.75, SPEED = 14, SLOW = 1.1;
const gone = t => t < 6.8 ? t * SPEED : 6.8 * SPEED + SPEED * .5 * (1 - (1 - ramp(t, 6.8, 7.8)) ** 2) + SLOW * (Math.max(0, Math.min(t, 13.05) - 10.05) + Math.max(0, t - 17.4));

export default function (S, ui) {
  const road = buildRoad(), sky = nightSky([1.0, 4.6, 6.0, 11.0, 14.2, 18.4], Math.PI - .15), bike = buildBike(), hero = person('hero'), friend = person('friend'), appa = person('appa'), fire = [buildFx(), buildFx(), buildFx()], phone = smartphone(); S.scene.add(sky.g, road.g, bike.g, hero.root, friend.root, appa.root, phone.g, ...fire.map(f => f.g)); hero.head.g.add(helmet(0xf2b51d)); friend.head.g.add(helmet(0xd8344a));
  const seat = (who, z, more, hands) => who.at(X, bike.g.position.y, z, 0).pose({ hip: [0, .97, 0], hipR: [.12, 0, 0], chest: [.1, 0, 0], lf: [.2, .33, .26], rf: [-.2, .33, .26], lk: [.5, .2, 1], rk: [-.5, .2, 1], ...more }, hands);
  const grips = () => ({ lh: V(X + .35, bike.g.position.y + 1.12, .28), rh: V(X - .35, bike.g.position.y + 1.12, .28) });
  const wind = (who, t, k) => { who.flap.rotation.x = k * (.5 + .3 * Math.sin(t * 31)); who.head.sway?.(-.5 * k + .12 * k * Math.sin(t * 27), .08 * k * Math.sin(t * 23)); };
  const scrape = (t, size = 1) => fire.forEach((f, i) => { const a = (t + i * .11) % .33; f.sparks([X, .04, -.2 - a * 2.6], a, size * (.8 + .3 * i)); });
  const hold = (who, turn = [0, 0, 0], mode = 'ping') => { who.arms.r.end.updateWorldMatrix(true, false); phone.g.visible = true; phone.set(mode, 1); who.arms.r.end.localToWorld(phone.g.position.set(0, -.12, .03)); phone.g.rotation.set(...turn); phone.g.scale.setScalar(1.25); };
  const push = (who, t, at, turn, more, hands) => { const w = walk(t, 1.25, .24); who.at(...at, turn).pose({ ...w, hipR: [.42, 0, 0], hip: [0, .74, 0], chest: [.22, 0, .05 * Math.sin(t * 7.8)], head: [-.45 + .06 * Math.sin(t * 7.8), 0, .08 * Math.sin(t * 3.9)], ...more }, hands); };

  return t => {
    const d = gone(t), riding = t < 7.8; road.scroll(d, t); sky.set(t); fire.forEach(f => f.reset()); phone.g.visible = false; bike.g.position.set(X, riding ? .012 * wob(t * 2) : 0, 0); bike.g.rotation.set(0, 0, 0); bike.spin(d / .32); bike.lights(t < 7.2 ? 1 : t < 7.6 ? (Math.sin(t * 60) > 0 ? .8 : .1) : 0); bike.hang(1.25); road.stone.visible = false;
    for (const w of [hero, friend, appa]) { w.root.visible = true; w.root.rotation.set(0, 0, 0); w.squash(1); w.flap.rotation.x = 0; w.point('r', 0); } appa.root.visible = t >= 13.05; appa.head.specs('#fff', 0); S.mood('NIGHT_ROAD', [X, 0, 0]); ui.glow = .5; ui.dark = .35; const { k: boom, color } = sky.light(t); S.hemi.color.lerp(color, boom * .5);
    const lampPass = riding ? .75 + .35 * Math.max(0, Math.cos(d / 11 * 6.283)) : 1; S.key.intensity *= lampPass;

    if (t < 2.55) {                                                // two kings of the coast road
      const k = ramp(t, 0, 2.55); seat(hero, -.12, { head: [-.1, .1, .03 * wob(t, 1)] }, grips()).face('smug', [.2, 0]); seat(friend, -.56, { hip: [0, 1.0, 0], chest: [-.05, .1, .06 * Math.sin(t * 8)], head: [-.1, -.1, .05 * wob(t, 2)], rh: [-.42, 1.74 + .05 * Math.sin(t * 9), .38], re: [-1, 0, 0] }, { lh: V(X + .2, 1.55, -.15) }).face(mixFace('panicked', 'smug', .45), [0, 0]); hold(friend, [0, Math.PI, 0], 'feed'); wind(hero, t, 1); wind(friend, t, 1);
      S.cam([.75 - .5 * k, 1.05, 4.5 - .4 * k], [X + .05, 1.36, 0], 40, .05 * Math.sin(t * 1.5)); S.shake(.06, t); ui.speed(t, .35, [470, 860]);
    } else if (t < 3.4) {                                          // watch this
      seat(hero, -.12, { head: [-.05, -.25, .05] }, grips()).face('smug', [-.4, 0]); seat(friend, -.56, { hip: [0, 1.0, 0], head: [-.1, -.1, 0] }, { lh: V(X + .2, 1.55, -.15), rh: V(X - .2, 1.55, -.15) }).face('panicked'); wind(hero, t, 1); wind(friend, t, 1); S.cam([X - .5, 1.75, 2.6 - .3 * ramp(t, 2.55, 3.4)], [X + .02, 1.72, -.1], 40, -.06); S.shake(.05, t);
    } else if (t < 4.3) {                                          // the foot finds the centre stand
      const kick = ease(t, 3.5, 3.72); bike.hang(1.25 * (1 - kick)); seat(hero, -.12, { lf: [mix(.2, .27, kick), mix(.33, .13, kick), mix(.26, .02, kick)] }, grips()).face('focused'); seat(friend, -.56, { hip: [0, 1.0, 0] }, { lh: V(X + .2, 1.55, -.15), rh: V(X - .2, 1.55, -.15) }); wind(hero, t, 1); wind(friend, t, 1);
      if (t > 3.68) scrape(t, .8); S.cam([X + 1.75, .42, .85], [X, .42, -.12], 40, .08); S.shake(.08 + decay(t, 3.68, .3) * .7, t); if (t > 3.68) { S.key.color.set(0xffc060); S.key.position.set(X + .9, .3, -.6); S.key.target.position.set(X, .5, 0); S.key.intensity = 5 + 3 * wob(t * 3); S.side.intensity = 2.4; } ui.glow = .75;
    } else if (t < FALL - .05) {                                   // a comet with number plates
      const k = ramp(t, 4.3, 6.7); bike.hang(0); scrape(t, 1.5); seat(hero, -.12, { lf: [.27, .13, .02], head: [-.1, .3, .05 * wob(t, 1)] }, grips()).face('smug'); seat(friend, -.56, { hip: [0, 1.0 + .05 * Math.abs(Math.sin(t * 9)), 0], chest: [-.15, .6, .1 * Math.sin(t * 9)], head: [-.15, 1.3, 0], lh: [.5, 1.95, .1], rh: [-.5, 1.95, .1], le: [1, 0, 0], re: [-1, 0, 0] }).face('panicked', [.4, 0]); hold(friend, [0, 0, .2], 'feed'); wind(hero, t, 1); wind(friend, t, 1);
      S.cam([X + mix(1.5, .35, k), .5 + .15 * k, -3.5], [X + .05, 1.12, -.2], 47, .1 * Math.sin(t * 1.8)); S.shake(.14 + .1 * k, t); ui.speed(t, .6, [520, 1050], '255,220,140'); ui.glow = .85;
    } else if (t < 8.0) {                                          // clang
      const a = t - FALL, b = Math.max(0, a), z = -.3 - 2.5 * (1 - Math.exp(-b * 2.6)), hop = Math.abs(Math.cos(b * 7)) * .55 * Math.exp(-b * 2.4); seat(hero, -.12, { chest: [.1 + .25 * pulse(t, 6.9, .7), 0, 0], head: [-.1, mix(.2, 1.25, ease(t, 6.95, 7.3)), 0] }, grips()).face('horrified', [.5, -.3]); seat(friend, -.56, { hip: [0, 1.0, 0], chest: [.05, .5 * ease(t, 6.95, 7.2), 0], head: [.1, 1.2 * ease(t, 6.95, 7.2), 0] }, { lh: V(X + .2, 1.55, -.15), rh: V(X - .2, 1.55, -.15) }).face('horrified', [.5, -.4]);
      bike.stand.position.set(.1 + .35 * (1 - Math.exp(-b * 3)), .36 * Math.exp(-b * 8) + hop + .03, z); const flat = ease(b, .45, .8); bike.stand.rotation.set(mix(-b * 11 * Math.exp(-b * .9), -Math.PI / 2, flat), b * 5 * Math.exp(-b) * (1 - flat), mix(b * 6, Math.PI, flat)); if (b > 0) onRoad(bike.stand); fire[0].sparks([X + .3, .05, -.6], b, 1.6); if (b > .22) fire[1].sparks([X + .4, .05, -1.4], b - .22, .8);
      S.cam([X + 1.1, .38, -4.4], [X + .15, .82, -.8], 46, -.06); S.shake(decay(t, FALL, .4) * 1.1, t); ui.flash('#ffe9b0', decay(t, FALL, .12) * .7);
    } else if (t < 10.05) {                                        // it was never his bike
      const see = ease(t, 8.3, 8.7); bike.stand.visible = false; seat(hero, -.12, { lf: [.3, .09, .12], rf: [-.3, .09, .12], hip: [0, .9, 0], head: [.02, 0, .04 * wob(t * 2, 1)], chest: [-.04, 0, 0] }, { ...grips(), lfR: [.4, 0, 0], rfR: [.4, 0, 0] }).face(mixFace('horrified', 'panicked', .3 + .3 * Math.sin(t * 9) * see), [0, .1]); seat(friend, -.56, { hip: [0, 1.0, 0], chest: [0, .15, .12], head: [0, -.3, .1] }, { lh: V(X + .2, 1.55, -.15), rh: V(X - .2, 1.55, -.15) }).face('horrified', [-.5, -.1]); fire[0].sweat([X, 1.85, -.1], t, 1);
      S.cam([X + .35, 1.55, 3.6 - .5 * ramp(t, 8, 10.05)], [X + .03, 1.62, -.1], 38, .03);
    } else if (t < 13.05) {                                        // thirty kilometres
      const k = ramp(t, 10.05, 13.05); bike.stand.visible = false; road.stone.visible = true; road.stone.position.set(-2.3, 0, 1.25 - (t - 10.05) * SLOW * .5); road.stone.rotation.y = -.55; push(hero, t, [X + .52, 0, -.42], 0, { head: [-.4, .55, .05 * Math.sin(t * 7.8)] }, { rh: V(X + .08, .98, -.3), lh: V(X + .38, 1.13, .26) }); hero.face(mixFace('horrified', 'relieved', .35), [.3, .3]); push(friend, t + .4, [X - .05, 0, -1.55], 0, { head: [-.5, .5, .1 * Math.sin(t * 6)] }, { rh: V(X - .13, .92, -.84), lh: V(X + .13, .92, -.84) }); friend.face(mixFace('horrified', 'bliss', .3), [.3, .3]); fire[0].sweat([X + .5, 1.7, 0], t, 1); fire[1].sweat([X, 1.6, -1.1], t + .3, 1);
      S.cam([2.5 - .3 * k, 1.3, 2.9], [X + .02, 1.02, -.35], 44, -.02);
    } else if (t < 15.3) {                                         // he saw the status
      const k = ramp(t, 13.05, 15.3), show = outBack(ramp(t, 13.5, 13.8)); hero.root.visible = friend.root.visible = bike.g.visible = false; appa.at(X, 0, 2.2, Math.PI).pose({ rh: V(X + .3, mix(.9, 1.42, show), 1.78), re: [-1, -.6, 0], lh: [.24, 1.05, -.1], le: [1, 0, -.4], head: [.04, .1 * Math.sin(t * 1.3), 0] }).face('deadpan', [0, -.05]); hold(appa, [0, Math.PI, 0], 'feed'); phone.g.position.z -= .07; appa.head.specs('#ffffff', .8 * pulse(t, 14.3, .6)); S.key.position.set(X + 1.4, 4.4, -1.4); S.key.target.position.set(X, 1.2, 2.2); S.cam([X + .1, 1.35, -1.9 + .7 * k], [X, 1.45, 2.2], 36, 0); ui.dark = .5;
    } else if (t < 17.4) {                                         // a compliment
      bike.g.visible = true; bike.stand.visible = false; bike.g.rotation.y = 0; const nod = pulse(t, 16.3, .5); appa.at(X + .62, 0, 1.15, -1.75).pose({ rh: [-.2, 1.1, .36], re: [-1, -.4, 0], lh: [.2, 1.02, -.1], le: [1, 0, -.4], head: [.18 * nod, 0, 0] }).face('deadpan', [0, 0]); hold(appa, [-.4, 2.2, 0], 'feed'); hero.at(X - .55, 0, .25, .5).pose({ lh: [.05, 1.0, .32], rh: [-.05, 1.0, .32], head: [.1, 0, .03 * wob(t * 2, 1)], hip: [0, .77, 0] }).face('horrified', [.4, 0]); friend.at(X - .95, 0, -.45, .5).pose({ lh: [.05, 1.0, .32], rh: [-.05, 1.0, .32], head: [.2, .2, 0], hip: [0, .77, 0] }).face('panicked', [.3, -.6]); fire[0].sweat([X - .55, 1.75, .25], t, 1); fire[1].sweat([X - .95, 1.7, -.45], t, 1);
      S.cam([X + .1, 1.4, 6.3 - .3 * ramp(t, 15.3, 17.4)], [X - .1, 1.25, .4], 40, 0);
    } else {                                                       // the king rides home
      bike.g.visible = true; bike.stand.visible = false; bike.lights(1); const sway = .03 * Math.sin(t * 3.9); bike.g.rotation.z = sway; appa.at(X, 0, -.1, 0).pose({ hip: [0, .97, 0], hipR: [-.05, 0, sway], chest: [-.08, 0, 0], head: [-.06, .1 * Math.sin(t * 1.4), 0], lf: [.24, .36, .3], rf: [-.24, .36, .3], lk: [.5, .2, 1], rk: [-.5, .2, 1] }, grips()).face(mixFace('smug', 'deadpan', .4), [0, .1]); appa.cloth.visible = true;
      push(hero, t, [X + .52, 0, -.95], -.08, { head: [-.5, .1, .1 * Math.sin(t * 6)] }, { rh: V(X + .13, .92, -.55), lh: V(X + .3, .95, -.5) }); hero.face(mixFace('horrified', 'relieved', .35), [0, .3]); push(friend, t + .4, [X - .55, 0, -1.0], .08, { head: [-.5, -.1, .1 * Math.sin(t * 7)] }, { lh: V(X - .13, .92, -.55), rh: V(X - .3, .95, -.5) }); friend.face(mixFace('horrified', 'bliss', .3), [0, .3]); fire[0].sweat([X + .52, 1.7, -.8], t, 1); fire[1].sweat([X - .55, 1.65, -.85], t, 1);
      S.cam([X + .55 - .3 * ramp(t, 17.4, 20), 1.45, 4.9 - .3 * ramp(t, 17.4, 20)], [X, 1.22, -.3], 40, .02); S.shake(.02, t);
    }
    if (t < 13.05) bike.g.visible = true;
  };
}
