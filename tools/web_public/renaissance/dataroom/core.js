/* Data room core (night-1217-dataroom): the NQ bot's full-screen live data scenes, after the owner's reference edit (12-14 clip B:
 * starburst, signal arcs, pink vortex, text ring, mono particle field, gold brain, feed streaks, red tree, point city, arc tunnel, globe).
 * The owner: "I don't want the data really a part of a card ... somewhere in the NQ bot where I can see all of it ... look real, how it's
 * moving, exactly how the videos are." Every scene draws REAL numbers only (nq/dataroom.json from tools/dataroom_build.py, the site's
 * JSON files, the PC's live report through ren-live.js). No number is typed in; a missing source shows "waiting for data".
 *
 * ONE WebGL renderer behind a vertical snap scroller (one full-screen section per scene); only the active scene renders, with bloom.
 * Scene modules (dataroom/s_*.js) export default { id, kicker, title, accent, hud(D), build(ctx) } and build() returns
 * { scene, camera, bloom?, update(t, dt), resize?(w, h), dispose?() }. t = seconds since the scene opened (exact in the film mode).
 * Scenes NEVER call Math.random / Date.now / performance.now: use H.rng(seed) and the t they get, so the film is frame-exact.
 * Film mode (?rec=1): window.F(t) renders the cut sequence at time t; window.READY = true when data and the first scene are up
 * (tools/films/rec.js records it). Perf: OlyPerf tier (full: bloom + dpr 2; lite: half bloom, dpr 1.25, fewer points; off: a still).
 */
import * as THREE from '../../jarvis/three.module.min.js';
import { EffectComposer } from '../../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../../olympus/three-addons/RenderPass.js';
import * as HOLD from '../../olympus/hold.js?v=1';     // the one rule: no old forecast while trading is on hold
import { UnrealBloomPass } from '../../olympus/three-addons/UnrealBloomPass.js';
export { THREE };

const W = window, DOC = document;
const Q = new URLSearchParams(location.search);
export const REC = Q.has('rec');
/* ?rec=1&look=reel (tools/films/reel2.py, owner 12-18 PM "it should have the data intro too"): the film looks like the Data tab's intro reel:
   no words, nothing on the top bar, every picture lifted and filling the phone. &flash=0: no cut flash (the film adds its own pops). */
const LOOK = REC && Q.get('look') === 'reel';
const P = () => W.OlyPerf || null;
/* The Data tab's intro (renaissance/data.html, owner 12-17: "the data doesn't have it still when I open data"): that page opens this
   room as dataroom.html?intro=1 in a full-screen frame; here the reel plays (nothing else shows), then the page is told it is done (the
   reel ended, three quick taps, a key, or no reel at all) and fades the frame away. Owner 12-18 ("don't have the tap to skip showing ...
   if I tap 3 times then it skips with no message on the screen"): no Skip on screen during any reel; one or two taps do nothing. */
const INTRO = Q.get('intro') === '1' && W.parent && W.parent !== W;
function introSay(m) { if (INTRO) try { W.parent.postMessage({ dr: m }, location.origin); } catch (e) { /* */ } }
export const tier = () => (Q.get('tier') || (P() && P().tier) || 'full');

/* ------------------------------------------------------------------------------------------------ small helpers (H) */
/* the hidden paper bot's names: the Data room's ONE hide filter (never a label; listed in the public-site hide test's CODE_BASELINE) */
const HIDE_RX = /blitz|acct_c/i;
export const H = {
  clamp: (x, a, b) => Math.max(a, Math.min(b, x)),
  lerp: (a, b, k) => a + (b - a) * k,
  smooth: (e0, e1, x) => { const k = Math.max(0, Math.min(1, (x - e0) / (e1 - e0))); return k * k * (3 - 2 * k); },
  easeOut: (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 3),
  easeInOut: (k) => { k = Math.max(0, Math.min(1, k)); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; },
  /** deterministic random in [0,1): H.rng(seed)() */
  rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; },
  /** smooth value noise 1D (deterministic) */
  noise1(x, seed = 1) { const i = Math.floor(x), f = x - i, h = (n) => { const s = Math.sin((n + seed * 101.3) * 127.1) * 43758.5453; return s - Math.floor(s); }; const u = f * f * (3 - 2 * f); return h(i) * (1 - u) + h(i + 1) * u; },
  usd(x, sign) { if (x == null || !isFinite(x)) return '—'; const s = x < 0 ? '-' : sign && x > 0 ? '+' : ''; return s + '$' + Math.abs(Math.round(x)).toLocaleString('en-US'); },
  pts(x) { if (x == null || !isFinite(x)) return '—'; return (+x).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); },
  int(x) { if (x == null || !isFinite(x)) return '—'; return Math.round(x).toLocaleString('en-US'); },
  pct(x, d = 0) { if (x == null || !isFinite(x)) return '—'; return (x * 100).toFixed(d) + '%'; },
  /** ET clock text of a unix time: "2:05 PM" */
  et(t, withDay) { try { return new Date(t * 1000).toLocaleString('en-US', Object.assign({ timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }, withDay ? { weekday: 'short', month: 'short', day: 'numeric' } : {})); } catch (e) { return ''; } },
  color: (hex) => new THREE.Color(hex),
  /** true for a lane the site never shows (the hidden paper bot): the one place that knows its names, so scenes never write them */
  hidden: (k) => HIDE_RX.test(String(k == null ? '' : k)),
};

/* palette (black room; accents from the reference edit; never violet backgrounds: house rule) */
export const C = {
  white: 0xf4f6f8, cyan: 0x38e8ff, teal: 0x19c6b0, pink: 0xff2e7e, hot: 0xff4fa0, red: 0xff3b3b, green: 0x3dff8f, lime: 0x9dff5a,
  gold: 0xff9d47, amber: 0xff9a2e, orange: 0xff7a1a, grey: 0x8f8f8f, dim: 0x3a3a3a,
};

/* soft round glow texture (cached) */
let _glow = null, _dot = null;
H.glowTex = function () {
  if (_glow) return _glow;
  const c = DOC.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.18, 'rgba(255,255,255,.85)'); r.addColorStop(0.45, 'rgba(255,255,255,.22)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  _glow = new THREE.CanvasTexture(c); _glow.colorSpace = THREE.SRGBColorSpace; return _glow;
};
H.dotTex = function () {
  if (_dot) return _dot;
  const c = DOC.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d');
  const r = g.createRadialGradient(16, 16, 0, 16, 16, 16);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.55, 'rgba(255,255,255,.9)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 32, 32);
  _dot = new THREE.CanvasTexture(c); return _dot;
};

/** Points cloud: additive soft dots. pos Float32Array xyz, col Float32Array rgb (0..1) or a hex, size in px (number or Float32Array per point).
 *  opts { opacity, sizeAtten (true: world-ish size), blending }. Returns THREE.Points; .material.uniforms.uOpacity / uSize to animate. */
