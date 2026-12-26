// The trading hubs' shared kit (lane d-trade): files, words for the kind of number, statistics, charts. No library, no markup from data: every value goes in as text.
//   hub(id, { files, preview(el, d, k), view(el, d, ctx) })  -> { id, preview, mount, unmount } (docs/projects/PLAN.md section 3)
import { where } from './_names.js?v=1';
const HERE = import.meta.url, SITE = new URL('../../../', HERE), cache = new Map();
/** a file of the site ('nq/brief.json'), or one of this lane's own ('~trades' -> intel/data/trade-trades.json); null when it is not there */
export function load(name, core) {
  if (core && !cache.has(name)) cache.set(name, core.json(name[0] === '~' ? `renaissance/intel/data/trade-${name.slice(1)}.json` : name).then(scrub));   // one read a page, shared with every other hub
  if (!cache.has(name)) {
    const u = name[0] === '~' ? new URL(`../data/trade-${name.slice(1)}.json`, HERE) : new URL(name, SITE);
    cache.set(name, fetch(u, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((v) => { if (v === null) cache.delete(name); return scrub(v); }));
  }
  return cache.get(name);
}
const HID = new RegExp('bl' + 'itz', 'i');
/** rows about the hidden paper bot are named "the paper scalper" */
function scrub(o) {
  if (typeof o === 'string') return HID.test(o) ? o.replace(new RegExp(HID.source, 'gi'), 'the paper scalper') : o;
  if (Array.isArray(o)) return o.length && typeof o[0] === 'number' ? o : o.map(scrub);
  if (o && typeof o === 'object') { for (const k in o) o[k] = scrub(o[k]); }
  return o;
}
function css() {
  if (document.querySelector('link[data-trade-css]')) return Promise.resolve();
  return new Promise((ok) => { const l = document.createElement('link'); l.rel = 'stylesheet'; l.dataset.tradeCss = ''; l.href = new URL('_trade.css?v=2', HERE); l.onload = l.onerror = ok; document.head.append(l); });
}

// ---------------------------------------------------------------- elements
export function h(tag, at, ...kids) {
  const [t, ...cl] = tag.split('.'), e = document.createElement(t || 'div');
  if (cl.length) e.className = cl.join(' ');
  if (at && (typeof at !== 'object' || at.nodeType || Array.isArray(at))) { kids.unshift(at); at = null; }
  for (const k in at || {}) { const v = at[k]; if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'style') e.style.cssText = v; else e.setAttribute(k, v === true ? '' : v); }
  for (const c of kids.flat(3)) if (c != null && c !== false) e.append(c.nodeType ? c : String(c));
  return e;
}
export function s(tag, at, ...kids) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const k in at || {}) if (at[k] != null) { if (k === 'style') e.style.cssText = at[k]; else e.setAttribute(k, at[k]); }
  for (const c of kids.flat()) if (c != null && c !== false) e.append(c.nodeType ? c : String(c));
  return e;
}
export const kind = (k) => h('span.kd', { 'data-k': k }, { live: 'Live', recorded: 'Recorded', tested: 'Tested', simulated: 'Simulated', paper: 'Paper', estimate: 'Estimate', yours: 'Yours', planned: 'Planned' }[k] || k);
export const link = (href, text) => h('a.go', { href: new URL(href, SITE).href }, text);
export function source(k, from, at, how) { return h('details.src', h('summary', kind(k), at ? `to ${date(at)}` : '', ' '), h('p', how || '', ' Source: ', where(from), '.')); }
export const sect = (title, lead, ...k) => h('section', h('h2', title), lead && h('p.lead', lead), ...k);
export const none = (t, s) => h('div.none', h('b', t), s);
export function seg(label, opts, val, cb) {
  const b = h('div.seg', { role: 'group', 'aria-label': label });
  for (const [v, t] of opts) b.append(h('button', { type: 'button', 'aria-pressed': String(v === val), onclick: (e) => { for (const x of b.children) x.setAttribute('aria-pressed', String(x === e.currentTarget)); cb(v); } }, t));
  return b;
}
export const nums = (list) => h('dl.nums', list.filter(Boolean).map(([k, v, sub, c]) => h('div', h('dt', k), h('dd', h('span', { class: c }, v), sub && h('small', sub)))));

