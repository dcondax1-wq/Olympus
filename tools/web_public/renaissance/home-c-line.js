/* HOME C, THE DAY LINE: what is on it (pure: no page, no network, no storage; tests/test_home_c.py runs it in node).
 * line(x) -> { items: [{ t, end, all, kind, title, sub, href, need }], sessions: [{ a, b }], day(ms), after(ms) }
 *   market   the US cash session from the repo's holiday calendar (pythia/events.json: closed days, early closes); no calendar for a day = no
 *            market mark that day, never a guess. NQ futures reopen Sundays 6:00 PM New York.
 *   news     big releases (nq/hubs/events.json, else the model's own list)
 *   keep     each group of accounts' last day under the 7-day rule, at the last safe moment to have the bot on (3:15 PM ET; ren-live's model; the later groups from nq/week_review.json when that file
 *            is the newer word), and the pause date he set himself (trading_state.json)
 *   mine     his planner blocks, events and dated tasks; shifts; bills and dates (this phone only, nothing leaves it)
 * Times are epoch ms; screens show them on the phone's own clock. A thing with a day but no hour sits at noon and says so (all: true). */
import * as C from './plancore.js?v=6';
export const H = 36e5, DAY = 864e5;
const arr = (x) => (Array.isArray(x) ? x : []), obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {});
const short = (s) => String(s || '').replace(/\s*\([^)]*\)\s*$/, '').replace(/\bFOMC\b/g, 'Fed').trim();   /* the Data page's word */
const plural = (n, w) => n + ' ' + w + (n === 1 ? '' : 's');
export const localAt = (day, hm) => { const [y, m, d] = day.split('-').map(Number), k = C.toMin(hm) || 0; return new Date(y, m - 1, d, Math.floor(k / 60), k % 60).getTime(); };
const dayOf = (ms) => C.dayOf(new Date(ms));
let etF = null, etK = -1, etV = '';   /* one formatter for good, and one answer a minute: the line asks on every frame of a drag */
const etDay = (ms) => { const k = Math.floor(ms / 6e4); if (k === etK) return etV; try { if (!etF) etF = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }); etV = etF.format(new Date(ms)); } catch (e) { return dayOf(ms); } etK = k; return etV; };

/** one New York day of the US stock market: { known, open, a, b, why, early } */
export function market(day, cal) {
  const G = obj(obj(cal).generated), w = C.dow(day);
  if (w === 0 || w === 6) return { known: true, open: false, why: 'the weekend' };
  if (!G.from || day < G.from || day > G.to) return { known: false, open: false, why: '' };
  const ev = arr(cal.events).filter((e) => e && e.date === day);
  const hol = ev.find((e) => e.kind === 'holiday' && /markets? closed/i.test(e.title) && !/stocks trade/i.test(e.title));
  if (hol) return { known: true, open: false, why: String(hol.title).split(':')[0].replace(/^New Year.*$/, 'New Year').replace(/^Christmas Day$/, 'Christmas') };
  const early = ev.find((e) => e.kind === 'early' && C.hmOk(e.time));
  return { known: true, open: true, a: C.etEpoch(day, '09:30'), b: C.etEpoch(day, early ? early.time : '16:00'), early: !!early, why: '' };
}

/* a bill's next due day (the same rule as personal.js nextDue: a bill of the 31st goes back to the 31st) */
function nextBill(b, t) {
  if (b.every === 'once') return b.due;
  const [y, m, d0] = b.due.split('-').map(Number), dom = b.dom >= 1 && b.dom <= 31 ? b.dom : d0; let d = b.due, n = 0;
  while (d < t && n++ < 600) {
    if (b.every === 'week') d = C.addDays(d, 7);
    else { const k = b.every === 'year' ? 12 * n : n, x = new Date(y, m - 1 + k, 1); d = C.dayOf(new Date(x.getFullYear(), x.getMonth(), Math.min(dom, C.daysInMonth(x.getFullYear(), x.getMonth() + 1)))); }
  }
  return d;
}
const usd = (v) => (typeof v === 'number' && isFinite(v) && v > 0 ? '$' + v.toLocaleString('en-US', { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 }) : '');

/* the usual first hour after this release, from the repo's own count (events.json reactions: median points; 1 micro = $2 a point) */
const moveOf = (hub, e) => { const r = obj(obj(obj(hub).reactions)[e.react]); return r.m60 && r.n >= 20 ? 'NQ usually moves ' + r.m60 + ' points in the first hour, $' + r.m60 * 2 + ' on 1 micro' : ''; };

/* the 7-day trade is taken 3:33 to 3:48 PM ET, so 3:15 is the last safe moment to have the bot on (the same words as the Trading page); a short day ends
   earlier: marked at the open, to be safe, and no hour is named */
const lastSafe = (day, cal) => { const k = market(day, cal); return k.early ? k.a : C.etEpoch(day, '15:15'); };
export const needs = (day, cal) => 'Needs the bot on' + (market(day, cal).early ? ' that day' : ' before 3:15 PM ET');