H.points = function (pos, col, size = 2, opts = {}) {
  const g = new THREE.BufferGeometry(), n = pos.length / 3;
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  let c = col;
  if (!(col instanceof Float32Array)) { const k = new THREE.Color(col == null ? 0xffffff : col); c = new Float32Array(n * 3); for (let i = 0; i < n; i++) { c[i * 3] = k.r; c[i * 3 + 1] = k.g; c[i * 3 + 2] = k.b; } }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  const s = size instanceof Float32Array ? size : new Float32Array(n).fill(size);
  g.setAttribute('aSize', new THREE.BufferAttribute(s, 1));
  const m = new THREE.ShaderMaterial({
    uniforms: { uTex: { value: H.dotTex() }, uOpacity: { value: opts.opacity == null ? 1 : opts.opacity }, uSize: { value: 1 }, uPx: { value: 1 }, uAtten: { value: opts.sizeAtten ? 1 : 0 } },
    vertexShader: `attribute float aSize; varying vec3 vC; uniform float uSize; uniform float uPx; uniform float uAtten;
      void main(){ vC = color; vec4 mv = modelViewMatrix * vec4(position,1.); gl_Position = projectionMatrix * mv;
        float s = aSize * uSize * uPx; if (uAtten > .5) s *= 300. / max(1., -mv.z); gl_PointSize = max(1., s); }`,
    fragmentShader: `uniform sampler2D uTex; uniform float uOpacity; varying vec3 vC;
      void main(){ vec4 t = texture2D(uTex, gl_PointCoord); gl_FragColor = vec4(vC * t.a * uOpacity, t.a * uOpacity); }`,
    vertexColors: true, transparent: true, depthWrite: false, blending: opts.blending || THREE.AdditiveBlending,
  });
  const p = new THREE.Points(g, m); p.frustumCulled = false; H._px.add(m); return p;
};
H._px = new Set();   // point materials: core keeps uPx = device pixel ratio

/** Line segments (1 px, additive). pos Float32Array of pairs (xyz xyz), col Float32Array rgb per vertex or hex. */
H.lines = function (pos, col, opts = {}) {
  const g = new THREE.BufferGeometry(), n = pos.length / 3;
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  let c = col;
  if (!(col instanceof Float32Array)) { const k = new THREE.Color(col == null ? 0xffffff : col); c = new Float32Array(n * 3); for (let i = 0; i < n; i++) { c[i * 3] = k.r; c[i * 3 + 1] = k.g; c[i * 3 + 2] = k.b; } }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  const m = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: opts.opacity == null ? 1 : opts.opacity, depthWrite: false, blending: opts.blending || THREE.AdditiveBlending });
  const l = new THREE.LineSegments(g, m); l.frustumCulled = false; return l;
};

/** Ribbon along a polyline: a flat strip (width in world units) facing +z by default, or facing `normal`.
 *  colors: hex | (k 0..1) => [r,g,b]; alpha: (k) => 0..1 (fade the ends). Additive. Returns a Mesh; .userData.k for reveal (uniform uReveal 0..1). */
