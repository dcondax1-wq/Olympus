/* THE BRAIN, the 3D scene (brain/brain-scene.js, ES module, loaded after the first paint by brain.js).
 * night-brain4 (owner: "a 3D brain that's way better than what we have"): an anatomical brain made of ~64,000 glowing particles, built
 * procedurally here: two hemispheres (deformed ellipsoids, a flat medial wall = the central fissure), temporal lobes, a striped cerebellum
 * and a stem; the gyri / sulci come from domain-warped 3D simplex noise (crests bright and raised, grooves dark and sunk, fewer particles
 * in a groove). Synapse lightning: comets of light running along curved, kinked neuron paths (short arcs inside a region, long tracts
 * between regions). Each bot's region tints its patch of cortex in the bot's colour (LIT gold, ATLAS mint ...); the rest is base violet
 * #7a7d80 on #050308. Busier = brighter + more lightning; in a trade (hot 2) / armed (hot 1) the region throbs with a heartbeat wave.
 * No live feed (setLive(false)): the brain idles in violet, regions only hinted. Own small bloom (bright pass + 4-level blur + add, ACES).
 * Camera: a cinematic intro (flies in from far while the particles assemble from a scattered vortex), slow auto-rotate, drag to orbit,
 * pinch / wheel to zoom, all damped; fly(id) glides to a region. three.js r160 = the site's own copy only (../jarvis/three.module.min.js).
 *   create(canvas, regions, cfg) -> Promise<api | null>
 *     regions = [{ id, color }]   cfg = { onPick(id), reduce, low, onFrame() }
 *     api = { fly(id | null), fire(id, n), setPulse({id: 0..1}), setHot({id: 0..2}), setLive(bool), project(id) -> {x, y, z, vis},
 *             stats(), dispose(), THREE }
 * Quality steps: 0 hq (bloom, DPR <= 2, 64k particles) -> 1 DPR 1.25 -> 2 no bloom -> 3 low (DPR 1, 24k particles, 30 fps).
 * Starts low on Save-Data, ?lite=1, <= 2 cores / 2 GB or a software GL renderer; steps down by itself on slow frames; ?fx=hq pins hq.
 * Reduced motion: no intro, no drift, no lightning, a still frame redrawn on touch. Paused on a hidden tab / canvas off screen.
 * Read only: draws, sends nothing. */
const THREE_LOCAL = '../jarvis/three.module.min.js';
async function loadThree() {
  try { const m = await import(THREE_LOCAL); if (m && m.WebGLRenderer) return m; } catch (_) { /* no 3D */ }
  return null;
}
export function isLowPower(w) {
  const n = (w && w.navigator) || {}, q = String((w && w.location && w.location.search) || '');
  if (/[?&]fx=(hq|3d)/.test(q)) return false;
  if (/[?&]lite=1/.test(q)) return true;
  return (+n.hardwareConcurrency > 0 && +n.hardwareConcurrency <= 2) || (+n.deviceMemory > 0 && +n.deviceMemory <= 2) || !!(n.connection && n.connection.saveData);
}

function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const sstep = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** 3D simplex noise (Gustavson), seeded */
function makeNoise(R) {
  const perm = Array.from({ length: 256 }, (_, i) => i);
  for (let i = 255; i > 0; i--) { const j = Math.floor(R() * (i + 1)); const t = perm[i]; perm[i] = perm[j]; perm[j] = t; }
  const p = new Uint8Array(512); for (let i = 0; i < 512; i++) p[i] = perm[i & 255];
  const G = [1, 1, 0, -1, 1, 0, 1, -1, 0, -1, -1, 0, 1, 0, 1, -1, 0, 1, 1, 0, -1, -1, 0, -1, 0, 1, 1, 0, -1, 1, 0, 1, -1, 0, -1, -1];
  const F3 = 1 / 3, G3 = 1 / 6;
  const c = (x, y, z, h) => { let t = 0.6 - x * x - y * y - z * z; if (t < 0) return 0; const g = (h % 12) * 3; t *= t; return t * t * (G[g] * x + G[g + 1] * y + G[g + 2] * z); };
  return (x, y, z) => {
    const s = (x + y + z) * F3, i = Math.floor(x + s), j = Math.floor(y + s), k = Math.floor(z + s), t = (i + j + k) * G3;
    const x0 = x - i + t, y0 = y - j + t, z0 = z - k + t;
    let i1, j1, k1, i2, j2, k2;
    if (x0 >= y0) { if (y0 >= z0) { i1 = 1; j1 = 0; k1 = 0; i2 = 1; j2 = 1; k2 = 0; } else if (x0 >= z0) { i1 = 1; j1 = 0; k1 = 0; i2 = 1; j2 = 0; k2 = 1; } else { i1 = 0; j1 = 0; k1 = 1; i2 = 1; j2 = 0; k2 = 1; } }
    else if (y0 < z0) { i1 = 0; j1 = 0; k1 = 1; i2 = 0; j2 = 1; k2 = 1; } else if (x0 < z0) { i1 = 0; j1 = 1; k1 = 0; i2 = 0; j2 = 1; k2 = 1; } else { i1 = 0; j1 = 1; k1 = 0; i2 = 1; j2 = 1; k2 = 0; }
    const ii = i & 255, jj = j & 255, kk = k & 255;
    return 32 * (c(x0, y0, z0, p[ii + p[jj + p[kk]]])
      + c(x0 - i1 + G3, y0 - j1 + G3, z0 - k1 + G3, p[ii + i1 + p[jj + j1 + p[kk + k1]]])
      + c(x0 - i2 + 2 * G3, y0 - j2 + 2 * G3, z0 - k2 + 2 * G3, p[ii + i2 + p[jj + j2 + p[kk + k2]]])
      + c(x0 - 0.5, y0 - 0.5, z0 - 0.5, p[ii + 1 + p[jj + 1 + p[kk + 1]]]));
  };
}

