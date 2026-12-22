/* HOME = THE WALLET (owner 2026-12-19: "you know how the Apple Wallet has like cards lined up? ... one for trading specific, one for data
 * specific, one for Jarvis, one for planner, and one for whatever else we have ... I'm really getting confused where everything is").
 * Seven cards stacked like a wallet (Trading, Data, JARVIS, Planner, Money, Agency, Personal: owner 12-19, his own stuff on this device), each showing its top strip: icon, name, one live line.
 * Tap a card: it slides to the top and opens (a big 'Open <area>' button + every page of that area from rooms.js, THE ONE MAP); the
 * others tuck into a stack at the bottom. Close: tap the tucked stack, tap the open card, swipe it down, Esc or the back gesture
 * (the open card is home.html#<area>, so a back link like home.html#data opens that card directly).
 * 'Find anything' filters every rooms.js page across all cards.
 * Live lines (the same data the five-card Home read): the live model from ren-live.js ('ren:data': PC report, accounts, ops, money file,
 * the week, NQ price), the agency bot's file (./agency_bot.json via agencybotcore.js) and the planner's tasks on this phone.
 * No data yet = "waiting for data". Every value from data goes in as text (no markup from data).
 * Motion: transform / opacity only; reduced motion = instant. window.WALLET = { ready, card(id), open(id), close(), state() } for the tests. */
import * as AG from './agencybotcore.js?v=1';

const W = window, D = document;
const $ = (s, r) => (r || D).querySelector(s);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const WAIT = 'waiting for data';
const plural = (n, one, many) => n + ' ' + (n === 1 ? one : (many || one + 's'));
const RM = () => W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;

function usd(x, sign) {
  const v = num(x); if (v == null) return '-';
  const a = Math.round(Math.abs(v) * 100) / 100, whole = Math.round(a) === a;
  const s = whole ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (v < 0 && a > 0 ? '\u2212' : sign && v > 0 && a > 0 ? '+' : '') + '$' + s;
}
const usd0 = (x, sign) => usd(num(x) == null ? null : Math.round(x), sign);
const REN = () => W.REN || {};
const priorities = () => { try { return M && REN().priorities ? REN().priorities(M) : []; } catch (e) { return []; } };

/* the planner's task list (the same rule as today.html): open, not someday / waiting / inbox, due today or earlier */
function plannerTasks() {
  try {
    const t = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), d = new Date();
    const day = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    if (!Array.isArray(t)) return [];
    return t.filter((x) => x && x.text && !x.done && x.status !== 'someday' && x.status !== 'waiting' && x.status !== 'inbox' && (x.due ? x.due <= day : x.status == null || x.status === 'today' || x.top === day));
  } catch (e) { return []; }
}

/* Personal (owner 12-19): personal.js writes a tiny summary on this device ('ren.personal.home': upcoming shift times, bills in 7 days;
   no names or notes). Read here every render, so "Next shift" counts down without opening the page. */
function personalHome() {
  try { const x = JSON.parse(localStorage.getItem('ren.personal.home') || 'null'); return x && typeof x === 'object' ? x : null; } catch (e) { return null; }
}
function hm12(ms) { const d = new Date(ms), h = d.getHours(), m = d.getMinutes(); return (h % 12 || 12) + ':' + String(m).padStart(2, '0') + ' ' + (h < 12 ? 'AM' : 'PM'); }
function personalBand() {
  const P = personalHome(), sub = 'Schedule, bills, dates, quick links';
  if (!P) return { live: 'Add your schedule', n: '', l: '', sub };
  const now = Date.now(), sh = (Array.isArray(P.shifts) ? P.shifts : []).find((o) => o && o.e > now);
  let live;
  if (sh && sh.s <= now) live = 'On shift till ' + hm12(sh.e);
  else if (sh) {
    const d0 = new Date(now), d1 = new Date(sh.s), same = d0.toDateString() === d1.toDateString();
    const tmr = new Date(now + 864e5).toDateString() === d1.toDateString();
    live = 'Next shift ' + (same ? '' : tmr ? 'tomorrow ' : ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d1.getDay()] + ' ') + hm12(sh.s);
  } else if (P.bills7) live = plural(P.bills7, 'bill') + ' this week';
  else live = P.any ? 'All clear' : 'Add your schedule';
  const n = P.sum7 != null && P.bills7 ? usd0(P.sum7) : P.bills7 ? String(P.bills7) : '';
  return { live, n, l: P.sum7 != null ? 'due in 7 days' : 'bills in 7 days', sub: P.locked ? 'Locked with your passcode' : sub };
}

