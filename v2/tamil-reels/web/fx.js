// Effects for the big moments. Each is a function of the time since it began.
import * as THREE from 'three';
import { group, mesh, ring, glow, rng, TAU } from './kit.js';
import { clamp, outExpo } from './moves.js';
import { Bits } from './home.js';

export function buildFx() {
  const g = group(), white = o => new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: o, side: THREE.DoubleSide, depthWrite: false });
  const cone = mesh(new THREE.ConeGeometry(.75, 1.1, 40, 1, true), white(.5), [0, 0, 0], [-Math.PI / 2, 0, 0]), rings = [0, 1, 2].map(() => ring(.7, .035, white(.9))), boom = group(cone, ...rings); cone.castShadow = false; rings.forEach(r => { r.castShadow = false; });
  const r = rng(21), bits = [...Array(46)].map(() => ({ a: r() * TAU, up: r(), v: .6 + r(), s: .5 + r(), l: .4 + r() * .6 }));
  const flint = new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffe27a).multiplyScalar(2) });
  const sparks = new Bits(46, new THREE.BoxGeometry(.012, .012, .14), flint, (i, o, at, age, size) => { const q = bits[i], k = clamp(1 - age / (.45 * q.l + .1)), d = 1.9 * q.v * outExpo(age * 2.2) * size; o.position.set(at[0] + Math.cos(q.a) * d, at[1] + (q.up * 1.5 - .5) * d - 2.2 * age * age, at[2] + Math.sin(q.a) * d); o.lookAt(at[0], at[1] + .3, at[2]); o.scale.setScalar(age < 0 ? 0 : k * size * 1.6); });
  const dust = new Bits(22, new THREE.SphereGeometry(.12, 12, 10), new THREE.MeshStandardMaterial({ color: 0xd9d3c4, transparent: true, opacity: .45, depthWrite: false }), (i, o, at, age, size) => { const q = bits[i], k = clamp(age / (.5 + q.l * .5)); o.position.set(at[0] + Math.cos(q.a) * q.v * k * .8 * size, at[1] + .08 + q.up * k * .45 * size, at[2] + Math.sin(q.a) * q.v * k * .8 * size); o.scale.setScalar(age < 0 ? 0 : Math.sin(k * Math.PI) * q.s * size); });
  const drops = new Bits(9, new THREE.SphereGeometry(.028, 12, 10), new THREE.MeshStandardMaterial({ color: 0x7fd4ff, roughness: .1, emissive: 0x2a8ad0, emissiveIntensity: .4 }), (i, o, at, t, k, turn) => { const q = bits[i], a = (t * 1.1 + q.up) % 1, x = (i % 2 ? 1 : -1) * (.3 + q.s * .06 + a * .2), z = (q.v - 1.1) * .2; o.position.set(at[0] + x * Math.cos(turn) + z * Math.sin(turn), at[1] + .2 + a * .5 - a * a * 1.15, at[2] - x * Math.sin(turn) + z * Math.cos(turn)); o.scale.set(k * q.s * .72, k * q.s * 1.15, k * q.s * .72); });
  const wind = [0, 1, 2, 3, 4].map(() => { const m = ring(1, .014, white(.4), [0, 0, 0], [Math.PI / 2, 0, 0], TAU * .7); m.castShadow = false; g.add(m); return m; }), radar = [0, 1, 2, 3].map(() => { const m = ring(1, .02, new THREE.MeshBasicMaterial({ color: new THREE.Color(0xff2a1a).multiplyScalar(2), transparent: true, depthWrite: false })); m.castShadow = false; g.add(m); return m; });
  g.add(boom, sparks.g, dust.g, drops.g); const none = [0, -9, 0];
  return { g,
    reset() { boom.visible = false; sparks.set(none, -1, 0); dust.set(none, -1, 0); drops.set(none, 0, 0, 0); wind.forEach(m => { m.visible = false; }); radar.forEach(m => { m.visible = false; }); },
    boom(at, turn, age) { boom.visible = age >= 0 && age < .7; if (!boom.visible) return; boom.position.set(...at); boom.rotation.y = turn; const k = outExpo(age * 1.8), fade = 1 - age / .7; cone.scale.setScalar(.3 + k * 1.5); cone.position.z = -.4; cone.material.opacity = .4 * fade; rings.forEach((m, i) => { m.scale.setScalar(.3 + k * (1.1 + i * .55)); m.position.z = -.3 * i; m.material.opacity = .95 * fade; }); },
    sparks: (at, age, size = 1, tint = 0xffe27a) => { flint.color.set(tint).multiplyScalar(2); sparks.set(at, age, size); }, dust: (at, age, size = 1) => dust.set(at, age, size), sweat: (at, t, k = 1, turn = 0) => drops.set(at, t, k, turn),
    vortex([x, y, z], t, k, h = 2.4) { wind.forEach((m, i) => { const a = (t * .9 + i / 5) % 1; m.visible = k > .02; m.position.set(x, y - a * h, z); m.scale.setScalar(.5 + a * .9); m.rotation.z = t * 9 + i * 2; m.material.opacity = k * .2 * Math.sin(a * Math.PI); }); },
    radar([x, y, z], turn, age, k) { radar.forEach((m, i) => { const a = (age * .9 + i / 4) % 1; m.visible = k > .02; m.position.set(x + Math.sin(turn) * a * 1.8, y + a * .25, z + Math.cos(turn) * a * 1.8); m.rotation.y = turn; m.scale.setScalar(.12 + a * .85); m.material.opacity = k * (1 - a); }); },
  };
}
