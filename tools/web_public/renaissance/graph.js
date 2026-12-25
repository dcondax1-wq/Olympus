// Knowledge Graph (day-kgraph 2026-12-14): every note of the ZEUS Brain vault (kgraph.json, tools/kgraph_build.py) drawn with WebGL.
// Edges = line segments, additive light; nodes = instanced quads with a soft halo (size + brightness by links); labels = a 2D canvas
// overlay with level of detail (hubs always, more as you zoom, never piled up). Positions come precomputed: no layout runs here.
// Canvas 2D fallback when WebGL is missing (or ?gl=0). Reduced motion: no drift, no twinkle, no animated flights.
// Test hook: window.KGRAPH (ready, counts, select, search, probe, frames).
import * as THREE from '../jarvis/three.module.min.js';

const $ = (s, r = document) => r.querySelector(s);
const RM = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false, addEventListener() {} };
const QS = new URLSearchParams(location.search);
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
};
const fmt = (n) => Number(n).toLocaleString('en-US');
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

// the groups: colours stay in the reference's ice / cyan / periwinkle family; the icon is a small svg path
const GSTYLE = {
  hub: { c: '#f2fbff', i: 'M12 4v4M12 16v4M4 12h4M16 12h4M12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5' },
  strategy: { c: '#cdeffa', i: 'M4 17l5-6 4 3 7-8' },
  account: { c: '#bcc8f4', i: 'M4 8h16v10H4zM4 11h16' },
  lesson: { c: '#bbbec1', i: 'M12 4l8 4-8 4-8-4zM7 10v4c0 1.5 2.2 3 5 3s5-1.5 5-3v-4' },
  rule: { c: '#b2bdf0', i: 'M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z' },
  decide: { c: '#a9b6ee', i: 'M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14M12 17.5v.5' },
  family: { c: '#bdeef8', i: 'M12 5a2 2 0 1 0 0 .1M6 18a2 2 0 1 0 0 .1M18 18a2 2 0 1 0 0 .1M12 7v4M12 11l-5 5M12 11l5 5' },
  research: { c: '#a9bdf0', i: 'M9.5 4h5M10.5 4v5.5L6 18a1.4 1.4 0 0 0 1.2 2h9.6a1.4 1.4 0 0 0 1.2-2l-4.5-8.5V4' },
  news: { c: '#c2cdf2', i: 'M5 6h11v12H6a1 1 0 0 1-1-1zM16 9h3v8a1 1 0 0 1-1 1h-2M8 9h5M8 12h5M8 15h3' },
  markets: { c: '#9fd8f0', i: 'M4 18h16M6 15l4-5 3 3 5-6' },
  finding: { c: '#b8c6f5', i: 'M10.5 5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11M14.5 14.5L19 19' },
  business: { c: '#c6d2f6', i: 'M4 8h16v11H4zM9 8V5h6v3M4 13h16' },
  month: { c: '#c0eef7', i: 'M5 6h14v13H5zM5 10h14M9 4v4M15 4v4' },
  week: { c: '#ace6f4', i: 'M5 6h14v13H5zM5 10h14M8 14h8' },
  day: { c: '#94dcee', i: 'M5 6h14v13H5zM5 10h14M11 14h2v2h-2z' },
  trade: { c: '#86d3ea', i: 'M4 17l5-5 3 3 8-8M15 7h5v5' },
  app: { c: '#b0c4f2', i: 'M5 5h6v6H5zM13 5h6v6h-6zM5 13h6v6H5zM13 13h6v6h-6z' },
};
let TRADE_G = -1, HUB_G = 0, STAR = new Float32Array(0);   // STAR: the top 25 hubs by links get a star flare (1 = the 7 mega hubs, .7 the rest)
const ICE = [0.56, 0.84, 0.93];

