// A battle in 3D, driven by the episode's own block states (the same data the old 2D diagram used).
// Every position is a pure function of the scene time, so frames can be rendered in any order or in parallel.
import * as THREE from 'three';
import { Crowd } from './figures.js';
import { clamp, lerp, smooth, hash, ribbon } from './world.js';
import { Props } from './props.js';

export const S = 0.22;                         // metres per diagram pixel (1920x1080 diagram = 422 x 238 m)
const wx = x => (x - 960) * S, wz = y => (y - 540) * S;
// riders and chariots turn along a curve once the way they go is more than BEND away from where they look: r = its radius in metres, s = seconds for the turn
const BEND = 1.2, CURVE = { horse: { r: 2.4, s: 1.3 }, elephant: { r: 3, s: 2.8 }, chariot: { r: 5.5, s: 2.6 } };
const LANE = 9;     // metres between two blocks of men who have stepped aside
const SPACING = { foot: [1.12, 1.4], horse: [2.3, 3.5], elephant: [7.2, 7], chariot: [6.4, 7] };
const CLEAR = { foot: 1, horse: 3.4, elephant: 7, chariot: 6 };     // how much room the camera needs, compared with a man on foot
const WADE = { foot: .85, horse: .95, elephant: 1.1, chariot: .6 };
// Nobody goes through anybody. Every body is a line from tail to head with a thickness; two that overlap step aside, the lighter one most of it; men make way for their own riders, unless those gallop past. [half length, half width]
const BODY = { foot: [.05, .36], horse: [.95, .5], elephant: [1.4, 1.2], chariot: [1.7, 1.1] }, WEIGHT = { foot: 1, horse: 8, elephant: 40, chariot: 12 }, CELL = 6;
export function apart(men) {
  for (const m of men) m.g = (m.side ? 2 : 0) + (m.kind === 'foot' ? 0 : 1);     // enemies, and riders among their own men on foot
  if (!men.some(m => m.g !== men[0].g)) return;
  for (let round = 0; round < 4; round++) {
    const grid = new Map(); for (const m of men) { const k = Math.floor(m.x / CELL) * 4096 + Math.floor(m.z / CELL); const cell = grid.get(k); if (cell) cell.push(m); else grid.set(k, [m]); m.dx = m.dz = 0; }
    for (const m of men) { if (m.g === 3) continue; const k = Math.floor(m.x / CELL) * 4096 + Math.floor(m.z / CELL), [ml, mw] = BODY[m.kind], ms = Math.sin(m.h), mc = Math.cos(m.h);
      for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const n of grid.get(k + i * 4096 + j) || []) { if (n.g <= m.g) continue;
        const [nl, nw] = BODY[n.kind], need = mw + nw; if (Math.abs(n.x - m.x) > need + ml + nl || Math.abs(n.z - m.z) > need + ml + nl) continue;
        const ns = Math.sin(n.h), nc = Math.cos(n.h); let a = 0, b = 0;     // the nearest points of the two lines
        for (let r = 0; r < 3; r++) { b = clamp((m.x + ms * a - n.x) * ns + (m.z + mc * a - n.z) * nc, -nl, nl); a = clamp((n.x + ns * b - m.x) * ms + (n.z + nc * b - m.z) * mc, -ml, ml); }
        let x = n.x + ns * b - m.x - ms * a, z = n.z + nc * b - m.z - mc * a, d = Math.hypot(x, z); if (d >= need) continue; if (d < .01) { x = n.x - m.x || .01; z = n.z - m.z; d = Math.hypot(x, z); }
        const heavy = m.side === n.side ? 0 : WEIGHT[m.kind] / (WEIGHT[m.kind] + WEIGHT[n.kind]), f = (need - d) / (d + .3) * (m.side === n.side ? clamp((7 - (n.sp || 0)) / 3) : 1); m.dx -= x * f * (1 - heavy); m.dz -= z * f * (1 - heavy); n.dx += x * f * heavy; n.dz += z * f * heavy; } }
    for (const m of men) { const L = Math.hypot(m.dx, m.dz), f = L > 1 ? 1 / L : 1; m.x += m.dx * f; m.z += m.dz * f; }
  }
}
const PALETTES = {
  dry:   { a: [.42, .315, .12], b: [.58, .43, .19], c: [.23, .29, .085], grass: [.40, .43, .12], hill: [.33, .335, .14], tree: [.07, .16, .04] },
  green: { a: [.24, .225, .085], b: [.43, .345, .19], c: [.145, .185, .055], grass: [.27, .31, .085], hill: [.235, .25, .115], tree: [.075, .12, .035] },
  mud:   { a: [.17, .125, .07], b: [.24, .175, .10], c: [.135, .15, .055], grass: [.20, .23, .075], hill: [.20, .22, .10], tree: [.075, .12, .035] },
  dust:  { a: [.50, .37, .215], b: [.60, .47, .30], c: [.40, .30, .16], grass: [.52, .42, .21], hill: [.47, .36, .235], tree: [.14, .14, .06] },
};
// value noise on the CPU for the ground shape
const vn = (x, y, s) => { const i = Math.floor(x), j = Math.floor(y), u = smooth(x - i), v = smooth(y - j); return lerp(lerp(hash(i, j, s), hash(i + 1, j, s), u), lerp(hash(i, j + 1, s), hash(i + 1, j + 1, s), u), v); };
const fbm = (x, y, s, o = 4) => { let a = 0, w = .5, f = 1; for (let k = 0; k < o; k++) { a += vn(x * f, y * f, s + k) * w; w *= .5; f *= 2.03; } return a; };

