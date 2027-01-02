// The cast: the lanky hero, Appa, and the laundry, which is the same body with nobody inside it.
// Hands and feet go where they are told and the joints follow, so a pose is a short list of points in metres:
// hip and the four ends [x, y, z] as seen from the feet (x to the person's left, z forward), turns in radians.
import * as THREE from 'three';
import { tone, glow, group, mesh, slab, rod, ring, ball, V, TAU, rng } from './kit.js';
import { clamp, mix, lerp3 } from './moves.js';
import { Life, blink, dart } from './life.js';
import { skinOf, clothOf } from './cloth.js';

const SPEAKS = { hero: 'hero', appa: 'appa', laundry: 'monster', friend: 'friend', amma: 'amma', police: 'police', traffic: 'police', manager: 'manager', speaker: 'hero', thangachi: 'thangachi', uncle: 'uncle', barber: 'uncle', divya: 'divya', paati: 'paati', seller: 'seller', mama: 'mama' };        // the names in cues/<episode>.json
export const cast = [];                // everybody on this set

const canvas = (w, h, draw) => { const c = Object.assign(document.createElement('canvas'), { width: w, height: h }); draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; };
const checks = (base, a, b) => canvas(128, 128, (g, w) => { g.fillStyle = base; g.fillRect(0, 0, w, w); g.fillStyle = a; g.globalAlpha = .55; g.fillRect(0, 0, 44, w); g.fillRect(0, 0, w, 44); g.globalAlpha = .9; g.fillStyle = b; g.fillRect(78, 0, 7, w); g.fillRect(0, 78, w, 7); });
const lathe = (profile, material) => mesh(new THREE.LatheGeometry((profile[0][1] > profile.at(-1)[1] ? [...profile].reverse() : profile).map(p => new THREE.Vector2(...p)), 40), material);
const DOWN = V(0, -1, 0);

export const LOOKS = {
  hero: { skin: 0xa8683c, shirt: 0xc2263c, sleeve: 0xc2263c, bare: true, leg: 'lungi', hair: 'mop', slippers: 0x2f7de0 },
  appa: { skin: 0x9a5e36, shirt: 0xdedacd, sleeve: null, bare: true, leg: 'veshti', hair: 'bald', slippers: 0x6b4a2c, wide: 1.28, belly: true, moustache: true, glasses: true },
  friend: { skin: 0x7d4a2a, shirt: 0x1f9e96, sleeve: 0x1f9e96, bare: true, leg: 'lungi', hair: 'mop', slippers: 0xd8a12a, wide: 1.12 },
  amma: { skin: 0xa3663b, shirt: 0x8e1f4f, sleeve: 0x8e1f4f, bare: true, leg: 'veshti', drape: 0x1f8a5b, hair: 'bun', slippers: 0x7a2f1d, wide: 1.08, pallu: true },
  police: { skin: 0x8f5734, shirt: 0xb08d57, sleeve: 0xb08d57, bare: true, leg: 'jeans', trousers: 0x8a6d42, hair: 'bald', slippers: 0x2a1c14, wide: 1.2, belly: true, moustache: true, cap: true },
  traffic: { skin: 0x9a6238, shirt: 0xeae4d2, sleeve: 0xeae4d2, bare: true, leg: 'jeans', trousers: 0x8a6d42, hair: 'bald', slippers: 0x2a1c14, wide: 1.06, moustache: true, cap: true },        // the slim one in white, from the traffic branch
  speaker: { skin: 0xa8683c, shirt: 0x23376e, sleeve: 0x23376e, bare: true, leg: 'lungi', hair: 'mop', slippers: 0x2f7de0, tie: 0xd8221e },        // Bala dressed for the camera, from the waist up
  manager: { skin: 0xb07a4e, shirt: 0xbfd6ee, sleeve: 0xbfd6ee, bare: true, leg: 'jeans', trousers: 0x2a2f3a, hair: 'mop', slippers: 0x1c1613, wide: 1.1, glasses: true, tie: 0x7a1f3a },
  thangachi: { skin: 0xb0723f, shirt: 0xf4f1e8, sleeve: 0xf4f1e8, bare: true, leg: 'skirt', trousers: 0x24427c, hair: 'plaits', slippers: 0xd8226a, size: .8, tie: 0x24427c },
  divya: { skin: 0xb97d4e, shirt: 0xe9a02c, sleeve: 0xe9a02c, bare: true, leg: 'jeans', trousers: 0x2c4a7a, hair: 'long', slippers: 0xd8226a, size: .97, wide: .94 },
  uncle: { skin: 0x8a5532, shirt: 0x9db7a4, sleeve: 0x9db7a4, bare: true, leg: 'jeans', trousers: 0x4a4038, hair: 'bald', slippers: 0x2a1c14, wide: 1.18, belly: true, moustache: true, glasses: true },
  mama: { skin: 0xa8683c, shirt: 0xf08a24, sleeve: 0xf08a24, bare: true, leg: 'jeans', trousers: 0x2f4a63, hair: 'bald', slippers: 0x2a1c14, wide: 1.1, belly: true, moustache: true },        // Amma's brother: orange shirt, no spectacles; he looks like nobody real
  seller: { skin: 0xb5794a, shirt: 0xf3f4f6, sleeve: 0xf3f4f6, bare: true, leg: 'jeans', trousers: 0x1f2a4a, hair: 'mop', slippers: 0x1c1613, wide: .95, size: .98, glasses: true, tie: 0x1f6fa8 },
  barber: { skin: 0xb5794a, shirt: 0x2f6f9e, sleeve: 0x2f6f9e, bare: true, leg: 'jeans', trousers: 0x4a4038, hair: 'bald', slippers: 0x2a1c14, wide: 1.12, belly: true, whiskers: true },        // not a second Appa: no spectacles, white twirled whiskers
  paati: { skin: 0x9a6238, shirt: 0xd9b36a, sleeve: 0xd9b36a, bare: true, leg: 'veshti', drape: 0x7c1a34, hair: 'bun', hairColor: 0xe9e6df, slippers: 0x5a2f1d, size: .8, pallu: true },        // 78, and stands a little bent: lean her chest in the pose
  laundry: { skin: null, shirt: 0x4b4f63, sleeve: 0x4b4f63, bare: false, leg: 'jeans', hair: 'hood' },
};
export const FACES = {                 // eye size, pupil size, lids 0 open to 1 shut, brow height and tilt (+ is angry), mouth: width, opening, smile
  calm: [1, 1, .22, 0, 0, .8, 0, .5], focused: [.95, .85, .42, -.03, .5, .7, 0, -.25], deadpan: [.95, .8, .55, 0, .06, .7, 0, -.02], panicked: [1.55, .42, 0, .1, -.45, .85, 1, -.4],
  horrified: [1.75, .3, 0, .13, -.55, .5, .25, -.8], relieved: [1, 1, .6, .05, -.3, 1.1, 0, 1], smug: [1, .9, .5, .02, .2, 1.05, 0, .9], bliss: [1, 1, .97, .06, -.25, 1.15, 0, 1], angry: [1.15, .6, .3, -.05, .75, .95, .5, -.8],
};

