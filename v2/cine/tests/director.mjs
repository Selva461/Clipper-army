// Prints the director's shot list for every scene of the jobs given on stdin, without drawing anything.
// Usage: node director.mjs <folder holding the engine> < jobs.json
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';

const { Battle } = await import(pathToFileURL(join(process.argv[2], 'battle.js')));
let text = ''; for await (const part of process.stdin) text += part;
const out = JSON.parse(text).map(job => {
  const b = Object.create(Battle.prototype);
  Object.assign(b, { job: job.battle, seed: job.battle.seed || 1, q: { density: 1 }, w: { w: job.w, h: job.h, shared: {} }, group: { add() {} } });
  b.buildUnits();
  return job.scenes.map(seg => {
    if (seg.kind === 'map' || seg.kind === 'chapter') return null;
    b.ph = b.job.phases[seg.phase]; b.introduce(seg);
    if (b.hero) return b.portraitPlan(b.hero.cues || [], seg.dur).map(s => ({ ...s, own: (b.hero.cues || []).some(c => c[0] <= s.t0 + .1 && c[1] > s.t0 + .1 && b.quoted(c[2])) }));
    return b.plan(seg).map(({ t0, t1, type, key, dirn }) => ({ t0, t1, type, key, dirn }));
  });
});
process.stdout.write(JSON.stringify(out));
