// Things that stand on the field besides soldiers: woods, a palisade with towers, sharpened stakes, a ring of wagons, rain, and flights of arrows.
// Only battles that ask for them (job.props) load any of this. Like the rest, every frame depends on the scene time alone.
import * as THREE from 'three';
import { clamp, lerp, hash, smooth } from './world.js';

const V = (...a) => new THREE.Vector3(...a);

export class Props {
  constructor(battle, props, { S, wx, wz }) {
    this.b = battle; this.sets = []; this.shotId = null; this.S = S;
    this.shown = []; const when = (phases, build) => { const n = battle.group.children.length; build(); this.shown.push([battle.group.children.slice(n), phases]); };     // `phases`: the only moments it stands there, or null for always
    for (const { at: r, phases } of props.forest || []) when(phases, () => this.forest(wx(r[0]), wx(r[1]), wz(r[2]), wz(r[3])));
    for (const { at: [x0, x1, y], phases } of props.wall || []) when(phases, () => this.wall(wx(x0), wx(x1), wz(y)));
    for (const { at: [x0, x1, y], face, phases } of props.stakes || []) when(phases, () => this.stakes(wx(x0), wx(x1), wz(y), face === 'north' ? -1 : 1));
    for (const { at: r, phases } of props.wagons || []) when(phases, () => this.wagons(wx(r[0]), wx(r[1]), wz(r[2]), wz(r[3])));
    for (const { at: [x, y], color, phases } of props.tent || []) when(phases, () => this.tent(wx(x), wz(y), color));
    this.fires = []; for (const { at: [x0, x1, y], phases } of props.fire || []) when(phases, () => this.fire(wx(x0), wx(x1), wz(y)));
    for (const { at: [y0, y1], phases } of props.stream || []) when(phases, () => this.stream(wz(y0), wz(y1)));
    this.breads = (props.loaves || []).map(({ at: [x0, x1, y0, y1], phases }) => ({ phases, m: this.loaves(), x0: wx(x0), x1: wx(x1), z0: wz(y0), z1: wz(y1) }));
    this.rain = new Set(props.rain || []); if (this.rain.size) this.buildRain();
    this.buildArrows();
    const shoot = battle.shoot.bind(battle), update = battle.update.bind(battle);
    battle.shoot = (t, dur) => { this.clear(shoot, t, dur); return shoot(t, dur); };
    battle.update = (p, t, dur, cam) => { update(p, t, dur, cam); this.fly(t); this.toss(t); for (const [things, phases] of this.shown) for (const m of things) m.visible = !phases || phases.includes(battle.phName); for (const f of this.fires) f.value = t; if (this.rainMesh) { this.rainMesh.visible = !battle.wideNow && this.rain.has(battle.phName); this.rainMesh.material.uniforms.uT.value = t; this.rainMesh.material.uniforms.uC.value.copy(cam.position); } };
  }

