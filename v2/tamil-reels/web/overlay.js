// Everything flat: the glow, speed lines, flashes, vignette and the captions, kept clear of the app's buttons.
import { rng, TAU } from './kit.js';
import { clamp, mix } from './moves.js';

const ANCHOR = { top_hook: 310, lower_mid: 1320, center_impact: 1120 };                 // middle of the text; the faces are at 600 to 1000
const STYLE = { normal: ['#ffffff', 74], wtf_yellow: ['#ffe500', 80], boss_red: ['#ff3b30', 86] };
const WIDTH = 680;                                                                       // 200 to 880, left of the like and share buttons

export class Overlay {
  constructor(w, h, captions) { this.w = w; this.h = h; this.captions = captions; this.c = Object.assign(document.createElement('canvas'), { width: w, height: h }); this.g = this.c.getContext('2d'); this.small = Object.assign(document.createElement('canvas'), { width: w / 6, height: h / 6 }); this.reset(); }
  reset() { this.after = []; this.glow = .5; this.dark = .35; }
  keep() { return [this.after, this.glow, this.dark]; }
  restore([after, glow, dark]) { this.after = after; this.glow = glow; this.dark = dark; }
  flash(color, k) { if (k > .01) this.after.push(g => { g.globalAlpha = clamp(k); g.fillStyle = color; g.fillRect(0, 0, this.w, this.h); g.globalAlpha = 1; }); }
  // White streaks that rush out from a vanishing point.
  speed(t, k = 1, [cx, cy] = [540, 860], color = '255,255,255') {
    if (k < .02) return;
    this.after.push(g => { const r = rng(Math.floor(t * 15) * 97 + 5); for (let i = 0; i < 26; i++) { const a = r() * TAU, d0 = 520 + r() * 260, d1 = d0 + 260 + r() * 900, wide = (6 + r() * 16) * k, c = Math.cos(a), s = Math.sin(a) * 1.35; g.fillStyle = `rgba(${color},${(.25 + r() * .5) * k})`; g.beginPath(); g.moveTo(cx + c * d0, cy + s * d0); g.lineTo(cx + c * d1 - s * wide, cy + s * d1 + c * wide); g.lineTo(cx + c * d1 + s * wide, cy + s * d1 - c * wide); g.fill(); } });
  }
  streaks(t, k = 1) { this.after.push(g => { const r = rng(Math.floor(t * 30) * 31 + 2); for (let i = 0; i < 16; i++) { const y = 260 + r() * 1150, x = r() * 1300 - 200, L = 260 + r() * 700; g.fillStyle = `rgba(255,255,255,${(.18 + r() * .4) * k})`; g.beginPath(); g.moveTo(x, y); g.lineTo(x + L, y - 3 - r() * 4); g.lineTo(x + L, y + 3 + r() * 4); g.fill(); } }); }
  // A target that closes in on a point: Appa's electricity bill radar.
  target([x, y], size, t, k = 1) { this.after.push(g => { g.save(); g.translate(x, y); g.strokeStyle = `rgba(255,50,40,${k})`; g.lineWidth = 7; g.rotate(t * 1.3); for (let i = 0; i < 4; i++) { g.rotate(TAU / 4); g.beginPath(); g.arc(0, 0, size, .2, TAU / 4 - .2); g.stroke(); g.beginPath(); g.moveTo(size * .8, 0); g.lineTo(size * 1.25, 0); g.stroke(); } g.restore(); }); }
  sticker(text, [x, y], size, color, turn = 0) { if (size < 2) return; this.after.push(g => { g.save(); g.translate(x, y); g.rotate(turn); this.letters(g, text, 0, 0, size, color); g.restore(); }); }
  tick([x, y], k, color = '#28e06a') { if (k < .02) return; this.after.push(g => { g.save(); g.translate(x, y); g.scale(k, k); g.fillStyle = '#0b2415'; g.strokeStyle = color; g.lineWidth = 14; g.beginPath(); g.roundRect(-95, -95, 190, 190, 44); g.fill(); g.stroke(); g.lineWidth = 26; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(-46, 4); g.lineTo(-12, 40); g.lineTo(50, -36); g.stroke(); g.restore(); }); }
  letters(g, text, x, y, size, color) { g.font = `800 ${size}px Anek`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = 14; g.shadowOffsetY = 6; g.strokeStyle = '#000'; g.lineWidth = size * .2; g.strokeText(text, x, y); g.shadowColor = 'transparent'; g.fillStyle = color; g.fillText(text, x, y); }
  wrap(text, size) { const g = this.g, out = []; g.font = `800 ${size}px Anek`; let line = ''; for (const word of text.split(' ')) { const next = line ? `${line} ${word}` : word; if (line && g.measureText(next).width > WIDTH) { out.push(line); line = word; } else line = next; } return [...out, line]; }
  caption(t) {
    const c = this.captions.find(q => t >= q.start - 1e-6 && t < q.end); if (!c) return;
    const g = this.g, [color, size] = STYLE[c.style], a = (t - c.start) / .12, k = c.start === 0 ? 1 : a < .6 ? mix(.85, 1.06, a / .6) : a < 1 ? mix(1.06, 1, (a - .6) / .4) : 1, lines = this.wrap(c.text, size);
    g.save(); g.translate(540, ANCHOR[c.anchor] + (c.drop ?? 0)); g.scale(k, k); lines.forEach((l, i) => this.letters(g, l, 0, (i - (lines.length - 1) / 2) * size * 1.04, size, color)); g.restore();
  }
  paint(picture, t) {
    const g = this.g, { w, h } = this, s = this.small.getContext('2d'); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.drawImage(picture, 0, 0, w, h);
    if (this.glow) { s.clearRect(0, 0, w / 6, h / 6); s.filter = 'brightness(.72) contrast(4) blur(7px)'; s.drawImage(this.c, 0, 0, w / 6, h / 6); s.filter = 'none'; g.globalCompositeOperation = 'lighter'; g.globalAlpha = this.glow; g.drawImage(this.small, 0, 0, w, h); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; }
    if (this.dark) { const v = g.createRadialGradient(w / 2, h * .46, h * .3, w / 2, h * .46, h * .68); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, `rgba(0,0,0,${this.dark})`); g.fillStyle = v; g.fillRect(0, 0, w, h); }
    this.after.forEach(f => f(g)); this.caption(t);
  }
}
