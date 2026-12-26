// The shared kit of the Olympus, JARVIS and Knowledge hubs (lane d-ops). No data of its own: small DOM helpers, the source line every
// number carries, ages, range, and careful readers for this phone's own stores. Text from files is always textContent, never markup.
import { where } from './_names.js?v=1';
const HERE = new URL('.', import.meta.url), SITE = new URL('../../../', HERE);
const V = '1';
let css = null;
/** loads ops.css once and marks the element as this lane's world: cat = 'olympus' | 'jarvis' | 'know' */
export function dress(el, cat, name) {
  if (!css) { css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('ops.css?v=' + V, HERE).href; document.head.appendChild(css); }
  el.classList.add('ox'); el.dataset.ox = cat; if (name) el.dataset.oxHub = name;
  el.replaceChildren(); return el;
}
/** h('div.name', { attrs }, ...children) */
export function h(tag, a, ...kids) {
  const [t, ...cl] = tag.split('.'), e = document.createElement(t || 'div');
  if (cl.length) e.className = cl.join(' ');
  if (a && (typeof a !== 'object' || a.nodeType || Array.isArray(a))) { kids.unshift(a); a = null; }
  for (const [k, v] of Object.entries(a || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'style' && typeof v === 'object') for (const [p, x] of Object.entries(v)) e.style.setProperty(p, x);
    else if (k === 'data') Object.assign(e.dataset, v);
    else e.setAttribute(k, v === true ? '' : v);
  }
  add(e, kids); return e;
}
export function add(e, kids) { for (const k of [kids].flat(9)) if (k != null && k !== false) e.append(k.nodeType ? k : String(k)); return e; }
const NS = 'http://www.w3.org/2000/svg';
export function s(tag, a, ...kids) { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(a || {})) if (v != null) e.setAttribute(k, v); add(e, kids); return e; }

// ---------------------------------------------------------------- files
const cache = new Map();
const pull = (u) => { if (!cache.has(u)) cache.set(u, fetch(u, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null)); return cache.get(u); };
/** ops('history') = intel/data/ops-history.json · site('nq/x.json') = a file of the site; null when it cannot be read */
const BUILT = new Set();                                                   // when our own files were made: a source line then says "read", not "fresh"
export const ops = (n) => pull(new URL('../data/ops-' + n + '.json', HERE).href).then((d) => { if (d && d.at) BUILT.add(d.at); return d; });
export const site = (p) => pull(new URL(p, SITE).href);
export const href = (p) => new URL(p, SITE).href;
/** what the PC said last (the same reader every account page uses); null when it is off or cannot be heard */
export async function pcPost() {
  try {
    if (!window.PC_FEED) await new Promise((ok, no) => { const x = document.createElement('script'); x.src = href('pc_feed.js'); x.onload = ok; x.onerror = no; document.head.appendChild(x); });
    const f = await site('status_feed.json'); if (!f) return null;
    return await Promise.race([PC_FEED.fetchLatest({ feed: f, feedUrl: href('status_feed.json') }), new Promise((r) => setTimeout(() => r(null), 7000))]);
  } catch (_) { return null; }
}
// ---------------------------------------------------------------- this phone (read only unless a hub says so)
export const phone = (k, d = null) => { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (_) { return d; } };
export const phoneRaw = (k) => { try { return localStorage.getItem(k); } catch (_) { return null; } };
const OWN = 'intel.ops.v1';
export const own = { get: (k, d) => { const o = phone(OWN, {}) || {}; return k in o ? o[k] : d; }, set: (k, v) => { const o = phone(OWN, {}) || {}; o[k] = v; try { localStorage.setItem(OWN, JSON.stringify(o)); return true; } catch (_) { return false; } } };

