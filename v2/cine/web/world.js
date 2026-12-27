// The camera, light, air and film look shared by battle scenes and maps.
import * as THREE from 'three';

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const smooth = k => (k = clamp(k), k * k * (3 - 2 * k));
export const hash = (a, b = 0, c = 0) => { let h = Math.imul(a | 0, 374761393) ^ Math.imul(b | 0, 668265263) ^ Math.imul(c | 0, 2147483647 ^ 0x5bd1e995); h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16; h = Math.imul(h, 2246822519); h ^= h >>> 13; return (h >>> 0) / 4294967296; };

// tileable noise, used by ground, clouds, water and dust. r: broad, g: medium, b: fine, a: ridged
export function noiseTexture(n = 512, seed = 5) {
  const data = new Uint8Array(n * n * 4);
  const layer = (freq, s) => { // periodic value noise
    const g = new Float32Array(freq * freq); for (let i = 0; i < g.length; i++) g[i] = hash(i, s, seed);
    return (x, y) => { const X = x * freq, Y = y * freq, i = Math.floor(X), j = Math.floor(Y), u = smooth(X - i), v = smooth(Y - j), G = (a, b) => g[(b % freq) * freq + (a % freq)];
      return lerp(lerp(G(i, j), G(i + 1, j), u), lerp(G(i, j + 1), G(i + 1, j + 1), u), v); };
  };
  const fb = (f0, oct, s) => { const L = [...Array(oct)].map((_, k) => layer(f0 << k, s + k)); return (x, y) => { let a = 0, w = .5, t = 0; for (const l of L) { a += l(x, y) * w; t += w; w *= .5; } return a / t; }; };
  const A = fb(4, 5, 1), Bn = fb(12, 4, 20), C = fb(48, 3, 40), D = fb(6, 5, 60);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const u = x / n, v = y / n, i = (y * n + x) * 4;
    data[i] = 255 * clamp((A(u, v) - .5) * 1.7 + .5); data[i + 1] = 255 * clamp((Bn(u, v) - .5) * 1.7 + .5);
    data[i + 2] = 255 * clamp((C(u, v) - .5) * 1.7 + .5); data[i + 3] = 255 * (1 - Math.abs(D(u, v) * 2 - 1));
  }
  const t = new THREE.DataTexture(data, n, n, THREE.RGBAFormat);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
  return t;
}

// sun: azimuth/elevation in degrees; colours are linear light
export const MOODS = {
  dawn:   { az: 118, el: 13, sun: [4.9, 3.75, 2.65], sky: [.15, .33, .72], hor: [1.0, .74, .50], amb: 1.08, fog: .0016, cloud: .5, expo: 1.1 },
  day:    { az: 140, el: 33, sun: [5.0, 4.2, 3.15], sky: [.09, .30, .78], hor: [.66, .77, .86], amb: 1.15, fog: .0011, cloud: .45, expo: .95 },
  haze:   { az: 205, el: 22, sun: [4.9, 3.85, 2.75], sky: [.17, .35, .66], hor: [.92, .78, .56], amb: 1.1, fog: .0026, cloud: .55, expo: 1.04 },
  mist:   { az: 118, el: 17, sun: [3.1, 2.75, 2.3], sky: [.34, .42, .54], hor: [.74, .74, .72], amb: 1.25, fog: .017, cloud: .8, expo: 1.0 },
  dusk:   { az: 248, el: 8, sun: [4.6, 3.25, 2.15], sky: [.13, .23, .52], hor: [.95, .62, .42], amb: .85, fog: .0026, cloud: .62, expo: 1.08 },
  night:  { az: 215, el: 34, sun: [.62, .82, 1.25], sky: [.012, .022, .055], hor: [.045, .065, .11], amb: .6, fog: .002, cloud: .5, expo: 2.0 },
  thunder: { az: 205, el: 42, sun: [.85, .98, 1.25], sky: [.045, .065, .10], hor: [.12, .15, .20], amb: .95, fog: .0042, cloud: .95, expo: 1.55 },
  storm:  { az: 205, el: 38, sun: [1.75, 1.75, 1.8], sky: [.20, .24, .29], hor: [.40, .44, .47], amb: 1.25, fog: .0052, cloud: .95, expo: 1.12 },
  atlas:  { az: 318, el: 36, sun: [4.4, 3.8, 3.0], sky: [.10, .20, .34], hor: [.46, .52, .56], amb: .9, fog: 0, cloud: 0, expo: 1.0 },
};

