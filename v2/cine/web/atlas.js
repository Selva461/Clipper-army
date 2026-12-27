// Campaign maps as real 3D relief: true elevation and sea depth, sunlit mountains, moving armies.
// 100 units = the framed width of the view; +x east, +z south.
import * as THREE from 'three';
import { Crowd } from './figures.js';
import { clamp, lerp, smooth, hash, ribbon } from './world.js';

const load = (url, srgb) => new Promise((ok, no) => new THREE.TextureLoader().load(url, t => { t.flipY = false; t.anisotropy = 8; ok(t); }, undefined, () => no(new Error('missing ' + url))));

export class Atlas {
  constructor(world, job) {
    this.w = world; this.job = job; this.group = new THREE.Group(); world.scene.add(this.group);
    this.u = { tNoise: world.shared.tNoise, uTime: world.shared.uTime, tM: { value: null }, tH: { value: null }, uPx: { value: new THREE.Vector2() }, uTop: { value: 1000 }, uSize: { value: new THREE.Vector2() }, uKm: { value: 1000 },
      tR: { value: [null, null, null, null] }, cR: { value: [0, 1, 2, 3].map(() => new THREE.Vector3()) }, aR: { value: [0, 0, 0, 0] } };
    this.mat = new THREE.MeshStandardMaterial({ roughness: .95, metalness: 0, envMapIntensity: .55 });
    this.mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, this.u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vG; varying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvG=uv; vW=position;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec2 vG; varying vec3 vW; uniform sampler2D tNoise,tM,tH; uniform vec2 uPx,uSize; uniform float uTime,uTop,uKm; uniform sampler2D tR[4]; uniform vec3 cR[4]; uniform float aR[4]; float gLand, gSea;
        float terr(float m, float a, vec2 g){ float n=texture2D(tNoise,g*3.).g; return a<=0.?0.:smoothstep(.5-.03,.5+.03,m)*smoothstep(0.,.16,a*1.25-n*.25-(1.-m)*.9*(1.-a)); }`)
        .replace('#include <color_fragment>', `
          vec3 mk=texture2D(tM,vG).rgb; float land=smoothstep(.42,.58,mk.r); float h=texture2D(tH,vG).r; gLand=land;
          vec4 n1=texture2D(tNoise,vG*vec2(4.,3.)), n2=texture2D(tNoise,vG*vec2(17.,13.)), n3=texture2D(tNoise,vG*vec2(60.,45.));
          float e=clamp(h/uTop,0.,1.2)+(n2.g-.5)*.10;
          vec3 g=mix(vec3(.265,.255,.115),vec3(.43,.345,.185),smoothstep(.0,.30,e+(n1.r-.5)*.55)); g=mix(g,vec3(.36,.255,.15),smoothstep(.22,.55,e)); g=mix(g,vec3(.31,.275,.25),smoothstep(.5,.8,e)); 
          g=mix(g,vec3(.92,.94,.97),smoothstep(2100.,2900.,h+(n3.g-.5)*900.)*smoothstep(.55,.85,normalize(vNormal).y+.35)); g*=.80+.28*n3.g+.14*n2.b;
          g=mix(g,vec3(.10,.23,.29),smoothstep(.25,.75,mk.g)*.85);
          float d=clamp(-h/3200.,0.,1.); vec3 sea=mix(vec3(.050,.215,.255),vec3(.012,.070,.135),smoothstep(0.,.30,d)); sea=mix(sea,vec3(.004,.026,.066),smoothstep(.2,1.,d)); sea+=vec3(.05,.17,.17)*smoothstep(.12,.55,mk.b)*.75; sea*=.86+.28*n2.r;
          float foam=smoothstep(.30,.46,mk.b)*(1.-land)*smoothstep(.52,.70,texture2D(tNoise,vG*vec2(40.,30.)+uTime*.004).g+.10*sin(mk.b*70.-uTime*1.6)); sea+=foam*.20; gSea=1.-land;
          for(int i=0;i<4;i++){ float m= i==0?texture2D(tR[0],vG).r : i==1?texture2D(tR[1],vG).r : i==2?texture2D(tR[2],vG).r : texture2D(tR[3],vG).r; float a=terr(m,aR[i],vG); float lum=dot(g,vec3(.3,.6,.1));
            g=mix(g,cR[i]*(.30+2.1*lum),a*.62*land); float edge=(1.-smoothstep(.0,.055,abs(m-.535)))*step(.001,aR[i])*smoothstep(.7,1.,aR[i]); g=mix(g,cR[i]*1.7+.10,edge*.85*land); }
          float rim=smoothstep(.98,.72,max(abs(vG.x*2.-1.),abs(vG.y*2.-1.)));
          diffuseColor.rgb=mix(vec3(.006,.010,.018),mix(sea,g,land),rim);`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(.95,.34,gSea);')
        .replace('#include <normal_fragment_maps>', `{ float hl=texture2D(tH,vG-vec2(uPx.x,0.)).r, hr=texture2D(tH,vG+vec2(uPx.x,0.)).r, hu=texture2D(tH,vG-vec2(0.,uPx.y)).r, hd=texture2D(tH,vG+vec2(0.,uPx.y)).r;
          float k=4.4/uTop/(uSize.x*uPx.x*2.); vec3 nn=normalize(vec3((max(hl,0.)-max(hr,0.))*k,1.,(max(hu,0.)-max(hd,0.))*k));
          vec2 w=(texture2D(tNoise,vG*vec2(26.,20.)+vec2(uTime*.0035,uTime*.002)).rg+texture2D(tNoise,vG*vec2(61.,47.)-vec2(uTime*.004,-uTime*.003)).gb-1.)*.16; nn=mix(nn,normalize(vec3(w.x,1.,w.y)),gSea); normal=normalize((viewMatrix*vec4(nn,0.)).xyz); }`);
    };
    const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); blank.needsUpdate = true; this.blank = blank; this.u.tR.value = [blank, blank, blank, blank];
    this.crowds = {}; for (const [n, l] of Object.entries(job.tokens)) this.crowds[n] = [new Crowd(this.group, l, 12, world.shared), l.flag ? new Crowd(this.group, { ...l, weapon: 'standard', shield: null }, 4, world.shared) : null];
    this.cache = {}; this.extra = new THREE.Group(); this.group.add(this.extra); this.town = this.makeTown(); this.ship = this.makeShip();
  }
  makeTown() { // a handful of tiled houses, a temple and a wall: one merged look per city marker
    const g = new THREE.Group(), wall = new THREE.MeshStandardMaterial({ color: 0xd9c8a2, roughness: .9 }), roof = new THREE.MeshStandardMaterial({ color: 0xa2492c, roughness: .8 }), add = (geo, m, x, y, z, ry = 0) => { const q = new THREE.Mesh(geo, m); q.position.set(x, y, z); q.rotation.y = ry; q.castShadow = q.receiveShadow = true; g.add(q); };
    const prism = (w, h, d) => { const s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(0, h); const e = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false }); e.translate(0, 0, -d / 2); return e; };
    for (let i = 0; i < 11; i++) { const a = i * 2.4, r = .28 + .068 * i, w = .20 + .10 * hash(i, 3), h = .15 + .13 * hash(i, 4); add(new THREE.BoxGeometry(w, h, w * 1.3), wall, Math.cos(a) * r, h / 2, Math.sin(a) * r, a); add(prism(w * 1.16, .10, w * 1.45), roof, Math.cos(a) * r, h, Math.sin(a) * r, a); }
    add(new THREE.BoxGeometry(.44, .07, .62), wall, 0, .035, 0); for (const x of [-.16, 0, .16]) for (const z of [-.24, -.08, .08, .24]) add(new THREE.CylinderGeometry(.027, .032, .27, 8), wall, x, .2, z); add(prism(.5, .15, .68), roof, 0, .335, 0);
    const rim = new THREE.TorusGeometry(1.13, .05, 4, 30); rim.rotateX(Math.PI / 2); rim.scale(1, 2.6, 1); add(rim, wall, 0, .07, 0); for (let i = 0; i < 6; i++) add(new THREE.CylinderGeometry(.085, .1, .34, 8), wall, Math.cos(i * 1.047) * 1.13, .17, Math.sin(i * 1.047) * 1.13); return g;
  }
  makeShip() {
    const g = new THREE.Group(), wood = new THREE.MeshStandardMaterial({ color: 0x5a3519, roughness: .8 }), hull = new THREE.SphereGeometry(1, 20, 10, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2); hull.scale(.42, .42, 1.9); const add = (geo, m, x, y, z, rx = 0, rz = 0) => { const q = new THREE.Mesh(geo, m); q.position.set(x, y, z); q.rotation.set(rx, 0, rz); q.castShadow = true; g.add(q); return q; };
    wood.side = THREE.DoubleSide; add(hull, wood, 0, .36, 0); add(new THREE.BoxGeometry(.62, .05, 3.1), wood, 0, .34, 0); add(new THREE.CylinderGeometry(.035, .045, 2.1, 6), wood, 0, 1.35, .1); add(new THREE.TorusGeometry(.42, .06, 6, 12, 2.2), wood, 0, .68, -1.72, 0, 0).rotation.y = Math.PI / 2;
    const sail = new THREE.PlaneGeometry(1.7, 1.2, 10, 6), p = sail.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, .34 * Math.cos(p.getX(i) / 1.7 * 2.6) * Math.cos(p.getY(i) / 1.2 * 2)); sail.computeVertexNormals(); this.sailM = new THREE.MeshStandardMaterial({ color: 0xffffff, side: THREE.DoubleSide, roughness: .9 }); add(sail, this.sailM, 0, 1.6, .12);
    for (let i = 0; i < 9; i++) for (const s of [1, -1]) add(new THREE.CylinderGeometry(.013, .02, 1.0, 4), wood, .72 * s, .2, -1.2 + i * .3, 0, 1.15 * s); g.scale.setScalar(1.15); g.visible = false; this.group.add(g); return g;
  }
  async setView(seg) {
    const g = seg.geo; if (!this.cache[g.key]) this.cache[g.key] = await this.terrain(seg); const T = this.cache[g.key];
    for (const c of Object.values(this.cache)) c.mesh.visible = c === T; this.T = T; Object.assign(this.u.tM, { value: T.tM }); this.u.tH.value = T.tH; this.u.uPx.value.set(1 / g.w, 1 / g.h); this.u.uTop.value = g.top; this.u.uSize.value.set(T.W, T.D);
    this.tints = seg.items.filter(i => i.k === 'tint').slice(0, 4); const tex = await Promise.all(this.tints.map(i => (T.r[i.region] ??= load('/atlas/' + g.tints[i.region]))));
    this.u.tR.value = [0, 1, 2, 3].map(i => tex[i] || this.blank); this.tints.forEach((i, k) => { const c = new THREE.Color(i.color); this.u.cR.value[k].set(c.r, c.g, c.b); });
    this.extra.traverse(o => { if (o.userData.own) { o.geometry.dispose(); o.material.dispose(); } }); this.extra.clear();
    this.routes = seg.items.filter(i => i.k === 'route').map(i => { const m = ribbon(i.pts, 1.25, i.color, (x, z) => this.height(x, z), .16, 2.6), c = new THREE.Color(i.color); m.userData.u.uCol.value.setRGB(c.r * 1.5 + .03, c.g * 1.5 + .03, c.b * 1.5 + .03); m.material.depthTest = false; m.userData.own = true; this.extra.add(m); const curve = new THREE.CatmullRomCurve3(i.pts.map(p => new THREE.Vector3(p[0], 0, p[1])), false, 'centripetal'); return { i, m, curve, L: curve.getLength() }; });
    this.towns = seg.items.filter(i => i.k === 'mark').map(i => { const t = this.town.clone(); const [x, z] = this.ashore(i.at); t.position.set(x, this.height(x, z) - .02, z); this.extra.add(t); return { i, t }; });
    this.rings = seg.items.filter(i => i.k === 'pulse' || i.k === 'swords').map(i => { const geo = new THREE.RingGeometry(.86, 1, 64); geo.rotateX(-Math.PI / 2); const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, .35, .16), transparent: true, depthTest: false, depthWrite: false })); m.userData.own = true; m.position.set(i.at[0], this.height(...i.at) + .2, i.at[1]); this.extra.add(m); return { i, m }; });
  }
  ashore([x, z]) { if (this.land(x, z)) return [x, z]; for (let r = .3; r < 3; r += .3) for (let a = 0; a < 6.28; a += .5) { const X = x + Math.cos(a) * r, Z = z + Math.sin(a) * r; if (this.land(X, Z)) return [X, Z]; } return [x, z]; }
  async terrain(seg) {
    const g = seg.geo, W = 100 * g.margin, D = W * g.h / g.w, buf = new Float32Array(await (await fetch(`/atlas/${g.key}-h.bin`)).arrayBuffer()), tM = await load(`/atlas/${g.key}-mask.png`);
    const tH = new THREE.DataTexture(buf, g.w, g.h, THREE.RedFormat, THREE.FloatType); this.w.renderer.extensions.get('OES_texture_float_linear'); tH.minFilter = tH.magFilter = THREE.LinearFilter; tH.needsUpdate = true;
    const draft = this.job.quality === 'draft', nx = draft ? 640 : 1024, nz = Math.round(nx * g.h / g.w), geo = new THREE.PlaneGeometry(W, D, nx, nz); geo.rotateX(-Math.PI / 2); const p = geo.attributes.position, T = { W, D, buf, g, tM, tH, r: {}, k: 3.4 / g.top };
    for (let i = 0; i < p.count; i++) { p.setY(i, this.sample(T, p.getX(i), p.getZ(i))); } geo.computeVertexNormals(); const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, p.getX(i) / W + .5, p.getZ(i) / D + .5);
    T.mesh = new THREE.Mesh(geo, this.mat); T.mesh.castShadow = T.mesh.receiveShadow = true; T.mesh.frustumCulled = false; this.group.add(T.mesh); return T;
  }
  raw(T, x, z) { const g = T.g, X = clamp((x / T.W + .5) * g.w - .5, 0, g.w - 1.001), Y = clamp((z / T.D + .5) * g.h - .5, 0, g.h - 1.001), i = Math.floor(X), j = Math.floor(Y), u = X - i, v = Y - j, b = T.buf, q = j * g.w + i; return lerp(lerp(b[q], b[q + 1], u), lerp(b[q + g.w], b[q + g.w + 1], u), v); }
  sample(T, x, z) { const h = this.raw(T, x, z); return h > 0 ? h * T.k + .10 : Math.max(-.12, h * .02); }
  height(x, z) { return Math.max(0, this.sample(this.T, x, z)); }
  land(x, z) { return this.raw(this.T, x, z) > 0; }
  update(seg, t) {
    const w = this.w, p = clamp(t / seg.dur), e = smooth(p), cam = w.camera, tall = w.h > w.w; w.shared.uTime.value = t + seg.clock;
    // camera: a slow crane push that leans toward whatever the scene is about
    let fx = 0, fz = 0, n = 0; for (const i of seg.items) { if (i.k === 'route') { const q = i.pts[i.pts.length - 1]; fx += q[0]; fz += q[1]; n++; } if (i.at) { fx += i.at[0]; fz += i.at[1]; n++; } } if (n) { fx /= n; fz /= n; } fx = clamp(fx, -24, 24); fz = clamp(fz, -13, 13);
    const all = seg.items.flatMap(i => i.k === 'route' ? i.pts : i.at ? [i.at] : []), side = j => [Math.min(...all.map(p => p[j])), Math.max(...all.map(p => p[j]))]; let need = 0;
    if (tall && all.length) { const [a, b] = side(0), [c, d] = side(1); fx = clamp((a + b) / 2, -24, 24); fz = clamp((c + d) / 2 + 9, -13, 16); need = Math.min(92, (b - a + 9) / .62); }     // upright there is little room: everything named stays in the picture, and above the spoken words
    const title = seg.items.some(i => i.k === 'title'), lead = tall ? .95 : lerp(.22, .55, e), cx = fx * lead, cz = fz * lead + (title ? 5 : 0), fov = 27, width = tall ? Math.max(62 - 8 * e, need) : 97 - 17 * e, dist = width / 2 / Math.tan(fov * Math.PI / 360) / (w.w / w.h) * (tall ? .62 : 1), tilt = lerp(1.08, .86, e), az = lerp(-.07, .09, p) * (hash(seg.index, 2) > .5 ? 1 : -1);
    cam.fov = fov; cam.near = 1; cam.far = 900; cam.position.set(cx + Math.sin(az) * Math.cos(tilt) * dist, Math.sin(tilt) * dist, cz + Math.cos(az) * Math.cos(tilt) * dist); cam.lookAt(cx, 0, cz); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    w.focus = dist; w.aperture = .9; w.shadowAround(cx, 0, cz, 74, 160); w.sun.shadow.normalBias = .05; w.fill.intensity = 0;
    this.tints.forEach((i, k) => { this.u.aR.value[k] = clamp((t - i.t0) / 2.4); }); for (let k = this.tints.length; k < 4; k++) this.u.aR.value[k] = 0;
    for (const { i, t: m } of this.towns) { const k = clamp((t - i.t0) / .55), s = k <= 0 ? 0 : 1 + 2.2 * Math.pow(k - 1, 3) + 1.2 * Math.pow(k - 1, 2); m.visible = s > .01; m.scale.setScalar(Math.max(.001, s) * 1.15); }
    for (const { i, m } of this.rings) { const q = ((t - i.t0) % 1.8) / 1.8; m.visible = t > i.t0; m.scale.setScalar(.8 + 3.0 * Math.sqrt(Math.max(0, q))); m.material.opacity = Math.pow(1 - q, 1.3); }
    for (const c of Object.values(this.crowds)) { c[0].begin(); c[1]?.begin(); } this.ship.visible = false;
    for (const r of this.routes) { const k = smooth((t - r.i.t0) / (r.i.t1 - r.i.t0)); r.m.visible = t > r.i.t0; r.m.userData.u.uHead.value = k; r.m.userData.u.uTime.value = t; if (t > r.i.t0 - .4 && !r.i.plan) this.march(r, k, t); }
    for (const c of Object.values(this.crowds)) { c[0].end(); c[1]?.end(); }
  }
  march(r, k, t) { // the army itself, walking (or sailing) at the head of its arrow
    const u = clamp(k + .012), a = r.curve.getPointAt(clamp(u)), b = r.curve.getPointAt(clamp(u + .01)), c = r.curve.getPointAt(clamp(u - .01)), dx = b.x - c.x, dz = b.z - c.z, L = Math.hypot(dx, dz) || 1, h = Math.atan2(dx, dz), moving = k > .001 && k < .999 ? 1 : 0, look = this.job.tokens[r.i.token], big = look.mount ? .95 : 1.35, C = this.crowds[r.i.token];
    if (!this.land(a.x, a.z)) { const s = this.ship; s.visible = true; s.position.set(a.x, .1 + .06 * Math.sin(t * 2.1), a.z); s.rotation.set(.05 * Math.sin(t * 1.7), h, .05 * Math.sin(t * 1.3)); this.sailM.color.set(r.i.color); return; }
    const spots = look.mount ? [[0, 0], [-1.1, -1.7], [1.1, -1.7], [0, -3.2]] : [[0, .4], [-.8, -.4], [.8, -.4], [-.8, -1.5], [.8, -1.5], [0, -1.0]];
    spots.forEach(([x, z], i) => { const X = a.x + (dz / L) * x * big + (dx / L) * z * big, Z = a.z - (dx / L) * x * big + (dz / L) * z * big, r1 = .2 + .13 * i, bearer = C[1] && i === 0; (bearer ? C[1] : C[0]).put(1, [X, this.height(X, Z) + .02, Z, h], [k * r.L / .62 / big + i, moving, 0, 0], [r1, .5, big, 0]); });
  }
  labels(ui, seg, t) {
    const cam = this.w.camera, inA = (i, d = .5) => smooth((t - i.t0) / d) * smooth((seg.dur - t) / .4), v = new THREE.Vector3();
    for (const i of seg.items) { if (i.k === 'mark') ui.plate([i.at[0], this.height(...i.at) + .5, i.at[1]], cam, i.label, i.color, inA(i), { size: 1.08, lift: 40 });
      if (i.k === 'swords') { ui.plate([i.at[0], this.height(...i.at) + .3, i.at[1]], cam, i.label.split(',')[0], '#d23a24', inA(i), { sub: i.label.split(',')[1]?.trim() || '', size: 1.15, lift: 54 }); }
      if (i.k === 'box') ui.stat(i.lines, inA(i, .6)); if (i.k === 'date') ui.date(i.text, inA(i, .7)); if (i.k === 'title') ui.title(i.big, i.small, inA(i, .9), ui.tall ? .46 : .74); }
    for (const [s, x, z, size] of seg.names) { v.set(x, .3, z).project(cam); if (Math.abs(v.x) > .93 || Math.abs(v.y) > .9 || v.z > 1) continue; const sea = /[a-z]/.test(s) && s.includes(' '), px = size * .82 * ui.u, X = (v.x * .5 + .5) * ui.w, Y = (-v.y * .5 + .5) * ui.h, hw = s.length * px * .42; if (ui.boxes.some(b => X + hw > b[0] && X - hw < b[0] + b[2] && Y + px > b[1] && Y - px < b[1] + b[3] + 50 * ui.u)) continue; ui.text(s, (v.x * .5 + .5) * ui.w, (-v.y * .5 + .5) * ui.h, sea ? 'italic' : 'name', px, { color: sea ? '#bcd6dc' : '#fff4d8', a: sea ? .55 : .50, track: sea ? 2 : px * .22, shadow: .5 }); }
  }
}
