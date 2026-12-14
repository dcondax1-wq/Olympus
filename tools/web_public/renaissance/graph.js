// Knowledge Universe (Data Port Infinity, dp-graph 2026-12-14; day-kgraph before it): every note of the ZEUS Brain vault and its
// [[links]], drawn with WebGL (three r160). No layout runs here: positions come precomputed and stable (tools/kgraph_build.py).
// Rendering: the links are added up as light in a half-float target and tone-mapped (hue kept, never blown out to white), a soft
// quarter-size bloom, then the notes as instanced dots with halos (hubs white, satellites small blue-white), labels on a 2D overlay
// with collision-aware level of detail (hubs from afar, more as you zoom). Canvas 2D fallback without WebGL (or ?gl=0).
//
// THE DATA: kgraph.json (tools/kgraph_build.py)
//   cols   ["name","title","g","deg","x","y","summary","date","nid","c"]: the fields of each row of n, in order
//   n      [name, title ("" = name), group index, degree, x, y (integers, about +-1000), summary, date ("YYYY-MM-DD" or ""), nid, cluster]
//          nid = the note's stable id: the slug of its vault path, e.g. "trades/trade-2026-01-02-0200-atlas-short", "zeus-home"
//   e      the links, undirected, flat: [a0, b0, a1, b1, ...] (row indexes into n)
//   g      the groups (domains): [key, label, count]; gdir = each group's vault folder ("" = the vault's top: the ZEUS index notes)
//   c      the clusters: [label, top note index, count, cx, cy, r] (cluster = -1 in a row: none)
//   asof   the vault's data date; layout = the layout version; src = the vault hash
//
// THE EMBED CONTRACT (ORACLE, dp/oracle.html, builds against exactly this):
//   graph.html?embed=1                 the bare graph: no header, tools, playback, inspector or tab bar (zoom / recenter stay)
//   graph.html?embed=1#focus=<nid>,<nid>   those notes in gold (#F1C14B), everything else dimmed (the hash may change later: followed)
//   parent -> frame: postMessage({type: 'kg-focus', ids: [nid, ...], edges: [[nidA, nidB], ...], fit?: true})
//                    gold = the notes and links ORACLE really retrieved; a pair that is not a real link is dropped, never drawn.
//                    ids: [] clears the gold. Accepted only from the same origin.
//   frame -> parent: {type: 'kg-ready', notes: N, links: M}           once, when the graph is first drawn
//                    {type: 'kg-focused', found: [nid], missing: [nid], edges: K, dropped: [[a, b]]}   after each kg-focus / hash
//                    {type: 'kg-select', id: nid, title}                when the user taps a note in the embed
// Other links in: ?n=<file name> or ?id=<nid> opens on that note; ?q=<words> pre-fills the search.
//
// Motion (owner): localStorage 'dp.motion' = full | reduced | static (dp/dpshell.js motion; default follows Reduce Motion). Full: 500 ms
// focus flights, fades, coasting pans, playback fades + a restrained pulse as each note appears (a real dated note, never ambient).
// Reduced: no flights (the view cuts), short fades. Static: nothing animates. Nothing moves when idle; drawing stops while hidden.
// Adaptive quality: 3 = full (half-float light + bloom), 2 = no bloom, 1 = no light buffer, 1.5x pixels max, 0 = 1x pixels; it steps
// down when animation frames run slow (?gq=N pins a level).
// Test hook: window.KGRAPH (ready, counts, select, search, probe, frames, timings, bench, focus, state ...).
import * as THREE from '../jarvis/three.module.min.js';
import { motion } from './dp/dpshell.js?v=1';

const $ = (s, r = document) => r.querySelector(s);
const RM = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false, addEventListener() {} };
const QS = new URLSearchParams(location.search);
const EMBED = QS.get('embed') === '1';
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
};
const fmt = (n) => Number(n).toLocaleString('en-US');
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const DAY = 86400000;
const dayOf = (s) => (s ? Math.floor(Date.parse(s + 'T12:00:00Z') / DAY) : NaN);
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dayTxt = (d, yr = true) => { const t = new Date(d * DAY); return `${MON[t.getUTCMonth()]} ${t.getUTCDate()}${yr ? ', ' + t.getUTCFullYear() : ''}`; };

