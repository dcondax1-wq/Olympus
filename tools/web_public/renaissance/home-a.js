/* HOME = THE MOUNTAIN (home.html, the owner's pick of four, 12-25). The data code is the old wallet Home's own ( nowLine, bandOf, the planner / personal
 * readers), so both Homes say the same numbers; new here: the sentence over the summit (sayLine), the film -> page hand-over, the nine living
 * tiles (one video at a time), 'Since you last looked' and the folds with every page of rooms.js.
 * Text from data goes in as text only. window.WALLET keeps its shape for the tests and links: { ready, ids, card, open, close, state }. */
import * as AG from './agencybotcore.js?v=1';
import { marketOf, priceOf } from './nqline.js?v=7';
import { etParts } from './home8.js?v=9';

const W = window, D = document, H = D.documentElement;
const $ = (s, r) => (r || D).querySelector(s);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const WAIT = 'Waiting for data';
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

/*NOW: pure, no page; tests/test_home_a.py runs this block in node. It never says to arm, start or place anything. */
const $0 = (v) => '$' + Math.round(v).toLocaleString('en-US');
const fed = (t) => String(t).replace(/\bFOMC\b/g, 'Fed');   /* the word he knows */
const n1 = (n, one) => `${n} ${one}${n === 1 ? '' : 's'}`;

