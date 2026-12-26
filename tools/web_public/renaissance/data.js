// DATA, the home screen (h-data 2026-12-25; docs/HOME_WAVE_1225.md). Top to bottom: the Data film's field of threads, alive (data-field.js:
// nq/threads.json, the newest NQ session in front; drag = walk back through the days), one next thing, what changed since the last look on this
// phone (data-facts.js), before the bell, NQ in numbers, the hubs with one live fact each, the Knowledge Graph (a compact copy of graph.html
// from the same kgraph.json) and a card per data source (databrain.json, tools/data_brain_build.py). No markup from data (DOM only).
// Test hook: window.DATAPAGE (ready, cards, graph, heroLit, field, walk).
import { field } from './data-field.js?v=3';
import { dayWords, nextThing, hubFacts, snapshot, sessionBefore, changes, numberRows, nice } from './data-facts.js?v=3';
const $ = (s) => document.querySelector(s);
const RM = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
const fmt = (n) => (typeof n === 'number' ? n.toLocaleString('en-US') : String(n));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const NS = 'http://www.w3.org/2000/svg';
const HUD = window.HUD || null;                                                     // hud.js (classic, deferred, runs first); the page works without it
const still = () => (HUD ? HUD.still() : RM.matches);
const VIO = '#b98cff';   // the graph's light: the page's own violet (one accent on this page)

function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v; else if (k === 'text') el.textContent = v; else el.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) el.append(k.nodeType ? k : document.createTextNode(String(k)));
  return el;
}
const ICONS = { chev: 'M9 5l7 7-7 7' };                                            // the HUD panels carry no icons, only the open chevron
function icon(name, cls) {
  const s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); if (cls) s.setAttribute('class', cls);
  const p = document.createElementNS(NS, 'path'); p.setAttribute('d', ICONS[name] || ICONS.chev); s.append(p);
  return s;
}

const D = { ready: false, cards: 0, graph: null, heroLit: 0, err: '' };
window.DATAPAGE = { ready: () => D.ready, cards: () => D.cards, graph: () => D.graph, heroLit: () => D.heroLit, error: () => D.err, field: () => D.field, walk: (k) => walk(k) };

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
const FRESH = { fresh: ['Fresh', 'is-green'], aging: ['Aging', 'is-ghost'], old: ['Older', 'is-ghost'], none: ['No date', 'is-ghost'] };
function freshOf(c) { const age = ageDays(c.asof); return [age, age == null ? 'none' : age <= 2 ? 'fresh' : age <= 10 ? 'aging' : 'old']; }
function card(c, i) {
  const [age, fresh] = freshOf(c);
  const big = Array.isArray(c.big) ? c.big : [c.big, ''];
  const stats = h('dl', { class: 'dt-stats' }, (c.stats || []).filter((s) => s[1] !== '' && s[1] != null).map(([k, v]) => h('div', {}, h('dt', { text: k }), h('dd', { class: 'tnum', text: String(v) }))));
  const when = c.asof ? `${c.asof_kind || 'as of'} ${c.asof} · ${ageWords(age)}` : 'no date in the file: changes with each site build';
    return h('a', { class: `dt-card st-${c.state || 'ok'}`, href: c.href, 'data-id': c.id },
    h('span', { class: 'dt-card-head' },
      h('span', { class: 'hud-label' }, h('strong', { text: c.title })),
      h('span', { class: `hud-chip ${FRESH[fresh][1]}`, text: FRESH[fresh][0] }),
      icon('chev', 'dt-chev')),
    h('span', { class: 'dt-what', text: c.what }),
    h('span', { class: 'dt-big' }, h('b', { class: 'tnum', 'data-hud-roll': true, text: fmt(big[0]) }), h('span', { text: big[1] })),
    stats,
    c.line ? h('span', { class: 'dt-line hud-log', text: c.line }) : null,
    h('span', { class: 'dt-card-foot' },
      h('span', { class: `dt-age a-${fresh}`, text: when }),
      h('span', { class: 'dt-src', text: (c.src || []).join(' + ') })));
}
// the age of every source as one tick each (taller = older, capped at 30 days), coloured by the same freshness rule as the chips
function freshTicks(cards) {
  const box = $('#dtFresh'); box.replaceChildren();
  if (!cards.length) return;
  const n = { fresh: 0, aging: 0, old: 0, none: 0 }, ticks = h('span', { class: 'hud-ticks', role: 'img' });
  const words = [];
  cards.forEach((c, i) => {
    const [age, fresh] = freshOf(c); n[fresh]++;
    const t = h('i', { class: fresh === 'fresh' ? 'is-ok' : fresh === 'aging' ? 'is-mid' : fresh === 'old' ? 'is-bad' : '' });
    t.style.setProperty('--h', age == null ? 0.1 : clamp(age / 30, 0.1, 1).toFixed(3)); t.style.setProperty('--i', i);
    ticks.append(t); words.push(`${c.title} ${age == null ? 'no date' : ageWords(age)}`);
  });
  ticks.setAttribute('aria-label', 'Age of each source: ' + words.join(', '));
  const legend = [[n.fresh, 'fresh'], [n.aging, 'aging'], [n.old, 'older'], [n.none, 'no date']].filter((x) => x[0]).map((x) => `${x[0]} ${x[1]}`).join(' · ');
  box.append(h('span', { class: 'hud-label' }, h('b', { text: 'Age / source' }), h('br'), legend), ticks);
}
function renderCards(db) {
  const box = $('#dtCards'); box.replaceChildren();
  (db.cards || []).forEach((c, i) => box.append(card(c, i)));
  D.cards = (db.cards || []).length;
  $('#dtSrcN').textContent = `${D.cards} sources, ${(db.cards || []).filter((c) => { const a = ageDays(c.asof); return a != null && a < 7; }).length} updated this week`;
  freshTicks(db.cards || []);
  const g = db.graph || {};
  D.newest = (db.cards || []).map((c) => c.asof || '').concat(g.asof || '').sort().pop() || '';
  $('#dtLead').textContent = `Everything Olympus knows, in one place: ${fmt(g.notes || 0)} notes in the brain and ${D.cards} data sources. Newest data: ${D.newest || 'unknown'}.`;
  if (db.missing && db.missing.length) $('#dtFoot').textContent += ` Not published here, so left out: ${db.missing.length}.`;
}

