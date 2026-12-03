// P&L CALENDAR PAGE core (h6-pnlcal 2026-12-02). Pure (node-tested: tests/test_pnl_page.py): no DOM, no fetch.
// Three sources, per account per CME session day, best first:
//   "nt"   NinjaTrader's own realized $ today (the post's core "nt" block: [l4, id, p, u, c, r, dt]; r = RealizedProfitLoss today)
//   "bot"  the bot's own fills (ext "at": newest trades per real account; engine/feed_trades) for days the weekly file has not closed
//   "book" week_review.json (tools/week_review.py: every live trade per account, per week, built in the site build)
// "bot" and "book" are the bot's record (an ESTIMATE of the broker's $); only "nt" is the broker's number. Paper / BLITZ never read.
import { cmeDay, monthGrid, stats, usd } from './pnlcal.js';

const isObj = (x) => x !== null && typeof x === 'object' && !Array.isArray(x);
const okN = (x) => typeof x === 'number' && Number.isFinite(x);
const r2 = (v) => Math.round(v * 100) / 100;
const PAPER = /blitz|acct_c|cloud|paper|backtest/i;
// week_review.json ids -> the PC account ids the feed uses (tools/week_review.py ACCOUNTS "feed")
export const WR_TO_PC = { z50k: 'mffu50k_eval', z25k2: 'b25k_2', rapid: 'rapid', rapid2: 'rapid2', rapid3: 'rapid3', atlas25: 'atlas' };
export const NT_FRESH_S = 1800;          // an "nt" row older than 30 min is not today's truth any more
export const SRC_WORD = { nt: 'NinjaTrader', bot: 'estimate (bot fills)', book: 'estimate (bot record)' };

function names(wr, lite) {
  const nm = new Map();
  for (const w of (isObj(wr) && Array.isArray(wr.weeks) ? wr.weeks : [])) for (const a of (Array.isArray(w.accounts) ? w.accounts : [])) {
    if (isObj(a) && a.id && a.name) nm.set(WR_TO_PC[a.id] || String(a.id), String(a.name).slice(0, 28));
  }
  const mf = isObj(lite) && isObj(lite.mf) && Array.isArray(lite.mf.a) ? lite.mf.a : [];
  for (const r of mf) if (isObj(r) && r.id && r.nm) nm.set(String(r.id), String(r.nm).slice(0, 28));
  return nm;
}
const hm = (t) => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(new Date(t * 1000)); } catch (_) { return ''; } };