H.ribbon = function (pts, width, colors, opts = {}) {
  const n = pts.length; if (n < 2) return new THREE.Group();
  const pos = new Float32Array(n * 2 * 3), col = new Float32Array(n * 2 * 4), kk = new Float32Array(n * 2), side = new Float32Array(n * 2);
  const nrm = opts.normal || new THREE.Vector3(0, 0, 1), t = new THREE.Vector3(), o = new THREE.Vector3();
  const cf = typeof colors === 'function' ? colors : (() => { const k = new THREE.Color(colors == null ? 0xffffff : colors); return () => [k.r, k.g, k.b]; })();
  const af = opts.alpha || ((k) => Math.sin(Math.PI * Math.min(1, Math.max(0, k))) ** 0.6);
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)];
    t.subVectors(b, a).normalize(); o.crossVectors(t, nrm).normalize();
    const k = i / (n - 1), w = (typeof width === 'function' ? width(k) : width) / 2, c = cf(k), al = af(k);
    for (let s = 0; s < 2; s++) {
      const j = i * 2 + s, sg = s ? 1 : -1;
      pos[j * 3] = pts[i].x + o.x * w * sg; pos[j * 3 + 1] = pts[i].y + o.y * w * sg; pos[j * 3 + 2] = pts[i].z + o.z * w * sg;
      col[j * 4] = c[0]; col[j * 4 + 1] = c[1]; col[j * 4 + 2] = c[2]; col[j * 4 + 3] = al; kk[j] = k; side[j] = sg;
    }
  }
  const idx = []; for (let i = 0; i < n - 1; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aCol', new THREE.BufferAttribute(col, 4));
  g.setAttribute('aK', new THREE.BufferAttribute(kk, 1)); g.setAttribute('aSide', new THREE.BufferAttribute(side, 1)); g.setIndex(idx);
  const m = new THREE.ShaderMaterial({
    uniforms: { uReveal: { value: 1 }, uOpacity: { value: opts.opacity == null ? 1 : opts.opacity }, uSoft: { value: opts.soft == null ? 1 : opts.soft }, uHead: { value: opts.head || 0 } },
    vertexShader: `attribute vec4 aCol; attribute float aK; attribute float aSide; varying vec4 vC; varying float vK; varying float vS;
      void main(){ vC = aCol; vK = aK; vS = aSide; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }`,
    fragmentShader: `uniform float uReveal; uniform float uOpacity; uniform float uSoft; uniform float uHead; varying vec4 vC; varying float vK; varying float vS;
      void main(){ if (vK > uReveal) discard; float edge = 1. - pow(abs(vS), mix(8., 1.4, uSoft));
        float head = uHead > 0. ? smoothstep(uReveal - uHead, uReveal, vK) * 1.5 + .35 : 1.;
        float a = vC.a * edge * uOpacity * head; gl_FragColor = vec4(vC.rgb * a, a); }`,
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: opts.blending || THREE.AdditiveBlending,
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; return mesh;
};

/** Text texture (mono, crisp at the device pixel ratio). Returns { tex, w, h, aspect }. */
H.textTex = function (lines, o = {}) {
  const L = Array.isArray(lines) ? lines : [String(lines)];
  const px = o.px || 28, pad = o.pad == null ? 6 : o.pad, font = `${o.weight || 500} ${px}px ui-monospace, "SF Mono", Menlo, Consolas, monospace`;
  const c = DOC.createElement('canvas'), g = c.getContext('2d'); g.font = font;
  const w = Math.ceil(Math.max(...L.map((s) => g.measureText(s).width)) + pad * 2), lh = Math.round(px * 1.25), h = lh * L.length + pad * 2;
  c.width = Math.max(4, w); c.height = Math.max(4, h);
  g.font = font; g.textBaseline = 'top';
  if (o.bg) { g.fillStyle = o.bg; g.fillRect(0, 0, c.width, c.height); }
  if (o.border) { g.strokeStyle = o.border; g.lineWidth = 2; g.strokeRect(1, 1, c.width - 2, c.height - 2); }
  L.forEach((s, i) => { g.fillStyle = (o.colors && o.colors[i]) || o.color || '#f4f6f8'; g.fillText(s, pad, pad + i * lh); });
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  return { tex, w: c.width, h: c.height, aspect: c.width / c.height };
};

/* ------------------------------------------------------------------------------------------------ data (D) */
export const D = { ready: false, now: Date.now() / 1000, src: {} };
const ROOT = new URL('../../', import.meta.url).href;            // tools/web_public/
async function getJSON(path, ms = 9000) {
  try {
    const c = new AbortController(), tm = setTimeout(() => c.abort(), ms);
    const r = await fetch(ROOT + path + (path.includes('?') ? '&' : '?') + 'm=' + Math.floor(Date.now() / 300000), { signal: c.signal });
    clearTimeout(tm); if (!r.ok) return null; return await r.json();
  } catch (e) { return null; }
}
function cols2rows(b) { if (!b || !b.t) return []; return b.t.map((t, i) => ({ t, o: b.o[i], h: b.h[i], l: b.l[i], c: b.c[i], v: b.v[i] })); }

/** Load everything the scenes draw. Fast files first; the knowledge graph (220 KB) only when a scene asks (D.graph()). */
export async function loadData() {
  const [room, brief, daily, draws, ofStrip, ofRoom, ofDays, econ, regime, edge, core, paths, trades, leaks] = await Promise.all([
    getJSON('nq/dataroom.json'), getJSON('nq/brief.json'), getJSON('nq/markets_daily.json'), getJSON('nq/liquidity_draws.json'),
    getJSON('nq/of_strip.json'), getJSON('nq/of_room.json'), getJSON('nq/of_days.json'), getJSON('nq/econ_calendar.json'),
    getJSON('nq/lit_regime.json'), getJSON('edge.json'), getJSON('nq/core.json'), getJSON('nq/payfan_paths.json'),
    getJSON('trading/trades.json'), getJSON('trading/leaks.json'),
  ]);
  Object.assign(D.src, { room, brief, daily, draws, ofStrip, ofRoom, ofDays, econ, regime, edge, core, paths, trades, leaks });
  D.room = room;
  D.nq1 = cols2rows(room && room.nq1); D.nq5 = cols2rows(room && room.nq5); D.es5 = cols2rows(room && room.es5);
  D.sessions = (room && room.sessions) || []; D.vp = (room && room.vp) || null; D.levels = (room && room.levels) || [];
  D.asof = room ? room.asof_et : '';
  D.price = room ? room.last : null;
  D.brief = brief; D.daily = daily; D.ofStrip = ofStrip; D.ofRoom = ofRoom; D.ofDays = ofDays; D.econ = (econ && econ.events) || [];
  D.regime = regime; D.edge = edge; D.mc = core; D.paths = paths && paths.accounts ? paths : null; D.trades = trades; D.leaks = leaks;
  D.draws = draws;
  /* 12-26: the pass odds and payout chances are forecasts too: none on this wall while trading is on hold (hold.js), back with the first run after it */
  const G = await HOLD.goals(), run = (paths && (paths.asof || paths.built)) || (core && core.made); D.held = '';
  if ((core || paths) && HOLD.oldForecast(run, G)) { D.mc = null; D.paths = null; D.held = HOLD.onHold(G) ? `On hold: trading is paused until ${HOLD.dayWord(HOLD.holdEnd(G))}, so there are no pass odds to show.` : 'No pass odds yet: the last run is older than the pause.'; }
  /* the PC's live report (armed, live 5-minute bars, price): ren-live.js; never blocks the room. Owner 12-18: "The effects should not
     show any of my balances / to pass numbers. Only the dashboards itself should show it": the room loads NO account money (no
     profit, balance, room or $ to pass; D.accounts stays empty, the live model's account rows are dropped). The scenes show trade
     counts, odds and the market instead; MFFU Center, Money and Trading show the accounts. */
  D.live = null; D.accounts = [];
  try {
    const R = await import('../ren-live.js');
    let first = null;                                       // the PC's report, in before its bars
    const raw = await Promise.race([R.load((x) => { first = x; }), new Promise((r) => setTimeout(() => r(first), 2500))]);   // PC off (nights, holidays): never hold a black screen for it
    if (raw) {
      const m = R.model(raw, Date.now() / 1000);
      D.live = Object.assign({}, m, { accounts: [] });
      if (m.nq && m.nq.price != null) { D.price = m.nq.price; D.priceLive = true; }
      if (m.nq && m.nq.bars && m.nq.bars.length > 20) D.liveBars = m.nq.bars.map((b) => ({ t: b[0], o: b[1], h: b[2], l: b[3], c: b[4], v: b[5] || 0 }));
    }
  } catch (e) { /* the room works without the PC */ }
  /* one snapshot, never two days mixed: the room's levels are for the session after ref_day. A live price from a NEWER session (tonight's
   * price against levels two sessions back) would be compared with stale levels, so then every scene draws the bars' own last price and
   * the live price is only reported (D.livePrice, the footer line). The next bars push (PC, after 17:05 ET) brings them back in step. */
  D.livePrice = D.priceLive ? D.price : null; D.liveAhead = false;
  if (D.priceLive && room && room.ref_day) {
    const lb = D.liveBars, lt = lb && lb.length ? lb[lb.length - 1].t : (D.live && D.live.nq && D.live.nq.lastT) || (D.live && D.live.pc && D.live.pc.t) || null;
    const ls = lt ? sessKey(lt) : '';
    if (ls && ls > nextWeekday(room.ref_day)) { D.liveAhead = true; D.price = room.last; D.priceLive = false; }
  }
  refClose();
  D.botName = (W.OLYMPUS_NAMES && W.OLYMPUS_NAMES.bot) || 'Zlarior';
  D.ready = true;
  return D;
}
/* "vs close": the settled close of the session right before the price's own CME session (18:00 ET -> 17:00 ET), never a 2-day jump.
 * Live price: the PC's own 5-minute bars reach back 15 hours, so they hold yesterday's last bar most of the day; else the repo's
 * sessions, only when they hold that exact prior session complete. Unknown = null (the scene shows a dash, never a wrong number). */
export const sessKey = (t) => { try { return new Date((t + 6 * 3600) * 1000).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); } catch (e) { return ''; } };
function nextWeekday(k) { const d = new Date(k + 'T12:00:00Z'); do { d.setUTCDate(d.getUTCDate() + 1); } while (d.getUTCDay() === 0 || d.getUTCDay() === 6); return d.toISOString().slice(0, 10); }
function prevWeekday(k) { const d = new Date(k + 'T12:00:00Z'); do { d.setUTCDate(d.getUTCDate() - 1); } while (d.getUTCDay() === 0 || d.getUTCDay() === 6); return d.toISOString().slice(0, 10); }
function refClose() {
  D.priceRef = null; D.priceRefDay = '';
  const lb = D.liveBars, ss = D.sessions || [];
  const cur = D.priceLive && lb && lb.length ? sessKey(lb[lb.length - 1].t) : (ss.length ? ss[ss.length - 1].d : '');
  if (!cur) return;
  if (D.priceLive && lb) for (let i = lb.length - 1; i >= 0; i--) { const k = sessKey(lb[i].t); if (k < cur) { if (k === prevWeekday(cur)) { D.priceRef = lb[i].c; D.priceRefDay = k; } return; } }
  const want = prevWeekday(cur), s = ss.find((x) => x.d === want);
  if (s && s.n >= 200 && s.rth_c != null) { D.priceRef = s.c; D.priceRefDay = s.d; }
}
let _graph = null, _graphIn = false;
D.graph = () => _graph || (_graph = getJSON('renaissance/kgraph.json', 15000).then((g) => { _graphIn = true; return g; }));

/* ------------------------------------------------------------------------------------------------ renderer + scenes */
const S = { defs: [], built: new Map(), active: -1, t0: 0, last: 0, renderer: null, composer: null, rp: null, bloom: null, w: 1, h: 1, dpr: 1, labels: [], lite: false, off: false, msaa: 0,
  prep: null, warm: new Set(), warmRT: null, gain: { value: 1 }, step: 0, stepMax: 0 };
export function register(def) { S.defs.push(def); }

/* Quality (the owner 12-17: "make it highest quality and potential possible"): every scene draws into the composer's own target with
 * MSAA 4x, so each line, ray, card edge and building is smooth instead of stair-stepped (the canvas's own antialias never reached the
 * scenes: the bloom pass is always last and only draws two full-screen quads, so the canvas goes without). Half-float as before (the bloom
 * reads values over 1, the look is unchanged). A GPU that cannot multisample half-float, the lite tier or ?msaa=0 draws without. */
function msaaMax(r) {
  try {
    if (!r.capabilities.isWebGL2 || Q.get('msaa') === '0') return 0;
    const gl = r.getContext(), s = gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES);
    return s && s.length ? Math.min(4, Math.max(...s)) : 0;
  } catch (e) { return 0; }
}
function setMsaa() {
  /* memory: up to 2.4 M pixels 4 samples; a phone at its full 3x (3.2 M) or an iPad 2 (3x is already fine-grained); 4K none.
     Only the read buffer is ever drawn into (the bloom is the last pass and goes to the screen, nothing swaps), so only it is
     multisampled: a sharp 3x phone now takes less memory than 2x with two multisampled buffers did. */
  const px = S.w * S.h * S.dpr * S.dpr, n = S.lite || px > 4.2e6 ? 0 : px > 2.4e6 ? Math.min(2, S.msaa) : S.msaa, C2 = S.composer;
  for (const [t, k] of [[C2.writeBuffer, 0], [C2.readBuffer, n]]) if (t.samples !== k) { t.samples = k; t.dispose(); }
}
function mkRenderer(canvas) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: REC });
  r.setClearColor(0x000000, 1); r.outputColorSpace = THREE.SRGBColorSpace;
  S.renderer = r; S.msaa = msaaMax(r);
  const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: S.lite ? 0 : S.msaa });
  rt.texture.name = 'EffectComposer.rt1';
  S.composer = new EffectComposer(r, rt);
  S.rp = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera());
  S.composer.addPass(S.rp);
  S.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 1.1, 0.6, 0.05);
  const ss = S.bloom.setSize.bind(S.bloom), k = () => (S.lite ? 0.35 : REC ? 0.5 : 1 / Math.max(1, S.dpr));   // the glow is soft: one texel per css pixel at any sharpness (the 2x look, same cost at 3x)
  S.bloom.setSize = (w, h) => ss(Math.max(4, Math.round(w * k())), Math.max(4, Math.round(h * k())));
  S.composer.addPass(S.bloom);
}

