/* HOME, VERSION B: WORLDS (home-b.html, home-b.css; docs/HOME_WAVE_1225.md). Today on the summit, then the seven areas, one full screen each.
 * - Every number comes from the live model (ren-live.js 'ren:data': the PC report, which already turns a stopped bot's practice money into
 *   the last real report), the agency bot's public file, nq/brief.json (market closes) and what this phone keeps (planner, personal).
 *   Text goes in as text. No data yet = it says so. Old numbers carry their day.
 * - Scrolling is the browser's own, sideways (scroll-snap) and up / down (each world's sheet). This script only listens.
 * - One <video> for the whole page: it goes to the world on screen once the swipe has come to rest. It holds still under the opening film,
 *   in the background, with Reduce Motion and with Data Saver; the sharp still is always underneath (its first frame).
 * window.WORLDS = { ids, ready, at, go(id), face(id), video } for the tests. */
import * as AG from './agencybotcore.js?v=1';
import { botOnBy } from './trading-lanes.js?v=1';

const W = window, D = document, H = D.documentElement, V = '?v=1';
const $ = (s, r) => (r || D).querySelector(s);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const REN = () => W.REN || {};
const calm = !!(W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches);
let M = null, AGM = null, MKT = null, slow = false;

/*NOW: pure, no page (the same rules as wallet.js; tests/test_home_b.py runs this block in node). It never says to arm, start or place anything. */
const $0 = (v) => (v < 0 ? '\u2212' : '') + '$' + Math.abs(Math.round(v)).toLocaleString('en-US');
const n1 = (n, one, many) => `${n} ${n === 1 ? one : many || one + 's'}`;
const bare = (s) => String(s || '').replace(/\s*\(.*\)$/, '').replace(/\bFOMC\b/g, 'Fed');
const dayName = (ymd, o) => new Date(ymd + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'long', month: 'short', day: 'numeric', ...(o || {}) });
const day3 = (ymd) => dayName(ymd, { weekday: 'short' }).replace(',', '');      /* Mon Dec 28 */
/* a calendar line in his words; the keep-alive only trades while the bot runs, so it never says that it will */
function evOf(e, botBy) {
  const ka = /keep-alive: (\d+) account/.exec(e.title), own = e.kind !== 'news', d = /^(Today|Tomorrow)$/.test(e.dayWord) || !e.date ? e.dayWord : day3(e.date), at = /M$/.test(e.at || '') ? e.at + ' ET' : own ? '' : e.at || '';
  return { t: ka ? 'Keep-alive trades' : own ? '7-day rule deadline' : bare(e.title), s: ka ? `${n1(+ka[1], 'account')}, 1 micro each. Needs the bot on` : own ? `${(/\((.*)\)/.exec(e.title) || [])[1] || 'MFFU rule'}. Needs the bot on${botBy ? ' ' + botBy : ''}` : 'High-impact news', d, at };
}
const daysTo = (ymd, m) => Math.round((Date.parse(ymd + 'T12:00:00Z') - (num(m.now) || Date.now() / 1000) * 1000) / 864e5);

/** -> { t: the line, s: the detail, href, area, tone: '' | 'bad' | 'calm', act: the button } */
function nowLine(m, tasks, bot, botBy) {
  const T = Array.isArray(tasks) ? tasks : [], B = bot || 'Zlarior';
  const task = () => ({ t: String(T[0].text), s: T.length > 1 ? `First of ${T.length} tasks for today` : 'Your task for today', href: 'planner.html#daily', area: 'planner', tone: '', act: 'Open today\u2019s plan' });
  if (!m || !m.pc) return T.length ? task() : null;
  const pc = m.pc, a = (m.ops && m.ops.armed) || {}, at = m.atlas, k7 = m.k7;
  if (pc.state === 'trade') {
    const o = (Array.isArray(m.trades) ? m.trades : []).find((x) => x && x.open);
    return { t: o ? `${o.bot === 'lit' ? B : o.who || 'A bot'} is ${o.side ? o.side + ' now' : 'in a trade'}` : 'A bot is in a trade', s: 'Entry, stop and target are on the trade page', href: '../nq/live.html', area: 'trading', tone: '', act: 'Watch the trade' };
  }
  if (pc.state === 'down' && !pc.planned) return { t: pc.label || 'PC silent', s: pc.sub || 'No word from the PC', href: '../nq/pchealth.html', area: 'trading', tone: 'bad', act: 'See what the PC said last' };
  if (at && num(at.toGo) != null && at.toGo <= 0) return { t: 'ATLAS can ask for its first payout', s: 'The payout line is reached', href: '../nq/payouts.html', area: 'money', tone: '', act: 'See the payout line' };
  if (k7 && k7.hard && daysTo(k7.hard, m) <= 4) {
    const c = k7.due || k7.n, need = `${n1(c, 'account')} need${c === 1 ? 's' : ''} a trade`, by = `Needs the bot on${botBy ? ' ' + botBy : ''}.`, go = { href: 'mffu.html', area: 'trading' };
    if (daysTo(k7.hard, m) <= 1) return { t: `${need} ${daysTo(k7.hard, m) <= 0 ? 'today' : 'by ' + day3(k7.hard)}`, s: by, ...go, tone: '', act: c === 1 ? 'See which account' : 'See which accounts' };
    /* days away: his day is the line, the deadline is the button (Trading's world counts the days) */
    const n = m.decisions && m.decisions.n, e = (Array.isArray(m.events) ? m.events : []).map(evOf).find((x, i) => m.events[i].kind === 'news');
    return { t: T.length ? String(T[0].text) : 'Nothing planned today', s: T.length > 1 ? `First of ${T.length} tasks for today` : T.length ? 'Your task for today' : n ? `${n1(n, 'decision')} wait${n === 1 ? 's' : ''} for your yes or no.` : e ? `Next: ${e.t}, ${e.d}.` : 'The calendar is clear too.',
      ...go, tone: '', act: `${need} by ${day3(k7.hard)}`, sub: by, open: 'planner.html#daily' };
  }
  if (T.length) return task();
  const dr = m.money && m.money.drafts, dec = m.decisions && Array.isArray(m.decisions.top) ? m.decisions.top[0] : null;
  if (dec) return { t: m.decisions.n > 1 ? `${m.decisions.n} decisions wait for your yes or no` : 'One decision waits for your yes or no', s: dec.q, href: '../business/plan.html#decide', area: 'planner', tone: '', act: 'Answer it' };
  if (dr && dr.n) return { t: `${n1(dr.n, 'expense')} to confirm`, s: num(dr.total) != null ? `${$0(dr.total)}, not counted until you say yes` : 'Not counted until you say yes', href: '../ledger/', area: 'money', tone: '', act: 'Check the expenses' };
  const e = Array.isArray(m.events) ? m.events.find((x) => x.kind === 'news') : null;
  if (e && e.dayWord === 'Today') return { t: `${bare(e.title)} today${e.at ? ' at ' + e.at : ''}`, s: 'High-impact news, New York time', href: 'hubs/calendar.html', area: 'data', tone: '', act: 'Open the event clock' };
  const next = a.paused ? `Trading is paused until ${a.paused}` : at && num(at.toGo) != null ? `ATLAS is ${$0(at.toGo)} from its first payout` : e ? `Next: ${bare(e.title)} ${e.dayLc}` : pc.planned ? 'The PC is off today, your choice' : 'No open trade';
  return { t: 'Nothing needs you right now', s: next, href: a.paused ? 'trading.html' : at ? 'mffu.html' : 'planner.html#daily', area: '', tone: 'calm', act: a.paused ? 'Open Trading' : at ? 'See every account' : 'Plan the day' };
}

