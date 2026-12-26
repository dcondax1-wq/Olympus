// PAYOUT TRACKER core (h6-payouts 2026-12-02). Pure: no DOM, no fetch (node-tested: tests/test_payouts_page.py).
// Builder rules come from the payout coach (business/payoutcoach.js = engine/payout_coach.py), handed in; Rapid EOD funded rules
// from docs/ACCOUNT_RULES.md section 5 (daily, $500 min, no max, $1,100 buffer, no consistency, 90% split, $250 net since the last).
// Data, read only: the PC's public post: board cards (balance / profit, NinjaTrader's numbers when src "nt"), accounts[].eval,
// mf.a[] (nm, sd, td traded days, bd best day, lt last trade, f = {cp, bd, cd, ef, pn, mr, st, ft, pt, fm}); business/accounts.json
// for the plan (stage, an optional funded.payouts [{day, usd}] history). A field the PC did not send is named, never made up.
// day-1218-themes: with no PC post at all (a fresh phone while the PC is off past ntfy's 12 h, on purpose Fri-Sun) fromBoard() reads the
// last PC report the site published (board/board.json, the Board's privacy-safe copy) into the same shape, marked snap: money only, read only.
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const arr = (x) => (Array.isArray(x) ? x : []);
const r2 = (v) => Math.round(v * 100) / 100;
export const usd = (v) => { const n = num(v); return n === null ? '–' : (n < 0 ? '-$' : '$') + Math.abs(Math.round(n)).toLocaleString('en-US'); };
const day = (s) => (typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s) ? s : null);

export const RAPID = { label: 'Rapid EOD 25K', start: 25000, buffer: 1100, pay_min: 500, pay_max: null, split: 0.9, since_last: 250 };
export const EVAL = { builder50k: { label: 'Builder 50K', start: 50000, target: 3000, min_days: 1, cons: null },
                      builder25k: { label: 'Builder 25K', start: 25000, target: 1500, min_days: 1, cons: null },
                      rapid: { label: 'Rapid EOD 25K', start: 25000, target: 1500, min_days: 4, cons: 0.3 } };

function planOf(...txt) {
  const t = txt.filter(Boolean).join(' ');
  if (/rapid/i.test(t)) return 'rapid';
  if (/50\s*K/i.test(t)) return 'builder50k';
  return 'builder25k';
}

function bizRows(biz) { return arr(isObj(biz) ? biz.accounts : null).filter(isObj); }
// not a real account (hidden / paper / cloud): one pattern for every filter below (the public-site guard counts each mention)
const NOT_REAL = /blitz|acct_c|cloud|paper/i;

/** every real account the post knows: {id, name, stage, plan, card, acc, row, biz} (BLITZ / paper / cloud left out) */
export function accounts(lite, biz) {
  const L = isObj(lite) ? lite : {}, board = isObj(L.board) ? L.board : {};
  const rows = arr(isObj(L.mf) ? L.mf.a : null).filter(isObj), plan = bizRows(biz);
  const ids = [];
  const add = (id) => { if (id && !ids.includes(id) && !NOT_REAL.test(id)) ids.push(id); };
  rows.forEach((r) => add(String(r.id || '')));
  arr(L.accounts).forEach((a) => { if (isObj(a) && a.source !== 'cloud' && a.source !== 'pc_blitz') add(String(a.id || '')); });
  if (isObj(board.atlas)) add('atlas');
  return ids.map((id) => {
    const row = rows.find((r) => r.id === id) || {};
    const acc = arr(L.accounts).find((a) => isObj(a) && a.id === id) || null;
    const card = id === 'atlas' ? (isObj(board.atlas) ? board.atlas : null) : (id === 'mffu50k_eval' && isObj(board.lit) ? board.lit : null);
    const b = plan.find((p) => arr(p.pc).includes(id)) || null;
    const funded = isObj(row.f) || /funded/i.test(String((card && card.status) || '')) || /funded/i.test(String(row.nm || ''))
      || (acc && isObj(acc.eval) && /funded/i.test(String(acc.eval.status || acc.kind || ''))) || /funded/i.test(String((b && b.stage) || ''));
    const pk = planOf(b && b.plan, card && card.plan, acc && acc.plan, row.nm, id);
    const name = String(row.nm || (b && b.name) || (card && card.name) || (acc && acc.snap && acc.name) || id).slice(0, 30);
    return { id, name, stage: funded ? 'funded' : 'eval', plan: pk, card, acc, row, biz: b };
  });
}

