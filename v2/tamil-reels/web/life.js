// What a body does by itself: hair, hands, strings and cloth that arrive late, a head that lags, stretch at speed.
// Springs need a past, so for every picture the last third of a second is played again without being drawn (see main.js).
import * as THREE from 'three';
import { clamp } from './moves.js';

class Spring {                         // a weight on a spring that hangs from a moving point; `lag` is how far it trails, in metres
  constructor(hz, damp) { this.w = hz * Math.PI * 2; this.d = damp; this.x = new THREE.Vector3(); this.v = new THREE.Vector3(); this.lag = new THREE.Vector3(); }
  start(p) { this.x.copy(p); this.v.set(0, 0, 0); this.lag.set(0, 0, 0); }
  step(p, dt) {
    for (let left = dt; left > 1e-6; left -= 1 / 240) { const h = Math.min(left, 1 / 240); this.v.addScaledVector(this.lag.subVectors(p, this.x), this.w * this.w * h).multiplyScalar(Math.exp(-2 * this.d * this.w * h)); this.x.addScaledVector(this.v, h); }
    this.lag.subVectors(this.x, p);
  }
}

const inside = (v, node) => { const m = new THREE.Quaternion(); node.getWorldQuaternion(m); return v.clone().applyQuaternion(m.invert()); };
const soft = (v, most) => most * Math.tanh(v / most);

export class Life {
  constructor(who) {
    this.who = who; this.at = null; this.parts = {
      head: [who.head.g, new Spring(5, .45)], hair: [who.head.g, new Spring(4.2, .2)], hips: [who.hips, new Spring(2.6, .22)], l: [who.arms.l.end, new Spring(6, .4)], r: [who.arms.r.end, new Spring(6, .4)],
    };
  }
  forget() { this.at = null; this.rise = 0; }
  // Call after the pose for time `t` is set; `film` is the same moment without the frozen hits. Bodies that were hidden start afresh.
  watch(t, film) {
    const { who, parts } = this; if (!who.root.visible) return this.forget(); who.root.updateWorldMatrix(true, true); const p = new THREE.Vector3(), dt = this.at === null ? 0 : t - this.at;
    for (const [node, spring] of Object.values(parts)) { p.setFromMatrixPosition(node.matrixWorld); if (this.at === null || p.distanceTo(spring.x) > 1.5) spring.start(p); else spring.step(p, dt); }
    const y = who.root.position.y + who.hips.position.y; const now = dt > 0 && film > this.film ? (y - this.y) / (film - this.film) : 0; this.rise += (now - this.rise) * Math.min(1, dt * 45); this.y = y; this.at = t; this.film = film;
  }
  // Add what the springs say to the pose, just before the picture is taken.
  apply() {
    const { who, parts } = this; if (!who.root.visible || this.at === null) return;
    const head = inside(parts.head[1].lag, who.chest), hair = inside(parts.hair[1].lag, who.head.g), hips = inside(parts.hips[1].lag, who.body);
    who.neck.rotation.x += soft(head.z * 1.6, .3); who.neck.rotation.z -= soft(head.x * 1.6, .3); who.head.sway(soft(hair.z * 5, .75), soft(-hair.x * 5, .75), soft(hair.y * 3, .35));
    for (const side of ['l', 'r']) { const end = who.arms[side].end, lag = inside(parts[side][1].lag, who.body), k = Math.min(1, .75 / (lag.length() * 5 + 1e-6)), dir = new THREE.Vector3(0, -1, 0).applyQuaternion(end.quaternion); end.quaternion.premultiply(new THREE.Quaternion().setFromUnitVectors(dir, dir.clone().addScaledVector(lag, 5 * k).normalize())); }
    who.cloth.rotation.x += soft(-hips.z, .13); who.cloth.rotation.z += soft(hips.x, .13); who.flap.rotation.x += soft(-hips.z * 3, .8);
    const s = 1 + clamp(Math.abs(this.rise) * .035, 0, .14); who.body.scale.y *= s; who.body.scale.x /= Math.sqrt(s); who.body.scale.z /= Math.sqrt(s);
    who.belly?.scale.multiplyScalar(1 + soft(hips.y * .9, .08));
  }
}

// Blinks: about every two and a half seconds, never in step between two people. 1 is shut.
export const blink = (t, seed) => { const n = Math.floor(t / 2.4 + seed), at = (n - seed) * 2.4 + 1.1 + .9 * Math.sin(n * 12.9 + seed * 7), u = t - at; return u < 0 || u > .2 ? 0 : u < .07 ? u / .07 : 1 - (u - .07) / .13; };
// Eyes are never quite still: small jumps, a few a second.
export const dart = (t, seed) => { const n = Math.floor(t * 2.7 + seed), h = k => Math.sin(n * 78.2 + k * 41.7 + seed * 9.1); return [h(1) * .07, h(2) * .05]; };