// the groups: colours in the reference's ice / cyan / periwinkle family; the icon is a small svg path
const GSTYLE = {
  hub: { c: '#f2fbff', i: 'M12 4v4M12 16v4M4 12h4M16 12h4M12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5' },
  strategy: { c: '#cdeffa', i: 'M4 17l5-6 4 3 7-8' },
  account: { c: '#bcc8f4', i: 'M4 8h16v10H4zM4 11h16' },
  lesson: { c: '#c3b6f2', i: 'M12 4l8 4-8 4-8-4zM7 10v4c0 1.5 2.2 3 5 3s5-1.5 5-3v-4' },
  rule: { c: '#b2bdf0', i: 'M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z' },
  decide: { c: '#a9b6ee', i: 'M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14M12 17.5v.5' },
  family: { c: '#bdeef8', i: 'M12 5a2 2 0 1 0 0 .1M6 18a2 2 0 1 0 0 .1M18 18a2 2 0 1 0 0 .1M12 7v4M12 11l-5 5M12 11l5 5' },
  research: { c: '#a9bdf0', i: 'M9.5 4h5M10.5 4v5.5L6 18a1.4 1.4 0 0 0 1.2 2h9.6a1.4 1.4 0 0 0 1.2-2l-4.5-8.5V4' },
  news: { c: '#c2cdf2', i: 'M5 6h11v12H6a1 1 0 0 1-1-1zM16 9h3v8a1 1 0 0 1-1 1h-2M8 9h5M8 12h5M8 15h3' },
  month: { c: '#c0eef7', i: 'M5 6h14v13H5zM5 10h14M9 4v4M15 4v4' },
  week: { c: '#ace6f4', i: 'M5 6h14v13H5zM5 10h14M8 14h8' },
  day: { c: '#94dcee', i: 'M5 6h14v13H5zM5 10h14M11 14h2v2h-2z' },
  trade: { c: '#86d3ea', i: 'M4 17l5-5 3 3 8-8M15 7h5v5' },
  app: { c: '#b0c4f2', i: 'M5 5h6v6H5zM13 5h6v6h-6zM5 13h6v6H5zM13 13h6v6h-6z' },
};
const ICON = {
  cal: 'M5 6h14v13H5zM5 10h14M9 4v4M15 4v4', link: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  layers: 'M12 3 21 8 12 13 3 8zM3 12l9 5 9-5M3 16l9 5 9-5', file: 'M7 3h7l5 5v13H7zM14 3v5h5', doc: 'M7 3h10v18H7zM10 8h4M10 12h4M10 16h2',
  net: 'M12 6m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M6 18m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M18 18m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M11 7.8 7 16.2M13 7.8l4 8.4M8 18h8',
  cmp: 'M12 4v16M5 8l-3 6h6zM19 8l-3 6h6zM5 8h14M8 20h8', oracle: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16M12 4c2.5 2.5 2.5 13.5 0 16M12 4c-2.5 2.5-2.5 13.5 0 16M4.5 9.5h15M4.5 14.5h15',
  chev: 'M9 5l7 7-7 7', x: 'M6 6l12 12M18 6 6 18', cluster: 'M8 9m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0M16.5 15.5m-3.5 0a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0-7 0',
  trash: 'M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13', save: 'M6 4h12v17l-6-4-6 4z', back: 'M15 5l-7 7 7 7',
};
const GOLD = [0.945, 0.757, 0.294];
const ICE = [0.553, 0.843, 0.918];                                     // #8DD7EA: the links
const BG = 0x050608;
let TRADE_G = -1, HUB_G = 0, STAR = new Float32Array(0);              // STAR: the top 25 notes by links get a soft flare (1 = top 7)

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
function svg(path, cls) {
  const ns = 'http://www.w3.org/2000/svg';
  const s = document.createElementNS(ns, 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  if (cls) s.setAttribute('class', cls);
  const p = document.createElementNS(ns, 'path'); p.setAttribute('d', path); s.append(p);
  return s;
}
const gst = (key) => GSTYLE[key] || GSTYLE.hub;
const gIcon = (key) => { const w = h('span', { class: 'ku-gi', style: `--c:${gst(key).c}` }); w.append(svg(gst(key).i)); return w; };
const gDot = (key) => h('span', { class: 'ku-dot', style: `--c:${gst(key).c}` });

// ------------------------------------------------------------------------------------------------ state
const S = {
  ready: false, mode: '', N: 0, E: 0, asof: '', embed: EMBED,
  id: [], nid: [], title: [], label: [], grp: null, deg: null, dx: null, dy: null, X: null, Y: null, sum: [], date: [], born: null, cl: null,
  ea: null, eb: null, ekind: null, kinds: [], inc: [], adj: [], ekey: new Map(), groups: [], gdir: [], order: [], clusters: [],
  visG: [], relOn: null, explore: null, vis: null, evis: null, shown: [0, 0],
  sel: -1, hover: -1, depth: 1, viaHubs: false, focusG: -1, cmp: -1, cmpPick: false, itab: 'overview',
  lvl: null, hl: null, ehl: null, gold: null, goldE: null, goldList: [],
  clusterMode: false, collapsed: new Set(), agg: [],
  cut: Infinity, playing: false, d0: 0, d1: 0, dated: 0, fadeUntil: 0,
  cx: 0, cy: 0, s: 1, fitS: 1, W: 1, H: 1, dpr: 1, portrait: false, stretch: 1,
  labels: store.get('kgraph.labels') !== '0', mot: motion.get(),
  dim: 0, dimTo: 0, frames: [], lastFrame: 0, dirtyLabels: true, fly: null, coast: null,
  q: QS.get('gq') != null ? clamp(+QS.get('gq') || 0, 0, 3) : 3, qPinned: QS.get('gq') != null, slow: [],
  bloomK: +(QS.get('bk') || 0.55), exposure: +(QS.get('ex') || 1.0), edgeK: +(QS.get('ea') || 1.0),
  t: {},
};
const el = {
  kg: $('#kg'), stage: $('#kgStage'), wrap: $('#kgCanvasWrap'), gl: $('#kgGL'), lab: $('#kgLabels'), loading: $('#kgLoading'),
  q: $('#kgQ'), results: $('#kgResults'), sub: $('#kgSub'), insp: $('#kgInsp'), body: $('#kgInspBody'), pop: $('#kgPop'), popBody: $('#kgPopBody'),
  popTitle: $('#kgPopTitle'), scrim: $('#kgScrim'), play: $('#kgPlay'), playBtn: $('#kgPlayBtn'), hist: $('#kgHist'), histC: $('#kgHistC'),
  playDate: $('#kgPlayDate'), banner: $('#kgBanner'), bannerTxt: $('#kgBannerTxt'), legend: $('#kgLegend'), stats: $('#kgStats'), toast: $('#kgToast'),
};
const isWide = () => innerWidth >= 900;
const lctx = el.lab.getContext('2d');
const motionFull = () => S.mot === 'full';
const flyMs = () => (S.mot === 'full' ? 500 : 0);
const dimMs = () => (S.mot === 'full' ? 450 : S.mot === 'reduced' ? 150 : 0);

// ------------------------------------------------------------------------------------------------ data
async function load() {
  const t0 = performance.now();
  const r = await fetch('kgraph.json', { cache: 'no-cache' });
  if (!r.ok) throw new Error('kgraph.json: ' + r.status);
  const txt = await r.text();
  const t1 = performance.now();
  const d = JSON.parse(txt);
  const t2 = performance.now();
  S.t.fetch = t1 - t0; S.t.parse = t2 - t1; S.t.bytes = txt.length;
  const n = d.n, e = d.e;
  S.N = n.length; S.E = e.length / 2; S.asof = d.asof || '';
  S.groups = d.g; S.gdir = d.gdir || [];
  TRADE_G = d.g.findIndex((g) => g[0] === 'trade'); HUB_G = d.g.findIndex((g) => g[0] === 'hub');
  S.grp = new Uint8Array(S.N); S.deg = new Uint16Array(S.N); S.dx = new Float32Array(S.N); S.dy = new Float32Array(S.N);
  S.X = new Float32Array(S.N); S.Y = new Float32Array(S.N); S.born = new Float32Array(S.N); S.cl = new Int16Array(S.N);
  const yr = (S.asof || '').slice(0, 4);
  let d0 = Infinity, d1 = -Infinity, dated = 0;
  for (let i = 0; i < S.N; i++) {
    const row = n[i];
    S.id.push(row[0]); S.title.push(row[1] || row[0]); S.grp[i] = row[2]; S.deg[i] = row[3]; S.dx[i] = row[4]; S.dy[i] = row[5];
    S.sum.push(row[6] || ''); S.date.push(row[7] || ''); S.nid.push(row[8] || row[0]); S.cl[i] = row[9] == null ? -1 : row[9];
    const dd = dayOf(row[7]);
    S.born[i] = Number.isFinite(dd) ? dd : -1e6;                        // undated notes (index, strategies, families...) are always there
    if (Number.isFinite(dd)) { dated++; d0 = Math.min(d0, dd); d1 = Math.max(d1, dd); }
    const t = row[1] || row[0];
    const lt = shortName(row[2] === TRADE_G ? t.replace(/\s\d{2}:\d{2}$/, '') : t, yr);
    S.label.push(lt.length > 30 ? lt.slice(0, 28).trimEnd() + '…' : lt);
  }
  S.d0 = d0; S.d1 = d1; S.dated = dated;
  S.ea = new Uint32Array(S.E); S.eb = new Uint32Array(S.E); S.ekind = new Uint16Array(S.E);
  S.adj = Array.from({ length: S.N }, () => []); S.inc = Array.from({ length: S.N }, () => []);
  const G = S.groups.length, kc = new Map();
  for (let k = 0; k < S.E; k++) {
    const a = e[2 * k], b = e[2 * k + 1];
    S.ea[k] = a; S.eb[k] = b; S.adj[a].push(b); S.adj[b].push(a); S.inc[a].push(k); S.inc[b].push(k);
    S.ekey.set(a < b ? a * S.N + b : b * S.N + a, k);
    const ga = Math.min(S.grp[a], S.grp[b]), gb = Math.max(S.grp[a], S.grp[b]), key = ga * G + gb;
    kc.set(key, (kc.get(key) || 0) + 1);
  }
  // relationship kinds: honest, from the two groups a link joins ("Trades ↔ Days"), biggest first
  S.kinds = [...kc.entries()].sort((p, q) => q[1] - p[1] || p[0] - q[0]).map(([key, c]) => {
    const ga = Math.floor(key / G), gb = key % G;
    return { key, ga, gb, count: c, label: ga === gb ? `${S.groups[ga][1]} ↔ ${S.groups[ga][1]}` : `${S.groups[ga][1]} ↔ ${S.groups[gb][1]}`, index: ga === HUB_G || gb === HUB_G };
  });
  const kix = new Map(S.kinds.map((x, j) => [x.key, j]));
  for (let k = 0; k < S.E; k++) { const a = S.ea[k], b = S.eb[k]; S.ekind[k] = kix.get(Math.min(S.grp[a], S.grp[b]) * G + Math.max(S.grp[a], S.grp[b])); }
  S.relOn = new Uint8Array(S.kinds.length).fill(1);
  S.order = Array.from({ length: S.N }, (_, i) => i).sort((a, b) => S.deg[b] - S.deg[a] || (a - b));
  STAR = new Float32Array(S.N); S.order.slice(0, 25).forEach((i, r) => { STAR[i] = r < 7 ? 1 : 0.7; });
  S.clusters = (d.c || []).map((c, k) => ({ k, label: c[0], top: c[1], count: c[2], members: [], x: 0, y: 0, born: -1e6 }));
  for (let i = 0; i < S.N; i++) if (S.cl[i] >= 0 && S.clusters[S.cl[i]]) S.clusters[S.cl[i]].members.push(i);
  for (const c of S.clusters) { let b = Infinity; for (const i of c.members) b = Math.min(b, S.born[i]); c.born = b; }
  S.visG = S.groups.map(() => true);
  S.vis = new Uint8Array(S.N).fill(1); S.evis = new Uint8Array(S.E).fill(1);
  S.lvl = new Int8Array(S.N).fill(-1); S.hl = new Uint8Array(S.N); S.ehl = new Uint8Array(S.E);
  return d;
}
// the name on the graph only (search and the inspector keep the full title): this year's dates short, like the reference's tiny names
function shortName(t, yr) {
  if (!/^\d{4}$/.test(yr || '')) return t;
  return t.replace(new RegExp(`^Day ${yr}-(\\d{2})-(\\d{2})$`), (_m, mo, d) => `${MON[+mo - 1]} ${+d}`)
    .replace(new RegExp(`^Week ${yr}-W(\\d{2})$`), 'W$1')
    .replace(new RegExp(`^Month ${yr}-(\\d{2})$`), (_m, mo) => MON[+mo - 1])
    .replace(new RegExp(`${yr}-(\\d{2})-(\\d{2})`), (_m, mo, d) => `${MON[+mo - 1]} ${+d}`);
}
const gkey = (i) => S.groups[S.grp[i]][0];
const glabel = (i) => S.groups[S.grp[i]][1];
const isOn = (i) => S.vis[i] && S.born[i] <= S.cut;                      // drawn now (filters + the playback date)
const fileOf = (i) => `${S.gdir[S.grp[i]] ? S.gdir[S.grp[i]] + '/' : ''}${S.id[i]}.md`;

// the phone stands the wide layout upright: world = the file's x / y turned a quarter (stretched toward the screen's shape, up to 1.12x)
function orient() {
  const portrait = S.H > S.W * 1.05;
  if (S.oriented && portrait === S.portrait) return false;
  S.portrait = portrait; S.oriented = true;
  let k = 1;
  if (portrait) {
    const span = (arr) => { const v = Array.from(arr).sort((p, q) => p - q), c = Math.floor(v.length * 0.006); return Math.max(1, v[v.length - 1 - c] - v[c]); };
    const ins = insets(true), want = (S.H - ins.t - ins.b) / Math.max(1, S.W - ins.l - ins.r);
    k = clamp(want / (span(S.dx) / span(S.dy)), 1, 1.12);          // a touch taller, never a column
  }
  S.stretch = k;
  for (let i = 0; i < S.N; i++) {
    if (portrait) { S.X[i] = -S.dy[i]; S.Y[i] = S.dx[i] * k; } else { S.X[i] = S.dx[i]; S.Y[i] = S.dy[i]; }
  }
  for (const c of S.clusters) {
    let x = 0, y = 0;
    for (const i of c.members) { x += S.X[i]; y += S.Y[i]; }
    c.x = x / Math.max(1, c.members.length); c.y = y / Math.max(1, c.members.length);
  }
  return true;
}
const toFile = (x, y) => (S.portrait ? [y / S.stretch, -x] : [x, y]);
const fromFile = (x, y) => (S.portrait ? [-y, x * S.stretch] : [x, y]);

// ------------------------------------------------------------------------------------------------ sizes and colours
const SAT = 12, MEGA = 300;                                                     // satellites: < 12 links; mega hubs: > 300
const isSat = (i) => S.deg[i] < SAT && S.grp[i] !== HUB_G;
const isMega = (i) => S.deg[i] > MEGA;
function nodeSize(i) { return isSat(i) ? 0.85 + 0.16 * Math.pow(S.deg[i], 0.42) : 1.15 + 0.5 * Math.pow(S.deg[i], 0.32); }   // core radius, CSS px at fit
const clusterSize = (c) => 2.4 + 0.5 * Math.sqrt(c.count);
function nodeColor(i) {
  const c = hex(gst(gkey(i)).c), d = S.deg[i];
  const w = clamp((Math.log2(d + 1) - 3) / 6, 0, 0.85);                                                    // the hubs burn white
  return [c[0] + (1 - c[0]) * w, c[1] + (1 - c[1]) * w, c[2] + (1 - c[2]) * w];
}
function nodeAlpha(i) { return isSat(i) ? 0.66 : clamp(0.62 + 0.1 * Math.log2(S.deg[i] + 1), 0.72, 1); }
// link light, by kind: the hub-to-hub web bright, a satellite's spoke faint; the rays of a mega hub (the starburst of the reference)
// fine and fading toward the hub (thousands meet there; the tone map keeps even that from burning white)
function edgeAlpha(k) {
  const a = S.ea[k], b = S.eb[k], m = Math.max(S.deg[a], S.deg[b]);
  const ma = isMega(a), mb = isMega(b), sa = isSat(a), sb = isSat(b);
  if (ma && mb) return 0.55;
  if (ma || mb) return (ma ? sb : sa) ? 0.03 : 0.16;
  if (!sa && !sb) return clamp(3.2 / Math.pow(m, 0.5), 0.28, 0.75);
  if (sa && sb) return 0.07;
  return clamp(0.8 / Math.pow(m, 0.5), 0.07, 0.2);
}
function edgeEnd(k, v) {                                         // the light at one end of a link: a star's rays a touch brighter at the star
  const o = v === S.ea[k] ? S.eb[k] : S.ea[k];
  if (isMega(v) && isMega(o)) return 1;
  if (isMega(v)) return isSat(o) ? 0.3 : 0.75;
  if (STAR[v] && !isSat(o)) return 1.3;
  return 1;
}

// ------------------------------------------------------------------------------------------------ WebGL renderer (three r160)
const GL = {};
const VS_EDGE = `
attribute vec3 eCol; attribute float eA; attribute float eHL; attribute float eVis; attribute float eBirth;
uniform vec2 uC; uniform vec2 uK; uniform float uDim; uniform float uEdge; uniform float uCut; uniform float uFade;
varying vec3 vC; varying float vA;
void main() {
  gl_Position = vec4((position.xy - uC) * uK, 0.0, 1.0);
  float born = uFade > 0.0 ? clamp((uCut - eBirth) / uFade, 0.0, 1.0) : step(eBirth, uCut);
  float on = step(0.5, eHL);
  float lit = max(eA * 2.3, 0.2);                                     // a lit link always shows, even a faint spoke of a big hub
  vA = uEdge * eVis * born * mix(eA, mix(eA * 0.07, lit, on), uDim);
  vC = mix(eCol, vec3(0.86, 0.97, 1.0), on * uDim * 0.5);
  if (eVis * born < 0.001) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}`;
const FS_EDGE = `
varying vec3 vC; varying float vA;
void main() { gl_FragColor = vec4(vC * vA, 0.0); }`;
const VS_GOLD = `
attribute vec2 other; attribute float side;
uniform vec2 uC; uniform vec2 uK; uniform vec2 uRes; uniform float uPx;
varying float vS;
void main() {
  vec2 p = (position.xy - uC) * uK, o = (other - uC) * uK;
  vec2 d = (o - p) * uRes; float l = length(d);
  vec2 nrm = l > 0.0 ? vec2(-d.y, d.x) / l : vec2(0.0);
  gl_Position = vec4(p + nrm * side * 1.1 * uPx * 2.0 / uRes, 0.0, 1.0);
  vS = side;
}`;
const FS_GOLD = `
varying float vS;
void main() { float a = 1.0 - smoothstep(0.35, 1.0, abs(vS)); gl_FragColor = vec4(vec3(0.945, 0.757, 0.294) * a * 0.95, 0.0); }`;
const VS_NODE = `
attribute vec2 iPos; attribute float iSize; attribute vec3 iCol; attribute float iA; attribute float iHL; attribute float iVis; attribute float iBirth; attribute float iStar;
uniform vec2 uC; uniform vec2 uK; uniform float uDim; uniform vec2 uRes; uniform float uPx; uniform float uZ; uniform float uCut; uniform float uFade; uniform float uPulse;
varying vec2 vUv; varying vec3 vCol; varying float vA; varying float vCore; varying float vAA; varying float vHalo; varying float vWhite; varying float vStar; varying float vR;
void main() {
  float born = uFade > 0.0 ? clamp((uCut - iBirth) / uFade, 0.0, 1.0) : step(iBirth, uCut);
  float gold = step(2.5, iHL), sel = step(1.5, iHL) * (1.0 - gold), on = step(0.5, iHL);
  float age = uCut - iBirth;
  float pulse = uPulse * step(0.0, age) * exp(-age / max(uFade * 1.5, 1.0));
  float r = iSize * uZ * (1.0 + 0.35 * sel * uDim + 0.3 * gold) * (0.35 + 0.65 * born);
  float halo = clamp((iSize - 1.6) / 3.4, 0.0, 1.0);
  float R = r * (2.2 + 2.6 * halo + 1.4 * gold + 2.5 * pulse) + 2.0 + sel * uDim * r * 2.0;
  R = max(R, iStar * (1.0 - gold) * r * (4.5 + 3.5 * iStar));
  vUv = position.xy;
  gl_Position = vec4((iPos - uC) * uK + position.xy * R * uPx * 2.0 / uRes, 0.0, 1.0);
  vCore = r / R; vAA = 1.1 / max(R * uPx, 1.0);
  vA = iA * iVis * born * mix(1.0, mix(0.1, 1.0, on), uDim);
  vHalo = halo * (0.55 + 0.45 * on * uDim) + sel * uDim * 0.6 + gold * 0.55 + pulse * 0.7;
  vWhite = clamp(halo * 0.9 + 0.1, 0.1, 0.9) + sel * uDim * 0.3;
  vCol = mix(iCol, vec3(0.945, 0.757, 0.294), gold); vR = R;
  vStar = iStar * (1.0 - gold) * mix(1.0, mix(0.15, 1.0, on), uDim);
  if (iVis * born < 0.001) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}`;
const FS_NODE = `
varying vec2 vUv; varying vec3 vCol; varying float vA; varying float vCore; varying float vAA; varying float vHalo; varying float vWhite; varying float vStar; varying float vR;
void main() {
  float d = length(vUv);
  if (d > 1.0) discard;
  float core = 1.0 - smoothstep(vCore - vAA, vCore + vAA, d);
  float q = d / vCore;
  vec3 coreCol = mix(vCol, vec3(1.0), vWhite * clamp(1.0 - q * q, 0.0, 1.0));
  float glow = vHalo * (0.55 * exp(-q * q * 0.9) + 0.45 * exp(-q * 0.85)) * (1.0 - d);
  vec3 rgb = coreCol * core + vCol * glow * (1.0 - core);
  if (vStar > 0.0) {
    float th = 0.75 / max(vR, 1.0), sx = abs(vUv.x), sy = abs(vUv.y);
    float sp = exp(-sy / th) * pow(max(1.0 - sx, 0.0), 2.4) + exp(-sx / th) * pow(max(1.0 - sy, 0.0), 2.4);
    rgb += mix(vCol, vec3(1.0), 0.55) * vStar * sp * 0.45 * (1.0 - core);
  }
  gl_FragColor = vec4(rgb * vA, core * vA);
}`;
const VQ = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
// the tone map: the links' summed light, compressed by its brightest channel (the hue stays ice blue; dense cores glow, never clip)
const FS_TONE = `uniform sampler2D tSrc; uniform float uExp; uniform vec3 uBg; varying vec2 vUv;
void main() {
  vec3 c = texture2D(tSrc, vUv).rgb; float m = max(max(c.r, c.g), c.b) * uExp;
  float t = 1.0 - exp(-m);
  vec3 o = m > 1e-5 ? c * uExp * (t / m) : vec3(0.0);
  o = mix(o, vec3(t), smoothstep(1.2, 6.0, m) * 0.28);
  gl_FragColor = vec4(uBg + o, 1.0);
}`;

function nodeGeometry(n) {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  const A = {};
  for (const [name, size] of [['iPos', 2], ['iSize', 1], ['iCol', 3], ['iA', 1], ['iHL', 1], ['iVis', 1], ['iBirth', 1], ['iStar', 1]]) {
    A[name] = new Float32Array(Math.max(1, n) * size);
    g.setAttribute(name, new THREE.InstancedBufferAttribute(A[name], size));
  }
  g.instanceCount = n;
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  return [g, A];
}
function edgeGeometry(nEdges) {
  const g = new THREE.BufferGeometry();
  const A = { position: new Float32Array(Math.max(1, nEdges) * 4) };
  g.setAttribute('position', new THREE.BufferAttribute(A.position, 2));
  for (const [name, size] of [['eCol', 3], ['eA', 1], ['eHL', 1], ['eVis', 1], ['eBirth', 1]]) {
    A[name] = new Float32Array(Math.max(1, nEdges) * 2 * size);
    g.setAttribute(name, new THREE.BufferAttribute(A[name], size));
  }
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  return [g, A];
}
const dirty = (g, ...names) => { for (const n of names) g.attributes[n].needsUpdate = true; };

function makeGL() {
  if (QS.get('gl') === '0') throw new Error('WebGL off (?gl=0)');
  const probe = document.createElement('canvas');
  if (!(probe.getContext('webgl2') || probe.getContext('webgl'))) throw new Error('no WebGL');
  const r = new THREE.WebGLRenderer({ canvas: el.gl, antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
  r.setClearColor(BG, 1);
  r.autoClear = false;
  GL.r = r; GL.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, -1, 1);
  GL.gl2 = r.capabilities.isWebGL2;
  GL.lightOK = GL.gl2 && (r.extensions.has('EXT_color_buffer_float') || r.extensions.has('EXT_color_buffer_half_float'));
  const add = { transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor };
  GL.u = { uC: { value: new THREE.Vector2() }, uK: { value: new THREE.Vector2(1, 1) }, uDim: { value: 0 }, uEdge: { value: 1 },
    uRes: { value: new THREE.Vector2(1, 1) }, uPx: { value: 1 }, uZ: { value: 1 }, uCut: { value: 1e9 }, uFade: { value: 0 }, uPulse: { value: 0 } };
  const emat = new THREE.ShaderMaterial({ vertexShader: VS_EDGE, fragmentShader: FS_EDGE, uniforms: GL.u, ...add });
  const nmat = new THREE.ShaderMaterial({ vertexShader: VS_NODE, fragmentShader: FS_NODE, uniforms: GL.u, ...add });
  // the links
  const [eg, EA] = edgeGeometry(S.E);
  const ncol = Array.from({ length: S.N }, (_, i) => nodeColor(i));
  for (let k = 0; k < S.E; k++) {
    const a = S.ea[k], b = S.eb[k], al = edgeAlpha(k), eb = Math.max(S.born[a], S.born[b]);
    for (let j = 0; j < 2; j++) {
      const v = j ? b : a, o = 2 * k + j, c = ncol[v];
      EA.eCol[3 * o] = c[0] * 0.15 + ICE[0] * 0.85; EA.eCol[3 * o + 1] = c[1] * 0.15 + ICE[1] * 0.85; EA.eCol[3 * o + 2] = c[2] * 0.15 + ICE[2] * 0.85;
      EA.eA[o] = al * edgeEnd(k, v); EA.eVis[o] = 1; EA.eBirth[o] = eb;
    }
  }
  GL.eg = eg; GL.EA = EA;
  GL.lines = new THREE.LineSegments(eg, emat); GL.lines.frustumCulled = false;
  // the cluster bundles (cluster mode): rebuilt when clusters open / close
  const [ag, AA] = edgeGeometry(S.E);
  ag.setDrawRange(0, 0); GL.ag = ag; GL.AA = AA;
  GL.alines = new THREE.LineSegments(ag, emat); GL.alines.frustumCulled = false;
  // the notes: one quad, N instances, drawn by links so the hubs sit on top
  const [ng, NA] = nodeGeometry(S.N);
  const up = [...S.order].reverse();
  GL.slot = new Uint32Array(S.N); up.forEach((i, s) => { GL.slot[i] = s; });
  up.forEach((i, s) => {
    NA.iSize[s] = nodeSize(i); NA.iCol.set(ncol[i], 3 * s); NA.iA[s] = nodeAlpha(i); NA.iStar[s] = STAR[i]; NA.iBirth[s] = S.born[i]; NA.iVis[s] = 1;
  });
  GL.ng = ng; GL.NA = NA;
  GL.nodes = new THREE.Mesh(ng, nmat); GL.nodes.frustumCulled = false;
  // the cluster nodes
  const K = Math.max(1, S.clusters.length);
  const [cg, CA] = nodeGeometry(K);
  S.clusters.forEach((c, k) => { CA.iSize[k] = clusterSize(c); CA.iCol.set([0.86, 0.96, 1], 3 * k); CA.iA[k] = 0.95; CA.iBirth[k] = c.born; CA.iVis[k] = 0; });
  cg.instanceCount = S.clusters.length;
  GL.cg = cg; GL.CA = CA;
  GL.cnodes = new THREE.Mesh(cg, nmat); GL.cnodes.frustumCulled = false;
  // the gold links (ORACLE's retrieved path): a few thick screen-space quads
  const GMAX = 600, gg = new THREE.BufferGeometry();
  GL.GA = { position: new Float32Array(GMAX * 4 * 2), other: new Float32Array(GMAX * 4 * 2), side: new Float32Array(GMAX * 4) };
  gg.setAttribute('position', new THREE.BufferAttribute(GL.GA.position, 2));
  gg.setAttribute('other', new THREE.BufferAttribute(GL.GA.other, 2));
  gg.setAttribute('side', new THREE.BufferAttribute(GL.GA.side, 1));
  const idx = new Uint32Array(GMAX * 6);
  for (let q = 0; q < GMAX; q++) { idx.set([4 * q, 4 * q + 1, 4 * q + 2, 4 * q + 1, 4 * q + 3, 4 * q + 2], 6 * q); }
  gg.setIndex(new THREE.BufferAttribute(idx, 1)); gg.setDrawRange(0, 0);
  gg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  GL.gg = gg; GL.GMAX = GMAX;
  GL.glines = new THREE.Mesh(gg, new THREE.ShaderMaterial({ vertexShader: VS_GOLD, fragmentShader: FS_GOLD, uniforms: GL.u, ...add })); GL.glines.frustumCulled = false;
  GL.eScene = new THREE.Scene(); GL.eScene.add(GL.lines, GL.alines);
  GL.nScene = new THREE.Scene(); GL.nScene.add(GL.glines, GL.nodes, GL.cnodes);
  // full-screen passes: tone map, blur, bloom add
  const tri = new THREE.BufferGeometry();
  tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 3, -1, -1, 3]), 2));
  tri.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
  const bg = hex('#050608');
  GL.tone = new THREE.ShaderMaterial({ uniforms: { tSrc: { value: null }, uExp: { value: S.exposure }, uBg: { value: new THREE.Vector3(...bg) } },
    vertexShader: VQ, fragmentShader: FS_TONE, depthTest: false, depthWrite: false, blending: THREE.NoBlending });
  GL.blur = new THREE.ShaderMaterial({ uniforms: { tSrc: { value: null }, uDir: { value: new THREE.Vector2() } }, vertexShader: VQ, depthTest: false, depthWrite: false,
    blending: THREE.NoBlending,
    fragmentShader: `uniform sampler2D tSrc; uniform vec2 uDir; varying vec2 vUv;
      void main() {
        vec3 c = texture2D(tSrc, vUv).rgb * 0.2270;
        c += (texture2D(tSrc, vUv + uDir * 1.3846).rgb + texture2D(tSrc, vUv - uDir * 1.3846).rgb) * 0.3162;
        c += (texture2D(tSrc, vUv + uDir * 3.2308).rgb + texture2D(tSrc, vUv - uDir * 3.2308).rgb) * 0.0703;
        gl_FragColor = vec4(c, 1.0);
      }` });
  GL.add = new THREE.ShaderMaterial({ uniforms: { tSrc: { value: null }, uK: { value: 1 } }, vertexShader: VQ, ...add,
    fragmentShader: `uniform sampler2D tSrc; uniform float uK; varying vec2 vUv;
      void main() { vec3 c = texture2D(tSrc, vUv).rgb; gl_FragColor = vec4(c * c * uK * 1.6 + c * uK * 0.5, 0.0); }` });
  GL.quad = new THREE.Mesh(tri, GL.tone); GL.quad.frustumCulled = false;
  GL.qScene = new THREE.Scene(); GL.qScene.add(GL.quad);
  el.gl.addEventListener('webglcontextlost', (ev) => { ev.preventDefault(); fail('The graphics chip was reset. Reload the page to see the graph again.'); });
  S.mode = 'webgl';
  const rtOpt = { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, stencilBuffer: false };
  return {
    positions() {
      const P = EA.position;
      for (let k = 0; k < S.E; k++) {
        const a = S.ea[k], b = S.eb[k];
        P[4 * k] = S.X[a]; P[4 * k + 1] = S.Y[a]; P[4 * k + 2] = S.X[b]; P[4 * k + 3] = S.Y[b];
      }
      for (let i = 0; i < S.N; i++) { const s = GL.slot[i]; NA.iPos[2 * s] = S.X[i]; NA.iPos[2 * s + 1] = S.Y[i]; }
      S.clusters.forEach((c, k) => { CA.iPos[2 * k] = c.x; CA.iPos[2 * k + 1] = c.y; });
      dirty(eg, 'position'); dirty(ng, 'iPos'); dirty(cg, 'iPos');
      this.bundles(); this.goldLines();
    },
    flags() {
      for (let i = 0; i < S.N; i++) { const s = GL.slot[i]; NA.iVis[s] = S.vis[i]; NA.iHL[s] = S.hl[i]; }
      for (let k = 0; k < S.E; k++) { EA.eVis[2 * k] = EA.eVis[2 * k + 1] = S.evis[k]; EA.eHL[2 * k] = EA.eHL[2 * k + 1] = S.ehl[k] ? 1 : 0; }
      S.clusters.forEach((c, k) => { CA.iVis[k] = S.clusterMode && S.collapsed.has(k) && S.cpres[k] ? 1 : 0; CA.iHL[k] = 0; });
      dirty(ng, 'iVis', 'iHL'); dirty(eg, 'eVis', 'eHL'); dirty(cg, 'iVis', 'iHL');
      this.bundles(); this.goldLines();
    },
    bundles() {
      const P = AA.position, n = S.agg.length;
      for (let j = 0; j < n; j++) {
        const [pa, pb, cnt, born] = S.agg[j], A = repPos(pa), B = repPos(pb);
        P[4 * j] = A[0]; P[4 * j + 1] = A[1]; P[4 * j + 2] = B[0]; P[4 * j + 3] = B[1];
        const al = clamp(0.1 + 0.09 * Math.log2(cnt + 1), 0.1, 0.7);
        for (let e = 0; e < 2; e++) {
          const o = 2 * j + e;
          AA.eCol[3 * o] = ICE[0]; AA.eCol[3 * o + 1] = ICE[1]; AA.eCol[3 * o + 2] = ICE[2];
          AA.eA[o] = al; AA.eVis[o] = 1; AA.eHL[o] = 0; AA.eBirth[o] = born;
        }
      }
      ag.setDrawRange(0, n * 2);
      dirty(ag, 'position', 'eCol', 'eA', 'eVis', 'eHL', 'eBirth');
    },
    goldLines() {
      const G = GL.GA, list = S.goldList.slice(0, GL.GMAX);
      list.forEach(([a, b], q) => {
        for (let v = 0; v < 4; v++) {
          const me = v < 2 ? a : b, ot = v < 2 ? b : a, o = 4 * q + v;
          G.position[2 * o] = S.X[me]; G.position[2 * o + 1] = S.Y[me]; G.other[2 * o] = S.X[ot]; G.other[2 * o + 1] = S.Y[ot];
          G.side[o] = (v % 2 ? -1 : 1) * (v < 2 ? 1 : -1);
        }
      });
      gg.setDrawRange(0, list.length * 6);
      dirty(gg, 'position', 'other', 'side');
    },
    size() {
      r.setPixelRatio(S.dpr); r.setSize(S.W, S.H, false);
      const w = Math.round(S.W * S.dpr), hh = Math.round(S.H * S.dpr);
      GL.useLight = GL.lightOK && S.q >= 2 && QS.get('light') !== '0';
      if (GL.useLight) {
        const samples = S.dpr < 2.5 ? 4 : 0;
        if (!GL.rtE || GL.rtE.samples !== samples) {
          if (GL.rtE) GL.rtE.dispose();
          GL.rtE = new THREE.WebGLRenderTarget(w, hh, { type: THREE.HalfFloatType, samples, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, stencilBuffer: false });
        }
        GL.rtE.setSize(w, hh);
      }
      GL.bloom = S.q >= 3 && QS.get('bloom') !== '0';
      if (GL.bloom) {
        if (!GL.rtA) { GL.rtA = new THREE.WebGLRenderTarget(4, 4, rtOpt); GL.rtB = new THREE.WebGLRenderTarget(4, 4, rtOpt); }
        const bw = Math.max(4, Math.round(w / 4)), bh = Math.max(4, Math.round(hh / 4));
        GL.rtA.setSize(bw, bh); GL.rtB.setSize(bw, bh); GL.bw = bw; GL.bh = bh;
      }
    },
    draw() {
      const u = GL.u;
      u.uC.value.set(S.cx, S.cy); u.uK.value.set(2 * S.s / S.W, -2 * S.s / S.H);
      u.uRes.value.set(S.W * S.dpr, S.H * S.dpr); u.uPx.value = S.dpr;
      const zf = S.s / S.fitS;
      u.uZ.value = clamp(Math.pow(zf, 0.42), 0.7, 3.2) * (isWide() ? 1 : 0.92);
      u.uEdge.value = edgeGain(zf);
      u.uDim.value = S.dim; u.uCut.value = Number.isFinite(S.cut) ? S.cut : 1e9;
      u.uFade.value = S.playing && S.mot === 'full' ? 12 : S.playing && S.mot === 'reduced' ? 0 : 0;
      u.uPulse.value = S.playing && S.mot === 'full' ? 1 : 0;
      r.setRenderTarget(null); r.setClearColor(BG, 1); r.clear();
      if (GL.useLight) {
        r.setRenderTarget(GL.rtE); r.setClearColor(0x000000, 0); r.clear();
        r.render(GL.eScene, GL.cam);
        r.setRenderTarget(null);
        GL.quad.material = GL.tone; GL.tone.uniforms.tSrc.value = GL.rtE.texture; GL.tone.uniforms.uExp.value = S.exposure;
        r.render(GL.qScene, GL.cam);
      } else r.render(GL.eScene, GL.cam);
      if (GL.bloom) {
        const eg0 = u.uEdge.value; u.uEdge.value = eg0 * 0.16;             // a quarter-size line is 4x wider on screen: same light, 1/4 the alpha
        r.setRenderTarget(GL.rtA); r.setClearColor(0x000000, 0); r.clear(); r.render(GL.eScene, GL.cam); r.render(GL.nScene, GL.cam);
        u.uEdge.value = eg0;
        GL.quad.material = GL.blur;
        for (let p = 0; p < 2; p++) {
          GL.blur.uniforms.tSrc.value = GL.rtA.texture; GL.blur.uniforms.uDir.value.set((p + 1) / GL.bw, 0); r.setRenderTarget(GL.rtB); r.render(GL.qScene, GL.cam);
          GL.blur.uniforms.tSrc.value = GL.rtB.texture; GL.blur.uniforms.uDir.value.set(0, (p + 1) / GL.bh); r.setRenderTarget(GL.rtA); r.render(GL.qScene, GL.cam);
        }
        r.setRenderTarget(null);
        GL.quad.material = GL.add; GL.add.uniforms.tSrc.value = GL.rtA.texture; GL.add.uniforms.uK.value = S.bloomK;
        r.render(GL.qScene, GL.cam);
      }
      r.render(GL.nScene, GL.cam);
    },
    finish() { const g = r.getContext(), px = new Uint8Array(4); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); },   // waits for the GPU
    probe() {
      const g = r.getContext(); this.draw();
      const w = g.drawingBufferWidth, hh = g.drawingBufferHeight, px = new Uint8Array(4);
      let lit = 0, tot = 0, white = 0;
      for (let y = 0; y < 24; y++) for (let x = 0; x < 24; x++) {
        g.readPixels(Math.floor((x + 0.5) * w / 24), Math.floor((y + 0.5) * hh / 24), 1, 1, g.RGBA, g.UNSIGNED_BYTE, px);
        tot++; if (px[0] + px[1] + px[2] > 40) lit++;
      }
      let sum = 0; const big = new Uint8Array(w * 4); g.readPixels(0, Math.floor(hh / 2), w, 1, g.RGBA, g.UNSIGNED_BYTE, big);
      for (let x = 0; x < w; x++) { sum += big[4 * x] + big[4 * x + 1] + big[4 * x + 2]; if (big[4 * x] > 250 && big[4 * x + 1] > 250 && big[4 * x + 2] > 250) white++; }
      return { lit, tot, rowSum: sum, white, w, h: hh, light: !!GL.useLight, bloom: !!GL.bloom };
    },
    pixel(x, y) {                                                  // the colour drawn at a CSS point (tests: gold really is gold)
      const g = r.getContext(); this.draw();
      const px = new Uint8Array(4); g.readPixels(Math.round(x * S.dpr), Math.round((S.H - y) * S.dpr), 1, 1, g.RGBA, g.UNSIGNED_BYTE, px);
      return Array.from(px.slice(0, 3));
    },
  };
}
function edgeGain(zf) {
  const d = S.dpr >= 2.5 ? 1.3 : S.dpr >= 1.5 ? 1.15 : 0.95;
  return S.edgeK * d * clamp(0.82 + 0.22 * Math.log2(Math.max(zf, 0.5)), 0.7, 1.6);
}
function repPos(p) { if (p >= S.N) { const c = S.clusters[p - S.N]; return [c.x, c.y]; } return [S.X[p], S.Y[p]]; }

