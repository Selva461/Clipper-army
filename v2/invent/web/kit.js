// The workshop: renderer, light, materials and the small parts every scene is built from.
import * as THREE from 'three';

export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const smooth = v => { const x = clamp(v); return x * x * (3 - 2 * x); };
export const mix = (a, b, k) => a + (b - a) * k;
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const TAU = Math.PI * 2;
export const back = v => { const x = clamp(v) - 1; return 1 + 2.4 * x * x * x + 1.4 * x * x; };            // arrives a little too far, then settles
export function rng(seed) { return () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }; }

const std = (color, roughness, metalness = 0, more = {}) => new THREE.MeshStandardMaterial({ color, roughness, metalness, ...more });
export const MAT = {
  copper: std(0xe07a3a, .28, 1), steel: std(0xc3ccd6, .3, 1), iron: std(0x6d7681, .45, .85), dark: std(0x23262d, .5, .4), black: std(0x15161a, .75),
  north: std(0xe23c2c, .38, .05), south: std(0x2467d6, .38, .05), brass: std(0xe0b050, .28, 1), white: std(0xf1ede2, .5), cream: std(0xe9dcc0, .7), mercury: std(0xdfe6ec, .14, .9, { emissive: 0x6f7f8c, emissiveIntensity: .22 }),
  enamel: std(0xa81f16, .3, .2), rubber: std(0x2c2f36, .85), yellow: std(0xffc629, .45), green: std(0x1f8a5b, .5), zinc: std(0x9aa6b2, .5, .8),
  glass: new THREE.MeshStandardMaterial({ color: 0xcfe8f2, roughness: .05, metalness: .1, transparent: true, opacity: .13, depthWrite: false, side: THREE.DoubleSide }),
};
export const tone = (color, roughness = .5, metalness = 0, more) => std(color, roughness, metalness, more);
export const glow = (color, k = 1.6) => new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: k, roughness: .5 });

function painted(w, h, draw) {
  const c = Object.assign(document.createElement('canvas'), { width: w, height: h }); draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t;
}
function planks(base, grain, seed) {
  return painted(1024, 1024, (g, w, h) => {
    const r = rng(seed), rows = 5;
    for (let i = 0; i < rows; i++) {
      const y = i * h / rows, k = .86 + r() * .24; g.fillStyle = `rgb(${base.map(v => Math.min(255, v * k | 0))})`; g.fillRect(0, y, w, h / rows);
      for (let j = 0; j < 90; j++) { const gy = y + r() * h / rows, a = r() * 9; g.strokeStyle = `rgba(${grain},${.05 + r() * .16})`; g.lineWidth = .6 + r() * 2.2; g.beginPath(); for (let x = 0; x <= w; x += 32) g.lineTo(x, gy + Math.sin(x / w * TAU + a) * 5); g.stroke(); }
      g.fillStyle = 'rgba(20,8,2,.55)'; g.fillRect(0, y, w, 3);
    }
  });
}
export const WOOD = std(0xffffff, .55, 0, { map: planks([134, 84, 48], '45,20,6', 5) });
export const PALE = std(0xffffff, .6, 0, { map: planks([214, 176, 128], '120,76,34', 9) });

