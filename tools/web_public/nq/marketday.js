/* MARKET DAY (t-dataroom 2026-12-25): is NQ open now, when does it open next, and what the site's own data means for NQ today, in one line.
 * Classic script (window.MarketDay), no fetch, no DOM: Data (renaissance/data.html), Market Brain and Markets pass it their files.
 * HALTS / SHUT = CME equity index days that stop early (minutes after 00:00 ET) or do not trade, copied from engine/cme_calendar.py;
 * tests/test_market_day.py compares them. Every number comes from nq/brief.json, nq/hubs/dayplan.json and nq/news_week.json. */
(function (root) {
  'use strict';
  var HALTS = { '2026-12-24': 795, '2027-01-18': 780, '2027-02-15': 780, '2027-03-26': 555, '2027-05-31': 780, '2027-06-18': 780, '2027-07-05': 780, '2027-09-06': 780, '2027-11-25': 780, '2027-11-26': 795 };
  var SHUT = ['2026-12-25', '2027-01-01', '2027-12-24'];
  var DAY = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var OPEN = 1080, CLOSE = 1020;
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function utc(day) { var p = String(day).split('-'); return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])); }
  function add(day, n) { var d = utc(day); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
  function wd(day) { return utc(day).getUTCDay(); }
  function gap(a, b) { return Math.round((utc(b) - utc(a)) / 864e5); }
  var ET_FMT = null;   // one formatter for the page: building it is the slow part
  function et(t) {
    var p = {}; (ET_FMT = ET_FMT || new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }))
      .formatToParts(new Date(t * 1000)).forEach(function (x) { p[x.type] = x.value; });
    return { day: p.year + '-' + p.month + '-' + p.day, min: +p.hour * 60 + +p.minute };
  }
  function clock(min) { var h = Math.floor(min / 60), m = min % 60; return (h % 12 || 12) + ':' + (m < 10 ? '0' : '') + m + ' ' + (h >= 12 ? 'PM' : 'AM') + ' ET'; }
  function hm(s) { var m = /^(\d{1,2}):(\d{2})/.exec(String(s || '')); return m ? clock(+m[1] * 60 + +m[2]) : ''; }
  function nice(day) { return DAY[wd(day)].slice(0, 3) + ' ' + MON[+day.slice(5, 7) - 1] + ' ' + +day.slice(8); }
  function trades(day) { var w = wd(day); return w > 0 && w < 6 && SHUT.indexOf(day) < 0; }
  function holiday(day) {
    var k = day.slice(5); return k === '12-25' || k === '12-24' ? 'Christmas' : k === '01-01' || k === '12-31' ? 'New Year’s Day' : 'the holiday';
  }
  /** the market at t (seconds): { day, min, open, session: the trading day that is on (or the next one), why, opens: words, today: does any trading happen today } */
  function now(t) {
    var p = et(t), eve = p.min >= OPEN, s = eve ? add(p.day, 1) : p.day, end = HALTS[s] || CLOSE;
    var o = { day: p.day, min: p.min, halt: HALTS[p.day] || null, open: trades(s) && (eve || p.min < end), session: s, why: '', opens: '', opensDay: '', trades: trades(p.day) };
    if (o.open) return o;
    var n = s; if (trades(n) && !eve) n = add(n, 1);              // today's session is over: look from tomorrow's
    for (var i = 0; i < 12 && !trades(n); i++) n = add(n, 1);
    var ev = add(n, -1), d = gap(p.day, ev);
    o.session = n; o.opensDay = ev; o.opens = (d === 0 ? 'today' : DAY[wd(ev)]) + ' at ' + clock(OPEN);
    var w = wd(p.day);
    if (SHUT.indexOf(p.day) >= 0) o.why = 'holiday'; else if (o.halt && p.min >= o.halt) o.why = 'early'; else if (d === 0) o.why = 'break'; else if (w === 6 || w === 0 || w === 5) o.why = 'weekend'; else o.why = 'holiday';
    return o;
  }
  var FEEL = { calm: 'a calm', low: 'a calm', normal: 'a normal', elevated: 'a lively', high: 'a wild', extreme: 'a wild' };
  function n0(x) { return Math.round(x).toLocaleString('en-US'); }
  function usd(x) { return '$' + n0(x); }
  /** f = { brief, plan (dayplan.json), news (news_week.json) }, any may be missing. -> { state, kicker, line, note, facts: [{ v, k, when }] } */
  function verdict(f, t) {
    f = f || {}; var m = now(t), b = f.brief || {}, mk = b.market || {}, pd = mk.prior_day || {}, vx = mk.vxn || {}, facts = [], x;
    var last = num(mk.last), move = num(vx.day_move_pts), age = vx.date ? gap(vx.date, m.day) : 99, plan = f.plan && f.plan.plan && f.plan.plan.day === m.session ? f.plan : null;
    if (age > 6 || age < 0) move = null;                         // an old reading is never today's
    var range = null; if (plan) { x = (plan.today || []).filter(function (r) { return r && /^NY RTH range$/.test(r.k); })[0]; x = x && /^([\d,]+) pts/.exec(x.v || ''); if (x) range = +x[1].replace(/,/g, ''); }
    var ev = ((f.news && f.news.events) || []).filter(function (e) { return e && e.impact === 'high' && e.date >= m.day && (e.date > m.day || !e.time || +e.time.slice(0, 2) * 60 + +e.time.slice(3, 5) > m.min); })
      .sort(function (a, c) { return (a.date + a.time) < (c.date + c.time) ? -1 : 1; })[0] || null;
    var barsDay = String((b.data && b.data.bars_to) || pd.day || '').slice(0, 10), barsHm = String((b.data && b.data.bars_to) || '').slice(11, 16);
    if (last != null) facts.push({ v: last.toLocaleString('en-US', { minimumFractionDigits: 2 }), k: 'NQ last on file', when: barsDay ? nice(barsDay) + (barsHm ? ', ' + hm(barsHm) : '') : '' });
    if (range != null) facts.push({ v: n0(range) + ' pts', k: usd(range * 2) + ' per MNQ', when: 'New York range forecast, ' + nice(m.session) });
    else if (move != null) facts.push({ v: '±' + n0(move) + ' pts', k: usd(move * 2) + ' per MNQ', when: 'one-day move, VXN ' + nice(vx.date) });
    if (ev) facts.push({ v: nice(ev.date).slice(4), k: String(ev.title).replace(/\s*\(.*\)$/, ''), when: DAY[wd(ev.date)].slice(0, 3) + (ev.time ? ', ' + hm(ev.time) : '') });
    var line, size = range != null ? 'a range of about ' + n0(range) + ' points' : move != null ? 'a move of about ' + n0(move) + ' points' : '';
    if (!m.open && m.why !== 'break') {
      line = m.why === 'early' ? 'NQ closed early for ' + holiday(m.day) + '. Nothing to trade until ' + m.opens + '.'
        : m.why === 'holiday' ? 'NQ is closed for ' + holiday(m.day) + '. Nothing to trade until ' + m.opens + '.' : 'NQ is closed for the weekend. It opens ' + m.opens + '.';
    } else if (ev && ev.date === m.session) line = ev.title.replace(/\s*\(.*\)$/, '') + ' at ' + hm(ev.time) + ': expect the big NQ move around it' + (size ? ', on a day worth ' + size.replace(/^a (range|move) of /, '') : '') + '.';
    else if (size) line = 'Expect ' + (FEEL[vx.band] || 'a') + ' day: ' + size + '. Up or down is a coin flip.';
    else line = 'No fresh read of NQ yet' + (barsDay ? ': the newest data is from ' + nice(barsDay) : '') + '.';
    if (m.open && HALTS[m.session]) line += ' It stops early, at ' + clock(HALTS[m.session]) + '.';
    var note = [], hi = num(pd.high), lo = num(pd.low), dn = pd.day ? DAY[wd(pd.day)] : '';
    if (last != null && hi != null && lo != null && hi > lo && pd.day === barsDay) {
      var k = (last - lo) / (hi - lo);
      note.push('NQ was last ' + (k > 0.85 ? n0(hi - last) + ' point' + (Math.round(hi - last) === 1 ? '' : 's') + ' under ' + dn + '’s high' : k < 0.15 ? n0(last - lo) + ' point' + (Math.round(last - lo) === 1 ? '' : 's') + ' above ' + dn + '’s low' : 'in the middle of ' + dn + '’s range') + '.');
    }
    if (!m.open && m.why !== 'break' && move != null) note.push('When it opens, options price ' + (FEEL[vx.band] || 'a') + ' ' + n0(move) + '-point day.');
    return { state: m.open ? 'open' : 'closed', kicker: 'NQ today · ' + nice(m.day), line: line, note: note.join(' '), facts: facts, now: m };
  }
  var api = { HALTS: HALTS, SHUT: SHUT, now: now, verdict: verdict, nice: nice, clock: clock, hm: hm, et: et };
  root.MarketDay = api; if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
