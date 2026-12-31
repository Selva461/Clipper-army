// A planned set for one Short: a real place, built for the story, where every spoken sentence gets its own picture.
// battle.js moves blocks of men over a field and picks the shots itself. Here a file per battle (web/stage/<battle>.js) says what is seen, sentence by sentence.
// Like everything else, a picture depends on the scene time alone, so frames can be drawn in any order.
import * as THREE from 'three';
import { Crowd, pace } from '../figures.js';
import { Battle } from '../battle.js';
import { MOODS, clamp, lerp, smooth, hash, ribbon } from '../world.js';

export { clamp, lerp, smooth, hash, ribbon };
export const TAU = Math.PI * 2;
export const polar = (a, r) => [Math.sin(a) * r, Math.cos(a) * r];       // angle 0 is south, towards +z
export const back = k => { k = clamp(k); const c = 1.7, q = k - 1; return 1 + (c + 1) * q * q * q + c * q * q; };      // comes up, a little too far, and settles
export const turnTo = (a, b, k) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * k;
export const glide = k => .6 * k + .4 * smooth(k);                         // a camera that is still moving when its shot begins and ends
// two men fight each other: one strikes, the other's shield takes it or he is thrown back, and then it is his turn. A blow lands every TURN seconds, on the man and not in the air.
// at: x, z and h (from the first man to the second), t, r (who they are), gap (how far apart), end: at that second the first man strikes the other down. a, b: names of crowds; ra, rb: r of each
const TURN = 1.2, BLOW = 1.1, HOLD = .085;      // HOLD: when iron meets wood both stop for two or three frames
export function duel(S, a, b, { x, z, h, t, r, gap = 1.6, end = 1e6, ra = r, rb = hash(r * 999, 2), size = 1.05, pole = 0 }) {
  const over = end < 1e5, q = over ? t - end : t + r * TURN * 7, k = Math.floor(q / TURN), w = q - k * TURN, done = over && k >= 0, by = n => over && n === 0 ? 0 : hash(r * 9999, n + 50, 3) < .5 ? 0 : 1, hard = n => over && n === 0 || hash(r * 9999, n + 50, 4) < .4;
  const last = by(k), next = by(k + 1), since = done ? q : w, to = TURN - w, g = h + .22 * Math.sin(t * .7 + r * 9), ux = Math.sin(g), uz = Math.cos(g); let push = 0;
  for (let n = done ? -3 : k - 3; n <= (done ? 0 : k); n++) { const s = q - n * TURN; push += (by(n) ? -1 : 1) * (hard(n) ? .32 : .14) * smooth(s / .09) * (1 - .75 * smooth((s - .3) / 1.6)); }      // the one who strikes wins ground, and loses a part of it again
  const held = Math.max(0, since - HOLD); for (const i of [0, 1]) {
    const mine = done ? i === 0 : last === i, soon = !done && next === i && to < BLOW / 2, blow = n => 1 + Math.floor(hash(r * 9999, n + 50, 5) * (pole ? 0 : 5)) + (pole ? 3 : 0), s = i ? 1 : -1;
    const part = mine && held < BLOW / 2 ? [blow(done ? 0 : k), .5 + held / BLOW] : !mine && since < .55 ? [hard(done ? 0 : k) ? 7 : 6, .09 + .91 * since / .55] : soon ? [blow(k + 1), .5 - to / BLOW] : [0, .5];
    const lunge = .15 * gap * ((soon ? smooth(1 - to / .26) : 0) + (mine ? 1 - smooth(held / .45) : 0)), off = s * gap / 2 + push - s * lunge, fall = done && i === 1 ? clamp((since - .05) / .85) : 0, X = x + ux * (off + (fall ? .35 * smooth(since / .5) : 0)), Z = z + uz * (off + (fall ? .35 * smooth(since / .5) : 0));
    S.man(i ? b : a, { x: X, z: Z, h: i ? g + Math.PI : g, r: i ? rb : ra, size, keep: true, fight: fall > .1 ? 0 : 3 + 2 * part[0] + clamp(part[1], 0, .98), fall });
  }
  if (since < .3 && k > -40) { const X = x + ux * (push + (last ? -.2 : .2)), Z = z + uz * (push + (last ? -.2 : .2)), y = S.height(X, Z) + 1.2; for (let j = 0; j < 5; j++) { const g = j * 1.26 + r * 9, m = since / .3; S.puff(X + Math.cos(g) * .5 * m, y + Math.sin(g) * .45 * m, Z, .1 + .3 * m, .55 * (1 - m), m, hash(j, 3)); } }     // where iron meets wood
}
// how hard the camera shakes at t of that duel: a short jolt at every blow, gone after a quarter of a second
export const jolt = (t, r, end = 1e6) => { const q = end < 1e5 ? t - end : t + r * TURN * 7, k = Math.floor(q / TURN); return end < 1e5 && k > 0 ? 0 : Math.exp(-(q - k * TURN) * 13); };
export const beat = (r, time) => time * (.5 + .22 * r) * 1.5 + r * 9;       // how many knocks (each lands at .5) a man with fight 2 has made: the same clock as in figures.js
const OUT_S = .24, IN_S = .46;                                       // a whip: this long out of the old picture, this long into the new one

