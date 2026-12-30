/* Trading intros kit (day-1217-intro-trading): the shared player for the three Trading intro examples (trading-a/b/c.html).
 * Owner 12-17: "we need a really well made one for planner, Jarvis, and trading" + "look real, how it's moving", "taking up the whole screen".
 * One full-screen three.js renderer (EffectComposer + UnrealBloom, MSAA when the GPU can), played OVER renaissance/trading.html in a frame.
 *
 * A scene module calls run({ id, dur, build }). build(ctx) returns { scene, camera, bloom?, update(t), dispose? } and draws REAL data only:
 *   ctx.D.nq1 / nq5 / es5 (nq/dataroom.json rows {t,o,h,l,c,v}), ctx.D.sessions, ctx.D.asof; ctx.L = the PC's live numbers through
 *   ren-live.js (1.2 s timeout): { price, armed:{n,of}, bots:[{name,on,armed,trade,profit,goal,room}] } or null. Missing = shown as nothing.
 * Visuals never call Math.random / Date.now / performance.now: H.rng(seed) and the t they get, so every frame is reproducible.
 * Timeline: 0..dur. The kit owns the last OUT seconds (the hand-off): light theme first fades through the page colour, then the whole
 *   document dissolves (transparent behind, so a transparent frame shows the page itself), then {dr:'intro-done', id} goes to the parent.
 * Modes: framed (parent gets intro-start on the first drawn frame, intro-done at the end / on a skip), standalone (a Play again button),
 *   ?rec=1 film (no rAF; window.F(t) renders exactly t; window.READY when data + scene + fonts are up), ?theme=light|dark, ?tier=lite.
 * Safety: reduced motion, no WebGL, no bars, or no first frame within 3 s -> intro-done at once.
 * Skip (owner 2026-12-18: "don't have the tap to skip showing ... if I tap 3 times then it skips with no message on the screen"): nothing
 *   on screen says skip; three quick taps (each within 450 ms of the last, all inside 1 s) end it silently, one or two do nothing; Esc too.
 * Perf (12-18, owner: "a little laggy, quality could be better"): the clock starts only after a warm-up frame (every shader compiled,
 *   every texture and render target made, so the film never jumps at its start), and the tier is picked there, once, from a timed frame
 *   (full: dpr 2 + MSAA; lite: dpr 1.5; lite 2: dpr 1 for a very slow GPU). A steady 30 fps screen (Low Power Mode) keeps the full tier.
 *   Framed over a page that runs ren-live.js, the page's own live numbers are used (never a second load in here).
 */
import * as THREE from '../../jarvis/three.module.min.js';
import { EffectComposer } from '../../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../../olympus/three-addons/RenderPass.js';
import { UnrealBloomPass } from '../../olympus/three-addons/UnrealBloomPass.js';
export { THREE };

const W = window, DOC = document;
export const Q = new URLSearchParams(location.search);
export const REC = Q.has('rec');
export const THEME = Q.get('theme') === 'light' ? 'light' : 'dark';
const PARENT_BG = (() => {   // framed over the page: end on the page's own colour, read from it (same origin), so the last frame equals the page
  try { if (!(W.parent && W.parent !== W)) return null; const c = getComputedStyle(W.parent.document.body).backgroundColor;
    const m = /rgba?\((\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,\s/]+([\d.]+))?\)/.exec(c || ''); if (!m || (m[4] !== undefined && +m[4] < 0.99)) return null;
    return '#' + [m[1], m[2], m[3]].map((v) => ('0' + (+v).toString(16)).slice(-2)).join(''); } catch (e) { return null; }
})();
export const PAGE_BG = PARENT_BG || (THEME === 'light' ? '#f4f5f7' : '#0f1012');   // else trading.html's own background (twowords.css), and its light twin
const FRAMED = W.parent && W.parent !== W;
export const OUT = 0.32;                                              // the dissolve (s)
const VEIL = 0.36;                                                    // light theme: fade through the page colour first (s)

