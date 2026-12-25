/* OLYMPUS Brain view (renaissance/brainview.html + brainview.js + brainview.css), day-brainview 2026-12-14.
 * The owner sent two "Claude / Obsidian brain" screen recordings: the same look, for free, on his REAL vault.
 *
 * Data: kgraph.json (tools/kgraph_build.py, the file graph.html reads): g = [key, label, count], n = rows
 * [id, title, group, links, x, y, summary, date], e = links as flat pairs. Nothing here is invented: every dot of colour is a note,
 * every count is counted from the file. The faint dust around the notes is decoration and is never counted.
 *
 * Layout (made here at load, seeded, ~20 ms, no cache needed): the hub notes (ZEUS Home, ...) form a gold core, each leaning toward
 * what it links; every other group owns a region of a sphere (area ~ its note count^0.6, placed so linked groups sit side by side);
 * inside a region a note starts on a random cell and is pulled toward the notes it links to, so days, trades and write-ups clump.
 *
 * Craft: additive glowing sprites sized by links + bloom (three r160 UnrealBloomPass at reduced resolution), depth dimming, a few hundred
 * faint links (hub spokes, the web between big notes, short local filaments), all links of a picked note shoot out bright; the hubs get
 * a glyph + leader line + boxed mono label, placed each frame so labels never overlap each other or the panels.
 *
 * Speed: quality tiers (?q=low|mid|high; auto drops a tier when frames run slow), pixel ratio <= 2, bloom at 1/4 the pixels, paused
 * when the tab is hidden. Reduced motion: no auto orbit, no fly animations (cuts). ?rec=1 = capture mode: no frame loop, a pure
 * window.render(t) over a 15 s story (window.T): dust -> the brain grows -> orbit -> fly into Zlarior (LIT) -> pull back.
 */
import * as THREE from '../jarvis/three.module.min.js';
import { EffectComposer } from '../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../olympus/three-addons/RenderPass.js';
import { UnrealBloomPass } from '../olympus/three-addons/UnrealBloomPass.js';

THREE.ColorManagement.enabled = false;              // colours below are display values, written as they are

const QS = new URLSearchParams(location.search);
const REC = QS.get('rec') === '1';
let RM = false;
try { RM = !REC && matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { RM = false; }
const R = 100;                                       // the sphere's radius (world units)
const FOV = 36;
const SOFT = 0.035;                                  // a note takes 3.5 % of the growth to arrive
const MONO = 'ui-monospace, "SF Mono", SFMono-Regular, Menlo, "JetBrains Mono", "DejaVu Sans Mono", Consolas, monospace';

// the groups: Olympus Night (gold hubs, violet days, mint trades) + a few clear hues; never brown / olive. Glyphs: graph.js's icons.
const GM = {
  hub:      { c: '#4baff1', w: 'Hub',      i: 'M12 4v4M12 16v4M4 12h4M16 12h4M12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5' },
  strategy: { c: '#ff5fa2', w: 'Strategy', i: 'M4 17l5-6 4 3 7-8' },
  account:  { c: '#3fe0c5', w: 'Account',  i: 'M4 8h16v10H4zM4 11h16' },
  lesson:   { c: '#ff8a4c', w: 'Lesson',   i: 'M12 4l8 4-8 4-8-4zM7 10v4c0 1.5 2.2 3 5 3s5-1.5 5-3v-4' },
  rule:     { c: '#ff5d6c', w: 'Rule',     i: 'M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z' },
  decide:   { c: '#d9a6ff', w: 'Decision', i: 'M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14M12 17.5v.5' },
  family:   { c: '#4dd0ff', w: 'Family',   i: 'M12 5a2 2 0 1 0 0 .1M6 18a2 2 0 1 0 0 .1M18 18a2 2 0 1 0 0 .1M12 7v4M12 11l-5 5M12 11l5 5' },
  research: { c: '#5b8cff', w: 'Research', i: 'M9.5 4h5M10.5 4v5.5L6 18a1.4 1.4 0 0 0 1.2 2h9.6a1.4 1.4 0 0 0 1.2-2l-4.5-8.5V4' },
  news:     { c: '#ff4fd8', w: 'News',     i: 'M5 6h11v12H6a1 1 0 0 1-1-1zM16 9h3v8a1 1 0 0 1-1 1h-2M8 9h5M8 12h5M8 15h3' },
  month:    { c: '#9ff0ff', w: 'Month',    i: 'M5 6h14v13H5zM5 10h14M9 4v4M15 4v4' },
  week:     { c: '#8f9bff', w: 'Week',     i: 'M5 6h14v13H5zM5 10h14M8 14h8' },
  day:      { c: '#a46cf5', w: 'Day',      i: 'M5 6h14v13H5zM5 10h14M11 14h2v2h-2z' },
  trade:    { c: '#77db89', w: 'Trade',    i: 'M4 17l5-5 3 3 8-8M15 7h5v5' },
  app:      { c: '#e9e4f6', w: 'App',      i: 'M5 5h6v6H5zM13 5h6v6h-6zM5 13h6v6H5zM13 13h6v6h-6z' },
};
const gm = (k) => GM[k] || GM.app;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const ease = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
const ease3 = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const wrapPi = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const hex = (h) => { const v = parseInt(h.slice(1), 16); return [(v >> 16 & 255) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]; };
const fmt = (n) => Number(n).toLocaleString('en-US');
function rng(seed) {                                  // mulberry32: the same layout and dust on every load
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function fib(n, i) { const y = 1 - 2 * (i + 0.5) / n, r = Math.sqrt(Math.max(0, 1 - y * y)), t = i * 2.399963229728653; return [r * Math.cos(t), y, r * Math.sin(t)]; }
const norm3 = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };

const $ = (id) => document.getElementById(id);
const el = {
  gl: $('bvGL'), ov: $('bvOv'), top: $('bvTop'), sub: $('bvSub'), grow: $('bvGrow'), hud: $('bvHud'), hudDate: $('bvHudDate'), hudN: $('bvHudN'),
  list: $('bvList'), groups: $('bvGroups'), foot: $('bvFoot'), card: $('bvCard'), cTag: $('bvCTag'), cDate: $('bvCDate'), cClose: $('bvCClose'),
  cTitle: $('bvCTitle'), cSum: $('bvCSum'), cMeta: $('bvCMeta'), cLinked: $('bvCLinked'), cOpen: $('bvCOpen'), loading: $('bvLoading'),
};
const octx = el.ov.getContext('2d');

// ------------------------------------------------------------------------------------------------ data
const D = { N: 0, E: 0, id: [], title: [], sum: [], date: [], gkey: [], groups: [] };
async function load() {
  const r = await fetch('kgraph.json', { cache: 'no-cache' });
  if (!r.ok) throw new Error('kgraph.json: ' + r.status);
  const d = await r.json();
  D.asof = d.asof || ''; D.groups = d.g; D.N = d.n.length; D.E = d.e.length / 2;
  D.grp = new Uint8Array(D.N); D.deg = new Uint16Array(D.N);
  for (let i = 0; i < D.N; i++) {
    const row = d.n[i];
    D.id.push(row[0]); D.title.push(row[1] || ''); D.grp[i] = row[2]; D.deg[i] = row[3]; D.sum.push(row[6] || ''); D.date.push(row[7] || '');
    D.gkey.push(d.g[row[2]] ? d.g[row[2]][0] : 'app');
  }
  D.ea = new Uint32Array(D.E); D.eb = new Uint32Array(D.E); D.adj = Array.from({ length: D.N }, () => []);
  for (let k = 0; k < D.E; k++) { const a = d.e[2 * k], b = d.e[2 * k + 1]; D.ea[k] = a; D.eb[k] = b; D.adj[a].push(b); D.adj[b].push(a); }
  D.gcount = D.groups.map((_, g) => 0); for (let i = 0; i < D.N; i++) D.gcount[D.grp[i]]++;   // counted, not copied
}

// the name on a callout: the note's name without its group word (the group word goes in the box below it)
function md(s) { const m = /(\d{4})-(\d{2})-(\d{2})/.exec(s); return m ? `${MON[+m[2] - 1]} ${+m[3]}` : s; }
function shortName(i) {
  const id = D.id[i], ti = D.title[i], g = D.gkey[i];
  let s;
  if (g === 'trade' && ti) s = ti.replace(/\s*·\s*(\d{4}-\d{2}-\d{2}).*$/, (_m, dd) => ' · ' + md(dd));
  else if (g === 'research' && ti) s = ti;
  else if (g === 'decide') s = id.replace(/^Decide\s+/, '');
  else if (g === 'rule') s = id.replace(/^Rule\s+/, '');
  else if (g === 'month') s = id.replace(/^Month (\d{4})-(\d{2})$/, (_m, y, mo) => `${MON[+mo - 1]} ${y}`);
  else if (g === 'week') s = id.replace(/^Week \d{4}-W(\d{2})$/, 'Week $1');
  else if (g === 'day') s = id.replace(/^Day (\d{4}-\d{2}-\d{2})$/, (_m, dd) => md(dd));
  else s = id.replace(/^(Account|Lesson|Family|News|Apps?)\s+/, '');
  if (s.length > 15) s = s.replace(/\s*\([^)]*\)\s*$/, '');
  if (s.length > 22) s = s.slice(0, 21).trimEnd() + '…';
  return s;
}
const fullName = (i) => D.title[i] || D.id[i];
function fmtDate(s) { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s || ''); return m ? `${MON[+m[2] - 1]} ${+m[3]}, ${m[1]}` : ''; }
const cleanSum = (s) => String(s || '').replace(/\[\[/g, '').replace(/\]\]/g, '').replace(/\s+/g, ' ').trim();

// ------------------------------------------------------------------------------------------------ layout
let HUBS = [];          // the callout notes: the top note of each group (not a generic "other") + every note with >= 300 links
let CORE = -1;          // the hub group: the gold core
function pickHubs() {
  const out = new Set();
  for (let g = 0; g < D.groups.length; g++) {
    const m = []; for (let i = 0; i < D.N; i++) if (D.grp[i] === g) m.push(i);
    m.sort((a, b) => D.deg[b] - D.deg[a] || a - b);
    const top = m.find((i) => !/^(other|misc)$/i.test(shortName(i))) ?? m[0];
    if (top !== undefined) out.add(top);
  }
  for (let i = 0; i < D.N; i++) if (D.deg[i] >= 300) out.add(i);
  HUBS = [...out].sort((a, b) => D.deg[b] - D.deg[a] || a - b);
  D.isHub = new Uint8Array(D.N); for (const h of HUBS) D.isHub[h] = 1;
}