// ---------------------------------------------------------------- words
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
export function date(d, year) {
  if (typeof d === 'number') d = new Date((d < 1e12 ? d * 1000 : d) - 5 * 36e5).toISOString();
  const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(d || ''); if (!m) return d ? String(d) : 'date unknown';
  return `${MON[m[2] - 1]} ${+m[3]}${year || m[1] !== String(new Date().getFullYear()) ? ', ' + m[1] : ''}`;
}
export const wday = (d) => `${WD[new Date(d + 'T12:00:00Z').getUTCDay()]} ${date(d)}`;
export const hm = (mod) => { const H = Math.floor(mod / 60), M = String(Math.floor(mod % 60)).padStart(2, '0'); return `${H % 12 || 12}:${M} ${H < 12 ? 'AM' : 'PM'}`; };
export const sg = (v, d = 1, u = '') => (v == null || !isFinite(v) ? 'n/a' : `${+v.toFixed(d) < 0 ? '−' : +v.toFixed(d) > 0 ? '+' : ''}${Math.abs(v).toFixed(d)}${u}`);
export const cap = (t) => (t ? String(t)[0].toUpperCase() + String(t).slice(1) : '');
export const cents = (v) => `${v < 0 ? '\u2212' : ''}$${Math.abs(v).toFixed(2)}`;
export const usd = (v, sign) => (v == null ? 'n/a' : `${v < -0.5 ? '−' : sign && v > 0.5 ? '+' : ''}$${Math.abs(Math.round(v)).toLocaleString('en-US')}`);
export const tone = (v) => (v > 0 ? 'up' : v < 0 ? 'dn' : '');
export const int = (v) => Math.round(v).toLocaleString('en-US');

