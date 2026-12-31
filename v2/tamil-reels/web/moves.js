// Timing helpers. Everything is a function of the film's time, so any frame can be drawn on its own.
import { clamp, smooth, mix } from './kit.js';
export { clamp, smooth, mix };
export const ramp = (t, a, b) => clamp((t - a) / (b - a));
export const ease = (t, a, b) => smooth(ramp(t, a, b));
export const outExpo = k => k >= 1 ? 1 : 1 - 2 ** (-10 * clamp(k));
export const inBack = k => { const x = clamp(k); return 2.7 * x * x * x - 1.7 * x * x; };
export const outBack = k => { const x = clamp(k) - 1; return 1 + 2.7 * x * x * x + 1.7 * x * x; };
export const pop = (t, at, d = .25) => t < at ? 0 : outBack((t - at) / d);
export const pulse = (t, at, d) => t < at || t > at + d ? 0 : Math.sin((t - at) / d * Math.PI);
export const decay = (t, at, d) => t < at ? 0 : Math.max(0, 1 - (t - at) / d) ** 2;
export const wob = (t, seed = 0) => Math.sin(t * 13.1 + seed * 7.7) * .5 + Math.sin(t * 23.7 + seed * 3.1) * .3 + Math.sin(t * 41.3 + seed) * .2;
// Hitstop: the picture freezes for `d` seconds after each hit, then catches up.
export const stop = (t, hits, d = 3 / 30) => { const h = hits.find(a => t >= a && t < a + d); return h ?? t; };
export const lerp3 = (a, b, k) => a.map((v, i) => mix(v, b[i], k));
