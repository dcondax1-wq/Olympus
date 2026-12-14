// DATA tab (day-kgraph 2026-12-14): the Knowledge Graph as the hero (a compact, gently moving copy of graph.html drawn on a 2D canvas from
// the same kgraph.json; tap = the full graph) and a card per data source the site publishes, from databrain.json
// (tools/data_brain_build.py): real counts, the as-of date and its age, a link to the source's own page. No markup from data (DOM only).
// Test hook: window.DATAPAGE (ready, cards, graph, heroLit).
const $ = (s) => document.querySelector(s);
const RM = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
const fmt = (n) => (typeof n === 'number' ? n.toLocaleString('en-US') : String(n));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const NS = 'http://www.w3.org/2000/svg';

function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v; else if (k === 'text') el.textContent = v; else el.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) el.append(k.nodeType ? k : document.createTextNode(String(k)));
  return el;
}
const ICONS = {
  candles: 'M7 3.5v3M7 15.5v5M5 6.5h4v9H5zM17 3.5v5M17 15.5v5M15 8.5h4v7h-4z',
  layers: 'M12 4l8.5 4.5L12 13 3.5 8.5zM3.5 12.5 12 17l8.5-4.5M3.5 16.5 12 21l8.5-4.5',
  search: 'M11 4.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM16 16l4.5 4.5',
  flask: 'M9.5 3.5h5M10.5 3.5v6L5.6 18.2A1.5 1.5 0 0 0 6.9 20.5h10.2a1.5 1.5 0 0 0 1.3-2.3L13.5 9.5v-6M7.5 15h9',
  wave: 'M3 12h3l2-6 4 12 3-9 2 3h4',
  brain: 'M9 4.5a3 3 0 0 0-3 3 3 3 0 0 0-2 5.2A3 3 0 0 0 7 18a3 3 0 0 0 5 1.5V5.5a3 3 0 0 0-3-1zM15 4.5a3 3 0 0 1 3 3 3 3 0 0 1 2 5.2A3 3 0 0 1 17 18a3 3 0 0 1-5 1.5',
  spark: 'M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M18 6l-2.5 2.5M8.5 15.5 6 18',
  city: 'M3.5 20.5h17M5 20.5V9l5-3v14.5M10 20.5V4l6 3.5v13M16 20.5V11l3.5 2v7.5',
  book: 'M5 4.5h10.5a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17.5a3 3 0 0 1 3-3h10.5',
  check: 'M4 12.5l5 5 11-11',
  table: 'M4 5h16v14H4zM4 10h16M4 14.5h16M10 5v14',
  chev: 'M9 5l7 7-7 7',
};
function icon(name, cls) {
  const s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); if (cls) s.setAttribute('class', cls);
  const p = document.createElementNS(NS, 'path'); p.setAttribute('d', ICONS[name] || ICONS.spark); s.append(p);
  return s;
}

const D = { ready: false, cards: 0, graph: null, heroLit: 0, err: '' };
window.DATAPAGE = { ready: () => D.ready, cards: () => D.cards, graph: () => D.graph, heroLit: () => D.heroLit, error: () => D.err };

async function getJSON(u) {
  const r = await fetch(u, { cache: 'no-cache' });
  if (!r.ok) throw new Error(u + ': ' + r.status);
  return r.json();
}

// ------------------------------------------------------------------------------------------------ age of a date, in plain words
function ageDays(iso) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(iso || '')) return null;
  const [y, m, d] = iso.split('-').map(Number), now = new Date();
  return Math.round((Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) - Date.UTC(y, m - 1, d)) / 864e5);
}
function ageWords(n) { return n == null ? '' : n <= 0 ? 'today' : n === 1 ? 'yesterday' : n + ' days ago'; }

