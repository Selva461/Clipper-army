// "Build a motor at home": one function per scene of films/build_motor_*.json. The axle runs along x here, as the torch cell lies.
import * as THREE from 'three';
import { MAT, WOOD, PALE, tone, group, mesh, slab, rod, ring, ball, pipe, wire, table, Flow, V, TAU, clamp, smooth, mix, back, rng } from './kit.js';
import { room } from './motor.js';

const WARM = ['#e9b25a', '#7a3a1c'], MINT = ['#4aa58f', '#0f3530'], NAVY = ['#35588c', '#0b1730'];
const between = (t, a, b, f = .3) => smooth((t - a) / f) * smooth((b - t) / f);
const AXLE = 2.75, HALF = 1.72, COIL = .74;

function cell(L = 3.2, r = .75) { const lie = [0, 0, Math.PI / 2]; return group(rod(r, L * .69, tone(0x1c3f8f, .35, .3), [-L * .145, 0, 0], lie, 64), rod(r + .004, L * .26, tone(0xffc629, .35, .3), [L * .33, 0, 0], lie, 64), rod(r * .97, L, MAT.steel, [0, 0, 0], lie, 64), rod(.2, .12, MAT.steel, [L / 2 + .05, 0, 0], lie)); }
function pin(h = AXLE - .75) { const legs = [-1, 1].map(s => rod(.045, h, MAT.steel, [0, -h / 2 - .12, s * .15], [s * .01, 0, 0])); return group(ring(.15, .045, MAT.steel, [0, 0, 0], [0, Math.PI / 2, 0]), ...legs, slab(.16, .34, .46, MAT.steel, [0, -h - .05, 0])); }
function hoop(turns = 9, r = COIL, thick = .034) { const pts = [], r0 = rng(4); for (let i = 0; i <= turns * 16; i++) { const a = i / 16 * TAU, k = 1 + (r0() - .5) * .014; pts.push([Math.cos(a) * r * k, Math.sin(a) * r * k, Math.sin(i * .37) * .075 + (i / (turns * 16) - .5) * .1]); } return wire(pts, thick, MAT.enamel); }
// one end of the wire: enamel all round, or with its top half (or all of it) scraped down to copper
function tail(sign, bare = 'half', r = .055, len = 1.35) { const g = group(), at = [sign * (COIL + len / 2 - .03), 0, 0], lie = [0, 0, Math.PI / 2], top = bare ? MAT.copper : MAT.enamel, low = bare === 'all' ? MAT.copper : MAT.enamel; g.add(pipe(.002, r, len, top, at, lie, -Math.PI / 2, Math.PI), pipe(.002, r, len, low, at, lie, Math.PI / 2, Math.PI)); for (let i = 0; i < 3; i++) g.add(ring(.075, .032, MAT.enamel, [sign * (COIL - .04 + i * .055), 0, 0], [0, Math.PI / 2, 0])); return g; }

// The finished motor. `parts` are kept apart so that a scene can fly them in one by one.
export function motor(bare = 'half') {
  const g = group(), c = cell(), magnet = group(rod(.5, .16, MAT.north, [0, .24, 0], undefined, 56), rod(.5, .16, MAT.south, [0, .08, 0], undefined, 56)), left = pin(), right = pin(), turn = group(hoop(), tail(-1, bare), tail(1, bare)), tape = [-1, 1].map(s => slab(.06, .62, 1.1, tone(0xf6e7b0, .6), [s * 1.8, .72, 0], undefined, .02)), rest = [-1, 1].map(s => slab(1, .3, .34, PALE, [0, .12, s * .74]));
  c.position.y = .78; magnet.position.y = 1.52; left.position.set(-HALF, AXLE + .1, 0); right.position.set(HALF, AXLE + .1, 0); turn.position.y = AXLE; g.add(c, magnet, left, right, turn, ...tape, ...rest);
  const flow = new Flow(new THREE.EllipseCurve(0, 0, COIL, COIL, 0, TAU).getSpacedPoints ? new THREE.CatmullRomCurve3([...Array(24)].map((_, i) => V(Math.cos(i / 24 * TAU) * COIL, Math.sin(i / 24 * TAU) * COIL, 0)), true) : null, 12, .085); turn.add(flow.g); flow.set(0, 0);
  return { group: g, cell: c, magnet, left, right, turn, tape, rest, flow };
}
export const live = a => Math.cos(a) < 0;                        // the scraped top half has turned down on to the pin: current flows
export function spinAngle(t, w = 9) { return w * t - .3 * Math.sin(w * t); }      // quicker while the magnet pushes, slower while it coasts