function hex(c) { const v = parseInt(c.slice(1), 16); return [(v >> 16 & 255) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]; }
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k === 'style') el.setAttribute('style', v);
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) el.append(k.nodeType ? k : document.createTextNode(String(k)));
  return el;
}
function svgIcon(path, cls) {
  const ns = 'http://www.w3.org/2000/svg';
  const s = document.createElementNS(ns, 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  if (cls) s.setAttribute('class', cls);
  const p = document.createElementNS(ns, 'path'); p.setAttribute('d', path); s.append(p);
  return s;
}
const gIcon = (key) => { const st = GSTYLE[key] || GSTYLE.hub; const w = h('span', { class: 'kg-gi', style: `--c:${st.c}` }); w.append(svgIcon(st.i)); return w; };
const gDot = (key) => h('span', { class: 'kg-dot', style: `--c:${(GSTYLE[key] || GSTYLE.hub).c}` });

// ------------------------------------------------------------------------------------------------ state
const S = {
  ready: false, mode: '', N: 0, E: 0, asof: '',
  id: [], title: [], label: [], grp: null, deg: null, dx: null, dy: null, X: null, Y: null, sum: [], date: [],
  ea: null, eb: null, adj: [], groups: [], order: [],
  visG: [], pred: null, vis: null, evis: null, view: 'all',
  sel: -1, hover: -1,
  cx: 0, cy: 0, s: 1, fitS: 1, W: 1, H: 1, dpr: 1, portrait: false,
  labels: store.get('kgraph.labels') !== '0', motion: store.get('kgraph.motion') !== '0' && !RM.matches,
  dim: 0, dimTo: 0, frames: [], lastFrame: 0, t0: performance.now(), tFrozen: 0,
  dirtyLabels: true, fly: null, coast: null, bloomK: +(QS.get('bk') || 0.6),
};
const el = {
  kg: $('#kg'), wrap: $('#kgCanvasWrap'), gl: $('#kgGL'), lab: $('#kgLabels'), loading: $('#kgLoading'), tree: $('#kgTree'), right: $('#kgRightBody'),
  q: $('#kgQ'), results: $('#kgResults'), count: $('#kgCount'), crumb: $('#kgCrumb'), chip: $('#kgChip'), zoom: $('#kgZoom'), modeTxt: $('#kgMode'),
  source: $('#kgSource'), sub: $('#kgSub'),
};
const isPhone = () => innerWidth < 1024;
const lctx = el.lab.getContext('2d');

// ------------------------------------------------------------------------------------------------ data
async function load() {
  const r = await fetch('kgraph.json', { cache: 'no-cache' });
  if (!r.ok) throw new Error('kgraph.json: ' + r.status);
  const d = await r.json();
  const n = d.n, e = d.e;
  S.N = n.length; S.E = e.length / 2; S.asof = d.asof || '';
  S.groups = d.g;
  TRADE_G = d.g.findIndex((g) => g[0] === 'trade'); HUB_G = d.g.findIndex((g) => g[0] === 'hub');
  S.grp = new Uint8Array(S.N); S.deg = new Uint16Array(S.N); S.dx = new Float32Array(S.N); S.dy = new Float32Array(S.N);
  S.X = new Float32Array(S.N); S.Y = new Float32Array(S.N);
  const yr = (S.asof || '').slice(0, 4);
  for (let i = 0; i < S.N; i++) {
    const row = n[i];
    S.id.push(row[0]); S.title.push(row[1] || row[0]); S.grp[i] = row[2]; S.deg[i] = row[3]; S.dx[i] = row[4]; S.dy[i] = row[5];
    S.sum.push(row[6] || ''); S.date.push(row[7] || '');
    const t = row[1] || row[0];
    const lt = shortName(row[2] === TRADE_G ? t.replace(/\s\d{2}:\d{2}$/, '') : t, yr);       // a trade's label drops the clock time
    S.label.push(lt.length > 30 ? lt.slice(0, 28).trimEnd() + '…' : lt);
  }
  S.ea = new Uint32Array(S.E); S.eb = new Uint32Array(S.E);
  S.adj = Array.from({ length: S.N }, () => []);
  for (let k = 0; k < S.E; k++) {
    const a = e[2 * k], b = e[2 * k + 1];
    S.ea[k] = a; S.eb[k] = b; S.adj[a].push(b); S.adj[b].push(a);
  }
  S.order = Array.from({ length: S.N }, (_, i) => i).sort((a, b) => S.deg[b] - S.deg[a] || (a - b));
  STAR = new Float32Array(S.N); S.order.slice(0, 25).forEach((i, r) => { STAR[i] = r < 7 ? 1 : 0.7; });
  S.visG = S.groups.map(() => true);
  S.vis = new Uint8Array(S.N).fill(1); S.evis = new Uint8Array(S.E).fill(1);
  return d;
}
// the name on the graph only (search and the details keep the full title): dates of the current year short, like the reference's
// tiny names: 'Day 2026-05-14' -> 'May 14', 'Week 2026-W21' -> 'W21', 'Month 2026-05' -> 'May', 'ATLAS long · 2026-02-25' -> 'ATLAS long · Feb 25'
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
function shortName(t, yr) {
  if (!/^\d{4}$/.test(yr || '')) return t;
  return t.replace(new RegExp(`^Day ${yr}-(\\d{2})-(\\d{2})$`), (_m, mo, d) => `${MON[+mo - 1]} ${+d}`)
    .replace(new RegExp(`^Week ${yr}-W(\\d{2})$`), 'W$1')
    .replace(new RegExp(`^Month ${yr}-(\\d{2})$`), (_m, mo) => MON[+mo - 1])
    .replace(new RegExp(`${yr}-(\\d{2})-(\\d{2})`), (_m, mo, d) => `${MON[+mo - 1]} ${+d}`);
}
const gkey = (i) => S.groups[S.grp[i]][0];
const glabel = (i) => S.groups[S.grp[i]][1];

// the phone stands the wide layout upright: world = the file's x / y turned a quarter
function orient() {
  const portrait = S.H > S.W * 1.05;
  if (S.oriented && portrait === S.portrait) return false;
  S.portrait = portrait; S.oriented = true;
  let k = 1;                                                     // upright on a phone: stretch the long axis to the screen's shape (up to 1.45x)
  if (portrait) {
    const span = (arr) => { const v = Array.from(arr).sort((p, q) => p - q), c = Math.floor(v.length * 0.006); return Math.max(1, v[v.length - 1 - c] - v[c]); };
    const ins = insets(), want = (S.H - ins.t - ins.b) / Math.max(1, S.W - ins.l - ins.r);
    k = clamp(want / (span(S.dx) / span(S.dy)), 1, 1.45);
  }
  S.stretch = k;
  for (let i = 0; i < S.N; i++) {
    if (portrait) { S.X[i] = -S.dy[i]; S.Y[i] = S.dx[i] * k; } else { S.X[i] = S.dx[i]; S.Y[i] = S.dy[i]; }
  }
  return true;
}

// ------------------------------------------------------------------------------------------------ sizes and colours
const SAT = 12, MEGA = 300;                                                     // satellites: < 12 links (trades, days, papers); mega hubs: > 300
const isSat = (i) => S.deg[i] < SAT && S.grp[i] !== HUB_G;
const isMega = (i) => S.deg[i] > MEGA;
function nodeSize(i) { return isSat(i) ? 0.85 + 0.16 * Math.pow(S.deg[i], 0.42) : 1.15 + 0.5 * Math.pow(S.deg[i], 0.32); }   // core radius, CSS px at fit
function nodeColor(i) {
  const c = hex((GSTYLE[gkey(i)] || GSTYLE.hub).c), d = S.deg[i];
  const w = clamp((Math.log2(d + 1) - 3) / 6, 0, 0.85);                                                    // the hubs burn white
  return [c[0] + (1 - c[0]) * w, c[1] + (1 - c[1]) * w, c[2] + (1 - c[2]) * w];
}
function nodeAlpha(i) { return isSat(i) ? 0.62 : clamp(0.62 + 0.1 * Math.log2(S.deg[i] + 1), 0.7, 1); }
// edge light, by the kind of link: the hub-to-hub web bright, a satellite's spoke faint, the crumb every note carries to a mega hub
// fainter still and fading out toward the mega hub (thousands meet there: without the fade the core burns white)
function edgeAlpha(k) {
  const a = S.ea[k], b = S.eb[k], m = Math.max(S.deg[a], S.deg[b]);
  const ma = isMega(a), mb = isMega(b), sa = isSat(a), sb = isSat(b);
  if (ma && mb) return 0.5;
  if (ma || mb) return (ma ? sb : sa) ? 0.016 : 0.13;                          // a mega hub's rays to the web's hubs: its starburst
  if (!sa && !sb) return clamp(3.2 / Math.pow(m, 0.5), 0.28, 0.75);
  if (sa && sb) return 0.05;
  return clamp(0.75 / Math.pow(m, 0.5), 0.06, 0.16);
}
function edgeEnd(k, v) {                                         // the light at one end of a link: a star's rays a touch brighter at the star
  const o = v === S.ea[k] ? S.eb[k] : S.ea[k];
  if (isMega(v) && isMega(o)) return 1;
  if (isMega(v)) return isSat(o) ? 0.12 : 0.72;
  if (STAR[v] && !isSat(o)) return 1.35;
  return 1;
}   // the mega-hub end of a crumb: dark
function phase(i) { return ((i * 2654435761) >>> 0) / 4294967296; }

// ------------------------------------------------------------------------------------------------ WebGL renderer (three r160)
const GL = {};
const VS_EDGE = `
attribute vec3 eCol; attribute float eA; attribute float eHL; attribute float eVis; attribute float ePh;
uniform vec2 uC; uniform vec2 uK; uniform float uT; uniform float uDim; uniform float uDrift; uniform float uEdge;
varying vec3 vC; varying float vA;
void main() {
  vec2 p = position.xy + uDrift * vec2(sin(uT * 0.37 + ePh * 6.2832), cos(uT * 0.29 + ePh * 4.7));
  gl_Position = vec4((p - uC) * uK, 0.0, 1.0);
  float on = step(0.5, eHL);
  vA = eA * uEdge * eVis * mix(1.0, mix(0.1, 2.6, on), uDim);
  vC = mix(eCol, vec3(0.86, 0.97, 1.0), on * uDim * 0.55);
  if (eVis < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}`;
const FS_EDGE = `
varying vec3 vC; varying float vA;
void main() { gl_FragColor = vec4(vC * vA, 0.0); }`;
const VS_NODE = `
attribute vec2 iPos; attribute float iSize; attribute vec3 iCol; attribute float iA; attribute float iHL; attribute float iVis; attribute float iPh; attribute float iStar;
uniform vec2 uC; uniform vec2 uK; uniform float uT; uniform float uDim; uniform float uDrift; uniform vec2 uRes; uniform float uPx; uniform float uZ; uniform float uTw;
varying vec2 vUv; varying vec3 vCol; varying float vA; varying float vCore; varying float vAA; varying float vHalo; varying float vWhite; varying float vStar; varying float vR;
void main() {
  vec2 p = iPos + uDrift * vec2(sin(uT * 0.37 + iPh * 6.2832), cos(uT * 0.29 + iPh * 4.7));
  float sel = step(1.5, iHL), on = step(0.5, iHL);
  float r = iSize * uZ * (1.0 + 0.35 * sel * uDim);
  float halo = clamp((iSize - 1.6) / 3.4, 0.0, 1.0);
  float R = r * (2.2 + 2.6 * halo) + 2.0 + sel * uDim * r * 2.0;
  R = max(R, iStar * r * (4.5 + 3.5 * iStar));                          // room for the star's flare
  vUv = position.xy;
  gl_Position = vec4((p - uC) * uK + position.xy * R * uPx * 2.0 / uRes, 0.0, 1.0);
  vCore = r / R; vAA = 1.1 / max(R * uPx, 1.0);
  float tw = 1.0 - uTw * (0.5 + 0.5 * sin(uT * (0.6 + iPh * 0.9) + iPh * 37.0));
  vA = iA * iVis * mix(1.0, mix(0.11, 1.0, on), uDim) * tw;
  vHalo = halo * (0.55 + 0.45 * on * uDim) + sel * uDim * 0.6;
  vWhite = clamp(halo * 0.9 + 0.1, 0.1, 0.9) + sel * uDim * 0.3;
  vCol = iCol; vR = R;
  vStar = iStar * mix(1.0, mix(0.15, 1.0, on), uDim);
  if (iVis < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}`;
const FS_NODE = `
varying vec2 vUv; varying vec3 vCol; varying float vA; varying float vCore; varying float vAA; varying float vHalo; varying float vWhite; varying float vStar; varying float vR;
void main() {
  float d = length(vUv);
  if (d > 1.0) discard;
  float core = 1.0 - smoothstep(vCore - vAA, vCore + vAA, d);
  float q = d / vCore;
  vec3 coreCol = mix(vCol, vec3(1.0), vWhite * clamp(1.0 - q * q, 0.0, 1.0));
  float glow = vHalo * (0.55 * exp(-q * q * 0.9) + 0.45 * exp(-q * 0.85)) * (1.0 - d) ;
  vec3 rgb = coreCol * core + vCol * glow * (1.0 - core);
  if (vStar > 0.0) {                                                       // a soft 4-point flare: two thin spikes, fading out
    float th = 0.75 / max(vR, 1.0), sx = abs(vUv.x), sy = abs(vUv.y);
    float sp = exp(-sy / th) * pow(max(1.0 - sx, 0.0), 2.4) + exp(-sx / th) * pow(max(1.0 - sy, 0.0), 2.4);
    rgb += mix(vCol, vec3(1.0), 0.55) * vStar * sp * 0.5 * (1.0 - core);
  }
  gl_FragColor = vec4(rgb * vA, core * vA);
}`;

function makeGL() {
  if (QS.get('gl') === '0') throw new Error('WebGL off (?gl=0)');
  const probe = document.createElement('canvas');
  if (!(probe.getContext('webgl2') || probe.getContext('webgl'))) throw new Error('no WebGL');
  const r = new THREE.WebGLRenderer({ canvas: el.gl, antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
  r.setClearColor(0x060508, 1);
  r.autoClear = true;
  GL.r = r; GL.scene = new THREE.Scene(); GL.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, -1, 1);
  const blend = { transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor };
  GL.u = { uC: { value: new THREE.Vector2() }, uK: { value: new THREE.Vector2(1, 1) }, uT: { value: 0 }, uDim: { value: 0 }, uDrift: { value: 0 },
    uEdge: { value: 1 }, uRes: { value: new THREE.Vector2(1, 1) }, uPx: { value: 1 }, uZ: { value: 1 }, uTw: { value: 0.12 } };
  // edges
  const eg = new THREE.BufferGeometry();
  const pos = new Float32Array(S.E * 4), col = new Float32Array(S.E * 6), ea = new Float32Array(S.E * 2), ph = new Float32Array(S.E * 2);
  GL.eHL = new Float32Array(S.E * 2); GL.eVis = new Float32Array(S.E * 2).fill(1);
  const ncol = Array.from({ length: S.N }, (_, i) => nodeColor(i));
  for (let k = 0; k < S.E; k++) {
    const a = S.ea[k], b = S.eb[k], al = edgeAlpha(k);
    for (let j = 0; j < 2; j++) {
      const v = j ? b : a, o = 2 * k + j, c = ncol[v];
      col[3 * o] = c[0] * 0.3 + ICE[0] * 0.7; col[3 * o + 1] = c[1] * 0.3 + ICE[1] * 0.7; col[3 * o + 2] = c[2] * 0.3 + ICE[2] * 0.7;
      ea[o] = al * edgeEnd(k, v); ph[o] = phase(v);
    }
  }
  GL.ePos = pos;
  eg.setAttribute('position', new THREE.BufferAttribute(pos, 2));
  eg.setAttribute('eCol', new THREE.BufferAttribute(col, 3));
  eg.setAttribute('eA', new THREE.BufferAttribute(ea, 1));
  eg.setAttribute('ePh', new THREE.BufferAttribute(ph, 1));
  eg.setAttribute('eHL', new THREE.BufferAttribute(GL.eHL, 1));
  eg.setAttribute('eVis', new THREE.BufferAttribute(GL.eVis, 1));
  GL.eg = eg;
  eg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  const em = new THREE.ShaderMaterial({ vertexShader: VS_EDGE, fragmentShader: FS_EDGE, uniforms: GL.u, ...blend });
  GL.lines = new THREE.LineSegments(eg, em); GL.lines.frustumCulled = false;
  // nodes: one quad, N instances (drawn by degree so the hubs sit on top)
  const ng = new THREE.InstancedBufferGeometry();
  ng.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2));
  ng.setIndex([0, 1, 2, 0, 2, 3]);
  const up = [...S.order].reverse();
  GL.slot = new Uint32Array(S.N); up.forEach((i, s) => { GL.slot[i] = s; });
  const iPos = new Float32Array(S.N * 2), iSize = new Float32Array(S.N), iCol = new Float32Array(S.N * 3), iA = new Float32Array(S.N), iPh = new Float32Array(S.N), iStar = new Float32Array(S.N);
  GL.iHL = new Float32Array(S.N); GL.iVis = new Float32Array(S.N).fill(1);
  up.forEach((i, s) => {
    iSize[s] = nodeSize(i); iCol.set(ncol[i], 3 * s); iA[s] = nodeAlpha(i); iPh[s] = phase(i); iStar[s] = STAR[i];
  });
  GL.iPos = iPos;
  ng.setAttribute('iPos', new THREE.InstancedBufferAttribute(iPos, 2));
  ng.setAttribute('iSize', new THREE.InstancedBufferAttribute(iSize, 1));
  ng.setAttribute('iCol', new THREE.InstancedBufferAttribute(iCol, 3));
  ng.setAttribute('iA', new THREE.InstancedBufferAttribute(iA, 1));
  ng.setAttribute('iPh', new THREE.InstancedBufferAttribute(iPh, 1));
  ng.setAttribute('iStar', new THREE.InstancedBufferAttribute(iStar, 1));
  ng.setAttribute('iHL', new THREE.InstancedBufferAttribute(GL.iHL, 1));
  ng.setAttribute('iVis', new THREE.InstancedBufferAttribute(GL.iVis, 1));
  ng.instanceCount = S.N;
  GL.ng = ng;
  ng.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  const nm = new THREE.ShaderMaterial({ vertexShader: VS_NODE, fragmentShader: FS_NODE, uniforms: GL.u, ...blend });
  GL.nodes = new THREE.Mesh(ng, nm); GL.nodes.frustumCulled = false;
  GL.scene.add(GL.lines); GL.scene.add(GL.nodes);
  GL.bloom = QS.get('bloom') !== '0';
  if (GL.bloom) {
    const rtOpt = { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, stencilBuffer: false };
    GL.rtA = new THREE.WebGLRenderTarget(4, 4, rtOpt); GL.rtB = new THREE.WebGLRenderTarget(4, 4, rtOpt);
    const tri = new THREE.BufferGeometry();
    tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 3, -1, -1, 3]), 2));
    tri.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
    const VQ = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
    GL.blur = new THREE.ShaderMaterial({ uniforms: { tSrc: { value: null }, uDir: { value: new THREE.Vector2() } }, vertexShader: VQ, depthTest: false, depthWrite: false,
      fragmentShader: `uniform sampler2D tSrc; uniform vec2 uDir; varying vec2 vUv;
        void main() {
          vec3 c = texture2D(tSrc, vUv).rgb * 0.2270;
          c += (texture2D(tSrc, vUv + uDir * 1.3846).rgb + texture2D(tSrc, vUv - uDir * 1.3846).rgb) * 0.3162;
          c += (texture2D(tSrc, vUv + uDir * 3.2308).rgb + texture2D(tSrc, vUv - uDir * 3.2308).rgb) * 0.0703;
          gl_FragColor = vec4(c, 1.0);
        }` });
    GL.add = new THREE.ShaderMaterial({ uniforms: { tSrc: { value: null }, uK: { value: 1 } }, vertexShader: VQ, ...blend,
      fragmentShader: `uniform sampler2D tSrc; uniform float uK; varying vec2 vUv;
        void main() { vec3 c = texture2D(tSrc, vUv).rgb; gl_FragColor = vec4(c * c * uK * 1.6 + c * uK * 0.55, 0.0); }` });
    GL.quad = new THREE.Mesh(tri, GL.blur); GL.quad.frustumCulled = false;
    GL.qscene = new THREE.Scene(); GL.qscene.add(GL.quad);
  }
  el.gl.addEventListener('webglcontextlost', (ev) => { ev.preventDefault(); fail('The graphics chip was reset. Reload the page to see the graph again.'); });
  S.mode = 'webgl';
  return {
    positions() {
      for (let k = 0; k < S.E; k++) {
        const a = S.ea[k], b = S.eb[k];
        pos[4 * k] = S.X[a]; pos[4 * k + 1] = S.Y[a]; pos[4 * k + 2] = S.X[b]; pos[4 * k + 3] = S.Y[b];
      }
      for (let i = 0; i < S.N; i++) { const s = GL.slot[i]; iPos[2 * s] = S.X[i]; iPos[2 * s + 1] = S.Y[i]; }
      eg.attributes.position.needsUpdate = true; ng.attributes.iPos.needsUpdate = true;
    },
    flags() {
      for (let i = 0; i < S.N; i++) { const s = GL.slot[i]; GL.iVis[s] = S.vis[i]; GL.iHL[s] = i === S.sel ? 2 : (S.hl && S.hl[i] ? 1 : 0); }
      for (let k = 0; k < S.E; k++) {
        const v = S.evis[k], on = S.sel >= 0 && (S.ea[k] === S.sel || S.eb[k] === S.sel) ? 1 : 0;
        GL.eVis[2 * k] = GL.eVis[2 * k + 1] = v; GL.eHL[2 * k] = GL.eHL[2 * k + 1] = on;
      }
      ng.attributes.iVis.needsUpdate = ng.attributes.iHL.needsUpdate = true;
      eg.attributes.eVis.needsUpdate = eg.attributes.eHL.needsUpdate = true;
    },
    size() {
      r.setPixelRatio(S.dpr); r.setSize(S.W, S.H, false);
      if (GL.bloom) { const w = Math.max(4, Math.round(S.W * S.dpr / 4)), hh = Math.max(4, Math.round(S.H * S.dpr / 4)); GL.rtA.setSize(w, hh); GL.rtB.setSize(w, hh); GL.bw = w; GL.bh = hh; }
    },
    draw(t) {
      const u = GL.u;
      u.uC.value.set(S.cx, S.cy); u.uK.value.set(2 * S.s / S.W, -2 * S.s / S.H);
      u.uRes.value.set(S.W * S.dpr, S.H * S.dpr); u.uPx.value = S.dpr;
      const zf = S.s / S.fitS;
      u.uZ.value = clamp(Math.pow(zf, 0.42), 0.7, 3.2) * (isPhone() ? 0.92 : 1);
      u.uEdge.value = edgeGain(zf);
      u.uDim.value = S.dim; u.uT.value = t;
      u.uDrift.value = S.motion ? 1.1 / S.s : 0; u.uTw.value = S.motion ? 0.14 : 0;
      if (GL.bloom) {
        const eg = u.uEdge.value; u.uEdge.value = eg * 0.18;                 // a quarter-size line is 4x wider on screen: same light, 1/4 the alpha
        r.setRenderTarget(GL.rtA); r.render(GL.scene, GL.cam);
        u.uEdge.value = eg;
        GL.quad.material = GL.blur;
        for (let p = 0; p < 2; p++) {
          GL.blur.uniforms.tSrc.value = GL.rtA.texture; GL.blur.uniforms.uDir.value.set((p + 1) / GL.bw, 0); r.setRenderTarget(GL.rtB); r.render(GL.qscene, GL.cam);
          GL.blur.uniforms.tSrc.value = GL.rtB.texture; GL.blur.uniforms.uDir.value.set(0, (p + 1) / GL.bh); r.setRenderTarget(GL.rtA); r.render(GL.qscene, GL.cam);
        }
        r.setRenderTarget(null);
      }
      r.render(GL.scene, GL.cam);
      if (GL.bloom) {
        GL.quad.material = GL.add; GL.add.uniforms.tSrc.value = GL.rtA.texture; GL.add.uniforms.uK.value = S.bloomK * (isPhone() ? clamp(0.55 + 0.25 * (zf - 1), 0.5, 1) : 1);
        r.autoClear = false; r.render(GL.qscene, GL.cam); r.autoClear = true;
      }
    },
    probe() {
      const g = r.getContext(); this.draw(S.tFrozen);
      const w = g.drawingBufferWidth, hh = g.drawingBufferHeight, px = new Uint8Array(4);
      let lit = 0, tot = 0;
      for (let y = 0; y < 24; y++) for (let x = 0; x < 24; x++) {
        g.readPixels(Math.floor((x + 0.5) * w / 24), Math.floor((y + 0.5) * hh / 24), 1, 1, g.RGBA, g.UNSIGNED_BYTE, px);
        tot++; if (px[0] + px[1] + px[2] > 40) lit++;
      }
      let sum = 0; const big = new Uint8Array(w * 4); g.readPixels(0, Math.floor(hh / 2), w, 1, g.RGBA, g.UNSIGNED_BYTE, big);
      for (let x = 0; x < w; x++) sum += big[4 * x] + big[4 * x + 1] + big[4 * x + 2];
      return { lit, tot, rowSum: sum, w, h: hh };
    },
  };
}
function edgeGain(zf) {
  const d = S.dpr >= 2.5 ? 1.3 : S.dpr >= 1.5 ? 1.15 : 0.95;
  // a phone squeezes all the links into 400 px: dimmer at fit (or the middle burns out white), full light by 3x zoom
  const sq = isPhone() ? clamp(0.55 + 0.25 * (zf - 1), 0.5, 1) : 1;
  return d * sq * clamp(0.82 + 0.22 * Math.log2(Math.max(zf, 0.5)), 0.7, 1.6);
}