// ------------------------------------------------------------------------------------------------ Canvas 2D fallback (no WebGL)
function make2D() {
  const ctx = el.gl.getContext('2d');
  if (!ctx) throw new Error('no 2D canvas');
  S.mode = '2d';
  const sprites = {};
  const sprite = (key) => {
    if (sprites[key]) return sprites[key];
    const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
    const col = key === 'gold' ? [241, 193, 75] : hex(gst(key).c).map((v) => Math.round(v * 255));
    const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grd.addColorStop(0, 'rgba(255,255,255,1)'); grd.addColorStop(0.18, `rgba(${col},1)`); grd.addColorStop(0.3, `rgba(${col},.35)`);
    grd.addColorStop(1, `rgba(${col},0)`);
    g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
    return (sprites[key] = c);
  };
  return {
    positions() {}, flags() {}, bundles() {}, goldLines() {}, finish() {},
    size() { el.gl.width = Math.round(S.W * S.dpr); el.gl.height = Math.round(S.H * S.dpr); },
    draw() {
      const W = S.W, H = S.H, k = S.s, ox = W / 2 - S.cx * k, oy = H / 2 - S.cy * k;
      ctx.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
      ctx.globalCompositeOperation = 'source-over'; ctx.fillStyle = '#050608'; ctx.fillRect(0, 0, W, H);
      ctx.globalCompositeOperation = 'lighter'; ctx.lineWidth = 0.7;
      const zf = S.s / S.fitS, gain = edgeGain(zf) * 0.8;
      const buckets = [[], [], [], []];
      for (let e = 0; e < S.E; e++) {
        if (!S.evis[e] || Math.max(S.born[S.ea[e]], S.born[S.eb[e]]) > S.cut) continue;
        const a = edgeAlpha(e) * gain * (S.dim ? (S.ehl[e] ? 2.4 : 0.08) : 1);
        buckets[a > 0.9 ? 3 : a > 0.4 ? 2 : a > 0.15 ? 1 : 0].push(e);
      }
      const alph = [0.06, 0.2, 0.45, 0.95];
      buckets.forEach((list, bi) => {
        if (!list.length) return;
        ctx.strokeStyle = `rgba(141,215,234,${alph[bi] * 0.55})`;
        ctx.beginPath();
        for (const e of list) { const a = S.ea[e], b = S.eb[e]; ctx.moveTo(S.X[a] * k + ox, S.Y[a] * k + oy); ctx.lineTo(S.X[b] * k + ox, S.Y[b] * k + oy); }
        ctx.stroke();
      });
      if (S.agg.length) {
        ctx.strokeStyle = 'rgba(141,215,234,.3)'; ctx.beginPath();
        for (const [pa, pb] of S.agg) { const A = repPos(pa), B = repPos(pb); ctx.moveTo(A[0] * k + ox, A[1] * k + oy); ctx.lineTo(B[0] * k + ox, B[1] * k + oy); }
        ctx.stroke();
      }
      if (S.goldList.length) {
        ctx.globalCompositeOperation = 'source-over'; ctx.strokeStyle = 'rgba(241,193,75,.95)'; ctx.lineWidth = 1.8; ctx.beginPath();
        for (const [a, b] of S.goldList) { ctx.moveTo(S.X[a] * k + ox, S.Y[a] * k + oy); ctx.lineTo(S.X[b] * k + ox, S.Y[b] * k + oy); }
        ctx.stroke(); ctx.globalCompositeOperation = 'lighter';
      }
      const z = clamp(Math.pow(zf, 0.42), 0.7, 3.2);
      for (let j = S.N - 1; j >= 0; j--) {
        const i = S.order[j];
        if (!isOn(i)) continue;
        const x = S.X[i] * k + ox, y = S.Y[i] * k + oy, r = nodeSize(i) * z * (S.hl[i] === 3 ? 4.6 : 3.4);
        if (x < -r || y < -r || x > W + r || y > H + r) continue;
        ctx.globalAlpha = S.dim && !S.hl[i] ? 0.12 : nodeAlpha(i);
        ctx.drawImage(sprite(S.hl[i] === 3 ? 'gold' : gkey(i)), x - r, y - r, 2 * r, 2 * r);
      }
      if (S.clusterMode) {
        ctx.globalAlpha = 0.95;
        S.clusters.forEach((c, kk) => {
          if (!S.collapsed.has(kk) || !S.cpres[kk]) return;
          const r = clusterSize(c) * z * 3; ctx.drawImage(sprite('hub'), c.x * k + ox - r, c.y * k + oy - r, 2 * r, 2 * r);
        });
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
    pixel(x, y) { this.draw(); const d = ctx.getImageData(Math.round(x * S.dpr), Math.round(y * S.dpr), 1, 1).data; return [d[0], d[1], d[2]]; },
  };
}

// ------------------------------------------------------------------------------------------------ view: fit, fly, zoom
function sheetTop() {                                             // the phone's inspector covers the stage from here down (stage px)
  if (isWide() || el.insp.hidden || EMBED) return S.H;
  const t = el.insp.getBoundingClientRect().top - el.stage.getBoundingClientRect().top;
  return clamp(t, 40, S.H);
}
function insets(plain) {
  if (EMBED) return { t: 16, b: 16, l: 16, r: 16 };
  if (isWide()) return { t: 24, b: 24, l: 238, r: plain || el.insp.hidden ? 70 : 410 };
  return { t: 10, b: plain ? 10 : Math.max(10, S.H - sheetTop() + 10), l: 58, r: 10 };
}
function fitView(only) {
  const xs = [], ys = [];
  for (let i = 0; i < S.N; i++) { if ((only ? only[i] : isOn(i))) { xs.push(S.X[i]); ys.push(S.Y[i]); } }
  if (S.clusterMode && !only) S.clusters.forEach((c, k) => { if (S.collapsed.has(k) && S.cpres[k]) { xs.push(c.x); ys.push(c.y); } });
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
  const all = new Uint8Array(S.N).fill(1);
  const keep = el.insp.hidden; el.insp.hidden = true;               // the scale of "the whole graph", sheet or not
  const f = fitView(all); el.insp.hidden = keep; S.fitS = f.s; return f;
}
function flyTo(to, ms = flyMs()) {
  S.coast = null;
  to.s = clamp(to.s, S.fitS * 0.45, S.fitS * 60);
  if (!S.ready || ms <= 0) { S.cx = to.cx; S.cy = to.cy; S.s = to.s; S.fly = null; changed(); return; }
  S.fly = { from: { cx: S.cx, cy: S.cy, s: S.s }, to, t0: performance.now(), ms };
  kick();
}
function zoomAt(f, px, py, animate) {
  const ns = clamp(S.s * f, S.fitS * 0.45, S.fitS * 60);
  const wx = S.cx + (px - S.W / 2) / S.s, wy = S.cy + (py - S.H / 2) / S.s;
  const to = { s: ns, cx: wx - (px - S.W / 2) / ns, cy: wy - (py - S.H / 2) / ns };
  if (animate) flyTo(to, S.mot === 'full' ? 380 : 0); else { S.fly = null; S.cx = to.cx; S.cy = to.cy; S.s = ns; changed(); }
}
function focusPoint(x, y, s) {                                      // put a world point in the middle of the part of the stage you can see
  const ins = insets();
  const tx = (ins.l + S.W - ins.r) / 2, ty = (ins.t + S.H - ins.b) / 2;
  flyTo({ s, cx: x - (tx - S.W / 2) / s, cy: y - (ty - S.H / 2) / s });
}
function focusNode(i, zoomIn = true) {
  let s = S.s;
  if (zoomIn) s = Math.max(S.s, S.fitS * (S.deg[i] > 200 ? 1.6 : S.deg[i] > 40 ? 3.2 : 5));
  focusPoint(S.X[i], S.Y[i], s);
}
function fitSet(mask) {                                            // fit a set with room round it, never closer than 3x the whole graph (1.8x for gold)
  const f = fitView(mask), s = Math.min(f.s * 0.8, S.fitS * (S.gold ? 1.8 : 3));
  const ins = insets(), tx = (ins.l + S.W - ins.r) / 2, ty = (ins.t + S.H - ins.b) / 2;
  const wx = f.cx + (tx - S.W / 2) / f.s, wy = f.cy + (ty - S.H / 2) / f.s;   // the set's centre in the world
  flyTo({ s, cx: wx - (tx - S.W / 2) / s, cy: wy - (ty - S.H / 2) / s });
}

// ------------------------------------------------------------------------------------------------ the frame loop (on demand only)
let R = null, raf = 0;
function changed() { S.dirtyLabels = true; kick(); }
function kick() { if (!raf && S.ready && !document.hidden) raf = requestAnimationFrame(frame); }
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
    const ms = dimMs(), step = ms ? dt / ms : 1;
    S.dim = S.dimTo > S.dim ? Math.min(S.dimTo, S.dim + step) : Math.max(S.dimTo, S.dim - step);
    busy = true;
  }
  if (S.playing) { playStep(dt); busy = true; S.dirtyLabels = true; }
  if (S.fadeUntil > now) busy = true;
  const j0 = performance.now();
  R.draw();
  if (S.dirtyLabels) {
    const sig = `${S.sel}|${S.hover}|${S.visVer || 0}|${S.hlVer || 0}|${S.labels}|${S.W}x${S.H}|${S.dim > 0.01}|${S.cut}`;
    const moving = busy || S.dragging || now - (S.lastWheel || 0) < 150;
    const follow = moving && S.placedPrev && sig === S.labelSig;
    drawLabels(follow); S.dirtyLabels = false;
    if (!follow) S.labelSig = sig;
    if (follow) { clearTimeout(S.fullT); S.fullT = setTimeout(() => { S.dirtyLabels = true; kick(); }, 160); }
  }
  const js = performance.now() - j0;
  if (S.lastFrame) { S.frames.push([dt, js]); if (S.frames.length > 600) S.frames.shift(); adapt(dt, busy || S.dragging); }
  S.lastFrame = now;
  if (busy || S.dragging) raf = requestAnimationFrame(frame);
  else S.lastFrame = 0;
}
// adaptive quality: slow animation frames (median > 30 ms over 24 of them) step the quality down one level; never back up by itself
function adapt(dt, animating) {
  if (S.qPinned || !animating || S.mode !== 'webgl') return;
  S.slow.push(dt); if (S.slow.length < 24) return;
  const m = S.slow.slice().sort((a, b) => a - b)[12]; S.slow.length = 0;
  if (m > 30 && S.q > 1) { S.q--; S.dpr = qDpr(); R.size(); changed(); }
}
const qDpr = () => { const d = Math.min(window.devicePixelRatio || 1, 3); return S.q >= 2 ? d : S.q === 1 ? Math.min(d, 1.5) : 1; };

