// Queue 9: thirty minutes a day, and who else is awake at two.
import { group, mesh, slab, tone } from './kit.js';
import * as THREE from 'three';
import { clamp, mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, mixFace } from './people.js';
import { buildHome, smartphone, NEW_YEAR } from './set.js';
import { buildFx } from './fx.js';
import { screen, words, clear, put, inHand, offHand } from './props.js';
import { inBed, overBed } from './things.js';

export const HITS = [], CUTS = [2.85, 5.8, 7.65, 9.8, 11.55, 13.4];
// The big screen with the limit on it. `left` 0 to 1 of the thirty minutes; then the grey page, and `press` on the button that everybody presses.
function limitPhone() {
  const s = screen(540, 1120), g = group(slab(.5, 1, .05, tone(0x14161c, .3, .4), [0, 0, 0], undefined, .04)), glassy = new THREE.Mesh(new THREE.PlaneGeometry(.45, .935), s.material); glassy.position.z = .027; g.add(glassy);
  return { g, show({ over = 0, left = 1, press = 0 }) { s.draw((c, w, h) => { const q = c.createLinearGradient(0, 0, 0, h); q.addColorStop(0, over ? '#e9ecf2' : '#2a2f6a'); q.addColorStop(1, over ? '#cfd5e0' : '#7a2f7c'); c.fillStyle = q; c.fillRect(0, 0, w, h); if (!over) { c.lineWidth = 34; c.strokeStyle = 'rgba(255,255,255,.2)'; c.beginPath(); c.arc(w / 2, 470, 190, 0, 7); c.stroke(); c.strokeStyle = '#7dff8a'; c.beginPath(); c.arc(w / 2, 470, 190, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * left); c.stroke(); words(c, '30:00', w / 2, 480, 130, '#fff', 'center'); words(c, 'DAILY LIMIT', w / 2, 800, 74, '#fff', 'center'); return; }
    words(c, '9:35', 40, 50, 40, '#22252e'); c.fillStyle = '#e0182c'; c.beginPath(); c.arc(w / 2, 330, 110, 0, 7); c.fill(); words(c, '30', w / 2, 340, 130, '#fff', 'center'); words(c, 'TIME LIMIT', w / 2, 540, 88, '#22252e', 'center', w - 50); words(c, 'REACHED', w / 2, 640, 100, '#e0182c', 'center', w - 50); const k = 1 - .07 * press; c.fillStyle = press ? '#1746d8' : '#3a6bff'; c.beginPath(); c.roundRect(w / 2 - 225 * k, 800 - 62 * k, 450 * k, 124 * k, 60); c.fill(); words(c, 'IGNORE', w / 2, 806, 70 * k, '#fff', 'center'); words(c, 'for today', w / 2, 920, 46, '#6a7080', 'center'); }); } };
}

