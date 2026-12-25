/* HOME C, THE DAY LINE (home wave 12-25; docs/HOME_WAVE_1225.md). Draws the page of home-c.html: the live summit (hs.js), his next 24 hours as
 * one line up the mountain (what is on it: home-c-line.js), the one next thing, the dock, the week, search, every page (rooms.js).
 * Data: ren-live.js ('ren:data', already turned into the PC's last real report), the agency bot's file, the holiday + news calendars, and the
 * planner / personal / money entries saved on this phone (read only, never sent). Every value goes in as text.
 * window.HOMEC = { ready, items, look(hours), offset } for the tests. */
import * as AG from './agencybotcore.js?v=1';
import * as L from './home-c-line.js?v=1';

const W = window, D = document, HS = W.HS || { view: () => ({ redraw() {} }), calm: true };
const $ = (s, r) => (r || D).querySelector(s);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const el = (tag, cls, text) => { const n = D.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
const svg = (id) => { const s = D.createElementNS('http://www.w3.org/2000/svg', 'svg'), u = D.createElementNS('http://www.w3.org/2000/svg', 'use'); s.setAttribute('class', 'ico'); s.setAttribute('aria-hidden', 'true'); s.setAttribute('focusable', 'false'); u.setAttribute('href', '#' + id); s.appendChild(u); return s; };
const plural = (n, one) => n + ' ' + one + (n === 1 ? '' : 's');
const H = L.H, DAY = L.DAY, WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], WDL = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const hm = (ms) => { const d = new Date(ms), h = d.getHours(), m = d.getMinutes(); return (h % 12 || 12) + ':' + String(m).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
const same = (a, b) => new Date(a).toDateString() === new Date(b).toDateString();
const dayWord = (ms, now) => (same(ms, now) ? 'Today' : same(ms, now + DAY) ? 'Tomorrow' : WDL[new Date(ms).getDay()]);
const date3 = (ms) => WD[new Date(ms).getDay()] + ' ' + MO[new Date(ms).getMonth()] + ' ' + new Date(ms).getDate();   /* Mon Dec 28 */
const when = (it, now, brief) => { const d = same(it.t, now) ? '' : !brief && same(it.t, now + DAY) ? 'Tomorrow ' : WD[new Date(it.t).getDay()] + ' '; return it.all ? (d.trim() || 'Today') : d + hm(it.t); };
const ls = (k) => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } };

/* the one next thing: the SAME rule as the wallet Home (wallet.js); tests/test_home_c.py keeps the two blocks equal */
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

