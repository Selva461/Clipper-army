// A second statue beside the first. Appa believes Bala is studying at Guna's; the only place left to hide was in full view.
import * as THREE from 'three';
import { V, TAU, group, mesh, slab, rod, ball, tone, glow, rng, ring } from './kit.js';
import { mix, ramp, ease, outBack, pulse, decay, wob } from './moves.js';
import { person, STAND, walk, mixFace } from './people.js';
import { buildFx } from './fx.js';
import { buildHome, NEW_YEAR } from './set.js';
import { nightSky } from './outside.js';
import { label, put, clear, bucket, offHand } from './props.js';

export const JOKES = [[15.2, 18.9, 'float', 'five people hold him up']];
export const HITS = [], CUTS = [2.42, 5.25, 7.85, 12.2, 18.9, 22.75, 27.05];       // each cut waits until its line is over
// The acting below is written on its own clock, one shot after the other; `acted` stretches every shot to the length its line needs.
// The long shot in the middle, a man taken down like a log, is played in real seconds instead.
const SHOTS = [0, 2.1, 4.5, 7.15, 11.2, 16.3, 19.3, 22.4, 26], [, A, B, C, D, F, G, H] = SHOTS, FILM = [0, ...CUTS, 30.9];
const acted = t => { const i = CUTS.filter(c => t >= c).length; return mix(SHOTS[i], SHOTS[i + 1], Math.min(.9999, ramp(t, FILM[i], FILM[i + 1]))); };
const STEP = .55, TOP = 1.1, PLINTH = 1.4, SPOT = [.28, TOP, -.6], YAW = -.3, AHEAD = V(-.56, .76, .34).normalize();

// Both statues hold the arm by the same rule: straight out from the shoulder, towards `dir`, a direction in the street.
function pointing(who, pose, dir, side = 'r') {
  who.root.visible = true; const wide = who.belly ? 1.2 : 1, x = side === 'r' ? -1 : 1; who.pose(pose); who.root.updateWorldMatrix(true, true);
  const from = who.chest.localToWorld(V(x * .19 * wide, .39, 0)), size = who.root.scale.x; who.pose(pose, { [`${side}h`]: from.addScaledVector(dir, .535 * size) }); who.point(side, 1); return who;
}

function stoneMan() {                                                // an invented signpost: nobody real, only the way to the bus stand
  const man = person('barber'), rock = tone(0x8d938c, .92); man.at(0, 0, 0, -.28); pointing(man, { ...STAND, lh: [.3, .98, .02], le: [1, 0, -.4] }, AHEAD); man.face([1, 1, .3, 0, .25, .8, 0, .3]);
  man.root.updateMatrixWorld(true); const copy = man.root.clone(true); copy.traverse(o => { if (o.isMesh) { const cap = o.geometry.type === 'CircleGeometry'; o.material = rock; o.castShadow = o.receiveShadow = true; if (cap) o.visible = false; } }); man.root.visible = false; return copy;
}

