// The market globe (2026-12-06, night-globe; owner: "3D stuff, like a 3D globe"): the Jarvis home's hero card (#mktGlobe in index.html).
//   a dark Earth of glowing land dots and violet coastlines (globe-land.js, baked from Natural Earth by tools/make_globe_land.mjs),
//   the real day / night terminator for the current UTC time (gold day side, violet night side, a gold sun glint on the sea),
//   a pin per futures session (Tokyo / Asia, London, New York cash, Chicago CME Globex) lit mint while open, gold when it opens within
//   the hour, with a ripple at its base; light flowing along the session hand-off arcs (Asia -> London -> New York, Globex -> Asia);
//   an atmosphere rim, a starfield, a slow spin, drag to spin (with inertia), pinch / wheel / double-tap zoom with damping.
//   The caption and the chips come from globe-core.js (the real ET clock): "London open · NY opens in 2h 10m".
// Cost: nothing heavy before the card is on screen: this file draws the caption at once, then imports three.js (the vendored r160 module)
// and the land only when the card nears the viewport, in an idle slice. One plain WebGLRenderer, no textures, no render targets
// (the home's GPU budget, tests/test_olympus_render.py, is unchanged). DPR capped at 2. No frame while off screen, the tab is hidden or
// an app covers the home. Reduced motion / effects Off: one still frame (drawn again on a drag or a zoom). No WebGL: a 2D canvas globe.
// All text goes in with textContent. iPhone Safari 16: plain ES2020.
import { CITIES, caption, pins, sun, vec, etParts, dur } from './globe-core.js?v=g1';

const VIOLET = [0x9d / 255, 0x59 / 255, 0xee / 255], GOLD = [0xf1 / 255, 0xc1 / 255, 0x4b / 255], MINT = [0x77 / 255, 0xdb / 255, 0x89 / 255];
// light mode (html[data-scheme="light"], the light / dark switch, owner 2026-12-17): a daylight globe. The sea turns a pale steel blue (near-white on
// the day side) with a blue limb, and every glow becomes ink: the same mark in a deep tone of its colour laid on with ordinary alpha (light adding up
// would wash out on white). Night-side marks are JARVIS blue (no violet), the gold a dark gold, open sessions green; no stars by day. These are the
// ink sources (x 0.55 in the shader = deep blue #0f518c, dark gold #00548c, green #168c43); 2D: the deep tones themselves.
const VIOLET_D = [0.10, 0.55, 0.95], GOLD_D = [1.0, 0.70, 0.0], MINT_D = [0.16, 1.0, 0.48];
const INK2D = { v: [0x0b / 255, 0x5e / 255, 0x97 / 255], g: [0x8a / 255, 0x61 / 255, 0], m: [0x15 / 255, 0x80 / 255, 0x3d / 255] };
const ARCS = [['asia', 'london'], ['london', 'ny'], ['cme', 'asia']];     // the hand-off of the trading day
const host = document.getElementById('mktGlobe');
const $ = (s) => host && host.querySelector(s);
const root = document.documentElement;
const dayLight = () => root.dataset.scheme === 'light';
const palette = () => (dayLight() ? { v: VIOLET_D, g: GOLD_D, m: MINT_D } : { v: VIOLET, g: GOLD, m: MINT });
const reduced = () => (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) || root.getAttribute('data-fx') === 'off';
const state = { mode: 'idle', frames: 0, error: '' };
window.__jarvisGlobe = state;

// ---------------------------------------------------------------------------------------------------------------- the text (no GPU)
let pinInfo = [];
function text() {
  const now = new Date();
  pinInfo = pins(now);
  const cap = $('#mgCap span'); if (cap) cap.textContent = caption(now);
  const anyOpen = pinInfo.some((p) => p.open && p.id !== 'cme') ? 'open' : (pinInfo.some((p) => p.open) ? 'globex' : 'closed');
  host.setAttribute('data-mkt', anyOpen);
  const et = etParts(now); const h = Math.floor(et.min / 60), m = et.min % 60;
  const clk = $('#mgClock'); if (clk) clk.textContent = (((h + 11) % 12) + 1) + ':' + (m < 10 ? '0' : '') + m + (h < 12 ? ' AM' : ' PM') + ' ET';
  const ul = $('#mgSess');
  if (ul) {
    if (!ul.children.length) CITIES.forEach((c) => { const li = document.createElement('li'); li.setAttribute('data-id', c.id); li.appendChild(document.createElement('b')); li.appendChild(document.createElement('span')); ul.appendChild(li); });
    pinInfo.forEach((p) => {
      const li = ul.querySelector('[data-id="' + p.id + '"]'); if (!li) return;
      li.setAttribute('data-st', p.open ? 'open' : (p.mins != null && p.mins <= 60 ? 'soon' : 'closed'));
      li.children[0].textContent = p.sess; li.children[1].textContent = p.open ? (p.mins >= 600 ? Math.floor(p.mins / 60) + 'h' : dur(p.mins)) + ' left' : (p.mins != null ? 'in ' + dur(p.mins) : 'closed');
      li.title = p.sess + ': ' + p.label;
    });
  }
  labels.forEach((l, i) => { const p = pinInfo[i]; if (!p) return; l.el.setAttribute('data-st', p.open ? 'open' : (p.mins != null && p.mins <= 60 ? 'soon' : 'closed')); l.st.textContent = p.open ? 'open' : (p.mins != null ? 'in ' + p.label.replace('opens in ', '') : 'closed'); });
  if (G) G.refreshPins();
}

