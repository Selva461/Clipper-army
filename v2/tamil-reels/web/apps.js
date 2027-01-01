// A phone big enough to read: the alarm list, the home screen, an offer, the shop and the bill.
import { group, slab, tone } from './kit.js';
import { clamp } from './moves.js';
import { screen, label, words as write } from './props.js';

const words = (g, s, x, y, px, color, align = 'center', most) => write(g, s, x, y, px, color, align, most);

const W = 540, H = 1120;
export const PASI = { name: 'பசி', color: '#ff7a1a' }, SORU = { name: 'SORU', color: '#d9202c' }, SIP = { name: 'SIP குரு', color: '#0f9d58' };      // no such apps: hunger, rice, savings

const box = (g, x, y, w, h, r, color) => { g.fillStyle = color; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
const bar = (g, time, ink = '#fff') => { words(g, time, 40, 46, 34, ink, 'left'); box(g, W - 92, 32, 52, 26, 7, ink); };
const back = (g, a, b) => { const q = g.createLinearGradient(0, 0, 0, H); q.addColorStop(0, a); q.addColorStop(1, b); g.fillStyle = q; g.fillRect(0, 0, W, H); };
function icon(g, app, x, y, size, turn = 0) {                      // a steel plate with rice for food, a rising line for savings
  g.save(); g.translate(x, y); g.rotate(turn); g.scale(size / 150, size / 150); box(g, -75, -75, 150, 150, 36, app.color); g.strokeStyle = g.fillStyle = '#fff'; g.lineWidth = 13; g.lineCap = g.lineJoin = 'round';
  if (app === SIP) { g.beginPath(); g.moveTo(-42, 34); g.lineTo(-12, 2); g.lineTo(10, 20); g.lineTo(44, -32); g.moveTo(16, -34); g.lineTo(45, -34); g.lineTo(45, -6); g.stroke(); }
  else { g.beginPath(); g.arc(0, 8, 34, Math.PI, 0); g.fill(); g.beginPath(); g.moveTo(-52, 20); g.lineTo(52, 20); g.moveTo(-30, 40); g.lineTo(30, 40); g.stroke(); if (app === SORU) { g.beginPath(); g.moveTo(0, -30); g.lineTo(0, -46); g.stroke(); } } g.restore();
}

const LABELS = ['Wake up Champion', 'Success Awaits', 'Rise and Grind', 'CEO Mindset', 'Champion??', 'Dei...', 'Please da', 'LAST WARNING'];
export const SCREENS = {
  // Fifteen alarms, three minutes apart. `s` scrolls in rows, `ring` shakes the bells.
  alarms(g, { s = 0, ring = 0, t = 0 } = {}) {
    back(g, '#11131c', '#1b2030'); const row = 176; for (let i = 0; i < 15; i++) { const y = 210 + (i - s) * row; if (y < 40 || y > H + row) continue; const m = Math.round(i * 45 / 14), jig = ring * 9 * Math.sin(t * 70 + i * 2); box(g, 24 + jig, y - 74, W - 48, row - 20, 30, '#2a3044'); words(g, `5:${String(m).padStart(2, '0')}`, 56 + jig, y - 22, 80, '#fff', 'left'); words(g, 'AM', 252 + jig, y - 10, 34, '#aab2c8', 'left'); words(g, LABELS[i < 4 ? i : i > 11 ? i - 7 : i % 4], 56 + jig, y + 44, 38, '#ffd23f', 'left', W - 220); box(g, W - 158 + jig, y - 32, 104, 56, 28, '#2fd06a'); g.fillStyle = '#fff'; g.beginPath(); g.arc(W - 82 + jig, y - 4, 23, 0, 7); g.fill(); }
    box(g, 0, 0, W, 112, 0, '#11131c'); bar(g, '9:59'); words(g, 'ALARMS', W / 2, 86, 36, '#aab2c8');
  },
  // The home screen. `apps` are [app, size 1 to 0, shaking 0 or 1], `offer` slides a message in from the top.
  home(g, { time = '11:59', apps = [], offer = 0, t = 0 } = {}) {
    back(g, '#27306e', '#7a2f7c'); bar(g, time); words(g, time, W / 2, 230, 150, '#fff'); apps.forEach(([app, k, shaking], i) => { const x = 150 + (i % 2) * 240, y = 520 + Math.floor(i / 2) * 290; if (k < .02) return; icon(g, app, x, y, 170 * k, shaking * .07 * Math.sin(t * 38 + i * 2)); if (k > .6) words(g, app.name, x, y + 122, 42, '#fff'); if (shaking && k > .6) { g.fillStyle = '#fff'; g.beginPath(); g.arc(x - 78, y - 78, 30, 0, 7); g.fill(); g.strokeStyle = '#c4141c'; g.lineWidth = 9; g.beginPath(); g.moveTo(x - 90, y - 90); g.lineTo(x - 66, y - 66); g.moveTo(x - 66, y - 90); g.lineTo(x - 90, y - 66); g.stroke(); } });
    if (offer > .01) { const y = -300 + 380 * offer; box(g, 18, y, W - 36, 260, 40, '#fffdf6'); icon(g, PASI, 96, y + 84, 104); words(g, '60% OFF!', 170, y + 84, 88, '#d9202c', 'left', W - 210); words(g, 'பிரியாணி உனக்காக வெயிட்டிங்', W / 2, y + 196, 42, '#22252e', 'center', W - 76); }
  },
  // What the stars say today: everything is love.
  stars(g, { k = 1, t = 0 } = {}) {
    back(g, '#3a1560', '#d2387c'); bar(g, '9:10'); words(g, 'ராசி பலன்', W / 2, 150, 92, '#ffe14a'); g.save(); g.translate(W / 2, 430); g.rotate(t * .5); g.strokeStyle = '#ffe14a'; g.lineWidth = 10; g.beginPath(); g.arc(0, 0, 185, 0, 7); g.stroke(); for (let i = 0; i < 12; i++) { g.rotate(Math.PI / 6); g.beginPath(); g.moveTo(0, -185); g.lineTo(0, -130); g.stroke(); } g.restore(); const s = 90 * (1 + .1 * Math.sin(t * 9)); g.fillStyle = '#ff5a7a'; g.beginPath(); g.moveTo(W / 2, 430 + s); g.bezierCurveTo(W / 2 - s * 1.8, 430 - s * .3, W / 2 - s * .8, 430 - s * 1.5, W / 2, 430 - s * .5); g.bezierCurveTo(W / 2 + s * .8, 430 - s * 1.5, W / 2 + s * 1.8, 430 - s * .3, W / 2, 430 + s); g.fill(); words(g, 'LOVE', W / 2, 720, 130, '#fff'); box(g, 50, 810, W - 100, 90, 45, 'rgba(0,0,0,.35)'); box(g, 50, 810, (W - 100) * clamp(k), 90, 45, '#ff5a7a'); words(g, `${Math.round(100 * clamp(k))}%`, W / 2, 860, 70, '#fff');
  },
  // The app shop. `k` fills the download, `press` pushes the button in.
  shop(g, { k = 0, press = 0, t = 0 } = {}) {
    back(g, '#ffffff', '#eef1f6'); bar(g, '8:00', '#22252e'); icon(g, PASI, W / 2, 262, 230, .05 * Math.sin(t * 9) * (k >= 1)); words(g, 'பசி', W / 2, 440, 96, '#22252e'); words(g, 'Welcome back!', W / 2, 530, 50, '#4a5060'); const wide = (W - 100) * (1 - .06 * press); box(g, (W - wide) / 2, 600, wide, 140, 70, k > 0 ? '#c9d2de' : '#0f9d58'); if (k > 0) { g.save(); g.beginPath(); g.roundRect((W - wide) / 2, 600, wide, 140, 70); g.clip(); g.fillStyle = '#0f9d58'; g.fillRect((W - wide) / 2, 740, wide * clamp(k), 140); g.restore(); } words(g, k >= 1 ? 'OPEN' : k > 0 ? `${Math.floor(clamp(k) * 100)}%` : 'REINSTALL', W / 2, 674, 74, '#fff');
  },
  // The bill of an offer: line by line, then what was "saved".
  cart(g, { rows = 5, saved = 0 } = {}) {
    back(g, '#fffdf6', '#fff1dc'); bar(g, '8:04', '#22252e'); box(g, 0, 84, W, 116, 0, PASI.color); words(g, 'ORDER PLACED', W / 2, 146, 62, '#fff'); [['பிரியாணி', '₹199'], ['60% OFF', '-₹120'], ['Delivery', '₹59'], ['Platform fee', '₹45'], ['Rain fee', '₹50']].slice(0, rows).forEach(([a, b], i) => { const y = 290 + i * 98, c = i === 1 ? '#0f9d58' : '#22252e'; words(g, a, 44, y, 52, c, 'left', 300); words(g, b, W - 44, y, 56, c, 'right'); }); if (rows >= 5) { box(g, 30, 770, W - 60, 6, 3, '#22252e'); words(g, 'TOTAL', 44, 846, 68, '#22252e', 'left'); words(g, '₹233', W - 44, 846, 86, '#c4141c', 'right'); } if (saved > .01) { g.save(); g.translate(W / 2, 1000); g.rotate(-.06); g.scale(saved, saved); box(g, -238, -62, 476, 124, 24, '#0f9d58'); words(g, 'YOU SAVED ₹120!', 0, 4, 60, '#fff', 'center', 440); g.restore(); }
  },
};
// The phone itself, `size` metres high. show(name, state) draws one of the SCREENS.
export function bigPhone(size = 1) {
  const s = screen(W, H), h = size, w = size * .5, g = group(slab(w, h, .03 * size, tone(0x14161c, .3, .4), [0, 0, 0], undefined, .04 * size)), glass = label(w * .9, h * .935, W, H, () => {}, true); g.add(glass); glass.position.z = .017 * size; glass.material = s.material; glass.castShadow = false;
  return { g, show(name, state) { g.visible = true; s.draw((c, a, b) => { c.clearRect(0, 0, a, b); SCREENS[name](c, state); }); } };
}
