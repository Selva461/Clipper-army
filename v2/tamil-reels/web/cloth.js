// Skin, cloth and plaster. All get their grain from drawn textures; skin and cloth also catch a thin light round the edge.
import * as THREE from 'three';
import { rng } from './kit.js';

export const RIM = { value: new THREE.Color(0x000000) };              // set by each light mood
const canvas = (n, draw) => { const c = Object.assign(document.createElement('canvas'), { width: n, height: n }); draw(c.getContext('2d'), n); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; };

// Weave, and soft creases that run mostly downwards. Everything is drawn nine times so that the edges meet.
const creases = canvas(512, (g, n) => {
  const r = rng(77); g.fillStyle = '#808080'; g.fillRect(0, 0, n, n); g.filter = 'blur(9px)'; g.lineCap = 'round';
  for (let i = 0; i < 34; i++) { const x = r() * n, y = r() * n, dx = (r() - .5) * 150, dy = 60 + r() * 130, w = 7 + r() * 13, tint = i % 2 ? '255,255,255' : '0,0,0', a = .16 + r() * .2; for (const ox of [-n, 0, n]) for (const oy of [-n, 0, n]) { g.strokeStyle = `rgba(${tint},${a})`; g.lineWidth = w; g.beginPath(); g.moveTo(x + ox, y + oy); g.quadraticCurveTo(x + ox + dx * .2, y + oy + dy * .6, x + ox + dx, y + oy + dy); g.stroke(); } }
  g.filter = 'none'; for (let i = 0; i < n; i += 4) { g.fillStyle = `rgba(0,0,0,${.015 + r() * .02})`; g.fillRect(i, 0, 1.6, n); g.fillRect(0, i, n, 1.6); }
});
const patches = canvas(512, (g, n) => { const r = rng(31); g.fillStyle = '#fff'; g.fillRect(0, 0, n, n); g.filter = 'blur(26px)'; for (let i = 0; i < 26; i++) { const x = r() * n, y = r() * n, s = 26 + r() * 60, c = i % 3 ? '150,120,80' : '255,255,255', a = .05 + r() * .09; for (const ox of [-n, 0, n]) for (const oy of [-n, 0, n]) { g.fillStyle = `rgba(${c},${a})`; g.beginPath(); g.ellipse(x + ox, y + oy, s, s * .7, 0, 0, 7); g.fill(); } } g.filter = 'none'; }); patches.colorSpace = THREE.SRGBColorSpace;
const grit = canvas(256, (g, n) => { const r = rng(5), d = g.createImageData(n, n); for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = 118 + r() * 20; d.data[i + 3] = 255; } g.putImageData(d, 0, 0); });

// A thin light where the surface turns away from the camera, stronger from above; `blood` lets a little red through where light gives way to shade.
function edged(m, { rim = 1, blood = 0 } = {}) {
  m.onBeforeCompile = s => {
    s.uniforms.rimColor = RIM; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 rimColor;').replace('#include <opaque_fragment>', `
      float turned = 1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.); vec3 up = normalize((vec4(normal, 0.) * viewMatrix).xyz);
      outgoingLight += rimColor * pow(turned, 3.) * (.45 + .55 * up.y) * ${rim.toFixed(2)}; float lit = dot(outgoingLight, vec3(.4)); outgoingLight += diffuseColor.rgb * vec3(1., .22, .1) * ${blood.toFixed(2)} * smoothstep(0., .12, lit) * smoothstep(.5, .1, lit);
      #include <opaque_fragment>`);
  }; m.customProgramCacheKey = () => `edged${rim},${blood}`; return m;
}
export const skinOf = color => edged(new THREE.MeshPhysicalMaterial({ color, roughness: .52, clearcoat: .18, clearcoatRoughness: .45 }), { rim: .9, blood: .1 });
export const clothOf = (color, more = {}) => edged(new THREE.MeshStandardMaterial({ color, roughness: .92, bumpMap: creases, bumpScale: 5, ...more }), { rim: 1.1 });
export function plaster(color, roughness, w, h) { const map = patches.clone(), bump = grit.clone(); map.repeat.set(w / 2.4, h / 2.4); bump.repeat.set(w * 1.5, h * 1.5); return new THREE.MeshStandardMaterial({ color, roughness, map, bumpMap: bump, bumpScale: .6 }); }
