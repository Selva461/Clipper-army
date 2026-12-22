// Entry point: loads job.json (written by render.py), draws frames, and posts them back.
import * as THREE from 'three';
import { World, clamp, smooth } from './world.js';
import { Overlay } from './overlay.js';
import { Battle } from './battle.js';
import { Atlas } from './atlas.js';

const Q = { draft: { samples: 2, ao: 6, dof: 14, shadow: 2048, grass: 16000, dust: 170, near: 13, mid: 42, density: 1, sub: 1 }, film: { samples: 4, ao: 12, dof: 32, shadow: 4096, grass: 90000, dust: 620, near: 26, mid: 95, density: 1, sub: 4 } };
const job = await (await fetch('/job.json')).json(), q = { ...Q[job.quality || 'film'], ...(job.q || {}) }, W = job.w, H = job.h, FPS = job.fps;
await Promise.all(['700 20px Cinzel', '900 20px Cinzel', '600 20px Garamond', 'italic 600 20px Garamond'].map(f => document.fonts.load(f)));
const world = new World(W, H, q), ui = new Overlay(W, H); document.body.appendChild(ui.c);
let battle = null, atlas = null, current = null;
const visible = kind => { if (battle) battle.group.visible = kind !== 'map'; if (atlas) atlas.group.visible = kind === 'map'; world.dome.visible = kind !== 'map'; };

async function enter(seg) {
  if (current === seg) return; current = seg;
  if (seg.kind === 'map') { atlas ??= new Atlas(world, job); world.setMood('atlas'); await atlas.setView(seg); }
  else { battle ??= new Battle(world, job.battle, q); battle.setPhase(seg.phase); world.setMood(seg.mood || 'day'); battle.plan(seg); }
  visible(seg.kind); world.fogOn = seg.kind === 'map' ? 0 : 1;
}

function pose(seg, t) { // everything that moves, at scene time t
  const p = clamp(t / seg.dur);
  if (seg.kind === 'map') { world.shared.uTac.value = 0; atlas.update(seg, t); return {}; }
  const v = battle.shoot(t, seg.dur); battle.arrowA = seg.kind === 'battle' ? v.wide : 0; world.shared.uTac.value = v.shot.type === 'tactic' && seg.kind === 'battle' ? 1 : 0; battle.update(p, t + seg.clock, seg.dur, world.camera); return v;
}

function overlay(seg, t, v) {
  if (seg.thumb) return ui.thumb(seg.thumb);
  const p = clamp(t / seg.dur), inOut = (a, b, f = .5) => smooth((t - a) / f) * smooth((b - t) / f), tall = H > W, B = battle?.job;
  if (seg.words && seg.hook && t < seg.hookEnd) ui.boxes.push([0, 0, W, H * .30]);     // keep names out from under the hook
  if (seg.kind === 'map') atlas.labels(ui, seg, t);
  if (seg.kind === 'chapter') { ui.chapter(seg.num, seg.name, inOut(.15, seg.dur - .1, .6)); return; }
  if (seg.kind === 'quote') { ui.quote(seg.text, seg.source, inOut(0, seg.dur, .5), t); return; }
  if (seg.kind === 'battle') {
    const lab = v.wide; // unit names in wide shots; the unit being talked about is also named in close shots
    for (const A of battle.live) { const n = A.u.leader || B.labels[A.u.key]; if (!n || A.R.al < .1) continue; const only = !v.wide && v.shot.key === A.u.key && v.shot.type !== 'clash' && !tall, a = v.wide ? lab : only ? smooth((t - v.shot.t0 - .35) * 2.5) * smooth((v.shot.t1 - t) * 3) : 0; if (a <= 0) continue;
      if (v.wide) ui.plate([A.R.x, battle.height(A.R.x, A.R.z) + 2.4, A.R.z], world.camera, n, B.tags[A.u.key], a * clamp(A.R.al * 3), { size: 1, lift: 34 }); }
    if (!v.wide && !tall) { const n = B.labels[v.shot.key], a = smooth((t - v.shot.t0 - .3) * 2.4) * smooth((v.shot.t1 - t) * 3); if (n && v.shot.type !== 'clash' && a > 0) { const px = 40 * ui.u; ui.shade(H * .70, H, .55 * a); ui.x.save(); ui.x.globalAlpha = a; ui.x.fillStyle = B.tags[v.shot.key]; ui.x.fillRect(70 * ui.u, H * .85 - px * .6, 6 * ui.u, px * 1.2); ui.x.restore(); ui.text(n.toUpperCase(), 92 * ui.u + 10 * (1 - a), H * .85, 'name', px, { a, align: 'left', track: 3 }); } }
    if (!seg.words) for (const [text, p0] of seg.caps || []) if (v.wide) ui.caption(text, v.wide * smooth((p - Math.min(p0, .02)) * 9));
  }
  if (seg.words) ui.spoken(seg.words, t, seg.hook || '', seg.hook ? smooth(((seg.hookEnd ?? 1e9) - t) / .4) : 0); else if (!seg.clean) ui.mark();
  if (seg.end) { const a = smooth((t - seg.dur + 2.2) / .5); if (a > 0) { ui.x.fillStyle = `rgba(6,5,8,${.55 * a})`; ui.x.fillRect(0, 0, W, H); ui.title(seg.end[0], seg.end[1], a, .46); } }
}

window.draw = async (s, i) => { // frame i of scene s
  const seg = job.scenes[s]; await enter(seg); const t = i / FPS, n = q.sub, cut = Math.min(1, (t + 1 / FPS) / .25), out = Math.min(1, (seg.dur - t) / .25);
  world.fade = Math.min(seg.fadeIn ? smooth(cut) : 1, seg.fadeOut ? smooth(out) : 1); let v; for (let k = 0; k < n; k++) { const tk = Math.max(0, t + (k / n - .5 + .5 / n) * .5 / FPS); v = pose(seg, tk); world.expose(1 / n, k === 0); }
  world.present(); ui.frame(world.renderer.domElement); overlay(seg, t, v);
};
window.stats = () => { const r = world.renderer.info.render; return `${r.triangles} triangles, ${r.calls} calls`; };
window.dbg = { world, job, get battle() { return battle; }, get atlas() { return atlas; } };
window.ready = true;

if (location.search.includes('farm')) { // take frame orders from render.py until it says stop
  const post = (u, b) => fetch(u, { method: 'POST', body: b }); let sent = Promise.resolve();
  try {
    for (;;) { const n = await (await fetch('/next')).json(); if (n === null) break; if (!n.length) continue;
      await window.draw(n[0], n[1]); const blob = await new Promise(r => ui.c.toBlob(r, 'image/jpeg', .95)); await sent; sent = post('/frame', blob).catch(() => {}); if (n[1] === 0) post('/log', `scene ${n[0]}: ${window.stats()}`); }
    await sent;
  } catch (e) { await post('/error', String(e.stack || e)); }
}