/* ---------------- the anatomy (x right, y up, z to the viewer: the front of the brain faces +z) ---------------- */
const COMPS = [
  { k: 'hemi', s: -1, c: [-0.6, 0.1, 0], r: [0.66, 0.84, 1.42], w: 0.355 },
  { k: 'hemi', s: 1, c: [0.6, 0.1, 0], r: [0.66, 0.84, 1.42], w: 0.355 },
  { k: 'temp', s: -1, c: [-0.71, -0.36, 0.24], r: [0.43, 0.34, 0.76], w: 0.07 },
  { k: 'temp', s: 1, c: [0.71, -0.36, 0.24], r: [0.43, 0.34, 0.76], w: 0.07 },
  { k: 'cereb', s: 0, c: [0, -0.56, -0.98], r: [0.9, 0.37, 0.58], w: 0.115 },
  { k: 'stem', s: 0, c: [0, -0.98, -0.42], r: [0.17, 0.56, 0.19], w: 0.03 },
];
const MED = 0.57;                       // a hemisphere's medial wall (|x| from its centre): the central fissure is the gap between them
/** distance from a component's centre to its surface along the unit direction (dx, dy, dz); cap = cut by the medial wall */
function radial(cp, dx, dy, dz) {
  let [a, b, c] = cp.r;
  if (cp.k === 'hemi') {
    const fz = Math.max(dz, 0), bz = Math.max(-dz, 0);
    b *= 1 - 0.2 * fz * fz * fz; a *= 1 - 0.12 * fz * fz; b *= 1 - 0.1 * bz * bz; a *= 1 - 0.1 * bz * bz * bz;
    if (dy < 0) b *= 0.6 + 0.12 * bz;  // a flatter base
    b *= 1 + 0.06 * Math.exp(-(((dz + 0.15) * 2.2) ** 2)) * Math.max(dy, 0);   // the crown a touch behind the middle
  } else if (cp.k === 'cereb') {
    a *= 1 - 0.13 * Math.exp(-((dx * 7) ** 2)) * Math.max(-dz, 0);           // the vermis notch at the back
    if (dy > 0) b *= 0.8;
  }
  let r = 1 / Math.sqrt((dx / a) ** 2 + (dy / b) ** 2 + (dz / c) ** 2), cap = false;
  if (cp.k === 'hemi' && dx * cp.s < 0 && r * Math.abs(dx) > MED) { r = MED / Math.abs(dx); cap = true; }
  return { r, cap, a, b, c };
}
function inside(cp, x, y, z, f) {
  const qx = x - cp.c[0], qy = y - cp.c[1], qz = z - cp.c[2], L = Math.hypot(qx, qy, qz);
  if (L < 1e-6) return true;
  return L < radial(cp, qx / L, qy / L, qz / L).r * f;
}
// where each region sits on the cortex: [component, direction] (the surface point along it becomes the centre)
const SPOTS = {
  lit: [0, [-0.3, 0.52, 0.8]],        // left frontal lobe
  atlas: [1, [0.3, 0.52, 0.8]],       // right frontal lobe
  blitz: [1, [0.45, 0.5, -0.74]],     // right parietal / occipital
  of: [0, [-0.45, 0.5, -0.74]],       // left parietal / occipital
  learn: [-1, [0, 0.93, 0.02]],       // the crown, over both hemispheres (a fixed point)
  risk: [4, [0.42, -0.25, -0.87]],    // the cerebellum + stem (the oldest part: keeps the body alive)
};
function surf(ci, d) {
  if (ci < 0) return d.slice();
  const cp = COMPS[ci], L = Math.hypot(...d), u = d.map((v) => v / L), r = radial(cp, u[0], u[1], u[2]).r;
  return [cp.c[0] + u[0] * r, cp.c[1] + u[1] * r, cp.c[2] + u[2] * r];
}
export const CENTERS = Object.fromEntries(Object.entries(SPOTS).map(([id, [ci, d]]) => [id, surf(ci, d)]));
const REACH = { learn: 0.62, risk: 9 };   // how far a region's tint reaches over the cortex

/** the particles: positions, normals, scatter starts (intro), [brightness, region, weight, seed] */
function buildBrain(N, R, ids) {
  const noise = makeNoise(R);
  const P = new Float32Array(N * 3), Nm = new Float32Array(N * 3), S = new Float32Array(N * 4), A = new Float32Array(N * 4);
  const BASE = 6, riskI = ids.indexOf('risk');
  const cortex = ids.map((id, i) => [id, i]).filter(([id]) => id !== 'risk');
  const wsum = COMPS.reduce((s, c) => s + c.w, 0);
  const fold = (x, y, z, k) => {
    if (k === 'cereb') {                                                  // folia: fine parallel stripes
      const t = Math.sin((y * 1.5 - z * 0.7) * 34 + noise(x * 3, y * 3, z * 3) * 2.4);
      return sstep(-0.92, -0.25, t) * (0.8 + 0.2 * noise(x * 9, y * 9, z * 9));
    }
    if (k === 'stem') return 0.5 + 0.25 * noise(x * 6, y * 6, z * 6);
    const f = 2.75, X = x * f, Y = y * f, Z = z * f;
    const wx = noise(X * 0.5 + 11.3, Y * 0.5, Z * 0.5), wy = noise(X * 0.5, Y * 0.5 + 23.7, Z * 0.5), wz = noise(X * 0.5, Y * 0.5, Z * 0.5 + 41.1);
    const n1 = noise(X + wx * 0.95, Y + wy * 0.95, Z + wz * 0.95), n2 = noise(X * 2.3 + 5.1 + wx, Y * 2.3 - wz, Z * 2.3 + wy);
    let g = sstep(0.04, 0.36, Math.abs(n1)) * (0.65 + 0.35 * sstep(0.0, 0.22, Math.abs(n2)));
    // the two great grooves every brain has: the central sulcus (across the top) and the lateral (Sylvian) fissure (along the side)
    const cs = Math.abs(z - (0.05 - 0.42 * (y - 0.2)) + 0.06 * noise(X, Y, Z));
    if (k === 'hemi' && y > -0.05) g *= 0.25 + 0.75 * sstep(0.015, 0.075, cs);
    return g;
  };
  let n = 0, guard = 0;
  while (n < N && guard++ < N * 12) {
    const interior = false;
    let pick = R() * wsum, ci = 0; while (pick > COMPS[ci].w && ci < COMPS.length - 1) pick -= COMPS[ci++].w;
    if (interior) ci = R() < 0.5 ? 0 : 1;
    const cp = COMPS[ci];
    const u = R() * 2 - 1, th = R() * Math.PI * 2, sq = Math.sqrt(1 - u * u), dx = sq * Math.cos(th), dy = u, dz = sq * Math.sin(th);
    const rd = radial(cp, dx, dy, dz), rmax = Math.max(...cp.r);
    if (R() > (rd.r / rmax) ** 2) continue;                              // even area density
    if (rd.cap && R() > 0.22) continue;                                  // the medial wall stays sparse (the fissure reads dark)
    let x = cp.c[0] + dx * rd.r, y = cp.c[1] + dy * rd.r, z = cp.c[2] + dz * rd.r;
    let hidden = false;
    if (!interior) for (let j = 0; j < COMPS.length && !hidden; j++) if (j !== ci && inside(COMPS[j], x, y, z, 0.985)) hidden = true;
    if (hidden) continue;
    let b, nx, ny, nz;
    if (interior) {
      const k = 0.25 + 0.68 * R(); x = cp.c[0] + dx * rd.r * k; y = cp.c[1] + dy * rd.r * k; z = cp.c[2] + dz * rd.r * k;
      b = -1; nx = dx; ny = dy; nz = dz;
    } else {
      const g = rd.cap ? 0.35 : fold(x, y, z, cp.k);
      if (R() > 0.12 + 0.88 * g) continue;                                 // fewer particles down in a groove
      const push = rd.cap ? 0 : (cp.k === 'cereb' ? 0.03 : 0.075) * (g - 0.6);
      x += dx * rd.r * push; y += dy * rd.r * push; z += dz * rd.r * push;
      b = g;
      if (rd.cap) { nx = -cp.s; ny = 0; nz = 0; } else { const qx = (x - cp.c[0]) / (rd.a * rd.a), qy = (y - cp.c[1]) / (rd.b * rd.b), qz = (z - cp.c[2]) / (rd.c * rd.c), L = Math.hypot(qx, qy, qz) || 1; nx = qx / L; ny = qy / L; nz = qz / L; }
    }
    // the region: the cerebellum + stem are RISK; the cortex goes to its nearest region centre, fading out with distance (base violet beyond)
    let reg = BASE, w = 0;
    if ((cp.k === 'cereb' || cp.k === 'stem') && riskI >= 0) { reg = riskI; w = 0.9; }
    else {
      let bd = 1e9;
      for (const [id, i] of cortex) { const c = CENTERS[id]; const d = Math.hypot(x - c[0], (y - c[1]) * 1.15, z - c[2]); const reach = REACH[id] || 0.8; const wv = 1 - sstep(reach * 0.45, reach, d); if (wv > w || (wv === w && d < bd)) { w = wv; bd = d; reg = i; } }
      if (w <= 0.001) { reg = BASE; w = 0; }
    }
    // the scatter it assembles from (intro): a wide, flattened vortex
    const sr = 4 + R() * 9, sa = R() * Math.PI * 2, sy = (R() - 0.5) * 5;
    P.set([x, y, z], n * 3); Nm.set([nx, ny, nz], n * 3);
    const big = !interior && R() < 0.006;
    S.set([Math.cos(sa) * sr, sy, Math.sin(sa) * sr, interior ? 0.55 : big ? 2.4 : 0.75 + R() * 0.5], n * 4);
    A.set([b, reg, w, R()], n * 4);
    n++;
  }
  // shuffle so any prefix (drawRange: the low tier) is an even sample of the whole brain
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(R() * (i + 1));
    for (const [arr, k] of [[P, 3], [Nm, 3], [S, 4], [A, 4]]) for (let m = 0; m < k; m++) { const t = arr[i * k + m]; arr[i * k + m] = arr[j * k + m]; arr[j * k + m] = t; }
  }
  return { P, Nm, S, A, n, noise };
}

