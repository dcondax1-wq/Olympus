/* HOME: five cards (owner 2026-12-17 21:45 ET: "a home page with like 5 cards I can click on ... too bubbly, too big, too confusing,
 * unorganized. I have no idea where anything is"). Replaces the Deck card stack (deck.js / deck.css, removed 12-18).
 * One column of five plain cards, each a link: Trading, Money, Agency, Planner, JARVIS. Each card shows its one live number (the same
 * numbers the Deck showed), one live status line, a dot on its icon (red = needs you now, amber = look today, green = good news,
 * purple = a trade is open, none = nothing to do) and, in grey, what is inside it, so nothing is hidden behind a gesture.
 * Data: the live model from ren-live.js ('ren:data', window.REN.last.m: the PC report, accounts, ops, money file, the week), the agency
 * bot's file (./agency_bot.json via agencybotcore.js, the Agency tab's reader) and the planner's tasks on this phone (localStorage
 * 'ren.planner.tasks'). No data yet = "waiting for data" / "-". Every value from data is escaped before it reaches the page.
 * window.HOME5 = { ready, card(id) } for the tests. */
import * as AG from './agencybotcore.js?v=1';

const W = window, D = document;
const $ = (s, r) => (r || D).querySelector(s);
const esc = (s) => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const WAIT = 'waiting for data';
const plural = (n, one, many) => n + ' ' + (n === 1 ? one : (many || one + 's'));

/* $ with cents only when the amount has cents, a true minus sign; '-' when there is no number */
function usd(x, sign) {
  const v = num(x); if (v == null) return '-';
  const a = Math.round(Math.abs(v) * 100) / 100, whole = Math.round(a) === a;
  const s = whole ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (v < 0 && a > 0 ? '\u2212' : sign && v > 0 && a > 0 ? '+' : '') + '$' + s;
}
const usd0 = (x, sign) => usd(num(x) == null ? null : Math.round(x), sign);
const REN = () => W.REN || {};
const priorities = () => { try { return M && REN().priorities ? REN().priorities(M) : []; } catch (e) { return []; } };

/* the planner's task list (the same rule as today.html / the Deck): open, not someday / waiting / inbox, due today or earlier */
function plannerTasks() {
  try {
    const t = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), d = new Date();
    const day = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    if (!Array.isArray(t)) return [];
    return t.filter((x) => x && x.text && !x.done && x.status !== 'someday' && x.status !== 'waiting' && x.status !== 'inbox' && (x.due ? x.due <= day : x.status == null || x.status === 'today' || x.top === day));
  } catch (e) { return []; }
}

/* ------------------------------------------------------------------ the five cards */
const IDS = ['trading', 'money', 'agency', 'planner', 'jarvis'];
const META = {
  trading: { name: 'Trading', icon: 'i-trading', href: 'trading.html', inside: 'Bots \u00b7 accounts \u00b7 Data room' },
  money: { name: 'Money', icon: 'i-money', href: 'money.html', inside: 'Payouts \u00b7 cash flow \u00b7 expenses' },
  agency: { name: 'Agency', icon: 'i-agency', href: 'agency.html', inside: 'Leads \u00b7 drafts to OK \u00b7 offers' },
  planner: { name: 'Planner', icon: 'i-planner', href: 'planner.html', inside: 'Today \u00b7 this week \u00b7 tasks' },
  jarvis: { name: 'JARVIS', icon: 'i-jarvis', href: 'more.html', inside: 'Ask anything \u00b7 all apps \u00b7 settings' },   // 12-18: the JARVIS tab, never the old JARVIS screen
};
let M = null, AGM = null, TASKS = plannerTasks();

/* what each card shows: { sub: status line, n: the number, l: its label, tone } */
function bandOf(id) {
  if (id === 'trading') {
    if (!M) return { sub: WAIT, n: '-', l: 'today' };
    const o = M.ops || {}, a = o.armed || {};
    let sub;
    if (M.pc.state === 'down') sub = M.pc.label;
    else {
      const arm = a.n == null ? 'armed: no word' : !a.of ? 'no account on' : a.n === a.of ? a.n + ' armed' : a.n + ' of ' + a.of + ' armed';
      const st = M.pc.state === 'trade' ? 'in a trade' : M.pc.state === 'flat' ? 'flat' : 'no PC report yet';
      sub = arm + ' \u00b7 ' + st;
    }
    return { sub, n: M.today && M.today.v != null ? usd0(M.today.v, true) : '-', l: 'today', tone: M.today ? M.today.tone : '' };
  }
  if (id === 'money') {
    /* a draft expense to OK is the reason for the amber dot, so it is said on the card too */
    const at = M && M.atlas, dn = M && M.money && M.money.drafts ? M.money.drafts.n || 0 : 0;
    const dr = dn ? ' \u00b7 ' + plural(dn, 'expense') + ' to OK' : '';
    if (!at || at.toGo == null) return { sub: (M ? 'ATLAS: waiting for the PC report' : WAIT) + dr, n: '-', l: 'to go' };
    if (at.toGo <= 0) return { sub: 'ATLAS can ask for its first payout' + dr, n: 'Ready', l: 'payout', tone: 'pos' };
    return { sub: 'to the ATLAS first payout' + (at.asOf ? ' (' + at.asOf + ' report)' : '') + dr, n: usd0(at.toGo), l: 'to go' };
  }
  if (id === 'agency') {
    if (!AGM) return { sub: WAIT, n: '-', l: '' };
    if (!AGM.ok) return { sub: 'The agency bot has no data yet', n: '-', l: '' };
    const c = AGM.money.clients;
    return { sub: c ? plural(c, 'client') + ' \u00b7 ' + usd0(AGM.money.mrr) + ' a month' : 'No clients yet', n: String(AGM.pipeline.waiting), l: 'drafts to OK' };
  }
  if (id === 'planner') {
    const nx = M && M.events && M.events[0];
    const sub = !M ? WAIT : nx ? 'Next: ' + nx.title.replace(/\s*\(.*\)$/, '') + ' ' + nx.dayLc + (nx.at ? ' ' + nx.at : '') : 'Nothing in the next 7 days';
    if (!M) return { sub, n: '-', l: 'need you' };
    const n = priorities().length + TASKS.length;
    return { sub, n: String(n), l: n === 1 ? 'needs you' : 'need you', tone: n ? 'amber' : '' };
  }
  return { sub: 'Ask about trades or money', n: '', l: '' };
}