// ------------------------------------------------------------------------------------------------ the hero: the graph, in the page's violet
// Geometry once per size; the links draw on from the centre out (lines draw on, once), then the nodes; reduced motion: drawn at once.
function heroGeom(kg, W, H) {
  const n = kg.n, e = kg.e, N = n.length, E = e.length / 2;
  const deg = n.map((r) => r[3]), hubG = kg.g.findIndex((g) => g[0] === 'hub');
  const sat = (i) => deg[i] < 12 && n[i][2] !== hubG, mega = (i) => deg[i] > 300;
  const xs = n.map((r) => r[4]).sort((a, b) => a - b), ys = n.map((r) => r[5]).sort((a, b) => a - b), c = Math.floor(N * 0.01);
  const x0 = xs[c], x1 = xs[N - 1 - c], y0 = ys[c], y1 = ys[N - 1 - c];
  const padX = 14, padT = 16, padB = 14, aw = W - 2 * padX, ah = H - padT - padB;
  const kx = clamp((aw / ah) / ((x1 - x0) / (y1 - y0)), 1, 1.35);
  const sx = aw / ((x1 - x0) * kx), sy = ah / (y1 - y0), s = Math.min(Math.sqrt(sx * sy), 1.6 * Math.min(sx, sy));
  const ox = W / 2 - ((x0 + x1) / 2) * kx * s, oy = padT + ah / 2 - ((y0 + y1) / 2) * s;
  const X = new Float32Array(N), Y = new Float32Array(N);
  for (let i = 0; i < N; i++) { X[i] = n[i][4] * kx * s + ox; Y[i] = n[i][5] * s + oy; }
  const cx = W / 2, cy = H / 2, AL = [0.018, 0.045, 0.11, 0.24];
  const edges = Array.from({ length: E }, (_, k) => k).map((k) => {
    const a = e[2 * k], b = e[2 * k + 1], ma = mega(a), mb = mega(b), sa = sat(a), sb = sat(b);
    const al = ma && mb ? 0.5 : (ma || mb) ? ((ma ? sb : sa) ? 0.016 : 0.13) : (!sa && !sb) ? 0.4 : (sa && sb) ? 0.05 : 0.1;
    return [a, b, al >= 0.3 ? 3 : al >= 0.1 ? 2 : al >= 0.04 ? 1 : 0, Math.hypot((X[a] + X[b]) / 2 - cx, (Y[a] + Y[b]) / 2 - cy)];
  }).sort((p, q) => p[3] - q[3]);
  const order = Array.from({ length: N }, (_, i) => i).sort((a, b) => deg[a] - deg[b]);
  return { n, deg, sat, X, Y, edges, order, AL, W, H };
}
function paintEdges(ctx, G, from, to) {
  const B = [[], [], [], []];
  for (let k = from; k < to; k++) B[G.edges[k][2]].push(G.edges[k]);
  B.forEach((list, bi) => {
    if (!list.length) return;
    ctx.strokeStyle = `rgba(168,110,255,${G.AL[bi]})`; ctx.beginPath();
    for (const [a, b] of list) { ctx.moveTo(G.X[a], G.Y[a]); ctx.lineTo(G.X[b], G.Y[b]); }
    ctx.stroke();
  });
}
function paintNodes(ctx, G, from, to) {
  for (let j = from; j < to; j++) {
    const i = G.order[j], x = G.X[i], y = G.Y[i];
    if (G.sat(i)) { ctx.fillStyle = 'rgba(190,150,255,.6)'; ctx.fillRect(x - 0.6, y - 0.6, 1.2, 1.2); continue; }
    const r = 0.8 + 0.3 * Math.pow(G.deg[i], 0.32), gr = r * (G.deg[i] > 60 ? 4.4 : 2.5);
    const g = ctx.createRadialGradient(x, y, 0, x, y, gr);
    g.addColorStop(0, 'rgba(248,244,255,1)'); g.addColorStop(r / gr, 'rgba(168,110,255,.55)'); g.addColorStop(1, 'rgba(168,110,255,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, gr, 0, 6.2832); ctx.fill();
  }
}
// the biggest hubs carry their name, in words he can read (13 px)
function paintTags(ctx, G) {
  ctx.globalCompositeOperation = 'source-over';
  ctx.font = '500 13px -apple-system, "SF Pro Text", Inter, system-ui, sans-serif'; ctx.textBaseline = 'middle';
  const placed = [], max = G.W < 600 ? 3 : 8;
  for (const i of G.order.slice().reverse().slice(0, 40)) {
    if (placed.length >= max) break;
    const label = String(G.n[i][1] || G.n[i][0]).slice(0, 26), w = ctx.measureText(label).width, x = G.X[i] - w / 2, y = G.Y[i] - 18;
    if (x + w > G.W - 14 || x < 14 || y < 12 || y > G.H * .6 || placed.some((p) => x < p[0] + p[2] + 10 && x + w + 10 > p[0] && Math.abs(y - p[1]) < 24)) continue;
    ctx.lineWidth = 5; ctx.lineJoin = 'round'; ctx.strokeStyle = 'rgba(0,0,0,.82)'; ctx.strokeText(label, x, y); ctx.fillStyle = '#F5F7FB'; ctx.fillText(label, x, y);
    placed.push([x, y, w]);
  }
}
let heroStop = null;
function drawHero(kg, animate) {
  const cv = $('#dtGraph'), box = cv.parentElement.getBoundingClientRect();
  const W = Math.max(1, Math.round(box.width)), H = Math.max(1, Math.round(box.height)), dpr = HUD ? HUD.dpr() : Math.min(window.devicePixelRatio || 1, 2);
  cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.width = W + 'px'; cv.style.height = H + 'px';
  const ctx = cv.getContext('2d'); if (!ctx) return Promise.resolve();
  const G = heroGeom(kg, W, H), E = G.edges.length, N = G.order.length;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'lighter'; ctx.lineWidth = 0.6;
  D.geom = G;
  if (heroStop) { heroStop(); heroStop = null; }
  return new Promise((done) => {
    let e0 = 0, n0 = 0;
    const step = (k) => {                                                            // links over the first 70 %, then the nodes
      const e1 = Math.round(E * clamp(k / 0.7, 0, 1)), n1 = Math.round(N * clamp((k - 0.55) / 0.45, 0, 1));
      ctx.globalCompositeOperation = 'lighter'; ctx.lineWidth = 0.6;
      if (e1 > e0) { paintEdges(ctx, G, e0, e1); e0 = e1; }
      if (n1 > n0) { paintNodes(ctx, G, n0, n1); n0 = n1; }
      if (k >= 1) { paintTags(ctx, G); lit(ctx, cv); }
    };
    if (!animate || !HUD) { step(1); done(); return; }
    heroStop = HUD.tween(1100, step, done);
  });
}
function lit(ctx, cv) {                                                              // test hook: how much of the card lit up
  try {
    const px = ctx.getImageData(0, 0, cv.width, cv.height).data; let n = 0, tot = 0;
    for (let p = 0; p < px.length; p += 4 * 211) { tot++; if (px[p] + px[p + 1] + px[p + 2] > 60) n++; }
    D.heroLit = n / tot;
  } catch (err) { D.heroLit = -1; }
}
function num(value, unit, accent) {
  return h('span', { class: 'hud-num' + (accent ? ' is-accent' : '') }, h('b', { class: 'tnum', 'data-hud-roll': typeof value === 'number' ? true : null, text: typeof value === 'number' ? fmt(value) : value }), h('small', { text: unit }));
}
function heroText(kg) {
  const N = kg.n.length, E = kg.e.length / 2; $('#dtGraphN').textContent = `${fmt(N)} notes, ${fmt(E)} links`;
  D.graph = { notes: N, links: E, groups: kg.g.length, asof: kg.asof || '' };
  $('#dtHeroSub').textContent = `The ZEUS Brain vault: every trade, day, week, idea and lesson, linked${kg.asof ? '. Data up to ' + (/^\d{4}-\d{2}-\d{2}$/.test(kg.asof) ? nice(kg.asof) : kg.asof) : ''}.`;
  // 02: every group as a green bar meter (count / the biggest group)
  const groups = kg.g.slice().sort((a, b) => b[2] - a[2]), top = groups.length ? groups[0][2] : 1;
  const ul = $('#dtGroups'); ul.replaceChildren();
  groups.forEach(([, label, count], i) => {
    const bar = h('i'); bar.style.setProperty('--v', (count / top).toFixed(4)); bar.style.setProperty('--i', i);
    ul.append(h('li', { class: 'hud-meter' }, h('span', { class: 'hud-meter-k', text: label }), h('span', { class: 'hud-meter-bar', 'aria-hidden': 'true' }, bar), h('b', { class: 'tnum', text: fmt(count) })));
  });
  $('#dtHoldN').textContent = `The graph in ${groups.length} groups`;
  // links per note, in vault order, as a waveform: the most-linked note of each slice
  const deg = kg.n.map((r) => r[3]), bins = 120, vals = [];
  for (let b = 0; b < bins; b++) { let m = 0; for (let i = Math.floor(b * N / bins); i < Math.floor((b + 1) * N / bins); i++) m = Math.max(m, deg[i]); vals.push(Math.log1p(m)); }
  $('#dtSparkMax').textContent = `max ${fmt(Math.max(0, ...deg))}`;
  const fold = $('#dtHold'), spark = () => { if (HUD && fold.open) { fold.removeEventListener('toggle', spark); HUD.spark($('#dtSpark'), vals, { color: VIO, mirror: true }); } };   // drawn when the fold opens: closed, it has no size
  fold.addEventListener('toggle', spark); spark();
}
// the numerals row: notes (the accent) / links / sources / newest date, all from the two files
function heroNums() {
  const g = D.graph || {}, box = $('#dtHeroBig'); box.replaceChildren();
  const nd = /^\d{4}-\d{2}-\d{2}$/.test(D.newest || '');
  box.append(num(g.notes || 0, 'notes', true), num(g.links || 0, 'links'), num(D.cards || 0, 'sources'),
    num(nd ? nice(D.newest).slice(4) : '—', 'newest'));
  box.setAttribute('aria-label', `${fmt(g.notes || 0)} notes, ${fmt(g.links || 0)} links, ${D.cards || 0} sources, newest data ${D.newest || 'unknown'}`);
}

// ------------------------------------------------------------------------------------------------ start
async function start() {
  const [db] = await Promise.allSettled([getJSON('databrain.json')]);
  if (db.status === 'fulfilled') renderCards(db.value);
  else { $('#dtCards').replaceChildren(h('p', { class: 'dt-wait hs-quiet', text: 'The data index did not load. Pull down to try again.' })); D.err = String(db.reason); }
  heroNums(); if (HUD) HUD.observe(document); D.ready = true;
  await graphWanted(); await graph();
}
/** the graph's 245 KB are read when he gets near its room or opens Sources, never on the way in (12-26: this page opens in under 2 s) */
function graphWanted() {
  return new Promise((go) => {
    const fold = $('#dtHold'); if (fold.open) return go(); fold.addEventListener('toggle', () => go(), { once: true });
    if (!('IntersectionObserver' in window)) return go();
    const eye = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { eye.disconnect(); go(); } }, { rootMargin: '400px' }); eye.observe($('#dtHero'));
  });
}
async function graph() {
  const [kg] = await Promise.allSettled([getJSON('kgraph.json')]), hero = $('#dtHero');
  if (kg.status === 'fulfilled') {
    heroText(kg.value);
    heroNums();
    if (HUD) HUD.observe(document);
    await drawHero(kg.value, !still());
    let t = 0, w0 = Math.round($('#dtGraph').parentElement.getBoundingClientRect().width);
    new ResizeObserver(() => {
      const w = Math.round($('#dtGraph').parentElement.getBoundingClientRect().width);
      if (w === w0) return; w0 = w;
      clearTimeout(t); t = setTimeout(() => drawHero(kg.value, false), 120);
    }).observe(hero);
    if (!still()) pulses(hero);
  } else {
    heroNums();
    if (HUD) HUD.observe(document);
    $('#dtHeroSub').textContent = 'The graph did not load. Tap to open it full screen.'; D.err = D.err || String(kg.reason);
  }
  // ONE moving thing here: the light travelling along the graph's real links (pulses)
}
/* THE SIGNATURE (t-dataroom 12-25): light runs along the graph's own links, from a note to the hub it feeds, newest notes first. Drawn on a
   second canvas over the finished graph: 26 small streaks a frame, asleep off screen, none with reduced motion. */