class Limb {                           // two segments and an end, placed by their target
  constructor(body, a, b, parts) { Object.assign(this, { a, b, up: parts.up, low: parts.low, end: parts.end }); body.add(parts.up, parts.low, parts.end); }
  set(root, target, pole, turn) {
    const d = target.clone().sub(root), far = d.length() || 1e-4, dir = d.divideScalar(far), grow = Math.max(1, far / (this.a + this.b) * 1.001), a = this.a * grow, b = this.b * grow, c = clamp((a * a + far * far - b * b) / (2 * a * far), -1, 1);
    const side = pole.clone().addScaledVector(dir, -pole.dot(dir)).normalize(), elbow = root.clone().addScaledVector(dir, a * c).addScaledVector(side, a * Math.sqrt(1 - c * c));
    for (const [seg, from, to] of [[this.up, root, elbow], [this.low, elbow, target]]) { seg.position.copy(from); seg.quaternion.setFromUnitVectors(DOWN, to.clone().sub(from).normalize()); seg.scale.y = grow; }
    this.end.position.copy(target); if (turn) this.end.rotation.set(...turn); else this.end.quaternion.copy(this.low.quaternion);
  }
}
// `muscle` swells a limb in its upper half, the way an arm or a calf does.
const sleeve = (r0, r1, len, material, over = .02, muscle = 0) => { const g = new THREE.CapsuleGeometry(1, 1, 8, 18), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = clamp((y + .5)), r = mix(r1, r0, k) * (1 + muscle * Math.sin(Math.PI * k ** 1.5)); p.setXYZ(i, p.getX(i) * r, y > .5 ? (y - .5) * r0 : y < -.5 ? -len + (y + .5) * r1 : (y - .5) * len, p.getZ(i) * r); } g.computeVertexNormals(); return mesh(g, material, [0, over, 0]); };

// An empty sleeve or trouser leg: open at the bottom, dark inside.
const hollow = (r0, r1, len, color) => { const m = clothOf(color, { side: THREE.DoubleSide }), hem = ring(r1, .012, m, [0, -len, 0], [Math.PI / 2, 0, 0]), dark = mesh(new THREE.CircleGeometry(r1 * .98, 20), new THREE.MeshBasicMaterial({ color: 0x07070c, side: THREE.DoubleSide }), [0, -len + .02, 0], [Math.PI / 2, 0, 0]); return group(lathe([[.001, r0 * .9], [r0 * .7, r0 * .65], [r0, 0], [mix(r0, r1, .5) * .95, -len * .5], [r1, -len]], m), hem, dark); };
// Palm, thumb and four fingers with two joints each, from the forefinger to the little one. At rest they hang a little curled.
const REST = i => -.16 - .09 * i;
function hand(skin) {
  const s = skinOf(skin), nail = tone(0xe2b295, .35), g = group(slab(.112, .1, .046, s, [.002, -.045, 0], undefined, .022), ball(.043, s, [0, -.004, 0]), mesh(new THREE.SphereGeometry(.03, 16, 12), s, [.036, -.035, .014])), bone = (radius, long) => mesh(new THREE.CapsuleGeometry(radius, long, 6, 12), s, [0, -long / 2, 0]);
  const fingers = [[.042, .04, .0165], [.014, .046, .0172], [-.014, .042, .0165], [-.04, .032, .0148]].map(([x, long, radius], i) => { const tip = group(bone(radius * .95, long * .8), mesh(new THREE.SphereGeometry(radius * .62, 10, 8), nail, [0, -long * .8, -radius * .62])), q = group(bone(radius, long), tip); tip.position.y = -long; tip.rotation.x = -.22; q.position.set(x, -.088 + (i === 3 ? .008 : 0), .002); q.rotation.set(REST(i), 0, (i - 1.5) * -.05); q.tip = tip; g.add(q); return q; });
  const end = group(bone(.0175, .03)), thumb = group(bone(.0195, .036), end); end.position.y = -.036; end.rotation.z = -.35; thumb.position.set(.05, -.03, .012); thumb.rotation.set(-.25, 0, .75); g.add(thumb); g.fingers = fingers; return g;
}
export function chappal(color = 0x2f7de0) { const g = group(slab(.13, .3, .035, tone(color, .6), [0, .018, .045], [Math.PI / 2, 0, 0], .055), slab(.115, .285, .012, tone(0xf3f1ea, .7), [0, .04, .045], [Math.PI / 2, 0, 0], .05)); const strap = tone(color, .5); for (const x of [-1, 1]) g.add(mesh(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(V(0, .045, .15), V(x * .055, .115, .09), V(x * .055, .04, -.01)), 12, .011, 8), strap)); return g; }

