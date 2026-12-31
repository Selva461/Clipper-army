// Entry point: draws any frame of an episode from its number alone and hands it to the renderer in ../reel.py.
import { Stage } from './stage.js';
import { Overlay } from './overlay.js';

const { timeline: T, w: W, h: H, fps: FPS } = await (await fetch('/job.json')).json();
await Promise.all([document.fonts.load('800 40px Anek', 'அ'), document.fonts.load('800 40px Anek', 'A')]);
const stage = new Stage(W, H), ui = new Overlay(W, H, T.captions); document.body.appendChild(ui.c);
const { default: episode } = await import(`./${T.episode_id}.js`), draw = episode(stage, ui); stage.settle();

window.draw = t => { stage.reset(); ui.reset(); draw(t); stage.render(); ui.paint(stage.renderer.domElement, t); return ui.c; };

if (location.search.includes('farm')) {
  const post = (u, b) => fetch(u, { method: 'POST', body: b }); let sent = Promise.resolve();
  try { for (;;) { const f = await (await fetch('/next')).json(); if (f < 0) continue; const c = window.draw(f / FPS), blob = await new Promise(r => c.toBlob(r, 'image/jpeg', .94)); await sent; sent = post(`/frame/${f}`, blob); } } catch (e) { await post('/error', String(e.stack || e)); }
}
