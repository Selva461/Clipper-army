// The shared home: the hall, the doorway and the bedroom behind it, with every prop the three pilots need.
// Metres. The hall runs from z = 0 (doorway wall) to z = 6, the bedroom from z = 0 to z = -4.6, both 5.2 wide and 3 high.
// Walls are drawn from the inside only, so a camera outside simply looks through them.
import * as THREE from 'three';
import { tone, glow, group, mesh, slab, rod, ring, ball, V, TAU, WOOD, rng } from './kit.js';
import { clamp, mix, smooth } from './moves.js';
import { sheet as cloth, bundle } from './home.js';
import { chappal } from './people.js';
import { clothOf, plaster } from './cloth.js';

const canvas = (w, h, draw) => { const c = Object.assign(document.createElement('canvas'), { width: w, height: h }), g = c.getContext('2d'); draw(g, w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.redraw = f => { f(g, w, h); t.needsUpdate = true; }; return t; };
const TEAK = tone(0x7a4526, .5), CREAM = 0xf1e4c4, MINT = 0x63b3a0;
const flat = (w, h, material, at, turn) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), material); m.position.set(...at); m.rotation.set(...turn); m.receiveShadow = true; return m; };

const tiles = canvas(512, 512, (g, w) => { const r = rng(8); for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) { g.fillStyle = (i + j) % 2 ? '#2c2a30' : '#efe3c8'; g.fillRect(i * 256, j * 256, 256, 256); for (let k = 0; k < 160; k++) { g.fillStyle = `rgba(${(i + j) % 2 ? '255,255,255' : '120,90,50'},${r() * .1})`; g.fillRect(i * 256 + r() * 250, j * 256 + r() * 250, 2 + r() * 5, 2 + r() * 5); } g.strokeStyle = 'rgba(90,70,50,.8)'; g.lineWidth = 5; g.strokeRect(i * 256, j * 256, 256, 256); } });
export function floor(w, d, at) { const map = tiles.clone(); map.repeat.set(w / .9, d / .9); return flat(w, d, new THREE.MeshStandardMaterial({ map, roughness: .32, metalness: .02 }), at, [-Math.PI / 2, 0, 0]); }
// A wall painted the way halls at home are: gloss green to the waist, a brown line, cream above, a red skirting.
export function wall(w, at, turn, h = 3) { const g = group(); g.position.set(...at); g.rotation.y = turn; g.add(flat(w, h, plaster(CREAM, .9, w, h), [0, h / 2, 0], [0, 0, 0]), flat(w, 1.1, plaster(MINT, .42, w, 1.1), [0, .55, .004], [0, 0, 0]), flat(w, .045, tone(0x7a3b22, .6), [0, 1.12, .006], [0, 0, 0]), flat(w, .13, tone(0x8f2f22, .5), [0, .065, .008], [0, 0, 0])); return g; }