function pedestal() {
  const g = group(), red = tone(0x7d3b32, .85), cap = tone(0xb9a68c, .8), steel = tone(0x9aa0a6, .35, .8);
  for (const [w, h, d, x, y, z] of [[3.3, STEP, 1.9, .2, 0, -.95], [2.5, TOP - STEP, 1.5, .2, STEP, -1.15], [1.05, PLINTH - TOP, .85, -.42, TOP, -1.45]]) g.add(slab(w, h - .06, d, red, [x, y + h / 2 - .03, z], undefined, .01), slab(w + .08, .06, d + .08, cap, [x, y + h - .03, z], undefined, .015));
  const sign = label(1.5, .36, 1000, 240, (c, w, h) => { c.fillStyle = '#163a2c'; c.fillRect(0, 0, w, h); c.strokeStyle = '#e8c86a'; c.lineWidth = 12; c.strokeRect(12, 12, w - 24, h - 24); c.fillStyle = '#fff3cf'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = '800 78px Anek'; c.fillText('← பஸ் ஸ்டாண்டு', w / 2, 82); c.font = '800 62px Anek'; c.fillText('BUS STAND THIS WAY', w / 2, 172); }, true);
  sign.position.set(.35, STEP + .27, -.335); g.add(slab(1.56, .42, .03, tone(0x6a4c20, .6), [.35, STEP + .27, -.353], undefined, .01), sign);
  for (const z of [-.95, -1.5]) g.add(rod(.032, 3.3, steel, [1.36, TOP + 1.65, z])); for (let y = .35; y < 3.2; y += .42) g.add(rod(.022, .55, steel, [1.36, TOP + y, -1.225], [Math.PI / 2, 0, 0]));
  const notice = label(.56, .74, 560, 740, (c, w, h) => { c.fillStyle = '#ffd21e'; c.fillRect(0, 0, w, h); c.fillStyle = '#14120e'; c.fillRect(0, 0, w, 150); c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = '#ffd21e'; c.font = '900 104px Anek'; c.fillText('NOTICE', w / 2, 82); c.fillStyle = '#14120e'; c.font = '800 78px Anek'; ['சிலை மேல', 'ஏறாதீங்க!'].forEach((x, i) => c.fillText(x, w / 2, 250 + i * 96)); c.font = '800 70px Anek'; ['DO NOT', 'CLIMB'].forEach((x, i) => c.fillText(x, w / 2, 500 + i * 92)); }); notice.position.set(1.16, TOP + 2.35, -.9); g.add(notice, slab(.6, .78, .02, tone(0x3a3a40, .5), [1.16, TOP + 2.35, -.913], undefined, .01));
  const horn = group(mesh(new THREE.CylinderGeometry(.27, .05, .36, 36, 1, true), tone(0xb9bdb6, .45, .5)), rod(.07, .16, tone(0x6a6e70, .5, .5), [0, -.24, 0])); horn.children[0].material.side = THREE.DoubleSide; horn.position.set(1.28, TOP + 3.1, -.95); horn.rotation.set(1.35, 0, .5); g.add(horn); return g;
}

function street() {
  const g = group(), r = rng(21), bulbs = []; const ground = new THREE.Mesh(new THREE.PlaneGeometry(60, 40), tone(0x4a4a52, .9)); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; g.add(ground);
  for (const [x, w, h, z] of [[-6.2, 4.2, 6.2, -10], [-1.6, 4.0, 4.4, -11], [3.2, 4.6, 7.2, -10.5], [7.8, 4, 5.4, -10]]) { g.add(slab(w, h, 2, tone([0x59506e, 0x6e5650, 0x4c5a70][Math.floor(r() * 3)], .9), [x, h / 2, z], undefined, .03)); for (let i = 0; i < w - 1; i += .95) for (let y = 1.2; y < h - .6; y += 1.1) if (r() > .35) g.add(slab(.5, .6, .03, glow(r() > .4 ? 0xffd48a : 0x9cc8ff, .9), [x - w / 2 + .8 + i, y, z + 1.02], undefined, .01)); }
  for (const z of [-4.4, -6.6]) { for (const x of [-4.4, 4.4]) g.add(rod(.05, 4.6, tone(0x45484f, .6), [x, 2.3, z])); for (let i = 0; i <= 18; i++) { const m = glow([0xff4d6d, 0xffd23f, 0x3ddcff, 0x7dff6a, 0xff8a2b][i % 5], 2); g.add(ball(.07, m, [-4.4 + i * 8.8 / 18, 4.6 - .9 * Math.sin(i / 18 * Math.PI), z])); bulbs.push(m); } }
  const arch = label(3.0, .9, 1200, 360, (c, w, h) => { c.fillStyle = '#2a0d4a'; c.fillRect(0, 0, w, h); c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = '#ffe27a'; c.font = '900 130px Anek'; c.fillText('HAPPY', w / 2, 105); c.fillText('NEW YEAR', w / 2, 255); }, true); arch.position.set(-3.1, 3.1, -5.2); arch.rotation.y = .25; g.add(arch); for (const x of [-4.5, -1.7]) g.add(rod(.05, 2.7, tone(0x45484f, .6), [x, 1.35, -5.3]));
  return { g, set(t) { bulbs.forEach((m, i) => { m.emissiveIntensity = .8 + 2.4 * ((Math.floor(t * 4) + i) % 3 === 0 ? 1 : .25); }); } };
}

