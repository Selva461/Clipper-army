// A car shop that exists only here, its red toy car (front towards +z, its wheels on the floor at y = 0), and a cake in three floors.
import * as THREE from 'three';
import { V, TAU, group, mesh, slab, rod, ring, ball, tone, glow, wire, rng } from './kit.js';
import { label, screen, words } from './props.js';
import { pottedPlant } from './places.js';
import { tyres } from './physics.js';

const poster = (w, h, draw) => label(w, h, Math.round(w * 600), Math.round(h * 600), draw);

export function buildShowroom(free = ['ஃப்ளோர் மேட்', '+', 'பெர்ஃப்யூம்']) {
  const g = group(), flat = (w, h, m, at, turn) => { const o = mesh(new THREE.PlaneGeometry(w, h), m, at, turn); o.castShadow = false; g.add(o); return o; };
  flat(12, 14, tone(0xe7ebee, .16), [0, 0, 1], [-Math.PI / 2, 0, 0]); for (let i = -5; i <= 5; i++) { flat(.012, 14, tone(0xb9c2c8, .6), [i * 1.1 + .55, .002, 1], [-Math.PI / 2, 0, 0]); flat(12, .012, tone(0xb9c2c8, .6), [0, .002, i * 1.1 + 1], [-Math.PI / 2, 0, 0]); }
  flat(12, 4.4, tone(0xf3e9d6, .9), [0, 2.2, -3.4]); flat(12, .9, tone(0x1f5f8a, .5), [0, 3.35, -3.39]); flat(12, .06, tone(0xf2c14a, .4), [0, 2.9, -3.38]); flat(12, .16, tone(0x1f5f8a, .5), [0, .08, -3.385]);
  const sign = poster(3.1, .78, (c, w, h) => { c.fillStyle = '#1f5f8a'; c.fillRect(0, 0, w, h); words(c, 'கார் கடை', w / 2, h / 2 + 10, 330, '#ffe27a', 'center', w * .9); }); sign.position.set(0, 3.35, -3.36); g.add(sign);
  const gifts = poster(.92, 1.22, (c, w, h) => { c.fillStyle = '#ffd84a'; c.fillRect(0, 0, w, h); c.strokeStyle = '#c4261c'; c.lineWidth = 18; c.strokeRect(18, 18, w - 36, h - 36); words(c, 'இலவசம்!', w / 2, 130, 130, '#c4261c', 'center', w * .82); words(c, 'FREE', w / 2, 260, 150, '#c4261c', 'center'); free.forEach((line, i) => words(c, line, w / 2, 430 + i * 90, line.length > 1 ? 84 : 80, '#1b1d26', 'center', w * .82)); }); gifts.position.set(-1.35, 1.95, -3.36); g.add(gifts);
  const day = tone(0xbfe6f7, .3, 0, { emissive: 0x9ad4ee, emissiveIntensity: .55 }), frame = tone(0x8d979e, .35, .6); for (const x of [1.45, -3.0]) { const o = group(slab(1.35, 2.3, .03, day, [0, 0, 0], undefined, .004), ...[-.68, 0, .68].map(a => slab(.05, 2.36, .06, frame, [a, 0, .02], undefined, .006)), ...[-1.16, .2, 1.16].map(a => slab(1.4, .05, .06, frame, [0, a, .02], undefined, .006))); o.position.set(x, 1.42, -3.37); g.add(o); }
  const plants = [-2.3, 2.45].map((x, i) => { const p = pottedPlant(); p.set(0, i); p.g.position.set(x, 0, -2.9); p.g.scale.setScalar(1.5); g.add(p.g); return p; });
  return { g, plants };
}