/* 2026-12-28 -> Mon Dec 28 */
const mdy = (ymd) => new Date(ymd + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', '').replace(/ /g, '\u00a0');
/* 3:15 PM ET in the to-do = the last moment to start the bot; starting can take 32 minutes, so he reads half an hour earlier. min = minutes of the New York day,
   given on the last day itself: from 2:45 it says now, from 3:15 it is over */
function startBy(by, min) {
  const x = /^(\d{1,2}):(\d{2}) ([AP])M/.exec(by), c = (+x[1] % 12 + (x[3] === 'P' ? 12 : 0)) * 60 + +x[2], a = c - 30, nb = (s) => s.replace(/(\d) ([AP]M) (ET)/g, '$1\u00a0$2\u00a0$3');
  if (min >= c) return nb(`The last moment to start the bot was ${by}.`);
  return nb(min >= a ? `Bot not on yet? Start it now: ${by} is the last moment.` : `Start the bot by ${Math.floor(a / 60) % 12 || 12}:${String(a % 60).padStart(2, '0')} ${a >= 720 ? 'PM' : 'AM'} ET.`);
}
/** by = the owner to-do's own last moment for that day, '3:15 PM ET'
    -> { t: the line, s: the detail, href, area: the card it belongs to, tone: '' | 'bad' | 'calm' } */
function nowLine(m, tasks, bot, by, past, hand) {
  const T = Array.isArray(tasks) ? tasks : [], B = bot || 'Zlarior';
  const task = () => { const x = T[0]; return { t: String(x.text), s: T.length > 1 ? `First of ${T.length} tasks for today` : 'Your task for today', href: 'planner.html#daily', area: 'planner', tone: '' }; };
  if (!m || !m.pc) return T.length ? task() : null;
  const pc = m.pc, a = (m.ops && m.ops.armed) || {}, at = m.atlas, k7 = m.k7;
  if (pc.state === 'trade') {
    const o = (Array.isArray(m.trades) ? m.trades : []).find((x) => x && x.open);
    const who = o ? `${o.bot === 'lit' ? B : o.who || 'A bot'} is ${o.side ? o.side + ' now' : 'in a trade'}` : 'A bot is in a trade';
    return { t: who, s: 'See the entry, stop and target', href: '../nq/live.html', area: 'trading', tone: '' };
  }
  const nyDay = new Date((num(m.now) || Date.now() / 1000) * 1000).toLocaleDateString('en-CA', { timeZone: 'America/New_York' });
  const left = k7 && k7.hard ? Math.round((Date.parse(k7.hard + 'T12:00:00Z') - Date.parse(nyDay + 'T12:00:00Z')) / 864e5) : null, need = k7 && (k7.due || k7.n), hm = new Date((num(m.now) || Date.now() / 1000) * 1000).toLocaleTimeString('en-GB', { timeZone: 'America/New_York' }).split(':'), min = left === 0 ? +hm[0] * 60 + +hm[1] : 0;
  /* he traded by hand and said so (decisions.json "hand"): the deadline is met, the PC only has not confirmed it */
  if (k7 && (left === 0 || k7.hard === (hand || {}).next) && hand && hand.day === nyDay && hand.n >= (k7.n || need)) return { t: `You traded all ${hand.n} accounts today`, s: `${pc.state === 'down' ? 'The PC is silent and has not confirmed it yet.' : 'By hand, your word.'}${/^\d{4}-\d\d-\d\d$/.test(hand.next || '') ? ` Next trade by ${mdy(hand.next)}.` : ''}`, href: 'mffu.html', area: 'trading', tone: '' };
  if (left === 0 && past) return { t: `${n1(need, 'account')} needed a trade today`, s: `The PC was silent at ${by.replace(/ /g, '\u00a0')}, the last time to start the bot. See the accounts.`, href: 'mffu.html', area: 'trading', tone: 'bad' };
  /* a silent PC on a deadline day: the deadline is the news, the silence is the reason */
  if (pc.state === 'down' && !pc.planned && (left === 0 || left === 1)) return { t: `${n1(need, 'account')} need${need === 1 ? 's' : ''} a trade ${left ? 'tomorrow' : 'today'}`, s: `The PC is silent.${by ? ' ' + startBy(by, min) : ''}`, href: '../nq/pchealth.html', area: 'trading', tone: 'bad' };
  if (pc.state === 'down' && !pc.planned) { const pl = pc.label || 'PC silent', ps = pc.sub || 'No word from the PC'; return { t: pl, s: ps.startsWith(pl + ' · ') ? ps.slice(pl.length + 3).replace(/^\w/, (c) => c.toUpperCase()) : ps, href: '../nq/pchealth.html', area: 'trading', tone: 'bad' }; }
  if (at && num(at.toGo) != null && at.toGo <= 0) return { t: 'ATLAS can ask for its first payout', s: 'See the payout line', href: '../nq/payouts.html', area: 'money', tone: '' };
  if (k7 && k7.hard) {
    if (left <= 4) {
      const c = k7.due || k7.n;
      return { t: `${n1(c, 'account')} need${c === 1 ? 's' : ''} a trade by ${mdy(k7.hard)}`, s: !k7.on ? 'Keep-alive is off.' : by ? startBy(by, min) : 'Needs the bot on that day.', href: 'mffu.html', area: 'trading', tone: '' };
    }
  }
  if (T.length) return task();
  const dr = m.money && m.money.drafts, dec = m.decisions && Array.isArray(m.decisions.top) ? m.decisions.top[0] : null;
  if (dec) return { t: m.decisions.n > 1 ? `${m.decisions.n} decisions wait for your yes or no` : 'One decision waits for your yes or no', s: dec.q, href: '../business/plan.html#decide', area: 'planner', tone: '' };
  if (dr && dr.n) return { t: `${n1(dr.n, 'expense')} to confirm`, s: num(dr.total) != null ? `${$0(dr.total)}, not counted until you say yes` : 'Not counted until you say yes', href: '../ledger/', area: 'money', tone: '' };
  const e = Array.isArray(m.events) ? m.events.find((x) => x.kind === 'news') : null;
  if (e && e.dayWord === 'Today') return { t: `${fed(e.title).replace(/\s*\(.*\)$/, '')} today${e.at ? ' at ' + e.at : ''}`, s: 'High-impact news · New York time', href: 'hubs/calendar.html', area: 'data', tone: '' };
  const next = a.paused ? `Trading is paused until ${a.paused}` : at && num(at.toGo) != null ? `ATLAS is ${$0(at.toGo)} from its first payout` : e ? `Next: ${fed(e.title).replace(/\s*\(.*\)$/, '')} ${e.dayLc}` : pc.planned ? 'The PC is off today, your choice' : 'No report from the PC yet';
  return { t: 'Nothing needs you right now', s: next, href: a.paused ? 'trading.html' : at ? 'mffu.html' : 'planner.html#daily', area: '', tone: 'calm' };
}

/* the same list the planner counts: open, on for today or late; late first, then priority */
function todayTasks(raw, day) {
  if (!Array.isArray(raw)) return [];
  return raw.filter((x) => x && x.text && !x.done && x.status !== 'someday' && x.status !== 'waiting' && x.status !== 'inbox' && (x.due ? x.due <= day : x.status == null || x.status === 'today' || x.top === day))
    .sort((a, b) => ((b.due && b.due < day ? 1 : 0) - (a.due && a.due < day ? 1 : 0)) || ((a.prio || 4) - (b.prio || 4)));
}
/*END NOW*/

/*SAY: today in one sentence. Pure. -> { t, s } */
function sayLine(m, nowS, market) {
  const mk = market || { open: false, words: '' }, pc = (m && m.pc) || {}, a = (m && m.ops && m.ops.armed) || {}, up = m && m.today ? num(m.today.v) : null;
  const [why, back] = String(mk.words || '').split(/\.\s+/), re = back ? back.replace(/\.$/, '') + '.' : '';
  const day = a.paused ? String(a.paused).replace(',', '') : '';
  if (pc.state === 'trade') return { t: 'A trade is on right now', s: up ? `${usd0(up, true)} so far today.` : 'Entry, stop and target are one tap away.' };
  const money = up ? (up > 0 ? `Up ${usd0(up)} today` : `Down ${usd0(-up)} today`) : '';
  if (!mk.open && why) return { t: money || 'The market is ' + why.charAt(0).toLowerCase() + why.slice(1), s: `${money ? 'The market is closed. ' : ''}${re}${day ? ` No strategy trades until ${day}.` : ''}`.trim() };
  if (!m || !m.pc) return { t: 'The market is open', s: 'Reading the latest report.' };
  if (day) return { t: money || `The market is open, no strategy trades until ${day}`, s: money ? `No strategy trades until ${day}.` : 'The pause is your call.' };
  if (pc.state === 'down') return { t: 'The market is open, your PC is off', s: pc.sub || '' };
  return { t: money || 'The market is open, no trade yet', s: a.n ? `${plural(a.n, 'account')} ready.` : '' };
}
/*END SAY*/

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


/* ------------------------------------------------------------------ the nine places (owner 12-30: the chart and Obsidian are boxes "like all the other things") */
const IDS = ['trading', 'chart', 'data', 'jarvis', 'obsidian', 'planner', 'money', 'agency', 'personal'];
const META = {
  trading: { name: 'Trading', href: 'trading.html' }, chart: { name: 'Chart', href: 'livechart.html' }, obsidian: { name: 'Obsidian', href: 'second-brain.html' }, data: { name: 'Data', href: 'data.html' }, jarvis: { name: 'JARVIS', href: 'more.html' },
  planner: { name: 'Planner', href: 'planner.html' }, money: { name: 'Money', href: 'money.html' }, agency: { name: 'Agency', href: 'agency.html' }, personal: { name: 'Personal', href: 'personal.html' },
};
const PIC = { jarvis: 4, chart: 1, obsidian: 3 }, pv = (id) => PIC[id] || 3;      /* the tile pictures' version (assets/hs-home-a-<id>.webp + .mp4); JARVIS = the violet reactor itself since 12-30 */
let BARS = null;                       /* nq/dataroom.json: the last published NQ session */
let HAND = null;                       /* decisions.json hand: { day, n, next } = the day he traded every account by hand */
let TODO = [];                         /* business/decisions.json todo[]: only `what` and `by` are ever shown */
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
  if (id === 'chart') return { live: 'Candle by candle', n: '', l: '', sub: '' };
  if (id === 'obsidian') return { live: noteKey() ? 'Your second brain' : 'Connect it once', n: '', l: '', sub: '' };
  return { live: '', n: '', l: '', sub: '' };
}

