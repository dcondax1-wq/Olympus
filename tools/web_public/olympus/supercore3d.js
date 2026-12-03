// OLYMPUS SUPERCORE 3D (day-supercore 2026-12-03): the hall of server racks in three.js, for the Home's opening film (olympus/supercore.js).
// ES module, imported by supercore.js after the film's first frame; three r160 from ../jarvis/three.module.min.js (the kit's copy, cached).
// Cheap on a phone: 4 draw groups of instanced boxes / LEDs, one floor shader, one Points cloud for the data streams, the core; every motion in
// the shaders (no per-frame allocation). The world, the camera path and the clock are supercore.js's, so the 2D layer (log, word, ring) lines up.
//   create(canvas, { racks, towers, streams, core, w, h, f, dpr }) -> { render(t, cam, hallA, ign, flare), size(w, h, f), dispose() } | null
// dispose() frees every geometry / material / texture and releases the WebGL context (forceContextLoss): the Home keeps no context.
import * as THREE from '../jarvis/three.module.min.js';

const VIOLET = new THREE.Color('#9d59ee'), GOLD = new THREE.Color('#f1c14b'), MINT = new THREE.Color('#77db89'), LINE = new THREE.Color('#4d2e76');

const BOX_V = `
attribute float aWake;
varying vec2 vUv; varying float vWake; varying float vDist; varying float vH;
void main() {
  vUv = uv; vWake = aWake;
  vec4 w = instanceMatrix * vec4(position, 1.0); vH = w.y;
  vec4 mv = modelViewMatrix * w; vDist = -mv.z;
  gl_Position = projectionMatrix * mv;
}`;
const BOX_F = `
uniform float uTime; uniform float uA; uniform vec3 uBody; uniform vec3 uEdge; uniform vec3 uGlow; uniform float uEdgeW;
varying vec2 vUv; varying float vWake; varying float vDist; varying float vH;
void main() {
  float wk = clamp((uTime - vWake) / 0.3, 0.0, 1.0);
  float e = min(min(vUv.x, 1.0 - vUv.x), min(vUv.y, 1.0 - vUv.y));
  float edge = 1.0 - smoothstep(0.0, uEdgeW, e);
  float fog = smoothstep(34.0, 4.0, vDist);
  vec3 col = uBody + uEdge * edge * (0.45 + 0.55 * wk) + uGlow * edge * wk * 0.8;
  col += uGlow * 0.05 * wk * (1.0 - vUv.y);
  gl_FragColor = vec4(col * fog * uA, 1.0);
}`;
const LED_V = `
attribute float aWake; attribute vec3 aCol; attribute float aSeed;
uniform float uTime;
varying vec3 vCol; varying float vOn; varying float vDist; varying vec2 vUv;
void main() {
  vUv = uv; vCol = aCol;
  float lit = clamp((uTime - aWake) / 0.12, 0.0, 1.0);
  float blink = step(-0.35, sin(uTime * (3.0 + mod(aSeed * 7.0, 5.0)) + aSeed * 11.0));
  vOn = lit * blink;
  vec4 mv = modelViewMatrix * instanceMatrix * vec4(position, 1.0); vDist = -mv.z;
  gl_Position = projectionMatrix * mv;
}`;
const LED_F = `
uniform float uA;
varying vec3 vCol; varying float vOn; varying float vDist; varying vec2 vUv;
void main() {
  vec2 q = abs(vUv - 0.5) * 2.0; float m = 1.0 - smoothstep(0.55, 1.0, max(q.x, q.y));
  gl_FragColor = vec4(vCol * vOn * m * uA * smoothstep(34.0, 3.0, vDist) * 1.6, 1.0);
}`;
const FLOOR_V = `
varying vec3 vW; varying float vDist;
void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vec4 mv = viewMatrix * w; vDist = -mv.z; gl_Position = projectionMatrix * mv; }`;
const FLOOR_F = `
uniform float uTime; uniform float uA; uniform vec3 uV; uniform vec3 uG; uniform vec3 uM;
varying vec3 vW; varying float vDist;
float rail(float x, float at) { return 1.0 - smoothstep(0.0, 0.025, abs(abs(x) - at)); }
float pulse(float z, float sp, float off) { float p = fract((z - uTime * sp) / 5.5 + off); return smoothstep(0.0, 0.25, p) * (1.0 - smoothstep(0.25, 0.32, p)); }
void main() {
  float fog = smoothstep(30.0, 2.0, vDist);
  float on = clamp((uTime - 0.5) / 0.6, 0.0, 1.0);
  float ri = rail(vW.x, 0.42), ro = rail(vW.x, 0.92);
  vec3 col = uV * 0.25 * (ri + ro);
  col += uG * ri * pulse(vW.z, 8.5, 0.0) * 1.6 * on + uM * ro * pulse(vW.z, 8.5, 0.37) * 1.4 * on;
  float grid = 1.0 - smoothstep(0.0, 0.02, abs(fract(vW.z / 1.15) - 0.5) - 0.48);
  col += uV * grid * 0.05 * step(abs(vW.x), 1.1);
  float d = length(vW.xz); col += uV * 0.35 * exp(-d * d * 0.18) + uG * 0.12 * exp(-d * d * 0.6);
  gl_FragColor = vec4(col * fog * uA, 1.0);
}`;
const STREAM_V = `
attribute vec3 aFrom; attribute vec4 aP; attribute vec3 aCol;
uniform float uTime; uniform vec3 uCore; uniform float uPx;
varying vec3 vCol; varying float vA;
void main() {
  float u = fract(uTime * aP.y * 0.55 + aP.x);
  vec3 ctl = vec3(aFrom.x * 0.35, aFrom.y + 1.6 + aP.z, aFrom.z * 0.5);
  float v = 1.0 - u;
  vec3 p = v * v * aFrom + 2.0 * v * u * ctl + u * u * uCore;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  float on = clamp((uTime - aP.w - 0.2) / 0.4, 0.0, 1.0);
  vA = on * sin(u * 3.14159);
  vCol = aCol;
  gl_PointSize = clamp(uPx * 0.09 / max(0.3, -mv.z), 1.5, 26.0);
  gl_Position = projectionMatrix * mv;
}`;
const STREAM_F = `
uniform float uA; varying vec3 vCol; varying float vA;
void main() { vec2 q = gl_PointCoord - 0.5; float m = exp(-dot(q, q) * 18.0); gl_FragColor = vec4(vCol * m * vA * uA, 1.0); }`;
const CORE_V = `
varying vec3 vN; varying vec3 vV;
void main() { vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`;
const CORE_F = `
uniform float uA; uniform float uFlare; uniform vec3 uV; uniform vec3 uG;
varying vec3 vN; varying vec3 vV;
void main() { float f = pow(1.0 - max(dot(vN, vV), 0.0), 2.2); vec3 c = uV * (0.35 + 1.4 * f) + uG * (0.25 + 2.5 * uFlare) * (1.0 - f); gl_FragColor = vec4(c * uA, 1.0); }`;

