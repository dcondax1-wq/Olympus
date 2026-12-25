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
 * 12-25: nowLine() = the ONE thing that matters now, on top (its card is the lit one); the press answers in the same frame; Back returns to
 *   the same card, scroll, search and Everything list; an opened card's main page is fetched ahead.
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

/*NOW: pure, no page; tests/test_home_now.py runs this block in node. It never says to arm, start or place anything. */
const $0 = (v) => '$' + Math.round(v).toLocaleString('en-US');
const n1 = (n, one) => `${n} ${one}${n === 1 ? '' : 's'}`;

/** -> { t: the line, s: the detail, href, area: the card it belongs to, tone: '' | 'bad' | 'calm' } */
function nowLine(m, tasks, bot) {
  const T = Array.isArray(tasks) ? tasks : [], B = bot || 'Zlarior';
  const task = () => { const x = T[0]; return { t: String(x.text), s: T.length > 1 ? `First of ${T.length} tasks for today` : 'Your task for today', href: 'planner.html#daily', area: 'planner', tone: '' }; };
  if (!m || !m.pc) return T.length ? task() : null;
  const pc = m.pc, a = (m.ops && m.ops.armed) || {}, at = m.atlas, k7 = m.k7;
  if (pc.state === 'trade') {
    const o = (Array.isArray(m.trades) ? m.trades : []).find((x) => x && x.open);
    const who = o ? `${o.bot === 'lit' ? B : o.who || 'A bot'} is ${o.side ? o.side + ' now' : 'in a trade'}` : 'A bot is in a trade';
    return { t: who, s: 'See the entry, stop and target', href: '../nq/live.html', area: 'trading', tone: '' };
  }
  if (pc.state === 'down' && !pc.planned) return { t: pc.label || 'PC silent', s: pc.sub || 'No word from the PC', href: '../nq/pchealth.html', area: 'trading', tone: 'bad' };
  if (at && num(at.toGo) != null && at.toGo <= 0) return { t: 'ATLAS can ask for its first payout', s: 'See the payout line', href: '../nq/payouts.html', area: 'money', tone: '' };
  if (k7 && k7.hard) {
    const days = Math.round((Date.parse(k7.hard + 'T12:00:00Z') - (num(m.now) || Date.now() / 1000) * 1000) / 864e5);
    if (days <= 4) {
      const day = new Date(k7.hard + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'long', month: 'short', day: 'numeric' }), c = k7.due || k7.n;
      return { t: `${n1(c, 'account')} need${c === 1 ? 's' : ''} a trade by ${day}`, s: k7.on ? 'Keep-alive is on: it trades 1 micro while the PC is on' : 'MFFU 7-day rule · keep-alive is off', href: 'mffu.html', area: 'trading', tone: '' };
    }
  }
  if (T.length) return task();
  const dr = m.money && m.money.drafts, dec = m.decisions && Array.isArray(m.decisions.top) ? m.decisions.top[0] : null;
  if (dec) return { t: m.decisions.n > 1 ? `${m.decisions.n} decisions wait for your yes or no` : 'One decision waits for your yes or no', s: dec.q, href: '../business/plan.html#decide', area: 'planner', tone: '' };
  if (dr && dr.n) return { t: `${n1(dr.n, 'expense')} to confirm`, s: num(dr.total) != null ? `${$0(dr.total)}, not counted until you say yes` : 'Not counted until you say yes', href: '../ledger/', area: 'money', tone: '' };
  const e = Array.isArray(m.events) ? m.events.find((x) => x.kind === 'news') : null;
  if (e && e.dayWord === 'Today') return { t: `${String(e.title).replace(/\s*\(.*\)$/, '')} today${e.at ? ' at ' + e.at : ''}`, s: 'High-impact news · New York time', href: 'hubs/calendar.html', area: 'data', tone: '' };
  const next = a.paused ? `Trading is paused until ${a.paused}` : at && num(at.toGo) != null ? `ATLAS is ${$0(at.toGo)} from its first payout` : e ? `Next: ${String(e.title).replace(/\s*\(.*\)$/, '')} ${e.dayLc}` : pc.planned ? 'The PC is off today, your choice' : 'No report from the PC yet';
  return { t: 'Nothing needs you right now', s: next, href: a.paused ? 'trading.html' : at ? 'mffu.html' : 'planner.html#daily', area: '', tone: 'calm' };
}

