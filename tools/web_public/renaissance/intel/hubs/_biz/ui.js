/* DATA hubs, business / planner / money: the drawing kit (lane d-biz). Text goes in as text, never as markup. Nothing here sends anything. */
import * as D from './data.js';
import { SCHEMA } from './schema.js';
const doc = document, NS = 'http://www.w3.org/2000/svg';
export const { P, F } = D;
export const $$ = F.money;
export const pct = (v, d = 0) => (v == null || !Number.isFinite(v) ? 'not yet' : `${(v * 100).toFixed(d)}%`);
export const n0 = (v) => (v == null ? 'not yet' : Math.round(v).toLocaleString('en-US'));
export const dur = (m) => (m >= 60 ? `${Math.round(m / 6) / 10} h` : `${Math.round(m)} min`);
export const cap = (t) => { t = String(t || ''); return t.charAt(0).toUpperCase() + t.slice(1); };
export const plural = (n, w, many) => `${n0(n)} ${n === 1 ? w : many || w + 's'}`;
function put(e, kids) { for (const k of kids.flat(9)) if (k != null && k !== false && k !== '') e.append(k.nodeType ? k : String(k)); return e; }
export function h(t, a, ...kids) {
  const [tag, ...cls] = t.split('.'), e = doc.createElement(tag || 'div'); if (cls.length) e.className = cls.join(' ');
  if (a != null && (typeof a !== 'object' || a.nodeType || Array.isArray(a))) { kids.unshift(a); a = null; }
  for (const [k, v] of Object.entries(a || {})) { if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'style' && typeof v === 'object') for (const [p, x] of Object.entries(v)) e.style.setProperty(p, x); else if (k in e && k !== 'list' && typeof v !== 'string') e[k] = v; else e.setAttribute(k, v); }
  return put(e, kids);
}
export function s(t, a, ...kids) { const e = doc.createElementNS(NS, t); for (const [k, v] of Object.entries(a || {})) if (v != null) e.setAttribute(k, typeof v === 'number' ? Math.round(v * 100) / 100 : v); return put(e, kids); }