function head(look) {
  const g = group(), s = look.skin ? skinOf(look.skin) : tone(0x4b4f63, .6);
  if (look.hair === 'hood') {
    const cloth = clothOf(look.shirt, { side: THREE.DoubleSide }), hood = lathe([[.001, -.33], [.13, -.31], [.24, -.21], [.292, -.05], [.288, .08], [.252, .17], [.236, .185], [.222, .17], [.232, .1], [.236, 0]], cloth); hood.geometry.rotateX(Math.PI / 2); { const q = hood.geometry.attributes.position; for (let i = 0; i < q.count; i++) { const y = q.getY(i), z = q.getZ(i); q.setY(i, y * 1.13 + (y > 0 ? y * y * .55 * clamp(.3 - z * 1.2) : 0)); } hood.geometry.computeVertexNormals(); }
    const hole = mesh(new THREE.CircleGeometry(.236, 32), new THREE.MeshBasicMaterial({ color: 0x030306 }), [0, 0, .02]); hole.scale.y = 1.13; hole.castShadow = false; g.add(hood, hole);
    const eyes = [-1, 1].map(x => { const e = mesh(new THREE.SphereGeometry(.042, 18, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(0xff0808).multiplyScalar(1.4), toneMapped: false }), [x * .092, .025, .2], [0, 0, x * .42]); e.scale.set(1.35, .62, .5); e.castShadow = false; g.add(e); return e; }), lamp = new THREE.PointLight(0xff2020, 0, 2.2); lamp.position.set(0, 0, .4); g.add(lamp);
    const strings = [-1, 1].map(x => { const q = group(rod(.009, .2, tone(0xe8e6df, .6), [0, -.1, 0], undefined, 8), rod(.014, .035, tone(0xe8e6df, .6), [0, -.21, 0], undefined, 8)); q.position.set(x * .085, -.23, .185); q.rotation.set(.12, 0, x * .06); g.add(q); return q; });
    return { g, sway: (x, z) => { strings.forEach(q => { q.rotation.x -= x * 1.1; q.rotation.z -= z * 1.1; }); }, glow: k => { eyes.forEach(e => { e.visible = k > .02; e.scale.set(1.35 * k, .62 * k, .5); }); lamp.intensity = k * .7; }, face: () => {}, eyes: () => {} };
  }
  const skull = mesh(new THREE.SphereGeometry(.27, 36, 28), s); { const q = skull.geometry.attributes.position; for (let i = 0; i < q.count; i++) { const y = q.getY(i) / .27, low = Math.max(0, -y); q.setXYZ(i, q.getX(i) * (.97 + .16 * low * (1 - low * .6)), q.getY(i) * 1.04, q.getZ(i) * (.94 + .14 * low * (1 - low * .5))); } skull.geometry.computeVertexNormals(); } g.add(skull, mesh(new THREE.SphereGeometry(.043, 16, 12), s, [0, -.05, .275])); for (const x of [-1, 1]) { const e = ball(.062, s, [x * .262, -.02, -.01]); e.scale.x = .5; g.add(e); }
  const tufts = [], tuft = (geo, at, turn, h) => { geo.translate(0, h / 2, 0); const m = mesh(geo, dark, at, turn); m.position.addScaledVector(V(0, 1, 0).applyEuler(m.rotation), -h / 2); m.userData.turn = m.quaternion.clone(); tufts.push(m); g.add(m); }, dark = tone(look.hairColor ?? 0x14100f, .5), grey = tone(0x3a3634, .7), r = rng(12);
  if (look.hair === 'mop') { const cap = mesh(new THREE.SphereGeometry(.287, 32, 20, 0, TAU, 0, Math.PI * .5), dark, [0, .06, -.035], [-.62, 0, 0]); g.add(cap); for (let i = 0; i < 22; i++) { const a = i / 22 * TAU * 2.6, d = .06 + .19 * (i / 22), at = [Math.cos(a) * d, .29 - d * .42 + r() * .02, Math.sin(a) * d - .02]; tuft(new THREE.ConeGeometry(.066, .2, 9), at, [Math.sin(a) * 1.0 + (r() - .5) * .5 + .35, 0, -Math.cos(a) * 1.0 + (r() - .5) * .5], .2); } for (let i = 0; i < 5; i++) tuft(new THREE.ConeGeometry(.055, .17, 9), [(i - 2) * .075, .262 + (i % 2) * .02, .17 - Math.abs(i - 2) * .018], [1.95, 0, (i - 2) * -.22], .17); }
  else if (look.hair === 'bun') {
    const cap = mesh(new THREE.SphereGeometry(.288, 32, 20, 0, TAU, 0, Math.PI * .5), dark, [0, .05, -.03], [-.5, 0, 0]), knot = mesh(new THREE.SphereGeometry(.13, 22, 16), dark, [0, .03, -.33]); knot.scale.z = .8; g.add(cap, knot, mesh(new THREE.SphereGeometry(.024, 14, 10), tone(0xc4161c, .5), [0, .135, .262]));
    for (let i = 0; i < 13; i++) { const a = i / 12 * Math.PI; g.add(ball(.032, tone(0xfffdf0, .8), [Math.cos(a) * .165, .06 + Math.sin(a) * .15, -.29])); } for (const x of [-1, 1]) g.add(ball(.03, tone(0xe0a92a, .25, .8), [x * .278, -.1, .0]));       // jasmine, and the good earrings
  }
  else if (look.hair === 'long') {
    const cap = mesh(new THREE.SphereGeometry(.288, 32, 20, 0, TAU, 0, Math.PI * .5), dark, [0, .05, -.03], [-.5, 0, 0]), back = mesh(new THREE.SphereGeometry(.27, 28, 20), dark, [0, -.17, -.12]); back.scale.set(.98, 1.35, .62); g.add(cap, back, ball(.013, tone(0x9a1030, .4), [0, .125, .268]));
    for (const x of [-1, 1]) { const lock = mesh(new THREE.CapsuleGeometry(.045, .3, 8, 16), dark, [x * .262, -.13, .02], [.08, 0, x * .1]); g.add(lock, ring(.03, .006, tone(0xe0a92a, .25, .8), [x * .285, -.14, .09], [0, .4, 0])); }
  }
  else if (look.hair === 'plaits') {
    const cap = mesh(new THREE.SphereGeometry(.286, 32, 20, 0, TAU, 0, Math.PI * .5), dark, [0, .05, -.03], [-.52, 0, 0]), red = tone(0xe0182c, .5); g.add(cap, ball(.014, tone(0x8a0f2a, .4), [0, .13, .268]));
    for (const x of [-1, 1]) { for (let i = 0; i < 6; i++) g.add(ball(.052 - i * .004, dark, [x * (.285 + .03 * Math.sin(i * .6)), -.03 - i * .062, -.07])); for (const y of [.03, -.36]) for (const k of [-1, 1]) { const loop = ball(.05, red, [x * .305 + k * .045, y, -.05]); loop.scale.set(1.1, .7, .45); loop.rotation.z = k * .5; g.add(loop); } g.add(ball(.026, tone(0xf6b8a0, .7), [x * .165, -.11, .205])); }        // ribbons, and cheeks that ask for nothing
  }
  else for (let i = 0; i < 17; i++) for (const y of [.03, -.05]) { const a = Math.PI * (.03 - i / 16 * 1.06), b = ball(.062, grey, [Math.cos(a) * .228, y, Math.sin(a) * .22 - .015]); g.add(b); }
  const eyes = [-1, 1].map(x => {
    const e = group(), white = mesh(new THREE.SphereGeometry(.088, 26, 20), tone(0xffffff, .25, 0, { emissive: 0xffffff, emissiveIntensity: .12 })), pupil = mesh(new THREE.SphereGeometry(.047, 18, 14), tone(0x0b0808, .15), [0, 0, 0]), shine = ball(.013, glow(0xffffff, 1.5), [.016, .018, .024]), look3 = group(pupil, shine); look3.position.z = .066; white.scale.z = .8; pupil.scale.z = .6; white.castShadow = pupil.castShadow = false;
    const lid = mesh(new THREE.SphereGeometry(.099, 28, 16, 0, TAU, 0, Math.PI / 2), s); lid.scale.z = .97; const under = mesh(new THREE.SphereGeometry(.097, 28, 16, 0, TAU, Math.PI / 2, Math.PI / 2), s); under.scale.z = .95; e.add(white, look3, lid, under); e.position.set(x * .105, .035, .2); g.add(e);
    const brow = slab(.15, .036, .04, look.hair === 'bald' ? grey : dark, [x * .11, .165, .262], undefined, .017); g.add(brow); return { e, look3, pupil, lid, under, brow, x };
  });
  const inside = mesh(new THREE.SphereGeometry(.07, 22, 16), new THREE.MeshBasicMaterial({ color: 0x3a0a0c }), [0, -.185, .2]), teeth = slab(.09, .02, .02, tone(0xffffff, .3), [0, -.155, .245], undefined, .008), tongue = mesh(new THREE.SphereGeometry(.036, 14, 10), tone(0xd8524e, .5), [0, -.215, .235]), line = new THREE.Mesh(new THREE.BufferGeometry(), tone(0x3a1512, .6)); tongue.scale.y = .5; g.add(inside, teeth, tongue, line); let bend = null;
  const specs = [], worn = group();
  if (look.moustache) { for (const x of [-1, 1]) { const m = mesh(new THREE.CapsuleGeometry(.032, .09, 6, 14), dark, [x * .062, -.115, .258], [0, x * .35, x * 1.32]); g.add(m); } }
  if (look.whiskers) for (const x of [-1, 1]) { const white = tone(0xf1efe8, .8); g.add(mesh(new THREE.CapsuleGeometry(.03, .1, 6, 14), white, [x * .06, -.112, .262], [0, x * .35, x * 1.35]), mesh(new THREE.CapsuleGeometry(.022, .07, 6, 14), white, [x * .155, -.088, .235], [0, x * .5, x * -.75])); }
  if (look.glasses) { const wire = tone(0x1b1b20, .4, .5); g.add(worn); for (const x of [-1, 1]) { const lens = mesh(new THREE.CircleGeometry(.1, 32), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0 }), [x * .115, .03, .298]); lens.castShadow = false; specs.push(lens); worn.add(ring(.104, .011, wire, [x * .115, .03, .295]), lens, rod(.007, .24, wire, [x * .235, .04, .18], [Math.PI / 2, 0, 0], 8)); } worn.add(rod(.008, .05, wire, [0, .04, .3], [0, 0, Math.PI / 2], 8)); }
  if (look.cap) { const khaki = tone(0x9c7a48, .85), peak = mesh(new THREE.CylinderGeometry(.2, .22, .022, 32, 1, false, -Math.PI / 2, Math.PI), tone(0x1b1613, .3), [0, .2, .13], [.28, 0, 0]); g.add(mesh(new THREE.CylinderGeometry(.268, .272, .1, 40), tone(0x4a2a1a, .5), [0, .235, -.02]), mesh(new THREE.CylinderGeometry(.35, .275, .12, 40), khaki, [0, .335, -.02]), mesh(new THREE.SphereGeometry(.35, 36, 12, 0, TAU, 0, Math.PI / 2), khaki, [0, .39, -.02]), peak, ball(.03, tone(0xe6c04a, .25, .8), [0, .3, .3])); g.children.at(-3).scale.y = .18; }
  const now = { f: FACES.calm };
  return { g, now, worn,
    sway(x, z, y = 0) { for (const m of tufts) m.quaternion.copy(m.userData.turn).premultiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(x, 0, z))); for (const m of tufts) m.scale.y = 1 + y * .5; },
    face(f) { const [size, pupil, lid, by, tilt, mw, open, smile] = now.f = f; for (const q of eyes) { q.e.scale.setScalar(size); q.look3.scale.setScalar(pupil); q.lid.rotation.x = mix(-1.15, .3, lid); q.lid.visible = lid > .03; q.under.rotation.x = mix(.9, .28, lid); q.under.visible = lid > .03; q.look3.visible = lid < .85; q.brow.position.y = .165 + by + (size - 1) * .075; q.brow.position.z = .262 + (size - 1) * .02; q.brow.rotation.z = q.x * tilt; }
      const isOpen = open > .08; inside.visible = teeth.visible = tongue.visible = isOpen; line.visible = !isOpen; inside.scale.set(mw * 1.1, .25 + open * 1.05, .72); inside.position.y = -.17 - open * .035; teeth.scale.x = mw * 1.15; teeth.position.y = -.17 + open * .025; tongue.position.y = -.18 - open * .075; tongue.scale.x = mw;
      if (!isOpen) { const key = `${mw.toFixed(2)},${smile.toFixed(2)}`; if (key !== bend) { bend = key; const w = .072 * mw; line.geometry.dispose(); line.geometry = new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(V(-w, -.175 + smile * .022, .222), V(0, -.175 - smile * .034, .258), V(w, -.175 + smile * .022, .222)), 14, .0105, 8); } } },
    eyes(x, y, cross = 0) { for (const q of eyes) { q.look3.position.x = x * .042 - q.x * cross * .034; q.look3.position.y = y * .038; } }, specs(color, k) { for (const l of specs) { l.material.color.set(color).multiplyScalar(1 + k); l.material.opacity = k; } }, glow: () => {} };
}