export class Battle {
  static palettes = PALETTES;
  constructor(world, job, quality) {
    this.w = world; this.job = job; this.q = quality; this.pal = PALETTES[job.ground || 'dry']; this.seed = job.seed || 1;
    this.scene = world.scene; this.group = new THREE.Group(); this.scene.add(this.group);
    this.buildGround(); this.buildUnits(); this.buildPlants(); this.buildDust(); this.buildMissiles();
    if (job.props) this.props = new Props(this, job.props, { S, wx, wz });
  }
  // ---------------------------------------------------------------- land
  riverX(z) { return wx(170) + 60 * S * Math.sin((z / S + 540) / 170); }
  height(x, z) {
    const r = Math.hypot(x * .82, z), far = smooth((r - 190) / 700);
    let h = (fbm(x * .021, z * .021, this.seed) - .47) * 3.0 * smooth((r - 20) / 260 + .28) + (vn(x * .16, z * .16, 9) - .5) * .16;
    if (far > 0) { const n = fbm(x * .0021 + 7, z * .0021, this.seed + 30, 5); h += far * (n * n * 330 - 26) * (this.job.hills ?? 1); }
    if (this.job.ridge) { const [top, foot, rise] = this.job.ridge; h += rise * smooth((wz(foot) - z) / (wz(foot) - wz(top))) * (1 - smooth((r - 170) / 160)); }     // the north side stands on a hill
    if (this.job.lake) { const d = z - wz(this.job.lake); h = lerp(h, -4.5, smooth((d + 4) / 30) * (1 - smooth((d - 420) / 260)) * (1 - smooth((Math.abs(x) - 620) / 260))); }     // the south shore, with hills on the far side
    if (this.job.river) { const d = Math.abs(x - this.riverX(clamp(z, -400, 400))); h -= 2.6 * smooth(1 - (d - 5) / 9); }
    return h;
  }
  // how deep somebody stands in a stream (0 on dry land, 1 in the middle of it); it only flows in the phases that have one
  wade(z) { const s = this.job.props?.stream?.find(q => !q.phases || q.phases.includes(this.phName)); if (!s) return 0; const a = wz(s.at[0]), b = wz(s.at[1]); return smooth(Math.min(z - a, b - z) / 5 + .2); }
  buildGround() {
    const mk = (size, n, hole) => {
      const g = new THREE.PlaneGeometry(size, size, n, n); g.rotateX(-Math.PI / 2); const p = g.attributes.position;
      for (let i = 0; i < p.count; i++) { let x = p.getX(i), z = p.getZ(i); if (hole) { const e = Math.max(Math.abs(x), Math.abs(z)) / (size / 2), k = this.warp ? this.warp(e) : Math.pow(e, 1.6); const f = k * size / 2 / Math.max(1, Math.max(Math.abs(x), Math.abs(z))); x *= f; z *= f; p.setX(i, x); p.setZ(i, z); } p.setY(i, this.height(x, z)); }
      g.computeVertexNormals(); return g;
    };
    const P = this.pal, u = this.gU = { tNoise: this.w.shared.tNoise, uTime: this.w.shared.uTime, cA: { value: new THREE.Vector3(...P.a) }, cB: { value: new THREE.Vector3(...P.b) }, cC: { value: new THREE.Vector3(...P.c) }, cH: { value: new THREE.Vector3(...P.hill) } };
    const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, envMapIntensity: .8 });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=position;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform sampler2D tNoise; uniform float uTime; uniform vec3 cA,cB,cC,cH;')
        .replace('#include <color_fragment>', `
          vec2 q=vW.xz; vec4 n0=texture2D(tNoise,q*.0021), n1=texture2D(tNoise,q*.0173+.3), n2=texture2D(tNoise,q*.093), n3=texture2D(tNoise,q*.41);
          float r=length(q*vec2(.62,1.)); float worn=1.-smoothstep(48.,150.,r+n1.r*60.);
          vec3 g=mix(cA,cC,smoothstep(.40,.68,n0.g*.55+n1.r*.45)); g=mix(g,cB,smoothstep(.46,.72,n1.g*.5+n2.r*.3+worn*.26));
          g*=.70+.42*n2.g*n3.r+.26*n3.g; g=mix(g,g*vec3(.62,.60,.58),smoothstep(.62,.80,n3.b)*.5);
          g=mix(g,cH*(.62+.75*n0.a*n1.g+.2*n1.b),smoothstep(230.,700.,length(q)));
          float cs=texture2D(tNoise,q*.0011+vec2(uTime*.0009,0.)).r; g*=mix(.66,1.05,smoothstep(.36,.60,cs)); // drifting cloud shadow
          diffuseColor.rgb=g;`)
        .replace('#include <normal_fragment_maps>', `
          { float e=.004; vec2 q2=vW.xz*.23, q3=vW.xz*.77; float fade=1./(1.+length(vViewPosition)*.02);
            vec2 b=vec2(texture2D(tNoise,q2+vec2(e,0.)).b-texture2D(tNoise,q2-vec2(e,0.)).b,texture2D(tNoise,q2+vec2(0.,e)).b-texture2D(tNoise,q2-vec2(0.,e)).b)*1.3
             +vec2(texture2D(tNoise,q3+vec2(e,0.)).g-texture2D(tNoise,q3-vec2(e,0.)).g,texture2D(tNoise,q3+vec2(0.,e)).g-texture2D(tNoise,q3-vec2(0.,e)).g)*2.4;
            normal=normalize(normal-(viewMatrix*vec4(b.x,0.,b.y,0.)).xyz*fade); }`);
    };
    const near = new THREE.Mesh(mk(9000, this.warp ? 480 : 300, true), m); near.receiveShadow = true; near.frustumCulled = false; this.group.add(near);
    if (this.job.river || this.job.lake) {
      const g = this.job.lake ? new THREE.PlaneGeometry(1800, 720, 1, 1) : new THREE.PlaneGeometry(60, 1400, 1, 1); g.rotateX(-Math.PI / 2);
      const wm = new THREE.MeshStandardMaterial({ color: new THREE.Color(.035, .075, .075), roughness: .08, metalness: 0, envMapIntensity: 1.5 });
      wm.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;');
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform sampler2D tNoise; uniform float uTime;')
          .replace('#include <normal_fragment_maps>', 'vec3 a=texture2D(tNoise,vW.xz*.045+vec2(0.,uTime*.012)).rgb, b=texture2D(tNoise,vW.xz*.11-vec2(uTime*.01,uTime*.018)).gbr; normal=normalize(normal+(viewMatrix*vec4((a.r+b.r-1.)*.22,0.,(a.g+b.g-1.)*.22,0.)).xyz);'); };
      const w = new THREE.Mesh(g, wm); w.position.set(this.job.lake ? 0 : wx(170), -1.35, this.job.lake ? wz(this.job.lake) + 355 : 0); w.receiveShadow = true; this.group.add(w);
    }
  }
  buildPlants() {
    // grass that follows the camera: blades wrap around it, heights come from a height texture
    const N = 512, R = 480, d = new Float32Array(N * N); for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) d[j * N + i] = this.height((i / (N - 1) - .5) * R, (j / (N - 1) - .5) * R);
    const tH = new THREE.DataTexture(d, N, N, THREE.RedFormat, THREE.FloatType); tH.minFilter = tH.magFilter = THREE.NearestFilter; tH.needsUpdate = true;
    const blade = [], idx = []; for (let k = 0; k < 5; k++) { const a = k * 2.4, l = .16 + .1 * hash(k, 3), c = Math.cos(a), s = Math.sin(a), b = blade.length / 4; const ox = c * .07, oz = s * .07;
      blade.push(ox - s * .016, 0, oz + c * .016, 0, ox + s * .016, 0, oz - c * .016, 0, ox + c * .05 - s * .009, l * .6, oz + s * .05 + c * .009, .6, ox + c * .05 + s * .009, l * .6, oz + s * .05 - c * .009, .6, ox + c * .13, l, oz + s * .13, 1); idx.push(b, b + 1, b + 2, b + 1, b + 3, b + 2, b + 2, b + 3, b + 4); }
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Float32Array(blade), 4), 3, 0)); g.setAttribute('aV', new THREE.InterleavedBufferAttribute(g.attributes.position.data, 1, 3)); g.setIndex(idx);
    const n = this.q.grass, off = new Float32Array(n * 4); for (let i = 0; i < n; i++) { off[i * 4] = hash(i, 1); off[i * 4 + 1] = hash(i, 2); off[i * 4 + 2] = hash(i, 3); off[i * 4 + 3] = hash(i, 4); }
    g.setAttribute('iO', new THREE.InstancedBufferAttribute(off, 4)); g.instanceCount = n;
    const u = this.grassU = { ...this.w.skyU, tH: { value: tH }, uC: { value: new THREE.Vector2() }, uR: { value: 46 }, cG: { value: new THREE.Vector3(...this.pal.grass) }, uAmb: { value: 1 } };
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: u,
      vertexShader: `attribute float aV; attribute vec4 iO; uniform sampler2D tH,tNoise; uniform vec2 uC; uniform float uR,uTime; varying float vV,vK,vP;
        void main(){ vec2 c=(fract(iO.xy-uC/(2.*uR))-.5)*2.*uR+uC; float dist=length(c-uC)/uR; float pn=texture2D(tNoise,c*.0173+.3).g*.5+texture2D(tNoise,c*.093).r*.3; float worn=1.-smoothstep(48.,150.,length(c*vec2(.62,1.)));
          float s=(.55+1.1*iO.z)*(1.-smoothstep(.7,1.,dist))*smoothstep(.62,.36,pn+worn*.20); if(abs(c.x)>238.||abs(c.y)>238.) s=0.; float a=iO.w*6.283; vec3 p=position*s; p.xz=mat2(cos(a),sin(a),-sin(a),cos(a))*p.xz; p.y*=1.+iO.w*.8;
          float w=sin(uTime*2.1+c.x*.35+c.y*.21)*.05+sin(uTime*4.7+c.x*1.3)*.018; p.x+=w*aV*aV*s; float h=texture2D(tH,c/${R.toFixed(1)}+.5).x; if(h<-1.2) s=0.; vV=aV; vK=iO.z; vP=pn; gl_Position=s<.05?vec4(2.,2.,2.,1.):projectionMatrix*viewMatrix*vec4(c.x+p.x,h+p.y-.01,c.y+p.z,1.); }`,
      fragmentShader: `varying float vV,vK,vP; uniform vec3 cG,uSunCol,uSkyCol,uHorCol; void main(){ vec3 c=cG*mix(vec3(.55,.52,.5),vec3(1.25,1.15,.95),vV)*(.75+.5*vK); gl_FragColor=vec4(c*(uSunCol*.215*(.5+.6*vV)+uHorCol*.30+uSkyCol*.25),1.); }` }));
    m.frustumCulled = false; this.group.add(m);
    // trees and shrubs beyond the fighting ground; stones on it
    const T = new THREE.IcosahedronGeometry(1, 2), tp = T.attributes.position; for (let i = 0; i < tp.count; i++) { const x = tp.getX(i), y = tp.getY(i), z = tp.getZ(i), k = .74 + .5 * vn(x * 2.6 + 9, y * 2.6 + z * 1.9 + 5, 77); tp.setXYZ(i, x * k, y * k * .82, z * k); } T.computeVertexNormals();
    const inst = (geo, col, count, place, rough = 1) => { const im = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color: new THREE.Color(...col), roughness: rough, envMapIntensity: .7 }), count), o = new THREE.Object3D(), c = new THREE.Color(); let k = 0; for (let i = 0; k < count && i < count * 6; i++) { const p = place(i); if (!p) continue; o.position.set(p[0], this.height(p[0], p[1]) + p[2], p[1]); o.scale.set(p[3], p[3] * p[4], p[3]); o.rotation.set(0, i * 1.7, 0); o.updateMatrix(); im.setMatrixAt(k, o.matrix); const v = .7 + .6 * hash(i, 8); im.setColorAt(k++, c.setRGB(v, v, v * .95)); } im.count = k; im.castShadow = im.receiveShadow = true; im.frustumCulled = false; this.group.add(im); };
    const spot = (i, s, r0, r1) => { const a = hash(i, s) * 6.283, r = r0 + (r1 - r0) * Math.pow(hash(i, s + 1), .8), x = Math.cos(a) * r * 1.25, z = Math.sin(a) * r; return fbm(x * .008, z * .008, 55) > .47 && !(this.job.river && Math.abs(x - this.riverX(clamp(z, -400, 400))) < 14) && !(this.job.lake && this.height(x, z) < -1) ? [x, z] : null; };
    const treeAt = i => { const p = spot(i, 11, 175, 900); return p && [...p, 0, 2.4 + 2.6 * hash(i, 5), 1]; };
    inst(T, this.pal.tree, 700, i => { const p = treeAt(i); return p && [p[0], p[1], p[3] * 1.05, p[3], .95]; });
    inst(new THREE.CylinderGeometry(.05, .11, 1.2, 5), [.12, .08, .045], 700, i => { const p = treeAt(i); return p && [p[0], p[1], p[3] * .3, p[3], 1]; });
    inst(T, this.pal.tree.map(v => v * 1.35), 500, i => { const p = spot(i, 21, 128, 420); return p && [...p, .15, .4 + .8 * hash(i, 6), .8]; });
    const St = new THREE.DodecahedronGeometry(1, 1), sp = St.attributes.position; for (let i = 0; i < sp.count; i++) { const k = .8 + .4 * vn(sp.getX(i) * 3 + 4, sp.getY(i) * 3 + sp.getZ(i) * 2 + 8, 3); sp.setXYZ(i, sp.getX(i) * k, sp.getY(i) * k * .6, sp.getZ(i) * k); } St.computeVertexNormals();
    inst(St, [.34, .29, .22], 420, i => this.job.lake && (hash(i, 32) - .5) * 420 > wz(this.job.lake) ? null : [(hash(i, 31) - .5) * 520, (hash(i, 32) - .5) * 420, .02, .06 + .5 * Math.pow(hash(i, 33), 5), 1]);
  }
  // ---------------------------------------------------------------- armies
  buildUnits() {
    const { job } = this, P = job.phases; this.units = []; this.lookN = {};
    const keys = [...new Set(Object.values(P).flatMap(p => Object.keys(p.a)))];
    for (const key of keys) {
      const name = job.units[key]; if (!name) continue;
      const look = job.looks[name], kind = look.mount || 'foot', leader = job.leaders?.[key], [sx, sy] = SPACING[kind];
      const best = Object.values(P).flatMap(p => [p.a[key], p.b[key]]).filter(s => s && s[4] > .02).sort((a, b) => b[2] * b[3] - a[2] * a[3])[0]; if (!best) continue;
      const cols = leader ? 1 : Math.max(1, Math.round(best[2] * S / sx)), rows = leader ? 1 : Math.max(1, Math.round(best[3] * S / sy)), n = cols * rows, sol = [];
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const i = r * cols + c; if (this.q.density < 1 && hash(i, 71) > this.q.density && !leader) continue;
        sol.push({ u: cols > 1 ? c / (cols - 1) : .5, v: rows > 1 ? r / (rows - 1) : .5, r: hash(i, key.length, key.charCodeAt(key.length - 1)), r2: hash(i, 7, key.charCodeAt(0)), r3: hash(i, 17, key.charCodeAt(0)), row: r, col: c }); }
      const std = !leader && kind === 'foot' && look.flag && cols > 8;
      this.units.push({ key, name, look, kind, side: job.sides[key], leader, cols, rows, sol, std, jx: sx * .26, jz: sy * .26, sx, sy });
      this.lookN[name] = (this.lookN[name] || 0) + sol.length;
      if (std) this.lookN[name + '+std'] = (this.lookN[name + '+std'] || 0) + 8;
    }
    for (const key of new Set(Object.values(P).flatMap(p => Object.keys(p.takes || {})))) { const u = this.units.find(v => v.key === key); if (u) { u.axe = u.name + '+axe'; this.lookN[u.axe] = (this.lookN[u.axe] || 0) + u.sol.length; } }
    for (const [n, k] of Object.entries(job.looks)) if (k.portrait) this.lookN[n] = 1;
    this.crowds = {};
    for (const [name, n] of Object.entries(this.lookN)) { const [base, s] = name.split('+'), look = job.looks[base]; this.crowds[name] = new Crowd(this.group, s ? { ...look, weapon: s === 'axe' ? 'axe' : 'standard', shield: null } : look, n * 2 + 64, this.w.shared); }
  }
  // a gold ring on the ground around each main character, as in a game, so the eye finds them in any crowd
  buildRings() {
    this.rings = this.units.filter(u => u.leader).map(u => { const m = new THREE.Mesh(new THREE.RingGeometry(.86, 1, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 1.5, .42), side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -40 })); m.visible = false; this.group.add(m); return { u, m }; });
  }
  // has this unit thrown away its bows and taken axes by now?
  axed(u) { return this.arms?.[u.key] <= this.w.shared.uTime.value - (this.seg?.clock || 0); }
  setPhase(name) { for (const c of Object.values(this.crowds || {})) c.pose?.set(0, 0, 0, 0); this.on = {}; this.downs = {}; this.arms = {}; this.ph = this.job.phases[name]; this.phName = name; this.bodies = this.collectBodies(name); this.buildArrows(); }
  // how far along its move a unit is. `on runs` in a battle file: it waits for that word, and then goes at full speed
  pace(unit, p) { const g = this.on?.[unit.key]; return g ? clamp((p * g.dur - g.t) / g.L) / 1.4 : p; }
  // the second at which the voice says one of these words
  moment(seg, words) { const r = new RegExp(`\\b(${words})\\b`, 'i'); for (const [a, b, text] of seg.cues || []) { const m = text.match(r); if (m) return a + (b - a) * m.index / text.length; } return null; }
  timing(seg) {
    this.on = {}; this.downs = {}; this.arms = {}; for (const [key, [, word]] of Object.entries(this.ph.takes || {})) this.arms[key] = word && !seg.hero ? this.moment(seg, word) ?? seg.dur * .3 : -1e9;
    if (seg.hero) return;
    for (const [key, word] of Object.entries(this.ph.on || {})) { const u = this.units.find(v => v.key === key), a = this.ph.a[key], b = this.ph.b[key]; if (!u || !a) continue;
      const go = Math.hypot(b[0] - a[0], b[1] - a[1]) * S, t = Math.min(this.moment(seg, word) ?? seg.dur * .3, seg.dur - 4.2), fast = go * 1.5 / (u.kind === 'foot' ? 4.5 : 12), left = Math.max(2.5, seg.dur + 1.5 - t), L = clamp(Math.min(fast * 1.6, left), Math.min(Math.max(fast, 2.5), left), left);     // still on the move when the picture changes
      this.on[key] = { t, L, dur: seg.dur, away: (b[1] - a[1]) * (u.side ? 1 : -1) > 40 }; }
    for (const key of this.ph.down || []) this.downs[key] = clamp(this.moment(seg, 'falls?|fell|dies|died|is killed') ?? seg.dur * .55, 1.2, Math.max(1.2, seg.dur - 2.2));
  }
  // where a unit's rectangle is at progress p
  rect(unit, ph, p) {
    const a = ph.a[unit.key], b = ph.b[unit.key]; if (!a) return null; const path = ph.paths?.[unit.key], k = smooth(this.pace(unit, p) * 1.4);
    let x = lerp(a[0], b[0], k), y = lerp(a[1], b[1], k);
    if (path) { const pts = [[a[0], a[1]], ...path, [b[0], b[1]]], L = pts.slice(1).map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1])), T = L.reduce((s, v) => s + v, 0) || 1; let d = k * T, i = 0; while (i < L.length - 1 && d > L[i]) d -= L[i++]; const f = clamp(d / (L[i] || 1)); x = lerp(pts[i][0], pts[i + 1][0], f); y = lerp(pts[i][1], pts[i + 1][1], f); }
    return { x: wx(x), z: wz(y), w: lerp(a[2], b[2], k) * S, h: lerp(a[3], b[3], k) * S, al: lerp(a[4], b[4], k), a: a[4], b: b[4] };
  }
  // one soldier at progress p: position, heading, speed, casualties. dur = seconds the phase lasts
  // how far a body turns away from where it faces to where it goes; someone who slowly backs off keeps facing the enemy
  turned(o, facing) {
    const d = Math.atan2(Math.sin(o.dir - facing), Math.cos(o.dir - facing)); if (Math.abs(d) > 2.5 && o.slow) return 0;
    if (!o.bend || Math.abs(d) < BEND) return d * clamp((o.sp - .25) / .7);
    return (Math.abs(d) > 2.2 && d * o.bend.side < 0 ? d + 2 * Math.PI * o.bend.side : d) * o.bend.k;     // animals and wheels turn along a curve, and do not turn back when they stop
  }
  // riders and chariots can't turn on the spot: whoever has to go back the way he came rides half a circle first. How far round he is after e seconds, and where that puts him
  bend(unit, dir, e) {
    const home = unit.side ? Math.PI : 0, d = Math.atan2(Math.sin(dir - home), Math.cos(dir - home)); if (Math.abs(d) < BEND) return null;
    const { r, s } = CURVE[unit.kind], side = Math.abs(d) > 2.2 ? (unit.side ? 1 : -1) : Math.sign(d), k = smooth(e / s), turn = (Math.abs(d) > 2.2 && d * side < 0 ? 2 * Math.PI - Math.abs(d) : Math.abs(d)) * k, back = 1 - smooth((e - s) / 5), f = Math.sin(turn) * r * back, l = (1 - Math.cos(turn)) * r * back * side;
    return { k, side, way: turn * r, x: Math.sin(home) * f + Math.cos(home) * l, z: Math.cos(home) * f - Math.sin(home) * l };
  }
  // where a main character's body is; a chariot's driver stands well behind the point the chariot turns around
  seat(u, o) {
    if (u.kind !== 'chariot') return [o.x, o.z];
    const home = u.side ? Math.PI : 0, h = home + this.turned(o, home); return [o.x - Math.sin(h) * 2.75, o.z - Math.cos(h) * 2.75];
  }
  soldier(unit, s, ph, p, dur, out) {
    const lag = (s.r * .9 + (unit.kind === 'foot' ? s.row * .035 : s.r2 * .8)) / dur, a = ph.a[unit.key], b = ph.b[unit.key], fade = b[4] < a[4], gone = ph.exit?.[unit.key];
    const ahead = !gone && (unit.kind === 'foot' || unit.kind === 'horse') && (b[1] - a[1]) * (unit.side ? -1 : 1) > 20;     // on his way at the enemy: a man on foot falls there, a rider turns back; only chariots and elephants run on through the lines
    const mode = gone || (Math.hypot(b[0] - a[0], b[1] - a[1]) > 160 && !ahead || unit.kind !== 'foot' ? 'rout' : 'die'), flow = ph.flows?.[unit.key];
    const down = this.downs?.[unit.key], late = p * dur - down, rush = this.on?.[unit.key], pace = rush ? rush.L * 1.4 : dur; if (late > 0) p = down / dur;
    let q = clamp(p * (1 + lag) - lag), fall = late > 0 ? 1 + clamp(late / 1.7) : 0, extra = 0;
    const present = Math.max(a[4], b[4]); out.on = unit.leader ? present > .05 : s.r3 < present + .001; if (!out.on) return out;
    if (fade && s.r3 >= b[4] && mode === 'die') { const at = clamp((.12 + .80 * s.r2) * .72); if (p > at) { fall = clamp((p - at) * dur / 1.35); q = clamp(at * (1 + lag) - lag); } }
    const pos = t => {
      const R = this.rect(unit, ph, t); let x = R.x + (s.u - .5) * R.w, z = R.z + (s.v - .5) * R.h;
      if (flow) { const f = flow[Math.floor(s.r3 * .999 * flow.length)], T = f.length - 1, k = smooth(t * 1.15) * T, i = Math.min(T - 1, Math.floor(k)), g = k - i; const x1 = lerp(f[i][0], f[i + 1][0], g), y1 = lerp(f[i][1], f[i + 1][1], g), m = clamp(k); x = lerp(x, wx(x1) + (s.r - .5) * 5, m * .97); z = lerp(z, wz(y1) + (s.v - .5) * R.h + (s.r2 - .5) * 34 * m, m); }
      if (a[4] < .05 && b[4] > .05) z += (unit.side ? 1 : -1) * (1 - smooth(t * dur / 6)) * (13 + 4 * s.r);     // arrivals march on from behind
      if (mode === 'rout' && fade && s.r3 >= b[4]) { const heavy = unit.kind === 'elephant', e = smooth((t - .25) / .75) * (heavy ? 30 : 95),     // an elephant is no racehorse
         dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1; const on = L > 20 && !ahead, ax = on ? dx / L : (R.x < 0 ? -.6 : .6), az = on ? dy / L : (unit.side ? 1 : -1); x += (ax + (s.r - .5) * (heavy ? .4 : .7)) * e; z += (az + (s.r2 - .5) * .5) * e; }
      const lane = ph.lanes?.[unit.key], open = ph.through?.[unit.key];     // men who step aside leave lanes, and what comes at them runs down those
      if (lane) { const g = LANE * smooth((t - .3) / .16), n = lane + 1, w = R.w / n, j = Math.min(lane, Math.floor(s.u * n)); x = R.x - R.w / 2 + j * w + (s.u * n - j) * (w - g * lane / n) + j * g * (1 - lane / n) ; }
      if (open) { const Q = this.rect(this.units.find(u => u.key === open), ph, t), n = ph.lanes[open], j = Math.min(n - 1, Math.floor(s.u * n)), w = (Q.w - n * LANE) / (n + 1); x = lerp(x, Q.x - Q.w / 2 + (j + 1) * w + (j + .5) * LANE + (s.r2 - .5) * 1.5, smooth((t - .1) / .3)); }
      return [x + (s.r - .5) * unit.jx, z + (s.r2 - .5) * unit.jz];
    };
    const p0 = pos(q), dt = .35 / dur, p1 = pos(Math.min(1, q + dt)), pm = q + dt > 1 ? pos(1 - dt) : p0, dx = p1[0] - pm[0], dz = p1[1] - pm[1], sp = fall ? 0 : q >= 1 ? 0 : Math.hypot(dx, dz) / .35;
    out.x = p0[0]; out.z = p0[1]; out.sp = sp; out.dir = Math.atan2(dx, dz); out.fall = fall; out.bend = null;
    const go = Math.hypot(b[0] - a[0], b[1] - a[1]) * S; out.slow = !flow && !(mode === 'rout' && fade && s.r3 >= b[4]) && go * 2.1 / pace < 2.2;     // at his fastest he only walks: a man who backs off
    if (unit.kind !== 'foot' && !out.slow && !fall && b[4] > .05 | fade && (go > 12 || flow || fade)) {
      const from = rush ? rush.t / dur : !flow && go < 12 ? .25 : 0, last = rush ? Math.min(.98 - .35 / dur, (rush.t + rush.L * .6) / dur) : from || flow ? .84 : .68, u = clamp(q, from + .02, last), a0 = pos(u), a1 = pos(u + dt), way = Math.atan2(a1[0] - a0[0], a1[1] - a0[1]), now = this.bend(unit, way, (q - from) * dur);
      if (now) { const soon = this.bend(unit, way, (q - from) * dur + .35) || now; out.dir = way; out.bend = now; out.x += now.x; out.z += now.z; out.sp = Math.max(sp, q >= 1 ? 0 : (soon.way - now.way) / .35); }
    }
    out.quick = (go * 2.1 + (flow || mode === 'rout' && fade ? unit.kind === 'elephant' ? 51 : 162 : 0)) / pace;     // his highest speed in this scene
    out.dist = (out.bend?.way || 0) + this.travel(unit, ph, q) + (a[4] < .05 ? smooth(q * dur / 6) * 15 : flow || mode === 'rout' && fade ? smooth(q * 1.2) * (unit.kind === 'elephant' ? 30 : 90) : 0); return out;
  }
  travel(unit, ph, q) { const a = ph.a[unit.key], b = ph.b[unit.key]; return (Math.hypot(b[0] - a[0], b[1] - a[1]) + Math.abs(b[2] - a[2]) * .4) * S * smooth(this.pace(unit, q) * 1.4); }
  collectBodies(name) { // everyone who fell in the scenes before this one stays on the field
    const list = [], o = {}; for (const h of this.job.phases[name].history || []) { const ph = this.job.phases[h]; for (const u of this.units) { const a = ph.a[u.key], b = ph.b[u.key]; if (!a || u.leader || b[4] >= a[4] - .02) continue; for (const s of u.sol) { this.soldier(u, s, ph, 1, 12, o); if (o.on && o.fall >= 1) list.push({ unit: u, s, x: o.x, z: o.z, h: s.r * 6.28 }); } } } return list;
  }
  update(p, t, dur, cam) {
    const ph = this.ph, o = {}, live = this.units.map(u => ({ u, R: this.rect(u, ph, p) })).filter(e => e.R && (!this.hero || !e.u.leader && e.u.side === (this.hero.f > 0 ? 0 : 1)) && Math.max(e.R.a, e.R.b) > .05), eng = []; this.live = live; this.w.shared.uTime.value = t;
    for (const c of Object.values(this.crowds)) c.begin(); this.rings ?? this.buildRings();
    const stars = this.stars = []; for (const A of live) if (A.u.leader) { this.soldier(A.u, A.u.sol[0], ph, p, dur, o); if (o.on && A.R.al > .1) stars.push({ u: A.u, x: o.x, z: o.z, at: this.seat(A.u, o), r: { foot: 1.5, chariot: 4.4, elephant: 3.8 }[A.u.kind] || 2.5 }); }
    for (const A of live) { A.foes = live.filter(B => B.u.side !== A.u.side && !B.u.leader && B.R.al > .12 && A.R.al > .12); A.gap = 1e9;
      for (const B of A.foes) { const gx = Math.max(0, Math.abs(A.R.x - B.R.x) - (A.R.w + B.R.w) / 2), gz = Math.max(0, Math.abs(A.R.z - B.R.z) - (A.R.h + B.R.h) / 2), g = Math.hypot(gx, gz); if (g < A.gap) { A.gap = g; A.foe = B; } } if (A.gap < 9 && !A.u.leader) eng.push(A); }
    for (const A of live) A.amid = !A.u.leader && live.some(B => B !== A && B.u.side === A.u.side && !B.u.leader && (B.u.kind === 'foot') !== (A.u.kind === 'foot') && B.R.al > .05 && Math.abs(A.R.x - B.R.x) < (A.R.w + B.R.w) / 2 + 3 && Math.abs(A.R.z - B.R.z) < (A.R.h + B.R.h) / 2 + 3);
    this.engaged = eng; const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z, fov = cam.fov / 35, act = [0, 0, 0, 0], ps = [0, 0, 0, 0], vr = [0, 0, 1, 0], dir = cam.getWorldDirection(new THREE.Vector3());
    const near2 = this.hero ? 0 : 5; const levelFor = (x, z, big) => { const dx = x - cx, dz = z - cz, d = Math.hypot(dx, cy, dz) * fov / big; if ((dx * dir.x + dz * dir.z - cy * dir.y) < -12) return 2; return d < this.q.near ? 0 : d < this.q.mid ? 1 : 2; };
    const clash = [];     // whoever is near enough to an enemy to run into him
    for (const A of live) {
      const u = A.u, crowd = this.crowds[u.axe && this.axed(u) ? u.axe : u.name], std = this.crowds[u.name + '+std'], big = { foot: 1, horse: 1.5, elephant: 2.6, chariot: 1.8 }[u.kind], home = u.side ? Math.PI : 0;
      let base = home; if (A.foe && A.gap < 60) { const dx = A.foe.R.x - A.R.x, dz = A.foe.R.z - A.R.z; base = Math.abs(dz) > Math.abs(dx) * .5 || A.gap > 20 ? (dz > 0 ? 0 : Math.PI) : Math.atan2(dx, dz); }
      for (const s of u.sol) {
        if (this.toys && !u.leader && (u.kind === 'foot' || u.kind === 'horse') && (s.row % 3 || s.col % 3)) continue;     // on a cover: few men, each big enough to see
        this.soldier(u, s, ph, p, dur, o); if (!o.on) continue; let { x, z } = o, fight = 0, head = base;
        if (!o.fall && !u.leader && A.gap < 10) for (const B of A.foes) { const nx = clamp(x, B.R.x - B.R.w / 2, B.R.x + B.R.w / 2), nz = clamp(z, B.R.z - B.R.h / 2, B.R.z + B.R.h / 2), d = Math.hypot(nx - x, nz - z), reach = A.gap + (u.kind === 'foot' ? 4.2 : 6);
          if (d < reach) { const k = clamp(1 - (d - A.gap) / (reach - A.gap)) * smooth((10 - A.gap) / 3), step = Math.max(0, A.gap / 2 - (u.kind === 'foot' ? .72 : 1.45)) * k, L = d || 1; x += (nx - x) / L * step + Math.sin(t * .9 + s.r * 40) * .18 * k; z += (nz - z) / L * step + Math.sin(t * 1.3 + s.r2 * 40) * .25 * k; fight = Math.max(fight, clamp(k * 1.5)); head = Math.atan2(nx - x, nz - z) + (s.r2 - .5) * .5; } }
        if (!u.leader && !o.fall) for (const s1 of stars) { const dx = x - s1.x, dz = z - s1.z, d = Math.hypot(dx, dz); if (d < s1.r) { const f = s1.r / (d || .01); x = s1.x + (dx || .01) * f; z = s1.z + dz * f; } }     // room around a main character
        if (!u.leader && !o.fall && this.closeUp) { // nobody walks between the camera and the main character it looks at: they step aside, evenly
          const [sx, sz] = this.closeUp, cx = cam.position.x - sx, cz = cam.position.z - sz, L = Math.hypot(cx, cz) || 1, nx = cx / L, nz = cz / L, along = (x - sx) * nx + (z - sz) * nz, off = (x - sx) * nz - (z - sz) * nx, w = 2.1 * smooth(clamp((along + 1) / 2)) * smooth(clamp((L + 5 - along) / 3)), far = Math.abs(off);
          if (w > 0 && far < 3 * w) { const add = (w - far / 3) * (off < 0 ? -1 : 1); x += nz * add; z -= nx * add; }
        }
        const mv = clamp((o.sp - .25) / .7); let h = head + this.turned(o, head) * (fight ? .3 : 1); h += (s.r - .5) * .16;
        // whoever covers much ground in a short scene takes longer steps, not a blur of quick ones
        const stride = u.kind === 'foot' ? .78 : u.kind === 'elephant' ? 1.5 : 1.35, run = u.kind === 'foot' ? clamp((o.sp - 2.6) / 3) : clamp((o.sp - 4) / 6), gait = mv * (1 + .6 * run);
        ps[0] = x; ps[1] = this.height(x, z) - this.wade(z) * WADE[u.kind]; ps[2] = z; ps[3] = h; act[0] = o.dist / stride / Math.max(1, o.quick / { foot: 6, horse: 10, chariot: 10, elephant: 5 }[u.kind]) * Math.PI * (1 - .35 * run) + s.r * (u.kind === 'foot' ? 3.6 : 6.3); act[1] = gait; act[2] = u.kind === 'elephant' ? (A.gap < 40 && s.r > .4 ? .7 : 0) : fight; act[3] = o.fall;
        if ((x - cx) ** 2 + (z - cz) ** 2 < near2 * CLEAR[u.kind] && cy - ps[1] < 3 + (u.kind === 'foot' ? 0 : 1)) continue;     // nobody stands on the camera
        vr[0] = s.r; vr[1] = s.r2; vr[2] = u.leader ? (this.wideNow ? 4.2 : 1.3) : this.toys ? { foot: 3.1, horse: 3.0, elephant: 2.6, chariot: 2.2 }[u.kind] : (.9 + .19 * s.r2) * (this.wideNow ? { foot: 1.2, horse: 1.35, elephant: 2.1, chariot: 1.6 }[u.kind] : 1);     // from high above, the important things are drawn larger, as on any good map
         vr[3] = u.look.weapon === 'sarissa' ? (s.row < 5 && A.gap < 30 ? 1 : 0) : u.look.weapon === 'spear' ? Math.max(fight, s.row < 2 && A.gap < 22 ? .8 : 0) : u.look.weapon === 'javelin' ? fight * .6 : 0;
        const front = base === 0 ? u.rows - 1 : 0, bearer = u.std && s.row === front && s.col % 14 === 7 && !o.fall; const c = bearer ? std : crowd; if ((A.gap < 16 || A.amid) && !u.leader && !o.fall) clash.push({ x, z, dx: 0, dz: 0, h, side: u.side, kind: u.kind, sp: o.sp, c, big, act: [...act], vr: [...vr] }); else c.put(levelFor(x, z, big), ps, act, vr);
      }
    }
    apart(clash); for (const m of clash) { ps[0] = m.x; ps[1] = this.height(m.x, m.z) - this.wade(m.z) * WADE[m.kind]; ps[2] = m.z; ps[3] = m.h; if ((m.x - cx) ** 2 + (m.z - cz) ** 2 >= near2 * CLEAR[m.kind] || cy - ps[1] >= 4) m.c.put(levelFor(m.x, m.z, m.big), ps, m.act, m.vr); }
    const up = this.hero ? null : this.spirit(this.seg, t - this.seg.clock); for (const { u } of live) if (!u.leader) for (const n of [u.name, u.axe]) if (n) this.crowds[n].cheer.value = up && (up.side === undefined || up.side === u.side) ? up.k : 0;
    if (!this.hero) for (const { u } of live) if (u.leader) { const c = this.crowds[u.name], s = t - this.seg.clock, fallen = s > this.downs?.[u.key], q = stars.find(v => v.u === u), beat = Math.pow(Math.max(0, Math.sin(s * 1.25 + u.key.length)), 3), loud = up || eng.some(A => A.u.side === u.side) ? 1 : 0; // he turns, points and calls out to his men
      c.pose.set(fallen ? this.shots?.find(v => v.key === u.key && v.t0 <= this.downs[u.key] && v.t1 > this.downs[u.key])?.dirn * (u.side ? -1 : 1) || 1 : 0, fallen || !q ? 0 : beat * (.35 + 1.1 * loud), fallen ? 0 : Math.pow(Math.max(0, Math.sin(s * .8 + 2)), 5) * .8, .3 * beat); c.feel.set(loud ? 0 : -.4, 0, fallen ? 0 : 1); }
    if (this.hero) { const h = this.hero, c = this.crowds[h.hero + ' portrait'], blow = h.blow === null ? 9 : t - h.clock - h.blow, hurt = blow > 0 && blow < 1.6 ? Math.pow(1 - blow / 1.6, 2) * smooth(blow / .08) : 0; c.pose.set(...this.act(t - h.clock)); c.feel.set(...this.feeling(t - h.clock), 1); c.put(0, [h.x, this.height(h.x, h.z), h.z - h.f * .22 * hurt, h.dir + .12 * Math.sin(t * .5) - .5 * hurt], [0, 0, 0, 0], [.52, .5, 1.12, 0]);
      if (hurt) { c.pose.w = -2.2 * hurt; c.feel.set(-.75, 1.2, 1); }
      if (blow > -2.6 && blow < 2.2) { const foe = this.units.find(u => u.side !== (h.f > 0 ? 0 : 1) && u.kind === 'foot' && !u.leader), away = smooth((blow - .7) / 1.4) * 2.4 + smooth((-blow - .5) / 1.8) * 3, X = h.x - h.f * (1.3 + away), Z = h.z + h.f * .3, lift = smooth((blow + 1.3) / .7) * (1 - smooth((blow + .14) / .16));     // somebody steps up, strikes, and goes back
        if (foe) { const q = this.crowds[foe.name]; q.pose.y = 3.8 * lift - .9 * smooth((blow + .1) / .1) * (1 - smooth((blow - .3) / .5)); q.put(0, [X, this.height(X, Z), Z, Math.atan2(h.x - X, h.z - Z)], [away * 4, Math.min(1, away * .8), 0, 0], [.31, .5, 1.08, 0]); } } }
    for (const { u, m } of this.rings) { const q = !this.hero && stars.find(v => v.u === u); m.visible = !!q && !(t - this.seg.clock > this.downs?.[u.key]); if (!m.visible) continue; const k = (this.wideNow ? 5.2 : { foot: 1.15, chariot: 3.6, elephant: 3.0 }[u.kind] || 2.0) * (1 + .04 * Math.sin(t * 3)); m.position.set(q.x, this.height(q.x, q.z) + (this.wideNow ? .5 : .09), q.z); m.scale.setScalar(k); }
    for (const b of this.bodies) { ps[0] = b.x; ps[1] = this.height(b.x, b.z); ps[2] = b.z; ps[3] = b.h; act[0] = b.s.r * 6; act[1] = 0; act[2] = 0; act[3] = 1; vr[0] = b.s.r; vr[1] = b.s.r2; vr[2] = 1; vr[3] = 0; this.crowds[b.unit.name].put(Math.max(1, levelFor(b.x, b.z, 1)), ps, act, vr); }
    for (const c of Object.values(this.crowds)) c.end();
    this.updateDust(p, t, dur, cam); this.updateMissiles(t); this.grassU.uC.value.set(cx + dir.x * 34, cz + dir.z * 34);
    for (const a of this.arrows) { a.mesh.userData.u.uHead.value = smooth((p - a.p0) / Math.max(1e-6, a.p1 - a.p0)); a.mesh.userData.u.uTime.value = t; a.mesh.userData.u.uA.value = this.arrowA ?? 1; a.mesh.visible = (this.arrowA ?? 1) > .01 && p > a.p0; }
  }
  buildArrows() {
    for (const a of this.arrows || []) { this.group.remove(a.mesh); a.mesh.geometry.dispose(); a.mesh.material.dispose(); }
    this.arrows = (this.ph.arrows || []).map(([pts, p0, p1, c]) => { const col = c[0] > 200 && c[1] > 200 ? [1.15, 1.0, .72] : [Math.pow(c[0] / 255, 2.2) * 2.2 + .02, Math.pow(c[1] / 255, 2.2) * 2.2 + .02, Math.pow(c[2] / 255, 2.2) * 2.2 + .02]; const mesh = ribbon(pts.map(q => [wx(q[0]), wz(q[1])]), this.toys ? 8.5 : 5.4, 0xffffff, (x, z) => this.height(x, z), 2.3); mesh.userData.u.uCol.value.setRGB(...col); this.group.add(mesh); return { mesh, p0, p1 }; });
  }
  // ---------------------------------------------------------------- dust and missiles
  buildDust() {
    const n = this.dustN = this.q.dust, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    this.dP = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4).setUsage(THREE.DynamicDrawUsage); this.dQ = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4).setUsage(THREE.DynamicDrawUsage); g.setAttribute('iP', this.dP); g.setAttribute('iQ', this.dQ); this.dG = g;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...this.w.skyU, cD: { value: new THREE.Vector3(...this.pal.b) } },
      vertexShader: 'attribute vec4 iP,iQ; varying vec2 vU; varying vec4 vQ; varying vec3 vV; varying float vH; void main(){ vU=position.xy; vQ=iQ; vec4 c=viewMatrix*vec4(iP.xyz,1.); float a=iQ.y*6.28+iQ.z*.4; vec2 q=mat2(cos(a),sin(a),-sin(a),cos(a))*position.xy; c.xy+=q*iP.w*vec2(1.25,.8); vec3 wp=(inverse(viewMatrix)*c).xyz; vH=wp.y-iQ.w; vV=wp-cameraPosition; gl_Position=projectionMatrix*c; }',
      fragmentShader: `varying vec2 vU; varying vec4 vQ; varying vec3 vV; varying float vH; uniform sampler2D tNoise; uniform vec3 cD,uSunCol,uHorCol,uSkyCol,uSunDir; void main(){ float r=length(vU); if(r>1.) discard; vec2 q=vU*.10+vQ.yz*vec2(3.1,.7); float n=texture2D(tNoise,q).g*.6+texture2D(tNoise,q*2.3).b*.4; float a=smoothstep(1.,.15,r+(.5-n)*.9)*vQ.x;
        float back=pow(max(dot(normalize(vV),uSunDir),0.),5.); vec3 c=(cD*1.25+.10)*(uSunCol*(.17+.30*back)*(.65+.7*n)+uHorCol*.42+uSkyCol*.12); gl_FragColor=vec4(c,a*smoothstep(3.,13.,length(vV))*smoothstep(-.05,1.3,vH)); }` }));
    m.frustumCulled = false; m.renderOrder = 8; this.group.add(m); this.dust = m;
  }
  // the places where the two sides are fighting right now, each once
  fights() {
    const out = []; for (const A of this.engaged || []) { if (A.u.side) continue; for (const B of A.foes) { const dx = Math.abs(A.R.x - B.R.x) - (A.R.w + B.R.w) / 2, dz = Math.abs(A.R.z - B.R.z) - (A.R.h + B.R.h) / 2; if (Math.hypot(Math.max(0, dx), Math.max(0, dz)) > 9) continue;
      const mid = (a, wa, b, wb) => (Math.max(a - wa / 2, b - wb / 2) + Math.min(a + wa / 2, b + wb / 2)) / 2, q = [mid(A.R.x, A.R.w, B.R.x, B.R.w), mid(A.R.z, A.R.h, B.R.z, B.R.h)]; if (!out.some(o => Math.hypot(o[0] - q[0], o[1] - q[1]) < 26)) out.push(q); } }
    return out.slice(0, 5);
  }
  updateDust(p, t, dur, cam) {
    const src = []; for (const A of this.live) { if (A.u.leader) continue; const v = Math.abs(this.travel(A.u, this.ph, Math.min(1, p + .5 / dur)) - this.travel(A.u, this.ph, Math.max(0, p - .5 / dur))) + (A.R.a < .05 && p < .6 ? 2 : 0) + (this.ph.flows?.[A.u.key] && p < .85 ? 7 : 0); const w = A.u.kind === 'foot' ? .5 : 2.6; if (v > .3) src.push({ A, k: Math.min(9, v) * w * Math.sqrt(A.R.w * Math.max(4, A.R.h)) * .06, mv: v }); if (A.gap < 9) src.push({ A, k: .035 * A.R.w, clash: true }); }
    const tot = src.reduce((s, e) => s + e.k, 0), P = this.dP.array, Q = this.dQ.array, n = this.dustN, share = Math.min(1, tot / 26); const o = {}; let i = 0;
    for (const e of src) { const m = Math.floor(n * share * e.k / (tot || 1)), sol = e.A.u.sol; for (let j = 0; j < m && i < n; j++) { const life = 3.2 + 2.4 * hash(j, 41), off = hash(j, 42) * life, c = Math.floor((t + off) / life), a = ((t + off) % life) / life, s = sol[Math.floor(hash(j, c, 43) * sol.length)], born = clamp(p - a * life / dur); this.soldier(e.A.u, s, this.ph, born, dur, o); if (!o.on || this.wade(o.z) > .1) continue; let { x, z } = o; if (e.clash) { z = e.A.foe.R.z > e.A.R.z ? e.A.R.z + e.A.R.h / 2 + e.A.gap / 2 : e.A.R.z - e.A.R.h / 2 - e.A.gap / 2; if (e.A.foe.R.w < e.A.R.w) x = e.A.foe.R.x + (hash(j, c, 9) - .5) * e.A.foe.R.w; }
        const g = this.height(x, z), sz = lerp(e.clash ? .8 : 1.1, e.clash ? 3 : 4.4, Math.sqrt(a)) * (.7 + .6 * hash(j, 44)); P[i * 4] = x + a * 2.6 + (hash(j, c, 45) - .5) * 3; P[i * 4 + 1] = g + .3 + a * (1.1 + sz * .28); P[i * 4 + 2] = z + (hash(j, c, 46) - .5) * 3; P[i * 4 + 3] = sz; Q[i * 4] = Math.min(1, a * 6) * Math.pow(1 - a, 1.5) * (e.clash ? .17 : clamp(.10 + e.mv * .022, 0, .30)); Q[i * 4 + 1] = hash(j, c, 47); Q[i * 4 + 2] = a; Q[i * 4 + 3] = g; i++; } }
    this.dG.instanceCount = i; this.dP.needsUpdate = this.dQ.needsUpdate = true;
  }
  buildMissiles() { const g = new THREE.CylinderGeometry(.014, .014, 1.5, 4); g.rotateX(Math.PI / 2); this.mis = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ color: 0x4a3018, roughness: .8 }), 260); this.mis.frustumCulled = false; this.mis.castShadow = true; this.mis.count = 0; this.group.add(this.mis); this.mo = new THREE.Object3D(); }
  updateMissiles(t) { let n = 0; const o = this.mo; for (const A of this.live) { if (A.u.look.weapon !== 'javelin' || A.gap > 60 || A.gap < 1 || !A.foe) continue; const B = A.foe.R, R = A.R; for (let j = 0; j < 34 && n < 260; j++) { const L = 1.35, per = 2.6 + 1.4 * hash(j, 61), T = t + hash(j, 62) * per, c = Math.floor(T / per), a = (T % per) / L; if (a > 1) continue; const x0 = R.x + (hash(j, c, 63) - .5) * R.w, z0 = R.z + (hash(j, c, 64) - .5) * R.h, x1 = clamp(x0, B.x - B.w / 2, B.x + B.w / 2) + (hash(j, c, 65) - .5) * 6, z1 = B.z + (hash(j, c, 66) - .5) * B.h, D = Math.hypot(x1 - x0, z1 - z0); if (D > 75) continue; const at = k => [lerp(x0, x1, k), 1.9 * (1 - k) + D * .30 * 4 * k * (1 - k) * .5 + .3, lerp(z0, z1, k)], p = at(a), q = at(Math.min(1.02, a + .02)); o.position.set(p[0], p[1] + this.height(p[0], p[2]), p[2]); o.lookAt(q[0], q[1] + this.height(p[0], p[2]), q[2]); o.updateMatrix(); this.mis.setMatrixAt(n++, o.matrix); } } this.mis.count = n; this.mis.instanceMatrix.needsUpdate = true; }

  // ---------------------------------------------------------------- the director: which shot, when, on whom
  plan(seg) {
    this.seg = seg; this.timing(seg);
    const { cues, dur } = seg, ph = this.ph, A = this.job.alias || {}, tall = this.w.h > this.w.w, R = (k, p) => this.rect(this.units.find(u => u.key === k), ph, p);
    const strong = this.units.filter(u => ph.a[u.key] && Math.max(ph.a[u.key][4], ph.b[u.key][4]) > .1 && !u.leader), movers = strong.map(u => { const a = ph.a[u.key], b = ph.b[u.key]; return [u, Math.hypot(b[0] - a[0], b[1] - a[1]) + (ph.flows?.[u.key] ? 500 : 0) + Math.abs(b[4] - a[4]) * 90]; }).sort((a, b) => b[1] - a[1]);
    const acting = movers.filter(m => m[1] > 20), show = (acting.length > 1 ? acting : movers).slice(0, 3);     // when the voice names nobody: those who do something, not a line that waits far away
    // cut points: sentence starts, and parts of long sentences. On a phone the cutting is quicker, and the plan from above is a glance before the camera comes down to the men
    const { part, least, look } = tall ? { part: 3, least: 1.7, look: 2.6 } : { part: 5, least: 2.6, look: 4.2 };
    const cuts = [0]; for (const c of cues) { const n = Math.max(1, Math.round((c[1] - c[0]) / part)); for (let k = 0; k < n; k++) { const t = c[0] + (c[1] - c[0]) * k / n; if (t - cuts[cuts.length - 1] > least && dur - t > least - .4) cuts.push(t); } }
    // every headline starts on its own cut, so the words and the picture change together
    const beats = seg.beats || [], tops = beats.filter(b => b.top);
    for (const b of beats) {
      if (b.t0 < .5 || dur - b.t0 < 1.2) continue;
      const near = cuts.findIndex((c, i) => i > 0 && Math.abs(c - b.t0) < 1.6); if (near > 0) cuts[near] = b.t0; else cuts.push(b.t0);
      cuts.sort((a, b) => a - b);
    }
    for (const b of beats.filter(b => b.top || b.near)) for (let i = cuts.length - 1; i > 0; i--) if (cuts[i] > b.t0 + .01 && cuts[i] < b.t0 + look && !beats.some(q => Math.abs(q.t0 - cuts[i]) < .01)) cuts.splice(i, 1);     // time to take the plan in
    if (tall) this.noLinger(cuts, dur, look, seg.end ? 6.4 : 5); else this.noLinger(cuts, dur, look, 7, 6.5);
    // who the voice is talking about between two moments; a name that only comes up near the end of a shot belongs to the next one
    const present = this.units.filter(u => u.leader && ph.a[u.key] && Math.max(ph.a[u.key][4], ph.b[u.key][4]) > .1), known = strong.concat(present), names = []; for (const [t0, t1, text] of cues) { const low = text.toLowerCase(), taken = []; for (const word of Object.keys(A).sort((a, b) => b.length - a.length)) for (const m of low.matchAll(new RegExp('\\b' + word, 'g'))) { const [key, group] = A[word].split('#'); if (taken.some(([a, b]) => m.index < b && m.index + word.length > a) || !known.some(u => u.key === key) || (group && !ph.flows?.[key])) continue; taken.push([m.index, m.index + word.length]); names.push([t0 + (t1 - t0) * m.index / low.length, A[word]]); } } names.sort((a, b) => a[0] - b[0]);
    if (seg.first && present.length && /^[^.?!]*\bthis man\b/i.test(cues[0]?.[2] || '')) { const far = u => Math.hypot(ph.b[u.key][0] - ph.a[u.key][0], ph.b[u.key][1] - ph.a[u.key][1]); names.unshift([.1, [...present].sort((a, b) => far(b) - far(a))[0].key]); }     // a film that opens with "this man" opens on the one who goes somewhere
    // a main character flees: once he has turned round, he comes straight at the camera
    for (const [key, g] of Object.entries(this.on)) if (g.away && present.some(u => u.key === key) && dur - g.t > 3) { const c = g.t + .9; for (let i = cuts.length - 1; i > 0; i--) if (Math.abs(cuts[i] - c) < 1.6 && !beats.some(b => Math.abs(b.t0 - cuts[i]) < .01)) cuts.splice(i, 1); cuts.push(c); cuts.sort((a, b) => a - b); names.push([c + .15, key]); names.sort((a, b) => a[0] - b[0]); }
    // a main character falls: the picture is on them just before, and stays
    for (const [key, t] of Object.entries(this.downs)) { const c = Math.max(0, t - 1.5); for (let i = cuts.length - 1; i > 0; i--) if (cuts[i] > c - 1.2 && cuts[i] < t + 2.4) cuts.splice(i, 1); if (c > .5) cuts.push(c); if (dur - t > 4) cuts.push(t + 2.6); cuts.sort((a, b) => a - b); for (let i = names.length - 1; i >= 0; i--) if (names[i][0] > c - .4 && names[i][0] < t + 2.2) names.splice(i, 1); names.push([c + .15, key]); names.sort((a, b) => a[0] - b[0]); }
    // the moment the voice says a main character's name, the picture cuts to them, unless a plan is being shown from above
    for (const [n, word] of names) {
      const t = n - .15, i = cuts.findLastIndex(c => c <= t), next = cuts[i + 1] ?? dur; if (!present.some(u => u.key === word) || tops.some(b => t > b.t0 - .5 && t < b.t0 + look) || t - cuts[i] < 1.4) continue;
      if (next - t > 1.6) cuts.splice(i + 1, 0, t); else if (cuts[i + 1] && !beats.some(b => Math.abs(b.t0 - next) < .01)) cuts[i + 1] = t;
    }
    // the stakes or the wall the headline is about, close, with the men behind it out of focus
    const { wall = [], stakes = [] } = this.job.props || {}, sight = [...wall, ...stakes].findLast(s => !s.phases || s.phases.includes(seg.phase));
    this.names = names; const said = (t0, t1) => names.find(([t]) => t >= t0 - .4 && t < t0 + (t1 - t0) * .6)?.[1] ?? null;
    for (let i = 1; i < cuts.length; i++) cuts[i] = (Math.round(cuts[i] * this.job.fps) - .5) / this.job.fps;     // a cut falls between two frames, never inside the blur of one
    let subject = null; const opening = seg.first || (tall && !!seg.hook);     // a film opens on people, never on a plan
    const shots = []; let lastWide = -9; const id = hash(seg.index, 5, this.seed);
    cuts.forEach((t0, i) => {
      const t1 = cuts[i + 1] ?? dur, pm = (t0 + t1) / 2 / dur, [heard, grp] = (subject = said(t0, t1) || subject || names.find(([t]) => t >= t0 && t < t1)?.[1] || '').split('#'), key = heard || show[i % Math.max(1, show.length)]?.[0].key, goes = (seg.first || tall && !!seg.hook) && i === 0 && !present.some(v => v.key === key) ? (heard && movers.find(m => m[0].key === heard && m[1] > 60)) || (tall && heard ? null : movers[0]) : null, rush = goes?.[1] > 60 ? goes[0] : null, u = rush || this.units.find(v => v.key === key) || strong[0], r = R(u.key, pm), el = this.live0(pm).filter(e => e.gap < (tall ? 6 : 9));     // a narrow picture of two lines still far apart is a picture of grass
      // a close-up of the fight only when the ones being talked about are in it; elephants and chariots always get their own picture
      const mine = u.leader ? [] : el.filter(e => e.u.key === u.key || e.foe.u.key === u.key), brawl = !(heard && (u.kind === 'elephant' || u.kind === 'chariot')) && (!heard || mine.length > 0), pick = heard && mine.length ? mine : el;
      if (sight && beats.some(b => b.near && t0 >= b.t0 - .5 && t0 < b.t0 + 1)) { shots.push({ t0, t1, type: 'near', key: u.key, heard: null, i, dirn: hash(i, seg.index, 3) > .5 ? 1 : -1, grp: null, fight: null, sight }); return; }
      let type; const fighting = el.length > 0, moving = movers[0] && movers[0][1] > 60 && pm < .72, above = tops.find(b => t0 >= b.t0 - .5 && t0 < b.t0 + 1), wideDue = tops.length ? !!above : i === 0 ? !seg.first && !heard : i === 1 ? lastWide < 0 : i - lastWide >= 4;
      if (above && !(opening && tall && i === 0)) type = 'tactic'; else if (u.leader) type = 'star'; else if (opening && i === 0) type = fighting ? 'clash' : rush ? 'chase' : 'front';     // a film opens on somebody who is on the move, not on a line that waits
      else if (wideDue) type = 'tactic';
      else if (fighting && brawl && (i + (id > .5 ? 1 : 0)) % 2) type = 'clash'; else if (moving && r.al > .1 && (u.kind !== 'foot' || i % 2)) type = 'chase'; else type = (u.kind === 'elephant' || u.kind === 'chariot' ? ['front', 'hero', 'chase', 'hero'] : ['front', 'hero', 'front', 'over'])[(i + Math.floor(id * 4)) % 4];
      if (type === 'front' && u.kind === 'foot' && el.some(e => e.u.key === u.key || e.foe.u.key === u.key)) type = 'over';     // no slow walk along men who are fighting
      // two pictures in a row of the same person: one longer shot, or the other side of them, but never a jump
      const last = shots[shots.length - 1], again = type === 'star' && last?.type === 'star' && last.key === u.key; if (again && t1 - last.t0 < 5) { last.t1 = t1; last.heard ??= heard; return; }
      // the third picture of the same person: what his own men are doing, and the next time he is seen from another place
      const look3 = type === 'star' ? shots.filter(q => q.type === 'star' && q.key === u.key).length : 0, two = shots.slice(-2), men = type === 'star' && !(this.on?.[u.key]?.away && t1 > this.on[u.key].t) && !(t0 < this.downs?.[u.key] && t1 > this.downs?.[u.key]) && two.length === 2 && two.every(q => q.type === 'star' && q.key === u.key) && strong.filter(v => v.side === u.side && R(v.key, pm).al > .3).sort((a, b) => Math.abs(R(a.key, pm).x - r.x) - Math.abs(R(b.key, pm).x - r.x))[0];
      if (men) { shots.push({ t0, t1, type: men.kind === 'foot' ? 'over' : 'front', key: men.key, heard: null, i, dirn: -last.dirn, grp: null, fight: null }); return; }
      if (tall && type !== 'tactic' && type !== 'star' && r.al < .6 && pick.length) type = 'clash';     // men who are nearly gone: show the fight that finished them
      if (tall && type !== 'tactic' && last?.type === type && last.key === u.key) type = { front: 'hero', hero: 'over', over: 'front', chase: 'hero', clash: 'over' }[type] || type;     // never the same picture twice
      const grp0 = ph.flows?.[u.key] ? +(grp ?? i % ph.flows[u.key].length) : null;
      if (!rush && ['front', 'hero', 'chase', 'over'].includes(type) && (last?.type === 'follow' && last.key === u.key || this.amidEnemies(u, { type, t0, t1, grp: grp0 }, dur))) type = last?.type === 'follow' && last.key === u.key ? 'meet' : 'follow';
      if (type === 'tactic') lastWide = i; shots.push({ t0, t1, type, rush: !!rush, angle: this.downs?.[u.key] >= t0 && this.downs?.[u.key] < t1 ? 1 : this.on?.[u.key]?.away && t0 > this.on[u.key].t ? 0 : look3 % 3, key: u.key, heard: heard && r.al > .1 ? heard : null, i, dirn: again ? -last.dirn : hash(i, seg.index, 3) > .5 ? 1 : -1, grp: grp0, fight: pick.length ? pick[Math.floor(hash(i, 4) * pick.length)] : null });
    }); return this.shots = shots;
  }
  // chariots and elephants run right through the enemy's men. A camera down there would film nothing but backs, so it goes up and stays on one of them
  amidEnemies(u, s, dur) {
    if (u.kind !== 'chariot' && u.kind !== 'elephant') return false;
    return [0, .5, 1].some(k => { const t = lerp(s.t0, s.t1, k), f = this.focusOn(s, u, t, dur); return this.live0(t / dur).some(({ u: v, R }) => v.side !== u.side && Math.abs(f.x - R.x) < R.w / 2 + 14 && Math.abs(f.z - R.z) < R.h / 2 + 14); });
  }
  // on a phone nothing stays on screen for longer than five seconds, except the last picture: the channel's name comes over that one
  noLinger(cuts, dur, look, last = 5, most = 5) { for (let i = 0; i < cuts.length; i++) { const gap = (cuts[i + 1] ?? dur) - cuts[i]; if (gap > (i === cuts.length - 1 ? last : most)) cuts.splice(i + 1, 0, cuts[i] + Math.min(look, gap / 2)); } }
  // shouting, cheering, banging on shields: when the voice says it, the men it is said of do it
  spirit(seg, t) {
    const cue = seg.cues?.find(c => t >= c[0] - .2 && t < c[1] + .4 && /\b(shout|cheer|bang|roar|scream|yell|angry|sing|laugh)/i.test(c[2])); if (!cue) return null;
    const who = (this.names || []).findLast(([n]) => n < cue[1])?.[1].split('#')[0]; return { side: this.units.find(u => u.key === who)?.side, k: smooth((t - cue[0] + .2) / .4) * smooth((cue[1] + .4 - t) / .4) };
  }
  // a character's introduction: standing in front of their own army, with the camera drifting in
  introduce(seg) {
    if (!seg.hero) { this.hero = null; return; }
    const side = this.job.phases[seg.phase] && seg.hero && Object.entries(this.job.units).find(([k, n]) => n === seg.hero)?.[0], south = side ? this.job.sides[side] : seg.side ?? 0, f = south ? -1 : 1;
    const own = foot => this.units.filter(u => u.side === south && (!foot || u.kind === 'foot') && !u.leader).map(u => this.rect(u, this.ph, 1)).filter(r => r && r.al > .1), mine = own(true).length ? own(true) : own(false).length ? own(false) : [{ z: f * -20, h: 0 }], z = f > 0 ? Math.max(...mine.map(r => r.z + r.h / 2)) : Math.min(...mine.map(r => r.z - r.h / 2));
    const dry = [26, 18, 11, 6].find(d => !this.wade(z + f * d)) ?? 6;     // nobody is introduced standing in a river
    this.hero = { ...seg, x: 3, z: z + f * dry, dir: f > 0 ? 0 : Math.PI, f, blow: this.moment(seg, 'hits so hard') };     // `blow`: when the voice says that he is struck
  }
  // the pictures of an introduction or a quote: a new one with every sentence or two, each unlike the one before
  portraitPlan(cues, dur) {
    const cuts = [0]; for (const c of cues) { const n = Math.max(1, Math.round((c[1] - c[0]) / (this.w.h > this.w.w ? 3 : 4.2))); for (let k = 0; k < n; k++) { const t = c[0] + (c[1] - c[0]) * k / n; if (t - cuts[cuts.length - 1] > 2.4 && dur - t > 1.8) cuts.push((Math.round(t * this.job.fps) - .5) / this.job.fps); } }
    if (this.w.h > this.w.w) this.noLinger(cuts, dur, 3);
    const turn = ['medium', 'close', 'low', 'wide']; let i = -1;
    return cuts.map((t0, k) => { const cue = cues.findLast(c => c[0] <= t0 + .1), speaks = !!cue && this.quoted(cue[2]); i++; if (speaks && turn[i % 4] !== 'close') i = 1; return { t0, t1: cuts[k + 1] ?? dur, type: turn[i % 4], dirn: k % 2 ? -1 : 1 }; });     // his own words: his face
  }
  // is this sentence the one shown on screen as the person's own words?
  quoted(sentence) { const words = s => new Set(s.toLowerCase().match(/[a-z]{4,}/g) || []), own = words(this.hero.text || ''); return [...words(sentence)].filter(w => own.has(w)).length > 1; }
  // and the face: sad, worried or stern, after the words that are being said
  feeling(t) {
    const at = i => { const c = this.hero.cues?.[i]?.[2] || ''; return /\b(dead|dies|died|killed|cr(y|ies)|sad|lost|loses|sing|alone|sorry|father|buried)\b/i.test(c) ? [-1.35, .35] : /\b(angry|revenge|hates?|fights?|attacks?|never|kill|enemy|finish)\b/i.test(c) ? [.12, -.25] : /\b(afraid|scared|fear|suddenly|why|trap|quiet|surprised?|what|how)\b|\?/i.test(c) ? [-.75, 1] : [-.5, .15]; };
    const cues = this.hero.cues || [], k = Math.max(0, cues.findLastIndex(c => t >= c[0] - .1)), a = at(k - 1), b = at(k), e = k ? smooth((t - cues[k][0] + .1) / .5) : 1; return [lerp(a[0], b[0], e), lerp(a[1], b[1], e)];
  }
  // what the body does with the words: a nod as a sentence starts, one arm moving with it, lips only while the person's own words are spoken
  act(t) {
    const cues = this.hero.cues || [], k = cues.findLastIndex(c => t >= c[0] - .1), out = [0, 0, 0, 0]; if (k < 0) return out;
    const [a, b, text] = cues[k], L = b - a, g = smooth((t - a + .1) / .4) * smooth((Math.min(b, a + 2.6) - t) / .5);
    out[0] = this.quoted(text) ? smooth((t - a) / .15) * smooth((b - t) / .15) : 0;
    out[1 + k % 2] = g * (.75 + .25 * Math.sin(t * 3)); out[3] = Math.sin(Math.PI * clamp((t - a) / Math.min(.7, L))) + .25 * Math.sin(t * 2.6) * g; return out;
  }
  portrait(t, dur) {
    const h = this.hero, cam = this.w.camera, tall = this.w.h > this.w.w, g = this.height(h.x, h.z), shots = h.shots ??= this.portraitPlan(h.cues || [], dur), s = shots.find(q => t < q.t1) || shots[shots.length - 1], e = smooth((t - s.t0) / (s.t1 - s.t0));
    // how far away, how high the camera stands, what height it looks at, how far round to the side
    const [d0, d1, up, at, side] = { medium: [4.6, 3.9, 1.62, 1.66, .34], close: [2.75, 2.4, 1.88, 1.86, .3], low: [4.1, 3.5, .62, 1.72, .62], wide: [8.2, 6.6, 2.5, 1.5, .5], poster: [2.6, 2.6, 1.7, 1.86, .34] }[s.type], d = lerp(d0, d1, e) * (tall ? 1 : .9), a = s.dirn * (side - .2 * e + (h.glide ? (s.t0 + s.t1 - 2 * t) * .19 : 0)), X = h.x + Math.sin(a) * d, Z = h.z + h.f * Math.cos(a) * d, aim = tall ? 0 : -h.f * .23 * d;
    cam.position.set(X, Math.max(g, this.height(X, Z)) + up, Z); cam.fov = tall ? 40 : 34; cam.near = .3; cam.far = 9000; cam.lookAt(h.x + aim * Math.cos(a), g + at, h.z - aim * h.f * Math.sin(a)); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    this.w.focus = d; this.w.aperture = s.type === 'wide' ? .03 : .05; const F = this.w.fill; F.color.setRGB(1, .93, .84); F.intensity = 2.0; F.position.set(X, g + 5, Z); F.target.position.set(h.x, g + 1.5, h.z); F.target.updateMatrixWorld(); this.w.shadowAround(h.x, 0, h.z - h.f * 14, 40);
    return { shot: { type: 'hero-card', t0: 0, t1: dur, key: null }, k: e, wide: 0 };
  }
  // the spot a name should point at: the part of the unit nearest the middle of the picture
  anchor(A, cam, shot) {
    if (shot.type === 'tactic') return [A.R.x, this.height(A.R.x, A.R.z), A.R.z];
    if (A.u.leader && this.stars) { const q = this.stars.find(v => v.u === A.u); if (q) return [q.at[0], this.height(...q.at), q.at[1]]; }
    if (A.u.kind === 'elephant' || A.u.kind === 'chariot') return [this.focus.x, this.height(this.focus.x, this.focus.z), this.focus.z];
    const d = cam.getWorldDirection(new THREE.Vector3()), P = cam.position, far = { foot: 11, horse: 15, elephant: 24, chariot: 18 }[A.u.kind], x = clamp(P.x + d.x * far, A.R.x - A.R.w / 2, A.R.x + A.R.w / 2), z = clamp(P.z + d.z * far, A.R.z - A.R.h / 2, A.R.z + A.R.h / 2); return [x, this.height(x, z), z];
  }
  // what a shot looks at: the unit's block, or for beasts that run apart, the bunch the words are about; big animals are framed one by one
  focusOn(s, unit, t, dur) {
    const p = t / dur, R = this.rect(unit, this.ph, p), o = {}; if (unit.leader && s.type !== 'tactic') { this.soldier(unit, unit.sol[0], this.ph, p, dur, o); const [x, z] = this.seat(unit, o); return this.focus = { ...R, x, z, w: 0, h: 0 }; }
    if (s.type === 'tactic' || unit.leader || unit.kind === 'foot' || unit.kind === 'horse') return this.focus = R;
    const flow = this.ph.flows?.[unit.key], herd = unit.sol.filter(q => s.grp === null || Math.floor(q.r3 * .999 * flow.length) === s.grp), pool = herd.length ? herd : unit.sol, at = (q, k) => { this.soldier(unit, q, this.ph, k, dur, o); return [o.x, o.z]; };
    const mid = pool.map(q => at(q, s.t0 / dur)), mx = mid.reduce((m, q) => m + q[0], 0) / mid.length; let best = 0; mid.forEach((q, i) => { if (Math.abs(q[0] - mx) < Math.abs(mid[best][0] - mx)) best = i; });
    const [x, z] = at(pool[best], p); return this.focus = { ...R, x, z, w: 6, h: 5 };
  }
  live0(p) { const live = this.units.map(u => ({ u, R: this.rect(u, this.ph, p) })).filter(e => e.R && e.R.al > .12 && !e.u.leader); for (const A of live) { A.gap = 1e9; for (const B of live) if (B.u.side !== A.u.side) { const g = Math.hypot(Math.max(0, Math.abs(A.R.x - B.R.x) - (A.R.w + B.R.w) / 2), Math.max(0, Math.abs(A.R.z - B.R.z) - (A.R.h + B.R.h) / 2)); if (g < A.gap) { A.gap = g; A.foe = B; } } } return live; }
  // `moving:` Shorts: the camera never stands still. It travels along the line of men, circles main characters, and sweeps over the field
  glide(P, T, s, t, unit) {
    const L = s.t1 - s.t0, g = t - s.t0 - L / 2, D = s.dirn, turn = (a, near = 1) => { const x = P[0] - T[0], z = P[2] - T[2], c = Math.cos(a), n = Math.sin(a); P[0] = T[0] + (c * x + n * z) * near; P[2] = T[2] + (c * z - n * x) * near; P[1] = T[1] + (P[1] - T[1]) * near; };
    if (s.type === 'tactic') { turn(D * g * .3, Math.max(.6, 1 - .13 * g)); const w = D * g * 11; P[0] += w; T[0] += w; }
    else if (s.type === 'star') turn(D * g * .42);
    else if (s.type === 'front') { // low and close along the first rank: shields, legs and spears pass right in front of it
      const big = unit.kind === 'foot' ? 1 : 1.5, R = this.focus, fz = unit.side ? -1 : 1, z = R.z + fz * R.h / 2, x = R.x + D * g * 4.2 * big; P[0] = x; P[1] = 1.15 * big; P[2] = z + fz * 1.9 * big; T[0] = x + D * 5 * big; T[1] = 1.3 * big; T[2] = z - fz * 1.6 * big;
    }
    // along the line of men; slowly where big animals stand in the way
    else if (s.type === 'hero' || s.type === 'over' || s.type === 'near') { const w = D * g * (s.type === 'hero' ? 1.6 : unit.kind !== 'foot' ? 8 : this.live?.some(A => A.u.side === unit.side && A.u.kind !== 'foot' && !A.u.leader && Math.abs(A.R.z - T[2]) < 22 && Math.abs(A.R.x - T[0]) < A.R.w / 2 + 12) ? 1 : 5); P[0] += w; T[0] += w; }
    else turn(D * g * .3, 1 - .08 * g);
  }
  // where the first men of a moving unit really are, and which way they go during this shot: some set off later than others, some turn
  leaders(unit, s, p, dur, fz) {
    const near = unit.sol.filter(q => Math.abs(q.u - .5) < (unit.cols > 12 ? .12 : .2)), o = {}, at = t => near.map(q => { this.soldier(unit, q, this.ph, t, dur, o); return [o.x, o.z]; });
    if (!s.go) { const a = at(s.t0 / dur), b = at(s.t1 / dur); let x = 0, z = 0; a.forEach((q, i) => { x += b[i][0] - q[0]; z += b[i][1] - q[1]; }); const L = Math.hypot(x, z) / (near.length || 1); s.go = L > 1.5 ? [x / near.length / L, z / near.length / L] : [0, fz]; s.first = near.filter((_, i) => a[i][0] * s.go[0] + a[i][1] * s.go[1] >= Math.max(...a.map(q => q[0] * s.go[0] + q[1] * s.go[1])) - (unit.kind === 'foot' ? 2 : 4)); }
    let x = 0, z = 0; for (const q of s.first) { this.soldier(unit, q, this.ph, p, dur, o); x += o.x; z += o.z; } const n = s.first.length; return { x: x / n, z: z / n, dx: s.go[0], dz: s.go[1] };
  }
  shoot(t, dur) { // place the camera; returns { shot, k, wide } so labels and arrows know when to show
    if (this.hero) { this.wideNow = false; this.closeUp = null; return this.portrait(t, dur); }
    const s = this.shots.find(q => t < q.t1) || this.shots[this.shots.length - 1], k = clamp((t - s.t0) / (s.t1 - s.t0)), e = smooth(k), p = t / dur, cam = this.w.camera, unit = this.units.find(u => u.key === s.key), R = this.focusOn(s, unit, t, dur), tall = this.w.h > this.w.w, big = unit.kind === 'elephant' ? 1.9 : unit.kind === 'foot' ? 1 : 1.35;
    const fz = unit.side ? -1 : 1, frontZ = R.z + fz * R.h / 2, H = (x, z) => Math.max(this.height(x, z), -1.2); this.wideNow = s.type === 'tactic'; this.closeUp = s.type === 'star' ? [R.x, R.z] : null; let P, T, fov = 30, foc = null, ap = .035, D = s.dirn, sh = .0; const set = (px, ph, pz, tx, th, tz) => { P = [px, H(px, pz) + ph, pz]; T = [tx, H(tx, tz) + th, tz]; };
    if (s.type === 'tactic') { const L = [...this.live0(s.t0 / dur), ...this.live0(s.t1 / dur)]; let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const q of L) { const r = q.R; x0 = Math.min(x0, r.x - r.w / 2); x1 = Math.max(x1, r.x + r.w / 2); z0 = Math.min(z0, r.z - r.h / 2); z1 = Math.max(z1, r.z + r.h / 2); }
      x0 = Math.max(x0, -185); x1 = Math.min(x1, 185); z0 = Math.max(z0, -120); z1 = Math.min(z1, 125); const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, asp = this.w.w / this.w.h, need = tall ? Math.max((x1 - x0) * .86, (z1 - z0) / asp * 1.06, 70) : Math.max((x1 - x0) / asp * 1.02, (z1 - z0) * 1.12, 62), d = need / (2 * Math.tan(15 * Math.PI / 180)) * (1.06 - .10 * e), az = D * (.20 - .30 * e) * (tall ? .5 : 1) + (tall ? Math.PI / 2 : 0), tilt = (tall ? .98 : .80) + .05 * e; fov = 30;
      P = [cx + Math.sin(az) * d * Math.cos(tilt), Math.sin(tilt) * d, cz + Math.cos(az) * d * Math.cos(tilt)]; T = [cx, 0, cz + (tall ? 0 : 4)]; ap = .22 * d / 100 * .1; foc = d; }
    else if (s.type === 'clash' && s.fight) { const f = s.fight, F = f.foe, zc = f.R.z < F.R.z ? (f.R.z + f.R.h / 2 + F.R.z - F.R.h / 2) / 2 : (f.R.z - f.R.h / 2 + F.R.z + F.R.h / 2) / 2, w = Math.min(f.R.w, F.R.w), xc = (Math.max(f.R.x - f.R.w / 2, F.R.x - F.R.w / 2) + Math.min(f.R.x + f.R.w / 2, F.R.x + F.R.w / 2)) / 2 + (hash(s.i, 8) - .5) * w * .5, a = (.25 + .55 * e) * D + (D > 0 ? .9 : -.9), d = 11.5 - 3.2 * e; set(xc + Math.sin(a) * d, 2.5 + 1.2 * (1 - e), zc + Math.cos(a) * d * .55, xc - Math.sin(a) * 3, 1.15, zc); fov = 34; foc = d; ap = .11; sh = 1; }
    else if (s.type === 'star') { // a main character: close, a little from below, the army soft behind them
      const far = unit.kind === 'elephant' ? 11.5 : unit.kind === 'chariot' ? 8.4 : unit.look.afoot ? 5.8 : unit.kind === 'foot' ? 4.2 : 6.2, d = far * (1.12 - .22 * e) * (tall ? 1.12 : 1), a = D * (.62 - .34 * e), hi = { foot: 1.45, elephant: 3.9 }[unit.kind] || 2.35, side = tall ? 0 : D * .9, run = this.on?.[s.key], fz = (unit.side ? -1 : 1) * (run?.away && s.t0 > run.t + .5 ? -1 : 1), low = smooth((t - (this.downs?.[s.key] ?? 1e9) - .3) / .8);
      if (s.angle) { const w = s.angle === 1, y = D * (w ? 1.05 - .25 * e : .45 + .3 * e), l = far * (w ? 1.25 - .15 * e : 1.7 - .3 * e) * (tall ? 1.45 : 1); set(R.x + Math.sin(y) * l, hi * (w ? .5 : 1.25), R.z + fz * Math.cos(y) * l, R.x + side * .6, hi * ((w ? .8 : .85) - .33 * low), R.z); }
      else set(R.x + Math.sin(a) * d, hi * .74, R.z + fz * Math.cos(a) * d, R.x + side, hi * (tall ? 1.14 : 1.1), R.z); fov = tall ? 34 : 33; foc = s.angle ? Math.hypot(P[0] - R.x, P[2] - R.z) : d; ap = .11; sh = .3; }
    else if (s.type === 'near') { // a thing, not a man: from the side the enemy comes from
      const [a, b, y] = s.sight.at, x = wx((a + b) / 2), z = wz(y), pointed = s.sight.face, f = pointed ? (pointed === 'north' ? -1 : 1) : (R.z > z ? -1 : 1);
      if (pointed) set(x + D * (2.6 - 2 * e), .95, z + f * (5.2 - 1.3 * e), x - D * .8, 1.05, z - f * 1.2); else set(x + D * (9 - 4 * e), 1.7, z + f * 12, x - D * 5, 2.5, z);
      foc = pointed ? 4.4 : 13; fov = pointed ? 32 : 38; ap = pointed ? .08 : .05; sh = .3; }
    else if (s.type === 'front') { const x = R.x + D * (Math.min(R.w * .28, 22) + Math.min(R.w * .1, 2.4) * (1 - 2 * e)), off = 4.2 * big; set(x + D * off * 1.2, 1.35 * big, frontZ + fz * off * .95, x - D * 2.6, 1.3 * big, frontZ - fz * 1.2); fov = 32; ap = .10; foc = off * 1.45; sh = .4; }
    else if (s.type === 'hero') { const x = R.x + D * .16 * R.w, d = (7.6 - 2.8 * e) * big; set(x + D * d * .45, .62 * big, frontZ + fz * d, x, 1.75 * big, frontZ - fz * 1.5); fov = 30; ap = .10; foc = d; sh = .35; }
    else if (s.type === 'chase' && (s.rush || tall && unit.kind === 'horse')) { const { x, z, dx, dz } = this.leaders(unit, s, p, dur, fz), k0 = unit.kind === 'elephant' ? 0 : 1.2 * big, a = (unit.kind === 'elephant' ? 10 - 3.5 * e : 6.4 - 2.6 * e) * big, b = D * (unit.kind === 'elephant' ? 1.6 - 2 * e : 3 - 2 * e) * big; set(x + dx * a + dz * b, 1.3 * big, z + dz * a - dx * b, x - dx * 2.5 - dz * D * k0, 1.4 * big, z - dz * 2.5 + dx * D * k0); foc = a; fov = 38; ap = .05; sh = 1.5; }     // the first picture of a film: low, and they come at us
    else if (s.type === 'chase') { const x = R.x - D * R.w * .1, ox = D * (R.w * .5 + 9 * big); if (R.w > 60) { set(x + D * (4 - 9 * e), 2.3 * big, frontZ + fz * (13 - 3 * e) * big, x - D * 3, 1.3 * big, frontZ - fz * 3); foc = 12 * big; } else { set(R.x + ox, 2.1 * big, R.z + fz * (R.h * .5 + (big > 1.5 ? 13 - 5 * e : 7 - 9 * e)), R.x, 1.4 * big, R.z + fz * 1.5); foc = Math.abs(ox) - R.w * .4; } fov = 36; ap = .07; sh = 1.3; }
    else if (s.type === 'follow' || s.type === 'meet') { const f = s.type === 'meet' ? fz : -fz, d = (13 - 2.5 * e) * big; set(R.x + D * (4.5 - 2 * e) * big, (4.6 + .8 * e) * big, R.z + f * d, R.x, 1.1 * big, R.z); fov = 32; ap = .045; foc = Math.hypot(d, 5 * big); sh = .8; }
    else if (s.type === 'over') { const x = R.x + D * R.w * .12, b = R.z - fz * (R.h / 2 + 11 - 4 * e); set(x + D * 5, (5.6 + 3.4 * e) * Math.sqrt(big), b, x - D * 9, .4, frontZ + fz * 42); fov = 36; ap = .025; foc = 34; }
    else { const x = R.x + D * (.25 * Math.min(R.w, 90) + Math.min(R.w * .3, 9) * (1 - 2 * e)); set(x, (7.5 + 2.5 * e) * Math.sqrt(big), frontZ + fz * (20 - 3 * e) * Math.sqrt(big), x - D * 9, .8, R.z); fov = 34; ap = .05; foc = 21 * Math.sqrt(big); }
    if (tall && s.type !== 'tactic') fov *= unit.kind === 'elephant' && s.type !== 'chase' ? 1.08 : s.type === 'chase' || s.type === 'over' || s.type === 'aerial' ? 1 : 1.2;
    const n = (a, b) => (Math.sin(t * a + b) + .5 * Math.sin(t * a * 2.3 + b * 2)) * sh; P[0] += n(1.7, 1) * .035; P[1] += n(2.3, 2) * .03 * big; T[0] += n(1.9, 4) * .035; T[1] += n(2.9, 5) * .03;
    if (this.seg.glide) this.glide(P, T, s, t, unit);
    P[1] = Math.max(P[1], this.height(P[0], P[2]) + .45); cam.position.set(...P); cam.fov = fov; cam.up.set(0, 1, 0); cam.lookAt(...T); cam.near = s.type === 'tactic' ? 4 : .3; cam.far = 9000; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    { const f = this.w.fill, m = this.w.mood; f.color.setRGB(...m.hor); f.intensity = 1.5; f.position.set(P[0], P[1] + 4, P[2]); f.target.position.set(T[0], T[1], T[2]); f.target.updateMatrixWorld(); }
    const d = foc ?? 10; this.w.focus = d; this.w.aperture = ap * .5 * (this.q.dofK ?? 1); const rad = s.type === 'tactic' ? d * .62 : clamp(d * 3.2, 26, 90); const g = cam.getWorldDirection(new THREE.Vector3()), kf = s.type === 'tactic' ? d : rad * .72; this.w.shadowAround(P[0] + g.x * kf, 0, P[2] + g.z * kf, rad);
    return { shot: s, k, wide: s.type === 'tactic' ? smooth(Math.min(k, 1 - k) * (s.t1 - s.t0) * 2.2) : 0 };
  }
}
