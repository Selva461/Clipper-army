// Queue 13: the forty-hour course, and the one minute of it that got done.
import * as THREE from 'three';
import { group, slab, ball, tone, rng } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay } from './moves.js';
import { person, STAND, mixFace } from './people.js';
import { buildHome, NEW_YEAR } from './set.js';
import { buildFx } from './fx.js';
import { clear, put, screen, label, laptop, table, words } from './props.js';
import { steelPlate } from './things.js';

export const HITS = [], CUTS = [3.25, 6.25, 7.25, 9.1, 11.65, 13.7];
const neon = () => label(1.5, .42, 900, 252, (c, w, h) => { c.fillStyle = '#16121f'; c.fillRect(0, 0, w, h); c.shadowColor = '#ff2fa0'; for (const b of [60, 26, 8]) { c.shadowBlur = b; words(c, 'HUSTLE', w / 2, h / 2 + 6, 190, '#ffb8e2', 'center', w - 70); } }, true);
function fruit() { const g = steelPlate(), r = rng(3), kinds = [[0xffe9a8, .6], [0xe8402a, .5], [0xff9a2a, .5]]; for (let i = 0; i < 15; i++) { const a = r() * 6.28, d = .13 * Math.sqrt(r()), [c, k] = kinds[i % 3], p = [Math.cos(a) * d, .035 + .02 * (i % 3), Math.sin(a) * d]; g.add(i % 3 ? slab(.055, .045, .045, tone(c, k), p, [0, a, .3], .01) : ball(.032, tone(c, k), p)); } return g; }
// The course page. `k` is how much of the welcome video is over.
function course(c, w, h, k) { c.fillStyle = '#12141d'; c.fillRect(0, 0, w, h); words(c, 'AI MASTER COURSE', 40, 62, 58, '#fff'); words(c, '40 HOURS', w - 40, 62, 50, '#ffd23f', 'right'); const q = c.createLinearGradient(0, 110, w, 480); q.addColorStop(0, '#5a35ff'); q.addColorStop(1, '#ff2fa0'); c.fillStyle = q; c.beginPath(); c.roundRect(40, 110, w - 80, 380, 24); c.fill(); words(c, 'WELCOME', w / 2, 270, 150, '#fff', 'center'); words(c, 'VIDEO 1 OF 212', w / 2, 390, 56, 'rgba(255,255,255,.85)', 'center'); c.fillStyle = '#3a3f52'; c.fillRect(40, 520, w - 80, 20); c.fillStyle = '#ff3b3b'; c.fillRect(40, 520, (w - 80) * k, 20); words(c, `0:${String(Math.floor(59.9 * k)).padStart(2, '0')}`.replace('0:59', '1:00'), 40, 580, 52, '#fff'); words(c, '1:00', w - 40, 580, 52, '#fff', 'right'); }

