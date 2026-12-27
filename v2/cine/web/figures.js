// Soldiers, horses and elephants: geometry built in code, animated in the vertex shader, drawn by the thousand.
// Units are metres. Every figure stands on y=0 and faces +z; its left side (the shield side) is +x.
import * as THREE from 'three';
import { JOINTS, CLIPS, DATA } from './moves.js';

// ---------------------------------------------------------------- bones (one id per vertex)
const B = { BODY: 0, HEAD: 1, THIGH_L: 2, THIGH_R: 3, SHIN_L: 4, SHIN_R: 5, ARM_L: 6, ARM_R: 7, CLOTH: 8,
  // mounts
  M_BODY: 9, M_HEAD: 10, FL: 11, FR: 12, BL: 13, BR: 14, FL2: 15, FR2: 16, BL2: 17, BR2: 18, TAIL: 19, TRUNK: 20, EARS: 21, FLAG: 22, EYE: 23, MOUTH: 24, BROW: 25, BROW_MAN: 30, PUPIL: 31,
  UPPER_L: 26, UPPER_R: 27, FORE_R: 28, POLE: 29 };     // upper arms: they follow the shoulder; what hangs on ARM_L and ARM_R also follows the elbow; a pole goes with the hand but stays upright

const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), e3 = new THREE.Euler();

class Builder {
  constructor() { this.pos = []; this.nor = []; this.col = []; this.mat = []; this.bone = []; }
  add(geo, color, bone, { at = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1], metal = 0, rough = 0.85, tint = 0, opt = 0 } = {}) {
    if (opt) rough = 1 + opt * .1;      // a part only some soldiers have; the shader decides who (see `has`)
    let g = geo.index ? geo.toNonIndexed() : geo.clone();
    m4.compose(new THREE.Vector3(...at), q4.setFromEuler(e3.set(...rot)), new THREE.Vector3(...scale));
    g.applyMatrix4(m4);
    const c = new THREE.Color(color), p = g.attributes.position, n = g.attributes.normal;
    for (let i = 0; i < p.count; i++) {
      this.pos.push(p.getX(i), p.getY(i), p.getZ(i));
      this.nor.push(n.getX(i), n.getY(i), n.getZ(i));
      this.col.push(c.r, c.g, c.b);
      this.mat.push(metal, rough, tint);
      this.bone.push(bone);
    }
    return this;
  }
  build() {
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nor, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.setAttribute('aMat', new THREE.Float32BufferAttribute(this.mat, 3));
    g.setAttribute('aBone', new THREE.Float32BufferAttribute(this.bone, 1));
    return g;
  }
}

const SEG = [14, 7, 4];           // radial detail per level (0 = close-up)
const cap = (r, h, l) => new THREE.CapsuleGeometry(r, h, l === 0 ? 5 : l === 1 ? 2 : 1, SEG[l]);
const cyl = (a, b, h, l, open = false) => new THREE.CylinderGeometry(a, b, h, SEG[l], 1, open);
const sph = (r, l) => new THREE.SphereGeometry(r, SEG[l] + 2, l === 0 ? 10 : l === 1 ? 5 : 3);
const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);