// ------------------------------------------------------------------------------------------------ Canvas 2D fallback (no WebGL)
function make2D() {
  const ctx = el.gl.getContext('2d');
  if (!ctx) throw new Error('no 2D canvas');
  S.mode = '2d';
  const sprites = {};
  const sprite = (key) => {
    if (sprites[key]) return sprites[key];
    const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
    const [r, gg, b] = hex(GSTYLE[key].c).map((v) => Math.round(v * 255));
    const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grd.addColorStop(0, 'rgba(255,255,255,1)'); grd.addColorStop(0.18, `rgba(${r},${gg},${b},1)`); grd.addColorStop(0.3, `rgba(${r},${gg},${b},.35)`);
    grd.addColorStop(1, `rgba(${r},${gg},${b},0)`);
    g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
    return (sprites[key] = c);
  };
  return {
    positions() {}, flags() {},
    size() { el.gl.width = Math.round(S.W * S.dpr); el.gl.height = Math.round(S.H * S.dpr); },
    draw() {
      const W = S.W, H = S.H, k = S.s, ox = W / 2 - S.cx * k, oy = H / 2 - S.cy * k;
      ctx.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
      ctx.globalCompositeOperation = 'source-over'; ctx.fillStyle = '#020508'; ctx.fillRect(0, 0, W, H);
      ctx.globalCompositeOperation = 'lighter'; ctx.lineWidth = 0.7;
      const zf = S.s / S.fitS, gain = edgeGain(zf) * 0.8;
      const buckets = [[], [], [], []];
      for (let e = 0; e < S.E; e++) {
        if (!S.evis[e]) continue;
        const on = S.sel >= 0 && (S.ea[e] === S.sel || S.eb[e] === S.sel);
        const a = edgeAlpha(e) * gain * (S.dim ? (on ? 2.6 : 0.1) : 1);
        buckets[a > 0.9 ? 3 : a > 0.4 ? 2 : a > 0.15 ? 1 : 0].push(e);
      }
      const alph = [0.06, 0.2, 0.45, 0.95];
      buckets.forEach((list, bi) => {
        if (!list.length) return;
        ctx.strokeStyle = `rgba(128,217,250,${alph[bi] * 0.55})`;
        ctx.beginPath();
        for (const e of list) { const a = S.ea[e], b = S.eb[e]; ctx.moveTo(S.X[a] * k + ox, S.Y[a] * k + oy); ctx.lineTo(S.X[b] * k + ox, S.Y[b] * k + oy); }
        ctx.stroke();
      });
      const z = clamp(Math.pow(zf, 0.42), 0.7, 3.2);
      for (let j = S.N - 1; j >= 0; j--) {
        const i = S.order[j];
        if (!S.vis[i]) continue;
        const x = S.X[i] * k + ox, y = S.Y[i] * k + oy, r = nodeSize(i) * z * 3.4;
        if (x < -r || y < -r || x > W + r || y > H + r) continue;
        ctx.globalAlpha = S.dim && !(i === S.sel || (S.hl && S.hl[i])) ? 0.12 : nodeAlpha(i);
        ctx.drawImage(sprite(gkey(i)), x - r, y - r, 2 * r, 2 * r);
      }
      ctx.globalAlpha = 1;
    },
    probe() {
      this.draw();
      const d = ctx.getImageData(0, 0, el.gl.width, el.gl.height).data;
      let lit = 0, tot = 0;
      for (let p = 0; p < d.length; p += 4 * 997) { tot++; if (d[p] + d[p + 1] + d[p + 2] > 40) lit++; }
      return { lit, tot, w: el.gl.width, h: el.gl.height };
    },
  };
}