/* the same list wallet.js counts: open, on for today or late; late first, then priority */
function todayTasks(raw, day) {
  if (!Array.isArray(raw)) return [];
  return raw.filter((x) => x && x.text && !x.done && x.status !== 'someday' && x.status !== 'waiting' && x.status !== 'inbox' && (x.due ? x.due <= day : x.status == null || x.status === 'today' || x.top === day))
    .sort((a, b) => ((b.due && b.due < day ? 1 : 0) - (a.due && a.due < day ? 1 : 0)) || ((a.prio || 4) - (b.prio || 4)));
}
/*END NOW*/

/* the planner's task list (the same rule as today.html): open, not someday / waiting / inbox, due today or earlier */
function plannerTasks() {
  try {
    const t = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), d = new Date();
    const day = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    return todayTasks(t, day);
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
    if (id === 'money') strip.insertBefore(el('span', 'w-usd'), live);   /* the $ beside 'to the first payout' */
    face.appendChild(el('i', 'w-glint')); face.appendChild(strip); face.appendChild(big); face.appendChild(sub);
    const det = el('div', 'w-detail'); det.id = 'wd-' + id; det.setAttribute('role', 'region'); det.setAttribute('aria-label', m.name + ' pages');
    const go = el('a', 'w-go'); go.href = m.href; go.appendChild(el('span', null, 'Open ' + m.name)); go.appendChild(svg('i-chev-right'));
    const ul = el('ul', 'w-plist');
    det.appendChild(go); det.appendChild(ul); det.appendChild(el('p', 'w-hint', 'Swipe the card down or tap the stack below to close'));
    card.appendChild(face); card.appendChild(det);
    stack.insertBefore(card, tuck);
    face.addEventListener('click', () => { if (dragMoved) { dragMoved = false; return; } openId === id ? close() : open(id); });
    CARDS[id] = { card, face, strip, dot, lt, nn, nl, sub, ul, det, go };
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
    if (id === 'money') { const u = $('.w-usd', C.strip); if (u) u.textContent = b.live === 'to the first payout' ? b.n : ''; }
  });
  drawNow();
}
/* the line on top, and the light on its card */
let slow = false;
function drawNow() {
  const a = $('#wnow'); if (!a) return;
  const x = nowLine(M, TASKS, (W.OLYMPUS_NAMES || {}).bot) || { t: slow ? 'No data yet' : 'Checking your day', s: slow ? 'It fills in when the phone is online' : 'Reading the latest report', href: 'trading.html', area: '', tone: 'calm' };
  a.setAttribute('href', x.href); a.dataset.area = x.area; a.dataset.tone = x.tone;
  $('.w-nt', a).textContent = x.t; $('.w-ns', a).textContent = x.s;
  const quiet = !!(M && M.pc.state === 'down');   /* nothing is live while the PC is off: the 'Live' tags step aside */
  IDS.forEach((id) => CARDS[id] && CARDS[id].card.classList.toggle('is-lit', id === x.area));
  if (stack) stack.querySelectorAll('.w-tag').forEach((t) => { if (t.textContent === 'Live') t.hidden = quiet; });
}