// a smooth body part: rings [x, y, z, half-width, half-depth] joined into one skin, following the path they describe
function loft(rings, l, ends = true) {
  const n = [14, 8, 4][l], R = l === 2 && rings.length > 4 ? rings.filter((_, i) => i % 2 === 0 || i === rings.length - 1) : rings, pts = [], idx = [], f = [];
  const c = R.map(r => new THREE.Vector3(r[0], r[1], r[2]));
  const list = ends ? [[...R[0].slice(0, 3), .001, .001], ...R, [...R[R.length - 1].slice(0, 3), .001, .001]] : R, m = list.length;
  list.forEach((r, i) => {
    const k = Math.min(c.length - 1, Math.max(0, ends ? i - 1 : i)), t = new THREE.Vector3().subVectors(c[Math.min(c.length - 1, k + 1)], c[Math.max(0, k - 1)]).normalize();
    const side = new THREE.Vector3(1, 0, 0), up = new THREE.Vector3().crossVectors(t, side).normalize(); if (up.lengthSq() < .1) up.set(0, 0, 1); side.crossVectors(up, t).normalize();
    for (let j = 0; j < n; j++) { const a = j / n * Math.PI * 2, x = Math.cos(a) * r[3], y = Math.sin(a) * r[4]; pts.push(r[0] + side.x * x + up.x * y, r[1] + side.y * x + up.y * y, r[2] + side.z * x + up.z * y); }
  });
  for (let i = 0; i < m - 1; i++) for (let j = 0; j < n; j++) { const a = i * n + j, b = i * n + (j + 1) % n, d = a + n, e = b + n; idx.push(a, b, d, b, e, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); g.setIndex(idx); g.computeVertexNormals();
  // make sure the skin faces outwards whatever way the path ran
  const p = g.attributes.position, nn = g.attributes.normal, q = Math.floor(m / 2) * n, mid = c[Math.min(c.length - 1, Math.max(0, Math.floor(m / 2) - (ends ? 1 : 0)))];
  if ((p.getX(q) - mid.x) * nn.getX(q) + (p.getY(q) - mid.y) * nn.getY(q) + (p.getZ(q) - mid.z) * nn.getZ(q) < 0) { for (let i = 0; i < idx.length; i += 3) [idx[i], idx[i + 1]] = [idx[i + 1], idx[i]]; g.setIndex(idx); g.computeVertexNormals(); }
  return g;
}

// a curved shield face: ellipse or rectangle bent around the y axis, with thickness
function shieldGeo(w, h, bend, l, oval) {
  const nx = [12, 6, 2][l], ny = [14, 6, 2][l], verts = [], idx = [];
  for (const side of [1, -1]) {
    const base = verts.length / 3;
    for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
      let u = i / nx * 2 - 1, v = j / ny * 2 - 1;
      if (oval) { const k = Math.sqrt(Math.max(0, 1 - 0.5 * v * v)), m = Math.sqrt(Math.max(0, 1 - 0.5 * u * u)); [u, v] = [u * k, v * m]; }
      verts.push(u * w / 2, v * h / 2, -bend * u * u + side * 0.012);
    }
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const a = base + j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1;
      side > 0 ? idx.push(a, b, c, b, d, c) : idx.push(a, c, b, b, c, d);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}

// ---------------------------------------------------------------- people
// Parts that differ from man to man: 1 dark beard, 2 light beard, 3 stern and 4 worried men (their brows, see `worried`), 5 plume, 6 moustache.
// Main characters (`star`) have none of these: their look is fixed, and nobody else in the army wears it.
const RIM = { monte: 1, thracian: 1, conic: 1, kettle: 1 };      // helmets that come down to the eyes
// look: skin, tunic, armor (mail|linen|scale|none), armorColor, legs, legColor, helmet, helmetColor, plume,
//       shield {shape, color, trim}, weapon, cape, beard
function human(b, k, l, { dy = 0, mounted = false, z0 = 0 } = {}) {
  const o = (x, y, z) => [x, y + dy, z + z0], cl = l === 0, mid = l < 2;
  const star = !!k.star, SK = star ? 0 : .5, pick = o => star ? 0 : o, body = B.BODY, skin = k.skin, leg = k.legs === 'trousers' ? k.legColor : skin;
  // legs
  for (const s of [1, -1]) {
    const th = s > 0 ? B.THIGH_L : B.THIGH_R, sh = s > 0 ? B.SHIN_L : B.SHIN_R;
    if (k.queen && !mounted) continue;     // a gown down to the ground
    if (mounted) {
      b.add(cap(0.085, 0.3, l), leg, body, { at: o(0.27 * s, 0.82, 0.12), rot: [-1.0, 0, 0.62 * s], tint: 0 });
      b.add(cap(0.06, 0.32, l), k.legs === 'trousers' ? leg : skin, body, { at: o(0.36 * s, 0.5, 0.2), rot: [0.18, 0, 0.05 * s] });
      if (mid) b.add(box(0.09, 0.07, 0.24), k.boots || '#4a3020', body, { at: o(0.36 * s, 0.29, 0.26) });
      continue;
    }
    b.add(loft([[0, .96, 0, .1, .1], [0, .86, .004, .098, .105], [0, .72, .008, .082, .088], [0, .56, .008, .064, .068], [0, .49, .012, .062, .068]], l), leg, th, { at: o(0.1 * s, 0, 0), tint: k.legs ? 0 : SK });
    b.add(loft([[0, .53, .012, .058, .064], [0, .45, 0, .058, .062], [0, .35, -.014, .062, .07], [0, .22, -.006, .047, .05], [0, .1, 0, .036, .04], [0, .04, 0, .04, .046]], l), leg, sh, { at: o(0.1 * s, 0, 0), tint: k.legs ? 0 : SK });
    if (mid) {
      if (k.greaves) b.add(cyl(0.078, 0.062, 0.34, l), k.greaves, sh, { at: o(0.1 * s, 0.31, 0.012), metal: 0.9, rough: 0.35 });
      b.add(box(0.095, 0.07, 0.25), k.boots || '#4a3020', sh, { at: o(0.1 * s, 0.037, 0.04) });
    }
  }
  // tunic skirt, torso
  if (!k.queen || mounted) b.add(cyl(0.165, 0.255, 0.36, l, false), k.tunic, body, { at: o(0, 0.86, 0), scale: [1, 1, 0.82], tint: 1 });
  if (k.queen && !mounted) b.add(loft([[0, .05, 0, .3, .25], [0, .1, 0, .3, .25], [0, .5, 0, .255, .225], [0, .8, 0, .225, .195], [0, .92, 0, .205, .165], [0, 1.02, 0, .18, .14]], l), k.armorColor, body, { at: o(0, 0, 0), rough: .8 });     // a long gown down to the ground
  const armor = k.armor && k.armor !== 'none';
  const ac = armor ? k.armorColor : k.tunic, am = k.armor === 'mail' || k.armor === 'scale' ? 0.75 : 0;
  b.add(loft([[0, .93, 0, .185, .14], [0, 1.03, .004, .172, .132], [0, 1.15, .012, .192, .148], [0, 1.28, .014, .216, .16], [0, 1.38, 0, .222, .14], [0, 1.45, -.006, .15, .1], [0, 1.5, -.004, .075, .075]], l), ac, body, { at: o(0, 0, 0), metal: k.armor === 'plate' ? .92 : am, rough: k.armor === 'plate' ? .3 : am ? 0.5 : 0.85, tint: armor ? 0 : 1 });
  if (k.armor === 'plate' && mid) plate(b, k, l, o, body);
  if (armor && mid) {
    b.add(cyl(0.205, 0.235, 0.2, l, true), ac, body, { at: o(0, 0.95, 0), scale: [1, 1, 0.84], metal: am, rough: am ? 0.5 : 0.85 });
    b.add(new THREE.TorusGeometry(0.2, 0.022, 5, SEG[l] + 4), '#3d2414', body, { at: o(0, 1.03, 0), rot: [Math.PI / 2, 0, 0], scale: [1.02, 0.84, 1] });
    if (cl) {
      b.add(sph(0.032, 1), '#b98a3a', body, { at: o(0, 1.03, 0.175), metal: 0.9, rough: 0.3 });
      for (const s of [1, -1]) b.add(box(0.1, 0.03, 0.2), k.trim || ac, body, { at: o(0.15 * s, 1.43, 0), rot: [0, 0, -0.35 * s], metal: am, rough: 0.5 });
    }
  }
  // neck, head
  b.add(cyl(0.06, 0.07, 0.12, l), skin, body, { at: o(0, 1.5, 0) });
  // characters, not mannequins: the head is a size and a half, with eyes you can read from across a field
  const H = B.HEAD, hy = 1.66, G = l === 2 ? 1.45 : 1.62, neck = 1.5 + dy, plain = b;
  b = { add(geo, color, bone, t = {}) { if (bone !== H && bone !== B.EYE && bone !== B.MOUTH && bone !== B.BROW && bone !== B.BROW_MAN && bone !== B.PUPIL) return plain.add(geo, color, bone, t); const [x, y, z] = t.at, r = t.scale || [1, 1, 1]; return plain.add(geo, color, bone, { ...t, at: [x * G, neck + (y - neck) * G, z0 + (z - z0) * G], scale: r.map(v => v * G) }); } };
  b.add(sph(0.118, l), skin, H, { at: o(0, hy, 0.005), scale: [1.0, 1.06, 1], tint: SK });
  if (mid) {
    for (const s of [1, -1]) {
      if (k.eyepatch && s < 0) {
        b.add(sph(0.04, 1), '#15100e', H, { at: o(-0.044, hy + 0.008, 0.103), scale: [1.05, 1.15, 0.5] });
        b.add(sph(0.046, 1), k.trim || '#ffc83a', H, { at: o(-0.044, hy + 0.008, 0.098), scale: [1.05, 1.15, 0.45], metal: .6, rough: .35 });     // gold rim, so it reads as a patch and not as a dark eye
        b.add(new THREE.TorusGeometry(0.121, 0.006, 4, 20), '#15100e', H, { at: o(0, hy + 0.02, 0.004), rot: [Math.PI / 2, 0.6, 0] });
        continue;
      }
      b.add(sph(0.031, 1), '#fbf6ea', B.EYE, { at: o(0.044 * s, hy + 0.008, 0.099), scale: [0.95, 1.2, 0.55], rough: 0.3 });
      b.add(sph(0.0165, 1), '#1a1210', B.PUPIL, { at: o(0.040 * s, hy + 0.004, 0.1155), scale: [1, 1.25, 0.5], rough: 0.2 });
      const brow = k.beard || k.hair || '#3a2616';
      b.add(box(0.062, 0.017, 0.02), brow, star ? B.BROW : B.BROW_MAN, { at: o(0.045 * s, hy + (k.helmet ? star ? k.helmet in RIM ? 0.012 : 0.034 : 0.022 : 0.052), k.helmet ? 0.12 : 0.112), rot: [0.1, 0.3 * s, (k.queen ? -.1 : .30) * s] });
      if (k.queen) b.add(box(0.022, 0.008, 0.012), '#0f0c10', B.EYE, { at: o(0.072 * s, hy + 0.02, 0.1), rot: [0, 0.75 * s, 0.35 * s] });     // eye paint
      if (cl) b.add(sph(0.0055, 1), '#ffffff', B.PUPIL, { at: o(0.040 * s + 0.006, hy + 0.013, 0.123), rough: 0.2 });
      if (cl) b.add(sph(0.026, 1), skin, H, { tint: SK, at: o(0.116 * s, hy, 0), scale: [0.5, 1.1, 0.8] });
    }
    b.add(sph(0.021, 1), skin, H, { tint: SK, at: o(0, hy - 0.022, 0.125), scale: [1, 0.95, 1.1] });
    if (cl) b.add(sph(0.026, 1), '#5a1a18', B.MOUTH, { at: o(0, hy - 0.062, 0.112), scale: [1.15, 0.62, 0.5], rough: 0.5 });     // in front of any beard, so it is seen to speak, shout and scream; shut it is a line
  }
  if (k.queen) {     // long hair: down the back, a lock on each side of the face, a straight fringe
    b.add(loft([[0, -.2, 0, .14, .055], [0, -.08, 0, .15, .07], [0, .04, 0, .14, .08]], l), k.hair, H, { at: o(0, hy, -0.07) });
    if (mid) {
      for (const s of [1, -1]) b.add(loft([[0, -.19, 0, .032, .045], [0, -.05, 0, .036, .06], [0, .09, 0, .03, .06]], l), k.hair, H, { at: o(0.118 * s, hy, 0.02) });
      for (let i = -3; i <= 3; i++) b.add(box(0.034, 0.05, 0.03), k.hair, H, { at: o(Math.sin(i * .3) * 0.118, hy + 0.082, Math.cos(i * .3) * 0.112), rot: [0, i * .3, 0] });
    }
  }
  if (k.beard && mid) b.add(sph(0.085, l), k.beard, H, { at: o(0, hy - 0.092, 0.042), scale: [1.12, 0.72, 0.86] });
  if (!star && !k.beard && mid) {
    b.add(sph(0.085, l), '#2a1a12', H, { at: o(0, hy - 0.086, 0.044), scale: [1.1, 0.62, 0.86], opt: 1 });
    b.add(sph(0.083, l), '#8a5226', H, { at: o(0, hy - 0.084, 0.044), scale: [1.1, 0.56, 0.86], opt: 2 });
    b.add(box(0.085, 0.02, 0.025), '#2a1a12', H, { at: o(0, hy - 0.045, 0.118), opt: 6 });
  }
  const hc = k.helmetColor || '#c08a3e', hm = { metal: 0.95, rough: 0.28 };
  if (k.helmet === 'monte' || k.helmet === 'thracian') {
    b.add(new THREE.SphereGeometry(0.142, SEG[l] + 2, l ? 4 : 9, 0, Math.PI * 2, 0, Math.PI * 0.52), hc, H, { at: o(0, hy + 0.035, -0.004), scale: [0.95, 1.2, 1.06], ...hm });
    if (mid) {
      b.add(cyl(0.02, 0.03, 0.05, 1), hc, H, { at: o(0, hy + 0.215, 0), ...hm });
      b.add(new THREE.TorusGeometry(0.14, 0.012, 4, SEG[l] + 4), hc, H, { at: o(0, hy + 0.035, 0), rot: [Math.PI / 2, 0, 0], scale: [0.95, 1.08, 1], ...hm });
      b.add(box(0.2, 0.012, 0.09), hc, H, { at: o(0, hy + 0.0, -0.15), rot: [0.45, 0, 0], ...hm });
      for (const s of [1, -1]) b.add(box(0.014, 0.13, 0.085), hc, H, { at: o(0.112 * s, hy - 0.045, 0.045), rot: [0, 0.28 * s, 0], ...hm });
    }
    if (k.plume && k.helmet === 'monte') for (const s of l === 2 ? [0] : [-1, 0, 1])
      b.add(new THREE.ConeGeometry(l === 2 ? 0.05 : 0.026, 0.34, 4), k.plume, H, { at: o(0.055 * s, hy + 0.37, -0.02), rot: [-0.08, 0, -0.2 * s], opt: pick(5) });
    if (k.plume && k.helmet === 'thracian') b.add(new THREE.TorusGeometry(0.155, 0.035, l === 2 ? 3 : 6, l === 2 ? 5 : 14, Math.PI * 1.05), k.plume, H, { at: o(0, hy + 0.08, -0.02), rot: [0, Math.PI / 2, 0], scale: [1.1, 1.15, 0.8], opt: pick(5) });
  } else if (k.helmet === 'conic') {
    b.add(new THREE.ConeGeometry(0.142, 0.3, SEG[l] + 2), hc, H, { at: o(0, hy + 0.17, 0), ...hm });
    if (mid) b.add(cyl(0.146, 0.146, 0.035, l), hc, H, { at: o(0, hy + 0.035, 0), ...hm });
  } else if (k.helmet === 'visor') {    // a knight's closed steel helmet: pointed top, long snout, a dark slit for the eyes
    b.add(new THREE.SphereGeometry(0.15, SEG[l] + 3, l ? 5 : 10), hc, H, { at: o(0, hy + 0.0, 0), scale: [0.95, 1.08, 1.05], ...hm }); b.add(new THREE.ConeGeometry(0.12, 0.2, SEG[l] + 3), hc, H, { at: o(0, hy + 0.2, -0.02), ...hm });
    if (mid) { b.add(new THREE.ConeGeometry(0.1, 0.2, SEG[l] + 3), hc, H, { at: o(0, hy - 0.03, 0.17), rot: [Math.PI / 2 + .1, 0, 0], ...hm }); b.add(box(0.2, 0.018, 0.05), '#0c0a0a', H, { at: o(0, hy + 0.052, 0.125) }); b.add(cyl(0.14, 0.2, 0.14, l), hc, H, { at: o(0, hy - 0.17, 0), ...hm }); }
    if (k.plume) b.add(new THREE.ConeGeometry(0.045, 0.36, 5), k.plume, H, { at: o(0, hy + 0.4, -0.07), rot: [-.3, 0, 0], opt: pick(5) });
  } else if (k.helmet === 'kettle') {   // an archer's or foot soldier's iron hat with a wide brim
    b.add(new THREE.SphereGeometry(0.142, SEG[l] + 2, l ? 4 : 8, 0, Math.PI * 2, 0, Math.PI * 0.5), hc, H, { at: o(0, hy + 0.05, 0), scale: [0.96, 1.1, 1.04], ...(k.straw ? {} : hm) }); b.add(cyl(0.15, 0.225, 0.045, l), hc, H, { at: o(0, hy + 0.045, 0), ...(k.straw ? {} : hm) });
  } else if (k.helmet === 'turban') {   // cloth wound round a pointed steel cap, high enough to leave the eyes and the brows free
    b.add(new THREE.ConeGeometry(0.11, 0.2, SEG[l] + 2), '#c9ccd0', H, { at: o(0, hy + 0.3, 0), ...hm });
    for (const [y, r] of l === 2 ? [[.07, .125]] : [[.045, .122], [.1, .13], [.15, .108]]) b.add(new THREE.TorusGeometry(r, 0.045, l === 2 ? 4 : 7, SEG[l] + 6), hc, H, { at: o(0, hy + 0.06 + y, -0.005), rot: [Math.PI / 2 + (l === 2 ? 0 : (y * 40 % 2 - 1) * .1), 0, 0], tint: star ? 0 : .5 });
    if (k.gem) b.add(sph(0.03, 1), k.gem, H, { at: o(0, hy + 0.16, 0.17), rough: .2 });
  } else if (k.helmet === 'cap') {      // soft felt cap or hood with neck flaps (Persian tiara)
    b.add(sph(0.142, l), k.helmetColor, H, { at: o(0, hy + 0.07, -0.02), scale: [0.98, 1.05, 1.05], tint: 1 });
    if (mid) { b.add(sph(0.07, l), k.helmetColor, H, { at: o(0, hy + 0.2, 0.03), tint: 1 }); b.add(box(0.21, 0.24, 0.07), k.helmetColor, H, { at: o(0, hy - 0.06, -0.1), tint: 1 }); }
  } else {
    b.add(sph(0.127, l), k.hair || '#2a1a10', H, { at: o(0, hy + 0.035, -0.022), scale: [0.96, 1.06, 1] });
    if (k.curls && mid) for (let i = 0; i < 11; i++) { const a = -.35 + i / 10 * (Math.PI + .7); b.add(sph(0.046, 1), k.hair, H, { at: o(Math.cos(a) * 0.118, hy + 0.02 + (i % 2) * .05, -Math.sin(a) * 0.105) }); if (k.crown !== 'tiara') b.add(sph(0.045, 1), k.hair, H, { at: o(Math.cos(a) * 0.075, hy + 0.145, .03 - Math.sin(a) * 0.09) }); }
    if (k.crown === 'band') { b.add(new THREE.TorusGeometry(0.133, 0.017, 6, 20), '#ffc83a', H, { at: o(0, hy + 0.075, 0), rot: [Math.PI / 2 - 0.1, 0, 0], ...hm }); b.add(sph(0.026, 1), k.gem || '#e02b24', H, { at: o(0, hy + 0.09, 0.132), rough: .2 }); }
    else if (k.crown === 'laurel') for (const s of [1, -1]) for (let i = 0; i < 7; i++) { const a = .28 + i * .36; b.add(sph(0.034, 1), i % 2 ? '#ffd24a' : '#f0b428', H, { at: o(Math.sin(a) * 0.134 * s, hy + 0.082 + (i % 2) * .022, Math.cos(a) * 0.13), rot: [0, a * s, .6 * s], scale: [.45, 1.25, .8], metal: .85, rough: .3 }); }
    else if (k.crown === 'feathers') { b.add(new THREE.TorusGeometry(0.133, 0.02, 6, 20), k.bandColor || '#ffc83a', H, { at: o(0, hy + 0.07, 0), rot: [Math.PI / 2 - 0.1, 0, 0] }); for (let i = -2; i <= 2; i++) b.add(new THREE.ConeGeometry(0.034, 0.34 - Math.abs(i) * .05, 5), i % 2 ? '#ffffff' : k.plume || '#ff7a1a', H, { at: o(i * .045, hy + 0.27 - Math.abs(i) * .03, -.05), rot: [-.12, 0, -.24 * i], scale: [1, 1, .35] }); }
    else if (k.crown === 'tiara') { b.add(new THREE.CylinderGeometry(0.155, 0.128, 0.24, SEG[l] + 4), '#ffc83a', H, { at: o(0, hy + 0.17, -.01), ...hm }); if (mid) for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; b.add(new THREE.ConeGeometry(0.03, 0.09, 4), '#ffc83a', H, { at: o(Math.sin(a) * .14, hy + .32, Math.cos(a) * .14 - .01), ...hm }); b.add(sph(0.02, 1), i % 2 ? '#e02b24' : '#3aa0ff', H, { at: o(Math.sin(a) * .15, hy + .17, Math.cos(a) * .15 - .01), rough: .2 }); } }
    else if (k.crown) b.add(new THREE.TorusGeometry(0.128, 0.014, 5, 16), '#e2b84a', H, { at: o(0, hy + 0.07, 0), rot: [Math.PI / 2 - 0.12, 0, 0], ...hm });
  }
  // signature helmets, worn by one character each
  if (k.crest === 'wings') for (const s of [1, -1]) for (let i = 0; i < 4; i++) b.add(new THREE.ConeGeometry(0.05, 0.42 - i * .07, 5), '#ffffff', H, { at: o((.13 + i * .035) * s, hy + 0.27 - i * .055, -.03 - i * .03), rot: [-.25, 0, -(.18 + i * .22) * s], scale: [.8, 1, .35] });
  if (k.crest === 'side') { b.add(new THREE.TorusGeometry(0.19, 0.05, l === 2 ? 3 : 6, 16, Math.PI), k.plume, H, { at: o(0, hy + 0.09, -0.01), rot: [0, 0, 0], scale: [1.15, 1.2, .9] }); if (mid) b.add(new THREE.TorusGeometry(0.15, 0.022, 5, 16, Math.PI), '#ffc83a', H, { at: o(0, hy + 0.085, -0.01), scale: [1.05, 1.15, 1], ...hm }); }
  if (k.crest === 'crown') { b.add(cyl(0.152, 0.146, 0.075, l), '#ffc83a', H, { at: o(0, hy + 0.09, 0), ...hm }); if (mid) for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; b.add(new THREE.ConeGeometry(0.034, 0.11, 4), '#ffc83a', H, { at: o(Math.sin(a) * .148, hy + .175, Math.cos(a) * .148), ...hm }); b.add(sph(0.018, 1), i % 2 ? '#e02b24' : '#3aa0ff', H, { at: o(Math.sin(a) * .152, hy + .09, Math.cos(a) * .152), rough: .2 }); } }
  if (k.crest === 'lion' && mid) { // a golden lion's face looking out over the brow, with its mane around the head
    for (let r = 0; r < 2; r++) for (let i = 0; i < 14; i++) { const a = -.95 + i / 13 * (Math.PI + 1.9), R = r ? .15 : .115; b.add(new THREE.ConeGeometry(0.05, r ? .17 : .13, 5), (i + r) % 2 ? '#a8480f' : '#d9741a', H, { at: o(Math.cos(a) * R, hy + .2 + Math.sin(a) * R, r ? -.005 : .05), rot: [0, 0, a - Math.PI / 2] }); }
    b.add(sph(0.085, l), '#f5b83c', H, { at: o(0, hy + 0.185, 0.085), scale: [1.05, .85, 1], metal: .35, rough: .45 }); b.add(sph(0.045, 1), '#ffe2a0', H, { at: o(0, hy + 0.165, 0.16), scale: [1.1, .75, .9] }); b.add(sph(0.017, 1), '#3a1c0c', H, { at: o(0, hy + 0.18, 0.2) });
    for (const s of [1, -1]) { b.add(sph(0.014, 1), '#1a100a', H, { at: o(.037 * s, hy + .21, .158) }); b.add(sph(0.032, 1), '#e09a2c', H, { at: o(.075 * s, hy + .265, .07) }); }
  }
  // arms: left holds the shield forward, right holds the weapon
  const AL = B.ARM_L, AR = B.ARM_R;
  for (const [s, bone] of [[1, AL], [-1, AR]]) {
    b.add(loft([[.215 * s, 1.44, 0, .07, .075], [.25 * s, 1.36, .008, .08, .085], [.262 * s, 1.24, .03, .066, .072], [.266 * s, 1.14, .055, .058, .062]], l), k.sleeves || armor ? k.tunic : skin, bone === AL ? B.UPPER_L : B.UPPER_R, { at: o(0, 0, 0), tint: k.sleeves || armor ? 1 : 0 });
    b.add(cap(0.052, 0.21, l), k.sleeves ? k.tunic : skin, bone === AR ? B.FORE_R : bone, { at: o(0.265 * s, 1.13, 0.16), rot: [-1.25, 0, 0], tint: k.sleeves ? 1 : 0 });
    if (mid) b.add(sph(0.066, l), skin, bone === AR ? B.FORE_R : bone, { tint: SK, at: o(0.265 * s, 1.09, 0.3) });
  }
  const sd = k.shield;
  if (sd?.shape === 'heater') { // a knight's shield: flat top, pointed foot, a cross on it if `cross` says so
    const f = q => { const g = new THREE.Shape(); g.moveTo(-.3 * q, .36 * q); g.lineTo(.3 * q, .36 * q); g.lineTo(.3 * q, .02 * q); g.quadraticCurveTo(.27 * q, -.3 * q, 0, -.52 * q); g.quadraticCurveTo(-.27 * q, -.3 * q, -.3 * q, .02 * q); g.closePath(); return new THREE.ExtrudeGeometry(g, { depth: .03, bevelEnabled: false, curveSegments: l === 2 ? 1 : 4 }); };
    b.add(f(1), sd.trim, AL, { at: o(.2, 1.12, .36), rough: .6 }); b.add(f(.9), sd.color, AL, { at: o(.2, 1.12, .375), rough: .55, tint: sd.cross ? 0 : 1 });
    if (sd.cross) { b.add(box(.1, .72, .012), sd.cross, AL, { at: o(.2, 1.08, .412), rough: .6 }); b.add(box(.5, .1, .012), sd.cross, AL, { at: o(.2, 1.2, .412), rough: .6 }); }
  } else if (sd) {
    const sz = 0.37, sx = 0.2;
    const dims = { oval: [0.68, 1.16, 0.12], round: [0.86, 0.86, 0.07], small: [0.58, 0.58, 0.04], wicker: [0.72, 1.2, 0.03] }[sd.shape];
    const sy = sd.shape === 'oval' || sd.shape === 'wicker' ? 1.0 : 1.14, isRect = sd.shape === 'wicker';
    b.add(shieldGeo(dims[0], dims[1], dims[2], l, !isRect), sd.trim, AL, { at: o(sx, sy, sz), rough: 0.6, tint: 0 });
    b.add(shieldGeo(dims[0] * 0.9, dims[1] * 0.92, dims[2] * 0.82, l, !isRect), sd.color, AL, { at: o(sx, sy, sz + 0.014), rough: 0.55, tint: 1 });
    if (mid) {
      if (sd.shape === 'oval') {
        b.add(cap(0.032, dims[1] * 0.62, 1), sd.trim, AL, { at: o(sx, sy, sz + 0.03), rough: 0.6 });
        b.add(sph(0.1, l), '#b7b2a6', AL, { at: o(sx, sy, sz + 0.03), scale: [1.15, 0.85, 0.65], metal: 0.95, rough: 0.3 });
      } else if (!isRect) {
        b.add(sph(0.085, l), sd.boss || '#c9a04a', AL, { at: o(sx, sy, sz + 0.03), scale: [1, 1, 0.6], metal: 0.95, rough: 0.3 });
        if (cl) for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; b.add(box(0.035, 0.2, 0.012), sd.trim, AL, { at: o(sx + Math.sin(a) * 0.2, sy + Math.cos(a) * 0.2, sz + 0.018), rot: [0, 0, -a] }); }
      } else for (let i = -3; i <= 3; i++) b.add(box(dims[0] * 0.9, 0.018, 0.02), sd.trim, AL, { at: o(sx, sy + i * 0.15, sz + 0.025) });
    }
  }
  const hx = -0.265, hyW = 1.09, hz = 0.3, wood = '#6a4a2a', steel = { metal: 0.95, rough: 0.25 };
  const pole = (len, up) => { // spear held upright-ish; the shader levels it through the arm bone
    const lean = star ? .17 : 0, lx = Math.sin(lean), ly = Math.cos(lean), tip = up + len / 2 + 0.1;     // a hero's spear leans out, clear of the face
    b.add(cyl(0.024, 0.026, len, l === 0 ? 1 : 2), wood, B.POLE, { at: o(hx - lx * up, hyW + ly * up, hz), rot: [0, 0, lean] });
    b.add(new THREE.ConeGeometry(l === 2 ? 0.055 : 0.052, 0.3, 4), '#cfd3d6', B.POLE, { at: o(hx - lx * tip, hyW + ly * tip, hz), rot: [0, 0, lean], ...steel });
  };
  if (k.weapon === 'spear') pole(2.3, 0.35);
  if (k.weapon === 'sarissa') pole(5.4, 1.75);
  if (k.weapon === 'javelin') { pole(1.6, 0.3); if (mid) b.add(cyl(0.013, 0.013, 1.5, 2), wood, AL, { at: o(0.3, 1.2, 0.26), rot: [0.1, 0, 0.12] }); }
  if (k.weapon === 'bow') { const g = new THREE.TorusGeometry(.78, .02, 4, l === 0 ? 14 : 7, 2.1); g.rotateZ(-1.05); g.rotateY(-Math.PI / 2); b.add(g, wood, AL, { at: o(.27, 1.15, -.06) }); if (mid) { b.add(cyl(.005, .005, 1.35, 2), '#e8dcc0', AL, { at: o(.27, 1.15, .33) }); b.add(cap(.055, .4, l), '#6b3f1f', body, { at: o(-.1, 1.25, -.2), rot: [0, 0, .5] }); } }
  if (k.weapon === 'sword') {
    b.add(box(0.075, 0.62, 0.018), '#d9dde0', AR, { at: o(hx - (star ? .13 : 0), hyW + 0.36 - (star ? .03 : 0), hz + 0.02), rot: [0.15, 0, star ? .4 : 0], ...steel });     // a hero's sword leans out, clear of the face
    if (mid) { b.add(box(0.12, 0.025, 0.04), '#b98a3a', AR, { at: o(hx, hyW + 0.06, hz), metal: 0.9, rough: 0.3 }); b.add(sph(0.026, 1), '#b98a3a', AR, { at: o(hx, hyW - 0.09, hz), metal: 0.9, rough: 0.3 }); }
  }
  if (k.weapon === 'axe') {     // a woodcutter's axe with a broad blade, seen from any side
    b.add(cyl(.026, .03, .95, l === 0 ? 1 : 2), wood, AR, { at: o(hx, hyW + .3, hz + .03), rot: [.15, 0, 0] });
    b.add(box(.035, .2, .24), '#d9dde0', AR, { at: o(hx, hyW + .68, hz + .19), ...steel }); b.add(box(.05, .1, .12), '#8d9094', AR, { at: o(hx, hyW + .68, hz + .05), ...steel });
  }
  if (k.weapon === 'staff') {      // a shepherd's stick with a bent top
    b.add(cyl(.02, .024, 1.75, l === 0 ? 1 : 2), wood, B.POLE, { at: o(hx, hyW + .02, hz) }); b.add(new THREE.TorusGeometry(.1, .02, 5, 10, Math.PI * 1.25).rotateZ(-.25), wood, B.POLE, { at: o(hx + .1, hyW + .89, hz) });
  }
  if (k.weapon === 'mallet') {     // to drive posts and stakes in: a short trunk on a handle
    b.add(cyl(.022, .026, .85, l === 0 ? 1 : 2), wood, AR, { at: o(hx, hyW + .27, hz) }); b.add(cyl(.105, .105, .34, l), '#a9743c', AR, { at: o(hx, hyW + .66, hz), rot: [Math.PI / 2, 0, 0] });
    if (mid) for (const e of [-.13, .13]) b.add(cyl(.11, .11, .04, l), '#6d6a66', AR, { at: o(hx, hyW + .66, hz + e), rot: [Math.PI / 2, 0, 0], ...steel });
  }
  if (k.weapon === 'standard') {        // standard bearer: tall pole with a cloth flag
    b.add(cyl(0.024, 0.026, 3.7, 1), wood, B.POLE, { at: o(hx, 1.95, hz) });
    b.add(box(1.0, 0.05, 0.05), '#c9a04a', B.POLE, { at: o(hx, 3.45, hz), ...steel });
    const f = new THREE.PlaneGeometry(0.95, 1.15, 6, 8); f.translate(0, -0.6, 0);
    b.add(f, k.flag, B.FLAG, { at: o(hx, 3.44, hz + 0.05), rough: 0.9 });
    b.add(f, k.flag, B.FLAG, { at: o(hx, 3.44, hz + 0.045), rot: [0, Math.PI, 0], rough: 0.9 });
    const e = new THREE.CircleGeometry(0.24, 18); e.translate(0, -0.55, 0);
    b.add(e, k.flagMark || '#e2b84a', B.FLAG, { at: o(hx, 3.44, hz + 0.056), rough: 0.6 });
    b.add(e, k.flagMark || '#e2b84a', B.FLAG, { at: o(hx, 3.44, hz + 0.038), rot: [0, Math.PI, 0], rough: 0.6 });
    b.add(sph(0.09, 1), '#e2b84a', B.POLE, { at: o(hx, 3.88, hz), scale: [1, 1.3, 1], ...steel });
  }
  if (k.fur && mid) for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; b.add(sph(0.075, 1), i % 2 ? k.fur : '#ffffff', body, { at: o(Math.sin(a) * .185, 1.47 + (i % 2) * .02, Math.cos(a) * .115 - .01) }); }
  if (k.cape && mid) {
    const cw = star ? .8 : .52, ch = star ? 1.22 : 1.05, c = new THREE.PlaneGeometry(cw, ch, 5, 8); c.translate(0, -ch / 2, 0);
    if (k.capeTrim) { const e = new THREE.PlaneGeometry(cw + .02, .1, 5, 1); e.translate(0, -ch, 0); b.add(e, k.capeTrim, B.CLOTH, { at: o(0, 1.46, -0.19), rot: [0.12, Math.PI, 0] }); b.add(e, k.capeTrim, B.CLOTH, { at: o(0, 1.46, -0.17), rot: [-0.12, 0, 0] }); }
    if (k.spots) for (let i = 0; i < 26; i++) { const d = new THREE.CircleGeometry(.03 + .012 * (i % 3), 7); d.translate(((i * 37 % 100) / 100 - .5) * cw * .88, -.06 - (i * 61 % 100) / 100 * (ch - .1), 0); b.add(d, '#3a1e0c', B.CLOTH, { at: o(0, 1.46, -0.192), rot: [0.12, Math.PI, 0] }); }
    b.add(c, k.cape, B.CLOTH, { at: o(0, 1.46, -0.185), rot: [0.12, Math.PI, 0] });
    b.add(c, k.cape, B.CLOTH, { at: o(0, 1.46, -0.175), rot: [-0.12, 0, 0] });
  }
}