// ---------------------------------------------------------------------------------------------------------------- the land
async function landPoints(n) {
  const L = await import('./globe-land.js?v=g1');
  const W = L.W, H = L.H, AL = L.AL, mask = new Uint8Array(W * H);
  L.LAND.split('|').forEach((row, y) => { let x = 0, v = 0; for (let i = 0; i < row.length; i++) { const r = AL.indexOf(row[i]); if (v) mask.fill(1, y * W + x, y * W + x + r); x += r; v ^= 1; } });
  const pts = [];
  const ga = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < n; i++) {     // a Fibonacci sphere: evenly spread dots, kept where the mask says land
    const sp = 3.5 / Math.sqrt(n);     // the dot spacing: a small random nudge breaks the spiral's moire rows at the limb
    const y = Math.max(-1, Math.min(1, 1 - (i + 0.5) * 2 / n + (Math.random() - 0.5) * 0.55 * sp)), r = Math.sqrt(1 - y * y), th = ga * i + (Math.random() - 0.5) * 0.55 * sp / Math.max(0.05, r);
    const x = Math.cos(th) * r, z = Math.sin(th) * r;
    const lat = Math.asin(y) * 180 / Math.PI, lon = Math.atan2(x, z) * 180 / Math.PI;
    const cx = Math.min(W - 1, Math.floor((lon + 180) / 360 * W)), cy = Math.min(H - 1, Math.floor((90 - lat) / 180 * H));
    if (mask[cy * W + cx]) pts.push(x, y, z);
  }
  const coast = L.COAST.split(';').map((s) => { const a = s.split(',').map(Number); const out = []; let x = 0, y = 0; for (let i = 0; i + 1 < a.length; i += 2) { x += a[i]; y += a[i + 1]; out.push([y / 10, x / 10]); } return out; });
  return { pts, coast };
}

// ---------------------------------------------------------------------------------------------------------------- the view (shared by 3D and 2D)
const view = { yaw: 0, pitch: 0.32, vel: 0, dist: 4.6, distT: 4.6, idleAt: 0, t: 0 };
const ZMIN = 2.2, ZMAX = 7.5;
let G = null;               // the live renderer (3D or 2D)
let labels = [];
let need = true;            // a still frame wanted

function faceCity() {       // start facing the busiest open session, else the next to open
  const open = pinInfo.filter((p) => p.open && p.id !== 'cme');
  const pick = open.length ? open[open.length - 1] : pinInfo.filter((p) => p.mins != null).sort((a, b) => a.mins - b.mins)[0];
  if (pick) { view.yaw = -pick.lon * Math.PI / 180 + 0.35; view.pitch = Math.max(-0.5, Math.min(0.75, pick.lat * Math.PI / 180 * 0.7)); }
}

function makeLabels() {
  const box = $('#mgPins'); if (!box) return;
  box.textContent = '';
  labels = CITIES.map((c) => {
    const el = document.createElement('div'); el.className = 'mg-pin'; el.setAttribute('data-id', c.id);
    const nm = document.createElement('b'); nm.textContent = c.id === 'cme' ? 'CME' : c.name; const st = document.createElement('span');
    const tag = document.createElement('div'); tag.className = 'mg-tag'; tag.appendChild(nm); tag.appendChild(st); el.appendChild(tag); box.appendChild(el);
    return { el, st, c };
  });
}

// ---------------------------------------------------------------------------------------------------------------- input
function bindInput(el) {
  const ps = new Map(); let pinch0 = 0, dist0 = 0, lastTap = 0;
  const kickAll = () => { view.idleAt = performance.now(); need = true; if (G) G.wake(); };
  el.addEventListener('pointerdown', (e) => {
    ps.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (ps.size === 2) { const [a, b] = [...ps.values()]; pinch0 = Math.hypot(a.x - b.x, a.y - b.y); dist0 = view.distT; }
    if (e.pointerType === 'mouse') { try { el.setPointerCapture(e.pointerId); } catch (_) { /* fine */ } }
    host.classList.add('mg-used'); kickAll();
  });
  el.addEventListener('pointermove', (e) => {
    const p = ps.get(e.pointerId); if (!p) return;
    const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY;
    if (ps.size === 1) {
      const k = 0.0062 * (view.dist / 4.1);
      view.yaw += dx * k; view.vel = dx * k * 60;
      view.pitch = Math.max(-1.1, Math.min(1.1, view.pitch + dy * k));
    } else if (ps.size === 2 && pinch0) {
      const [a, b] = [...ps.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y);
      view.distT = Math.max(ZMIN, Math.min(ZMAX, dist0 * pinch0 / Math.max(20, d)));
    }
    kickAll();
  });
  const up = (e) => {
    ps.delete(e.pointerId); if (ps.size < 2) pinch0 = 0;
    if (e.type === 'pointerup' && e.pointerType !== 'mouse') {         // double-tap: zoom in / back out
      const n = performance.now(); if (n - lastTap < 300) { view.distT = view.distT > 3.4 ? 2.6 : 4.6; kickAll(); lastTap = 0; } else lastTap = n;
    }
  };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') up(e); });
  el.addEventListener('dblclick', () => { view.distT = view.distT > 3.4 ? 2.6 : 4.6; kickAll(); });
  el.addEventListener('wheel', (e) => {
    const dir = Math.sign(e.deltaY);
    if ((dir > 0 && view.distT >= ZMAX - 0.01) || (dir < 0 && view.distT <= ZMIN + 0.01)) return;    // at the limit: the page scrolls
    e.preventDefault();
    view.distT = Math.max(ZMIN, Math.min(ZMAX, view.distT * Math.exp(e.deltaY * 0.0012)));
    host.classList.add('mg-used'); kickAll();
  }, { passive: false });
  ['gesturestart', 'gesturechange'].forEach((n) => el.addEventListener(n, (e) => e.preventDefault()));   // iOS: the pinch is the globe's, not a page zoom
}