/** MFFU-style profit (from $0) and where it came from */
function profitOf(a, P) {
  const c = a.card, ev = a.acc && isObj(a.acc.eval) ? a.acc.eval : null;
  const src = (c && c.src) || (a.acc && a.acc.src) || null;
  if (c && num(c.profit) !== null) return { p: num(c.profit), src };
  const bal = num(c && c.balance) ?? num(ev && ev.balance);
  if (bal !== null) return { p: bal < P.start / 2 ? bal : r2(bal - P.start), src };
  const eq = arr(a.row.eq).map(num).filter((x) => x !== null);
  if (eq.length) return { p: eq[eq.length - 1], src: 'bot' };
  return { p: null, src: null };
}

function history(a) {
  const f = isObj(a.row.f) ? a.row.f : {};
  const list = arr(a.biz && isObj(a.biz.funded) ? a.biz.funded.payouts : null).filter((x) => isObj(x) && day(x.day) && num(x.usd) !== null)
    .map((x) => ({ day: x.day, usd: num(x.usd), note: String(x.note || '').slice(0, 60) })).sort((x, y) => (x.day < y.day ? 1 : -1));
  return { n: num(f.pn) ?? list.length, paid: num(f.pt), list };
}

/** one funded account's payout card */
export function funded(a, coach, today) {
  const f = isObj(a.row.f) ? a.row.f : {};
  const missing = [];
  if (a.plan === 'rapid') {
    const P = RAPID, { p, src } = profitOf(a, P);
    if (p === null) missing.push('the balance');
    const above = p === null ? null : r2(p - P.buffer);
    const can = above !== null && above >= P.pay_min ? above : 0;
    return { id: a.id, name: a.name, kind: 'funded', plan: P.label, src, profit: p, buffer: P.buffer, line: P.buffer + P.pay_min, cons: null, cons_rule: 'no consistency rule',
      days: num(f.cd), days_need: null, earliest: day(f.ef), request: can, to_you: r2(can * P.split), split: P.split, max: null,
      verdict: can > 0 ? 'ready' : 'not_yet', why: can > 0 ? [] : [p === null ? 'the PC has not sent the balance' : `${usd(P.buffer + P.pay_min - p)} more profit (buffer ${usd(P.buffer)} + minimum ${usd(P.pay_min)})`],
      history: history(a), missing, snap: !!(a.acc && a.acc.snap), note: 'Rapid EOD: daily payouts, no max, 90% to you; each later one needs $250 made since the last.' };
  }
  const P = coach && coach.PLANS ? coach.PLANS[a.plan] : null;
  if (!P) return { id: a.id, name: a.name, kind: 'funded', plan: a.plan, verdict: 'no_coach', why: ['The payout coach did not load.'], history: history(a), missing: [] };
  if (a.acc && a.acc.snap) return snapFunded(a, P);
  const { p, src } = profitOf(a, P);
  if (p === null) missing.push('the balance');
  if (num(f.cd) === null) missing.push('days traded this cycle');
  if (num(f.bd) === null) missing.push('the best day');
  const bal = p === null ? null : P.start + p;
  // find-site-payline 2026-12-02: before the first payout (pn 0) the cycle starts at the funded start, so the cycle profit follows the
  // balance (NinjaTrader's when engine/nt_money laid it over), never the bot's book f.cp ($401 while NinjaTrader said $883)
  const st = { balance: bal, cycle_start_balance: bal !== null && num(f.cp) !== null && num(f.pn) > 0 ? bal - num(f.cp) : null, best_day: num(f.bd), cycle_days: num(f.cd),
               first_trade: day(f.ft), last_trade: day(a.row.lt), payouts_n: num(f.pn), eligible_from: day(f.ef), first_at_min: !!f.fm };
  const c = coach.coach(st, a.plan, today);
  if (!c.ok) return { id: a.id, name: a.name, kind: 'funded', plan: P.label, src, verdict: 'no_data', why: [c.text], history: history(a), missing };
  return { id: a.id, name: a.name, kind: 'funded', plan: P.label, src, profit: c.profit, buffer: P.buffer, line: c.plan_line, line_min: P.buffer + P.pay_min,
    cons: c.best_pct, cons_ok: c.cons_ok, cons_rule: 'best day ≤ 50% of the cycle', cycle_profit: c.cycle_profit, best_day: c.best_day,
    days: c.cycle_days, days_need: c.cycle_days_need, earliest: c.eligible_from, request: c.request_today, to_you: c.to_you, split: P.split, max: P.pay_max,
    verdict: c.status, why: c.why.slice(), sentence: c.text, trade_by: c.trade_by, idle_left: c.idle_left, idle_days: c.idle_days, first_at_min: c.first_at_min,
    payouts_left: Math.max(0, P.max_payouts - c.payouts_n), history: history(a), missing };
}