// the layout is ~0.25 s of sums: done in slices of 8 ms with a breath between, so the page never freezes (same numbers, same order)
let sliceT = 0;
const breathe = () => new Promise((ok) => { const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); sliceT = performance.now(); ok(); }; c.port2.postMessage(0); });
const long = () => performance.now() - sliceT > 8;
async function makeLayout() {
  sliceT = performance.now();
  const N = D.N, K = D.groups.length, rnd = rng(20261214);
  CORE = D.groups.findIndex((g) => g[0] === 'hub');
  const P = new Float32Array(3 * N), dir = new Array(N), rad = new Float32Array(N);
  // 1. group anchors on the sphere: big groups push each other apart, linked groups pull together
  const W = Array.from({ length: K }, () => new Float32Array(K));
  for (let k = 0; k < D.E; k++) { const a = D.grp[D.ea[k]], b = D.grp[D.eb[k]]; if (a !== b) { W[a][b]++; W[b][a]++; } }
  const shellG = []; for (let g = 0; g < K; g++) if (g !== CORE && D.gcount[g] > 0) shellG.push(g);
  const wgt = new Float32Array(K); for (const g of shellG) wgt[g] = Math.pow(D.gcount[g], 0.75);
  const wsum = shellG.reduce((s, g) => s + wgt[g], 0);
  let wmax = 0; for (const a of shellG) for (const b of shellG) if (a !== b) wmax = Math.max(wmax, W[a][b] / Math.sqrt(D.gcount[a] * D.gcount[b]));
  const order = shellG.slice().sort((a, b) => D.gcount[b] - D.gcount[a]);
  const A = new Array(K);
  order.forEach((g, i) => { A[g] = fib(order.length, (i * 5) % order.length); });
  for (let it = 0; it < 700; it++) {
    if (long()) await breathe();
    const step = 0.03 * (1 - it / 700) + 0.002, F = {};
    for (const a of shellG) {
      const f = [0, 0, 0];
      for (const b of shellG) {
        if (a === b) continue;
        const dx = A[a][0] - A[b][0], dy = A[a][1] - A[b][1], dz = A[a][2] - A[b][2], d = Math.hypot(dx, dy, dz) + 1e-4;
        const sa = wgt[a] / wsum, sb = wgt[b] / wsum;
        const rep = 0.6 * (sa + sb + 0.02) / (d * d);
        const att = 0.35 * (W[a][b] / Math.sqrt(D.gcount[a] * D.gcount[b])) / (wmax || 1);
        const s = (rep - att * d) / d;
        f[0] += dx * s; f[1] += dy * s; f[2] += dz * s;
      }
      F[a] = f;
    }
    for (const a of shellG) A[a] = norm3([A[a][0] + F[a][0] * step, A[a][1] + F[a][1] * step, A[a][2] + F[a][2] * step]);
  }
  // 2. regions: 3,000 even cells over the sphere, each to the group whose anchor wins (biased until each region has its share)
  const M = 3000, cells = [], cap = new Float32Array(K), bias = new Float32Array(K), owner = new Int16Array(M);
  for (let i = 0; i < M; i++) cells.push(fib(M, i));
  for (const g of shellG) cap[g] = M * wgt[g] / wsum;
  for (let it = 0; it < 120; it++) {
    if (long()) await breathe();
    const cnt = new Float32Array(K);
    for (let i = 0; i < M; i++) {
      let best = -1, bs = -1e9; const c = cells[i];
      for (const g of shellG) { const s = c[0] * A[g][0] + c[1] * A[g][1] + c[2] * A[g][2] + bias[g]; if (s > bs) { bs = s; best = g; } }
      owner[i] = best; cnt[best]++;
    }
    for (const g of shellG) bias[g] += 0.04 * (cap[g] - cnt[g]) / Math.max(cap[g], 10);
  }
  const gcells = Array.from({ length: K }, () => []);
  for (let i = 0; i < M; i++) gcells[owner[i]].push(i);
  D.anchor = A; D.cells = cells; D.owner = owner;
  // 3. notes onto their region: the group's top note on its most central cell, the rest on random cells, a thick shell
  for (const g of shellG) {
    const cs = gcells[g].slice().sort((p, q) => {
      const a = cells[p], b = cells[q];
      return (b[0] * A[g][0] + b[1] * A[g][1] + b[2] * A[g][2]) - (a[0] * A[g][0] + a[1] * A[g][1] + a[2] * A[g][2]);
    });
    const m = []; for (let i = 0; i < N; i++) if (D.grp[i] === g) m.push(i);
    m.sort((a, b) => D.deg[b] - D.deg[a] || a - b);
    m.forEach((i, k) => {
      let c;
      if (k === 0) c = A[g];
      else if (D.isHub[i]) c = cells[cs[Math.min(cs.length - 1, Math.floor(cs.length * 0.33))]];   // a second hub a third of the way out
      else c = cells[cs[Math.floor(rnd() * cs.length)]];
      const j = D.isHub[i] ? 0 : 0.035;
      dir[i] = norm3([c[0] + (rnd() - 0.5) * j, c[1] + (rnd() - 0.5) * j, c[2] + (rnd() - 0.5) * j]);
      rad[i] = D.isHub[i] ? 0.93 * R : R * (0.6 + 0.4 * Math.pow(rnd(), 0.55));
    });
  }
  // 4. pull each note toward the notes it links (direction only: the shell keeps its depth); big hubs do not pull, or all would meet
  const home = dir.slice();
  for (let it = 0; it < 10; it++) {
    if (long()) await breathe();
    const nd = new Array(N);
    for (let i = 0; i < N; i++) {
      if (D.grp[i] === CORE || D.isHub[i] || !dir[i]) { nd[i] = dir[i]; continue; }
      let sx = 0, sy = 0, sz = 0, sw = 0;
      for (const j of D.adj[i]) {
        if (D.grp[j] === CORE || D.deg[j] > 150 || !dir[j]) continue;
        const w = 1 / (2 + D.deg[j]);
        sx += dir[j][0] * w; sy += dir[j][1] * w; sz += dir[j][2] * w; sw += w;
      }
      if (!sw) { nd[i] = dir[i]; continue; }
      const lam = 0.32, h = home[i];
      const t = norm3([sx / sw, sy / sw, sz / sw]);
      const m = norm3([h[0] * (1 - lam) + t[0] * lam, h[1] * (1 - lam) + t[1] * lam, h[2] * (1 - lam) + t[2] * lam]);
      nd[i] = norm3([dir[i][0] * 0.5 + m[0] * 0.5, dir[i][1] * 0.5 + m[1] * 0.5, dir[i][2] * 0.5 + m[2] * 0.5]);
    }
    for (let i = 0; i < N; i++) dir[i] = nd[i];
  }
  for (let i = 0; i < N; i++) if (dir[i]) { P[3 * i] = dir[i][0] * rad[i]; P[3 * i + 1] = dir[i][1] * rad[i]; P[3 * i + 2] = dir[i][2] * rad[i]; }
  // 5. the core: each hub note leans toward what it links (ZEUS Home, linked to everything, sits in the middle)
  const core = []; for (let i = 0; i < N; i++) if (D.grp[i] === CORE) core.push(i);
  core.sort((a, b) => D.deg[b] - D.deg[a] || a - b);
  for (const i of core) {
    let sx = 0, sy = 0, sz = 0, n = 0;
    for (const j of D.adj[i]) { if (D.grp[j] === CORE) continue; const l = Math.hypot(P[3 * j], P[3 * j + 1], P[3 * j + 2]) || 1; sx += P[3 * j] / l; sy += P[3 * j + 1] / l; sz += P[3 * j + 2] / l; n++; }
    const v = n ? [sx / n, sy / n, sz / n] : [rnd() - 0.5, rnd() - 0.5, rnd() - 0.5];
    const mag = Math.hypot(v[0], v[1], v[2]);
    const u = norm3(v), r = R * clamp(0.12 + 0.75 * mag, 0.12, 0.62);
    P[3 * i] = u[0] * r; P[3 * i + 1] = u[1] * r; P[3 * i + 2] = u[2] * r;
  }
  // core hubs must not sit on top of each other
  for (let it = 0; it < 40; it++) for (let a = 0; a < core.length; a++) for (let b = a + 1; b < core.length; b++) {
    const i = core[a], j = core[b], dx = P[3 * i] - P[3 * j], dy = P[3 * i + 1] - P[3 * j + 1], dz = P[3 * i + 2] - P[3 * j + 2];
    const d = Math.hypot(dx, dy, dz) + 1e-3, want = 0.2 * R;
    if (d < want) { const s = (want - d) / d * 0.5; P[3 * i] += dx * s; P[3 * i + 1] += dy * s; P[3 * i + 2] += dz * s; P[3 * j] -= dx * s; P[3 * j + 1] -= dy * s; P[3 * j + 2] -= dz * s; }
  }
  if (core.length) { const z = core[0]; P[3 * z] *= 0.3; P[3 * z + 1] *= 0.3; P[3 * z + 2] *= 0.3; }
  // 6. no two dots on the same spot (a grid, a few passes)
  const md2 = 2.2, cell = md2;
  for (let pass = 0; pass < 4; pass++) {
    if (long()) await breathe();
    const grid = new Map(), key = (x, y, z) => `${Math.floor(x / cell)},${Math.floor(y / cell)},${Math.floor(z / cell)}`;
    for (let i = 0; i < N; i++) { const k = key(P[3 * i], P[3 * i + 1], P[3 * i + 2]); let l = grid.get(k); if (!l) grid.set(k, (l = [])); l.push(i); }
    for (let i = 0; i < N; i++) {
      const cx = Math.floor(P[3 * i] / cell), cy = Math.floor(P[3 * i + 1] / cell), cz = Math.floor(P[3 * i + 2] / cell);
      for (let x = cx - 1; x <= cx + 1; x++) for (let y = cy - 1; y <= cy + 1; y++) for (let z = cz - 1; z <= cz + 1; z++) {
        const l = grid.get(`${x},${y},${z}`); if (!l) continue;
        for (const j of l) {
          if (j <= i) continue;
          const dx = P[3 * i] - P[3 * j], dy = P[3 * i + 1] - P[3 * j + 1], dz = P[3 * i + 2] - P[3 * j + 2], d = Math.hypot(dx, dy, dz);
          if (d >= md2) continue;
          const s = d > 1e-4 ? (md2 - d) / d * 0.5 : 0; const ox = d > 1e-4 ? dx * s : (rnd() - 0.5), oy = d > 1e-4 ? dy * s : (rnd() - 0.5), oz = d > 1e-4 ? dz * s : (rnd() - 0.5);
          const wi = D.isHub[i] ? 0 : 1, wj = D.isHub[j] ? 0 : 1;
          P[3 * i] += ox * wi; P[3 * i + 1] += oy * wi; P[3 * i + 2] += oz * wi; P[3 * j] -= ox * wj; P[3 * j + 1] -= oy * wj; P[3 * j + 2] -= oz * wj;
        }
      }
    }
  }
  D.P = P;
}