export const NEW_YEAR = ['ஜனவரி', '1', 'வெள்ளி'];
export function buildHome([month, day, weekday] = ['டிசம்பர்', '31', 'வியாழன்']) {
  const g = group(), hall = group(), bed = group(); g.add(hall, bed);
  hall.add(floor(5.2, 6, [0, 0, 3]), wall(6, [-2.6, 0, 3], Math.PI / 2), wall(6, [2.6, 0, 3], -Math.PI / 2), wall(5.2, [0, 0, 6], Math.PI), flat(5.2, 6, tone(0xf5efdf, .95), [0, 3, 3], [Math.PI / 2, 0, 0]));
  bed.add(floor(5.2, 4.6, [0, 0, -2.3]), wall(4.6, [-2.6, 0, -2.3], Math.PI / 2), wall(4.6, [2.6, 0, -2.3], -Math.PI / 2), wall(5.2, [0, 0, -4.6], 0), flat(5.2, 4.6, tone(0xf5efdf, .95), [0, 3, -2.3], [Math.PI / 2, 0, 0]));
  for (const [z, turn] of [[.05, 0], [-.05, Math.PI]]) { for (const x of [-1, 1]) { const w = wall(2.05, [x * 1.575, 0, z], turn); g.add(w); } g.add(flat(1.1, .85, tone(CREAM, .9), [0, 2.575, z], [0, turn, 0])); }
  for (const x of [-1, 1]) g.add(slab(.09, 2.2, .2, TEAK, [x * .57, 1.1, 0], undefined, .015)); g.add(slab(1.23, .09, .2, TEAK, [0, 2.18, 0], undefined, .015));
  for (let i = 0; i < 11; i++) { const leaf = mesh(new THREE.SphereGeometry(.05, 10, 8), tone(i % 2 ? 0x3f9a3a : 0x2f7d33, .6), [(i - 5) * .105, 2.03 - Math.cos((i - 5) / 5 * 1.4) * .05, .12], [0, 0, (i - 5) * .04]); leaf.scale.set(.62, 1.7, .25); g.add(leaf); }        // mango leaves over the door

  // ---- hall
  const tube = glow(0xf4f8ff, 2.4); hall.add(slab(.07, .09, 1.3, tone(0xe9e9e4, .5), [2.555, 2.5, 3.2], undefined, .01), rod(.024, 1.2, tube, [2.5, 2.5, 3.2], [Math.PI / 2, 0, 0], 16)); const tubeLamp = new THREE.PointLight(0xf2f7ff, 0, 7, 1.4); tubeLamp.position.set(2.2, 2.45, 3.2); hall.add(tubeLamp);
  const board = switchboard(); board.g.position.set(2.585, 1.36, 3.6); board.g.rotation.y = -Math.PI / 2; hall.add(board.g);
  const fan = ceilingFan(); fan.g.position.set(0, 3, 3); hall.add(fan.g);
  const sofa = group(slab(.74, .1, 1.9, TEAK, [0, .3, 0], undefined, .02), slab(.09, .62, 1.9, TEAK, [-.36, .62, 0], [0, 0, .1], .02)); for (const z of [-1, 1]) { sofa.add(slab(.74, .07, .09, TEAK, [.02, .62, z * .95], undefined, .02)); for (const x of [-.32, .34]) sofa.add(slab(.07, .62, .07, TEAK, [x, .31, z * .95], undefined, .015)); }
  const print = canvas(256, 256, (c, w) => { c.fillStyle = '#c4372f'; c.fillRect(0, 0, w, w); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { const x = i * 64 + 32, y = j * 64 + 32; c.fillStyle = '#f6c945'; for (let k = 0; k < 6; k++) { c.beginPath(); c.arc(x + Math.cos(k / 6 * TAU) * 14, y + Math.sin(k / 6 * TAU) * 14, 8, 0, 7); c.fill(); } c.fillStyle = '#7c1a1c'; c.beginPath(); c.arc(x, y, 7, 0, 7); c.fill(); } }), print2 = print.clone(); print2.repeat.set(2.2, 2.2); const cushion = new THREE.MeshStandardMaterial({ map: print2, roughness: .9 });
  const pads = [-.62, 0, .62].flatMap(z => [slab(.62, .13, .6, cushion, [.02, .415, z], undefined, .05), slab(.12, .46, .6, cushion, [-.25, .7, z], [0, 0, .1], .05)]); sofa.add(...pads); sofa.position.set(-2.16, 0, 3.3); hall.add(sofa);
  const chair = plasticChair(); hall.add(chair);
  const clock = wallClock(); clock.g.position.set(-1.6, 2.2, .06); hall.add(clock.g);
  const page = canvas(256, 340, (c, w, h) => { c.fillStyle = '#fffaf0'; c.fillRect(0, 0, w, h); c.fillStyle = '#c62828'; c.fillRect(0, 0, w, 92); c.fillStyle = '#ffe9a8'; c.font = '800 46px Anek'; c.textAlign = 'center'; c.fillText(month, w / 2, 62); c.fillStyle = '#c62828'; c.font = '800 170px Anek'; c.fillText(day, w / 2, 244); c.font = '700 40px Anek'; c.fillStyle = '#1a4a2a'; c.fillText(weekday, w / 2, 312); });
  hall.add(flat(.36, .48, new THREE.MeshStandardMaterial({ map: page, roughness: .8 }), [1.35, 1.95, .06], [0, 0, 0]), slab(.38, .05, .03, tone(0xc89a2a, .4, .5), [1.35, 2.2, .07], undefined, .01));
  const breaker = group(slab(.3, .42, .1, tone(0x8d959c, .5, .4), [0, 0, .05], undefined, .02), slab(.2, .06, .02, tone(0xffd23a, .5), [0, .15, .105], undefined, .005)), lever = group(slab(.06, .2, .05, tone(0xd8221e, .4), [0, .09, 0], undefined, .02)); lever.position.set(0, -.04, .12); breaker.add(lever); breaker.position.set(.98, 1.42, .06); hall.add(breaker);
  const shadow = clawShadow(); hall.add(shadow.g);

  // ---- bedroom
  const cot = group(slab(1.24, .1, 2.1, TEAK, [0, .34, 0], undefined, .02), slab(1.3, .95, .08, TEAK, [0, .52, -1.07], undefined, .04), slab(1.3, .5, .07, TEAK, [0, .28, 1.06], undefined, .03)); for (const x of [-.56, .56]) for (const z of [-1, 1]) cot.add(slab(.08, .36, .08, TEAK, [x, .18, z], undefined, .015));
  const mattress = slab(1.18, .16, 2.04, tone(0xe8e2d2, .9), [0, .47, 0], undefined, .06), pillow = mesh(new THREE.SphereGeometry(.3, 28, 18), tone(0xf7f4ec, .9), [0, .62, -.78]); pillow.scale.set(1.25, .36, .62);
  const pattern = canvas(256, 256, (c, w) => { c.fillStyle = '#f0c14b'; c.fillRect(0, 0, w, w); c.strokeStyle = '#d9552f'; c.lineWidth = 20; for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(0, i * 85 + 42); c.lineTo(w, i * 85 + 42); c.stroke(); } c.strokeStyle = '#7c2f6b'; c.lineWidth = 6; for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(0, i * 85 + 62); c.lineTo(w, i * 85 + 62); c.stroke(); } }); pattern.repeat.set(2, 3);
  const spread = cloth(1.9, 1.5, 0xffffff, 80); spread.geometry.dispose(); spread.geometry = new THREE.PlaneGeometry(1.5, 1.9, 44, 60); spread.geometry.rotateX(-Math.PI / 2); spread.material = new THREE.MeshStandardMaterial({ map: pattern, roughness: .9, side: THREE.DoubleSide }); const rest = spread.geometry.attributes.position.array.slice(); spread.position.set(0, .56, .12);
  cot.add(mattress, pillow, spread); cot.position.set(0, 0, -3.35); bed.add(cot);
  const sky = canvas(128, 128, (c, w) => { c.fillStyle = '#10204c'; c.fillRect(0, 0, w, w); c.fillStyle = '#fff6d8'; c.beginPath(); c.arc(82, 44, 19, 0, 7); c.fill(); }), pane = new THREE.MeshBasicMaterial({ map: sky }); const windowG = group(flat(1, 1.1, pane, [0, 0, .02], [0, 0, 0])); for (const x of [-.52, .52]) windowG.add(slab(.07, 1.22, .08, TEAK, [x, 0, .04], undefined, .01)); for (const y of [-.58, .58]) windowG.add(slab(1.12, .07, .08, TEAK, [0, y, .04], undefined, .01)); for (let i = -2; i <= 2; i++) windowG.add(rod(.013, 1.1, tone(0x20242c, .4, .6), [i * .17, 0, .05], undefined, 10)); windowG.position.set(-2.59, 1.65, -2.2); windowG.rotation.y = Math.PI / 2; bed.add(windowG);
  const clock2 = wallClock(); clock2.g.position.set(-.5, 2.02, -4.55); bed.add(clock2.g);
  const dome = shield(); dome.g.position.set(0, .3, -3.35); bed.add(dome.g);

  const phone = smartphone(); g.add(phone.g);
  const home = {
    g, hall, bed, board, fan, sofa, chair, clock, clock2, lever, shadow, cot, dome, phone, pads, pillow,
    lights(k) { tube.emissiveIntensity = k * 2.4; tube.color.setScalar(.25 + .75 * k); tubeLamp.intensity = k * 2.2; },
    // The bedsheet: `lump` 0 flat to 1 wrapped round somebody, `shake` in metres, `peek` lifts the end by the pillow, `legs` covers only the legs of somebody who sits up.
    spread, sheet(lump, t = 0, shake = 0, peek = 0, legs = 0, side = 0) { const a = spread.geometry.attributes.position.array; for (let i = 0; i < a.length; i += 3) { const x = rest[i], z = rest[i + 2], w = .3 + .06 * Math.sin(z * 3 + 1), body = Math.exp(-(((x - side) / w) ** 4)) * smooth((.86 - Math.abs(z + .05)) / .3) * (.3 + .1 * Math.cos(z * 3.2 + .6)) * (1 - legs * (1 - .62 * smooth((z + .55) / .25))), fold = .014 * Math.sin(x * 17 + z * 5) + .011 * Math.sin(z * 21 - x * 9), over = Math.max(0, Math.abs(x) - .6); a[i] = x - Math.sign(x) * over * .7; a[i + 1] = Math.max(.012, .028 + body * lump + fold * (.35 + lump)) - over * 2.1 + shake * Math.sin(t * 60 + z * 8) * lump + peek * .16 * smooth((-z - .72) / .2) * Math.exp(-((x / .4) ** 4)); a[i + 2] = z; } spread.geometry.attributes.position.needsUpdate = true; spread.geometry.computeVertexNormals(); },
    bounce(k) { mattress.scale.y = 1 - k * .55; mattress.position.y = .47 - k * .04; },
    reset() { home.sheet(0); home.bounce(0); spread.visible = true; fan.set(0); board.set(true, 2); board.nine(0); lever.rotation.x = 0; shadow.set(0); dome.set(0); phone.set('idle', 0); home.lights(1); g.children.forEach(o => { o.visible = true; }); g.visible = true; chair.position.set(-1.95, 0, 4.85); chair.rotation.set(0, 2.5, 0); sofa.position.set(-2.16, 0, 3.3); sofa.rotation.set(0, 0, 0); phone.g.position.set(-1.98, .72, 4.24); phone.g.rotation.set(-Math.PI / 2, 0, 2.3); phone.g.scale.setScalar(1); phone.g.visible = true; clock.set(12, 30); clock2.set(3, 3); },
  };
  return home;
}