/* open, on for today or late; late first, then priority (the planner's own rule) */
function todayTasks(raw, day) {
  if (!Array.isArray(raw)) return [];
  return raw.filter((x) => x && x.text && !x.done && x.status !== 'someday' && x.status !== 'waiting' && x.status !== 'inbox' && (x.due ? x.due <= day : x.status == null || x.status === 'today' || x.top === day))
    .sort((a, b) => ((b.due && b.due < day ? 1 : 0) - (a.due && a.due < day ? 1 : 0)) || ((a.prio || 4) - (b.prio || 4)));
}

/* questions JARVIS can answer from today's files, made from what is true right now; the first one is the headline */
function questions(m, tasks) {
  const q = [], at = m && m.atlas, k7 = m && m.k7;
  if (k7 && k7.hard && k7.due && daysTo(k7.hard, m) <= 4) q.push(`Which accounts need a trade by ${dayName(k7.hard, { month: undefined, day: undefined })}?`);
  if (at && num(at.toGo) != null && at.toGo > 0) q.push('How far is ATLAS from its first payout?');
  if (tasks && tasks.length) q.push('What should I do first today?');
  q.push('How did the bots do this week?', 'What news moves NQ next?', 'How much room does each account have?');
  return q.slice(0, 4);
}

const hm12 = (ms) => new Date(ms).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
const inWords = (ms) => { const x = Math.max(0, Math.round(ms / 6e4)); return x < 60 ? `${x} min` : x < 2880 ? `${Math.round(x / 60)} h` : `${Math.round(x / 1440)} days`; };

/** one world's face. c = { m, tasks, ag, mkt, personal, bot, slow, now(ms), pri }
 *  -> { k: small line, n: ONE number or line: ONE sentence, s: what it means, act: { t, s, href }, due: '' | 'due' | 'bad' } */