function stepView(dt) {
  const still = reduced();
  const idle = performance.now() - view.idleAt > 3500;
  view.vel *= Math.exp(-dt * 2.6);
  if (Math.abs(view.vel) < 0.002) view.vel = 0;
  view.yaw += view.vel * dt;
  if (!still && idle) view.yaw += dt * 0.07;
  view.dist += (view.distT - view.dist) * (1 - Math.exp(-dt * 7));
  return Math.abs(view.vel) > 0.002 || Math.abs(view.distT - view.dist) > 0.002;
}

// ---------------------------------------------------------------------------------------------------------------- 3D
const GLSL_STAR = `
  float glow(vec2 c){ float r = length(c); return exp(-r * r * 22.0) + 0.35 * exp(-r * 7.0); }`;
// dark: the mark is light that adds up (alpha untouched); light mode (uInk 1): the same mark as ink, a deep tone of its hue, coverage = its brightness x k
const GLSL_INK = `
  uniform float uInk;
  vec4 ink(vec3 x, float k){ if (uInk < 0.5) return vec4(x, 1.0); float a = max(x.r, max(x.g, x.b)); return vec4(x / max(a, 0.0001) * 0.55, clamp(a * k, 0.0, 1.0)); }`;

function build3D(T, land, canvas) {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'low-power', preserveDrawingBuffer: false });
  if (window.OLYMPUS && window.OLYMPUS.track) { try { window.OLYMPUS.track(renderer); } catch (_) { /* fine */ } }
  renderer.setClearColor(0x000000, 0);
  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(32, 1, 0.1, 200);
  const globe = new T.Group(); scene.add(globe);
  const V3 = (a) => new T.Vector3(a[0], a[1], a[2]);
  // light adds to colour and leaves alpha alone: glows fall on the card's own background instead of painting black squares on it
  const ADD = { blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor };
  const U = { uSun: { value: new T.Vector3(1, 0, 0) }, uSunW: { value: new T.Vector3(1, 0, 0) }, uT: { value: 0 }, uDpr: { value: 1 },
    uViolet: { value: V3(VIOLET) }, uGold: { value: V3(GOLD) }, uMint: { value: V3(MINT) }, uH: { value: 400 }, uInk: { value: 0 } };

  // the planet: near-black sea, a violet rim, the gold terminator line and a sun glint
  const sea = new T.Mesh(new T.SphereGeometry(0.996, 96, 64), new T.ShaderMaterial({
    uniforms: U,
    vertexShader: `varying vec3 vL; varying vec3 vN; varying vec3 vV;
      void main(){ vL = normalize(position); vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position, 1.0); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform vec3 uSun; uniform vec3 uSunW; uniform vec3 uViolet; uniform vec3 uGold; uniform float uInk; varying vec3 vL; varying vec3 vN; varying vec3 vV;
      void main(){
        float s = dot(vL, uSun); float day = smoothstep(-0.14, 0.32, s);
        if (uInk > 0.5) {                                                       // daylight: a pale steel-blue sea, near-white by day, a blue limb
          vec3 cl = mix(vec3(0.79, 0.85, 0.915), vec3(0.95, 0.965, 0.985), day);
          cl = mix(cl, vec3(0.30, 0.50, 0.72), pow(1.0 - max(dot(vN, vV), 0.0), 2.4) * 0.6);
          cl = mix(cl, vec3(0.10, 0.52, 0.80), exp(-pow(s / 0.045, 2.0)) * 0.25);  // the terminator, a thin warm line
          vec3 hh = normalize(uSunW + vV); cl += vec3(1.0, 0.98, 0.92) * pow(max(dot(vN, hh), 0.0), 70.0) * day * 0.18;
          gl_FragColor = vec4(min(cl, vec3(1.0)), 1.0); return;
        }
        vec3 col = mix(vec3(0.016, 0.009, 0.030), vec3(0.105, 0.064, 0.150), day);
        float fr = pow(1.0 - max(dot(vN, vV), 0.0), 2.4);
        col += uViolet * fr * 0.62;
        col += uGold * exp(-pow(s / 0.045, 2.0)) * 0.10;                       // the terminator
        vec3 h = normalize(uSunW + vV); float sp = pow(max(dot(vN, h), 0.0), 70.0) * day;
        col += uGold * sp * 0.55 + vec3(0.70, 0.88, 1.00) * pow(max(dot(vN, h), 0.0), 400.0) * day * 0.5;
        gl_FragColor = vec4(col, 1.0);
      }`,
  }));
  globe.add(sea);

  // the graticule: every 30 degrees, faint
  const gr = [];
  for (let la = -60; la <= 60; la += 30) for (let lo = 0; lo < 360; lo += 4) { const a = vec(la, lo), b = vec(la, lo + 4); gr.push(...a, ...b); }
  for (let lo = 0; lo < 360; lo += 30) for (let la = -84; la < 84; la += 4) { const a = vec(la, lo), b = vec(la + 4, lo); gr.push(...a, ...b); }
  const grG = new T.BufferGeometry(); grG.setAttribute('position', new T.Float32BufferAttribute(gr.map((v) => v * 1.001), 3));
  globe.add(new T.LineSegments(grG, new T.ShaderMaterial({
    uniforms: U, transparent: true, depthWrite: false, ...ADD,
    vertexShader: 'varying vec3 vL; void main(){ vL = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 uViolet; varying vec3 vL;' + GLSL_INK + ' void main(){ gl_FragColor = ink(uViolet * 0.16 * (1.0 - abs(vL.y) * 0.5), 1.5); }',
  })));

  // the land: dots, gold by day, violet by night, a few city sparks on the night side
  const n = land.pts.length / 3, rnd = new Float32Array(n);
  for (let i = 0; i < n; i++) rnd[i] = Math.random();
  const dg = new T.BufferGeometry();
  dg.setAttribute('position', new T.Float32BufferAttribute(land.pts.map((v) => v * 1.0035), 3));
  dg.setAttribute('rnd', new T.BufferAttribute(rnd, 1));
  const dots = new T.Points(dg, new T.ShaderMaterial({
    uniforms: U, transparent: true, depthWrite: false, ...ADD,
    vertexShader: `uniform vec3 uSun; uniform float uDpr; uniform float uH; uniform float uT; attribute float rnd; varying float vDay; varying float vR; varying float vFace;
      void main(){
        vec3 L = normalize(position); vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv;
        vDay = smoothstep(-0.12, 0.25, dot(L, uSun)); vR = rnd;
        vec3 nV = normalize(normalMatrix * L); vFace = dot(nV, normalize(-mv.xyz));
        gl_PointSize = (1.55 + rnd * 0.5) * uDpr * uH / 360.0 * (4.6 / -mv.z);
      }`,
    fragmentShader: `uniform vec3 uViolet; uniform vec3 uGold; uniform vec3 uMint; uniform float uT; varying float vDay; varying float vR; varying float vFace; ${GLSL_INK}
      void main(){
        vec2 c = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.12, length(c));
        vec3 night = uViolet * (0.55 + 0.5 * vR);
        vec3 day = mix(uGold, vec3(1.0, 0.95, 0.82), 0.25 * vR);
        vec3 col = mix(night, day * 0.95, vDay);
        float spark = step(0.965, vR) * (1.0 - vDay) * (0.6 + 0.4 * sin(uT * 2.0 + vR * 80.0));
        col += vec3(0.55, 0.82, 1.00) * spark * 0.9;
        float al = a * mix(0.62, 0.95, vDay) * smoothstep(-0.02, 0.32, vFace);
        gl_FragColor = ink(col * al, 1.0);
      }`,
  }));
  globe.add(dots);

  // coastlines
  const cl = [];
  land.coast.forEach((ring) => { for (let i = 1; i < ring.length; i++) { const a = vec(ring[i - 1][0], ring[i - 1][1]), b = vec(ring[i][0], ring[i][1]); cl.push(...a, ...b); } });
  const cg = new T.BufferGeometry(); cg.setAttribute('position', new T.Float32BufferAttribute(cl.map((v) => v * 1.004), 3));
  globe.add(new T.LineSegments(cg, new T.ShaderMaterial({
    uniforms: U, transparent: true, depthWrite: false, ...ADD,
    vertexShader: 'uniform vec3 uSun; varying float vDay; void main(){ vDay = smoothstep(-0.1, 0.3, dot(normalize(position), uSun)); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 uViolet; uniform vec3 uGold; varying float vDay;' + GLSL_INK + ' void main(){ gl_FragColor = ink(mix(uViolet * 0.75 + 0.08, uGold * 0.55, vDay) * 0.55, 1.1); }',
  })));

  // the atmosphere: a violet rim, warmer on the sunlit limb
  const atm = new T.Mesh(new T.SphereGeometry(1.13, 64, 48), new T.ShaderMaterial({
    uniforms: U, transparent: true, depthWrite: false, side: T.BackSide, ...ADD,
    vertexShader: 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(normalMatrix * normal); vW = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform vec3 uViolet; uniform vec3 uGold; uniform vec3 uSunW; uniform float uInk; varying vec3 vN; varying vec3 vW;
      void main(){ float d = -dot(vN, vec3(0.0, 0.0, 1.0)); float i = pow(smoothstep(0.0, 0.47, d), 2.2) * 0.9 + pow(smoothstep(0.3, 0.47, d), 3.0) * 0.6; float sl = smoothstep(-0.3, 0.8, dot(vW, uSunW));
        vec3 col = mix(uViolet, mix(uViolet, uGold, 0.45), sl * 0.6); gl_FragColor = uInk > 0.5 ? vec4(0.42, 0.62, 0.86, clamp(i, 0.0, 1.0) * 0.38) : vec4(col * i, 1.0); }`,
  }));
  scene.add(atm);

  // stars
  const SN = 2200, sp = new Float32Array(SN * 3), sr = new Float32Array(SN);
  for (let i = 0; i < SN; i++) {
    const u = Math.random() * 2 - 1, th = Math.random() * Math.PI * 2, r = 40 + Math.random() * 30, q = Math.sqrt(1 - u * u);
    sp[i * 3] = Math.cos(th) * q * r; sp[i * 3 + 1] = u * r; sp[i * 3 + 2] = Math.sin(th) * q * r; sr[i] = Math.random();
  }
  const sgeo = new T.BufferGeometry(); sgeo.setAttribute('position', new T.BufferAttribute(sp, 3)); sgeo.setAttribute('rnd', new T.BufferAttribute(sr, 1));
  const stars = new T.Points(sgeo, new T.ShaderMaterial({
    uniforms: U, transparent: true, depthWrite: false, ...ADD,
    vertexShader: `uniform float uDpr; uniform float uT; attribute float rnd; varying float vA; varying float vR;
      void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); vR = rnd;
        vA = (0.35 + 0.65 * rnd) * (0.65 + 0.35 * sin(uT * (0.6 + rnd * 1.8) + rnd * 40.0));
        gl_PointSize = (1.0 + pow(rnd, 5.0) * 3.2) * uDpr; }`,
    fragmentShader: `uniform vec3 uViolet; uniform vec3 uGold; varying float vA; varying float vR;
      void main(){ vec2 c = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.0, length(c));
        vec3 col = vR > 0.92 ? mix(uGold, vec3(1.0), 0.4) : mix(vec3(0.86, 0.82, 1.0), uViolet, vR * 0.5);
        gl_FragColor = vec4(col * a * vA, 1.0); }`,
  }));
  scene.add(stars);

  // the session pins: a beam, a glowing head and a ripple at the base
  const pinMat = (frag, vert) => new T.ShaderMaterial({ uniforms: Object.assign({ uCol: { value: new T.Vector3(1, 1, 1) }, uOn: { value: 0 }, uVis: { value: 1 } }, U), transparent: true, depthWrite: false, ...ADD, vertexShader: vert, fragmentShader: GLSL_INK + frag });
  const pinObjs = CITIES.map((c, i) => {
    const g = new T.Group(); const n0 = V3(vec(c.lat, c.lon));
    g.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), n0); g.position.copy(n0);
    const beamG = new T.CylinderGeometry(0.0055, 0.0055, 1, 8, 1, true); beamG.translate(0, 0.5, 0);
    const beam = new T.Mesh(beamG, pinMat('uniform vec3 uCol; uniform float uOn; uniform float uVis; varying float vY; void main(){ gl_FragColor = ink(uCol * (1.0 - vY) * (0.35 + 0.65 * uOn) * uVis, 1.0); }',
      'varying float vY; void main(){ vY = position.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }'));
    g.add(beam);
    const hg = new T.BufferGeometry(); hg.setAttribute('position', new T.Float32BufferAttribute([0, 0, 0], 3));
    const head = new T.Points(hg, pinMat(`uniform vec3 uCol; uniform float uOn; uniform float uT; uniform float uVis; ${GLSL_STAR}
      void main(){ vec2 c = gl_PointCoord - 0.5; float p = 0.85 + 0.15 * sin(uT * 3.0);
        float gw = uInk > 0.5 ? smoothstep(0.30, 0.20, length(c)) + 0.3 * glow(c) : glow(c);    // daylight: a crisp dot with a soft halo, not a smudge
        gl_FragColor = ink(uCol * gw * mix(0.55, 1.15 * p, uOn) * uVis, 1.0); }`,
    `uniform float uDpr; uniform float uH; uniform float uOn; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = mix(16.0, 30.0, uOn) * uDpr * uH / 360.0 * (4.6 / -mv.z); }`));
    g.add(head);
    const ring = new T.Mesh(new T.RingGeometry(0.0, 1.0, 48), pinMat(`uniform vec3 uCol; uniform float uOn; uniform float uT; uniform float uVis; varying vec2 vP;
      void main(){ float r = length(vP); float w = fract(uT * 0.55); float ripple = exp(-pow((r - w) / 0.07, 2.0)) * (1.0 - w);
        float core = exp(-r * r * 30.0) * 0.6; gl_FragColor = ink(uCol * (ripple * uOn + core * (0.3 + 0.7 * uOn)) * 0.9 * uVis, 1.0); }`,
    'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }'));
    ring.rotation.x = -Math.PI / 2; ring.position.y = 0.006; ring.scale.setScalar(0.085);
    g.add(ring);
    globe.add(g);
    return { g, beam, head, ring, n0, h: 0.1, i };
  });

  // the hand-off arcs: a faint path and comets of light flowing along it
  const arcObjs = ARCS.map(([a, b], k) => {
    const A = V3(vec(CITIES.find((c) => c.id === a).lat, CITIES.find((c) => c.id === a).lon)), B = V3(vec(CITIES.find((c) => c.id === b).lat, CITIES.find((c) => c.id === b).lon));
    const ang = A.angleTo(B), N = 220, pos = [], us = [];
    for (let i = 0; i <= N; i++) {
      const t = i / N; const p = new T.Vector3().copy(A).multiplyScalar(Math.sin((1 - t) * ang) / Math.sin(ang)).add(B.clone().multiplyScalar(Math.sin(t * ang) / Math.sin(ang)));
      p.normalize().multiplyScalar(1.01 + Math.sin(Math.PI * t) * (0.12 + ang * 0.16)); pos.push(p.x, p.y, p.z); us.push(t);
    }
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('u', new T.Float32BufferAttribute(us, 1));
    const mat = new T.ShaderMaterial({
      uniforms: Object.assign({ uOn: { value: 0 }, uK: { value: k * 0.31 } }, U), transparent: true, depthWrite: false, ...ADD,
      vertexShader: `uniform float uDpr; uniform float uH; uniform float uT; uniform float uK; uniform float uOn; attribute float u; varying float vU; varying float vG;
        void main(){ vU = u; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mv;
          float p = fract(u * 1.6 - uT * 0.22 - uK); vG = pow(p, 10.0) + 0.7 * pow(fract(u * 1.6 - uT * 0.22 - uK + 0.5), 14.0);
          gl_PointSize = (1.9 + 4.2 * vG) * uDpr * uH / 360.0 * (4.6 / -mv.z); }`,
      fragmentShader: `uniform vec3 uGold; uniform vec3 uViolet; uniform vec3 uMint; uniform float uOn; varying float vU; varying float vG; ${GLSL_INK}
        void main(){ vec2 c = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.05, length(c));
          float ends = smoothstep(0.0, 0.06, vU) * smoothstep(1.0, 0.94, vU);
          vec3 base = mix(uViolet, uGold, 0.35) * (0.26 + 0.14 * uOn); vec3 head = mix(uGold, uMint, uOn * 0.5);
          gl_FragColor = ink((base + head * vG * (0.55 + 0.75 * uOn)) * a * ends, 0.85); }`,
    });
    const pts = new T.Points(geo, mat); globe.add(pts);
    return { a, b, mat, pts };
  });

  // the light / dark switch (html[data-scheme]): ink on a daylight sea (ordinary alpha blending), or light adding up on the night card
  const inkMats = []; scene.traverse((o) => { if (o.material && o.material.blending === T.CustomBlending) inkMats.push(o.material); });
  let inkOn = -1;
  function scheme() {
    const day = dayLight() ? 1 : 0; if (day === inkOn) return; inkOn = day;
    U.uInk.value = day;
    inkMats.forEach((m) => { if (day) m.blending = T.NormalBlending; else Object.assign(m, ADD); });
    const P = palette(); U.uViolet.value.set(P.v[0], P.v[1], P.v[2]); U.uGold.value.set(P.g[0], P.g[1], P.g[2]); U.uMint.value.set(P.m[0], P.m[1], P.m[2]);
    stars.visible = !day;
    refreshPins();
  }

  const sunL = new T.Vector3(), q = new T.Quaternion(), tmp = new T.Vector3(), camDir = new T.Vector3();
  let W = 0, Hh = 0;
  function size() {
    const r = canvas.getBoundingClientRect(); const w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
    if (w === W && h === Hh) return;
    W = w; Hh = h; const dpr = Math.min(2, window.devicePixelRatio || 1, PF() ? PF().dpr() : 9);
    renderer.setPixelRatio(dpr); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
    U.uDpr.value = dpr; U.uH.value = Math.min(h, w * 1.1);
  }
  function refreshPins() {
    pinInfo.forEach((p, i) => {
      const o = pinObjs[i]; if (!o) return;
      const P = palette(), col = p.open ? P.m : (p.mins != null && p.mins <= 60 ? P.g : P.v);
      ['beam', 'head', 'ring'].forEach((k) => { o[k].material.uniforms.uCol.value.set(col[0], col[1], col[2]); o[k].material.uniforms.uOn.value = p.open ? 1 : 0; });
      o.h = p.open ? (p.id === 'cme' ? 0.12 : 0.2) : 0.07; o.beam.scale.y = o.h; o.head.position.y = o.h;
    });
    arcObjs.forEach((a) => { const f = pinInfo.find((p) => p.id === a.a); a.mat.uniforms.uOn.value = f && f.open ? 1 : 0; });
  }
  function render(t) {
    size(); scheme();
    const s = sun(new Date()); const sv = vec(s.lat, s.lon); sunL.set(sv[0], sv[1], sv[2]);
    // a narrow phone frames the globe a little further out
    const fit = camera.aspect < 1 ? 1 + (1 - camera.aspect) * 0.55 : 0.9;
    const lift = 0.05 * Math.min(1, view.dist / 4.6);            // the globe sits a little high: the caption has the bottom
    camera.position.set(0, -lift, view.dist * fit); camera.lookAt(0, -lift, 0); camera.updateMatrixWorld();
    globe.rotation.set(view.pitch, view.yaw, 0, 'XYZ'); globe.updateMatrixWorld(true);
    stars.rotation.y = view.yaw * 0.12; stars.rotation.x = view.pitch * 0.12;
    q.copy(globe.quaternion); U.uSun.value.copy(sunL); U.uSunW.value.copy(sunL).applyQuaternion(q);
    U.uT.value = t;
    // the labels follow their pins (hidden on the far side)
    camDir.copy(camera.position).normalize();
    labels.forEach((l, i) => {
      const o = pinObjs[i]; tmp.copy(o.n0).multiplyScalar(1 + o.h + 0.02).applyMatrix4(globe.matrixWorld);
      const facing = tmp.clone().normalize().dot(camDir);
      const fv = Math.max(0, Math.min(1, facing / 0.2)); o.beam.material.uniforms.uVis.value = fv; o.head.material.uniforms.uVis.value = fv; o.ring.material.uniforms.uVis.value = fv;
      tmp.project(camera);
      const x = (tmp.x * 0.5 + 0.5) * W, y = (-tmp.y * 0.5 + 0.5) * Hh;
      const vis = facing > 0.18 && x > 30 && x < W - 30 && y > 52 && y < Hh - 64;     // clear of the header and the caption
      l.el.style.opacity = vis ? String(Math.min(1, (facing - 0.18) * 4, (y - 52) / 24, (Hh - 64 - y) / 24)) : '0';
      l.el.style.transform = 'translate3d(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px,0)';
    });
    renderer.render(scene, camera);
    state.frames++;
  }
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); state.mode = 'lost'; stop(); });
  return { render, refreshPins, scheme, kind: '3d' };
}

// ---------------------------------------------------------------------------------------------------------------- 2D (no WebGL)
function build2D(land, canvas) {
  const cx = canvas.getContext('2d'); if (!cx) return null;
  const pts = land.pts; const n = pts.length / 3;
  const col = (c, a) => 'rgba(' + Math.round(c[0] * 255) + ',' + Math.round(c[1] * 255) + ',' + Math.round(c[2] * 255) + ',' + a + ')';
  function rot(x, y, z) {      // yaw about y, then pitch about x (the 3D globe's order)
    const cy = Math.cos(view.yaw), sy = Math.sin(view.yaw), cp = Math.cos(view.pitch), spp = Math.sin(view.pitch);
    const x1 = x * cy + z * sy, z1 = -x * sy + z * cy; return [x1, y * cp - z1 * spp, y * spp + z1 * cp];
  }
  function render() {
    const r = canvas.getBoundingClientRect(); const dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = Math.round(r.width * dpr), h = Math.round(r.height * dpr); if (canvas.width !== w) canvas.width = w; if (canvas.height !== h) canvas.height = h;
    cx.clearRect(0, 0, w, h);
    const R = Math.min(w, h) * 0.42 * (4.6 / view.dist), ox = w / 2, oy = h / 2;
    const s = sun(new Date()); const sv = vec(s.lat, s.lon);
    const lt = dayLight(), V = lt ? INK2D.v : VIOLET, Gd = lt ? INK2D.g : GOLD, M = lt ? INK2D.m : MINT;   // light mode: deep inks on a pale sea
    const g = cx.createRadialGradient(ox, oy, R * 0.9, ox, oy, R * 1.22); g.addColorStop(0, col(V, lt ? 0.16 : 0.35)); g.addColorStop(1, col(V, 0));
    cx.fillStyle = g; cx.beginPath(); cx.arc(ox, oy, R * 1.22, 0, Math.PI * 2); cx.fill();
    cx.fillStyle = lt ? '#d6e2ee' : '#07040d'; cx.beginPath(); cx.arc(ox, oy, R, 0, Math.PI * 2); cx.fill();
    const ds = Math.max(1, R / 170);
    for (let i = 0; i < n; i++) {
      const p = rot(pts[i * 3], pts[i * 3 + 1], pts[i * 3 + 2]); if (p[2] <= 0.02) continue;
      const day = pts[i * 3] * sv[0] + pts[i * 3 + 1] * sv[1] + pts[i * 3 + 2] * sv[2] > 0;
      cx.fillStyle = day ? col(Gd, 0.85 * p[2] + 0.1) : col(V, 0.6 * p[2] + 0.1);
      cx.fillRect(ox + p[0] * R - ds / 2, oy - p[1] * R - ds / 2, ds, ds);
    }
    pinInfo.forEach((pi, i) => {
      const v = vec(pi.lat, pi.lon); const p = rot(v[0], v[1], v[2]); const l = labels[i];
      if (p[2] <= 0.1) { if (l) l.el.style.opacity = '0'; return; }
      const x = ox + p[0] * R, y = oy - p[1] * R; const c = pi.open ? M : (pi.mins != null && pi.mins <= 60 ? Gd : V);
      cx.fillStyle = col(c, 0.35); cx.beginPath(); cx.arc(x, y, 9 * dpr, 0, Math.PI * 2); cx.fill();
      cx.fillStyle = col(c, 1); cx.beginPath(); cx.arc(x, y, 3.5 * dpr, 0, Math.PI * 2); cx.fill();
      const cy = (y - 10 * dpr) / dpr; if (l) { l.el.style.opacity = cy > 52 && cy < h / dpr - 64 ? '1' : '0'; l.el.style.transform = 'translate3d(' + (x / dpr).toFixed(1) + 'px,' + ((y - 10 * dpr) / dpr).toFixed(1) + 'px,0)'; }
    });
    state.frames++;
  }
  return { render, refreshPins() { need = true; }, kind: '2d' };
}

// ---------------------------------------------------------------------------------------------------------------- the loop
let raf = 0, last = 0, onScreen = false;
// day-olyperf: OlyPerf (olympus/perf.js): the loop rides the ONE shared loop (never while hidden / off screen), lite = ~24 fps + DPR 1.25
const PF = () => window.OlyPerf || null;
const nextFrame = (f) => { const P = PF(); return P && P.frame ? P.frame(f, host) : requestAnimationFrame(f); };
const cancelFrame = (r) => { if (typeof r === 'function') r(); else cancelAnimationFrame(r); };
const homeEl = document.getElementById('home');
const live = () => onScreen && !document.hidden && !(homeEl && homeEl.hidden);
function frame(n) {
  raf = 0; if (!G || !live()) return;
  if ((root.getAttribute('data-fx') === 'low' || (PF() && PF().tier === 'lite')) && last && n - last < 40) { raf = nextFrame(frame); return; }   // effects Low / lite: ~24 fps
  const dt = last ? Math.min(0.1, (n - last) / 1000) : 0.016; last = n;
  const moving = stepView(dt);
  view.t += dt;
  G.render(view.t);
  need = false;
  if ((!reduced() && G.kind === '3d') || moving) raf = nextFrame(frame);
  else last = 0;
}
function wake() { if (G && live() && !raf) { raf = nextFrame(frame); } }
function stop() { if (raf) cancelFrame(raf); raf = 0; last = 0; }

async function start() {
  if (state.mode !== 'idle') return;
  state.mode = 'loading';
  const canvas = $('#mgCv');
  try {
    const small = Math.min(window.innerWidth, window.innerHeight) < 600;
    const land = await landPoints(small ? 52000 : 76000);
    let T = null;
    try {
      const probe = document.createElement('canvas');
      const pg = probe.getContext('webgl2') || probe.getContext('webgl'), ok = !!pg;
      try { const lx = pg && pg.getExtension('WEBGL_lose_context'); if (lx) lx.loseContext(); } catch (_) { /* the probe goes with GC */ }   // day-olyperf: no idle probe context
      if (ok) T = await import('./three.module.min.js');
    } catch (_) { T = null; }
    G = null;
    if (T) { try { G = build3D(T, land, canvas); } catch (e) { state.error = String(e && e.message || e); G = null; } }
    if (!G) G = build2D(land, canvas);
    if (!G) { state.mode = 'off'; return; }
    G.wake = wake;
    state.mode = G.kind; host.setAttribute('data-gl', G.kind);
    faceCity(); text(); G.refreshPins();
    G.render(0); state.first = true;
    host.classList.add('mg-on');
    wake();
  } catch (e) { state.mode = 'error'; state.error = String(e && e.message || e); }
}

function init() {
  if (!host) return;
  makeLabels(); text();
  setInterval(() => { if (!document.hidden) { text(); if (G && reduced()) { need = true; wake(); } } }, 30000);
  bindInput($('#mgStage'));
  const go = () => { const ric = window.requestIdleCallback || ((f) => setTimeout(f, 120)); ric(() => start(), { timeout: 1500 }); };
  if ('IntersectionObserver' in window) {
    new IntersectionObserver((es) => {
      onScreen = es.some((e) => e.isIntersecting);
      if (onScreen) { if (state.mode === 'idle') go(); else wake(); } else stop();
    }, { rootMargin: '120px 0px' }).observe(host);
  } else { onScreen = true; go(); }
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); else { text(); wake(); } });
  if (homeEl) new MutationObserver(() => { if (homeEl.hidden) stop(); else wake(); }).observe(homeEl, { attributes: true, attributeFilter: ['hidden'] });
  new MutationObserver(() => { need = true; wake(); }).observe(root, { attributes: true, attributeFilter: ['data-fx', 'data-scheme'] });   // the light / dark switch: drawn again
  window.addEventListener('resize', () => { need = true; wake(); });
}
init();