// ------------------------------------------------------------------------------------------------ the source cards
function card(c) {
  const age = ageDays(c.asof);
  const fresh = age == null ? 'none' : age <= 2 ? 'fresh' : age <= 10 ? 'aging' : 'old';
  const big = Array.isArray(c.big) ? c.big : [c.big, ''];
  const stats = h('dl', { class: 'dt-stats' }, (c.stats || []).filter((s) => s[1] !== '' && s[1] != null).map(([k, v]) => h('div', {}, h('dt', { text: k }), h('dd', { class: 'tnum', text: String(v) }))));
  const when = c.asof ? `${c.asof_kind || 'as of'} ${c.asof} · ${ageWords(age)}` : 'no date in the file: changes with each site build';
  return h('a', { class: `dt-card st-${c.state || 'ok'}`, href: c.href, 'data-id': c.id },
    h('span', { class: 'dt-card-head' },
      h('span', { class: 'dt-ic' }, icon(c.icon)),
      h('span', { class: 'dt-card-title' }, h('strong', { text: c.title }), h('span', { class: 'dt-what', text: c.what })),
      icon('chev', 'dt-chev')),
    h('span', { class: 'dt-big' }, h('b', { class: 'tnum', text: fmt(big[0]) }), h('span', { text: big[1] })),
    stats,
    c.line ? h('span', { class: 'dt-line', text: c.line }) : null,
    h('span', { class: 'dt-card-foot' },
      h('span', { class: `dt-age a-${fresh}`, text: when }),
      h('span', { class: 'dt-src', text: (c.src || []).join(' + ') })));
}
function renderCards(db) {
  const box = $('#dtCards'); box.replaceChildren();
  for (const c of db.cards || []) {
    box.append(card(c));
  }
  D.cards = (db.cards || []).length;
  $('#dtSrcN').textContent = `${D.cards} sources · tap one to open it`;
  const g = db.graph || {};
  const newest = (db.cards || []).map((c) => c.asof || '').concat(g.asof || '').sort().pop();
  $('#dtLead').textContent = `Everything Olympus knows, in one place: ${fmt(g.notes || 0)} notes in the brain and ${D.cards} data sources. Newest data: ${newest || 'unknown'}.`;
  if (db.missing && db.missing.length) $('#dtFoot').textContent += ` Not published here, so left out: ${db.missing.length}.`;
}

