/* DASH v6 lane "ports" (dash-ports 2026-12-03): the DATA PORTS section. Every feed the dashboard and the bot depend on, as a living
   patch-bay: one port per feed with a status LED (live / late / STALE / down / unknown), its age, the last value in plain words, the
   expected cadence, an arrival sparkline when the channel keeps history (the PC's ntfy topics), and on tap what it feeds + why it matters.
   window.NQX.ports = { mount(el, ctx), core }. ctx = the frame's default ctx (ctx.feed.json(url) -> Promise<json|null>, ctx.feed.pc =
   window.NQ_FEED); every input can also be handed in (ctx.raw) for the lab + tests. GET only, textContent only, no storage, no ids.
   Truth: a port's state comes ONLY from the date the file itself carries, judged against its known cadence (sources in CADENCE notes);
   no date = "unknown", never green. A failed fetch = "down". 3D: NQX.gl.view(el, setup) when the shared engine is there (one context for the
   page), else the SVG patch-bay poster (also the reduced-motion / no-WebGL look). */
(function () {
  'use strict';
  var W = window, D = document, SVGNS = 'http://www.w3.org/2000/svg';
  var NQX = W.NQX = W.NQX || {};

  // ------------------------------------------------------------------ time (ET, CME trading days)
  // CME equity futures full-day closures 2026 (an early close still counts as a session).
  var HOLI = { '2026-01-01': 1, '2026-01-19': 1, '2026-02-16': 1, '2026-04-03': 1, '2026-05-25': 1, '2026-06-19': 1, '2026-07-03': 1,
    '2026-09-07': 1, '2026-11-26': 1, '2026-12-25': 1, '2027-01-01': 1 };
  var FMT = null;
  function et(ms) {
    if (!FMT) FMT = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false });
    var p = {}; FMT.formatToParts(new Date(ms)).forEach(function (x) { p[x.type] = x.value; });
    var h = +p.hour % 24;
    return { day: p.year + '-' + p.month + '-' + p.day, h: h, m: +p.minute, hm: h + (+p.minute) / 60 };
  }
  function dUTC(day) { var a = day.split('-'); return Date.UTC(+a[0], +a[1] - 1, +a[2]); }
  function addDays(day, n) { return new Date(dUTC(day) + n * 864e5).toISOString().slice(0, 10); }
  function isTD(day) { var wd = new Date(dUTC(day)).getUTCDay(); return wd > 0 && wd < 6 && !HOLI[day]; }
  function prevTD(day) { var d = addDays(day, -1), i = 0; while (!isTD(d) && i++ < 10) d = addDays(d, -1); return d; }
  function lastTDonOrBefore(day) { var d = day, i = 0; while (!isTD(d) && i++ < 10) d = addDays(d, -1); return d; }
  // trading days after `from` up to and including `to` (0 when from >= to)
  function behind(from, to) {
    if (!from || !to || from >= to) return 0;
    var n = 0, d = addDays(from, 1), i = 0;
    while (d <= to && i++ < 400) { if (isTD(d)) n++; d = addDays(d, 1); }
    return n;
  }
  // the session a "for today" file should be for (brief, liquidity map, bias, calendar): today once its build hour has passed
  function dueToday(now, readyH) { var e = et(now); return isTD(e.day) && e.hm >= readyH ? e.day : isTD(e.day) ? prevTD(e.day) : lastTDonOrBefore(e.day); }
  // the last CLOSED session (data through the close: VIX, regime, trades upload, reviews): today after 17:00 ET, else the one before
  function lastClose(now) { var e = et(now); return isTD(e.day) && e.hm >= 17 ? e.day : isTD(e.day) ? prevTD(e.day) : lastTDonOrBefore(e.day); }

  // any date-ish value -> { ms, day (ET) }; 'YYYY-MM-DD' alone = that day, no clock
  function when(v) {
    if (v == null || v === '' || v === false) return null;
    if (typeof v === 'number' && isFinite(v) && v > 0) { var ms = v < 1e12 ? v * 1000 : v; return { ms: ms, day: et(ms).day }; }
    var s = String(v).trim(), m;
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return { ms: null, day: s };
    if ((m = /^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::\d{2})?\s*ET$/.exec(s))) return { ms: etMs(m[1], +m[2], +m[3]), day: m[1], clock: m[2] + ':' + m[3] };
    if ((m = /^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)\s*UTC$/.exec(s))) s = m[1] + 'T' + m[2] + 'Z';
    var t = Date.parse(s);
    if (isFinite(t)) return { ms: t, day: et(t).day };
    return /^\d{4}-\d{2}-\d{2}/.test(s) ? { ms: null, day: s.slice(0, 10) } : null;
  }
  // an ET wall clock -> epoch ms (tries EST then EDT, keeps the one that reads back as the same ET hour)
  function etMs(day, h, mi) {
    for (var off = 5; off >= 4; off--) { var t = dUTC(day) + (h + off) * 3600e3 + mi * 60e3, e = et(t); if (e.day === day && e.h === h) return t; }
    return dUTC(day) + (h + 5) * 3600e3 + mi * 60e3;
  }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function dayLabel(day) { if (!day) return ''; var a = day.split('-'); return MON[+a[1] - 1] + ' ' + (+a[2]); }
  function ago(sec) {
    if (sec == null || !isFinite(sec)) return '';
    sec = Math.max(0, Math.round(sec));
    return sec < 90 ? sec + ' s' : sec < 5400 ? Math.round(sec / 60) + ' min' : sec < 172800 ? Math.round(sec / 3600) + ' h' : Math.round(sec / 86400) + ' days';
  }
  function isObj(x) { return !!x && typeof x === 'object' && !Array.isArray(x); }
  function num(v) { return v == null || v === '' || !isFinite(+v) ? null : +v; }
  function words(s, n) { s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); var w = s.split(' '); return w.length > n ? w.slice(0, n).join(' ') + '…' : s; }
  // privacy: never a hidden bot or an account id in a value line
  function clean(s) {
    s = String(s == null ? '' : s);
    if (/blitz|acctc|acctrb/i.test(s)) return '';
    return s.replace(/\b[A-Z]{2,}[A-Z0-9_-]*?(\d{4,})\b/g, '…').replace(/@\S+/g, '');
  }

  // ------------------------------------------------------------------ the ports (fixed order = the patch-bay layout)
  // cadence notes cite where the rhythm is written down; "unknown" says so and is judged as daily.
  var PORTS = [
    { id: 'pc', name: 'PC status', short: 'PC', src: 'ntfy le-live', cadence: 'every 15 min', kind: 'stream',
      feeds: 'Command, Accounts, System: live money, armed state, the bot\'s verdict.',
      why: 'If it goes quiet, nothing on the phone is live: the PC may be off or asleep.' },
    { id: 'bars', name: 'Chart posts', short: 'BARS', src: 'ntfy le-bars', cadence: 'every 15 min', kind: 'stream',
      feeds: 'Trade chart + cockpit: the last NQ 5-min bars and open trades.',
      why: 'Without them the chart is frozen at the last post.' },
    { id: 'nt', name: 'NinjaTrader', short: 'NT', src: 'PC post (ck.nt); System shows one line from health()', cadence: 'with each PC post', kind: 'stream',
      feeds: 'The bot\'s orders: every live trade goes through it.',
      why: 'Closed or disconnected = no trades, whatever the signals say.' },
    { id: 'ticks', name: 'Tick recorder', short: 'TICKS', src: 'PC post (tr: engine/tickrec)', cadence: 'each session (NinjaTrader ticks)', kind: 'daily',
      feeds: 'Order-flow research: the tick days behind the order-flow studies.',
      why: 'Missed days leave holes no one can record later.' },
    { id: 'home', name: 'home.json', short: 'HOME', src: 'home.json', cadence: 'each site build (no fixed clock)', kind: 'daily', unknown: true,
      feeds: 'The first paint of every tab: accounts, board, goals.',
      why: 'An old build means first-paint numbers are old until the PC post lands.' },
    { id: 'brief', name: 'Morning brief', short: 'BRIEF', src: 'nq/brief.json', cadence: 'each morning before 08:00 ET', kind: 'daily',
      feeds: 'Command + Market: the day\'s levels, news and headline.',
      why: 'Old levels point at yesterday\'s market.' },
    { id: 'econ', name: 'Econ calendar', short: 'ECON', src: 'nq/econ_calendar.json', cadence: 'each morning ~08:50 ET', kind: 'daily',
      feeds: 'Market + the news-day guard: CPI, jobs, FOMC days.',
      why: 'A missed news day can put a trade into a 500-pt candle.' },
    { id: 'week', name: 'Week ahead', short: 'WEEK', src: 'nq/weekahead.json', cadence: 'each Sunday', kind: 'week',
      feeds: 'Market + Journal: the week\'s plan and reminders.',
      why: 'Last week\'s plan reads as this week\'s.' },
    { id: 'liq', name: 'Liquidity map', short: 'LIQ', src: 'nq/hubs/liquidity.json', cadence: 'each session (after the close)', kind: 'daily',
      feeds: 'Brain + Market: where dealers want price, the likely draw.',
      why: 'Old levels = wrong draw targets.' },
    { id: 'vol', name: 'VIX · regime · bias', short: 'VOL', src: 'nq/ports.json + lit_regime.json + bias.json', cadence: 'each session', kind: 'daily',
      feeds: 'Brain + Market: VIX band (sets the target), the LIT regime, the day bias.',
      why: 'The VIX band picks the take-profit: an old band can mean the wrong target.' },
    { id: 'trades', name: 'trades.json', short: 'TRADES', src: 'trading/trades.json', cadence: 'daily upload (tools/live_trades.py)', kind: 'daily',
      feeds: 'Journal + Perf: every real trade per account.',
      why: 'Missing days = the record and $ per month undercount.' },
    { id: 'review', name: 'Week review', short: 'REVIEW', src: 'nq/week_review.json', cadence: 'unknown (judged as daily)', kind: 'daily', unknown: true,
      feeds: 'Journal + Perf: the weekly scorecards.',
      why: 'An old review misses this week\'s trades.' },
    { id: 'health', name: 'Data health', short: 'HEALTH', src: 'nq/data_health.json', cadence: 'nightly (tools/data_pull.py)', kind: 'daily',
      feeds: 'System + research: are the NQ / ES / VIX bar files complete?',
      why: 'Gaps in the bars make every backtest number wrong.' },
    { id: 'roll', name: 'Contract roll', short: 'ROLL', src: 'nq/december.json (summary.roll_day)', cadence: 'quarterly (Mar / Jun / Sep / Dec)', kind: 'event',
      feeds: 'Chart + bot: which NQ contract month the bars and orders use.',
      why: 'Around the roll the old month thins out: wrong month = bad fills.' },
    { id: 'site', name: 'Site build', short: 'SITE', src: 'sw.js', cadence: 'each publish (no fixed clock)', kind: 'site',
      feeds: 'Every page: the app version the phone runs.',
      why: 'An old version can hide a fix that already shipped.' }
  ];

  var RANK = { down: 4, stale: 3, late: 2, warn: 2, unknown: 1, live: 0 };
  var LABEL = { live: 'LIVE', late: 'LATE', warn: 'CHECK', stale: 'STALE', down: 'DOWN', unknown: 'NO DATE' };
  var STREAM_LIVE = 35 * 60, STREAM_LATE = 3 * 3600;   // = pchealth_core FRESH_S / LATE_S (the PC posts every 15 min)

  function byDays(n) { return n <= 0 ? 'live' : n === 1 ? 'late' : 'stale'; }
  function stream(tS, nowS, every) {
    if (tS == null) return { state: 'down' };
    var a = nowS - tS, live = every ? Math.max(STREAM_LIVE, 2.4 * every) : STREAM_LIVE;
    return { state: a <= live ? 'live' : a <= STREAM_LATE ? 'late' : 'stale', age: a };
  }
  // one port's verdict for a "daily" file: its day vs the day it should carry
  function daily(w, due, missing) {
    if (missing) return { state: 'down' };
    if (!w) return { state: 'unknown' };
    var n = behind(w.day, due);
    return { state: byDays(n), behind: n, day: w.day };
  }
  function postT(L) { var r = isObj(L) && isObj(L.reporter) ? num(L.reporter.t) : null; return r || (isObj(L) ? num(L.t) : null); }

  // raw = { lite, bars, dec, home, brief, econ, week, liq, vol, regime, bias, trades, review, health, site:{ver, ms}, arrivals:{pc:[s..], bars:[s..]} }
  // a key that is present but null = that fetch failed (down); undefined = not asked.
  function evaluate(raw, nowMs) {
    raw = raw || {};
    var now = nowMs || Date.now(), nowS = now / 1000, out = [];
    var dueAm = function (h) { return dueToday(now, h); }, close = lastClose(now);
    PORTS.forEach(function (P) {
      var r = { id: P.id, name: P.name, short: P.short, src: P.src, cadence: P.cadence, feeds: P.feeds, why: P.why, unknownCadence: !!P.unknown,
        state: 'unknown', value: '', date: '', age: null, notes: [], arrivals: (raw.arrivals && raw.arrivals[P.id]) || null };
      var v, L = raw.lite;
      try {
        if (P.id === 'pc') {
          var t = postT(L), s = stream(t, nowS, isObj(L) ? num(L.every_s) : null);
          r.state = L === undefined ? 'unknown' : s.state; r.age = s.age;
          if (t) r.date = dayLabel(et(t * 1000).day);
          var ck = isObj(L) && isObj(L.ck) ? L.ck : {}, rep = isObj(L) && isObj(L.reporter) ? L.reporter : {};
          var srv = ck.srv != null ? !!ck.srv : rep.server != null ? !!rep.server : null;
          r.value = !L ? 'No post from the PC reached the phone.' : srv === false ? 'Bot server not answering.' : srv ? 'Bot server answers.' : 'Post received; bot state not sent.';
        } else if (P.id === 'nt') {
          var tn = postT(L), sn = stream(tn, nowS, null), nt = isObj(L) && isObj(L.ck) && Array.isArray(L.ck.nt) ? L.ck.nt : null;
          var rn = isObj(L) && isObj(L.reporter) ? L.reporter.nt : null;
          r.age = sn.age;
          if (!L) { r.state = L === undefined ? 'unknown' : 'down'; r.value = 'No PC post: NinjaTrader state unknown.'; }
          else if (!nt && rn == null) { r.state = 'unknown'; r.value = 'The PC did not say.'; }
          else {
            var run = nt ? nt[0] : rn ? 1 : 0, conn = nt ? nt[1] : rn ? 1 : 0, auto = nt ? nt[2] : null;
            r.value = run === 0 ? 'NinjaTrader is closed.' : conn === 0 ? 'Running, not connected.' : auto === 0 ? 'Running + connected; connect-on-startup off.' : 'Running + connected.';
            r.state = run === 0 || conn === 0 ? 'down' : sn.state !== 'live' ? sn.state : auto === 0 ? 'warn' : 'live';   // auto off = amber, as pchealth_core   // an old post = old news about NT
            if (sn.state !== 'live' && run !== 0 && conn !== 0) r.value += ' (as of the last post)';
            var bt = isObj(raw.bars) ? num(raw.bars.rt) || num(raw.bars.t) : null;
            if (bt) r.notes.push('Last bar post: ' + ago(nowS - bt) + ' ago.');
          }
        } else if (P.id === 'bars') {
          var B = raw.bars, tb = isObj(B) ? num(B.rt) || num(B.t) : null, sb = stream(tb, nowS, null);
          r.state = B === undefined ? 'unknown' : sb.state; r.age = sb.age;
          if (tb) r.date = dayLabel(et(tb * 1000).day);
          var nb = isObj(B) && Array.isArray(B.b) ? B.b.length : isObj(B) && Array.isArray(B.bars) ? B.bars.length : null;
          r.value = !B ? 'No chart post reached the phone.' : nb ? nb + ' bars in the last post.' : 'Last chart post received.';
        } else if (P.id === 'home') {
          v = raw.home; var wh = isObj(v) ? when(v.built) : null, dh = daily(wh, dueAm(9), v === null);
          r.state = v === undefined ? 'unknown' : dh.state; fill(r, wh, now);
          r.value = v === null ? 'home.json did not load.' : wh ? 'Built ' + dayLabel(wh.day) + (wh.ms ? ' ' + clock(wh.ms) : '') + '.' : 'No build time on it.';
        } else if (P.id === 'brief') {
          v = raw.brief; var wb = isObj(v) ? when(v.day || v.built_at) : null, db = daily(wb, dueAm(8), v === null);
          r.state = v === undefined ? 'unknown' : db.state; fill(r, isObj(v) && v.built_at ? when(v.built_at) : wb, now); if (wb) r.date = dayLabel(wb.day);
          var pd = isObj(v) && isObj(v.market) && isObj(v.market.prior_day) ? v.market.prior_day.day : null;
          r.value = v === null ? 'brief.json did not load.' : isObj(v) ? 'Brief for ' + dayLabel(wb && wb.day) + (pd ? '; levels from ' + dayLabel(pd) + ' bars' : '') + '.' : '';
          if (isObj(v) && isObj(v.data) && v.data.bars_to) r.notes.push('Bars in it end ' + v.data.bars_to + ' ET.');
        } else if (P.id === 'econ') {
          v = raw.econ; var we = isObj(v) ? when(v.built) : null, de = daily(we, dueAm(9), v === null);
          r.state = v === undefined ? 'unknown' : de.state; fill(r, we, now);
          var ev = isObj(v) && Array.isArray(v.events) ? v.events : [], hi = ev.filter(function (e) { return isObj(e) && /high/i.test(String(e.impact || e.tier || e.level || '')); }).length;
          r.value = v === null ? 'econ_calendar.json did not load.' : isObj(v) ? ev.length + ' events ' + dayLabel(v.from) + '–' + dayLabel(v.to) + (hi ? ', ' + hi + ' high' : '') + '.' : '';
        } else if (P.id === 'week') {
          v = raw.week; var today = et(now).day;
          if (v === null) { r.state = 'down'; r.value = 'weekahead.json did not load.'; }
          else if (isObj(v) && v.start && v.end) {
            // covers Mon..Fri; the next one is due by Sunday: a Sat/Sun after `end` is still fine
            var ok = today >= v.start && (today <= v.end || behind(v.end, today) === 0);
            r.state = ok ? 'live' : 'stale'; r.date = dayLabel(v.start); r.value = 'Plan for ' + dayLabel(v.start) + '–' + dayLabel(v.end) + '.';
            fill(r, when(v.made), now); r.date = dayLabel(v.start);
          } else if (v !== undefined) { r.state = 'unknown'; r.value = 'No week dates on it.'; }
        } else if (P.id === 'liq') {
          v = raw.liq; var wl = isObj(v) ? when(v.for_session || v.asof) : null, dl = daily(wl, dueAm(0), v === null);
          r.state = v === undefined ? 'unknown' : dl.state; fill(r, isObj(v) ? when(v.asof) : null, now); if (wl) r.date = dayLabel(wl.day);
          r.value = v === null ? 'liquidity.json did not load.' : isObj(v) ? 'Map for the ' + dayLabel(wl && wl.day) + ' session' + (num(v.price) ? ' at ' + fmtPx(v.price) : '') + '.' : '';
        } else if (P.id === 'vol') {
          // three files, one port: the worst one decides; each keeps its own date (the owner sees which part is old)
          var parts = [], vol = isObj(raw.vol) && isObj(raw.vol.vol) ? raw.vol.vol : null;
          var wv = vol ? when(vol.vix_date || vol.date) : null, wr = isObj(raw.regime) ? when(raw.regime.asof) : null, wbi = isObj(raw.bias) ? when(raw.bias.day) : null;
          if (raw.vol !== undefined) parts.push({ k: 'VIX', w: wv, d: daily(wv, close, raw.vol === null), txt: vol && num(vol.vix) != null ? 'VIX ' + (+vol.vix).toFixed(1) + (vol.band ? ' ' + vol.band : '') : 'VIX' });
          if (raw.regime !== undefined) parts.push({ k: 'Regime', w: wr, d: daily(wr, close, raw.regime === null), txt: isObj(raw.regime) && raw.regime.regime ? 'regime ' + raw.regime.regime : 'regime' });
          if (raw.bias !== undefined) parts.push({ k: 'Bias', w: wbi, d: daily(wbi, dueAm(8), raw.bias === null), txt: isObj(raw.bias) && raw.bias.bias ? 'bias ' + String(raw.bias.bias).toLowerCase() + (raw.bias.placeholder ? ' (placeholder)' : '') : 'bias' });
          var worst = 'live'; parts.forEach(function (p) { if (RANK[p.d.state] > RANK[worst]) worst = p.d.state; });
          r.state = parts.length ? worst : 'unknown';
          r.value = parts.map(function (p) { return p.txt; }).join(' · ');
          r.parts = parts.map(function (p) { return { k: p.k, state: p.d.state, date: p.w ? dayLabel(p.w.day) : '' }; });
          var oldest = parts.filter(function (p) { return p.w; }).sort(function (a, b) { return a.w.day < b.w.day ? -1 : 1; })[0];
          r.date = oldest ? dayLabel(oldest.w.day) : '';
          if (oldest) r.age = (now - (dUTC(oldest.w.day) + 21 * 3600e3)) / 1000;   // ~16:00 ET of that day
        } else if (P.id === 'trades') {
          v = raw.trades; var up = isObj(v) && isObj(v.upto) ? v.upto : {}, last = null;
          Object.keys(up).forEach(function (k) { if (/^live/.test(k) && up[k] && (!last || up[k] > last)) last = up[k]; });
          var wt = last ? { day: last, ms: null } : null, dt = daily(wt, close, v === null);
          r.state = v === undefined ? 'unknown' : dt.state; if (wt) { r.date = dayLabel(last); r.age = (now - (dUTC(last) + 21 * 3600e3)) / 1000; }
          r.value = v === null ? 'trades.json did not load.' : last ? 'Live trades stop at ' + dayLabel(last) + (num(v.n) ? ' (' + v.n + ' rows)' : '') + '.' : 'No live trade dates in it.';
          if (isObj(v) && v.built_from) r.notes.push('File built from the ' + v.built_from + ' upload.');
        } else if (P.id === 'review') {
          v = raw.review; var wv2 = isObj(v) ? when(v.today || v.built) : null, dv = daily(wv2, close, v === null);
          r.state = v === undefined ? 'unknown' : dv.state; fill(r, isObj(v) ? when(v.built_t || v.built) : null, now); if (wv2) r.date = dayLabel(wv2.day);
          r.value = v === null ? 'week_review.json did not load.' : isObj(v) ? (Array.isArray(v.weeks) ? v.weeks.length + ' weeks' : 'Review') + ' through ' + dayLabel(wv2 && wv2.day) + '.' : '';
        } else if (P.id === 'health') {
          v = raw.health; var wd = isObj(v) ? when(v.built_t || v.built) : null, dd = daily(wd, dueAm(9), v === null);
          r.state = v === undefined ? 'unknown' : dd.state; fill(r, wd, now);
          r.value = v === null ? 'data_health.json did not load.' : isObj(v) ? (v.status ? String(v.status).toUpperCase() + ': ' : '') + words(clean(v.say || ''), 10) : '';
          if (isObj(v) && v.status === 'red' && r.state === 'live') r.state = 'late';   // the file is fresh but says the bars are broken
        } else if (P.id === 'ticks') {
          var tr = isObj(L) && isObj(L.tr) ? L.tr : null;
          if (!L) { r.state = L === undefined ? 'unknown' : 'down'; r.value = 'No PC post: recorder state unknown.'; }
          else if (!tr) { r.state = 'unknown'; r.value = 'The PC did not send it.'; }
          else {
            var wtr = tr.l ? when(tr.l) : null, dtr = daily(wtr, close, false);
            r.state = tr.on === false ? 'down' : wtr ? dtr.state : 'unknown';
            if (r.state === 'live' && (num(tr.e) || num(tr.h))) r.state = 'warn';
            if (wtr) { r.date = dayLabel(wtr.day); r.age = (now - (dUTC(wtr.day) + 21 * 3600e3)) / 1000; }
            r.value = (tr.on === false ? 'OFF' : 'Recording') + (num(tr.d) != null ? ': ' + tr.d + ' tick days' : '') + (wtr ? ', last ' + dayLabel(wtr.day) : '') +
              (num(tr.h) ? ', ' + tr.h + ' holes' : '') + (num(tr.e) ? ', ' + tr.e + ' errors' : '') + '.';
          }
        } else if (P.id === 'roll') {
          v = raw.dec; var rd = isObj(v) && isObj(v.summary) ? String(v.summary.roll_day || '') : '';
          if (v === null) { r.state = 'down'; r.value = 'december.json did not load.'; }
          else if (/^\d{4}-\d{2}-\d{2}$/.test(rd)) {
            var tday = et(now).day, dl = Math.round((dUTC(rd) - dUTC(tday)) / 864e5);
            r.state = dl >= 0 && dl <= 3 ? 'warn' : 'live'; r.date = dayLabel(rd);
            r.value = dl < 0 ? 'Rolled on ' + dayLabel(rd) + ': front month now.' : dl === 0 ? 'Roll day is TODAY.' : 'Roll on ' + dayLabel(rd) + ': in ' + dl + ' day' + (dl === 1 ? '' : 's') + '.';
            fill(r, when(v.made), now); r.date = dayLabel(rd);
          } else if (v !== undefined) { r.state = 'unknown'; r.value = 'No roll day in it.'; }
        } else if (P.id === 'site') {
          v = raw.site;
          if (v === null) { r.state = 'down'; r.value = 'Could not read the app version.'; }
          else if (isObj(v)) {
            r.state = v.ver ? 'live' : 'unknown'; r.value = v.ver ? 'App ' + v.ver + (v.ms ? ', published ' + ago((now - v.ms) / 1000) + ' ago' : '') + '.' : 'No version found.';
            if (v.ms) { r.age = (now - v.ms) / 1000; r.date = dayLabel(et(v.ms).day); }
          }
        }
      } catch (e) { r.state = 'unknown'; r.value = 'Could not read this feed.'; }
      r.value = clean(r.value);
      r.label = LABEL[r.state] + (r.state === 'stale' && r.date ? ' · ' + r.date : '');
      out.push(r);
    });
    return out;
  }
  function fill(r, w, now) { if (!w) return; r.date = dayLabel(w.day); r.day = r.day || w.day; if (w.ms) r.age = (now - w.ms) / 1000; }
  function clock(ms) { var e = et(ms); return (e.h < 10 ? '0' : '') + e.h + ':' + (e.m < 10 ? '0' : '') + e.m + ' ET'; }
  function fmtPx(p) { return (+p).toLocaleString('en-US', { maximumFractionDigits: 2 }); }

  function score(list) {
    var c = { live: 0, late: 0, warn: 0, stale: 0, down: 0, unknown: 0 };
    list.forEach(function (p) { c[p.state]++; });
    return { live: c.live, total: list.length, counts: c, worst: list.reduce(function (w, p) { return RANK[p.state] > RANK[w] ? p.state : w; }, 'live') };
  }

  // ------------------------------------------------------------------ fetching
  function getJson(ctx, u) {
    var F = ctx && ctx.feed && typeof ctx.feed.json === 'function' ? ctx.feed.json : null;
    var p = F ? F(u) : (typeof fetch === 'function' ? fetch(u, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }) : Promise.resolve(null));
    return Promise.resolve(p).then(function (x) { return x == null ? null : x; }, function () { return null; });
  }
  function siteVer() {
    return fetch('../sw.js', { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) return null;
      var lm = Date.parse(r.headers.get('last-modified') || '');
      return r.text().then(function (t) { var m = /CACHE\s*=\s*'le-public-(v\d+)'/.exec(t); return { ver: m ? m[1] : null, ms: isFinite(lm) ? lm : null }; });
    }).catch(function () { return null; });
  }
  function pcLite(ctx) {
    var F = (ctx && ctx.feed && ctx.feed.pc) || W.NQ_FEED;
    if (F && typeof F.cached === 'function') { var c = F.cached(); if (c) return Promise.resolve(c); }
    if (F && typeof F.latest === 'function') return Promise.race([F.latest().catch(function () { return null; }), wait(9000)]);
    if (W.PC_FEED && W.PC_FEED.fetchLatest) return Promise.race([W.PC_FEED.fetchLatest({ feedUrl: '../status_feed.json' }).catch(function () { return null; }), wait(9000)]);
    return Promise.resolve(null);
  }
  function wait(ms) { return new Promise(function (r) { setTimeout(function () { r(null); }, ms); }); }
  // the ntfy channels keep 12 h: one read of each topic gives the newest chart post + when every post arrived (server time, kinds only)
  function topicUrl(feed, topic, since) {
    var base = String(feed.ntfy || 'https://ntfy.sh').replace(/\/+$/, '');
    if (!/^https:\/\//.test(base) || !/^[A-Za-z0-9_-]{1,80}$/.test(String(topic || ''))) return null;
    return base + '/' + encodeURIComponent(topic) + '/json?poll=1&since=' + since;
  }
  function readTopic(url, kinds) {
    if (!url) return Promise.resolve(null);
    return Promise.race([fetch(url, { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : null; }).catch(function () { return null; }), wait(12000)]).then(function (txt) {
      if (txt == null) return null;
      var times = [], newest = null, nT = -1;
      String(txt).split('\n').forEach(function (line) {
        if (!line.trim()) return;
        var m, j; try { m = JSON.parse(line); } catch (e) { return; }
        if (!isObj(m) || (m.event && m.event !== 'message') || typeof m.message !== 'string') return;
        try { j = JSON.parse(m.message); } catch (e) { return; }
        if (!isObj(j) || kinds.indexOf(j.kind) < 0) return;
        var t = num(m.time); if (t) times.push(t);
        if (t && t >= nT) { nT = t; newest = j; if (!j.rt) j.rt = t; }
      });
      return { times: times.sort(), newest: newest };
    });
  }
  var CACHE = { p: null, at: 0, s: null, sat: 0 };
  function loadShared(ctx) {
    if (CACHE.p && Date.now() - CACHE.at < 60000) return CACHE.p;
    CACHE.at = Date.now(); CACHE.p = load(ctx); return CACHE.p;
  }
  function streamsShared(ctx) {
    if (CACHE.s && Date.now() - CACHE.sat < 60000) return CACHE.s;
    CACHE.sat = Date.now(); CACHE.s = loadStreams(ctx); return CACHE.s;
  }
  // the Command tile (frame): the SAME model as the section. {live, total, worst: {name, ageS} | null, t}; nothing known = nulls
  function health(ctx) {
    ctx = ctx || {};
    return loadShared(ctx).then(function (raw) {
      // the section's 12 h read when it already ran, else only the newest chart post (since=latest, a few KB: the Command screen stays light)
      var sp = CACHE.s && Date.now() - CACHE.sat < 60000 ? CACHE.s : getJson(ctx, '../status_feed.json').then(function (feed) {
        if (!isObj(feed) || !feed.topic) return null;
        return readTopic(topicUrl(feed, feed.bars_topic || feed.topic + '-bars', 'latest'), ['le-bars']).then(function (x) { return { bars: x ? x.newest : null }; });
      });
      return sp.then(function (s) { return s; }, function () { return null; }).then(function (s) {
        var r = {}; Object.keys(raw).forEach(function (k) { r[k] = raw[k]; });
        r.bars = s && s.bars ? s.bars : null;
        var list = evaluate(r, ctx.now ? +ctx.now : Date.now()), known = list.filter(function (p) { return p.state !== 'unknown'; });
        if (!known.length) return { live: null, total: null, worst: null, t: Date.now() };
        var sc = score(list), w = null;
        list.forEach(function (p) { if (p.state !== 'live' && (!w || RANK[p.state] > RANK[w.state])) w = p; });
        return { ports: list.map(function (p) { return { id: p.id, name: p.name, state: p.state, label: p.label, value: p.value, ageS: p.age != null ? Math.round(p.age) : null }; }),
          live: sc.live, total: sc.total, worst: w ? { name: w.name, ageS: w.age != null ? Math.round(w.age) : null, state: w.state, label: w.label } : null, t: Date.now() };
      });
    }, function () { return { live: null, total: null, worst: null, t: Date.now() }; });
  }
  function load(ctx) {
    var J = function (u) { return getJson(ctx, u); };
    var jobs = {
      home: J('../home.json'), brief: J('brief.json'), econ: J('econ_calendar.json'), week: J('weekahead.json'), liq: J('hubs/liquidity.json'),
      vol: J('ports.json'), regime: J('lit_regime.json'), bias: J('bias.json'), trades: J('../trading/trades.json'), review: J('week_review.json'),
      health: J('data_health.json'), dec: J('december.json'), site: siteVer(), lite: pcLite(ctx)
    };
    var keys = Object.keys(jobs);
    return Promise.all(keys.map(function (k) { return jobs[k]; })).then(function (vals) { var raw = {}; keys.forEach(function (k, i) { raw[k] = vals[i]; }); return raw; });
  }
  // lazy, after the first paint: the chart post + the arrival history of both channels
  function loadStreams(ctx) {
    return getJson(ctx, '../status_feed.json').then(function (feed) {
      if (!isObj(feed) || !feed.topic) return { bars: null, arrivals: {} };
      var bt = feed.bars_topic || feed.topic + '-bars';
      return Promise.all([readTopic(topicUrl(feed, feed.topic, '12h'), ['le-live']), readTopic(topicUrl(feed, bt, '12h'), ['le-bars'])]).then(function (x) {
        return { bars: x[1] ? x[1].newest : null, arrivals: { pc: x[0] ? x[0].times : null, nt: x[0] ? x[0].times : null, bars: x[1] ? x[1].times : null } };
      });
    }, function () { return { bars: null, arrivals: {} }; });
  }

  // ------------------------------------------------------------------ DOM helpers
  function el(tag, cls, text, attrs) {
    var n = D.createElement(tag); if (cls) n.className = cls; if (text != null && text !== '') n.textContent = String(text);
    if (attrs) Object.keys(attrs).forEach(function (k) { if (attrs[k] != null) n.setAttribute(k, String(attrs[k])); });
    return n;
  }
  function sv(tag, attrs) { var n = D.createElementNS(SVGNS, tag); if (attrs) Object.keys(attrs).forEach(function (k) { n.setAttribute(k, String(attrs[k])); }); return n; }
  function reduced() { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches || D.documentElement.classList.contains('x-calm'); } catch (e) { return false; } }
  // motion lane's low-power switch (NQX.motion.low() / html.x-lowpower): no loops, a still 3D frame
  function low() { try { return reduced() || D.documentElement.classList.contains('x-lowpower') || !!(NQX.motion && typeof NQX.motion.low === 'function' && NQX.motion.low()); } catch (e) { return false; } }

  // arrivals in the last 12 h as 24 half-hour buckets (only from the channel's own server times; never filled in)
  function sparkFor(times, nowMs) {
    var n = 24, span = 12 * 3600, end = nowMs / 1000, b = []; for (var i = 0; i < n; i++) b.push(0);
    (times || []).forEach(function (t) { var k = Math.floor((t - (end - span)) / (span / n)); if (k >= 0 && k < n) b[k]++; });
    return b;
  }
  function spark(buckets, state) {
    var w = 96, h = 22, s = sv('svg', { viewBox: '0 0 ' + w + ' ' + h, width: w, height: h, 'class': 'xp-spark', 'aria-hidden': 'true' });
    var mx = Math.max.apply(null, buckets.concat([1])), bw = w / buckets.length;
    buckets.forEach(function (v, i) {
      var bh = v ? Math.max(3, (v / mx) * (h - 2)) : 1.5;
      s.appendChild(sv('rect', { x: (i * bw + 0.6).toFixed(1), y: (h - bh).toFixed(1), width: (bw - 1.2).toFixed(1), height: bh.toFixed(1), rx: 1, 'class': v ? 'on' : 'off' }));
    });
    return s;
  }

  // ------------------------------------------------------------------ the patch-bay poster (SVG; the 3D scene sits on top when x-gl is there)
  function bay(list) {
    var W0 = 360, H0 = 300, cx = W0 / 2, cy = H0 / 2, R = 108, n = list.length, calm = low();
    var s = sv('svg', { viewBox: '0 0 ' + W0 + ' ' + H0, 'class': 'xp-bay-svg', role: 'img', 'aria-label': 'Patch bay: ' + list.filter(function (p) { return p.state === 'live'; }).length + ' of ' + n + ' feeds live' });
    var defs = sv('defs');
    var g = sv('radialGradient', { id: 'xpCore', cx: '50%', cy: '50%', r: '50%' });
    g.appendChild(sv('stop', { offset: '0%', 'stop-color': '#f1c14b', 'stop-opacity': '.95' }));
    g.appendChild(sv('stop', { offset: '45%', 'stop-color': '#9d59ee', 'stop-opacity': '.55' }));
    g.appendChild(sv('stop', { offset: '100%', 'stop-color': '#9d59ee', 'stop-opacity': '0' }));
    defs.appendChild(g); s.appendChild(defs);
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: R, 'class': 'xp-rail' }));
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: R - 30, 'class': 'xp-rail2' }));
    var cables = sv('g', { 'class': 'xp-cables' }), ports = sv('g', { 'class': 'xp-ports' });
    list.forEach(function (p, i) {
      var a = -Math.PI / 2 + (2 * Math.PI * i) / n, ca = Math.cos(a), sa = Math.sin(a), x = cx + R * ca, y = cy + R * sa;
      var tw = a + 0.55, mx = cx + R * 0.55 * Math.cos(tw), my = cy + R * 0.55 * Math.sin(tw);   // a swirl: cables bend like a patched rack
      var d = 'M' + x.toFixed(1) + ' ' + y.toFixed(1) + ' Q' + mx.toFixed(1) + ' ' + my.toFixed(1) + ' ' + cx + ' ' + cy;
      cables.appendChild(sv('path', { d: d, 'class': 'xp-cable is-' + p.state, id: 'xpc-' + p.id }));
      if ((p.state === 'live' || p.state === 'late' || p.state === 'warn') && !calm) {
        var dot = sv('circle', { r: p.state === 'live' ? 2.8 : 2.1, 'class': 'xp-pulse is-' + p.state });
        var dur = p.state === 'live' ? 2.2 + (i % 4) * 0.3 : 4.2;
        dot.appendChild(sv('animateMotion', { dur: dur.toFixed(2) + 's', repeatCount: 'indefinite', begin: (-(i * 0.53) % dur).toFixed(2) + 's', path: d }));
        cables.appendChild(dot);
      }
      var jack = sv('g', { 'class': 'xp-jack is-' + p.state, transform: 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')', 'data-port': p.id });
      jack.appendChild(sv('circle', { r: 9.5, 'class': 'xp-jack-ring' }));
      jack.appendChild(sv('circle', { r: 4.4, 'class': 'xp-jack-led' }));
      var t = sv('text', { x: (ca * 22).toFixed(1), y: (sa * 20 + 3).toFixed(1), 'text-anchor': Math.abs(ca) < 0.3 ? 'middle' : ca < 0 ? 'end' : 'start', 'class': 'xp-jack-t' });
      t.textContent = p.short; jack.appendChild(t);
      ports.appendChild(jack);
    });
    s.appendChild(cables);
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: 46, fill: 'url(#xpCore)', 'class': 'xp-core-glow' }));
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: 24, 'class': 'xp-core' }));
    s.appendChild(sv('circle', { cx: cx, cy: cy, r: 32, 'class': 'xp-core-ring' }));
    var sc = score(list), ct = sv('text', { x: cx, y: cy + 6, 'text-anchor': 'middle', 'class': 'xp-core-t' }); ct.textContent = sc.live + '/' + sc.total;
    s.appendChild(ct);
    s.appendChild(ports);
    return s;
  }

  // the 3D scene (NQX.gl): ports on an arc, cables to a glowing core, light pulses along live cables, stale ports red + dark cables.
  // The setup signature follows x-gl's view(el, setup) contract; anything unexpected = keep the SVG poster (never blank).
  function gl3d(host, list) {
    var G = NQX.gl;
    if (!G || typeof G.view !== 'function' || reduced()) return null;
    try {
      return G.view(host, function (env) {
        var T = env && (env.THREE || env.three), scene = env && env.scene, cam = env && env.camera;
        if (!T || !scene) throw new Error('x-gl env');
        var COL = { live: 0x77db89, late: 0xf1c14b, warn: 0xf1c14b, stale: 0xf87171, down: 0xef4444, unknown: 0x6b6580 };
        var root = new T.Group(); scene.add(root);
        var core = new T.Mesh(new T.IcosahedronGeometry(0.42, 2), new T.MeshBasicMaterial({ color: 0xf1c14b, wireframe: true, transparent: true, opacity: 0.85 }));
        var halo = new T.Mesh(new T.SphereGeometry(0.62, 24, 16), new T.MeshBasicMaterial({ color: 0x9d59ee, transparent: true, opacity: 0.18 }));
        root.add(core); root.add(halo);
        var pulses = [], n = list.length;
        list.forEach(function (p, i) {
          var a = Math.PI * (i + 0.5) / n, x = -Math.cos(a) * 2.1, y = Math.sin(a) * 1.05 + 0.15, z = -0.35 + Math.sin(a) * 0.35;
          var col = COL[p.state] || COL.unknown, dark = p.state === 'stale' || p.state === 'down';
          var jack = new T.Mesh(new T.CylinderGeometry(0.11, 0.11, 0.08, 18), new T.MeshBasicMaterial({ color: col }));
          jack.rotation.x = Math.PI / 2; jack.position.set(x, y, z); root.add(jack);
          var curve = new T.QuadraticBezierCurve3(new T.Vector3(x, y, z), new T.Vector3(x * 0.45, y * 0.2 - 0.45, z + 0.4), new T.Vector3(0, 0, 0));
          var tube = new T.Mesh(new T.TubeGeometry(curve, 28, 0.018, 6, false), new T.MeshBasicMaterial({ color: dark ? 0x2a1d3d : 0x4d2e76, transparent: true, opacity: dark ? 0.55 : 0.9 }));
          root.add(tube);
          if (!dark && p.state !== 'unknown') {
            var dot = new T.Mesh(new T.SphereGeometry(0.045, 10, 8), new T.MeshBasicMaterial({ color: col }));
            root.add(dot); pulses.push({ dot: dot, curve: curve, off: i * 0.137, sp: p.state === 'live' ? 0.42 : 0.2 });
          }
        });
        if (cam && cam.position) { cam.position.set(0, 0.35, 4.6); if (cam.lookAt) cam.lookAt(0, 0.25, 0); }
        return {
          frame: function (t) {
            if (low()) return false;   // still frame (motion budget): nothing changes until the data does
            var s = (t || 0) / 1000;
            core.rotation.y = s * 0.4; core.rotation.x = s * 0.15; halo.scale.setScalar(1 + Math.sin(s * 1.6) * 0.06);
            root.rotation.y = Math.sin(s * 0.25) * 0.12;
            pulses.forEach(function (q) { q.dot.position.copy(q.curve.getPoint((s * q.sp + q.off) % 1)); });
          },
          dispose: function () { scene.remove(root); root.traverse(function (o) { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); }); }
        };
      });
    } catch (e) { return null; }
  }

  // ------------------------------------------------------------------ the section
  // x-design v6 (NQX.design) when the page has it; the lane's own look otherwise (never blank)
  function DZ() { return NQX.design && NQX.design.card ? NQX.design : null; }
  var ICON = { pc: 'cpu', bars: 'trendUp', nt: 'link', ticks: 'bolt', home: 'layers', brief: 'news', econ: 'calendar', week: 'calendar', liq: 'target',
    vol: 'flame', trades: 'wallet', review: 'grid', health: 'shield', roll: 'refresh', site: 'wifi' };
  var PILLS = { live: 'go', late: 'wait', warn: 'wait', stale: 'halt', down: 'halt', unknown: 'off' };
  function icon(name) { var d = DZ(); return d && d.icon ? d.icon(name) : null; }
  // the ONE age chip (design's), forced to this port's own verdict so chip and pill never disagree
  function ageChip(p, now) {
    var d = DZ(), ms = p.age != null ? now - p.age * 1000 : null;
    if (ms == null && p.day) ms = etMs(p.day, 16, 0);
    if (!d || !d.age) return el('span', 'xp-age', p.age != null ? ago(p.age) + ' old' : p.date || 'age —');
    if (p.state === 'down' || p.state === 'unknown') return d.age(null, { now: now }).el;
    var o = p.state === 'live' ? { fresh: 1e12, stale: 1e12 } : p.state === 'stale' ? { fresh: 0, stale: 0 } : { fresh: 0, stale: 1e12 };
    o.now = now;
    var a = d.age(ms, o).el;
    if (p.state === 'stale' && p.date) a.textContent = 'STALE ' + p.date;
    return a;
  }
  function pillOf(p) { var d = DZ(); return d && d.pill ? d.pill(PILLS[p.state] || 'off', LABEL[p.state], { sm: true }) : el('span', 'xp-tag is-' + p.state, p.label); }

  function render(root, list, state) {
    var sc = score(list), now = state.now(), d = DZ();
    root.textContent = '';
    var sub = sc.live + ' of ' + sc.total + ' feeds live';
    if (d && d.sechead) root.appendChild(d.sechead({ icon: 'ports', title: 'Data Ports', sub: sub }));
    // the health score
    var big = el('div', 'xp-score');
    var n = el('span', 'xp-score-n x-num is-' + (sc.live === sc.total ? 'live' : sc.worst));
    if (d && d.odometer) d.odometer(n, String(sc.live)); else n.textContent = String(sc.live);
    n.setAttribute('data-n', String(sc.live)); n.setAttribute('aria-label', sc.live + ' of ' + sc.total + ' feeds live');
    big.appendChild(n); big.appendChild(el('span', 'xp-score-of', 'of ' + sc.total));
    big.appendChild(el('span', 'xp-score-t', 'feeds live'));
    var chips = el('div', 'xp-chips');
    ['late', 'warn', 'stale', 'down', 'unknown'].forEach(function (k) {
      if (!sc.counts[k]) return;
      var t = sc.counts[k] + ' ' + LABEL[k].toLowerCase();
      chips.appendChild(d && d.pill ? d.pill(PILLS[k], t, { sm: true }) : el('span', 'xp-chip is-' + k, t));
    });
    if (!chips.childNodes.length) chips.appendChild(d && d.pill ? d.pill('go', 'every feed on time', { sm: true }) : el('span', 'xp-chip is-live', 'every feed on time'));
    var asof = el('div', 'xp-asof', 'Checked ' + clock(now) + ' · each feed judged by its own date');
    var head;
    if (d) { head = d.card({ title: 'Feed health', icon: 'ports', tilt: true, cls: 'xp-head', body: [big, chips, asof] }).el; }
    else { head = el('div', 'xp-head x-card'); head.appendChild(el('div', 'x-k xp-k', 'Data ports')); head.appendChild(big); head.appendChild(chips); head.appendChild(asof); }
    root.appendChild(head);
    // the patch-bay
    var bayEl = el('div', 'xp-bay', null, { 'data-xp-bay': '1' });
    bayEl.appendChild(bay(list));
    root.appendChild(d ? d.card({ title: 'Patch bay', icon: 'link', cls: 'xp-bay-card', body: [bayEl] }).el : (function () { bayEl.classList.add('x-card'); return bayEl; })());
    if (state.view && state.view.dispose) { try { state.view.dispose(); } catch (e) { /* gone */ } }
    state.view = gl3d(bayEl, list);
    if (state.view) bayEl.classList.add('is-3d');
    bayEl.addEventListener('click', function (e) {   // a jack opens its port card below
      var j = e.target && e.target.closest ? e.target.closest('[data-port]') : null, id = j && j.getAttribute('data-port');
      var card = id && root.querySelector('.xp-port[data-port="' + id + '"]'); if (!card) return;
      if (!state.open[id]) card.querySelector('.xp-port-btn').click();
      card.scrollIntoView({ behavior: reduced() ? 'auto' : 'smooth', block: 'center' });
    });
    // the ports, worst first
    var grid = el('div', 'xp-list', null, { role: 'list' });
    list.slice().sort(function (a, b) { return RANK[b.state] - RANK[a.state]; }).forEach(function (p) { grid.appendChild(portCard(p, now, state)); });
    root.appendChild(grid);
    root.appendChild(el('p', 'xp-foot', 'LIVE on cadence · LATE one beat behind · STALE older, with its date · DOWN did not load.'));
  }

  function portCard(p, now, state) {
    var c = el('div', 'xp-port is-' + p.state, null, { role: 'listitem', 'data-port': p.id, 'data-state': p.state });
    var btn = el('button', 'xp-port-btn', null, { type: 'button', 'aria-expanded': state.open[p.id] ? 'true' : 'false' });
    var top = el('div', 'xp-port-top');
    var ic = icon(ICON[p.id] || 'ports');
    if (ic) { var iw = el('span', 'xp-ico is-' + p.state, null, { 'aria-hidden': 'true' }); iw.appendChild(ic); top.appendChild(iw); }
    else top.appendChild(el('span', 'xp-led is-' + p.state, null, { 'aria-hidden': 'true' }));
    top.appendChild(el('span', 'xp-port-name', p.name));
    top.appendChild(pillOf(p));
    btn.appendChild(top);
    var mid = el('div', 'xp-port-mid');
    mid.appendChild(el('span', 'xp-val', p.value || '—'));
    btn.appendChild(mid);
    var bot = el('div', 'xp-port-bot');
    bot.appendChild(ageChip(p, now));
    bot.appendChild(el('span', 'xp-cad', p.cadence));
    if (p.arrivals && p.arrivals.length) bot.appendChild(spark(sparkFor(p.arrivals, now), p.state));
    btn.appendChild(bot);
    c.appendChild(btn);
    var more = el('div', 'xp-more'); more.hidden = !state.open[p.id];
    more.appendChild(rowKV('Feeds', p.feeds));
    more.appendChild(rowKV('Why', p.why));
    if (p.parts) more.appendChild(rowKV('Parts', p.parts.map(function (x) { return x.k + ' ' + (x.date || '—') + ' ' + LABEL[x.state]; }).join(' · ')));
    p.notes.forEach(function (t) { more.appendChild(rowKV('Note', t)); });
    if (p.arrivals && p.arrivals.length) more.appendChild(rowKV('Arrivals', p.arrivals.length + ' posts in 12 h (channel server times)'));
    more.appendChild(rowKV('Source', p.src + (p.unknownCadence ? ' · cadence not written down' : '')));
    c.appendChild(more);
    btn.addEventListener('click', function () {
      state.open[p.id] = !state.open[p.id]; more.hidden = !state.open[p.id]; btn.setAttribute('aria-expanded', state.open[p.id] ? 'true' : 'false');
    });
    return c;
  }
  function rowKV(k, v) { var r = el('div', 'xp-kv'); r.appendChild(el('span', 'xp-kv-k', k)); r.appendChild(el('span', 'xp-kv-v', v)); return r; }

  function skeleton(root) {
    root.textContent = '';
    var d = DZ();
    if (d && d.card) { root.appendChild(d.card({ title: 'Feed health', icon: 'ports', busy: true, skel: ['big', 'line'] }).el); root.appendChild(d.card({ title: 'Patch bay', icon: 'link', busy: true, skel: ['big', 'big'] }).el); return; }
    var h = el('div', 'xp-head x-card is-loading'); h.appendChild(el('div', 'x-k xp-k', 'Data ports')); h.appendChild(el('div', 'xp-score', '…')); h.appendChild(el('div', 'xp-asof', 'Reading ' + PORTS.length + ' feeds'));
    root.appendChild(h);
    root.appendChild(el('div', 'xp-bay x-card is-loading'));
  }

  function mount(el0, ctx) {
    if (!el0) return null;
    ctx = ctx || {};
    var root = el('div', 'x-root xp-root' + (DZ() ? '' : ' xp-nokit')); el0.textContent = ''; el0.appendChild(root);
    var state = { open: {}, view: null, raw: null, now: function () { return ctx.now ? +ctx.now : Date.now(); } };
    // redraw only when a port's state / value / day changed (the minute tick must not rebuild the bay or the 3D view for nothing)
    var draw = function (force) {
      var list = evaluate(state.raw, state.now()), sig = list.map(function (p) { return p.id + p.state + p.label + p.value + (p.arrivals ? p.arrivals.length : ''); }).join('|');
      if (!force && sig === state.sig) return;
      state.sig = sig; render(root, list, state);
    };
    if (ctx.raw) { state.raw = ctx.raw; draw(); return api(); }
    skeleton(root);
    loadShared(ctx).then(function (raw0) {
      var raw = {}; Object.keys(raw0).forEach(function (k) { raw[k] = raw0[k]; });
      state.raw = raw; draw();
      var go = function () {
        streamsShared(ctx).then(function (s) {
          if (s.bars) state.raw.bars = s.bars; else if (state.raw.bars === undefined) state.raw.bars = null;
          state.raw.arrivals = s.arrivals || {}; draw();
        });
      };
      if (ctx.noStreams) { if (state.raw.bars === undefined) state.raw.bars = null; draw(); return; }
      if (W.requestIdleCallback) W.requestIdleCallback(go, { timeout: 1500 }); else setTimeout(go, 300);
    });
    // a newer PC post (NQ_FEED) refreshes the PC + NT ports in place
    var F = ctx.feed && ctx.feed.pc || W.NQ_FEED;
    if (F && typeof F.on === 'function') { try { F.on(function (l) { if (l && state.raw) { state.raw.lite = l; draw(); } }); } catch (e) { /* no events */ } }
    var timer = setInterval(function () { if (!D.hidden && state.raw) draw(); }, 60000);
    W.addEventListener('nqx:motion', function () { if (state.raw && root.isConnected) draw(true); });
    function api() { return { refresh: function () { draw(true); }, stop: function () { clearInterval(timer); if (state.view && state.view.dispose) state.view.dispose(); }, ports: function () { return evaluate(state.raw, state.now()); } }; }
    return api();
  }

  NQX.ports = { mount: mount, health: health, core: { PORTS: PORTS, evaluate: evaluate, score: score, behind: behind, dueToday: dueToday, lastClose: lastClose, when: when, isTD: isTD, sparkFor: sparkFor } };
})();
