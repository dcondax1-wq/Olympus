// Data Port shell (day-dp-base 2026-12-14, docs/DATAPORT.md). Every workspace page (dp/<id>.html) does:
//   import { mountShell, load } from './dpshell.js?v=1';
//   const { main } = mountShell({ id: 'genome' });          // header + global tab bar + motion mode; returns the page <main>
//   const doc = await load('genome');                         // dp/data/genome.json, or null (never throws: show an honest empty state)
// The API below is FROZEN for the Data Port helpers: add, never rename or remove. Owner rules it serves: real data only (missing is
// shown as missing, never as 0), ORACLE + Learning Journal on every page, full / reduced / static motion, the global 6-tab bar kept.
import { ENVS, GROUPS, ALWAYS, ICONS, PAGES, byId } from './envs.js?v=1';

export { ENVS, GROUPS, ALWAYS, ICONS, PAGES, byId };

const RM = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
};

// ---- small helpers -------------------------------------------------------------------------------------------------------
export const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const fmt = (n, d = 0) => (n == null || Number.isNaN(Number(n)) ? '—' : Number(n).toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d }));
export const usd = (n) => (n == null || Number.isNaN(Number(n)) ? '—' : (Number(n) < 0 ? '-$' : '$') + Math.abs(Number(n)).toLocaleString('en-US', { maximumFractionDigits: 0 }));
export function ago(t) {   // t: ISO string or unix seconds/ms -> "3 h ago"
  if (t == null || t === '') return 'unknown';
  let ms = typeof t === 'number' ? (t < 1e12 ? t * 1000 : t) : Date.parse(t);
  if (!Number.isFinite(ms)) return 'unknown';
  const s = Math.max(0, (Date.now() - ms) / 1000);
  if (s < 90) return 'just now';
  if (s < 5400) return `${Math.round(s / 60)} min ago`;
  if (s < 129600) return `${Math.round(s / 3600)} h ago`;
  return `${Math.round(s / 86400)} d ago`;
}
export function icon(name, cls = 'dp-ic') {
  const d = ICONS[name] || ICONS.universe;
  return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
}
export function h(tag, attrs = {}, html = '') {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v; else if (k === 'text') el.textContent = v; else el.setAttribute(k, v === true ? '' : v);
  }
  if (html) el.innerHTML = html;
  return el;
}

