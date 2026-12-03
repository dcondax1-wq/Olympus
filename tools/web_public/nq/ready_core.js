// READY BOARD core (day-readyboard 2026-12-01): BLITZ + POSEIDON on their way to graduation + the take-profit alert tally,
// from the PC's public status post (../pc_feed.js / nqfeed.js "lite"). Pure functions; classic script (window.READY) + CommonJS for
// node tests (tests/test_nq_ready.py). It only READS: nothing here arms, routes or trades.
//
// Status blocks it reads (all optional; a missing one renders "not reported yet"):
//   bzl  BLITZ Sim practice lane + graduation (engine/blitz_lane.lane_tiny, day-blitz-sim):
//        {on, account (Sim name or "not Sim"), day, n (closed today), usd (Sim $ today), o (open), sk (refused today),
//         f (forward trades counted), need (40), pf, net ($), dd ($, <= 0), slip (ticks a trade), g (collecting|graduated|shelved),
//         card, pm ($/month), since (graduation day), ga, gs}
//   ck.og POSEIDON Sim lane + graduation (engine/of_grad.tiny, day-of-ready; rides the never-cut "ck" checklist block; a top-level
//        "og" / "ofg" with the same keys is read too): {on 1/0, a (Sim name or "not Sim"), n (Sim trades from 2026-11-28), need (30),
//        pf, usd (Sim $), dd ($ drawdown), gap (ticks vs the model), st (w watching / g graduated / f failed), ss, y (full-year check
//        p pending / y passed / n failed), last (MM-DD), run (runner alive 1/0), td (today in a few words)}.
//        Gate (research/orderflow/DESIGN_graduation.md): first 30 Sim trades PF >= 1.20, net > $0, DD <= $1,200, fills <= 2 ticks + year.
//   ofl  POSEIDON practice lane on Sim today (engine/oflive.lane_tiny): {on, account, cap, used, day, trades:[{t,dir,qty,status,pnl,why}]}
//   ofp  POSEIDON paper bot today (engine/oflive.paper_tiny): {d, n, o, R, ln}
//   tpa  take-profit "your call" alerts this week (engine/tp_alert.week_tiny, day-tpalert): {n, c (closed), o (open),
//        hyp ($ if taken at the alert), act ($ held to the bot's exit)}
(function (root) {
  'use strict';
  var BZ_FROM = '2026-12-01', OF_FROM = '2026-11-28';   // engine/blitz_grad.SIM_FROM, engine/of_grad.FWD_FROM
  var BZ_GATE = { n: 40, pf: 1.30, dd: 1500, slip: 2 }, OF_GATE = { n: 30, pf: 1.20, dd: 1200, gap: 2 };   // research/orderflow/DESIGN_graduation.md (6 x $200 risk)
  var BZ_PACE = 1.5, OF_PACE = 0.9;   // trades a session when nothing has come in yet (BLITZ 2026 backtest ~7/week; lane A 40 of 43 days, 1 a day)

  var isObj = function (x) { return !!x && typeof x === 'object' && !Array.isArray(x); };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : (typeof v === 'string' && v.trim() !== '' && isFinite(+v) ? +v : null); };
  function usd(v, sign) {
    var n = num(v); if (n == null) return '-';
    var a = Math.round(Math.abs(n)).toLocaleString('en-US');
    return (n < 0 ? '-$' : (sign && n > 0 ? '+$' : '$')) + a;
  }
  function fx(v, d) { var n = num(v); return n == null ? '-' : n.toFixed(d == null ? 2 : d); }
  function etDay(nowS) {
    try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(nowS * 1000)); }
    catch (e) { return new Date(nowS * 1000 - 5 * 3600000).toISOString().slice(0, 10); }
  }
  /** trading days (Mon-Fri) from `from` to `to`, both counted; 0 before the start */
  function tradingDays(from, to) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(from)) || !/^\d{4}-\d{2}-\d{2}$/.test(String(to))) return 0;
    var a = Date.UTC(+from.slice(0, 4), +from.slice(5, 7) - 1, +from.slice(8, 10)), b = Date.UTC(+to.slice(0, 4), +to.slice(5, 7) - 1, +to.slice(8, 10)), n = 0;
    for (var t = a; t <= b && n < 4000; t += 86400000) { var w = new Date(t).getUTCDay(); if (w && w < 6) n++; }
    return n;
  }
  function ageText(s) {
    if (s == null) return 'no report';
    if (s < 60) return 'just now';
    if (s < 3600) return Math.floor(s / 60) + ' min ago';
    if (s < 86400) return Math.floor(s / 3600) + ' h ago';
    var d = Math.floor(s / 86400); return d + ' day' + (d === 1 ? '' : 's') + ' ago';
  }
  /** a bar 0..1 (clamped) */
  var frac = function (v, of) { var a = num(v), b = num(of); return a == null || !b ? 0 : Math.max(0, Math.min(1, a / b)); };
  function more(k, word) { return k + ' more ' + word + (k === 1 ? '' : 's'); }
  function pace(left, perDay) {
    if (!(left > 0) || !(perDay > 0)) return '';
    var d = Math.ceil(left / perDay);
    return 'At about ' + (Math.round(perDay * 10) / 10) + ' a trading day: ~' + d + ' more trading day' + (d === 1 ? '' : 's') + ' (~' + Math.max(1, Math.round(d / 5)) + ' week' + (Math.round(d / 5) > 1 ? 's' : '') + ').';
  }

  // ------------------------------------------------------------------------------------------------ BLITZ
  function blitz(lite, nowS) {
    var b = isObj(lite) && isObj(lite.bzl) ? lite.bzl : null, today = etDay(nowS);
    var days = tradingDays(BZ_FROM, today);
    var out = { id: 'bz', name: 'BLITZ', what: 'scalper · MNQ', reported: !!b, days: days, gateN: BZ_GATE.n };
    if (!b) {
      return Object.assign(out, { status: 'paper', statusWord: 'paper', f: 0, need: BZ_GATE.n,
        bars: [bar('trades', 'Forward trades', 0, BZ_GATE.n, '0 / ' + BZ_GATE.n, null, 'grey'),
               bar('pf', 'Profit factor', 0, BZ_GATE.pf * 1.5, 'not reported yet', 'gate ' + BZ_GATE.pf.toFixed(2), 'grey', BZ_GATE.pf / (BZ_GATE.pf * 1.5))],
        net: null, netText: 'not reported yet', today: null,
        left: ['The PC has not sent BLITZ practice numbers yet (status block "bzl").', 'Then ' + BZ_GATE.n + ' Sim trades with PF ' + BZ_GATE.pf.toFixed(2) + ' or better.'] });
    }
    var f = Math.max(0, Math.round(num(b.f) || 0)), need = Math.round(num(b.need) || BZ_GATE.n), pf = num(b.pf), net = num(b.net), dd = num(b.dd), slip = num(b.slip);
    var g = String(b.g || 'collecting'), sim = /^(Sim|Playback)\d+$/.test(String(b.account || ''));
    var status = g === 'graduated' ? 'yes' : g === 'shelved' ? 'shelved' : (b.on === true && sim ? 'sim' : 'paper');
    var left = [];
    if (status === 'yes') left.push('Passed every check: your yes is on the Decide card' + (b.ga ? ' (put it on ' + b.ga + (b.gs ? ' at ' + b.gs : '') + ')' : '') + '. Nothing goes live without your typed phrase.');
    else if (status === 'shelved') left.push('Shelved by its own stop rule: no ask. It needs a rethink, not more trades.');
    else {
      if (b.on !== true) left.push('The Sim practice lane is OFF: one line at the PC turns it on (python -X utf8 -m engine.blitz_lane --sim on), Sim only.');
      else if (!sim) left.push('The practice lane is set to a non-Sim account and refuses to trade: Sim only.');
      if (f < need) left.push(more(need - f, 'Sim trade') + ' (' + f + ' of ' + need + ').');
      if (pf == null) left.push('PF ' + BZ_GATE.pf.toFixed(2) + ' or better (none yet).');
      else if (pf < BZ_GATE.pf) left.push('PF must reach ' + BZ_GATE.pf.toFixed(2) + ' (now ' + pf.toFixed(2) + ').');
      if (dd != null && Math.abs(dd) > BZ_GATE.dd) left.push('Drawdown over $' + BZ_GATE.dd.toLocaleString('en-US') + ' (now ' + usd(-Math.abs(dd)) + ').');
      if (slip != null && slip > BZ_GATE.slip) left.push('Fills must stay within ' + BZ_GATE.slip + ' ticks of the model (now ' + fx(slip, 1) + ').');
      if (f >= need && !left.length) left.push('Every number is in: waiting for the PC\'s next check (also PF +1 tick, mean R, both halves).');
      var p = pace(need - f, f > 0 && days >= 3 ? Math.min(6, f / days) : BZ_PACE); if (p && f < need) left.push(p);   // own pace after 3 days (the lane takes 6 a day at most)
    }
    var bars = [bar('trades', 'Forward trades', f, need, f + ' / ' + need, null, f >= need ? 'mint' : 'violet'),
      bar('pf', 'Profit factor', pf == null ? 0 : pf, BZ_GATE.pf * 1.5, pf == null ? 'no trades yet' : pf >= 99 ? 'no loss yet' : pf.toFixed(2), 'gate ' + BZ_GATE.pf.toFixed(2),   // blitz_grad._pf: 99.0 = no loser yet
          pf == null ? 'grey' : pf >= BZ_GATE.pf ? 'mint' : 'gold', BZ_GATE.pf / (BZ_GATE.pf * 1.5)),
      bar('dd', 'Drawdown', dd == null ? 0 : Math.abs(dd), BZ_GATE.dd, dd == null ? '-' : usd(-Math.abs(dd)), 'max $' + BZ_GATE.dd.toLocaleString('en-US'),
          dd != null && Math.abs(dd) > BZ_GATE.dd ? 'red' : 'mint')];
    if (slip != null) bars.push(bar('slip', 'Slippage', slip, BZ_GATE.slip * 2, fx(slip, 1) + ' ticks', 'budget ' + BZ_GATE.slip, slip > BZ_GATE.slip ? 'red' : 'mint', 0.5));
    // red team 12-01: only TODAY's lane numbers (an old post from Friday must not read as 'Today' on Monday)
    var td = b.day === today && (num(b.n) != null || num(b.o)) ? { n: Math.round(num(b.n) || 0), usd: num(b.usd), o: Math.round(num(b.o) || 0), sk: Math.round(num(b.sk) || 0), day: b.day, where: 'Sim' } : null;
    return Object.assign(out, { status: status, statusWord: WORDS[status], f: f, need: need, pf: pf, net: net, netText: net == null ? '-' : usd(net, true),
      dd: dd, slip: slip, bars: bars, left: left, today: td, account: sim ? b.account : null, pm: num(b.pm) });
  }

  // ------------------------------------------------------------------------------------------------ POSEIDON
  /** the ET day the PC made this post (heartbeat t, else reporter t); null without a time */
  function postDay(lite) {
    var t = isObj(lite) ? num(lite.t) || (isObj(lite.reporter) ? num(lite.reporter.t) : null) : null;
    return t ? etDay(t) : null;
  }
  /** the graduation block: ck.og (day-of-ready, engine/of_grad.tiny: rides the never-cut checklist), else a top-level og / ofg copy */
  function ogOf(lite) {
    if (!isObj(lite)) return null;
    if (isObj(lite.ck) && isObj(lite.ck.og)) return lite.ck.og;
    return isObj(lite.og) ? lite.og : isObj(lite.ofg) ? lite.ofg : null;
  }
  function poseidon(lite, nowS) {
    var o = ogOf(lite), l = isObj(lite) && isObj(lite.ofl) ? lite.ofl : null, p = isObj(lite) && isObj(lite.ofp) ? lite.ofp : null;
    var today = etDay(nowS), days = tradingDays(OF_FROM, today);
    var simOn = o ? (num(o.on) === 1 || o.on === true) && /^(Sim|Playback)\d+$/.test(String(o.a || 'Sim102'))
                  : !!(l && l.on === true && /^(Sim|Playback)\d+$/.test(String(l.account || '')));
    var out = { id: 'of', name: 'POSEIDON', what: 'order flow · lane A', reported: !!o, days: days, gateN: OF_GATE.n };
    var td = null;
    if (o && typeof o.td === 'string' && o.td && postDay(lite) === today) td = { words: o.td.slice(0, 40), where: 'Sim' };   // og.td = the POST's day (no day key)
    else if (l && l.day === today) {
      var tr = Array.isArray(l.trades) ? l.trades : [], done = tr.filter(function (t) { return isObj(t) && t.status === 'closed' && num(t.pnl) != null; });
      td = { n: done.length, usd: done.length ? done.reduce(function (s, t) { return s + num(t.pnl); }, 0) : null,
             o: tr.filter(function (t) { return isObj(t) && /^(open|sending|unknown)$/.test(String(t.status)); }).length,
             sk: tr.filter(function (t) { return isObj(t) && t.status === 'refused'; }).length, day: l.day, where: 'Sim' };
    } else if (p && p.d === today) {
      td = { n: Math.round(num(p.n) || 0), usd: null, R: num(p.R), o: Math.round(num(p.o) || 0), sk: 0, day: p.d, where: 'paper' };
    }
    var GATE_TXT = OF_GATE.n + ' Sim trades: PF ' + OF_GATE.pf.toFixed(2) + '+, net above $0, drawdown under $' + OF_GATE.dd.toLocaleString('en-US') + ', fills within ' + OF_GATE.gap + ' ticks; and the full-year check.';
    if (!o) {
      var lft = ['The PC has not sent POSEIDON\'s graduation numbers yet (status block "ck.og").'];
      lft.push(simOn ? 'The Sim practice lane is ON.' : l ? 'The Sim practice lane is OFF.' : 'The Sim practice lane has not reported.');
      lft.push('Then ' + GATE_TXT);
      return Object.assign(out, { status: simOn ? 'sim' : 'paper', statusWord: WORDS[simOn ? 'sim' : 'paper'], f: 0, need: OF_GATE.n,
        bars: [bar('trades', 'Sim trades', 0, OF_GATE.n, '0 / ' + OF_GATE.n, null, 'grey'),
               bar('pf', 'Profit factor', 0, OF_GATE.pf * 1.5, 'not reported yet', 'gate ' + OF_GATE.pf.toFixed(2), 'grey', 2 / 3)],
        net: null, netText: 'not reported yet', today: td, left: lft });
    }
    var f = Math.max(0, Math.round(num(o.n) || 0)), need = Math.round(num(o.need) || OF_GATE.n), pf = num(o.pf), net = num(o.usd);
    var dd = num(o.dd) == null ? null : Math.abs(num(o.dd)), gap = num(o.gap), st = String(o.st || 'w'), yr = String(o.y || 'p');
    var status = st === 'g' ? 'yes' : st === 'f' ? 'shelved' : simOn ? 'sim' : 'paper';
    var left = [];
    if (status === 'yes') left.push('Passed the Sim trades and the full-year check: your yes is on the Decide card (Zlarior 25K #2 at $100 a trade). Nothing goes live without your typed phrase.');
    else if (status === 'shelved') left.push('Failed its pre-set gate: it stays on Sim, no ask. ' + (yr === 'n' ? 'The full-year check failed.' : 'The Sim numbers missed the gate.'));
    else {
      if (!simOn) left.push(String(o.a) === 'not Sim' ? 'The practice lane is set to a non-Sim account and refuses to trade: Sim only.' : 'The Sim practice lane is OFF: Telegram /oflane on (Sim only).');
      if (f < need) left.push(more(need - f, 'Sim trade') + ' (' + f + ' of ' + need + ', 1 a day at most).');
      if (pf != null && pf < OF_GATE.pf) left.push('PF must be ' + OF_GATE.pf.toFixed(2) + ' or better on the first ' + need + ' (now ' + pf.toFixed(2) + ').');
      if (f > 0 && net != null && net <= 0) left.push('Net must end above $0 (now ' + usd(net) + ').');
      if (dd != null && dd > OF_GATE.dd) left.push('Drawdown over $' + OF_GATE.dd.toLocaleString('en-US') + ' (now ' + usd(-dd) + ').');
      if (gap != null && gap > OF_GATE.gap) left.push('Fills must stay within ' + OF_GATE.gap + ' ticks of the model (now ' + fx(gap, 1) + ').');
      left.push(yr === 'y' ? 'Full-year check: passed.' : 'Full-year check: still pending (the PC\'s year of tick days has to reach the cloud).');
      var pc = pace(need - f, f > 0 && days >= 3 ? Math.min(1, f / days) : OF_PACE); if (pc && f < need) left.push(pc);   // max 1 a day
    }
    var bars = [bar('trades', 'Sim trades', f, need, f + ' / ' + need, null, f >= need ? 'mint' : 'violet'),
      bar('pf', 'Profit factor', pf == null ? 0 : pf, OF_GATE.pf * 1.5, pf == null ? 'no trades yet' : pf >= 99 ? 'no loss yet' : pf.toFixed(2), 'gate ' + OF_GATE.pf.toFixed(2),
          pf == null ? 'grey' : pf >= OF_GATE.pf ? 'mint' : 'gold', 2 / 3),
      bar('dd', 'Drawdown', dd == null ? 0 : dd, OF_GATE.dd, dd == null ? '-' : usd(-dd), 'max $' + OF_GATE.dd.toLocaleString('en-US'), dd != null && dd > OF_GATE.dd ? 'red' : 'mint')];
    if (gap != null) bars.push(bar('slip', 'Slippage', Math.max(0, gap), OF_GATE.gap * 2, fx(gap, 1) + ' ticks', 'budget ' + OF_GATE.gap, gap > OF_GATE.gap ? 'red' : 'mint', 0.5));
    return Object.assign(out, { status: status, statusWord: WORDS[status], f: f, need: need, pf: pf, net: net, netText: net == null ? '-' : usd(net, true),
      dd: dd, gap: gap, year: yr === 'y' ? 'passed' : yr === 'n' ? 'failed' : 'pending', bars: bars, left: left, today: td, account: simOn ? (o.a || null) : null });
  }

  var WORDS = { paper: 'paper', sim: 'Sim practice', yes: 'ready for your yes', shelved: 'shelved' };
  function bar(id, label, v, of, text, mark, tone, markAt) {
    return { id: id, label: label, fill: frac(v, of), text: text, mark: mark || null, markAt: markAt == null ? null : Math.max(0, Math.min(1, markAt)), tone: tone || 'violet' };
  }

  // ------------------------------------------------------------------------------------------------ take-profit alerts
  function tpa(lite) {
    var t = isObj(lite) && isObj(lite.tpa) ? lite.tpa : null;
    if (!t) return { reported: false, say: 'No "your call" take-profit alert this week yet (or the PC has not sent the tally).', n: 0 };
    var n = Math.round(num(t.n) || 0), c = Math.round(num(t.c) || 0), o = Math.round(num(t.o) || 0), hyp = num(t.hyp), act = num(t.act);
    var out = { reported: true, n: n, c: c, o: o, hyp: hyp, act: act, hypText: usd(hyp, true), actText: usd(act, true) };
    var head = n + ' alert' + (n === 1 ? '' : 's') + ' this week';
    if (!c) { out.say = head + ', none closed yet' + (o ? ' (' + o + ' still open)' : '') + ': the $ comparison comes when they close.'; out.better = null; return out; }
    var d = (act || 0) - (hyp || 0);
    out.better = d > 0 ? 'hold' : d < 0 ? 'take' : 'same';
    out.diff = Math.abs(d);
    out.say = head + ' (' + c + ' closed' + (o ? ', ' + o + ' open' : '') + '). ' + (d > 0 ? 'Holding to the bot\'s exit made ' + usd(d) + ' more than taking at the alert.'
      : d < 0 ? 'Taking at the alert would have made ' + usd(-d) + ' more than holding.' : 'Taking and holding came out the same.');
    return out;
  }

  /** the whole board: {age, old, bots:[bz, of], ready (count of 'yes'), tpa, say} */
  function board(lite, opts) {
    var nowS = (opts && num(opts.now)) || Date.now() / 1000;
    var t = isObj(lite) ? num(lite.t) || (isObj(lite.reporter) ? num(lite.reporter.t) : null) : null;
    var age = t ? Math.max(0, Math.floor(nowS - t)) : null;
    var bots = ((globalThis.OLY_HIDDEN ? globalThis.OLY_HIDDEN.has('blitz') : typeof document !== 'undefined') ? [] : [blitz(lite, nowS)]).concat([poseidon(lite, nowS)]),   // fix-blitzpublic: a hidden BLITZ has no row
        ready = bots.filter(function (b) { return b.status === 'yes'; }).length;
    var say = !isObj(lite) ? 'No report from the PC yet.'
      : ready ? ready + ' of ' + bots.length + ' ready for your yes.'
      : (bots.length > 1 ? 'Neither is ready yet: ' : 'Not ready yet: ') + bots.map(function (b) { return b.name + ' ' + (b.reported ? b.f + ' of ' + b.need : 'not reported'); }).join(', ') + '.';
    return { age: age, ageText: ageText(age), old: age == null || age > 36 * 3600, bots: bots, ready: ready, tpa: tpa(lite), say: say, now: nowS };
  }

  var api = { board: board, blitz: blitz, poseidon: poseidon, tpa: tpa, tradingDays: tradingDays, etDay: etDay, usd: usd, ageText: ageText,
    GATES: { bz: BZ_GATE, of: OF_GATE }, FROM: { bz: BZ_FROM, of: OF_FROM } };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.READY = api;
})(typeof window !== 'undefined' ? window : null);