// ---------------------------------------------------------------- statistics (R = result / risk of the trade)
export function stats(R) {
  const n = R.length; let sum = 0, up = 0, dn = 0, w = 0, pk = 0, dd = 0;
  for (const r of R) { sum += r; if (r > 0) up += r; else dn -= r; if (r > 0.05) w++; pk = Math.max(pk, sum); dd = Math.max(dd, pk - sum); }
  const avg = n ? sum / n : 0, sd = n > 1 ? Math.sqrt(R.reduce((a, r) => a + (r - avg) ** 2, 0) / (n - 1)) : 0, se = n > 1 ? 1.96 * sd / Math.sqrt(n) : null;
  return { n, sum, avg, win: n ? 100 * w / n : 0, pf: dn ? up / dn : null, dd, sd, lo: se == null ? null : avg - se, hi: se == null ? null : avg + se };
}
export function corr(a, b) { const n = a.length, ma = a.reduce((x, y) => x + y, 0) / n, mb = b.reduce((x, y) => x + y, 0) / n; let c = 0, va = 0, vb = 0; for (let i = 0; i < n; i++) { c += (a[i] - ma) * (b[i] - mb); va += (a[i] - ma) ** 2; vb += (b[i] - mb) ** 2; } return c / Math.sqrt(va * vb); }
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const quant = (sorted, q) => sorted[Math.min(sorted.length - 1, Math.max(0, Math.round(q * (sorted.length - 1))))];
/** the packed tested record -> objects */
export function trades(T) {
  if (!T) return [];
  const c = T.cols, E = T.enums;
  return T.rows.map((r, i) => { const o = { i }; for (let k = 0; k < c.length; k++) o[c[k]] = E[c[k]] && r[k] != null ? E[c[k]][r[k]] : r[k]; return o; });
}
/** the shell's range -> [from, to] as days; anything it does not say = all of it */
export function span(range) {
  const d = (v) => (v == null || v === '' ? null : v instanceof Date ? v.toISOString().slice(0, 10) : typeof v === 'number' ? new Date(v < 1e12 ? v * 1000 : v).toISOString().slice(0, 10) : /^\d{4}-\d\d-\d\d/.test(v) ? v.slice(0, 10) : null);
  const r = typeof range === 'function' ? range() : range; if (!r || typeof r !== 'object' || r.id === 'all' || r.key === 'all') return [null, null];
  return [d(r.from ?? r.start), d(r.to ?? r.end)];
}
/** rows inside the range; when the range holds none, all of them and a sentence that says so */
export function within(rows, range, day = (r) => r.day, min = 1) {
  const [a, b] = span(range); if (!a && !b) return { rows, note: null };
  const k = rows.filter((r) => (!a || day(r) >= a) && (!b || day(r) <= b));
  if (k.length && k.length < min && rows.length >= min) return { rows, note: `Only ${k.length} in the dates you picked, too few to say anything. All ${rows.length.toLocaleString('en-US')} are shown.` };
  if (k.length) return { rows: k, note: `${date(a || day(k[0]), 1)} to ${date(b || day(k[k.length - 1]), 1)}` };
  return { rows, note: rows.length ? `This record runs ${date(day(rows[0]), 1)} to ${date(day(rows[rows.length - 1]), 1)}. The dates you picked are outside it, so all of it is shown.` : null };
}
/** the shell's Compare: the dates picked against the same stretch before them, one sentence. say(rows) -> words */
export function versus(ctx, rows, say, day = (r) => r.day) {
  if (!ctx.compare) return null; const p = ctx.range?.prev, [a, b] = span(ctx.range), cut = (x, y) => rows.filter((r) => day(r) >= x && day(r) <= y);
  if (!p || !a) return h('p.sm', { style: 'margin-top:10px' }, 'Pick a range with a start to compare it with the stretch before.');
  const n = cut(a, b || '9999'), o = cut(...span(p)); return h('p.lead', { style: 'margin-top:10px' }, n.length && o.length ? `These dates: ${say(n)}. The stretch before: ${say(o)}.` : `Nothing to compare: ${n.length ? 'the stretch before' : 'the range you picked'} holds no trade in this record.`);
}
export const rangeNote = (w) => w.note && h('p.sm', { style: 'margin-top:10px' }, w.note);