/* ------------------------------------------------------------------ data */
const X = { cal: null, hub: null, review: null, trading: null };
let M = null, AGM = null, LN = { items: [], week: [], sessions: [], late: [], mine: false }, TASKS = [], ready = false;
const P = () => ls('ren.personal.home') || {};
function localDay() { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
function build() {
  TASKS = todayTasks(ls('ren.planner.tasks'), localDay());
  try {
    LN = L.line({ now: Date.now(), m: M, ...X, plan: ls('ren.planner.v2'), tasks: ls('ren.planner.tasks'), home: P(), personal: ls('ren.personal.v1'), money: ls('ren.money.v1'), google: ls('ren.personal.google.events') });
  } catch (e) { /* the last good line stays */ }
  drawNext(); drawDock(); drawDays(); drawWeek(); dirty = true; place(); if (HS.calm && view) view.redraw();   /* Reduce Motion: no frames run, so new data draws itself */
}
async function get(u) { try { const r = await fetch(u + '?t=' + Math.floor(Date.now() / 600000), { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (e) { return null; } }
let gotT = 0;
async function loadFiles() {
  gotT = Date.now();
  const [cal, hub, review, trading, ag] = await Promise.all(['../pythia/events.json', '../nq/hubs/events.json', '../nq/week_review.json', 'trading_state.json', 'agency_bot.json'].map(get));
  if (cal) X.cal = cal; if (hub) X.hub = hub; if (review) X.review = review; if (trading) X.trading = trading;
  try { AGM = AG.buildModel(ag); } catch (e) { AGM = { ok: false }; }
  ready = true; build();
}
W.addEventListener('ren:data', (e) => { const m = e.detail; if (m && m.pc) { M = m; build(); } });
W.addEventListener('storage', (e) => { if (/^ren\.(planner|personal|money)/.test(e.key || '')) build(); });

/* ------------------------------------------------------------------ the one next thing */
function drawNext() {
  const a = $('#wnow'), now = Date.now(); let x = nowLine(M, TASKS, (W.OLYMPUS_NAMES || {}).bot);
  const late = LN.late.length || P().late || 0, due = LN.items.find((i) => i.kind === 'bill' && i.need);
  if (!x || x.tone === 'calm' || x.area === 'planner') {   /* a bill that is late or due today outranks a task */
    if (late) x = { t: plural(late, 'bill') + (late === 1 ? ' is' : ' are') + ' overdue', s: LN.late[0] ? LN.late.map((b) => b.name + (b.amount ? ' ' + b.amount : '')).slice(0, 2).join(', ') : 'See your bills', href: 'personal.html#bills', tone: '' };
    else if (due) x = { t: due.title + ' is due today', s: 'Mark it paid when it is done', href: due.href, tone: '' };
  }
  if (x && M && M.k7 && x.href === 'mffu.html' && /need/.test(x.t)) { const c = M.k7.due || M.k7.n, d = M.k7.hard; x = { ...x, t: n1(c, 'account') + (c === 1 ? ' needs' : ' need') + ' a trade by ' + date3(L.localAt(d, '12:00')).replace(/ /g, '\u00a0'), s: L.needs(d, X.cal) }; }   /* it only happens with the bot on: say that, never that it takes care of itself */
  if (x) x = { ...x, t: x.t.replace(/\bFOMC\b/g, 'Fed'), s: String(x.s || '').replace(/\bFOMC\b/g, 'Fed') };
  if (!x) x = { t: slow ? 'No PC report yet' : 'Checking your day', s: slow ? 'It fills in when the phone is online' : 'Reading the latest report', href: 'trading.html', tone: 'calm' };
  a.setAttribute('href', x.href); a.dataset.tone = x.tone || '';
  $('b', a).textContent = x.t; $('.hc-nx > span', a).textContent = x.s;
}

/* ------------------------------------------------------------------ the dock */
const usd = (v) => '$' + Math.round(v).toLocaleString('en-US');
const old = (t) => { const n = Date.now(); return !t || n - t * 1000 < 12 * H ? '' : ', ' + WD[new Date(t * 1000).getDay()] + ' ' + MO[new Date(t * 1000).getMonth()] + ' ' + new Date(t * 1000).getDate(); };
const room = (id) => ((W.OLY_ROOMS && W.OLY_ROOMS.rooms) || []).find((r) => r.id === id) || { items: [] };
const PLACES = [
  ['trading', 'Trading', 'trading.html', () => { if (!M) return 'Waiting for the PC'; const s = M.pc.state, pz = X.trading && X.trading.pause, a = (M.ops && M.ops.armed) || {};
    if (s === 'trade') return 'In a trade now'; if (s === 'down' && !M.pc.planned) return M.pc.label;
    if (a.paused) return 'Paused until ' + a.paused; if (pz && pz.until > localDay()) { const [, m, d] = pz.until.split('-').map(Number); return 'Paused until ' + MO[m - 1] + ' ' + d; } return M.pc.planned ? 'PC off, your choice' : M.pc.label; }],
  ['data', 'Data', 'data.html', () => { const e = LN.items.find((i) => i.kind === 'news'), n = room('data').items.filter((i) => /^hubs\//.test(i.href)).length; return e ? e.title + ', ' + when(e, Date.now()) : n ? plural(n, 'data hub') : 'Every data hub'; }],
  ['jarvis', 'JARVIS', 'more.html', () => ''],
  ['planner', 'Planner', 'planner.html', () => { const n = LN.items.find((i) => i.kind === 'plan' && i.href.startsWith('planner')); return TASKS.length ? plural(TASKS.length, 'task') + ' for today' : n ? n.title + ', ' + when(n, Date.now()) : 'Nothing planned yet'; }],
  ['money', 'Money', 'money.html', () => { const a = M && M.atlas, d = M && M.money && M.money.drafts; if (d && d.n) return plural(d.n, 'expense') + ' to OK'; return a && num(a.toGo) != null ? (a.toGo <= 0 ? 'First payout is ready' : usd(a.toGo) + ' to first payout' + (a.asOf ? ' (' + a.asOf + ')' : '')) : 'Waiting for the PC'; }],
  ['agency', 'Agency', 'agency.html', () => (AGM && AGM.ok ? (AGM.pipeline.waiting ? plural(AGM.pipeline.waiting, 'draft') + ' to OK' : AGM.money.clients ? plural(AGM.money.clients, 'client') : 'No clients yet') : 'No agency data yet')],
  ['personal', 'Personal', 'personal.html', () => { const p = P(), s = (Array.isArray(p.shifts) ? p.shifts : []).find((o) => o && o.e > Date.now()); return s ? (s.s <= Date.now() ? 'On shift until ' + hm(s.e) : 'Work ' + when({ t: s.s }, Date.now())) : p.bills7 ? plural(p.bills7, 'bill') + ' this week' : p.any ? 'All clear' : 'Add your schedule'; }],
  ['chart', 'NQ chart', '../nq/terminal.html', () => { const q = M && M.nq && num(M.nq.price); return q != null ? q.toLocaleString('en-US', { maximumFractionDigits: 2 }) + old(M.nq.lastT || M.pc.heardT) : 'Candles, footprint, tape'; }],
];
const PICS = new Set(['trading', 'data', 'jarvis', 'planner', 'money', 'agency', 'personal', 'chart']), spots = {};
function drawDock() {
  const box = $('#dock');
  for (const [id, name, href, fact] of PLACES) {
    if (!spots[id]) {
      const a = el('a'), p = el('span', 'hc-pic'), t = el('span'); a.href = href; a.dataset.id = id; if (id === 'chart') a.id = 'wchart';
      if (PICS.has(id)) { const i = new Image(); i.alt = ''; i.decoding = 'async'; i.width = i.height = 48; i.src = 'assets/hs-home-c-' + id + '.webp?v=1'; p.appendChild(i); } else p.appendChild(svg('i-' + id));
      t.appendChild(el('b', null, name)); t.appendChild(el('small')); a.appendChild(p); a.appendChild(t); box.appendChild(a); spots[id] = $('small', a);
    }
    const s = fact(); if (spots[id].textContent !== s) spots[id].textContent = s;
  }
}

/* ------------------------------------------------------------------ the week, as words */
function row(it, now) {
  const a = el('a', 'hs-row'); a.href = it.href; if (it.need) a.dataset.need = '1';
  a.appendChild(el('b', null, it.title)); if (it.sub) a.appendChild(el('small', null, it.sub));
  a.appendChild(el('em', null, it.t <= now ? 'Now' : it.all ? 'All day' : hm(it.t))); return a;
}
let wkSig = '';
function drawWeek() {
  const now = Date.now(), its = LN.week.filter((i) => i.t < now + 7 * DAY), sig = JSON.stringify([its.map((i) => [i.t, i.title, i.sub]), new Date().getDate(), LN.mine]);
  if (sig === wkSig) return; wkSig = sig;
  const A = $('#wk'), B = $('#wkRest'); A.textContent = ''; B.textContent = ''; let day = '', box = A, cut = Math.min(5, its.length);
  its.forEach((it, i) => { if (i === cut) { box = B; day = ''; } const w = it.t <= now || same(it.t, now) ? 'Today' : date3(it.t); if (w !== day) { box.appendChild(el('p', 'hc-day', w)); day = w; } box.appendChild(row(it, now)); });
  if (!its.length) A.appendChild(el('p', 'hs-quiet', ready ? 'Nothing out of the ordinary in the next 7 days.' : 'Reading the calendars.'));
  $('#wkMore').hidden = its.length <= cut; $('#wkN').textContent = plural(its.length - cut, 'more thing').replace('more things', 'more');
  $('#mine').hidden = LN.mine || !ready || P().locked === true;
}

/* ------------------------------------------------------------------ looking ahead: off = ms past now at the foot of the line */
let off = 0, goal = 0, hold = false, grab = null, dirty = true, slow = false;
const MAX = 6.5 * DAY;
function drawDays() {
  const box = $('#days'), n0 = new Date(); if (!box.firstChild) for (let i = 0; i < 7; i++) { const b = el('button'); b.type = 'button'; b.append(el('span'), el('b'), el('i')); box.appendChild(b); }
  [...box.children].forEach((b, i) => {
    const d = new Date(n0.getFullYear(), n0.getMonth(), n0.getDate() + i), its = LN.week.filter((x) => same(x.t, d));
    b.children[0].textContent = i ? WD[d.getDay()] : 'Today'; b.children[1].textContent = d.getDate();
    const dot = b.children[2]; dot.toggleAttribute('data-n', its.length > 0); dot.toggleAttribute('data-need', its.some((x) => x.need));
    b.setAttribute('aria-label', (i ? WDL[d.getDay()] : 'Today') + ' ' + d.getDate() + ', ' + (its.length ? plural(its.length, 'thing') : 'nothing on it'));
  });
}
/** the look-ahead a day button stands for: that day from 6 AM (today = now) */
const offOf = (i) => { if (!i) return 0; const n = new Date(); return Math.max(0, new Date(n.getFullYear(), n.getMonth(), n.getDate() + i, 6).getTime() - Date.now()); };
function setGoal(v, keep) { goal = Math.max(0, Math.min(MAX, v)); hold = !!keep && goal > 0; if (HS.calm) { off = goal; place(); if (view) view.redraw(); } }
function hint() { $('#back').hidden = !hold; $('#hint').hidden = used; }
let used = false; try { used = localStorage.getItem('ren.home.line.used') === '1'; } catch (e) { /* the hint stays */ }
const learned = () => { if (!used) { used = true; try { localStorage.setItem('ren.home.line.used', '1'); } catch (e) { /* */ } } };

/* the line on the picture: a REAL path wound round the mountain, worked out in the film's own scene (tools/films/homeline/ridgepath.py).
   RP = [x, y, seen, nearness] on the 1080-wide picture, foot to summit; seen 0 = rock stands in front of it */
const PW = 1080, PH = 1860, LIGHT = [537, 480], FOOT = 1136;
const RP = [[146,1135,1,98],[193,1134,1,99],[243,1131,1,100],[295,1128,1,100],[348,1124,1,100],[400,1120,1,100],[452,1114,1,100],[501,1109,1,99],[547,1102,1,99],[590,1095,1,98],[629,1088,1,97],[664,1081,1,96],[696,1074,1,95],[725,1067,1,94],[751,1060,1,93],[775,1053,1,93],[796,1046,1,92],[816,1040,1,91],[835,1033,1,90],[852,1027,1,89],[869,1021,1,88],[884,1015,1,88],[898,1009,1,87],[910,1003,1,86],[921,996,1,85],[929,990,1,84],[934,984,1,83],[935,978,1,82],[933,972,1,81],[928,967,1,80],[920,961,1,80],[908,956,1,79],[893,950,0,78],[875,946,0,77],[856,941,0,77],[834,936,0,76],[812,932,0,76],[788,929,0,75],[764,925,0,75],[741,922,0,75],[718,918,0,74],[695,916,0,74],[673,913,0,74],[651,910,0,74],[631,907,0,74],[612,905,0,74],[593,902,0,74],[575,900,0,74],[558,897,0,74],[542,895,0,74],[525,892,0,74],[509,890,0,74],[492,887,0,75],[476,885,0,75],[458,882,0,75],[441,880,0,75],[424,878,0,75],[407,876,0,75],[390,874,0,75],[374,872,0,76],[359,870,0,76],[346,868,0,76],[333,866,1,77],[323,864,1,77],[314,863,1,78],[307,861,1,78],[302,859,1,79],[299,858,1,80],[298,856,1,80],[299,854,1,81],[303,853,1,81],[308,851,1,82],[316,849,1,82],[324,847,1,83],[335,845,1,83],[347,842,1,84],[360,840,1,84],[373,838,1,84],[387,835,1,84],[402,833,1,84],[416,830,1,85],[429,828,1,85],[443,825,1,85],[456,822,1,85],[468,819,1,85],[480,817,1,85],[491,814,1,85],[502,811,1,85],[514,808,1,85],[525,806,1,86],[536,803,1,86],[548,800,1,86],[560,797,1,86],[572,794,1,86],[586,792,1,86],[599,789,1,86],[613,786,1,86],[627,783,1,86],[641,780,1,86],[655,777,1,85],[668,774,1,85],[682,771,1,85],[694,768,1,85],[706,765,1,84],[715,762,1,84],[724,759,1,84],[730,756,1,83],[734,754,1,83],[736,751,1,82],[737,748,1,82],[735,745,1,81],[731,742,1,81],[726,739,0,80],[720,736,0,80],[712,734,0,80],[703,731,0,79],[693,728,0,79],[682,726,0,79],[671,723,0,79],[659,721,0,78],[646,718,0,78],[634,716,0,78],[622,713,0,78],[610,710,0,78],[599,708,0,78],[588,705,0,78],[578,703,0,78],[570,700,0,79],[562,698,0,79],[555,695,0,79],[548,693,0,79],[543,690,0,79],[538,688,0,79],[533,685,0,79],[528,682,0,79],[523,680,0,79],[519,677,0,79],[514,675,0,79],[509,672,0,79],[504,670,0,79],[500,667,0,79],[495,664,0,80],[491,662,0,80],[487,659,0,80],[484,656,0,80],[481,654,1,80],[478,651,1,80],[476,648,1,80],[475,646,1,80],[474,643,1,80],[474,640,1,81],[474,638,1,81],[475,635,1,81],[476,632,1,81],[478,630,1,81],[480,627,1,81],[483,624,1,82],[486,621,1,82],[490,619,1,82],[494,616,1,82],[497,613,1,82],[501,611,1,82],[505,608,1,82],[509,605,1,82],[513,603,1,82],[517,600,1,82],[521,598,1,82],[524,595,1,82],[527,592,1,82],[530,590,1,82],[533,587,1,82],[536,585,1,82],[538,582,1,82],[540,580,1,82],[541,574,1,82],[542,567,1,81],[542,561,1,81],[542,557,1,81],[541,556,1,81],[541,556,1,81]];
const GHOST = .3;   /* the stretches behind the mountain take less of the day: most of his 24 hours stay in sight */
const glow = new Image(); glow.decoding = 'async'; glow.onload = () => { if (G) bakeLine(); }; glow.onerror = glow.onload; glow.src = 'assets/hs-home-c-glow.webp?v=1';   /* the pink light the path throws on the snow */
let G = null;   /* { w, h, p: [[x, y, nx, ny, seen, near]], at(s), seen(s) } */
function geo(w, h) {
  const sc = Math.max(w / PW, h / PH), ox = (w - PW * sc) / 2, foot = h - 172, ly = LIGHT[1] * sc, k = Math.min(1, (foot - ly) / (FOOT * sc - ly));
  const raw = RP.map(([x, y, v, n]) => [x * sc + ox, ly + (y * sc - ly) * k, v, n / 100]), len = [0];
  for (let i = 1; i < raw.length; i++) len.push(len[i - 1] + Math.hypot(raw[i][0] - raw[i - 1][0], raw[i][1] - raw[i - 1][1]) * (raw[i][2] ? 1 : GHOST));
  const N = 260, p = []; let j = 0; for (let i = 0; i <= N; i++) { const L0 = len[len.length - 1] * i / N; while (j < len.length - 2 && len[j + 1] < L0) j++; const u = (L0 - len[j]) / (len[j + 1] - len[j] || 1), a = raw[j], b = raw[j + 1]; p.push([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, 0, 0, u < .5 ? a[2] : b[2], a[3] + (b[3] - a[3]) * u]); }
  p.forEach((q, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(N, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; q[2] = -(b[1] - a[1]) / l; q[3] = (b[0] - a[0]) / l; });
  G = { w, h, p, ly, sc, ox, k, at: (s) => { const f = Math.max(0, Math.min(N, s * N)), i = Math.min(N - 1, Math.floor(f)), u = f - i; return [p[i][0] + (p[i + 1][0] - p[i][0]) * u, p[i][1] + (p[i + 1][1] - p[i][1]) * u]; }, seen: (s) => p[Math.max(0, Math.min(N, Math.round(s * N)))][4] > 0 };
}
const thick = (q) => .9 + 4.6 * Math.pow(Math.max(0, (q[5] - .74) / .26), 1.5);   /* nearer = wider: the scene's own distance */
/** one stretch of the line; back = the parts behind the rock (else only the parts in sight) */
function ribbon(x, a, b, k, back) {
  const N = G.p.length - 1, i0 = Math.max(0, Math.floor(a * N)), i1 = Math.min(N, Math.ceil(b * N));
  for (let i = i0; i < i1;) { const v = G.p[i][4]; let e = i; while (e < i1 && G.p[e][4] === v) e++; if (!!v !== !!back && e > i) { x.beginPath(); for (let j = i; j <= e; j++) { const q = G.p[j], t = thick(q) * k / 2; j === i ? x.moveTo(q[0] + q[2] * t, q[1] + q[3] * t) : x.lineTo(q[0] + q[2] * t, q[1] + q[3] * t); } for (let j = e; j >= i; j--) { const q = G.p[j], t = thick(q) * k / 2; x.lineTo(q[0] - q[2] * t, q[1] - q[3] * t); } x.closePath(); x.fill(); } i = Math.max(e, i + 1); }
}
const px3 = () => Math.min(3, W.devicePixelRatio || 1);   /* the phone's sharpness */
const sheet = (c) => { const d = px3(), w = Math.round(G.w * d), h = Math.round(G.h * d); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } const x = c.getContext('2d'); x.setTransform(d, 0, 0, d, 0, 0); x.globalCompositeOperation = 'source-over'; x.shadowBlur = 0; x.clearRect(0, 0, G.w, G.h); return x; };
const lit = (x, color, blur) => { x.shadowColor = color; x.shadowBlur = blur * px3(); };
/* two layers. baseC = the pink line and its light on the snow, drawn once per screen size and left alone. Over it a strip just as tall as the line (box) that is
   redrawn: the hours, the ice blue stretches, the lights and dots. iceC = the whole line in ice blue, drawn once; a frame only cuts pieces from it. */
const baseC = D.createElement('canvas'), iceC = D.createElement('canvas'), box = el('div', 'hc-line'); baseC.setAttribute('aria-hidden', 'true'); baseC.className = 'hc-base';
function bakeLine() {   /* its light on the snow, a faint trace where rock hides it, then the parts in sight, dimmer with height */
  const x = sheet(baseC), S = 1;
  if (glow.naturalWidth) { const iw = glow.naturalWidth, ih = glow.naturalHeight, cut = LIGHT[1] / PH, y1 = G.ly; x.drawImage(glow, 0, ih * cut, iw, ih * (1 - cut), G.ox, y1, PW * G.sc, (PH * G.sc - y1) * G.k); }
  x.globalAlpha = .2; x.fillStyle = '#FF9AD6'; ribbon(x, 0, S, .8, true); x.globalAlpha = 1;
  const up = (c, a0, a1) => { const g = x.createLinearGradient(0, G.p[0][1], 0, G.ly + 74 * G.sc); g.addColorStop(0, 'rgba(' + c + ',' + a0 + ')'); g.addColorStop(1, 'rgba(' + c + ',' + a1 + ')'); return g; };
  lit(x, 'rgba(255,70,170,.8)', 15); x.fillStyle = up('255,92,184', .9, .45); ribbon(x, 0, S, 1.5); lit(x, 'rgba(255,120,200,.7)', 5); ribbon(x, 0, S, 1.15);
  x.shadowBlur = 0; x.fillStyle = up('255,230,243', 1, .72); ribbon(x, 0, S, .82);
}
function bakeIce() {
  const d = px3(), w = Math.round(G.w * d), h = Math.round(G.bh * d); iceC.width = w; iceC.height = h; const x = iceC.getContext('2d'); x.setTransform(d, 0, 0, d, 0, -G.by * d);
  x.globalAlpha = .35; x.fillStyle = '#7CC6FF'; ribbon(x, 0, .95, .9, true); x.globalAlpha = 1; lit(x, 'rgba(60,165,255,1)', 11); x.fillStyle = '#58B8FF'; ribbon(x, 0, .95, 1.7); x.shadowBlur = 0; x.fillStyle = '#E2F5FF'; ribbon(x, 0, .95, .92); G.ice = true;
}
/** the ice blue between two moments: that piece of iceC, cut across the line, only its own little box copied */
function ice(x, a, b) {
  const N = G.p.length - 1, i0 = Math.floor(a * N), i1 = Math.min(N, Math.ceil(b * N)), W2 = 17; if (i1 <= i0) return; if (!G.ice) bakeIce();
  let l = 1e9, t = 1e9, r = -1e9, m = -1e9; const rim = (i, k) => { const q = G.p[i], X = q[0] + q[2] * k, Y = q[1] + q[3] * k; l = Math.min(l, X); r = Math.max(r, X); t = Math.min(t, Y); m = Math.max(m, Y); return [X, Y]; };
  x.save(); x.beginPath(); for (let i = i0; i <= i1; i += 1) x.lineTo(...rim(i, W2)); for (let i = i1; i >= i0; i -= 1) x.lineTo(...rim(i, -W2)); x.closePath(); x.clip();
  l = Math.max(0, Math.floor(l)); t = Math.max(G.by, Math.floor(t)); r = Math.min(G.w, Math.ceil(r)); m = Math.min(G.by + G.bh, Math.ceil(m)); const d = iceC.width / G.w;
  if (r > l && m > t) x.drawImage(iceC, l * d, (t - G.by) * d, (r - l) * d, (m - t) * d, l, t, r - l, m - t); x.restore();
}
const words = new Map(), WF = '500 13px -apple-system, "SF Pro Text", Inter, system-ui, sans-serif';
function word(txt) {   /* an hour mark, drawn once with its shadow */
  let o = words.get(txt); if (o) return o; const c = D.createElement('canvas'), x = c.getContext('2d'), d = px3(); x.font = WF; const tw = x.measureText(txt).width; c.width = Math.ceil((tw + 16) * d); c.height = Math.ceil(32 * d);
  x.setTransform(d, 0, 0, d, 0, 0); x.font = WF; x.textBaseline = 'middle'; lit(x, 'rgba(18,0,16,.95)', 5); x.fillStyle = '#EADFEE'; x.fillText(txt, 8, 16); x.fillText(txt, 8, 16); o = { c, tw, w: tw + 16 }; words.set(txt, o); return o;
}
let marks = [], blue = [];
function bake() {   /* what moves with the time, as a list: the hours, and the stretches where the market is open */
  const now = Date.now(); marks = []; blue = [];
  for (const s of LN.sessions) { const a = (s.a - now - off) / DAY, b = (s.b - now - off) / DAY; if (b <= 0 || a >= 1) continue; const A = Math.max(0, a), B = Math.min(.95, b); if (B > A) blue.push([A, B]); }
  const t0 = new Date(now + off), step = 6 * H, room3 = grab || off > 6e5 ? 9 : 3 - boxes.length; let hrs = 0, t = new Date(t0.getFullYear(), t0.getMonth(), t0.getDate(), 0).getTime();
  for (let i = 0; i < 12; i++, t += step) { const s = (t - now - off) / DAY;
    if (s < .05 || s > .84 || !G.seen(s) || hrs >= room3) continue;   /* behind the rock, or on the bright summit: no words. At rest three labels at most */
    if (vis.some((v) => Math.abs(v.it.t - t) < 9e5)) continue;   /* a thing at that hour already says it */
    const [px, py] = G.at(s), hr = new Date(t).getHours(), o = word(hr === 0 ? 'Midnight' : hr === 12 ? 'Noon' : hm(t).replace(':00', '')), b = spot(px, py, o.tw, 16, 11); marks.push([px, py, 2.6 - s, b && o, b]); if (b) { boxes.push(b); hrs++; } }
  boxes.length -= hrs; dirty = false;
}
let vis = [];
function fit() {   /* the picture's size changed (or the first time): the path, then the line, then where the strip sits */
  const n = $('#view'), w = n.clientWidth, h = n.clientHeight; if (!w || !h || (G && G.w === w && G.h === h)) return;
  geo(w, h); G.by = Math.floor(G.ly); G.bh = Math.ceil(Math.max(...G.p.map((q) => q[1])) + 40 - G.by); box.style.top = G.by + 'px'; box.style.height = G.bh + 'px'; words.clear(); if (glow.complete) bakeLine(); dirty = true; place(); if (HS.calm && view) view.redraw();
}
function draw(x, w, h, t) {
  if (!G || h < 2) return;
  if (Math.abs(goal - off) > 2e4) { off += (goal - off) * (grab ? .38 : .13); if (Math.abs(goal - off) <= 6e4) off = goal; dirty = true; place(); }
  if (dirty) bake();
  x.save(); x.translate(0, -G.by);
  for (const [a, b] of blue) ice(x, a, b);
  for (const [px, py, rr, o, b] of marks) { x.fillStyle = 'rgba(255,235,245,.95)'; x.beginPath(); x.arc(px, py, rr, 0, 7); x.fill(); if (o) x.drawImage(o.c, b[0] - 8, b[1] - 8, o.w, 32); }
  x.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 9; i++) { const s = ((t * .022 + i / 9) % 1), [px, py] = G.at(s), a = Math.sin(Math.PI * s) * (G.seen(s) ? .85 : .12), r = 5 * (1 - s) + 2.2, g = x.createRadialGradient(px, py, 0, px, py, r); g.addColorStop(0, 'rgba(255,190,226,' + a + ')'); g.addColorStop(1, 'rgba(255,80,170,0)'); x.fillStyle = g; x.beginPath(); x.arc(px, py, r, 0, 7); x.fill(); }   /* light climbing the line */
  x.globalCompositeOperation = 'source-over';
  for (const v of vis.slice().sort((a, b) => b.r - a.r)) { const [px, py] = v.p, r = v.it.need ? 6.5 : 5.2 - 1.6 * v.s, c = v.it.need ? '#FF5CB8' : v.it.kind === 'market' ? '#8FD6FF' : '#FFFFFF'; x.fillStyle = 'rgba(16,0,14,.75)'; x.beginPath(); x.arc(px, py, r + 2.5, 0, 7); x.fill(); x.fillStyle = c; x.beginPath(); x.arc(px, py, r, 0, 7); x.fill(); }
  const [nx, ny] = G.at(0), g = x.createRadialGradient(nx, ny, 0, nx, ny, 26); g.addColorStop(0, 'rgba(255,255,255,.95)'); g.addColorStop(.22, 'rgba(255,170,220,.75)'); g.addColorStop(1, 'rgba(255,60,160,0)'); x.fillStyle = g; x.beginPath(); x.arc(nx, ny, 26, 0, 7); x.fill(); x.restore();
}

/* where words may sit: right, left, above, below of their point; never on another word or on a mark, and on the line itself as little as possible */
const boxes = [], dots = [];
const hit = (a, b, m) => a[0] < b[0] + b[2] + m && a[0] + a[2] + m > b[0] && a[1] < b[1] + b[3] + m && a[1] + a[3] + m > b[1];
function spot(px, py, w, h, gap) {
  const right = [px + gap, py - h / 2, w, h], left = [px - gap - w, py - h / 2, w, h], X = (v) => Math.max(10, Math.min(G.w - 10 - w, v)), rows = [];
  for (const g of [gap, gap + 12]) for (const v of [px - w / 2, px - 14, px + 14 - w]) rows.push([X(v), py - g - h, w, h], [X(v), py + g, w, h]);
  let best = null, cost = 1e9; [...(px < G.w / 2 ? [right, left] : [left, right]), ...rows].forEach((b, i) => {
    if (b[0] < 10 || b[0] + w > G.w - 10 || b[1] < G.ly * .55 || b[1] + h > G.h - 142 || boxes.some((q) => hit(b, q, 5)) || dots.some((q) => (q[0] !== px || q[1] !== py) && hit(b, [q[0] - 6, q[1] - 6, 12, 12], 0))) return;
    let c = i * .7; for (const q of G.p) if (q[0] > b[0] - 3 && q[0] < b[0] + w + 3 && q[1] > b[1] - 3 && q[1] < b[1] + h + 3) c++; if (c < cost) { cost = c; best = b; } });
  return best;
}
/* the labels: real links, nearest first; one that would sit on another keeps only its dot (the week list has every one) */
const pool = [], RANK = { keep: 1, news: 2, bill: 3, plan: 3, market: 4 };
function place() {
  if (!G) return; const box = $('#marks'), now = Date.now(), base = now + off, ahead = off > 6e5; boxes.length = dots.length = 0; vis = []; dots.push(G.at(0));
  const its = LN.items.filter((i) => i.t - base > -6e4 && i.t - base <= DAY); let used_ = 0;
  its.map((it) => ({ it, s: Math.max(0, (it.t - base) / DAY) })).forEach((v) => { v.p = G.at(v.s); vis.push(v); dots.push(v.p); v.r = v.it.need ? 0 : RANK[v.it.kind] || 5; });
  for (const v of vis.slice().sort((a, b) => a.r - b.r || a.s - b.s)) {
    if (!ahead && !grab && used_ >= 3) break;   /* at rest three labels at most; the dots stay, the rest speak while he drags */
    let n = pool[used_]; if (!n) { n = el('a', 'hc-mk'); n.draggable = false; n.append(el('span'), el('b')); box.appendChild(n); pool.push(n); }
    const w0 = when(v.it, ahead ? base : now, ahead); if (n._k !== v.it.title + w0) { n._k = v.it.title + w0; n.children[0].textContent = v.it.all ? w0 + ', any time' : w0; n.children[1].textContent = v.it.title; n._w = 0; }
    n.hidden = false; if (!n._w) { n._w = n.offsetWidth; n._h = n.offsetHeight; }
    const pick = spot(v.p[0], v.p[1], n._w, n._h, 13); if (!pick) { n.hidden = true; continue; }
    boxes.push(pick); n.href = v.it.href; n.toggleAttribute('data-need', !!v.it.need); n.style.transform = 'translate3d(' + pick[0].toFixed(1) + 'px,' + pick[1].toFixed(1) + 'px,0)'; used_++;
  }
  for (let i = used_; i < pool.length; i++) pool[i].hidden = true;
  say(now, base);
}
function put(id, s) { const n = $(id); if (n.textContent !== s) n.textContent = s; }
function say(now, base) {
  const d = new Date(base), date = WD[d.getDay()] + ' ' + MO[d.getMonth()] + ' ' + d.getDate(), ahead = off > 6e5, nx = LN.items.find((i) => i.t >= base - 6e4 && i.t - base <= DAY), mk = L.state(base, X.cal, hm);
  const sub = (...p) => p.filter(Boolean).join('. ') + '.';
  if (!ahead) {
    const on = LN.items.find((i) => i.t <= now && i.end > now && i.kind === 'plan'), later = LN.items.find((i) => i.t > now);
    if (!ready && !LN.items.length) { put('#sayK', date); put('#sayL', 'Reading your day'); put('#sayS', ''); }
    else if (on) { put('#sayK', 'Now, until ' + hm(on.end)); put('#sayL', on.title); put('#sayS', sub(later && 'Then ' + later.title + ', ' + when(later, now), mk)); }
    else if (nx) { put('#sayK', nx.all ? 'Next, any time ' + dayWord(nx.t, now).toLowerCase() : 'Next, ' + L.span(nx.t - now)); put('#sayL', nx.title); put('#sayS', sub(nx.all ? nx.sub : when(nx, now), nx.kind === 'market' ? '' : mk)); }
    else { put('#sayK', date); put('#sayL', 'Clear for 24 hours'); put('#sayS', sub(mk, later && later.title + ' ' + when(later, now))); }
  } else {
    put('#sayK', 'Looking ahead'); put('#sayL', date + ' ' + hm(Math.round(base / 9e5) * 9e5));
    const th = LN.items.find((i) => i.t >= base - 6e4 && i.t - base <= DAY && i.kind !== 'market'); put('#sayS', sub(mk, th ? th.title + ' ' + when(th, base, true) : 'Nothing else on the line'));
  }
  const i = Math.min(6, Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - new Date(new Date(now).getFullYear(), new Date(now).getMonth(), new Date(now).getDate())) / DAY));
  [...$('#days').children].forEach((b, k) => { if (k === i) b.setAttribute('aria-current', 'date'); else b.removeAttribute('aria-current'); }); hint();
}
HS.view($('#view'), { still: 'assets/hs-home-c-summit.webp?v=1', loop: 'assets/hs-home-c-summit.mp4?v=1' }); $('#view').append(baseC, box);
let view = null;   /* the strip starts one frame after the picture: the first screen never waits for it */
requestAnimationFrame(() => { fit(); view = HS.view(box, { draw }); try { new ResizeObserver(fit).observe($('#view')); } catch (e) { W.addEventListener('resize', fit); } if (HS.calm) view.redraw(); });

/* the finger: anywhere on the picture (further from where it started = further ahead), or along the days */
const hero = $('#hero'), days = $('#days');
let moved = false;
function down(e, strip) { if (e.button) return; if (e.target.closest('.thm-btn, #back')) return; grab = { id: e.pointerId, x: e.clientX, y: e.clientY, off0: hold ? off : 0, strip, live: false }; moved = false; }
function move(e) {
  if (!grab || e.pointerId !== grab.id) return; const dx = e.clientX - grab.x;
  if (!grab.live) { if (Math.abs(dx) < 7) return; grab.live = moved = true; hold = false; learned(); try { (grab.strip ? days : hero).setPointerCapture(e.pointerId); } catch (err) { /* */ } }
  if (grab.strip) { const r = days.getBoundingClientRect(), f = Math.max(0, Math.min(.999, (e.clientX - r.left) / r.width)) * 7, n = new Date(), d0 = new Date(n.getFullYear(), n.getMonth(), n.getDate()).getTime(); setGoal(d0 + f * DAY - Date.now()); }
  else setGoal(grab.off0 + MAX * Math.pow(Math.min(1, Math.abs(dx) / Math.min(330, hero.clientWidth * .82)), 1.55));
}
function up(e) { if (!grab || (e.pointerId != null && e.pointerId !== grab.id)) return; const was = grab.live; grab = null; if (was) setGoal(0); }
hero.addEventListener('pointerdown', (e) => down(e, false)); days.addEventListener('pointerdown', (e) => down(e, true));
['pointermove'].forEach((k) => W.addEventListener(k, move, { passive: true })); ['pointerup', 'pointercancel', 'blur'].forEach((k) => W.addEventListener(k, up));
const eat = (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } };
hero.addEventListener('click', eat, true); hero.addEventListener('dragstart', (e) => e.preventDefault());
days.addEventListener('click', (e) => { if (moved) { moved = false; return; } const b = e.target.closest('button'); if (!b) return; const i = [...days.children].indexOf(b); learned(); setGoal(offOf(i), true); hint(); });
$('#back').addEventListener('click', () => { setGoal(0); hint(); $('#days button').focus({ preventScroll: true }); });

/* ------------------------------------------------------------------ every page + find */
function link(it, area) { const a = el('a', 'hs-row'); a.href = it.href; a.appendChild(el('b', null, it.t)); a.appendChild(el('small', null, (area ? area + ', ' : '') + it.d)); const c = el('em'); c.appendChild(svg('i-chev-right')); a.appendChild(c); return a; }
function pages() {
  const box = $('#wall'); if (box.firstChild) return;
  ((W.OLY_ROOMS && W.OLY_ROOMS.rooms) || []).forEach((r) => { const d = el('details', 'hs-fold'), s = el('summary', null, r.name); d.id = 'all-' + r.id; s.appendChild(el('small', null, plural(r.items.length, 'page'))); d.appendChild(s); r.items.forEach((it) => d.appendChild(link(it))); box.appendChild(d); });
}
const find = $('#wfind'), res = $('#wres'), norm = (s) => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
function search() {
  const q = norm(find.value).trim(); res.textContent = ''; if (!q) { res.hidden = true; return; } const words = q.split(/\s+/), hits = [];
  ((W.OLY_ROOMS && W.OLY_ROOMS.rooms) || []).forEach((r) => r.items.forEach((it) => { const hay = norm(it.t + ' ' + it.d + ' ' + r.name); if (words.every((w) => hay.includes(w))) hits.push({ r, it, s: norm(it.t).startsWith(words[0]) ? 0 : norm(it.t).includes(words[0]) ? 1 : 2 }); }));
  hits.sort((a, b) => a.s - b.s).slice(0, 30).forEach(({ r, it }) => { const li = el('li'); li.appendChild(link(it, r.name)); res.appendChild(li); });
  if (!hits.length) res.appendChild(el('li', 'hs-quiet', 'Nothing called "' + find.value.trim() + '". Try chart, payout or tasks.'));
  res.hidden = false;
}
find.addEventListener('input', search); $('#findgo').addEventListener('click', () => { find.focus({ preventScroll: true }); find.closest('.hc-find').scrollIntoView({ block: 'start', behavior: HS.calm ? 'auto' : 'smooth' }); });
find.addEventListener('keydown', (e) => { if (e.key === 'Escape') { find.value = ''; search(); } if (e.key === 'Enter') { const a = $('a', res); if (a) { e.preventDefault(); location.href = a.href; } } });
function openHash() { const d = D.getElementById('all-' + location.hash.slice(1).toLowerCase()); if (d) { d.open = true; d.scrollIntoView({ block: 'start' }); } }
W.addEventListener('hashchange', openHash);
/* Back lands where he left: the open lists, the search, the scroll */
const KEY = 'oly.homec.place';
W.addEventListener('pagehide', () => { try { sessionStorage.setItem(KEY, JSON.stringify({ y: W.scrollY, q: find.value, open: [...D.querySelectorAll('details[open]')].map((d) => d.id) })); } catch (e) { /* */ } });
function restore() {
  let p = null; try { if (performance.getEntriesByType('navigation')[0].type === 'back_forward') p = JSON.parse(sessionStorage.getItem(KEY) || 'null'); } catch (e) { /* opens at the top */ }
  if (!p) return openHash(); if (p.q) { find.value = p.q; search(); } (p.open || []).forEach((id) => { const d = D.getElementById(id); if (d) d.open = true; }); requestAnimationFrame(() => W.scrollTo(0, p.y || 0));
}

function start() {
  pages(); try { const m0 = W.REN && W.REN.last && W.REN.last.m; if (m0) M = m0; } catch (e) { /* the first 'ren:data' draws it */ }
  build(); loadFiles().then(restore); setTimeout(() => { slow = true; if (!M) drawNext(); }, 12000);
}
setInterval(() => { if (!D.hidden) build(); }, 30000);
D.addEventListener('visibilitychange', () => { if (D.hidden) return; off = goal = 0; hold = false; build(); if (Date.now() - gotT > 6e5) loadFiles(); });
if (W.OLY_ROOMS) start(); else if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', start); else start();
W.HOMEC = { ready: () => ready, items: () => LN.items, look: (h) => setGoal(h * H, true), offset: () => off, line: () => LN };
