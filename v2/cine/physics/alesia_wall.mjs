// The wall of Alesia breaks: worked out once with real physics, stored as web/stage/alesia_fall.js, and only played back when the video is drawn.
//   npm install @dimforge/rapier3d-deterministic-compat@0.21.0     (Apache 2.0; anywhere outside the repository)
//   node physics/alesia_wall.mjs <that folder>
// Metres, seconds. x: along the wall, 0 where it breaks; z: 0 on the wall, falling inwards is minus z; y: 0 on the grass. Time 0 is when the posts give way; three pushes come before it.
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const pkg = createRequire(path.join(path.resolve(process.argv[2]), 'x.js')).resolve('@dimforge/rapier3d-deterministic-compat'), mod = await import(pathToFileURL(pkg)), R = mod.default?.init ? mod.default : mod; await R.init();
const START = -1.5, END = 2.6, FPS = 30, SUB = 8, HALF = 7, STEP = .5, FOOT = .75, SNAP = .8;
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const turn = (q, v) => { const [x, y, z] = v, tx = 2 * (q.y * z - q.z * y), ty = 2 * (q.z * x - q.x * z), tz = 2 * (q.x * y - q.y * x); return [x + q.w * tx + q.y * tz - q.z * ty, y + q.w * ty + q.z * tx - q.x * tz, z + q.w * tz + q.x * ty - q.y * tx]; };

const world = new R.World({ x: 0, y: -9.81, z: 0 }); world.timestep = 1 / FPS / SUB; world.numSolverIterations = 12;
const ground = world.createRigidBody(R.RigidBodyDesc.fixed()), bank = world.createRigidBody(R.RigidBodyDesc.fixed());
world.createCollider(R.ColliderDesc.cuboid(40, .5, 40).setTranslation(0, -.5, 0).setFriction(1).setRestitution(.12).setCollisionGroups(0x0001ffff), ground);
world.createCollider(R.ColliderDesc.convexHull(new Float32Array([-20, 20].flatMap(x => [x, -.3, -1.35, x, -.3, 1.35, x, .02, -1.3, x, .02, 1.3, x, .8, -.3, x, .8, .3]))).setFriction(.9).setRestitution(.05).setCollisionGroups(0x0002ffff), bank);      // the earth bank the posts stand in

