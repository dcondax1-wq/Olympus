// DASH v5 lane "chart" (2026-12-03): the PRO NQ CHART. One canvas 2D, drawn at devicePixelRatio, only when something changed
// (no idle loop: the tab hidden = nothing runs). window.NQX.chart.mount(el, ctx) with ctx = {feed, base, demo}:
//   feed: status_feed.json (else it is fetched from base), base: the nq/ folder URL ('./' by default), demo: fixture mode (x-chart-demo.js).
// Data = the PC's "le-bars" post (nqbars.js: parse / unpack / levels / sessions / freshness): the same bars the old card shows. When the page
// already polls it (window.NQCHART from nqchartfeed.js) this module reads that copy and its 'nq-bars' event; alone it polls ntfy itself.
// TRUTH: every candle, level, trade and $ comes from the post; news times from news_week.json / econ_calendar.json. What the PC does not send
// (1-minute bars, volume) is said in words, never drawn. Read only: it sends nothing, stores nothing, places nothing. textContent only.
import * as B from './nqbars.js?v=b3';

const NS = (window.NQX = window.NQX || {});
const POLL_MS = 120000, MIN_BW = 2.2, MAX_BW = 46, PAD_R = 4, LONG_MS = 380, MV_PX = 8;
const C = { bg: '#07050b', grid: 'rgba(157,89,238,0.10)', axis: '#9a95a8', ink: '#ebe9f1', up: '#77db89', dn: '#ff5d73', gold: '#f1c14b',
  violet: '#9d59ee', line: '#3e255e', old: '#6e6680', news: 'rgba(157,89,238,0.10)', newsE: '#f1c14b' };   // design: gold only at full alpha (low alpha over violet looks muddy)
const ACOL = { gold: '#f1c14b', lav: '#c9a7ff', mauve: '#e08fe0', rose: '#ff8fa3', amber: '#ffb347', sky: '#9fb2ff' };
const SESS_TINT = { asia: 'rgba(157,89,238,0.075)', london: 'rgba(218,203,240,0.05)', ny: 'rgba(119,219,137,0.04)' };
const SESS_INK = { asia: '#b48cf2', london: '#d9b24a', ny: '#6fc781' };
const MICRO_USD = 2;                      // MNQ: $2 a point per micro (the bots trade micros; nqbars.js lists "N micros")
let FF = 'system-ui, -apple-system, sans-serif', FN = 'ui-monospace, SFMono-Regular, Menlo, monospace';   // v7: data in mono             // canvas font: design v6 --x-display (Space Grotesk) when the page has it
const RM = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
const num = B.num;
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const fmt = (p) => B.px(p);
const now = () => Date.now() / 1000;

// perf (motion 2026-12-03): Intl time-zone formatting was the paint's hot path; each bar's ET parts are computed once
const ETC = new Map();
function etc(t) { let p = ETC.get(t); if (p === undefined) { if (ETC.size > 6000) ETC.clear(); p = B.et(t); ETC.set(t, p); } return p; }
function sessC(t) { const p = etc(t); if (!p) return null; const m = +p.hm.slice(0, 2) * 60 + +p.hm.slice(3); return m >= 1080 || m < 120 ? 'asia' : m < 480 ? 'london' : m < 1020 ? 'ny' : null; }
// ------------------------------------------------------------------------------------------------ pure data (node-testable through NQX.chart.pure)
/** nqbars.levels() with the cached ET parts (motion: the cold Intl call per bar was a 150 ms task at 4x CPU). Same rules: the finished
 *  sessions' highs / lows ("(part)" when the feed starts after the session began), the PC's pdh / pdl / onh / onl, and the first sweep
 *  of each level (a later bar trades past it by a tick and closes back inside). Checked against B.levels in tests/test_dash_chart.py. */
const SESS_NAME = { asia: 'Asia', london: 'London', ny: 'New York' }, SESS_FROM = { asia: 1080, london: 120, ny: 480 };
const LVN = { pdh: ['PD high', 1], pdl: ['PD low', -1], onh: ['Globex high', 1], onl: ['Globex low', -1] };   // onh / onl = the overnight (Globex) range, from the PC only
export function levelsFast(bars, post, tick) {
  const tk = num(tick) || 0.25, out = [], sw = [];
  if (bars.length < 2) return { levels: out, sweeps: sw };
  let lo = Infinity, hi = -Infinity; for (const b of bars) { if (b[3] < lo) lo = b[3]; if (b[2] > hi) hi = b[2]; }
  const span = Math.max(hi - lo, 1), lv = post && post.lv && typeof post.lv === 'object' ? post.lv : {};
  for (const k of Object.keys(LVN)) { const p = num(lv[k]); if (p != null && p > lo - 3 * span && p < hi + 3 * span) out.push({ k, label: LVN[k][0], price: p, side: LVN[k][1], i0: 0, part: false, src: 'pc' }); }
  const ss = [];
  for (let i = 0; i < bars.length; i += 1) {
    const k = sessC(bars[i][0]), last = ss[ss.length - 1]; if (!k) continue;
    if (last && last.k === k && i - last.i1 <= 2 && bars[i][0] - bars[last.i1][0] <= 3 * 3600) last.i1 = i; else ss.push({ k, i0: i, i1: i });
  }
  ss.forEach((x, j) => {
    if (j === ss.length - 1 && x.i1 === bars.length - 1) return;
    if (x.i1 - x.i0 < 3) return;
    const p0 = etc(bars[x.i0][0]), first = p0 ? +p0.hm.slice(0, 2) * 60 + +p0.hm.slice(3) : -1, part = x.i0 === 0 && first !== SESS_FROM[x.k];
    let H = -Infinity, L = Infinity; for (let i = x.i0; i <= x.i1; i += 1) { if (bars[i][2] > H) H = bars[i][2]; if (bars[i][3] < L) L = bars[i][3]; }
    const nm = SESS_NAME[x.k];
    out.push({ k: x.k + 'H', label: nm + ' high' + (part ? ' (part)' : ''), price: H, side: 1, i0: x.i1 + 1, part, src: 'bars' });
    out.push({ k: x.k + 'L', label: nm + ' low' + (part ? ' (part)' : ''), price: L, side: -1, i0: x.i1 + 1, part, src: 'bars' });
  });
  for (const L of out) {
    for (let i = Math.max(1, L.i0); i < bars.length; i += 1) {
      const b = bars[i];
      if (L.side > 0 && b[2] >= L.price + tk && b[4] < L.price) { sw.push({ i, price: b[2], side: 1, label: L.label.replace(' (part)', ''), k: L.k }); break; }
      if (L.side < 0 && b[3] <= L.price - tk && b[4] > L.price) { sw.push({ i, price: b[3], side: -1, label: L.label.replace(' (part)', ''), k: L.k }); break; }
      if ((L.side > 0 && b[4] > L.price) || (L.side < 0 && b[4] < L.price)) break;
    }
  }
  return { levels: out.slice(0, 8), sweeps: sw };
}
/** v8: EQUAL HIGHS / LOWS (resting liquidity): two swing highs (lows) within tol points, at least 6 bars apart, the later one not
 *  closed through between them; level = the higher high (lower low); the first sweep after the second swing is found like the others. */
export function eqLevels(bars, tick, tol) {
  const tk = num(tick) || 0.25, T0 = tol || 1.5, out = [], sw = [], n = bars.length, sh = [], sl = [];
  for (let i = 2; i < n - 2; i += 1) {
    const h = bars[i][2], l = bars[i][3];
    if (h > bars[i - 1][2] && h > bars[i - 2][2] && h >= bars[i + 1][2] && h >= bars[i + 2][2]) sh.push(i);
    if (l < bars[i - 1][3] && l < bars[i - 2][3] && l <= bars[i + 1][3] && l <= bars[i + 2][3]) sl.push(i);
  }
  const pairs = (idx, k, side) => {
    for (let a = idx.length - 1; a >= 1 && out.filter((x) => x.side === side).length < 2; a -= 1) {
      for (let b = a - 1; b >= 0; b -= 1) {
        const i = idx[b], j = idx[a]; if (j - i < 6) continue;
        const pi = bars[i][k], pj = bars[j][k]; if (Math.abs(pi - pj) > T0) continue;
        const lvl = side > 0 ? Math.max(pi, pj) : Math.min(pi, pj);
        let clean = true; for (let m = i + 1; m < j; m += 1) if (side > 0 ? bars[m][4] > lvl : bars[m][4] < lvl) { clean = false; break; }
        if (!clean || out.some((x) => Math.abs(x.price - lvl) < T0)) continue;
        out.push({ k: (side > 0 ? 'eqh' : 'eql') + j, label: side > 0 ? 'Equal highs' : 'Equal lows', price: lvl, side, i0: j + 1, part: false, src: 'eq', pair: [i, j] });
        break;
      }
    }
  };
  pairs(sh, 2, 1); pairs(sl, 3, -1);
  for (const L of out) {
    for (let i = L.i0; i < n; i += 1) {
      const b = bars[i];
      if (L.side > 0 && b[2] >= L.price + tk && b[4] < L.price) { sw.push({ i, price: b[2], side: 1, label: L.label, k: L.k }); break; }
      if (L.side < 0 && b[3] <= L.price - tk && b[4] > L.price) { sw.push({ i, price: b[3], side: -1, label: L.label, k: L.k }); break; }
      if ((L.side > 0 && b[4] > L.price) || (L.side < 0 && b[4] < L.price)) break;
    }
  }
  return { levels: out, sweeps: sw };
}
/** the post's bars as objects, with volume when the PC sends it (post.vol = one integer per bar, optional; post.v is the format version) */
export function barsOf(post) {
  const raw = B.unpack(post), v = post && Array.isArray(post.vol) && post.vol.length === raw.length ? post.vol : null;
  return raw.map((b, i) => ({ t: b[0], o: b[1], h: b[2], l: b[3], c: b[4], v: v && num(v[i]) != null ? Math.max(0, num(v[i])) : null, i0: i, i1: i }));
}
/** the timeframes this post can show: tf (seconds) of the source and every multiple the switch offers; 1 min only if the PC sends 1-min bars */
export function tfs(post) {
  const base = (post && num(post.tf)) || B.TF;
  return [60, 300, 900].map((tf) => ({ tf, ok: tf >= base && tf % base === 0, label: tf / 60 + 'm' }));
}
/** source bars -> bars of tf seconds (aligned on the clock: :00 :15 :30 :45 for 15 min); keeps i0 / i1 = the source indexes */
export function aggregate(src, tf) {
  if (!src.length) return [];
  const base = src.length > 1 ? Math.min(...src.slice(1).map((b, i) => b.t - src[i].t).filter((x) => x > 0)) : tf;
  if (tf <= base) return src.slice();
  const out = [];
  for (const b of src) {
    const k = Math.floor(b.t / tf) * tf, last = out[out.length - 1];
    if (last && last.t === k) { last.h = Math.max(last.h, b.h); last.l = Math.min(last.l, b.l); last.c = b.c; last.i1 = b.i1; if (b.v != null) last.v = (last.v || 0) + b.v; }
    else out.push({ t: k, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v, i0: b.i0, i1: b.i1 });
  }
  return out;
}
/** fractional index of epoch t in bars (tf seconds each); -1 before the first bar, -2 after the last one */
export function idxOf(bars, t, tf) {
  if (!bars.length || t == null) return -1;
  if (t < bars[0].t) return -1;
  if (t >= bars[bars.length - 1].t + tf) return -2;               // after the last bar (an upcoming news time)
  let lo = 0, hi = bars.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (bars[m].t <= t) lo = m; else hi = m - 1; }
  return lo + Math.min(0.999, Math.max(0, (t - bars[lo].t) / tf));
}
/** the holes in the feed: [{i (the bar after the hole), from, to, mins, closed (the CME's daily / weekend close, not the feed)}] */
export function gaps(bars, tf) {
  const out = [];
  for (let i = 1; i < bars.length; i += 1) {
    const a = bars[i - 1].t + tf, b = bars[i].t;
    if (b - a < tf) continue;
    let closed = false;
    for (let t = a; t < b && t < a + 4 * 86400; t += 300) { if (!sessC(t)) { closed = true; break; } }
    out.push({ i, from: a, to: b, mins: Math.round((b - a) / 60), closed });
  }
  return out;
}
/** ET wall date + time ("2026-12-03", "08:30") -> epoch seconds */
export function etEpoch(day, hmText) {
  const d = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(day || '')), h = /^(\d{1,2}):(\d{2})$/.exec(String(hmText || ''));
  if (!d || !h) return null;
  const wall = Date.UTC(+d[1], +d[2] - 1, +d[3], +h[1], +h[2]) / 1000, p = B.et(wall + 5 * 3600);
  return p ? wall - p.off : null;
}
/** high-impact news as [{t, hm, title}] from news_week.json and / or econ_calendar.json (deduped by minute) */
export function newsOf(...docs) {
  const by = new Map();
  for (const d of docs) {
    for (const e of (d && Array.isArray(d.events) ? d.events : [])) {
      if (!e || typeof e !== 'object') continue;
      const imp = String(e.impact == null ? 'high' : e.impact).toLowerCase();
      if (imp !== 'high' && imp !== '3') continue;
      const t = etEpoch(e.date, e.time); if (t == null) continue;
      const title = String(e.title || 'News').replace(/[<>]/g, '').slice(0, 48), x = by.get(t);
      if (!x) by.set(t, { t, hm: String(e.time), title, more: 0, titles: [title] });
      else if (!x.titles.some((y) => y.slice(0, 10).toLowerCase() === title.slice(0, 10).toLowerCase())) { x.titles.push(title); x.more += 1; }
    }
  }
  return [...by.values()].sort((a, b) => a.t - b.t);
}
/** the trades of the post: {open: [...], closed: [...]} with the account's tag + colour (never an id beyond the public key) */
export function tradesOf(post) {
  const ac = (post && post.ac && typeof post.ac === 'object') ? post.ac : {};
  const known = {}; for (const a of B.ACCTS) known[a.k] = a;
  const meta = (k) => { const a = known[k], v = Array.isArray(ac[k]) ? ac[k] : []; return { tag: a ? a.tag : String(v[0] || k).slice(0, 10), color: ACOL[a ? a.color : 'rose'] || ACOL.rose }; };
  const ok = (r) => r && typeof r === 'object' && /^[a-z0-9_]{1,24}$/.test(String(r.k || '')) && num(r.t) != null && num(r.e) != null;
  const open = (Array.isArray(post && post.open) ? post.open : []).filter(ok).map((r) => ({ k: r.k, s: num(r.s) === -1 ? -1 : 1, q: num(r.q) || 0, t: num(r.t), e: num(r.e), sl: num(r.sl), tp: num(r.tp), be: !!r.be, ...meta(r.k) }));
  const closed = (Array.isArray(post && post.closed) ? post.closed : []).filter(ok).map((r) => ({ k: r.k, s: num(r.s) === -1 ? -1 : 1, q: num(r.q) || 0, t: num(r.t), e: num(r.e), xt: num(r.xt), x: num(r.x), usd: num(r.usd), r: num(r.r), why: String(r.why || ''), ...meta(r.k) }));
  // the same signal on two accounts (50K + 25K #2) = one set of lines with the micros added up
  const groups = [];
  for (const r of open) {
    const g0 = groups.find((x) => x.s === r.s && x.e === r.e && x.sl === r.sl && x.tp === r.tp);
    if (g0) { g0.q += r.q; g0.tags.push(r.tag); g0.t = Math.min(g0.t, r.t); g0.be = g0.be || r.be; } else groups.push({ ...r, tags: [r.tag] });
  }
  return { open, closed, groups };
}
/** a round step for n price lines over span */
export function niceStep(span, n) {
  const raw = Math.max(span, 0.25) / Math.max(1, n), p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
}

