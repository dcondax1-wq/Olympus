/* THE PERFORMANCE ROOM (DASH v5 lane "perf", 2026-12-03): live results vs the backtest, honestly.
   window.NQX.perf.mount(el, ctx)   ctx = { feed, base, demo }
     feed  optional { trades, wr, edge, lite }: trades = ../trading/trades.json, wr = nq/week_review.json, edge = ../edge.json,
           lite = the PC's status post (NQ_FEED.latest()). Anything missing is fetched (GET, same origin) or read from window.NQ_EARLY.
     base  the nq/ folder URL ('./' on nq pages)
     demo  true = nq/x-perf.fixture.json (EXAMPLE numbers) with a DEMO banner
   window.NQX.perf.core = the pure maths (node-tested: tests/test_dash_perf.py). No DOM there.
   Truth rules: only CLOSED LIVE trades count (src "live" in trades.json, mode "live" in week_review.json, the PC's fills "at");
   paper / backtest / hidden bots never enter the live numbers. Account ids are never read into the view. Text only via textContent.
   Sends nothing, stores nothing. Safari 16 safe (ES2017: no optional chaining, no nullish operator). */
(function (root) {
  'use strict';
  var HIDE = /blitz|acct_?c\b|acctc|acctrb|cloud|paper|backtest/i;
  var ACCT = {                         // every known spelling -> one key; bot = the bot that account runs
    z50k: 'z50k', mffu50k_eval: 'z50k', zlarior: 'z50k', lit: 'z50k',
    atlas25: 'atlas25', atlas25f: 'atlas25', atlas: 'atlas25', acct_b: 'atlas25',
    z25k2: 'z25k2', b25k_2: 'z25k2', rapid: 'rapid'
  };
  var INFO = {
    z50k: { name: 'Zlarior 50K', bot: 'LIT', botName: 'Zlarior', color: '#9d59ee' },
    atlas25: { name: 'ATLAS 25K', bot: 'ATLAS', botName: 'ATLAS', color: '#77db89', only: true },
    z25k2: { name: 'Zlarior 25K #2', bot: 'LIT', botName: 'Zlarior', color: '#c9a7f5' },
    rapid: { name: 'Rapid EOD 25K', bot: 'LIT', botName: 'Zlarior', color: '#dacbf0' }
  };
  var DOW = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var MIN_N = 30;

  function isObj(x) { return x !== null && typeof x === 'object' && !Array.isArray(x); }
  function okN(x) { return typeof x === 'number' && isFinite(x); }
  function r2(v) { return Math.round(v * 100) / 100; }
  function arr(x) { return Array.isArray(x) ? x : []; }
  function botTag(b) { var s = String(b || '').toUpperCase(); return s === 'LIT' || s === 'ZLARIOR' ? 'LIT' : s === 'ATLAS' ? 'ATLAS' : null; }
  function acctKey(id) { var s = String(id || '').toLowerCase(); if (!s || HIDE.test(s)) return null; return ACCT[s] || null; }

  var fmtET = null;
  function et(t) {                    // epoch s -> {day, hm, hour, dow} in New York time
    if (!okN(t)) return null;
    try {
      if (!fmtET) fmtET = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
      var p = {}; fmtET.formatToParts(new Date(t * 1000)).forEach(function (x) { p[x.type] = x.value; });
      var day = p.year + '-' + p.month + '-' + p.day, hh = +p.hour % 24;
      return { day: day, hm: (hh < 10 ? '0' : '') + hh + ':' + p.minute, hour: hh };
    } catch (e) { return null; }
  }
  function cmeDay(e) {                // a fill's CME session day: from 18:00 ET it is the next day; a weekend rolls to Monday
    var n = dayNum(e.day) + (e.hour >= 18 ? 1 : 0), d = new Date(n * 864e5), w = d.getUTCDay();
    if (w === 6) d = new Date((n + 2) * 864e5); else if (w === 0) d = new Date((n + 1) * 864e5);
    return d.toISOString().slice(0, 10);
  }
  function dayDow(d) { var a = String(d).split('-'); return new Date(Date.UTC(+a[0], +a[1] - 1, +a[2])).getUTCDay(); }
  function dayNum(d) { var a = String(d).split('-'); return Date.UTC(+a[0], +a[1] - 1, +a[2]) / 864e5; }
  function hmMin(s) { var m = /^(\d{1,2}):(\d{2})/.exec(String(s || '')); return m ? +m[1] * 60 + +m[2] : null; }
  function isDay(s) { return typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s); }

  /* ---------- 1. collect: every closed live trade, once ---------- */
  function collect(src) {
    src = isObj(src) ? src : {};
    var map = {}, order = [], seen = { trades: 0, wr: 0, pc: 0 };
    function put(o, from) {
      if (!o.acct || !okN(o.usd) || !isDay(o.day)) return;
      var key = o.acct + '|' + (okN(o.t) ? Math.round(o.t / 60) : o.day + ' ' + o.hm);
      var have = map[key];
      if (!have) { o.from = [from]; map[key] = o; order.push(key); seen[from]++; return; }
      for (var k in o) if (have[k] == null && o[k] != null) have[k] = o[k];
      if (have.from.indexOf(from) < 0) have.from.push(from);
    }
    // week_review.json (the site build's book of every live trade per account)
    var wr = src.wr;
    arr(isObj(wr) && wr.weeks).forEach(function (w) {
      arr(isObj(w) && w.accounts).forEach(function (a) {
        if (!isObj(a)) return;
        var ak = acctKey(a.id); if (!ak) return;
        arr(a.trades).forEach(function (t) {
          if (!isObj(t) || (t.mode && t.mode !== 'live')) return;
          var inM = hmMin(t.in_hm), outM = hmMin(t.out_hm), mins = inM != null && outM != null ? (outM - inM + 1440) % 1440 : null;
          put({ acct: ak, day: t.day, t: okN(t.in_t) ? t.in_t : null, hm: t.in_hm || '', mins: mins, usd: t.usd, r: okN(t.r) ? t.r : null,
            side: t.side || '', exit: t.exit || '', qty: okN(t.qty) ? t.qty : null, bot: botTag(t.bot) }, 'wr');
        });
      });
    });
    // trades.json (the trading site's ledger: src live only; backtest kept apart below)
    var tj = src.trades, bt = { LIT: [], ATLAS: [] };
    arr(isObj(tj) && tj.trades).forEach(function (t) {
      if (!isObj(t)) return;
      if (t.src === 'backtest') {
        var b = String(t.bot || '').toUpperCase();
        if (bt[b] && okN(t.usd) && isDay(t.day)) bt[b].push({ day: t.day, usd: t.usd, r: okN(t.r) ? t.r : null, hm: t.hm || '', t: t.t, mins: okN(t.xt) && okN(t.t) ? Math.round((t.xt - t.t) / 60) : null });
        return;
      }
      if (t.src !== 'live') return;
      var ak = acctKey(t.ak) || acctKey(t.acct); if (!ak) return;
      put({ acct: ak, day: t.day, t: okN(t.t) ? t.t : null, hm: t.hm || '', mins: okN(t.xt) && okN(t.t) ? Math.round((t.xt - t.t) / 60) : null,
        usd: t.usd, r: okN(t.r) ? t.r : null, side: t.side || '', exit: t.k || '', qty: okN(t.q) ? t.q : null, bot: botTag(t.bot) }, 'trades');
    });
    // the PC's newest fills (status post ext "at": [in_t, out_t, side, qty, ., ., ., exit, usd, r])
    var lite = src.lite, tags = {};
    // the PC's board trades name the bot of a fill: "lit" = Zlarior's own book on the 50K, "atlas" = the ATLAS 25K. Matched on
    // account + entry minute + $; a fill they do not name (the combo copies on the other accounts) stays untagged
    var BOOK = { LIT: 'z50k', ATLAS: 'atlas25' };
    arr(isObj(lite) && isObj(lite.board) && lite.board.trades).concat(arr(isObj(lite) && lite.board_trades)).forEach(function (b) {
      if (!isObj(b) || !okN(b.entry_t) || b.src === 'paper' || b.open) return;
      var g = botTag(b.acct); if (g && okN(b.usd)) tags[BOOK[g] + '|' + Math.round(b.entry_t / 60) + '|' + r2(b.usd)] = g;
    });
    arr(isObj(lite) && isObj(lite.at) && lite.at.a).forEach(function (a) {
      if (!isObj(a)) return;
      var ak = acctKey(a.id); if (!ak) return;
      arr(a.tr).forEach(function (r) {
        if (!Array.isArray(r) || !okN(+r[0]) || r[1] == null || !okN(+r[1]) || !okN(r[8])) return;
        if (+r[3] === 1 && +r[1] - +r[0] <= 600 && r[8] === 0) return;            // keep-alive
        var e = et(+r[0]); if (!e) return;
        put({ acct: ak, day: cmeDay(e), t: +r[0], hm: e.hm, mins: Math.round((+r[1] - +r[0]) / 60), usd: r[8], r: okN(r[9]) ? r[9] : null,
          side: +r[2] === -1 ? 'SHORT' : 'LONG', exit: r[7] || '', qty: okN(+r[3]) ? +r[3] : null, bot: tags[ak + '|' + Math.round(+r[0] / 60) + '|' + r2(r[8])] || null }, 'pc');
      });
    });
    var live = order.map(function (k) { return map[k]; });
    live.forEach(function (t) {
      var e = okN(t.t) ? et(t.t) : null;
      t.hour = e ? e.hour : (hmMin(t.hm) != null ? Math.floor(hmMin(t.hm) / 60) : null);
      if (!t.hm && e) t.hm = e.hm;
      if (!t.bot) t.bot = INFO[t.acct] && INFO[t.acct].only ? INFO[t.acct].bot : '?';   // combo accounts (LIT + ATLAS): no tag = untagged
    });
    live.sort(function (a, b) { return a.day < b.day ? -1 : a.day > b.day ? 1 : (a.t || 0) - (b.t || 0); });
    bt.LIT.sort(function (a, b) { return (a.t || 0) - (b.t || 0); });
    bt.ATLAS.sort(function (a, b) { return (a.t || 0) - (b.t || 0); });
    return { live: live, bt: bt, seen: seen };
  }

  /* ---------- 2. stats over any trade list ---------- */
  function stats(list, opt) {
    list = arr(list); opt = opt || {};
    var n = list.length, out = { n: n };
    if (!n) return out;
    var gw = 0, gl = 0, w = 0, l = 0, net = 0, cum = 0, peak = 0, dd = 0, rs = [], mins = [], days = {};
    list.forEach(function (t) {
      net += t.usd; cum += t.usd; if (cum > peak) peak = cum; if (cum - peak < dd) dd = cum - peak;
      if (t.usd > 0) { gw += t.usd; w++; } else if (t.usd < 0) { gl += -t.usd; l++; }
      if (okN(t.r)) rs.push(t.r);
      if (okN(t.mins) && t.mins >= 0) mins.push(t.mins);
      days[t.day] = (days[t.day] || 0) + t.usd;
    });
    var dk = Object.keys(days).sort(), best = null, worst = null;
    dk.forEach(function (d) { var v = r2(days[d]); if (!best || v > best.usd) best = { day: d, usd: v }; if (!worst || v < worst.usd) worst = { day: d, usd: v }; });
    var from = list[0].day, to = isDay(opt.to) && opt.to > list[n - 1].day ? opt.to : list[n - 1].day;
    var span = Math.max(1, dayNum(to) - dayNum(from) + 1);
    var avgR = rs.length ? rs.reduce(function (s, x) { return s + x; }, 0) / rs.length : null;
    var sdR = rs.length > 1 ? Math.sqrt(rs.reduce(function (s, x) { return s + (x - avgR) * (x - avgR); }, 0) / (rs.length - 1)) : null;
    out.from = from; out.to = to; out.spanDays = span;
    out.net = r2(net); out.wins = w; out.losses = l;
    out.winPct = Math.round(w / n * 1000) / 10;
    out.pf = gl > 0 ? Math.round(gw / gl * 100) / 100 : null;       // null + wins = "no losing trade yet"
    out.avgWin = w ? r2(gw / w) : null; out.avgLoss = l ? r2(-gl / l) : null;
    out.exp = r2(net / n);
    out.maxDD = r2(dd);
    out.best = best; out.worst = worst; out.tradeDays = dk.length;
    out.avgMins = mins.length ? Math.round(mins.reduce(function (s, x) { return s + x; }, 0) / mins.length) : null;
    out.perWeek = Math.round(n / (span / 7) * 100) / 100;
    out.perMonth = Math.round(net / (span / 30.4375));
    out.avgR = avgR == null ? null : Math.round(avgR * 100) / 100; out.sdR = sdR; out.nR = rs.length;
    return out;
  }

  /* ---------- 3. equity + drawdown per CME day ---------- */
  function equity(list, accts) {
    list = arr(list);
    var days = [], byDay = {};
    list.forEach(function (t) { if (!byDay[t.day]) { byDay[t.day] = { day: t.day, usd: 0, n: 0, per: {} }; days.push(t.day); } var d = byDay[t.day]; d.usd += t.usd; d.n++; d.per[t.acct] = (d.per[t.acct] || 0) + t.usd; });
    days.sort();
    var cum = 0, peak = 0, run = {}, pts = [];
    (accts || []).forEach(function (a) { run[a] = 0; });
    days.forEach(function (k) {
      var d = byDay[k]; cum += d.usd; if (cum > peak) peak = cum;
      var per = {}; Object.keys(run).forEach(function (a) { run[a] += d.per[a] || 0; per[a] = r2(run[a]); });
      pts.push({ day: k, usd: r2(d.usd), n: d.n, cum: r2(cum), dd: r2(cum - peak), per: per });
    });
    return pts;
  }

  /* ---------- 4. calendar months (Mon-Fri grid) ---------- */
  function months(pts) {
    var by = {}, keys = [];
    arr(pts).forEach(function (p) { var m = p.day.slice(0, 7); if (!by[m]) { by[m] = { ym: m, usd: 0, n: 0, days: {} }; keys.push(m); } by[m].usd += p.usd; by[m].n += p.n; by[m].days[p.day] = p; });
    keys.sort();
    return keys.map(function (m) {
      var y = +m.slice(0, 4), mo = +m.slice(5, 7), last = new Date(Date.UTC(y, mo, 0)).getUTCDate(), weeks = [], wk = null;
      for (var d = 1; d <= last; d++) {
        var ds = m + '-' + (d < 10 ? '0' : '') + d, dw = dayDow(ds);
        if (dw === 0 || dw === 6) continue;
        if (!wk || dw === 1) { wk = [null, null, null, null, null]; weeks.push(wk); }
        wk[dw - 1] = { day: ds, d: d, p: by[m].days[ds] || null };
      }
      return { ym: m, label: MON[mo - 1] + ' ' + y, usd: r2(by[m].usd), n: by[m].n, weeks: weeks };
    });
  }

  /* ---------- 5. splits ---------- */
  function split(list, keyFn, keys) {
    var g = {};
    arr(list).forEach(function (t) { var k = keyFn(t); if (k == null) return; if (!g[k]) g[k] = []; g[k].push(t); });
    var ks = keys || Object.keys(g).sort();
    return ks.map(function (k) { var s = stats(g[k] || []); return { key: k, n: s.n || 0, usd: s.net || 0, winPct: s.n ? s.winPct : null, avgR: s.avgR == null ? null : s.avgR }; });
  }
  function splits(list) {
    var hrs = {}; arr(list).forEach(function (t) { if (okN(t.hour)) hrs[t.hour] = 1; });
    return {
      bot: split(list, function (t) { return t.bot; }, ['LIT', 'ATLAS', '?'].filter(function (b) { return arr(list).some(function (t) { return t.bot === b; }); })),
      acct: split(list, function (t) { return t.acct; }),
      hour: split(list, function (t) { return okN(t.hour) ? t.hour : null; }, Object.keys(hrs).map(Number).sort(function (a, b) { return a - b; })),
      dow: split(list, function (t) { return DOW[dayDow(t.day)]; }, ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'])
    };
  }

  /* ---------- 6. R histogram ---------- */
  var BINS = [{ lo: -99, hi: -0.5, label: '-1R' }, { lo: -0.5, hi: 0.5, label: '~0' }, { lo: 0.5, hi: 1.5, label: '1R' }, { lo: 1.5, hi: 2.5, label: '2R' },
    { lo: 2.5, hi: 3.5, label: '3R' }, { lo: 3.5, hi: 4.5, label: '4R' }, { lo: 4.5, hi: 5.5, label: '5R' }, { lo: 5.5, hi: 6.5, label: '6R' },
    { lo: 6.5, hi: 7.5, label: '7R' }, { lo: 7.5, hi: 99, label: '8R+' }];
  function hist(list) {
    var c = BINS.map(function (b) { return { label: b.label, n: 0 }; }), tot = 0;
    arr(list).forEach(function (t) { if (!okN(t.r)) return; tot++; for (var i = 0; i < BINS.length; i++) if (t.r >= BINS[i].lo && t.r < BINS[i].hi) { c[i].n++; break; } });
    c.forEach(function (b) { b.pct = tot ? b.n / tot : 0; });
    return { bins: c, n: tot };
  }

  /* ---------- 7. live vs backtest (judged in R: live size is smaller than the backtest's) ---------- */
  function verdict(live, bt) {
    var n = live && live.n || 0;
    if (!n) return { word: 'no trades', tone: 'flat', line: 'No closed live trades yet, so nothing to compare.', early: true };
    if (!bt || !bt.n || bt.avgR == null || live.avgR == null) return { word: 'no backtest', tone: 'flat', line: 'No backtest trades in the feed to compare with.', early: n < MIN_N };
    var sd = bt.sdR || 1, se = sd / Math.sqrt(Math.max(1, live.nR)), z = (live.avgR - bt.avgR) / se;
    var word = z > 1 ? 'above' : z < -1 ? 'below' : 'on track', tone = word === 'above' ? 'up' : word === 'below' ? 'dn' : 'gold';
    var line = 'Live ' + fmtR(live.avgR) + ' a trade vs ' + fmtR(bt.avgR) + ' in the backtest' +
      (word === 'on track' ? ': inside the normal swing.' : word === 'above' ? ': better than the backtest so far.' : ': worse than the backtest so far.');
    return { word: word, tone: tone, line: line, z: Math.round(z * 100) / 100, early: n < MIN_N,
      warn: n < MIN_N ? 'Only ' + n + ' live trade' + (n === 1 ? '' : 's') + ': too few to judge (need ' + MIN_N + '). One big winner or loser can flip this.' : '' };
  }

  /* ---------- 8. the whole room ---------- */
  function room(src, opt) {
    opt = opt || {};
    var c = collect(src), filt = opt.acct || 'all';
    var accts = [];
    c.live.forEach(function (t) { if (accts.indexOf(t.acct) < 0) accts.push(t.acct); });
    accts.sort(function (a, b) { return a === 'z50k' ? -1 : b === 'z50k' ? 1 : a < b ? -1 : 1; });
    var list = filt === 'all' ? c.live : c.live.filter(function (t) { return t.acct === filt; });
    var asof = asOf(src, c.live);
    var s = stats(list, { to: asof.day });
    var bots = ['LIT', 'ATLAS'].map(function (b) {
      var l = c.live.filter(function (t) { return t.bot === b; }), ls = stats(l, { to: asof.day }), bs = stats(c.bt[b]);
      return { bot: b, name: b === 'LIT' ? 'Zlarior (LIT)' : 'ATLAS', live: ls, bt: bs, ref: refs(src, b, bs), verdict: verdict(ls, bs) };
    });
    var hl = hist(list), hb = hist(filt === 'all' ? c.bt.LIT.concat(c.bt.ATLAS) : (INFO[filt] ? c.bt[INFO[filt].bot] : []));
    var eq = equity(list, accts.filter(function (a) { return filt === 'all' || a === filt; }));
    var out = { accts: accts, acct: filt, list: list, all: c.live, stats: s, equity: eq, months: months(eq), splits: splits(list),
      hist: { live: hl, bt: hb }, bots: bots, asof: asof, sources: srcAges(src, c, opt.now), seen: c.seen };
    var live = out.sources.filter(function (x) { return x.n && x.ageS != null; }).sort(function (a, b) { return a.ageS - b.ageS; })[0];
    out.age = live ? { to: asof.day, ageS: live.ageS, age: live.age } : null;
    out.nAccts = filt === 'all' ? accts.length : 1;
    return out;
  }
  function asOf(src, live) {
    var d = live.length ? live[live.length - 1].day : null;
    var wr = src && src.wr; if (isObj(wr) && isDay(wr.today) && (!d || wr.today > d)) d = wr.today;
    return { day: d };
  }
  function refs(src, bot, bs) {          // the published backtest numbers, word for word
    var out = [], tj = src && src.trades, e = src && src.edge;
    if (bot === 'LIT' && isObj(tj) && isObj(tj.lit_ref)) {
      [['h1', 'Backtest Jan–Jun 2026'], ['h2', 'Backtest Jul–Oct 2026']].forEach(function (p) {
        var x = tj.lit_ref[p[0]]; if (!isObj(x)) return;
        out.push({ label: p[1], from: x.from, to: x.to, n: x.trades, perWeek: x.per_week, winPct: x.win_pct, pf: x.pf, perMonth: x.per_month, net: x.net, maxDD: x.max_dd });
      });
    }
    if (bot === 'ATLAS' && bs && bs.n) out.push({ label: 'Backtest 2026 (research)', from: bs.from, to: bs.to, n: bs.n, perWeek: bs.perWeek, winPct: bs.winPct, pf: bs.pf, perMonth: bs.perMonth, net: bs.net, maxDD: bs.maxDD });
    var eb = isObj(e) && isObj(e.bots) ? e.bots[bot === 'LIT' ? 'lit' : 'atlas'] : null;
    if (isObj(eb)) out.push({ label: 'Edge check, last ' + (eb.sessions || '?') + ' sessions', to: eb.to, n: eb.n, perWeek: eb.tpw, winPct: eb.win, pf: eb.pf, perMonth: eb.usd_month, light: eb.light });
    return out;
  }
  function srcAges(src, c, now) {
    now = okN(now) ? now : Date.now() / 1000;
    var out = [], tj = src && src.trades, wr = src && src.wr, e = src && src.edge, lite = src && src.lite;
    function lastDay(from) { var d = null; c.live.forEach(function (t) { if (t.from.indexOf(from) >= 0 && (!d || t.day > d)) d = t.day; }); return d; }
    function cnt(from) { return c.live.filter(function (t) { return t.from.indexOf(from) >= 0; }).length; }
    if (isObj(wr)) out.push({ name: 'Week review (site build)', t: okN(wr.built_t) ? wr.built_t : null, to: lastDay('wr'), n: cnt('wr') });
    if (isObj(tj)) { var up = isObj(tj.upto) ? [tj.upto.live_lit, tj.upto.live_atlas].filter(isDay).sort().pop() : null;
      out.push({ name: 'Trade ledger (trading site)', t: okN(tj.cloud_t) ? tj.cloud_t : null, to: up || lastDay('trades'), n: cnt('trades') }); }
    if (isObj(lite) && isObj(lite.at)) out.push({ name: 'PC fills (status post)', t: okN(+lite.at.t) ? +lite.at.t : okN(+lite.t) ? +lite.t : null, to: lastDay('pc'), n: cnt('pc') });
    if (isObj(e)) { var bt = Date.parse(e.built); out.push({ name: 'Edge check (backtest re-run)', t: isFinite(bt) ? bt / 1000 : null, to: isObj(e.bots) && isObj(e.bots.lit) ? e.bots.lit.to : null, n: null }); }
    out.forEach(function (s) { s.ageS = s.t ? Math.max(0, now - s.t) : null; s.age = ageWord(s.ageS); });
    return out;
  }

  /* ---------- words + numbers ---------- */
  function money(v, sign) {
    if (!okN(v)) return '–';
    var a = Math.abs(v), s = a >= 1000 ? a.toLocaleString('en-US', { maximumFractionDigits: 0 }) : a.toLocaleString('en-US', { minimumFractionDigits: a % 1 ? 2 : 0, maximumFractionDigits: 2 });
    return (v < 0 ? '−' : sign && v > 0 ? '+' : '') + '$' + s;
  }
  function fmtR(v) { return okN(v) ? (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(2) + 'R' : '–'; }
  function ageWord(s) { if (!okN(s)) return 'age unknown'; if (s < 90) return 'just now'; if (s < 5400) return Math.round(s / 60) + ' min old'; if (s < 129600) return Math.round(s / 3600) + ' h old'; var d = Math.round(s / 86400); return d + ' day' + (d === 1 ? '' : 's') + ' old'; }
  function md(d) { if (!isDay(d)) return '–'; return MON[+d.slice(5, 7) - 1] + ' ' + (+d.slice(8, 10)); }
  function mins(m) { if (!okN(m)) return '–'; return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + (m % 60 ? (m % 60) + ' min' : ''); }

  var core = { collect: collect, stats: stats, equity: equity, months: months, splits: splits, hist: hist, verdict: verdict, room: room,
    money: money, fmtR: fmtR, ageWord: ageWord, md: md, et: et, acctKey: acctKey, INFO: INFO, MIN_N: MIN_N, BINS: BINS };

  /* =================================== VIEW =================================== */
  var SVGNS = 'http://www.w3.org/2000/svg';
  function h(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = String(txt); return e; }
  function sv(tag, at) { var e = document.createElementNS(SVGNS, tag); for (var k in at) e.setAttribute(k, String(at[k])); return e; }
  function tone(v) { return okN(v) ? (v > 0 ? 'up' : v < 0 ? 'dn' : 'flat') : 'flat'; }
  function card(title, kicker) { var c = h('section', 'x-card xp-card'); var hd = h('div', 'x-card__head xp-hd'); if (kicker) hd.appendChild(h('span', 'x-k xp-kick', kicker)); hd.appendChild(h('h3', 'x-card__title xp-h', title)); c.appendChild(hd); return c; }
  // the data-age chip (design system x-age levels): every card says how old its numbers are
  function ageChip(R, demo) {
    var a = R && R.age, lvl = demo ? 'demo' : !a || a.ageS == null ? 'none' : a.ageS <= 2 * 86400 ? 'fresh' : a.ageS <= 7 * 86400 ? 'stale' : 'old';
    return h('span', 'x-age x-age--' + lvl + ' xp-age xp-age--' + lvl, demo ? 'DEMO' : a ? 'to ' + md(a.to) + ' · ' + a.age : 'age unknown');
  }
  function reduced() { try { return root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } }

  function getJSON(u) {
    return fetch(u, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function early(rel, base) {             // the page head's NQ_EARLY promises (index.html), else a fresh GET
    var E = root.NQ_EARLY && root.NQ_EARLY.json;
    if (E && E[rel] && typeof E[rel].then === 'function') return E[rel].then(function (x) { return x || getJSON(base + rel); });
    return getJSON(base + rel);
  }
  function withTimeout(p, ms) { return Promise.race([p, new Promise(function (r) { setTimeout(function () { r(null); }, ms); })]); }

  function load(ctx) {
    var base = ctx.base || './', f = isObj(ctx.feed) ? ctx.feed : {};
    if (ctx.demo) return getJSON(base + 'x-perf.fixture.json').then(function (x) { return { src: isObj(x) ? x : {}, demo: true }; });
    var F = root.NQ_FEED;
    return Promise.all([
      f.trades ? f.trades : early('../trading/trades.json', base),
      f.wr ? f.wr : getJSON(base + 'week_review.json'),
      f.edge ? f.edge : early('../edge.json', base),
      f.lite ? f.lite : F && F.latest ? withTimeout(Promise.resolve().then(function () { return F.latest(); }).catch(function () { return null; }), 8000)
        : root.PC_FEED && root.PC_FEED.fetchLatest ? withTimeout(Promise.resolve().then(function () { return root.PC_FEED.fetchLatest({ feedUrl: base + '../status_feed.json' }); }).catch(function () { return null; }), 12000) : null
    ]).then(function (a) {
      var src = { trades: a[0], wr: a[1], edge: a[2], lite: a[3] };
      if (!a[0] && !a[1] && !a[3]) return getJSON(base + 'x-perf.fixture.json').then(function (x) { return { src: isObj(x) ? x : {}, demo: true, fellBack: true }; });
      return { src: src, demo: false };
    });
  }

  function mount(el, ctx) {
    if (!el) return null;
    ctx = ctx || {};
    var S = { acct: 'all', data: null, demo: !!ctx.demo, fellBack: false, scrub: null, cal: null };
    el.classList.add('xp'); el.classList.add('x-root');
    while (el.firstChild) el.removeChild(el.firstChild);
    el.appendChild(skeleton());
    var started = false;
    function start() {
      if (started) return; started = true;
      load(ctx).then(function (r) { S.data = r.src; S.demo = r.demo; S.fellBack = !!r.fellBack; draw(); })
        .catch(function () { S.data = {}; draw(); });
    }
    if ('IntersectionObserver' in root && !ctx.eager) {
      var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); start(); } }, { rootMargin: '600px 0px' });
      io.observe(el);
    } else start();
    if (root.NQ_FEED && root.NQ_FEED.on && !ctx.demo && !(ctx.feed && ctx.feed.lite)) {
      try { root.NQ_FEED.on(function (p) { if (!S.data || S.demo || !isObj(p)) return; var k = JSON.stringify([p.at && p.at.t]); if (k === S.liteKey) return; S.liteKey = k; S.data.lite = p; draw(); }); } catch (e) { /* history alone still draws */ }
    }

    function draw() {
      var R = core.room(S.data || {}, { acct: S.acct });
      S.R = R;
      while (el.firstChild) el.removeChild(el.firstChild);
      el.appendChild(head(R));
      if (!R.all.length) {
        var c = card('No closed live trades yet', 'Live');
        c.appendChild(h('p', 'xp-note', 'The published feeds hold no closed live trade for Zlarior or ATLAS. The backtest is below; the live side fills in after the first closed trade.'));
        el.appendChild(c);
      } else {
        el.appendChild(hero(R));
        el.appendChild(equityCard(R));
        el.appendChild(calendarCard(R));
        el.appendChild(statsCard(R));
        el.appendChild(splitsCard(R));
        el.appendChild(histCard(R));
      }
      el.appendChild(vsCard(R));
      el.appendChild(footer(R));
    }

    function head(R) {
      var w = h('header', 'xp-top');
      if (S.demo) { var b = h('div', 'x-chip x-chip--gold xp-demo', S.fellBack ? 'DEMO: the live files did not load, so these are EXAMPLE numbers, not real.' : 'DEMO: example numbers from the fixture, not real.'); b.setAttribute('role', 'status'); w.appendChild(b); }
      w.appendChild(h('div', 'xp-kick', 'Performance room'));
      w.appendChild(h('h2', 'xp-title', 'Live results vs the backtest'));
      var s = R.stats;
      w.appendChild(h('p', 'xp-sub', R.all.length ? R.all.length + ' closed live trade' + (R.all.length === 1 ? '' : 's') + ' · ' + md(R.all[0].day) + ' – ' + md(R.all[R.all.length - 1].day) + ' · data to ' + md(R.asof.day) : 'Live: nothing closed yet'));
      if (R.accts.length > 1) {
        var tabs = h('div', 'xp-tabs'); tabs.setAttribute('role', 'tablist');
        ['all'].concat(R.accts).forEach(function (a) {
          var bt = h('button', 'x-chip xp-tab' + (S.acct === a ? ' on' : ''), a === 'all' ? 'All accounts' : (INFO[a] ? INFO[a].name : a));
          bt.type = 'button'; bt.setAttribute('role', 'tab'); bt.setAttribute('aria-selected', S.acct === a ? 'true' : 'false');
          bt.addEventListener('click', function () { S.acct = a; S.scrub = null; S.cal = null; draw(); });
          tabs.appendChild(bt);
        });
        w.appendChild(tabs);
      }
      void s;
      return w;
    }

    function hero(R) {
      var s = R.stats, c = h('section', 'x-card x-card--raise xp-hero');
      var big = h('div', 'x-big x-num xp-big ' + tone(s.net) + (s.net > 0 ? ' is-up' : s.net < 0 ? ' is-dn' : ''), money(s.net, true)); c.appendChild(big);
      c.appendChild(h('div', 'xp-big-l', 'net live P&L after costs · ' + scopeWord(R).toLowerCase()));
      var lt = R.list.length ? R.list[R.list.length - 1] : null;
      if (lt) c.appendChild(h('div', 'xp-last', 'Last closed trade: ' + DOW[dayDow(lt.day)] + ' ' + md(lt.day) + (lt.hm ? ', ' + lt.hm + ' ET' : '') + ' · ' + money(lt.usd, true) + ' on ' + (INFO[lt.acct] ? INFO[lt.acct].name : '')));
      c.appendChild(ageChip(R, S.demo));
      var row = h('div', 'xp-hero-row');
      [[money(s.perMonth, true), '$ a month pace'], [s.n + '', 'trades'], [s.winPct + '%', 'win rate'], [fmtR(s.avgR), 'avg R']].forEach(function (p) {
        var k = h('div', 'xp-hk'); k.appendChild(h('b', null, p[0])); k.appendChild(h('span', null, p[1])); row.appendChild(k);
      });
      c.appendChild(row);
      if (s.n < MIN_N) c.appendChild(h('p', 'xp-warn', '⚠ ' + s.n + ' trade' + (s.n === 1 ? '' : 's') + ' is a tiny sample (need ' + MIN_N + '). The pace and rates can swing a lot.'));
      return c;
    }

    /* ----- equity + drawdown ----- */
    function equityCard(R) {
      var c = card('Equity curve', scopeWord(R) + ' · $ closed, by day'); c.classList.add('xp-wide'); c.firstChild.appendChild(ageChip(R, S.demo));
      var pts = R.equity, W = 360, H = 170, DH = 52, P = { l: 46, r: 10, t: 10, b: 18 };
      var lines = [{ key: 'cum', color: '#f1c14b', name: S.acct === 'all' ? 'All accounts' : (INFO[S.acct] ? INFO[S.acct].name : '') }];
      if (S.acct === 'all' && R.accts.length > 1) R.accts.forEach(function (a) { lines.push({ key: a, color: INFO[a] ? INFO[a].color : '#dacbf0', name: INFO[a] ? INFO[a].name : a }); });
      var vals = [0]; pts.forEach(function (p) { vals.push(p.cum); lines.forEach(function (l) { if (l.key !== 'cum') vals.push(p.per[l.key]); }); });
      var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals); if (hi === lo) { hi += 100; lo -= 100; }
      var pad = (hi - lo) * 0.08; hi += pad; lo -= pad;
      var ddLo = Math.min.apply(null, [-1].concat(pts.map(function (p) { return p.dd; })));
      var n = pts.length, xw = W - P.l - P.r;
      function X(i) { return P.l + (n <= 1 ? xw / 2 : i * xw / (n - 1)); }
      function Y(v) { return P.t + (hi - v) / (hi - lo) * (H - P.t - P.b); }
      function YD(v) { return H + 6 + (v / ddLo) * (DH - 10); }
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + (H + DH), 'class': 'xp-eq', role: 'img', 'aria-label': 'Equity curve: ' + money(R.stats.net, true) + ' over ' + n + ' trading days, worst drawdown ' + money(R.stats.maxDD) });
      var defs = sv('defs', {}), gr = sv('linearGradient', { id: 'xpEqFill', x1: 0, y1: 0, x2: 0, y2: 1 });
      gr.appendChild(sv('stop', { offset: '0', 'stop-color': '#f1c14b', 'stop-opacity': '.28' })); gr.appendChild(sv('stop', { offset: '1', 'stop-color': '#f1c14b', 'stop-opacity': '0' }));
      defs.appendChild(gr); svg.appendChild(defs);
      [hi - pad, 0, lo + pad].forEach(function (v, i) {
        if (i === 1 && (0 > hi || 0 < lo)) return;
        var y = Y(v); svg.appendChild(sv('line', { x1: P.l, x2: W - P.r, y1: y, y2: y, 'class': i === 1 ? 'xp-zero' : 'xp-grid' }));
        var t = sv('text', { x: P.l - 5, y: y + 3, 'class': 'xp-ax', 'text-anchor': 'end' }); t.textContent = money(Math.round(v)); svg.appendChild(t);
      });
      // drawdown band ("underwater")
      svg.appendChild(sv('line', { x1: P.l, x2: W - P.r, y1: H + 6, y2: H + 6, 'class': 'xp-grid' }));
      var tdd = sv('text', { x: P.l - 5, y: H + 14, 'class': 'xp-ax', 'text-anchor': 'end' }); tdd.textContent = 'DD'; svg.appendChild(tdd);
      var tdl = sv('text', { x: P.l - 5, y: H + DH - 2, 'class': 'xp-ax', 'text-anchor': 'end' }); tdl.textContent = money(Math.round(ddLo)); svg.appendChild(tdl);
      if (n) {
        var dp = 'M' + X(0) + ' ' + (H + 6); pts.forEach(function (p, i) { dp += ' L' + X(i) + ' ' + YD(p.dd); }); dp += ' L' + X(n - 1) + ' ' + (H + 6) + ' Z';
        svg.appendChild(sv('path', { d: dp, 'class': 'xp-dd' }));
        // area under the combined line
        var ap = 'M' + X(0) + ' ' + Y(0); pts.forEach(function (p, i) { ap += ' L' + X(i) + ' ' + Y(p.cum); }); ap += ' L' + X(n - 1) + ' ' + Y(0) + ' Z';
        svg.appendChild(sv('path', { d: ap, fill: 'url(#xpEqFill)' }));
        lines.slice().reverse().forEach(function (l) {
          var d = 'M' + X(0) + ' ' + Y(0);
          pts.forEach(function (p, i) { var v = l.key === 'cum' ? p.cum : p.per[l.key]; d += ' L' + X(i) + ' ' + Y(v); });
          var pa = sv('path', { d: d, stroke: l.color, 'class': 'xp-line' + (l.key === 'cum' ? ' main' : '') });
          svg.appendChild(pa);
        });
        pts.forEach(function (p, i) { svg.appendChild(sv('circle', { cx: X(i), cy: Y(p.cum), r: 2.6, 'class': 'xp-dot ' + tone(p.usd) })); });
      }
      var cur = sv('line', { x1: 0, x2: 0, y1: P.t, y2: H + DH - 2, 'class': 'xp-cursor', visibility: 'hidden' }); svg.appendChild(cur);
      var wrap = h('div', 'xp-eqwrap'); wrap.appendChild(svg); c.appendChild(wrap);
      var leg = h('div', 'xp-legend'); lines.forEach(function (l) { var s = h('span', 'xp-lg'); var sw = h('i', null); sw.style.background = l.color; s.appendChild(sw); s.appendChild(document.createTextNode(l.name)); leg.appendChild(s); });
      var sdd = h('span', 'xp-lg'); var sw2 = h('i', 'dd'); sdd.appendChild(sw2); sdd.appendChild(document.createTextNode('drawdown')); leg.appendChild(sdd);
      c.appendChild(leg);
      var read = h('div', 'xp-read'); read.setAttribute('aria-live', 'polite'); c.appendChild(read);
      function show(i) {
        if (!n) return; i = Math.max(0, Math.min(n - 1, i)); S.scrub = i;
        var p = pts[i]; cur.setAttribute('x1', X(i)); cur.setAttribute('x2', X(i)); cur.setAttribute('visibility', 'visible');
        while (read.firstChild) read.removeChild(read.firstChild);
        read.appendChild(h('b', null, md(p.day) + ' (' + DOW[dayDow(p.day)] + ')'));
        read.appendChild(h('span', tone(p.usd), 'day ' + money(p.usd, true) + ' · ' + p.n + ' trade' + (p.n === 1 ? '' : 's')));
        read.appendChild(h('span', tone(p.cum), 'total ' + money(p.cum, true)));
        read.appendChild(h('span', p.dd < 0 ? 'dn' : 'flat', p.dd < 0 ? 'below peak ' + money(p.dd) : 'at the peak'));
      }
      function at(ev) { var r = svg.getBoundingClientRect(); if (!r.width) return; var x = (ev.clientX - r.left) / r.width * W; show(n <= 1 ? 0 : Math.round((x - P.l) / xw * (n - 1))); }
      svg.addEventListener('pointerdown', at); svg.addEventListener('pointermove', function (ev) { if (ev.pointerType === 'mouse' || ev.buttons) at(ev); });
      svg.setAttribute('tabindex', '0');
      svg.addEventListener('keydown', function (ev) { if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') { ev.preventDefault(); show((S.scrub == null ? n - 1 : S.scrub) + (ev.key === 'ArrowLeft' ? -1 : 1)); } });
      show(S.scrub == null ? n - 1 : S.scrub);
      c.appendChild(h('p', 'xp-hint', 'Tap or drag the chart to scrub a day. Starts at $0: MFFU shows profit, not the account size.'));
      return c;
    }

    /* ----- calendar heatmap ----- */
    function calendarCard(R) {
      var c = card('Daily P&L calendar', scopeWord(R) + ' · mint = green day, red = red day'); c.firstChild.appendChild(ageChip(R, S.demo));
      var max = 1; R.equity.forEach(function (p) { if (Math.abs(p.usd) > max) max = Math.abs(p.usd); });
      var det = h('div', 'xp-read');
      R.months.forEach(function (m) {
        var mh = h('div', 'xp-mh'); mh.appendChild(h('b', null, m.label)); mh.appendChild(h('span', tone(m.usd), money(m.usd, true) + ' · ' + m.n + ' trade' + (m.n === 1 ? '' : 's'))); c.appendChild(mh);
        var g = h('div', 'xp-cal'); ['M', 'T', 'W', 'T', 'F'].forEach(function (d) { g.appendChild(h('span', 'xp-cdw', d)); });
        m.weeks.forEach(function (wk) {
          wk.forEach(function (cell) {
            if (!cell) { g.appendChild(h('span', 'xp-cc blank')); return; }
            var p = cell.p, b = h('button', 'xp-cc' + (p ? ' ' + tone(p.usd) : '') + (S.cal === cell.day ? ' sel' : ''));
            b.type = 'button';
            b.appendChild(h('span', 'xp-cd', cell.d));
            if (p) { var a = 0.18 + 0.82 * Math.min(1, Math.abs(p.usd) / max); b.style.setProperty('--a', a.toFixed(2)); b.appendChild(h('span', 'xp-cv', shortMoney(p.usd))); }
            b.setAttribute('aria-label', md(cell.day) + (p ? ': ' + money(p.usd, true) + ', ' + p.n + ' trades' : ': no trade'));
            b.addEventListener('click', function () { S.cal = cell.day; calDetail(det, R, cell.day); [].forEach.call(c.querySelectorAll('.xp-cc.sel'), function (x) { x.classList.remove('sel'); }); b.classList.add('sel'); });
            g.appendChild(b);
          });
        });
        c.appendChild(g);
      });
      c.appendChild(det);
      calDetail(det, R, S.cal || (R.equity.length ? R.equity[R.equity.length - 1].day : null));
      return c;
    }
    function calDetail(det, R, day) {
      while (det.firstChild) det.removeChild(det.firstChild);
      if (!day) return;
      var tr = R.list.filter(function (t) { return t.day === day; });
      det.appendChild(h('b', null, md(day) + ' (' + DOW[dayDow(day)] + ')'));
      if (!tr.length) { det.appendChild(h('span', 'flat', 'no live trade')); return; }
      tr.forEach(function (t) { det.appendChild(h('span', tone(t.usd), (INFO[t.acct] ? INFO[t.acct].name : '') + ' ' + (t.side || '') + ' ' + (t.hm || '') + ' ET · ' + money(t.usd, true) + (okN(t.r) ? ' · ' + fmtR(t.r) : '') + (t.exit ? ' · ' + String(t.exit).toLowerCase() : ''))); });
    }
    function shortMoney(v) { var a = Math.abs(v); return (v < 0 ? '−' : '+') + (a >= 1000 ? (a / 1000).toFixed(a >= 10000 ? 0 : 1) + 'k' : Math.round(a)); }

    /* ----- stats grid ----- */
    function statsCard(R) {
      var s = R.stats, c = card('The numbers', scopeWord(R) + ' · ' + md(s.from) + ' – ' + md(s.to) + ' · ' + s.spanDays + ' days'); c.firstChild.appendChild(ageChip(R, S.demo));
      var g = h('div', 'x-grid xp-grid4');
      var pf = s.pf == null ? (s.wins ? 'no loss yet' : '–') : s.pf.toFixed(2);
      [
        ['Trades', s.n, 'flat'], ['Trades / week', s.perWeek, 'flat'], ['Win rate', s.winPct + '%', 'flat'], ['Profit factor', pf, s.pf == null ? 'flat' : s.pf >= 1 ? 'up' : 'dn'],
        ['Avg win', money(s.avgWin, true), 'up'], ['Avg loss', money(s.avgLoss), 'dn'], ['Per trade (expectancy)', money(s.exp, true), tone(s.exp)], ['Max drawdown', money(s.maxDD), s.maxDD < 0 ? 'dn' : 'flat'],
        ['Best day', s.best ? money(s.best.usd, true) + ' · ' + md(s.best.day) : '–', 'up'], ['Worst day', s.worst ? money(s.worst.usd, true) + ' · ' + md(s.worst.day) : '–', s.worst && s.worst.usd < 0 ? 'dn' : 'flat'],
        ['Avg time in trade', mins(s.avgMins), 'flat'], ['$ a month (pace)', money(s.perMonth, true), tone(s.perMonth)]
      ].forEach(function (k) { var t = h('div', 'x-metric xp-stat' + (k[2] === 'up' ? ' is-up' : k[2] === 'dn' ? ' is-dn' : '')); t.appendChild(h('span', 'x-metric__k xp-sl', k[0])); t.appendChild(h('b', 'x-metric__v x-num xp-sv ' + k[2], k[1])); g.appendChild(t); });
      c.appendChild(g);
      return c;
    }

    /* ----- splits ----- */
    function splitsCard(R) {
      var c = card('Where the money comes from', 'Splits · ' + scopeWord(R)); c.firstChild.appendChild(ageChip(R, S.demo));
      var sp = R.splits;
      [['By bot (the trade\'s own tag)', sp.bot, function (k) { return k === 'LIT' ? 'Zlarior (LIT)' : k === 'ATLAS' ? 'ATLAS' : 'Untagged'; }],
        ['By account', sp.acct, function (k) { return INFO[k] ? INFO[k].name : k; }],
        ['By entry hour (ET)', sp.hour, function (k) { var hh = +k; return (hh % 12 || 12) + (hh < 12 ? ' am' : ' pm'); }],
        ['By weekday', sp.dow, function (k) { return k; }]].forEach(function (blk) {
        c.appendChild(h('h4', 'xp-h4', blk[0]));
        var max = 1; blk[1].forEach(function (x) { if (Math.abs(x.usd) > max) max = Math.abs(x.usd); });
        var list = h('div', 'xp-bars');
        blk[1].forEach(function (x) {
          var row = h('div', 'xp-bar'); row.appendChild(h('span', 'xp-bl', blk[2](x.key)));
          var track = h('span', 'xp-bt'), fill = h('i', tone(x.usd)); var w = (Math.abs(x.usd) / max * 50);
          fill.style.width = w.toFixed(1) + '%'; fill.style.left = x.usd < 0 ? (50 - w).toFixed(1) + '%' : '50%';
          track.appendChild(fill); row.appendChild(track);
          row.appendChild(h('b', 'xp-bv ' + tone(x.usd), x.n ? money(x.usd, true) : '–'));
          row.appendChild(h('span', 'xp-bn', x.n ? x.n + ' · ' + x.winPct + '%' : 'none'));
          list.appendChild(row);
        });
        c.appendChild(list);
      });
      c.appendChild(h('p', 'xp-hint', 'Right column: trades · win rate. Zlarior\'s accounts also run ATLAS (combo), so one account can hold both bots; a PC fill with no bot tag shows as Untagged and stays out of the live-vs-backtest check. With this few trades a split is a story, not a rule.'));
      return c;
    }

    /* ----- live vs backtest ----- */
    function vsCard(R) {
      var c = card('Live vs backtest', 'Per bot, every account it runs on'); c.classList.add('xp-wide'); c.firstChild.appendChild(ageChip(R, S.demo));
      R.bots.forEach(function (b) {
        var box = h('div', 'xp-vs'), top = h('div', 'xp-vs-top');
        top.appendChild(h('b', 'xp-vs-name', b.name));
        top.appendChild(h('span', 'xp-pill ' + b.verdict.tone + (b.verdict.early ? ' early' : ''), (b.verdict.early && b.live.n ? 'early read: ' : '') + b.verdict.word));
        box.appendChild(top);
        box.appendChild(h('p', 'xp-note', b.verdict.line));
        if (b.verdict.warn) box.appendChild(h('p', 'xp-warn', '⚠ ' + b.verdict.warn));
        var tbl = h('div', 'xp-tbl'), cols = [{ label: 'Live so far', live: true, from: b.live.from, to: b.live.to, n: b.live.n || 0, perWeek: b.live.perWeek, winPct: b.live.winPct, pf: b.live.pf, perMonth: b.live.perMonth, avgR: b.live.avgR, net: b.live.net, maxDD: b.live.maxDD, wins: b.live.wins }].concat(b.ref.slice(0, 3));
        tbl.style.setProperty('--cols', cols.length);
        tbl.appendChild(h('span', 'xp-th', ''));
        cols.forEach(function (col) { var th = h('span', 'xp-th' + (col.live ? ' live' : ''), col.label); tbl.appendChild(th); });
        var rows = [
          ['Dates', function (x) { return x.from ? md(x.from) + ' – ' + md(x.to) : x.to ? 'to ' + md(x.to) : '–'; }],
          ['Trades', function (x) { return okN(x.n) ? String(x.n) : '–'; }],
          ['Trades / week', function (x) { return okN(x.perWeek) ? x.perWeek.toFixed(2) : '–'; }],
          ['Win rate', function (x) { return okN(x.winPct) ? x.winPct + '%' : '–'; }],
          ['Profit factor', function (x) { return okN(x.pf) ? x.pf.toFixed(2) : x.live && x.wins ? 'no loss yet' : '–'; }],
          ['Avg R / trade', function (x) { return x.live ? fmtR(x.avgR) : x.label.indexOf('research') >= 0 ? fmtR(b.bt.avgR) : '–'; }],
          ['$ a month', function (x) { return okN(x.perMonth) ? money(x.perMonth, true) : '–'; }],
          ['Max drawdown', function (x) { return okN(x.maxDD) ? money(x.maxDD) : '–'; }]
        ];
        rows.forEach(function (rw) {
          tbl.appendChild(h('span', 'xp-td l', rw[0]));
          cols.forEach(function (col) { tbl.appendChild(h('span', 'xp-td' + (col.live ? ' live' : ''), rw[1](col))); });
        });
        var sc = h('div', 'xp-tblwrap'); sc.appendChild(tbl); box.appendChild(sc);
        c.appendChild(box);
      });
      c.appendChild(h('p', 'xp-hint', 'Backtest $ are at the backtest\'s size (LIT: $800 risk); live trades run smaller, so the verdict compares R a trade, not $. Backtests are replays on CME NQ futures bars with costs in, not money made.'));
      return c;
    }

    /* ----- R histogram ----- */
    function histCard(R) {
      var c = card('R-multiple spread', scopeWord(R) + ' · how big wins and losses are'); c.firstChild.appendChild(ageChip(R, S.demo));
      var L = R.hist.live, B = R.hist.bt, W = 360, H = 150, P = { l: 8, r: 8, t: 16, b: 22 }, nb = L.bins.length, bw = (W - P.l - P.r) / nb;
      var mx = 0.05; L.bins.concat(B.bins).forEach(function (b) { if (b.pct > mx) mx = b.pct; });
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, 'class': 'xp-hist', role: 'img', 'aria-label': 'R distribution: ' + L.n + ' live trades vs ' + B.n + ' backtest trades' });
      L.bins.forEach(function (b, i) {
        var x = P.l + i * bw, hh = (H - P.t - P.b) * b.pct / mx, hb = (H - P.t - P.b) * B.bins[i].pct / mx;
        if (B.n) svg.appendChild(sv('rect', { x: x + 2, y: H - P.b - hb, width: bw - 4, height: Math.max(0, hb), 'class': 'xp-hb' }));
        if (b.n) {
          svg.appendChild(sv('rect', { x: x + bw * 0.22, y: H - P.b - hh, width: bw * 0.56, height: Math.max(1, hh), rx: 2, 'class': 'xp-hl ' + (i === 0 ? 'dn' : i === 1 ? 'flat' : 'up') }));
          var t = sv('text', { x: x + bw / 2, y: H - P.b - hh - 4, 'class': 'xp-hn', 'text-anchor': 'middle' }); t.textContent = String(b.n); svg.appendChild(t);
        }
        var lb = sv('text', { x: x + bw / 2, y: H - 6, 'class': 'xp-ax', 'text-anchor': 'middle' }); lb.textContent = b.label; svg.appendChild(lb);
      });
      c.appendChild(svg);
      var leg = h('div', 'xp-legend');
      var a = h('span', 'xp-lg'); a.appendChild(h('i', 'live')); a.appendChild(document.createTextNode('live (' + L.n + ' trades, count on top)')); leg.appendChild(a);
      if (B.n) { var b2 = h('span', 'xp-lg'); b2.appendChild(h('i', 'bt')); b2.appendChild(document.createTextNode('backtest share (' + B.n + ' trades)')); leg.appendChild(b2); }
      c.appendChild(leg);
      c.appendChild(h('p', 'xp-hint', 'The plan is many −1R losses paid for by a few far targets (up to 8R). Bars are the share of trades in each bucket.'));
      return c;
    }

    function footer(R) {
      var f = h('footer', 'xp-foot');
      f.appendChild(h('b', null, S.demo ? 'Sources (DEMO fixture)' : 'Sources and age'));
      R.sources.forEach(function (s) { f.appendChild(h('span', null, s.name + ': ' + (s.n != null ? s.n + ' live trade' + (s.n === 1 ? '' : 's') + ', ' : '') + (s.to ? 'to ' + md(s.to) + ', ' : '') + s.age)); });
      if (!R.sources.length) f.appendChild(h('span', null, 'No feed could be read.'));
      f.appendChild(h('span', 'xp-fine', 'Closed live trades only (paper and backtest never mix in). Bot record = an estimate of the broker\'s $. Display only, nothing here trades.'));
      return f;
    }

    function scopeWord(R) { return S.acct === 'all' ? 'Combined, ' + R.nAccts + ' account' + (R.nAccts === 1 ? '' : 's') : 'One account: ' + (INFO[S.acct] ? INFO[S.acct].name : ''); }
    function skeleton() {
      var s = h('div', 'x-card xp-skel'); s.setAttribute('aria-busy', 'true');
      s.appendChild(h('div', 'xp-kick', 'Performance room'));
      for (var i = 0; i < 4; i++) s.appendChild(h('div', 'x-skel xp-sk' + (i === 0 ? ' x-skel--big big' : ' x-skel--line')));
      s.appendChild(h('p', 'xp-hint', 'Reading the trade feeds…'));
      return s;
    }

    var api = { redraw: function () { if (S.data) draw(); }, setAcct: function (a) { S.acct = a; if (S.data) draw(); }, state: S };
    if (reduced()) el.classList.add('xp-still');
    return api;
  }

  var NQX = root.NQX = root.NQX || {};
  NQX.perf = { mount: mount, core: core };
  if (typeof module !== 'undefined' && module.exports) module.exports = core;
})(typeof window !== 'undefined' ? window : globalThis);