function resize() {
  const vv = W.visualViewport;
  S.w = Math.max(1, Math.round(vv ? vv.width : innerWidth)); S.h = Math.max(1, Math.round(innerHeight));
  /* full tier: the phone's own 3x (an iPhone 16 Pro = 1206 x 2622), inside a 4 M pixel budget; S.step lowers it on a phone that cannot hold it */
  S.dpr = S.lite ? Math.min(W.devicePixelRatio || 1, 1.25, P() && P().dpr ? P().dpr() : 1.25)
    : Math.max(1, Math.min(W.devicePixelRatio || 1, [3, 2.5, 2][S.step], Math.max(2, Math.sqrt(4e6 / (S.w * S.h)))));
  if (REC) S.dpr = Math.min(3, W.devicePixelRatio || 1);   // the film: crisp at the recorder's scale (an iPhone's 402 x 874 at 2.69 = 1080 wide)
  S.renderer.setPixelRatio(S.dpr); S.renderer.setSize(S.w, S.h, false);
  setMsaa(); S.composer.setPixelRatio(S.dpr); S.composer.setSize(S.w, S.h);
  S.gain.value = REC ? 1 : Math.max(1, S.dpr / 2);   // GL lines are one device pixel wide: at 3x they are thinner, so brighter by as much
  for (const m of H._px) m.uniforms.uPx.value = S.dpr;
  for (const [, b] of S.built) {
    b.scene.traverse((o) => { const u = o.material && o.material.uniforms; if (u && u.uPx) u.uPx.value = S.dpr; }); if (b.camera && b.camera.isPerspectiveCamera) { b.camera.aspect = S.w / S.h; b.camera.updateProjectionMatrix(); } if (b.resize) b.resize(S.w, S.h); }
}

function ctxFor(i) {
  const sec = S.secs[i];
  return {
    THREE, H, C, D, lite: S.lite, w: S.w, h: S.h, renderer: S.renderer, section: sec, layer: sec.querySelector('.dr-labels'),
    /** a projected label: returns { el, v: Vector3 (set it), text(s), show(b) } */
    label(text, o = {}) {
      const el = DOC.createElement('div'); el.className = 'dr-tag' + (o.cls ? ' ' + o.cls : '') + (o.side === 'left' ? ' is-left' : '');
      el.innerHTML = '<i></i><span></span>'; const sp = el.querySelector('span'); sp.textContent = text;
      sec.querySelector('.dr-labels').appendChild(el);
      const left = o.side === 'left';
      const h = { el, sp, v: new THREE.Vector3(), on: true, scene: i, left, isLeft: left, own: false, tw: 0, dx: '',
        text(s) { if (s !== sp.textContent) { sp.textContent = s; h.tw = 0; } return h; }, show(b) { h.on = !!b; return h; } };
      S.labels.push(h); return h;
    },
  };
}