// ---------------------------------------------------------------- time and words
export function T(v) {
  if (v == null || v === '') return null;
  if (v instanceof Date) return +v;
  if (typeof v === 'number') return v < 1e11 ? v * 1000 : v;
  const x = String(v), m = /^(\d{4}-\d\d-\d\d)(?:[T ](\d\d:\d\d)(:\d\d(?:\.\d+)?)?\s*(ET|UTC|Z|[+-]\d\d:?\d\d)?)?$/.exec(x);
  if (!m) { const p = Date.parse(x); return Number.isNaN(p) ? null : p; }
  if (!m[2]) return Date.parse(m[1] + 'T12:00:00-05:00');
  return Date.parse(m[1] + 'T' + m[2] + ':00' + (m[4] === 'ET' ? '-05:00' : !m[4] || m[4] === 'UTC' ? 'Z' : m[4]));
}
const FMT = {};   // building a formatter is the slow part: each kind once for the page
const et = (o) => { const k = JSON.stringify(o); return FMT[k] || (FMT[k] = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', ...o })); };
const DAY_FMT = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' });
export const dayET = (t) => DAY_FMT.format(new Date(T(t)));
export const clock = (t) => et({ hour: 'numeric', minute: '2-digit' }).format(new Date(T(t)));
export const dDay = (d) => et({ month: 'short', day: 'numeric' }).format(new Date(T(d)));
export const dLong = (d) => et({ weekday: 'long', month: 'long', day: 'numeric' }).format(new Date(T(d)));
export const today = () => dayET(Date.now());
export const plus = (d, n) => dayET(T(d) + n * 864e5);
export function ago(t) {
  const m = T(t); if (m == null) return 'no time on it';
  const x = (Date.now() - m) / 60e3;
  if (x < -1) return 'in ' + span(-x); if (x < 1.5) return 'just now'; return span(x) + ' ago';
}
export function span(min) { return min < 90 ? Math.round(min) + ' min' : min < 48 * 60 ? Math.round(min / 60) + ' h' : Math.round(min / 1440) + ' days'; }
export const n0 = (x) => Math.round(x).toLocaleString('en-US');
export const usd = (x, c = 0) => (x < 0 ? '-' : '') + '$' + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: c, maximumFractionDigits: c });
export const pl = (n, w, p) => n0(n) + ' ' + (n === 1 ? w : p || w + 's');
export const bytes = (b) => (b > 1e6 ? (b / 1e6).toFixed(b > 2e7 ? 0 : 1) + ' MB' : n0(b / 1e3) + ' KB');

