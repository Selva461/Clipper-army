// Entry point: loads job.json (written by render.py), draws frames, and posts them back.
import * as THREE from 'three';
import { World, MOODS, clamp, smooth } from './world.js';
import { Overlay } from './overlay.js';
import { Battle } from './battle.js';
import { Atlas } from './atlas.js';

const Q = { draft: { samples: 2, ao: 6, dof: 14, shadow: 2048, grass: 16000, dust: 170, near: 13, mid: 42, density: 1, sub: 1 }, film: { samples: 4, ao: 12, dof: 32, shadow: 4096, grass: 90000, dust: 620, near: 26, mid: 95, density: 1, sub: 4 } };
const job = await (await fetch('/job.json')).json(), q = { ...Q[job.quality || 'film'], ...(job.q || {}) }, W = job.w, H = job.h, FPS = job.fps;
await Promise.all(['700 20px Cinzel', '900 20px Cinzel', '600 20px Garamond', 'italic 600 20px Garamond'].map(f => document.fonts.load(f)));
const world = new World(W, H, q), ui = new Overlay(W, H); document.body.appendChild(ui.c);
let battle = null, atlas = null, stage = null, current = null;
const visible = kind => { if (battle) battle.group.visible = kind !== 'map' && kind !== 'board'; if (stage) stage.group.visible = kind === 'board'; if (atlas) atlas.group.visible = kind === 'map'; world.dome.visible = kind !== 'map'; };

async function openStage(name) { const { Stage } = await import('./stage/stage.js'); return new Stage(world, job.battle, q, (await import(`./stage/${name}.js`)).default); }     // a planned set, loaded only by the videos that have one

async function enter(seg) {
  if (current === seg) return; current = seg;
  if (seg.kind === 'map') { atlas ??= new Atlas(world, job); world.setMood('atlas'); await atlas.setView(seg); }
  else if (seg.kind === 'board') stage ??= await openStage(seg.stage);
  else { battle ??= new Battle(world, job.battle, q); battle.setPhase(seg.phase); battle.introduce(seg); world.setMood(battle.hero ? { ...MOODS.dawn, az: battle.hero.f > 0 ? 332 : 118, el: 24 } : seg.mood || 'day'); battle.plan(seg); }
  visible(seg.kind); world.fogOn = seg.kind === 'map' ? 0 : 1;
}

function pose(seg, t) { // everything that moves, at scene time t
  const p = clamp(t / seg.dur);
  if (seg.kind === 'map') { world.shared.uTac.value = 0; atlas.update(seg, t); return {}; }
  if (seg.kind === 'board') return stage.pose(seg, t);
  const v = battle.shoot(t, seg.dur); battle.arrowA = seg.kind === 'battle' ? v.wide : 0; world.shared.uTac.value = v.shot.type === 'tactic' && seg.kind === 'battle' ? 1 : 0; battle.update(battle.hero ? 1 : p, t + seg.clock, seg.dur, world.camera); return v;
}