// ---- data ----------------------------------------------------------------------------------------------------------------
const CACHE = new Map();
// load('genome') -> dp/data/genome.json; load('../kgraph.json') -> a path relative to dp/. Resolves null when missing or broken.
export function load(name) {
  const url = /\.json(\?|$)/.test(name) ? name : `data/${name}.json`;
  if (!CACHE.has(url)) {
    CACHE.set(url, fetch(url, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  }
  return CACHE.get(url);
}

// ---- motion: 'full' | 'reduced' | 'static' (owner §3: provide all three). Default follows the phone's Reduce Motion setting. ----
const MKEY = 'dp.motion';
const listeners = new Set();
export const motion = {
  get() {
    const v = store.get(MKEY);
    if (v === 'full' || v === 'reduced' || v === 'static') return v;
    return RM.matches ? 'reduced' : 'full';
  },
  set(v) {
    if (!['full', 'reduced', 'static'].includes(v)) return;
    store.set(MKEY, v);
    document.documentElement.dataset.dpMotion = v;
    listeners.forEach((fn) => { try { fn(v); } catch (e) { /* listener bug must not break the page */ } });
  },
  on(fn) { listeners.add(fn); return () => listeners.delete(fn); },
};
document.documentElement.dataset.dpMotion = motion.get();

// run(start) while the page is visible, stop() when hidden (owner §5: pause hidden views). Returns an unsubscribe.
export function whileVisible(start, stop) {
  let on = false;
  const sync = () => {
    const want = document.visibilityState === 'visible';
    if (want && !on) { on = true; start(); } else if (!want && on) { on = false; stop(); }
  };
  document.addEventListener('visibilitychange', sync);
  sync();
  return () => { document.removeEventListener('visibilitychange', sync); if (on) stop(); };
}

// ---- shell ---------------------------------------------------------------------------------------------------------------
// mountShell({ id, title?, sub?, back? }) puts the header at the top of <main class="dp-page"> (created when missing) and the global
// tab bar at the bottom. Header actions: Ask ORACLE (gold: the one selected action) and the Learning Journal, on every page.
export function mountShell(opts = {}) {
  const env = byId(opts.id) || {};
  const title = opts.title || env.title || 'Data Port';
  const sub = opts.sub != null ? opts.sub : (env.sub || '');
  const back = opts.back || '../data.html';
  document.documentElement.dataset.dpPage = opts.id || '';
  if (!document.title || document.title === 'Data Port') document.title = `${title} · Data Port`;
  let main = document.querySelector('main.dp-page');
  if (!main) { main = h('main', { class: 'dp-page' }); document.body.prepend(main); }
  const head = h('header', { class: 'dp-head' }, `
    <a class="dp-back" href="${esc(back)}" aria-label="Back to the Data Port">${icon('back')}</a>
    <span class="dp-head-ic">${icon(env.icon || 'universe')}</span>
    <div class="dp-head-txt"><h1>${esc(title)}</h1>${sub ? `<p>${esc(sub)}</p>` : ''}</div>
    <div class="dp-acts">
      ${opts.id === 'oracle' ? '' : `<a class="dp-act oracle" href="oracle.html?from=${encodeURIComponent(opts.id || '')}" aria-label="Ask ORACLE">${icon('oracle')}</a>`}
      ${opts.id === 'journal' ? '' : `<a class="dp-act" href="journal.html" aria-label="Learning Journal">${icon('journal')}</a>`}
    </div>`);
  main.prepend(head);
  mountTabbar();
  return { main, head, env };
}

// the global 6-tab bar, Data current (markup = ../_tabbar.html, hrefs made relative to dp/). Perf (day-dp-a): the snippet is kept
// for the session (sessionStorage 'dp.tabbar.v1'; the home ../data.js seeds it from its own bar), so the bar is there at first paint.
const TKEY = 'dp.tabbar.v1';
export async function mountTabbar() {
  if (document.querySelector('nav.tabbar')) return;
  let html = '';
  try { html = sessionStorage.getItem(TKEY) || ''; } catch (e) { html = ''; }
  if (!html) {
    try {
      const r = await fetch('../_tabbar.html');
      if (r.ok) html = (await r.text()).match(/<nav class="tabbar"[\s\S]*?<\/nav>/)?.[0] || '';
      if (html) { try { sessionStorage.setItem(TKEY, html); } catch (e) { /* private mode */ } }
    } catch (e) { /* offline: fallback below */ }
    if (document.querySelector('nav.tabbar')) return;     // a second caller won the race
  }
  if (!html) {
    html = '<nav class="tabbar" aria-label="Departments"><ul>' + [['home', 'Home'], ['trading', 'Trading'], ['planner', 'Planner'], ['agency', 'Agency'], ['more', 'JARVIS'], ['data', 'Data']]
      .map(([p, t]) => `<li><a href="${p}.html"><span>${t}</span><i class="dot"></i></a></li>`).join('') + '</ul></nav>';   // same parts as the real bar
  }
  const wrap = h('div', {}, html);
  const nav = wrap.firstElementChild;
  nav.querySelectorAll('a[href]').forEach((a) => {
    const href = a.getAttribute('href');
    if (!/^(https?:|\/|\.\.\/|#)/.test(href)) a.setAttribute('href', '../' + href);
    a.removeAttribute('aria-current');
    if (/data\.html$/.test(a.getAttribute('href'))) a.setAttribute('aria-current', 'page');
  });
  document.body.append(nav);
}

// a small 3-way motion control (Full / Reduced / Static) any page can drop in, e.g. a settings row
export function motionControl() {
  const el = h('div', { class: 'dp-motion', role: 'group', 'aria-label': 'Motion' });
  for (const [v, t] of [['full', 'Full'], ['reduced', 'Reduced'], ['static', 'Static']]) {
    const b = h('button', { type: 'button', 'data-m': v, 'aria-pressed': String(motion.get() === v), text: t });
    b.addEventListener('click', () => motion.set(v));
    el.append(b);
  }
  motion.on((v) => el.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.m === v))));
  return el;
}

// a "where this comes from" line under a panel: real file + its as-of, never invented
export function sourceLine(files, asof) {
  const list = (Array.isArray(files) ? files : [files]).filter(Boolean).map((f) => `<code>${esc(f)}</code>`).join(', ');
  return `<p class="dp-src">Source: ${list || 'unknown'}${asof ? ` · as of ${esc(asof)}` : ''}</p>`;
}