/** { accts: [{id, name}], per: Map(id -> Map(day -> {usd, n, src, trades})), cut, ntDay } */
export function build(wr, lite, nowS) {
  const now = okN(nowS) ? nowS : Date.now() / 1000;
  const nm = names(wr, lite), per = new Map();
  const cell = (id, d) => { if (!per.has(id)) per.set(id, new Map()); const m = per.get(id); if (!m.has(d)) m.set(d, { usd: 0, n: 0, src: 'book', trades: [] }); return m.get(d); };
  // 1. the weekly file (closed days)
  const cut = isObj(wr) && typeof wr.today === 'string' ? wr.today : '';
  for (const w of (isObj(wr) && Array.isArray(wr.weeks) ? wr.weeks : [])) for (const a of (Array.isArray(w.accounts) ? w.accounts : [])) {
    if (!isObj(a) || !a.id || PAPER.test(String(a.id))) continue;
    const id = WR_TO_PC[a.id] || String(a.id);
    for (const t of (Array.isArray(a.trades) ? a.trades : [])) {
      if (!isObj(t) || !okN(t.usd) || typeof t.day !== 'string' || (t.mode && t.mode !== 'live')) continue;
      const c = cell(id, t.day);
      c.usd = r2(c.usd + t.usd); c.n++;
      c.trades.push({ t: okN(t.in_t) ? t.in_t : 0, when: t.in_hm || '', side: t.side || '', qty: t.qty, exit: t.exit || 'closed', usd: t.usd, r: okN(t.r) ? t.r : null, bot: t.bot || '' });
    }
  }
  // 2. the bot's newest fills: a day the weekly file has not closed (>= its build day) or does not hold
  const at = isObj(lite) && isObj(lite.at) && Array.isArray(lite.at.a) ? lite.at.a : [];
  for (const a of at) {
    if (!isObj(a) || !a.id || PAPER.test(String(a.id))) continue;
    const id = String(a.id), fresh = new Map();
    for (const r of (Array.isArray(a.tr) ? a.tr : [])) {
      if (!Array.isArray(r) || !okN(+r[0]) || r[1] == null || !okN(+r[1]) || !okN(r[8])) continue;
      const d = cmeDay(+r[1]);
      const ka = +r[3] === 1 && +r[1] - +r[0] <= 600 && r[8] === 0;          // keep-alive: 1 contract, <= 10 min, $0
      if (ka) continue;
      if (!fresh.has(d)) fresh.set(d, []);
      fresh.get(d).push({ t: +r[0], when: hm(+r[0]), side: +r[2] === -1 ? 'SHORT' : 'LONG', qty: r[3], exit: r[7] || 'closed', usd: r[8], r: okN(r[9]) ? r[9] : null, bot: '' });
    }
    for (const [d, list] of fresh) {
      const have = per.get(id) && per.get(id).get(d);
      if (have && cut && d < cut) continue;                                    // the weekly file closed that day: keep it
      const c = cell(id, d);
      c.usd = r2(list.reduce((s, t) => s + t.usd, 0)); c.n = list.length; c.src = 'bot'; c.trades = list;
    }
  }
  // 3. NinjaTrader's realized $ today (fresh rows only)
  let ntDay = null;
  const nt = isObj(lite) && isObj(lite.nt) && Array.isArray(lite.nt.a) ? lite.nt : null;
  if (nt && okN(+nt.t) && now - +nt.t <= NT_FRESH_S) {
    for (const row of nt.a) {
      if (!Array.isArray(row) || !row[1] || PAPER.test(String(row[1])) || !okN(row[5])) continue;
      const age = okN(row[6]) ? row[6] : 0;
      if (age > 600) continue;
      const d = cmeDay(+nt.t - age), id = String(row[1]);
      const have = per.get(id) && per.get(id).get(d);
      if (!have && row[5] === 0) continue;                                     // nothing traded, nothing to say
      const c = cell(id, d);
      c.usd = r2(row[5]); c.src = 'nt'; ntDay = d;
      if (!c.n && c.usd !== 0) c.n = 1;                                        // a realized $ means at least one trade closed
    }
  }
  const ids = [...per.keys()].filter((id) => [...per.get(id).values()].some((v) => v.n > 0 || v.usd !== 0));
  const accts = ids.map((id) => ({ id, name: nm.get(id) || (id === 'atlas' ? 'ATLAS' : id) })).sort((a, b) => a.name.localeCompare(b.name));
  return { accts, per, cut, ntDay };
}

/** Map(day -> {usd, n, ka, src, by: [{id, name, usd, n, src, trades}]}) for one account id or 'all' (shape pnlcal.stats / monthGrid read) */
export function days(B, sel) {
  const out = new Map();
  for (const a of B.accts) {
    if (sel !== 'all' && sel !== a.id) continue;
    for (const [d, v] of B.per.get(a.id)) {
      if (!(v.n > 0 || v.usd !== 0)) continue;
      const r = out.get(d) || { usd: 0, n: 0, ka: 0, src: 'nt', by: [] };
      r.usd = r2(r.usd + v.usd); r.n += v.n; r.by.push({ id: a.id, name: a.name, usd: v.usd, n: v.n, src: v.src, trades: v.trades.slice().sort((x, y) => x.t - y.t) });
      if (v.src !== 'nt') r.src = 'est';                                       // a day is "NinjaTrader" only when every account's $ is
      out.set(d, r);
    }
  }
  return out;
}

/** each week row of the month grid: {from, to, usd, n, traded} (only days of this month count) */
export function weeks(ym, D) {
  return monthGrid(ym, D).map((wk) => {
    const mine = wk.filter((c) => c.inMonth);
    const vals = mine.map((c) => c.v).filter(Boolean);
    return { from: mine[0].day, to: mine[mine.length - 1].day, usd: r2(vals.reduce((s, v) => s + v.usd, 0)), n: vals.reduce((s, v) => s + v.n, 0), traded: vals.length };
  }).filter((w) => w.from);
}

/** the month card numbers: pnlcal.stats + the month's estimate share */
export function month(ym, D) {
  const s = stats(ym, D);
  const est = [...D.entries()].some(([d, v]) => d.startsWith(ym) && v.src !== 'nt');
  return { ...s, est };
}

export { usd, monthGrid, cmeDay };