export function plasticChair() {              // the white moulded chair found in every house
  const g = group(), m = tone(0xf3f3ef, .35), seat = slab(.46, .035, .44, m, [0, .43, 0], undefined, .015); g.add(seat); for (const x of [-1, 1]) { g.add(rod(.022, .45, m, [x * .22, .215, .2], [-.1, 0, x * .1], 12), rod(.022, .45, m, [x * .22, .215, -.2], [.12, 0, x * .1], 12), rod(.022, .48, m, [x * .215, .68, -.24], [-.18, 0, 0], 12), rod(.02, .22, m, [x * .24, .54, .16], undefined, 12), slab(.05, .03, .44, m, [x * .24, .655, -.02], undefined, .013)); }
  for (let i = -2; i <= 2; i++) g.add(slab(.05, .4, .02, m, [i * .078, .7, -.245], [-.18, 0, 0], .009)); g.add(slab(.48, .08, .035, m, [0, .92, -.285], [-.18, 0, 0], .016)); return g;
}
// The pile that sits with the hoodie: folded shirts on the seat and one thrown over the back.
export function shirts() { const g = group(); [0xe8a13a, 0x3aa38b, 0xe9e4d8].forEach((c, i) => g.add(slab(.36 - i * .02, .055, .32, tone(c, .9), [.01 * i, .475 + i * .055, .03], [0, .12 * (i - 1), 0], .025))); const b = bundle(0xb8478a, .16, 3); b.position.set(-.16, .53, .16); const c = bundle(0xe9b23a, .17, 6), d = bundle(0xf0ede2, .13, 9); c.position.set(.12, .66, .12); d.position.set(-.05, .72, .06); g.add(b, c, d); return g; }

