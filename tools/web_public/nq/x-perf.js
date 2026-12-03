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
    z25k2: 'z25k2', b25k_2: 'z25k2', rapid: 'rapid', rapid25: 'rapid',
    rapid2: 'rapid2', rapid3: 'rapid3'   // w8-rapidtonight-rt: the 2nd / 3rd Rapid EOD 25K (and trades.json's 'rapid25') were dropped
  };
  var INFO = {
    z50k: { name: 'Zlarior 50K', bot: 'LIT', botName: 'Zlarior', color: '#9d59ee' },
    atlas25: { name: 'ATLAS 25K', bot: 'ATLAS', botName: 'ATLAS', color: '#77db89', only: true },
    z25k2: { name: 'Zlarior 25K #2', bot: 'LIT', botName: 'Zlarior', color: '#c9a7f5' },
    rapid: { name: 'Rapid EOD 25K', bot: 'LIT', botName: 'Zlarior', color: '#dacbf0' },
    rapid2: { name: 'Rapid EOD 25K #2', bot: 'LIT', botName: 'Zlarior', color: '#f1c14b' },
    rapid3: { name: 'Rapid EOD 25K #3', bot: 'LIT', botName: 'Zlarior', color: '#e8a0c8' }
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
    // one list with Journal: a book-only row (week_review) with the same entry minute (±2) + side + $ (±$1) as a PC fill / ledger row on another account is
    // the same trade filed under the wrong account: keep the fill (the broker's account), drop the book row
    order = order.filter(function (k) {
      var t = map[k]; if (t.from.length !== 1 || t.from[0] !== 'wr' || !okN(t.t)) return true;
      var m = Math.round(t.t / 60);
      var hit = null;
      order.forEach(function (k2) { var u = map[k2]; if (!hit && u !== t && (u.from.indexOf('pc') >= 0 || u.from.indexOf('trades') >= 0) && u.acct !== t.acct && okN(u.t) && Math.abs(Math.round(u.t / 60) - m) <= 2 && Math.abs(u.usd - t.usd) <= 1 && (!t.side || !u.side || String(t.side).toUpperCase() === String(u.side).toUpperCase())) hit = u; });
      if (!hit) return true;
      for (var f in t) if (hit[f] == null && t[f] != null && f !== 'acct') hit[f] = t[f];          // the book's bot tag / R carry over
      hit.from.push('wr');
      return false;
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
    out.age = live ? { to: asof.day, ageS: live.ageS, age: live.age, t: live.t } : null;
    out.sumR = Math.round(list.reduce(function (a, t) { return a + (okN(t.r) ? t.r : 0); }, 0) * 100) / 100;
    out.nAccts = filt === 'all' ? accts.length : 1;
    out.gaps = coverage(src, c.live, asof.day).gaps;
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
    var today = et(now);
    out.forEach(function (s) {
      s.ageS = s.t ? Math.max(0, now - s.t) : null; s.age = ageWord(s.ageS);
      var b = s.t ? et(s.t) : null;              // the exact build date (ET): no "N days" rounding to argue about
      s.built = !b ? 'build time unknown' : today && b.day === today.day ? 'updated ' + b.hm + ' ET' : 'updated ' + md(b.day);
    });
    return out;
  }

  /* ---------- words + numbers ---------- */
  function money(v, sign) {
    if (!okN(v)) return '–';
    var a = Math.abs(v), s = a >= 1000 ? a.toLocaleString('en-US', { maximumFractionDigits: 0 }) : a.toLocaleString('en-US', { minimumFractionDigits: a % 1 ? 2 : 0, maximumFractionDigits: 2 });
    return (v < 0 ? '−' : sign && v > 0 ? '+' : '') + '$' + s;
  }
  function fmtR(v) { return okN(v) ? (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(2) + 'R' : '–'; }
  function ageWord(s) { if (!okN(s)) return 'age unknown'; if (s < 90) return 'just now'; if (s < 5400) return Math.round(s / 60) + ' min old'; if (s < 129600) return Math.round(s / 3600) + ' h old'; var d = Math.floor(s / 86400); return d + ' day' + (d === 1 ? '' : 's') + ' old'; }
  function md(d) { if (!isDay(d)) return '–'; return MON[+d.slice(5, 7) - 1] + ' ' + (+d.slice(8, 10)); }
  function mins(m) { if (!okN(m)) return '–'; return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + (m % 60 ? (m % 60) + ' min' : ''); }

  /* ---------- coverage: which trading days some live source covers; a gap = days no source covers (then $/month, PF are "partial") ---------- */
  function coverage(src, live, asofDay) {
    var iv = [], tj = src && src.trades, wr = src && src.wr, lite = src && src.lite;
    if (isObj(tj)) { var up = isObj(tj.upto) ? [tj.upto.live_lit, tj.upto.live_atlas].filter(isDay).sort() : []; var f0 = null;
      arr(tj.trades).forEach(function (t) { if (isObj(t) && t.src === 'live' && isDay(t.day) && (!f0 || t.day < f0)) f0 = t.day; });
      if (f0 && up.length) iv.push([f0, up[up.length - 1]]); }
    if (isObj(wr) && isDay(wr.today)) { var ks = arr(wr.weeks).map(function (w) { return isObj(w) ? w.key : null; }).filter(isDay).sort(); if (ks.length) iv.push([ks[0], wr.today]); }
    if (isObj(lite) && isObj(lite.at)) {
      // the PC keeps the newest N fills per account: an account with a FULL list may have dropped older ones, so the post covers
      // from the latest first-fill among full lists; a short list is the account's whole window and does not limit it
      var lists = arr(lite.at.a).filter(isObj).map(function (a) { return arr(a.tr).filter(function (r) { return Array.isArray(r) && okN(+r[0]); }); });
      var cap = Math.max.apply(null, [0].concat(lists.map(function (l) { return l.length; })));
      var firsts = lists.filter(function (l) { return l.length && l.length >= cap; }).map(function (l) { var d = null; l.forEach(function (r) { var e = et(+r[0]); if (e) { var c = cmeDay(e); if (!d || c < d) d = c; } }); return d; }).filter(isDay).sort();
      var tt = okN(+lite.at.t) ? et(+lite.at.t) : null;
      if (firsts.length && tt) iv.push([firsts[firsts.length - 1], tt.day]);
    }
    var from = live.length ? live[0].day : null, to = asofDay; if (!from || !to) return { gaps: [] };
    var gaps = [], cur = null, n = dayNum(from), end = dayNum(to);
    for (; n <= end; n++) {
      var d = new Date(n * 864e5).toISOString().slice(0, 10), w = dayDow(d); if (w === 0 || w === 6) continue;
      var ok = iv.some(function (x) { return d >= x[0] && d <= x[1]; });
      if (!ok) { if (!cur) { cur = [d, d]; gaps.push(cur); } else cur[1] = d; } else cur = null;
    }
    return { gaps: gaps };
  }

  /* ---------- payouts (business/accounts.json accounts[].funded.payouts [{day, usd}]): gold markers on the equity ---------- */
  function payouts(src, R) {
    var out = [], biz = src && src.biz, pts = R && R.equity || [];
    arr(isObj(biz) && biz.accounts).forEach(function (a) {
      if (!isObj(a)) return; var ak = acctKey(a.key) || acctKey(arr(a.pc)[0]); if (!ak) return;
      if (R && R.acct && R.acct !== 'all' && R.acct !== ak) return;
      arr(isObj(a.funded) && a.funded.payouts).forEach(function (p) {
        if (!isObj(p) || !isDay(p.day) || !okN(+p.usd)) return;
        var i = null; for (var k = 0; k < pts.length; k++) if (pts[k].day <= p.day) i = k;
        out.push({ acct: ak, day: p.day, usd: +p.usd, i: i });
      });
    });
    return out;
  }
  /* ---------- the month plan: business/accounts.json accounts[].usd_month (an ESTIMATE per live account), summed ---------- */
  function monthPlan(src) {
    var biz = src && src.biz, sum = 0, n = 0;
    arr(isObj(biz) && biz.accounts).forEach(function (a) {
      if (!isObj(a) || String(a.status || '') !== 'live' || HIDE.test(String(a.key || ''))) return;
      var m = /([\d,]+)/.exec(String(a.usd_month || '')); if (!m) return; var v = +m[1].replace(/,/g, ''); if (okN(v) && v > 0) { sum += v; n++; }
    });
    return sum ? { usd: sum, n: n, updated: isObj(biz) && isDay(biz.updated) ? biz.updated : null } : null;
  }
  // a month's trading days (Mon-Fri) and how many are done by `day`
  function monthDays(day) {
    var y = +day.slice(0, 4), m = +day.slice(5, 7), last = new Date(Date.UTC(y, m, 0)).getUTCDate(), all = 0, done = 0;
    for (var d = 1; d <= last; d++) { var ds = day.slice(0, 8) + (d < 10 ? '0' : '') + d, w = dayDow(ds); if (w === 0 || w === 6) continue; all++; if (ds <= day) done++; }
    return { all: all, done: done };
  }
  // the terrain grid: trading days x ET entry hours, $ per cell
  function grid(list, asofDay) {
    list = arr(list); if (!list.length) return null;
    var from = list[0].day, to = isDay(asofDay) && asofDay > list[list.length - 1].day ? asofDay : list[list.length - 1].day, days = [];
    for (var n = dayNum(from); n <= dayNum(to); n++) { var d = new Date(n * 864e5).toISOString().slice(0, 10), w = dayDow(d); if (w > 0 && w < 6) days.push(d); }
    var h0 = 2, h1 = 15; list.forEach(function (t) { if (okN(t.hour)) { if (t.hour < h0) h0 = t.hour; if (t.hour > h1) h1 = t.hour; } });
    var cells = {}, max = 1;
    list.forEach(function (t) {
      var di = days.indexOf(t.day); if (di < 0 || !okN(t.hour)) return;
      var k = di + ':' + t.hour; if (!cells[k]) cells[k] = { di: di, day: t.day, hour: t.hour, usd: 0, n: 0, bots: {} };
      var c = cells[k]; c.usd = r2(c.usd + t.usd); c.n++; c.bots[t.bot] = 1;
    });
    var list2 = Object.keys(cells).map(function (k) { var c = cells[k]; if (Math.abs(c.usd) > max) max = Math.abs(c.usd); return c; });
    return { days: days, h0: h0, h1: h1, cells: list2, max: max };
  }
  // weekday x hour heat: net $ and count per cell
  function heat(list) {
    var g = {}, max = 1;
    arr(list).forEach(function (t) { if (!okN(t.hour)) return; var w = dayDow(t.day); if (w < 1 || w > 5) return; var k = w + ':' + t.hour; if (!g[k]) g[k] = { w: w, hour: t.hour, usd: 0, n: 0, wins: 0 }; g[k].usd = r2(g[k].usd + t.usd); g[k].n++; if (t.usd > 0) g[k].wins++; });
    var cells = Object.keys(g).map(function (k) { if (Math.abs(g[k].usd) > max) max = Math.abs(g[k].usd); return g[k]; });
    return { cells: cells, max: max };
  }
  // per-strategy streams: cumulative $ per bot by trading day
  function streams(list) {
    var days = [], by = {};
    arr(list).forEach(function (t) { if (days.indexOf(t.day) < 0) days.push(t.day); });
    days.sort();
    var bots = ['LIT', 'ATLAS', '?'].filter(function (b) { return arr(list).some(function (t) { return t.bot === b; }); });
    bots.forEach(function (b) { var run = 0; by[b] = days.map(function (d) { arr(list).forEach(function (t) { if (t.day === d && t.bot === b) run += t.usd; }); return r2(run); }); });
    return { days: days, bots: bots, by: by };
  }
  var core = { monthPlan: monthPlan, monthDays: monthDays, grid: grid, heat: heat, streams: streams, coverage: coverage, payouts: payouts, collect: collect, stats: stats, equity: equity, months: months, splits: splits, hist: hist, verdict: verdict, room: room,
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
  var FEEDJSON = null;                    // ctx.feed.json(url): the frame's shared memo (one trades.json for Perf + Journal)
  function early(rel, base) {             // the page head's NQ_EARLY promises (index.html), else a fresh GET
    if (FEEDJSON) { try { var pj = FEEDJSON(rel); if (pj && typeof pj.then === 'function') return pj.then(function (x) { return x || getJSON(base + rel); }); } catch (e) { /* own GET */ } }
    var E = root.NQ_EARLY && root.NQ_EARLY.json;
    if (E && E[rel] && typeof E[rel].then === 'function') return E[rel].then(function (x) { return x || getJSON(base + rel); });
    return getJSON(base + rel);
  }
  function withTimeout(p, ms) { return Promise.race([p, new Promise(function (r) { setTimeout(function () { r(null); }, ms); })]); }

  function load(ctx) {
    var base = ctx.base || './', f = isObj(ctx.feed) ? ctx.feed : {};
    FEEDJSON = typeof f.json === 'function' ? f.json : null;
    if (ctx.demo) return getJSON(base + 'x-perf.fixture.json').then(function (x) { return { src: isObj(x) ? x : {}, demo: true }; });
    var F = root.NQ_FEED;
    return Promise.all([
      f.trades ? f.trades : early('../trading/trades.json', base),
      f.wr ? f.wr : FEEDJSON ? early('week_review.json', base) : getJSON(base + 'week_review.json'),
      f.edge ? f.edge : early('../edge.json', base),
      f.biz ? f.biz : early('../business/accounts.json', base),
      f.lite ? f.lite : F && F.latest ? withTimeout(Promise.resolve().then(function () { return F.latest(); }).catch(function () { return null; }), 8000)
        : root.PC_FEED && root.PC_FEED.fetchLatest ? withTimeout(Promise.resolve().then(function () { return root.PC_FEED.fetchLatest({ feedUrl: base + '../status_feed.json' }); }).catch(function () { return null; }), 12000) : null
    ]).then(function (a) {
      var src = { trades: a[0], wr: a[1], edge: a[2], biz: a[3], lite: a[4] };
      if (!a[0] && !a[1] && !a[4]) return getJSON(base + 'x-perf.fixture.json').then(function (x) { return { src: isObj(x) ? x : {}, demo: true, fellBack: true }; });
      return { src: src, demo: false };
    });
  }

  function mount(el, ctx) {
    if (!el) return null;
    ctx = ctx || {};
    var S = { acct: 'all', data: null, demo: !!ctx.demo, fellBack: false, scrub: null, cal: null };
    el.classList.add('xp'); el.classList.add('x-root');
    while (el.firstChild) el.removeChild(el.firstChild);
    ['head', 'terr', 'beacon', 'streams', 'heat', 'stats', 'more', 'foot'].forEach(function (n) { el.appendChild(placeholder(n)); });
    el.setAttribute('aria-busy', 'true');
    var started = false;
    function start() {
      if (started) return; started = true;
      // nothing heavy inside the fetch callback: the maths and the build run in later slices
      load(ctx).then(function (r) { S.data = r.src; S.demo = r.demo; S.fellBack = !!r.fellBack; later(function () { el.removeAttribute('aria-busy'); draw(); }); })
        .catch(function () { S.data = {}; later(function () { el.removeAttribute('aria-busy'); draw(); }); });
    }
    if ('IntersectionObserver' in root && !ctx.eager) {
      var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); start(); } }, { rootMargin: '600px 0px' });
      io.observe(el);
    } else start();
    try { root.addEventListener('nqx:motion', function () { if (S.data && el.isConnected) draw(); }); } catch (e) { /* old browser */ }
    if (root.NQ_FEED && root.NQ_FEED.on && !ctx.demo && !(ctx.feed && ctx.feed.lite)) {
      try { root.NQ_FEED.on(function (p) { if (!S.data || S.demo || !isObj(p)) return; var k = JSON.stringify([p.at && p.at.t]); if (k === S.liteKey) return; S.liteKey = k; S.data.lite = p; draw(); }); } catch (e) { /* history alone still draws */ }
    }

    /* ======================= v6: the PERF deck ======================= */
    // design's kit (x-design v6) when the page has it; the room's own markup otherwise
    function V7() { var D = KIT(); return !!(D && D.holo && D.decode && D.scan); }    // design v7: holo panels, decode, micro-labels
    function srcMicro(R) { var n = R.sources.filter(function (x) { return x.n; }).length; return 'SRC ' + n + ' FEED' + (n === 1 ? '' : 'S') + ' · ' + R.list.length + ' TRADE' + (R.list.length === 1 ? '' : 'S'); }
    function KIT() { var D = root.NQX && root.NQX.design; return D && D.card && D.tile && D.age ? D : null; }
    // closed trades are a daily ledger: design's trading-day chip ("today" / "Nov 27", red "STALE Nov 27" past 1 trading day)
    var AGE = { tradingDay: true, lag: 1 };
    function ageEl(R) { var D = KIT(); if (D) return D.age(R.age ? R.age.t : null, { tradingDay: true, lag: 1, demo: S.demo }).el; return ageChip(R, S.demo); }
    function box(R, title, icon, cls, body, o) {
      var D = KIT(); o = o || {};
      if (D) { var k = D.card({ title: title, icon: icon, micro: V7() ? o.micro : null, z: o.z || 2, ts: R.age ? R.age.t : null, ageOpts: AGE, demo: S.demo, tilt: true, cls: cls, body: body }); if (V7() && D.parallax && o.par) D.parallax(k.el, o.par); return k.el; }
      var c = h('section', 'xp-glass ' + cls), hd = h('div', 'xp-hd'); hd.appendChild(h('span', 'xp-tk', title)); hd.appendChild(ageChip(R, S.demo)); c.appendChild(hd);
      [].concat(body).forEach(function (n) { if (n) c.appendChild(n); });
      return c;
    }
    function later(fn) { if (root.requestIdleCallback) root.requestIdleCallback(fn, { timeout: 250 }); else setTimeout(fn, 16); }
    function nextFrame(fn) { if (root.requestAnimationFrame) root.requestAnimationFrame(fn); else setTimeout(fn, 16); }
    function draw() {
      var R = core.room(S.data || {}, { acct: S.acct });
      R.payouts = core.payouts(S.data || {}, R);
      S.R = R;
      if (S.gl && S.gl.dispose) { try { S.gl.dispose(); } catch (e) { /* gone */ } }
      S.gl = null;
      // one card per frame (no long task); each lands in a placeholder of its final height (no layout shift)
      var gen = S.gen = (S.gen || 0) + 1, first = !S.drawn; S.drawn = true;
      var parts = [['head', head]].concat(R.all.length ? [['terr', terrainCard], ['beacon', beaconCard], ['streams', streamsCard], ['heat', heatCard], ['stats', gauges]] : [['empty', emptyCard]], [['more', moreCard], ['foot', footer]]);
      var old = el.querySelectorAll('[data-xp]'), byName = {};
      for (var o = 0; o < old.length; o++) byName[old[o].getAttribute('data-xp')] = old[o];
      while (el.firstChild) el.removeChild(el.firstChild);
      var phs = parts.map(function (p) { var ph = byName[p[0]] || placeholder(p[0]); el.appendChild(ph); return ph; });
      // cards are built one per frame into a hidden stage, then all swap in at once (the page never moves twice)
      var i = 0, built = [], box0 = null;
      if (first) { box0 = h('div', 'xp-stagebox'); box0.setAttribute('aria-hidden', 'true'); el.appendChild(box0); }
      function swap() {
        for (var j = 0; j < built.length; j++) { if (phs[j].parentNode === el) el.replaceChild(built[j], phs[j]); else el.appendChild(built[j]); }
        if (box0 && box0.parentNode) box0.parentNode.removeChild(box0);
      }
      function step() {
        if (gen !== S.gen) { if (box0 && box0.parentNode) box0.parentNode.removeChild(box0); return; }
        while (i < parts.length) {
          var node = parts[i][1](R); node.setAttribute('data-xp', parts[i][0]); built.push(node);
          if (box0) box0.appendChild(node); i++;
          if (first) break;                              // first open: exactly one card per frame
        }
        if (i < parts.length) { if (root.requestAnimationFrame) requestAnimationFrame(step); else setTimeout(step, 16); }
        else swap();
      }
      if (first) nextFrame(step); else step();          // first open: the maths had this slice; the cards start next frame
    }
    function emptyCard() {
      var c = h('section', 'xp-glass xp-empty');
      c.appendChild(h('b', null, 'No closed live trade yet'));
      c.appendChild(h('span', null, 'Fills in after the first close.'));
      return c;
    }
    // placeholders at the cards' final heights (x-perf.css .xp-ph--*) hold the layout while the data loads
    function placeholder(name) { var p = h('div', 'xp-ph xp-ph--' + name); p.setAttribute('data-xp', name); p.setAttribute('aria-hidden', 'true'); return p; }

    function head(R) {
      var w = h('header', 'xp-top');
      if (S.demo) { var b = h('div', 'xp-demo x-demo', S.fellBack ? 'DEMO · live files did not load' : 'DEMO · example numbers'); b.setAttribute('role', 'status'); w.appendChild(b); }
      var gapWord = R.gaps && R.gaps.length ? 'partial: no record ' + R.gaps.map(function (g) { return g[0] === g[1] ? md(g[0]) : md(g[0]) + '–' + (g[0].slice(0, 7) === g[1].slice(0, 7) ? String(+g[1].slice(8)) : md(g[1])); }).join(', ') : '';
      var lt = R.all.length ? R.all[R.all.length - 1] : null, sub = lt ? R.all.length + ' trades · ' + md(R.all[0].day) + '–' + md(lt.day) + ' · last ' + DOW[dayDow(lt.day)] + ' ' + md(lt.day) : 'No closed trade yet';
      var D = KIT();
      if (gapWord) sub += ' · ' + gapWord;
      if (D && D.sechead) { var sh = D.sechead({ icon: 'perf', title: 'Live vs backtest', sub: sub }); sh.classList.add('xp-sechead');
        var sp = sh.querySelector('p'); if (sp) { sp.classList.add('xp-subrow'); var sx = h('span', 'xp-subtx', sub); sp.textContent = ''; sp.appendChild(sx); sp.appendChild(ageEl(R)); } else sh.appendChild(ageEl(R));
        w.appendChild(sh); }
      else {
        w.appendChild(h('h2', 'xp-title', 'Live vs backtest'));
        w.appendChild(h('p', 'xp-sub', sub));
        var ag = ageChip(R, S.demo); ag.classList.add('xp-age-line'); w.appendChild(ag);
      }
      if (R.accts.length > 1) {
        var tabs = h('div', 'xp-tabs'); tabs.setAttribute('role', 'tablist');
        ['all'].concat(R.accts).forEach(function (a) {
          var bt = h('button', 'xp-tab' + (S.acct === a ? ' on' : ''), a === 'all' ? 'All' : (INFO[a] ? INFO[a].name : a));
          bt.type = 'button'; bt.setAttribute('role', 'tab'); bt.setAttribute('aria-selected', S.acct === a ? 'true' : 'false');
          bt.addEventListener('click', function () { S.acct = a; S.scrub = null; S.cal = null; draw(); });
          tabs.appendChild(bt);
        });
        w.appendChild(tabs);
      }
      return w;
    }

    /* ----- the 3D equity ribbon (NQX.gl, one shared context) or its 2D poster ----- */
    function ribbonCard(R) {
      var s = R.stats, D = KIT(), c, scope = S.acct === 'all' ? R.nAccts + ' accounts combined' : (INFO[S.acct] ? INFO[S.acct].name : '');
      if (D && D.hero) {
        var hr = D.hero({ k: 'Net live P&L', icon: 'dollar', usd: s.net, r: null, ts: R.age ? R.age.t : null, ageOpts: AGE, demo: S.demo, live: true, micro: srcMicro(R), sub: scope });
        c = hr.el; c.classList.add('xp-rib', 'xp-kit');
      } else {
        c = h('section', 'xp-glass xp-rib');
        var top = h('div', 'xp-rib-top');
        var big = h('div', 'xp-big ' + tone(s.net)); big.appendChild(odo(money(s.net, true))); top.appendChild(big);
        top.appendChild(h('div', 'xp-big-l', scope));
        c.appendChild(top);
      }
      hud(c, pts0(R) + ' TRADING DAYS');
      var stage = h('div', 'xp-stage'); stage.setAttribute('role', 'img');
      stage.setAttribute('aria-label', 'Equity ' + money(s.net, true) + ', worst drawdown ' + money(s.maxDD) + (R.payouts.length ? ', ' + R.payouts.length + ' payouts' : ''));
      c.appendChild(stage);
      var read = h('div', 'xp-read'); read.setAttribute('aria-live', 'polite'); c.appendChild(read);
      var leg = h('div', 'xp-legend');
      [['gold', 'equity'], ['dn', 'drawdown'], ['pay', R.payouts.length ? 'payout' : 'no payout yet']].forEach(function (l) { var x = h('span', 'xp-lg'); x.appendChild(h('i', l[0])); x.appendChild(document.createTextNode(l[1])); leg.appendChild(x); });
      c.appendChild(leg);
      var pts = R.equity, n = pts.length, poster = null;
      function show(i) {
        if (!n) return; i = Math.max(0, Math.min(n - 1, i)); S.scrub = i;
        var p = pts[i];
        while (read.firstChild) read.removeChild(read.firstChild);
        var td = et(Date.now() / 1000), whole = function (v) { return money(Math.round(v), true); };
        read.appendChild(h('b', null, td && td.day === p.day ? 'Today' : DOW[dayDow(p.day)] + ' ' + md(p.day)));
        read.appendChild(h('span', tone(p.usd), whole(p.usd)));
        if (p.dd < 0) read.appendChild(h('span', 'dn', '· DD ' + money(Math.round(p.dd))));
        if (S.gl && S.gl.mark) S.gl.mark(i);
        if (poster) poster.mark(i);
      }
      function at(ev) {
        var r = stage.getBoundingClientRect(); if (!r.width) return; var fx = (ev.clientX - r.left) / r.width;
        if (S.gl && S.gl.pick && !poster) { var pi = S.gl.pick(fx); if (pi != null) { show(pi); return; } }
        show(Math.round((fx - 0.06) / 0.88 * (n - 1)));
      }
      // 3D: drag = rotate the ribbon, a tap = that day; 2D poster: drag scrubs
      var drag = null;
      stage.addEventListener('pointerdown', function (ev) { drag = { x: ev.clientX, y: ev.clientY, moved: false }; if (!(S.gl && S.gl.rot) || poster) at(ev); });
      stage.addEventListener('pointermove', function (ev) {
        if (S.gl && S.gl.rot && !poster) { if (drag && (ev.buttons || ev.pointerType !== 'mouse')) { var dx = ev.clientX - drag.x, dy = ev.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 6) { drag.moved = true; S.gl.rot(dx, dy); drag.x = ev.clientX; drag.y = ev.clientY; } } return; }
        if (ev.pointerType === 'mouse' || ev.buttons) at(ev);
      });
      stage.addEventListener('pointerup', function (ev) { if (S.gl && S.gl.rot && !poster && drag && !drag.moved) at(ev); drag = null; });
      stage.addEventListener('pointercancel', function () { drag = null; });
      stage.tabIndex = 0;
      stage.addEventListener('keydown', function (ev) { if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') { ev.preventDefault(); show((S.scrub == null ? n - 1 : S.scrub) + (ev.key === 'ArrowLeft' ? -1 : 1)); } });
      var G = root.NQX && root.NQX.gl;
      // the 2D poster shows at once and stays until the 3D view has really drawn a frame: never an empty hero
      function dropPoster() { if (poster && poster.svg.parentNode) poster.svg.parentNode.removeChild(poster.svg); poster = null; }
      function drawPoster() { if (!poster) { poster = posterRibbon(stage, pts, R.payouts); if (S.scrub != null) poster.mark(S.scrub); } return dropPoster; }
      drawPoster();
      var M = root.NQX && root.NQX.motion, low = !!(M && typeof M.low === 'function' && M.low());
      if (G && typeof G.view === 'function' && !low) {
        // the 3D view starts in an idle slice after its card is on screen (the poster shows meanwhile)
        var gen0 = S.gen, api = { mark: function (i) { api.idx = i; if (api.real) api.real.mark(i); }, dispose: function () { api.dead = true; if (api.real) api.real.dispose(); },
          pick: function (fx) { return api.real && api.real.pick ? api.real.pick(fx) : null; }, rot: function (dx, dy) { if (api.real && api.real.rot) api.real.rot(dx, dy); } };
        S.gl = api;
        later(function go() {
          if (api.dead || gen0 !== S.gen || !stage.isConnected) return;
          if (stage.closest('.xp-stagebox')) { later(go); return; }   // still in the hidden build stage
          try { api.real = glRibbon(G, stage, pts, R.payouts, drawPoster, dropPoster); } catch (e) { api.real = null; }
          if (api.real && api.idx != null) api.real.mark(api.idx);
        });
      }
      show(S.scrub == null ? n - 1 : S.scrub);
      return c;
    }

    // 2D poster: the same ribbon drawn flat with depth (back face + glow); also the no-WebGL / reduced-motion view
    function pts0(R) { return R.equity.length; }
    function posterRibbon(stage, pts, pays) {
      var W = 360, H = 170, n = pts.length, P = { l: 22, r: 22, t: 16, b: 26 }, D = 14;
      var vals = [0].concat(pts.map(function (p) { return p.cum; })), lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
      if (hi === lo) { hi += 100; lo -= 100; }
      function X(i) { return P.l + (n <= 1 ? (W - P.l - P.r) / 2 : i * (W - P.l - P.r) / (n - 1)); }
      function Y(v) { return P.t + (hi - v) / (hi - lo) * (H - P.t - P.b); }
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, 'class': 'xp-poster', 'aria-hidden': 'true' });
      var defs = sv('defs', {});
      var g1 = sv('linearGradient', { id: 'xpRibF', x1: 0, y1: 0, x2: 0, y2: 1 });
      g1.appendChild(sv('stop', { offset: '0', 'stop-color': '#f1c14b', 'stop-opacity': '.55' })); g1.appendChild(sv('stop', { offset: '1', 'stop-color': '#9d59ee', 'stop-opacity': '.05' }));
      var g2 = sv('linearGradient', { id: 'xpRibB', x1: 0, y1: 0, x2: 0, y2: 1 });
      g2.appendChild(sv('stop', { offset: '0', 'stop-color': '#9d59ee', 'stop-opacity': '.45' })); g2.appendChild(sv('stop', { offset: '1', 'stop-color': '#9d59ee', 'stop-opacity': '0' }));
      var fl = sv('filter', { id: 'xpGlow', x: '-20%', y: '-50%', width: '140%', height: '200%' }); fl.appendChild(sv('feGaussianBlur', { stdDeviation: '3' }));
      defs.appendChild(g1); defs.appendChild(g2); defs.appendChild(fl); svg.appendChild(defs);
      for (var k = 0; k < 5; k++) svg.appendChild(sv('line', { x1: P.l, x2: W - P.r, y1: P.t + k * (H - P.t - P.b) / 4, y2: P.t + k * (H - P.t - P.b) / 4, 'class': 'xp-gridl' }));
      var z0 = Y(0);
      svg.appendChild(sv('line', { x1: P.l, x2: W - P.r, y1: z0, y2: z0, 'class': 'xp-zero' }));
      function path(dx, dy) { var d = 'M' + (X(0) + dx) + ' ' + (z0 + dy); pts.forEach(function (p, i) { d += ' L' + (X(i) + dx) + ' ' + (Y(p.cum) + dy); }); return d; }
      svg.appendChild(sv('path', { d: path(D, -D * 0.6) + ' L' + (X(n - 1) + D) + ' ' + (z0 - D * 0.6) + ' Z', fill: 'url(#xpRibB)', 'class': 'xp-back' }));
      svg.appendChild(sv('path', { d: path(D, -D * 0.6), 'class': 'xp-backline' }));
      pts.forEach(function (p, i) { if (i) svg.appendChild(sv('line', { x1: X(i), y1: Y(p.cum), x2: X(i) + D, y2: Y(p.cum) - D * 0.6, 'class': 'xp-rung' })); });
      svg.appendChild(sv('path', { d: path(0, 0) + ' L' + X(n - 1) + ' ' + z0 + ' Z', fill: 'url(#xpRibF)' }));
      // drawdown dips glow red
      pts.forEach(function (p, i) {
        if (p.dd >= 0) return;
        var x0 = i ? X(i - 1) : X(0), y0 = i ? Y(pts[i - 1].cum) : z0;
        svg.appendChild(sv('line', { x1: x0, y1: y0, x2: X(i), y2: Y(p.cum), 'class': 'xp-dip', filter: 'url(#xpGlow)' }));
        svg.appendChild(sv('line', { x1: x0, y1: y0, x2: X(i), y2: Y(p.cum), 'class': 'xp-dipc' }));
      });
      var line = sv('path', { d: path(0, 0), 'class': 'xp-front' }); svg.appendChild(line);
      pays.forEach(function (py) { var i = py.i; if (i == null) return; var g = sv('g', { 'class': 'xp-pay' }); g.appendChild(sv('line', { x1: X(i), x2: X(i), y1: P.t, y2: H - P.b })); g.appendChild(sv('circle', { cx: X(i), cy: P.t + 4, r: 4 })); svg.appendChild(g); });
      var cur = sv('line', { x1: 0, x2: 0, y1: P.t - 6, y2: H - P.b + 4, 'class': 'xp-cursor' }), dot = sv('circle', { r: 4.5, 'class': 'xp-curdot' });
      svg.appendChild(cur); svg.appendChild(dot);
      var tl = sv('text', { x: P.l, y: H - 8, 'class': 'xp-ax' }); tl.textContent = md(pts[0].day); svg.appendChild(tl);
      var tr = sv('text', { x: W - P.r, y: H - 8, 'class': 'xp-ax', 'text-anchor': 'end' }); tr.textContent = md(pts[n - 1].day); svg.appendChild(tr);
      stage.appendChild(svg);
      return { svg: svg, mark: function (i) { cur.setAttribute('x1', X(i)); cur.setAttribute('x2', X(i)); dot.setAttribute('cx', X(i)); dot.setAttribute('cy', Y(pts[i].cum)); dot.setAttribute('class', 'xp-curdot ' + tone(pts[i].usd)); } };
    }

    // 3D: an extruded equity ribbon in the shared x-gl context (lane gl: NQX.gl.view(el, setup, {poster})). The engine owns the one WebGL
    // context, pauses off screen and runs the 2D poster when quality is 'off' (reduced motion, no WebGL, slow phone).
    function glRibbon(G, stage, pts, pays, drawPoster, dropPoster) {
      var api = { idx: pts.length - 1, mark: function (i) { api.idx = i; if (api.inv) api.inv(400); } };
      var v = G.view(stage, function (c) {
        var T = c.THREE, C = c.C || {}, n = pts.length;
        var vals = [0].concat(pts.map(function (p) { return p.cum; })), lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
        if (hi === lo) { hi += 1; lo -= 1; }
        var W = 7.2, HH = 2.3, Z = 0.8;
        function X(i) { return -W / 2 + (n <= 1 ? W / 2 : i * W / (n - 1)); }
        function Y(x) { return (x - lo) / (hi - lo) * HH - HH / 2 - 0.1; }
        var gold = new T.Color(C.gold || '#f1c14b'), red = new T.Color(C.red || '#ff5a6e'), vio = new T.Color(C.violet || '#9d59ee');
        var ddMin = Math.min.apply(null, [-1].concat(pts.map(function (p) { return p.dd; })));
        var pos = [], col = [], idx = [], floor = -HH / 2 - 0.35;
        pts.forEach(function (p, i) {
          var k = p.dd < 0 ? Math.min(1, 0.15 + 0.75 * p.dd / ddMin) : 0, cc = gold.clone().lerp(red, k);
          pos.push(X(i), Y(p.cum), -Z / 2, X(i), Y(p.cum), Z / 2, X(i), floor, Z / 2);
          col.push(cc.r * 0.3, cc.g * 0.3, cc.b * 0.3, cc.r * 0.62, cc.g * 0.62, cc.b * 0.62, vio.r * 0.14, vio.g * 0.14, vio.b * 0.2);   // the face stays under the bloom threshold: only the edge glows
          if (i) { var a = (i - 1) * 3, b = i * 3; idx.push(a, b, a + 1, b, b + 1, a + 1, a + 1, b + 1, a + 2, b + 1, b + 2, a + 2); }
        });
        var geo = new T.BufferGeometry();
        geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('color', new T.Float32BufferAttribute(col, 3)); geo.setIndex(idx);
        var mat = new T.MeshBasicMaterial({ vertexColors: true, side: T.DoubleSide, transparent: true, opacity: 0.95, depthWrite: false });
        var grp = new T.Group(); grp.add(new T.Mesh(geo, mat));
        var mats = [mat], geos = [geo];
        if (c.h && c.h.ribbon) {
          var edge = c.h.ribbon(pts.map(function (p, i) { return [X(i), Y(p.cum), Z / 2 + 0.01]; }), { width: 0.11, color: 'gold' }); grp.add(edge); if (edge.reveal) c.invalidate(edge.reveal(1100));
          var dips = []; pts.forEach(function (p, i) { if (i && p.dd < 0) dips.push(i); });
          dips.forEach(function (i) { var d = c.h.ribbon([[X(i - 1), Y(pts[i - 1].cum), Z / 2 + 0.02], [X(i), Y(pts[i].cum), Z / 2 + 0.02]], { width: 0.16, color: 'red', opacity: 0.9 }); grp.add(d); });
        }
        var zl = new T.BufferGeometry().setFromPoints([new T.Vector3(-W / 2, Y(0), Z / 2), new T.Vector3(W / 2, Y(0), Z / 2)]), zm = new T.LineBasicMaterial({ color: 0xdacbf0, transparent: true, opacity: 0.3 });
        grp.add(new T.Line(zl, zm)); geos.push(zl); mats.push(zm);
        pays.forEach(function (py) {
          if (py.i == null) return; var g2 = new T.OctahedronGeometry(0.12), m2 = new T.MeshBasicMaterial({ color: gold }), o = new T.Mesh(g2, m2);
          o.position.set(X(py.i), Y(pts[py.i].cum) + 0.38, Z / 2); grp.add(o); geos.push(g2); mats.push(m2);
          if (c.h && c.h.glowSprite) { var gs = c.h.glowSprite('gold', 0.5); gs.position.copy(o.position); grp.add(gs); }
        });
        var cg = new T.SphereGeometry(0.075, 16, 12), cm = new T.MeshBasicMaterial({ color: 0xffffff }), cur = new T.Mesh(cg, cm); grp.add(cur); geos.push(cg); mats.push(cm);
        var halo = c.h && c.h.glowSprite ? c.h.glowSprite('gold', 0.45) : null; if (halo) grp.add(halo);
        if (c.h && c.h.holoMesh) {                     // gl v7: a holographic floor plate under the ribbon (no grid)
          try { var pg2 = new T.PlaneGeometry(W + 0.8, Z + 1.6), plate = c.h.holoMesh(pg2, { color: 'violet', opacity: 0.35, lines: true }); plate.rotation.x = -Math.PI / 2; plate.position.set(0, floor - 0.02, 0); grp.add(plate); geos.push(pg2); } catch (e) { /* plate is decor */ }
        }
        c.scene.add(grp);
        c.camera.position.set(0, 0.55, 6.4); c.camera.lookAt(0, -0.1, 0);
        api.inv = c.invalidate;
        var spin = { y: -0.16, x: 0.16, vy: 0, vx: 0, user: 0 };
        api.rot = function (dx, dy) { spin.vy += dx * 0.004; spin.vx += dy * 0.003; spin.user = Date.now(); c.invalidate(1200); };
        api.pick = function (fx) {            // a tap at fx (0..1 across the view) -> the nearest day on screen
          grp.updateMatrixWorld(); var best = 0, bd = 9;
          for (var i = 0; i < n; i++) { var q = new T.Vector3(X(i), Y(pts[i].cum), Z / 2).applyMatrix4(grp.matrixWorld).project(c.camera), d = Math.abs((q.x + 1) / 2 - fx); if (d < bd) { bd = d; best = i; } }
          return best;
        };
        return {
          update: function (dt, t) {
            if (dropPoster) { var dp = dropPoster; dropPoster = null; setTimeout(dp, 60); }   // the first 3D frame is on screen: the poster goes
            var s = (t || 0) / 1000, k = Math.min(1, (dt || 16) / 16.7);
            spin.y += spin.vy * k; spin.x = Math.max(-0.5, Math.min(0.9, spin.x + spin.vx * k)); spin.vy *= Math.pow(0.88, k); spin.vx *= Math.pow(0.88, k);
            if (Date.now() - spin.user > 4000) { spin.y += (-0.16 - spin.y) * 0.02 * k; spin.x += (0.16 - spin.x) * 0.02 * k; }   // drifts home after a rotate
            grp.rotation.y = spin.y + Math.sin(s * 0.3) * 0.04; grp.rotation.x = spin.x;
            var i = api.idx; if (pts[i]) { cur.position.set(X(i), Y(pts[i].cum), Z / 2 + 0.03); if (halo) halo.position.copy(cur.position); }
          },
          resize: function () {},
          dispose: function () { c.scene.remove(grp); geos.forEach(function (g) { g.dispose(); }); mats.forEach(function (m) { m.dispose(); }); }
        };
      }, { poster: function () { return drawPoster(); }, fx: { bloom: 0.85, threshold: 0.7, chroma: 0, grain: 0, vignette: 0 }, host: stage.closest('.x-card, .xp-glass') || stage });
      if (!v) return null;
      api.dispose = function () { if (v.remove) v.remove(); };
      stage.classList.add('xp-3d');
      return api;
    }

    /* ----- odometer tiles ----- */
    function odo(text) {
      var w = h('span', 'xp-odo'); w.setAttribute('aria-label', text); w.appendChild(h('span', 'xp-sr', text));
      String(text).split('').forEach(function (ch) {
        if (!/\d/.test(ch)) { var s = h('span', 'xp-och', ch); s.setAttribute('aria-hidden', 'true'); w.appendChild(s); return; }
        var cell = h('span', 'xp-od'), col = h('span', 'xp-odc'); cell.setAttribute('aria-hidden', 'true');
        for (var d = 0; d <= 9; d++) col.appendChild(h('span', null, d));
        col.style.transform = 'translateY(0)'; col.setAttribute('data-d', ch);
        cell.appendChild(col); w.appendChild(cell);
      });
      var go = function () { [].forEach.call(w.querySelectorAll('.xp-odc'), function (c) { c.style.transform = 'translateY(' + (-10 * +c.getAttribute('data-d')) + '%)'; }); };
      if (reduced() || el.classList.contains('xp-still')) { w.classList.add('still'); go(); } else if (root.requestAnimationFrame) requestAnimationFrame(function () { requestAnimationFrame(go); }); else go();
      return w;
    }
    function tiles(R) {
      var s = R.stats, D = KIT(), pf = s.pf == null ? (s.wins ? 'no loss' : '—') : s.pf.toFixed(2);
      var mon = R.months.map(function (m) { return m.usd; }), dd = R.equity.map(function (p) { return p.dd; });
      var part = R.gaps && R.gaps.length;
      var T = [{ k: '$ / month', icon: 'calendar', v: money(s.perMonth, true), s: part ? 'partial' : null, tone: tone(s.perMonth), spark: mon },
        { k: 'Per trade', icon: 'dollar', v: money(s.exp, true), s: fmtR(s.avgR), tone: tone(s.exp) },
        { k: 'Max DD', icon: 'trendDown', v: money(s.maxDD), tone: s.maxDD < 0 ? 'dn' : 'flat', spark: dd },
        { k: 'PF', icon: 'target', v: pf, s: part ? 'partial' : null }, { k: 'Win', icon: 'check', v: s.winPct + '%', s: s.wins + ' of ' + s.n },
        { k: 'Trades / wk', icon: 'bolt', v: String(s.perWeek) }];
      var g;
      if (D) { g = h('div', 'x-grid xp-kgrid'); T.forEach(function (t) { g.appendChild(D.tile(t)); }); }
      else {
        g = h('div', 'xp-tiles');
        T.forEach(function (k) { var t = h('div', 'xp-tile xp-tilt'); t.appendChild(h('span', 'xp-tk', k.k)); var v = h('b', 'xp-tv ' + (k.tone || 'flat')); v.appendChild(odo(k.v)); t.appendChild(v); g.appendChild(t); });
        tilt(g);
      }
      var early = s.n < MIN_N ? h('p', 'xp-early', s.n + ' trades · small sample') : null;
      var c = box(R, 'Stats', 'grid', 'xp-stats', [g, early]);
      return c;
    }
    function tilt(box) {
      if (reduced()) return;
      box.addEventListener('pointermove', function (ev) { var t = ev.target.closest && ev.target.closest('.xp-tilt'); if (!t || ev.pointerType === 'touch' && !ev.buttons) return; var r = t.getBoundingClientRect(); t.style.setProperty('--rx', ((0.5 - (ev.clientY - r.top) / r.height) * 8).toFixed(2) + 'deg'); t.style.setProperty('--ry', (((ev.clientX - r.left) / r.width - 0.5) * 8).toFixed(2) + 'deg'); });
      box.addEventListener('pointerleave', function () { [].forEach.call(box.querySelectorAll('.xp-tilt'), function (t) { t.style.removeProperty('--rx'); t.style.removeProperty('--ry'); }); });
      box.addEventListener('pointerup', function () { [].forEach.call(box.querySelectorAll('.xp-tilt'), function (t) { t.style.removeProperty('--rx'); t.style.removeProperty('--ry'); }); });
    }

    /* ----- the bot split: two rings ----- */
    function ringsCard(R) {
      var c = h('div', 'xp-rings');
      R.bots.forEach(function (b) {
        var L = b.live, d = h('div', 'xp-ring xp-tilt');
        var S2 = 72, r = 30, C = 2 * Math.PI * r, wp = L.n ? L.winPct / 100 : 0;
        var svg = sv('svg', { viewBox: '0 0 ' + S2 + ' ' + S2, 'class': 'xp-ringsvg', 'aria-hidden': 'true' });
        svg.appendChild(sv('circle', { cx: 36, cy: 36, r: r, 'class': 'xp-rtrack' }));
        var arc = sv('circle', { cx: 36, cy: 36, r: r, 'class': 'xp-rarc ' + tone(L.net || 0), 'stroke-dasharray': (C * wp).toFixed(1) + ' ' + C.toFixed(1), transform: 'rotate(-90 36 36)' });
        svg.appendChild(arc);
        var mid = sv('text', { x: 36, y: 40, 'text-anchor': 'middle', 'class': 'xp-rmid' }); mid.textContent = L.n ? Math.round(L.winPct) + '%' : '—'; svg.appendChild(mid);
        d.appendChild(svg);
        var tx = h('div', 'xp-rtx');
        tx.appendChild(h('span', 'xp-tk', b.bot === 'LIT' ? 'Zlarior · LIT' : 'ATLAS'));
        tx.appendChild(h('b', 'xp-rv ' + tone(L.net || 0), L.n ? money(L.net, true) : '—'));
        tx.appendChild(h('span', 'xp-rs', (L.n || 0) + ' tr · ' + fmtR(L.avgR) + ' vs ' + fmtR(b.bt.avgR)));
        tx.appendChild(h('span', 'xp-pill ' + b.verdict.tone + (b.verdict.early ? ' early' : ''), b.verdict.word));
        d.appendChild(tx);
        d.setAttribute('aria-label', (b.bot === 'LIT' ? 'Zlarior' : 'ATLAS') + ': ' + (L.n || 0) + ' trades, ' + money(L.net || 0, true) + ', win ' + (L.winPct || 0) + '%, ' + b.verdict.word);
        c.appendChild(d);
      });
      var un = R.list.filter(function (t) { return t.bot === '?'; });
      if (un.length) { var u = h('p', 'xp-un', un.length + ' untagged (combo fills) · ' + money(un.reduce(function (a, t) { return a + t.usd; }, 0), true)); c.appendChild(u); }
      if (!KIT()) tilt(c);
      return hud(box(R, 'Bots', 'layers', 'xp-botcard', c, { micro: 'BOT TAGS · ' + R.list.filter(function (t) { return t.bot !== '?'; }).length + ' OF ' + R.list.length, z: 1 }), 'BOT TAGS');
    }

    /* ----- monthly bars ----- */
    function monthsCard(R) {
      var ms = R.months, W = 360, H = 120, P = { t: 18, b: 22 };
      var max = 1; ms.forEach(function (m) { if (Math.abs(m.usd) > max) max = Math.abs(m.usd); });
      var anyNeg = ms.some(function (m) { return m.usd < 0; }), z = anyNeg ? P.t + (H - P.t - P.b) / 2 : H - P.b, sc = (anyNeg ? (H - P.t - P.b) / 2 : H - P.t - P.b) / max;
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, 'class': 'xp-mbars', role: 'img', 'aria-label': ms.map(function (m) { return m.label + ' ' + money(m.usd, true); }).join(', ') });
      svg.appendChild(sv('line', { x1: 0, x2: W, y1: z, y2: z, 'class': 'xp-zero' }));
      var bw = Math.min(64, W / Math.max(ms.length, 1) * 0.6), step = W / Math.max(ms.length, 1);
      ms.forEach(function (m, i) {
        var x = step * i + (step - bw) / 2, hh = Math.max(2, Math.abs(m.usd) * sc), y = m.usd >= 0 ? z - hh : z;
        svg.appendChild(sv('rect', { x: x, y: y, width: bw, height: hh, rx: 6, 'class': 'xp-mb ' + tone(m.usd) }));
        var v = sv('text', { x: x + bw / 2, y: m.usd >= 0 ? y - 5 : y + hh + 12, 'text-anchor': 'middle', 'class': 'xp-mv ' + tone(m.usd) }); v.textContent = shortMoney(m.usd); svg.appendChild(v);
        var l = sv('text', { x: x + bw / 2, y: H - 6, 'text-anchor': 'middle', 'class': 'xp-ax' }); l.textContent = m.label.slice(0, 3); svg.appendChild(l);
      });
      return box(R, 'By month', 'calendar', 'xp-months', svg);
    }

    /* ======================= v7 "OLYMPUS 3000" ======================= */
    // HUD frame: corner brackets + a light that traces the edge + a mono micro-label (decor only; every number inside is data)
    function hud(node, micro) {
      if (V7()) return node;                       // design's card() is already a holo panel (edge light, brackets, scan)
      node.classList.add('xp-holo');
      var b = h('span', 'xp-brk'); b.setAttribute('aria-hidden', 'true'); for (var i = 0; i < 4; i++) b.appendChild(h('i', 'c' + i)); node.appendChild(b);
      var sw = h('span', 'xp-sweep'); sw.setAttribute('aria-hidden', 'true'); node.appendChild(sw);
      if (micro) { var m = h('span', 'xp-micro', micro); m.setAttribute('aria-hidden', 'true'); node.appendChild(m); }
      return node;
    }
    // numbers materialize: a 300 ms scramble of the digits, then the real value (instant with reduced motion)
    var GLYPH = '0123456789';
    function decode(node, text) {
      text = String(text); node.setAttribute('data-v', text);
      var D = root.NQX && root.NQX.design;
      if (D && D.decode) { D.decode(node, text); return node; }
      node.textContent = text;
      if (reduced() || el.classList.contains('xp-still') || !root.requestAnimationFrame) return node;
      var t0 = 0, dur = 300;
      function frame(t) {
        if (!t0) t0 = t; var k = Math.min(1, (t - t0) / dur), out = '';
        for (var i = 0; i < text.length; i++) { var ch = text[i]; out += /\d/.test(ch) && i / text.length >= k ? GLYPH[(Math.random() * 10) | 0] : ch; }
        node.textContent = k >= 1 ? text : out;
        if (k < 1) requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
      void D;
      return node;
    }
    // a holo gauge: an arc that fills to a REAL ratio with its scale named under it
    function gauge(o) {
      var g = h('div', 'xp-gauge ' + (o.tone || 'flat')), S2 = 96, r = 38, C = Math.PI * 2 * r * 0.75;
      var svg = sv('svg', { viewBox: '0 0 96 96', 'class': 'xp-gsvg', 'aria-hidden': 'true' });
      svg.appendChild(sv('circle', { cx: 48, cy: 48, r: r, 'class': 'xp-gtrack', 'stroke-dasharray': C.toFixed(1) + ' 999', transform: 'rotate(135 48 48)' }));
      for (var k = 0; k <= 10; k++) { var a = (135 + k * 27) * Math.PI / 180; svg.appendChild(sv('line', { x1: 48 + Math.cos(a) * 44, y1: 48 + Math.sin(a) * 44, x2: 48 + Math.cos(a) * (k % 5 ? 41.5 : 40), y2: 48 + Math.sin(a) * (k % 5 ? 41.5 : 40), 'class': 'xp-gtick' })); }
      var f = o.fill == null ? 0 : Math.max(0, Math.min(1, o.fill));
      var arc = sv('circle', { cx: 48, cy: 48, r: r, 'class': 'xp-garc', 'stroke-dasharray': '0 999', transform: 'rotate(135 48 48)' }); svg.appendChild(arc);
      var go = function () { arc.setAttribute('stroke-dasharray', (C * f).toFixed(1) + ' 999'); };
      if (reduced() || !root.requestAnimationFrame) go(); else requestAnimationFrame(function () { requestAnimationFrame(go); });
      g.appendChild(svg);
      var mid = h('div', 'xp-gmid'); var v = h('b', 'xp-gv'); decode(v, o.v == null ? '—' : o.v); mid.appendChild(v); g.appendChild(mid);
      g.appendChild(h('span', 'xp-gk', o.k));
      g.appendChild(h('span', 'xp-gs', o.scale));
      g.setAttribute('role', 'img'); g.setAttribute('aria-label', o.k + ' ' + (o.v == null ? 'no data' : o.v) + ', ' + o.scale);
      return g;
    }
    function gauges(R) {
      var s = R.stats, part = R.gaps && R.gaps.length, e = S.data && S.data.edge, bt = null;
      if (isObj(e) && isObj(e.bots)) { var a = isObj(e.bots.lit) && okN(e.bots.lit.usd_month) ? e.bots.lit.usd_month : 0, b = isObj(e.bots.atlas) && okN(e.bots.atlas.usd_month) ? e.bots.atlas.usd_month : 0; bt = a + b || null; }
      var peak = Math.max.apply(null, [0].concat(R.equity.map(function (p) { return p.cum; })));
      var G = [
        { k: 'PF', v: s.pf == null ? (s.wins ? 'no loss' : null) : s.pf.toFixed(2), fill: s.pf == null ? (s.wins ? 1 : 0) : s.pf / 4, scale: 'scale 0–4' + (part ? ' · partial' : ''), tone: s.pf >= 1 ? 'gold' : 'dn' },
        { k: 'Win', v: s.winPct + '%', fill: s.winPct / 100, scale: s.wins + ' of ' + s.n, tone: 'gold' },
        { k: 'Avg $', v: money(Math.round(s.exp), true), fill: s.avgR == null ? 0 : s.avgR / 3, scale: fmtR(s.avgR) + ' of 3R', tone: tone(s.exp) },
        { k: 'Max DD', v: money(Math.round(s.maxDD)), fill: peak > 0 ? Math.abs(s.maxDD) / peak : 1, scale: peak > 0 ? Math.round(Math.abs(s.maxDD) / peak * 100) + '% of peak' : 'no peak yet', tone: 'dn' },
        { k: '$ / month', v: money(s.perMonth, true), fill: bt ? s.perMonth / bt : 0, scale: bt ? 'vs ' + money(bt) + ' backtest' + (part ? ' · partial' : '') : 'no backtest pace', tone: tone(s.perMonth) }
      ];
      var row = h('div', 'xp-grow'); G.forEach(function (o) { row.appendChild(gauge(o)); });
      var early = s.n < MIN_N ? h('p', 'xp-early', s.n + ' trades · small sample') : null;
      if (KIT()) return box(R, 'Stats', 'target', 'xp-gauges', [row, early], { micro: srcMicro(R), z: 2, par: 0.03 });
      var c = h('section', 'xp-glass xp-gauges'); hud(c, srcMicro(R));
      var hd = h('div', 'xp-hd'); hd.appendChild(h('span', 'xp-tk', 'Stats')); hd.appendChild(ageEl(R)); c.appendChild(hd);
      c.appendChild(row); if (early) c.appendChild(early);
      return c;
    }
    // the day-by-day P&L as light bars: one bar per trading day, height = $, mint up / red down, tap = that day
    function lightCal(R) {
      var c = h('section', 'xp-glass xp-lcal'), inner = c;
      if (!KIT()) { hud(c, R.equity.length + ' TRADING DAYS'); var hd = h('div', 'xp-hd'); hd.appendChild(h('span', 'xp-tk', 'Day by day')); hd.appendChild(ageEl(R)); c.appendChild(hd); }
      else { inner = h('div', 'xp-lin'); }
      var pts = R.equity, from = pts.length ? pts[0].day : null, to = R.asof.day || (pts.length ? pts[pts.length - 1].day : null), days = [];
      if (from && to) for (var n = dayNum(from); n <= dayNum(to); n++) { var d = new Date(n * 864e5).toISOString().slice(0, 10), w = dayDow(d); if (w > 0 && w < 6) days.push(d); }
      var by = {}; pts.forEach(function (p) { by[p.day] = p; });
      var max = 1; pts.forEach(function (p) { if (Math.abs(p.usd) > max) max = Math.abs(p.usd); });
      var W = 360, H = 150, mid = 78, bw = Math.max(2, Math.min(14, W / Math.max(days.length, 1) - 2)), step = W / Math.max(days.length, 1);
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, 'class': 'xp-lbars', role: 'img', 'aria-label': pts.length + ' trading days with trades, best ' + (R.stats.best ? money(R.stats.best.usd, true) : '—') + ', worst ' + (R.stats.worst ? money(R.stats.worst.usd, true) : '—') });
      var defs = sv('defs', {}), fl = sv('filter', { id: 'xpBarGlow', x: '-50%', y: '-50%', width: '200%', height: '200%' }); fl.appendChild(sv('feGaussianBlur', { stdDeviation: '2.2' })); defs.appendChild(fl); svg.appendChild(defs);
      svg.appendChild(sv('line', { x1: 0, x2: W, y1: mid, y2: mid, 'class': 'xp-lzero' }));
      var lastM = '';
      days.forEach(function (d, i) {
        var x = step * i + (step - bw) / 2, p = by[d];
        if (d.slice(0, 7) !== lastM) { lastM = d.slice(0, 7); var t = sv('text', { x: x, y: H - 4, 'class': 'xp-ax' }); t.textContent = MON[+d.slice(5, 7) - 1]; svg.appendChild(t); svg.appendChild(sv('line', { x1: x - 1, x2: x - 1, y1: 10, y2: H - 16, 'class': 'xp-lmon' })); }
        if (!p) { svg.appendChild(sv('rect', { x: x, y: mid - 1, width: bw, height: 2, 'class': 'xp-lnone' })); return; }
        var hh = Math.max(3, Math.abs(p.usd) / max * (mid - 14)), y = p.usd >= 0 ? mid - hh : mid, cls = tone(p.usd);
        svg.appendChild(sv('rect', { x: x, y: y, width: bw, height: hh, rx: Math.min(3, bw / 2), 'class': 'xp-lglow ' + cls, filter: 'url(#xpBarGlow)' }));
        var bar = sv('rect', { x: x, y: y, width: bw, height: hh, rx: Math.min(3, bw / 2), 'class': 'xp-lbar ' + cls, 'data-day': d }); svg.appendChild(bar);
      });
      inner.appendChild(svg);
      var read = h('div', 'xp-read'); inner.appendChild(read);
      function show(d) {
        var p = by[d]; while (read.firstChild) read.removeChild(read.firstChild);
        read.appendChild(h('b', null, DOW[dayDow(d)] + ' ' + md(d)));
        if (!p) { read.appendChild(h('span', 'flat', 'no trade')); return; }
        read.appendChild(h('span', tone(p.usd), money(Math.round(p.usd), true)));
        read.appendChild(h('span', 'flat', p.n + ' trade' + (p.n === 1 ? '' : 's')));
        [].forEach.call(svg.querySelectorAll('.xp-lbar.on'), function (b) { b.classList.remove('on'); });
        var on = svg.querySelector('.xp-lbar[data-day="' + d + '"]'); if (on) on.classList.add('on');
      }
      svg.addEventListener('pointerdown', function (ev) { var r = svg.getBoundingClientRect(); if (!r.width || !days.length) return; var i = Math.max(0, Math.min(days.length - 1, Math.floor((ev.clientX - r.left) / r.width * days.length))); show(days[i]); });
      if (pts.length) show(pts[pts.length - 1].day);
      if (KIT()) return box(R, 'Day by day', 'calendar', 'xp-lcal', inner, { micro: R.equity.length + ' TRADING DAYS', z: 1, par: 0.02 });
      return c;
    }

    /* ======================= v8 "OLYMPUS BEYOND" ======================= */
    // HERO: the P&L terrain, trading days x ET entry hours; every glowing pillar is a real trade cell (height = its $)
    function terrainCard(R) {
      var s = R.stats, D = KIT(), c, scope = S.acct === 'all' ? R.nAccts + ' accounts combined' : (INFO[S.acct] ? INFO[S.acct].name : '');
      if (D && D.hero) { c = D.hero({ k: 'Net live P&L', icon: 'dollar', usd: s.net, r: null, ts: R.age ? R.age.t : null, ageOpts: AGE, demo: S.demo, live: true, micro: srcMicro(R), sub: scope }).el; c.classList.add('xp-terr', 'xp-kit'); }
      else { c = h('section', 'xp-glass xp-terr'); hud(c, srcMicro(R)); var big = h('div', 'xp-big ' + tone(s.net)); big.appendChild(odo(money(s.net, true))); c.appendChild(big); c.appendChild(h('div', 'xp-big-l', scope)); }
      var G = core.grid(R.list, R.asof.day), stage = h('div', 'xp-stage xp-tstage'); stage.setAttribute('role', 'img');
      stage.setAttribute('aria-label', 'P&L terrain: ' + (G ? G.cells.length + ' trade cells over ' + G.days.length + ' trading days, hours ' + G.h0 + '-' + G.h1 + ' ET' : 'no trades'));
      c.appendChild(stage);
      var read = h('div', 'xp-read'); read.setAttribute('aria-live', 'polite'); c.appendChild(read);
      var leg = h('div', 'xp-legend'); [['up', 'win cell'], ['dn', 'loss cell'], ['gold', 'days × hours ET']].forEach(function (l) { var x = h('span', 'xp-lg'); x.appendChild(h('i', 'c-' + l[0])); x.appendChild(document.createTextNode(l[1])); leg.appendChild(x); }); c.appendChild(leg);
      if (!G) return c;
      var poster = null;
      function show(ci) {
        var cell = G.cells[ci]; if (!cell) return; S.tcell = ci;
        while (read.firstChild) read.removeChild(read.firstChild);
        read.appendChild(h('b', null, DOW[dayDow(cell.day)] + ' ' + md(cell.day) + ' · ' + (cell.hour < 10 ? '0' : '') + cell.hour + ':00 ET'));
        read.appendChild(h('span', tone(cell.usd), money(Math.round(cell.usd), true)));
        read.appendChild(h('span', 'flat', cell.n + ' trade' + (cell.n === 1 ? '' : 's')));
        if (S.gl && S.gl.mark) S.gl.mark(ci); if (poster) poster.mark(ci);
      }
      function nearest(fx, fy, pos) { var best = 0, bd = 9; pos.forEach(function (p, i) { var d = Math.hypot(p[0] - fx, (p[1] - fy) * 0.7); if (d < bd) { bd = d; best = i; } }); return best; }
      var drag = null;
      stage.addEventListener('pointerdown', function (ev) { drag = { x: ev.clientX, y: ev.clientY, moved: false }; });
      stage.addEventListener('pointermove', function (ev) { if (!drag || !(ev.buttons || ev.pointerType !== 'mouse')) return; var dx = ev.clientX - drag.x, dy = ev.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 6 && S.gl && S.gl.rot && !poster) { drag.moved = true; S.gl.rot(dx, dy); drag.x = ev.clientX; drag.y = ev.clientY; } });
      stage.addEventListener('pointerup', function (ev) {
        if (drag && !drag.moved) { var r = stage.getBoundingClientRect(), fx = (ev.clientX - r.left) / r.width, fy = (ev.clientY - r.top) / r.height;
          var pos = poster ? poster.pos : S.gl && S.gl.proj ? S.gl.proj() : null; if (pos && pos.length) show(nearest(fx, fy, pos)); }
        drag = null;
      });
      stage.tabIndex = 0;
      stage.addEventListener('keydown', function (ev) { if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') { ev.preventDefault(); var n = G.cells.length, i = S.tcell == null ? n - 1 : S.tcell; show((i + (ev.key === 'ArrowLeft' ? n - 1 : 1)) % n); } });
      function dropPoster() { if (poster && poster.svg.parentNode) poster.svg.parentNode.removeChild(poster.svg); poster = null; }
      function drawPoster() { if (!poster) { poster = terrainPoster(stage, G); if (S.tcell != null) poster.mark(S.tcell); } return dropPoster; }
      drawPoster();
      var GL = root.NQX && root.NQX.gl, M = root.NQX && root.NQX.motion, low = !!(M && typeof M.low === 'function' && M.low());
      if (GL && typeof GL.view === 'function' && !low) {
        var gen0 = S.gen, api = { mark: function (i) { api.idx = i; if (api.real) api.real.mark(i); }, dispose: function () { api.dead = true; if (api.real) api.real.dispose(); },
          proj: function () { return api.real && api.real.proj ? api.real.proj() : null; }, rot: function (dx, dy) { if (api.real && api.real.rot) api.real.rot(dx, dy); } };
        S.gl = api;
        later(function go() {
          if (api.dead || gen0 !== S.gen || !stage.isConnected) return;
          if (stage.closest('.xp-stagebox')) { later(go); return; }
          try { api.real = glTerrain(GL, stage, G, drawPoster, dropPoster); } catch (e) { api.real = null; }
          if (api.real && api.idx != null) api.real.mark(api.idx);
        });
      }
      // the biggest cell first
      var bi = 0; G.cells.forEach(function (cc, i) { if (Math.abs(cc.usd) > Math.abs(G.cells[bi].usd)) bi = i; }); show(S.tcell != null && G.cells[S.tcell] ? S.tcell : bi);
      return c;
    }
    // 2D poster: an isometric grid with pillars (the no-WebGL / reduced-motion / low-power view)
    function terrainPoster(stage, G) {
      var W = 360, H = 190, nd = G.days.length, nh = G.h1 - G.h0 + 1, ox = 30, oy = 150, ax = 300 / Math.max(nd, 1), ay = -0.5 * ax * 0.0, hx = 2.2, hy = -6.2 * 9 / Math.max(nh, 1);
      function P(di, hh, z) { var x = ox + di * ax + (hh - G.h0) * hx * 9 / Math.max(nh, 1), y = oy + (hh - G.h0) * hy - z; return [x, y]; }
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, 'class': 'xp-poster xp-tposter', 'aria-hidden': 'true' });
      var defs = sv('defs', {}), fl = sv('filter', { id: 'xpTGlow', x: '-50%', y: '-50%', width: '200%', height: '200%' }); fl.appendChild(sv('feGaussianBlur', { stdDeviation: '2.4' })); defs.appendChild(fl); svg.appendChild(defs);
      var c0 = P(0, G.h0, 0), c1 = P(nd - 1, G.h0, 0), c2 = P(nd - 1, G.h1, 0), c3 = P(0, G.h1, 0);
      svg.appendChild(sv('path', { d: 'M' + c0 + ' L' + c1 + ' L' + c2 + ' L' + c3 + ' Z', 'class': 'xp-tplate' }));
      for (var hh = G.h0; hh <= G.h1; hh += 3) { var a = P(0, hh, 0), b = P(nd - 1, hh, 0); svg.appendChild(sv('line', { x1: a[0], y1: a[1], x2: b[0], y2: b[1], 'class': 'xp-tgrid' })); var t = sv('text', { x: a[0] - 4, y: a[1] + 3, 'class': 'xp-ax', 'text-anchor': 'end' }); t.textContent = hh + 'h'; svg.appendChild(t); }
      var lastM = ''; G.days.forEach(function (d, i) { if (d.slice(0, 7) === lastM) return; lastM = d.slice(0, 7); var a = P(i, G.h0, 0), t = sv('text', { x: a[0], y: a[1] + 14, 'class': 'xp-ax' }); t.textContent = MON[+d.slice(5, 7) - 1]; svg.appendChild(t); });
      var pos = [], order = G.cells.map(function (c, i) { return i; }).sort(function (i, j) { return G.cells[j].hour - G.cells[i].hour; });
      var dots = {};
      order.forEach(function (i) {
        var c = G.cells[i], z = Math.max(4, Math.abs(c.usd) / G.max * 110), base = P(c.di, c.hour, 0), top = P(c.di, c.hour, c.usd >= 0 ? z : 0), bot = P(c.di, c.hour, c.usd >= 0 ? 0 : -Math.min(z, 30));
        var cls = tone(c.usd), y0 = Math.min(top[1], bot[1]), hh2 = Math.abs(bot[1] - top[1]) || 3;
        svg.appendChild(sv('rect', { x: base[0] - 3, y: y0, width: 6, height: hh2, rx: 2, 'class': 'xp-tglow ' + cls, filter: 'url(#xpTGlow)' }));
        svg.appendChild(sv('rect', { x: base[0] - 2, y: y0, width: 4, height: hh2, rx: 1.5, 'class': 'xp-tpil ' + cls }));
        var cap = sv('circle', { cx: base[0], cy: c.usd >= 0 ? top[1] : bot[1], r: 2.6, 'class': 'xp-tcap ' + cls }); svg.appendChild(cap); dots[i] = cap;
        pos[i] = [base[0] / W, (c.usd >= 0 ? top[1] : bot[1]) / H];
      });
      stage.appendChild(svg);
      return { svg: svg, pos: pos, mark: function (i) { Object.keys(dots).forEach(function (k) { dots[k].setAttribute('r', +k === i ? 5 : 2.6); dots[k].classList.toggle('on', +k === i); }); } };
    }
    // 3D: a glowing surface (a smooth field through the real cells) + one pillar per cell, rotatable, in the shared x-gl context
    function glTerrain(GL, stage, G, drawPoster, dropPoster) {
      var api = { idx: null, mark: function (i) { api.idx = i; if (api.inv) api.inv(500); } };
      var v = GL.view(stage, function (c) {
        var T = c.THREE, C = c.C || {}, nd = G.days.length, nh = G.h1 - G.h0 + 1, W = 6.4, Dp = 3.2, Hs = 1.6;
        function X(di) { return -W / 2 + (nd <= 1 ? W / 2 : di * W / (nd - 1)); }
        function Z(hh) { return -Dp / 2 + (nh <= 1 ? Dp / 2 : (hh - G.h0) * Dp / (nh - 1)); }
        var sx = Math.max(8, Math.min(46, nd * 2)), sz = Math.max(8, Math.min(28, nh * 2));
        var geo = new T.PlaneGeometry(W, Dp, sx, sz); geo.rotateX(-Math.PI / 2);
        var pos = geo.attributes.position, cols = new Float32Array(pos.count * 3), up = new T.Color(C.mint || '#77db89'), dn = new T.Color(C.red || '#ff4d6a'), vio = new T.Color(C.violet || '#9d59ee');
        var sig = Math.max(W / nd, Dp / nh) * 1.4;
        for (var i = 0; i < pos.count; i++) {
          var x = pos.getX(i), z = pos.getZ(i), f = 0;
          G.cells.forEach(function (cl) { var dx = x - X(cl.di), dz = z - Z(cl.hour); f += cl.usd / G.max * Math.exp(-(dx * dx + dz * dz) / (2 * sig * sig)); });
          pos.setY(i, f * Hs * 0.55);
          var k = Math.min(1, Math.abs(f)), base = vio.clone().multiplyScalar(0.18), col = base.lerp(f >= 0 ? up : dn, k * 0.85);
          cols[i * 3] = col.r * 0.7; cols[i * 3 + 1] = col.g * 0.7; cols[i * 3 + 2] = col.b * 0.7;
        }
        geo.setAttribute('color', new T.BufferAttribute(cols, 3)); geo.computeVertexNormals();
        var mat = new T.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.85, side: T.DoubleSide, depthWrite: false });
        var wmat = new T.MeshBasicMaterial({ color: vio, wireframe: true, transparent: true, opacity: 0.16 });
        var grp = new T.Group(); grp.add(new T.Mesh(geo, mat)); grp.add(new T.Mesh(geo, wmat));
        var geos = [geo], mats = [mat, wmat], tops = [], caps = [];
        var pg = new T.BoxGeometry(0.07, 1, 0.07); geos.push(pg);
        G.cells.forEach(function (cl) {
          var hgt = Math.max(0.06, Math.abs(cl.usd) / G.max * Hs), m2 = new T.MeshBasicMaterial({ color: cl.usd >= 0 ? up : dn }), p = new T.Mesh(pg, m2);
          p.scale.y = hgt; p.position.set(X(cl.di), cl.usd >= 0 ? hgt / 2 : -hgt / 2, Z(cl.hour)); grp.add(p); mats.push(m2);
          var top = new T.Vector3(X(cl.di), cl.usd >= 0 ? hgt : -hgt, Z(cl.hour)); tops.push(top);
          if (c.h && c.h.glowSprite) { var gs = c.h.glowSprite(cl.usd >= 0 ? 'mint' : 'red', 0.34); gs.position.copy(top); grp.add(gs); caps.push(gs); }
        });
        var cg = new T.SphereGeometry(0.06, 14, 10), cm = new T.MeshBasicMaterial({ color: 0xffffff }), cur = new T.Mesh(cg, cm); geos.push(cg); mats.push(cm); grp.add(cur);
        var halo = c.h && c.h.glowSprite ? c.h.glowSprite('gold', 0.5) : null; if (halo) grp.add(halo);
        if (c.h && c.h.holoMesh) { try { var pl = new T.PlaneGeometry(W + 0.6, Dp + 0.6), plate = c.h.holoMesh(pl, { color: 'violet', opacity: 0.25, lines: true }); plate.rotation.x = -Math.PI / 2; plate.position.y = -0.02; grp.add(plate); geos.push(pl); } catch (e) { /* decor */ } }
        c.scene.add(grp);
        c.camera.position.set(0, 2.6, 6.2); c.camera.lookAt(0, 0.2, 0);
        api.inv = c.invalidate;
        var spin = { y: -0.5, x: 0, vy: 0, vx: 0, user: 0 };
        api.rot = function (dx, dy) { spin.vy += dx * 0.004; spin.vx += dy * 0.002; spin.user = Date.now(); c.invalidate(1200); };
        api.proj = function () { grp.updateMatrixWorld(); return tops.map(function (t) { var q = t.clone().applyMatrix4(grp.matrixWorld).project(c.camera); return [(q.x + 1) / 2, (1 - q.y) / 2]; }); };
        return {
          update: function (dt, t) {
            if (dropPoster) { var dp = dropPoster; dropPoster = null; setTimeout(dp, 60); }
            var s2 = (t || 0) / 1000, k = Math.min(1, (dt || 16) / 16.7);
            spin.y += spin.vy * k; spin.x = Math.max(-0.35, Math.min(0.5, spin.x + spin.vx * k)); spin.vy *= Math.pow(0.88, k); spin.vx *= Math.pow(0.88, k);
            if (Date.now() - spin.user > 4000) { spin.y += (-0.5 - spin.y) * 0.02 * k; spin.x += (0 - spin.x) * 0.02 * k; }
            grp.rotation.y = spin.y + Math.sin(s2 * 0.25) * 0.05; grp.rotation.x = spin.x;
            var i2 = api.idx; if (i2 != null && tops[i2]) { cur.position.copy(tops[i2]); if (halo) halo.position.copy(tops[i2]); }
            caps.forEach(function (g2, j) { g2.material.opacity = 0.65 + 0.35 * Math.sin(s2 * 2 + j); });
          },
          resize: function () {},
          dispose: function () { c.scene.remove(grp); geos.forEach(function (g) { g.dispose(); }); mats.forEach(function (m) { m.dispose(); }); }
        };
      }, { poster: function () { return drawPoster(); }, fx: { bloom: 0.85, threshold: 0.6, chroma: 0, grain: 0, vignette: 0 }, host: stage.closest('.x-card, .xp-glass') || stage });
      if (!v) return null;
      api.dispose = function () { if (v.remove) v.remove(); };
      stage.classList.add('xp-3d');
      return api;
    }

    // MONTH $ vs the plan: a light beacon (fill = month-to-date $ / plan), with today's pace tick
    function beaconCard(R) {
      var plan = core.monthPlan(S.data || {}), day = R.asof.day, ym = day ? day.slice(0, 7) : null;
      var mtd = r2(R.list.filter(function (t) { return ym && t.day.slice(0, 7) === ym; }).reduce(function (a, t) { return a + t.usd; }, 0));
      var md2 = day ? core.monthDays(day) : { all: 0, done: 0 }, pace = plan ? plan.usd * md2.done / Math.max(1, md2.all) : null;
      var body = h('div', 'xp-beacon');
      var col = h('div', 'xp-bcol'), beam = h('div', 'xp-beam ' + tone(mtd)), tick = h('i', 'xp-btick');
      var top = plan ? Math.max(plan.usd, mtd, 1) : Math.max(Math.abs(mtd), 1), f = Math.max(0, Math.min(1, mtd / top));
      beam.style.setProperty('--f', f.toFixed(3)); if (pace != null) tick.style.setProperty('--p', Math.min(1, pace / top).toFixed(3));
      for (var k = 0; k < 14; k++) { var pt = h('span', 'xp-bpart'); pt.style.setProperty('--d', (k * 0.37 % 3).toFixed(2) + 's'); pt.style.setProperty('--x', ((k * 37) % 100) + '%'); beam.appendChild(pt); }
      col.appendChild(beam); if (pace != null) col.appendChild(tick); body.appendChild(col);
      var tx = h('div', 'xp-btx');
      tx.appendChild(h('span', 'xp-tk', (ym ? MON[+ym.slice(5, 7) - 1] + ' ' + ym.slice(0, 4) : 'Month') + ' so far'));
      var v = h('b', 'xp-bv ' + tone(mtd)); decode(v, money(Math.round(mtd), true)); tx.appendChild(v);
      if (plan) {
        tx.appendChild(h('span', 'xp-bs', 'plan ' + money(plan.usd) + ' / mo · ' + Math.round(mtd / plan.usd * 100) + '%'));
        tx.appendChild(h('span', 'xp-bs', 'pace for day ' + md2.done + ' of ' + md2.all + ': ' + money(Math.round(pace)) + ' · ' + (mtd >= pace ? 'ahead' : 'behind')));
        tx.appendChild(h('span', 'xp-bfine', 'plan = ' + plan.n + ' live accounts\' estimates' + (plan.updated ? ', accounts file ' + md(plan.updated) : '')));
      } else tx.appendChild(h('span', 'xp-bs', 'no plan in the accounts file: —'));
      body.appendChild(tx);
      body.setAttribute('role', 'img'); body.setAttribute('aria-label', 'Month so far ' + money(mtd, true) + (plan ? ' of a ' + money(plan.usd) + ' plan' : ''));
      if (KIT()) return box(R, 'Month', 'target', 'xp-beaconcard', body, { micro: 'PLAN · ACCOUNTS FILE', z: 2, par: 0.03 });
      var c = h('section', 'xp-glass xp-beaconcard'); hud(c, 'PLAN · ACCOUNTS FILE'); var hd = h('div', 'xp-hd'); hd.appendChild(h('span', 'xp-tk', 'Month')); hd.appendChild(ageEl(R)); c.appendChild(hd); c.appendChild(body); return c;
    }

    // PER-STRATEGY STREAMS: cumulative $ per bot (LIT / ATLAS / untagged) as glowing lines with flowing light
    function streamsCard(R) {
      var St = core.streams(R.list), W = 360, H = 150, P = { l: 8, r: 64, t: 12, b: 20 }, n = St.days.length;
      var vals = [0]; St.bots.forEach(function (b) { vals = vals.concat(St.by[b]); });
      var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals); if (hi === lo) { hi += 1; lo -= 1; }
      function X(i) { return P.l + (n <= 1 ? (W - P.l - P.r) / 2 : i * (W - P.l - P.r) / (n - 1)); }
      function Y(v) { return P.t + (hi - v) / (hi - lo) * (H - P.t - P.b); }
      var COL = { LIT: 'var(--x-violet, #9d59ee)', ATLAS: 'var(--x-up, #77db89)', '?': 'var(--x-muted, #9a95a8)' }, NAME = { LIT: 'Zlarior', ATLAS: 'ATLAS', '?': 'untagged' };
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, 'class': 'xp-streams', role: 'img', 'aria-label': St.bots.map(function (b) { return NAME[b] + ' ' + money(St.by[b][n - 1], true); }).join(', ') });
      svg.appendChild(sv('line', { x1: P.l, x2: W - P.r, y1: Y(0), y2: Y(0), 'class': 'xp-zero' }));
      var labY = {}, ys = St.bots.map(function (b) { return { b: b, y: Y(St.by[b][n - 1]) }; }).sort(function (a2, b2) { return a2.y - b2.y; });
      ys.forEach(function (o, i) { if (i && o.y - ys[i - 1].y < 12) o.y = ys[i - 1].y + 12; labY[o.b] = o.y; });
      St.bots.forEach(function (b) {
        var d = ''; St.by[b].forEach(function (v2, i) { d += (i ? ' L' : 'M') + X(i).toFixed(1) + ' ' + Y(v2).toFixed(1); });
        var g = sv('g', { 'class': 'xp-stream xp-s-' + (b === '?' ? 'u' : b.toLowerCase()) }); g.style.color = COL[b];
        g.appendChild(sv('path', { d: d, 'class': 'xp-sglow' })); g.appendChild(sv('path', { d: d, 'class': 'xp-sline' })); g.appendChild(sv('path', { d: d, 'class': 'xp-sflow' }));
        var lv = St.by[b][n - 1], ly = Y(lv), t = sv('text', { x: W - P.r + 6, y: labY[b] + 3, 'class': 'xp-slab' }); t.textContent = NAME[b] + ' ' + shortMoney(lv); g.appendChild(t);
        g.appendChild(sv('circle', { cx: X(n - 1), cy: ly, r: 3, 'class': 'xp-sdot' }));
        svg.appendChild(g);
      });
      var a0 = sv('text', { x: P.l, y: H - 4, 'class': 'xp-ax' }); a0.textContent = md(St.days[0]); svg.appendChild(a0);
      var a1 = sv('text', { x: W - P.r, y: H - 4, 'class': 'xp-ax', 'text-anchor': 'end' }); a1.textContent = md(St.days[n - 1]); svg.appendChild(a1);
      var foot = h('p', 'xp-hint', R.bots.map(function (b) { return (b.bot === 'LIT' ? 'Zlarior' : 'ATLAS') + ' ' + (b.live.n || 0) + ' tr · ' + b.verdict.word; }).join('  ·  '));
      if (KIT()) return box(R, 'Streams', 'layers', 'xp-streamcard', [svg, foot], { micro: 'BOT TAGS · ' + R.list.filter(function (t) { return t.bot !== '?'; }).length + ' OF ' + R.list.length, z: 1, par: 0.02 });
      var c = h('section', 'xp-glass xp-streamcard'); hud(c, 'BOT TAGS'); var hd = h('div', 'xp-hd'); hd.appendChild(h('span', 'xp-tk', 'Streams')); hd.appendChild(ageEl(R)); c.appendChild(hd); c.appendChild(svg); c.appendChild(foot); return c;
    }

    // WIN / LOSS HEAT: weekday x ET entry hour, net $ per cell (mint / red), tap = the cell
    function heatCard(R) {
      var Hm = core.heat(R.list), G = core.grid(R.list, R.asof.day), h0 = G ? G.h0 : 2, h1 = G ? G.h1 : 15, nh = h1 - h0 + 1;
      var W = 360, H = 150, L = 30, T0 = 6, cw = (W - L) / nh, ch = (H - T0 - 18) / 5;
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, 'class': 'xp-heat', role: 'img', 'aria-label': Hm.cells.length + ' weekday-hour cells with trades' });
      var by = {}; Hm.cells.forEach(function (c2) { by[c2.w + ':' + c2.hour] = c2; });
      ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'].forEach(function (dn2, r) { var t = sv('text', { x: L - 6, y: T0 + r * ch + ch / 2 + 3, 'class': 'xp-ax', 'text-anchor': 'end' }); t.textContent = dn2; svg.appendChild(t); });
      for (var hh = h0; hh <= h1; hh++) {
        if ((hh - h0) % 3 === 0) { var t2 = sv('text', { x: L + (hh - h0) * cw + cw / 2, y: H - 4, 'class': 'xp-ax', 'text-anchor': 'middle' }); t2.textContent = hh + 'h'; svg.appendChild(t2); }
        for (var w = 1; w <= 5; w++) {
          var c3 = by[w + ':' + hh], x = L + (hh - h0) * cw + 1, y = T0 + (w - 1) * ch + 1, a = c3 ? 0.25 + 0.75 * Math.min(1, Math.abs(c3.usd) / Hm.max) : 0;
          var r2x = sv('rect', { x: x, y: y, width: cw - 2, height: ch - 2, rx: 3, 'class': 'xp-hc ' + (c3 ? tone(c3.usd) : 'none'), 'data-k': w + ':' + hh });
          if (c3) r2x.style.setProperty('--a', a.toFixed(2));
          svg.appendChild(r2x);
        }
      }
      var read = h('div', 'xp-read');
      function show(k) {
        var c4 = by[k]; while (read.firstChild) read.removeChild(read.firstChild);
        var p = k.split(':'); read.appendChild(h('b', null, DOW[+p[0]] + ' ' + (+p[1] < 10 ? '0' : '') + p[1] + ':00 ET'));
        if (!c4) { read.appendChild(h('span', 'flat', 'no trade')); return; }
        read.appendChild(h('span', tone(c4.usd), money(Math.round(c4.usd), true))); read.appendChild(h('span', 'flat', c4.wins + ' of ' + c4.n + ' won'));
        [].forEach.call(svg.querySelectorAll('.xp-hc.on'), function (e) { e.classList.remove('on'); }); var on = svg.querySelector('[data-k="' + k + '"]'); if (on) on.classList.add('on');
      }
      svg.addEventListener('pointerdown', function (ev) { var r = svg.getBoundingClientRect(); if (!r.width) return; var x2 = (ev.clientX - r.left) / r.width * W, y2 = (ev.clientY - r.top) / r.height * H; var hh2 = h0 + Math.floor((x2 - L) / cw), w2 = 1 + Math.floor((y2 - T0) / ch); if (hh2 >= h0 && hh2 <= h1 && w2 >= 1 && w2 <= 5) show(w2 + ':' + hh2); });
      var best = Hm.cells.slice().sort(function (a2, b2) { return b2.usd - a2.usd; })[0]; if (best) show(best.w + ':' + best.hour);
      if (KIT()) return box(R, 'Heat', 'flame', 'xp-heatcard', [svg, read], { micro: 'WEEKDAY × HOUR ET', z: 1 });
      var c = h('section', 'xp-glass xp-heatcard'); hud(c, 'WEEKDAY × HOUR ET'); var hd = h('div', 'xp-hd'); hd.appendChild(h('span', 'xp-tk', 'Heat')); hd.appendChild(ageEl(R)); c.appendChild(hd); c.appendChild(svg); c.appendChild(read); return c;
    }

    /* ----- detail behind a tap: calendar, splits, R spread, live vs backtest table ----- */
    function moreCard(R) {
      var d = h('details', 'xp-more x-expand'), sm = h('summary', 'xp-moresum', 'Details');
      d.appendChild(sm);
      var built = false;
      d.addEventListener('toggle', function () {
        if (!d.open || built) return; built = true;
        var box = h('div', 'xp-morebox');
        if (R.all.length) { box.appendChild(calendarCard(R)); box.appendChild(splitsCard(R)); box.appendChild(histCard(R)); }
        box.appendChild(vsCard(R));
        d.appendChild(box);
      });
      return d;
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
        if (b.verdict.warn) box.appendChild(h('p', 'xp-warn', b.verdict.warn));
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
      R.sources.forEach(function (x) { if (x.n === 0) return; f.appendChild(h('span', null, x.name.split(' (')[0] + (x.to ? ' · to ' + md(x.to) : '') + ' · ' + x.built)); });
      if (!R.sources.length) f.appendChild(h('span', null, 'No feed could be read.'));
      f.appendChild(h('span', 'xp-fine', S.demo ? 'DEMO fixture.' : 'Closed live trades only. Display only.'));
      return f;
    }

    function scopeWord(R) { return S.acct === 'all' ? 'Combined, ' + R.nAccts + ' account' + (R.nAccts === 1 ? '' : 's') : 'One account: ' + (INFO[S.acct] ? INFO[S.acct].name : ''); }
    var api = { redraw: function () { if (S.data) draw(); }, setAcct: function (a) { S.acct = a; if (S.data) draw(); }, state: S };
    if (reduced()) el.classList.add('xp-still');
    return api;
  }

  var NQX = root.NQX = root.NQX || {};
  NQX.perf = { mount: mount, core: core };
  if (typeof module !== 'undefined' && module.exports) module.exports = core;
})(typeof window !== 'undefined' ? window : globalThis);
