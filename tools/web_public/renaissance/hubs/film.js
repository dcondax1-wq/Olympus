/* team-1225 (t-hubs-b): the film kit of the data hubs. Real light instead of glowing lines: a dark photo studio (three soft boxes) as the
 * environment every surface reflects, a filmic grade as the last pass (tone curve, vignette, a fine dither so black never bands), and a
 * polished floor that mirrors what stands on it. Scenes write LINEAR light; the grade turns it into screen colour.
 * No textures to download, no random without a seed, everything disposed with the scene. */
import * as THREE from '../../jarvis/three.module.min.js';
import { Pass, FullScreenQuad } from '../../olympus/three-addons/Pass.js';

/** the studio: a big soft key from above left, a cool rim behind, a low fill in the hub's colour. Returns the environment texture. */
export function studio(renderer, o = {}) {
  const s = new THREE.Scene(), box = new THREE.BoxGeometry(1, 1, 1), bin = [box];
  const mat = (c, k, side) => { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: side || THREE.FrontSide }); bin.push(m); return m; };
  const put = (c, k, x, y, z, sx, sy, sz) => { const m = new THREE.Mesh(box, mat(c, k)); m.position.set(x, y, z); m.scale.set(sx, sy, sz); m.lookAt(0, 0, 0); s.add(m); };
  const room = new THREE.Mesh(box, mat(o.room || 0x0a0c10, o.roomK || 1, THREE.BackSide)); room.scale.setScalar(40); s.add(room);
  put(o.key || 0xffffff, o.keyK || 9, -7, 12, 6, 9, 5, 0.2);
  put(o.rim || 0xbfd6ff, o.rimK || 7, 9, 6, -12, 12, 1.6, 0.2);
  put(o.fill || 0x8899aa, o.fillK || 1.6, 13, 1.5, 7, 6, 9, 0.2);
  put(o.key || 0xffffff, (o.keyK || 9) * 0.5, -13, 3, -6, 1.2, 9, 0.2);
  const g = new THREE.PMREMGenerator(renderer), rt = g.fromScene(s, 0.035, 0.1, 60);
  g.dispose(); for (const b of bin) b.dispose();
  return rt.texture;
}

/** the last pass: exposure, a filmic shoulder (highlights roll off, never clip flat), screen gamma, vignette, dither */
export class Grade extends Pass {
  constructor(o = {}) {
    super();
    this.m = new THREE.ShaderMaterial({
      uniforms: { tDiffuse: { value: null }, tGlow: { value: null }, uGl: { value: 0 }, uE: { value: o.exposure || 1 }, uV: { value: o.vignette ?? 0.32 }, uS: { value: o.sat ?? 1.06 } }, depthTest: false, depthWrite: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }',
      fragmentShader: `uniform sampler2D tDiffuse; uniform sampler2D tGlow; uniform float uGl; uniform float uE; uniform float uV; uniform float uS; varying vec2 vUv;
        float h(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
        void main(){
          vec3 c = texture2D(tDiffuse, vUv).rgb; if (uGl > 0.5) c += texture2D(tGlow, vUv).rgb; c = max(c, 0.0) * uE;
          vec2 d = (vUv - vec2(0.5, 0.58)) * vec2(0.9, 1.0); c *= 1.0 - uV * smoothstep(0.12, 0.62, dot(d, d) * 1.9);
          c = (c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14);
          float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = max(mix(vec3(l), c, uS), 0.0);
          c = mix(c * 12.92, 1.055 * pow(c, vec3(0.41666)) - 0.055, step(0.0031308, c));
          c += (h(gl_FragCoord.xy) + h(gl_FragCoord.xy + 17.3) - 1.0) / 255.0;
          gl_FragColor = vec4(c, 1.0);
        }`,
    });
    this.q = new FullScreenQuad(this.m);
  }
  /** the bloom pass hands its soft glow over and this pass adds it: the same sum, without drawing the glow back onto the edge-smoothed full-size image */
  takeGlow(bloom) {
    const q = bloom.fsQuad, draw = q.render.bind(q); q.render = (r) => { if (q.material !== bloom.blendMaterial) draw(r); };
    this.m.uniforms.tGlow.value = bloom.renderTargetsHorizontal[0].texture; this.m.uniforms.uGl.value = 1;
  }
  render(r, write, read) { this.m.uniforms.tDiffuse.value = read.texture; r.setRenderTarget(this.renderToScreen ? null : write); this.q.render(r); }
  dispose() { this.m.dispose(); this.q.dispose(); }
}

/** the backdrop (drawn last of the solids, so only where nothing stands): near black, a soft pool of light behind the subject */
export function backdrop(scene, top, low) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 20), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: { a: { value: new THREE.Color(top).multiplyScalar(0.35) }, b: { value: new THREE.Color(low).multiplyScalar(0.35) } },
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: 'uniform vec3 a; uniform vec3 b; varying vec3 vD; void main(){ float y = normalize(vD).y; gl_FragColor = vec4(mix(b, a, smoothstep(-0.25, 0.55, y)), 1.0); }',
  }));
  m.renderOrder = 0.9; m.frustumCulled = false; scene.add(m); return m;
}

/** a polished black floor at y: what stands in `group` is mirrored under it (the same geometry, flipped) and fades with distance.
 *  Call sync() once a frame when the group moves. */