function switchboard() {                      // faces +z: one big rocker switch and the fan regulator
  const g = group(slab(.34, .44, .05, tone(0xb9a582, .5), [0, 0, .02], undefined, .03)), rocker = group(slab(.09, .15, .035, tone(0xddd6c2, .4), [0, 0, 0], undefined, .015), slab(.03, .012, .006, tone(0xe33b2e, .4), [0, .045, .02], undefined, .002)); rocker.position.set(-.085, .1, .055); g.add(rocker, slab(.12, .19, .01, tone(0x7d6c50, .5), [-.085, .1, .046], undefined, .02));
  const face = canvas(256, 256, c => { c.fillStyle = '#23252c'; c.beginPath(); c.arc(128, 128, 126, 0, 7); c.fill(); c.fillStyle = '#fff'; c.font = '800 42px Anek'; c.textAlign = 'center'; c.textBaseline = 'middle'; for (let i = 0; i <= 5; i++) { const a = -Math.PI * .75 + i * Math.PI * .3; c.fillStyle = i === 5 ? '#ff4a3a' : '#fff'; c.fillText(String(i), 128 + Math.sin(a) * 98, 128 - Math.cos(a) * 98 + 4); } });
  const dial = mesh(new THREE.CircleGeometry(.105, 40), new THREE.MeshStandardMaterial({ map: face, roughness: .5, transparent: true }), [.075, -.08, .048]), knob = group(rod(.06, .05, tone(0xd8d0ba, .4), [0, 0, 0], [Math.PI / 2, 0, 0]), slab(.022, .1, .022, tone(0xe33b2e, .4), [0, .012, .03], undefined, .006)); dial.castShadow = false; knob.position.set(.075, -.08, .07); g.add(dial, knob);
  const spare = slab(.07, .1, .02, tone(0xffffff, .4), [.09, .13, .05], undefined, .012); g.add(spare); const lamp = new THREE.PointLight(0xff2a1a, 0, 3); lamp.position.set(.07, -.05, .4); g.add(lamp);
  const show = canvas(256, 160, () => {}), sign = mesh(new THREE.PlaneGeometry(.34, .2125), new THREE.MeshBasicMaterial({ map: show, transparent: true }), [.0, .36, .1]); sign.castShadow = false; g.add(sign); show.redraw((c, w, h) => { c.fillStyle = '#1a0406'; c.beginPath(); c.roundRect(4, 4, w - 8, h - 8, 24); c.fill(); c.strokeStyle = '#ff3222'; c.lineWidth = 8; c.stroke(); c.fillStyle = '#ff3222'; c.font = '800 150px Anek'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('99', w / 2, h / 2 + 12); });
  return { g, rocker, knob, set(on, step) { rocker.rotation.x = on ? -.22 : .22; knob.rotation.z = Math.PI * .75 - step * Math.PI * .3; knob.position.z = .07; }, nine(k) { sign.scale.setScalar(Math.max(k, 1e-3)); sign.visible = k > .01; lamp.intensity = k * .5; } };
}
export function ceilingFan() {
  const g = group(), rodG = group(rod(.018, .42, tone(0xf0e9d8, .4), [0, -.21, 0]), mesh(new THREE.ConeGeometry(.08, .1, 24), tone(0xf0e9d8, .4), [0, -.05, 0], [Math.PI, 0, 0])), body = group(), turn = group(), brown = tone(0x7b4a2a, .35, .1, { side: THREE.DoubleSide }); g.add(rodG, body); body.add(turn); body.position.y = -.46;
  turn.add(rod(.15, .1, tone(0xf0e9d8, .35), [0, 0, 0]), rod(.09, .05, tone(0xc89a2a, .3, .7), [0, -.07, 0])); const blades = [0, 1, 2].map(i => { const a = group(slab(.62, .012, .15, brown, [.5, 0, 0], [.2, 0, 0], .005)); a.rotation.y = i / 3 * TAU; turn.add(a); return a; });
  const disc = mesh(new THREE.RingGeometry(.14, .83, 60), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false }), [0, 0, 0], [Math.PI / 2, 0, 0]); disc.castShadow = false; body.add(disc);
  const stub = rod(.018, .3, tone(0xf0e9d8, .4), [0, .2, 0]); body.add(stub);
  return { g, body, set(angle, { blur = 0, drop = 0, tilt = 0, swing = 0, x = 0, z = 0 } = {}) { turn.rotation.y = -angle; disc.material.opacity = blur * .17; blades.forEach(b => { b.children[0].visible = blur < .95; }); body.position.set(x, -.46 - drop, z); body.rotation.set(tilt, 0, swing); stub.visible = drop > .01; } };
}
function wallClock() {
  const face = canvas(256, 256, c => { c.fillStyle = '#fffdf4'; c.beginPath(); c.arc(128, 128, 126, 0, 7); c.fill(); c.fillStyle = '#1c1c22'; c.font = '800 36px Anek'; c.textAlign = 'center'; c.textBaseline = 'middle'; for (let i = 1; i <= 12; i++) c.fillText(String(i), 128 + Math.sin(i / 12 * TAU) * 98, 130 - Math.cos(i / 12 * TAU) * 98); });
  const m = new THREE.MeshStandardMaterial({ map: face, emissiveMap: face, emissive: 0x9fffd0, emissiveIntensity: 0, roughness: .5 }), dial = mesh(new THREE.CircleGeometry(.2, 48), m, [0, 0, .02]), hand = (w, h, c) => { const q = group(slab(w, h, .008, tone(c, .5), [0, h / 2 - .02, 0], undefined, .003)); return q; }, hr = hand(.02, .12, 0x14141a), mn = hand(.014, .17, 0xd8221e); hr.position.z = .03; mn.position.z = .036; const g = group(dial, ring(.205, .022, tone(0x7a2a1a, .4), [0, 0, .02]), hr, mn);
  return { g, set(h, min, k = 0) { hr.rotation.z = -(h + min / 60) / 12 * TAU; mn.rotation.z = -min / 60 * TAU; m.emissiveIntensity = k; } };
}
// `mode`: idle, ping (a message), lock (face check), ok (green tick), feed (scrolled by `s`), torch.
export function smartphone(time = '12:30') {
  const T = canvas(180, 380, () => {}), screen = new THREE.MeshBasicMaterial({ map: T }), g = group(slab(.095, .195, .014, tone(0x15161c, .3, .4), [0, 0, 0], undefined, .012), mesh(new THREE.PlaneGeometry(.084, .18), screen, [0, 0, .0085])), lamp = new THREE.PointLight(0xa8d0ff, 0, 2.4, 1.5), torch = ball(.008, glow(0xffffff, 5), [.03, .08, -.01]); g.children[1].castShadow = false; lamp.position.z = .16; g.add(lamp, torch); torch.visible = false;
  return { g, lamp, set(mode, k = 1, s = 0) { lamp.intensity = k * .45; screen.color.setScalar(.25 + k * 1.2); torch.visible = mode === 'torch'; T.redraw((c, w, h) => {
    const bg = c.createLinearGradient(0, 0, w, h); bg.addColorStop(0, '#3a7bff'); bg.addColorStop(1, '#a03af0'); c.fillStyle = bg; c.fillRect(0, 0, w, h); c.textAlign = 'center'; c.textBaseline = 'middle';
    if (mode === 'feed') for (let i = -1; i < 3; i++) { const y = i * h - (s * h) % h, tint = ['#ff5a5f', '#ffb52e', '#29c7ac', '#6a5cff'][(((i + Math.floor(s)) % 4) + 4) % 4]; c.fillStyle = tint; c.fillRect(6, y + 6, w - 12, h - 12); c.fillStyle = 'rgba(255,255,255,.95)'; c.beginPath(); c.moveTo(w / 2 - 24, y + h / 2 - 32); c.lineTo(w / 2 + 34, y + h / 2); c.lineTo(w / 2 - 24, y + h / 2 + 32); c.fill(); c.beginPath(); c.arc(w - 26, y + h - 120, 11, 0, 7); c.arc(w - 26, y + h - 84, 11, 0, 7); c.fill(); }
    else { c.fillStyle = '#fff'; c.font = '800 58px Anek'; c.fillText(time, w / 2, 78); if (mode === 'ping') { c.fillStyle = 'rgba(255,255,255,.95)'; c.beginPath(); c.roundRect(12, 130, w - 24, 78, 16); c.fill(); c.fillStyle = '#19b35a'; c.beginPath(); c.arc(42, 169, 18, 0, 7); c.fill(); c.fillStyle = '#222'; c.font = '700 24px Anek'; c.fillText('Machan', 110, 156); c.fillText('dei...', 100, 184); }
      if (mode === 'lock' || mode === 'ok') { const ok = mode === 'ok'; c.strokeStyle = ok ? '#28e06a' : '#fff'; c.lineWidth = 11; c.lineCap = 'round'; for (let i = 0; i < 4; i++) { c.save(); c.translate(w / 2, 230); c.rotate(i * TAU / 4); c.beginPath(); c.moveTo(-54, -30); c.lineTo(-54, -54); c.lineTo(-30, -54); c.stroke(); c.restore(); } if (ok) { c.lineWidth = 17; c.beginPath(); c.moveTo(w / 2 - 28, 232); c.lineTo(w / 2 - 6, 254); c.lineTo(w / 2 + 32, 206); c.stroke(); } } } }); } };
}
export { chappal };