const SKY = /* glsl */`
uniform vec3 uSunDir, uSunCol, uSkyCol, uHorCol; uniform float uCloud, uTime; uniform sampler2D tNoise;
vec3 skyCol(vec3 d, bool clouds){
  float h=max(d.y,0.), s=max(dot(d,uSunDir),0.);
  vec3 c=mix(uHorCol,uSkyCol,1.-exp(-h*4.2));
  c+=uSunCol*(pow(s,6.)*.035+pow(s,48.)*.09);
  if(clouds && d.y>.015){
    vec2 p=d.xz/(d.y+.11); float t=uTime*.0016;
    float n=texture2D(tNoise,p*.050+t).r*.62+texture2D(tNoise,p*.17-t).g*.28+texture2D(tNoise,p*.52+t).b*.10;
    float n2=texture2D(tNoise,(p+uSunDir.xz*.35)*.050+t).r*.62+texture2D(tNoise,(p+uSunDir.xz*.35)*.17-t).g*.28+.05;
    float k=smoothstep(1.-uCloud,1.-uCloud+.30,n)*smoothstep(.015,.22,d.y);
    vec3 lit=mix(uHorCol*.62+uSkyCol*.25, uHorCol*.8+uSunCol*.17, clamp(.55+(n-n2)*4.,0.,1.));
    c=mix(c,lit,k*.88);
  }
  return c;
}`;

const FSQ = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';

