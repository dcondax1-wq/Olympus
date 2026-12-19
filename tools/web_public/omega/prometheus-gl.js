/* PROMETHEUS 3D (omega/prometheus-gl.js, 2026-12-08, BRAIN screens). Imported by prometheus.js only when WebGL exists; never alone.
 * A violet-and-gold crystal brain: two folded glass hemispheres (simplex-noise gyri with gold light in the sulci), a striated cerebellum,
 * a stem, a sparkle of neurons, one slow orbit ring. Ten region nodes sit where the page's data says (their colour = their data state),
 * and the pathways between them carry light ONLY while the source region's data is fresh. three.js r160 (the copy the site already
 * bundles, jarvis/three.module.min.js) + the vendored bloom (olympus/three-addons). The canvas is transparent (alpha = brightness), so
 * the owner's painted chamber shows behind it. Drag = turn, pinch / wheel = zoom, tap = the region (screen-space nearest, 40 px).
 * Budget: 30 fps, pixel ratio from OlyPerf (2 full / 1.25 lite), bloom on 'full' only, nothing drawn off screen / hidden / in Terminal;
 * tier 'off' or reduced motion = still frames redrawn on change. Decorative (labelled on the page): sway, sparkle, ring, vein shimmer.
 *   create(box, { regions: [{ id, pos: [x, y, z] }], paths: [[from, to]], tier, onTap(id), onLost(), onFrame() }) -> api | null
 *   api.update({ id: state }) · api.select(id) · api.where(id) -> { x, y, front } · api.align(cx, cy, widthPx) · api.pause(bool) · api.dispose() · api.stats()
 */
import * as THREE from '../jarvis/three.module.min.js';
import { EffectComposer } from '../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../olympus/three-addons/RenderPass.js';
import { ShaderPass } from '../olympus/three-addons/ShaderPass.js';
import { UnrealBloomPass } from '../olympus/three-addons/UnrealBloomPass.js';

THREE.ColorManagement.enabled = false;            // the palette's hex values are used as written (this page has no other three.js user)
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const PAL = { violet: 0x9d59ee, vhi: 0xc29bff, gold: 0x4baff1, ghi: 0x9ad7ff, red: 0xf26a79, grey: 0x6f6779, white: 0xf4f1f8, deep: 0x2a1450 };
const ST = {   // node colour / halo / scale / pulse by data state
  live: { c: PAL.ghi, h: PAL.violet, o: 1, ho: 0.85, s: 1, p: 1 },
  alert: { c: PAL.red, h: PAL.red, o: 1, ho: 0.9, s: 1.1, p: 1.8 },
  aging: { c: PAL.gold, h: PAL.gold, o: 0.75, ho: 0.35, s: 0.85, p: 0 },
  stale: { c: 0x8a6b72, h: 0x5a3e48, o: 0.55, ho: 0.22, s: 0.75, p: 0 },
  waiting: { c: PAL.grey, h: PAL.grey, o: 0.35, ho: 0.12, s: 0.7, p: 0 },
};