// ------------------------------------------------------------------------------------------------ the hero: the graph, drawn once
function drawHero(kg) {
  const cv = $('#dtGraph'), box = $('#dtHero').getBoundingClientRect();
  const W = Math.max(1, Math.round(box.width)), H = Math.max(1, Math.round(box.height)), dpr = Math.min(window.devicePixelRatio || 1, 2.5);
  cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.width = W + 'px'; cv.style.height = H + 'px';
  const ctx = cv.getContext('2d'); if (!ctx) return;
  const n = kg.n, e = kg.e, N = n.length, E = e.length / 2;
  const deg = n.map((r) => r[3]), hubG = kg.g.findIndex((g) => g[0] === 'hub');
  const sat = (i) => deg[i] < 12 && n[i][2] !== hubG, mega = (i) => deg[i] > 300;
  // fit: the wide layout, a little wider to fill the card, the strays at the rim allowed to touch it
  const xs = n.map((r) => r[4]).sort((a, b) => a - b), ys = n.map((r) => r[5]).sort((a, b) => a - b), c = Math.floor(N * 0.01);
  const x0 = xs[c], x1 = xs[N - 1 - c], y0 = ys[c], y1 = ys[N - 1 - c];
  const padX = 16, padT = 62, padB = 82, aw = W - 2 * padX, ah = H - padT - padB;
  const kx = clamp((aw / ah) / ((x1 - x0) / (y1 - y0)), 1, 1.35);
  const sx = aw / ((x1 - x0) * kx), sy = ah / (y1 - y0), s = Math.min(Math.sqrt(sx * sy), 1.6 * Math.min(sx, sy));   // between contain and cover: a wide card is filled, the rim may crop
  const ox = W / 2 - ((x0 + x1) / 2) * kx * s, oy = padT + ah / 2 - ((y0 + y1) / 2) * s;
  const X = (i) => n[i][4] * kx * s + ox, Y = (i) => n[i][5] * s + oy;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'lighter'; ctx.lineWidth = 0.6;
  const buckets = [[], [], [], []], AL = [0.02, 0.055, 0.13, 0.3];
  for (let k = 0; k < E; k++) {
    const a = e[2 * k], b = e[2 * k + 1], ma = mega(a), mb = mega(b), sa = sat(a), sb = sat(b);
    const al = ma && mb ? 0.5 : (ma || mb) ? ((ma ? sb : sa) ? 0.016 : 0.13) : (!sa && !sb) ? 0.4 : (sa && sb) ? 0.05 : 0.1;
    buckets[al >= 0.3 ? 3 : al >= 0.1 ? 2 : al >= 0.04 ? 1 : 0].push(k);
  }
  buckets.forEach((list, bi) => {
    ctx.strokeStyle = `rgba(143,214,237,${AL[bi]})`; ctx.beginPath();
    for (const k of list) { const a = e[2 * k], b = e[2 * k + 1]; ctx.moveTo(X(a), Y(a)); ctx.lineTo(X(b), Y(b)); }
    ctx.stroke();
  });
  const order = Array.from({ length: N }, (_, i) => i).sort((a, b) => deg[a] - deg[b]);
  for (const i of order) {
    const x = X(i), y = Y(i);
    if (sat(i)) { ctx.fillStyle = 'rgba(150,215,236,.5)'; ctx.fillRect(x - 0.6, y - 0.6, 1.2, 1.2); continue; }
    const r = 0.8 + 0.3 * Math.pow(deg[i], 0.32), gr = r * (deg[i] > 60 ? 4.2 : 2.4);
    const g = ctx.createRadialGradient(x, y, 0, x, y, gr);
    g.addColorStop(0, 'rgba(236,250,255,.95)'); g.addColorStop(r / gr, 'rgba(170,228,245,.4)'); g.addColorStop(1, 'rgba(120,200,235,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, gr, 0, 6.2832); ctx.fill();
  }
  // a few hub names, tiny and grey like the full graph's
  ctx.globalCompositeOperation = 'source-over';
  ctx.font = '400 9px -apple-system, BlinkMacSystemFont, "SF Pro Text", Inter, system-ui, sans-serif'; ctx.fillStyle = '#9aa3ad';
  const placed = [];
  for (const i of order.slice().reverse().slice(0, 40)) {
    if (W < 600 || placed.length >= 14) break;                                      // a phone card is too small for names
    const label = n[i][1] || n[i][0], x = X(i) + 5, y = Y(i) + 3, w = ctx.measureText(label).width;
    if (x + w > W - 6 || y < padT || y > H - padB + 8) continue;
    if (placed.some((p) => x < p[2] + 6 && x + w > p[0] - 6 && Math.abs(y - p[1]) < 12)) continue;
    ctx.fillText(label, x, y); placed.push([x, y, x + w]);
  }
  // test hook: how much of the card lit up
  try {
    const px = ctx.getImageData(0, 0, cv.width, cv.height).data; let lit = 0, tot = 0;
    for (let p = 0; p < px.length; p += 4 * 211) { tot++; if (px[p] + px[p + 1] + px[p + 2] > 60) lit++; }
    D.heroLit = lit / tot;
  } catch (err) { D.heroLit = -1; }
}
function heroText(kg) {
  const N = kg.n.length, E = kg.e.length / 2;
  D.graph = { notes: N, links: E, groups: kg.g.length, asof: kg.asof || '' };
  $('#dtHeroBig').textContent = `${fmt(N)} notes · ${fmt(E)} links`;
  $('#dtHeroSub').textContent = `The ZEUS Brain vault: every trade, day, week, idea and lesson, linked${kg.asof ? '. Data up to ' + kg.asof : ''}.`;
  const ul = $('#dtGroups'); ul.replaceChildren();
  for (const [, label, count] of kg.g.slice().sort((a, b) => b[2] - a[2]).slice(0, 8)) ul.append(h('li', {}, h('b', { class: 'tnum', text: fmt(count) }), ' ' + label));
}

// ------------------------------------------------------------------------------------------------ start
async function start() {
  const [db, kg] = await Promise.allSettled([getJSON('databrain.json'), getJSON('kgraph.json')]);
  if (db.status === 'fulfilled') renderCards(db.value);
  else { $('#dtCards').replaceChildren(h('p', { class: 'dt-wait muted', text: 'The data index did not load. Pull down to try again.' })); D.err = String(db.reason); }
  if (kg.status === 'fulfilled') {
    heroText(kg.value);
    const draw = () => drawHero(kg.value);
    draw();
    let t = 0;
    new ResizeObserver(() => { clearTimeout(t); t = setTimeout(draw, 120); }).observe($('#dtHero'));
    if (!RM.matches) $('#dtHero').classList.add('drift');
  } else { $('#dtHeroSub').textContent = 'The graph did not load. Tap to open it full screen.'; D.err = D.err || String(kg.reason); }
  D.ready = true;
}
start();