export class Studio {
  constructor(w, h) {
    this.w = w; this.h = h;
    const r = this.renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setSize(w, h); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.05;
    this.scene = new THREE.Scene(); this.camera = new THREE.PerspectiveCamera(34, w / h, .05, 200);
    this.scene.environment = this.softboxes(); this.scene.environmentIntensity = .62;
    this.sun = new THREE.SpotLight(0xffe2b8, 900, 60, .62, .7, 2); this.sun.castShadow = true; this.sun.shadow.mapSize.set(2048, 2048); this.sun.shadow.bias = -.0004; this.sun.shadow.normalBias = .02; this.sun.shadow.radius = 5; Object.assign(this.sun.shadow.camera, { near: 2, far: 40 });
    this.rim = new THREE.DirectionalLight(0x7fc4ff, 1.5); this.rim.position.set(-6, 5, -8); this.scene.add(this.sun, this.sun.target, this.rim);
    this.backdrops = {};
  }
  softboxes() {         // big soft lamps for metal to reflect
    const s = new THREE.Scene(), pm = new THREE.PMREMGenerator(this.renderer), box = (c, k, w, h, p) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(...p); m.lookAt(0, 0, 0); s.add(m); };
    s.add(new THREE.Mesh(new THREE.SphereGeometry(30, 32, 16), new THREE.MeshBasicMaterial({ color: 0x39424f, side: THREE.BackSide })));
    box(0xfff0d8, 9, 9, 6, [3, 12, 4]); box(0xffd9a0, 5, 4, 12, [12, 4, 5]); box(0x9fd0ff, 4, 4, 12, [-12, 4, -3]); box(0xffffff, 3, 14, 2, [0, 3, -14]); box(0x6b3f1e, 1, 26, 26, [0, -9, 0]);
    return pm.fromScene(s, .03).texture;
  }
  backdrop(top, bottom) {
    const k = top + bottom; this.scene.background = this.backdrops[k] ??= painted(1080 / 4, 1920 / 4, (g, w, h) => {
      g.fillStyle = bottom; g.fillRect(0, 0, w, h); const c = g.createRadialGradient(w / 2, h * .42, 0, w / 2, h * .42, h * .62); c.addColorStop(0, top); c.addColorStop(1, bottom); g.fillStyle = c; g.fillRect(0, 0, w, h); });
  }
  light(from, at, k = 1, color = 0xffe2b8) { this.sun.position.set(...from); this.sun.target.position.set(...at); this.sun.intensity = 900 * k; this.sun.color.set(color); }
  look(from, at, fov = 34) { this.camera.fov = fov; this.camera.setViewOffset(this.w, this.h, 0, this.h * .1, this.w, this.h);     // the subject sits above the captions
    this.camera.position.set(...from); this.camera.lookAt(...at); this.camera.updateMatrixWorld(); }
  render() { this.renderer.render(this.scene, this.camera); }
}

export const group = (...kids) => { const g = new THREE.Group(); if (kids.length) g.add(...kids); return g; };
export function mesh(geometry, material, [x, y, z] = [0, 0, 0], [rx, ry, rz] = [0, 0, 0]) { const m = new THREE.Mesh(geometry, material); m.position.set(x, y, z); m.rotation.set(rx, ry, rz); m.castShadow = !material.transparent; m.receiveShadow = true; return m; }
export function slab(w, h, d, material, at, turn, r = Math.min(w, h, d) * .14) {           // a box with rounded edges, so it catches the light
  const s = new THREE.Shape(), x = w / 2 - r, y = h / 2 - r; s.absarc(x, y, r, 0, Math.PI / 2); s.absarc(-x, y, r, Math.PI / 2, Math.PI); s.absarc(-x, -y, r, Math.PI, Math.PI * 1.5); s.absarc(x, -y, r, Math.PI * 1.5, TAU);
  const b = Math.min(r, d * .2), g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * b, bevelSize: b * .6, bevelThickness: b, bevelOffset: -b * .6, bevelSegments: 3, curveSegments: 5 }); g.translate(0, 0, -(d - 2 * b) / 2); return mesh(g, material, at, turn);
}
export const rod = (r, h, material, at, turn, seg = 40) => mesh(new THREE.CylinderGeometry(r, r, h, seg), material, at, turn);
export const ring = (r, tube, material, at, turn, arc = TAU) => mesh(new THREE.TorusGeometry(r, tube, 14, 72, arc), material, at, turn);
export const ball = (r, material, at) => mesh(new THREE.SphereGeometry(r, 28, 18), material, at);
export function pipe(r0, r1, h, material, at, turn, start = 0, arc = TAU) {                 // a hollow tube standing on y, or a slice of one
  const s = new THREE.Shape(); s.absarc(0, 0, r1, start, start + arc, false); if (arc < TAU - .001) s.absarc(0, 0, r0, start + arc, start, true); else { const hole = new THREE.Path(); hole.absarc(0, 0, r0, 0, TAU, true); s.holes.push(hole); }
  const g = new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: false, curveSegments: 48 }); g.rotateX(-Math.PI / 2); g.translate(0, -h / 2, 0); return mesh(g, material, at, turn);
}
export function wire(points, r, material, closed = false, smoothness = .5) { const c = new THREE.CatmullRomCurve3(points.map(p => p.isVector3 ? p : V(...p)), closed, 'catmullrom', smoothness), m = mesh(new THREE.TubeGeometry(c, points.length * 14, r, 10, closed), material); m.curve = c; return m; }
export function bent(points, r, material, closed = false) {                                 // straight runs with tight bends
  const p = points.map(q => V(...q)), path = new THREE.CurvePath(), n = p.length, cut = .12, last = closed ? n : n - 1;
  const corner = i => { const a = p[(i - 1 + n) % n], b = p[i % n], c = p[(i + 1) % n]; return [b.clone().lerp(a, Math.min(.5, cut / b.distanceTo(a))), b, b.clone().lerp(c, Math.min(.5, cut / b.distanceTo(c)))]; };
  let at = closed ? corner(0)[2] : p[0];
  for (let i = 1; i <= last; i++) { if (!closed && i === last) { path.add(new THREE.LineCurve3(at, p[i])); break; } const [a, b, c] = corner(i); path.add(new THREE.LineCurve3(at, a)); path.add(new THREE.QuadraticBezierCurve3(a, b, c)); at = c; }
  const m = mesh(new THREE.TubeGeometry(path, n * 26, r, 10, closed), material); m.curve = path; return m;
}
export function table(material = WOOD, size = 16) { const t = slab(size, .5, size, material, [0, -.25, 0], undefined, .06); t.geometry.attributes.uv.array.forEach((v, i, a) => { a[i] = v / 7; }); t.castShadow = false; return t; }

