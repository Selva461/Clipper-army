// Queue 17: fifteen takes with a ring light, and the one where nobody was acting.
import * as THREE from 'three';
import { group, mesh, slab, rod, glow, tone, TAU } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, mixFace } from './people.js';
import { buildHome, smartphone, NEW_YEAR } from './set.js';
import { buildFx } from './fx.js';
import { clear, put, inHand, screen, words } from './props.js';
import { shades } from './toxic_detox.js';
import { LOTUS } from './green_tea.js';

export const HITS = [], CUTS = [3.15, 6.55, 9.85, 11.8, 12.95, 14.25];
// A ring light on three legs, with the phone that sees everything in the middle.
function ringLight(phone) { const dark = tone(0x1a1b20, .5), lit = glow(0xfff4dc, 2.2), hoop = mesh(new THREE.TorusGeometry(.27, .035, 16, 56), lit, [0, 1.5, 0]), g = group(rod(.016, 1.2, dark, [0, .66, 0], undefined, 12), hoop, mesh(new THREE.TorusGeometry(.29, .03, 12, 56), dark, [0, 1.5, .025])); for (let i = 0; i < 3; i++) { const a = i / 3 * TAU + .5; g.add(rod(.012, .42, dark, [Math.sin(a) * .15, .14, Math.cos(a) * .15], [Math.cos(a) * -.8, 0, Math.sin(a) * .8], 10)); } phone.position.set(0, 1.5, 0); phone.scale.setScalar(1.3); g.add(phone); return g; }
function viral() { const s = screen(360, 640), g = group(slab(.25, .44, .02, tone(0x14161c, .3, .4), [0, 0, 0], undefined, .02)), face = new THREE.Mesh(new THREE.PlaneGeometry(.226, .41), s.material); face.position.z = .0115; g.add(face); return { g, show(n) { s.draw((c, w, h) => { const q = c.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#ffb36b'); q.addColorStop(1, '#d63a6a'); c.fillStyle = q; c.fillRect(0, 0, w, h); words(c, 'LIVE', 30, 60, 54, '#fff'); c.fillStyle = '#7a4326'; c.beginPath(); c.arc(w / 2, 270, 92, 0, 7); c.fill(); c.fillStyle = '#17171b'; c.beginPath(); c.ellipse(w / 2, 300, 50, 15, 0, 0, 7); c.fill(); c.lineWidth = 9; c.strokeStyle = '#17171b'; for (const x of [-34, 34]) { c.beginPath(); c.arc(w / 2 + x, 180, 27, 0, 7); c.stroke(); } words(c, `${n.toFixed(1)}M`, w / 2, 470, 120, '#fff', 'center'); words(c, 'VIEWS', w / 2, 570, 64, '#ffe98a', 'center'); }); } }; }

export const JOKES = [[11.8, 14.25, 'float', 'the news fills the picture']];        // rules of physics.js that are broken on purpose, in scene time
export default function (S, ui) {
  const home = buildHome(NEW_YEAR), hero = person('hero'), appa = person('appa'), friend = person('friend'), fx = [buildFx(), buildFx()], lens = smartphone(), stand = ringLight(lens.g), news = viral(), cool = shades(), lamp = new THREE.PointLight(0xfff0d8, 0, 4, 1.2), cast = [hero, appa, friend], things = [stand, news.g];
  hero.head.g.add(cool); appa.head.worn.rotation.x = -.98; appa.head.worn.scale.setScalar(1.16); S.scene.add(home.g, lamp, ...things, ...cast.map(w => w.root), ...fx.map(f => f.g));
  const rec = (t, n) => { ui.sticker(t % 1 < .6 ? '● REC' : '○ REC', [250, 480], 64, '#ff3b3b', 0); ui.sticker(n, [850, 480], 64, '#ffffff', 0); };

  return t => {
    home.reset(); fx.forEach(f => f.reset()); clear(cast, things); stand.rotation.set(0, 0, 0); home.phone.g.visible = home.chair.visible = false; home.fan.set(t * 3); home.lights(1); lens.set('idle', 0); cool.visible = t < 3.15; lamp.intensity = 0; ui.glow = .5; ui.dark = .26; S.mood('HALL_TUBE_ON', [0, 0, 3]);

    if (t < 3.15) {                                                // the star, before the work
      const k = ramp(t, 0, 3.15), clap = pulse(t, 1.95, .25); hero.root.visible = true; hero.at(-.2, 0, 2.9, .25).pose({ ...STAND, rh: [mix(-.34, .1, ease(t, 1.7, 1.95)), mix(1.82, 1.5, ease(t, 1.7, 1.95)) - .1 * clap, .42], re: [-1, -.2, 0], lh: [.3, .98, .05], le: [1, 0, -.4], chest: [-.1, 0, 0], head: [-.12, .1, .05 * Math.sin(t * 4)] }).face(mixFace('smug', 'relieved', .5), [0, 0]); hero.point('r', 1); put(stand, [.52, 0, 3.3], [0, -2.6, 0]); S.cam([.15 - .1 * k, 1.35, 6.2 - .4 * k], [.08, 1.28, 3], 40, -.02); ui.speed(t, .3, [520, 760], '255,235,170'); S.shake(.5 * decay(t, 2.0, .2), t);
    } else if (t < 6.55) {                                         // take 1, as the phone sees it
      const die = ease(t, 4.45, 4.8), k = ramp(t, 3.15, 6.55), hi = 1 - die; lamp.position.set(0, 1.6, 4.4); lamp.intensity = 2.2; hero.root.visible = true; hero.at(0, 0, 3, 0).pose({ ...STAND, rh: [-.42, mix(1.1, 1.72, hi) + .02 * Math.sin(t * 14) * hi, .32], re: [-1, -.2, 0], lh: [mix(.1, .3, hi), mix(1.28, .95, hi), .4], head: [.05 * die, -.05 * die, .08 * Math.sin(t * 5) * hi - .1 * die] }).face(mixFace('relieved', 'horrified', die * .7), [-.1 * die, -.3 * die]); S.cam([0, 1.45, 5.5 - .2 * k], [0, 1.38, 3], 38, 0); rec(t, 'TAKE 1'); S.shake(.4 * decay(t, 4.5, .2), t);
    } else if (t < 9.85) {                                         // take 8: only the nose
      const die = ease(t, 7.95, 8.25), near = ease(t, 6.55, 7.3); lamp.position.set(0, 1.6, 4.3); lamp.intensity = 1.0; hero.root.visible = true; hero.at(0, 0, 3, 0).pose({ ...STAND, chest: [.18, 0, 0], head: [-.12 + .06 * die, .05 * Math.sin(t * 3), .05 * Math.sin(t * 2)], rh: [-.25, 1.3, .55], lh: [.25, 1.3, .55], re: [-1, -.2, 0], le: [1, -.2, 0] }).face(mixFace('panicked', 'focused', die), [0, 0]); S.cam([0, 1.5, 4.25 - .64 * near], [0, 1.5, 3], 82, .03 * Math.sin(t * 2)); rec(t, 'TAKE 8'); S.shake(.3 * decay(t, 8, .2), t);
    } else if (t < 11.8) {                                         // take 15: nobody
      const k = ramp(t, 9.85, 11.8), off = ease(t, 10.0, 10.5); put(stand, [.46, 0, 3.15], [0, -2.75, 0]); lamp.position.set(.4, 1.5, 3.0); lamp.intensity = 1.2; hero.root.visible = true; hero.at(-.28, .17, 2.7, .1).pose({ ...LOTUS, chest: [.25 * off, 0, .05 * off], rh: [-.12, .42, .42], lh: [.14, .42, .42], re: [-1, -.3, 0], le: [1, -.3, 0], head: [.28 * off, 0, .15 * off] }).face(mixFace('calm', 'horrified', .35), [0, -.6]); S.cam([.1, 1.25 - .1 * k, 6.0 - .3 * k], [.06, 1.0, 2.9], 40, .03); ui.dark = .4; ui.sticker(t % 1 < .6 ? '● REC' : '○ REC', [230, 420], 60, '#ff3b3b', 0);
    } else if (t < 14.25) {                                        // the news
      const near = t >= 12.95, come = outBack(ramp(t, 11.8, 12.12)), show = ease(t, 12.2, 12.45), k = ramp(t, 11.8, 14.25); friend.root.visible = hero.root.visible = true; friend.at(mix(1.3, .38, come), 0, 2.75, -.25).pose({ ...STAND, rh: [-.12, mix(1.1, 1.3, show), .46], re: [-1, -.4, 0], lh: [.4, 1.7 + .05 * Math.sin(t * 15), .15], le: [1, 0, -.2], chest: [.06, 0, -.05] }).face(mixFace('panicked', 'relieved', .55), [-.4, 0]); put(news.g, [mix(1.0, .1, come), mix(1.26, 1.46, show), 3.3], [0, -.08, .03 * Math.sin(t * 15)]);          // held from behind, so that no finger covers the number
      news.g.scale.setScalar(1.15); news.show(.4 + .8 * ramp(t, 12.2, 13.8)); hero.at(-.42, 0, 2.85, .35).pose({ ...STAND, chest: [.05, .1, 0], head: [.06, .25 * show, -.06], lh: [.2, 1.1, .35], rh: [-.26, 1.0, .2] }).face(mixFace('calm', 'panicked', show), [.7, -.35]); const at = news.g.position; if (near) { at.z += .2; S.cam([at.x - .02, at.y + .02, at.z + .9 - .12 * ramp(t, 12.95, 14.25)], [at.x, at.y - .02, at.z], 42, .05); } else S.cam([.05, 1.45, 5.4 - .35 * k], [0, 1.4, 2.8], 41, -.03); S.shake(.8 * decay(t, 11.85, .3) + .4 * decay(t, 12.9, .2), t); ui.flash('#fff', .4 * decay(t, 11.82, .12));
    } else {                                                       // the one who was not acting
      const k = ramp(t, 14.25, 18), pat = Math.sin(t * 9) * .5 + .5, seek = .5 * Math.sin(t * 2.6); lamp.position.set(0, 1.7, 4.3); lamp.intensity = 2.0; appa.root.visible = true; appa.at(0, 0, 3.05, 0).pose({ ...STAND, chest: [.16, 0, 0], rh: [-.2, 1.1 + .05 * pat, .42], re: [-1, -.2, 0], lh: [.24, .95 - .05 * pat, .4], le: [1, -.2, 0], head: [.05, .12 * seek, .06 * seek] }).face(mixFace('deadpan', 'focused', .3), [seek, -.1]); S.cam([0, 1.55, 5.15 - .35 * k], [0, 1.52, 3], 38, .015 * wob(t, 2)); rec(t, `${(1.2 + .3 * k).toFixed(1)}M`); for (let i = 0; i < 6; i++) { const u = (t * .7 + i * .37) % 1; ui.sticker('♥', [970 + 35 * Math.sin(u * 7 + i), 1500 - 800 * u], 70 + 12 * (i % 3), i % 2 ? '#ff3b6a' : '#ffd23f', 0); }
    }
  };
}