// The monster that the pile throws on the wall: horns, long arms and claws. `k` grows it, `arms` spreads them, `reach` lunges.
export function clawShadow() {
  const m = new THREE.MeshBasicMaterial({ color: 0x02030a, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }), g = group(), body = new THREE.Shape(); body.moveTo(-.75, 0); body.bezierCurveTo(-.8, .8, -.62, 1.15, -.34, 1.3); body.lineTo(-.46, 1.92); body.quadraticCurveTo(-.2, 1.72, 0, 1.74); body.quadraticCurveTo(.2, 1.72, .46, 1.92); body.lineTo(.34, 1.3); body.bezierCurveTo(.62, 1.15, .8, .8, .75, 0); body.closePath();
  const trunk = new THREE.Mesh(new THREE.ShapeGeometry(body, 20), m), arms = [-1, 1].map(s => { const a = clawArm(m); a.position.set(s * .42, 1.12, .001); a.scale.x = s; g.add(a); return a; }); g.add(trunk);
  const eyes = [-1, 1].map(x => { const e = new THREE.Mesh(new THREE.CircleGeometry(.085, 24), new THREE.MeshBasicMaterial({ color: new THREE.Color(0xff0808).multiplyScalar(1.5), toneMapped: false, side: THREE.DoubleSide })); e.position.set(x * .17, 1.5, .01); e.scale.set(1.3, .55, 1); e.rotation.z = x * .4; g.add(e); return e; });
  return { g, set(k, { at = [-1.4, 0, 5.98], turn = Math.PI, size = 1, arms: spread = 0, eyes: e = 0 } = {}) { g.visible = k > .01; m.opacity = clamp(k) * .94; g.position.set(...at); g.rotation.y = turn; g.scale.set(size, size, 1); arms.forEach((a, i) => { a.rotation.z = (i ? 1 : -1) * (spread * 1.0 - .55); }); eyes.forEach(q => { q.visible = e > .02; q.scale.set(1.3 * e, .55 * e, 1); }); } };
}
export function clawArm(material = new THREE.MeshBasicMaterial({ color: 0x02030a, transparent: true, opacity: .9, side: THREE.DoubleSide, depthWrite: false })) {     // along +x, one metre and a half long
  const s = new THREE.Shape(); s.moveTo(0, .13); s.quadraticCurveTo(.6, .22, 1.1, .1); for (const [x, y, back, by] of [[1.62, .36, 1.24, .1], [1.78, .1, 1.26, .0], [1.7, -.18, 1.2, -.08], [1.46, -.38, 1.08, -.12]]) { s.lineTo(x, y); s.lineTo(back, by); } s.quadraticCurveTo(.6, -.02, 0, -.13); s.closePath(); return group(new THREE.Mesh(new THREE.ShapeGeometry(s, 16), material));
}

