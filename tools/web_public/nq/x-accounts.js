// THE ACCOUNTS WALL (DASH v5, lane "accounts", 2026-12-03). One tile per real MFFU account + a fleet strip on top.
// ES module (like nq.js / accounts.js). It forks NO maths: every number comes from the same pure functions the Accounts page uses:
//   nqdesk.accounts (balance, room, today, src, age) -> acctcore.build / extras (stage, room now, goal, bots, 7-day clock, NinjaTrader's word)
//   payready.model (MFFU's payout rules per funded account via business/payoutcoach.js) -> goals_model.goal (to pass / to payout)
//   roicore.earned (payouts paid to you) + roi_ledger.json (what the accounts cost)
// API: window.NQX.accounts.mount(el, ctx) -> { refresh(), destroy() }
//   ctx = { feed?: { home, lite, biz, payday, forecast, ledger }, base?: URL of nq/, demo?: true | 1 }
//   feed parts the host already has are used as is; the rest is fetched from base. demo = the built-in EXAMPLE fixture (labelled so).
//   window.NQX.accounts.build(src, nowS) -> the wall model (pure apart from window.PC_FEED / PAYOUT_COACH when present).
// Privacy (public site): tiles are named by lane ("Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"), never a broker id, last-4 or a
// person's name; BLITZ / acctc / acctrb are never shown. Text only through textContent. Sends nothing, stores nothing.
import * as D from './nqdesk.js?v=19';
import * as K7 from './clock7.js?v=4';
import * as A from './acctcore.js?v=7';
import * as GM from './goals_model.js?v=1';
import * as ROI from './roicore.js?v=1';
import { model as payModel, idleText, nice as payNice } from './payready.js?v=7';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const usd = A.money;
const HIDE = /blitz|acctc|acctrb/i;
const SVG = 'http://www.w3.org/2000/svg';
const REDUCED = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } })();
let UID = 0;

// ------------------------------------------------------------------------------------------------ names (lane names only)
export const LANE_NAME = { zlarior: 'Builder 50K', atlas: 'ATLAS 25K', fresh25: '25K #2', rapid1: 'Rapid #1' };
function laneName(key, plan, used) {
  if (LANE_NAME[key]) return LANE_NAME[key];
  const base = plan === 'rapid25' ? 'Rapid' : plan === 'rapid50' ? 'Rapid 50K' : plan === 'builder50k' ? 'Builder 50K' : '25K';
  const n = (used[base] = (used[base] || (base === 'Rapid' ? 1 : base === '25K' ? 2 : 1)) + 1);
  return `${base} #${n}`;
}

// ------------------------------------------------------------------------------------------------ MFFU's rules per account type
// docs/ACCOUNT_RULES.md (source research/lit/mffu_rules.json, last full check 2026-11-26). Numbers match goals_model PLANS + payoutcoach.
export const RULES_CHECKED = '2026-11-26';
const RULES = {
  'builder50k:eval': { title: 'Builder 50K evaluation', rows: [
    ['Target', 'Start $50,000, pass at $53,000 (+$3,000)'], ['Max loss', '$2,000 end-of-day trailing, stops at $50,100; open losses count during the day'],
    ['Daily loss', '$1,000 soft: trading pauses for the day, never a fail'], ['Size', 'max 4 minis / 40 micros'],
    ['Consistency', 'none in the eval'], ['Minimum days', '1 traded day'], ['News', 'allowed'], ['Inactivity', '7 calendar days with no trade = can be closed']] },
  'builder25k:eval': { title: 'Builder 25K evaluation', rows: [
    ['Target', 'Start $25,000, pass at $26,500 (+$1,500)'], ['Max loss', '$1,000 end-of-day trailing, stops at $25,100; open losses count during the day'],
    ['Daily loss', '$600 soft: trading pauses for the day, never a fail'], ['Size', 'max 2 minis / 20 micros'],
    ['Consistency', 'none in the eval'], ['Minimum days', '1 traded day'], ['News', 'allowed'], ['Inactivity', '7 calendar days with no trade = can be closed']] },
  'builder25k:funded': { title: 'Builder 25K sim funded', rows: [
    ['Balance', 'MFFU shows it from $0 (the profit); NinjaTrader shows $25,000 + profit'], ['Max loss', '$1,000 end-of-day trailing: the floor starts at -$1,000 and stops at +$100'],
    ['Daily loss', '$600 soft (pause)'], ['Size', 'max 2 minis / 20 micros'], ['Buffer', '$1,100 must stay in the account'],
    ['First payout', 'at least $250 above the buffer ($1,350 profit), 48 h after the first funded trade'],
    ['Every payout', '$250 min, $1,000 max a request; 2+ traded days in the cycle; best day at most 50% of the cycle profit; as often as every 2 days'],
    ['Split', '80% to you ($1,000 asked = $800 lands)'], ['Count', '5 sim payouts, then MFFU moves you to live'], ['Our goal', 'ask the max: $1,000 at $2,100 profit'],
    ['News / inactivity', 'allowed / 7 calendar days']] },
  'builder50k:funded': { title: 'Builder 50K sim funded', rows: [
    ['Balance', 'MFFU shows it from $0; the floor starts at -$2,000 and stops at +$100'], ['Daily loss', '$1,000 soft (pause)'], ['Size', 'max 4 minis / 40 micros'],
    ['Buffer', '$2,100'], ['First payout', '$500 above the buffer, 48 h after the first funded trade'],
    ['Every payout', '$500 - $2,000 a request; 2+ traded days a cycle; best day at most 50%; every 2 days'], ['Split', '80% to you'],
    ['Count', '5 sim payouts, then live'], ['Our goal', 'ask the max: $2,000 at $4,100 profit']] },
  'rapid25:eval': { title: 'Rapid EOD 25K evaluation', rows: [
    ['Target', 'Start $25,000, pass at $26,500 (+$1,500)'], ['Max loss', '$1,000 end-of-day trailing, stops at +$100'],
    ['Daily loss', 'none at MFFU; this account has the $500 option = a soft pause until 18:00 ET'], ['Size', '2 minis / 20 micros'],
    ['Consistency', 'best day at most 30% of the profit'], ['Minimum days', '4 traded days'], ['News', 'allowed in the eval'],
    ['Inactivity', '7 calendar days with no trade = can be closed']] },
  'rapid25:funded': { title: 'Rapid EOD 25K sim funded', rows: [
    ['Balance', 'MFFU shows it from $0'], ['Max loss', '$1,000 end-of-day trailing; always keep at least $100'], ['Size', '2 minis / 20 micros'],
    ['Consistency', 'none'], ['News', 'banned: flat, no orders, 2 min before to 2 min after FOMC, minutes, jobs, CPI'],
    ['Payouts', 'daily, $500 min, no max, above the $1,100 buffer; each later one needs $250 net since the last'], ['Split', '90% to you'],
    ['Our goal', 'the bot keeps $500 above the buffer: $500 at $2,100 profit']] },
};
RULES['rapid50:eval'] = RULES['rapid25:eval']; RULES['rapid50:funded'] = RULES['rapid25:funded'];
const COMMON = ['Day: opens 18:00 ET, everything auto-closed 16:10 ET (the bot is flat by 15:55)', 'End-of-day trailing max loss moves only at the close, up only',
  'Hedging banned across all your accounts (NQ + MNQ count as one)', 'A LIVE breach = 21 days with no sim trading and no new evals on any MFFU account'];
