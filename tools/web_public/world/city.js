// OLYMPUS HQ city (day-olyworld 2026-12-07): the procedural night metropolis, three r160 (../jarvis/three.module.min.js, vendored).
// Everything is generated here, no image file: instanced skyscrapers in 6 silhouettes (setbacks, crowns, octagons, tapers, spires) lit by a
// canvas-made window atlas (mipmapped: far towers average out, no shimmer), the orange street grid + two boulevards drawn by the ground
// shader, car-light streams as instanced streaks moved on the GPU, height haze, a distant skyline ring, red roof blinkers, six landmarks.
// What follows real data (set by world.js from worlddata.js): uLit + uTraffic (lit windows, traffic) = the bots' activity; the landmarks'
// own glow (setPlace). Nothing here fetches or reads the page.
import * as THREE from '../jarvis/three.module.min.js';

export function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

// ------------------------------------------------------------------------------------------------------------------- layout
export const P = 110;                    // block pitch (m): 82 m of lots + a 28 m street corridor
const MARGIN = 14;                       // lot edge from the street centre line
export const GATE_Z = -1180;             // the Gateway ring stands at the end of the central avenue
// the landmarks: x, z (m) and the height of the tag's anchor
export const LANDMARKS = {
  titan: { x: -95, z: -300, top: 520 },
  prometheus: { x: 205, z: -610, top: 470 },
  aegis: { x: 215, z: 40, top: 175 },
  athena: { x: -235, z: -760, top: 165 },
  reactor: { x: 250, z: -265, top: 215 },
  gateway: { x: 0, z: GATE_Z, top: 330 },
};
// the two boulevards: from the Gateway out to the city's edge (a V that points at the portal)
const DIAG = [[0, GATE_Z + 60, -1900, 1700], [0, GATE_Z + 60, 1900, 1700]];
function distSeg(px, pz, ax, az, bx, bz) {
  const vx = bx - ax, vz = bz - az, wx = px - ax, wz = pz - az, L = vx * vx + vz * vz;
  const t = Math.max(0, Math.min(1, (wx * vx + wz * vz) / L)), dx = px - (ax + vx * t), dz = pz - (az + vz * t);
  return Math.sqrt(dx * dx + dz * dz);
}
function reserved(x, z, half) {
  if (Math.abs(x) < 46 + half && z > GATE_Z - 60) return true;                 // the central avenue
  for (const d of DIAG) if (distSeg(x, z, d[0], d[1], d[2], d[3]) < 26 + half) return true;
  for (const k in LANDMARKS) { const L = LANDMARKS[k], r = k === 'gateway' ? 190 : k === 'aegis' || k === 'athena' ? 120 : 92; if (Math.hypot(x - L.x, z - L.z) < r + half) return true; }
  if (z < GATE_Z - 40 && z > GATE_Z - 760 && Math.abs(x) < 520 - (GATE_Z - 40 - z) * 0.15) return true;   // the bay behind the portal: open water
  return false;
}

/** the building list: [{x, z, w, d, h, rot, arch, seed:[4], rank}] sorted by importance (downtown first): lite draws a prefix */
export function plan(opts) {
  const R = rng(opts && opts.seed || 20261207), out = [];
  const RX = 19, ZN = -24, ZS = 14;                                           // blocks across, from the far shore past the bay to the south edge
  for (let i = -RX; i <= RX; i++) for (let j = ZN; j <= ZS; j++) {
    const cx = i * P, cz = j * P, span = P - 2 * MARGIN;
    const r = Math.hypot(cx * 1.1, (cz + 320) * 0.9);                          // downtown is around Titan
    if (r > 2350) continue;
    // split the block into 1-4 lots
    // split the block into a grid of lots (1 x 1 up to 3 x 3): denser and more slender towers downtown
    const lots = [], core = Math.exp(-Math.pow(r / 1000, 2)), mid = Math.exp(-Math.pow(r / 1750, 2));
    const nx = 1 + Math.floor(R() * (core > 0.4 ? 3 : 2.4)), nz = 1 + Math.floor(R() * (core > 0.4 ? 3 : 2.4)), gap = 7;
    const lw = (span - gap * (nx - 1)) / nx, ld = (span - gap * (nz - 1)) / nz;
    for (let a = 0; a < nx; a++) for (let b = 0; b < nz; b++) lots.push([-span / 2 + lw / 2 + a * (lw + gap), -span / 2 + ld / 2 + b * (ld + gap), lw, ld]);
    for (const L of lots) {
      if (R() < 0.07) continue;                                                  // a plaza
      const fw = L[2] * (0.6 + R() * 0.32), fd = L[3] * (0.6 + R() * 0.32);
      const x = cx + L[0] + (L[2] - fw) * (R() - 0.5), z = cz + L[1] + (L[3] - fd) * (R() - 0.5);
      if (reserved(x, z, Math.max(fw, fd) * 0.5)) continue;
      let h = 18 + R() * 34 + mid * (30 + Math.pow(R(), 1.2) * 150) + core * (70 + Math.pow(R(), 1.35) * 330);
      if (R() < 0.05 * mid) h *= 1.6;                                            // a few very tall ones outside downtown
      h = Math.max(h, Math.min(fw, fd) * 0.9);                                    // no pancakes
      const tall = h > 170, arch = tall ? [1, 2, 3, 5, 4, 1, 2][Math.floor(R() * 7)] : h > 80 ? [0, 1, 2, 3, 0, 4, 1][Math.floor(R() * 7)] : [0, 0, 1, 3, 2][Math.floor(R() * 5)];
      out.push({ x, z, w: fw, d: fd, h, rot: R() < 0.1 ? (R() - 0.5) * 0.5 : 0, arch, seed: [R(), R(), R(), R()], rank: r / 2050 + (1 - Math.min(1, h / 300)) * 0.25 });
    }
  }
  out.sort((a, b) => a.rank - b.rank);
  return out;
}

