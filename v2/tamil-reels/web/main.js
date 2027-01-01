// Entry point: draws any frame of an episode from its number alone and hands it to the renderer in ../reel.py.
import { Stage } from './stage.js';
import { Overlay } from './overlay.js';
import { cast } from './people.js';
import { stop } from './moves.js';
import { mapZoom, lengthOf } from './mapzoom.js';

addEventListener('unhandledrejection', e => fetch('/error', { method: 'POST', body: String(e.reason?.stack || e.reason) }));       // a scene that cannot be built says why
addEventListener('error', e => fetch('/error', { method: 'POST', body: `${e.message} ${e.filename}:${e.lineno}` }));

const { timeline: T, w: W, h: H, fps: FPS } = await (await fetch('/job.json')).json();
await Promise.all([document.fonts.load('800 40px Anek', 'அ'), document.fonts.load('800 40px Anek', 'A')]);
const stage = new Stage(W, H), ui = new Overlay(W, H, T.captions); document.body.appendChild(ui.c);
const { default: episode, CUTS: cuts = [], HITS = [], MAP } = await import(`./${T.episode_id}.js`), play = episode(stage, ui);
// A trip over the map stands between two shots: the scene keeps its own times and goes on where it stopped.
const trip = MAP && mapZoom(stage, ui, MAP), long = MAP ? lengthOf(MAP) : 0, late = t => MAP && t >= MAP.at; if (MAP && (HITS.length || !cuts.includes(MAP.at))) throw new Error('MAP.at must be one of CUTS, in a scene without HITS'); stage.settle();
const CUTS = cuts.flatMap(c => MAP && c === MAP.at ? [c, c + long] : [late(c) ? c + long : c]), draw = raw => { if (late(raw) && raw < MAP.at + long) { stage.scene.children.forEach(o => { if (!o.isLight && !o.target) o.visible = o === trip.world; }); trip.draw(raw - MAP.at); } else play(late(raw) ? raw - long : raw); };


// `pace` in the cue file gives single shots more time than the scene was written for: [second in the film, second in the scene], straight lines between.
// Voices, mouths and captions already stand at film times; only what moves in the picture runs through this.
const PACE = T.pace; if (PACE && HITS.length) throw new Error('pace works only in a scene without HITS');
const told = raw => { if (!PACE) return raw; let i = 1; while (i < PACE.length - 1 && raw >= PACE[i][0]) i++; const [[a, x], [b, y]] = [PACE[i - 1], PACE[i]]; return x + (raw - a) * (y - x) / (b - a); };
const SHUTTER = .5 / FPS, PAST = 20, shotAt = raw => { const t = stop(told(raw) + (PACE ? 1e-4 : 0), HITS); return CUTS.filter(c => t >= c).length; };
const scene = raw => { stage.reset(); ui.reset(); cast.forEach(p => { p.clock = raw; p.talk = T.talk[p.voice]?.[Math.round(raw * 60)] ?? null; }); draw(told(raw) + (PACE ? 1e-4 : 0)); };
const act = raw => { scene(raw); cast.forEach(p => p.life.watch(raw, stop(raw, HITS))); };
// One picture: play the shot's last third of a second for the springs, then expose as many moments of the open shutter as the movement needs.
window.draw = raw => {
  const shot = shotAt(raw), same = u => u >= 0 && u < T.duration_sec && shotAt(u) === shot; cast.forEach(p => p.life.forget());
  for (let i = PAST; i > 0; i--) if (same(raw - i / 60)) act(raw - i / 60);
  const open = u => same(u) && stop(u, HITS) - stop(raw, HITS) < u - raw + 1e-3;       // the jump out of a frozen hit is a cut, not a movement
  act(raw); const page = ui.keep(), before = stage.marks(cast); let n = 1; if (open(raw + SHUTTER)) { scene(raw + SHUTTER); n = Math.min(16, Math.max(1, Math.ceil(stage.travel(before, stage.marks(cast)) / 6))); }
  stage.film.open(); for (let i = 0; i < n; i++) { if (i) act(raw + SHUTTER * i / n); else scene(raw); cast.forEach(p => p.life.apply()); stage.expose(raw + SHUTTER * i / n, shot, i, n); } stage.film.close();
  ui.restore(page); ui.paint(stage.renderer.domElement, raw); return ui.c;
};

if (location.search.includes('farm')) {
  const post = (u, b) => fetch(u, { method: 'POST', body: b }); let sent = Promise.resolve();
  try { for (;;) { const f = await (await fetch('/next')).json(); if (f < 0) continue; const c = window.draw(f / FPS), blob = await new Promise(r => c.toBlob(r, 'image/jpeg', .94)); await sent; sent = post(`/frame/${f}`, blob); } } catch (e) { await post('/error', String(e.stack || e)); }
}