const DARK = tone(0x17181d, .75), CHROME = tone(0xd9dee2, .16, .9), SEAT = tone(0xc9a26a, .75);
// The bow on the roof and the ribbon over the bonnet go off together; `roll` turns the wheels by metres driven.
export function buildCar(color = 0xd42a24) {
  const g = group(), paint = tone(color, .18, .1), low = tone(0x2a2c33, .6), body = group(), R = .31, TUBE = .09;
  const hull = (points, width, material, z0 = 0) => { const s = new THREE.Shape(points.map(p => new THREE.Vector2(...p))), geo = new THREE.ExtrudeGeometry(s, { depth: width - .12, bevelEnabled: true, bevelSize: .06, bevelThickness: .06, bevelSegments: 6, curveSegments: 12 }); geo.translate(0, 0, -(width - .12) / 2); geo.rotateY(-Math.PI / 2); geo.computeVertexNormals(); return mesh(geo, material, [0, 0, z0]); };
  // side view, front to the right: x is forwards, y is up. The cabin stands open above the waist, so that one can look in.
  body.add(hull([[-1.34, .36], [1.34, .36], [1.38, .62], [1.3, .8], [.72, .9], [.72, .56], [-.98, .56], [-.98, .95], [-1.3, .92], [-1.38, .6]], 1.62, paint), slab(1.5, .1, 2.6, low, [0, .3, 0], undefined, .03));
  for (const x of [-1, 1]) body.add(slab(.07, .4, 1.72, paint, [x * .775, .74, -.13], undefined, .03), slab(.02, .035, .2, CHROME, [x * .815, .82, -.3], undefined, .01), slab(.1, .1, .05, paint, [x * .93, 1.02, .6], undefined, .02), rod(.016, .16, paint, [x * .85, .98, .6], [0, 0, Math.PI / 2]));
  const post = (a, b, r = .034) => { const d = V(...b).sub(V(...a)), o = rod(r, d.length(), paint, V(...a).addScaledVector(d, .5).toArray()); o.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); return o; };
  for (const x of [-1, 1]) body.add(post([x * .76, .88, .74], [x * .68, 1.9, .34]), post([x * .76, .9, -.96], [x * .68, 1.9, -.72])); body.add(slab(1.46, .09, 1.2, paint, [0, 1.93, -.19], undefined, .04), post([-.74, .9, .74], [.74, .9, .74], .03));
  const clear = new THREE.MeshStandardMaterial({ color: 0xdff2fb, transparent: true, opacity: .1, roughness: .05, depthWrite: false }), pane = mesh(new THREE.PlaneGeometry(1.4, 1.08), clear, [0, 1.4, .54], [-.37, 0, 0]); pane.castShadow = false; body.add(pane);
  for (const x of [-1, 1]) { const eye = group(mesh(new THREE.SphereGeometry(.17, 30, 20), tone(0xfff7df, .12, 0, { emissive: 0xfff1c0, emissiveIntensity: .25 })), ring(.17, .024, CHROME)); eye.children[0].scale.z = .4; eye.position.set(x * .56, .68, 1.39); body.add(eye); }
  const mouth = wire([[-.3, .6, 1.425], [-.15, .535, 1.44], [0, .515, 1.445], [.15, .535, 1.44], [.3, .6, 1.425]], .028, CHROME); body.add(mouth, slab(1.56, .13, .12, CHROME, [0, .36, 1.4], undefined, .05), slab(1.56, .13, .12, CHROME, [0, .36, -1.4], undefined, .05));
  const plate = label(.5, .15, 800, 240, (c, w, h) => { c.fillStyle = '#fff'; c.fillRect(0, 0, w, h); c.strokeStyle = '#111'; c.lineWidth = 14; c.strokeRect(10, 10, w - 20, h - 20); words(c, 'அப்பா 01', w / 2, h / 2 + 6, 150, '#111', 'center', w * .86); }); plate.position.set(0, .365, 1.466); body.add(plate);
  const wheel = ring(.17, .022, DARK), hub = group(wheel, rod(.014, .32, DARK), rod(.014, .32, DARK, [0, 0, 0], [0, 0, Math.PI / 2])); hub.position.set(-.36, .98, .5); hub.rotation.x = -.35; body.add(hub, slab(1.42, .16, .2, low, [0, .9, .66], undefined, .05));
  for (const x of [-.36, .36]) body.add(slab(.52, .12, .5, SEAT, [x, .5, .02], undefined, .05), slab(.5, .66, .11, SEAT, [x, .86, -.27], [-.1, 0, 0], .05));
  body.add(slab(1.36, .1, .5, SEAT, [0, .6, -.66], undefined, .04));
  const wheels = [[1, .86], [-1, .86], [1, -.86], [-1, -.86]].map(([x, z]) => { const w = group(mesh(new THREE.TorusGeometry(R - TUBE, TUBE, 18, 44), DARK, [0, 0, 0], [0, Math.PI / 2, 0]), rod(.17, .1, CHROME, [0, 0, 0], [0, 0, Math.PI / 2])); for (let i = 0; i < 5; i++) w.add(slab(.115, .22, .035, tone(0x8b9096, .3, .7), [0, .0, 0], [i * Math.PI / 5, 0, 0], .01)); w.position.set(x * .74, R, z); g.add(w); return w; });
  tyres.push({ o: wheels[0], r: R - TUBE, tube: TUBE, name: 'car' });
  const silk = tone(0xffd23f, .35), bow = group(ball(.1, silk, [0, .06, 0]), ...[-1, 1].map(x => { const o = mesh(new THREE.TorusGeometry(.17, .06, 14, 30), silk, [x * .24, .12, 0], [0, 0, x * .25]); o.scale.set(1.25, .8, 1.3); return o; }), ...[-1, 1].map(x => slab(.12, .36, .02, silk, [x * .16, -.1, .14], [.25, 0, x * .4], .008))); bow.position.set(0, 2.08, .3); bow.scale.setScalar(.95);
  const strip = group(slab(.17, .016, .68, silk, [0, .895, 1.0], [.17, 0, 0], .004)); body.add(bow, strip); g.add(body);
  return { g, body, bow, strip, hub, roll(m) { wheels.forEach(w => { w.rotation.x = m / R; }); } };
}