function build(i) {
  if (S.built.has(i)) return S.built.get(i);
  const def = S.defs[i]; let b = null;
  try {
    b = def.build(ctxFor(i));
    if (b.camera && b.camera.isPerspectiveCamera) { b.camera.aspect = S.w / S.h; b.camera.updateProjectionMatrix(); }
    if (b.resize) b.resize(S.w, S.h);
  } catch (e) { console.error('dataroom: scene ' + def.id + ' failed', e); b = { scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(50, S.w / S.h, 0.1, 100), update() {}, failed: true }; }
  lineGain(b.scene);
  S.built.set(i, b); return b;
}
/* additive one-pixel lines keep their brightness at 3x (see S.gain) */
function gainPatch(sh) {
  sh.uniforms.uLG = S.gain;
  const k = sh.fragmentShader.lastIndexOf('}');
  sh.fragmentShader = 'uniform float uLG;\n' + sh.fragmentShader.slice(0, k) + ' gl_FragColor.rgb *= uLG; }';
}
function lineGain(scene) {
  scene.traverse((o) => { const m = o.isLine && o.material; if (m && !Array.isArray(m) && m.blending === THREE.AdditiveBlending) m.onBeforeCompile = gainPatch; });
}
/* GET EVERY SCENE READY BEFORE IT IS SEEN (12-25: a swipe froze the picture 160 to 580 ms on a 4x slowed CPU while the next scene was
 * built, its shaders compiled and its cards uploaded). One small step per frame, under black: build; start the shader compile (for the
 * composer's own target: compiled for the screen it made a second set nobody used); upload each texture; draw once into a 16 px target,
 * which uploads the geometry. The full tier keeps all scenes from then on; lite (small memory) keeps the active one and its neighbours. */
function prepSteps(i) {
  let b = null, wait = 0;
  /* the brain adds the knowledge graph when its file is in: have the file first, or its shaders would compile mid-swipe */
  const q = [() => (S.defs[i].id === 'brain' && !_graphIn && D.graph() && ++wait < 120 ? true : void (wait = 0)), () => { b = build(i); }, () => {
    const r = S.renderer; r.setRenderTarget(S.warmRT);
    try { r.compile(b.scene, b.camera); } catch (e) { /* compiles on first draw instead */ }
    r.setRenderTarget(null);
    const tex = new Set();
    b.scene.traverse((o) => { for (const m of [].concat(o.material || [])) { if (m.map) tex.add(m.map); for (const k in m.uniforms || {}) { const v = m.uniforms[k].value; if (v && v.isTexture) tex.add(v); } } });
    q.push(...[...tex].filter((t) => !t.isRenderTargetTexture && t.image).map((t) => () => { try { r.initTexture(t); } catch (e) { /* on first draw */ } }));
    q.push(() => (compiled(b) || ++wait > 90 ? undefined : true), () => {
      try { b.update(2.4, 0); } catch (e) { /* reported on its first frame */ }
      r.setRenderTarget(S.warmRT); try { r.render(b.scene, b.camera); } catch (e) { /* */ } r.setRenderTarget(null);
      S.warm.add(i);
    });
  }];
  return q;
}
function compiled(b) {      // true once the driver has linked every program of the scene (never blocks: KHR_parallel_shader_compile)
  let ok = true;
  b.scene.traverse((o) => { for (const m of [].concat(o.material || [])) { const p = S.renderer.properties.get(m).currentProgram; if (p && !p.isReady()) ok = false; } });
  return ok;
}
/** one step of the queue; true while there is more. A step that answers true is asked again next frame. */
function prepStep() {
  const P0 = S.prep; if (!P0) return false;
  while (!P0.q.length) {
    if (!P0.ids.length) { S.prep = null; return false; }
    const i = P0.ids.shift(); if (!S.warm.has(i)) P0.q = prepSteps(i);
  }
  const f = P0.q.shift(); let again = false;
  try { again = f() === true; } catch (e) { P0.q = []; console.error('dataroom: prep', e); }
  if (again) { P0.q.unshift(f); P0.wait = true; } else P0.wait = false;
  return true;
}
/** steps until 10 ms are used (the light ones share a frame, a heavy one has its own): ready in about a second, a touch always answered */
function prepSome() { const t = performance.now(); let more = true; while (more && performance.now() - t < 10) { more = prepStep(); if (S.prep && S.prep.wait) break; } return more; }
function prepare(ids) {
  const old = S.prep, list = ids.filter((i) => i >= 0 && i < S.defs.length && !S.warm.has(i));
  if (old) { old.ids = list; return; }
  S.prep = list.length ? { ids: list, q: [] } : null;
}
const around = (i) => (S.lite ? [i, i + 1, i - 1] : [i, ...S.defs.map((_, j) => j).sort((a, b) => Math.abs(a - i) - Math.abs(b - i))]);
function drop(i) {
  const b = S.built.get(i); if (!b) return;
  try { if (b.dispose) b.dispose(); } catch (e) { /* */ }
  b.scene && b.scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) { (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => { if (m.map) m.map.dispose(); H._px.delete(m); m.dispose(); }); } });
  S.warm.delete(i);
  S.labels = S.labels.filter((l) => { if (l.scene === i) { l.el.remove(); return false; } return true; });
  S.built.delete(i);
}

const _v = new THREE.Vector3();
function placeLabels(b, i) {
  for (const l of S.labels) {
    if (l.scene !== i) continue;
    if (!l.on) { l.el.style.opacity = '0'; continue; }
    _v.copy(l.v).project(b.camera);
    const vis = _v.z < 1 && _v.x > -1.2 && _v.x < 1.2 && _v.y > -1.2 && _v.y < 1.2;
    l.el.style.opacity = vis ? '' : '0';
    if (!vis) continue;
    const x = (_v.x + 1) / 2 * S.w;
    l.el.style.transform = `translate3d(${x.toFixed(1)}px, ${((1 - _v.y) / 2 * S.h).toFixed(1)}px, 0)`;
    fitLabel(l, x);
  }
}
/* A label never runs off the screen (scene 1's "341 pts" was cut at the left edge): it flips to the other side of its dot when that side
 * fits (back once its own side fits again), else its box slides in. A scene that picks the side itself (toggles is-left) only gets the
 * slide. The box width is measured once per text. */
function fitLabel(l, x) {
  if (!l.tw) l.tw = l.sp.offsetWidth + 10;
  if (l.tw <= 10) return;
  const m = 6, R = S.w - m, cls = l.el.classList.contains('is-left');
  if (cls !== l.isLeft) { l.own = true; l.isLeft = cls; }
  if (!l.own) {
    let left = l.isLeft;
    if (left !== l.left) { if (l.left ? x - l.tw >= m + 12 : x + l.tw <= R - 12) left = l.left; }
    else if (left ? x - l.tw < m && x + l.tw <= R : x + l.tw > R && x - l.tw >= m) left = !left;
    if (left !== l.isLeft) { l.isLeft = left; l.el.classList.toggle('is-left', left); }
  }
  const dx = l.isLeft ? Math.max(0, m - (x - l.tw)) : Math.min(0, R - (x + l.tw));
  const t = dx ? `translateX(${dx.toFixed(1)}px)` : '';
  if (t !== l.dx) { l.dx = t; l.sp.style.transform = t; }
}