/* ------------------------------------------------------------------ helpers */
export const H = {
  clamp: (x, a, b) => Math.max(a, Math.min(b, x)),
  lerp: (a, b, k) => a + (b - a) * k,
  k: (t, a, b) => Math.max(0, Math.min(1, (t - a) / (b - a))),
  smooth: (e0, e1, x) => { const k = Math.max(0, Math.min(1, (x - e0) / (e1 - e0))); return k * k * (3 - 2 * k); },
  easeOut: (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 3),
  easeOut5: (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 5),
  easeIn: (k) => Math.pow(Math.max(0, Math.min(1, k)), 3),
  easeInOut: (k) => { k = Math.max(0, Math.min(1, k)); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; },
  rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; },
  px0: (x) => (x == null || !isFinite(x) ? '' : 'NQ ' + (+x).toLocaleString('en-US', { maximumFractionDigits: 0 })),   // the Trading page's own header text
  pts: (x) => (x == null || !isFinite(x) ? '' : (+x).toLocaleString('en-US', { maximumFractionDigits: 2 })),
  et(t, o) { try { return new Date(t * 1000).toLocaleString('en-US', Object.assign({ timeZone: 'America/New_York' }, o || { hour: 'numeric', minute: '2-digit' })); } catch (e) { return ''; } },
};
let _glow = null;
H.glowTex = () => {
  if (_glow) return _glow;
  const c = DOC.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.12, 'rgba(255,255,255,.8)'); r.addColorStop(0.35, 'rgba(255,255,255,.18)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  _glow = new THREE.CanvasTexture(c); _glow.colorSpace = THREE.SRGBColorSpace; return _glow;
};
/** an additive glow sprite (world size s) */
H.sprite = (color, s = 1, opacity = 1) => {
  const m = new THREE.SpriteMaterial({ map: H.glowTex(), color, transparent: true, opacity, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending });
  const sp = new THREE.Sprite(m); sp.scale.set(s, s, 1); return sp;
};
/** soft additive points; pos Float32Array xyz, col Float32Array rgb, size px Float32Array; material.uniforms.uOpacity / uPx */
H.points = (pos, col, size) => {
  const g = new THREE.BufferGeometry(), n = pos.length / 3;
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aSize', new THREE.BufferAttribute(size instanceof Float32Array ? size : new Float32Array(n).fill(size || 2), 1));
  const m = new THREE.ShaderMaterial({
    uniforms: { uOpacity: { value: 1 }, uPx: { value: S.dpr }, uTex: { value: H.glowTex() } },
    vertexShader: `attribute float aSize; varying vec3 vC; uniform float uPx;
      void main(){ vC = color; vec4 mv = modelViewMatrix * vec4(position,1.); gl_Position = projectionMatrix * mv; gl_PointSize = max(1., aSize * uPx * 30. / max(1., -mv.z)); }`,
    fragmentShader: `uniform float uOpacity; uniform sampler2D uTex; varying vec3 vC;
      void main(){ float a = texture2D(uTex, gl_PointCoord).a * uOpacity; gl_FragColor = vec4(vC * a, a); }`,
    vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  S.px.add(m); const p = new THREE.Points(g, m); p.frustumCulled = false; return p;
};

/** a polyline with a constant width in screen px (any camera distance), drawn on by uniforms:
 *  uReveal 0..1 (along the line), uHead (length of the bright head, 0 = none), uW (px), uOpacity, uColor (HDR ok), uHeadColor.
 *  opts.fade(k) -> 0..1 alpha along the line. */
H.line = (pts, opts = {}) => {
  const n = pts.length, pos = new Float32Array(n * 2 * 3), prv = new Float32Array(n * 2 * 3), nxt = new Float32Array(n * 2 * 3), side = new Float32Array(n * 2), kk = new Float32Array(n * 2), al = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], p = pts[i], b = pts[Math.min(n - 1, i + 1)], k = i / (n - 1), f = opts.fade ? opts.fade(k) : 1;
    for (let s = 0; s < 2; s++) {
      const j = i * 2 + s;
      pos[j * 3] = p.x; pos[j * 3 + 1] = p.y; pos[j * 3 + 2] = p.z;
      prv[j * 3] = a.x; prv[j * 3 + 1] = a.y; prv[j * 3 + 2] = a.z;
      nxt[j * 3] = b.x; nxt[j * 3 + 1] = b.y; nxt[j * 3 + 2] = b.z;
      side[j] = s ? 1 : -1; kk[j] = k; al[j] = f;
    }
  }
  const idx = []; for (let i = 0; i < n - 1; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aPrev', new THREE.BufferAttribute(prv, 3)); g.setAttribute('aNext', new THREE.BufferAttribute(nxt, 3));
  g.setAttribute('aSide', new THREE.BufferAttribute(side, 1)); g.setAttribute('aK', new THREE.BufferAttribute(kk, 1)); g.setAttribute('aA', new THREE.BufferAttribute(al, 1)); g.setIndex(idx);
  const m = new THREE.ShaderMaterial({
    uniforms: { uReveal: { value: 1 }, uHead: { value: opts.head || 0 }, uW: { value: opts.width || 2 }, uOpacity: { value: 1 }, uRes: { value: new THREE.Vector2(S.w, S.h) },
      uColor: { value: new THREE.Color(opts.color == null ? 0xffffff : opts.color).multiplyScalar(opts.gain || 1) }, uHeadColor: { value: new THREE.Color(opts.headColor == null ? 0xffffff : opts.headColor).multiplyScalar(opts.headGain || 3) } },
    vertexShader: `attribute vec3 aPrev; attribute vec3 aNext; attribute float aSide; attribute float aK; attribute float aA; uniform vec2 uRes; uniform float uW;
      varying float vK; varying float vS; varying float vA;
      void main(){ vK = aK; vS = aSide; vA = aA; mat4 pm = projectionMatrix * modelViewMatrix;
        vec4 c = pm * vec4(position,1.), p = pm * vec4(aPrev,1.), n = pm * vec4(aNext,1.);
        vec2 a = uRes * (c.xy / c.w), pp = uRes * (p.xy / p.w), nn = uRes * (n.xy / n.w);
        vec2 dd = nn - pp; if (dot(dd, dd) < 1e-8) dd = vec2(1., 0.); vec2 d = normalize(dd);   /* prev -> next: steady on zigzags */
        vec2 nrm = vec2(-d.y, d.x); c.xy += nrm * aSide * uW / uRes * c.w; gl_Position = c; }`,
    fragmentShader: `uniform float uReveal; uniform float uHead; uniform float uOpacity; uniform vec3 uColor; uniform vec3 uHeadColor; varying float vK; varying float vS; varying float vA;
      void main(){ if (vK > uReveal) discard; float edge = 1. - smoothstep(.35, 1., abs(vS));
        float h = uHead > 0. ? smoothstep(uReveal - uHead, uReveal, vK) : 0.;
        vec3 col = mix(uColor, uHeadColor, h); float a = edge * uOpacity * vA; gl_FragColor = vec4(col * a, a); }`,
    transparent: true, depthWrite: false, depthTest: opts.depthTest !== false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  });
  S.lines.add(m);
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; return mesh;
};

/* ------------------------------------------------------------------ data */
const ROOT = new URL('../../', import.meta.url).href;   // tools/web_public/
async function getJSON(path, ms) {
  /* the intro document starts this fetch in its <head> (window.__introGet), so the bars come in while the modules load */
  try {
    const pre = W.__introGet && W.__introGet[path];
    if (pre) { delete W.__introGet[path]; const j = await Promise.race([pre, new Promise((r) => setTimeout(() => r(null), ms))]); if (j) return j; }
  } catch (e) { /* fetched here instead */ }
  try {
    const c = new AbortController(), tm = setTimeout(() => c.abort(), ms);
    const r = await fetch(ROOT + path + '?m=' + Math.floor(Date.now() / 300000), { signal: c.signal });
    clearTimeout(tm); return r.ok ? await r.json() : null;
  } catch (e) { return null; }
}
const rows = (b) => (!b || !b.t ? [] : b.t.map((t, i) => ({ t, o: b.o[i], h: b.h[i], l: b.l[i], c: b.c[i], v: b.v[i] })));
/* the hidden paper bot: never shown. The site's own filters decide (window.OLY_HIDDEN when a page set it, else the Data room's one hide
   filter), so this file never names it (the public-site hide test) */
let roomHidden = null;
const hidden = (k) => { const s = String(k == null ? '' : k); try { if (W.OLY_HIDDEN && typeof W.OLY_HIDDEN.has === 'function' && W.OLY_HIDDEN.has(s)) return true; } catch (e) { /* */ }
  return /paper/i.test(s) || (roomHidden ? roomHidden(s) : false); };

/** the PC's live numbers (ren-live.js), never longer than 1.2 s; null when it is not there in time */
async function live() {
  try {
    const drP = import('../dataroom/core.js?v=13').catch(() => null);
    /* framed over a page that runs ren-live.js (its window.REN, same origin): its own numbers, the very ones the page under the intro
       shows, at once when it has them, else as soon as it does (<= 1.2 s). Never a second load in here: importing ren-live.js in the frame
       started the whole load again (home, the PC report, bars, the kept copy written to storage) while the film played. */
    let pageRuns = false; try { pageRuns = FRAMED && !!(W.parent.REN || W.parent.document.querySelector('script[src*="ren-live"]')); } catch (e) { /* other origin */ }
    let src = null, m = null;
    if (pageRuns) {
      const lastOf = () => { try { return W.parent.REN ? W.parent.REN.last : null; } catch (e) { return null; } };   // once its module is in
      const full = () => { const L0 = lastOf(); return L0 && L0.m && L0.raw && L0.raw.lite ? L0 : null; };
      const L0 = full() || await new Promise((res) => { let n = 0; const tick = () => { const v = full(); if (v || ++n > 24) res(v); else setTimeout(tick, 50); }; tick(); });
      const L1 = lastOf(), P = L0 || (L1 && L1.m && L1.raw ? L1 : null);   // no PC report in time: the page's numbers without it
      if (P) { src = P.raw; m = P.m; }
    } else {
      const R = await import('../ren-live.js?v=d21');
      let early = null;
      const raw = await Promise.race([R.load((e) => { early = e; }), new Promise((r) => setTimeout(() => r(null), 1200))]);
      src = raw || early; if (src) m = R.model(src, Date.now() / 1000);
    }
    const DR = await drP;
    if (DR && DR.H && DR.H.hidden) roomHidden = DR.H.hidden;
    if (!src || !m) return null;
    const lite = src.lite || {};
    const ar = lite.ar && typeof lite.ar === 'object' ? lite.ar : {};
    const mf = lite.mf && Array.isArray(lite.mf.a) ? lite.mf.a : [];
    const botName = (W.OLYMPUS_NAMES && W.OLYMPUS_NAMES.bot) || 'Zlarior';
    const bots = [];
    for (const id of Object.keys(ar)) {
      if (hidden(id) || !Array.isArray(ar[id])) continue;
      const f = mf.find((a) => a && String(a.id) === id || (id === 'lit' && a && a.id === 'mffu50k_eval'));
      if (f && (hidden(f.nm) || hidden(f.id))) continue;
      const acc = (m.accounts || []).find((a) => a.id === id) || null;
      const eq = f && Array.isArray(f.eq) ? f.eq.map(Number).filter(isFinite) : [];
      const name = id === 'lit' ? `${botName} 50K` : id === 'atlas' ? 'ATLAS funded' : f && f.nm ? String(f.nm).replace(/^Zlarior\b/, botName).slice(0, 24) : null;
      if (!name) continue;                                             // never an account id on screen
      const funded = id === 'atlas', big = /50k/i.test(name), profit = acc && acc.profit != null ? acc.profit : eq.length ? eq[eq.length - 1] : null;
      const card = m.cards && m.cards[id];
      bots.push({ id, name, on: !!ar[id][0], armed: !!(ar[id][0] && ar[id][1]), trade: !!(card && card.position), profit,
        goal: acc && acc.goal ? acc.goal : funded ? 1350 : big ? 3000 : 1500, room: acc ? acc.room : null, funded });
    }
    const RANK = (b) => (b.id === 'lit' ? 0 : b.id === 'atlas' ? 1 : 2);
    bots.sort((a, b) => RANK(a) - RANK(b));
    const on = bots.filter((b) => b.on).length, armed = bots.filter((b) => b.armed).length;
    return { price: m.nq && m.nq.price != null ? m.nq.price : null, state: m.pc ? m.pc.state : '', armed: bots.length ? { n: armed, of: on } : null, bots };
  } catch (e) { return null; }
}

export const D = { ok: false };
async function loadData(needLive) {
  const [room, L] = await Promise.all([getJSON('nq/dataroom.json', 6000), needLive === false ? null : live()]);
  if (!room) return D;
  Object.assign(D, { ok: true, nq1: rows(room.nq1), nq5: rows(room.nq5), es5: rows(room.es5), sessions: room.sessions || [], asof: room.asof_et || '', asofT: room.asof_t, last: room.last });
  D.L = L;
  D.price = L && L.price != null ? L.price : null;                    // the shown price: the live one only (the bars' contract month can differ)
  D.ok = D.nq1.length > 100;
  return D;
}

/* ------------------------------------------------------------------ player */
/* the tiers: 0 full (dpr <= 2 + MSAA), 1 lite (dpr <= 1.5, no MSAA, smaller bloom), 2 lite 2 (dpr 1, quarter bloom: software GL) */
const TIER_DPR = [2, 1.5, 1], TIER_BLOOM = [0.5, 0.35, 0.25];
const S = { dpr: 1, w: 1, h: 1, tier: Q.get('tier') === 'lite2' ? 2 : Q.get('tier') === 'lite' ? 1 : 0, get lite() { return this.tier > 0; },
  px: new Set(), lines: new Set(), msaa: 0 };
let say = () => {};

function css() {
  const st = DOC.createElement('style');
  st.textContent = `
  html, body { margin: 0; height: 100%; overflow: hidden; background: ${FRAMED && !REC ? 'transparent' : PAGE_BG}; }
  body { font-family: Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: #f4f2f8; -webkit-tap-highlight-color: transparent; -webkit-user-select: none; user-select: none; }
  #ti { position: fixed; inset: 0; width: 100vw; height: 100vh; height: 100dvh; background: #000; transition: opacity .25s ease-out; touch-action: manipulation; }
  #ti canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  #ti-ov { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
  #ti-ov .tx { position: absolute; left: 0; top: 0; white-space: nowrap; will-change: transform, opacity; opacity: 0; }
  #ti-veil { position: absolute; inset: 0; background: ${PAGE_BG}; opacity: 0; pointer-events: none; }
  .ti-btn { position: fixed; left: 50%; bottom: calc(env(safe-area-inset-bottom, 0px) + 22px); transform: translateX(-50%); min-width: 88px; min-height: 44px;
    padding: 0 22px; border-radius: 22px; border: 1px solid rgba(255,255,255,.28); background: rgba(10,10,12,.62); color: #f4f2f8; font: 500 15px/44px Inter, system-ui, sans-serif;
    letter-spacing: .01em; -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); cursor: pointer; z-index: 5; }
  .ti-btn:focus-visible { outline: 2px solid #f4f2f8; outline-offset: 3px; }
  .ti-btn[hidden] { display: none; }
  html.ti-rec .ti-btn { display: none; }`;
  DOC.head.appendChild(st);
}

function mkRenderer(canvas) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: REC });
  r.setClearColor(0x000000, 1); r.outputColorSpace = THREE.SRGBColorSpace;
  try { if (r.capabilities.isWebGL2) { const gl = r.getContext(), s = gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES); S.msaa = s && s.length ? Math.min(4, Math.max(...s)) : 0; } } catch (e) { S.msaa = 0; }
  const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: S.lite ? 0 : S.msaa });
  const composer = new EffectComposer(r, rt), rp = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera());
  composer.addPass(rp);
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 1, 0.6, 0.1);
  const ss = bloom.setSize.bind(bloom);
  bloom.setSize = (w, h) => { const k = TIER_BLOOM[S.tier] || 0.25; ss(Math.max(4, Math.round(w * k)), Math.max(4, Math.round(h * k))); };
  composer.addPass(bloom);
  Object.assign(S, { renderer: r, composer, rp, bloom });
}
function resize() {
  S.w = Math.max(1, innerWidth); S.h = Math.max(1, innerHeight);
  S.dpr = REC ? Math.min(2, W.devicePixelRatio || 1) : Math.min(W.devicePixelRatio || 1, TIER_DPR[S.tier] || 1);
  S.renderer.setPixelRatio(S.dpr); S.renderer.setSize(S.w, S.h, false);
  const px = S.w * S.h * S.dpr * S.dpr, n = S.lite || px > 4.2e6 ? 0 : px > 2.4e6 ? Math.min(2, S.msaa) : S.msaa;
  for (const t of [S.composer.renderTarget1, S.composer.renderTarget2]) if (t.samples !== n) { t.samples = n; t.dispose(); }
  S.composer.setPixelRatio(S.dpr); S.composer.setSize(S.w, S.h);
  for (const m of S.px) m.uniforms.uPx.value = S.dpr;
  for (const m of S.lines) m.uniforms.uRes.value.set(S.w, S.h);
  if (S.b) { if (S.b.camera.isPerspectiveCamera) { S.b.camera.aspect = S.w / S.h; S.b.camera.updateProjectionMatrix(); } if (S.b.resize) S.b.resize(S.w, S.h); }
}