// Three floors of cream with cherries, one candle on top. Its foot is the origin; `flame(t)` lets the candle flicker.
export function buildCake() {
  const g = group(rod(.3, .02, tone(0xe9edf0, .25, .6), [0, .01, 0], undefined, 48)), cream = tone(0xfff3e2, .55), pink = tone(0xff8fb0, .45), red = tone(0xc9182b, .2); let y = .02;
  [[.265, .2], [.195, .18], [.125, .16]].forEach(([r, h], k) => { g.add(rod(r, h, k % 2 ? cream : pink, [0, y + h / 2, 0], undefined, 48), ring(r - .005, .022, k % 2 ? pink : cream, [0, y + h, 0], [Math.PI / 2, 0, 0]), ring(r, .02, cream, [0, y + .015, 0], [Math.PI / 2, 0, 0])); const n = 11 - k * 3; for (let i = 0; i < n; i++) { const a = i / n * TAU + k * .3; g.add(ball(.024, red, [Math.cos(a) * (r - .035), y + h + .025, Math.sin(a) * (r - .035)])); const drip = mesh(new THREE.CapsuleGeometry(.015, .05 + .03 * (i % 3), 6, 10), k % 2 ? pink : cream, [Math.cos(a + .2) * (r + .002), y + h - .04, Math.sin(a + .2) * (r + .002)]); g.add(drip); } y += h; });
  const fire = mesh(new THREE.SphereGeometry(.018, 14, 12), glow(0xffb02e, 2.2), [0, y + .15, 0]); fire.castShadow = false; g.add(rod(.014, .12, tone(0x3aa0e0, .5), [0, y + .06, 0]), fire); g.top = y + .17;
  g.flame = t => { fire.scale.set(1, 1.9 + .35 * Math.sin(t * 17), 1); }; return g;
}
export function trolley() {
  const steel = tone(0xc8cfd5, .22, .85), g = group(slab(.66, .03, .6, steel, [0, .72, 0], undefined, .012), slab(.66, .03, .6, steel, [0, .26, 0], undefined, .012)), wheels = []; for (const x of [-.29, .29]) for (const z of [-.26, .26]) { g.add(rod(.016, .64, steel, [x, .4, z], undefined, 14)); const w = rod(.045, .03, DARK, [x, .045, z], [0, 0, Math.PI / 2], 20); g.add(w); wheels.push(w); }
  g.add(rod(.016, .6, steel, [.0, .96, -.33], [0, 0, Math.PI / 2], 14), rod(.016, .25, steel, [.29, .84, -.3], [-.2, 0, 0], 14), rod(.016, .25, steel, [-.29, .84, -.3], [-.2, 0, 0], 14)); return g;
}
// The knife that comes with every cake: pink handle with a bow, a broad white blade with a round tip. The hand holds it at the origin, the blade points along +y.
export const cakeKnife = () => { const pink = tone(0xff5f9a, .35), white = tone(0xf4f7f9, .2, .15), shape = new THREE.Shape([[-.022, .07], [.022, .07], [.036, .2], [.034, .32], [.018, .375], [-.01, .39], [-.022, .37]].map(q => new THREE.Vector2(...q))), geo = new THREE.ExtrudeGeometry(shape, { depth: .006, bevelEnabled: true, bevelSize: .004, bevelThickness: .003, bevelSegments: 3 }); geo.translate(0, 0, -.003); return group(slab(.036, .16, .026, pink, [0, 0, 0], undefined, .012), mesh(geo, white, [0, 0, 0]), ...[-1, 1].map(x => ball(.024, tone(0xffd23f, .4), [x * .028, .08, .012]))); };
export const rolledMat = (len = .62, color = 0x3a3d46) => { const m = tone(color, .95), g = group(rod(.085, len, m, [0, 0, 0], [0, 0, Math.PI / 2], 36)); for (const x of [-1, 1]) g.add(...[.062, .04, .018].map(r => ring(r, .006, tone(0x6d727d, .9), [x * (len / 2 + .002), 0, 0], [0, Math.PI / 2, 0])), ring(.088, .01, tone(0xffd23f, .5), [x * len * .25, 0, 0], [0, Math.PI / 2, 0])); return g; };
export const perfume = () => group(slab(.1, .13, .06, tone(0x7fd0c0, .1, 0, { transparent: true, opacity: .85 }), [0, .065, 0], undefined, .02), rod(.022, .04, tone(0xe8b73a, .25, .8), [0, .15, 0]));
export const lemon = () => { const m = ball(.05, tone(0xffd91f, .4), [0, .045, 0]); m.scale.set(1, .9, 1.25); return group(m); };
// His birthday "cake" of that year: one idli, one candle.
export const idliPhoto = () => { const g = group(slab(.44, .34, .008, tone(0xffffff, .5), [0, 0, 0], undefined, .004)), m = label(.41, .31, 820, 620, (c, w, h) => { const b = c.createLinearGradient(0, 0, 0, h); b.addColorStop(0, '#6fb7a8'); b.addColorStop(1, '#3d7d74'); c.fillStyle = b; c.fillRect(0, 0, w, h); words(c, 'HAPPY BIRTHDAY', w / 2, 66, 78, '#ffe27a', 'center', w * .92); c.fillStyle = '#cfd6da'; c.beginPath(); c.ellipse(w / 2, 480, 300, 84, 0, 0, TAU); c.fill(); c.fillStyle = '#eef2f4'; c.beginPath(); c.ellipse(w / 2, 470, 250, 62, 0, 0, TAU); c.fill(); c.fillStyle = '#e9e5da'; c.beginPath(); c.ellipse(w / 2, 440, 165, 62, 0, 0, TAU); c.fill(); c.fillStyle = '#fffdf6'; c.beginPath(); c.ellipse(w / 2, 418, 165, 62, 0, 0, TAU); c.fill(); c.fillStyle = '#e0457b'; c.fillRect(w / 2 - 12, 236, 24, 180); c.fillStyle = '#ffb02e'; c.beginPath(); c.ellipse(w / 2, 200, 20, 38, 0, 0, TAU); c.fill(); c.fillStyle = '#fff3b0'; c.beginPath(); c.ellipse(w / 2, 208, 9, 20, 0, 0, TAU); c.fill(); }); m.position.z = .0055; g.add(m); return g; };