/* The intro fills the phone (owner 12-17: "it's mainly at the top of the screen ... it needs to be taking up the whole screen").
   Off the reel a scene parks its picture high so its words fit under it; while the reel plays the words are hidden, so the
   picture is lifted to the middle and pushed in like a film close-up (the sides crop). [scale, where the picture's middle sits
   now as a fraction of the screen height], measured on a 390 x 844 phone (12-17). At the reel's end the picture eases back to
   the scene's own framing in half a second while its words fade in. Portrait only: none on a desktop or a sideways iPad. */
const REEL_FILL = { signals: [1.4, 0.355], vortex: [1.6, 0.335], ring: [1.55, 0.36], field: [1.45, 0.3], brain: [1.65, 0.35],
  feed: [1.4, 0.36], tree: [1.5, 0.335], city: [1.5, 0.355], globe: [1.45, 0.325] };
const REEL_MID = 0.53;                              // the picture's middle under the top bar
const ss01 = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
function fillCam(b, i, dt) {
  const cam = b.camera, v = REEL_FILL[S.defs[i].id];
  if (!cam || !cam.projectionMatrix || !v) return;
  b._fill = S.reel || LOOK ? 1 : Math.max(0, (b._fill || 0) - dt / 0.5);
  const k = ss01((0.8 - S.w / Math.max(1, S.h)) / 0.3) * ss01(b._fill);
  if (k <= 0) { if (b._fx) { b._fx = false; cam.updateProjectionMatrix(); } return; }
  cam.updateProjectionMatrix(); b._fx = true;       // the scene's own projection, then the close-up on top (never compounds)
  const s = 1 + (v[0] - 1) * k, c = 1 - 2 * v[1], ty = c + (1 - 2 * REEL_MID - c) * k - s * c;
  const e = cam.projectionMatrix.elements;          // clip x *= s; clip y = s*y + ty*w
  for (let col = 0; col < 4; col++) { const o = col * 4; e[o] *= s; e[o + 1] = s * e[o + 1] + ty * e[o + 3]; }
  cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
}

function render(i, t, dt) {
  const b = build(i);
  try { b.update(t, dt); } catch (e) { if (!b.err) { b.err = 1; console.error('dataroom: update ' + S.defs[i].id, e); } }
  fillCam(b, i, Math.min(0.1, dt || 0.016));
  S.rp.scene = b.scene; S.rp.camera = b.camera;
  const bl = b.bloom || {};
  S.bloom.strength = (bl.strength == null ? 1.1 : bl.strength) * (S.lite ? 0.8 : 1);
  S.bloom.radius = bl.radius == null ? 0.6 : bl.radius; S.bloom.threshold = bl.threshold == null ? 0.05 : bl.threshold;
  S.bloom.enabled = bl.off ? false : true;
  S.composer.render(dt);
  placeLabels(b, i);
}

/* ------------------------------------------------------------------------------------------------ page */
function hudHTML(def, i, n) {
  const k = String(i + 1).padStart(2, '0');
  return `<div class="dr-hud">
    <p class="dr-kicker"><b>${k}</b> / ${def.kicker}</p>
    <h2 class="dr-title">${def.title}</h2>
    <p class="dr-cap" data-cap>waiting for data</p>
    <div class="dr-nums" data-nums></div>
  </div><div class="dr-labels" aria-hidden="true"></div>`;
}
function fillHud(i) {
  const def = S.defs[i], sec = S.secs[i]; let h = null;
  try { h = def.hud ? def.hud(D) : null; } catch (e) { console.error('dataroom: hud ' + def.id, e); }
  if (!h) return;
  if (h.caption) sec.querySelector('[data-cap]').textContent = h.caption;
  const box = sec.querySelector('[data-nums]'); box.textContent = '';
  for (const n of (h.nums || []).slice(0, 4)) {
    const d = DOC.createElement('div'); d.className = 'dr-num' + (n.tone ? ' is-' + n.tone : '');
    const b = DOC.createElement('b'); b.textContent = n.v; const s = DOC.createElement('small'); s.textContent = n.k;
    d.append(b, s); box.appendChild(d);
  }
  if (h.asof) { const a = DOC.createElement('p'); a.className = 'dr-asof'; a.textContent = h.asof; box.after(a); }
}

let flashEl = null;
function cut() {
  if (!flashEl || S.off) return;
  flashEl.classList.remove('is-on'); void flashEl.offsetWidth; flashEl.classList.add('is-on');
}

function trim(i) { if (S.lite && !S.reel) for (const [j] of S.built) if (Math.abs(j - i) > 1) drop(j); }
/* FROM ONE SCENE TO THE NEXT (12-25): the picture follows the finger. It dims and leans in as the page leaves its place, the scenes swap in
 * the dark exactly half way, and the next one lights up as it settles (no white flash; that stays in the reel's cuts). */
function follow() {
  if (S.reel || S.off || !S.h) return;
  const pos = S.scroller.scrollTop / S.h, i = Math.max(0, Math.min(S.defs.length - 1, Math.round(pos))), d = Math.min(1, Math.abs(pos - i) * 2);
  if (i !== S.active) setActive(i);
  const op = Math.round((1 - ss01(d)) * 200) / 200;
  if (op !== S.op) { S.op = op; S.canvas.style.opacity = op === 1 ? '' : String(op); S.canvas.style.transform = op === 1 ? '' : `scale(${(1 + 0.07 * (1 - op)).toFixed(4)})`; }
}
/* the phone holds 3x or it steps down: 90 frames in a row with a median over 21 ms = one step (3 > 2.5 > 2), done at the next scene change,
 * in the dark. No faster after a step = not the pixels (Low Power Mode runs every page at 30): back up for good. */
function pace(now, dt) {
  if (S.lite || S.prep || S.reel || S.stepOff) return;
  const G = S.gaps || (S.gaps = []); if (dt > 0.09) { G.length = 0; return; }
  G.push(dt * 1000); if (G.length < 90) return;
  const med = G.slice().sort((a, b) => a - b)[45]; G.length = 0; S.med = med;
  if (S.pre && med > S.pre * 0.87) { S.want = 0; S.stepOff = true; } else if (med > 21 && S.step < 2) { S.pre = med; S.want = S.step + 1; } else S.pre = 0;
}

function setActive(i) {
  if (i === S.active || i < 0 || i >= S.defs.length) return;
  S.active = i; S.t0 = performance.now();
  trim(i);
  if (S.want != null && S.want !== S.step) { S.step = S.want; S.want = null; resize(); }
  if (!S.off && !REC) prepare(around(i));      // full: all are ready after the first open, so this is empty
  if (S.off) build(i);
  S.dots.forEach((d, j) => d.setAttribute('aria-current', j === i ? 'true' : 'false'));
  S.count.textContent = `${String(i + 1).padStart(2, '0')} / ${String(S.defs.length).padStart(2, '0')}`;
  if (S.off) render(i, 3.2, 0);   // reduced motion: one still per scene
}

/* stills only (reduced motion / the still tier): the Reel and auto-play do nothing there, so they are not shown */
function stillBtns() { DOC.documentElement.classList.toggle('dr-still', !!S.off); }

