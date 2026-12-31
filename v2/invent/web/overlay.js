// Everything written on the picture: opening title, year, name tags, big numbers and the word-by-word captions.
import { V, clamp, smooth, back } from './kit.js';

const INK = '#10151d', SUN = '#ffc629', PAPER = '#fff8e8';
export function groups(scenes) {           // spoken words in short groups, timed by their length inside each line
  const out = [];
  for (const s of scenes) for (const l of s.lines) {
    const ws = l.text.split(/\s+/), size = ws.map(w => [...w].length + 2 + (/[.,!?:]$/.test(w) ? 3 : 0)), all = size.reduce((a, b) => a + b, 0); let t = l.t0, g = null;
    ws.forEach((w, i) => { const d = (l.t1 - l.t0) * size[i] / all, len = g ? g.w.reduce((a, x) => a + [...x.s].length + 1, 0) + [...w].length : 0; if (!g || g.w.length >= 3 || len > 20 || /[.,!?:]$/.test(g.w.at(-1).s)) out.push(g = { w: [], t0: t }); g.w.push({ s: w, t0: t, t1: t += d }); g.t1 = t; });
  }
  out.forEach((g, i) => { const next = out[i + 1]; g.end = next && next.t0 - g.t1 < .6 ? next.t0 : g.t1 + .25; });
  return out;
}

export class Overlay {
  constructor(w, h, scenes) { this.c = Object.assign(document.createElement('canvas'), { width: w, height: h }); this.x = this.c.getContext('2d', { alpha: false }); this.w = w; this.h = h; this.said = groups(scenes); this.v = V(); }
  begin(gl) { const x = this.x; x.globalAlpha = 1; x.drawImage(gl, 0, 0); const g = x.createRadialGradient(this.w / 2, this.h * .46, this.h * .3, this.w / 2, this.h * .46, this.h * .72); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.5)'); x.fillStyle = g; x.fillRect(0, 0, this.w, this.h); }
  font(px, weight = 800) { this.x.font = `${weight} ${px}px Anek`; }
  put(s, x, y, px, { fill = PAPER, a = 1, align = 'center', edge = .16, weight = 800 } = {}) { const c = this.x; c.save(); c.globalAlpha = a; this.font(px, weight); c.textAlign = align; c.textBaseline = 'alphabetic'; c.lineJoin = 'round'; if (edge) { c.lineWidth = px * edge; c.strokeStyle = INK; c.strokeText(s, x, y); } c.fillStyle = fill; c.fillText(s, x, y); c.restore(); }
  wrap(s, px, max) { this.font(px); const out = ['']; for (const w of s.split(' ')) { const t = out.at(-1) ? out.at(-1) + ' ' + w : w; if (this.x.measureText(t).width > max && out.at(-1)) out.push(w); else out[out.length - 1] = t; } return out; }
  title(s, t, until) {
    const a = smooth((until - t) / .25); if (a <= 0) return; const px = 104, lines = this.wrap(s, px, this.w - 200), c = this.x;
    lines.forEach((l, i) => { const k = back((t + .28 - i * .07) / .3); this.font(px); const w = c.measureText(l).width + 64, y = 300 + i * 148; c.save(); c.globalAlpha = a; c.translate(this.w / 2, y); c.rotate(-.018); c.scale(k, k); c.fillStyle = i % 2 ? PAPER : SUN; c.beginPath(); c.roundRect(-w / 2, -66, w, 138, 18); c.fill(); c.restore(); if (k > .5) { c.save(); c.translate(this.w / 2, y); c.rotate(-.018); c.scale(k, k); this.put(l, 0, 34, px, { fill: INK, a, edge: 0 }); c.restore(); } });
  }
  year(s, t, dur) { const a = smooth(t / .2) * smooth((dur - t) / .25); if (a <= 0) return; const c = this.x, k = back(t / .35); c.save(); c.translate(this.w / 2, 330); c.scale(k, k); const px = s.length > 5 ? 104 : 150; this.font(px); const w = c.measureText(s).width + 80; c.globalAlpha = a; c.fillStyle = 'rgba(16,21,29,.86)'; c.beginPath(); c.roundRect(-w / 2, -108, w, 176, 22); c.fill(); c.fillStyle = SUN; c.fillRect(-w / 2 + 34, 44, w - 68, 8); this.put(s, 0, 24, px, { fill: SUN, a, edge: 0 }); c.restore(); }
  spot(world, camera) { const v = this.v.copy(world).project(camera); return v.z > 1 ? null : [(v.x * .5 + .5) * this.w, (-v.y * .5 + .5) * this.h]; }
  tag(world, camera, s, a, { dx = 0, dy = -150, color = SUN, px = 50 } = {}) {
    const p = this.spot(world, camera); if (!p || a <= .01) return; const c = this.x; this.font(px); const w = c.measureText(s).width + 48, h = px * 1.5, x = clamp(p[0] + dx, w / 2 + 40, this.w - w / 2 - 40), y = clamp(p[1] + dy, 230, 990);
    c.save(); c.globalAlpha = a; c.strokeStyle = PAPER; c.lineWidth = 5; c.beginPath(); c.moveTo(x, y); c.lineTo(...p); c.stroke(); c.fillStyle = color; c.beginPath(); c.arc(...p, 11, 0, 7); c.fill(); c.fillStyle = 'rgba(16,21,29,.92)'; c.beginPath(); c.roundRect(x - w / 2, y - h / 2, w, h, 16); c.fill(); c.fillStyle = color; c.beginPath(); c.roundRect(x - w / 2, y - h / 2, 12, h, [16, 0, 0, 16]); c.fill(); c.restore(); this.put(s, x + 4, y + px * .3, px, { a, edge: 0 });
  }
  big(s, y, px, a, fill = PAPER) { if (a > .01) this.put(s, this.w / 2, y, px, { a: clamp(a), fill }); }
  captions(t) {
    const g = this.said.find(q => t >= q.t0 - .02 && t < q.end); if (!g) return; const c = this.x, max = this.w - 300; let px = 88; const full = g.w.map(w => w.s).join(' '); this.font(px); let rows = [g.w];
    if (c.measureText(full).width > max && g.w.length > 1) { let best = 1, gap = 1e9; for (let i = 1; i < g.w.length; i++) { const L = q => c.measureText(q.map(w => w.s).join(' ')).width, d = Math.abs(L(g.w.slice(0, i)) - L(g.w.slice(i))); if (d < gap) { gap = d; best = i; } } rows = [g.w.slice(0, best), g.w.slice(best)]; }
    const widest = Math.max(...rows.map(r => c.measureText(r.map(w => w.s).join(' ')).width)); if (widest > max) px *= max / widest;
    rows.forEach((r, i) => { this.font(px); const space = c.measureText(' ').width, w = r.map(q => c.measureText(q.s).width), all = w.reduce((a, b) => a + b, 0) + space * (r.length - 1); let x = (this.w - all) / 2; r.forEach((q, j) => { const on = t >= q.t0 - .02 && t < q.t1 + .02; this.put(q.s, x, 1180 + i * 116 - (rows.length - 1) * 50, px, { align: 'left', fill: on ? SUN : PAPER, edge: .2 }); x += w[j] + space; }); });
  }
}