/** synapse paths: short arcs inside a region / the violet cortex + long kinked tracts between regions. Points along each path. */
function buildPaths(B, R, ids, nShort, tractList) {
  const pos = [], ap = [], aq = [], noise = B.noise;
  let paths = 0;
  const push = (pts, ra, rb, kind) => { const seed = R(); pts.forEach((p, k) => { pos.push(p[0], p[1], p[2]); ap.push(k / (pts.length - 1), ra, seed, kind); aq.push(rb); }); paths++; };
  const lift = (p, h) => { const L = Math.hypot(p[0], p[1] + 0.2, p[2]) || 1; return [p[0] + p[0] / L * h, p[1] + (p[1] + 0.2) / L * h, p[2] + p[2] / L * h]; };
  // long tracts: arcs over the cortex, kinked like lightning
  for (const [a, b] of tractList) for (let s = 0; s < 2; s++) {
    const A = CENTERS[a].map((v) => v + (R() - 0.5) * 0.25), Bp = CENTERS[b].map((v) => v + (R() - 0.5) * 0.25);
    const mid = [(A[0] + Bp[0]) / 2, (A[1] + Bp[1]) / 2, (A[2] + Bp[2]) / 2], dist = Math.hypot(A[0] - Bp[0], A[1] - Bp[1], A[2] - Bp[2]);
    const ctrl = lift(mid, 0.25 + dist * 0.22 + R() * 0.2), M = 80, pts = [], sd = R() * 50;
    for (let k = 0; k <= M; k++) {
      const t = k / M, u = 1 - t, p = [u * u * A[0] + 2 * u * t * ctrl[0] + t * t * Bp[0], u * u * A[1] + 2 * u * t * ctrl[1] + t * t * Bp[1], u * u * A[2] + 2 * u * t * ctrl[2] + t * t * Bp[2]];
      const amp = 0.07 * Math.sin(Math.PI * t);
      pts.push([p[0] + noise(t * 7 + sd, 0, 0) * amp, p[1] + noise(0, t * 7 + sd, 3) * amp, p[2] + noise(5, 0, t * 7 + sd) * amp]);
    }
    push(pts, ids.indexOf(a), ids.indexOf(b), 1);
  }
  // short arcs between two nearby particles of the same region (or both base violet)
  const n = B.n, P = B.P, A4 = B.A;
  for (let tries = 0; paths < tractList.length * 2 + nShort && tries < nShort * 40; tries++) {
    const i = Math.floor(R() * n); if (A4[i * 4] < 0.2) continue;
    const ri = A4[i * 4 + 2] > 0.35 ? A4[i * 4 + 1] : 6;
    let j = -1;
    for (let t = 0; t < 40; t++) {
      const c = Math.floor(R() * n), d = Math.hypot(P[c * 3] - P[i * 3], P[c * 3 + 1] - P[i * 3 + 1], P[c * 3 + 2] - P[i * 3 + 2]);
      const rc = A4[c * 4 + 2] > 0.35 ? A4[c * 4 + 1] : 6;
      if (d > 0.14 && d < 0.55 && rc === ri && A4[c * 4] > 0.2) { j = c; break; }
    }
    if (j < 0) continue;
    const a = [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], b = [P[j * 3], P[j * 3 + 1], P[j * 3 + 2]], d = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
    const ctrl = lift([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2], 0.03 + d * 0.28), M = 14, pts = [];
    for (let k = 0; k <= M; k++) { const t = k / M, u = 1 - t; pts.push([0, 1, 2].map((m) => u * u * a[m] + 2 * u * t * ctrl[m] + t * t * b[m])); }
    push(pts, ri, ri, 0);
  }
  return { pos: new Float32Array(pos), ap: new Float32Array(ap), aq: new Float32Array(aq), paths };
}

/* ---------------- shaders ---------------- */
const NR = 7;   // region slots: up to 6 regions + slot 6 = the base violet cortex
const COMMON = `uniform float uTime; uniform float uPx; uniform float uIntro; uniform float uLive; uniform float uFocus; uniform float uSel;
uniform vec3 uCol[${NR}]; uniform vec3 uCtr[${NR}]; uniform float uPulse[${NR}]; uniform float uHot[${NR}]; uniform float uBoost[${NR}]; uniform float uPhase[${NR}];
float selDim(float r){ return (uSel >= 0. && abs(r - uSel) > .5) ? 1. - .55 * uFocus : 1.; }
float h11(float x){ return fract(sin(x * 127.1) * 43758.5453); }`;
const BRAIN_VS = `${COMMON}
attribute vec4 aStart; attribute vec4 aA; uniform vec4 uFire[${NR}]; uniform vec3 uBase; uniform vec3 uDeep;
varying vec3 vC; varying float vA; varying float vCore;
void main(){
  float b = aA.x; int r = int(aA.y + .5); float w = aA.z; float sd = aA.w; float inner = step(b, -.5); b = max(b, 0.);
  // the intro: from a scattered vortex into the brain, each particle on its own delay
  float e = clamp(uIntro * 1.9 - sd * .9, 0., 1.); e = e * e * (3. - 2. * e);
  float ang = (1. - e) * (2.2 + sd * 2.4); float ca = cos(ang), sa = sin(ang);
  vec3 s = vec3(ca * aStart.x - sa * aStart.z, aStart.y, sa * aStart.x + ca * aStart.z);
  vec3 p = mix(s, position, e) + normal * sin(uTime * .8 + sd * 40.) * .006 * e;
  vec4 mv = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mv;
  float live = uLive, pul = uPulse[r] * live, hot = uHot[r] * live, bst = uBoost[r];
  float dc = distance(position, uCtr[r]);
  float beat = hot > 0. ? pow(.5 + .5 * sin(uTime * (2.4 + 1.2 * hot) - dc * 7.), 4.) : 0.;    // a heartbeat rolling out of the region
  vec4 F = uFire[r]; float wave = 0.; if (F.w > 0.) { float fr = (uTime - F.w) * 1.8; wave = exp(-pow((dc - fr) * 5., 2.)) * max(0., 1. - (uTime - F.w) / 2.); }
  float wr = w * mix(.22, 1., live);                    // idle (no live feed): only a hint of each region's colour
  float act = wr * (.25 + .75 * pul + hot * 1.4 * beat + 1.8 * wave + .8 * bst);
  vec3 base = mix(uDeep, uBase, b * b);
  vec3 col = mix(base, uCol[r] * 1.1, clamp(wr * (.6 + .4 * pul) + hot * beat * .25, 0., 1.));
  // synaptic sparkle: a particle flashes now and then (more in a busy region)
  float ph = fract(uTime * (.05 + sd * .09) + sd * 17.3); float tw = pow(smoothstep(.993 - .01 * pul, 1., ph), 2.) * (1. - inner);
  // light the side facing us, keep the back faint (reads as depth, not a flat cloud)
  vec3 V = normalize(cameraPosition - p); float facing = dot(normalize(normal), V);
  float lit = mix(.16, 1., smoothstep(-.35, .55, facing)) * (.82 + .3 * pow(1. - abs(facing), 2.));
  float I = (.12 + .88 * b * b) * (1. + act * 1.7) * lit + tw * 2. + step(1.5, aStart.w) * .5;
  I = mix(I, .1, inner);
  I *= selDim(float(r)) * (1. + (uSel >= 0. && abs(float(r) - uSel) < .5 ? .35 * uFocus : 0.));
  I *= mix(1.8, 1., e);                                 // assembling particles burn brighter
  vC = mix(col, vec3(1.), clamp(tw * .6 + wave * .35 + beat * hot * .12, 0., .8)); vA = I; vCore = tw + wave;
  float ps = uPx * aStart.w * (1. + .35 * act + 1.2 * tw + .8 * wave) / max(.2, -mv.z);
  gl_PointSize = clamp(ps, 1., 40.);
}`;
const BRAIN_FS = `varying vec3 vC; varying float vA; varying float vCore;
void main(){ vec2 q = gl_PointCoord - .5; float d = dot(q, q) * 4.; if (d > 1.) discard;
  float a = exp(-d * 3.2) * (1. - d); a += exp(-d * 14.) * .6 * clamp(vCore, 0., 1.);
  gl_FragColor = vec4(vC * vA, a); }`;