function glowTex() {   // a soft round sprite (the kit's fx-three glowTexture, made here: the Gate does not load fx-core)
  const n = 64, c = document.createElement('canvas'); c.width = c.height = n;
  const g = c.getContext('2d'), gr = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.2, 'rgba(255,255,255,0.55)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.14)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, n, n);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export function create(canvas, o) {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'default', preserveDrawingBuffer: false });
  } catch (e) { return null; }
  renderer.setClearColor(0x000000, 1);
  renderer.setPixelRatio(Math.min(o.dpr || 1, 1.5));
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 1, 0.1, 60);
  const ADD = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };
  const U = { uTime: { value: 0 }, uA: { value: 1 } };
  const box = new THREE.BoxGeometry(1, 1, 1);
  const dummy = new THREE.Object3D();

  function boxes(list, w, body, edge, glow, edgeW) {
    const m = new THREE.ShaderMaterial({ vertexShader: BOX_V, fragmentShader: BOX_F,
      uniforms: { uTime: U.uTime, uA: U.uA, uBody: { value: body }, uEdge: { value: edge }, uGlow: { value: glow }, uEdgeW: { value: edgeW } } });
    const g = box.clone(), wake = new Float32Array(list.length);
    list.forEach((r, i) => { wake[i] = r.wake; });
    g.setAttribute('aWake', new THREE.InstancedBufferAttribute(wake, 1));
    const mesh = new THREE.InstancedMesh(g, m, list.length);
    list.forEach((r, i) => {
      dummy.position.set(r.x + r.s * w / 2, r.h / 2, (r.z0 + r.z1) / 2); dummy.rotation.set(0, 0, 0); dummy.scale.set(w, r.h, r.z1 - r.z0); dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
    });
    mesh.frustumCulled = false; scene.add(mesh); return mesh;
  }
  boxes(o.towers, 0.9, new THREE.Color('#06040b'), new THREE.Color('#3e255e').multiplyScalar(0.8), VIOLET.clone().multiplyScalar(0.35), 0.03);
  boxes(o.racks, 0.6, new THREE.Color('#16131e'), LINE.clone(), VIOLET.clone(), 0.035);

  // the LEDs on the racks' aisle faces
  const leds = [];
  o.racks.forEach((r) => { for (let yy = 0; yy < 6; yy++) for (let xx = 0; xx < 2; xx++) leds.push([r, xx, yy]); });
  const ledG = new THREE.PlaneGeometry(1, 1), ledN = leds.length;
  const aW = new Float32Array(ledN), aC = new Float32Array(ledN * 3), aS = new Float32Array(ledN);
  const ledM = new THREE.ShaderMaterial({ vertexShader: LED_V, fragmentShader: LED_F, uniforms: { uTime: U.uTime, uA: U.uA }, ...ADD });
  const ledMesh = new THREE.InstancedMesh(ledG, ledM, ledN);
  leds.forEach(([r, xx, yy], i) => {
    const u = (xx + 0.5) / 2 * 0.8 + 0.1, v = (yy + 0.6) / 6.4;
    dummy.position.set(r.x - r.s * 0.01, r.h * (1 - v), r.z0 + (r.z1 - r.z0) * u); dummy.rotation.set(0, r.s > 0 ? -Math.PI / 2 : Math.PI / 2, 0);
    dummy.scale.set(0.12, 0.05, 1); dummy.updateMatrix(); ledMesh.setMatrixAt(i, dummy.matrix);
    aW[i] = r.wake + 0.05 * yy; aS[i] = (r.z0 * 0.37 + yy * 0.11 + xx * 0.7) % 1;
    const c = (yy + xx + ((r.hue * 3) | 0)) % 4 === 0 ? GOLD : yy % 3 === 1 ? MINT : VIOLET;
    aC[i * 3] = c.r; aC[i * 3 + 1] = c.g; aC[i * 3 + 2] = c.b;
  });
  ledG.setAttribute('aWake', new THREE.InstancedBufferAttribute(aW, 1)); ledG.setAttribute('aCol', new THREE.InstancedBufferAttribute(aC, 3)); ledG.setAttribute('aSeed', new THREE.InstancedBufferAttribute(aS, 1));
  ledMesh.frustumCulled = false; scene.add(ledMesh);

  // the floor: rails, racing pulses, a faint grid, the core's light pooled under it
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(8, 40), new THREE.ShaderMaterial({ vertexShader: FLOOR_V, fragmentShader: FLOOR_F,
    uniforms: { uTime: U.uTime, uA: U.uA, uV: { value: VIOLET }, uG: { value: GOLD }, uM: { value: MINT } } }));
  floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, -4); scene.add(floor);

  // the data streams: each point rides a curve from a rack's top into the core (the curve is in the vertex shader)
  const SN = Math.min(900, o.streams.length * 10), sg = new THREE.BufferGeometry();
  const pos = new Float32Array(SN * 3), aF = new Float32Array(SN * 3), aP = new Float32Array(SN * 4), aCs = new Float32Array(SN * 3);
  for (let i = 0; i < SN; i++) {
    const s = o.streams[i % o.streams.length], r = s.r, c = s.col === 'g' ? GOLD : s.col === 'm' ? MINT : VIOLET;
    aF[i * 3] = r.x; aF[i * 3 + 1] = r.h; aF[i * 3 + 2] = (r.z0 + r.z1) / 2;
    aP[i * 4] = (s.ph + Math.floor(i / o.streams.length) * 0.1) % 1; aP[i * 4 + 1] = s.sp; aP[i * 4 + 2] = s.y; aP[i * 4 + 3] = r.wake;
    aCs[i * 3] = c.r; aCs[i * 3 + 1] = c.g; aCs[i * 3 + 2] = c.b;
  }
  sg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); sg.setAttribute('aFrom', new THREE.BufferAttribute(aF, 3));
  sg.setAttribute('aP', new THREE.BufferAttribute(aP, 4)); sg.setAttribute('aCol', new THREE.BufferAttribute(aCs, 3));
  const sU = { uTime: U.uTime, uA: U.uA, uCore: { value: new THREE.Vector3(o.core[0], o.core[1], o.core[2]) }, uPx: { value: 400 } };
  const streams = new THREE.Points(sg, new THREE.ShaderMaterial({ vertexShader: STREAM_V, fragmentShader: STREAM_F, uniforms: sU, ...ADD }));
  streams.frustumCulled = false; scene.add(streams);

  // the OLYMPUS CORE: a violet fresnel sphere, a gold lattice, three rings, a halo
  const core = new THREE.Group(); core.position.set(o.core[0], o.core[1], o.core[2]); scene.add(core);
  const cU = { uA: { value: 1 }, uFlare: { value: 0 }, uV: { value: VIOLET }, uG: { value: GOLD } };
  core.add(new THREE.Mesh(new THREE.SphereGeometry(0.4, 32, 16), new THREE.ShaderMaterial({ vertexShader: CORE_V, fragmentShader: CORE_F, uniforms: cU, ...ADD })));
  const latM = new THREE.LineBasicMaterial({ color: GOLD, ...ADD, opacity: 0.8 });
  const lattice = new THREE.LineSegments(new THREE.WireframeGeometry(new THREE.IcosahedronGeometry(0.44, 1)), latM); core.add(lattice);
  const ringM = new THREE.LineBasicMaterial({ color: new THREE.Color('#c9a7ff'), ...ADD, opacity: 0.7 }), rings = [];
  for (let i = 0; i < 3; i++) {
    const pts = []; for (let k = 0; k <= 64; k++) { const a = k / 64 * Math.PI * 2; pts.push(new THREE.Vector3(Math.cos(a) * 0.62, Math.sin(a) * 0.62, 0)); }
    const ring = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), ringM); ring.rotation.set(i * 1.05, i * 0.6, 0); core.add(ring); rings.push(ring);
  }
  const tex = glowTex();
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: VIOLET, ...ADD })); halo.scale.setScalar(3.2); core.add(halo);
  const hot = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: GOLD, ...ADD })); hot.scale.setScalar(1.1); core.add(hot);

  let W = o.w, H = o.h;
  function size(w, h, f) {
    W = w; H = h;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.fov = 2 * Math.atan((h / 2) / f) * 180 / Math.PI; camera.updateProjectionMatrix();
    sU.uPx.value = h * renderer.getPixelRatio();
  }
  size(o.w, o.h, o.f);
  let frames = 0;
  return {
    get frames() { return frames; },
    size,
    render(t, C, hallA, ign, flare, coreA = 1) {
      U.uTime.value = t; U.uA.value = hallA;
      camera.position.set(-C.x, C.y, C.z); camera.lookAt(-C.x, C.y, C.z + 1);   // looking down +z: x mirrors (the hall is symmetric)
      const k = 0.04 + 0.96 * (1 - Math.pow(1 - Math.min(1, ign), 3));
      core.scale.setScalar(k * (0.4 + 0.6 * coreA)); core.visible = coreA > 0.01; cU.uA.value = coreA; cU.uFlare.value = flare;
      lattice.rotation.y = t * 0.6; lattice.rotation.x = t * 0.23;
      rings.forEach((r, i) => { r.rotation.z = t * (0.5 + i * 0.3); });
      latM.opacity = 0.8 * Math.min(1, Math.max(0, (t - 0.6) / 0.8)); ringM.opacity = latM.opacity * 0.9;
      halo.scale.setScalar(3.2 + 18 * flare); hot.scale.setScalar(1.1 + 6 * flare);
      halo.material.opacity = (0.75 + 0.25 * Math.sin(t * 5)) * coreA; hot.material.opacity = coreA; latM.opacity *= coreA; ringM.opacity *= coreA;
      renderer.render(scene, camera); frames++;
    },
    dispose() {
      scene.traverse((x) => {
        if (x.geometry) x.geometry.dispose();
        const m = x.material; if (m) (Array.isArray(m) ? m : [m]).forEach((mm) => mm.dispose());
      });
      box.dispose(); tex.dispose();
      try { renderer.dispose(); } catch (e) { /* */ }
      try { renderer.forceContextLoss(); } catch (e) { /* */ }
    }
  };
}