export class Flow {           // bright beads that run along a wire: the current
  constructor(curve, n = 14, r = .045, color = 0xffb800) { this.curve = curve; this.n = n; this.g = new THREE.InstancedMesh(new THREE.SphereGeometry(r, 10, 8), glow(color, .75), n); this.g.frustumCulled = false; this.m = new THREE.Matrix4(); }
  set(phase, on = 1) { this.g.visible = on > .02; for (let i = 0; i < this.n; i++) { const p = this.curve.getPointAt((((i / this.n + phase) % 1) + 1) % 1); this.m.makeScale(on, on, on).setPosition(p); this.g.setMatrixAt(i, this.m); } this.g.instanceMatrix.needsUpdate = true; }
}
export function arrow(color, len = 1, thick = .07) { const m = glow(color, .35), g = group(rod(thick, len * .68, m, [0, len * .34, 0]), mesh(new THREE.ConeGeometry(thick * 2.6, len * .34, 24), m, [0, len * .83, 0])); g.traverse(o => { o.castShadow = false; }); return g; }
export function aim(g, from, dir) { g.position.copy(from); g.quaternion.setFromUnitVectors(V(0, 1, 0), dir.clone().normalize()); }

export class Sparks {
  constructor(n = 70, seed = 3) { const r = rng(seed); this.p = [...Array(n)].map(() => ({ at: r(), life: .16 + r() * .3, v: V((r() - .5) * 3.4, r() * 3.2, (r() - .5) * 2.4) })); this.g = new THREE.InstancedMesh(new THREE.BoxGeometry(.018, .018, .12), new THREE.MeshBasicMaterial({ color: 0xffd98a }), n); this.g.frustumCulled = false; this.o = new THREE.Object3D(); this.light = new THREE.PointLight(0xffc36a, 0, 6); }
  set(t, from, on = 1) {
    this.p.forEach((q, i) => { const age = ((t / .5 + q.at) % 1) * .5, k = age < q.life ? on * (1 - age / q.life) : 0; this.o.position.set(from.x + q.v.x * age, from.y + q.v.y * age - 5 * age * age, from.z + q.v.z * age); this.o.lookAt(from.x + q.v.x, from.y + q.v.y - 10 * age, from.z + q.v.z); this.o.scale.setScalar(Math.max(k, .0001)); this.o.updateMatrix(); this.g.setMatrixAt(i, this.o.matrix); });
    this.g.instanceMatrix.needsUpdate = true; this.light.position.copy(from); this.light.intensity = on * (5 + 4 * Math.sin(t * 61) * Math.sin(t * 37));
  }
}