// synapse lightning: points along each path; a comet head (+ tail) runs it on its region's clock, gated per run by how busy it is
const PATH_VS = `${COMMON}
attribute vec4 aP; attribute float aQ; varying vec3 vC; varying float vA;
void main(){
  float t = aP.x; int a = int(aP.y + .5); int b = int(aQ + .5); float sd = aP.z; float lg = aP.w;
  vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv;
  float live = uLive, hot = uHot[a] * live, act = (lg > .5 ? .2 : .08) + .45 * uPulse[a] * live + .4 * hot + .6 * uBoost[a];
  float ph = uPhase[a] * (lg > .5 ? .42 : (1.1 + sd * .9)) + sd * 9.; float cyc = floor(ph), f = fract(ph);
  float on = step(h11(cyc * 1.37 + sd * 311.), act);
  float hp = f * 1.6 - .3, dd = t - hp;
  float head = exp(-dd * dd * (lg > .5 ? 2600. : 380.));
  float tail = dd < 0. ? exp(dd * (lg > .5 ? 9. : 6.)) : 0.;
  float g = on * (head + tail * .38);
  float ends = smoothstep(0., .06, t) * smoothstep(1., .94, t);
  float dimS = (uSel >= 0. && abs(float(a) - uSel) > .5 && abs(float(b) - uSel) > .5) ? 1. - .65 * uFocus : 1.;
  vC = mix(mix(uCol[a], uCol[b], t), vec3(1.), clamp(head * on * .6, 0., .6));
  vA = ((lg > .5 ? .06 : .03) + g * (3. + 2.5 * hot)) * ends * dimS * smoothstep(.75, 1., uIntro);
  gl_PointSize = clamp(uPx * (.5 + (lg > .5 ? 4.2 : 2.6) * head * on + 1.1 * tail * on) / max(.2, -mv.z), 1., 30.);
}`;
const PATH_FS = `varying vec3 vC; varying float vA; void main(){ vec2 q = gl_PointCoord - .5; float d = dot(q, q) * 4.; if (d > 1.) discard; gl_FragColor = vec4(vC * vA, exp(-d * 3.5) * (1. - d)); }`;
// soft volumetric glows: a halo per region + one big violet aura behind the brain (billboards, one draw)
const GLOW_VS = `${COMMON}
attribute vec2 aCorner; attribute vec2 aRK; varying vec2 vQ; varying vec3 vC; varying float vA;
void main(){ int r = int(aRK.x + .5); float big = aRK.y; float live = uLive;
  float p = uPulse[r] * live, hot = uHot[r] * live, sel = (uSel >= 0. && abs(float(r) - uSel) < .5) ? 1. : 0.;
  float beat = hot > 0. ? pow(.5 + .5 * sin(uTime * (2.4 + 1.2 * hot)), 4.) : 0.;
  float breathe = .86 + .14 * sin(uTime * (.5 + p) + float(r) * 1.7);
  vec4 mv = modelViewMatrix * vec4(position, 1.);
  float size = (r == 6 ? 3.1 : mix(.55, 1.25, big)) * (.85 + .3 * p + .25 * uBoost[r] + .25 * beat * hot) * (1. + .2 * sel * uFocus);
  mv.xy += aCorner * size; gl_Position = projectionMatrix * mv;
  vQ = aCorner; vC = uCol[r];
  vA = (r == 6 ? .05 : mix(.12, .055, big) * mix(.3, 1., live) * (.5 + .9 * p + .9 * uBoost[r] + .9 * beat * hot + .6 * sel * uFocus)) * breathe * selDim(float(r)) * smoothstep(.4, 1., uIntro); }`;
const GLOW_FS = `varying vec2 vQ; varying vec3 vC; varying float vA; void main(){ float d = length(vQ); if (d > 1.) discard; float a = exp(-d * d * 3.6) * (1. - d * d); gl_FragColor = vec4(vC * vA * a, 0.); }`;
// dust drifting through the night (moved on the GPU)
const DUST_VS = `attribute vec4 aD; uniform float uTime; uniform float uPx; varying float vA; varying vec3 vC;
void main(){ vec3 p = (aD.xyz - .5) * vec3(16., 9., 16.);
  p.y = mod(p.y + 4.5 + uTime * (.03 + aD.w * .05), 9.) - 4.5; p.x += sin(uTime * .2 + aD.w * 20.) * .3; p.z += cos(uTime * .17 + aD.w * 13.) * .3;
  vec4 mv = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mv;
  vA = (.22 + .2 * sin(uTime * (.7 + aD.w) + aD.x * 40.)) * smoothstep(4.5, 3., abs(p.y)) * smoothstep(1.2, 2.6, length(p));
  vC = aD.w > .85 ? vec3(0.29, 0.69, 0.95) : aD.w > .6 ? vec3(.79, .65, 1.) : vec3(.55, .32, .9);
  gl_PointSize = clamp((.025 + aD.w * .03) * uPx * 9. / max(.1, -mv.z), 1., 14.); }`;
const DUST_FS = `varying float vA; varying vec3 vC; void main(){ float d = length(gl_PointCoord - .5) * 2.; float a = exp(-d * d * 4.) * vA; gl_FragColor = vec4(vC * a, a); }`;
// post: a fullscreen triangle; bright pass, 4-level blur chain, add, ACES, vignette, a whisper of chromatic fringe, grain
const POST_VS = `varying vec2 vU; void main(){ vU = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }`;
const BRIGHT_FS = `precision highp float; uniform sampler2D tIn; uniform float uThr; uniform float uKnee; uniform vec2 uTx; varying vec2 vU;
void main(){ vec3 c = .25 * (texture2D(tIn, vU + uTx * vec2(-.5, -.5)).rgb + texture2D(tIn, vU + uTx * vec2(.5, -.5)).rgb + texture2D(tIn, vU + uTx * vec2(-.5, .5)).rgb + texture2D(tIn, vU + uTx * vec2(.5, .5)).rgb);
 float l = max(c.r, max(c.g, c.b)); float w = smoothstep(uThr, uThr + uKnee, l); gl_FragColor = vec4(min(c * w, vec3(30.)), 1.); }`;