// People who watch: whole bodies, feet on the ground, one arm up with a phone. `away` shows their backs.
function watcher(i) {
  const g = group(), cloth = tone([0x2fa39a, 0xe0872d, 0x7a4fc9, 0x3b7ddd, 0xd94a78, 0x4fae4a, 0xc9c2b0][i % 7], .8), skin = tone([0x8a5432, 0x9d6239, 0x74452a][i % 3], .7), body = mesh(new THREE.CapsuleGeometry(.2, .42, 8, 18), cloth, [0, 1.0, 0]), hair = mesh(new THREE.SphereGeometry(.262, 24, 14, 0, TAU, 0, 1.75), tone(0x15110f, .7), [0, 1.6, -.02], [-.35, 0, 0]); body.scale.z = .78;
  g.add(body, ball(.245, skin, [0, 1.58, 0]), rod(.07, .1, skin, [0, 1.34, 0]), hair); for (const x of [-1, 1]) g.add(rod(.075, .76, tone(0x26304a, .85), [x * .1, .4, 0]), slab(.11, .06, .25, tone(0x2a1c14, .7), [x * .1, .03, .04], undefined, .02), ball(.045, skin, [x * .25, 1.58, 0]));
  const up = group(rod(.045, .5, skin, [0, .25, 0]), ball(.062, skin, [0, .53, 0]), slab(.095, .18, .016, tone(0x101217, .3), [0, .62, .05], undefined, .006), slab(.08, .155, .004, glow(0x8fb6ff, 1.1), [0, .62, .039], undefined, .001)), down = group(rod(.045, .5, skin, [0, -.25, 0]), ball(.058, skin, [0, -.52, 0])); up.position.set(.25, 1.22, .05); up.rotation.set(.55, 0, -.12); down.position.set(-.25, 1.24, 0); down.rotation.z = -.1; for (const y of [.555, .58, .605]) up.add(rod(.0125, .05, skin, [.045, y, .03], [0, 0, 1.4], 10)); up.add(rod(.0145, .08, skin, [-.045, .575, .026], [0, 0, -.35], 10)); g.add(up, down); return { g, up, down, screen: up.children.slice(2, 4), k: i * 1.7 };
}

function crow() {
  const black = tone(0x15161c, .45), g = group(), body = mesh(new THREE.SphereGeometry(.1, 24, 18), black, [0, .17, 0]), head = group(ball(.068, tone(0x24252d, .5), [0, 0, 0]), mesh(new THREE.ConeGeometry(.022, .1, 12), tone(0x0c0c10, .3), [0, -.005, .1], [Math.PI / 2, 0, 0])); body.scale.set(.85, .85, 1.5); head.position.set(0, .28, .13);
  for (const x of [-1, 1]) head.add(ball(.014, tone(0xffffff, .2), [x * .05, .015, .045])); g.add(body, head, slab(.1, .02, .2, black, [0, .16, -.2], [.2, 0, 0], .01)); for (const x of [-1, 1]) g.add(rod(.007, .1, tone(0x3a3530, .6), [x * .035, .05, 0], undefined, 8));
  const wings = [-1, 1].map(x => { const w = group(slab(.3, .015, .17, black, [x * .15, 0, -.02], undefined, .007)); w.position.set(x * .06, .2, 0); g.add(w); return w; });
  return { g, set(t, fly) { head.rotation.set(0, .7 * Math.sign(Math.sin(t * 2.3)) * ease(Math.abs(Math.sin(t * 2.3)), .1, .5), 0); wings.forEach((w, i) => { const x = i ? 1 : -1; w.visible = fly > .02; w.rotation.z = x * .9 * Math.sin(t * 34); }); } };
}

