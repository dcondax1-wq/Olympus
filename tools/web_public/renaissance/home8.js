/* Home "8 · Today's timeline" (day-home8 2026-12-10, the owner's pick; gray theme with a mountain): the first screen of Olympus Home.
 * The banner pill (accounts armed), today's $ across the accounts, the ET day as a timeline (03:00 London open, NOW, 09:30 NY open,
 * 15:30 last LIT entry, 16:00 the PC updates itself), the accounts with $ to go, and the two buttons (Needs you · n, Open Trading).
 * Reads only the live model from ren-live.js (the same one home2.js, pulse.js and every Olympus screen use), the activity trades from
 * actcore.js (passed in by home2.js) and the names from names.js. A part with no data says so; nothing is invented.
 * Today's $ is the day's result on MFFU sim / eval accounts: never in a real-money total (Home's money section keeps those apart).
 * MFFU sim-funded accounts count from $0: ATLAS shows its profit as its balance (+$635), never $25,635.
 * The pure parts (plan, nowCard, rowsOf, pill, todayOf, tradesToday, lineOf) run in node for the tests; draw() writes text only.
 * The 5 timeline slots and the account rows have fixed heights, so nothing on the screen jumps when the numbers land. */

const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
export const EVENTS = [
  { k: 'london', min: 180, at: '03:00', title: 'London open' },
  { k: 'ny', min: 570, at: '09:30', title: 'NY open' },
  { k: 'last', min: 930, at: '15:30', title: 'Last LIT entry' },
  { k: 'pc', min: 960, at: '16:00', title: 'PC updates itself' },
];
const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const KEY = 'ren.home8.v1', KEEP_S = 12 * 3600;

/** New York clock of epoch seconds -> { ymd, wd (0 = Sunday), min (minutes after midnight), hm '10:42' } */
let ET_FMT = null;   // building a formatter is the slow part: one for the whole page
export function etParts(t) {
  try {
    const p = {};
    (ET_FMT = ET_FMT || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }))
      .formatToParts(new Date(t * 1000)).forEach((x) => { p[x.type] = x.value; });
    const h = Number(p.hour) % 24, mi = Number(p.minute);
    return { ymd: `${p.year}-${p.month}-${p.day}`, wd: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), min: h * 60 + mi, hm: `${String(h).padStart(2, '0')}:${String(mi).padStart(2, '0')}` };
  } catch (e) { const d = new Date(t * 1000); return { ymd: d.toISOString().slice(0, 10), wd: d.getUTCDay(), min: d.getUTCHours() * 60 + d.getUTCMinutes(), hm: '' }; }
}
const addDays = (ymd, n) => { const [y, m, d] = ymd.split('-').map(Number), x = new Date(Date.UTC(y, m - 1, d + n)); return x.toISOString().slice(0, 10); };

/** the day the timeline shows and where NOW sits. hol(ymd) -> a US / CME holiday name or null (sessioncore.js rules).
 *  Weekdays before 16:00 ET: today. After 16:00, Friday evening and the weekend: the next session (tomorrow / Monday), NOW first.
 *  cal (home2.js: the CME days of nqline.js + pc_off.json) = { closed(ymd) -> 'Closed for Christmas. Reopens Sun 6:00 PM.' or '', halt(ymd) -> minute or null, off: [ymd] }:
 *  a closed day is ONE row, an early close ends the day's rows, a planned PC-off day has no update row. */