const DOWN_FS = `precision highp float; uniform sampler2D tIn; uniform vec2 uTx; varying vec2 vU;
void main(){ gl_FragColor = vec4(.25 * (texture2D(tIn, vU + uTx * vec2(-1., -1.)).rgb + texture2D(tIn, vU + uTx * vec2(1., -1.)).rgb + texture2D(tIn, vU + uTx * vec2(-1., 1.)).rgb + texture2D(tIn, vU + uTx * vec2(1., 1.)).rgb), 1.); }`;
const BLUR_FS = `precision highp float; uniform sampler2D tIn; uniform vec2 uDir; varying vec2 vU;
void main(){ vec3 c = texture2D(tIn, vU).rgb * .2270270270;
 c += (texture2D(tIn, vU + uDir * 1.3846153846).rgb + texture2D(tIn, vU - uDir * 1.3846153846).rgb) * .3162162162;
 c += (texture2D(tIn, vU + uDir * 3.2307692308).rgb + texture2D(tIn, vU - uDir * 3.2307692308).rgb) * .0702702703; gl_FragColor = vec4(c, 1.); }`;
const COMP_FS = `precision highp float; uniform sampler2D tScene; uniform sampler2D tB0; uniform sampler2D tB1; uniform sampler2D tB2; uniform sampler2D tB3;
uniform float uBloom; uniform float uExp; uniform float uT; uniform vec2 uRes; uniform float uFade; uniform float uBloomOn; varying vec2 vU;
vec3 oRRT(vec3 v){ vec3 a = v * (v + .0245786) - .000090537; vec3 b = v * (.983729 * v + .4329510) + .238081; return a / b; }
vec3 oAces(vec3 c){ const mat3 I = mat3(vec3(.59719, .07600, .02840), vec3(.35458, .90834, .13383), vec3(.04823, .01566, .83777));
 const mat3 O = mat3(vec3(1.60475, -.10208, -.00327), vec3(-.53108, 1.10813, -.07276), vec3(-.07367, -.00605, 1.07602)); c = I * (c / .6); c = oRRT(c); return clamp(O * c, 0., 1.); }
vec3 oSrgb(vec3 c){ return mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c)); }
float oH(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
void main(){ vec2 q = (vU - .5) * vec2(uRes.x / uRes.y, 1.); vec2 off = (vU - .5) * .0035;
 vec3 s = vec3(texture2D(tScene, vU + off).r, texture2D(tScene, vU).g, texture2D(tScene, vU - off).b);
 vec3 b = uBloomOn * (texture2D(tB0, vU).rgb * .45 + texture2D(tB1, vU).rgb * .65 + texture2D(tB2, vU).rgb * .9 + texture2D(tB3, vU).rgb * 1.25);
 vec3 c = (s + b * uBloom) * uExp;
 c = oSrgb(oAces(c));
 float r = length(q * vec2(.9, 1.));
 c *= mix(1., smoothstep(1.2, .2, r), .6);
 c += vec3(.0196, .0118, .0314) + vec3(.06, .025, .11) * smoothstep(.9, 0., r) * .55;   // #050308 + a violet haze behind the brain
 c += (oH(vU * uRes + fract(uT) * 91.) - .5) * .016;
 gl_FragColor = vec4(c * uFade, 1.); }`;

function softGPU(renderer) {   // no real GPU (a software rasteriser): start in the low tier
  try { const g = renderer.getContext(), ext = g.getExtension('WEBGL_debug_renderer_info'); return /swiftshader|llvmpipe|softpipe|software|basic render/i.test(String(ext ? g.getParameter(ext.UNMASKED_RENDERER_WEBGL) : '')); } catch (_) { return false; }
}
// the region pairs a long tract runs between
const TRACTS = [['lit', 'atlas'], ['lit', 'of'], ['atlas', 'blitz'], ['of', 'blitz'], ['lit', 'learn'], ['atlas', 'learn'], ['blitz', 'learn'], ['of', 'learn'],
  ['lit', 'risk'], ['atlas', 'risk'], ['of', 'risk'], ['blitz', 'risk'], ['atlas', 'of'], ['learn', 'risk']];
const easeOutCubic = (t) => 1 - (1 - t) ** 3;