/** a Builder funded card from the last published PC report (snap): the profit and the payout line only. The report carries no days this cycle,
 *  best day or first trade, so the coach is not run on made-up zeros: those fields are named as missing and nothing can be asked from here. */
function snapFunded(a, P) {
  const { p, src } = profitOf(a, P), h = history(a), n = num(h.n) || 0;
  const first = n === 0;                                   // owner 2026-11-23: the first payout at MFFU's minimum, then the max request
  const line = P.buffer + (first ? P.pay_min : P.pay_max), short = p === null ? null : r2(Math.max(0, line - p));
  const verdict = p === null ? 'no_data' : short > 0 ? 'not_yet' : 'check';
  const why = p === null ? ['the last PC report has no balance'] : short > 0
    ? [`${usd(short)} more profit to the ${usd(line)} line (buffer ${usd(P.buffer)} + ${first ? 'the first payout at the minimum ' + usd(P.pay_min) : 'the max request ' + usd(P.pay_max)})`]
    : ["over the line in the last report: the days this cycle and the 50% best-day rule come with the PC's next post"];
  return { id: a.id, name: a.name, kind: 'funded', plan: P.label, src, snap: true, profit: p, buffer: P.buffer, line, line_min: P.buffer + P.pay_min, first_at_min: first,
    cons: null, cons_rule: 'best day ≤ 50% of the cycle', days: null, days_need: P.cycle_days, earliest: null, request: 0, to_you: 0, split: P.split, max: P.pay_max,
    verdict, why, sentence: verdict === 'not_yet' ? `Not yet: need ${usd(short)} more.` : verdict === 'check' ? 'Over the line in the last PC report: check the days and the best day on MFFU first.' : '',
    payouts_left: Math.max(0, P.max_payouts - n), history: h, missing: (p === null ? ['the balance'] : []).concat(['days traded this cycle', 'the best day']) };
}