// simplex noise 3D (Ashima Arts / Stefan Gustavson, MIT)
const SNOISE = `
vec3 m289(vec3 x){return x-floor(x*(1.0/289.0))*289.0;} vec4 m289(vec4 x){return x-floor(x*(1.0/289.0))*289.0;}
vec4 perm(vec4 x){return m289(((x*34.0)+1.0)*x);} vec4 tis(vec4 r){return 1.79284291400159-0.85373472095314*r;}
float snoise(vec3 v){
  const vec2 C=vec2(1.0/6.0,1.0/3.0); const vec4 D=vec4(0.0,0.5,1.0,2.0);
  vec3 i=floor(v+dot(v,C.yyy)); vec3 x0=v-i+dot(i,C.xxx);
  vec3 g=step(x0.yzx,x0.xyz); vec3 l=1.0-g; vec3 i1=min(g.xyz,l.zxy); vec3 i2=max(g.xyz,l.zxy);
  vec3 x1=x0-i1+C.xxx; vec3 x2=x0-i2+C.yyy; vec3 x3=x0-D.yyy;
  i=m289(i);
  vec4 p=perm(perm(perm(i.z+vec4(0.0,i1.z,i2.z,1.0))+i.y+vec4(0.0,i1.y,i2.y,1.0))+i.x+vec4(0.0,i1.x,i2.x,1.0));
  float n_=0.142857142857; vec3 ns=n_*D.wyz-D.xzx;
  vec4 j=p-49.0*floor(p*ns.z*ns.z); vec4 x_=floor(j*ns.z); vec4 y_=floor(j-7.0*x_);
  vec4 x=x_*ns.x+ns.yyyy; vec4 y=y_*ns.x+ns.yyyy; vec4 h=1.0-abs(x)-abs(y);
  vec4 b0=vec4(x.xy,y.xy); vec4 b1=vec4(x.zw,y.zw);
  vec4 s0=floor(b0)*2.0+1.0; vec4 s1=floor(b1)*2.0+1.0; vec4 sh=-step(h,vec4(0.0));
  vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy; vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
  vec3 p0=vec3(a0.xy,h.x); vec3 p1=vec3(a0.zw,h.y); vec3 p2=vec3(a1.xy,h.z); vec3 p3=vec3(a1.zw,h.w);
  vec4 norm=tis(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3))); p0*=norm.x; p1*=norm.y; p2*=norm.z; p3*=norm.w;
  vec4 m=max(0.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.0); m=m*m;
  return 42.0*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));
}`;