// consistency + minimum days per type: { rule: best-day share limit | null, need: traded days needed | null, of: 'cycle' | 'profit' }
const CONS = { 'builder50k:eval': { rule: null, need: 1 }, 'builder25k:eval': { rule: null, need: 1 }, 'rapid25:eval': { rule: 0.3, need: 4 }, 'rapid50:eval': { rule: 0.3, need: 4 },
  'builder25k:funded': { rule: 0.5, need: 2 }, 'builder50k:funded': { rule: 0.5, need: 2 }, 'rapid25:funded': { rule: null, need: null }, 'rapid50:funded': { rule: null, need: null } };

// ------------------------------------------------------------------------------------------------ time
function etNow(t) {
  try {
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
      .formatToParts(new Date(t * 1000)).map((x) => [x.type, x.value]));
    return { date: `${p.year}-${p.month}-${p.day}`, min: +p.hour * 60 + +p.minute };
  } catch (_) { return { date: null, min: null }; }
}
const ageLvl = (s) => (s === null ? 'bad' : s > A.PC_OLD_S ? 'bad' : s > A.PC_FRESH_S ? 'warn' : 'ok');

// ------------------------------------------------------------------------------------------------ the model
function mfRow(ids, lite) { return arr(isObj(lite) && isObj(lite.mf) ? lite.mf.a : null).find((r) => isObj(r) && ids.includes(String(r.id))) || null; }

function consOf(kind, G, mf, pay) {
  const C = CONS[kind] || { rule: null, need: null };
  const co = pay && pay.coach && pay.coach.ok ? pay.coach : null;
  let best = null, base = null, n = null, need = C.need;
  if (co) { best = num(co.best_day); base = num(co.cycle_profit); n = num(co.cycle_days); need = num(co.cycle_days_need) ?? need; }
  else if (mf) {
    const bd = Array.isArray(mf.bd) ? num(mf.bd[1]) : null, f = isObj(mf.f) ? mf.f : null;
    if (f && /funded/.test(kind)) { best = num(f.bd); base = num(f.cp); n = num(f.cd); } else { best = bd; base = num(G.profit); n = num(mf.td); }
  }
  const cons = C.rule === null ? { rule: null, text: /funded/.test(kind) ? 'No consistency rule on this account' : 'No consistency rule in this eval', none: true }
    : base === null || best === null ? { rule: C.rule, text: 'The PC has not sent the best day yet', none: false, frac: null }
      : base <= 0 ? { rule: C.rule, best, base, frac: null, ok: false, text: `Best day ${usd(best)} · needs a profit first`, none: false }
        : (() => { const fr = Math.max(0, best / base), ok = fr <= C.rule + 1e-9, more = ok ? 0 : Math.ceil(best / C.rule - base);
          return { rule: C.rule, best, base, frac: fr, ok, none: false,
            text: `Best day ${usd(best)} = ${Math.round(fr * 100)}% of ${usd(base)} (max ${Math.round(C.rule * 100)}%)` + (ok ? '' : ` · ${usd(more)} more on other days`) }; })();
  const days = need === null ? { n, need: null, text: n === null ? 'Traded days: not sent' : `${n} traded day${n === 1 ? '' : 's'} (no minimum)`, ok: true }
    : { n, need, ok: n !== null && n >= need, text: n === null ? `Traded days: not sent (${need} needed)`
      : `${n} traded day${n === 1 ? '' : 's'}${/funded/.test(kind) ? ' this cycle' : ''} · ${need} needed${n >= need ? ' ✓' : ` · ${need - n} to go`}` };
  return { cons, days };
}