/* ------------------------------------------------------------------ the kind of a number, on every number */
const WORD = { yours: 'yours', recorded: 'recorded', estimate: 'estimate', simulated: 'simulated' };
export const tag = (k) => h('span.bz-tag.is-' + k, WORD[k] || k);
/** a figure: tap it and it says where it comes from and how it is worked out */
export function fig(label, value, kind, how, o = {}) {
  const w = h('p.bz-how', { hidden: true }, how), b = h('button.bz-fig' + (o.big ? '.is-big' : '') + (o.tone ? '.t-' + o.tone : ''), { type: 'button', 'aria-expanded': 'false', onclick: () => { w.hidden = !w.hidden; b.setAttribute('aria-expanded', String(!w.hidden)); } },
    h('span.l', label), h('b.v', value), o.sub && h('span.s', o.sub), tag(kind));
  return h('div.bz-figw', b, w);
}
export const figs = (...f) => h('div.bz-figs', f);
export const sec = (title, sub, ...kids) => h('section.bz-sec', h('h2', title), sub && h('p.bz-sub', sub), kids);
export const p = (t, c) => h('p' + (c ? '.' + c : ''), t);
export const link = (href, t) => h('a.bz-btn', { href }, t);
export const btn = (t, on, c) => h('button.bz-btn' + (c ? '.' + c : ''), { type: 'button', onclick: on }, t);
export const src = (t) => h('p.bz-src', t);
/** links from hub.html (renaissance/) */
export const PAGE = { planner: ['planner.html', 'Open the Planner'], money: ['money.html', 'Open Money'], offers: ['../agency/offers/index.html', 'Open Offers'], crm: ['../agency/index.html', 'Open the Agency'], calls: ['../agency/call.html', 'Open the call copilot'], leads: ['../agency/leads/index.html', 'Open the lead list'], personal: ['personal.html', 'Open Personal'], journal: ['../journal/index.html', 'Open the journal'] };
export const open = (k) => link(...PAGE[k]);
/** the first step of a hub with nothing in it yet: what to do, and what he will then see. The drawing is an outline, never numbers. */
export function first({ title, line, steps, see, actions, art }) {
  return h('section.bz-first', art && h('div.bz-art', { 'aria-hidden': 'true' }, art), h('h2', title), p(line, 'bz-lead'),
    steps && h('ol.bz-steps', steps.map((x) => h('li', x))), h('div.bz-acts', actions), see && h('div.bz-see', h('h3', 'Then you will see'), h('ul', see.map((x) => h('li', x)))));
}
/* ------------------------------------------------------------------ outlines for the first steps */
export const ART = {
  bars: () => s('svg', { viewBox: '0 0 320 110' }, [30, 46, 38, 62, 56, 78, 70, 92].map((v, i) => s('rect', { x: 8 + i * 39, y: 104 - v, width: 24, height: v, rx: 4, class: 'gh', style: `--i:${i}` })), s('path', { d: 'M0 105H320', class: 'ax' })),
  fan: () => s('svg', { viewBox: '0 0 320 110' }, s('path', { d: 'M4 84C90 80 200 60 316 8L316 92C200 90 90 88 4 84Z', class: 'gf' }), s('path', { d: 'M4 84C90 80 200 72 316 50', class: 'gl' })),
  dots: () => s('svg', { viewBox: '0 0 320 110' }, Array.from({ length: 84 }, (_, i) => s('circle', { cx: 12 + Math.floor(i / 7) * 27, cy: 10 + (i % 7) * 15, r: 4.5, class: (i * 7) % 5 > 1 ? 'gh' : 'go', style: `--i:${i / 9}` }))),
  lanes: () => s('svg', { viewBox: '0 0 320 110' }, [[6, 250], [60, 254], [120, 110], [170, 146]].map(([x, w], i) => s('rect', { x, y: 10 + i * 25, width: w, height: 12, rx: 6, class: 'gh', style: `--i:${i}` }))),
  dial: () => s('svg', { viewBox: '0 0 320 110' }, Array.from({ length: 24 }, (_, i) => { const a = i / 24 * 6.283 - 1.57, r = 26 + ((i * 5) % 9) * 2.6; return s('path', { d: `M${160 + 20 * Math.cos(a)} ${55 + 20 * Math.sin(a)}L${160 + r * Math.cos(a)} ${55 + r * Math.sin(a)}`, class: 'gl w', style: `--i:${i / 4}` }); })),
  funnel: () => s('svg', { viewBox: '0 0 320 110' }, [300, 220, 150, 96, 52].map((w, i) => s('rect', { x: 160 - w / 2, y: 4 + i * 21, width: w, height: 16, rx: 5, class: 'gh', style: `--i:${i}` }))),
  map: () => s('svg', { viewBox: '0 0 320 110' }, s('path', { d: 'M160 4V106M6 55H314', class: 'ax' }), [[60, 26, 9], [96, 74, 6], [210, 22, 13], [262, 40, 7], [230, 82, 8]].map(([x, y, r], i) => s('circle', { cx: x, cy: y, r, class: 'gh', style: `--i:${i}` }))),
  page: () => s('svg', { viewBox: '0 0 320 110' }, s('rect', { x: 84, y: 4, width: 152, height: 102, rx: 10, class: 'go' }), [104, 88, 110, 60].map((w, i) => s('path', { d: `M104 ${28 + i * 18}H${104 + w}`, class: 'gl', style: `--i:${i}` }))),
};