// ------------------------------------------------------------------------------------------------ labels (2D overlay, level of detail)
const LW = new Map();
const FONT = ' Inter, -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui, sans-serif';
// tiny and thin like the reference ([3] = the picked note); the phone a size smaller, it is the more crowded screen
const FONT_PX = { desk: [9, 8, 7.5, 11.5], phone: [8.5, 7.5, 7.5, 11] };
const fontOf = (t, phone) => `${t === 3 ? 600 : t === 0 ? 500 : 400} ${(phone ? FONT_PX.phone : FONT_PX.desk)[t]}px` + FONT;
function tier(i) { const d = S.deg[i]; return d >= 70 ? 0 : d >= 14 ? 1 : 2; }
function textW(i, t, phone, txt) {
  const key = (i * 4 + t) * 2 + (phone ? 1 : 0);
  let w = txt ? null : LW.get(key);
  if (w == null) { lctx.font = fontOf(t, phone); w = lctx.measureText(txt || S.label[i]).width; if (!txt) LW.set(key, w); }
  return w;
}
// Greedy by importance: a name is kept only if its box (2 px apart) touches no name already placed and does not lie on a brighter dot.
// While the view moves the names already placed just follow; the full pass runs again ~160 ms after the move ends.
function drawLabels(follow) {
  const W = S.W, H = S.H, k = S.s, ox = W / 2 - S.cx * k, oy = H / 2 - S.cy * k;
  lctx.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
  lctx.clearRect(0, 0, W, H);
  if (!S.ready) { S.labelCount = 0; S.placedPrev = null; return; }
  const phone = !isWide(), FP = phone ? FONT_PX.phone : FONT_PX.desk;
  const zf = S.s / S.fitS, z = clamp(Math.pow(zf, 0.42), 0.7, 3.2) * (phone ? 0.92 : 1);
  const minDeg = Math.max(0, Math.round((phone ? 12 : 1) / Math.pow(zf, 1.25)));
  const budget = Math.round(W * H / (phone ? 1100 : 600));
  const PAD = 2, cell = 40, cols = Math.ceil(W / cell) + 2, grid = new Map();
  const cellsOf = (b, fn) => {
    for (let gx = Math.floor(b[0] / cell); gx <= Math.floor(b[2] / cell); gx++) for (let gy = Math.floor(b[1] / cell); gy <= Math.floor(b[3] / cell); gy++) fn(gy * cols + gx);
  };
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
  const o = el.wrap.getBoundingClientRect();                         // names never sit under the map's own buttons, the legend or the banner
  for (const c of document.querySelectorAll('.ku-ctl, .ku-legend, .ku-banner')) {
    const a = c.getBoundingClientRect();
    if (a.width && !c.hidden) put([a.left - o.left - 3, a.top - o.top - 3, a.right - o.left + 3, a.bottom - o.top + 3], -9, -1);
  }
  const focus = S.dim > 0.01 && (S.sel >= 0 || S.gold);
  for (const i of S.order) {                                       // the dots a name must not sit on: every hub-size note on screen
    if (S.deg[i] < SAT) break;
    if (!isOn(i) || (focus && !S.hl[i])) continue;
    const x = S.X[i] * k + ox, y = S.Y[i] * k + oy, r = nodeSize(i) * z * (STAR[i] ? 2.2 + 1.6 * STAR[i] : 1.1) + 1;
    if (x < -r || y < -r || x > W + r || y > H + r) continue;
    put([x - r, y - r, x + r, y + r], i, STAR[i] ? 1e9 : S.deg[i]);
  }
  const placed = [];
  const bottom = Math.min(H, sheetTop()) - 4;
  // cluster names first (cluster mode): "Month 2026-04 · 70"
  if (S.clusterMode && S.labels) {
    S.clusters.forEach((c, kk) => {
      if (!S.collapsed.has(kk) || !S.cpres[kk]) return;
      const x = c.x * k + ox, y = c.y * k + oy, r = clusterSize(c) * z + 4, txt = `${shortName(c.label, (S.asof || '').slice(0, 4))} · ${fmt(c.count)}`;
      const tw = textW(-1 - kk, 3, phone, txt), th = FP[3];
      const lx = clamp(x - tw / 2, 2, W - tw - 2), ly = y + r + th;
      if (ly > bottom || y < -20) return;
      const box = [lx - PAD, ly - th + 1 - PAD, lx + tw + PAD, ly + 2.5 + PAD];
      if (hit(box, -1, 1e9) === 2) return;
      put(box, -1, -1); placed.push([-1 - kk, lx, ly, 3, 'cluster', txt]);
    });
  }
  let cand;
  if (follow && S.placedPrev) cand = S.placedPrev;
  else if (focus) cand = S.order.filter((i) => S.hl[i]).sort((a, b) => (S.hl[b] - S.hl[a]) || (S.deg[b] - S.deg[a]));
  else cand = S.order;
  if (S.hover >= 0 && S.hover !== S.sel && !(follow && S.placedPrev)) cand = [S.hover, ...cand];
  if (S.sel >= 0 && !(follow && S.placedPrev)) cand = [S.sel, ...cand];
  const seen = new Set();
  let n = 0, hubs = 0;
  for (const i of cand) {
    if (n >= budget) break;
    if (!isOn(i) || seen.has(i)) continue;
    seen.add(i);
    const gold = S.hl[i] === 3;
    if (!S.labels && i !== S.sel && i !== S.hover && !gold) continue;
    const x = S.X[i] * k + ox, y = S.Y[i] * k + oy;
    if (x < -40 || y < -10 || x > W + 10 || y > bottom + 10) continue;
    const strong = i === S.sel || i === S.hover || gold || (S.cmp >= 0 && i === S.cmp);
    const always = strong || (focus ? true : hubs < (phone ? 7 : 12) && S.deg[i] >= 60);
    if (!follow && !always && S.deg[i] < minDeg && !(focus && zf > 1.6)) continue;
    let t = tier(i);
    if (strong) t = 3;
    const tw = textW(i, t, phone), th = FP[t], bp = gold ? 5 : 0;
    const r = nodeSize(i) * z * (STAR[i] ? 2.2 : 1) + 3 + bp;
    let pick = null, soft = null;
    const q = r * 0.72;
    for (const [lx, ly] of [[x + r, y + th * 0.36], [x - r - tw, y + th * 0.36], [x - tw / 2, y - r - 2], [x - tw / 2, y + r + th], [x + q, y - q - 1], [x + q, y + q + th - 1]]) {
      if (lx - bp < 2 || lx + tw + bp > W - 2 || ly - th - bp < 2 || ly + bp > bottom) continue;
      const box = [lx - PAD - bp, ly - th + 1 - PAD - bp, lx + tw + PAD + bp, ly + 2.5 + PAD + bp];
      const v = strong ? 0 : hit(box, i, S.deg[i]);
      if (v === 0) { pick = [lx, ly, box]; break; }
      if (v === 1 && !soft) soft = [lx, ly, box];
    }
    if (!pick && soft && S.deg[i] >= (phone ? 60 : 14)) pick = soft;
    if (!pick) continue;
    const [lx, ly, box] = pick;
    put(box, -1, -1);
    placed.push([i, lx, ly, t, gold ? 'gold' : strong ? 'strong' : '']);
    n++; if (S.deg[i] >= 60) hubs++;
  }
  for (const [i, lx, ly, t, kind, txt] of placed) {
    lctx.font = fontOf(t, phone);
    const label = txt || S.label[i];
    if (kind === 'gold') {                                          // ORACLE's retrieved notes: a small gold-edged tag (reference 09)
      const tw = textW(i, t, phone), th = FP[t];
      lctx.fillStyle = 'rgba(5,6,8,.86)'; lctx.strokeStyle = 'rgba(241,193,75,.9)'; lctx.lineWidth = 1;
      roundRect(lctx, lx - 5, ly - th - 2, tw + 10, th + 7, 4); lctx.fill(); lctx.stroke();
      lctx.fillStyle = '#f4f1e6'; lctx.fillText(label, lx, ly);
      continue;
    }
    if (kind === 'strong' || kind === 'cluster') { lctx.lineJoin = 'round'; lctx.lineWidth = 3; lctx.strokeStyle = 'rgba(4,4,7,.85)'; lctx.strokeText(label, lx, ly); lctx.fillStyle = '#f4fbff'; }
    else if (focus) lctx.fillStyle = 'rgba(184,200,210,.92)';
    else lctx.fillStyle = t === 0 ? '#c6ced6' : t === 1 ? '#9aa3ad' : '#7f8791';
    lctx.fillText(label, lx, ly);
  }
  S.labelCount = placed.length;
  if (!follow) S.placedPrev = placed.filter((p) => p[0] >= 0).map((p) => p[0]);
  S.labelBoxes = placed.map(([i, lx, ly, t, kind, txt]) => [i, lx - (kind === 'gold' ? 5 : 0), ly - FP[t] + 1 - (kind === 'gold' ? 3 : 0),
    lx + (txt ? textW(i, t, phone, txt) : textW(i, t, phone)) + (kind === 'gold' ? 5 : 0), ly + 2.5 + (kind === 'gold' ? 5 : 0)]);
}
function roundRect(c, x, y, w, hh, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + hh, r); c.arcTo(x + w, y + hh, x, y + hh, r); c.arcTo(x, y + hh, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }

// ------------------------------------------------------------------------------------------------ what is shown (filters) and lit (focus)
function recompute(opt = {}) {
  const cm = S.clusterMode;
  S.pres = S.pres || new Uint8Array(S.N);
  S.cpres = new Uint8Array(S.clusters.length);
  let nv = 0, ne = 0;
  for (let i = 0; i < S.N; i++) {
    const p = S.visG[S.grp[i]] && (!S.explore || S.explore[i]) ? 1 : 0;
    S.pres[i] = p;
    const inC = cm && S.cl[i] >= 0 && S.collapsed.has(S.cl[i]);
    if (p && inC) S.cpres[S.cl[i]] = 1;
    S.vis[i] = p && !inC ? 1 : 0; nv += p;
  }
  const agg = new Map();
  for (let k = 0; k < S.E; k++) {
    const a = S.ea[k], b = S.eb[k], on = S.relOn[S.ekind[k]] && S.pres[a] && S.pres[b];
    S.evis[k] = on && S.vis[a] && S.vis[b] ? 1 : 0; ne += on ? 1 : 0;
    if (cm && on && !S.evis[k]) {
      const ra = S.vis[a] ? a : S.N + S.cl[a], rb = S.vis[b] ? b : S.N + S.cl[b];
      if (ra === rb) continue;
      const key = ra < rb ? ra * 65536 + rb : rb * 65536 + ra, born = Math.max(S.born[a], S.born[b]);
      const cur = agg.get(key);
      if (cur) { cur[2]++; cur[3] = Math.min(cur[3], born); } else agg.set(key, [Math.min(ra, rb), Math.max(ra, rb), 1, born]);
    }
  }
  S.agg = [...agg.values()];
  S.shown = [nv, ne]; S.visVer = (S.visVer || 0) + 1;
  if (S.sel >= 0 && !S.vis[S.sel]) {
    if (S.pres[S.sel] && cm && S.cl[S.sel] >= 0) { S.collapsed.delete(S.cl[S.sel]); return recompute(opt); }   // its cluster opens
    select(-1, { quiet: true });
  }
  lights();
  if (!opt.quiet) { R.flags(); changed(); chipText(); legend(); }
}
// what is lit: ORACLE's gold, a comparison, or the selection out to the chosen depth (or one group of its links); the rest dims
function lights() {
  S.hl.fill(0); S.ehl.fill(0); S.lvl.fill(-1);
  let any = false;
  if (S.gold) {
    for (let i = 0; i < S.N; i++) if (S.gold[i]) S.hl[i] = 3;
    for (const k of S.goldE) S.ehl[k] = 2;
    any = true;
  } else if (S.sel >= 0 && S.cmp >= 0) {
    const a = S.sel, b = S.cmp, nb = new Set(S.adj[a]);
    S.hl[a] = S.hl[b] = 2;
    for (const j of S.adj[b]) if (nb.has(j) && S.vis[j]) S.hl[j] = 1;
    for (const k of [...S.inc[a], ...S.inc[b]]) {
      const o = S.ea[k] === a || S.ea[k] === b ? S.eb[k] : S.ea[k];
      if (S.evis[k] && (S.hl[o] === 1 || o === a || o === b)) S.ehl[k] = 1;
    }
    any = true;
  } else if (S.sel >= 0) {
    const s = S.sel;
    S.lvl[s] = 0; S.hl[s] = 2;
    if (S.focusG >= 0) {
      for (const k of S.inc[s]) { const o = S.ea[k] === s ? S.eb[k] : S.ea[k]; if (S.grp[o] === S.focusG && S.evis[k]) { S.hl[o] = 1; S.lvl[o] = 1; S.ehl[k] = 1; } }
    } else {
      const expanded = new Uint8Array(S.N);
      let front = [s];
      for (let d = 1; d <= S.depth; d++) {
        const next = [];
        for (const u of front) {
          if (d > 1 && !S.viaHubs && S.grp[u] === HUB_G) continue;              // hops do not pass through the index notes (they link to most)
          expanded[u] = 1;
          for (const k of S.inc[u]) {
            if (!S.evis[k]) continue;
            const v = S.ea[k] === u ? S.eb[k] : S.ea[k];
            if (S.lvl[v] < 0) { S.lvl[v] = d; S.hl[v] = 1; next.push(v); }
            if (S.lvl[v] === d) S.ehl[k] = 1;
          }
        }
        front = next;
      }
    }
    any = true;
  }
  S.dimTo = !any ? 0 : S.gold ? 0.75 : 1;                           // ORACLE's gold: the rest stays readable round it (reference 09)
  if (dimMs() === 0) S.dim = S.dimTo;
  S.hlVer = (S.hlVer || 0) + 1;
}
function relight() { lights(); R.flags(); changed(); }

// ------------------------------------------------------------------------------------------------ selection
function select(i, opt = {}) {
  if (S.cmpPick && i >= 0 && S.sel >= 0 && i !== S.sel) {          // Compare: the second note
    S.cmpPick = false; S.cmp = i; toast('');
    if (!S.vis[i] && S.cl[i] >= 0 && S.clusterMode) { S.collapsed.delete(S.cl[i]); recompute({ quiet: true }); }
    relight(); renderCompare();
    const m = new Uint8Array(S.N); m[S.sel] = 1; m[i] = 1; for (let j = 0; j < S.N; j++) if (S.hl[j]) m[j] = 1;
    fitSet(m);
    return;
  }
  S.cmpPick = false; S.cmp = -1; S.focusG = -1; S.itab = 'overview';
  if (i >= 0 && !S.pres[i]) { S.visG[S.grp[i]] = true; S.explore = null; banner(); }
  S.sel = i;
  if (i >= 0 && S.clusterMode && S.cl[i] >= 0 && S.collapsed.has(S.cl[i])) S.collapsed.delete(S.cl[i]);
  recompute({ quiet: true });
  R.flags(); changed(); chipText(); legend();
  if (EMBED) {
    if (i >= 0) post({ type: 'kg-select', id: S.nid[i], title: S.title[i] });
    return;
  }
  if (i >= 0) {
    openInspector(); renderInspector(i);
    if (opt.fly !== false) focusNode(i, opt.zoom !== false);
    try { const u = new URL(location.href); u.searchParams.set('id', S.nid[i]); u.searchParams.delete('n'); history.replaceState(null, '', u); } catch (e) { /* file: */ }
  } else {
    closeInspector();
    try { const u = new URL(location.href); u.searchParams.delete('id'); u.searchParams.delete('n'); history.replaceState(null, '', u); } catch (e) { /* file: */ }
  }
}