function tileOf(c, row, pay, lite, used) {
  const ids = c.x.ids, funded = c.stage === 'Funded';
  const G = GM.goal({ key: c.key, name: c.name, plan: c.plan, stage: c.stage, balance: c.balanceN });
  const plan = G.plan, kind = `${plan}:${funded ? 'funded' : 'eval'}`;
  const mf = mfRow(ids, lite);
  const ready = funded && pay && pay.status === 'ready';
  const stage = c.passed ? 'passed' : ready ? 'ready' : funded ? 'funded' : 'eval';
  const stageText = { passed: 'PASSED', ready: 'PAYOUT READY', funded: 'FUNDED', eval: 'EVAL' }[stage];
  // the ring: an eval's $ to the target; a funded account's $ to the next request (the payout tracker's need, else the goals model)
  let ring;
  if (!funded) ring = { frac: G.frac, big: G.left === null ? '-' : G.left <= 0 ? 'Target' : usd(G.left), unit: G.left === null ? 'no numbers yet' : G.left <= 0 ? 'reached' : 'to pass',
    sub: `target +${usd(G.goalAt)}` + (G.profit !== null && G.profit < 0 ? ` · ${usd(-G.profit)} below the start` : ''), made: G.profit };
  else if (pay && pay.has && pay.need) ring = { frac: pay.need.frac, big: pay.eligible && pay.need.usd <= 0 ? 'Ready' : usd(pay.need.usd), unit: pay.eligible && pay.need.usd <= 0 ? 'to ask' : 'to payout',
    sub: pay.need.text, made: G.profit };
  else ring = { frac: G.frac, big: G.left === null ? '-' : G.left <= 0 ? 'Ready' : usd(G.left), unit: G.left === null ? 'no numbers yet' : G.left <= 0 ? 'to ask' : 'to payout',
    sub: G.ask !== null ? `ask ${usd(G.ask)} at ${usd(G.goalAt)}` : '', made: G.profit };
  ring.pct = ring.frac === null || ring.frac === undefined ? null : Math.round(Math.max(0, Math.min(1, ring.frac)) * 100);
  const { cons, days } = consOf(kind, G, mf, pay);
  const todayN = num(c.ntToday) ?? c.todayN;
  const bots = arr(c.bots).filter((b) => b && !HIDE.test(b.name) && b.state !== 'paper');
  const st = bots.length ? bots[0].state : 'unknown';
  const ntFresh = !!(c.x.nt && c.x.nt.fresh), src = row && row.src;
  const source = { kind: ntFresh || src === 'nt' ? 'nt' : src === 'bot' ? 'bot' : c.has ? 'pc' : 'none',
    text: ntFresh || src === 'nt' ? 'NinjaTrader' : src === 'bot' ? 'Bot ledger' : c.has ? 'PC report' : 'No PC numbers', ageS: c.has ? num(c.ageS) : null };
  source.age = source.ageS === null ? (c.planned ? 'plan only' : 'not reported') : A.ago(source.ageS);
  source.lvl = c.has ? ageLvl(source.ageS) : 'none';
  return {
    key: c.key, name: laneName(c.key, plan, used), plan, kind, planLabel: G.label, funded, has: c.has, stage, stageText,
    balance: c.balance, balanceN: c.balanceN, balanceSub: funded ? 'MFFU profit (from $0)' : `start ${usd(G.start)}`,
    room: { usd: c.roomN, text: c.room, of: c.roomOf, frac: c.roomFrac, lvl: c.roomLvl, note: c.roomNote || '' },
    ring, cons, days,
    today: { usd: todayN, text: todayN === null ? '-' : usd(todayN, true), lvl: todayN === null ? 'none' : todayN > 0 ? 'ok' : todayN < 0 ? 'bad' : 'none' },
    armed: { state: st, text: { armed: 'ARMED', on: 'ON', off: 'OFF', unknown: 'NOT REPORTED' }[st] || 'NOT REPORTED', bots: bots.map((b) => b.name) },
    source, clock: c.clock ? { left: c.clock.left, lvl: c.clock.lvl, text: c.clock.leftText, hard: c.clock.hardText } : null,
    profit: G.profit, target: funded ? null : G.goalAt, eta: c.eta || '', pay: pay || null, G,
  };
}

