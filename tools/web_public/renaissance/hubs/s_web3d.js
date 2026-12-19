/* Scout hub · the 3D web of the vault (day-1219-scoutweb3d; owner 12-19: "every fact the Scout knows as a star ... spiders walking the links").
 *
 * Loaded lazily when the "3D web" button on hubs/scout.html is tapped (never at page load). One full-screen three.js view built the way
 * hubs.js builds a hub: OlyPerf.gl budget, DPR caps (phone 3x, computer 2x, lite 1.5x), 2-4 sample MSAA on a half-float target, half-
 * resolution bloom, the loop on OlyPerf.raf (held while an intro film plays), everything disposed on close.
 *
 * Data: nq/hubs/crawler.json "memory" (the Scout's facts) only. Every fact is a star coloured by its source (filings cyan, Fed orange,
 * yields silver, NQ violet), clustered by source, joined by silk (same company, same source, time order). Three small spiders walk the
 * silk (hunter, diver, sentinel). Drag turns, pinch / wheel zooms, a tap opens a sheet with the fact text (set as text, never markup)
 * and its source. Close, Esc, or the phone's back returns to the hive.
 * Reads no account file. Shows no amount of money of the owner's: only the filings' own words.
 */
import * as THREE from '../../jarvis/three.module.min.js';
import { EffectComposer } from '../../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../../olympus/three-addons/RenderPass.js';
import { UnrealBloomPass } from '../../olympus/three-addons/UnrealBloomPass.js';

THREE.ColorManagement.enabled = false;