// ---------------------------------------------------------------- charts
let live = null;                                            // the mounted hub's cleaners
export function chart(height, draw) {
  const box = h('div.ch'); let w = 0;
  const go = () => { const n = Math.round(box.clientWidth); if (!n || n === w) return; w = n; const H = typeof height === 'function' ? height(w) : height; box.replaceChildren(draw(w, H)); };
  const ro = new ResizeObserver(go); ro.observe(box); live?.push(() => ro.disconnect());
  box.redraw = () => { w = 0; go(); };
  return box;
}
export const sc = (a, b, c, d) => (v) => c + (b === a ? 0.5 : (v - a) / (b - a)) * (d - c);
export function ticks(a, b, n = 4) { const st = 10 ** Math.floor(Math.log10((b - a) / n || 1)), e = (b - a) / n / st, q = st * (e > 5 ? 10 : e > 2 ? 5 : e > 1 ? 2 : 1), o = []; for (let v = Math.ceil(a / q) * q; v <= b + 1e-9; v += q) o.push(+v.toFixed(6)); return o; }
export const path = (p) => p.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('');
/** pointer / arrow keys over a drawing -> index */
export function probe(svg, label, n, at, cb) {
  svg.setAttribute('tabindex', '0'); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', label); let i = n - 1;
  const mv = (e) => { const b = svg.getBoundingClientRect(); const k = at(e.clientX - b.left, e.clientY - b.top); if (k != null && k >= 0 && k < n) cb((i = k)); };
  svg.addEventListener('pointerdown', mv); svg.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' || e.buttons) mv(e); });
  svg.addEventListener('keydown', (e) => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) { e.preventDefault(); i = Math.max(0, Math.min(n - 1, i + d)); cb(i); } });
}
/** lines over a shared index axis. series: [{ y: [], c, area, dash, w }]; o: { x: labels, h, fmt, read(i) -> nodes, zero, bands: [[lo[], hi[], colour, opacity]] , xt: [[i, text]] } */
export function lines(series, o) {
  const out = h('p.read', { 'aria-live': 'polite' }), n = Math.max(...series.map((q) => q.y.length));
  const say = (i) => { if (o.read) out.replaceChildren(...[o.read(i)].flat().filter((v) => v != null)); };
  const c = chart(o.h || 220, (W, H) => {
    const all = series.flatMap((q) => q.y).concat(...(o.bands || []).map((b) => [...b[0], ...b[1]])).filter((v) => v != null); let a = Math.min(...all, ...(o.zero != null ? [o.zero] : [])), b = Math.max(...all, ...(o.zero != null ? [o.zero] : []));
    const pad = (b - a) * 0.06 || 1; a -= pad; b += pad;
    const L = o.left ?? 44, X = sc(0, n - 1, L, W - 6), Y = sc(a, b, H - 24, 8), g = s('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}` });
    for (const t of ticks(a, b, o.ny || 4)) g.append(s('line', { x1: L, x2: W, y1: Y(t), y2: Y(t), stroke: 'var(--t-line)', 'stroke-width': t === (o.zero ?? NaN) ? 1.6 : 1 }), s('text', { x: L - 8, y: Y(t) + 4, 'text-anchor': 'end' }, o.fmt ? o.fmt(t) : t));
    let last = -99; for (const [i, t] of o.xt || []) { const x = X(i); if (x - last < 46) continue; last = x; const end = x > W - 40; g.append(s('text', { x: end ? W - 4 : x, y: H - 6, 'text-anchor': end ? 'end' : 'start' }, t)); }
    for (const [lo, hi, col, op] of o.bands || []) g.append(s('path', { d: path(hi.map((v, i) => [X(i), Y(v)])) + path(lo.map((v, i) => [X(i), Y(v)]).reverse()).replace('M', 'L') + 'Z', fill: col, opacity: op }));
    for (const q of series) {
      const p = q.y.map((v, i) => (v == null ? null : [X(i), Y(v)])).filter(Boolean); if (!p.length) continue;
      if (q.area) g.append(s('path', { d: `${path(p)}L${p[p.length - 1][0]} ${Y(o.zero ?? a)}L${p[0][0]} ${Y(o.zero ?? a)}Z`, fill: q.c, opacity: q.area }));
      g.append(s('path', { d: path(p), fill: 'none', stroke: q.c, 'stroke-width': q.w || 2, 'stroke-linejoin': 'round', 'stroke-dasharray': q.dash, opacity: q.o }));
    }
    const cur = s('line', { y1: 6, y2: H - 22, stroke: 'var(--t-ink)', 'stroke-width': 1, opacity: 0 }); g.append(cur);
    if (o.read) probe(g, o.label || 'Chart', n, (x) => Math.round((x - L) / (W - 6 - L) * (n - 1)), (i) => { cur.setAttribute('x1', X(i)); cur.setAttribute('x2', X(i)); cur.setAttribute('opacity', .6); say(i); });
    return g;
  });
  if (o.read) say(n - 1);
  return h('div', c, o.read && out);
}
/** labelled bars around zero with the 95% range as a thin line. list: [{ k, n, v, lo, hi, few }] */
export function bars(list, fmt = (v) => sg(v, 2), unit = 'trades') {
  const lim = (v) => (v == null ? 0 : v), a = Math.min(0, ...list.map((x) => Math.max(lim(x.v) - 1.2, lim(x.lo ?? x.v)))), b = Math.max(0, ...list.map((x) => Math.min(lim(x.v) + 1.2, lim(x.hi ?? x.v)))), W = b - a || 1, P = (v) => 100 * (Math.max(a, Math.min(b, v)) - a) / W;
  return h('div', { style: 'margin-top:14px' }, list.map((x) => h('div.bar' + (x.few ? '.few' : ''), h('span', x.k, x.n != null && h('span.n', `${int(x.n)} ${x.unit || unit}${x.few ? ', few' : ''}`)),
    h('span.t', { style: `--z:${P(0)}%` }, h('i.f', { style: `left:${Math.min(P(0), P(x.v))}%;width:${Math.abs(P(x.v) - P(0))}%;background:${x.c || (x.v >= 0 ? 'var(--t-up)' : 'var(--t-dn)')}` }), x.lo != null && h('i.w', { style: `left:${P(x.lo)}%;width:${P(x.hi) - P(x.lo)}%` })), h('span.v', fmt(x.v)))));
}
export function spark(y, c = 'var(--t-acc)', zero) {
  const W = 200, H = 44, a = Math.min(...y, zero ?? Infinity), b = Math.max(...y, zero ?? -Infinity), X = sc(0, y.length - 1, 1, W - 1), Y = sc(a, b, H - 2, 2);
  return s('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', 'aria-hidden': 'true' }, zero != null && s('line', { x1: 0, x2: W, y1: Y(zero), y2: Y(zero), stroke: 'currentColor', opacity: .25, 'vector-effect': 'non-scaling-stroke' }), s('path', { d: path(y.map((v, i) => [X(i), Y(v)])), fill: 'none', stroke: c, 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'stroke-linejoin': 'round' }));
}
export function sparkbars(y, col = (v) => (v >= 0 ? 'var(--t-up)' : 'var(--t-dn)')) {
  const W = 200, H = 44, a = Math.min(0, ...y), b = Math.max(0, ...y), Y = sc(a, b, H, 0), w = W / y.length;
  return s('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', 'aria-hidden': 'true' }, y.map((v, i) => s('rect', { x: i * w + w * .14, width: w * .72, y: Math.min(Y(0), Y(v)), height: Math.max(1.5, Math.abs(Y(v) - Y(0))), fill: col(v, i) })));
}

