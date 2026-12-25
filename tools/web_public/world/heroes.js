// OLYMPUS HQ heroes (day-olyworld 2026-12-07): the landmarks' interiors as small hero scenes for an arena page's header, one canvas each,
// built lazily, on the shared governor (OlyPerf: its one loop, the dpr cap, the 2-WebGL-context guard; paused off screen and while hidden).
//   prometheus  the brain hologram on a ring platform: its nodes light only for the bots' real thoughts (the PC post)
//   reactor     the energy core in its rings: brightness = the research files' activity (ideas dated in the last 14 days)
//   aegis       the vault door: how far it stands open = the drawdown room left (the tightest real account)
//   gateway     the portal ring (navigation: it has no number of its own)
//   titan       the curved wall of screens around the desk: the screens show the real numbers (today's $, each account's room)
//   athena      the archive ring of shelves round a light core: lit slots = the ideas on file
// Same data as the city (worlddata.js); no data = the calm state + "waiting for data". 'off' / no WebGL = a still drawn once.
// Loaded by world/hero.js (window.OlyWorld.hero); usable directly: import { mount } from '../world/heroes.js'.
import * as THREE from '../jarvis/three.module.min.js';
import { model, load } from './worlddata.js?v=4';

const w = window, d = document;
const Perf = () => w.OlyPerf || null;
export const KINDS = ['prometheus', 'reactor', 'aegis', 'gateway', 'titan', 'athena'];
const CAPTION = { prometheus: 'Prometheus · bot brains', reactor: 'Reactor · research engine', aegis: 'Aegis · risk vault', gateway: 'Gateway · every place', titan: 'Titan · trading floor', athena: 'Athena · archive' };

function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function glowTex() {
  const c = d.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.2, 'rgba(255,255,255,0.5)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.1)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const add = (c, k) => ({ color: new THREE.Color(c).multiplyScalar(k || 1), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
function sprite(tex, c, s, k) { const m = new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({ map: tex }, add(c, k)))); m.scale.set(s, s, 1); return m; }
function ring(r, tube, c, k, seg) { const m = new THREE.Mesh(new THREE.TorusGeometry(r, tube, 8, seg || 96), new THREE.MeshBasicMaterial(add(c, k))); return m; }
function lines(pts, c, k) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); return new THREE.LineSegments(g, new THREE.LineBasicMaterial(add(c, k))); }
function points(pos, c, size, k) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  const m = new THREE.PointsMaterial(Object.assign({ size, sizeAttenuation: true, map: GLOW || (GLOW = glowTex()) }, add(c, k)));
  return new THREE.Points(g, m);
}
let GLOW = null;
const metal = (c, e) => new THREE.MeshStandardMaterial({ color: c, metalness: 0.9, roughness: 0.32, emissive: new THREE.Color(e || 0x000000) });