// growth order: the undated core notes first (hubs, strategies, lessons, rules ...), then every dated note by its date
function birthOrder() {
  const idx = Array.from({ length: D.N }, (_, i) => i);
  idx.sort((a, b) => {
    const da = D.date[a], db = D.date[b];
    if (!da !== !db) return da ? 1 : -1;
    if (!da) return D.deg[b] - D.deg[a] || a - b;
    return da < db ? -1 : da > db ? 1 : (D.grp[a] - D.grp[b]) || (a - b);
  });
  D.rank = new Uint16Array(D.N); D.byRank = idx;
  idx.forEach((i, r) => { D.rank[i] = r; });
  D.birth = new Float32Array(D.N); for (let i = 0; i < D.N; i++) D.birth[i] = D.rank[i] / D.N;
}
const bornCount = (grow) => clamp(Math.floor(grow * D.N) + 1, 0, D.N) * (grow > 0 ? 1 : 0);

// ------------------------------------------------------------------------------------------------ quality tiers
const TIERS = {
  high: { name: 'high', dpr: 2, bloom: 0.5, dust: 4200 },
  mid: { name: 'mid', dpr: 1.5, bloom: 0.5, dust: 2800 },
  low: { name: 'low', dpr: 1.25, bloom: 0, dust: 1500 },
};
const forced = TIERS[QS.get('q')] ? QS.get('q') : '';
let TIER = TIERS[forced || 'high'];
try { const m = navigator.deviceMemory; if (!forced && typeof m === 'number' && m <= 2) TIER = TIERS.low; } catch (e) { /* no hint */ }

// ------------------------------------------------------------------------------------------------ shaders
const NOTE_VS = `
attribute vec3 aColor; attribute float aSize; attribute float aBirth; attribute float aPhase; attribute float aHi;
uniform float uTime, uGrow, uSoft, uScale, uCamDist, uR, uSel, uPx;
varying vec3 vColor; varying float vB;
void main() {
  float a = clamp((uGrow - aBirth) / uSoft, 0.0, 1.0);
  float e = 1.0 - (1.0 - a) * (1.0 - a) * (1.0 - a);
  vec3 p = position * (1.0 + 0.85 * (1.0 - e));
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  float dist = max(-mv.z, 1.0);
  float dd = clamp((dist - (uCamDist - uR)) / (2.0 * uR), 0.0, 1.0);
  float flash = (a > 0.0 && a < 1.0) ? (1.0 - a) : 0.0;
  float hi = aHi;
  float dim = mix(1.0, hi > 0.5 ? 1.0 : 0.2, uSel);
  float tw = 0.84 + 0.16 * sin(uTime * (0.55 + aPhase) + aPhase * 40.0);
  float b = e * dim * tw * mix(1.0, 0.42, dd) * (1.0 + 2.2 * flash);
  float sz = aSize * (1.0 + uSel * (hi > 1.5 ? 0.35 : (hi > 0.5 ? 0.3 : 0.0))) * (1.0 + 0.7 * flash);
  b *= smoothstep(14.0, 60.0, dist);
  float px = min(sz * uScale / dist, 56.0 * uPx);
  float m = 3.0 * uPx;
  if (px < m) { b *= (px / m) * (px / m); px = m; }
  gl_PointSize = min(px, 256.0);
  vColor = aColor; vB = b;
  gl_Position = a <= 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * mv;
}`;
const NOTE_FS = `
varying vec3 vColor; varying float vB;
void main() {
  vec2 c = gl_PointCoord * 2.0 - 1.0; float d2 = dot(c, c);
  if (d2 > 1.0) discard;
  float core = exp(-d2 * 26.0);
  float halo = exp(-d2 * 6.0) * 0.26 * (1.0 - d2);
  vec3 col = mix(vColor, vec3(1.0), core * 0.6);
  gl_FragColor = vec4(col * (core * 1.3 + halo) * vB, 1.0);
}`;
const DUST_VS = `
attribute vec3 aColor; attribute float aSize; attribute float aPhase; attribute float aB;
uniform float uTime, uScale, uCamDist, uR, uPx, uDust, uSel;
varying vec3 vColor; varying float vB; varying float vNeb;
void main() {
  vec3 p = position;
  float t = uTime * 0.16 + aPhase * 6.2831;
  p += vec3(sin(t * 1.3 + aPhase * 11.0), cos(t * 0.9 + aPhase * 7.0), sin(t * 1.1 + aPhase * 3.0)) * (1.5 + 3.5 * aPhase);
  float an = uTime * (0.012 + 0.02 * aPhase);
  float cs = cos(an), sn = sin(an);
  p.xz = mat2(cs, -sn, sn, cs) * p.xz;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  float dist = max(-mv.z, 1.0);
  float dd = clamp((dist - (uCamDist - uR)) / (2.0 * uR), 0.0, 1.0);
  float neb = aSize > 20.0 ? 1.0 : 0.0;
  float b = aB * mix(uDust, min(uDust, 1.0) * smoothstep(0.55, 0.95, uCamDist / (uCamDist + 260.0)), neb) * mix(1.0, 0.4, dd) * mix(1.0, 0.45, uSel) * (0.75 + 0.25 * sin(uTime * (0.8 + aPhase) + aPhase * 90.0));
  float px = aSize * uScale / dist;
  float m = 2.2 * uPx;
  if (px < m) { b *= px / m; px = m; }
  vNeb = neb;
  gl_PointSize = min(px, vNeb > 0.5 ? 300.0 * uPx : 48.0 * uPx);
  vColor = aColor; vB = b;
  gl_Position = projectionMatrix * mv;
}`;
const DUST_FS = `
varying vec3 vColor; varying float vB; varying float vNeb;
void main() {
  vec2 c = gl_PointCoord * 2.0 - 1.0; float d2 = dot(c, c);
  if (d2 > 1.0) discard;
  float f = vNeb > 0.5 ? exp(-d2 * 2.6) * (1.0 - d2) : exp(-d2 * 5.0) * (1.0 - d2);
  gl_FragColor = vec4(vColor * f * vB, 1.0);
}`;
const LINE_VS = `
attribute vec3 aColor; attribute float aA; attribute float aBirth;
uniform float uGrow, uSoft, uCamDist, uR, uSel, uOp;
varying vec3 vC; varying float vA;
void main() {
  float a = clamp((uGrow - aBirth - uSoft) / uSoft, 0.0, 1.0);
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  float dd = clamp((-mv.z - (uCamDist - uR)) / (2.0 * uR), 0.0, 1.0);
  vA = aA * a * mix(1.0, 0.3, dd) * mix(1.0, 0.12, uSel) * uOp;
  vC = aColor;
  gl_Position = projectionMatrix * mv;
}`;
const LINE_FS = `
varying vec3 vC; varying float vA;
void main() { gl_FragColor = vec4(vC * vA, 1.0); }`;
const SEL_VS = `
attribute vec3 aColor; attribute float aT;
uniform float uCamDist, uR;
varying vec3 vC; varying float vT; varying float vD;
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vD = mix(1.0, 0.35, clamp((-mv.z - (uCamDist - uR)) / (2.0 * uR), 0.0, 1.0));
  vC = aColor; vT = aT;
  gl_Position = projectionMatrix * mv;
}`;
const SEL_FS = `
uniform float uProg, uOp;
varying vec3 vC; varying float vT; varying float vD;
void main() {
  if (vT > uProg) discard;
  float head = smoothstep(0.12, 0.0, uProg - vT) * step(uProg, 0.999);
  float a = uOp * vD * ((1.0 - 0.75 * vT) * 0.2 + head * 0.7);
  gl_FragColor = vec4(mix(vC, vec3(1.0), head * 0.5) * a, 1.0);
}`;
const ADD = { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation,
  depthTest: false, depthWrite: false, transparent: true };

// ------------------------------------------------------------------------------------------------ scene
let renderer, scene, camera, composer = null, bloom = null;
let notes, dust, web, sel = null;
const U = {                                          // shared uniforms (one object per name, used by every material)
  uTime: { value: 0 }, uGrow: { value: 1 + SOFT }, uSoft: { value: SOFT }, uScale: { value: 1 }, uCamDist: { value: 600 }, uR: { value: R },
  uSel: { value: 0 }, uPx: { value: 1 }, uDust: { value: 1 }, uOp: { value: 1 }, uProg: { value: 0 },
};
let VW = 390, VH = 844, OVD = 2, D0 = 700, FRAME = null;

function initGL() {
  renderer = new THREE.WebGLRenderer({ canvas: el.gl, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: REC });
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.setClearColor(0x000000, 1);
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(FOV, VW / VH, 1, 5000);

  // the notes
  const N = D.N, col = new Float32Array(3 * N), size = new Float32Array(N), ph = new Float32Array(N), hi = new Float32Array(N);
  const rnd = rng(7);
  for (let i = 0; i < N; i++) {
    const c = hex(gm(D.gkey[i]).c), dg = D.deg[i];
    const w = D.isHub[i] ? 0.05 : dg >= 20 ? 0.18 : 0.42;           // leaves lean white like the reference, hubs keep their colour
    const lum = D.isHub[i] ? 1.4 : dg >= 20 ? 1.05 : 0.92;
    for (let k = 0; k < 3; k++) col[3 * i + k] = (c[k] * (1 - w) + w) * lum;
    size[i] = D.isHub[i] ? 11 + 1.7 * Math.log2(dg + 1) : 3.3 + 1.2 * Math.log2(dg + 1);
    ph[i] = rnd();
  }
  const ng = new THREE.BufferGeometry();
  ng.setAttribute('position', new THREE.BufferAttribute(D.P, 3));
  ng.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  ng.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  ng.setAttribute('aBirth', new THREE.BufferAttribute(D.birth, 1));
  ng.setAttribute('aPhase', new THREE.BufferAttribute(ph, 1));
  ng.setAttribute('aHi', new THREE.BufferAttribute(hi, 1).setUsage(THREE.DynamicDrawUsage));
  notes = new THREE.Points(ng, new THREE.ShaderMaterial({ uniforms: U, vertexShader: NOTE_VS, fragmentShader: NOTE_FS, ...ADD }));
  notes.frustumCulled = false; notes.renderOrder = 3;

  dust = makeDust(); dust.renderOrder = 1;
  web = makeWeb(); web.renderOrder = 2;
  scene.add(dust, web, notes);
  applyTier(TIER);
}