const washing = (color, stripe, w = .26, h = .44) => { const m = tone(color, .9), s = tone(stripe, .9), g = group(rod(.062, w, m, [0, 0, 0], [0, 0, Math.PI / 2], 24)); for (const z of [-1, 1]) g.add(slab(w, h, .014, m, [0, -h / 2, z * .057], undefined, .006), slab(w + .004, .04, .018, s, [0, -h + .07, z * .057], undefined, .004)); return g; };

export default function (S, ui) {
  const stone = stoneMan(), base = pedestal(), town = street(), sky = nightSky([.6, 3.1, 5.4, 9.6, 12.8, 17.5], .1), outside = group(stone, base, town.g, sky.g), home = buildHome(NEW_YEAR), tub = bucket(0x2f7de0);
  const hero = person('hero'), appa = person('appa'), amma = person('amma'), low = person('traffic'), mid = person('police'), high = person('police'), cast = [hero, appa, amma, low, mid, high], bird = crow(), wet = [washing(0xd8344a, 0xffffff), washing(0xf1ede0, 0x1f8a5b), washing(0xe8a13a, 0x7a1f3a)], fx = [buildFx(), buildFx()], front = [0, 1, 2, 3, 4].map(watcher), behind = [5, 6, 7, 8, 9, 10].map(watcher); mid.voice = high.voice = 'nobody';
  stone.position.set(-.42, PLINTH, -1.5); stone.scale.setScalar(1.62); S.scene.add(outside, home.g, tub, bird.g, ...wet, ...cast.map(w => w.root), ...front.map(w => w.g), ...behind.map(w => w.g), ...fx.map(f => f.g));
  for (const side of ['l', 'r']) { const cotton = tone(0xdedacd, .9); appa.arms[side].up.add(rod(.084, .17, cotton, [0, -.085, 0], undefined, 24), ball(.1, cotton, [0, -.005, 0]), ring(.084, .008, tone(0xc9c4b4, .9), [0, -.17, 0], [Math.PI / 2, 0, 0])); appa.chest.add(ball(.113, cotton, [side === 'l' ? .2 : -.2, .4, 0])); }      // a vest with sleeves: a bare arm at the edge of the picture reads badly
  const FREEZE = { ...STAND, lh: [.27, .93, .07], le: [1, 0, -.4], chest: [-.03, 0, 0], head: [-.1, -.18, 0] }, ON_HIP = { rh: [-.34, .98, .02], re: [-1, 0, -.4] }, BOTH = { ...ON_HIP, lh: [.34, .98, .02], le: [1, 0, -.4] };
  const world = (who, ...at) => who.body.localToWorld(V(...at)), perch = (who, t, fly = 0) => { who.root.updateWorldMatrix(true, true); bird.g.visible = true; who.head.g.localToWorld(bird.g.position.set(0, .29, -.03)); bird.g.rotation.set(0, -.7, 0); bird.set(t, fly); };
  const crowd_ = (w, x, z, turn, t) => { w.g.visible = true; w.g.scale.setScalar(1); w.g.position.set(x, 0, z); w.g.rotation.y = turn; w.up.rotation.set(.5 + .05 * Math.sin(t * 2 + w.k), 0, -.12); w.down.rotation.set(0, 0, -.1); w.screen.forEach(o => { o.visible = true; }); };
  const crowd = (t, rows = [[-1.35, 3.3], [-.62, 3.6], [.12, 3.45], [.92, 3.65], [1.6, 3.3]]) => { front.forEach((w, i) => crowd_(w, ...rows[i], Math.PI + .1 * Math.sin(t + w.k), t)); };
  // Two hands up under a log: everybody stands on the ground beside it and holds it from below.
  const holding = (w, x, z, turn, k, bob) => { w.g.visible = true; w.g.position.set(x, 0, z); w.g.rotation.y = turn; w.g.scale.setScalar(.93); w.screen.forEach(o => { o.visible = false; }); w.up.rotation.set(mix(.9, .3, k) + bob, 0, .1); w.down.rotation.set(Math.PI + mix(.9, .3, k) - bob, 0, -.1); };
  const onlookers = (t, shift = 0) => behind.forEach((w, i) => { w.g.visible = true; w.g.position.set(-2.9 + i * 1.15 + shift, 0, -.95 - (i % 2) * .5); w.g.rotation.y = .12 * Math.sin(t * .9 + w.k); w.up.rotation.x = .75 + .06 * Math.sin(t * 2 + w.k); });
  const second = (t, more = {}) => pointing(hero.at(...SPOT, YAW), { ...FREEZE, ...more }, AHEAD);

  return film => {
    const t = acted(film); fx.forEach(f => f.reset()); clear(cast, [...wet, tub, bird.g]); [...front, ...behind].forEach(w => { w.g.visible = false; }); appa.head.specs('#fff', 0); cast.forEach(w => { w.point('l', 0); w.point('r', 0); }); const out = t < H; outside.visible = out; home.g.visible = !out; base.visible = stone.visible = true; town.g.position.x = 0; town.set(t); sky.set(t);
    S.mood(out ? 'NIGHT_ROAD' : 'DAY_BRIGHT', out ? [0, 1, -.6] : [0, 0, 2.6]); ui.glow = out ? .5 : .32; ui.dark = out ? .3 : .22; if (out) { S.key.position.set(2.2, 5.6, 5.4); S.key.target.position.set(0, 1.9, -.9); const { k, color } = sky.light(t); S.hemi.color.lerp(color, k * .35); }
    const rung = y => V(1.36, TOP + y, -1.0), cops = (pull, hand = 0) => {          // white shirt at his feet, one with his back to us at his waist, one up on the ladder side
      low.root.visible = mid.root.visible = high.root.visible = true;
      low.at(-.2, STEP, -.16, 1.9).pose({ ...STAND, hip: [0, .64, -.06], hipR: [.1, 0, 0], chest: [.62, 0, 0], head: [-.85, .1, 0], rh: [-.3, .98, .06], re: [-1, 0, -.4], lh: [mix(.2, .24, hand), mix(.9, 1.5, hand), .42] }, hand ? {} : { lh: world(hero, .09, .2, .1), rh: world(hero, -.1, .2, .12) }).face('focused', [.2, .5]);
      mid.at(.84, 0, .34, Math.PI + .2).pose({ ...STAND, head: [-.4, 0, 0], lh: [.3, 1.5 + .05 * Math.sin(t * 7), .34], rh: [-.3, 1.5 + .05 * Math.sin(t * 7 + .6), .34], le: [1, -.4, 0], re: [-1, -.4, 0] });
      high.at(.92, TOP, -1.0, -.95).pose({ ...STAND, chest: [.12, 0, .03 * Math.sin(t * 8) * pull], head: [0, 0, 0] }, { lh: rung(1.19), rh: world(hero, .3, 1.27, -.2) }).face(mixFace('focused', 'panicked', .4), [-.2, .1]);
    };
    if (t < A) {                                                     // one pedestal, two statues, three policemen
      const k = ramp(t, 0, A); second(t).face('deadpan', [-.8, .15]); cops(1); crowd(t); appa.root.visible = true; appa.at(.5, 0, 3.4, Math.PI).pose({ ...STAND, head: [-.2, 0, 0] }); put(bird.g, [-.42, PLINTH + 3.16, -1.52], [0, -.6, 0]); bird.set(t, 0); S.cam([.1, 2.25, 5.5 + .6 * k], [.08, 2.55, -1], 46, .015); S.shake(decay(t, .1, .3) * .3, t);
    } else if (t < B) {                                              // only the lips move
      const k = ramp(t, A, B), fly = ramp(t, 3.3, 3.85), look = ease(t, 3.95, 4.1); second(t).face([1.05, .9, .1, .02, -.1, .75, 0, 0], [mix(-.8, 0, look), .15 + .8 * look]); cops(1); mid.root.visible = false; perch(hero, t, fly < 1 ? 1 : 0); if (fly < 1) { const to = bird.g.position.clone(); bird.g.position.lerpVectors(V(-.42, PLINTH + 3.16, -1.52), to, fly).y += .35 * Math.sin(fly * Math.PI); bird.g.visible = fly > 0; }
      S.cam([.1, 2.3, 2.75 - .3 * k], [.14, 2.62, -.6], 43, -.02);
    } else if (t < C) {                                              // a fair question
      const k = ramp(t, B, C), shrug = ease(t, 4.8, 5.1); second(t).face('deadpan', [-.8, .15]); cops(0); mid.root.visible = false; perch(hero, t); low.at(-.5, STEP, -.12, .75).pose({ ...STAND, lh: [mix(.34, .46, shrug), mix(.98, 1.12, shrug), mix(.02, .3, shrug)], rh: [-mix(.34, .46, shrug), mix(.98, 1.12, shrug), mix(.02, .3, shrug)], le: [1, -.4, -.2], re: [-1, -.4, -.2], chest: [.03, 0, 0], head: [-.02, .1, .08 * Math.sin(t * 3)] }).face(mixFace('focused', 'deadpan', .5), [mix(.1, .75, pulse(t, 6.2, .9)), .2 + .5 * pulse(t, 6.2, .9)]);
      S.cam([-.12, 1.95, 4.3 - .35 * k], [-.06, 2.12, -.4], 42, .02);
    } else if (t < D) {                                              // why he is up there, and who is down here
      const k = ramp(t, C, D), see = ease(t, 9.3, 9.6), turn = ease(t, 10.0, 10.75); second(t, { head: [.16 * see, -.05, 0] }).face(mixFace('panicked', 'horrified', see), [.35 * see, -.55 * see]); cops(1); perch(hero, t); crowd(t); appa.root.visible = true; appa.at(.52, 0, 2.5, Math.PI - 2.75 * turn).pose({ ...STAND, head: [-.2 * (1 - turn), .25 * Math.sin(turn * Math.PI), 0], lh: [-.1, 1.06, .3], rh: [.1, 1.1, .32], le: [.7, -1, 0], re: [-.7, -1, 0] }).face('deadpan', [0, .1]); appa.head.specs('#ffffff', .85 * decay(t, 10.75, .5)); front[2].g.visible = false; front[3].g.position.x = 1.9;
      S.cam([mix(.1, .3, see), 1.9, mix(5.1, 4.9, k)], [mix(.1, .3, see), mix(2.35, 2.1, see), -.6], mix(41, 44, see), 0); S.shake(decay(t, 10.75, .35) * .5, t);
    } else if (t < F) {                                              // one statue is taken down, stiff as a log, and never stops pointing
      const u = film - FILM[4], lean = .46 * ease(u, 1.45, 2.3), over = ease(u, 3.05, 4.35), wobble = .035 * Math.sin(u * 15) * pulse(u, 2.2, .95), bob = over * .02 * Math.sin(u * 4.2), up = ease(u, 2.9, 4.2), k = ramp(u, 0, 6.7);
      hero.at(mix(SPOT[0], .0, over), mix(TOP, 1.86, over) + bob, mix(SPOT[2], -.32, over)); hero.root.rotation.set(0, mix(YAW, -.24, over), -mix(lean, 1.53, over) + wobble, 'YXZ'); hero.root.visible = true; hero.pose(FREEZE); hero.root.updateWorldMatrix(true, true);
      const stiff = AHEAD.clone().applyAxisAngle(V(0, 1, 0), -YAW).transformDirection(hero.root.matrixWorld); pointing(hero, { ...FREEZE, head: [-.05, .1 * over, 0] }, stiff).face(u < 4.6 ? 'deadpan' : mixFace('deadpan', 'panicked', .45), [u < 4.6 ? -.2 + .5 * ease(u, 2.3, 2.6) : .1, u < 4.6 ? .1 - .5 * ease(u, 2.4, 2.6) * (1 - over) : -.1]);
      cops(1); const grab = ease(u, 1.0, 1.4), under = d => world(hero, .17, d, .02);
      low.at(mix(-.2, -.4, over), STEP, mix(-.16, -.3, over), mix(1.9, 1.6, over)).pose({ ...STAND, hip: [0, mix(.64, .8, over), mix(-.06, 0, over)], hipR: [mix(.1, 0, over), 0, 0], chest: [mix(.62, .05, over), 0, 0], head: [mix(-.85, -.1, over), .1, 0] }, { lh: world(hero, .12, mix(.16, .1, over), mix(.1, .02, over)), rh: world(hero, mix(-.08, .08, over), mix(.24, .12, over), mix(.1, .1, over)) }).face(mixFace('focused', 'panicked', .6 * over), [.2, .4]);
      const plead = x => V(.84 + x, 1.55, .0); mid.at(.84, 0, mix(.34, .27, up), Math.PI + .1).pose({ ...STAND, head: [-.4, 0, 0] }, { lh: plead(-.25).lerp(under(.72), up), rh: plead(.25).lerp(under(1.0), up) });
      high.at(mix(.92, 1.0, up), TOP, -1.0, -.95 + 1.05 * up).pose({ ...STAND, hip: [0, .77, 0], chest: [.12 + .22 * up, 0, 0], head: [.1, 0, 0] }, { lh: rung(1.19).lerp(V(1.2, TOP + 1.0, -.66), up), rh: grab < 1 || u < 3.0 ? world(hero, .3 - .3 * lean / .46, 1.25 + .22 * lean / .46, -.25) : V(.8, TOP + 1.0, -.66) }).face(mixFace('focused', 'panicked', .75 * up), [-.1, -.5]);
      [[1.3, .5, Math.PI], [1.78, .58, Math.PI + .25], [2.12, .12, -1.5], [-1.45, 1.7, 2.5], [2.5, 1.5, Math.PI + .5]].forEach(([x, z, turn], i) => { if (i < 3) holding(front[i], x, z, turn, up, .04 * Math.sin(u * 5 + i * 2)); else { crowd_(front[i], x, z, turn, t); } });
      const go = ramp(u, 2.95, 4.2); if (go <= 0) perch(hero, t); else { bird.g.visible = go < 1; bird.g.position.set(1.1 - 2.9 * go, 2.85 + 1.9 * go, -.7); bird.g.rotation.set(-.3, -1.4, 0); bird.set(t, 1); }
      S.cam([mix(.15, .8, over), mix(2.2, 3.05, over), 6.0 + .6 * ease(u, 2.6, 4.6) - .25 * ease(u, 4.8, 6.7)], [mix(.15, .86, over), mix(2.45, 2.3, over), -.7], 44, -.02 * over); S.shake(decay(u, 4.3, .3) * .4, film);
    } else if (t < G) {                                              // the finger has found somebody
      const k = ramp(t, F, G), spin = ease(t, 18.95, 19.2); scene3(t, spin); appa.at(-.66, 0, .6, 1.0).pose({ ...STAND, lh: [.1, .84, -.24], rh: [-.1, .84, -.24], le: [1, 0, -.5], re: [-1, 0, -.5], chest: [.04 + .06 * ease(t, 16.6, 17), 0, 0], head: [-.02, .1, .05 * Math.sin(t * 2.2)] }).face(mixFace('deadpan', 'smug', .35), [.75, -.05]); S.cam([-.06, 1.5, 5.0 - .25 * k], [-.06, 1.4, .6], 40, .01); S.key.position.set(1.8, 4.4, 5); S.key.target.position.set(0, 1.2, .5);
    } else if (t < H) {                                              // home is that way
      const k = ramp(t, G, H), up = outBack(ramp(t, 19.4, 19.75)), go = Math.max(0, t - 22.05); scene3(t, 1, go); appa.at(-.66, 0, .6, .35); const pose = { ...STAND, ...ON_HIP, head: [0, .25, 0], chest: [0, 0, 0] }; pointing(appa, pose, V(mix(.2, .95, up), mix(-.95, .22, up), .12).normalize(), 'l').face(mixFace('angry', 'focused', .35), [.5, 0]); S.cam([.16, 1.5, 5.3 - .2 * k], [.1, 1.4, .5], 41, 0); S.key.position.set(1.8, 4.4, 5); S.key.target.position.set(0, 1.2, .5); S.shake(decay(t, 19.75, .25) * .4, t);
    } else {                                                         // a statue at home is useful
      const a = t - H, hang = ease(a, .5, 1.15), sigh = ease(a, 1.5, 1.9); home.lights(0); home.fan.set(t * 3, { blur: 0 }); home.clock.set(9, 10); hero.root.visible = amma.root.visible = true; hero.at(.42, 0, 2.6, -.1); pointing(hero, { ...FREEZE, head: [.1 * sigh, 0, .05] }, V(-1, .08, .06).normalize()).face(mixFace('deadpan', 'horrified', .3 + .2 * sigh), [-.4 + .4 * sigh, .1]); perch(hero, t); put(tub, [-.3, 0, 3.3]);
      hero.root.updateWorldMatrix(true, true); const sh = hero.chest.localToWorld(V(-.19, .39, 0)), on = d => sh.clone().addScaledVector(V(-1, .08, .06).normalize(), d); put(wet[0], on(.16).toArray(), [0, 0, -.08]); const end = on(.46), from = V(-.36, 1.15, 3.05); const w = wet[1]; w.visible = true; w.position.lerpVectors(from, end, hang).y += .16 * Math.sin(hang * Math.PI); w.rotation.set(0, 0, -.08 * hang);
      const let2 = ease(a, 1.3, 1.6); amma.at(-.68, 0, 2.95, 1.75 - .95 * let2).pose({ ...STAND, head: [0, 0, .04 * Math.sin(t * 3)], ...(let2 > .6 ? BOTH : {}) }, let2 > .6 ? {} : { lh: w.position.clone().add(V(.1, .03, .05)), rh: w.position.clone().add(V(-.11, .03, .05)) }).face('smug', [.2, 0]); S.cam([-.2, 1.45, 6.7 - .25 * ramp(t, H, H + 3)], [-.2, 1.25, 2.7], 40, 0);
    }
  };

  function scene3(t, spin, go = 0) {                                 // Bala set down in front of Appa; then a weathervane; then off he goes, still a statue
    base.visible = true; stone.visible = true; base.position.set(0, 0, 0); onlookers(t, 0); behind.forEach((w, i) => { w.g.position.set([-1.75, 1.62, -2.3, 2.3, 0, 0][i], 0, [.2, .22, -.3, -.3, 0, 0][i]); w.g.visible = i < 4; }); hero.root.visible = appa.root.visible = true;
    const turn = mix(-1.15, 1.25, spin), a = go * 1.5 * TAU, pose = { ...FREEZE, head: [0, 0, 0] }; if (go) Object.assign(pose, { lf: [.1, .1 * Math.max(0, Math.sin(a)), .15 * Math.cos(a)], rf: [-.1, .1 * Math.max(0, -Math.sin(a)), -.15 * Math.cos(a)] }); hero.at(.46 + .55 * go, 0, .62, turn);
    pointing(hero, pose, V(Math.sin(turn), mix(.4, .22, spin), Math.cos(turn) * .25).normalize()).face(spin < .5 ? mixFace('horrified', 'panicked', .4) : mixFace('deadpan', 'panicked', .35), [spin < .5 ? -.3 : .3, 0]);
  }
}
