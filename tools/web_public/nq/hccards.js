// HOLD-OR-CLOSE cockpit + MISSED $ + PAYOUT RINGS on the NQ home (night-holdclose 2026-12-07). Classic script, self-mounting on
// <section id="hcCard">, <section id="payRing">, <section id="missCard"> (each stays hidden until it has something true to show).
// Model: hcmodel.js (window.HC_MODEL). Data: the PC post the page already has (window.NQ_FEED, else PC_FEED.fetchLatest) + GET
// ./holdclose_table.json + ../business/handclose.json. GET only, textContent only, sends nothing; the "Close anyway" path never closes
// anything itself: it shows where to close (Remote Flatten / the PC's private Control page), after a second deliberate hold.
(function (root) {
  'use strict';
  const S = { lite: null, table: null, hc: null };
  const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
  const M = () => root.HC_MODEL;
  const pct = (p) => (p == null ? '-' : Math.round(p * 100) + '%');
  const kv = (k, v, tone) => { const d = el('div', 'hc-kv' + (tone ? ' ' + tone : '')); d.append(el('span', null, k), el('b', null, v)); return d; };

  // ------------------------------------------------------------------ 1. hold or close
  function holdBtn(label, ms, onDone) {          // a deliberate hold (1.5 s): a stray tap does nothing
    const b = el('button', 'hc-hold'); b.type = 'button';
    const fill = el('span', 'hc-fill'), t = el('span', 'hc-ht', label); b.append(fill, t);
    let tm = null;
    const stop = () => { clearTimeout(tm); tm = null; b.classList.remove('on'); };
    const go = (e) => { e.preventDefault(); if (tm) return; b.classList.add('on'); tm = setTimeout(() => { stop(); onDone(); }, ms); };
    b.addEventListener('pointerdown', go); b.addEventListener('pointerup', stop); b.addEventListener('pointerleave', stop); b.addEventListener('pointercancel', stop);
    b.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') go(e); }); b.addEventListener('keyup', stop);
    b.style.setProperty('--hold', ms + 'ms');
    return b;
  }
  function closeSteps(box, t) {
    box.textContent = '';
    box.append(el('p', 'hc-warn', `You chose to close ${t.name} by hand${t.give > 0 ? `, giving up about ${M().usd(t.give)} on average` : ''}. This page cannot close it; do it in ONE of these:`));
    const ol = el('ol', 'hc-steps');
    const a = el('a', null, 'Remote control > Flatten'); a.href = '../#/remote';
    const li1 = el('li'); li1.append(a, document.createTextNode(' (it shows these numbers again, then the PC closes within ~1 min)'));
    ol.append(li1, el('li', null, 'The PC\'s private page /add-account/ > Control > Flatten (Tailscale)'), el('li', null, 'NinjaTrader > Positions > Close'));
    box.append(ol, el('p', 'hc-n', 'Every hand close is counted on Business > Hand-close cost against what the bot would have made.'));
  }
  function tradeCard(t) {
    const c = el('article', 'hc-tr');
    const h = el('div', 'hc-trh');
    h.append(el('b', null, `${t.name} · ${t.side} ${t.qty} MNQ`), el('span', 'hc-chip ' + (t.usdNow == null ? '' : t.usdNow >= 0 ? 'up' : 'dn'), t.usdNow == null ? 'no price' : `${M().sgn(t.usdNow)} now${t.rNow != null ? ' (' + (t.rNow > 0 ? '+' : '') + t.rNow + 'R)' : ''}`));
    const g = el('div', 'hc-grid');
    g.append(kv('Open P&L now', t.usdNow == null ? '-' : M().sgn(t.usdNow), t.usdNow >= 0 ? 'up' : 'dn'), kv('At the target', t.usdTgt == null ? '-' : M().sgn(t.usdTgt), 'gold'),
      kv(t.be ? 'At the stop (moved to BE+)' : 'At the stop', t.usdStop == null ? '-' : M().sgn(t.usdStop), t.usdStop >= 0 ? 'up' : 'dn'),
      kv('Target hit from here', t.row ? `${pct(t.row.p_tgt)} of ${t.row.n}` : '-', 'vio'));
    const v = el('p', 'hc-verdict ' + (t.give > 0 ? 'hold' : 'even'), t.verdict);
    const give = el('p', 'hc-give', t.row == null ? '' : `From: the 2026 backtest, ${t.bot === 'atlas' ? 'ATLAS' : 'Zlarior/LIT'}, ${t.row.n} trades that were at ${t.rNow > 0 ? '+' : ''}${t.rNow}R open; average from there ${t.row.e_r}R.`);
    const act = el('div', 'hc-act'), out = el('div', 'hc-out');
    const keep = el('button', 'hc-keep', 'HOLD: let the bot finish'); keep.type = 'button';
    keep.onclick = () => { out.textContent = ''; out.append(el('p', 'hc-ok', 'Good. The bot keeps its stop, breakeven and target; it closes by itself at 15:55 ET at the latest.')); };
    const want = el('button', 'hc-want', 'I still want to close'); want.type = 'button';
    want.onclick = () => {
      out.textContent = '';
      out.append(el('p', 'hc-warn', `Second check: closing now = ${t.usdNow == null ? '?' : M().sgn(t.usdNow)} banked instead of the bot's ${M().sgn(t.usdTgt)} target (${pct(t.row && t.row.p_tgt)} of the time from here) or ${M().sgn(t.usdStop)} stop.`),
        holdBtn('Hold 1.5 s: close anyway', 1500, () => closeSteps(out, t)));
    };
    act.append(keep, want);
    c.append(h, g, v, give, act, out);
    return c;
  }
  function drawHold(box) {
    const m = M(); if (!m || !S.table) return;
    const T = m.openTrades(S.lite, S.table), hm = m.handMonth(S.lite, S.hc);
    box.textContent = '';
    const head = el('div', 'hc-h'); head.append(el('h2', null, 'Hold or close?'), el('span', 'hc-chip ' + (T.length ? 'live' : ''), T.length ? T.length + ' open' : 'flat'));
    box.append(head);
    const hl = el('p', 'hc-month ' + (hm && hm.cost + hm.open > 0 ? 'dn' : ''), m.handLine(hm)); box.append(hl);
    if (T.length) T.forEach((t) => box.append(tradeCard(t)));
    else {
      const r1 = m.rowFor(S.table, 'lit', 1), r0 = m.rowFor(S.table, 'lit', 0.5);
      box.append(el('p', 'hc-n', 'No open bot trade right now. When one is open, this card shows its $ now, at the target and at the stop, and what a hand close gives up.'));
      if (r1) box.append(el('p', 'hc-fact', `Zlarior (LIT), 2026 backtest: from +1R open, ${pct(r1.p_tgt)} still reached the target and holding made ~${r1.give_r}R more than closing; from +0.5R, ${pct(r0 && r0.p_tgt)}. Target hits are ~12% of trades but ~87% of the winning $.`));
    }
    const pxT = S.lite && S.lite.t ? new Date(+S.lite.t * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : null;
    box.append(el('p', 'hc-n', `Price from the PC's report${pxT ? ' at ' + pxT : ''} (about every 15 minutes). Odds: ${String(S.table.note || '').replace('The phone uses the 2026 rows (the live rules were picked on 2026 Jan-Jun and checked on Jul-Oct: h2 = that check alone).', 'the 2026 backtest (rules picked on Jan-Jun, checked on Jul-Oct).').replace(' (rows all)', '')}`));
    box.hidden = false;
  }

  // ------------------------------------------------------------------ 2. payout rings
  const NS = 'http://www.w3.org/2000/svg';
  function ring(r) {
    const w = el('div', 'pr-ring' + (r.ready ? ' ready' : '') + (r.kind === 'pass' ? ' pass' : ''));
    const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 120 120'); s.setAttribute('aria-hidden', 'true');
    const C = 2 * Math.PI * 50, f = r.done == null ? 0 : r.done;
    const bg = document.createElementNS(NS, 'circle'); bg.setAttribute('cx', 60); bg.setAttribute('cy', 60); bg.setAttribute('r', 50); bg.setAttribute('class', 'pr-bg');
    const fg = document.createElementNS(NS, 'circle'); fg.setAttribute('cx', 60); fg.setAttribute('cy', 60); fg.setAttribute('r', 50); fg.setAttribute('class', 'pr-fg');
    fg.setAttribute('stroke-dasharray', `${(C * f).toFixed(1)} ${C.toFixed(1)}`); fg.setAttribute('transform', 'rotate(-90 60 60)');
    s.append(bg, fg);
    const mid = el('div', 'pr-mid'); mid.append(el('b', null, r.ready ? 'READY' : M().usd(r.left)), el('span', null, r.ready ? (r.kind === 'pass' ? 'passed' : 'ask it') : r.kind === 'pass' ? 'to pass' : 'to go'));
    const box = el('div', 'pr-dial'); box.append(s, mid);
    w.append(box, el('p', 'pr-txt', r.text));
    w.setAttribute('role', 'img'); w.setAttribute('aria-label', r.text);
    return w;
  }
  function drawRings(box) {
    const m = M(); if (!m) return;
    const R = m.rings(S.lite);
    if (!R.length) { box.hidden = true; return; }
    box.textContent = '';
    const h = el('div', 'hc-h'); h.append(el('h2', null, 'Payout countdown'), el('span', 'hc-chip', 'from the PC'));
    const g = el('div', 'pr-rings'); R.forEach((r) => g.append(ring(r)));
    box.append(h, g, el('p', 'hc-n', 'MFFU\'s own rules (engine/payout_ready): profit above the buffer, traded days and the best-day share; the ring = profit made toward that payout line.'));
    box.hidden = false;
  }

  // ------------------------------------------------------------------ 3. missed $
  function drawMiss(box) {
    const m = M(); if (!m || !S.table) return;
    const x = m.missed(S.lite, S.table);
    if (!x) { box.hidden = true; return; }
    box.textContent = '';
    const h = el('div', 'hc-h'); h.append(el('h2', null, 'Missed $'), el('span', 'hc-chip ' + (x.hours > 0 ? 'dn' : 'up'), x.month || 'this month'));
    const big = el('p', 'ms-big'); big.append(el('b', null, x.hours > 0 ? '~' + m.usd(x.usd) : '$0'), el('span', null, ` missed · ${x.hours} h down in session`));
    const g = el('div', 'hc-grid');
    g.append(kv('PC silent / off', x.off + ' h', x.off ? 'dn' : ''), kv('Bot stopped', x.bot + ' h', x.bot ? 'dn' : ''), kv('NinjaTrader feed down', x.feed + ' h', x.feed ? 'dn' : ''), kv('Order problems', String(x.ref), x.ref ? 'dn' : ''));
    box.append(h, big, g, el('p', 'hc-n', `Method: hours inside the bot's window (weekdays 01:30-16:30 ET) when the PC was silent, the bot was not running or NinjaTrader's bars were stale (the PC's own uptime log), times the 2026 backtest's average $ per session hour at its live sizing ($${x.per_h}/h for ${x.n || 'the'} account${x.n === 1 ? '' : 's'} reporting). An estimate, not a ledger.`));
    box.hidden = false;
  }

  function draw(lite) {
    if (lite) S.lite = lite;
    const a = document.getElementById('hcCard'), b = document.getElementById('payRing'), c = document.getElementById('missCard');
    try { if (a) drawHold(a); } catch (_) { /* keeps the page */ }
    try { if (b) drawRings(b); } catch (_) { /* keeps the page */ }
    try { if (c) drawMiss(c); } catch (_) { /* keeps the page */ }
  }
  function start() {
    if (!document.getElementById('hcCard') && !document.getElementById('payRing') && !document.getElementById('missCard')) return;
    const get = (u) => fetch(u, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    Promise.all([get('holdclose_table.json'), get('../business/handclose.json')]).then(([t, h]) => { S.table = isObj(t) ? t : null; S.hc = isObj(h) ? h : null; draw(null); });
    const NQF = root.NQ_FEED;
    try { if (NQF && NQF.cached) draw(NQF.cached()); } catch (_) { /* none */ }
    try { if (NQF && NQF.on) NQF.on((l) => { if (l) draw(l); }); } catch (_) { /* none */ }
    const F = root.PC_FEED;
    if (!NQF && F && F.fetchLatest) F.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href }).then((l) => { if (l) draw(l); }).catch(() => {});
  }
  if (typeof document === 'undefined') return;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})(typeof window !== 'undefined' ? window : globalThis);