/** the payout date math for the sheet: plain lines from the payout tracker (funded) or the goals model + research (eval) */
export function dateMath(t) {
  const out = [];
  if (!t.funded) {
    if (t.ring.made !== null && t.ring.made !== undefined) out.push(`Made ${usd(t.ring.made, true)} of the ${usd(t.target)} target: ${t.ring.big === 'Target' ? 'target reached' : `${t.ring.big} to go`}.`);
    if (t.cons.rule !== null && !t.cons.none) out.push(`Pass also needs the best day at most ${Math.round(t.cons.rule * 100)}% of the profit and ${t.days.need} traded days.`);
    if (t.eta) out.push(t.eta + (/^Research/.test(t.eta) ? ' (estimate from 1,000 replays, not a promise).' : ''));
    out.push('Once funded: the first payout can be asked 48 h after the first funded trade, once the profit is above the buffer + the minimum.');
    return out;
  }
  const p = t.pay;
  if (!p || !p.has) { out.push(p && p.reason ? p.reason : 'The payout tracker has no numbers for this account yet.'); if (t.G.line) out.push(t.G.line); return out; }
  const co = p.coach || {};
  out.push(co.payouts_n > 0 ? `${co.payouts_n} payout${co.payouts_n === 1 ? '' : 's'} taken: the next one as soon as the cycle rules are met (every 2 days at most).`
    : co.eligible_from ? `First request allowed from ${payNice(co.eligible_from)} (48 h after the first funded trade).` : 'First request: 48 h after the first funded trade (none yet).');
  for (const k of arr(p.checks)) out.push(`${k.ok ? '✓' : '×'} ${k.label}: ${k.text}`);
  if (p.need && p.need.planText) out.push(p.need.planText);
  if (p.proj && p.proj.text) out.push('Projected: ' + p.proj.text);
  const it = idleText(p.trade_by, p.idle_days, payNice); if (it) out.push('Inactivity: ' + it.text);
  return out;
}

/** the whole wall. src = { home, lite, biz, payday, forecast, ledger, coach, feedApi } */
export function build(src, t) {
  const S = isObj(src) ? src : {}, F = S.feedApi || (typeof window !== 'undefined' ? window.PC_FEED : null);
  const coach = S.coach || (typeof window !== 'undefined' ? window.PAYOUT_COACH : null) || null;
  const home = isObj(S.home) ? S.home : {}, lite = isObj(S.lite) ? S.lite : null;
  const h = lite && F && F.homeOver ? F.homeOver(home, lite, t, coach) : home;
  const accts = D.accounts(h, S.biz, t).filter((a) => !HIDE.test(`${a.key} ${a.name}`));
  const k7 = K7.rows(lite, t).filter((r) => !HIDE.test(String(r.id))), et = etNow(t);
  const ctx = { ntTruth: D.ntTruth, lite, biz: S.biz, payday: S.payday, forecast: S.forecast, nowS: t, today: K7.tradingDay(t), minuteET: et.min, etDate: et.date };
  const M = A.build(accts, k7, ctx);
  let pay = [];
  try { pay = coach ? payModel(lite, h, S.biz, coach, et.date || K7.tradingDay(t)) : []; } catch (_) { pay = []; }
  const used = {}, tiles = [];
  for (const c of M.cards) {
    if (HIDE.test(`${c.key} ${c.name}`)) continue;
    c.x = A.extras(c, ctx);
    if (c.x.ids.some((i) => HIDE.test(i))) continue;
    const p = c.stage === 'Funded' ? pay.find((q) => c.x.ids.includes(String(q.id))) || null : null;
    tiles.push(tileOf(c, accts.find((a) => a.key === c.key) || null, p, lite, used));
  }
  // the fleet strip
  const fundedT = tiles.filter((x) => x.funded && x.room.usd !== null), evalT = tiles.filter((x) => !x.funded && x.has && x.target);
  const made = evalT.reduce((s, x) => s + (x.profit || 0), 0), need = evalT.reduce((s, x) => s + x.target, 0);   // signed: a loss counts
  const E = ROI.earned(lite), L = isObj(S.ledger) && isObj(S.ledger.total_usd) ? S.ledger.total_usd : null;
  const lo = L ? num(L.lo) : null, hi = L ? num(L.hi) ?? lo : null, earnedUsd = E.has ? E.usd : 0;
  const T = A.totals(M.cards.filter((c) => !HIDE.test(c.key)));
  const fleet = {
    room: fundedT.length ? fundedT.reduce((s, x) => s + x.room.usd, 0) : null, roomN: fundedT.length,
    evalMade: evalT.length ? made : null, evalNeed: evalT.length ? need : null, evalFrac: need ? Math.max(0, Math.min(1, made / need)) : null, evalN: evalT.length,
    paid: E.has ? E.usd : null, paidN: E.n, paidText: E.has ? (E.n ? `${E.n} payout${E.n === 1 ? '' : 's'}` : 'none taken yet') : 'not reported',
    spentLo: lo, spentHi: hi, spentText: lo === null ? 'not recorded' : hi !== lo ? `${usd(lo)}-${usd(hi)}` : usd(lo),
    net: lo === null ? null : { lo: earnedUsd - hi, hi: earnedUsd - lo }, earnedUsd,
    today: T.today, todayText: T.todayText, todayLvl: T.todayLvl,
  };
  // acctcore's 7-day banner names accounts by their PC name: the same alert here with lane names only (public site)
  const risk = tiles.filter((x) => x.clock && x.clock.lvl === 'bad');
  const banner = risk.length ? { level: 'bad', title: `7-DAY RULE: ${risk.length === 1 ? '1 account' : risk.length + ' accounts'} at risk`,
    text: `${risk.map((x) => `${x.name} (${x.clock.left < 0 ? 'PAST its last day' : x.clock.left === 0 ? 'last day TODAY' : x.clock.text})`).join(', ')}. One filled trade resets it: let the bot trade or place 1 MNQ before 3:50 PM ET while every account is flat.`
      + (M.pc.level !== 'ok' ? ` The PC last reported ${M.pc.ageS === null ? 'never' : A.ago(M.pc.ageS)}.` : '') }
    : M.banner && M.banner.level !== 'bad' ? M.banner : null;
  return { pc: M.pc, banner, tiles, fleet, ledgerAt: L ? String(S.ledger.updated || '') : '' };
}