// ---------------------------------------------------------------- mounts
function horse(b, k, l) {
  const c = k.coat, dark = k.mane || '#1e1510', M = B.M_BODY, HD = B.M_HEAD, mid = l < 2;
  const r = { rough: 0.55, tint: 1 };
  b.add(loft([[0, 1.2, -.98, .1, .14], [0, 1.2, -.9, .2, .25], [0, 1.17, -.7, .285, .34], [0, 1.13, -.42, .29, .33], [0, 1.09, -.1, .295, .315], [0, 1.1, .2, .29, .325], [0, 1.15, .46, .255, .35], [0, 1.22, .66, .19, .28], [0, 1.27, .78, .1, .17]], l), c, M, r);
  if (!k.bare) {
  b.add(loft([[0, 1.2, .5, .17, .3], [0, 1.38, .68, .15, .25], [0, 1.56, .82, .115, .19], [0, 1.74, .94, .092, .15], [0, 1.86, 1.02, .085, .12], [0, 1.92, 1.06, .06, .07]], l), c, HD, r);
  b.add(loft([[0, 1.93, .98, .07, .07], [0, 1.9, 1.06, .098, .125], [0, 1.83, 1.17, .092, .122], [0, 1.74, 1.29, .068, .088], [0, 1.66, 1.39, .056, .066], [0, 1.61, 1.45, .05, .05]], l), c, HD, r);
  }
  if (k.barding) { // a horse in steel plates: body, neck and face
    const st = { metal: .9, rough: .32 }, coat = new THREE.CylinderGeometry(.35, .37, 1.62, l ? 10 : 20, 1, true, -1.8, 3.6); coat.rotateX(-Math.PI / 2); coat.scale(1, 1.12, 1); b.add(coat, k.barding, M, { at: [0, 1.09, -.12], ...st });
    b.add(loft([[0, 1.2, .5, .2, .33], [0, 1.38, .68, .18, .28], [0, 1.56, .82, .145, .22], [0, 1.74, .94, .122, .18], [0, 1.84, 1.0, .11, .14]], l), k.barding, HD, st); b.add(loft([[0, 1.95, 1.0, .07, .05], [0, 1.92, 1.1, .1, .1], [0, 1.85, 1.2, .098, .1], [0, 1.77, 1.31, .075, .07]], l), k.barding, HD, st);
  }
  if (mid && !k.bare) {
    b.add(sph(0.06, l), dark, HD, { at: [0, 1.625, 1.435] });
    for (const s of [1, -1]) {
      b.add(new THREE.ConeGeometry(0.036, 0.13, 5), c, HD, { at: [0.052 * s, 2.03, 1.0], rot: [-0.15, 0, -0.18 * s], tint: 1 });
      if (l === 0) b.add(sph(0.021, 1), '#0c0806', HD, { at: [0.09 * s, 1.88, 1.13] });
    }
    b.add(loft([[0, 1.45, .43, .02, .06], [0, 1.62, .6, .03, .1], [0, 1.8, .76, .03, .1], [0, 1.95, .9, .028, .08], [0, 2.0, 1.02, .02, .04]], l), dark, HD);
    b.add(loft([[0, 1.36, -.93, .03, .04], [0, 1.26, -1.05, .05, .055], [0, 1.02, -1.12, .07, .075], [0, .74, -1.14, .055, .06], [0, .55, -1.14, .015, .02]], l), dark, B.TAIL);
    const sc = new THREE.CylinderGeometry(.315, .315, .66, l ? 10 : 18, 1, true, -1.45, 2.9); sc.rotateX(-Math.PI / 2); sc.scale(1.0, 1.06, 1);
    b.add(sc, k.cloth || '#7a2a22', M, { at: [0, 1.115, -.02] });
    if (l === 0) b.add(new THREE.TorusGeometry(0.115, 0.012, 4, 14), '#4a2c16', HD, { at: [0, 1.79, 1.2], rot: [0.5, 0, 0] });
  }
  for (const [x, z, up, lo] of [[0.17, 0.45, B.FL, B.FL2], [-0.17, 0.45, B.FR, B.FR2], [0.18, -0.6, B.BL, B.BL2], [-0.18, -0.6, B.BR, B.BR2]]) {
    const hind = z < 0;
    b.add(loft(hind ? [[0, 1.22, .02, .13, .2], [0, 1.02, .02, .125, .19], [0, .82, 0, .088, .13], [0, .64, -.05, .058, .08], [0, .54, -.07, .05, .06]] : [[0, 1.2, 0, .11, .15], [0, 1.0, 0, .095, .13], [0, .78, .01, .068, .09], [0, .6, .015, .056, .062], [0, .53, .01, .05, .056]], l), c, up, { at: [x, 0, z], ...r });
    b.add(loft(hind ? [[0, .6, -.07, .052, .065], [0, .5, -.07, .046, .056], [0, .3, -.05, .034, .038], [0, .14, -.03, .042, .045], [0, .06, .01, .046, .055]] : [[0, .58, .01, .052, .058], [0, .48, .005, .043, .046], [0, .28, 0, .034, .036], [0, .14, .005, .042, .044], [0, .06, .025, .046, .055]], l), c, lo, { at: [x, 0, z], ...r });
    if (mid) b.add(cyl(0.055, 0.075, 0.1, l), '#1a1410', lo, { at: [x, 0.05, z + 0.01] });
  }
}