export const STAND = { hip: [0, .8, 0], hipR: [0, 0, 0], chest: [.02, 0, 0], head: [0, 0, 0], lh: [.31, .74, .06], rh: [-.31, .74, .06], lf: [.11, 0, 0], rf: [-.11, 0, 0], le: [.6, -.1, -1], re: [-.6, -.1, -1], lk: [.15, 0, 1], rk: [-.15, 0, 1] };
const REACH = .54 * 1.08;              // an arm in a pose ends where an arm ends; only a hand that holds a point of the room may be pulled further
export const blend = (a, b, k) => { const o = {}; for (const key of Object.keys(STAND)) o[key] = lerp3(a[key] ?? STAND[key], b[key] ?? STAND[key], k); return o; };
export const mixFace = (a, b, k) => lerp3(FACES[a], FACES[b], k);

export function person(kind) {
  const look = LOOKS[kind], wide = look.wide ?? 1, root = group(), body = group(), fit = group(body), hips = group(), chest = group(), shirt = clothOf(look.shirt), skin = look.skin ? skinOf(look.skin) : shirt, H = head(look), neck = group(H.g), empty = kind === 'laundry';
  fit.scale.setScalar(look.size ?? 1); root.add(fit); body.add(hips, chest); chest.add(neck); neck.position.y = .5; H.g.position.y = .27; if (!empty) chest.add(rod(.072, .14, skin, [0, .5, 0]));
  const torso = lathe([[.001, -.1], [.15, -.1], [.178, -.05], [.172, .12], [.186, .3], [.17, .41], [.1, .48], [.001, .5]].map(([x, y]) => [x * wide * (look.belly && y > -.05 && y < .25 ? 1.12 : 1), y]), shirt); torso.scale.z = look.belly ? 1.02 : .8; chest.add(torso);
  if (look.pallu) { const m = clothOf(look.drape, { side: THREE.DoubleSide }), over = new THREE.CatmullRomCurve3([V(-.2, -.08, .1), V(-.08, .1, .185), V(.08, .3, .185), V(.17, .45, .08), V(.17, .47, -.06), V(.17, .3, -.2), V(.17, 0, -.24), V(.16, -.35, -.27)]), n = 40, geo = new THREE.PlaneGeometry(1, 1, 6, n), q = geo.attributes.position; for (let i = 0; i < q.count; i++) { const u = .5 - q.getY(i), c = over.getPoint(clamp(u)), d = over.getTangent(clamp(u)), side = V(1, 0, 0).addScaledVector(d, -d.x).normalize(), w = q.getX(i) * mix(.26, .2, u); q.setXYZ(i, c.x + side.x * w, c.y + side.y * w, c.z + side.z * w + .012 * Math.sin(q.getX(i) * 20)); } geo.computeVertexNormals(); chest.add(mesh(geo, m)); }
  if (look.tie) { const silk = tone(look.tie, .45), white = tone(0xf7f5ee, .8); chest.add(slab(.1, .17, .03, white, [0, .37, .128], [-.16, 0, 0], .02), slab(.05, .05, .04, silk, [0, .42, .14], [-.16, 0, 0], .015), slab(.062, .32, .022, silk, [0, .24, .152], [-.02, 0, 0], .012)); }
  if (look.belly) for (const x of [-1, 1]) chest.add(ball(look.sleeve === null ? .1 : .108, look.sleeve === null ? skin : shirt, [x * .2, .4, 0]));          // bare shoulders only with a vest
  if (empty) { const pocket = slab(.24, .13, .03, tone(0x3c4052, .9), [0, .06, .145], [-.05, 0, 0], .03); chest.add(pocket); chest.add(ring(.158, .026, shirt, [0, -.09, 0], [Math.PI / 2, 0, 0])); torso.scale.z = .82; }
  else if (kind === 'hero') chest.add(ring(.088, .014, tone(0xf2d14a, .7), [0, .475, 0], [Math.PI / 2 - .1, 0, 0]));
  const legs = {}, arms = {}, slip = {}, tucked = [];
  for (const [side, x] of [['l', 1], ['r', -1]]) {
    const armR = empty ? .072 : .057, swell = empty ? 0 : .16, cloth = look.sleeve === null ? skin : clothOf(look.sleeve), up = group(sleeve(armR * 1.02, armR * .9, .27, look.bare ? skin : cloth, .02, swell)), low = group(empty ? hollow(armR * .97, armR * .86, .3, look.sleeve) : sleeve(armR * .95, look.bare ? armR * .72 : armR * 1.02, .26, look.bare ? skin : cloth, .02, look.bare ? swell * 1.4 : 0)); if (look.bare && look.sleeve !== null) up.add(sleeve(.084, .09, .15, cloth, .015), ring(.0905, .0075, cloth, [0, -.148, 0], [Math.PI / 2, 0, 0]));
    let end; if (empty) end = group(); else end = hand(look.skin); if (x < 0 && !empty) end.scale.x = -1;
    arms[side] = new Limb(body, .27, .27, { up, low, end });
    const denim = clothOf(look.trousers ?? 0x2f4e7e), lm = look.leg === 'jeans' ? denim : skin, lu = group(sleeve(look.leg === 'jeans' ? .1 : .088, look.leg === 'jeans' ? .085 : .066, .37, lm, .02, look.leg === 'jeans' ? 0 : .1)), ll = group(empty ? hollow(.088, .1, .37, 0x2f4e7e) : look.leg === 'jeans' ? sleeve(.082, .072, .35, lm) : sleeve(.064, .043, .35, lm, .02, .34)), foot = group(); foot.end = true;
    if (look.leg === 'lungi') { const m = new THREE.MeshStandardMaterial({ map: checks('#2456b8', '#16357e', '#f4f1e6'), roughness: .85, side: THREE.DoubleSide }); m.map.repeat.set(3, 1.4); lu.add(lathe([[.001, .05], [.09, .045], [.118, 0], [.128, -.12], [.142, -.25], [.13, -.252]], m)); }
    if (look.leg === 'veshti') { const bare = [...lu.children, ...ll.children], thigh = group(lathe([[.001, .05], [.095, .045], [.118, 0], [.118, -.12], [.114, -.36], [.104, -.362]], clothOf(look.drape ?? 0xdcd6c4, { side: THREE.DoubleSide })), ring(.114, .009, tone(0xc89a2a, .5, .3), [0, -.35, 0], [Math.PI / 2, 0, 0])); lu.add(thigh); tucked.push(thigh, ...bare); }          // knees must not poke through the long cloth: see fold()
    if (!empty) { const f = mesh(new THREE.SphereGeometry(.062, 18, 12), skin, [0, .055, .05]); f.scale.set(.88, .6, 1.5); foot.add(f, mesh(new THREE.SphereGeometry(.046, 16, 12), skin, [0, .085, -.012]), mesh(new THREE.SphereGeometry(.043, 16, 12), skin, [0, .055, -.045])); const toes = [[.034, .021, .142], [.008, .0165, .15], [-.014, .0155, .145], [-.034, .0145, .134], [-.052, .013, .118]].map(([tx, radius, tz]) => { const toe = mesh(new THREE.SphereGeometry(radius, 12, 10), skin, [-x * tx, .05, tz]); toe.scale.z = 1.35; return toe; }); foot.add(...toes); slip[side] = chappal(look.slippers); foot.add(slip[side]); if (look.cap) { const boot = mesh(new THREE.SphereGeometry(.075, 22, 16), tone(0x2a1710, .3), [0, .05, .05]), shaft = rod(.062, .16, tone(0x2a1710, .35), [0, .11, -.01]); boot.scale.set(.95, .72, 1.75); slip[side].visible = f.visible = false; toes.forEach(q => { q.visible = false; }); foot.add(boot, shaft); } }
    legs[side] = new Limb(body, .38, .36, { up: lu, low: ll, end: foot });
  }
  const flap = group(), drape = group(); hips.add(drape);
  if (look.leg === 'lungi') { const m = new THREE.MeshStandardMaterial({ map: checks('#2456b8', '#16357e', '#f4f1e6'), roughness: .85, side: THREE.DoubleSide }); m.map.repeat.set(4, 1); hips.add(lathe([[.17, .09], [.182, .05], [.19, -.02], [.17, -.09], [.09, -.14], [.001, -.15]], m), mesh(new THREE.TorusGeometry(.178, .026, 10, 36), m, [0, .085, 0], [Math.PI / 2, 0, 0])); const p = slab(.17, .27, .016, m, [0, -.13, 0], undefined, .02); flap.add(p); flap.position.set(.03, .06, .185); hips.add(flap); hips.scale.z = .9; }
  let cloth = null; if (look.leg === 'veshti') { cloth = lathe([[.001, .1], [.215, .1], [.25, 0], [.262, -.2], [.27, -.45], [.285, -.72], [.27, -.73]], clothOf(look.drape ?? 0xdcd6c4, { side: THREE.DoubleSide })); drape.add(cloth, mesh(new THREE.TorusGeometry(.222, .022, 10, 36), tone(look.drape ?? 0xdcd6c4, .9), [0, .09, 0], [Math.PI / 2, 0, 0]), ring(.284, .014, tone(0xc89a2a, .5, .3), [0, -.7, 0], [Math.PI / 2, 0, 0]), slab(.03, .74, .012, tone(0xc89a2a, .5, .3), [.09, -.33, .27], [-.03, 0, 0], .005)); }
  if (look.leg === 'veshti') { const m = clothOf(look.drape ?? 0xdcd6c4, { side: THREE.DoubleSide }), short = group(lathe([[.001, .1], [.205, .1], [.222, 0], [.2, -.1], [.11, -.16], [.001, -.17]], m), mesh(new THREE.TorusGeometry(.214, .03, 10, 36), m, [0, .085, 0], [Math.PI / 2, 0, 0]), slab(.2, .15, .02, m, [0, .0, .215], [.1, 0, 0], .02)); hips.add(short); tucked.push(short); }
  for (const m of tucked) m.visible = false;
  // Seated, the veshti is no longer a tube: it lies over both thighs, falls from the knees, and the hips keep their own piece.
  const lap = [], shins = cloth ? ['l', 'r'].flatMap(side => [...legs[side].low.children]) : []; if (cloth) { const m = clothOf(look.drape ?? 0xdcd6c4, { side: THREE.DoubleSide }), gold = tone(0xc89a2a, .5, .3); for (const side of ['l', 'r']) { const thigh = lathe([[.001, .08], [.14, .06], [.168, 0], [.172, -.2], [.168, -.36], [.12, -.43], [.001, -.45]], m), shin = group(lathe([[.001, .1], [.12, .07], [.162, 0], [.165, -.14], [.175, -.27], [.165, -.275]], m), ring(.174, .011, gold, [0, -.262, 0], [Math.PI / 2, 0, 0])); legs[side].up.add(thigh); legs[side].low.add(shin); lap.push(thigh, shin); } const seat = group(lathe([[.001, .1], [.215, .1], [.235, 0], [.22, -.1], [.12, -.15], [.001, -.16]], m), mesh(new THREE.TorusGeometry(.222, .022, 10, 36), tone(look.drape ?? 0xdcd6c4, .9), [0, .09, 0], [Math.PI / 2, 0, 0])); hips.add(seat); lap.push(seat); }
  if (look.leg === 'skirt') { const m = clothOf(look.trousers, { side: THREE.DoubleSide }), folds = lathe([[.001, .11], [.165, .1], [.2, 0], [.25, -.18], [.31, -.4], [.3, -.41]], m), q = folds.geometry.attributes.position; for (let i = 0; i < q.count; i++) { const a = Math.atan2(q.getZ(i), q.getX(i)), k = 1 + .05 * Math.sin(a * 14) * clamp(-q.getY(i) * 3); q.setX(i, q.getX(i) * k); q.setZ(i, q.getZ(i) * k); } folds.geometry.computeVertexNormals(); drape.add(folds); }
  if (look.leg === 'jeans') hips.add(lathe([[.001, .1], [.17, .09], [.18, 0], [.15, -.1], [.001, -.14]], clothOf(look.trousers ?? 0x2f4e7e)));
  const depth = torso.scale.z, seed = cast.length * .37 + .15;
  const self = {
    root, body, chest, neck, hips, cloth: drape, belly: look.belly ? torso : null, clock: 0, talk: null, voice: SPEAKS[kind], head: H, legs, arms, slip, flap,
    at(x, y, z, turn = 0) { root.position.set(x, y, z); root.rotation.set(0, turn, 0); return self; },
    glow(k) { H.glow(k * (self.talk === null ? 1 : .8 + .45 * self.talk)); return self; },          // the washing has no mouth: its eyes speak
    fold(on = true) { if (tucked.length) { self.folded = on; drape.visible = !on; for (const m of tucked) m.visible = on; } return self; },          // a veshti tucked up to the knees: for sitting, riding and pushing
    squash(sy) { body.scale.set(1 / Math.sqrt(sy), sy, 1 / Math.sqrt(sy)); return self; },
    show(part = 'all') { for (const o of body.children) o.visible = part === 'all'; chest.visible = true; for (const o of chest.children) o.visible = part === 'all' || o === neck; return self; },
    // `more` can turn hands and feet: {lhR, rhR, lfR, rfR}; a hand target given as a Vector3 is a point of the room.
    pose(p, more = {}) {
      const q = { ...STAND, ...p }; hips.position.set(...q.hip); hips.rotation.set(...q.hipR); chest.position.set(...q.hip).add(V(0, .1, 0).applyEuler(hips.rotation)); chest.rotation.set(q.hipR[0] + q.chest[0], q.hipR[1] + q.chest[1], q.hipR[2] + q.chest[2]); neck.rotation.set(...q.head);
      root.updateWorldMatrix(true, true); const place = v => v.isVector3 ? body.worldToLocal(v.clone()) : V(...v);
      for (const [s, x] of [['l', 1], ['r', -1]]) { const sh = V(x * .19 * wide, .39, 0).applyEuler(chest.rotation).add(chest.position), hp = V(x * .095, -.05, 0).applyEuler(hips.rotation).add(hips.position); const to = more[`${s}h`] ?? q[`${s}h`], hand = place(to), far = hand.distanceTo(sh); if (!to.isVector3 && far > REACH) hand.sub(sh).multiplyScalar(REACH / far).add(sh); arms[s].set(sh, hand, V(...q[`${s}e`]), more[`${s}hR`]); const foot = V(...q[`${s}f`]); legs[s].set(hp, foot.clone().add(V(0, .06, 0)), V(...q[`${s}k`]), more[`${s}fR`] ?? [0, 0, 0]); legs[s].end.position.copy(foot); }
      if (lap.length && self.folded) for (const o of lap) o.visible = false; else if (lap.length) { const seated = q.hip[1] - Math.max(q.lf[1], q.rf[1]) < .72 && Math.min(q.lf[2], q.rf[2]) - q.hip[2] > .28; drape.visible = !seated; for (const o of lap) o.visible = seated; for (const o of shins) o.visible = seated; }          // seated, the ankles show below the hem
      return self;
    },
    face(f, look2 = [0, 0]) { const t = self.clock, q = [...(typeof f === 'string' ? FACES[f] : f)], [dx, dy] = dart(t, seed); if (q[2] < .9 && q[0] < 1.4) q[2] = Math.max(q[2], blink(t, seed)); if (q[0] > 1.4) q[1] *= 1 + .09 * Math.sin(t * 61); if (self.talk !== null) { q[6] = .05 + .58 * self.talk; q[5] = mix(q[5], .72, .5); q[7] *= .6; } else if (q[6] > .15) q[6] *= 1 + .12 * Math.sin(t * 27); H.face(q); H.eyes(look2[0] + dx, look2[1] + dy); const wind = q[0] > 1.4 ? .022 * Math.sin(t * 15) : .012 * Math.sin(t * 3.1 + seed); torso.scale.x = 1 + wind; torso.scale.z = depth * (1 + wind * 1.4); return self; },
    limp(k) { H.g.scale.set(1 - .1 * k, 1 - .42 * k, 1 - .3 * k); H.g.position.y = .27 - .13 * k; chest.scale.set(1 + .08 * k, 1 - .16 * k, 1 - .3 * k); return self; },       // washing, with nobody in it
    point(side, k = 1) { const h = arms[side].end; h.fingers?.forEach((q, i) => { q.rotation.x = mix(REST(i), i ? -1.6 : 0, k); q.tip.rotation.x = mix(-.22, i ? -1.5 : 0, k); }); return self; },
    grip(side, k = 1) { arms[side].end.fingers?.forEach((q, i) => { q.rotation.x = mix(REST(i), -1.15, k); q.tip.rotation.x = mix(-.22, -1.1, k); }); return self; },
  };
  self.pose(STAND); self.face('calm'); H.glow(0); self.life = new Life(self); cast.push(self); return self;
}

