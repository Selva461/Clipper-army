// Titles, labels and captions drawn over the finished frame. One type system: Cinzel for names, EB Garamond for sentences.
import { clamp, smooth } from './world.js';
import * as THREE from 'three';

const GOLD = '#e9c878', IVORY = '#f7f0dd';
const said = s => s.includes('"') ? s.replace(/"([^"]*)"/g, '\u201c$1\u201d') : '\u201c' + s + '\u201d';     // two people talking keep their own quote marks
export class Overlay {
  constructor(w, h) { this.c = Object.assign(document.createElement('canvas'), { width: w, height: h }); this.x = this.c.getContext('2d', { alpha: false }); this.w = w; this.h = h; this.tall = h > w; this.u = Math.min(w, h * 1.1) / 1080; this.v = new THREE.Vector3(); }
  frame(gl) { this.x.globalAlpha = 1; this.x.drawImage(gl, 0, 0); this.boxes = []; }
  font(kind, px) { return { name: `700 ${px}px Cinzel`, black: `900 ${px}px Cinzel`, text: `600 ${px}px Garamond`, italic: `italic 600 ${px}px Garamond` }[kind]; }
  text(s, x, y, kind, px, { color = IVORY, a = 1, align = 'center', track = 0, shadow = .75 } = {}) {
    if (a <= .003) return 0;
    const c = this.x; c.save(); c.globalAlpha = a; c.font = this.font(kind, px); c.textAlign = align; c.textBaseline = 'middle'; c.letterSpacing = track + 'px';
    c.shadowColor = `rgba(0,0,0,${shadow})`; c.shadowBlur = px * .32; c.shadowOffsetY = px * .05; c.fillStyle = color; c.fillText(s, x + (align === 'center' ? track / 2 : 0), y); c.shadowBlur = px * .08; c.fillText(s, x + (align === 'center' ? track / 2 : 0), y);
    const w = c.measureText(s).width; c.restore(); return w;
  }
  measure(s, kind, px, track = 0) { const c = this.x; c.font = this.font(kind, px); c.letterSpacing = track + 'px'; const w = c.measureText(s).width; c.letterSpacing = '0px'; return w; }
  wrap(s, kind, px, max) { const out = []; let cur = ''; for (const w of s.split(/\s+/)) { const t = cur ? cur + ' ' + w : w; if (this.measure(t, kind, px) > max && cur) { out.push(cur); cur = w; } else cur = t; } out.push(cur); return out; }
  shade(y0, y1, a) { const g = this.x.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, 'rgba(6,5,8,0)'); g.addColorStop(1, `rgba(6,5,8,${a})`); this.x.fillStyle = g; this.x.fillRect(0, Math.min(y0, y1), this.w, Math.abs(y1 - y0)); }
  // a name plate tied to a point in the world by a thin line; plates never overlap: later ones step up or hide
  plate(world, cam, name, color, a, { sub = '', size = 1, lift = 46 } = {}) {
    if (a <= .01) return; const v = this.v.set(...world).project(cam); if (v.z > 1 || Math.abs(v.x) > 1.04 || Math.abs(v.y) > 1.04) return;
    const px = (this.tall ? 30 : 27) * this.u * size, c = this.x, X = (v.x * .5 + .5) * this.w, Y = (-v.y * .5 + .5) * this.h;
    const tw = this.measure(name.toUpperCase(), 'name', px, px * .06), w = tw + px * 1.5, h = px * (sub ? 2.5 : 1.62); let x = clamp(X - w / 2, 14, this.w - w - 14), y = Y - lift * this.u - h;
    for (let k = 0; k < 6; k++) { const hit = this.boxes.find(b => x < b[0] + b[2] + 6 && x + w + 6 > b[0] && y < b[1] + b[3] + 5 && y + h + 5 > b[1]); if (!hit) break; y = hit[1] - h - 7; }
    if (y < 12 || y + h > this.h * (this.tall ? .56 : .84)) return; this.boxes.push([x, y, w, h]);
    c.save(); c.globalAlpha = a; c.strokeStyle = 'rgba(247,240,221,.85)'; c.lineWidth = 2 * this.u; c.beginPath(); c.moveTo(X, y + h); c.lineTo(X, Y); c.stroke(); c.fillStyle = IVORY; c.beginPath(); c.arc(X, Y, 4 * this.u, 0, 7); c.fill();
    c.shadowColor = 'rgba(0,0,0,.55)'; c.shadowBlur = 16 * this.u; c.fillStyle = 'rgba(16,13,12,.86)'; c.fillRect(x, y, w, h); c.shadowBlur = 0; c.fillStyle = color; c.fillRect(x, y, 6 * this.u, h); c.restore();
    this.text(name.toUpperCase(), x + w / 2 + 3 * this.u, y + (sub ? px * .85 : h / 2 + px * .04), 'name', px, { a, track: px * .06, shadow: .3 }); if (sub) this.text(sub, x + w / 2 + 3 * this.u, y + px * 1.85, 'italic', px * .86, { a, color: GOLD, shadow: .3 });
  }
  // the one idea of the moment, in words anyone knows; a side's name always has that side's colour
  tint(w) { const k = w.replace(/[^A-Z0-9']/g, ''); return /^(ROME|ROME'S|ROMAN|ROMANS|SCIPIO|SCIPIO'S|MASINISSA|LAELIUS|RED)$/.test(k) ? '#ff5a4c' : /^(HANNIBAL|HANNIBAL'S|CARTHAGE|CARTHAGE'S|BLUE)$/.test(k) ? '#6fa4ff' : /^(DARIUS|PERSIA|PERSIANS?|GREEN)$/.test(k) ? '#58d68a' : /^(ALEXANDER|ALEXANDER'S|PURPLE)$/.test(k) ? '#cf86ff' : /\d/.test(k) ? '#ffcf5a' : '#fffaf0'; }
  // lines of about equal length, never one word alone on the last line
  even(L, s, style, px, max) { if (L.length > 1) for (let m = max * .95; m > max * .4; m *= .95) { const next = this.wrap(s, style, px, m); if (next.length > L.length || next.some(l => this.measure(l, style, px) > m)) break; L = next; } return L; }
  headline(s, a) {
    if (a <= .01) return; const c = this.x, max = this.w * (this.tall ? .9 : .8); let px = (this.tall ? 84 : 68) * this.u * (this.tall ? this.w / 1080 / this.u : 1), L; do { L = this.wrap(s, 'black', px, max); px *= .95; } while (L.length > (this.tall ? 3 : 1) || L.some(l => this.measure(l, 'black', px / .95) > max)); px /= .95;
    L = this.even(L, s, 'black', px, max);
    const y0 = this.h * (this.tall ? .195 : .895), lh = px * 1.12, pop = .94 + .06 * smooth(a); if (this.tall) { const g = c.createLinearGradient(0, 0, 0, this.h * .34); g.addColorStop(0, `rgba(6,5,8,${.34 * a})`); g.addColorStop(1, 'rgba(6,5,8,0)'); c.fillStyle = g; c.fillRect(0, 0, this.w, this.h * .34); } else this.shade(this.h * .72, this.h, .74 * a);
    L.forEach((line, i) => { const y = y0 + (i - (L.length - 1) / 2) * lh, f = px * pop, sp = this.measure('a b', 'black', f) - this.measure('ab', 'black', f), ws = line.split(' '); let x = this.w / 2 - (ws.reduce((m, w) => m + this.measure(w, 'black', f), 0) + sp * (ws.length - 1)) / 2;
      for (const w of ws) { c.save(); c.globalAlpha = a; c.font = this.font('black', f); c.textAlign = 'left'; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.lineWidth = f * .15; c.strokeStyle = 'rgba(8,6,8,.92)'; c.shadowColor = 'rgba(0,0,0,.6)'; c.shadowBlur = f * .25; c.strokeText(w, x, y); c.shadowBlur = 0; c.fillStyle = this.tint(w); c.fillText(w, x, y); c.restore(); x += this.measure(w, 'black', f) + sp; } });
  }
  // "this one, here": a bouncing arrow with a name in a solid team-coloured tag
  pointer(at, cam, name, color, a, t, up, star = false, size = 1) { // a main character's tag has a gold edge and gold letters
    if (a <= .01) return; const v = this.v.set(at[0], at[1] + up, at[2]).project(cam); if (v.z > 1 || Math.abs(v.x) > .96 || v.y > (star ? 2.6 : 1.2) || v.y < -.9) return;
    const lowest = this.tall ? .6 : .74; if (-v.y * .5 + .5 > lowest + .07) return;     // too low for a tag that would really point at it
    const c = this.x, k = (this.tall ? this.w / 1080 : this.u) * size, px = 40 * k, s = name.toUpperCase(), w = this.measure(s, 'name', px, px * .04) + px * 1.3, h = px * 1.65, X = (v.x * .5 + .5) * this.w, Y = clamp((-v.y * .5 + .5) * this.h, this.h * (this.tall ? (star ? .335 : .36) : star ? .125 : .17), this.h * lowest), x = clamp(X - w / 2, 20 * k, this.w - w - 20 * k), b = Math.abs(Math.sin(t * 3.4)) * 9 * k, y = Y - 34 * k - h - b;
    if (size < 1 && this.boxes.some(q => x < q[0] + q[2] && x + w > q[0] && y < q[1] + q[3] && y + h > q[1])) return;
    this.boxes.push([x, y, w, h + 40 * k]); c.save(); c.globalAlpha = a; c.shadowColor = 'rgba(0,0,0,.55)'; c.shadowBlur = 18 * k; c.fillStyle = color; c.beginPath(); c.roundRect(x, y, w, h, 12 * k); c.fill(); c.shadowBlur = 0; c.beginPath(); c.moveTo(X - 24 * k, y + h - 1); c.lineTo(X + 24 * k, y + h - 1); c.lineTo(X, y + h + 28 * k); c.fill(); c.lineWidth = (star ? 6 : 3) * k; c.strokeStyle = star ? '#ffcf5a' : 'rgba(255,250,240,.9)'; c.beginPath(); c.roundRect(x + 4 * k, y + 4 * k, w - 8 * k, h - 8 * k, 9 * k); c.stroke(); c.restore();
    this.text(s, x + w / 2, y + h / 2 + px * .05, 'name', px, { a, track: px * .04, shadow: .45, ...(star ? { color: '#ffe9a8' } : {}) });
  }
  // seen from above, two crossed swords mark where men are fighting; they shake, and sparks fly
  clash(at, cam, a, t) {
    const v = this.v.set(...at).project(cam); if (a <= .01 || v.z > 1 || Math.abs(v.x) > .95 || Math.abs(v.y) > .8) return;
    const c = this.x, k = (this.tall ? this.w / 1080 : this.u) * (1 + .07 * Math.sin(t * 9 + at[0])), X = (v.x * .5 + .5) * this.w, Y = (-v.y * .5 + .5) * this.h, beat = (t * 1.6 + Math.abs(at[0]) * .13) % 1, L = 40 * k;
    if (this.boxes.some(q => X + L > q[0] && X - L < q[0] + q[2] && Y + L > q[1] && Y - L < q[1] + q[3])) return; this.boxes.push([X - L, Y - L, 2 * L, 2 * L]);
    c.save(); c.translate(X, Y); c.globalAlpha = a; c.lineCap = 'round'; c.shadowColor = 'rgba(0,0,0,.6)'; c.shadowBlur = 10 * k;
    c.strokeStyle = `rgba(255,214,110,${1 - beat})`; c.lineWidth = 5 * k; for (let i = 0; i < 8; i++) { const w = i * .785 + .39, r = (16 + 34 * beat) * k; c.beginPath(); c.moveTo(Math.cos(w) * r, Math.sin(w) * r); c.lineTo(Math.cos(w) * (r + 13 * k), Math.sin(w) * (r + 13 * k)); c.stroke(); }
    for (const s of [1, -1]) { c.save(); c.rotate(s * (.72 + .12 * Math.pow(1 - beat, 3))); for (const [col, w] of [['#1a1412', 13], ['#f4f1e8', 7]]) { c.strokeStyle = col; c.lineWidth = w * k; c.beginPath(); c.moveTo(0, 24 * k); c.lineTo(0, -38 * k); c.stroke(); } for (const [col, w] of [['#1a1412', 13], ['#ffcf5a', 7]]) { c.strokeStyle = col; c.lineWidth = w * k; c.beginPath(); c.moveTo(-13 * k, 20 * k); c.lineTo(13 * k, 20 * k); c.moveTo(0, 22 * k); c.lineTo(0, 36 * k); c.stroke(); } c.restore(); }
    c.restore();
  }
  team(at, cam, name, color, a) { // whose army this is, written on the ground behind it
    const v = this.v.set(...at).project(cam); if (v.z > 1) return; const px = (this.tall ? 40 * this.w / 1080 : 44 * this.u), s = name.toUpperCase(), w = this.measure(s, 'black', px, px * .08), X = clamp((v.x * .5 + .5) * this.w, w / 2 + 20, this.w - w / 2 - 20), Y = clamp((-v.y * .5 + .5) * this.h, this.h * (this.tall ? .37 : .07), this.h * (this.tall ? .56 : .8));
    if (this.boxes.some(b => X + w / 2 > b[0] && X - w / 2 < b[0] + b[2] && Y + px * .6 > b[1] && Y - px * .6 < b[1] + b[3])) return; const c = this.x, W = w + px * .9, H = px * 1.5; c.save(); c.globalAlpha = a * .94; c.shadowColor = 'rgba(0,0,0,.5)'; c.shadowBlur = px * .4; c.fillStyle = color; c.beginPath(); c.roundRect(X - W / 2, Y - H / 2, W, H, px * .22); c.fill(); c.restore(); this.text(s, X, Y + px * .04, 'black', px, { a, track: px * .08, shadow: .35 }); this.boxes.push([X - w / 2, Y - px * .6, w, px * 1.2]);
  }
  card(name, line, color, a, quiet = 0) { // meet a person: name, and who they are in one line
    if (a <= .01) return; const c = this.x, k = this.tall ? this.w / 1080 : this.u, tall = this.tall, px = (tall ? 128 : 140) * k, x = tall ? this.w / 2 : 96 * k - 40 * k * (1 - a), y = this.h * (tall ? .19 : .42), al = tall ? 'center' : 'left', A = tall ? a * (1 - quiet) : a;
    const g = tall ? c.createLinearGradient(0, 0, 0, this.h * .36) : c.createLinearGradient(0, 0, this.w * .56, 0); g.addColorStop(0, `rgba(6,5,8,${.66 * a})`); g.addColorStop(1, 'rgba(6,5,8,0)'); c.fillStyle = g; tall ? c.fillRect(0, 0, this.w, this.h * .36) : c.fillRect(0, 0, this.w * .56, this.h);
    c.save(); c.globalAlpha = A; c.fillStyle = color; if (tall) c.fillRect(this.w / 2 - 130 * k, y + px * .56, 260 * k, 8 * k); else c.fillRect(x, y + px * .56, 210 * k * a, 9 * k); c.restore();
    this.text(name, x, y, 'black', Math.min(px, this.w * (tall ? .94 : .54) / (.8 * name.length)), { a: A, align: al, track: 4 * k }); this.wrap(line, 'text', 52 * k, this.w * (tall ? .84 : .40)).forEach((ln, i) => this.text(ln, x, y + px * .56 + (56 + i * 58) * k, 'text', 52 * k, { a: A, align: al }));
  }
  caption(s, a) { // lower-third explainer (landscape)
    if (a <= .01) return; const px = (this.tall ? 40 : 42) * this.u, y = this.h * (this.tall ? .30 : .905), lines = this.wrap(s, 'text', px, this.w * .82), k = smooth(a);
    if (!this.tall) this.shade(this.h * .74, this.h, .62 * k);
    lines.forEach((ln, i) => this.text(ln, this.w / 2, y + (i - (lines.length - 1) / 2) * px * 1.15 + (1 - k) * 14, 'text', px, { a: k }));
  }
  date(s, a) { const px = 34 * this.u, w = this.measure(s, 'name', px, 2), x = this.w - 70 * this.u - w, y = this.h * (this.tall ? .335 : .085), c = this.x; if (a <= .01) return; this.text(s, x, y, 'name', px, { color: GOLD, a, align: 'left', track: 2 }); c.save(); c.globalAlpha = a; c.fillStyle = GOLD; c.fillRect(x, y + px * .72, w * smooth(a), 2 * this.u); c.restore(); }
  title(big, small, a, y = .8) {
    if (a <= .01) return; const c = this.x, k = smooth(a); let px = (this.tall ? 116 : 128) * this.u; while (this.measure(big, 'black', px, px * .14) > this.w * .88) px *= .94;
    if (y > .6) this.shade(this.h * (y - .28), this.h, .72 * k); this.text(big, this.w / 2, this.h * y, 'black', px, { color: GOLD, a: k, track: px * (.14 + .05 * (1 - k)) });
    const L = this.w * .2 * k; c.save(); c.globalAlpha = k; c.fillStyle = GOLD; c.fillRect(this.w / 2 - L, this.h * y + px * .66, L * 2, 2 * this.u); c.restore();
    this.wrap(small, 'italic', 44 * this.u, this.w * .84).forEach((ln, i) => this.text(ln, this.w / 2, this.h * y + px * .66 + (44 + i * 50) * this.u, 'italic', 44 * this.u, { a: smooth(a * 1.6 - .6) }));
  }
  chapter(num, name, a) { const c = this.x, k = smooth(a), y = this.h * .5; if (a <= .01) return; c.fillStyle = `rgba(6,5,8,${.42 * k})`; c.fillRect(0, 0, this.w, this.h);
    this.text(num.toUpperCase(), this.w / 2, y - 92 * this.u, 'name', 34 * this.u, { color: GOLD, a: k, track: 12 * this.u }); const L = 190 * this.u * k; c.save(); c.globalAlpha = k; c.fillStyle = GOLD; c.fillRect(this.w / 2 - L, y - 54 * this.u, L * 2, 2 * this.u); c.restore();
    const px = 96 * this.u; this.even(this.wrap(name, 'name', px, this.w * .86), name, 'name', px, this.w * .86).forEach((ln, i) => this.text(ln, this.w / 2, y + 22 * this.u + i * px * 1.1, 'name', px, { a: k, track: 2 + 8 * (1 - k) })); }
  quote(s, src, a, t, person) {
    if (person) { // somebody's words, or a story about them: they stand beside it
      const c = this.x, tall = this.tall, px = (tall ? 60 : 58) * (tall ? this.w / 1080 : this.u), lines = this.wrap(said(s), 'italic', px, this.w * (tall ? .84 : .42)), small = px * .46, notes = this.wrap(src, 'name', small, this.w * (tall ? .84 : .42)), x = tall ? this.w / 2 : 96 * this.u, y0 = this.h * (tall ? .16 : .42) - lines.length * px * .5, align = tall ? 'center' : 'left';
      const g = tall ? c.createLinearGradient(0, 0, 0, this.h * .42) : c.createLinearGradient(0, 0, this.w * .6, 0); g.addColorStop(0, `rgba(6,5,8,${.72 * a})`); g.addColorStop(1, 'rgba(6,5,8,0)'); c.fillStyle = g; tall ? c.fillRect(0, 0, this.w, this.h * .42) : c.fillRect(0, 0, this.w * .6, this.h);
      lines.forEach((ln, i) => this.text(ln, x, y0 + i * px * 1.25, 'italic', px, { a: smooth(clamp(t * 1.1 - i * .55)) * a, align })); notes.forEach((ln, i) => this.text(ln, x, y0 + lines.length * px * 1.25 + small * (.6 + i * 1.35), 'name', small, { color: GOLD, a: a * smooth(clamp(t - lines.length * .45)), align })); return;
    }
    const c = this.x, px = (this.tall ? 58 : 62) * this.u; c.fillStyle = `rgba(6,5,8,${.46 * smooth(a)})`; c.fillRect(0, 0, this.w, this.h); const lines = this.wrap(said(s), 'italic', px, this.w * (this.tall ? .84 : .7)), y0 = this.h * .47 - lines.length * px * .6;
    lines.forEach((ln, i) => { const k = smooth(clamp(t * 1.1 - i * .55)) * a; this.text(ln, this.w / 2, y0 + i * px * 1.28 + (1 - k) * 16, 'italic', px, { a: k }); }); this.text(src, this.w / 2, y0 + lines.length * px * 1.28 + 30 * this.u, 'name', 27 * this.u, { color: GOLD, a: a * smooth(clamp(t - lines.length * .45)), track: 1 }); }
  stat(lines, a, side = 0) { // figures panel, lower left
    if (a <= .01) return; const c = this.x, k = smooth(a), px = 40 * this.u, w = Math.max(...lines.map(l => this.measure(l, 'text', px))) + 64 * this.u, h = lines.length * px * 1.34 + 40 * this.u, x = this.tall ? (this.w - w) / 2 : 84 * this.u - 30 * (1 - k), y = this.tall ? this.h * .57 : this.h * .86 - h;
    c.save(); c.globalAlpha = k; c.fillStyle = 'rgba(14,11,11,.80)'; c.fillRect(x, y, w, h); c.fillStyle = GOLD; c.fillRect(x, y, 5 * this.u, h * k); c.restore(); lines.forEach((l, i) => this.text(l, x + 34 * this.u, y + 20 * this.u + (i + .5) * px * 1.34, i ? 'text' : 'name', i ? px * .95 : px * .8, { a: clamp(a * 2 - i * .3), align: 'left', color: i ? IVORY : GOLD, shadow: .2 })); }
  spoken(words, t, hook, hookA) { // vertical Shorts: hook at the top, spoken words big and in sync
    const px = 82 * this.w / 1080, y = this.h * .622; if (hookA > .01) { let hp = 92 * this.w / 1080, L; do { L = this.wrap(hook.toUpperCase(), 'black', hp, this.w * .86); hp *= .94; } while (L.length > 3 || L.some(l => this.measure(l, 'black', hp / .94) > this.w * .88)); hp /= .94; this.x.fillStyle = `rgba(6,5,8,0)`; const g = this.x.createLinearGradient(0, 0, 0, this.h * .34); g.addColorStop(0, `rgba(6,5,8,${.75 * hookA})`); g.addColorStop(1, 'rgba(6,5,8,0)'); this.x.fillStyle = g; this.x.fillRect(0, 0, this.w, this.h * .34); L.forEach((ln, i) => this.text(ln, this.w / 2, this.h * .212 + (i - (L.length - 1) / 2) * hp * 1.08, 'black', hp, { color: GOLD, a: hookA })); }
    const cur = words.find(g => t >= g.t0 && t < g.t1); if (!cur) return; const k = clamp((t - cur.t0) / .12), pop = 1 + .10 * (1 - k) * (1 - k), parts = cur.w; let f = px * pop; const line = parts.map(p => p.s).join(' '); while (this.measure(line, 'name', f) > this.w * .84) f *= .95;
    let x = this.w / 2 - this.measure(line, 'name', f) / 2; const sp = this.measure('a b', 'name', f) - this.measure('ab', 'name', f); const c = this.x;
    for (const p of parts) { const on = t >= p.t0 && t < p.t1 + .04; c.save(); c.font = this.font('name', f); c.textAlign = 'left'; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.lineWidth = f * .17; c.strokeStyle = 'rgba(10,8,8,.95)'; c.shadowColor = 'rgba(0,0,0,.6)'; c.shadowBlur = 18; c.strokeText(p.s, x, y); c.shadowBlur = 0; c.fillStyle = on ? '#ffcf5a' : '#fffaf0'; c.fillText(p.s, x, y); c.restore(); x += this.measure(p.s, 'name', f) + sp; } }
  thumb(lines) { // YouTube thumbnail: huge words on the darkened left, picture on the right
    const c = this.x, g = c.createLinearGradient(0, 0, this.w * .72, 0), k = this.h / 720; g.addColorStop(0, 'rgba(6,5,8,.80)'); g.addColorStop(1, 'rgba(6,5,8,0)'); c.fillStyle = g; c.fillRect(0, 0, this.w, this.h);
    const total = lines.reduce((s, l) => s + l[1] * k * 1.06, 0); let y = this.h * .46 - total / 2;
    for (const [s, size, color] of lines) { let px = size * k * 1.12; while (this.measure(s, 'black', px) > this.w * .62) px *= .96; y += size * k * .53; c.save(); c.font = this.font('black', px); c.textAlign = 'left'; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.lineWidth = px * .13; c.strokeStyle = 'rgba(8,6,6,.95)'; c.shadowColor = 'rgba(0,0,0,.8)'; c.shadowBlur = 24 * k; c.strokeText(s, 56 * k, y); c.shadowBlur = 0; c.fillStyle = color; c.fillText(s, 56 * k, y); c.restore(); y += size * k * .53; }
    this.text('EMPERORS AT WAR', 58 * k, this.h - 54 * k, 'name', 30 * k, { color: GOLD, align: 'left', track: 4 * k }); }
  poster(face, words) { // cover: the battlefield behind, the face on the right with a light edge so that it stands off the crowd, up to three words
    const c = this.x, w = this.w, h = this.h, k = h / 720; c.save(); c.filter = 'saturate(1.25) contrast(1.06)'; c.drawImage(this.c, 0, 0); c.filter = 'none';
    const edge = Object.assign(document.createElement('canvas'), { width: w, height: h }), e = edge.getContext('2d'); for (let i = 0; i < 24; i++) e.drawImage(face, Math.cos(i / 24 * 6.283) * 7 * k, Math.sin(i / 24 * 6.283) * 7 * k); e.globalCompositeOperation = 'source-in'; e.fillStyle = '#fffaf0'; e.fillRect(0, 0, w, h);
    c.shadowColor = 'rgba(0,0,0,.75)'; c.shadowBlur = 40 * k; c.drawImage(edge, 0, 0); c.shadowBlur = 0; c.filter = 'saturate(1.15) contrast(1.05)'; c.drawImage(face, 0, 0); c.restore();
    if (!words) return; let px = 150 * k; while (this.measure(words, 'black', px) > w * .58) px *= .97; const W = this.measure(words, 'black', px) + px * .5, y = h - px * .95, x = 30 * k; c.save(); c.fillStyle = '#c81414'; c.shadowColor = 'rgba(0,0,0,.6)'; c.shadowBlur = 20 * k; c.beginPath(); c.roundRect(x, y - px * .62, W, px * 1.24, px * .12); c.fill(); c.restore(); this.text(words, x + px * .25, y + px * .04, 'black', px, { color: '#fffaf0', align: 'left', shadow: .5 });
  }
  mark(tall) { this.text('EMPERORS AT WAR', this.tall ? this.w / 2 : 60 * this.u, this.h * (this.tall ? .925 : .055), 'name', (this.tall ? 28 : 22) * this.u, { a: .55, align: this.tall ? 'center' : 'left', track: 4, shadow: .4 }); }
}