export async function start() {
  const canvas = DOC.getElementById('drGL'), scroller = DOC.getElementById('drScroll');
  flashEl = DOC.getElementById('drFlash');
  S.lite = tier() === 'lite'; S.off = tier() === 'off' && !REC;
  S.canvas = canvas; S.scroller = scroller; stillBtns();
  if (!S.off) D.graph();
  mkRenderer(canvas);
  S.warmRT = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType });
  /* sections + dots */
  S.secs = S.defs.map((def, i) => {
    const s = DOC.createElement('section'); s.className = 'dr-scene is-' + (def.accent || 'white'); s.id = 'dr-' + def.id;
    s.setAttribute('aria-label', def.title); s.innerHTML = hudHTML(def, i, S.defs.length); scroller.appendChild(s); return s;
  });
  const dots = DOC.getElementById('drDots');
  S.dots = S.defs.map((def, i) => {
    const b = DOC.createElement('button'); b.type = 'button'; b.className = 'dr-dot'; b.setAttribute('aria-label', `${i + 1}. ${def.title}`);
    b.addEventListener('click', () => { stopPlay(); if (S.reel) endReel(); go(i); });
    dots.appendChild(b); return b;
  });
  S.count = DOC.getElementById('drCount');
  resize();
  try {                                             // Back = Data, its room (rooms.js); opened from Trading, it goes back there
    const r = new URL(DOC.referrer), bk = DOC.querySelector('.dr-back');
    if (r.origin === location.origin && /\/renaissance\/trading\.html$/.test(r.pathname)) { bk.href = 'trading.html'; bk.setAttribute('aria-label', 'Back to Trading'); bk.querySelector('span').textContent = 'Trading'; }
  } catch (e) { /* no referrer: Data */ }
  W.addEventListener('resize', resize); if (W.visualViewport) W.visualViewport.addEventListener('resize', resize);
  await loadData();
  W.DR = { D, S };
  S.defs.forEach((_, i) => fillHud(i));
  DOC.getElementById('drAsof').textContent = D.asof ? `Bars as of ${D.asof}${D.priceLive ? ' · price live from the PC' : D.liveAhead ? ` · NQ now ${H.pts(D.livePrice)} on the PC (newer session)` : ''}` : 'waiting for data';

  if (REC) return startFilm();

  /* active scene = the section most in view */
  scroller.addEventListener('scroll', () => { if (S.off) { const i = Math.round(scroller.scrollTop / S.h); if (i !== S.active) setActive(i); } }, { passive: true });
  const want = Math.max(0, S.defs.findIndex((d) => '#' + d.id === location.hash));
  if (want > 0) S.secs[want].scrollIntoView();
  setActive(want);
  /* the loop: OlyPerf's shared rAF when present (sleeps hidden), else our own */
  let lastT = performance.now();
  const frame = () => {
    const now = performance.now(), dt = Math.min(0.1, (now - lastT) / 1000); lastT = now;
    if (S.off || S.active < 0) return true;
    if (S.reel && reelFrame(now, dt)) return true;
    follow();
    if (S.prep && (!S.lite || !S.warm.has(S.active))) { prepSome(); S.t0 = now; return true; }   // full: all of them, once, before the first frame (black, the words are up)
    if (S.prep && S.op === 1 && now - S.t0 > 900) prepStep();                                    // lite: the neighbours, while nothing moves
    pace(now, dt);
    render(S.active, (now - S.t0) / 1000, dt);
    if (S.playing && now - S.playT > S.playEvery) nextScene();
    return true;
  };
  if (P() && P().raf) P().raf(frame, { always: false }); else { const loop = () => { frame(); requestAnimationFrame(loop); }; requestAnimationFrame(loop); }
  if (P() && P().on) P().on((t) => { const lite = t === 'lite'; if (lite !== S.lite) { S.lite = lite; resize(); } S.off = t === 'off'; stillBtns(); });
  /* cinema: auto-advance like the reference edit (stops on any touch) */
  const play = DOC.getElementById('drPlay');
  play.addEventListener('click', () => (S.playing ? stopPlay() : startPlay()));
  scroller.addEventListener('touchstart', () => { if (!S.reel && S.playing) stopPlay(); }, { passive: true });   // a touch never ends the reel
  /* the reel ends on three quick taps (each within 450 ms of the last, all inside 1 s), nothing on screen says so; one or two do nothing */
  let taps = [];
  DOC.addEventListener('pointerdown', (e) => {
    if (!S.reel || e.isPrimary === false) { taps = []; return; }
    const n = e.timeStamp || performance.now();
    if (taps.length && n - taps[taps.length - 1] > 450) taps = [];
    taps.push(n);
    while (n - taps[0] > 1000) taps.shift();
    if (taps.length >= 3) { taps = []; endReel(); }
  });
  scroller.addEventListener('wheel', () => { if (S.reel) endReel(); else if (S.playing) stopPlay(); }, { passive: true });
  const reelBtn = DOC.getElementById('drReel');
  if (reelBtn) reelBtn.addEventListener('click', () => (S.reel ? endReel() : startReel()));
  /* the intro: the reel plays by itself when the room opens (the owner 12-17: "I want the reel to play as the intro ... Don't make me
   * just click a button"), ONCE per app open (owner 12-22: "there shouldn't be the animations over and over after I go back and forth,
   * one time only"; renaissance/once.js key 'reel:dataroom'): a Back, a swipe back, the phone's back/forward cache or a return from a
   * hub opens straight on the feed (the Reel button still plays it on a tap). Under the Data tab's intro (?intro=1, in its frame) the
   * Data page has already decided, so it plays. ?reel=0, a link to one scene (#feed) and reduced motion open straight on the feed;
   * three quick taps skip (no Skip on screen, owner 12-18). */
  const rq = Q.get('reel'), rm = W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (INTRO) { DOC.documentElement.classList.add('dr-intro'); try { if (W.OlyOnce) W.OlyOnce.mark('reel:dataroom'); } catch (e) { /* */ } }   // the Data intro IS the reel: the room does not replay it
  const fresh = () => { try { return !W.OlyOnce || W.OlyOnce.first('reel:dataroom'); } catch (e) { return true; } };
  if (rq === '1' || INTRO || (rq !== '0' && !want && !rm && !S.off && fresh())) startReel();
  if (INTRO && !S.reel) introSay('intro-done');     // no reel here (a still phone, no scenes): give the Data page back at once
  W.addEventListener('pagehide', () => { if (S.reel && !INTRO) endReel(); });   // leaving mid-reel: a return shows the feed, not half a reel
  DOC.addEventListener('keydown', (e) => {
    if (S.reel) { endReel(); if (e.key === 'Escape' || e.key === ' ') { e.preventDefault(); return; } }
    if (e.key === 'ArrowDown' || e.key === 'PageDown') { e.preventDefault(); stopPlay(); go(S.active + 1); }
    if (e.key === 'ArrowUp' || e.key === 'PageUp') { e.preventDefault(); stopPlay(); go(S.active - 1); }
  });
  DOC.documentElement.classList.add('dr-ready');
}
function go(i) { if (i >= 0 && i < S.defs.length) S.secs[i].scrollIntoView({ behavior: S.off ? 'auto' : 'smooth' }); }
function nextScene() { S.playT = performance.now(); go((S.active + 1) % S.defs.length); }
function startPlay() { S.playing = true; S.playEvery = 6500; S.playT = performance.now(); DOC.getElementById('drPlay').setAttribute('aria-pressed', 'true'); }
function stopPlay() { S.playing = false; const p = DOC.getElementById('drPlay'); if (p) p.setAttribute('aria-pressed', 'false'); }

