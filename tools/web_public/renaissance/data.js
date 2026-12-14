// DATA PORT home (day-dp-a 2026-12-14, owner's reference 07 + ideas from 04, docs/DATAPORT.md). Reads three small published files:
//   databrain.json (tools/data_brain_build.py): the count strip, every source with its counts / times / schedule, the vault's groups
//   kgraph.json (tools/kgraph_build.py): the Knowledge Universe preview, drawn ONCE on a 2D canvas (never the WebGL graph), redrawn
//     only when the card's width changes; tap = ../graph.html
//   dp/data/journal.json (dp-ingest's Learning Journal, when published): the Latest Discoveries row; missing = "No learning report yet"
// Real data only: a number that is not in a file is shown as missing (—), never 0. No markup from data (DOM only). No perpetual motion:
// the preview fades in once when it is drawn (full motion), nothing else moves. Test hook: window.DATAPAGE.
import { ENVS, GROUPS, ICONS, motion, motionControl } from './dp/dpshell.js?v=1';
import { rows, judge, summary, healthLine, STATE_WORD, ageWords, newest, journalDigest } from './dp/sourcecore.js?v=1';

const T0 = performance.now();
const $ = (s) => document.querySelector(s);
const NS = 'http://www.w3.org/2000/svg';
const fmt = (n) => (typeof n === 'number' && Number.isFinite(n) ? n.toLocaleString('en-US') : '—');
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v; else if (k === 'text') el.textContent = v; else el.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) el.append(k.nodeType ? k : document.createTextNode(String(k)));
  return el;
}
function svg(name, cls) {
  const s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); if (cls) s.setAttribute('class', cls);
  const p = document.createElementNS(NS, 'path'); p.setAttribute('d', ICONS[name] || ICONS.universe); s.append(p);
  return s;
}

const D = { ready: false, cards: 0, graph: null, err: '', perf: {}, sources: null, journal: undefined };
const PERF = D.perf;
window.DATAPAGE = {
  ready: () => D.ready, cards: () => D.cards, graph: () => D.graph, error: () => D.err, perf: () => ({ ...PERF }),
  sources: () => D.sources, journal: () => D.journal,
  heroLit: () => lit(),            // share of the preview's pixels that are lit (computed on demand: it reads the canvas back)
};

async function getJSON(u) {
  const r = await fetch(u, { cache: 'no-cache' });
  if (!r.ok) throw new Error(u + ': ' + r.status);
  return r.json();
}
// 'a · b · c' -> unbreakable pieces, so a narrow card wraps between them, never inside a date or a number
const bits = (line, sep = '\u00a0· ') => line.split(' · ').flatMap((t, i) => (i ? [document.createTextNode(sep), h('span', { class: 'nb', text: t })] : [h('span', { class: 'nb', text: t })]));
const shortDate = (iso) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '');
  return m ? ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m[2] - 1] + ' ' + +m[3] : '';
};