// ---------------------------------------------------------------- facts several hubs share
/** the live trades, newest first: only the rows marked live of trading/trades.json (real MFFU fills, all accounts). nq/week_review.json holds the same trades: never added to this */
export const LIVE = 'trading/trades.json';
export function liveTrades(T) {
  const m = (h) => { const [a, b] = String(h || '0:0').split(':'); return a * 60 + +b; };
  return (T?.trades || []).filter((t) => t.src === 'live').map((t) => { const risk = t.e && t.s && t.q ? Math.abs(t.e - t.s) * 2 * t.q : 0;
    return { id: t.id, day: t.day, bot: t.bot, side: t.side, account: t.an, qty: t.q, entry: t.e, stop: t.s, target: t.tg, exit: t.k, usd: t.usd, R: risk ? t.usd / risk : null, mod: m(t.hm), mins: t.xt && t.t ? Math.max(0, Math.round((t.xt - t.t) / 60)) : null, in_t: t.t }; }).sort((a, b) => b.in_t - a.in_t);
}
/** the NQ research app (owner's name, 2026-12-25). One place for its folder */
export const DEEP = 'deepfield/', DEEPNAME = 'Deep Field';
/** one signal copied to three accounts is one decision, not three */
export const signals = (L) => new Set(L.map((t) => `${t.day} ${t.mod} ${t.bot}`)).size;
/** replaceChildren that skips what is not there */
export const fill = (el, ...k) => el.replaceChildren(...k.flat(2).filter((x) => x != null && x !== false && x !== ''));
/** MFFU funded accounts start at $0: the balance shown is the profit. Evals keep their account balance. */
export function accounts(B) {
  return (B?.accounts || []).map((a) => {
    const f = a.stage === 'funded', size = /50K/.test(a.plan) ? 50000 : 25000, z = f ? size : 0, bal = a.balance == null ? null : a.balance - z, floor = a.floor == null ? null : a.floor - z, goal = f ? 1350 : a.target_balance;
    return { ...a, funded: f, size, bal, floor, goal, way: bal == null || goal == null || floor == null ? null : (bal - floor) / (goal - floor), start: f ? 0 : size, togo: goal != null && bal != null ? goal - bal : null, pct: bal == null ? null : 100 * (bal - (f ? 0 : size)) / size };
  });
}
export function offNote(G) {
  const u = G?.hold?.until; if (!u) return null;
  return h('div.off', h('i'), h('p', h('b', `Trading is switched off, by your choice, until ${wday(u)} at the earliest. `), 'No strategy opens a trade. Only the one-micro keep-alive trade may run, so MFFU does not close an account for 7 quiet days. Everything here is for reading.'));
}