// ------------------------------------------------------------------------------------------------ the demo fixture (EXAMPLE numbers, labelled on screen)
const addD = (s, n) => { const d = new Date(s + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
export function demoFeed(nowS) {
  const t = Math.round(nowS - 180), today = K7.tradingDay(nowS), d = (n) => addD(today, n);
  const k7r = (id, nm, lf) => ({ id, nm, lf, base: 'fill', hard: addD(lf, 7), on: true });
  const acc = (id, plan, bal, room, mll, tgt, today, dll) => ({ id, plan, kind: 'eval', source: 'pc', live: true, src: 'nt', conn: { present: true, t, running: true, connected: true },
    eval: { start_balance: plan.includes('50K') ? 50000 : 25000, balance: bal, room, mll, to_target: tgt, target_balance: plan.includes('50K') ? 53000 : 26500, today, dll, dll_used: Math.max(0, -today), status: 'open' } });
  const lite = {
    v: 1, t, reporter: { t },
    board: { v: 1, t, lit: { name: 'Zlarior', balance: 51240, floor: 49380, room: 1860, mll: 2000, to_target: 1760, target_balance: 53000, profit: 1240, today_pnl: 312, status: 'open', dll: 1000, dll_used: 0, src: 'nt' },
      atlas: { name: 'ATLAS', plan: 'MFFU Builder 25K funded', balance: 25890, floor: 24990, room: 900, mll: 1000, profit: 890, today_pnl: 164, status: 'funded', dll: 600, src: 'nt' } },
    accounts: [acc('mffu50k_eval', 'Builder 50K', 51240, 1860, 2000, 1760, 312, 1000), acc('b25k_2', 'Builder 25K', 25240, 1000, 1000, 1260, -86, 600),
      acc('rapid', 'Rapid EOD 25K', 25560, 860, 1000, 940, 0, 500)],
    mf: { a: [
      { id: 'mffu50k_eval', nm: 'Builder 50K', sd: d(-30), td: 7, lt: d(-1), bd: [d(-4), 640], eq: [0, 220, 180, 640, 820, 928, 1240] },
      { id: 'b25k_2', nm: '25K #2', sd: d(-14), td: 3, lt: d(-2), bd: [d(-5), 210], eq: [0, 210, 326, 240] },
      { id: 'rapid', nm: 'Rapid', sd: d(-12), td: 3, lt: d(-1), bd: [d(-3), 240], eq: [0, 240, 410, 560] },
      { id: 'atlas', nm: 'ATLAS 25K funded', sd: d(-16), td: 4, lt: d(0), bd: [d(-6), 514], eq: [0, 514, 401, 726, 890], f: { cp: 890, bd: 514, cd: 4, ef: d(-13), pn: 0, mr: 0, st: 'consistency', ft: d(-15), fm: 1 } }] },
    k7: { a: [k7r('mffu50k_eval', 'Builder 50K', d(-1)), k7r('b25k_2', '25K #2', d(-2)), k7r('rapid', 'Rapid', d(-1)), k7r('atlas', 'ATLAS', d(0))] },
    ar: { lit: [1, 1], atlas: [1, 1], rapid: [1, 0], b25k_2: [1, 1] },
    nt: { t, a: [[null, 'mffu50k_eval', 'F', 0, null, 312], [null, 'atlas', 'F', 0, null, 164], [null, 'b25k_2', 'F', 0, null, -86], [null, 'rapid', 'F', 0, null, 0]] },
  };
  const biz = { accounts: [
    { key: 'zlarior', pc: ['mffu50k_eval', 'lit'], name: 'Builder 50K', plan: 'MFFU Builder 50K', stage: 'eval', status: 'live' },
    { key: 'atlas', pc: ['atlas', 'acct_b'], name: 'ATLAS', plan: 'MFFU Builder 25K (funded)', stage: 'funded', status: 'live' },
    { key: 'fresh25', pc: ['b25k_2'], name: '25K #2', plan: 'MFFU Builder 25K', stage: 'eval', status: 'live' },
    { key: 'rapid1', pc: ['rapid'], name: 'Rapid EOD 25K', plan: 'MFFU Rapid EOD 25K', stage: 'eval', status: 'live' }] };
  return { home: {}, lite, biz, payday: null, forecast: null, ledger: { updated: today, total_usd: { lo: 295, hi: 315 } } };
}

// ------------------------------------------------------------------------------------------------ drawing
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
function sv(tag, attrs) { const e = document.createElementNS(SVG, tag); for (const k in attrs || {}) e.setAttribute(k, String(attrs[k])); return e; }
const pctW = (f) => `${Math.round(Math.max(0, Math.min(1, f || 0)) * 1000) / 10}%`;

function stat(label, value, sub, cls) {
  const d = el('div', 'xa-stat ' + (cls || ''));
  d.append(el('span', 'xa-k', label), el('b', 'xa-v', value));
  if (sub) d.appendChild(el('small', 'xa-s', sub));
  return d;
}
function fleetBox(W, demo) {
  const f = W.fleet, box = el('section', 'xa-fleet'); box.setAttribute('aria-label', 'All accounts together');
  const head = el('div', 'xa-fhead');
  head.append(el('h2', 'xa-title', 'Accounts wall'), el('span', 'xa-age xa-' + (demo ? 'warn' : W.pc.level), demo ? 'EXAMPLE numbers' : W.pc.text));
  box.appendChild(head);
  const g = el('div', 'xa-fgrid');
  g.appendChild(stat('Funded room', f.room === null ? '-' : usd(f.room), f.roomN ? `above the floor · ${f.roomN} funded` : 'no funded account yet', 'gold'));
  const ev = stat('Eval progress', f.evalMade === null ? '-' : usd(f.evalMade, true), f.evalN ? `of ${usd(f.evalNeed)} · ${Math.round((f.evalFrac || 0) * 100)}% across ${f.evalN} eval${f.evalN === 1 ? '' : 's'}` : 'no eval reporting', 'violet');
  const tr = el('i', 'xa-mini'), fl = el('i'); fl.style.width = pctW(f.evalFrac); tr.appendChild(fl); ev.appendChild(tr);
  g.appendChild(ev);
  g.appendChild(stat('Payouts banked', f.paid === null ? '$0' : usd(f.paid), f.paidText, f.paid ? 'mint' : ''));
  const net = f.net;
  g.appendChild(stat('Spent vs earned', net ? (net.lo === net.hi ? usd(net.lo, true) : `${usd(net.lo, true)}`) : '-',
    net ? `earned ${usd(f.earnedUsd)} − spent ${f.spentText}` : 'cost not recorded', net && net.hi < 0 ? 'red' : 'mint'));
  box.appendChild(g);
  const t = el('p', 'xa-today');
  t.append(el('span', null, 'Today, all accounts '), el('b', 'xa-' + f.todayLvl, f.todayText));
  box.appendChild(t);
  return box;
}

function ringSvg(frac, id) {
  const r = 38, C = 2 * Math.PI * r, f = frac === null || frac === undefined ? 0 : Math.max(0, Math.min(1, frac));
  const s = sv('svg', { viewBox: '0 0 96 96', width: 96, height: 96, 'aria-hidden': 'true', class: 'xa-rsvg' });
  const defs = sv('defs'), lg = sv('linearGradient', { id, x1: '0', y1: '0', x2: '1', y2: '1' });
  lg.append(sv('stop', { offset: '0', 'stop-color': '#f1c14b' }), sv('stop', { offset: '1', 'stop-color': '#77db89' }));
  defs.appendChild(lg); s.appendChild(defs);
  s.append(sv('circle', { cx: 48, cy: 48, r, class: 'xa-rtrack' }));
  const arc = sv('circle', { cx: 48, cy: 48, r, class: 'xa-rarc', stroke: `url(#${id})`, 'stroke-dasharray': `${(C * f).toFixed(2)} ${(C * (1 - f) + 0.01).toFixed(2)}`, transform: 'rotate(-90 48 48)' });
  s.appendChild(arc);
  return s;
}

function tileEl(T, onOpen) {
  const art = el('article', `xa-tile xa-st-${T.stage}` + (T.has ? '' : ' xa-nodata'));
  art.dataset.key = T.key; art.dataset.stage = T.stage; art.tabIndex = 0; art.setAttribute('role', 'button');
  art.setAttribute('aria-label', `${T.name}, ${T.stageText}. Tap for the rules and the payout date math.`);
  // head: name, stage, armed pill
  const hd = el('header', 'xa-th');
  const nm = el('div', 'xa-nm'); nm.appendChild(el('b', null, T.name)); if (T.planLabel !== T.name) nm.appendChild(el('small', null, T.planLabel));
  hd.append(nm, el('span', 'xa-stage', T.stageText), el('span', 'xa-pill xa-p-' + T.armed.state, T.armed.text));
  art.appendChild(hd);
  // balance + today
  const bl = el('div', 'xa-bal');
  const b1 = el('div'); b1.append(el('span', 'xa-k', 'Balance'), el('b', 'xa-big', T.balance), el('small', 'xa-s', T.balanceSub));
  const b2 = el('div', 'xa-tod'); b2.append(el('span', 'xa-k', 'Today'), el('b', 'xa-mid xa-' + T.today.lvl, T.today.text));
  bl.append(b1, b2); art.appendChild(bl);
  // body: room gauge (left) + progress ring (right)
  const body = el('div', 'xa-body');
  const rm = el('div', 'xa-room xa-r-' + T.room.lvl);
  rm.append(el('span', 'xa-k', 'Room to the floor'), el('b', 'xa-huge', T.room.text));
  const gauge = el('div', 'xa-gauge'); gauge.setAttribute('role', 'img');
  gauge.setAttribute('aria-label', T.room.frac === null ? 'Room: not reported' : `Room ${T.room.text} of ${T.room.of}, ${Math.round(T.room.frac * 100)} percent`);
  const gf = el('i', 'xa-gfill'); gf.style.setProperty('--w', pctW(T.room.frac)); gauge.append(el('i', 'xa-gfloor'), gf);
  rm.append(gauge, el('small', 'xa-s', T.room.frac === null ? 'not reported' : `of ${T.room.of} max loss · ${Math.round(T.room.frac * 100)}% left`));
  if (T.room.note) rm.appendChild(el('small', 'xa-s xa-note', T.room.note));
  const rg = el('div', 'xa-ring'); rg.setAttribute('role', 'img');
  rg.setAttribute('aria-label', `${T.ring.big} ${T.ring.unit}${T.ring.pct === null ? '' : `, ${T.ring.pct} percent`}`);
  rg.appendChild(ringSvg(T.ring.frac, `xa-g${++UID}`));
  const mid = el('div', 'xa-rmid'); mid.append(el('b', null, T.ring.big), el('small', null, T.ring.unit), el('em', null, T.ring.pct === null ? '' : `${T.ring.pct}%`));
  rg.appendChild(mid);
  body.append(rm, rg); art.appendChild(body);
  // consistency bar + days
  const cs = el('div', 'xa-cons' + (T.cons.none ? ' xa-none' : T.cons.ok === false ? ' xa-bad' : ' xa-ok'));
  cs.appendChild(el('span', 'xa-k', T.cons.none ? 'Consistency' : `Consistency · best day ≤ ${Math.round(T.cons.rule * 100)}%`));
  if (!T.cons.none) {
    const bar = el('div', 'xa-cbar'); bar.setAttribute('role', 'img'); bar.setAttribute('aria-label', T.cons.text);
    const cf = el('i', 'xa-cfill'); cf.style.setProperty('--w', pctW(T.cons.frac));
    const ln = el('i', 'xa-cline'); ln.style.left = pctW(T.cons.rule);
    bar.append(cf, ln); cs.appendChild(bar);
  }
  cs.appendChild(el('small', 'xa-s', T.cons.text));
  art.appendChild(cs);
  const dy = el('div', 'xa-days' + (T.days.ok ? ' xa-ok' : ' xa-warn'));
  const dots = el('span', 'xa-dots'); dots.setAttribute('aria-hidden', 'true');
  const nd = T.days.need || 0, nn = T.days.n || 0;
  for (let i = 0; i < Math.min(8, Math.max(nd, nn)); i++) dots.appendChild(el('i', i < nn ? 'on' : ''));
  dy.append(el('span', 'xa-k', 'Traded days'), dots, el('small', 'xa-s', T.days.text));
  art.appendChild(dy);
  // foot: data source + age, 7-day clock
  const ft = el('footer', 'xa-tf');
  const so = el('span', 'xa-src xa-' + T.source.lvl); so.append(el('i', 'xa-dot'), el('span', null, `${T.source.text} · ${T.source.age}`));
  ft.appendChild(so);
  if (T.clock) ft.appendChild(el('span', 'xa-k7 xa-' + T.clock.lvl, `7-day: ${T.clock.text}`));
  art.appendChild(ft);
  const open = () => onOpen(T, art);
  art.addEventListener('click', open);
  art.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
  if (!REDUCED) tilt(art);
  return art;
}

function tilt(node) {
  let fine = false; try { fine = matchMedia('(hover: hover) and (pointer: fine)').matches; } catch (_) { /* old Safari */ }
  if (!fine) return;
  let raf = 0;
  node.addEventListener('pointermove', (e) => {
    const r = node.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(() => { node.style.setProperty('--rx', `${(-y * 6).toFixed(2)}deg`); node.style.setProperty('--ry', `${(x * 8).toFixed(2)}deg`); node.style.setProperty('--mx', `${((x + 0.5) * 100).toFixed(1)}%`); });
  });
  node.addEventListener('pointerleave', () => { cancelAnimationFrame(raf); node.style.removeProperty('--rx'); node.style.removeProperty('--ry'); });
}

function sheet(root) {
  const wrap = el('div', 'xa-sheetwrap'); wrap.hidden = true;
  const back = el('div', 'xa-back'); const box = el('div', 'xa-sheet'); box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.tabIndex = -1;
  wrap.append(back, box); root.appendChild(wrap);
  let last = null;
  const close = () => { wrap.classList.remove('xa-in'); setTimeout(() => { wrap.hidden = true; }, REDUCED ? 0 : 260); if (last) try { last.focus(); } catch (_) { /* gone */ } };
  back.addEventListener('click', close);
  wrap.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); });
  return {
    open(T, from) {
      last = from; box.textContent = '';
      box.setAttribute('aria-label', `${T.name}: rules and payout date math`);
      const grab = el('i', 'xa-grab'); grab.setAttribute('aria-hidden', 'true');
      const h = el('header', 'xa-sh'); const x = el('button', 'xa-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.addEventListener('click', close);
      const tt = el('div'); tt.append(el('b', null, T.name), el('small', null, `${T.stageText} · ${(RULES[T.kind] || { title: T.planLabel }).title}`));
      h.append(tt, x); box.append(grab, h);
      const sum = el('div', 'xa-shsum');
      sum.append(stat('Balance', T.balance, T.balanceSub), stat('Room', T.room.text, T.room.of ? `of ${T.room.of}` : ''), stat(T.funded ? 'To payout' : 'To pass', T.ring.big, T.ring.sub || ''));
      box.appendChild(sum);
      box.appendChild(el('h3', 'xa-h3', T.funded ? 'Next payout: the date math' : 'To pass: the math'));
      const ul = el('ul', 'xa-math'); for (const l of dateMath(T)) ul.appendChild(el('li', /^×/.test(l) ? 'no' : /^✓/.test(l) ? 'ok' : '', l)); box.appendChild(ul);
      const R = RULES[T.kind];
      box.appendChild(el('h3', 'xa-h3', `MFFU rules · ${R ? R.title : T.planLabel}`));
      const tb = el('dl', 'xa-rules');
      for (const [k, v] of R ? R.rows : []) { tb.append(el('dt', null, k), el('dd', null, v)); }
      box.appendChild(tb);
      const cm = el('ul', 'xa-common'); for (const l of COMMON) cm.appendChild(el('li', null, l)); box.appendChild(cm);
      box.appendChild(el('p', 'xa-fine', `Rules from MFFU's help center, last full check ${RULES_CHECKED}. Data: ${T.source.text}, ${T.source.age}. Read only: nothing here places, arms or changes anything.`));
      wrap.hidden = false; void wrap.offsetWidth; wrap.classList.add('xa-in');
      try { box.focus({ preventScroll: true }); } catch (_) { box.focus(); }
    },
    close,
  };
}

