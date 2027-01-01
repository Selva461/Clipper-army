// Measures one picture instead of drawing it: what a viewer would call wrong, in centimetres. `reel.py --physics` runs it over a whole Reel.
//   wheel    a tyre below the road, or above it        foot     a sole below the floor        float    a person or a thing that nothing holds
//   limb     an arm or leg pulled longer than it is    through  a hand inside a head or a body
// A joke may break a rule on purpose: export const JOKES = [[from, to, 'wheel', 'the bike flies']] in the scene, in the scene's own time.
import * as THREE from 'three';

export const tyres = [];               // {o: the wheel, r: middle of the tube, tube: its thickness}; whoever builds a wheel puts it here
const P = new THREE.Vector3(), Q = new THREE.Vector3(), AXLE = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0), M = new THREE.Matrix4(), box = new THREE.Box3(), cm = v => Math.round(v * 1000) / 10;
const shown = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
const under = (o, root) => { for (; o; o = o.parent) if (o === root) return true; return false; };

// What falls and lies on the road lies on it, not in it.
export const onRoad = o => { o.updateWorldMatrix(true, true); const low = box.setFromObject(o).min.y; if (low < .004) o.position.y += .004 - low; };
// Tyres stay on the road while the bike above them bounces: within the travel of a spring the wheel moves, not the road.
export const grip = () => { for (const t of tyres) if (shown(t.o)) { t.o.updateWorldMatrix(true, false); const low = lowest(t); if (Math.abs(low) < .08) { t.o.parent.worldToLocal(t.o.getWorldPosition(P).setY(P.y - low)); t.o.position.copy(P); } } };
const lowest = t => { t.o.getWorldPosition(P); AXLE.set(1, 0, 0).transformDirection(t.o.matrixWorld); return P.y - t.r * Math.sqrt(Math.max(0, 1 - AXLE.y * AXLE.y)) - t.tube; };

export function measure(stage, cast, things) {
  const out = [], say = (kind, who, by, at) => out.push([kind, who, cm(by), at?.toArray().map(cm)]), scene = stage.scene, people = cast.filter(w => shown(w.root)), ray = new THREE.Raycaster(); scene.updateMatrixWorld(true); ray.camera = stage.camera;
  const solid = []; scene.traverse(o => { if (o.isMesh && !o.isInstancedMesh && o.geometry.attributes.position && shown(o) && !(o.material.transparent && o.material.opacity < .2)) solid.push(o); });
  const beneath = (x, y, z, not) => { ray.set(P.set(x, y, z), DOWN); ray.far = 6; const hit = ray.intersectObjects(solid.filter(m => !not(m)), false)[0]; return hit ? hit.distance : Infinity; };

  const onWall = (c, b, not) => [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]].some(([x, y, z]) => { const half = (x ? b.max.x - b.min.x : b.max.z - b.min.z) / 2; ray.set(c, new THREE.Vector3(x, y, z)); ray.far = half + .25; return ray.intersectObjects(solid.filter(m => !not(m)), false).length > 0; });        // a sign or a picture
  const bikes = new Map(); for (const t of tyres) if (shown(t.o)) bikes.set(t.o.parent, [...bikes.get(t.o.parent) ?? [], [t, lowest(t)]]); for (const all of bikes.values()) { const [t, low] = all.sort((a, b) => a[1] - b[1])[0]; if (Math.abs(low) > .004) say('wheel', t.name ?? 'bike', low); }       // one wheel may leave the road, not both

  for (const w of people) {
    const size = w.root.scale.y * (w.body.parent.scale.y || 1), own = m => under(m, w.root), feet = ['l', 'r'].map(s => w.legs[s].end.getWorldPosition(new THREE.Vector3()));
    if (w.slip.l) for (const f of feet) if (f.y < -.015) say('foot', w.voice, f.y);
    for (const s of ['l', 'r']) for (const [name, limb] of [['arm', w.arms[s]], ['leg', w.legs[s]]]) if (limb.up.scale.y > 1.12 && !(name === 'leg' && w.cloth.children.length)) say('limb', `${w.voice} ${name} ${s}`, (limb.up.scale.y - 1) * (limb.a + limb.b));
    const hip = w.hips.getWorldPosition(new THREE.Vector3()), held = [...feet.map(f => beneath(f.x, f.y + .06, f.z, own) - .06), beneath(hip.x, hip.y, hip.z, own) - .34 * size], gap = Math.min(...held); if (gap > .06) say('float', w.voice, gap === Infinity ? 9.99 : gap, hip);
    for (const other of people) { const head = other.head.g.getWorldPosition(new THREE.Vector3()), deep = .2 * other.root.scale.y; for (const s of ['l', 'r']) { const h = w.arms[s].end, palm = h.localToWorld(Q.set(0, -.05, 0)), d = palm.distanceTo(head); if (d < deep - .02) say('through', `${w.voice} hand ${s} in the head of ${other.voice}`, deep - d); M.copy(other.chest.matrixWorld).invert(); const q = palm.clone().applyMatrix4(M), r = Math.hypot(q.x / .15, q.z / .11); if (q.y > -.02 && q.y < .4 && r < .8) say('through', `${w.voice} hand ${s} in the body of ${other.voice}`, (1 - r) * .11); } }
  }

  // A thing is held by a hand, lies on or leans against something, or hangs on a person.
  const hands = people.flatMap(w => ['l', 'r'].map(s => w.arms[s].end.localToWorld(new THREE.Vector3(0, -.08, 0))));
  for (const o of things) { if (!shown(o) || o.isLight || !solid.some(m => under(m, o))) continue; box.setFromObject(o); if (box.isEmpty() || box.max.y - box.min.y > 1.2 || box.max.x - box.min.x > 1.2 || box.max.z - box.min.z > 1.2) continue;
    const c = box.getCenter(new THREE.Vector3()), hand = Math.min(Infinity, ...hands.map(h => box.distanceToPoint(h))), drop = Math.min(...[[0, 0], [.35, .35], [-.35, .35], [.35, -.35], [-.35, -.35]].map(([a, b]) => beneath(c.x + a * (box.max.x - box.min.x), c.y, c.z + b * (box.max.z - box.min.z), m => under(m, o)))) - (c.y - box.min.y); if (box.max.y < -.02) say('float', `${o.name || 'thing'} under the floor`, box.max.y); else if (hand > .07 && drop > .05 && !solid.some(m => !under(m, o) && near(m, box)) && !onWall(c, box, m => under(m, o))) say('float', o.name || `thing ${things.indexOf(o)}`, Math.min(hand, drop), c); }
  return out;
}

const other = new THREE.Box3();        // flat neighbours such as walls and boards carry what touches them
const near = (m, b) => { if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); other.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld); const s = other.getSize(Q); return (Math.max(s.x, s.y, s.z) < 8 || Math.min(s.x, s.y, s.z) < .35) && other.expandByScalar(Math.max(s.x, s.y, s.z) < 8 ? .02 : .15).intersectsBox(b); };
