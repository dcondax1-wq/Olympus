// MFFU CENTER page (renaissance/mffu.html, PROJECT ASCEND 3.8). Draws hqcore.js fleetMffu() / mffuView(); text only, no storage, GET only.
// window.HQ = the test hook: { ready(), ctx, key, show(key) }.
(function () {
  'use strict';
  const U = window.HQ_UI, H = window.HQ_CORE, el = U.el, $ = U.$;
  const S = { ctx: null, key: 'fleet', done: false, open: {} };
  const card = (col, id) => { const s = el('section', 'card blk rise'); if (id) s.id = id; col.appendChild(s); return s; };
  /** a folded card: its title (and one plain line) always there, the rest one tap away (t-accounts 12-25) */
  const fold = (col, title, sub, badge) => {
    const s = el('details', 'card blk rise fold'), h = el('summary'), t = el('div', 'fold-t'); t.appendChild(el('h2', '', title)); if (sub) t.appendChild(el('p', '', sub));
    h.appendChild(t); if (badge) h.appendChild(badge); s.appendChild(h); s.dataset.k = title; if (S.open[title]) s.open = true;
    s.addEventListener('toggle', () => { S.open[title] = s.open; }); col.appendChild(s); return s;
  };
  const G = window.ACCT_GAUGE;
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
  // PAYOUT THERMOMETER v2 (owner 12-13 night: "we should make the thermometer really high quality"): an SVG glass thermometer (bulb,
  // shine, a $ scale), the liquid rises to the profit with a lit surface and a few bubbles, milestone tags that never overlap, the big
  // number counts up. Sim profit only (MFFU shows a funded account from $0). Reduced motion: drawn at rest, no rise, no bubbles.
  const SVGNS = 'http://www.w3.org/2000/svg';
  const sv = (tag, at) => { const e = document.createElementNS(SVGNS, tag); for (const k in at) e.setAttribute(k, at[k]); return e; };
  const still = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
  const TH = { H: 340, top: 28, zero: 268 };                          // the scale: y of the most one request can be, y of $0
  function thermo(col, a) {
    const first = H.FIRST_PAYOUT[a.plan], mx = H.MAX_PAYOUT[a.plan];
    if (a.stage !== 'funded' || !first || !mx) return null;
    const p = a.profit, known = p != null && isFinite(p), s = card(col, 'thermo-' + a.slug); s.classList.add('thermo-card');
    U.head(s, 'Payout thermometer', U.badge('sim', a.name));
    const ready = known && p >= mx.at ? 'max' : known && p >= first.at ? 'first' : null;
    const bigV = !known ? null : ready === 'max' ? mx.ask : ready === 'first' ? first.ask : first.at - p;
    const top = el('div', 'th-top' + (ready ? ' ready' : ''));
    top.appendChild(el('div', 'th-k', ready ? 'Ready to ask MFFU' : 'To the first payout'));
    const big = el('div', 'th-big tnum', bigV == null ? '-' : H.usd(bigV)); top.appendChild(big);
    top.appendChild(el('div', 'th-sub', !known ? 'profit not in the last PC report' : 'profit now ' + H.usd(p) + ' · ' + (ready ? 'ask now: you keep 80% (' + H.usd((ready === 'max' ? mx.ask : first.ask) * 0.8) + ')' : 'the line is ' + H.usd(first.at))));
    s.appendChild(top);

    const y = (v) => TH.zero - Math.max(0, Math.min(1, v / mx.at)) * (TH.zero - TH.top);
    const lvl = known ? y(Math.max(0, p)) : TH.zero;
    const row = el('div', 'th-row'), uid = 'th' + a.slug.replace(/\W/g, '');
    const g = sv('svg', { viewBox: '0 0 100 ' + TH.H, width: 100, height: TH.H, class: 'th-svg', role: 'img',
      'aria-label': known ? 'Sim profit ' + H.usd(p) + '; first payout at ' + H.usd(first.at) + ', the most one request can be at ' + H.usd(mx.at) : 'profit unknown' });
    const defs = sv('defs', {});
    const lg = (id, x2, y2, stops) => { const l = sv('linearGradient', { id: uid + id, x1: 0, y1: 0, x2, y2 }); for (const [o, c, op] of stops) l.appendChild(sv('stop', { offset: o, 'stop-color': c, 'stop-opacity': op == null ? 1 : op })); defs.appendChild(l); };
    lg('liq', 0, 1, [[0, '#9ad7ff'], [0.18, '#4baff1'], [0.6, '#8a8d90'], [1, '#5f6265']]);
    lg('glass', 1, 0, [[0, '#ffffff', 0.10], [0.35, '#ffffff', 0.02], [0.7, '#ffffff', 0.0], [1, '#ffffff', 0.06]]);
    lg('shine', 1, 0, [[0, '#ffffff', 0], [0.5, '#ffffff', 0.55], [1, '#ffffff', 0]]);
    const rg = sv('radialGradient', { id: uid + 'bulb', cx: 0.38, cy: 0.35, r: 0.75 });
    for (const [o, c] of [[0, '#d1d4d7'], [0.3, '#84878a'], [0.72, '#5f6265'], [1, '#414447']]) rg.appendChild(sv('stop', { offset: o, 'stop-color': c }));
    defs.appendChild(rg);
    const clip = sv('clipPath', { id: uid + 'clip' });
    clip.appendChild(sv('rect', { x: 42, y: 16, width: 16, height: 270, rx: 8 })); clip.appendChild(sv('circle', { cx: 50, cy: 298, r: 22 }));
    defs.appendChild(clip);
    const blur = sv('filter', { id: uid + 'glow', x: -1, y: -1, width: 3, height: 3 }); blur.appendChild(sv('feGaussianBlur', { stdDeviation: 4 })); defs.appendChild(blur);
    g.appendChild(defs);
    // the scale: a tick every $100 (long every $500, labelled), on the left of the glass
    for (let v = 0; v <= mx.at + 1; v += 100) {
      const yy = y(v), major = v % 500 === 0;
      g.appendChild(sv('line', { x1: major ? 22 : 27, x2: 32, y1: yy, y2: yy, class: major ? 'tk mj' : 'tk' }));
      if (major) { const t = sv('text', { x: 19, y: yy + 3.5, class: 'tl', 'text-anchor': 'end' }); t.textContent = v >= 1000 ? '$' + (v / 1000) + 'k' : '$' + v; g.appendChild(t); }
    }
    // the glass: tube + bulb, a soft violet glow behind it
    g.appendChild(sv('rect', { x: 33, y: 8, width: 34, height: 286, rx: 17, class: 'gl-glow', filter: 'url(#' + uid + 'glow)' }));
    g.appendChild(sv('circle', { cx: 50, cy: 298, r: 31, class: 'gl-glow', filter: 'url(#' + uid + 'glow)' }));
    g.appendChild(sv('rect', { x: 34, y: 8, width: 32, height: 286, rx: 16, class: 'gl' }));
    g.appendChild(sv('circle', { cx: 50, cy: 298, r: 30, class: 'gl' }));
    g.appendChild(sv('rect', { x: 34.6, y: 270, width: 30.8, height: 26, class: 'gl-neck' }));
    // the liquid (clipped to the bore): the bulb is always full, the column rises to the profit
    const liq = sv('g', { 'clip-path': 'url(#' + uid + 'clip)' });
    const col2 = sv('g', { class: 'th-col' });
    col2.appendChild(sv('rect', { x: 40, y: lvl, width: 20, height: 292 - lvl, fill: 'url(#' + uid + 'liq)' }));
    col2.appendChild(sv('ellipse', { cx: 50, cy: lvl, rx: 8, ry: 2.2, class: 'men' }));
    if (known && !still()) for (const [bx, d, dl] of [[46, 3.2, 0], [53, 2.6, 1.1], [49, 2.1, 2.3]]) {
      const bb = sv('circle', { cx: bx, cy: 292, r: d / 2, class: 'bub' }); bb.style.animationDelay = dl + 's'; bb.style.setProperty('--rise', (lvl - 292) + 'px'); col2.appendChild(bb);
    }
    // the bulb over the column's foot (one round body of liquid, no square edge), lit from the top left like the glass
    liq.appendChild(col2); liq.appendChild(sv('circle', { cx: 50, cy: 298, r: 22, fill: 'url(#' + uid + 'bulb)' })); g.appendChild(liq);
    if (known) g.appendChild(sv('ellipse', { cx: 50, cy: lvl, rx: 13, ry: 6, class: 'men-glow', filter: 'url(#' + uid + 'glow)' }));
    // milestone lines across the glass
    for (const [at, cls] of [[mx.at, 'mx'], [first.at, 'fst']]) g.appendChild(sv('line', { x1: 30, x2: 100, y1: y(at), y2: y(at), class: 'ml ' + cls }));
    // the glass highlights (over the liquid): a long shine down the left, a spot on the bulb
    g.appendChild(sv('rect', { x: 34, y: 8, width: 32, height: 286, rx: 16, fill: 'url(#' + uid + 'glass)' }));
    g.appendChild(sv('rect', { x: 38.5, y: 20, width: 3.2, height: 240, rx: 1.6, fill: 'url(#' + uid + 'shine)', opacity: 0.7 }));
    g.appendChild(sv('ellipse', { cx: 40.5, cy: 288, rx: 5, ry: 7, class: 'spot', transform: 'rotate(-30 40.5 288)' }));
    row.appendChild(g);

    // the tags on the right: never overlap (34 px apart), each points at its line
    const tags = el('div', 'th-tags');
    const items = [
      { y: y(mx.at), cls: 'mx', b: H.usd(mx.at) + ' · ask ' + H.usd(mx.ask), t: 'the most one request can be' },
      { y: y(first.at), cls: 'fst', b: H.usd(first.at) + ' · ask ' + H.usd(first.ask), t: 'first payout, MFFU\'s minimum' },
      { y: TH.zero, cls: 'zero', b: '$0', t: 'start (MFFU counts from $0)' },
    ];
    if (known) items.push({ y: lvl, cls: 'you', b: 'You · ' + H.usd(p), t: p < 0 ? 'below $0: room left ' + (a.room != null ? H.usd(a.room) : '-') : Math.round(Math.max(0, p) / first.at * 100) + '% of the way to the first' });
    items.sort((u, v) => u.y - v.y);
    for (const it of items) { it.el = el('div', 'th-tag ' + it.cls); it.el.appendChild(el('b', 'tnum', it.b)); it.el.appendChild(el('span', '', it.t)); tags.appendChild(it.el); }
    row.appendChild(tags); s.appendChild(row);
    // lay the tags out by their real height (a tag is centred on its top): push down past the one above, then up from the
    // bottom if the last one runs off; the dashed connector bends back to the line it names
    const GAP = 6, LIM = TH.H + 8;
    for (const it of items) it.h = it.el.offsetHeight || 46;
    items.forEach((it, i) => { it.ty = i ? Math.max(it.y, items[i - 1].ty + (items[i - 1].h + it.h) / 2 + GAP) : Math.max(it.y, it.h / 2 - 6); });
    for (let i = items.length - 1; i >= 0; i--) { const lim = i === items.length - 1 ? LIM - items[i].h / 2 : items[i + 1].ty - (items[i + 1].h + items[i].h) / 2 - GAP; if (items[i].ty > lim) items[i].ty = lim; }
    for (const it of items) {
      it.el.style.top = Math.round(it.ty) + 'px';
      if (Math.abs(it.ty - it.y) > 2) { it.el.classList.add('bent'); it.el.style.setProperty('--dy', Math.round(it.y - it.ty) + 'px'); }
    }
    if (known) {
      // the bar runs to the NEXT line: $0 -> the first payout, then the first -> the most one request can be
      const pct = ready === 'max' ? 1 : ready === 'first' ? (p - first.at) / (mx.at - first.at) : Math.max(0, Math.min(1, p / first.at));
      const bar = el('div', 'th-path' + (ready ? ' ready' : '')); const fillb = el('i'); fillb.style.width = Math.round(pct * 1000) / 10 + '%'; bar.appendChild(fillb);
      s.appendChild(bar);
      s.appendChild(el('p', 'th-pathl', ready === 'max' ? 'Past both lines: ask MFFU for the most, ' + H.usd(mx.ask) + ' (' + H.usd(mx.ask * 0.8) + ' lands)'
        : ready === 'first' ? 'Past the first line: ask MFFU for ' + H.usd(first.ask) + ' now · ' + H.usd(mx.at - p) + ' more to ' + H.usd(mx.at) + ' (ask ' + H.usd(mx.ask) + ')'
        : Math.round(pct * 100) + '% of the way to ' + H.usd(first.at) + ' · ' + H.usd(first.at - p) + ' to go'));
    }
    s.appendChild(el('p', 'note', 'Sim profit, not cash: MFFU shows a funded account from $0. ' + H.usd(first.ask) + ' at ' + H.usd(first.at) + ', then up to ' + H.usd(mx.ask) + ' at ' + H.usd(mx.at) + '; you keep 80%.'));
    // motion: the liquid rises once and the number counts up (never with reduced motion)
    // ONE TIME ONLY (owner 12-22): once per account per app open (renaissance/once.js), never on the 2-min refresh, a Back or a return
    if (known && !still() && (!window.OlyOnce || (!window.OlyOnce.instant && window.OlyOnce.first('thermo:' + (a.slug || a.name || '')))) ) {
      s.classList.add('th-anim');
      if (bigV != null && bigV > 0) {
        const t0 = performance.now(), D = 1100;
        const step = (now) => { const k = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - k, 3); big.textContent = H.usd(Math.round(bigV * e)); if (k < 1) requestAnimationFrame(step); };
        big.textContent = H.usd(0); requestAnimationFrame(step);
      }
      col2.style.setProperty('--from', (TH.zero + 6 - lvl) + 'px');
    }
    return s;
  }

  // ---------------------------------------------------------------------------------------------- fleet
  function fleet(ctx) {
    const A = U.clear($('colA')), B = U.clear($('colB')), F = H.fleetMffu(ctx);
    $('mName').textContent = 'MFFU center'; $('mSub').textContent = F.n + ' account' + (F.n === 1 ? '' : 's') + ' · ' + F.evals + ' eval' + (F.evals === 1 ? '' : 's') + ' · ' + F.funded + ' sim funded';
    const s0 = card(A, 'gauges'), mv = ctx.accounts.length ? G.mayMove('mffu') : false;
    if (ctx.accounts.length) {
      const L = G.lead(ctx.accounts, ctx.now), ld = el('div', 'ag-lead'); ld.appendChild(el('b', '', L.t)); if (L.s) ld.appendChild(el('span', '', L.s)); s0.appendChild(ld);
      const gl = el('div', 'ag-list');
      ctx.accounts.forEach((a, i) => gl.appendChild(G.card(a, ctx.now, { tag: 'h2', href: '?a=' + a.slug, onOpen: () => { show(a.slug); scrollTo(0, 0); }, move: mv, i })));
      s0.appendChild(gl); s0.appendChild(el('p', 'ag-src', G.source(ctx.accounts, ctx.feed)));
    } else s0.appendChild(el('p', 'empty2', 'Accounts appear when the PC reports.'));
    const s1 = card(A); U.head(s1, 'Money', U.badge('sim', 'sim / eval'));
    if (!F.n) { s1.appendChild(el('p', 'empty2', ctx.feed.state === 'none' ? 'No PC report reached this phone, so no account numbers. The rules and fees below still hold.' : 'The PC post lists no account.')); }
    const t = el('div', 'tiles');
    U.tile(t, 'Open sim profit', F.sim == null ? '-' : H.usd(F.sim, true), F.sim > 0 ? 'pos' : F.sim < 0 ? 'neg' : '', 'not money until paid out');
    U.tile(t, 'Cushion, all accounts', F.room == null ? '-' : (F.roomAllPc ? '' : '≈ ') + H.usd(F.room), '', 'room above the floors');
    U.tile(t, 'Fees paid', F.fees ? H.usd(F.fees.paid, false, true) : '-', '', F.fees ? (F.fees.drafts ? F.fees.drafts + ' more (' + H.usd(F.fees.draft, false, true) + ') wait for your yes' : 'all confirmed') : 'money file not loaded');
    U.tile(t, 'Payouts received', F.payouts ? H.usd(F.payouts.total) : '-', F.payouts && F.payouts.total > 0 ? 'gold' : '', F.payouts ? F.payouts.n + ' so far (real cash)' : 'money file not loaded');
    s1.appendChild(t);
    s1.appendChild(el('p', 'src', [ctx.feed.last ? '' : ctx.feed.text, ctx.ages.money != null ? 'money file ' + H.ago(ctx.ages.money) : '', 'funded slots ' + F.limit.funded + ' of ' + F.limit.max + ' (MFFU limit)'].filter(Boolean).join(' · ')));

    exposureCard(B, ctx, F.exposure);
    clocksCard(B, ctx, F.clocks, 'Keep-alive clocks (7 days)');
    const s5 = fold(B, 'MFFU rule history', 'Last full check ' + H.dayText(H.RULES_CHECKED) + ' · all still matched ' + H.dayText(H.RULE_HISTORY[H.RULE_HISTORY.length - 1].day));
    timeline(s5, H.RULE_HISTORY.slice().reverse());
    s5.appendChild(el('p', 'note', 'Source: MFFU\'s help center, each value with its link. The PC re-reads 46 rules every weekday and pushes one alert if MFFU changes one.'));
  }

  function exposureCard(col, ctx, X) {
    const s = fold(col, 'Same trade, many accounts', X.signals ? X.shared + ' of ' + X.signals + ' signals went to 2 or more accounts' : 'How often accounts win and lose together');
    s.appendChild(el('p', 'note', 'Every account trades NQ (MNQ micros) and one signal is often copied to several accounts: a bad day hits them together.'));
    const t = el('div', 'tiles');
    U.tile(t, 'Open now', !X.known ? 'unknown' : X.openN ? (X.long ? X.long + ' long' : '') + (X.long && X.short ? ' · ' : '') + (X.short ? X.short + ' short' : '') : 'all flat', '', X.known ? X.openN + ' of ' + X.accounts + ' accounts in a trade' : 'not in the last PC report');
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
    const s = fold(col, title, rows.length ? 'First last day: ' + H.dayText(rows[0].hard, true) : 'Not reported yet');
    if (!rows.length) { s.appendChild(el('p', 'empty2', ctx.feed.state === 'none' ? 'Unknown without the PC report.' : 'No clock in the PC post.')); return; }
    const r = el('div', 'rows');
    for (const c of rows) {
      const w = el('div', 'rw'); w.appendChild(okI(c.lvl === 'bad' || (!c.on && c.daysLeft <= 2) ? false : c.lvl === 'warn' || c.daysLeft <= 2 ? 'warn' : true));
      const tx = el('div', 'tx'); tx.appendChild(el('b', '', c.name));
      tx.appendChild(el('span', '', 'Last fill ' + (c.last ? H.dayText(c.last, true) : 'none') + ' · MFFU\'s last day ' + H.dayText(c.hard, true) + (c.act ? ' · keep-alive ' + (c.on ? 'on: 1 micro ' + H.dayText(c.act, true) + ' 3:33 PM if still quiet' : 'OFF') : '')));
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
      ['News', a.stage === 'funded' && !R.news_funded ? 'flat, no orders 2 min before to 2 min after big US news' : 'allowed'],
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

    const s0 = card(A, 'gauges'); s0.appendChild(G.card(a, ctx.now, { tag: 'h2', move: G.mayMove('mffu') })); s0.appendChild(el('p', 'ag-src', G.source([a], ctx.feed)));
    thermo(A, a);
    const s1 = fold(A, 'Every number', 'Floor, daily loss, best and worst day', U.badge('sim', a.stage === 'funded' ? 'sim funded' : 'eval'));
    const big = el('div', 'tiles');
    U.tile(big, a.stage === 'funded' ? 'MFFU balance' : 'Balance', mffuBal(a), a.stage === 'funded' && a.profit != null ? H.tone(a.profit) : '', a.balance ? (a.stage === 'funded' ? 'counts from $0 · ' : '') + a.balance.src : 'not in the last PC report');
    U.tile(big, a.stage === 'funded' ? 'To the first payout' : 'To pass', a.toGo == null ? '-' : H.usd(a.toGo), 'gold', a.goal ? 'line ' + H.usd(a.goal) + (a.stage === 'funded' ? ' profit' : ' profit target') : '');
    s1.appendChild(big);
    prog(s1, a.progress, Math.round((a.progress || 0) * 100) + '% ' + goalWord(a));
    const roomFrac = a.room != null ? a.room / R.mll : null;
    U.kv(s1, [
      ['Profit so far', a.profit == null ? '-' : H.usd(a.profit, true), H.tone(a.profit)],
      ['Drawdown limit', H.usd(R.mll) + ' trailing (end of day)'],
      ['Floor', a.floor == null ? 'not in the last PC report: check MFFU' : (a.roomSrc === 'closes' ? 'about ' : '') + H.usd(R.start + a.floor) + (a.stage === 'funded' ? ' (MFFU: ' + H.usd(a.floor, true) + ')' : '') + (a.locked ? ' · locked' : '')],
      ['Cushion left', a.room == null ? 'unknown: check MFFU' : (a.roomSrc === 'closes' ? 'about ' : '') + H.usd(a.room), a.room != null && a.room < 300 ? 'warn' : ''],
      ['Daily loss limit', a.dll ? H.usd(a.dll.v) + (a.dll.used != null ? ' · used ' + H.usd(a.dll.used) + ' today' : '') : 'none'],
      ['Today', a.today == null ? 'not in the last PC report' : H.usd(a.today, true) + ' (' + a.todaySrc + ')', H.tone(a.today)],
      ['Trading days', !a.statsKnown ? 'not in the last PC report' : a.stats.td + (a.stats.sd ? ' since ' + H.dayText(a.stats.sd) : '')],
      ['Best / worst day', !a.stats.bd && !a.stats.wd ? 'not in the last PC report' : (a.stats.bd ? H.usd(a.stats.bd.v, true) + ' ' + H.dayText(a.stats.bd.day) : '-') + ' / ' + (a.stats.wd ? H.usd(a.stats.wd.v, true) + ' ' + H.dayText(a.stats.wd.day) : '-')],
    ]);
    if (roomFrac != null) { prog(s1, roomFrac, 'Cushion ' + Math.round(roomFrac * 100) + '% of the drawdown limit', 'room'); s1.appendChild(el('p', 'note', 'Cushion bar: ' + Math.round(roomFrac * 100) + '% of the ' + H.usd(R.mll) + ' drawdown limit left (red = near the floor).')); }
    s1.appendChild(el('p', 'src', (a.roomSrc === 'pc' ? 'Floor and cushion from the bot\'s own card' : a.roomSrc === 'last' ? 'Floor and cushion from the last PC report' : a.roomSrc === 'closes' ? '"About": read from the PC\'s last ' + a.stats.eq.length + ' end-of-day closes; an older higher close would lift the floor, so MFFU\'s cushion can be smaller' : '') + ' · ' + ctx.feed.text));

    const s2 = card(A); U.head(s2, 'Payout', U.badge(v.payout.ok ? 'real' : 'sim', v.payout.kind === 'funded' ? (v.payout.ok ? 'eligible' : 'not yet') : 'eval first'));
    s2.appendChild(el('p', 't-body', v.payout.text));
    const r = el('div', 'rows');
    for (const n of v.payout.need) { const w = el('div', 'rw'); w.appendChild(okI(n.ok)); const tx = el('div', 'tx'); tx.appendChild(el('b', '', n.k)); tx.appendChild(el('span', '', n.v)); w.appendChild(tx); r.appendChild(w); }
    s2.appendChild(r);
    if (v.payout.kind === 'funded') {
      U.kv(s2, [['Payouts taken', v.payout.taken + (v.payout.left != null ? ' · ' + v.payout.left + ' sim payouts left' : '')], ['Split', Math.round(v.payout.split * 100) + '% to you']]);
      if (v.payout.plan) s2.appendChild(el('p', 'note', v.payout.plan));
    } else s2.appendChild(el('p', 'note', 'Payouts start once this evaluation passes and the account is sim funded (' + (R.family === 'rapid' ? 'daily, ' + H.usd(R.pay_min) + ' minimum, 90% to you' : H.usd(R.pay_min) + '-' + H.usd(R.pay_max) + ', 80% to you') + ').'));

    const s3 = fold(A, 'Risk simulation', v.mc.ok ? H.pct(v.mc.pass) + ' reach the line, ' + H.pct(v.mc.fail) + ' hit the floor first' : 'Not enough trades yet', U.badge('est', 'estimate'));
    const M = v.mc;
    if (!M.ok) s3.appendChild(el('p', 'empty2', 'No simulation: ' + M.why + '.'));
    else {
      const sb = el('div', 'stackbar'); sb.setAttribute('role', 'img'); sb.setAttribute('aria-label', 'ESTIMATE: ' + H.pct(M.pass) + ' reach the line, ' + H.pct(M.fail) + ' hit the floor first, ' + H.pct(M.open) + ' still going after ' + M.days + ' trading days');
      for (const [c, f] of [['p', M.pass], ['f', M.fail], ['o', M.open]]) { const i = el('i', c); i.style.width = (f * 100).toFixed(1) + '%'; sb.appendChild(i); }
      s3.appendChild(sb);
      if (H.etDate(Date.now() / 1000) < '2027-02-01') s3.appendChild(el('p', 'note', 'Trading is off until you say so: these chances count trading days, so the clock is stopped.'));
      const lg = el('div', 'legend');
      for (const [c, txt] of [['p', 'reach ' + (a.stage === 'funded' ? 'the payout line' : 'the target') + ' ' + H.pct(M.pass)], ['f', 'hit the floor first ' + H.pct(M.fail)], ['o', 'still going ' + H.pct(M.open)]]) {
        const sp = el('span'); sp.appendChild(el('i', c)); sp.appendChild(document.createTextNode(txt)); lg.appendChild(sp);   // the dot's colour = hq.css .legend i.p/.f/.o (light / dark)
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

    const s6 = fold(B, 'Account history', v.history.length ? 'Last: ' + v.history[v.history.length - 1].what : '');
    if (v.history.length) timeline(s6, v.history); else s6.appendChild(el('p', 'empty2', 'No dates published for this account yet.'));
    const d = el('details', 'more'); d.appendChild(el('summary', '', 'Rule history (all MFFU accounts)')); timeline(d, H.RULE_HISTORY.slice().reverse()); s6.appendChild(d);

    const s7 = fold(B, R.label + ' rules', 'Checked ' + H.dayText(H.RULES_CHECKED) + ', all still matched ' + H.dayText(H.RULE_HISTORY.reduce((d, x) => (x.day > d ? x.day : d), H.RULES_CHECKED)));
    U.kv(s7, rulesRows(a));
    s7.appendChild(el('p', 'note', 'From MFFU\'s help center. Anything not listed there: check MFFU.'));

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
      const raw = await U.load(['trades', 'money', 'news', 'review', 'board', 'decisions']);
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