function makeDust() {
  const NEB = 90, n = TIERS.high.dust, rnd = rng(99), pos = new Float32Array(3 * n), col = new Float32Array(3 * n), size = new Float32Array(n), ph = new Float32Array(n), b = new Float32Array(n);
  const cells = D.cells, owner = D.owner;
  for (let i = 0; i < n; i++) {
    const u = i < NEB ? 0 : 0.04 + 0.96 * rnd();
    let p, c, s, br;
    if (u < 0.04) {                                  // nebula: big soft blobs tinted by their region (the coloured haze)
      const ci = Math.floor(rnd() * cells.length), d = cells[ci], r = R * (0.78 + 0.2 * rnd());
      p = [d[0] * r, d[1] * r, d[2] * r];
      const gc = hex(gm(D.groups[owner[ci]] ? D.groups[owner[ci]][0] : 'app').c);
      c = gc; s = 40 + 40 * rnd(); br = 0.022 + 0.02 * rnd();
    } else if (u < 0.62) {                           // the shell: tiny dust tinted by the region it floats in
      const ci = Math.floor(rnd() * cells.length), d = cells[ci], r = R * (0.66 + 0.4 * Math.pow(rnd(), 0.6));
      const j = 0.05; const v = norm3([d[0] + (rnd() - 0.5) * j, d[1] + (rnd() - 0.5) * j, d[2] + (rnd() - 0.5) * j]);
      p = [v[0] * r, v[1] * r, v[2] * r];
      const gc = hex(gm(D.groups[owner[ci]] ? D.groups[owner[ci]][0] : 'app').c), w = 0.45;
      c = [gc[0] * (1 - w) + w, gc[1] * (1 - w) + w, gc[2] * (1 - w) + w]; s = 0.8 + 0.9 * rnd(); br = 0.22 + 0.38 * rnd() * rnd();
    } else if (u < 0.74) {                           // the inside: a faint gold-violet haze around the core
      const v = norm3([rnd() - 0.5, rnd() - 0.5, rnd() - 0.5]), r = R * 0.6 * Math.pow(rnd(), 0.6);
      p = [v[0] * r, v[1] * r, v[2] * r]; c = rnd() < 0.5 ? [0.95, 0.78, 0.4] : [0.66, 0.45, 0.95]; s = 0.8 + 1.2 * rnd(); br = 0.12 + 0.2 * rnd();
    } else {                                         // far stars: depth when the camera moves
      const v = norm3([rnd() - 0.5, rnd() - 0.5, rnd() - 0.5]), r = R * (2.2 + 6 * rnd());
      p = [v[0] * r, v[1] * r, v[2] * r]; const k = rnd(); c = k < 0.15 ? [0.95, 0.8, 0.45] : k < 0.35 ? [0.72, 0.6, 1] : [0.8, 0.85, 1];
      s = 2 + 4 * rnd(); br = 0.18 + 0.45 * Math.pow(rnd(), 3);
    }
    pos.set(p, 3 * i); col.set(c, 3 * i); size[i] = s; ph[i] = rnd(); b[i] = br;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aSize', new THREE.BufferAttribute(size, 1)); g.setAttribute('aPhase', new THREE.BufferAttribute(ph, 1)); g.setAttribute('aB', new THREE.BufferAttribute(b, 1));
  const p = new THREE.Points(g, new THREE.ShaderMaterial({ uniforms: U, vertexShader: DUST_VS, fragmentShader: DUST_FS, ...ADD }));
  p.frustumCulled = false; return p;
}

// a small, chosen fraction of the 7,062 links: each hub's nearest spokes, the web between big notes, short local filaments
function makeWeb() {
  const P = D.P, seen = new Set(), segs = [];
  const d = (a, b) => Math.hypot(P[3 * a] - P[3 * b], P[3 * a + 1] - P[3 * b + 1], P[3 * a + 2] - P[3 * b + 2]);
  const add = (a, b, aa, ab) => { const k = a < b ? a * 65536 + b : b * 65536 + a; if (seen.has(k)) return; seen.add(k); segs.push([a, b, aa, ab]); };
  for (const h of HUBS) {
    const nb = D.adj[h].map((j) => [j, d(h, j)]).sort((p, q) => p[1] - q[1]).slice(0, D.grp[h] === CORE ? 26 : 20);
    for (const [j] of nb) add(h, j, 0.13, 0.012);
  }
  for (let k = 0; k < D.E; k++) {
    const a = D.ea[k], b = D.eb[k];
    if (D.deg[a] >= 24 && D.deg[b] >= 24 && d(a, b) < 1.25 * R) add(a, b, 0.075, 0.075);
  }
  for (let i = 0; i < D.N; i++) {
    let best = -1, bd = 1e9;
    for (const j of D.adj[i]) { if (D.deg[j] > 120) continue; const dd = d(i, j); if (dd < bd) { bd = dd; best = j; } }
    if (best >= 0 && bd < 0.3 * R) add(i, best, 0.11, 0.11);
  }
  const n = segs.length, pos = new Float32Array(6 * n), col = new Float32Array(6 * n), al = new Float32Array(2 * n), br = new Float32Array(2 * n);
  segs.forEach(([a, b, aa, ab], k) => {
    const ca = hex(gm(D.gkey[a]).c), cb = hex(gm(D.gkey[b]).c), w = 0.3;
    for (let q = 0; q < 3; q++) { pos[6 * k + q] = P[3 * a + q]; pos[6 * k + 3 + q] = P[3 * b + q]; col[6 * k + q] = ca[q] * (1 - w) + w; col[6 * k + 3 + q] = cb[q] * (1 - w) + w; }
    al[2 * k] = aa; al[2 * k + 1] = ab;
    const bb = Math.max(D.birth[a], D.birth[b]); br[2 * k] = bb; br[2 * k + 1] = bb;
  });
  D.webCount = n;
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aA', new THREE.BufferAttribute(al, 1)); g.setAttribute('aBirth', new THREE.BufferAttribute(br, 1));
  const l = new THREE.LineSegments(g, new THREE.ShaderMaterial({ uniforms: U, vertexShader: LINE_VS, fragmentShader: LINE_FS, ...ADD }));
  l.frustumCulled = false; return l;
}

// every link of the picked note, drawn bright and shooting out from it (uProg 0 -> 1)
function makeSel(i) {
  if (sel) { scene.remove(sel); sel.geometry.dispose(); sel.material.dispose(); sel = null; }
  if (i < 0) return;
  const P = D.P, nb = D.adj[i], n = nb.length, pos = new Float32Array(6 * n), col = new Float32Array(6 * n), t = new Float32Array(2 * n);
  const ci = hex(gm(D.gkey[i]).c);
  nb.forEach((j, k) => {
    const cj = hex(gm(D.gkey[j]).c);
    for (let q = 0; q < 3; q++) { pos[6 * k + q] = P[3 * i + q]; pos[6 * k + 3 + q] = P[3 * j + q]; col[6 * k + q] = ci[q]; col[6 * k + 3 + q] = cj[q] * 0.7 + 0.3; }
    t[2 * k] = 0; t[2 * k + 1] = 1;
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aColor', new THREE.BufferAttribute(col, 3)); g.setAttribute('aT', new THREE.BufferAttribute(t, 1));
  sel = new THREE.LineSegments(g, new THREE.ShaderMaterial({ uniforms: U, vertexShader: SEL_VS, fragmentShader: SEL_FS, ...ADD }));
  sel.frustumCulled = false; sel.renderOrder = 2; scene.add(sel);
}
let HI_KEY = '';
function setHighlight(i, group) {
  const key = `${i}|${group}`; if (key === HI_KEY) return; HI_KEY = key;
  const a = notes.geometry.getAttribute('aHi'), h = a.array;
  h.fill(0);
  if (group >= 0) for (let k = 0; k < D.N; k++) if (D.grp[k] === group) h[k] = 1;
  if (i >= 0) { for (const j of D.adj[i]) h[j] = 1; h[i] = 2; }
  a.needsUpdate = true;
  makeSel(i);
}

function applyTier(t) {
  TIER = t;
  if (t.bloom && !composer) {
    composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 1.35, 0.72, 0.06);
    const ss = bloom.setSize.bind(bloom);
    bloom.setSize = (w, h) => ss(Math.max(4, Math.round(w * TIER.bloom)), Math.max(4, Math.round(h * TIER.bloom)));
    composer.addPass(bloom);
  }
  if (dust) dust.geometry.setDrawRange(0, t.dust);
  resize();
}

// ------------------------------------------------------------------------------------------------ size and framing
function resize() {
  VW = Math.max(1, innerWidth); VH = Math.max(1, innerHeight);
  const dpr = Math.min(window.devicePixelRatio || 1, TIER.dpr);
  if (renderer) {
    renderer.setPixelRatio(dpr); renderer.setSize(VW, VH, false);
    if (composer) { composer.setPixelRatio(dpr); composer.setSize(VW, VH); }
    camera.aspect = VW / VH;
  }
  const od = Math.min(window.devicePixelRatio || 1, 2); if (od !== OVD) GLYPHS.clear(); OVD = od;
  el.ov.width = Math.round(VW * OVD); el.ov.height = Math.round(VH * OVD);
  U.uScale.value = VH * dpr / (2 * Math.tan(FOV * Math.PI / 360)); U.uPx.value = dpr;
  frames();
}
function frames() {
  const wide = VW >= 900 && VW >= VH;
  const tb = el.top.getBoundingClientRect().bottom;
  const lr = el.list.getBoundingClientRect();
  const f = { x0: 0, y0: tb, x1: VW, y1: VH };
  if (wide) f.x0 = lr.right; else f.y1 = lr.top + 24;
  const rpx = Math.min((f.x1 - f.x0) * 0.49, (f.y1 - f.y0) * 0.44);
  const foc = 0.5 * VH / Math.tan(FOV * Math.PI / 360);
  D0 = Math.sqrt(Math.pow(R * foc / rpx, 2) + R * R);
  const cardTop = wide ? VH : VH - Math.min(VH * 0.46, 300) - 10;
  FRAME = {
    wide, top: tb, ov: { cx: (f.x0 + f.x1) / 2, cy: (f.y0 + f.y1) / 2 + (wide ? 0 : 16) },
    fo: wide ? { cx: (f.x0 + VW - 360) / 2, cy: VH / 2 } : { cx: VW / 2, cy: (tb + cardTop) / 2 + 6 },
    rpx,
  };
}

// ------------------------------------------------------------------------------------------------ the camera rig
// target T, yaw / pitch / distance around it, and where on screen T sits (cx, cy): one rig for the orbit, the flights and the story
const rig = { tx: 0, ty: 0, tz: 0, yaw: 0.6, pitch: 0.2, dist: 700, cx: 195, cy: 400 };
function applyRig(r) {
  const cp = Math.cos(r.pitch);
  camera.position.set(r.tx + r.dist * cp * Math.sin(r.yaw), r.ty + r.dist * Math.sin(r.pitch), r.tz + r.dist * cp * Math.cos(r.yaw));
  camera.up.set(0, 1, 0); camera.lookAt(r.tx, r.ty, r.tz);
  camera.aspect = VW / VH;
  camera.setViewOffset(VW, VH, VW / 2 - r.cx, VH / 2 - r.cy, VW, VH);
  camera.updateMatrixWorld();
  U.uCamDist.value = Math.hypot(camera.position.x, camera.position.y, camera.position.z);
}
function overviewRig(yaw, pitch, k = 1) { return { tx: 0, ty: 0, tz: 0, yaw, pitch, dist: D0 * k, cx: FRAME.ov.cx, cy: FRAME.ov.cy }; }
function focusRig(i, drift = 0) {
  const x = D.P[3 * i], y = D.P[3 * i + 1], z = D.P[3 * i + 2], l = Math.hypot(x, y, z);
  const yaw = l > 1 ? Math.atan2(x, z) : rig.yaw, pitch = l > 1 ? clamp(Math.asin(y / l), -1.1, 1.1) : rig.pitch;
  return { tx: x, ty: y, tz: z, yaw: yaw + 0.32 + drift, pitch: pitch * 0.85 + 0.12, dist: R * 1.05, cx: FRAME.fo.cx, cy: FRAME.fo.cy };
}
function mixRig(a, b, w) {
  return { tx: lerp(a.tx, b.tx, w), ty: lerp(a.ty, b.ty, w), tz: lerp(a.tz, b.tz, w), yaw: a.yaw + wrapPi(b.yaw - a.yaw) * w,
    pitch: lerp(a.pitch, b.pitch, w), dist: lerp(a.dist, b.dist, w), cx: lerp(a.cx, b.cx, w), cy: lerp(a.cy, b.cy, w) };
}

// ------------------------------------------------------------------------------------------------ callouts (2D overlay)
const ICONS = {};
const LB = new Map();          // hub -> { ox, oy, side, a, k, box }
let LBLIST = [];               // the boxes drawn this frame (for taps)
const _v = new THREE.Vector3();
function project(i, out) {
  _v.set(D.P[3 * i], D.P[3 * i + 1], D.P[3 * i + 2]);
  const dx = _v.x - camera.position.x, dy = _v.y - camera.position.y, dz = _v.z - camera.position.z;
  _v.project(camera);
  out.x = (_v.x * 0.5 + 0.5) * VW; out.y = (-_v.y * 0.5 + 0.5) * VH; out.front = _v.z < 1;
  const dist = Math.hypot(dx, dy, dz);
  out.dd = clamp((dist - (U.uCamDist.value - R)) / (2 * R), 0, 1);
  return out;
}
function measure() {
  for (const h of HUBS) {
    const name = shortName(h), tag = gm(D.gkey[h]).w;
    octx.font = `600 13px ${MONO}`; const nw = octx.measureText(name).width;
    octx.font = `500 13px ${MONO}`; const tw = octx.measureText(tag).width;
    LB.set(h, { name, tag, nw, tw, w: Math.max(nw + 6, tw + 10), ox: 0, oy: 0, side: 1, a: 0, k: -1, init: false });
  }
}
const overl = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
function labelBox(ax, ay, side, w) { return side > 0 ? [ax - 1, ay - 17, ax + w + 1, ay + 23] : [ax - w - 1, ay - 17, ax + 1, ay + 23]; }
let UIR = { list: [0, 0, 0, 0], card: [0, 0, 0, 0] };
function uiRects() {                                 // read once a frame (never inside the label loop: no layout thrash)
  const l = el.list.getBoundingClientRect(), c = el.card.getBoundingClientRect(), ty = (x) => { const m = /translateY\(([-\d.]+)px\)/.exec(x.style.transform || ''); return m ? +m[1] : 0; };
  UIR = { list: [l.left, l.top + 22 - ty(el.list), l.right, l.bottom], card: [c.left - 4, c.top - 6 - ty(el.card), c.right + 4, c.bottom] };
}
function uiBlocks(st) {
  const b = [[0, 0, VW, FRAME.top + 2]];
  if (st.hud > 0.05) b.push([VW / 2 - 90, FRAME.top, VW / 2 + 90, FRAME.top + 40]);
  if (st.list > 0.3) b.push(UIR.list.slice());
  if (st.card > 0.3) b.push(UIR.card.slice());
  return b;
}
const CAND = [];
for (const len of [26, 44, 64]) for (const an of [0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6, 2.4, -2.4, Math.PI]) CAND.push([an, len]);
const SC = { x: 0, y: 0, front: true, dd: 0 };
function layoutLabels(dt, st) {
  const blocks = uiBlocks(st), items = [];
  _v.set(0, 0, 0).project(camera);
  const cx = (_v.x * 0.5 + 0.5) * VW, cy = (-_v.y * 0.5 + 0.5) * VH;
  const kk = 1 - Math.exp(-dt * 14), ka = 1 - Math.exp(-dt * 9);
  for (const h of HUBS) {
    const s = LB.get(h); const p = project(h, { x: 0, y: 0, front: true, dd: 0 });
    const born = clamp((st.grow - D.birth[h] - SOFT) / (SOFT * 2), 0, 1);
    s.p = p; s.born = born;
    const on = born > 0 && p.front && p.dd < 0.5 && p.x > -20 && p.x < VW + 20 && p.y > FRAME.top - 10 && p.y < VH + 10;
    s.vis = on;
    if (on) { items.push(h); blocks.push([p.x - 10, p.y - 10, p.x + 10, p.y + 10]); }
  }
  const focusSel = st.sel >= 0 && D.isHub[st.sel] ? st.sel : -1;
  const pri = (h) => (h === focusSel ? 100 : 0) + (1 - LB.get(h).p.dd) * 1.2 + 0.18 * Math.log2(D.deg[h] + 1);
  items.sort((a, b) => pri(b) - pri(a) || a - b);
  for (const h of items) {
    const s = LB.get(h), p = s.p;
    let ux = p.x - cx, uy = p.y - cy; const ul = Math.hypot(ux, uy);
    if (ul < 8) { ux = 0.7; uy = -0.7; } else { ux /= ul; uy /= ul; }
    let best = -1, bc = 1e9, bb = null, bside = 1, bax = 0, bay = 0;
    for (let k = 0; k < CAND.length; k++) {
      const [an, len] = CAND[k], ca = Math.cos(an), sa = Math.sin(an);
      const dx = ux * ca - uy * sa, dy = ux * sa + uy * ca;
      const ax = p.x + dx * len, ay = p.y + dy * len;
      const side = Math.abs(dx) < 0.2 ? (ux >= 0 ? 1 : -1) : dx >= 0 ? 1 : -1;
      const box = labelBox(ax, ay, side, s.w);
      if (box[0] < 4 || box[2] > VW - 4 || box[1] < FRAME.top + 2 || box[3] > VH - 4) continue;
      let hit = false;
      for (const b of blocks) { if (b[0] === p.x - 10 && b[1] === p.y - 10) continue; if (overl(box, b)) { hit = true; break; } }
      if (hit) continue;
      const c = Math.abs(an) * 0.9 + (len - 26) / 30 + (k === s.k ? -0.9 : 0);
      if (c < bc) { bc = c; best = k; bb = box; bside = side; bax = dx * len; bay = dy * len; }
    }
    if (best < 0) { s.target = 0; continue; }
    blocks.push(bb);
    s.target = 1;
    if (!s.init || s.a < 0.02) { s.ox = bax; s.oy = bay; s.side = bside; s.init = true; }
    else if (bside !== s.side) { s.target = 0; if (s.a < 0.08) { s.ox = bax; s.oy = bay; s.side = bside; } }
    else { s.ox += (bax - s.ox) * kk; s.oy += (bay - s.oy) * kk; }
    s.k = best;
  }
  for (const h of HUBS) {
    const s = LB.get(h);
    const tgt = s.vis && s.p.dd < 0.5 ? (s.target || 0) * (s.born >= 1 ? 1 : 0) : 0;
    s.a += (tgt - s.a) * ka; if (!s.vis && !(s.p && s.p.front && s.p.dd < 0.62)) s.a = 0;
    s.target = 0;
  }
  // the newest note in the vault (a real note and its real date), boxed like the reference's event panels: the newest one facing the
  // camera, once the brain is whole (while it grows, the date and count at the top tell the story)
  EV.vis = false;
  if (st.sel < 0 && st.group < 0 && st.grow >= 1) {
    const top = D.N;
    let pick = -1, pp = null;
    for (let r = top - 1; r >= Math.max(0, top - 80); r--) {
      const i = D.byRank[r]; if (!D.date[i] || D.isHub[i]) continue;
      const p = project(i, { x: 0, y: 0, front: true, dd: 0 });
      if (!p.front || p.dd > 0.42 || p.x < 30 || p.x > VW - 30 || p.y < FRAME.top + 40 || p.y > VH - 40) continue;
      if (blocks.some((b) => p.x > b[0] - 6 && p.x < b[2] + 6 && p.y > b[1] - 6 && p.y < b[3] + 6)) continue;
      pick = i; pp = p; break;
    }
    if (pick !== EV.i) {
      EV.i = pick; EV.a = 0; EV.init = false; EV.k = -1;
      if (pick >= 0) {
        EV.l1 = `New ${gm(D.gkey[pick]).w.toLowerCase()} · ${md(D.date[pick])}`;
        const nm = fullName(pick); EV.l2 = nm.length > 24 ? nm.slice(0, 23).trimEnd() + '…' : nm;
        octx.font = `600 13px ${MONO}`; const w1 = octx.measureText(EV.l1).width;
        octx.font = `600 13px ${MONO}`; const w2 = octx.measureText(EV.l2).width;
        EV.w = Math.ceil(Math.max(w1, w2)) + 30;
      }
    }
    if (pick >= 0) {
      EV.p = pp;
      let ux = pp.x - cx, uy = pp.y - cy; const ul = Math.hypot(ux, uy); if (ul < 8) { ux = 0.7; uy = -0.7; } else { ux /= ul; uy /= ul; }
      let best = -1, bc = 1e9, bb = null, bs = 1, bx = 0, by = 0;
      for (let k = 0; k < CAND.length; k++) {
        const [an, len0] = CAND[k], len = len0 + 18, ca = Math.cos(an), sa = Math.sin(an);
        const dx = ux * ca - uy * sa, dy = ux * sa + uy * ca, ax = pp.x + dx * len, ay = pp.y + dy * len;
        const side = dx >= 0 ? 1 : -1, box = evBox(ax, ay, side, EV.w);
        if (box[0] < 4 || box[2] > VW - 4 || box[1] < FRAME.top + 2 || box[3] > VH - 4) continue;
        if (blocks.some((b) => overl(box, b))) continue;
        const c = Math.abs(an) * 0.9 + len0 / 30 + (k === EV.k ? -0.9 : 0);
        if (c < bc) { bc = c; best = k; bb = box; bs = side; bx = dx * len; by = dy * len; }
      }
      if (best >= 0) {
        blocks.push(bb); EV.vis = true;
        if (!EV.init || bs !== EV.side) { EV.ox = bx; EV.oy = by; EV.side = bs; EV.init = true; } else { EV.ox += (bx - EV.ox) * kk; EV.oy += (by - EV.oy) * kk; }
        EV.k = best;
      }
    }
  }
  EV.a += ((EV.vis ? 1 : 0) - EV.a) * ka; if (!EV.vis && EV.a < 0.02) EV.a = 0;
  // a picked note that is not a hub gets the same callout; its nearest linked notes get tiny names (like the reference zoomed in)
  NB = [];
  if (st.sel >= 0 && st.selA > 0.05) {
    const extra = [];
    const p0 = project(st.sel, { x: 0, y: 0, front: true, dd: 0 });
    if (!D.isHub[st.sel]) extra.push({ i: st.sel, p: p0, big: true });
    const cand = [];
    for (const j of D.adj[st.sel]) {
      if (D.isHub[j]) continue;
      const p = project(j, { x: 0, y: 0, front: true, dd: 0 });
      if (!p.front || p.x < 10 || p.x > VW - 10 || p.y < FRAME.top + 10 || p.y > VH - 10) continue;
      const near = Math.hypot(p.x - p0.x, p.y - p0.y);
      if (near < 26) continue;
      cand.push([j, p, Math.log2(D.deg[j] + 1) * 30 - near * 0.6 - p.dd * 120]);
    }
    cand.sort((a, b) => b[2] - a[2] || a[0] - b[0]);
    for (const [j, p] of cand.slice(0, 40)) extra.push({ i: j, p });
    let n = 0;
    for (const e of extra) {
      if (n >= 14) break;
      const name = e.big ? shortName(e.i) : shortName(e.i);
      octx.font = e.big ? `600 13px ${MONO}` : `500 13px ${MONO}`;
      const w = octx.measureText(name).width + 4;
      const opts = e.big ? [[1, 24, -24], [-1, -24, -24], [1, 24, 26], [-1, -24, 26]] : [[1, 6, -4], [-1, -6, -4], [1, 6, 10], [-1, -6, 10]];
      for (const [side, dx, dy] of opts) {
        const x = e.p.x + dx, y = e.p.y + dy;
        const box = e.big ? labelBox(x, y, side, w + 8) : (side > 0 ? [x, y - 13, x + w, y + 4] : [x - w, y - 13, x, y + 4]);
        if (box[0] < 4 || box[2] > VW - 4 || box[1] < FRAME.top + 2 || box[3] > VH - 4) continue;
        if (blocks.some((b) => overl(box, b))) continue;
        blocks.push(box); NB.push({ i: e.i, x, y, side, name, w, big: !!e.big, p: e.p }); n++; break;
      }
    }
  }
}
let NB = [];
const EV = { i: -1, a: 0, ox: 0, oy: 0, side: 1, k: -1, init: false, vis: false, w: 120, l1: '', l2: '', p: null };
function evBox(ax, ay, side, w) { return side > 0 ? [ax, ay - 21, ax + w, ay + 21] : [ax - w, ay - 21, ax, ay + 21]; }
function iconPath(k) { if (!ICONS[k]) { try { ICONS[k] = new Path2D(gm(k).i); } catch (e) { ICONS[k] = null; } } return ICONS[k]; }
// a glyph (ring + icon + its glow) is drawn once per group and size into a small sprite: per frame only drawImage (cheap on Safari)
const GLYPHS = new Map();
function glyphSprite(key, r) {
  const k = `${key}|${r}|${OVD}`; let g = GLYPHS.get(k); if (g) return g;
  const pad = 10, sz = (r + pad) * 2, cv = document.createElement('canvas'); cv.width = cv.height = Math.ceil(sz * OVD);
  const c = cv.getContext('2d'), col = gm(key).c, x = sz / 2, y = sz / 2;
  c.scale(OVD, OVD);
  c.fillStyle = 'rgba(4,2,10,.4)'; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill();
  c.shadowColor = col; c.shadowBlur = 8; c.strokeStyle = col; c.lineWidth = 1.3; c.stroke(); c.shadowBlur = 0;
  const ip = iconPath(key);
  if (ip) {
    const s = (r * 1.25) / 24;
    c.save(); c.translate(x - 12 * s, y - 12 * s); c.scale(s, s);
    c.strokeStyle = '#fff'; c.lineWidth = 1.5 / s * 0.95; c.lineCap = 'round'; c.lineJoin = 'round'; c.stroke(ip); c.restore();
  }
  g = { cv, sz }; GLYPHS.set(k, g); return g;
}
function drawGlyph(c, x, y, key, a, r = 8) {
  if (a <= 0.005) return;
  const g = glyphSprite(key, r);
  c.globalAlpha = a; c.drawImage(g.cv, x - g.sz / 2, y - g.sz / 2, g.sz, g.sz);
}
function drawCallout(c, p, ox, oy, side, name, tag, w, nw, a, col, big) {
  const len = Math.hypot(ox, oy) || 1, r0 = big ? 11 : 9.5;
  const sx = p.x + ox / len * r0, sy = p.y + oy / len * r0, ax = p.x + ox, ay = p.y + oy;
  c.globalAlpha = a;
  c.strokeStyle = 'rgba(232,226,244,.78)'; c.lineWidth = 1; c.lineJoin = 'miter';
  c.beginPath(); c.moveTo(sx, sy); c.lineTo(ax, ay); c.lineTo(ax + side * w, ay); c.stroke();
  c.fillStyle = '#fff'; c.font = `600 13px ${MONO}`; c.textBaseline = 'alphabetic';
  c.textAlign = side > 0 ? 'left' : 'right';
  c.strokeStyle = 'rgba(0,0,0,.8)'; c.lineWidth = 3; c.lineJoin = 'round';
  c.strokeText(name, ax + side * 2, ay - 3.5); c.fillText(name, ax + side * 2, ay - 3.5);
  if (tag) {
    c.font = `500 13px ${MONO}`; const tw = c.measureText(tag).width + 7;
    const bx = side > 0 ? ax + 1 : ax - 1 - tw;
    c.fillStyle = 'rgba(0,0,0,.55)'; c.fillRect(bx, ay + 3, tw, 18);
        c.fillStyle = col; c.textAlign = 'left'; c.fillText(tag, bx + 3.5, ay + 17);
  }
}
function drawOverlay(st) {
  const c = octx;
  c.setTransform(OVD, 0, 0, OVD, 0, 0); c.clearRect(0, 0, VW, VH);
  c.lineJoin = 'miter'; c.lineCap = 'butt'; c.lineWidth = 1; c.globalAlpha = 1; c.textAlign = 'left'; c.textBaseline = 'alphabetic';   // no state from the last frame
  LBLIST = [];
  const selFade = 1 - 0.55 * st.selA;
  // the callouts
  for (const h of HUBS) {
    const s = LB.get(h); if (!s.p || !s.vis || s.born <= 0) continue;
    const isSel = h === st.sel, dim = (isSel ? 1 : selFade) * (1 - 0.45 * s.p.dd);
    drawGlyph(c, s.p.x, s.p.y, D.gkey[h], s.born * dim * (1 - 0.6 * ease((s.p.dd - 0.4) / 0.25)), isSel ? 10 : 8);
    if (s.a > 0.01) {
      drawCallout(c, s.p, s.ox, s.oy, s.side, s.name, s.tag, s.w, s.nw, s.a * dim, gm(D.gkey[h]).c, isSel);
      const ax = s.p.x + s.ox, ay = s.p.y + s.oy;
      LBLIST.push({ i: h, box: labelBox(ax, ay, s.side, s.w) });
    }
  }
  // the newest-note box
  if (EV.i >= 0 && EV.a > 0.01 && EV.p) {
    const p = EV.p, ax = p.x + EV.ox, ay = p.y + EV.oy, b = evBox(ax, ay, EV.side, EV.w), col = gm(D.gkey[EV.i]).c;
    const len = Math.hypot(EV.ox, EV.oy) || 1;
    c.globalAlpha = EV.a;
    c.strokeStyle = 'rgba(232,226,244,.7)'; c.lineWidth = 1;
    c.beginPath(); c.moveTo(p.x + EV.ox / len * 5, p.y + EV.oy / len * 5); c.lineTo(ax, ay); c.stroke();
    c.beginPath(); c.arc(p.x, p.y, 4, 0, Math.PI * 2); c.strokeStyle = col; c.stroke();
    c.fillStyle = 'rgba(6,4,12,.78)'; c.fillRect(b[0], b[1], b[2] - b[0], b[3] - b[1]);
    c.strokeStyle = 'rgba(232,226,244,.55)'; c.strokeRect(b[0] + 0.5, b[1] + 0.5, b[2] - b[0] - 1, b[3] - b[1] - 1);
    const ip = iconPath(D.gkey[EV.i]);
    if (ip) { const sc = 11 / 24; c.save(); c.translate(b[0] + 7, b[1] + 9.5); c.scale(sc, sc); c.strokeStyle = col; c.lineWidth = 1.6 / sc; c.lineCap = 'round'; c.lineJoin = 'round'; c.stroke(ip); c.restore(); }
    c.textAlign = 'left'; c.textBaseline = 'alphabetic';
    c.font = `600 13px ${MONO}`; c.fillStyle = col; c.fillText(EV.l1, b[0] + 24, b[1] + 17);
    c.font = `600 13px ${MONO}`; c.fillStyle = '#fff'; c.fillText(EV.l2, b[0] + 24, b[1] + 34);
  }
  // the picked note's neighbours
  for (const n of NB) {
    if (n.big) {
      drawGlyph(c, n.p.x, n.p.y, D.gkey[n.i], st.selA, 10);
      drawCallout(c, n.p, n.x - n.p.x, n.y - n.p.y, n.side, n.name, gm(D.gkey[n.i]).w, n.w + 8, n.w, st.selA, gm(D.gkey[n.i]).c, true);
      continue;
    }
    c.globalAlpha = 0.85 * st.selA * (1 - 0.5 * n.p.dd);
    c.font = `500 13px ${MONO}`; c.textAlign = n.side > 0 ? 'left' : 'right'; c.textBaseline = 'alphabetic';
    c.fillStyle = '#e9e4f4'; c.fillText(n.name, n.x, n.y);
  }
  // a slow ring around the picked note
  if (st.sel >= 0 && st.selA > 0.05) {
    const p = project(st.sel, { x: 0, y: 0, front: true, dd: 0 });
    const ph = RM ? 0.35 : (st.t * 0.8) % 1;
    c.globalAlpha = st.selA * (1 - ph) * 0.8; c.strokeStyle = gm(D.gkey[st.sel]).c; c.lineWidth = 1.2;
    c.beginPath(); c.arc(p.x, p.y, 12 + ph * 26, 0, Math.PI * 2); c.stroke();
  }
  c.globalAlpha = 1;
}

// ------------------------------------------------------------------------------------------------ DOM: the list, the HUD, the card
let groupBtns = [];
function buildList() {
  el.groups.replaceChildren();
  groupBtns = [];
  const order = D.groups.map((g, i) => i).filter((g) => D.gcount[g] > 0).sort((a, b) => D.gcount[b] - D.gcount[a] || a - b);
  for (const g of order) {
    const li = document.createElement('li');
    const b = document.createElement('button'); b.type = 'button'; b.className = 'bv-g'; b.setAttribute('aria-pressed', 'false');
    b.style.setProperty('--c', gm(D.groups[g][0]).c);
    const i = document.createElement('i'), nm = document.createElement('b'), ct = document.createElement('em');
    const full = String(D.groups[g][1]); nm.textContent = full.length > 12 ? full.split(' ').pop().replace(/^./, (c) => c.toUpperCase()) : full; b.title = full;
    ct.textContent = fmt(D.gcount[g]);
    b.append(i, nm, ct); li.append(b); el.groups.append(li);
    b.addEventListener('click', () => pickGroup(g));
    groupBtns.push({ g, b, ct, last: D.gcount[g] });
  }
  const f = el.foot; f.replaceChildren();
  const B = (t) => { const x = document.createElement('b'); x.textContent = t; return x; };
  f.append(B(fmt(D.N)), ' notes. Each one is real. ', B(fmt(D.E)), ' links. Bigger dot = more links.');
  el.sub.textContent = D.asof ? 'As of ' + fmtDate(D.asof).replace(/, \d{4}$/, '') : 'ZEUS Brain vault';
}
function listCounts(grow) {
  const done = grow >= 1 + SOFT * 0.5;
  if (!D.gBirth) { D.gBirth = D.groups.map(() => []); for (let i = 0; i < D.N; i++) D.gBirth[D.grp[i]].push(D.birth[i]); D.gBirth.forEach((a) => a.sort((x, y) => x - y)); }
  for (const r of groupBtns) {
    let n = D.gcount[r.g];
    if (!done) { const arr = D.gBirth[r.g]; let lo = 0, hi = arr.length; while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] <= grow) lo = m + 1; else hi = m; } n = lo; }
    if (n !== r.last) { r.last = n; r.ct.textContent = fmt(n); }
  }
}
function hud(grow, a) {
  el.hud.style.opacity = String(a);
  el.hud.hidden = a <= 0.01;
  if (a <= 0.01) return;
  const n = bornCount(grow);
  const last = n > 0 ? D.byRank[n - 1] : -1;
  el.hudDate.textContent = last >= 0 && D.date[last] ? fmtDate(D.date[last]).toUpperCase() : 'THE CORE · NO DATE';
  el.hudN.textContent = `${fmt(n)} / ${fmt(D.N)} notes`;
}
let CARD_I = -1;
function fillCard(i) {
  if (CARD_I === i) return; CARD_I = i;
  if (i < 0) return;
  const k = D.gkey[i], col = gm(k).c;
  el.card.style.setProperty('--c', col);
  el.cTag.textContent = gm(k).w; el.cTag.style.color = col;
  el.cDate.textContent = fmtDate(D.date[i]);
  el.cTitle.textContent = fullName(i);
  el.cSum.textContent = cleanSum(D.sum[i]);
  el.cSum.hidden = !cleanSum(D.sum[i]);
  el.cMeta.replaceChildren();
  const b = document.createElement('b'); b.textContent = fmt(D.deg[i]);
  el.cMeta.append(b, ` links · one of ${fmt(D.gcount[D.grp[i]])} ${String(D.groups[D.grp[i]][1]).toLowerCase()}`);
  el.cLinked.replaceChildren();
  const nb = D.adj[i].slice().sort((a, c) => D.deg[c] - D.deg[a] || a - c).slice(0, 4);
  for (const j of nb) {
    const bt = document.createElement('button'); bt.type = 'button'; bt.style.setProperty('--c', gm(D.gkey[j]).c);
    const dot = document.createElement('i'); bt.append(dot, shortName(j));
    bt.addEventListener('click', () => pickNote(j));
    el.cLinked.append(bt);
  }
  el.cOpen.href = 'graph.html?n=' + encodeURIComponent(D.id[i]);
}
function showCard(a) {
  if (REC) { el.card.style.opacity = String(a); el.card.style.transform = `translateY(${(1 - a) * 18}px)`; }
  el.card.classList.toggle('is-on', a > 0.5);
  el.card.setAttribute('aria-hidden', a > 0.5 ? 'false' : 'true');
}
function showList(a) {
  if (REC) { el.list.style.opacity = String(a); el.list.style.transform = `translateY(${(1 - a) * 14}px)`; }
  else el.list.classList.toggle('is-off', a < 0.5);
}