function overlay(seg, t, v) {
  if (seg.thumb) return ui.thumb(seg.thumb);
  const p = clamp(t / seg.dur), inOut = (a, b, f = .5) => smooth((t - a) / f) * smooth((b - t) / f), tall = H > W, B = battle?.job;
  if (seg.words && seg.hook && t < seg.hookEnd) ui.boxes.push([0, 0, W, H * .30]);     // keep names out from under the hook
  if (seg.kind === 'map') atlas.labels(ui, seg, t);
  if (seg.kind === 'chapter') { ui.chapter(seg.num, seg.name, inOut(.15, seg.dur - .1, .6)); return; }
  if (seg.kind === 'quote') { ui.quote(seg.text, seg.source, inOut(0, seg.dur, .5), t, !!seg.hero); if (seg.words) ui.spoken(seg.words, t, '', 0); return; }
  const beats = seg.beats || [], b = beats.findLastIndex(x => t >= x.t0 - .1), beat = b < 0 ? null : beats[b], beatA = beat ? smooth((t - beat.t0 + .1) / .22) * smooth((Math.min(beats[b + 1]?.t0 ?? 1e9, seg.dur, beat.t0 + (seg.words ? 3.6 : 6.5)) - t) / .2) : 0, hooked = seg.words && seg.hook && t < seg.hookEnd;
  if (seg.kind === 'hero') ui.card(seg.name, seg.line, B.teams[battle.hero.f > 0 ? 0 : 1]?.color || '#e9c878', smooth((t - .25) / .5) * (battle.hero.blow === null ? 1 : 1 - smooth((t - battle.hero.blow + 2.2) / .4)), beatA);     // the name makes room for whoever steps up to strike him
  if (v?.count) ui.headline(`${Math.round(v.count[0])} KM`, v.count[1]);     // a number that runs along with the picture
  if (seg.kind === 'board') for (const [at, name, color, up] of v.tags) ui.pointer(at, world.camera, name, color, smooth((v.local - .15) * 4) * smooth((v.len - v.local) * 5), t, up, true);
  if (seg.kind === 'battle') { // say little: the two armies, and whoever is being talked about right now (an army already named by its biggest unit is not named twice)
    const key = v.shot.type === 'tactic' && v.shot.heard ? battle.names.findLast(n => n[0] <= t + .3 && n[0] >= v.shot.t0 - .4)?.[1].split('#')[0] || v.shot.heard : v.shot.heard, A = battle.live.find(x => x.u.key === key), secret = battle.ph.secret || [], name = key && !secret.includes(key) && (B.labels[key] || A?.u.leader), a = smooth((t - v.shot.t0 - .15) * 3) * smooth((v.shot.t1 - t) * 4), top = A && { foot: 3.0, horse: 4.0, elephant: 5.4, chariot: 4.2 }[A.u.kind];
    const high = v.shot.type === 'tactic', crown = u => high ? 14 : { foot: 3.4, horse: 5.0, chariot: 5.2, elephant: 6.9 }[u.kind];
    if (name && A.R.al > .1) ui.pointer(battle.anchor(A, world.camera, v.shot), world.camera, name, B.tags[key], a, t, A.u.leader ? crown(A.u) : high || v.wide > 0 ? 5 : top, !!A.u.leader);
    if (v.shot.type === 'star') for (const q of battle.stars) if (q.u.key !== key && !secret.includes(q.u.key) && Math.hypot(q.x - world.camera.position.x, q.z - world.camera.position.z) < 48) ui.pointer([q.at[0], battle.height(...q.at), q.at[1]], world.camera, q.u.leader, B.tags[q.u.key], smooth((t - v.shot.t0 - .15) * 3) * smooth((v.shot.t1 - t) * 4), t, crown(q.u), true, .8);     // two main characters in one close shot both carry their names
    if (v.wide > 0) for (const s of [0, 1]) { const team = B.teams[s], L = battle.live.filter(x => x.u.side === s && !x.u.leader && x.R.al > .1); if (!team || !L.length) continue; const all = L.reduce((m, x) => m + x.R.w * x.R.h, 0); if (A?.u.side === s && a > .02 && name && A.R.w * A.R.h > all * .55) continue; const z = s ? Math.max(...L.map(x => x.R.z + x.R.h / 2)) + 9 : Math.min(...L.map(x => x.R.z - x.R.h / 2)) - 9, w = L.reduce((m, x) => m + x.R.w * x.R.h, 0), x = L.reduce((m, q) => m + q.R.x * q.R.w * q.R.h, 0) / w - .27 * Math.max(...L.map(q => q.R.w));     // beside the commander, never on top of them
      ui.team([x, battle.height(x, z), z], world.camera, team.name, team.color, v.wide); }
    if (v.wide > 0) for (const f of battle.fights()) ui.clash([f[0], battle.height(...f) + 1, f[1]], world.camera, v.wide, t);
    if (!beats.length && !B.teams.length && !seg.words) for (const [text, p0] of seg.caps || []) if (v.wide) ui.caption(text, v.wide * smooth((p - Math.min(p0, .02)) * 9));
  }
  if (beat && !hooked) ui.headline(beat.text, seg.end && seg.kind === 'board' ? beatA * (1 - smooth((t - seg.dur + 1.7) / .3)) : beatA);     // the end card stands alone
  if (seg.words) ui.spoken(seg.words, t, seg.hook || '', seg.hook ? smooth(((seg.hookEnd ?? 1e9) - t) / .4) : 0); else if (!seg.clean) ui.mark();
  if (seg.end) { const a = smooth((t - seg.dur + (seg.kind === 'board' ? 1.5 : 2.2)) / .5); if (a > 0) { ui.x.fillStyle = `rgba(6,5,8,${(seg.kind === 'board' ? .4 : .55) * a})`; ui.x.fillRect(0, 0, W, H); ui.title(seg.end[0], seg.end[1], a, .46); } }
}