function dayRows(ymd, C, offNow) {
  const w = String((C.closed && C.closed(ymd)) || ''), halt = num(C.halt && C.halt(ymd)), off = offNow || (Array.isArray(C.off) && C.off.map(String).includes(ymd));
  if (w) { const [a, b] = w.replace(/\.$/, '').split('. '); return { closed: true, events: [{ k: 'shut', min: 0, at: 'All day', title: `Market ${a.charAt(0).toLowerCase()}${a.slice(1)}`, sub: b || '' }] }; }
  const L = EVENTS.filter((x) => !(off && x.k === 'pc') && !(halt != null && x.k !== 'pc' && x.min >= halt));
  if (halt != null) { L.push({ k: 'halt', min: halt, at: `${String(Math.floor(halt / 60)).padStart(2, '0')}:${String(halt % 60).padStart(2, '0')}`, title: 'Market closes early', sub: 'CME holiday hours' }); L.sort((a, b) => a.min - b.min); }
  return { closed: false, halt, events: L };
}
export function plan(nowS, hol, cal, offNow) {
  const e = etParts(num(nowS) || Date.now() / 1000), H = typeof hol === 'function' ? hol : () => null, C = cal || {};
  if (e.wd >= 1 && e.wd <= 5 && e.min < 960) {
    const D = dayRows(e.ymd, C, offNow), past = D.closed ? [] : D.events.filter((x) => x.min <= e.min).map((x) => x.k);
    const phase = e.min < 120 ? 'pre' : e.min < 930 ? 'open' : e.min < 955 ? 'late' : 'close';
    return { mode: 'today', title: "Today's plan", ymd: e.ymd, wd: e.wd, min: e.min, hm: e.hm, nowAt: past.length, past, phase, ...D, holiday: D.closed || D.halt != null ? null : H(e.ymd) };
  }
  const add = e.wd === 5 ? 3 : e.wd === 6 ? 2 : 1, ymd = addDays(e.ymd, add), wd = (e.wd + add) % 7;
  const D = dayRows(ymd, C, false), weekend = (e.wd === 5 && e.min >= 1020) || e.wd === 6 || (e.wd === 0 && e.min < 1080);
  return { mode: 'next', title: add === 1 ? "Tomorrow's plan" : `${WD[wd]}'s plan`, ymd, wd, min: e.min, hm: e.hm, nowAt: 0, past: [],
    phase: weekend ? 'weekend' : e.wd === 0 ? 'reopen' : 'over', nextDay: add === 1 ? 'tomorrow' : WD[wd], ...D, holiday: D.closed || D.halt != null ? null : H(ymd) };
}

/* ------------------------------------------------------------------ $ */
function sign(v, s) { return v < 0 ? '−' : s && v > 0 ? '+' : ''; }
/** whole dollars: '$1,435', '+$635' */
export function usd0(x, s) { const v = num(x); if (v == null) return '—'; const a = Math.round(Math.abs(v)); return (a ? sign(v, s) : '') + '$' + a.toLocaleString('en-US'); }
/** cents under $1,000 ('$0.00', '+$123.40'), whole dollars above */
export function usdC(x, s) {
  const v = num(x); if (v == null) return '—';
  const a = Math.abs(v), big = a >= 999.995, txt = big ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (a >= 0.005 ? sign(v, s) : '') + '$' + txt;
}
const price = (m) => { const p = m && m.nq ? num(m.nq.price) : null; return p == null ? '' : 'NQ ' + p.toLocaleString('en-US', { maximumFractionDigits: 0 }); };   // whole points in the small card (the briefing below has the ticks)

/** today's $ across the accounts: NinjaTrader's own realized + open when reported, else the bot's record (the same rule as pulse.js) */
export function todayOf(m) {
  if (!m) return null;
  if (m.nt && num(m.nt.today) != null) return m.nt.today + (num(m.nt.open) || 0);
  return m.today ? num(m.today.v) : null;
}

/** the banner pill: how many accounts are armed (ops() from ren-live.js: the PC's own "ar" block) */
export function pill(m) {
  const o = m && m.ops;
  if (m && m.pc && m.pc.planned) return { text: 'PC off (your choice)', lvl: 'idle' };   // a planned PC-off day is calm, never red, and never 'no report'
  if (!m || !m.has || !o || !o.has) return { text: 'No report yet', lvl: 'wait' };
  if (o.bot && !o.bot.ok) return { text: o.bot.text, lvl: 'bad' };
  const a = o.armed || {};
  if (a.paused) return { text: `Paused until ${a.paused}`, lvl: 'ok' };   // day-1222-f-truth: the owner's entry pause
  if (a.n == null) return { text: m.pc && m.pc.state === 'trade' ? 'In a trade' : 'Live', lvl: m.pc && m.pc.state === 'trade' ? 'warn' : 'ok' };
  if (!a.of) return { text: 'No account on', lvl: 'warn' };
  return a.n === a.of ? { text: `${a.n} armed`, lvl: 'ok' } : { text: `${a.n} of ${a.of} armed`, lvl: 'warn' };
}