// a pack camel: the horse's legs, a hump, a long bent neck, and two baskets full of arrows instead of a rider
function camel(b, k, l) {
  const c = k.coat, M = B.M_BODY, HD = B.M_HEAD, r = { rough: 0.85, tint: 1 }, legs = new Builder(); horse(legs, { ...k, cloth: k.cloth, bare: true }, l);
  for (let i = 0; i < legs.bone.length; i++) { b.pos.push(...legs.pos.slice(i * 3, i * 3 + 3)); b.nor.push(...legs.nor.slice(i * 3, i * 3 + 3)); b.col.push(...legs.col.slice(i * 3, i * 3 + 3)); b.mat.push(...legs.mat.slice(i * 3, i * 3 + 3)); b.bone.push(legs.bone[i]); }
  b.add(sph(0.36, l), c, M, { at: [0, 1.5, -.12], scale: [.62, 1.05, 1.05], ...r });
  b.add(loft([[0, 1.2, .5, .17, .28], [0, 1.1, .8, .125, .19], [0, 1.18, 1.06, .1, .15], [0, 1.45, 1.24, .09, .13], [0, 1.78, 1.28, .08, .11], [0, 1.96, 1.26, .06, .07]], l), c, HD, r);
  b.add(loft([[0, 1.98, 1.16, .07, .07], [0, 1.96, 1.26, .1, .11], [0, 1.92, 1.4, .09, .095], [0, 1.86, 1.55, .07, .075], [0, 1.82, 1.64, .05, .05]], l), c, HD, r);
  for (const s of [1, -1]) {
    if (l === 0) { b.add(sph(0.024, 1), '#0c0806', HD, { at: [.092 * s, 1.97, 1.34] }); b.add(new THREE.ConeGeometry(.03, .09, 5), c, HD, { at: [.07 * s, 2.08, 1.2], rot: [0, 0, -.4 * s], tint: 1 }); }
    b.add(box(.3, .52, .74), '#8a5c30', M, { at: [.44 * s, 1.16, -.12], rot: [0, 0, .06 * s] }); b.add(box(.32, .06, .76), '#5c3a1c', M, { at: [.43 * s, 1.3, -.12] });
    if (l < 2) for (let i = 0; i < 10; i++) { const x = (.36 + .16 * (i % 2)) * s, z = -.42 + .066 * i; b.add(cyl(.012, .012, .5, 2), '#d9b98a', M, { at: [x, 1.6, z] }); b.add(box(.05, .14, .012), i % 3 ? '#f4ecd8' : '#d0342a', M, { at: [x, 1.8, z] }); }
  }
}

