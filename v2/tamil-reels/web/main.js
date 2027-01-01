// Entry point: draws any frame of an episode from its number alone and hands it to the renderer in ../reel.py.
import { Stage } from './stage.js';
import { Overlay } from './overlay.js';
import { cast } from './people.js';
import { stop } from './moves.js';
import { grip, measure } from './physics.js';
import { mapZoom, lengthOf } from './mapzoom.js';

addEventListener('unhandledrejection', e => fetch('/error', { method: 'POST', body: String(e.reason?.stack || e.reason) }));       // a scene that cannot be built says why
addEventListener('error', e => fetch('/error', { method: 'POST', body: `${e.message} ${e.filename}:${e.lineno}` }));

const { timeline: T, w: W, h: H, fps: FPS } = await (await fetch('/job.json')).json();
await Promise.all([document.fonts.load('800 40px Anek', 'அ'), document.fonts.load('800 40px Anek', 'A')]);
const stage = new Stage(W, H), ui = new Overlay(W, H, T.captions); document.body.appendChild(ui.c);
const { default: episode, CUTS: cuts = [], HITS = [], MAP, JOKES = [] } = await import(`./${T.episode_id}.js`), play = episode(stage, ui);
// A trip over the map stands between two shots: the scene keeps its own times and goes on where it stopped.
const trip = MAP && mapZoom(stage, ui, MAP), long = MAP ? lengthOf(MAP) : 0, late = t => MAP && t >= MAP.at; if (MAP && (HITS.length || !cuts.includes(MAP.at))) throw new Error('MAP.at must be one of CUTS, in a scene without HITS'); stage.settle();
// pace.py lets the clock of a shot run slower where a line needs longer: `pace` holds pairs of [film time, scene time].
const PACE = T.pace ?? [[0, 0], [T.duration_sec, T.duration_sec]], along = (t, from, to) => { let i = 1; while (i < PACE.length - 1 && t > PACE[i][from]) i++; const a = PACE[i - 1], b = PACE[i]; return a[to] + (t - a[from]) * (b[to] - a[to]) / (b[from] - a[from]); }; if (T.pace && HITS.length) throw new Error('a scene with HITS cannot be paced');
const CUTS = cuts.flatMap(c => MAP && c === MAP.at ? [c, c + long] : [late(c) ? c + long : c]).map(c => along(c, 1, 0)), draw = film => { const raw = Math.max(0, along(film, 0, 1)); if (late(raw) && raw < MAP.at + long) { stage.scene.children.forEach(o => { if (!o.isLight && !o.target) o.visible = o === trip.world; }); trip.draw(raw - MAP.at); } else play(late(raw) ? raw - long : raw); };


const SHUTTER = .5 / FPS, PAST = 20, shotAt = raw => { const t = stop(raw, HITS); return CUTS.filter(c => t >= c).length; };
const scene = raw => { stage.reset(); ui.reset(); cast.forEach(p => { p.clock = raw; p.talk = T.talk[p.voice]?.[Math.round(raw * 60)] ?? null; }); draw(raw); grip(); };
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

// The same moment in numbers, for `reel.py --physics`: [kind, who, centimetres] for everything that breaks a rule and is no joke.
window.physics = film => { scene(film); const at = along(film, 0, 1), t = late(at) ? at - long : at, roots = cast.map(p => p.root); return !film || late(at) && at < MAP.at + long ? [] : measure(stage, cast, stage.scene.children.filter(o => !roots.includes(o))).filter(([kind]) => !JOKES.some(([a, b, what]) => what === kind && t >= a && t < b)); };

if (location.search.includes('farm')) {
  const post = (u, b) => fetch(u, { method: 'POST', body: b }); let sent = Promise.resolve();
  try { for (;;) { const f = await (await fetch('/next')).json(); if (f < 0) continue; const blob = T.measure ? JSON.stringify(window.physics(f / FPS)) : await new Promise(r => window.draw(f / FPS).toBlob(r, 'image/jpeg', .94)); await sent; sent = post(`/frame/${f}`, blob); } } catch (e) { await post('/error', String(e.stack || e)); }
}
