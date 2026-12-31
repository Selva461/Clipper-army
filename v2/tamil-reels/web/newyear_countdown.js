// New Year 1: Bala counts down, Appa counts the units.
import * as THREE from 'three';
import { V, group, slab } from './kit.js';
import { mix, ramp, ease, outBack, pop, pulse, decay, wob } from './moves.js';
import { buildHome } from './set.js';
import { person, STAND, blend, mixFace } from './people.js';
import { buildFx } from './fx.js';
import { fireworks } from './night.js';

export const HITS = [], CUTS = [3.0, 5.0, 5.8, 6.35, 7.5, 10.45, 13.5, 17.95];
const COUNT = [.1, 1.1, 2.1, 3.1, 4.1], BURSTS = [10.3, 11.6, 13.0, 14.4, 15.9, 17.3], DARK = 5.95, LEVER = V(.98, 1.5, .2);
const CHEER = { hip: [0, .84, 0], chest: [-.1, 0, 0], head: [-.12, 0, 0], lh: [.5, 1.75, .1], rh: [-.5, 1.75, .1], lf: [.18, .06, .05], rf: [-.18, .02, -.05], le: [1, .2, 0], re: [-1, .2, 0] }, COIL = { hip: [0, .62, -.05], chest: [.28, 0, 0], head: [-.22, 0, 0], lh: [.42, .95, .25], rh: [-.42, .95, .25], lf: [.16, 0, .06], rf: [-.16, 0, -.04] };

function bill() {                                                  // last year's, still unpaid
  const c = Object.assign(document.createElement('canvas'), { width: 256, height: 340 }), g = c.getContext('2d'); g.fillStyle = '#fffdf3'; g.fillRect(0, 0, 256, 340); g.fillStyle = '#1b3a8a'; g.fillRect(0, 0, 256, 64); g.fillStyle = '#fff'; g.font = '800 42px Anek'; g.textAlign = 'center'; g.fillText('EB BILL', 128, 48); g.fillStyle = '#c4161c'; g.font = '800 76px Anek'; g.fillText('₹4,820', 128, 170); g.save(); g.translate(128, 260); g.rotate(-.16); g.strokeStyle = '#c4161c'; g.lineWidth = 7; g.strokeRect(-104, -38, 208, 70); g.font = '800 46px Anek'; g.fillText('UNPAID', 0, 14); g.restore();
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; const m = new THREE.Mesh(new THREE.PlaneGeometry(.3, .4), new THREE.MeshStandardMaterial({ map, emissiveMap: map, emissive: 0xffffff, emissiveIntensity: .55, roughness: .8, side: THREE.DoubleSide })); return group(m);
}