function elephant(b, k, l) {
  const c = k.coat || '#6f6a66', c2 = '#5d5854', M = B.M_BODY, HD = B.M_HEAD, mid = l < 2, r = { rough: 0.92, tint: 1 };
  b.add(loft([[0, 1.9, -1.72, .2, .3], [0, 1.95, -1.58, .48, .62], [0, 1.92, -1.2, .7, .86], [0, 1.88, -.7, .8, .93], [0, 1.88, -.1, .83, .95], [0, 1.96, .45, .76, .9], [0, 2.1, .9, .6, .74], [0, 2.22, 1.2, .42, .52]], l), c, M, r);
  b.add(loft([[0, 2.28, .85, .4, .46], [0, 2.42, 1.15, .46, .54], [0, 2.52, 1.45, .45, .52], [0, 2.46, 1.72, .34, .42], [0, 2.32, 1.9, .23, .27]], l), c, HD, r);
  for (const s of [1, -1]) b.add(sph(0.24, l), c, HD, { at: [.15 * s, 2.86, 1.36], scale: [.95, .8, 1], ...r });
  if (mid) for (const s of [1, -1]) {
    b.add(sph(0.62, l), c2, B.EARS, { at: [0.72 * s, 2.34, 1.16], scale: [0.86, 1.0, 0.12], rot: [0, 0.55 * s, 0.1 * s], ...r });
    b.add(new THREE.TorusGeometry(0.62, 0.055, 6, l ? 6 : 12, 1.15), '#efe6cf', HD, { at: [0.26 * s, 2.55, 1.62], rot: [0, -Math.PI / 2 - 0.12 * s, Math.PI * 1.12], scale: [1, 1, 1], rough: 0.35 });
    if (l === 0) b.add(sph(0.045, 1), '#120c08', HD, { at: [0.4 * s, 2.55, 1.72] });
  }
  const T = [5, 3, 1][l] + 2;
  for (let i = 0; i < T; i++) {       // trunk segments; the shader swings them, more toward the tip
    const u = i / T, u2 = (i + 1) / T, r0 = 0.21 - 0.13 * u, r1 = 0.21 - 0.13 * u2, h = 1.75 / T;
    b.add(cyl(r0, r1, h * 1.12, l), c, B.TRUNK, { at: [0, 2.28 - 1.75 * (u + u2) / 2, 1.86 + 0.12 * Math.sin(u * 3)], ...r });
  }
  for (const [x, z, up, lo] of [[0.46, 0.72, B.FL, B.FL2], [-0.46, 0.72, B.FR, B.FR2], [0.46, -0.98, B.BL, B.BL2], [-0.46, -0.98, B.BR, B.BR2]]) {
    b.add(cyl(0.33, 0.24, 0.85, l), c, up, { at: [x, 1.1, z], ...r });
    b.add(cyl(0.235, 0.27, 0.75, l), c, lo, { at: [x, 0.37, z], ...r });
    if (l === 0) for (let i = -1; i <= 1; i++) b.add(sph(0.065, 1), '#b8ac98', lo, { at: [x + i * 0.12, 0.07, z + 0.23] });
  }
  if (mid) {
    b.add(cap(0.05, 0.9, l), c2, B.TAIL, { at: [0, 1.55, -1.62], rot: [0.15, 0, 0] });
    b.add(new THREE.SphereGeometry(1.03, SEG[l] + 4, 6, 0, Math.PI * 2, 0, Math.PI * 0.42), k.cloth || '#28407e', M, { at: [0, 1.97, -0.2], scale: [0.82, 0.87, 0.92], tint: 0 });
    b.add(new THREE.TorusGeometry(0.98, 0.045, 5, 22), k.clothTrim || '#d6a94a', M, { at: [0, 2.2, -0.2], rot: [Math.PI / 2, 0, 0], scale: [0.79, 0.9, 1], metal: 0.6, rough: 0.4 });
  }
}

function chariot(b, k, l) {
  const w = '#6b4423';
  b.add(box(1.1, 0.08, 1.0), w, B.M_BODY, { at: [0, 0.72, -2.1] });
  b.add(box(1.1, 0.75, 0.07), k.cloth || '#6a2f7a', B.M_BODY, { at: [0, 1.1, -1.6] });
  for (const s of [1, -1]) {
    b.add(box(0.06, 0.62, 0.95), k.cloth || '#6a2f7a', B.M_BODY, { at: [0.55 * s, 1.04, -2.08] });
    b.add(new THREE.TorusGeometry(0.62, 0.05, 5, [20, 12, 8][l]), '#3b2614', B.M_BODY, { at: [0.72 * s, 0.66, -2.1], rot: [0, Math.PI / 2, 0] });
    if (l < 2) for (let i = 0; i < 4; i++) b.add(box(0.03, 1.2, 0.04), w, B.M_BODY, { at: [0.72 * s, 0.66, -2.1], rot: [i * Math.PI / 4, 0, 0] });
    b.add(new THREE.ConeGeometry(0.06, 1.0, 4), '#d3d8da', B.M_BODY, { at: [1.28 * s, 0.66, -2.1], rot: [0, 0, -Math.PI / 2 * s], metal: 0.95, rough: 0.2 });
  }
  b.add(cyl(0.035, 0.035, 2.4, 1), w, B.M_BODY, { at: [0, 0.9, -0.5], rot: [Math.PI / 2, 0, 0] });
}

// a general's breastplate: chest muscles, a badge, gold edges, shoulder plates and leather strips over the skirt
function plate(b, k, l, o, body) {
  const g = { metal: .92, rough: .28 }, trim = k.trim || '#ffc83a';
  for (const s of [1, -1]) {
    b.add(sph(0.1, l), k.armorColor, body, { at: o(.07 * s, 1.31, .098), scale: [1.02, .62, .56], ...g });
    b.add(sph(0.105, l), trim, body, { at: o(.228 * s, 1.4, 0), scale: [1.05, .72, 1.12], ...g });
  }
  b.add(sph(0.05, l), k.badge || trim, body, { at: o(0, 1.2, .165), scale: [1.15, 1.15, .45], ...g });
  b.add(new THREE.TorusGeometry(.105, .016, 5, 18), trim, body, { at: o(0, 1.46, 0), rot: [Math.PI / 2, 0, 0], ...g });
  for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; b.add(box(.062, .26, .014), i % 2 ? '#fff4dc' : k.tunic, body, { at: o(Math.sin(a) * .225, .9, Math.cos(a) * .19), rot: [-.16 * Math.cos(a), a, .16 * Math.sin(a)] }); b.add(sph(.02, 1), trim, body, { at: o(Math.sin(a) * .245, .775, Math.cos(a) * .21), ...g }); }
  b.add(new THREE.TorusGeometry(.2, .02, 5, 20), trim, body, { at: o(0, 1.03, 0), rot: [Math.PI / 2, 0, 0], scale: [1.04, .86, 1], ...g });
}

// the men at the horizon, a few pixels high: a coat, a head, legs that walk, and the colour of the shield. A tenth of the work of the plainest whole figure
function farMan(b, k) {
  const top = k.armor !== 'none' ? k.armorColor : k.tunic, sd = k.shield, s = sd?.shape === 'round' ? [.5, .5] : [.46, .9];
  b.add(new THREE.CylinderGeometry(.19, .15, .42, 5, 1, true), top, B.BODY, { at: [0, 1.2, 0], tint: k.armor === 'none' ? 1 : 0 }).add(new THREE.CylinderGeometry(.16, .26, .36, 5, 1, true), k.tunic, B.BODY, { at: [0, .86, 0], tint: 1 });
  b.add(new THREE.OctahedronGeometry(.15), k.skin, B.HEAD, { at: [0, 1.56, 0], tint: .5 }).add(new THREE.ConeGeometry(.17, .22, 5, 1, true), k.helmet ? k.helmetColor : k.hair || k.helmetColor, B.HEAD, { at: [0, 1.7, 0] });
  for (const [x, th] of [[.1, B.THIGH_L], [-.1, B.THIGH_R]]) b.add(new THREE.CylinderGeometry(.09, .06, .8, 3, 1, true), k.legs === 'trousers' ? k.legColor : k.skin, th, { at: [x, .4, 0] });
  if (sd) b.add(new THREE.BoxGeometry(s[0], s[1], .05), sd.color, B.BODY, { at: [.26, 1.05, .22], rot: [0, .4, 0] });
  if (k.weapon === 'spear') b.add(new THREE.CylinderGeometry(.02, .02, 2.3, 3, 1, true), '#6b4a2a', B.BODY, { at: [-.3, 1.3, .1] });
}
export function figure(look, level) {
  const b = new Builder();
  if (level === 3) { if (!look.mount) { farMan(b, look); return b.build(); } level = 2; }
  if (look.camel) camel(b, look, level);
  else if (look.mount === 'horse') { horse(b, look, level); human(b, look, level, { dy: 0.62, mounted: true, z0: -0.04 }); }
  else if (look.mount === 'elephant') { elephant(b, look, level); human(b, look, level, { dy: 2.0, mounted: true, z0: 0.72 }); }
  else if (look.mount === 'chariot') {
    chariot(b, look, level);
    const side = new Builder(); horse(side, look, level);
    for (const dx of [-0.42, 0.42]) for (let i = 0; i < side.bone.length; i++) {
      b.pos.push(side.pos[i * 3] + dx, side.pos[i * 3 + 1], side.pos[i * 3 + 2] + 0.35);
      b.nor.push(side.nor[i * 3], side.nor[i * 3 + 1], side.nor[i * 3 + 2]);
      b.col.push(side.col[i * 3], side.col[i * 3 + 1], side.col[i * 3 + 2]);
      b.mat.push(side.mat[i * 3], side.mat[i * 3 + 1], side.mat[i * 3 + 2]); b.bone.push(side.bone[i]);
    }
    human(b, look, level, { dy: 0.76, z0: -2.1 });
  } else human(b, look, level);
  return b.build();
}