  // many copies of one shape; `parts` share the places, so a tree's trunk and its branches come and go together
  set(places, parts, { clearOver = false, width = 2.6 } = {}) {
    const meshes = parts.map(({ geo, col, rough = 1, vary = 0 }) => {
      const m = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color: col, roughness: rough, envMapIntensity: .7, flatShading: !!vary }), places.length), c = new THREE.Color();
      places.forEach((_, i) => m.setColorAt(i, c.setScalar(1 - vary / 2 + vary * hash(i, 91))));
      m.castShadow = m.receiveShadow = true; m.frustumCulled = false; this.b.group.add(m); return m;
    });
    const at = places.map(p => new THREE.Matrix4().compose(V(p.x, this.b.height(p.x, p.z) + (p.y || 0), p.z), new THREE.Quaternion().setFromEuler(new THREE.Euler(p.rx || 0, p.ry || 0, p.rz || 0, 'YXZ')), V(p.s || 1, p.sy || p.s || 1, p.s || 1)));
    this.sets.push({ places, meshes, at, clearOver, width }); at.forEach((m, i) => meshes.forEach(q => q.setMatrixAt(i, m)));
  }
  forest(x0, x1, z0, z1) {
    const step = 5.4, places = [];
    for (let i = 0; x0 + i * step < x1; i++) for (let j = 0; z0 + j * step < z1; j++) {
      const a = hash(i, j, 51), b = hash(i, j, 52), c = hash(i, j, 53); if (c < .12) continue;
      places.push({ x: x0 + (i + .15 + .7 * a) * step, z: z0 + (j + .15 + .7 * b) * step, ry: a * 6.28, s: .8 + .55 * c, sy: .85 + .75 * hash(i, j, 54) });
    }
    const layers = [], cone = (r, h, y) => { const g = new THREE.ConeGeometry(r, h, 9, 2); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const k = 1 + .34 * (hash(Math.round(Math.atan2(p.getZ(i), p.getX(i)) * 9), Math.round(p.getY(i) * 5), y) - .5); p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); } g.translate(0, y, 0); g.computeVertexNormals(); return g; };
    for (const [r, h, y] of [[2.3, 3.4, 4.3], [1.9, 3.1, 6.1], [1.4, 2.8, 7.9], [.85, 2.4, 9.5]]) layers.push({ geo: cone(r, h, y), col: ['#1f3a1c', '#264522', '#2d4f27', '#35592c'][layers.length], vary: .45 });
    const trunk = new THREE.CylinderGeometry(.13, .24, 5, 7); trunk.translate(0, 2.4, 0);
    this.set(places, [{ geo: trunk, col: '#3f2c1c', vary: .3 }, ...layers], { clearOver: true, width: 5.6 });
  }
  wall(x0, x1, z) {
    const posts = [], banks = [], towers = [];
    for (let x = x0, i = 0; x < x1; x += .34, i++) posts.push({ x, z: z + .12 * (hash(i, 61) - .5), y: .55, sy: .92 + .16 * hash(i, 62), ry: hash(i, 63) * 6 });
    for (let x = x0; x < x1; x += 4) banks.push({ x: x + 2, z });
    for (let x = x0 + 14; x < x1 - 4; x += 27) towers.push({ x, z });
    const post = new THREE.CylinderGeometry(.13, .15, 2.5, 6), tip = new THREE.ConeGeometry(.13, .42, 6); post.translate(0, 1.25, 0); tip.translate(0, 2.71, 0);
    const bank = new THREE.CylinderGeometry(.7, 1.9, 1.1, 4, 1); bank.rotateY(Math.PI / 4); bank.scale(4.4, 1, 1); bank.translate(0, .3, 0);
    this.set(posts, [{ geo: post, col: '#80592f', vary: .4 }, { geo: tip, col: '#c49a5e', vary: .3 }]);
    this.set(banks, [{ geo: bank, col: '#86693d', vary: .15 }]);
    const leg = (sx, sz) => { const g = new THREE.BoxGeometry(.3, 6.6, .3); g.translate(1.5 * sx, 3.3, 1.5 * sz); return { geo: g, col: '#6d4a28', vary: .2 }; }, slab = (w, h, d, y, col, x = 0, zz = 0) => { const g = new THREE.BoxGeometry(w, h, d); g.translate(x, y, zz); return { geo: g, col, vary: .2 }; };
    const roof = new THREE.ConeGeometry(2.9, 1.5, 4); roof.rotateY(Math.PI / 4); roof.translate(0, 8.4, 0);
    this.set(towers, [leg(1, 1), leg(1, -1), leg(-1, 1), leg(-1, -1), slab(3.7, .25, 3.7, 4.9, '#8a6236'), slab(3.7, .9, .14, 5.5, '#9c7040', 0, 1.8), slab(3.7, .9, .14, 5.5, '#9c7040', 0, -1.8), slab(.14, .9, 3.7, 5.5, '#9c7040', 1.8), slab(.14, .9, 3.7, 5.5, '#9c7040', -1.8), { geo: roof, col: '#7c2a1c', vary: .1 }], { width: 4 });
    // two dark ditches in front and behind, so the line reads from above
    for (const s of [1, -1]) this.strip(x0, x1, z + s * 3.4, .9, '#2b2113');
  }
  stream(z0, z1) { // a river from left to right across the field; its banks are uneven, and men and horses sink into it (Battle.wade)
    const b = this.b, X = 330, n = 110, rows = 10, pos = [], uv = [], idx = [], level = x => { const q = clamp(x, -150, 150); return Math.max(...[.1, .3, .5, .7, .9].map(k => b.height(q, lerp(z0, z1, k)))) + .12; };
    for (let i = 0; i <= n; i++) { const x = lerp(-X, X, i / n), y = (level(x - 3) + level(x) + level(x + 3)) / 3; for (let j = 0; j <= rows; j++) { pos.push(x, y, lerp(z0, z1, j / rows)); uv.push(x, j / rows); if (i < n && j < rows) { const k = i * (rows + 1) + j; idx.push(k, k + 1, k + rows + 1, k + 1, k + rows + 2, k + rows + 1); } } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(.05, .13, .14), roughness: .12, envMapIntensity: 1.4, transparent: true });
    m.onBeforeCompile = s => { s.uniforms.tNoise = b.w.shared.tNoise; s.uniforms.uTime = b.w.shared.uTime;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec2 vB;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=position; vB=uv;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec2 vB; uniform sampler2D tNoise; uniform float uTime;')
        .replace('#include <color_fragment>', `#include <color_fragment>
          float bank=min(vB.y,1.-vB.y)+(texture2D(tNoise,vW.xz*.011).g-.5)*.16, foam=smoothstep(.10,.05,bank)*smoothstep(.5,.62,texture2D(tNoise,vW.xz*.09+vec2(uTime*.05,0.)).r);
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.68,.66),foam*.6+.16*smoothstep(.60,.72,texture2D(tNoise,vW.xz*vec2(.02,.07)+vec2(uTime*.045,0.)).g)); diffuseColor.a*=smoothstep(.015,.06,bank);`)
        .replace('#include <normal_fragment_maps>', 'vec3 a=texture2D(tNoise,vW.xz*vec2(.045,.08)+vec2(uTime*.05,0.)).rgb, c=texture2D(tNoise,vW.xz*.11+vec2(uTime*.07,uTime*.018)).gbr; normal=normalize(normal+(viewMatrix*vec4((a.r+c.r-1.)*.3,0.,(a.g+c.g-1.)*.3,0.)).xyz);'); };
    const w = new THREE.Mesh(g, m); w.receiveShadow = true; w.frustumCulled = false; w.renderOrder = 2; b.group.add(w);
  }
  strip(x0, x1, z, half, col) {
    const n = Math.ceil((x1 - x0) / 3), pos = [], idx = []; for (let i = 0; i <= n; i++) { const x = lerp(x0, x1, i / n); for (const s of [-1, 1]) pos.push(x, this.b.height(x, z + s * half) + .06, z + s * half); if (i < n) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: col, roughness: 1, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 })); m.receiveShadow = true; this.b.group.add(m);
  }
  stakes(x0, x1, z, face) {
    const places = []; for (let r = 0, i = 0; r < 2; r++) for (let x = x0 + r * .55; x < x1; x += 1.15, i++) places.push({ x: x + .3 * (hash(i, 71) - .5), z: z + r * 1.3 * -face + .3 * (hash(i, 72) - .5), rx: face * (.78 + .16 * hash(i, 73)), rz: .2 * (hash(i, 74) - .5), sy: .9 + .25 * hash(i, 75) });
    const pole = new THREE.CylinderGeometry(.055, .07, 1.9, 6), tip = new THREE.ConeGeometry(.055, .34, 6); pole.translate(0, .8, 0); tip.translate(0, 1.92, 0);
    this.set(places, [{ geo: pole, col: '#6b4826', vary: .35 }, { geo: tip, col: '#e0bd82', vary: .2 }], { width: 1.2 });
  }

  wagons(x0, x1, z0, z1) { // covered wagons end to end in a ring, the way the steppe peoples closed their camp
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, a = (x1 - x0) / 2, b = (z1 - z0) / 2, gap = 7.4, places = []; let walked = gap;
    for (let i = 0, n = 2400; i < n; i++) {
      const q = i / n * Math.PI * 2, dx = -a * Math.sin(q), dz = b * Math.cos(q); walked += Math.hypot(dx, dz) * Math.PI * 2 / n; if (walked < gap) continue; walked = 0;
      places.push({ x: cx + a * Math.cos(q), z: cz + b * Math.sin(q), ry: Math.atan2(-dz, dx) + .16 * (hash(i, 111) - .5), s: 1.25 + .12 * hash(i, 112) });
    }
    const box = (w, h, d, x, y, z) => { const g = new THREE.BoxGeometry(w, h, d); g.translate(x, y, z); return g; }, wood = [box(4, .22, 1.7, 0, 1, 0), box(4, .55, .12, 0, 1.35, .85), box(4, .55, .12, 0, 1.35, -.85), box(1.5, .12, .14, 2.6, .85, 0)], iron = [];
    for (const x of [-1.3, 1.3]) for (const s of [-1, 1]) {
      const rim = new THREE.TorusGeometry(.66, .085, 6, 18); rim.translate(x, .72, s * 1.05); iron.push(rim);
      for (let k = 0; k < 3; k++) { const g = new THREE.BoxGeometry(1.26, .09, .07); g.rotateZ(k * Math.PI / 3); g.translate(x, .72, s * 1.05); wood.push(g); }
    }
    const cover = new THREE.CylinderGeometry(1.02, 1.02, 3.7, 16); cover.rotateZ(Math.PI / 2); cover.scale(1, 1.15, 1); cover.translate(0, 1.75, 0);
    const hoops = [-1.7, 0, 1.7].map(x => { const g = new THREE.TorusGeometry(1.04, .06, 6, 20); g.rotateY(Math.PI / 2); g.scale(1, 1.15, 1); g.translate(x, 1.75, 0); return g; });
    this.set(places, [...wood.map(geo => ({ geo, col: '#7a5230', vary: .25 })), ...iron.map(geo => ({ geo, col: '#4a3220' })), { geo: cover, col: '#e6d6b4', vary: .12 }, ...hoops.map(geo => ({ geo, col: '#8a5a34' }))], { width: 5 });
  }
  tent(x, z, color) {
    const side = new THREE.CylinderGeometry(4.2, 4.7, 2.6, 12, 1, true), top = new THREE.ConeGeometry(4.9, 3.4, 12), rim = new THREE.CylinderGeometry(4.55, 4.55, .35, 12, 1, true), pole = new THREE.CylinderGeometry(.09, .09, 8, 6), ball = new THREE.SphereGeometry(.3, 10, 8), flag = new THREE.PlaneGeometry(2.2, 1.1);
    side.translate(0, 1.3, 0); top.translate(0, 4.2, 0); rim.translate(0, 2.55, 0); pole.translate(0, 4, 0); ball.translate(0, 8.1, 0); flag.translate(1.1, 7.4, 0); const back = flag.clone().rotateY(Math.PI).translate(2.2, 0, 0);
    const m = color || '#c4201c'; this.set([{ x, z, s: 1.5 }], [{ geo: side, col: m }, { geo: top, col: m }, { geo: rim, col: '#f0c040' }, { geo: pole, col: '#6a4a2a' }, { geo: ball, col: '#f0c040', rough: .3 }, { geo: flag, col: '#f0c040' }, { geo: back, col: '#f0c040' }], { width: 9 });
  }
  fire(x0, x1, z) { // a line of burning grass, with smoke leaning in the wind
    const n = Math.round((x1 - x0) / .6), N = n * 2, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    const P = new Float32Array(N * 4), K = new Float32Array(N); for (let i = 0; i < N; i++) { const x = lerp(x0, x1, hash(i, 101)), q = z + (hash(i, 102) - .5) * 5; P.set([x, this.b.height(x, q), q, hash(i, 103)], i * 4); K[i] = i < n * 1.1 ? 0 : 1; }
    g.setAttribute('iP', new THREE.InstancedBufferAttribute(P, 4)); g.setAttribute('iK', new THREE.InstancedBufferAttribute(K, 1)); const uT = { value: 0 }; this.fires.push(uT);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uT, tNoise: this.b.w.shared.tNoise },
      vertexShader: 'attribute vec4 iP; attribute float iK; uniform float uT; varying vec2 vU; varying float vK,vL,vR,vD; void main(){ vU=position.xy; vK=iK; vR=iP.w; float life=mix(1.,5.5,iK); vL=fract(uT/life+iP.w*7.); vec4 c=viewMatrix*vec4(iP.xyz+(iK>.5?vec3(vL*7.,.8+vL*9.,vL*2.):vec3(0.)),1.); vec2 z=iK>.5?vec2(1.8+vL*4.5):vec2(.34+.3*iP.w,.7+1.1*iP.w); c.xy+=vec2(position.x*z.x+(iK<.5?position.y*.35*sin(uT*5.+iP.w*40.):0.),(iK>.5?position.y*2.-1.:position.y)*z.y); vD=length(c.xyz); gl_Position=projectionMatrix*c; }',
      fragmentShader: 'varying vec2 vU; varying float vK,vL,vR,vD; uniform sampler2D tNoise; uniform float uT; void main(){ float near=smoothstep(5.,13.,vD); if(vK>.5){ vec2 q=vec2(vU.x,vU.y*2.-1.); float r=length(q); float n=texture2D(tNoise,q*.13+vec2(vR*3.,vR*5.+vL*.2)).g; float a=smoothstep(1.,.2,r+(.5-n)*.8)*min(1.,vL*5.)*(1.-vL); gl_FragColor=vec4(vec3(.36,.33,.30)*(.6+.7*n),a*.5*near); } else { float n=texture2D(tNoise,vec2(vU.x*.10+vR*9.,vU.y*.16-uT*.35)).g; float w=(1.-vU.y)*.85; float a=smoothstep(w,w*.25,abs(vU.x)+(.5-n)*.7)*smoothstep(1.,.75,vU.y); vec3 c=mix(vec3(2.7,1.25,.22),vec3(1.7,.30,.02),smoothstep(.05,.75,vU.y+(.5-n)*.5)); gl_FragColor=vec4(c,a*near); } }' }));
    m.frustumCulled = false; m.renderOrder = 7; this.b.group.add(m);
  }

  // nothing stands between the camera and what it looks at. Decided once for a whole shot, so nothing pops in or out during it
  clear(shoot, t, dur) {
    if (!this.sets.length) return;
    const b = this.b, first = shoot(t, dur), s = first.shot, id = `${b.phName}|${b.hero?.hero || ''}|${dur}|${s.t0}|${s.type}`; if (id === this.shotId) return; this.shotId = id;
    const lines = [], cam = b.w.camera, high = s.type === 'tactic', steps = this.sets.some(q => q.clearOver) ? 48 : 6;     // in the woods a camera that rides along passes a tree every moment
    for (let i = 0; i <= steps; i++) { shoot(lerp(s.t0, s.t1 - .001, i / steps), dur); const d = cam.getWorldDirection(V()); lines.push([cam.position.x, cam.position.z, d.x, d.z, Math.min(b.w.focus + 4, 46), Math.tan(cam.fov * Math.PI / 360) * cam.aspect * .8]); }
    const blocks = high ? [...b.live0(s.t0 / dur), ...b.live0(s.t1 / dur)].map(e => e.R) : [];
    for (const { places, meshes, at, clearOver, width } of this.sets) {
      const none = new THREE.Matrix4().makeScale(0, 0, 0);
      places.forEach((p, i) => {
        let hide = false;
        if (high) hide = clearOver && blocks.some(r => Math.abs(p.x - r.x) < r.w / 2 + 2 && p.z > r.z - r.h / 2 - 2 && p.z < r.z + r.h / 2 + 7);
        else if (s.type !== 'near' || clearOver) for (const [x, z, dx, dz, len, spread] of lines) { const L = Math.hypot(dx, dz) || 1, ax = dx / L, az = dz / L, along = (p.x - x) * ax + (p.z - z) * az, off = Math.abs((p.x - x) * az - (p.z - z) * ax); if (along > -width && along < len && off < width * .5 + Math.max(0, along) * spread) { hide = true; break; } }
        for (const m of meshes) m.setMatrixAt(i, hide ? none : at[i]);
      });
      for (const m of meshes) m.instanceMatrix.needsUpdate = true;
    }
  }

  buildRain() {
    const n = 5200, pos = new Float32Array(n * 6), end = new Float32Array(n * 2); for (let i = 0; i < n; i++) { for (let k = 0; k < 2; k++) { pos.set([hash(i, 81), hash(i, 82), hash(i, 83)], (i * 2 + k) * 3); end[i * 2 + k] = k; } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aE', new THREE.BufferAttribute(end, 1));
    this.rainMesh = new THREE.LineSegments(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uT: { value: 0 }, uC: { value: V() } },
      vertexShader: 'attribute float aE; uniform float uT; uniform vec3 uC; varying float vA; void main(){ vec3 box=vec3(44.,20.,44.); vec3 q=position*box; q+=vec3(uT*3.,-uT*17.,uT*1.2); q=mod(q-uC,box)-box*.5; vA=smoothstep(22.,12.,length(q.xz))*smoothstep(1.2,3.,length(q)); q+=uC-vec3(3.,-17.,1.2)*.034*aE; gl_Position=projectionMatrix*viewMatrix*vec4(q,1.); }',
      fragmentShader: 'varying float vA; void main(){ gl_FragColor=vec4(vec3(.72,.80,.90),.34*vA); }' }));
    this.rainMesh.frustumCulled = false; this.rainMesh.renderOrder = 9; this.rainMesh.visible = false; this.b.group.add(this.rainMesh);
  }

  // bread, thrown by hand: it turns in the air, and lies on the ground for a while
  loaves() { const g = new THREE.SphereGeometry(.2, 12, 8); g.scale(1.35, .72, 1); const m = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ color: '#c98a3c', roughness: .75 }), 150); m.castShadow = true; m.frustumCulled = false; this.b.group.add(m); return m; }
  toss(t) {
    const b = this.b, o = this.po ??= new THREE.Object3D();
    for (const { m, phases, x0, x1, z0, z1 } of this.breads) {
      m.visible = !b.hero && (!phases || phases.includes(b.phName)); if (!m.visible) continue;
      for (let j = 0; j < m.count; j++) {
        const per = 5 + 2 * hash(j, 71), T = t + hash(j, 72) * per, c = Math.floor(T / per), s = T % per, a = Math.min(1, s / 1.7), u = hash(j, c, 73), x = lerp(x0, x1, u) + (hash(j, c, 74) - .5) * 5 * a, z = lerp(z0, z1, a * (.8 + .4 * hash(j, c, 75))), y = 1.9 * (1 - a) + (5 + 2.5 * hash(j, c, 76)) * 4 * a * (1 - a) + .1, k = (b.wideNow ? 5 : 2.1) * smooth(s * 6) * (1 - smooth((s - per + .4) / .4));
        o.position.set(x, y + b.height(x, z), z); o.rotation.set(a * 9 + j, j, a * 5); o.scale.setScalar(Math.max(.001, k)); o.updateMatrix(); m.setMatrixAt(j, o.matrix);
      }
      m.instanceMatrix.needsUpdate = true;
    }
  }

  buildArrows() {
    if (!this.b.units.some(u => u.look.weapon === 'bow')) return;
    const g = new THREE.CylinderGeometry(.016, .016, .95, 4); g.rotateX(Math.PI / 2); this.arrows = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ color: '#e8d9b4', roughness: .8 }), 900); this.arrows.frustumCulled = false; this.arrows.castShadow = true; this.arrows.count = 0; this.b.group.add(this.arrows); this.o = new THREE.Object3D();
  }
  fly(t) { // archers shoot over the heads of whoever stands in front, at any enemy they can reach
    if (!this.arrows) return; let n = 0; const o = this.o, b = this.b, big = b.wideNow ? 3.2 : 1;
    if (!b.hero) for (const A of b.live) {
      if (A.u.look.weapon !== 'bow' || A.u.axe && b.axed(A.u) || A.R.al < .1 || !A.foe || A.gap > 78 || A.gap < 1) continue; const R = A.R, B = A.foe.R;
      for (let j = 0; j < 210 && n < 900; j++) {
        const per = 2.7 + .7 * hash(j, 61), T = t + hash(j, 62) * per, c = Math.floor(T / per), a = (T % per) / 1.9; if (a > 1) continue;
        const x0 = R.x + (hash(j, c, 63) - .5) * R.w, z0 = R.z + (hash(j, c, 64) - .5) * R.h, x1 = clamp(x0, B.x - B.w / 2, B.x + B.w / 2) + (hash(j, c, 65) - .5) * 9, z1 = B.z + (hash(j, c, 66) - .5) * B.h, D = Math.hypot(x1 - x0, z1 - z0); if (D > 110) continue;
        const at = k => [lerp(x0, x1, k), 1.7 * (1 - k) + D * .24 * 4 * k * (1 - k) + .2, lerp(z0, z1, k)], p = at(a), q = at(a + .02), g = b.height(p[0], p[2]);
        o.position.set(p[0], p[1] + g, p[2]); o.lookAt(q[0], q[1] + g, q[2]); o.scale.set(big, big, big * (b.wideNow ? 1 : 1.15)); o.updateMatrix(); this.arrows.setMatrixAt(n++, o.matrix);
      }
    }
    this.arrows.count = n; this.arrows.instanceMatrix.needsUpdate = true;
  }
}