// ------------------------------------------------------------------------------------------------ view: fit, fly, zoom
function insets() {
  if (!isPhone()) return { t: 28, b: 28, l: 28, r: 28 };
  const top = el.wrap.getBoundingClientRect().top;
  const tabs = $('#kgTabs').getBoundingClientRect().bottom - top;
  return { t: tabs + 14, b: 70, l: 14, r: 14 };
}
function fitView(only) {
  const xs = [], ys = [];
  for (let i = 0; i < S.N; i++) { if (S.vis[i] && (!only || only[i])) { xs.push(S.X[i]); ys.push(S.Y[i]); } }
  let x0 = -1000, y0 = -1000, x1 = 1000, y1 = 1000;
  if (xs.length) {
    xs.sort((a, b) => a - b); ys.sort((a, b) => a - b);
    const cut = xs.length > 80 ? Math.floor(xs.length * 0.006) : 0, L = xs.length - 1 - cut;   // a few far satellites may sit just outside
    x0 = xs[cut]; x1 = xs[L]; y0 = ys[cut]; y1 = ys[L];
  }
  const ins = insets(), aw = Math.max(40, S.W - ins.l - ins.r), ah = Math.max(40, S.H - ins.t - ins.b);
  const s = Math.min(aw / Math.max(x1 - x0, 60), ah / Math.max(y1 - y0, 60));
  return { s, cx: (x0 + x1) / 2 - (ins.l - ins.r) / 2 / s, cy: (y0 + y1) / 2 - (ins.t - ins.b) / 2 / s };
}
function fullFit() {
  const all = S.vis; S.vis = new Uint8Array(S.N).fill(1);
  const f = fitView(); S.vis = all; S.fitS = f.s; return f;
}
function flyTo(to, ms = 650) {
  S.coast = null;
  to.s = clamp(to.s, S.fitS * 0.45, S.fitS * 60);
  if (RM.matches || !S.ready || ms <= 0) { S.cx = to.cx; S.cy = to.cy; S.s = to.s; S.fly = null; changed(); return; }
  S.fly = { from: { cx: S.cx, cy: S.cy, s: S.s }, to, t0: performance.now(), ms };
  kick();
}
function zoomAt(f, px, py, animate) {
  const ns = clamp(S.s * f, S.fitS * 0.45, S.fitS * 60);
  const wx = S.cx + (px - S.W / 2) / S.s, wy = S.cy + (py - S.H / 2) / S.s;
  const to = { s: ns, cx: wx - (px - S.W / 2) / ns, cy: wy - (py - S.H / 2) / ns };
  if (animate) flyTo(to, 380); else { S.fly = null; S.cx = to.cx; S.cy = to.cy; S.s = ns; changed(); }
}
function focusNode(i, zoomIn = true) {
  let s = S.s;
  if (zoomIn) s = Math.max(S.s, S.fitS * (S.deg[i] > 200 ? 1.6 : S.deg[i] > 40 ? 3.2 : 5));
  const ins = insets();
  let ty = S.H / 2;
  if (isPhone()) { const sheet = Math.min(S.H * 0.52, 460); ty = ins.t + (S.H - sheet - ins.t) / 2; }
  flyTo({ s, cx: S.X[i], cy: S.Y[i] - (ty - S.H / 2) / s });
}

// ------------------------------------------------------------------------------------------------ the frame loop
let R = null, raf = 0;
function changed() { S.dirtyLabels = true; S.lastInput = performance.now(); kick(); }
function kick() { if (!raf && S.ready) raf = requestAnimationFrame(frame); }
function frame(now) {
  raf = 0;
  const dt = S.lastFrame ? now - S.lastFrame : 16.7;
  let busy = false;
  if (S.fly) {
    const f = S.fly, t = clamp((now - f.t0) / f.ms, 0, 1), k = ease(t);
    const ls0 = Math.log(f.from.s), ls1 = Math.log(f.to.s);
    S.s = Math.exp(ls0 + (ls1 - ls0) * k); S.cx = f.from.cx + (f.to.cx - f.from.cx) * k; S.cy = f.from.cy + (f.to.cy - f.from.cy) * k;
    S.dirtyLabels = true; busy = true;
    if (t >= 1) S.fly = null;
  }
  if (S.coast) {
    const c = S.coast, decay = Math.pow(0.0035, dt / 1000);
    S.cx -= c.vx * dt / S.s; S.cy -= c.vy * dt / S.s; c.vx *= decay; c.vy *= decay;
    S.dirtyLabels = true; busy = true;
    if (Math.hypot(c.vx, c.vy) < 0.02) S.coast = null;
  }
  if (S.dim !== S.dimTo) {
    const step = RM.matches ? 1 : dt / 220;
    S.dim = S.dimTo > S.dim ? Math.min(S.dimTo, S.dim + step) : Math.max(S.dimTo, S.dim - step);
    busy = true;
  }
  const ambient = S.motion && !document.hidden && now - (S.lastInput || 0) < 15000;   // the twinkle rests 15 s after the last touch (battery)
  if (ambient && !busy && !S.dirtyLabels && !S.dragging && now - S.lastDraw < 32) { raf = requestAnimationFrame(frame); return; }  // idle: ~30 fps
  const t = ambient ? (now - S.t0) / 1000 : S.tFrozen;
  if (ambient) S.tFrozen = t;
  const j0 = performance.now();
  R.draw(t);
  if (S.dirtyLabels) {
    const sig = `${S.sel}|${S.hover}|${S.visVer || 0}|${S.labels}|${S.W}x${S.H}|${S.dim > 0.01}`;
    const moving = busy || S.dragging || now - (S.lastWheel || 0) < 150;
    const follow = moving && S.placedPrev && sig === S.labelSig;
    drawLabels(follow); S.dirtyLabels = false; status();
    if (!follow) S.labelSig = sig;
    if (follow) { clearTimeout(S.fullT); S.fullT = setTimeout(() => { S.dirtyLabels = true; kick(); }, 160); }
  }
  const js = performance.now() - j0;
  if (S.lastFrame) { S.frames.push([dt, js]); if (S.frames.length > 600) S.frames.shift(); }
  S.lastFrame = now; S.lastDraw = now;
  if (busy || ambient || S.dragging) raf = requestAnimationFrame(frame);
  else S.lastFrame = 0;
}

