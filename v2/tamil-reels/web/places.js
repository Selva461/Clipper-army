// Places outside the house where the family makes a fool of itself: a bank counter, a tea stall, a petrol pump.
import * as THREE from 'three';
import { TAU, glow, group, mesh, slab, rod, ring, ball, tone, rng } from './kit.js';
import { floor, wall } from './set.js';
import { label, words, glass } from './props.js';

const WOOD = tone(0x6f4326, .55), STEEL = tone(0xcfd4da, .2, .85);
const board = (w, h, lines, back, ink) => { const s = label(w, h, Math.round(w * 600), Math.round(h * 600), (c, W, H) => { c.fillStyle = back; c.fillRect(0, 0, W, H); c.strokeStyle = ink; c.lineWidth = 12; c.strokeRect(14, 14, W - 28, H - 28); lines.forEach(([text, size, color], i) => words(c, text, W / 2, H * (i + .5) / lines.length + 6, size, color ?? ink, 'center', W - 60)); }); const g = group(slab(w + .06, h + .06, .04, WOOD, [0, 0, -.025], undefined, .01), s); return g; };

// ---- the bank: people on the left, the clerk on the right, a counter between them, and paper from 1986
export function buildBank() {
  const g = group(floor(8, 7, [0, 0, 1.5]), wall(8, [0, 0, -1.3], 0, 4.2)), desk = group(slab(.5, 1.02, 1.5, tone(0x8a5a34, .5), [0, .51, 0], undefined, .02), slab(.6, .06, 1.6, tone(0x3a3f4a, .25), [0, 1.05, 0], undefined, .015)); desk.position.set(.1, 0, -.1); g.add(desk);
  const sign = board(1.5, .42, [['மக்கள் வங்கி', 84, '#ffd22e'], ['COUNTER 1', 66, '#fff']], '#17308a', '#ffd22e'); sign.position.set(.05, 2.42, -1.24); g.add(sign);
  const rack = group(slab(1.5, 1.8, .3, tone(0x8d959c, .5, .4), [0, .9, 0], undefined, .02)), r = rng(8), hue = [0xc98a4a, 0xb5743a, 0xd9a866, 0x8a5c36]; for (let y = 0; y < 3; y++) for (let i = 0; i < 9; i++) rack.add(slab(.1 + r() * .04, .38 + r() * .08, .24, tone(hue[Math.floor(r() * 4)], .9), [-.62 + i * .155, .3 + y * .55, .06], [0, 0, (r() - .5) * .14], .006)); rack.position.set(1.35, 0, -1.1); g.add(rack);
  const notice = board(.62, .5, [['அமைதி!', 92, '#c3141c'], ['வரிசையில் நிற்கவும்', 46, '#1b1d26']], '#fff8e6', '#c3141c'); notice.position.set(-1.0, 1.95, -1.24); g.add(notice);
  const pad = group(slab(.14, .03, .1, tone(0x1f2430, .4), [0, 0, 0], undefined, .01), slab(.12, .012, .08, tone(0x8a1420, .8), [0, .018, 0], undefined, .004)); pad.position.set(.16, 1.1, .35); g.add(pad);
  return g;
}
export const stamp = () => group(rod(.022, .12, WOOD, [0, .07, 0], undefined, 18), ball(.036, WOOD, [0, .145, 0]), slab(.14, .035, .08, tone(0x5a3218, .5), [0, 0, 0], undefined, .008));
// A cheque one can read. `seven` 0 to 1: the repair of the year; `no` the stamp and, in small print, the bank's own date; `ring` a red circle round the stamp's year.
export function cheque(w = .5) {
  let key = ''; const face = label(w, w * .46, 1200, 552, () => {}), c = face.material.map.image, g = group(face); g.add(slab(w, w * .46, .003, tone(0xf2f7ee, .8), [0, 0, -.004], undefined, .001));
  const circle = (q, x, y, rx, ry, k, color) => { q.strokeStyle = color; q.lineWidth = 11; q.lineCap = 'round'; q.beginPath(); q.ellipse(x, y, rx, ry, -.05, -2.2, -2.2 + TAU * 1.04 * k); q.stroke(); };
  return { g, set({ year = 0, seven = 0, no = 0, own = 0 } = {}) { const now = [year, seven, no, own].map(v => v.toFixed(2)).join(); if (now === key) return; key = now; const q = c.getContext('2d'); q.clearRect(0, 0, 1200, 552); q.fillStyle = '#eef6ea'; q.fillRect(0, 0, 1200, 552); q.strokeStyle = '#c4dcc0'; q.lineWidth = 3; for (let y = 20; y < 552; y += 22) { q.beginPath(); for (let x = 0; x <= 1200; x += 20) q.lineTo(x, y + 6 * Math.sin(x / 50 + y)); q.stroke(); }
    words(q, 'மக்கள் வங்கி', 44, 66, 62, '#17308a'); words(q, 'PAY', 44, 206, 40, '#5a6478'); words(q, 'பெட்டி கடை அண்ணா', 150, 202, 60, '#1a2a6a'); q.fillStyle = '#8a98a8'; q.fillRect(150, 240, 980, 3); words(q, '₹ 200', 880, 330, 92, '#1a2a6a'); q.strokeStyle = '#8a98a8'; q.strokeRect(850, 272, 300, 116); words(q, 'Bala', 900, 478, 74, '#1a2a6a');
    words(q, 'DATE', 600, 72, 36, '#5a6478'); words(q, '02-01-202', 706, 72, 84, '#1a2a6a'); q.font = '800 84px Anek'; const x = 706 + q.measureText('02-01-202').width; words(q, '6', x, 72, 84, '#1a2a6a'); if (seven) { q.strokeStyle = '#0a1550'; q.lineWidth = 19; q.lineCap = q.lineJoin = 'round'; q.beginPath(); const path = [[x - 6, 38], [x + 52, 34], [x + 16, 112]], n = seven * 2; q.moveTo(...path[0]); for (let i = 0; i < 2; i++) { const k = Math.min(1, Math.max(0, n - i)); if (k) q.lineTo(path[i][0] + (path[i + 1][0] - path[i][0]) * k, path[i][1] + (path[i + 1][1] - path[i][1]) * k); } q.stroke(); }
    if (year) circle(q, x - 46, 74, 124, 60, year, '#e0182c');
    if (no) { q.save(); q.translate(420, 380); q.rotate(-.1); q.globalAlpha = .9; q.strokeStyle = '#c3141c'; q.lineWidth = 15; q.strokeRect(-370, -104, 740, 214); words(q, 'REJECTED', 0, -28, 138, '#c3141c', 'center'); words(q, '02 JAN 2026', 0, 66, 66, '#c3141c', 'center'); q.restore(); } if (own) circle(q, 548, 434, 108, 50, own, '#1746d8'); face.material.map.needsUpdate = true; } };
}