// ---------------------------------------------------------------- pieces
const KIND = { live: 'Live', recorded: 'Recorded', tested: 'Tested', simulated: 'Simulated', estimate: 'Estimate', yours: 'Yours, on this phone', hand: 'Written by hand' };
/** the line under every number: what kind of number, which file, how old */
export const src = (kind, file, at, how) => h('p.ox-src', h('b', KIND[kind] || kind), ' ' + [where(file), at ? (BUILT.has(at) ? 'read ' : '') + ago(at) : null].filter(Boolean).join(', '), how ? h('span.ox-how', how) : null);
export const sec = (title, note, ...kids) => h('section.ox-sec', h('div.ox-h', h('h2', title), note ? h('span', note) : null), ...kids);
export const lead = (line, sub) => h('header.ox-lead', h('p.ox-line', line), sub ? h('p.ox-sub', sub) : null);
export const empty = (t, x) => h('div.ox-empty', h('b', t), h('p', x));
export const wait = () => h('p.ox-wait', { role: 'status' }, 'Reading the files');
export const light = (st, label) => h('i.ox-light', { data: { s: st }, role: 'img', 'aria-label': label || { ok: 'fine', warn: 'look at it', bad: 'broken', off: 'off', none: 'unknown' }[st] });
/** a row of choice buttons; on(value) when one is tapped */
export function chips(items, val, on, label) {
  const box = h('div.ox-chips', { role: 'group', 'aria-label': label || 'Filter' });
  for (const [v, t, n] of items) box.append(h('button', { type: 'button', 'aria-pressed': String(v === val), onclick(e) { for (const b of box.children) b.setAttribute('aria-pressed', 'false'); e.currentTarget.setAttribute('aria-pressed', 'true'); on(v); } }, t, n != null ? h('small', n0(n)) : null));
  return box;
}
export const search = (ph, on, val) => h('input.ox-find', { type: 'search', placeholder: ph, 'aria-label': ph, value: val || '', autocomplete: 'off', oninput: (e) => on(e.target.value) });
/** a list that shows n rows and grows by a button */
export function more(list, row, n = 12, none = 'Nothing matches.') {
  const box = h('div.ox-more'), ul = h('div.ox-rows'); let at = 0;
  const btn = h('button.ox-btn', { type: 'button', onclick: () => grow() }, 'Show more');
  function grow() { for (const x of list.slice(at, at + n)) ul.append(row(x)); at += n; btn.hidden = at >= list.length; btn.textContent = `Show more (${n0(Math.max(0, list.length - at))} left)`; }
  if (!list.length) return h('p.ox-none', none);
  add(box, [ul, btn]); grow(); return box;
}
/** the range the shell picked, as ET days { from, to, words } */
export function range(ctx) {
  const r = (ctx && ctx.range) || (ctx && ctx.core && ctx.core.range) || {}, v = typeof r === 'function' ? r() : r;
  const from = v.from != null ? dayET(v.from) : '2000-01-01', to = v.to != null ? dayET(v.to) : '2100-01-01';
  return { from, to, words: v.label || v.name || '', has: (d) => { const x = d && String(d).length === 10 ? d : d ? dayET(d) : null; return !!x && x >= from && x <= to; } };
}
/** a saved change's title in plain words: its first clause, without lane names, file names and brackets */
export const plain = (t, n = 90) => { let x = String(t || '').replace(/^FLOW BASE [\w-]+ /, '').replace(/^[a-z]-[a-z-]+: /, '').replace(/^Owner yes [\d-]+: /, 'You said yes: ').replace(/\s*\([^)]*\.(py|md|js|json)[^)]*\)/g, '').split(/; /)[0].trim(); if (x.lastIndexOf('(') > x.lastIndexOf(')')) x = x.slice(0, x.lastIndexOf('(')).trim(); if (x.length > n) x = x.slice(0, n).replace(/[\s,:]+\S*$/, '') + '…'; return x ? x[0].toUpperCase() + x.slice(1) : ''; };
/** true for housekeeping that says nothing to the owner */
export const chore = (t) => /version tags|rebuilt for|checkpoint|^nightly |^merge|bump/i.test(t);
export const norm = (t) => String(t || '').toLowerCase().normalize('NFD').replace(/[^a-z0-9$%.]+/g, ' ').trim();
const STOP = new Set('a an the and or of to in on at for with by is it as be was were this that from into not no vs per my i me do does did what when how if than then any more'.split(' '));
const stem = (w) => (w.length > 5 ? w.replace(/(ing|ed|es|s)$/, '') : w.length > 3 ? w.replace(/s$/, '') : w);
export const words = (t) => norm(t).split(' ').filter((w) => w && !STOP.has(w)).map(stem);
/** rows whose text holds every word he typed, best title match first; text(x) -> [title, rest] */
export function find(list, q, text) {
  const w = words(q); if (!w.length) return list;
  const out = [];
  for (const x of list) { const [a, b] = text(x).map(norm); let sc = 0, all = true; for (const k of w) { const ia = (' ' + a).includes(' ' + k), ib = (' ' + b).includes(' ' + k); if (!ia && !ib) { all = false; break; } sc += ia ? 3 : 1; } if (all) out.push([sc, x]); }
  return out.sort((a, b) => b[0] - a[0]).map((x) => x[1]);
}
/** one preview shape for the landing: a number or words, one line, an optional tiny drawing */
export function peek(el, cat, big, line, art) { dress(el, cat); el.classList.add('ox-peek'); add(el, [art || null, h('b', big), h('span', line)]); return el; }
/** tiny columns: values, highest = full height */
export function cols(vals, o = {}) {
  const w = 100, H = o.h || 28, mx = Math.max(1, ...vals), n = vals.length, g = n > 60 ? 0.25 : 0.8;
  return s('svg', { viewBox: `0 0 ${w} ${H}`, preserveAspectRatio: 'none', class: 'ox-cols', 'aria-hidden': 'true' }, vals.map((v, i) => s('rect', { x: (i * w) / n, width: Math.max(0.3, w / n - g), y: H - Math.max(v ? 1 : 0, (v / mx) * H), height: Math.max(v ? 1 : 0, (v / mx) * H), class: o.on && o.on(i) ? 'on' : null })));
}
export const bar = (v, max, label) => h('span.ox-bar', { role: 'img', 'aria-label': label || `${v} of ${max}` }, h('i', { style: { width: Math.max(0, Math.min(100, (v / (max || 1)) * 100)) + '%' } }));
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
/** every hub: read first, then draw; a failure says so in plain words instead of an empty page */
export function hub(id, title, cat, name, draw, preview, ranged = false) {
  let live = 0, off = [];
  return {
    id, title, range: ranged,
    async preview(el, core) { try { await preview(el, core); } catch (_) { peek(el, cat, title, 'Not readable right now'); } },
    async mount(el, ctx) {
      const my = ++live; off = []; dress(el, cat, name); el.append(wait());
      try { const box = h('div'); await draw(box, ctx || {}, (f) => off.push(f)); if (my !== live) return; el.replaceChildren(...box.childNodes); el.dispatchEvent(new CustomEvent('ox-ready')); }
      catch (e) { if (my === live) el.replaceChildren(empty('This hub could not read its files', 'Check the connection and open it again. Nothing was changed.')); console.warn(id, e); }
    },
    unmount() { live++; for (const f of off.splice(0)) try { f(); } catch (_) { /* already gone */ } },
  };
}