/** today's trades (ET day of the plan), from the activity feed (closed, deduped) + the PC report's open ones */
export function tradesToday(m, items, ymd) {
  const out = [];
  for (const x of Array.isArray(items) ? items : []) {
    if (!x || x.kind !== 'trade' || !num(x.t) || etParts(x.t).ymd !== ymd) continue;
    const [label, how] = String(x.title || '').split(' · ');
    out.push({ t: x.t, min: etParts(x.t).min, usd: num(x.usd), label: label || 'A bot', how: how || '', open: false });
  }
  for (const x of (m && Array.isArray(m.trades) ? m.trades : [])) {
    if (!x || !x.open || !num(x.t) || etParts(x.t).ymd !== ymd) continue;
    out.push({ t: x.t, min: etParts(x.t).min, usd: null, label: `${x.bot === 'lit' ? 'Zlarior' : x.who || 'A bot'} ${x.side || ''}`.trim(), how: 'open now', open: true });
  }
  return out.sort((a, b) => a.t - b.t);
}
/** one line for a window's trades: 'Zlarior short · +$420 · target hit', '2 trades · +$380', 'ATLAS long · open now' */
export function lineOf(list, bot) {
  const nm = (s) => String(s).replace(/^Zlarior/, bot || 'Zlarior');
  if (!list.length) return '';
  if (list.length === 1) { const x = list[0]; return x.open ? `${nm(x.label)} · open now` : `${nm(x.label)} · ${usd0(x.usd, true)}${x.how ? ' · ' + x.how : ''}`; }
  const closed = list.filter((x) => !x.open && x.usd != null), sum = closed.reduce((a, x) => a + x.usd, 0), open = list.length - closed.length;
  return `${list.length} trades${closed.length ? ' · ' + usd0(sum, true) : ''}${open ? ` · ${open} open` : ''}`;
}

/** the small card at NOW: what the bots are doing, in one title + one line */
export function nowCard(m, P, nowS, bot) {
  const pc = (m && m.pc) || { state: 'none' }, st = pc.state, a = (m && m.ops && m.ops.armed) || {}, px = price(m);
  const now = num(nowS) || Date.now() / 1000, old = pc.heardT && now - pc.heardT > 20 * 60 ? `heard ${agoW(now - pc.heardT)}` : '';
  const hol = P.holiday ? `${P.holiday}: check CME hours` : '';
  const j = (...xs) => xs.filter(Boolean).join(' · ');
  if (!m || (!m.has && st === 'none')) return { title: 'Waiting for the PC report', sub: j(hol, px) || 'Nothing heard from the PC yet', tone: 'wait' };
  if (st === 'down' && pc.planned) return { title: 'PC off (your choice)', sub: 'No trades today', tone: 'idle' };
  if (st === 'down') return { title: String(pc.label || 'Bot down').replace(/ on the PC$/, ''), sub: pc.code === 'DOWN' ? 'At the PC: double-click START_BOT.bat, type your phrase' : 'Check the PC is on, then double-click START_BOT.bat and type your phrase', tone: 'bad' };
  if (st === 'trade') {
    const o = (Array.isArray(m.trades) ? m.trades : []).find((x) => x && x.open);
    const who = o ? `${o.bot === 'lit' ? bot || 'Zlarior' : o.who || 'A bot'} ${o.side || ''}`.trim() : '';
    return { title: who ? `In a trade · ${who}` : 'In a trade', sub: j(px, old) || 'Live on the PC', tone: 'warn' };
  }
  if (st === 'none') return { title: 'Waiting for the PC report', sub: j(hol, px) || 'Nothing heard from the PC yet', tone: 'wait' };
  const arm = a.paused ? `paused until ${a.paused}` : a.n == null ? '' : !a.of ? 'no account on' : a.n === a.of ? `${a.n} armed` : `${a.n} of ${a.of} armed`;
  if (a.paused) return { title: `Paused until ${a.paused}`, sub: 'No new trades' + (a.ka === true ? ' · keep-alive on' : ' (your call)'), tone: 'ok' };   // one short line: it is never cut on a phone
  if (P.closed && P.mode === 'today') return { title: 'Market closed', sub: j(arm || 'Live', old), tone: 'ok' };
  if (P.mode === 'next') {
    const title = P.phase === 'weekend' ? 'Weekend · market closed' : P.phase === 'reopen' ? 'Futures open again' : 'Session over';
    return { title, sub: j(arm || 'Live', P.closed ? '' : `next London 03:00 ${P.nextDay}`, hol, old), tone: 'ok' };
  }
  const title = a.n == null ? 'Live and flat' : !a.of ? 'No account on' : a.n === a.of ? `All ${a.n} armed and flat` : `${a.n} of ${a.of} armed · flat`;
  const news = newsNear(m, P), phase = news || { pre: 'Waiting for London', open: 'Watching for a setup', late: 'No new LIT entries', close: 'Flat by the close' }[P.phase] || '';
  return { title, sub: j(hol || phase, px, old), tone: a.n != null && a.of && a.n < a.of ? 'warn' : 'ok' };
}
/** a high-impact news release today within the next hour (or the last 10 minutes): a big move can come, the bots trade through it (ren-live brief) */
function newsNear(m, P) {
  for (const e of (m && Array.isArray(m.events) ? m.events : [])) {
    const t = /^(\d{1,2}):(\d{2})$/.exec(String(e && e.time || ''));
    if (!e || e.kind !== 'news' || e.date !== P.ymd || !t) continue;
    const d = Number(t[1]) * 60 + Number(t[2]) - P.min;
    if (d >= -10 && d <= 60) return `${String(e.title).replace(/\s*\(.*\)$/, '').replace(/ \+ projections/, '')} at ${e.at || e.time} · ${m.pc && (m.pc.planned || m.pc.state === 'down') || m.ops && m.ops.armed && m.ops.armed.paused ? 'prices can jump' : 'bots trade through it'}`;
  }
  return '';
}
function agoW(s) { return s < 3600 ? `${Math.round(s / 60)} min ago` : s < 86400 ? `${Math.round(s / 3600)} h ago` : `${Math.round(s / 86400)} d ago`; }