// ---------------------------------------------------------------- vertex animation
// iPos: x, y, z, heading · iAct: gait phase, gait amount 0..1.6 (1 = march, above = run), fight 0..1, fall 0..1. Fall 3 and more: head over heels downhill, 3 + turns; then z says how curled up he is, and `weapon lowered` how steep the ground is
// iVar: random, colour shift, scale, weapon lowered 0..1
// z0: how far behind the middle of the mount its rider sits; mz: how far its animals stand ahead of it (both as built in figure())
// how far the legs turn (radians) for every metre: a whole step pattern is 2 pi. For men on foot the ready-made walk and run say how long their steps are, so nobody slides
const STRIDE = { horse: 1.35, chariot: 1.35, elephant: 1.5 };
export const pace = (kind, run) => kind === 'foot' ? Math.PI * 2 / (CLIPS.walk.metres * (1 - run) + CLIPS.run.metres * run) : Math.PI / STRIDE[kind] * (1 - .35 * run);
const PIVOTS = {
  foot: { hip: 0.92, knee: 0.5, sh: 1.4, neck: 1.52, dy: 0, kind: 0, z0: 0, mz: 0 },
  horse: { hip: 1.05, knee: 0.56, sh: 1.4 + 0.62, neck: 1.52 + 0.62, dy: 0.62, kind: 1, z0: -0.04, mz: 0 },
  elephant: { hip: 1.5, knee: 0.72, sh: 1.4 + 2.0, neck: 1.52 + 2.0, dy: 2.0, kind: 2, z0: 0.72, mz: 0 },
  chariot: { hip: 1.05, knee: 0.56, sh: 1.4 + 0.76, neck: 1.52 + 0.76, dy: 0.76, kind: 3, z0: -2.1, mz: 0.35 },
};
const MOVES = (() => {     // the ready-made movements as a picture: a row for every frame, two dots for every joint
  const raw = Uint8Array.from(atob(DATA), c => c.charCodeAt(0)), whole = new Int16Array(raw.buffer), w = Object.keys(JOINTS).length * 2, t = new THREE.DataTexture(Float32Array.from(whole, v => v / 8191), w, whole.length / 4 / w, THREE.RGBAFormat, THREE.FloatType);
  t.needsUpdate = true; return t;
})();
const vec = a => `vec${a.length}(${a.map(v => v.toFixed(4))})`;
const KIT = /* glsl */`
uniform highp sampler2D uMoves;
const vec3 JOINT[${Object.keys(JOINTS).length}] = vec3[](${Object.values(JOINTS).map(vec)});
${Object.keys(JOINTS).map((n, i) => `#define J_${n} ${i}`).join('\n')}
${Object.entries(CLIPS).map(([n, c]) => `const vec2 M_${n} = ${vec([c.first, c.frames])};`).join('\n')}
vec3 mix_[8]; int parts = 0;     // the movements a man is in the middle of: where in the table, and how much of each
void take(vec2 clip, float u, float much){ if(much>.004 && parts<8){ mix_[parts++] = vec3(clip.x + clamp(u,0.,1.)*(clip.y-1.), clip.x+clip.y-1., much); } }
void fade(float k){ for(int i=0;i<parts;i++) mix_[i].z *= k; }     // makes room for the next movement
void follow(inout vec3 p, inout vec3 n, int j){     // a point of the standing body goes where its joint goes
  vec4 q=vec4(0.); vec3 at=vec3(0.); float all=0.;
  for(int i=0;i<parts;i++){ float a=floor(mix_[i].x), k=mix_[i].x-a; int y=int(a+.5), y2=int(min(a+1.,mix_[i].y)+.5);
    vec4 A=texelFetch(uMoves,ivec2(j*2,y),0), B=texelFetch(uMoves,ivec2(j*2,y2),0); B*=dot(A,B)<0.?-1.:1.; A=mix(A,B,k); A*=dot(A,q)<0.?-1.:1.; q+=A*mix_[i].z;
    at+=mix(texelFetch(uMoves,ivec2(j*2+1,y),0).xyz, texelFetch(uMoves,ivec2(j*2+1,y2),0).xyz, k)*mix_[i].z; all+=mix_[i].z; }
  q=normalize(q); p-=JOINT[j]; p+=2.*cross(q.xyz,cross(q.xyz,p)+q.w*p); p+=at/all; n+=2.*cross(q.xyz,cross(q.xyz,n)+q.w*n);
}
`;
const ANIM = KIT + /* glsl */`
attribute vec4 iPos; attribute vec4 iAct; attribute vec4 iVar; attribute float aBone; attribute vec3 aMat;
uniform float uTime, uHip, uKnee, uSh, uNeck, uKind, uWind, uZ0, uMz;
uniform vec2 uBrow;                        // how far a main character lifts his brows, and how high they get at most: what goes higher slips under the rim of his helmet
uniform vec2 uArms;                         // what they carry: a shield, something on a long pole
uniform float uCheer;                       // shouting and shaking weapons, each man in his own time
uniform vec3 uFeel;                         // main characters only: brows (0 stern, -1 sad), brows lifted, and how much they move while they stand
uniform vec4 uPose;                         // acting, close-ups only: speaking, weapon arm, open hand, nod (each about 0..1)
varying vec3 vMat; varying float vRand; varying float vShift; varying vec3 vP0;
void rx(inout vec3 p, inout vec3 n, float py, float pz, float a){ float c=cos(a), s=sin(a);
  p.yz -= vec2(py,pz); p.yz = vec2(c*p.y - s*p.z, s*p.y + c*p.z); p.yz += vec2(py,pz); n.yz = vec2(c*n.y - s*n.z, s*n.y + c*n.z); }
void ry(inout vec3 p, inout vec3 n, float px, float pz, float a){ float c=cos(a), s=sin(a);
  p.xz -= vec2(px,pz); p.xz = vec2(c*p.x + s*p.z, -s*p.x + c*p.z); p.xz += vec2(px,pz); n.xz = vec2(c*n.x + s*n.z, -s*n.x + c*n.z); }
void rz(inout vec3 p, inout vec3 n, float py, float a){ float c=cos(a), s=sin(a);
  p.y -= py; p.xy = vec2(c*p.x - s*p.y, s*p.x + c*p.y); p.y += py; n.xy = vec2(c*n.x - s*n.y, s*n.x + c*n.y); }