// ---- the tea stall: a blue hut, a steel boiler that never sleeps, jars of biscuits, two benches and the plant that hears everything
export function buildTeaStall({ signY = 2.66, signSize = 1, name = 'அண்ணா டீ கடை' } = {}) {
  const g = group(), blue = tone(0x1f7fa8, .6), dark = tone(0x15506c, .7), r = rng(21);
  const earth = mesh(new THREE.PlaneGeometry(40, 40), tone(0xa9784f, .95), [0, 0, 0], [-Math.PI / 2, 0, 0]); earth.castShadow = false; g.add(earth);
  const back = mesh(new THREE.PlaneGeometry(60, 24), new THREE.MeshBasicMaterial({ color: 0xf6c590, toneMapped: false }), [0, 9, -12]); back.castShadow = false; g.add(back);
  for (let i = 0; i < 9; i++) g.add(slab(1.2 + r(), 2 + r() * 2.4, .6, tone([0xe0a878, 0xd99070, 0xc9a890, 0xe8c090][i % 4], .95), [(i - 4) * 1.7, 1.2, -9.5 - r()], undefined, .02));
  g.add(slab(3.4, 3.0, .08, blue, [0, 1.5, -1.5], undefined, .01), slab(.08, 3.0, 1.5, dark, [-1.66, 1.5, -.8], undefined, .01), slab(.08, 3.0, 1.5, dark, [1.66, 1.5, -.8], undefined, .01)); for (let i = 0; i < 12; i++) g.add(slab(.34, .05, 2.4, tone(i % 2 ? 0xd9382e : 0xf7efdc, .7), [(i - 5.5) * .34, 3.02, -.3], [.14, 0, 0], .01));
  g.add(slab(3.1, .95, .5, tone(0xd9a441, .7), [0, .47, -.45], undefined, .02), slab(3.2, .05, .6, tone(0x5a3a24, .4), [0, .97, -.45], undefined, .01)); const sign = board(2.1, .46, [[name, 170, '#fff6d8']], '#b3261e', '#ffd22e'); sign.position.set(0, signY, -.05); sign.scale.setScalar(signSize); g.add(sign);
  g.add(rod(.17, .42, STEEL, [-.95, 1.21, -.5], undefined, 36), mesh(new THREE.SphereGeometry(.17, 30, 12, 0, TAU, 0, Math.PI / 2), STEEL, [-.95, 1.42, -.5]), rod(.02, .1, tone(0x2a2a2e, .4), [-.95, 1.14, -.3], [Math.PI / 2, 0, 0]), ball(.03, tone(0x2a2a2e, .4), [-.95, 1.61, -.5]));
  for (let i = 0; i < 4; i++) { const jar = glass([0xc98a3a, 0x8a4a2a, 0xe0b060, 0xd9742e][i]); jar.scale.setScalar(2.6); jar.position.set(.1 + i * .36, 1.12, -.55); g.add(jar, rod(.1, .03, tone(0xc4261c, .4), [.1 + i * .36, 1.3, -.55], undefined, 26)); }
  for (const [y, x0] of [[1.72, -1.2]]) { g.add(slab(3.1, .04, .28, tone(0x5a3a24, .5), [0, y, -1.32], undefined, .008)); for (let i = 0; i < 9; i++) g.add(slab(.2, .26, .14, tone([0xe0a52a, 0xc4261c, 0x2f8c7a, 0x6a4bb0][i % 4], .6), [x0 + i * .3, y + .15, -1.32], [0, 0, (r() - .5) * .1], .015)); }
  const lamp = new THREE.PointLight(0xffc27a, 1.4, 6, 1.5); lamp.position.set(0, 2.2, .3); g.add(lamp, ball(.05, glow(0xffd48a, 2.4), [0, 2.3, -.2]));
  return g;
}
export const stallBench = (w = 1.5) => { const g = group(slab(w, .07, .34, tone(0x7a4a2c, .6), [0, .48, 0], undefined, .012)); for (const x of [-1, 1]) g.add(slab(.07, .46, .3, tone(0x5a3420, .7), [x * (w / 2 - .12), .23, 0], undefined, .01)); return g; };
// The plant beside the bench. `droop` 0 proud, 1 finished.
export function pottedPlant() {
  const g = group(mesh(new THREE.CylinderGeometry(.19, .13, .3, 28), tone(0xb8552f, .8), [0, .15, 0]), ring(.19, .025, tone(0xb8552f, .8), [0, .3, 0], [Math.PI / 2, 0, 0]), rod(.17, .02, tone(0x3a2418, .95), [0, .29, 0], undefined, 26)), stems = [], green = new THREE.Color(0x3f9a45), brown = new THREE.Color(0x9a7a3a), leafOf = tone(0x3f9a45, .6);
  for (let i = 0; i < 7; i++) { const a = i / 7 * TAU, hinge = group(rod(.01, .34, leafOf, [0, .17, 0])), tip = group(); const leaf = mesh(new THREE.SphereGeometry(.1, 16, 12), leafOf, [0, .15, 0]); leaf.scale.set(.6, 1.7, .2); tip.add(leaf); tip.position.y = .32; hinge.add(tip); hinge.position.set(Math.cos(a) * .03, .29, Math.sin(a) * .03); hinge.rotation.order = 'YXZ'; hinge.rotation.y = -a + Math.PI / 2; g.add(hinge); stems.push([hinge, tip]); }
  return { g, set(droop, t = 0) { leafOf.color.copy(green).lerp(brown, droop); stems.forEach(([h, p], i) => { h.rotation.x = .18 + .75 * droop + .03 * Math.sin(t * 2 + i); p.rotation.x = .25 + 2.0 * droop; }); } };
}
export function samosa() { const m = mesh(new THREE.ConeGeometry(.085, .12, 3), tone(0xc98432, .75), [0, 0, 0], [0, .5, 0]); return group(m); }

