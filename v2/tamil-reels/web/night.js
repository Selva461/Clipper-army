// New Year's night: a barred window in the hall with fireworks behind it, and the light they throw into a dark room.
import * as THREE from 'three';
import { group, slab, rod, tone, rng, TAU } from './kit.js';
import { clamp, outExpo } from './moves.js';

const COLORS = ['#ff4d6d', '#ffd23f', '#3ddcff', '#7dff6a', '#ff8a2b', '#c77dff'];

export function fireworks(bursts) {                                // `bursts`: the seconds at which one goes off
  const c = Object.assign(document.createElement('canvas'), { width: 512, height: 480 }), g = c.getContext('2d'), map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace;
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.4), new THREE.MeshBasicMaterial({ map, toneMapped: false })), wood = tone(0x7a4526, .5), win = group(pane); pane.position.z = .02;
  for (const x of [-.78, .78]) win.add(slab(.08, 1.56, .09, wood, [x, 0, .04], undefined, .01)); for (const y of [-.74, .74]) win.add(slab(1.64, .08, .09, wood, [0, y, .04], undefined, .01)); for (let i = -3; i <= 3; i++) win.add(rod(.012, 1.4, tone(0x20242c, .4, .6), [i * .19, 0, .05], undefined, 10));
  const color = new THREE.Color();
  return { win,
    draw(t) {
      g.fillStyle = '#0b1636'; g.fillRect(0, 0, 512, 480); const r = rng(5); g.fillStyle = '#cfd8ff'; for (let i = 0; i < 40; i++) g.fillRect(r() * 512, r() * 300, 2, 2);
      g.fillStyle = '#050a1c'; for (let i = 0; i < 8; i++) { const h = 50 + r() * 110; g.fillRect(i * 66, 480 - h, 60, h); g.fillStyle = '#e8b64a'; for (let k = 0; k < 3; k++) g.fillRect(i * 66 + 10 + r() * 36, 480 - h + 14 + r() * (h - 30), 7, 9); g.fillStyle = '#050a1c'; }
      bursts.forEach((b, i) => { for (let n = 0; n < 2; n++) { const q = rng(i * 7 + n + 1), a = t - b - n * .28, life = 1.6; if (a < 0 || a > life) continue; const x = 90 + q() * 330, y = 70 + q() * 150, k = outExpo(a * .75), fade = 1 - a / life; g.strokeStyle = COLORS[(i + n * 2) % 6]; g.lineCap = 'round'; g.lineWidth = 6 * fade + 1; g.globalAlpha = clamp(fade * 1.6); g.beginPath(); for (let s = 0; s < 22; s++) { const w = s / 22 * TAU, d = (90 + (s % 3) * 24) * k, e = d * (.55 + .4 * (1 - fade)); g.moveTo(x + Math.cos(w) * e, y + Math.sin(w) * e + 40 * a * a); g.lineTo(x + Math.cos(w) * d, y + Math.sin(w) * d + 46 * a * a); } g.stroke(); g.globalAlpha = 1; } });
      map.needsUpdate = true;
    },
    // How bright the room is right now, and in which colour.
    light(t) { let k = 0; bursts.forEach((b, i) => { const a = t - b, v = a < 0 ? 0 : Math.max(0, 1 - a / 1.7); if (v > k) { k = v; color.set(COLORS[i % 6]).lerp(new THREE.Color('#ffffff'), .35); } }); return { k, color }; },
  };
}
