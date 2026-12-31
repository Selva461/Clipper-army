// Machines that more than one scene needs. Axles point along z unless a comment says otherwise.
import * as THREE from 'three';
import { MAT, tone, group, mesh, slab, rod, ring, ball, pipe, wire, bent, Flow, arrow, aim, V, TAU } from './kit.js';


// A coil of insulated copper wound round a block; axis along y.
export function winding(w, d, h, turns, r, material, layers = 1) {
  const pts = []; for (let l = 0; l < layers; l++) for (let i = 0; i <= turns * 4; i++) { const k = i / (turns * 4), y = (l % 2 ? 1 - k : k) * h - h / 2, c = [[1, 1], [-1, 1], [-1, -1], [1, -1]][i % 4], o = l * r * 1.9; pts.push([c[0] * (w / 2 + r + o), y, c[1] * (d / 2 + r + o)]); }
  return wire(pts, r, material, false, .18);
}

// The ring of a motor that stands still: iron with six teeth, three pairs of coils. `power(i, v)` lights coil i.
export function stator({ R = 1.75, r = 1.02, depth = 1.1, front = false } = {}) {
  const g = group(), iron = tone(0x7b8591, .42, .8), colors = [0xff5a36, 0xffc629, 0x2f8cff], coils = [];
  g.add(pipe(R - .28, R, depth, iron, [0, 0, 0], [Math.PI / 2, 0, 0])); for (let i = 1; i < 6; i++) g.add(ring(R + .004, .008, MAT.dark, [0, 0, -depth / 2 + i * depth / 6]));
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * TAU + Math.PI / 2, tooth = group(), m = tone(0xd97a3c, .3, .85, { emissive: colors[i % 3], emissiveIntensity: 0 });
    tooth.add(slab(.42, R - r - .18, depth * .96, iron, [0, (R + r) / 2 - .1, 0], undefined, .03)); const shoe = pipe(r, r + .1, depth * .96, iron, [0, 0, 0], [Math.PI / 2, 0, 0], Math.PI / 2 - .4, .8); tooth.add(shoe);
    const c = winding(.46, depth, R - r - .5, 5, .055, m, 2); c.position.y = (R + r) / 2 - .06; tooth.add(c); tooth.rotation.z = a - Math.PI / 2; g.add(tooth); coils.push(m);
  }
  return { group: g, colors, power: (i, v) => { coils[i].emissiveIntensity = Math.max(0, v) * 1.5; } };
}

// Squirrel cage: copper bars joined by two end rings.
export function cage(R = .92, depth = 1.5, bars = 14) { const g = group(ring(R - .05, .085, MAT.copper, [0, 0, depth / 2]), ring(R - .05, .085, MAT.copper, [0, 0, -depth / 2])); for (let i = 0; i < bars; i++) { const a = i / bars * TAU; g.add(rod(.055, depth, MAT.copper, [Math.cos(a) * (R - .05), Math.sin(a) * (R - .05), 0], [Math.PI / 2, 0, 0], 14)); } return g; }
export function core(R = .86, depth = 1.36) { const g = group(rod(R, depth, tone(0x59626d, .5, .8), [0, 0, 0], [Math.PI / 2, 0, 0], 60)); for (let i = 0; i < 12; i++) g.add(ring(R + .002, .006, MAT.dark, [0, 0, -depth / 2 + (i + .5) * depth / 12])); return g; }

