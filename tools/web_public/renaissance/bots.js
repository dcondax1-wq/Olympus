// BOTS HQ page (renaissance/bots.html, PROJECT ASCEND 3.7). Draws hqcore.js botView(); text only, no storage, GET only.
// HUD look (day-hud-bots 2026-12-17, owner-approved, the Data page's neon trading-desk HUD): every data panel is a hud.css panel (black,
// hairlines, corner brackets, mono labels, one row of big numerals, ONE accent: pink = the "why now" hero, green = running / up,
// red = down / risk). Same numbers and words as before, only drawn differently; hqui.js (shared with the MFFU center) is untouched.
// Motion (hud.js, window.HUD; the page works without it): the panels scan in and their numerals roll up ONCE per page load; the hero is
// the decision path (bots-path.js, 2026-12-24, in place of the particle ribbon): the light runs once to the check that stopped the bot,
// then the canvas sleeps. A planned rest (PC off by the owner's choice / his pause) is drawn calm, never red. Panels 03-07 show their
// big numbers and fold the rest behind one button.
// window.HQ = the test hook: { ready(), ctx, key, show(key) }.
(function () {
  'use strict';
  const U = window.HQ_UI, H = window.HQ_CORE, el = U.el, $ = U.$;
  const HUD = window.HUD || null;
  const S = { ctx: null, key: 'lit', done: false, scanned: false, off: [], path: null, rest: false };
  const KEYS = ['lit', 'atlas', 'rapid'];
  const ACCENTS = ['hud-pink', 'hud-green', 'hud-red'];
  const plural = (n, w) => n + ' ' + w + (n === 1 ? '' : 's');

  // ------------------------------------------------------------------------------------------------ small HUD builders (DOM only)
  function side(s) { const d = el('span', 'bh-sd' + (s === 'SHORT' ? ' dn' : ''), s === 'SHORT' ? '↓' : '↑'); d.setAttribute('aria-hidden', 'true'); return d; }
  const chip = (text, kind) => el('span', 'hud-chip ' + (kind || 'is-ghost'), text);
  const ageChip = (sec, label) => chip((label || 'built') + ' ' + H.ago(sec), sec != null && sec > 36 * 3600 ? 'is-red' : 'is-ghost');
  /** the panel's label row: "<b>02</b> / Status and position" as the section's h2 (+ a chip on the right) */
  function head(box, idx, title, id, right) {
    const h = el('div', 'hud-head bh-head'), t = el('h2', 'hud-label');
    t.id = id; t.appendChild(el('b', '', idx)); t.appendChild(document.createTextNode(' / ' + title));
    h.appendChild(t); if (right) h.appendChild(right); box.appendChild(h); return h;
  }
  /** the panel's one accent: 'hud-green' | 'hud-red' | 'hud-pink' | '' (plain white) on its <section> */
  function accent(box, cls) {
    const sec = box.closest('section'); if (!sec) return;
    ACCENTS.forEach((c) => sec.classList.toggle(c, c === cls));
  }
  const toneAccent = (v) => { const t = H.tone(v); return t === 'pos' ? 'hud-green' : t === 'neg' ? 'hud-red' : ''; };
  /** one row of big numerals: items = { v, u (unit), s (second small line), accent, roll } */
  function nums(box, items, label) {
    const row = el('div', 'hud-nums bh-nums');
    for (const it of items) {
      const c = el('div', 'hud-num' + (it.accent ? ' is-accent' : '')), b = el('b', 'tnum', it.v);
      if (it.roll) b.setAttribute('data-hud-roll', '');
      c.appendChild(b); c.appendChild(el('small', '', it.u)); if (it.s) c.appendChild(el('small', 'bh-sub', it.s));
      row.appendChild(c);
    }
    if (label) { row.setAttribute('role', 'group'); row.setAttribute('aria-label', label); }
    box.appendChild(row); return row;
  }
  /** key / value data rows (rows: [key, value, tone, keyIsName]) */
  function kv(box, rows) {
    const g = el('dl', 'bh-kv');
    for (const r of rows) {
      if (!r) continue;
      const d = el('div'); d.appendChild(el('dt', r[3] ? 'nm' : '', r[0])); d.appendChild(el('dd', r[2] || '', r[1])); g.appendChild(d);
    }
    box.appendChild(g); return g;
  }
  const note = (box, text, cls) => box.appendChild(el('p', 'bh-note' + (cls ? ' ' + cls : ''), text));
  const empty = (box, text) => box.appendChild(el('p', 'bh-empty hud-log', text));
  function btn(box, text, href) { const a = el('a', 'bh-btn', text); a.href = href; box.appendChild(a); return a; }
  /** a list row: marker, title + sub line, optional amount */
  function row(list, mark, title, sub, amt, amtTone) {
    const w = el('div', 'bh-rw'); if (mark) w.appendChild(mark);
    const tx = el('div', 'bh-tx'); tx.appendChild(el('b', '', title)); if (sub != null) tx.appendChild(el('span', '', sub)); w.appendChild(tx);
    if (amt != null) w.appendChild(el('span', 'bh-amt ' + (amtTone || ''), amt));
    list.appendChild(w); return w;
  }
  /** a status square: true ✓ (green) / false ! (red) / 'warn' ! (grey) / null ? (outline) */
  function okMark(ok) {
    const m = el('span', 'bh-ok' + (ok === true ? '' : ok === false ? ' no' : ok === 'warn' ? ' wn' : ' unk'), ok === true ? '✓' : ok === false || ok === 'warn' ? '!' : '?');
    m.setAttribute('aria-hidden', 'true'); return m;
  }
  /** tick strip: one tick per item, h 0..1, cls is-ok | is-mid | is-bad | '' */
  function ticks(box, items, label) {
    const t = el('span', 'hud-ticks'); t.setAttribute('role', 'img'); t.setAttribute('aria-label', label);
    items.forEach((x, i) => { const k = el('i', x.cls || ''); k.style.setProperty('--h', Math.max(0.1, Math.min(1, x.h)).toFixed(3)); k.style.setProperty('--i', i); t.appendChild(k); });
    box.appendChild(t); return t;
  }
  /** numerals never cut: a value wider than its column steps its size down (never below 12 px) */
  function fitNums(root) {
    for (const b of (root || document).querySelectorAll('.bh-nums .hud-num b')) {
      b.style.fontSize = '';
      if (b.scrollWidth > b.clientWidth + 1) { const fs = parseFloat(getComputedStyle(b).fontSize) || 20; b.style.fontSize = Math.max(12, Math.floor(fs * b.clientWidth / b.scrollWidth)) + 'px'; }
    }
  }

  // ------------------------------------------------------------------------------------------------ 01 the hero: why now
  const plain = (t) => String(t == null ? '' : t).replace(/\s*\(?(?:[\w/]+\/)?[A-Z][A-Z_]+\.md\)?/g, '').replace(/ ·\s*$/, '');   // no file names in his text
  const etDay = (t) => new Date(t * 1000).toLocaleDateString('en-CA', { timeZone: 'America/New_York' });
  /** the pause he set: the PC's own word when its report is fresh, else the report's, else trading_state.json (dates he decided) */
  function pauseNow(ctx) {
    const L = ctx.lite, ep = L && L.ep && typeof L.ep.until === 'number' && ctx.now < L.ep.until ? L.ep : null, BP = window.BOTS_PATH;
    return ep || ctx.feed.state === 'live' || !BP ? ep : BP.pauseFrom(S.ts, ctx.now);
  }
  /** the next entry window, only when one can really happen: never inside his pause, never on a day the PC is off */
  function windowText(v, ctx) {
    const ep = pauseNow(ctx), w = v.status.win;
    if (ep) return 'None until ' + ep.label + ' (your pause)';
    if (S.off.includes(etDay(ctx.now)) && ctx.feed.state !== 'live') return 'When the PC is back on';
    return w ? w.text : 'Not published';
  }

  function hero(v, ctx) {
    const F = ctx.feed, w = $('why'), BP = window.BOTS_PATH, ep = pauseNow(ctx);
    const base = ctx.lite ? (ep ? Object.assign({}, ctx.lite, { ep }) : ctx.lite) : S.off.includes(etDay(ctx.now)) ? (ep ? { ep } : {}) : null;
    const M = BP ? BP.path(v.key, base, ctx.now, S.off, S.ts) : null, rest = S.rest = !!(M && M.tone === 'rest');
    const bad = !rest && (F.down || v.why.tone === 'bad');
    ACCENTS.forEach((c) => w.classList.toggle(c, c === (bad ? 'hud-red' : 'hud-pink') && !rest));
    w.dataset.tone = rest ? 'rest' : v.why.tone;
    const L = U.clear($('whyL')); L.appendChild(el('b', '', '01')); L.appendChild(document.createTextNode(' / Why now / ' + v.name));
    const c = $('whyChip');                                                           // the PC report's state, in the feed's own words
    c.textContent = rest ? (F.state === 'live' ? 'Paused' : 'Resting') : F.state === 'none' ? 'No report' : F.down ? (F.code === 'DOWN' ? 'Bot down' : 'Silent') : F.state === 'live' ? 'Live' : 'Old report';
    c.className = 'hud-chip ' + (rest ? 'is-ghost' : F.state === 'live' && !F.down ? 'is-pink' : F.down ? 'is-red' : 'is-ghost');
    const own = rest || (M && F.state === 'none');   // no post at all: the path's words, never "the PC post lists no account"
    $('whyH').textContent = own ? M.head : v.why.head; $('whyS').textContent = own ? M.sub : v.why.sub; $('whySrc').textContent = 'From: ' + (F.last ? 'the PC\'s last report, ' + H.dayText(H.etDate(F.last), true) + ' ' + H.clock(F.last) : plain(v.why.src));
    if (rest) { $('freshT').textContent = F.last ? 'Report of ' + H.dayText(H.etDate(F.last), true) : F.state === 'none' ? 'No report yet' : 'Last word ' + H.ago(F.age); $('fresh').classList.remove('ok'); }   // the pill beside it already says the PC is off
    if (!M) { w.removeAttribute('data-wait'); return; }
    if (!S.path) S.path = BP.mount($('whyPath'), { text: $('whyT') });
    S.path.update(M); w.removeAttribute('data-wait');
  }

  // ------------------------------------------------------------------------------------------------ 02 status and position
  function status(v, ctx) {
    const box = U.clear($('bStatus'));
    head(box, '02', 'Status and position', 'hSt');
    const known = v.accounts.filter((a) => a.armed), armed = known.filter((a) => a.armed.on && a.armed.armed);
    const one = v.position.length === 1 ? v.position[0] : null;
    const ep = pauseNow(ctx);   // day-1222-f-truth: the owner's entry pause
    nums(box, [
      ep ? { v: 'Paused', u: 'until ' + String(ep.label).replace(/^[A-Z][a-z]{2},? /, ''), s: ep.ka === true ? 'keep-alive on' : '', accent: true }
        : { v: known.length ? armed.length + '/' + known.length : '-', u: 'armed', s: known.length ? '' : 'unknown', accent: true, roll: true },
      { v: !v.posKnown ? '-' : !v.position.length ? 'Flat' : one ? one.side.charAt(0) + one.side.slice(1).toLowerCase() + ' ' + one.qty : v.position.length + ' open', u: 'position', s: v.posKnown ? '' : 'unknown' },
      { v: v.last ? H.usd(v.last.usd, true) : '-', u: 'last trade', roll: true },
    ], ep ? 'Paused, position and last trade' : 'Armed, position and last trade');
    accent(box, S.rest ? '' : ctx.feed.down || (!ep && known.length && !armed.length) ? 'hud-red' : ep ? '' : ctx.feed.state === 'live' && known.length && armed.length === known.length ? 'hud-green' : '');
    const acc = v.accounts.map((a) => a.name).join(', ') || 'none reported';
    const pos = !v.posKnown ? 'Not known while the PC is silent' : v.position.length ? v.position.map((p) => p.name + ': ' + p.side.toLowerCase() + ' ' + p.qty + (p.open != null ? ' (' + H.usd(p.open, true) + ')' : '')).join(' · ') : 'Flat on ' + (v.accounts.length === 1 ? 'its account' : 'all ' + v.accounts.length + ' accounts');
    const last = v.last ? H.when(v.last.xt || v.last.t, ctx.now) + ' · ' + (H.ACCOUNTS[v.last.slug] || {}).name + ' · ' + H.usd(v.last.usd, true) : 'none yet';
    kv(box, [
      ['Live status', ctx.feed.last ? 'Last report ' + H.dayText(H.etDate(ctx.feed.last), true) + ' ' + H.clock(ctx.feed.last) : ctx.feed.state === 'none' ? 'No PC report' : (ctx.feed.label || ctx.feed.code || 'reported') + ' · ' + H.ago(ctx.feed.age), ctx.feed.down && !S.rest ? 'neg' : ''],
      ['Strategy', v.method],
      ['Accounts', acc],
      ['Position', pos],
      ['Last trade', last, v.last ? H.tone(v.last.usd) : ''],
      ['Last signal', v.status.lastSignal || 'Not published for this bot'],
      ['Next window', windowText(v, ctx)],
    ]);
    if (v.accounts.length) {                                                         // armed, per account (the same words as the old chips)
      const list = el('div', 'bh-arm'); list.appendChild(el('span', 'hud-label', ep ? 'Per account (entries paused)' : 'Armed / account'));
      for (const a of v.accounts) {
        const ok = a.armed && a.armed.on && a.armed.armed, r = el('div', 'bh-arm-r');
        r.appendChild(el('span', 'bh-arm-n', a.name));
        r.appendChild(ep && ok ? chip('paused · keep-alive only', 'is-ghost') : chip(a.armed ? (ok ? 'armed' : a.armed.on ? 'on, not armed' : 'off') : ep ? 'paused' : 'not known', a.armed ? (ok ? 'is-green' : S.rest ? 'is-ghost' : 'is-red') : 'is-ghost'));
        list.appendChild(r);
      }
      box.appendChild(list);
    }
    note(box, plain(v.strategy));
  }

  // ------------------------------------------------------------------------------------------------ 03 risk and P&L
  function risk(v, ctx) {
    const box = U.clear($('bRisk'));
    head(box, '03', 'Risk and P&L', 'hRk', chip('sim / eval'));
    nums(box, [
      { v: H.usd(v.pnl.day.v, true), u: 'today', s: v.pnl.day.n + ' closed', accent: true, roll: true },
      { v: H.usd(v.pnl.week.v, true), u: 'this week', s: v.pnl.week.n + ' closed', roll: true },
      { v: H.usd(v.pnl.month.v, true), u: 'this month', s: v.pnl.month.n + ' closed', roll: true },
    ], 'Closed P&L today, this week and this month (sim / eval)');
    accent(box, toneAccent(v.pnl.day.v));
    kv(box, [
      ['Open risk now', !v.posKnown ? 'Unknown' : v.risk.openN ? H.usd(v.risk.open, true) + ' open on ' + v.risk.openN + ' account' + (v.risk.openN === 1 ? '' : 's') : '$0: flat', v.risk.openN ? H.tone(v.risk.open) : ''],
      ['Today (NinjaTrader)', v.risk.today == null ? 'Not in the PC post' : H.usd(v.risk.today, true), H.tone(v.risk.today)],
    ]);
    const meters = el('div', 'bh-meters'), rest = [];
    for (const a of v.risk.dll) {
      const cushion = a.room == null ? 'unknown' : (a.roomSrc === 'closes' ? 'about ' : '') + H.usd(a.room);
      const text = 'cushion ' + cushion + (a.dll ? ' · day limit ' + H.usd(a.dll.v) + (a.dll.used != null ? ' (used ' + H.usd(a.dll.used) + ')' : '') : '');
      const mll = (v.accounts.find((x) => x.name === a.name) || {}).mll;
      if (a.room == null || !(mll > 0)) { rest.push([a.name, text, a.room != null && a.room < 300 ? 'warn' : '', true]); continue; }
      const m = el('div', 'bh-meter' + (a.room < 300 ? ' is-bad' : '')), top = el('div', 'bh-meter-top');   // name + $ over a full-width bar: no name is cut
      const bar = el('span', 'hud-meter-bar'), fill = el('i');
      bar.setAttribute('aria-hidden', 'true'); fill.style.setProperty('--v', Math.max(0, Math.min(1, a.room / mll)).toFixed(4)); fill.style.setProperty('--i', meters.childElementCount);
      bar.appendChild(fill);
      top.appendChild(el('span', 'bh-meter-k', a.name)); top.appendChild(el('b', 'tnum', (a.roomSrc === 'closes' ? '≈' : '') + H.usd(a.room)));
      m.appendChild(top); m.appendChild(bar); m.appendChild(el('p', a.room < 300 ? 'warn' : '', text)); meters.appendChild(m);
    }
    if (meters.childElementCount) { const hd = el('div', 'hud-head bh-sub-head'); hd.appendChild(el('span', 'hud-label', 'Cushion / account')); hd.appendChild(el('span', 'hud-label', 'bar = of the max loss')); box.appendChild(hd); box.appendChild(meters); }
    if (rest.length) kv(box, rest);
    note(box, 'P&L = closed live trades by trading day (18:00 ET starts the next day). Cushion = how far the account can fall before MFFU\'s trailing floor; "about" = read from the PC\'s published end-of-day closes, MFFU\'s own number can be lower.'
      + (meters.childElementCount ? ' Bar = the cushion out of the account\'s max loss limit (full = the whole limit left).' : ''));
  }

  // ------------------------------------------------------------------------------------------------ 04 stats
  function statsBox(v) {
    const box = U.clear($('bStats')), s = v.stats, f = v.freq;
    head(box, '04', 'Stats', 'hSs', chip(s.n ? s.n + ' live trade' + (s.n === 1 ? '' : 's') : 'no trades'));
    if (!s.n) { accent(box, ''); empty(box, 'No closed live trade for this bot yet.'); return; }
    accent(box, toneAccent(s.exp));
    nums(box, [
      { v: H.usd(s.exp, true), u: 'expectancy', s: 'a trade, net', accent: true, roll: true },
      { v: s.pf == null ? 'no loss yet' : s.pf.toFixed(2), u: 'profit factor', roll: s.pf != null },
      { v: H.pct(s.winRate), u: 'win rate', s: s.wins + ' won · ' + s.losses + ' lost' + (s.scratch ? ' · ' + s.scratch + ' flat' : ''), roll: true },
    ], 'Expectancy, profit factor and win rate');
    const cells = el('div', 'bh-cells');
    const cell = (label, value, small, wide) => {
      const c = el('div', 'bh-cell' + (wide ? ' wide' : '')); c.appendChild(el('span', 'hud-label', label)); c.appendChild(el('b', 'tnum', value));
      if (small) c.appendChild(el('small', '', small)); cells.appendChild(c);
    };
    cell('Trades a week', f.perWeek == null ? '-' : String(f.perWeek), f.signals + ' signals since ' + H.dayText(f.since), true);
    cell('Max drawdown', H.usd(s.maxDD), 'closed trades');
    cell('Most losses in a row', String(s.maxLossRun), s.lossRun ? 'now ' + s.lossRun : 'none running');
    cell('Average win', H.usd(s.avgWin, true));
    cell('Average loss', H.usd(s.avgLoss));
    box.appendChild(cells);
    // whose setups made this $: since November ATLAS also trades Zlarior's accounts, so the account's result is not the bot's result
    if (v.signals && v.signals.length > 1) note(box, 'By setup: ' + v.signals.map((g) => `${g.sig === 'atlas' ? 'ATLAS' : 'Zlarior'} ${H.usd(g.usd, true)} over ${g.n} trade${g.n === 1 ? '' : 's'}`).join(' · ') + '. Both trade these accounts.');
    const eqv = []; let run = 0;
    v.trades.slice().reverse().filter((x) => !x.open && x.usd != null).forEach((x) => { run += x.usd; eqv.push(run); });
    if (eqv.length > 1) {
      const sp = el('div', 'bh-spark'); const hd = el('div', 'bh-spark-h');
      hd.appendChild(el('span', 'hud-label', 'Closed-trade P&L · sim')); hd.appendChild(el('span', 'hud-label', plural(eqv.length, 'trade')));
      sp.appendChild(hd); U.spark(sp, eqv); box.appendChild(sp);
    }
    // the file's own caveat (money.by_account.unlisted): some fills never reached it, so this $ is not the account's $
    const M = S.ctx && S.ctx.file && S.ctx.file.money && S.ctx.file.money.by_account, gone = Object.values(M || {}).filter((m) => m && Math.abs(m.unlisted) >= 50 && typeof m.pc_usd === 'number' && (v.accounts || []).some((a) => (a.name || a) === (m.name || '')));
    if (gone.length) note(box, 'Some fills never reached this list. By balance (the truth): ' + gone.map((m) => m.name + ' ' + H.usd(m.pc_usd, true) + ' on ' + H.dayText(H.etDate(m.pc_t))).join(', ') + '.');
    if (s.n < 10) note(box, 'Only ' + s.n + ' live trades: these numbers swing a lot. A signal copied to several accounts is one trade a week but several rows here.');
    for (const r of v.ref) note(box, 'Backtest ' + r.span + ' (replay, costs in, not money): ' + r.perWeek + ' a week, PF ' + r.pf + ', ' + r.win + '% wins, ' + H.usd(r.perMonth) + ' a month, worst drawdown ' + H.usd(r.dd) + '.', 'hud-log');
  }

  // ------------------------------------------------------------------------------------------------ 05 execution + data connection
  function execBox(v, ctx) {
    const box = U.clear($('bExec')), E = v.execution;
    box.closest('section').hidden = !E.audit && !E.checks.length && ctx.feed.state !== 'live';   // nothing to show: no empty panel behind a "Show details"
    head(box, '05', 'Execution', 'hEx', E.t ? chip('PC ' + H.ago(ctx.now - E.t)) : null);
    accent(box, S.rest ? '' : v.health.some((x) => x.ok === false) ? 'hud-red' : 'hud-green');
    if (E.audit) {
      const a = E.audit;
      kv(box, [
        ['Live vs backtest', a.n + ' trade' + (a.n === 1 ? '' : 's') + ' matched, ' + H.dayText(a.from) + ' to ' + H.dayText(a.to)],
        ['Slippage', H.usd(a.slip, true, true) + (a.inTicks != null ? ' · entry ' + a.inTicks + ' ticks' : '') + (a.outTicks != null ? ' · exit ' + a.outTicks + ' ticks' : ''), H.tone(a.slip)],
        ['Median latency', a.latency == null ? 'not measured' : a.latency + ' s'],
        ['Backtest trades missed', a.missed + (a.missedOn ? ' (' + a.missedOn + ' while the PC was on)' : '') + (a.missedUsd != null ? ' · the backtest made ' + H.usd(a.missedUsd, true) + ' on them' : '')],
        ['Extra live trades', String(a.extra) + (a.extra ? ' · ' + H.usd(a.extraUsd, true) : '')],
        ['Fills over the slip alert', String(a.over), a.over ? 'warn' : ''],
      ]);
    } else empty(box, v.key === 'lit' ? 'The PC post has no fill audit right now.' : 'No fill audit is published for this bot (the PC\'s audit compares Zlarior\'s LIT trades with its backtest).');
    if (E.checks.length) {
      const r = el('div', 'bh-rows');
      for (const c of E.checks) {
        row(r, okMark(c.flags ? false : true), 'Fill check ' + H.when(c.t, ctx.now) + ' · ' + c.side.toLowerCase() + ' ' + (c.filled != null ? c.filled : '?') + ' of ' + (c.plan != null ? c.plan : '?'),
          (c.flags ? 'Flags: ' + c.flags : 'OK') + (c.inSlip != null ? ' · entry slip ' + c.inSlip + ' ticks' : ''));
      }
      box.appendChild(r);
    }
    const okN = v.health.filter((x) => x.ok === true).length;
    const hd = el('div', 'hud-head bh-sub-head'), h3 = el('h3', 'hud-label', 'Data connection');
    hd.appendChild(h3); hd.appendChild(el('span', 'hud-label', okN + ' of ' + v.health.length + ' OK')); box.appendChild(hd);
    ticks(box, v.health.map((x) => ({ h: 1, cls: x.ok === true ? 'is-ok' : x.ok === false ? (S.rest ? 'is-mid' : 'is-bad') : x.ok === 'warn' ? 'is-mid' : '' })),
      'Data connection: ' + v.health.map((x) => x.k + ' ' + (x.ok === true ? 'OK' : x.ok === false ? 'not OK' : x.ok === 'warn' ? 'check' : 'unknown')).join(', ')).classList.add('bh-health');
    const r = el('div', 'bh-rows');
    for (const x of v.health) row(r, okMark(x.ok === false && S.rest ? 'warn' : x.ok), x.k, x.v);
    box.appendChild(r);
  }

  // ------------------------------------------------------------------------------------------------ 06 missed trades (week review)
  function missedBox(v, ctx) {
    const box = U.clear($('bMissed')), M = v.missed;
    head(box, '06', 'Missed trades', 'hMs', M.age != null ? ageChip(M.age, 'review') : null);
    if (!M.has) { accent(box, ''); empty(box, 'The week review is not published right now.'); return; }
    accent(box, M.missedN > 0 ? 'hud-red' : 'hud-green');
    note(box, 'Week ' + M.label + ': the real accounts against the backtest on the same bars.' + (M.offN ? ' ' + M.offN + ' more came while trading was off by choice: not counted.' : ''));
    if (M.verdicts.length) {
      nums(box, [
        { v: String(M.missedN), u: 'missed', accent: true },
        { v: M.matched + '/' + M.expected, u: 'matched' },
        { v: H.usd(M.missedUsd, true), u: 'backtest $', s: 'not money', roll: true },
      ], 'Missed and matched trades this week');
      kv(box, M.verdicts.map((x) => [x.acct, x.v, /missed/.test(x.v) && !/ 0 missed/.test(x.v) ? 'warn' : '', true]));
    } else empty(box, 'The review has no backtest trade for these accounts.');
    if (M.rows.length) {
      const r = el('div', 'bh-rows');
      for (const x of M.rows.slice(0, 6)) row(r, side(x.side), x.acct + ' · ' + H.dayText(x.day, true) + ' ' + (x.hm || ''), x.text, H.usd(x.twinUsd, true), H.tone(x.twinUsd));
      box.appendChild(r);
      note(box, 'Missed = the backtest traded and the real account did not: ' + H.usd(M.missedUsd, true) + ' at the backtest\'s size (not money).');
    }
    if (M.rejected && M.rejected.n) note(box, M.rejected.n + ' setups the bot looked at and passed on: ' + M.rejected.why.slice(0, 4).map((x) => x.why + ' ' + x.n).join(', ') + '.');
    btn(box, 'Week review', '../nq/week.html');
  }

  // ------------------------------------------------------------------------------------------------ 07 trades
  function tradesBox(v, ctx) {
    const box = U.clear($('bTrades'));
    head(box, '07', 'Trades', 'hTr', chip('live · sim'));
    const up = ctx.ages.trades || {};
    if (!v.trades.length) { accent(box, ''); empty(box, 'No live trade on record for this bot yet.'); return; }
    accent(box, '');
    nums(box, v.trades.filter((t) => !t.open && t.usd != null).slice(0, 3).map((t, i) => ({ v: H.usd(t.usd, true), u: H.dayText(t.day), s: String((H.ACCOUNTS[t.slug] || {}).name || ''), accent: !i })), 'The last three closed trades');
    const closed = v.trades.filter((t) => !t.open && t.usd != null).slice(0, 24).reverse();
    if (closed.length > 1) {                                                         // each closed trade as a tick: taller = more $, red = a loss
      const mx = Math.max(...closed.map((t) => Math.abs(t.usd))) || 1, won = closed.filter((t) => t.usd > 0.5).length, lost = closed.filter((t) => t.usd < -0.5).length;
      const hd = el('div', 'bh-spark-h'); hd.appendChild(el('span', 'hud-label', 'Result / trade, old to new')); hd.appendChild(el('span', 'hud-label', won + ' won · ' + lost + ' lost'));
      box.appendChild(hd);
      ticks(box, closed.map((t) => ({ h: Math.abs(t.usd) / mx, cls: t.usd > 0.5 ? 'is-ok' : t.usd < -0.5 ? 'is-bad' : 'is-mid' })),
        'The last ' + closed.length + ' closed trades, oldest to newest: ' + won + ' won, ' + lost + ' lost').classList.add('bh-results');
    }
    const r = el('div', 'bh-rows');
    for (const t of v.trades.slice(0, 12)) {
      const nm = (H.ACCOUNTS[t.slug] || {}).name || '';
      const w = row(r, side(t.side), nm + ' · ' + t.side.toLowerCase() + (t.qty ? ' ' + t.qty : '') + (t.member ? ' · ' + t.member : ''), H.when(t.xt || t.t, ctx.now) + ' · ' + t.why,
        t.open ? 'open' : H.usd(t.usd, true), H.tone(t.usd));
      if (v.replayDays.has(t.day)) {                                                 // the amount with its Replay button under it: the words keep their width
        const end = el('div', 'bh-end'); end.appendChild(w.lastChild);
        const a = btn(end, 'Replay', '../nq/replay.html?day=' + t.day); a.setAttribute('aria-label', 'Replay ' + t.day); w.appendChild(end);
      }
    }
    box.appendChild(r);
    note(box, 'History file to ' + (up.live_lit ? H.dayText(up.live_lit) : '?') + ', newer trades from the PC post. Replay = the day played back on the NQ chart (built days only).');
    btn(box, 'Every trade (Journal)', '../journal/');
  }

  /** panels 03-07: the label row and the big numbers stay, the rest opens with one button (remembered while the page is open) */
  function folds() {
    for (const id of ['bRisk', 'bStats', 'bExec', 'bMissed', 'bTrades']) {
      const box = $(id), sec = box.closest('section'); let b = sec.querySelector('.bh-fold');
      const rest = [...box.children].filter((x) => !x.matches('.bh-head, .bh-nums')).length;
      if (!b) {
        b = el('button', 'bh-fold'); b.type = 'button'; b.setAttribute('aria-controls', id); sec.classList.add('is-fold'); sec.appendChild(b);
        b.addEventListener('click', () => { sec.classList.toggle('is-fold'); folds(); fitNums(); });
      }
      const shut = sec.classList.contains('is-fold'); b.hidden = !rest; b.setAttribute('aria-expanded', shut ? 'false' : 'true');
      const t = (box.querySelector('.hud-label') || {}).lastChild; const nm = t ? t.textContent.replace(/^\s*\/\s*/, '') : '';
      b.textContent = shut ? 'Show details' : 'Show less'; b.setAttribute('aria-label', (shut ? 'Show details: ' : 'Show less: ') + nm);
    }
  }

  function show(key) {
    if (!S.ctx) return;
    S.key = KEYS.indexOf(key) >= 0 ? key : 'lit';
    U.setQuery('b', S.key === 'lit' ? null : S.key);
    const ctx = S.ctx, v = H.botView(S.key, ctx), fleet = H.fleetBots(ctx);
    hero(v, ctx);
    U.tabs($('bTabs'), fleet.map((b) => ({ key: b.key, label: b.name, tone: S.rest && b.why.tone === 'bad' ? 'none' : b.why.tone })), S.key, show);
    $('bName').textContent = v.name; $('bMethod').textContent = v.method + (v.accounts.length ? ' · ' + v.accounts.length + ' account' + (v.accounts.length === 1 ? '' : 's') : S.rest ? '' : ' · accounts unknown');   // one line: the header never grows
    $('core').className = 'core3d ' + S.key;
    status(v, ctx); risk(v, ctx); statsBox(v); execBox(v, ctx); missedBox(v, ctx); tradesBox(v, ctx);
    folds(); fitNums();
    document.title = v.name + ' · Bots HQ';
    if (!S.scanned && HUD) {                                                         // the scan-in + roll-up: once per page load, never on a refresh
      S.scanned = true;
      document.querySelectorAll('.bh-panel').forEach((p) => p.classList.add('hud-scan'));
      HUD.observe(document);
    }
  }

  async function run() {
    try {
      const BP = window.BOTS_PATH || await new Promise((ok) => { window.addEventListener('bots-path', () => ok(window.BOTS_PATH), { once: true }); setTimeout(() => ok(window.BOTS_PATH || null), 2500); });
      const got = await Promise.all([U.load(['trades', 'review', 'news', 'replay', 'board']), BP ? BP.offDays() : [], BP ? BP.tradingState() : null]), raw = got[0];
      S.off = got[1]; S.ts = got[2];
      S.ctx = H.context(raw, Date.now() / 1000); S.ctx.pause = S.ts && S.ts.pause; S.ctx.offDays = S.off;   // hqcore missed(): a day he switched off is not a miss
      U.fresh(S.ctx.feed); if (S.ctx.feed.state === 'none') { $('freshT').textContent = S.ctx.feed.last ? 'Report of ' + H.dayText(H.etDate(S.ctx.feed.last), true) : 'No PC report'; $('fresh').title = S.ctx.feed.text; }   // one line: the header never grows
      show(S.key);
    } catch (e) { $('why').removeAttribute('data-wait'); $('whyH').textContent = 'Could not draw this page'; $('whyS').textContent = String(e && e.message || e).slice(0, 120); }
    S.done = true;
  }
  S.key = U.query('b') || 'lit';
  window.HQ = { ready: () => S.done, get ctx() { return S.ctx; }, get key() { return S.key; }, show };
  let rt = 0, rw = innerWidth;                                                      // re-fit the numerals when the width changes (not the URL bar)
  window.addEventListener('resize', () => { if (innerWidth === rw) return; rw = innerWidth; clearTimeout(rt); rt = setTimeout(() => fitNums(), 150); });
  run();
  setInterval(() => { if (!document.hidden) run(); }, 120000);
})();