// --------------------------------------------------------------------------------------------------- the six scenes
// each returns { scene, camera, tick(t, dt), set(place) }, place = the world model's entry for it ({ wait } or { v, s, n, ratio, heat, thoughts })
const SCENES = {
  prometheus(env) {
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(36, 1, 0.1, 200); cam.position.set(0, 3.0, 9.5); cam.lookAt(0, 1.6, 0);
    const R = rng(5), brain = new THREE.Group(); brain.position.y = 2.2; scene.add(brain);
    // two hemispheres of nodes with folds (gyri), a fissure between them
    const N = 900, pos = [], ph = [];
    for (let i = 0; i < N; i++) {
      const u = R() * Math.PI * 2, v = Math.acos(2 * R() - 1), side = i % 2 ? 1 : -1;
      let x = Math.sin(v) * Math.cos(u), y = Math.cos(v), z = Math.sin(v) * Math.sin(u);
      const fold = 1 + 0.08 * Math.sin(u * 7 + v * 5) * Math.sin(v * 9);
      x = Math.abs(x) * 1.35 * fold * side + side * 0.12; y *= 1.25 * fold; z *= 1.7 * fold;
      if (y < -0.6) y = -0.6 + (y + 0.6) * 0.3;
      pos.push(x, y, z); ph.push(R());
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('aPh', new THREE.Float32BufferAttribute(ph, 1));
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 0 }, uHeat: { value: 0 }, uPx: { value: env.dpr } },
      vertexShader: `attribute float aPh; uniform float uT; uniform float uHeat; uniform float uPx; varying float vA; varying float vLit;
        void main() { vec4 mv = modelViewMatrix * vec4(position, 1.0); float lit = step(aPh, uHeat) * (0.5 + 0.5 * sin(uT * 2.5 + aPh * 60.0));
          vLit = lit; vA = 0.35 + lit * 1.3; gl_PointSize = (1.6 + lit * 2.6) * uPx * 9.0 / -mv.z; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `varying float vA; varying float vLit; void main() { float a = smoothstep(0.5, 0.0, length(gl_PointCoord - 0.5));
        gl_FragColor = vec4(mix(vec3(0.3, 0.62, 1.0), vec3(0.85, 0.95, 1.0), vLit) * a * vA, 1.0); }`,
    });
    brain.add(new THREE.Points(g, mat));
    // circuit traces on the surface: short random walks between nodes
    const tr = [];
    for (let i = 0; i < N && tr.length < 1800; i += 2) {                              // circuit traces: each node to its near neighbours, in right angles
      for (let j = i + 2; j < N; j += 2) {
        const dx = pos[j * 3] - pos[i * 3], dy = pos[j * 3 + 1] - pos[i * 3 + 1], dz = pos[j * 3 + 2] - pos[i * 3 + 2];
        if (dx * dx + dy * dy + dz * dz < 0.07 && R() < 0.5) { tr.push(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2], pos[j * 3], pos[i * 3 + 1], pos[i * 3 + 2], pos[j * 3], pos[i * 3 + 1], pos[i * 3 + 2], pos[j * 3], pos[j * 3 + 1], pos[j * 3 + 2]); break; }
      }
    }
    const traces = lines(tr, 0x3a8dff, 0.35); brain.add(traces);
    // the ring platform: a glowing disc and three rings, data columns of light rising from it
    const plat = new THREE.Group(); scene.add(plat);
    const disc = new THREE.Mesh(new THREE.CircleGeometry(3.6, 64), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 0 } },
      vertexShader: 'varying vec2 vP; void main() { vP = position.xy / 3.6; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform float uT; varying vec2 vP; void main() { float r = length(vP); float rings = 0.5 + 0.5 * sin(r * 40.0 - uT * 1.5); float a = (1.0 - r) * 0.25 + smoothstep(0.02, 0.0, abs(r - 0.6)) * 0.5 + rings * 0.08 * (1.0 - r); gl_FragColor = vec4(vec3(0.25, 0.55, 1.0) * a, 1.0); }' }));
    disc.rotation.x = -Math.PI / 2; plat.add(disc);
    const r1 = ring(3.7, 0.03, 0x6fb6ff, 1.4), r2 = ring(3.0, 0.02, 0x9a8bff, 1.0), r3 = ring(4.4, 0.015, 0x6fb6ff, 0.6);
    [r1, r2, r3].forEach((r) => { r.rotation.x = Math.PI / 2; plat.add(r); });
    const glow = sprite(GLOW || (GLOW = glowTex()), 0x4a9dff, 9, 0.5); glow.position.y = 2.2; scene.add(glow);
    let heat = 0, want = 0;
    return { scene, camera: cam,
      set(p) { want = p && !p.wait ? (p.heat || Math.min(1, (p.n || 0) / 12)) : 0; },
      tick(t, dt) {
        heat += (want - heat) * Math.min(1, dt * 1.5); mat.uniforms.uT.value = t; mat.uniforms.uHeat.value = heat;
        disc.material.uniforms.uT.value = t;
        brain.rotation.y = t * 0.18; r1.rotation.z = t * 0.2; r2.rotation.z = -t * 0.3; r3.rotation.z = t * 0.1;
        traces.material.opacity = 0.25 + heat * 0.6; glow.material.opacity = 0.25 + heat * 0.5;
      } };
  },

  reactor(env) {
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(40, 1, 0.1, 200); cam.position.set(0, 1.2, 11); cam.lookAt(0, 0.4, 0);
    scene.add(new THREE.AmbientLight(0x223355, 0.6)); const pl = new THREE.PointLight(0x7fd2ff, 30, 30, 1.6); pl.position.set(0, 0.4, 0); scene.add(pl);
    const core = new THREE.Mesh(new THREE.SphereGeometry(0.9, 32, 24), new THREE.MeshBasicMaterial({ color: new THREE.Color(0x58b8ff), toneMapped: false, transparent: true, opacity: 0.85 })); core.position.y = 0.4; scene.add(core);
    const inner = new THREE.Mesh(new THREE.SphereGeometry(0.45, 24, 16), new THREE.MeshBasicMaterial({ color: 0xeaf8ff, toneMapped: false })); core.add(inner);
    const shell = new THREE.Mesh(new THREE.IcosahedronGeometry(1.25, 1), new THREE.MeshBasicMaterial(Object.assign(add(0x7fd2ff, 0.5), { wireframe: true }))); shell.position.y = 0.4; scene.add(shell);
    const coreGlow = sprite(GLOW || (GLOW = glowTex()), 0x5ab8ff, 7, 0.9); coreGlow.position.y = 0.4; scene.add(coreGlow);
    const rings = [];
    [[2.0, 0.09, 0], [2.6, 0.07, 1.1], [3.2, 0.06, 2.0]].forEach((r, i) => {
      const m = new THREE.Mesh(new THREE.TorusGeometry(r[0], r[1], 12, 96), metal(0x8a96a8, 0x0a1830)); m.position.y = 0.4; m.rotation.set(r[2], r[2] * 0.6, 0); scene.add(m); rings.push(m);
      const e = ring(r[0], r[1] * 0.35, 0x6fd0ff, 1.2); m.add(e);
    });
    // the hall: pillars and a floor grid
    const pil = new THREE.Group(); for (let i = 0; i < 10; i++) { const a = (i / 10) * Math.PI * 2, b = new THREE.Mesh(new THREE.BoxGeometry(0.35, 6, 0.35), metal(0x2a3240)); b.position.set(Math.cos(a) * 6, 1.5, Math.sin(a) * 6 - 2); pil.add(b); const st = new THREE.Mesh(new THREE.BoxGeometry(0.05, 5.4, 0.05), new THREE.MeshBasicMaterial(add(0x4fb0ff, 1.2))); st.position.set(b.position.x - Math.cos(a) * 0.2, 1.5, b.position.z - Math.sin(a) * 0.2); pil.add(st); } scene.add(pil);
    const grid = new THREE.GridHelper(20, 30, 0x1d4f88, 0x0f2440); grid.position.y = -2.2; grid.material.transparent = true; grid.material.opacity = 0.5; scene.add(grid);
    const spokes = []; for (let i = 0; i < 24; i++) { const a = (i / 24) * Math.PI * 2; spokes.push(Math.cos(a) * 1.0, 0.4, Math.sin(a) * 1.0, Math.cos(a) * 1.9, 0.4, Math.sin(a) * 1.9); }
    const sp = lines(spokes, 0x8fe0ff, 0.8); scene.add(sp);
    let heat = 0.08, want = 0.08;
    return { scene, camera: cam,
      set(p) { want = p && !p.wait ? 0.15 + 0.85 * (p.heat || 0) : 0.08; },
      tick(t, dt) {
        heat += (want - heat) * Math.min(1, dt); const pulse = 1 + 0.06 * Math.sin(t * 3.0) * heat;
        core.scale.setScalar(0.6 + heat * 0.5 * pulse); core.material.color.setRGB(0.15 + heat * 0.35, 0.45 + heat * 0.4, 0.9 + heat * 0.3); shell.rotation.y = t * 0.3 * (0.3 + heat); shell.rotation.x = t * 0.17; shell.material.opacity = 0.15 + heat * 0.45;
        coreGlow.material.opacity = 0.2 + heat * 0.8; coreGlow.scale.setScalar(4 + heat * 6); pl.intensity = 8 + heat * 40;
        rings.forEach((r, i) => { r.rotation.y += dt * (0.15 + heat * 0.9) * (i % 2 ? -1 : 1); r.rotation.x += dt * 0.05 * (i + 1) * heat; });
        sp.rotation.y = -t * 0.4 * heat; sp.material.opacity = 0.3 + heat * 0.7;
      } };
  },

  aegis(env) {
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(36, 1, 0.1, 200); cam.position.set(2.4, 0.8, 12); cam.lookAt(0.3, 0, 0);
    scene.add(new THREE.AmbientLight(0x404858, 0.8)); const key = new THREE.DirectionalLight(0xb0dfff, 2.2); key.position.set(4, 5, 8); scene.add(key);
    const warm = new THREE.PointLight(0xffc070, 20, 20, 1.5); warm.position.set(-1, 0, 2); scene.add(warm);
    const gold = metal(0x5098c8, 0x1a1006), dark = metal(0x23262c);
    // the frame in the wall and the round door on its hinge (left edge)
    const frame = new THREE.Mesh(new THREE.TorusGeometry(3.15, 0.32, 16, 96), gold); scene.add(frame);
    const hinge = new THREE.Group(); hinge.position.set(-3.0, 0, 0.2); scene.add(hinge);
    const door = new THREE.Group(); door.position.set(3.0, 0, 0); hinge.add(door);
    const slab = new THREE.Mesh(new THREE.CylinderGeometry(2.85, 2.85, 0.7, 64), dark); slab.rotation.x = Math.PI / 2; door.add(slab);
    const face = new THREE.Mesh(new THREE.TorusGeometry(2.5, 0.12, 12, 96), gold); face.position.z = 0.38; door.add(face);
    const wheel = new THREE.Group(); wheel.position.z = 0.45; door.add(wheel);
    for (let i = 0; i < 6; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(0.12, 3.4, 0.12), gold); b.rotation.z = (i / 6) * Math.PI; wheel.add(b); }
    const hubm = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 0.3, 32), gold); hubm.rotation.x = Math.PI / 2; wheel.add(hubm);
    for (let i = 0; i < 16; i++) { const a = (i / 16) * Math.PI * 2, b = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.25, 12), gold); b.rotation.x = Math.PI / 2; b.position.set(Math.cos(a) * 2.75, Math.sin(a) * 2.75, 0.36); door.add(b); }
    // behind it: the holographic city the vault protects
    const R = rng(9), hc = new THREE.Group(); hc.position.set(0, -1.6, -2.2); scene.add(hc);
    const geo = new THREE.BoxGeometry(1, 1, 1), hm = new THREE.MeshBasicMaterial(add(0x7fb8ff, 0.45)), em = new THREE.MeshBasicMaterial(add(0x7acaff, 0.55));
    for (let i = 0; i < 70; i++) { const h = 0.3 + Math.pow(R(), 2) * 2.6, b = new THREE.Mesh(geo, R() < 0.15 ? em : hm); b.scale.set(0.25 + R() * 0.3, h, 0.25 + R() * 0.3); b.position.set((R() - 0.5) * 5, h / 2, (R() - 0.5) * 3); hc.add(b); }
    const hglow = sprite(GLOW || (GLOW = glowTex()), 0x90d3ff, 8, 0.35); hglow.position.set(0, 0.2, -1.5); scene.add(hglow);
    let open = 0.25, want = 0.25, tint = [1, 0.8, 0.45];
    return { scene, camera: cam,
      set(p) {
        if (!p || p.wait || p.ratio == null) { want = 0.12; tint = [0.6, 0.6, 0.6]; return; }
        want = 0.12 + 0.88 * p.ratio; tint = p.ratio < 0.25 ? [1, 0.3, 0.2] : p.ratio < 0.5 ? [1, 0.62, 0.25] : [1, 0.82, 0.5];
      },
      tick(t, dt) {
        open += (want - open) * Math.min(1, dt * 0.8);
        hinge.rotation.y = -open * 1.45;                              // 0 = shut, 1 = wide open
        wheel.rotation.z = open * Math.PI * 1.5;
        hc.rotation.y = Math.sin(t * 0.2) * 0.15;
        hglow.material.color.setRGB(tint[0] * 0.5, tint[1] * 0.5, tint[2] * 0.5); warm.color.setRGB(tint[0], tint[1], tint[2]);
        hm.opacity = 0.25 + 0.3 * (0.5 + 0.5 * Math.sin(t * 1.3));
      } };
  },

  gateway(env) {
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(42, 1, 0.1, 400); cam.position.set(0, 0.6, 13); cam.lookAt(0, 0.6, 0);
    scene.add(new THREE.AmbientLight(0x404a66, 0.9)); const key = new THREE.DirectionalLight(0xb0dfff, 1.6); key.position.set(3, 4, 6); scene.add(key);
    const frame = new THREE.Mesh(new THREE.TorusGeometry(4, 0.38, 20, 128), metal(0x508eb8, 0x140c04)); frame.position.y = 0.6; scene.add(frame);
    const lip = ring(3.62, 0.05, 0xa0d9ff, 2.0); lip.position.y = 0.6; scene.add(lip);
    const ticks = new THREE.Group(); ticks.position.y = 0.6; scene.add(ticks);
    for (let i = 0; i < 36; i++) { const a = (i / 36) * Math.PI * 2, b = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.35, 0.2), new THREE.MeshBasicMaterial(add(0x90d3ff, 1.4))); b.position.set(Math.cos(a) * 4.45, Math.sin(a) * 4.45, 0.2); b.rotation.z = a + Math.PI / 2; ticks.add(b); }
    const portal = new THREE.Mesh(new THREE.CircleGeometry(3.6, 96), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 0 } },
      vertexShader: 'varying vec2 vP; void main() { vP = position.xy / 3.6; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform float uT; varying vec2 vP; void main() { float r = length(vP), a = atan(vP.y, vP.x);
        float sw = 0.5 + 0.5 * sin(a * 6.0 + r * 16.0 - uT * 1.6), sw2 = 0.5 + 0.5 * sin(a * 11.0 - r * 26.0 + uT * 1.1);
        vec3 c = vec3(0.62, 0.85, 1.00) * exp(-r * r * 9.0) * 1.6 + vec3(0.4, 0.6, 1.0) * (sw * 0.35 + sw2 * 0.15) * (1.0 - r) + vec3(0.7, 0.55, 1.0) * smoothstep(0.7, 1.0, r) * 0.4;
        gl_FragColor = vec4(c * (1.0 - smoothstep(0.97, 1.0, r)), 1.0); }` }));
    portal.position.y = 0.6; scene.add(portal);
    const core = sprite(GLOW || (GLOW = glowTex()), 0xd0ecff, 6, 0.9); core.position.y = 0.6; scene.add(core);
    // the steps and two pylons, stars behind
    for (let i = 0; i < 5; i++) { const s = new THREE.Mesh(new THREE.BoxGeometry(7 - i * 0.9, 0.18, 1.2), metal(0x2a2f3a)); s.position.set(0, -3.6 + i * 0.18, 2.5 - i * 0.6); scene.add(s); }
    for (const x of [-4.8, 4.8]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.8, 6.5, 0.8), metal(0x30343e, 0x0a0a14)); p.position.set(x, -0.4, -0.5); scene.add(p); const l = new THREE.Mesh(new THREE.BoxGeometry(0.06, 5.6, 0.06), new THREE.MeshBasicMaterial(add(0x7acaff, 1.5))); l.position.set(x, -0.4, -0.08); scene.add(l); }
    const R = rng(3), st = []; for (let i = 0; i < 500; i++) st.push((R() - 0.5) * 80, (R() - 0.5) * 40, -20 - R() * 40);
    scene.add(points(st, 0xbfd4ff, 0.25, 0.8));
    return { scene, camera: cam, set() {},
      tick(t) { portal.material.uniforms.uT.value = t; ticks.rotation.z = t * 0.08; core.material.opacity = 0.75 + 0.2 * Math.sin(t * 1.1); } };
  },

  titan(env) {
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(50, 1, 0.1, 200); cam.position.set(0, 1.6, 7.5); cam.lookAt(0, 1.4, -2);
    // the curved wall of screens (inside of a cylinder segment); the screens are drawn from the real numbers only
    const cv = d.createElement('canvas'); cv.width = 1536; cv.height = 384;
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.wrapS = THREE.RepeatWrapping; tex.repeat.x = -1;   // seen from inside: unmirror
    const wall = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 5, 64, 1, true, -Math.PI * 0.42 + Math.PI, Math.PI * 0.84), new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide, transparent: true }));
    wall.position.set(0, 2.2, 1.5); scene.add(wall);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(10, 64), new THREE.MeshStandardMaterial({ color: 0x0a0e18, metalness: 0.95, roughness: 0.18 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.3; scene.add(floor);
    scene.add(new THREE.AmbientLight(0x30405a, 0.6)); const wl = new THREE.PointLight(0x6fa8ff, 12, 20, 1.5); wl.position.set(0, 3, -4); scene.add(wl);
    const desk = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.8, 0.8, 48), metal(0x1c2230)); desk.position.set(0, 0.1, -1.5); scene.add(desk);
    const deskRing = ring(1.62, 0.03, 0x6fb6ff, 1.6); deskRing.rotation.x = Math.PI / 2; deskRing.position.set(0, 0.5, -1.5); scene.add(deskRing);
    const ceil = []; for (let i = 0; i < 9; i++) { const a = -0.9 + i * 0.225; ceil.push(Math.sin(a) * 8, 4.9, Math.cos(a) * -8 + 1.5, Math.sin(a) * 3, 4.9, Math.cos(a) * -3 + 1.5); }
    scene.add(lines(ceil, 0x6fb6ff, 0.7));
    let data = null;
    function paint() {
      const g = cv.getContext('2d'), W = cv.width, H = cv.height, cols = 9, rows = 3, pw = W / cols, ph = H / rows;
      g.fillStyle = '#02040a'; g.fillRect(0, 0, W, H);
      const cells = data && data.cells && data.cells.length ? data.cells : null;
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
        const x = c * pw + 4, y = r * ph + 4, k = r * cols + c;
        g.fillStyle = 'rgba(12,30,62,0.95)'; g.fillRect(x, y, pw - 8, ph - 8);
        g.strokeStyle = 'rgba(90,150,255,0.55)'; g.lineWidth = 2; g.strokeRect(x, y, pw - 8, ph - 8);
        g.fillStyle = 'rgba(90,150,255,0.12)'; for (let yy = y + 3; yy < y + ph - 8; yy += 4) g.fillRect(x, yy, pw - 8, 1);    // scan lines
        if (cells) {
          const cell = cells[k % cells.length];
          g.fillStyle = 'rgba(160,190,255,0.9)'; g.font = '600 15px -apple-system, system-ui, sans-serif'; g.fillText(cell.l, x + 10, y + 26, pw - 28);
          g.fillStyle = cell.tone === 'down' ? '#ff8a8a' : cell.tone === 'up' ? '#8af0bf' : '#ffffff'; g.font = '700 34px -apple-system, system-ui, sans-serif'; g.fillText(cell.v, x + 10, y + 76, pw - 28);
        } else {
          g.fillStyle = 'rgba(160,190,255,0.6)'; g.font = '600 14px -apple-system, system-ui, sans-serif'; g.fillText('waiting for data', x + 10, y + 44);
        }
      }
      tex.needsUpdate = true;
    }
    paint();
    return { scene, camera: cam,
      set(p, M) {
        const cells = [];
        if (p && !p.wait) cells.push({ l: 'Today, all accounts', v: p.v, tone: p.tone });
        const ae = M && M.places && M.places.aegis; if (ae && !ae.wait) cells.push({ l: 'Tightest room left', v: ae.v, tone: ae.tone });
        ((M && M.accounts) || []).forEach((a) => { cells.push({ l: a.name + ' today', v: a.today, tone: a.tone }); if (a.room) cells.push({ l: a.name + ' room', v: a.room, tone: '' }); });
        if (M && M.bots && M.bots.has) cells.push({ l: 'Bots', v: M.bots.level === 'trade' ? 'IN A TRADE' : M.bots.level === 'scan' ? 'SCANNING' : M.bots.level === 'idle' ? 'ON · FLAT' : M.bots.level.toUpperCase(), tone: '' });
        data = { cells }; paint();
      },
      tick(t) { deskRing.rotation.z = t * 0.3; wl.intensity = 10 + 2 * Math.sin(t * 0.8); } };
  },

  athena(env) {
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(46, 1, 0.1, 200); cam.position.set(0, 2.2, 9); cam.lookAt(0, 2.0, 0);
    scene.add(new THREE.AmbientLight(0x20303a, 0.7)); const pl = new THREE.PointLight(0xa0d9ff, 20, 30, 1.4); pl.position.set(0, 3, 0); scene.add(pl);
    // a ring of shelves round the light core; each slot lights for an idea on file
    const slots = 240, geo = new THREE.BoxGeometry(0.22, 0.32, 0.12);
    const lit = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ color: 0xffffff }), slots), M4 = new THREE.Matrix4(), C = new THREE.Color();
    for (let i = 0; i < slots; i++) {
      const col = i % 40, row = (i / 40) | 0, a = -1.25 + (col / 39) * 2.5, r = 6;
      M4.makeRotationY(-a); M4.setPosition(Math.sin(a) * r, 0.5 + row * 0.55, -Math.cos(a) * r + 1); lit.setMatrixAt(i, M4); lit.setColorAt(i, C.setRGB(0.05, 0.05, 0.06));
    }
    scene.add(lit);
    const shelf = metal(0x3a2c1c, 0x0a0602); for (let row = 0; row <= 6; row++) { const s = new THREE.Mesh(new THREE.CylinderGeometry(6.15, 6.15, 0.06, 64, 1, true, Math.PI - 1.3, 2.6), shelf); s.position.set(0, 0.28 + row * 0.55, 1); scene.add(s); }
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 6, 32, 1, true), new THREE.MeshBasicMaterial(Object.assign(add(0x90d3ff, 0.45), { side: THREE.DoubleSide })));
    col.position.y = 2.2; scene.add(col);
    const rings = []; for (let i = 0; i < 3; i++) { const r = ring(1.1 + i * 0.35, 0.02, i === 1 ? 0x9fc4ff : 0x7acaff, 1.3); r.position.y = 1.2 + i * 1.0; r.rotation.x = Math.PI / 2; scene.add(r); rings.push(r); }
    const g1 = sprite(GLOW || (GLOW = glowTex()), 0x90d3ff, 6, 0.6); g1.position.y = 2.2; scene.add(g1);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(9, 64), new THREE.MeshStandardMaterial({ color: 0x120e0a, metalness: 0.9, roughness: 0.25 })); floor.rotation.x = -Math.PI / 2; scene.add(floor);
    let fill = 0;
    return { scene, camera: cam,
      set(p) {
        fill = p && !p.wait ? Math.max(0, Math.min(slots, p.n || 0)) : 0;
        const R = rng(17);
        for (let i = 0; i < slots; i++) { const on = i < Math.min(slots, Math.round(fill)) ; const k = 0.5 + R() * 0.5; lit.setColorAt(i, on ? C.setRGB(1.0 * k, 0.82 * k, 0.5 * k) : C.setRGB(0.05, 0.05, 0.06)); }
        lit.instanceColor.needsUpdate = true;
      },
      tick(t) { rings.forEach((r, i) => { r.rotation.z = t * (0.2 + i * 0.1) * (i % 2 ? -1 : 1); }); col.material.opacity = 0.55 + 0.15 * Math.sin(t * 1.2); } };
  },
};

