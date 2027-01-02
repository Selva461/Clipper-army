// Bala is at the library. The library sells mango juice, and Mani uncle reads his paper there.
import * as THREE from 'three';
import { V, group, rod, slab, tone } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, SIT, mixFace } from './people.js';
import { buildFx } from './fx.js';
import { buildHome, plasticChair, NEW_YEAR } from './set.js';
import { buildTeaStall, stallBench } from './places.js';
import { book } from './things.js';
import { clear, glass, newspaper, offHand, put, table } from './props.js';

export const HITS = [], CUTS = [2.55, 6.05, 8.75, 11.95, 14.45, 19.2, 24.95];       // each cut waits until its line is over

const straw = color => rod(.0075, .24, tone(color, .5), [0, 0, 0], undefined, 12);
function mango() { const g = group(glass(0xf29a1f)), a = straw(0xd8344a), b = straw(0x2f7de0); g.children[0].scale.setScalar(1.75); a.position.set(-.035, .13, 0); a.rotation.z = .24; b.position.set(.035, .13, 0); b.rotation.z = -.24; g.add(a, b); return g; }

export default function (S, ui) {
  const stall = buildTeaStall({ signY: 2.2, signSize: .78, name: 'அண்ணா ஜூஸ் கடை' }), home = buildHome(NEW_YEAR), hero = person('hero'), divya = person('divya'), uncle = person('uncle'), appa = person('appa'), amma = person('amma'), cast = [hero, divya, uncle, appa, amma], fx = [buildFx(), buildFx()];
  const desk = table(.8, .6, .72), juice = mango(), his = glass(0xf29a1f), chairs = [plasticChair(), plasticChair(), plasticChair()], seat = stallBench(1.3), paper = newspaper(), notes = book(['PHYSICS'], 0x1c3f8f, 300), proof = group(straw(0xd8344a), straw(0x2f7de0)), tray = group(rod(.21, .018, tone(0xd5dade, .2, .85), [0, 0, 0], undefined, 40)), cup = glass(0x6a3a1c); proof.children[0].position.x = -.018; proof.children[1].position.x = .018; proof.children[0].rotation.z = .12; proof.children[1].rotation.z = -.12; cup.position.y = .065; tray.add(cup);
  const things = [desk, juice, his, ...chairs, seat, paper, notes, proof, tray]; S.scene.add(stall, home.g, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g));
  const seated = (who, x, z, turn, more) => { who.root.visible = true; return who.at(x, 0, z, turn).pose({ ...SIT, hip: [0, .52, .02], ...more }); };
  const sofaSeat = (who, x, more, turn = 0) => seated(who, x, 2.35, turn, { hip: [0, .55, 0], lf: [.15, 0, .46], rf: [-.15, 0, .46], ...more });
  const sofa = () => { home.sofa.position.set(0, 0, 2.3); home.sofa.rotation.y = -Math.PI / 2; };
  // Both hands on the two edges of the paper; `down` 0 hides the reader, 1 shows all of the face.
  const reading = (who, down, x, z, turn = 0) => { const y = mix(1.42, .98, down), c = Math.cos(turn), s = Math.sin(turn), ahead = .41, at = V(x + s * ahead, y, z + c * ahead); put(paper, at.toArray(), [-.12 - .5 * down, turn, 0]); return { lh: V(at.x + c * .37, y - .02, at.z - s * .37), rh: V(at.x - c * .37, y - .02, at.z + s * .37) }; };
  const atStall = t => { stall.visible = true; home.g.visible = false; put(desk, [-.1, 0, 1.55]); put(chairs[0], [-.62, 0, 1.25], [0, .55, 0]); put(seat, [-.08, 0, .2], [0, 0, 0]); S.mood('DAY_BRIGHT', [0, 0, 1.2]); ui.glow = .3; ui.dark = .2; put(juice, [-.1, .84, 1.58]); };
  const hall = t => { stall.visible = false; home.g.visible = true; home.reset(); home.fan.set(t * 6); home.lights(0); home.phone.g.visible = home.chair.visible = false; home.clock.set(6, 40); sofa(); S.mood('DAY_BRIGHT', [0, 0, 3]); ui.glow = .32; ui.dark = .24; };

  return t => {
    fx.forEach(f => f.reset()); clear(cast, things); cast.forEach(w => { w.point('r', 0); w.point('l', 0); }); appa.head.specs('#fff', 0); appa.fold();

    if (t < 2.55) {                                                // two straws, one glass, one newspaper too many
      const k = ramp(t, 0, 2.55), down = ease(t, .12, .5), caught = ease(t, .55, .75), love = 1 - caught; atStall(t); put(chairs[1], [.44, 0, 1.25], [0, -.5, 0]); const hold = reading(uncle, down, -.08, .22, 0);
      seated(uncle, -.08, .2, 0, {}).pose({ ...SIT, hip: [0, .52, .02], head: [.02, -.12, .04 * Math.sin(t * 7) * down] }, hold).face(mixFace('smug', 'relieved', .4), [-.4, .1]);
      seated(hero, -.62, 1.2, .55, { chest: [.3 * love, 0, 0], head: [-.05, mix(.35, .75, caught), 0], lh: [.24, .78, .42], rh: [-.2, .78, .42] }).face(mixFace('bliss', 'horrified', caught), [.9 * caught, .1]); seated(divya, .44, 1.2, -.5, { chest: [.3 * love, 0, 0], head: [-.05, -.2, 0], lh: [.2, .78, .42], rh: [-.22, .78, .42] }).face(mixFace('bliss', 'calm', caught), [-.4, 0]);
      S.cam([-.14 + .1 * k, 1.75, 6.1 - .5 * k], [-.09, 1.22, 1.0], 40, .02); S.shake(decay(t, .6, .3) * .5, t);
    } else if (t < 6.05) {                                         // the first idea is never the best one
      const k = ramp(t, 2.55, 6.05), idea = ease(t, 4.5, 4.75), regret = ease(t, 5.6, 5.85); atStall(t); seated(hero, -.62, 1.2, .4, { chest: [.05, 0, 0], head: [0, .25, .05 * wob(t, 1)], lh: [mix(.24, .42, idea), mix(1.1, 1.3, idea) + .03 * Math.sin(t * 11), mix(.42, .28, idea)], le: [1, -.4, 0], rh: [-.28, mix(1.05, 1.18, idea) + .03 * Math.sin(t * 11 + 1), .38], re: [-1, -.4, 0] }).face(mixFace('horrified', 'smug', .55 * idea * (1 - regret)), [.5, .1]); fx[0].sweat([-.78, 1.42, 1.3], t, 1);
      put(chairs[1], [.44, 0, 1.25], [0, -.5, 0]); seated(divya, .44, 1.2, -.75, { head: [0, -.15 + .2 * regret, .1 * idea] }).face([1.05, .9, .3, .06, .1, .7, 0, mix(0, -.4, idea)], [mix(-.5, .6, regret), 0]); S.cam([0, 1.5, 5.3 - .35 * k], [-.1, 1.2, 1.2], 37, .02 * k);
    } else if (t < 8.75) {                                         // she has never seen this person
      const k = ramp(t, 6.05, 8.75), slide = ease(t, 6.05, 6.42), x = mix(.3, .68, slide), ask = ease(t, 6.45, 6.7); atStall(t); juice.visible = false; put(juice, [-.32, .84, 1.58]); put(chairs[1], [x, 0, 1.25], [0, -.35, 0]); put(chairs[2], [.02, 0, .7], [0, .1, 0]);
      seated(divya, x, 1.2, -.35, { head: [0, -.5 * ask, .1 * ask], rh: [mix(-.24, -.42, ask), mix(.7, 1.05, ask), mix(.36, .3, ask)], re: [-1, -.4, 0], lh: [.2, .66, .36] }).face([1.05, 1, .12, .08, -.15, .9, 0, .7], [-.7 * ask, 0]); seated(hero, -.62, 1.2, .45, { head: [.04, .3, .12 * ease(t, 7.9, 8.3)], lh: [.24, .78, .42], rh: [-.2, .78, .42] }).face(mixFace('horrified', 'deadpan', .35), [.8, 0]); S.cam([.04, 1.6, 6.2 - .3 * k], [.04, 1.12, 1.1], 40, -.02); S.shake(decay(t, 6.05, .3) * .3, t);
    } else if (t < 11.95) {                                        // home, and somebody else is reading the paper
      const k = ramp(t, 8.75, 11.95), come = ease(t, 8.75, 9.6), pat = pulse(t, 9.5, .5); hall(t); const hold = reading(uncle, 0, .52, 2.35, 0); sofaSeat(uncle, .52, {}).pose({ ...SIT, hip: [0, .55, 0], lf: [.15, 0, .46], rf: [-.15, 0, .46] }, hold); sofaSeat(appa, -.42, { lh: [.3, .72, .3], rh: [-.42, .78 - .08 * pat, .2], head: [0, -.3, .05 * Math.sin(t * 2)], chest: [-.02, 0, 0] }).face(mixFace('smug', 'relieved', .5), [-.5, .1]);
      hero.root.visible = true; hero.at(mix(-1.5, -1.16, come), 0, 3.5, 2.2).pose({ ...STAND, lh: [.1, 1.02, .24], rh: [-.08, .98, .26], le: [1, -.4, -.2], re: [-1, -.4, -.2], head: [0, .15, 0] }); offHand(notes, hero, 'l', [-.06, .06, .05], [0, 2.2 + Math.PI, 0]); S.cam([-.05, 1.6, 7.3 - .3 * k], [-.27, 1.1, 2.5], 48, .01);
    } else if (t < 14.45) {                                        // he even brought the book
      const k = ramp(t, 11.95, 14.45), up = outBack(ramp(t, 12.25, 12.6)); hall(t); hero.root.visible = true; hero.at(-.1, 0, 3.0, .1).pose({ ...STAND, lh: [.14, mix(.95, 1.12, up), .36], rh: [-.3, mix(.9, 1.5, up), mix(.2, .24, up)], le: [1, -.4, 0], re: [-1, -.4, 0], chest: [-.05, 0, 0], head: [-.08, 0, .05 * Math.sin(t * 4)] }).face(mixFace('smug', 'relieved', .5), [.1, .1]); offHand(notes, hero, 'l', [0, .08, .06], [0, .1, 0]); S.cam([.1, 1.45, 6.1 - .4 * k], [-.08, 1.2, 2.9], 38, -.02);
    } else if (t < 19.2) {                                         // exhibit A, two pieces; and a witness
      const k = ramp(t, 14.45, 19.2), show = outBack(ramp(t, 16.3, 16.65)), fold = ease(t, 18.45, 18.8), wave = ease(t, 18.75, 18.95); hall(t); appa.head.specs('#fff', .8 * decay(t, 16.5, .5)); const hold = reading(uncle, fold, .52, 2.35, 0); sofaSeat(uncle, .52, {}).pose({ ...SIT, hip: [0, .55, 0], lf: [.15, 0, .46], rf: [-.15, 0, .46], head: [0, -.1, .08 * Math.sin(t * 9) * wave] }, hold).face(mixFace('smug', 'relieved', .6), [-.2, 0]);
      sofaSeat(appa, -.42, { rh: [mix(-.34, -.2, show), mix(.72, 1.3, show), mix(.3, .46, show)], re: [-1, -.4, 0], lh: [.3, .72, .3], head: [.02, .1, .04 * Math.sin(t * 2)], chest: [.04, 0, 0] }).face(mixFace('deadpan', 'focused', .4), [.1, 0]); if (show > .02) offHand(proof, appa, 'r', [0, .1, .05], [0, 0, 0]); appa.grip('r', show); S.cam([mix(-.3, .06, fold), 1.45, mix(5.7 - .5 * ramp(t, 14.45, 18.4), 6.6, fold)], [mix(-.34, .05, fold), 1.14, 2.5], 38, .02); S.shake(decay(t, 16.5, .3) * .4, t);
    } else if (t < 24.95) {                                        // Amma counts as well
      const k = ramp(t, 19.2, 24.95), stare = ease(t, 21.5, 21.9), chill = ease(t, 21.4, 22.2); hall(t); const hold = reading(uncle, 1, .3, 2.35, 0); sofaSeat(uncle, .3, {}).pose({ ...SIT, hip: [0, .55, 0], lf: [.15, 0, .46], rf: [-.15, 0, .46], head: [0, mix(.35, .45, chill), .02 * wob(t, 2) * chill] }, hold).face(mixFace('smug', 'horrified', chill), [.7, .2]); amma.root.visible = true; amma.at(1.05, 0, 2.95, -.75).pose({ ...STAND, lh: [.3, .98, .02], le: [1, 0, -.4], rh: [-.16, 1.04, .42], re: [-1, -.4, 0], chest: [.04 + .1 * stare, 0, 0], head: [.05, -.2 * stare, .08 * Math.sin(t * 3) * (1 - stare)] }).face(mixFace('relieved', 'focused', stare), [-.5, -.2]); offHand(tray, amma, 'r', [0, .06, .03], [0, 0, 0]); amma.grip('r', .4);
      fx[0].sweat([.3, 1.45, 2.6], t, chill); S.cam([.5, 1.5, 7.0 - .5 * k], [.66, 1.15, 2.6], 38, -.01);
    } else {                                                       // and the paper goes up again
      const up = ease(t, 27.35, 28.0), k = ramp(t, 24.95, 30.6), bow = ease(t, 25.0, 25.3); hall(t); const hold = reading(uncle, 1 - up, .46, 2.35, 0); sofaSeat(uncle, .46, {}).pose({ ...SIT, hip: [0, .55, 0], lf: [.15, 0, .46], rf: [-.15, 0, .46], head: [.05 * bow, -.1, .03 * wob(t, 3)] }, hold).face(mixFace('horrified', 'panicked', .5), [0, .2]);
      sofaSeat(appa, -.46, { lh: [.34, .72, .28], rh: [-.34, .72, .28], head: [0, mix(.1, .75, ease(t, 27.0, 27.3)), 0] }).face(mixFace('deadpan', 'focused', .5), [.8, 0]); hero.root.visible = amma.root.visible = true; const grin = ease(t, 27.9, 28.3); hero.at(-.95, 0, 2.95, .7).pose({ ...STAND, lh: [.1, .84, -.24], rh: [-.1, .84, -.24], le: [1, 0, -.5], re: [-1, 0, -.5], head: [.18 * (1 - grin), .25, .1 * grin] }).face(mixFace('horrified', 'smug', grin), [.7, 0]); amma.at(1.0, 0, 2.9, -.7).pose({ ...STAND, lh: [.3, .98, .02], le: [1, 0, -.4], rh: [-.3, .98, .02], re: [-1, 0, -.4], head: [0, -.1, .05 * Math.sin(t * 3)] }).face(mixFace('focused', 'deadpan', .4), [-.5, 0]); S.cam([0, 1.55, 7.4 - .25 * k], [0, 1.1, 2.6], 52, 0);
    }
  };
}