export async function create(canvas, regions, cfg) {
  const C = cfg || {}, THREE = await loadThree();
  if (!THREE || !canvas) return null;
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', stencil: false }); } catch (_) { return null; }
  if (!renderer.getContext()) return null;
  renderer.setClearColor(0x000000, 1);
  const pinned = /[?&]fx=hq/.test(location.search), soft = softGPU(renderer), gl2 = renderer.capabilities.isWebGL2;
  let q = C.low || (soft && !pinned) ? 3 : 0;
  const tierOf = () => (q < 3 ? 'hq' : 'low');
  const ids = regions.map((r) => r.id).slice(0, 6);
  const tractList = TRACTS.filter(([a, b]) => ids.includes(a) && ids.includes(b));   // a hidden region (BLITZ) has no tracts
  const scene = new THREE.Scene();
  const cam = new THREE.PerspectiveCamera(48, 1, 0.05, 120);
  const R = rng(20261206);
  const NMAX = 64000, NLOW = 24000, NSHORT = 380;
  const B = buildBrain(NMAX, R, ids), PA = buildPaths(B, R, ids, NSHORT, tractList);
  const slot = (arr, fill) => { const out = arr.slice(0, 6); while (out.length < 6) out.push(fill()); return out; };
  const cols = slot(regions.map((r) => new THREE.Color(r.color)), () => new THREE.Color(0, 0, 0)).concat([new THREE.Color('#7a7d80')]);
  const ctrs = slot(ids.map((id) => new THREE.Vector3(...CENTERS[id])), () => new THREE.Vector3()).concat([new THREE.Vector3(0, 0.2, 0)]);
  const pulse = Object.fromEntries(ids.map((id) => [id, 0.3])), hot = Object.fromEntries(ids.map((id) => [id, 0]));
  const fire = Array.from({ length: NR }, () => new THREE.Vector4(0, 0, 0, -1));
  const phase = new Array(NR).fill(0).map(() => R() * 10);
  let live = true;
  const U = { uTime: { value: 0 }, uPx: { value: 1 }, uIntro: { value: C.reduce ? 1 : 0 }, uLive: { value: 1 }, uFocus: { value: 0 }, uSel: { value: -1 },
    uCol: { value: cols }, uCtr: { value: ctrs }, uPulse: { value: new Array(NR).fill(0.3) }, uHot: { value: new Array(NR).fill(0) }, uBoost: { value: new Array(NR).fill(0) },
    uPhase: { value: phase.slice() }, uFire: { value: fire }, uBase: { value: new THREE.Color('#9ea1a4') }, uDeep: { value: new THREE.Color('#202326') } };
  const add = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };
  // the brain's particles (one draw)
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(B.P.subarray(0, B.n * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(B.Nm.subarray(0, B.n * 3), 3));
  g.setAttribute('aStart', new THREE.BufferAttribute(B.S.subarray(0, B.n * 4), 4)); g.setAttribute('aA', new THREE.BufferAttribute(B.A.subarray(0, B.n * 4), 4));
  const pts = new THREE.Points(g, new THREE.ShaderMaterial({ uniforms: U, vertexShader: BRAIN_VS, fragmentShader: BRAIN_FS, ...add }));
  pts.frustumCulled = false; pts.renderOrder = 3;
  // the synapse lightning (one draw)
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(PA.pos, 3)); pg.setAttribute('aP', new THREE.BufferAttribute(PA.ap, 4)); pg.setAttribute('aQ', new THREE.BufferAttribute(PA.aq, 1));
  const paths = new THREE.Points(pg, new THREE.ShaderMaterial({ uniforms: U, vertexShader: PATH_VS, fragmentShader: PATH_FS, ...add }));
  paths.frustumCulled = false; paths.renderOrder = 4;
  // glows: per region a wide halo + a heart, + the aura (one draw)
  const gp = [], gc = [], grk = [], gi = [];
  const quadAt = (c, r, big) => { const base = gp.length / 3; for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { gp.push(c[0], c[1], c[2]); gc.push(x, y); grk.push(r, big); } gi.push(base, base + 1, base + 2, base, base + 2, base + 3); };
  quadAt([0, 0.1, -0.1], 6, 1);
  ids.forEach((id, r) => { const c = CENTERS[id], k = 0.88; for (const big of [1, 0]) quadAt([c[0] * k, c[1] * k + 0.02, c[2] * k], r, big); });
  const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.Float32BufferAttribute(gp, 3)); gg.setAttribute('aCorner', new THREE.Float32BufferAttribute(gc, 2)); gg.setAttribute('aRK', new THREE.Float32BufferAttribute(grk, 2)); gg.setIndex(gi);
  const glows = new THREE.Mesh(gg, new THREE.ShaderMaterial({ uniforms: U, vertexShader: GLOW_VS, fragmentShader: GLOW_FS, ...add, depthTest: false }));
  glows.frustumCulled = false; glows.renderOrder = 1;
  // dust
  const ND = 700, dd = new Float32Array(ND * 4); for (let i = 0; i < dd.length; i++) dd[i] = R();
  const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(ND * 3), 3)); dg.setAttribute('aD', new THREE.BufferAttribute(dd, 4));
  const dust = new THREE.Points(dg, new THREE.ShaderMaterial({ uniforms: { uTime: U.uTime, uPx: U.uPx }, vertexShader: DUST_VS, fragmentShader: DUST_FS, ...add }));
  dust.frustumCulled = false; dust.renderOrder = 0;
  // the ring that marks the region in focus
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.36, 0.006, 6, 120), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
  ring.renderOrder = 5;
  // the occluder: the brain's hull, a touch inside the particles, drawn to depth only, so the far side of the brain and whatever
  // sits behind it (the cerebellum seen from the front) stay hidden: the brain reads solid, not as a see-through cloud. One draw.
  const sph = new THREE.SphereGeometry(1, 72, 48), sp = sph.attributes.position, si = sph.index.array, op = [], oi = [];
  COMPS.forEach((cp) => {
    const base = op.length / 3;
    for (let i = 0; i < sp.count; i++) { const dx = sp.getX(i), dy = sp.getY(i), dz = sp.getZ(i), r = radial(cp, dx, dy, dz).r * (cp.k === 'stem' ? 0.8 : 0.955); op.push(cp.c[0] + dx * r, cp.c[1] + dy * r, cp.c[2] + dz * r); }
    for (let i = 0; i < si.length; i++) oi.push(base + si[i]);
  });
  sph.dispose();
  const og = new THREE.BufferGeometry(); og.setAttribute('position', new THREE.Float32BufferAttribute(op, 3)); og.setIndex(oi);
  const occ = new THREE.Mesh(og, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: true }));
  occ.renderOrder = -1; occ.frustumCulled = false;
  for (const o of [occ, dust, glows, pts, paths, ring]) scene.add(o);
  const shortPaths = PA.paths - tractList.length * 2;
  function applyTier() {
    g.setDrawRange(0, q >= 3 ? Math.min(NLOW, B.n) : B.n);
    const keep = q >= 3 ? tractList.length * 2 + Math.round(shortPaths * 0.55) : PA.paths;
    let k = 0, cnt = 0; const T = PA.ap; for (let i = 0; i < T.length / 4; i++) { if (i && T[i * 4] === 0) k++; if (k >= keep) break; cnt++; }
    pg.setDrawRange(0, cnt); dust.geometry.setDrawRange(0, q >= 3 ? 240 : ND);
  }

  // ---- post: HDR target + bloom chain (q 0-1) ----
  const quad = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)), null);
  quad.frustumCulled = false; const qScene = new THREE.Scene(); qScene.add(quad); const qCam = new THREE.Camera();
  const mk = (fs, u) => new THREE.ShaderMaterial({ vertexShader: POST_VS, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false });
  const brightM = mk(BRIGHT_FS, { tIn: { value: null }, uThr: { value: 0.55 }, uKnee: { value: 0.9 }, uTx: { value: new THREE.Vector2() } });
  const downM = mk(DOWN_FS, { tIn: { value: null }, uTx: { value: new THREE.Vector2() } });
  const blurM = mk(BLUR_FS, { tIn: { value: null }, uDir: { value: new THREE.Vector2() } });
  const compM = mk(COMP_FS, { tScene: { value: null }, tB0: { value: null }, tB1: { value: null }, tB2: { value: null }, tB3: { value: null }, uBloom: { value: 0.85 }, uExp: { value: 0.55 },
    uT: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) }, uFade: { value: C.reduce ? 1 : 0 }, uBloomOn: { value: 1 } });
  let rtScene = null, BL = [], BT = [];
  const rtOpt = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false };
  function buildTargets(w, h) {
    for (const r of [rtScene, ...BL, ...BT]) r && r.dispose();
    rtScene = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 0, depthBuffer: true, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    BL = []; BT = []; let bw = w, bh = h;
    for (let i = 0; i < 4; i++) { bw = Math.max(2, Math.round(bw / 2)); bh = Math.max(2, Math.round(bh / 2)); BL.push(new THREE.WebGLRenderTarget(bw, bh, rtOpt)); BT.push(new THREE.WebGLRenderTarget(bw, bh, rtOpt)); }
  }
  void gl2;
  const pass = (mat, target) => { quad.material = mat; renderer.setRenderTarget(target); renderer.render(qScene, qCam); };
  let sceneCalls = 0;
  function draw(time) {
    // the scene always goes through the HDR target + composite (tone map, haze, fade); the blur chain only with bloom (q 0-1)
    if (!rtScene) { renderer.setRenderTarget(null); renderer.render(scene, cam); sceneCalls = renderer.info.render.calls; return; }
    renderer.setRenderTarget(rtScene); renderer.clear(); renderer.render(scene, cam); sceneCalls = renderer.info.render.calls;
    const bloom = q < 2;
    if (bloom) {
      brightM.uniforms.tIn.value = rtScene.texture; brightM.uniforms.uTx.value.set(1 / rtScene.width, 1 / rtScene.height); pass(brightM, BL[0]);
      for (let i = 0; i < BL.length; i++) {
        if (i) { downM.uniforms.tIn.value = BL[i - 1].texture; downM.uniforms.uTx.value.set(0.5 / BL[i - 1].width, 0.5 / BL[i - 1].height); pass(downM, BL[i]); }
        blurM.uniforms.tIn.value = BL[i].texture; blurM.uniforms.uDir.value.set(1 / BL[i].width, 0); pass(blurM, BT[i]);
        blurM.uniforms.tIn.value = BT[i].texture; blurM.uniforms.uDir.value.set(0, 1 / BL[i].height); pass(blurM, BL[i]);
      }
    }
    compM.uniforms.uBloomOn.value = bloom ? 1 : 0;
    compM.uniforms.tScene.value = rtScene.texture; ['tB0', 'tB1', 'tB2', 'tB3'].forEach((k, i) => { compM.uniforms[k].value = BL[i].texture; });
    compM.uniforms.uT.value = time; pass(compM, null);
  }

  // ---- camera: an orbit (azimuth th, elevation ph, distance rad) around a target, everything damped ----
  const HOME_T = new THREE.Vector3(0, -0.12, -0.05);
  const cur = { th: -0.55, ph: 0.42, rad: 6, t: HOME_T.clone() }, want = { th: -0.55, ph: 0.42, rad: 6, t: HOME_T.clone() };
  let homeRad = 6, sel = null, lastTouch = -1e9, vel = 0, focus = 0;
  const intro = { t0: -1, dur: C.reduce ? 0 : 4.2 };
  const pointers = new Map(); let drag = null, pinch = null;
  const RMIN = 1.9, RMAX = 16;
  function fit() {
    const vf = cam.fov * Math.PI / 360, hf = Math.atan(Math.tan(vf) * cam.aspect);
    return Math.max(4.2, 1.85 / Math.tan(Math.min(vf, hf)));
  }
  function aim(id) {
    sel = ids.includes(id) ? id : null;
    if (!sel) { want.t.copy(HOME_T); want.rad = homeRad; want.ph = 0.42; return; }
    const c = new THREE.Vector3(...CENTERS[sel]), n = c.clone().sub(new THREE.Vector3(0, 0.05, -0.1)).normalize();
    if (sel === 'learn') n.set(0.15, 1, 0.55).normalize();
    let th = Math.atan2(n.x, n.z); while (th - want.th > Math.PI) th -= Math.PI * 2; while (th - want.th < -Math.PI) th += Math.PI * 2;
    want.th = th; want.ph = Math.max(-0.25, Math.min(1.1, Math.asin(Math.max(-1, Math.min(1, n.y))) * 0.85 + 0.1));
    want.t.copy(c).multiplyScalar(0.72); want.rad = Math.max(2.6, homeRad * 0.52);
  }
  const size = () => {
    const w = canvas.clientWidth || 390, h = canvas.clientHeight || 420;
    const dpr = q === 0 ? Math.min(2, window.devicePixelRatio || 1, window.OlyPerf ? window.OlyPerf.dpr() : 9) : q === 1 ? Math.min(1.25, window.devicePixelRatio || 1) : 1;
    renderer.setPixelRatio(dpr);
    renderer.setSize(w, h, false); cam.aspect = w / h; cam.fov = w / h < 0.8 ? 50 : 42; cam.updateProjectionMatrix();
    const was = homeRad; homeRad = fit(); if (!sel) want.rad = Math.max(RMIN, Math.min(RMAX, want.rad * homeRad / was));
    U.uPx.value = 0.0125 * h * renderer.getPixelRatio() / (2 * Math.tan(cam.fov * Math.PI / 360)) * (q >= 3 ? 1.35 : 1);
    const v = renderer.getDrawingBufferSize(new THREE.Vector2()); buildTargets(v.x, v.y); compM.uniforms.uRes.value.copy(v);
  };
  size(); want.rad = cur.rad = homeRad; applyTier();
  if (!C.reduce) { cur.rad = homeRad * 4.2; cur.th = want.th - 1.5; cur.ph = 0.95; }
  const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(() => { size(); kick(); }) : null; if (ro) ro.observe(canvas); else window.addEventListener('resize', size);
  function setQ(n) { q = n; applyTier(); size(); }

  // ---- input: drag orbits (touch: sideways, the page still scrolls up / down), two fingers pinch, the wheel zooms; a tap picks ----
  const wp = new THREE.Vector3(), camDir = new THREE.Vector3();
  const proj = (id) => {
    const c = CENTERS[id]; wp.set(c[0], c[1], c[2]);
    const n = wp.clone().sub(new THREE.Vector3(0, 0.05, -0.1)).normalize(), facing = n.dot(camDir.copy(cam.position).sub(wp).normalize());
    const v = wp.clone().project(cam), r = canvas.getBoundingClientRect();
    return { x: (v.x + 1) / 2 * r.width, y: (1 - v.y) / 2 * r.height, z: v.z, vis: v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05 && facing > -0.3, facing };
  };
  const down = (e) => {
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    lastTouch = performance.now(); vel = 0;
    if (pointers.size === 1) drag = { x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, moved: 0, mouse: e.pointerType === 'mouse', t: performance.now() };
    else if (pointers.size === 2) { const [a, b] = [...pointers.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), rad: want.rad }; if (drag) drag.moved = 99; }
    kick();
  };
  const move = (e) => {
    if (!pointers.has(e.pointerId)) return;
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY }); lastTouch = performance.now();
    if (pinch && pointers.size >= 2) { const [a, b] = [...pointers.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y); if (d > 10) want.rad = Math.max(RMIN, Math.min(RMAX, pinch.rad * pinch.d / d)); kick(); return; }
    if (!drag) return;
    const dx = e.clientX - drag.lx, dy = e.clientY - drag.ly; drag.lx = e.clientX; drag.ly = e.clientY;
    drag.moved = Math.max(drag.moved, Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y));
    const k = 0.0062 * Math.min(1.4, want.rad / homeRad + 0.35);
    want.th -= dx * k; vel = -dx * k / Math.max(0.008, (performance.now() - drag.t) / 1000); drag.t = performance.now();
    if (drag.mouse) want.ph = Math.max(-0.6, Math.min(1.35, want.ph + dy * k));
    kick();
  };
  const up = (e) => {
    if (!pointers.has(e.pointerId)) return;
    pointers.delete(e.pointerId);
    if (pointers.size < 2) pinch = null;
    if (drag && pointers.size === 0) {
      if (drag.moved < 8 && C.onPick && e.type === 'pointerup') {
        const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
        let best = null, bd = 1e9; for (const id of ids) { const p = proj(id); if (p.z >= 1) continue; const d = Math.hypot(p.x - x, p.y - y) * (p.facing < -0.3 ? 1.7 : 1); if (d < bd) { bd = d; best = id; } }
        if (best && bd < Math.max(80, r.width * 0.22)) C.onPick(best);
        vel = 0;
      } else if (performance.now() - drag.t > 90) vel = 0;
      drag = null;
    }
  };
  const wheel = (e) => {
    const was = want.rad; want.rad = Math.max(RMIN, Math.min(RMAX, want.rad * Math.exp(e.deltaY * 0.0012)));
    if (want.rad !== was) { e.preventDefault(); lastTouch = performance.now(); kick(); }   // at a zoom limit the page scrolls on
  };
  canvas.addEventListener('pointerdown', down); window.addEventListener('pointermove', move); window.addEventListener('pointerup', up); window.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', wheel, { passive: false });

  // ---- the frame loop ----
  let raf = 0, last = performance.now(), t0 = last, slow = 0, frames = 0, visible = document.visibilityState !== 'hidden', onScreen = true, need = true, ema = 16;
  const io = typeof IntersectionObserver === 'function' ? new IntersectionObserver((es) => { onScreen = es.some((x) => x.isIntersecting); kick(); }) : null; if (io) io.observe(canvas);
  const vis = () => { visible = document.visibilityState !== 'hidden'; if (visible) last = performance.now(); kick(); }; document.addEventListener('visibilitychange', vis);
  // day-olyperf: the loop rides OlyPerf's ONE shared loop (olympus/perf.js; never while hidden / off screen), plain rAF without it
  const nextFrame = (f) => (window.OlyPerf && window.OlyPerf.frame ? window.OlyPerf.frame(f, canvas) : requestAnimationFrame(f));
  function kick() { need = true; if (!raf && visible && onScreen) raf = nextFrame(frame); }
  const ringQ = new THREE.Quaternion(), zAxis = new THREE.Vector3(0, 0, 1), nrm = new THREE.Vector3();
  function frame(now) {
    raf = 0;
    if (!visible || !onScreen) return;
    const dt = Math.min(0.1, (now - last) / 1000), time = (now - t0) / 1000;
    if (q >= 3 && now - last < 30 && !need) { raf = nextFrame(frame); return; }
    if (frames > 20) ema += ((now - last) - ema) * 0.08;
    if (!pinned && frames > 40 && intro.t0 >= 0 && time - intro.t0 > intro.dur) {
      if (ema > 120 && q < 3) { setQ(3); ema = 33; slow = 0; }
      else if (ema > 40) { if (++slow > 40) { slow = 0; if (q < 3) setQ(q + 1); ema = 30; } } else slow = Math.max(0, slow - 1);
    }
    last = now; frames++;
    if (intro.t0 < 0) intro.t0 = time;
    const it = intro.dur ? Math.min(1, (time - intro.t0) / intro.dur) : 1;
    U.uIntro.value = C.reduce ? 1 : Math.min(1, Math.max(0, (time - intro.t0 - 0.15) / (intro.dur * 0.78)));
    compM.uniforms.uFade.value = C.reduce ? 1 : Math.min(1, (time - intro.t0) / 0.9);
    // camera: the intro glide, auto-rotate when idle, drag inertia, everything eased
    const idle = now - lastTouch > 3500 && !drag && !pinch;
    if (!C.reduce) {
      if (idle) want.th += dt * (sel ? 0.035 : 0.11) * (it < 1 ? 0 : 1);
      if (!drag && Math.abs(vel) > 0.001) { want.th += vel * dt; vel *= Math.exp(-dt * 3.2); }
    }
    const k = C.reduce ? 1 : 1 - Math.exp(-dt * (it < 1 ? 1.25 + 2.2 * it * it : 3.6));
    cur.th += (want.th - cur.th) * k; cur.ph += (want.ph - cur.ph) * k; cur.rad += (want.rad - cur.rad) * (it < 1 ? 1 - Math.exp(-dt * (0.9 + 2.4 * easeOutCubic(it))) : k); cur.t.lerp(want.t, k);
    const cp = Math.cos(cur.ph);
    cam.position.set(cur.t.x + cur.rad * cp * Math.sin(cur.th), cur.t.y + cur.rad * Math.sin(cur.ph), cur.t.z + cur.rad * cp * Math.cos(cur.th));
    cam.lookAt(cur.t); cam.updateMatrixWorld();
    focus += ((sel ? 1 : 0) - focus) * Math.min(1, dt * 3);
    // the region clocks: lightning runs faster in a busy / hot region (idle: a slow violet hum)
    U.uTime.value = time; U.uFocus.value = focus; U.uSel.value = sel ? ids.indexOf(sel) : -1; U.uLive.value += ((live ? 1 : 0) - U.uLive.value) * Math.min(1, dt * 2);
    ids.forEach((id, i) => { U.uPulse.value[i] = pulse[id]; U.uHot.value[i] = hot[id]; });
    U.uPulse.value[6] = 0.35;
    for (let i = 0; i < NR; i++) {
      const b = fire[i].w > 0 ? Math.max(0, 1 - (time - fire[i].w) / 2.4) : 0; U.uBoost.value[i] = b;
      if (!C.reduce) phase[i] += dt * (0.32 + (i < 6 ? (0.8 * U.uPulse.value[i] + 1.1 * U.uHot.value[i]) * U.uLive.value : 0.1) + 1.5 * b);
      U.uPhase.value[i] = phase[i];
    }
    if (sel) {
      const c = CENTERS[sel]; ring.position.set(c[0], c[1], c[2]); nrm.set(c[0], c[1] - 0.05, c[2] + 0.1).normalize(); ringQ.setFromUnitVectors(zAxis, nrm); ring.quaternion.copy(ringQ);
      ring.material.color.copy(cols[ids.indexOf(sel)]); ring.material.opacity = 0.9 * focus * (0.7 + 0.3 * Math.sin(time * 3)); ring.scale.setScalar(1 + 0.08 * Math.sin(time * 2));
    } else ring.material.opacity = Math.max(0, ring.material.opacity - dt);
    draw(time);
    if (C.onFrame) C.onFrame();
    need = false;
    const moving = Math.abs(want.th - cur.th) + Math.abs(want.ph - cur.ph) + Math.abs(want.rad - cur.rad) + cur.t.distanceTo(want.t) > 0.002;
    if (!C.reduce || moving || drag || pinch) raf = nextFrame(frame);
  }
  try { if (renderer.compileAsync) { cam.position.set(0, 0, cur.rad); cam.lookAt(cur.t); await Promise.race([renderer.compileAsync(scene, cam), new Promise((r) => setTimeout(r, 4000))]); } } catch (_) { /* compiled on the first frame */ }
  last = performance.now(); t0 = last;
  kick();
  document.documentElement.dataset.three = THREE.REVISION;
  return {
    THREE,
    fly(id) { aim(id); lastTouch = performance.now() - 2500; kick(); },
    fire(id, n) { const i = ids.indexOf(id); if (i < 0) return; const c = CENTERS[id]; fire[i].set(c[0], c[1], c[2], (performance.now() - t0) / 1000); pulse[id] = Math.min(1, pulse[id] + 0.12 * (n || 1)); kick(); },
    setPulse(map) { for (const [k, v] of Object.entries(map || {})) if (k in pulse && Number.isFinite(+v)) pulse[k] = Math.max(0, Math.min(1, +v)); kick(); },
    setHot(map) { for (const id of ids) { const v = map && Number.isFinite(+map[id]) ? +map[id] : 0; hot[id] = Math.max(0, Math.min(2, v)); } kick(); },
    setLive(on) { live = !!on; kick(); },
    view(v) { if (!v) return; if (Number.isFinite(v.th)) want.th = v.th; if (Number.isFinite(v.ph)) want.ph = v.ph; if (Number.isFinite(v.rad)) want.rad = Math.max(RMIN, Math.min(RMAX, v.rad)); lastTouch = performance.now(); kick(); },
    project(id) { cam.updateMatrixWorld(); return CENTERS[id] ? proj(id) : null; },
    stats() { const nDrawn = q >= 3 ? Math.min(NLOW, B.n) : B.n; return { three: THREE.REVISION, tier: tierOf(), quality: ['hq', 'hq-dpr', 'nobloom', 'low'][q], bloom: q < 2, soft, neurons: nDrawn, particles: nDrawn,
      synapses: PA.paths, tracts: tractList.length * 2, dust: ND, calls: sceneCalls, layers: 6, dpr: renderer.getPixelRatio(), dof: 0, ema: Math.round(ema * 10) / 10, frames, sel,
      intro: Math.round(U.uIntro.value * 100) / 100, live, zoom: Math.round(cur.rad * 100) / 100 }; },
    dispose() { if (typeof raf === 'function') raf(); else cancelAnimationFrame(raf); if (ro) ro.disconnect(); if (io) io.disconnect(); document.removeEventListener('visibilitychange', vis); canvas.removeEventListener('pointerdown', down); window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); window.removeEventListener('pointercancel', up); canvas.removeEventListener('wheel', wheel);
      for (const r of [rtScene, ...BL, ...BT]) r && r.dispose(); for (const o of [occ, dust, glows, pts, paths, ring]) { o.geometry.dispose(); o.material.dispose(); } renderer.dispose(); },
  };
}