// ------------------------------------------------------------------------------------------------ labels (2D overlay, level of detail)
const LW = new Map();
const FONT = ' -apple-system, BlinkMacSystemFont, "SF Pro Text", Inter, system-ui, sans-serif';
// tiny and thin like the reference ([3] = the picked note); the phone a size smaller, it is the more crowded screen
const FONT_PX = { desk: [9, 8, 7.5, 11.5], phone: [13, 13, 13, 14] };
const fontOf = (t, phone) => `${t === 3 ? 600 : t === 0 ? 500 : 400} ${(phone ? FONT_PX.phone : FONT_PX.desk)[t]}px` + FONT;
function tier(i) { const d = S.deg[i]; return d >= 70 ? 0 : d >= 14 ? 1 : 2; }
function textW(i, t, phone) {
  const key = (i * 4 + t) * 2 + (phone ? 1 : 0);
  let w = LW.get(key);
  if (w == null) { lctx.font = fontOf(t, phone); w = lctx.measureText(S.label[i]).width; LW.set(key, w); }
  return w;
}
// The labels, placed greedily by links: a name is kept only if its box (2 px apart) touches no name already placed and does not lie
// on a brighter dot (a hub with as many links or more). While the view moves, the names already placed just follow (any that would
// now collide drop out); the full pass runs again once the pan / zoom / flight ends (throttled, ~160 ms after the last move).
function drawLabels(follow) {
  const W = S.W, H = S.H, k = S.s, ox = W / 2 - S.cx * k, oy = H / 2 - S.cy * k;
  lctx.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
  lctx.clearRect(0, 0, W, H);
  if (!S.labels || !S.ready) { S.labelCount = 0; S.placedPrev = null; return; }
  const phone = isPhone(), FP = phone ? FONT_PX.phone : FONT_PX.desk;
  const zf = S.s / S.fitS, z = clamp(Math.pow(zf, 0.42), 0.7, 3.2) * (phone ? 0.92 : 1);
  const minDeg = Math.max(0, Math.round((phone ? 24 : 1) / Math.pow(zf, 1.25)));      // the phone names hub-size notes at fit, more as you zoom
  const budget = Math.round(W * H / (phone ? 6000 : 600));
  const PAD = 2, cell = 40, cols = Math.ceil(W / cell) + 2, grid = new Map();
  const cellsOf = (b, fn) => {
    for (let gx = Math.floor(b[0] / cell); gx <= Math.floor(b[2] / cell); gx++) for (let gy = Math.floor(b[1] / cell); gy <= Math.floor(b[3] / cell); gy++) fn(gy * cols + gx);
  };
  // 0 = free, 1 = only over smaller dots, 2 = blocked (a name, or a dot as bright as this note or brighter)
  const hit = (b, owner, d) => {
    let worst = 0;
    cellsOf(b, (key) => {
      if (worst === 2) return; const list = grid.get(key); if (!list) return;
      for (const r of list) {
        if (r[4] === owner || !(b[0] < r[2] && b[2] > r[0] && b[1] < r[3] && b[3] > r[1])) continue;
        if (r[5] < 0 || r[5] >= d) { worst = 2; return; }
        worst = 1;
      }
    });
    return worst;
  };
  const put = (b, owner, d) => { const r = [b[0], b[1], b[2], b[3], owner, d]; cellsOf(b, (key) => { let l = grid.get(key); if (!l) grid.set(key, (l = [])); l.push(r); }); };
  const sel = S.sel, focus = sel >= 0 && S.dim > 0.01;
  // the dots a name must not sit on: every hub-size note on screen (satellite specks may be covered)
  for (const i of S.order) {
    if (S.deg[i] < SAT) break;
    if (!S.vis[i] || (focus && i !== sel && !(S.hl && S.hl[i]))) continue;
    const x = S.X[i] * k + ox, y = S.Y[i] * k + oy, r = nodeSize(i) * z * (STAR[i] ? 2.2 + 1.6 * STAR[i] : 1.1) + 1;   // a star: its glow too
    if (x < -r || y < -r || x > W + r || y > H + r) continue;
    put([x - r, y - r, x + r, y + r], i, STAR[i] ? 1e9 : S.deg[i]);                    // no name ever sits on a star (its glow)
  }
  let cand;
  if (follow && S.placedPrev) cand = S.placedPrev;
  else if (focus) cand = [sel, ...S.adj[sel].slice().sort((a, b) => S.deg[b] - S.deg[a])];
  else cand = S.order;
  if (S.hover >= 0 && S.hover !== sel && !(follow && S.placedPrev)) cand = [S.hover, ...cand];
  const placed = [], seen = new Set();                                                 // the hover/selected note can sit twice in cand
  let n = 0, hubs = 0;
  const ins = phone ? insets() : null;
  const yTop = phone ? ins.t - 12 : -10, yBot = phone ? S.H - ins.b + 8 : S.H + 10;    // never under the phone's header or its bottom chip
  for (const i of cand) {
    if (n >= budget) break;
    if (!S.vis[i] || seen.has(i)) continue;
    seen.add(i);
    const x = S.X[i] * k + ox, y = S.Y[i] * k + oy;
    if (x < -40 || y < yTop || x > W + 10 || y > H + 10) continue;
    const isSel = i === sel, isHover = i === S.hover;
    const always = isSel || isHover || (focus ? true : hubs < (phone ? 7 : 12) && S.deg[i] >= 60);
    if (!follow && !always && S.deg[i] < minDeg && !(focus && zf > 1.6)) continue;
    let t = tier(i);
    if (isSel || isHover) t = 3;
    const tw = textW(i, t, phone), th = FP[t];
    const r = nodeSize(i) * z * (STAR[i] ? 2.2 : 1) + 3;                                     // a star: clear of its own glow
    // six spots round the dot (right, left, above, below, up-right, down-right): the first clear one; a hub may cover smaller dots
    let pick = null, soft = null;
    const q = r * 0.72;
    for (const [lx, ly] of [[x + r, y + th * 0.36], [x - r - tw, y + th * 0.36], [x - tw / 2, y - r - 2], [x - tw / 2, y + r + th], [x + q, y - q - 1], [x + q, y + q + th - 1]]) {
      if (lx < 2 || lx + tw > W - 2 || ly - th < yTop || ly > yBot) continue;
      const box = [lx - PAD, ly - th + 1 - PAD, lx + tw + PAD, ly + 2.5 + PAD];
      const v = isSel || isHover ? 0 : hit(box, i, S.deg[i]);
      if (v === 0) { pick = [lx, ly, box]; break; }
      if (v === 1 && !soft) soft = [lx, ly, box];
    }
    if (!pick && soft && S.deg[i] >= (phone ? 60 : 14)) pick = soft;
    if (!pick) continue;
    const [lx, ly, box] = pick;
    put(box, -1, -1);
    placed.push([i, lx, ly, t, isSel || isHover]);
    n++; if (S.deg[i] >= 60) hubs++;
  }
  for (const [i, lx, ly, t, strong] of placed) {
    lctx.font = fontOf(t, phone);
    lctx.lineJoin = 'round'; lctx.lineWidth = phone ? 4 : strong ? 3 : 2; lctx.strokeStyle = 'rgba(4,4,7,.8)'; lctx.strokeText(S.label[i], lx, ly);   // a dark edge: readable over the links
    if (strong) lctx.fillStyle = '#f4fbff';
    else if (focus) lctx.fillStyle = 'rgba(184,200,210,.92)';
    else lctx.fillStyle = t === 0 ? '#eaf2f8' : t === 1 ? '#c6ced6' : '#aab2bb';                  // light grey; hubs a shade brighter
    lctx.fillText(S.label[i], lx, ly);
  }
  S.labelCount = placed.length;
  if (!follow) S.placedPrev = placed.map((p) => p[0]);
  S.labelBoxes = placed.map(([i, lx, ly, t]) => [i, lx, ly - FP[t] + 1, lx + textW(i, t, phone), ly + 2.5]);   // for the test hook
}