/* ------------------------------------------------------------------ charts: one line under the chart reads out the mark he touches */
export function chart(svg, rest, o = {}) {
  const cap = h('p.bz-cap', { 'aria-live': 'polite' }, rest), box = h('figure.bz-chart', { 'aria-label': o.label || rest }, svg, cap, o.legend);
  const hit = (e) => { const m = (doc.elementFromPoint(e.clientX, e.clientY) || e.target).closest('[data-tip]'); if (!m || !box.contains(m)) return; box.querySelectorAll('.is-hit').forEach((x) => x.classList.remove('is-hit')); m.classList.add('is-hit'); cap.textContent = m.dataset.tip; };
  svg.addEventListener('pointerdown', hit); svg.addEventListener('pointermove', hit); svg.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') { cap.textContent = rest; box.querySelectorAll('.is-hit').forEach((x) => x.classList.remove('is-hit')); } });
  return box;
}
export const legend = (L) => h('div.bz-leg', L.map(([c, t]) => h('span', h('i', { style: { background: `var(--c${c})` } }), t)));
export const short$ = (v) => { const a = Math.abs(v), t = a >= 1e6 ? `${(a / 1e6).toFixed(1)}M` : a >= 1e4 ? `${Math.round(a / 1e3)}k` : a >= 1e3 ? `${(a / 1e3).toFixed(1).replace('.0', '')}k` : String(Math.round(a)); return (v < 0 ? '−$' : '$') + t; };
const nice = (v) => { if (v <= 0) return 1; const k = 10 ** Math.floor(Math.log10(v)); return [1, 1.5, 2, 3, 4, 5, 7.5, 10].map((m) => m * k).find((x) => x >= v); };
/** stacked columns: rows [{ label, tip, dim, v: [a, b, ...] }]; down = values drawn below the line */
export function cols(rows, o = {}) {
  const W = 340, H = o.h || 168, L = 38, B = 20, T = 8, up = o.int ? 2 * Math.ceil(Math.max(2, ...rows.map((r) => D.sum(r.v))) / 2) : nice(Math.max(1, ...rows.map((r) => D.sum(r.v)))), dn = o.down ? nice(Math.max(1, ...rows.map((r) => D.sum(r.down || [0])))) : 0, k = (H - T - B) / (up + dn), y0 = T + up * k, w = (W - L) / rows.length, bw = Math.min(24, w * 0.62), fm = o.fmt || short$;
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img' });
  for (const v of [up, up / 2, 0].concat(dn ? [-dn] : [])) g.append(s('path', { d: `M${L} ${y0 - v * k}H${W}`, class: v ? 'gr' : 'ax' }), s('text', { x: L - 6, y: y0 - v * k + 4, class: 'tk e' }, fm(v)));
  const every = Math.ceil(rows.length / 7);
  rows.forEach((r, i) => {
    const x = L + i * w + (w - bw) / 2, q = s('g', { 'data-tip': r.tip, class: 'mk' + (r.dim ? ' dim' : '') }, s('rect', { x: L + i * w, y: T, width: w, height: H - T, fill: 'transparent' })); let y = y0;
    r.v.forEach((v, j) => { const hh = v * k; if (hh > 0.4) { q.append(s('path', { d: bar(x, y - hh + (y < y0 ? 0 : 0), bw, Math.max(1, hh - (y < y0 ? 2 : 0)), j === last(r.v)), style: `fill:var(--c${(o.c || [1, 2, 3, 4])[j]})` })); y -= hh; } });
    (r.down || []).forEach((v) => { if (v * k > 0.4) q.append(s('path', { d: `M${x} ${y0 + 2}h${bw}v${Math.max(0, v * k - 4)}q0 4 -4 4h${-(bw - 8)}q-4 0 -4 -4z`, style: `fill:var(--c${o.dc || 4})` })); });
    g.append(q); if ((rows.length - 1 - i) % every === 0) g.append(s('text', { x: L + i * w + w / 2, y: H - 4, class: 'tk m' }, r.label));
  });
  return chart(g, o.rest || 'Touch a column to read it.', { legend: o.legend && legend(o.legend) });
}
const last = (v) => { for (let i = v.length - 1; i >= 0; i--) if (v[i] > 0) return i; return 0; };
const bar = (x, y, w, hh, top) => { const r = top ? Math.min(4, hh, w / 2) : 0; return `M${x} ${y + hh}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${y + hh}Z`; };
/** a line with a low-high band: { lo, mid, hi, base } arrays, tips [text] */
export function fan({ lo, mid, hi, base, tips, labels }, o = {}) {
  const W = 340, H = o.h || 180, L = 42, B = 20, T = 10, all = [lo, mid, hi, base].filter(Boolean).flat(), mx = Math.max(0, ...all), mn = Math.min(0, ...all), top = mx > 0 ? nice(mx) : 0, bot = mn < 0 ? -nice(-mn) : 0, sp = top - bot || 1, X = (i) => L + 4 + (W - L - 12) * (mid.length > 1 ? i / (mid.length - 1) : 0.5), Y = (v) => T + (H - T - B) * (top - v) / sp, fm = o.fmt || short$;
  const path = (a) => a.map((v, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('');
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img' });
  for (const v of [...new Set([top, (top + bot) / 2, bot, 0])]) g.append(s('path', { d: `M${L} ${Y(v)}H${W}`, class: v ? 'gr' : 'ax' })); for (const v of [...new Set([top, bot, 0])]) g.append(s('text', { x: L - 6, y: Y(v) + 4, class: 'tk e' }, fm(v)));
  if (lo && hi) g.append(s('path', { d: path(hi) + lo.map((v, i) => [i, v]).reverse().map(([i, v]) => `L${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('') + 'Z', class: 'band' }));
  if (base) g.append(s('path', { d: path(base), class: 'ln base' }));
  g.append(s('path', { d: path(mid), class: 'ln' }), s('circle', { cx: X(mid.length - 1), cy: Y(mid[mid.length - 1]), r: 4.5, class: 'pt' }));
  const st = (W - L) / mid.length; mid.forEach((v, i) => g.append(s('g', { 'data-tip': tips[i], class: 'mk' }, s('rect', { x: X(i) - st / 2, y: 0, width: st, height: H - B, fill: 'transparent' }), s('path', { d: `M${X(i)} ${T}V${H - B}`, class: 'cx' }), s('circle', { cx: X(i), cy: Y(v), r: 4, class: 'cx' }))));
  labels.forEach((t, i) => t && g.append(s('text', { x: X(i), y: H - 4, class: 'tk ' + (i === 0 ? '' : i === labels.length - 1 ? 'e' : 'm') }, t)));
  return chart(g, o.rest || 'Slide along the chart to read a month.', { legend: o.legend });
}
/** ranked rows with a bar: [{ label, sub, v, text, c, on }] */
export function ranks(rows, o = {}) {
  const mx = Math.max(1e-9, ...rows.map((r) => Math.abs(r.v)));
  return h('div.bz-ranks', rows.map((r) => h(r.on ? 'button.r' : 'div.r', { type: r.on ? 'button' : null, onclick: r.on }, h('span.a', h('b', cap(r.label)), r.sub && h('small', r.sub)), h('span.n', r.text), h('i', { style: { '--w': `${Math.max(1.5, Math.abs(r.v) / mx * 100)}%`, '--k': `var(--c${r.v < 0 ? 4 : r.c || o.c || 1})` } }))));
}
/** one bar split in shares, 2 px apart: [[label, value, color]] */
export function split(parts, fmt = $$) {
  const L = parts.filter((x) => x[1] > 0), t = D.sum(L, (x) => x[1]);
  return h('div.bz-split', h('div.b', L.map(([l, v, c]) => h('i', { style: { flex: String(v / t), background: `var(--c${c})` }, title: l }))), h('div.k', L.map(([l, v, c]) => h('span', h('i', { style: { background: `var(--c${c})` } }), h('b', l), ` ${fmt(v)}, ${Math.round(v / t * 100)}%`))));
}
export const meter = (v, c = 1) => h('span.bz-meter', { style: { '--w': `${Math.max(0, Math.min(100, v))}%`, '--k': `var(--c${c})` } });
/** sliders: [[key, label, min, max, step, value, format]] -> { el, v } ; on(v) on every move */
export function sliders(defs, on) {
  const v = Object.fromEntries(defs.map((d) => [d[0], d[5]]));
  const el = h('div.bz-sl', defs.map(([k, l, lo, hi, st, val, f]) => { const out = h('output', f(val)), i = h('input', { type: 'range', min: String(lo), max: String(Math.max(hi, val)), step: String(st), value: String(val), 'aria-label': l, oninput: () => { v[k] = Number(i.value); out.textContent = f(v[k]); paint(); on(v, k); } }); const paint = () => i.style.setProperty('--p', String((i.value - lo) / (Math.max(hi, val) - lo))); paint(); return h('label', h('span', l, out), i); }));
  return { el, v };
}
/** the written name of a picked value */
export const plat = (kind, v) => { const f = SCHEMA[kind].f.find((x) => x.k === 'platform'), o = f && f.o.find((x) => x[0] === v); return o ? o[1] : cap(v); };
export const chips = (items, on, cur) => h('div.bz-chips', { role: 'group' }, items.map(([k, l]) => h('button', { type: 'button', 'aria-pressed': String(k === cur), onclick: () => on(k) }, l)));

/* ------------------------------------------------------------------ his own entries: read, write, form */
const ls = () => window.localStorage;
export function readOwn() { try { return D.cleanOwn(JSON.parse(ls().getItem(D.KEY) || 'null')); } catch (e) { return D.blankOwn(); } }
export function writeOwn(own) {
  try { const old = ls().getItem(D.KEY); if (old) { try { JSON.parse(old); } catch (e) { ls().setItem(D.BAD, old); } } ls().setItem(D.KEY, JSON.stringify(own)); window.dispatchEvent(new CustomEvent('intel-biz')); return true; } catch (e) { toast('This phone did not let the page save. Private browsing does that. Nothing was changed.'); return false; }
}
export function setNum(k, v) { const o = readOwn(); o.set[k] = v; try { ls().setItem(D.KEY, JSON.stringify(o)); } catch (e) { /* the slider still works for this visit */ } }
export function put1(kind, raw) { const o = readOwn(), e = D.normEntry(kind, { ...raw, at: Date.now() }); if (!e) return null; const i = o[kind].findIndex((x) => x.id === e.id); if (i >= 0) o[kind][i] = e; else o[kind].push(e); return writeOwn(o) ? e : null; }
export function del1(kind, id) { const o = readOwn(), e = o[kind].find((x) => x.id === id); if (!e) return; o[kind] = o[kind].filter((x) => x.id !== id); if (writeOwn(o)) toast(`The ${SCHEMA[kind].name} was deleted.`, 'Undo', () => put1(kind, e)); }
let tEl = null, tT = 0;
export function toast(t, act, on) { if (tEl) tEl.remove(); clearTimeout(tT); tEl = h('div.bz-toast', { role: 'status' }, h('span', t), act && h('button', { type: 'button', onclick: () => { tEl.remove(); on(); } }, act)); doc.body.append(tEl); tT = setTimeout(() => tEl.remove(), act ? 7000 : 4000); }
export function sheet(title, ...kids) {
  const d = h('dialog.bz-sheet', { 'aria-label': title }, h('header', h('h2', title), h('button.x', { type: 'button', 'aria-label': 'Close', onclick: () => d.close() }, '×')), kids);
  d.addEventListener('close', () => d.remove()); d.addEventListener('click', (e) => { if (e.target === d) d.close(); }); doc.body.append(d); d.showModal(); return d;
}
/** the entry form of a kind; e = the entry to change, pre = values to start with */
export function form(kind, e, pre) {
  const sc = SCHEMA[kind], v = { ...(pre || {}), ...(e || {}) }, today = P.dayOf(new Date()), names = new Set([...readOwn().touches, ...readOwn().invoices, ...readOwn().time].map((x) => x.client).filter(Boolean)), err = h('p.bz-err', { role: 'alert' });
  try { for (const c of D.OFF.normState(JSON.parse(ls().getItem('agency.offers.v1') || 'null')).clients) names.add(c.name); } catch (x) { /* no offers yet */ }
  const inp = {}, f = h('form.bz-form', { novalidate: true, onsubmit: (ev) => {
    ev.preventDefault(); const raw = { id: e && e.id }; for (const x of sc.f) raw[x.k] = inp[x.k].value;
    const bad = sc.f.find((x) => x.need && !String(raw[x.k]).trim()); if (bad) { err.textContent = `Fill in "${bad.l}" first.`; inp[bad.k].focus(); return; }
    if (put1(kind, raw)) { dl.close(); toast(e ? 'Changed.' : 'Saved on this phone.'); } else err.textContent = 'One of the values could not be read. Check the numbers and the date.';
  } }, sc.f.map((x) => {
    const val = v[x.k] != null && v[x.k] !== '' ? String(v[x.k]) : x.now && !e ? today : '', a = { name: x.k, placeholder: x.ph || null, autocomplete: 'off' }; let i;
    if (x.t === 'pick') { i = h('select', { name: x.k }, h('option', { value: '' }, x.need ? 'Choose one' : 'Not said'), x.o.map(([k, l]) => h('option', { value: k }, l))); i.value = val; }
    else if (x.t === 'long') { i = h('textarea', { ...a, rows: '2' }); i.value = val; }
    else { i = h('input', { ...a, type: x.t === 'day' ? 'date' : x.t === 'time' ? 'time' : x.t === 'url' ? 'url' : 'text', inputmode: ['usd', 'int', 'pct'].includes(x.t) ? 'decimal' : null, list: x.k === 'client' ? 'bz-clients' : null }); if (x.k === 'client') i.setAttribute('list', 'bz-clients'); i.value = val; }
    inp[x.k] = i; return h('label', { class: x.t === 'long' || x.t === 'text' || x.t === 'url' ? 'full' : '' }, h('span', x.l), i);
  }), h('datalist', { id: 'bz-clients' }, [...names].map((n) => h('option', { value: n }))), err, h('div.bz-acts.full', h('button.bz-btn.go', { type: 'submit' }, e ? 'Save changes' : 'Save'), e && btn('Delete', () => { dl.close(); del1(kind, e.id); }, 'no')));
  const dl = sheet(e ? `Change the ${sc.name}` : sc.add, p('Stays on this phone.', 'bz-src'), f); return dl;
}
export const addBtn = (kind, pre, label) => btn(label || SCHEMA[kind].add, () => form(kind, null, pre), 'go');
/** his entries of a kind, newest first, tap to change */
export function entries(kind, S, line, n = 6) {
  const L = S.own[kind].slice().sort((a, b) => (b.day || b.from || b.made || '').localeCompare(a.day || a.from || a.made || '') || b.at - a.at); if (!L.length) return null;
  const box = h('div.bz-list'), row = (e) => { const [a, b, c] = line(e); return h('button.r', { type: 'button', onclick: () => form(kind, e) }, h('span', h('b', a), b && h('small', b)), c && h('em', c)); };
  box.append(...L.slice(0, n).map(row)); if (L.length > n) { const m = btn(`Show all ${L.length}`, () => { m.replaceWith(...L.slice(n).map(row)); }); box.append(m); } return box;
}
export function dataFoot(S, kinds) {
  const n = D.sum(kinds, (k) => S.own[k].length), any = D.sum(Object.keys(SCHEMA), (k) => S.own[k].length), file = h('input', { type: 'file', accept: '.json,application/json', hidden: true, onchange: async () => { const f = file.files[0]; if (!f) return; const r = f.size > 8e6 ? { ok: false, error: 'That file is too big to be an export from here.' } : D.importOwn(await f.text(), readOwn()); if (!r.ok) toast(r.error); else if (writeOwn(r.own)) toast(`${r.added} added, ${r.updated} updated. Nothing was removed.`); file.value = ''; } });
  return h('div.bz-foot', p(n ? `${plural(n, 'entry', 'entries')} of yours in this hub. They live on this phone only: export a copy now and then.` : 'What you type here stays on this phone. Moving from another phone? Import its copy.'), h('div.bz-acts', any > 0 && btn('Export all', () => { const a = h('a', { href: URL.createObjectURL(new Blob([D.exportOwn(readOwn(), S.today)], { type: 'application/json' })), download: `olympus-hub-entries-${S.today}.json` }); doc.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000); }), btn('Import', () => file.click()), file));
}

/* ------------------------------------------------------------------ the site's public files (read once, a missing one is just missing) */
const FILES = { truth: '../../../../money/truth.json', leads: '../../../../agency/leads.json', town: '../../../../agency/leads/leads.json', offers: '../../../../agency/offers/offers.json', roi: '../../../../nq/roi_ledger.json', todo: '../../../../business/decisions.json' }, got = {}, wait = {};
export function files(keys) {
  return Promise.all((keys || []).map((k) => wait[k] || (wait[k] = fetch(new URL(FILES[k], import.meta.url), { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((j) => { got[k] = k === 'leads' && j ? D.CRM.normData(j) : j; }).catch(() => { got[k] = null; delete wait[k]; }))));
}
export const snap = () => D.collect((k) => ls().getItem(k), Date.now(), got);
let sheetIn = null;
/** the look first, then the page: resolves when the stylesheet is in (or after 2 s, so a lost file never hides his numbers) */
function css() { return sheetIn || (sheetIn = new Promise((done) => { const l = h('link', { rel: 'stylesheet', href: new URL('./biz.css?v=1', import.meta.url).href, 'data-bz': '1', onload: done, onerror: done }); doc.head.append(l); setTimeout(done, 2000); })); }

/* ------------------------------------------------------------------ the days the shell's range picker asks for */
export function rangeOf(r, today) {
  const d = (x) => (x == null || x === '' ? '' : typeof x === 'number' ? P.dayOf(new Date(x < 1e11 ? x * 1000 : x)) : x instanceof Date ? P.dayOf(x) : P.validDay(String(x).slice(0, 10)) ? String(x).slice(0, 10) : '');
  let from = r ? d(r.from) : '', to = (r && d(r.to)) || today; const n = r && Number(r.days); if (!from && n > 0) from = P.addDays(to, 1 - n);
  if (from && from < '2020-01-01') from = ''; const len = from ? P.daysBetween(from, to) + 1 : 0;
  return { from, to, days: len, label: (r && r.label) || (from ? `${P.dayShort(from)} to ${P.dayShort(to)}` : 'all time'), prev: from ? { from: P.addDays(from, -len), to: P.addDays(from, -1) } : null };
}
/** def: { acc: category 4 | 5 | 6 | 8, look, files: [], kinds: [] (his entry kinds), glance(S) -> { v, l, k, spark }, draw(S, ctx, R) -> nodes } */
export function hub(id, def) {
  let live = null;
  const M = {
    id, def, range: def.range === true,
    async preview(el, core) {
      await Promise.all([css(), files(def.files)]); let g = null; try { g = def.glance(snap()); } catch (e) { g = null; }
      const L = g && g.spark && g.spark.some((x) => x > 0) ? g.spark : null, mx = L ? Math.max(...L) : 1;
      el.replaceChildren(h('div.bz-pre.bz.a' + def.acc, g ? [h('b', g.v), h('span', g.l), L && s('svg', { viewBox: '0 0 100 24', preserveAspectRatio: 'none' }, L.map((v, i) => s('rect', { x: i * 100 / L.length + 0.8, y: 24 - Math.max(1, v / mx * 23), width: 100 / L.length - 1.6, height: Math.max(1, v / mx * 23), rx: 1 }))), tag(g.k)] : [h('span', def.empty || 'Nothing typed yet. Open it for the first step.')])); void core;
    },
    async mount(el, ctx) {
      M.unmount(); const root = h('div.bz.l-' + def.look + '.a' + def.acc), me = { el, ctx, root, dead: false }; live = me; el.replaceChildren(root); const hs = doc.getElementById('hbState'), was = hs ? { state: hs.dataset.state, note: hs.textContent } : null;
      const draw = () => {
        if (me.dead) return; const S = snap(), R = rangeOf((me.ctx && (me.ctx.range || (me.ctx.core && me.ctx.core.range))) || null, S.today); let kids;
        try { kids = def.draw(S, me.ctx || {}, R); } catch (e) { console.error(id, e); kids = [p('This hub could not be drawn from what is saved on this phone. Your entries are untouched.', 'bz-err')]; }
        if (was && me.ctx && me.ctx.head) { let g = null; try { g = def.glance(S); } catch (e) { g = null; } const on = def.mine ? def.mine(S) : !!g; me.ctx.head(on ? { state: 'live', note: g && g.k === 'recorded' ? 'Live: from what was recorded' : 'Live: from what is on this phone' } : was.state === 'live' ? { state: 'partial', note: def.idle || 'Ready. Nothing of yours is on this phone yet' } : was); }
        root.replaceChildren(); put(root, [kids, def.kinds && dataFoot(S, def.kinds)]);
      };
      me.draw = draw; me.on = () => draw(); me.st = (e) => { if (!e.key || /^(ren\.|agency\.|argo\.|journal\.|intel\.biz)/.test(e.key)) draw(); };
      window.addEventListener('intel-biz', me.on); window.addEventListener('storage', me.st);
      await css(); if (me.dead) return;
      let done = false; const fs = files(def.files).then(() => { if (done || !(def.files || []).length) return; done = true; draw(); });
      if ((def.files || []).length) { const t = setTimeout(() => draw(), 900); await fs; clearTimeout(t); } else draw();
    },
    /** the shell may call this when only the range changed */
    update(ctx) { if (live) { if (ctx) live.ctx = ctx; live.draw(); } },
    unmount() { if (!live) return; live.dead = true; window.removeEventListener('intel-biz', live.on); window.removeEventListener('storage', live.st); doc.querySelectorAll('dialog.bz-sheet').forEach((d) => d.close()); live = null; },
  };
  return M;
}
export { D };