/** ctx.tx(cls, text, style): a DOM line in the overlay (Inter); returns the element. Scenes move it with ctx.put(el, x, y, opacity, scale). */
function ctxOf() {
  const ov = DOC.getElementById('ti-ov');
  const v = new THREE.Vector3();
  return {
    THREE, H, D, L: D.L, lite: S.lite, theme: THEME, get w() { return S.w; }, get h() { return S.h; }, renderer: S.renderer,
    /** the page's content column (trading.html: 24 px sides, 552 px max) */
    col() { const cw = Math.min(S.w - 48, 552); return { x: (S.w - cw) / 2, w: cw }; },
    tx(text, style) { const e = DOC.createElement('div'); e.className = 'tx'; e.textContent = text; if (style) e.style.cssText += style; ov.appendChild(e); return e; },
    put(e, x, y, o, s, ax = 0, ay = 0) {
      /* only what changed is written (every line is placed every frame; most sit still or hidden): fewer style recalcs per frame */
      const v = Math.max(0, Math.min(1, o)), op = v < 0.001 ? '0' : v > 0.999 ? '1' : v.toFixed(3);
      if (e._op !== op) { e._op = op; e.style.opacity = op; }
      if (op === '0' && e._tf) return;                                 // hidden: placed again when it shows
      const tf = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0) translate(${-ax * 100}%, ${-ay * 100}%) scale(${(s == null ? 1 : s).toFixed(4)})`;
      if (e._tf !== tf) { e._tf = tf; e.style.transform = tf; }
    },
    /** world point -> screen px with the scene camera */
    project(p, cam) { v.copy(p).project(cam); return { x: (v.x + 1) / 2 * S.w, y: (1 - v.y) / 2 * S.h, z: v.z }; },
    /** the light theme's veil at t (0..1; always 0 dark): a scene that lands in the page's colours brings them up with it */
    veil,
  };
}
const veil = (t) => (THEME === 'light' ? H.easeInOut(H.k(t, S.dur - OUT - VEIL, S.dur - OUT)) : 0);

let finished = false, endT = 0;
/* three quick taps skip (owner 12-18): each within 450 ms of the last, all inside 1 s; a second finger of the same touch is not a tap */
let taps = [];
function tap3(e) {
  if (e && e.isPrimary === false) return false;
  const n = (e && e.timeStamp) || performance.now();
  if (taps.length && n - taps[taps.length - 1] > 450) taps = [];
  taps.push(n);
  while (n - taps[0] > 1000) taps.shift();
  if (taps.length < 3) return false;
  taps = []; return true;
}
function render(t) {
  const b = S.b, dur = S.dur;
  try { b.update(Math.min(t, dur)); } catch (e) { if (!S.err) { S.err = 1; console.error('intro: update failed', e); } }
  const bl = b.bloom || {};
  S.bloom.strength = (bl.strength == null ? 1 : bl.strength) * (S.lite ? 0.8 : 1);
  S.bloom.radius = bl.radius == null ? 0.6 : bl.radius; S.bloom.threshold = bl.threshold == null ? 0.1 : bl.threshold;
  S.rp.scene = b.scene; S.rp.camera = b.camera;
  S.composer.render(1 / 60);
  /* the hand-off: light theme fades through the page colour, then the document dissolves */
  const vk = veil(t);
  setOp(S.veil, vk ? vk.toFixed(3) : '0');
  const o = 1 - H.easeInOut(H.k(t, dur - OUT, dur));
  setOp(S.root, o.toFixed(3));
}
function setOp(e, v) { if (e._op !== v) { e._op = v; e.style.opacity = v; } }

/* ------------------------------------------------------------------ warm-up + tier (perf, 12-18)
   The film's first frame, drawn before the clock starts: every program links, every texture uploads and every render target is made
   here (a phone spends 0.1-0.5 s on that; it used to happen on the first frame of the moving film, which then jumped ahead). One more
   frame is timed with a GPU sync and picks the tier once: <= 12 ms full, <= 30 ms lite (dpr 1.5), slower lite 2 (dpr 1). */
const PX1 = new Uint8Array(4);
function gsync() { const gl = S.renderer.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, PX1); }
function warm() {
  render(0); gsync();
  if (S.tier >= 2 || Q.has('tier')) return;
  const a = performance.now(); render(0); gsync(); const ms = performance.now() - a;
  const k = ms <= 12 ? 0 : ms <= 30 ? 1 : 2;
  S.warmMs = Math.round(ms);
  if (k > S.tier) { S.tier = k; resize(); render(0); gsync(); }       // the new targets are made now too, not on the first moving frame
}

function cleanup() {
  try { if (S.b && S.b.dispose) S.b.dispose(); } catch (e) { /* */ }
  try {
    if (S.b) S.b.scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => { if (m.map && m.map !== _glow) m.map.dispose(); m.dispose(); }); });
    if (_glow) { _glow.dispose(); _glow = null; }
    S.composer.renderTarget1.dispose(); S.composer.renderTarget2.dispose(); S.bloom.dispose && S.bloom.dispose(); S.renderer.dispose();
  } catch (e) { /* */ }
}

function done(why) {
  if (finished) return; finished = true;
  say('intro-done');
  if (FRAMED) { setTimeout(cleanup, 600); return; }
  /* standalone: Play again */
  const again = DOC.getElementById('ti-again');
  if (again && !REC) { again.hidden = false; again.focus({ preventScroll: true }); }
}

export async function run(def) {
  S.dur = def.dur; css();
  const id = def.id;
  say = (m) => { if (FRAMED) try { W.parent.postMessage(m === 'intro-done' ? { dr: m, id } : { dr: m }, location.origin); } catch (e) { /* */ } };
  const root = DOC.createElement('div'); root.id = 'ti'; root.setAttribute('aria-hidden', 'true');
  /* def.veilUnder: the light veil goes under the words, so a scene that lands its words on the page's own (in the page's colours) keeps
     them through the veil and the dissolve is a match (trading-c); else the veil covers everything */
  root.innerHTML = def.veilUnder ? '<canvas></canvas><div id="ti-veil"></div><div id="ti-ov"></div>' : '<canvas></canvas><div id="ti-ov"></div><div id="ti-veil"></div>';
  DOC.body.appendChild(root); S.root = root; S.veil = root.querySelector('#ti-veil');
  const again = DOC.createElement('button'); again.type = 'button'; again.className = 'ti-btn'; again.id = 'ti-again'; again.textContent = 'Play again'; again.hidden = true;
  DOC.body.append(again);
  if (REC) DOC.documentElement.classList.add('ti-rec');

  const rm = W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (rm && !REC) { root.style.display = 'none'; done('reduced motion'); return; }

  const safety = REC ? 0 : setTimeout(() => { if (!S.t0) done('no first frame'); }, 3000);
  try { mkRenderer(root.querySelector('canvas')); } catch (e) { console.warn('intro: no WebGL'); done('no webgl'); return; }
  resize();
  /* every Inter weight the scenes draw (200 the price, 400 the small lines, 500 the names), so no face swaps in while the film moves */
  const fontsP = DOC.fonts && DOC.fonts.load ? Promise.race([Promise.all(['200 34px Inter', '400 13px Inter', '500 15px Inter'].concat(def.fonts || []).map((f) => DOC.fonts.load(f).catch(() => null))),
    new Promise((r) => setTimeout(r, 900))]).catch(() => {}) : null;
  await Promise.all([loadData(def.live), fontsP]);
  if (finished) return;                                                // given back already (nothing drawn in 3 s)
  if (!D.ok) { console.warn('intro: no bars'); done('no data'); return; }
  try { S.b = def.build(ctxOf()); } catch (e) { console.error('intro: build failed', e); done('build'); return; }
  resize();
  try { S.renderer.compile(S.b.scene, S.b.camera); } catch (e) { /* compiles on the warm-up frame */ }
  W.addEventListener('resize', resize);

  if (REC) {
    W.F = (t) => render(t);
    if (DOC.fonts && DOC.fonts.ready) await DOC.fonts.ready;
    render(0); W.READY = true; return;
  }

  const finish = (fast) => {
    if (finished) return;
    if (fast) { root.style.opacity = '0'; setTimeout(() => done('skip'), 260); } else done('end');
  };
  const onSkip = (e) => { if (e) e.preventDefault(); if (S.t0) S.t0 = -1; finish(true); };
  root.addEventListener('pointerdown', (e) => { if (tap3(e)) onSkip(e); });   // three quick taps; one or two do nothing
  DOC.addEventListener('keydown', (e) => { if (e.key === 'Escape' || e.key === ' ' || e.key === 'Enter') { if (!finished && DOC.activeElement !== again) onSkip(e); } });
  again.addEventListener('click', () => { finished = false; again.hidden = true; taps = []; root.style.transition = 'none'; root.style.opacity = '1'; S.t0 = 0; S.frames = 0; requestAnimationFrame(loop); requestAnimationFrame(() => { root.style.transition = ''; }); });

  try { warm(); } catch (e) { /* the loop draws anyway */ }
  if (safety) clearTimeout(safety);                                    // the first frame is drawn

  S.frames = 0; let lastNow = 0, judged = S.tier >= 2 || Q.has('tier'); const dts = [];
  function loop(now) {
    if (finished || S.t0 < 0) return;
    /* the clock starts NOW (performance.now), not at this frame's rAF time stamp: after a long task (the warm-up) that stamp is the frame's
       begin time from before it, and the film would jump ahead by the warm-up's length on its second frame */
    if (!S.t0) { S.t0 = performance.now(); W.__intro = { t0: S.t0, tier: S.tier, warmMs: S.warmMs }; say('intro-start'); }
    const t = Math.max(0, (now - S.t0) / 1000);
    /* the safety net while it plays: a median frame over 40 ms (under 25 fps) between 0.2 s and 1.2 s -> one tier down, once. A steady
       30 fps screen (33 ms: Low Power Mode) keeps its tier: fewer pixels would not make it faster, only softer. */
    if (!judged && lastNow && t > 0.2) {
      dts.push(now - lastNow);
      if (dts.length >= 16 || t > 1.2) { judged = true; dts.sort((a, b) => a - b); if (dts[dts.length >> 1] > 40) { S.tier++; resize(); W.__intro.tier = S.tier; } }
    }
    S.frames++; lastNow = now;
    render(t);
    if (t >= S.dur) { finish(false); return; }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}