function pulses(hero) {
  const cv = $('#dtPulse'), P = window.OlyPerf; if (!cv || !P || !P.raf || !D.geom) return;
  const ctx = cv.getContext('2d'), run = [], N = 26; let G = null, links = [], at = 0;
  const setup = () => {
    G = D.geom; const base = $('#dtGraph'); cv.width = base.width; cv.height = base.height; cv.style.width = base.style.width; cv.style.height = base.style.height;
    const day = (i) => String(G.n[i][7] || '');
    links = G.edges.filter(([a, b]) => Math.max(G.deg[a], G.deg[b]) > 40 && Math.hypot(G.X[a] - G.X[b], G.Y[a] - G.Y[b]) > 26)
      .map(([a, b]) => (G.deg[a] < G.deg[b] ? [a, b] : [b, a])).sort((p, q) => (day(p[0]) < day(q[0]) ? 1 : -1)).slice(0, 400);
    run.length = 0; at = 0;
    for (let k = 0; k < N && links.length; k++) run.push({ l: links[(at++ * 7) % links.length], k: -k / N * 1.6 });
  };
  setup();
  P.raf((t, dt) => {
    if (G !== D.geom) setup();
    const s = cv.width / G.W, step = Math.min(dt, 50) / 1000;
    ctx.setTransform(s, 0, 0, s, 0, 0); ctx.clearRect(0, 0, G.W, G.H); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round';
    for (const r of run) {
      const [a, b] = r.l, len = Math.hypot(G.X[b] - G.X[a], G.Y[b] - G.Y[a]); r.k += step * 70 / Math.max(60, len);
      if (r.k > 1.25) { r.l = links[(at++ * 7) % links.length]; r.k = 0; continue; }
      if (r.k <= 0) continue;
      const h1 = Math.min(1, r.k), h0 = Math.max(0, r.k - 0.25), X = (k) => G.X[a] + (G.X[b] - G.X[a]) * k, Y = (k) => G.Y[a] + (G.Y[b] - G.Y[a]) * k;
      const al = Math.min(1, r.k * 5) * (1 - Math.max(0, r.k - 1) * 4), g = ctx.createLinearGradient(X(h0), Y(h0), X(h1) + 0.01, Y(h1));
      g.addColorStop(0, 'rgba(168,110,255,0)'); g.addColorStop(1, `rgba(240,230,255,${(0.95 * al).toFixed(3)})`);
      ctx.strokeStyle = g; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(X(h0), Y(h0)); ctx.lineTo(X(h1), Y(h1)); ctx.stroke();
      ctx.fillStyle = `rgba(255,255,255,${(0.9 * al).toFixed(3)})`; ctx.beginPath(); ctx.arc(X(h1), Y(h1), 1.5, 0, 6.2832); ctx.fill();
    }
  }, { el: hero });
}
/* THE HERO: the field and the words under it. The words are NQ today (first sentence big, the rest under it) until he walks to another day. */
const file = {}, get = (u) => file[u] || (file[u] = getJSON(u).catch(() => null));
const etNow = () => (window.MarketDay ? MarketDay.et(Date.now() / 1000) : { day: etDay(), min: 0 });
let walk = () => {};
async function hero() {
  const view = $('#dtView'), sec = $('#dtNow'), say = $('#dtSay'), HSK = window.HS;
  if (HSK) HSK.view(view, { still: 'assets/hs-data-still.webp' });
  const data = await get('../nq/threads.json');
  if (!data || !data.days || !data.days.length) return;
  const days = data.days, N = days.length, newest = days[N - 1], tag = $('#dtDayTag'), back = $('#dtNewest'), hint = $('#dtHint');
  const cv = h('canvas', { 'aria-hidden': 'true' }); view.append(cv);
  let at = 0;
  // the newest thread runs just above the words, whatever their height
  const F = await field(cv, data, { base: () => say.offsetTop - 6, still: still() });
  if (F) requestAnimationFrame(() => cv.classList.add('is-on')); else cv.remove();
  D.field = { days: N, newest: newest.d, gl: !!F, at: () => (F ? F.at() : at), y: (k, x) => (F ? F.y(k, x) : null), draws: () => (F ? F.draws() : 0) };
  let used = false; try { used = localStorage.getItem('dt.walked') === '1'; } catch (e) { /* private mode */ }
  hint.hidden = used || !F;
  view.setAttribute('aria-valuemax', N - 1);
  const words = (k) => {
    const s = days[N - 1 - k], w = dayWords(s, k), on = k > 0 || sec.dataset.mode === 'day';
    tag.textContent = on ? w.ago : `Newest on file: ${nice(s.d)}`; view.setAttribute('aria-valuenow', k); view.setAttribute('aria-valuetext', `${w.k}. ${w.line} ${w.sub}`);
    if (on) { $('#dtDayK').textContent = w.k; $('#dtDayL').textContent = w.line; $('#dtDayN').textContent = w.sub; }
  };
  const mode = (m) => { if (sec.dataset.mode === m) return; sec.dataset.mode = m; back.hidden = m === 'now'; };
  walk = (k, now) => {
    k = clamp(Math.round(k), 0, N - 1); at = k; mode(now ? 'now' : 'day'); words(k); if (F) F.go(k);
    hint.hidden = true; if (!used) { used = true; try { localStorage.setItem('dt.walked', '1'); } catch (e) { /* private mode */ } }
  };
  words(0);
  back.addEventListener('click', () => walk(0, true));
  // sideways = through the days (right = back in time, 13 px a day, so one day can be picked); up and down still scrolls the page; a tap = that thread
  let p = null;
  view.addEventListener('pointerdown', (e) => { if (e.button) return; p = { id: e.pointerId, x: e.clientX, y: e.clientY, k: at, go: false }; });
  view.addEventListener('pointermove', (e) => {
    if (!p || e.pointerId !== p.id) return; const dx = e.clientX - p.x;
    if (!p.go && Math.abs(dx) > 7 && Math.abs(dx) > Math.abs(e.clientY - p.y)) { p.go = true; p.x = e.clientX; try { view.setPointerCapture(p.id); } catch (x) { /* */ } return; }
    if (p.go) { const k = clamp(Math.round(p.k + dx / 13), 0, N - 1); if (k !== at || sec.dataset.mode === 'now') walk(k); }
  });
  const up = (e) => {
    if (!p || e.pointerId !== p.id) return; const q = p; p = null;
    if (q.go || e.type === 'pointercancel' || Math.hypot(e.clientX - q.x, e.clientY - q.y) > 8 || !F) return;
    const r = view.getBoundingClientRect(), k = F.pick(e.clientX - r.left, e.clientY - r.top); if (k >= 0) walk(k);
  };
  view.addEventListener('pointerup', up); view.addEventListener('pointercancel', up);
  view.addEventListener('keydown', (e) => {
    const d = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -10, PageUp: 10 }[e.key];
    if (d) { e.preventDefault(); walk(at + d); } else if (e.key === 'Home' || e.key === 'Escape') { e.preventDefault(); walk(0, true); } else if (e.key === 'End') { e.preventDefault(); walk(N - 1); }
  });
  // straight from the film: the field stands where the film's last picture had it, and the camera comes home once the film is gone
  if (F && HSK && !still() && HSK.held() && document.getElementById('dtIntro')) {
    const show = () => { delete sec.dataset.film; }, go = () => { if (HSK.held()) setTimeout(go, 40); else { F.land(show); setTimeout(show, 2500); } };      // the words wait until the threads are out of their way
    sec.dataset.film = '1'; F.asFilm(); go();
  }
  // once per app open the field glides in from two weeks back and settles on the newest day (the film's own last move)
  else if (F && HSK && !still()) HSK.once('data-field', () => { F.jump(12); const go = () => { if (HSK.held()) { setTimeout(go, 120); return; } if (at === 0) F.go(0); }; go(); });
}
async function nowLine() {
  const M = window.MarketDay, sec = $('#dtNow'); if (!sec) return;
  const [brief, plan, news, events, grade] = await Promise.all(['../nq/brief.json', '../nq/hubs/dayplan.json', '../nq/news_week.json', '../nq/hubs/events.json', '../nq/hubs/today_grade.json'].map(get));
  if (!M) { $('#dtNowL').textContent = 'The NQ read did not load. Pull down to try again.'; return; }
  const draw = () => {
    const v = M.verdict({ brief, plan, news }, Date.now() / 1000), cut = /^(.+?[.:])\s+(.+)$/.exec(v.line), rest = cut ? cut[2] : '';
    sec.dataset.state = v.state; $('#dtNowK').textContent = v.kicker.replace(/^.*· /, ''); $('#dtNowL').textContent = cut ? cut[1].replace(/:$/, '') : v.line;
    $('#dtNowN').textContent = rest ? rest.charAt(0).toUpperCase() + rest.slice(1) : v.note;
    $('#dtFactsN').textContent = (numberRows(v.facts, grade)[0] || {}).v || '';
    $('#dtNowF').replaceChildren(...numberRows(v.facts, grade).map((f) => h('div', {}, h('dt', { text: f.k }), h('dd', { class: 'tnum', text: f.v }), h('dd', { class: 'dt-now-w', text: f.s }))));
    const bl = $('#dtBell'); if (bl) bl.hidden = v.state === 'closed';                 // no bell on a closed day; the next release has its own row
    const nx = nextThing({ news, events }, etNow()), nb = $('#dtNext'); if (nx.soon) { nb.removeAttribute('data-tone'); sec.after(nb); } else { nb.dataset.tone = 'calm'; $('#dtNews').after(nb); } $('#dtNext').href = nx.href; $('#dtNextB').textContent = nx.b; $('#dtNextS').textContent = nx.s;
  };
  draw(); setInterval(() => { if (!document.hidden) draw(); }, 60000);
}
/* WHAT CHANGED since the last look on this phone. dt.look = { t: this look, is: its numbers, was: the ones shown against, wt: when those were }.
   Looks less than 30 minutes apart are one look, so a second tap on Data never wipes the news. */
