/* Film kit for the hubs terrain, vol, calendar, brain and liquidity (team wave 12-25, lane t-hubs-a). Two jobs:
 *   1. the look: one lighting model for all five (studio light + film tone curve in GLSL), and lines with a real width: a WebGL line is
 *      one device pixel, a third of a point on a 3x phone, so every line here is a strip with soft edges.
 *   2. the page: the 3D view first. On a phone the sheet opens folded to the title, the number, one plain sentence and the slider; 'More'
 *      (or a swipe up) opens the rest: the Scout line, freshness, how right, every number. A 'Labels' button shows all 3D labels.
 * No data is read here. No URL text, no unseeded random. */
import { H, THREE } from './hubs.js?v=11';
import { Pass, FullScreenQuad } from '../../olympus/three-addons/Pass.js';

const DOC = document;
const VP = { value: new THREE.Vector2(390, 844) }, DPR = { value: 2 };
export const px = { VP, DPR };

/* ---- GLSL shared by the five scenes ---- */
export const GLSL = `
float h11(float p){ p = fract(p * .1031); p *= p + 33.33; p *= p + p; return fract(p); }
float h21(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n2(vec2 x){ vec2 i = floor(x), f = fract(x); f = f*f*(3.-2.*f); return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float fbm2(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 4; i++) { s += a * n2(p); p = mat2(1.6,1.2,-1.2,1.6) * p + 3.1; a *= .5; } return s; }
/* the studio: a big soft box high on the left, a thin strip light on the right, a faint floor bounce */
vec3 studio(vec3 d, vec3 tint, float rough){
  float w = .06 + rough * .5;
  float key = smoothstep(.62 - w, .62 + w, dot(d, vec3(-.5506,.7207,.4204)));
  float strip = smoothstep(.10 + w, .02, abs(dot(d, vec3(.8200,.1200,-.5600)) - .72)) * smoothstep(-.3, .5, d.y);
  float back = smoothstep(.75 - w, .8 + w, dot(d, vec3(.2506,.3508,-.9022)));
  vec3 c = mix(vec3(.004), tint * .10, smoothstep(-.4, .9, d.y));
  return c + vec3(1.,.98,.95) * key * 1.5 / (1. + rough * 2.) + mix(tint, vec3(1.), .4) * (strip * 1.1 + back * .7) / (1. + rough * 2.);
}
/* linear light -> screen: ACES curve, display gamma, one step of dither (no bands in the dark) */
vec3 film(vec3 x){ x *= .85; x = clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14), 0., 1.); x = pow(x, vec3(.4545)); return x + (h21(gl_FragCoord.xy) - .5) / 255.; }
`;
/** draw a picture once into a texture: what never changes is not worked out again for every pixel of every frame */
export function bake(r, size, frag, o = {}) {
  const wrap = o.repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  const rt = new THREE.WebGLRenderTarget(size, size, { depthBuffer: false, wrapS: wrap, wrapT: wrap, magFilter: THREE.LinearFilter, minFilter: o.repeat ? THREE.LinearMipmapNearestFilter : THREE.LinearMipmapLinearFilter, generateMipmaps: true });
  const m = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, blending: THREE.NoBlending, uniforms: o.uniforms || {}, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: GLSL + 'varying vec2 vUv;\n' + frag });
  const g = new THREE.PlaneGeometry(2, 2), s = new THREE.Scene(), q = new THREE.Mesh(g, m), was = r.getRenderTarget(); q.frustumCulled = false; s.add(q);
  r.setRenderTarget(rt); r.render(s, new THREE.Camera()); r.setRenderTarget(was); g.dispose(); m.dispose(); return rt.texture;
}
/** seamless noise, 8 cells to a tile: r = soft noise (0..0.94), gb = its slope per cell, a = folded light threads. NOISE reads it: nt(p), p in cells */
export const NOISE = 'uniform sampler2D uNt; vec4 nt(vec2 p){ vec4 v = texture2D(uNt, p * .125); return vec4(v.r, (v.gb - .5) * 12.5, v.a); }\n';
export const noiseTile = (r) => bake(r, 1024, `
  float np(vec2 x, float n, float s){ vec2 i = floor(x), f = fract(x); f = f*f*f*(f*(f*6.-15.)+10.); vec2 a = mod(i, n) + s, b = mod(i + 1., n) + s; return mix(mix(h21(a), h21(vec2(b.x, a.y)), f.x), mix(h21(vec2(a.x, b.y)), h21(b), f.x), f.y); }
  float fp(vec2 p){ float a = .5, s = 0., n = 8.; for (int i = 0; i < 4; i++) { s += a * np(p, n, float(i) * 71. + 3.); p *= 2.; n *= 2.; a *= .5; } return s; }
  void main(){ vec2 p = vUv * 8.; float e = .02, h = fp(p); float c = (1. - abs(2. * np(p, 8., 401.) - 1.)) * (1. - abs(2. * np(p * 2., 16., 503.) - 1.));
    gl_FragColor = vec4(h, vec2(fp(p + vec2(e, 0.)) - h, fp(p + vec2(0., e)) - h) / e * .08 + .5, c * c * c); }`, { repeat: true });