// ------------------------------------------------------------------------------------------------ the story (?rec=1): a pure function of t
const T = 15;
let FOCUS = -1;
function storyAt(t) {
  const g0 = 1.3, g1 = 7.1;
  const grow = t <= g0 ? 0 : t >= g1 ? 1 + SOFT : ease3((t - g0) / (g1 - g0)) * (1 + SOFT);
  const fyaw = (() => { const x = D.P[3 * FOCUS], z = D.P[3 * FOCUS + 2]; return Math.atan2(x, z); })();
  const yawO = fyaw - 0.55 - 0.085 * 9.2 + 0.085 * t;
  const pitchO = 0.2 + 0.07 * Math.sin(t * 0.31);
  const k = t < g0 ? lerp(0.66, 0.6, ease(t / g0)) : t < g1 + 0.7 ? lerp(0.6, 1.0, ease3((t - g0) / (g1 + 0.7 - g0))) : 1.0;
  const ov = overviewRig(yawO, pitchO, k);
  const f0 = 9.2, f1 = 10.9, f2 = 12.7, f3 = 14.4;
  const fw = t < f0 ? 0 : t < f1 ? ease3((t - f0) / (f1 - f0)) : t < f2 ? 1 : t < f3 ? 1 - ease3((t - f2) / (f3 - f2)) : 0;
  const r = fw > 0 ? mixRig(ov, focusRig(FOCUS, 0.05 * (t - f0)), fw) : ov;
  const s0 = 9.7, s1 = 13.3;
  const selOn = t >= s0 && t < s1;
  const selA = selOn ? Math.min(ease((t - s0) / 0.5), 1 - ease((t - (s1 - 0.6)) / 0.6)) : 0;
  const card = t < 10.4 ? 0 : t < 12.75 ? ease((t - 10.4) / 0.45) : 1 - ease((t - 12.75) / 0.4);
  const list = t < 1.0 ? 0 : (t < 1.6 ? ease((t - 1.0) / 0.6) : 1) * (1 - card);
  const hudA = t < g0 - 0.2 ? 0 : t < g0 + 0.3 ? ease((t - g0 + 0.2) / 0.5) : t < g1 + 0.8 ? 1 : 1 - ease((t - g1 - 0.8) / 0.5);
  const dustA = (0.4 + 0.6 * ease(t / 0.8)) * (1 + 0.9 * (1 - ease((t - 1.0) / 2.2)));
  return { t, grow, rig: r, sel: selOn ? FOCUS : -1, selA, selT: t - s0, card, list, hud: hudA, dust: dustA, group: -1 };
}