function faceOf(id, c) {
  const m = c.m, wait = c.slow ? 'No data yet. It fills in when the phone is online.' : 'Reading the latest report';
  const asOf = (x) => (x && x.asOf ? `, ${x.asOf} report` : '');
  if (id === 'today') {
    const x = nowLine(m, c.tasks, c.bot, c.botBy);
    if (!x) return { k: '', line: c.slow ? 'No report yet' : 'Checking your day', s: wait, act: { t: 'Open Trading', s: 'Bots, accounts and the NQ price', href: 'trading.html' }, due: '' };
    return { k: '', line: x.t, s: x.s, act: { t: x.act, s: x.sub || '', href: x.href }, due: x.tone === 'bad' ? 'bad' : '', tone: x.tone, open: x.open };
  }
  if (id === 'trading') {
    const all = { t: 'See every account', s: 'Balance, room and goal', href: 'mffu.html' };
    if (!m) return { k: '', line: 'Your bots and accounts', s: wait, act: all, due: '' };
    if (m.pc.state === 'down' && !m.pc.planned) return { k: '', line: m.pc.label || 'PC silent', s: m.pc.sub || '', act: { t: 'See what the PC said last', s: 'PC health', href: '../nq/pchealth.html' }, due: 'bad' };
    const a = (m.ops && m.ops.armed) || {}, k = m.pc.state === 'trade' ? 'In a trade now' : a.paused ? `Paused until ${a.paused}` : m.pc.planned ? 'PC off today, your choice' : 'No open trade';
    const k7 = m.k7, left = k7 && k7.hard ? daysTo(k7.hard, m) : 99, soon = left <= 4, nd = soon ? k7.due || k7.n : 0;
    const act = m.pc.state === 'trade' ? { t: 'Watch the trade', s: 'Entry, stop and target', href: '../nq/live.html' } : soon ? { t: nd === 1 ? 'See which account' : 'See which accounts', s: 'Every 7-day clock', href: '../nq/accounts.html' } : all;
    const due = left <= 0 ? 'due' : '';
    if (soon && m.pc.state !== 'trade') return { k: 'Next deadline', ...(left <= 0 ? { line: 'Last day' } : { n: n1(left, 'day') }), s: `${n1(nd, 'account')} need${nd === 1 ? 's' : ''} a trade ${left <= 0 ? 'today' : 'by ' + day3(k7.hard)}. Needs the bot on${c.botBy ? ' ' + c.botBy : ''}.`, act, due };
    if (m.today && num(m.today.v) != null && Math.round(m.today.v) !== 0) return { k, n: (m.today.v > 0 ? '+' : '') + $0(m.today.v), s: 'today, all accounts together', act, due };
    const L = m.lit; if (L && num(L.toGo) != null) return L.toGo <= 0 ? { k, line: `${c.bot} 50K reached its target`, s: 'The eval is at its profit goal' + asOf(L), act, due }
      : { k, n: $0(L.toGo), s: `until ${L.name} passes. ${num(L.room) != null ? $0(L.room) + ' of room left' : 'Room not reported'}${asOf(L)}.`, act, due };
    return { k, line: 'Every account in one place', s: 'No account numbers in the last report', act, due };
  }
  if (id === 'data') {
    const act = { t: 'Read what to expect', s: 'Market Brain, the next NQ session', href: '../nq/market.html' }, p = m && m.nq && num(m.nq.price), k = c.mkt;
    if (p != null) return { k: 'NQ now', n: Math.round(p).toLocaleString('en-US'), s: k && num(k.vix) != null ? `VIX ${k.vix.toFixed(1)}, ${k.vixWord}` : 'From the PC\u2019s own bars', act, due: '' };
    if (k && num(k.last) != null) return { k: `NQ, last price ${k.day}`, n: Math.round(k.last).toLocaleString('en-US'), s: [num(k.chg) != null ? `${k.chg < 0 ? 'Down' : 'Up'} ${Math.abs(Math.round(k.chg))} points that day` : '', num(k.vix) != null ? `VIX ${k.vix.toFixed(1)}, ${k.vixWord}` : ''].filter(Boolean).join('. ') + '.', act, due: '' };
    return { k: '', line: 'Every NQ session, in light', s: wait, act, due: '' };
  }
  if (id === 'jarvis') { const q = questions(m, c.tasks)[0]; return { k: 'Worth asking now', line: q, s: 'JARVIS answers from today\u2019s files.', act: { t: 'Ask it', s: 'Or say something else there', href: 'more.html?q=' + encodeURIComponent(q) }, due: '' }; }
  if (id === 'planner') {
    const n = c.tasks.length, e = m && Array.isArray(m.events) ? m.events[0] : null, v = e && evOf(e), nx = v ? `Next: ${v.t}, ${v.d}${v.at ? ' ' + v.at : ''}.${/keep-alive/.test(e.title) ? ' Needs the bot on.' : ''}` : '';
    const act = { t: n ? 'Work the list' : 'Plan today', s: n ? String(c.tasks[0].text).slice(0, 60) : 'Your three things, then the hours', href: 'planner.html#daily' };
    if (n) return { k: 'On for today', n: String(n), s: `${n === 1 ? 'task is' : 'tasks are'} open. ${nx}`, act, due: 'due' };
    return { k: 'Today', line: 'Your day is still open', s: nx || 'Nothing on the calendar for 7 days', act, due: '' };
  }
  if (id === 'money') {
    const at = m && m.atlas, dr = (m && m.money && m.money.drafts && m.money.drafts.n) || 0;
    const act = dr ? { t: `Confirm ${n1(dr, 'expense')}`, s: 'Not counted until you say yes', href: '../ledger/' } : { t: 'See the payout path', s: '$250 first, then up to $1,000', href: '../nq/payouts.html' };
    if (!at || num(at.toGo) == null) return { k: '', line: 'The first payout', s: m ? 'Waiting for ATLAS\u2019s numbers from the PC' : wait, act, due: '' };
    if (at.toGo <= 0) return { k: 'ATLAS', line: 'The first payout is ready to ask for', s: `${$0(at.profit)} made${asOf(at)}`, act, due: 'due', ring: 1 };
    return { k: 'ATLAS, first payout', n: $0(at.toGo), s: `to go. ${$0(at.profit)} of ${$0(at.goal)} is made${asOf(at)}.`, act, due: '', ring: Math.max(0, Math.min(1, at.profit / at.goal)) };
  }
  if (id === 'agency') {
    const A = c.ag, act = { t: 'Read the first one', s: 'Approve or skip, nothing sends itself', href: 'agency.html' };
    if (!A) return { k: '', line: 'Websites for local shops', s: wait, act: { ...act, t: 'Open Agency', s: 'Leads, drafts and offers' }, due: '' };
    if (!A.ok) return { k: '', line: 'Websites for local shops', s: 'The agency bot has no list yet', act: { ...act, t: 'Open Agency', s: 'Leads, drafts and offers' }, due: '' };
    const w = A.pipeline.waiting, cl = A.money.clients;
    if (!w) return { k: cl ? `${n1(cl, 'client')}, ${$0(A.money.mrr)} a month` : 'No client yet', line: 'Every draft is answered', s: 'The bot looks for new shops at night', act: { ...act, t: 'See the leads', s: 'Newest first' }, due: '' };
    return { k: cl ? `${n1(cl, 'client')}, ${$0(A.money.mrr)} a month` : 'The first client starts here', n: String(w), s: `${w === 1 ? 'email is' : 'emails are'} written and wait${w === 1 ? 's' : ''} for your OK.`, act, due: '' };
  }
  if (id === 'personal') {
    const P = c.personal, now = c.now, sh = P && (Array.isArray(P.shifts) ? P.shifts : []).find((o) => o && o.e > now);
    const bill = P && P.bills7 ? `${n1(P.bills7, 'bill')}${num(P.sum7) != null ? ', ' + $0(P.sum7) + ',' : ''} due in 7 days` : '';
    const act = { t: 'Open your week', s: 'Shifts, bills and dates, on this phone only', href: 'personal.html' };
    if (sh && sh.s <= now) return { k: 'On shift', n: inWords(sh.e - now), s: `left, done at ${hm12(sh.e)}. ${bill}`, act, due: P.late ? 'due' : '' };
    if (sh) return { k: 'Next shift', n: inWords(sh.s - now), s: `until ${new Date(sh.s).toLocaleDateString('en-US', { weekday: 'long' })} ${hm12(sh.s)}. ${bill}`, act, due: P.late ? 'due' : '' };
    if (bill) return { k: 'Bills', n: num(P.sum7) != null ? $0(P.sum7) : String(P.bills7), s: `${num(P.sum7) != null ? n1(P.bills7, 'bill') : P.bills7 === 1 ? 'bill' : 'bills'} due in 7 days.`, act: { ...act, t: 'See the bills', href: 'personal.html#bills' }, due: P.late ? 'due' : '' };
    if (P && P.any) return { k: 'This week', line: 'All clear', s: 'No shift and no bill in the next 7 days', act, due: '' };
    return { k: 'This week', line: 'When do you work next?', s: 'Add a shift and the countdown lives here.', act: { t: 'Add a shift', s: 'Stays on this phone', href: 'personal.html#work' }, due: '' };
  }
  return { k: '', line: '', s: '', act: { t: 'Open', s: '', href: 'home.html' }, due: '' };
}
/*END NOW*/