/* ------------------------------------------------------------------ the seven cards */
const IDS = ['trading', 'data', 'jarvis', 'planner', 'money', 'agency', 'personal'];
const META = {
  trading: { name: 'Trading', icon: 'i-trading', href: 'trading.html' },
  data: { name: 'Data', icon: 'i-data', href: 'data.html' },
  jarvis: { name: 'JARVIS', icon: 'i-jarvis', href: 'more.html' },
  planner: { name: 'Planner', icon: 'i-planner', href: 'planner.html' },
  money: { name: 'Money', icon: 'i-money', href: 'money.html' },
  agency: { name: 'Agency', icon: 'i-agency', href: 'agency.html' },
  personal: { name: 'Personal', icon: 'i-personal', href: 'personal.html' },
};
let M = null, AGM = null, TASKS = plannerTasks();

const roomOf = (id) => { const R = (W.OLY_ROOMS && W.OLY_ROOMS.rooms) || []; return R.find((r) => r.id === id) || { items: [] }; };
const hubCount = () => roomOf('data').items.filter((it) => /^hubs\//.test(it.href)).length;

/* what each card shows: live = the strip's line (right), n / l = the big number + its label, sub = the line at the bottom */
function bandOf(id) {
  if (id === 'trading') {
    if (!M) return { live: WAIT, n: '-', l: 'today', sub: 'Bots, accounts, live trades' };
    const o = M.ops || {}, a = o.armed || {};
    let live;
    if (M.pc.state === 'down') live = M.pc.label;
    else {
      const arm = a.paused ? 'paused until ' + a.paused : a.n == null ? 'armed: no word' : !a.of ? 'no account on' : a.n === a.of ? a.n + ' armed' : a.n + ' of ' + a.of + ' armed';
      const st = M.pc.state === 'trade' ? 'in a trade' : M.pc.state === 'flat' ? 'flat' : 'no PC report yet';
      live = arm + ' \u00b7 ' + st;
    }
    return { live, n: M.today && M.today.v != null ? usd0(M.today.v, true) : '-', l: 'today', tone: M.today ? M.today.tone : '', sub: 'Bots, accounts, live trades' };
  }
  if (id === 'data') {
    const h = hubCount(), p = M && M.nq && num(M.nq.price);
    return { live: p != null ? 'NQ ' + p.toLocaleString('en-US', { maximumFractionDigits: 2 }) : plural(h, 'data hub'), n: String(h || '-'), l: 'data hubs', sub: 'Market Brain, Data room, order flow' };
  }
  if (id === 'jarvis') return { live: 'Ask anything', n: '', l: '', sub: 'Ask about trades or money' };
  if (id === 'planner') {
    const nx = M && M.events && M.events[0];
    const sub = !M ? WAIT : nx ? 'Next: ' + nx.title.replace(/\s*\(.*\)$/, '') + ' ' + nx.dayLc + (nx.at ? ' ' + nx.at : '') : 'Nothing in the next 7 days';
    if (!M) return { live: WAIT, n: '-', l: 'need you', sub };
    const n = priorities().length + TASKS.length;
    return { live: n ? n + (n === 1 ? ' needs you' : ' need you') : 'All clear', n: String(n), l: n === 1 ? 'needs you' : 'need you', tone: '', sub };
  }
  if (id === 'money') {
    /* a draft expense to OK is the reason for the amber dot, so it is said on the card too */
    const at = M && M.atlas, dn = M && M.money && M.money.drafts ? M.money.drafts.n || 0 : 0;
    const dr = dn ? plural(dn, 'expense') + ' to OK' : '';
    if (!at || at.toGo == null) return { live: dr || (M ? 'waiting for the PC report' : WAIT), n: '-', l: 'to go', sub: 'ATLAS first payout' };
    if (at.toGo <= 0) return { live: dr || 'Payout ready', n: 'Ready', l: 'payout', tone: 'pos', sub: 'ATLAS can ask for its first payout' };
    return { live: dr || 'to the first payout', n: usd0(at.toGo), l: 'to go', sub: 'to the ATLAS first payout' + (at.asOf ? ' (' + at.asOf + ' report)' : '') };
  }
  if (id === 'agency') {
    if (!AGM) return { live: WAIT, n: '-', l: 'drafts to OK', sub: 'Leads, drafts, offers' };
    if (!AGM.ok) return { live: 'no data yet', n: '-', l: 'drafts to OK', sub: 'The agency bot has no data yet' };
    const c = AGM.money.clients, w = AGM.pipeline.waiting;
    return { live: plural(w, 'draft') + ' to OK', n: String(w), l: 'drafts to OK', sub: c ? plural(c, 'client') + ' \u00b7 ' + usd0(AGM.money.mrr) + ' a month' : 'No clients yet' };
  }
  if (id === 'personal') return personalBand();
  return { live: '', n: '', l: '', sub: '' };
}

/* the dot: critical (red) / attention (amber) / good (green) / info (purple) / none */
function dotLevel(id) {
  if (id === 'personal') { const P = personalHome(); return P && P.late ? 'attention' : 'none'; }
  if (id === 'agency') return AGM && AGM.ok && AGM.pipeline && AGM.pipeline.waiting > 0 ? 'attention' : 'none';
  if (!M) return 'none';
  if (id === 'trading') return M.pc.planned ? 'none' : M.pc.state === 'down' || (M.ops && M.ops.level === 'bad') ? 'critical' : M.pc.state === 'trade' ? 'info' : M.ops && M.ops.level === 'warn' ? 'attention' : 'good';
  if (id === 'money') return M.atlas && M.atlas.toGo != null && M.atlas.toGo <= 0 ? 'good' : M.money && M.money.drafts && M.money.drafts.n ? 'attention' : 'none';
  if (id === 'planner') return priorities().length + TASKS.length > 0 ? 'attention' : 'none';
  return 'none';
}
const DOT_WORD = { critical: 'needs you now', attention: 'look today', good: 'good', info: 'a trade is open', none: '' };

/* ------------------------------------------------------------------ building (DOM only, text as text) */
const el = (tag, cls, text) => { const n = D.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
const svg = (id, cls) => {
  const s = D.createElementNS('http://www.w3.org/2000/svg', 'svg'), u = D.createElementNS('http://www.w3.org/2000/svg', 'use');
  s.setAttribute('class', 'ico' + (cls ? ' ' + cls : '')); s.setAttribute('aria-hidden', 'true'); s.setAttribute('focusable', 'false');
  u.setAttribute('href', '#' + id); s.appendChild(u); return s;
};
const NEW_DAYS = 14;
const isNew = (it) => { if (!it.added) return false; const t = Date.parse(it.added + 'T12:00:00'); return isFinite(t) && Date.now() - t < NEW_DAYS * 864e5; };

function pageRow(it) {
  const li = el('li'), a = el('a'), tx = el('span', 'w-ptx'), t = el('span', 'w-pt', it.t);
  a.href = it.href;
  if (isNew(it)) t.appendChild(el('em', 'w-tag', 'New'));
  else if (it.live) t.appendChild(el('em', 'w-tag', 'Live'));
  tx.appendChild(t); tx.appendChild(el('span', 'w-pd', it.d));
  a.appendChild(tx); a.appendChild(svg('i-chev-right', 'w-chev'));
  li.appendChild(a);
  return li;
}

const stack = $('#wstack'), tuck = $('#wtuck');
const CARDS = {};
function build() {
  if (!stack) return;
  IDS.forEach((id, i) => {
    const m = META[id];
    const card = el('section', 'w-card'); card.dataset.id = id; card.id = 'card-' + id; card.style.setProperty('--i', i);
    const face = el('button', 'w-face'); face.type = 'button'; face.setAttribute('aria-expanded', 'false'); face.setAttribute('aria-controls', 'wd-' + id);
    const strip = el('span', 'w-strip'), ic = el('span', 'w-ic'); ic.appendChild(svg(m.icon));
    const live = el('span', 'w-live'), dot = el('i', 'w-dot'), lt = el('span');
    live.appendChild(dot); live.appendChild(lt);
    strip.appendChild(ic); strip.appendChild(el('span', 'w-t', m.name)); strip.appendChild(live);
    const big = el('span', 'w-big'), nn = el('span', 'w-num'), nl = el('span', 'w-lab');
    big.appendChild(nn); big.appendChild(nl);
    const sub = el('span', 'w-sub');
    face.appendChild(strip); face.appendChild(big); face.appendChild(sub);
    const det = el('div', 'w-detail'); det.id = 'wd-' + id; det.setAttribute('role', 'region'); det.setAttribute('aria-label', m.name + ' pages');
    const go = el('a', 'w-go'); go.href = m.href; go.appendChild(el('span', null, 'Open ' + m.name)); go.appendChild(svg('i-chev-right'));
    const ul = el('ul', 'w-plist');
    det.appendChild(go); det.appendChild(ul); det.appendChild(el('p', 'w-hint', 'Swipe the card down or tap the stack below to close'));
    card.appendChild(face); card.appendChild(det);
    stack.insertBefore(card, tuck);
    face.addEventListener('click', () => { if (dragMoved) { dragMoved = false; return; } openId === id ? close() : open(id); });
    CARDS[id] = { card, face, dot, lt, nn, nl, sub, ul, det, go };
  });
  fillPages();
}
function fillPages() {
  IDS.forEach((id) => {
    const C = CARDS[id]; if (!C) return;
    const main = META[id].href;
    C.ul.textContent = '';
    roomOf(id).items.filter((it) => it.href.split('#')[0] !== main || it.href.includes('#')).forEach((it) => C.ul.appendChild(pageRow(it)));
  });
}
function render() {
  IDS.forEach((id) => {
    const C = CARDS[id]; if (!C) return;
    const b = bandOf(id), dot = dotLevel(id);
    C.lt.textContent = b.live; C.dot.className = 'w-dot ' + dot;
    C.nn.textContent = b.n || ''; C.nl.textContent = b.n ? b.l || '' : '';
    C.nn.className = 'w-num' + (b.tone === 'pos' ? ' pos' : b.tone === 'neg' ? ' neg' : '');
    C.sub.textContent = b.sub || '';
    const label = META[id].name + ': ' + b.live + (b.n && b.n !== '-' ? ', ' + b.n + (b.l ? ' ' + b.l : '') : '') + (DOT_WORD[dot] ? ' (' + DOT_WORD[dot] + ')' : '') + '. ' + (openId === id ? 'Tap to close.' : 'Tap to open.');
    C.face.setAttribute('aria-label', label);
  });
}

/* ------------------------------------------------------------------ the layout (transform only) */
let openId = null, geo = { cardH: 232, peek: 64 };
function measure() {
  if (!stack) return;
  const w = stack.clientWidth || 360;
  const cardH = Math.round(Math.min(w / 1.586, 260));
  const peek = parseFloat(getComputedStyle(D.documentElement).getPropertyValue('--peek')) || 64;
  geo = { cardH, peek };
  stack.style.setProperty('--card-h', cardH + 'px');
  stack.style.setProperty('--stack-h', (peek * (IDS.length - 1) + cardH) + 'px');
}
function safeTop() {
  const p = el('div'); p.style.cssText = 'position:fixed;top:0;height:0;padding-top:env(safe-area-inset-top,0px);visibility:hidden';
  D.body.appendChild(p); const v = p.offsetHeight; p.remove(); return v;
}
function safeBot() {
  const p = el('div'); p.style.cssText = 'position:fixed;bottom:0;height:0;padding-bottom:env(safe-area-inset-bottom,0px);visibility:hidden';
  D.body.appendChild(p); const v = p.offsetHeight; p.remove(); return v;
}
function layout() {
  if (!stack) return;
  const { cardH, peek } = geo;
  if (!openId) {
    IDS.forEach((id, i) => { const c = CARDS[id].card; c.style.setProperty('--y', (i * peek) + 'px'); c.style.setProperty('--z', i + 1); });
    return;
  }
  const H = W.innerHeight, S = stack.getBoundingClientRect().top, top = Math.max(safeTop(), 10) + 8;
  const others = IDS.filter((x) => x !== openId), STEP = 8, sb = safeBot(), tuckH = (others.length - 1) * STEP + 30 + sb;
  const bodyH = Math.max(160, H - top - cardH - 10 - tuckH - 10);
  stack.style.setProperty('--body-h', bodyH + 'px');
  stack.style.setProperty('--tuck-h', tuckH + 'px');
  CARDS[openId].card.style.setProperty('--y', (top - S) + 'px');
  CARDS[openId].card.style.setProperty('--z', 10);
  others.forEach((id, j) => { const c = CARDS[id].card; c.style.setProperty('--y', (H - S - tuckH + 10 + j * STEP) + 'px'); c.style.setProperty('--z', 20 + j); });
}

function open(id, opts) {
  if (!CARDS[id]) return;
  opts = opts || {};
  if (W.scrollY > 0) W.scrollTo(0, 0);
  openId = id;
  D.documentElement.classList.add('w-lock');
  stack.classList.add('is-open');
  IDS.forEach((x) => { const C = CARDS[x]; C.card.classList.toggle('is-open', x === id); C.face.setAttribute('aria-expanded', x === id ? 'true' : 'false'); C.det.toggleAttribute('inert', x !== id); });
  tuck.tabIndex = 0;
  CARDS[id].det.scrollTop = 0;
  layout(); render();
  if (!opts.noHash && location.hash !== '#' + id) { try { history.pushState({ card: id }, '', '#' + id); pushed = true; } catch (e) { /* file:// */ } }
  if (!opts.quiet) setTimeout(() => { try { CARDS[id].go.focus({ preventScroll: true }); } catch (e) { /* old Safari */ } }, RM() ? 0 : 320);
}
let pushed = false;
function close(opts) {
  if (!openId) return;
  opts = opts || {};
  const was = openId;
  openId = null;
  stack.classList.remove('is-open');
  D.documentElement.classList.remove('w-lock');
  IDS.forEach((x) => { const C = CARDS[x]; C.card.classList.remove('is-open'); C.face.setAttribute('aria-expanded', 'false'); C.det.setAttribute('inert', ''); });
  tuck.tabIndex = -1;
  layout(); render();
  if (!opts.fromPop && location.hash) {
    if (pushed) { pushed = false; history.back(); }
    else { try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { /* file:// */ } }
  }
  try { CARDS[was].face.focus({ preventScroll: true }); } catch (e) { /* old Safari */ }
}
const fromHash = () => { const h = (location.hash || '').slice(1).toLowerCase(); return IDS.includes(h) ? h : null; };
W.addEventListener('popstate', () => { const h = fromHash(); pushed = false; if (h) open(h, { noHash: true, quiet: true }); else close({ fromPop: true }); });
W.addEventListener('hashchange', () => { const h = fromHash(); if (h && h !== openId) open(h, { noHash: true, quiet: true }); });
D.addEventListener('keydown', (e) => { if (e.key === 'Escape' && openId) { e.preventDefault(); close(); } });
if (tuck) tuck.addEventListener('click', () => close());
const scrim = stack && $('.w-scrim', stack);
if (scrim) scrim.addEventListener('click', () => close());
let rT = 0;
W.addEventListener('resize', () => { cancelAnimationFrame(rT); rT = requestAnimationFrame(() => { measure(); layout(); }); });

/* swipe the open card down to close it: the card follows the finger (transform only) */
let drag = null, dragMoved = false;
if (stack) {
  stack.addEventListener('pointerdown', (e) => {
    const f = e.target.closest && e.target.closest('.w-face');
    if (!openId || !f || f !== CARDS[openId].face) return;
    drag = { y0: e.clientY, base: parseFloat(CARDS[openId].card.style.getPropertyValue('--y')) || 0, dy: 0 };
    dragMoved = false;
  });
  W.addEventListener('pointermove', (e) => {
    if (!drag || !openId) return;
    drag.dy = Math.max(0, e.clientY - drag.y0);
    if (drag.dy > 6) { dragMoved = true; const c = CARDS[openId].card; c.classList.add('is-drag'); c.style.setProperty('--y', (drag.base + drag.dy) + 'px'); }
  }, { passive: true });
  const end = () => {
    if (!drag) return;
    const d = drag; drag = null;
    if (!openId) return;
    CARDS[openId].card.classList.remove('is-drag');
    if (d.dy > 70) close(); else layout();
  };
  W.addEventListener('pointerup', end);
  W.addEventListener('pointercancel', end);
  /* iOS: a touch drag on the face must not scroll the locked page */
  stack.addEventListener('touchmove', (e) => { if (drag && dragMoved) e.preventDefault(); }, { passive: false });
}

/* ------------------------------------------------------------------ Find anything */
const find = $('#wfind'), res = $('#wres');
const norm = (s) => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
function search() {
  if (!find || !res) return;
  const q = norm(find.value).trim();
  D.body.classList.toggle('w-searching', !!q);
  res.textContent = '';
  if (!q) { res.hidden = true; return; }
  if (openId) close();
  const words = q.split(/\s+/);
  const R = (W.OLY_ROOMS && W.OLY_ROOMS.rooms) || [];
  const hits = [];
  R.forEach((r) => r.items.forEach((it) => {
    const hay = norm(it.t + ' ' + it.d + ' ' + r.name);
    if (words.every((w) => hay.includes(w))) hits.push({ r, it, s: norm(it.t).startsWith(words[0]) ? 0 : norm(it.t).includes(words[0]) ? 1 : 2 });
  }));
  hits.sort((a, b) => a.s - b.s);
  hits.slice(0, 30).forEach(({ r, it }) => {
    const li = el('li'), a = el('a'), tx = el('span', 'w-rtx');
    li.dataset.id = r.id; a.href = it.href;
    a.appendChild(el('i', 'w-rdot'));
    tx.appendChild(el('span', 'w-rt', it.t)); tx.appendChild(el('span', 'w-rd', r.name + ' \u00b7 ' + it.d));
    a.appendChild(tx); a.appendChild(svg('i-chev-right', 'w-chev'));
    li.appendChild(a); res.appendChild(li);
  });
  if (!hits.length) res.appendChild(el('li', 'w-none', 'Nothing called "' + find.value.trim() + '". Try a word like chart, payout or tasks.'));
  res.hidden = false;
}
if (find) {
  find.addEventListener('input', search);
  find.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { find.value = ''; search(); }
    if (e.key === 'Enter') { const a = res && $('a', res); if (a) { e.preventDefault(); location.href = a.href; } }
  });
}