// Ceiling fan, axle along y, hanging from y = 0. `open` 0 to 1 takes the lower lid away and shows the coils.
export function fan({ blade = 0x7a4a2a, body = 0xf1ede2 } = {}) {
  const g = group(), turn = group(), shell = tone(body, .32, .1), lid = tone(body, .32, .1, { transparent: true }); g.add(mesh(new THREE.ConeGeometry(.42, .5, 48, 1, false), shell, [0, -.22, 0], [Math.PI, 0, 0]), rod(.075, 1.7, shell, [0, -1.1, 0]));
  turn.position.y = -2.25; g.add(turn);
  turn.add(mesh(new THREE.LatheGeometry([[.1, .42], [.5, .4], [.98, .2], [1.1, 0], [1.1, -.2]].map(p => new THREE.Vector2(...p)), 72), tone(body, .32, .1, { side: THREE.DoubleSide })), ring(1.1, .035, MAT.brass, [0, -.2, 0], [Math.PI / 2, 0, 0]));
  const cap = group(mesh(new THREE.LatheGeometry([[1.09, -.2], [.92, -.36], [.45, -.44], [0.001, -.46]].map(p => new THREE.Vector2(...p)), 72), lid), rod(.3, .06, MAT.brass, [0, -.47, 0])); cap.children[0].material.side = THREE.DoubleSide; turn.add(cap);
  for (let i = 0; i < 3; i++) { const arm = group(), s = new THREE.Shape(); s.moveTo(1.5, -.24); s.quadraticCurveTo(3, -.46, 4.35, -.36); s.quadraticCurveTo(4.62, 0, 4.35, .36); s.quadraticCurveTo(3, .4, 1.5, .24); s.closePath();
    const b = new THREE.ExtrudeGeometry(s, { depth: .05, bevelSize: .02, bevelThickness: .02, bevelSegments: 2 }), m = mesh(b, tone(blade, .42), [0, 0, 0], [Math.PI / 2 + .16, 0, 0]); arm.add(m, slab(.75, .05, .26, MAT.brass, [1.28, .02, 0])); arm.rotation.y = i / 3 * TAU; turn.add(arm); }
  const still = group(), inner = [], n = 12; still.position.y = -2.32; g.add(still); still.add(rod(.42, .34, tone(0x59626d, .5, .8)));
  for (let i = 0; i < n; i++) { const a = i / n * TAU, t = group(slab(.44, .3, .13, tone(0x6d7681, .45, .8), [.62, 0, 0], undefined, .02)), m = tone(0xe07a3a, .28, 1, { emissive: 0xff7a2a, emissiveIntensity: 0 }), c = winding(.2, .16, .3, 4, .028, m, 2); c.rotation.z = Math.PI / 2; c.scale.set(1.35, 1, 1); c.position.x = .62; t.add(c); t.rotation.y = a; still.add(t); inner.push(m); }
  return { group: g, turn, cap, inner, open(k) { lid.opacity = 1 - k * .999; cap.position.y = -k * 1.1; cap.visible = k < .985; cap.children[1].visible = k < .5; } };
}

// Two poles with a gap between them: N on the left, S on the right, so the field runs along +x.
export function poles(gap = 2.5, h = 1.7, d = 2.2) {
  const g = group(), face = (sign, m) => { const s = new THREE.Shape(), r = gap / 2; s.moveTo(sign * (r + 1.25), -h / 2); s.lineTo(sign * r * .72, -h / 2); const a = Math.asin(h / 2 / (r * 1.09)); s.absarc(0, 0, r * 1.09, sign > 0 ? -a : Math.PI + a, sign > 0 ? a : Math.PI - a, sign < 0); s.lineTo(sign * (r + 1.25), h / 2); s.closePath(); const e = new THREE.ExtrudeGeometry(s, { depth: d, bevelSize: .04, bevelThickness: .04, bevelSegments: 3, curveSegments: 24 }); e.translate(0, 0, -d / 2); return mesh(e, m); };
  g.add(face(-1, MAT.north), face(1, MAT.south)); return g;
}