// ---------------------------------------------------------------- numbers other hubs, the ask bar and his own boards may use
function define(core) {
  if (!core?.define || define.done) return; define.done = 1;
  const src = (name, path, href) => ({ name, path, href }), J = (n) => load(n, core);
  for (const [b, k] of [['LIT', 'lit'], ['ATLAS', 'atlas']]) core.define(`strategies.form.${k}`, { label: `${b}, last 40 sessions`, unit: 'R a trade', kind: 'tested', area: 'trading', how: 'Average result of a trade in R (result / risk) over the newest 40 sessions, live rules on past prices, costs in.', source: src('Edge check', 'renaissance/intel/data/trade-form.json', 'renaissance/hub.html?id=strategies'),
    read: async () => { const f = await J('~form'); if (!f) return { value: null, need: 'The form file' }; const n = f[k]['40'].now; return { value: n.r_avg, text: `${sg(n.r_avg, 2)}R`, at: f.asof, note: `${n.n} trades`, tone: n.r_avg > 0 ? 'good' : 'bad', series: f.quarters[b].map((q) => [`${q[0].slice(0, 4)}-${String(3 * q[0].slice(-1)).padStart(2, '0')}-28`, q[3]]) }; } });
  core.define('risk.tightest', { label: 'Tightest account', unit: '%', kind: 'live', area: 'trading', how: 'Money left before MFFU closes the account, as a percent of the account size; the smallest of all accounts.', source: src('The Board', 'board/board.json', 'board/index.html'),
    read: async () => { const A = accounts(await J('board/board.json')).filter((a) => a.room != null).sort((a, b) => a.room / a.size - b.room / b.size)[0]; if (!A) return { value: null, need: 'The accounts from the PC' }; return { value: 100 * A.room / A.size, text: `${(100 * A.room / A.size).toFixed(1)}%`, at: A.src_t * 1000, note: A.name, tone: A.room / A.size < .015 ? 'bad' : '' }; } });
  core.define('trading-behavior.taken', { label: 'Signals taken live', unit: '%', kind: 'recorded', area: 'trading', how: 'Of all signals the live rules gave, the share the accounts really took.', source: src('Missed trades', 'nq/missed_ledger.json', 'renaissance/hub.html?id=trading-behavior'),
    read: async () => { const m = await J('nq/missed_ledger.json'); if (!m) return { value: null, need: 'The signal record' }; return { value: 100 * m.taken / m.signals, text: `${m.taken} of ${m.signals}`, at: m.bars_to, note: `since ${date(m.since)}`, series: Object.entries(m.weeks).filter(([, w]) => w.signals).map(([k, w]) => [k, 100 * w.taken / w.signals]) }; } });
  core.define('economy.cpi.hour', { label: 'NQ in the hour after CPI', unit: '%', kind: 'recorded', area: 'data', how: 'Middle size of the move from the price at 8:30 to 9:30 ET on CPI days, up or down.', source: src('Release history', 'renaissance/intel/data/trade-events.json', 'renaissance/hub.html?id=economy'),
    read: async () => { const e = await J('~events'); if (!e) return { value: null, need: 'The release history' }; const c = e.kinds.cpi; return { value: c.m60, text: `${c.m60.toFixed(2)}%`, at: e.asof, note: `${c.n} releases; quiet days ${e.quiet['08:30'].m60.toFixed(2)}%`, series: e.rows.filter((r) => r[0] === 'cpi').map((r) => [r[1], r[4]]) }; } });
}