/* ------------------------------------------------------------------------------------------------ the reel */
/* The reference edit itself: every scene in turn, cut on the clip's own rhythm (0.5-1.1 s each, the starburst longest), a short flash on
 * each cut, then back to the feed with the HUD fading in. The room's intro: plays by itself on every open (never with reduced motion or
 * tier off) and from the Reel button; three quick taps (or a key) skip it, a touch or a swipe does not, and nothing on screen says skip
 * (owner 12-18: the Reel button hides while it plays, the feed holds still under it). It opens from black (the first scene builds up from
 * its own start). Every scene is built and its shaders compiled first, one per frame (the feed's scene keeps
 * moving meanwhile), so the cuts never stutter. A scene may set reelAt (seconds into its own motion the cut starts at; default 0.9). */
const REEL = { pulse: 1.1, signals: 0.55, vortex: 0.6, ring: 0.55, field: 1.0, brain: 0.65, feed: 0.55, tree: 0.5, city: 0.7, tunnel: 0.55, globe: 0.6 };
const REEL_OPEN = 0.2;
function reelPlan() {
  const seq = []; let at = 0;
  S.defs.forEach((d, i) => {
    const b = S.built.get(i); if (b && b.failed) return;
    let seg = REEL[d.id] || 0.6, lead = d.reelAt != null ? d.reelAt : 0.9;
    if (!seq.length && lead > REEL_OPEN) { seg += lead - REEL_OPEN; lead = REEL_OPEN; }
    seq.push({ i, at, seg, lead }); at += seg;
  });
  return { seq, total: at };
}
function reelBtn(on) {   // never a Skip (owner 12-18): while the reel plays the button is hidden (.dr-reeling .dr-reel), after it says Reel again
  const rb = DOC.getElementById('drReel'); if (!rb) return;
  rb.textContent = 'Reel'; rb.setAttribute('aria-label', 'Play the reel: every scene in 8 seconds');
}
function startReel() {
  if (S.off || S.reel || REC || !S.defs.length) return;
  stopPlay();
  S.canvas.style.opacity = S.canvas.style.transform = ''; S.op = 1;
  S.reel = { t0: 0, k: -1, seq: null }; prepare(S.defs.map((_, i) => i));
  DOC.documentElement.classList.add('dr-reeling'); reelBtn(true);
  try { S.renderer.setRenderTarget(null); S.renderer.clear(); } catch (e) { /* */ }   // black while the scenes get ready
}
function reelFrame(now, dt) {
  const R = S.reel;
  if (S.prep && prepSome()) return true;            // nothing drawn meanwhile: the screen stays black, no build stutter shows
  if (!R.seq) Object.assign(R, reelPlan());
  if (!R.t0) { R.t0 = now; introSay('intro-start'); }   // the clock starts on the first drawn frame, not inside a compile
  const el = (now - R.t0) / 1000, k = R.seq.findIndex((x) => el < x.at + x.seg);
  if (k < 0) { endReel(); return false; }
  const x = R.seq[k], local = el - x.at;
  if (k !== R.k) { R.k = k; S.count.textContent = `${String(x.i + 1).padStart(2, '0')} / ${String(S.defs.length).padStart(2, '0')}`; }
  flashEl.style.opacity = local < 0.09 && k > 0 ? String(0.6 * (1 - local / 0.09)) : '0';
  render(x.i, x.lead + local, dt);
  return true;
}
function endReel() {
  if (!S.reel) return;
  S.reel = null; if (flashEl) flashEl.style.opacity = '';
  introSay('intro-done');
  DOC.documentElement.classList.remove('dr-reeling'); reelBtn(false);
  for (const [j, b] of S.built) if (S.lite && Math.abs(j - S.active) > 1) drop(j); else if (j !== S.active && b._fill) { b._fill = 0; b._fx = false; if (b.camera) b.camera.updateProjectionMatrix(); }
  if (S.active >= 0) S.count.textContent = `${String(S.active + 1).padStart(2, '0')} / ${String(S.defs.length).padStart(2, '0')}`;
  S.t0 = performance.now(); cut();
}

/* ------------------------------------------------------------------------------------------------ film mode (tools/films/rec.js) */
function startFilm() {
  DOC.documentElement.classList.add('dr-film', 'dr-ready');
  if (LOOK) DOC.documentElement.classList.add('dr-reeling', 'dr-intro');   // the intro reel's look: words and top bar hidden
  const order = (Q.get('order') || '').split(',').filter(Boolean).map((id) => S.defs.findIndex((d) => d.id === id)).filter((i) => i >= 0);
  const seq = order.length ? order : S.defs.map((_, i) => i);
  const seg = +(Q.get('seg') || 3.2), lead = +(Q.get('lead') || 0.6);
  const scroller = DOC.getElementById('drScroll');
  let cur = -1;
  /* the plan: fixed segments, or the reel's own cut rhythm (?reel=1) */
  const own = LOOK && !Q.has('lead');   // look=reel: each scene starts where the intro reel cuts into it (its reelAt)
  const plan = Q.get('reel') === '1' && !order.length ? reelPlan().seq
    : seq.map((i, k) => ({ i, at: k * seg, seg, lead: own ? (S.defs[i].reelAt != null ? S.defs[i].reelAt : 0.9) : lead }));
  const flash = Q.get('flash') !== '0';
  const total = plan.length ? plan[plan.length - 1].at + plan[plan.length - 1].seg : 0;
  W.FILM = { seq: plan.map((x) => S.defs[x.i].id), seg, secs: total };
  W.F = (t) => {
    let k = plan.findIndex((x) => t < x.at + x.seg); if (k < 0) k = plan.length - 1;
    const x = plan[k], i = x.i, local = t - x.at;
    if (i !== cur) {
      for (const [j] of S.built) if (j !== i) drop(j);
      cur = i; S.active = i; scroller.scrollTop = S.secs[i].offsetTop;
      S.count.textContent = `${String(i + 1).padStart(2, '0')} / ${String(S.defs.length).padStart(2, '0')}`;
    }
    flashEl.style.opacity = flash && local < 0.1 && k > 0 ? String(0.6 * (1 - local / 0.1)) : '0';
    render(i, local + x.lead, 1 / 60);
  };
  if (plan.length) build(plan[0].i);
  W.READY = true;
}