const W = window, DOC = document, Q = new URLSearchParams(location.search);
const P = () => W.OlyPerf || null;
const tier = () => Q.get('tier') || (P() && P().tier) || 'full';
const reducedMotion = () => { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const phone = () => { try { return W.matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 600; } catch (e) { return false; } };
const dprMax = (lite) => (lite ? 1.5 : phone() ? 3 : 2);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const isLight = () => DOC.documentElement.getAttribute('data-theme') === 'light';

/* source groups: the colours the owner picked (12-19) */
const GROUPS = {
  filings: { name: 'Filings', hex: 0x45D3FF, css: '#45D3FF', light: '#0A8DBB' },
  fed: { name: 'Fed', hex: 0xFF8A3D, css: '#FF8A3D', light: '#D9680B' },
  yields: { name: 'Yields', hex: 0xDDE3EC, css: '#DDE3EC', light: '#5B6677' },
  nq: { name: 'NQ', hex: 0xB18CFF, css: '#B18CFF', light: '#6D3FD1' },
  earnings: { name: 'Earnings', hex: 0x4D8DFF, css: '#4D8DFF', light: '#2459C9' },
  fedspeak: { name: 'Fed speak', hex: 0x57E389, css: '#57E389', light: '#1E8A4C' },
  auctions: { name: 'Auctions', hex: 0xFF6FAE, css: '#FF6FAE', light: '#C22F72' },
  jobs: { name: 'Jobs and prices', hex: 0xFF5A5F, css: '#FF5A5F', light: '#C42B30' },
  other: { name: 'Other', hex: 0xF2F5FF, css: '#F2F5FF', light: '#3A4252' },
};
const SPIDERS = [{ name: 'hunter', hex: 0xFF5A5F }, { name: 'diver', hex: 0x4D8DFF }, { name: 'sentinel', hex: 0x57E389 }, { name: 'courier', hex: 0xFF6FAE }];
const groupOf = (src) => {
  const s = String(src || '').toUpperCase();
  if (s.indexOf('EARNINGS') >= 0) return 'earnings';
  if (s.indexOf('FED SPEAK') >= 0 || s.indexOf('SPEECH') >= 0) return 'fedspeak';
  if (s.indexOf('AUCTION') >= 0) return 'auctions';
  if (s.indexOf('JOBS') >= 0 || s.indexOf('CPI') >= 0 || s.indexOf('BLS') >= 0) return 'jobs';
  if (/\b10-[KQ]\b|\b8-K\b|\b20-F\b/.test(s)) return 'filings';
  if (s.indexOf('FOMC') >= 0 || s.indexOf('FED') >= 0) return 'fed';
  if (s.indexOf('UST') >= 0 || s.indexOf('YIELD') >= 0 || s.indexOf('TREASURY') >= 0) return 'yields';
  if (s.indexOf('NQ') >= 0) return 'nq';
  return 'other';
};

function rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function hash(str) { let h = 2166136261; for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }

function glowTexture(size = 64) {
  const c = DOC.createElement('canvas'); c.width = c.height = size;
  const g = c.getContext('2d'), r = size / 2, gr = g.createRadialGradient(r, r, 0, r, r, r);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.22, 'rgba(255,255,255,0.9)');
  gr.addColorStop(0.5, 'rgba(255,255,255,0.2)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(c); t.needsUpdate = true; return t;
}

/* ----------------------------------------------------------------------------------------------- the graph */
export function buildGraph(data) {
  const mem = (data && Array.isArray(data.memory) ? data.memory : []).filter((m) => m && typeof m.t === 'string' && m.t);
  const docs = {}; (data && data.docs || []).forEach((d) => { if (d && d.short) docs[d.short] = d; });
  const nodes = mem.map((m, i) => ({ i, id: String(m.id || i), t: m.t, src: String(m.src || ''), d: String(m.d || m.first || ''), g: groupOf(m.src), co: '', x: 0, y: 0, z: 0 }));
  nodes.forEach((n) => { const mm = /^([A-Z0-9.]+)\s+(10-[KQ]|8-K)/.exec(n.src.toUpperCase()); n.co = mm ? mm[1] : n.src.toUpperCase(); });
  /* cluster layout: groups at fixed spots; filings split by company on a small shell around the filings centre */
  const spots = { filings: [-0.2, 0.05, 0.1, 1.0], fed: [1.15, -0.55, 0.15, 0.34], yields: [1.1, 0.7, -0.5, 0.34], nq: [0.2, -0.15, -1.25, 0.42], other: [-1.3, -0.7, -0.6, 0.3],
    earnings: [-0.85, 0.95, 0.6, 0.32], fedspeak: [1.5, -0.1, 0.8, 0.3], auctions: [0.85, 1.3, 0.3, 0.26], jobs: [-0.4, -1.2, 0.75, 0.28] };
  const byGroup = {}; nodes.forEach((n) => { (byGroup[n.g] = byGroup[n.g] || []).push(n); });
  Object.keys(byGroup).forEach((gk) => {
    const list = byGroup[gk], sp = spots[gk], R = sp[3], r = rng(hash(gk) + list.length);
    const cos = []; list.forEach((n) => { if (cos.indexOf(n.co) < 0) cos.push(n.co); });
    list.forEach((n) => {
      let cx = sp[0], cy = sp[1], cz = sp[2], rr = R * 0.55;
      if (gk === 'filings' && cos.length > 1) {                                   // one lobe per company: Fibonacci shell
        const k = cos.indexOf(n.co), phi = Math.acos(1 - 2 * (k + 0.5) / cos.length), th = Math.PI * (1 + Math.sqrt(5)) * (k + 0.5);
        cx += R * 0.78 * Math.sin(phi) * Math.cos(th); cy += R * 0.78 * Math.cos(phi); cz += R * 0.78 * Math.sin(phi) * Math.sin(th); rr = R * 0.2;
      }
      const u = r() * Math.PI * 2, v = Math.acos(2 * r() - 1), q = rr * Math.cbrt(r());
      n.x = cx + q * Math.sin(v) * Math.cos(u); n.y = cy + q * Math.cos(v); n.z = cz + q * Math.sin(v) * Math.sin(u);
    });
  });
  /* silk: same company in time order (id order within one date), then the companies of a source in a ring, then the sources to each other */
  const edges = [], seen = new Set();
  const link = (a, b, kind) => { if (a === b) return; const k = a < b ? a + '|' + b : b + '|' + a; if (seen.has(k)) return; seen.add(k); edges.push({ a, b, kind }); };
  const ord = (a, b) => (a.d < b.d ? -1 : a.d > b.d ? 1 : a.i - b.i);
  const byCo = {}; nodes.forEach((n) => { (byCo[n.g + '|' + n.co] = byCo[n.g + '|' + n.co] || []).push(n); });
  Object.keys(byCo).forEach((k) => { const l = byCo[k].slice().sort(ord); for (let j = 1; j < l.length; j++) link(l[j - 1].i, l[j].i, 'co'); });
  Object.keys(byGroup).forEach((gk) => {
    const heads = []; const seenCo = new Set();
    byGroup[gk].slice().sort(ord).forEach((n) => { if (!seenCo.has(n.co)) { seenCo.add(n.co); heads.push(n); } });
    for (let j = 1; j < heads.length; j++) link(heads[j - 1].i, heads[j].i, 'src');
    if (heads.length > 2) link(heads[heads.length - 1].i, heads[0].i, 'src');
  });
  const first = (gk) => (byGroup[gk] || []).slice().sort(ord)[0];
  [['filings', 'nq'], ['nq', 'yields'], ['yields', 'fed'], ['fed', 'filings'], ['earnings', 'filings'], ['fedspeak', 'fed'], ['auctions', 'yields'], ['jobs', 'nq']].forEach((p) => { const a = first(p[0]), b = first(p[1]); if (a && b) link(a.i, b.i, 'time'); });
  /* adjacency, so a spider walks from star to star along the silk */
  const adj = nodes.map(() => []); edges.forEach((e, k) => { adj[e.a].push({ to: e.b, k }); adj[e.b].push({ to: e.a, k }); });
  return { nodes, edges, adj, docs, groups: byGroup };
}

/* ----------------------------------------------------------------------------------------------- the view */
let LIVE = null;

export async function open() {
  if (LIVE) return LIVE;
  const L = LIVE = { dead: false, stop: null, listeners: [] };
  const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); L.listeners.push(() => t.removeEventListener(ev, fn, o)); };
  const el = (tag, cls, txt) => { const e = DOC.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };

  const root = el('div', 'w3-root'); root.setAttribute('role', 'dialog'); root.setAttribute('aria-modal', 'true'); root.setAttribute('aria-label', 'The web of the vault in 3D');
  const canvas = el('canvas', 'w3-gl'); canvas.setAttribute('aria-hidden', 'true');
  const head = el('header', 'w3-top');
  const title = el('div', 'w3-title'); title.appendChild(el('b', '', 'The web')); const sub = el('span', 'w3-sub', 'opening'); title.appendChild(sub);
  const thm = el('button', 'w3-b w3-thm', 'Light'); thm.type = 'button'; thm.setAttribute('aria-label', 'Switch light or dark');
  const close = el('button', 'w3-b w3-x', 'Close'); close.type = 'button'; close.setAttribute('aria-label', 'Close the web');
  head.appendChild(title); head.appendChild(thm); head.appendChild(close);
  const legend = el('ul', 'w3-legend'); legend.setAttribute('aria-label', 'Colours');
  const hint = el('p', 'w3-hint', 'Drag to turn · pinch to zoom · tap a star');
  const fail = el('p', 'w3-fail'); fail.hidden = true;
  const tags = el('div', 'w3-tags');
  const sheet = el('section', 'w3-sheet'); sheet.hidden = true; sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-label', 'A fact');
  const sTag = el('p', 'w3-stag'), sText = el('p', 'w3-stext'), sSrc = el('p', 'w3-ssrc'), sX = el('button', 'w3-b w3-sx', 'Done'); sX.type = 'button';
  const sIn = el('div', 'w3-sin'); sIn.appendChild(sTag); sIn.appendChild(sText); sIn.appendChild(sSrc); sIn.appendChild(sX); sheet.appendChild(sIn);
  [canvas, tags, head, legend, hint, fail, sheet].forEach((n) => root.appendChild(n));
  DOC.body.appendChild(root);
  DOC.documentElement.classList.add('w3-open');
  W.WEB3D = { ready: false, frames: 0, nodes: 0, edges: 0, error: '', picked: '', tier: tier(), probe: null };

  let closed = false;
  const shut = (fromPop) => {
    if (closed) return; closed = true;
    L.dead = true; if (L.stop) { try { L.stop(); } catch (e) { /* */ } }
    L.listeners.forEach((f) => { try { f(); } catch (e) { /* */ } });
    try { L.dispose && L.dispose(); } catch (e) { /* */ }
    root.remove(); DOC.documentElement.classList.remove('w3-open'); LIVE = null; W.WEB3D = null;
    if (!fromPop) { try { if (history.state && history.state.w3d) history.back(); } catch (e) { /* */ } }
    const b = DOC.getElementById('crWeb3d'); if (b) { b.setAttribute('aria-expanded', 'false'); try { b.focus({ preventScroll: true }); } catch (e) { /* */ } }
  };
  L.close = shut;
  try { history.pushState({ w3d: 1 }, ''); } catch (e) { /* */ }
  on(W, 'popstate', () => shut(true));
  on(DOC, 'keydown', (e) => { if (e.key === 'Escape') { if (!sheet.hidden) { sheet.hidden = true; } else shut(false); } });
  on(close, 'click', () => shut(false));
  on(sX, 'click', () => { sheet.hidden = true; });
  on(thm, 'click', () => { const b = DOC.getElementById('thm-btn'); if (b) b.click(); });
  try { close.focus({ preventScroll: true }); } catch (e) { /* */ }

  /* data */
  let data;
  try { const r = await fetch('../../nq/hubs/crawler.json', { cache: 'no-cache' }); if (!r.ok) throw new Error('crawler.json ' + r.status); data = await r.json(); }
  catch (e) { W.WEB3D.error = String(e && e.message || e); fail.textContent = 'The vault could not be read right now.'; fail.hidden = false; sub.textContent = 'waiting'; return L; }
  if (L.dead) return L;
  const G = buildGraph(data);
  W.WEB3D.nodes = G.nodes.length; W.WEB3D.edges = G.edges.length;
  sub.textContent = G.nodes.length + ' facts · ' + G.edges.length + ' silk links';
  if (!G.nodes.length) { fail.textContent = 'The vault is empty so far.'; fail.hidden = false; return L; }

  const lite = tier() === 'lite', still = (tier() === 'off' && !(P() && P().why === 'reduced-motion')) || Q.get('still') === '1', calm = reducedMotion();
  const gctx = (P() && P().gl) ? P().gl(canvas, { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false })
    : (canvas.getContext('webgl2') || canvas.getContext('webgl'));
  if (!gctx) { fail.textContent = '3D is resting on this phone right now'; fail.hidden = false; return L; }

  let renderer, composer, bloom, rt;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, context: gctx, antialias: false, alpha: false, powerPreference: 'high-performance' });
    renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping;
    const want = Math.min(W.devicePixelRatio || 1, dprMax(lite));
    const msaa = !lite && renderer.capabilities.isWebGL2 ? Math.min(want > 2.2 ? 2 : 4, renderer.capabilities.maxSamples || 0) : 0;
    rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: msaa });
    composer = new EffectComposer(renderer, rt);
  } catch (e) { W.WEB3D.error = String(e && e.message || e); fail.textContent = '3D could not start on this phone'; fail.hidden = false; return L; }

  /* scene */
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(46, 1, 0.05, 60), glow = glowTexture(64);
  const N = G.nodes.length, light0 = isLight();
  const sprites = new THREE.Group(); scene.add(sprites);
  const center = new THREE.Vector3(); G.nodes.forEach((n) => center.add(new THREE.Vector3(n.x, n.y, n.z))); center.multiplyScalar(1 / N);
  const colOf = (n, lt) => new THREE.Color(lt ? GROUPS[n.g].light : GROUPS[n.g].css);

  /* stars: one Points, a soft sprite each (size in pixels, so a star reads the same on a phone and a monitor) */
  const starGeo = new THREE.BufferGeometry(), sp = new Float32Array(N * 3), sc = new Float32Array(N * 3), sz = new Float32Array(N), ph = new Float32Array(N);
  G.nodes.forEach((n, i) => { sp[i * 3] = n.x; sp[i * 3 + 1] = n.y; sp[i * 3 + 2] = n.z; sz[i] = 1; ph[i] = (hash(n.id) % 1000) / 1000 * 6.283; });
  starGeo.setAttribute('position', new THREE.BufferAttribute(sp, 3)); starGeo.setAttribute('color', new THREE.BufferAttribute(sc, 3));
  starGeo.setAttribute('size', new THREE.BufferAttribute(sz, 1)); starGeo.setAttribute('ph', new THREE.BufferAttribute(ph, 1));
  const starMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uPx: { value: 1 }, uT: { value: 0 }, uSel: { value: -1 }, uTex: { value: glow }, uBoost: { value: 1 } },
    vertexShader: 'attribute float size; attribute float ph; attribute vec3 color; varying vec3 vC; varying float vA; uniform float uPx; uniform float uT; uniform float uBoost;\n' +
      'void main(){ vC = color; vec4 mv = modelViewMatrix * vec4(position,1.0); float tw = 0.82 + 0.18 * sin(uT * 1.7 + ph);\n' +
      ' vA = tw; gl_PointSize = size * uPx * tw * uBoost * (9.0 / -mv.z) * 4.6; gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform sampler2D uTex; varying vec3 vC; varying float vA; void main(){ vec4 t = texture2D(uTex, gl_PointCoord); gl_FragColor = vec4(vC * (0.55 + t.a * 0.9) * vA, t.a); }',
  });
  const stars = new THREE.Points(starGeo, starMat); stars.frustumCulled = false; scene.add(stars);

  /* silk: one LineSegments, brighter for the same company, soft for the long links */
  const eN = G.edges.length, ep = new Float32Array(eN * 6), ec = new Float32Array(eN * 6);
  G.edges.forEach((e, k) => { const a = G.nodes[e.a], b = G.nodes[e.b]; ep.set([a.x, a.y, a.z, b.x, b.y, b.z], k * 6); });
  const silkGeo = new THREE.BufferGeometry(); silkGeo.setAttribute('position', new THREE.BufferAttribute(ep, 3)); silkGeo.setAttribute('color', new THREE.BufferAttribute(ec, 3));
  const silkMat = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  const silk = new THREE.LineSegments(silkGeo, silkMat); silk.frustumCulled = false; scene.add(silk);

  /* a faint dust of background stars so the dark has depth (a dark view only) */
  const dN = lite ? 90 : 220, dp = new Float32Array(dN * 3), dr = rng(7);
  for (let i = 0; i < dN; i++) { const u = dr() * 6.283, v = Math.acos(2 * dr() - 1), r = 3.4 + dr() * 3.2; dp[i * 3] = r * Math.sin(v) * Math.cos(u); dp[i * 3 + 1] = r * Math.cos(v); dp[i * 3 + 2] = r * Math.sin(v) * Math.sin(u); }
  const dustGeo = new THREE.BufferGeometry(); dustGeo.setAttribute('position', new THREE.BufferAttribute(dp, 3));
  const dustMat = new THREE.PointsMaterial({ size: 1.4, sizeAttenuation: false, color: 0x9AA6BA, transparent: true, opacity: 0.35, depthWrite: false });
  const dust = new THREE.Points(dustGeo, dustMat); scene.add(dust);

  /* spiders: a body, a glow, eight legs that step; each walks the silk from star to star */
  const spiders = SPIDERS.slice(0, N > 30 ? 3 : 2).map((s, k) => {
    const g = new THREE.Group(), col = new THREE.Color(s.hex);
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.022, 10, 8), new THREE.MeshBasicMaterial({ color: col }));
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.014, 8, 6), new THREE.MeshBasicMaterial({ color: col })); head.position.set(0.026, 0, 0);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: col, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.8 })); halo.scale.setScalar(0.19);
    const legGeo = new THREE.BufferGeometry(); const lp = new Float32Array(8 * 3 * 2 * 3); legGeo.setAttribute('position', new THREE.BufferAttribute(lp, 3));
    const legs = new THREE.LineSegments(legGeo, new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.95, depthWrite: false })); legs.frustumCulled = false;
    g.add(legs); g.add(body); g.add(head); g.add(halo); scene.add(g);
    const start = (k * 17) % N;
    return { s, g, legs, lp, halo, at: start, from: start, to: start, k: 1, speed: 0.34 + k * 0.07, prev: -1, heading: new THREE.Vector3(1, 0, 0), trail: [] };
  });
  const R = rng(1219);                                                            // seeded: the spiders walk the same way on every open
  const pickNext = (sp0) => {
    const opts = G.adj[sp0.to]; if (!opts.length) return;
    const fresh = opts.filter((o) => o.to !== sp0.prev); const o = (fresh.length ? fresh : opts)[Math.floor(R() * (fresh.length ? fresh.length : opts.length))];
    sp0.prev = sp0.to; sp0.from = sp0.to; sp0.to = o.to; sp0.k = 0;
  };
  spiders.forEach((s0) => pickNext(s0));
  const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _d = new THREE.Vector3(), _u = new THREE.Vector3(), _n = new THREE.Vector3();
  const stepSpider = (s0, dt, t) => {
    const A = G.nodes[s0.from], B = G.nodes[s0.to]; _a.set(A.x, A.y, A.z); _b.set(B.x, B.y, B.z);
    const len = Math.max(0.05, _a.distanceTo(_b)); s0.k += dt * s0.speed / (len + 0.25) * 1.6;
    if (s0.k >= 1) { s0.k = 0; pickNext(s0); return stepSpider(s0, 0, t); }
    const e = s0.k * s0.k * (3 - 2 * s0.k), x = _a.x + (_b.x - _a.x) * e, y = _a.y + (_b.y - _a.y) * e, z = _a.z + (_b.z - _a.z) * e;
    s0.g.position.set(x, y, z);
    _d.copy(_b).sub(_a).normalize(); s0.heading.lerp(_d, 0.2).normalize();
    s0.g.quaternion.setFromUnitVectors(_u.set(1, 0, 0), s0.heading);
    /* legs (local space): four a side, alternate pairs lift as it steps */
    const lp = s0.lp, ph0 = t * 9 + s0.s.hex % 7; let o = 0;
    for (let side = -1; side <= 1; side += 2) for (let j = 0; j < 4; j++) {
      const ox = 0.014 - j * 0.012, sw = Math.sin(ph0 + j * 1.6 + (side > 0 ? 3.14 : 0)) * 0.012, lift = Math.max(0, Math.sin(ph0 + j * 1.6 + (side > 0 ? 3.14 : 0))) * 0.012;
      const kx = ox + sw * 0.5, ky = 0.026 + lift, kz = side * 0.04, fx = ox + sw + (j < 2 ? 0.014 : -0.014), fy = -0.004 + lift * 0.4, fz = side * 0.062;
      lp[o++] = ox; lp[o++] = 0; lp[o++] = side * 0.012; lp[o++] = kx; lp[o++] = ky; lp[o++] = kz;
      lp[o++] = kx; lp[o++] = ky; lp[o++] = kz; lp[o++] = fx; lp[o++] = fy; lp[o++] = fz;
    }
    s0.legs.geometry.attributes.position.needsUpdate = true;
    /* the star it is standing on glows a little brighter */
    s0.at = s0.k < 0.5 ? s0.from : s0.to;
  };

  /* colours that follow the theme */
  const mats = { light: null };
  const paint = () => {
    const lt = isLight(); mats.light = lt;
    G.nodes.forEach((n, i) => { const c = colOf(n, lt); sc[i * 3] = c.r; sc[i * 3 + 1] = c.g; sc[i * 3 + 2] = c.b; });
    starGeo.attributes.color.needsUpdate = true;
    G.edges.forEach((e, k) => {
      const a = G.nodes[e.a], b = G.nodes[e.b], ca = colOf(a, lt), cb = colOf(b, lt);
      const kk = e.kind === 'co' ? 0.62 : e.kind === 'src' ? 0.42 : 0.28, kf = lt ? 0.82 : 1;
      ec.set([ca.r * kk * kf, ca.g * kk * kf, ca.b * kk * kf, cb.r * kk * kf, cb.g * kk * kf, cb.b * kk * kf], k * 6);
    });
    silkGeo.attributes.color.needsUpdate = true;
    starMat.blending = lt ? THREE.NormalBlending : THREE.AdditiveBlending; starMat.needsUpdate = true;
    silkMat.blending = lt ? THREE.NormalBlending : THREE.AdditiveBlending; silkMat.opacity = lt ? 0.7 : 0.9; silkMat.needsUpdate = true;
    dust.visible = !lt; renderer.setClearColor(lt ? 0xF6F4EF : 0x040506, 1);
    if (bloom) bloom.strength = lt ? 0 : (lite ? 0.8 : 1.0) * 0.9;
    root.classList.toggle('is-light', lt); thm.textContent = lt ? 'Dark' : 'Light';
    legend.querySelectorAll('i').forEach((i) => { const g = GROUPS[i.getAttribute('data-g')]; if (g) i.style.background = lt ? g.light : g.css; });
    starMat.uniforms.uBoost.value = lt ? 0.95 : 1;
  };
  composer.addPass(new RenderPass(scene, camera));
  bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.9, 0.55, 0.12);
  const ss = bloom.setSize.bind(bloom), bk = lite ? 0.35 : 0.5; bloom.setSize = (w, h) => ss(Math.max(4, Math.round(w * bk)), Math.max(4, Math.round(h * bk)));
  composer.addPass(bloom);

  /* legend + cluster tags (names only: no numbers of money) */
  Object.keys(G.groups).forEach((gk) => {
    const li = el('li'), dot = el('i'); dot.setAttribute('data-g', gk); li.appendChild(dot); li.appendChild(el('span', '', GROUPS[gk].name + ' ' + G.groups[gk].length)); legend.appendChild(li);
  });
  const tagEls = Object.keys(G.groups).map((gk) => {
    const list = G.groups[gk], c = new THREE.Vector3(); list.forEach((n) => c.add(_n.set(n.x, n.y, n.z))); c.multiplyScalar(1 / list.length);
    const t = el('div', 'w3-tag', GROUPS[gk].name); t.setAttribute('data-g', gk); tags.appendChild(t); return { t, p: c, gk };
  });

  /* size per star: more silk = a bigger star; the picked one grows */
  const sizeBase = G.nodes.map((n, i) => 0.9 + Math.min(0.7, G.adj[i].length * 0.18));
  let sel = -1;
  const setSizes = () => { G.nodes.forEach((n, i) => { sz[i] = sizeBase[i] * (i === sel ? 1.9 : 1); }); starGeo.attributes.size.needsUpdate = true; };
  setSizes();

  /* orbit: drag turns, pinch / wheel zooms, a flick keeps turning */
  const O = { yaw: 0.6, pitch: 0.28, dist: 1, vy: 0, vp: 0, down: new Map(), pinch: 0, tap: null, minD: 0.3, maxD: 1.7, spin: calm ? 0 : 0.045 };
  let w = 1, h = 1, dpr = 1, dprCap = 3, tuned = 0;
  const sizeIt = () => {
    const vv = W.visualViewport; w = Math.max(1, Math.round(vv ? vv.width : innerWidth)); h = Math.max(1, Math.round(innerHeight));
    dpr = Math.min(W.devicePixelRatio || 1, dprMax(lite), dprCap);
    renderer.setPixelRatio(dpr); renderer.setSize(w, h, false); composer.setPixelRatio(dpr); composer.setSize(w, h);
    camera.aspect = w / h; let rad = 0.5; G.nodes.forEach((n) => { rad = Math.max(rad, Math.hypot(n.x - center.x, n.y - center.y, n.z - center.z)); });
    const hf = Math.atan(Math.tan(23 * Math.PI / 180) * Math.min(1, camera.aspect)); O.fit = rad * 0.98 / Math.sin(hf);   // the whole web fits the narrower side      // a tall phone sees less width: stand back
    camera.updateProjectionMatrix(); starMat.uniforms.uPx.value = dpr * Math.min(1.25, Math.max(0.8, Math.min(w, h) / 420));
    if (still) draw(0, 0);
  };
  const proj = new THREE.Vector3();
  const pick = (cx, cy) => {
    let best = -1, bd = 1e9; const rad = phone() ? 30 : 20;
    for (let i = 0; i < N; i++) {
      proj.set(G.nodes[i].x, G.nodes[i].y, G.nodes[i].z).project(camera); if (proj.z > 1) continue;
      const dx = (proj.x * 0.5 + 0.5) * w - cx, dy = (-proj.y * 0.5 + 0.5) * h - cy, d = Math.hypot(dx, dy) - (proj.z * 3);
      if (d < bd) { bd = d; best = i; }
    }
    return bd <= rad ? best : -1;
  };
  const showFact = (i) => {
    sel = i; setSizes();
    if (i < 0) { sheet.hidden = true; return; }
    const n = G.nodes[i], doc = G.docs[n.src], g = GROUPS[n.g];
    sTag.textContent = g.name + ' · ' + n.src; sTag.style.setProperty('--c', isLight() ? g.light : g.css);
    sText.textContent = n.t;                                                      // text, never markup
    const bits = []; if (doc && doc.title) bits.push(String(doc.title)); if (doc && doc.sub) bits.push(String(doc.sub)); else if (n.d) bits.push('Collected ' + n.d);
    sSrc.textContent = 'Source: ' + (bits.length ? bits.join(' · ') : n.src);
    sheet.hidden = false; W.WEB3D.picked = n.id;
    if (still) draw(0, 0);
  };
  on(canvas, 'pointerdown', (e) => { try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* */ } O.down.set(e.pointerId, { x: e.clientX, y: e.clientY }); O.tap = O.down.size === 1 ? { x: e.clientX, y: e.clientY, t: performance.now(), id: e.pointerId } : null; O.vy = O.vp = 0; O.pinch = 0; hint.classList.add('is-gone'); });
  on(canvas, 'pointermove', (e) => {
    const p = O.down.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY;
    if (O.down.size === 1) { const k = 4.2 / Math.max(320, w); O.yaw -= dx * k; O.pitch = clamp(O.pitch + dy * k * 0.8, -1.3, 1.3); O.vy = -dx * k; O.vp = dy * k * 0.8; }
    else if (O.down.size === 2) { const [a, b] = [...O.down.values()], d = Math.hypot(a.x - b.x, a.y - b.y); if (O.pinch) O.dist = clamp(O.dist * O.pinch / d, O.minD, O.maxD); O.pinch = d; }
    if (still) draw(0, 0);
  });
  const up = (e) => {
    const tp = O.tap; O.tap = null;
    if (e.type === 'pointerup' && tp && tp.id === e.pointerId && O.down.size === 1 && performance.now() - tp.t < 450 && Math.hypot(e.clientX - tp.x, e.clientY - tp.y) < 9) { O.vy = O.vp = 0; showFact(pick(e.clientX, e.clientY)); }
    O.down.delete(e.pointerId); O.pinch = 0;
  };
  on(canvas, 'pointerup', up); on(canvas, 'pointercancel', up); on(canvas, 'lostpointercapture', up);
  on(canvas, 'wheel', (e) => { e.preventDefault(); O.dist = clamp(O.dist * (1 + clamp(e.deltaY, -60, 60) * 0.0015), O.minD, O.maxD); if (still) draw(0, 0); }, { passive: false });

  let t = 0, frames = 0, slow = 0;
  const draw = (tt, dt) => {
    if (dt) { if (!O.down.size) { O.yaw += O.vy; O.pitch = clamp(O.pitch + O.vp, -1.3, 1.3); O.vy *= 0.93; O.vp *= 0.9; } O.yaw += O.spin * dt; }
    const d = O.dist * (O.fit || 1), yaw = O.yaw + Math.sin(tt * 0.07) * 0.06;
    camera.position.set(center.x + d * Math.cos(O.pitch) * Math.sin(yaw), center.y + d * Math.sin(O.pitch), center.z + d * Math.cos(O.pitch) * Math.cos(yaw));
    camera.lookAt(center); camera.updateMatrixWorld();
    starMat.uniforms.uT.value = tt;
    if (dt) spiders.forEach((s0) => stepSpider(s0, dt, tt)); else spiders.forEach((s0) => stepSpider(s0, 0.001, tt));
    /* cluster names pinned to their clusters */
    tagEls.forEach((g) => { proj.copy(g.p).project(camera); const vis = proj.z < 1; g.t.style.opacity = vis ? '1' : '0'; g.t.style.transform = 'translate(' + Math.round((proj.x * 0.5 + 0.5) * w) + 'px,' + Math.round((-proj.y * 0.5 + 0.5) * h) + 'px) translate(-50%,-50%)'; });
    composer.render(dt || 0.016);
    if (W.WEB3D && W.WEB3D.sample) {                                              // the test asks: how many cells of a 20 x 20 grid are lit (read in the frame it was drawn)
      W.WEB3D.sample = false; const gl = renderer.getContext(), px = new Uint8Array(4); let lit = 0, cells = 0;
      for (let a = 0; a < 20; a++) for (let b = 0; b < 20; b++) { gl.readPixels(Math.round((a + 0.5) / 20 * (gl.drawingBufferWidth - 1)), Math.round((b + 0.5) / 20 * (gl.drawingBufferHeight - 1)), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); cells++; if (px[0] + px[1] + px[2] > 70) lit++; }
      W.WEB3D.lit = lit; W.WEB3D.cells = cells;
    }
    frames++; W.WEB3D.frames = frames;
  };
  const themeObs = new MutationObserver(() => { if (mats.light !== isLight()) { paint(); if (still) draw(0, 0); } });
  themeObs.observe(DOC.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  on(W, 'resize', sizeIt); if (W.visualViewport) on(W.visualViewport, 'resize', sizeIt);
  paint(); sizeIt();

  W.WEB3D.probe = () => {                                                         // for the browser test: where a star is, and are pixels lit
    const px = []; for (let i = 0; i < N; i++) { proj.set(G.nodes[i].x, G.nodes[i].y, G.nodes[i].z).project(camera); px.push({ i, x: (proj.x * 0.5 + 0.5) * w, y: (-proj.y * 0.5 + 0.5) * h, z: proj.z }); }
    return { w, h, dpr, stars: px, spiders: spiders.length, tier: tier(), light: isLight() };
  };
  L.dispose = () => {
    try { themeObs.disconnect(); } catch (e) { /* */ }
    [starGeo, silkGeo, dustGeo].forEach((g) => g.dispose()); [starMat, silkMat, dustMat].forEach((m) => m.dispose()); glow.dispose();
    spiders.forEach((s0) => { s0.legs.geometry.dispose(); s0.g.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); }); });
    try { composer.dispose && composer.dispose(); rt.dispose(); renderer.dispose(); renderer.forceContextLoss(); } catch (e) { /* */ }
  };

  const t0 = performance.now(); let last = 0;
  const held = () => DOC.documentElement.classList.contains('oly-intro-on');
  if (still) { draw(2, 0); W.WEB3D.ready = true; sub.textContent += ' · still'; }
  else {
    const frame = (now) => {
      if (L.dead) return false;
      if (held()) { last = 0; return; }
      const tt = (now - t0) / 1000, dt = last ? Math.min(0.1, tt - last) : 1 / 60; last = tt; t = tt;
      draw(tt, dt);
      if (!W.WEB3D.ready && frames > 2) W.WEB3D.ready = true;
      if (dt > 0.04 && ++slow > 20 && dpr > 1.3) { slow = 0; dprCap = Math.max(1.3, dpr - 0.35); tuned++; sizeIt(); } else if (dt < 0.03 && slow > 0) slow--;
    };
    L.stop = P() && P().raf ? P().raf(frame, { el: canvas, always: calm }) : (() => { let alive = true; const f = (n) => { if (!alive) return; if (frame(n) !== false) requestAnimationFrame(f); }; requestAnimationFrame(f); return () => { alive = false; }; })();
  }
  setTimeout(() => hint.classList.add('is-gone'), 7000);
  return L;
}

export default { open, buildGraph };