const HUBS = { terrain: 'terrain', vol: 'vol', gamma: 'gamma', liquidity: 'liquidity', twins: 'twin_days', crawler: 'crawler', earnings: 'earnings', rates: 'rates', research: 'research' };
async function news() {
  const f = {}, keys = Object.keys(HUBS), v = await Promise.all([...keys.map((k) => get(`../nq/hubs/${HUBS[k]}.json`)), get('../nq/threads.json'), get('../nq/news_week.json'), get('databrain.json')]);
  keys.concat('threads', 'news', 'brain').forEach((k, i) => { f[k] = v[i]; });
  const now = etNow(), facts = hubFacts(f, now);
  for (const el of document.querySelectorAll('[data-fact]')) if (facts[el.dataset.fact]) el.textContent = facts[el.dataset.fact];
  let old = null; try { old = JSON.parse(localStorage.getItem('dt.look') || 'null'); } catch (e) { /* first look */ }
  const T = Date.now(), is = snapshot(f, now), first = !old || !old.is || !(old.t <= T);
  let was = first ? sessionBefore(f) : old.was, wt = first ? 0 : old.wt;
  if (!first && T - old.t > 18e5) { was = old.is; wt = old.t; }
  try { localStorage.setItem('dt.look', JSON.stringify({ t: T, is: { ...(first ? {} : old.is), ...is }, was, wt })); } catch (e) { /* private mode: always a first look */ }
  const rows = changes(was || {}, f, now), box = $('#dtNewsL'), when = new Date(wt), same = when.toDateString() === new Date().toDateString();
  const clock = when.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
  $('#dtNewsT').textContent = wt ? `since ${same ? clock : when.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }).replace(',', '') + ', ' + clock}` : was && was.nq ? `since ${nice(was.nq.d)}` : '';
  box.className = 'dt-news'; D.news = rows.length;
  if (!rows.length) { box.replaceChildren(h('p', { class: 'hs-quiet', text: 'Nothing new since your last look. New NQ sessions, the expected move and what Scout reads show up here.' })); return; }
  box.replaceChildren(...rows.map((r) => h('a', { class: 'hs-row', href: r.href, 'data-id': r.id }, h('b', { text: r.b }), h('small', { text: r.s }), r.em ? h('em', { class: r.tone ? 'hs-' + r.tone : '', text: r.em }) : null)));
}
hero().catch((e) => { D.err = D.err || String(e); });
nowLine();
news().catch((e) => { D.err = D.err || String(e); });
/* BEFORE THE BELL (day-1219-scoutweb3d): nq/hubs/bell.json, written at 8:00 AM ET by the Scout build (overnight NQ move in points, today's
   releases with ET times, how wide NQ's range ran on days like this + n). Older than today, missing or unreadable: the ready line. Text only. */