// ------------------------------------------------------------------------------------------------ selection, visibility, views
function setVisible() {
  let nv = 0, ne = 0;
  for (let i = 0; i < S.N; i++) { S.vis[i] = S.visG[S.grp[i]] && (!S.pred || S.pred(i)) ? 1 : 0; nv += S.vis[i]; }
  for (let k = 0; k < S.E; k++) { S.evis[k] = S.vis[S.ea[k]] && S.vis[S.eb[k]] ? 1 : 0; ne += S.evis[k]; }
  S.shown = [nv, ne]; S.visVer = (S.visVer || 0) + 1;
  if (S.sel >= 0 && !S.vis[S.sel]) select(-1, { quiet: true });
  R.flags(); syncTree(); changed(); legend();
  if (S.sel < 0) renderOverview();
}
function select(i, opt = {}) {
  S.sel = i;
  S.hl = null;
  if (i >= 0) {
    S.hl = new Uint8Array(S.N);
    for (const j of S.adj[i]) S.hl[j] = 1;
    S.dimTo = 1;
    if (!S.vis[i]) { S.visG[S.grp[i]] = true; S.pred = null; setTab('all', true); setVisible(); }
  } else S.dimTo = 0;
  R.flags(); changed();
  if (i >= 0) {
    renderDetails(i);
    if (isPhone()) { el.kg.classList.add('sheet-open'); closeTree(); }
    if (opt.fly !== false) focusNode(i, opt.zoom !== false);
    try { const u = new URL(location.href); u.searchParams.set('n', S.id[i]); history.replaceState(null, '', u); } catch (e) { /* file: */ }
  } else {
    el.kg.classList.remove('sheet-open', 'sheet-full');
    if (!opt.quiet) renderOverview();
    try { const u = new URL(location.href); u.searchParams.delete('n'); history.replaceState(null, '', u); } catch (e) { /* file: */ }
  }
  syncTreeSel();
}
const RECENT_DAYS = 30;
function cutoff() {
  if (!S.asof) return '';
  const d = new Date(S.asof + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() - RECENT_DAYS); return d.toISOString().slice(0, 10);
}
const VIEWS = {
  all: { name: 'All notes', groups: null, pred: null },
  hubs: { name: 'Hubs (20+ links)', groups: null, pred: (i) => S.deg[i] >= 20 },
  recent: { name: `Last ${RECENT_DAYS} days`, groups: null, pred: (i) => (S.date[i] && S.date[i] >= S.cut) || S.deg[i] >= 60 },
  trades: { name: 'Trades and days', groups: ['hub', 'strategy', 'account', 'lesson', 'news', 'month', 'week', 'day', 'trade'], pred: null },
  research: { name: 'Research', groups: ['hub', 'strategy', 'account', 'rule', 'decide', 'family', 'research', 'finding', 'markets'], pred: null },
};
function setTab(v, quiet) {
  S.view = v;
  for (const b of document.querySelectorAll('#kgTabs [role=tab]')) b.setAttribute('aria-selected', String(b.dataset.view === v));
  el.crumb.textContent = VIEWS[v].name;
  if (quiet) return;
  const V = VIEWS[v];
  S.visG = S.groups.map((g) => !V.groups || V.groups.includes(g[0]));
  S.pred = V.pred;
  setVisible();
  if (S.sel < 0) flyTo(fitView());
  else focusNode(S.sel, false);
}

// ------------------------------------------------------------------------------------------------ the groups tree (left pane / sheet)
const open = new Set(isPhone() ? [] : ['hub', 'strategy', 'account', 'lesson']);
const showAll = new Set();
function buildTree() {
  el.tree.textContent = '';
  S.groups.forEach(([key, label, count], g) => {
    const members = S.order.filter((i) => S.grp[i] === g);
    const isOpen = open.has(key);
    const chev = h('button', { type: 'button', class: 'kg-chev', 'aria-expanded': String(isOpen), 'aria-label': `${isOpen ? 'Hide' : 'Show'} the ${label}`,
      onclick: () => { if (open.has(key)) open.delete(key); else open.add(key); buildTree(); } });
    chev.append(svgIcon('M9 6l6 6-6 6'));
    const box = h('span', { class: 'kg-box' }); box.append(svgIcon('M5 12.5l4.2 4L19 7'));
    const cb = h('input', { type: 'checkbox', 'data-g': g, 'aria-label': `Show ${label} (${count})` });
    cb.checked = S.visG[g];
    cb.addEventListener('change', () => { S.visG[g] = cb.checked; setVisible(); });
    const row = h('div', { class: 'kg-grow' }, chev, h('label', { class: 'kg-check' }, cb, box, gIcon(key), h('span', { class: 'kg-gname', text: label })),
      h('span', { class: 'kg-gcount', text: fmt(count) }));
    const li = h('li', { role: 'treeitem', 'aria-expanded': String(isOpen) }, row);
    if (isOpen) {
      const lim = showAll.has(key) ? members.length : 12;
      const ul = h('ul', { role: 'group' });
      for (const i of members.slice(0, lim)) {
        ul.append(h('li', { role: 'none' }, h('button', { type: 'button', class: 'kg-leaf' + (i === S.sel ? ' on' : ''), 'data-i': i, role: 'treeitem',
          onclick: () => select(i) }, gIcon(key), h('span', { text: S.title[i] }), h('small', { text: fmt(S.deg[i]) }))));
      }
      if (members.length > lim) {
        if (members.length <= 80) ul.append(h('li', { role: 'none' }, h('button', { type: 'button', class: 'kg-leaf', onclick: () => { showAll.add(key); buildTree(); } },
          h('span', { text: `Show all ${fmt(members.length)}` }))));
        else ul.append(h('li', { class: 'kg-more', text: `${fmt(members.length - lim)} more: use search to find one` }));
      }
      li.append(ul);
    }
    el.tree.append(li);
  });
}
function syncTree() { for (const cb of el.tree.querySelectorAll('input[data-g]')) cb.checked = !!S.visG[+cb.dataset.g]; }
function syncTreeSel() { for (const b of el.tree.querySelectorAll('.kg-leaf[data-i]')) b.classList.toggle('on', +b.dataset.i === S.sel); }
function openTree() { el.kg.classList.add('tree-open'); $('#kgScrim').hidden = false; $('#kgTreeBtn').setAttribute('aria-expanded', 'true'); }
function closeTree() { el.kg.classList.remove('tree-open'); $('#kgScrim').hidden = true; $('#kgTreeBtn').setAttribute('aria-expanded', 'false'); }

// ------------------------------------------------------------------------------------------------ the right pane: overview / details
function noteRow(i, extra) {
  return h('li', {}, h('button', { type: 'button', class: 'kg-row', onclick: () => select(i) }, gIcon(gkey(i)), h('span', { class: 't', text: S.title[i] }),
    h('small', { text: extra != null ? extra : `${fmt(S.deg[i])} links` })));
}
function renderOverview() {
  const b = el.right; b.textContent = '';
  const [nv, ne] = S.shown || [S.N, S.E];
  const vis = S.order.filter((i) => S.vis[i]);
  const dated = vis.filter((i) => S.date[i]).sort((a, c) => (S.date[c] > S.date[a] ? 1 : S.date[c] < S.date[a] ? -1 : S.deg[c] - S.deg[a]));
  b.append(h('section', { class: 'kg-sec' },
    h('h2', { class: 'kg-sec-h' }, VIEWS[S.view].name),
    h('p', { class: 'kg-sec-sub', text: `The ZEUS Brain vault${S.asof ? ', data up to ' + S.asof : ''}. Tap a dot or a name for its note.` }),
    h('div', { class: 'kg-stats' },
      h('div', { class: 'kg-stat' }, h('b', { text: fmt(nv) }), h('span', { text: 'notes' })),
      h('div', { class: 'kg-stat' }, h('b', { text: fmt(ne) }), h('span', { text: 'links' })),
      h('div', { class: 'kg-stat' }, h('b', { text: fmt(S.visG.filter(Boolean).length) }), h('span', { text: 'groups' })))));
  b.append(h('section', { class: 'kg-sec' }, h('h2', { class: 'kg-sec-h' }, 'Biggest hubs', h('small', { text: 'most links' })),
    h('ul', { class: 'kg-list' }, vis.slice(0, 10).map((i) => noteRow(i)))));
  if (dated.length) b.append(h('section', { class: 'kg-sec' }, h('h2', { class: 'kg-sec-h' }, 'Newest notes'),
    h('ul', { class: 'kg-list' }, dated.slice(0, 10).map((i) => noteRow(i, S.date[i])))));
  const by = S.groups.map(([key, label], g) => [key, label, vis.filter((i) => S.grp[i] === g).length]).filter((r) => r[2]);
  b.append(h('section', { class: 'kg-sec' }, h('h2', { class: 'kg-sec-h' }, 'In this view'),
    h('ul', { class: 'kg-list' }, by.map(([key, label, c]) => h('li', {}, h('div', { class: 'kg-row', style: 'cursor:default' }, gIcon(key), h('span', { class: 't', text: label }), h('small', { text: fmt(c) })))))));
}
function renderDetails(i) {
  const b = el.right; b.textContent = '';
  const key = gkey(i);
  const top = h('section', { class: 'kg-sec' });
  const close = h('button', { type: 'button', class: 'kg-icon kg-close kg-only-phone', 'aria-label': 'Close the details', onclick: () => select(-1) });
  close.append(svgIcon('M6 6l12 12M18 6 6 18'));
  top.append(close,
    h('div', { class: 'kg-sel-meta' }, h('span', { class: 'kg-pill' }, gDot(key), glabel(i)), h('span', { text: `${fmt(S.deg[i])} links` }), S.date[i] ? h('span', { text: '· ' + S.date[i] }) : null),
    h('h2', { class: 'kg-sel-title', id: 'kgSelTitle', text: S.title[i] }),
    h('p', { class: 'kg-sum' + (S.sum[i] ? '' : ' none'), text: S.sum[i] || 'This note has no summary line.' }));
  const ask = h('a', { class: 'kg-btn primary', href: 'more.html?q=' + encodeURIComponent(S.title[i]) });
  ask.append(svgIcon('M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17M12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7'), 'Ask JARVIS');
  const zoom = h('button', { type: 'button', class: 'kg-btn', onclick: () => focusNode(i, true) });
  zoom.append(svgIcon('M11 4.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13M16 16l4.5 4.5M11 8.5v5M8.5 11h5'), 'Zoom to it');
  top.append(h('div', { class: 'kg-acts' }, ask, zoom));
  b.append(top);
  const nb = S.adj[i].slice().sort((a, c) => S.grp[a] - S.grp[c] || S.deg[c] - S.deg[a]);
  const sec = h('section', { class: 'kg-sec' }, h('h2', { class: 'kg-sec-h' }, 'Linked notes', h('small', { text: fmt(nb.length) })));
  const list = h('div', {});
  const draw = (q) => {
    list.textContent = '';
    const qq = (q || '').trim().toLowerCase();
    const rows = qq ? nb.filter((j) => S.title[j].toLowerCase().includes(qq) || S.id[j].toLowerCase().includes(qq)) : nb;
    if (!rows.length) { list.append(h('p', { class: 'kg-sec-sub', text: 'No linked note matches.' })); return; }
    let g = -1, ul = null, shown = 0;
    for (const j of rows) {
      if (S.grp[j] !== g) {
        g = S.grp[j];
        const cnt = rows.filter((x) => S.grp[x] === g).length;
        list.append(h('div', { class: 'kg-ghead' }, gDot(S.groups[g][0]), S.groups[g][1], h('small', { text: fmt(cnt) })));
        ul = h('ul', { class: 'kg-list' }); list.append(ul); shown = 0;
      }
      if (shown === 40 && !list.dataset['all' + g]) {
        const rest = rows.filter((x) => S.grp[x] === g).length - 40;
        const gg = g;
        ul.append(h('li', {}, h('button', { type: 'button', class: 'kg-row', onclick: () => { list.dataset['all' + gg] = '1'; draw(filter ? filter.value : ''); } },
          h('span', { class: 't', text: `Show ${fmt(rest)} more` }))));
        shown++;
        continue;
      }
      if (shown > 40 && !list.dataset['all' + g]) continue;
      ul.append(noteRow(j)); shown++;
    }
  };
  let filter = null;
  if (nb.length > 12) {
    filter = h('input', { class: 'kg-filter', type: 'search', placeholder: `Filter ${fmt(nb.length)} linked notes`, 'aria-label': 'Filter the linked notes' });
    filter.addEventListener('input', () => draw(filter.value));
    sec.append(filter);
  }
  sec.append(list); draw('');
  b.append(sec);
  b.scrollTop = 0;
}

