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
  // New York wall clock without Intl (motion: building an Intl formatter cost ~30 ms on the first call): US DST = 2nd Sunday of March
  // 02:00 local .. 1st Sunday of November 02:00 local (Energy Policy Act 2005 rules)
  function nthSun(y, m, n) { var d = new Date(Date.UTC(y, m, 1)).getUTCDay(); return 1 + ((7 - d) % 7) + (n - 1) * 7; }
  function et(ms) {
    var y = new Date(ms).getUTCFullYear();
    var on = Date.UTC(y, 2, nthSun(y, 2, 2), 7), off = Date.UTC(y, 10, nthSun(y, 10, 1), 6);   // 02:00 EST = 07:00 UTC; 02:00 EDT = 06:00 UTC
    var t = new Date(ms - (ms >= on && ms < off ? 4 : 5) * 3600e3);
    var mo = t.getUTCMonth() + 1, da = t.getUTCDate(), h = t.getUTCHours(), mi = t.getUTCMinutes();
    return { day: t.getUTCFullYear() + '-' + (mo < 10 ? '0' : '') + mo + '-' + (da < 10 ? '0' : '') + da, h: h, m: mi, hm: h + mi / 60 };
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
    { id: 'pc', name: 'PC status', short: 'PC', src: 'ntfy le-live', cadence: 'every 15 min', kind: 'stream' },
    { id: 'bars', name: 'Chart posts', short: 'BARS', src: 'ntfy le-bars', cadence: 'every 15 min', kind: 'stream' },
    { id: 'nt', name: 'NinjaTrader', short: 'NT', src: 'PC post (ck.nt); System shows one line from health()', cadence: 'with each PC post', kind: 'stream' },
    { id: 'ticks', name: 'Tick recorder', short: 'TICKS', src: 'PC post (tr: engine/tickrec)', cadence: 'each session (NinjaTrader ticks)', kind: 'daily' },
    { id: 'home', name: 'home.json', short: 'HOME', src: 'home.json', cadence: 'each site build (no fixed clock)', kind: 'daily', unknown: true },
    { id: 'brief', name: 'Morning brief', short: 'BRIEF', src: 'nq/brief.json', cadence: 'each morning before 08:00 ET', kind: 'daily' },
    { id: 'econ', name: 'Econ calendar', short: 'ECON', src: 'nq/econ_calendar.json', cadence: 'each morning ~08:50 ET', kind: 'daily' },
    { id: 'week', name: 'Week ahead', short: 'WEEK', src: 'nq/weekahead.json', cadence: 'each Sunday', kind: 'week' },
    { id: 'liq', name: 'Liquidity map', short: 'LIQ', src: 'nq/hubs/liquidity.json', cadence: 'each session (after the close)', kind: 'daily' },
    { id: 'vol', name: 'VIX · regime · bias', short: 'VOL', src: 'brief.json market.vix (LIT band source) + nq/ports.json + lit_regime.json + bias.json', cadence: 'each session', kind: 'daily' },
    { id: 'trades', name: 'trades.json', short: 'TRADES', src: 'trading/trades.json', cadence: 'daily upload (tools/live_trades.py)', kind: 'daily' },
    { id: 'review', name: 'Week review', short: 'REVIEW', src: 'nq/week_review.json', cadence: 'unknown (judged as daily)', kind: 'daily', unknown: true },
    { id: 'health', name: 'Data health', short: 'HEALTH', src: 'nq/data_health.json', cadence: 'nightly (tools/data_pull.py)', kind: 'daily' },
    { id: 'roll', name: 'Contract roll', short: 'ROLL', src: 'nq/december.json (summary.roll_day)', cadence: 'quarterly (Mar / Jun / Sep / Dec)', kind: 'event' },
    { id: 'site', name: 'Site build', short: 'SITE', src: 'sw.js', cadence: 'each publish (no fixed clock)', kind: 'site' }
  ];

  var RANK = { down: 4, stale: 3, late: 2, warn: 2, unknown: 1, paused: 1, live: 0 };
  var LABEL = { live: 'LIVE', late: 'LATE', warn: 'CHECK', stale: 'STALE', down: 'DOWN', unknown: 'NO DATE', paused: 'PAUSED' };
  // feeds paused ON PURPOSE (lead 12-03): the PC's data-branch push of trades.json is off until the private repo lands. A paused feed is
  // not "live" and not a fault; it says so with its last date. Once the feed is fresh again (<= 1 trading day) it shows its real state.
  var PAUSED = { trades: 'Paused until the private repo lands (the PC\'s data push is off by design).' };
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
      var r = { id: P.id, name: P.name, short: P.short, src: P.src, cadence: P.cadence, unknownCadence: !!P.unknown,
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
          // LIT's VIX band comes ONLY from brief.json market.vix (lead 12-03); nq/ports.json (tools/nq_ports.py) is its own file with its own date
          var bv = isObj(raw.brief) && isObj(raw.brief.market) && isObj(raw.brief.market.vix) ? raw.brief.market.vix : null, wbv = bv ? when(bv.date) : null;
          if (raw.brief !== undefined) parts.push({ k: 'VIX (brief)', w: wbv, d: daily(wbv, close, raw.brief === null || !bv), txt: bv && num(bv.value) != null ? 'VIX ' + (+bv.value).toFixed(1) + (bv.band ? ' ' + bv.band : '') : 'VIX —' });
          if (raw.vol !== undefined) parts.push({ k: 'ports.json VIX', w: wv, d: daily(wv, close, raw.vol === null), txt: vol && num(vol.vix) != null ? 'ports.json VIX ' + (+vol.vix).toFixed(1) + (wv ? ' (' + dayLabel(wv.day) + ')' : '') : 'ports.json VIX —' });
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
      if (PAUSED[P.id] && r.state === 'stale') { r.state = 'paused'; r.notes.unshift(PAUSED[P.id]); r.value = r.value + ' Paused until the private repo lands.'; }
      r.value = clean(r.value);
      r.label = LABEL[r.state] + ((r.state === 'stale' || r.state === 'paused') && r.date ? ' · ' + r.date : '');
      out.push(r);
    });
    return out;
  }
  function fill(r, w, now) { if (!w) return; r.date = dayLabel(w.day); r.day = r.day || w.day; if (w.ms) r.age = (now - w.ms) / 1000; }
  function clock(ms) { var e = et(ms); return (e.h < 10 ? '0' : '') + e.h + ':' + (e.m < 10 ? '0' : '') + e.m + ' ET'; }
  function fmtPx(p) { return (+p).toLocaleString('en-US', { maximumFractionDigits: 2 }); }

  function score(list) {
    var c = { live: 0, late: 0, warn: 0, stale: 0, down: 0, unknown: 0, paused: 0 };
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
    return Promise.race([fetch(url, { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : null; }).catch(function () { return null; }), wait(12000)]).then(function (txt) { return parseTopic(txt, kinds); });
  }
  function parseTopic(txt, kinds) {
    {
      if (txt == null) return null;
      // cheap scan (motion round 2): no JSON.parse per post; the time + kind come from the raw line, only the newest post is parsed in full
      var times = [], best = null, nT = -1, lines = String(txt).split('\n'), KR = /\\"kind\\":\\"([\w-]+)\\"/, TR = /"time":(\d{9,11})/;
      for (var i = 0; i < lines.length; i++) {
        var line = lines[i]; if (line.length < 20 || line.indexOf('"event":"message"') < 0) continue;
        var km = KR.exec(line), tm = TR.exec(line); if (!km || !tm || kinds.indexOf(km[1]) < 0) continue;
        var t = +tm[1]; times.push(t); if (t >= nT) { nT = t; best = line; }
      }
      var newest = null;
      if (best) { try { var m = JSON.parse(best), j = JSON.parse(m.message); if (isObj(j) && kinds.indexOf(j.kind) >= 0) { newest = j; if (!j.rt) j.rt = nT; } } catch (e) { newest = null; } }
      return { times: times.sort(), newest: newest };
    }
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
  // DEMO fixture (ctx.demo, the lab's ?demo=1): made-up feeds around `now`, one of each state; never fetched, always badged DEMO on screen
  function demoRaw(now) {
    var s = now / 1000, e = et(now), day = e.day, prev = prevTD(isTD(day) ? day : lastTDonOrBefore(day)), old = addDays(day, -9);
    return {
      lite: { kind: 'le-live', t: s - 240, reporter: { t: s - 240 }, ck: { srv: 1, nt: [1, 1, 0] }, tr: { on: true, d: 300, l: prev, h: 0, e: 0 } },
      bars: { rt: s - 7200, b: [] }, home: { built: new Date(now - 3 * 3600e3).toISOString() },
      brief: { day: day, built_at: new Date(now - 2 * 3600e3).toISOString(), market: { vix: { value: 17.2, date: prev, band: 'normal' } } },
      econ: null, week: { start: addDays(day, -2), end: addDays(day, 2), made: old }, liq: { for_session: old, asof: old },
      vol: { vol: { vix_date: old, vix: 22.1 } }, regime: { asof: prev, regime: 'normal' }, bias: { day: day, bias: 'NEUTRAL', placeholder: true },
      trades: { upto: { live_lit: old }, n: 40 }, review: { today: prev, weeks: [1, 2] }, health: { built_t: s - 5 * 3600, status: 'green', say: 'clean (DEMO)' },
      dec: { summary: { roll_day: addDays(day, 2) }, made: old }, site: { ver: 'v000', ms: now - 3600e3 }
    };
  }
  function health(ctx) {
    ctx = ctx || {};
    if (ctx.demo) {
      var nd = ctx.now ? +ctx.now : Date.now(), dl = evaluate(demoRaw(nd), nd), ds = score(dl);
      return Promise.resolve({ demo: true, ports: dl.map(function (p) { return { id: p.id, name: p.name, state: p.state, label: p.label, value: p.value, ageS: p.age != null ? Math.round(p.age) : null }; }),
        live: ds.live, total: ds.total, worst: null, t: Date.now() });
    }
    return loadShared(ctx).then(function (raw) {
      // the section's 12 h read when it already ran, else only the newest chart post (since=latest, a few KB: the Command screen stays light)
      var sp = CACHE.s && Date.now() - CACHE.sat < 60000 ? CACHE.s : sharedBars(ctx).then(function (b) { return { bars: b }; });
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
  // the chart post + the arrival history, from the PAGE's shared readers first (motion: the bars topic was fetched 6x per visit):
  //  1. NQCHART.S.post (nqchartfeed.js, announced by 'nq-bars'), 2. NQ_EARLY.text (the v5 head's since=latest bars read + since=70m status read),
  //  3. only on a page with neither (the lab): our own since=latest / since=70m reads.
  function earlyText(re) { var X = W.NQ_EARLY && W.NQ_EARLY.text; if (!X) return null; for (var k in X) if (Object.prototype.hasOwnProperty.call(X, k) && re.test(k)) return Promise.resolve(X[k]); return null; }
  function chartPost() { var C = W.NQCHART && W.NQCHART.S; return C && isObj(C.post) && C.post.kind === 'le-bars' ? C.post : null; }
  function sharedBars(ctx) {
    var c = chartPost(); if (c) return Promise.resolve(c);
    var e = earlyText(/-bars\/json\?poll=1&since=latest$/);
    if (e) return e.then(function (t) { var x = parseTopic(t, ['le-bars']); return (x && x.newest) || chartPost(); });
    if (W.NQ_EARLY) return new Promise(function (res) {   // a v5 page without the head read: wait for the chart's own post
      var done = function () { W.removeEventListener('nq-bars', done); res(chartPost()); };
      W.addEventListener('nq-bars', done); setTimeout(done, 8000);
    });
    return getJson(ctx, '../status_feed.json').then(function (feed) { return isObj(feed) && feed.topic ? readTopic(topicUrl(feed, feed.bars_topic || feed.topic + '-bars', 'latest'), ['le-bars']).then(function (x) { return x ? x.newest : null; }) : null; });
  }
  function sharedArrivals(ctx) {
    var e = earlyText(/\/json\?poll=1&since=70m$/);
    if (e) return e.then(function (t) { var x = parseTopic(t, ['le-live']); return x ? x.times : null; });
    if (W.NQ_EARLY) return Promise.resolve(null);
    return getJson(ctx, '../status_feed.json').then(function (feed) { return isObj(feed) && feed.topic ? readTopic(topicUrl(feed, feed.topic, '70m'), ['le-live']).then(function (x) { return x ? x.times : null; }) : null; });
  }
  function loadStreams(ctx) {
    return Promise.all([sharedBars(ctx).catch(function () { return null; }), sharedArrivals(ctx).catch(function () { return null; })]).then(function (x) {
      return { bars: x[0] || null, arrivals: { pc: x[1], nt: x[1] } };
    });
  }

  // arrivals in the last 70 min (the window the page's shared status read holds) as 14 five-minute buckets; server times only, never filled in
  function sparkFor(times, nowMs) {
    var n = 14, span = 70 * 60, end = nowMs / 1000, b = []; for (var i = 0; i < n; i++) b.push(0);
    (times || []).forEach(function (t) { var k = Math.floor((t - (end - span)) / (span / n)); if (k >= 0 && k < n) b[k]++; });
    return b;
  }

  // ------------------------------------------------------------------ the view (x-ports-view.js) loads only when the section mounts
  var ME = (D.currentScript && D.currentScript.src) || (function () { var s = D.querySelector('script[src*="x-ports.js"]'); return s ? s.src : ''; })();
  var viewP = null;
  function view() {
    if (NQX.ports && NQX.ports._view) return Promise.resolve(NQX.ports._view);
    if (viewP) return viewP;
    viewP = new Promise(function (res, rej) {
      var s = D.createElement('script'); s.async = true;
      s.src = ME ? ME.replace(/x-ports\.js(\?.*)?$/, 'x-ports-view.js?v=5') : 'x-ports-view.js?v=5';
      s.onload = function () { NQX.ports && NQX.ports._view ? res(NQX.ports._view) : rej(new Error('x-ports-view')); };
      s.onerror = function () { viewP = null; rej(new Error('load x-ports-view')); };
      (D.body || D.head).appendChild(s);
    });
    return viewP;
  }
  // mount(el, ctx): sync API now, the view a moment later (its data starts loading at once, in parallel)
  function mount(el0, ctx) {
    if (!el0) return null;
    ctx = ctx || {};
    var inner = null, stopped = false;
    if (!ctx.raw && !ctx.demo) loadShared(ctx);
    view().then(function (V) { if (!stopped) inner = V.mount(el0, ctx); }, function () {
      el0.textContent = ''; var p = D.createElement('p'); p.className = 'xp-foot'; p.textContent = 'Data Ports could not load. Pull to refresh.'; el0.appendChild(p);
    });
    return {
      refresh: function () { if (inner) inner.refresh(); },
      stop: function () { stopped = true; if (inner) inner.stop(); },
      ports: function () { return inner ? inner.ports() : null; },
      fire: function (keys) { if (inner && inner.fire) inner.fire(keys); }
    };
  }

  NQX.ports = { mount: mount, health: health, view: view,
    core: { et: et, PORTS: PORTS, evaluate: evaluate, score: score, behind: behind, dueToday: dueToday, lastClose: lastClose, when: when, isTD: isTD, sparkFor: sparkFor },
    _i: { demoRaw: demoRaw, RANK: RANK, LABEL: LABEL, PORTS: PORTS, evaluate: evaluate, score: score, loadShared: loadShared, streamsShared: streamsShared, ago: ago, clock: clock, etMs: etMs, sparkFor: sparkFor } };
})();