function skeleton(host) {
  host.textContent = '';
  const s = el('div', 'xa-skel'); s.setAttribute('aria-busy', 'true'); s.setAttribute('aria-label', 'Loading the accounts');
  s.appendChild(el('div', 'xa-sk xa-skf'));
  const g = el('div', 'xa-grid'); for (let i = 0; i < 4; i++) g.appendChild(el('div', 'xa-sk xa-skt')); s.appendChild(g);
  host.appendChild(s);
}

function render(host, W, demo, sh) {
  host.textContent = '';
  if (W.banner) { const b = el('div', 'xa-banner xa-' + W.banner.level); b.setAttribute('role', 'alert'); b.append(el('b', null, W.banner.title), el('span', null, W.banner.text)); host.appendChild(b); }
  host.appendChild(fleetBox(W, demo));
  if (!W.tiles.length) { host.appendChild(el('p', 'xa-empty', 'No account numbers yet: the PC has not reported and no account is on the plan.')); return; }
  const g = el('div', 'xa-grid'); g.setAttribute('aria-label', 'Each account');
  W.tiles.forEach((T, i) => { const n = tileEl(T, sh.open); n.style.setProperty('--i', String(i)); g.appendChild(n); });
  host.appendChild(g);
  host.appendChild(el('p', 'xa-fine', demo ? 'EXAMPLE numbers (demo): not your accounts.' : 'Funded accounts show MFFU\'s way: profit from $0. Tap a tile for its rules and the payout date math.'));
}