// a smooth way through keys [k, ...numbers]
export function keys(list, k) {
  if (k <= list[0][0]) return list[0].slice(1);
  for (let i = 1; i < list.length; i++) if (k <= list[i][0]) {
    const [a, b] = [list[i - 1], list[i]], p = list[i - 2] || a, n = list[i + 1] || b, h = b[0] - a[0], u = (k - a[0]) / h, u2 = u * u, u3 = u2 * u;
    return a.slice(1).map((v, j) => { const m0 = p === a ? 0 : (b[j + 1] - p[j + 1]) / (b[0] - p[0]) * h, m1 = n === b ? 0 : (n[j + 1] - a[j + 1]) / (n[0] - a[0]) * h; return (2 * u3 - 3 * u2 + 1) * v + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * b[j + 1] + (u3 - u2) * m1; });
  }
  return list[list.length - 1].slice(1);
}

export class Stage {
  constructor(world, job, q, plan) {
    this.w = world; this.job = job; this.q = q; this.plan = plan; this.seed = job.seed || 1; this.group = new THREE.Group(); world.scene.add(this.group);
    this.pal = { ...Battle.palettes[job.ground || 'green'] }; this.crowds = {}; this.o = new THREE.Object3D(); 
    this.land = (x, z) => Battle.prototype.height.call(this, x, z); this.height = plan.height(this);     // the wild country, and what the plan makes of it
    for (const f of ['buildGround', 'buildPlants', 'buildDust']) Battle.prototype[f].call(this);
    this.clearGround(plan.bareFor?.(this) ?? plan.bare);
    this.shafts = this.many(new THREE.CylinderGeometry(.022, .022, 1.7, 5).rotateX(Math.PI / 2), '#4a3018', 400);
    plan.build(this);
  }
  warp(k) { const fine = 130 / 4500; return k < .5 ? k * 2 * fine : fine + (1 - fine) * Math.pow(k * 2 - 1, 2.2); }     // the ground is finest in the middle, where hills and walls stand
  riverX() { return 1e6; }
  clearGround(bare) { // no trees, shrubs or stones where things stand
    const m = new THREE.Matrix4(), none = new THREE.Matrix4().makeScale(0, 0, 0);
    for (const o of this.group.children) if (o.isInstancedMesh) { for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, m); if (bare(m.elements[12], m.elements[14])) o.setMatrixAt(i, none); } o.instanceMatrix.needsUpdate = true; }
  }
  // ---------------------------------------------------------------- things
  many(geo, color, n, { rough = 1, metal = 0, vary = .3, shadow = true, flat = true } = {}) {
    const m = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, envMapIntensity: .7, flatShading: flat }), n), c = new THREE.Color();
    for (let i = 0; i < n; i++) m.setColorAt(i, c.setScalar(1 - vary / 2 + vary * hash(i, 91)));
    m.castShadow = shadow; m.receiveShadow = true; m.frustumCulled = false; m.count = 0; this.group.add(m); return m;
  }
  // several shapes that share their places: { parts: [mesh], place(i, x, y, z, ry, s, rx, rz, sy) }
  kit(parts, n) {
    const meshes = parts.map(([geo, color, opt]) => this.many(geo, color, n, opt)), o = this.o;
    return { meshes, begin() { this.n = 0; }, place(x, y, z, ry = 0, s = 1, rx = 0, rz = 0, sy = s) { o.position.set(x, y, z); o.rotation.set(rx, ry, rz, 'YXZ'); o.scale.set(s, sy, s); o.updateMatrix(); for (const m of meshes) m.setMatrixAt(this.n, o.matrix); this.n++; }, put(at, q, size) { o.matrix.compose(at, q, size); for (const m of meshes) m.setMatrixAt(this.n, o.matrix); this.n++; }, end() { for (const m of meshes) { m.count = this.n; m.visible = this.n > 0; m.instanceMatrix.needsUpdate = true; } } };
  }
  // ---------------------------------------------------------------- people
  crowd(name, look, n) { this.crowds[name] = new Crowd(this.group, look, n + 8, this.w.shared, look.mount ? undefined : [0, 1, 2, 3]); this.crowds[name].kind = look.mount || 'foot'; return this.crowds[name]; }
  // one figure: x, z, h (where he looks), dist (how far he has walked), speed (metres a second), fight 0-1 (2: he hammers on something in front of him), fall 0-1, up (above the ground), size, low (weapon down), r (who he is)
  man(name, m) {
    const c = this.crowds[name], cam = this.w.camera.position, dx = m.x - cam.x, dz = m.z - cam.z, e = this.eye, side = Math.abs(dx * e.x + dz * e.z), deep = Math.abs(dx * this.dir.x + dz * this.dir.z) + Math.abs(cam.y * this.dir.y) + 40; if (side > deep * e.w + 7) return;     // out of the picture: most of a great army, most of the time
    const y = this.height(m.x, m.z) + (m.up || 0), dy = y - cam.y, size = (m.size || 1) * (1 + .8 * this.high), foot = c.kind === 'foot';
    const dir = this.dir, along = dx * dir.x + dy * dir.y + dz * dir.z, d = Math.hypot(dx, dy, dz); if (along < -14) return; if (d < (foot ? 1.7 : 2.4) * size && !m.keep) return;     // nobody fills the picture with the back of his head
    const v = m.speed || 0, run = foot ? clamp((v - 2.4) / 2.6) : clamp((v - 4) / 6), far = d * this.fovK / size / (foot ? 1 : 1.5), r = m.r ?? .5;
    c.put(far < this.q.near ? 0 : far < this.q.mid ? 1 : foot && far > this.q.mid * 2.3 ? 3 : 2, [m.x, y, m.z, m.h || 0], [(m.dist || 0) * pace(c.kind, run) + r * 6.3, clamp((v - .15) / .6) * (1 + .6 * run), m.fight || 0, m.fall || 0], [r, m.r2 ?? hash(r * 9999, 3), size * (m.same ? 1 : .92 + .16 * hash(r * 9999, 5)), m.low || 0]);
  }
  // ---------------------------------------------------------------- air
  puff(x, y, z, size, alpha, age, r) { const i = this.dustI; if (i >= this.dustN || alpha <= .004) return; this.dustI++; this.dP.array.set([x, y, z, size], i * 4); this.dQ.array.set([alpha, r, age, this.height(x, z)], i * 4); }
  // a cloud that is always there: n puffs a life long, born where `at(j, c)` says
  cloud(n, life, t, at, size, alpha, seed = 0) { for (let j = 0; j < n; j++) { const T = t + hash(j, seed, 42) * life, c = Math.floor(T / life), a = (T % life) / life, p = at(j, c); if (!p) continue; this.puff(p[0] + a * 2.2, (p[2] ?? this.height(p[0], p[1])) + .3 + a * size * .7, p[1] + a, lerp(size * .35, size, Math.sqrt(a)), alpha * Math.min(1, a * 6) * Math.pow(1 - a, 1.4), a, hash(j, c, 47)); } }
  shot(p0, p1, k, arc = .2, size = 1) { // a thrown spear or arrow at k of its way
    if (k <= 0 || k >= 1.5 || this.shaftI >= 400) return; const D = Math.hypot(p1[0] - p0[0], p1[2] - p0[2]), at = u => [lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u) + D * arc * 4 * u * (1 - u), lerp(p0[2], p1[2], u)], u = Math.min(k, .985), a = at(u), b = at(u + .015), o = this.o;
    const c = this.w.camera.position; if (Math.hypot(a[0] - c.x, a[1] - c.y, a[2] - c.z) < 3) return; o.position.set(...a); o.lookAt(...b); o.scale.setScalar(size); o.updateMatrix(); this.shafts.setMatrixAt(this.shaftI++, o.matrix);
  }
  // ---------------------------------------------------------------- the frame
  mood(mood) { const key = JSON.stringify(mood); if (this.moodNow === key) return; this.moodNow = key; this.w.setMood(mood); }
  scene(name) { return this.plan.scenes[name] ??= this.plan.compose?.(name, this); }     // written in the plan, or put together from what the battle file asks for
  // the shots of a scene with their times: each starts with a sentence (`say`), or part of the way through it (`at`)
  shotsOf(seg) {
    this.timed ??= new Map(); if (this.timed.has(seg)) return this.timed.get(seg); const plan = this.scene(seg.board); if (!plan) throw new Error(`no scene called ${seg.board} on this stage`);
    const start = s => { const c = seg.cues[s.say]; if (!c) throw new Error(`${seg.board}: sentence ${s.say} is not spoken`); return s.say === 0 && !s.at ? 0 : c[0] - .12 + (s.at || 0) * (c[1] - c[0]); };
    const list = plan.map(s => ({ ...s, t0: start(s) })); list.forEach((s, i) => { s.t1 = list[i + 1]?.t0 ?? seg.dur; });
    this.timed.set(seg, list); return list;
  }
  // what the shot's own camera does at scene time t. A little past its end it simply carries on, for the shot that flies away from there
  view(seg, s, t) {
    const len = s.t1 - s.t0, f = s.camera(Math.min(1.25, (t - s.t0) / len), t - s.t0, this, seg, t), [P, T] = [f.from, f.to], d = Math.hypot(P[0] - T[0], P[1] - T[1], P[2] - T[2]);
    const mood = s.mood || 'day'; return { shake: 0, roll: 0, fov: 40, blur: .03, ...f, focus: f.focus || d, light: f.light || clamp(d * 1.9, 24, 190), mood: typeof mood === 'string' ? MOODS[mood] : mood };
  }
  // The camera at scene time t, with the way from one picture to the next, so that nothing starts or stops at a cut:
  // `fly: seconds`: the camera really flies there from the last picture. `whip: [yaw, tilt]`: a quick turn of the head, begun in the old picture and finished in the new one
  camera(seg, t) {
    const list = this.shotsOf(seg), i = Math.max(0, list.findLastIndex(q => t >= q.t0)), s = list[i], local = t - s.t0, f = this.view(seg, s, t), old = list[i - 1] ? [seg, list[i - 1], t] : seg.before ? [seg.before, this.shotsOf(seg.before).at(-1), t + seg.before.dur] : null;
    if (s.fly && old && local < s.fly) this.between(this.view(...old), f, local / s.fly);
    const next = list[i + 1] || (seg.after && this.scene(seg.after)[0]), left = s.t1 - t;
    if (s.whip && old && local < IN_S) this.turn(f, s.whip, -(IN_S / OUT_S) * Math.pow(1 - local / IN_S, 3));
    if (next?.whip && left < OUT_S) this.turn(f, next.whip, Math.pow(1 - left / OUT_S, 3));
    return [s, f];
  }
  turn(f, [yaw, tilt], k) { // the same speed on both sides of the cut: three times the angle over the time
    const d = [0, 1, 2].map(j => f.to[j] - f.from[j]), flat = Math.hypot(d[0], d[2]), a = Math.atan2(d[0], d[2]) - yaw * k, e = clamp(Math.atan2(d[1], flat) + tilt * k, -1.5, 1.5), D = Math.hypot(flat, d[1]);
    f.to = [f.from[0] + Math.sin(a) * Math.cos(e) * D, f.from[1] + Math.sin(e) * D, f.from[2] + Math.cos(a) * Math.cos(e) * D];
  }
  between(a, f, k) { // round the middle of the place, never through it, and up and down in even steps for the eye
    const u = k * k * k * (k * (6 * k - 15) + 10), mix = key => { f[key] = lerp(a[key], f[key], u); }, round = p => [Math.atan2(p[0], p[2]), Math.hypot(p[0], p[2]), p[1]], [A, B] = [round(a.from), round(f.from)], look = q => { const d = [0, 1, 2].map(j => q.to[j] - q.from[j]), D = Math.hypot(...d); return [Math.atan2(d[0], d[2]), Math.asin(d[1] / D), D]; }, [p, q] = [look(a), look(f)];
    const [x, z] = polar(turnTo(A[0], B[0], u), lerp(A[1], B[1], u)), y = Math.exp(lerp(Math.log(Math.max(1, A[2])), Math.log(Math.max(1, B[2])), u)), h = turnTo(p[0], q[0], u), e = lerp(p[1], q[1], u), D = lerp(p[2], q[2], u);
    f.from = [x, y, z]; f.to = [x + Math.sin(h) * Math.cos(e) * D, y + Math.sin(e) * D, z + Math.cos(h) * Math.cos(e) * D]; for (const key of ['fov', 'roll', 'blur', 'focus', 'light', 'shake']) mix(key);
    if (a.mood !== f.mood) { const m = Math.round(u * 16) / 16, blend = (v, w) => Array.isArray(v) ? v.map((n, j) => lerp(n, w[j], m)) : lerp(v, w, m); f.mood = m === 1 ? f.mood : Object.fromEntries(Object.keys(f.mood).map(n => [n, n === 'az' ? turnTo(a.mood.az * Math.PI / 180, f.mood.az * Math.PI / 180, m) * 180 / Math.PI : blend(a.mood[n], f.mood[n])])); }
  }
  cue(seg, i, at = 0) { const c = seg.cues[i]; return c[0] + at * (c[1] - c[0]); }
  pose(seg, t) {
    const [s, f] = this.camera(seg, t), local = t - s.t0, k = clamp(local / (s.t1 - s.t0)), cam = this.w.camera, w = this.w;
    this.seg = seg; this.mood(f.mood); w.shared.uTime.value = t + seg.clock; const H = (x, z) => this.height(x, z), sh = f.shake, n = (a, b) => (Math.sin(t * a + b) + .5 * Math.sin(t * a * 2.3 + b * 2)) * sh;
    const P = f.from.slice(), T = f.to.slice(); P[0] += n(9.7, 1) * .05; P[1] += n(12.3, 2) * .05; T[0] += n(8.9, 4) * .04; T[1] += n(11.9, 5) * .04; P[1] = Math.max(P[1], H(P[0], P[2]) + .35);
    cam.position.set(...P); cam.fov = f.fov; cam.up.set(f.roll, 1, 0).normalize(); cam.lookAt(...T); const d = Math.hypot(P[0] - T[0], P[1] - T[1], P[2] - T[2]); cam.near = d > 90 ? 2 : .2; cam.far = 9000; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    this.high = smooth((P[1] - 45) / 70); w.shared.uTac.value = this.high;     // from high above the men are bigger and in the plain colour of their army, or nobody could tell them apart
    this.dir = cam.getWorldDirection(new THREE.Vector3()); { const x = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0); this.eye = { x: x.x, z: x.z, w: Math.tan(cam.fov * Math.PI / 360) * cam.aspect * 1.12 }; } this.fovK = cam.fov / 35; w.focus = f.focus; w.aperture = f.blur * .5; const rad = f.light, kf = Math.min(d, rad * .8);
    w.shadowAround(P[0] + this.dir.x * kf, H(T[0], T[2]) * .5, P[2] + this.dir.z * kf, rad);
    { const L = w.fill, m = w.mood; L.color.setRGB(...m.hor); L.intensity = 1.5; L.position.set(P[0], P[1] + 4, P[2]); L.target.position.set(...T); L.target.updateMatrixWorld(); }
    for (const c of Object.values(this.crowds)) { c.begin(); c.cheer.value = 0; c.pose.set(0, 0, 0, 0); c.feel.set(0, 0, 0); } this.dustI = this.shaftI = 0;
    const tags = [], c = { seg, t, tags, len: s.t1 - s.t0 }; this.plan.reset(this); s.show(k, local, this, c); this.plan.finish(this, t);
    for (const n of Object.values(this.crowds)) n.end(); this.dG.instanceCount = this.dustI; this.dP.needsUpdate = this.dQ.needsUpdate = true; this.shafts.count = this.shaftI; this.shafts.instanceMatrix.needsUpdate = true;
    this.grassU.uC.value.set(P[0] + this.dir.x * 34, P[2] + this.dir.z * 34);
    return { shot: s, tags, count: c.count, local, len: s.t1 - s.t0 };
  }
  // how far the picture moves in one frame: fast cameras need more exposures
  speed(seg, t, fps) { const c = this.w.camera.position; this.pose(seg, t); const a = c.clone(), d = this.dir.clone(); this.pose(seg, Math.min(seg.dur, t + .5 / fps)); return (a.distanceTo(c) / Math.max(4, this.w.focus) + (d.angleTo(this.dir) > .004 ? d.angleTo(this.dir) : 0)) * this.w.h / (2 * Math.tan(this.w.camera.fov * Math.PI / 360)); }
}
