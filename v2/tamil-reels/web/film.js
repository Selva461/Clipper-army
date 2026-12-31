// From drawn scene to picture: several moments per frame added together (motion blur), shade in the corners, then the tones of film.
import * as THREE from 'three';

const full = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const ADD = `
uniform sampler2D tColor, tDepth; uniform float share, near, far, turn, strength; uniform vec2 lens; varying vec2 vUv;
float depthAt(vec2 p) { float z = texture2D(tDepth, p).x * 2. - 1.; return 2. * near * far / (far + near - z * (far - near)); }
vec3 placeAt(vec2 p) { float d = depthAt(p); return vec3((p * 2. - 1.) * lens * d, -d); }
void main() {
  vec3 at = placeAt(vUv), n = normalize(cross(dFdx(at), dFdy(at))); float open = 0., r = .34;
  if (-at.z < 40.) for (int i = 0; i < 12; i++) {                       // how much of the half sphere over this point is covered nearby
    float k = (float(i) + .5) / 12., a = float(i) * 2.399963 + turn + fract(52.9829 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) * 6.2832; vec2 step = vec2(cos(a), sin(a)) * sqrt(k) * r / (-at.z * lens) * .5;
    vec3 to = placeAt(vUv + step) - at; float far2 = dot(to, to); open += max(0., dot(to, n) - .02) / sqrt(far2 + 1e-4) * smoothstep(r * r, 0., far2);
  }
  gl_FragColor = vec4(texture2D(tColor, vUv).rgb * mix(vec3(1.), vec3(.16, .1, .12), clamp(open / 12. * strength, 0., .8)) * share, 1.);
}`;
const PRINT = 'uniform sampler2D tSum; varying vec2 vUv; void main() { gl_FragColor = vec4(texture2D(tSum, vUv).rgb, 1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}';

export class Film {
  constructor(renderer, w, h) {
    this.r = renderer; const half = { type: THREE.HalfFloatType, depthBuffer: false }, shot = samples => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) });
    this.fine = shot(4); this.quick = shot(0); this.sum = new THREE.WebGLRenderTarget(w, h, half); this.size = [w, h];
    this.add = new THREE.ShaderMaterial({ vertexShader: full, fragmentShader: ADD, uniforms: Object.fromEntries(['tColor', 'tDepth', 'share', 'near', 'far', 'turn', 'strength', 'lens'].map(k => [k, { value: k === 'lens' ? new THREE.Vector2() : null }])), blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, depthWrite: false, toneMapped: false });
    this.print = new THREE.ShaderMaterial({ vertexShader: full, fragmentShader: PRINT, uniforms: { tSum: { value: this.sum.texture } }, depthTest: false, depthWrite: false });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.add); this.quad.frustumCulled = false; this.flat = new THREE.Scene(); this.flat.add(this.quad); this.eye = new THREE.Camera();
  }
  open() { this.r.setRenderTarget(this.sum); this.r.setClearColor(0, 1); this.r.clear(); }
  // Moment `i` of `n`. With many moments each is nudged by part of a pixel, which smooths edges without extra samples.
  expose(scene, camera, i, n) {
    const [w, h] = this.size, many = n >= 6, to = many ? this.quick : this.fine, u = this.add.uniforms, r = this.r; if (many) camera.setViewOffset(w, h, (i * .618) % 1 - .5, (i * .3819 + .25) % 1 - .5, w, h);
    r.setRenderTarget(to); r.render(scene, camera); camera.clearViewOffset();
    u.tColor.value = to.texture; u.tDepth.value = to.depthTexture; u.share.value = 1 / n; u.near.value = camera.near; u.far.value = camera.far; u.turn.value = i * 1.7; u.strength.value = 4.2; const y = Math.tan(camera.fov * Math.PI / 360); u.lens.value.set(y * w / h, y);
    this.quad.material = this.add; r.autoClear = false; r.setRenderTarget(this.sum); r.render(this.flat, this.eye); r.autoClear = true;
  }
  close() { this.quad.material = this.print; this.r.setRenderTarget(null); this.r.render(this.flat, this.eye); }
}