// --------------------------------------------------------------------------------------------------- the still (lite / off / no WebGL)
function still(el, kind, capOn, snap) {
  const c = d.createElement('canvas'), dpr = Math.min(2, w.devicePixelRatio || 1), W = el.clientWidth || 360, H = el.clientHeight || 200;
  c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); c.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block';
  c.className = 'oly-hero-still';
  if (snap) {                                        // the last live frame, kept as a 2D picture (the WebGL context is gone)
    try { c.getContext('2d').drawImage(snap, 0, 0, c.width, c.height); el.insertBefore(c, el.firstChild); return c; } catch (e) { /* fall through */ }
  }
  const g = c.getContext('2d'), cx = c.width / 2, cy = c.height * (capOn ? 0.38 : 0.48), r = Math.min(c.width, c.height) * (capOn ? 0.26 : 0.32);
  const col = { prometheus: '#5aa8ff', reactor: '#7fd2ff', aegis: '#60bfff', gateway: '#90d3ff', titan: '#6fa8ff', athena: '#7acaff' }[kind] || '#8ab4ff';
  let gr = g.createRadialGradient(cx, cy, 0, cx, cy, r * 2.2); gr.addColorStop(0, col + '55'); gr.addColorStop(1, '#03050a00');
  g.fillStyle = '#03050a'; g.fillRect(0, 0, c.width, c.height); g.fillStyle = gr; g.fillRect(0, 0, c.width, c.height);
  g.strokeStyle = col; g.lineWidth = 2 * dpr; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke();
  g.globalAlpha = 0.5; g.beginPath(); g.arc(cx, cy, r * 0.72, 0, Math.PI * 2); g.stroke(); g.globalAlpha = 1;
  el.insertBefore(c, el.firstChild);
  return c;
}