export default function (S, ui) {
  const home = buildHome(), hero = person('hero'), appa = person('appa'), fx = buildFx(), sky = fireworks(BURSTS), paper = bill(); sky.win.position.set(-2.58, 1.72, 1.2); sky.win.rotation.y = Math.PI / 2; S.scene.add(home.g, hero.root, appa.root, fx.g, sky.win, paper);
  const beat = t => { const last = COUNT.filter(c => c <= t).at(-1) ?? -1, next = COUNT.find(c => c > t) ?? 5.05, up = pulse(t, last, .62), wind = ease(t, next - .24, next); return { last, up, coil: Math.max(wind, decay(t, last + .62, .25)) }; };
  const jump = (t, q) => { hero.pose(blend(blend(STAND, COIL, q.coil), CHEER, Math.min(1, q.up * 1.5))).squash(1 + .1 * q.up - .12 * q.coil); hero.root.position.y = .34 * q.up; hero.flap.rotation.x = -.5 * q.up; };
  const dark = (t, about, base = .55) => { S.mood('BLACKOUT', about, base); ui.dark = .5; ui.glow = .5; home.lights(0); };
  const blasts = (t, at) => { const { k, color } = sky.light(t); S.key.color.copy(color); S.key.intensity = 5 + 34 * k; S.key.position.set(-4.4, 2.5, 1.2); S.key.target.position.set(...at); S.key.angle = .9; S.hemi.color.copy(color); S.hemi.intensity = .5 + 1.1 * k; return k; };
  const watch = t => {                                             // side by side at the window, in the free light
    const arm = ease(t, 15.0, 15.6), turn = -Math.PI / 2; hero.at(-1.55, 0, 1.54, turn - .1); appa.at(-1.5, 0, .86, turn + .1);
    appa.pose({ rh: V(-1.52, 1.0, .62).lerp(V(-1.58, 1.0, .55), 0), lh: V(-1.62, .8, 1.16).lerp(V(-1.5, 1.42, 1.48), arm), le: [.4, .5, -1], head: [-.05, .12 * arm + .4 * ease(t, 16.95, 17.2), 0] }); return arm;
  };

  return t => {
    home.reset(); fx.reset(); home.phone.g.visible = false; paper.visible = false; home.clock.set(11, 59.9 + ramp(t, 0, 5) * .1); home.shadow.set(0); hero.squash(1); hero.root.rotation.set(0, 0, 0); appa.squash(1); appa.head.specs('#fff', 0); hero.root.visible = appa.root.visible = true; hero.point('r', 0); appa.point('r', 0); sky.draw(t); ui.glow = .4; ui.dark = .3; home.board.set(true, 5);
    home.fan.set(t < DARK ? -t * 17 : -DARK * 17 - 17 * (1 - Math.exp(-(t - DARK) * 1.2)) / 1.2, { blur: t < DARK ? 1 : Math.max(0, 1 - (t - DARK) / 1.5) });
    for (const w of hero.whites ??= whites(hero)) w.emissiveIntensity = t > DARK && t < 10.3 ? .4 : .12;
    const q = beat(t), number = COUNT.indexOf(q.last);

    if (t < 3.0) {                                                 // five, four, three
      S.mood('DAY_BRIGHT', [0, 0, 3.4]); appa.root.visible = false; hero.at(0, 0, 3.4, .1 * Math.sin(t * 3)); jump(t, q); hero.face(mixFace('smug', 'panicked', .35 + .3 * q.up), [0, .2]); const k = ramp(t, 0, 3);
      S.cam([.35 - .5 * k, 1.2, 7.7 - .6 * k], [0, 1.78, 3.4], 40, .05 * Math.sin(number * 2.4)); S.shake(decay(t, q.last + .6, .2) * .25, t); ui.speed(t, .35 * q.up, [540, 900]);
    } else if (t < 5.0) {                                          // behind him somebody else is counting
      S.mood('HALL_TUBE_ON', [.6, 0, .8]); const k = ramp(t, 3, 5), grip = ease(t, 4.3, 4.7); hero.at(-.35, 0, 2.7, .15); jump(t, q); hero.face('smug');
      appa.at(.62, 0, .72, -.12).pose({ lh: V(1.05, 1.02, .75).lerp(LEVER, grip), le: [1, -.3, .2], rh: [-.33, .74, .06], chest: [.03, .1 * grip, 0], head: [.04 - .3 * pulse(t, 3.45, .7), -.18 * (1 - grip), 0] }).face('deadpan', [mix(-.7, .1, grip), mix(.9 * pulse(t, 3.45, .7), 0, grip)]); appa.head.specs('#ffffff', .75 * pulse(t, 4.2, .45));
      S.cam([.85, 1.35, mix(3.9, 3.0, k)], [.5, 1.45, .7], 38, -.03);
    } else if (t < 5.8) {                                          // happy new...
      S.mood('DAY_BRIGHT', [0, 0, 3.4]); appa.root.visible = false; const k = ramp(t, 5.0, 5.8), up = outBack(ramp(t, 5.02, 5.3)); hero.at(0, .5 * Math.sin(k * 2.2), 3.4, 0).pose(blend(COIL, CHEER, Math.min(1.05, up))).face('panicked', [0, .4]); hero.flap.rotation.x = -.8;
      S.cam([0, .75, 6.1 - .8 * k], [0, 1.6, 3.4], 44, .05); ui.speed(t, .8, [540, 850]);
    } else if (t < 6.35) {                                         // ...click
      const pull = ease(t, 5.84, DARK); if (t < DARK) S.mood('HALL_TUBE_ON', [.7, 0, .8]); else dark(t, [.7, 0, 1], 2.6); hero.root.visible = false; home.lever.rotation.x = 1.5 * pull; const hand = V(.98, mix(1.5, 1.38, pull), mix(.22, .34, pull)); appa.at(.42, 0, .72, .2).pose({ lh: hand, le: [1, -.3, .2], chest: [.1 * pull, .1, 0] }).face('deadpan', [.6, -.1]);
      S.cam([1.35, 1.52, 1.7], [.84, 1.46, .2], 40, -.04); S.shake(decay(t, DARK, .3) * .8, t); ui.flash('#fff', decay(t, DARK, .12) * .7);
    } else if (t < 7.5) {                                          // still holding the pose
      dark(t, [0, 0, 3.4], .8); home.lever.rotation.x = 1.5; appa.root.visible = false; const sag = ease(t, 6.55, 7.3); hero.at(0, 0, 3.4, 0).pose(blend(CHEER, { ...STAND, lh: [.36, 1.12, .3], rh: [-.36, 1.12, .3], head: [.05, .25 * Math.sin(t * 5), 0] }, sag)).face(mixFace('panicked', 'horrified', sag), [Math.sin(t * 7) * .8, 0]);
      S.cam([0, 1.4, 5.6 - .3 * ramp(t, 6.35, 7.5)], [0, 1.45, 3.4], 40); fx.sweat([0, 1.6, 3.4], t, 1);
    } else if (t < 10.45) {                                        // a torch under a moustache
      dark(t, [0, 0, 3], .5); home.lever.rotation.x = 1.5; const on = pop(t, 7.56, .1), show = outBack(ramp(t, 8.6, 8.9)), x = -.34; appa.at(x, 0, 2.95, .18).pose({ rh: [-.16, 1.12, .42], re: [-1, -.5, 0], lh: V(-.02, .8, 3.2).lerp(V(.05, 1.2, 3.42), show), le: [.8, -.6, 0], head: [.06 * wob(t * .3, 1), .15 * pulse(t, 9.3, .8), 0] }).face(mixFace('deadpan', 'angry', .45 * on), [.55 - .5 * show, 0]);
      hero.at(.5, 0, 2.9, -.4).pose({ hip: [0, .74, 0], chest: [-.1, 0, .12], head: [-.1, -.5, .1], lh: [.36, 1.1, .3], rh: [-.3, 1.15, .32] }).face(t > 9.4 ? mixFace('horrified', 'deadpan', .3) : 'horrified', [-.8, show > .5 ? -.5 : .1]);
      home.phone.g.visible = true; home.phone.set('torch', on); home.phone.g.position.set(-.42, 1.18, 3.42); home.phone.g.rotation.set(-1.2, 0, 0); S.beam([-.36, .95, 3.75], [x + .2, 1.7, 2.95], 13 * on, .95); S.key.color.set(0xfff0d0); paper.visible = show > .02; paper.position.set(.1, 1.31, 3.5); paper.rotation.set(-.12, -.1, .05 + wob(t, 2) * .02); paper.scale.setScalar(Math.max(.01, show));
      S.cam([.05, 1.42, 6.5 - .45 * ramp(t, 7.5, 10.4)], [.02, 1.42, 3.1], 38, .03); if (t > 10.3) { ui.flash('#ff8aa0', .5 * decay(t, 10.3, .3)); S.shake(decay(t, 10.3, .4) * .5, t); }
    } else if (t < 13.5) {                                         // free light
      dark(t, [-1.5, 0, 1.6], .4); home.lever.rotation.x = 1.5; const k = blasts(t, [-1.2, 1.1, 1.5]), turn = ease(t, 10.5, 10.95), show = outBack(ramp(t, 11.0, 11.3)); home.sofa.visible = false; hero.at(-1.2, 0, 1.98, mix(-.4, -1.75, turn)).pose({ head: [-.12, 0, .05], chest: [.08, 0, 0], lh: [.33, .8, .2], rh: [-.33, .8, .2] }).face('relieved', [0, .3]);
      appa.at(-1.2, 0, .5, mix(.3, -.5, turn)).pose({ rh: V(-1.5, .8, .6).lerp(V(-1.75, 1.5, 1.02), show), re: [-.6, -.8, 0], lh: [.33, .76, .06], head: [-.04, .55 * pulse(t, 11.4, 1.5), 0] }).point('r', show).face(mixFace('deadpan', 'smug', turn), [-.5 + .9 * pulse(t, 11.4, 1.5), .2]);
      if (t < 10.85) { home.phone.g.visible = true; home.phone.set('torch', 1); home.phone.g.position.set(-.8, .8, 1.3); } S.cam([mix(2.2, 1.7, ramp(t, 10.45, 13.5)), 1.45, 1.5], [-1.5, 1.45, 1.22], 53, 0); S.shake(k * .05, t);
    } else {                                                       // the only time he ever looks proud
      dark(t, [-1.5, 0, 1.2], .4); home.lever.rotation.x = 1.5; sky.win.visible = false; const no = t >= 17.95, k = blasts(t, [-1.5, 1.3, 1.2]), arm = watch(t), ask = ease(t, 16.85, 17.1), fall = no ? ease(t, 18.3, 18.7) : 0;
      hero.pose({ lh: [.31, .78, .1], rh: [-.31, .78, .1], head: [mix(-.04, .16, fall), (t < 15 ? -.35 * pulse(t, 13.6, 1.5) : -.42 * ask) * -1 * -1, .1 * arm * (1 - ask)] }).face(fall ? mixFace('relieved', 'deadpan', fall) : mixFace('relieved', 'smug', .4), [-.6 * ask, .1]);
      appa.face(no ? 'deadpan' : mixFace('deadpan', 'relieved', .35 + .35 * arm), [.5 * ask, 0]); const c = ramp(t, 13.5, 17.95); if (no) { S.cam([-4.35, 1.5, 1.05 + .1 * ramp(t, 17.95, 20)], [-1.5, 1.42, 1.15], 40, -.03); if (k < .05) ui.dark = .7; } else S.cam([mix(-5.0, -4.7, c), 1.42, 1.25], [-1.5, 1.35, 1.22], 40);
    }
    if (number >= 0 && t < 5.0) { const a = t - q.last, big = outBack(a / .16) * (1 + .1 * a); ui.sticker(String(5 - number), t < 3 ? [850, 1130] : [220, 560], (t < 3 ? 300 : 230) * big, number > 2 ? '#ff3b30' : '#ffe500', .12 * Math.sin(number * 3)); }
  };
}
const whites = who => { const out = new Set(); who.head.g.traverse(o => { if (o.material?.emissiveIntensity && o.material.color.getHex() === 0xffffff && o.material.roughness === .25) out.add(o.material); }); return [...out]; };
