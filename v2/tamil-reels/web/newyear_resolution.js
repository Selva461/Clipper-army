// New Year 2: Bala swears off his phone. His unwashed clothes remember last year's promise.
import { V } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob, lerp3 } from './moves.js';
import { buildHome, plasticChair, shirts, NEW_YEAR } from './set.js';
import { person, STAND, LIMP, blend, mixFace } from './people.js';
import { buildFx } from './fx.js';

export const HITS = [], CUTS = [2.65, 5.0, 6.35, 7.95, 10.0, 12.35, 14.3];
const PILE = [-.85, 0, 1.7], SEAT = V(.72, .47, 3.55), HERO = { ...STAND, hip: [0, .82, 0], chest: [-.12, 0, 0], head: [-.14, 0, 0], lh: [.24, .92, .12], rh: [-.24, .92, .12], le: [1, 0, -.4], re: [-1, 0, -.4], lf: [.2, 0, 0], rf: [-.2, 0, 0] };
const TALL = { ...STAND, hip: [0, .8, .05], lh: [.36, .72, .12], rh: [-.36, .72, .12] };

export default function (S, ui) {
  const home = buildHome(NEW_YEAR), hero = person('hero'), pile = person('laundry'), stool = plasticChair(), folded = shirts(), fx = buildFx(); stool.add(folded); S.scene.add(home.g, hero.root, pile.root, stool, fx.g);
  const monster = (up, eyes, more = {}, at = PILE, turn = .3) => { pile.at(...at, turn).pose({ ...blend(LIMP, TALL, up), ...more }).glow(eyes); pile.root.scale.setScalar(1 + .22 * up); pile.limp(1 - up); };
  const phoneAt = (p, turn, mode = 'feed', k = 1, s = 0) => { home.phone.g.visible = true; home.phone.set(mode, k, s); home.phone.g.position.set(...p); home.phone.g.rotation.set(...turn); };

  return t => {
    home.reset(); fx.reset(); home.lights(0); home.phone.g.visible = false; home.clock.set(8, 5); home.fan.set(t * 5); home.sofa.visible = true; home.chair.position.set(SEAT.x, 0, SEAT.z); home.chair.rotation.set(0, -.25, 0); stool.position.set(...PILE); stool.rotation.y = .3; hero.root.visible = pile.root.visible = true; hero.squash(1); hero.root.rotation.set(0, 0, 0); hero.flap.rotation.x = 0; hero.point('r', 0); pile.squash(1); ui.glow = .35; ui.dark = .28; S.mood('DAY_BRIGHT', [0, 0, 3.2]); monster(0, 0);
    const twitch = pulse(t, 9.05, .25) + pulse(t, 9.5, .4);

    if (t < 2.65) {                                                // a hero is born
      const k = ramp(t, 0, 2.65), snap = outBack(ramp(t, 1.45, 1.65)); hero.at(.05, 0, 3.1, mix(.5, 0, snap)).pose(blend(HERO, { ...HERO, rh: [-.42, 1.72, .15], re: [-1, -.2, 0], chest: [-.16, .1, 0] }, snap)).squash(1 + .06 * pulse(t, 1.45, .3)).face(mixFace('smug', 'focused', .3), [0, .3]); hero.flap.rotation.x = -.35 + .15 * Math.sin(t * 12); hero.point('r', snap);
      phoneAt([SEAT.x, SEAT.y + .01, SEAT.z], [-Math.PI / 2, 0, .3], 'idle', .3); S.cam([-.25 + .4 * k, .8, 6.6 - .5 * k], [0, 1.45, 3.1], 41, .05 - .08 * k); S.shake(decay(t, 1.5, .3) * .4, t); ui.speed(t, .5 * pulse(t, 1.4, .6), [540, 820]);
    } else if (t < 5.0) {                                          // the oath: one hand up, the other puts the phone away
      const put = ease(t, 3.5, 4.6), let_go = ease(t, 4.7, 4.95), hand = V(.45, 1.3, 3.42).lerp(V(SEAT.x - .02, SEAT.y + .1, SEAT.z), put).lerp(V(.5, .95, 3.4), let_go); hero.at(.1, 0, 3.05, .15).pose({ lh: hand, rh: [-.42, 1.55, .22], re: [-1, -.4, 0], hip: [0, .8 - .1 * put * (1 - let_go), 0], chest: [.3 * put * (1 - let_go), 0, -.12 * put * (1 - let_go)], head: [-.25 * put * (1 - let_go), -.35 * put, 0] }).face(mixFace('smug', 'focused', .6), [mix(0, -.6, put), .3]);
      const p = put < .995 ? hand.clone().add(V(0, -.08, .05)) : V(SEAT.x, SEAT.y + .01, SEAT.z); phoneAt([p.x, p.y, p.z], put < .995 ? [-.3 - 1.2 * put, 0, .2] : [-Math.PI / 2, 0, .3], 'idle', .6); S.cam([.5, 1.35, 6.5], [.25, 1.25, 3.2], 38, 0); S.shake(decay(t, 4.7, .2) * .2, t);
    } else if (t < 6.35) {                                         // it does not even wait
      const buzz = (pulse(t, 5.1, .5) + pulse(t, 5.9, .4)) * Math.sin(t * 120) * .02, near = ease(t, 5.95, 6.35); hero.at(.05, 0, 2.95, .4).pose({ lh: V(.55, 1.1, 3.25).lerp(V(SEAT.x, .68, SEAT.z - .03), near), hip: [0, .76, .05], chest: [.35 * near, 0, 0] }).face('panicked', [.4, -.6]); phoneAt([SEAT.x + buzz, SEAT.y + .012, SEAT.z], [-Math.PI / 2, 0, .3 + buzz * 2], 'ping', 1); S.cam([.8, 1.25 - .12 * ramp(t, 5, 6.35), 4.25], [.7, .5, 3.5], 40, .06); S.mood('DAY_BRIGHT', [0, 0, 3.2], .6);
    } else if (t < 7.95) {                                         // a man fighting himself, and losing
      const lose = ease(t, 7.0, 7.7), k = ramp(t, 6.35, 7.95); hero.at(0, 0, 3.1, 0).pose({ lh: [.3, 1.15, .28], rh: [-.12, 1.28, .3], re: [-1, -.4, 0], chest: [.05, .12 * lose, .03 * wob(t, 2)], head: [.06, -.15 + .3 * lose, .04 * wob(t, 1)] }).face(mixFace('panicked', 'smug', .2 + .5 * lose), [mix(.2, .9, ease(t, 6.5, 6.9)), -.5]); fx.sweat([0, 1.6, 3.1], t, 1); S.cam([.1, 1.6, 5.35 - .5 * k], [0, 1.6, 3.1], 36, .03);
    } else if (t < 10.0) {                                         // four seconds. A record.
      const k = ramp(t, 7.95, 10); hero.at(.2, 0, 3.3, -.1).pose({ hip: [0, .72, 0], chest: [.28, 0, 0], head: [.22, 0, .05 * Math.sin(t * 6)], lh: [.12, .98, .46], rh: [-.1, .98, .46] }).face(mixFace('bliss', 'panicked', .55), [0, -.7]); phoneAt([.16, 1.07, 3.78], [-.7, Math.PI - .1, 0], 'feed', 1, (t - 8) * 2.2);
      monster(.1 * twitch, t > 9.5 ? ease(t, 9.5, 9.65) : 0, { head: [.5 - .7 * twitch, .1, .15] }); S.cam([.1, 1.45, 6.5 - .6 * k], [-.12, 1.2, 3.1], 38, -.03);
    } else if (t < 12.35) {                                        // somebody has a question
      const up = outBack(ramp(t, 10.0, 10.35)), know = ease(t, 10.5, 10.8), tilt = Math.sin(t * 2.6) * .08; S.mood('HALL_TUBE_ON', [0, 0, 3.2], .55); monster(up, 1, { head: [.22, .1, tilt], lh: lerp3([.36, .72, .12], [.2, 1.12, .3], ease(t, 11.2, 11.6)) }, [-.5, 0, 2.3], .25); stool.position.set(-.95, 0, 1.6); hero.at(.36, 0, 3.4, -.05).pose({ hip: [0, .74, 0], chest: [mix(.28, .02, know), 0, 0], head: [mix(.22, -.05, know), 0, .02 * wob(t * 2, 1)], lh: [.12, 1.12, .5], rh: [-.1, 1.12, .5] }).face(mixFace('bliss', 'horrified', know), [-.8 * know, .1]);
      phoneAt([.34, 1.2, 3.9], [-.5, Math.PI - .05, 0], 'feed', 1, 4.4); fx.sweat([.36, 1.5, 3.4], t, know); S.cam([.05, .95, 6.45 - .3 * ramp(t, 10, 12.3)], [0, 1.4, 3], 42, .05); S.shake(decay(t, 10.05, .4) * .8, t); ui.dark = .45;
    } else if (t < 14.3) {                                         // the best excuse he has
      const say = pulse(t, 12.9, 1.2); S.mood('HALL_TUBE_ON', [0, 0, 3.2], .8); monster(1, 1, { head: [.25, .1, .05] }, [-.62, 0, 2.75], 1.1); hero.at(.45, 0, 3.05, -.75).pose({ lh: [.16, .95, -.2], le: [1, 0, -.6], rh: [-.36, 1.15 + .12 * say, .3], re: [-1, -.4, 0], chest: [-.1, 0, .06 * Math.sin(t * 7)], head: [-.12, 0, .1 * Math.sin(t * 6)] }).face(mixFace('smug', 'panicked', .5 + .15 * Math.sin(t * 9)), [-.5, .5]); fx.sweat([.45, 1.6, 3.05], t, 1);
      phoneAt([.6, .92, 3.33], [0, .8, .2], 'feed', .8, 4.4); S.cam([.1, 1.4, 7.0 - .3 * ramp(t, 12.35, 14.3)], [-.03, 1.38, 3], 40, -.03);
    } else {                                                       // no washing, no phone
      const lift = outBack(ramp(t, 14.4, 14.75)), me = ease(t, 15.3, 15.7), hop = Math.abs(Math.sin((t - 14.8) * 7)) * (t > 14.8 && t < 16.2 ? 1 : 0); S.mood('HALL_TUBE_ON', [0, 0, 3.2], .85); const hand = V(.0, 1.05, 3.3).lerp(V(-.16, 2.36, 2.8), lift); monster(1, 1, { head: [.12 + .1 * pulse(t, 15.3, .8), .25, 0], rh: [-.12, mix(.72, 1.05, me), .32], re: [-1, -.3, 0] }, [-.62, 0, 2.75], .7); pile.pose({ ...TALL, head: [.15, .2, .04 * Math.sin(t * 5)], rh: lerp3([-.36, .72, .12], [-.08, 1.12, .3], me), re: [-1, -.4, 0] }, { lh: hand }); pile.limp(0);
      phoneAt([hand.x, hand.y + .08, hand.z + .06], [0, .1, .08 * Math.sin(t * 8)], 'feed', 1, 4.4); hero.at(.36, .2 * hop, 3.2, -.55).pose({ lh: [.35, 1.55 + .25 * hop, .25], rh: [-.12, 1.75 + .2 * hop, .3], le: [1, -.2, 0], re: [-1, -.2, 0], chest: [-.12, 0, .05], head: [-.3, 0, 0] }).face(t > 16.2 ? mixFace('horrified', 'deadpan', ease(t, 16.2, 16.5)) : 'horrified', [-.4, .9]); S.cam([.05, 1.1, 6.9 - .3 * ramp(t, 14.3, 17)], [-.08, 1.52, 3], 42, .03); S.shake(decay(t, 14.45, .3) * .5, t);
    }
  };
}