/** the slots in order (5 on a normal day): the day's events with NOW placed by the ET clock -> [{ k, at, title, sub, cls }] */
export function slots(P, m, items, nowS, bot) {
  const st = (m && m.pc && m.pc.state) || 'none', heard = st === 'flat' || st === 'trade';
  const T = P.mode === 'today' ? tradesToday(m, items, P.ymd) : [], lon = T.filter((x) => x.min < 570), ny = T.filter((x) => x.min >= 570);
  const off = !!(m && m.pc && m.pc.planned) || !!(m && m.ops && m.ops.armed && m.ops.armed.paused), rest = off ? 'Bots are off: no trades' : '';   // the clock still shows; no window is offered while nothing can trade
  const quiet = (none) => (heard ? none : st === 'down' ? 'No word from the PC' : 'No PC report yet');
  const sub = {
    london: P.past.includes('london') ? lineOf(lon, bot) || quiet('Watched · no trade') : rest || "LIT's main window · ATLAS 2-5 AM",   // ATLAS (macd_sweep): 02:00-05:00 + 09:30-11:00 ET (engine/live_board.ATLAS_WINDOWS)
    ny: P.past.includes('ny') ? lineOf(ny, bot) || quiet(P.min < 660 ? 'ATLAS window open · no trade yet' : 'No trade') : rest || "ATLAS's 2nd window, to 11 AM",
    last: P.past.includes('last') ? 'Passed · flat by 15:55' : 'No new trades after this',
    pc: 'Automatic, nothing to do',
  };
  const ev = (P.events || EVENTS).map((x) => ({ k: x.k, at: x.at, title: x.title, sub: x.sub || sub[x.k], cls: P.past.includes(x.k) ? 'is-past' : 'is-next' }));
  const c = nowCard(m, P, nowS, bot);
  ev.splice(P.nowAt, 0, { k: 'now', at: 'NOW', clock: P.hm, title: c.title, sub: c.sub, cls: 'is-now', tone: c.tone });
  return ev;
}

/** the accounts card rows: name, progress, $ to go (to pass for evals, to the next payout for the funded one, in gold) */
export function rowsOf(m, bot) {
  return (m && Array.isArray(m.accounts) ? m.accounts : []).map((a) => {
    const funded = a.kind === 'funded', p = num(a.profit), goal = num(a.goal), go = num(a.toGo);
    const name = funded ? (a.id === 'atlas' ? 'ATLAS payout' : `${String(a.name || '').replace(/\s*funded\b.*$/i, '')} payout`) : a.bot === 'lit' ? String(a.name).replace(/^Zlarior/, bot || 'Zlarior') : String(a.name || '');
    return { name: name.slice(0, 32), gold: funded, bal: funded && p != null ? usd0(p, true) : '', pct: p != null && goal ? Math.max(0, Math.min(100, Math.round(p / goal * 100))) : 0,
      go: go == null ? '—' : go > 0 ? usd0(go) : funded ? 'Ready' : 'At target' };
  });
}

