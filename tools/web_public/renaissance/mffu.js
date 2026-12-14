// MFFU CENTER page (renaissance/mffu.html, PROJECT ASCEND 3.8). Draws hqcore.js fleetMffu() / mffuView(); text only, no storage, GET only.
// window.HQ = the test hook: { ready(), ctx, key, show(key) }.
(function () {
  'use strict';
  const U = window.HQ_UI, H = window.HQ_CORE, el = U.el, $ = U.$;
  const S = { ctx: null, key: 'fleet', done: false };
  const card = (col, id) => { const s = el('section', 'card blk rise'); if (id) s.id = id; col.appendChild(s); return s; };
  const okI = (ok) => el('span', 'ok-i' + (ok === true ? '' : ok === false ? ' no' : ok === 'warn' ? ' wn' : ' unk'), ok === true ? '✓' : ok === false || ok === 'warn' ? '!' : '?');
  const stageWord = (a) => (a.stage === 'funded' ? 'Sim funded' : 'Evaluation');
  const goalWord = (a) => (a.stage === 'funded' ? 'to the first payout' : 'to pass');

  function prog(box, frac, label, cls) {
    const b = el('div', 'prog' + (cls ? ' ' + cls : '')); b.setAttribute('role', 'img'); b.setAttribute('aria-label', label);
    const i = el('i'); i.style.width = Math.round(Math.max(0, Math.min(1, frac || 0)) * 100) + '%'; b.appendChild(i); box.appendChild(b); return b;
  }
  function mffuBal(a) { return a.stage === 'funded' ? H.usd(a.profit) : a.balance ? H.usd(a.balance.v) : '-'; }


  // payout thermometer (owner 2026-12-13 picked "Payouts 1, Thermometer" from the previews): a funded Builder's sim profit as a
  // glowing tube, the first-payout line (MFFU's minimum) and the max-request line drawn on it. Numbers: hqcore FIRST_PAYOUT /
  // MAX_PAYOUT + the PC post's profit; nothing here is cash until MFFU pays.
  function thermo(col, a) {
    const first = H.FIRST_PAYOUT[a.plan], mx = H.MAX_PAYOUT[a.plan];
    if (a.stage !== 'funded' || !first || !mx) return null;
    const p = a.profit, s = card(col, 'thermo-' + a.slug); s.classList.add('thermo-card');
    U.head(s, 'Payout thermometer', U.badge('sim', a.name));
    const known = p != null && isFinite(p);
    const top = el('div', 'th-top');
    const ready = known && p >= mx.at ? 'max' : known && p >= first.at ? 'first' : null;
    top.appendChild(el('div', 'th-k', ready ? 'Ready to ask' : 'To the first payout'));
    top.appendChild(el('div', 'th-big tnum', !known ? '-' : ready === 'max' ? H.usd(mx.ask) : ready === 'first' ? H.usd(first.ask) : H.usd(first.at - p)));
    top.appendChild(el('div', 'th-sub', !known ? 'profit not in the PC post yet' : 'profit now ' + H.usd(p) + ' · ' + (ready ? 'ask MFFU (80% comes to you)' : 'need ' + H.usd(first.at))));
    s.appendChild(top);
    const row = el('div', 'th-row'); const tube = el('div', 'th-tube'); tube.setAttribute('role', 'img');
    const frac = known ? Math.max(0, Math.min(1, p / mx.at)) : 0;
    tube.setAttribute('aria-label', known ? H.usd(p) + ' of ' + H.usd(mx.at) : 'profit unknown');
    const fill = el('i', 'th-fill'); fill.style.height = Math.round(frac * 1000) / 10 + '%'; tube.appendChild(fill); row.appendChild(tube);
    const marks = el('div', 'th-marks');
    const mark = (at, cls, t1, t2) => { const m = el('div', 'th-mark ' + cls); m.style.top = Math.round((1 - at / mx.at) * 1000) / 10 + '%';
      m.appendChild(el('b', '', t1)); m.appendChild(el('span', '', t2)); marks.appendChild(m); };
    mark(mx.at, 'mx', H.usd(mx.at) + ' · ask ' + H.usd(mx.ask), 'the most one request can be');
    mark(first.at, 'fst', H.usd(first.at) + ' · ask ' + H.usd(first.ask), 'the first, at MFFU\'s minimum');
    if (known) { const h = el('div', 'th-here'); h.style.bottom = Math.round(frac * 1000) / 10 + '%'; h.appendChild(el('span', 'dot', '●'));
      h.appendChild(el('span', '', ' you are here · ' + H.usd(p))); marks.appendChild(h); }
    row.appendChild(marks); s.appendChild(row);
    s.appendChild(el('p', 'note', 'Sim profit, not cash: MFFU shows a funded account from $0. ' + H.usd(first.ask) + ' at ' + H.usd(first.at) + ', then up to ' + H.usd(mx.ask) + ' at ' + H.usd(mx.at) + '; you keep 80%.'));
    return s;
  }

  // ---------------------------------------------------------------------------------------------- fleet
  function fleet(ctx) {
    const A = U.clear($('colA')), B = U.clear($('colB')), F = H.fleetMffu(ctx);
    $('mName').textContent = 'MFFU center'; $('mSub').textContent = F.n + ' account' + (F.n === 1 ? '' : 's') + ' · ' + F.evals + ' eval' + (F.evals === 1 ? '' : 's') + ' · ' + F.funded + ' sim funded';
    for (const a of ctx.accounts) thermo(A, a);
    const s1 = card(A); U.head(s1, 'Fleet', U.badge('sim', 'sim / eval'));
    if (!F.n) { s1.appendChild(el('p', 'empty2', ctx.feed.state === 'none' ? 'No PC report reached this phone, so no account numbers. The rules and fees below still hold.' : 'The PC post lists no account.')); }
    const t = el('div', 'tiles');
    U.tile(t, 'Open sim profit', F.sim == null ? '-' : H.usd(F.sim, true), F.sim > 0 ? 'pos' : F.sim < 0 ? 'neg' : '', 'not money until paid out');
    U.tile(t, 'Cushion, all accounts', F.room == null ? '-' : (F.roomAllPc ? '' : '≈ ') + H.usd(F.room), '', 'room above the floors');
    U.tile(t, 'Fees paid', F.fees ? H.usd(F.fees.paid, false, true) : '-', '', F.fees ? (F.fees.drafts ? F.fees.drafts + ' more (' + H.usd(F.fees.draft, false, true) + ') wait for your yes' : 'all confirmed') : 'money file not loaded');
    U.tile(t, 'Payouts received', F.payouts ? H.usd(F.payouts.total) : '-', F.payouts && F.payouts.total > 0 ? 'gold' : '', F.payouts ? F.payouts.n + ' so far (real cash)' : 'money file not loaded');
    s1.appendChild(t);
    s1.appendChild(el('p', 'src', ctx.feed.text + (ctx.ages.money != null ? ' · money file ' + H.ago(ctx.ages.money) : '') + ' · funded slots ' + F.limit.funded + ' of ' + F.limit.max + ' (MFFU limit)'));

    const s2 = card(A); U.head(s2, 'Accounts');
    const list = el('div', 'rows');
    for (const a of ctx.accounts) {
      const r = el('a', 'acc card-link'); r.href = '?a=' + a.slug; r.addEventListener('click', (e) => { e.preventDefault(); show(a.slug); scrollTo(0, 0); });
      const top = el('div', 'top'); top.appendChild(el('span', 'nm', a.name)); top.appendChild(U.badge(a.stage === 'funded' ? 'fund' : 'sim', stageWord(a)));
      top.appendChild(el('b', 'tnum', mffuBal(a))); r.appendChild(top);
      prog(r, a.progress, Math.round((a.progress || 0) * 100) + '% ' + goalWord(a));
      const m = el('div', 'meta');
      m.appendChild(el('span', '', a.toGo == null ? 'progress unknown' : a.toGo > 0 ? H.usd(a.toGo) + ' ' + goalWord(a) : (a.stage === 'funded' ? 'at the payout line' : 'target reached')));
      m.appendChild(el('span', '', a.room == null ? 'cushion unknown' : (a.roomSrc === 'closes' ? '≈ ' : '') + H.usd(a.room) + ' cushion'));
      r.appendChild(m); list.appendChild(r);
    }
    if (!ctx.accounts.length) list.appendChild(el('p', 'empty2', 'Accounts appear when the PC reports.'));
    s2.appendChild(list);

    exposureCard(B, ctx, F.exposure);
    clocksCard(B, ctx, F.clocks, 'Keep-alive clocks (7 days)');
    const s5 = card(B); U.head(s5, 'Rule history', U.badge('real', 'checked ' + H.dayText(H.RULES_CHECKED)));
    timeline(s5, H.RULE_HISTORY.slice().reverse());
    s5.appendChild(el('p', 'note', 'Source: docs/ACCOUNT_RULES.md and research/lit/mffu_rules.json (MFFU\'s help center, each value with its link). The PC re-reads 46 rules every weekday and pushes one alert if MFFU changes one.'));
  }

  function exposureCard(col, ctx, X) {
    const s = card(col); U.head(s, 'Correlated exposure');
    s.appendChild(el('p', 'note', 'Every account trades NQ (MNQ micros) and one signal is often copied to several accounts: a bad day hits them together.'));
    const t = el('div', 'tiles');
    U.tile(t, 'Open now', !X.known ? 'unknown' : X.openN ? (X.long ? X.long + ' long' : '') + (X.long && X.short ? ' · ' : '') + (X.short ? X.short + ' short' : '') : 'all flat', '', X.known ? X.openN + ' of ' + X.accounts + ' accounts in a trade' : 'NinjaTrader rows not in the post');
    U.tile(t, 'Shared signals', X.signals ? X.shared + ' of ' + X.signals : '-', '', X.maxAccts ? 'up to ' + X.maxAccts + ' accounts at once' : '');
    s.appendChild(t);
    if (X.worst) s.appendChild(el('p', 'note', 'Worst shared signal: ' + H.dayText(H.etDate(X.worst.t), true) + ' ' + X.worst.side.toLowerCase() + ' on ' + X.worst.n + ' accounts, ' + H.usd(X.worst.usd, true) + ' together (sim).'));
    const r = el('div', 'rows');
    for (const g of X.recent) {
      const w = el('div', 'rw'); const d = el('span', 'sd' + (g.side === 'SHORT' ? ' dn' : ''), g.side === 'SHORT' ? '↓' : '↑'); d.setAttribute('aria-hidden', 'true'); w.appendChild(d);
      const tx = el('div', 'tx'); tx.appendChild(el('b', '', H.when(g.t, ctx.now) + ' · ' + g.n + ' account' + (g.n === 1 ? '' : 's'))); tx.appendChild(el('span', '', g.names.join(', '))); w.appendChild(tx);
      w.appendChild(el('span', 'amt ' + H.tone(g.usd), H.usd(g.usd, true))); r.appendChild(w);
    }
    if (X.recent.length) s.appendChild(r);
  }

  function clocksCard(col, ctx, rows, title) {
    const s = card(col); U.head(s, title, ctx.feed.t ? U.badge('real', 'PC ' + H.ago(ctx.feed.age)) : null);
    if (!rows.length) { s.appendChild(el('p', 'empty2', ctx.feed.state === 'none' ? 'Unknown without the PC report.' : 'No clock in the PC post.')); return; }
    const r = el('div', 'rows');
    for (const c of rows) {
      const w = el('div', 'rw'); w.appendChild(okI(c.lvl === 'bad' || (!c.on && c.daysLeft <= 2) ? false : c.lvl === 'warn' || c.daysLeft <= 2 ? 'warn' : true));
      const tx = el('div', 'tx'); tx.appendChild(el('b', '', c.name));
      tx.appendChild(el('span', '', 'Last fill ' + (c.last ? H.dayText(c.last, true) : 'none') + ' · MFFU\'s last day ' + H.dayText(c.hard, true) + (c.act ? ' · keep-alive ' + (c.on ? 'on: 1 micro ' + H.dayText(c.act, true) + ' 3:30 PM if still quiet' : 'OFF') : '')));
      w.appendChild(tx); w.appendChild(el('span', 'amt ' + (c.daysLeft <= 1 ? 'neg' : ''), c.daysLeft <= 0 ? 'today' : c.daysLeft + ' d'));
      r.appendChild(w);
    }
    s.appendChild(r);
    s.appendChild(el('p', 'note', 'MFFU closes an account after 7 calendar days with no trade (a funded one forfeits its sim profit). A bot trade resets the clock.'));
  }

  function timeline(box, items) {
    const t = el('div', 'timeline');
    for (const x of items) { const d = el('div'); d.appendChild(el('b', '', H.dayText(x.day, true))); d.appendChild(el('span', '', x.what)); t.appendChild(d); }
    box.appendChild(t);
  }

  // ---------------------------------------------------------------------------------------------- one account
  function rulesRows(a) {
    const R = a.rules, rows = [
      ['Start / target', H.usd(R.start) + (a.stage === 'funded' ? ' (MFFU shows $0) · no target' : ' → ' + H.usd(R.start + R.target) + ' (+' + H.usd(R.target) + ')')],
      ['Max loss', H.usd(R.mll) + ' end-of-day trailing, stops at start + ' + H.usd(R.lock) + '; open losses count during the day'],
      ['Daily loss', R.dll ? H.usd(R.dll) + (R.dll_soft ? ' soft: paused for the day, not a fail' : '') : 'none'],
      ['Size', 'max ' + R.max_micros + ' micros'],
      ['Consistency', a.stage === 'funded' ? (R.cons_funded ? 'best day at most ' + H.pct(R.cons_funded) + ' of the cycle profit' : 'none') : (R.cons_eval ? 'best day at most ' + H.pct(R.cons_eval) + ' of the profit' : 'none in the evaluation')],
      ['Minimum days', a.stage === 'funded' ? (R.cycle_days ? R.cycle_days + ' traded days a payout cycle' : 'not stated: check MFFU') : R.min_days + ' trading day' + (R.min_days === 1 ? '' : 's')],
      ['Payouts', R.family === 'rapid' ? 'daily, ' + H.usd(R.pay_min) + ' minimum, no maximum, above the ' + H.usd(R.buffer) + ' buffer' : H.usd(R.pay_min) + '-' + H.usd(R.pay_max) + ' a request, above the ' + H.usd(R.buffer) + ' buffer'],
      ['Split / count', Math.round(R.split * 100) + '% to you · ' + (R.max_payouts ? R.max_payouts + ' sim payouts, then live' : 'payout count: check MFFU')],
      ['News', a.stage === 'funded' && !R.news_funded ? 'flat, no orders 2 min before to 2 min after Tier-1 news' : 'allowed'],
      ['Inactivity', '7 calendar days with no trade = can be closed'],
      ['Price you paid', H.usd(R.price, false, true) + ' one-time (your price; see the fees below for this account)'],
    ];
    return rows;
  }
  function account(ctx, slug) {
    const A = U.clear($('colA')), B = U.clear($('colB')), v = H.mffuView(slug, ctx);
    if (!v) { S.key = 'fleet'; fleet(ctx); return; }
    const a = v.account, R = a.rules;
    $('mName').textContent = a.name; $('mSub').textContent = R.label + ' · ' + stageWord(a) + (a.bot === 'lit' ? ' · Zlarior (LIT)' : a.bot === 'atlas' ? ' · ATLAS' : ' · LIT + ATLAS lanes');

    thermo(A, a);
    const s1 = card(A); U.head(s1, 'Progress', U.badge('sim', a.stage === 'funded' ? 'sim funded' : 'eval'));
    const big = el('div', 'tiles');
    U.tile(big, a.stage === 'funded' ? 'MFFU balance' : 'Balance', mffuBal(a), a.stage === 'funded' && a.profit != null ? H.tone(a.profit) : '', a.balance ? (a.stage === 'funded' ? 'counts from $0 · ' : '') + a.balance.src : 'not in the PC post');
    U.tile(big, a.stage === 'funded' ? 'To the first payout' : 'To pass', a.toGo == null ? '-' : H.usd(a.toGo), 'gold', a.goal ? 'line ' + H.usd(a.goal) + (a.stage === 'funded' ? ' profit' : ' profit target') : '');
    s1.appendChild(big);
    prog(s1, a.progress, Math.round((a.progress || 0) * 100) + '% ' + goalWord(a));
    const roomFrac = a.room != null ? a.room / R.mll : null;
    U.kv(s1, [
      ['Profit so far', a.profit == null ? '-' : H.usd(a.profit, true), H.tone(a.profit)],
      ['Drawdown limit', H.usd(R.mll) + ' trailing (end of day)'],
      ['Floor', a.floor == null ? 'not in the PC post: check MFFU' : (a.roomSrc === 'closes' ? 'about ' : '') + H.usd(R.start + a.floor) + (a.stage === 'funded' ? ' (MFFU: ' + H.usd(a.floor, true) + ')' : '') + (a.locked ? ' · locked' : '')],
      ['Cushion left', a.room == null ? 'unknown: check MFFU' : (a.roomSrc === 'closes' ? 'about ' : '') + H.usd(a.room), a.room != null && a.room < 300 ? 'warn' : ''],
      ['Daily loss limit', a.dll ? H.usd(a.dll.v) + (a.dll.used != null ? ' · used ' + H.usd(a.dll.used) + ' today' : '') : 'none'],
      ['Today', a.today == null ? 'not in the PC post' : H.usd(a.today, true) + ' (' + a.todaySrc + ')', H.tone(a.today)],
      ['Trading days', a.stats.td + (a.stats.sd ? ' since ' + H.dayText(a.stats.sd) : '')],
      ['Best / worst day', (a.stats.bd ? H.usd(a.stats.bd.v, true) + ' ' + H.dayText(a.stats.bd.day) : '-') + ' / ' + (a.stats.wd ? H.usd(a.stats.wd.v, true) + ' ' + H.dayText(a.stats.wd.day) : '-')],
    ]);
    if (roomFrac != null) { prog(s1, roomFrac, 'Cushion ' + Math.round(roomFrac * 100) + '% of the drawdown limit', 'room'); s1.appendChild(el('p', 'note', 'Cushion bar: ' + Math.round(roomFrac * 100) + '% of the ' + H.usd(R.mll) + ' drawdown limit left (red = near the floor).')); }
    s1.appendChild(el('p', 'src', (a.roomSrc === 'pc' ? 'Floor and cushion from the bot\'s own card' : a.roomSrc === 'closes' ? '"About": read from the PC\'s last ' + a.stats.eq.length + ' end-of-day closes; an older higher close would lift the floor, so MFFU\'s cushion can be smaller' : '') + ' · ' + ctx.feed.text));

    const s2 = card(A); U.head(s2, 'Payout', U.badge(v.payout.ok ? 'real' : 'sim', v.payout.kind === 'funded' ? (v.payout.ok ? 'eligible' : 'not yet') : 'eval first'));
    s2.appendChild(el('p', 't-body', v.payout.text));
    const r = el('div', 'rows');
    for (const n of v.payout.need) { const w = el('div', 'rw'); w.appendChild(okI(n.ok)); const tx = el('div', 'tx'); tx.appendChild(el('b', '', n.k)); tx.appendChild(el('span', '', n.v)); w.appendChild(tx); r.appendChild(w); }
    s2.appendChild(r);
    if (v.payout.kind === 'funded') {
      U.kv(s2, [['Payouts taken', v.payout.taken + (v.payout.left != null ? ' · ' + v.payout.left + ' sim payouts left' : '')], ['Split', Math.round(v.payout.split * 100) + '% to you']]);
      if (v.payout.plan) s2.appendChild(el('p', 'note', v.payout.plan));
    } else s2.appendChild(el('p', 'note', 'Payouts start once this evaluation passes and the account is sim funded (' + (R.family === 'rapid' ? 'daily, ' + H.usd(R.pay_min) + ' minimum, 90% to you' : H.usd(R.pay_min) + '-' + H.usd(R.pay_max) + ', 80% to you') + ').'));

    const s3 = card(A); U.head(s3, 'Risk simulation', U.badge('est', 'estimate'));
    const M = v.mc;
    if (!M.ok) s3.appendChild(el('p', 'empty2', 'No simulation: ' + M.why + '.'));
    else {
      const sb = el('div', 'stackbar'); sb.setAttribute('role', 'img'); sb.setAttribute('aria-label', 'ESTIMATE: ' + H.pct(M.pass) + ' reach the line, ' + H.pct(M.fail) + ' hit the floor first, ' + H.pct(M.open) + ' still going after ' + M.days + ' trading days');
      for (const [c, f] of [['p', M.pass], ['f', M.fail], ['o', M.open]]) { const i = el('i', c); i.style.width = (f * 100).toFixed(1) + '%'; sb.appendChild(i); }
      s3.appendChild(sb);
      const lg = el('div', 'legend');
      for (const [c, txt] of [['#77db89', 'reach ' + (a.stage === 'funded' ? 'the payout line' : 'the target') + ' ' + H.pct(M.pass)], ['#E5675F', 'hit the floor first ' + H.pct(M.fail)], ['#5b5076', 'still going ' + H.pct(M.open)]]) {
        const sp = el('span'); const i = el('i'); i.style.background = c; sp.appendChild(i); sp.appendChild(document.createTextNode(txt)); lg.appendChild(sp);
      }
      s3.appendChild(lg);
      const t = el('div', 'tiles');
      U.tile(t, 'Days to ' + (a.stage === 'funded' ? 'qualify' : 'pass') + ' (median)', M.median == null ? 'over ' + M.days + ' days' : M.median + ' days', 'gold', M.p25 != null ? 'trading days; half of runs ' + M.p25 + '-' + M.p75 : 'trading days');
      U.tile(t, 'Risk a trade', H.usd(M.risk), '', M.inputs.riskSrc);
      s3.appendChild(t);
      s3.appendChild(el('p', 'note', 'ESTIMATE, not a promise: ' + M.n.toLocaleString('en-US') + ' runs of ' + M.days + ' trading days, each trade drawn from ' + M.inputs.src + ' at ' + H.usd(M.risk) + ' a trade, about ' + Math.round(M.perDay * 100) + ' trades every 100 days; the floor trails each day\'s close and stops at start + ' + H.usd(R.lock) + '. Not modelled: open losses inside a day, ' + (a.stage === 'funded' ? 'the 50% best-day rule, ' : R.cons_eval ? 'the 30% best-day rule, ' : '') + 'live slippage beyond the backtest\'s costs.'));
    }

    const s4 = card(B); U.head(s4, 'Fees and payouts', U.badge('real', 'real money'));
    const fr = el('div', 'rows');
    if (!v.fees.has) fr.appendChild(el('p', 'empty2', 'The money file (money/truth.json) did not load.'));
    for (const f of v.fees.items || []) { const w = el('div', 'rw'); w.appendChild(okI(f.state === 'paid' ? true : null)); const tx = el('div', 'tx'); tx.appendChild(el('b', '', f.what)); tx.appendChild(el('span', '', H.dayText(f.day, true) + (f.state === 'draft' ? ' · draft: waiting for your yes, not counted' : ' · paid'))); w.appendChild(tx); w.appendChild(el('span', 'amt', H.usd(f.usd, false, true))); fr.appendChild(w); }
    if (v.fees.has && !(v.fees.items || []).length) fr.appendChild(el('p', 'empty2', 'No purchase recorded for this account in the money file.'));
    s4.appendChild(fr);
    if (v.paid.has) {
      if (v.paid.items.length) { const pr = el('div', 'rows'); for (const p of v.paid.items) { const w = el('div', 'rw'); w.appendChild(okI(true)); const tx = el('div', 'tx'); tx.appendChild(el('b', '', 'Payout received')); tx.appendChild(el('span', '', H.dayText(p.day, true) + (p.note ? ' · ' + p.note : ''))); w.appendChild(tx); w.appendChild(el('span', 'amt pos', H.usd(p.usd))); pr.appendChild(w); } s4.appendChild(pr); }
      else s4.appendChild(el('p', 'note', 'Payouts received: none yet (research/business/payouts.csv has no row for this account).'));
    }
    const lk = el('a', 'btn-s', 'Ledger'); lk.href = '../ledger/'; s4.appendChild(lk);

    clocksCard(B, ctx, v.clock ? [v.clock] : [], 'Keep-alive clock (7 days)');

    const s6 = card(B); U.head(s6, 'Account history');
    if (v.history.length) timeline(s6, v.history); else s6.appendChild(el('p', 'empty2', 'No dates published for this account yet.'));
    const d = el('details', 'more'); d.appendChild(el('summary', '', 'Rule history (all MFFU accounts)')); timeline(d, H.RULE_HISTORY.slice().reverse()); s6.appendChild(d);

    const s7 = card(B); U.head(s7, R.label + ' rules', U.badge('real', 'checked ' + H.dayText(H.RULES_CHECKED)));
    U.kv(s7, rulesRows(a));
    s7.appendChild(el('p', 'note', 'From docs/ACCOUNT_RULES.md (MFFU\'s help center). Anything not listed there: check MFFU.'));

    const s8 = card(B); U.head(s8, 'Recent trades', U.badge('sim', 'sim'));
    if (!v.trades.length) s8.appendChild(el('p', 'empty2', 'No trade on record for this account yet.'));
    const tr = el('div', 'rows');
    for (const t of v.trades.slice(0, 6)) {
      const w = el('div', 'rw'); const sd = el('span', 'sd' + (t.side === 'SHORT' ? ' dn' : ''), t.side === 'SHORT' ? '↓' : '↑'); sd.setAttribute('aria-hidden', 'true'); w.appendChild(sd);
      const tx = el('div', 'tx'); tx.appendChild(el('b', '', t.side.toLowerCase() + (t.qty ? ' ' + t.qty : '') + ' · ' + (t.kind || '').toLowerCase())); tx.appendChild(el('span', '', H.when(t.xt || t.t, ctx.now) + ' · ' + t.why)); w.appendChild(tx);
      w.appendChild(el('span', 'amt ' + H.tone(t.usd), t.open ? 'open' : H.usd(t.usd, true))); tr.appendChild(w);
    }
    s8.appendChild(tr);
    const bl = el('a', 'btn-s', 'Its bot in Bots HQ'); bl.href = 'bots.html' + (a.bot === 'lit' ? '' : '?b=' + a.bot); s8.appendChild(bl);
  }

  function show(key) {
    if (!S.ctx) return;
    const ctx = S.ctx, have = ctx.accounts.map((a) => a.slug);
    S.key = have.indexOf(key) >= 0 ? key : 'fleet';
    U.setQuery('a', S.key === 'fleet' ? null : S.key);
    U.tabs($('mTabs'), [{ key: 'fleet', label: 'Fleet' }].concat(ctx.accounts.map((a) => ({ key: a.slug, label: a.name.replace(/ funded$/, ''), tone: a.clock && a.clock.lvl === 'bad' ? 'bad' : a.room != null && a.room < 300 ? 'warn' : a.position ? 'trade' : 'wait' }))), S.key, show);
    if (S.key === 'fleet') fleet(ctx); else account(ctx, S.key);
    document.title = (S.key === 'fleet' ? 'MFFU center' : (ctx.accounts.find((a) => a.slug === S.key) || {}).name + ' · MFFU') + ' · NQ';
  }
  async function run() {
    try {
      const raw = await U.load(['trades', 'money', 'news']);
      S.ctx = H.context(raw, Date.now() / 1000);
      U.fresh(S.ctx.feed);
      show(S.key);
    } catch (e) { const A = U.clear($('colA')); A.appendChild(el('p', 'empty2', 'Could not draw this page: ' + String(e && e.message || e).slice(0, 120))); }
    S.done = true;
  }
  S.key = U.query('a') || 'fleet';
  window.HQ = { ready: () => S.done, get ctx() { return S.ctx; }, get key() { return S.key; }, show };
  run();
  setInterval(() => { if (!document.hidden) run(); }, 120000);
})();