function shield() {                           // the golden bedsheet armour: a crystal dome with bright edges
  const geo = new THREE.IcosahedronGeometry(1, 2), skin = new THREE.MeshStandardMaterial({ color: 0xffc83a, emissive: 0xffa61a, emissiveIntensity: .35, transparent: true, opacity: .2, roughness: .15, flatShading: true, depthWrite: false, side: THREE.DoubleSide }), edges = new THREE.LineSegments(new THREE.WireframeGeometry(geo), new THREE.LineBasicMaterial({ color: new THREE.Color(0xffd65a).multiplyScalar(1.6), transparent: true })), ball3 = new THREE.Mesh(geo, skin), g = group(ball3, edges), lamp = new THREE.PointLight(0xffc040, 0, 6, 1.3); lamp.position.y = .9; g.add(lamp);
  return { g, set(k, t = 0, hit = 0) { g.visible = k > .01; this.lamp = lamp; const p = 1 + .015 * Math.sin(t * 6) + hit * .05; g.scale.set(1.12 * k * p, 1.35 * k * p, 1.55 * k * p); g.rotation.y = t * .15; skin.opacity = .13 + hit * .35 + .04 * Math.sin(t * 5); lamp.intensity = k * (.8 + .2 * Math.sin(t * 5) + hit * 1.4); } };
}