/* date + New York time under the name */
function dateLine() {
  const e = $('#wdate'); if (!e) return;
  try {
    const d = new Date();
    const day = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'long', month: 'short', day: 'numeric' }).format(d);
    const t = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(d);
    e.textContent = day + ' \u00b7 ' + t + ' New York';
  } catch (err) { e.textContent = ''; }
}

/* ------------------------------------------------------------------ data */
function onData(m) {
  if (!m || typeof m !== 'object' || !m.pc) return;
  M = m; TASKS = plannerTasks(); render();
}
W.addEventListener('ren:data', (e) => onData(e.detail));
W.addEventListener('storage', (e) => { if (e.key === 'ren.planner.tasks' || e.key === 'ren.personal.home') { TASKS = plannerTasks(); render(); } });
let agT = 0;
async function loadAgency() {
  agT = Date.now();
  let doc = null, failed = false;
  try {
    const c = typeof AbortController === 'function' ? new AbortController() : null, tm = c ? setTimeout(() => c.abort(), 12000) : 0;
    const r = await fetch('agency_bot.json?t=' + Math.floor(Date.now() / 600000), { cache: 'no-cache', ...(c ? { signal: c.signal } : {}) });
    clearTimeout(tm);
    doc = r.ok ? await r.json() : null;
  } catch (e) { failed = true; }
  try { AGM = failed ? { ok: false } : AG.buildModel(doc); } catch (e) { AGM = { ok: false }; }
  render();
}
D.addEventListener('visibilitychange', () => {
  if (D.hidden) return;
  dateLine(); TASKS = plannerTasks(); render();
  if (Date.now() - agT > 10 * 60 * 1000) loadAgency();
});
setInterval(() => { if (!D.hidden) { dateLine(); render(); } }, 30000);