export class World {
  constructor(w, h, { samples = 4, ao = 10, dof = 28, shadow = 4096 } = {}) {
    this.w = w; this.h = h;
    const r = this.renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setPixelRatio(1); r.setSize(w, h); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(35, w / h, .3, 9000);
    this.shared = { uTime: { value: 0 }, uTac: { value: 0 }, tNoise: { value: noiseTexture() } };
    this.skyU = { uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uSunCol: { value: new THREE.Vector3() }, uSkyCol: { value: new THREE.Vector3() }, uHorCol: { value: new THREE.Vector3() }, uCloud: { value: .5 }, uTime: this.shared.uTime, tNoise: this.shared.tNoise };
    this.sun = new THREE.DirectionalLight(0xffffff, 1); this.sun.castShadow = true; this.sun.shadow.mapSize.set(shadow, shadow); this.sun.shadow.bias = -.0006; this.sun.shadow.normalBias = .06; this.sun.shadow.radius = 2.2;
    this.scene.add(this.sun, this.sun.target);
    this.fill = new THREE.DirectionalLight(0xffffff, .5); this.scene.add(this.fill, this.fill.target);     // a soft light beside the camera, so faces on the shadow side stay readable
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x6b5433, .5); this.scene.add(this.hemi);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(7000, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: this.skyU,
      vertexShader: 'varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: SKY + 'varying vec3 vD; void main(){ vec3 d=normalize(vD); vec3 c=skyCol(d,true); float s=max(dot(d,uSunDir),0.); c+=uSunCol*smoothstep(.99965,.9999,s)*6.; gl_FragColor=vec4(c,1.); }' }));
    dome.frustumCulled = false; dome.renderOrder = -10; this.dome = dome; this.scene.add(dome);
    this.initPost(samples, ao, dof);
    this.focus = 20; this.aperture = 0; this.fade = 1; this.fogOn = 1; this.vig = 1;
  }
  setMood(name) {
    const m = this.mood = typeof name === 'string' ? MOODS[name] : name, a = m.az * Math.PI / 180, e = m.el * Math.PI / 180;
    const d = this.sunDir = new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
    const u = this.skyU; u.uSunDir.value.copy(d); u.uSunCol.value.set(...m.sun); u.uSkyCol.value.set(...m.sky); u.uHorCol.value.set(...m.hor); u.uCloud.value = m.cloud;
    this.sun.color.setRGB(...m.sun); this.sun.intensity = 1;
    this.hemi.color.setRGB(m.sky[0] * .7 + m.hor[0] * .3, m.sky[1] * .7 + m.hor[1] * .3, m.sky[2] * .7 + m.hor[2] * .3); this.hemi.groundColor.setRGB(.30, .22, .13); this.hemi.intensity = .72 * m.amb;
    const s = new THREE.Scene(), dome = this.dome; s.add(dome); dome.scale.setScalar(.01);
    const g = new THREE.PMREMGenerator(this.renderer); if (this.envRT) this.envRT.dispose();
    this.envRT = g.fromScene(s, 0, .1, 200); g.dispose(); dome.scale.setScalar(1); this.scene.add(dome);
    this.scene.environment = this.envRT.texture; this.scene.environmentIntensity = .75 * m.amb;
  }
  // fit the shadow map around the part of the scene the shot is about
  shadowAround(x, y, z, radius, depth = 400) {
    const c = this.sun.shadow.camera; c.left = c.bottom = -radius; c.right = c.top = radius; c.near = 1; c.far = depth * 2; c.updateProjectionMatrix();
    this.sun.target.position.set(x, y, z); this.sun.position.set(x, y, z).addScaledVector(this.sunDir, depth); this.sun.target.updateMatrixWorld();
    this.sun.shadow.normalBias = Math.max(.03, radius * .0011);
  }
  initPost(samples, ao, dof) {
    const { w, h } = this, H = { type: THREE.HalfFloatType, depthBuffer: false }, rt = (a, b, o = H) => new THREE.WebGLRenderTarget(Math.round(a), Math.round(b), o);
    this.rtS = rt(w, h, { type: THREE.HalfFloatType, samples, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) });
    this.rtAO = rt(w / 2, h / 2); this.rtAO2 = rt(w / 2, h / 2); this.rtA = rt(w, h); this.rtB = rt(w, h);
    this.rtQ = rt(w / 4, h / 4); this.rtQ2 = rt(w / 4, h / 4); this.rtE = rt(w / 16, h / 16); this.rtE2 = rt(w / 16, h / 16); this.rtR = rt(w / 4, h / 4);
    this.rtAcc = rt(w, h, { type: THREE.FloatType, depthBuffer: false });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.quad); this.qc = new THREE.Camera();
    const pass = (uniforms, fragmentShader, extra = {}) => new THREE.ShaderMaterial({ uniforms, vertexShader: FSQ, fragmentShader: 'varying vec2 vUv;\n' + fragmentShader, depthTest: false, depthWrite: false, ...extra });
    const cam = this.camU = { tD: { value: this.rtS.depthTexture }, uPI: { value: new THREE.Matrix4() }, uP: { value: new THREE.Matrix4() }, uVI: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Vector3() }, uNF: { value: new THREE.Vector2() }, uRes: { value: new THREE.Vector2(w, h) } };
    const POS = 'uniform sampler2D tD; uniform mat4 uPI,uP,uVI; uniform vec3 uCam; uniform vec2 uNF,uRes; vec3 vpos(vec2 uv){ vec4 p=uPI*vec4(vec3(uv,texture2D(tD,uv).x)*2.-1.,1.); return p.xyz/p.w; }\n';
    this.pAO = pass({ ...cam, uRad: { value: 1 } }, POS + `uniform float uRad;
      void main(){ vec3 p=vpos(vUv); if(-p.z>uNF.y*.6){ gl_FragColor=vec4(1.,-p.z,0.,1.); return; }
        vec2 e=2./uRes; vec3 r=vpos(vUv+vec2(e.x,0.)),l=vpos(vUv-vec2(e.x,0.)),u=vpos(vUv+vec2(0.,e.y)),d=vpos(vUv-vec2(0.,e.y));
        vec3 dx=abs(r.z-p.z)<abs(l.z-p.z)?r-p:p-l, dy=abs(u.z-p.z)<abs(d.z-p.z)?u-p:p-d; vec3 n=normalize(cross(dx,dy));
        float R=uRad*clamp(-p.z*.06,.35,6.), occ=0., a0=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.2831;
        for(int i=0;i<${ao};i++){ float k=(float(i)+.5)/${ao}.; float a=a0+float(i)*2.39996; vec2 o=vec2(cos(a),sin(a))*sqrt(k)*R*uP[1][1]*.5/-p.z; o.x*=uRes.y/uRes.x;
          vec3 q=vpos(vUv+o)-p; float len=length(q); occ+=max(0.,dot(n,q)/max(len,1e-3)-.12)*smoothstep(R*2.,R*.3,len); }
        gl_FragColor=vec4(clamp(1.-occ/${ao}.*2.1,0.,1.),-p.z,0.,1.); }`);
    this.pAOb = pass({ t: { value: null }, uE: { value: new THREE.Vector2(2 / w, 2 / h) } }, `uniform sampler2D t; uniform vec2 uE;
      void main(){ vec2 c=texture2D(t,vUv).xy; float s=0.,ww=0.; for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++){ vec2 v=texture2D(t,vUv+vec2(x,y)*uE).xy; float k=exp(-abs(v.y-c.y)/(c.y*.02+.05)); s+=v.x*k; ww+=k; } gl_FragColor=vec4(s/ww,c.y,0.,1.); }`);
    this.pAir = pass({ ...cam, ...this.skyU, t: { value: this.rtS.texture }, tAO: { value: this.rtAO2.texture }, uFog: { value: 0 } }, POS + SKY + `uniform sampler2D t,tAO; uniform float uFog;
      void main(){ vec4 c=texture2D(t,vUv); vec3 p=vpos(vUv); float d=length(p); vec3 wp=(uVI*vec4(p,1.)).xyz, dir=normalize(wp-uCam);
        if(d<uNF.y*.6){ float ao=texture2D(tAO,vUv).x; c.rgb*=mix(vec3(.34,.29,.27)*ao+ao*.66,vec3(1.),ao);
          float hf=exp(-max(wp.y+uCam.y,0.)*.012); float f=1.-exp(-pow(d*uFog,1.25)*hf); vec3 fd=normalize(vec3(dir.x,max(dir.y,.02),dir.z)); c.rgb=mix(c.rgb,skyCol(fd,false),clamp(f,0.,.97)); }
        gl_FragColor=vec4(min(c.rgb,vec3(30.)),d); }`);
    this.pDof = pass({ t: { value: this.rtA.texture }, uF: { value: 20 }, uA: { value: 0 }, uAsp: { value: h / w } }, `uniform sampler2D t; uniform float uF,uA,uAsp;
      float coc(float d){ return clamp(uA*abs(1./uF-1./max(d,.1)),0.,.016); }
      void main(){ vec4 c=texture2D(t,vUv); float r0=coc(c.a); vec3 s=c.rgb; float w=1.; if(uA>0.) for(int i=0;i<${dof};i++){ float k=(float(i)+.6)/${dof}.; float a=float(i)*2.39996; float R=.016*sqrt(k);
          vec2 o=vec2(cos(a)*uAsp,sin(a))*R; vec4 q=texture2D(t,vUv+o); float rq=coc(q.a); float r=q.a>c.a?min(rq,max(r0*1.3,.0)):rq; float m=smoothstep(R-.0022,R+.0006,r); s+=q.rgb*m; w+=m; }
        gl_FragColor=vec4(s/w,c.a); }`);
    this.pBright = pass({ t: { value: this.rtB.texture }, uE: { value: new THREE.Vector2(1 / w, 1 / h) } }, `uniform sampler2D t; uniform vec2 uE; void main(){ vec3 s=vec3(0.); for(int x=0;x<2;x++)for(int y=0;y<2;y++) s+=min(texture2D(t,vUv+(vec2(x,y)*2.-1.)*uE).rgb,vec3(12.)); s*=.25; float l=dot(s,vec3(.3,.6,.1)); gl_FragColor=vec4(s*smoothstep(.9,2.4,l),1.); }`);
    this.pBlur = pass({ t: { value: null }, uD: { value: new THREE.Vector2() } }, `uniform sampler2D t; uniform vec2 uD; void main(){ vec3 s=vec3(0.); float w=0.; for(int i=-6;i<=6;i++){ float k=exp(-float(i*i)/14.); s+=texture2D(t,vUv+uD*float(i)).rgb*k; w+=k; } gl_FragColor=vec4(s/w,1.); }`);
    this.pRays = pass({ t: { value: this.rtA.texture }, uS: { value: new THREE.Vector2() }, uK: { value: 0 }, uFar: { value: 5000 } }, `uniform sampler2D t; uniform vec2 uS; uniform float uK,uFar; void main(){ vec3 s=vec3(0.); if(uK>0.){ vec2 d=(uS-vUv)/22.; float w=1.; float j=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00583)))); vec2 p=vUv+d*j; for(int i=0;i<20;i++){ vec4 q=texture2D(t,p); s+=(q.a>uFar?min(q.rgb,vec3(3.)):vec3(0.))*w; w*=.94; p+=d; } } gl_FragColor=vec4(s*uK/20.,1.); }`);
    this.pFinal = pass({ t: { value: this.rtB.texture }, tQ: { value: this.rtQ.texture }, tE: { value: this.rtE.texture }, tR: { value: this.rtR.texture }, uExpo: { value: 1 }, uSeed: { value: 0 }, uFade: { value: 1 }, uW: { value: 1 }, uVig: { value: 1 }, uE: { value: new THREE.Vector2(1 / w, 1 / h) }, uAsp: { value: w / h } }, `
      uniform sampler2D t,tQ,tE,tR; uniform float uExpo,uSeed,uFade,uW,uVig,uAsp; uniform vec2 uE;
      vec3 aces(vec3 x){ mat3 a=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777), b=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); x=a*x; x=(x*(x+.0245786)-.000090537)/(x*(.983729*x+.432951)+.238081); return clamp(b*x,0.,1.); }
      void main(){ vec2 c=vUv-.5; vec2 ca=c*dot(c,c)*.0022; vec3 s=vec3(texture2D(t,vUv+ca).r,texture2D(t,vUv).g,texture2D(t,vUv-ca).b);
        vec3 bl=(texture2D(t,vUv+vec2(uE.x,0.)).rgb+texture2D(t,vUv-vec2(uE.x,0.)).rgb+texture2D(t,vUv+vec2(0.,uE.y)).rgb+texture2D(t,vUv-vec2(0.,uE.y)).rgb)*.25; s=max(s+(s-bl)*.22,0.);
        s+=texture2D(tQ,vUv).rgb*.10+texture2D(tE,vUv).rgb*.13+texture2D(tR,vUv).rgb*.30;
        s*=uExpo; s*=mix(1.,smoothstep(1.02,.28,length(c*vec2(mix(1.,uAsp,.35),mix(1.,1./uAsp,.35)))),.62*uVig);
        s=aces(s*1.2); s=pow(s,vec3(1./2.2));
        float l=dot(s,vec3(.299,.587,.114)); s=mix(vec3(l),s,1.3); s+=mix(vec3(-.012,.004,.020),vec3(.018,.006,-.016),smoothstep(.12,.75,l)); s=mix(s,s*s*(3.-2.*s),.28);
        float g=fract(sin(dot(gl_FragCoord.xy+uSeed*17.3,vec2(12.9898,78.233)))*43758.5453)-.5; s+=g*.022*(1.-l*.6);
        gl_FragColor=vec4(clamp(s,0.,1.)*uFade*uW,uW); }`, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, transparent: true });
    this.pCut = pass({ ...cam }, 'uniform sampler2D tD; void main(){ gl_FragColor=vec4(vec3(texture2D(tD,vUv).x<1.?1.:0.),1.); }');
    this.pCopy = pass({ t: { value: this.rtAcc.texture } }, 'uniform sampler2D t; void main(){ gl_FragColor=vec4(texture2D(t,vUv).rgb,1.); }');
  }
  blit(mat, target, clear = false) { this.quad.material = mat; const r = this.renderer; r.setRenderTarget(target); if (clear) r.clear(); r.render(this.qs, this.qc); }
  // draw one exposure and add it to the frame with the given weight (several exposures = motion blur)
  expose(weight, first) {
    const r = this.renderer, c = this.camera; c.updateMatrixWorld(); c.updateProjectionMatrix(); this.dome.position.copy(c.position);
    const u = this.camU; u.uPI.value.copy(c.projectionMatrixInverse); u.uP.value.copy(c.projectionMatrix); u.uVI.value.copy(c.matrixWorld); u.uCam.value.copy(c.position); u.uNF.value.set(c.near, c.far);
    r.autoClear = true; r.setRenderTarget(this.rtS); r.render(this.scene, c); r.autoClear = false;
    this.blit(this.pAO, this.rtAO); this.pAOb.uniforms.t.value = this.rtAO.texture; this.blit(this.pAOb, this.rtAO2);
    this.pAir.uniforms.uFog.value = this.mood.fog * this.fogOn; this.blit(this.pAir, this.rtA);
    this.pDof.uniforms.uF.value = this.focus; this.pDof.uniforms.uA.value = this.aperture; this.blit(this.pDof, this.rtB);
    this.blit(this.pBright, this.rtQ);
    const blur = (a, b, x, y) => { const m = this.pBlur; m.uniforms.t.value = a.texture; m.uniforms.uD.value.set(x, 0); this.blit(m, b); m.uniforms.t.value = b.texture; m.uniforms.uD.value.set(0, y); this.blit(m, a); };
    this.pBlur.uniforms.t.value = this.rtQ.texture; this.pBlur.uniforms.uD.value.set(4 / this.w, 0); this.blit(this.pBlur, this.rtE); blur(this.rtE, this.rtE2, 16 / this.w, 16 / this.h); blur(this.rtQ, this.rtQ2, 4 / this.w, 4 / this.h);
    const s = new THREE.Vector3().copy(c.position).addScaledVector(this.sunDir, 4000).project(c), on = s.z < 1 && Math.abs(s.x) < 1.6 && Math.abs(s.y) < 1.6 && this.fogOn;
    this.pRays.uniforms.uS.value.set(s.x * .5 + .5, s.y * .5 + .5); this.pRays.uniforms.uK.value = on ? smooth(1.6 - Math.max(Math.abs(s.x), Math.abs(s.y))) : 0; this.blit(this.pRays, this.rtR);
    const f = this.pFinal.uniforms; f.uExpo.value = this.mood.expo; f.uFade.value = this.fade; f.uW.value = weight; f.uVig.value = this.vig; f.uSeed.value = Math.round(this.shared.uTime.value * 30) % 97;
    this.blit(this.pFinal, this.rtAcc, first);
  }
  stencil() { this.blit(this.pCut, null); }     // white where anything was drawn, black where there is nothing
  present() { this.blit(this.pCopy, null); }
}