bool is(float b){ return abs(aBone-b)<.5; }
bool has(float o, float r){ float a=fract(r*13.37), b=fract(r*29.1), c=fract(r*51.7); return o<1.5 ? a<.30 : o<2.5 ? a>.30&&a<.46 : o<3.5 ? b<.6 : o<4.5 ? b>=.6 : o<5.5 ? c<.74 : a>.46&&a<.60; }
void animate(inout vec3 p, inout vec3 n){
  float ph=iAct.x, w=min(iAct.y,1.), run=clamp(iAct.y-1.,0.,.6)/.6, ft=iAct.z, r=iVar.x, tt=uTime*(3.2+r*1.6)+r*40.;
  // a duel (fight 3 and more, see duel() in stage.js): 3 + 2 x which movement + how far through it: 0 ready, 1-5 a blow, 6 his shield takes one, 7 he is hit himself, 8 he fights nobody and holds something in both hands: part 0 at his belt, 1 at his mouth (the same sums as inHands() in places.js)
  bool duel=ft>2.5; float part=0.; int what=0; if(duel){ what=int(floor((ft-3.)*.5)); part=ft-3.-2.*float(what); ft=1.; }
  bool holds=what==8; if(holds){ duel=false; ft=0.; }
  // a crowd that shouts: a few throw up both arms, some shake their weapon over their heads, the others stand there and look, so that no two neighbours do the same
  float way0=fract(r*83.7), jubel=step(way0,.17), shake0=step(.17,way0)*step(way0,.55)*uCheer*(1.-ft)*step(iAct.w,0.)*step(uKind,.5);
  float cheer = iAct.w>0. ? 0. : uCheer*(uKind<.5 ? step(way0,.55) : 1.)*(1.-ft)*pow(max(0., sin(uTime*(5.+r*1.5)+r*40.)), 2.);
  float breathe = sin(uTime*1.7+r*20.)*.006*(1.-w);
  bool handL = is(6.), pole = is(29.)||is(22.), handR = is(7.)||is(28.)||pole, armL = handL||is(26.), armR = handR||is(27.);
  bool rider = uKind>.5 && (aBone<8.5||armL||armR);
  // a blow: he winds up slowly and waits, strikes in three frames, goes a little too far, stands in it and comes back. Each time another one: a chop, a cut from the side or a thrust. Work (fight above 1): always the same chop, on a post
  float work=step(1.01,ft), turn=uTime*(.5+.22*r)*(1.+.5*work)+r*9., cy=duel ? (what>0 && what<6 ? part : 0.) : fract(turn), way=mix(fract(sin(floor(turn)*12.99+r*78.2)*437.5),0.,work); ft=min(ft,1.);     // stage.js knows this clock too: beat()
  float after=max(cy-.535,0.), wind=ft*smoothstep(.02,.4,cy)*(1.-smoothstep(.47,.52,cy)), blow=ft*(smoothstep(.485,.535,cy)*(1.-smoothstep(.62,.97,cy))+.16*sin(after*46.)*exp(-after*13.));
  if(duel) way=what==2 ? .5 : what==4 ? .9 : what==3 ? .65 : .1;
  float chop=step(way,.42), cut=step(.42,way)*step(way,.74), stab=1.-chop-cut;
  float cyB=fract(cy+.35+.3*fract(r*43.)), hurt=ft*(1.-work)*smoothstep(0.,.045,cyB)*(1.-smoothstep(.07,.4,cyB))*step(.35,fract(r*17.7+floor(turn)*.37)), guard=ft*(1.-work)*smoothstep(0.,.06,cyB)*(1.-smoothstep(.12,.3,cyB))-hurt;     // some of the time he takes one, otherwise his shield does
  if(duel){ float now=smoothstep(0.,.08,part)*(1.-smoothstep(.55,1.,part)); hurt=what==7 ? now : 0.; guard=what==6 ? now : 0.; }
  float lean=fract(r*7.31), swing=.65+.75*fract(r*23.17), late=ph-.45;     // who he is: some lean, some swing their arms
  // men on foot: which ready-made movements he is in, how far, and how much of each
  bool foot = uKind<.5;
  if(foot){
    float hit=ft*(1.-work)*step(.35,fract(r*17.7+floor(turn)*.37))*smoothstep(0.,.05,cyB)*(1.-smoothstep(.3,.42,cyB)), block=ft*(1.-work)*smoothstep(0.,.06,cyB)*(1.-smoothstep(.25,.36,cyB))-hit, loud=jubel*uCheer*(1.-ft)*step(iAct.w,0.), f=iAct.w;
    if(f<=0. || f>1. || f<.12){
      take(M_idle, fract(uTime*(.75+.3*lean)+r*7.), 1.-w); take(swing>1.02 ? M_walk : M_walk_b, fract(ph/6.2831853), w*(1.-run)); take(fract(r*51.3)<.5 ? M_run : M_run_b, fract(ph/6.2831853), w*run);     // not everybody walks and runs alike
      if(loud>0.){ fade(1.-loud); take(M_cheer, fract(uTime*(.55+.25*lean)+r*11.), loud); }
      if(duel){
        fade(0.); parts=0; float b=what==0 ? 0. : what<6 ? smoothstep(0.,.16,part)*(1.-smoothstep(.78,1.,part)) : smoothstep(0.,.1,part)*(1.-smoothstep(.6,1.,part));
        take(M_ready, fract(uTime*.8+r*5.), 1.-b); take(what==1 ? M_chop : what==2 ? M_slice : what==3 ? M_sweep : what==4 ? M_stab : what==5 ? M_heave : what==6 ? M_blocked : M_hit, part, b);
      } else if(ft>0.){
        fade(1.-ft); float b=ft*(work>.5 ? 1. : smoothstep(0.,.15,cy)*(1.-smoothstep(.72,.95,cy)));     // between two blows he stands ready behind his shield
        take(M_ready, fract(uTime*.8+r*5.), ft-b); take(work>.5 ? M_knock : uArms.y>.5 || way>.72 ? M_stab : way<.24 ? M_chop : way<.4 ? M_heave : way<.58 ? M_slice : M_sweep, cy, b);
      }
      if(duel){} else if(hit>0.){ fade(1.-hit); take(M_hit, cyB/.42, hit); } else if(block>0.){ fade(1.-block); take(M_blocked, cyB/.36, block); }
    }
    if(f>0. && f<=1.){ float k=min(f/.12,1.); fade(1.-k); take(fract(r*91.7)<.5 ? M_fall : M_fall_b, f, k); }
  }
  // faces. Everybody blinks and looks about; what happens to a man shows by itself: scared when he flees, is hit or falls, straining when he strikes or takes a blow; and whoever is being quoted speaks
  bool head = is(1.)||is(23.)||is(24.)||is(25.)||is(30.)||is(31.), browMan = is(30.);
  float worried=step(.6,fract(r*29.1)), falling=smoothstep(0.,.06,iAct.w), scare=max(max(hurt,falling), worried*run), strain=(1.-scare)*max(max(blow,guard), .7*wind), flee=worried*run*(1.-falling);
  if(is(25.)||browMan){ float s=p.x>0.?1.:-1., cx=.073*s, cy=uNeck+.343, a=((browMan ? clamp(uFeel.x*.62-.54*worried-.3*scare*(1.-.4*worried), -.8, .3) : uFeel.x*.62) + .2*strain)*s, c=cos(a), q=sin(a); p.xy-=vec2(cx,cy); p.xy=vec2(c*p.x-q*p.y,q*p.x+c*p.y)+vec2(cx,cy+(browMan ? min(.016, max(.012*worried+.01*scare, .012*uFeel.y)) : uBrow.x*uFeel.y)-.012*strain); if(!browMan && p.y>uNeck+uBrow.y){ p.y=uNeck+uBrow.y; p.z-=.07; } }
  if(is(23.)||is(31.)){ float s=p.x>0.?1.:-1., shut=.252+uNeck, c=abs(fract(uTime*.29+r*7.)-.5)/.29, g=floor(uTime*(.8+1.6*flee)+r*17.), look=fract(sin(g*12.99+r*78.2)*437.5)-.5;
    if(is(31.)){ p.x+=look*.03; p.y-=.012*flee; }
    vec2 e=vec2(.071*s,uNeck+.27); p.xy=e+(p.xy-e)*vec2(1.+.16*scare, is(31.) ? 1.-.3*strain : 1.+.32*scare-.45*strain);
    p.y=iAct.w>.6 ? mix(p.y,shut,.9) : mix(p.y, shut, .9*(1.-smoothstep(.04,.11,c))); }
  if(is(24.)){ float m=uNeck+.139, talk=.3+.7*abs(sin(uTime*10.)*sin(uTime*6.1+1.)), o=max(max(uPose.x,.75*run*step(uKind,.5))*talk, max(1.15*scare*(.8+.2*talk), max(.9*blow,.35*strain)))*(1.-step(.75,iAct.w)*.7); p.y=m+(p.y-m)*(.2+1.1*o); p.x*=1.-.25*scare+.15*strain; }
  // arms and weapons
  bool man = aBone<8.5||armL||armR||is(22.)||head;
  if(man){
    vec3 a=p, b=n;
    float low = max(iVar.w,0.), el=1.13+uSh-1.4, ez=uZ0+.045;                       // low: spear levelled
    float idle = (1.-w)*(1.-ft)*pow(max(0.,sin(uTime*.55+r*47.)),10.);       // now and then somebody moves his shoulders and settles again
    float sw = -cos(late)*w*(1.-low)*swing;     // minus: forward, together with the left leg, and a little behind it
    if(armR){
      float hit = mix(chop*(-.55*wind+1.5*blow) + cut*(.75*wind+1.25*blow) + stab*(1.05*wind+1.5*blow), .5*wind-.35*blow, low);
      float eb = -.12-(.2+.7*run)*w*(1.-low) + .25*run*sw + hit - .35*uPose.y*(1.+.35*sin(uTime*2.7)) - cheer*.5 + .25*idle;
      float sb = (.3+.45*run)*sw + mix(chop*(-1.8*wind-.85*blow) + cut*(-.35*wind-.95*blow) + stab*(.6*wind-1.3*blow), .45*wind-.5*blow, low) + ft*.1*sin(tt*.5) - .6*uPose.y - cheer*.7 - shake0*1.75 + .3*hurt - .15*guard;
      if(handR){ if(pole) rx(p,n,uSh-.31,.3+uZ0, mix(-.92*(eb+sb), 1.45-eb-sb-.34*blow+.16*wind-.14*ft, low));     // an upright spear stays upright and a levelled one level, whatever the arm does
        rx(p,n,el,ez,eb); }
      rx(p,n,uSh,uZ0,sb); ry(p,n,-.2,uZ0,(1.-low)*cut*(-1.*wind+.75*blow)); p.y += cheer*.1; p.z += low*(.34*blow-.22*wind); }
    if(armL){
      if(handL) rx(p,n,el,ez, -(.1+.35*run)*w - .3*uPose.z*(1.+.4*sin(uTime*3.1)) - .25*ft - .35*guard - .2*idle - .5*work);
      rx(p,n,uSh,uZ0, (.18+.2*run)*cos(late)*w*swing - ft*(.18+.1*sin(tt*.7+1.)) - .5*hurt - .55*guard + .35*blow - .55*uPose.z - cheer*.35); ry(p,n,.2,uZ0, .6*uPose.z - .25*wind + .3*guard); }
    if(holds){ float s=p.x>0. ? 1. : -1.; p=a; n=b; if(handL||handR){ ry(p,n,.265*s,uZ0+.045,-.5*s); rx(p,n,el,ez,-.25*part); } if(armL||armR) rx(p,n,uSh,uZ0,-1.2*part); }
    if(foot){     // the ready-made movement; an arm that levels a spear, carries a shield or points at something does that instead
      float own = armR ? max(max(low, smoothstep(0.,.3,shake0)), smoothstep(0.,.5,abs(uPose.y))) : armL ? max(uArms.x*mix(.75-.4*run,.6,ft)*(1.-jubel*uCheer), smoothstep(0.,.5,abs(uPose.z))) : 0.; if(iVar.w<0.) own=.85; if(holds) own=1.; own *= 1.-smoothstep(0.,.12,iAct.w);     // who bows lets his arms hang
      if(armL||armR){
        int j = is(26.) ? J_upper_l : is(27.) ? J_upper_r : handL ? J_fore_l : is(28.) ? J_fore_r : J_hand_r;
        if(pole){ vec3 g=JOINT[J_hand_r], m=g, o=n, c=a; follow(m,o,J_hand_r); follow(a,b,j); float up=(1.-ft)*(1.-smoothstep(0.,.3,iAct.w)); a=mix(a,c-g+m,up); b=mix(b,n,up); }     // who only walks holds his spear upright
        else follow(a,b,j);
        if(own>0.){ follow(p,n,J_chest); p=mix(a,p,own); n=normalize(mix(b,n,own)); } else { p=a; n=b; }
      }
    }
    // the trunk bends and turns above the hips, against the legs and a little after them: this is where the weight is seen
    float up=clamp((p.y-(uSh-.52))/.4,0.,1.); if(armL||armR||head||is(8.)||is(22.)) up=1.;
    float twist = foot ? .1*idle : .7*((.14+.1*run)*cos(ph-.2)*w + (.55*chop+.8*cut+.45*stab)*wind - (.55*chop+.95*cut+.6*stab)*blow + .25*hurt*sin(r*70.) + .15*idle), bend = foot ? (.09+.16*run)*(lean-.4)*w : .05*w - .1*wind + .22*blow - .25*hurt;
    if(head){ rx(p,n,uNeck,uZ0, .2*uPose.w - (foot ? 0. : .3*hurt) - (foot ? 0. : .1*run*w) + .1*(lean-.4)*w); ry(p,n,0.,uZ0, (.28*sin(uTime*.6+r*30.)*(1.-w) + .12*ft*sin(tt) + .5*idle*sin(r*99.) + (foot ? 1.05*flee*pow(max(0.,sin(uTime*1.7+r*61.)),3.)*(fract(r*83.)<.5?-1.:1.) : 0.)) ); }     // the eyes stay where he looks; who flees looks over his shoulder
    if(is(8.)){ float d=clamp((uSh+.06-p.y)/1.05,0.,1.); p.z -= d*(.12+.34*w+.35*run) + d*.07*sin(uTime*5.+d*5.+r*20.) + d*d*.12*w*sin(ph*2.+d*3.); p.x += d*.04*sin(uTime*3.3+r*9.) - d*.1*sin(ph)*w*(uKind<.5?1.:0.); if(uKind>.5){ p.z -= d*.42; p.y += d*d*.34; } }     // a rider's cloak lies over the back of the horse
    if(is(22.)){ float d=clamp((3.45-p.y)/1.15,0.,1.); p.z -= d*(.18+.3*w)+d*.13*sin(uTime*4.2+d*4.+p.x*3.+r*9.); n.z += .5*cos(uTime*4.2+d*4.+p.x*3.); }
    if(foot && iVar.w<0.) rx(p,n,.95,uZ0, -iVar.w*(armL||armR||head ? 1. : smoothstep(.82,1.15,p.y)));     // low below 0: he bows, that many radians
    if(foot && !armL && !armR){
      if(is(2.)||is(3.)) p.xz=mix(p.xz, vec2(p.x>0.?.08:-.08,0.), .45*smoothstep(.66,.84,p.y));     // the hip stays under the cloth
      vec3 a=p, b=n; follow(p,n, head ? J_head : is(2.) ? J_thigh_l : is(3.) ? J_thigh_r : is(4.) ? (p.y<.14 ? J_foot_l : J_shin_l) : is(5.) ? (p.y<.14 ? J_foot_r : J_shin_r) : J_chest);
      if(is(0.)){ float k=clamp((a.y-.88)/.35,0.,1.); if(k<1.){
        float skirt=.85*smoothstep(.92,.66,a.y); vec3 l=a, r2=a, m=b, o=b; follow(a,b,J_pelvis);
        if(skirt>0.){ float s=smoothstep(-.1,.1,l.x); follow(l,m,J_thigh_l); follow(r2,o,J_thigh_r); a=mix(a,mix(r2,l,s),skirt); b=normalize(mix(b,mix(o,m,s),skirt)); }     // a tunic goes with the knees under it
        p=mix(a,p,k); n=normalize(mix(b,n,k)); } }     // the waist bends, it does not break
    }
    ry(p,n,0.,uZ0, up*twist); rx(p,n,uSh-.5,uZ0, up*bend);
    if(uFeel.z>0.){ float k=uFeel.z*(1.-w), u2=clamp((p.y-uSh+.5)/.5,0.,1.); ry(p,n,0.,uZ0, u2*k*(.13*sin(uTime*.9)+.1*(uPose.y-uPose.z))); rx(p,n,uSh-.5,uZ0, k*(.05*sin(uTime*.7+1.)+.13*max(uPose.y,uPose.z))); p.z += k*u2*.012*sin(uTime*1.9); }
  }
  // a main character who stands: weight on one leg, then on the other, with the feet where they are
  if(uKind<.5 && uFeel.z>0.){ float k=uFeel.z*(1.-w), s=sin(uTime*.8), h=clamp(p.y/.9,0.,1.); if(is(3.)||is(5.)) { rx(p,n,uHip,0.,-.2*k); if(is(5.)) rx(p,n,uKnee,0.,.26*k); } p.x += k*.05*s*h; p.y -= k*.012*s*s*h; }
  // mounts
  if(uKind>.5){
    float big = uKind>1.5&&uKind<2.5 ? 1. : 0.;
    float A = mix(.5+.62*run, .36, big)*w, K = mix(1.0+.95*run,.55,big)*w;
    float gal = run*(1.-big);
    float pf = ph, o1 = mix(3.14, .7, gal), o2 = mix(1.57, 2.7, gal), o3 = mix(4.71, 3.3, gal);
    float a=-1., kk=0.; float zz=big>.5?.72:.45+uMz, zb=big>.5?-.98:-.6+uMz;
    if(is(11.)||is(15.)){a=pf;} if(is(12.)||is(16.)){a=pf+o1;} if(is(13.)||is(17.)){a=pf+o2;zz=zb;} if(is(14.)||is(18.)){a=pf+o3;zz=zb;}
    if(aBone>10.5&&aBone<18.5){ kk=K*max(0.,cos(a+.3)); if(aBone>14.5) rx(p,n,uKnee,zz, zz<uMz? kk*.75 : kk*1.1); rx(p,n,uHip,zz,-A*sin(a)); }
    if((is(11.)||is(15.)) && big<.5){ float k=uFeel.z*(1.-w)*pow(max(0.,sin(uTime*.9+r*9.)),6.)*(.6+.4*sin(uTime*9.)); if(is(15.)) rx(p,n,uKnee,zz,1.1*k); rx(p,n,uHip,zz,-.7*k); }     // an impatient horse paws the ground
    if(is(19.)) { ry(p,n,0.,-1.+uMz, .35*sin(uTime*2.3+r*9.)); rx(p,n,1.4,-.9+uMz, .55*gal+.1*w); }
    if(is(20.)){ float d=clamp((2.35-p.y)/1.75,0.,1.); float up=ft; rx(p,n,2.3,1.86, -d*(.35+.25*sin(uTime*1.1+r*8.)) - up*d*1.5); p.x += d*d*.35*sin(uTime*1.4+r*7.); }
    if(is(21.)) ry(p,n,0.,1.1, sign(p.x)*(.3*sin(uTime*2.+r*6.)+.25*run));
    float rock = mix(.035*w+.15*gal, .04*w, big)*sin(ph+.6);
    if(big<.5 && !man && !(aBone>10.5&&aBone<18.5)) { float zc=max(p.z-uMz,-1.1); p.y -= .16*gal*sin(ph+1.4)*(zc*zc-.25); }     // the back bends and stretches with every jump
    if(is(10.)||is(20.)||is(21.)) rx(p,n,1.5,.6+uMz, (.1*w+.09*gal)*sin(ph+1.9)+.05*sin(uTime*.9+r*12.)*(1.-w) - ft*.12*big + uFeel.z*(1.-w)*.22*pow(max(0.,sin(uTime*1.1+r*5.)),8.)*sin(uTime*11.));
    if(uKind>2.5 && (man || p.z<-.9)){ float j=w*(.02+.035*run)*sin(ph*2.+r*9.); p.y += j*smoothstep(-.9,-1.5,p.z); if(man) rx(p,n,uSh-.6,uZ0,.16*gal+j*1.5); }     // a cart rolls and jolts, it does not gallop
    else if(!(aBone>10.5&&aBone<18.5)) { rx(p,n,1.2,0.,rock); p.y += .02*w*abs(sin(ph*.5+.3)) + gal*(.25*pow(.5+.5*sin(ph+2.1),1.4)-.07);
      if(man) { rx(p,n,uSh-.5,uZ0, .2*gal-.13*gal*sin(ph+.2)); p.y += gal*.05*sin(ph+1.2); } }     // a gallop: one long float, one heavy landing, and the rider leans into it
  } else p.y += breathe*step(.9,p.y);
  if(aMat.y>1.05 && !has((aMat.y-1.)*10., r)) p=vec3(0.,uNeck,0.);     // this man has no beard, or no plume
  // casualties: topple about the feet, then settle
  float f=iAct.w;
  if(f>1.){ // a main character is thrown from the saddle: the animal rears, he slides off and hits the ground, and it stays beside him
    float e=f-1., up=sin(3.1416*clamp(e/.75,0.,1.)), g=clamp((e-.16)/.42,0.,1.), hit=e>.58 ? .07*abs(sin((e-.58)*15.))*(1.-smoothstep(.58,.95,e)) : 0.;
    if(uKind<.5) { rx(p,n,0.,0.,-g*g*1.5); p.y=max(p.y,.0)*mix(1.,.8,g)+hit+.07*g; }
    else if(!man){ if(is(11.)||is(12.)||is(15.)||is(16.)) rx(p,n,uHip,.45+uMz,-.9*up); if(uKind<1.5) rx(p,n,.1,-.6+uMz,-.5*up); }
    else { float seat=uSh-.55, fly=sin(3.1416*clamp(e/.6,0.,1.)); if(armL||armR) rx(p,n,uSh,uZ0,-1.9*fly-(armR?.9:.2)*g); if(head) rx(p,n,uNeck,uZ0,.5*fly-.25*g); if(p.y>seat+.1) rx(p,n,seat+.1,uZ0,-.45*fly+.3*g); float to=uPose.x<0. ? -1. : 1.; if(uKind<1.5) rx(p,n,.1,-.6+uMz,-.5*up*(1.-g)); rz(p,n,seat, -1.62*g*to); p.y += (.24-seat)*g*g + hit; p.x += 1.8*g*to;     // on the side where the camera is
      if(armL||armR){ float fl=sin(3.1416*clamp(e/.6,0.,1.)); p.y += .2*fl; p.z += .1*g; } if(is(8.)) p.y=max(p.y,.03); }
  } else if(f>0. && foot) ry(p,n,0.,0., (fract(r*37.3)-.5)*2.4*smoothstep(.1,.6,f));     // no two of them end up lying the same way
  else if(f>0.){     // the horse goes down in front, rolls over, and the rider is thrown clear
    float q=clamp((f-.16)/.42,0.,1.), e=q*q*(.55+.45*q), flop=max(f-.58,0.), thump=.045*exp(-flop*16.)*abs(sin(flop*26.)), limp=smoothstep(.52,.74,f)+.35*exp(-flop*12.)*sin(flop*30.), side=r>.5?1.:-1., fly=smoothstep(0.,.2,f)*(1.-smoothstep(.58,.7,f));
    float dive=sin(3.1416*clamp(f/.75,0.,1.));
    if(is(11.)||is(12.)||is(15.)||is(16.)) { if(aBone>14.5) rx(p,n,uKnee,.45+uMz,1.5*dive+.7*limp); rx(p,n,uHip,.45+uMz,-.8*dive-.3*limp); }
    if(is(13.)||is(14.)||is(17.)||is(18.)) rx(p,n,uHip,-.6+uMz,.5*dive);
    if(is(10.)||is(20.)||is(21.)) rx(p,n,1.4,.6+uMz,.5*dive+.25*limp);
    if(man){ if(armL||armR) rx(p,n,uSh,uZ0,-2.2*fly-(armR?.8:.1)*limp); rx(p,n,uSh-.5,uZ0,.9*e); p.z += 1.5*e*(1.-.3*step(1.5,uKind)); p.y -= (uSh-1.35)*e*.55; }
    else { rx(p,n,.1,-.6+uMz,.34*dive); p.y -= .3*dive*clamp((p.z-uMz+.6)/1.2,0.,1.); }
    rz(p,n,0., side*e*1.5); p.y=max(p.y+e*.12+thump,.0);
  }
  p *= iVar.z;
  float c=cos(iPos.w), s=sin(iPos.w);
  p.xz = vec2(c*p.x + s*p.z, -s*p.x + c*p.z); n.xz = vec2(c*n.x + s*n.z, -s*n.x + c*n.z);
  p += iPos.xyz;
  vMat=aMat; vP0=position; vRand=r; vShift=iVar.y;
}`;

export function crowdMaterial(kind, shared, tag, coats, envIntensity = 1, pose = new THREE.Vector4(), cheer = { value: 0 }, feel = new THREE.Vector3(), arms = new THREE.Vector2(), brow = new THREE.Vector2(.035, 9)) {
  const pv = PIVOTS[kind || 'foot'];
  const uniforms = { uMoves: { value: MOVES }, uTime: shared.uTime, uHip: { value: pv.hip }, uKnee: { value: pv.knee }, uSh: { value: pv.sh }, uNeck: { value: pv.neck }, uKind: { value: pv.kind }, uWind: { value: 1 }, uZ0: { value: pv.z0 }, uMz: { value: pv.mz }, uPose: { value: pose }, uFeel: { value: feel }, uCheer: cheer, uArms: { value: arms }, uBrow: { value: brow }, uTac: shared.uTac, uTag: { value: new THREE.Color(tag) } };
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.FrontSide, envMapIntensity: envIntensity });
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + ANIM)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normal; vec3 aP = position; animate(aP, objectNormal);')
      .replace('#include <begin_vertex>', 'vec3 transformed = aP;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vMat; varying float vRand; varying float vShift; varying vec3 vP0; uniform float uTac; uniform vec3 uTag;')
      .replace('#include <color_fragment>', `#include <color_fragment>
        float k = fract(vRand*7.13); if (abs(vMat.z-.5)<.1) diffuseColor.rgb *= mix(vec3(.60,.50,.44), vec3(1.16,1.10,1.06), fract(vRand*19.7)); else diffuseColor.rgb *= mix(1., mix(.72,1.18,k), .35+.65*vMat.z);
        diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb*vec3(1.08,.97,.88), step(.6,vMat.z)*fract(vRand*3.7));
        #ifdef COATS
        { float c = fract(vRand*5.31), l; l = .8+.4*fract(vRand*17.1); vec3 coat = c<.30 ? diffuseColor.rgb : c<.54 ? l*vec3(.27,.115,.05) : c<.74 ? l*vec3(.13,.075,.045) : c<.86 ? l*vec3(.46,.43,.39) : l*vec3(.38,.26,.14); diffuseColor.rgb = mix(diffuseColor.rgb, coat, step(.5,vMat.z)*step(.5,vMat.y)*step(vMat.y,.62)); }
        #endif
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.42,.33,.22), .16*fract(vRand*11.3)); // campaign dust
        // woven mail, cloth folds and leather grain, fading out before they could shimmer
        float near = smoothstep(26.,7.,length(vViewPosition)), mail = step(.70,vMat.x)*step(vMat.x,.80); vec2 mq = vec2(atan(vP0.x,vP0.z)*22.,vP0.y*70.); mq.x += .5*floor(mq.y);
        diffuseColor.rgb *= mix(1., mail>.5 ? .52+.75*smoothstep(.5,.16,abs(length(fract(mq)-.5)-.26)) : 1.-.07*(1.-vMat.x)*smoothstep(.2,.9,sin(vP0.x*46.+vP0.z*38.+sin(vP0.y*9.)*2.)), near); if(mail>.5) diffuseColor.rgb *= .72;
        diffuseColor.rgb = mix(diffuseColor.rgb, uTag*(.75+.6*k), uTac*.72);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vMat.x>.70 && vMat.x<.80 ? .62 : vMat.y>1.05 ? .85 : vMat.y;')
      .replace('#include <opaque_fragment>', `{ float rim = pow(1.-clamp(dot(normalize(vNormal),normalize(vViewPosition)),0.,1.),3.); outgoingLight += (uTag*.5+.12)*rim*.55*(1.-uTac); }
        #include <opaque_fragment>`)
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vMat.x>.70 && vMat.x<.80 ? .55 : vMat.x;');
  };
  mat.defines = { ...mat.defines, ...(coats ? { COATS: 1 } : {}) };
  mat.customProgramCacheKey = () => 'crowd-' + !!coats;
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  depth.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + ANIM)
      .replace('#include <begin_vertex>', 'vec3 transformed = position; vec3 dn = vec3(0.,1.,0.); animate(transformed, dn);');
  };
  depth.customProgramCacheKey = () => 'crowd-depth';
  return { mat, depth };
}