// --------------------------------------------------------------------------------------------------- mount
/** mount(el, kind, opts) -> handle { kind, still, why, set(M), stop(), stats() }. opts: { model, caption (default true), fps (default 30), demo } */
export function mount(el, kind, opts) {
  const o = opts || {}, P = Perf();
  if (!el || SCENES[kind] == null) throw new Error('OlyWorld.hero: unknown kind ' + kind);
  if (getComputedStyle(el).position === 'static') el.style.position = 'relative';
  el.classList.add('oly-hero'); el.setAttribute('data-hero', kind);
  let cap = null;
  if (o.caption !== false) {
    // the caption's backing: dark from the bottom edge (~40% of the box, solid where the text sits), so no geometry is ever behind its text;
    // the 3D camera is also framed higher (setViewOffset) so the subject sits above it
    const scrim = d.createElement('div'); scrim.className = 'oly-hero-scrim';
    scrim.style.cssText = 'position:absolute;left:0;right:0;bottom:0;height:max(42%,96px);z-index:1;pointer-events:none;' +
      'background:linear-gradient(0deg,rgba(3,5,10,.97) 0%,rgba(3,5,10,.92) 62%,rgba(3,5,10,0) 100%)';
    el.appendChild(scrim);
    cap = d.createElement('div'); cap.className = 'oly-hero-cap';
    cap.style.cssText = 'position:absolute;left:12px;right:12px;bottom:10px;z-index:2;font:600 11px/1.3 -apple-system,system-ui,sans-serif;color:#cfe0ff;text-shadow:0 1px 6px #000;pointer-events:none;letter-spacing:.02em';
    cap.innerHTML = '<span style="display:block;color:#7acaff;letter-spacing:.14em;text-transform:uppercase;font-size:9.5px"></span><b style="font-size:17px;color:#fff"></b> <span></span>';
    el.appendChild(cap);
  }
  const H = { kind, still: false, why: '', frames: 0, stopped: false, M: null };
  const caption = (M) => {
    if (!cap) return;
    const p = M && M.places ? M.places[kind] : null, parts = cap.children;
    parts[0].textContent = CAPTION[kind] || kind;
    parts[1].textContent = !p || p.wait ? '' : p.v;
    parts[2].textContent = !p || p.wait ? 'waiting for data' : p.s;
    cap.setAttribute('data-wait', !p || p.wait ? '1' : '0');
  };
  const tier = P ? P.tier : 'full';
  // a hero is the page's ONLY live 3D: tier lite / off, another live WebGL context on the page (dash3d, a second hero) or no WebGL = the still
  const busy = !!(P && P.glCount && P.glCount() > 0);
  const why0 = tier === 'off' || tier === 'lite' ? tier : busy ? 'another 3D on the page' : '';
  const canvas = d.createElement('canvas'); canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block';
  const ctx = why0 ? null : (P ? P.gl(canvas, { antialias: true, alpha: true, premultipliedAlpha: true }) : (canvas.getContext('webgl2', { antialias: true, alpha: true }) || canvas.getContext('webgl', { antialias: true, alpha: true })));
  let S = null, renderer = null, stopLoop = null, offTier = null;
  const toStill = (why) => {                         // give the WebGL context back and show the 2D still (one-way until the page reloads)
    if (H.still) return;
    H.still = true; H.why = why;
    if (stopLoop) { stopLoop(); stopLoop = null; }
    let snap = null;
    if (renderer && S && H.frames) { try { renderer.render(S.scene, S.camera); snap = canvas; } catch (e) { snap = null; } }   // drawn in this same task
    const pic = snap ? still(el, kind, !!cap, snap) : null;
    if (renderer) { try { renderer.dispose(); renderer.forceContextLoss(); } catch (e) { /* gone */ } renderer = null; }
    if (canvas.parentNode) canvas.parentNode.removeChild(canvas);
    if (H.size) { w.removeEventListener('resize', H.size); H.size = null; }
    S = null;
    if (!pic) still(el, kind, !!cap);
    el.setAttribute('data-hero-still', why);
  };
  if (!ctx) toStill(why0 || 'no WebGL');
  else {
    el.insertBefore(canvas, el.firstChild);
    renderer = new THREE.WebGLRenderer({ canvas, context: ctx, antialias: true, alpha: true });
    renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.setClearColor(0x000000, 0);
    const dpr = P ? P.dpr() : Math.min(2, w.devicePixelRatio || 1);
    S = SCENES[kind]({ dpr });
    const size = () => {
      if (!S) return;
      const W = el.clientWidth || 320, Hh = el.clientHeight || 180; renderer.setPixelRatio(P ? P.dpr() : dpr); renderer.setSize(W, Hh, false);
      S.camera.aspect = W / Hh;
      if (cap) S.camera.setViewOffset(W, Hh, 0, Math.round(Hh * 0.14), W, Hh); else S.camera.clearViewOffset();   // the subject above the caption
      S.camera.updateProjectionMatrix();
    };
    size(); w.addEventListener('resize', size);
    H.size = size;
    let t0 = 0;
    const frame = (tms, dtms) => {
      if (H.stopped || H.still || !S) return false;
      const t = tms / 1000; if (!t0) t0 = t;
      S.tick(t - t0, Math.min(0.1, (dtms || 16.7) / 1000)); renderer.render(S.scene, S.camera); H.frames++;
      if (H.frames === 1) el.setAttribute('data-hero-frame', '1');
      // another live context appeared later (dash3d, a second hero): this hero gives its own back, one 3D stays on the page
      if (P && P.glCount && H.frames % 30 === 0 && P.glCount() > 1) { toStill('another 3D on the page'); return false; }
      return true;
    };
    if (P) stopLoop = P.raf(frame, { el, fps: o.fps || 30 });
    else { let on = true; const loop = (t) => { if (!on) return; if (!d.hidden) frame(t, 16.7); w.requestAnimationFrame(loop); }; w.requestAnimationFrame(loop); stopLoop = () => { on = false; }; }
    if (P && P.on) offTier = P.on((t) => { if (t !== 'full') toStill(t); });   // the governor drops to lite / off: the still
  }
  H.set = (M) => { H.M = M; caption(M); if (S) S.set(M && M.places ? M.places[kind] : null, M); };
  H.stop = () => {
    H.stopped = true; if (stopLoop) stopLoop();
    if (offTier) { try { offTier(); } catch (e) { /* fine */ } }
    if (renderer) { try { renderer.dispose(); renderer.forceContextLoss(); } catch (e) { /* gone */ } }
    if (H.size) w.removeEventListener('resize', H.size);
  };
  H.stats = () => ({ kind, still: H.still, why: H.why, frames: H.frames, tier, gl: P && P.glCount ? P.glCount() : null });
  caption(null);
  if (o.model) H.set(o.model);
  else load({ demo: !!o.demo }).then((src) => H.set(model({ home: src.home, hub: src.hub, now: src.now })), () => H.set(model({})));
  return H;
}
