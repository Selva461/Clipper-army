// Prints the director's shot list for every scene of the jobs given on stdin, without drawing anything.
// Usage: node director.mjs <folder holding the engine> < jobs.json
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';

const engine = file => import(pathToFileURL(join(process.argv[2], file)));
const { Battle } = await engine('battle.js'), { Stage } = await engine('stage/stage.js');
let text = ''; for await (const part of process.stdin) text += part;
const jobs = JSON.parse(text), plans = {};
for (const seg of jobs.flatMap(job => job.scenes)) if (seg.stage) plans[seg.stage] ??= (await engine(`stage/${seg.stage}.js`)).default;
const out = jobs.map(job => {
  const b = Object.create(Battle.prototype);
  Object.assign(b, { job: job.battle, seed: job.battle.seed || 1, q: { density: 1 }, w: { w: job.w, h: job.h, shared: {} }, group: { add() {} } });
  b.buildUnits();
  return job.scenes.map(seg => {
    if (seg.kind === 'map' || seg.kind === 'chapter') return null;
    if (seg.kind === 'board') {
      const S = Object.assign(Object.create(Stage.prototype), { plan: plans[seg.stage], job: job.battle, land: () => 0 }); S.height = S.plan.height(S);
      const at = t => { const { from, to, focus } = S.camera(seg, t)[1], d = to.map((v, j) => v - from[j]), D = Math.hypot(...d); return { from, focus, look: d.map(v => v / D) }; };     // degrees the picture moves in one frame, by turning and by travelling
      const speed = t => { const a = at(t), b = at(t + 1 / 60); return (Math.hypot(...a.look.map((v, j) => v - b.look[j])) + Math.hypot(...a.from.map((v, j) => v - b.from[j])) / Math.max(4, a.focus)) * 2 * 180 / Math.PI; };
      return S.shotsOf(seg).map(({ t0, t1, fly, whip }, i) => ({ t0, t1, type: 'planned', key: `${seg.board} ${i}`, joined: !!(fly || whip), first: speed(t0 + .001), last: speed(t1 - 1 / 60 - .001), slowest: Math.min(...Array.from({ length: 20 }, (_, n) => speed(t0 + (t1 - t0 - .02) * (n + .5) / 20))) }));
    }
    b.ph = b.job.phases[seg.phase]; b.introduce(seg);
    if (b.hero) return b.portraitPlan(b.hero.cues || [], seg.dur).map(s => ({ ...s, own: (b.hero.cues || []).some(c => c[0] <= s.t0 + .1 && c[1] > s.t0 + .1 && b.quoted(c[2])) }));
    return b.plan(seg).map(({ t0, t1, type, key, dirn }) => ({ t0, t1, type, key, dirn }));
  });
});
process.stdout.write(JSON.stringify(out));
