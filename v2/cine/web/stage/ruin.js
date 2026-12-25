// Plays back something heavy that broke, worked out beforehand by physics/*.mjs: nothing is calculated here, so every picture stays a pure function of time.
import * as THREE from 'three';

export class Ruin {
  constructor({ START, FPS, PIECES, HITS, DATA }) {
    const raw = Uint8Array.from(atob(DATA), c => c.charCodeAt(0)); this.data = new Int16Array(raw.buffer); this.start = START; this.fps = FPS; this.pieces = PIECES; this.hits = HITS; this.frames = this.data.length / PIECES.length / 7;
    this.q = new THREE.Quaternion(); this.r = new THREE.Quaternion(); this.yaw = new THREE.Quaternion(); this.at = new THREE.Vector3(); this.size = new THREE.Vector3(); this.up = new THREE.Vector3(0, 1, 0);
  }
  // u: seconds since it gave way. where(x0): { x, z, turn } of the spot that is x0 metres along it. kits: which kit draws which kind of piece
  play(u, where, height, kits) {
    const f = Math.min(this.frames - 1.001, Math.max(0, (u - this.start) * this.fps)), a = Math.floor(f), k = f - a, n = this.pieces.length, D = this.data, get = (fr, i, j) => D[(fr * n + i) * 7 + j];
    for (let i = 0; i < n; i++) {
      const mid = j => (get(a, i, j) * (1 - k) + get(a + 1, i, j) * k) * 16 / 32767, x0 = get(0, i, 0) * 16 / 32767, s = where(x0), dx = mid(0) - x0, dz = mid(2), c = Math.cos(s.turn), sn = Math.sin(s.turn), x = s.x + dx * c + dz * sn, z = s.z - dx * sn + dz * c;
      this.q.set(get(a, i, 3), get(a, i, 4), get(a, i, 5), get(a, i, 6)).normalize(); this.r.set(get(a + 1, i, 3), get(a + 1, i, 4), get(a + 1, i, 5), get(a + 1, i, 6)).normalize(); this.q.slerp(this.r, k).premultiply(this.yaw.setFromAxisAngle(this.up, s.turn));
      const [kind, long] = this.pieces[i]; kits[kind].put(this.at.set(x, height(x, z) + mid(1), z), this.q, this.size.set(1, long, 1));
    }
  }
}
