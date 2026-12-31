// Things of the house that several films share: small people, cloth, drops and steam, flames, cookware.
import * as THREE from 'three';
import { MAT, WOOD, PALE, tone, glow, group, mesh, slab, rod, ring, ball, table, V, TAU, clamp, smooth, mix, rng } from './kit.js';

export const between = (t, a, b, f = .3) => smooth((t - a) / f) * smooth((b - t) / f);
export const lathe = (profile, material, start = 0, arc = TAU) => mesh(new THREE.LatheGeometry(profile.map(p => new THREE.Vector2(...p)), 72, start, arc), material);
export const inside = (color, rough = .4, metal = 0) => tone(color, rough, metal, { side: THREE.DoubleSide });
export const bench = (S, colors, top = WOOD) => { const g = group(table(top)); return { g, set(k = 1) { S.backdrop(...colors); S.light([5, 11, 7], [0, 1.5, 0], 1.1 * k); } }; };

// Many small copies of one shape: `each(i, o)` places copy i with an Object3D; scale 0 hides it.
export class Bits {
  constructor(n, geometry, material, each) { this.each = each; this.g = new THREE.InstancedMesh(geometry, material, n); this.g.frustumCulled = false; this.g.castShadow = false; this.o = new THREE.Object3D(); }
  set(...now) { for (let i = 0; i < this.g.count; i++) { const o = this.o; o.position.set(0, 0, 0); o.rotation.set(0, 0, 0); o.scale.setScalar(1); this.each(i, o, ...now); o.scale.clampScalar(1e-4, 99); o.updateMatrix(); this.g.setMatrixAt(i, o.matrix); } this.g.instanceMatrix.needsUpdate = true; }
}
const WATER = tone(0x6fc8f0, .08, .1, { transparent: true, opacity: .85, depthWrite: false });
export const water = (opacity = .55) => tone(0x3fa4d8, .06, .1, { transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide });
// Drops that leave `from(r)` with speed `v(r)` and fall; r gives fixed random numbers per drop.
export function spray(n, from, v, { size = .06, life = .9, g = 9, seed = 5 } = {}) {
  const r = rng(seed), d = [...Array(n)].map(() => ({ at: r(), from: from(r), v: v(r), s: .5 + r() }));
  return new Bits(n, new THREE.SphereGeometry(size, 10, 8), WATER, (i, o, t, on = 1) => { const q = d[i], a = ((t / life + q.at) % 1) * life; o.position.set(q.from.x + q.v.x * a, q.from.y + q.v.y * a - g * a * a / 2, q.from.z + q.v.z * a); o.scale.setScalar(on * q.s * (1 - a / life * .4)); });
}
// White steam that shoots out of `from` along `dir` and spreads.
export function steam(n, from, dir, { spread = .5, size = .2, life = 1.1, seed = 9, opacity = .2 } = {}) {
  const r = rng(seed), d = [...Array(n)].map(() => ({ at: r(), x: r() - .5, y: r() - .5, z: r() - .5 }));
  return new Bits(n, new THREE.SphereGeometry(size, 12, 10), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity, depthWrite: false }), (i, o, t, on = 1) => { const q = d[i], a = (t / life + q.at) % 1, k = Math.sqrt(a); o.position.set(from.x + dir.x * k + q.x * spread * a * 2, from.y + dir.y * k + q.y * spread * a, from.z + dir.z * k + q.z * spread * a * 2); o.scale.setScalar(on * (.25 + a * 1.3) * (1 - a) * 1.8); });
}
export function flames(R = .8, n = 26) {
  const r = rng(4), d = [...Array(n)].map((_, i) => ({ a: i / n * TAU, p: r() * 9, h: .8 + r() * .5 })), light = new THREE.PointLight(0x5aa0ff, 6, 5); light.position.y = .3;
  const b = new Bits(n, new THREE.ConeGeometry(.075, .5, 10), new THREE.MeshBasicMaterial({ color: 0x4aa3ff, transparent: true, opacity: .8 }), (i, o, t, on = 1) => { const q = d[i], h = on * q.h * (.8 + .25 * Math.sin(t * 17 + q.p)); o.position.set(Math.cos(q.a) * R, .25 * h, Math.sin(q.a) * R); o.scale.set(on, h, on); });
  return { group: group(b.g, light), set: (t, on = 1) => b.set(t, on) };
}
export function stove() { const f = flames(.62), g = group(slab(3.6, .5, 3, tone(0x2a2e36, .35, .6), [0, .25, 0]), rod(.75, .12, MAT.iron, [0, .56, 0]), f.group); f.group.position.y = .6; for (let i = 0; i < 4; i++) g.add(slab(.9, .1, .12, MAT.black, [Math.cos(i / 4 * TAU + .8) * 1, .98, Math.sin(i / 4 * TAU + .8) * 1], [0, -(i / 4 * TAU + .8), 0])); return { group: g, set: f.set, top: 1.03 }; }

