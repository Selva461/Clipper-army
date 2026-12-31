// The camera, the lamps and the renderer. An episode sets them anew for every frame.
import * as THREE from 'three';
import { V } from './kit.js';
import { wob } from './moves.js';

// sky, ground, ambient strength | key lamp: colour, strength, where from | side light: colour, strength, where from | fog colour, tone
const MOODS = {
  HALL_TUBE_ON: { sky: 0xf2f7ff, ground: 0xc9a27a, amb: .62, key: [0xfff3e0, 25, [1.2, 5.6, 5.4]], side: [0xbfe0ff, .9, [-4, 3, 2]], back: 0x1a1f2a, env: .22, exposure: .95 },
  DAY_BRIGHT: { sky: 0xfff6e6, ground: 0xd9a878, amb: .7, key: [0xffecc8, 30, [-2.6, 6, 6]], side: [0xffd9a8, .8, [4, 3, 3]], back: 0xffd9a0, env: .22, exposure: 1.05 },
  HORROR_DARK: { sky: 0x3557a8, ground: 0x0b1024, amb: .72, key: [0xaec4ff, 34, [-4, 4.4, 2.2]], side: [0x8fb0ff, 1.7, [3, 2.5, -4]], back: 0x050814, env: .1, exposure: 1.1 },
  BOSS_RED: { sky: 0xff3a2a, ground: 0x2a0204, amb: .4, key: [0xff2a1a, 40, [0, 1.2, 5.5]], side: [0xff6a3a, 1.8, [2, 3, -3]], back: 0x1a0203, env: .12, exposure: 1.05 },
  FLASHLIGHT_BEAM: { sky: 0x22335f, ground: 0x05070f, amb: .3, key: [0xffffff, 0, [0, 1, 0]], side: [0x4f7dff, .3, [3, 2.5, -4]], back: 0x03050b, env: .06, exposure: 1.1 },
  BLACKOUT: { sky: 0x1a2850, ground: 0x000000, amb: .3, key: [0x5a7cff, 9, [-4, 4, 2]], side: [0x3a5cff, .12, [3, 2, -4]], back: 0x010205, env: .02, exposure: 1.0 },
};

export class Stage {
  constructor(w, h) {
    this.w = w; this.h = h;
    const r = this.renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setSize(w, h); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.toneMapping = THREE.ACESFilmicToneMapping;
    this.scene = new THREE.Scene(); this.scene.background = new THREE.Color(); this.camera = new THREE.PerspectiveCamera(40, w / h, .03, 120);
    this.hemi = new THREE.HemisphereLight(); this.side = new THREE.DirectionalLight(); this.key = new THREE.SpotLight(0xffffff, 1, 40, .75, .6, 1.6);
    Object.assign(this.key.shadow.camera, { near: .3, far: 26 }); this.key.castShadow = true; this.key.shadow.mapSize.set(2048, 2048); this.key.shadow.bias = -.0005; this.key.shadow.normalBias = .02; this.key.shadow.radius = 4;
    this.scene.add(this.hemi, this.side, this.side.target, this.key, this.key.target); this.scene.environment = this.softboxes(); this.trauma = 0;
  }
  softboxes() {
    const s = new THREE.Scene(), box = (c, k, w, h, p) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(...p); m.lookAt(0, 0, 0); s.add(m); };
    s.add(new THREE.Mesh(new THREE.SphereGeometry(30, 24, 12), new THREE.MeshBasicMaterial({ color: 0x59606c, side: THREE.BackSide }))); box(0xffffff, 7, 9, 6, [3, 12, 4]); box(0xcfe4ff, 4, 4, 12, [-12, 4, 3]);
    return new THREE.PMREMGenerator(this.renderer).fromScene(s, .03).texture;
  }
  // Called once the scene is built. From then on reset() puts every object back where it stood, so no frame can leave a trace in the next.
  settle() { this.rest = []; this.scene.traverse(o => { if (!o.isLight && !o.isCamera && !o.target) this.rest.push([o, o.position.clone(), o.rotation.clone(), o.scale.clone(), o.visible]); }); }
  reset() { this.trauma = 0; this.roll = 0; this.shakeT = 0; for (const [o, p, r, s, v] of this.rest) { o.position.copy(p); o.rotation.copy(r); o.scale.copy(s); o.visible = v; } }
  // One of the MOODS; `about` moves its lamps so they stand round a subject, `k` dims everything.
  mood(name, about = [0, 0, 3], k = 1) {
    const m = MOODS[name], [x, y, z] = about; this.renderer.toneMappingExposure = m.exposure; this.scene.background.set(m.back).multiplyScalar(k); this.scene.environmentIntensity = m.env * k;
    this.hemi.color.set(m.sky); this.hemi.groundColor.set(m.ground); this.hemi.intensity = m.amb * k * 1.6;
    this.key.color.set(m.key[0]); this.key.intensity = m.key[1] * k; this.key.angle = .75; this.key.penumbra = .6; this.key.position.set(x + m.key[2][0], y + m.key[2][1], z + m.key[2][2]); this.key.target.position.set(x, y + .6, z);
    this.side.color.set(m.side[0]); this.side.intensity = m.side[1] * k; this.side.position.set(x + m.side[2][0], y + m.side[2][1], z + m.side[2][2]); this.side.target.position.set(x, y + 1, z);
  }
  beam(from, at, k, angle = .3) { this.key.color.set(0xfff8ea); this.key.intensity = k; this.key.angle = angle; this.key.penumbra = .25; this.key.position.set(...from); this.key.target.position.set(...at); }
  cam(from, at, fov = 40, roll = 0) { this.from = from; this.at = at; this.fov = fov; this.roll = roll; }
  shake(k, t) { this.trauma += k; this.shakeT = t; }
  render() {
    const c = this.camera, k = this.trauma, t = this.shakeT ?? 0; c.fov = this.fov; c.position.set(...this.from); c.up.set(0, 1, 0); c.lookAt(V(...this.at)); c.rotateZ(this.roll);
    if (k) { c.rotateX(wob(t, 1) * .06 * k); c.rotateY(wob(t, 2) * .06 * k); c.rotateZ(wob(t, 3) * .08 * k); }
    c.updateProjectionMatrix(); this.renderer.render(this.scene, c);
  }
  // Where a point of the world lands in the picture, for things drawn on top.
  toScreen(p) { const c = this.camera; c.fov = this.fov; c.position.set(...this.from); c.up.set(0, 1, 0); c.lookAt(V(...this.at)); c.rotateZ(this.roll); c.updateProjectionMatrix(); c.updateMatrixWorld(); const v = V(...p).project(c); return [(v.x + 1) / 2 * this.w, (1 - v.y) / 2 * this.h]; }
}