// ------------------------------------------------------------------------------------------------ live state
const L = { t: 0, mode: 'intro', growT0: 0, sel: -1, selT0: 0, selA: 0, group: -1, fly: null, drag: null, vyaw: 0, vpitch: 0, idleT: 0, card: 0, list: 1 };
let rigNow = rig;
const GROW_DUR = 10;
function fly(to, dur = 1.5) {
  if (RM) { Object.assign(rig, to); L.fly = null; return; }
  L.fly = { from: { ...rig }, to, t0: L.t, dur };
}
function pickNote(i) {
  if (i < 0) return backOut();
  if (L.mode === 'grow') stopGrow();
  L.sel = i; L.selT0 = L.t; L.group = -1; syncGroupBtns();
  fillCard(i);
  fly(focusRig(i), 1.6);
}
function pickGroup(g) {
  if (L.mode === 'grow') stopGrow();
  if (L.group === g) { L.group = -1; syncGroupBtns(); fly(overviewRig(rig.yaw, 0.2), 1.3); return; }
  L.sel = -1; L.group = g; syncGroupBtns();
  const a = D.anchor[g] || [0, 0, 1];
  fly(overviewRig(Math.atan2(a[0], a[2]), clamp(Math.asin(clamp(a[1], -1, 1)) * 0.8, -1, 1), 0.92), 1.5);
}
function syncGroupBtns() { for (const r of groupBtns) r.b.setAttribute('aria-pressed', r.g === L.group ? 'true' : 'false'); }
function backOut() {
  const had = L.sel >= 0 || L.group >= 0;
  L.sel = -1; L.group = -1; syncGroupBtns();
  if (had) fly(overviewRig(rig.yaw - 0.32, 0.2), 1.4);
}
function startGrow() {
  L.sel = -1; L.group = -1; syncGroupBtns();
  L.mode = 'grow'; L.growT0 = L.t; el.grow.setAttribute('aria-pressed', 'true');
  L.fly = null; Object.assign(rig, overviewRig(rig.yaw, 0.2, 0.5));
}
function stopGrow() { L.mode = 'idle'; el.grow.setAttribute('aria-pressed', 'false'); }