// ------------------------------------------------------------------------------------------------ the four workspace groups (dp/envs.js)
// env.href is relative to dp/: '../graph.html' -> 'graph.html', 'genome.html' -> 'dp/genome.html'
const fromHome = (href) => (/^\.\.\//.test(href) ? href.slice(3) : /^(https?:|\/)/.test(href) ? href : 'dp/' + href);
function renderGroups() {
  const box = $('#dhGroups'); box.replaceChildren();
  for (const g of GROUPS) {
    const list = ENVS.filter((e) => e.group === g.id);
    const hid = 'dhG-' + g.id;
    box.append(h('section', { class: 'dh-grp', 'aria-labelledby': hid, 'data-g': g.id },
      h('h2', { id: hid }, svg(g.icon), h('span', { text: g.title })),
      h('ul', {}, list.map((e) => h('li', {}, h('a', { href: fromHome(e.href), 'data-env': e.id, title: e.sub || null }, svg(e.icon), h('span', { text: e.title })))))));
  }
}

// ------------------------------------------------------------------------------------------------ counts, health, sources (databrain.json)
function renderStrip(db) {
  const ul = $('#dhStrip'); ul.replaceChildren();
  const counts = Array.isArray(db && db.counts) ? db.counts : [];
  const want = [['notes', 'Notes'], ['links', 'Links'], ['trade', 'Trades'], ['research', 'Research'], ['decide', 'Decisions'], ['strategy', 'Strategies']];
  for (const [id, label] of want) {
    const c = counts.find((x) => x && x.id === id);
    const n = c && typeof c.n === 'number' ? c.n : null;
    ul.append(h('li', { class: n == null ? 'missing' : null, title: n == null ? `${label}: missing (not in the published files)` : `${fmt(n)} ${c.what || label} (${c.src || 'databrain.json'})` },
      h('b', { text: fmt(n) }), h('span', { text: label })));
  }
}

function srcRow(r) {
  const when = r.observed ? `data to ${r.observed}` : r.asof ? `${r.asofKind || 'as of'} ${r.asof}` : 'no date in the file';
  const age = r.age != null ? ` · ${ageWords(r.age)} old` : '';
  return h('a', { class: `dt-card st-${r.state}`, href: r.href, 'data-id': r.id },
    h('i', { class: 'dh-led', 'data-s': r.state, 'aria-hidden': 'true' }),
    h('span', { class: 'dh-src-t' }, h('b', { text: r.title }), h('small', { text: when + age })),
    h('span', { class: 'dh-src-r' }, h('b', { 'data-s': r.state, text: STATE_WORD[r.state] || r.state }),
      h('small', { text: r.n != null ? `${fmt(r.n)} ${r.unit}`.trim() : 'count missing' })));
}

function renderSources(db) {
  const now = Date.now();
  const list = rows(db, '').map((r) => judge(r, now));
  const s = summary(list);
  D.sources = { list: list.map(({ id, state, age }) => ({ id, state, age })), summary: s };
  const box = $('#dtCards'); box.replaceChildren(...list.map(srcRow));
  D.cards = list.length;
  // the Source Health card
  const card = $('#dhHealth');
  card.dataset.lvl = s.fault ? 'bad' : s.stale ? 'warn' : s.n ? 'ok' : 'wait';
  $('#dhHealthT').replaceChildren(...bits(healthLine(s)));
  card.setAttribute('aria-label', `Source Health: ${healthLine(s)}. Open every source.`);
  const parts = [];
  if (s.unscheduled) parts.push(`${s.unscheduled} change only when the work changes (no fixed schedule, never called stale)`);
  if (s.undated) parts.push(`${s.undated} state no date`);
  const miss = Array.isArray(db.missing) ? db.missing.length : 0;
  $('#dhSrcNote').textContent = (parts.length ? 'Of these, ' + parts.join('; ') + '. ' : '') + 'Stale = older than the site’s own freshness limit for that file.'
    + (miss ? ` Not published here, so left out: ${miss}.` : '');
  return list;
}

function renderUpdates(list) {
  const items = list.filter((r) => r.when != null).sort((a, b) => b.when - a.when).slice(0, 6);
  const ol = $('#dhNew'); ol.replaceChildren();
  for (const r of items) {
    const d = String(r.asof || r.processed || r.observed).slice(0, 10);     // the source's own (New York) day
    const kind = r.asofKind ? `${r.asofKind}` : 'updated';
    const say = r.line || r.stats.slice(0, 2).map(([k, v]) => `${k} ${v}`).join(' · ');
    ol.append(h('li', {}, h('a', { href: r.href }, h('time', { datetime: d, text: shortDate(d) }),
      h('span', { class: 'dh-new-t' }, h('b', { text: `${r.title} · ${kind}` }), h('small', { text: say || r.what })))));
  }
  $('#dhNewCap').textContent = items.length ? 'from each source’s own dates' : '';
  if (!items.length) ol.append(h('li', {}, h('p', { class: 'dh-wait', text: 'No dated source yet.' })));
}

function renderVault(db) {
  const g = db && db.graph;
  const ul = $('#dtGroups'); ul.replaceChildren();
  if (!g) { ul.append(h('li', { text: 'The vault index is not published.' })); return; }
  for (const [label, count] of (g.g || [])) ul.append(h('li', {}, h('b', { text: fmt(count) }), ' ' + label));
  $('#dhVaultCap').textContent = g.asof ? `as of ${g.asof}` : '';
  $('#dhKbT').replaceChildren(...(g.asof ? bits(`Updated · ${g.asof}`, ' ') : [document.createTextNode('Date missing')]));
  $('#dhKb').setAttribute('aria-label', `Knowledge Base: ${fmt(g.notes)} notes, ${fmt(g.links)} links${g.asof ? ', updated ' + g.asof : ''}. Open the Knowledge Universe.`);
}

function renderFoot(db, list) {
  const g = (db && db.graph) || {};
  const nw = [newest(list), g.asof || ''].sort().pop();
  $('#dtFoot').textContent = `Everything Olympus knows, in one place: ${fmt(g.notes)} notes in the brain and ${list.length} data sources. Newest data: ${nw || 'unknown'}. `
    + 'Counts and dates come from the site’s own published files (databrain.json, kgraph.json). Nothing here is typed in.';
}

// ------------------------------------------------------------------------------------------------ Latest Discoveries (dp/data/journal.json)
function renderJournal(j) {
  const dg = journalDigest(j);
  D.journal = dg;
  const a = $('#dhDisc'), t = $('#dhDiscT');
  if (!dg) {
    a.dataset.empty = '';
    t.textContent = 'No learning report yet';
    a.setAttribute('aria-label', 'Latest Discoveries: no learning report yet. Open the Learning Journal.');
    return;
  }
  delete a.dataset.empty;
  t.textContent = dg.line + (dg.asof ? ` · ${String(dg.asof).slice(0, 10)}` : '');
  a.setAttribute('aria-label', `Latest Discoveries: ${t.textContent}. Open the Learning Journal.`);
}

// ------------------------------------------------------------------------------------------------ the Knowledge Universe preview
// kgraph.json rows: [name, title, group, degree, x, y, ...] (positions precomputed by tools/kgraph_build.py); edges a flat [a, b, a, b...].
// Records ({x, y, d|deg, g, t|title}) and pair / {s, t} edges are read too, so a later builder shape does not blank the card.
function graphOf(kg) {
  const n = kg.n || kg.nodes || [], N = n.length;
  const X = new Float32Array(N), Y = new Float32Array(N), DEG = new Float32Array(N), G = new Int16Array(N), L = new Array(N);
  const ids = new Map();
  for (let i = 0; i < N; i++) {
    const r = n[i];
    if (Array.isArray(r)) { L[i] = r[1] || r[0] || ''; G[i] = +r[2] || 0; DEG[i] = +r[3] || 0; X[i] = +r[4] || 0; Y[i] = +r[5] || 0; ids.set(r[0], i); }
    else if (r) { L[i] = r.t || r.title || r.label || r.id || ''; G[i] = +(r.g ?? r.group) || 0; DEG[i] = +(r.d ?? r.deg ?? r.degree) || 0; X[i] = +r.x || 0; Y[i] = +r.y || 0; ids.set(r.id, i); }
  }
  const e = kg.e || kg.edges || kg.links || [];
  let A, B;
  if (e.length && typeof e[0] === 'number') { const M = e.length >> 1; A = new Uint32Array(M); B = new Uint32Array(M); for (let k = 0; k < M; k++) { A[k] = e[2 * k]; B[k] = e[2 * k + 1]; } }
  else {
    const M = e.length; A = new Uint32Array(M); B = new Uint32Array(M);
    for (let k = 0; k < M; k++) { const x = e[k]; const s = Array.isArray(x) ? x[0] : (x.s ?? x.source), t = Array.isArray(x) ? x[1] : (x.t ?? x.target); A[k] = typeof s === 'number' ? s : ids.get(s) ?? 0; B[k] = typeof t === 'number' ? t : ids.get(t) ?? 0; }
  }
  if (!DEG.some((d) => d > 0)) for (let k = 0; k < A.length; k++) { DEG[A[k]]++; DEG[B[k]]++; }
  const hubG = (kg.g || []).findIndex((g) => (Array.isArray(g) ? g[0] : g && g.id) === 'hub');
  return { N, X, Y, DEG, G, L, A, B, M: A.length, hubG, asof: kg.asof || '' };
}

let SPRITE = null;
function glowSprite() {            // one soft ice-blue halo, drawn once and stamped per node (radial gradients per node are slow)
  if (SPRITE) return SPRITE;
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(230,250,255,.85)'); g.addColorStop(0.16, 'rgba(170,230,248,.5)'); g.addColorStop(0.42, 'rgba(120,205,235,.13)'); g.addColorStop(1, 'rgba(110,200,235,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  return (SPRITE = c);
}

// One pass straight onto the card (measured, day-dp-a: ~21 ms at 393 px / 3x pixels on a desktop CPU, ~85 ms at 4x CPU slowdown;
// splitting it over frames through an off-screen copy was slower in total and its longest slice no shorter, so it stays one pass).
const frame = () => new Promise((r) => requestAnimationFrame(() => r()));
function drawUniverse(G, cv, W, H) {
  const t0 = performance.now();
  const dpr = clamp(window.devicePixelRatio || 1, 1, 3);
  cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.width = W + 'px'; cv.style.height = H + 'px';
  const ctx = cv.getContext('2d', { alpha: false }); if (!ctx) return null;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.fillStyle = '#040507'; ctx.fillRect(0, 0, W, H);
  const { N, X, Y, DEG, A, B, M } = G;
  const phone = W < 600;
  const sat = (i) => DEG[i] < 12 && G.G[i] !== G.hubG, mega = (i) => DEG[i] > 300;
  // fit: trimmed bounds (the 1% strays may touch the rim), a little wider than the layout to fill a wide card, between contain and cover
  const xs = Float32Array.from(X).sort(), ys = Float32Array.from(Y).sort(), c = Math.floor(N * 0.01);      // typed sorts: numeric and fast
  const x0 = xs[c], x1 = xs[N - 1 - c], y0 = ys[c], y1 = ys[N - 1 - c];
  const short = H < 300, padX = phone ? 12 : 28, padT = short ? 32 : 44, padB = short ? 22 : 32, aw = W - 2 * padX, ah = H - padT - padB;   // a short phone card: thinner title and foot bars
  const kx = clamp((aw / ah) / ((x1 - x0) / (y1 - y0 || 1)), 1, 1.3);
  const sx = aw / ((x1 - x0 || 1) * kx), sy = ah / (y1 - y0 || 1), s = Math.min(sx, sy) * 1.04;      // contain: the whole universe in the card
  const ox = W / 2 - ((x0 + x1) / 2) * kx * s, oy = padT + ah / 2 - ((y0 + y1) / 2) * s;
  const PX = new Float32Array(N), PY = new Float32Array(N);
  for (let i = 0; i < N; i++) { PX[i] = X[i] * kx * s + ox; PY[i] = Y[i] * s + oy; }

  const tA = performance.now();
  // 1. links: hundreds of fine translucent ice-blue lines, batched by brightness; additive, so busy hubs glow from their own links
  ctx.globalCompositeOperation = 'lighter';
  ctx.lineWidth = phone ? 0.5 : 0.6;
  const AL = [0.016, 0.05, 0.1, 0.2], buckets = [[], [], [], []];
  for (let k = 0; k < M; k++) {
    const a = A[k], b = B[k], ma = mega(a), mb = mega(b), sa = sat(a), sb = sat(b);
    const al = ma && mb ? 0.45 : (ma || mb) ? ((ma ? sb : sa) ? 0.012 : 0.08) : (!sa && !sb) ? 0.16 : (sa && sb) ? 0.05 : 0.06;
    buckets[al >= 0.15 ? 3 : al >= 0.07 ? 2 : al >= 0.04 ? 1 : 0].push(k);
  }
  buckets.forEach((list, bi) => {
    ctx.strokeStyle = `rgba(141,215,234,${Math.min(0.6, AL[bi] * (phone ? 1 : 1.7))})`; ctx.beginPath();     // a wide card spreads the lines: a little brighter
    for (const k of list) { const a = A[k], b = B[k]; ctx.moveTo(PX[a], PY[a]); ctx.lineTo(PX[b], PY[b]); }
    ctx.stroke();
  });

  const tB = performance.now();
  // 2. nodes: tiny blue-white points, brighter hubs with a restrained halo
  const order = Array.from({ length: N }, (_, i) => i).sort((a, b) => DEG[a] - DEG[b]);
  const spr = glowSprite();
  for (const i of order) {
    const d = DEG[i], r = 0.75 + 0.3 * Math.pow(d, 0.33), gr = sat(i) ? 2.6 : r * (d > 300 ? 7.5 : d > 60 ? 6 : 3.6);
    ctx.globalAlpha = sat(i) ? 0.55 : 1;
    ctx.drawImage(spr, PX[i] - gr, PY[i] - gr, 2 * gr, 2 * gr);
  }
  ctx.globalAlpha = 1;
  ctx.fillStyle = 'rgba(196,238,250,.9)';
  for (const i of order) if (sat(i)) ctx.fillRect(PX[i] - 0.5, PY[i] - 0.5, 1, 1);
  ctx.globalCompositeOperation = 'source-over';
  for (const i of order) {
    if (sat(i)) continue;
    const d = DEG[i], r = 0.5 + 0.24 * Math.pow(d, 0.33);
    ctx.fillStyle = d > 60 ? '#f4fdff' : 'rgba(216,248,255,.92)';
    ctx.beginPath(); ctx.arc(PX[i], PY[i], r, 0, 6.2832); ctx.fill();
  }

  const tC = performance.now();
  // 3. labels: small and muted, the hubs a shade brighter; collision-aware, never over the title bar or the foot line
  const font = '-apple-system, BlinkMacSystemFont, "SF Pro Text", Inter, system-ui, sans-serif';
  const tiers = phone ? [[60, 6.4, 'rgba(214,224,232,.82)'], [12, 4.9, 'rgba(165,177,189,.72)'], [3, 4.1, 'rgba(142,154,166,.58)']]
    : [[60, 9.5, 'rgba(214,224,232,.82)'], [12, 7, 'rgba(160,172,184,.66)'], [3, 5.6, 'rgba(138,150,162,.5)']];
  const cell = 24, grid = new Map(), cap = phone ? 260 : 520;
  let placed = 0;
  const hit = (x0, y0, x1, y1) => {
    for (let gx = Math.floor(x0 / cell); gx <= Math.floor(x1 / cell); gx++) for (let gy = Math.floor(y0 / cell); gy <= Math.floor(y1 / cell); gy++) {
      for (const b of grid.get(gx * 4096 + gy) || []) if (x0 < b[2] && x1 > b[0] && y0 < b[3] && y1 > b[1]) return true;
    }
    return false;
  };
  const put = (b) => { for (let gx = Math.floor(b[0] / cell); gx <= Math.floor(b[2] / cell); gx++) for (let gy = Math.floor(b[1] / cell); gy <= Math.floor(b[3] / cell); gy++) { const k = gx * 4096 + gy; (grid.get(k) || grid.set(k, []).get(k)).push(b); } };
  for (const i of order) if (!sat(i)) { const r = 2 + 0.3 * Math.pow(DEG[i], 0.33); put([PX[i] - r, PY[i] - r, PX[i] + r, PY[i] + r]); }   // keep labels off the hubs' cores
  const desc = order.slice().reverse();
  for (const [minD, size, color] of tiers) {
    ctx.font = `400 ${size}px ${font}`; ctx.fillStyle = color;
    const SAMPLE = 'Week 2026-W47 Day 2026-12-03 ATLAS long Lesson';
    const cw = ctx.measureText(SAMPLE).width / SAMPLE.length;                  // one measure per size: labels are short, an average is enough to keep them apart
    for (const i of desc) {
      if (placed >= cap) break;
      const d = DEG[i];
      if (d < minD || (minD === 3 ? d >= 12 : minD === 12 ? d >= 60 : false)) continue;
      const label = String(G.L[i]).slice(0, 34); if (!label) continue;
      const w = label.length * cw, x = PX[i] + size * 0.6, y = PY[i] + size * 0.35;
      const bx = [x - 1, y - size, x + w + 1, y + 2];
      if (bx[0] < 4 || bx[2] > W - 4 || bx[1] < padT - 6 || bx[3] > H - padB + 2) continue;
      if (hit(...bx)) continue;
      ctx.fillText(label, x, y); put(bx); placed++;
    }
  }
  PERF.labels = placed;
  const tD = performance.now();
  PERF.split = { setup: Math.round(tA - t0), links: Math.round(tB - tA), nodes: Math.round(tC - tB), labels: Math.round(tD - tC) };
  return { ms: tD - t0 };
}

let lastW = 0;
function paintUniverse(G) {
  const card = $('#dtHero'), cv = $('#dtGraph');
  const W = Math.round(card.clientWidth), H = Math.round(card.clientHeight);
  if (!W || !H || W === lastW) return;
  lastW = W;
  const r = drawUniverse(G, cv, W, H);
  if (!r) return;
  PERF.drawMs = Math.round(r.ms * 10) / 10; PERF.canvas = `${cv.width}x${cv.height}`;
  if (motion.get() === 'full' && !PERF.faded) { PERF.faded = 1; cv.classList.add('fresh'); }
}

function lit() {
  const cv = $('#dtGraph');
  if (!cv || !cv.width) return 0;
  try {
    const ctx = cv.getContext('2d'), px = ctx.getImageData(0, 0, cv.width, cv.height).data; let on = 0, tot = 0;
    for (let p = 0; p < px.length; p += 4 * 211) { tot++; if (px[p] + px[p + 1] + px[p + 2] > 60) on++; }
    return on / tot;
  } catch (e) { return -1; }
}

function heroText(G, db) {
  const links = G.M;
  D.graph = { notes: G.N, links, groups: (db && db.graph && db.graph.groups) || null, asof: G.asof };
  $('#dtHeroBig').textContent = `${fmt(G.N)} notes · ${fmt(links)} links`;
  $('#dtHeroSub').textContent = G.asof ? `as of ${G.asof}` : 'date missing';
  $('#dtHero').setAttribute('aria-label', `Knowledge Universe: ${fmt(G.N)} notes and ${fmt(links)} links. Open it full screen.`);
}

// ------------------------------------------------------------------------------------------------ start
async function start() {
  // perf: hand the Data Port pages (dp/dpshell.js mountTabbar) this page's own tab bar, so theirs needs no fetch
  try { const nav = document.querySelector('nav.tabbar'); if (nav) sessionStorage.setItem('dp.tabbar.v1', nav.outerHTML); } catch (e) { /* private mode */ }
  renderGroups();
  $('#dhMotion').prepend(motionControl());
  PERF.shellMs = Math.round(performance.now() - T0);
  const pDb = getJSON('databrain.json'), pKg = getJSON('kgraph.json'), pJ = getJSON('dp/data/journal.json');
  let db = null;
  try {
    const t = performance.now(); db = await pDb; PERF.dbMs = Math.round(performance.now() - t);
    renderStrip(db);
    const list = renderSources(db);
    renderUpdates(list); renderVault(db); renderFoot(db, list);
  } catch (err) {
    D.err = String(err);
    renderStrip(null);
    $('#dtCards').replaceChildren(h('p', { class: 'dh-wait', text: 'The data index did not load. Pull down to try again.' }));
    $('#dhHealthT').textContent = 'The source list did not load';
  }
  pJ.then(renderJournal, () => renderJournal(null));
  try {
    const t = performance.now(); const kg = await pKg; PERF.kgMs = Math.round(performance.now() - t);
    const tp = performance.now(); const G = graphOf(kg); PERF.prepMs = Math.round((performance.now() - tp) * 10) / 10;
    heroText(G, db);
    await frame();                                          // first paint of the page before the drawing work
    paintUniverse(G);
    let tm = 0;
    if (typeof ResizeObserver === 'function') new ResizeObserver(() => { clearTimeout(tm); tm = setTimeout(() => paintUniverse(G), 150); }).observe($('#dtHero'));
  } catch (err) {
    $('#dtHeroSub').textContent = 'The graph did not load. Tap to open it full screen.';
    D.err = D.err || String(err);
  }
  PERF.readyMs = Math.round(performance.now() - T0);
  const fcp = performance.getEntriesByName && performance.getEntriesByName('first-contentful-paint')[0];
  if (fcp) PERF.fcpMs = Math.round(fcp.startTime);
  D.ready = true;
}
start();