/** the crystal: fresnel violet glass, gold light along the sulci (mode 0), the cerebellum's folia (mode 1), plain glass (mode 2) */
function crystal(mode, fold) {
  return new THREE.ShaderMaterial({
    uniforms: { uT: { value: 0 }, uFold: { value: fold }, uV: { value: new THREE.Color(PAL.violet) }, uG: { value: new THREE.Color(PAL.gold) }, uD: { value: new THREE.Color(PAL.deep) }, uLit: { value: 1 } },
    defines: { MODE: mode },
    vertexShader: SNOISE + `
      uniform float uFold; varying vec3 vO; varying vec3 vMV;
      void main(){
        vec3 p = position; vO = p;
        #if MODE == 0
          float r = 1.0 - abs(snoise(p * 2.4));
          float d = -uFold * pow(r, 5.0) + 0.02 * snoise(p * 5.1 + 7.1);
          p += normal * d;
        #elif MODE == 1
          p += normal * (-0.01 * pow(abs(sin(p.y * 52.0 + snoise(p * 2.0) * 1.2)), 6.0));
        #endif
        vec4 mv = modelViewMatrix * vec4(p, 1.0); vMV = mv.xyz; gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: SNOISE + `
      uniform float uT, uLit; uniform vec3 uV, uG, uD; varying vec3 vO; varying vec3 vMV;
      void main(){
        vec3 N = normalize(cross(dFdx(vMV), dFdy(vMV))); vec3 V = normalize(-vMV);
        float fr = pow(1.0 - abs(dot(N, V)), 2.0);
        float face = gl_FrontFacing ? 1.0 : 0.38;
        float vein = 0.0;
        #if MODE == 0
          vein = pow(1.0 - abs(snoise(vO * 2.4)), 26.0) + 0.5 * pow(1.0 - abs(snoise(vO * 5.1 + 7.1)), 30.0);
        #elif MODE == 1
          vein = 0.8 * pow(abs(sin(vO.y * 52.0 + snoise(vO * 2.0) * 1.2)), 18.0);
        #endif
        float sh = 0.62 + 0.38 * sin(uT * 0.7 + vO.x * 2.6 + vO.y * 1.7);
        vec3 col = uD * 0.2 + uV * (0.07 + 0.95 * fr) + uG * vec3(0.42, 0.77, 1.00) * vein * (1.35 * sh) * uLit + vec3(0.9, 0.85, 1.0) * pow(fr, 6.0) * 0.3;
        gl_FragColor = vec4(col * face, 1.0);
      }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    extensions: { derivatives: true },
  });
}
/** a hemisphere's base shape (JS, once): long front to back, flat below, a temporal lobe, a flat medial wall. Front = -x. */
function hemisphere(side, low) {
  const g = new THREE.SphereGeometry(1, low ? 64 : 96, low ? 48 : 72), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const vx = p.getX(i), vy = p.getY(i), vz = p.getZ(i);
    let x = vx * 1.3, y = vy * 0.86;
    if (vx > 0.45) y *= 1 - (vx - 0.45) * 0.42;                         // the occipital lobe narrows
    if (vy < 0) y *= 0.76;                                               // flat below
    const outer = vz * side > 0 ? vz * side : 0;
    if (vy < 0.1) y -= 0.2 * Math.exp(-Math.pow((vx + 0.12) / 0.42, 2)) * clamp(-vy * 1.6 + 0.2, 0, 1) * (0.35 + 0.65 * outer);   // temporal lobe
    const zz = vz * side > 0 ? vz * side * 0.6 : vz * side * 0.16;       // outer side round, medial wall flat
    p.setXYZ(i, x, y + 0.08, side * (0.21 + zz));
  }
  g.computeVertexNormals();
  return g;
}
function glowTex(kind) {
  const n = 128, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'), r = n / 2;
  const gr = kind === 'ring' ? g.createRadialGradient(r, r, r * 0.62, r, r, r * 0.96) : g.createRadialGradient(r, r, 0, r, r, r);
  if (kind === 'ring') { gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.55, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); }
  else { gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.18, 'rgba(255,255,255,.62)'); gr.addColorStop(0.5, 'rgba(255,255,255,.14)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); }
  g.fillStyle = gr; g.fillRect(0, 0, n, n);
  return new THREE.CanvasTexture(c);
}
// the last pass: alpha = brightness, so the transparent canvas lays light over the painting (premultiplied: rgb <= a)
const ALPHA_PASS = {
  uniforms: { tDiffuse: { value: null }, uExp: { value: 1.15 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'uniform sampler2D tDiffuse; uniform float uExp; varying vec2 vUv; void main(){ vec3 c = texture2D(tDiffuse, vUv).rgb; c = 1.0 - exp(-max(c, 0.0) * uExp); float a = clamp(max(c.r, max(c.g, c.b)), 0.0, 1.0); gl_FragColor = vec4(min(c, vec3(a)), a); }',
};

export function create(box, cfg) {
  const tier = cfg.tier === 'lite' || cfg.tier === 'off' ? cfg.tier : 'full';
  const reduce = tier === 'off' || (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches);
  const low = tier !== 'full';
  const cv = document.createElement('canvas'); cv.className = 'pm-gl'; cv.setAttribute('aria-hidden', 'true');
  const attrs = { alpha: true, premultipliedAlpha: true, antialias: !low, powerPreference: 'high-performance', preserveDrawingBuffer: false };
  const P = window.OlyPerf;
  let ctx = null;
  try { ctx = P && P.gl ? P.gl(cv, attrs) : (cv.getContext('webgl2', attrs) || cv.getContext('webgl', attrs)); } catch (e) { ctx = null; }
  if (!ctx) return null;
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas: cv, context: ctx, alpha: true, premultipliedAlpha: true, antialias: !low }); } catch (e) { return null; }
  const dprCap = P && P.dpr ? P.dpr() : Math.min(window.devicePixelRatio || 1, low ? 1.25 : 2);
  renderer.setPixelRatio(dprCap); renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping;

  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 0.1, 60);
  const brain = new THREE.Group(); scene.add(brain);
  const keep = []; const K = (x) => { keep.push(x); return x; };
  const GLOW = K(glowTex()), RING = K(glowTex('ring'));
  const ADD = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };

  // the crystal brain
  const shell = K(crystal(0, 0.085)), cere = K(crystal(1, 0)), glass = K(crystal(2, 0));
  for (const s of [1, -1]) brain.add(new THREE.Mesh(K(hemisphere(s, low)), shell));
  for (const s of [1, -1]) {
    const g = K(new THREE.SphereGeometry(1, low ? 40 : 56, low ? 28 : 40)); g.scale(0.4, 0.23, 0.31);
    const m = new THREE.Mesh(g, cere); m.position.set(0.8, -0.47, s * 0.25); brain.add(m);
  }
  const stemG = K(new THREE.CylinderGeometry(0.14, 0.075, 0.9, 28, 6, true)), stem = new THREE.Mesh(stemG, glass);
  stem.position.set(0.36, -0.88, 0); stem.rotation.z = -0.26; brain.add(stem);
  // the inner light (decorative): a violet core and a gold heart
  const core = new THREE.Sprite(K(new THREE.SpriteMaterial({ map: GLOW, color: PAL.violet, opacity: 0.32, ...ADD })));
  core.scale.set(3.1, 2.2, 1); core.position.set(0, 0.12, 0); brain.add(core);
  const heart = new THREE.Sprite(K(new THREE.SpriteMaterial({ map: GLOW, color: PAL.gold, opacity: 0.28, ...ADD })));
  heart.scale.set(1.1, 0.8, 1); heart.position.set(-0.1, 0.2, 0); brain.add(heart);
  // neurons (decorative sparkle)
  const NN = low ? 220 : 420, np = new Float32Array(NN * 3), nph = new Float32Array(NN);
  for (let i = 0; i < NN; i++) {
    let x, y, z; do { x = Math.random() * 2 - 1; y = Math.random() * 2 - 1; z = Math.random() * 2 - 1; } while (x * x + y * y + z * z > 0.9);
    np.set([x * 1.18, y * 0.7 + 0.12, z * 0.78], i * 3); nph[i] = Math.random() * 6.283;
  }
  const ng = K(new THREE.BufferGeometry()); ng.setAttribute('position', new THREE.BufferAttribute(np, 3)); ng.setAttribute('aPh', new THREE.BufferAttribute(nph, 1));
  const nm = K(new THREE.ShaderMaterial({ uniforms: { uT: { value: 0 }, uPix: { value: dprCap }, uMap: { value: GLOW } }, ...ADD,
    vertexShader: 'attribute float aPh; uniform float uT, uPix; varying float vA; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); vA = 0.25 + 0.75 * pow(0.5 + 0.5 * sin(uT * 1.3 + aPh * 3.0), 3.0); gl_PointSize = uPix * (2.0 + 5.0 * vA) * (5.5 / -mv.z); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform sampler2D uMap; varying float vA; void main(){ vec4 t = texture2D(uMap, gl_PointCoord); gl_FragColor = vec4(vec3(0.86, 0.78, 1.0) * t.a * vA * 0.55, 1.0); }' }));
  brain.add(new THREE.Points(ng, nm));
  // one slow orbit ring (decorative)
  const ringM = K(new THREE.MeshBasicMaterial({ color: PAL.gold, opacity: 0.32, ...ADD }));
  const orbit = new THREE.Mesh(K(new THREE.TorusGeometry(1.72, 0.0045, 6, 180)), ringM); orbit.rotation.set(Math.PI / 2 - 0.22, 0.12, 0); orbit.position.y = 0.05; scene.add(orbit);
  const orbit2 = new THREE.Mesh(K(new THREE.TorusGeometry(1.86, 0.0028, 6, 180)), K(new THREE.MeshBasicMaterial({ color: PAL.violet, opacity: 0.45, ...ADD }))); orbit2.rotation.set(Math.PI / 2 + 0.18, -0.1, 0); orbit2.position.y = 0.0; scene.add(orbit2);

  // the regions
  const nodeG = K(new THREE.IcosahedronGeometry(0.052, 1)), regions = {}, ids = [];
  (cfg.regions || []).forEach((r) => {
    const m = K(new THREE.MeshBasicMaterial({ color: PAL.grey, opacity: 0.4, ...ADD })), n = new THREE.Mesh(nodeG, m);
    n.position.set(r.pos[0], r.pos[1], r.pos[2]);
    const halo = new THREE.Sprite(K(new THREE.SpriteMaterial({ map: GLOW, color: PAL.grey, opacity: 0.12, ...ADD }))); halo.scale.setScalar(0.42); n.add(halo);
    const ring = new THREE.Sprite(K(new THREE.SpriteMaterial({ map: RING, color: PAL.ghi, opacity: 0, ...ADD }))); ring.scale.setScalar(0.34); n.add(ring);
    brain.add(n); regions[r.id] = { n, m, halo, ring, st: 'waiting', ph: Math.random() * 6.283 }; ids.push(r.id);
  });
  // the pathways: a faint fibre always, light flowing only while the source is fresh
  const PK = low ? 7 : 12, paths = [];
  const tubeOff = K(new THREE.MeshBasicMaterial({ color: PAL.violet, opacity: 0.14, ...ADD }));
  (cfg.paths || []).forEach((pa) => {
    const A = regions[pa[0]], B = regions[pa[1]]; if (!A || !B) return;
    const a = A.n.position.clone(), b = B.n.position.clone(), mid = a.clone().add(b).multiplyScalar(0.5);
    mid.multiplyScalar(0.72).add(new THREE.Vector3(0, 0.12, 0));
    const curve = new THREE.QuadraticBezierCurve3(a, mid, b);
    const onM = K(new THREE.MeshBasicMaterial({ color: PAL.gold, opacity: 0.55, ...ADD }));
    const tube = new THREE.Mesh(K(new THREE.TubeGeometry(curve, 40, 0.0055, 5, false)), tubeOff); brain.add(tube);
    paths.push({ from: pa[0], to: pa[1], tube, onM, pts: curve.getSpacedPoints(120), on: false });
  });
  const SN = paths.length * PK, sp = new Float32Array(SN * 3), sc = new Float32Array(SN * 3), sT = new Float32Array(SN);
  for (let i = 0; i < SN; i++) sT[i] = (i % PK) / PK + Math.random() * 0.05;
  const sg = K(new THREE.BufferGeometry()); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); sg.setAttribute('color', new THREE.BufferAttribute(sc, 3));
  const sm = K(new THREE.PointsMaterial({ size: 0.075, map: GLOW, vertexColors: true, ...ADD, opacity: 1 }));
  const synapses = new THREE.Points(sg, sm); brain.add(synapses);
  const GOLD = new THREE.Color(PAL.ghi), REDC = new THREE.Color(PAL.red);

  // post: bloom on 'full', then alpha = brightness
  const composer = new EffectComposer(renderer); composer.addPass(new RenderPass(scene, camera));
  let bloom = null;
  if (!low) { bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.5, 0.35, 0.6); composer.addPass(bloom); }
  const fin = new ShaderPass(ALPHA_PASS); composer.addPass(fin);

  // view: yaw / pitch of the brain, the camera's distance, a pixel offset so the brain sits on the painted one
  const view = { yaw: 0, pitch: 0.1, zoom: 1, sway: !reduce, dist: 8, offX: 0, offY: 0, W: 2.7 };
  let W = 1, H = 1, dirty = true, sel = null;
  function size() {
    W = Math.max(1, box.clientWidth); H = Math.max(1, box.clientHeight);
    renderer.setSize(W, H, false); composer.setSize(W, H); camera.aspect = W / H;
    camera.setViewOffset(W, H, -view.offX, -view.offY, W, H); camera.updateProjectionMatrix(); dirty = true; kick();
  }
  function place() {
    camera.position.set(0, 0, view.dist * view.zoom); camera.lookAt(0, 0, 0);
    brain.rotation.set(view.pitch, view.yaw, 0);
  }
  /** put the brain's centre at (cx, cy) CSS px of the box, about widthPx wide (the painted brain's place) */
  function align(cx, cy, widthPx) {
    if (!(W > 1 && H > 1)) size();
    const t = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    if (widthPx > 40) view.dist = (view.W * H) / (2 * t * widthPx);
    view.offX = (cx - W / 2); view.offY = (cy - H / 2);
    camera.setViewOffset(W, H, -view.offX, -view.offY, W, H); camera.updateProjectionMatrix(); dirty = true; kick();
  }

  // interaction
  const pts = new Map(); let pinch0 = 0, zoom0 = 1, downAt = 0, downXY = null, moved = 0, lastTouch = -1e9, free = false;
  const onDown = (e) => {
    pts.set(e.pointerId, [e.clientX, e.clientY]); lastTouch = performance.now();
    if (pts.size === 1) { downAt = performance.now(); downXY = [e.clientX, e.clientY]; moved = 0; }
    if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch0 = Math.hypot(a[0] - b[0], a[1] - b[1]); zoom0 = view.zoom; }
    kick();
  };
  const onMove = (e) => {
    if (!pts.has(e.pointerId)) return; const prev = pts.get(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); lastTouch = performance.now();
    if (pts.size === 2) { const [a, b] = [...pts.values()]; const dd = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch0 > 0 && dd > 0) view.zoom = clamp(zoom0 * pinch0 / dd, 0.55, 1.8); moved += 10; }
    else { const dx = e.clientX - prev[0], dy = e.clientY - prev[1]; moved += Math.abs(dx) + Math.abs(dy); view.yaw += dx * 0.009; if (free || e.pointerType === 'mouse') view.pitch = clamp(view.pitch + dy * 0.007, -0.9, 0.9); }
    dirty = true; kick();
  };
  const onUp = (e) => {
    const was = pts.size; pts.delete(e.pointerId); if (pts.size < 2) pinch0 = 0;
    if (e.type === 'pointerup' && was === 1 && moved < 9 && performance.now() - downAt < 500 && downXY && cfg.onTap) {
      const r = cv.getBoundingClientRect(), x = downXY[0] - r.left, y = downXY[1] - r.top;
      let best = null, bd = 42;
      for (const id of ids) { const w = where(id); if (!w) continue; const d = Math.hypot(w.x - x, w.y - y) - (w.front ? 6 : 0); if (d < bd) { bd = d; best = id; } }
      cfg.onTap(best);
    }
  };
  const onWheel = (e) => { e.preventDefault(); view.zoom = clamp(view.zoom * (1 + Math.sign(e.deltaY) * 0.08), 0.55, 1.8); dirty = true; kick(); };
  cv.addEventListener('pointerdown', onDown); cv.addEventListener('pointermove', onMove); cv.addEventListener('pointerup', onUp); cv.addEventListener('pointercancel', onUp);
  cv.addEventListener('wheel', onWheel, { passive: false });

  // the loop
  let t = 0, last = 0, dead = false, paused = false, frames = 0, stopLoop = null, raf0 = 0;
  const v3 = new THREE.Vector3();
  function where(id) {
    const r = regions[id]; if (!r) return null;
    place(); brain.updateMatrixWorld(true); camera.updateMatrixWorld(); r.n.getWorldPosition(v3);
    const d = v3.clone().sub(camera.position).length(); v3.project(camera);
    return { x: (v3.x + 1) / 2 * W, y: (1 - v3.y) / 2 * H, front: d < view.dist * view.zoom, z: d };
  }
  function paintStates(now) {
    for (const id of ids) {
      const r = regions[id], s = ST[r.st] || ST.waiting, isSel = id === sel;
      const k = s.p && !reduce ? 0.5 + 0.5 * Math.sin(now * 2.2 * s.p + r.ph) : 0.5;
      r.n.scale.setScalar(s.s * (1 + (s.p ? 0.22 * k : 0)) * (isSel ? 1.35 : 1));
      r.halo.material.opacity = s.ho * (s.p ? 0.6 + 0.4 * k : 1) * (isSel ? 1.25 : 1);
      r.halo.scale.setScalar(isSel ? 0.62 : 0.42);
      r.ring.material.opacity = isSel ? 0.9 : 0;
      r.ring.scale.setScalar(isSel ? 0.36 + (reduce ? 0 : 0.05 * Math.sin(now * 3)) : 0.34);
    }
  }
  function step(dt) {
    if (!reduce) {
      t += dt;
      if (view.sway && !pts.size && performance.now() - lastTouch > 3500) view.yaw += (0.38 * Math.sin(t * 0.16) - view.yaw) * Math.min(1, dt * 0.5);
      shell.uniforms.uT.value = t; cere.uniforms.uT.value = t; nm.uniforms.uT.value = t;
      orbit.rotation.z += dt * 0.05; orbit2.rotation.z -= dt * 0.035;
      // light flows along each lit pathway, source -> target
      for (let p = 0; p < paths.length; p++) {
        const pa = paths[p];
        for (let j = 0; j < PK; j++) {
          const i = p * PK + j;
          if (!pa.on) { sc[i * 3] = sc[i * 3 + 1] = sc[i * 3 + 2] = 0; continue; }
          sT[i] = (sT[i] + dt * 0.22) % 1; const tb = pa.pts, f = sT[i] * (tb.length - 1), a = tb[Math.floor(f)], b = tb[Math.min(tb.length - 1, Math.floor(f) + 1)], u = f - Math.floor(f);
          sp[i * 3] = a.x + (b.x - a.x) * u; sp[i * 3 + 1] = a.y + (b.y - a.y) * u; sp[i * 3 + 2] = a.z + (b.z - a.z) * u;
          const fade = Math.sin(Math.PI * sT[i]), c = pa.alert ? REDC : GOLD; sc[i * 3] = c.r * fade; sc[i * 3 + 1] = c.g * fade; sc[i * 3 + 2] = c.b * fade;
        }
      }
      sg.attributes.position.needsUpdate = true; sg.attributes.color.needsUpdate = true;
    }
    paintStates(t);
  }
  function render() { frames++; place(); composer.render(); dirty = false; if (cfg.onFrame) { try { cfg.onFrame(); } catch (e) { /* the page's */ } } }
  function frame(now) {
    if (dead || paused) return;
    const dt = last ? Math.min(0.1, (now - last) / 1000) : 0.016; last = now;
    step(dt); render();
  }
  function kick() {
    if (dead || paused) return;
    if (!reduce) { if (!stopLoop) start(); return; }
    if (!raf0) raf0 = requestAnimationFrame(() => { raf0 = 0; if (dirty && !dead && !paused) { step(0); render(); } });
  }
  function start() {
    if (reduce || dead || paused || stopLoop) return;
    if (P && P.raf) stopLoop = P.raf((tm) => { frame(tm); return !dead && !paused; }, { el: box, fps: 30 });
    else { let id = 0, lt = 0; const loop = (tm) => { if (dead || paused) return; id = requestAnimationFrame(loop); if (tm - lt < 31) return; lt = tm; if (!document.hidden) frame(tm); }; id = requestAnimationFrame(loop); stopLoop = () => cancelAnimationFrame(id); }
  }
  function stop() { if (stopLoop) { try { stopLoop(); } catch (e) { /* gone */ } stopLoop = null; } last = 0; }

  const ro = window.ResizeObserver ? new ResizeObserver(() => size()) : null; if (ro) ro.observe(box);
  const api = {
    update(states) {
      for (const id of ids) {
        const st = (states && states[id]) || 'waiting', r = regions[id], s = ST[st] || ST.waiting;
        r.st = st; r.m.color.setHex(s.c); r.m.opacity = s.o; r.halo.material.color.setHex(s.h);
      }
      for (const pa of paths) {
        const st = regions[pa.from].st; pa.on = st === 'live' || st === 'alert'; pa.alert = st === 'alert';
        pa.tube.material = pa.on ? pa.onM : tubeOff;
      }
      dirty = true; if (reduce) { step(0); } kick();
    },
    select(id) { sel = id && regions[id] ? id : null; dirty = true; kick(); },
    where, align,
    free(on) { free = !!on; },
    pause(on) { paused = !!on; if (paused) stop(); else { dirty = true; kick(); } },
    stats() { return { regions: ids.length, paths: paths.length, lit: paths.filter((p) => p.on).length, bloom: !!bloom, reduce, tier, dpr: renderer.getPixelRatio(), frames, running: !!stopLoop }; },
    dispose() {
      if (dead) return; dead = true; stop(); if (raf0) cancelAnimationFrame(raf0); if (ro) ro.disconnect();
      cv.removeEventListener('pointerdown', onDown); cv.removeEventListener('pointermove', onMove); cv.removeEventListener('pointerup', onUp); cv.removeEventListener('pointercancel', onUp); cv.removeEventListener('wheel', onWheel);
      keep.forEach((x) => { try { x.dispose(); } catch (e) { /* gone */ } });
      try { composer.renderTarget1.dispose(); composer.renderTarget2.dispose(); } catch (e) { /* gone */ }
      if (bloom) try { bloom.dispose(); } catch (e) { /* gone */ }
      try { renderer.dispose(); } catch (e) { /* gone */ }
      if (cv.parentNode) cv.parentNode.removeChild(cv);
    },
  };
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); api.dispose(); if (cfg.onLost) cfg.onLost(); });
  box.appendChild(cv);
  size(); place(); step(0); render(); kick();
  return api;
}