function liveState(dt) {
  L.t += dt;
  let grow = 1 + SOFT, hudA = 0;
  if (L.mode === 'intro') {
    const p = RM ? 1 : clamp(L.t / 2.6, 0, 1);
    grow = ease3(p) * (1 + SOFT);
    if (!RM && !L.drag && !L.fly) rig.dist = D0 * lerp(0.62, 1, ease3(p));
    if (p >= 1) L.mode = 'idle';
  } else if (L.mode === 'grow') {
    const p = clamp((L.t - L.growT0) / GROW_DUR, 0, 1);
    grow = p * (1 + SOFT); hudA = p < 1 ? 1 : 0;
    if (!RM && !L.drag) rig.dist = D0 * lerp(0.5, 1, ease3(p));
    if (p >= 1) stopGrow();
  }
  if (L.fly) {
    const f = L.fly, p = clamp((L.t - f.t0) / f.dur, 0, 1);
    Object.assign(rig, mixRig(f.from, f.to, ease3(p)));
    if (p >= 1) L.fly = null;
  }
  if (!L.drag && !L.fly) {
    if (Math.abs(L.vyaw) > 1e-4 || Math.abs(L.vpitch) > 1e-4) {
      rig.yaw += L.vyaw * dt; rig.pitch = clamp(rig.pitch + L.vpitch * dt, -1.25, 1.25);
      const k = Math.exp(-dt * 3); L.vyaw *= k; L.vpitch *= k;
    }
    if (!RM) rig.yaw += dt * (L.sel >= 0 ? 0.03 : 0.075);
  }
  const want = L.sel >= 0 ? 1 : 0;
  L.selA = RM ? want : L.selA + (want - L.selA) * (1 - Math.exp(-dt * 6));
  L.card += ((L.sel >= 0 ? 1 : 0) - L.card) * (1 - Math.exp(-dt * 10));
  return { t: L.t, grow, rig, sel: L.sel, selA: L.selA, selT: L.t - L.selT0, card: L.sel >= 0 ? 1 : 0, list: L.sel >= 0 ? 0 : 1, hud: hudA, dust: 1, group: L.group };
}