/** the trades on file (trading/trades.json, src "live") since the account was funded: days, first day, best day. null = nothing on file. */
export function onFile(file, since, ak = 'atlas25f') {
  const by = {};
  for (const r of isObj(file) && Array.isArray(file.trades) ? file.trades : []) if (isObj(r) && r.src === 'live' && r.ak === ak && r.day > since && num(r.usd) !== null) by[r.day] = r2((by[r.day] || 0) + r.usd);
  const d = Object.keys(by).sort(); if (!d.length) return null;
  const best = d.reduce((a, x) => (by[x] > by[a] ? x : a), d[0]);
  return { days: d.length, first: d[0], best_day: Math.max(0, by[best]), best_on: best, need: r2(Math.max(0, by[best]) * 2) };
}
/** one eval's pass card: $ to pass, days traded, progress 0..1, the Rapid's 30% rule */
export function evalCard(a) {
  const E = EVAL[a.plan] || EVAL.builder25k, ev = a.acc && isObj(a.acc.eval) ? a.acc.eval : {}, c = a.card || {};
  const start = num(ev.start_balance) ?? E.start, target = num(ev.target_balance) ?? (start + E.target);
  const bal = num(c.balance) ?? num(ev.balance);
  const src = c.src || (a.acc && a.acc.src) || null;
  const toPass = bal === null ? null : r2(Math.max(0, target - bal));
  const profit = bal === null ? null : r2(bal - start);
  const prog = profit === null ? null : Math.max(0, Math.min(1, profit / (target - start)));
  const days = num(a.row.td);
  const best = Array.isArray(a.row.bd) ? num(a.row.bd[1]) : null;
  let cons = null;
  if (E.cons && profit !== null && best !== null && profit > 0) {
    const pct = Math.round((1000 * best) / Math.max(profit, target - start)) / 10;          // MFFU: best day vs the profit at the pass
    cons = { pct, ok: best <= E.cons * (target - start) + 1e-9, cap: r2(E.cons * (target - start)) };
  }
  return { id: a.id, name: a.name, kind: 'eval', plan: E.label, src, balance: bal, profit, to_pass: toPass, target_profit: target - start, progress: prog,
    days, days_need: E.min_days, cons, passed: toPass === 0 && (days === null || days >= E.min_days), missing: bal === null ? ['the balance'] : [] };
}

export function model(lite, biz, coach, today) {
  const all = accounts(lite, biz);
  const F = all.filter((a) => a.stage === 'funded').map((a) => funded(a, coach, today));
  const V = all.filter((a) => a.stage === 'eval').map(evalCard).sort((x, y) => (x.to_pass ?? 1e9) - (y.to_pass ?? 1e9));
  const ready = F.filter((f) => f.verdict === 'ready' || f.verdict === 'allowed').reduce((s, f) => s + (f.request || 0), 0);
  return { funded: F, evals: V, ready_usd: r2(ready), paid: r2(F.reduce((s, f) => s + ((f.history && f.history.paid) || 0), 0)) };
}

/** day-1218-themes: the last PC report the site published (board/board.json: per account name, plan, stage, balance, to_pass, target_balance,
 *  src 'PC last report', src_t) as a post for model(), marked snap. Only rows the PC reported, with a balance and a time not from the future;
 *  never a hidden bot. The id is the PC's own account key (as in a post), never shown. -> { t, snap: { t, n }, accounts } or null */
export function fromBoard(board, nowSec) {
  const now = num(nowSec) ?? Date.now() / 1000;
  const rows = arr(isObj(board) ? board.accounts : null).filter((r) => isObj(r) && /^PC/.test(String(r.src || '')) && !r.plan_only
    && num(r.balance) !== null && num(r.src_t) !== null && num(r.src_t) <= now + 300 && !NOT_REAL.test([r.key, r.name].concat(arr(r.pc)).join(' ')));
  const out = rows.map((r) => {
    const id = String(arr(r.pc)[0] || r.key || '').slice(0, 40), funded = /funded/i.test(String(r.stage || '')), bal = num(r.balance);
    const E = EVAL[planOf(r.plan, r.name, id)] || EVAL.builder25k;
    const target = funded ? null : (num(r.target_balance) ?? (num(r.to_pass) !== null ? r2(bal + num(r.to_pass)) : null));
    return { id, source: 'pc', snap: true, name: String(r.name || '').slice(0, 30), plan: String(r.plan || ''), kind: funded ? 'funded' : 'eval', src: 'PC last report',
      src_t: num(r.src_t), eval: { balance: bal, start_balance: E.start, target_balance: target, status: funded ? 'funded' : 'eval' } };
  }).filter((x) => x.id && x.name);
  if (!out.length) return null;
  const t = Math.max(...out.map((x) => x.src_t));
  return { t, snap: { t, n: out.length }, accounts: out };
}