export const WVERT = `varying vec3 vW; varying vec3 vN; varying vec2 vUv; varying vec3 vP;
void main(){ vUv = uv; vP = position; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`;

/** polished metal / lacquer: studio reflections, one key light, soft contact at the floor. o: color, metal, rough, tint, emi, emiK */
export function polish(o = {}) {
  const U = { uC: { value: new THREE.Color(o.color ?? 0x888888) }, uM: { value: o.metal ?? 1 }, uR: { value: o.rough ?? 0.2 }, uTint: { value: new THREE.Color(o.tint ?? 0xffffff) },
    uE: { value: new THREE.Color(o.emi ?? 0) }, uEK: { value: o.emiK ?? 0 }, uA: { value: 1 } };
  return new THREE.ShaderMaterial({ uniforms: U,
    vertexShader: `varying vec3 vW; varying vec3 vN; varying vec3 vC; void main(){
      vec4 p = vec4(position, 1.); vec3 n = normal; vC = vec3(1.);
      #ifdef USE_INSTANCING
        p = instanceMatrix * p; mat3 im = mat3(instanceMatrix); n = im * (n / vec3(dot(im[0], im[0]), dot(im[1], im[1]), dot(im[2], im[2])));
      #endif
      #ifdef USE_INSTANCING_COLOR
        vC = instanceColor;
      #endif
      vec4 w = modelMatrix * p; vW = w.xyz; vN = normalize(mat3(modelMatrix) * n); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: GLSL + `uniform vec3 uC; uniform float uM; uniform float uR; uniform vec3 uTint; uniform vec3 uE; uniform float uEK; uniform float uA; varying vec3 vW; varying vec3 vN; varying vec3 vC;
      void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW), c = uC * vC; float nv = max(dot(n, V), 0.);
        vec3 L = vec3(-.5506,.7207,.4204), h = normalize(L + V); float a = uR * uR + .002, nh = max(dot(n, h), 0.), q = nh*nh*(a*a-1.)+1.;
        float spec = a*a / (3.1416*q*q) * .25;
        vec3 F0 = mix(vec3(.04), c, uM), F = F0 + (1. - F0) * pow(1. - nv, 5.);
        vec3 col = studio(reflect(-V, n), uTint, uR) * F + c * (1. - uM) * (max(dot(n, L), 0.) * .9 + .08 + .06 * n.y) + F * min(spec, 6.) * max(dot(n, L), 0.);
        col += uE * vC * uEK * (.55 + .45 * nv);
        gl_FragColor = vec4(film(col) * uA, 1.); }` });
}

/** lines with a width in points. seg: Float32Array of 6 per segment; col: 6 per segment (or one THREE.Color). -> { mesh, m, count(n) } */
export function lines(seg, col, width, o = {}) {
  const n = seg.length / 6, g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const ib = new THREE.InstancedInterleavedBuffer(seg, 6); g.setAttribute('iA', new THREE.InterleavedBufferAttribute(ib, 3, 0)); g.setAttribute('iB', new THREE.InterleavedBufferAttribute(ib, 3, 3));
  if (col.isColor) { const c = new Float32Array(n * 6); for (let i = 0; i < n * 2; i++) c.set([col.r, col.g, col.b], 3 * i); col = c; }
  const cb = new THREE.InstancedInterleavedBuffer(col, 6); g.setAttribute('cA', new THREE.InterleavedBufferAttribute(cb, 3, 0)); g.setAttribute('cB', new THREE.InterleavedBufferAttribute(cb, 3, 3));
  g.instanceCount = n;
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: o.depthTest !== false, blending: o.solid ? THREE.NormalBlending : THREE.AdditiveBlending,
    uniforms: { uVP: VP, uW: { value: width }, uA: { value: o.a ?? 0 }, uDash: { value: o.dash || 0 } },
    vertexShader: `attribute vec3 iA; attribute vec3 iB; attribute vec3 cA; attribute vec3 cB; uniform vec2 uVP; uniform float uW; varying vec3 vC; varying float vS; varying float vL; varying float vH;
      void main(){ vec4 a = projectionMatrix * modelViewMatrix * vec4(iA, 1.), b = projectionMatrix * modelViewMatrix * vec4(iB, 1.);
        if (a.w < .01 || b.w < .01) { gl_Position = vec4(2.,2.,2.,1.); return; }
        vec2 d = (b.xy / b.w - a.xy / a.w) * uVP; float L = length(d); d = L > 1e-4 ? d / L : vec2(1., 0.);
        float hw = max(uW * .5, .5) + 1.; vec4 p = mix(a, b, position.x); vec2 off = vec2(-d.y, d.x) * position.y * hw + d * (position.x * 2. - 1.) * .5;
        p.xy += off / uVP * 2. * p.w; vC = mix(cA, cB, position.x); vS = position.y * hw; vH = hw; vL = mix(dot(iA, iA * 0. + 1.), dot(iB, iB * 0. + 1.), position.x); gl_Position = p; }`,
    fragmentShader: `uniform float uA; uniform float uDash; varying vec3 vC; varying float vS; varying float vL; varying float vH;
      void main(){ float a = smoothstep(vH, vH - 1.2, abs(vS)) * uA; ${o.dash ? 'a *= smoothstep(.0, .08, fract(vL / uDash) - .45);' : ''} gl_FragColor = vec4(vC${o.solid ? '' : ' * a'}, a); }` });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false;
  return { mesh, m, g, set opacity(v) { m.uniforms.uA.value = v; mesh.visible = v > 0.002; }, get opacity() { return m.uniforms.uA.value; }, count(k) { g.instanceCount = Math.max(0, Math.min(n, k)); } };
}
/** a path of points (flat xyz) -> segments for lines() */
export function segs(p, close) { const n = p.length / 3, k = close ? n : n - 1, s = new Float32Array(k * 6); for (let i = 0; i < k; i++) { const j = (i + 1) % n; s.set([p[3 * i], p[3 * i + 1], p[3 * i + 2], p[3 * j], p[3 * j + 1], p[3 * j + 2]], 6 * i); } return s; }

/* ---- the page ---- */
const phoneW = () => innerWidth < 900;
let allTags = false;
export const labelsOn = () => allTags;
/** wrap a scene's return value: sharp-line viewport, framing, and the calm label set (g.key shows always, the rest with 'Labels') */
export function filmed(B, o) {
  const one = DOC.querySelector('.hub-card > .hub-one'), sl = DOC.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);      // the slider stays under the sentence, folded or open
  return wrap(B, o);
}
/** the last pass: picture + glow onto the screen in one draw (the bloom pass alone paints the whole screen twice) */
class Last extends Pass {
  constructor() {
    super();
    this.m = new THREE.ShaderMaterial({ uniforms: { tD: { value: null }, tG: { value: null } }, depthTest: false, depthWrite: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 1., 1.); }',
      fragmentShader: 'uniform sampler2D tD; uniform sampler2D tG; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tD, vUv).rgb + texture2D(tG, vUv).rgb, 1.); }' });
    this.q = new FullScreenQuad(this.m);
  }
  takeGlow(b) { const q = b.fsQuad, draw = q.render.bind(q); q.render = (r) => { if (q.material !== b.blendMaterial) draw(r); }; this.m.uniforms.tG.value = b.renderTargetsHorizontal[0].texture; }
  render(r, write, read) { this.m.uniforms.tD.value = read.texture; r.setRenderTarget(this.renderToScreen ? null : write); this.q.render(r); }
  dispose() { this.m.dispose(); this.q.dispose(); }
}
function wrap(built, o) {
  if (!built.passes) built.passes = [new Last()];
  if (o.hw) built.frame = { w: o.hw / 0.95, h: o.hh * 1.04, dist0: o.dist };          // hubs.js fits and centres it in the room the sheet leaves
  const rs = built.resize, up = built.update;
  built.resize = (w, h, dpr) => { VP.value.set(w, h); DPR.value = dpr; if (rs) rs(w, h, dpr); };
  built.update = (t, dt, cam) => { up(t, dt, cam); if (!allTags) for (const g of built.tags || []) if (!g.key) g.hide = true; };
  if ((built.tags || []).some((g) => !g.key)) labelsButton(o.redraw);
  return built;
}
function labelsButton(redraw) {
  const sh = DOC.querySelector('.hub-sheet'); if (!sh || DOC.querySelector('.fk-lab')) return;
  const b = DOC.createElement('button'); b.type = 'button'; b.className = 'fk-lab'; b.textContent = 'Labels'; b.setAttribute('aria-pressed', 'false');
  b.addEventListener('click', () => { allTags = !allTags; b.setAttribute('aria-pressed', String(allTags)); if (redraw) redraw(); });
  sh.appendChild(b);
}

/** the longer line that used to sit under the title: kept, with the other words behind More (hubs.js folds the sheet) */
export function sheet(full) {
  DOC.body.classList.add('fk'); const cap = DOC.querySelector('.hub-card .hub-cap'); if (!cap || !full || DOC.querySelector('.fk-full')) return;
  const p = DOC.createElement('p'); p.className = 'fk-full'; p.textContent = full; cap.before(p);
}
export { H, THREE };
