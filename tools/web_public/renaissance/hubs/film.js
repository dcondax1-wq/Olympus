/* Film kit for the hubs terrain, vol, calendar, brain and liquidity (team wave 12-25, lane t-hubs-a). Two jobs:
 *   1. the look: one lighting model for all five (studio light + film tone curve in GLSL), and lines with a real width: a WebGL line is
 *      one device pixel, a third of a point on a 3x phone, so every line here is a strip with soft edges.
 *   2. the page: the 3D view first. On a phone the sheet opens folded to the title, the number, one plain sentence and the slider; 'More'
 *      (or a swipe up) opens the rest: the Scout line, freshness, how right, every number. A 'Labels' button shows all 3D labels.
 * No data is read here. No URL text, no unseeded random. */
import { H, THREE } from './hubs.js?v=7';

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
  float key = smoothstep(.62 - w, .62 + w, dot(d, normalize(vec3(-.55,.72,.42))));
  float strip = smoothstep(.10 + w, .02, abs(dot(d, normalize(vec3(.82,.12,-.56))) - .72)) * smoothstep(-.3, .5, d.y);
  float back = smoothstep(.75 - w, .8 + w, dot(d, normalize(vec3(.25,.35,-.9))));
  vec3 c = mix(vec3(.004), tint * .10, smoothstep(-.4, .9, d.y));
  return c + vec3(1.,.98,.95) * key * 1.5 / (1. + rough * 2.) + mix(tint, vec3(1.), .4) * (strip * 1.1 + back * .7) / (1. + rough * 2.);
}
/* linear light -> screen: ACES curve, display gamma, one step of dither (no bands in the dark) */
vec3 film(vec3 x){ x *= .85; x = clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14), 0., 1.); x = pow(x, vec3(.4545)); return x + (h21(gl_FragCoord.xy) - .5) / 255.; }
`;
/** draw a picture once into a texture: what never changes is not worked out again for every pixel of every frame */
export function bake(r, size, frag, o = {}) {
  const wrap = o.repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  const rt = new THREE.WebGLRenderTarget(size, size, { type: o.half ? THREE.HalfFloatType : THREE.UnsignedByteType, depthBuffer: false, wrapS: wrap, wrapT: wrap, magFilter: THREE.LinearFilter, minFilter: o.half ? THREE.LinearMipmapNearestFilter : THREE.LinearMipmapLinearFilter, generateMipmaps: true });
  const m = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, blending: THREE.NoBlending, uniforms: o.uniforms || {}, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: GLSL + 'varying vec2 vUv;\n' + frag });
  const g = new THREE.PlaneGeometry(2, 2), s = new THREE.Scene(), q = new THREE.Mesh(g, m), was = r.getRenderTarget(); q.frustumCulled = false; s.add(q);
  r.setRenderTarget(rt); r.render(s, new THREE.Camera()); r.setRenderTarget(was); g.dispose(); m.dispose(); return rt.texture;
}
/** seamless noise, 8 cells to a tile: r = soft noise (0..0.94), gb = its slope per cell, a = folded light threads. NOISE reads it: nt(p), p in cells */
export const NOISE = 'uniform sampler2D uNt; vec4 nt(vec2 p){ return texture2D(uNt, p * .125); }\n';
export const noiseTile = (r) => bake(r, 1024, `
  float np(vec2 x, float n, float s){ vec2 i = floor(x), f = fract(x); f = f*f*f*(f*(f*6.-15.)+10.); vec2 a = mod(i, n) + s, b = mod(i + 1., n) + s; return mix(mix(h21(a), h21(vec2(b.x, a.y)), f.x), mix(h21(vec2(a.x, b.y)), h21(b), f.x), f.y); }
  float fp(vec2 p){ float a = .5, s = 0., n = 8.; for (int i = 0; i < 4; i++) { s += a * np(p, n, float(i) * 71. + 3.); p *= 2.; n *= 2.; a *= .5; } return s; }
  void main(){ vec2 p = vUv * 8.; float e = .02, h = fp(p); float c = (1. - abs(2. * np(p, 8., 401.) - 1.)) * (1. - abs(2. * np(p * 2., 16., 503.) - 1.));
    gl_FragColor = vec4(h, (fp(p + vec2(e, 0.)) - h) / e, (fp(p + vec2(0., e)) - h) / e, c * c * c); }`, { repeat: true, half: true });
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
        vec3 L = normalize(vec3(-.55,.72,.42)), h = normalize(L + V); float a = uR * uR + .002, nh = max(dot(n, h), 0.), q = nh*nh*(a*a-1.)+1.;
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
      void main(){ float a = smoothstep(vH, vH - 1.2, abs(vS)) * uA; if (uDash > 0.) a *= smoothstep(.0, .08, fract(vL / uDash) - .45); if (a < .003) discard; gl_FragColor = vec4(vC${o.solid ? '' : ' * a'}, a); }` });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false;
  return { mesh, m, g, set opacity(v) { m.uniforms.uA.value = v; mesh.visible = v > 0.002; }, get opacity() { return m.uniforms.uA.value; }, count(k) { g.instanceCount = Math.max(0, Math.min(n, k)); } };
}
/** a path of points (flat xyz) -> segments for lines() */
export function segs(p, close) { const n = p.length / 3, k = close ? n : n - 1, s = new Float32Array(k * 6); for (let i = 0; i < k; i++) { const j = (i + 1) % n; s.set([p[3 * i], p[3 * i + 1], p[3 * i + 2], p[3 * j], p[3 * j + 1], p[3 * j + 2]], 6 * i); } return s; }