/* the dot: critical (red) / attention (amber) / good (green) / info (purple) / none */
function dotLevel(id) {
  if (!M) return 'none';
  if (id === 'trading') return M.pc.planned ? 'none' : M.pc.state === 'down' || (M.ops && M.ops.level === 'bad') ? 'critical' : M.pc.state === 'trade' ? 'info' : M.ops && M.ops.level === 'warn' ? 'attention' : 'good';
  if (id === 'money') return M.atlas && M.atlas.toGo != null && M.atlas.toGo <= 0 ? 'good' : M.money && M.money.drafts && M.money.drafts.n ? 'attention' : 'none';
  if (id === 'planner') return priorities().length + TASKS.length > 0 ? 'attention' : 'none';
  if (id === 'agency') return AGM && AGM.ok && AGM.pipeline && AGM.pipeline.waiting > 0 ? 'attention' : 'none';
  return 'none';
}
const DOT_WORD = { critical: 'needs you now', attention: 'look today', good: 'good', info: 'a trade is open', none: '' };

const I = (id, cls) => '<svg class="ico' + (cls ? ' ' + cls : '') + '" aria-hidden="true" focusable="false"><use href="#' + id + '"/></svg>';
function cardHTML(id) {
  const m = META[id], b = bandOf(id), dot = dotLevel(id);
  const tone = b.tone === 'pos' ? ' pos' : b.tone === 'neg' ? ' neg' : b.tone === 'amber' ? ' amber' : '';
  const label = m.name + ': ' + b.sub + (b.n ? ', ' + b.n + (b.l ? ' ' + b.l : '') : '') + (DOT_WORD[dot] ? ' (' + DOT_WORD[dot] + ')' : '') + '. Inside: ' + m.inside.replace(/ \u00b7 /g, ', ') + '.';
  return '<a class="h5-card" href="' + m.href + '" data-id="' + id + '" aria-label="' + esc(label) + '">' +
    '<span class="h5-ic">' + I(m.icon) + '<i class="h5-dot ' + dot + '"></i></span>' +
    '<span class="h5-tx"><span class="h5-t">' + esc(m.name) + '</span>' +
    '<span class="h5-s">' + esc(b.sub) + '</span>' +
    '<span class="h5-in">' + esc(m.inside) + '</span></span>' +
    '<span class="h5-v">' + (b.n ? '<span class="h5-n"><span class="h5-num' + tone + '">' + esc(b.n) + '</span>' + (b.l ? '<span class="h5-lab">' + esc(b.l) + '</span>' : '') + '</span>' : '') +
    I('i-chev-right', 'h5-chev') + '</span></a>';
}

const list = $('#h5list');
function render() {
  if (!list) return;
  for (const id of IDS) {
    let li = list.querySelector('li[data-for="' + id + '"]');
    if (!li) { li = D.createElement('li'); li.dataset.for = id; list.appendChild(li); }
    const h = cardHTML(id);
    if (li.innerHTML !== h) li.innerHTML = h;
  }
}

/* date + New York time under the name */
function dateLine() {
  const el = $('#h5date'); if (!el) return;
  try {
    const d = new Date();
    const day = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'long', month: 'short', day: 'numeric' }).format(d);
    const t = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(d);
    el.textContent = day + ' \u00b7 ' + t + ' New York';
  } catch (e) { el.textContent = ''; }
}

/* ------------------------------------------------------------------ data */
function onData(m) {
  if (!m || typeof m !== 'object' || !m.pc) return;
  M = m; TASKS = plannerTasks(); render();
}
W.addEventListener('ren:data', (e) => onData(e.detail));
W.addEventListener('storage', (e) => { if (e.key === 'ren.planner.tasks') { TASKS = plannerTasks(); render(); } });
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
setInterval(() => { if (!D.hidden) dateLine(); }, 30000);

dateLine(); render();
try { const m0 = REN().last && REN().last.m; if (m0) onData(m0); } catch (e) { /* the first 'ren:data' draws it */ }
loadAgency();

W.HOME5 = {
  ready: () => !!M,
  card: (id) => { const b = bandOf(id); return { sub: b.sub, n: b.n, l: b.l, dot: dotLevel(id), href: META[id] && META[id].href }; },
};