/* on his computer the notes are there; a phone needs its key once (os/page.html?p=obsidian); the box opens the brain (second-brain.html). Only whether there is one is read here */
function noteKey() { if (W.OLYMPUS_KEY) return true; try { return !!(JSON.parse(localStorage.getItem('jarvis.vault') || 'null') || {}).token; } catch (e) { return false; } }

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

const daysTo = (ymd) => Math.round((Date.parse(ymd + 'T12:00:00Z') - Date.parse(etParts(Date.now() / 1000).ymd + 'T12:00:00Z')) / 864e5);
/* the to-do that belongs to the 7-day deadline gives its time of day; without one no time is said */
const k7By = () => { const h = M && M.k7 && M.k7.hard, x = h && TODO.find((o) => o.until === h && /before \d/.test(o.by || '')); return x ? (/before (\d{1,2}:\d\d [AP]M ET)/.exec(x.by) || [])[1] || '' : ''; };
/* [{ d: last day, n: accounts }]: the PC post's own clocks first, the week file (nq/week_review.json) for accounts the post does not carry (as ren-live.js) */
let WK = [];
const k7Past = () => { const x = /^(\d{1,2}):(\d{2}) ([AP])M/.exec(k7By()), e = etParts(Date.now() / 1000); return !!(x && M.pc && M.pc.state === 'down' && M.k7.hard === e.ymd && e.min >= (+x[1] % 12 + (x[3] === 'P' ? 12 : 0)) * 60 + +x[2]); };
const k7Key = (s) => { const n = String(s || '').toLowerCase(); return /atlas/.test(n) ? 'atlas' : /rapid/.test(n) ? (/#\s*2|rapid\s*2/.test(n) ? 'rapid2' : 'rapid') : /25k/.test(n) ? 'b25k_2' : 'lit'; };
function clocksOf(post, week, today) {
  const A = new Map(), put7 = (nm, h) => { const k = k7Key(nm); if (!A.has(k) && /^\d{4}-\d{2}-\d{2}$/.test(String(h)) && h >= today) A.set(k, h); }, by = {};
  (post || []).forEach((a) => a && put7(a.nm || a.id, a.hard)); (week || []).forEach((a) => a && put7(a.name, a.hard));
  A.forEach((h) => { by[h] = (by[h] || 0) + 1; }); return Object.keys(by).sort().map((d) => ({ d, n: by[d] }));
}
const clocks7 = () => { const l = (REN().last && REN().last.raw && REN().last.raw.lite) || {}; return clocksOf(l.k7 && Array.isArray(l.k7.a) ? l.k7.a : [], WK, etParts(Date.now() / 1000).ymd); };
const todoOpen = () => TODO.filter((o) => o.what && (!o.until || daysTo(o.until) >= 0) && !(M && M.k7 && o.until === M.k7.hard));
/* the Planner tile: today's next block (his events, time blocks and timed tasks, read with the planner's own code), then his first task of today */
let PC = null;
function nextBlock(P, st, tasks, now) {      /* -> { t, on } | null (nothing timed today) | 'over' */
  const day = P.dayOf(now), min = now.getHours() * 60 + now.getMinutes(), L = [];
  P.expand(st.events, day, day).forEach((e) => { if (e.start) L.push({ t: e.title, s: P.toMin(e.start), e: e.end ? P.toMin(e.end) : P.toMin(e.start) + 60 }); });
  tasks.forEach((t) => { if (t.done) return; if (t.due === day && t.time) L.push({ t: t.text, s: P.toMin(t.time), e: P.toMin(t.time) + (t.est || 30) }); else if (t.block && t.block.day === day) L.push({ t: t.text, s: P.toMin(t.block.start), e: P.toMin(t.block.end) }); });
  if (!L.length) return null; L.sort((a, b) => a.s - b.s);
  const n = L.find((x) => x.s > min), c = L.find((x) => x.s <= min && x.e > min), x = c || n; return x ? { t: x.t, on: !!c, at: P.fmtTime(P.toHm(x.s)) } : 'over';
}
function planFact(now) {
  let b = null;
  if (PC) try { b = nextBlock(PC, PC.normState(JSON.parse(localStorage.getItem(PC.KEY) || 'null')), PC.normTasks(JSON.parse(localStorage.getItem(PC.TASKS_KEY) || '[]')), now); } catch (e) { b = null; /* an unreadable plan says nothing */ }
  if (b && b !== 'over') return b.on ? 'Now: ' + b.t : b.at + ' ' + b.t;
  return TASKS[0] ? cap(TASKS[0].text) : b === 'over' ? 'Nothing more today' : 'Nothing planned yet';
}
async function loadPlan() {
  try { if (PC || !(localStorage.getItem('ren.planner.v2') || localStorage.getItem('ren.planner.tasks'))) return; PC = await import('./plancore.js?v=7'); render(); } catch (e) { /* the first task of today still shows */ }
}
const cap = (s) => { const t = String(s || ''); return t.charAt(0).toUpperCase() + t.slice(1); };
/* the tile's ONE fact, in plain words, from the same band the wallet shows */
function factOf(id) {
  const b = bandOf(id);
  if (id === 'trading' && M) {
    const a = (M.ops && M.ops.armed) || {}, v = M.today && num(M.today.v);
    if (M.pc.state === 'trade') return 'In a trade now';
    if (v) return usd0(v, true) + ' today';
    const ask = todoOpen().find((o) => /\?$/.test(o.what) && /ATLAS|Zlarior|Rapid|trading/i.test(o.what)); if (ask) return ask.what;   /* an open trading decision; the deadline is the pink card's */
    if (M.k7 && M.k7.hard) { const d = daysTo(M.k7.hard); if (d >= 0 && d <= 7) return d === 0 ? (HAND && HAND.day === M.k7.hard && HAND.n >= (M.k7.n || M.k7.due) ? `All ${HAND.n} traded today` : 'Deadline today') : plural(d, 'day') + ' to the next deadline'; }
    if (HAND && HAND.next && daysTo(HAND.next) >= 0) return 'Next trade by ' + mdy(HAND.next);      /* he traded by hand: the new 7 days, his word */
    if (a.paused) return 'Paused until ' + a.paused;
  }
  if (id === 'data') { const n = hubCount(); return n ? plural(n, 'data hub') : cap(b.live); }
  if (id === 'chart') {
    const P = priceOf(M, BARS, Date.now() / 1000);
    if (P.px != null) { const e = P.t ? etParts(P.t) : null; return 'NQ ' + P.px.toLocaleString('en-US', { maximumFractionDigits: 0 }) + (P.live || !e ? '' : ', ' + mdy(e.ymd)); }
  }
  if (id === 'jarvis') return 'What should I do today?';
  if (id === 'planner') return planFact(new Date());
  if (id === 'money' && /^\$/.test(b.n) && b.live === 'to the first payout') return b.n + ' to a payout';
  return cap(b.live);
}

/* ------------------------------------------------------------------ building (text as text) */
const el = (tag, cls, text) => { const n = D.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
const chev = () => { const N = 'http://www.w3.org/2000/svg', s = D.createElementNS(N, 'svg'), p = D.createElementNS(N, 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'ha-i'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', 'm9.5 5.5 6.5 6.5-6.5 6.5'); s.appendChild(p); return s; };
const isNew = (it) => { if (!it.added) return false; const t = Date.parse(it.added + 'T12:00:00'); return isFinite(t) && Date.now() - t < 7 * 864e5; };
function row(href, title, small, right) {
  const a = el(href ? 'a' : 'div', 'hs-row'); if (href) a.href = href;
  a.appendChild(el('b', null, title)); if (small) a.appendChild(el('small', null, small));
  if (right) a.appendChild(el('em', null, right)); else if (href) a.appendChild(chev());
  return a;
}
const TILES = {}, FOLDS = {};
function build() {
  const box = $('#wstack');
  IDS.forEach((id) => {
    const a = el('a', 'hs-tile'), im = el('img'); a.href = META[id].href; a.id = 'card-' + id; a.dataset.id = id;
    im.alt = ''; im.decoding = 'async'; im.loading = 'lazy'; im.src = 'assets/hs-home-a-' + id + '.webp?v=' + pv(id);
    const f = el('span', null, WAIT); a.append(im, el('b', null, META[id].name), f); box.appendChild(a); TILES[id] = { a, f };
  });
  const all = $('#wall'), R = (W.OLY_ROOMS && W.OLY_ROOMS.rooms) || []; let n = 0;
  R.forEach((r) => {
    const d = el('details', 'hs-fold'), s = el('summary', null, r.name); s.appendChild(el('small', null, String(r.items.length))); d.id = 'pages-' + r.id; d.appendChild(s);
    /* a big area is sorted in groups (rooms.js "g"): the first one is open, each other one is a line with its count, one tap away */
    let g = r.items[0] && r.items[0].g, into = d;
    r.items.forEach((it) => {
      if (it.g !== g) { g = it.g; const k = r.items.filter((q) => q.g === g).length, gs = el('summary', null, g); gs.appendChild(el('small', null, String(k)));
        into = el('details', 'ha-grp'); into.dataset.g = r.id + '/' + g; into.appendChild(gs); d.appendChild(into); }
      const x = row(it.href, it.t, it.d); if (isNew(it)) $('b', x).appendChild(el('span', 'ha-new', 'New')); into.appendChild(x); n += 1; });
    all.appendChild(d); FOLDS[r.id] = d;
  });
  $('#walln').textContent = plural(n, 'page');
}
const put = (e, t) => { if (e && e.textContent !== t) e.textContent = t; };
let slow = false;
function render() {
  const nowS = Date.now() / 1000, say = sayLine(M, nowS, marketOf(nowS));
  if (!M && slow && /^Reading/.test(say.s)) say.s = 'No report yet. It fills in when the phone is online.';   /* never 'reading' for ever */
  put($('#haLine'), say.t); put($('#haSub'), say.s);
  const x = nowLine(M, TASKS, (W.OLYMPUS_NAMES || {}).bot, k7By(), k7Past(), HAND) || { t: slow ? 'No data yet' : 'Checking your day', s: slow ? 'It fills in when the phone is online' : 'Reading the latest report', href: 'trading.html', area: '', tone: 'calm' };
  /* the sentence over the mountain has just said that the PC is silent: the button under it says what he can do about it, and by when */
  if (M && M.pc && M.pc.state === 'down' && !M.pc.planned && /pchealth/.test(x.href) && say.s && say.s === M.pc.sub) { const o = TODO.find((y) => y.what && y.until && daysTo(y.until) >= 0); if (o) { x.t = o.what; x.s = o.by.replace(/^./, (c) => c.toUpperCase()); } }
  const a = $('#wnow'); a.setAttribute('href', x.href); a.dataset.area = x.area; a.dataset.tone = x.tone; put($('.w-nt', a), x.t); put($('.w-ns', a), x.s);
  IDS.forEach((id) => { const T = TILES[id]; if (!T) return; const f = factOf(id); put(T.f, f); T.a.setAttribute('aria-label', META[id].name + ': ' + f); });
  onYou(); upcoming(x); changes();
}
/* waiting on you: the ONE to-do list (business/decisions.json todo, five at most). A tap copies the one line to send Claude; nothing here changes anything */
let youSig = '';
const youOpen = () => TODO.filter((o) => o.what && o.say && (!o.until || daysTo(o.until) >= 0)).slice(0, 5);
function onYou() {
  const L = youOpen(), sig = JSON.stringify(L); if (sig === youSig) return; youSig = sig;
  const box = $('#haYouL'); box.textContent = '';
  L.forEach((o) => {
    const b = el('button', 'hs-row ha-you'), tag = el('em', null, 'Copy'); b.type = 'button';
    b.append(el('b', null, o.what), el('small', null, o.by.replace(/^by/, 'By').replace(/^(any|next)/, (m) => m[0].toUpperCase() + m.slice(1))), el('span', 'ha-line', '\u201C' + o.say + '\u201D'), tag);
    b.addEventListener('click', async () => {
      let ok = false; try { await navigator.clipboard.writeText(o.say); ok = true; } catch (e) { /* he can still read the line */ }
      tag.textContent = ok ? 'Copied' : 'Say it'; put($('#haYouS'), ok ? 'Copied. Paste it to Claude.' : 'Send Claude this line: ' + o.say); setTimeout(() => { tag.textContent = 'Copy'; }, 4000);
    });
    box.appendChild(b);
  });
  put($('#haYouN'), 'Tap, then paste to Claude'); $('#haYou').hidden = !L.length;
}
/* what is next on the calendar: the model's own list (keep-alive, 7-day rule, big news) */
let upSig = '';
function upcoming(x) {
  if (!M) return;
  const y0 = etParts(Date.now() / 1000).ymd, MON = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
  /* the 7-day clocks, one row per last day (never 'fires by itself': that reads as handled while the bot is off), then the big news */
  const by = k7By(), L = clocks7().map((c) => ({ d: c.d, t: `${n1(c.n, 'account')} need${c.n === 1 ? 's' : ''} a trade`, s: M && M.k7 && c.d === M.k7.hard && by ? startBy(by, M.k7.hard === y0 ? etParts(Date.now() / 1000).min : 0).replace(/\.$/, '') : 'Bot on that day', at: '', href: 'mffu.html' }));
  (M.events || []).filter((e) => e.kind === 'news').forEach((e) => L.push({ d: e.date, t: fed(e.title), s: 'Big news', at: e.at || '', href: 'hubs/calendar.html' }));
  todoOpen().filter((o) => !o.say).forEach((o) => {        /* his own dated to-dos: 'Sun Jan 3, 11 AM ET' (one with a line to send stands under 'Waiting on you', never twice) */
    const q = /(\w{3}) (\d{1,2})(?:, (.*?))?(?: ET)?$/.exec(String(o.by || '').split(';')[0]), mo = q ? MON.indexOf(q[1]) : -1; if (mo < 0 || /^until/.test(o.by)) return;
    let y = +y0.slice(0, 4), d = `${y}-${String(mo + 1).padStart(2, '0')}-${q[2].padStart(2, '0')}`; if (daysTo(d) < -180) { y += 1; d = y + d.slice(4); } if (daysTo(d) < 0) return;
    L.push({ d, t: o.what, s: o.why || 'From your plan', at: q[3] || '', href: '../business/plan.html#decide' }); });
  const top = L.filter((e) => /^\d{4}-/.test(e.d || '')).sort((a, b) => a.d.localeCompare(b.d)).slice(0, 3), sig = JSON.stringify(top); if (sig === upSig) return; upSig = sig;
  const box = $('#haUpL'); box.textContent = ''; top.forEach((e) => box.appendChild(row(e.href, e.t, e.s, mdy(e.d) + (e.at ? '\n' + e.at : ''))));
  $('#haUp').hidden = top.length < 2;
}
/* since you last looked: what he saw last time is kept on this phone; only real changes are said, three at most */
const SEEN = 'oly.home.seen.v1'; let old = null, shown = false;
try { old = JSON.parse(localStorage.getItem(SEEN) || 'null'); } catch (e) { /* private mode: no comparison */ }
const seenNow = () => ({ t: Date.now(), acc: Object.fromEntries(((M && M.accounts) || []).filter((a) => num(a.balance) != null).map((a) => [a.name, Math.round(a.balance)])),
  dec: M && M.decisions ? M.decisions.n : null, ag: AGM && AGM.ok ? AGM.pipeline.waiting : null });
function diffOf(a, b) {               /* pure: [{ t, s, v, href }] */
  const out = []; if (!a || !b) return out;
  Object.keys(b.acc || {}).forEach((k) => { const p = num((a.acc || {})[k]), d = p == null ? 0 : b.acc[k] - p; if (d) out.push({ t: k, s: `Now ${usd0(b.acc[k])}`, v: usd0(d, true), href: 'mffu.html' }); });
  if (num(a.dec) != null && b.dec > a.dec) out.push({ t: plural(b.dec - a.dec, 'new decision'), s: 'Waiting for your yes or no', v: '', href: '../business/plan.html#decide' });
  if (num(a.ag) != null && num(b.ag) != null && b.ag !== a.ag) out.push({ t: 'Agency drafts', s: `${b.ag} to OK`, v: (b.ag > a.ag ? '+' : '\u2212') + Math.abs(b.ag - a.ag), href: 'agency.html' });
  return out.slice(0, 3);
}
function changes() {
  if (shown || !M || !AGM) return; shown = true;
  const now = seenNow(), L = diffOf(old, now), box = $('#haNewL');
  L.forEach((r) => { const e = row(r.href, r.t, r.s, r.v); if (r.v && $('em', e) && /\$/.test(r.v)) $('em', e).className = r.v[0] === '+' ? 'hs-good' : 'hs-bad'; box.appendChild(e); });
  $('#haNew').hidden = !L.length;
  /* the comparison moves on when he leaves, and only after he had the time to see it */
  const born = Date.now(); W.addEventListener('pagehide', () => { if (Date.now() - born > 4000) try { localStorage.setItem(SEEN, JSON.stringify(seenNow())); } catch (e) { /* */ } });
  if (!old) try { localStorage.setItem(SEEN, JSON.stringify(now)); } catch (e) { /* */ }
}

/* ------------------------------------------------------------------ the pictures: the summit, then ONE tile alive at a time */
function pictures() {
  const HS = W.HS, hero = $('#haHero'); if (!HS) return;
  HS.view($('#haView'), { loop: W.matchMedia('(min-aspect-ratio: 1/1)').matches ? 'assets/hs-home-peak-wide.mp4?v=1' : 'assets/hs-home-peak.mp4?v=1' });   /* the wind, 10 s, from the film's last picture on */
  if (HS.calm) return;
  const v = D.createElement('video'); v.muted = v.loop = v.playsInline = true; v.preload = 'auto'; v.tabIndex = -1; ['muted', 'playsinline', 'webkit-playsinline'].forEach((k) => v.setAttribute(k, '')); v.setAttribute('aria-hidden', 'true');
  v.addEventListener('playing', () => v.classList.add('is-on'));
  let cur = '', heroOn = true, t = 0;
  const drop = () => { if (!cur) return; cur = ''; v.classList.remove('is-on'); v.pause(); v.removeAttribute('src'); v.remove(); };
  const pick = () => {
    t = 0; if (heroOn || HS.held() || (navigator.connection && navigator.connection.saveData)) { drop(); return; }
    const mid = W.innerHeight / 2; let best = '', bd = 1e9;
    IDS.forEach((id) => { const r = TILES[id].a.getBoundingClientRect(), d = Math.abs(r.top + r.height / 2 - mid) + (id === cur ? -30 : 0); if (r.height && r.bottom > 60 && r.top < W.innerHeight - 60 && d < bd) { bd = d; best = id; } });
    if (best === cur) return; drop(); if (!best) return;
    cur = best; v.src = 'assets/hs-home-a-' + best + '.mp4?v=' + pv(best); $('img', TILES[best].a).after(v); const p = v.play(); if (p && p.catch) p.catch(() => { /* Low Power Mode: the still stays */ });
  };
  const soon = () => { clearTimeout(t); t = setTimeout(pick, 160); };
  new IntersectionObserver((e) => { heroOn = e[e.length - 1].isIntersecting; soon(); }).observe(hero);
  W.addEventListener('scroll', soon, { passive: true }); D.addEventListener('visibilitychange', soon);
}

/* ------------------------------------------------------------------ film -> page */
/* The film's last picture and the page's first are the same mountain in the same place, so the cover just melts: the word waits under the
   film's own word, then glides up and becomes the page's name; the sentence and the page come up behind it. */
function handOver() {
  let was = false;
  const clear = () => H.classList.remove('ha-word', 'ha-rest', 'ha-hold');
  const land = () => {
    if (W.scrollY > 40) { clear(); return; }
    setTimeout(() => H.classList.remove('ha-hold'), 430);   /* the film has melted away: the mountain glides up */
    setTimeout(clear, 760);                                 /* the name, the sentence and the page come up under it */
  };
  const look = () => { const on = H.classList.contains('forge-on'); if (on && !was) H.classList.add('ha-word', 'ha-rest', 'ha-hold'); if (!on && was) { if (RM()) clear(); else land(); } was = on; };
  look(); new MutationObserver(look).observe(H, { attributes: true, attributeFilter: ['class'] });
}

/* ------------------------------------------------------------------ find anything */
const find = $('#wfind'), res = $('#wres');
const norm = (s) => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
/* his words -> the words on the pages; a plural finds the singular */
const ALSO = { news: 'release', calendar: 'release planner', fed: 'rates', backtest: 'strategies', backtests: 'strategies', test: 'strategies', password: 'passwords', login: 'passwords', shift: 'shifts', job: 'schedule', loss: 'losing', losses: 'losing', eval: 'prop', evals: 'prop', drawdown: 'prop', payday: 'payout', stock: 'stocks', price: 'chart', client: 'leads', clients: 'leads', customer: 'leads', help: 'ask', voice: 'voice', todo: 'tasks', todos: 'tasks', reminder: 'tasks', cost: 'expenses', spending: 'expenses', dark: 'looks', light: 'looks', theme: 'looks', sound: 'settings', vix: 'vix', volatility: 'volatility' };
const hit = (hay, w) => hay.includes(w) || (w.length > 3 && /s$/.test(w) && hay.includes(w.slice(0, -1))) || (Object.hasOwn(ALSO, w) && ALSO[w].split(' ').some((x) => hay.includes(x)));
function search() {
  const q = norm(find.value).trim(), was = D.body.classList.contains('ha-searching'); D.body.classList.toggle('ha-searching', !!q); res.textContent = ''; res.hidden = !q; if (!q) return;
  const words = q.split(/\s+/), hits = [];
  ((W.OLY_ROOMS && W.OLY_ROOMS.rooms) || []).forEach((r) => r.items.forEach((it) => { const t = norm(it.t), hay = norm(it.t + ' ' + it.d + ' ' + r.name + ' ' + (it.g || '')); if (words.every((w) => hit(hay, w))) hits.push({ r, it, s: t.startsWith(words[0]) ? 0 : t.includes(words[0]) ? 1 : 2 }); }));
  hits.sort((a, b) => a.s - b.s).slice(0, 30).forEach(({ r, it }) => { const a = row(it.href, it.t, (it.g && it.g !== 'Start here' ? it.g : r.name) + ' \u00b7 ' + it.d); a.dataset.id = r.id; res.appendChild(a); });
  if (!hits.length) res.appendChild(el('p', 'hs-quiet', 'Nothing called "' + find.value.trim() + '". Try a word like chart, payout or tasks.'));
  if (!was) W.scrollTo({ top: $('.ha-find').getBoundingClientRect().top + W.scrollY - 64, behavior: 'auto' });
}
find.addEventListener('input', search);
find.addEventListener('keydown', (e) => { if (e.key === 'Escape') { find.value = ''; search(); } if (e.key === 'Enter') { const a = $('a', res); if (a) { e.preventDefault(); location.href = a.href; } } });

/* ------------------------------------------------------------------ home.html#data = Data's pages, open */
/* home.html#map (the old map and the old hub send him here) = the list of every page */
const fromHash = () => { const h = (location.hash || '').slice(1).toLowerCase(); return FOLDS[h] || h === 'map' ? h : null; };
function open(id, quiet) { if (id === 'map') { $('#haAll').scrollIntoView({ block: 'start', behavior: quiet || RM() ? 'auto' : 'smooth' }); return; } const d = FOLDS[id]; if (!d) return; d.open = true; d.scrollIntoView({ block: 'start', behavior: quiet || RM() ? 'auto' : 'smooth' }); }
const state = () => IDS.find((id) => FOLDS[id] && FOLDS[id].open) || null;
W.addEventListener('hashchange', () => { const h = fromHash(); if (h) open(h); });

/* a page is fetched ahead on the press */
const got = new Set();
D.addEventListener('pointerdown', (e) => {
  const a = e.target.closest && e.target.closest('.hs a[href]'), u = a ? a.getAttribute('href').split('#')[0] : ''; if (!u || got.has(u) || (navigator.connection && navigator.connection.saveData)) return;
  got.add(u); try { fetch(u, { priority: 'low' }).catch(() => { got.delete(u); }); } catch (x) { /* it loads on the tap */ }
}, { passive: true });
/* Back returns to the same place */
const KEY = 'oly.home.place';
W.addEventListener('pagehide', () => { try { sessionStorage.setItem(KEY, JSON.stringify({ y: W.scrollY, q: find.value, open: IDS.filter((id) => FOLDS[id] && FOLDS[id].open), grp: [...D.querySelectorAll('.ha-grp[open]')].map((x) => x.dataset.g) })); } catch (e) { /* */ } });
function restore() {
  let p = null; try { if (performance.getEntriesByType('navigation')[0].type === 'back_forward') p = JSON.parse(sessionStorage.getItem(KEY) || 'null'); } catch (e) { /* the top */ }
  if (!p) return; (p.open || []).forEach((id) => { if (FOLDS[id]) FOLDS[id].open = true; }); D.querySelectorAll('.ha-grp').forEach((x) => { if ((p.grp || []).includes(x.dataset.g)) x.open = true; }); if (p.q) { find.value = p.q; search(); } requestAnimationFrame(() => W.scrollTo(0, p.y || 0));
}

function dateLine() { put($('#wdate'), mdy(etParts(Date.now() / 1000).ymd)); }


/* ------------------------------------------------------------------ data */
function onData(m) { if (!m || typeof m !== 'object' || !m.pc) return; M = m; TASKS = plannerTasks(); render(); }
W.addEventListener('ren:data', (e) => onData(e.detail));
W.addEventListener('storage', (e) => { if (/^ren\.planner\.(tasks|v2)$/.test(e.key) || e.key === 'ren.personal.home') { loadPlan(); TASKS = plannerTasks(); render(); } });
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

async function loadWeek() { try { const r = await fetch('../nq/week_review.json?t=' + Math.floor(Date.now() / 600000)); if (r.ok) { const w = ((await r.json()).weeks || []).find((x) => x && Array.isArray(x.clock) && x.clock.length); WK = w ? w.clock.map((c) => ({ name: c.name, hard: c.hard })) : []; render(); } } catch (e) { /* the post's clocks only */ } }
async function loadTodo() { try { const r = await fetch('../business/decisions.json?t=' + Math.floor(Date.now() / 600000)); if (r.ok) { const j = await r.json(); HAND = j.hand && typeof j.hand === 'object' ? { day: String(j.hand.day || ''), n: +j.hand.n || 0, next: String(j.hand.next || '') } : null; TODO = (Array.isArray(j.todo) ? j.todo : []).map((o) => ({ what: String(o.what || ''), by: String(o.by || ''), why: String(o.why || ''), until: String(o.until || ''), say: String(o.say || '') })); render(); } } catch (e) { /* no time of day is said */ } }
async function loadBars() { try { const r = await fetch('../nq/dataroom.json?t=' + Math.floor(Date.now() / 600000)); if (r.ok) { BARS = await r.json(); render(); } } catch (e) { /* the tile says the hubs */ } }
D.addEventListener('visibilitychange', () => { if (D.hidden) return; dateLine(); TASKS = plannerTasks(); render(); if (Date.now() - agT > 10 * 60 * 1000) loadAgency(); });
setInterval(() => { if (!D.hidden) { dateLine(); render(); } }, 30000);

function start() {
  build(); dateLine(); render(); handOver(); pictures();
  setTimeout(() => { slow = true; if (!M) render(); }, 12000);
  try { const m0 = REN().last && REN().last.m; if (m0) onData(m0); } catch (e) { /* the first 'ren:data' draws it */ }
  loadAgency(); loadBars(); loadTodo(); loadWeek(); loadPlan(); const h = fromHash(); if (h) open(h, true); restore();
}
if (W.OLY_ROOMS && W.HS) start(); else if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', start); else start();

W.WALLET = {
  ready: () => !!M, ids: IDS.slice(), open: (id) => open(id), close: () => { IDS.forEach((id) => { if (FOLDS[id]) FOLDS[id].open = false; }); }, state,
  card: (id) => { const b = bandOf(id); return { live: b.live, n: b.n, l: b.l, sub: b.sub, dot: dotLevel(id), fact: factOf(id), href: META[id] && META[id].href }; },
  diffOf, sayLine, clocksOf,
};