// ------------------------------------------------------------------------------------------------ search
let hits = [], hitAt = -1;
function search(q) {
  const qq = q.trim().toLowerCase();
  if (!qq) return [];
  const out = [], esc = qq.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), word = new RegExp('(^|[^a-z0-9])' + esc);
  for (let i = 0; i < S.N; i++) {
    const t = S.title[i].toLowerCase(), id = S.id[i].toLowerCase();
    let sc = -1;                                    // exact, a word that starts with it (title), inside the title, the file name only
    if (t === qq || id === qq) sc = 0; else if (word.test(t)) sc = 1; else if (t.includes(qq)) sc = 2; else if (id.includes(qq)) sc = 3;
    if (sc >= 0) out.push([sc, i]);
  }
  out.sort((a, b) => a[0] - b[0] || S.deg[b[1]] - S.deg[a[1]]);
  return out.slice(0, 12).map((r) => r[1]);
}
function showResults() {
  const q = el.q.value;
  hits = search(q); hitAt = hits.length ? 0 : -1;
  el.results.textContent = '';
  if (!q.trim()) { el.results.hidden = true; return; }
  if (!hits.length) el.results.append(h('li', { class: 'none', role: 'option', 'aria-disabled': 'true', text: 'No note matches.' }));
  const qq = q.trim().toLowerCase();
  hits.forEach((i, k) => {
    const t = S.title[i], at = t.toLowerCase().indexOf(qq);
    const tt = h('span', { class: 't' });
    if (at >= 0) tt.append(t.slice(0, at), h('mark', { text: t.slice(at, at + qq.length) }), t.slice(at + qq.length)); else tt.append(t);
    el.results.append(h('li', { role: 'option', id: 'kgHit' + k, 'aria-selected': String(k === hitAt), onmousedown: (e) => e.preventDefault(), onclick: () => pick(i) },
      gDot(gkey(i)), tt, h('span', { class: 'g', text: glabel(i) })));
  });
  el.results.hidden = false;
}
function pick(i) {
  el.results.hidden = true; el.q.blur();
  endSearch();
  select(i);
}
function endSearch() { el.kg.classList.remove('searching'); el.results.hidden = true; }

// ------------------------------------------------------------------------------------------------ status line
function legend() {
  const box = $('#kgLegend'); if (!box) return;
  box.textContent = '';
  const by = S.groups.map(([key, label], g) => [key, label, S.order.filter((i) => S.vis[i] && S.grp[i] === g).length]).filter((r) => r[2]).sort((a, b) => b[2] - a[2]);
  for (const [key, label] of by.slice(0, 6)) box.append(h('span', { class: 'kg-leg' }, gDot(key), label));
}
function status() {
  const [nv, ne] = S.shown || [S.N, S.E];
  const txt = `${fmt(nv)} notes · ${fmt(ne)} links`;
  el.count.textContent = nv === S.N ? txt : `${txt} (of ${fmt(S.N)} · ${fmt(S.E)})`;
  el.chip.textContent = S.sel >= 0 ? `${S.title[S.sel]} · ${fmt(S.deg[S.sel])} links` : txt;
  el.zoom.textContent = `Zoom ${Math.round(100 * S.s / S.fitS)}%`;
}