function start() {
  build(); measure(); dateLine(); render();
  const h = fromHash();
  if (h) {   /* home.html#trading: that card open at once, no slide */
    IDS.forEach((id) => CARDS[id].card.classList.add('is-drag'));
    open(h, { noHash: true, quiet: true });
    requestAnimationFrame(() => requestAnimationFrame(() => IDS.forEach((id) => CARDS[id].card.classList.remove('is-drag'))));
  } else layout();
  IDS.forEach((id) => { if (id !== openId) CARDS[id].det.setAttribute('inert', ''); });
  try { const m0 = REN().last && REN().last.m; if (m0) onData(m0); } catch (e) { /* the first 'ren:data' draws it */ }
  loadAgency();
  if (D.fonts && D.fonts.ready) D.fonts.ready.then(() => { measure(); layout(); });
}
/* rooms.js (a deferred classic script) runs before this module; wait for it just in case */
if (W.OLY_ROOMS) start(); else if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', start); else start();

W.WALLET = {
  ready: () => !!M,
  ids: IDS.slice(),
  card: (id) => { const b = bandOf(id); return { live: b.live, n: b.n, l: b.l, sub: b.sub, dot: dotLevel(id), href: META[id] && META[id].href }; },
  open: (id) => open(id),
  close: () => close(),
  state: () => openId,
};