// ---- the petrol pump
export function buildPump({ signAt = [0, 2.25, 0], signSize = 1 } = {}) {
  const g = group(), earth = mesh(new THREE.PlaneGeometry(40, 40), tone(0x6a6f78, .95), [0, 0, 0], [-Math.PI / 2, 0, 0]), back = mesh(new THREE.PlaneGeometry(60, 24), new THREE.MeshBasicMaterial({ color: 0x9fd4f2, toneMapped: false }), [0, 9, -12]); earth.castShadow = back.castShadow = false; g.add(earth, back);
  const red = tone(0xd9382e, .4), white = tone(0xf4f1e8, .5), face = board(.5, .42, [['₹ 0.00', 90, '#7dff8a'], ['0.00 L', 90, '#7dff8a']], '#10141c', '#3a4250'); g.add(slab(.72, 1.75, .5, red, [0, .87, 0], undefined, .05), slab(.66, .5, .52, white, [0, .6, .0], undefined, .03)); face.position.set(0, 1.32, .27); g.add(face, slab(.06, .18, .1, tone(0x1a1c22, .5), [.41, 1.1, .08], undefined, .015)); const hose = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[.38, 1.5, .1], [.62, 1.0, .2], [.56, .35, .2], [.42, 1.0, .12]].map(q => new THREE.Vector3(...q))), 40, .022, 10), tone(0x15161a, .6)); g.add(hose);
  const top = board(1.5, .36, [['பெட்ரோல்', 150, '#fff']], '#d9382e', '#ffd22e'); top.position.set(...signAt); top.scale.setScalar(signSize); g.add(top, slab(5, .16, 3, white, [0, 3.35, -.4], undefined, .03), slab(5.06, .22, 3.06, red, [0, 3.5, -.4], undefined, .03)); for (const x of [-2.1, 2.1]) g.add(rod(.1, 3.3, white, [x, 1.65, -1.2], undefined, 24));
  return g;
}