function stage(S, colors, top = PALE) { const g = group(table(top)); return { g, set(k = 1) { S.backdrop(...colors); S.light([5, 11, 7], [0, 1, 0], 1.1 * k); } }; }

export const SCENES = {
  hook(S) {
    const { g, set } = stage(S, WARM), m = motor(); g.add(m.group);
    return { group: g, update({ t, dur }) { set(); const a = spinAngle(t); m.turn.rotation.x = a; m.flow.set(t * .8, live(a) ? 1 : 0); const k = smooth(t / dur), q = mix(-.75, .5, k); S.look([Math.sin(q) * 11, mix(3.6, 5, k), Math.cos(q) * 11], [0, 1.75, 0], 36); } };
  },
  parts(S) {
    const { g, set } = stage(S, MINT), c = cell(), reel = group(rod(.34, .8, PALE), rod(.8, .08, PALE, [0, .42, 0]), rod(.8, .08, PALE, [0, -.42, 0])), pins = group(pin(1.7), pin(1.7)), mag = group(rod(.62, .2, MAT.north, [0, .3, 0], undefined, 56), rod(.62, .2, MAT.south, [0, .1, 0], undefined, 56)); for (let i = 0; i < 12; i++) reel.add(ring(.62, .034, MAT.enamel, [0, -.34 + i * .062, 0], [Math.PI / 2, 0, 0])); reel.scale.setScalar(1.25);
    pins.children.forEach((p, i) => { p.rotation.set(0, .2 + i * .15, Math.PI / 2); p.position.set(-.8, .1, i * .7); }); const spots = [[c, -1.25, .78, -2.5], [reel, 1.35, .6, -1.1], [pins, -1.1, 0, .4], [mag, 1.2, 0, 1.9]]; for (const [o] of spots) g.add(o);
    return { group: g, update({ t, dur }) { set(); spots.forEach(([o, x, y, z], i) => { const k = back((t - i * dur * .2) / .45); o.visible = t > i * dur * .2 - .01; o.position.set(x, y + (1 - k) * 3, z); }); c.rotation.y = .25; S.look([.2, mix(9.6, 8.8, t / dur), 7.4], [0, .1, -.2], 40); },
      words(ui, { t, dur }, cam) { const on = i => between(t, i * dur * .2 + .25, dur + 1); ui.tag(V(-1.25, 1.5, -2.5), cam, 'Torch battery', on(0), { dy: -120 }); ui.tag(V(1.35, 1, -1.1), cam, 'Enamel கம்பி', on(1), { dy: -190, dx: 60, color: '#ff6a4d' }); ui.tag(V(-1.5, .15, .7), cam, 'Safety pin × 2', on(2), { dy: -170, dx: -60, color: '#c3ccd6' }); ui.tag(V(1.2, .4, 1.9), cam, 'Magnet', on(3), { dy: -150, dx: 90, color: '#5aa2ff' }); } };
  },
  wind(S) {
    const { g, set } = stage(S, MINT), pen = group(rod(.6, 3.4, tone(0x2b8f6a, .35), [0, 0, 0], [Math.PI / 2, 0, 0], 56), rod(.63, 1.1, MAT.black, [0, 0, -2.1], [Math.PI / 2, 0, 0], 56), rod(.2, .4, MAT.dark, [0, 0, 1.85], [Math.PI / 2, 0, 0])), pts = [], turns = 12; pen.position.y = 1.7; for (let i = 0; i <= turns * 14; i++) { const a = i / 14 * TAU; pts.push([Math.cos(a) * .655, Math.sin(a) * .655, .35 - i / (turns * 14) * .95]); } const w = wire(pts, .042, MAT.enamel), lead = rod(.042, 1, MAT.enamel); pen.add(w, lead); g.add(pen, slab(1.4, .7, .3, WOOD, [0, .72, 1.5]), slab(1.4, .7, .3, WOOD, [0, .72, -1.5])); const all = w.geometry.index.count, done = group(hoop(12, 1.05, .045), tail(-1, null, .05, 2), tail(1, null, .05, 2)), REACH = 1.05 - COIL;  g.add(done);
    return { group: g, update({ t, dur, line, since }) { set(); const k = smooth(t / (line(1) - .2)), n = Math.floor(k * turns * 14), p = w.curve.getPoint(Math.max(.001, n / (turns * 14))), show = t > line(1) - .1; pen.visible = !show; g.children[2].visible = g.children[3].visible = !show; done.visible = show;
        w.geometry.setDrawRange(0, Math.floor(all * n / (turns * 14) / 60) * 60); const a = n / 14 * TAU, dir = V(-Math.sin(a), Math.cos(a), 0); lead.scale.y = 3; lead.position.copy(p).addScaledVector(dir, 1.5); lead.quaternion.setFromUnitVectors(V(0, 1, 0), dir);
        const s = Math.max(0, since(1)), pull = back((s - .3) / .6); done.position.y = 2; done.rotation.y = .35 * Math.sin(s * .9); for (const [i, side] of [[1, -1], [2, 1]]) { const k = Math.max(.01, pull); done.children[i].scale.x = k; done.children[i].position.x = side * (REACH + COIL * (1 - k)); } if (show) S.look([0, 2.8, 11.5], [0, 1.9, 0], 38); else S.look([mix(3.6, 2.8, k), 3.8, 6.4], [0, 1.6, 0], 36); },
      words(ui, { t, line }) { const k = smooth(t / (line(1) - .2)), n = Math.min(12, Math.floor(k * 12.01)); if (t < line(1) - .1) ui.big(String(n), 400, 210, 1, '#ffc629'); } };
  },
  scrape(S) {
    const { g, set } = stage(S, WARM, WOOD), L = 5.6, r = .62, lie = [0, 0, Math.PI / 2], half = (m, a) => pipe(.002, r, 1, m, [0, 0, 0], lie, a, Math.PI), low = half(MAT.enamel, Math.PI / 2), bare = half(MAT.copper, -Math.PI / 2), left = half(MAT.enamel, -Math.PI / 2), end = group(low, bare, left), paper = group(slab(1.1, .3, 1.5, PALE, [0, .2, 0]), slab(1.12, .05, 1.52, tone(0x8d4a2c, 1), [0, .02, 0])), r0 = rng(8), dust = [...Array(60)].map(() => { const d = slab(.05, .02, .04, MAT.enamel, undefined, undefined, .004); d.userData = { a: r0(), x: r0() - .5, z: r0() - .5 }; g.add(d); return d; }); end.position.y = 1.5; paper.position.y = 2.14; g.add(end, paper, slab(.5, .9, 1.6, PALE, [-2.6, .44, 0]), slab(.5, .9, 1.6, PALE, [2.6, .44, 0])); low.scale.y = L;
    return { group: g, update({ t, dur, line, since }) { set(); const s = since(1), k = smooth(s / (line(2) - line(1) - .25)), x = -L / 2 + L * k, busy = s > 0 && k < 1; bare.scale.y = Math.max(.001, L * k); bare.position.x = (-L / 2 + x) / 2; left.scale.y = Math.max(.001, L * (1 - k)); left.position.x = (L / 2 + x) / 2; paper.position.x = clamp(x + (busy ? .35 * Math.sin(s * 16) : 0), -2.6, 2.6); paper.position.y = 2.14 + 2.2 * smooth((since(2) + .1) / .5) + 1.4 * (1 - smooth((t - .2) / .5)); dust.forEach(d => { const u = (s * 1.4 + d.userData.a) % 1; d.visible = busy; d.position.set(x + d.userData.x + d.userData.x * u, 2.1 - 2 * u * u, Math.sign(d.userData.z) * (.45 + Math.abs(d.userData.z) * u * 1.6)); d.rotation.set(u * 9, u * 5, 0); });
        const q = smooth((since(2)) / .8); S.look([mix(4, 5.4, q), mix(6, 2.3, q), mix(9.4, 8.6, q)], [0, 1.4, 0], 38); },
      words(ui, { t, dur, line }, cam) { ui.big('ரகசியம்!', 380, 150, between(t, -.3, line(1)), '#ffc629'); ui.tag(V(-1.2, 2.05, .2), cam, 'மேல் பாதி: Copper', between(t, line(1) + 1.4, dur + 1), { dx: -40, dy: -330 }); ui.tag(V(.9, 1.15, .52), cam, 'கீழ் பாதி: Enamel', between(t, line(2), dur + 1), { dx: 130, dy: 210, color: '#ff6a4d' }); } };
  },
  wrong(S) {
    const { g, set } = stage(S, ['#8c4a45', '#2a1010']), m = motor('all'); g.add(m.group);
    return { group: g, update({ t, dur }) { set(.9); m.turn.rotation.x = Math.PI / 2 + 1.15 * Math.cos(t * 5.2) * Math.exp(-t * .16); m.flow.set(t * .7, 1); S.look([mix(6.2, 4.4, t / dur), 4.6, mix(8.6, 8.4, t / dur)], [0, 1.9, 0], 36); }, words(ui, { t, dur }) { ui.big('சுத்தாது!', 360, 160, back((t - dur * .5) / .3) * (t > dur * .5 ? 1 : 0), '#ff6a4d'); } };
  },
  assemble(S) {
    const { g, set } = stage(S, NAVY), m = motor(); g.add(m.group);
    return { group: g, update({ t, dur, line, since }) { set(1.1); const a = back((t - .15) / .5), b = back((t - .75) / .5), c = back((since(1) - .05) / .45), d = back((since(1) - .95) / .55); m.left.position.x = -HALF - (1 - a) * 4; m.right.position.x = HALF + (1 - b) * 4; m.tape[0].visible = t > .75; m.tape[1].visible = t > 1.35; m.magnet.position.y = 1.52 + (1 - c) * 4; m.magnet.visible = since(1) > .02; m.turn.position.y = AXLE + (1 - d) * 3; m.turn.visible = since(1) > .9; m.turn.rotation.x = .5; S.look([mix(-5, 4, smooth(t / dur)), 4.8, 9.6], [0, 1.8, 0], 38); },
      words(ui, { t, dur, line }, cam) { ui.tag(V(HALF, AXLE - .3, 0), cam, 'Safety pin', between(t, 1.1, line(1)), { dx: 60, dy: -330, color: '#c3ccd6' }); ui.tag(V(0, 1.7, .5), cam, 'Magnet', between(t, line(1) + .3, dur + 1), { dx: -290, dy: -520, color: '#5aa2ff' }); } };
  },
  spin(S) {
    const { g, set } = stage(S, WARM), m = motor(), pencil = group(rod(.09, 2.6, MAT.yellow, [0, 1.6, 0], undefined, 6), mesh(new THREE.ConeGeometry(.09, .3, 6), PALE, [0, .15, 0], [Math.PI, 0, 0]), ball(.03, MAT.black, [0, .02, 0])); g.add(m.group, pencil);
    return { group: g, update({ t, dur }) { set(1.15); const hit = .75, s = Math.max(0, t - hit), a = s < 1 ? spinAngle(s * s / 2) : spinAngle(s - .5); m.turn.rotation.x = a; m.flow.set(t * .8, s > 0 && live(a) ? 1 : 0); const near = smooth(t / hit) * (1 - smooth((t - hit) / .35)); pencil.position.set(mix(2.4, .15, near), AXLE + mix(2, .62, near), mix(2.2, .16, near)); pencil.rotation.set(.5, 0, -.5); pencil.visible = t < hit + .4; const q = .5 + t * .18; S.look([Math.sin(q) * mix(9.4, 8, t / dur), 4.2, Math.cos(q) * mix(9.4, 8, t / dur)], [0, 2.1, 0], 36); } };
  },
  why(S) {
    const { g, set } = stage(S, NAVY), m = motor(); g.add(m.group); const big = group(pipe(.002, .5, .5, MAT.copper, [0, 0, 0], [0, 0, Math.PI / 2], -Math.PI / 2, Math.PI), pipe(.002, .5, .5, MAT.enamel, [0, 0, 0], [0, 0, Math.PI / 2], Math.PI / 2, Math.PI)); 
    const close = group(big, ring(.63, .11, MAT.steel, [0, -.13, 0], [0, Math.PI / 2, 0]), rod(.1, 3, MAT.steel, [0, -2.2, .42]), rod(.1, 3, MAT.steel, [0, -2.2, -.42])); close.position.set(2.9, 3.1, 1.2); close.rotation.y = -.75; g.add(close); const lamp = new THREE.PointLight(0xffc629, 0, 5); lamp.position.set(3.6, 3, 2.4); g.add(lamp);
    const angle = (t, cut, line) => { const w = 1.5; return t < cut ? Math.PI / 2 + Math.PI * clamp(t / cut) * .98 : Math.PI * 1.5 + Math.PI * clamp((t - cut) / (line - cut)) * .98; };
    return { group: g, angle, update(now) { const { t, dur, line } = now; set(1.05); const a = angle(t, line(1), dur); m.turn.rotation.x = a; big.rotation.x = a; const on = live(a); m.flow.set(t * .8, on ? 1 : 0); lamp.intensity = on ? 16 : 0; S.look([5.6, 4.5, 8.2], [1.2, 2.3, 0], 38); },
      words(ui, { t, dur, line }, cam) { const on = t < line(1); ui.big(on ? 'Current ON' : 'Current OFF', 330, 128, 1, on ? '#ffc629' : '#9fb2c8'); ui.tag(V(3, 2.6, 1.6), cam, on ? 'Copper தொடுது' : 'Enamel தொடுது', between(t, on ? .5 : line(1) + .1, on ? line(1) : dur + 1), { dx: -60, dy: 290, color: on ? '#ff9a4d' : '#ff6a4d' }); } };
  },
  care(S) {
    const { g, set } = stage(S, ['#a5473a', '#2c0f10']), m = motor(); g.add(m.group); const hot = m.turn.children[0].material.clone(); hot.emissive = new THREE.Color(0xff3a10); m.turn.children[0].material = hot; const heat = new THREE.PointLight(0xff5a20, 0, 6); heat.position.set(0, 3.2, 1.2); g.add(heat);
    return { group: g, update({ t, dur }) { set(.9); const k = smooth(t / 1.6), off = smooth((t - dur * .42) / .5), a = spinAngle(t); m.turn.position.y = AXLE + off * .9; m.turn.rotation.x = off > 0 ? spinAngle(dur * .42) * (1 - off) + off * TAU * Math.round(spinAngle(dur * .42) / TAU) : a; hot.emissiveIntensity = k * (1 - smooth((t - dur * .5) / 1)) * 1.3; heat.intensity = hot.emissiveIntensity * 14; S.look([mix(-4.6, -3, t / dur), 4.6, 9], [0, 2.3, 0], 38); },
      words(ui, { t, dur }, cam) { ui.tag(V(.3, AXLE + .6, 0), cam, 'சூடாகும்!', between(t, .2, dur * .42), { dx: 170, dy: -260, color: '#ff6a4d', px: 64 }); } };
  },
  end(S) {
    const g = group(table(WOOD)), m = motor(), { g: up, f } = room(S); up.position.y = 4.2; up.children.forEach(o => { o.castShadow = false; }); m.group.scale.setScalar(.8); g.add(m.group, up); const lamp = new THREE.PointLight(0xffd9a0, 90, 16); lamp.position.set(3, 4, 4); g.add(lamp);
    return { group: g, update({ t, dur }) { S.backdrop('#8a5a3a', '#1f120c'); S.light([5, 6, 8], [0, 4, 0], .9); const a = spinAngle(t); m.turn.rotation.x = a; m.flow.set(t * .8, live(a) ? 1 : 0); f.turn.rotation.y = -t * 4.2; f.open(0); const k = smooth((t - .5) / 1.4); S.look([mix(3, 1.2, k), mix(3.2, 1.6, k), mix(6, 8, k)], [0, mix(1.7, 4.6, k), 0], mix(40, 62, k)); } };
  },
};