// One rectangular turn of wire on an axle (z), with the split ring in front. `set` turns it, shows the current and the pushes.
export function rotor({ split = true } = {}) {
  const turn = group(), R = .92, L = 1.05, z = 1.9, path = [[.13, 0, z], [.13, 0, L + .25], [R, 0, L], [R, 0, -L], [-R, 0, -L], [-R, 0, L], [-.13, 0, L + .25], [-.13, 0, z]];
  const coil = bent(path, .075, MAT.copper), flow = new Flow(coil.curve, 22, .098), up = arrow(0x2fd873, 1, .075), down = arrow(0x2fd873, 1, .075), outer = group(turn, up, down); turn.add(coil, flow.g, rod(.05, 5.6, MAT.steel, [0, 0, -.2], [Math.PI / 2, 0, 0]));
  if (split) for (const s of [0, 1]) turn.add(pipe(.2, .34, .55, MAT.brass, [0, 0, z + .1], [Math.PI / 2, 0, 0], (s ? Math.PI : 0) - Math.PI / 2 + .12, Math.PI - .24));      // the two half rings, one per wire end
  return { group: outer, turn, set(a, phase, force = 1, flip = true) {
    turn.rotation.z = a; const right = Math.cos(a) >= 0, dir = flip && !right ? -1 : 1;                                   // the split ring swaps the current when the sides change places
    flow.set(phase * dir, 1); const c = Math.cos(a), s = Math.sin(a); for (const [q, side] of [[up, 1], [down, -1]]) { const push = side * dir; aim(q, V(side * R * c, side * R * s + push * .12, L * .55), V(0, push, 0)); q.scale.setScalar(Math.max(.001, force * 1.05)); } } };
}

export function battery(r = .42, h = 1.5) { const g = group(rod(r, h * .72, MAT.dark, [0, h * .36, 0], undefined, 56), rod(r + .002, h * .26, MAT.copper, [0, h * .85, 0], undefined, 56), rod(r * .3, .1, MAT.steel, [0, h + .04, 0]), rod(r * .96, .03, MAT.steel, [0, -.01, 0])); return g; }

// Faraday's cup: a magnet standing in mercury and a wire that hangs from a hook. `set(a)` swings the wire round.
export function faraday() {
  const g = group(), R = 1.15, top = 3.55, tilt = .52; g.add(mesh(new THREE.LatheGeometry([[0.001, .04], [R - .1, .04], [R, .14], [R, 1.35], [R + .07, 1.4], [R + .07, 1.35], [R + .05, .1], [R - .06, 0], [0.001, 0]].map(p => new THREE.Vector2(...p)), 72), MAT.glass), rod(R - .02, .72, MAT.mercury, [0, .42, 0], undefined, 72));
  g.add(rod(.2, .85, MAT.north, [0, 1.16, 0]), rod(.2, .5, MAT.south, [0, .48, 0]), rod(.6, .1, MAT.brass, [-2, .05, 0]), rod(.07, 4.1, MAT.brass, [-2, 2.05, 0]), wire([[-2, 4, 0], [-1.2, 4.1, 0], [-.2, 4, 0], [0, 3.78, 0]], .06, MAT.brass), ring(.1, .035, MAT.brass, [0, top + .12, 0]));
  const arm = group(), len = Math.hypot(tilt * 1.25, top - .72), w = rod(.045, len, MAT.copper, [0, -len / 2, 0]), flow = new Flow(new THREE.LineCurve3(V(0, 0, 0), V(0, -len, 0)), 8, .085), ripple = ring(.14, .02, MAT.mercury); arm.add(ring(.09, .035, MAT.copper), w, flow.g); arm.position.y = top; g.add(arm);
  const cell = battery(); cell.position.set(-3.1, 0, .5); g.add(cell, wire([[-3.1, 1.55, .5], [-3, 2.3, .4], [-2.4, 3.4, .1], [-2, 3.9, 0]], .035, MAT.rubber), wire([[-3.1, .02, .92], [-2.6, .04, 1.5], [-1.5, .04, 1.4], [-1.12, .1, .5]], .035, MAT.rubber)); g.add(ripple);
  const e = tilt * 1.25; return { group: g, set(a, t) { arm.rotation.order = 'YXZ'; arm.rotation.set(0, -a, Math.atan2(e, top - .72)); flow.set(t * .9); ripple.position.set(Math.cos(a) * e, .79, Math.sin(a) * e); ripple.rotation.x = Math.PI / 2; ripple.scale.setScalar(1 + .25 * Math.sin(t * 9)); }, tip: a => V(Math.cos(a) * e, .85, Math.sin(a) * e) };
}