// ------------------------------------------------------------------------------------------------ pointer: pan, pinch, wheel, tap, double tap
const P = new Map();
let gest = null, lastTap = null, tapTimer = 0;
function nodeAt(x, y, slop) {
  const k = S.s, ox = S.W / 2 - S.cx * k, oy = S.H / 2 - S.cy * k, z = clamp(Math.pow(S.s / S.fitS, 0.42), 0.7, 3.2);
  let best = -1, bd = Infinity;
  for (let i = 0; i < S.N; i++) {
    if (!S.vis[i]) continue;
    const dx = S.X[i] * k + ox - x, dy = S.Y[i] * k + oy - y, d = Math.hypot(dx, dy), lim = nodeSize(i) * z + slop;
    if (d < lim && d - nodeSize(i) * z * 0.5 < bd) { bd = d - nodeSize(i) * z * 0.5; best = i; }
  }
  return best;
}
function pt(e) { const r = el.gl.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
function onDown(e) {
  if (e.pointerType === 'mouse' && e.button !== 0) return;
  el.gl.setPointerCapture(e.pointerId);
  const p = pt(e);
  P.set(e.pointerId, { ...p, x0: p.x, y0: p.y, t0: performance.now() });
  S.fly = null; S.coast = null;
  if (P.size === 1) gest = { kind: 'pan', moved: 0, vx: 0, vy: 0, lt: performance.now() };
  else if (P.size === 2) {
    const [a, b] = [...P.values()];
    gest = { kind: 'pinch', d0: Math.hypot(a.x - b.x, a.y - b.y) || 1, s0: S.s, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, cx0: S.cx, cy0: S.cy, moved: 99 };
  }
  S.dragging = true; el.gl.classList.add('grabbing');
  kick();
}
function onMove(e) {
  const p = pt(e);
  if (!P.has(e.pointerId)) {
    if (e.pointerType === 'mouse' && S.ready) {
      const i = nodeAt(p.x, p.y, 5);
      el.gl.classList.toggle('hovering', i >= 0);
      if (i !== S.hover) { S.hover = i; changed(); }
    }
    return;
  }
  const q = P.get(e.pointerId), px = q.x, py = q.y;
  q.x = p.x; q.y = p.y;
  if (!gest) return;
  if (gest.kind === 'pan' && P.size === 1) {
    const dx = p.x - px, dy = p.y - py, now = performance.now(), dt = Math.max(1, now - gest.lt);
    gest.moved += Math.abs(dx) + Math.abs(dy);
    if (gest.moved < 6 && e.pointerType !== 'mouse') return;
    S.cx -= dx / S.s; S.cy -= dy / S.s;
    gest.vx = 0.8 * (dx / dt) + 0.2 * gest.vx; gest.vy = 0.8 * (dy / dt) + 0.2 * gest.vy; gest.lt = now;
    changed();
  } else if (gest.kind === 'pinch' && P.size >= 2) {
    const [a, b] = [...P.values()];
    const d = Math.hypot(a.x - b.x, a.y - b.y) || 1, mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    const ns = clamp(gest.s0 * d / gest.d0, S.fitS * 0.45, S.fitS * 60);
    const wx = gest.cx0 + (gest.mx - S.W / 2) / gest.s0, wy = gest.cy0 + (gest.my - S.H / 2) / gest.s0;
    S.s = ns; S.cx = wx - (mx - S.W / 2) / ns; S.cy = wy - (my - S.H / 2) / ns;
    changed();
  }
}
function onUp(e) {
  if (!P.has(e.pointerId)) return;
  const q = P.get(e.pointerId);
  P.delete(e.pointerId);
  if (P.size === 1 && gest && gest.kind === 'pinch') {           // one finger left: keep panning from here, never a tap
    gest = { kind: 'pan', moved: 99, vx: 0, vy: 0, lt: performance.now() };
    return;
  }
  if (P.size) return;
  S.dragging = false; el.gl.classList.remove('grabbing');
  const g = gest; gest = null;
  if (!g) return;
  const dur = performance.now() - q.t0, moved = Math.hypot(q.x - q.x0, q.y - q.y0);
  if (g.kind === 'pan' && (moved < 8 && g.moved < 12) && dur < 500 && e.type === 'pointerup') { tap(q.x, q.y, e.pointerType); return; }
  if (g.kind === 'pan' && !RM.matches && performance.now() - g.lt < 60 && Math.hypot(g.vx, g.vy) > 0.25) { S.coast = { vx: g.vx, vy: g.vy }; }
  changed();
}
function tap(x, y, type) {
  const now = performance.now();
  const dbl = lastTap && now - lastTap.t < 320 && Math.hypot(x - lastTap.x, y - lastTap.y) < 34;
  if (dbl) { clearTimeout(tapTimer); lastTap = null; zoomAt(2.2, x, y, true); return; }
  lastTap = { t: now, x, y };
  const i = nodeAt(x, y, type === 'mouse' ? 5 : 12);
  if (i >= 0) {                                                // a visible dot stays where it is, unless the phone's sheet would cover it
    const hidden = isPhone() && (y > S.H - Math.min(S.H * 0.52, 460) - 24 || y < insets().t);
    if (i !== S.sel) select(i, { zoom: false, fly: hidden });
    return;
  }
  clearTimeout(tapTimer);
  tapTimer = setTimeout(() => { if (S.sel >= 0) select(-1); }, 330);
}
function onWheel(e) {
  e.preventDefault();
  const p = pt(e);
  const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
  S.lastWheel = performance.now();
  zoomAt(Math.exp(-dy * (e.ctrlKey ? 0.012 : 0.0016)), p.x, p.y, false);
}

// ------------------------------------------------------------------------------------------------ size
function resize() {
  const r = el.wrap.getBoundingClientRect();
  const W = Math.max(1, Math.round(r.width)), H = Math.max(1, Math.round(r.height));
  const dpr = Math.min(window.devicePixelRatio || 1, 3);
  const was = { W: S.W, H: S.H, fit: S.fitS, s: S.s };
  S.W = W; S.H = H; S.dpr = dpr;
  el.lab.width = Math.round(W * dpr); el.lab.height = Math.round(H * dpr);
  R.size();
  const turned = orient();
  if (turned) R.positions();
  const f = fullFit();
  if (!S.placed || turned) {
    const v = S.vis && S.shown && S.shown[0] < S.N ? fitView() : f;
    S.cx = v.cx; S.cy = v.cy; S.s = v.s; S.placed = true;
    if (S.sel >= 0) focusNode(S.sel, true);
  } else if (was.fit) S.s = was.s * f.s / was.fit;
  changed();
}

// ------------------------------------------------------------------------------------------------ controls
function act(a, btn) {
  if (a === 'fit') { flyTo(fitView()); return; }
  if (a === 'zin') { zoomAt(1.6, S.W / 2, S.H / 2, true); return; }
  if (a === 'zout') { zoomAt(1 / 1.6, S.W / 2, S.H / 2, true); return; }
  if (a === 'clear') { select(-1); return; }
  if (a === 'all' || a === 'none') { S.visG = S.groups.map(() => a === 'all'); S.pred = null; setTab('all', true); setVisible(); return; }
  if (a === 'labels' || a === 'motion') {
    const on = !(a === 'labels' ? S.labels : S.motion);
    if (a === 'labels') { S.labels = on; store.set('kgraph.labels', on ? '1' : '0'); } else { S.motion = on; store.set('kgraph.motion', on ? '1' : '0'); }
    for (const b of document.querySelectorAll(`[data-act="${a}"]`)) b.setAttribute('aria-pressed', String(on));
    changed();
  }
}
function wire() {
  el.gl.addEventListener('pointerdown', onDown);
  el.gl.addEventListener('pointermove', onMove);
  el.gl.addEventListener('pointerup', onUp);
  el.gl.addEventListener('pointercancel', onUp);
  el.gl.addEventListener('pointerleave', () => { if (S.hover >= 0 && !P.size) { S.hover = -1; el.gl.classList.remove('hovering'); changed(); } });
  el.gl.addEventListener('wheel', onWheel, { passive: false });
  el.gl.addEventListener('contextmenu', (e) => e.preventDefault());
  document.addEventListener('gesturestart', (e) => e.preventDefault());
  for (const b of document.querySelectorAll('[data-act]')) b.addEventListener('click', () => act(b.dataset.act, b));
  for (const b of document.querySelectorAll('[data-act="labels"]')) b.setAttribute('aria-pressed', String(S.labels));
  for (const b of document.querySelectorAll('[data-act="motion"]')) b.setAttribute('aria-pressed', String(S.motion));
  for (const b of document.querySelectorAll('#kgTabs [role=tab]')) b.addEventListener('click', () => setTab(b.dataset.view));
  $('#kgTreeBtn').addEventListener('click', () => (el.kg.classList.contains('tree-open') ? closeTree() : openTree()));
  $('#kgTreeClose').addEventListener('click', closeTree);
  $('#kgScrim').addEventListener('click', closeTree);
  $('#kgGrab').addEventListener('click', () => el.kg.classList.toggle('sheet-full'));
  $('#kgSearchBtn').addEventListener('click', () => { el.kg.classList.add('searching'); el.q.focus(); showResults(); });
  $('#kgQx').addEventListener('click', () => { el.q.value = ''; endSearch(); });
  el.q.addEventListener('input', showResults);
  el.q.addEventListener('focus', showResults);
  el.q.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== el.q) el.results.hidden = true; }, 150));
  el.q.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault(); if (!hits.length) return;
      hitAt = (hitAt + (e.key === 'ArrowDown' ? 1 : hits.length - 1)) % hits.length;
      el.results.querySelectorAll('li[role=option]').forEach((li, k) => li.setAttribute('aria-selected', String(k === hitAt)));
    } else if (e.key === 'Escape') { el.q.value = ''; endSearch(); el.q.blur(); }
  });
  $('#kgSearch').addEventListener('submit', (e) => { e.preventDefault(); if (hits.length) pick(hits[Math.max(0, hitAt)]); });
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && document.activeElement !== el.q && !isPhone()) { e.preventDefault(); el.q.focus(); }
    else if (e.key === 'Escape' && document.activeElement !== el.q) { if (el.kg.classList.contains('tree-open')) closeTree(); else if (S.sel >= 0) select(-1); }
  });
  new ResizeObserver(() => resize()).observe(el.wrap);
  RM.addEventListener && RM.addEventListener('change', () => { if (RM.matches) { S.motion = false; changed(); } });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) changed(); });
}

function fail(msg) {
  el.loading.classList.remove('gone'); el.loading.classList.add('err'); el.loading.textContent = msg;
}

// ------------------------------------------------------------------------------------------------ start
async function start() {
  const t0 = performance.now();
  try { await load(); } catch (e) { fail('The graph data did not load. Check the connection and reload.'); console.warn(e); return; }
  S.cut = cutoff();
  try { R = makeGL(); } catch (e) { console.info('Knowledge Graph: WebGL unavailable, drawing in 2D:', e && e.message); R = make2D(); }
  el.modeTxt.textContent = S.mode === 'webgl' ? 'WebGL' : 'Canvas 2D';
  el.source.textContent = `Source: the ZEUS Brain vault (Obsidian) · ${fmt(S.N)} notes · ${fmt(S.E)} links${S.asof ? ' · data up to ' + S.asof : ''}`;
  el.sub.textContent = `ZEUS Brain · ${fmt(S.N)} notes`;
  el.q.placeholder = `Search ${fmt(S.N)} notes`;
  S.shown = [S.N, S.E];
  buildTree();
  legend();
  wire();
  S.ready = true;
  resize();
  renderOverview();
  setTab('all', true);
  const want = QS.get('n');
  if (want) { const i = S.id.indexOf(want); if (i >= 0) select(i, { fly: false }); if (i >= 0) focusNode(i, true); }
  const qq = QS.get('q');
  if (qq && !want) { el.q.value = qq; if (isPhone()) el.kg.classList.add('searching'); showResults(); }
  R.draw(0); drawLabels(); status();
  el.loading.classList.add('gone');
  S.firstDraw = performance.now() - t0;
  S.firstAt = performance.now();
  kick();
}

window.KGRAPH = {
  ready: () => S.ready,
  get mode() { return S.mode; },
  counts: () => ({ nodes: S.N, edges: S.E, drawnNodes: S.mode === 'webgl' ? GL.ng.instanceCount : S.N, drawnEdges: S.mode === 'webgl' ? GL.eg.attributes.position.count / 2 : S.E,
    shown: S.shown, labels: S.labelCount || 0 }),
  select: (id) => { const i = S.id.indexOf(id); if (i >= 0) select(i); return i; },
  selected: () => (S.sel >= 0 ? S.id[S.sel] : null),
  labelBoxes: () => (S.labelBoxes || []).map((b) => b.slice()),           // [node, x0, y0, x1, y1] of every name on screen
  stars: () => S.order.filter((i) => STAR[i] > 0).map((i) => S.id[i]),
  view: () => ({ cx: S.cx, cy: S.cy, s: S.s, fit: S.fitS, W: S.W, H: S.H, dpr: S.dpr, portrait: S.portrait, motion: S.motion, labels: S.labels }),
  screenOf: (id) => { const i = S.id.indexOf(id); return i < 0 ? null : { x: (S.X[i] - S.cx) * S.s + S.W / 2, y: (S.Y[i] - S.cy) * S.s + S.H / 2 }; },
  probe: () => R.probe(),
  frames: () => S.frames.slice(),
  resetFrames: () => { S.frames.length = 0; },
  firstDraw: () => S.firstDraw,
  firstAt: () => S.firstAt,
};
start();