// ------------------------------------------------------------------------------------------------ the inspector (bottom sheet / side panel)
function openInspector() { if (el.insp.hidden) { el.insp.hidden = false; el.insp.classList.remove('full'); $('#kgGrab').setAttribute('aria-expanded', 'false'); } }
function sheetCover() {                                            // the phone's map controls ride just above the inspector sheet
  const c = isWide() || EMBED || el.insp.hidden ? 0 : Math.max(0, el.stage.getBoundingClientRect().bottom - el.insp.getBoundingClientRect().top);
  el.kg.style.setProperty('--sheet-cover', `${Math.round(c)}px`);
  el.kg.classList.toggle('ku-sheet-tall', c > el.stage.getBoundingClientRect().height - 130);
}
function closeInspector() { el.insp.hidden = true; el.insp.classList.remove('full'); }
function kv(icon, k, v) { const row = h('div', { class: 'ku-kv' }); row.append(svg(ICON[icon]), h('span', { text: k }), v && v.nodeType ? v : h('b', { text: v })); return row; }
function nbByGroup(i) {
  const by = new Map();
  for (const j of S.adj[i]) { if (!by.has(S.grp[j])) by.set(S.grp[j], []); by.get(S.grp[j]).push(j); }
  const byDate = (a, b) => (S.date[b] > S.date[a] ? 1 : S.date[b] < S.date[a] ? -1 : S.deg[b] - S.deg[a] || a - b);   // dated: newest first
  return [...by.entries()].map(([g, list]) => [g, list.sort(list.every((j) => S.date[j]) ? byDate : (a, b) => S.deg[b] - S.deg[a] || a - b)])
    .sort((a, b) => b[1].length - a[1].length || a[0] - b[0]);
}
function noteRow(j, extra) {
  return h('li', {}, h('button', { type: 'button', class: 'ku-row', onclick: () => select(j) }, gIcon(gkey(j)), h('span', { class: 't', text: S.title[j] }),
    h('small', { text: extra != null ? extra : `${fmt(S.deg[j])} links` })));
}
function renderInspector(i) {
  const b = el.body; b.textContent = '';
  const key = gkey(i), groups = nbByGroup(i);
  const close = h('button', { type: 'button', class: 'ku-ibtn', 'aria-label': 'Close the inspector', onclick: () => select(-1) }); close.append(svg(ICON.x));
  const ic = h('span', { class: 'ku-ih-ic', style: `--c:${gst(key).c}` }); ic.append(svg(gst(key).i));
  b.append(h('div', { class: 'ku-ih' }, ic, h('div', { class: 'ku-ih-t' }, h('h2', { id: 'kgSelTitle', text: S.title[i] }),
    h('p', { text: `${glabel(i)} · ${fmt(S.deg[i])} linked notes${S.date[i] ? ' · ' + S.date[i] : ''}` })), close));
  const tabs = h('div', { class: 'ku-tabs', role: 'tablist', 'aria-label': 'Linked notes by group' });
  const mk = (id, text) => h('button', { type: 'button', role: 'tab', 'data-tab': id, 'aria-selected': String(S.itab === id), onclick: () => { S.itab = id; if (id !== 'overview') S.focusG = +id; else S.focusG = -1; relight(); renderInspector(i); } }, text);
  tabs.append(mk('overview', 'Overview'));
  for (const [g, list] of groups) tabs.append(mk(String(g), `${S.groups[g][1]} (${fmt(list.length)})`));
  b.append(tabs);
  if (S.itab === 'overview') {
    const cards = h('div', { class: 'ku-cards' });
    const sumCard = h('section', { class: 'ku-card' });
    const h3 = h('h3'); h3.append(svg(ICON.doc), 'Summary'); sumCard.append(h3);
    sumCard.append(h('p', { class: 'ku-sum' + (S.sum[i] ? '' : ' none'), text: S.sum[i] || 'This note has no summary line.' }));
    if (S.date[i]) sumCard.append(kv('cal', 'Date:', S.date[i]));
    sumCard.append(kv('link', 'Links:', `${fmt(S.deg[i])} linked notes`));
    sumCard.append(kv('layers', 'Domain:', glabel(i)));
    if (S.cl[i] >= 0 && S.clusters[S.cl[i]]) sumCard.append(kv('cluster', 'Cluster:', `${S.clusters[S.cl[i]].label} (${fmt(S.clusters[S.cl[i]].count)} notes)`));
    sumCard.append(kv('file', 'Record:', h('code', { text: 'ZEUS Brain/' + fileOf(i) })));
    cards.append(sumCard);
    const ci = h('section', { class: 'ku-card' });
    const h3b = h('h3'); h3b.append(svg(ICON.net), 'Connected Intelligence'); ci.append(h3b);
    if (!groups.length) ci.append(h('p', { class: 'ku-note', text: 'No links from this note.' }));
    for (const [g, list] of groups) {
      const btn = h('button', { type: 'button', class: 'ku-ci' + (S.focusG === g ? ' on' : ''), 'aria-label': `${S.groups[g][1]}: ${list.length} linked notes, show them on the graph`,
        onclick: () => { S.focusG = S.focusG === g ? -1 : g; S.itab = S.focusG >= 0 ? String(g) : 'overview'; relight(); renderInspector(i); } },
      gIcon(S.groups[g][0]), h('span', { class: 't', text: S.groups[g][1] }), h('span', { class: 'n', text: fmt(list.length) }));
      btn.append(svg(ICON.chev)); ci.append(btn);
    }
    cards.append(ci);
    b.append(cards);
  } else {
    const g = +S.itab, list = (groups.find((x) => x[0] === g) || [g, []])[1];
    const wrap = h('div', {});
    let filter = null;
    const ul = h('ul', { class: 'ku-list' });
    const draw = () => {
      ul.textContent = '';
      const q = (filter ? filter.value : '').trim().toLowerCase();
      const rows = q ? list.filter((j) => S.title[j].toLowerCase().includes(q)) : list;
      for (const j of rows.slice(0, wrap.dataset.all ? rows.length : 60)) ul.append(noteRow(j));
      if (!wrap.dataset.all && rows.length > 60) ul.append(h('li', {}, h('button', { type: 'button', class: 'ku-row', onclick: () => { wrap.dataset.all = '1'; draw(); } }, h('span', { class: 't', text: `Show ${fmt(rows.length - 60)} more` }))));
      if (!rows.length) ul.append(h('li', { class: 'ku-note', text: 'No linked note matches.' }));
    };
    if (list.length > 12) { filter = h('input', { class: 'ku-filter', type: 'search', placeholder: `Filter ${fmt(list.length)} ${S.groups[g][1].toLowerCase()}`, 'aria-label': 'Filter these linked notes' }); filter.addEventListener('input', draw); wrap.append(filter); }
    wrap.append(ul); draw(); b.append(wrap);
    b.append(h('p', { class: 'ku-note', text: `Lit on the graph: ${S.title[i]} and its ${fmt(list.length)} linked ${S.groups[g][1].toLowerCase()}.` }));
  }
  const acts = h('div', { class: 'ku-acts' });
  const ex = h('button', { type: 'button', class: 'ku-btn', id: 'kgExplore', 'aria-pressed': String(!!S.explore), onclick: () => explore(i) }); ex.append(svg(ICON.net), h('span', { text: S.explore ? 'Show all' : 'Explore' }));
  if (!S.explore) ex.setAttribute('aria-label', 'Explore connections');
  const cp = h('button', { type: 'button', class: 'ku-btn', id: 'kgCompare', onclick: () => { S.cmpPick = true; toast(`Compare: tap another note, or search for it.`, 6000); } }); cp.append(svg(ICON.cmp), h('span', { text: 'Compare' }));
  const ask = h('a', { class: 'ku-btn gold', id: 'kgAsk', href: `dp/oracle.html?q=${encodeURIComponent(S.title[i])}&focus=${encodeURIComponent(S.nid[i])}` }); ask.append(svg(ICON.oracle), h('span', { text: 'Ask ORACLE' }));
  acts.append(ex, cp, ask);
  b.append(acts);
  b.scrollTop = 0;
}
function renderCompare() {
  const a = S.sel, c = S.cmp, b = el.body; b.textContent = '';
  const nb = new Set(S.adj[a]), shared = S.adj[c].filter((j) => nb.has(j)).sort((x, y) => S.deg[y] - S.deg[x]);
  const direct = S.ekey.has(a < c ? a * S.N + c : c * S.N + a);
  const close = h('button', { type: 'button', class: 'ku-ibtn', 'aria-label': 'Close the comparison', onclick: () => { S.cmp = -1; relight(); renderInspector(a); focusNode(a, false); } }); close.append(svg(ICON.back));
  b.append(h('div', { class: 'ku-ih' }, close, h('div', { class: 'ku-ih-t' }, h('h2', { id: 'kgCmpTitle', text: 'Compare' }),
    h('p', { text: `${direct ? 'Linked directly' : 'Not linked directly'} · ${fmt(shared.length)} shared linked ${shared.length === 1 ? 'note' : 'notes'}` }))));
  const col = (i) => {
    const card = h('section', { class: 'ku-card' }, h('h3', { text: S.title[i] }));
    card.append(kv('layers', 'Group:', glabel(i)), kv('link', 'Links:', fmt(S.deg[i])));
    if (S.date[i]) card.append(kv('cal', 'Date:', S.date[i]));
    card.append(h('p', { class: 'ku-sum' + (S.sum[i] ? '' : ' none'), text: S.sum[i] || 'No summary line.' }));
    return card;
  };
  b.append(h('div', { class: 'ku-cmp' }, col(a), col(c)));
  if (shared.length) {
    b.append(h('h3', { class: 'ku-note', text: 'Shared linked notes (lit on the graph)' }));
    b.append(h('ul', { class: 'ku-list' }, shared.slice(0, 30).map((j) => noteRow(j))));
    if (shared.length > 30) b.append(h('p', { class: 'ku-note', text: `and ${fmt(shared.length - 30)} more` }));
  }
  b.scrollTop = 0;
}
function explore(i) {
  if (S.explore) { S.explore = null; recompute(); banner(); renderInspector(i); flyTo(fitView()); return; }
  lights();
  const m = new Uint8Array(S.N); let n = 0;
  for (let j = 0; j < S.N; j++) if (S.lvl[j] >= 0) { m[j] = 1; n++; }
  S.explore = m; recompute(); renderInspector(i);
  banner(`Exploring ${S.title[i]} · ${fmt(n)} notes within ${S.depth} ${S.depth === 1 ? 'hop' : 'hops'}`);
  fitSet(m);
}
function banner(txt) {
  if (!txt) { el.banner.hidden = true; return; }
  el.bannerTxt.textContent = txt; el.banner.hidden = false;
}
let toastT = 0;
function toast(txt, ms = 3500) {
  clearTimeout(toastT);
  if (!txt) { el.toast.hidden = true; return; }
  el.toast.textContent = txt; el.toast.hidden = false; toastT = setTimeout(() => { el.toast.hidden = true; }, ms);
}

// ------------------------------------------------------------------------------------------------ popovers: domains, depth, relationships, views, display
function openPop(kind, anchor) {
  if (!el.pop.hidden && S.pop === kind) { closePop(); return; }
  closePop();
  S.pop = kind; S.popAnchor = anchor;
  el.popBody.textContent = '';
  if (kind === 'domains') popDomains(); else if (kind === 'depth') popDepth(); else if (kind === 'rels') popRels(); else if (kind === 'views') popViews(); else popDisplay();
  if (anchor) {
    const r = anchor.getBoundingClientRect();
    el.pop.style.setProperty('--pop-x', `${Math.round(clamp(r.left, 10, innerWidth - 370))}px`);
    anchor.setAttribute('aria-expanded', 'true');
  }
  el.pop.hidden = false; el.scrim.hidden = false;
  const first = el.pop.querySelector('button, input'); if (first && isWide()) first.focus({ preventScroll: true });
}
function closePop() {
  el.pop.hidden = true; el.scrim.hidden = true; S.pop = '';
  for (const b of document.querySelectorAll('[data-pop][aria-expanded="true"]')) b.setAttribute('aria-expanded', 'false');
}
function check(label, checked, onchange, extra, dot) {
  const inp = h('input', { type: 'checkbox' }); inp.checked = checked; inp.addEventListener('change', () => onchange(inp.checked));
  const box = h('span', { class: 'box' }); box.append(svg('M5 12.5l4.2 4L19 7'));
  return h('label', { class: 'ku-opt' }, inp, box, dot || null, h('span', { class: 't', text: label }), extra != null ? h('small', { text: extra }) : null);
}
function quick(items) { return h('div', { class: 'ku-quick' }, items.map(([t, fn]) => h('button', { type: 'button', class: 'ku-btn', onclick: fn }, t))); }
function popDomains() {
  el.popTitle.textContent = 'Domains';
  el.popBody.append(h('p', { text: 'Each domain is a folder of the ZEUS Brain vault. Untick one to take its notes and their links off the graph.' }));
  el.popBody.append(quick([['All', () => { S.visG = S.groups.map(() => true); recompute(); popRefresh(); }], ['None', () => { S.visG = S.groups.map(() => false); recompute(); popRefresh(); }]]));
  const order = S.groups.map((g, j) => j).sort((a, b) => S.groups[b][2] - S.groups[a][2]);
  for (const g of order) el.popBody.append(check(S.groups[g][1], S.visG[g], (on) => { S.visG[g] = on; recompute(); }, fmt(S.groups[g][2]), gDot(S.groups[g][0])));
}
function popDepth() {
  el.popTitle.textContent = 'Depth from the selected note';
  el.popBody.append(h('p', { text: 'How many hops out from the selected note are lit (and kept by Explore connections).' }));
  const seg = h('div', { class: 'ku-seg', role: 'group', 'aria-label': 'Depth' });
  for (const d of [1, 2, 3]) seg.append(h('button', { type: 'button', 'aria-pressed': String(S.depth === d), onclick: () => { S.depth = d; relight(); chipText(); popRefresh(); if (S.sel >= 0 && S.explore) { S.explore = null; explore(S.sel); } } }, `${d} ${d === 1 ? 'hop' : 'hops'}`));
  el.popBody.append(seg);
  el.popBody.append(check('Pass through the index notes', S.viaHubs, (on) => { S.viaHubs = on; relight(); }, null));
  el.popBody.append(h('p', { text: `The ${fmt(S.groups[HUB_G] ? S.groups[HUB_G][2] : 0)} ZEUS index notes link to most of the vault, so by default a second or third hop does not pass through them.` }));
  if (S.sel >= 0) { let n = 0; for (let i = 0; i < S.N; i++) if (S.lvl[i] > 0) n++; el.popBody.append(h('p', { text: `Now lit: ${fmt(n)} notes round ${S.title[S.sel]}.` })); }
}
function popRels() {
  el.popTitle.textContent = 'Relationships';
  el.popBody.append(h('p', { text: 'A link\'s kind is the two domains it joins. Untick a kind to hide those links (the notes stay).' }));
  el.popBody.append(quick([
    ['All', () => { S.relOn.fill(1); recompute(); popRefresh(); }],
    ['Hide index links', () => { S.kinds.forEach((k, j) => { S.relOn[j] = k.index ? 0 : 1; }); recompute(); popRefresh(); }],
    ['None', () => { S.relOn.fill(0); recompute(); popRefresh(); }],
  ]));
  S.kinds.forEach((k, j) => el.popBody.append(check(k.label, !!S.relOn[j], (on) => { S.relOn[j] = on ? 1 : 0; recompute(); }, fmt(k.count))));
}
function popDisplay() {
  el.popTitle.textContent = 'Display';
  el.popBody.append(check('Names on the graph', S.labels, (on) => { S.labels = on; store.set('kgraph.labels', on ? '1' : '0'); changed(); }, null));
  el.popBody.append(check('Group into clusters', S.clusterMode, (on) => setClusters(on), `${fmt(S.clusters.length)} clusters`));
  el.popBody.append(h('h3', { text: 'Motion' }));
  const seg = h('div', { class: 'ku-seg', role: 'group', 'aria-label': 'Motion' });
  for (const [v, t] of [['full', 'Full'], ['reduced', 'Reduced'], ['static', 'Static']]) seg.append(h('button', { type: 'button', 'aria-pressed': String(S.mot === v), onclick: () => { motion.set(v); popRefresh(); } }, t));
  el.popBody.append(seg);
  el.popBody.append(h('p', { text: 'Full: smooth flights and fades. Reduced: the view cuts, short fades. Static: nothing moves. Nothing moves while you are not touching the graph.' }));
  el.popBody.append(h('h3', { text: 'Drawing' }));
  el.popBody.append(h('p', { text: `${S.mode === 'webgl' ? 'WebGL' : 'Canvas 2D'}, quality ${S.q} of 3${S.qPinned ? ' (pinned)' : ' (steps down by itself on a slow phone)'}${GL.useLight ? ', light buffer on' : ''}${GL.bloom ? ', glow on' : ''}. Data: kgraph.json, ${fmt(S.N)} notes, ${fmt(S.E)} links${S.asof ? ', data up to ' + S.asof : ''}.` }));
}
function popRefresh() { if (!el.pop.hidden) { const k = S.pop, a = S.popAnchor; S.pop = ''; el.pop.hidden = true; openPop(k, a); } }

