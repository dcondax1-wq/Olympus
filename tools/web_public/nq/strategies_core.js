// STRATEGIES HUB core (day-strathub 2026-12-02; owner: "strategy hubs ... learn our current strategies more"). One card per strategy
// (LIT/Zlarior, ATLAS EMA, ATLAS MACD, ATLAS S/R, BLITZ, POSEIDON): what it does, live $ this week / month from the PC's post (NQ_FEED),
// the backtest $ a month, win rate, avg R, best hours, regimes, streaks, runners, what a breakeven stop costs, its state, its last 5 trades.
// Pure functions; classic script (window.STRATS) + CommonJS for node tests (tests/test_nq_strategies.py). Reads, never sends.
//
// nq/strategies.json (v 1; research-strategy-learn's export; a "sample": true file ships so the page works first; every part optional):
//   {v, asof (ISO), sample (bool), strategies: [{id (lit|atlas_ema|atlas_macd|atlas_sr|blitz|poseidon), name, plain, bt_pm ($/month backtest),
//    win_rate (0-1 or %), avg_r, best_hours ([2, 3] ET hours, or "02:00-05:00", or {h, pm}), regimes: [{name, pm}],
//    streak: {max_loss (trades in a row), avg_recovery_days}, runner: {share_8r (0-1 or %), revisit_entry_pct (0-1 or %)},
//    be_stop_cost_pm ($/month lost by moving the stop to breakeven), mode? (live|paper|sim), recent? ([{t, side, usd, r, exit}], paper rows)}]}
// The PC post (lite): at.a[].tr = [entry_t, exit_t, dir, qty, entry, stop, target, exit_kind, usd, r] per real account (no strategy tag),
//   board.trades = [{acct, src, key, member (EMA|MACD|S/R), entry_t, exit_t, side, usd, r, exit, open}], ck.pl = [[name, state, words]], p4 = [LIT, ATLAS, BLITZ, OF].
//   An account row is matched to its strategy by entry time (board tag within 2 min, else the same-time trade on the ATLAS account, else LIT).
(function (root) {
  'use strict';
  var ORDER = ['lit', 'atlas_ema', 'atlas_macd', 'atlas_sr', 'blitz', 'poseidon'].filter(function (k) { return k !== 'blitz' || !(globalThis.OLY_HIDDEN ? globalThis.OLY_HIDDEN.has('blitz') : typeof document !== 'undefined'); });   // fix-blitzpublic 2026-12-03: hidden (nothing said = hidden)
  var BASE = {
    lit: { name: 'Zlarior', alias: 'LIT', room: 'lit', pl: 'LIT', p4: 0, mode: 'live', plain: 'Waits for a liquidity sweep, an inducement and a shift in structure. Stop 1 tick past the sweep, one far target.' },
    atlas_ema: { name: 'ATLAS EMA', alias: 'London pullback', room: 'atlas', pl: 'ATLAS', p4: 1, mode: 'live', plain: 'London session: buys or sells a pullback to the EMA in the trend after a sweep. One far target.' },
    atlas_macd: { name: 'ATLAS MACD', alias: 'Divergence at a sweep', room: 'atlas', pl: 'ATLAS', p4: 1, mode: 'live', plain: 'A MACD divergence right at a liquidity sweep: fades the sweep. Stop past the sweep, one far target.' },
    atlas_sr: { name: 'ATLAS S/R', alias: 'NY reclaim', room: 'atlas', pl: 'ATLAS', p4: 1, mode: 'paper', plain: 'New York: price sweeps a support / resistance level and reclaims it. Trades the reclaim.' },
    blitz: { name: 'BLITZ', alias: '1-minute scalp', room: 'blitz', pl: 'BLITZ', p4: 2, mode: 'paper', plain: 'A 1-minute close outside the noise band, 11:00-15:30 ET. Stop 1.5 ATR, trails after +1R. Paper only.' },
    poseidon: { name: 'Order flow', alias: 'Paper bot', room: 'poseidon', pl: 'OF', p4: 3, mode: 'sim', plain: 'Fades a swept key level only when the footprint shows the push was absorbed. Sim / paper only.' }
  };
  var PAPER_ACCT = /blitz|acct_c|cloud|paper|backtest/i;
  var OLD_S = 3 * 86400, MATCH_S = 120, GROUP_S = 300;

  var isObj = function (x) { return !!x && typeof x === 'object' && !Array.isArray(x); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : (typeof v === 'string' && v.trim() !== '' && isFinite(+v) ? +v : null); };
  var str = function (v, max) { return v == null ? '' : String(v).slice(0, max || 160); };
  /** words from the file, with anything that looks like an account id or an email taken out */
  function clean(v, max) { return str(v, max || 200).replace(/MFFU[A-Z0-9…\.]*\d{2,}/gi, '').replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, '').replace(/\b\d{6,}\b/g, '').replace(/\s{2,}/g, ' ').trim(); }

  function usd(v, sign) {
    var n = num(v); if (n == null) return '-';
    var a = Math.round(Math.abs(n)).toLocaleString('en-US');
    return (n < 0 ? '-$' : (sign && n > 0 ? '+$' : '$')) + a;
  }
  function pm(v) { var n = num(v); return n == null ? '-' : usd(n, true) + '/mo'; }
  /** a rate as 0..1: 0.58 and 58 both mean 58 %; junk -> null */
  function frac(v) { var n = num(v); if (n == null || n < 0) return null; if (n > 1) n = n / 100; return n > 1 ? 1 : n; }
  function pct(v) { var f = frac(v); return f == null ? '-' : Math.round(f * 100) + '%'; }
  function rText(v) { var n = num(v); if (n == null) return '-'; var r = Math.round(n * 100) / 100; return (r > 0 ? '+' : r < 0 ? '-' : '') + Math.abs(r).toFixed(2) + 'R'; }
  function tone(v) { var n = num(v); return n == null || n === 0 ? '' : n > 0 ? 'up' : 'down'; }

  // ------------------------------------------------------------------------------------------------ time (ET; a day = the CME session day)
  var fmtCache = {};
  function fmt(opts) {
    var k = JSON.stringify(opts); if (k in fmtCache) return fmtCache[k];
    try { fmtCache[k] = new Intl.DateTimeFormat('en-US', Object.assign({ timeZone: 'America/New_York' }, opts)); } catch (e) { fmtCache[k] = null; }
    return fmtCache[k];
  }
  function when(v) {
    var n = num(v); if (n != null) return n > 1e11 ? Math.floor(n / 1000) : n;
    if (typeof v !== 'string' || !v) return null;
    var t = Date.parse(v); return isFinite(t) ? Math.floor(t / 1000) : null;
  }
  /** "YYYY-MM-DD" of the CME session day (ET + 6 h: a 18:00 ET start counts for the next day), the same rule as the P&L calendar */
  function cmeDay(t) {
    var f = fmt({ year: 'numeric', month: '2-digit', day: '2-digit' }), d = new Date((t + 6 * 3600) * 1000);
    if (!f) return d.toISOString().slice(0, 10);
    var p = {}; f.formatToParts(d).forEach(function (x) { p[x.type] = x.value; });
    return p.year + '-' + p.month + '-' + p.day;
  }
  /** the Monday of the week holding a "YYYY-MM-DD" day */
  function monday(day) {
    var d = new Date(day + 'T12:00:00Z'), back = (d.getUTCDay() + 6) % 7;
    return new Date(d.getTime() - back * 86400000).toISOString().slice(0, 10);
  }
  function asofText(v) {
    var t = when(v); if (t == null) return '';
    var f = fmt({ month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
    return f ? f.format(new Date(t * 1000)) + ' ET' : new Date(t * 1000).toISOString().slice(0, 16).replace('T', ' ') + ' UTC';
  }
  function tradeWhen(t) {
    var f = fmt({ month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', hour12: false });
    return t == null ? '-' : f ? f.format(new Date(t * 1000)) : new Date(t * 1000).toISOString().slice(5, 16).replace('T', ' ');
  }
  function ageText(s) {
    if (s == null) return 'unknown age';
    if (s < 60) return 'just now';
    if (s < 3600) return Math.floor(s / 60) + ' min ago';
    if (s < 86400) return Math.floor(s / 3600) + ' h ago';
    var d = Math.floor(s / 86400); return d + ' day' + (d === 1 ? '' : 's') + ' ago';
  }
  /** an hour of the day (ET): 2 -> "2 AM", 14 -> "2 PM", "02:00-05:00" kept, {h, pm} -> "2 AM (+$310/mo)" */
  function hourText(h) {
    if (isObj(h)) { var b = hourText(h.h != null ? h.h : h.hour); var p = num(h.pm != null ? h.pm : h.usd); return b && p != null ? b + ' (' + pm(p) + ')' : b; }
    var n = num(h);
    if (n != null && n >= 0 && n < 24 && Math.floor(n) === n) return (n % 12 === 0 ? 12 : n % 12) + (n < 12 ? ' AM' : ' PM');
    return clean(h, 24);
  }
  function hoursText(list) {
    var a = arr(list).map(hourText).filter(Boolean).slice(0, 4);
    return a.length ? a.join(', ') + ' ET' : '-';
  }

  // ------------------------------------------------------------------------------------------------ the PC post -> live trades per strategy
  function memberId(t) {
    var m = str(t.member, 12).toUpperCase().replace(/\s+/g, ''), k = str(t.key, 40).toLowerCase(), a = str(t.acct, 24).toLowerCase();
    if (m === 'EMA' || /^ema/.test(k)) return 'atlas_ema';
    if (m === 'MACD' || /^macd/.test(k)) return 'atlas_macd';
    if (m === 'S/R' || m === 'SR' || /^sr[_-]/.test(k)) return 'atlas_sr';
    if (/blitz/.test(k) || /blitz/.test(a)) return 'blitz';
    if (/^(of|ofl|poseidon)/.test(k)) return 'poseidon';
    if (k === 'lit' || /^lit/.test(k) || (!m && (a === 'lit' || a === 'mffu50k_eval'))) return 'lit';
    if (a === 'atlas') return 'atlas';
    return null;
  }
  var canon = function (a) { return a === 'lit' ? 'mffu50k_eval' : a; };
  /** every real-money trade row of the post, each with its strategy id ('atlas' = an ATLAS trade whose member the post does not name) */
  function liveRows(lite) {
    var L = isObj(lite) ? lite : {}, at = isObj(L.at) ? L.at : {}, bd = isObj(L.board) ? L.board : {}, rows = [], tags = [], paper = [];
    arr(bd.trades).forEach(function (t) {
      if (!isObj(t) || num(t.entry_t) == null) return;
      var id = memberId(t), dir = /short/i.test(str(t.side, 8)) || num(t.side) === -1 ? -1 : 1;
      if (t.src === 'live') {
        if (id) tags.push({ t: num(t.entry_t), id: id, dir: dir });
        rows.push({ acct: canon(str(t.acct, 24)), t: num(t.entry_t), xt: num(t.exit_t), dir: dir, usd: num(t.usd), r: num(t.r), why: str(t.exit, 12).toUpperCase(),
          open: t.open === true || num(t.exit_t) == null, id: id, src: 'board' });
      } else if (t.src === 'paper' && id) {
        paper.push({ id: id, t: num(t.entry_t), xt: num(t.exit_t), dir: dir, usd: num(t.usd), r: num(t.r), why: str(t.exit, 12).toUpperCase(), open: t.open === true, n: 1, paper: true });
      }
    });
    var acc = [];
    arr(at.a).forEach(function (a) {
      if (!isObj(a) || !a.id || PAPER_ACCT.test(String(a.id))) return;
      arr(a.tr).forEach(function (r) {
        if (!Array.isArray(r) || num(r[0]) == null) return;
        acc.push({ acct: canon(str(a.id, 24)), t: num(r[0]), xt: num(r[1]), dir: num(r[2]) === -1 ? -1 : 1, usd: num(r[8]), r: num(r[9]), why: str(r[7], 12).toUpperCase(),
          open: num(r[1]) == null, id: null, src: 'at' });
      });
    });
    // a board row that an account row already holds is the same trade (same account, entry within 2 min): the account row wins
    rows = acc.concat(rows.filter(function (b) { return !acc.some(function (x) { return x.acct === b.acct && Math.abs(x.t - b.t) <= MATCH_S; }); }));
    var atlasT = rows.filter(function (x) { return x.acct === 'atlas'; });
    rows.forEach(function (x) {
      if (x.id && x.id !== 'atlas') return;
      var tag = tags.filter(function (g) { return Math.abs(g.t - x.t) <= MATCH_S && g.dir === x.dir; })[0];
      if (tag) { x.id = tag.id; return; }
      if (x.acct === 'atlas' || atlasT.some(function (y) { return y !== x && Math.abs(y.t - x.t) <= MATCH_S && y.dir === x.dir; })) { x.id = 'atlas'; return; }
      x.id = 'lit';
    });
    return { rows: rows, paper: paper };
  }
  /** one signal = the copies on several accounts (same strategy, side, entry within 5 min): total $, account count, R of the biggest copy */
  function group(rows) {
    var out = [];
    rows.slice().sort(function (a, b) { return a.t - b.t; }).forEach(function (x) {
      var g = out.filter(function (o) { return o.id === x.id && o.dir === x.dir && Math.abs(o.t - x.t) <= GROUP_S; })[0];
      if (!g) { g = { id: x.id, t: x.t, xt: x.xt, dir: x.dir, usd: null, r: null, big: -1, why: '', open: false, n: 0, accts: [] }; out.push(g); }
      if (g.accts.indexOf(x.acct) < 0) g.accts.push(x.acct);
      g.n = g.accts.length;
      if (x.open) g.open = true;
      if (x.usd != null && !x.open) {
        g.usd = Math.round(((g.usd || 0) + x.usd) * 100) / 100;
        if (Math.abs(x.usd) > g.big) { g.big = Math.abs(x.usd); if (x.r != null) g.r = x.r; if (x.why) g.why = x.why; }
      }
      if (g.r == null && x.r != null) g.r = x.r;
      if (!g.why && x.why) g.why = x.why;
      if (x.xt != null && (g.xt == null || x.xt > g.xt)) g.xt = x.xt;
    });
    out.forEach(function (g) { delete g.big; });
    return out;
  }
  function tradeLine(g) {
    var bits = [tradeWhen(g.t), g.dir === -1 ? 'SHORT' : 'LONG'];
    if (g.open && g.usd == null) bits.push('open now');
    else { if (g.why) bits.push(g.why); if (g.r != null) bits.push(rText(g.r)); }
    return { when: bits.join(' · '), usd: g.open && g.usd == null ? 'open' : g.usd == null ? '-' : usd(g.usd, true), tone: g.open && g.usd == null ? 'open' : tone(g.usd),
      acct: g.paper ? 'paper' : g.n ? (g.n === 1 ? '1 account' : g.n + ' accounts') : '' };
  }

  // ------------------------------------------------------------------------------------------------ state (armed / paper / Sim / off)
  function stateOf(id, lite, mode, nowS) {
    var L = isObj(lite) ? lite : {}, b = BASE[id], ck = isObj(L.ck) ? L.ck : {};
    if (!isObj(lite)) return { word: 'No PC report', cls: 'off' };
    var pl = arr(ck.pl).filter(function (r) { return Array.isArray(r) && str(r[0], 12).toUpperCase() === b.pl; })[0] || null;
    var st = pl ? str(pl[1], 12).toLowerCase() : Array.isArray(L.p4) ? str(L.p4[b.p4], 12).toLowerCase() : '';
    var words = pl ? str(pl[2], 120).toLowerCase() : '';
    var age = num(L.t) != null && nowS != null ? nowS - num(L.t) : null, stale = age != null && age > 36 * 3600;
    var w;
    if (!st) w = { word: 'Not reported', cls: 'off' };
    else if (/^(off|stop|stopped|hidden)/.test(st)) w = { word: mode === 'live' ? 'Off' : 'Off (' + (mode === 'sim' ? 'Sim' : 'paper') + ')', cls: 'off' };
    else if (mode === 'live') w = /not armed|unarmed|disarmed/.test(words) ? { word: 'Running, not armed', cls: 'warn' } : /armed/.test(words) ? { word: 'Armed · live', cls: 'live' }
      : /^run/.test(st) ? { word: 'Running · live', cls: 'live' } : { word: 'Not running', cls: 'warn' };
    else if (mode === 'sim') w = { word: 'Sim · paper', cls: 'paper' };
    else w = { word: 'Paper', cls: 'paper' };
    if (stale && w.cls !== 'off') { w = { word: w.word + ' (old report)', cls: 'warn' }; }
    return w;
  }

  // ------------------------------------------------------------------------------------------------ the view
  function view(file, lite, opts) {
    opts = opts || {};
    var nowS = num(opts.now) != null ? num(opts.now) : Math.floor(Date.now() / 1000);
    var F = isObj(file) ? file : null, samp = !!(F && F.sample === true);
    // ASC-099: a placeholder (sample:true) file never shows its numbers: research tiles stay '-' until the real export lands
    var list = F && !samp ? arr(F.strategies).filter(isObj) : [];
    var asofT = F ? when(F.asof) : null;
    var today = cmeDay(nowS), wk = monday(today), mo = today.slice(0, 7);
    var LR = liveRows(lite), groups = group(LR.rows);
    var cards = ORDER.map(function (id) {
      var b = BASE[id], s = list.filter(function (x) { return str(x.id, 24).toLowerCase() === id; })[0] || null;
      var mode = s && /^(live|paper|sim)$/i.test(str(s.mode, 8)) ? str(s.mode, 8).toLowerCase() : b.mode;
      if (id === 'atlas_sr' && groups.some(function (g) { return g.id === 'atlas_sr'; })) mode = 'live';   // S/R went live: the post shows a real S/R trade
      var mine = groups.filter(function (g) { return g.id === id; });
      var closed = mine.filter(function (g) { return g.usd != null && g.xt != null; });
      var sumIn = function (test) { var rs = closed.filter(function (g) { return test(cmeDay(g.xt)); }); return { usd: rs.length ? Math.round(rs.reduce(function (a, g) { return a + g.usd; }, 0) * 100) / 100 : 0, n: rs.length }; };
      var wkS = sumIn(function (d) { return d >= wk && d <= today; }), moS = sumIn(function (d) { return d.slice(0, 7) === mo; });
      var paperRows = LR.paper.filter(function (p) { return p.id === id; }).concat(s ? arr(s.recent).filter(isObj).map(function (r) {
        return { id: id, t: when(r.t), xt: when(r.xt), dir: /short|sell|-1/i.test(str(r.side, 8)) ? -1 : 1, usd: num(r.usd), r: num(r.r), why: str(r.exit, 12).toUpperCase(), open: r.open === true, n: 0, paper: true };
      }).filter(function (r) { return r.t != null; }) : []);
      var last = mine.concat(mode === 'live' ? [] : paperRows).sort(function (a, b2) { return b2.t - a.t; }).slice(0, 5).map(tradeLine);
      var st = stateOf(id, lite, mode, nowS);
      var regs = s ? arr(s.regimes).filter(isObj).filter(function (r) { return num(r.pm) != null; }).slice(0, 6) : [];
      var top = regs.reduce(function (a, r) { return Math.max(a, Math.abs(num(r.pm))); }, 0) || 1;
      var streak = s && isObj(s.streak) ? s.streak : {}, run = s && isObj(s.runner) ? s.runner : {};
      var ml = num(streak.max_loss), rd = num(streak.avg_recovery_days), s8 = frac(run.share_8r), rv = frac(run.revisit_entry_pct), be = s ? num(s.be_stop_cost_pm) : null;
      var facts = [];
      if (ml != null) facts.push({ k: 'streak', text: 'Worst losing streak: ' + ml + ' in a row' + (rd != null ? '; back to even in about ' + (Math.round(rd * 10) / 10) + ' trading day' + (rd === 1 ? '' : 's') + ' on average.' : '.') });
      if (s8 != null) facts.push({ k: 'runner', text: Math.round(s8 * 100) + '% of trades run all the way to 8R' + (rv != null ? '; ' + Math.round(rv * 100) + '% of those come back to the entry price first.' : '.') });
      if (be != null) facts.push({ k: 'be', tone: be > 0 ? 'down' : '', text: be > 0 ? 'Moving the stop to breakeven by hand costs about ' + usd(be) + ' a month (backtest): the runners get stopped at $0.'
        : 'A breakeven stop did not cost money in the backtest (' + usd(be, true) + '/mo).' });
      return {
        id: id, name: s && s.name ? clean(s.name, 30) : b.name, alias: b.alias, room: 'strat.html?s=' + b.room, mode: mode,
        modeText: mode === 'live' ? 'LIVE' : mode === 'sim' ? 'SIM' : 'PAPER',
        plain: s && s.plain ? clean(s.plain, 220) : b.plain, inFile: !!s,
        state: st,
        week: mode === 'live' || wkS.n ? { text: usd(wkS.usd, true), n: wkS.n, tone: tone(wkS.usd), sub: wkS.n ? wkS.n + ' trade' + (wkS.n === 1 ? '' : 's') : 'no trades yet' } : null,
        month: mode === 'live' || moS.n ? { text: usd(moS.usd, true), n: moS.n, tone: tone(moS.usd), sub: moS.n ? moS.n + ' trade' + (moS.n === 1 ? '' : 's') : 'no trades yet' } : null,
        btPm: s ? pm(s.bt_pm) : '-', btTone: s ? tone(s.bt_pm) : '', winRate: s ? pct(s.win_rate) : '-', avgR: s ? rText(s.avg_r) : '-',
        hours: s ? hoursText(s.best_hours) : '-',
        regimes: regs.map(function (r) { var v = num(r.pm); return { name: clean(r.name, 40) || '-', pmText: pm(v), tone: tone(v), fill: Math.max(0.03, Math.abs(v) / top) }; }),
        facts: facts, last: last, open: mine.some(function (g) { return g.open; })
      };
    });
    // ATLAS trades the post does not name a member for (a hand-routed or older-PC row): shown once, never guessed into a member
    var unk = group(LR.rows.filter(function (x) { return x.id === 'atlas'; })).filter(function (g) { return g.usd != null && g.xt != null && cmeDay(g.xt).slice(0, 7) === mo; });
    var tot = function (test) { var gs = groups.filter(function (g) { return g.usd != null && g.xt != null && test(cmeDay(g.xt)); }); return { usd: Math.round(gs.reduce(function (a, g) { return a + g.usd; }, 0) * 100) / 100, n: gs.length }; };
    var tw = tot(function (d) { return d >= wk && d <= today; }), tm = tot(function (d) { return d.slice(0, 7) === mo; });
    var L = isObj(lite) ? lite : null, pcAge = L && num(L.t) != null ? Math.max(0, nowS - num(L.t)) : null;
    var age = asofT == null ? null : Math.max(0, nowS - asofT);
    return {
      ok: !!F && !samp, sample: samp, cards: cards,
      fileSay: samp ? 'The research numbers (backtest $, win rate, regimes) are waiting for data: the file on the site is a placeholder, so none of it is shown. Live $ below are real, from the PC.' : !F ? 'No strategy research on the site yet: backtest numbers show once the file is published.' : !list.length ? 'The research file has no strategies in it yet.' : '',
      asofText: asofT == null ? '' : asofText(asofT), ageText: ageText(age), old: age == null || age > OLD_S,
      live: L ? { week: { text: usd(tw.usd, true), tone: tone(tw.usd), n: tw.n }, month: { text: usd(tm.usd, true), tone: tone(tm.usd), n: tm.n },
        say: 'Live, real accounts: this week ' + usd(tw.usd, true) + ' (' + tw.n + ' trade' + (tw.n === 1 ? '' : 's') + '), this month ' + usd(tm.usd, true) + ' (' + tm.n + ').' } : null,
      unnamed: unk.length ? 'ATLAS trades the PC post does not name a member for this month: ' + unk.length + ', ' + usd(unk.reduce(function (a, g) { return a + g.usd; }, 0), true) + '.' : '',
      pcText: !L ? 'No PC report yet' : pcAge == null ? 'PC report time unknown' : 'PC reported ' + ageText(pcAge),
      pcOld: pcAge == null || pcAge > 36 * 3600, weekOf: wk, month: mo
    };
  }

  var API = { ORDER: ORDER, BASE: BASE, view: view, liveRows: liveRows, group: group, memberId: memberId, stateOf: stateOf, cmeDay: cmeDay, monday: monday,
    usd: usd, pm: pm, pct: pct, frac: frac, rText: rText, hourText: hourText, hoursText: hoursText, clean: clean, tradeLine: tradeLine, ageText: ageText, asofText: asofText };
  root.STRATS = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