export const JOKES = [[6.25, 7.25, 'float', 'the lesson fills the picture']];        // rules of physics.js that are broken on purpose, in scene time
export default function (S, ui) {
  const home = buildHome(NEW_YEAR), hero = person('hero'), appa = person('appa'), fx = [buildFx(), buildFx()], desk = table(1.3, .6, .68), lap = laptop(), sign = neon(), plate = fruit(), big = screen(960, 640), page = group(slab(1.3, .88, .04, tone(0x1b1d24, .4), [0, 0, 0], undefined, .02)), face = new THREE.Mesh(new THREE.PlaneGeometry(1.24, .826), big.material), cast = [hero, appa], things = [desk, lap.g, sign, plate, page]; face.position.z = .022; page.add(face); S.scene.add(home.g, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g));
  const seat = (more, hands) => { hero.root.visible = true; return hero.at(0, 0, 2.62, 0).pose({ ...STAND, hip: [0, .56, 0], lf: [.16, .05, .42], rf: [-.16, .05, .42], lk: [.2, .5, 1], rk: [-.2, .5, 1], ...more }, hands); };
  const room = (open, lit) => {       // the sign hangs where the first caption stands, so it comes with the second shot
    put(desk, [0, 0, 3.15]); put(lap.g, [0, .705, 3.16], [0, Math.PI, 0], 1.15); lap.open(open); put(sign, [-.15, 2.47, .13], [0, 0, 0], .7); sign.visible = lit; };

  return t => {
    home.reset(); fx.forEach(f => f.reset()); clear(cast, things); home.phone.g.visible = home.chair.visible = home.clock.g.visible = false; home.fan.set(t * 3); home.lights(1); ui.glow = .5; ui.dark = .28; S.mood('HALL_TUBE_ON', [0, 0, 3]); room(t < 7.9 ? 1 : 1 - .955 * ease(t, 7.9, 8.1), t >= 3.25);

    if (t < 3.25) {                                                // the siren
      const k = ramp(t, 0, 3.25), bang = pulse(t, 1.9, .25), sh = Math.sin(t * 22); seat({ hip: [0, .66, .02], chest: [.1, 0, .02 * sh], rh: [-.4, 1.52 + .04 * sh - .7 * bang, .2 + .2 * bang], re: [-1, 0, -.1], lh: [.4, 1.52 - .04 * sh - .7 * bang, .2 + .2 * bang], le: [1, 0, -.1], head: [-.06, 0, .03 * sh] }).face([1.4, .5, -.1, .08, .2, .6, .5, -.9], [0, -.05]); fx[0].sweat([0, 1.5, 2.7], t * 1.4, 1); S.cam([.2 - .15 * k, 1.4, 5.9 - .5 * k], [0, 1.28, 2.8], 41, -.03); S.shake(.1 + .8 * decay(t, 1.95, .25), t); ui.speed(t, .6, [540, 800], '255,90,90');
    } else if (t < 6.25) {                                         // he is going to finish everything
      const type = ease(t, 4.4, 4.6), k = ramp(t, 3.25, 6.25), a = Math.sin(t * 34) * type, b = Math.cos(t * 31) * type; seat({ chest: [mix(-.05, .16, type), 0, 0], rh: [mix(-.05, -.12, type), mix(1.12, .84 + .03 * a, type), mix(.4, .42, type)], lh: [mix(.05, .12, type), mix(1.12, .84 + .03 * b, type), mix(.4, .42, type)], re: [-1, -.1, 0], le: [1, -.1, 0], head: [.06 * type, 0, .04 * Math.sin(t * 6)] }).face(mixFace('smug', 'focused', type), [0, -.4 * type]); S.cam([.7 - .25 * k, 1.5, 5.3 - .3 * k], [0, 1.25, 2.8], 40, .04); S.shake(.1 * type, t); ui.speed(t, .4 * type, [540, 800], '170,220,255');
    } else if (t < 7.25) {                                         // video 1 of 212
      const k = ramp(t, 6.25, 7.15); put(page, [0, 1.45, 3.9], [0, 0, 0], .69); big.draw((c, w, h) => course(c, w, h, k)); home.lights(.3); S.cam([0, 1.45, 6.1 - .15 * k], [0, 1.45, 3.9], 41, 0);
    } else if (t < 9.1) {                                          // he has studied
      const k = ramp(t, 7.25, 9.1), shut = ease(t, 7.9, 8.1), dust = pulse(t, 8.5, .3); seat({ chest: [-.1 * shut, 0, 0], rh: [-.14, mix(1.06, .79, shut) + .1 * dust, mix(.52, .46, shut)], lh: [.14, mix(1.06, .79, shut), mix(.52, .46, shut)], re: [-1, -.1, 0], le: [1, -.1, 0], head: [-.08 * shut, 0, .06 * shut] }).face(mixFace('calm', 'bliss', .8), [0, 0]); S.cam([-.1, 1.4, 5.3 - .4 * k], [0, 1.25, 2.8], 39, -.02); S.shake(.4 * decay(t, 8.08, .2), t);
    } else if (t < 11.65) {                                        // and now the break
      const k = ramp(t, 9.1, 11.65), up = outBack(ramp(t, 9.15, 9.6)), back = ease(t, 10.3, 10.8), lift = mix(.94 * ease(t, 10.2, 10.5), .74, ease(t, 10.55, 10.8)), out = mix(mix(.42, .1, ease(t, 10.05, 10.28)), .62, ease(t, 10.48, 10.78)); seat({ hip: [0, .56, -.1 * back], chest: [-.18 * up - .1 * back, 0, 0], rh: [mix(-.45 * up - .1, -.38, back), mix(mix(1, 2.0, up), 1.5, back), mix(.1, -.2, back)], lh: [mix(.45 * up + .1, .38, back), mix(mix(1, 2.0, up), 1.5, back), mix(.1, -.2, back)], re: [-1, 0, 0], le: [1, 0, 0], lf: [.14, lift, out], rf: [-.1, lift + .02 * back, out + .02 * back], lk: [.2, 1, .2], rk: [-.2, 1, .2], head: [-.16 * up + .1 * back, 0, .05] }).face(back > .4 ? 'bliss' : [.5, .9, 0, .1, .6, .9, .5 * up * (1 - back), 0], [0, .3]); S.cam([.35, 1.5, 5.7 - .2 * k], [0, 1.32, 2.8], 41, .02);
    } else {                                                       // the progress report
      const near = t >= 13.7, k = near ? ramp(t, 13.7, 16) : ramp(t, 11.65, 13.7), come = ease(t, 11.65, 12.1), go = ease(t, 14.95, 15.25), leave = ramp(t, 15.1, 16.1), sad = ease(t, 15.15, 15.4), step = Math.abs(Math.sin(t * 9)) * (leave > 0 ? .03 : 0);
      seat({ chest: [-.08 * (1 - sad) + .12 * sad, .15, 0], head: [-.06, .3, .05], rh: [-.3, mix(near ? 1.62 : 1.0, 1.15, sad), .3], re: [-1, -.2, 0], lh: [mix(.16, .5, sad), mix(.86, 1.15, sad), mix(.42, .4, sad)], le: [1, -.2, 0] }).face(mixFace(near ? 'smug' : 'calm', 'panicked', sad), [.7, .1]); hero.point('r', near ? 1 - sad : 0);
      appa.root.visible = true; appa.at(mix(mix(1.3, .72, come), 1.75, leave), step, 2.55, mix(-.5, 1.6, go)).pose({ ...STAND, rh: [-.15, 1.08, .42], re: [-1, -.3, 0], lh: [.15, 1.08, .42], le: [1, -.3, 0], head: [.05, mix(-.1, 0, go), .05 * (1 - go)] }).face(mixFace('relieved', 'deadpan', near ? ease(t, 14.45, 14.6) : .25), [-.5 * (1 - go), 0]); const a = mix(-.5, 1.6, go), px = appa.root.position; put(plate, [px.x + Math.sin(a) * .46, 1.1 + step, px.z + Math.cos(a) * .46], [0, a, 0]); S.cam([.3, 1.5, 5.6 - .25 * k], [.3, 1.38, 2.7], 45, near ? .02 : -.02); S.shake(.3 * decay(t, 14.5, .2), t);
    }
  };
}
