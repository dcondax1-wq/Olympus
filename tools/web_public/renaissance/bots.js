// BOTS HQ page (renaissance/bots.html, PROJECT ASCEND 3.7). Draws hqcore.js botView(); text only, no storage, GET only.
// window.HQ = the test hook: { ready(), ctx, key, show(key) }.
(function () {
  'use strict';
  const U = window.HQ_UI, H = window.HQ_CORE, el = U.el, $ = U.$;
  const S = { ctx: null, key: 'lit', done: false };
  const KEYS = ['lit', 'atlas', 'rapid'];
  const side = (s) => { const d = el('span', 'sd' + (s === 'SHORT' ? ' dn' : ''), s === 'SHORT' ? '↓' : '↑'); d.setAttribute('aria-hidden', 'true'); return d; };
  const ageBadge = (sec, label) => U.badge(sec != null && sec > 36 * 3600 ? 'old' : 'real', (label || 'built') + ' ' + H.ago(sec));

  function status(v, ctx) {
    const box = U.clear($('bStatus'));
    U.head(box, 'Status and position').firstChild.id = 'hSt';
    const acc = v.accounts.map((a) => a.name).join(', ') || 'none reported';
    const pos = !v.posKnown ? 'Unknown (NinjaTrader rows not in the PC post)' : v.position.length ? v.position.map((p) => p.name + ': ' + p.side.toLowerCase() + ' ' + p.qty + (p.open != null ? ' (' + H.usd(p.open, true) + ')' : '')).join(' · ') : 'Flat on ' + (v.accounts.length === 1 ? 'its account' : 'all ' + v.accounts.length + ' accounts');
    const last = v.last ? H.when(v.last.xt || v.last.t, ctx.now) + ' · ' + (H.ACCOUNTS[v.last.slug] || {}).name + ' · ' + H.usd(v.last.usd, true) : 'none yet';
    U.kv(box, [
      ['Live status', ctx.feed.state === 'none' ? 'No PC report' : (ctx.feed.label || ctx.feed.code || 'reported') + ' · ' + H.ago(ctx.feed.age), ctx.feed.down ? 'neg' : ''],
      ['Strategy', v.method],
      ['Accounts', acc],
      ['Position', pos],
      ['Last trade', last, v.last ? H.tone(v.last.usd) : ''],
      ['Last signal', v.status.lastSignal || 'Not published for this bot'],
      ['Next window', v.status.win ? v.status.win.text + (v.status.win.src ? ' (' + v.status.win.src + ')' : '') : 'Not published'],
    ]);
    const chips = el('div', 'chips');
    for (const a of v.accounts) {
      const ok = a.armed && a.armed.on && a.armed.armed, c = el('span', 'chip ' + (a.armed ? (ok ? 'ok' : 'warn') : ''));
      c.appendChild(el('i')); c.appendChild(el('span', '', a.name + (a.armed ? (ok ? ' · armed' : a.armed.on ? ' · on, not armed' : ' · off') : ' · armed unknown'))); chips.appendChild(c);
    }
    box.appendChild(chips);
    box.appendChild(el('p', 'note', v.strategy));
  }

  function risk(v, ctx) {
    const box = U.clear($('bRisk'));
    const h = U.head(box, 'Risk and P&L', U.badge('sim', 'sim / eval'));
    h.firstChild.id = 'hRk';
    const t = el('div', 'tiles t3');
    U.tile(t, 'Today', H.usd(v.pnl.day.v, true), H.tone(v.pnl.day.v), v.pnl.day.n + ' closed');
    U.tile(t, 'This week', H.usd(v.pnl.week.v, true), H.tone(v.pnl.week.v), v.pnl.week.n + ' closed');
    U.tile(t, 'This month', H.usd(v.pnl.month.v, true), H.tone(v.pnl.month.v), v.pnl.month.n + ' closed');
    box.appendChild(t);
    const rows = [
      ['Open risk now', !v.posKnown ? 'Unknown' : v.risk.openN ? H.usd(v.risk.open, true) + ' open on ' + v.risk.openN + ' account' + (v.risk.openN === 1 ? '' : 's') : '$0: flat', v.risk.openN ? H.tone(v.risk.open) : ''],
      ['Today (NinjaTrader)', v.risk.today == null ? 'Not in the PC post' : H.usd(v.risk.today, true), H.tone(v.risk.today)],
    ];
    for (const a of v.risk.dll) {
      const cushion = a.room == null ? 'unknown' : (a.roomSrc === 'closes' ? 'about ' : '') + H.usd(a.room);
      rows.push([a.name, 'cushion ' + cushion + (a.dll ? ' · day limit ' + H.usd(a.dll.v) + (a.dll.used != null ? ' (used ' + H.usd(a.dll.used) + ')' : '') : ''), a.room != null && a.room < 300 ? 'warn' : '']);
    }
    U.kv(box, rows);
    box.appendChild(el('p', 'note', 'P&L = closed live trades by trading day (18:00 ET starts the next day). Cushion = how far the account can fall before MFFU\'s trailing floor; "about" = read from the PC\'s published end-of-day closes, MFFU\'s own number can be lower.'));
  }

  function statsBox(v) {
    const box = U.clear($('bStats')), s = v.stats, f = v.freq;
    const h = U.head(box, 'Stats', U.badge('real', s.n ? s.n + ' live trade' + (s.n === 1 ? '' : 's') : 'no trades'));
    h.firstChild.id = 'hSs';
    if (!s.n) { box.appendChild(el('p', 'empty2', 'No closed live trade for this bot yet.')); return; }
    const t = el('div', 'tiles t4');
    U.tile(t, 'Trades a week', f.perWeek == null ? '-' : String(f.perWeek), '', f.signals + ' signals since ' + H.dayText(f.since));
    U.tile(t, 'Win rate', H.pct(s.winRate), '', s.wins + ' won · ' + s.losses + ' lost' + (s.scratch ? ' · ' + s.scratch + ' flat' : ''));
    U.tile(t, 'Profit factor', s.pf == null ? 'no loss yet' : s.pf.toFixed(2), s.pf != null && s.pf >= 1 ? 'pos' : 'neg');
    U.tile(t, 'Expectancy', H.usd(s.exp, true), H.tone(s.exp), 'a trade, net');
    U.tile(t, 'Max drawdown', H.usd(s.maxDD), s.maxDD < 0 ? 'neg' : '', 'closed trades');
    U.tile(t, 'Most losses in a row', String(s.maxLossRun), '', s.lossRun ? 'now ' + s.lossRun : 'none running');
    U.tile(t, 'Average win', H.usd(s.avgWin, true), 'pos');
    U.tile(t, 'Average loss', H.usd(s.avgLoss), 'neg');
    box.appendChild(t);
    const eqv = []; let run = 0;
    v.trades.slice().reverse().filter((x) => !x.open && x.usd != null).forEach((x) => { run += x.usd; eqv.push(run); });
    if (eqv.length > 1) U.spark(box, eqv);
    if (s.n < 10) box.appendChild(el('p', 'note', 'Only ' + s.n + ' live trades: these numbers swing a lot. A signal copied to several accounts is one trade a week but several rows here.'));
    for (const r of v.ref) {
      const p = el('p', 'note');
      p.textContent = 'Backtest ' + r.span + ' (replay, costs in, not money): ' + r.perWeek + ' a week, PF ' + r.pf + ', ' + r.win + '% wins, ' + H.usd(r.perMonth) + ' a month, worst drawdown ' + H.usd(r.dd) + '.';
      box.appendChild(p);
    }
  }

  function execBox(v, ctx) {
    const box = U.clear($('bExec')), E = v.execution;
    U.head(box, 'Execution', E.t ? U.badge('real', 'PC ' + H.ago(ctx.now - E.t)) : null);
    if (E.audit) {
      const a = E.audit;
      U.kv(box, [
        ['Live vs backtest', a.n + ' trade' + (a.n === 1 ? '' : 's') + ' matched, ' + H.dayText(a.from) + ' to ' + H.dayText(a.to)],
        ['Slippage', H.usd(a.slip, true, true) + (a.inTicks != null ? ' · entry ' + a.inTicks + ' ticks' : '') + (a.outTicks != null ? ' · exit ' + a.outTicks + ' ticks' : ''), H.tone(a.slip)],
        ['Median latency', a.latency == null ? 'not measured' : a.latency + ' s'],
        ['Backtest trades missed', a.missed + (a.missedOn ? ' (' + a.missedOn + ' while the PC was on)' : '') + (a.missedUsd != null ? ' · the backtest made ' + H.usd(a.missedUsd, true) + ' on them' : '')],
        ['Extra live trades', String(a.extra) + (a.extra ? ' · ' + H.usd(a.extraUsd, true) : '')],
        ['Fills over the slip alert', String(a.over), a.over ? 'warn' : ''],
      ]);
    } else box.appendChild(el('p', 'empty2', v.key === 'lit' ? 'The PC post has no fill audit right now.' : 'No fill audit is published for this bot (the PC\'s audit compares Zlarior\'s LIT trades with its backtest).'));
    if (E.checks.length) {
      const r = el('div', 'rows');
      for (const c of E.checks) {
        const w = el('div', 'rw'); w.appendChild(el('span', 'ok-i' + (c.flags ? ' no' : ''), c.flags ? '!' : '✓'));
        const tx = el('div', 'tx'); tx.appendChild(el('b', '', 'Fill check ' + H.when(c.t, ctx.now) + ' · ' + c.side.toLowerCase() + ' ' + (c.filled != null ? c.filled : '?') + ' of ' + (c.plan != null ? c.plan : '?')));
        tx.appendChild(el('span', '', (c.flags ? 'Flags: ' + c.flags : 'OK') + (c.inSlip != null ? ' · entry slip ' + c.inSlip + ' ticks' : ''))); w.appendChild(tx); r.appendChild(w);
      }
      box.appendChild(r);
    }
    box.appendChild(el('h2', '', 'Data connection'));
    const r = el('div', 'rows');
    for (const x of v.health) {
      const w = el('div', 'rw'); w.appendChild(el('span', 'ok-i' + (x.ok === true ? '' : x.ok === false ? ' no' : x.ok === 'warn' ? ' wn' : ' unk'), x.ok === true ? '✓' : x.ok === false || x.ok === 'warn' ? '!' : '?'));
      const tx = el('div', 'tx'); tx.appendChild(el('b', '', x.k)); tx.appendChild(el('span', '', x.v)); w.appendChild(tx); r.appendChild(w);
    }
    box.appendChild(r);
  }

  function missedBox(v, ctx) {
    const box = U.clear($('bMissed')), M = v.missed;
    U.head(box, 'Missed trades', M.age != null ? ageBadge(M.age, 'review') : null);
    if (!M.has) { box.appendChild(el('p', 'empty2', 'The week review (nq/week_review.json) is not published right now.')); return; }
    box.appendChild(el('p', 'note', 'Week ' + M.label + ': live against its backtest twin on the same bars.'));
    if (M.verdicts.length) U.kv(box, M.verdicts.map((x) => [x.acct, x.v, /missed/.test(x.v) && !/ 0 missed/.test(x.v) ? 'warn' : '']));
    else box.appendChild(el('p', 'empty2', 'The review has no twin rows for this bot\'s accounts.'));
    if (M.rows.length) {
      const r = el('div', 'rows');
      for (const x of M.rows.slice(0, 6)) {
        const w = el('div', 'rw'); w.appendChild(side(x.side));
        const tx = el('div', 'tx'); tx.appendChild(el('b', '', x.acct + ' · ' + H.dayText(x.day, true) + ' ' + (x.hm || ''))); tx.appendChild(el('span', '', x.text)); w.appendChild(tx);
        w.appendChild(el('span', 'amt ' + H.tone(x.twinUsd), H.usd(x.twinUsd, true))); r.appendChild(w);
      }
      box.appendChild(r);
      box.appendChild(el('p', 'note', 'Missed = the twin traded and live did not: ' + H.usd(M.missedUsd, true) + ' at the twin\'s size (not money).'));
    }
    if (M.rejected && M.rejected.n) {
      box.appendChild(el('p', 'note', M.rejected.n + ' setups the bot looked at and passed on: ' + M.rejected.why.slice(0, 4).map((x) => x.why + ' ' + x.n).join(', ') + '.'));
    }
    const a = el('a', 'btn-s', 'Week review'); a.href = '../nq/week.html'; box.appendChild(a);
  }

  function tradesBox(v, ctx) {
    const box = U.clear($('bTrades'));
    U.head(box, 'Trades', U.badge('sim', 'live · sim'));
    const up = ctx.ages.trades || {};
    if (!v.trades.length) { box.appendChild(el('p', 'empty2', 'No live trade on record for this bot yet.')); return; }
    const r = el('div', 'rows');
    for (const t of v.trades.slice(0, 12)) {
      const w = el('div', 'rw'); w.appendChild(side(t.side));
      const tx = el('div', 'tx'); const nm = (H.ACCOUNTS[t.slug] || {}).name || '';
      tx.appendChild(el('b', '', nm + ' · ' + t.side.toLowerCase() + (t.qty ? ' ' + t.qty : '') + (t.member ? ' · ' + t.member : '')));
      tx.appendChild(el('span', '', H.when(t.xt || t.t, ctx.now) + ' · ' + t.why));
      w.appendChild(tx);
      w.appendChild(el('span', 'amt ' + H.tone(t.usd), t.open ? 'open' : H.usd(t.usd, true)));
      if (v.replayDays.has(t.day)) { const a = el('a', 'btn-s', 'Replay'); a.href = '../nq/replay.html?day=' + t.day; a.setAttribute('aria-label', 'Replay ' + t.day); w.appendChild(a); }
      r.appendChild(w);
    }
    box.appendChild(r);
    box.appendChild(el('p', 'note', 'History file to ' + (up.live_lit ? H.dayText(up.live_lit) : '?') + ', newer trades from the PC post. Replay = the day played back on the NQ chart (built days only).'));
    const a = el('a', 'btn-s', 'Every trade (Journal)'); a.href = '../journal/'; box.appendChild(a);
  }

  function show(key) {
    if (!S.ctx) return;
    S.key = KEYS.indexOf(key) >= 0 ? key : 'lit';
    U.setQuery('b', S.key === 'lit' ? null : S.key);
    const ctx = S.ctx, v = H.botView(S.key, ctx), fleet = H.fleetBots(ctx);
    U.tabs($('bTabs'), fleet.map((b) => ({ key: b.key, label: b.name, tone: b.why.tone })), S.key, show);
    $('bName').textContent = v.name; $('bMethod').textContent = v.method + ' · ' + (v.accounts.length ? v.accounts.length + ' account' + (v.accounts.length === 1 ? '' : 's') : 'no account reported');
    $('core').className = 'core3d ' + S.key;
    const w = $('why'); w.className = 'why rise t-' + v.why.tone;
    $('whyH').textContent = v.why.head; $('whyS').textContent = v.why.sub; $('whySrc').textContent = 'From: ' + v.why.src;
    status(v, ctx); risk(v, ctx); statsBox(v); execBox(v, ctx); missedBox(v, ctx); tradesBox(v, ctx);
    document.title = v.name + ' · Bots HQ';
  }

  async function run() {
    try {
      const raw = await U.load(['trades', 'review', 'news', 'replay']);
      S.ctx = H.context(raw, Date.now() / 1000);
      U.fresh(S.ctx.feed);
      show(S.key);
    } catch (e) { $('whyH').textContent = 'Could not draw this page'; $('whyS').textContent = String(e && e.message || e).slice(0, 120); }
    S.done = true;
  }
  S.key = U.query('b') || 'lit';
  window.HQ = { ready: () => S.done, get ctx() { return S.ctx; }, get key() { return S.key; }, show };
  run();
  setInterval(() => { if (!document.hidden) run(); }, 120000);
})();
