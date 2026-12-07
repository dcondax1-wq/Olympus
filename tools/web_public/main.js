// ZENITH, the root dashboard's main script (tools/web_public/main.js). QA Round 7 (team W, 2026-11-12): this was a 422 KB inline <script> near the
// top of index.html's <body>; a phone on a slow line had to download all of it before the first paint (2.3 s on emulated 3G). It is the same
// code, now a deferred file: the page paints its skeleton first, this runs before the other deferred scripts (document order), and the service
// worker keeps it like every other ?v= file. Bump ?v= in index.html when this file changes.
'use strict';
// Hidden bots (owner 2026-11-15: "Zlarior and ATLAS only for now"): the switch is dashboard_view.json "hidden_bots" in the repo
// (engine/hidden_bots.py, default ["blitz"]); the builders take those bots out of every published file and stamp "hidden_bots", and every
// page asks window.OLY_HIDDEN.has(bot) before it draws a bot. The last list a file carried is kept (localStorage oly.hiddenBots) so the
// next open starts with it; nothing known = ["blitz"]. Idempotent (the same block sits in jarvis/data.js, jarvis/brain.js, web_next routes.js).
(function () {
  if (typeof window === 'undefined' || window.OLY_HIDDEN) return;
  var AL = { scalp: 'blitz', account_c: 'blitz', acct_c: 'blitz', acctc: 'blitz', pc_blitz: 'blitz', 'strategy 3': 'blitz', s3: 'blitz' };
  var L = ['blitz'];
  try { var s = localStorage.getItem('oly.hiddenBots'); if (s) { var a = JSON.parse(s); if (Array.isArray(a)) L = a.map(function (x) { return String(x).toLowerCase(); }); } } catch (e) {}
  function key(b) { b = String(b == null ? '' : b).trim().toLowerCase(); return AL[b] || (/^blitz/.test(b) ? 'blitz' : b); }
  function mark() { try { var r = document.documentElement; if (H.has('blitz')) r.setAttribute('data-hide-blitz', ''); else r.removeAttribute('data-hide-blitz'); } catch (e) {} }
  var H = { list: L,
    has: function (b) { return H.list.indexOf(key(b)) >= 0; },
    keep: function (arr) { return (arr || []).filter(function (b) { return !H.has(b); }); },
    seen: function (j) {
      var v = j && (Array.isArray(j.hidden_bots) ? j.hidden_bots : j.board && Array.isArray(j.board.hidden_bots) ? j.board.hidden_bots : null);
      if (!v) return;
      H.list = v.map(function (x) { return String(x).toLowerCase(); });
      try { localStorage.setItem('oly.hiddenBots', JSON.stringify(H.list)); } catch (e) {}
      mark();
    } };
  window.OLY_HIDDEN = H; mark();
})();
// ===================================================================== icons (same set as web_next/js/next/icons.js, plus the Lab ones)
const P = {
  today: '<path d="M3 12h3l3-8 4 16 3-8h5"/>',
  chart: '<path d="M7 3v4M7 15v6M17 3v8M17 17v4"/><rect x="5" y="7" width="4" height="8" rx="1"/><rect x="15" y="11" width="4" height="6" rx="1"/>',
  trades: '<path d="M4 7h11M4 12h16M4 17h8"/><path d="M18 4l3 3-3 3"/>',
  data: '<ellipse cx="12" cy="5.5" rx="7.5" ry="2.8"/><path d="M4.5 5.5v6.5c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8V5.5"/><path d="M4.5 12v6.5c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8V12"/>',
  modules: '<rect x="3.5" y="3.5" width="7" height="7" rx="2"/><rect x="13.5" y="3.5" width="7" height="7" rx="2"/><rect x="3.5" y="13.5" width="7" height="7" rx="2"/><rect x="13.5" y="13.5" width="7" height="7" rx="2"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.6-4.5L4 8"/><path d="M4 3.5V8h4.5"/><path d="M4 13a8 8 0 0 0 14.6 4.5L20 16"/><path d="M20 20.5V16h-4.5"/>',
  play: '<path d="M7 4.5v15l12-7.5z"/>', pause: '<path d="M8 5v14M16 5v14"/>', close: '<path d="M6 6l12 12M18 6L6 18"/>',
  left: '<path d="M15 5l-7 7 7 7"/>', right: '<path d="M9 5l7 7-7 7"/>', up: '<path d="M5 15l7-7 7 7"/>', down: '<path d="M5 9l7 7 7-7"/>',
  back: '<path d="M19 12H5M11 6l-6 6 6 6"/>', first: '<path d="M6 5v14M18 5l-8 7 8 7z"/>', next: '<path d="M18 5v14M6 5l8 7-8 7z"/>',
  check: '<path d="M4.5 12.5l5 5 10-11"/>', info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.6v.1"/>', minus: '<path d="M5 12h14"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3.5 2"/>', target: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/>',
  long: '<path d="M4 17l6-6 4 4 6-8"/><path d="M15 7h5v5"/>', short: '<path d="M4 7l6 6 4-4 6 8"/><path d="M15 17h5v-5"/>',
  rules: '<path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H19v15H6.5A1.5 1.5 0 0 0 5 19.5z"/><path d="M5 19.5A1.5 1.5 0 0 0 6.5 21H19v-3"/><path d="M9 7.5h6M9 11h4"/>',
  engine: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1" fill="currentColor"/><path d="M12 1.5v4M12 18.5v4M1.5 12h4M18.5 12h4"/>',
  cold: '<path d="M12 2.5v19M3.8 7.2l16.4 9.6M3.8 16.8l16.4-9.6"/><path d="M9.5 4.5L12 6.5l2.5-2M9.5 19.5l2.5-2 2.5 2"/>',
  risk: '<path d="M12 3l8 3v5.5c0 4.6-3.3 8.4-8 9.5-4.7-1.1-8-4.9-8-9.5V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
  prop: '<path d="M7.5 4h9v5a4.5 4.5 0 0 1-9 0z"/><path d="M7.5 6H4.5a3 3 0 0 0 3 4M16.5 6h3a3 3 0 0 1-3 4"/><path d="M12 13.5V17M8.5 20.5h7l-1-3.5h-5z"/>',
  alerts: '<path d="M6 16.5V11a6 6 0 1 1 12 0v5.5l1.5 2h-15z"/><path d="M10 20.5a2.2 2.2 0 0 0 4 0"/>',
  results: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>', replay: '<path d="M3.5 12a8.5 8.5 0 1 0 2.5-6"/><path d="M3.5 3.5V8H8"/><path d="M10 9v6l5-3z"/>',
  variants: '<path d="M9 3h6M10 3v5l-5.5 9.5A2 2 0 0 0 6.2 21h11.6a2 2 0 0 0 1.7-3.5L14 8V3"/><circle cx="10" cy="16" r="1" fill="currentColor"/><circle cx="14" cy="13.5" r="1" fill="currentColor"/>',
  learned: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.7.6 1.1 1.4 1.1 2.2h5c0-.8.4-1.6 1.1-2.2A6 6 0 0 0 12 3z"/>',
  study: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
  sources: '<path d="M4 6h16M4 12h16M4 18h10"/><circle cx="18" cy="18" r="2.5"/>',
  stops: '<path d="M4 20h16M7 20V9M12 20V4M17 20v-7"/>', phone: '<rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
  share: '<path d="M12 15V3.5M7.5 8L12 3.5 16.5 8"/><path d="M5 12v7.5h14V12"/>',
  lab: '<path d="M9 3h6"/><path d="M10 3v6.2L4.6 18.4A1.7 1.7 0 0 0 6.1 21h11.8a1.7 1.7 0 0 0 1.5-2.6L14 9.2V3"/><path d="M7.3 15h9.4"/>',
  doc: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6M9 17h4"/>',
  archive: '<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v11a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8"/><path d="M10 12h4"/>',
  loss: '<path d="M3 6.5l6 6 4-4 8 8"/><path d="M21 10.5v6h-6"/>',
  compare: '<rect x="3.5" y="4" width="7" height="16" rx="1.5"/><rect x="13.5" y="4" width="7" height="16" rx="1.5"/>',
  star: '<path d="M12 3.5l2.5 5.3 5.8.7-4.3 4 1.1 5.8L12 16.4l-5.1 2.9 1.1-5.8-4.3-4 5.8-.7z"/>',
  layers: '<path d="M12 3.5l8.5 4.5-8.5 4.5L3.5 8z"/><path d="M3.5 12.5l8.5 4.5 8.5-4.5"/><path d="M3.5 16.5L12 21l8.5-4.5"/>',
  ext: '<path d="M14 4h6v6"/><path d="M20 4l-9 9"/><path d="M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5"/>',
  flag: '<path d="M5 21V4"/><path d="M5 4h11l-2 4 2 4H5"/>',
  news: '<path d="M4 5.5h12v14H5.5A1.5 1.5 0 0 1 4 18z"/><path d="M16 9.5h4v8.5a1.5 1.5 0 0 1-1.5 1.5H16"/><path d="M7 9h6M7 12.5h6M7 16h4"/>',
  sim: '<path d="M3 17c4 0 5-9 9-9s5 5 9 5"/><path d="M3 17c4 0 5-5 9-5s5 1 9 1"/><path d="M3 17c4 0 5-1 9-1s5-3 9-3"/><path d="M3 20.5h18"/>',
  heat: '<rect x="3.5" y="3.5" width="5" height="5" rx="1.2"/><rect x="9.5" y="3.5" width="5" height="5" rx="1.2"/><rect x="15.5" y="3.5" width="5" height="5" rx="1.2"/><rect x="3.5" y="9.5" width="5" height="5" rx="1.2"/><rect x="9.5" y="9.5" width="5" height="5" rx="1.2" fill="currentColor"/><rect x="15.5" y="9.5" width="5" height="5" rx="1.2"/><rect x="3.5" y="15.5" width="5" height="5" rx="1.2"/><rect x="9.5" y="15.5" width="5" height="5" rx="1.2"/><rect x="15.5" y="15.5" width="5" height="5" rx="1.2"/>',
  wallet: '<path d="M4 7.5A2.5 2.5 0 0 1 6.5 5H18v3"/><rect x="3.5" y="8" width="17" height="11.5" rx="2.5"/><path d="M15.5 13.75h2"/><circle cx="16" cy="13.75" r=".6" fill="currentColor"/>',
  radar: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12l6-6"/><circle cx="12" cy="12" r="1" fill="currentColor"/>',
};
const icon = (n, cls = '') => P[n] ? `<svg class="ico ${cls}" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n]}</svg>` : '';

// ===================================================================== helpers: one format for every number on the site
//   money: usd() $1,234 · susd() +$1,234 · kusd() +$1.2k (tight spots)  |  R: fR() +0.38R  |  %: pct() 71% / 8.8%  |  PF: fPF() 3.48
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ok = (v) => v != null && v !== '' && !isNaN(v);
const num = (v, d = 2) => !ok(v) ? '—' : Number(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const usd = (v, d = 0) => !ok(v) ? '—' : (v < 0 ? '−$' : '$') + Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const susd = (v, d = 0) => !ok(v) ? '—' : (v > 0 ? '+' : '') + usd(v, d);
const kabs = (a) => a >= 1e5 ? Math.round(a / 1e3) + 'k' : a >= 1e3 ? (a / 1e3).toFixed(1).replace(/\.0$/, '') + 'k' : String(Math.round(a));
const kusd = (v) => !ok(v) ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '') + '$' + kabs(Math.abs(v));
const fR = (v, d = 2) => { if (!ok(v)) return '—'; const a = Math.abs(Number(v)).toFixed(d); return (+a === 0 ? '' : v > 0 ? '+' : '−') + a + 'R'; };
const pct = (v) => !ok(v) ? '—' : num(v, Math.abs(v) < 10 && Math.abs(v) % 1 ? 1 : 0) + '%';
const fPF = (v) => !ok(v) ? '—' : Number(v).toFixed(2);
const cls = (v) => v > 0 ? 'up' : v < 0 ? 'dn' : '';
const cR = (v) => ok(v) ? cls(+Number(v).toFixed(2)) : '';          // colour of an R value as it is shown (−0.003 shows 0.00R: no colour)
const plural = (n, w, pl) => `${n} ${n === 1 ? w : pl || w + 's'}`;
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const fDate = (d) => { if (!d) return ''; const m = String(d).match(/^(\d{4})-(\d\d)(?:-(\d\d))?/); return m ? (m[3] ? `${+m[3]} ` : '') + MONTHS[+m[2] - 1] + ' ' + m[1] : String(d); };
const store = { get(k, d) { try { const v = localStorage.getItem('le.' + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem('le.' + k, JSON.stringify(v)); } catch { } } };
const ETF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', weekday: 'short' });
function et(ts) { const p = {}; for (const x of ETF.formatToParts(new Date(ts * 1000))) p[x.type] = x.value; return { y: +p.year, mo: +p.month, d: +p.day, h: +p.hour, mi: +p.minute, wd: p.weekday, date: `${p.year}-${p.month}-${p.day}`, hm: `${p.hour}:${p.minute}` }; }
const ago = (ts) => { const s = Math.max(0, Date.now() / 1000 - ts); return s < 90 ? Math.round(s) + 's ago' : s < 5400 ? Math.round(s / 60) + 'm ago' : s < 172800 ? Math.round(s / 3600) + 'h ago' : Math.round(s / 86400) + 'd ago'; };
function toast(t, ms = 2200) { const el = $('#toast'); el.textContent = t; el.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove('on'), ms); }
const chip = (t, k = '') => `<span class="chip ${k}">${t}</span>`;
// change vs a reference (the live strategy): green when better. better: 'hi' higher is better, 'lo' lower is better, 'none' grey
function dlt(v, b, fmt, better = 'hi', zero = '<span class="dl">±0</span>') {
  if (!ok(v) || !ok(b)) return '';
  const d = v - b;
  if (Math.abs(d) < 1e-9) return zero;
  const good = better === 'hi' ? d > 0 : better === 'lo' ? d < 0 : null;
  return `<span class="dl ${good == null ? '' : good ? 'up' : 'dn'}">${d > 0 ? '+' : '−'}${fmt(Math.abs(d))}</span>`;
}
const DF = { money: (x) => '$' + kabs(x), pf: (x) => x.toFixed(2), r: (x) => x.toFixed(2) + 'R', pp: (x) => (x < 10 && x % 1 ? x.toFixed(1) : Math.round(x)) + '%',
  n1: (x) => x.toFixed(1), n2: (x) => x.toFixed(2), n0: (x) => String(Math.round(x)) };
const motionOn = () => store.get('motion', true) !== false && !matchMedia('(prefers-reduced-motion: reduce)').matches;
function countAll(root) {
  if (!motionOn()) return;
  root.querySelectorAll('[data-count]').forEach(el => {
    const v = +el.dataset.count, f = { $: (x) => usd(x), s$: (x) => susd(x), n: (x) => Math.round(x).toLocaleString('en-US') }[el.dataset.fmt || 'n'];
    const t0 = performance.now();
    const step = (now) => { const k = Math.min(1, (now - t0) / 750), e = 1 - Math.pow(1 - k, 3); el.textContent = f(v * e); if (k < 1) requestAnimationFrame(step); else el.textContent = f(v); };
    requestAnimationFrame(step);
  });
}

// ===================================================================== custom dropdown (no native <select>)
let openDD = null;
function dropdown(el, opts, value, onChange) {
  // opts: [[value, label, note?]]
  if (!el) return;
  const cur = () => opts.find(o => String(o[0]) === String(value)) || opts[0];
  el.classList.add('dd');
  el.innerHTML = `<button type="button" class="dd-btn" aria-haspopup="listbox"><span>${esc(cur()?.[1] ?? '—')}</span>${icon('down')}</button>`;
  const btn = el.firstChild;
  btn.onclick = (e) => {
    e.stopPropagation();
    if (openDD?.btn === btn) return closeDD();
    closeDD();
    const m = document.createElement('div'); m.className = 'menu'; m.setAttribute('role', 'listbox');
    m.innerHTML = opts.map(([v, l, n]) => `<button type="button" class="opt ${String(v) === String(value) ? 'on' : ''}" data-v="${esc(v)}"><span>${esc(l)}</span>${n ? `<small>${esc(n)}</small>` : ''}${String(v) === String(value) ? icon('check') : ''}</button>`).join('');
    document.body.appendChild(m);
    const r = btn.getBoundingClientRect();
    m.style.minWidth = Math.max(r.width, 200) + 'px';
    m.style.left = Math.max(8, Math.min(r.left, innerWidth - m.offsetWidth - 8)) + 'px';
    const below = innerHeight - r.bottom - 12, above = r.top - 12;
    if (below >= 240 || below >= above) { m.style.top = r.bottom + 6 + 'px'; m.style.maxHeight = Math.max(160, below) + 'px'; }
    else { m.style.bottom = innerHeight - r.top + 6 + 'px'; m.style.maxHeight = Math.max(160, above) + 'px'; }
    const on = m.querySelector('.opt.on'); if (on) m.scrollTop = on.offsetTop - m.clientHeight / 2;
    m.onclick = (ev) => { const o = ev.target.closest('.opt'); if (!o) return; value = o.dataset.v; btn.firstChild.textContent = cur()[1]; closeDD(); onChange(value); };
    btn.classList.add('open'); openDD = { btn, m };
    (on || m.querySelector('.opt'))?.focus({ preventScroll: true });
  };
}
function closeDD() { if (!openDD) return; openDD.m.remove(); openDD.btn.classList.remove('open'); openDD = null; }
document.addEventListener('pointerdown', (e) => { if (openDD && !openDD.m.contains(e.target) && !openDD.btn.contains(e.target)) closeDD(); }, true);
document.addEventListener('keydown', (e) => {
  if (!openDD) return;
  const os = [...openDD.m.querySelectorAll('.opt')], i = os.indexOf(document.activeElement);
  if (e.key === 'Escape') { e.preventDefault(); const b = openDD.btn; closeDD(); b.focus(); }
  else if (e.key === 'ArrowDown') { e.preventDefault(); os[Math.min(os.length - 1, i + 1)]?.focus(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); os[Math.max(0, i - 1)]?.focus(); }
}, true);
addEventListener('resize', closeDD);

// ===================================================================== charts (SVG)
function ticks(lo, hi, n = 4) {
  const span = hi - lo || 1, s0 = span / n, mag = Math.pow(10, Math.floor(Math.log10(s0)));
  const st = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= s0) || s0, out = [];
  for (let v = Math.ceil(lo / st) * st; v <= hi + 1e-9; v += st) out.push(+v.toFixed(6));
  return out;
}
const kfmt = (v) => (v < 0 ? '−' : '') + '$' + (Math.abs(v) >= 1000 ? (Math.abs(v) / 1000).toFixed(Math.abs(v) >= 10000 ? 0 : 1) + 'k' : Math.round(Math.abs(v)));
const uid = (p = 'g') => p + Math.random().toString(36).slice(2, 8);
function hover(box, svg, W, onMove, onLeave) {
  const tip = box.querySelector('.tip');
  const mv = (e) => { const r = svg.getBoundingClientRect(); const html = onMove((e.clientX - r.left) / r.width * W, r, (e.clientY - r.top) / r.height); if (html == null) { tip.hidden = true; return; } tip.hidden = false; tip.innerHTML = html.html;
    tip.style.left = Math.min(r.width - tip.offsetWidth - 4, Math.max(4, html.x / W * r.width + 12)) + 'px'; tip.style.top = (html.y ?? 6) + 'px'; };
  box.onpointermove = mv; box.onpointerdown = mv;
  box.onpointerleave = () => { tip.hidden = true; onLeave?.(); };
}
function lineChart(el, pts, { h = 220, fmt = kfmt, color = 'var(--accent)', ref = null, empty = 'No data yet.' } = {}) {
  if (!el) return; if (!pts.length) { el.innerHTML = `<div class="empty">${empty}</div>`; return; }
  const W = Math.max(300, el.clientWidth || 600), H = h, L = 50, R = 10, T = 10, B = 22;
  let lo = Math.min(0, ...pts.map(p => p.y), ref ?? 0), hi = Math.max(0, ...pts.map(p => p.y), ref ?? 0); const pd = (hi - lo) * .06 || 1; lo -= pd; hi += pd;
  const X = (i) => L + (pts.length < 2 ? 0 : i / (pts.length - 1) * (W - L - R)), Y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const line = pts.map((p, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(p.y).toFixed(1)}`).join(''), base = Y(0), id = uid();
  const xl = [...new Set([0, Math.floor(pts.length / 3), Math.floor(pts.length * 2 / 3), pts.length - 1])];
  el.innerHTML = `<div class="viz"><svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">
    <defs><linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".3"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs>
    ${ticks(lo, hi).map(v => `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${L - 7}" y="${Y(v) + 4}" text-anchor="end">${fmt(v)}</text>`).join('')}
    <line class="zl" x1="${L}" x2="${W - R}" y1="${base}" y2="${base}"/>
    ${ref != null ? `<line x1="${L}" x2="${W - R}" y1="${Y(ref)}" y2="${Y(ref)}" stroke="var(--warn)" stroke-dasharray="4 4"/>` : ''}
    <path d="${line}L${X(pts.length - 1)} ${base}L${X(0)} ${base}Z" fill="url(#${id})"/><path d="${line}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round"/>
    ${xl.map(i => `<text class="ax" x="${X(i)}" y="${H - 5}" text-anchor="${i === 0 ? 'start' : i === pts.length - 1 ? 'end' : 'middle'}">${esc(pts[i].x)}</text>`).join('')}
    <line class="cross" y1="${T}" y2="${H - B}" x1="-99" x2="-99"/><circle class="hd" r="4.5" cx="-99" cy="-99" fill="${color}" stroke="var(--surface)" stroke-width="2"/></svg><div class="tip" hidden></div></div>`;
  const box = el.firstChild, svg = box.firstChild, cr = svg.querySelector('.cross'), dot = svg.querySelector('.hd');
  hover(box, svg, W, (sx) => { const i = Math.max(0, Math.min(pts.length - 1, Math.round((sx - L) / (W - L - R) * (pts.length - 1)))), p = pts[i];
    cr.setAttribute('x1', X(i)); cr.setAttribute('x2', X(i)); dot.setAttribute('cx', X(i)); dot.setAttribute('cy', Y(p.y));
    return { x: X(i), y: Math.max(0, Y(p.y) - 46), html: p.tip || `<b>${esc(p.x)}</b><span>${fmt(p.y)}</span>` }; },
  () => { cr.setAttribute('x1', -99); cr.setAttribute('x2', -99); dot.setAttribute('cx', -99); });
}
// several lines over shared x labels (dates). series: [{ label, color, pts: [{ x, y }], dash }]; the first one gets the fill
function multiLine(el, series, { h = 240, fmt = kfmt } = {}) {
  if (!el) return; series = series.filter(s => s.pts?.length);
  if (!series.length) { el.innerHTML = '<div class="empty">No data yet.</div>'; return; }
  const xs = [...new Set(series.flatMap(s => s.pts.map(p => p.x)))].sort();
  const ys = series.map(s => { const m = new Map(s.pts.map(p => [p.x, p.y])); let last = null; return xs.map(x => { if (m.has(x)) last = m.get(x); return last; }); });
  const W = Math.max(280, el.clientWidth || 600), H = h, L = 50, R = 12, T = 12, B = 22, n = xs.length;
  const all = ys.flat().filter(v => v != null);
  let lo = Math.min(0, ...all), hi = Math.max(0, ...all); const pd = (hi - lo) * .06 || 1; lo -= pd; hi += pd;
  const X = (i) => L + (n < 2 ? 0 : i / (n - 1) * (W - L - R)), Y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const path = (arr) => { let d = '', pen = false; arr.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1); pen = true; }); return d; };
  const id = uid('m'), xl = [...new Set([0, Math.floor(n / 3), Math.floor(n * 2 / 3), n - 1])], f0 = ys[0].every(v => v != null);
  el.innerHTML = `<div class="viz"><svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">
    <defs><linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${series[0].color}" stop-opacity=".26"/><stop offset="1" stop-color="${series[0].color}" stop-opacity="0"/></linearGradient></defs>
    ${ticks(lo, hi).map(v => `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${L - 7}" y="${Y(v) + 4}" text-anchor="end">${fmt(v)}</text>`).join('')}
    <line class="zl" x1="${L}" x2="${W - R}" y1="${Y(0)}" y2="${Y(0)}"/>
    ${f0 ? `<path d="${path(ys[0])}L${X(n - 1)} ${Y(0)}L${X(0)} ${Y(0)}Z" fill="url(#${id})"/>` : ''}
    ${series.map((s, k) => ({ s, k })).reverse().map(({ s, k }) => `<path d="${path(ys[k])}" fill="none" stroke="${s.color}" stroke-width="${k === 0 ? 2.2 : 1.6}" stroke-linejoin="round" ${s.dash ? 'stroke-dasharray="5 4"' : ''} opacity="${k === 0 ? 1 : .9}"/>`).join('')}
    ${xl.map(i => `<text class="ax" x="${X(i)}" y="${H - 5}" text-anchor="${i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle'}">${esc(String(xs[i]).slice(2))}</text>`).join('')}
    <line class="cross" y1="${T}" y2="${H - B}" x1="-99" x2="-99"/>${series.map((s, k) => `<circle class="hd" data-k="${k}" r="4" cx="-99" cy="-99" fill="${s.color}" stroke="var(--surface)" stroke-width="2"/>`).join('')}</svg><div class="tip" hidden></div></div>`;
  const box = el.firstChild, svg = box.firstChild, cr = svg.querySelector('.cross'), dots = svg.querySelectorAll('.hd');
  hover(box, svg, W, (sx) => { const i = Math.max(0, Math.min(n - 1, Math.round((sx - L) / (W - L - R) * (n - 1))));
    cr.setAttribute('x1', X(i)); cr.setAttribute('x2', X(i));
    dots.forEach((d, k) => { const v = ys[k][i]; d.setAttribute('cx', v == null ? -99 : X(i)); d.setAttribute('cy', v == null ? -99 : Y(v)); });
    return { x: X(i), y: 6, html: `<b>${esc(xs[i])}</b>${series.map((s, k) => `<span><i class="dot2" style="background:${s.color}"></i>${esc(s.label)}: ${ys[k][i] == null ? '—' : fmt(ys[k][i])}</span>`).join('')}` }; },
  () => { cr.setAttribute('x1', -99); cr.setAttribute('x2', -99); dots.forEach(d => d.setAttribute('cx', -99)); });
}
function barChart(el, bars, { h = 200, fmt = kfmt } = {}) {
  if (!el) return; if (!bars.length) { el.innerHTML = '<div class="empty">No data yet.</div>'; return; }
  const W = Math.max(300, el.clientWidth || 600), H = h, L = 50, R = 6, T = 10, B = 22;
  let lo = Math.min(0, ...bars.map(b => b.y)), hi = Math.max(0, ...bars.map(b => b.y)); const pd = (hi - lo) * .06 || 1; lo -= lo < 0 ? pd : 0; hi += pd;
  const Y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B), bw = (W - L - R) / bars.length, gap = Math.min(2, bw * .2), every = Math.ceil(bars.length / 7);
  el.innerHTML = `<div class="viz"><svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">
    ${ticks(lo, hi).map(v => `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${L - 7}" y="${Y(v) + 4}" text-anchor="end">${fmt(v)}</text>`).join('')}
    ${bars.map((b, i) => { const y0 = Y(0), y1 = Y(b.y); return `<rect class="bar ${b.y >= 0 ? 'pos' : 'neg'}" data-i="${i}" x="${(L + i * bw + gap / 2).toFixed(1)}" y="${Math.min(y0, y1).toFixed(1)}" width="${Math.max(1, bw - gap).toFixed(1)}" height="${Math.max(1, Math.abs(y1 - y0)).toFixed(1)}" rx="${Math.min(3, (bw - gap) / 2)}"/>`; }).join('')}
    <line class="zl" x1="${L}" x2="${W - R}" y1="${Y(0)}" y2="${Y(0)}"/>
    ${bars.map((b, i) => i % every === 0 ? `<text class="ax" x="${L + i * bw + bw / 2}" y="${H - 5}" text-anchor="middle">${esc(b.x)}</text>` : '').join('')}</svg><div class="tip" hidden></div></div>`;
  const box = el.firstChild, svg = box.firstChild;
  hover(box, svg, W, (sx) => { const i = Math.max(0, Math.min(bars.length - 1, Math.floor((sx - L) / bw))), b = bars[i];
    svg.querySelectorAll('.bar.hl').forEach(x => x.classList.remove('hl')); svg.querySelector(`.bar[data-i="${i}"]`)?.classList.add('hl');
    return { x: L + i * bw, html: b.tip || `<b>${esc(b.x)}</b><span>${fmt(b.y)}</span>` }; }, () => svg.querySelectorAll('.bar.hl').forEach(x => x.classList.remove('hl')));
}
// candles: bars [[t,o,h,l,c]]; lines [{p, color, label, dash}]; zone {top, bot, color}; marks [{i, p, color, label, up}]; shade [[i0,i1]]
function candleChart(el, bars, { h = 360, lines = [], zone = null, marks = [], shade = [], count = null } = {}) {
  if (!el) return; if (!bars.length) { el.innerHTML = '<div class="empty">No bars yet.</div>'; return; }
  const W = Math.max(300, el.clientWidth || 600), H = h, L = 6, R = 64, T = 10, B = 22, n = Math.max(count || bars.length, bars.length);
  const ps = bars.flatMap(b => [b[2], b[3]]).concat(lines.filter(l => l.keep).map(l => l.p)).concat(zone ? [zone.top, zone.bot] : []);
  let lo = Math.min(...ps), hi = Math.max(...ps); const pd = (hi - lo) * .06 || 2; lo -= pd; hi += pd;
  const bw = (W - L - R) / n, X = (i) => L + i * bw + bw / 2, Y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B), cw = Math.max(1, bw * .62);
  // every line is drawn; a price tag is skipped when it would overlap the one before it (and the axis labels give way to tags)
  const vis = lines.filter(l => l.p >= lo && l.p <= hi).sort((a, b) => (b.keep ? 1 : 0) - (a.keep ? 1 : 0));
  const tagY = []; vis.forEach(l => { const y = T + (1 - (l.p - lo) / (hi - lo)) * (H - T - B); l.tag = !tagY.some(t => Math.abs(t - y) < 17); if (l.tag) tagY.push(y); });
  const xl = [0, Math.floor(bars.length / 2), bars.length - 1].filter((v, i, a) => a.indexOf(v) === i);
  el.innerHTML = `<div class="viz"><svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">
    ${shade.map(([a, b]) => `<rect x="${L + a * bw}" y="${T}" width="${Math.max(0, (Math.min(b, n - 1) - a + 1) * bw)}" height="${H - T - B}" fill="var(--accent)" opacity=".06"/>`).join('')}
    ${ticks(lo, hi, 5).map(v => `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/>${tagY.some(t => Math.abs(t - Y(v)) < 13) ? '' : `<text class="ax" x="${W - R + 6}" y="${Y(v) + 4}">${num(v, 0)}</text>`}`).join('')}
    ${zone ? `<rect x="${L + zone.i * bw}" y="${Y(zone.top)}" width="${W - R - L - zone.i * bw}" height="${Math.max(1, Y(zone.bot) - Y(zone.top))}" fill="${zone.color}" opacity=".16"/>` : ''}
    ${vis.map(l => `<line x1="${L + (l.i || 0) * bw}" x2="${W - R}" y1="${Y(l.p)}" y2="${Y(l.p)}" stroke="${l.color}" stroke-width="1.2" ${l.dash ? 'stroke-dasharray="5 4"' : ''} opacity=".9"/>
      ${l.tag ? `<rect x="${W - R + 1}" y="${Y(l.p) - 8}" width="${R - 2}" height="16" rx="4" fill="${l.color}" opacity=".9"/><text x="${W - R + 5}" y="${Y(l.p) + 4}" font-size="9.5" font-family="var(--mono)" fill="#07080c" font-weight="700">${esc(l.label)}</text>` : ''}`).join('')}
    ${bars.map((b, i) => { const up = b[4] >= b[1], c = up ? 'cu' : 'cd', y1 = Y(Math.max(b[1], b[4])), y2 = Y(Math.min(b[1], b[4]));
      return `<line class="${c}" x1="${X(i)}" x2="${X(i)}" y1="${Y(b[2])}" y2="${Y(b[3])}" stroke-width="1"/><rect class="${c}" x="${X(i) - cw / 2}" y="${y1}" width="${cw}" height="${Math.max(1, y2 - y1)}" rx="1"/>`; }).join('')}
    ${marks.map(m => `<g><circle cx="${X(m.i)}" cy="${Y(m.p)}" r="5" fill="${m.color}" stroke="#07080c" stroke-width="2"/><text x="${X(m.i)}" y="${Y(m.p) + (m.up ? -11 : 18)}" text-anchor="middle" font-size="10" font-weight="700" fill="${m.color}">${esc(m.label)}</text></g>`).join('')}
    ${xl.map(i => `<text class="ax" x="${X(i)}" y="${H - 5}" text-anchor="${i === 0 ? 'start' : i === bars.length - 1 && bars.length === n ? 'end' : 'middle'}">${et(bars[i][0]).hm}</text>`).join('')}
    <line class="cross" y1="${T}" y2="${H - B}" x1="-99" x2="-99"/></svg><div class="tip" hidden></div></div>`;
  const box = el.firstChild, svg = box.firstChild, cr = svg.querySelector('.cross');
  hover(box, svg, W, (sx) => { const i = Math.max(0, Math.min(bars.length - 1, Math.floor((sx - L) / bw))), b = bars[i]; cr.setAttribute('x1', X(i)); cr.setAttribute('x2', X(i));
    const e = et(b[0]); return { x: X(i), html: `<b>${e.wd} ${e.hm} ET</b><span>O ${num(b[1])} H ${num(b[2])}</span><span>L ${num(b[3])} C ${num(b[4])}</span>` }; },
  () => { cr.setAttribute('x1', -99); cr.setAttribute('x2', -99); });
}
// scatter: pts [{ x, y, r, color, ring, label, tip }]; bands [{ x0, x1, y0, y1, color, label }] shade regions; refX / refY dashed guides
function scatter(el, pts, o = {}) {
  if (!el) return;
  const W = Math.max(260, el.clientWidth || 600), H = o.h || Math.max(220, el.clientHeight || 320), L = 46, R = 14, T = 16, B = 36;
  if (!pts.length) { el.innerHTML = `<div class="empty">${o.empty || 'Nothing to plot yet.'}</div>`; return; }
  const xv = pts.map(p => p.x).concat(o.refX != null ? [o.refX] : []), yv = pts.map(p => p.y).concat(o.refY != null ? [o.refY] : []);
  let x0 = o.xmin ?? Math.min(...xv), x1 = o.xmax ?? Math.max(...xv), y0 = o.ymin ?? Math.min(...yv), y1 = o.ymax ?? Math.max(...yv);
  const px = (x1 - x0) * .08 || .5, py = (y1 - y0) * .08 || .5;
  if (o.xmin == null) x0 -= px; if (o.xmax == null) x1 += px; if (o.ymin == null) y0 -= py; if (o.ymax == null) y1 += py;
  const X = (v) => L + (Math.max(x0, Math.min(x1, v)) - x0) / (x1 - x0) * (W - L - R), Y = (v) => T + (1 - (Math.max(y0, Math.min(y1, v)) - y0) / (y1 - y0)) * (H - T - B);
  const xf = o.xfmt || ((v) => num(v, 1)), yf = o.yfmt || ((v) => num(v, 1));
  const order = pts.map((p, i) => i).sort((a, b) => (!!pts[a].top - !!pts[b].top) || (pts[b].r || 5) - (pts[a].r || 5));   // big dots first, small ones (and `top` ones) on top
  el.innerHTML = `<div class="viz" style="height:${H}px"><svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">
    ${(o.bands || []).map(b => `<rect x="${X(b.x0 ?? x0)}" y="${Y(b.y1 ?? y1)}" width="${Math.max(0, X(b.x1 ?? x1) - X(b.x0 ?? x0))}" height="${Math.max(0, Y(b.y0 ?? y0) - Y(b.y1 ?? y1))}" fill="${b.color}" opacity=".09"/>`).join('')}
    ${ticks(y0, y1).map(v => `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${L - 7}" y="${Y(v) + 4}" text-anchor="end">${yf(v)}</text>`).join('')}
    ${ticks(x0, x1, W < 420 ? 4 : 6).map(v => `<line class="gl" y1="${T}" y2="${H - B}" x1="${X(v)}" x2="${X(v)}"/><text class="ax" x="${X(v)}" y="${H - B + 15}" text-anchor="middle">${xf(v)}</text>`).join('')}
    ${o.refX != null ? `<line x1="${X(o.refX)}" x2="${X(o.refX)}" y1="${T}" y2="${H - B}" stroke="rgba(238,241,248,.45)" stroke-dasharray="4 4"/>` : ''}
    ${o.refY != null ? `<line x1="${L}" x2="${W - R}" y1="${Y(o.refY)}" y2="${Y(o.refY)}" stroke="rgba(238,241,248,.45)" stroke-dasharray="4 4"/>` : ''}
    ${o.xlab ? `<text class="ax" x="${(L + W - R) / 2}" y="${H - 4}" text-anchor="middle" fill="var(--ink-2)">${esc(o.xlab)}</text>` : ''}
    ${o.ylab ? `<text class="ax" transform="translate(11 ${(T + H - B) / 2}) rotate(-90)" text-anchor="middle" fill="var(--ink-2)">${esc(o.ylab)}</text>` : ''}
    ${order.map(i => { const p = pts[i]; return `<circle class="pt" data-i="${i}" cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="${p.r || 5}" fill="${p.color}" fill-opacity="${p.alpha ?? .8}" stroke="${p.ring || 'rgba(255,255,255,.55)'}" stroke-width="${p.ring ? 2 : 1}"/>`; }).join('')}
    ${pts.filter(p => p.label).map(p => `<text x="${X(p.x) + (p.r || 5) + 5}" y="${Y(p.y) + 4}" font-size="11" font-weight="700" fill="var(--ink)" stroke="rgba(7,3,13,.85)" stroke-width="3" paint-order="stroke">${esc(p.label)}</text>`).join('')}
    ${(o.bands || []).filter(b => b.label).map(b => `<text x="${X(b.x0 ?? x0) + 6}" y="${b.at === 'bottom' ? Y(b.y0 ?? y0) - 7 : Y(b.y1 ?? y1) + 14}" font-size="10.5" font-weight="750" fill="${b.color}" stroke="rgba(7,3,13,.9)" stroke-width="3" paint-order="stroke">${esc(b.label)}</text>`).join('')}
    </svg><div class="tip" hidden></div></div>`;
  const box = el.firstChild, svg = box.firstChild;
  const near = (sx, sy) => { let bi = -1, bd = 26 * 26; pts.forEach((p, i) => { const d = (X(p.x) - sx) ** 2 + (Y(p.y) - sy) ** 2; if (d < bd) { bd = d; bi = i; } }); return bi; };
  const pos = (e) => { const r = svg.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * W, (e.clientY - r.top) / r.height * H, r]; };
  const tip = box.querySelector('.tip');
  const show = (e) => { const [sx, sy, r] = pos(e), i = near(sx, sy); if (i < 0) { tip.hidden = true; return; } const p = pts[i]; tip.hidden = false; tip.innerHTML = p.tip || `<b>${xf(p.x)}, ${yf(p.y)}</b>`;
    tip.style.left = Math.min(r.width - tip.offsetWidth - 4, Math.max(4, X(p.x) / W * r.width + 12)) + 'px'; tip.style.top = Math.max(4, Y(p.y) / H * r.height - tip.offsetHeight - 10) + 'px'; };
  box.onpointermove = show; box.onpointerleave = () => { tip.hidden = true; };
  box.onclick = (e) => { const [sx, sy] = pos(e), i = near(sx, sy); if (i >= 0 && o.onPick) o.onPick(pts[i].ref ?? pts[i]); else show(e); };
}
// month heatmap: rows = years, columns = Jan..Dec. months {YYYY-MM: {net, n|trades, wins}}; ref = the live strategy's months (diff mode)
function heatmap(el, months, { ref = null, diff = false } = {}) {
  if (!el) return;
  const keys = [...new Set(Object.keys(months || {}).concat(ref ? Object.keys(ref) : []))].sort();
  if (!keys.length) { el.innerHTML = '<div class="empty">No months yet.</div>'; return; }
  const val = (k) => { const a = months?.[k]?.net; if (!diff) return a ?? null; const b = ref?.[k]?.net; return a == null && b == null ? null : (a || 0) - (b || 0); };
  const vals = keys.map(val).filter(v => v != null), mx = Math.max(1, ...vals.map(Math.abs));
  const y0 = +keys[0].slice(0, 4), y1 = +keys[keys.length - 1].slice(0, 4);
  let h = '<div class="heat"><span></span>' + MONTHS.map(m => `<span class="hm">${m[0]}</span>`).join('');
  for (let y = y0; y <= y1; y++) {
    h += `<span class="hy">${y}</span>`;
    for (let m = 1; m <= 12; m++) {
      const k = `${y}-${String(m).padStart(2, '0')}`, v = val(k);
      if (v == null) { h += '<span class="c nil"></span>'; continue; }
      const t = Math.min(1, Math.abs(v) / mx), a = (.16 + .74 * Math.sqrt(t)).toFixed(2);
      h += `<button type="button" class="c" data-k="${k}" style="background:${v >= 0 ? `rgba(127,138,82,${a})` : `rgba(255,90,122,${a})`}" aria-label="${k}"><span>${kusd(v)}</span></button>`;
    }
  }
  el.innerHTML = h + `</div><div class="heat-i">Tap a month for its numbers.</div>`;
  const info = el.querySelector('.heat-i');
  el.querySelector('.heat').onclick = (e) => {
    const c = e.target.closest('.c[data-k]'); if (!c) return;
    el.querySelectorAll('.c.on').forEach(x => x.classList.remove('on')); c.classList.add('on');
    const k = c.dataset.k, a = months?.[k] || {}, b = ref?.[k], n = a.n ?? a.trades ?? 0;
    info.innerHTML = `<b>${fDate(k)}</b> · <b class="${cls(a.net)}">${susd(a.net ?? 0)}</b> · ${plural(n, 'trade')}${a.wins != null ? ` · ${a.wins} won` : ''}${b ? ` · live strategy <b class="${cls(b.net)}">${susd(b.net)}</b>` : ''}`;
  };
}

// ===================================================================== markdown: a small, safe renderer for the write-ups
// Every bit of text is HTML-escaped before any markup is added; links go out only to http(s) (or stay inside the app).
const MD_HEAD = /^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$/, MD_HR = /^\s{0,3}([-*_])(?:\s*\1){2,}\s*$/, MD_FENCE = /^\s{0,3}(`{3,}|~{3,})\s*([^\s`]*)/;
const MD_LIST = /^(\s*)([-*+]|\d{1,4}[.)])\s+(.*)$/, MD_QUOTE = /^\s{0,3}>\s?(.*)$/, MD_SEP = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;
let DOCFILE_ = null, DOCFILE_D = null;
function docByFile() {
  if (DOCFILE_ && DOCFILE_D === D) return DOCFILE_;
  DOCFILE_ = {}; DOCFILE_D = D;
  for (const d of [...(D?.docs?.writeups || []), ...(D?.docs?.archive || [])]) if (d.src) DOCFILE_[d.src.split('/').pop()] = d.slug;
  return DOCFILE_;
}
function inl(s) {
  const keep = [], put = (h) => { keep.push(h); return '\u0001' + (keep.length - 1) + '\u0002'; };
  let t = String(s ?? '');
  t = t.replace(/(`+)([^`]|[^`][\s\S]*?[^`])\1(?!`)/g, (_, f, c) => put(`<code>${esc(c.replace(/^ ([\s\S]*) $/, '$1'))}</code>`));
  t = t.replace(/\\([\\`*_{}\[\]()#+\-.!|~>])/g, (_, c) => put(esc(c)));
  t = esc(t);
  t = t.replace(/!?\[([^\]]*)\]\(\s*((?:[^()\s]|\([^()\s]*\))+)(?:\s+&quot;[\s\S]*?&quot;)?\s*\)/g, (m0, txt, url) => {
    const u = url.replace(/&(amp|lt|gt|quot|#39);/g, (m, k) => ({ amp: '&', lt: '<', gt: '>', quot: '"', '#39': "'" }[k])), label = txt || esc(u);
    if (/^https?:\/\//i.test(u)) return put(`<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${label}</a>`);
    if (/^#\/[\w\/%,.-]*$/.test(u)) return put(`<a href="${esc(u)}">${label}</a>`);
    const slug = docByFile()[u.split('#')[0].split('/').pop()];
    return slug ? put(`<a href="#/writeup/${encodeURIComponent(slug)}">${label}</a>`) : label;
  });
  t = t.replace(/&lt;(https?:\/\/(?:(?!&gt;)\S)+)&gt;/gi, (_, u) => put(`<a href="${u}" target="_blank" rel="noopener noreferrer">${u}</a>`));
  t = t.replace(/(^|[\s(])(https?:\/\/[^\s<]*[^\s<.,;:!?)\]'"])/gi, (_, a, u) => a + put(`<a href="${u}" target="_blank" rel="noopener noreferrer">${u}</a>`));
  t = t.replace(/\*\*(?=\S)([\s\S]*?\S)\*\*/g, '<strong>$1</strong>').replace(/(^|[^\w])__(?=\S)([\s\S]*?\S)__(?!\w)/g, '$1<strong>$2</strong>');
  t = t.replace(/(^|[^\w*])\*(?=[^\s*])([^*]*?[^\s*])\*(?![\w*])/g, '$1<em>$2</em>').replace(/(^|[^\w])_(?=[^\s_])([^_]*?[^\s_])_(?!\w)/g, '$1<em>$2</em>');
  t = t.replace(/~~(?=\S)([\s\S]*?\S)~~/g, '<del>$1</del>');
  for (let k = 0; k < 4 && t.includes('\u0001'); k++) t = t.replace(/\u0001(\d+)\u0002/g, (_, i) => keep[+i]);
  return t;
}
const mdText = (s) => String(s || '').replace(/`([^`]*)`/g, '$1').replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/[*_~]{1,2}(\S[^*_~]*?)[*_~]{1,2}/g, '$1').trim();
function mdSlug(s) { return 'h-' + mdText(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60); }
function md(src, opt = {}) {
  const toc = [], seen = {}, o = { ...opt, titleDone: false };
  return { html: mdBlocks(String(src || '').replace(/\r\n?/g, '\n').split('\n'), toc, seen, o), toc };
}
function mdBlocks(lines, toc, seen, opt) {
  const out = []; let i = 0;
  const isTable = (k) => lines[k] != null && lines[k].includes('|') && lines[k + 1] != null && lines[k + 1].includes('-') && MD_SEP.test(lines[k + 1]);
  const starts = (k) => { const l = lines[k]; return MD_HEAD.test(l) || MD_FENCE.test(l) || MD_QUOTE.test(l) || MD_HR.test(l) || MD_LIST.test(l) || isTable(k); };
  const closes = (l, f) => { const s = l.trim(); return s.length >= f.length && [...s].every(c => c === f[0]); };
  while (i < lines.length) {
    const l = lines[i]; let m;
    if (!l.trim()) { i++; continue; }
    if ((m = l.match(MD_FENCE))) {
      const f = m[1], body = []; i++;
      while (i < lines.length && !closes(lines[i], f)) body.push(lines[i++]);
      i++; out.push(`<pre><code>${esc(body.join('\n'))}</code></pre>`); continue;
    }
    if ((m = l.match(MD_HEAD))) {
      const lv = m[1].length; i++;
      if (opt.dropTitle && lv === 1 && !opt.titleDone) { opt.titleDone = true; continue; }
      let id = mdSlug(m[2]) || 'h'; if (seen[id]) id += '-' + (++seen[id]); else seen[id] = 1;
      if (lv === 2 || lv === 3) toc.push([lv, mdText(m[2]), id]);
      const tag = 'h' + Math.min(6, lv + 1);
      out.push(`<${tag} id="${id}">${inl(m[2])}</${tag}>`); continue;
    }
    if (MD_HR.test(l)) { out.push('<hr>'); i++; continue; }
    if (MD_QUOTE.test(l)) {
      const q = [];
      while (i < lines.length && lines[i].trim()) { const x = lines[i].match(MD_QUOTE); if (x) q.push(x[1]); else if (q.length && !starts(i)) q.push(lines[i]); else break; i++; }
      out.push(`<blockquote>${mdBlocks(q, [], seen, {})}</blockquote>`); continue;
    }
    if (isTable(i)) {
      const cells = (s) => { s = s.trim().replace(/\\\|/g, '\u0003'); if (s.startsWith('|')) s = s.slice(1); if (s.endsWith('|')) s = s.slice(0, -1); return s.split('|').map(c => c.trim().replace(/\u0003/g, '\\|')); };
      const hd = cells(lines[i]), al = cells(lines[i + 1]).map(c => c.startsWith(':') && c.endsWith(':') ? 'center' : c.endsWith(':') ? 'right' : '');
      i += 2; const rows = [];
      while (i < lines.length && lines[i].trim() && lines[i].includes('|')) rows.push(cells(lines[i++]));
      const st = (k) => al[k] ? ` style="text-align:${al[k]}"` : '';
      out.push(`<div class="md-tw"><table><thead><tr>${hd.map((c, k) => `<th${st(k)}>${inl(c)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${hd.map((_, k) => `<td${st(k)}>${inl(r[k] ?? '')}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`);
      continue;
    }
    if (MD_LIST.test(l)) {
      const blk = [];
      while (i < lines.length) {
        const x = lines[i];
        if (!x.trim()) { let j = i + 1; while (j < lines.length && !lines[j].trim()) j++; if (j < lines.length && (MD_LIST.test(lines[j]) || /^\s{2,}\S/.test(lines[j]))) { i = j; continue; } break; }
        if (MD_LIST.test(x) || /^\s{2,}\S/.test(x)) { blk.push(x); i++; continue; }
        if (blk.length && !starts(i)) { blk.push('  ' + x.trim()); i++; continue; }
        break;
      }
      out.push(mdList(blk)); continue;
    }
    const p = [];
    while (i < lines.length && lines[i].trim() && !(p.length && starts(i))) p.push(lines[i++]);
    out.push(`<p>${p.map((x, k) => inl(x.trim().replace(/\\$/, '')) + (k < p.length - 1 ? (/ {2,}$|\\$/.test(x) ? '<br>' : ' ') : '')).join('')}</p>`);
  }
  return out.join('\n');
}
function mdList(blk) {
  const root = [], stack = [];
  const open = (ind, ord, n) => { const L = { ind, ord, start: n, items: [] }, Pp = stack[stack.length - 1]; if (Pp && Pp.items.length && Pp.ind < ind) Pp.items[Pp.items.length - 1].kids.push(L); else root.push(L); stack.push(L); return L; };
  for (const raw of blk) {
    const m = raw.match(MD_LIST);
    if (m) {
      const ind = m[1].replace(/\t/g, '    ').length, ord = /\d/.test(m[2]), n = ord ? parseInt(m[2], 10) : 1;
      while (stack.length && stack[stack.length - 1].ind > ind) stack.pop();
      let L = stack[stack.length - 1];
      if (!L || L.ind < ind) L = open(ind, ord, n);
      else if (L.ord !== ord) { stack.pop(); L = open(ind, ord, n); }
      L.items.push({ text: m[3], kids: [] });
    } else if (stack.length) { const L = stack[stack.length - 1], it = L.items[L.items.length - 1]; if (it) it.text += ' ' + raw.trim(); }
  }
  const render = (L) => { const tag = L.ord ? 'ol' : 'ul';
    return `<${tag}${L.ord && L.start !== 1 ? ` start="${L.start}"` : ''}>${L.items.map(it => { const tm = it.text.match(/^\[([ xX])\]\s+([\s\S]*)$/);
      const body = tm ? `<span class="tk">${tm[1] === ' ' ? '' : '✓'}</span>${inl(tm[2])}` : inl(it.text);
      return `<li${tm ? ' class="task"' : ''}>${body}${it.kids.map(render).join('')}</li>`; }).join('')}</${tag}>`; };
  return root.map(render).join('');
}

// ===================================================================== routes: five groups, the same on the phone tab bar and the desktop sidebar
const GROUPS = [
  { id: 'today', label: 'Today', icon: 'today', pages: [['today', 'Today', 'today', 'Is the bot OK, how much today, what is next'], ['brief', 'Briefing', 'doc', 'What the bot plans this morning, and how it went'], ['day', 'Day plan', 'clock', 'Today’s hours: when the bot can trade, news times'],
    ['levels', 'Levels', 'target', 'The prices the bot is watching today'], ['cockpit', 'Eval cockpit', 'prop', 'What one loss or one win does to the eval, in $']] },
  { id: 'accounts', label: 'Accounts', icon: 'wallet', pages: [['accounts', 'Accounts', 'wallet', 'Each account: open trade, orders, past trades']] },
  { id: 'chart', label: 'Chart', icon: 'chart', pages: [['chart', 'Chart', 'chart', 'Live price chart with the key levels']] },
  { id: 'trades', label: 'Trades', icon: 'trades', pages: [['trades', 'Trades', 'trades', 'Every trade, with $ won or lost'], ['recaps', 'Recaps', 'replay', 'Each trade: why it entered, what we learned'],
    ['weekly', 'Weekly', 'results', 'The weekly review: trades, $, what to watch next week'], ['results', 'Results', 'results', 'How the strategy did on past years (test)'],
    ['replays', 'Replays', 'replay', 'Step through each trade day'], ['stops', 'Stop Sizes', 'stops', 'Wider stop = fewer contracts, same $ risk']] },
  { id: 'lab', label: 'Lab', icon: 'lab', pages: [['lab', 'Overview', 'layers', 'What the latest research found'], ['experiments', 'Experiments', 'lab', 'Every backtest, stored with its data'],
    ['writeups', 'Write-ups', 'doc', 'Findings in plain words, plus the archive'], ['losses', 'Losses', 'loss', 'Why the bot loses, and how much'],
    ['evals', 'Evals', 'sim', 'Odds of passing an MFFU eval (estimate)'], ['intraday', 'Intraday', 'heat', 'Which days and hours win most'],
    ['setups', 'Rejected setups', 'loss', 'Trades the bot skipped, and why'],
    ['learned', 'Lessons', 'learned', 'What the replay trades teach']] },
  { id: 'system', label: 'System', icon: 'modules', pages: [['system', 'Overview', 'modules', 'Every part of the bot'], ['strategy', 'Strategy', 'rules', 'The locked strategy in plain words'],
    ['engine', 'Paper bot', 'engine', 'Zlarior cloud paper bot: state, position, events'], ['eval', 'MFFU Eval', 'prop', 'Balance, $ to pass, $ room left'],
    ['news', 'News', 'news', 'USD events, the bot’s blackouts, headlines'],
    ['risk', 'Risk & Sizing', 'risk', 'How many contracts, and the $ loss limits'], ['activity', 'Activity', 'trades', 'Every fill and outcome, newest first'],
    ['alerts', 'Notifications', 'alerts', 'Phone notifications for every fill and outcome'],
    ['remote', 'Remote', 'radar', 'Stop the PC bot or close its trade from the phone'],
    ['sources', 'Data Sources', 'sources', 'Where every number comes from'], ['archive', 'Archive', 'archive', 'Previous strategy: Liquidity Engine, Oct 17'],
    ['settings', 'Settings', 'settings', 'App, refresh and look settings']] },
];
// the previous strategy (Liquidity Engine, locked 2026-10-17): its pages live under System → Archive (research/archive/engine-2026-10-17)
const ARCH = 'Archive: previous strategy (Liquidity Engine, Oct 17)';
const DETAIL = { run: { group: 'lab', label: 'Experiment', back: 'experiments' }, writeup: { group: 'lab', label: 'Write-up', back: 'writeups' },
  compare: { group: 'lab', label: 'Compare runs', back: 'experiments' },
  // archive pages (back = the Archive page)
  cold: { group: 'system', label: 'Cold-streak filter · archive', back: 'archive' }, variants: { group: 'system', label: 'Variants · archive', back: 'archive' },
  study: { group: 'system', label: 'Study trades · archive', back: 'archive' }, oldresults: { group: 'system', label: 'Old results · archive', back: 'archive' },
  oldevals: { group: 'system', label: 'Old Monte Carlo · archive', back: 'archive' }, oldheat: { group: 'system', label: 'Old intraday heat · archive', back: 'archive' } };
const PAGES = {};
GROUPS.forEach(g => g.pages.forEach(([id, label, ic, desc]) => { PAGES[id] = { id, label, icon: ic, desc, group: g.id }; }));
const ALIAS = { account: 'accounts', positions: 'accounts', position: 'accounts', orders: 'accounts', broker: 'accounts', modules: 'system', home: 'today', overview: 'lab', lessons: 'learned', runs: 'experiments', docs: 'writeups', loss: 'losses', mffu: 'eval', rules: 'strategy',
  calendar: 'news', events: 'news', headlines: 'news', montecarlo: 'evals', heat: 'intraday', hours: 'intraday', rejected: 'setups', rejections: 'setups', reasons: 'setups', previous: 'archive', old: 'archive', engine_archive: 'archive',
  briefing: 'brief', analyst: 'brief', recap: 'brief', plan: 'day', clock: 'day', session: 'day', notifications: 'alerts', notify: 'alerts', control: 'remote', kill: 'remote', remotecontrol: 'remote', push: 'alerts', feed: 'activity', fills: 'activity', week: 'day', checklist: 'day', level: 'levels', setup: 'levels', tracker: 'levels', whatif: 'cockpit', cards: 'recaps', review: 'weekly', weekreview: 'weekly' };
const OLD_DATA = ['results', 'replays', 'variants', 'learned', 'study', 'stops', 'sources'];      // the old Data tab (#/data opens the last one)
// 3D background presets: today, chart, trades, results, lab, losses, eval, engine, settings (each page uses its group's)
const SCENE = { accounts: 'eval', replays: 'trades', stops: 'results', experiments: 'lab', run: 'lab', compare: 'lab', writeups: 'lab', writeup: 'lab', learned: 'lab', variants: 'lab', study: 'lab',
  evals: 'eval', intraday: 'lab', setups: 'lab', system: 'engine', strategy: 'engine', cold: 'engine', risk: 'engine', alerts: 'engine', remote: 'engine', activity: 'today', sources: 'engine', news: 'today',
  archive: 'engine', recaps: 'trades', weekly: 'results', oldresults: 'results', oldevals: 'eval', oldheat: 'lab', day: 'today', brief: 'today', levels: 'chart', cockpit: 'eval' };
const groupOf = (p) => PAGES[p]?.group || DETAIL[p]?.group || 'today';
const titleOf = (p) => DETAIL[p]?.label || (p === 'lab' ? 'Lab' : p === 'system' ? 'System' : PAGES[p]?.label) || 'Today';
let D = null, PAGE = null, ARG = null, RTOK = 0, routed = false;

function nav() {
  $('#nav').innerHTML = GROUPS.map(g => `<a href="#/${g.pages[0][0]}" data-g="${g.id}" class="g">${icon(g.icon)}<span>${g.label}</span></a>` +
    (g.pages.length > 1 ? `<div class="kids" data-kids="${g.id}">${g.pages.map(([id, l, ic]) => `<a href="#/${id}" data-p="${id}">${icon(ic)}<span>${l}</span></a>`).join('')}</div>` : '')).join('');
  $('#tabs').innerHTML = GROUPS.map(g => `<a href="#/${g.pages[0][0]}" data-t="${g.id}">${icon(g.icon)}<span>${g.label}</span></a>`).join('');
  $('#refresh').innerHTML = icon('refresh');
}
function route() {
  const parts = (location.hash || '#/today').replace(/^#\/?/, '').split('/');
  let p = parts[0] || 'today';
  const arg = parts.slice(1).join('/');
  if (p === 'data') p = OLD_DATA.includes(store.get('dataSub')) ? store.get('dataSub') : 'results';
  if (ALIAS[p]) p = ALIAS[p];
  if (!PAGES[p] && !DETAIL[p]) p = 'today';
  if (OLD_DATA.includes(p)) store.set('dataSub', p);
  PAGE = p; try { ARG = arg ? decodeURIComponent(arg) : null; } catch { ARG = arg; }
  const g = groupOf(p), G = GROUPS.find(x => x.id === g);
  $$('#nav a[data-g]').forEach(a => { const on = a.dataset.g === g; a.classList.toggle('cur', on); a.classList.toggle('on', on && G.pages.length < 2); });
  $$('#nav .kids').forEach(k => k.classList.toggle('on', k.dataset.kids === g));
  $$('#nav .kids a').forEach(a => a.classList.toggle('on', a.dataset.p === p || (!!DETAIL[p] && a.dataset.p === DETAIL[p].back)));
  $$('#tabs a').forEach(a => a.classList.toggle('on', a.dataset.t === g));
  $('#title').textContent = titleOf(p);
  $('#crumb').textContent = G && G.pages.length > 1 && p !== G.pages[0][0] ? G.label : '';
  document.title = titleOf(p) + ' · Zenith';     // the app's name (Zenith, owner 2026-10-31); the strategy (LIT) shows on every page
  subBar(p, g);
  stopReplay(); closeSheet(); closeDD();
  if (routed) FX?.warp();
  FX?.scene?.(SCENE[p] || p);               // the background's mood follows the page (fx presets; unknown ids fall back to today)
  routed = true;
  const pg = $('#page'); pg.classList.add('entering'); clearTimeout(route._t); route._t = setTimeout(() => pg.classList.remove('entering'), 1000);
  render();
  scrollTo(0, 0);
}
function subBar(p, g) {
  const sub = $('#sub'), G = GROUPS.find(x => x.id === g);
  sub.className = 'sub';
  if (DETAIL[p]) {
    sub.classList.add('mb');
    const d = DETAIL[p], [pr, nx] = D ? neighbours(p, ARG) : [null, null];
    sub.innerHTML = `<div class="modbar"><button class="chipbtn back" type="button" data-go="${d.back}">${icon('back')}<span>${PAGES[d.back].label}</span></button><span style="flex:1"></span>
      ${pr ? `<button class="chipbtn" type="button" data-go="${p}" data-arg="${esc(pr[0])}" title="${esc(pr[1])}" aria-label="Previous: ${esc(pr[1])}">${icon('left')}<span>Previous</span></button>` : ''}
      ${nx ? `<button class="chipbtn" type="button" data-go="${p}" data-arg="${esc(nx[0])}" title="${esc(nx[1])}" aria-label="Next: ${esc(nx[1])}"><span>Next</span>${icon('right')}</button>` : ''}</div>`;
  } else if (G && G.pages.length > 1) {
    sub.classList.add('grp');
    sub.innerHTML = `<div class="strip">${G.pages.map(([id, l, ic]) => `<button type="button" data-go="${id}" class="${id === p ? 'on' : ''}">${icon(ic)}<span>${l}</span></button>`).join('')}</div>`;
    const on = sub.querySelector('.strip .on'), st = sub.querySelector('.strip');
    if (on && st) st.scrollLeft = Math.max(0, on.offsetLeft - (st.clientWidth - on.offsetWidth) / 2);
  } else sub.innerHTML = '';
}
// previous / next item for the detail pages (in the order the list pages show them)
function neighbours(p, arg) {
  const list = p === 'run' ? xRows(true).map(r => [r.id, r.title]) : p === 'writeup' ? docOrder().map(d => [d.slug, d.title]) : [];
  const i = list.findIndex(x => x[0] === arg);
  return i < 0 ? [null, null] : [list[i - 1] || null, list[i + 1] || null];
}
document.addEventListener('click', (e) => {
  const g = e.target.closest('[data-go]'); if (!g) return;
  e.preventDefault();
  location.hash = '#/' + g.dataset.go + (g.dataset.arg ? '/' + encodeURIComponent(g.dataset.arg) : '');
});
addEventListener('hashchange', route);
addEventListener('scroll', () => document.documentElement.classList.toggle('scrolled', scrollY > 4), { passive: true });

const VIEWS = {};
// soft: redraw in place (a filter changed) without the entry animation and count-ups
function render(soft = false) {
  const el = $('#page');
  RTOK++;
  FX?.detachAll();                      // 3D views are kept and re-attached by key when the page draws again
  if (!D) {                             // Home draws from the small home.json (hub.js) while data.json is still on its way
    if (PAGE === 'today' && window.HOMEJ && window.HUB) { try { VIEWS.today(el); window.__homeDrawn = true; } catch (err) { console.error(err); el.innerHTML = skel(3); } return; }
    el.innerHTML = skel(3); return;
  }
  if (!soft) { el.style.animation = 'none'; void el.offsetWidth; el.style.animation = ''; }
  try { (VIEWS[PAGE] || VIEWS.today)(el); }
  catch (err) { console.error(err); el.innerHTML = `<div class="card"><b>Could not draw this page.</b><div class="note">${esc(err.message)}</div></div>`; }
  if (!soft) countAll(el);
}
// a lazy step (fetch) only draws while the page that asked for it is still the one on screen
const still = (fn) => { const t = RTOK; return (...a) => { if (t === RTOK) fn(...a); }; };

// ===================================================================== shared page parts
const head = (eyebrow, title, desc = '', right = '') => `<header class="hero"><div><div class="eyebrow">${eyebrow}</div><h2>${title}</h2>${desc ? `<p>${desc}</p>` : ''}</div>${right ? `<div class="hero-r">${right}</div>` : ''}</header>`;
const howto = (id, html) => `<details class="howto" data-howto="${id}"${store.get('howto.' + id, false) ? ' open' : ''}><summary>${icon('info')}<span>How to read this</span>${icon('down', 'chev')}</summary><div class="howto-b">${html}</div></details>`;
document.addEventListener('toggle', (e) => { const d = e.target; if (d?.matches?.('details[data-howto]')) store.set('howto.' + d.dataset.howto, d.open); }, true);
const secH = (t, right = '') => `<div class="sec-h"><span>${t}</span><i></i>${right}</div>`;
const skel = (n = 3, k = '') => Array.from({ length: n }, () => `<div class="skel ${k}"></div>`).join('');
const skLines = (n = 6) => `<div class="sk-lines">${'<i></i>'.repeat(n)}</div>`;
const emptyBox = (title, text = '', extra = '') => `<div class="empty">${title ? `<b>${title}</b>` : ''}${text}${extra}</div>`;
const failBox = (e) => `<div class="empty"><b>Could not load this.</b>${esc(e?.message || e)}. It loads again when you are online.</div>`;
const segHTML = (id, opts, cur, k = '') => `<div class="seg ${k}" id="${id}">${opts.map(([v, l]) => `<button type="button" data-v="${esc(v)}" class="${String(v) === String(cur) ? 'on' : ''}">${l}</button>`).join('')}</div>`;
function onSeg(id, fn) { const s = $('#' + id); if (s) s.onclick = (e) => { const b = e.target.closest('button[data-v]'); if (!b) return; $$('button', s).forEach(x => x.classList.toggle('on', x === b)); fn(b.dataset.v); }; }
const statBox = (label, value, sub = '', k = '') => `<div class="stat"><span>${label}</span><b class="${k}">${countable(value)}</b>${sub ? `<em>${sub}</em>` : ''}</div>`;
// a plain count or a $ amount in a stat tile counts up when the page opens (countAll); anything else is shown as it is
function countable(v) {
  if (typeof v === 'number' && Number.isFinite(v)) return `<span data-count="${v}">${Math.round(v).toLocaleString('en-US')}</span>`;
  const s = String(v ?? ''), m = s.match(/^([+−-]?)\$([\d,]+)$/);
  if (m) return `<span data-count="${(m[1] && m[1] !== '+' ? -1 : 1) * +m[2].replace(/,/g, '')}" data-fmt="${m[1] ? 's$' : '$'}">${s}</span>`;
  if (/^\d{1,6}$/.test(s)) return `<span data-count="${s}">${(+s).toLocaleString('en-US')}</span>`;
  return s;
}

// ===================================================================== lazy data: run files and write-ups (cached; versioned URLs so the offline cache stays right)
const RUNC = new Map(), DOCC = new Map();
const getJSON = (url) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
function getRun(id) {
  const meta = runMeta(id);
  if (!meta) return Promise.reject(new Error(`No run “${id}” in this build`));
  const v = meta.v || D.built, key = id + '@' + v;
  if (!RUNC.has(key)) RUNC.set(key, getJSON(`runs/${encodeURIComponent(id)}.json?v=${encodeURIComponent(v)}`).then(prepRun).catch(e => { RUNC.delete(key); throw e; }));
  return RUNC.get(key);
}
function prepRun(r) {
  const C = r.trade_cols || [];
  r.T = (r.trades || []).map(a => { const o = {}; C.forEach((c, i) => { o[c] = a[i]; }); return o; }).sort((a, b) => (a.entry_t || 0) - (b.entry_t || 0));
  r.days = r.days || [];
  return r;
}
function getDoc(d) {
  const v = d.v || D.built, key = d.slug + '@' + v;
  if (!DOCC.has(key)) DOCC.set(key, fetch(`writeups/${encodeURIComponent(d.slug)}.md?v=${encodeURIComponent(v)}`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.text(); }).catch(e => { DOCC.delete(key); throw e; }));
  return DOCC.get(key);
}

// ===================================================================== the run library (research/runs via data.json → lab)
const FAM = { baseline: ['Live strategy', '#eef1f8'], risk: ['Risk', '#f2c35b'], stops: ['Stops', '#ff6b9a'], targets: ['Targets', '#7f8a52'], management: ['Management', '#7fa6bd'],
  bias: ['Bias', '#ff9b5c'], filters: ['Filters', '#c9a06a'], timing: ['Timing', '#4b7a99'], other: ['Other', '#a9b1c3'] };
const STAT = { baseline: ['Live strategy', 'st-baseline', '#ffffff'], 'adopt-candidate': ['Adopt candidate', 'st-adopt-candidate', '#7f8a52'], promising: ['Promising', 'st-promising', '#7f8a52'],
  rejected: ['Rejected', 'st-rejected', '#ff5a7a'], info: ['Info', 'st-info', '#8a93a8'], finding: ['Finding', 'st-finding', '#c9a06a'], archive: ['Archive', 'st-archive', '#8a93a8'] };
const famChip = (f) => { const x = FAM[f] || [f || 'Other', '#a9b1c3']; return `<span class="chip fam" style="--c:${x[1]}">${esc(x[0])}</span>`; };
const stChip = (s) => { const x = STAT[s] || [s || 'Info', 'st-info']; return `<span class="chip ${x[1]}">${esc(x[0])}</span>`; };
const stColor = (s) => (STAT[s] || STAT.info)[2];
const LAB = () => D?.lab || { runs: [] };
// which strategy's runs the Lab pages show: LIT (live) by default; the old engine's for #/experiments/archive and for a run or
// a comparison of engine runs (data.json lab: every row has `strategy`, `baseline` = lit_live, `archive_baseline` = baseline)
const liveStrat = () => LAB().live_strategy || 'engine';
const ALLRUNS = () => LAB().runs || [];
const runMeta = (id) => ALLRUNS().find(r => r.id === id) || null;
function scope() {
  const live = liveStrat(); if (live !== 'lit') return live;
  if (PAGE === 'run') return runMeta(ARG)?.strategy || live;
  if (PAGE === 'compare') return runMeta(String(ARG || '').split(',')[0])?.strategy || live;
  if (PAGE === 'experiments' && ARG === 'archive') return 'engine';
  return live;
}
const archived = () => liveStrat() === 'lit' && scope() === 'engine';
const RUNS_ = () => liveStrat() !== 'lit' ? ALLRUNS() : ALLRUNS().filter(r => (r.strategy || 'engine') === scope());
const baseId = () => archived() ? (LAB().archive_baseline || 'baseline') : (LAB().baseline || 'baseline');
const LITS = () => liveStrat() === 'lit' && !archived();         // the LIT rule: judged on 2026; 2021-25 is a reference line
const baseMeta = () => runMeta(baseId());
const sp = (r, s) => r?.spans?.[s] || {};
// the owner's adoption rule. LIT (2026-10-18): better than the live LIT run in 2026 (net and PF; the research picks on Jan-Jun
// and checks on Jul-Oct), 2-4 trades a week; 2021-25 is a reference line only. The archived engine experiments: better in 2026
// AND 2021-25, 2-4 trades a week in both.
const inFreq = (t) => ok(t) && t >= 2 && t <= 4;
function ruleCheck(r) {
  const b = baseMeta(), isB = !b || r.id === b.id, lit = LITS();
  const better = (a, x) => a.n && x.n ? (a.net > x.net && (a.pf || 0) >= (x.pf || 0)) : null;
  const freq = inFreq(sp(r, '2026').tpw) && (lit || inFreq(sp(r, '2021-25').tpw));
  const y26 = isB ? null : better(sp(r, '2026'), sp(b, '2026')), y21 = isB ? null : better(sp(r, '2021-25'), sp(b, '2021-25'));
  return { y26, y21, freq, lit, all: !isB && y26 && (lit || y21) && freq };
}
function rcHTML(r) {
  const c = ruleCheck(r), p = (v, t, k = '') => `<span class="${k || (v == null ? '' : v ? 'ok' : 'no')}">${icon(k ? 'minus' : v == null ? 'minus' : v ? 'check' : 'close')}${t}</span>`;
  return c.lit ? `<div class="rc">${p(c.y26, 'beats live 2026')}${p(c.freq, '2-4 a week')}${p(null, `2021-25 ${c.y21 == null ? '' : c.y21 ? 'better' : 'worse'} (reference)`, 'ref')}</div>`
    : `<div class="rc">${p(c.y26, 'beats live 2026')}${p(c.y21, 'beats live 2021-25')}${p(c.freq, '2-4 a week')}</div>`;
}
const runLink = (id) => `#/run/${encodeURIComponent(id)}`;
// $ per month the way the run library counts it (tools/runlib.py): net ÷ (trading sessions ÷ 21). Sessions come from the
// 5-year export's day list (or a run's own days), so the same period shows the same number on every page.
const monthsBetween = (a, b) => Math.max(1, (Date.parse(b) - Date.parse(a)) / (30.44 * 864e5));
function sessionsIn(a, b, days) { let n = 0; for (const d of days || D?.results?.days || []) { const x = String(d[0]); if (x >= a && x <= b) n++; } return n; }
const tradeMonths = (a, b, days) => { const n = sessionsIn(a, b, days); return n ? n / 21 : monthsBetween(a, b); };
const perMonth = (net, a, b, days) => ok(net) && a && b ? net / tradeMonths(a, b, days) : null;
// the live size rules (live_model.json via data.json): cold-streak size, late-entry and trending-day multipliers
function sizeRules() {
  const S = D?.strategy || {}, ef = S.equity_filter || D?.cold?.config || {}, pr = S.params || {}, sz = S.sizing || {};
  const cold = ef.cold_size ?? (ef.cold_mode === 'skip' ? 0 : ef.cold_mode === 'half' ? 0.5 : 1);
  return { risk: pr.risk_usd ?? D?.sizing?.risk_usd ?? 800, ref: pr.risk_ref_stop ?? D?.sizing?.risk_ref_stop ?? 20, cold, late: sz.late_mult ?? null, trend: 0.5,
    lb: ef.lookback ?? 15, thr: ef.min_sum_r ?? 0, beTrend: pr.be_at_r_trending || null, maxDay: pr.max_trades_day ?? D?.sizing?.max_trades_day ?? 1, press: sz.press ?? null };
}
const sizeWord = (m) => !ok(m) ? '—' : m >= 1 ? 'full' : m === 0.5 ? 'half' : m === 0.25 ? 'quarter' : m === 0 ? 'skip' : '×' + num(m, 2);
// micros for a stop: the budget ($risk, less beyond the reference stop), at most 40; size rules multiply and round down once, never below 1
function microsFor(stop, mult = 1) {
  const R = sizeRules(), budget = R.risk * Math.min(1, R.ref / stop), base = Math.min(40, Math.floor(budget / (stop * 2)));
  const m = mult >= 1 || base < 1 ? base : Math.max(1, Math.floor(base * mult));
  return { budget, base, m, usd: m * stop * 2 };
}
const ownerRules = () => { const t = archived() ? '2-4 trades a week; judged on 2026 and 2021-25; evals decided within 2 weeks, no pass slower than 3 weeks (the rule for the previous strategy)' : LAB().owner_rules;
  return t ? `<div class="ownr">${icon('flag')}<span><b>The owner’s rules:</b> ${esc(t)}.</span></div>` : ''; };
const docLink = (slug) => `#/writeup/${encodeURIComponent(slug)}`;
const allDocs = () => [...(D?.docs?.writeups || []), ...(D?.docs?.archive || [])];
const docsForRun = (id) => allDocs().filter(d => (d.runs || []).includes(id) || (d.runs_linked || []).includes(id) || runMeta(id)?.writeup_slug === d.slug);

// ===================================================================== sheets (trade reports)
function sheet(headHTML, bodyHTML, footHTML = '', label = 'Details') {
  closeSheet();
  const w = document.createElement('div'); w.className = 'sheet-wrap';
  w.innerHTML = `<div class="scrim"></div><aside class="sheet" role="dialog" aria-modal="true" aria-label="${esc(label)}"><div class="grab"></div>
    <header class="sh-h">${headHTML}<button class="btn ghost icon" data-x type="button" aria-label="Close">${icon('close')}</button></header>
    <div class="sh-b">${bodyHTML}</div>${footHTML ? `<footer class="sh-f">${footHTML}</footer>` : ''}</aside>`;
  document.body.appendChild(w);
  requestAnimationFrame(() => w.classList.add('on'));
  w.querySelector('.scrim').onclick = closeSheet; w.querySelector('[data-x]').onclick = closeSheet;
  document.addEventListener('keydown', escSheet);
  return w;
}
function escSheet(e) { if (e.key === 'Escape') closeSheet(); }
function closeSheet() { document.removeEventListener('keydown', escSheet); $$('.sheet-wrap').forEach(w => { w.classList.remove('on'); setTimeout(() => w.remove(), 220); }); }
const nbox = (k, v) => `<div><span>${k}</span><b>${v}</b></div>`;

// ===================================================================== live status (top bar)
const LV = () => D?.live || {};
// the live strategy: LIT (live_model.json "model": "lit", no cold-streak filter) or the old Liquidity Engine
const isLIT = () => (LV().model || D?.strategy?.model) === 'lit';
const stratName = () => { const n = String(LV().strategy || D?.strategy?.label || (isLIT() ? 'LIT' : 'Liquidity Engine')).split(' (')[0].split(' - ')[0]; return n === 'LIT' ? 'Zlarior' : n; };   // the LIT bot's display name is "Zlarior" (2026-10-25); the engine: "Liquidity Engine"
// LIT's size rule now: the weekly stop (after 2 stop-outs in a calendar week, half size for the rest of it)
const litWeek = () => (LV().lit_rules || {}).weekly_stop || null;
const litMonday = () => (LV().lit_rules || {}).monday || null;
// LIT's model states -> the five steps (Sweep, CISD, Limit, Trade, Done); the engine's states are matched exactly
function stepIdx(lv) {
  const m = String(lv.model_state || '');
  if (!isLIT()) return STEPS.indexOf(m);
  if (/IN TRADE/.test(m)) return 3; if (/done for today/.test(m)) return 4; if (/tapped/.test(m)) return 2; if (/limit armed/.test(m)) return 1;
  if (/watching/.test(m)) return 0; return -1;
}
const stepLabels = () => isLIT() ? ['Sweep', 'CISD', 'Limit', 'Trade', 'Done'] : STEP_L;
// the old strategy's paper ledger next to LIT (cloud state "shadow"): a small card
function shadowCard() {
  const sh = LV().shadow; if (!sh) return '';
  const L = Object.values(sh.ledger || {}), net = L.reduce((a, v) => a + (v.usd || 0), 0), ev = sh.eval || {};
  const since = sh.first_run ? new Date(sh.first_run * 1000).toISOString().slice(0, 10) : '';
  return `<div class="card"><div class="card-h"><h3>Previous strategy · paper shadow</h3><button class="chipbtn" type="button" data-go="archive">${icon('archive')}<span>Archive</span></button></div>
    <p class="card-d" style="margin:0 0 10px">${esc(String(sh.label || sh.model || 'Liquidity Engine').split(' (')[0])} (locked Oct 17) keeps trading on paper next to LIT, with no alerts, so it can come back.</p>
    <div class="kv"><div><span>Paper ledger</span><b class="${cls(net)}">${susd(net)}</b></div><div><span>Trades</span><b>${L.length}${since ? ` since ${esc(fDate(since))}` : ''}</b></div>
      <div><span>Eval tracker</span><b class="${cls(ev.profit)}">${ok(ev.profit) ? susd(ev.profit) : '—'}</b></div><div><span>Now</span><b>${esc(sh.position ? 'in a trade' : 'flat')}</b></div></div>
    <p class="small mut" style="margin:10px 0 0">${esc(sh.error ? 'Error: ' + sh.error : (sh.model_state || ''))}</p></div>`;
}
// the entry windows: LIT 02:00-15:30 ET (live_model.json lit.window, London + New York); the old engine the two NY killzones
const litWin = () => ((D?.strategy?.lit || {}).window || [[120, 930]]);
const hmM = (m) => `${pad2(Math.floor(m / 60))}:${pad2(m % 60)}`;
function sessionNow(ts = Date.now() / 1000) {
  const e = et(ts), mod = e.h * 60 + e.mi, wk = !['Sat', 'Sun'].includes(e.wd), lit = isLIT();
  const kz = lit ? litWin().map(([a, b]) => [a, b, `LIT window ${hmM(a)}–${hmM(b)}`]) : [[570, 690, 'NY AM killzone'], [810, 930, 'NY PM killzone']];
  const inkz = wk && kz.find(([a, b]) => mod >= a && mod < b);
  const open = wk && mod >= (lit ? Math.max(0, kz[0][0] - 10) : 570) && mod < 960;
  let next = null;
  if (wk) { const k = kz.find(([a]) => mod < a); if (k) next = [k[2], k[0] - mod]; }
  return { e, inkz, open, next, wk };
}
function status() {
  const lv = LV(), el = $('#status');
  if (!lv.last_run) { el.innerHTML = '<span class="dot off"></span><span class="lbl">no live data</span>'; return; }
  const age = Date.now() / 1000 - lv.last_run, s = sessionNow();
  const on = s.open && age < 40 * 60, stale = s.open && age >= 40 * 60;
  el.innerHTML = `<span class="dot ${on ? '' : stale ? 'warn' : 'off'}"></span><span class="lbl">${on ? 'LIVE · ' : stale ? 'STALE · ' : s.wk ? 'CLOSED · ' : 'WEEKEND · '}</span>${ago(lv.last_run)}`;
  el.title = `Cloud monitor last ran ${new Date(lv.last_run * 1000).toLocaleString()}`;
  $('#sideRun').textContent = 'Last run ' + ago(lv.last_run);
  $('#sideSub').textContent = `${lv.runs || 0} runs · ${lv.health?.last_bar || ''}`;
}
const STEPS = ['WAITING FOR SWEEP', 'ARMED - HUNTING IFVG', 'ORDER PENDING', 'IN TRADE', 'DONE FOR DAY'];
const STEP_L = ['Sweep', 'IFVG', 'Order', 'Trade', 'Done'];

// ===================================================================== 3D layer (fx.js: three.js views, particle field, card auras, tap sparks)
let FX = null, FXP = null;
const FXV = '1401cb03';
// Deep space by default (owner 2026-10-29: "make it look cooler ... almost like 3D space"; before: calm, OFF since 2026-10-25).
// One-time: an 'off' saved under the calm default is cleared once so the phone opens on the space scene; a choice made after
// this version is kept. Settings > 3D effects: Max / Lite / Off (Off = the static CSS sky). Automated browsers (tests) start
// off unless they ask (?fx=max|lite), so the other UI tests stay fast and identical.
try { if (!store.get('clean.fx2', false)) { if (store.get('fx', null) === 'off') localStorage.removeItem('le.fx'); store.set('clean.fx2', true); } } catch { }
const FXQ = (location.search.match(/[?&]fx=(max|lite|off)\b/) || [])[1];
const fxPref = () => FXQ || store.get('fx', navigator.webdriver ? 'off' : 'max');
const fxBg = () => store.get('fxbg', 'space');
const fxOn = () => !!FX && FX.Q.level !== 'off';
function loadFX() {
  if (FXP || fxPref() === 'off') return FXP;
  FXP = import('./fx.js?v=' + FXV).then((m) => {
    FX = m; FX.init({ level: fxPref(), bg: fxBg() }); FX.scene?.(SCENE[PAGE] || PAGE || 'today');
    window.MissionSync?.fx();          // satellites, aurora, shooting stars (mission.js)
    if (store.get('gyro', false)) armGyro();
    if (D) { FX.mood(moodNow()); render(true); }
    return m;
  }).catch((e) => { console.warn('3D effects unavailable', e); FX = null; });
  return FXP;
}
// LIT panels (litkit.js: Day clock, Setup tracker, Levels board, Eval cockpit, Week planner, checklist), loaded after the first paint
let LK = null, LKP = null;
const LKV = 'c5a52b40';           // litkit.js changed (night-feedsB: the real 50K eval, never the 25K #2 or the cloud's PAPER placeholder)
function loadLK() {
  if (LKP) return LKP;
  LKP = import('./litkit.js?v=' + LKV).then((m) => { LK = m; if (D) render(true); return m; }).catch((e) => { console.warn('LIT panels unavailable', e); LK = null; });
  return LKP;
}
const lkCtx = () => (LK && D ? LK.fromCloud(D, Date.now() / 1000) : null);
// trade charts (tradechart.js: a trade drawn like TradingView's Long / Short Position tool on the real candles), loaded on demand;
// the replay trades' bars + markers are in replays/<id>.json (tools/export_replays.py -> tools/build_web_dashboard.py)
let TC = null, TCP = null;
const TCV = '3dd26fe6';
function loadTC() {
  if (TCP) return TCP;
  TCP = import('./tradechart.js?v=' + TCV).then((m) => { TC = m; return m; }).catch((e) => { console.warn('trade chart unavailable', e); TCP = null; throw e; });
  return TCP;
}
// live status panel (live_panel.js): is the PC bot trading the eval (verdict, account, feed, LIT stage), the open trade's chart
let LPP = null;
const LPV = 'lp3';
function loadLP() { if (!LPP) LPP = import('./live_panel.js?v=' + LPV).catch((e) => { console.warn('live panel unavailable', e); LPP = null; throw e; }); return LPP; }
function lpMount(box, where) { if (!box) return; loadLP().then((m) => { if (box.isConnected && D) m.mount(box, D, { where, loadTC }); }).catch(() => { if (box.isConnected) box.innerHTML = ''; }); }
// a paper / live trade has no replay record: its chart is drawn from the recent 5m bars in data.json when they cover the entry
const tcLive = (t) => !!(t && !t.chart && t.entry_t && t.entry != null && t.stop != null && (LV().bars || []).length && LV().bars[0][0] <= t.entry_t);
const tcAvail = (t) => !!(t && (t.chart || tcLive(t)));
const tcBtn = (t) => (tcAvail(t) ? `<span class="tcb" role="button" tabindex="0" data-chart aria-label="Open the trade chart">${icon('chart')}Chart</span>` : '');
function tcMount(box, t, opts = {}) {
  if (!box) return;
  if (!tcAvail(t)) { box.innerHTML = `<div class="note">No chart for this trade: charts are drawn for the ${esc(isLIT() ? 'LIT' : '')} replay trades of 2026 (1-minute data) and for paper trades inside the recent bars.</div>`; return; }
  box.innerHTML = skLines(4);
  loadTC().then((m) => (t.chart ? m.load(t.chart, { base: 'replays/' }) : m.fromTrade({ ...t, id: 'live_' + t.entry_t }, LV().bars || [])))
    .then((rec) => { if (box.isConnected) TC.mount(box, rec, opts); })
    .catch((e) => { console.warn('trade chart', e); if (box.isConnected) box.innerHTML = '<div class="note">The chart could not load (offline?). Pull to refresh and try again.</div>'; });
}
// a cloud paper-ledger row as a trade row (prices + entry time, so its chart can be drawn from the recent bars)
const paperTrade = (v) => ({ day: v.day, entry_t: v.entry_t || 0, time: v.entry, side: v.side, r: v.R, pnl: v.usd, qty: v.qty, half: v.mult > 0 && v.mult < 1, trigger: v.trigger, exit: v.exit, grade: v.grade, taken: v.taken,
  risk_pts: v.risk_pts ?? null, risk_usd: null, entry: v.entry_px ?? null, stop: v.stop_px ?? null, target: v.target_px ?? null, exit_price: v.exit_px ?? null, exit_t: v.exit_ts || null });
// today's paper trade (Day plan, Levels): the newest ledger row of the trading day
function todayTradeCard(day) {
  const v = (LV().ledger || []).find(x => x.day === day && x.entry_t);
  const t = v && paperTrade(v);
  return t && tcLive(t) ? { t, html: `<div class="card"><div class="card-h"><h3>Today’s trade · ${esc(t.side)} ${t.entry_t ? et(t.entry_t).hm + ' ET' : ''}</h3><span class="meta">${t.exit ? esc(t.exit) + ' · ' + susd(t.pnl) : 'open · paper'}</span></div><div id="tdTC"></div></div>` } : null;
}
// the chart on its own, in a wide sheet (the Chart button on a trade row)
function openChart(t) {
  const w = sheet(`<span class="side-i ${t.side === 'LONG' ? 'L' : 'S'}">${icon(t.side === 'LONG' ? 'long' : 'short')}</span>
      <div><div class="eyebrow">${esc(t.day)} · ${t.entry_t ? et(t.entry_t).hm + ' ET' : esc(t.time || '')} · trade chart</div><h3>${esc(t.side)} · ${esc(t.trigger || '')} · ${esc(t.exit || '')}</h3></div>
      <div class="sh-res"><b class="${cls(t.r)}">${fR(t.r)}</b><span class="${cls(t.pnl)}">${susd(t.pnl)}</span></div>`,
    `<div class="tcbox" id="shTC"></div>`, t.report ? `<button class="btn primary" type="button" id="shFull">${icon('doc')}Full report</button>` : '', 'Trade chart');
  w.querySelector('.sheet')?.classList.add('tc-wide');
  tcMount(w.querySelector('#shTC'), t);
  w.querySelector('#shFull')?.addEventListener('click', () => openSheet(t));
}
const lkWait = () => `<div class="card">${skLines(6)}</div>`;
const LK_PAGES = ['today', 'day', 'levels', 'cockpit', 'eval'];
// the LIT panels say "next in 43m": redraw them softly every minute while one is on screen (3D views are kept)
setInterval(() => { if (D && LK && !document.hidden && LK_PAGES.includes(PAGE) && !$('.sheet-wrap') && !openDD) render(true); }, 60000);
function lkPick(row) {
  if (!row) return;
  if (row.title && row.t) { if (NEWS()?.events?.some(e => e.t === row.t) && row.date) openEvent(row); else toast(`${row.title} · ${et(row.t).hm || ''} ET`); return; }
  if (row.label && row.a != null) { toast(`${row.label}${ok(row.hi) ? ` · high ${num(row.hi)}${row.hiTaken ? ' (taken)' : ''} · low ${num(row.lo)}${row.loTaken ? ' (taken)' : ''}` : ''}`); return; }
  if (row.expires_t) { toast(`Zlarior ${row.dir === 1 ? 'LONG' : 'SHORT'} limit armed · ${row.label || ''}`); return; }
  if (row.t) toast(`${row.dir === 1 ? 'LONG' : 'SHORT'} ${row.open ? 'open' : susd(row.pnl)}`);
}
// iOS only grants motion sensors from a tap: re-arm on the first tap after a reload
function armGyro() { const f = () => { FX?.enableGyro(true); removeEventListener('pointerdown', f, true); }; addEventListener('pointerdown', f, true); }
function moodNow() {
  const lv = LV(), s = sessionNow(), ef = lv.equity_filter || {};
  const pnl = (lv.ledger || []).filter(v => v.day === lv.today).reduce((a, v) => a + (v.usd || 0), 0);
  const age = lv.last_run ? Date.now() / 1000 - lv.last_run : 1e9;
  const mp = window.MissionSync?.pnl?.();       // today's real P&L of every account (mission.js) tints the aurora when known
  return { killzone: !!s.inkz, live: s.open && age < 2400, cold: isLIT() ? (litWeek()?.mult ?? 1) < 1 : ef.on === false, pnl: typeof mp === 'number' ? mp : pnl, inTrade: !!lv.position, side: lv.position?.dir || 0 };
}
// mount a 3D view into el (or leave the 2D fallback that is already there)
function fx3d(key, el, kind, data, opts) {
  if (!el) return null;
  if (!fxOn()) { el.classList.remove('fx-live'); return null; }
  const v = FX.mount(key, el, kind, data, opts);
  el.classList.toggle('fx-live', !!v);
  return v;
}
// a 3D panel: its 2D fallback is drawn first and stays when 3D is off, the owner picked 2D, or this 3D view does not exist yet
const fx2d = (key) => store.get('fx2d.' + key, false);
const fxBox = (key, kind, extra = '', cap = '') => `<div class="fx3d ${kind} ${extra}" id="fx_${key}"><div class="fx-fb"></div>${cap ? `<span class="fx-cap">${cap}</span>` : ''}</div>`;
const fxSeg = (key) => fxOn() ? `<div class="seg sm" data-fxt="${key}"><button type="button" data-v="3d" class="${fx2d(key) ? '' : 'on'}">3D</button><button type="button" data-v="2d" class="${fx2d(key) ? 'on' : ''}">2D</button></div>` : '';
function fxFill(key, kind, data, opts, fallback) {
  const el = $('#fx_' + key); if (!el) return null;
  try { fallback(el.querySelector('.fx-fb'), el); } catch (e) { console.error('2D fallback', key, e); }
  const v = fx2d(key) ? null : fx3d(key, el, kind, data, opts);
  if (!v && !fx2d(key)) $$(`[data-fxt="${key}"]`).forEach(s => s.remove());      // no 3D view of this kind (yet): no toggle
  return v;
}
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-fxt] button[data-v]'); if (!b) return;
  store.set('fx2d.' + b.parentElement.dataset.fxt, b.dataset.v === '2d'); render(true);
});

// ===================================================================== 2D fallbacks of the new 3D panels (drawn first, inside the panel)
// MFFU eval reactor: the balance on an arc from the max-loss floor (left) to the target (right)
// the real 50K the PC reports (live.js puts it in live.eval with real: true), with its age in words: null while only the cloud's paper twin is known
function realEvalNow() {
  const ev = LV().eval;
  if (!ev || !ev.real) return null;
  const a = (D?.accounts || []).find(x => x && x.live && x.source === 'pc' && x.id !== 'atlas' && x.eval && ok(x.eval.balance) && (x.id === 'mffu50k_eval' || +x.eval.start_balance === 50000));
  const t = +(window.LIVE?.raw?.reporter?.t || ev.t) || null;
  return { ev, a, ageTxt: t ? ago(t) : '' };
}
function reactorData() {
  const lv = LV(), ev = lv.eval || {}, start = 50000, target = 53000, R = realEvalNow();
  const dayPnl = R ? (+(R.a?.pnl?.today ?? R.a?.eval?.today) || 0) : (lv.ledger || []).filter(v => v.day === lv.today).reduce((a, v) => a + (v.usd || 0), 0);
  const balance = ev.balance ?? start, floor = ev.trailing_mll ?? start - 2000, locked = floor >= 50100 - 0.01;
  const status = balance >= target ? 'passed' : balance <= floor ? 'failed' : dayPnl <= -1000 ? 'stopped' : 'active';
  return { balance, start, target, floor, locked, dayPnl, dayLimit: 1000, status };
}
function reactorFb(el, d) {
  const W = Math.max(240, el.clientWidth || 360), H = Math.max(170, el.clientHeight || 340), mini = H < 260, id = uid('r');
  const lo = Math.min(d.floor, d.balance), hi = Math.max(d.target, d.balance), k = (v) => Math.max(0, Math.min(1, (v - lo) / (hi - lo || 1)));
  const r = Math.min(W * .4, H * (mini ? .66 : .48)), cx = W / 2, cy = mini ? H * .86 : H * .62, sw = mini ? 12 : 18;
  const pt = (t, rr = r) => { const a = Math.PI * (1 - t); return [cx + rr * Math.cos(a), cy - rr * Math.sin(a)]; };
  const arc = (t0, t1) => { const [x0, y0] = pt(t0), [x1, y1] = pt(t1); return `M${x0.toFixed(1)} ${y0.toFixed(1)}A${r} ${r} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`; };
  const tb = k(d.balance), [bx, by] = pt(tb), col = d.status === 'failed' ? '#e0795a' : d.status === 'passed' ? '#a3ae6b' : tb < .3 ? '#e0795a' : tb > .75 ? '#a3ae6b' : '#c8a24a';
  const tick = (v, label, below) => { const t = k(v), [x0, y0] = pt(t, r - sw * .9), [x1, y1] = pt(t, r + sw * .9), [lx, ly] = pt(t, r + sw * (below ? -2.3 : 2.1));
    return `<line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}" stroke="rgba(255,255,255,.55)" stroke-width="1.5"/>${mini ? '' : `<text x="${lx}" y="${ly}" text-anchor="middle" class="ax" fill="var(--ink-2)">${label}</text>`}`; };
  const st = { passed: ['PASSED', 'up'], failed: ['FAILED', 'dn'], stopped: ['DAY STOPPED', 'wn'], active: ['IN PROGRESS', ''] }[d.status] || ['', ''];
  const dayW = Math.min(1, Math.abs(Math.min(0, d.dayPnl)) / d.dayLimit);
  el.innerHTML = `<div class="fbx" style="padding:0"><svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" aria-hidden="true">
    <defs><linearGradient id="${id}" x1="${cx - r}" x2="${cx + r}" y1="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#e0795a"/><stop offset=".5" stop-color="#c8a24a"/><stop offset="1" stop-color="#a3ae6b"/></linearGradient>
      <filter id="${id}b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="${mini ? 5 : 8}"/></filter></defs>
    <path d="${arc(0, 1)}" fill="none" stroke="rgba(238,241,248,.08)" stroke-width="${sw}" stroke-linecap="round"/>
    <path d="${arc(0, Math.max(.002, tb))}" fill="none" stroke="url(#${id})" stroke-width="${sw}" stroke-linecap="round" opacity=".95"/>
    <path d="${arc(0, Math.max(.002, tb))}" fill="none" stroke="url(#${id})" stroke-width="${sw}" stroke-linecap="round" filter="url(#${id}b)" opacity=".55"/>
    ${tick(d.start, '$50,000 start', true)}${d.locked ? '' : tick(50100, '', true)}
    <circle cx="${bx}" cy="${by}" r="${mini ? 11 : 15}" fill="${col}" filter="url(#${id}b)" opacity=".9"/><circle cx="${bx}" cy="${by}" r="${mini ? 6 : 8}" fill="#fff"/>
    ${mini ? '' : `<text x="${Math.max(8, cx - r - sw / 2)}" y="${cy + 28}" text-anchor="start" class="ax" fill="var(--bad)">floor ${usd(d.floor)}</text><text x="${Math.min(W - 8, cx + r + sw / 2)}" y="${cy + 28}" text-anchor="end" class="ax" fill="var(--good-ink)">target ${usd(d.target)}</text>`}
  </svg>
  <div style="position:absolute;left:0;right:0;top:${mini ? Math.max(8, cy - r * .62) : cy - r * .52}px;text-align:center;pointer-events:none">
    <div class="eyebrow ${st[1]}" style="color:${st[1] ? '' : 'var(--accent-2)'}">${st[0]}${d.locked ? ' · floor locked' : ''}</div>
    <div class="gauge-n" style="${mini ? 'font-size:26px' : ''}">${usd(d.balance)}</div>
    <div class="gauge-s"><b class="${cls(d.balance - d.start)}">${susd(d.balance - d.start)}</b> · ${usd(Math.max(0, d.target - d.balance))} to go</div></div>
  ${mini ? '' : `<div style="position:absolute;left:18px;right:18px;bottom:16px"><div class="small mut" style="display:flex;justify-content:space-between;margin-bottom:6px"><span>Today ${susd(d.dayPnl)}</span><span>daily limit −${usd(d.dayLimit)}</span></div>
    <div class="meter ${dayW > .5 ? 'bad' : ''}"><i style="width:${(dayW * 100).toFixed(1)}%"></i></div></div>`}</div>`;
}
// the pipeline: the five steps of a setup, the live one lit (LIT: sweep, 5m CISD, limit at the CISD level, trade, done)
function pipeFb(el, d) {
  const desc = isLIT() ? ['A LIT level is swept, inducement taken', '5m displacement + CISD close', 'Limit at the CISD level, then the 1m CISD', 'Managing the trade', 'One trade a day']
    : ['A liquidity pool is run', 'IFVG / CISD in a killzone', 'Limit order working', 'Managing the trade', 'One trade a day'];
  el.innerHTML = `<div class="fbx"><div class="pipe">${d.steps.map((s, i) => `<div class="pn ${i < d.idx ? 'done' : i === d.idx ? 'on' : ''}"><i>${i < d.idx ? icon('check') : i + 1}</i><b>${esc(s)}</b><span>${desc[i] || ''}</span></div>`).join('')}</div>
    <div class="pipe-s">${d.idx < 0 ? `Now: <b>${esc(LV().model_state || 'no state yet')}</b>. ${d.killzone ? '' : isLIT() ? 'LIT enters only 02:00–15:30 ET.' : 'Setups only trigger inside the killzones.'}` : `Now at step ${d.idx + 1}: <b>${esc(d.steps[d.idx])}</b>.`} ${d.live ? '<span class="up">Cloud monitor live.</span>' : '<span class="mut">Cloud monitor idle.</span>'}</div></div>`;
}
// a wide stop: 45+ points for the old engine (stops 10-60), 65+ for LIT (stops 8-80, median ~46)
const wideAt = () => isLIT() && !archived() ? 65 : 45;
const LOSS_K = {
  'never worked': ['#ff5a7a', 'Went against the entry almost at once: its best point was under +0.3R.'],
  'gave back': ['#f2c35b', 'Was +1R or better at some point, then ended below zero (mostly breakeven exits that only paid costs).'],
  'wide stop': ['#c9a06a', 'A very wide stop: small size, but price needed a long way to go.'],
  normal: ['#7fa6bd', 'Made some progress (0.3 to 1R), then hit the stop or the end-of-day exit.'] };
const lossKind = (t) => (t.mfe ?? 0) < 0.3 ? 'never worked' : (t.mfe ?? 0) >= 1 ? 'gave back' : (t.risk_pts ?? 0) >= wideAt() ? 'wide stop' : 'normal';

// ===================================================================== TODAY
// the always-on PC bot's heartbeat (state.json `pc`, engine/heartbeat.py), next to the cloud paper bot
function pcLine() {
  const pc = LV().pc;
  if (!pc || !pc.present) return `<div class="pcline"><span class="dot off"></span><span>PC bot: not reporting (cloud paper bot only)</span></div>`;
  const mins = ok(pc.t) && pc.t > 0 ? Math.max(0, Math.round((Date.now() / 1000 - pc.t) / 60)) : ok(pc.age_s) ? Math.round(pc.age_s / 60) : null;
  const seen = mins == null ? 'last seen —' : mins < 90 ? `last seen ${mins} min ago` : mins < 2880 ? `last seen ${Math.round(mins / 60)} h ago` : `last seen ${Math.round(mins / 1440)} days ago`;
  const tip = [pc.model_state && 'state: ' + pc.model_state, pc.reason].filter(Boolean).join(' · ');
  return `<div class="pcline"${tip ? ` title="${esc(tip)}"` : ''}><span class="dot ${pc.silent ? 'bad' : pc.running === false ? 'off' : ''}"></span><span>PC bot · ${esc(pc.host || 'PC')} · ${esc(pc.adapter || '—')} · ${seen}</span>
    ${pc.silent ? '<span class="badge bad">SILENT</span>' : ''}${pc.running === false ? '<span class="badge warn">stopped</span>' : ''}</div>`;
}
// the armed / forming LIT setup (live.armed, engine/lit_watch.py armed_line) and the fast watcher's Yahoo lag (live.watch); '' when none or past its time
const ARM_KIND = { armed: ['ARMED', 'acc'], tapped: ['TAPPED', 'warn'], entering: ['ENTERING', 'good'], forming: ['FORMING', ''] };
function armedLine() {
  const lv = LV(), a = lv.armed;
  if (!a || !a.text || lv.position) return '';
  if (ok(a.until_t) && a.until_t > 0 && Date.now() / 1000 > a.until_t) return '';
  const k = ARM_KIND[a.kind] || [String(a.kind || 'setup').toUpperCase(), ''], lag = lv.watch?.yahoo_lag_1m_s;
  const sub = [lag && ok(lag.median) ? `feed 1m lag ~${Math.round(lag.median)} s (median of ${lag.n})` : '', 'paper only'].filter(Boolean).join(' · ');
  return `<div class="armline ${a.side === 'LONG' ? 'L' : a.side === 'SHORT' ? 'S' : ''}"><span class="badge ${k[1]}">${esc(k[0])}</span><span class="al-m">${esc(a.text)}<span class="al-s">${esc(sub)}</span></span></div>`;
}
function evalMini(ev) {
  if (!ev) return emptyBox('No eval data yet.', 'The cloud monitor starts the tracker with its first run.');
  const lock = (ev.trailing_mll ?? 0) >= 50100 - 0.01;
  return `<div class="kv" style="margin-top:14px"><div><span>To the target</span><b>${usd(Math.max(0, ev.to_target))}</b></div><div><span>Cushion</span><b class="${ev.cushion < 700 ? 'dn' : ''}">${usd(ev.cushion)}</b></div>
    <div><span>Max-loss floor</span><b>${usd(ev.trailing_mll)}</b></div><div><span>Floor locked</span><b>${lock ? '<span class="up">yes</span>' : 'not yet'}</b></div></div>`;
}
function feedHTML(evts) {
  if (!evts?.length) return emptyBox('Quiet so far today.', 'Sweeps, signals, entries and exits show up here as the cloud monitor sees them.');
  return `<div class="feed">${[...evts].reverse().map(e => `<div class="evt"><div class="t">${et(e.t).hm}</div><div><span class="tag ${esc(e.type)}">${esc(String(e.type).toUpperCase())}</span>${esc(e.text)}</div></div>`).join('')}</div>`;
}
function sigList(rows) {
  if (!rows?.length) return emptyBox('No signals in the window.', '');
  return `<div class="slist">${[...rows].reverse().map(t => `<div><span class="side-i ${t.dir === 1 ? 'L' : 'S'}" style="width:30px;height:30px;border-radius:9px">${icon(t.dir === 1 ? 'long' : 'short')}</span>
    <span class="sl-m"><span class="sl-t"><b class="mono">${esc(t.day)}</b><b class="${t.dir === 1 ? 'up' : 'dn'}" style="font-size:11px;letter-spacing: .05em">${t.dir === 1 ? 'LONG' : 'SHORT'}</b><span class="mut">${esc(t.trigger || '')}</span></span>
      <span class="sl-s">${num(t.risk_pts, 1)} pt stop · ${t.qty ?? '—'} micros · ${esc(t.exit || '')}${t.target_label ? ' · ' + esc(t.target_label) : ''}</span></span>
    <span class="sl-r ${cls(t.R)}">${fR(t.R)}</span></div>`).join('')}</div>`;
}
function labTeaser() {
  const runs = RUNS_(), W = D.docs?.writeups || [], w = W[0], best = runs.filter(r => r.status === 'adopt-candidate')[0] || runs.filter(r => r.status === 'promising')[0];
  const n = (s) => runs.filter(r => r.status === s).length;
  return `<div class="card"><div class="card-h"><h3>From the Lab</h3><button class="chipbtn" type="button" data-go="lab"><span>Open Lab</span>${icon('right')}</button></div>
    <div class="kv"><div><span>Backtests stored</span><b>${runs.length}</b></div><div><span>Adopt candidates</span><b class="${n('adopt-candidate') ? 'up' : ''}">${n('adopt-candidate')}</b></div>
      <div><span>Promising</span><b>${n('promising')}</b></div><div><span>Write-ups</span><b>${W.length}</b></div></div>
    ${best ? `<a class="rec" href="${runLink(best.id)}" style="margin-top:12px;border-top:1px solid var(--line);padding-top:12px"><span class="doc-meta">${stChip(best.status)}${famChip(best.family)}</span><b>${esc(best.title)}</b>${best.verdict ? `<p>${esc(best.verdict)}</p>` : ''}</a>` : ''}
    ${w ? `<a class="rec" href="${docLink(w.slug)}" style="${best ? '' : 'margin-top:12px;border-top:1px solid var(--line);padding-top:12px'}"><span class="doc-meta">${icon('doc')}<span>Latest write-up · ${esc(fDate(w.date))}</span></span><b>${esc(w.title)}</b>${w.summary ? `<p>${esc(w.summary)}</p>` : ''}</a>`
      : `<div class="note">Research write-ups appear here as the lab finishes them. Nothing beats the live strategy in both periods yet unless a card above says so.</div>`}</div>`;
}
VIEWS.today = (el) => {
  const lv = LV(), s = sessionNow(), ef = lv.equity_filter || {}, ev = lv.eval;
  const idx = stepIdx(lv), pos = lv.position, lit = isLIT(), wk = litWeek(), mon = litMonday();
  const todays = (lv.ledger || []).filter(v => v.day === lv.today), dayPnl = todays.reduce((a, v) => a + (v.usd || 0), 0);
  const y = D.results?.periods?.['2026 YTD'], RD = reactorData(), WK = weekData(), LQ = liqData();
  el.innerHTML = `<div id="lpToday" class="lp-slot"></div>
    <div class="card hero-card"><div class="hero3d" id="tdOrb"><img class="hero-fallback" src="zenith-icon.webp?v=1" alt="" decoding="async">
        <span class="hero-tag">${icon('engine')}LIVE ORACLE · last ${Math.min(12, (lv.bars || []).length)} bars</span></div>
      <div class="state">
        <div><div class="eyebrow">Cloud paper bot · ${esc(stratName())} · ${s.inkz ? esc(s.inkz[2]) + ' live' : s.next ? `${esc(s.next[0])} in ${Math.floor(s.next[1] / 60)}h ${String(s.next[1] % 60).padStart(2, '0')}m` : s.wk ? 'session over' : 'weekend'}</div>
          <h2>${esc(lv.model_state || '—')}</h2><p>${pos ? `In ${pos.dir === 1 ? 'LONG' : 'SHORT'} ${esc(pos.qty_label || '')} @ ${num(pos.entry)} → TP ${num(pos.target)} / SL ${num(pos.stop)}` : 'Flat. Paper only: it never places real orders.'}</p></div>
        <div class="px"><span class="small mut">NQ futures (Yahoo NQ=F)</span><b>${num(lv.price)}</b><span class="small mut">${esc(lv.health?.last_bar || '')}</span></div></div>
      ${armedLine()}<div class="steps">${stepLabels().map((t, i) => `<span class="${i === idx ? 'on' : i < idx ? 'done' : ''}">${t}</span>`).join('')}</div>${pcLine()}
      <div class="hero-links"><button class="chipbtn" type="button" data-go="strategy">${icon('rules')}<span>The strategy · ${esc(stratName())}</span></button><button class="chipbtn" type="button" data-go="engine">${icon('engine')}<span>Bot details</span></button><button class="chipbtn" type="button" data-go="results">${icon('results')}<span>${lit ? 'Results' : '5-year results'}</span></button>${newsChip()}</div></div>
    ${howto('today', `<p>The top card is the cloud paper bot right now: its state, the NQ price and the five steps of a setup (the lit step is where it is). The <b>News</b> chip is the next USD event and how long until it; tap it for the blackouts.</p>
      <ul><li><b>Today · paper</b>: profit or loss of today’s paper trades.</li>${lit ? `<li><b>Size now</b>: LIT’s weekly stop. After 2 stop-outs in a calendar week the rest of that week trades at half size; Monday starts at full size again.</li>` : `<li><b>Size now</b>: the cold-streak size. When the last 15 finished signals add up to 0R or less, the bot trades at ${esc(sizeWord(sizeRules().cold))} size.</li>`}
      <li><b>Eval · paper</b>: the cloud bot’s MFFU eval, scored with the real rules.</li><li><b>2026 backtest</b>: how the same settings did this year in the replay. PF (profit factor) = money won ÷ money lost.</li>
      <li><b>This week</b>: the paper trades of the current week, Monday to Friday (the owner wants 2 to 4 setups a week).</li><li><b>Liquidity map</b>: the untaken pools around the price: buy-side (orange) above, sell-side (blue) below, with the distance in points. The bot waits for one of them to be swept.</li></ul>
      <p>Everything here is paper. The bot never places real orders.</p>`)}
    <div class="stats">
      ${statBox('Today · paper', susd(dayPnl), `${plural(todays.length, 'trade')} · ${esc(lv.today || '')}`, cls(dayPnl))}
      ${lit ? statBox('Size now', wk ? (wk.mult < 1 ? sizeWord(wk.mult).replace(/^\w/, c => c.toUpperCase()) : 'Full') : 'Full',
        wk ? `weekly stop · ${wk.stops} of ${wk.after} stop-outs this week${mon && mon.today && mon.today !== 'none' ? ' · ' + (mon.today === 'high' ? 'Monday: shorts only' : mon.today === 'low' ? 'Monday: longs only' : 'Monday: both sides') : ''}` : 'weekly stop · no data yet', wk && wk.mult < 1 ? 'wn' : 'up') :
      statBox('Size now', ef.enabled === false ? 'Full' : ef.on === false ? sizeWord(ef.mult ?? sizeRules().cold).replace(/^\w/, c => c.toUpperCase()) : 'Full', `last 15 signals ${fR(ef.sum_r)}`, ef.on === false && ef.enabled !== false ? 'wn' : 'up')}
      ${statBox('Eval · paper', ev ? susd(ev.profit) : '—', ev ? 'of the $3,000 target' : 'no eval data yet', ev ? cls(ev.profit) : '')}
      ${statBox('2026 backtest', y ? 'PF ' + fPF(y.pf) : '—', y ? `${kusd(y.net)} · ${kusd(perMonth(y.net, y.from, y.to))} a month · ${num(y.per_week, 1)}/wk` : 'no backtest in this build')}
    </div>
    ${accountsCard()}
    ${window.LEX ? LEX.todayCard() : ''}
    ${timingCard(lv.eval_timing)}
    ${activityCard()}
    ${lit ? briefCard() : ''}
    ${lit ? todayLit() : ''}
    <div class="grid g2">
      <div class="card fx-card"><div class="card-h"><h3>This week · ${esc(WK.week)}</h3><div>${fxSeg('today-week')}</div></div>${fxBox('today-week', 'weekring')}</div>
      <div class="card fx-card"><div class="card-h"><h3>Liquidity map</h3><div><span class="meta">pools around the price</span>${fxSeg('today-liqmap')}</div></div>${fxBox('today-liqmap', 'liqmap')}</div>
    </div>
    <div class="grid g2">
      <div class="card"><div class="card-h"><h3>MFFU eval · cloud paper</h3><button class="chipbtn" type="button" data-go="eval"><span>Details</span>${icon('right')}</button></div>
        ${fxBox('today-reactor', 'reactor', 'mini')}${evalMini(ev)}</div>
      <div class="card"><div class="card-h"><h3>Today’s events</h3><span class="meta">${esc(lv.today || '')}</span></div>${feedHTML(lv.events)}</div>
    </div>
    <div class="card"><div class="card-h"><h3>Price now · last sessions</h3><button class="chipbtn" type="button" data-go="chart"><span>Open chart</span>${icon('right')}</button></div><div id="tdChart"></div></div>
    <div class="grid g2">
      <div class="card"><div class="card-h"><h3>Latest ${lit ? 'Zlarior' : 'engine'} signals</h3><span class="meta">${lit ? 'the cloud bot’s recent window' : 'the cloud engine’s 20-day window'}</span></div>${sigList(lv.engine_trades)}</div>
      ${labTeaser()}
    </div>
    ${lit ? shadowCard() : ''}`;
  lpMount($('#lpToday'), 'today');
  liveChart($('#tdChart'), 220, 120);
  fx3d('today-orb', $('#tdOrb'), 'orb', { bars: (lv.bars || []).slice(-12), pools: lv.pools || [], price: lv.price, mood: moodNow() });
  fxFill('today-reactor', 'reactor', RD, {}, (fb) => reactorFb(fb, RD));
  fxFill('today-week', 'weekring', WK, {}, (fb) => weekFb(fb, WK));
  fxFill('today-liqmap', 'liqmap', LQ, {}, (fb) => liqFb(fb, LQ));
  if (lit) todayLitFill();
  pushPromptFill();
};
// the paper trades of the current ET week, Monday to Friday (cloud ledger: day, side, R, usd, entry, qty, mult, taken)
function weekData() {
  const lv = LV(), now = Date.now() / 1000, e = et(now), dow = (new Date(Date.UTC(e.y, e.mo - 1, e.d)).getUTCDay() + 6) % 7, mon = Date.UTC(e.y, e.mo - 1, e.d) - dow * 864e5;
  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'].map((wd, i) => { const day = new Date(mon + i * 864e5).toISOString().slice(0, 10); return { day, wd, is_today: day === e.date, future: day > e.date, usd: 0, n: 0, trades: [] }; });
  for (const v of lv.ledger || []) { const d = days.find(x => x.day === v.day); if (!d) continue; d.n++; d.usd += v.usd || 0; d.trades.push({ side: v.side, R: v.R, usd: v.usd, entry: v.entry, qty: v.qty, mult: v.mult, taken: v.taken }); }
  return { days, now, target_week_trades: [2, 4], week: `${fDate(days[0].day).replace(/ \d{4}$/, '')} – ${fDate(days[4].day)}`, today: e.date };
}
function weekFb(el, W) {
  const n = W.days.reduce((a, d) => a + d.n, 0), usd = W.days.reduce((a, d) => a + d.usd, 0), [lo, hi] = W.target_week_trades;
  el.innerHTML = `<div class="fbx" style="padding:14px 0 0"><div class="wk">${W.days.map(d => `<div class="${d.is_today ? 'today' : d.future ? 'future' : ''}"><span>${d.wd}</span><b class="${cls(d.usd)}">${d.n ? susd(d.usd) : d.future ? '' : '—'}</b>
      <span class="dots">${d.trades.map(t => `<i class="${t.usd > 0 ? 'w' : t.usd < 0 ? 'l' : ''}" title="${esc(t.side)} ${fR(t.R)}"></i>`).join('')}</span></div>`).join('')}</div>
    <div class="wk-foot"><span>${plural(n, 'trade')} this week · <b class="${n >= lo ? 'up' : ''}">${n >= lo && n <= hi ? 'on target' : n > hi ? 'above the usual' : `${lo - n} more for the ${lo}-a-week target`}</b></span><b class="${cls(usd)}">${susd(usd)}</b></div></div>`;
}
// the liquidity pools around the price for the Today map (plus the open paper position's stop and target)
function liqData() { const lv = LV(); return { price: lv.price, pools: lv.pools || [], bars: (lv.bars || []).slice(-40), position: lv.position || null }; }
function liqFb(el, L) {
  const px = L.price; if (!ok(px)) { el.innerHTML = fbWait('No live price yet.'); return; }
  const lv = [...L.pools.map(p => ({ price: p.price, c: p.side === 'H' ? 'var(--bsl)' : 'var(--ssl)', label: `${p.side === 'H' ? 'BSL' : 'SSL'} ${p.label || ''}${p.strength < 2 ? ' · weak' : ''}` }))];
  const pos = L.position;
  if (pos && ok(pos.target)) lv.push({ price: pos.target, c: 'var(--good)', label: 'target' }); if (pos && ok(pos.stop)) lv.push({ price: pos.stop, c: 'var(--bad)', label: 'stop' });
  if (pos && ok(pos.entry)) lv.push({ price: pos.entry, c: 'var(--accent-2)', label: `entry ${pos.dir === 1 ? 'LONG' : 'SHORT'}` });
  lv.sort((a, b) => b.price - a.price);
  const k = (el.clientHeight || 300) < 320 ? 3 : 4, above = lv.filter(x => x.price > px).slice(-k), below = lv.filter(x => x.price <= px).slice(0, k);
  const span = Math.max(1, ...[...above, ...below].map(x => Math.abs(x.price - px)));
  const row = (x) => `<div style="--c:${x.c};--w:${(8 + 26 * (1 - Math.abs(x.price - px) / span)).toFixed(0)}%"><span>${esc(x.label)}</span><b>${num(x.price)} <small>${(x.price > px ? '+' : '') + num(x.price - px, 1)}</small></b></div>`;
  el.innerHTML = `<div class="liq">${above.map(row).join('') || '<div class="small mut" style="text-align:center">no untaken pool above</div>'}
    <div class="pxr"><span>NQ now${pos ? ` · in ${pos.dir === 1 ? 'LONG' : 'SHORT'}` : ' · flat'}</span><b>${num(px)}</b></div>
    ${below.map(row).join('') || '<div class="small mut" style="text-align:center">no untaken pool below</div>'}</div>`;
}
// eval timing (live.eval_timing, written by the cloud monitor): GO while the cold-streak filter shows full size, WAIT in a cold streak
const pf1 = (v) => !ok(v) ? '—' : pct(v <= 1 ? v * 100 : v);
function timingCard(T, compact = false) {
  if (!T || !T.verdict) return '';
  const go = String(T.verdict).toLowerCase() === 'go', k = go ? 'go' : 'wait';
  const litT = T.model === 'lit' || T.state === 'lit';
  const badge = !go ? 'WAIT' : T.state === 'warmed' ? 'GO · BEST' : T.state === 'stale' ? 'GO · LATE' : 'GO';
  const head = litT ? 'Any session is a fine start for the MFFU eval' : !go ? 'Wait for the cold streak to end' : T.state === 'warmed' ? 'The best moment to buy or reset the MFFU eval' : T.state === 'stale' ? 'OK to buy or reset the eval, but the odds are lower this far into a full-size run' : 'A good time to buy or reset the MFFU eval';
  const nums = `<div class="kv tn"><div><span>Pass in 1 month</span><b class="up">${pf1(T.pass_1m)}</b></div><div><span>Fail in 1 month</span><b class="dn">${pf1(T.fail_1m)}</b></div><div><span>Median to pass</span><b>${ok(T.median_pass) ? Math.round(T.median_pass) + ' sessions' : '—'}</b></div></div>`;
  if (compact) return `<div class="ownr ${k}" style="border-color:color-mix(in srgb, var(--${go ? 'good' : 'warn'}) 35%, transparent)"><span class="vb ${k}" style="height:34px;min-width:0;font-size:13px;padding:0 10px;border-radius:10px">${badge}</span><span><b>Eval timing now:</b> ${esc(T.reason || '')} Pass within 1 month ${pf1(T.pass_1m)}, fail ${pf1(T.fail_1m)}, median ${ok(T.median_pass) ? Math.round(T.median_pass) : '—'} sessions${ok(T.pass_2w) ? ` · within 2 weeks ${pf1(T.pass_2w)} / ${pf1(T.fail_2w)}` : ''}.</span></div>`;
  return `<div class="card ${k}"><div class="tl"><span class="vb ${k}">${badge}</span>
    <div class="tl-main"><div class="eyebrow">${litT ? `Eval odds · LIT 2026 backtest${T.run ? ' (run ' + esc(T.run) + ')' : ''} · no cold-streak filter` : `Eval timing · cold-streak filter shows ${T.state === 'cold' ? 'reduced size (cold streak)' : 'full size'}${ok(T.since_flip) ? ` · ${T.since_flip} sessions since it switched back` : ''}`}</div><h3>${head}</h3><p>${esc(T.reason || '')}${ok(T.funded_wk) ? ` Funded in about ${num(T.funded_wk, 0)} weeks (median) when it passes.` : ''}</p></div>${nums}</div></div>`;
}
// the next USD event as a Today chip (tap: the News page)
function newsChip() {
  const N = NEWS(); if (!N) return '';
  const now = Date.now() / 1000, next = (N.events || []).filter(e => e.t > now).sort((a, b) => a.t - b.t)[0] || (N.next && N.next.t > now ? N.next : null);
  if (!next) return `<button class="chipbtn" type="button" data-go="news">${icon('news')}<span>News · no USD events ahead</span></button>`;
  return `<button class="chipbtn ${next.impact === 'high' ? 'warn' : ''}" type="button" data-go="news">${icon('news')}<span>News · next: ${esc(next.title)} in <b data-cd="${next.t}">${cdFmt(next.t - now)}</b></span></button>`;
}

// ===================================================================== LIT PANELS (litkit.js): Day plan · Levels · Eval cockpit
const lkPhase = (C) => { if (C.closed) return 'Market closed'; const m = et(C.now).h * 60 + et(C.now).mi; return m >= 1080 || m < 120 ? 'Asia session' : m < 300 ? 'London session' : m < 570 ? 'Pre-market' : m < 690 ? 'New York AM' : m < 810 ? 'New York lunch' : m < 960 ? 'New York PM' : m < 1020 ? 'After hours' : 'Daily halt'; };
VIEWS.day = (el) => {
  const C = lkCtx();
  if (!C) { el.innerHTML = head('Today · LIT day', 'Day plan', '') + lkWait(); loadLK(); return; }
  const CK = LK.clockData(C), TT = todayTradeCard(C.day);
  el.innerHTML = head(`Today · LIT day · ${esc(fDate(C.day))}`, lkPhase(C), 'The LIT trading day from the 18:00 open to the 17:00 close: the session boxes LIT takes its levels from, the 02:00–15:30 entry window, USD news and the bot’s trade.')
    + howto('day', `<p>The <b>day clock</b> runs from 18:00 ET (top) clockwise to the 17:00 close; the dark wedge before the top is the daily halt.</p>
      <ul><li><b>Outer ring</b>: the session boxes (Asia violet, Frankfurt / London cyan, NY amber; the premarket and cash session are thin bands). Their highs and lows become LIT levels; a dim box had both sides taken.</li>
      <li><b>Green ring</b>: the entry window (02:00–15:30 ET); the red tick is the 15:55 flat. Dots on it are USD events (red high, amber medium); the pink bars are the ±15/30 min around a high-impact release. LIT does not pause for news.</li>
      <li><b>Inner track</b>: today’s trade from entry to exit, or an armed limit order (amber).</li><li>The white hand is now; the middle says the phase and counts down to what comes next.</li></ul>
      <p><b>Before the session</b> checks what the bot needs: 95 of 120 LIT trades in 2026 entered 02:00–08:00 ET, so the PC and NinjaTrader must be up from about 01:55 ET for the real route. Paper only.</p>`)
    + `<div class="card fx-card"><div class="card-h"><h3>Day clock</h3><div><span class="meta">ET · 18:00 → 17:00</span>${fxSeg('day-clock')}</div></div>${fxBox('day-clock', 'dayclock')}</div>
    <div class="grid g2"><div class="card"><div class="card-h"><h3>What happens next</h3><span class="meta">${esc(C.day)}</span></div>${LK.planHTML(C)}</div>
      <div class="card"><div class="card-h"><h3>Before the session</h3><span class="meta">checklist</span></div>${LK.readyHTML(C)}</div></div>
    <div class="card"><div class="card-h"><h3>This week</h3><button class="chipbtn" type="button" data-go="news">${icon('news')}<span>News</span></button></div>${LK.weekHTML(C)}</div>`
    + (TT ? TT.html : '');
  if (TT) tcMount($('#tdTC'), TT.t);
  fxFill('day-clock', 'dayclock', CK, { onPick: lkPick }, (fb) => { fb.innerHTML = LK.clockSVG(C); });
};
VIEWS.levels = (el) => {
  const C = lkCtx();
  if (!C) { el.innerHTML = head('Today · LIT levels', 'Levels', '') + lkWait(); loadLK(); return; }
  const RD = LK.railData(C), R = LK.rail(C), L = LK.levels(C).filter(r => !r.target), nTaken = L.filter(r => r.taken).length, TT = todayTradeCard(C.day);
  el.innerHTML = head(`Today · LIT levels · NQ ${num(C.price)}`, esc(R.why[0].toUpperCase() + R.why.slice(1)), `${plural(L.length, 'level')} today, ${nTaken} taken. LIT waits for one of them to be swept by half an ATR or more, then for inducement, displacement and a 5-minute CISD.`)
    + howto('levels', `<p>The <b>setup tracker</b> is where the bot is in a LIT setup: levels marked → sweep → inducement → displacement → 5m CISD (these three are confirmed together on one 5-minute close) → a limit order at the CISD level for 30 minutes → after the limit is touched, a 1-minute CISD → in the trade → done (1 trade a day).</p>
      <p>The <b>levels board</b> lists every level LIT watches today: session highs and lows, PDH/PDL, weekly and monthly highs/lows, gaps and equal highs/lows, with the distance from the price in points and in $ for one micro (MNQ, $2 a point). “Sweep ≥” is how far price must run past it to count (0.5 × the 5-minute ATR). Struck-through levels were taken already. The VIX band rows are the target the bot aims for (the 18:00 open ± one VIX day move).</p>`)
    + `<div class="card fx-card"><div class="card-h"><h3>Setup tracker</h3><div>${fxSeg('levels-rail')}</div></div>${fxBox('levels-rail', 'pipeline')}<div style="margin-top:14px">${LK.railHTML(C)}</div></div>
    ${TT ? TT.html : ''}
    <div class="card"><div class="card-h"><h3>Levels board</h3><span class="meta">pts · $ per MNQ</span></div>${LK.levelsHTML(C, { max: 18 })}</div>
    <div class="card fx-card"><div class="card-h"><h3>Liquidity map</h3><div><span class="meta">3D ladder of the untaken levels</span>${fxSeg('levels-liqmap')}</div></div>${fxBox('levels-liqmap', 'liqmap')}</div>`;
  if (TT) tcMount($('#tdTC'), TT.t);
  if (!fxFill('levels-rail', 'pipeline', RD, {}, () => { })) { const b = $('#fx_levels-rail'); if (b) b.style.display = 'none'; }      // 2D: the step rail below says it all
  const LQ = { price: C.price, pools: L.filter(r => !r.taken && ok(r.dist)).map(r => ({ price: r.price, side: r.side, label: r.label.split(' · ')[0], strength: r.strength })), bars: (LV().bars || []).slice(-40), position: LV().position || null };
  fxFill('levels-liqmap', 'liqmap', LQ, {}, (fb) => liqFb(fb, LQ));
};
// the forward-odds fan when 3D is off: up to 60 simulated paths from the current balance
function simFb(el, sim) {
  if (!sim) { el.innerHTML = fbWait('Not enough 2026 sessions for a simulation.'); return; }
  const P = sim.paths.slice(0, 60), W = 600, H = 300, n = Math.max(2, ...P.map(p => p.days.length)), lo = Math.min(sim.floor, ...P.flatMap(p => p.days)) - 200, hi = Math.max(sim.target, ...P.flatMap(p => p.days)) + 200;
  const X = (i) => 40 + i / (n - 1) * (W - 52), Y = (v) => 12 + (hi - v) / (hi - lo) * (H - 36);
  const col = { PASS: 'var(--good)', FAIL: 'var(--bad)', OPEN: 'var(--accent)' };
  el.innerHTML = `<div class="fbx"><svg viewBox="0 0 ${W} ${H}" width="100%" height="100%" preserveAspectRatio="none" role="img" aria-label="Simulated eval paths">
    <line x1="40" x2="${W - 12}" y1="${Y(sim.target)}" y2="${Y(sim.target)}" stroke="var(--good)" stroke-dasharray="4 4"/><line x1="40" x2="${W - 12}" y1="${Y(sim.floor)}" y2="${Y(sim.floor)}" stroke="var(--bad)" stroke-dasharray="4 4"/>
    ${[10, 15].map(k => k < n ? `<line x1="${X(k)}" x2="${X(k)}" y1="8" y2="${H - 24}" stroke="var(--line)"/><text x="${X(k) + 3}" y="${H - 10}" font-size="10" fill="var(--muted)">${k / 5} wk</text>` : '').join('')}
    ${P.map(p => `<polyline fill="none" stroke="${col[p.result]}" stroke-opacity=".35" stroke-width="1.2" points="${p.days.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' ')}"/>`).join('')}
    <text x="44" y="${Y(sim.target) - 4}" font-size="10" fill="var(--good)">target ${usd(sim.target)}</text><text x="44" y="${Y(sim.floor) + 12}" font-size="10" fill="var(--bad)">floor ${usd(sim.floor)}</text></svg></div>`;
}
VIEWS.cockpit = (el) => {
  const C = lkCtx();
  if (!C) { el.innerHTML = head('Today · eval cockpit', 'Eval cockpit', '') + lkWait(); loadLK(); return; }
  const span = store.get('ckSpan', 'H2'), sim = LK.evalSim(C, { span }), K = LK.cockpit(C);
  const RE = realEvalNow();
  el.innerHTML = head(`Today · MFFU Builder 50K · eval cockpit`, `${usd(K.toTarget)} to pass · ${usd(K.cushion)} of room`, `What the next trade can do to ${RE ? 'your real Zlarior 50K' : 'the paper eval'}, and the odds from here. Owner’s rule: decided within 2 weeks, passed within 3.`)
    + howto('cockpit', `<p>The bars: progress from $50,000 to the $53,000 target, the room above the trailing max-loss floor (it trails $2,000 under the best end-of-day balance and locks at $50,100) and today’s soft $1,000 loss limit.</p>
      <ul><li><b>Size now</b>: the micros LIT would trade on a typical 2026 stop (the median, about 46 points), with the weekly stop and the sizing switch applied.</li>
      <li><b>One full stop-out</b>: that size losing the whole stop, with costs. <b>One typical winner</b>: the 2026 H2 average winner in R at that size.</li>
      <li><b>From this balance</b>: thousands of simulated evals that start at today’s balance and floor and draw real 2026 LIT sessions at random. H2 (Jul–Oct) is the honest check half; 2026 includes the half the rules were picked on.</li></ul>`)
    + `<div class="grid g2"><div class="card"><div class="card-h"><h3>Cockpit</h3><span class="meta">${RE ? `PC report · ${esc(RE.ageTxt)}` : 'cloud paper'}</span></div>${LK.cockpitHTML(C, sim)}</div>
      <div class="card fx-card"><div class="card-h"><h3>From here · simulated evals</h3><div>${segHTML('ckSpan', [['H2', '2026 H2'], ['2026', '2026']], span, 'sm')}${fxSeg('cockpit-mc')}</div></div>${fxBox('cockpit-mc', 'montecarlo')}
        <p class="card-d" style="margin:10px 0 0">${sim ? `${pct(sim.pass10)} pass and ${pct(sim.fail10)} fail within 2 weeks; ${pct(sim.pass15)} pass within 3 weeks; median ${sim.med ?? '—'} sessions to pass (${sim.days} sessions resampled).` : 'No 2026 sessions in this build.'}</p></div></div>
    <div class="card"><div class="card-h"><h3>Before the session</h3><button class="chipbtn" type="button" data-go="day">${icon('clock')}<span>Day plan</span></button></div>${LK.readyHTML(C)}</div>`;
  onSeg('ckSpan', (v) => { store.set('ckSpan', v); render(true); });
  const MP = LK.simPayload(sim);
  fxFill('cockpit-mc', 'montecarlo', MP || { paths: [] }, {}, (fb) => simFb(fb, sim));
};
// Today: the LIT day in one card (compact clock + what's next) and the setup tracker
function todayLit() {
  const C = lkCtx(); if (!C) return '';
  return `<div class="grid g2"><div class="card fx-card"><div class="card-h"><h3>LIT day · ${esc(lkPhase(C))}</h3><div><button class="chipbtn" type="button" data-go="day"><span>Day plan</span>${icon('right')}</button>${fxSeg('today-clock')}</div></div>
      ${fxBox('today-clock', 'dayclock', 'mini')}<div style="margin-top:12px">${LK.planHTML(C, { compact: true })}</div></div>
    <div class="card"><div class="card-h"><h3>Setup tracker</h3><button class="chipbtn" type="button" data-go="levels"><span>Levels</span>${icon('right')}</button></div>${LK.railHTML(C)}</div></div>`;
}
// ===================================================================== BRIEFING (engine/lit_brief.py via live.brief): morning plan, intraday log, recap
const BRV = () => LV().brief || null;
const brKind = { sweep: ['SWEEP', 'sweep'], box: ['BOX', ''], cisd: ['CISD', 'signal'], armed: ['ARMED', 'entry'], rejected: ['REJECTED', ''], tap: ['TAP', 'signal'],
  expired: ['EXPIRED', ''], entry: ['ENTRY', 'entry'], exit: ['EXIT', 'exit'] };
function brLog(log, n) {
  const L = (log || []).slice(0, n || 999);
  if (!L.length) return emptyBox('Nothing yet today.', 'Sweeps, 5m CISDs, armed and rejected setups, entries and exits show up here, newest first, every 30 minutes.');
  return `<div class="feed br-log">${L.map(r => { const k = brKind[r.kind] || [String(r.kind).toUpperCase(), '']; return `<div class="evt${r.new ? ' br-new' : ''}"><div class="t">${et(r.t).hm}</div><div><span class="tag ${k[1]}">${k[0]}</span>${r.new ? '<span class="tag br-n">NEW</span>' : ''}${esc(r.text)}</div></div>`; }).join('')}</div>`;
}
function brLevels(mo, max) {
  const px = mo.price, L = [...(mo.levels || [])].filter(r => r.kind !== 'buildup' || !r.taken).sort((a, b) => b.price - a.price).slice(0, max || 40);
  return `<div class="kv one">${L.map(r => `<div><span><b style="color:${r.side === 'H' ? 'var(--bsl)' : 'var(--ssl)'}">${r.side === 'H' ? 'BSL' : 'SSL'}</b> ${r.taken ? `<s class="mut">${esc(r.label)}</s>` : esc(r.label)}${r.taken ? ` <span class="mut">· taken ${et(r.taken_t).hm} · ${num(r.depth_atr, 1)} ATR</span>` : ''}</span>
    <b class="mono">${num(r.price)} <span class="mut">${ok(px) ? (r.price > px ? '+' : '') + num(r.price - px, 0) : ''}</span></b></div>`).join('')}</div>`;
}
function brBoxes(mo) {
  return `<div class="kv">${(mo.boxes || []).map(b => `<div><span>${esc(b.label)} <span class="mut">${esc(b.window)}</span></span><b>${b.status === 'done' ? `${num(b.high)} / ${num(b.low)}` : esc(b.status)}${b.status === 'done' ? `<small class="mut" style="display:block;font-weight:500">${b.high_taken_t ? 'high taken ' + et(b.high_taken_t).hm : 'high untaken'} · ${b.low_taken_t ? 'low taken ' + et(b.low_taken_t).hm : 'low untaken'}</small>` : ''}</b></div>`).join('')}</div>`;
}
const brWarn = (B, all) => (B.mffu || []).filter(w => all || w.level !== 'info').map(w => `<div class="note br-w ${esc(w.level)}">${esc(w.text)}</div>`).join('');
function briefCard() {
  const B = BRV(); if (!B) return '';
  const mo = B.morning, rc = B.recap;
  return `<div class="card"><div class="card-h"><h3>Briefing · ${esc(B.day || '')}</h3><button class="chipbtn" type="button" data-go="brief"><span>Open</span>${icon('right')}</button></div>
    ${mo ? `<p class="br-plan">${esc(mo.plan)}</p><div class="note">${esc(mo.overnight?.text || '')} ${esc(mo.eval?.text || '')}</div>` : `<div class="note">${esc(B.waiting ? 'Waiting for the ' + B.waiting.replace('next session ', '') + ' session.' : 'The morning briefing is built on the first run after 01:30 ET.')}</div>`}
    ${brWarn(B)}
    ${rc ? `<div class="note"><b>End of day:</b> ${esc(rc.text)} ${esc(rc.lesson || '')}</div>` : ''}
    <div style="margin-top:10px">${brLog(B.log, 4)}</div></div>`;
}
VIEWS.brief = (el) => {
  const B = BRV();
  if (!B) { el.innerHTML = head('Today · LIT day analyst', 'Briefing', '') + (armedLine() ? `<div class="card"><div class="card-h"><h3>Setup now</h3><span class="meta">in-app only</span></div>${armedLine()}</div>` : '') + emptyBox('No briefing yet.', 'The cloud monitor writes it on its first run after 01:30 ET on a market day.'); return; }
  const mo = B.morning, rc = B.recap, pv = B.prev, nw = B.now || {};
  el.innerHTML = head(`Today · LIT day analyst · ${esc(fDate(B.day || ''))}`, mo ? 'Game plan' : 'Briefing', mo ? `Built ${esc(mo.built)} ET${mo.stage === 'full' ? ' (refreshed after 07:30)' : ' (refreshed after 07:30 ET)'} · updated ${esc(B.at || '')} · paper only, no notifications` : esc(B.at || ''))
    + howto('brief', `<p>The bot’s own analysis of the LIT day. The <b>game plan</b> is written on the first cloud run after 01:30 ET and refreshed once after 07:30 ET: which levels are untaken, which side was taken overnight, the target band and the eval size.</p>
      <ul><li><b>Intraday log</b>: every 30 minutes, what changed: a level swept (how deep in ATR; LIT needs 0.5), a box closed, a 5-minute CISD with its inducement and displacement, a setup armed or rejected (and the rule), a limit tapped, the entry and the exit. NEW marks what the last run added.</li>
      <li><b>End of day</b> (after 16:00 ET): the result, what the setups did and one lesson.</li></ul><p>The <b>brief image</b> (today’s levels map, the VIX target band, news and the eval) is pushed to the phone once a morning; the rest stays in the app.</p>`)
    + ((RC().brief && RC().brief.day === B.day) ? `<div class="card"><div class="card-h"><h3>Brief image</h3><span class="meta">built ${esc(RC().brief.built || '')} ET · tap for full size</span></div>${rcImg(RC().brief, 'LIT brief')}</div>` : '')
    + (armedLine() ? `<div class="card"><div class="card-h"><h3>Setup now</h3><span class="meta">${esc(LV().armed.side || '')} · in-app only</span></div>${armedLine()}</div>` : '')
    + (mo ? `<div class="card"><div class="card-h"><h3>Game plan</h3><span class="meta">NQ ${num(mo.price)} at ${esc(mo.built)}</span></div><p class="br-plan">${esc(mo.plan)}</p>
      <div class="kv one br-facts"><div><span>Overnight</span><b>${esc(mo.overnight?.text || '')}</b></div><div><span>Target band</span><b>${esc(mo.vix?.text || '')}</b></div>
      <div><span>News</span><b class="${(mo.news || []).length ? 'wn' : ''}">${esc(mo.news_text || '')}</b></div>
      ${mo.monday?.text ? `<div><span>Monday rule</span><b>${esc(mo.monday.text)}</b></div>` : ''}${mo.weekly_stop?.text ? `<div><span>Weekly stop</span><b>${esc(mo.weekly_stop.text)}</b></div>` : ''}
      <div><span>Eval</span><b>${esc(mo.eval?.text || '')}</b></div>${mo.eval?.mc?.text ? `<div><span>Eval odds</span><b>${esc(mo.eval.mc.text)}</b></div>` : ''}</div></div>` : '')
    + ((B.mffu || []).length ? `<div class="card"><div class="card-h"><h3>MFFU rules today</h3><span class="meta">in-app only</span></div>${brWarn(B, true)}</div>` : '')
    + (rc ? `<div class="card"><div class="card-h"><h3>End of day</h3><span class="meta ${cls(rc.pnl)}">${susd(rc.pnl)}</span></div><p class="br-plan">${esc(rc.text)}</p><div class="note">${esc(rc.setups)}</div><div class="note"><b>Lesson:</b> ${esc(rc.lesson || '')}</div></div>` : '')
    + `<div class="card"><div class="card-h"><h3>Intraday log</h3><span class="meta">${plural((B.log || []).length, 'entry')}${B.new ? ` · ${B.new} new` : ''}</span></div>
      ${nw.model_state ? `<div class="note" style="margin-bottom:10px">Now (${esc(nw.at || '')}): ${esc(nw.model_state)}</div>` : ''}${brLog(B.log)}</div>`
    + (mo ? `<div class="grid g2"><div class="card"><div class="card-h"><h3>Trap boxes</h3><span class="meta">ET</span></div>${brBoxes(mo)}</div>
      <div class="card"><div class="card-h"><h3>LIT map</h3><span class="meta">${mo.untaken?.above ?? 0} above · ${mo.untaken?.below ?? 0} below untaken</span></div>${brLevels(mo, 24)}</div></div>` : '')
    + (pv?.recap ? `<div class="card"><div class="card-h"><h3>Yesterday · ${esc(pv.day || '')}</h3></div><div class="note">${esc(pv.recap.text)} ${esc(pv.recap.lesson || '')}</div></div>` : '');
};
function todayLitFill() {
  const C = lkCtx(); if (!C) return;
  fxFill('today-clock', 'dayclock', LK.clockData(C), { onPick: lkPick }, (fb) => { fb.innerHTML = LK.clockSVG(C); });
}

// ===================================================================== CHART
function liveChart(el, h, n) {
  const lv = LV(); let bars = lv.bars || [];
  if (n) bars = bars.slice(-n);
  const px = lv.price;
  const lines = (lv.pools || []).map(p => ({ p: p.price, color: p.side === 'H' ? 'var(--bsl)' : 'var(--ssl)', label: (p.side === 'H' ? 'BSL ' : 'SSL ') + (p.label || ''), dash: p.strength < 2 }));
  if (px) lines.push({ p: px, color: 'var(--accent)', label: num(px, 2), keep: true });
  const shade = []; let a = null;
  const W = isLIT() ? litWin() : [[570, 690], [810, 930]];
  bars.forEach((b, i) => { const e = et(b[0]), m = e.h * 60 + e.mi, k = W.some(([x, y]) => m >= x && m < y); if (k && a == null) a = i; if (!k && a != null) { shade.push([a, i - 1]); a = null; } });
  if (a != null) shade.push([a, bars.length - 1]);
  candleChart(el, bars, { h, lines, shade });
}
function poolsHTML(lv) {
  const ps = lv.pools || []; if (!ps.length) return emptyBox('No pool data yet.', '');
  return `<div class="kv one">${[...ps].sort((a, b) => b.price - a.price).map(p => `<div><span><b style="color:${p.side === 'H' ? 'var(--bsl)' : 'var(--ssl)'}">${p.side === 'H' ? 'BSL' : 'SSL'}</b> ${esc(p.label || '')}${p.strength < 2 ? ' <span class="mut">· weak</span>' : ''}</span>
    <b class="mono">${num(p.price)} <span class="mut">${lv.price ? (p.price > lv.price ? '+' : '') + num(p.price - lv.price, 1) : ''}</span></b></div>`).join('')}</div>`;
}
VIEWS.chart = (el) => {
  const lv = LV(), n = store.get('chartN', 120), m3 = fxOn() && store.get('chart3d', true);
  el.innerHTML = head('Chart · live paper feed', 'NQ futures, 5-minute', `${lv.health?.last_bar ? 'Last bar ' + esc(lv.health.last_bar) : 'No bars yet'} · Yahoo NQ=F, polled by the cloud monitor`,
      segHTML('chN', [[78, '1 session'], [120, '10 hours'], [200, 'All']], n) + (fxOn() ? segHTML('chMode', [['3d', '3D'], ['2d', '2D']], m3 ? '3d' : '2d') : ''))
    + howto('chart', `<p>Each candle is 5 minutes of NQ futures from the live paper feed (Yahoo NQ=F). Backtests never use this feed; they use TradingView CME data.</p>
      <ul><li><b>Orange lines above price</b>: buy-side liquidity, old highs where buy stops sit.</li><li><b>Blue lines below</b>: sell-side liquidity, old lows with sell stops. Dashed lines are weaker pools.</li>
      <li><b>Purple shading</b>: ${isLIT() ? 'LIT’s entry window (02:00–15:30 ET, London and New York)' : 'the killzones (09:30–11:30 and 13:30–15:30 ET)'}, the only times the bot can enter.</li></ul><p>The bot waits for price to run one of these pools (a sweep), then looks for its entry trigger.</p>`)
    + `<div class="card">${m3 ? '<div class="fx3d chart3d" id="chMain3d"></div><div class="small mut" style="margin-top:8px">Drag sideways to turn the chart. Glowing planes are untaken liquidity pools; the purple floor strips are the killzones.</div>' : '<div id="chMain"></div>'}
      <div class="legend"><span><i style="background:var(--bsl)"></i>BSL above (buy stops)</span><span><i style="background:var(--ssl)"></i>SSL below (sell stops)</span><span><i style="background:var(--accent)"></i>last price</span><span><i style="background:color-mix(in srgb,var(--accent) 30%,transparent);height:10px"></i>${isLIT() ? 'entry window' : 'killzones'}</span></div></div>
    <div class="card"><div class="card-h"><h3>Liquidity pools near price</h3><span class="meta">untaken · highest first · distance from price</span></div>${poolsHTML(lv)}</div>`;
  if (m3) fx3d('chart-3d', $('#chMain3d'), 'candles', { bars: (lv.bars || []).slice(-n), pools: lv.pools || [], price: lv.price });
  else liveChart($('#chMain'), innerWidth < 760 ? 340 : 460, n);
  onSeg('chMode', (v) => { store.set('chart3d', v === '3d'); render(true); });
  onSeg('chN', (v) => { store.set('chartN', +v); render(true); });
};

// ===================================================================== TRADES
const TS = { src: store.get('trSrc', 'replay'), year: store.get('trYear', '2026'), f: 'all', q: '', sort: 'new', shown: 50 };
function tStats(rows) {
  const n = rows.length, w = rows.filter(t => t.pnl > 0), gp = w.reduce((a, t) => a + t.pnl, 0), gl = -rows.filter(t => t.pnl < 0).reduce((a, t) => a + t.pnl, 0);
  const days = rows.map(t => t.day).sort(); const wk = n ? Math.max(1, (Date.parse(days[days.length - 1]) - Date.parse(days[0])) / 6048e5) : 1;
  return { n, win: n ? w.length / n * 100 : 0, pf: gl ? gp / gl : null, net: gp - gl, avg: n ? rows.reduce((a, t) => a + (t.r || 0), 0) / n : 0, half: rows.filter(t => t.half).length, tpw: n / wk,
    pm: n ? perMonth(gp - gl, days[0], days[days.length - 1]) : null };
}
VIEWS.trades = (el) => {
  const paper = (LV().ledger || []);
  const years = [...new Set((D.trades || []).map(t => t.day.slice(0, 4)))].sort().reverse();
  if (TS.year !== 'all' && !years.includes(TS.year)) TS.year = years[0] || 'all';
  let rows = TS.src === 'paper' ? paper.map(paperTrade)
    : (D.trades || []).filter(t => TS.year === 'all' || t.day.startsWith(TS.year));
  const all = rows;
  rows = rows.filter(t => {
    if (TS.f === 'win' && !(t.pnl > 0)) return false; if (TS.f === 'loss' && !(t.pnl < 0)) return false;
    if (TS.f === 'long' && t.side !== 'LONG') return false; if (TS.f === 'short' && t.side !== 'SHORT') return false; if (TS.f === 'half' && !t.half) return false;
    if (TS.q) { const hay = [t.day, t.side, t.trigger, t.exit, t.grade, t.regime, t.target_label, ...(t.pools || []), ...(t.report?.lessons || []), ...(t.report?.why || [])].join(' ').toLowerCase(); if (!TS.q.split(/\s+/).every(w => hay.includes(w))) return false; }
    return true;
  });
  const key = { new: (a, b) => (b.entry_t - a.entry_t) || b.day.localeCompare(a.day), old: (a, b) => (a.entry_t - b.entry_t) || a.day.localeCompare(b.day), best: (a, b) => b.r - a.r, worst: (a, b) => a.r - b.r, wide: (a, b) => (b.risk_pts || 0) - (a.risk_pts || 0) }[TS.sort];
  rows = [...rows].sort(key);
  const s = tStats(rows), paperSrc = TS.src === 'paper';
  el.innerHTML = head(paperSrc ? `Trades · ${esc(stratName())} · cloud paper ledger` : `Trades · ${esc(stratName())} replay, costs included`, paperSrc ? 'Paper trades' : TS.year === 'all' ? (isLIT() ? 'Every trade since 2021-11' : 'Every trade, 5 years') : TS.year + ' trades',
      paperSrc ? `Trades the cloud monitor took on paper with ${esc(stratName())}, since it started.` : isLIT() ? 'The LIT replay: same rules, sizing and weekly stop as the live bot, 1-minute entries in 2026. Tap a trade for why it entered, the plan, the result and the lessons.' : 'Same engine, sizing and cold-streak filter as the live bot. Tap a trade for why it entered, the plan, the result and the lessons.',
      segHTML('trSrc', [['replay', 'Backtest replay'], ['paper', `Cloud paper · ${paper.length}`]], TS.src))
    + realTradesCard(8)
    + howto('trades', `<p>Each row is one trade. <b>R</b> is the result in units of risk: +2R made twice what it risked, −1R lost the full stop. The $ figure is after commission and slippage.</p>
      <ul><li><b>Green bar</b> on the left = a win, red = a loss, grey = breakeven.</li><li><b>Half size</b> = ${isLIT() ? 'the weekly stop: taken after 2 stop-outs in the same calendar week' : 'taken during a cold streak (the last 15 signals summed to 0R or less)'}.</li>
      <li><b>Stop</b> = points from entry to the stop, which sits beyond the sweep’s high or low. Wider stops trade fewer micros.</li></ul>
      <p>Tap a trade for its full report. The galaxy shows every trade as a star: higher = better R, further back = wider stop.</p>`)
    + recapStrip()
    + `<div class="stats">
      ${statBox('Trades', `<span data-count="${s.n}">${s.n}</span>`, `${num(s.tpw, 1)} a week`)}
      ${statBox('Net', `<span data-count="${s.net}" data-fmt="s$">${susd(s.net)}</span>`, `${kusd(s.pm)} a month · win ${num(s.win, 1)}%`, cls(s.net))}
      ${statBox('Profit factor', s.pf != null ? fPF(s.pf) : '—', `average trade ${s.n ? susd(Math.round(s.net / s.n)) + ' · ' : ''}${fR(s.avg)}`)}
      ${statBox('Half size', s.half, isLIT() ? 'weekly-stop trades' : 'cold-streak trades')}</div>
    ${!paperSrc && fxOn() ? `<div class="card fx-card"><div class="card-h"><h3>Trade galaxy · ${rows.length} trades</h3><span class="meta">drag to turn · tap a star for its report</span></div><div class="fx3d galaxy" id="trGal"></div></div>` : ''}
    ${!paperSrc ? `<div class="card"><div class="card-h"><h3>Equity · the trades shown</h3><span class="meta">cumulative net $</span></div><div id="trEq"></div></div>` : ''}
    <div class="toolbar">
      ${!paperSrc ? `<span id="trYear"></span>` : ''}<span id="trSort"></span>
      ${segHTML('trF', [['all', 'All'], ['win', 'Wins'], ['loss', 'Losses'], ['long', 'Long'], ['short', 'Short'], ['half', 'Half size']], TS.f)}
      <label class="field">${icon('search')}<input class="inp" id="trQ" placeholder="Search trigger, pool, lesson…" value="${esc(TS.q)}" autocomplete="off" enterkeyhint="search"></label></div>
    <div class="small mut" style="margin:0 2px 10px">${rows.length} of ${plural(all.length, 'trade')}</div>
    <div class="tlist" id="trList">${rows.slice(0, TS.shown).map(t => tradeRow(t)).join('') || (paperSrc ? emptyBox('No paper trades yet.', 'They appear here after the cloud bot’s first setup.') : emptyBox('No trades match.', 'Clear the search or pick another filter.'))}</div>
    ${rows.length > TS.shown ? `<div class="more"><button class="btn ghost" type="button" id="trMore">Show ${Math.min(50, rows.length - TS.shown)} more</button></div>` : ''}`;
  if (!paperSrc) {
    fx3d('trades-galaxy', $('#trGal'), 'galaxy', rows, { onPick: (row) => row && openSheet(row) });
    let eq = 0; lineChart($('#trEq'), [...rows].sort((a, b) => a.entry_t - b.entry_t).map(t => { eq += t.pnl; return { x: t.day.slice(2), y: eq, tip: `<b>${t.day} · ${t.side}</b><span>${fR(t.r)} · ${susd(t.pnl)}</span><span>total ${susd(eq)}</span>` }; }), { h: 190 });
    dropdown($('#trYear'), years.map(y => [y, y]).concat([['all', 'All years']]), TS.year, (v) => { TS.year = v; store.set('trYear', v); TS.shown = 50; render(true); });
  }
  dropdown($('#trSort'), [['new', 'Newest first'], ['old', 'Oldest first'], ['best', 'Best R'], ['worst', 'Worst R'], ['wide', 'Widest stop']], TS.sort, (v) => { TS.sort = v; render(true); });
  onSeg('trSrc', (v) => { TS.src = v; store.set('trSrc', v); TS.shown = 50; render(true); });
  onSeg('trF', (v) => { TS.f = v; TS.shown = 50; render(true); });
  let qt; $('#trQ').oninput = (e) => { clearTimeout(qt); qt = setTimeout(() => { TS.q = e.target.value.trim().toLowerCase(); TS.shown = 50; render(true); const q = $('#trQ'); q.focus(); q.setSelectionRange(q.value.length, q.value.length); }, 250); };
  $('#trMore')?.addEventListener('click', () => { TS.shown += 50; render(true); });
  $('#trList').onclick = (e) => { const b = e.target.closest('.trade'); if (!b) return; const t = rows[+b.dataset.k]; if (e.target.closest('[data-chart]')) openChart(t); else openSheet(t); };
  $$('#trList .trade').forEach((b, i) => { b.dataset.k = i; });
};
function tradeRow(t) {
  const be = Math.abs(t.r) < .05;
  return `<button type="button" class="trade ${t.pnl > 0 ? 'win' : be ? 'be' : 'loss'}">
    <span class="side-i ${t.side === 'LONG' ? 'L' : 'S'}">${icon(t.side === 'LONG' ? 'long' : 'short')}</span>
    <span class="tmain"><span class="ttop"><b>${esc(t.day)}</b><span class="mut">${t.entry_t ? et(t.entry_t).hm + ' ET' : esc(t.time || '')}</span><span class="sidetxt ${t.side === 'LONG' ? 'up' : 'dn'}">${esc(t.side)}</span>
      ${t.half ? chip('half size', 'warn') : ''}${t.taken === false ? chip('not taken', 'bad') : ''}</span>
      <span class="chips">${t.risk_pts != null ? chip(`<i>stop</i> ${num(t.risk_pts, 1)} pts`) : ''}${chip(`<i>micros</i> ${t.qty ?? '—'}`)}${t.risk_usd != null ? chip(`<i>risk</i> ${usd(t.risk_usd)}`) : ''}${t.trigger ? chip(esc(t.trigger)) : ''}${t.exit ? chip(esc(t.exit)) : ''}${tcBtn(t)}</span></span>
    <span class="tres"><b class="${cls(t.r)}">${fR(t.r)}</b><span class="${cls(t.pnl)}">${susd(t.pnl)}</span></span></button>`;
}
function openSheet(t) {
  const rp = t.report || {};
  const hasReplay = (D.replays?.sessions || []).some(s => s.entry_t === t.entry_t);
  const w = sheet(`<span class="side-i ${t.side === 'LONG' ? 'L' : 'S'}">${icon(t.side === 'LONG' ? 'long' : 'short')}</span>
      <div><div class="eyebrow">${esc(t.day)} · ${esc(rp.time || (t.entry_t ? et(t.entry_t).hm + ' ET' : t.time || ''))}</div><h3>${esc(t.side)} · ${esc(t.trigger || '')} · ${esc(t.exit || '')}</h3></div>
      <div class="sh-res"><b class="${cls(t.r)}">${fR(t.r)}</b><span class="${cls(t.pnl)}">${susd(t.pnl)}</span></div>`,
    `${tcAvail(t) ? '<div class="tcbox" id="shTC"></div>' : ''}<div class="nums">${nbox('Stop', t.risk_pts != null ? num(t.risk_pts, 2) + ' pts' : '—')}${nbox('Micros', t.qty ?? '—')}${nbox('$ risk', usd(t.risk_usd))}${nbox('Size', t.half ? '<span class="wn">half</span>' : 'full')}
        ${t.entry != null ? nbox('Entry', num(t.entry)) + nbox('Stop price', num(t.stop)) + nbox('Target', num(t.target)) + nbox('Exit', num(t.exit_price)) : ''}
        ${t.mfe != null ? nbox('Best point', fR(t.mfe)) : ''}${t.bars_held != null ? nbox('Bars held', t.bars_held) : ''}${t.regime ? nbox('Regime', esc(t.regime)) : ''}${t.grade ? nbox('Grade', esc(t.grade)) : ''}</div>
      ${rp.plan ? `<section><h4>${icon('target')}Plan</h4><p>${esc(rp.plan)}</p></section>` : ''}
      ${rp.why ? `<section><h4>${icon('info')}Why it entered</h4><ul class="list">${rp.why.map(x => `<li>${esc(x)}</li>`).join('')}</ul></section>` : ''}
      ${rp.result ? `<section><h4>${icon('check')}Result</h4><p>${esc(rp.result)}</p></section>` : ''}
      ${rp.lessons ? `<section><h4>${icon('learned')}Lessons</h4><ul class="list">${rp.lessons.map(x => `<li>${esc(x)}</li>`).join('') || '<li class="mut">none recorded</li>'}</ul></section>` : ''}
      ${(t.checklist || []).length ? `<section><h4>${icon('rules')}Checklist</h4><ul class="check">${t.checklist.map(([k, v]) => `<li class="${v > 0 ? 'ok' : v < 0 ? 'no' : 'na'}">${icon(v > 0 ? 'check' : v < 0 ? 'close' : 'minus')}<span>${esc(k)}</span></li>`).join('')}</ul></section>` : ''}
      ${(t.conf_tags || []).length ? `<section><h4>${icon('variants')}Confluences</h4><div class="chips">${t.conf_tags.map(c => chip(esc(c))).join('')}</div></section>` : ''}
      ${!rp.plan && !rp.why ? '<div class="note">Cloud paper trade: the full report is written into the backtest replay after the next export.</div>' : ''}`,
    hasReplay ? `<button class="btn primary" type="button" id="shRp">${icon('replay')}Replay this session</button>` : '', 'Trade report');
  w.querySelector('#shRp')?.addEventListener('click', () => { closeSheet(); location.hash = '#/replays/' + t.entry_t; });
  if (tcAvail(t)) tcMount(w.querySelector('#shTC'), t);
}

// ===================================================================== TRADES: results
function periodCard(name, tag, p) {
  if (!p) return '';
  const ev = p.eval || {}, w2 = ev.within_2_weeks || {}, m1 = ev.within_1_month || {}, bb = ev.back_to_back || {};
  const dec = ok(w2.pass_pct) ? (w2.pass_pct || 0) + (w2.fail_pct || 0) : null, passes = (bb.runs || []).filter(r => r.result === 'PASS').map(r => r.sessions).sort((a, b) => a - b);
  const med = passes.length ? passes[Math.floor((passes.length - 1) / 2)] : null, slow = passes.filter(x => x > 15).length;
  return `<div class="card"><div style="display:flex;justify-content:space-between;gap:10px"><div><div class="eyebrow">${esc(tag)}</div><h3 style="margin:4px 0 2px;font-size:20px;letter-spacing:-.02em">${esc(name)}</h3><span class="small mut">${esc(p.from)} → ${esc(p.to)}</span></div>
      <span class="badge ${p.pf >= 1.5 ? 'good' : p.pf >= 1 ? '' : 'bad'}">PF ${fPF(p.pf)}</span></div>
    <div class="big ${cls(p.net)}" data-count="${p.net}" data-fmt="s$">${susd(p.net)}</div>
    <div class="kv"><div><span>Per month</span><b class="${cls(p.net)}">${susd(perMonth(p.net, p.from, p.to))}</b></div><div><span>Trades a week</span><b class="${inFreq(p.per_week) ? 'up' : 'dn'}">${num(p.per_week, 1)}</b></div><div><span>Weeks with 2+</span><b>${pct(p.weeks_2plus_pct)}</b></div>
      <div><span>Trades</span><b>${p.trades}</b></div><div><span>Win rate</span><b>${pct(p.win_pct)}</b></div><div><span>Max drawdown</span><b class="dn">${usd(p.max_dd)}</b></div><div><span>Worst day</span><b>${usd(p.worst_day)}</b></div>
      <div><span>Median stop</span><b>${num(p.median_stop_pts, 1)} pts</b></div><div><span>Half-size trades</span><b>${p.half_size_trades ?? '—'}</b></div></div>
    <div class="evgrid">
      <div class="ev ev2"><span>Eval within 2 weeks · the owner’s target</span><div class="pf"><b class="up">${pct(w2.pass_pct)}</b><i>pass</i><b class="dn">${pct(w2.fail_pct)}</b><i>fail</i><b>${pct(dec)}</b><i>decided</i></div><div class="m2"><i class="p" style="width:${w2.pass_pct || 0}%"></i><i class="f" style="width:${w2.fail_pct || 0}%"></i></div></div>
      <div class="ev"><span>Eval within 1 month</span><div class="pf"><b class="up">${pct(m1.pass_pct)}</b><i>pass</i><b class="dn">${pct(m1.fail_pct)}</b><i>fail</i></div><div class="m2"><i class="p" style="width:${m1.pass_pct || 0}%"></i><i class="f" style="width:${m1.fail_pct || 0}%"></i></div></div>
      <div class="ev"><span>Back-to-back evals</span><div class="pf"><b class="up">${bb.passed ?? '—'}</b><i>passed</i><b class="dn">${bb.failed ?? '—'}</b><i>failed</i></div>${med != null ? `<div class="small mut">median ${med} sessions to pass · ${slow} of ${passes.length} took over 3 weeks</div>` : ''}</div></div></div>`;
}
let RES_TC = [];
// ===================================================================== RECAPS + WEEKLY (tools/recap.py: one PNG + words per finished live trade; the Sunday review)
const RC = () => LV().recaps || {};
const rcImg = (c, alt) => c?.png ? `<a href="${esc(c.png)}?v=${esc(c.h || '')}" target="_blank" rel="noopener"><img class="rc-img" loading="lazy" src="${esc(c.png)}?v=${esc(c.h || '')}" alt="${esc(alt || '')}"></a>` : '';
const rcExit = (x) => ({ CUT_T15: 'cut at the 15-min check', EOD: 'closed 15:55', TIME: 'closed 15:55', BE: 'breakeven', TARGET: 'target', STOP: 'stop' }[x] || x || '');
function rcText(c) {
  return `<div class="rc-txt"><h4>Why it entered</h4><ul>${(c.why || []).map(w => `<li>${esc(w)}</li>`).join('')}</ul>
    <h4>The plan</h4><p>${esc(c.plan || '')}</p><h4>What happened</h4><p>${esc(c.result || '')}</p>
    <h4>Lesson</h4><ul>${(c.lessons || []).map(w => `<li>${esc(w)}</li>`).join('')}</ul></div>`;
}
const rcHead = (c) => `${esc(fDate(c.day))} · ${esc(c.side)} · <span class="${cls(c.usd)}">${susd(c.usd)} · ${fR(c.r)}</span>`;
function rcTile(c) {
  return `<article class="card">${rcImg(c, c.key)}<h3>${rcHead(c)}</h3><div class="small mut">${esc(c.account)} · ${esc(rcExit(c.exit))} · ${c.qty ?? '—'} micros · ${num(c.risk_pts, 1)}-pt stop</div>
    <div class="note" style="margin-top:6px"><b>Lesson:</b> ${esc((c.lessons || [])[0] || '')}</div>
    <div style="margin-top:8px"><button class="chipbtn" type="button" data-go="recaps" data-arg="${esc(c.key)}"><span>Open the recap</span>${icon('right')}</button></div></article>`;
}
function recapStrip() {
  const cs = RC().cards || []; if (!cs.length) return '';
  return `<div class="card"><div class="card-h"><h3>Latest live trade</h3><span class="meta">${plural(cs.length, 'recap card')} · <a href="#/recaps">all</a></span></div>
    ${rcImg(cs[0], cs[0].key)}<div style="margin-top:8px"><b>${rcHead(cs[0])}</b> <span class="small mut">${esc(cs[0].account)} · ${esc(rcExit(cs[0].exit))}</span></div>
    <div class="note" style="margin-top:6px"><b>Lesson:</b> ${esc((cs[0].lessons || [])[0] || '')}</div>
    <div style="margin-top:8px"><button class="chipbtn" type="button" data-go="recaps" data-arg="${esc(cs[0].key)}"><span>Why it entered, what happened</span>${icon('right')}</button></div></div>`;
}
VIEWS.recaps = (el) => {
  const cs = RC().cards || [];
  const one = ARG ? cs.find(c => c.key === ARG) : null;
  if (one) {
    const i = cs.indexOf(one), nx = cs[i + 1], pr = cs[i - 1];
    el.innerHTML = head(`Trades · recap · ${esc(one.account)}`, rcHead(one), `${esc(rcExit(one.exit))} · ${one.qty ?? '—'} micros · entry ${num(one.entry)} · stop ${num(one.stop)} (${num(one.risk_pts, 2)} pts, $${num(one.risk_usd, 0)}) · target ${num(one.target)} · exit ${num(one.exit_px)}`)
      + `<div class="card">${rcImg(one, one.key)}<div class="small mut" style="margin-top:6px">Tap the chart for full size. 5m left, 1m right: swept level, IDM (inducement), displacement, 5m CISD, limit, 1m CISD, fill, stop, BE stop, target, the 15-minute check and the exit.${one.matched === false ? ' The setup could not be rebuilt from the cloud’s bars: only the trade’s own prices are drawn.' : ''}</div></div>`
      + `<div class="card">${rcText(one)}</div>`
      + `<div class="modbar">${pr ? `<button class="chipbtn" type="button" data-go="recaps" data-arg="${esc(pr.key)}">${icon('left')}<span>Newer</span></button>` : ''}<span style="flex:1"></span>
        <button class="chipbtn" type="button" data-go="recaps">${icon('trades')}<span>All recaps</span></button><span style="flex:1"></span>
        ${nx ? `<button class="chipbtn" type="button" data-go="recaps" data-arg="${esc(nx.key)}"><span>Older</span>${icon('right')}</button>` : ''}</div>`;
    return;
  }
  const wins = cs.filter(c => c.usd > 0).length, net = cs.reduce((a, c) => a + (c.usd || 0), 0);
  el.innerHTML = head('Trades · live recaps', 'Every live trade, explained', 'One card per finished trade of the PC bot (NinjaTrader) and the cloud paper ledger: the chart around the trade, why it entered, what happened and the lesson. Newest first, the last 30.')
    + howto('recaps', `<p>The cloud monitor draws a card on its first run after a trade closes and sends it to your phone (the notification replaces the trade’s outcome notice; tap it to open the card).</p>
      <ul><li><b>Chart</b>: the swept level (dashed), the inducement swing (IDM), the displacement candle and the 5m CISD (purple), the limit (teal), the 1m CISD, the fill, the red stop box and the green target box, the BE stop line after +1R, the 15-minute check (dashed vertical) and the exit (X).</li>
      <li><b>Words</b>: the same per-trade report as the backtest replay, with this trade’s own size, prices and result. PC cards also show how many ticks the fill was off the model’s price.</li></ul><p>Read-only: nothing here changes the bot.</p>`)
    + (cs.length ? `<div class="stats">${statBox('Cards', cs.length, plural(wins, 'winner'))}${statBox('Net of these', susd(net), 'live / paper $', cls(net))}${statBox('Newest', esc(fDate(cs[0].day)), esc(cs[0].account))}</div>
      <div class="rc-list">${cs.map(rcTile).join('')}</div>` : `<div class="card">${emptyBox('No recap cards yet.', 'The first card appears on the cloud run after the next live or paper trade closes.')}</div>`);
};
VIEWS.weekly = (el) => {
  const W = LV().weekly;
  if (!W || !W.week) { el.innerHTML = head('Trades · weekly review', 'Weekly review', '') + `<div class="card">${emptyBox('No weekly review yet.', 'The cloud monitor writes it on Sunday evening (or the first run of the week) for the week before.')}</div>`; return; }
  const S = W.sources || {}, M = S[W.main] || null, ex = W.execution || {};
  const srcCard = (k) => { const s = S[k]; if (!s) return ''; return `<div class="card"><div class="card-h"><h3>${esc(s.account)}</h3><span class="meta">${plural(s.n, 'trade')} · win ${num(s.win_rate, 0)}%</span></div>
    <div class="kv"><div><span>Net</span><b class="${cls(s.net)}">${susd(s.net)}</b></div><div><span>R</span><b class="${cls(s.R)}">${fR(s.R)}</b></div><div><span>Wins / losses</span><b>${s.wins} / ${s.losses}</b></div>
    <div><span>Best</span><b class="${cls(s.best.usd)}"><a href="#/recaps/${esc(s.best.key)}">${esc(fDate(s.best.day))} ${susd(s.best.usd)}</a></b></div><div><span>Worst</span><b class="${cls(s.worst.usd)}"><a href="#/recaps/${esc(s.worst.key)}">${esc(fDate(s.worst.day))} ${susd(s.worst.usd)}</a></b></div>
    <div><span>Exits</span><b>${Object.entries(s.exits || {}).map(([k, v]) => `${v} ${esc(rcExit(k))}`).join(', ')}</b></div></div></div>`; };
  el.innerHTML = head(`Trades · weekly review · built ${esc(new Date((W.built_t || 0) * 1000).toLocaleString())}`, `Week of ${esc(W.label)}`, esc(W.head))
    + howto('weekly', `<p>Written every Sunday evening for the Mon–Fri week before, from the PC bot’s routed trades and the cloud paper ledger. <b>Execution</b> compares the PC’s fills with the model’s trade of the same day. <b>What to watch</b> is built from the data: next week’s high-impact news, the new PWH / PWL, Friday’s high / low for the Monday rule, the eval clock and this week’s loss pattern.</p>`)
    + (M ? `<div class="stats">${statBox('Trades', M.n, esc(M.account))}${statBox('Net', susd(M.net), `${fR(M.R)} · win ${num(M.win_rate, 0)}%`, cls(M.net))}${statBox('Best', susd(M.best.usd), esc(fDate(M.best.day)), cls(M.best.usd))}${statBox('Worst', susd(M.worst.usd), esc(fDate(M.worst.day)), cls(M.worst.usd))}</div>` : '')
    + `<div class="card"><div class="card-h"><h3>What to watch next week</h3><span class="meta">from the data</span></div><ul>${(W.watch || []).map(w => `<li>${esc(w.text)}</li>`).join('')}</ul></div>`
    + `<div class="card"><div class="card-h"><h3>The week’s trades</h3><span class="meta">${plural((W.trades || []).length, 'trade')}</span></div>${(W.trades || []).length ? (W.trades || []).map(t => `<div class="wk-row"><div>${t.card ? `<a href="#/recaps/${esc(t.key)}">` : ''}<b>${esc(fDate(t.day))} ${esc(t.time)} ${esc(t.side)}</b>${t.card ? '</a>' : ''} <span class="small mut">${esc(t.account)} · ${esc(rcExit(t.exit))}</span>${t.lesson ? `<div class="small mut">${esc(t.lesson)}</div>` : ''}</div><b class="${cls(t.r)}">${fR(t.r)}</b><b class="${cls(t.usd)}">${susd(t.usd)}</b></div>`).join('') : emptyBox('No trades this week.', '')}</div>`
    + `<div class="grid g2">${srcCard('pc')}${srcCard('paper')}</div>`
    + `<div class="card"><div class="card-h"><h3>Execution quality</h3><span class="meta">PC fills vs the model</span></div><p>${esc(ex.text || '')}</p>
      ${(ex.pairs || []).length ? `<div class="kv one">${ex.pairs.map(p => `<div><span>${esc(fDate(p.day))} ${esc(p.side)}</span><b>${p.entry_slip_ticks > 0 ? '+' : ''}${p.entry_slip_ticks} ticks · ${p.same_exit ? 'same exit' : `PC ${esc(rcExit(p.exit_pc))} vs model ${esc(rcExit(p.exit_model))}`}</b></div>`).join('')}</div>` : ''}
      ${ex.audit?.text ? `<div class="note" style="margin-top:8px">PC fill audit: ${esc(ex.audit.text)}</div>` : ''}</div>`
    + (W.eval?.text ? `<div class="card"><div class="card-h"><h3>Eval</h3></div><p>${esc(W.eval.text)}</p></div>` : '');
};
VIEWS.results = (el) => resultsView(el, D.results, false);
VIEWS.oldresults = (el) => resultsView(el, D.archive?.results, true);
function resultsView(el, R, arch) {
  if (!R) { el.innerHTML = head(arch ? 'Archive · results' : 'Trades · results', 'Backtest results', '') + emptyBox('No backtest bundle in this build.', arch ? 'The archive reads research/lab/backtest_engine.json.' : 'The cloud monitor adds it from research/lab/backtest_live.json.'); return; }
  const P = R.periods, m = R.meta || {}, yrs = Object.keys(P).filter(k => /^\d{4}$/.test(k)), mode = store.get('resEq', '2026');
  const lit = !arch && isLIT() && P['2026 H2 (check)'];
  el.innerHTML = head(`${arch ? 'Archive · Liquidity Engine' : 'Trades · ' + esc(stratName())} · results · built ${esc(m.built || '')}`, arch ? 'The previous strategy, replayed on 5 years of NQ futures' : lit ? `${esc(stratName())}, judged on 2026` : 'The live strategy, replayed on 5 years of NQ futures',
      `${esc(m.data?.source || '')}: ${esc(m.data?.first_session || '')} → ${esc(m.data?.last_session || '')}, ${m.data?.sessions || ''} sessions. ${esc(m.costs?.instrument || '')}, $${m.costs?.commission_round_trip_per_micro ?? ''}/micro round trip, ${m.costs?.slippage_pts ?? ''} pt slippage.`,
      arch ? `<button class="btn ghost" type="button" data-go="archive">${icon('archive')}Archive</button>` : `<button class="btn ghost" type="button" data-go="trades">${icon('trades')}All trades</button>`)
    + (arch ? `<div class="ownr">${icon('archive')}<span><b>${esc(ARCH)}.</b> These are the numbers of the strategy the bot traded until 2026-10-18. The live strategy is ${esc(stratName())}: see Trades → Results.</span></div>` : '')
    + howto('results', lit ? `<p>${esc(stratName())} replayed exactly as the bot runs it (same rules, sizing, weekly stop and costs) on real CME NQ futures data. 2026 trades enter on 1-minute bars; 2021-25 has no 1-minute data and runs on 5-minute bars, so it is a reference line only.</p>
      <ul><li><b>2026 H1</b> (Jan–Jun) is where the settings were picked; <b>2026 H2</b> (Jul–Oct) is the check they were never tuned on. <b>Expect the H2 rate.</b></li>
      <li><b>Net</b> and <b>per month</b> = the money made after costs. <b>PF (profit factor)</b> = money won ÷ money lost.</li>
      <li><b>Eval within 2 weeks / 1 month</b> = start an MFFU eval on every possible day: the share that passed or failed within that time. The owner wants evals decided within 2 weeks and no pass slower than 3 weeks.</li></ul>`
      : `<p>The live strategy replayed exactly as the bot runs it (same 20-day window, sizing, cold-streak filter and costs) on real CME NQ futures data.</p>
      <ul><li><b>Net</b> and <b>per month</b> = the money made after costs; per month spreads it over the calendar months of the period.</li><li><b>PF (profit factor)</b> = money won ÷ money lost. Above 1 makes money; above 1.5 is good.</li>
      <li><b>Max drawdown</b> = the biggest drop from a high point to a low point.</li>
      <li><b>Eval within 2 weeks / 1 month</b> = start an MFFU eval on every possible day: the share that passed or failed within that time. <b>Decided</b> = passed or failed; the owner wants evals decided within 2 weeks and no pass slower than 3 weeks.</li>
      <li><b>Back-to-back evals</b> = one eval after another for five years: how many passed and how many failed, and how long the passes took.</li></ul>
      <p>A change to the strategy is only adopted if it holds in 2026 <b>and</b> in 2021-25 and keeps 2-4 trades a week.</p>`)
    + (lit ? `<div class="grid g2">${periodCard('2026', 'The judged year', P['2026 YTD'])}${periodCard('2026 H2 · the check', 'Jul–Oct, never tuned on: expect this rate', P['2026 H2 (check)'])}</div>
      <div class="grid g2">${periodCard('2026 H1 · picked on', 'Jan–Jun, where the settings were chosen', P['2026 H1 (picked on)'])}${periodCard('2021-25 · reference', '5-minute bars only, never a gate', P['2021-25 (reference)'])}</div>`
      : `<div class="grid g2">${periodCard('2026 YTD', 'This year', P['2026 YTD'])}${periodCard('5 years', '2021-11 → today', P['All years'])}</div>`)
    + `
    ${fxOn() ? `<div class="card fx-card"><div class="card-h"><h3>Month city · net P&amp;L of every month</h3><span class="meta">towers up = profit, down = loss · drag · tap a tower</span></div><div class="fx3d city" id="rsCity"></div></div>` : ''}
    <div class="card"><div class="card-h"><h3>Equity</h3>${segHTML('rsEq', [['2026', '2026'], ['all', '5 years']], mode, 'sm')}</div><div id="rsEqC"></div></div>
    <div class="card"><div class="card-h"><h3>Net by month</h3><span class="meta">tap a bar</span></div><div id="rsMo"></div></div>
    ${!arch ? (() => { const T = (D.trades || []).filter(t => t.chart).sort((a, b) => b.pnl - a.pnl); if (!T.length) return '';
      RES_TC = [...T.slice(0, 3), ...T.slice(-3).reverse()];
      return `<div class="card"><div class="card-h"><h3>Biggest wins and losses · on the chart</h3><span class="meta">tap one for its chart</span></div><div class="tlist" id="rsTc">${RES_TC.map(t => tradeRow(t)).join('')}</div></div>`; })() : ''}
    <div class="card"><div class="card-h"><h3>By year</h3>${segHTML('rsYr', [['money', 'Money'], ['evals', 'Trades & evals']], store.get('rsYr', 'money'), 'sm')}</div><div class="tw" id="rsYrT"></div>
      <p class="card-d" style="margin:10px 0 0">Judged on 2026 and on 2021-25. Eval columns: pass % / fail % of MFFU evals started in that year.</p></div>
    <div class="card"><div class="card-h"><h3>Back-to-back MFFU evals · ${lit ? 'since 2021-11 (2026 judged)' : '5 years'}</h3><span class="meta">a new eval starts the day after each one ends</span></div>
      <div class="runs">${(P['All years']?.eval?.back_to_back?.runs || []).map(r => `<span class="run ${r.result === 'PASS' ? 'pass' : r.result === 'FAIL' ? 'fail' : 'open'}" title="${esc(r.start)} ${r.result} after ${r.sessions} sessions">${icon(r.result === 'PASS' ? 'check' : r.result === 'FAIL' ? 'close' : 'clock')}<b>${esc(r.start.slice(2))}</b><i>${r.sessions}d</i></span>`).join('')}</div></div>
    <div class="note">${esc(m.method || '')}</div>`;
  const drawEq = () => { let eq = 0, pk = 0; const mm = store.get('resEq', '2026');
    lineChart($('#rsEqC'), (R.days || []).filter(d => mm === 'all' || d[0].startsWith('2026')).map(d => { eq += d[1]; pk = Math.max(pk, eq); return { x: d[0].slice(2), y: eq, tip: `<b>${d[0]}</b><span>day ${susd(d[1])} · ${plural(d[2], 'trade')}</span><span>total ${susd(eq)} · from peak ${usd(eq - pk)}</span>` }; }), { h: 230 }); };
  drawEq();
  fx3d('results-city', $('#rsCity'), 'city', R.months || {});
  onSeg('rsEq', (v) => { store.set('resEq', v); drawEq(); });
  $$('#rsTc .trade').forEach((b, i) => { b.dataset.k = i; });
  $('#rsTc')?.addEventListener('click', (e) => { const b = e.target.closest('.trade'); if (!b) return; const t = RES_TC[+b.dataset.k]; if (e.target.closest('[data-chart]')) openChart(t); else openSheet(t); });
  barChart($('#rsMo'), Object.entries(R.months || {}).map(([k, v]) => ({ x: k.slice(2), y: v.net, tip: `<b>${k}</b><span>${susd(v.net)}</span><span>${v.trades} trades · ${v.wins} wins</span>` })), { h: 200 });
  const drawYr = () => {
    const money = store.get('rsYr', 'money') === 'money', ev = (e, k) => `${pct(e?.[k]?.pass_pct)} / <span class="dn">${pct(e?.[k]?.fail_pct)}</span>`;
    $('#rsYrT').innerHTML = `<table class="ht"><tr><th>Year</th>${money ? '<th class="c">PF</th><th class="c">Net</th><th class="c">/month</th><th class="c">Max DD</th>' : '<th class="c">Trades</th><th class="c">/wk</th><th class="c">Eval 2 wk</th><th class="c">Eval 1 mo</th>'}</tr>
      ${yrs.map(y => { const p = P[y], e = p.eval || {}; return `<tr><td class="mono"><b>${y}</b></td>${money ? `<td class="v ${p.pf >= 1 ? 'up' : 'dn'}">${fPF(p.pf)}</td><td class="v ${cls(p.net)}">${susd(p.net)}</td><td class="v ${cls(p.net)}">${susd(perMonth(p.net, p.from, p.to))}</td><td class="v">${usd(p.max_dd)}</td>`
        : `<td class="v">${p.trades}</td><td class="v ${inFreq(p.per_week) ? 'up' : 'dn'}">${num(p.per_week, 1)}</td><td class="v">${ev(e, 'within_2_weeks')}</td><td class="v">${ev(e, 'within_1_month')}</td>`}</tr>`; }).join('')}</table>`;
  };
  drawYr(); onSeg('rsYr', (v) => { store.set('rsYr', v); drawYr(); });
}

// ===================================================================== TRADES: replays
let RP = null;
function stopReplay() { if (RP?.timer) clearInterval(RP.timer); if (RP) RP.timer = null; }
VIEWS.replays = (el) => {
  const S = D.replays?.sessions || [];
  if (!S.length) { el.innerHTML = head('Trades · replays', 'Replays', '') + emptyBox('No replays in this build.', 'They come from tools/export_replays.py after a new export.'); return; }
  const sc = D.replays.scale || 4;
  const byT = Object.fromEntries((D.trades || []).map(t => [t.entry_t, t]));
  const sess = S.find(s => String(s.entry_t) === String(ARG)) || S[S.length - 1];
  const t = byT[sess.entry_t] || {};
  const bars = sess.c.map((c, i) => [sess.t0 + sess.dt[i] * 300, sess.o[i] / sc, sess.h[i] / sc, sess.l[i] / sc, c / sc]);
  const iEntry = Math.max(0, bars.findIndex(b => b[0] >= t.entry_t)), iExit = t.exit_t ? Math.max(iEntry, bars.findIndex(b => b[0] >= t.exit_t)) : -1;
  const long = t.side === 'LONG';
  let iSweep = -1;
  for (let i = 0; i <= iEntry; i++) if (t.sweep_ext != null && (long ? bars[i][3] <= t.sweep_ext + 0.01 : bars[i][2] >= t.sweep_ext - 0.01)) iSweep = i;
  const rp = t.report || {};
  const events = [];
  const litR = isLIT() && !archived(), kzAt = litR ? 120 : 570;
  const kzStart = bars.findIndex(b => { const e = et(b[0]), m = e.h * 60 + e.mi; return m >= kzAt && m < 1080; });
  if (kzStart > 0) events.push({ i: kzStart, type: 'signal', text: litR ? 'LIT entry window opens (02:00 ET): a swept level can trigger from here.' : 'NY AM killzone opens: the engine can trigger from here.' });
  if (litR && t.cisd_level != null && iSweep >= 0) events.push({ i: Math.min(iEntry, iSweep + 1), type: 'signal', text: `Inducement, displacement and a 5m CISD close: limit order at the CISD level ${num(t.cisd_level)}${t.entry_kind ? ` (filled by ${t.entry_kind})` : ''}.` });
  if (iSweep >= 0) events.push({ i: iSweep, type: 'sweep', text: `${long ? 'Sell-side' : 'Buy-side'} liquidity swept${t.pools?.length ? ' (' + t.pools.join(', ') + ')' : ''}, extreme ${num(t.sweep_ext)}. ${long ? 'Long' : 'Short'} setup armed.` });
  events.push({ i: iEntry, type: 'entry', text: `${t.side || ''} ${t.trigger || ''} trigger. ${rp.plan || ''}` });
  (rp.why || []).slice(0, 4).forEach(w => events.push({ i: iEntry, type: 'signal', text: w }));
  if (iExit >= 0) events.push({ i: iExit, type: 'exit', text: `${rp.result || t.exit}${(rp.lessons || []).length ? ' · Lesson: ' + rp.lessons.join('; ') : ''}` });
  events.sort((a, b) => a.i - b.i);
  const use3d = fxOn() && store.get('rp3d', true);
  if (!RP || RP.key !== sess.entry_t) RP = { key: sess.entry_t, i: Math.min(bars.length - 1, Math.max(8, (iSweep >= 0 ? iSweep : iEntry) - 14)), speed: store.get('rpSpeed', 2), timer: null };
  el.innerHTML = head(`Trades · replays · ${S.length} sessions · TradingView CME NQ1! 5m`, `${esc(sess.day)} · ${esc(t.side || '')} ${esc(t.trigger || '')}`,
      'Step through the session as the engine saw it: the sweep, the entry, the stop beyond the sweep extreme, the target and the exit.',
      `<span id="rpPick"></span>${fxOn() ? segHTML('rpMode', [['3d', '3D'], ['2d', '2D']], use3d ? '3d' : '2d') : ''}`)
    + howto('replays', `<p>Pick a trade day and press <b>Play</b>: the chart builds bar by bar as the bot saw it, and the narration explains each step.</p>
      <ul><li><b>Orange</b> = the liquidity sweep (price runs an old high or low).</li><li><b>Blue</b> = the entry, <b>red</b> = the stop beyond the sweep extreme, <b>green</b> = the target.</li>
      <li><b>Next event</b> jumps straight to the next step; the slider scrubs through the day.</li></ul>`)
    + (t.chart ? `<div class="card"><div class="card-h"><h3>Trade chart</h3><span class="meta">Long / Short drawing · 5m and 1m · exact prices</span></div><div id="rpTC"></div></div>` : '')
    + `<div class="card"><div class="rp-ctl">
        <button class="btn icon ghost" type="button" id="rpStart" title="Start" aria-label="Start">${icon('first')}</button><button class="btn icon ghost" type="button" id="rpBack" title="Back 1 bar" aria-label="Back 1 bar">${icon('left')}</button>
        <button class="btn primary" type="button" id="rpPlay" style="min-width:96px">${icon('play')}<span>Play</span></button><button class="btn icon ghost" type="button" id="rpFwd" title="Forward 1 bar" aria-label="Forward 1 bar">${icon('right')}</button>
        <button class="btn ghost" type="button" id="rpNext" title="Next event">${icon('next')}<span>Next event</span></button>
        ${segHTML('rpSpd', [[1, '1×'], [2, '2×'], [4, '4×'], [8, '8×']], RP.speed, 'sm')}
        <input type="range" class="rng" id="rpScrub" min="0" max="${bars.length - 1}" value="${RP.i}" aria-label="Scrub"><span class="rp-time" id="rpT"></span></div>
      <div class="rp-grid"><div id="rpC" class="${use3d ? 'fx3d replay3d' : ''}"></div><div><div class="small mut" style="margin-bottom:8px">Bot narration</div><div class="narr" id="rpN"></div></div></div></div>
    <div class="stats">${statBox('Result', fR(t.r), susd(t.pnl), cls(t.r))}${statBox('Stop', num(t.risk_pts, 1), 'pts beyond the sweep')}
      ${statBox('Micros', t.qty ?? '—', `${usd(t.risk_usd)} at risk${t.half ? ' · half size' : ''}`)}${statBox('Exit', `<span style="font-size:18px">${esc(t.exit || '—')}</span>`, `${t.bars_held ?? '—'} bars`)}</div>`;
  dropdown($('#rpPick'), [...S].reverse().map(s => { const x = byT[s.entry_t] || {}; return [s.entry_t, `${s.day} · ${x.side || ''} ${fR(x.r)}`, x.trigger || '']; }), sess.entry_t, (v) => { stopReplay(); location.hash = '#/replays/' + v; });
  let v3 = null, lastI = RP.i;
  if (use3d) {
    const marks = [];
    if (iSweep >= 0 && t.sweep_ext != null) marks.push({ p: t.sweep_ext, color: '#ff9b5c', label: 'sweep ' + num(t.sweep_ext), i: Math.max(0, iSweep - 6), from: iSweep });
    if (t.entry != null) marks.push({ p: t.entry, color: '#7fa6bd', label: 'entry ' + num(t.entry), i: iEntry, from: iEntry },
      { p: t.stop, color: '#ff5a7a', label: 'stop ' + num(t.stop), i: iEntry, from: iEntry }, { p: t.target, color: '#7f8a52', label: 'target ' + num(t.target), i: iEntry, from: iEntry });
    // LIT: the CISD level, the risk / reward boxes and the 02:00-15:30 entry window (litkit.js replay3d)
    const X = litR && LK ? LK.replay3d(t, { iSweep, iEntry, iExit }) : null;
    v3 = fx3d('replay-3d', $('#rpC'), 'candles', X ? { bars, marks: X.marks, zones: X.zones, windows: X.windows, follow: true, count: RP.i + 1 } : { bars, marks, follow: true, count: RP.i + 1 });
  }
  const draw = () => {
    const i = RP.i, shown = bars.slice(0, i + 1);
    if (v3) {
      v3.setCount(i + 1);
      if (i > lastI && i - lastI <= 12) {
        if (iSweep > lastI && iSweep <= i) { v3.event('sweep', iSweep, t.sweep_ext); }
        if (iEntry > lastI && iEntry <= i) { v3.event('entry', iEntry, t.entry); }
        if (iExit > lastI && iExit <= i) { v3.event(t.pnl > 0 ? 'win' : 'loss', iExit, t.exit_price); }
      }
      lastI = i;
    }
    const lines = [], marks = [];
    if (t.sweep_ext != null && iSweep >= 0 && i >= iSweep) lines.push({ p: t.sweep_ext, color: 'var(--bsl)', label: 'sweep', dash: true, i: Math.max(0, iSweep - 6) });
    if (i >= iEntry && t.entry != null) {
      lines.push({ p: t.entry, color: 'var(--accent)', label: 'entry', i: iEntry, keep: true }, { p: t.stop, color: 'var(--bad)', label: 'stop', i: iEntry, keep: true }, { p: t.target, color: 'var(--good)', label: 'target', i: iEntry, keep: true });
      marks.push({ i: iEntry, p: t.entry, color: 'var(--accent)', label: long ? 'BUY' : 'SELL', up: !long });
    }
    if (iSweep >= 0 && i >= iSweep) marks.push({ i: iSweep, p: t.sweep_ext, color: 'var(--bsl)', label: 'SWEEP', up: !long });
    if (iExit >= 0 && i >= iExit && t.exit_price != null) marks.push({ i: iExit, p: t.exit_price, color: t.pnl > 0 ? 'var(--good)' : 'var(--bad)', label: 'EXIT', up: long });
    const zone = t.zone && i >= iEntry ? { top: Math.max(...t.zone), bot: Math.min(...t.zone), i: Math.max(0, iEntry - 3), color: 'var(--accent-2)' } : null;
    if (!v3) candleChart($('#rpC'), shown, { h: innerWidth < 760 ? 320 : 420, lines, marks, zone, count: bars.length });
    const e = et(bars[i][0]); $('#rpT').textContent = `${e.hm} ET · ${i + 1}/${bars.length}`;
    const sc2 = $('#rpScrub'); sc2.value = i; sc2.style.setProperty('--fill', (i / (bars.length - 1) * 100) + '%');
    const evs = events.filter(x => x.i <= i);
    $('#rpN').innerHTML = evs.length ? [...evs].reverse().map(x => `<div class="evt"><div class="t">${et(bars[x.i][0]).hm}</div><div><span class="tag ${x.type}">${x.type.toUpperCase()}</span>${esc(x.text)}</div></div>`).join('') : emptyBox('', 'Press play. The bot narrates each step.');
  };
  const setPlay = (on) => { stopReplay(); $('#rpPlay').innerHTML = on ? icon('pause') + '<span>Pause</span>' : icon('play') + '<span>Play</span>';
    if (on) RP.timer = setInterval(() => { if (RP.i >= bars.length - 1) return setPlay(false); RP.i++; draw(); }, 900 / RP.speed); };
  $('#rpPlay').onclick = () => setPlay(!RP.timer);
  $('#rpStart').onclick = () => { RP.i = 0; draw(); }; $('#rpBack').onclick = () => { RP.i = Math.max(0, RP.i - 1); draw(); }; $('#rpFwd').onclick = () => { RP.i = Math.min(bars.length - 1, RP.i + 1); draw(); };
  $('#rpNext').onclick = () => { const nx = events.find(x => x.i > RP.i); RP.i = nx ? nx.i : bars.length - 1; draw(); };
  $('#rpScrub').oninput = (e) => { RP.i = +e.target.value; draw(); };
  onSeg('rpMode', (v) => { stopReplay(); store.set('rp3d', v === '3d'); render(true); });
  onSeg('rpSpd', (v) => { RP.speed = +v; store.set('rpSpeed', RP.speed); if (RP.timer) setPlay(true); });
  draw();
  if (t.chart) tcMount($('#rpTC'), t);
};

// ===================================================================== TRADES: stop sizes
VIEWS.stops = (el) => {
  const R = D.results || {}, bk = R.stop_buckets || [], a = R.periods?.['All years'] || {}, mx = Math.max(1, ...bk.map(b => b.trades));
  const lit = isLIT(), y = R.periods?.['2026 YTD'] || {};
  el.innerHTML = head(`Trades · ${esc(stratName())} · stop sizes · ${lit ? 'every replay trade since 2021-11' : '5 years'}`, 'Wide stop means less risk', 'Stops go beyond the sweep extreme, so their size varies. Size follows the stop: the wider it is, the fewer micros.')
    + howto('stops', `<p>The stop always goes beyond the high or low that was swept, so its distance changes every trade (${lit ? '8 to 80 points for LIT; the 1-minute fill can widen it to about 88' : '10 to 60 points'}). The bot never uses a fixed stop.</p>
      <p>Size follows the stop: a wide stop trades fewer micros, so the dollars at risk stay controlled. Each row groups the 5-year trades by stop size: how often they won, the average result in R, and the typical size.</p>`)
    + `<div class="stats">${statBox('Median stop', num(a.median_stop_pts, 1), lit ? `points · 2026: ${num(y.median_stop_pts, 1)}` : 'points')}${statBox('Median micros', a.median_micros ?? '—', lit ? `MNQ · 2026: ${y.median_micros ?? '—'}` : 'MNQ')}${statBox('Median $ risk', usd(a.median_risk_usd), lit ? `per trade · 2026: ${usd(y.median_risk_usd)}` : 'per trade')}</div>
    <div class="card"><div class="card-h"><h3>By stop size</h3><span class="meta">${lit ? 'every replay trade (2021-25 on 5m bars)' : '5 years of replay trades'}</span></div>${bk.length ? `<div class="tw"><table class="ht"><tr><th>Stop</th><th class="num">Trades</th><th class="hide-sm"></th><th class="num hide-sm">Win</th><th class="num">Avg R</th><th class="num">Net</th><th class="num">Micros</th><th class="num">$ risk</th></tr>
      ${bk.map(b => { const [lo, hi] = String(b.stop_pts).split('-').map(Number), net = ok(lo) && ok(hi) ? (D.trades || []).filter(t => t.risk_pts >= lo && t.risk_pts < hi).reduce((a, t) => a + (t.pnl || 0), 0) : null;
        return `<tr><td class="mono"><b>${esc(b.stop_pts)}</b></td><td class="num">${b.trades}</td><td class="hide-sm" style="min-width:64px;width:18%"><div class="meter"><i style="width:${b.trades / mx * 100}%"></i></div></td><td class="num hide-sm">${pct(b.win_pct)}</td><td class="num mono ${cR(b.avg_r)}">${fR(b.avg_r)}</td><td class="num mono ${cls(net)}">${kusd(net)}</td><td class="num">${b.median_micros}</td><td class="num mono">${usd(b.median_risk_usd)}</td></tr>`; }).join('')}</table></div>
      <p class="card-d" style="margin:10px 0 0">Net = the money those trades made after costs over the 5 years. Micros and $ risk are the typical (median) trade in each group.</p>` : emptyBox('No stop buckets in this build.', '')}</div>`;
};

// ===================================================================== LAB: shared pieces
// metrics of a run span (tools/runlib.py _compact): [key, label, format, better, delta format]
const MET = [
  ['grp', 'Frequency'], ['n', 'Trades', (v) => num(v, 0), 'none', DF.n0], ['tpw', 'Trades / week', (v) => num(v, 2), 'hi', DF.n2], ['wk2', 'Weeks with 2+', pct, 'hi', DF.pp],
  ['grp', 'Profit'], ['net', 'Net profit', susd, 'hi', DF.money], ['per_month', 'Per month', susd, 'hi', DF.money], ['pf', 'Profit factor', fPF, 'hi', DF.pf], ['win', 'Win rate', pct, 'hi', DF.pp],
  ['avg_r', 'Average trade', fR, 'hi', DF.r],
  ['grp', 'Risk'], ['dd', 'Max drawdown', usd, 'hi', DF.money], ['worst_day', 'Worst day', usd, 'hi', DF.money], ['stop', 'Median stop', (v) => ok(v) ? num(v, 1) + ' pts' : '—', 'none', DF.n1],
  ['risk', 'Median $ at risk', usd, 'none', DF.money], ['half', 'Half-size trades', (v) => num(v, 0), 'none', DF.n0],
  ['grp', 'MFFU eval · goal: decided in 2 weeks'], ['p10', 'Pass in 2 weeks', pct, 'hi', DF.pp], ['f10', 'Fail in 2 weeks', pct, 'lo', DF.pp], ['dec10', 'Decided in 2 weeks', pct, 'hi', DF.pp],
  ['p15', 'Pass in 3 weeks', pct, 'hi', DF.pp], ['f15', 'Fail in 3 weeks', pct, 'lo', DF.pp], ['p20', 'Pass in 1 month', pct, 'hi', DF.pp], ['f20', 'Fail in 1 month', pct, 'lo', DF.pp],
  ['slow_pass', 'Passes slower than 3 weeks', pct, 'lo', DF.pp], ['pass_med', 'Median sessions to pass', (v) => ok(v) ? num(v, 0) : '—', 'lo', DF.n0],
  ['b2b', 'Back-to-back (passed / failed)', (v) => v ? esc(String(v)).replace('/', ' / ') : '—', 'b2b', DF.n0]];
const SPANS = [['2026', '2026'], ['2021-25', '2021-25'], ['all', 'All years']];
const C_RUN = '#7f8a52', C_BASE = '#7fa6bd', CMP_C = ['#7f8a52', '#7fa6bd', '#f2c35b'];
const b2bPass = (v) => v ? +String(v).split('/')[0] : null;
function metCell(r, b, s, m) {
  const [k, , f, better, dfm] = m, v = sp(r, s)[k], bv = b ? sp(b, s)[k] : null;
  const d = !b ? '' : k === 'b2b' ? dlt(b2bPass(v), b2bPass(bv), DF.n0, 'hi', '') : dlt(v, bv, dfm, better, '');
  return `<td class="v ${k === 'net' ? cls(v) : ''}">${f(v)}${d}</td>`;
}
// the headline table: every metric in 2026 / 2021-25 / all years, with the change vs the live strategy under each value
function headlineHTML(r, b) {
  const ref = b && b.id !== r.id ? b : null;
  return `<div class="tw"><table class="ht"><tr><th>Metric</th>${SPANS.map(([, l]) => `<th class="c">${l}</th>`).join('')}</tr>
    ${MET.map(m => m[0] === 'grp' ? `<tr class="grp"><td colspan="4">${m[1]}</td></tr>` : `<tr><td class="k">${m[1]}</td>${SPANS.map(([s]) => metCell(r, ref, s, m)).join('')}</tr>`).join('')}</table></div>`;
}
// a run card: key numbers 2026 vs 2021-25, the change vs the live strategy, the adoption rule
function xCard(r) {
  const b = baseMeta(), isB = !b || r.id === b.id;
  const rows = [['Profit factor', 'pf', fPF, 'hi', DF.pf], ['Net', 'net', kusd, 'hi', DF.money], ['Per month', 'per_month', susd, 'hi', DF.money], ['Trades / week', 'tpw', (v) => num(v, 1), 'hi', DF.n1],
    ['Max drawdown', 'dd', kusd, 'hi', DF.money], ['Eval pass · 2 wk', 'p10', pct, 'hi', DF.pp], ['Eval fail · 2 wk', 'f10', pct, 'lo', DF.pp], ['Decided · 2 wk', 'dec10', pct, 'hi', DF.pp]];
  const cell = (s, [, k, f, bt, dfm]) => { const v = sp(r, s)[k]; return `<div class="v ${k === 'net' ? cls(v) : ''}">${f(v)}${isB ? '' : dlt(v, sp(b, s)[k], dfm, bt)}</div>`; };
  return `<a class="card xcard ${isB ? 'ref' : ''}" href="${runLink(r.id)}">
    <div class="xc-top">${isB ? stChip('baseline') + chip('the reference') : r.id === prevLock()?.id ? chip('previous lock', 'warn') + stChip(r.status) : famChip(r.family) + stChip(r.status)}<span class="xc-date">${esc(r.built || '')}</span></div>
    <h3>${esc(r.title || r.id)}</h3>${r.question ? `<p class="xc-q">${esc(r.question)}</p>` : ''}${r.verdict ? `<p class="xc-v">${esc(r.verdict)}</p>` : ''}
    <div class="mt"><div class="h">${isB ? 'Numbers' : 'vs live'}</div><div class="h">2026</div><div class="h">2021-25</div>
      ${rows.map(x => `<div class="k">${x[0]}</div>${cell('2026', x)}${cell('2021-25', x)}`).join('')}</div>
    <div class="xc-f">${isB ? `<span class="small mut">Every experiment is compared with these numbers.</span>` : rcHTML(r)}<span class="go">${icon('right')}</span></div></a>`;
}
function xRowHTML(r) {
  const b = baseMeta(), isB = !b || r.id === b.id;
  return `<a class="xrow" href="${runLink(r.id)}"><span><b>${esc(r.title || r.id)}</b><small>${esc(FAM[r.family]?.[0] || r.family)} · ${esc(STAT[r.status]?.[0] || r.status)} · ${esc(fDate(r.built))}</small></span>
    <span class="xr-n"><span>PF ${fPF(sp(r, '2026').pf)} <span class="mut">/</span> ${fPF(sp(r, '2021-25').pf)}</span>${isB ? '<span class="dl">2026 / 2021-25</span>' : `<span>${dlt(sp(r, '2021-25').net, sp(b, '2021-25').net, DF.money, 'hi') || ''}</span>`}</span>${icon('right')}</a>`;
}
const cumPts = (days) => { let eq = 0; return days.map(d => { eq += d[1]; return { x: d[0], y: eq }; }); };
const fbWait = (t = 'Loading…') => `<div class="fbx"><div class="empty">${t}</div></div>`;
function constData() {
  return { baseline: baseId(), prev: prevLock()?.id || null, runs: RUNS_().map(r => { const a = sp(r, '2026'), z = sp(r, '2021-25');
    return { id: r.id, title: r.title, family: r.family, status: r.status, pf26: a.pf ?? null, pf21: z.pf ?? null, net26: a.net ?? null, net21: z.net ?? null,
      tpw26: a.tpw ?? null, tpw21: z.tpw ?? null, dd21: z.dd ?? null, p20_21: z.p20 ?? null, f20_21: z.f20 ?? null,
      pm26: a.per_month ?? null, pm21: z.per_month ?? null, p10_21: z.p10 ?? null, f10_21: z.f10 ?? null, dec10_21: z.dec10 ?? null }; }) };
}
// robust axis range: the bulk of the values (outliers sit on the edge, ringed) plus the reference
function rng2(vals, ref) {
  const v = vals.filter(ok).sort((a, b) => a - b); if (!v.length) return [0, 1];
  const q = (p) => v[Math.min(v.length - 1, Math.max(0, Math.round(p * (v.length - 1))))];
  let lo = Math.min(q(v.length > 20 ? .02 : 0), ref ?? Infinity), hi = Math.max(q(v.length > 20 ? .98 : 1), ref ?? -Infinity);
  const pd = (hi - lo) * .1 || .2; return [lo - pd, hi + pd];
}
function constFb(el, cd, onPick) {
  const runs = cd.runs.filter(r => ok(r.pf26) && ok(r.pf21)), b = cd.runs.find(r => r.id === cd.baseline);
  const [x0, x1] = rng2(runs.map(r => r.pf21), b?.pf21), [y0, y1] = rng2(runs.map(r => r.pf26), b?.pf26);
  scatter(el, runs.map(r => { const off = r.pf21 < x0 || r.pf21 > x1 || r.pf26 < y0 || r.pf26 > y1;
    return { x: r.pf21, y: r.pf26, r: Math.max(5, Math.min(13, 3 + (r.tpw21 || 0) * 2)), color: stColor(r.status), alpha: r.id === cd.baseline ? 1 : .85, top: r.id === cd.baseline || r.id === cd.prev,
      ring: r.id === cd.baseline ? '#ffffff' : off ? '#f2c35b' : null, label: r.id === cd.baseline ? 'live' : r.id === cd.prev ? 'previous lock' : '', ref: r,
      tip: `<b>${esc(r.title)}</b><span>PF 2026 ${fPF(r.pf26)} · 2021-25 ${fPF(r.pf21)}${off ? ' (off the chart, shown at the edge)' : ''}</span><span>net ${kusd(r.net26)} / ${kusd(r.net21)} · ${kusd(r.pm21)} a month (2021-25) · ${num(r.tpw21, 1)}/wk</span><span>${esc(STAT[r.status]?.[0] || r.status)} · tap to open</span>` }; }),
  { h: el.clientHeight, xmin: x0, xmax: x1, ymin: y0, ymax: y1, refX: b?.pf21, refY: b?.pf26, xlab: 'profit factor 2021-25 →', ylab: 'profit factor 2026 →', xfmt: (v) => v.toFixed(2), yfmt: (v) => v.toFixed(1), onPick,
    bands: b ? [{ x0: b.pf21, y0: b.pf26, color: '#7f8a52', label: 'better in both' }] : [], empty: 'No runs with numbers yet.' });
}
const pickRun = (run) => { if (run?.id) location.hash = '#/run/' + encodeURIComponent(run.id); };
const moreLink = (n, shown, st, what) => n > shown ? `<div class="more" style="margin:12px 0 2px"><button class="btn ghost" type="button" data-xst="${st}">See all ${n} ${what}${icon('right')}</button></div>` : '';

// ===================================================================== LAB: overview
// write-ups of the live strategy first (data.json docs.writeups: strategy lit | engine | archive, LIT pinned first)
const liveDocs = () => (D.docs?.writeups || []).filter(d => liveStrat() !== 'lit' || d.strategy === 'lit');
const oldDocs = () => liveStrat() !== 'lit' ? [] : (D.docs?.writeups || []).filter(d => d.strategy !== 'lit');
const oldRunsN = () => liveStrat() !== 'lit' ? 0 : ALLRUNS().filter(r => r.strategy !== 'lit').length;
VIEWS.lab = (el) => {
  const runs = RUNS_(), b = baseMeta(), W = liveDocs(), A = D.docs?.archive || [], lit = LITS();
  const n = (s) => runs.filter(r => r.status === s).length, others = runs.filter(r => !b || r.id !== b.id);
  const adopt = others.filter(r => r.status === 'adopt-candidate'), prom = others.filter(r => r.status === 'promising');
  const gap = (r) => Math.min((sp(r, '2026').net ?? -1e9) - (sp(b, '2026').net ?? 0), (sp(r, '2021-25').net ?? -1e9) - (sp(b, '2021-25').net ?? 0));
  const close = b ? others.filter(r => r.status !== 'adopt-candidate' && r.status !== 'promising').sort((x, y) => gap(y) - gap(x)).slice(0, 3) : [];
  const fams = Object.keys(FAM).filter(f => f !== 'baseline' && runs.some(r => r.family === f));
  const newest = [...runs].sort((x, y) => String(y.built).localeCompare(String(x.built))).slice(0, 6);
  const recRow = (r) => `<a class="rec" href="${runLink(r.id)}"><span class="doc-meta">${famChip(r.family)}${stChip(r.status)}</span><b>${esc(r.title)}</b>${r.verdict ? `<p>${esc(r.verdict)}</p>` : ''}
    <div class="chips">${chip(`<i>PF 26</i> ${fPF(sp(r, '2026').pf)}${dlt(sp(r, '2026').pf, sp(b, '2026').pf, DF.pf, 'hi')}`)}${chip(`<i>PF 21-25</i> ${fPF(sp(r, '2021-25').pf)}${dlt(sp(r, '2021-25').pf, sp(b, '2021-25').pf, DF.pf, 'hi')}`)}
      ${chip(`<i>$/mo 21-25</i> ${kusd(sp(r, '2021-25').per_month)}${dlt(sp(r, '2021-25').per_month, sp(b, '2021-25').per_month, DF.money, 'hi')}`)}${chip(`<i>decided 2 wk</i> ${pct(sp(r, '2021-25').dec10)}`)}${chip(`<i>/wk</i> ${num(sp(r, '2021-25').tpw, 1)}`)}</div>${rcHTML(r)}</a>`;
  const cd = constData();
  el.innerHTML = head(`Lab · research hub · ${esc(stratName())}`, lit ? `${esc(stratName())}: every backtest, stored with its data` : 'Every backtest, stored with its data',
      lit ? `${plural(runs.length, 'LIT run')} · ${plural(W.length, 'LIT write-up')}. Each run is LIT with one change, judged on 2026 (picked on Jan–Jun, checked on Jul–Oct); 2021-25 is a reference line. The previous strategy’s ${oldRunsN()} runs are in the Archive.`
        : `${plural(runs.length, 'run')} · ${plural(W.length, 'write-up')} · ${plural(A.length, 'archived report')}. Each run is the live strategy with one change, judged on 2026 and on 2021-25.`,
      `<button class="btn ghost" type="button" data-go="experiments">${icon('lab')}All experiments</button>`)
    + howto('lab', `<p>The Lab keeps every backtest the research agents run. Each one is the live strategy with <b>one</b> change, replayed on the same NQ futures data with the same costs, and scored the same way.</p>
      <ul><li><b>Constellation</b>: every run is a dot. Up = better profit factor in 2026, right = better in 2021-25. The dashed cross is the live strategy; the green corner is “better in both”. Bigger dot = more trades a week.</li>
      <li><b>Recommendations</b>: runs the research marked to adopt: they beat the live strategy in both periods (net and PF) and keep 2-4 trades a week. Money is shown as net $ and $ per month.</li>
      <li><b>Eval speed</b>: the owner wants an MFFU eval decided (passed or failed) within 2 weeks and no pass slower than 3 weeks, so every run shows how many evals were decided in 2 weeks.</li>
      <li><b>Latest findings</b>: the newest write-ups, in plain words.</li></ul>`)
    + ownerRules()
    + `<div class="stats">${statBox('Runs stored', runs.length, b ? 'including the live strategy' : 'no live baseline yet')}${statBox('Adopt candidates', n('adopt-candidate'), 'marked by the research', n('adopt-candidate') ? 'up' : '')}
      ${statBox('Promising', n('promising'), 'worth a closer look')}${statBox('Rejected', n('rejected'), 'did not hold up', n('rejected') ? 'dn' : '')}</div>
    <div class="card fx-card"><div class="card-h"><h3>Constellation · every run</h3><div>${fxSeg('lab-constellation')}</div></div>
      <p class="card-d">Up = better in 2026, right = better in 2021-25 (profit factor). The cross is the live strategy. Tap a dot to open that run.</p>
      ${fxBox('lab-constellation', 'constellation')}
      <div class="legend">${['baseline', 'adopt-candidate', 'promising', 'rejected', 'info'].map(s => `<span><i class="dot2" style="background:${stColor(s)}"></i>${STAT[s][0]}</span>`).join('')}</div></div>
    ${secH('Recommendations')}
    <div class="card">${adopt.length ? `<p class="lead" style="margin-bottom:6px"><b class="up">${plural(adopt.length, 'run is', 'runs are')} marked to adopt by the research.</b> Read the write-up and the numbers below before changing the bot; nothing changes on its own.</p>${adopt.slice(0, 4).map(recRow).join('')}${moreLink(adopt.length, 4, 'adopt-candidate', 'adopt candidates')}`
      : `<p class="lead"><b>Keep the live settings.</b> No experiment is marked to adopt yet: to qualify, a change has to beat the live strategy in 2026 and in 2021-25 and keep 2-4 trades a week.</p>`}
      ${prom.length ? `<div class="sec-h" style="margin:18px 0 4px"><span>Promising · worth a closer look</span><i></i></div>${prom.slice(0, 3).map(recRow).join('')}${moreLink(prom.length, 3, 'promising', 'promising runs')}` : ''}
      ${!adopt.length && !prom.length && close.length ? `<div class="sec-h" style="margin:18px 0 4px"><span>Closest calls</span><i></i></div>${close.map(xRowHTML).join('')}` : ''}
      ${!others.length ? `<p class="note">Experiments appear here as soon as the research agents store them.</p>` : ''}</div>
    ${secH('Latest findings', `<button class="chipbtn" type="button" data-go="writeups"><span>All write-ups</span>${icon('right')}</button>`)}
    ${W.length ? `<div class="dgrid">${W.slice(0, lit ? 5 : 3).map(docCard).join('')}</div>` : `<div class="card">${emptyBox('No write-ups yet.', 'Each experiment gets a write-up in plain words: the question, the numbers and the decision. Until then the archive holds the earlier research.', `<br><button class="btn" type="button" data-go="writeups">${icon('archive')}Open the archive</button>`)}</div>`}
    ${fams.length ? secH('By family') + `<div class="famgrid">${fams.map(f => { const rs = runs.filter(r => r.family === f), best = b ? [...rs].sort((x, y) => gap(y) - gap(x))[0] : rs[0];
      return `<button type="button" class="fam-t" data-fam="${f}" style="--c:${FAM[f][1]}"><b>${FAM[f][0]}</b><span>${plural(rs.length, 'run')} · ${rs.filter(r => r.status === 'rejected').length} rejected</span>${best ? `<em>${esc(best.title)}</em>` : ''}</button>`; }).join('')}</div>` : ''}
    ${secH('Newest runs')}
    <div class="card">${newest.length ? newest.map(xRowHTML).join('') : emptyBox('No runs yet.', '')}</div>
    ${oldRunsN() ? `${secH(esc(ARCH))}<a class="card doc" href="#/archive"><div class="find"><div class="doc-meta">${stChip('archive')}<span>${oldRunsN()} runs · ${oldDocs().length} write-ups</span></div>
      <h4>The previous strategy’s research</h4><p>Every experiment run on the Liquidity Engine before LIT went live, its write-ups, the old Monte Carlo and the cold-streak filter. Kept so it can come back.</p></div></a>` : ''}`;
  fxFill('lab-constellation', 'constellation', cd, { onPick: pickRun }, (fb) => constFb(fb, cd, pickRun));
  $$('.fam-t').forEach(t => t.onclick = () => { XS.fam = t.dataset.fam; XS.st = 'all'; XS.q = ''; XS.shown = 24; location.hash = '#/experiments'; });
  $$('[data-xst]').forEach(t => t.onclick = () => { XS.st = t.dataset.xst; XS.fam = 'all'; XS.q = ''; XS.shown = 24; location.hash = '#/experiments'; });
};

// ===================================================================== LAB: experiments (the run library)
const XS = { q: '', fam: 'all', st: 'all', sort: store.get('xSort', 'new'), shown: 24 };
function xRows(all = false) {
  const q = all ? '' : XS.q, b = baseId();
  let rows = RUNS_().filter(r => all || ((XS.fam === 'all' || r.family === XS.fam) && (XS.st === 'all' || r.status === XS.st)));
  if (q) rows = rows.filter(r => [r.id, r.title, r.family, r.status, r.question, r.verdict, ...(r.tags || []), JSON.stringify(r.params || {}), JSON.stringify(r.sizing || {})].join(' ').toLowerCase().includes(q));
  const v = (r, s, k, d) => sp(r, s)[k] ?? d;
  const S = { new: (x, y) => String(y.built).localeCompare(String(x.built)), pf26: (x, y) => v(y, '2026', 'pf', -1) - v(x, '2026', 'pf', -1), pf21: (x, y) => v(y, '2021-25', 'pf', -1) - v(x, '2021-25', 'pf', -1),
    net26: (x, y) => v(y, '2026', 'net', -1e9) - v(x, '2026', 'net', -1e9), net21: (x, y) => v(y, '2021-25', 'net', -1e9) - v(x, '2021-25', 'net', -1e9),
    p20: (x, y) => v(y, '2021-25', 'p20', -1) - v(x, '2021-25', 'p20', -1), dd21: (x, y) => v(y, '2021-25', 'dd', -1e9) - v(x, '2021-25', 'dd', -1e9),
    tpw: (x, y) => v(y, '2021-25', 'tpw', -1) - v(x, '2021-25', 'tpw', -1), title: (x, y) => String(x.title).localeCompare(String(y.title)),
    pm21: (x, y) => v(y, '2021-25', 'per_month', -1e9) - v(x, '2021-25', 'per_month', -1e9), dec10: (x, y) => v(y, '2021-25', 'dec10', -1) - v(x, '2021-25', 'dec10', -1),
    p10: (x, y) => v(y, '2021-25', 'p10', -1) - v(x, '2021-25', 'p10', -1), slow: (x, y) => v(x, '2021-25', 'slow_pass', 1e9) - v(y, '2021-25', 'slow_pass', 1e9) };
  rows = [...rows].sort(S[XS.sort] || S.new);
  const pv = prevLock()?.id, pi = rows.findIndex(r => r.id === pv); if (pi > 0) rows.unshift(rows.splice(pi, 1)[0]);   // then the previous lock, as a comparison
  const bi = rows.findIndex(r => r.id === b); if (bi > 0) rows.unshift(rows.splice(bi, 1)[0]);     // the live strategy always leads
  return rows;
}
VIEWS.experiments = (el) => {
  const runs = RUNS_(), rows = xRows(), fc = (f) => runs.filter(r => r.family === f).length;
  const filtered = XS.fam !== 'all' || XS.st !== 'all' || XS.q;
  const arch = archived(), lit = LITS(), cmpArg = arch ? [prevLock()?.id, baseId()].filter(Boolean).join(',') : '';
  el.innerHTML = head(arch ? 'Archive · Liquidity Engine experiments' : `Lab · ${esc(stratName())} experiments`, arch ? `${plural(runs.length, 'backtest')} of the previous strategy` : lit ? `${plural(runs.length, 'LIT backtest')}, judged on 2026` : `${plural(runs.length, 'backtest')}, judged on 2026 and 2021-25`,
      arch ? 'Each run is the Liquidity Engine (the strategy before LIT) with one change, judged on 2026 and 2021-25 against its own lock. Kept as the archive; none of them is live.'
        : 'Each run is the live strategy with one change, replayed on the same NQ futures data with the same costs. The small numbers are the change against the live strategy.',
      (runs.length > 1 ? `<button class="btn ghost" type="button" data-go="compare"${cmpArg ? ` data-arg="${esc(cmpArg)}"` : ''}>${icon('compare')}Compare runs</button>` : '')
      + (arch ? `<button class="btn ghost" type="button" data-go="archive">${icon('archive')}Archive</button>` : oldRunsN() ? `<button class="btn ghost" type="button" data-go="experiments" data-arg="archive">${icon('archive')}Previous strategy’s runs</button>` : ''))
    + (arch ? `<div class="ownr">${icon('archive')}<span><b>${esc(ARCH)}.</b> The live strategy is ${esc(stratName())}; its runs are under Lab → Experiments.</span></div>` : '')
    + howto('experiments', `<p>Each card is one backtest, stored with all its trades and days.</p>
      <ul><li>The two columns are <b>2026</b> (this year) and <b>2021-25</b> (the five years before it). A change has to work in both.</li>
      <li>The small number under each value is the change against the live strategy: <b class="up">green</b> is better (more profit, less drawdown, higher pass rate), <b class="dn">red</b> is worse.</li>
      <li>Money is net $ after costs and $ per month. <b>Eval pass / fail · 2 wk</b> = share of MFFU evals that passed / failed within 2 weeks; <b>Decided</b> = passed or failed in that time (the owner wants evals decided within 2 weeks).</li>
      <li>The three pills are the adoption rule: beat the live strategy in 2026, beat it in 2021-25 (net profit and profit factor), and trade 2-4 times a week.</li>
      <li>The status (adopt candidate, promising, rejected, info) is the research agent’s call after reading all the numbers.</li></ul><p>Tap a card for every trade, every month and the equity curve.</p>`)
    + ownerRules()
    + `<div class="toolbar" style="margin-top:0"><label class="field">${icon('search')}<input class="inp" id="xQ" placeholder="Search title, question, setting…" value="${esc(XS.q)}" autocomplete="off" enterkeyhint="search"></label><span id="xSt"></span><span id="xSort"></span></div>
    <div class="chiprow" id="xFam">${[['all', 'All families', runs.length, 'var(--accent)'], ...Object.keys(FAM).filter(f => fc(f)).map(f => [f, FAM[f][0], fc(f), FAM[f][1]])]
      .map(([v, l, c, col]) => `<button type="button" data-v="${v}" class="${XS.fam === v ? 'on' : ''}" style="--c:${col}"><span class="d"></span>${esc(l)}<i>${c}</i></button>`).join('')}</div>
    <div class="small mut" style="margin:0 2px 12px">${rows.length} of ${plural(runs.length, 'run')}${filtered ? ` · <button type="button" class="linkbtn" id="xClr">clear filters</button>` : ''}</div>
    ${rows.length ? `<div class="xgrid">${rows.slice(0, XS.shown).map(xCard).join('')}</div>` : `<div class="card">${emptyBox(runs.length ? 'No run matches.' : 'No runs yet.', runs.length ? 'Clear the search or pick another family.' : 'Backtests appear here as the research agents store them.')}</div>`}
    ${rows.length > XS.shown ? `<div class="more"><button class="btn ghost" type="button" id="xMore">Show ${Math.min(24, rows.length - XS.shown)} more</button></div>` : ''}`;
  dropdown($('#xSt'), [['all', 'All statuses'], ...Object.keys(STAT).filter(s => runs.some(r => r.status === s)).map(s => [s, STAT[s][0], String(runs.filter(r => r.status === s).length)])], XS.st, (v) => { XS.st = v; XS.shown = 24; render(true); });
  dropdown($('#xSort'), [['new', 'Newest first'], ['pf26', 'Profit factor 2026'], ['pf21', 'Profit factor 2021-25'], ['net26', 'Net 2026'], ['net21', 'Net 2021-25'], ['pm21', '$ a month (2021-25)'],
    ['dec10', 'Evals decided in 2 wk (2021-25)'], ['p10', 'Eval pass in 2 wk (2021-25)'], ['slow', 'Fewest slow passes (2021-25)'], ['p20', 'Eval pass 1 mo (2021-25)'], ['dd21', 'Smallest drawdown (2021-25)'], ['tpw', 'Trades a week'], ['title', 'A to Z']],
    XS.sort, (v) => { XS.sort = v; store.set('xSort', v); render(true); });
  $('#xFam').onclick = (e) => { const b = e.target.closest('button[data-v]'); if (!b) return; XS.fam = b.dataset.v; XS.shown = 24; render(true); };
  $('#xClr')?.addEventListener('click', () => { XS.fam = 'all'; XS.st = 'all'; XS.q = ''; XS.shown = 24; render(true); });
  $('#xMore')?.addEventListener('click', () => { XS.shown += 24; render(true); });
  let qt; $('#xQ').oninput = (e) => { clearTimeout(qt); qt = setTimeout(() => { XS.q = e.target.value.trim().toLowerCase(); XS.shown = 24; render(true); const q = $('#xQ'); q.focus(); q.setSelectionRange(q.value.length, q.value.length); }, 250); };
};

// ===================================================================== LAB: one run
const humanKey = (k) => String(k).replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase());
// cold-streak filter in either shape: live_model.json {lookback, min_sum_r, cold_mode, cold_size} or a run's {lookback, thr, size}
const coldText = (v) => { if (!v) return 'off'; if (typeof v !== 'object') return esc(v);
  const size = v.size ?? v.cold_size ?? (v.cold_mode === 'skip' ? 0 : v.cold_mode === 'half' ? 0.5 : null), thr = v.thr ?? v.min_sum_r ?? 0;
  return `${sizeWord(size)} size when the last ${v.lookback ?? 15} sum to ${num(thr, 1)}R or less`; };
const objText = (v) => v && typeof v === 'object' ? Object.entries(v).map(([k, x]) => `${humanKey(k).toLowerCase()} ${typeof x === 'number' ? num(x, Number.isInteger(x) ? 0 : 2) : esc(x)}`).join(' · ') : esc(v);
const PARAM = {
  risk_usd: ['Risk per trade', (v) => usd(v)], risk_ref_stop: ['Full risk up to a stop of', (v) => v ? num(v, 0) + ' pts' : 'off (same $ at any stop)'], max_trades_day: ['Most trades a day', (v) => esc(v)],
  be_at_r: ['Breakeven at', (v) => v ? num(v, 2) + 'R' : 'off'], time_stop_min: ['Time stop', (v) => v ? v + ' min' : 'off'], min_rr: ['Smallest reward taken', (v) => num(v, 2) + 'R'],
  max_rr: ['Bank the profit at', (v) => num(v, 1) + 'R'], use_fallback: ['Trade without a major pool', (v) => v ? 'yes' : 'no'], fallback_rr: ['Fallback target', (v) => num(v, 1) + 'R'],
  target_mode: ['Target', (v) => esc(v)], stop_mode: ['Stop beyond', (v) => v === 'swing' ? 'the sweep extreme' : esc(v)], stop_buffer_mult: ['Stop buffer', (v) => '×' + num(v, 2)],
  fixed_stop_pts: ['Fixed stop', (v) => v ? num(v, 1) + ' pts' : 'off (structural)'], trail_mode: ['Trailing stop', (v) => esc(v)], trail_start_r: ['Trail starts at', (v) => num(v, 1) + 'R'],
  trail_r: ['Trail distance', (v) => num(v, 1) + 'R'], counter_rr_cap: ['Target cap on counter-trend trades', (v) => v ? num(v, 1) + 'R' : 'off'],
  w_pdc: ['Bias weight: yesterday’s close', (v) => esc(v)], w_pwmid: ['Bias weight: last week’s midpoint', (v) => esc(v)], day_range_max: ['Day-range filter', (v) => v ? num(v, 1) : 'off'],
  regime_er10_max: ['Trending-day threshold (10-day efficiency)', (v) => v ? num(v, 2) : 'off'], regime_mode: ['Trending-day rule', (v) => esc(v)], vix_max: ['Skip when VIX is above', (v) => v ? num(v, 0) : 'off'],
  news_flatten_min: ['Close before news', (v) => v ? v + ' min' : 'off'], time_stop_r_sim: ['Time stop needs', (v) => num(v, 2) + 'R'], stop_buf_atr: ['Stop buffer', (v) => v ? num(v, 2) + ' × ATR' : 'off'],
  spec: ['Stop limits', objText], target_front_ticks: ['Exit in front of the pool', (v) => v + ' ticks'], touch_ticks: ['Target needs a trade-through of', (v) => v + ' ticks'],
  memory_seed: ['Trade memory', (v) => v ? 'on' : 'off'], exit_learn: ['Exit learner', (v) => v ? 'on' : 'off'], partial_pct: ['Partial exit', (v) => v ? Math.round(v * 100) + '%' : 'off'], partial_r: ['Partial at', (v) => num(v, 1) + 'R'],
  exit_rules: ['Exit signals acted on', (v) => esc(v || 'none')], exit_giveback_r: ['Giveback exit after', (v) => num(v, 2) + 'R'], dd_aware: ['Drawdown-aware size', (v) => v ? 'on' : 'off'],
  grade_sizing: ['Size by grade', (v) => v ? 'on' : 'off'], conviction_step: ['Conviction sizing', (v) => v ? '+' + Math.round(v * 100) + '% a step' : 'off'], use_cisd: ['CISD trigger', (v) => v ? 'on' : 'off'],
  arm_minor: ['Minor sweeps arm setups', (v) => v ? 'yes' : 'no'], daily_max_loss: ['Daily stop', (v) => usd(v)], stop_after_win: ['Stop after a win', (v) => v ? 'yes' : 'no'],
  lock_at_r: ['Lock profit from', (v) => v ? num(v, 1) + 'R' : 'off'], lock_r: ['Locked profit', (v) => num(v, 2) + 'R'], max_micros: ['Most micros', (v) => esc(v)],
  skip_london: ['Skip London high/low raids', (v) => v ? 'yes' : 'no'], ifvg_fail_exit: ['Exit when the IFVG fails', (v) => v ? 'yes' : 'no'], trend_model: ['Trend-day continuation setups', (v) => v ? 'on' : 'off'],
  be_at_r_trending: ['Breakeven on trending days', (v) => v ? num(v, 2) + 'R' : 'off'], max_rr_trending: ['Target cap on trending days', (v) => v ? num(v, 1) + 'R' : 'off'],
  arm_start: ['Sweeps count from', (v) => ok(v) ? `${String(Math.floor(v / 60)).padStart(2, '0')}:${String(v % 60).padStart(2, '0')} ET` : esc(v)], arm_expiry_min: ['Setup expires after', (v) => v + ' min'],
  entry_windows: ['Entry windows', (v) => Array.isArray(v) ? v.map(w => w.map(m => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`).join('–')).join(', ') + ' ET' : esc(JSON.stringify(v))] };
const SIZING = {
  cold: ['Cold-streak filter', coldText], hot: ['Hot-streak size', (v) => v && typeof v === 'object' ? `×${num(v.mult ?? 1, 2)} when the last ${v.lookback ?? 15} sum to +${num(v.thr ?? 0, 0)}R or more` : esc(v)],
  late_mult: ['Late entries (15-minute structure already turned)', (v) => `${sizeWord(v)} size`], pre: ['Size rule', (v) => esc(v)], mult_usd: ['Risk rule', (v) => esc(v)],
  trend_mult: ['Size on trending days', (v) => '×' + num(v, 2) + (v >= 1 ? ' (full)' : '')], ref: ['Full risk up to a stop of', (v) => v ? num(v, 0) + ' pts' : 'off (same $ at any stop)'],
  risk_usd: ['Risk per trade', (v) => usd(v)], mult: ['Size multiplier', (v) => '×' + num(v, 2)], rule: ['Sizing rule', (v) => esc(v)] };
const HIDE_KEYS = new Set(['pre_key']);            // internal keys of a sizing rule, not settings
const anyVal = (v) => v == null ? 'off' : v === true ? 'on' : v === false ? 'off' : typeof v === 'number' ? num(v, Number.isInteger(v) ? 0 : 2) : typeof v === 'object' ? `<span class="mono">${esc(JSON.stringify(v))}</span>` : esc(v);
function kvList(obj, map, liveOf) {
  return Object.entries(obj || {}).map(([k, v]) => { const m = map[k], f = m ? m[1] : anyVal, lv = liveOf ? liveOf(k) : undefined;
    return `<div><span style="display:flex;flex-direction:column;gap:2px;min-width:0"><b>${esc(m ? m[0] : humanKey(k))}</b><span class="pk">${esc(k)}</span></span>
      <span style="display:flex;flex-direction:column;gap:2px;align-items:flex-end"><span class="pv">${f(v)}</span>${lv !== undefined ? `<span class="pl">live: ${lv == null ? 'off' : f(lv)}</span>` : ''}</span></div>`; }).join('');
}
// r = the run file (it carries live_params / live_equity_filter: the live settings the run was built on)
function changesHTML(r) {
  const b = baseMeta(), isB = !b || r.id === b.id, ps = r.params || {};
  // the settings a run was built on: LIT runs = the live LIT run's params; the engine's = live_params stored with the run
  const lp = LITS() ? (b?.params || {}) : (r.live_params || D.strategy?.params || {}), lef = LITS() ? null : (r.live_equity_filter ?? D.strategy?.equity_filter ?? null);
  const sz = Object.fromEntries(Object.entries(r.sizing || {}).filter(([k]) => !HIDE_KEYS.has(k)));
  if (isB && archived()) return `<p class="lead">Nothing: this is the <b>previous strategy’s lock</b> (Liquidity Engine, 2026-10-17, <span class="mono">live_model_engine.json</span>), the reference of every archived engine experiment.</p>
    <details class="howto" style="margin:12px 0 0"><summary>${icon('rules')}<span>Its settings</span>${icon('down', 'chev')}</summary><div class="plist" style="padding:0 14px 6px">${kvList(lp, PARAM)}${kvList({ cold: lef }, SIZING)}</div></details>`;
  if (isB && LITS()) return `<p class="lead">Nothing: this is the live strategy the bot trades today (${esc(stratName())}), as locked in <span class="mono">live_model.json</span>.</p>
    <details class="howto" style="margin:12px 0 0"><summary>${icon('rules')}<span>Its settings</span>${icon('down', 'chev')}</summary><div class="plist" style="padding:0 14px 6px">${kvList(ps, PARAM)}</div></details>`;
  if (isB) return `<p class="lead">Nothing: this is the live strategy the bot trades today, as locked in <span class="mono">live_model.json</span>.</p>
    <details class="howto" style="margin:12px 0 0"><summary>${icon('rules')}<span>Live settings</span>${icon('down', 'chev')}</summary><div class="plist" style="padding:0 14px 6px">${kvList(lp, PARAM)}${kvList({ cold: lef }, SIZING)}</div></details>`;
  if (r.id === prevLock()?.id) return `<p class="lead">This is the <b>previous lock</b>, kept as a comparison: the settings the bot traded before the current version.</p>
    <details class="howto" style="margin:12px 0 0"><summary>${icon('rules')}<span>Its settings</span>${icon('down', 'chev')}</summary><div class="plist" style="padding:0 14px 6px">${kvList(lp, PARAM)}${kvList({ cold: lef }, SIZING)}</div></details>`;
  const liveP = (k) => k in lp ? lp[k] : undefined, liveS = (k) => k === 'cold' ? lef : k === 'ref' ? (lp.risk_ref_stop ?? null) : k === 'risk_usd' ? lp.risk_usd : undefined;
  const rows = kvList(ps, PARAM, liveP) + kvList(sz, SIZING, liveS);
  const tag = (r.tags || []).includes('sizerule') ? 'a size rule on top of the live settings (it sizes some trades up or down; every trade is still taken)' : '';
  return rows ? `<div class="plist">${rows}</div>` : `<p class="lead">${tag ? `This run tests ${tag}.` : 'No setting changed: the run tests the live settings themselves.'} The question and the verdict above say what was tried.</p>`;
}
function yearsHTML(run, base) {
  const Y = run.years || {}, B = base?.years || {}, ys = Object.keys(Y).sort();
  if (!ys.length) return emptyBox('No yearly numbers in this run.', '');

  return `<div class="tw"><table class="ht"><tr><th>Year</th><th class="c">Trades</th><th class="c hide-sm">Win</th><th class="c">PF</th><th class="c">Net</th><th class="c">/month</th>${base ? '<th class="c">vs live</th>' : ''}</tr>
    ${ys.map(y => { const a = Y[y] || {}, b = B[y]; return `<tr><td class="mono"><b>${y}</b></td><td class="v">${a.n ?? '—'}</td><td class="v hide-sm">${pct(a.win)}</td><td class="v ${(a.pf ?? 0) >= 1 ? 'up' : 'dn'}">${fPF(a.pf)}</td>
      <td class="v ${cls(a.net)}">${kusd(a.net)}</td><td class="v ${cls(a.net)}">${kusd(perMonth(a.net, y + '-01-01', y + '-12-31', run.days))}</td>${base ? `<td class="v">${b ? dlt(a.net, b.net, DF.money, 'hi', '±0') || '—' : '—'}</td>` : ''}</tr>`; }).join('')}</table></div>`;
}
function runTradeRow(t, i) {
  const be = Math.abs(t.r) < .05, L = t.dir === 1;
  return `<button type="button" class="trade ${t.pnl > 0 ? 'win' : be ? 'be' : 'loss'}" data-i="${i}">
    <span class="side-i ${L ? 'L' : 'S'}">${icon(L ? 'long' : 'short')}</span>
    <span class="tmain"><span class="ttop"><b>${esc(t.day)}</b><span class="mut">${t.entry_t ? et(t.entry_t).hm + ' ET' : ''}</span><span class="sidetxt ${L ? 'up' : 'dn'}">${L ? 'LONG' : 'SHORT'}</span>${t.half ? chip('half size', 'warn') : ''}${t.kind ? chip(esc(t.kind)) : ''}</span>
      <span class="chips">${chip(`<i>stop</i> ${num(t.risk_pts, 1)} pts`)}${chip(`<i>micros</i> ${t.qty ?? '—'}`)}${t.trigger ? chip(esc(t.trigger)) : ''}${t.exit ? chip(esc(t.exit)) : ''}${tcBtn(tradeAt(t.entry_t))}</span></span>
    <span class="tres"><b class="${cls(t.r)}">${fR(t.r)}</b><span class="${cls(t.pnl)}">${susd(t.pnl)}</span></span></button>`;
}
// the live replay trade that entered at entry_t (a run trade's full report and chart)
let _tbt = null, _tbd = null;
function tradeAt(ts) { if (_tbd !== D) { _tbd = D; _tbt = new Map((D?.trades || []).map(x => [x.entry_t, x])); } return ts ? _tbt.get(ts) : null; }
function openRunTrade(run, t) {
  const main = tradeAt(t.entry_t), hasRp = (D.replays?.sessions || []).some(s => s.entry_t === t.entry_t), L = t.dir === 1;
  const w = sheet(`<span class="side-i ${L ? 'L' : 'S'}">${icon(L ? 'long' : 'short')}</span>
      <div><div class="eyebrow">${esc(t.day)}${t.entry_t ? ' · ' + et(t.entry_t).hm + ' ET' : ''} · ${esc(run.title || run.id)}</div><h3>${L ? 'LONG' : 'SHORT'} · ${esc(t.trigger || '')} · ${esc(t.exit || '')}</h3></div>
      <div class="sh-res"><b class="${cls(t.r)}">${fR(t.r)}</b><span class="${cls(t.pnl)}">${susd(t.pnl)}</span></div>`,
    `${main?.chart ? '<div class="tcbox" id="shTC"></div>' : ''}<div class="nums">${nbox('Stop', num(t.risk_pts, 2) + ' pts')}${nbox('Micros', t.qty ?? '—')}${nbox('$ risk', usd(t.risk_usd))}${nbox('Size', t.half ? '<span class="wn">half</span>' : ok(t.mult) && t.mult !== 1 ? '×' + num(t.mult, 2) : 'full')}
      ${nbox('Best point', fR(t.mfe))}${nbox('Worst point', ok(t.mae) ? fR(-t.mae) : '—')}${nbox('Held', ok(t.bars_held) ? t.bars_held * 5 + ' min' : '—')}${nbox('Regime', esc(t.regime || '—'))}
      ${t.exit_t ? nbox('Exit time', et(t.exit_t).hm + ' ET') : ''}${t.kind ? nbox('Loss type', esc(t.kind)) : ''}</div>
    <div class="note">Stored runs keep the key numbers of every trade. ${main ? 'This trade is also in the live replay: its full report has the plan, the reasons and the lessons.' : 'Written reports exist for the live strategy’s replay trades.'}</div>`,
    `${main ? `<button class="btn ${hasRp ? 'ghost' : 'primary'}" type="button" id="shFull">${icon('doc')}Full report</button>` : ''}${hasRp ? `<button class="btn primary" type="button" id="shRp">${icon('replay')}Replay</button>` : ''}`, 'Run trade');
  w.querySelector('#shFull')?.addEventListener('click', () => openSheet(main));
  w.querySelector('#shRp')?.addEventListener('click', () => { closeSheet(); location.hash = '#/replays/' + t.entry_t; });
  if (main?.chart) tcMount(w.querySelector('#shTC'), main);
}
const RS = { id: null, tf: 'all', y: 'all', sort: 'new', shown: 40, heat: 'run', eq: 'all' };
VIEWS.run = (el) => {
  const r = runMeta(ARG), b = baseMeta();
  if (!r) { el.innerHTML = head('Lab · experiment', 'Run not found', '') + `<div class="card">${emptyBox(`No run “${esc(ARG || '')}” in this build.`, 'It may have been renamed. The list has every stored run.', `<br><button class="btn" type="button" data-go="experiments">${icon('lab')}All experiments</button>`)}</div>`; return; }
  if (RS.id !== r.id) Object.assign(RS, { id: r.id, tf: 'all', y: 'all', sort: 'new', shown: 40 });
  const isB = !b || r.id === b.id;
  const tone = { 'adopt-candidate': 'var(--good)', promising: 'var(--accent-2)', rejected: 'var(--bad)', baseline: 'var(--accent)' }[r.status] || 'var(--muted)';
  el.innerHTML = head(`${archived() ? 'Archive · Liquidity Engine experiment' : `Lab · ${esc(r.strategy === 'lit' ? 'LIT' : stratName())} experiment`} · ${esc(FAM[r.family]?.[0] || r.family)}`, esc(r.title || r.id), r.question ? esc(r.question) : '',
      `${isB ? stChip('baseline') : famChip(r.family) + stChip(r.status)}<span class="hint">${icon('clock')}${esc(r.built || '')}</span>`)
    + howto('run', `<ul><li><b>Verdict</b>: the research agent’s conclusion. The pills show the adoption rule: beat the live strategy in 2026 and in 2021-25 (net profit and profit factor) with 2-4 trades a week.</li>
      <li><b>What this run changes</b>: the one setting that differs from the live bot (with the live value under it).</li>
      <li><b>Headline numbers</b>: every score in 2026, 2021-25 and all years: money (net $ and $ per month), frequency, risk and MFFU eval speed (decided within 2 weeks, passes slower than 3 weeks). The small number under each value is the change against the live strategy; green is better.</li>
      <li><b>Equity</b>: profit over time, this run against the live strategy. <b>Month by month</b>: green months made money, red lost; “vs live” colours the difference instead.</li>
      <li><b>Every trade</b>: tap one for its stop, size, best and worst point.</li></ul>`)
    + `<div class="card tone" style="--tc:${tone}"><div class="verdict-l"><span class="vi">${icon(isB ? 'flag' : r.status === 'rejected' ? 'close' : r.status === 'adopt-candidate' ? 'check' : 'info')}</span>
        <div style="min-width:0"><div class="eyebrow" style="color:${tone}">${isB ? 'The reference' : 'Verdict'}</div>${(r.verdict || '').length > 110 ? `<p class="vtext">${esc(r.verdict)}</p>` : `<h3>${esc(r.verdict || (isB ? 'The live strategy every experiment is judged against.' : 'No verdict written yet.'))}</h3>`}
        ${isB ? '' : rcHTML(r)}</div></div></div>
    <div class="grid g2 astart"><div class="card"><div class="card-h"><h3>What this run changes</h3><span class="meta">${isB ? 'the reference' : 'vs the live settings it was built on'}</span></div><div id="runChg">${skLines(4)}</div></div>
      <div class="card"><div class="card-h"><h3>Headline numbers</h3><span class="meta">${isB ? 'the live strategy' : 'small = change vs live'}</span></div>${headlineHTML(r, b)}</div></div>
    <div id="runBody">${skel(1, 'lg')}${skel(2)}</div>`;
  Promise.all([getRun(r.id), isB ? null : getRun(b.id).catch(() => null)])
    .then(still(([run, base]) => drawRunBody(run, base)))
    .catch(still((e) => { $('#runBody').innerHTML = `<div class="card">${failBox(e)}</div>`; }));
};
function drawRunBody(run, base) {
  const box = $('#runBody'); if (!box) return;
  const chg = $('#runChg'); if (chg) chg.innerHTML = changesHTML(run);
  const docs = docsForRun(run.id), cRun = base ? C_RUN : C_BASE;
  box.innerHTML = `
    <div class="card fx-card"><div class="card-h"><h3>Equity · ${base ? 'this run vs the live strategy' : 'the live strategy'}</h3><div>${segHTML('rsSpan', [['all', '5 years'], ['2026', '2026']], RS.eq, 'sm')}${fxSeg('run-ribbon')}</div></div>
      ${fxBox('run-ribbon', 'ribbon')}
      <div class="legend"><span><i style="background:${cRun}"></i>${esc(base ? 'This run' : 'Live strategy')}</span>${base ? `<span><i style="background:${C_BASE}"></i>Live strategy</span>` : ''}<span class="mut">cumulative net $, costs included</span></div></div>
    <div class="grid g2">
      <div class="card"><div class="card-h"><h3>Month by month</h3>${base ? segHTML('rsHeat', [['run', 'This run'], ['diff', 'vs live']], RS.heat, 'sm') : '<span class="meta">net $ each month</span>'}</div><div id="rsHeatC"></div></div>
      <div class="card"><div class="card-h"><h3>Year by year</h3><span class="meta">${base ? 'net $ change vs live in the last column' : 'net $ · PF · win rate'}</span></div>${yearsHTML(run, base)}</div></div>
    <div class="card" id="rsTr"></div>
    ${run.notes || docs.length ? `<div class="grid g2">${run.notes ? `<div class="card"><div class="card-h"><h3>Notes</h3></div><p class="lead">${esc(run.notes)}</p></div>` : ''}
      ${docs.length ? `<div class="card"><div class="card-h"><h3>Write-up</h3></div>${docs.map(d => `<a class="rec" href="${docLink(d.slug)}"><span class="doc-meta">${stChip(d.status)}<span>${esc(fDate(d.date))}</span></span><b>${esc(d.title)}</b>${d.summary ? `<p>${esc(d.summary)}</p>` : ''}</a>`).join('')}</div>` : ''}</div>` : ''}
    <div class="card"><div class="card-h"><h3>How this run was made</h3>${base ? `<button class="chipbtn" type="button" data-go="compare" data-arg="${esc(run.id + ',' + base.id)}">${icon('compare')}<span>Compare with live</span></button>` : ''}</div>
      <div class="kv one"><div><span>Data</span><b>${esc(run.data || '—')}</b></div><div><span>Method</span><b style="white-space:normal">${esc(run.method || '—')}</b></div>
      <div><span>Trades · sessions</span><b>${run.T.length} · ${run.days.length}</b></div><div><span>Stored</span><b>${esc(run.built || '—')} · ${esc(run.id)}</b></div></div></div>`;
  const drawEq = () => {
    const pick = (x) => (x.days || []).filter(d => RS.eq === 'all' || String(d[0]).startsWith('2026')).map(d => [d[0], d[1]]);
    const series = [{ label: base ? run.title || run.id : 'Live strategy', color: cRun, days: pick(run) }].concat(base ? [{ label: 'Live strategy', color: C_BASE, days: pick(base) }] : []);
    fxFill('run-ribbon', 'ribbon', { series }, {}, (fb) => multiLine(fb, series.map(s => ({ label: s.label, color: s.color, pts: cumPts(s.days) })), { h: fb.clientHeight }));
  };
  const drawHeat = () => heatmap($('#rsHeatC'), run.months || {}, { ref: base?.months, diff: !!base && RS.heat === 'diff' });
  drawEq(); drawHeat(); drawRunTrades(run);
  onSeg('rsSpan', (v) => { RS.eq = v; drawEq(); });
  onSeg('rsHeat', (v) => { RS.heat = v; drawHeat(); });
}
function drawRunTrades(run) {
  const box = $('#rsTr'); if (!box) return;
  const years = [...new Set(run.T.map(t => t.day.slice(0, 4)))].sort().reverse();
  let rows = run.T.filter(t => (RS.y === 'all' || t.day.startsWith(RS.y)) && (RS.tf === 'all' || (RS.tf === 'win' ? t.pnl > 0 : RS.tf === 'loss' ? t.pnl < 0 : !!t.half)));
  const key = { new: (a, b) => b.entry_t - a.entry_t, old: (a, b) => a.entry_t - b.entry_t, best: (a, b) => b.r - a.r, worst: (a, b) => a.r - b.r, wide: (a, b) => b.risk_pts - a.risk_pts }[RS.sort];
  rows = [...rows].sort(key);
  const net = rows.reduce((a, t) => a + t.pnl, 0);
  box.innerHTML = `<div class="card-h"><h3>Every trade · ${run.T.length}</h3><span class="meta">tap one for its numbers</span></div>
    <div class="toolbar" style="margin-top:0"><span id="rtY"></span>${segHTML('rtF', [['all', 'All'], ['win', 'Wins'], ['loss', 'Losses'], ['half', 'Half size']], RS.tf)}<span id="rtS"></span></div>
    <div class="small mut" style="margin:0 2px 10px">${plural(rows.length, 'trade')} shown · net <b class="${cls(net)}">${susd(net)}</b></div>
    <div class="tlist" id="rtL">${rows.slice(0, RS.shown).map(runTradeRow).join('') || emptyBox('No trades match.', '')}</div>
    ${rows.length > RS.shown ? `<div class="more"><button class="btn ghost" type="button" id="rtM">Show ${Math.min(40, rows.length - RS.shown)} more</button></div>` : ''}`;
  dropdown($('#rtY'), [['all', 'All years'], ...years.map(y => [y, y])], RS.y, (v) => { RS.y = v; RS.shown = 40; drawRunTrades(run); });
  dropdown($('#rtS'), [['new', 'Newest first'], ['old', 'Oldest first'], ['best', 'Best R'], ['worst', 'Worst R'], ['wide', 'Widest stop']], RS.sort, (v) => { RS.sort = v; drawRunTrades(run); });
  onSeg('rtF', (v) => { RS.tf = v; RS.shown = 40; drawRunTrades(run); });
  $('#rtM')?.addEventListener('click', () => { RS.shown += 40; drawRunTrades(run); });
  $('#rtL').onclick = (e) => { const b = e.target.closest('.trade[data-i]'); if (!b) return; const t = rows[+b.dataset.i], m = tradeAt(t.entry_t); if (e.target.closest('[data-chart]') && m) openChart(m); else openRunTrade(run, t); };
}

// ===================================================================== LAB: compare runs
function cmpTable(sel, per) {
  const rows = MET.filter(m => m[0] !== 'grp').map(([k, label, f, better]) => {
    const vals = sel.map(r => sp(r, per)[k]), nums = vals.map(v => k === 'b2b' ? b2bPass(v) : ok(v) ? +v : null), have = nums.filter(v => v != null);
    let best = -1;
    if (have.length > 1 && (better === 'hi' || better === 'lo' || better === 'b2b')) { const t = better === 'lo' ? Math.min(...have) : Math.max(...have); if (have.some(v => v !== t)) best = nums.indexOf(t); }
    return `<tr><td class="k">${label}</td>${vals.map((v, i) => `<td class="v ${i === best ? 'best' : ''} ${k === 'net' ? cls(v) : ''}">${f(v)}</td>`).join('')}</tr>`;
  });
  return `<div class="tw"><table class="ht cmp"><tr><th>Metric</th>${sel.map((r, k) => `<th class="c rn" style="color:${CMP_C[k]}"><span>${esc(r.title || r.id)}</span></th>`).join('')}</tr>${rows.join('')}</table></div>`;
}
VIEWS.compare = (el) => {
  const runs = RUNS_(), bid = baseId();
  if (runs.length < 2) { el.innerHTML = head('Lab · compare', 'Runs side by side', '') + `<div class="card">${emptyBox('Compare needs two stored runs.', 'Only the live strategy is stored so far.')}</div>`; return; }
  let ids = String(ARG || '').split(',').filter(id => runMeta(id));
  const other = (prevLock() || runs.find(r => r.id !== bid) || runs[1]).id;
  if (!ids.length) ids = [other, bid];
  if (ids.length === 1) ids.push(ids[0] === bid ? other : bid);
  ids = [...new Set(ids)].slice(0, 3);
  const sel = ids.map(runMeta), per = store.get('cmpPer', '2021-25');
  el.innerHTML = head('Lab · compare', 'Runs side by side', 'Pick two or three runs. The best value in each row gets a green dot.')
    + howto('compare', `<p>The table lines up the same numbers for each run in the period you pick (2026, 2021-25 or all years). The best value in each row is green with a dot. The equity chart overlays their profit over time.</p>`)
    + `<div class="toolbar" style="margin-top:0"><span id="cA"></span><span id="cB"></span><span id="cC"></span></div>
    <div class="card"><div class="card-h"><h3>Numbers</h3>${segHTML('cPer', SPANS, per, 'sm')}</div>${cmpTable(sel, per)}</div>
    <div class="card fx-card"><div class="card-h"><h3>Equity</h3><div>${fxSeg('cmp-ribbon')}</div></div>${fxBox('cmp-ribbon', 'ribbon')}
      <div class="legend">${sel.map((r, k) => `<span><i style="background:${CMP_C[k]}"></i>${esc(r.title || r.id)}</span>`).join('')}</div></div>`;
  const opts = runs.map(r => [r.id, r.title || r.id, r.id === bid ? 'live' : FAM[r.family]?.[0] || '']);
  const go = (k, v) => { const n = [...ids]; if (v === '-') n.splice(k, 1); else n[k] = v; location.hash = '#/compare/' + [...new Set(n)].map(encodeURIComponent).join(','); };
  dropdown($('#cA'), opts, ids[0], (v) => go(0, v)); dropdown($('#cB'), opts, ids[1], (v) => go(1, v));
  dropdown($('#cC'), [['-', 'No third run'], ...opts], ids[2] || '-', (v) => go(2, v));
  onSeg('cPer', (v) => { store.set('cmpPer', v); render(true); });
  const fb = $('#fx_cmp-ribbon .fx-fb'); if (fb) fb.innerHTML = fbWait('Loading the runs…');
  Promise.all(sel.map(r => getRun(r.id))).then(still((rs) => {
    const series = rs.map((x, k) => ({ label: x.title || x.id, color: CMP_C[k], days: (x.days || []).map(d => [d[0], d[1]]) }));
    fxFill('cmp-ribbon', 'ribbon', { series }, {}, (f) => multiLine(f, series.map(s => ({ label: s.label, color: s.color, pts: cumPts(s.days) })), { h: f.clientHeight }));
  })).catch(still((e) => { const f = $('#fx_cmp-ribbon .fx-fb'); if (f) f.innerHTML = failBox(e); }));
};

// ===================================================================== LAB: write-ups + the archive
const WS = { q: '', fam: 'all' };
const readMin = (d) => Math.max(1, Math.round((d.words || 0) / 220));
function archiveGroups() {
  const m = new Map();
  for (const d of D.docs?.archive || []) { if (!m.has(d.track)) m.set(d.track, []); m.get(d.track).push(d); }
  return [...m.entries()].map(([track, docs]) => ({ track, family: docs[0].family, date: docs.reduce((x, d) => (d.date || '') > x ? d.date : x, ''),
    docs: [...docs].sort((a, b) => (a.kind === 'tables') - (b.kind === 'tables') || String(b.date || '').localeCompare(String(a.date || ''))) }))
    .sort((a, b) => String(b.date).localeCompare(String(a.date)) || a.track.localeCompare(b.track));
}
const docOrder = () => [...liveDocs(), ...oldDocs(), ...archiveGroups().flatMap(g => g.docs)];
function docCard(d) {
  return `<a class="card doc" href="${docLink(d.slug)}"><div class="find"><div class="doc-meta">${famChip(d.family)}${stChip(d.status)}${d.date ? `<span>${esc(fDate(d.date))}</span>` : ''}<span>· ${readMin(d)} min read</span></div>
    <h4>${esc(d.title)}</h4>${d.summary ? `<p>${esc(d.summary)}</p>` : ''}${docRunChips(d)}</div></a>`;
}
const docRuns = (d) => [...new Set([...(d.runs || []), ...(d.runs_linked || [])])].filter(id => runMeta(id) && id !== baseId());
function docRunChips(d) {
  const ids = docRuns(d); if (!ids.length) return '';
  return `<div class="chips">${ids.slice(0, 3).map(id => chip(icon('lab') + esc(runMeta(id).title || id), 'wrap')).join('')}${ids.length > 3 ? chip(`+${ids.length - 3} more runs`) : ''}</div>`;
}
const arcRow = (d) => `<a class="arow" href="${docLink(d.slug)}"><span><b>${esc(d.title)}</b><small>${[d.date ? esc(fDate(d.date)) : '', d.kind === 'tables' ? 'tables' : readMin(d) + ' min read'].filter(Boolean).join(' · ')}${d.summary ? ' · ' + esc(d.summary) : ''}</small></span>${icon('right')}</a>`;
VIEWS.writeups = (el) => {
  const W = D.docs?.writeups || [], A = D.docs?.archive || [], q = WS.q, lit = liveStrat() === 'lit';
  const match = (d) => (WS.fam === 'all' || d.family === WS.fam) && (!q || [d.title, d.summary, d.track, d.family, d.status, ...(d.runs || [])].join(' ').toLowerCase().includes(q));
  const w = liveDocs().filter(match), wo = oldDocs().filter(match), groups = archiveGroups().map(g => ({ ...g, docs: g.docs.filter(match) })).filter(g => g.docs.length), nA = groups.reduce((a, g) => a + g.docs.length, 0);
  const fams = Object.keys(FAM).filter(f => [...W, ...A].some(d => d.family === f)), fc = (f) => [...W, ...A].filter(d => d.family === f).length;
  el.innerHTML = head('Lab · write-ups', 'Every finding, written up', `${plural(W.length, 'research write-up')} · ${plural(A.length, 'archived report')} from the earlier research`)
    + howto('writeups', `<p><b>Write-ups</b> explain each experiment in plain words: the question, what was tested, the numbers in both periods and the decision. Each links to the runs behind it.</p>
      <p>The <b>archive</b> holds the earlier research reports, grouped by topic. Code is left out of the public copies. Tap any item to read it.</p>`)
    + `<div class="toolbar" style="margin-top:0"><label class="field">${icon('search')}<input class="inp" id="wQ" placeholder="Search titles and summaries…" value="${esc(WS.q)}" autocomplete="off" enterkeyhint="search"></label></div>
    <div class="chiprow" id="wFam">${[['all', 'All topics', W.length + A.length, 'var(--accent)'], ...fams.map(f => [f, FAM[f][0], fc(f), FAM[f][1]])].map(([v, l, c, col]) => `<button type="button" data-v="${v}" class="${WS.fam === v ? 'on' : ''}" style="--c:${col}"><span class="d"></span>${esc(l)}<i>${c}</i></button>`).join('')}</div>
    ${secH(lit ? `${esc(stratName())} write-ups · the live strategy` : 'Research write-ups', `<em>${w.length}</em>`)}
    ${w.length ? `<div class="dgrid">${w.map(docCard).join('')}</div>` : `<div class="card">${emptyBox(W.length ? 'No write-up matches.' : 'No write-ups yet.', W.length ? 'Clear the search or pick another topic.' : 'The research agents publish one for each experiment: the question, the numbers and the decision.')}</div>`}
    ${lit ? `${secH(esc(ARCH) + ' · write-ups', `<em>${wo.length}</em>`)}<details class="agrp"${q || WS.fam !== 'all' ? ' open' : ''}><summary>${stChip('archive')}<b>The Liquidity Engine’s research (before LIT)</b><span class="small mut">${plural(wo.length, 'write-up')}</span>${icon('down', 'chev')}</summary>
      <div class="agrp-b">${wo.map(arcRow).join('') || emptyBox('No write-up matches.', '')}</div></details>` : ''}
    ${secH('Archive · earlier research', `<em>${nA}</em>`)}
    ${groups.length ? groups.map(g => `<details class="agrp"${q || WS.fam !== 'all' ? ' open' : ''}><summary>${famChip(g.family)}<b>${esc(g.track)}</b><span class="small mut">${plural(g.docs.length, 'report')}</span>${icon('down', 'chev')}</summary><div class="agrp-b">${g.docs.map(arcRow).join('')}</div></details>`).join('')
      : `<div class="card">${emptyBox('No archived report matches.', '')}</div>`}`;
  $('#wFam').onclick = (e) => { const b = e.target.closest('button[data-v]'); if (!b) return; WS.fam = b.dataset.v; render(true); };
  let qt; $('#wQ').oninput = (e) => { clearTimeout(qt); qt = setTimeout(() => { WS.q = e.target.value.trim().toLowerCase(); render(true); const x = $('#wQ'); x.focus(); x.setSelectionRange(x.value.length, x.value.length); }, 250); };
};
VIEWS.writeup = (el) => {
  const d = allDocs().find(x => x.slug === ARG);
  if (!d) { el.innerHTML = head('Lab · write-up', 'Not found', '') + `<div class="card">${emptyBox(`No write-up “${esc(ARG || '')}” in this build.`, '', `<br><button class="btn" type="button" data-go="writeups">${icon('doc')}All write-ups</button>`)}</div>`; return; }
  const isA = d.kind !== 'writeup', runs = docRuns(d).map(runMeta);
  el.innerHTML = `<div class="reader">${head(`${isA ? 'Archive · ' + esc(d.track || '') : 'Write-up · ' + esc(FAM[d.family]?.[0] || d.family)}${d.date ? ' · ' + esc(fDate(d.date)) : ''}`, esc(d.title), d.summary ? esc(d.summary) : '',
      `${stChip(d.status)}<span class="hint">${icon('clock')}${readMin(d)} min read</span>`)}
    ${runs.length ? secH(`The runs behind it`, `<em>${runs.length}</em>`) + (runs.length <= 2 ? `<div class="xgrid">${runs.map(xCard).join('')}</div>`
      : `<div class="card"><p class="card-d" style="margin:0 0 4px">Profit factor 2026 / 2021-25, and the 2021-25 net change against the live strategy.</p>${runs.slice(0, 6).map(xRowHTML).join('')}
        ${runs.length > 6 ? `<details class="more-runs"><summary class="linkbtn">Show all ${runs.length} runs</summary>${runs.slice(6).map(xRowHTML).join('')}</details>` : ''}</div>`) : ''}
    <div class="card"><div id="mdBody">${skLines(12)}</div><div class="doc-foot"><span>Source: <span class="mono">${esc(d.src || '')}</span></span><span>${num(d.words, 0)} words${isA ? ' · code blocks are left out of the public copy' : ''}</span></div></div></div>`;
  getDoc(d).then(still((txt) => {
    const r = md(txt, { dropTitle: true });
    const toc = r.toc.length >= 3 ? `<details class="toc"><summary>${icon('rules')}<span>Contents · ${plural(r.toc.length, 'section')}</span>${icon('down', 'chev')}</summary><div class="toc-b">${r.toc.map(([lv, t, id]) => `<button type="button" class="l${lv + 1}" data-to="${id}">${esc(t)}</button>`).join('')}</div></details>` : '';
    $('#mdBody').innerHTML = toc + `<article class="md">${r.html || '<p class="mut">This document is empty.</p>'}</article>`;
    $$('#mdBody .md-tw').forEach(t => { if (t.scrollWidth > t.clientWidth + 2) t.insertAdjacentHTML('afterend', '<div class="tw-hint">swipe the table sideways for more →</div>'); });
    $$('#mdBody [data-to]').forEach(b => { b.onclick = () => document.getElementById(b.dataset.to)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  })).catch(still((e) => { $('#mdBody').innerHTML = failBox(e); }));
};

// ===================================================================== LAB: losses (the live strategy's losing trades)
const LS2 = { kind: 'all' };
function drawdowns(days) {
  let eq = 0, pk = 0, pkD = days[0]?.[0] || '', cur = null; const out = [];
  for (const d of days) {
    eq += d[1];
    if (eq >= pk - 1e-9) { if (cur) { cur.rec = d[0]; out.push(cur); cur = null; } pk = eq; pkD = d[0]; }
    else { if (!cur) cur = { peak: pkD, trough: d[0], depth: eq - pk, n: 0, rec: null }; cur.n++; if (eq - pk < cur.depth) { cur.depth = eq - pk; cur.trough = d[0]; } }
  }
  if (cur) out.push(cur);
  return out.sort((a, b) => a.depth - b.depth);
}
const groupBy = (list, f) => { const m = new Map(); for (const x of list) { const k = f(x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); } return m; };
function lossFb(el, L, onPick) {
  const xmax = 3;
  scatter(el, L.map(t => ({ x: Math.min(xmax, Math.max(0, t.mfe ?? 0)), y: t.risk_pts, r: Math.max(2.5, Math.min(9, 2 + Math.sqrt(Math.abs(t.pnl)) / 3.2)), color: LOSS_K[t.kind][0], alpha: .7, ref: t,
    tip: `<b>${esc(t.day)} · ${t.dir === 1 ? 'LONG' : 'SHORT'}</b><span>${fR(t.r)} · ${susd(t.pnl)}</span><span>best point ${fR(t.mfe)} · stop ${num(t.risk_pts, 1)} pts</span><span>${esc(t.kind)} · tap for the trade</span>` })),
  { h: el.clientHeight, xmin: 0, xmax, ymin: 6, ymax: Math.max(64, ...L.map(t => (t.risk_pts || 0) + 4)), xlab: 'best point before it lost (R) →', ylab: 'stop size (pts) →', xfmt: (v) => v.toFixed(1) + 'R', yfmt: (v) => Math.round(v), onPick,
    bands: [{ x0: 0, x1: 0.3, color: '#ff5a7a', label: 'never worked' }, { x0: 1, x1: xmax, color: '#f2c35b', label: 'gave back' }, { x0: 0.3, x1: 1, y0: wideAt(), color: '#c9a06a', label: 'wide stop', at: 'bottom' }], empty: 'No losing trades.' });
}
VIEWS.losses = (el) => {
  const b = baseMeta();
  el.innerHTML = head(`Lab · loss lab · ${esc(stratName())}`, 'Why the bot loses, and how much', b ? `Every losing trade of the live strategy’s replay (run ${esc(b.id)}): ${plural(sp(b, 'all').n ?? 0, 'trade')} since 2021-11, costs included${LITS() ? '; LIT is judged on 2026, 2021-25 is on 5-minute bars (reference)' : ''}.` : '')
    + howto('losses', `<p>Every trade of the live strategy that lost money, sorted into four kinds:</p>
      <ul><li><b>Never worked</b>: it went against the entry almost at once (its best point was under +0.3R).</li><li><b>Gave back</b>: it was +1R or better, then ended below zero. With breakeven at 1R these are mostly scratches that only paid costs.</li>
      <li><b>Wide stop</b>: a stop of ${wideAt()}+ points (size was already small).</li><li><b>Normal</b>: some progress, then the stop or the end-of-day exit.</li></ul>
      <p>The cards show how many trades and how much money each kind cost; tap one to focus on it. <b>Streaks</b> are losses in a row. <b>Drawdowns</b> are drops from a high point of the account, how deep and how long until it was back.</p>`)
    + (b ? `<div id="lsBody">${skel(1)}${skel(1, 'lg')}${skel(2)}</div>` : `<div class="card">${emptyBox('No live-strategy run in this build yet.', 'The loss lab reads the stored live-strategy run (research/runs/baseline.json).')}</div>`);
  if (b) getRun(b.id).then(still(drawLosses)).catch(still((e) => { $('#lsBody').innerHTML = `<div class="card">${failBox(e)}</div>`; }));
};
function drawLosses(run) {
  const box = $('#lsBody'); if (!box) return;
  const T = run.T, L = T.filter(t => t.pnl < 0).map(t => ({ ...t, kind: lossKind(t) }));
  const lost = L.reduce((a, t) => a + t.pnl, 0), won = T.filter(t => t.pnl > 0).reduce((a, t) => a + t.pnl, 0);
  const worst = L.reduce((w, t) => !w || t.pnl < w.pnl ? t : w, null);
  const streaks = []; let cur = null;
  for (const t of T) { if (t.pnl < 0) { if (!cur) cur = { n: 0, pnl: 0, a: t.day, z: t.day }; cur.n++; cur.pnl += t.pnl; cur.z = t.day; } else if (cur) { streaks.push(cur); cur = null; } }
  if (cur) streaks.push(cur);
  streaks.sort((x, y) => y.n - x.n || x.pnl - y.pnl);
  const dds = drawdowns(run.days), kinds = Object.keys(LOSS_K).map(k => { const x = L.filter(t => t.kind === k); return { k, n: x.length, pnl: x.reduce((a, t) => a + t.pnl, 0) }; });
  const shown = LS2.kind === 'all' ? L : L.filter(t => t.kind === LS2.kind), big = [...shown].sort((a, c) => a.pnl - c.pnl).slice(0, 8);
  const byExit = [...groupBy(L, t => t.exit || '—').entries()].sort((a, c) => a[1].reduce((s, t) => s + t.pnl, 0) - c[1].reduce((s, t) => s + t.pnl, 0));
  const byYear = [...groupBy(T, t => t.day.slice(0, 4)).entries()].sort((a, c) => a[0].localeCompare(c[0]));
  const name = (k) => k[0].toUpperCase() + k.slice(1);
  box.innerHTML = `
    <div class="stats">${statBox('Losing trades', L.length, `${pct(L.length / Math.max(1, T.length) * 100)} of ${T.length} trades`)}${statBox('Money lost', kusd(lost), `winners made ${kusd(won)}`, 'dn')}
      ${statBox('Worst trade', worst ? susd(worst.pnl) : '—', worst ? `${esc(worst.day)} · ${fR(worst.r)}` : '', 'dn')}${statBox('Longest streak', streaks[0]?.n ?? 0, 'losses in a row')}</div>
    ${secH('Four kinds of loss', LS2.kind !== 'all' ? `<button class="chipbtn" type="button" id="lsAll"><span>Show all kinds</span></button>` : '')}
    <div class="lgrid" id="lsK">${kinds.map(x => `<button type="button" class="ltype ${LS2.kind === x.k ? 'on' : ''}" data-k="${x.k}" style="--c:${LOSS_K[x.k][0]}"><b>${name(x.k)}</b><p>${LOSS_K[x.k][1]}</p>
      <span class="ln">${x.n} <span>trades</span> ${kusd(x.pnl)} <span>lost</span></span><div class="minibar"><i style="width:${(lost ? x.pnl / lost * 100 : 0).toFixed(1)}%;background:${LOSS_K[x.k][0]}"></i></div></button>`).join('')}</div>
    <div class="card fx-card"><div class="card-h"><h3>Loss map · ${plural(shown.length, 'losing trade')}${LS2.kind !== 'all' ? ' · ' + esc(LS2.kind) : ''}</h3><div>${fxSeg('loss-map')}</div></div>
      <p class="card-d">Right = how far the trade got in our favour before it lost. Up = stop size. Bigger dot = more money lost. Tap a dot for the trade.</p>
      ${fxBox('loss-map', 'losses')}
      <div class="legend">${Object.keys(LOSS_K).map(k => `<span><i class="dot2" style="background:${LOSS_K[k][0]}"></i>${name(k)}</span>`).join('')}</div></div>
    <div class="grid g2">
      <div class="card"><div class="card-h"><h3>Biggest losses${LS2.kind !== 'all' ? ' · ' + esc(LS2.kind) : ''}</h3><span class="meta">tap one</span></div><div class="tlist" id="lsBig">${big.map(runTradeRow).join('') || emptyBox('None.', '')}</div></div>
      <div class="card"><div class="card-h"><h3>Losing streaks</h3><span class="meta">losses in a row, breakeven scratches included</span></div>
        ${streaks.slice(0, 6).map(s => `<div class="streak"><b>${s.n}</b><span><span>${esc(fDate(s.a))} → ${esc(fDate(s.z))}</span><small>${plural(s.n, 'loss', 'losses')} in a row</small></span><em>${kusd(s.pnl)}</em></div>`).join('') || emptyBox('No losing streaks.', '')}</div></div>
    <div class="card"><div class="card-h"><h3>Drawdowns</h3><span class="meta">how far the account fell below its high, day by day</span></div><div id="lsUw"></div>
      <div class="tw" style="margin-top:14px"><table class="ht"><tr><th>Depth</th><th>High</th><th>Low</th><th>Back</th><th class="c">Days</th></tr>
      ${dds.slice(0, 5).map(d => `<tr><td class="v dn" style="text-align:left">${usd(d.depth)}</td><td class="mono">${esc(String(d.peak).slice(2))}</td><td class="mono">${esc(String(d.trough).slice(2))}</td><td class="mono">${d.rec ? esc(String(d.rec).slice(2)) : '<span class="wn">not yet</span>'}</td><td class="v">${d.n}</td></tr>`).join('')}</table></div>
      <p class="card-d" style="margin:10px 0 0">High = the last high before the fall, Low = the bottom, Back = the day the account made a new high again, Days = trading sessions spent below the high.</p></div>
    <div class="grid g2">
      <div class="card"><div class="card-h"><h3>How the losses ended</h3><span class="meta">exit type</span></div><div class="tw"><table class="ht"><tr><th>Exit</th><th class="c">Losses</th><th class="c">Lost</th><th class="c">Avg R</th></tr>
        ${byExit.map(([k, x]) => `<tr><td class="k">${esc(k)}</td><td class="v">${x.length}</td><td class="v dn">${kusd(x.reduce((s, t) => s + t.pnl, 0))}</td><td class="v">${fR(x.reduce((s, t) => s + t.r, 0) / x.length)}</td></tr>`).join('')}</table></div></div>
      <div class="card"><div class="card-h"><h3>Losses by year</h3><span class="meta">share of trades that lost money</span></div><div class="tw"><table class="ht"><tr><th>Year</th><th class="c">Trades</th><th class="c">Lost</th><th class="c">Share</th><th class="c">$ lost</th></tr>
        ${byYear.map(([y, x]) => { const l = x.filter(t => t.pnl < 0); return `<tr><td class="mono"><b>${y}</b></td><td class="v">${x.length}</td><td class="v">${l.length}</td><td class="v">${pct(l.length / x.length * 100)}</td><td class="v dn">${kusd(l.reduce((s, t) => s + t.pnl, 0))}</td></tr>`; }).join('')}</table></div></div></div>`;
  let eq = 0, pk = 0;
  lineChart($('#lsUw'), run.days.map(d => { eq += d[1]; pk = Math.max(pk, eq); return { x: String(d[0]).slice(2), y: eq - pk, tip: `<b>${esc(d[0])}</b><span>${usd(eq - pk)} below the high</span>` }; }), { h: 170, color: 'var(--bad)' });
  const pick = (t) => { const x = t && (L.find(y => y.entry_t === t.entry_t) || t); if (x) openRunTrade(run, x); };
  const data = { trades: shown.map(t => ({ r: t.r, mfe: t.mfe, mae: t.mae, risk_pts: t.risk_pts, day: t.day, kind: t.kind, pnl: t.pnl, entry_t: t.entry_t, dir: t.dir, exit: t.exit })) };
  fxFill('loss-map', 'losses', data, { onPick: pick }, (fb) => lossFb(fb, shown, pick));
  const redraw = () => { FX?.detachAll(); drawLosses(run); };
  $('#lsK').onclick = (e) => { const c = e.target.closest('.ltype'); if (!c) return; LS2.kind = LS2.kind === c.dataset.k ? 'all' : c.dataset.k; redraw(); };
  $('#lsAll')?.addEventListener('click', () => { LS2.kind = 'all'; redraw(); });
  $('#lsBig').onclick = (e) => { const c = e.target.closest('.trade[data-i]'); if (!c) return; const t = big[+c.dataset.i], m = tradeAt(t.entry_t); if (e.target.closest('[data-chart]') && m) openChart(m); else openRunTrade(run, t); };
}

// ===================================================================== LAB: lessons (what the bot learned), variants, study
let LS = 'all';
VIEWS.learned = (el) => {
  const L = D.results?.lessons || {}, sm = L.summary || {}, f = L.factors || [];
  // money per factor is an estimate: average R x trades x the period's median $ risk (the export keeps R, not $, per factor)
  const b = baseMeta(), P = D.results?.periods || {}, md = D.results?.meta?.data || {};
  const risk21 = sp(b, '2021-25').risk ?? P['All years']?.median_risk_usd, risk26 = sp(b, '2026').risk ?? P['2026 YTD']?.median_risk_usd;
  const mo21 = tradeMonths('2021-01-01', '2025-12-31'), mo26 = tradeMonths('2026-01-01', '2026-12-31');
  const est = (r, n, risk, mo) => { if (!ok(r) || !ok(n) || !ok(risk)) return ''; const v = r * n * risk; return `<i class="${cls(v)}">≈ ${kusd(v)} · ${kusd(v / mo)} a month</i>`; };
  const kind = (v) => v.startsWith('better') ? 'good' : v.startsWith('worse') ? 'bad' : v.startsWith('not enough') ? 'na' : 'mixed';
  const cnt = (k) => f.filter(x => kind(x.verdict) === k).length, rows = f.filter(x => LS === 'all' || kind(x.verdict) === LS);
  el.innerHTML = head(`Lab · ${esc(stratName())} lessons · ${plural(f.length, 'factor')}`, 'What the bot learned', isLIT() ? 'Each factor of the LIT replay trades, 2026 next to 2021-25 (reference, 5-minute bars). Only a pattern that holds in both counts as a lesson; LIT itself is judged on 2026.' : 'Only a pattern that holds in both 2021-25 and 2026 counts as a lesson.')
    + howto('learned', `<p>${esc(sm.how_it_learns || 'Each factor is checked in two periods separately.')}</p>
      <ul><li><b>Lean in</b>: trades with this factor did better than average in both periods.</li><li><b>Avoid</b>: worse in both periods.</li>
      <li><b>Mixed</b>: better in one period, worse in the other, so it is not trusted.</li><li><b>Thin</b>: too few trades to say.</li></ul>
      <p>Avg R = the average result per trade in units of risk. The ≈ dollar figures are estimates: average R × trades × that period’s median $ at risk, then spread over its months.</p>`)
    + `<div class="stats">${statBox('Avg R 2021-25', fR(sm.baseline_avg_r?.['2021_25']), 'every trade', cR(sm.baseline_avg_r?.['2021_25']))}${statBox('Avg R 2026', fR(sm.baseline_avg_r?.['2026']), 'every trade', cR(sm.baseline_avg_r?.['2026']))}
      ${statBox('Wins hit target', pct(sm.wins?.hit_target_pct), `${sm.wins?.count ?? '—'} wins · avg ${fR(sm.wins?.avg_win_r)}`)}${statBox('Were +1R, then lost', pct(sm.losses?.were_plus_1R_then_lost_pct), `of ${sm.losses?.count ?? '—'} losses`, 'dn')}</div>
    <div class="toolbar">${segHTML('lS', [['all', `All ${f.length}`], ['good', `Lean in ${cnt('good')}`], ['bad', `Avoid ${cnt('bad')}`], ['mixed', `Mixed ${cnt('mixed')}`], ['na', `Thin ${cnt('na')}`]], LS)}</div>
    ${f.length ? `<div class="lessons">${rows.map(x => { const k = kind(x.verdict); return `<div class="lesson ${k}"><div class="eyebrow">${esc(x.factor)}</div><b>${esc(x.value)}</b>
      <span class="verdict ${k}">${icon(k === 'good' ? 'up' : k === 'bad' ? 'down' : 'minus')}${esc(x.verdict)}</span>
      <div class="lb"><div><span>2021-25</span><b class="${cR(x.avg_r_2021_25)}">${fR(x.avg_r_2021_25)}</b><i>${x.n_2021_25} trades · win ${pct(x.win_2021_25)}</i>${est(x.avg_r_2021_25, x.n_2021_25, risk21, mo21)}</div>
        <div><span>2026</span><b class="${cR(x.avg_r_2026)}">${fR(x.avg_r_2026)}</b><i>${x.n_2026} trades · win ${pct(x.win_2026)}</i>${est(x.avg_r_2026, x.n_2026, risk26, mo26)}</div></div></div>`; }).join('') || emptyBox('Nothing in this group.', '')}</div>`
      : `<div class="card">${emptyBox('No lessons in this build.', 'They come with the 5-year export (tools/export_backtest.py).')}</div>`}`;
  onSeg('lS', (v) => { LS = v; render(true); });
};
const VS = { sort: 'y2026.pf', dir: -1, q: '', per: 'both', view: store.get('vView', innerWidth < 760 ? 'list' : 'table') };
VIEWS.variants = (el) => {
  const v = D.variants || {}, cols = { ...(v.columns || {}), pm: 'net $ per month' }, keys = ['n', 'tpw', 'wk2', 'win', 'pf', 'net', 'pm', 'dd', 'stop', 'p10', 'f10', 'p20', 'f20', 'b2b'], list = VS.view === 'list';
  const MO = { y2026: tradeMonths('2026-01-01', '2026-12-31'), y5: tradeMonths('2000-01-01', '2100-01-01') };   // trading months (sessions ÷ 21), as the run library
  const val = (r, p, k) => k === 'pm' ? (ok(r[p]?.net) ? r[p].net / MO[p] : null) : r[p]?.[k];
  el.innerHTML = head(`Archive · Liquidity Engine · variants · built ${esc(v.built || '')}`, `${plural((v.rows || []).length, 'variant')}, two periods`, `${esc(v.note || '')}. These are variants of the previous strategy (before LIT).`)
    + howto('variants', `<p>The older strategy-lab table: every variant tested before the run library existed, this year (2026) next to five years. New experiments are stored with all their trades under <b>Experiments</b>.</p>
      <ul><li><b>pf</b> profit factor · <b>net</b> profit · <b>pm</b> net $ a month · <b>tpw</b> trades a week (the target is 2-4) · <b>dd</b> max drawdown · <b>p10 / f10</b> and <b>p20 / f20</b> = eval pass % / fail % within 2 weeks and within a month.</li><li>In the table, tap a column header to sort; every column is explained at the bottom.</li></ul>`)
    + `<div class="toolbar">${segHTML('vView', [['list', 'List'], ['table', 'Table']], VS.view)}${list ? '<span id="vSort"></span>' : segHTML('vPer', [['both', 'Both'], ['y2026', '2026'], ['y5', '5 years']], VS.per)}
      <label class="field">${icon('search')}<input class="inp" id="vQ" placeholder="Filter: engine, ATM, tgt, stop…" value="${esc(VS.q)}" autocomplete="off"></label></div>
    ${list ? '<div class="xgrid" id="vL"></div>' : `<div class="card" style="padding:0;overflow:hidden"><div class="tw" id="vT" style="max-height:70vh"></div></div>
    <div class="card"><div class="card-h"><h3>Columns</h3><span class="meta">tap a header to sort</span></div><div class="kv">${keys.map(k => `<div><span class="mono" style="color:var(--accent)">${k}</span><b style="font-size:12.5px;font-weight:500">${esc(cols[k] || '')}</b></div>`).join('')}</div></div>`}`;
  const get = (r, p) => { const [a, k] = p.split('.'); return val(r, a, k); };
  const sorted = () => (v.rows || []).filter(r => !VS.q || r.name.toLowerCase().includes(VS.q)).sort((a, b) => { const x = get(a, VS.sort), y = get(b, VS.sort); return ((typeof x === 'number' ? x : -1e9) - (typeof y === 'number' ? y : -1e9)) * VS.dir; });
  const draw = () => {
    const rows = sorted();
    if (list) {
      const vr = [['Profit factor', (x) => fPF(x.pf), (x) => x.pf >= 1.5 ? 'up' : x.pf < 1 ? 'dn' : ''], ['Net', (x) => kusd(x.net), (x) => cls(x.net)], ['Per month', (x, p) => kusd(ok(x.net) ? x.net / MO[p] : null), (x) => cls(x.net)],
        ['Trades / week', (x) => num(x.tpw, 1), (x) => ok(x.tpw) && !inFreq(x.tpw) ? 'dn' : ''], ['Max drawdown', (x) => kusd(x.dd), () => ''], ['Eval 2 wk pass / fail', (x) => ok(x.p10) ? `${pct(x.p10)} / ${pct(x.f10)}` : '—', () => ''],
        ['Eval 1 mo pass / fail', (x) => ok(x.p20) ? `${pct(x.p20)} / ${pct(x.f20)}` : '—', () => '']];
      $('#vL').innerHTML = rows.map(r => `<div class="card vitem"><h3 style="margin:0 0 10px;font-size:14.5px">${esc(r.name)}</h3><div class="mt"><div class="h"></div><div class="h">2026</div><div class="h">5 years</div>
        ${vr.map(([l, f, c]) => `<div class="k">${l}</div>${['y2026', 'y5'].map(p => { const x = r[p] || {}; return `<div class="v ${c(x)}">${f(x, p)}</div>`; }).join('')}`).join('')}</div></div>`).join('')
        || `<div class="card">${emptyBox('No variant matches.', '')}</div>`;
      return;
    }
    const per = VS.per === 'both' ? ['y2026', 'y5'] : [VS.per];
    const th = (p, k) => `<th class="sort ${VS.sort === p + '.' + k ? 'on' : ''}" data-s="${p}.${k}" title="${esc(cols[k] || '')}">${k}${VS.sort === p + '.' + k ? (VS.dir < 0 ? ' ↓' : ' ↑') : ''}</th>`;
    const td = (r, p, k, first) => { const x = val(r, p, k), bl = first ? ' style="border-left:1px solid var(--line)"' : ''; if (x == null) return `<td class="mut"${bl}>—</td>`;
      const c = k === 'net' || k === 'pm' ? cls(x) : k === 'pf' ? (x >= 1.5 ? 'up' : x < 1 ? 'dn' : '') : k === 'tpw' ? (inFreq(x) ? '' : 'dn') : k === 'dd' ? 'dn' : '';
      return `<td class="mono ${c}"${bl}>${k === 'net' || k === 'dd' ? susd(x) : k === 'pm' ? kusd(x) : typeof x === 'number' && !Number.isInteger(x) ? num(x, k === 'pf' ? 2 : 1) : esc(x)}</td>`; };
    $('#vT').innerHTML = `<table><thead><tr><th class="sticky">Variant</th>${per.map(p => keys.map(k => th(p, k)).join('')).join('')}</tr></thead>
      <tbody>${rows.map(r => `<tr><td class="sticky"><b>${esc(r.name)}</b></td>${per.map((p, j) => keys.map((k, i) => td(r, p, k, i === 0 && j > 0)).join('')).join('')}</tr>`).join('')}</tbody></table>
      <div class="small mut" style="padding:8px 12px">${per.map(p => p === 'y2026' ? '2026' : '5 years').join(' | ')} columns · scroll sideways for more</div>`;
    $$('#vT th[data-s]').forEach(h => { h.onclick = () => { const s = h.dataset.s; VS.dir = VS.sort === s ? -VS.dir : -1; VS.sort = s; draw(); }; });
  };
  onSeg('vView', (x) => { VS.view = x; store.set('vView', x); render(true); });
  onSeg('vPer', (x) => { VS.per = x; if (x !== 'both' && !VS.sort.startsWith(x)) VS.sort = x + '.pf'; draw(); });
  dropdown($('#vSort'), [['y2026.pf', 'PF 2026'], ['y5.pf', 'PF 5 years'], ['y2026.net', 'Net 2026'], ['y5.net', 'Net 5 years'], ['y5.pm', '$ a month (5 years)'], ['y5.tpw', 'Trades a week'], ['y5.p10', 'Eval pass 2 wk (5 years)'], ['y5.p20', 'Eval pass 1 mo (5 years)']], VS.sort, (x) => { VS.sort = x; VS.dir = -1; draw(); });
  $('#vQ').oninput = (e) => { VS.q = e.target.value.trim().toLowerCase(); draw(); };
  draw();
};
VIEWS.study = (el) => {
  const it = D.study || [];
  el.innerHTML = head('Archive · Liquidity Engine · study trades', `${plural(it.length, 'item')} under review`, 'Annotated charts and the old engine’s numbers for trades reviewed before LIT went live.')
    + howto('study', `<p>Each card is a trade picked out for a closer look: an annotated chart (tap it to open full size) and the engine’s numbers for the same trade. Some compare two versions, for example a fixed 15-point stop against the structural stop.</p>`)
    + (it.length ? `<div class="study">${it.map(s => `<article class="card">${s.image ? `<a href="${esc(s.image)}" target="_blank" rel="noopener"><img loading="lazy" src="${esc(s.image)}" alt="${esc(s.title)}"></a>` : ''}
      <div class="sb"><div class="eyebrow">${esc(fDate(s.date))}</div><h3>${esc(s.title)}</h3>
      ${(s.trades || []).map(t => `<div class="kv"><div><span>Side</span><b class="${t.dir === 1 ? 'up' : 'dn'}">${t.dir === 1 ? 'LONG' : 'SHORT'}</b></div><div><span>R</span><b class="${cls(t.r)}">${fR(t.r)}</b></div><div><span>P&amp;L</span><b class="${cls(t.pnl)}">${susd(t.pnl)}</b></div>
        <div><span>Stop</span><b>${num(t.risk_pts, 1)} pts</b></div><div><span>Micros</span><b>${t.qty ?? '—'}</b></div><div><span>Exit</span><b>${esc(t.exit || '—')}</b></div></div>`).join('')}
      ${s.risk_usd ? `<div class="chips">${chip('<i>risk</i> $' + esc(s.risk_usd))}</div>` : ''}</div></article>`).join('')}</div>` : `<div class="card">${emptyBox('No study trades.', 'Trades under review appear here.')}</div>`);
};

// ===================================================================== lazy research files: lab/<name>.json (copied by the build from research/lab, listed in data.json lab_files)
const LABC = new Map();
function getLab(name) {
  const have = D?.lab_files;
  if (Array.isArray(have) && !have.includes(name)) return Promise.reject(new Error(`research/lab/${name}.json is not in this build`));
  const key = name + '@' + D.built;
  if (!LABC.has(key)) LABC.set(key, getJSON(`lab/${encodeURIComponent(name)}.json?v=${encodeURIComponent(D.built)}`).catch(e => { LABC.delete(key); throw e; }));
  return LABC.get(key);
}

// ===================================================================== LAB: simulated evals (research/lab/montecarlo.json)
const MC = { start: 50000, target: 53000, maxLoss: 2000 };
const mcRes = (p) => p.result || ((v) => v >= MC.target ? 'PASS' : v <= MC.start - MC.maxLoss ? 'FAIL' : 'OPEN')(p.days[p.days.length - 1] ?? MC.start);
const MC_COL = { PASS: '#7f8a52', FAIL: '#c96a4a', OPEN: '#c9a06a' };
VIEWS.evals = (el) => evalsView(el, 'montecarlo', false);
VIEWS.oldevals = (el) => evalsView(el, 'montecarlo_engine', true);
function evalsView(el, file, arch) {
  const lit = !arch && isLIT();
  el.innerHTML = head(arch ? 'Archive · Liquidity Engine · simulated evals' : `Lab · ${esc(stratName())} · simulated evals`, 'How an MFFU eval tends to go',
      arch ? 'The previous strategy’s Monte Carlo (Oct 17): evals simulated from the Liquidity Engine’s 5-year replay. Kept for the archive; the live strategy’s is under Lab → Evals.'
        : lit ? `Thousands of evals simulated from ${esc(stratName())}’s 2026 sessions (the judged year): the odds of passing or failing within 2, 3, 4 and 6 weeks, how deep the drawdowns get, and every path.`
        : 'Hundreds of evals simulated from the live strategy’s replay trades: the odds of passing or failing within 2, 3, 4 and 6 weeks, how deep the drawdowns get, and every path.',
      arch ? `<button class="btn ghost" type="button" data-go="archive">${icon('archive')}Archive</button>` : '')
    + howto('evals', `<p>Each simulated eval starts at $50,000 and replays ${lit ? 'LIT’s 2026 sessions in shuffled weeks (blocks of 5 sessions)' : 'the strategy’s trades in a shuffled order'} until it passes ($53,000), fails (the trailing $2,000 max loss, checked against the intraday low) or runs out of sessions (60).</p>
      <ul><li><b>Locked strategy</b> = the live settings. ${lit ? '<b>Fast-eval</b> = LIT’s fast-eval sizing switch ($800 up to a 40-point stop, off in the live settings): faster decisions, many more fails.' : '<b>Fast-eval press</b> = the same trades with the eval pressed harder (bigger size early on): faster decisions, more fails.'}</li>
      ${lit ? '<li>2026 was split for the research: the settings were picked on Jan–Jun (H1) and checked on Jul–Oct (H2). The <b>H2</b> odds are the honest ones.</li>' : ''}
      <li>The owner wants an eval <b>decided within 2 weeks</b> (10 sessions) and <b>no pass slower than 3 weeks</b>: the two dashed walls in the fan.</li>
      <li>In the fan every line is one eval: <b class="up">green</b> passed, <b class="dn">magenta</b> failed, violet still open at session 60. The 3D view lets you drag through them; tap a path for its numbers.</li></ul>`)
    + (arch ? `<div class="ownr">${icon('archive')}<span><b>${esc(ARCH)}.</b> GO / WAIT eval timing came from the old cold-streak filter; LIT has no such filter, so any session is a fine start.</span></div>` : '')
    + `<div id="mcBody">${skel(1)}${skel(1, 'lg')}${skel(1)}</div>`;
  getLab(file).then(still((M) => drawEvals(M, arch))).catch(still((e) => { $('#mcBody').innerHTML = `<div class="card">${emptyBox('No simulated evals in this build.', `${esc(e.message)}. ${arch ? 'The archive keeps research/archive/engine-2026-10-17/montecarlo.json.' : 'tools/lit_dash_data.py writes research/lab/montecarlo.json; the cloud monitor copies it on its next run.'}`)}</div>`; }));
}
function drawEvals(M, arch) {
  const box = $('#mcBody'); if (!box) return;
  const litM = M.strategy_model === 'lit', pressL = litM ? 'Fast-eval' : 'Press';
  const P = M.prob || {}, Q = M.press || null, paths = (M.paths || []).filter(p => Array.isArray(p.days) && p.days.length), n = paths.length;
  const cnt = { PASS: 0, FAIL: 0, OPEN: 0 }; paths.forEach(p => cnt[mcRes(p)]++);
  const val = (o, k) => !o ? null : k === 'dec_2w' ? (ok(o.pass_2w) && ok(o.fail_2w) ? o.pass_2w + o.fail_2w : null) : o[k];
  const ROWS = [['grp', 'Within 2 weeks (10 sessions) · the owner’s target'], ['pass_2w', 'Passed', 'hi'], ['fail_2w', 'Failed', 'lo'], ['dec_2w', 'Decided (passed or failed)', 'hi'],
    ['grp', 'Within 3 weeks (15 sessions)'], ['pass_3w', 'Passed', 'hi'], ['fail_3w', 'Failed', 'lo'], ['grp', 'Within 4 and 6 weeks'], ['pass_4w', 'Passed in 4 weeks', 'hi'], ['fail_4w', 'Failed in 4 weeks', 'lo'], ['pass_6w', 'Passed in 6 weeks', 'hi'], ['fail_6w', 'Failed in 6 weeks', 'lo'],
    ['grp', 'By session 60'], ['pass_60', 'Passed', 'hi'], ['fail_60', 'Failed', 'lo'], ['open_60', 'Still open', 'lo'],
    ['grp', 'Speed and drawdown'], ['pass_days_median', 'Median sessions to pass', 'lo', 'n'], ['pass_days_p90', '90% of the passes within', 'lo', 'n'], ['dd_median', 'Median drawdown', 'lo', '$'], ['dd_p90', '90th-percentile drawdown', 'lo', '$'], ['dd_worst', 'Worst drawdown', 'lo', '$']];
  const fmt = (v, f) => f === 'n' ? (ok(v) ? num(v, 0) : '—') : f === '$' ? (ok(v) ? usd(v) : '—') : pct(v);
  const cell = (o, k, better, f, ref) => { const v = val(o, k); return `<td class="v">${fmt(v, f)}${ref ? dlt(v, val(ref, k), f === 'n' ? DF.n0 : f === '$' ? DF.money : DF.pp, better, '') : ''}</td>`; };
  const dec = val(P, 'dec_2w');
  const half = M.halves || null, ex = (M.exact || []).filter(x => x.sizing === 'live' || !x.sizing);
  box.innerHTML = `${arch ? timingCard(D.archive?.eval_timing, true) : timingCard(LV().eval_timing, true)}
    <div class="stats">${statBox('Simulated evals', n || '—', n ? `${cnt.PASS} passed · ${cnt.FAIL} failed · ${cnt.OPEN} open at 60` : 'summary only')}
      ${statBox('Pass in 2 weeks', pct(P.pass_2w), 'the owner’s target window', 'up')}${statBox('Decided in 2 weeks', pct(dec), `fail ${pct(P.fail_2w)}`)}
      ${statBox('Sessions to pass', ok(P.pass_days_median) ? Math.round(P.pass_days_median) : '—', `median · 90% within ${ok(P.pass_days_p90) ? Math.round(P.pass_days_p90) : '—'}`)}</div>
    <div class="card fx-card"><div class="card-h"><h3>Eval fan · ${plural(Math.min(n, 60), 'path')} of ${n}</h3><div>${fxSeg('lab-montecarlo')}</div></div>
      <p class="card-d">Left to right = sessions. Up = balance. Green crossed $53,000, magenta hit the trailing floor, violet still open. Dashed walls: 2 weeks (decided?) and 3 weeks (passed?).</p>
      ${fxBox('lab-montecarlo', 'montecarlo')}
      <div class="legend"><span><i class="dot2" style="background:${MC_COL.PASS}"></i>passed</span><span><i class="dot2" style="background:${MC_COL.FAIL}"></i>failed</span><span><i class="dot2" style="background:${MC_COL.OPEN}"></i>open at session 60</span></div></div>
    <div class="grid g2 astart">
      <div class="card"><div class="card-h"><h3>Odds</h3><span class="meta">${Q ? (litM ? 'live sizing vs the fast-eval switch (off)' : 'locked strategy vs fast-eval press') : 'locked strategy'}</span></div>
        <div class="tw"><table class="ht"><tr><th>Within…</th><th class="c">Locked</th>${Q ? `<th class="c">${pressL}</th>` : ''}</tr>
          ${ROWS.map(r => r[0] === 'grp' ? `<tr class="grp"><td colspan="${Q ? 3 : 2}">${r[1]}</td></tr>` : `<tr><td class="k">${r[1]}</td>${cell(P, r[0], r[2], r[3])}${Q ? cell(Q, r[0], r[2], r[3], P) : ''}</tr>`).join('')}</table></div>
        ${typeof M.press_rule === 'string' ? `<p class="card-d" style="margin:10px 0 0">${litM ? 'Fast-eval' : 'Press rule'}: ${esc(M.press_rule)}</p>` : ''}</div>
      <div class="card"><div class="card-h"><h3>When evals get decided</h3><span class="meta">per session · passes up, fails down</span></div><div id="mcHist"></div>
        <p class="card-d" style="margin:10px 0 0">The walls are 2 weeks (10 sessions) and 3 weeks (15). ${typeof M.method === 'string' ? esc(M.method) : ''}</p></div></div>
    ${half || ex.length ? `<div class="card"><div class="card-h"><h3>${litM ? '2026 halves and the real history' : 'The real history'}</h3><span class="meta">pass / fail %</span></div><div class="tw"><table class="ht">
      <tr><th>Case</th><th class="c">2 weeks</th><th class="c">4 weeks</th><th class="c">60 sessions</th></tr>
      ${half ? Object.entries(half).map(([k, h]) => `<tr><td class="k">${esc(k)} · simulated${k.endsWith('H2') ? ' · <b>the honest rate</b>' : ''}</td><td class="v">${pct(h.pass_2w)} / <span class="dn">${pct(h.fail_2w)}</span></td><td class="v">${pct(h.pass_4w)} / <span class="dn">${pct(h.fail_4w)}</span></td><td class="v">${pct(h.pass_60)} / <span class="dn">${pct(h.fail_60)}</span></td></tr>`).join('') : ''}
      ${ex.map(x => `<tr><td class="k">${esc(x.pool === 'all' ? 'all years' : x.pool)} · real history${x.pool === '2021-25' && litM ? ' (reference)' : ''}</td><td class="v">${pct(x.pass_2w)} / <span class="dn">${pct(x.fail_2w)}</span></td><td class="v">${pct(x.pass_4w)} / <span class="dn">${pct(x.fail_4w)}</span></td><td class="v">${pct(x.pass_60)} / <span class="dn">${pct(x.fail_60)}</span></td></tr>`).join('')}</table></div>
      <p class="card-d" style="margin:10px 0 0">Real history = a fresh eval started on every session of the period and followed for up to 60 sessions (no resampling).</p></div>` : ''}
    ${M.built ? `<div class="note">Built ${esc(M.built)}${M.strategy ? ' · ' + esc(M.strategy) : ''}${M.writeup ? ` · <a class="lnk" href="#/writeups">write-up</a>` : ''}.</div>` : ''}`;
  const data = { paths, start: MC.start, target: MC.target, maxLoss: MC.maxLoss, prob: { pass_2w: P.pass_2w, fail_2w: P.fail_2w, pass_3w: P.pass_3w, pass_4w: P.pass_4w, pass_6w: P.pass_6w, open_60: P.open_60 } };
  fxFill('lab-montecarlo', 'montecarlo', data, { onPick: (p) => p && openPath(p) }, (fb) => mcFb(fb, paths));
  histSVG($('#mcHist'), M.hist);
}
function openPath(p) {
  const r = mcRes(p), last = p.days[p.days.length - 1], peak = Math.max(...p.days), trough = Math.min(...p.days), n = p.days_n ?? p.days.length;
  sheet(`<span class="side-i" style="color:${MC_COL[r]};background:rgba(255,255,255,.05);border:1px solid var(--line)">${icon(r === 'PASS' ? 'check' : r === 'FAIL' ? 'close' : 'clock')}</span>
    <div><div class="eyebrow">Simulated eval · ${plural(n, 'session')}</div><h3>${r === 'PASS' ? 'Passed' : r === 'FAIL' ? 'Failed' : 'Still open at session 60'}</h3></div>
    <div class="sh-res"><b class="${cls(last - MC.start)}">${susd(last - MC.start)}</b><span class="mut">${usd(last)}</span></div>`,
    `<div class="nums">${nbox('Sessions', n)}${nbox('Decided', r === 'OPEN' ? 'no' : n <= 10 ? 'in 2 weeks' : n <= 15 ? 'in 3 weeks' : `after ${Math.ceil(n / 5)} weeks`)}${nbox('High', usd(peak))}${nbox('Low', usd(trough))}</div>
     <section><h4>${icon('results')}Balance by session</h4><div id="mcPath"></div></section>`, '', 'Simulated eval');
  lineChart($('#mcPath'), p.days.map((v, i) => ({ x: String(i + 1), y: v, tip: `<b>session ${i + 1}</b><span>${usd(v)}</span>` })), { h: 180, fmt: (v) => '$' + (v / 1000).toFixed(1) + 'k', ref: MC.target, color: MC_COL[r] });
}
// 2D fan: ~60 of the paths as thin lines, target and floor bands, the two rule walls
function mcFb(el, all) {
  if (!all.length) { el.innerHTML = fbWait('No simulated paths in this file (summary only).'); return; }
  const step = Math.max(1, Math.ceil(all.length / 60)), paths = all.filter((_, i) => i % step === 0);
  const W = Math.max(280, el.clientWidth || 600), H = Math.max(200, el.clientHeight || 340), L = 50, R = 12, T = 14, B = 24, floor = MC.start - MC.maxLoss;
  const nx = Math.max(60, ...paths.map(p => p.days.length)), vals = paths.flatMap(p => p.days);
  let lo = Math.min(floor, ...vals), hi = Math.max(MC.target, ...vals); const pd = (hi - lo) * .05 || 100; lo -= pd; hi += pd;
  const X = (i) => L + i / nx * (W - L - R), Y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  el.innerHTML = `<div class="fbx" style="padding:0"><svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" aria-hidden="true">
    ${ticks(lo, hi, 4).map(v => `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${kfmt(v)}</text>`).join('')}
    <rect x="${L}" y="${T}" width="${W - L - R}" height="${Math.max(0, Y(MC.target) - T)}" fill="#7f8a52" opacity=".06"/><rect x="${L}" y="${Y(floor)}" width="${W - L - R}" height="${Math.max(0, H - B - Y(floor))}" fill="#c96a4a" opacity=".07"/>
    <line x1="${L}" x2="${W - R}" y1="${Y(MC.target)}" y2="${Y(MC.target)}" stroke="#7f8a52" stroke-dasharray="5 4"/><line x1="${L}" x2="${W - R}" y1="${Y(floor)}" y2="${Y(floor)}" stroke="#c96a4a" stroke-dasharray="5 4"/>
    ${[[10, '2 wk', -4, 'end'], [15, '3 wk', 4, 'start']].map(([s, t, dx, an]) => `<line x1="${X(s)}" x2="${X(s)}" y1="${T}" y2="${H - B}" stroke="rgba(255,217,138,.55)" stroke-dasharray="3 4"/><text class="ax" x="${X(s) + dx}" y="${T + 11}" text-anchor="${an}" fill="#ffe7a8">${t}</text>`).join('')}
    ${paths.map(p => `<path d="${p.days.map((v, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join('')}" fill="none" stroke="${MC_COL[mcRes(p)]}" stroke-width="1.2" opacity=".5" stroke-linejoin="round"/>`).join('')}
    ${[0, 20, 40, 60].map(s => `<text class="ax" x="${X(s)}" y="${H - 6}" text-anchor="${s === 0 ? 'start' : 'middle'}">${s}${s === 0 ? ' sessions' : ''}</text>`).join('')}
    <text class="ax" x="${W - R}" y="${Y(MC.target) - 5}" text-anchor="end" fill="#7f8a52">target $53k</text><text class="ax" x="${W - R}" y="${Y(floor) + 13}" text-anchor="end" fill="#e08a6b">max-loss floor</text></svg></div>`;
}
// sessions-to-decision histogram: passes up (green), fails down (magenta)
function histSVG(el, hist) {
  if (!el) return;
  const Pd = hist?.pass_days || [], Fd = hist?.fail_days || [], n = Math.max(Pd.length, Fd.length);
  if (!n) { el.innerHTML = emptyBox('No histogram in this file.', ''); return; }
  const W = Math.max(280, el.clientWidth || 600), H = 190, L = 36, R = 8, T = 10, B = 22, mid = T + (H - T - B) / 2, mx = Math.max(1, ...Pd, ...Fd), bw = (W - L - R) / n;
  el.innerHTML = `<div class="viz"><svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">
    ${Array.from({ length: n }, (_, i) => { const p = Pd[i] || 0, f = Fd[i] || 0, hp = p / mx * (mid - T - 2), hf = f / mx * (H - B - mid - 2), x = (L + i * bw + .5).toFixed(1), w = Math.max(1, bw - 1).toFixed(1);
      return `<rect class="bar" data-i="${i}" x="${x}" y="${(mid - hp).toFixed(1)}" width="${w}" height="${hp.toFixed(1)}" fill="#7f8a52" opacity=".85"/><rect class="bar" data-i="${i}" x="${x}" y="${mid}" width="${w}" height="${hf.toFixed(1)}" fill="#c96a4a" opacity=".8"/>`; }).join('')}
    <line class="zl" x1="${L}" x2="${W - R}" y1="${mid}" y2="${mid}"/>
    ${[10, 15].filter(s => s <= n).map(s => `<line x1="${L + s * bw}" x2="${L + s * bw}" y1="${T}" y2="${H - B}" stroke="rgba(255,217,138,.55)" stroke-dasharray="3 4"/>`).join('')}
    ${[0, 10, 20, 30, 40, 50, 60].filter(s => s <= n).map(s => `<text class="ax" x="${L + s * bw}" y="${H - 6}" text-anchor="middle">${s}</text>`).join('')}
    <text class="ax" x="${L - 5}" y="${T + 10}" text-anchor="end" fill="#7f8a52">pass</text><text class="ax" x="${L - 5}" y="${H - B - 3}" text-anchor="end" fill="#e08a6b">fail</text></svg><div class="tip" hidden></div></div>`;
  const box = el.firstChild, svg = box.firstChild;
  hover(box, svg, W, (sx) => { const i = Math.max(0, Math.min(n - 1, Math.floor((sx - L) / bw))); return { x: L + i * bw, html: `<b>session ${i}</b><span class="up">${Pd[i] || 0} passed</span><span class="dn">${Fd[i] || 0} failed</span>` }; });
}

// ===================================================================== LAB: rejected setups (research/lab/rejections.json, tools/lit_rejections.py)
const RJS = { span: store.get('rjSpan', 'last') };
VIEWS.setups = (el) => {
  el.innerHTML = head(`Lab · ${esc(stratName())} · setups`, 'Why setups were rejected', 'Every 5-minute CISD the LIT engine saw, with the first rule it failed (the same verdict as the day brief). A setup that passes every rule is traded, blocked by the 1-trade-a-day rule, or never filled.')
    + howto('setups', `<p>The table counts setups by the <b>first</b> rule they failed, in the engine's order: entry window, sweep depth, displacement, inducement, NWOG / Mon-Wed, Monday rule, stop range, 1.5R target.</p>
      <ul><li><b>Passed, no fill</b>: every rule held, but the limit was not tapped in 30 minutes, no 1-minute CISD came, or the 1.5R check failed at the fill.</li>
      <li><b>Last 20 sessions</b> is what the bot saw lately; <b>H1</b> is where the settings were picked, <b>H2</b> the check; 2021-25 is a reference (5-minute bars).</li></ul>`)
    + `<div id="rjBody">${skel(1)}${skel(1, 'lg')}</div>`;
  getLab('rejections').then(still(drawRej)).catch(still((e) => { $('#rjBody').innerHTML = `<div class="card">${emptyBox('No rejected-setups file in this build.', `${esc(e.message)}. python -X utf8 tools/lit_rejections.py writes research/lab/rejections.json; the cloud monitor copies it on its next run.`)}</div>`; }));
};
function drawRej(R) {
  const box = $('#rjBody'); if (!box) return;
  const spans = [['last', `Last ${R.last_n || 20}`], ['H1', 'H1'], ['H2', 'H2'], ['2026', '2026'], ['2021-25', '2021-25 ref']].filter(([k]) => R.spans?.[k]);
  if (!R.spans?.[RJS.span]) RJS.span = 'last';
  const S = R.spans[RJS.span], rows = (S.rules || []).filter(r => r.n || r.rule === 'traded'), mx = Math.max(1, ...rows.map(r => r.n || 0));
  const top = rows.filter(r => r.rule !== 'traded').sort((a, b) => b.n - a.n)[0];
  const col = (r) => r.rule === 'traded' ? 'var(--good, #7f8a52)' : (r.rule === 'no_fill' || r.rule === 'day') ? 'var(--gold, #e0b04a)' : 'var(--accent, #7fa6bd)';
  const hm = (t) => new Date(t * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hour12: false });
  box.innerHTML = `<div class="toolbar" style="margin-top:0">${segHTML('rjSp', spans, RJS.span)}</div>
    <div class="stats">${statBox('Setups', S.setups, `${S.sessions} sessions · ${num(S.per_session, 1)} a session`)}${statBox('Traded', S.traded, S.setups ? num(100 * S.traded / S.setups, 1) + '% of setups' : '', 'up')}
      ${statBox('Rejected', S.rejected, 'by a rule, the day rule or no fill')}${statBox('Top reason', esc(top?.label || '—'), top ? `${top.n} · ${top.pct}% of the rejected` : '', 'dn')}</div>
    <div class="card"><div class="card-h"><h3>Reasons</h3><span class="meta">${esc(S.from || '')} → ${esc(S.to || '')}</span></div><div class="tw"><table class="ht"><tr><th>Reason</th><th class="num">Setups</th><th class="num">%</th><th class="hide-sm" style="width:35%"></th></tr>
      ${rows.map(r => `<tr><td>${esc(r.label)}</td><td class="num">${r.n}</td><td class="num">${r.pct == null ? '—' : r.pct + '%'}</td><td class="hide-sm"><div style="height:8px;border-radius:4px;background:${col(r)};width:${Math.round(100 * (r.n || 0) / mx)}%"></div></td></tr>`).join('')}</table></div></div>
    <div class="card"><div class="card-h"><h3>Latest setups</h3><span class="meta">newest first</span></div><div class="tw"><table class="ht"><tr><th>Day</th><th>CISD</th><th>Side</th><th>Verdict</th></tr>
      ${(R.recent || []).slice(0, 30).map(r => `<tr><td>${esc(r.day.slice(5))}</td><td>${hm(r.t)}</td><td class="${r.dir > 0 ? 'up' : 'dn'}">${r.dir > 0 ? 'Long' : 'Short'}</td><td>${esc(r.label)}</td></tr>`).join('')}</table></div></div>
    ${R.built ? `<div class="note">Built ${esc(R.built)}. ${esc(R.source || '')}</div>` : ''}`;
  onSeg('rjSp', (v) => { RJS.span = v; store.set('rjSpan', v); drawRej(R); });
}

// ===================================================================== LAB: intraday heat (research/lab/intraday_heat.json: weekday × hour of the live strategy's trades)
const HS = { per: store.get('heatPer', 'all'), m: store.get('heatM', 'net'), pick: null };
const DOW = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
VIEWS.intraday = (el) => heatView(el, 'intraday_heat', false);
VIEWS.oldheat = (el) => heatView(el, 'intraday_heat_engine', true);
function heatView(el, file, arch) {
  if (ARG && ['all', '2026', '2021-25'].includes(ARG)) HS.per = ARG;
  const lit = !arch && isLIT();
  el.innerHTML = head(arch ? 'Archive · Liquidity Engine · intraday heat' : `Lab · ${esc(stratName())} · intraday heat`, 'When the bot wins, by weekday and hour', `Every trade of the ${arch ? 'previous strategy’s' : 'live strategy’s'} replay, grouped by the weekday and the ET hour it entered. Green cells made money, red cells lost it.`,
      arch ? `<button class="btn ghost" type="button" data-go="archive">${icon('archive')}Archive</button>` : '')
    + howto('intraday', lit ? `<p>Rows are weekdays, columns are the ET hour the trade entered, 01:00 to 15:00. LIT enters 02:00–15:30 ET, so London (02:00–05:00) is in the grid; most 2026 trades enter before 08:00.</p>
      <ul><li><b>Net</b> colours a cell by the money it made after costs; <b>Avg R</b> by the average result in R; <b>Trades</b> by how many there were.</li>
      <li><b>2026</b> is the judged year; <b>H1</b> is where the settings were picked, <b>H2</b> the check. 2021-25 is a reference (5-minute bars). Few trades in a cell means noise, not a rule.</li></ul><p>Tap a cell for its numbers. The 3D view shows the same grid as towers.</p>`
      : `<p>Rows are weekdays, columns are the ET hour the trade entered (the killzones are 09:30–11:30 and 13:30–15:30, so most trades sit in 09, 10, 13 and 14).</p>
      <ul><li><b>Net</b> colours a cell by the money it made after costs; <b>Avg R</b> by the average result in R; <b>Trades</b> by how many there were.</li>
      <li>Switch between <b>2026</b> and <b>2021-25</b>: a pattern only counts if it shows in both. Few trades in a cell means noise, not a rule.</li></ul><p>Tap a cell for its numbers. The 3D view shows the same grid as towers.</p>`)
    + `<div id="htBody">${skel(1)}${skel(1, 'lg')}</div>`;
  getLab(file).then(still(drawHeat)).catch(still((e) => { $('#htBody').innerHTML = `<div class="card">${emptyBox('No intraday heat file in this build.', `${esc(e.message)}. tools/lit_dash_data.py writes research/lab/intraday_heat.json ({cells: [{dow, hour, n, avg_r, net}], periods}); the cloud monitor copies it on its next run.`)}</div>`; }));
}
function heatCells(Hd) { return HS.per === 'all' ? Hd.cells || [] : Hd.periods?.[HS.per] || []; }
function drawHeat(Hd) {
  const box = $('#htBody'); if (!box) return;
  if (HS.per !== 'all' && !(Hd.periods || {})[HS.per]) HS.per = 'all';
  const cells = heatCells(Hd), pers = [['all', Hd.cells_label || 'All years'], ...Object.keys(Hd.periods || {}).map(k => [k, k.replace(' (reference)', ' ref')])];
  const m = HS.m, val = (c) => m === 'net' ? c.net : m === 'avg_r' ? c.avg_r : c.n;
  const tot = cells.reduce((a, c) => a + (c.n || 0), 0), net = cells.reduce((a, c) => a + (c.net || 0), 0);
  const ranked = cells.filter(c => (c.n || 0) >= 5).sort((a, b) => (b.net || 0) - (a.net || 0)), best = ranked[0], worst = ranked[ranked.length - 1];
  const cellName = (c) => `${DOW[c.dow] ?? c.dow} ${pad2(c.hour)}:00`;
  box.innerHTML = `
    <div class="toolbar" style="margin-top:0">${segHTML('htPer', pers, HS.per)}${segHTML('htM', [['net', 'Net $'], ['avg_r', 'Avg R'], ['n', 'Trades']], m)}</div>
    <div class="stats">${statBox('Trades', tot, HS.per === 'all' ? (Hd.cells_label || 'all years') : HS.per)}${statBox('Net', susd(net), 'after costs', cls(net))}
      ${statBox('Best cell', best ? cellName(best) : '—', best ? `${kusd(best.net)} · ${plural(best.n, 'trade')}` : 'needs 5+ trades', 'up')}${statBox('Worst cell', worst ? cellName(worst) : '—', worst ? `${kusd(worst.net)} · ${plural(worst.n, 'trade')}` : '', 'dn')}</div>
    <div class="card fx-card"><div class="card-h"><h3>Heat · ${esc(pers.find(p => p[0] === HS.per)?.[1] || HS.per)} · ${m === 'net' ? 'net $' : m === 'avg_r' ? 'average R' : 'trades'}</h3><div>${fxSeg('lab-heat')}</div></div>
      ${fxBox('lab-heat', 'heat')}<div class="heat-i" id="htInfo">Tap a cell for its numbers.</div></div>
    ${Hd.built ? `<div class="note">Built ${esc(Hd.built)}.${Hd.note ? ' ' + esc(Hd.note) : ''}</div>` : ''}`;
  // LIT (Intraday page): hour columns 01:00-15:00 and its 02:00-15:30 entry window as the lit floor strip; the archive keeps the killzones
  const litH = PAGE === 'intraday' && isLIT(), hx = litH ? { hours: [1, 16], zones: [[2, 15.5]], zoneLabel: 'entry window' } : {};
  fxFill('lab-heat', 'heat', { cells, label: pers.find(p => p[0] === HS.per)?.[1] || HS.per, metric: m, ...hx }, {}, (fb) => heatFb(fb, cells, val));
  onSeg('htPer', (v) => { HS.per = v; store.set('heatPer', v); FX?.detachAll(); drawHeat(Hd); });
  onSeg('htM', (v) => { HS.m = v; store.set('heatM', v); FX?.detachAll(); drawHeat(Hd); });
}
function heatFb(el, cells, val) {
  if (!cells.length) { el.innerHTML = fbWait('No trades in this period.'); return; }
  const dows = [...new Set(cells.map(c => c.dow))].sort((a, b) => a - b), hours = [...new Set(cells.map(c => c.hour))].sort((a, b) => a - b);
  const by = new Map(cells.map(c => [c.dow + ':' + c.hour, c])), mx = Math.max(1e-9, ...cells.map(c => Math.abs(val(c) || 0))), m = HS.m;
  // 15 hour columns (LIT, 01:00-15:00) on a phone: short numbers without the $ / R signs
  const dense = hours.length > 8, sh = (v) => Math.abs(v) >= 950 ? Math.round(v / 1000) + 'k' : (v / 1000).toFixed(1).replace(/^(-?)0\./, '$1.') + 'k';   // 4 characters at most
  const fmtV = (v) => dense ? (m === 'net' ? (v ? sh(v) : '·') : m === 'avg_r' ? (v ? num(v, 1) : '·') : String(v || '·')) : m === 'net' ? kusd(v) : m === 'avg_r' ? fR(v) : String(v);
  el.innerHTML = `<div class="fbx"><div class="hgrid ${hours.length > 8 ? 'dense' : ''}" style="--n:${hours.length}"><span></span>${hours.map(h => `<span class="hx">${pad2(h)}</span>`).join('')}
    ${dows.map(d => `<span class="hy">${DOW[d] ?? d}</span>` + hours.map(h => { const c = by.get(d + ':' + h); if (!c) return '<span class="c nil"></span>';
      const v = val(c) || 0, t = Math.min(1, Math.abs(v) / mx), a = (.14 + .76 * Math.sqrt(t)).toFixed(2), bg = m === 'n' ? `rgba(127,166,189,${a})` : v >= 0 ? `rgba(127,138,82,${a})` : `rgba(255,90,122,${a})`;
      return `<button type="button" class="c ${HS.pick === d + ':' + h ? 'on' : ''}" data-k="${d}:${h}" style="background:${bg}" aria-label="${DOW[d] ?? d} ${pad2(h)}:00">${fmtV(v)}<small>${c.n} tr</small></button>`; }).join('')).join('')}</div></div>`;
  el.querySelector('.hgrid').onclick = (e) => {
    const c = e.target.closest('.c[data-k]'); if (!c) return; HS.pick = c.dataset.k;
    el.querySelectorAll('.c.on').forEach(x => x.classList.remove('on')); c.classList.add('on');
    const x = by.get(c.dataset.k), info = $('#htInfo'); if (!x || !info) return;
    info.innerHTML = `<b>${DOW[x.dow] ?? x.dow} ${pad2(x.hour)}:00 ET</b> · ${plural(x.n, 'trade')} · net <b class="${cls(x.net)}">${susd(x.net)}</b> · average <b class="${cR(x.avg_r)}">${fR(x.avg_r)}</b>${ok(x.win_pct) ? ` · win ${pct(x.win_pct)}` : ''}`;
  };
}

// ===================================================================== NEWS (data.json.news from tools/news_hub.py: the USD calendar, the bot's blackouts, scored headlines)
const NEWS = () => D?.news && !D.news.error && (D.news.events || D.news.days) ? D.news : null;
const NK = { fomc: 'fomc', fomc_pc: 'fomc', fomc_min: 'fomc', cpi: 'cpi', ppi: 'cpi', pce: 'pce', nfp: 'nfp', adp: 'nfp', jolts: 'nfp', claims: 'claims', gdp: 'gdp', auction_30y: 'auction', auction_10y: 'auction',
  auction_20y: 'auction', auction_other: 'auction', fed_chair: 'speaker', fed_speaker: 'speaker', potus: 'speaker', treasury_sec: 'speaker' };
const radarKind = (k) => NK[k] || 'other';
const RK = { fomc: ['#c96a4a', 'FOMC'], cpi: ['#ffb347', 'CPI / PPI'], pce: ['#ffb347', 'PCE'], nfp: ['#4b7a99', 'Jobs'], claims: ['#4b7a99', 'Claims'], gdp: ['#ff7a59', 'GDP'], auction: ['#9c6b3c', 'Auctions'], speaker: ['#e6e8ff', 'Speakers'], other: ['#9aa0c8', 'Other'] };
const NS = { mm: store.get('newsMm', false), day: null };
const pad2 = (v) => String(v).padStart(2, '0');
// seconds to add to UTC for the ET wall clock at that instant (minute precision is all the radar needs)
const etOff = (ts) => { const e = et(ts); return Math.round(Date.UTC(e.y, e.mo - 1, e.d, e.h, e.mi) / 1000 - (ts - ts % 60)); };
function cdFmt(dt) {
  const a = Math.abs(dt), d = Math.floor(a / 86400), h = Math.floor(a / 3600) % 24, m = Math.floor(a / 60) % 60, s = Math.floor(a) % 60;
  const txt = d ? `${d}d ${h}h` : h ? `${h}h ${pad2(m)}m` : `${pad2(m)}:${pad2(s)}`;
  return dt < 0 ? '−' + txt : txt;
}
const botRules = () => ({ before_min: 15, after_min: 30, fomc_pm_off: true, flatten_min: 5, ...(NEWS()?.bot_now?.rules || {}) });
const blackoutOf = (e) => e.blackout ? [e.t - botRules().before_min * 60, e.t + botRules().after_min * 60] : null;
const hintChip = (h) => !h ? '' : chip(h === 'USD+' ? 'USD↑ · NQ−' : h === 'USD-' ? 'USD↓ · NQ+' : esc(h), h === 'USD+' ? 'bad' : h === 'USD-' ? 'good' : '');
function evRow(e, i, now = Date.now() / 1000) {
  const has = (v) => v != null && v !== '', arrow = e.surprise_side === 'above' ? ' ↑' : e.surprise_side === 'below' ? ' ↓' : e.surprise_side === 'inline' ? ' =' : '';
  const nums = [has(e.forecast) ? `F <b>${esc(e.forecast)}</b>` : '', has(e.previous) ? `P <b>${esc(e.previous)}</b>` : '', has(e.actual) ? `A <b class="${e.usd_hint === 'USD+' ? 'dn' : e.usd_hint === 'USD-' ? 'up' : ''}">${esc(e.actual)}${arrow}</b>` : ''].filter(Boolean);
  return `<button type="button" class="evr ${e.t < now ? 'past' : ''}" data-ev="${i}"><span class="ev-t"><b>${esc(e.time_et || '')}</b><small>${esc(e.weekday || '')}</small></span>
    <span class="ev-m"><span class="ev-h"><i class="imp ${esc(e.impact || 'low')}"></i><b>${esc(e.title)}</b>${e.kind_label && e.kind_label !== 'Other' && e.kind_label !== e.title ? chip(esc(e.kind_label)) : ''}
      ${e.blackout ? chip(`<i>blackout</i> ${esc(e.blackout_start)}–${esc(e.blackout_end)}`, e.blackout_hits_killzone ? 'warn' : '') : ''}${e.in_killzone ? chip(`${esc(e.killzone)} killzone`, 'warn') : ''}${hintChip(e.usd_hint)}</span>
      ${nums.length ? `<span class="ev-n">${nums.join('')}</span>` : ''}</span>
    <span class="ev-r"><b>${ok(e.usd_score) ? e.usd_score : '—'}</b><small>usd</small></span></button>`;
}
function openEvent(e) {
  const now = Date.now() / 1000, R = botRules(), k = radarKind(e.kind);
  sheet(`<span class="side-i" style="color:${RK[k][0]};background:rgba(255,255,255,.05);border:1px solid var(--line)">${icon('news')}</span>
      <div><div class="eyebrow">${esc(e.weekday || '')} ${esc(fDate(e.date))} · ${esc(e.time_et || '')} ET</div><h3>${esc(e.title)}</h3></div>
      <div class="sh-res"><b class="${e.impact === 'high' ? 'dn' : e.impact === 'medium' ? 'wn' : ''}" style="font-size:15px;text-transform:uppercase;letter-spacing:.06em">${esc(e.impact || 'low')}</b><span class="mono" data-cd="${e.t}">${cdFmt(e.t - now)}</span></div>`,
    `<div class="nums">${nbox('Kind', esc(e.kind_label || 'Other'))}${nbox('USD score', ok(e.usd_score) ? e.usd_score + ' / 100' : '—')}${nbox('Forecast', esc(e.forecast || '—'))}${nbox('Previous', esc(e.previous || '—'))}
        ${nbox('Actual', esc(e.actual || '—'))}${nbox('Surprise', e.surprise_side ? esc(e.surprise_side) + (e.usd_hint ? ' · ' + esc(e.usd_hint) : '') : '—')}${nbox('Bot blackout', e.blackout ? `${esc(e.blackout_start)}–${esc(e.blackout_end)}` : 'none')}${nbox('Killzone', e.in_killzone ? esc(e.killzone) + ' killzone' : 'outside')}</div>
      <section><h4>${icon('engine')}What the bot does</h4><p>${e.blackout ? `High-impact release: no new entries from ${esc(e.blackout_start)} to ${esc(e.blackout_end)} ET (${R.before_min} min before, ${R.after_min} min after)${e.blackout_hits_killzone ? ', which pauses part of a killzone' : ', outside the killzones, so entries are not affected'}.${R.flatten_min ? ` An open paper trade is closed ${R.flatten_min} min before the release.` : ''}` : 'Not a high-impact release: the bot trades normally.'}${/^fomc/.test(e.kind || '') && R.fomc_pm_off ? ' FOMC day: the PM killzone is off.' : ''}</p></section>
      ${e.source ? `<section><h4>${icon('sources')}Source</h4><p>${esc(e.source)}${e.url ? ` · <a class="lnk" href="${esc(e.url)}" target="_blank" rel="noopener noreferrer">open ${icon('ext')}</a>` : ''}</p></section>` : ''}`, '', 'Event');
}
// 2D radar: a 24-hour clock face (00:00 ET at the top), now at the hub, +24h at the rim; killzones as green arcs
function radarFb(el, data, onPick) {
  const W = Math.max(260, el.clientWidth || 360), H = Math.max(220, el.clientHeight || 340), wide = W > 520, foot = wide ? 0 : 50;     // the countdown sits under the dial on a phone, left of it on a wide card
  const cx = wide ? W * .62 : W / 2, cy = (H - foot) / 2 + 6, R = Math.min(wide ? W * .36 : W / 2, (H - foot) / 2) - 24, HUB = R * .1;
  const now = data.now, off = etOff(now);
  const ang = (t) => (((t + off) % 86400 + 86400) % 86400) / 86400 * Math.PI * 2 - Math.PI / 2;
  const angM = (m) => m / 1440 * Math.PI * 2 - Math.PI / 2;
  const rad = (dt) => dt <= 0 ? HUB * Math.max(0, 1 + dt / 21600) : dt >= 86400 ? R : HUB + (R - HUB) * Math.sqrt(dt / 86400);
  const pt = (a, r) => [cx + Math.cos(a) * r, cy + Math.sin(a) * r];
  const arc = (a0, a1, r) => { const [x0, y0] = pt(a0, r), [x1, y1] = pt(a1, r); return `M${x0.toFixed(1)} ${y0.toFixed(1)}A${r} ${r} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`; };
  const evs = data.events.filter(e => e.t - now > -21600 && e.t - now < 172800), next = data.events.filter(e => e.t > now).sort((a, b) => a.t - b.t)[0], ping = motionOn();
  el.innerHTML = `<div class="radar"><svg viewBox="0 0 ${W} ${H}" aria-hidden="true">
    <defs><radialGradient id="rdg" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#9c6b3c" stop-opacity=".32"/><stop offset=".75" stop-color="#2a0a52" stop-opacity=".16"/><stop offset="1" stop-color="#07030d" stop-opacity="0"/></radialGradient></defs>
    <circle cx="${cx}" cy="${cy}" r="${R}" fill="url(#rdg)" stroke="rgba(201,160,106,.2)"/>
    ${[1, 4, 12].map(h => `<circle cx="${cx}" cy="${cy}" r="${rad(h * 3600)}" fill="none" stroke="rgba(201,160,106,.12)" stroke-dasharray="3 4"/><text x="${cx + 4}" y="${cy - rad(h * 3600) + 11}" class="ax" fill="#9d8fc6">+${h}h</text>`).join('')}
    <text x="${cx + 4}" y="${cy - R + 11}" class="ax" fill="#9d8fc6">+24h</text>
    ${[0, 6, 12, 18].map(h => { const [x, y] = pt(angM(h * 60), R + 14); return `<text x="${x}" y="${y + 4}" text-anchor="middle" class="ax" fill="#c9a06a">${pad2(h)}</text>`; }).join('')}
    ${data.killzones.map(([a, b]) => `<path d="${arc(angM(a), angM(b), R + 3)}" fill="none" stroke="#7f8a52" stroke-width="4" stroke-linecap="round" opacity=".85"/><path d="M${cx} ${cy}L${pt(angM(a), R).map(v => v.toFixed(1)).join(' ')}A${R} ${R} 0 0 1 ${pt(angM(b), R).map(v => v.toFixed(1)).join(' ')}Z" fill="#7f8a52" opacity=".07"/>`).join('')}
    <line x1="${cx}" y1="${cy}" x2="${pt(ang(now), R)[0]}" y2="${pt(ang(now), R)[1]}" stroke="rgba(255,255,255,.75)" stroke-width="1.3"/>
    <circle cx="${cx}" cy="${cy}" r="${HUB}" fill="#2a0a52" stroke="rgba(255,255,255,.4)"/><text x="${cx}" y="${cy + HUB + 12}" text-anchor="middle" class="ax" fill="#cfc6ea">now · ${esc(et(now).hm)} ET</text>
    ${evs.map(e => { const dt = e.t - now, [x, y] = pt(ang(e.t), rad(dt)), c = RK[radarKind(e.kind)][0], s = e.impact === 'high' ? 7 : e.impact === 'medium' ? 5.5 : 4, op = dt < 0 ? .45 : dt > 86400 ? .4 : 1;
      return `<g class="rb" data-i="${data.events.indexOf(e)}" opacity="${op}"><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${s * 2.4}" fill="${c}" opacity=".16"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${s}" fill="${c}" stroke="#0a0514" stroke-width="1.5"/>
        ${e === next && ping ? `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${s + 6}" fill="none" stroke="${c}" opacity=".8"><animate attributeName="r" from="${s + 3}" to="${s + 16}" dur="1.8s" repeatCount="indefinite"/><animate attributeName="opacity" from=".8" to="0" dur="1.8s" repeatCount="indefinite"/></circle>` : ''}</g>`; }).join('')}
    </svg>${next ? `<div class="rd-cd"><b data-cd="${next.t}">${cdFmt(next.t - now)}</b><span>${esc(next.title)} · ${esc(et(next.t).wd)} ${esc(et(next.t).hm)} ET${next.t - now > 86400 ? ' · beyond the 24h rim' : ''}</span></div>` : `<div class="rd-cd"><span>No USD events ahead in this build.</span></div>`}</div>`;
  el.querySelector('svg').onclick = (ev) => { const g = ev.target.closest('.rb'); if (g && onPick) onPick(data.events[+g.dataset.i]); };
}
VIEWS.news = (el) => {
  const N = NEWS(), now = Date.now() / 1000;
  if (!N) { el.innerHTML = head('System · news hub', 'USD events and the bot’s blackouts', 'Scheduled releases that move the dollar and index futures, mapped onto the bot’s killzones.')
    + `<div class="card">${emptyBox('No news data in this build yet.', `The cloud monitor builds it from free sources (ForexFactory, BLS, BEA, the Fed, TreasuryDirect, RSS headlines) on every run${D.news?.error ? ': ' + esc(D.news.error) : ''}.`)}</div>`; return; }
  const E = N.events || [], days = N.days || [], H = N.headlines || [], R = botRules(), todayS = et(now).date;
  if (ARG && /^\d{4}-\d\d-\d\d$/.test(ARG)) NS.day = ARG;
  const W = E.map(e => ({ e, w: blackoutOf(e) })).filter(x => x.w), cur = W.find(x => x.w[0] <= now && now < x.w[1]), nextB = W.filter(x => x.w[0] > now).sort((a, b) => a.w[0] - b.w[0])[0];
  const next = E.filter(e => e.t > now).sort((a, b) => a.t - b.t)[0], today = days.find(d => d.is_today) || days.find(d => d.date === todayS), todayE = E.filter(e => e.date === todayS);
  const fomc = !!(today?.fomc || todayE.some(e => /^fomc/.test(e.kind || ''))), pauses = (today?.killzone_pauses || []).length || todayE.some(e => e.blackout_hits_killzone);
  // an old build (the cloud's news run has been offline since mid-October): its empty calendar must not read as "no news", so the
  // light goes amber and the headline says how old it is and where the real calendar is (night-feedsB 2026-11-18)
  const builtT = N.built ? Date.parse(N.built) / 1000 : (+N.built_t || null), oldDays = builtT ? Math.floor((now - builtT) / 86400) : null, stale = oldDays != null && oldDays >= 2;
  const s = sessionNow(), light = cur || today?.holiday ? 'r' : stale || (nextB && nextB.w[0] - now < 3600) || fomc || pauses ? 'a' : 'g';
  const hm = (t) => et(t).hm;
  const headline = stale ? [`Old news build: ${oldDays} days`, `Built ${new Date(builtT * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}, so this week’s releases may be missing here. The bots on your PC read the official calendar (BLS, Fed) themselves. The next 14 days: Pythia.`]
    : cur ? [`Blackout: ${cur.e.title}`, `No new paper entries until ${hm(cur.w[1])} ET (${R.before_min} min before, ${R.after_min} min after a high-impact release).`]
    : today?.holiday ? ['Holiday', today.summary || 'No session today.']
    : nextB && nextB.w[0] - now < 3600 ? [`Blackout in ${cdFmt(nextB.w[0] - now)}`, `${nextB.e.title} at ${nextB.e.time_et} ET: no new entries ${hm(nextB.w[0])}–${hm(nextB.w[1])}.${nextB.e.blackout_hits_killzone ? ' It pauses part of a killzone.' : ''}`]
    : fomc ? ['FOMC day', `${R.fomc_pm_off ? 'The PM killzone is off and a blackout surrounds the decision.' : 'A blackout surrounds the decision.'} ${today?.summary || ''}`]
    : pauses ? ['A blackout pauses a killzone today', today?.summary || '']
    : ['Trading normally', today?.summary || (s.wk ? 'No high-impact USD release in the way of the killzones.' : 'Weekend: the next session’s events are below.')];
  const dayCard = (d) => { const evs = E.filter(e => e.date === d.date), open = NS.day === d.date;
    return `<button type="button" class="dayc ${d.is_today ? 'today' : ''} ${d.past ? 'past' : ''} ${open ? 'on' : ''}" data-day="${esc(d.date)}"><span class="dayc-h"><b>${esc(d.label || fDate(d.date))}</b>${d.is_today ? chip('today', 'good') : ''}${d.fomc ? chip('FOMC', 'bad') : ''}${d.holiday ? chip('holiday') : ''}${d.heaviest ? chip('heaviest', 'warn') : ''}
        <span class="n">${d.n_high ? `<span class="dn">${d.n_high} high</span>` : ''}${d.n_medium ? ` · ${d.n_medium} med` : ''}${!d.n_high && !d.n_medium ? 'quiet' : ''}</span></span>
      <p>${esc(d.summary || '')}</p>
      ${(d.blackouts || []).length || (d.killzone_pauses || []).length || (d.fed_speakers || []).length ? `<span class="chips">${(d.blackouts || []).map(b => chip(`<i>blackout</i> ${esc(b)}`)).join('')}${(d.killzone_pauses || []).map(b => chip(`<i>killzone pause</i> ${esc(b)}`, 'warn')).join('')}${(d.fed_speakers || []).slice(0, 3).map(b => chip(esc(b))).join('')}</span>` : ''}
      ${open ? `<span class="evl">${evs.map(e => evRow(e, E.indexOf(e), now)).join('') || emptyBox('No events listed.', '')}</span>` : ''}</button>`; };
  const hl = NS.mm ? H.filter(h => (h.score || 0) >= 40) : H;
  const toneChip = (t) => t ? chip(esc(t), 'tone-' + String(t).replace(/\s+/g, '-')) : '';
  const srcOk = (N.sources || []).filter(x => x.ok).length;
  el.innerHTML = head(`System · news hub · built ${esc(N.built ? new Date(N.built).toLocaleString() : '—')}${N.offline ? ' · offline build' : ''}`, 'USD events, blackouts and headlines',
      `Scheduled releases that move the dollar and index futures, from free sources only, scored for USD impact and mapped onto the bot’s killzones. The bot pauses new entries ${R.before_min} min before and ${R.after_min} min after a high-impact release.`,
      `<button class="btn ghost" type="button" data-go="strategy">${icon('rules')}The rules</button>`)
    + howto('news', `<p>The <b>traffic light</b> is the bot right now: green = trading normally, amber = a blackout is coming within the hour, an FOMC day or a blackout that pauses a killzone, red = inside a blackout (no new entries) or a holiday.</p>
      <ul><li><b>Radar</b>: the next 24 hours as a clock face (00:00 ET at the top). Now is the hub; the further out a blip, the further ahead the event. Green arcs are the killzones. Big blips are high-impact releases. Tap a blip for the event.</li>
      <li><b>Events</b>: F = forecast, P = previous, A = actual. ↑ means the actual came in above the forecast. <b>USD↑ · NQ−</b> is a dollar-positive surprise, which tends to be negative for NQ; <b>USD↓ · NQ+</b> the opposite.</li>
      <li><b>USD score</b> (0-100) is how much the release usually moves the dollar. <b>Blackout</b> is the bot’s no-entry window around it; it only matters when it overlaps a killzone.</li>
      <li><b>Headlines</b> are scored for relevance; the tone chip says what the words lean to: hawkish and risk-off are negative for NQ, dovish and risk-on positive.</li></ul>`)
    + `<div class="card"><div class="tl"><div class="tl-light"><i class="r ${light === 'r' ? 'on' : ''}"></i><i class="a ${light === 'a' ? 'on' : ''}"></i><i class="g ${light === 'g' ? 'on' : ''}"></i></div>
        <div class="tl-main"><div class="eyebrow">Bot now · ${s.inkz ? esc(s.inkz[2]) : s.open ? 'session open, outside the killzones' : s.wk ? 'session closed' : 'weekend'}</div><h3>${esc(headline[0])}</h3><p>${esc(headline[1])}</p>${stale ? '<p><a class="lnk" href="pythia/">Open Pythia: the risk calendar ›</a></p>' : ''}</div></div>
      <div class="cds"><div><span>${cur ? 'Blackout ends in' : 'Next blackout'}</span><div class="cd" data-cd="${cur ? cur.w[1] : nextB ? nextB.w[0] : ''}">${cur ? cdFmt(cur.w[1] - now) : nextB ? cdFmt(nextB.w[0] - now) : '—'}</div><div class="cd-t">${cur ? esc(cur.e.title) : nextB ? `${esc(nextB.e.title)} · ${esc(nextB.e.weekday)} ${esc(hm(nextB.w[0]))}–${esc(hm(nextB.w[1]))} ET` : 'no high-impact release in the window'}</div></div>
        <div><span>Next event</span><div class="cd" data-cd="${next ? next.t : ''}">${next ? cdFmt(next.t - now) : '—'}</div><div class="cd-t">${next ? `${esc(next.title)} · ${esc(next.weekday)} ${esc(next.time_et)} ET` : 'nothing scheduled in this build'}</div></div></div></div>
    <div class="card fx-card"><div class="card-h"><h3>News radar · next 24 hours</h3><div>${fxSeg('news-radar')}</div></div>
      ${fxBox('news-radar', 'newsradar')}
      <div class="legend">${Object.entries(RK).filter(([k]) => E.some(e => radarKind(e.kind) === k)).map(([k, v]) => `<span><i class="dot2" style="background:${v[0]}"></i>${v[1]}</span>`).join('')}<span><i class="dot2" style="background:#7f8a52"></i>killzones</span></div></div>
    ${secH('Today', `<em>${esc(today?.label || fDate(todayS))}</em>`)}
    <div class="card">${today ? `<p class="lead">${esc(today.summary || '')}</p><div class="chips" style="margin-top:10px">${today.n_high ? chip(`${today.n_high} high-impact`, 'bad') : chip('no high-impact release', 'good')}${today.fomc ? chip('FOMC day', 'bad') : ''}${today.holiday ? chip('holiday') : ''}
        ${(today.blackouts || []).map(b => chip(`<i>blackout</i> ${esc(b)}`)).join('')}${(today.killzone_pauses || []).map(b => chip(`<i>killzone pause</i> ${esc(b)}`, 'warn')).join('')}${(today.fed_speakers || []).map(b => chip(esc(b))).join('')}</div>` : ''}
      <div class="evl" style="margin-top:${today ? 12 : 0}px">${todayE.map(e => evRow(e, E.indexOf(e), now)).join('') || emptyBox(today ? 'No USD events today.' : 'No events today.', s.wk ? 'The bot trades both killzones normally.' : 'Markets are closed.')}</div></div>
    ${secH('Week ahead', `<em>${plural(E.filter(e => e.t > now).length, 'event')} · ${E.filter(e => e.t > now && e.impact === 'high').length} high-impact</em>`)}
    <div class="daygrid">${days.filter(d => !d.past || d.is_today).map(dayCard).join('') || `<div class="card">${emptyBox('No days ahead in this build.', '')}</div>`}</div>
    ${secH('Headlines', `<em>${hl.length} of ${H.length}</em>`)}
    <div class="card"><div class="card-h"><h3>Market headlines · last 48 hours</h3>${segHTML('nwMm', [['all', 'All'], ['mm', 'Market-moving']], NS.mm ? 'mm' : 'all', 'sm')}</div>
      ${hl.length ? hl.map(h => `<a class="hl" href="${/^https?:\/\//i.test(h.url || '') ? esc(h.url) : '#/news'}" ${/^https?:\/\//i.test(h.url || '') ? 'target="_blank" rel="noopener noreferrer"' : ''}><span><b>${esc(h.title)}</b><small>${esc(h.source || '')} · ${h.t ? esc(et(h.t).wd + ' ' + et(h.t).hm) + ' ET' : esc(h.time_et || '')} ${toneChip(h.tone)}</small></span><span class="sc ${(h.score || 0) >= 40 ? 'hot' : ''}" title="relevance score">${h.score ?? ''}</span></a>`).join('')
        : emptyBox(H.length ? 'No market-moving headlines right now.' : 'No headlines in this build.', H.length ? 'Headlines scoring 40 or more are market-moving.' : N.offline ? 'This was an offline build: the cloud run fetches the Fed, BLS, Treasury, MarketWatch, CNBC and FX feeds.' : 'The feeds had nothing relevant in the last 48 hours.')}</div>
    ${secH('Sources', `<em>${srcOk} of ${(N.sources || []).length} live</em>`)}
    <div class="grid g2 astart"><div class="card"><div class="card-h"><h3>Source health</h3><span class="meta">free, public data only</span></div>${(N.sources || []).map(x => `<div class="src"><span class="dot ${x.ok ? '' : 'off'}"></span><span>${esc(x.name)}</span><small>${x.kind ? esc(x.kind) + ' · ' : ''}${x.ok ? plural(x.n ?? 0, 'item') : 'failed'}</small></div>`).join('') || emptyBox('No source list.', '')}</div>
      <div class="card"><div class="card-h"><h3>Notes</h3><span class="meta">built ${esc(N.built ? new Date(N.built).toLocaleString() : '—')}</span></div><ul class="list">${(N.notes || []).map(x => `<li>${esc(x)}</li>`).join('') || '<li class="mut">none</li>'}</ul>
        <div class="note">Rules used: blackout ${R.before_min} min before and ${R.after_min} min after a high-impact release${R.fomc_pm_off ? ', PM killzone off on FOMC days' : ''}${R.flatten_min ? `, open trades closed ${R.flatten_min} min before` : ''}. Times are ET (${esc(N.tz || 'America/New_York')}).</div></div></div>`;
  const openIdx = (i) => { if (E[i]) openEvent(E[i]); };
  const kzMin = (R.killzones || ['09:30-11:30', '13:30-15:30']).map(k => String(k).split('-').map(t => { const [h, m] = t.split(':').map(Number); return h * 60 + (m || 0); })).filter(a => a.length === 2 && a.every(ok));
  const e0 = et(now), ses = { open: Date.UTC(e0.y, e0.mo - 1, e0.d, 9, 30) / 1000 - etOff(now), close: Date.UTC(e0.y, e0.mo - 1, e0.d, 16, 0) / 1000 - etOff(now) };
  const radar = { now: Math.floor(now), events: E.map(e => ({ ...e, kind: radarKind(e.kind), kindRaw: e.kind })), killzones: kzMin.length ? kzMin : [[570, 690], [810, 930]], session: ses };
  fxFill('news-radar', 'newsradar', radar, { onPick: (ev) => { const i = ev ? E.findIndex(x => x.t === ev.t && x.title === ev.title) : -1; if (i >= 0) openEvent(E[i]); } }, (fb) => radarFb(fb, radar, (ev) => { const i = E.findIndex(x => x.t === ev.t && x.title === ev.title); if (i >= 0) openEvent(E[i]); }));
  el.onclick = (ev) => {
    const r = ev.target.closest('.evr[data-ev]'); if (r) { openIdx(+r.dataset.ev); return; }
    const d = ev.target.closest('.dayc[data-day]'); if (d) { NS.day = NS.day === d.dataset.day ? null : d.dataset.day; FX?.detachAll(); render(true); }
  };
  onSeg('nwMm', (v) => { NS.mm = v === 'mm'; store.set('newsMm', NS.mm); FX?.detachAll(); render(true); });
};
setInterval(() => { if (PAGE === 'news' && D && !document.hidden && !$('.sheet-wrap')) { FX?.detachAll(); render(true); } }, 60000);   // the traffic light follows the clock

// ===================================================================== SYSTEM
VIEWS.system = (el) => {
  const lv = LV(), ef = lv.equity_filter || {}, h = lv.health || {};
  const wk = litWeek(), sh = lv.shadow;
  const live = { engine: [`${stratName()} · ${lv.model_state ? String(lv.model_state).replace(/^LIT:\s*/, '').toLowerCase() : 'no state yet'}`, lv.last_run && Date.now() / 1000 - lv.last_run < 2400 ? '' : 'off'],
    eval: [lv.eval ? `${susd(lv.eval.profit)} · ${usd(lv.eval.cushion)} cushion` : 'waiting for trades', ''], cold: [ef.enabled === false ? 'filter off' : ef.on === false ? sizeWord(ef.mult ?? sizeRules().cold) + ' size now' : 'full size now', ef.on === false ? 'warn' : ''],
    risk: [`$${D.sizing?.risk_usd ?? 800} up to ${D.sizing?.risk_ref_stop ?? 20} pts${isLIT() && wk ? ' · ' + (wk.mult < 1 ? 'weekly stop: half' : `weekly stop ${wk.stops}/${wk.after}`) : ''}`, wk && wk.mult < 1 ? 'warn' : ''],
    archive: [sh ? `Liquidity Engine · shadow paper${sh.error ? ' · error' : ''}` : 'Liquidity Engine, Oct 17', sh?.error ? 'warn' : ''], strategy: [D.strategy?.chosen || D.sizing?.chosen ? 'locked ' + (D.strategy?.chosen || D.sizing.chosen) : 'locked', ''], alerts: ['keys in GitHub Secrets', ''],
    sources: [h.last_bar ? 'last bar ' + h.last_bar : 'no live bars yet', h.error ? 'warn' : ''], settings: [`3D ${fxPref()}`, ''], news: newsTile() };
  const tile = ([id, l, ic, d]) => `<button type="button" class="tile" data-go="${id}"><span class="tile-i">${icon(ic)}</span><span class="tile-t">${l}</span><span class="tile-d">${d}</span>
    ${live[id] ? `<span class="tile-live"><span class="dot ${live[id][1]}"></span>${esc(live[id][0])}</span>` : ''}<span class="tile-go">${icon('right')}</span></button>`;
  el.innerHTML = head(`System · ${esc(stratName())}`, 'Every part of the bot', `The live strategy is ${esc(stratName())}. Live from the cloud monitor and the latest backtest, readable with the PC off.`)
    + howto('system', `<p>Each tile is one part of the bot with its live state underneath. The cloud monitor runs on GitHub Actions ${isLIT() ? 'every 30 minutes, 02:00–16:25 ET,' : 'every 15 minutes in the killzones'} on market days, so this works with the PC off. It trades on paper only. <b>Archive</b> keeps the previous strategy (Liquidity Engine, Oct 17) so it can come back.</p>`)
    + `<div class="tiles">${GROUPS.find(g => g.id === 'system').pages.slice(1).map(tile).join('')}</div>
    ${secH('Research and results')}<div class="tiles">${[['results', 'Results', 'results', `${stratName()}, judged on 2026`], ['experiments', 'Experiments', 'lab', 'Every backtest with its data'],
      ['writeups', 'Write-ups', 'doc', 'Findings in plain words'], ['losses', 'Loss lab', 'loss', 'Why the bot loses'], ['evals', 'Simulated evals', 'sim', 'Odds of passing by week'], ['intraday', 'Intraday heat', 'heat', 'Weekday × hour']].map(tile).join('')}</div>`;
};
// the News tile's live line: in a blackout, the next blackout, or the next event
function newsTile() {
  const N = NEWS(); if (!N) return ['no news data yet', 'off'];
  const now = Date.now() / 1000, W = (N.events || []).map(e => ({ e, w: blackoutOf(e) })).filter(x => x.w), cur = W.find(x => x.w[0] <= now && now < x.w[1]);
  if (cur) return [`blackout · ${cur.e.title}`, 'bad'];
  const next = (N.events || []).filter(e => e.t > now).sort((a, b) => a.t - b.t)[0];
  return next ? [`next: ${next.title} in ${cdFmt(next.t - now)}`, next.t - now < 3600 && next.impact === 'high' ? 'warn' : ''] : ['no USD events ahead', ''];
}
VIEWS.engine = (el) => {
  const lv = LV(), s = sessionNow(), idx = stepIdx(lv), age = lv.last_run ? Date.now() / 1000 - lv.last_run : 1e9, lit = isLIT();
  const PD = { steps: stepLabels().slice(), idx, live: s.open && age < 2400, killzone: !!s.inkz }, pos = lv.position;
  el.innerHTML = head(`System · ${esc(stratName())} · cloud paper bot`, esc(lv.model_state || 'No state yet'), esc(lv.strategy || ''))
    + howto('engine', lit ? `<p>Every session LIT works through five steps: <b>Sweep</b> (a LIT level is taken at least 0.5 ATR deep, after an inducement swing), <b>CISD</b> (a 5-minute displacement candle and the CISD close), <b>Limit</b> (a limit at the CISD level for 30 minutes, then a 1-minute CISD), <b>Trade</b> (managing the position, breakeven at 1R, flat by 15:55) and <b>Done</b> (one trade a day).</p>
      <p>The lit step is where the cloud bot is now. It enters only 02:00–15:30 ET. It runs on paper only and never places real orders.</p>`
      : `<p>Every session the engine works through five steps: <b>Sweep</b> (price runs a liquidity pool from 08:00 ET), <b>IFVG</b> (an IFVG or CISD trigger inside a killzone), <b>Order</b> (the entry order is working), <b>Trade</b> (managing the position) and <b>Done</b> (one trade a day).</p>
      <p>The lit step is where the cloud bot is now. Outside the killzones it waits. It runs on paper only and never places real orders.</p>`)
    + `<div class="card fx-card"><div class="card-h"><h3>Pipeline · where the bot is now</h3><div>${fxSeg('engine-pipeline')}</div></div>${fxBox('engine-pipeline', 'pipeline')}${pcLine()}</div>
    <div class="grid g2"><div class="card"><div class="card-h"><h3>Position</h3><span class="meta">paper</span></div>${pos ? `<div class="kv">${Object.entries(pos).filter(([, v]) => v == null || typeof v !== 'object').slice(0, 12).map(([k, v]) => `<div><span>${esc(humanKey(k))}</span><b>${esc(typeof v === 'number' ? num(v) : v ?? '—')}</b></div>`).join('')}</div>` : emptyBox('Flat.', 'No paper position open.')}</div>
      <div class="card"><div class="card-h"><h3>Cloud monitor</h3><span class="meta">GitHub Actions</span></div><div class="kv one"><div><span>Last run</span><b>${lv.last_run ? ago(lv.last_run) : '—'}</b></div><div><span>Runs so far</span><b>${lv.runs ?? '—'}</b></div><div><span>Last bar</span><b>${esc(lv.health?.last_bar || '—')}</b></div>
        <div><span>Price</span><b>${num(lv.price)}</b></div><div><span>Mode</span><b>paper only · never places orders</b></div><div><span>Schedule</span><b>${lit ? 'every 30 min, 02:00–16:25 ET, market days' : 'every 15 min in the killzones, market days'}</b></div></div></div></div>
    <div class="grid g2"><div class="card"><div class="card-h"><h3>Today’s events</h3><span class="meta">${esc(lv.today || '')}</span></div>${feedHTML(lv.events)}</div>
      <div class="card"><div class="card-h"><h3>Latest ${lit ? 'Zlarior' : 'engine'} signals</h3><span class="meta">${lit ? 'the recent window' : 'the 20-day window'}</span></div>${sigList(lv.engine_trades)}</div></div>
    ${lit ? shadowCard() : ''}`;
  fxFill('engine-pipeline', 'pipeline', PD, {}, (fb) => pipeFb(fb, PD));
};
function evalCard(ev, RD) {
  if (!ev) return emptyBox('No eval data yet.', 'The cloud monitor starts the tracker with its first run.');
  const prog = Math.max(0, Math.min(100, ev.profit / 3000 * 100)), cush = Math.max(0, Math.min(100, ev.cushion / 2000 * 100));
  return `<div class="kv" style="margin-bottom:14px"><div><span>To the target</span><b>${usd(Math.max(0, ev.to_target))}</b></div><div><span>Max-loss floor</span><b>${usd(ev.trailing_mll)}</b></div>
      <div><span>Floor locked</span><b>${RD.locked ? '<span class="up">yes, at $50,100</span>' : 'not yet'}</b></div><div><span>Today</span><b class="${cls(RD.dayPnl)}">${susd(RD.dayPnl)}</b></div></div>
    <div class="small mut" style="display:flex;justify-content:space-between;margin-bottom:6px"><span>Progress to the $3,000 target</span><b class="mono">${num(prog, 0)}%</b></div><div class="meter good"><i style="width:${prog}%"></i></div>
    <div class="small mut" style="display:flex;justify-content:space-between;margin:14px 0 6px"><span>Cushion above the max-loss floor</span><b class="mono">${usd(ev.cushion)}</b></div><div class="meter ${cush < 35 ? 'bad' : ''}"><i style="width:${cush}%"></i></div>
    <div class="note">MFFU Builder 50K: $3,000 target; $2,000 end-of-day trailing max loss that locks at $50,100; a −$1,000 day stops trading for the day. ${ev.real ? 'Your real account, from the PC’s report.' : 'Scored on the cloud monitor’s paper trades.'}</div>`;
}
VIEWS.eval = (el) => {
  const lv = LV(), ev = lv.eval, RD = reactorData(), byDay = {}, R = realEvalNow();
  // the real 50K (night-feedsB 2026-11-18): its own closed days from the PC's post, from its real start; else the cloud's paper ledger
  if (R && R.a) (R.a.days || []).forEach(([d, v]) => { byDay[d] = (byDay[d] || 0) + v; });
  else [...(lv.ledger || [])].reverse().forEach(v => { byDay[v.day] = (byDay[v.day] || 0) + v.usd; });
  const base = R && ok(ev.balance) ? ev.balance - Object.values(byDay).reduce((a, v) => a + v, 0) : 50000;
  let eq = 0; const pts = Object.keys(byDay).sort().map(d => { eq += byDay[d]; return { x: d.slice(5), y: base + eq }; });
  const P = D.results?.periods || {};
  el.innerHTML = head('System · MFFU Builder 50K · eval tracker', ev ? `${susd(ev.profit)} of the $3,000 target` : 'Waiting for the first trade', R ? `Your real Zlarior 50K, from the PC’s report (${esc(R.ageTxt)}). Backtest odds below show what to expect.` : 'The cloud bot’s paper trades, scored with the eval rules. Backtest odds below show what to expect.')
    + howto('eval', `<p>MFFU Builder 50K rules: start at <b>$50,000</b>, pass at <b>$53,000</b>. The <b>max-loss floor</b> trails $2,000 below the best end-of-day balance and stops moving once it reaches $50,100. A day that loses $1,000 is stopped.</p>
      <p>The reactor shows the balance on the way from the floor (left) to the target (right). The backtest odds are how often an eval started on any day of the replay passed or failed within 2 weeks and within 1 month.</p>`)
    + `<div class="card fx-card"><div class="card-h"><h3>Eval reactor</h3><div>${fxSeg('eval-reactor')}</div></div>${fxBox('eval-reactor', 'reactor')}</div>
    ${isLIT() && lkCtx() ? `<div class="card"><div class="card-h"><h3>Cockpit · what the next trade does</h3><button class="chipbtn" type="button" data-go="cockpit"><span>Odds from here</span>${icon('right')}</button></div>${LK.cockpitHTML(lkCtx())}</div>` : ''}
    <div class="grid g2"><div class="card"><div class="card-h"><h3>Account</h3><span class="meta">${R ? `PC report · ${esc(R.ageTxt)}` : 'cloud paper'}</span></div>${evalCard(ev, RD)}</div>
      <div class="card"><div class="card-h"><h3>Balance by day</h3><span class="meta">dashed line = $53,000 target</span></div><div id="evC"></div></div></div>
    ${secH(`Backtest odds · ${esc(stratName())}`)}
    <div class="grid g2">${(isLIT() && P['2026 H2 (check)'] ? [['2026 YTD', '2026 (judged)'], ['2026 H2 (check)', '2026 H2 · the honest rate']] : [['2026 YTD', '2026'], ['All years', '5 years']]).map(([k, l]) => { const e = P[k]?.eval || {}; return `<div class="card"><div class="card-h"><h3>${l}</h3><span class="meta">rolling eval starts</span></div>
      <div class="kv"><div><span>Pass in 2 weeks</span><b class="up">${pct(e.within_2_weeks?.pass_pct)}</b></div><div><span>Fail in 2 weeks</span><b class="dn">${pct(e.within_2_weeks?.fail_pct)}</b></div>
      <div><span>Pass in 1 month</span><b class="up">${pct(e.within_1_month?.pass_pct)}</b></div><div><span>Fail in 1 month</span><b class="dn">${pct(e.within_1_month?.fail_pct)}</b></div>
      <div><span>Back-to-back</span><b>${e.back_to_back?.passed ?? '—'} passed · ${e.back_to_back?.failed ?? '—'} failed</b></div></div></div>`; }).join('')}</div>`;
  fxFill('eval-reactor', 'reactor', RD, {}, (fb) => reactorFb(fb, RD));
  lineChart($('#evC'), pts.length ? [{ x: R ? 'before' : 'start', y: base }, ...pts] : [], { h: 200, fmt: (v) => '$' + (v / 1000).toFixed(1) + 'k', ref: 53000,
    empty: R ? '<b>No closed trade in the PC’s report yet.</b>Its newest trades land here with each report.' : '<b>No paper trades yet.</b>The line starts at $50,000 with the cloud bot’s first trade.' });
};
// ===================================================================== ACCOUNTS: where the bot trades (data.json "accounts", engine/accounts.py)
//   one section per account: the MFFU 50K eval on the PC bot (from its heartbeat) and the cloud paper ledger ("Paper (cloud)")
const ACCS = () => (D?.accounts || []).filter(a => a && a.id);
const AS = { sel: store.get('acc.sel', null), f: 'all', fa: 'all', open: new Set(), shown: 30 };
const PV_MNQ = 2;                                     // $ per point per micro (MNQ)
const accBadge = (a) => { const b = a.badge || 'PAPER'; return `<span class="badge acc-b ${b === 'LIVE' ? 'live' : b === 'SIM' ? 'sim' : 'paper'}">${b === 'LIVE' ? '<i class="acc-live"></i>' : ''}${esc(b)}</span>`; };
const hbAge = (c) => { if (!c || !c.t) return null; return Math.max(0, Math.round(Date.now() / 1000 - c.t)); };
const fAge = (s) => s == null ? '—' : s < 90 ? `${s} s ago` : s < 5400 ? `${Math.round(s / 60)} min ago` : s < 172800 ? `${Math.round(s / 3600)} h ago` : `${Math.round(s / 86400)} days ago`;
const fDur = (s) => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60); return h ? `${h} h ${String(m).padStart(2, '0')} min` : `${m} min`; };
function accConn(a) {
  const c = a.conn || {};
  if (a.source === 'cloud') return { dot: '', text: `Cloud paper twin · last run ${fAge(hbAge(c))}`, ok: true };
  if (!c.present) return { dot: 'off', text: 'PC bot not reporting', ok: false };
  // an account from the PC's status post (every 15 min): its age is the post's, quiet after 30 min (the ZEUS card's rule, night-feedsB)
  const rt = a.live ? +(window.LIVE?.raw?.reporter?.t || 0) : 0, age = rt ? hbAge({ t: Math.max(rt, +c.t || 0) }) : hbAge(c);
  const live = age != null && age < (rt ? 30 : 20) * 60;
  return { dot: c.silent ? 'bad' : live ? '' : 'warn', ok: live && !c.silent,
    text: `${live && !c.silent ? 'Connected' : c.silent ? 'Silent' : 'Last heard'} · ${rt ? 'PC reported' : 'heartbeat'} ${fAge(age)}${c.host ? ' · ' + esc(c.host) : ''}${a.broker_account ? ' · ' + esc(a.broker_account) : ''}` };
}
function accNow(a) { const lv = LV(); const last = (lv.bars || []).slice(-1)[0]; return ok(lv.price) ? +lv.price : last ? +last[4] : null; }
// the window LIT may enter in (02:00-15:30 ET from the strategy) for the empty-state line
function accWindowLine() {
  const w = litWin()[0] || [120, 930], e = et(Date.now() / 1000), m = e.h * 60 + e.mi, wk = ['Sat', 'Sun'].includes(e.wd);
  if (wk) return `Weekend: the next session opens Sunday 18:00 ET; first LIT entries possible from ${hmM(w[0])} ET Monday.`;
  if (m < w[0] || m >= 1080) return `Watching for LIT setups — first entries possible from ${hmM(w[0])} ET.`;
  if (m < w[1]) return `Watching for LIT setups — entries allowed until ${hmM(w[1])} ET (1 trade a day).`;
  return `Entries are done for today (window ${hmM(w[0])}–${hmM(w[1])} ET). The next window opens ${hmM(w[0])} ET.`;
}
// ---- visuals: target ring, room gauge, session pips, daily-loss meter
function ringSVG(frac, label, sub, k = 'good') {
  const r = 46, C = 2 * Math.PI * r, f = Math.max(0, Math.min(1, frac || 0)), id = uid('rg');
  return `<div class="acc-ring"><svg viewBox="0 0 120 120" width="120" height="120" role="img" aria-label="${esc(label)} ${esc(sub)}">
    <defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--accent-2)"/><stop offset="1" stop-color="var(--${k === 'bad' ? 'bad' : 'good'})"/></linearGradient></defs>
    <circle cx="60" cy="60" r="${r}" fill="none" stroke="var(--surface-3)" stroke-width="10"/>
    <circle cx="60" cy="60" r="${r}" fill="none" stroke="url(#${id})" stroke-width="10" stroke-linecap="round" stroke-dasharray="${(C * f).toFixed(1)} ${C.toFixed(1)}" transform="rotate(-90 60 60)" class="acc-arc"/>
    <text x="60" y="58" text-anchor="middle" class="acc-rt">${esc(label)}</text><text x="60" y="76" text-anchor="middle" class="acc-rs">${esc(sub)}</text></svg></div>`;
}
function gaugeSVG(frac, label, sub) {
  const f = Math.max(0, Math.min(1, frac || 0)), a0 = Math.PI, a = a0 - f * Math.PI, R = 46, cx = 60, cy = 64;
  const pt = (ang, rr = R) => [cx + rr * Math.cos(ang), cy - rr * Math.sin(ang)];
  const [x0, y0] = pt(a0), [x1, y1] = pt(0), [xa, ya] = pt(a), [nx, ny] = pt(a, R - 16);
  const col = f < 0.35 ? 'var(--bad)' : f < 0.6 ? 'var(--warn)' : 'var(--good)';
  return `<div class="acc-ring"><svg viewBox="0 0 120 120" width="120" height="120" role="img" aria-label="${esc(label)} ${esc(sub)}">
    <path d="M${x0} ${y0} A${R} ${R} 0 0 1 ${x1} ${y1}" fill="none" stroke="var(--surface-3)" stroke-width="10" stroke-linecap="round"/>
    ${f > 0.005 ? `<path d="M${x0} ${y0} A${R} ${R} 0 0 1 ${xa.toFixed(2)} ${ya.toFixed(2)}" fill="none" stroke="${col}" stroke-width="10" stroke-linecap="round" class="acc-arc"/>` : ''}
    <line x1="${cx}" y1="${cy}" x2="${nx.toFixed(2)}" y2="${ny.toFixed(2)}" stroke="var(--ink)" stroke-width="2.4" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="4" fill="var(--ink)"/>
    <text x="60" y="92" text-anchor="middle" class="acc-rt">${esc(label)}</text><text x="60" y="108" text-anchor="middle" class="acc-rs">${esc(sub)}</text></svg></div>`;
}
function pipsHTML(ev) {
  const n = ev.sessions || 10, s = ev.session || 0;
  return `<div class="acc-pips" aria-label="Session ${s} of ${n}">${Array.from({ length: Math.max(n, Math.min(s, 20)) }, (_, i) => `<i class="${i + 1 < s ? 'done' : i + 1 === s ? 'cur' : ''}${i >= n ? ' over' : ''}"></i>`).join('')}</div>`;
}
// ---- the account header: balance, P&L, eval visuals
function accHeader(a) {
  const c = accConn(a), ev = a.eval, p = a.pnl || {};
  const evHTML = ev ? (() => {
    const prog = ev.profit / (ev.target_balance - ev.start_balance), room = ev.room, roomF = room / (ev.mll || 2000), dllF = (ev.dll_used || 0) / (ev.dll || 1000);
    return `<div class="acc-vis">
        ${ringSVG(prog, prog >= 1 ? 'PASSED' : pct(Math.max(0, prog) * 100), ev.profit >= 0 ? `${usd(ev.to_target)} to go` : `${usd(-ev.profit)} below start`, ev.profit < 0 ? 'bad' : 'good')}
        ${gaugeSVG(roomF, usd(room), 'room to the floor')}</div>
      <div class="kv acc-kv"><div><span>Target</span><b>${usd(ev.target_balance)}</b></div><div><span>Max-loss floor</span><b>${usd(ev.floor)}${ev.locked ? ' <span class="up small">locked</span>' : ''}</b></div>
        <div><span>Started at</span><b>${usd(ev.start_balance + (ev.prior || 0))}</b></div><div><span>Eval status</span><b class="${ev.status === 'passed' ? 'up' : ev.status === 'failed' ? 'dn' : ''}">${esc(ev.status || '—')}</b></div></div>
      <div class="acc-row"><span>Session <b>${ev.session ?? '—'}</b>${ok(ev.sessions) ? ` of ${ev.sessions}` : ''}</span><span class="mut small">${esc(ev.clock_text || '')}</span></div>${ok(ev.sessions) ? pipsHTML(ev) : ''}
      <div class="acc-row" style="margin-top:12px"><span>Daily loss used</span><b class="mono ${dllF >= 0.6 ? 'dn' : ''}">${usd(ev.dll_used)} <span class="mut">/ ${usd(ev.dll)}</span></b></div>
      <div class="meter ${dllF >= 0.6 ? 'bad' : dllF >= 0.3 ? '' : 'good'}"><i style="width:${Math.min(100, dllF * 100).toFixed(1)}%"></i></div>`;
  })() : '';
  return `<div class="card acc-head ${a.badge === 'LIVE' ? 'is-live' : ''}">
    <div class="acc-top"><div class="acc-id"><div class="eyebrow">${esc([a.firm, a.plan].filter(Boolean).join(' · '))}</div><h3>${esc(a.name)}</h3></div>${accBadge(a)}</div>
    <div class="pcline acc-conn"><span class="dot ${c.dot}"></span><span>${c.text}</span>${a.kill ? '<span class="badge bad">KILL SWITCH</span>' : ''}${a.source === 'pc' && a.running === false ? '<span class="badge warn">bot stopped</span>' : ''}</div>
    <div class="acc-bal"><span class="mut small">Balance${a.source === 'cloud' ? ' · paper' : ''}</span><b data-count="${ev ? ev.balance : 0}" data-fmt="$">${ev ? usd(ev.balance) : '—'}</b></div>
    <div class="acc-pnl">${[['Today', p.today], ['This week', p.week], ['Since start', a.live && ev && ok(ev.profit) ? ev.profit : p.since_start]].map(([l, v]) => `<div><span>${l}</span><b class="${cls(v)}">${susd(v)}</b></div>`).join('')}</div>
    ${evHTML}
    ${a.source === 'pc' && a.live && !(a.conn || {}).has_detail ? `<div class="note">From your PC’s status report (every 15 min): balance, drawdown left, today and its newest trades. An open trade shows on Home’s ZEUS card and the bot’s tab.</div>`
      : a.source === 'pc' && !(a.conn || {}).has_detail ? `<div class="note acc-warn">${(a.conn || {}).present ? 'The PC bot is reporting, but without its positions and orders yet.' : 'No report from the PC yet: these are the cloud’s copy, not your account’s live numbers.'}</div>` : ''}
  </div>`;
}
// ---- the open position
function accPosition(a) {
  const pos = a.position;
  if (!pos || !pos.side) {
    return `<div class="card"><div class="card-h"><h3>Position</h3><span class="meta">${pos && pos.note ? esc(pos.note) : 'flat'}</span></div>
      <div class="acc-empty">${icon('radar')}<div><b>No open position</b><span>${esc(accWindowLine())}</span></div></div>${armedLine()}</div>`;
  }
  const d = pos.side === 'LONG' ? 1 : -1, px = accNow(a), q = pos.qty || 0, stop0 = pos.stop0 ?? pos.stop, risk0 = Math.abs(pos.entry - stop0);
  const riskNow = Math.max(0, (pos.entry - pos.stop) * d) * q * PV_MNQ, rr = risk0 ? Math.abs(pos.target - pos.entry) / risk0 : null;
  const unr = ok(px) ? (px - pos.entry) * d * q * PV_MNQ : null, unrR = ok(px) && risk0 ? (px - pos.entry) * d / risk0 : pos.unrealized_r;
  const toStop = ok(px) ? Math.abs(px - pos.stop) : null, toTgt = ok(px) ? Math.abs(pos.target - px) : null;
  const lo = Math.min(pos.stop, stop0, pos.target), hi = Math.max(pos.stop, stop0, pos.target), at = (v) => ((v - lo) / (hi - lo || 1) * 100).toFixed(1);
  const edge = (v) => +at(v) < 18 ? ' el' : +at(v) > 82 ? ' er' : '';
  return `<div class="card acc-pos ${d === 1 ? 'L' : 'S'}"><div class="card-h"><h3>Open position</h3><span class="meta">${a.source === 'cloud' ? 'paper' : esc(a.broker_account || '')}</span></div>
    <div class="acc-ptop"><span class="side-i ${d === 1 ? 'L' : 'S'}">${icon(d === 1 ? 'long' : 'short')}</span>
      <div class="acc-pm"><b class="${d === 1 ? 'up' : 'dn'}">${pos.side}</b> <b>${q} MNQ</b><span class="mut small">@ ${num(pos.entry)} · in the trade <span data-since="${pos.entry_t}">${fDur(Date.now() / 1000 - pos.entry_t)}</span> · since ${et(pos.entry_t).hm} ET</span></div>
      <div class="acc-pr"><b class="${cls(unr)}">${unr == null ? '—' : susd(unr)}</b><span class="${cR(unrR)} small">${fR(unrR)}</span></div></div>
    <div class="acc-ladder" aria-hidden="true"><i class="z" style="left:${Math.min(at(pos.stop), at(pos.target))}%;width:${Math.abs(at(pos.target) - at(pos.stop))}%"></i>
      <span class="m st${edge(pos.stop)}" style="left:${at(pos.stop)}%"><em>SL ${num(pos.stop)}</em></span><span class="m en${edge(pos.entry)}" style="left:${at(pos.entry)}%"><em>${pos.be ? 'IN = SL' : 'IN'} ${num(pos.entry)}</em></span>
      <span class="m tg${edge(pos.target)}" style="left:${at(pos.target)}%"><em>TP ${num(pos.target)}</em></span>${ok(px) && px >= lo && px <= hi ? `<span class="m px" style="left:${at(px)}%"></span>` : ''}</div>
    <div class="nums">${nbox('Stop now', num(pos.stop))}${nbox('Target', num(pos.target))}${nbox('$ at risk now', pos.be ? '<strong class="up">$0 (BE)</strong>' : usd(riskNow))}${nbox('Planned risk', usd(risk0 * q * PV_MNQ) + (rr ? ` · ${num(rr, 1)}R` : ''))}
      ${nbox('To the stop', toStop == null ? '—' : num(toStop, 2) + ' pts')}${nbox('To the target', toTgt == null ? '—' : num(toTgt, 2) + ' pts')}${nbox('Breakeven', pos.be ? '<strong class="up">done</strong>' : 'at +1R')}${nbox('Target from', esc(pos.target_label || 'VIX band'))}</div>
    <div class="tcbox acc-tc" id="accTC"></div>
    <div class="note">Live P&amp;L uses the cloud’s last NQ price (Yahoo NQ=F${ok(LV().last_run) ? ', ' + fAge(Math.round(Date.now() / 1000 - LV().last_run)) : ''}); the broker’s own numbers are in NinjaTrader.${pos.broker ? ` Broker: ${esc(pos.broker.status || '')}, ${pos.broker.filled ?? '—'} filled${pos.broker.instrument ? ' ' + esc(pos.broker.instrument) : ''}.` : ''}</div></div>`;
}
// ---- today's orders as a timeline (PC: the routed ledger; cloud: the paper entries / exits)
function accOrderItems(a) {
  const out = [];
  for (const o of a.orders || []) {
    if (a.source === 'cloud') { out.push({ t: o.t, k: o.side === 'exit' ? 'exit' : 'fill', h: o.side === 'exit' ? 'Exit (paper)' : 'Entry (paper)', s: o.text }); continue; }
    const side = o.side;
    if (side === 'buy' || side === 'sell') {
      out.push({ t: o.t, k: o.ok === false ? 'bad' : 'sent', h: `Market ${side.toUpperCase()} ${o.qty ?? ''} MNQ sent`, s: o.ok === false ? `Refused: ${esc(o.error || 'not routed')}` : `model entry ${num(o.entry)}` });
      if (o.filled) out.push({ t: o.t, k: 'fill', h: `Filled ${o.filled} @ ${num(o.fill_px)}`, s: ok(o.entry) && ok(o.fill_px) ? `slippage ${num((o.fill_px - o.entry) * (side === 'buy' ? 1 : -1), 2)} pts vs the model` : '' });
      if (o.filled || o.bracket) out.push({ t: o.t, k: o.bracket === false ? 'bad' : 'bracket', h: o.bracket === false ? 'Stop / target NOT confirmed' : 'Stop + target placed', s: `SL ${num(o.stop)} · TP ${num(o.target)}${o.error ? ' · ' + esc(o.error) : ''}` });
      else if (o.note || o.error) out.push({ t: o.t, k: 'warn', h: 'Waiting for the fill', s: esc(o.note || o.error) });
    } else if (side === 'modify') {
      out.push({ t: o.t, k: o.ok === false ? 'bad' : 'be', h: o.reason === 'BE' ? 'Stop moved to breakeven' : 'Stop moved', s: `new stop ${num(o.stop)}${o.ok === false ? ' · broker refused: ' + esc(o.error || '') : ''}` });
    } else if (side === 'exit') {
      out.push({ t: o.exit_t || o.t, k: (o.pnl || 0) > 0 ? 'win' : (o.pnl || 0) < 0 ? 'loss' : 'exit', h: `Exit · ${esc(o.reason || '')}`, s: `${ok(o.pnl) ? susd(o.pnl) : ''}${o.qty ? ' · ' + o.qty + ' MNQ' : ''}${o.error ? ' · ' + esc(o.error) : ''}`, usd: o.pnl });
    }
  }
  return out.sort((x, y) => (x.t || 0) - (y.t || 0));
}
const OK_IC = { sent: 'right', fill: 'check', bracket: 'risk', be: 'flag', win: 'long', loss: 'short', exit: 'minus', bad: 'close', warn: 'clock' };
function accOrders(a) {
  const it = accOrderItems(a);
  return `<div class="card"><div class="card-h"><h3>Today’s orders</h3><span class="meta">${esc(LV().today || '')} · times ET</span></div>
    ${it.length ? `<ol class="acc-tl">${it.map(x => `<li class="${x.k}"><span class="acc-ti">${icon(OK_IC[x.k] || 'info')}</span><span class="acc-tm mono">${x.t ? et(x.t).hm : ''}</span><span class="acc-tb"><b>${x.h}</b>${x.s ? `<span>${x.s}</span>` : ''}</span></li>`).join('')}</ol>`
      : `<div class="acc-empty">${icon('clock')}<div><b>No orders yet today</b><span>${esc(accWindowLine())}</span></div></div>`}</div>`;
}
// ---- equity, calendar, stats
function accEquity(el, a) {
  // profit vs the plan's $50,000 start (the eval's prior P&L, e.g. -$100, is the first point); dashed = the +$3,000 target
  const ev = a.eval, sb = ev ? ev.start_balance : 0; let eq = ev ? (ev.prior || 0) : 0;
  const pts = (a.days || []).map(([d, v]) => { eq += v; return { x: d.slice(5), y: eq, tip: `<b>${fDate(d)}</b><span>${susd(v)} · balance ${usd(sb + eq)}</span>` }; });
  lineChart(el, pts.length ? [{ x: 'start', y: ev ? (ev.prior || 0) : 0, tip: `<b>Start</b><span>balance ${usd(sb + (ev?.prior || 0))}</span>` }, ...pts] : [], { h: 190, fmt: kfmt, ref: ev ? ev.target_balance - sb : null,
    empty: '<b>No closed trades yet.</b>The curve starts with the first closed trade on this account.' });
}
function accCalendar(a) {
  const days = new Map((a.days || []).map(([d, v]) => [d, v])), today = et(Date.now() / 1000).date;
  const first = (a.days || [])[0]?.[0] || today, months = [];
  let [y, m] = today.split('-').map(Number);
  for (let i = 0; i < 3; i++) { months.unshift([y, m]); if (`${y}-${pad2(m)}` <= first.slice(0, 7)) break; m--; if (!m) { m = 12; y--; } }
  const mx = Math.max(1, ...[...days.values()].map(Math.abs));
  return `<div class="acc-cal">${months.map(([yy, mm]) => {
    const n = new Date(Date.UTC(yy, mm, 0)).getUTCDate(), cells = [];
    for (let d = 1; d <= n; d++) { const dt = new Date(Date.UTC(yy, mm - 1, d)), wd = dt.getUTCDay(); if (wd === 0 || wd === 6) continue; cells.push([`${yy}-${pad2(mm)}-${pad2(d)}`, wd, d]); }
    const lead = cells.length ? cells[0][1] - 1 : 0, sum = cells.reduce((s, c) => s + (days.get(c[0]) || 0), 0);
    return `<div class="acc-m"><div class="acc-mh"><b>${MONTHS[mm - 1]} ${yy}</b><span class="${cls(sum)}">${susd(sum)}</span></div><div class="acc-wd">${['M', 'T', 'W', 'T', 'F'].map(x => `<span>${x}</span>`).join('')}</div>
      <div class="acc-grid">${'<i class="pad"></i>'.repeat(lead)}${cells.map(([k, , d]) => { const v = days.get(k), a2 = v == null ? 0 : 0.18 + 0.7 * Math.min(1, Math.abs(v) / mx);
        return `<i class="${v == null ? '' : v > 0 ? 'w' : v < 0 ? 'l' : 'z'}${k === today ? ' now' : ''}${k > today ? ' fut' : ''}" style="--a:${a2.toFixed(2)}" title="${k}${v == null ? '' : ' · ' + susd(v)}"><em>${d}</em>${v != null ? `<small>${kusd(v)}</small>` : ''}</i>`; }).join('')}</div></div>`;
  }).join('')}</div>`;
}
function accStats(a) {
  const s = a.stats || {}, st = s.streak;
  return `<div class="stats acc-stats">
    ${statBox('Win rate', s.win_pct != null ? pct(s.win_pct) : '—', `${s.wins ?? 0} wins · ${s.losses ?? 0} losses · ${s.n ?? 0} trades`)}
    ${statBox('Profit factor', s.pf != null ? fPF(s.pf) : '—', `net ${susd(s.net)}`, cls(s.net))}
    ${statBox('Avg win', s.avg_win != null ? usd(s.avg_win) : '—', `avg loss ${s.avg_loss != null ? usd(s.avg_loss) : '—'}`, 'up')}
    ${statBox('Streak', st ? `${st.n} ${st.kind === 'W' ? 'win' : st.kind === 'L' ? 'loss' : 'BE'}${st.n === 1 ? '' : st.kind === 'L' ? 'es' : 's'}` : '—', `best win run ${s.best_win_streak ?? 0}`, st?.kind === 'W' ? 'up' : st?.kind === 'L' ? 'dn' : '')}
    ${statBox('Best day', s.best_day ? susd(s.best_day[1]) : '—', s.best_day ? fDate(s.best_day[0]) : 'no days yet', 'up')}
    ${statBox('Worst day', s.worst_day ? susd(s.worst_day[1]) : '—', s.worst_day ? fDate(s.worst_day[0]) : `max drawdown ${susd(s.max_dd)}`, s.worst_day && s.worst_day[1] < 0 ? 'dn' : '')}</div>`;
}
// ---- past trades of every account (filter: outcome, account); a row opens the LIT reason and the chart button
function accTrade(a, t) {
  const rp = tradeAt(t.entry_t);
  return { ...t, acc: a.id, acc_name: a.name, exit_price: t.exit_px ?? null, report: rp?.report || null, chart: rp?.chart || null, trigger: t.trigger || 'LIT', risk_usd: null };
}
function accTradeRow(x, i) {
  const be = Math.abs(x.r || 0) < .05 && Math.abs(x.pnl || 0) < 50, open = AS.open.has(x.acc + ':' + x.entry_t), rp = x.report || {};
  const why = [x.swept?.length ? `Swept ${x.swept.map(esc).join(', ')}` : '', x.grade ? `grade ${esc(x.grade)}` : '', x.cause ? `loss cause: ${esc(x.cause)}` : ''].filter(Boolean);
  return `<div class="acc-tr ${open ? 'open' : ''}" data-i="${i}"><button type="button" class="trade ${x.pnl > 0 ? 'win' : be ? 'be' : 'loss'}" aria-expanded="${open}">
      <span class="side-i ${x.side === 'LONG' ? 'L' : 'S'}">${icon(x.side === 'LONG' ? 'long' : 'short')}</span>
      <span class="tmain"><span class="ttop"><b>${esc(fDate(x.day))}</b><span class="mut">${x.entry_t ? et(x.entry_t).hm + ' ET' : ''}</span><span class="sidetxt ${x.side === 'LONG' ? 'up' : 'dn'}">${esc(x.side)}</span></span>
        <span class="chips">${chip(`${x.qty ?? '—'} MNQ${x.risk_pts != null ? ` <i>·</i> ${num(x.risk_pts, 1)} pt stop` : ''}`)}${x.exit ? chip(esc(x.exit), x.exit === 'TARGET' ? 'good' : x.exit === 'STOP' ? 'bad' : '') : ''}</span>${AS.fa === 'all' && ACCS().length > 1 ? `<span class="small mut acc-an">${esc(x.acc_name)}</span>` : ''}</span>
      <span class="tres"><b class="${cls(x.pnl)}">${susd(x.pnl)}</b><span class="${cR(x.r)}">${fR(x.r)}</span></span>${icon('down', 'acc-chev')}</button>
    ${open ? `<div class="acc-td"><div class="nums">${nbox('Entry', num(x.entry))}${nbox('Stop', num(x.stop))}${nbox('Target', num(x.target))}${x.exit_px != null ? nbox('Exit', num(x.exit_px)) : ''}${x.mfe != null ? nbox('Best point', fR(x.mfe)) : ''}${x.exit_t ? nbox('Closed', et(x.exit_t).hm + ' ET') : ''}</div>
      ${why.length ? `<section><h4>${icon('info')}Why Zlarior took it</h4><p>${why.join(' · ')}</p></section>` : ''}
      ${rp.why ? `<section><h4>${icon('info')}Report</h4><ul class="list">${rp.why.map(w => `<li>${esc(w)}</li>`).join('')}</ul></section>` : ''}
      ${rp.result ? `<section><h4>${icon('check')}Result</h4><p>${esc(rp.result)}</p></section>` : ''}
      ${!why.length && !rp.why ? `<div class="note">No Zlarior report for this trade yet: the replay export writes one after the next data refresh.</div>` : ''}
      <div class="acc-ta">${tcAvail(x) ? `<button class="btn sm" type="button" data-acc-chart="${i}">${icon('chart')}Chart</button>` : '<span class="small mut">No chart: the recent bars do not cover this day.</span>'}${x.report ? `<button class="btn sm ghost" type="button" data-acc-rep="${i}">${icon('doc')}Full report</button>` : ''}</div></div>` : ''}</div>`;
}
function accTrades(el) {
  const all = ACCS().flatMap(a => (a.trades || []).map(t => accTrade(a, t)));
  let rows = all.filter(x => (AS.fa === 'all' || x.acc === AS.fa) && (AS.f === 'all' || (AS.f === 'win' ? x.pnl > 0 : x.pnl < 0)));
  rows.sort((p, q) => (q.entry_t || 0) - (p.entry_t || 0));
  const net = rows.reduce((s, x) => s + (x.pnl || 0), 0);
  el.innerHTML = `<div class="card-h"><h3>Past trades</h3><span class="meta">${plural(rows.length, 'trade')} · ${susd(net)}</span></div>
    <div class="toolbar acc-tbar">${segHTML('accF', [['all', 'All'], ['win', 'Wins'], ['loss', 'Losses']], AS.f)}${ACCS().length > 1 ? `<span id="accFa"></span>` : ''}</div>
    <div class="tlist acc-list">${rows.slice(0, AS.shown).map((x, i) => accTradeRow(x, i)).join('') || emptyBox(all.length ? 'No trades match.' : 'No closed trades yet.', all.length ? 'Pick another filter.' : 'Closed trades of every account land here, newest first, with the LIT reason and a chart.')}</div>
    ${rows.length > AS.shown ? `<div class="more"><button class="btn ghost" type="button" id="accMore">Show ${Math.min(30, rows.length - AS.shown)} more</button></div>` : ''}`;
  onSeg('accF', (v) => { AS.f = v; AS.shown = 30; accTrades(el); });
  if (ACCS().length > 1) dropdown($('#accFa', el), [['all', 'All accounts'], ...ACCS().map(a => [a.id, a.name])], AS.fa, (v) => { AS.fa = v; AS.shown = 30; accTrades(el); });
  $('#accMore', el)?.addEventListener('click', () => { AS.shown += 30; accTrades(el); });
  el.querySelector('.acc-list').onclick = (e) => {
    const c = e.target.closest('[data-acc-chart]'), r = e.target.closest('[data-acc-rep]');
    if (c) { openChart(rows[+c.dataset.accChart]); return; }
    if (r) { openSheet(rows[+r.dataset.accRep]); return; }
    const b = e.target.closest('.acc-tr > .trade'); if (!b) return;
    const x = rows[+b.parentElement.dataset.i], k = x.acc + ':' + x.entry_t;
    AS.open.has(k) ? AS.open.delete(k) : AS.open.add(k); accTrades(el);
  };
}
// ---- the account picker (one chip per account) and the page
function accPick(list, cur) {
  return `<div class="acc-pick" role="tablist">${list.map(a => { const p = a.pnl || {}, ev = a.eval;
    return `<button type="button" role="tab" class="acc-pc ${a.id === cur.id ? 'on' : ''}" data-acc="${esc(a.id)}" aria-selected="${a.id === cur.id}">
      <span class="acc-pt"><b>${esc(a.name)}</b>${accBadge(a)}</span><span class="acc-pv">${ev ? usd(ev.balance) : '—'}</span><span class="acc-ps ${cls(p.today)}">${susd(p.today)} today${a.position?.side ? ' · <span class="wn">in a trade</span>' : ''}</span></button>`; }).join('')}</div>`;
}
VIEWS.accounts = (el) => {
  const list = ACCS();
  if (!list.length) { el.innerHTML = head('Accounts', 'No accounts yet', '') + emptyBox('No account data in this build.', 'The cloud monitor adds the accounts on its next run (data.json “accounts”).'); return; }
  const cur = list.find(a => a.id === (ARG || AS.sel)) || list[0];
  el.innerHTML = head('Accounts · where the bot trades', esc(cur.name), cur.source === 'cloud' ? 'The cloud monitor’s paper ledger, scored with the MFFU 50K rules. It never places orders.'
      : 'What the PC bot routed to this account through NinjaTrader: the position, today’s orders and every closed trade. Read-only: this page never places or changes an order.')
    // the PC detail panel (orders, feed, poll) needs the PC's full live.json: an account from its status post shows its note instead
    + accPick(list, cur) + (cur.source === 'pc' && !cur.error && !(cur.live && !(cur.conn || {}).has_detail) ? '<div id="lpAcc" class="lp-slot"></div>' : '')
    + (cur.error ? `<div class="card"><b>This account could not be read.</b><div class="note">${esc(cur.error)}</div></div>` : accHeader(cur) + accPosition(cur) + accOrders(cur)
      + `<div class="grid g2 astart"><div class="card"><div class="card-h"><h3>Equity</h3><span class="meta">${cur.eval ? 'profit vs ' + usd(cur.eval.start_balance) + ' · dashed = +' + usd(cur.eval.target_balance - cur.eval.start_balance) + ' target' : 'cumulative'}</span></div><div id="accEq"></div></div>
        <div class="card"><div class="card-h"><h3>Daily P&amp;L</h3><span class="meta">green = profit day</span></div>${accCalendar(cur)}</div></div>`
      + secH('Stats · ' + esc(cur.name)) + accStats(cur))
    + `<div class="card" id="accTrades"></div>`
    + howto('accounts', `<p>One section per account: tap a name at the top to switch. <b>LIVE</b> = a real (eval) account through NinjaTrader, <b>SIM</b> = a NinjaTrader simulation account, <b>PAPER</b> = no broker at all.</p>
      <ul><li><b>Ring</b>: progress to the +$3,000 target ($53,000). <b>Gauge</b>: room above the trailing max-loss floor ($2,000 below the best end-of-day balance, locked at $50,100).</li>
      <li><b>Session N of 10</b>: the two-week eval clock (the owner’s goal: pass within 2 weeks). <b>Daily loss used</b>: today’s closed loss vs the $1,000 soft daily limit.</li>
      <li>The PC account updates with the PC’s heartbeat (every 5 min) and the cloud run (every 15 min), so it can be up to ~20 min behind NinjaTrader.</li></ul>`);
  lpMount($('#lpAcc'), 'accounts');
  if (!cur.error) {
    accEquity($('#accEq'), cur);
    const p = cur.position;
    if (p && p.side) { const px = accNow(cur), d1 = p.side === 'LONG' ? 1 : -1, r0 = Math.abs(p.entry - (p.stop0 ?? p.stop)) || 1;
      const t = { day: LV().today, entry_t: p.entry_t, side: p.side, entry: p.entry, stop: p.stop0 ?? p.stop, target: p.target, qty: p.qty, exit: null,
        pnl: ok(px) ? (px - p.entry) * d1 * (p.qty || 0) * PV_MNQ : 0, r: ok(px) ? (px - p.entry) * d1 / r0 : null, be_t: p.be ? Date.now() / 1000 : null, target_label: p.target_label };
      if (tcAvail(t)) tcMount($('#accTC'), t); else $('#accTC').innerHTML = '<div class="note">The chart draws once the cloud’s recent bars cover the entry.</div>'; }
  }
  accTrades($('#accTrades'));
  el.querySelector('.acc-pick').onclick = (e) => { const b = e.target.closest('[data-acc]'); if (!b) return; AS.sel = b.dataset.acc; store.set('acc.sel', AS.sel); AS.fa = 'all';
    if (ARG) location.hash = '#/accounts'; else render(true); };
};
// time in trade ticks without a redraw
setInterval(() => { $$('[data-since]').forEach(s => { s.textContent = fDur(Date.now() / 1000 - +s.dataset.since); }); }, 30000);
// the compact card on Today: one line per account
function accountsCard() {
  const list = ACCS();
  if (!list.length) return '';
  return `<div class="card acc-card"><div class="card-h"><h3>Accounts</h3><button class="chipbtn" type="button" data-go="accounts"><span>Open</span>${icon('right')}</button></div>
    <div class="acc-lines">${list.map(a => { const c = accConn(a), p = a.pnl || {}, pos = a.position;
      return `<a class="acc-line" href="#/accounts/${encodeURIComponent(a.id)}"><span class="dot ${c.dot}"></span><span class="acc-ln"><b>${esc(a.name)}</b><span class="small mut">${pos?.side ? `<span class="${pos.side === 'LONG' ? 'up' : 'dn'}">${pos.side} ${pos.qty ?? ''} MNQ</span>` : 'flat'} · ${a.eval ? `session ${a.eval.session ?? '—'} of ${a.eval.sessions}` : ''}</span></span>
        ${accBadge(a)}<span class="acc-lv"><b>${a.eval ? usd(a.eval.balance) : '—'}</b><span class="small ${cls(p.today)}">${susd(p.today)}</span></span></a>`; }).join('')}</div></div>`;
}
// LIT's own size rules (weekly stop, Monday rule): on Risk & Sizing
function litRulesHTML() {
    const wk = litWeek(), mon = litMonday(), L = D.strategy?.lit || {};
    return `<div class="grid g2"><div class="card"><div class="eyebrow">Weekly stop · now</div>
          <div style="margin:10px 0 14px"><b style="font-size:26px;font-weight:800" class="${wk && wk.mult < 1 ? 'wn' : 'up'}">${wk ? (wk.mult < 1 ? sizeWord(wk.mult).toUpperCase() + ' SIZE' : 'FULL SIZE') : 'FULL SIZE'}</b></div>
          <div class="kv"><div><span>Stop-outs this week</span><b>${wk ? `${wk.stops} of ${wk.after}` : '—'}</b></div><div><span>Week</span><b>${esc(wk?.week || '—')}</b></div></div>
          <p class="small mut" style="margin:10px 0 0">After ${L.wk_stop ? L.wk_stop[0] : 2} STOP exits in a calendar week (Mon–Fri), the rest of that week trades at ${L.wk_stop ? sizeWord(L.wk_stop[1]) : 'half'} size (rounded down once, at least 1 micro). Monday starts at full size again. Counted from the cloud paper ledger.</p></div>
        <div class="card"><div class="eyebrow">Monday rule</div><div style="margin:10px 0 14px"><b style="font-size:22px;font-weight:800">${L.monday === false ? 'OFF' : esc(mon?.text || 'Applies on Mondays')}</b></div>
          <p class="small mut">On Monday, once the session has taken Friday’s high, only shorts; once it has taken Friday’s low, only longs. A skipped setup leaves the day free for another.</p></div></div>`;
}
VIEWS.cold = (el) => {
  const lit = isLIT(), c = D.cold || {}, cfg = c.config || {}, now = c.now || LV().equity_filter || {}, win = c.window || [], R = sizeRules(), lb = R.lb, thr = R.thr, word = sizeWord(R.cold);
  const mx = Math.max(1, ...win.map(x => Math.abs(x.r))), pos = Math.max(2, Math.min(98, 50 + (now.sum_r || 0) / Math.max(6, Math.abs(now.sum_r || 0)) * 48));
  el.innerHTML = head(lit ? 'Archive · Liquidity Engine · cold-streak filter' : 'System · cold-streak filter', `${word[0].toUpperCase() + word.slice(1)} size when the last ${lb} signals sum ≤ ${num(thr, 1)}R`, `Every signal is still traded, so the bot keeps its 2-4 setups a week. In a cold streak it trades at ${word} size.`,
      lit ? `<button class="btn ghost" type="button" data-go="archive">${icon('archive')}Archive</button>` : '')
    + (lit ? `<div class="ownr">${icon('archive')}<span><b>${esc(ARCH)}.</b> The cold-streak filter belongs to the previous strategy; it still sizes its paper shadow. ${esc(stratName())} has no cold-streak filter: its size rule is the weekly stop (System → Risk &amp; Sizing).</span></div>` : '')
    + howto('cold', `<p>The bot adds up the results (in R) of the last ${lb} finished signals. If the sum is ${num(thr, 1)}R or less, the next trades are taken at <b>${word} size</b>; once it turns positive, it goes back to full size.</p>
      <ul><li>The slider shows where the sum is now: left = cold, right = warm.</li><li>The bars are those ${lb} results, oldest to newest.</li><li>The line is the same sum through 2026: below the dashed line = ${word} size.</li></ul>
      <p>Skipping trades in a cold streak tested better on paper but paused trading for 14 weeks, so the bot trades smaller instead of stopping.</p>`)
    + `<div class="grid g3"><div class="card"><div class="eyebrow">Right now</div>
        <div style="display:flex;align-items:center;gap:10px;margin:10px 0 16px"><b style="font-size:26px;font-weight:800" class="${now.on === false ? 'wn' : 'up'}">${now.enabled === false ? 'FILTER OFF' : now.on === false ? sizeWord(now.mult ?? R.cold).toUpperCase() + ' SIZE' : 'FULL SIZE'}</b></div>
        <div style="position:relative;height:10px;border-radius:99px;background:linear-gradient(90deg,color-mix(in srgb,var(--warn) 55%,transparent),var(--surface-3) 50%,color-mix(in srgb,var(--good) 55%,transparent))">
          <i style="position:absolute;left:50%;top:-4px;bottom:-4px;width:2px;background:var(--ink-2)"></i><b style="position:absolute;left:${pos}%;top:50%;width:18px;height:18px;border-radius:50%;background:#fff;transform:translate(-50%,-50%);box-shadow:0 0 0 4px color-mix(in srgb,var(--accent) 40%,transparent)"></b></div>
        <div class="small mut mono" style="display:flex;justify-content:space-between;margin:8px 0 14px"><span>cold</span><span>${num(thr, 1)}R</span><span>warm</span></div>
        <div class="kv"><div><span>Sum of the last ${now.n ?? lb}</span><b class="${cls(now.sum_r)}">${fR(now.sum_r)}</b></div><div><span>Size</span><b>×${num(now.mult ?? 1, 2)}</b></div></div><div class="note">${esc(now.reason || '')}</div></div>
      <div class="card span2"><div class="card-h"><h3>The window · last ${win.length} finished signals</h3><span class="meta">oldest → newest</span></div>
        ${win.length ? `<div class="rbars">${win.map(x => `<div class="rbar" title="${esc(x.day || '')} ${fR(x.r)}"><i class="${x.r >= 0 ? 'pos' : 'neg'}" style="height:${Math.abs(x.r) / mx * 50}%;${x.r >= 0 ? 'bottom:50%' : 'top:50%'}"></i></div>`).join('')}</div>` : emptyBox('No signals yet.', '')}</div></div>
    <div class="card"><div class="card-h"><h3>Rolling ${lb}-signal sum · 2026 replay${lit ? ' of the old engine' : ''}</h3><span class="meta">below the dashed line = ${word} size</span></div><div id="cdC">${lit ? skLines(5) : ''}</div></div>`;
  // the rolling sum over the strategy's own replay trades: the live bundle, or (archived) the engine's stored run
  const drawRoll = (TT) => { const T = [...TT].sort((a, b) => (a.entry_t || 0) - (b.entry_t || 0)), roll = T.map((t, i) => ({ t, s: T.slice(Math.max(0, i - lb), i).reduce((a, x) => a + (x.r || 0), 0) })).filter(x => x.t.day.startsWith('2026'));
  lineChart($('#cdC'), roll.map(x => ({ x: x.t.day.slice(5), y: x.s, tip: `<b>${x.t.day}</b><span>prior ${lb}: ${fR(x.s)}</span><span>${x.t.half ? 'reduced size' : 'full size'} · ${fR(x.t.r)}</span>` })), { h: 220, fmt: (v) => (v > 0 ? '+' : '') + v.toFixed(0) + 'R', ref: thr, color: 'var(--accent-2)' }); };
  if (!lit) drawRoll(D.trades || []);
  else if (LAB().archive_baseline) getRun(LAB().archive_baseline).then(still((run) => drawRoll(run.T))).catch(still((e) => { $('#cdC').innerHTML = failBox(e); }));
};
// LIT's sizing (engine/lit.py qty_for): $risk up to the reference stop, risk x ref / stop beyond it, micros = budget / (stop x $2)
// rounded down, at most 40, none under 1 micro; the weekly stop halves it (one rounding, floor 1); fast_eval moves the reference to 40
function litMicros(stop, ref, mult = 1) {
  const S = D.strategy || {}, pr = S.params || {}, risk = pr.risk_usd ?? 800, maxM = pr.max_micros ?? 40;
  const budget = stop <= ref ? risk : risk * ref / stop, base = Math.max(0, Math.min(maxM, Math.floor(budget / (stop * 2))));
  const m = mult >= 1 || base < 1 ? base : Math.max(1, Math.floor(base * mult));
  return { budget, base, m, usd: m * stop * 2 };
}
function litRisk(el) {
  const S = D.strategy || {}, pr = S.params || {}, ls = S.lit_sizing || {}, L = S.lit || {}, mode = ls.mode || 'normal';
  const ref = pr.risk_ref_stop ?? 20, fref = ls.fast_ref_stop ?? 40, risk = pr.risk_usd ?? 800, wkm = L.wk_stop ? L.wk_stop[1] : 0.5, wkn = L.wk_stop ? L.wk_stop[0] : 2;
  const lo = L.min_stop ?? 8, hi = (L.max_stop ?? 80) + 8, st = Math.max(lo, Math.min(hi, store.get('rkStopL', 40)));
  el.innerHTML = head(`System · ${esc(stratName())} · risk & sizing`, 'Size follows the stop', `Full $${risk} risk up to a ${ref}-pt stop; wider stops risk $${risk} × ${ref} ÷ stop. MNQ micros at $2 a point, at most ${pr.max_micros ?? 40}. Sizing mode now: <b>${esc(mode)}</b>.`)
    + howto('risk', `<p>LIT’s stop sits 1 tick beyond the sweep extreme (planned 8 to 80 points; the 1-minute fill can widen it to about 88), so its size changes every trade. The bot sizes every trade from it:</p>
      <ul><li>Up to a ${ref}-point stop the budget is <b>$${risk}</b>. Wider stops get less: $${risk} × ${ref} ÷ stop (a 40-point stop gets ${usd(litMicros(40, ref).budget)}).</li>
      <li>Micros = budget ÷ (stop × $2), rounded down, at most ${pr.max_micros ?? 40}; under 1 micro = no trade.</li>
      <li><b>Weekly stop</b>: after ${wkn} stop-outs in a calendar week, ${sizeWord(wkm)} size for the rest of that week (rounded down once, at least 1 micro).</li>
      <li><b>Fast-eval</b> (a switch, ${mode === 'fast_eval' ? '<b>on</b>' : 'off'}): the full $${risk} up to a ${fref}-point stop, for faster evals with many more fails.</li>
      <li>No cold-streak filter and no late-entry rule: those belonged to the previous strategy (System → Archive).</li></ul><p>Move the slider and flip the switches to try any trade.</p>`)
    + `<div class="card"><div class="card-h"><h3>Calculator</h3></div>
      <div style="display:flex;align-items:center;gap:14px;margin:6px 0 14px"><span class="small mut">Stop</span><input type="range" id="rkS" min="${lo}" max="${hi}" step="0.25" value="${st}" aria-label="Stop points"><b class="mono" id="rkV" style="min-width:86px;text-align:right"></b></div>
      <div class="rk-sw"><label class="small">Weekly stop (${sizeWord(wkm)})<input type="checkbox" class="switch" id="rkW"></label><label class="small">Fast-eval (${fref}-pt reference)<input type="checkbox" class="switch" id="rkF" ${mode === 'fast_eval' ? 'checked' : ''}></label></div>
      <div class="calc" id="rkO"></div></div>
    <div class="card"><div class="card-h"><h3>Size by stop</h3><span class="meta">micros · $ at risk</span></div><div class="tw"><table class="ht"><tr><th>Stop</th><th class="c hide-sm">Budget</th><th class="c">Normal</th><th class="c">Weekly stop</th><th class="c">Fast-eval</th></tr>
      ${[8, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80].map(s => { const f = litMicros(s, ref), w = litMicros(s, ref, wkm), x = litMicros(s, fref);
        const cell = (z) => `<td class="v">${z.m || '—'}<span class="dl">${z.m ? usd(z.usd) : 'no trade'}</span></td>`; return `<tr><td class="mono"><b>${s} pts</b></td><td class="v hide-sm">${usd(f.budget)}</td>${cell(f)}${cell(w)}${cell(x)}</tr>`; }).join('')}</table></div>
      <p class="card-d" style="margin:10px 0 0">Each cell: micros, and below it the $ at risk at the stop (micros × stop × $2). Weekly stop = ${sizeWord(wkm)} size after ${wkn} stop-outs in the week; fast-eval is ${mode === 'fast_eval' ? 'ON' : 'off'} in the live settings.</p></div>
    ${secH('Loss rules now')}${litRulesHTML()}`;
  const upd = () => { const s = +$('#rkS').value, z = litMicros(s, $('#rkF').checked ? fref : ref, $('#rkW').checked ? wkm : 1); store.set('rkStopL', s);
    $('#rkV').textContent = num(s, 2) + ' pts'; $('#rkS').style.setProperty('--fill', (s - lo) / (hi - lo) * 100 + '%');
    $('#rkO').innerHTML = `<div><span>Budget</span><b>${usd(z.budget)}</b></div><div><span>Size rule</span><b>${$('#rkW').checked ? sizeWord(wkm) + ' (weekly stop)' : 'full'}</b></div><div><span>Micros</span><b class="${z.m ? '' : 'dn'}">${z.m || '0 · no trade'}</b></div>
      <div><span>$ at risk</span><b>${usd(z.usd)}</b></div><div><span>At 1.5R</span><b>${susd(z.usd * 1.5)}</b></div><div><span>8R bank</span><b class="up">${susd(z.usd * 8)}</b></div>`; };
  $('#rkS').oninput = upd; $('#rkW').onchange = upd; $('#rkF').onchange = upd; upd();
}
VIEWS.risk = (el) => {
  if (isLIT()) { litRisk(el); return; }
  const R = sizeRules(), st = store.get('rkStop', 40), rules = [['rkC', `Cold streak (${sizeWord(R.cold)})`, R.cold], ...(R.late != null ? [['rkL', `Late entry (${sizeWord(R.late)})`, R.late]] : []), ['rkT', `Trending day (${sizeWord(R.trend)})`, R.trend]];
  el.innerHTML = head('System · risk & sizing', 'Size follows the stop', `Full $${R.risk} risk up to a ${R.ref}-pt stop; wider stops risk $${R.risk} × ${R.ref} ÷ stop. MNQ micros at $2 a point, at most 40.`)
    + howto('risk', `<p>The stop sits beyond the sweep’s high or low, so its size changes. The bot sizes every trade from it:</p>
      <ul><li>Up to a ${R.ref}-point stop the budget is <b>$${R.risk}</b>. Wider stops get less: $${R.risk} × ${R.ref} ÷ stop (a 40-point stop gets ${usd(microsFor(40).budget)}).</li>
      <li>Micros = budget ÷ (stop × $2), rounded down, at most 40.</li>
      <li>Then the size rules: <b>${sizeWord(R.cold)}</b> size in a cold streak${R.late != null ? `, <b>${sizeWord(R.late)}</b> size on a late entry (the 15-minute structure has already turned)` : ''} and <b>${sizeWord(R.trend)}</b> size on a trending day. They multiply, round down once, and never go below 1 micro.</li></ul><p>Move the slider and flip the switches to try any trade.</p>`)
    + `<div class="card"><div class="card-h"><h3>Calculator</h3></div>
      <div style="display:flex;align-items:center;gap:14px;margin:6px 0 14px"><span class="small mut">Stop</span><input type="range" id="rkS" min="10" max="60" step="0.25" value="${st}" aria-label="Stop points"><b class="mono" id="rkV" style="min-width:86px;text-align:right"></b></div>
      <div class="rk-sw">${rules.map(([id, l]) => `<label class="small">${l}<input type="checkbox" class="switch" id="${id}"></label>`).join('')}</div>
      <div class="calc" id="rkO"></div></div>
    <div class="card"><div class="card-h"><h3>Size by stop</h3><span class="meta">micros · $ at risk</span></div><div class="tw"><table class="ht"><tr><th>Stop</th><th class="c hide-sm">Budget</th><th class="c">Full</th><th class="c">Cold</th>${R.late != null ? '<th class="c">Late</th>' : ''}<th class="c">Cold + late</th></tr>
      ${[10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60].map(s => { const f = microsFor(s), c = microsFor(s, R.cold), l = R.late != null ? microsFor(s, R.late) : null, cl = microsFor(s, R.cold * (R.late ?? 1));
        const cell = (z) => `<td class="v">${z.m}<span class="dl">${usd(z.usd)}</span></td>`; return `<tr><td class="mono"><b>${s} pts</b></td><td class="v hide-sm">${usd(f.budget)}</td>${cell(f)}${cell(c)}${l ? cell(l) : ''}${cell(cl)}</tr>`; }).join('')}</table></div>
      <p class="card-d" style="margin:10px 0 0">Each cell: micros, and below it the $ at risk at the stop (micros × stop × $2). Cold = ${sizeWord(R.cold)} size${R.late != null ? `, late = ${sizeWord(R.late)} size` : ''}; a trending day halves again.</p></div>`;
  const upd = () => { const s = +$('#rkS').value; let m = 1; rules.forEach(([id, , k]) => { if ($('#' + id).checked) m *= k; }); const z = microsFor(s, m); store.set('rkStop', s);
    $('#rkV').textContent = num(s, 2) + ' pts'; $('#rkS').style.setProperty('--fill', (s - 10) / 50 * 100 + '%');
    $('#rkO').innerHTML = `<div><span>Budget</span><b>${usd(z.budget)}</b></div><div><span>Size rules</span><b>${m >= 1 ? 'full' : '×' + num(m, 3).replace(/0+$/, '').replace(/\.$/, '')}</b></div><div><span>Micros</span><b class="${z.m ? '' : 'dn'}">${z.m || '0 · pass'}</b></div>
      <div><span>$ at risk</span><b>${usd(z.usd)}</b></div><div><span>At 1.5R</span><b>${susd(z.usd * 1.5)}</b></div><div><span>5R bank</span><b class="up">${susd(z.usd * 5)}</b></div>`; };
  $('#rkS').oninput = upd; rules.forEach(([id]) => { $('#' + id).onchange = upd; }); upd();
};
// the locked strategy in plain words (the owner asked for it on the public site). Every number comes from data.json:
// live_model.json via `strategy` (label, lock date + note, params, cold-streak filter, size rules) and the stored runs
// (the live strategy = the run library's baseline, the previous lock as a comparison). The wording of the steps lives here.
const prevLock = () => RUNS_().filter(r => r.id !== baseId() && (/^live[_-]/i.test(r.id) || r.family === 'baseline')).sort((a, b) => String(b.id).localeCompare(String(a.id)))[0] || null;
function lockNoteHTML(t) {
  // file names in the note become links to the published write-ups ("research/writeups/risk-summary.md" -> Risk summary)
  const plainT = String(t).replace(/\bcold_size\s*([\d.]+)/g, (m, v) => `${sizeWord(+v)} size in cold streaks`).replace(/\blate_mult\s*([\d.]+)/g, (m, v) => `${sizeWord(+v)} size on late entries`);
  return esc(plainT).replace(/(?:research\/writeups\/)?([\w.-]+\.md)\b/g, (m, f) => { const slug = docByFile()[f], d = slug && allDocs().find(x => x.slug === slug);
    return d ? `<a class="lnk" href="${docLink(slug)}">${esc(d.title.split(':')[0])}</a>` : esc(f.replace(/\.md$/, '').replace(/[-_]/g, ' ')); });
}
function litStrategy(el) {
  const S = D.strategy || {}, P = D.results?.periods || {}, L = S.lit || {}, name = stratName(), mode = (S.lit_sizing || {}).mode || 'normal';
  const cols = [['2026', P['2026 YTD']], ['H1 (picked on)', P['2026 H1 (picked on)']], ['H2 (check)', P['2026 H2 (check)']], ['2021-25 (reference)', P['2021-25 (reference)']]].filter(([, p]) => p);
  const ev = (p, k, w) => { const e = (p.eval || {})[w] || {}; return pct(e[k]); };
  const rows = [['Trades a week', (p) => num(p.per_week, 1)], ['Profit factor', (p) => fPF(p.pf)], ['Net profit', (p) => susd(p.net)], ['Per month', (p) => susd(p.per_month ?? perMonth(p.net, p.from, p.to))],
    ['Max drawdown', (p) => usd(p.max_dd)], ['Eval pass / fail in 2 weeks', (p) => `${ev(p, 'pass_pct', 'within_2_weeks')} / ${ev(p, 'fail_pct', 'within_2_weeks')}`],
    ['Eval pass / fail in 1 month', (p) => `${ev(p, 'pass_pct', 'within_1_month')} / ${ev(p, 'fail_pct', 'within_1_month')}`]];
  const r = md(S.rules_md || '');
  el.innerHTML = head(`System · strategy${S.chosen ? ` · locked ${esc(fDate(S.chosen))}` : ''}`, esc(name), 'The exact rules the bot trades (STRATEGY.md), judged on 2026: picked on Jan–Jun, checked on Jul–Oct.',
      `<button class="btn ghost" type="button" data-go="results">${icon('results')}Results</button>`)
    + `<div class="card"><div class="card-h"><h3>Version</h3>${chip('locked', 'good')}</div><div class="kv one">
        <div><span>Version</span><b>${esc(S.label || name)}</b></div><div><span>Locked on</span><b>${esc(fDate(S.chosen) || '—')}</b></div>
        <div><span>Loss rules</span><b>Monday rule ${L.monday ? 'on' : 'off'} · weekly stop ${L.wk_stop ? `on (${L.wk_stop[0]} stop-outs → ${sizeWord(L.wk_stop[1])} size)` : 'off'}</b></div>
        <div><span>Sizing mode</span><b>${esc(mode)}${mode === 'normal' ? ' (fast-eval / safe-eval switches off)' : ''}</b></div>
        <div><span>Account</span><b>MFFU Builder 50K eval · paper only</b></div></div>
        ${S.lock_note ? `<p class="lead" style="margin-top:12px">${lockNoteHTML(S.lock_note)}</p>` : ''}</div>
    ${cols.length ? `${secH('How it has done')}<div class="card"><div class="card-h"><h3>Zlarior replay of these settings</h3><span class="meta">real CME NQ futures · costs included</span></div>
      <div class="tw"><table class="ht"><tr><th>Number</th>${cols.map(([l]) => `<th class="c">${esc(l)}</th>`).join('')}</tr>${rows.map(([l, f]) => `<tr><td class="k">${l}</td>${cols.map(([, p]) => `<td class="v">${f(p)}</td>`).join('')}</tr>`).join('')}</table></div>
      <p class="card-d" style="margin-top:10px">Expect the H2 rate, not the full-year rate: H1 was tuned, H2 was not. 2021-25 has no 1-minute data, so it is a reference line only.</p></div>` : ''}
    ${secH('The rules, word for word')}<div class="card"><article class="md">${r.html || '<p class="mut">STRATEGY.md is not in this build.</p>'}</article></div>
    ${D.archive ? `${secH('Previous strategy')}<a class="card doc" href="#/archive"><div class="find"><div class="doc-meta">${stChip('archive')}<span>locked ${esc(fDate(D.archive.strategy?.chosen || '2026-10-17'))}</span></div><h4>${esc(ARCH)}</h4>
      <p>The Liquidity Engine traded until 2026-10-18 and keeps running as a paper shadow. Its rules, numbers, files and the steps to switch back are in the Archive.</p></div></a>` : ''}`;
}
VIEWS.strategy = (el) => {
  if (isLIT() && D.strategy?.rules_md) { litStrategy(el); return; }
  const S = D.strategy || {}, pr = S.params || {}, R = sizeRules(), b = baseMeta(), prev = prevLock(), P = D.results?.periods || {};
  const label = S.label || D.sizing?.label || 'Liquidity Engine', chosen = S.chosen || D.sizing?.chosen || '';
  const name = label.split(' (')[0], rest = label.includes('(') ? label.slice(label.indexOf('(') + 1).replace(/\)\s*$/, '') : '';
  // headline numbers: the stored live-strategy run (2026 / 2021-25); without it the 5-year export (2026 YTD / all years)
  const fromP = (p) => { if (!p) return {}; const e = p.eval || {}; const w2 = e.within_2_weeks || {}, m1 = e.within_1_month || {};
    return { tpw: p.per_week, pf: p.pf, net: p.net, per_month: perMonth(p.net, p.from, p.to), dd: p.max_dd, p10: w2.pass_pct, f10: w2.fail_pct, dec10: ok(w2.pass_pct) ? w2.pass_pct + (w2.fail_pct || 0) : null, p20: m1.pass_pct, f20: m1.fail_pct, n: p.trades }; };
  const fromRun = sp(b, '2026').n != null;
  const cols = fromRun ? [['2026', sp(b, '2026'), prev && sp(prev, '2026')], ['2021-25', sp(b, '2021-25'), prev && sp(prev, '2021-25')]] : [['2026', fromP(P['2026 YTD'])], ['5 years', fromP(P['All years'])]];
  const hl = [['Trades a week', 'tpw', (v) => num(v, 1), 'none', DF.n1, (x) => ok(x.tpw) && !inFreq(x.tpw) ? 'dn' : ''], ['Profit factor', 'pf', fPF, 'hi', DF.pf, (x) => (x.pf ?? 0) >= 1 ? 'up' : 'dn'],
    ['Net profit', 'net', susd, 'hi', DF.money, (x) => cls(x.net)], ['Per month', 'per_month', susd, 'hi', DF.money, (x) => cls(x.per_month)], ['Max drawdown', 'dd', usd, 'hi', DF.money, () => 'dn'],
    ['Eval pass in 2 weeks', 'p10', pct, 'hi', DF.pp, () => 'up'], ['Eval fail in 2 weeks', 'f10', pct, 'lo', DF.pp, () => 'dn'], ['Evals decided in 2 weeks', 'dec10', pct, 'hi', DF.pp, () => ''],
    ['Eval pass in 1 month', 'p20', pct, 'hi', DF.pp, () => 'up'], ['Eval fail in 1 month', 'f20', pct, 'lo', DF.pp, () => 'dn']];
  const be = R.beTrend ? `<b>+1R</b> (+${num(R.beTrend, 0)}R on trending days)` : '<b>+1R</b>';
  const steps = [
    ['Sweep', `From <b>08:00 ET</b> the bot waits for price to run a <b>liquidity pool</b>: an old high or low where other traders’ stop orders sit. That sweep arms the setup.`],
    ['Trigger', `Only inside the New York <b>killzones</b>, 09:30–11:30 and 13:30–15:30 ET, it enters on the turn: an <b>inverted fair value gap (IFVG)</b> or a <b>change in state of delivery (CISD)</b>.`],
    ['Stop', `The stop goes just <b>beyond the high or low of the sweep</b>, 10 to 60 points away, never at a fixed distance. A wider stop means a smaller size, so the risk stays the same or less.`],
    ['Target', `The nearest <b>major liquidity pool at least 1.5R away</b>, banking the profit at <b>5R</b> when that pool is farther. ${pr.use_fallback === false ? '<b>No major pool, no trade.</b>' : ''}`],
    ['Manage', `Stop to breakeven at ${be}. Out after <b>30 minutes</b> if the trade is not yet +0.5R; out on a <b>giveback</b> (a +0.5R trade that closes back through the entry); <b>flat by 15:55</b>. At most <b>${R.maxDay} trade${R.maxDay === 1 ? '' : 's'} a day</b>, done for the day after a winner.`]];
  const sizeRows = [[`Up to a ${R.ref}-point stop`, `$${R.risk} of risk`], ['Wider stops', `$${R.risk} × ${R.ref} ÷ stop`], ['Micros', 'risk ÷ (stop × $2), rounded down, at most 40'],
    ['Trending market', `${sizeWord(R.trend)} size`], ...(R.late != null ? [['Late entry (the 15-minute structure has already turned)', `${sizeWord(R.late)} size`]] : []),
    [`Cold streak (the last ${R.lb} finished signals sum to ${num(R.thr, 1)}R or less)`, `${sizeWord(R.cold)} size`], ['Together', 'the size rules multiply and round down once, never below 1 micro']];
  el.innerHTML = head(`System · strategy${chosen ? ` · ${S.locked === false ? 'set' : 'locked'} ${esc(fDate(chosen))}` : ''}`, esc(name), esc(rest),
      `<button class="btn ghost" type="button" data-go="results">${icon('results')}5-year results</button>`)
    + howto('strategy', `<p>This page is the strategy the bot trades, written in plain words. It changes only when a new version is locked; every change must first beat it in 2026 <b>and</b> in 2021-25 in the Lab.</p>
      <ul><li><b>R</b> = one unit of risk: +2R made twice what the trade risked.</li><li><b>Killzones</b> = the two windows of the New York session when the bot may enter.</li>
      <li>The numbers at the bottom are the backtest of exactly these settings on real NQ futures data, costs included${prev ? ', with the change against the previous lock under each value' : ''}.</li></ul>`)
    + `<div class="card"><div class="card-h"><h3>Version</h3>${S.locked === false ? chip('not locked', 'warn') : chip('locked', 'good')}</div><div class="kv one">
        <div><span>Version</span><b>${esc(name)}</b></div><div><span>Locked on</span><b>${esc(fDate(chosen) || '—')}</b></div>
        <div><span>Market</span><b>${esc(S.sym || 'NQ')} futures, traded as MNQ micros ($2 a point)</b></div><div><span>Account</span><b>MFFU Builder 50K eval · paper only</b></div></div>
        ${S.lock_note ? `<p class="lead" style="margin-top:12px">${lockNoteHTML(S.lock_note)}</p>` : ''}</div>
    ${secH('What it trades')}
    <div class="card"><p class="lead">The bot trades <b>NQ</b>, the Nasdaq-100 futures, with <b>MNQ micro</b> contracts. It looks for one thing: price running the stops above an old high or below an old low (a <b>sweep</b>), then turning. It trades that turn back toward the next big pool of orders on the other side.</p>
      <p class="lead">It trades at most ${R.maxDay} time${R.maxDay === 1 ? '' : 's'} a day and aims for <b>2-4 setups a week</b>. It is paper only: it never places a real order.</p></div>
    ${secH('The five steps')}
    <div class="steps5 wide">${steps.map(([t, d], i) => `<div class="step"><span class="step-n">${i + 1}</span><b>${t}</b><span>${d}</span></div>`).join('')}</div>
    ${secH('Size')}
    <div class="grid g2 astart"><div class="card"><div class="card-h"><h3>How much it risks</h3></div><div class="kv one">${sizeRows.map(([k, v]) => `<div><span>${k}</span><b>${v}</b></div>`).join('')}</div></div>
      <div class="card"><div class="card-h"><h3>Micros by stop</h3><span class="meta">full · cold${R.late != null ? ' · late' : ''}</span></div><div class="tw"><table class="ht"><tr><th>Stop</th><th class="c">Risk</th><th class="c">Full</th><th class="c">Cold</th>${R.late != null ? '<th class="c">Late</th>' : ''}</tr>
        ${[15, 20, 30, 40, 50, 60].map(st => `<tr><td class="mono"><b>${st} pts</b></td><td class="v">${usd(microsFor(st).budget)}</td><td class="v">${microsFor(st).m}</td><td class="v">${microsFor(st, R.cold).m}</td>${R.late != null ? `<td class="v">${microsFor(st, R.late).m}</td>` : ''}</tr>`).join('')}</table></div>
        <div class="hero-links" style="margin-top:12px"><button class="chipbtn" type="button" data-go="risk">${icon('risk')}<span>Size calculator</span></button></div></div></div>
    ${secH('How it has done')}
    <div class="card"><div class="card-h"><h3>Backtest of these settings</h3><span class="meta">real CME NQ futures · costs included</span></div>
      ${prev ? `<p class="card-d">The small number under each value is the change against the previous lock (<a class="lnk" href="${runLink(prev.id)}">${esc(prev.title || prev.id)}</a>); green is better.</p>` : ''}
      <div class="tw"><table class="ht"><tr><th>Number</th>${cols.map(([l]) => `<th class="c">${l}</th>`).join('')}</tr>${hl.map(([l, k, f, bt, dfm, c]) => `<tr><td class="k">${l}</td>${cols.map(([, x, pv]) => `<td class="v ${c(x)}">${f(x[k])}${pv ? dlt(x[k], pv[k], dfm, bt, '') : ''}</td>`).join('')}</tr>`).join('')}</table></div>
      <div class="hero-links" style="margin-top:14px"><button class="chipbtn" type="button" data-go="trades">${icon('trades')}<span>Every trade</span></button><button class="chipbtn" type="button" data-go="run" data-arg="${esc(baseId())}">${icon('lab')}<span>The stored run</span></button>
        ${prev ? `<button class="chipbtn" type="button" data-go="compare" data-arg="${esc(baseId() + ',' + prev.id)}">${icon('compare')}<span>Compare with the previous lock</span></button>` : ''}<button class="chipbtn" type="button" data-go="experiments">${icon('variants')}<span>What tried to beat it</span></button></div></div>
    ${secH('Rules that never change')}
    <div class="card"><ul class="list"><li>Futures data only: TradingView CME NQ1! for every test, never CFDs.</li><li>Paper only: the bot never arms live trading.</li><li><b>2-4 setups a week</b>; no filter that pauses trading for weeks.</li>
      <li>The stop goes beyond the sweep extreme, never at a fixed distance; size follows the stop.</li><li>Every change is judged on 2026 and on 2021-25 and adopted only if it holds in both.</li>
      <li>MFFU evals should be decided within 2 weeks, and no pass should take more than 3 weeks.</li></ul></div>`;
};
VIEWS.alerts = (el) => {
  const P = LV().push || {};
  el.innerHTML = head('System · notifications', 'A notification for every trade', 'Free notifications to this Home Screen app: one when a trade is entered, and the same one turns into the result when it ends. Tap Allow once; the rest is automatic.')
    + `<div class="card" id="pushCardN">${pushShell()}</div>
    <div class="grid g2 astart"><div class="card"><div class="card-h"><h3>What you get</h3></div><ul class="list">
      <li><b>Entry</b>: “LONG · MFFU 50K” · “Entered 4 MNQ”.</li>
      <li><b>Result</b>: the same notification becomes “+$1,812”, “−$366”, “$0 breakeven” or “+$212 closed 15:55”.</li>
      <li>The account: <b>Paper</b> for the cloud paper bot, the NinjaTrader account (e.g. <b>Sim101</b>) for the PC bot. Each trade is notified once, even when both run.</li>
      <li>Nothing else pushes. The PC bot going silent and eval-timing changes show here in <a href="#/activity">Activity</a>.</li></ul>
      <div class="note">The cloud paper bot checks every 30 min (market days 02:00–16:25 ET), so its notices come up to ~30 min after the fill; the PC bot’s within seconds.</div></div>
      <div class="card"><div class="card-h"><h3>How it works</h3><span class="meta">free, no keys to copy</span></div><div class="kv one">
        <div><span>Cloud</span><b>${P.configured ? `${P.devices || 0} phone${P.devices === 1 ? '' : 's'} on · ${esc(P.sender || '')}` : 'makes its key on the next run'}</b></div>
        <div><span>PC bot</span><b>${P.pc_linked ? 'linked (gets the key from the cloud, sealed to the PC)' : 'not linked (needs the PC heartbeat on)'}</b></div>
        <div><span>Relay</span><b>${P.relay?.topic ? 'ntfy.sh topic (passes the phone’s subscription to the cloud)' : '—'}</b></div>
        <div><span>Telegram / Discord</span><b>${P.chat ? 'on (LE_ALERTS_CHAT)' : 'off: the app notifies instead'}</b></div></div>
        <div class="note">Step by step and troubleshooting: docs/NOTIFICATIONS.md in the repo.</div></div></div>`;
  pushFill('pushCardN');
};
VIEWS.sources = (el) => {
  const m = D.results?.meta || {}, lv = LV(), h = lv.health || {}, L = LAB(), docs = D.docs || {};
  const row = (k, v) => `<div><span>${k}</span><b>${v}</b></div>`;
  el.innerHTML = head('System · data sources', 'Where every number comes from', 'Backtests use TradingView CME futures exports only. The live paper feed is Yahoo NQ=F. This site is static: the cloud monitor rebuilds it every run.')
    + howto('sources', `<ul><li><b>Backtests, replays and the Lab</b>: TradingView CME NQ1! futures, ${isLIT() ? '5-minute bars plus 1-minute bars for 2026 (LIT’s entries)' : '5-minute bars'}, replayed exactly like the live loop with commission and slippage.</li>
      <li><b>Live paper feed</b>: Yahoo NQ=F, polled by the cloud monitor (GitHub Actions). It is never used for testing.</li><li><b>This page</b> reads one file, data.json, rebuilt on every cloud-monitor run; run files and write-ups load when you open them and stay readable offline afterwards.</li></ul>`)
    + `<div class="grid g2"><div class="card"><div class="card-h"><h3>Backtest &amp; replays</h3></div><div class="kv one">${row('Source', esc(m.data?.source || '—'))}${row('Sessions', `${esc(m.data?.first_session || '')} → ${esc(m.data?.last_session || '')} (${m.data?.sessions || '—'})`)}
        ${row('Bars', num(m.data?.bars, 0))}${row('Costs', `${esc(m.costs?.instrument || '')} · $${m.costs?.commission_round_trip_per_micro ?? ''}/micro · ${m.costs?.slippage_pts ?? ''} pt slip`)}${row('Built', esc(m.built || '—'))}
        ${row('Replays', `${(D.replays?.sessions || []).length} sessions · built ${esc(D.replays?.built || '—')}`)}${row('Variants', `${(D.variants?.rows || []).length} · built ${esc(D.variants?.built || '—')}`)}</div></div>
      <div class="card"><div class="card-h"><h3>Live feed · cloud monitor</h3></div><div class="kv one">${row('Feed', isLIT() ? 'Yahoo NQ=F 5m + 1m (polled)' : 'Yahoo NQ=F 5m (polled)')}${row('Last bar', esc(h.last_bar || '—'))}${row('Bars today', `${h.bars_today ?? '—'} (${h.rth_bars_today ?? '—'}/78 RTH)`)}
        ${row('Gaps today', esc((h.gaps_today || []).join(', ') || 'none'))}${row('Runs', `${lv.runs ?? '—'} since ${lv.first_run ? new Date(lv.first_run * 1000).toLocaleDateString() : '—'}`)}${row('Last run', lv.last_run ? new Date(lv.last_run * 1000).toLocaleString() : '—')}
        ${row('data.json built', new Date(D.built).toLocaleString())}${row('Error', esc(h.error || 'none'))}</div></div></div>
    <div class="card"><div class="card-h"><h3>Lab · run library and write-ups</h3></div><div class="kv one">${row('Runs', `${L.count ?? (L.runs || []).length} stored · index built ${esc(L.built || '—')}`)}${row('Baseline', esc(L.baseline || 'missing'))}
      ${row('Write-ups', `${(docs.writeups || []).length} · archive ${(docs.archive || []).length} reports`)}${row('Research files', (D.lab_files || []).length ? esc((D.lab_files || []).join(', ')) : 'none')}${row('Method', isLIT() ? 'LIT replay (engine/lit.py, the same code as the live loop) + weekly stop + sizing; costs included' : 'exact live-loop replay + cold-streak filter + sizing; costs included')}${D.archive ? row('Archive', esc(D.archive.dir || '')) : ''}</div></div>
    <div class="card"><div class="card-h"><h3>News hub</h3><span class="meta">tools/news_hub.py · free sources only</span></div><div class="kv one">${(() => { const N = D.news || {}; return row('Events', `${(N.events || []).length} in the window · ${(N.headlines || []).length} headlines`) + row('Built', `${N.built ? esc(new Date(N.built).toLocaleString()) : '—'}${N.offline ? ' · offline build (cached files)' : ''}`)
      + row('Sources live', `${(N.sources || []).filter(x => x.ok).length} of ${(N.sources || []).length}`) + row('Calendar', 'ForexFactory, Fed FOMC calendar, BLS, BEA, TreasuryDirect, Fed RSS, the engine calendar') + row('Headlines', 'Fed, BLS, BEA, Treasury, White House, MarketWatch, CNBC, FXStreet, Investing.com, ForexLive (RSS)'); })()}</div></div>
    <div class="note">${esc(m.method || '')}</div>`;
};

// ===================================================================== ARCHIVE: the previous strategy (Liquidity Engine, locked 2026-10-17)
// data.json archive (tools/build_web_dashboard.py _archive): its lock, its last 5-year bundle (backtest_engine.json), its eval
// timing; its runs (lab archive_baseline / archive_prev and every engine experiment), its write-ups, its Monte Carlo and heat files.
VIEWS.archive = (el) => {
  const A = D.archive;
  if (!A) { el.innerHTML = head('System · archive', 'Nothing archived', '') + `<div class="card">${emptyBox('No archived strategy in this build.', 'The archive appears while LIT is the live strategy.')}</div>`; return; }
  const S = A.strategy || {}, ab = runMeta(LAB().archive_baseline), pv = runMeta(LAB().archive_prev), readme = allDocs().find(d => d.slug === A.readme);
  const nOld = oldRunsN(), wo = oldDocs().filter(d => d.slug !== A.readme);
  const ev = (x, a, b) => ok(x?.[a]) ? `${pct(x[a])} / <span class="dn">${pct(x[b])}</span>` : '—';
  const rows = [['Trades a week', (x) => num(x.tpw, 2)], ['Profit factor', (x) => fPF(x.pf)], ['Net', (x) => `<span class="${cls(x.net)}">${kusd(x.net)}</span>`], ['Per month', (x) => susd(x.per_month)],
    ['Max drawdown', (x) => kusd(x.dd)], ['Eval pass / fail · 2 weeks', (x) => ev(x, 'p10', 'f10')], ['Eval pass / fail · 1 month', (x) => ev(x, 'p20', 'f20')], ['Back-to-back (passed / failed)', (x) => esc(String(x.b2b || '—')).replace('/', ' / ')]];
  const cols = [['2026', '2026'], ['2021-25', '2021-25'], ['all', '5 years']];
  const tile = ([go, l, ic, d, arg]) => `<button type="button" class="tile" data-go="${go}"${arg ? ` data-arg="${esc(arg)}"` : ''}><span class="tile-i">${icon(ic)}</span><span class="tile-t">${l}</span><span class="tile-d">${d}</span><span class="tile-go">${icon('right')}</span></button>`;
  el.innerHTML = head(`System · ${esc(ARCH)}`, esc(String(S.label || 'Liquidity Engine').split(' (')[0]), `The strategy the bot traded until 2026-10-18, locked ${esc(fDate(S.chosen || '2026-10-17'))}. ${esc(stratName())} replaced it; this one keeps running as a paper shadow (no alerts) and can come back.`,
      readme ? `<button class="btn ghost" type="button" data-go="writeup" data-arg="${esc(readme.slug)}">${icon('doc')}How to switch back</button>` : '')
    + howto('archive', `<p>Nothing here is live. These pages are the previous strategy as it was on Oct 17: its rules, its 5-year numbers, the cold-streak filter that sized it, its Monte Carlo and GO / WAIT eval timing, and every experiment run on it.</p>
      <p>The live strategy is <b>${esc(stratName())}</b>: Today, Trades, Lab and System show it.</p>`)
    + `<div class="ownr">${icon('archive')}<span><b>Archived, not deleted.</b> Files: ${esc(A.dir || '')}/README.md (the rules in plain words, the numbers, where every file is and the exact steps to switch back).</span></div>
    <div class="card"><div class="card-h"><h3>Its numbers</h3><span class="meta">${ab ? `run ${esc(ab.id)} · exact live-loop replay, costs in` : 'stored run missing'}</span></div>
      ${ab ? `<div class="tw"><table class="ht"><tr><th>Number</th>${cols.map(([, l]) => `<th class="c">${l}</th>`).join('')}</tr>${rows.map(([l, f]) => `<tr><td class="k">${l}</td>${cols.map(([s]) => `<td class="v">${f(sp(ab, s))}</td>`).join('')}</tr>`).join('')}</table></div>` : emptyBox('No stored run of it in this build.', '')}
      <p class="card-d" style="margin:10px 0 0">2026 was a good year for it: over 2021-25 the honest range is +$8k to +$17k. ${pv ? `The morning lock of Oct 17 is run <a class="lnk" href="${runLink(pv.id)}">${esc(pv.id)}</a>.` : ''}</p>
      <div class="hero-links" style="margin-top:12px">${ab ? `<button class="chipbtn" type="button" data-go="run" data-arg="${esc(ab.id)}">${icon('lab')}<span>Its stored run</span></button>` : ''}${ab ? `<button class="chipbtn" type="button" data-go="compare" data-arg="${esc((LAB().baseline || '') + ',' + ab.id)}">${icon('compare')}<span>Compare with ${esc(stratName())}</span></button>` : ''}</div></div>
    ${timingCard(A.eval_timing)}
    ${shadowCard()}
    ${secH('Its pages')}<div class="tiles">${[readme ? ['writeup', 'Rules and how to switch back', 'doc', 'The archive README in plain words', readme.slug] : null, ['oldresults', 'Its results', 'results', '5-year replay, months, eval odds'],
      ['cold', 'Cold-streak filter', 'cold', 'Quarter size when the last 15 signals sum ≤ 0R'], ['oldevals', 'Its Monte Carlo', 'sim', 'Simulated evals and GO / WAIT timing'], ['oldheat', 'Its intraday heat', 'heat', 'NY killzones, weekday × hour'],
      ['experiments', 'Its experiments', 'lab', `${nOld} runs, judged against its own lock`, 'archive'], ['variants', 'Variants table', 'variants', 'The older strategy-lab table'], ['study', 'Study trades', 'study', 'Trades reviewed before LIT']].filter(Boolean).map(tile).join('')}</div>
    ${wo.length ? `${secH('Its write-ups', `<em>${wo.length}</em>`)}<div class="card">${wo.slice(0, 8).map(arcRow).join('')}${wo.length > 8 ? `<div class="more" style="margin:12px 0 2px"><button class="btn ghost" type="button" data-go="writeups">All ${wo.length} in Write-ups${icon('right')}</button></div>` : ''}</div>` : ''}
    <div class="grid g2 astart"><div class="card"><div class="card-h"><h3>Where its files are</h3></div><ul class="list">${(A.files || []).map(f => `<li><span class="mono">${esc(f)}</span></li>`).join('')}</ul></div>
      <div class="card"><div class="card-h"><h3>Switch back</h3><span class="meta">paper only either way</span></div><ol class="list">${(A.switch_back || []).map(x => `<li><span class="mono">${esc(x)}</span></li>`).join('')}</ol></div></div>`;
};

// ===================================================================== NOTIFICATIONS + ACTIVITY
// Activity: every fill and every outcome of the cloud paper bot (live.ledger + the open position) merged with the notices the
// cloud monitor sent (live.notices: fills, outcomes, PC silent, eval timing), newest first. It works before notifications are
// set up. Notifications: free Web Push (engine/push.py) from the cloud monitor and the PC bot to this Home Screen app; a tap
// opens #/activity/<key>. The app badge counts what this device has not seen yet.
const ACT_K = { fill: 'Fill', outcome: 'Outcome', pc: 'PC bot', timing: 'Eval timing', test: 'Test', risk: 'Needs a look', system: 'System', recap: 'Recap card', brief: 'Brief', weekly: 'Weekly review' };
function activity() {
  const lv = LV(), M = new Map();
  for (const v of lv.ledger || []) {
    const t0 = +v.entry_t; if (!t0) continue;
    M.set('fill:' + t0, { key: 'fill:' + t0, kind: 'fill', t: t0, side: v.side, qty: v.qty, entry: v.entry_px, stop: v.stop_px, target: v.target_px, src: 'Cloud paper', taken: v.taken !== false, reasons: v.reasons });
    if (v.exit_ts && v.exit && v.exit !== 'OPEN') M.set('out:' + t0, { key: 'out:' + t0, kind: 'outcome', t: +v.exit_ts, side: v.side, exit: v.exit, R: v.R, usd: v.usd, qty: v.qty, src: 'Cloud paper', taken: v.taken !== false, reasons: v.reasons, entry_t: t0 });
  }
  const p = lv.position;
  if (p && p.entry_t && !M.has('fill:' + p.entry_t)) M.set('fill:' + p.entry_t, { key: 'fill:' + p.entry_t, kind: 'fill', t: +p.entry_t, side: p.dir === 1 ? 'LONG' : 'SHORT', qty: p.qty, entry: p.entry, stop: p.stop0 ?? p.stop, target: p.target, src: 'Cloud paper', open: true });
  if (p && p.entry_t && M.has('fill:' + p.entry_t)) M.get('fill:' + p.entry_t).open = true;
  for (const n of lv.notices || []) {
    if (!n || !n.key) continue;
    const d = M.get(n.key), nn = Object.fromEntries(Object.entries(n).filter(([, x]) => x != null && x !== ''));
    // the ledger is the truth for R / $ / time; the notice adds its words (and the sized micros of a still-open trade)
    M.set(n.key, d ? { ...d, ...nn, t: d.t, R: d.R ?? n.R, usd: d.usd ?? n.usd, exit: d.exit ?? n.exit, side: d.side || n.side, open: d.open } : { ...nn, kind: n.kind || 'info' });
  }
  return [...M.values()].filter(x => ok(x.t)).sort((a, b) => b.t - a.t || (a.kind === 'fill' ? 1 : -1));
}
const SW_BADGE = './__badge';
const swCount = () => (window.caches ? caches.open('le-badge').then(c => c.match(SW_BADGE)).then(r => r ? r.text() : '0').then(t => +t || 0).catch(() => 0) : Promise.resolve(0));
const swCountSet = (n) => { try { if (window.caches) caches.open('le-badge').then(c => c.put(SW_BADGE, new Response(String(n)))).catch(() => null); } catch { } };
function actUnseen(A = activity()) { const s = store.get('act.seen', null); return s == null ? 0 : A.filter(x => x.t > s).length; }
async function actBadge() {
  const A = activity();
  if (store.get('act.seen', null) == null) store.set('act.seen', A[0]?.t || 0);      // first launch: nothing old counts as new
  const n = Math.max(actUnseen(A), PAGE === 'activity' ? 0 : await swCount());
  try { if (n && navigator.setAppBadge) await navigator.setAppBadge(n); else if (!n && navigator.clearAppBadge) await navigator.clearAppBadge(); } catch { }
  const a = $('#nav a[data-p="activity"]');
  if (a) { a.querySelector('.nb')?.remove(); if (n) a.insertAdjacentHTML('beforeend', `<em class="nb">${n > 99 ? '99+' : n}</em>`); }
  return n;
}
function actMarkSeen() { const A = activity(); store.set('act.seen', Math.max(A[0]?.t || 0, store.get('act.seen', 0) || 0)); swCountSet(0); actBadge(); }
const actDay = (t) => { const e = et(t), td = et(Date.now() / 1000).date; return e.date === td ? 'Today' : `${e.wd} ${fDate(e.date)}`; };
const mic = (n) => +n === 1 ? '1 micro' : `${n} micros`;
const noteR = (rs) => (rs || []).filter(r => !/^(eval size|fast eval|two week|one winner)/i.test(r));      // the size mode's usual line is not news
function actRow(x, hl = '') {
  const L = x.side === 'LONG', side = x.side ? `<b class="${L ? 'up' : 'dn'}" style="font-size:11px;letter-spacing: .05em">${esc(x.side)}</b>` : '';
  const src = x.src ? `<span class="mut">${esc(x.src)}</span>` : '';
  let ic, title, sub, right = '';
  if (x.kind === 'fill') {
    ic = `<span class="side-i ${L ? 'L' : 'S'}" style="width:32px;height:32px;border-radius:10px">${icon(L ? 'long' : 'short')}</span>`;
    title = `${side}<span>filled${ok(x.qty) ? ` · ${mic(x.qty)}` : ''}${ok(x.entry) ? ` @ ${num(x.entry)}` : ''}</span>${x.open ? chip('open', 'good') : ''}${x.taken === false ? chip('not taken', 'warn') : ''}`;
    sub = [ok(x.stop) ? `stop ${num(x.stop)}` : '', ok(x.target) ? `target ${num(x.target)}` : '', ok(x.risk_usd) ? `${usd(x.risk_usd)} at risk` : '', x.setup || '', noteR(x.reasons).join('; ')].filter(Boolean).join(' · ');
  } else if (x.kind === 'outcome') {
    ic = `<span class="side-i ${(x.usd ?? x.R ?? 0) >= 0 ? 'L' : 'S'}" style="width:32px;height:32px;border-radius:10px">${icon((x.usd ?? x.R ?? 0) >= 0 ? 'check' : 'minus')}</span>`;
    title = `${side}<b>${esc(x.exit || 'EXIT')}</b>${x.taken === false ? chip('paper only', 'warn') : ''}`;
    sub = [ok(x.qty) ? mic(x.qty) : '', ok(x.balance) ? `eval ${usd(x.balance)}` : '', noteR(x.reasons).join('; ')].filter(Boolean).join(' · ');
    right = `<span class="sl-r ${cR(x.R)}">${fR(x.R)}<br><span class="${cls(x.usd)}">${susd(x.usd)}</span></span>`;
  } else {
    ic = `<span class="side-i" style="width:32px;height:32px;border-radius:10px;border:1px solid var(--line)">${icon(x.kind === 'timing' ? 'prop' : x.kind === 'pc' ? 'phone' : x.kind === 'risk' ? 'risk' : 'alerts')}</span>`;
    title = `<b>${esc(String(x.title || ACT_K[x.kind] || 'Notice').replace(/^[^·]*·\s*/, ''))}</b>`;
    sub = x.body || '';
    if (/^#\/(recaps|brief|weekly)(\/[\w\-:.]*)?$/.test(x.url || '')) title = `<a href="${esc(x.url)}">${title} ${icon('right')}</a>`;   // tools/recap.py notices open their page
  }
  return `<div class="act ${hl === x.key ? 'act-hl' : ''}" data-key="${esc(x.key)}">${ic}<span class="sl-m"><span class="sl-t">${title}</span><span class="sl-s act-s">${esc(sub)}</span>
    <span class="sl-s"><span class="mono">${et(x.t).hm} ET</span> · ${esc(ACT_K[x.kind] || x.kind || '')} · ${src}${x.sent ? ' · <span class="up">notified</span>' : ''}</span></span>${right}</div>`;
}
function actList(A, hl = '', grouped = true) {
  if (!A.length) return emptyBox('Nothing yet.', 'Every fill and every outcome of the paper bot shows up here, newest first, with a phone notification once they are on.');
  let out = '', day = null;
  for (const x of A) { const d = actDay(x.t); if (grouped && d !== day) { day = d; out += `<div class="act-day">${esc(d)}</div>`; } out += actRow(x, hl); }
  return `<div class="slist act-list">${out}</div>`;
}
function activityCard() {
  const A = activity(), n = actUnseen(A);
  return `<div class="card"><div class="card-h"><h3>Activity</h3><div>${n ? chip(n + ' new', 'good') : ''}<button class="chipbtn" type="button" data-go="activity"><span>All</span>${icon('right')}</button></div></div>
    ${actList(A.slice(0, 5), '', false)}<div id="pushPrompt"></div></div>`;
}
// every live account's newest closed trades from the PC's report (live.js lays them on D.accounts), newest first: the REAL money,
// ahead of the backtest replay / the cloud paper bot (night-feedsB 2026-11-18). '' without a PC post.
function realTradesCard(max) {
  const real = (D?.accounts || []).filter(a => a && a.live && a.source === 'pc').flatMap(a => (a.trades || []).filter(t => t && t.entry_t && t.src === 'live').map(t => ({ ...t, acct: a.name })))
    .sort((x, y) => (+y.exit_t || +y.entry_t) - (+x.exit_t || +x.entry_t)).slice(0, max || 12);
  return real.length ? `<div class="card"><div class="card-h"><h3>Real trades</h3><span class="meta">from your PC’s report · newest first</span></div><div class="kv one">${real.map(t => `<div><span><b>${esc(t.acct)}</b> · ${esc(fDate(t.day))} ${et(t.entry_t).hm} ET · ${esc(t.side)} ${t.qty ?? ''} MNQ${t.exit ? ' · ' + esc(t.exit) : ''}</span><b class="${cls(t.pnl)}">${susd(t.pnl)}</b></div>`).join('')}</div></div>` : '';
}
VIEWS.activity = (el) => {
  const A = activity(), f = store.get('act.f', 'all');
  const rows = A.filter(x => f === 'all' || (f === 'other' ? !['fill', 'outcome'].includes(x.kind) : x.kind === f));
  const outs = A.filter(x => x.kind === 'outcome'), net = outs.reduce((a, x) => a + (x.usd || 0), 0);
  // the REAL trades first (night-feedsB 2026-11-18), then the cloud paper bot's own fills and outcomes, which are practice and say so
  const realCard = realTradesCard(12);
  el.innerHTML = head('System · activity', 'Every fill and every outcome', realCard ? 'Your accounts’ real trades from the PC, then the cloud paper bot’s practice fills and outcomes, newest first.' : 'The paper bot’s trades as they happen, newest first, with the notices sent to this phone. A notification tap opens the trade here.')
    + realCard + `<div class="stats">${statBox('Fills', A.filter(x => x.kind === 'fill').length)}${statBox('Outcomes', outs.length, `${outs.filter(x => (x.usd || 0) > 0).length} won`)}${statBox('Net · paper', susd(net), 'all outcomes listed', cls(net))}${statBox('Notifications', LV().push?.devices ? `${LV().push.devices} device${LV().push.devices === 1 ? '' : 's'}` : 'off', LV().push?.devices ? 'cloud sends them' : 'set up in Settings')}</div>
    <div class="card"><div class="card-h"><h3>Activity</h3>${segHTML('actF', [['all', 'All'], ['fill', 'Fills'], ['outcome', 'Outcomes'], ['other', 'Other']], f, 'sm')}</div>${actList(rows, ARG || '')}</div>
    <div class="card" id="pushCardA">${pushShell()}</div>`;
  onSeg('actF', (v) => { store.set('act.f', v); render(true); });
  pushFill('pushCardA');
  actMarkSeen();
  if (ARG) { const r = el.querySelector(`.act[data-key="${CSS.escape(ARG)}"]`); if (r) setTimeout(() => r.scrollIntoView({ block: 'center', behavior: motionOn() ? 'smooth' : 'auto' }), 60); }
};

// ---- Web Push on this device. Owner: tap Allow once, nothing else. The app subscribes with the cloud's public key
// (data.json live.push.vapid_public) and posts the subscription to the relay (an ntfy.sh topic, live.push.relay); the
// cloud monitor picks it up on its next run and lists this phone (live.push.device_ids). On every open the app checks:
// a new key -> subscribe again; not listed yet -> post again (ntfy keeps a message ~12 h).
const b64uBytes = (s) => { const b = atob(String(s).replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - String(s).length % 4) % 4)); return Uint8Array.from(b, c => c.charCodeAt(0)); };
const pushSupport = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
const isIOS = () => /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const isStandalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
const PUSH = { file: undefined, relayFile: undefined, run: null, needTap: false, last: null };
async function pushKey() {
  const k = LV().push?.vapid_public; if (k) return k;
  if (PUSH.file === undefined) { try { PUSH.file = (await getJSON('push_key.json?t=' + Date.now())).vapid_public || null; } catch { PUSH.file = null; } }
  return PUSH.file;
}
async function pushRelay() {
  const r = LV().push?.relay; if (r?.topic) return r;
  if (PUSH.relayFile === undefined) { try { PUSH.relayFile = await getJSON('push_relay.json?t=' + Date.now()); } catch { PUSH.relayFile = null; } }
  return PUSH.relayFile?.topic ? PUSH.relayFile : null;
}
async function swReg() {
  let r = await navigator.serviceWorker.getRegistration();
  if (!r) r = await navigator.serviceWorker.register('sw.js');
  if (!r.active) await navigator.serviceWorker.ready;
  return r;
}
const sameKey = (sub, key) => { try { const a = new Uint8Array(sub.options.applicationServerKey), b = b64uBytes(key); return a.length === b.length && a.every((v, i) => v === b[i]); } catch { return true; } };
async function pushSub() { try { const r = await navigator.serviceWorker.getRegistration(); return r ? await r.pushManager.getSubscription() : null; } catch { return null; } }
async function devId(ep) { const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(ep)); return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 12); }
async function relayPost(obj) {
  const r = await pushRelay(); if (!r) throw new Error('no relay');
  const res = await fetch(`${String(r.ntfy || 'https://ntfy.sh').replace(/\/$/, '')}/${encodeURIComponent(r.topic)}`, { method: 'POST', body: JSON.stringify(obj) });
  if (!res.ok) throw new Error('relay HTTP ' + res.status);
}
// make sure this phone is subscribed with today's key and that the cloud has (or will get) its subscription. tap = from a tap.
function pushEnsure(tap = false) {
  if (!pushSupport()) return Promise.resolve(PUSH.last);
  if (PUSH.run && !tap) return PUSH.run;                // one check at a time; a tap always runs (it needs the gesture)
  const run = pushEnsure_(tap);
  PUSH.run = run; run.finally(() => { if (PUSH.run === run) PUSH.run = null; }).catch(() => null);
  return run;
}
async function pushEnsure_(tap) {
  {
    if (tap) store.set('push.off', false);
    else if (store.get('push.off', false)) return (PUSH.last = { state: 'off' });      // turned off here: stays off until a tap
    if (tap && Notification.permission !== 'granted') {
      const perm = await Notification.requestPermission();          // the prompt must come straight from the tap (iPhone)
      if (perm !== 'granted') throw new Error(perm === 'denied' ? 'Notifications are blocked. iPhone: Settings → Notifications → Liquidity → Allow Notifications.' : 'Notifications were not allowed.');
    }
    if (Notification.permission !== 'granted') return (PUSH.last = { state: Notification.permission === 'denied' ? 'blocked' : 'off' });
    const key = await pushKey();
    if (!key) return (PUSH.last = { state: 'nokey' });                // the cloud makes the key on its next run
    const reg = await swReg();
    let sub = await reg.pushManager.getSubscription();
    if (sub && !sameKey(sub, key)) { try { await sub.unsubscribe(); } catch { } sub = null; }
    let fresh = false;
    if (tap && window.LE_JARVIS) store.set('push.jv', true);
    if (!sub) {
      // inside Jarvis a subscription is made only from a tap here (the Zenith app has its own: two would ring twice)
      if (!tap && window.LE_JARVIS && !store.get('push.jv', false)) return (PUSH.last = { state: 'off' });
      fresh = true;
      try { sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64uBytes(key) }); }
      catch (e) { PUSH.needTap = true; if (tap) throw e; return (PUSH.last = { state: 'tap' }); }
    }
    PUSH.needTap = false;
    const id = await devId(sub.endpoint), P = LV().push || {};
    const listed = !fresh && (P.device_ids || []).includes(id) && P.vapid_public === key;
    const done = store.get('push.posted', null);
    if (!listed && (tap || fresh || !done || done.id !== id || done.key !== key || Date.now() - done.t > 10 * 60e3)) {
      const j = sub.toJSON();
      try { await relayPost({ le: 'sub', sub: { endpoint: j.endpoint, keys: { p256dh: j.keys.p256dh, auth: j.keys.auth } }, key, id, t: Math.round(Date.now() / 1000) }); store.set('push.posted', { id, key, t: Date.now() }); }
      catch (e) { if (tap) throw new Error('Could not reach the relay (offline?). The app tries again next time it opens.'); }
    }
    return (PUSH.last = { state: listed ? 'on' : 'waiting', id });
  }
}
async function pushOff() {
  store.set('push.off', true);
  if (window.LE_JARVIS) store.set('push.jv', false);
  const s = await pushSub(); if (!s) return;
  const id = await devId(s.endpoint);
  await s.unsubscribe();
  store.set('push.posted', null);
  try { await relayPost({ le: 'unsub', id, t: Math.round(Date.now() / 1000) }); } catch { }
}
const PUSH_WORD = { on: ['on', 'good'], waiting: ['waiting for the cloud', 'warn'], off: ['off', ''], blocked: ['blocked', 'bad'], nokey: ['waiting for the cloud', 'warn'], tap: ['tap to finish', 'warn'] };
const pushShell = () => `<div class="card-h"><h3>Phone notifications</h3><span class="meta" id="pushChip"></span></div><div id="pushBox">${skLines(3)}</div>`;
async function pushFill(cardId) {
  const box = () => $('#' + cardId + ' #pushBox'), draw = still((h, c) => { const b = box(); if (b) b.innerHTML = h; const ch = $('#' + cardId + ' #pushChip'); if (ch && c != null) ch.innerHTML = c; });
  if (!pushSupport()) {
    draw(window.LE_JARVIS ? emptyBox('Notifications come to the Zenith app on this phone.', ' Inside Jarvis the Activity list shows every notice.')
      : isIOS() && !isStandalone()
      ? `<ol class="list"><li>On iPhone, notifications work in the <b>Home Screen app</b> (iOS 16.4 or later), not in a Safari tab.</li><li>In Safari tap <b>Share</b> ${icon('share')} → <b>Add to Home Screen</b>.</li><li>Open <b>Liquidity</b> from the Home Screen and tap <b>Turn on notifications</b>.</li></ol>`
      : emptyBox('This browser cannot receive notifications.', ' Use the Home Screen app on your iPhone. The Activity list works everywhere.'), chip('not available'));
    return;
  }
  let st; try { st = await pushEnsure(false); } catch { st = PUSH.last; }
  st = st || { state: 'off' };
  const w = PUSH_WORD[st.state] || PUSH_WORD.off, P = LV().push || {};
  const say = { on: 'This phone gets a notification when a trade is <b>entered</b> and when it <b>ends</b> (side, account, $). Nothing else to do.',
    waiting: 'Allowed. The cloud bot picks this phone up on its next run (every 30 min on market days, 02:00–16:25 ET); nothing else to do.',
    nokey: 'Allowed. The cloud bot makes its notification key on its next run (market days); open the app again after that and it finishes by itself.',
    tap: 'One more tap: the phone wants a tap to finish the subscription.', blocked: 'Notifications are blocked for this app. iPhone: Settings → Notifications → Liquidity → Allow Notifications, then tap Turn on.',
    off: 'Tap <b>Turn on notifications</b> and then <b>Allow</b>. That is all: the app tells the cloud bot by itself.' }[st.state] || '';
  draw(`<div class="note" style="margin-top:0">${say}</div>
    <div class="kv" style="margin:12px 0"><div><span>This phone</span><b class="${w[1] === 'good' ? 'up' : w[1] === 'bad' ? 'dn' : ''}">${esc(w[0])}</b></div><div><span>Phones on</span><b>${P.devices || 0}</b></div>
      <div><span>Last sent</span><b>${P.last_sent_at ? ago(P.last_sent_at) : '—'}</b></div><div><span>PC bot</span><b>${P.pc_linked ? 'linked' : 'cloud only'}</b></div></div>
    <div class="row-btns">${['off', 'tap', 'blocked'].includes(st.state) ? `<button class="btn primary" type="button" id="puOn">${icon('alerts')}Turn on notifications</button>` : ''}
      ${['on', 'waiting'].includes(st.state) ? `<button class="btn ghost" type="button" id="puTest">${icon('check')}Test on this phone</button><button class="btn ghost" type="button" id="puOff">${icon('close')}Turn off</button>` : ''}</div>
    <div class="note">Two kinds only: <b>LONG · MFFU 50K</b> “Entered 4 MNQ”, then the same notification turns into the result, e.g. “+$1,812”. The cloud paper bot says <b>Paper</b>, the PC bot the account (e.g. <b>Sim101</b>). Details are in <a href="#/activity">Activity</a>.</div>`, chip(w[0], w[1]));
  const b = box(); if (!b) return;
  b.querySelector('#puOn')?.addEventListener('click', async () => { try { const r = await pushEnsure(true); toast(r?.state === 'on' ? 'Notifications on' : 'Allowed: the cloud picks this phone up on its next run'); haptic(14); } catch (e) { toast(e.message || String(e), 5200); } pushFill(cardId); });
  b.querySelector('#puTest')?.addEventListener('click', async () => {
    try { const r = await swReg(); await r.showNotification('LONG · MFFU 50K', { body: 'Entered 4 MNQ (test on this phone)', icon: 'icons/icon-192.png?v=p111031', badge: 'icons/icon-192.png?v=p111031', tag: 'le-local-test', data: { url: '#/activity' } }); toast('Test shown'); } catch (e) { toast(e.message || String(e)); }
  });
  b.querySelector('#puOff')?.addEventListener('click', async () => { try { await pushOff(); toast('Notifications off on this phone'); } catch (e) { toast(e.message || String(e)); } pushFill(cardId); });
}
// Today: a one-tap card until this phone is set up (dismissed for a week with Not now)
async function pushPromptFill() {
  const el = $('#pushPrompt'); if (!el) return;
  if (store.get('push.later', 0) > Date.now()) return;
  const draw = still((h) => { const x = $('#pushPrompt'); if (x) x.innerHTML = h; });
  if (pushSupport() && Notification.permission === 'granted' && !PUSH.needTap) return;
  if (!pushSupport() && !isIOS()) return;
  draw(`<div class="ownr" style="margin:12px 0 0">${icon('alerts')}<span><b>Get a notification for every trade</b>: when it is entered and when it ends. ${pushSupport() ? 'One tap.' : 'Open the app from your Home Screen first.'}
    <span class="row-btns" style="margin-top:8px">${pushSupport() ? `<button class="btn primary sm" type="button" id="puPrompt">Turn on</button>` : ''}<button class="btn ghost sm" type="button" id="puLater">Not now</button></span></span></div>`);
  $('#puPrompt')?.addEventListener('click', async () => { try { await pushEnsure(true); toast('Notifications on'); $('#pushPrompt').innerHTML = ''; } catch (e) { toast(e.message || String(e), 5200); } });
  $('#puLater')?.addEventListener('click', () => { store.set('push.later', Date.now() + 7 * 864e5); $('#pushPrompt').innerHTML = ''; });
}
// the service worker asks the page to open a notification's trade, and tells it a push arrived (fetch the new data)
if ('serviceWorker' in navigator) navigator.serviceWorker.addEventListener('message', (e) => {
  const m = e.data || {};
  if (m.type === 'open' && /^#\/[\w\-/:.%]*$/.test(m.hash || '')) { if (location.hash === m.hash) route(); else location.hash = m.hash; }
  else if (m.type === 'push') { load(); actBadge(); }
});

// ===================================================================== SETTINGS
// ===================================================================== REMOTE CONTROL (engine/remote_ctl.py, docs/REMOTE_CONTROL.md)
// The PC bot reads control/command.json on the `control` branch of the repo it updates from every ~60 s. This page builds
// the exact JSON (a fresh id + ts) and opens GitHub's editor for that file; the owner pastes and commits. Nothing here talks
// to the PC or holds a token: GitHub (the owner's own login) carries the command. A command expires 15 min after it is made.
// 2026-11-20: the PC updates from the backup repo (update_source.json: <second account>/olympus) and
// engine/remote_ctl.control_source reads ITS `control` branch; the old account (extras.repo) is gone. This site is public,
// so the backup account's name is not in this file (the public-page tests forbid it): the owner types "<account>/olympus"
// once on this page (saved on the phone only), or a build may pass extras.control_repo.
const RC_CMDS = [
  ['status', 'Status', 'A fresh heartbeat now and a phone notice with what the bot is doing', ''],
  ['update', 'Update now', 'Get the newest bot version now (self-tests first, rolls back on failure), then a restart', 'gated'],
  ['pausetom', 'Pause until tomorrow', 'No new entries for the rest of today; an open trade keeps its stop and target', ''],
  ['flatten', 'Flatten', 'Close the open position now. The bot keeps running; no new entry until the next trading day', ''],
  ['stop', 'Stop after flat', 'Stop the bot once the trade or armed setup is finished', ''],
  ['stopnow', 'Stop now', 'Close the position, then stop the bot', ''],
  ['kill', 'KILL', 'Same as HOLD TO KILL: flatten everything, stop, auto-resume off. Restart only at the PC', 'danger'],
  ['restart', 'Restart server', 'Restart the PC server; the eval comes back only with auto-resume on', 'gated'],
  ['start', 'Start on Sim101', 'Start the bot on the Sim101 practice account (never a real account)', ''],
  ['present', "I'm here", 'Check in for 4 hours: MFFU wants you watching while the bot trades (presence log)', ''],
  ['pauseat', 'Pause until a time', 'No new entries until the time below (New York time); open trades keep their rules', ''],
  ['resume', 'Resume entries', 'Lift the pause: new entries allowed again', ''],
];
const RCTL = { cmd: store.get('rcCmd', 'status'), made: null };
const RC_REPO_OK = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,38}\/olympus$/i;   // <account>/olympus: the backup repo, nothing else
const RC_WHEN = 'The PC acts within ~60 s; Update now and Restart only when the bot is flat, never 01:50-16:00 ET on a weekday.';
const rcRepo = () => { const r = String(store.get('rcRepo', '') || D?.extras?.control_repo || '').trim(); return RC_REPO_OK.test(r) ? r : ''; };
const rcEdit = () => rcRepo() ? `https://github.com/${rcRepo()}/edit/control/control/command.json` : '';
function rcBuild(cmd) {
  const ts = Math.floor(Date.now() / 1000), rnd = Math.random().toString(36).slice(2, 6);
  const c = { stopnow: 'stop', pausetom: 'pause', pauseat: 'pause', resume: 'resume_entries' }[cmd] || cmd;
  const o = { id: `${c}-${ts}-${rnd}`, ts, cmd: c };
  if (cmd === 'pausetom') o.until = 'tomorrow';
  if (cmd === 'pauseat') o.until = store.get('rcPauseAt', '10:00');
  if (cmd === 'stopnow') o.now = true;
  if (cmd === 'stop') o.now = false;
  if (cmd === 'start') o.account = 'Sim101';
  RCTL.made = { cmd, ts, json: JSON.stringify(o, null, 1) };
  return RCTL.made;
}
// presence, pause and this week's hands-off score: engine/remote_ctl.hb_field (heartbeat / live.json "remote")
function rcYouCard(rm) {
  if (!rm || !(rm.presence || rm.handsoff || 'pause' in rm)) return '';
  const pr = rm.presence || {}, ho = rm.handsoff || null, pz = rm.pause;
  const sc = ho ? ho.score : null, k = sc == null ? '' : sc >= 80 ? 'good' : sc >= 50 ? 'warn' : 'bad';
  const ev = (ho?.events || []).slice().reverse().map((i) => `<li><b>${esc(i.label)}</b> −${i.points} · ${esc(i.when)}<br><span class="small mut">${esc(i.note || '')}</span></li>`).join('');
  return `<div class="card"><div class="card-h"><h3>You · presence and hands-off</h3>${sc != null ? chip('hands-off ' + sc + '/100', k) : ''}</div>
    <div class="pcline"><span class="dot ${pr.present ? '' : 'warn'}"></span><span>${esc(pr.line || 'Not checked in yet')}${pr.guard ? ' · check-in required to trade' : ''}</span></div>
    <div class="pcline"><span class="dot ${pz ? 'warn' : ''}"></span><span>${pz ? 'New entries paused until ' + esc(pz.label || '') : 'New entries allowed'}</span></div>
    ${ho ? `<div class="note">${esc(ho.verdict)} (${esc(ho.week)} week)${ho.usd != null ? ' · cost vs backtest ' + (ho.usd < 0 ? '−' : '+') + '$' + Math.abs(Math.round(ho.usd)) : ''}</div>${ev ? `<ol class="list">${ev}</ol>` : ''}` : ''}</div>`;
}
// night-holdclose 2026-12-07: Flatten / Stop now first show "Hold or close?" (nq/hcmodel.js + nq/holdclose_table.json: the open trade's $ now,
// at the target, at the stop, the 2026 backtest's target odds from here, what a hand close gives up; this month's hand-close cost) and the
// command stays hidden until the owner ticks "Close anyway" (a second deliberate step). Owner 2026-12-04: +$111 banked vs ~+$1,790 held.
const RC_GATED = ['flatten', 'stopnow'];
const HCQ = { table: null, hc: null, asked: false };
function hcLoad() {
  if (HCQ.asked) return; HCQ.asked = true;
  const get = (u) => fetch(u, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const s = document.createElement('script'); s.src = 'nq/hcmodel.js?v=1';
  const js = new Promise((res) => { s.onload = res; s.onerror = res; }); document.head.appendChild(s);
  Promise.all([get('nq/holdclose_table.json'), get('business/handclose.json'), js]).then(([t, h]) => { HCQ.table = t; HCQ.hc = h; if (location.hash.startsWith('#/remote')) render(true); });
}
function hcGate() {
  const M = window.HC_MODEL, lite = window.LIVE?.raw || LV();
  if (!M || !HCQ.table) return `<div class="card"><div class="card-h"><h3>Hold or close?</h3></div><div class="note">Reading the open trade and the backtest odds...</div></div>`;
  const T = M.openTrades(lite, HCQ.table), pc = (p) => (p == null ? '-' : Math.round(p * 100) + '%'), r1 = M.rowFor(HCQ.table, 'lit', 1);
  const tr = T.map((t) => `<div class="pcline"><span class="dot ${t.give > 0 ? 'warn' : ''}"></span><span><b>${esc(t.name)} ${esc(t.side)} ${t.qty}</b>: now <b>${esc(M.sgn(t.usdNow))}</b> · target <b>${esc(M.sgn(t.usdTgt))}</b> · stop <b>${esc(M.sgn(t.usdStop))}</b> · target hit from here ${pc(t.row && t.row.p_tgt)}<br>${esc(t.verdict)}</span></div>`).join('');
  return `<div class="card"><div class="card-h"><h3>Hold or close?</h3>${chip(T.length ? T.length + ' open' : 'no open trade seen', T.length ? 'warn' : '')}</div>
    ${tr || `<div class="note" style="margin-top:0">No open bot trade in the PC's last report.${r1 ? ` 2026 backtest (Zlarior): from +1R open, ${pc(r1.p_tgt)} still reached the target and holding made ~${r1.give_r}R more than closing.` : ''}</div>`}
    <div class="note">${esc(M.handLine(M.handMonth(lite, HCQ.hc)))}</div>
    <label class="row"><span><b>Close anyway</b><span class="small mut">I read the numbers above; show the command.</span></span><input type="checkbox" class="switch" id="rcSure" ${RCTL.sure ? 'checked' : ''}></label></div>`;
}
VIEWS.remote = (el) => {
  const pc = LV().pc || {}, rm = pc.remote || null;
  const hbAge = pc.present && pc.t ? Math.max(0, Date.now() / 1000 - pc.t) : null;
  const pcOk = hbAge != null && hbAge < 30 * 60;
  if (!RCTL.made || RCTL.made.cmd !== RCTL.cmd || Date.now() / 1000 - RCTL.made.ts > 10 * 60) rcBuild(RCTL.cmd);
  const m = RCTL.made, until = new Date((m.ts + 15 * 60) * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const gated = RC_GATED.includes(RCTL.cmd) && !RCTL.sure;
  if (RC_GATED.includes(RCTL.cmd)) hcLoad();
  const state = !pc.present ? ['no heartbeat from the PC yet', 'warn'] : !rm ? ['PC bot is on an older version (no remote yet)', 'warn']
    : !rm.on ? ['off on the PC (LE_REMOTE=1 turns it on)', 'warn'] : [rm.last || 'on · no command yet', 'good'];
  el.innerHTML = head('System · remote', 'Remote control', 'Send one safe command to the PC bot through GitHub. Free, from anywhere; the PC picks it up within about a minute.')
    + `<div class="card"><div class="card-h"><h3>PC bot</h3>${chip(pcOk ? 'heartbeat ' + Math.round(hbAge / 60) + ' min ago' : 'PC silent', pcOk ? 'good' : 'warn')}</div>
      <div class="pcline"><span class="dot ${state[1] === 'good' ? '' : 'warn'}"></span><span>${esc(state[0])}</span></div>
      ${rm?.via ? `<div class="note">Reads commands from <span class="mono">${esc(rm.via)}</span>.</div>` : ''}
      ${rm?.pending_stop ? '<div class="note">A stop is waiting for the bot to be flat.</div>' : ''}
      ${rm?.error ? `<div class="note">Last fetch: ${esc(rm.error)}</div>` : ''}
      <div class="note">The result also comes as a phone notification, and shows here after the next cloud run.</div></div>
    ${rcYouCard(rm)}
    <div class="card"><div class="card-h"><h3>1 · Pick a command</h3></div>
      <div class="rc-grid" id="rcGrid">${RC_CMDS.map(([id, l, d, k]) => `<button type="button" class="rc-cmd ${k} ${id === RCTL.cmd ? 'on' : ''}" data-rc="${id}"><b>${esc(l)}</b><span>${esc(d)}</span></button>`).join('')}</div>
      ${RCTL.cmd === 'pauseat' ? `<label class="row"><span><b>Pause until (New York time)</b></span><input type="time" id="rcPauseAt" value="${esc(store.get('rcPauseAt', '10:00'))}"></label>` : ''}
      <div class="note" id="rcWhen">${esc(RC_WHEN)}</div></div>
    ${RC_GATED.includes(RCTL.cmd) ? hcGate() : ''}
    <div class="card"><div class="card-h"><h3>2 · Copy it and open GitHub</h3>${chip('valid until ' + until)}</div>
      <div class="rc-json" id="rcJson">${gated ? 'Read "Hold or close?" above and tick Close anyway first.' : esc(m.json)}</div>
      <div class="rc-act"><button class="btn primary rc-big" type="button" id="rcGo">${icon('ext')}Copy and open GitHub</button>
        <button class="btn ghost" type="button" id="rcCopy">${icon('check')}Copy only</button>
        <button class="btn ghost" type="button" id="rcNew">${icon('refresh')}New id</button></div>
      ${rcRepo() ? `<div class="note">Opens <span class="mono" style="overflow-wrap:anywhere">${esc(rcEdit().replace('https://', ''))}</span> (signed in as the backup account; the GitHub app works too: repo <b>olympus</b>, branch <b>control</b>, file <b>control/command.json</b>, the pencil). <button class="btn ghost" type="button" id="rcRepoEdit">Change repo</button></div>`
        : `<label class="row"><span><b>Once: your backup repo</b><span class="small mut">The repo the PC updates from: your second GitHub account, a slash, olympus. Saved on this phone only.</span></span><input type="text" id="rcRepo" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="account/olympus" value=""></label>
        <div class="rc-act"><button class="btn ghost" type="button" id="rcRepoSave">${icon('check')}Save repo</button></div>`}</div>
    <div class="card"><div class="card-h"><h3>3 · Paste and commit</h3></div>
      <ol class="list"><li>In the editor, select all the text and paste (replace everything).</li>
        <li>Tap <b>Commit changes</b> (straight to the <b>control</b> branch).</li>
        <li>Wait about a minute: the phone gets “Remote ${esc(JSON.parse(m.json).cmd)}: done” (or why it was refused).</li></ol>
      <div class="note">Safety: each command runs once and expires after 15 minutes. Kill, stop, flatten and status only lower risk or read. Update and restart run only when the bot is flat. No command can start a real account or change the strategy or settings. Paper / Sim only for remote starts.</div></div>`;
  const pa = $('#rcPauseAt');
  if (pa) pa.onchange = () => { store.set('rcPauseAt', pa.value || '10:00'); rcBuild(RCTL.cmd); $('#rcJson').textContent = RCTL.made.json; };
  const sure = $('#rcSure');
  if (sure) sure.onchange = () => { RCTL.sure = sure.checked; haptic(10); render(true); };
  $('#rcGrid').onclick = (e) => { const b = e.target.closest('[data-rc]'); if (!b) return; RCTL.sure = false; RCTL.cmd = b.dataset.rc; store.set('rcCmd', RCTL.cmd); rcBuild(RCTL.cmd); haptic(10); render(true); };
  const fresh = () => { if (RC_GATED.includes(RCTL.cmd) && !RCTL.sure) return null; if (Date.now() / 1000 - RCTL.made.ts > 60) rcBuild(RCTL.cmd); $('#rcJson').textContent = RCTL.made.json; return RCTL.made.json; };
  const copy = (t) => navigator.clipboard?.writeText ? navigator.clipboard.writeText(t) : Promise.reject(new Error('no clipboard'));
  $('#rcGo').onclick = () => {                 // copy and open in the same tap (a popup after an await is blocked on iOS)
    const t = fresh();
    if (t == null) { toast('Read "Hold or close?" first, then tick Close anyway', 4000); $('#rcSure')?.focus(); return; }
    if (!rcEdit()) { copy(t).catch(() => null); toast('Copied. Type your backup repo below first (account/olympus), then tap again', 4500); $('#rcRepo')?.focus(); return; }
    copy(t).then(() => toast('Copied: paste it in the editor and commit')).catch(() => toast('Copy the text above by hand', 4000));
    window.open(rcEdit(), '_blank', 'noopener');
  };
  const rs = $('#rcRepoSave');
  if (rs) rs.onclick = () => {
    const v = String($('#rcRepo').value || '').trim().replace(/^https?:\/\/github\.com\//i, '').replace(/\.git$|\/+$/g, '');
    if (!RC_REPO_OK.test(v)) { toast('Write it as account/olympus', 3500); return; }
    store.set('rcRepo', v); toast('Saved on this phone'); render(true);
  };
  const re = $('#rcRepoEdit');
  if (re) re.onclick = () => { store.set('rcRepo', ''); render(true); };
  $('#rcCopy').onclick = () => { const t = fresh(); if (t == null) { toast('Read "Hold or close?" first, then tick Close anyway', 4000); return; } copy(t).then(() => toast('Copied')).catch(() => toast('Select the text above and copy it', 4000)); };
  $('#rcNew').onclick = () => { rcBuild(RCTL.cmd); if (!(RC_GATED.includes(RCTL.cmd) && !RCTL.sure)) $('#rcJson').textContent = RCTL.made.json; toast('New id and time'); };
};

VIEWS.settings = (el) => {
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent), standalone = matchMedia('(display-mode: standalone)').matches || navigator.standalone;
  el.innerHTML = head('System · settings', 'Make it yours', 'Saved on this device only.')
    + `<div class="card" id="pushCardS">${pushShell()}</div>
    <div class="grid g2"><div class="card"><div class="card-h"><h3>Home Screen app</h3>${standalone ? chip('installed', 'good') : ''}</div>
        ${standalone ? '<div class="note" style="margin-top:0">Running as a Home Screen app. It opens full screen and refreshes by itself.</div>' :
          `<ol class="list"><li>${ios ? `In Safari tap <b>Share</b> ${icon('share')}` : 'In Chrome tap the <b>⋮ menu</b>'}</li><li>${ios ? 'Choose <b>Add to Home Screen</b>' : 'Choose <b>Install app</b> or <b>Add to Home screen</b>'}</li><li>Open <b>Liquidity</b> from your Home Screen: full screen, no browser bars</li></ol>
          ${INSTALL ? `<div style="margin-top:14px"><button class="btn primary" type="button" id="inst">${icon('phone')}Install app</button></div>` : ''}`}
        <div class="note">Link: <span class="mono">${esc(location.href.split('#')[0])}</span></div></div>
      <div class="card"><div class="card-h"><h3>Behaviour</h3></div>
        <label class="row"><span><b>Auto-refresh</b><span class="small mut">Fetch new data every minute while open</span></span><input type="checkbox" class="switch" id="sAuto" ${store.get('auto', true) ? 'checked' : ''}></label>
        <label class="row"><span><b>Motion</b><span class="small mut">Animated numbers, parallax and transitions</span></span><input type="checkbox" class="switch" id="sMot" ${store.get('motion', true) ? 'checked' : ''}></label>
        <label class="row"><span><b>Haptic taps</b><span class="small mut">A tiny vibration on buttons and tiles${navigator.vibrate ? '' : ' (this browser does not allow it)'}</span></span><input type="checkbox" class="switch" id="sHap" ${store.get('haptic', true) ? 'checked' : ''}></label>
        <div class="row"><span><b>Pull to refresh</b><span class="small mut">On a phone, drag down from the top of any page to fetch new data</span></span>${icon('down')}</div>
        <div class="row"><span><b>Accent</b><span class="small mut">Highlight colour</span></span><div class="swatches" id="sAcc">${[['indigo', '#7fa6bd'], ['teal', '#7f8a52'], ['gold', '#e9b44c'], ['rose', '#c96a4a']].map(([k, c]) => `<button type="button" class="swatch ${store.get('accent', 'indigo') === k ? 'on' : ''}" data-v="${k}" style="background:${c}" aria-label="${k}"></button>`).join('')}</div></div>
        <div class="row"><span><b>Notes</b><span class="small mut">Close every “How to read this” note again</span></span><button class="btn ghost" type="button" id="sHow">${icon('info')}Reset</button></div>
        <div class="row"><span><b>Data</b><span class="small mut">built ${new Date(D.built).toLocaleString()}</span></span><button class="btn ghost" type="button" id="sRef">${icon('refresh')}Refresh now</button></div></div></div>
    <div class="card"><div class="card-h"><h3>3D effects</h3>${chip(fxOn() ? (FX.Q.level === 'lite' ? 'lite' : 'max') : 'off', fxOn() ? 'good' : '')}</div>
      <div class="row"><span><b>Effects</b><span class="small mut">Max: deep space in 3D (Earth, the eclipse, the bots' satellites), particles, live orb · Lite: lighter for older phones (30 fps, lower resolution) · Off: a still star sky, fastest</span></span>
        ${segHTML('sFx', [['max', 'Max'], ['lite', 'Lite'], ['off', 'Off']], fxPref(), 'sm')}</div>
      <div class="row"><span><b>Background</b><span class="small mut">Deep space: Earth, the Moon's eclipse shadow, the Sun, stars · Galaxy: the older particle galaxy</span></span>
        ${segHTML('sFxBg', [['space', 'Deep space'], ['galaxy', 'Galaxy']], fxBg(), 'sm')}</div>
      ${FX && FX.stats && FX.stats() ? `<div class="note">3D: ${esc(FX.stats().kind)} · ${Math.round(FX.stats().fps || 0)} fps · ${(FX.stats().ms || 0).toFixed(1)} ms a frame · resolution ×${(FX.stats().dpr || 1).toFixed(2)}</div>` : ''}
      <label class="row"><span><b>Tilt to look around</b><span class="small mut">Move your phone and the 3D world moves with you (motion sensors)</span></span><input type="checkbox" class="switch" id="sGyro" ${store.get('gyro', false) ? 'checked' : ''}></label>
      ${FX && !FX.supported() ? '<div class="note">This browser has no WebGL 2, so the 3D layer stays off.</div>' : ''}</div>`;
  $('#sAuto').onchange = (e) => { store.set('auto', e.target.checked); schedule(); };
  $('#sMot').onchange = (e) => { store.set('motion', e.target.checked); applyLook(); parallax(); };
  $('#sHap').onchange = (e) => { store.set('haptic', e.target.checked); if (e.target.checked) haptic(14); };
  $('#sAcc').onclick = (e) => { const b = e.target.closest('.swatch'); if (!b) return; store.set('accent', b.dataset.v); applyLook(); render(true); };
  $('#sRef').onclick = () => load(true);
  $('#sHow').onclick = () => { try { Object.keys(localStorage).filter(k => k.startsWith('le.howto.')).forEach(k => localStorage.removeItem(k)); } catch { } toast('Notes closed'); };
  $('#sFx').onclick = async (e) => {
    const b = e.target.closest('button[data-v]'); if (!b) return;
    store.set('fx', b.dataset.v);
    if (b.dataset.v === 'off') FX?.setLevel('off'); else if (FX) FX.setLevel(b.dataset.v); else await loadFX();
    render(true);
  };
  $('#sFxBg').onclick = (e) => {
    const b = e.target.closest('button[data-v]'); if (!b) return;
    store.set('fxbg', b.dataset.v); FX?.background?.(b.dataset.v); window.MissionSync?.fx(); render(true);
  };
  $('#sGyro').onchange = async (e) => {
    if (!e.target.checked) { FX?.enableGyro(false); store.set('gyro', false); return; }
    const okG = FX ? await FX.enableGyro(true) : false;
    store.set('gyro', okG); if (!okG) { e.target.checked = false; toast('Motion sensors not available or not allowed'); } else toast('Tilt your phone to look around');
  };
  $('#inst')?.addEventListener('click', async () => { INSTALL.prompt(); await INSTALL.userChoice; INSTALL = null; render(true); });
  pushFill('pushCardS');
};
let INSTALL = null;
addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); INSTALL = e; });
function applyLook() { const r = document.documentElement; r.dataset.accent = store.get('accent', 'indigo'); r.dataset.motion = store.get('motion', true) ? 'on' : 'off';
  r.dataset.theme = store.get('theme', 'dark'); r.dataset.compact = store.get('compact', false) ? 'on' : 'off'; FX?.retheme(); }

// ===================================================================== data loading
let timer = null, dataTag = '';
// perf v2 (2026-11-14, docs/OLYMPUS_PERF.md): data.json is ~8.7 MB; the minute's refresh (and a return to the app) downloaded and parsed it
// every time: one long main-thread task (the parse) and ~1 MB on the line each minute, though the cloud publishes every 15 minutes. Now a HEAD
// (a few hundred bytes) asks first: when the file's ETag / Last-Modified and length are the ones already shown, nothing more is done.
// The first load, a tap on refresh and a pull always fetch; a host without those headers (or a failed HEAD) fetches as before.
const tagOf = (r) => { const h = r && r.headers, e = h ? (h.get('etag') || h.get('last-modified') || '') : ''; return e ? e + '|' + (h.get('content-length') || '') : ''; };
async function load(manual = false) {
  const b = $('#refresh');
  if (D && manual === false && dataTag) {
    const h = await fetch('data.json', { method: 'HEAD', cache: 'no-store' }).catch(() => null);
    if (h && h.ok && tagOf(h) === dataTag) return;
  }
  b.classList.add('spin');
  try {
    const r = await fetch('data.json?t=' + Date.now(), { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    dataTag = r.headers.get('x-le-cache') ? '' : tagOf(r);       // a copy from the saved cache (offline) never stands for the live file
    const nd = await r.json(), changed = !D || nd.built !== D.built, first = !D;
    if (window.OLY_HIDDEN) window.OLY_HIDDEN.seen(nd);   // hidden bots (dashboard_view.json, engine/hidden_bots.py)
    D = nd; if (window.LIVE) window.LIVE.apply(D);   // the PC's live.json (live.js) over the cloud's data.json
    status(); actBadge(); if (pushSupport() && Notification.permission === 'granted') pushEnsure(false).catch(() => null);
    if (first) subBar(PAGE, groupOf(PAGE));        // detail pages show previous / next once the lists are known
    if (FX) { FX.mood(moodNow()); if (changed && manual !== 'boot') FX.pulse(); }
    // dogfood 2026-11-20 (DESIGN ASKS 11, layout shift ~0.9 on a phone line): Home was already drawn from home.json, which is the SAME
    // build as this data.json (every Home part reads D || HOMEJ): redrawing it re-ran the entry animation and re-shuffled the cards 10-16 s
    // after the first paint. Same build = nothing to redraw; a newer build, another page, the minute's refresh and live.json still redraw.
    const sameHome = first && PAGE === 'today' && window.HOMEJ && window.__homeDrawn && window.HOMEJ.built && window.HOMEJ.built === nd.built;
    if (changed && !sameHome && !(PAGE === 'replays' && RP?.timer)) render(!first);
    splashDone();
    if (manual === true) toast(changed ? 'Updated' : 'Already up to date');
  } catch (e) {
    if (!D) $('#page').innerHTML = `<div class="card"><b>Could not load data.json</b><div class="note">${esc(e.message)}. The cloud monitor publishes it on every run; offline, the last copy you opened shows instead.</div></div>`;
    else if (manual === true) toast('Offline: showing the last data');
    splashDone();
  } finally { b.classList.remove('spin'); }
}
function schedule() { clearInterval(timer); if (store.get('auto', true)) timer = setInterval(() => { if (!document.hidden) load(); }, 60000); }
document.addEventListener('visibilitychange', () => { if (!document.hidden && D && store.get('auto', true)) load(); });
setInterval(() => D && status(), 15000);
$('#refresh').onclick = () => load(true);
let rz, rzW = innerWidth;
addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (Math.abs(innerWidth - rzW) < 2) return; rzW = innerWidth; if (D && !(PAGE === 'replays' && RP?.timer)) render(true); }, 200); });

// ===================================================================== the intro (first open of the day) + desktop tilt
// 2026-10-30: at most once a day (ET date in localStorage le.intro.day), skippable with a tap, any key or Skip; never under
// reduced motion / Settings > Motion off / an automated browser (unless ?intro=1). A light-speed star field settles, the
// three bots' orbs swing into orbit around the mark, the day's status line appears (polish.js), then it dissolves.
const SPLASH_T0 = performance.now();
let splashGone = false;
(function splash() {
  const el = $('#splash');
  const force = /[?&]intro=1\b/.test(location.search), day = et(Date.now() / 1000).date;
  let seen = false; try { seen = localStorage.getItem('le.intro.day') === JSON.stringify(day); } catch { }
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches || store.get('motion', true) === false;
  if (!force && (seen || calm || navigator.webdriver || store.get('intro', true) === false || window.LE_JARVIS)) { el.remove(); splashGone = true; return; }   // Settings > Intro; inside Jarvis (Jarvis is the launch) never
  store.set('intro.day', day);
  el.removeAttribute('aria-hidden'); el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Intro');
  const skip = () => splashDone(true);
  el.addEventListener('click', skip); addEventListener('keydown', skip, { once: true });
  const cv = $('#spCv'), g = cv.getContext('2d'), dpr = Math.min(2, devicePixelRatio || 1);
  const W = innerWidth, H = innerHeight; cv.width = W * dpr; cv.height = H * dpr; g.scale(dpr, dpr);
  const cx = W / 2, cy = H / 2 - 40, R = Math.hypot(W, H) / 2;
  const S = Array.from({ length: Math.min(320, Math.round(W * H / 2200)) }, () => ({ a: Math.random() * 6.283, z: Math.random(), s: 0.5 + Math.random() * 1.4, c: Math.random() < 0.12 ? '#e0b060' : Math.random() < 0.2 ? '#ffd9b0' : '#f3ece0' }));
  const t0 = performance.now();
  (function frame(now) {
    if (!el.isConnected || el.classList.contains('out')) return;
    const t = (now - t0) / 1000, v = 1.6 * Math.exp(-t * 2.2) + 0.03;           // light speed, then a calm drift
    g.clearRect(0, 0, W, H); g.globalCompositeOperation = 'lighter';
    for (const p of S) {
      p.z += v * 0.016 * (0.6 + p.z); if (p.z > 1) { p.z = 0.02 + Math.random() * 0.1; p.a = Math.random() * 6.283; }
      const r0 = p.z * p.z * R * 1.2, r1 = Math.max(0, r0 - v * 60 * p.z);
      const x0 = cx + Math.cos(p.a) * r0, y0 = cy + Math.sin(p.a) * r0, x1 = cx + Math.cos(p.a) * r1, y1 = cy + Math.sin(p.a) * r1;
      g.globalAlpha = Math.min(1, 0.25 + p.z); g.strokeStyle = p.c; g.lineWidth = p.s * (0.6 + p.z);
      g.beginPath(); g.moveTo(x1, y1); g.lineTo(x0 + 0.01, y0); g.stroke();
    }
    const halo = g.createRadialGradient(cx, cy, 0, cx, cy, 190); halo.addColorStop(0, `rgba(224,176,96,${0.22 * Math.min(1, t)})`); halo.addColorStop(1, 'rgba(0,0,0,0)');
    g.globalAlpha = 1; g.fillStyle = halo; g.fillRect(0, 0, W, H);
    requestAnimationFrame(frame);
  })(t0);
})();
// the data is in: the intro finishes its short show (2.3 s from the open) and dissolves; a tap on Skip ends it at once,
// also while that short wait is running (the star field keeps moving until it fades)
let splashT = null;
function splashDone(now) {
  const el = $('#splash'); if (!el) { splashGone = true; return; }
  if (splashGone && (now !== true || el.classList.contains('out'))) return;
  if (!splashGone && window.POLISH && window.POLISH.introLine) window.POLISH.introLine();
  splashGone = true;
  const wait = now === true ? 0 : Math.max(0, 2300 - (performance.now() - SPLASH_T0));
  clearTimeout(splashT);
  const fade = () => { el.classList.add('out'); FX?.warp(); setTimeout(() => el.remove(), 650); };
  if (now === true) fade(); else splashT = setTimeout(fade, wait);      // Skip: at once, even on a busy first load
}
setTimeout(splashDone, 4200);   // never stay on the intro, even offline
document.addEventListener('pointermove', (e) => {
  if (e.pointerType !== 'mouse') return;
  const t = e.target.closest?.('.tile'); $$('.tile.tilt').forEach(x => { if (x !== t) { x.classList.remove('tilt'); x.style.removeProperty('--rx'); x.style.removeProperty('--ry'); } });
  if (!t) return;
  const r = t.getBoundingClientRect(), px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
  t.classList.add('tilt'); t.style.setProperty('--ry', ((px - 0.5) * 10).toFixed(2) + 'deg'); t.style.setProperty('--rx', ((0.5 - py) * 10).toFixed(2) + 'deg');
  t.style.setProperty('--mx', (px * 100).toFixed(1) + '%'); t.style.setProperty('--my', (py * 100).toFixed(1) + '%');
}, { passive: true });
// ===================================================================== effects: haptic taps, live countdowns, hero parallax, pull to refresh (all off with motion off / reduced motion where they move things)
const haptic = (ms = 8) => { if (store.get('haptic', true) && navigator.vibrate) { try { navigator.vibrate(ms); } catch { } } };
document.addEventListener('pointerdown', (e) => {
  if (e.pointerType === 'mouse') return;
  if (e.target.closest?.('button, .tile, .trade, a.card, .tabs a, .nav a, .swatch, .switch, .evr, .dayc, .hgrid .c, .rb, .hl, .rec, .xrow, .arow, .fam-t')) haptic(8);
}, { passive: true, capture: true });
// every element with data-cd="<unix seconds>" shows the time until (or since) that moment and ticks once a second
function tickCD() {
  const now = Date.now() / 1000;
  $$('[data-cd]').forEach(el => { const t = +el.dataset.cd; if (!ok(t) || el.dataset.cd === '') return; const dt = t - now; el.textContent = cdFmt(dt); el.classList.toggle('soon', dt > 0 && dt < 3600); el.classList.toggle('now', dt <= 0 && dt > -1800); });
}
setInterval(tickCD, 1000);
// the page head drifts down a little slower than the page and fades, one transform per frame
let pxQ = false;
function parallax() {
  pxQ = false;
  const h = $('#page > .hero, #page > .hero-card'); if (!h) return;
  const y = Math.min(Math.max(0, scrollY), 420);
  if (!motionOn() || innerWidth > 1100 && scrollY === 0) { h.style.transform = ''; h.style.opacity = ''; return; }
  h.style.transform = y ? `translateY(${(y * 0.22).toFixed(1)}px)` : ''; h.style.opacity = y ? String(Math.max(0, 1 - y / 460).toFixed(3)) : '';
}
addEventListener('scroll', () => { if (!pxQ) { pxQ = true; requestAnimationFrame(parallax); } }, { passive: true });
// pull to refresh on phones: drag down from the top of a page, let go past the ring to fetch data.json again
(function pullToRefresh() {
  if (!('ontouchstart' in window)) return;
  const el = document.createElement('div'); el.id = 'ptr'; el.innerHTML = icon('refresh'); el.setAttribute('aria-hidden', 'true'); document.body.appendChild(el);
  let y0 = -1, x0 = 0, pull = 0, active = false; const TH = 76;
  const reset = () => { el.classList.remove('arm', 'go'); el.style.opacity = '0'; el.style.transform = ''; };
  addEventListener('touchstart', (e) => { if (scrollY > 0 || $('.sheet-wrap') || openDD || el.classList.contains('go')) { y0 = -1; return; } const t = e.touches[0]; y0 = t.clientY; x0 = t.clientX; pull = 0; active = false; }, { passive: true });
  addEventListener('touchmove', (e) => {
    if (y0 < 0) return; const t = e.touches[0], dy = t.clientY - y0, dx = Math.abs(t.clientX - x0);
    if (!active) { if (dx > 14 && dx > dy) { y0 = -1; return; } if (dy < 12) return; active = true; }
    if (scrollY > 0) { y0 = -1; reset(); return; }
    pull = Math.max(0, dy); const k = Math.min(1, pull / TH);
    el.style.opacity = String(k); el.style.transform = `translate(-50%, ${(-60 + k * 72).toFixed(0)}px) rotate(${(k * 270).toFixed(0)}deg)`; el.classList.toggle('arm', k >= 1);
  }, { passive: true });
  const end = () => {
    if (y0 < 0) return; y0 = -1; if (!active) return;
    if (pull >= TH) { el.classList.add('go'); haptic(12); Promise.resolve(load(true)).finally(() => setTimeout(reset, 350)); } else reset();
  };
  addEventListener('touchend', end); addEventListener('touchcancel', end);
})();

// home.json: the Home screen's small first-paint file (same build as data.json); data.json follows at once
// (day-arenas 2026-11-20) index.html's <head> already started it (window.HOMEP0): Home's first draw no longer waits for main.js to download
window.HOMEP = (window.HOMEP0 || fetch('home.json?t=' + Date.now(), { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null))).then((j) => {
  if (j && window.OLY_HIDDEN) window.OLY_HIDDEN.seen(j);
  if (j && !D) { window.HOMEJ = j; if (window.LIVE) window.LIVE.apply(j); if (window.HUB && PAGE === 'today') { render(true); splashDone(); } }
  return j;
}).catch(() => null);
applyLook(); nav(); route();
// data.json (1.5 MB on the wire) waits for Home's first draw from home.json (or 2.5 s): it no longer takes the phone line from the scripts Home needs
if (PAGE === 'today') Promise.race([window.HOMEP, new Promise((r) => setTimeout(r, 2500))]).then(() => requestAnimationFrame(() => setTimeout(() => load('boot'), 0)));
else load('boot');
schedule(); loadFX(); loadLK();
setInterval(() => FX && D && FX.mood(moodNow()), 60000);
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => null);
