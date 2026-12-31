// Entry point: loads the timeline, asks the film's world for the right scene, and hands finished frames to render.py.
import { Studio } from './kit.js';
import { Overlay } from './overlay.js';

const job = await (await fetch('/job.json')).json(), { timeline: T, w: W, h: H, fps: FPS } = job;
await Promise.all([document.fonts.load('800 40px Anek', 'அ'), document.fonts.load('800 40px Anek', 'A')]);
const world = await import(`./${T.world}.js`), studio = new Studio(W, H), ui = new Overlay(W, H, T.scenes); document.body.appendChild(ui.c);
const missing = T.scenes.filter(s => !world.SCENES[s.key]).map(s => s.key); if (missing.length) throw new Error(`${T.world}.js has no scene called ${missing}`);
const built = {}; let shown = null;

window.draw = t => {
  const s = T.scenes.findLast(q => t >= q.t0 - 1e-6) || T.scenes[0], make = world.SCENES[s.key];
  const set = built[s.key] ??= make(studio); if (shown !== set) { if (shown) studio.scene.remove(shown.group); studio.scene.add(set.group); shown = set; }
  const at = i => s.lines[Math.min(i, s.lines.length - 1)].t0 - s.t0, now = { t: t - s.t0, dur: s.t1 - s.t0, film: t, line: at, since: i => t - s.t0 - at(i) };
  set.update(now); studio.render(); ui.begin(studio.renderer.domElement); set.words?.(ui, now, studio.camera); if (s === T.scenes[0]) ui.title(T.hook, t, Math.min(3, now.dur)); ui.captions(t); return ui.c;
};

if (location.search.includes('farm')) {
  const post = (u, b) => fetch(u, { method: 'POST', body: b }); let sent = Promise.resolve();
  try { for (;;) { const f = await (await fetch('/next')).json(); if (f === null) break; if (f < 0) continue; const c = window.draw(f / FPS), blob = await new Promise(r => c.toBlob(r, 'image/jpeg', .94)); await sent; sent = post(`/frame/${f}`, blob); } await sent; } catch (e) { await post('/error', String(e.stack || e)); }
}
