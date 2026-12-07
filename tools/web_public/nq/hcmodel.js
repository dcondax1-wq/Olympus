// HOLD-OR-CLOSE + MISSED $ + PAYOUT RINGS model (night-holdclose 2026-12-07). Pure functions, no DOM, no fetch: window.HC_MODEL and
// CommonJS (node tests: tests/test_holdclose_cards.py). Owner closed 4 trades by hand on 2026-12-04 for +$111 while holding to the
// bot's target was worth ~+$1,790. This turns the backtest into one plain answer before a hand close.
// Inputs (read only, all already in the PC's status post or on the site):
//   table  nq/holdclose_table.json (research/holdclose/build_table.py): per bot rows {x, n, p_tgt, e_r, give_r} from the 2026 backtest
//          trades (the live rules: picked on 2026 H1, checked on H2), rr_med, rate.y2026.usd_hour ($ per watched session hour)
//   lite   the merged PC post: price (core), "at" (engine/feed_trades: tr = [entry_t, exit_t, dir, qty, entry, stop, target, kind, usd, r];
//          exit_t null = open), "pr" (engine/payout_ready rows), "hd" (tools/pc_report: hc = hand-close $ this month, dn = downtime)
// Never shows an account id: ids become the owner's names (engine/mffu_view.owner_name words), anything else "Account".
(function (root) {
  'use strict';
  const PV = 2;                                    // $ per point per MNQ
  const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
  const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
  const arr = (x) => (Array.isArray(x) ? x : []);
  const usd = (v) => { const n = num(v); return n === null ? '-' : (n < 0 ? '-$' : '$') + Math.abs(Math.round(n)).toLocaleString('en-US'); };
  const sgn = (v) => { const n = num(v); return n === null ? '-' : (n > 0 ? '+' : '') + usd(n); };
  const NAMES = { mffu50k_eval: 'Zlarior 50K', b25k_2: 'Zlarior 25K #2', atlas: 'ATLAS 25K', acct_b: 'ATLAS 25K', rapid: 'Rapid EOD', rapid2: 'Rapid EOD 2', rapid3: 'Rapid EOD 3' };
  function acctName(id) {
    const i = String(id == null ? '' : id).trim().toLowerCase();
    if (!i || /blitz|^acct_?c$/.test(i)) return null;            // BLITZ: paper, never on a public page
    return NAMES[i] || (/atlas/.test(i) ? 'ATLAS' : /rapid/.test(i) ? 'Rapid EOD' : 'Account');
  }
  /** which strategy's table: ATLAS's own account -> atlas, every other account -> lit (Zlarior; a Rapid's lane is not in the row) */
  const botOf = (id) => (/^(atlas|acct_?b)$/i.test(String(id || '').trim()) ? 'atlas' : 'lit');
  function rows(table, bot) {
    const b = isObj(table) && isObj(table.bots) ? table.bots[bot] : null;
    if (!b) return [];
    return arr(b[table.use || 'y2026']).filter((r) => isObj(r) && num(r.x) !== null && num(r.n) > 0).sort((a, c) => a.x - c.x);
  }
  /** the table row for an open R: x > 0 = the highest bucket reached (interpolated to the next), x <= 0 = the lowest bucket at or above it */
  function rowFor(table, bot, x) {
    const R = rows(table, bot), v = num(x);
    if (!R.length || v === null) return null;
    if (v <= 0) {
      const neg = R.filter((r) => r.x <= 0);
      const r = neg.filter((q) => q.x >= v).sort((a, c) => a.x - c.x)[0] || neg[0];
      return r ? { ...r } : null;
    }
    const pos = R.filter((r) => r.x > 0);
    if (!pos.length) return null;
    if (v <= pos[0].x) return { ...pos[0] };
    const top = pos[pos.length - 1];
    if (v >= top.x) return { ...top };
    for (let i = 0; i < pos.length - 1; i++) {
      const a = pos[i], c = pos[i + 1];
      if (v >= a.x && v <= c.x) {
        const f = (v - a.x) / (c.x - a.x), L = (k) => Math.round((a[k] + f * (c[k] - a[k])) * 1000) / 1000;
        return { x: v, n: Math.min(a.n, c.n), p_tgt: L('p_tgt'), e_r: L('e_r'), give_r: L('give_r') };
      }
    }
    return { ...top };
  }
  const pxOf = (lite) => { if (!isObj(lite)) return null; const p = lite.price; return num(p) ?? (isObj(p) ? num(p.px) ?? num(p.last) : null); };
  /** every OPEN bot trade in the post with its numbers: [{name, bot, side, qty, entry, stop, target, px, usdNow, usdTgt, usdStop, rNow, rTgt, be, row, give, verdict}] */
  function openTrades(lite, table) {
    const out = [], px = pxOf(lite), at = isObj(lite) && isObj(lite.at) ? lite.at : null;
    for (const a of arr(at && at.a)) {
      if (!isObj(a)) continue;
      const name = acctName(a.id);
      if (!name) continue;
      for (const tr of arr(a.tr)) {
        if (!Array.isArray(tr) || tr.length < 7 || tr[1] !== null && tr[1] !== undefined) continue;
        const d = +tr[2] >= 0 ? 1 : -1, q = Math.max(1, num(tr[3]) || 1), e = num(tr[4]), st = num(tr[5]), tg = num(tr[6]);
        if (e === null) continue;
        const bot = botOf(a.id), b = isObj(table) && isObj(table.bots) ? table.bots[bot] || {} : {};
        const dS = st === null ? null : d * (st - e), dT = tg === null ? null : d * (tg - e);   // points: stop below 0 = a real risk
        let risk = dS !== null && dS < -0.5 ? -dS : null;
        const be = dS !== null && dS >= -0.5;                     // the stop sits at breakeven or better: R from the target and the usual target R
        if (risk === null && dT !== null && dT > 0 && num(b.rr_med)) risk = dT / num(b.rr_med);
        const usdNow = px === null ? null : d * (px - e) * PV * q, rNow = px === null || !risk ? null : d * (px - e) / risk;
        const t = { name, bot, side: d > 0 ? 'long' : 'short', qty: q, entry: e, stop: st, target: tg, px, be, t_in: num(tr[0]),
          usdNow: usdNow === null ? null : Math.round(usdNow), usdTgt: dT === null ? null : Math.round(dT * PV * q), usdStop: dS === null ? null : Math.round(dS * PV * q),
          rNow: rNow === null ? null : Math.round(rNow * 100) / 100, rTgt: dT === null || !risk ? null : Math.round((dT / risk) * 100) / 100, risk1: risk ? Math.round(risk * PV * q) : null };
        t.row = rNow === null ? null : rowFor(table, bot, rNow);
        t.give = t.row && t.risk1 ? Math.round(t.row.give_r * t.risk1) : null;      // + = closing now gives this up on average
        t.verdict = t.give === null ? 'No live price yet: hold unless the bot itself says close.'
          : t.give > 0 ? `HOLD. Closing now gives up about ${usd(t.give)} on average (the bot's own exit made more from here in the 2026 backtest).`
          : `About even: closing now ${usd(-t.give)} ahead of the average from here. Still, the target pays ${usd(t.usdTgt)} ${Math.round((t.row.p_tgt || 0) * 100)}% of the time.`;
        out.push(t);
      }
    }
    return out;
  }
  /** this month's hand-close cost from the post ("hd".hc = [settled $, open $, n]) or the site's business/handclose.json totals */
  function handMonth(lite, hcDoc) {
    const h = isObj(lite) && isObj(lite.hd) ? lite.hd.hc : null;
    if (Array.isArray(h) && num(h[0]) !== null) return { cost: num(h[0]), open: num(h[1]) || 0, n: num(h[2]) || 0, src: 'pc' };
    const t = isObj(hcDoc) && isObj(hcDoc.totals) ? hcDoc.totals.month || null : null;
    if (isObj(t)) return { cost: num(t.cost) || 0, open: num(t.open_cost) || 0, n: num(t.n) || 0, src: 'site' };
    return null;
  }
  const handLine = (m) => !m ? 'Hand-close cost this month: no hand closes recorded yet.'
    : `Hand-close cost this month: ${m.cost + m.open > 0 ? '-' + usd(m.cost + m.open) : '+' + usd(-(m.cost + m.open)) + ' (your closes beat the bot)'} over ${m.n} close${m.n === 1 ? '' : 's'}${m.open ? ' (incl. ' + usd(Math.abs(m.open)) + ' still open)' : ''}.`;
  /** $ per watched session hour for the accounts the PC reports (pr rows: ATLAS -> atlas, Rapid -> both lanes, else lit) */
  function hourRate(lite, table) {
    const r = (b) => (isObj(table) && isObj(table.bots) && isObj(table.bots[b]) && isObj(table.bots[b].rate) && isObj(table.bots[b].rate.y2026) ? num(table.bots[b].rate.y2026.usd_hour) || 0 : 0);
    const pr = arr(isObj(lite) && isObj(lite.pr) ? lite.pr.a : null).filter(isObj);
    if (!pr.length) return { per_h: r('lit') + r('atlas'), n: 0, assumed: true };
    let s = 0;
    for (const a of pr) { const n = String(a.nm || ''); s += /atlas/i.test(n) ? r('atlas') : /rapid/i.test(n) ? r('lit') + r('atlas') : r('lit'); }
    return { per_h: Math.round(s * 100) / 100, n: pr.length, assumed: false };
  }
  /** MISSED $: "hd".dn = {m, win_h, off_h, bot_h, feed_h, ref} (engine/uptime.month_down + order problems) -> the card's numbers */
  function missed(lite, table) {
    const dn = isObj(lite) && isObj(lite.hd) && isObj(lite.hd.dn) ? lite.hd.dn : null;
    if (!dn) return null;
    const off = num(dn.off_h) || 0, bot = num(dn.bot_h) || 0, feed = num(dn.feed_h) || 0, h = Math.round((off + bot + feed) * 10) / 10;
    const rt = hourRate(lite, table);
    return { month: String(dn.m || ''), hours: h, off, bot, feed, win: num(dn.win_h), ref: num(dn.ref) || 0, per_h: rt.per_h, n: rt.n,
      usd: Math.round(h * rt.per_h), line: `Downtime this month: ${h} h in session, ~${usd(h * rt.per_h)} of expected bot P&L missed.` };
  }
  const plan = (nm) => (/50\s*K/i.test(String(nm)) ? 50 : 25);
  /** PAYOUT RINGS from "pr": funded -> $ to the next payout (nx, else parsed from the line), eval -> $ to pass (ps) */
  function rings(lite) {
    const out = [];
    for (const a of arr(isObj(lite) && isObj(lite.pr) ? lite.pr.a : null)) {
      if (!isObj(a) || /blitz/i.test(String(a.nm || ''))) continue;
      const ln = String(a.ln || ''), nm = String(a.nm || 'Account').replace(/[\x00-\x1f<>]/g, '').slice(0, 40);
      if (a.s === 'funded') {
        const m = /payout #(\d+) \((\$[\d,]+)[^)]*\) at (\$[\d,]+) profit: (?:(\$[\d,]+) to go|REACHED)/.exec(ln);
        const p$ = (s) => (s ? +String(s).replace(/[$,]/g, '') : null);
        const ask = m ? p$(m[2]) : null, goal = m ? p$(m[3]) : null;
        const left = num(a.nx) ?? (m ? (m[4] ? p$(m[4]) : 0) : null);
        if (left === null) continue;
        const done = goal ? Math.max(0, Math.min(1, (goal - left) / goal)) : left === 0 ? 1 : null;
        out.push({ name: nm, kind: 'payout', n: m ? +m[1] : (num(a.pn) || 0) + 1, ask, goal, left, done, ready: left === 0,
          text: left === 0 ? `${nm}: payout${ask ? ' of ' + usd(ask) : ''} REACHED` : `${nm}: ${usd(left)} to the ${m && +m[1] > 1 ? 'next' : 'first'}${ask ? ' ' + usd(ask) : ''} payout`, lv: a.lv });
      } else if (num(a.ps) !== null) {
        const goal = plan(nm) === 50 ? 3000 : 1500, left = Math.max(0, num(a.ps));
        out.push({ name: nm, kind: 'pass', ask: null, goal, left, done: Math.max(0, Math.min(1, (goal - left) / goal)), ready: left === 0,
          text: left === 0 ? `${nm}: target REACHED` : `${nm}: ${usd(left)} to pass the eval`, lv: a.lv });
      }
    }
    return out.sort((a, b) => (a.kind === b.kind ? a.left - b.left : a.kind === 'payout' ? -1 : 1)).slice(0, 6);
  }
  const API = { PV, usd, sgn, acctName, botOf, rows, rowFor, pxOf, openTrades, handMonth, handLine, hourRate, missed, rings };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  root.HC_MODEL = API;
})(typeof window !== 'undefined' ? window : globalThis);