// ------------------------------------------------------------------------------------------------ the view
function mount(root, ctx) {
  ctx = ctx || {};
  const base = String(ctx.base || './').replace(/([^/])$/, '$1/');
  const st = { post: null, lite: null, why: '', news: [], tf: 300, src: [], bars: [], gaps: [], lv: { levels: [], sweeps: [] }, tr: { open: [], closed: [], groups: [] },
    right: 0, bw: 9, follow: true, cross: null, show: { sess: true, lv: true, tr: true, news: true }, lastPx: null, pulseT: 0, demo: !!ctx.demo,
    w: 0, h: 0, raf: 0, mom: 0, alive: true, fetchedAt: 0, busy: false };
  root.textContent = '';
  root.classList.add('xch', 'x-root');
  // the v5 design tokens (x-design.css) when the page has them; the OLYMPUS NIGHT values above otherwise
  try { const cs = getComputedStyle(root), tk = (n) => cs.getPropertyValue(n).trim();
    for (const [k, n] of [['up', '--x-up'], ['dn', '--x-dn-line'], ['gold', '--x-gold'], ['violet', '--x-violet'], ['line', '--x-line'], ['axis', '--x-muted']]) if (/^#[0-9a-f]{3,8}$/i.test(tk(n))) C[k] = tk(n);
    if (tk('--x-data') || tk('--x-mono')) FN = (tk('--x-data') || tk('--x-mono')) + ', ui-monospace, Menlo, monospace';   // design v7: --x-data (JetBrains Mono)
    if (tk('--x-display')) { FF = tk('--x-display') + ', system-ui, -apple-system, sans-serif'; C.grid = 'rgba(157,89,238,0.07)'; } } catch (e) { /* the defaults */ }
  // the head: timeframe switch, data age, Live
  const head = el('div', 'xch-head');
  const seg = el('div', 'xch-seg x-seg'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Candle size');
  const segBtns = {}, thumb = el('span', 'xch-thumb x-seg__thumb'); thumb.setAttribute('aria-hidden', 'true'); seg.appendChild(thumb);
  for (const x of [60, 300, 900]) {
    const b = el('button', 'xch-tf x-seg__btn', x / 60 + 'm'); b.type = 'button'; b.dataset.tf = String(x); b.setAttribute('aria-pressed', String(x === st.tf)); b.setAttribute('aria-selected', String(x === st.tf));
    b.hidden = x === 60;                                      // 1m shows only once a post brings 1-minute bars
    b.addEventListener('click', () => setTf(x)); seg.appendChild(b); segBtns[x] = b;
  }
  const age = el('span', 'xch-age x-age x-age--none'); age.setAttribute('role', 'status');
  const ageT = el('span', 'xch-aget', 'Loading the PC’s bars…'), ageS = el('small', 'xch-ages'); age.append(ageT, ageS);
  const live = el('button', 'xch-live', 'Live ▸'); live.type = 'button'; live.hidden = true; live.setAttribute('aria-label', 'Back to the newest bar');
  live.addEventListener('click', () => { st.mom = 0; if (RM) { fit(); clampRight(); } else st.snap = st.bars.length - 1 + PAD_R; draw(); });
  const d3 = el('button', 'xch-3d', '3D'); d3.type = 'button'; d3.setAttribute('aria-pressed', 'false'); d3.title = 'Tilt the chart in 3D (CSS only: no WebGL)';
  d3.addEventListener('click', () => { st.d3 = !st.d3; cvB.style.transform = ''; d3.setAttribute('aria-pressed', String(st.d3)); st.cross = null; depth(); draw(); });
  head.append(seg, age, live);
  // the readout (OHLC under the finger, else the newest bar)
  const box = el('div', 'xch-box');
  const stage = el('div', 'xch-stage'), cvB = el('canvas', 'xch-cvb'), glow = el('div', 'xch-glow');   // back layer: sessions, grid, levels, volume; front: candles, trades, axes
  const cv = el('canvas', 'xch-cv'); cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', 'NQ candle chart'); cvB.setAttribute('aria-hidden', 'true');
  const cvX = el('canvas', 'xch-cvx'); cvX.setAttribute('aria-hidden', 'true');   // v8 perf: the fx layer (pulse, scan line, sparks, 'taken'): only it redraws during an animation
  stage.append(cvB, glow, cv, cvX);
  const leg = el('div', 'xch-leg'); leg.setAttribute('aria-live', 'off');
  const msg = el('div', 'xch-msg', 'Loading the PC’s chart…');
  const tip = el('div', 'xch-tip'); tip.hidden = true;
  box.append(stage, leg, msg, tip);
  // overlay toggles
  const tog = el('div', 'xch-tog'); tog.setAttribute('role', 'group'); tog.setAttribute('aria-label', 'Show on the chart');
  for (const [k, name] of [['sess', 'Sessions'], ['lv', 'Levels'], ['tr', 'Trades'], ['news', 'News']]) {
    const b = el('button', 'xch-chip', name); b.type = 'button'; b.setAttribute('aria-pressed', 'true');
    b.addEventListener('click', () => { st.show[k] = !st.show[k]; b.setAttribute('aria-pressed', String(st.show[k])); draw(); });
    tog.appendChild(b);
  }
  tog.appendChild(d3);
  const foot = el('p', 'xch-foot');
  const DS = NS.design && NS.design.card && NS.design.age ? NS.design : null;   // design v6: a glass card with its title, icon and the shared age chip
  let dAge = null, dTitle = null, dCard = null;
  if (DS) {
    const cd = DS.card({ title: 'NQ · 5 min', icon: 'trade', ts: null, demo: st.demo, cls: 'xch-card', z: 2, micro: st.demo ? 'FIXTURE' : 'PC · HOURLY', ageOpts: { fresh: 600, stale: 3900 } });   // design: bars come ~hourly: LIVE < 10 min, STALE after 65
    dCard = cd; dAge = cd.age; dTitle = cd.head.querySelector('.x-card__title');
    const src = el('small', 'xch-src', DS.version && /^[7-9]/.test(DS.version) ? '' : st.demo ? 'fixture' : 'PC · bars hourly'); if (!src.textContent) src.hidden = true;
    cd.head.insertBefore(src, dAge ? dAge.el : null);   // critic r2: the chip's age is the newest BAR's, and the PC sends bars about hourly
    age.hidden = true;                                           // the card's chip is the ONE age
    if (DS.ibtn && DS.icon) { const ic = DS.icon('layers'); if (ic) { d3.textContent = ''; d3.appendChild(ic); d3.appendChild(el('span', 'xch-3dl', '3D')); } }
    cd.body.append(head, box, tog, foot); root.appendChild(cd.el);
  } else root.append(head, box, tog, foot);
  const gF = cv.getContext('2d'), gB = cvB.getContext('2d'), gX = cvX.getContext('2d');
  let g = gF;

  // ---------------------------------------------------------------- v7: the 3D depth mode (NQX.gl.view: the page's ONE WebGL context)
  // The 2D chart is the fast default. "3D" = the same bars as a lit 3D scene (candles, light columns, laser planes, beacons, heat haze)
  // through the shared engine; without it (or with 3D off: low power, reduced motion, no WebGL) the CSS tilt of the 2D layers.
  let glv = null, glEl = null, glKey = '';
  function depth() {
    const G = NS.gl && NS.gl.view ? NS.gl : null;
    if (!st.d3 || !G || !st.bars.length) {
      if (glv) { try { glv.remove(); } catch (e) { /* gone */ } glv = null; }
      if (glEl) { glEl.remove(); glEl = null; }
      box.classList.toggle('d3', st.d3); box.classList.remove('gl3d'); glKey = '';
      return;
    }
    const key = st.tf + ':' + st.bars.length + ':' + st.bars[st.bars.length - 1].c + ':' + Math.round(st.right);
    if (glv && key === glKey) return;
    glKey = key;
    if (!glEl) { glEl = el('div', 'xch-gl'); glEl.setAttribute('aria-hidden', 'true'); box.appendChild(glEl); orbit(glEl); }
    box.classList.add('gl3d'); box.classList.remove('d3');
    if (glv) { try { glv.remove(); } catch (e) { /* rebuilt below */ } }
    glv = G.view(glEl, scene3d, { poster: () => { box.classList.add('d3'); box.classList.remove('gl3d'); return () => { box.classList.remove('d3'); }; }, host: box.closest('.x-card') || box, mode: 'blit' });   // blit: the 3D copy sits inside the box, above its opaque layers
  }
  const O = { yaw: -0.38, pitch: 0.32, drag: null };
  function orbit(node) {
    node.addEventListener('pointerdown', (e) => { O.drag = { x: e.clientX, y: e.clientY, yaw: O.yaw, pitch: O.pitch }; try { node.setPointerCapture(e.pointerId); } catch (x) { /* fine */ } });
    node.addEventListener('pointermove', (e) => { if (!O.drag) return; O.yaw = O.drag.yaw + (e.clientX - O.drag.x) * 0.006; O.pitch = Math.max(0.05, Math.min(0.9, O.drag.pitch + (e.clientY - O.drag.y) * 0.004)); if (glv) glv.invalidate(60); });
    const up = () => { O.drag = null; }; node.addEventListener('pointerup', up); node.addEventListener('pointercancel', up);
  }
  function scene3d(c) {
    const T = c.THREE, n = st.bars.length, vis = Math.max(20, Math.min(120, Math.round(plotW() / st.bw)));
    const i1 = Math.min(n - 1, Math.floor(st.right)), i0 = Math.max(0, i1 - vis + 1), bars = st.bars.slice(i0, i1 + 1), m = bars.length;
    let lo = Infinity, hi = -Infinity, vmax = 0; for (const b of bars) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); vmax = Math.max(vmax, b.v || 0); }
    const W = 6, H = 4.6, sx = W / Math.max(1, m), Y = (p) => ((p - lo) / Math.max(0.25, hi - lo) - 0.5) * H, X = (k) => (k - (m - 1) / 2) * sx;
    const col = (up) => new T.Color(up ? C.up : C.dn), root = new T.Group(); c.scene.add(root);
    // candles + wicks (instanced: 2 draw calls), volume light columns behind them
    const box1 = new T.BoxGeometry(1, 1, 1), mat = new T.MeshBasicMaterial({ color: 0xffffff });
    const bodies = new T.InstancedMesh(box1, mat, m), wicks = new T.InstancedMesh(box1, mat, m), M4 = new T.Matrix4(), Q = new T.Quaternion(), V = new T.Vector3(), Sc = new T.Vector3();
    bars.forEach((b, k) => {
      const up = b.c >= b.o, y0 = Y(Math.min(b.o, b.c)), y1 = Y(Math.max(b.o, b.c)), hh = Math.max(0.015, y1 - y0);
      M4.compose(V.set(X(k), y0 + hh / 2, 0), Q, Sc.set(sx * 0.62, hh, sx * 0.62)); bodies.setMatrixAt(k, M4); bodies.setColorAt(k, col(up));
      M4.compose(V.set(X(k), (Y(b.h) + Y(b.l)) / 2, 0), Q, Sc.set(sx * 0.1, Math.max(0.01, Y(b.h) - Y(b.l)), sx * 0.1)); wicks.setMatrixAt(k, M4); wicks.setColorAt(k, col(up));
    });
    root.add(bodies, wicks);
    if (vmax > 0) {
      const vm = new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.32, blending: T.AdditiveBlending, depthWrite: false }), vols = new T.InstancedMesh(box1, vm, m);
      bars.forEach((b, k) => { const hh = (b.v || 0) / vmax * H * 0.2; M4.compose(V.set(X(k), -H / 2 - 0.35 + hh / 2, -1.4), Q, Sc.set(sx * 0.5, Math.max(0.001, hh), sx * 0.5)); vols.setMatrixAt(k, M4); vols.setColorAt(k, col(b.c >= b.o)); });
      root.add(vols);
    }
    // laser planes: the session / prior-day levels as horizontal sheets of light with their labels
    const ly3 = [];
    if (st.show.lv) for (const L of st.lv.levels) {
      if (L.price < lo - (hi - lo) * 0.2 || L.price > hi + (hi - lo) * 0.2) continue;
      const cc = new T.Color(L.src === 'pc' ? C.violet : L.src === 'eq' ? '#dacbf0' : C.gold), y = Y(L.price), taken = st.lv.sweeps.some((x) => x.k === L.k);   // v8: a taken level is a dim plane
      const pl = new T.Mesh(new T.PlaneGeometry(W + 0.6, 1.6), new T.MeshBasicMaterial({ color: cc, transparent: true, opacity: taken ? 0.025 : 0.08, blending: T.AdditiveBlending, side: T.DoubleSide, depthWrite: false }));
      pl.rotation.x = -Math.PI / 2; pl.position.set(0, y, -0.2); root.add(pl);
      const edge = new T.Mesh(new T.BoxGeometry(W + 0.6, 0.008, 0.008), new T.MeshBasicMaterial({ color: cc, transparent: true, opacity: taken ? 0.35 : 1 })); edge.position.set(0, y, 0.6); root.add(edge);
      if (c.h && c.h.textSprite && !ly3.some((v) => Math.abs(v - y) < 0.24)) { ly3.push(y);
        const nm = L.label.replace('Equal highs', 'EQH').replace('Equal lows', 'EQL').replace('Globex high', 'ONH').replace('Globex low', 'ONL').replace('New York', 'NY').replace('London', 'LDN').replace(' high', ' H').replace(' low', ' L').replace(' (part)', '*').replace('PD H', 'PDH').replace('PD L', 'PDL');
        const t = c.h.textSprite(nm, { height: 0.2, color: L.src === 'pc' ? C.violet : C.gold, font: FN }); t.position.set(-W / 2 + t.scale.x / 2 + 0.35, y + 0.14, 0.6); root.add(t); }
    }
    // beacons (trades) + heat haze (sweeps)
    const at = (t) => { const f = idxOf(st.bars, t, st.tf); return f < i0 || f > i1 + 1 ? null : X(Math.floor(f) - i0); };
    const exD = new Set();                                     // one $ label per exit point (the 50K + 25K #2 share it)
    if (st.show.tr) for (const r of [...st.tr.closed, ...st.tr.open]) {
      for (const [t, p, cl] of [[r.t, r.e, r.color], [r.xt, r.x, (r.usd || 0) >= 0 ? C.up : C.dn]]) {
        if (t == null || p == null) continue; const x = at(t); if (x == null) continue;
        if (c.h && c.h.glowSprite) { const g0 = c.h.glowSprite(cl, 0.45); g0.position.set(x, Y(p), 0.35); root.add(g0); }
        const beam = new T.Mesh(new T.CylinderGeometry(0.01, 0.01, H * 0.45, 6), new T.MeshBasicMaterial({ color: new T.Color(cl), transparent: true, opacity: 0.5, blending: T.AdditiveBlending, depthWrite: false }));
        beam.position.set(x, Y(p) + H * 0.225, 0.35); root.add(beam);
      }
      const xk = r.xt + ':' + r.x;
      if (r.xt != null && r.x != null && r.usd != null && c.h && c.h.textSprite && at(r.xt) != null && !exD.has(xk)) { exD.add(xk);   // v8: the exit's $ then R, floating over its beacon
        const lbl = c.h.textSprite(B.moneyS(r.usd) + (r.r != null ? ' ' + (r.r >= 0 ? '+' : '') + r.r.toFixed(1) + 'R' : ''), { height: 0.22, color: r.usd >= 0 ? C.up : C.dn, font: FN });
        lbl.position.set(Math.max(-W / 2 + lbl.scale.x / 2 + 0.3, at(r.xt)), Y(r.x) + 0.42, 0.9); root.add(lbl);
      }
    }
    if (st.show.lv && c.h && c.h.glowSprite) for (const s0 of st.lv.sweeps) { const x = at(s0.t); if (x == null) continue; const hz = c.h.glowSprite('#ff8a50', 0.9); hz.scale.set(1.4, 0.55, 1); hz.material.opacity = 0.55; hz.position.set(x, Y(s0.price), 0.2); root.add(hz); }
    // the last price as a floating label
    if (c.h && c.h.textSprite) { const lb = bars[m - 1], t = c.h.textSprite(fmt(lb.c), { height: 0.26, color: lb.c >= lb.o ? C.up : C.dn, font: FN }); t.position.set(Math.min(W / 2 - t.scale.x / 2, X(m - 1) + t.scale.x / 2 + 0.15), Y(lb.c) + 0.38, 0.9); root.add(t); }
    const cam = c.camera;
    return {
      update(dt, t) { const asp = Math.max(0.4, cam.aspect || 1), yaw = O.yaw + (O.drag || RM ? 0 : Math.sin(t * 0.00025) * 0.06), r = Math.max(5, Math.min(14, 3.25 / (0.315 * asp)));   // fit the 6-unit chart to the view's width
        cam.position.set(Math.sin(yaw) * r * Math.cos(O.pitch), Math.sin(O.pitch) * r, Math.cos(yaw) * r * Math.cos(O.pitch)); cam.lookAt(0.2, 0.35, 0); },
      resize() {}, dispose() {}, still: !!RM,
    };
  }

  // ---------------------------------------------------------------- data in
  // motion: the ET parts of every bar warm up in small slices (40 bars a task) before the first data paint: no long frame on open
  function warm(list, done) { let i = 0; const step = () => { const e = Math.min(list.length, i + 40); for (; i < e; i += 1) etc(list[i]); if (i < list.length) setTimeout(step, 0); else done(); }; step(); }
  function setPost(post, lite, why) {
    if (post && !st.warmed) { const ts = B.unpack(post).map((b) => b[0]); st.warmed = true; warm(ts, () => setPost(post, lite, why)); return; }
    if (post && post !== st.post && !RM) { if (dCard && dCard.refresh) { try { dCard.refresh(); } catch (e) { /* the chart's own scan */ } } st.scanT = performance.now(); }   // v7: a scan line sweeps the chart (+ design's panel scan) when new bars arrive
    if (post) st.post = post;
    if (lite) st.lite = lite;
    if (why != null) st.why = why;
    st.src = st.post ? barsOf(st.post) : [];
    const opts = tfs(st.post);
    for (const o of opts) { const b = segBtns[o.tf]; b.classList.toggle('na', !o.ok); b.hidden = !o.ok; b.title = o.ok ? '' : 'The PC sends ' + ((num(st.post && st.post.tf) || 300) / 60) + '-minute bars only'; }
    placeThumb();
    if (!opts.some((o) => o.tf === st.tf && o.ok)) st.tf = (opts.find((o) => o.ok) || { tf: 300 }).tf;
    // perf: the session levels + sweeps (nqbars.levels: an Intl call per bar) run in their own task after the candles paint
    clearTimeout(st.lvT);
    const src = st.src, post0 = st.post;
    st.lvT = setTimeout(() => {
      if (src !== st.src) return;
      const raw = src.map((b) => [b.t, b.o, b.h, b.l, b.c]), tk = num(post0 && post0.tick) || 0.25;
      const L = levelsFast(raw, post0, tk), E = eqLevels(raw, tk);
      const tOf = (i) => (src[Math.min(i, src.length - 1)] ? src[Math.min(i, src.length - 1)].t : 0);
      st.lv = { levels: L.levels.concat(E.levels).map((x) => ({ ...x, t: tOf(x.i0) })), sweeps: L.sweeps.concat(E.sweeps).map((x) => ({ ...x, t: src[x.i].t })) };
      // v8: a sweep the screen has not shown yet plays its "taken" animation once (on the first load: only the newest one, if in the last 2 h)
      const key = (x) => x.k + ':' + x.t, now0 = performance.now();
      if (!st.seenSw) { st.seenSw = new Set(st.lv.sweeps.map(key)); const nw = st.lv.sweeps.slice().sort((a, b) => b.t - a.t)[0]; if (nw && src.length && src[src.length - 1].t - nw.t <= 7200) st.seenSw.delete(key(nw)); }
      st.anim = st.lv.sweeps.filter((x) => !st.seenSw.has(key(x))).map((x) => ({ k: x.k, t0: now0 + 350 }));
      for (const x of st.lv.sweeps) st.seenSw.add(key(x));
      if (RM) st.anim = [];
      draw();
    }, 0);
    st.tr = st.post ? tradesOf(st.post) : { open: [], closed: [], groups: [] };
    rebuild();
  }
  function rebuild() {
    st.bars = aggregate(st.src, st.tf);
    st.gaps = gaps(st.bars, st.tf);
    for (const x of [60, 300, 900]) { segBtns[x].setAttribute('aria-pressed', String(x === st.tf)); segBtns[x].setAttribute('aria-selected', String(x === st.tf)); }
    placeThumb();
    const last = st.bars[st.bars.length - 1];
    if (last && st.lastPx != null && last.c !== st.lastPx) st.pulseT = performance.now();
    st.lastPx = last ? last.c : null;
    try { if (last && !st.demo && NS.gl && NS.gl.ambient && NS.gl.ambient.setPrice) NS.gl.ambient.setPrice(last.c); } catch (e) { /* the background stays still */ }   // x-gl: the page's faint gold ribbon follows the real price (never demo)
    if (st.follow) fit();
    else st.right = Math.min(st.right, st.bars.length - 1 + PAD_R);
    if (st.d3) depth();
    words();
    draw();
  }
  function setTf(tf) {
    const o = tfs(st.post).find((x) => x.tf === tf);
    if (!o || !o.ok) { flash(tf === 60 ? 'The PC sends 5-minute bars only: 1-minute candles need a new feed field (asked for).' : 'Not in this feed.'); return; }
    const mid = st.bars.length ? st.bars[Math.max(0, Math.min(st.bars.length - 1, Math.round(st.right)))].t : null;
    st.tf = tf; st.bw = Math.max(MIN_BW, Math.min(MAX_BW, st.bw)); rebuild();
    if (!st.follow && mid != null) { st.right = idxOf(st.bars, mid, st.tf); draw(); }
  }
  function placeThumb() { const b = segBtns[st.tf]; if (!b || !b.offsetWidth) return; thumb.style.width = b.offsetWidth + 'px'; thumb.style.transform = 'translateX(' + (b.offsetLeft - 3) + 'px)'; }
  function fit() { st.right = st.bars.length - 1 + PAD_R; st.follow = true; live.hidden = true; }
  let flashT = 0;
  function flash(text) { tip.textContent = text; tip.hidden = false; clearTimeout(flashT); flashT = setTimeout(() => { tip.hidden = true; }, 3200); }

  // the words: data age (honest), what is missing
  function words() {
    const n = st.src.length, p = st.post;
    const known = !n && /^(none|nofeed|offline)$/.test(st.why);   // collapse only on a known no-data answer (loading keeps the full box: no shift)
    box.classList.toggle("empty", known); leg.hidden = !n; tog.style.visibility = n ? '' : 'hidden'; head.style.visibility = known ? 'hidden' : '';   // motion r4 (binding): no collapse, the card keeps its full height (no layout shift)   // critic r1: no bars = no controls, a short card
    if (dTitle) dTitle.lastChild.textContent = 'NQ · ' + st.tf / 60 + ' min';
    if (dAge && !st.demo) dAge.set(n ? Math.min(num(p.t) || st.src[n - 1].t + (num(p.tf) || 300), st.src[n - 1].t + (num(p.tf) || 300)) * 1000 : null);
    if (!n) {
      age.className = 'xch-age x-age x-age--old x-age--none none';
      ageT.textContent = st.why === 'offline' ? 'no connection' : 'no bars'; ageS.textContent = '';
      msg.hidden = false;
      msg.textContent = '';
      if (DS && DS.empty) msg.appendChild(DS.empty({ title: 'No bars yet', text: st.why === 'offline' ? 'No connection · retrying every 2 min' : 'PC silent' }));
      else msg.textContent = st.why === 'offline' ? 'No connection · retrying every 2 min' : 'No bars yet · PC silent';
      msg.title = st.why === 'offline' ? '' : 'The PC has not sent chart bars yet. ' + B.EVERY + '.';
      foot.textContent = '';
      requestAnimationFrame(resize);
      return;
    }
    msg.hidden = true;
    // ONE age (lead / QA 2026-12-03): the newest bar's, its source in small text
    const lastT = st.src[n - 1].t, tf0 = num(p.tf) || 300, dataT = Math.min(num(p.t) || lastT + tf0, lastT + tf0), a = Math.max(0, now() - dataT), mins = Math.floor(a / 60);
    const cls = a < 20 * 60 ? 'fresh' : a <= B.FRESH_S ? 'stale' : 'old';
    age.className = 'xch-age x-age x-age--' + (st.demo ? 'demo' : cls) + ' ' + (st.demo ? 'demo' : { fresh: 'live', stale: 'warm', old: 'old' }[cls]);
    ageT.textContent = (st.demo ? 'DEMO · ' : '') + (cls === 'fresh' ? 'LIVE · last bar ' + (mins < 1 ? 'just now' : mins + ' min ago') : 'Last bar ' + B.hm(dataT, now()) + ' · ' + B.ageWords(a) + ' old');
    ageS.textContent = st.demo ? 'demo fixture' : 'PC NinjaTrader';
    age.title = 'The newest bar ends ' + B.hm(dataT, now()) + (st.demo ? ' (demo data)' : ', from the PC\u2019s NinjaTrader');
    st.stale = cls === 'old';
    const parts = st.demo ? ['DEMO DATA (made up, volume too)'] : [];
    if (!tfs(p).find((o) => o.tf === 60).ok) parts.push('PC sends 5m bars');
    if (!st.src.some((b) => b.v != null)) parts.push('No volume from the PC yet');
    const hole = st.gaps.filter((x) => !x.closed);
    if (hole.length) parts.push(hole.length + ' feed gap' + (hole.length > 1 ? 's' : ''));
    if (st.tr.open.length) parts.push(st.tr.open.length + ' open trade' + (st.tr.open.length > 1 ? 's' : ''));
    parts.push('hold for prices');
    foot.textContent = parts.join(' · ');
  }

  // ---------------------------------------------------------------- geometry
  const AX_R = 64, AX_B = 20, TOP = 40;   // TOP: the readout's strip (the DOM legend sits there, never over a candle)
  const plotW = () => st.w - AX_R;
  const plotH = () => st.h - AX_B - TOP;
  const xOf = (i) => plotW() - (st.right - i) * st.bw - st.bw * 0.5;
  const iOf = (x) => st.right - (plotW() - x - st.bw * 0.5) / st.bw;
  function yScale(i0, i1) {
    let lo = Infinity, hi = -Infinity;
    for (let i = Math.max(0, i0); i <= Math.min(st.bars.length - 1, i1); i += 1) { const b = st.bars[i]; if (b.l < lo) lo = b.l; if (b.h > hi) hi = b.h; }
    if (!isFinite(lo)) return null;
    const span = Math.max(hi - lo, 2);
    if (st.show.tr) for (const r of st.tr.groups) for (const p of [r.e, r.sl, r.tp]) if (p != null && p > lo - span * 3 && p < hi + span * 3) { lo = Math.min(lo, p); hi = Math.max(hi, p); }   // the open trade's stop + target always in view
    const pad = (hi - lo) * 0.08 + 0.5, vh = st.bars.some((b) => b.v != null) ? 0.16 : 0;
    const H = plotH() * (1 - vh), y0 = TOP;
    lo -= pad; hi += pad;
    return { lo, hi, y: (p) => y0 + (hi - p) / (hi - lo) * H, p: (y) => hi - (y - y0) / H * (hi - lo), volTop: TOP + H, volH: plotH() * vh };
  }

  // ---------------------------------------------------------------- drawing (only on demand)
  function draw() { st.dirty = true; if (!st.raf && st.alive) st.raf = requestAnimationFrame(frame); }
  const low = () => { const h = document.documentElement.classList; return h.contains('x-lowpower') || h.contains('x-calm') || !!(NS.motion && NS.motion.low && NS.motion.low()); };   // the page's low tier: no glow passes
  function frame(ts) {
    st.raf = 0; st.frames = (st.frames || 0) + 1;
    if (st.mom && !st.drag) {                                  // the momentum after a flick
      st.right -= st.mom; st.mom *= 0.92;
      clampRight();
      if (Math.abs(st.mom) < 0.02) st.mom = 0;
    }
    if (st.snap != null) {                                     // the smooth glide back to the newest bar (Live)
      st.right += (st.snap - st.right) * 0.22;
      if (Math.abs(st.snap - st.right) < 0.05) { st.right = st.snap; st.snap = null; fit(); } else clampRight();
    }
    if (st.mom || st.snap != null) st.dirty = true;
    const p0 = performance.now();
    if (st.dirty) { st.dirty = false; st.lowFx = low(); paint(ts); }    // v8 perf: the chart repaints only when the view or the data changed
    const fxOn = fxPaint(ts);                                  // the fx layer every animation frame (cheap)
    st.maxF = Math.max(st.maxF || 0, performance.now() - p0);   // motion: the longest frame of the chart, for the budget tests
    if (st.mom || st.snap != null) draw();
    else if (fxOn && !st.raf && st.alive) st.raf = requestAnimationFrame(frame);
  }
  function clampRight() {
    const n = st.bars.length, vis = plotW() / st.bw;
    st.right = Math.max(Math.min(vis * 0.3, n - 1), Math.min(n - 1 + PAD_R, st.right));
    st.follow = st.right >= n - 1 + PAD_R - 0.5;
    live.hidden = st.follow;
  }
  function resize() {
    const r = cv.getBoundingClientRect(), dpr = Math.max(1, Math.min(3, window.devicePixelRatio || 1, Math.sqrt(1.6e6 / Math.max(1, r.width * r.height))));   // perf: at most ~1.6 M backing pixels a layer (a phone keeps its full 3x)
    const w = Math.round(r.width), h = Math.round(r.height);
    if (!w || !h) return;
    if (!st.w) st.bw = Math.max(4, Math.min(12, (w - 64) / 58));       // the first view: about 58 bars (~5 hours of 5m) on any width
    if (w !== st.w || h !== st.h || cv.width !== Math.round(w * dpr)) { st.w = w; st.h = h; for (const c of [cv, cvB, cvX]) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); } st.dpr = dpr; }
    placeThumb();
    if (st.follow) fit();
    draw();
  }
  function text(t, x, y, color, font, align, base0) {
    g.fillStyle = color; g.font = font || '600 11px ' + FF; g.textAlign = align || 'left'; g.textBaseline = base0 || 'middle'; g.fillText(t, x, y);
  }
  function pill(t, x, y, fill, ink, align) {
    g.font = '700 11px ' + FF;
    const w = g.measureText(t).width + 10, x0 = align === 'right' ? x - w : x;
    g.fillStyle = fill; roundRect(x0, y - 9, w, 18, 5); g.fill();
    text(t, x0 + 5, y + 0.5, ink, '700 11px ' + FF);
    return w;
  }
  function roundRect(x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
  function hline(y, x0, x1, color, dash, wdt) { g.strokeStyle = color; g.lineWidth = wdt || 1; g.setLineDash(dash || []); g.beginPath(); g.moveTo(x0, Math.round(y) + 0.5); g.lineTo(x1, Math.round(y) + 0.5); g.stroke(); g.setLineDash([]); }
  function hud(x, y, w, h, col) {                              // v7: HUD corner brackets
    const k = 3; g.strokeStyle = col; g.lineWidth = 1; g.beginPath();
    for (const [cx, cy, dx, dy] of [[x, y, 1, 1], [x + w, y, -1, 1], [x, y + h, 1, -1], [x + w, y + h, -1, -1]]) { g.moveTo(cx + dx * k, cy); g.lineTo(cx, cy); g.lineTo(cx, cy + dy * k); }
    g.stroke();
  }
  function beacon(x, y, col) {
    if (st.lowFx) return;
    g.save(); g.globalCompositeOperation = 'lighter';
    const bg = g.createLinearGradient(0, TOP, 0, y); bg.addColorStop(0, 'rgba(255,255,255,0)'); bg.addColorStop(1, col);
    g.globalAlpha = 0.35; g.fillStyle = bg; g.fillRect(x - 1, TOP, 2, Math.max(0, y - TOP));
    const rg = g.createRadialGradient(x, y, 0, x, y, 12); rg.addColorStop(0, col); rg.addColorStop(1, 'rgba(0,0,0,0)');
    g.globalAlpha = 0.45; g.fillStyle = rg; g.fillRect(x - 12, y - 12, 24, 24); g.restore();
  }
  function haze(x, y, side) {
    if (st.lowFx) return;
    const r = Math.max(14, Math.min(42, st.bw * 4));
    g.save(); g.globalCompositeOperation = 'lighter'; g.translate(x, y); g.scale(2, 1);
    const hg = g.createRadialGradient(0, 0, 0, 0, 0, r); hg.addColorStop(0, 'rgba(255,170,80,0.34)'); hg.addColorStop(0.45, 'rgba(255,77,106,0.16)'); hg.addColorStop(1, 'rgba(255,77,106,0)');
    g.fillStyle = hg; g.beginPath(); g.arc(0, 0, r, 0, Math.PI * 2); g.fill(); g.restore();
    g.save(); g.globalCompositeOperation = 'lighter'; g.strokeStyle = 'rgba(241,193,75,0.28)'; g.lineWidth = 1;
    for (let k = 1; k <= 3; k += 1) { const yy = y - side * (6 + k * 6); g.beginPath();
      for (let dx = -r * 1.4; dx <= r * 1.4; dx += 3) { const yv = yy + Math.sin(dx / 5 + k * 1.7) * 1.6; if (dx === -r * 1.4) g.moveTo(x + dx, yv); else g.lineTo(x + dx, yv); }
      g.globalAlpha = 0.9 - k * 0.25; g.stroke(); }
    g.restore();
  }
  // v8: the price's light trail (the last 48 closes, additive, brightening toward now) + a short particle burst from the newest
  // candle when new bars land (up = sparks rise, down = they fall). Both are drawn from the real closes only.
  function trail(i0, i1, S, ts) {
    const n = st.bars.length, a = Math.max(i0, n - 48), b = Math.min(i1, n - 1); if (b - a < 2 || st.stale) return;
    g.save(); g.globalCompositeOperation = 'lighter'; g.lineJoin = 'round'; g.lineCap = 'round';
    for (let i = a + 1; i <= b; i += 1) { const f = (i - a) / (b - a); g.strokeStyle = 'rgba(218,203,240,' + (0.05 + 0.4 * f * f).toFixed(3) + ')'; g.lineWidth = 1 + 1.5 * f;
      g.beginPath(); g.moveTo(xOf(i - 1), S.y(st.bars[i - 1].c)); g.lineTo(xOf(i), S.y(st.bars[i].c)); g.stroke(); }
    if (b === n - 1) { const hx = xOf(b), hy = S.y(st.bars[b].c), rg = g.createRadialGradient(hx, hy, 0, hx, hy, 9); rg.addColorStop(0, 'rgba(255,255,255,0.9)'); rg.addColorStop(1, 'rgba(218,203,240,0)'); g.fillStyle = rg; g.fillRect(hx - 9, hy - 9, 18, 18);
      const lb = st.bars[b]; fxG.spark = { hx, hy, up: lb.c >= lb.o }; }
    g.restore();
  }
  let bc = null;
  function bloom(P, ink) {                                     // v7 bloom: the candle paths drawn again at 1/5 scale, then added back upscaled (soft light)
    if (!bc) bc = document.createElement('canvas');
    const dpr = st.dpr || 1, f = 5, w = Math.max(1, Math.ceil(cv.width / f)), h = Math.max(1, Math.ceil(cv.height / f));
    if (bc.width !== w || bc.height !== h) { bc.width = w; bc.height = h; }
    const x = bc.getContext('2d'); x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, w, h); x.setTransform(dpr / f, 0, 0, dpr / f, 0, 0);
    for (const [k, up] of [['up', 1], ['dn', 0]]) { x.fillStyle = ink(up); x.strokeStyle = ink(up); x.lineWidth = 2.5; x.fill(P[k]); x.stroke(P[up ? 'wUp' : 'wDn']); }
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'lighter'; g.imageSmoothingEnabled = true;
    g.globalAlpha = 0.5; g.drawImage(bc, 0, 0, cv.width, cv.height); g.restore();
  }
  function vline(x, y0, y1, color, dash) { g.strokeStyle = color; g.lineWidth = 1; g.setLineDash(dash || []); g.beginPath(); g.moveTo(Math.round(x) + 0.5, y0); g.lineTo(Math.round(x) + 0.5, y1); g.stroke(); g.setLineDash([]); }

  let fxG = { taken: [], spark: null, pill: null, PW: 0, PH: 0 }, fxWas = false;
  /** the fx layer: the price pill's pulse, the data scan line, the spark burst, the 'taken' rings. Returns true while something moves. */
  function fxPaint(ts) {
    const pa = ts - st.pulseT, sa = ts - (st.scanT || -1e9), tk = fxG.taken.filter(() => st.anim).map((x) => ({ ...x, a: (ts - ((st.anim.find((y) => y.k === x.k) || {}).t0 || -1e9)) / 1200 })).filter((x) => x.a < 1);
    const on = !RM && (pa < 900 || sa < 900 || tk.length > 0);
    if (!on && !fxWas) return false;
    const dpr = st.dpr || 1; gX.setTransform(1, 0, 0, 1, 0, 0); gX.clearRect(0, 0, cvX.width, cvX.height); fxWas = on;
    if (!on) return false;
    const G0 = g; g = gX; g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.save(); g.beginPath(); g.rect(0, 0, st.w, st.h); g.clip(); g.globalCompositeOperation = 'lighter';
    if (fxG.pill && pa < 900) { const k = 1 - pa / 900, P0 = fxG.pill, rg = g.createRadialGradient(P0.x + P0.w / 2, P0.y + 10, 4, P0.x + P0.w / 2, P0.y + 10, 30);
      rg.addColorStop(0, P0.col); rg.addColorStop(1, 'rgba(0,0,0,0)'); g.globalAlpha = 0.55 * k; g.fillStyle = rg; g.fillRect(P0.x - 16, P0.y - 20, P0.w + 32, 60); g.globalAlpha = 1; }
    if (sa >= 0 && sa < 650 && fxG.PH) { const sy = TOP + fxG.PH * (sa / 650), sg = g.createLinearGradient(0, sy - 18, 0, sy + 2); sg.addColorStop(0, 'rgba(157,89,238,0)'); sg.addColorStop(1, 'rgba(157,89,238,0.35)');
      g.fillStyle = sg; g.fillRect(0, sy - 18, fxG.PW, 20); hline(sy, 0, fxG.PW, 'rgba(218,203,240,0.8)'); }
    if (fxG.spark && sa > 0 && sa < 900) { const p0 = sa / 900, S0 = fxG.spark, col = S0.up ? '119,219,137' : '255,77,106';
      for (let k = 0; k < 16; k += 1) { const ang = (k / 16) * Math.PI - (S0.up ? Math.PI : 0), sp = 18 + (k * 7) % 22, px = S0.hx + Math.cos(ang) * sp * p0 * 1.2, py = S0.hy + Math.sin(ang) * sp * p0 * 1.4 + (S0.up ? -10 : 10) * p0;
        g.fillStyle = 'rgba(' + col + ',' + (0.9 * (1 - p0)).toFixed(3) + ')'; g.fillRect(px - 1, py - 1, 2, 2); } }
    for (const T0 of tk) { if (T0.a <= 0) continue;
      g.strokeStyle = 'rgba(' + T0.rgb + ',' + (1 - T0.a).toFixed(3) + ')'; g.lineWidth = 2; g.beginPath(); g.arc(T0.xs, T0.sy0, 4 + T0.a * 26, 0, Math.PI * 2); g.stroke();
      const px = T0.xs - (T0.xs - T0.xa) * T0.a, pg = g.createLinearGradient(px - 40, 0, px + 40, 0); pg.addColorStop(0, 'rgba(255,255,255,0)'); pg.addColorStop(0.5, 'rgba(255,255,255,' + (0.9 * (1 - T0.a)).toFixed(3) + ')'); pg.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = pg; g.fillRect(px - 40, T0.y - 1.5, 80, 3); }
    g.restore(); g = G0;
    return true;
  }
  function paint(ts) {
    fxG = { taken: [], spark: null, pill: null, PW: 0, PH: 0 };
    if (!st.w) return;
    const dpr = st.dpr || 1;
    gF.setTransform(dpr, 0, 0, dpr, 0, 0); gB.setTransform(dpr, 0, 0, dpr, 0, 0);
    gF.clearRect(0, 0, st.w, st.h);
    g = gB;                                                    // ---- the BACK layer
    g.fillStyle = C.bg; g.fillRect(0, 0, st.w, st.h);
    const n = st.bars.length, PW = plotW(), PH = plotH();
    const bgG = g.createRadialGradient(PW * 0.6, TOP + PH * 0.35, 10, PW * 0.6, TOP + PH * 0.35, Math.max(PW, PH) * 0.8);   // a violet light behind the candles
    bgG.addColorStop(0, 'rgba(157,89,238,0.16)'); bgG.addColorStop(1, 'rgba(157,89,238,0)'); g.fillStyle = bgG; g.fillRect(0, 0, PW, st.h);
    hline(TOP - 1, 0, st.w, 'rgba(62,37,94,0.6)');
    if (!n) {                                                  // no bars: a ghost candle silhouette (no numbers, nothing to read as data)
      g.fillStyle = C.bg; g.fillRect(0, 0, st.w, st.h);
      g = gF; g.strokeStyle = 'rgba(157,89,238,0.22)'; g.fillStyle = 'rgba(157,89,238,0.12)';
      const k = Math.max(10, Math.floor(st.w / 16)), cw = st.w / k;
      for (let i = 0; i < k; i += 1) { const mid = st.h * (0.5 + 0.18 * Math.sin(i * 0.55) - 0.08 * Math.cos(i * 1.7)), hh = st.h * (0.08 + 0.05 * ((i * 7) % 3)), x = (i + 0.5) * cw;
        g.beginPath(); g.moveTo(Math.round(x) + 0.5, mid - hh); g.lineTo(Math.round(x) + 0.5, mid + hh); g.stroke(); g.fillRect(x - cw * 0.3, mid - hh * 0.55, cw * 0.6, hh * 1.1); }
      // critic r1: a radial mask so the silhouette fades toward the centre line (reads as an outline, not noise)
      g.globalCompositeOperation = 'destination-in';
      const mk = g.createRadialGradient(st.w / 2, st.h / 2, 0, st.w / 2, st.h / 2, st.w * 0.62); mk.addColorStop(0, 'rgba(0,0,0,0.1)'); mk.addColorStop(0.5, 'rgba(0,0,0,0.75)'); mk.addColorStop(1, 'rgba(0,0,0,1)');
      g.fillStyle = mk; g.fillRect(0, 0, st.w, st.h); g.globalCompositeOperation = 'source-over';
      // critic r3: a faint session axis (CME 18:00 -> 16:00 ET) and a dashed "now" line: a chart waiting for bars, not a blank box
      const ax = st.h - 14, span = 22 * 60, xm = (m) => 12 + ((m - 1080 + 1440) % 1440) / span * (st.w - 24);
      hline(ax - 8, 8, st.w - 8, 'rgba(157,89,238,0.25)');
      for (const m of [1080, 1320, 120, 360, 600, 840, 960]) { const x = xm(m); vline(x, ax - 11, ax - 5, 'rgba(157,89,238,0.4)'); if (m !== 960) text(('0' + Math.floor(m / 60)).slice(-2) + ':00', x, ax + 2, 'rgba(154,149,168,0.6)', '600 9.5px ' + FF, m === 1080 ? 'left' : 'center'); }
      const pn = etc(Math.floor(now() / 60) * 60), nm = pn ? +pn.hm.slice(0, 2) * 60 + +pn.hm.slice(3) : null;
      if (nm != null && (nm >= 1080 || nm < 960)) { const x = xm(nm); vline(x, 10, ax - 8, C.gold, [4, 4]); text('now ' + pn.hm, x + (x > st.w - 60 ? -4 : 4), 18, C.gold, '700 9.5px ' + FF, x > st.w - 60 ? 'right' : 'left'); }
      return;
    }
    const i0 = Math.max(0, Math.floor(iOf(0)) - 1), i1 = Math.min(n - 1, Math.ceil(st.right) + 1);
    const S = yScale(i0, i1); if (!S) return;
    const lastDay = (etc(st.bars[n - 1].t) || {}).day;
    g.save(); g.beginPath(); g.rect(0, 0, PW, st.h); g.clip();
    // sessions (Asia / London / NY)
    if (st.show.sess) {
      let run = null, sEnd = 0;
      const flush = () => { if (!run) return; const xa = xOf(run.a) - st.bw / 2, xb = xOf(run.b) + st.bw / 2;
        const sg = g.createLinearGradient(0, TOP, 0, TOP + PH); sg.addColorStop(0, SESS_TINT[run.k].replace(/[\d.]+\)$/, (m) => Math.min(0.3, parseFloat(m) * 2.6) + ')')); sg.addColorStop(1, 'rgba(0,0,0,0)');
        g.fillStyle = sg; g.fillRect(xa, TOP, xb - xa, PH); g.fillStyle = SESS_INK[run.k]; g.globalAlpha = 0.7; g.fillRect(xa, TOP, xb - xa, 2); g.globalAlpha = 1;
        const nm = { asia: 'ASIA', london: 'LONDON', ny: 'NEW YORK' }[run.k], lx = Math.max(xa, sEnd) + 5; g.font = '800 9.5px ' + FF; const lw = g.measureText(nm).width;
        if (lx + lw < xb - 2) { text(nm, lx, TOP + 10, SESS_INK[run.k], '800 9.5px ' + FF); sEnd = lx + lw + 4; } };
      for (let i = i0; i <= i1; i += 1) {
        const k = sessC(st.bars[i].t);
        if (run && run.k === k && i === run.b + 1) run.b = i; else { flush(); run = k ? { k, a: i, b: i } : null; }
      }
      flush();
    }
    // the grid + the price axis
    const step = niceStep(S.hi - S.lo, Math.max(3, Math.round(PH / 56)));
    for (let p = Math.ceil(S.lo / step) * step; p <= S.hi; p += step) hline(S.y(p), 0, PW, C.grid);
    // news bands
    if (st.show.news) {
      const nUsed = [];
      for (const e of st.news) {
        const fi = idxOf(st.bars, e.t, st.tf);
        let x;
        if (fi >= 0) x = xOf(fi - 0.5);
        else if (e.t > st.bars[n - 1].t) x = xOf(n - 1 + (e.t - st.bars[n - 1].t) / st.tf - 0.5);   // upcoming: past the last bar
        else continue;
        if (x < -40 || x > PW + 4) continue;
        const wdt = Math.max(3, st.bw * (900 / st.tf));      // the 15 minutes after the release
        g.fillStyle = C.news; g.fillRect(x, TOP, wdt, PH);
        vline(x, TOP, TOP + PH, C.newsE, [3, 3]);
        const nl = 'NEWS ' + e.hm + (e.more ? ' +' + e.more : '') + (st.bw > 7 ? ' ' + e.title.slice(0, 16) : '');
        g.font = '700 9.5px ' + FF; const nr = x + 3 + g.measureText(nl).width > PW - 2;
        const nw = g.measureText(nl).width, nx0 = nr ? x - 3 - nw : x + 3; let ny = (S.volH ? S.volTop : TOP + PH) - 8;
        for (let k = 0; k < 8 && nUsed.some((u) => nx0 < u.x + u.w + 4 && nx0 + nw + 4 > u.x && Math.abs(u.y - ny) < 12); k += 1) ny -= 13;
        nUsed.push({ x: nx0, w: nw, y: ny });
        text(nl, nr ? x - 3 : x + 3, ny, C.gold, '700 9.5px ' + FF, nr ? 'right' : 'left');
      }
    }
    // feed gaps (red) and market closes (quiet); their labels are placed after the level tags (never stacked)
    const gapLab = [], used = [];
    for (const x of st.gaps) {
      if (x.i < i0 || x.i > i1 + 1) continue;
      const gx = xOf(x.i - 0.5);
      if (x.closed) { vline(gx, TOP, TOP + PH, 'rgba(154,149,168,0.25)', [1, 4]); continue; }
      vline(gx, TOP, TOP + PH, 'rgba(255,93,115,0.75)', [4, 3]);
      gapLab.push({ x: gx + 3, t: 'feed gap ' + (x.mins >= 90 ? Math.round(x.mins / 60) + 'h' : x.mins + 'm') });
    }
    // volume
    if (S.volH > 0) {
      let vmax = 0; for (let i = i0; i <= i1; i += 1) vmax = Math.max(vmax, st.bars[i].v || 0);
      if (vmax > 0) for (let i = i0; i <= i1; i += 1) {
        const b = st.bars[i]; if (b.v == null) continue;
        const hh = (b.v / vmax) * (S.volH - 4);
        const vc = b.c >= b.o ? '119,219,137' : '255,77,106', base = S.volTop + S.volH, xw = Math.max(1, st.bw * 0.72), xl = xOf(i) - xw / 2;
        g.globalCompositeOperation = 'lighter';                    // v7: volume = columns of light (additive), a faint beam above each
        const vg = g.createLinearGradient(0, base - hh, 0, base); vg.addColorStop(0, 'rgba(' + vc + ',0.55)'); vg.addColorStop(1, 'rgba(' + vc + ',0.04)');
        g.fillStyle = vg; g.fillRect(xl, base - hh, xw, hh);
        const bm = g.createLinearGradient(0, TOP, 0, base - hh); bm.addColorStop(0, 'rgba(' + vc + ',0)'); bm.addColorStop(1, 'rgba(' + vc + ',' + (0.05 + 0.1 * b.v / vmax).toFixed(3) + ')');
        g.fillStyle = bm; g.fillRect(xl + xw * 0.3, TOP, xw * 0.4, base - hh - TOP); g.globalCompositeOperation = 'source-over';
      }
    }
    // levels (session highs / lows, prior day) + sweeps
    g = gF;                                                    // ---- the FRONT layer
    g.save(); g.beginPath(); g.rect(0, 0, PW, st.h); g.clip();
    if (st.show.lv) {
      const tags = [];
      for (const L of st.lv.levels) {
        const y = S.y(L.price); if (y < TOP || y > TOP + PH) continue;
        const from = Math.max(0, idxOf(st.bars, L.t, st.tf) === -2 ? st.bars.length - 1 : idxOf(st.bars, L.t, st.tf)), xa = Math.max(0, xOf(from) - st.bw / 2);
        if (xa > PW) continue;
        const col = L.src === 'pc' ? C.violet : L.src === 'eq' ? '#dacbf0' : C.gold;
        const rgb = L.src === 'pc' ? '157,89,238' : L.src === 'eq' ? '218,203,240' : '241,193,75';  // v7 laser plane; v8: cut where the price took it
        const swp = st.lv.sweeps.find((x) => x.k === L.k), sf = swp ? idxOf(st.bars, swp.t, st.tf) : -1, xs = swp && sf >= 0 ? Math.min(PW, xOf(Math.floor(sf))) : PW;
        g.save(); g.globalCompositeOperation = 'lighter';
        const lg = g.createLinearGradient(0, y - 10, 0, y + 10); lg.addColorStop(0, 'rgba(' + rgb + ',0)'); lg.addColorStop(0.5, 'rgba(' + rgb + ',0.13)'); lg.addColorStop(1, 'rgba(' + rgb + ',0)');
        g.fillStyle = lg; g.fillRect(xa, y - 10, Math.max(0, xs - xa), 20);
        const fx = g.createLinearGradient(xa, 0, Math.max(xa + 1, xs), 0); fx.addColorStop(0, 'rgba(' + rgb + ',0.2)'); fx.addColorStop(0.15, 'rgba(' + rgb + ',0.85)'); fx.addColorStop(1, 'rgba(' + rgb + ',0.75)');
        g.globalCompositeOperation = 'source-over'; hline(y, xa, xs, fx, [], 1); hline(y, xa, xs, 'rgba(255,255,255,0.18)', [], 0.5);
        if (swp && xs < PW) { hline(y, xs, PW, 'rgba(' + rgb + ',0.32)', [2, 4], 1); used.push({ x: xs + 3, y: y - 14, w: 34, h: 11 }); text('TAKEN', xs + 4, y - 8, 'rgba(' + rgb + ',0.9)', '800 8.5px ' + FN); }
        if (swp && st.anim && st.anim.some((x) => x.k === L.k)) fxG.taken.push({ k: L.k, xs, xa, y, sy0: S.y(swp.price), rgb });   // v8: its "taken" animation runs on the fx layer
        g.restore();
        const short = L.label.replace('Equal highs', 'EQH').replace('Equal lows', 'EQL').replace('New York', 'NY').replace('London', 'LDN').replace('Globex high', 'ONH').replace('Globex low', 'ONL').replace(' high', ' H').replace(' low', ' L').replace(' (part)', '*').replace('PD H', 'PDH').replace('PD L', 'PDL');
        const near = tags.find((t) => Math.abs(t.y - y) < 12);       // close levels share one tag ("Asia H · NY H"), never stacked text
        if (near) near.t.push(short); else tags.push({ y, x: xa + 3, col, t: [short] });
      }
      for (const t of tags) { const s0 = t.t.join(' · '); g.font = '700 9.5px ' + FF; const w = g.measureText(s0).width + 6; used.push({ x: t.x - 2, y: t.y - 13, w, h: 11 });
        g.fillStyle = 'rgba(7,5,11,0.78)'; g.fillRect(t.x - 2, t.y - 13, w, 11); text(s0, t.x + 1, t.y - 7, t.col, '700 9.5px ' + FF);
        hud(t.x - 3, t.y - 14, w + 2, 13, t.col); }
      for (const s of st.lv.sweeps) {
        const fi = Math.floor(idxOf(st.bars, s.t, st.tf)); if (fi < i0 || fi > i1) continue;
        const x = xOf(fi), y = S.y(s.price) + (s.side > 0 ? -8 : 8);
        haze(x, S.y(s.price), s.side);                             // v7: the LIT sweep zone as heat haze (where liquidity was taken)
        g.fillStyle = C.gold; g.beginPath(); g.moveTo(x, y - 5); g.lineTo(x + 5, y); g.lineTo(x, y + 5); g.lineTo(x - 5, y); g.closePath(); g.fill();
        text('sweep', x + 7, y, C.gold, '800 9.5px ' + FF);
      }
    }
    g.font = '700 9.5px ' + FF;
    for (const L of gapLab) {
      const w = g.measureText(L.t).width + 4; let y = TOP + 28;
      const hit = (yy) => used.some((u) => L.x < u.x + u.w && L.x + w > u.x && yy - 6 < u.y + u.h && yy + 6 > u.y);
      for (let k = 0; k < 30 && hit(y); k += 1) y += 13;
      used.push({ x: L.x, y: y - 6, w, h: 12 });
      g.fillStyle = 'rgba(7,5,11,0.7)'; g.fillRect(L.x - 2, y - 6, w, 12);
      text(L.t, L.x, y, C.dn, '700 9.5px ' + FF);
    }
    if (st.demo) text('DEMO DATA', PW / 2, TOP + PH * 0.55, 'rgba(157,89,238,0.16)', '900 34px ' + FF, 'center');
    // candles (other days greyed, the forming bar hollow, everything grey when the feed is stale)
    const bw = st.bw, body = Math.max(1, Math.min(bw * 0.68, bw - 1.5));
    const P = { up: new Path2D(), dn: new Path2D(), upO: new Path2D(), dnO: new Path2D(), wUp: new Path2D(), wDn: new Path2D(), wUpO: new Path2D(), wDnO: new Path2D() };
    let forming = null;
    for (let i = i0; i <= i1; i += 1) {
      const b = st.bars[i], x = xOf(i), up = b.c >= b.o, old = (etc(b.t) || {}).day !== lastDay;
      const ya = S.y(Math.max(b.o, b.c)), yb = S.y(Math.min(b.o, b.c)), hh = Math.max(1, yb - ya), xr = Math.round(x) + 0.5;
      const w0 = P[(up ? 'wUp' : 'wDn') + (old ? 'O' : '')]; w0.moveTo(xr, S.y(b.h)); w0.lineTo(xr, S.y(b.l));
      if (i === n - 1 && num(st.post && st.post.f) === 1) { forming = { x, ya, hh, up }; continue; }
      P[(up ? 'up' : 'dn') + (old ? 'O' : '')].rect(x - body / 2, ya, body, hh);
    }
    const ink = (up) => (st.stale ? (up ? '#8f9a92' : '#a08a8f') : up ? C.up : C.dn);
    for (const [k, up, old] of [['upO', 1, 1], ['dnO', 0, 1], ['up', 1, 0], ['dn', 0, 0]]) {
      g.save(); g.globalAlpha = old ? 0.42 : 1;
      if (!old && !st.stale && bw >= 3) { g.globalAlpha = 0.22; g.strokeStyle = ink(up); g.lineWidth = Math.min(5, bw * 0.6); g.lineJoin = 'round'; g.stroke(P[k]); g.globalAlpha = 1; }   // the glow: one wide soft stroke per colour (no shadowBlur: cheap raster)
      g.strokeStyle = ink(up); g.lineWidth = 1; g.stroke(P[(up ? 'wUp' : 'wDn') + (old ? 'O' : '')]);
      const cg = g.createLinearGradient(0, TOP, 0, TOP + PH); cg.addColorStop(0, ink(up)); cg.addColorStop(1, up ? (st.stale ? '#6f7a72' : '#3fae55') : (st.stale ? '#806a6f' : '#c43a4f'));
      g.fillStyle = cg; g.fill(P[k]); g.restore();
    }
    if (forming) { g.strokeStyle = ink(forming.up); g.lineWidth = 1; g.strokeRect(forming.x - body / 2 + 0.5, forming.ya + 0.5, body - 1, forming.hh - 1); }
    if (!st.stale && !st.drag && !st.mom && st.snap == null && !st.lowFx) bloom(P, ink);   // v7: bloom (candle paths at 1/5 scale; skipped while the finger moves)
    if (!st.lowFx) trail(i0, i1, S, ts);
    g.globalAlpha = 1;
    // trades: entry arrows (account colour), exit dots with $
    const lab = [];
    if (st.show.tr) {
      for (const r of [...st.tr.closed, ...st.tr.open]) {
        const ei = Math.floor(idxOf(st.bars, r.t, st.tf));
        if (ei >= i0 && ei <= i1) {
          const x = xOf(ei), y = S.y(r.e);
          beacon(x, y, r.color);                                   // v7: each trade is a beacon of light
          g.fillStyle = r.color; g.beginPath();
          if (r.s > 0) { g.moveTo(x, y + 2); g.lineTo(x - 6, y + 12); g.lineTo(x + 6, y + 12); } else { g.moveTo(x, y - 2); g.lineTo(x - 6, y - 12); g.lineTo(x + 6, y - 12); }
          g.closePath(); g.fill();
        }
        if (r.xt == null) continue;
        const xi = Math.floor(idxOf(st.bars, r.xt, st.tf));
        if (xi < i0 || xi > i1) continue;
        const b = st.bars[xi], x = xOf(xi), px0 = r.x != null ? r.x : r.s > 0 ? b.h : b.l, y = S.y(px0) + (r.x != null ? 0 : r.s > 0 ? -10 : 10);
        const good = (r.usd || 0) >= 0;
        beacon(x, y, good ? C.up : C.dn);
        g.fillStyle = good ? C.up : C.dn; g.beginPath(); g.arc(x, y, 4.5, 0, Math.PI * 2); g.fill();
        g.strokeStyle = '#000'; g.lineWidth = 1.5; g.stroke();
        if (r.usd == null) continue;
        const same = lab.find((L) => Math.abs(L.x - x) < 2 && Math.abs(L.py - y) < 2);   // the 50K + 25K #2 exit on one dot: one $ (their sum)
        const rT = r.r != null ? ' · ' + (r.r >= 0 ? '+' : '') + r.r.toFixed(1) + 'R' : '';   // v8: $ first, R second (the same signal's R once)
        if (same) { same.usd += r.usd; same.t = B.moneyS(same.usd) + same.rT; same.good = same.usd >= 0; } else lab.push({ x, py: y, y: y + (r.s > 0 ? -14 : 14), usd: r.usd, rT, t: B.moneyS(r.usd) + rT, good });
      }
      // the open trade: entry / stop / target with $ at each
      for (const r of st.tr.groups) {
        const ef = idxOf(st.bars, r.t, st.tf), ex = Math.max(0, xOf(ef === -2 ? n - 1 : Math.max(0, Math.floor(ef))));
        const q = r.q || 1;
        for (const [kind, p, col, dash] of [['Entry', r.e, C.gold, [6, 4]], [r.be ? 'Stop (BE)' : 'Stop', r.sl, C.dn, []], ['Target', r.tp, C.up, []]]) {
          if (p == null) continue;
          const y = S.y(p); if (y < TOP - 2 || y > TOP + PH + 2) continue;
          hline(y, ex, PW, col, dash, 1.4);
          const rk = r.sl != null && r.sl !== r.e ? ((st.bars[n - 1].c - r.e) * r.s) / Math.abs(r.e - r.sl) : null;   // v8: the open trade's R now (last close vs entry, over the stop distance)
          const usd = kind === 'Entry' ? (r.tags.length > 1 ? ' ' + r.tags.join(' + ') : '') + (rk != null ? ' ' + (rk >= 0 ? '+' : '') + rk.toFixed(1) + 'R' : '') : ' ' + B.moneyS((p - r.e) * r.s * q * MICRO_USD);
          pill(kind + usd, PW - 4, y, 'rgba(7,5,11,0.86)', col, 'right');
        }
        if (r.sl != null && r.tp != null) {                    // the risk / reward zones, faint
          g.fillStyle = 'rgba(255,93,115,0.07)'; g.fillRect(ex, Math.min(S.y(r.e), S.y(r.sl)), PW - ex, Math.abs(S.y(r.e) - S.y(r.sl)));
          g.fillStyle = 'rgba(119,219,137,0.06)'; g.fillRect(ex, Math.min(S.y(r.e), S.y(r.tp)), PW - ex, Math.abs(S.y(r.e) - S.y(r.tp)));
        }
      }
      for (const L of lab) {
        g.font = '800 11px ' + FF;
        const w = g.measureText(L.t).width + 8;
        g.save(); g.fillStyle = 'rgba(7,5,11,0.88)'; roundRect(L.x - w / 2, L.y - 9, w, 18, 9); g.fill(); g.restore();
        g.strokeStyle = L.good ? 'rgba(119,219,137,0.7)' : 'rgba(255,93,115,0.7)'; g.lineWidth = 1; roundRect(L.x - w / 2, L.y - 9, w, 18, 9); g.stroke();
        text(L.t, L.x, L.y + 0.5, L.good ? C.up : C.dn, '800 11px ' + FF, 'center');
      }
    }
    // the last price line
    const last = st.bars[n - 1], ly = S.y(last.c), lcol = st.stale ? C.old : last.c >= last.o ? C.up : C.dn;
    hline(ly, 0, PW, lcol, [1, 3]);
    g.restore(); gB.restore();
    // the right axis
    g.fillStyle = st.d3 ? 'rgba(7,5,11,0.86)' : C.bg; g.fillRect(PW, 0, AX_R, st.h);
    vline(PW, TOP, TOP + PH, C.line);
    const lyy = S.y(st.bars[n - 1].c), cyy0 = st.cross ? Math.max(TOP, Math.min(TOP + PH, st.cross.y)) : -99;
    for (let p = Math.ceil(S.lo / step) * step; p <= S.hi; p += step) { const y = S.y(p); if (y > TOP + 8 && y < TOP + PH - 4 && Math.abs(y - lyy) > 13 && Math.abs(y - cyy0) > 13) text(step >= 1 ? Math.round(p).toLocaleString('en-US') : fmt(p), PW + 6, y, C.axis, '600 10px ' + FN); }
    // the right-edge price label: pulses when the price changes
    fxG.pill = { x: PW + 2, y: ly - 10, w: AX_R - 4, col: lcol };   // its pulse glow lives on the fx layer
    g.fillStyle = lcol; roundRect(PW + 2, ly - 10, AX_R - 4, 20, 5); g.fill();
    text(fmt(last.c), PW + AX_R / 2, ly + 0.5, '#000', '800 10.5px ' + FN, 'center');
    // the time axis
    g.fillStyle = st.d3 ? 'rgba(7,5,11,0.86)' : C.bg; g.fillRect(0, TOP + PH, st.w, AX_B);
    hline(TOP + PH, 0, PW, C.line);
    const stepM = [15, 30, 60, 120, 180, 360, 720, 1440].find((m) => (m * 60 / st.tf) * st.bw >= 62) || 1440;   // a label every ~62 px or more
    for (let i = Math.max(0, i0); i <= i1; i += 1) {
      const b = st.bars[i], p = etc(b.t); if (!p) continue;
      const mins = +p.hm.slice(0, 2) * 60 + +p.hm.slice(3);
      if (mins % stepM !== 0) continue;
      const x = xOf(i); if (x < 16 || x > PW - 16) continue;
      vline(x, TOP + PH, TOP + PH + 4, C.line);
      text(p.hm === '00:00' ? ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][p.wd] : p.hm, x, TOP + PH + AX_B / 2 + 1, C.axis, '600 10px ' + FF, 'center');
    }
    fxG.PW = PW; fxG.PH = PH;
    // the crosshair
    const X = st.cross;
    if (X) {
      const ci = Math.max(i0, Math.min(i1, Math.round(iOf(X.x)))), cx = xOf(ci), cy = Math.max(TOP, Math.min(TOP + PH, X.y));
      vline(cx, TOP, TOP + PH, 'rgba(235,233,241,0.55)', [3, 3]);
      hline(cy, 0, PW, 'rgba(235,233,241,0.55)', [3, 3]);
      g.fillStyle = C.violet; roundRect(PW + 2, cy - 10, AX_R - 4, 20, 5); g.fill();
      const tick = num(st.post && st.post.tick) || 0.25, cpT = Math.round(S.p(cy) / tick) * tick;   // a real price: on the 0.25 grid
      text(fmt(cpT), PW + AX_R / 2, cy + 0.5, '#fff', '800 10.5px ' + FN, 'center');
      // $ / pts at the finger: from the last close (per micro, MNQ $2 a point); with an open trade, that trade's $ at this price
      const cp = cpT, dp = cp - st.bars[n - 1].c, og = st.tr.groups[0];
      const cxT = (dp >= 0 ? '+' : '') + fmt(dp) + ' pts · ' + (og ? 'open trade ' + B.moneyS((cp - og.e) * og.s * (og.q || 1) * MICRO_USD) : B.moneyS(dp * MICRO_USD) + '/micro');
      g.font = '800 11px ' + FF; const cw = g.measureText(cxT).width + 14, cx0 = cx > PW / 2 ? 6 : PW - cw - 6, cyy = cy < TOP + 24 ? cy + 16 : cy - 16;
      g.fillStyle = 'rgba(22,19,30,0.94)'; roundRect(cx0, cyy - 10, cw, 20, 10); g.fill(); g.strokeStyle = C.violet; g.lineWidth = 1; g.stroke();
      text(cxT, cx0 + 7, cyy + 0.5, (og ? (cp - og.e) * og.s : dp) >= 0 ? C.up : C.dn, '800 11px ' + FF);
      const b = st.bars[ci], p = etc(b.t);
      const tl = (p ? p.hm : '') + ' ET';
      g.font = '700 10.5px ' + FF; const tw = g.measureText(tl).width + 10;
      g.fillStyle = C.violet; roundRect(Math.max(0, Math.min(PW - tw, cx - tw / 2)), TOP + PH + 1, tw, AX_B - 2, 4); g.fill();
      text(tl, Math.max(tw / 2, Math.min(PW - tw / 2, cx)), TOP + PH + AX_B / 2, '#fff', '700 10.5px ' + FF, 'center');
      legend(b, p);
    } else legend(st.bars[n - 1], etc(st.bars[n - 1].t));
  }
  // the readout: DOM (crisp text, no canvas cost)
  let legKey = '';
  function legend(b, p) {
    const key = st.tf + ':' + b.t + ':' + b.c + ':' + !!st.cross;
    if (key === legKey) return; legKey = key;
    leg.textContent = '';
    const d = b.c - b.o, pct = b.o ? (d / b.o) * 100 : 0, cls = d >= 0 ? 'up' : 'dn';
    const l1 = el('div', 'l1');
    l1.append(el('b', '', 'NQ ' + st.tf / 60 + 'm'), el('span', 'lt', (p ? (p.day.slice(5).replace('-', '/') + ' ' + p.hm) : '') + ' ET'), el('span', 'lc ' + cls, (d >= 0 ? '+' : '') + fmt(d) + ' pts (' + (Math.abs(pct) < 0.005 ? (d === 0 ? '0.00%' : '<0.01%') : (d >= 0 ? '+' : '') + pct.toFixed(2) + '%') + ')'));
    const l2 = el('div', 'l2');
    let cNode = null;
    for (const [k, v] of [['O', b.o], ['H', b.h], ['L', b.l], ['C', b.c]]) { const s = el('span', ''), tn = el('b', 'lnum', fmt(v)); s.append(el('i', '', k), tn); l2.appendChild(s); if (k === 'C') cNode = tn; }
    if (!st.cross && cNode && st.legC !== undefined && st.legC !== b.c && NS.design && NS.design.decode && !RM) { try { NS.design.decode(cNode, fmt(b.c)); } catch (e) { /* plain text stays */ } }   // design v7: a new close decodes in
    if (!st.cross) st.legC = b.c;
    if (b.v != null) { const s = el('span', 'lv'); s.append(el('i', '', 'V '), document.createTextNode(Math.round(b.v).toLocaleString('en-US'))); l1.appendChild(s); }   // volume only when the PC sent it (demo: the fixture)
    leg.append(l1, l2);
    leg.classList.toggle('on', !!st.cross);
  }

  // ---------------------------------------------------------------- gestures: drag-pan + momentum, pinch-zoom, long-press crosshair
  const T = { mode: '', x0: 0, y0: 0, r0: 0, d0: 0, bw0: 0, mid: 0, timer: 0, hist: [] };
  const pt = (e) => { const r = cv.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  function zoomAt(x, bw) {
    const fi = iOf(x); st.bw = Math.max(MIN_BW, Math.min(MAX_BW, bw));
    if (!st.follow) st.right = fi + (plotW() - x - st.bw * 0.5) / st.bw;
    clampRight(); if (st.follow) fit(); draw();
  }
  function crossAt(p) { st.cross = p; tip.hidden = true; draw(); }
  cv.addEventListener('touchstart', (e) => {
    st.mom = 0;
    if (e.touches.length === 2) {
      clearTimeout(T.timer); const a = pt(e.touches[0]), b = pt(e.touches[1]);
      T.mode = 'pinch'; T.d0 = Math.hypot(a.x - b.x, a.y - b.y) || 1; T.bw0 = st.bw; T.mid = (a.x + b.x) / 2; st.cross = null; e.preventDefault(); return;
    }
    if (e.touches.length !== 1) return;
    const p = pt(e.touches[0]); T.mode = 'wait'; T.x0 = p.x; T.y0 = p.y; T.r0 = st.right; T.hist = [{ x: p.x, t: performance.now() }];
    clearTimeout(T.timer);
    T.timer = setTimeout(() => { if (T.mode === 'wait') { T.mode = 'cross'; crossAt(p); if (navigator.vibrate) try { navigator.vibrate(8); } catch (x) { /* none */ } } }, LONG_MS);
  }, { passive: false });
  cv.addEventListener('touchmove', (e) => {
    if (T.mode === 'pinch' && e.touches.length >= 2) {
      const a = pt(e.touches[0]), b = pt(e.touches[1]); e.preventDefault();
      zoomAt(T.mid, T.bw0 * (Math.hypot(a.x - b.x, a.y - b.y) / T.d0)); return;
    }
    if (e.touches.length !== 1) return;
    const p = pt(e.touches[0]);
    if (T.mode === 'cross') { e.preventDefault(); crossAt(p); return; }
    if (T.mode === 'wait') {
      const dx = p.x - T.x0, dy = p.y - T.y0;
      if (Math.abs(dx) < MV_PX && Math.abs(dy) < MV_PX) return;
      clearTimeout(T.timer);
      T.mode = Math.abs(dx) > Math.abs(dy) ? 'pan' : 'scroll';  // a vertical swipe scrolls the page (touch-action: pan-y)
    }
    if (T.mode === 'pan') {
      e.preventDefault(); st.drag = true;
      st.right = T.r0 - (p.x - T.x0) / st.bw; clampRight();
      T.hist.push({ x: p.x, t: performance.now() }); if (T.hist.length > 6) T.hist.shift();
      draw();
    }
  }, { passive: false });
  const touchEnd = (e) => {
    clearTimeout(T.timer);
    if (T.mode === 'pan' && !RM && T.hist.length > 1) {
      const a = T.hist[0], b = T.hist[T.hist.length - 1], dt = Math.max(16, b.t - a.t);
      if (performance.now() - b.t < 80) st.mom = ((b.x - a.x) / dt) * 16 / st.bw;   // bars per frame
    }
    if (T.mode === 'cross') { setTimeout(() => { if (T.mode !== 'cross') { st.cross = null; legKey = ''; draw(); } }, 1600); }
    if (e.touches && e.touches.length) return;
    T.mode = ''; st.drag = false; draw();
  };
  cv.addEventListener('touchend', touchEnd); cv.addEventListener('touchcancel', touchEnd);
  // a mouse: drag to pan, hover = crosshair, trackpad pinch / ctrl-wheel = zoom, sideways wheel = pan
  let md = null;
  cv.addEventListener('mousedown', (e) => { const p = pt(e); md = { x: p.x, r: st.right, hist: [{ x: p.x, t: performance.now() }] }; st.mom = 0; st.drag = true; });
  window.addEventListener('mousemove', (e) => {
    if (md) { const p = pt(e); st.right = md.r - (p.x - md.x) / st.bw; clampRight(); md.hist.push({ x: p.x, t: performance.now() }); if (md.hist.length > 6) md.hist.shift(); st.cross = null; draw(); return; }
    if (e.target === cv) crossAt(pt(e));
  });
  window.addEventListener('mouseup', () => {
    if (!md) return;
    const a = md.hist[0], b = md.hist[md.hist.length - 1];
    if (!RM && md.hist.length > 1 && performance.now() - b.t < 80) st.mom = ((b.x - a.x) / Math.max(16, b.t - a.t)) * 16 / st.bw;
    md = null; st.drag = false; draw();
  });
  cv.addEventListener('mouseleave', () => { if (!md) { st.cross = null; legKey = ''; draw(); } });
  cv.addEventListener('wheel', (e) => {
    if (e.ctrlKey || Math.abs(e.deltaY) > Math.abs(e.deltaX) && e.shiftKey) { e.preventDefault(); zoomAt(pt(e).x, st.bw * Math.exp(-e.deltaY * 0.01)); }
    else if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) { e.preventDefault(); st.right += e.deltaX / st.bw; clampRight(); draw(); }
  }, { passive: false });
  cv.tabIndex = 0;
  cv.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') { st.right -= 3; } else if (e.key === 'ArrowRight') { st.right += 3; } else if (e.key === '+' || e.key === '=') { zoomAt(plotW() / 2, st.bw * 1.2); return; }
    else if (e.key === '-') { zoomAt(plotW() / 2, st.bw / 1.2); return; } else if (e.key === 'End') { st.follow = true; fit(); } else return;
    e.preventDefault(); clampRight(); draw();
  });

  // ---------------------------------------------------------------- the feed (the page's copy, else our own poll; paused when hidden)
  // ONE shared bars reader (motion 12-03): on the NQ page the chart reads the page's copy (nqchartfeed.js: window.NQCHART + 'nq-bars'),
  // or the head's early bars request (NQ_EARLY, awaited, never consumed); it never fetches the bars topic itself there. Only a page
  // with neither (the lab) polls ntfy on its own.
  const pageNow = () => (window.NQCHART && window.NQCHART.S ? window.NQCHART : null);
  const shared = !!(window.NQ_EARLY || pageNow());
  let page = pageNow(), early = false;
  async function getJSON(url, cache) {
    try { const r = await fetch(url, { cache: cache || 'no-cache' }); return r.ok ? await r.json() : null; } catch (e) { return null; }
  }
  async function getText(url) {
    const ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(() => ac.abort(), 7000) : 0;
    try { const r = await fetch(url, { cache: 'no-store', ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? await r.text() : null; } catch (e) { return null; } finally { clearTimeout(tm); }
  }
  async function poll(force) {
    if (!st.alive || st.busy || (!force && document.hidden)) return;
    st.busy = true;
    try {
      if (st.demo) { const D = NS.chartDemo; if (D) setPost(D.post(now()), D.lite ? D.lite(now()) : null, ''); return; }
      page = page || pageNow();
      if (page) { if (page.S.post || page.S.why) setPost(page.S.post, page.S.lite, page.S.why); return; }
      if (shared) {
        if (!early) { early = true;
          const E = window.NQ_EARLY && window.NQ_EARLY.text, k = E ? Object.keys(E).find((u) => /\/json\?poll=1&since=latest$/.test(u)) : null;
          if (k && E[k]) Promise.resolve(E[k]).then((t) => { const p0 = t ? B.parse(t) : null; if (p0 && !(pageNow() && pageNow().S.post)) setPost(p0, null, ''); }).catch(() => { /* the 'nq-bars' event brings it */ });
        }
        return;                                                  // the page's reader brings the bars ('nq-bars')
      }
      let feed = ctx.feed && typeof ctx.feed === 'object' ? ctx.feed : st.feedDoc;
      if (!feed) feed = st.feedDoc = await getJSON(new URL('../status_feed.json', new URL(base, location.href)).href);
      const urls = B.feedUrls(feed);
      if (!urls.length) { setPost(null, null, 'nofeed'); return; }
      let reached = false, got = null;
      for (const u of urls) { const t = await getText(u); if (t == null) continue; reached = true; const p = await B.parseVerified(t, feed); if (p) { got = p; break; } }
      setPost(got, null, got ? '' : reached ? 'none' : 'offline');
    } finally { st.busy = false; st.fetchedAt = Date.now(); }
  }
  async function loadNews() {
    if (st.demo && NS.chartDemo && NS.chartDemo.news) { st.news = newsOf(NS.chartDemo.news(now())); draw(); return; }
    const u = (f) => new URL(f, new URL(base, location.href)).href;
    const [a, b] = await Promise.all([getJSON(u('news_week.json')), getJSON(u('econ_calendar.json'))]);
    st.news = newsOf(a, b); draw();
  }
  const onBars = () => poll(true);
  const onVis = () => { if (!document.hidden) { poll(false); words(); draw(); } };
  window.addEventListener('nq-bars', onBars);
  document.addEventListener('visibilitychange', onVis);
  const tick = setInterval(() => { if (!document.hidden) { if (!shared || st.demo) poll(false); words(); } }, shared ? 30000 : POLL_MS);
  const ageTick = setInterval(() => { if (!document.hidden) words(); }, 30000);
  // (v8 tried a scroll parallax on the back layer: it moved the price grid and volume against the candles, so it is off: readability first)
  const RO = typeof ResizeObserver === 'function' ? new ResizeObserver(resize) : null;
  if (RO) RO.observe(cv); else window.addEventListener('resize', resize);
  resize();
  // perf: the card paints first (skeleton height fixed), the data pass runs in the next frame + task (no long task at mount)
  requestAnimationFrame(() => setTimeout(() => { poll(true); loadNews(); }, 0));

  const api = {
    state: st, redraw: draw, setTf, setPost,
    destroy() { st.alive = false; clearInterval(tick); clearInterval(ageTick); if (RO) RO.disconnect(); document.removeEventListener('visibilitychange', onVis); window.removeEventListener('nq-bars', onBars); cancelAnimationFrame(st.raf); },
  };
  root.__xchart = api;
  return api;
}

NS.chart = { mount, pure: { levelsFast, eqLevels, barsOf, tfs, aggregate, idxOf, gaps, etEpoch, newsOf, tradesOf, niceStep } };
try { window.dispatchEvent(new Event('nqx-chart-ready')); } catch (e) { /* mount on load */ }