export function mirror(scene, group, o = {}) {
  const y = o.y || 0, twin = new THREE.Group(); twin.scale.y = -1; twin.position.y = 2 * y; scene.add(twin);
  const pairs = [], dull = [];
  /* a reflection shows at about a sixth of the light: a plain lit material with the same shader edits is enough (no studio lookups, a third of the cost) */
  const matte = (m) => {
    if (!m.isMeshStandardMaterial) return m;
    let d = dull.find((q) => q[0] === m);
    if (!d) { const l = new THREE.MeshLambertMaterial({ color: m.color, side: m.side }); l.onBeforeCompile = m.onBeforeCompile; l.customProgramCacheKey = m.customProgramCacheKey; d = [m, l]; dull.push(d); }
    return d[1];
  };
  const copy = (src, into) => {
    for (const c of src.children) {
      if (c.userData.noMirror || c.isSprite) continue;
      const k = c.isMesh ? new THREE.Mesh(c.geometry, matte(c.material)) : new THREE.Group();
      k.renderOrder = c.renderOrder + 0.4; k.matrixAutoUpdate = false; into.add(k);         // after the real thing: what it hides is never shaded
      pairs.push([c, k]); copy(c, k);
    }
  };
  copy(group, twin);
  const f = new THREE.Mesh(new THREE.CircleGeometry(o.r || 40, 64), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uC: { value: new THREE.Color(o.color || 0x05070a).multiplyScalar(0.4) }, uK: { value: o.keep ?? 0.8 }, uR: { value: o.fade || 14 }, uG: { value: new THREE.Color(o.glow || 0) } },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform vec3 uC; uniform vec3 uG; uniform float uK; uniform float uR; varying vec3 vW;
      void main(){ vec3 V = normalize(cameraPosition - vW); float r = length(vW.xz) / uR; float fr = pow(1.0 - max(V.y, 0.0), 4.0);
        float a = mix(uK, uK * 0.72, fr); a = mix(a, 1.0, smoothstep(0.4, 1.3, r)) * (1.0 - smoothstep(1.4, 2.4, r)); vec3 c = uC + uG * exp(-r * r * 3.0);
        gl_FragColor = vec4(c * (1.0 - smoothstep(0.7, 2.2, r) * 0.7), a); }`,
  }));
  f.rotation.x = -Math.PI / 2; f.position.y = y; f.renderOrder = 1; scene.add(f);
  const sync = () => { for (const [a, b] of pairs) { a.updateMatrix(); b.matrix.copy(a.matrix); b.visible = a.visible; b.matrixWorldNeedsUpdate = true; }
    for (const [m, l] of dull) { l.color.copy(m.color); l.emissive.copy(m.color).multiplyScalar(o.lift ?? 0.3); } };
  sync();
  return { floor: f, twin, sync };
}

/** a surface-ripple chunk for a standard material: bends the shading normal by fine moving waves (needs varying vP and uniform uT) */
export const RIPPLE = `
#ifndef RIP
#define RIP 5
#endif
  vec2 rp(vec2 p, float t){ vec2 g = vec2(0.0); float a = 1.0, f = 2.1; vec2 d = vec2(0.8, 0.6);
    for (int i = 0; i < RIP; i++) { float q = dot(d, p) * f + t * (0.8 + 0.35 * float(i)); g += d * cos(q + 1.3 * sin(q * 0.37 + float(i))) * a; a *= 0.72; f *= 1.72; d = mat2(-0.62, 0.785, -0.785, -0.62) * d; } return g; }`;

/** a flat ribbon with real thickness along a 2D profile: pts = [[x, y, z]...], w = width across z, h = thickness in y. Bevel-free, smooth
 *  normals along the run, sharp edges across: it catches the soft boxes like a polished blade. aU = 0..1 along the run. */
export function ribbon(pts, w, h, floorY) {
  const n = pts.length, P = [], N = [], U = [], I = [];
  const add = (sel, nrm) => {                                     // one long strip of two rails
    const base = P.length / 3;
    for (let i = 0; i < n; i++) {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], tx = b[0] - a[0], ty = b[1] - a[1], l = Math.hypot(tx, ty) || 1;
      const up = [-ty / l, tx / l];
      for (const q of sel(pts[i], up)) { P.push(q[0], q[1], q[2]); const m = nrm(up); N.push(m[0], m[1], m[2]); U.push(i / (n - 1)); }
    }
    for (let i = 0; i < n - 1; i++) { const k = base + i * 2; I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  };
  const lo = (p, up) => (floorY == null ? [p[0] - up[0] * h, p[1] - up[1] * h] : [p[0], floorY]);
  add((p) => [[p[0], p[1], p[2] - w / 2], [p[0], p[1], p[2] + w / 2]], (u) => [u[0], u[1], 0]);
  add((p, u) => { const q = lo(p, u); return [[q[0], q[1], p[2] + w / 2], [q[0], q[1], p[2] - w / 2]]; }, (u) => [-u[0], -u[1], 0]);
  add((p, u) => { const q = lo(p, u); return [[p[0], p[1], p[2] + w / 2], [q[0], q[1], p[2] + w / 2]]; }, () => [0, 0, 1]);
  add((p, u) => { const q = lo(p, u); return [[q[0], q[1], p[2] - w / 2], [p[0], p[1], p[2] - w / 2]]; }, () => [0, 0, -1]);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setAttribute('aU', new THREE.Float32BufferAttribute(U, 1)); g.setIndex(I);
  return g;
}

/** a standard material whose surface is drawn in along aU (0..1) and can glow at the head; k.uCut / k.uGlow are its live uniforms */
export function drawn(params) {
  const m = new THREE.MeshStandardMaterial(params), k = { uCut: { value: 1.01 }, uGlow: { value: 0 } };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, k);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aU; varying float vAU;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAU = aU;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vAU; uniform float uCut; uniform float uGlow;')
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (vAU > uCut) discard;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * uGlow * exp(-(uCut - vAU) * 26.0);');
  };
  m.k = k; return m;
}