// A hall that never ends, for the sprint: the same four metres again and again, and the bedroom door far away.
export function endlessHall(length = 48) {
  const g = group(floor(2.6, length, [0, 0, -length / 2]), wall(length, [-1.3, 0, -length / 2], Math.PI / 2), wall(length, [1.3, 0, -length / 2], -Math.PI / 2), wall(2.6, [0, 0, 0], Math.PI)); g.add(flat(2.6, length, tone(0xf5efdf, .95), [0, 3, -length / 2], [Math.PI / 2, 0, 0]));
  const colours = [0xd9552f, 0x2f8c7a, 0xe0a52a, 0x6a4bb0], frame = slab(.05, .5, .4, TEAK, undefined, undefined, .02); for (let i = 0; i < length / 2; i++) { const s = i % 2 ? 1 : -1, f = frame.clone(); f.position.set(s * 1.28, 1.75, -1 - i * 2); g.add(f, flat(.32, .42, tone(colours[i % 4], .7), [s * 1.25, 1.75, -1 - i * 2], [0, -s * Math.PI / 2, 0])); if (i % 2) g.add(slab(.14, 3, .24, tone(0xe2d2ac, .9), [1.25, 1.5, -2 - i * 2]), slab(.14, 3, .24, tone(0xe2d2ac, .9), [-1.25, 1.5, -2 - i * 2])); }
  const door = group(flat(1.1, 2.1, new THREE.MeshBasicMaterial({ color: new THREE.Color(0x5f8dff).multiplyScalar(1.3) }), [0, 1.05, .02], [0, 0, 0])); for (const x of [-1, 1]) door.add(slab(.1, 2.2, .1, TEAK, [x * .58, 1.1, .05])); door.add(slab(1.3, .1, .1, TEAK, [0, 2.2, .05])); door.position.z = -length + .05; g.add(door, wall(2.6, [0, 0, -length], 0)); g.visible = false; return g;
}