// ------------------------------------------------------------------------------------------------------------------- geometry
function merge(list) {
  const pos = [], nor = [];
  for (const g0 of list) {
    const g = g0.index ? g0.toNonIndexed() : g0;
    pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  return g;
}
function box(w, h, d, y0, x, z) { const g = new THREE.BoxGeometry(w, h, d); g.translate(x || 0, (y0 || 0) + h / 2, z || 0); return g; }
function prism(rt, rb, h, seg, y0, rot) {
  const g = new THREE.CylinderGeometry(rt, rb, h, seg, 1, false, rot || 0).toNonIndexed(); g.translate(0, (y0 || 0) + h / 2, 0); g.computeVertexNormals(); return g;
}
/** the six unit silhouettes (footprint 1 x 1, height 1, base at y 0) */
export function archetypes() {
  return [
    merge([box(1, 1, 1)]),                                                                   // 0 slab
    merge([box(1, 0.62, 1), box(0.8, 0.24, 0.8, 0.62), box(0.58, 0.14, 0.58, 0.86)]),        // 1 setback
    merge([box(1, 0.93, 1), box(0.86, 0.035, 0.86, 0.93), box(0.08, 0.07, 1, 0.93, -0.46, 0), box(0.08, 0.07, 1, 0.93, 0.46, 0), box(0.7, 0.07, 0.08, 0.93, 0, 0.46), box(0.7, 0.07, 0.08, 0.93, 0, -0.46)]), // 2 crown
    merge([prism(0.5, 0.5, 0.88, 8, 0, Math.PI / 8), prism(0.38, 0.42, 0.12, 8, 0.88, Math.PI / 8)]), // 3 octagon
    merge([prism(0.33, 0.5 * Math.SQRT2 * 0.98, 1, 4, 0, Math.PI / 4)]),                     // 4 taper
    merge([box(1, 0.7, 1), box(0.66, 0.2, 0.66, 0.7), prism(0.004, 0.05, 0.1, 4, 0.9, Math.PI / 4)]), // 5 spire
  ];
}

// ------------------------------------------------------------------------------------------------------------------- textures
/** the window atlas: 32 columns x 64 floors; lit windows cool white / ice blue / a few warm gold, whole office floors on, dark bays */
export function windowAtlas(seed) {
  const R = rng(seed || 7), W = 512, H = 512, cw = W / 32, ch = H / 64;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d');
  g.fillStyle = '#04070d'; g.fillRect(0, 0, W, H);
  const pal = [[205, 226, 255], [214, 232, 255], [150, 196, 255], [118, 170, 255], [255, 214, 150], [255, 196, 120], [190, 170, 255]];
  for (let row = 0; row < 64; row++) {
    const floorOn = R(), floorTone = R(), office = floorOn > 0.8, dark = floorOn < 0.22;   // an office floor (most on, one tone) / a dark floor
    let bayOn = R() > 0.55, bayLeft = 2 + Math.floor(R() * 6);
    for (let col = 0; col < 32; col++) {
      if (--bayLeft <= 0) { bayOn = R() > 0.55; bayLeft = 2 + Math.floor(R() * 8); }
      const x = col * cw, y = row * ch;
      const lit = dark ? R() < 0.03 : office ? R() < 0.8 : bayOn ? R() < 0.42 : R() < 0.05;
      const pick = office ? (floorTone < 0.6 ? 0 : floorTone < 0.84 ? 2 : 4) : Math.floor(Math.pow(R(), 1.6) * pal.length);
      const col3 = pal[Math.min(pal.length - 1, pick + (R() < 0.25 ? 1 : 0))];
      const b = lit ? 0.3 + Math.pow(R(), 0.7) * 0.7 : 0;
      // the glass of a dark window: a faint cold reflection, darker low in the pane
      g.fillStyle = 'rgb(' + (7 + R() * 6 | 0) + ',' + (12 + R() * 8 | 0) + ',' + (24 + R() * 12 | 0) + ')';
      g.fillRect(x + 2, y + 1, cw - 3, ch - 2);
      if (lit) {
        const gr = g.createLinearGradient(0, y + 1, 0, y + ch - 1);
        const cc = (k) => 'rgb(' + (col3[0] * b * k | 0) + ',' + (col3[1] * b * k | 0) + ',' + (col3[2] * b * k | 0) + ')';
        gr.addColorStop(0, cc(1)); gr.addColorStop(0.7, cc(0.85)); gr.addColorStop(1, cc(0.55));
        g.fillStyle = gr; g.fillRect(x + 2, y + 1, cw - 3, ch - 2);
        if (R() < 0.3) { g.fillStyle = 'rgba(0,0,0,0.6)'; g.fillRect(x + 2 + R() * (cw - 6), y + 1, 2 + R() * 4, ch - 2); }   // a blind / a desk
      }
      g.fillStyle = 'rgba(0,0,0,0.55)'; g.fillRect(x + (cw >> 1), y + 1, 1, ch - 2);                                     // the mullion
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4;
  return t;
}
export function glowTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.18, 'rgba(255,255,255,0.55)'); gr.addColorStop(0.45, 'rgba(255,255,255,0.12)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
/** the far skyline ring: layered silhouettes with lit windows, faded into the haze by the shader */
function skylineTexture(seed) {
  const R = rng(seed || 11), W = 2048, H = 256, c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d'); g.clearRect(0, 0, W, H);
  for (let layer = 0; layer < 3; layer++) {
    let x = 0;
    while (x < W) {
      const w = 8 + R() * 30, h = (0.18 + R() * (layer === 0 ? 0.75 : 0.5)) * H * (layer === 0 ? 1 : 0.8 - layer * 0.15);
      const shade = 10 + layer * 7;
      g.fillStyle = 'rgb(' + shade + ',' + (shade + 6) + ',' + (shade + 18) + ')';
      g.fillRect(x, H - h, w, h);
      if (R() < 0.15) g.fillRect(x + w / 2 - 1, H - h - 14 - R() * 20, 2, 30);
      for (let yy = H - h + 4; yy < H - 4; yy += 4) for (let xx = x + 2; xx < x + w - 2; xx += 3) {
        if (R() < 0.22) { const k = R(); g.fillStyle = k < 0.6 ? 'rgba(190,215,255,' + (0.35 + R() * 0.5) + ')' : k < 0.85 ? 'rgba(120,170,255,0.6)' : 'rgba(255,200,130,0.65)'; g.fillRect(xx, yy, 1.4, 1.6); }
      }
      x += w + (R() < 0.3 ? R() * 10 : 0);
    }
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

// ------------------------------------------------------------------------------------------------------------------- shaders
const FOG = /* glsl */`
uniform vec3 uFogLow; uniform vec3 uFogHigh; uniform float uFogD; uniform float uFogH;
float fogHF(vec3 wp) { return exp(-max(wp.y, 0.0) / uFogH); }
float fogAmt(vec3 wp) { float dist = length(wp - cameraPosition); float dens = uFogD / (1.0 + max(cameraPosition.y - 700.0, 0.0) / 1400.0); float f = 1.0 - exp(-pow(max(dist - 450.0, 0.0) * dens, 1.25)); return clamp(f * (0.45 + 0.55 * fogHF(wp)), 0.0, 1.0); }
vec3 applyFog(vec3 col, vec3 wp) { return mix(col, mix(uFogHigh, uFogLow, fogHF(wp)), fogAmt(wp)); }`;
const HASH = /* glsl */`
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }`;

function fogUniforms() {
  return { uFogLow: { value: new THREE.Color(0x24324f) }, uFogHigh: { value: new THREE.Color(0x080c18) }, uFogD: { value: 1 / 2100 }, uFogH: { value: 190 } };
}

/** the tower material (instanced): dark glass + the window atlas in facade metres + the street glow on the lower floors + haze */
function towerMaterial(shared, win) {
  return new THREE.ShaderMaterial({
    uniforms: Object.assign({ uWin: { value: win }, uLit: shared.uLit, uTime: shared.uTime, uFlick: shared.uFlick }, shared.fog),
    vertexShader: /* glsl */`
      attribute vec4 aSeed; attribute vec3 aTint;
      varying vec3 vP; varying vec3 vN; varying vec3 vW; varying vec3 vWN; varying vec4 vSeed; varying vec3 vTint; varying float vH;
      void main() {
        mat4 im = mat4(1.0);
        #ifdef USE_INSTANCING
          im = instanceMatrix;
        #endif
        vec3 sc = vec3(length(im[0].xyz), length(im[1].xyz), length(im[2].xyz));
        vP = position * sc; vN = normal; vSeed = aSeed; vTint = aTint; vH = sc.y;
        vec4 w = modelMatrix * im * vec4(position, 1.0);
        vW = w.xyz; vWN = normalize(mat3(modelMatrix) * mat3(im) * (normal / sc));
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      uniform sampler2D uWin; uniform float uLit; uniform float uTime; uniform float uFlick;
      varying vec3 vP; varying vec3 vN; varying vec3 vW; varying vec3 vWN; varying vec4 vSeed; varying vec3 vTint; varying float vH;
      ${FOG}
      ${HASH}
      void main() {
        vec3 N = normalize(vWN), V = normalize(cameraPosition - vW);
        float fres = pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 3.0);
        vec3 R = reflect(-V, N);
        // the sky / street glow a dark glass facade reflects
        vec3 env = mix(vec3(0.12, 0.07, 0.05), vec3(0.05, 0.08, 0.17), smoothstep(-0.35, 0.0, R.y));
        env = mix(env, vec3(0.012, 0.016, 0.035), smoothstep(0.05, 0.6, R.y));
        vec3 col;
        if (vN.y > 0.7) {                                                     // a roof: dark, a few service lights
          vec2 q = floor(vP.xz / 6.0 + vSeed.xy * 40.0);
          float l = step(0.985, hash12(q));
          col = vec3(0.008, 0.011, 0.018) + vec3(0.9, 0.7, 0.45) * l * 0.5;
        } else {
          vec2 t2 = normalize(vec2(-vN.z, vN.x) + 1e-5);
          vec2 fac = vec2(dot(vP.xz, t2) + vSeed.w * 7.0, vP.y);
          vec2 cell = fac / vec2(2.2, 3.85);
          vec3 wc = texture2D(uWin, cell / vec2(32.0, 64.0) + vSeed.xy).rgb;
          // how many windows are on: the bots' activity (uLit) x this tower's own level; far away it settles to its average (no sparkle)
          float fw = max(fwidth(cell.x), fwidth(cell.y));
          float far = smoothstep(0.25, 0.8, fw);
          vec2 id = vec2(floor(cell.x / 4.0), floor(cell.y)) + vSeed.xy * 997.0;
          float h = hash12(id);
          float want = clamp(uLit * mix(0.55, 1.25, vSeed.z), 0.0, 1.0);
          float on = mix(step(h, want), want, far);
          float fl = step(hash12(id + 7.3), uFlick) * (1.0 - far);           // a few windows switching (more when the bots trade)
          on *= 1.0 - fl * step(0.55, fract(uTime * 0.37 + h * 13.0));
          vec3 glass = vec3(0.008, 0.013, 0.026) * (0.7 + 0.6 * vSeed.z);
          col = glass + env * (0.05 + 0.6 * fres) * 0.22;
          // a tower's own rhythm: some are mostly dark, the lit ones fade a little toward the top
          float tower = mix(0.45, 1.35, vSeed.z) * mix(1.0, 0.75, smoothstep(0.0, 1.0, vW.y / max(vH, 1.0)));
          col += wc * on * 1.25 * vTint * tower;
          col += vec3(1.0, 0.46, 0.14) * 0.12 * exp(-vW.y / 18.0);            // the street light on the lower floors
          // the crown: an uplit band at the top of the taller towers (blue / white / gold)
          float crown = pow(smoothstep(vH * 0.9, vH, vP.y), 4.0) * step(120.0, vH) * step(0.6, vSeed.y);
          vec3 cc = vSeed.x < 0.45 ? vec3(0.35, 0.6, 1.0) : vSeed.x < 0.8 ? vec3(0.85, 0.9, 1.0) : vec3(0.35, 0.74, 1.00);
          col += cc * crown * 0.28;
          // the frame edges catch a little light (setback ledges read)
          col += vec3(0.25, 0.32, 0.5) * 0.03 * smoothstep(0.92, 1.0, fract(vP.y / 3.85));
        }
        col = applyFog(col, vW);
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    extensions: { derivatives: true },
  });
}

/** the ground: blocks, the street grid (orange sodium avenues, dimmer minor streets, lamp pools), the central avenue + the V boulevards, the bay */
function groundMaterial(shared) {
  const d = DIAG.map((v) => new THREE.Vector4(v[0], v[1], v[2], v[3]));
  return new THREE.ShaderMaterial({
    uniforms: Object.assign({ uP: { value: P }, uD0: { value: d[0] }, uD1: { value: d[1] }, uGateZ: { value: GATE_Z }, uTime: shared.uTime }, shared.fog),
    vertexShader: /* glsl */`varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */`
      uniform float uP; uniform vec4 uD0; uniform vec4 uD1; uniform float uGateZ; uniform float uTime;
      varying vec3 vW;
      ${FOG}
      ${HASH}
      float segD(vec2 p, vec2 a, vec2 b) { vec2 v = b - a, w = p - a; float t = clamp(dot(w, v) / dot(v, v), 0.0, 1.0); return length(w - v * t); }
      float lineGlow(float d, float w, float aa) { return 1.0 - smoothstep(w - aa, w + aa, d); }
      void main() {
        vec2 p = vW.xz;
        float aa = max(fwidth(p.x), fwidth(p.y));
        vec3 col = vec3(0.006, 0.008, 0.012);
        float water = step(p.y, uGateZ - 40.0) * step(uGateZ - 760.0, p.y) * step(abs(p.x), 520.0 - (uGateZ - 40.0 - p.y) * 0.15);
        // the grid: distance to the nearest street centre line on x and on z
        vec2 f = abs(fract(p / uP) - 0.5) * uP;
        vec2 k = floor(p / uP);
        float majX = step(0.5, 1.0 - abs(mod(k.x, 4.0) - 1.0)), majZ = step(0.5, 1.0 - abs(mod(k.y, 3.0) - 1.0));
        float wX = mix(6.0, 9.5, majX), wZ = mix(6.0, 9.5, majZ);
        float roadX = lineGlow(f.x, wX, aa), roadZ = lineGlow(f.y, wZ, aa);
        vec3 sodium = vec3(1.0, 0.42, 0.10), amber = vec3(1.0, 0.58, 0.24);
        float glowX = exp(-f.x * f.x / (wX * wX * 0.9)), glowZ = exp(-f.y * f.y / (wZ * wZ * 0.9));
        float bx = mix(0.16, 1.25, majX), bz = mix(0.16, 1.25, majZ);
        col += max(roadX, roadZ) * vec3(0.022, 0.02, 0.018);
        col += sodium * (glowX * bx + glowZ * bz) * 0.36;
        // the lamp pools along the avenues (every 32 m)
        vec2 lp = abs(fract(p / 32.0) - 0.5) * 32.0;
        float lampX = exp(-(pow(f.x - wX * 0.8, 2.0) + lp.y * lp.y) / 4.0) + exp(-(pow(f.x - wX * 0.8, 2.0) + lp.y * lp.y) / 50.0) * 0.2;
        float lampZ = exp(-(pow(f.y - wZ * 0.8, 2.0) + lp.x * lp.x) / 4.0) + exp(-(pow(f.y - wZ * 0.8, 2.0) + lp.x * lp.x) / 50.0) * 0.2;
        col += amber * (lampX * majX + lampZ * majZ) * 0.8;
        // headlight wash on the busy avenues (a faint warm haze over the asphalt)
        col += sodium * (glowX * majX + glowZ * majZ) * 0.12;
        // the central avenue (x = 0) to the Gateway: a wide bright road with a gold median
        float ca = abs(p.x), onAve = step(uGateZ - 40.0, p.y);
        col += onAve * (sodium * exp(-pow(max(ca - 12.0, 0.0), 2.0) / 90.0) * 0.5 + vec3(0.35, 0.74, 1.00) * lineGlow(ca, 0.8, aa) * 0.5);
        col += onAve * amber * exp(-(pow(ca - 18.0, 2.0) + pow(abs(fract(p.y / 26.0) - 0.5) * 26.0, 2.0)) / 3.0) * 0.9;
        // the two boulevards (the V)
        float d0 = segD(p, uD0.xy, uD0.zw), d1 = segD(p, uD1.xy, uD1.zw), dd = min(d0, d1);
        col += sodium * (exp(-dd * dd / 120.0) * 1.15 + lineGlow(dd, 11.0, aa) * 0.05);
        // the bay: black water with the portal's light on it
        if (water > 0.5) {
          float r = abs(p.x) / 420.0;
          col = vec3(0.004, 0.007, 0.014) + vec3(0.55, 0.42, 0.25) * exp(-p.x * p.x / 900.0) * (0.25 + 0.15 * sin(p.y * 0.35 + uTime * 0.8)) * smoothstep(uGateZ - 900.0, uGateZ - 60.0, p.y);
          col += vec3(0.2, 0.3, 0.6) * 0.04 * (1.0 - r);
        }
        float cityR = length(vec2(p.x * 1.1, (p.y + 320.0) * 0.9));
        float outer = smoothstep(2150.0, 2550.0, cityR);
        col *= mix(1.0, 0.12, outer);
        // past the towers the city goes on as a carpet of lights (what a plane sees), averaged when the dots get smaller than a pixel
        vec2 cid = floor(p / 8.0); float hh = hash12(cid); vec2 fp = fract(p / 8.0) - 0.5;
        float dotm = smoothstep(0.3, 0.0, length(fp)) * step(0.8, hh);
        float sub = clamp(aa / 4.0, 0.0, 1.0);
        float hood = 0.35 + 1.3 * hash12(floor(p / 380.0)) * hash12(floor(p / 170.0) + 3.1);
        float carpet = mix(dotm, 0.05, sub) * hood;
        vec3 dc = mix(vec3(1.0, 0.72, 0.42), vec3(0.72, 0.84, 1.0), step(0.92, hh));
        col += outer * carpet * dc * 1.6;
        col = applyFog(col, vW);
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    extensions: { derivatives: true },
  });
}

/** the sky dome: near-black zenith, a cold haze band with the city's light dome on the horizon */
function skyMaterial(shared) {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    uniforms: { uLow: shared.fog.uFogLow },
    vertexShader: /* glsl */`varying vec3 vD; void main() { vD = normalize(position); vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: /* glsl */`
      uniform vec3 uLow; varying vec3 vD;
      float h(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      void main() {
        float y = vD.y;
        vec3 col = mix(uLow * 1.15, vec3(0.035, 0.03, 0.07), smoothstep(0.0, 0.18, y));
        col = mix(col, vec3(0.004, 0.005, 0.012), smoothstep(0.12, 0.6, y));
        col += vec3(0.25, 0.14, 0.08) * 0.10 * exp(-abs(y) * 22.0);
        float st = step(0.9985, h(floor(vD * 420.0))) * smoothstep(0.15, 0.5, y);
        col += vec3(0.7, 0.8, 1.0) * st * 0.6;
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

/** car-light streams: instanced ground streaks moved on the GPU; uTraffic = speed, uDensity = how many are on (both = bot activity) */
function trafficMesh(shared, count, seed) {
  const R = rng(seed || 3), lanes = [];
  const span = 2000;
  for (let k = -18; k <= 18; k++) {
    const s = (k + 0.5) * P, majX = ((k % 4) + 4) % 4 === 1, majZ = ((k % 3) + 3) % 3 === 1;
    lanes.push({ a: [s, GATE_Z + 20], b: [s, span], w: majX ? 3 : 0.6, half: majX ? 5 : 3 });
    if (s > GATE_Z) lanes.push({ a: [-span, s], b: [span, s], w: majZ ? 3 : 0.6, half: majZ ? 5 : 3 });
  }
  lanes.push({ a: [0, GATE_Z + 40], b: [0, 1900], w: 9, half: 9 });
  for (const d of DIAG) lanes.push({ a: [d[0], d[1]], b: [d[2], d[3]], w: 7, half: 7 });
  const tot = lanes.reduce((s, l) => s + l.w, 0);
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, 0, 0, 0.5, 0, 0, 0.5, 0, 1, -0.5, 0, 1], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  const A = new Float32Array(count * 4), O = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    let r = R() * tot, L = lanes[0];
    for (const l of lanes) { r -= l.w; if (r <= 0) { L = l; break; } }
    const dir = R() < 0.5 ? 1 : -1;
    A[i * 4] = L.a[0]; A[i * 4 + 1] = L.a[1]; A[i * 4 + 2] = L.b[0]; A[i * 4 + 3] = L.b[1];
    O[i * 4] = dir * (1.5 + R() * (L.half - 1.5)); O[i * 4 + 1] = (9 + R() * 9) * dir; O[i * 4 + 2] = R(); O[i * 4 + 3] = i / count;
  }
  g.setAttribute('aAB', new THREE.InstancedBufferAttribute(A, 4));
  g.setAttribute('aO', new THREE.InstancedBufferAttribute(O, 4));
  g.instanceCount = count;
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: Object.assign({ uTime: shared.uTime, uTraffic: shared.uTraffic, uDensity: shared.uDensity }, shared.fog),
    vertexShader: /* glsl */`
      attribute vec4 aAB; attribute vec4 aO; uniform float uTime; uniform float uTraffic; uniform float uDensity;
      varying vec2 vUv; varying float vRed; varying vec3 vW;
      void main() {
        vec2 a = aAB.xy, b = aAB.zw, d = b - a; float L = length(d); vec2 dir = d / L, perp = vec2(-dir.y, dir.x);
        float sp = aO.y;
        float s = fract(aO.z + uTime * sp * uTraffic / L);
        if (sp < 0.0) s = 1.0 - fract(-aO.z + uTime * -sp * uTraffic / L) ;
        vec2 c = a + d * s + perp * aO.x;
        vec2 fwd = dir * sign(sp);
        float len = 9.0 + abs(sp) * 0.9 * uTraffic, wid = 3.2;
        float on = step(aO.w, uDensity);
        vec2 q = c + perp * position.x * wid * on - fwd * position.z * len * on;
        vRed = step(sp, 0.0); vUv = vec2(position.x + 0.5, position.z);
        vec4 w = modelMatrix * vec4(q.x, 0.6, q.y, 1.0); vW = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      varying vec2 vUv; varying float vRed; varying vec3 vW;
      ${FOG}
      void main() {
        float across = 1.0 - abs(vUv.x - 0.5) * 2.0;
        float a = pow(across, 1.5) * pow(1.0 - vUv.y, 1.6);
        vec3 c = mix(vec3(1.0, 0.92, 0.78) * 2.6, vec3(1.0, 0.12, 0.05) * 2.2, vRed);
        gl_FragColor = vec4(c * a * (1.0 - fogAmt(vW)) * 0.9, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new THREE.Mesh(g, m);
  mesh.frustumCulled = false;
  return mesh;
}

/** the far skyline ring: a city that goes on past the haze */
function skylineRing(shared) {
  const t = skylineTexture(); t.repeat.set(5, 1);
  const g = new THREE.CylinderGeometry(3300, 3300, 300, 64, 1, true); g.translate(0, 130, -300);
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, transparent: true, depthWrite: false,
    uniforms: Object.assign({ uT: { value: t } }, shared.fog),
    vertexShader: /* glsl */`varying vec2 vUv; varying vec3 vW; void main() { vUv = uv * vec2(5.0, 1.0); vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */`
      uniform sampler2D uT; varying vec2 vUv; varying vec3 vW;
      uniform vec3 uFogLow; uniform vec3 uFogHigh;
      void main() {
        vec4 s = texture2D(uT, vec2(vUv.x, vUv.y * 0.95 + 0.02));
        float lum = max(max(s.r, s.g), s.b);
        float hf = smoothstep(0.0, 1.0, vUv.y);
        vec3 haze = mix(uFogLow * 1.05, uFogHigh, hf);
        float lit = smoothstep(0.25, 0.6, lum) * step(0.5, s.a);
        vec3 col = mix(haze * 0.82, haze + s.rgb * 0.5, lit);
        gl_FragColor = vec4(col, s.a * 0.85 * (1.0 - smoothstep(1500.0, 2300.0, cameraPosition.y)));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new THREE.Mesh(g, m); mesh.renderOrder = -1; return mesh;
}

// ------------------------------------------------------------------------------------------------------------------- landmarks
function emissive(color, k, opts) {
  return new THREE.ShaderMaterial(Object.assign({
    uniforms: { uC: { value: new THREE.Color(color) }, uK: { value: k } },
    vertexShader: /* glsl */`varying vec3 vN; varying vec3 vV; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vN = normalize(mat3(modelMatrix) * normal); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */`uniform vec3 uC; uniform float uK; varying vec3 vN; varying vec3 vV;
      void main() { float f = 0.65 + 0.35 * pow(1.0 - abs(dot(normalize(vN), vV)), 2.0); gl_FragColor = vec4(uC * uK * f, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }, opts || {}));
}
/** dark brushed metal with a cold rim + gold bands (the vault, the reactor hall, the ring's frame) */
function metal(shared, band, bandK) {
  return new THREE.ShaderMaterial({
    uniforms: Object.assign({ uBand: { value: new THREE.Color(band || 0x5abdff) }, uBandK: { value: bandK == null ? 1.2 : bandK } }, shared.fog),
    vertexShader: /* glsl */`varying vec3 vW; varying vec3 vN; varying vec3 vL; void main() { vL = position; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */`
      uniform vec3 uBand; uniform float uBandK; varying vec3 vW; varying vec3 vN; varying vec3 vL;
      ${FOG}
      void main() {
        vec3 N = normalize(vN), V = normalize(cameraPosition - vW);
        float fres = pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 3.0);
        vec3 col = vec3(0.028, 0.032, 0.042) + vec3(0.25, 0.32, 0.5) * fres * 0.35;
        col += vec3(1.0, 0.48, 0.15) * 0.2 * exp(-vW.y / 20.0);
        float b = 1.0 - smoothstep(0.0, 0.5, abs(fract(vL.y / 14.0) - 0.5) * 14.0 - 6.2);
        col += uBand * b * uBandK * (0.6 + 0.4 * fres);
        col = applyFog(col, vW);
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}
function sprite(tex, color, size, k) {
  const m = new THREE.SpriteMaterial({ map: tex, color: new THREE.Color(color).multiplyScalar(k || 1), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false });
  const s = new THREE.Sprite(m); s.scale.set(size, size, 1); return s;
}

function buildLandmarks(ctx) {
  const { shared, glow, towerMat, scene } = ctx, L = {}, hit = new THREE.Group();
  const add = (id, obj) => { obj.userData.place = id; scene.add(obj); return obj; };
  const hitBox = (id, x, y, z, w, h, d) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ visible: false })); m.position.set(x, y, z); m.userData.place = id; hit.add(m); };
  const one = (geo, id, x, z, sx, sy, sz, seed, tint) => {          // a landmark body in the tower shader (InstancedMesh of 1)
    geo = geo.clone();
    const m = new THREE.InstancedMesh(geo, towerMat, 1);
    m.setMatrixAt(0, new THREE.Matrix4().compose(new THREE.Vector3(x, 0, z), new THREE.Quaternion(), new THREE.Vector3(sx, sy, sz)));
    geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(new Float32Array(seed), 4));
    geo.setAttribute('aTint', new THREE.InstancedBufferAttribute(new Float32Array(tint), 3));
    m.frustumCulled = false; return add(id, m);
  };

  // TITAN: the trading tower. A tapered 12-sided glass tower, gold crown rings, a beacon
  { const p = LANDMARKS.titan, g = new THREE.Group();
    one(merge([prism(0.36, 0.5, 0.9, 12, 0, 0), prism(0.3, 0.34, 0.1, 12, 0.9, 0)]), 'titan', p.x, p.z, 92, 470, 92, [0.31, 0.62, 0.95, 0.2], [1.15, 1.2, 1.35]);
    const fin = []; for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2; fin.push(Math.cos(a) * 46.5, 2, Math.sin(a) * 46.5, Math.cos(a) * 33.4, 423, Math.sin(a) * 33.4); }
    const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.Float32BufferAttribute(fin, 3));
    const fins = new THREE.LineSegments(fg, new THREE.LineBasicMaterial({ color: new THREE.Color(0x8fc3ff).multiplyScalar(1.6), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
    fins.position.set(p.x, 0, p.z); g.add(fins);
    const crown = [];
    for (let i = 0; i < 3; i++) { const r = new THREE.Mesh(new THREE.TorusGeometry(19 - i * 2.6, 1.1, 6, 48), emissive(0x69c3ff, 2.4)); r.rotation.x = Math.PI / 2; r.position.set(p.x, 400 + i * 22, p.z); g.add(r); crown.push(r); }
    const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 2.2, 70, 6), emissive(0xb0dfff, 1.8)); sp.position.set(p.x, 505, p.z); g.add(sp);
    const bc = sprite(glow, 0x7acaff, 90, 1.4); bc.position.set(p.x, 545, p.z); g.add(bc);
    const halo = sprite(glow, 0x6fa8ff, 420, 0.35); halo.position.set(p.x, 300, p.z); g.add(halo);
    add('titan', g); hitBox('titan', p.x, 260, p.z, 110, 540, 110);
    L.titan = { group: g, crown, beacon: bc, halo }; }

  // PROMETHEUS: the spire with the brain hologram on top (nodes light with the bots' thoughts)
  { const p = LANDMARKS.prometheus, g = new THREE.Group();
    one(merge([prism(0.2, 0.5, 1, 4, 0, Math.PI / 4)]), 'prometheus', p.x, p.z, 58, 360, 58, [0.77, 0.12, 0.7, 0.6], [0.75, 0.95, 1.4]);
    const nodes = 520, pos = new Float32Array(nodes * 3), ph = new Float32Array(nodes);
    const R = rng(91);
    for (let i = 0; i < nodes; i++) {
      const y = 1 - (i / (nodes - 1)) * 2, r = Math.sqrt(1 - y * y), th = i * 2.39996;
      const bump = 1 + 0.12 * Math.sin(th * 3.0) * Math.cos(y * 5.0);
      pos[i * 3] = Math.cos(th) * r * 40 * bump * 1.1; pos[i * 3 + 1] = y * 30 * bump; pos[i * 3 + 2] = Math.sin(th) * r * 34 * bump;
      ph[i] = R();
    }
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); pg.setAttribute('aPh', new THREE.BufferAttribute(ph, 1));
    const pm = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uTime: shared.uTime, uHeat: { value: 0 }, uPx: shared.uPx },
      vertexShader: /* glsl */`attribute float aPh; uniform float uTime; uniform float uHeat; uniform float uPx; varying float vA;
        void main() { vec4 mv = modelViewMatrix * vec4(position, 1.0);
          float lit = step(aPh, uHeat) * (0.55 + 0.45 * sin(uTime * 2.2 + aPh * 40.0));
          vA = 0.28 + lit * 1.6; gl_PointSize = (2.2 + lit * 3.0) * uPx * 300.0 / -mv.z; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: /* glsl */`varying float vA; void main() { float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d);
        gl_FragColor = vec4(vec3(0.35, 0.7, 1.0) * a * vA * 1.6, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    });
    const brain = new THREE.Points(pg, pm); brain.position.set(p.x, 405, p.z); g.add(brain);
    const wire = new THREE.LineSegments(new THREE.WireframeGeometry(new THREE.IcosahedronGeometry(1, 2)), new THREE.LineBasicMaterial({ color: new THREE.Color(0x3d8bff).multiplyScalar(0.55), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
    wire.scale.set(44, 33, 38); wire.position.copy(brain.position); g.add(wire);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(52, 1.2, 6, 64), emissive(0x56b4ff, 2.2)); ring.rotation.x = Math.PI / 2; ring.position.set(p.x, 362, p.z); g.add(ring);
    const ring2 = new THREE.Mesh(new THREE.TorusGeometry(64, 0.6, 6, 64), emissive(0x8a7dff, 1.6)); ring2.rotation.x = Math.PI / 2; ring2.position.set(p.x, 360, p.z); g.add(ring2);
    const gl1 = sprite(glow, 0x4a9dff, 260, 0.55); gl1.position.copy(brain.position); g.add(gl1);
    add('prometheus', g); hitBox('prometheus', p.x, 230, p.z, 120, 460, 120);
    L.prometheus = { group: g, brain, wire, ring, ring2, glow: gl1, mat: pm }; }

  // AEGIS: the vault. A 16-sided fortress with gold bands and a giant round door facing the avenue
  { const p = LANDMARKS.aegis, g = new THREE.Group();
    const body = new THREE.Mesh(prism(70, 76, 128, 16, 0, 0), metal(shared, 0x4db8ff, 1.1)); body.position.set(p.x, 0, p.z); g.add(body);
    const cap = new THREE.Mesh(prism(52, 70, 18, 16, 128, 0), metal(shared, 0x4db8ff, 0.0)); cap.position.set(p.x, 0, p.z); g.add(cap);
    const crownR = new THREE.Mesh(new THREE.TorusGeometry(70.5, 1.3, 6, 64), emissive(0x5ebfff, 2.2)); crownR.rotation.x = Math.PI / 2; crownR.position.set(p.x, 128, p.z); g.add(crownR);
    const crownR2 = new THREE.Mesh(new THREE.TorusGeometry(52.5, 0.9, 6, 64), emissive(0x90d3ff, 1.8)); crownR2.rotation.x = Math.PI / 2; crownR2.position.set(p.x, 146, p.z); g.add(crownR2);
    const hatch = new THREE.Mesh(new THREE.CircleGeometry(26, 48), emissive(0x7acaff, 0.9)); hatch.rotation.x = -Math.PI / 2; hatch.position.set(p.x, 146.5, p.z); g.add(hatch);
    const hs = []; for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; hs.push(p.x + Math.cos(a) * 26, 147, p.z + Math.sin(a) * 26, p.x + Math.cos(a) * 52, 147, p.z + Math.sin(a) * 52); }
    const hg = new THREE.BufferGeometry(); hg.setAttribute('position', new THREE.Float32BufferAttribute(hs, 3));
    g.add(new THREE.LineSegments(hg, new THREE.LineBasicMaterial({ color: new THREE.Color(0x5ebfff).multiplyScalar(1.4), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })));
    const door = new THREE.Group(); door.position.set(p.x - 20, 66, p.z + 66); door.rotation.y = -0.28;
    const rim = new THREE.Mesh(new THREE.TorusGeometry(40, 3.6, 10, 64), emissive(0x5ebfff, 1.9)); door.add(rim);
    const rim2 = new THREE.Mesh(new THREE.TorusGeometry(30, 1.4, 8, 64), emissive(0x8fd2ff, 1.4)); door.add(rim2);
    const wheel = new THREE.Group();
    for (let i = 0; i < 8; i++) { const s = new THREE.Mesh(new THREE.BoxGeometry(1.6, 52, 1.6), emissive(0x75c8ff, 1.2)); s.rotation.z = (i / 8) * Math.PI; wheel.add(s); }
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(7, 7, 3, 24), emissive(0xa8dcff, 2.2)); hub.rotation.x = Math.PI / 2; wheel.add(hub);
    door.add(wheel);
    const inner = new THREE.Mesh(new THREE.CircleGeometry(39, 48), emissive(0x1a1208, 1.0)); inner.position.z = -0.6; door.add(inner);
    g.add(door);
    const gl1 = sprite(glow, 0x60bfff, 230, 0.6); gl1.position.set(door.position.x, door.position.y, door.position.z + 6); g.add(gl1);
    add('aegis', g); hitBox('aegis', p.x, 70, p.z, 170, 150, 170);
    L.aegis = { group: g, door, wheel, rim, glow: gl1, body, hatch, crownR }; }

  // ATHENA: the archive. A stepped temple of warm-lit floors with a light column rising from its core
  { const p = LANDMARKS.athena, g = new THREE.Group();
    const tiers = merge([box(1, 0.25, 1), box(0.84, 0.25, 0.84, 0.25), box(0.68, 0.25, 0.68, 0.5), box(0.52, 0.25, 0.52, 0.75)]);
    one(tiers, 'athena', p.x, p.z, 190, 120, 150, [0.12, 0.44, 1.0, 0.33], [1.6, 1.15, 0.55]);
    const colm = new THREE.Mesh(new THREE.CylinderGeometry(4, 7, 900, 16, 1, true), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      uniforms: { uK: { value: 1 } },
      vertexShader: /* glsl */`varying float vY; void main() { vY = position.y / 900.0 + 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */`uniform float uK; varying float vY; void main() { float a = pow(1.0 - vY, 3.0) * uK; gl_FragColor = vec4(vec3(0.50, 0.80, 1.00) * a * 0.7, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    }));
    colm.position.set(p.x, 120 + 450, p.z); g.add(colm);
    const gl1 = sprite(glow, 0x7acaff, 200, 0.7); gl1.position.set(p.x, 128, p.z); g.add(gl1);
    add('athena', g); hitBox('athena', p.x, 70, p.z, 200, 160, 160);
    L.athena = { group: g, column: colm, glow: gl1 }; }

  // REACTOR: a hyperboloid hall with the blue core light rising from its mouth (intensity = research activity)
  { const p = LANDMARKS.reactor, g = new THREE.Group();
    const pts = []; for (let i = 0; i <= 16; i++) { const t = i / 16, y = t * 150, r = 46 + 34 * Math.pow(Math.abs(t - 0.62) / 0.62, 2) * (t < 0.62 ? 1 : 0.4); pts.push(new THREE.Vector2(r, y)); }
    const hall = new THREE.Mesh(new THREE.LatheGeometry(pts, 40), metal(shared, 0x58b6ff, 0.5)); hall.position.set(p.x, 0, p.z); g.add(hall);
    const mouth = new THREE.Mesh(new THREE.CircleGeometry(48, 40), emissive(0x7fd2ff, 2.6)); mouth.rotation.x = -Math.PI / 2; mouth.position.set(p.x, 146, p.z); g.add(mouth);
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(10, 30, 700, 24, 1, true), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      uniforms: { uK: { value: 0.3 }, uTime: shared.uTime },
      vertexShader: /* glsl */`varying float vY; varying float vA; void main() { vY = position.y / 700.0 + 0.5; vA = atan(position.z, position.x); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */`uniform float uK; uniform float uTime; varying float vY; varying float vA;
        void main() { float a = pow(1.0 - vY, 3.0) * uK * (0.8 + 0.2 * sin(vA * 6.0 + uTime * 1.5 - vY * 20.0)); gl_FragColor = vec4(vec3(0.35, 0.75, 1.0) * a * 1.6, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }));
    beam.position.set(p.x, 150 + 350, p.z); g.add(beam);
    const base = new THREE.Mesh(new THREE.TorusGeometry(84, 1.6, 6, 64), emissive(0x3fa6ff, 1.8)); base.rotation.x = Math.PI / 2; base.position.set(p.x, 3, p.z); g.add(base);
    const gl1 = sprite(glow, 0x5ab8ff, 280, 0.6); gl1.position.set(p.x, 160, p.z); g.add(gl1);
    add('reactor', g); hitBox('reactor', p.x, 90, p.z, 190, 190, 190);
    L.reactor = { group: g, mouth, beam, base, glow: gl1 }; }

  // GATEWAY: the giant ring at the end of the avenue, standing in the bay, a light filling it
  { const p = LANDMARKS.gateway, g = new THREE.Group(); g.position.set(p.x, 0, p.z);
    const R0 = 150;
    const frame = new THREE.Mesh(new THREE.TorusGeometry(R0, 12, 16, 96), metal(shared, 0x7acaff, 0.0)); frame.position.y = R0 + 18; g.add(frame);
    const lip = new THREE.Mesh(new THREE.TorusGeometry(R0 - 11, 2.2, 8, 96), emissive(0x90d3ff, 2.4)); lip.position.y = frame.position.y; g.add(lip);
    const lip2 = new THREE.Mesh(new THREE.TorusGeometry(R0 + 12.5, 1.2, 8, 96), emissive(0x7fb6ff, 1.6)); lip2.position.y = frame.position.y; g.add(lip2);
    const ticks = new THREE.Group(); ticks.position.y = frame.position.y;
    for (let i = 0; i < 24; i++) { const a = (i / 24) * Math.PI * 2, t = new THREE.Mesh(new THREE.BoxGeometry(3, 10, 5), emissive(0xa3daff, 2.0)); t.position.set(Math.cos(a) * (R0 + 1), Math.sin(a) * (R0 + 1), 12); t.rotation.z = a + Math.PI / 2; ticks.add(t); }
    g.add(ticks);
    const portal = new THREE.Mesh(new THREE.CircleGeometry(R0 - 12, 96), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      uniforms: { uTime: shared.uTime, uK: { value: 1 } },
      vertexShader: /* glsl */`varying vec2 vP; void main() { vP = position.xy / ${(R0 - 12).toFixed(1)}; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */`uniform float uTime; uniform float uK; varying vec2 vP;
        void main() { float r = length(vP), a = atan(vP.y, vP.x);
          float sw = 0.5 + 0.5 * sin(a * 5.0 + r * 14.0 - uTime * 1.3);
          float sw2 = 0.5 + 0.5 * sin(a * 9.0 - r * 22.0 + uTime * 0.9);
          float core = exp(-r * r * 16.0), edge = smoothstep(0.75, 1.0, r);
          vec3 col = vec3(0.60, 0.84, 1.00) * core * 0.75 + vec3(0.42, 0.62, 1.0) * (sw * 0.22 + sw2 * 0.1) * (1.0 - r * 0.7) + vec3(0.65, 0.5, 1.0) * edge * 0.3;
          gl_FragColor = vec4(col * uK * (1.0 - smoothstep(0.96, 1.0, r)), 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }));
    portal.position.y = frame.position.y; g.add(portal);
    const pyl = metal(shared, 0x7acaff, 0.9);
    for (const sx of [-1, 1]) { const b = new THREE.Mesh(new THREE.BoxGeometry(26, 70, 40), pyl); b.position.set(sx * (R0 * 0.55), 35, 0); g.add(b); }
    const gl1 = sprite(glow, 0xb0dfff, 420, 0.28); gl1.position.set(0, frame.position.y, 4); g.add(gl1);
    add('gateway', g); hitBox('gateway', p.x, 170, p.z, 340, 340, 80);
    L.gateway = { group: g, portal, lip, ticks, glow: gl1 }; }

  scene.add(hit);
  return { L, hit };
}

// ------------------------------------------------------------------------------------------------------------------- the city
/** build the whole city into scene. opts = { lite, seed }. -> { shared, landmarks, hit, update(t), setActivity(a), setPlace(id, model), setCount(lite) } */
export function buildCity(scene, opts) {
  const o = opts || {};
  const shared = {
    uTime: { value: 0 }, uLit: { value: 0.55 }, uFlick: { value: 0.01 }, uTraffic: { value: 0.4 }, uDensity: { value: 0.4 }, uPx: { value: 1 },
    fog: fogUniforms(),
  };
  const win = windowAtlas(7), glow = glowTexture();
  const towerMat = towerMaterial(shared, win);
  // sky, ground, far skyline
  const sky = new THREE.Mesh(new THREE.SphereGeometry(9000, 32, 16), skyMaterial(shared)); sky.renderOrder = -2; scene.add(sky);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000), groundMaterial(shared)); ground.rotation.x = -Math.PI / 2; scene.add(ground);
  scene.add(skylineRing(shared));
  // the towers: one InstancedMesh per silhouette, instances in importance order
  const list = plan({ seed: o.seed }), geos = archetypes(), meshes = [], counts = [];
  const per = geos.map(() => []);
  list.forEach((b) => per[b.arch].push(b));
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), S = new THREE.Vector3(), Pv = new THREE.Vector3();
  per.forEach((arr, k) => {
    if (!arr.length) return;
    const geo = geos[k].clone(), n = arr.length;
    const seeds = new Float32Array(n * 4), tints = new Float32Array(n * 3);
    const mesh = new THREE.InstancedMesh(geo, towerMat, n);
    arr.forEach((b, i) => {
      E.set(0, b.rot, 0); Q.setFromEuler(E); S.set(b.w, b.h, b.d); Pv.set(b.x, 0, b.z);
      M4.compose(Pv, Q, S); mesh.setMatrixAt(i, M4);
      seeds.set(b.seed, i * 4);
      const warm = b.seed[3] > 0.86, blue = b.seed[3] < 0.3;
      tints.set(warm ? [1.25, 1.0, 0.72] : blue ? [0.8, 0.95, 1.3] : [1, 1, 1.05], i * 3);
    });
    geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 4));
    geo.setAttribute('aTint', new THREE.InstancedBufferAttribute(tints, 3));
    mesh.instanceMatrix.needsUpdate = true;
    mesh.frustumCulled = false;
    scene.add(mesh); meshes.push({ mesh, arr }); counts.push(n);
  });
  // red roof blinkers on the tallest towers (aircraft warning lights: steady, slow)
  const tall = list.filter((b) => b.h > 190).slice(0, 90);
  const bp = new Float32Array(tall.length * 3), bph = new Float32Array(tall.length);
  tall.forEach((b, i) => { bp[i * 3] = b.x; bp[i * 3 + 1] = b.h * (b.arch === 5 ? 1.0 : 1.0) + 2; bp[i * 3 + 2] = b.z; bph[i] = (i * 0.618) % 1; });
  const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(bp, 3)); bg.setAttribute('aPh', new THREE.BufferAttribute(bph, 1));
  const blink = new THREE.Points(bg, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: shared.uTime, uPx: shared.uPx },
    vertexShader: /* glsl */`attribute float aPh; uniform float uTime; uniform float uPx; varying float vA; void main() { vec4 mv = modelViewMatrix * vec4(position, 1.0);
      vA = 0.25 + 0.75 * smoothstep(0.0, 0.15, fract(uTime * 0.5 + aPh)) * (1.0 - smoothstep(0.35, 0.55, fract(uTime * 0.5 + aPh)));
      gl_PointSize = max(2.0, 5.0 * uPx * 600.0 / -mv.z); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: /* glsl */`varying float vA; void main() { float a = smoothstep(0.5, 0.0, length(gl_PointCoord - 0.5)); gl_FragColor = vec4(vec3(1.0, 0.12, 0.08) * a * vA * 2.0, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
  }));
  blink.frustumCulled = false; scene.add(blink);
  // the car-light streams
  const traffic = trafficMesh(shared, o.lite ? 700 : 2200, 5); scene.add(traffic);
  // the landmarks
  const lm = buildLandmarks({ shared, glow, towerMat, scene });

  const api = {
    shared, landmarks: lm.L, hit: lm.hit, buildings: list.length, traffic,
    /** lite draws the most important part of each silhouette's list (downtown first) */
    setCount(lite) {
      meshes.forEach((m, i) => { m.mesh.count = lite ? Math.max(1, Math.round(counts[i] * 0.42)) : counts[i]; });
      traffic.geometry.instanceCount = lite ? Math.round(traffic.geometry.attributes.aO.count * 0.4) : traffic.geometry.attributes.aO.count;
    },
    drawn() { return meshes.reduce((s, m) => s + m.mesh.count, 0); },
    /** a = the bots' activity 0..1 (worlddata LEVEL): lit windows, flicker, traffic speed and density follow it */
    setActivity(a) { api.target = Math.max(0, Math.min(1, a)); },
    target: 0.08, act: 0.08,
    places: {},
    setPlace(id, m) { api.places[id] = m || {}; },
    update(t, dt) {
      shared.uTime.value = t;
      api.act += (api.target - api.act) * Math.min(1, dt * 1.5);
      const a = api.act;
      shared.uLit.value = 0.42 + 0.48 * a; shared.uFlick.value = 0.004 + 0.03 * a;
      shared.uTraffic.value = 0.3 + 0.9 * a; shared.uDensity.value = 0.3 + 0.7 * a;
      const Lm = lm.L, pl = api.places;
      // Titan: the crown turns, its beacon breathes; in a trade it glows gold-hot
      const ti = pl.titan || {}, inTrade = ti.tone === 'up' || ti.tone === 'down';
      Lm.titan.crown.forEach((r, i) => { r.rotation.z = t * (0.12 + i * 0.05) * (i % 2 ? -1 : 1); });
      Lm.titan.beacon.material.opacity = ti.wait ? 0.35 : 0.75 + 0.25 * Math.sin(t * 2.4);
      // Prometheus: the brain's lit nodes = the bots' thoughts (none = dim, slow)
      const pr = pl.prometheus || {}, heat = pr.wait ? 0 : (pr.heat || 0);
      Lm.prometheus.mat.uniforms.uHeat.value += (heat - Lm.prometheus.mat.uniforms.uHeat.value) * Math.min(1, dt * 2);
      Lm.prometheus.wire.rotation.y = t * 0.12; Lm.prometheus.brain.rotation.y = t * 0.12;
      Lm.prometheus.ring.rotation.z = t * 0.3; Lm.prometheus.ring2.rotation.z = -t * 0.18;
      Lm.prometheus.glow.material.opacity = 0.35 + heat * 0.65;
      // Aegis: the door's wheel sits at the room left (full room = turned open), its glow amber / red as the room runs out
      const ae = pl.aegis || {}, ratio = ae.wait || ae.ratio == null ? 0.5 : ae.ratio;
      const wantRot = ratio * Math.PI * 0.9;
      Lm.aegis.wheel.rotation.z += (wantRot - Lm.aegis.wheel.rotation.z) * Math.min(1, dt * 1.2);
      const gc = ae.wait ? [0.55, 0.5, 0.4] : ratio < 0.25 ? [1.0, 0.25, 0.15] : ratio < 0.5 ? [1.0, 0.62, 0.2] : [1.0, 0.8, 0.45];
      Lm.aegis.glow.material.color.setRGB(gc[0] * 0.6, gc[1] * 0.6, gc[2] * 0.6);
      Lm.aegis.rim.material.uniforms.uC.value.setRGB(gc[0], gc[1] * 0.85, gc[2] * 0.6);
      // Athena: the light column is steady (the archive only grows)
      Lm.athena.column.material.uniforms.uK.value = pl.athena && !pl.athena.wait ? 0.9 : 0.35;
      // Reactor: the core and the beam = research activity (the ideas dated in the last 14 days)
      const re = pl.reactor || {}, rh = re.wait ? 0.08 : 0.15 + 0.85 * (re.heat || 0);
      Lm.reactor.beam.material.uniforms.uK.value += (rh - Lm.reactor.beam.material.uniforms.uK.value) * Math.min(1, dt);
      Lm.reactor.mouth.material.uniforms.uK.value = 0.8 + rh * 2.4 + 0.15 * Math.sin(t * 3.1) * rh;
      Lm.reactor.glow.material.opacity = 0.3 + rh * 0.7;
      // Gateway: the ticks turn slowly, the portal breathes
      Lm.gateway.ticks.rotation.z = t * 0.05;
      Lm.gateway.portal.material.uniforms.uK.value = 0.85 + 0.15 * Math.sin(t * 0.9);
    },
  };
  api.setCount(!!o.lite);
  return api;
}