// One look drawn at three levels of detail, or four (3: men at the horizon). fill() takes the visible figures sorted into levels by the caller.
export class Crowd {
  constructor(scene, look, max, shared, levels = [0, 1, 2]) {
    this.pose = new THREE.Vector4(); this.cheer = { value: 0 }; this.feel = new THREE.Vector3();
    const { mat, depth } = crowdMaterial(look.mount, shared, look.tag || look.tunic, look.mount === 'horse' && !look.oneCoat, 1, this.pose, this.cheer, this.feel, new THREE.Vector2(look.shield ? 1 : 0, ['spear', 'sarissa', 'javelin', 'standard'].includes(look.weapon) ? 1 : 0), new THREE.Vector2(look.helmet ? .012 : .035, look.helmet in RIM ? .267 : 9));
    this.levels = levels.map(l => {
      const g = figure(look, l), cap = l === 0 ? Math.min(max, 160) : max;
      for (const [name] of [['iPos'], ['iAct'], ['iVar']]) g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(THREE.DynamicDrawUsage));
      g.instanceCount = 0;
      const mesh = new THREE.Mesh(g, mat); mesh.customDepthMaterial = depth; mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true;
      scene.add(mesh);
      return { g, mesh, cap, n: 0 };
    });
  }
  begin() { for (const L of this.levels) L.n = 0; }
  put(level, pos, act, vr) { // each a 4-number array
    let L = this.levels[level]; if (L.n >= L.cap && level === 0) L = this.levels[1]; if (L.n >= L.cap) return;
    const i = L.n++ * 4, a = L.g.attributes;
    for (let k = 0; k < 4; k++) { a.iPos.array[i + k] = pos[k]; a.iAct.array[i + k] = act[k]; a.iVar.array[i + k] = vr[k]; }
  }
  end() { for (const L of this.levels) { L.g.instanceCount = L.n; L.mesh.visible = L.n > 0; for (const n of ['iPos', 'iAct', 'iVar']) { const a = L.g.attributes[n]; a.clearUpdateRanges(); if (L.n) { a.addUpdateRange(0, L.n * 4); a.needsUpdate = true; } } } }     // only what is used goes to the graphics card
}