// saved views (this phone only: localStorage 'kg.views')
function readViews() { try { const v = JSON.parse(store.get('kg.views') || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
function writeViews(v) { store.set('kg.views', JSON.stringify(v.slice(0, 30))); }
function currentView() {
  const [fx, fy] = toFile(S.cx, S.cy);
  return { name: S.sel >= 0 ? S.title[S.sel] : S.visG.every(Boolean) ? 'Whole graph' : `${S.visG.filter(Boolean).length} domains`, at: new Date().toISOString().slice(0, 10),
    x: Math.round(fx), y: Math.round(fy), z: +(S.s / S.fitS).toFixed(3), off: S.groups.filter((g, j) => !S.visG[j]).map((g) => g[0]),
    rels: S.kinds.filter((k, j) => !S.relOn[j]).map((k) => k.key), depth: S.depth, viaHubs: S.viaHubs, sel: S.sel >= 0 ? S.nid[S.sel] : '',
    explore: !!S.explore, clusters: S.clusterMode, open: S.clusterMode ? S.clusters.filter((c, k) => !S.collapsed.has(k)).map((c) => c.label) : [] };
}
function applyView(v) {
  S.visG = S.groups.map((g) => !(v.off || []).includes(g[0]));
  S.relOn = new Uint8Array(S.kinds.map((k) => ((v.rels || []).includes(k.key) ? 0 : 1)));
  S.depth = clamp(+v.depth || 1, 1, 3); S.viaHubs = !!v.viaHubs; S.explore = null; banner();
  S.clusterMode = !!v.clusters; S.collapsed = new Set(S.clusterMode ? S.clusters.map((c, k) => k).filter((k) => !(v.open || []).includes(S.clusters[k].label)) : []);
  for (const b of document.querySelectorAll('[data-clusters]')) b.setAttribute('aria-pressed', String(S.clusterMode));
  const i = v.sel ? S.nid.indexOf(v.sel) : -1;
  select(i, { fly: false });
  if (i >= 0 && v.explore) explore(i);
  const [cx, cy] = fromFile(+v.x || 0, +v.y || 0);
  flyTo({ cx, cy, s: S.fitS * (+v.z || 1) });
}
function popViews() {
  el.popTitle.textContent = 'Saved views';
  el.popBody.append(h('p', { text: 'A view keeps the zoom, the place, the domains, relationships, depth, clusters and the selected note. Saved on this phone only.' }));
  el.popBody.append(quick([['Save this view', () => { const v = readViews(); v.unshift(currentView()); writeViews(v); popRefresh(); toast('View saved.'); }],
    ['Reset', () => { applyView({}); closePop(); }]]));
  const list = readViews();
  if (!list.length) el.popBody.append(h('p', { class: 'ku-note', text: 'No saved views yet.' }));
  list.forEach((v, j) => {
    const del = h('button', { type: 'button', class: 'ku-ibtn', 'aria-label': `Delete the view ${v.name}`, onclick: () => { const all = readViews(); all.splice(j, 1); writeViews(all); popRefresh(); } }); del.append(svg(ICON.trash));
    el.popBody.append(h('div', { class: 'ku-view' }, h('button', { type: 'button', class: 'ku-row', onclick: () => { closePop(); applyView(v); } }, svg(ICON.save), h('span', { class: 't', text: v.name }), h('small', { text: v.at || '' })), del));
  });
}

// ------------------------------------------------------------------------------------------------ clusters (expandable)
function setClusters(on) {
  S.clusterMode = on;
  S.collapsed = new Set(on ? S.clusters.map((c, k) => k).filter((k) => !(S.sel >= 0 && S.cl[S.sel] === k)) : []);
  for (const b of document.querySelectorAll('[data-clusters]')) b.setAttribute('aria-pressed', String(on));
  recompute();
  if (on) toast(`${fmt(S.clusters.length)} clusters (a seeded grouping of the links). Tap one to open it.`);
}
function openCluster(k) {
  S.collapsed.delete(k); recompute();
  const m = new Uint8Array(S.N); for (const i of S.clusters[k].members) m[i] = 1;
  fitSet(m);
}

// ------------------------------------------------------------------------------------------------ historical playback (real note dates)
function setupPlay() {
  if (S.dated < Math.max(10, S.N * 0.1) || !(S.d1 > S.d0)) { el.play.hidden = true; return; }   // no real dates: no control
  el.play.hidden = false;
  const weeks = Math.ceil((S.d1 - S.d0 + 1) / 7);
  S.bins = new Array(weeks).fill(0);
  for (let i = 0; i < S.N; i++) if (S.born[i] > -1e5) S.bins[Math.floor((S.born[i] - S.d0) / 7)]++;
  playLabel(); drawHist();
}
function drawHist() {
  if (el.play.hidden) return;
  const c = el.histC, r = el.hist.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 3);
  const W = Math.max(1, Math.round(r.width)), H = Math.max(1, Math.round(r.height));
  if (c.width !== W * dpr || c.height !== H * dpr) { c.width = W * dpr; c.height = H * dpr; }
  const g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
  const n = S.bins.length, mx = Math.max(...S.bins, 1), bw = W / n, cut = Number.isFinite(S.cut) ? S.cut : S.d1 + 1;
  g.fillStyle = 'rgba(32,39,48,1)'; g.fillRect(0, H / 2, W, 1);
  for (let j = 0; j < n; j++) {
    const v = S.bins[j]; if (!v) continue;
    const bh = Math.max(1.5, (H - 10) * Math.sqrt(v / mx)), x = j * bw;
    g.fillStyle = S.d0 + j * 7 <= cut ? 'rgba(141,215,234,.85)' : 'rgba(141,215,234,.22)';
    g.fillRect(x + bw * 0.2, H / 2 - bh / 2, Math.max(1, bw * 0.6), bh);
  }
  if (Number.isFinite(S.cut)) { const x = clamp((S.cut - S.d0) / (S.d1 - S.d0), 0, 1) * W; g.fillStyle = '#d8f8ff'; g.fillRect(x - 0.75, 3, 1.5, H - 6); }
}
function playLabel() {
  const cut = Number.isFinite(S.cut) ? Math.min(S.cut, S.d1) : S.d1;
  let n = 0; for (let i = 0; i < S.N; i++) if (S.born[i] > -1e5 && S.born[i] <= cut) n++;
  el.playDate.textContent = Number.isFinite(S.cut) ? `to ${dayTxt(cut)}` : `${dayTxt(S.d0, false)} – ${dayTxt(S.d1)}`;
  el.hist.setAttribute('aria-valuenow', String(+((cut - S.d0) / Math.max(1, S.d1 - S.d0)).toFixed(3)));
  el.hist.setAttribute('aria-valuetext', `${fmt(n)} dated notes up to ${dayTxt(cut)}`);
}
function setCut(d) {
  S.cut = d >= S.d1 ? Infinity : d;
  S.visVer = (S.visVer || 0) + 1; playLabel(); drawHist(); changed();
}
function playStep(dt) {
  const span = S.d1 - S.d0, speed = span / 14000;                                  // the whole year in about 14 s
  const next = S.cut + dt * speed;
  if (next >= S.d1 + 12) { S.playing = false; S.fadeUntil = 0; el.playBtn.setAttribute('aria-pressed', 'false'); el.playBtn.setAttribute('aria-label', 'Play the history'); setCut(Infinity); return; }
  S.cut = next; playLabel(); drawHist();
}
function togglePlay() {
  if (S.playing) { S.playing = false; el.playBtn.setAttribute('aria-pressed', 'false'); el.playBtn.setAttribute('aria-label', 'Play the history'); changed(); return; }
  if (S.mot === 'static') { toast('Motion is set to Static: drag along the bars to move through time.'); return; }
  if (!Number.isFinite(S.cut) || S.cut >= S.d1) S.cut = S.d0 - 1;
  S.playing = true; el.playBtn.setAttribute('aria-pressed', 'true'); el.playBtn.setAttribute('aria-label', 'Pause the history');
  kick();
}
function scrub(e) {
  const r = el.hist.getBoundingClientRect(), f = clamp((e.clientX - r.left) / Math.max(1, r.width), 0, 1);
  if (S.playing) togglePlay();
  setCut(f >= 0.995 ? Infinity : S.d0 + f * (S.d1 - S.d0));
}

// ------------------------------------------------------------------------------------------------ search
let hits = [], hitAt = -1;
function search(q) {
  const qq = q.trim().toLowerCase();
  if (!qq) return [];
  const out = [], esc = qq.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), word = new RegExp('(^|[^a-z0-9])' + esc);
  for (let i = 0; i < S.N; i++) {
    const t = S.title[i].toLowerCase(), id = S.id[i].toLowerCase();
    let sc = -1;
    if (t === qq || id === qq) sc = 0; else if (word.test(t)) sc = 1; else if (t.includes(qq)) sc = 2; else if (id.includes(qq) || S.nid[i].includes(qq)) sc = 3;
    if (sc >= 0) out.push([sc, i]);
  }
  out.sort((a, b) => a[0] - b[0] || S.deg[b[1]] - S.deg[a[1]]);
  return out.slice(0, 12).map((r) => r[1]);
}
function showResults() {
  const q = el.q.value;
  hits = search(q); hitAt = hits.length ? 0 : -1;
  el.results.textContent = '';
  if (!q.trim()) { el.results.hidden = true; el.q.setAttribute('aria-expanded', 'false'); return; }
  if (!hits.length) el.results.append(h('li', { class: 'none', role: 'option', 'aria-disabled': 'true', text: 'No note matches.' }));
  const qq = q.trim().toLowerCase();
  hits.forEach((i, k) => {
    const t = S.title[i], at = t.toLowerCase().indexOf(qq);
    const tt = h('span', { class: 't' });
    if (at >= 0) tt.append(t.slice(0, at), h('mark', { text: t.slice(at, at + qq.length) }), t.slice(at + qq.length)); else tt.append(t);
    el.results.append(h('li', { role: 'option', id: 'kgHit' + k, 'aria-selected': String(k === hitAt), onmousedown: (e) => e.preventDefault(), onclick: () => pick(i) },
      gDot(gkey(i)), tt, h('span', { class: 'g', text: glabel(i) })));
  });
  el.results.hidden = false; el.q.setAttribute('aria-expanded', 'true');
}
function pick(i) { el.results.hidden = true; el.q.setAttribute('aria-expanded', 'false'); el.q.blur(); select(i); }

// ------------------------------------------------------------------------------------------------ chrome text: chips, legend, totals
function chipText() {
  const on = S.visG.filter(Boolean).length, G = S.groups.length;
  $('#kgDomTxt').textContent = on === G ? 'All domains' : on === 1 ? S.groups[S.visG.indexOf(true)][1] : `${on} of ${G} domains`;
  $('#kgDomBtn').classList.toggle('on', on !== G);
  $('#kgDepthTxt').textContent = `Depth: ${S.depth}`;
  const ron = S.relOn.reduce((a, b) => a + b, 0);
  $('#kgRelTxt').textContent = ron === S.kinds.length ? 'Relationships' : `Relationships: ${ron} of ${S.kinds.length}`;
  $('#kgRelBtn').classList.toggle('on', ron !== S.kinds.length);
  const [nv, ne] = S.shown;
  el.sub.textContent = nv === S.N && ne === S.E ? `${fmt(S.N)} notes · ${fmt(S.E)} links${S.asof && isWide() ? ' · data to ' + S.asof : ''}` : `${fmt(nv)} of ${fmt(S.N)} notes · ${fmt(ne)} of ${fmt(S.E)} links`;
}
function legend() {
  el.legend.textContent = '';
  $('#kgLegendN').textContent = `(${S.groups.length})`;
  S.groups.map((g, j) => j).sort((a, b) => S.groups[b][2] - S.groups[a][2]).forEach((g) => {
    el.legend.append(h('li', {}, h('button', { type: 'button', 'aria-pressed': String(!!S.visG[g]), onclick: () => { S.visG[g] = !S.visG[g]; recompute(); } },
      gDot(S.groups[g][0]), S.groups[g][1], h('small', { text: fmt(S.groups[g][2]) }))));
  });
}
function stats() {
  el.stats.textContent = '';
  const gc = (k) => { const g = S.groups.find((x) => x[0] === k); return g ? g[2] : null; };
  const items = [[fmt(S.N), 'notes'], [fmt(S.E), 'links'], [gc('trade'), 'trades'], [gc('research'), 'research notes'], [gc('day'), 'days logged']];
  for (const [v, t] of items) if (v != null) el.stats.append(h('div', {}, h('b', { text: typeof v === 'number' ? fmt(v) : v }), h('span', { text: t })));
  el.stats.append(h('div', { class: 'sp' }));
  el.stats.append(h('div', {}, h('span', { text: S.asof ? `ZEUS Brain vault · data up to ${S.asof}` : 'ZEUS Brain vault' })));
}

// ------------------------------------------------------------------------------------------------ ORACLE: gold focus (embed contract above)
function post(msg) {
  if (window.parent === window) return;
  try { window.parent.postMessage(msg, location.origin && location.origin !== 'null' ? location.origin : '*'); } catch (e) { /* detached */ }
}
function focusGold(ids, edges, fit = true) {
  const found = [], missing = [], dropped = [];
  const ix = new Map(S.nid.map((x, i) => [x, i]));
  const gold = new Uint8Array(S.N); let any = false;
  for (const id of (Array.isArray(ids) ? ids : []).slice(0, 2000)) {
    const i = ix.get(String(id));
    if (i == null) missing.push(String(id)); else { gold[i] = 1; found.push(S.nid[i]); any = true; }
  }
  const ge = [], gl = [];
  for (const pr of (Array.isArray(edges) ? edges : []).slice(0, 2000)) {
    const a = ix.get(String(pr && pr[0])), b = ix.get(String(pr && pr[1]));
    const k = a != null && b != null ? S.ekey.get(a < b ? a * S.N + b : b * S.N + a) : undefined;
    if (k == null) { dropped.push([String(pr && pr[0]), String(pr && pr[1])]); continue; }   // not a real link: never drawn
    ge.push(k); gl.push([a, b]); gold[a] = gold[b] = 1; any = true;
  }
  S.gold = any ? gold : null; S.goldE = ge; S.goldList = gl;
  if (any) {                                                        // gold notes are always shown: open their clusters, domains
    for (let i = 0; i < S.N; i++) if (gold[i]) { S.visG[S.grp[i]] = true; if (S.cl[i] >= 0) S.collapsed.delete(S.cl[i]); }
    S.explore = null;
  }
  recompute();
  if (any && fit && S.ready) fitSet(gold);
  const res = { type: 'kg-focused', found, missing, edges: ge.length, dropped };
  post(res);
  return res;
}
function hashFocus() {
  const m = /(?:^|[#&])focus=([^&]*)/.exec(location.hash || '');
  if (!m) { if (S.hashGold) { S.hashGold = false; focusGold([], []); } return; }
  S.hashGold = true;
  focusGold(decodeURIComponent(m[1]).split(',').map((x) => x.trim()).filter(Boolean), []);
}
function onMessage(e) {
  if (e.origin !== location.origin || (window.parent !== window && e.source !== window.parent)) return;
  const d = e.data;
  if (!d || typeof d !== 'object' || d.type !== 'kg-focus') return;
  focusGold(d.ids || [], d.edges || [], d.fit !== false);
}

// ------------------------------------------------------------------------------------------------ pointer: pan, pinch, wheel, tap, double tap
const P = new Map();
let gest = null, lastTap = null, tapTimer = 0;
function nodeAt(x, y, slop) {
  const k = S.s, ox = S.W / 2 - S.cx * k, oy = S.H / 2 - S.cy * k, z = clamp(Math.pow(S.s / S.fitS, 0.42), 0.7, 3.2);
  let best = -1, bd = Infinity;
  if (S.clusterMode) S.clusters.forEach((c, kk) => {
    if (!S.collapsed.has(kk) || !S.cpres[kk]) return;
    const d = Math.hypot(c.x * k + ox - x, c.y * k + oy - y), lim = clusterSize(c) * z * 1.6 + slop;
    if (d < lim && d < bd) { bd = d; best = -2 - kk; }
  });
  for (let i = 0; i < S.N; i++) {
    if (!isOn(i)) continue;
    const dx = S.X[i] * k + ox - x, dy = S.Y[i] * k + oy - y, d = Math.hypot(dx, dy), lim = nodeSize(i) * z + slop;
    if (d < lim && d - nodeSize(i) * z * 0.5 < bd) { bd = d - nodeSize(i) * z * 0.5; best = i; }
  }
  return best;
}
function pt(e) { const r = el.gl.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
function onDown(e) {
  if (e.pointerType === 'mouse' && e.button !== 0) return;
  try { el.gl.setPointerCapture(e.pointerId); } catch (err) { /* synthetic */ }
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
      const i = nodeAt(p.x, p.y, 5), hv = i >= 0 ? i : -1;
      el.gl.classList.toggle('hovering', i !== -1);
      if (hv !== S.hover) { S.hover = hv; changed(); }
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
  if (P.size === 1 && gest && gest.kind === 'pinch') { gest = { kind: 'pan', moved: 99, vx: 0, vy: 0, lt: performance.now() }; return; }
  if (P.size) return;
  S.dragging = false; el.gl.classList.remove('grabbing');
  const g = gest; gest = null;
  if (!g) return;
  const dur = performance.now() - q.t0, moved = Math.hypot(q.x - q.x0, q.y - q.y0);
  if (g.kind === 'pan' && (moved < 8 && g.moved < 12) && dur < 500 && e.type === 'pointerup') { tap(q.x, q.y, e.pointerType); return; }
  if (g.kind === 'pan' && motionFull() && performance.now() - g.lt < 60 && Math.hypot(g.vx, g.vy) > 0.25) { S.coast = { vx: g.vx, vy: g.vy }; }
  changed();
}
function tap(x, y, type) {
  const now = performance.now();
  const dbl = lastTap && now - lastTap.t < 320 && Math.hypot(x - lastTap.x, y - lastTap.y) < 34;
  if (dbl) { clearTimeout(tapTimer); lastTap = null; zoomAt(2.2, x, y, true); return; }
  lastTap = { t: now, x, y };
  closePop();
  const i = nodeAt(x, y, type === 'mouse' ? 5 : 12);
  if (i <= -2) { openCluster(-2 - i); return; }
  if (i >= 0) {
    const hidden = !isWide() && !EMBED && (y > sheetTop() - 24 || y < 8 || (el.insp.hidden && y > S.H - Math.min(S.H * 0.5, 430) - 24));
    if (i !== S.sel || S.cmpPick) select(i, { zoom: false, fly: hidden });
    return;
  }
  clearTimeout(tapTimer);
  tapTimer = setTimeout(() => { if (S.sel >= 0 && !S.cmpPick && !EMBED) select(-1); }, 330);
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
  const was = { fit: S.fitS, s: S.s };
  S.W = W; S.H = H; S.dpr = qDpr();
  const sr = el.stage.getBoundingClientRect();
  el.kg.style.setProperty('--stage-top', `${Math.round(sr.top)}px`);
  el.kg.style.setProperty('--stage-bot', `${Math.round(innerHeight - sr.bottom)}px`);
  el.lab.width = Math.round(W * S.dpr); el.lab.height = Math.round(H * S.dpr);
  R.size();
  const turned = orient();
  if (turned) R.positions();
  const f = fullFit();
  if (!S.placed || turned) {
    const v = S.shown[0] < S.N ? fitView() : f;
    S.cx = v.cx; S.cy = v.cy; S.s = v.s; S.placed = true;
    if (S.sel >= 0) focusNode(S.sel, true);
  } else if (was.fit) S.s = was.s * f.s / was.fit;
  drawHist();
  changed();
}

// ------------------------------------------------------------------------------------------------ controls
function act(a) {
  if (a === 'fit') { flyTo(fitView()); return; }
  if (a === 'zin') { zoomAt(1.6, S.W / 2, S.H / 2, true); return; }
  if (a === 'zout') { zoomAt(1 / 1.6, S.W / 2, S.H / 2, true); }
}
function setFull(on) {
  const de = document.documentElement;
  if (on) de.dataset.dpFull = '1'; else delete de.dataset.dpFull;
  $('#kgFullBtn').setAttribute('aria-pressed', String(on));
  try {
    if (on && de.requestFullscreen && !document.fullscreenElement) de.requestFullscreen().catch(() => {});
    if (!on && document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(() => {});
  } catch (e) { /* no Fullscreen API (iPhone): the page's own full screen still works */ }
}
async function mountTabbar() {                                       // the global 6-tab bar (../_tabbar.html), Data the current tab
  if (EMBED || document.querySelector('nav.tabbar')) return;
  try {
    const r = await fetch('_tabbar.html');
    if (!r.ok) return;
    const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
    const nav = doc.querySelector('nav.tabbar');
    if (!nav) return;
    nav.querySelectorAll('a').forEach((a) => { a.removeAttribute('aria-current'); if (a.getAttribute('href') === 'data.html') a.setAttribute('aria-current', 'page'); });
    document.body.append(document.adoptNode(nav));
  } catch (e) { /* offline: the header's back link still leads home */ }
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
  for (const b of document.querySelectorAll('[data-act]')) b.addEventListener('click', () => act(b.dataset.act));
  for (const b of document.querySelectorAll('[data-pop]')) b.addEventListener('click', () => openPop(b.dataset.pop, b));
  $('#kgPopX').addEventListener('click', closePop);
  el.scrim.addEventListener('click', closePop);
  for (const b of document.querySelectorAll('[data-clusters]')) b.addEventListener('click', () => setClusters(!S.clusterMode));
  const chips = $('#kgChips'), more = () => chips.classList.toggle('more', chips.scrollLeft + chips.clientWidth < chips.scrollWidth - 2);
  chips.addEventListener('scroll', more, { passive: true }); new ResizeObserver(more).observe(chips);   // the fade only when more chips hide
  new MutationObserver(sheetCover).observe(el.insp, { attributes: true, attributeFilter: ['hidden', 'class'] }); new ResizeObserver(sheetCover).observe(el.insp);
  $('#kgFullBtn').addEventListener('click', () => setFull(!document.documentElement.dataset.dpFull));
  $('#kgExitFull').addEventListener('click', () => setFull(false));
  document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement && document.documentElement.dataset.dpFull) setFull(false); });
  $('#kgGrab').addEventListener('click', () => { const on = el.insp.classList.toggle('full'); $('#kgGrab').setAttribute('aria-expanded', String(on)); });
  $('#kgBannerX').addEventListener('click', () => { const i = S.sel; S.explore = null; banner(); recompute(); if (i >= 0) renderInspector(i); flyTo(fitView()); });
  el.playBtn.addEventListener('click', togglePlay);
  el.hist.addEventListener('pointerdown', (e) => { try { el.hist.setPointerCapture(e.pointerId); } catch (err) { /* synthetic */ } S.scrubbing = true; scrub(e); });
  el.hist.addEventListener('pointermove', (e) => { if (S.scrubbing) scrub(e); });
  el.hist.addEventListener('pointerup', () => { S.scrubbing = false; });
  el.hist.addEventListener('pointercancel', () => { S.scrubbing = false; });
  el.hist.addEventListener('keydown', (e) => {
    const step = e.shiftKey ? 30 : 7, cur = Number.isFinite(S.cut) ? S.cut : S.d1;
    if (e.key === 'ArrowLeft') { e.preventDefault(); setCut(Math.max(S.d0, cur - step)); } else if (e.key === 'ArrowRight') { e.preventDefault(); setCut(cur + step); } else if (e.key === 'End') setCut(Infinity); else if (e.key === 'Home') setCut(S.d0);
  });
  el.q.addEventListener('input', showResults);
  el.q.addEventListener('focus', showResults);
  el.q.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== el.q) { el.results.hidden = true; el.q.setAttribute('aria-expanded', 'false'); } }, 150));
  el.q.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault(); if (!hits.length) return;
      hitAt = (hitAt + (e.key === 'ArrowDown' ? 1 : hits.length - 1)) % hits.length;
      el.results.querySelectorAll('li[role=option]').forEach((li, k) => li.setAttribute('aria-selected', String(k === hitAt)));
    } else if (e.key === 'Escape') { el.q.value = ''; showResults(); el.q.blur(); }
  });
  $('#kgSearch').addEventListener('submit', (e) => { e.preventDefault(); if (hits.length) pick(hits[Math.max(0, hitAt)]); });
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && document.activeElement !== el.q && isWide()) { e.preventDefault(); el.q.focus(); }
    else if (e.key === 'Escape' && document.activeElement !== el.q) {
      if (!el.pop.hidden) closePop(); else if (document.documentElement.dataset.dpFull) setFull(false); else if (S.sel >= 0) select(-1);
    }
  });
  new ResizeObserver(() => resize()).observe(el.wrap);
  new ResizeObserver(() => drawHist()).observe(el.hist);
  motion.on((v) => { S.mot = v; if (v === 'static' && S.playing) togglePlay(); S.dim = S.dimTo; changed(); });
  RM.addEventListener && RM.addEventListener('change', () => { S.mot = motion.get(); changed(); });
  document.addEventListener('visibilitychange', () => {                // drawing stops while hidden; playback pauses
    if (document.hidden) { if (raf) { cancelAnimationFrame(raf); raf = 0; } if (S.playing) togglePlay(); S.lastFrame = 0; } else changed();
  });
  window.addEventListener('message', onMessage);
  window.addEventListener('hashchange', hashFocus);
}