/* ---- the page ---- */
const phoneW = () => innerWidth < 900;
let peekTop = 0, built = false, resort = null;      // built: the scene has put its slider in front of the stats, so they may move too
/** the free picture area on a phone: from under the top bar to the top of the folded sheet */
function area() {
  const c = DOC.querySelector('.hub-card'), h = innerHeight || 1, y0 = 64;
  if (c && c.classList.contains('is-peek')) peekTop = c.getBoundingClientRect().top;
  const y1 = Math.max(y0 + 160, (peekTop || h * 0.66) - 8);
  return { h, y0, y1 };
}
/** frame an object of half width hw and half height hh (world units, as seen) into the free area */
function framing(built, dist, hw, hh) {
  const cam = built.camera, tv = Math.tan((cam.fov * Math.PI) / 360);
  built.fit = (a) => {
    if (!phoneW()) return Math.max(hh / (tv * 0.84), hw / (tv * a * 0.92 * (1 - side() / innerWidth))) / dist;
    const r = area(); return Math.max(hh / (tv * ((r.y1 - r.y0) / r.h)), hw / (tv * a * 0.95)) / dist;
  };
  /* a wide screen: the sheet stands on the left, so the picture is centred in the free part beside it */
  const side = () => { const e = DOC.querySelector('.hub-card'); return e ? Math.min(innerWidth * 0.6, e.getBoundingClientRect().right) : 0; };
  const clear = cam.clearViewOffset.bind(cam); cam.clearViewOffset = () => { if (phoneW()) clear(); else cam.setViewOffset(innerWidth, innerHeight, -side() / 2, 0, innerWidth, innerHeight); };
  let lh = 0, lw = 0, fk = 1; const f0 = built.fit; built.fit = (a) => { if (lw !== innerWidth || lh !== innerHeight || built.refit) { lw = innerWidth; lh = innerHeight; built.refit = false; fk = f0(a); } return fk; };
  built.shift = () => { built.refit = true; if (!phoneW()) return 0; const r = area(); return Math.max(-0.1, Math.min(0.3, 0.5 - (r.y0 + r.y1) / 2 / r.h)); };
}

let allTags = false;
export const labelsOn = () => allTags;
/** wrap a scene's return value: sharp-line viewport, framing, and the calm label set (g.key shows always, the rest with 'Labels') */
export function filmed(B, o) {
  built = true; if (resort) resort();
  return wrap(B, o);
}
function wrap(built, o) {
  if (o.hw) framing(built, o.dist, o.hw, o.hh);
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

/** fold the sheet; full = the longer line that used to sit under the title (kept, inside 'More') */
export function sheet(full) {
  const c = DOC.querySelector('.hub-card'); if (!c || c.querySelector('.fk-more')) return;
  const row = c.querySelector('.hub-row'), nav = c.querySelector('.hub-nav');
  const head = DOC.createElement('button'); head.type = 'button'; head.className = 'fk-open'; head.setAttribute('aria-expanded', 'false');
  head.innerHTML = '<span>More</span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg>';
  const more = DOC.createElement('div'); more.className = 'fk-more'; more.id = 'fkMore'; head.setAttribute('aria-controls', 'fkMore');
  if (full) { const p = DOC.createElement('p'); p.className = 'fk-full'; p.textContent = full; more.appendChild(p); }
  c.insertBefore(more, nav); nav.insertBefore(head, nav.lastElementChild); const dots = nav.querySelector('.hub-dots'); if (dots) dots.hidden = true;
  /* everything but the title, the sentence, the slider and the hub arrows lives in 'More', also what arrives later (Scout, freshness) */
  const keep = (e) => (!built && e.classList.contains('hub-stats')) || e === row || e === nav || e === more || e.classList.contains('hub-one') || e.classList.contains('hub-scrub');
  const sort = () => {
    for (const e of [...c.children]) if (!keep(e)) more.appendChild(e);
    const s = DOC.querySelector('body > a.hub-scout'); if (s) more.appendChild(s);
    const one = c.querySelector(':scope > .hub-one'), scr = c.querySelector(':scope > .hub-scrub');
    if (one && one.previousElementSibling !== row) c.insertBefore(one, row.nextSibling);
    if (scr && scr.nextElementSibling !== more) c.insertBefore(scr, more);
    DOC.body.classList.remove('has-scout');
  };
  const set = (open) => {
    const peek = phoneW() && !open; c.classList.toggle('is-peek', peek); more.inert = peek; head.setAttribute('aria-expanded', String(!peek));
    head.querySelector('span').textContent = peek ? 'More' : 'Less'; if (peek) c.scrollTop = 0; DOC.body.classList.toggle('fk-isopen', !peek && phoneW());
  };
  let ph = phoneW();
  head.addEventListener('click', () => set(c.classList.contains('is-peek')));
  addEventListener('resize', () => { if (ph !== phoneW()) { ph = phoneW(); set(false); } });
  /* a swipe on the title row: up opens, down folds */
  let y = null; row.addEventListener('pointerdown', (e) => { y = e.clientY; try { row.setPointerCapture(e.pointerId); } catch (x) { /* the swipe still works inside the row */ } }); row.addEventListener('pointerup', (e) => { if (y != null && Math.abs(e.clientY - y) > 24) set(e.clientY < y); y = null; }); row.addEventListener('pointercancel', () => { y = null; });
  row.style.touchAction = 'none';
  resort = sort; sort(); set(false); setTimeout(() => { built = true; sort(); }, 5000); DOC.body.classList.add('fk');
  let tick = 0; const again = () => { clearTimeout(tick); tick = setTimeout(() => dispatchEvent(new Event('resize')), 60); };
  new MutationObserver(() => { sort(); again(); }).observe(c, { childList: true });
  new MutationObserver(sort).observe(DOC.body, { childList: true });
  if (DOC.fonts && DOC.fonts.ready) DOC.fonts.ready.then(again);
}
export { H, THREE };