// A small wooden-toy person. `arms[i].rotation.x` swings an arm forward, `head` turns.
export function person({ cloth = 0x23406b, skin = 0xb97a4e, hair = 0x1c1512, sari, wig, bun, beard, glasses } = {}) {
  const c = tone(cloth, .7), s = tone(skin, .6), h = tone(hair, .8), g = group(), head = group(ball(.42, s)); head.position.y = 2.75; g.add(head);
  g.add(lathe([[.001, 0], [.78, 0], [.74, .5], [.5, 1.5], [.52, 1.95], [.36, 2.25], [.14, 2.36], [.001, 2.38]], c), rod(.14, .25, s, [0, 2.4, 0]));
  const cap = mesh(new THREE.SphereGeometry(.45, 28, 18, 0, TAU, 0, Math.PI * .5), h, [0, .05, -.05], [-.35, 0, 0]); head.add(cap); for (const x of [-1, 1]) head.add(ball(.045, MAT.black, [x * .15, .02, .4])); head.add(mesh(new THREE.TorusGeometry(.11, .018, 8, 20, Math.PI), tone(0x7a2a22, .6), [0, -.12, .38], [.2, 0, Math.PI]));
  if (bun) head.add(ball(.2, h, [0, .1, -.48]), ball(.032, MAT.north, [0, .16, .405]));
  if (wig) for (const x of [-1, 1]) for (let i = 0; i < 4; i++) head.add(ball(.17, h, [x * .4, .12 - i * .2, -.06]));
  if (beard) head.add(mesh(new THREE.SphereGeometry(.3, 20, 14), h, [0, -.28, .16]));
  if (glasses) for (const x of [-1, 1]) head.add(ring(.115, .02, MAT.black, [x * .15, .02, .42]));
  if (sari) { const e = tone(sari, .5); g.add(mesh(new THREE.TorusGeometry(.62, .1, 10, 40, Math.PI * 1.15), e, [0, 1.62, .02], [0, .1, .85]), ring(.76, .04, e, [0, .16, 0], [Math.PI / 2, 0, 0])); }
  const arms = [-1, 1].map(x => { const a = group(mesh(new THREE.CapsuleGeometry(.13, .62, 6, 14), c, [0, -.36, 0]), mesh(new THREE.CapsuleGeometry(.1, .42, 6, 14), s, [0, -.92, 0]), ball(.14, s, [0, -1.22, 0])); a.position.set(x * .52, 2.05, 0); a.rotation.z = x * .16; g.add(a); return a; });
  return { group: g, head, arms };
}

// A crumpled piece of wet washing.
export function bundle(color, size = .42, seed = 1) { const g = new THREE.SphereGeometry(size, 40, 28), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i) / size, y = p.getY(i) / size, z = p.getZ(i) / size, k = 1 + .2 * Math.sin(x * 4 + seed) * Math.cos(y * 5 - seed) + .12 * Math.sin(z * 9 + y * 6 + seed * 2); p.setXYZ(i, x * size * k * 1.15, y * size * k * .8, z * size * k); } g.computeVertexNormals(); return mesh(g, tone(color, .85)); }
// A length of cloth along x; `shape(x, z)` returns its height.
export function sheet(L, W, color, nx = 90) { const g = new THREE.PlaneGeometry(L, W, nx, 10); g.rotateX(-Math.PI / 2); const flat = g.attributes.position.array.slice(), m = mesh(g, inside(color, .85)); m.set = shape => { const a = g.attributes.position.array; for (let i = 0; i < a.length; i += 3) a[i + 1] = shape(flat[i], flat[i + 2]); g.attributes.position.needsUpdate = true; g.computeVertexNormals(); }; return m; }

// Dots punched in steel, for drums and lids.
export function holes(across = 26, down = 9, base = '#b9c3cc') { const c = Object.assign(document.createElement('canvas'), { width: 1024, height: 512 }), x = c.getContext('2d'); x.fillStyle = base; x.fillRect(0, 0, 1024, 512); for (let j = 0; j < down; j++) for (let i = 0; i < across; i++) { const px = (i + (j % 2) / 2 + .25) * 1024 / across, py = (j + .5) * 512 / down; x.fillStyle = '#e4eaee'; x.beginPath(); x.arc(px + 1.5, py + 2, 10, 0, 7); x.fill(); x.fillStyle = '#161a20'; x.beginPath(); x.arc(px, py, 8.5, 0, 7); x.fill(); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; }

export function bone(material = tone(0xf3e6cb, .55)) { const g = group(rod(.17, 1.7, material, [0, 0, 0], [0, 0, Math.PI / 2])); for (const x of [-1, 1]) for (const y of [-1, 1]) g.add(ball(.22, material, [x * .92, y * .15, 0])); return g; }