// What followers hand out: a golden star the size of a plate, its middle at the origin, its face towards +z.
export function goldStar(r = .15) {
  const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + i * TAU / 10, d = i % 2 ? r * .46 : r; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * d, Math.sin(a) * d); } s.closePath();
  const geo = new THREE.ExtrudeGeometry(s, { depth: .02, bevelEnabled: true, bevelSize: .012, bevelThickness: .014, bevelSegments: 4 }); geo.translate(0, 0, -.01); return mesh(geo, tone(0xffc21f, .28, .35, { emissive: 0xd98a00, emissiveIntensity: .25 }), [0, 0, 0]);
}
// The gift that costs nothing: a card with a wish on it.
export const wishCard = () => { const g = group(slab(.56, .4, .012, tone(0xffffff, .6), [0, 0, 0], undefined, .005)), m = label(.53, .37, 1060, 740, (c, w, h) => { c.fillStyle = '#16418f'; c.fillRect(0, 0, w, h); c.strokeStyle = '#ffd23f'; c.lineWidth = 22; c.strokeRect(26, 26, w - 52, h - 52); words(c, 'HAPPY', w / 2, 170, 190, '#ffe27a', 'center'); words(c, 'NEW YEAR', w / 2, 370, 190, '#ffffff', 'center', w * .84); words(c, '100% FREE', w / 2, 580, 130, '#ff8f5a', 'center'); }); m.position.z = .0075; g.add(m); return g; };
// The day of the sale: the price on a board, a bill over the New Year one, and the key with its big red tag.
export const priceBoard = () => { const g = group(slab(.66, .4, .014, tone(0xffffff, .6), [0, 0, 0], undefined, .005)), m = label(.63, .37, 1260, 740, (c, w, h) => { c.fillStyle = '#ffd84a'; c.fillRect(0, 0, w, h); c.strokeStyle = '#c4261c'; c.lineWidth = 24; c.strokeRect(26, 26, w - 52, h - 52); words(c, '₹ 12,00,000', w / 2, 270, 210, '#c4261c', 'center', w * .86); words(c, '12 லட்சம்', w / 2, 530, 150, '#1b1d26', 'center', w * .46); }); m.position.z = .0085; g.add(m); return g; };
export const saleBill = () => label(.94, 1.24, 564, 744, (c, w, h) => { c.fillStyle = '#1f5f8a'; c.fillRect(0, 0, w, h); c.strokeStyle = '#ffd23f'; c.lineWidth = 16; c.strokeRect(18, 18, w - 36, h - 36); words(c, 'புது', w / 2, 200, 170, '#ffe27a', 'center'); words(c, 'கார்!', w / 2, 400, 170, '#ffe27a', 'center'); words(c, 'NEW CAR', w / 2, 600, 96, '#ffffff', 'center'); });
export const carKey = () => group(slab(.07, .11, .03, DARK, [0, 0, 0], undefined, .012), slab(.022, .12, .01, CHROME, [0, .1, 0], undefined, .003), ring(.024, .005, CHROME, [0, -.07, 0]), slab(.07, .09, .008, tone(0xe0352a, .5), [0, -.13, 0], undefined, .004));
// A phone that tells what the video did, in pages that exist only here: first the video with its counter, then the shop's stars, going out one by one. `show(s)` takes the seconds since it began.
export function viralPhone() {
  const s = screen(540, 1110), face = new THREE.Mesh(new THREE.PlaneGeometry(.18, .37), s.material), g = group(slab(.2, .4, .02, tone(0x15161c, .3, .4), [0, 0, 0], undefined, .018)); face.position.z = .0115; g.add(face);
  const star = (c, x, y, r, color) => { c.fillStyle = color; c.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * TAU / 10, d = i % 2 ? r * .45 : r; c.lineTo(x + Math.cos(a) * d, y + Math.sin(a) * d); } c.fill(); };
  const dot = (c, x, y, rx, ry, color) => { c.fillStyle = color; c.beginPath(); c.ellipse(x, y, rx, ry, 0, 0, TAU); c.fill(); };
  g.show = t => s.draw((c, w, h) => {
    if (t < 1.9) {                                                 // the crying face, the hearts, the number
      c.fillStyle = '#39495c'; c.fillRect(0, 0, w, h); dot(c, w / 2, 900, 230, 250, '#f08a24'); dot(c, w / 2, 500, 165, 190, '#a8683c'); for (const x of [-62, 62]) { dot(c, w / 2 + x, 460, 42, 48, '#fff'); dot(c, w / 2 + x, 470, 17, 20, '#15161c'); dot(c, w / 2 + x, 545 + (t * 160 + x + 62) % 90, 13, 22, '#7fd4ff'); } dot(c, w / 2, 600, 78, 17, '#1b1512'); dot(c, w / 2, 645, 40, 17, '#5a1f1a');
      for (let i = 0; i < 6; i++) { const y = 1000 - (t * 420 + i * 170) % 900; c.fillStyle = '#ff4d6d'; c.beginPath(); c.arc(452 + 24 * Math.sin(y / 60 + i), y, 24, 0, TAU); c.arc(486 + 24 * Math.sin(y / 60 + i), y, 24, 0, TAU); c.fill(); c.beginPath(); c.moveTo(430 + 24 * Math.sin(y / 60 + i), y + 9); c.lineTo(508 + 24 * Math.sin(y / 60 + i), y + 9); c.lineTo(469 + 24 * Math.sin(y / 60 + i), y + 54); c.fill(); }
      c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(0, 50, w, 190); words(c, 'VIRAL!', w / 2, 148, 170, '#ffe27a', 'center', w * .9);
    } else { const lit = Math.max(1, 5 - Math.floor(Math.max(0, t - 2.3) / .42)); c.fillStyle = '#fffdf6'; c.fillRect(0, 0, w, h); c.fillStyle = '#1f5f8a'; c.fillRect(0, 0, w, 170); words(c, 'கார் கடை', w / 2, 92, 110, '#ffe27a', 'center', w * .9); words(c, `${lit}.0`, w / 2, 400, 300, lit < 2 ? '#c4261c' : '#22252e', 'center'); for (let i = 0; i < 5; i++) star(c, 74 + i * 98, 680, 50, i < lit ? '#ffb400' : '#c9ccd2'); words(c, 'கேக் குடுங்க!', w / 2, 880, 100, '#22252e', 'center', w * .9); words(c, 'GIVE THE CAKE!', w / 2, 1000, 72, '#6b7280', 'center', w * .9); }
  });
  return g;
}
export const idli = () => { const white = tone(0xfbf8ee, .85), one = (x, z, y = 0) => { const m = mesh(new THREE.SphereGeometry(.1, 30, 20), white, [x, y + .03, z]); m.scale.set(1, .42, 1); return m; }, fire = mesh(new THREE.SphereGeometry(.016, 14, 12), glow(0xffb02e, 2.2), [0, .215, 0]); fire.castShadow = false; const g = group(one(0, 0), rod(.011, .13, tone(0xff5f9a, .5), [0, .135, 0]), fire); g.flame = t => { fire.scale.set(1, 1.9 + .35 * Math.sin(t * 17), 1); }; return g; };