const BELL_WAIT = 'Before the bell: ready at 8:00 AM ET';
function etDay(d) { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(d || new Date()); } catch (e) { return ''; } }
const bnum = (x) => (typeof x === 'number' && isFinite(x) ? x : typeof x === 'string' && x.trim() !== '' && isFinite(+x) ? +x : null);
export function bellLines(b, today) {
  if (!b || typeof b !== 'object') return null;
  const day = String(b.for || b.date || b.asof || b.d || b.day || '').slice(0, 10), t0 = today || etDay();
  const lim = new Date(t0 + 'T12:00:00Z'); lim.setUTCDate(lim.getUTCDate() + 4);                // today, or the next session day (a weekend is up to 3 days off)
  if (!day || day < t0 || day > lim.toISOString().slice(0, 10)) return null;                   // not for today: stale
  if (Array.isArray(b.lines) && b.lines.length) return b.lines.slice(0, 4).map((l) => (Array.isArray(l) ? [String(l[0]), String(l[1])] : ['', String(l)]));   // the build's own phone-ready lines
  const out = [];
  const ov = b.overnight, pts = bnum(b.overnight_pts ?? b.overnight_points ?? (ov && typeof ov === 'object' ? (ov.pts ?? ov.points ?? ov.move) : ov));
  if (pts != null) out.push(['Overnight', 'NQ ' + (pts > 0 ? '+' : pts < 0 ? '\u2212' : '') + Math.abs(Math.round(pts)).toLocaleString('en-US') + ' points']);
  const rel = Array.isArray(b.releases) ? b.releases : Array.isArray(b.events) ? b.events : null;
  if (rel) {
    const r = rel.map((e) => ({ t: String((e && (e.time_et || e.time || e.t)) || ''), n: String((e && (e.name || e.title || e.label || e.what)) || (typeof e === 'string' ? e : '')) })).filter((e) => e.n);
    if (!r.length) out.push(['Releases', 'none today']);
    else { r.slice(0, 2).forEach((e, k) => out.push([k ? '' : 'Today', (e.t ? e.t.replace(/\s*ET$/i, '') + ' ET ' : '') + e.n])); }
    if (r.length > 2 && out.length > 0) out[out.length - 1][1] += ' (+' + (r.length - 2) + ' more)';
  }
  const rg = b.range || b.range_x || b.similar, x = bnum(rg && typeof rg === 'object' ? (rg.x ?? rg.mult ?? rg.ratio ?? rg.times) : rg), n = bnum(rg && typeof rg === 'object' ? (rg.n ?? rg.days) : b.n);
  if (x != null) out.push(['Like today', "NQ's range ran about " + (Math.round(x * 10) / 10) + 'x normal' + (n != null ? ' (' + Math.round(n) + ' days)' : '')]);
  return out.length ? out.slice(0, 4) : null;
}
async function bell() {
  const sec = $('#dtBell'), ul = $('#dtBellL'); if (!sec || !ul) return;
  let lines = null, src = null;
  try { src = await getJSON('../nq/hubs/bell.json'); lines = bellLines(src, etDay()); } catch (e) { lines = null; }
  ul.textContent = '';
  if (!lines) { ul.append(h('li', { class: 'dt-bell-wait', text: BELL_WAIT })); sec.dataset.state = 'wait'; return; }
  lines.forEach(([k, v]) => ul.append(k ? h('li', {}, h('b', { text: k }), h('span', { text: v })) : h('li', {}, h('b', { text: '' }), h('span', { text: v }))));
  sec.dataset.state = 'ready'; const tm = $('#dtBellT'); if (tm) tm.textContent = src && src.for && window.MarketDay ? 'for ' + MarketDay.nice(String(src.for).slice(0, 10)) : 'today';
}
bell();

start();