function fail(msg) { el.loading.classList.remove('gone'); el.loading.classList.add('err'); el.loading.textContent = msg; }

// ------------------------------------------------------------------------------------------------ start
async function start() {
  const t0 = performance.now();
  mountTabbar();
  try { await load(); } catch (e) { fail('The graph data did not load. Check the connection and reload.'); console.warn(e); return; }
  const t1 = performance.now();
  try { R = makeGL(); } catch (e) { console.info('Knowledge Universe: WebGL unavailable, drawing in 2D:', e && e.message); R = make2D(); }
  el.q.placeholder = isWide() ? `Search ${fmt(S.N)} notes, trades, research…` : `Search ${fmt(S.N)} notes…`;
  S.shown = [S.N, S.E];
  wire();
  S.ready = true;
  recompute({ quiet: true });
  resize();
  R.flags();
  chipText(); legend(); stats(); setupPlay();
  const want = QS.get('id') || QS.get('n');
  if (want && !EMBED) {
    const i = QS.get('id') ? S.nid.indexOf(want) : S.id.indexOf(want);
    if (i >= 0) { select(i, { fly: false }); focusNode(i, true); S.fly = null; }
  }
  const qq = QS.get('q');
  if (qq && !want && !EMBED) { el.q.value = qq; showResults(); }
  if (/focus=/.test(location.hash)) hashFocus();
  if (S.fly) { const f = S.fly.to; S.cx = f.cx; S.cy = f.cy; S.s = f.s; S.fly = null; }
  const t2 = performance.now();
  R.draw(); drawLabels(); R.finish();
  el.loading.classList.add('gone');
  const t3 = performance.now();
  S.t.setup = t2 - t1; S.t.firstDraw = t3 - t2; S.t.total = t3 - t0; S.t.load = t1 - t0;
  S.firstDraw = t3 - t0; S.firstAt = t3;
  post({ type: 'kg-ready', notes: S.N, links: S.E });
  changed();
}

function bench(n = 20) {                                               // a real measure of the draw on this device: n full frames
  const t = []; R.finish();
  for (let j = 0; j < n; j++) { const a = performance.now(); R.draw(); R.finish(); t.push(performance.now() - a); }
  t.sort((a, b) => a - b);
  return { n, median: +t[Math.floor(n / 2)].toFixed(2), p90: +t[Math.floor(n * 0.9)].toFixed(2), min: +t[0].toFixed(2), q: S.q, dpr: S.dpr, W: S.W, H: S.H,
    light: !!GL.useLight, bloom: !!GL.bloom, mode: S.mode, labelsMs: (() => { const a = performance.now(); drawLabels(false); return +(performance.now() - a).toFixed(2); })() };
}

window.KGRAPH = {
  ready: () => S.ready,
  get mode() { return S.mode; },
  counts: () => ({ nodes: S.N, edges: S.E, drawnNodes: S.mode === 'webgl' ? GL.ng.instanceCount : S.N, drawnEdges: S.mode === 'webgl' ? GL.eg.attributes.position.count / 2 : S.E,
    shown: S.shown.slice(), labels: S.labelCount || 0, lit: S.hl ? S.hl.reduce((a, b) => a + (b ? 1 : 0), 0) : 0, gold: S.gold ? S.gold.reduce((a, b) => a + b, 0) : 0,
    goldEdges: S.goldList.length, bundles: S.agg.length, clusters: S.clusters.length }),
  select: (id) => { let i = S.nid.indexOf(id); if (i < 0) i = S.id.indexOf(id); if (i >= 0) select(i); return i; },
  selected: () => (S.sel >= 0 ? S.id[S.sel] : null),
  selectedNid: () => (S.sel >= 0 ? S.nid[S.sel] : null),
  labelBoxes: () => (S.labelBoxes || []).map((b) => b.slice()),
  stars: () => S.order.filter((i) => STAR[i] > 0).map((i) => S.id[i]),
  view: () => ({ cx: S.cx, cy: S.cy, s: S.s, fit: S.fitS, W: S.W, H: S.H, dpr: S.dpr, portrait: S.portrait, motion: S.mot, labels: S.labels, dim: S.dim, q: S.q }),
  screenOf: (id) => { let i = S.nid.indexOf(id); if (i < 0) i = S.id.indexOf(id); return i < 0 ? null : { x: (S.X[i] - S.cx) * S.s + S.W / 2, y: (S.Y[i] - S.cy) * S.s + S.H / 2 }; },
  clusterAt: (k) => (S.clusters[k] ? { x: (S.clusters[k].x - S.cx) * S.s + S.W / 2, y: (S.clusters[k].y - S.cy) * S.s + S.H / 2, label: S.clusters[k].label, count: S.clusters[k].count } : null),
  state: () => ({ depth: S.depth, viaHubs: S.viaHubs, focusG: S.focusG, cmp: S.cmp >= 0 ? S.id[S.cmp] : null, explore: !!S.explore, clusterMode: S.clusterMode,
    collapsed: S.collapsed.size, cut: Number.isFinite(S.cut) ? S.cut : null, playing: S.playing, d0: S.d0, d1: S.d1, dated: S.dated, playHidden: el.play.hidden,
    relOn: S.relOn.reduce((a, b) => a + b, 0), kinds: S.kinds.length, groupsOn: S.visG.filter(Boolean).length, embed: EMBED, full: !!document.documentElement.dataset.dpFull,
    bins: S.bins ? S.bins.slice() : null, lvl: S.sel >= 0 ? [0, 1, 2, 3].map((d) => S.lvl.reduce((a, b) => a + (b === d ? 1 : 0), 0)) : null }),
  focus: (ids, edges) => focusGold(ids, edges),
  setCut: (dayOrNull) => setCut(dayOrNull == null ? Infinity : dayOrNull),
  shownAt: () => { let n = 0; for (let i = 0; i < S.N; i++) if (isOn(i)) n++; return n; },
  probe: () => R.probe(),
  pixel: (x, y) => R.pixel(x, y),
  frames: () => S.frames.slice(),
  resetFrames: () => { S.frames.length = 0; },
  firstDraw: () => S.firstDraw,
  firstAt: () => S.firstAt,
  timings: () => ({ ...S.t }),
  bench,
  quality: () => ({ q: S.q, pinned: S.qPinned, dpr: S.dpr, light: !!GL.useLight, lightOK: !!GL.lightOK, bloom: !!GL.bloom, gl2: !!GL.gl2 }),
};
start();