export function line(x) {
  const now = x.now, holidays = [], today = dayOf(now), last = C.addDays(today, 8), until = now + 8 * DAY, items = [], sessions = [], m = x.m || null;
  const put = (o) => { if (isFinite(o.t) && (o.t > now || (o.end || 0) > now) && o.t < until) items.push({ end: 0, all: false, need: false, sub: '', ...o }); };
  /* a day with no hour: noon; the same day after noon: late in the evening, so it stays ahead of him */
  const noon = (day) => { const t = localAt(day, '12:00'); return t > now ? t : day === today ? Math.max(now + 6e4, localAt(day, '21:00')) : t; };

  /* the market */
  const e0 = etDay(now);
  for (let i = 0; i <= 8; i++) {
    const day = C.addDays(e0, i), k = market(day, x.cal);
    if (!k.open && k.known && C.dow(day) % 6 && day > today) holidays.push({ t: localAt(day, '09:30'), end: 0, all: true, need: false, kind: 'holiday', title: 'Market closed for ' + k.why, sub: 'No US stock trading that day', href: 'hubs/calendar.html' });
    if (k.open) {
      if (k.b > now) sessions.push({ a: k.a, b: k.b });
      put({ t: k.a, kind: 'market', usual: true, title: 'Market opens', sub: 'US stocks, 9:30 AM New York', href: 'trading.html' });
      put({ t: k.b, kind: 'market', usual: !k.early, title: k.early ? 'Market closes early' : 'Market closes', sub: k.early ? 'Short day before a holiday' : 'US stocks, 4:00 PM New York', href: 'trading.html' });
    }
    if (C.dow(day) === 0) put({ t: C.etEpoch(day, '18:00'), kind: 'market', usual: true, title: 'NQ futures reopen', sub: 'Sunday 6:00 PM New York', href: '../nq/terminal.html' });
  }
  /* news */
  const N = arr(obj(x.hub).events).length ? x.hub.events.filter((e) => e && e.impact === 'high') : arr(m && m.events).filter((e) => e.kind === 'news');
  for (const e of N) if (C.validDay(e.date) && C.hmOk(e.time)) put({ t: C.etEpoch(e.date, e.time), kind: 'news', title: short(e.title), sub: moveOf(x.hub, e) || 'Big news: NQ can jump on the minute', href: 'hubs/calendar.html' });

  /* the 7-day clocks */
  const k7 = m && m.k7;
  if (k7 && k7.hard) {
    const seen = new Set([k7.hard]);
    const row = (hard, n, need) => put({ t: lastSafe(hard, x.cal), kind: 'keep', title: 'Bot on by now for ' + plural(n, 'account'), sub: 'Last day for their 7-day trade', href: 'mffu.html', need });
    row(k7.hard, k7.due || k7.n, true);
    const R = obj(x.review), wk = arr(R.weeks).find((w) => w && arr(w.clock).length), heard = m.pc && m.pc.heardT || 0;
    if (wk && (R.feed_t || R.built_t || 0) >= heard - 60) {
      const by = {}; for (const c of wk.clock) if (c && C.validDay(c.hard) && c.hard > k7.hard && !seen.has(c.hard)) by[c.hard] = (by[c.hard] || 0) + 1;
      for (const d of Object.keys(by)) row(d, by[d], false);
    }
    const act = arr(m.events).find((e) => e.kind === 'own' && e.time === '15:33'); if (act && m.pc && (m.pc.state === 'flat' || m.pc.state === 'trade')) put({   /* only while the bot itself reports: a silent or unknown one promises nothing */
       t: C.etEpoch(act.date, '15:33'), kind: 'keep', title: 'Keep-alive trade', sub: '1 micro, only if the account is still quiet', href: 'mffu.html' });
  }
  const pz = obj(obj(x.trading).pause); if (C.validDay(pz.until) && (!pz.from || pz.from <= e0)) put({ t: C.etEpoch(pz.until, '00:00'), kind: 'keep', title: 'Trading pause ends', sub: 'The date you set', href: 'trading.html' });

  /* his planner */
  const st = C.normState(x.plan), tasks = C.normTasks(arr(x.tasks)), off = new Set(st.prefs.calsOff), mine = [];
  const own = (o) => { mine.push(o); put({ kind: 'plan', href: 'planner.html#daily', ...o }); };
  for (const e of C.expand(st.events, today, last)) {
    if (off.has(e.cal)) continue;
    const s = e.start ? localAt(e.occ, e.start) : noon(e.occ), en = e.start && e.end ? localAt(e.occ, e.end) : e.start ? s + H : 0;
    own({ t: s, end: en, all: !e.start, title: e.title, sub: e.loc || (e.cal === 'work' ? 'Work' : 'From your planner') });
  }
  for (let i = 0; i <= 8; i++) { const d = C.addDays(today, i); for (const f of st.prefs.fixed) if (f.kind !== 'sleep' && f.days.includes(C.dow(d))) { const s = localAt(d, f.start), e = localAt(f.end > f.start ? d : C.addDays(d, 1), f.end); own({ t: s, end: e, title: f.label, sub: 'Every week' }); } }
  for (const t of tasks) {
    if (t.done || t.status === 'someday') continue;
    if (C.validDay(t.due) && t.time) own({ t: localAt(t.due, t.time), title: t.text, sub: 'Task' });
    else if (t.block && C.validDay(t.block.day)) own({ t: localAt(t.block.day, t.block.start), end: localAt(t.block.day, t.block.end), title: t.text, sub: 'Planned block' });
    else if (C.validDay(t.due) && t.due >= today) own({ t: noon(t.due), all: true, title: t.text, sub: 'Task due this day' });
  }
  const same = (s) => mine.some((o) => Math.abs(o.t - s) < 6e4);
  for (const s of arr(obj(x.home).shifts)) if (s && isFinite(s.s) && isFinite(s.e) && !same(s.s)) put({ t: s.s, end: s.e, kind: 'plan', title: 'Work', sub: 'Your shift', href: 'personal.html#work' });
  const gg = obj(x.google); if (typeof gg.at === 'number' && now - gg.at < H && !off.has('google')) for (const e of arr(gg.events).slice(0, 600)) {
    if (!e || typeof e.t !== 'string') continue;
    if (e.ad) { if (C.validDay(e.s)) put({ t: noon(e.s), all: true, kind: 'plan', title: C.clip(e.t, 80), sub: 'Google calendar', href: 'personal.html' }); }
    else { const s = Date.parse(e.s), en = Date.parse(e.e); if (!same(s)) put({ t: s, end: en, kind: 'plan', title: C.clip(e.t, 80), sub: 'Google calendar', href: 'personal.html' }); }
  }

  /* bills and dates */
  const P = obj(x.personal), bills = new Set(), late = [];
  for (const b of arr(P.bills)) {
    if (!b || !C.validDay(b.due) || !C.clip(b.name, 40)) continue;
    const due = nextBill(b, today), name = C.clip(b.name, 40); bills.add(name.toLowerCase());
    if (due < today) { late.push({ name, amount: usd(+b.amount), due }); continue; }
    put({ t: noon(due), all: true, kind: 'bill', title: name + (usd(+b.amount) ? ' ' + usd(+b.amount) : ''), sub: b.autopay ? 'Bill, pays itself' : 'Bill due this day', href: 'personal.html#bills', need: !b.autopay && due === today });
  }
  for (const d of arr(P.dates)) if (d && C.validDay(d.date)) { let t = d.date; if (d.yearly) { t = today.slice(0, 4) + d.date.slice(4); if (t < today) t = +today.slice(0, 4) + 1 + d.date.slice(4); } if (C.validDay(t)) put({ t: noon(t), all: true, kind: 'plan', title: C.clip(d.name, 40), sub: 'Your date', href: 'personal.html#dates' }); }
  for (const r of arr(obj(x.money).recur)) {
    if (!r || !C.clip(r.label, 40) || bills.has(C.clip(r.label, 40).toLowerCase()) || !r.start) continue;
    for (let i = 0; i <= 8; i++) { const d = C.addDays(today, i), [y, mo, dd] = d.split('-').map(Number), ym = d.slice(0, 7); if (dd !== Math.min(+r.day || 1, C.daysInMonth(y, mo)) || ym < String(r.start).slice(0, 7) || (r.end && ym > String(r.end).slice(0, 7))) continue;
      put({ t: noon(d), all: true, kind: 'bill', title: C.clip(r.label, 40) + (usd(+r.usd) ? ' ' + usd(+r.usd) : ''), sub: r.kind === 'bill' ? 'Bill due this day' : 'Subscription renews', href: 'money.html' }); }
  }
  items.sort((a, b) => a.t - b.t || (b.need ? 1 : 0) - (a.need ? 1 : 0));
  return { items, week: [...items.filter((i) => !i.usual), ...holidays].sort((a, b) => a.t - b.t), sessions, late, mine: items.some((i) => i.kind === 'plan' || i.kind === 'bill') || late.length > 0 };
}

/** what the market is doing at a moment, in one line */
export function state(ms, cal, fmt) {
  const day = etDay(ms), k = market(day, cal);
  if (!k.known) return '';
  if (k.open && ms >= k.a && ms < k.b) return 'Market open until ' + fmt(k.b);
  if (k.open && ms < k.a) return 'Market opens at ' + fmt(k.a);
  if (!k.open) return 'Market closed for ' + k.why;
  return 'Market closed for the day';
}
export function span(ms) {
  const m = Math.max(0, Math.round(ms / 6e4)); if (m < 1) return 'now'; if (m < 60) return 'in ' + m + ' min';
  const h = Math.floor(m / 60), r = m % 60; if (h < 10) return 'in ' + h + ' h' + (r ? ' ' + r + ' min' : ''); if (h < 24) return 'in ' + Math.round(m / 60) + ' h';
  const d = Math.floor(Math.round(m / 60) / 24), hh = Math.round(m / 60) % 24; return 'in ' + d + (d === 1 ? ' day' : ' days') + (d < 3 && hh ? ' ' + hh + ' h' : '');
}