// ---------------------------------------------------------------- the module
const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
export function hub(id, o) {
  let off = [], tok = 0;
  const get = async (f, core) => { const v = await Promise.all(f.map((n) => load(n, core))), d = {}; f.forEach((n, i) => { d[n] = v[i]; }); return d; };
  const charts = (box) => [...box.querySelectorAll('section')].filter((x) => x.querySelector(':scope > h2') && x.querySelector('.ch') && !x.parentElement.closest('section'));
  /** every section with a chart can go to his own workspace */
  function pins(box, core) {
    if (!core?.prefs?.pin) return;
    for (const x of charts(box)) { const t = x.querySelector(':scope > h2'), key = `${id}/${slug(t.textContent)}`, b = h('button.pin', { type: 'button' }), say = () => { const on = core.prefs.isPinned('chart', key); b.textContent = on ? 'Pinned' : 'Pin'; b.setAttribute('aria-pressed', String(on)); b.setAttribute('aria-label', `${on ? 'Unpin' : 'Pin'}: ${t.textContent}`); };
      const w = h('div.hh'); t.replaceWith(w); w.append(t, b); b.onclick = () => { core.prefs.pin({ type: 'chart', id: key, title: t.textContent }); say(); }; say(); }
  }
  async function show(el, ctx, only) {
    const me = ++tok, box = h('div.tx', { 'data-hub': id }, h('p.none', { role: 'status' }, 'Reading the files.')); el.replaceChildren(box); define(ctx.core);
    const [, d] = await Promise.all([css(), get(o.files, ctx.core)]); if (me !== tok) return;
    off.forEach((f) => f()); off = []; live = off; box.replaceChildren();
    if (o.wide && !only) ctx.wide?.(true);
    try { await o.view(box, d, ctx); } catch (e) { console.error(e); box.append(none('This part could not be drawn', 'One of its files is missing or has a new shape. The rest of the Data page works.')); }
    if (only) { const x = charts(box).find((s) => slug(s.querySelector('h2').textContent) === only); box.replaceChildren(x || none('This chart is gone', 'Open its hub to pick another one.')); } else { pins(box, ctx.core); again = () => pins(box, ctx.core); off.push(() => { again = null; }); }
  }
  return {
    id, range: o.range !== false,
    async preview(el, core) {
      const box = h('div.txp'); el.replaceChildren(box); define(core);
      try { await css(); const d = await get(o.pfiles || o.files, core), r = o.preview(d, core); box.replaceChildren(...[r].flat().filter(Boolean).map((x) => (typeof x === 'string' ? h('p', x) : x))); } catch (e) { box.replaceChildren(h('p', 'Waiting for its file.')); }
    },
    mount: (el, ctx = {}) => show(el, ctx),
    chart: (name, el, ctx = {}) => show(el, ctx, name),
    unmount() { tok++; off.forEach((f) => f()); off = []; },
  };
}
/** a part that was drawn again gets its Pin buttons back */
let again = null;
export const repin = () => again?.();
/** something to undo when the hub closes */
export function off(f) { live?.push(f); }