// ------------------------------------------------------------------------------------------------ loading
async function getJSON(url, ms) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(() => ac.abort(), ms || 8000) : 0;
  try { const r = await fetch(url, { cache: 'no-cache', ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? await r.json() : null; } catch (_) { return null; } finally { clearTimeout(tm); }
}
function loadScript(src, test) {
  if (test()) return Promise.resolve(true);
  return new Promise((res) => { const s = document.createElement('script'); s.src = src; s.onload = () => res(test()); s.onerror = () => res(false); document.head.appendChild(s); setTimeout(() => res(test()), 8000); });
}
async function load(base, feed) {
  const F = isObj(feed) ? feed : {}, u = (p) => new URL(p, base).href;
  await Promise.all([loadScript(u('../pc_feed.js?v=n12'), () => !!window.PC_FEED), loadScript(u('../business/payoutcoach.js?v=4'), () => !!window.PAYOUT_COACH)]);
  const lite = F.lite !== undefined ? F.lite : (async () => { const P = window.PC_FEED; if (!P || !P.fetchLatest) return null;
    try { return await Promise.race([P.fetchLatest({ feedUrl: u('../status_feed.json') }), new Promise((r) => setTimeout(() => r(null), 15000))]); } catch (_) { return null; } })();
  const [home, biz, payday, forecast, ledger, L] = await Promise.all([F.home || getJSON(u('../home.json')), F.biz || getJSON(u('../business/accounts.json')),
    F.payday || getJSON(u('../business/payday.json')), F.forecast || getJSON(u('../business/forecast.json')), F.ledger || getJSON(u('./roi_ledger.json')), lite]);
  return { home, biz, payday, forecast, ledger, lite: L };
}

export function mount(host, ctx) {
  const C = isObj(ctx) ? ctx : {}, base = C.base ? new URL(C.base, location.href).href : new URL('./', import.meta.url).href;
  host.classList.add('xacc');
  const sh = sheet(document.body);
  let timer = 0, alive = true, data = null, demo = !!C.demo;
  const draw = () => {
    const t = Date.now() / 1000, src = demo ? demoFeed(t) : data;
    let W = null; try { W = build(src, t); } catch (e) { W = null; }
    if (!W) { host.textContent = ''; host.appendChild(el('p', 'xa-empty', 'The accounts could not be read right now. They refresh by themselves.')); return; }
    // never blank: no real account numbers at all -> the labelled example, then an honest line
    if (!demo && !W.tiles.some((x) => x.has) && !W.tiles.length) { demo = true; W = build(demoFeed(t), t); }
    render(host, W, demo, sh);
    host.dataset.state = demo ? 'demo' : 'live';
  };
  const refresh = async () => {
    if (demo && C.demo) { draw(); return; }
    const d = await load(base, C.feed); if (!alive) return;
    data = d; draw();
  };
  skeleton(host);
  refresh();
  if (!C.demo) timer = setInterval(() => { if (!document.hidden) refresh(); }, 90000);
  return { refresh, destroy() { alive = false; clearInterval(timer); sh.close(); host.textContent = ''; host.classList.remove('xacc'); } };
}

if (typeof window !== 'undefined') { window.NQX = window.NQX || {}; window.NQX.accounts = { mount, build, demoFeed, dateMath }; }