// a fast camera needs more exposures, or its blur falls apart into separate ghost pictures
// and its shutter closes sooner, so that a wild ride stays readable
let shutter = .5;
function exposures(seg, t) {
  shutter = .5; if (seg.kind === 'board') { if (q.sub < 2) return q.sub; const px = stage.speed(seg, t, FPS); shutter = clamp(.5 * 8 / Math.max(px, 1), .1, .5); return Math.round(clamp(px * shutter / 3, Math.max(2, q.sub - 1), q.sub * 2.5)); }      // a calm picture needs one exposure less
  if (q.sub < 2 || seg.kind === 'map' || battle.hero) return q.sub;
  const cam = world.camera; battle.shoot(t, seg.dur); const x = cam.position.x, z = cam.position.z; const v = battle.shoot(Math.min(seg.dur, t + .5 / FPS), seg.dur); if (v.shot.type === 'tactic') return q.sub;
  const px = Math.hypot(cam.position.x - x, cam.position.z - z) / world.focus * H / (2 * Math.tan(cam.fov * Math.PI / 360)); shutter = clamp(.5 * 14 / Math.max(px, 1), .16, .5); return Math.round(clamp(px * shutter / 2.5, q.sub, q.sub * 3));
}

// YouTube cover for a whole battle: the armies as toy soldiers seen from above with their arrows, and one huge face cut out in front of them
async function poster(seg) {
  const t = seg.dur * (seg.poster.at ?? .55), cam = world.camera, cut = Object.assign(document.createElement('canvas'), { width: W, height: H }), c = cut.getContext('2d'); let v;
  const shown = [], only = keep => { for (const o of [...battle.group.children, world.dome]) if (o.visible && !keep.has(o)) { shown.push(o); o.visible = false; } };
  world.fade = 1; world.vig = 0;
  await enter({ ...seg, kind: 'hero', hero: seg.poster.hero, cues: [[0, seg.dur, '']] }); world.setMood({ ...MOODS.day, az: battle.hero.f > 0 ? 332 : 152, el: 30 });
  battle.hero.shots = [{ t0: 0, t1: seg.dur, type: 'poster', dirn: 1 }]; battle.shoot(t, seg.dur); battle.update(1, 5.25, seg.dur, cam); battle.crowds[`${seg.poster.hero} portrait`].pose.set(1.7, 0, 0, 0); battle.crowds[`${seg.poster.hero} portrait`].feel.set(0, 0, 0);     // a moment with the eyes wide open, and the mouth too
  only(new Set(battle.crowds[`${seg.poster.hero} portrait`].levels.map(l => l.mesh))); world.aperture = 0; world.fogOn = 0;
  world.expose(1, true); world.stencil(); c.drawImage(world.renderer.domElement, 0, 0); c.globalCompositeOperation = 'destination-in'; // everything that is not the person turns transparent
  const mask = c.getImageData(0, 0, W, H); world.present(); c.globalCompositeOperation = 'copy'; c.drawImage(world.renderer.domElement, 0, 0); const face = c.getImageData(0, 0, W, H); for (let i = 0; i < face.data.length; i += 4) face.data[i + 3] = mask.data[i]; c.putImageData(face, 0, 0);
  for (const o of shown) o.visible = true;
  current = null; await enter({ ...seg, mood: 'day' }); world.fogOn = 0; battle.shots = [{ t0: 0, t1: seg.dur, type: 'tactic', key: battle.shots[0].key, heard: null, i: 0, dirn: 1 }];
  battle.toys = true;
  const ph = battle.ph, go = Object.keys(ph.a).filter(k => !battle.units.find(u => u.key === k)?.leader && ph.b[k]?.[4] > .1).map(k => { const [x, y] = ph.a[k], [X, Y] = ph.b[k], d = Math.hypot(X - x, Y - y); return d > 30 && [[[x, y], [X + (X - x) / d * 110, Y + (Y - y) / d * 110]], 0, .01, [255, 185, 0]]; }).filter(Boolean);
  battle.ph = { ...ph, arrows: go }; battle.buildArrows();     // who is moving where, in big yellow arrows
  cam.setViewOffset(W, H, W * .17, 0, W, H); v = pose(seg, t); world.aperture = 0; world.expose(1, true); world.present(); cam.clearViewOffset(); battle.toys = false; current = null; ui.frame(world.renderer.domElement); ui.poster(cut, seg.poster.words); return v;
}

window.draw = async (s, i) => { // frame i of scene s
  const seg = job.scenes[s]; if (seg.poster) return poster(seg);
  await enter(seg); const t = i / FPS, n = exposures(seg, t), cut = Math.min(1, (t + 1 / FPS) / .25), out = Math.min(1, (seg.dur - t) / .25);
  world.fade = Math.min(seg.fadeIn ? smooth(cut) : 1, seg.fadeOut ? smooth(out) : 1); let v; for (let k = 0; k < n; k++) { const tk = Math.max(0, t + (k / n - .5 + .5 / n) * shutter / FPS); v = pose(seg, tk); world.expose(1 / n, k === 0); }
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