export const JOKES = [[0, 5.8, 'float', 'the phone fills the picture']];        // rules of physics.js that are broken on purpose, in scene time
export default function (S, ui) {
  const home = buildHome(NEW_YEAR), hero = person('hero'), amma = person('amma'), fx = [buildFx(), buildFx()], big = limitPhone(), phone = smartphone(), phone2 = smartphone(), pillow = group(slab(.66, .3, .2, tone(0xf1ede2, .95), [0, 0, 0], undefined, .09)), cast = [hero, amma], things = [big.g, phone.g, phone2.g, pillow];
  const red = [-1, 1].map(x => { const m = mesh(new THREE.TorusGeometry(.082, .006, 8, 26), tone(0xe0404a, .5), [x * .105, .035, .262]); m.castShadow = false; return m; }); hero.head.g.add(...red);
  const glowLamp = new THREE.PointLight(0x7fb4ff, 0, 3, 1.3); S.scene.add(home.g, glowLamp, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g));
  const scroll = (t, speed) => { const a = (t * speed) % 1; return Math.floor(t * speed) + ease(a, .1, .4); };
  const inDoor = (more, look) => { amma.root.visible = true; return amma.at(0, 0, -.35, Math.PI).pose({ ...STAND, ...more }).face(...look); };

  return t => {
    home.reset(); home.pillow.position.y = .56; fx.forEach(f => f.reset()); clear(cast, things); home.phone.g.visible = home.chair.visible = false; home.lights(0); home.fan.set(t * 5); glowLamp.intensity = 0; red.forEach(m => { m.visible = t > 7.65; }); ui.glow = .45; ui.dark = .3; S.mood('DAY_BRIGHT', [0, 0, t < 2.85 ? 3 : -3]); phone.g.scale.setScalar(1.35); phone2.g.scale.setScalar(1.35);

    if (t < 2.85) {                                                // the man of iron
      const k = ramp(t, 0, 2.85), tapIt = pulse(t, 1.9, .3); hero.root.visible = true; hero.at(-.36, 0, 3, .3).pose({ ...STAND, rh: [mix(.02, .16, tapIt), 1.34 + .06 * tapIt, .46], re: [-1, -.3, 0], lh: [.42, .97, .3], le: [1, -.4, 0], chest: [-.07, 0, 0], head: [-.05, .1, .04 * Math.sin(t * 3)] }).face(mixFace('focused', 'smug', .5), [.5, 0]); hero.point('r', 1); put(big.g, [.37, 1.42, 3.1], [0, -.22, .02 * Math.sin(t * 3)], .86); big.show({ left: outBack(ramp(t, .2, .7)) }); S.cam([.1 - .1 * k, 1.3, 6.1 - .4 * k], [.03, 1.35, 3], 40, -.02); S.shake(decay(t, 2.02, .2) * .5, t); ui.speed(t, .35, [700, 760], '220,255,220');
    } else if (t < 5.8) {                                          // thirty-five minutes later
      const press = ease(t, 5.1, 5.22), k = ramp(t, 2.85, 5.8); inBed(home, hero, { rh: [mix(-.34, .1, ease(t, 4.7, 5.1)), mix(.72, .7, ease(t, 4.7, 5.1)), mix(.22, .68, ease(t, 4.7, 5.0)) - .04 * press], re: [-1, -.1, .5], lh: [.1, .64, .52], le: [1, -.1, .3], head: [.1, .15, 0] }, { rhR: [-1.3, 0, 1.3] }).face(mixFace('smug', 'relieved', .4), [.5, 0]); home.sheet(1.4, 0, 0, 0, 1); hero.point('r', ease(t, 4.6, 4.8)); hero.arms.l.end.fingers.forEach(f => { f.rotation.x = -.9; }); offHand(big.g, hero, 'l', [0, .04, -.215], [-Math.PI / 2 + .1, 0, .03]); big.g.scale.setScalar(.44); big.show({ over: 1, press }); S.cam([.22, 2.95 - .2 * k, -2.55], [.19, .85, -3.85], 38, 0); S.shake(decay(t, 2.9, .25) * .5 + decay(t, 5.18, .2) * .4, t);
    } else if (t < 9.8) {                                          // the last one, and the last last one
      const late = t >= 7.65, k = late ? ramp(t, 7.65, 9.8) : ramp(t, 5.8, 7.65), n = scroll(t, late ? 2.4 : 1.5); if (late) { S.mood('HORROR_DARK', [0, 0, -3], .7); glowLamp.position.set(0, 1.25, -3.7); glowLamp.intensity = 1.1 + .3 * Math.sin(t * 11); } inBed(home, hero, { rh: [-.06, .86 + .03 * Math.sin(t * 6), .52], lh: [.1, .75, .48], re: [-1, -.1, .4], le: [1, -.1, .4], head: [.12, 0, .03 * Math.sin(t * 2)] }, { rhR: [-1.3, 0, 1.3] }).face(late ? [1.45, .55, 0, .06, -.1, .7, .06, -.4] : mixFace('calm', 'relieved', .6), [.1 * Math.sin(t * 5), -.35]); home.sheet(1.4, 0, 0, 0, 1); hero.point('r', 1); hero.arms.l.end.fingers.forEach(f => { f.rotation.x = -.9; }); offHand(phone.g, hero, 'l', [0, .04, -.155], [-Math.PI / 2 + .25, 0, .03]); phone.g.scale.setScalar(1.5); phone.set('feed', 1, n); overBed(S, k, 0, .5); ui.dark = late ? .5 : .3; S.shake(late ? .04 : 0, t);
    } else if (t < 11.55) {                                        // two o'clock, and a shape
      const k = ramp(t, 9.8, 11.55); S.mood('HORROR_DARK', [0, 0, -1], 1.1); home.clock2.set(2, 0, .7); inDoor({ lh: [.3, .98, -.16], rh: [-.3, .98, -.16], le: [1, 0, -1], re: [-1, 0, -1], chest: [.05, 0, 0], head: [.06, 0, .03 * Math.sin(t * 3)] }, [mixFace('angry', 'focused', .2), [0, -.1]]); S.cam([.3, .95, -3.5 + .45 * k], [0, 1.5, -.3], 44, .06); S.shake(decay(t, 9.85, .5) * 1.3, t); ui.flash('#cfe0ff', .6 * decay(t, 9.85, .2)); ui.dark = .5; S.hemi.intensity += .35;
    } else if (t < 13.4) {                                         // a fair question
      const up = outBack(ramp(t, 11.6, 11.9)), think = ease(t, 12.2, 12.6); S.mood('HORROR_DARK', [0, 0, -3], 1.3); home.sheet(1, 0, 0, 0, 1); home.clock2.set(2, 0, .7); put(pillow, [0, .8, -3.62], [-.25, 0, .04]); hero.root.visible = true; hero.at(0, .55, -3.95, 0).pose({ hip: [0, .14, 0], hipR: [0, 0, 0], chest: [.1 - .1 * up, 0, 0], lh: [.2, .36, .36], le: [1, -.3, 0], rh: [mix(-.3, -.1, think), mix(.3, .9, think), .32], re: [-1, -.3, 0], lf: [.12, .02, .66], rf: [-.12, .02, .66], lk: [.2, 1, 0], rk: [-.2, 1, 0], head: [-.05, .1, .2 * think] }).face([1.1, .8, .25 * think, .08, -.15 + .5 * think, .7, 0, .1], [.15, .2]); hero.point('r', think); inHand(phone.g, hero, 'l', [0, -.06, .05], [-.7, Math.PI, 0]); phone.set('feed', .6, scroll(t, .6)); S.cam([.15, 1.55, -1.95 - .15 * ramp(t, 11.55, 13.4)], [0, 1.32, -3.95], 42, -.04); ui.dark = .4;
    } else {                                                       // it runs in the family
      const k = ramp(t, 13.4, 16), show = ease(t, 14.0, 14.35), n = scroll(t, 1.3), shrink = ease(t, 13.45, 13.7); S.mood('HORROR_DARK', [0, 0, -1], 1.1); S.hemi.intensity += .35; home.clock2.set(2, 1, .7); inDoor({ rh: [mix(-.24, -.16, show), mix(.95, 1.16, show), mix(-.16, .42, show)], re: [-1, 0, mix(-1, 0, show)], lh: [.3, .98, -.16], le: [1, 0, -1], chest: [.08 * shrink, 0, 0], head: [.1 + .14 * show, -.05, -.12 * show] }, [mixFace('panicked', 'relieved', clamp(show * .7 + .1)), [mix(.8, -.1, show), mix(0, -.45, show)]]); inHand(phone2.g, amma, 'r', [0, -.07, .05], [0, 0, 0]); phone2.set('feed', 1, n); glowLamp.position.set(mix(.1, .12, show), mix(1.15, 1.25, show), mix(-.05, -1.0, show)); glowLamp.intensity = 3.2 + .8 * Math.sin(t * 11); S.cam([.16 - .1 * k, 1.35, -3.3 + .35 * k], [0, 1.42, -.35], 42, -.02); ui.dark = .45; S.shake(decay(t, 13.45, .2) * .4, t);
    }
  };
}
