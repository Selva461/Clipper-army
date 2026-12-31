// The channel's still pictures, drawn by ../art.py: a square page is the profile picture, a wide one the YouTube banner.
import * as THREE from 'three';
import { person, sprint, sprintFeet, FACES } from './people.js';
import { mesh, TAU } from './kit.js';

const LIT = { lh: [.34, .7, .1], rh: [-.4, 1.3, .36], re: [-.7, -.8, 0], chest: [.06, 0, .04], head: [.04, 0, .06] };     // Appa has found a light left on

function burst(size, [x, y]) {                                    // rays that spread from behind the head
  const c = Object.assign(document.createElement('canvas'), { width: 2048, height: 2048 }), g = c.getContext('2d'), n = 28;
  g.fillStyle = '#ff7a00'; g.fillRect(0, 0, 2048, 2048); g.fillStyle = '#ffa800';
  for (let i = 0; i < n; i++) { g.beginPath(); g.moveTo(1024, 1024); g.arc(1024, 1024, 1500, i / n * TAU, (i + .5) / n * TAU); g.fill(); }
  const shine = g.createRadialGradient(1024, 1024, 0, 1024, 1024, 700); shine.addColorStop(0, 'rgba(255,250,190,.75)'); shine.addColorStop(1, 'rgba(255,250,215,0)'); g.fillStyle = shine; g.fillRect(0, 0, 2048, 2048);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace;
  const m = mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshBasicMaterial({ map, toneMapped: false }), [x, y, -2.5]); m.castShadow = m.receiveShadow = false; return m;
}

function title(ui, text, [x, y], size, color, edge) {
  ui.after.push(g => { g.save(); g.font = `800 ${size}px Anek`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.strokeStyle = edge; g.lineWidth = size * .2; g.strokeText(text, x, y + size * .05); g.strokeText(text, x, y); g.fillStyle = color; g.fillText(text, x, y); g.restore(); });
}

export default (S, ui) => {
  const square = ui.w === ui.h, appa = person('appa'), hero = square ? null : person('hero');
  S.scene.add(appa.root, burst(square ? 6 : 12, square ? [0, 1.6] : [0, 1.5])); if (hero) S.scene.add(hero.root);
  return () => {
    S.mood('DAY_BRIGHT', [0, 0, 0]); ui.dark = 0; ui.glow = .15;
    appa.pose(LIT).point('r').face('angry', square ? [0, 0] : [.8, 0]);
    if (square) { appa.at(0, 0, 0, .12); S.cam([0, 1.57, 5], [0, 1.62, 0], 12); return; }
    appa.at(-1.32, 0, 0, .45); hero.at(1.0, 0, 0, .75).pose(sprint(.25), sprintFeet(.25)).face('panicked', [-.9, 0]);
    S.cam([0, 1.5, 12], [0, 1.5, 0], 15.2);
    title(ui, 'அப்பா வராரு', [1262, 672], 122, '#e3170a', '#fff');
    title(ui, 'எல்லாம் உன் நல்லதுக்கு தான்!', [1262, 822], 56, '#fff', '#1a1210');
  };
};