// Curved ribbon that lies on the ground, drawn from tail to head as uHead goes 0..1
export function ribbon(points, width, color, heightAt, lift = .5, headLen = 3.2) {
  const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(p[0], 0, p[1])), false, 'centripetal');
  const L = curve.getLength(), n = Math.max(24, Math.min(220, Math.round(L / width * 3))), pos = [], uv = [], idx = [], across = 6;
  const P = curve.getSpacedPoints(n);
  for (let i = 0; i <= n; i++) {
    const a = P[Math.max(0, i - 1)], b = P[Math.min(n, i + 1)], tx = b.x - a.x, tz = b.z - a.z, l = Math.hypot(tx, tz) || 1;
    for (let j = 0; j <= across; j++) { const s = (j / across * 2 - 1) * 1.9, x = P[i].x - tz / l * s * width / 2, z = P[i].z + tx / l * s * width / 2; pos.push(x, heightAt(x, z) + lift, z); uv.push(i / n * L / width, s); }
  }
  for (let i = 0; i < n; i++) for (let j = 0; j < across; j++) { const a = i * (across + 1) + j, b = a + across + 1; idx.push(a, a + 1, b, a + 1, b + 1, b); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
  const u = { uHead: { value: 0 }, uLen: { value: L / width }, uCol: { value: new THREE.Color(color) }, uTime: { value: 0 }, uA: { value: 1 }, uTip: { value: headLen } };
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8,
    vertexShader: 'varying vec2 vU; void main(){ vU=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 vU; uniform float uHead,uLen,uTime,uA,uTip; uniform vec3 uCol; void main(){ float h=uHead*uLen, d=h-vU.x, s=abs(vU.y); if(d<0.) discard; float tip=min(uTip,h);
      float hw = d<tip ? d/tip*1.75 : mix(.55,.95,smoothstep(0.,uLen,vU.x)); float aa=fwidth(vU.y)*1.5+.02; float in_=1.-smoothstep(hw-aa,hw,s); if(in_<.01) discard;
      float edge=smoothstep(hw-.26,hw-.12,s); float flow=.5+.5*sin(vU.x*1.6-uTime*5.+s*1.6); vec3 c=mix(uCol*(.95+.5*flow),vec3(1.5,1.32,.95),edge*.85);
      gl_FragColor=vec4(c,in_*uA*mix(.8,1.,edge)*smoothstep(0.,1.5,vU.x)); }` }));
  m.renderOrder = 5; m.userData.u = u; return m;
}