const bodies = [], posts = [];
const add = (kind, x, y, z, half, radius, size) => {
  const b = world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(x, y, z).setLinearDamping(.05).setAngularDamping(.25).setCcdEnabled(false));
  const c = kind === 'rail' ? R.ColliderDesc.cuboid(...half) : R.ColliderDesc.cylinder(half, radius); world.createCollider(c.setDensity(600).setFriction(.8).setRestitution(.15).setCollisionGroups({ rail: 0x00080003, top: 0x00040007 }[kind] ?? 0x00040005), b);      // the rails are nailed ON the posts, so only the ground stops them; what stands in the bank does not bump into it
  const it = { kind, b, half, size, landed: false }; bodies.push(it); return it;
};
for (let i = 0; i < 2 * HALF / STEP; i++) {
  const x = -HALF + STEP * (i + .5), size = .93 + .16 * rnd(), high = 4 * size, snaps = Math.abs(x) < 5 && rnd() < .45, p = { x, high, breaks: .02 + Math.abs(x + .6) * .075 + .12 * rnd(), holds: Math.abs(x) > 6, parts: [] };
  const low = snaps ? SNAP * (.8 + .5 * rnd()) : high, foot = add(snaps ? 'stump' : 'post', x, FOOT + low / 2, 0, low / 2, .21, low); p.parts.push(foot);
  p.hinge = world.createImpulseJoint(R.JointData.revolute({ x, y: FOOT, z: 0 }, { x: 0, y: -low / 2, z: 0 }, { x: 1, y: 0, z: 0 }), bank, foot.b, true); p.hinge.configureMotorModel(R.MotorModel.ForceBased); p.hinge.configureMotorPosition(0, 34000, 3200); p.hinge.setContactsEnabled(false);
  if (snaps) { const up = high - low, top = add('top', x, FOOT + low + up / 2, 0, up / 2, .2, up); p.parts.push(top); p.snap = world.createImpulseJoint(R.JointData.fixed({ x: 0, y: low / 2, z: 0 }, { x: 0, y: 0, z: 0, w: 1 }, { x: 0, y: -up / 2, z: 0 }, { x: 0, y: 0, z: 0, w: 1 }), foot.b, top.b, true); }
  posts.push(p);
}
const nails = [];
for (let i = 0; i < 7; i++) for (const y of [1.85, 3.35]) {
  const x = -HALF + 1 + 2 * i, rail = add('rail', x, y, -.3, [1.03, .08, .06], 0, 1);
  for (const s of [-.75, .75]) { const p = posts[Math.min(posts.length - 1, Math.floor((x + s + HALF) / STEP))], part = p.parts.at(-1).b.translation().y - p.parts.at(-1).half < y ? p.parts.at(-1) : p.parts[0], c = part.b.translation();
    nails.push({ p, tears: .12 + .5 * rnd(), j: world.createImpulseJoint(R.JointData.fixed({ x: p.x - c.x, y: y - c.y, z: -.3 }, { x: 0, y: 0, z: 0, w: 1 }, { x: p.x - x, y: 0, z: 0 }, { x: 0, y: 0, z: 0, w: 1 }), part.b, rail.b, true) }); }
}
const wave = (t, from, len) => t > from && t < from + len ? Math.sin(Math.PI * (t - from) / len) ** 1.5 : 0;
const frames = [], hits = [], total = Math.round((END - START) * FPS);
for (let f = 0; f <= total; f++) {
  frames.push(bodies.map(({ b }) => { const p = b.translation(), q = b.rotation(); return [p.x, p.y, p.z, q.x, q.y, q.z, q.w]; }));
  for (let s = 0; s < SUB; s++) {
    const t = START + (f + s / SUB) / FPS, push = 6000 * wave(t, -1.35, .5) + 9000 * wave(t, -.75, .5) + 11000 * Math.min(1, Math.max(0, (t + .2) / .2));
    for (const p of posts) {
      const near = Math.max(0, 1.15 - Math.abs(p.x) / 9), part = p.parts.at(-1), b = part.b, up = turn(b.rotation(), [0, 1, 0]);
      b.resetForces(true); b.resetTorques(true); if (t < p.breaks + (p.snap ? .1 : .45) && up[1] > .5) b.addForceAtPoint({ x: 0, y: 0, z: -push * near * (p.holds ? .5 : 1) }, { x: p.x, y: Math.min(2.2, b.translation().y), z: b.translation().z }, true);      // the crowd behind it leans on it as long as it stands
      if (!p.broken && !p.holds && t > p.breaks) { p.broken = true; if (p.snap) world.removeImpulseJoint(p.snap, true); else p.hinge.configureMotorPosition(0, 0, 60); }
    }
    for (const n of nails) if (!n.gone && t > n.p.breaks + n.tears && !n.p.holds) { n.gone = true; world.removeImpulseJoint(n.j, true); }
    world.step();
    for (const o of bodies) if (!o.landed && o.kind !== 'stump') { const e = o.kind === 'rail' ? 0 : o.half, d = turn(o.b.rotation(), [0, e, 0]), c = o.b.translation(), tip = [c.x + d[0], c.y + d[1], c.z + d[2]]; if (t > .1 && tip[1] < .32) { o.landed = true; hits.push([+t.toFixed(3), +tip[0].toFixed(2), +tip[2].toFixed(2), o.kind === 'rail' ? .4 : 1]); } }
  }
}
hits.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
const size = 32767 / 16; if (frames.flat(2).some(v => !(Math.abs(v) < 16))) throw new Error('something flew away');
const data = Int16Array.from(frames.flat(2), (v, i) => Math.round(v * (i % 7 < 3 ? size : 32767)));
writeFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '../web/stage/alesia_fall.js'), `// Made by physics/alesia_wall.mjs with Rapier (Apache 2.0): do not change by hand. How every piece of the breaking wall moves.\nexport const START = ${START}, FPS = ${FPS}, WIDE = ${HALF};\nexport const PIECES = ${JSON.stringify(bodies.map(o => [o.kind, +o.size.toFixed(3)]))};\nexport const HITS = ${JSON.stringify(hits)};      // when and where something hits the ground: time, x, z, how hard\nexport const DATA = '${Buffer.from(data.buffer).toString('base64')}';\n`);
console.log(bodies.length, 'pieces', frames.length, 'frames', Math.round(data.byteLength * 4 / 3 / 1024), 'KB; hits', hits.length, hits.slice(0, 40).map(h => h[0]).join(' '));
for (const t of [-1.1, -.5, 0, .4, .8, 1.2, 2.5]) { const F = frames[Math.round((t - START) * FPS)]; console.log(t, bodies.map((o, i) => o.kind === 'rail' ? '' : `${o.kind[0]}${turn({ x: F[i][3], y: F[i][4], z: F[i][5], w: F[i][6] }, [0, 1, 0]).slice(1).map(v => v.toFixed(1)).join('/')}`).filter(Boolean).join(' ')); }