// ---- Poses and cycles
export const CROUCH = { hip: [0, .6, -.12], hipR: [.75, 0, 0], chest: [.25, 0, 0], head: [-.85, 0, 0], lh: [.2, .06, .5], rh: [-.2, .06, .5], lf: [.13, .03, .12], rf: [-.13, .1, -.5], lk: [.3, .2, 1], rk: [-.25, -.2, 1] };
export const DIVE = { hip: [0, .9, 0], hipR: [1.45, 0, 0], chest: [-.12, 0, 0], head: [-1.0, 0, 0], lh: [.2, 1.12, 1.12], rh: [-.2, 1.0, 1.14], lf: [.14, .95, -.78], rf: [-.14, .78, -.74], le: [1, .4, 0], re: [-1, .4, 0], lk: [.3, -1, 0], rk: [-.3, -1, 0] };
export const SIT = { hip: [0, .5, 0], hipR: [-.12, 0, 0], chest: [.1, 0, 0], lh: [.3, .55, .25], rh: [-.3, .55, .25], lf: [.13, 0, .42], rf: [-.13, 0, .42] };
export const LIMP = { hip: [0, .53, .02], hipR: [-.12, 0, .05], chest: [.5, 0, .1], head: [.5, .1, .15], lh: [.3, .3, .16], rh: [-.27, .52, .24], lf: [.12, .12, .3], rf: [-.12, .12, .27], le: [1, 0, -.2], re: [-1, 0, -.2] };
export function sprint(t, rate = 3.4) {                       // cartoon run: leaning far forward, feet on big circles, fists pumping
  const a = t * rate * TAU, foot = q => [0, Math.max(.02, .3 + Math.sin(q) * .32), .08 + Math.cos(q) * .5], f = foot(a), g = foot(a + Math.PI), h = Math.cos(a);
  return { hip: [0, .74 + Math.abs(Math.sin(a)) * .09, 0], hipR: [.42, h * .22, 0], chest: [.22, -h * .42, 0], head: [-.55, h * .15, Math.sin(a) * .08], lh: [.3, .98 - h * .1, .16 - h * .44], rh: [-.3, .98 + h * .1, .16 + h * .44], lf: [.1, f[1], f[2]], rf: [-.1, g[1], g[2]], le: [.5, -.7, -.7], re: [-.5, -.7, -.7] };
}
export const sprintFeet = (t, rate = 3.4) => { const a = t * rate * TAU; return { lfR: [.5 - Math.sin(a - .8) * .9, 0, 0], rfR: [.5 + Math.sin(a - .8) * .9, 0, 0] }; };
export const flail = t => ({ hip: [0, .8, 0], hipR: [.2 * Math.sin(t * 5), 0, .3 * Math.sin(t * 4)], chest: [-.2, 0, .3 * Math.sin(t * 6 + 1)], head: [.2 * Math.sin(t * 7), .3 * Math.sin(t * 5), 0], lh: [.55, 1.45 + .2 * Math.sin(t * 17), .15 * Math.cos(t * 17)], rh: [-.55, 1.4 + .2 * Math.sin(t * 16 + 2), .15 * Math.cos(t * 15)], lf: [.22, .12 + .16 * Math.sin(t * 15), .3 * Math.cos(t * 15)], rf: [-.22, .12 - .16 * Math.sin(t * 15), -.3 * Math.cos(t * 15)], le: [1, -.3, 0], re: [-1, -.3, 0] });
export const walk = (t, rate = 1.1, stride = .26) => { const a = t * rate * TAU, h = Math.cos(a), lift = q => Math.max(0, Math.sin(q)) * .12; return { hip: [0, .79 + Math.abs(Math.sin(a)) * .025, 0], hipR: [.04, h * .1, Math.sin(a) * .04], chest: [0, -h * .22, 0], lh: [.31, .76, -h * .26], rh: [-.31, .76, h * .26], lf: [.1, lift(a + Math.PI), h * stride], rf: [-.1, lift(a), -h * stride] }; };