/* ------------------------------------------------------------------ the page (text only) */
const $ = (id) => document.getElementById(id);
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function text(e, s) { if (e && e.textContent !== s) e.textContent = s; }
const botName = () => (window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior';
const holiday = (ymd) => { try { const S = window.SessionDay; return S && S.holidays ? S.holidays(Number(ymd.slice(0, 4)))[ymd] || null : null; } catch (e) { return null; } };

function paintTimeline(list) {
  const lis = document.querySelectorAll('#h8Tl > li');
  lis.forEach((li, i) => { li.hidden = i >= list.length; });
  list.forEach((s, i) => {
    const li = lis[i]; if (!li) return;
    const cls = `${s.cls}${i === list.length - 1 ? ' is-end' : ''}${s.tone ? ' t-' + s.tone : ''}`;
    if (li.className !== cls) li.className = cls;
    text(li.querySelector('.tm b'), s.at); text(li.querySelector('.tm small'), s.k === 'now' && s.clock ? s.clock + ' ET' : '');
    text(li.querySelector('.tx b'), s.title); text(li.querySelector('.tx span'), s.sub);
  });
}
function paintRows(rows, msg, cached) {
  const box = $('h8Acc'); if (!box) return;
  box.classList.toggle('cached', !!cached);
  box.textContent = '';
  if (!rows.length) { box.appendChild(el('p', 'h8-msg', msg)); return; }
  for (const r of rows) {
    const d = el('div', 'h8-ar' + (r.gold ? ' gold' : '')), nm = el('span', 'nm', r.name);
    if (r.bal) nm.appendChild(el('small', '', r.bal));
    const br = el('span', 'br'), i = el('i'); i.style.width = r.pct + '%'; br.appendChild(i);
    br.setAttribute('role', 'img'); br.setAttribute('aria-label', `${r.pct}% of the way`);
    d.append(nm, br, el('span', 'go', r.go)); box.appendChild(d);
  }
}
function paintPill(p, cached) {
  const a = $('h8Arm'); if (!a) return;
  a.setAttribute('data-lvl', p.lvl); a.classList.toggle('cached', !!cached);
  text($('h8ArmT'), p.text); a.setAttribute('aria-label', `${p.text}. Open Bots HQ.`);
}
function paintToday(P, v, cached) {
  text($('h8T'), P.title);
  text($('h8Today'), usdC(v, true));
  text($('h8TodayW'), num(v) == null ? 'no result today' : P.mode === 'today' ? 'so far' : 'today');
  const h8v = $('h8Today'); if (h8v) h8v.hidden = num(v) == null;
  const s = $('h8Sofar'); if (s) s.classList.toggle('cached', !!cached);
}

function load() { try { const s = JSON.parse(localStorage.getItem(KEY) || 'null'); if (s && num(s.t) && Date.now() / 1000 - s.t < KEEP_S && Array.isArray(s.rows) && s.pill) return s; } catch (e) { /* private mode */ } return null; }
function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* private mode: nothing kept */ } }

let lastM = null, lastItems = [], CAL = {};
/** the calendar the plan reads (see plan) */
export function setCal(c) { CAL = { ...CAL, ...c }; draw(null, null); }
/** draw the first screen from the live model m (or nothing yet: the timeline + the numbers last seen on this phone) */
export function draw(m, items) {
  if (m) lastM = m; if (items) lastItems = items;
  const M = lastM, now = Date.now() / 1000, P = plan(now, holiday, CAL, !!(M && M.pc && M.pc.planned)), bot = botName();
  paintTimeline(slots(P, M, lastItems, now, bot));
  const kept = !M || !M.has ? load() : null;
  if (kept) {               /* no fresh report: the last numbers seen on this phone, faded, until it lands */
    paintPill(kept.pill, true); paintRows(kept.rows, 'Accounts appear when the PC reports.', true); paintToday(P, kept.today, true);
  } else {
    const rows = rowsOf(M, bot), pl = M ? pill(M) : { text: 'Checking…', lvl: 'wait' }, tv = todayOf(M);   /* no model yet: the report is still loading */
    paintPill(pl, false); paintToday(P, tv, false);
    paintRows(rows, M ? (M.has ? 'Accounts appear when the PC reports.' : 'Waiting for the PC report.') : 'Waiting for the PC report…', false);
    if (M && M.has) save({ t: now, rows, pill: pl, today: tv });
  }
  const R = window.REN || {}, n = M && R.priorities ? R.priorities(M).length : null;
  text($('h8NeedN'), n == null ? '—' : String(n));
  const nb = $('h8Need'); if (nb) nb.setAttribute('aria-label', n == null ? 'Needs you: loading' : `Needs you: ${n} item${n === 1 ? '' : 's'}`);
}
/** the minute ticks on: NOW moves down the day while the page stays open */
export function start() {
  draw(null, null);
  setInterval(() => { if (!document.hidden) draw(null, null); }, 30000);
}