const IDS = ['today', 'trading', 'data', 'jarvis', 'planner', 'money', 'agency', 'personal'];
const NAME = { today: 'Today', trading: 'Trading', data: 'Data', jarvis: 'JARVIS', planner: 'Planner', money: 'Money', agency: 'Agency', personal: 'Personal' };
const PAGE = { trading: 'trading.html', data: 'data.html', jarvis: 'more.html', planner: 'planner.html', money: 'money.html', agency: 'agency.html', personal: 'personal.html' };
const today = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
const store = (k) => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } };
const ctx = () => { const P = store('ren.personal.home'); return { m: M, botBy: M && M.k7 && M.k7.hard ? ((/on (before .*)\.$/.exec(botOnBy(M.k7.hard)) || [])[1] || '') : '', tasks: todayTasks(store('ren.planner.tasks'), today()), ag: AGM, mkt: MKT, personal: P && typeof P === 'object' ? P : null, bot: (W.OLYMPUS_NAMES || {}).bot || 'Zlarior', slow, now: Date.now() }; };

const el = (tag, cls, text) => { const n = D.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
const NS = 'http://www.w3.org/2000/svg';
const sv = (tag, at) => { const n = D.createElementNS(NS, tag); for (const k in at) n.setAttribute(k, at[k]); return n; };
const icon = (id) => { const s = sv('svg', { class: 'ico', 'aria-hidden': 'true', focusable: 'false' }), u = sv('use', { href: '#i-' + id }); s.appendChild(u); return s; };
const put = (n, t) => { if (n.textContent !== t) n.textContent = t; };
const rooms = () => (W.OLY_ROOMS && W.OLY_ROOMS.rooms) || [];
const isNew = (it) => { const t = it.added ? Date.parse(it.added + 'T12:00:00') : NaN; return Number.isFinite(t) && Date.now() - t < 14 * 864e5; };

/* a row of a sheet: a link when it leads somewhere */
function row(t, s, v, href, v2) {
  const r = el(href ? 'a' : 'div', 'hs-row'); if (href) r.href = href;
  r.appendChild(el('b', '', t)); if (s) r.appendChild(el('small', '', s));
  if (v != null && v !== '') { const e = el('em', '', v); if (v2) e.appendChild(el('i', '', v2)); r.appendChild(e); }
  return r;
}
function pageRow(it) { const r = row(it.t, it.d, null, it.href); if (isNew(it)) r.firstChild.appendChild(el('span', 'wb-tag', 'New')); return r; }
function section(title) { const s = el('section', 'hs-sec'), h = el('div', 'hs-h'); h.appendChild(el('h2', '', title)); s.appendChild(h); return s; }

/* ------------------------------------------------------------------ building the eight worlds */
const track = $('#wbtrack'), dots = $('#wbdots'), title = $('#wname'), X = {};
let here = 0;
function build() {
  IDS.forEach((id, i) => {
    const w = el('section', 'wb-world'); w.id = 'world-' + id; w.dataset.world = id; w.setAttribute('aria-label', NAME[id]);
    const pic = el('div', 'wb-pic'), crop = el('div', 'wb-crop'), im = el('img'); im.alt = ''; im.decoding = i ? 'async' : 'sync'; im.addEventListener('error', () => { im.style.visibility = 'hidden'; }); im.addEventListener('load', () => { im.style.visibility = ''; }); crop.style.aspectRatio = `${PICS[id][0]} / ${PICS[id][1]}`; crop.appendChild(im); pic.appendChild(crop);
    const scroll = el('div', 'wb-scroll'), face = el('div', 'wb-face'), open = el('a', 'wb-open'), low = el('div', 'wb-low');
    const say = el('div', 'hs-say'), k = el('p', 'hs-k'), n = el('p', 'hs-num'), s = el('p', 'hs-sub'), act = el('a', 'hs-next'), at = el('b'), as = el('span'), tx = el('div');
    say.append(k, n, s); tx.append(at, as); act.append(tx, icon('chev-right'));
    if (id === 'today') { k.id = 'wdate'; act.id = 'wnow'; }
    const pull = el('button', 'wb-pull'); pull.type = 'button'; pull.append(icon('up'), el('span', '', id === 'today' ? 'More for today' : 'Everything in ' + NAME[id]));
    low.append(say, act, pull); face.append(open, low);
    const sheet = el('div', 'wb-sheet'), live = el('div', 'wb-now'), pages = el('div', 'wb-pages'); sheet.id = 'sheet-' + id; sheet.append(live, pages); pull.setAttribute('aria-controls', sheet.id);
    scroll.append(face, sheet); w.append(pic, scroll); track.appendChild(w);
    pull.addEventListener('click', () => scroll.scrollTo({ top: sheet.offsetTop - ($('.wb-top').offsetHeight || 60), behavior: calm ? 'auto' : 'smooth' }));
    scroll.addEventListener('scroll', () => up(id), { passive: true });
    const d = el('button'); d.type = 'button'; d.dataset.world = id; d.setAttribute('aria-label', NAME[id]); d.append(icon(id), el('span', '', NAME[id])); d.addEventListener('click', () => go(id, true)); dots.appendChild(d);
    X[id] = { w, pic, crop, im, scroll, open, k, n, s, act, at, as, live, pages, sheet, dot: d, sig: '' };
    if (id === 'money') overlay();
  });
}
/* the pictures: the same files as the pages behind them, so a tap keeps the world. Width : height, still, loop (none = a still picture).
   JARVIS's loop holds two rings, one above the other: the crop shows the upper one. Planner's sky is this hour's (h-planner lane, one per hour). */
const hourPic = () => { const d = new Date(); return `hs-planner-${String(Math.round(d.getHours() + d.getMinutes() / 60)).padStart(2, '0')}`; };
const PICS = { today: [1206, 2077, 'hs-home-c-summit', 1], trading: [1206, 2622, 'hs-world-trading', 1], data: [1206, 1626, 'hs-data-still'], jarvis: [1080, 1456, 'hs-jarvis-still', 'hs-jarvis-loop'], planner: [1206, 1980, hourPic], money: [1206, 1626, 'hs-money-coin', 1], agency: [1206, 2622, 'hs-agency-street', 1], personal: [1206, 2622, 'hs-personal-full', 1] };
const still = (id) => { const f = PICS[id][2]; return `assets/${typeof f === 'function' ? f() : f}.webp${V}`; };
const loop = (id) => { const f = PICS[id][3]; return f ? `assets/${f === 1 ? PICS[id][2] : f}.mp4${V}` : ''; };
/* the ring round the coin: how much of the first payout is made (in the picture's own pixels) */
const RING = { x: 603, y: 597, r: 374 };
function overlay() {
  const len = 2 * Math.PI * RING.r, o = sv('svg', { class: 'wb-live', viewBox: '0 0 1206 1626', 'aria-hidden': 'true' }), a = { cx: RING.x, cy: RING.y, r: RING.r, fill: 'none', 'stroke-linecap': 'round', transform: `rotate(-90 ${RING.x} ${RING.y})` };
  o.append(sv('circle', { ...a, stroke: 'rgba(195,166,255,.2)', 'stroke-width': 7 }), sv('circle', { ...a, stroke: '#C3A6FF', 'stroke-width': 9, 'stroke-dasharray': `0 ${len}`, class: 'wb-ring' }));
  o.dataset.len = len; o.style.visibility = 'hidden'; X.money.crop.appendChild(o); X.money.o = o;
}
function drawOverlay(id, f) {
  if (id === 'planner' && X.planner.im.getAttribute('src')) { const u = still(id); if (X.planner.im.getAttribute('src') !== u) X.planner.im.src = u; }
  const o = X[id].o; if (!o) return;
  const on = num(f.ring) != null, len = +o.dataset.len; o.style.visibility = on ? '' : 'hidden'; if (on) $('.wb-ring', o).setAttribute('stroke-dasharray', `${(len * f.ring).toFixed(1)} ${len.toFixed(1)}`);
}

/* ------------------------------------------------------------------ writing the numbers */
function dateText() { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' }).format(new Date()).replace(',', ''); } catch (e) { return ''; } }
function render() {
  const c = ctx();
  IDS.forEach((id) => {
    const x = X[id], f = faceOf(id, c); x.f = f;
    put(x.k, id === 'today' ? dateText() : f.k); x.k.hidden = !x.k.textContent;
    x.n.className = f.n ? 'hs-num' : 'hs-line'; put(x.n, f.n || f.line); put(x.s, f.s);
    put(x.at, f.act.t); put(x.as, f.act.s || ''); x.as.hidden = !f.act.s; if (x.act.getAttribute('href') !== f.act.href) x.act.setAttribute('href', f.act.href);
    x.open.href = PAGE[id] || f.open || f.act.href; x.open.setAttribute('aria-label', id === 'today' ? (f.open ? 'Open today\u2019s plan' : f.act.t) : 'Open ' + NAME[id]);
    if (f.due) x.dot.dataset.due = f.due; else delete x.dot.dataset.due;
    x.dot.setAttribute('aria-label', NAME[id] + (f.due ? ', due today' : ''));
    drawOverlay(id, f); sheet(id, c);
  });
}
function sheet(id, c) {
  const x = X[id], m = c.m, out = [];
  const add = (t, rows) => { rows = rows.filter(Boolean); if (rows.length) out.push([t, rows]); };
  if (id === 'today') {
    let pr = []; try { pr = m && REN().priorities ? REN().priorities(m) : []; } catch (e) { pr = []; }
    add('Needs you', pr.slice(0, 3).map((p) => [m.k7 && /^7-day rule/.test(p.text) ? `${n1(m.k7.due || m.k7.n, 'account')} need${(m.k7.due || m.k7.n) === 1 ? 's' : ''} a trade by ${day3(m.k7.hard)}` : p.due === 'Decide' && m.decisions && m.decisions.top && m.decisions.top[0] && m.decisions.top[0].q.startsWith(p.text.slice(0, 20)) ? m.decisions.top[0].q : p.text, p.due === 'Keep-alive on' ? 'Needs the bot on' : p.due, null, p.href]).concat(c.tasks.slice(0, 3).map((t) => [String(t.text), 'Your task', null, 'planner.html#daily'])));
    add('Coming up', ((m && m.events) || []).slice(0, 4).map((e) => { const v = evOf(e, c.botBy); return [v.t, v.s, v.d, e.kind === 'news' ? 'hubs/calendar.html' : 'mffu.html', v.at]; }));
  }
  if (id === 'trading' && m && m.ops && m.ops.armed && m.ops.armed.paused) add('Bots', [[`Paused until ${m.ops.armed.paused}`, 'No new trades, your choice', null, 'trading.html']]);
  if (id === 'trading') add('Accounts', ((m && m.accounts) || []).map((a) => [a.name, `${num(a.room) != null ? $0(a.room) + ' above its floor' : 'Room not reported'}${a.asOf ? ', ' + a.asOf + ' report' : ''}`, num(a.toGo) == null ? '-' : a.toGo <= 0 ? 'Reached' : $0(a.toGo), 'mffu.html', a.goalWord, num(a.goal) && num(a.profit) != null ? Math.max(0, Math.min(1, a.profit / a.goal)) : null]));
  if (id === 'data' && c.mkt) add('Last closes', [num(c.mkt.vix) != null && ['VIX', `The market\u2019s fear, ${c.mkt.vixWord}`, c.mkt.vix.toFixed(2), 'hubs/vol.html', c.mkt.vixDay], num(c.mkt.vxn) != null && ['VXN', 'The same for the Nasdaq', c.mkt.vxn.toFixed(2), 'hubs/vol.html', c.mkt.vixDay]]);
  if (id === 'jarvis') add('Ask one of these', questions(m, c.tasks).map((q) => [q, '', null, 'more.html?q=' + encodeURIComponent(q)]));
  if (id === 'planner') { add('Open today', c.tasks.slice(0, 5).map((t) => [String(t.text), t.due && t.due < today() ? 'Late' : 'Today', null, 'planner.html#daily'])); add('Coming up', ((m && m.events) || []).slice(0, 4).map((e) => { const v = evOf(e, c.botBy); return [v.t, v.s, v.d, 'planner.html#weekly', v.at]; })); }
  if (id === 'agency' && c.ag && c.ag.ok) add('The pipeline', [['Waiting for your OK', '', String(c.ag.pipeline.waiting), 'agency.html'], ['Clients', c.ag.money.clients ? '' : 'None yet', c.ag.money.clients ? $0(c.ag.money.mrr) : '', 'agency.html', c.ag.money.clients ? 'a month' : '']]);
  const sig = JSON.stringify(out); if (sig === x.sig) return; x.sig = sig;   /* nothing changed: a finger on a row keeps it */
  x.live.textContent = '';
  out.forEach(([t, rows]) => { const s = section(t); rows.forEach((r) => { const q = row(r[0], r[1], r[2], r[3], r[4]); if (num(r[5]) != null) { const b = el('span', 'wb-bar'), i = el('i'); i.style.transform = `scaleX(${r[5].toFixed(3)})`; b.appendChild(i); q.appendChild(b); } s.appendChild(q); }); x.live.appendChild(s); });
}
/* every page inside, from THE ONE MAP */
function pages() {
  rooms().forEach((r) => { const x = X[r.id]; if (!x || x.pages.firstChild) return; const s = section('Every page in ' + r.name); r.items.forEach((it) => s.appendChild(pageRow(it))); x.pages.appendChild(s); });
  const t = X.today.pages; if (t.firstChild) return;
  const s = section('Also here'), parts = $('#wbparts'); if (parts) while (parts.firstElementChild) s.appendChild(parts.firstElementChild); t.appendChild(s);
  const a = el('section', 'hs-sec'), f = el('details', 'hs-fold'), sm = el('summary', '', 'Everything'), n = el('small', '', n1(rooms().reduce((q, r) => q + r.items.length, 0), 'page')), box = el('div'); f.id = 'wallb'; n.id = 'walln'; box.id = 'wall'; sm.appendChild(n); f.append(sm, box); a.appendChild(f); t.appendChild(a);
  f.addEventListener('toggle', () => { if (f.open && !box.firstChild) rooms().forEach((r) => { const q = section(r.name); q.style.paddingLeft = q.style.paddingRight = '0'; r.items.forEach((it) => q.appendChild(pageRow(it))); box.appendChild(q); }); });
  const last = el('section', 'hs-sec'); last.appendChild(row('Classic view', 'The Home before this one', null, 'today.html')); t.appendChild(last);
  t.appendChild(el('p', 'hs-quiet wb-src', 'Numbers come from the last PC report, the money file, the agency bot and your planner.'));
}

/* ------------------------------------------------------------------ where he is */
let film = null, filmAt = -1, rest = 0;
let glide = 0;                                     /* the summit glides up as a still: a moving sky would show its join */
const held = () => D.hidden || (Date.now() < glide && !here) || H.classList.contains('forge-on') || H.classList.contains('oly-intro-on');
function up(id) { if (IDS[here] !== id) return; const s = X[id].scroll; H.classList.toggle('wb-in', s.scrollTop > 6); H.classList.toggle('wb-up', s.scrollTop > X[id].sheet.offsetTop - ($('.wb-top').offsetHeight || 60) - 8); }
function pic(i) { const x = X[IDS[i]]; if (x && !x.im.getAttribute('src')) x.im.src = still(IDS[i]); }
function mark(i) {
  if (i === here && X[IDS[i]].dot.hasAttribute('aria-current')) return;
  here = i; IDS.forEach((id, j) => { X[id].w.classList.toggle('is-here', j === i); if (j === i) X[id].dot.setAttribute('aria-current', 'true'); else X[id].dot.removeAttribute('aria-current'); });
  put(title, i ? NAME[IDS[i]] : 'Olympus'); up(IDS[i]); pic(i); pic(i + 1); pic(i - 1);
}
function settle() {                               /* the swipe has come to rest: this world lives, the last one is a picture again */
  const id = IDS[here]; pic(here);
  IDS.forEach((q, j) => { if (j !== here && X[q].scroll.scrollTop) X[q].scroll.scrollTop = 0; });
  const want = here ? '#' + id : ''; if (location.hash !== want) { try { history.replaceState(history.state, '', location.pathname + location.search + want); } catch (e) { /* file:// */ } }
  play(); warm(X[id].open.getAttribute('href'));
}
function play() {
  const save = navigator.connection && navigator.connection.saveData; if (calm || save || NOVID) return;
  if (!film) {
    film = D.createElement('video'); film.muted = true; film.loop = true; film.playsInline = true; film.preload = 'auto'; film.tabIndex = -1; film.disablePictureInPicture = true;
    ['muted', 'playsinline', 'webkit-playsinline'].forEach((k) => film.setAttribute(k, '')); film.setAttribute('aria-hidden', 'true');
    film.addEventListener('playing', () => { const v = film; if (v.requestVideoFrameCallback) v.requestVideoFrameCallback(() => v.classList.add('is-on')); else v.classList.add('is-on'); });
    film.addEventListener('error', () => film.classList.remove('is-on'));   /* the still stays */
  }
  if (held()) { film.pause(); return; }
const src = loop(IDS[here]);
  if (filmAt !== here) { film.classList.remove('is-on'); film.pause(); filmAt = here; if (src) { X[IDS[here]].crop.insertBefore(film, X[IDS[here]].im.nextSibling); film.src = src; } else { film.removeAttribute('src'); film.load(); film.remove(); } }
  if (!src) return;
  const p = film.play(); if (p && p.catch) p.catch(() => { /* Low Power Mode: the still stays */ });
}
const NOVID = /[?&]still=1(&|$)/.test(location.search);
function where() { const w = track.clientWidth || 1; return Math.max(0, Math.min(IDS.length - 1, Math.round(track.scrollLeft / w))); }
function go(id, smooth) { const i = IDS.indexOf(id); if (i < 0) return; const far = Math.abs(i - here) > 1; if (i === here) { X[id].scroll.scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' }); return; } pic(i); track.scrollTo({ left: i * track.clientWidth, behavior: smooth && !calm && !far ? 'smooth' : 'instant' }); }
track.addEventListener('scroll', () => { mark(where()); clearTimeout(rest); rest = setTimeout(settle, 140); }, { passive: true });
W.addEventListener('resize', () => { track.scrollTo({ left: here * track.clientWidth, behavior: 'instant' }); });
W.addEventListener('hashchange', () => { const h = location.hash.slice(1).toLowerCase(); go(IDS.includes(h) ? h : 'today'); });
D.addEventListener('keydown', (e) => {
  if (box && !box.hidden) { if (e.key === 'Escape') { e.preventDefault(); find(false); } return; }
  if (e.target.closest && e.target.closest('input, summary')) return;
  if (e.key === 'ArrowRight' && here < IDS.length - 1) { e.preventDefault(); go(IDS[here + 1], true); }
  if (e.key === 'ArrowLeft' && here) { e.preventDefault(); go(IDS[here - 1], true); }
});
/* the opening film ends on the summit: under it, Home always stands on Today */
let was = H.classList.contains('forge-on');
new MutationObserver(() => { const f = H.classList.contains('forge-on'); if (f && !was) { find(false); X.today.scroll.scrollTop = 0; go('today'); } if (!f && was) { glide = Date.now() + 1200; setTimeout(play, 1250); } was = f; if (track.firstChild) play(); }).observe(H, { attributes: true, attributeFilter: ['class'] });

/* ------------------------------------------------------------------ Find anything */
const box = $('#wbfind'), inp = $('#wfind'), res = $('#wres');
const norm = (s) => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
function find(open) {
  if (!box || box.hidden === !open) return;
  box.hidden = !open; track.toggleAttribute('inert', open); dots.toggleAttribute('inert', open); $('.wb-top').toggleAttribute('inert', open);
  if (open) { search(); inp.focus(); } else { inp.blur(); inp.value = ''; $('#wsearch').focus({ preventScroll: true }); }
}
function search() {
  const words = norm(inp.value).trim().split(/\s+/).filter(Boolean), hits = []; res.textContent = '';
  rooms().forEach((r) => r.items.forEach((it) => { const t = norm(it.t), hay = norm(it.t + ' ' + it.d + ' ' + r.name); if (words.every((w) => hay.includes(w))) hits.push({ r, it, s: !words.length ? 0 : t.startsWith(words[0]) ? 0 : t.includes(words[0]) ? 1 : 2 }); }));
  if (words.length) hits.sort((a, b) => a.s - b.s);
  hits.forEach(({ r, it }) => { const li = el('li'), a = row(it.t, r.name + ' \u00b7 ' + it.d, null, it.href); li.appendChild(a); res.appendChild(li); });
  if (!hits.length) { const li = el('li'); li.appendChild(el('p', '', `Nothing called \u201c${inp.value.trim()}\u201d. Try chart, payout or tasks.`)); res.appendChild(li); }
  res.scrollTop = 0;
}
$('#wsearch').addEventListener('click', () => find(true)); $('#wfindx').addEventListener('click', () => find(false));
inp.addEventListener('input', search);
inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { const a = $('a', res); if (a && inp.value.trim()) { e.preventDefault(); location.href = a.href; } } });

/* ------------------------------------------------------------------ data */
const got = new Set();
function warm(href) { const u = String(href || '').split(/[?#]/)[0]; if (!u || got.has(u) || (navigator.connection && navigator.connection.saveData)) return; got.add(u); try { fetch(u, { priority: 'low' }).catch(() => got.delete(u)); } catch (e) { /* it loads on the tap */ } }
async function json(u) { const c = new AbortController(), t = setTimeout(() => c.abort(), 12000); try { const r = await fetch(u + '?t=' + Math.floor(Date.now() / 6e5), { cache: 'no-cache', signal: c.signal }); return r.ok ? await r.json() : null; } finally { clearTimeout(t); } }
let agT = 0;
function files() {
  agT = Date.now();
  json('agency_bot.json').then((d) => { AGM = AG.buildModel(d); }).catch(() => { AGM = { ok: false }; }).finally(render);
  Promise.all([json('../nq/brief.json').catch(() => null), json('../nq/hubs/terrain.json').catch(() => null)]).then(([b, d]) => {
    const k = b && b.market; if (!k || num(k.last) == null || !b.data || !b.data.bars_to) return;
    const day = String(b.data.bars_to).slice(0, 10), o = d && d.latest && d.latest.d === day ? num(d.latest.o) : null;      /* that session's own open, as on Trading and Data */
    MKT = { last: k.last, day: day3(day), chg: o != null ? k.last - o : null, vix: k.vix && num(k.vix.value), vixWord: (k.vix && k.vix.band) || '', vxn: k.vxn && num(k.vxn.value), vixDay: k.vix && k.vix.date ? day3(k.vix.date) : '' };
    render();
  });
}
function onData(m) { if (m && m.pc) { M = m; render(); } }
W.addEventListener('ren:data', (e) => onData(e.detail));
W.addEventListener('storage', (e) => { if (e.key === 'ren.planner.tasks' || e.key === 'ren.personal.home') render(); });
D.addEventListener('visibilitychange', () => { if (!D.hidden) { render(); if (Date.now() - agT > 6e5) files(); } play(); });
W.addEventListener('pageshow', (e) => { if (e.persisted) { render(); play(); } });
setInterval(() => { if (!D.hidden) render(); }, 30000);

/* Back returns to the same place: the world (the address keeps it), how far its sheet was up, the Everything list, the search */
const KEY = 'oly.homeb.place';
W.addEventListener('pagehide', () => { const f = $('#wallb'); try { sessionStorage.setItem(KEY, JSON.stringify({ w: IDS[here], y: X[IDS[here]].scroll.scrollTop, all: !!(f && f.open), q: box.hidden ? null : inp.value })); } catch (e) { /* private mode */ } });
function restore() {
  let p = null;
  try { if (performance.getEntriesByType('navigation')[0].type === 'back_forward') p = JSON.parse(sessionStorage.getItem(KEY) || 'null'); } catch (e) { /* opens at the top */ }
  if (!p || p.w !== IDS[here]) return;
  if (p.all && $('#wallb')) $('#wallb').open = true;
  if (p.q != null) { find(true); inp.value = p.q; search(); }
  if (!p.y) return;
  /* lists above can still arrive: hold the place until everything is in, or until he touches it */
  const s = X[p.w].scroll, hold = () => { s.scrollTop = p.y; }, ro = new ResizeObserver(hold), free = () => ro.disconnect();
  requestAnimationFrame(() => requestAnimationFrame(hold)); ro.observe(X[p.w].sheet); setTimeout(free, 3000);
  ['pointerdown', 'wheel', 'keydown'].forEach((e) => D.addEventListener(e, free, { once: true, passive: true, capture: true }));
}

function start() {
  build(); pages(); render();
  const h = location.hash.slice(1).toLowerCase(), i = Math.max(0, IDS.indexOf(h));
  if (i) track.scrollTo({ left: i * track.clientWidth, behavior: 'instant' });
  mark(i); settle();
  setTimeout(() => IDS.forEach((_, j) => pic(j)), 2500);                  /* the other pictures, after the first one is up */
  setTimeout(() => { slow = true; if (!M) render(); }, 12000);
  try { const m0 = REN().last && REN().last.m; if (m0) onData(m0); } catch (e) { /* the first 'ren:data' draws it */ }
  files(); restore();
}
if (W.OLY_ROOMS) start(); else D.addEventListener('DOMContentLoaded', start);
W.WORLDS = { ids: IDS.slice(), ready: () => !!M, at: () => IDS[here], go, face: (id) => X[id] && X[id].f, video: () => film };