// ------------------------------------------------------------------------------------------------ one frame
let curSel = -1;
function frame(st, dt) {
  rigNow = st.rig;
  applyRig(st.rig);
  U.uTime.value = RM ? 0 : st.t; U.uGrow.value = st.grow; U.uDust.value = st.dust;
  const selAny = st.sel >= 0 ? st.selA : st.group >= 0 ? 1 : 0;
  U.uSel.value = REC ? (st.sel >= 0 ? st.selA : 0) : RM ? selAny : (U.uSel.value + (selAny - U.uSel.value) * (1 - Math.exp(-dt * 6)));
  if (st.sel !== curSel || (st.sel < 0 && HI_KEY !== `-1|${st.group}`)) { curSel = st.sel; setHighlight(st.sel, st.sel >= 0 ? -1 : st.group); }
  U.uProg.value = st.sel >= 0 ? (RM ? 1 : ease3(clamp(st.selT / 0.9, 0, 1))) : 0;
  U.uOp.value = 1;
  if (st.sel >= 0) fillCard(st.sel);
  showCard(st.card); showList(st.list);
  hud(st.grow, st.hud);
  listCounts(st.grow);
  if (composer) composer.render(); else renderer.render(scene, camera);
}

// ------------------------------------------------------------------------------------------------ input
function onTap(x, y) {
  for (let k = LBLIST.length - 1; k >= 0; k--) { const b = LBLIST[k].box; if (x >= b[0] - 4 && x <= b[2] + 4 && y >= b[1] - 4 && y <= b[3] + 4) return pickNote(LBLIST[k].i); }
  let best = -1, bs = 1e9; const p = { x: 0, y: 0, front: true, dd: 0 };
  const lim = U.uGrow.value;
  for (let i = 0; i < D.N; i++) {
    if (D.birth[i] > lim) continue;
    project(i, p); if (!p.front) continue;
    const d = Math.hypot(p.x - x, p.y - y);
    const s = d + p.dd * 10 - Math.log2(D.deg[i] + 1) * 1.2;
    if (d < 24 && s < bs) { bs = s; best = i; }
  }
  if (best >= 0) pickNote(best); else backOut();
}
function wireInput() {
  const ptr = new Map(); let pinch = null;
  for (const ev of ['pointerdown', 'pointermove', 'wheel', 'click', 'keydown']) addEventListener(ev, kick, { passive: true, capture: true });
  el.gl.addEventListener('pointerdown', (e) => {
    try { el.gl.setPointerCapture(e.pointerId); } catch (er) { /* old browser */ }
    ptr.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t0: performance.now(), lt: performance.now() });
    if (ptr.size === 2) { const [a, b] = [...ptr.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), dist: rig.dist }; }
    L.drag = true; L.vyaw = 0; L.vpitch = 0;
  });
  el.gl.addEventListener('pointermove', (e) => {
    const q = ptr.get(e.pointerId); if (!q) return;
    const dx = e.clientX - q.x, dy = e.clientY - q.y, now = performance.now(), dtm = Math.max(8, now - q.lt);
    q.x = e.clientX; q.y = e.clientY; q.lt = now;
    if (ptr.size >= 2 && pinch) {
      const [a, b] = [...ptr.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y);
      rig.dist = clamp(pinch.dist * pinch.d / Math.max(20, d), R * 0.5, D0 * 1.8); L.fly = null; return;
    }
    if (Math.hypot(q.x - q.x0, q.y - q.y0) < 6) return;
    L.fly = null;
    rig.yaw -= dx * 0.0062; rig.pitch = clamp(rig.pitch + dy * 0.0048, -1.25, 1.25);
    L.vyaw = -dx * 0.0062 / (dtm / 1000); L.vpitch = dy * 0.0048 / (dtm / 1000);
  });
  const up = (e) => {
    const q = ptr.get(e.pointerId); ptr.delete(e.pointerId);
    if (ptr.size < 2) pinch = null;
    if (!ptr.size) L.drag = false;
    if (q && e.type === 'pointerup' && Math.hypot(q.x - q.x0, q.y - q.y0) < 7 && performance.now() - q.t0 < 450 && !pinch) { L.vyaw = 0; L.vpitch = 0; onTap(e.clientX, e.clientY); }
    if (performance.now() - (q ? q.lt : 0) > 80) { L.vyaw = 0; L.vpitch = 0; }
    L.vyaw = clamp(L.vyaw, -3, 3); L.vpitch = clamp(L.vpitch, -2, 2);
    if (RM) { L.vyaw = 0; L.vpitch = 0; }
  };
  el.gl.addEventListener('pointerup', up); el.gl.addEventListener('pointercancel', up);
  el.gl.addEventListener('wheel', (e) => { e.preventDefault(); L.fly = null; rig.dist = clamp(rig.dist * Math.exp(e.deltaY * 0.0012), R * 0.5, D0 * 1.8); }, { passive: false });
  el.grow.addEventListener('click', () => { if (L.mode === 'grow') { stopGrow(); return; } startGrow(); });
  el.cClose.addEventListener('click', backOut);
  addEventListener('keydown', (e) => { if (e.key === 'Escape') backOut(); });
  addEventListener('resize', () => { resize(); kick(); });
}

// ------------------------------------------------------------------------------------------------ the loop (paused when hidden), tiers
let raf = 0, last = 0;
const perf = { n: 0, sum: 0, cpu: 0, samples: [], warm: 0, drops: 0 };
function loop(now) {
  raf = requestAnimationFrame(loop);
  const dt = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60;
  const iv = last ? now - last : 16.7; last = now;
  const c0 = performance.now();
  const st = liveState(dt);
  frame(st, dt);
  if ((perf.n & 7) === 0 || st.card !== L.lastCard) { uiRects(); L.lastCard = st.card; }
  layoutLabels(dt, st);
  drawOverlay(st);
  const cpu = performance.now() - c0;
  perf.n++; perf.sum += iv; perf.cpu += cpu;
  perf.samples.push(iv); if (perf.samples.length > 240) perf.samples.shift();
  window.__bv.frames = perf.n; window.__bv.avgMs = perf.sum / perf.n; window.__bv.cpuMs = perf.cpu / perf.n;
  window.__bv.recentMs = perf.samples.reduce((s, v) => s + v, 0) / perf.samples.length;
  // sleep once still for 320 ms (was 20 frames: 1.7 s of wasted GPU on a 12 fps phone)
  if (quiet()) { if (!stillT) stillT = now; if (++still > 3 && now - stillT > 320) { stop(); window.__bv.sleeping = true; return; } } else { still = 0; stillT = 0; }
  window.__bv.sleeping = false;
  // slow phone: a tier down (bloom off, fewer pixels) once frames average > 26 ms over a 2 s window (after a 2.5 s warm-up)
  if (!perf.win) perf.win = { t0: now + 2500, n: 0, sum: 0 };
  if (!forced && now > perf.win.t0) {
    perf.win.n++; perf.win.sum += iv;
    if (now - perf.win.t0 > 2000 && perf.win.n >= 12) {
      const avg = perf.win.sum / perf.win.n;
      perf.win = { t0: now + 600, n: 0, sum: 0 };
      if (avg > 26 && TIER !== TIERS.low) {
        perf.drops++;
        applyTier(TIER === TIERS.high ? TIERS.mid : TIERS.low);
        if (TIER === TIERS.low && composer) { composer = null; }
        window.__bv.tier = TIER.name; window.__bv.drops = perf.drops;
      }
    }
  }
}
function start() { if (!raf && !REC && !document.hidden) { last = 0; raf = requestAnimationFrame(loop); } }
let still = 0, stillT = 0;
function kick() { still = 0; stillT = 0; start(); }
function quiet() { return RM && L.mode === 'idle' && !L.drag && !L.fly && Math.abs(L.vyaw) < 1e-4 && Math.abs(L.vpitch) < 1e-4; }
function stop() { if (raf) cancelAnimationFrame(raf); raf = 0; }
document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); else start(); });

// ------------------------------------------------------------------------------------------------ boot
window.__bv = { ready: false, tier: TIER.name, frames: 0 };
(async () => {
  try {
    await load();
    pickHubs(); await breathe(); await makeLayout(); await breathe(); birthOrder();
    FOCUS = D.id.indexOf('Zlarior (LIT)'); if (FOCUS < 0) FOCUS = HUBS[0];
    buildList(); await breathe();
    try { initGL(); } catch (e) { el.loading.textContent = 'This screen could not start 3D (WebGL).'; throw e; }
    await breathe();
    if (TIER.bloom === 0) composer = null;
    measure();
    window.__bv.tier = TIER.name; window.__bv.notes = D.N; window.__bv.links = D.E; window.__bv.web = D.webCount; window.__bv.hubs = HUBS.map((h) => D.id[h]);
    el.loading.classList.add('is-off');
    if (REC) {
      document.documentElement.classList.add('bv-rec'); el.loading.style.display = 'none';
      for (const x of [el.card, el.list, el.hud]) x.style.transition = 'none';
      window.T = T;
      window.render = (t) => {
        t = clamp(+t || 0, 0, T);
        LB.forEach((s) => { s.a = 0; s.k = -1; s.init = false; }); EV.i = -1; EV.a = 0;
        { const s0 = storyAt(t); if (s0.sel >= 0) fillCard(s0.sel); showCard(s0.card); showList(s0.list); uiRects(); }
        for (let tt = Math.max(0, t - 0.6); tt < t - 1e-6; tt += 1 / 60) { const s = storyAt(tt); rigNow = s.rig; applyRig(s.rig); layoutLabels(1 / 60, s); }
        const st = storyAt(t);
        frame(st, 1 / 60);
        layoutLabels(1 / 60, st);
        drawOverlay(st);
        return true;
      };
      window.render(0);
    } else {
      Object.assign(rig, overviewRig(0.6, 0.2, RM ? 1 : 0.62));
      if (RM) L.mode = 'idle';
      wireInput(); start();
      const want = QS.get('n'); if (want) { const i = D.id.indexOf(want); if (i >= 0) { L.mode = 'idle'; pickNote(i); } }
    }
    window.__bv.where = (id) => { const i = D.id.indexOf(id); if (i < 0) return null; const p = project(i, { x: 0, y: 0, front: true, dd: 0 }); return { x: p.x, y: p.y, front: p.front, dd: p.dd }; };
    window.__bv.state = () => ({ mode: L.mode, sel: L.sel >= 0 ? D.id[L.sel] : null, yaw: rig.yaw, dist: rig.dist, tier: TIER.name, bloom: !!composer, grow: U.uGrow.value });
    window.__bv.ready = true;
  } catch (e) {
    console.error(e);
    el.loading.textContent = 'The brain could not load: ' + (e && e.message ? e.message : e);
    el.loading.classList.remove('is-off');
  }
})();