/* ------------------------------------------------------------------ the layout (transform only) */
let openId = null, geo = { cardH: 156, peek: 64 };
function measure() {
  if (!stack) return;
  const cardH = 156;   /* the front card stays short: the open card's list gets the room */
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
  layout(); render(); warm(META[id].href);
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

/* ---- the press */
let on = null;
const off = () => { if (on) { on.classList.remove('is-press'); on = null; } };
D.addEventListener('pointerdown', (e) => {
  off();
  const t = e.target.closest && e.target.closest('.w-face, .w-go, .w-chart, .pfc, .w-now, .w-allb, .w-plist a, .w-res a, .w-all a'); if (!t) return;
  if (t.classList.contains('w-face')) { const r = t.getBoundingClientRect(), g = $('.w-glint', t); if (g) { g.style.setProperty('--gx', (e.clientX - r.left) + 'px'); g.style.setProperty('--gy', (e.clientY - r.top) + 'px'); } }
  on = t; t.classList.add('is-press');
  if (t.tagName === 'A') warm(t.getAttribute('href'));
}, { passive: true });
['pointerup', 'pointercancel', 'pagehide', 'pageshow', 'blur'].forEach((k) => W.addEventListener(k, off, { passive: true }));

/* ---- warm pages */
const got = new Set();
function warm(href) {
  const u = String(href || '').split('#')[0]; if (!u || got.has(u) || (navigator.connection && navigator.connection.saveData)) return;
  got.add(u); try { fetch(u, { priority: 'low' }).catch(() => { got.delete(u); }); } catch (e) { /* it loads on the tap */ }
}
/* ---- Everything: every page of rooms.js, by area */
const btn = $('#wallb'), box = $('#wall');
function everything(open) {
  if (!btn || !box) return;
  if (open && !box.firstChild) ((W.OLY_ROOMS && W.OLY_ROOMS.rooms) || []).forEach((r) => {
    const s = el('section'), h = el('h2', null, r.name), ul = el('ul'); s.dataset.id = r.id; h.insertBefore(el('i'), h.firstChild);
    r.items.forEach((it) => { const li = el('li'), a = el('a'), tx = el('span'); a.href = it.href; tx.appendChild(el('b', null, it.t)); tx.appendChild(el('small', null, it.d)); a.appendChild(tx); a.appendChild(svg('i-chev-right')); li.appendChild(a); ul.appendChild(li); });
    s.appendChild(h); s.appendChild(ul); box.appendChild(s);
  });
  box.hidden = !open; btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  const n = $('#walln'); if (n) n.textContent = open ? 'Close' : plural(((W.OLY_ROOMS && W.OLY_ROOMS.flat()) || []).length, 'page');
}
if (btn) btn.addEventListener('click', () => { const o = box.hidden; everything(o); if (o) btn.scrollIntoView({ block: 'start', behavior: RM() ? 'auto' : 'smooth' }); });
/* ---- the place */
const KEY = 'oly.home.place', openList = () => (openId ? CARDS[openId].det : null);
W.addEventListener('pagehide', () => {
  const d = openList(); try { sessionStorage.setItem(KEY, JSON.stringify({ card: openId, det: d ? d.scrollTop : 0, y: W.scrollY, q: find ? find.value : '', all: !!(box && !box.hidden) })); } catch (e) { /* private mode */ }
});
/* start() calls this last: only when he came Back (a tap on Home opens the closed stack at the top) */
function restore() {
  let p = null;
  try { if (performance.getEntriesByType('navigation')[0].type === 'back_forward') p = JSON.parse(sessionStorage.getItem(KEY) || 'null'); } catch (e) { /* opens at the top */ }
  if (!p) return;
  if (p.q && find) { find.value = p.q; search(); }
  if (p.all) everything(true);
  requestAnimationFrame(() => { const d = openList(); if (d && p.card === openId) d.scrollTop = p.det || 0; else if (!d && p.y) W.scrollTo(0, p.y); });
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
  build(); measure(); dateLine(); render(); everything(false);
  setTimeout(() => { slow = true; if (!M) drawNow(); }, 12000);
  const h = fromHash();
  if (h) {   /* home.html#trading: that card open at once, no slide */
    IDS.forEach((id) => CARDS[id].card.classList.add('is-drag'));
    open(h, { noHash: true, quiet: true });
    requestAnimationFrame(() => requestAnimationFrame(() => IDS.forEach((id) => CARDS[id].card.classList.remove('is-drag'))));
  } else layout();
  IDS.forEach((id) => { if (id !== openId) CARDS[id].det.setAttribute('inert', ''); });
  try { const m0 = REN().last && REN().last.m; if (m0) onData(m0); } catch (e) { /* the first 'ren:data' draws it */ }
  loadAgency(); restore();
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
