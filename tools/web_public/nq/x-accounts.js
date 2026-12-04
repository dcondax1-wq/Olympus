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
import * as D from './nqdesk.js?v=19e6m';
import * as K7 from './clock7.js?v=4';
import * as A from './acctcore.js?v=10';
import * as GM from './goals_model.js?v=1e6m';
import * as ROI from './roicore.js?v=1e6';
import { model as payModel, idleText, nice as payNice } from './payready.js?v=10';
import { dayOf, dayView, merged, lifeAccounts } from './x-accounts-day.js?v=3';   // THE data merge + THE day $ (one derivation for the wall and Command's hero)
export { lifeAccounts };

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const usd = A.money;
const HIDE = /blitz|acctc|acctrb/i;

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
    ['Split', '80% to you ($1,000 asked = $800 lands)'], ['Count', '5 sim payouts, then MFFU moves you to live'],
    ['Our plan', '1st payout at MFFU\'s minimum: $250 at $1,350 profit (owner 2026-11-23: take it sooner, buy more accounts); every later one the max: $1,000 at $2,100'],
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
      : `${n} traded day${n === 1 ? '' : 's'}${/funded/.test(kind) ? ' this cycle' : ''} · ${need} needed${n >= need ? ' · met' : ` · ${need - n} to go`}` };   // design: no text symbols
  return { cons, days };
}

/** the small first payout (owner 2026-11-23, ATLAS): the PC's tracker says so (mf f.fm / the coach's first_at_min) and no payout taken yet */
function firstMin(mf, pay, G) {
  if (G && G.first !== undefined) return !!G.first;   // the shared goals model decides (e6-minfirst, pc 47d98e1f)
  const f = mf && isObj(mf.f) ? mf.f : null, co = pay && pay.coach ? pay.coach : null;
  const taken = num(f && f.pn) || num(co && co.payouts_n) || 0;
  return !taken && G.earliestAt !== null && G.earliestAt < (G.goalAt || 0) && !!((f && f.fm) || (co && co.first_at_min));
}
/** the first ask / the next one: { ask, at, thenAsk, thenAt } from the shared model (first + thenAsk) or the older shape (earliestAt < goalAt) */
function firstOf(G) {
  if (G.first) return { ask: G.ask, at: G.goalAt, thenAsk: G.thenAsk, thenAt: G.thenAt };
  return { ask: G.earliestAt - (G.goalAt - G.ask), at: G.earliestAt, thenAsk: G.ask, thenAt: G.goalAt };
}
/** ONE armed source for the page (lead 12-03, = the system lane x-system.js): the PC's `ar` block, per real account,
 *  [on, armed] keyed lit (the 50K) | atlas | b25k_2 | rapid | a new account's PC id. -> 'armed' | 'on' | 'off' | null (not sent) */
function armedOf(ids, lite) {
  const ar = isObj(lite) && isObj(lite.ar) ? lite.ar : null; if (!ar) return null;
  const k = ids.includes('lit') || ids.includes('mffu50k_eval') ? 'lit' : ids.includes('atlas') || ids.includes('acct_b') ? 'atlas' : ids.find((i) => Array.isArray(ar[i]));
  const a = k && Array.isArray(ar[k]) ? ar[k] : null; if (!a) return null;
  // qa 12-04 (live): ar = [on, armed] (tools/pc_report.py armed_core). ARMED only when it is armed AND on; armed in config but not running
  // (NinjaTrader closed, PC bot stopped: pc.running false) = 'idle' ("ARMED · OFF NOW"), never the green ARMED
  const run = !(isObj(lite.pc) && lite.pc.running === false), on = !!a[0] && run;
  return a[1] ? (on ? 'armed' : 'idle') : on ? 'on' : 'off';
}

function tileOf(c, row, pay, lite, used, pcAgeS) {
  const ids = c.x.ids, funded = c.stage === 'Funded';
  const mf = mfRow(ids, lite), mff = mf && isObj(mf.f) ? mf.f : null, co = pay && pay.coach ? pay.coach : null;
  const G = GM.goal({ key: c.key, name: c.name, plan: c.plan, stage: c.stage, balance: c.balanceN,
    payouts: num(mff && mff.pn) ?? num(co && co.payouts_n), ...(co && co.first_at_min === false ? { firstAtMin: false } : {}) });
  const plan = G.plan, kind = `${plan}:${funded ? 'funded' : 'eval'}`;
  const ready = funded && pay && pay.status === 'ready';
  const stage = c.passed ? 'passed' : ready ? 'ready' : funded ? 'funded' : 'eval';
  const stageText = { passed: 'PASSED', ready: 'PAYOUT READY', funded: 'FUNDED', eval: 'EVAL' }[stage];
  // the ring: an eval's $ to the target; a funded account's $ to the next request (the payout tracker's need, else the goals model)
  let ring;
  if (!funded) ring = { frac: G.frac, big: G.left === null ? '-' : G.left <= 0 ? 'Target' : usd(G.left), unit: G.left === null ? 'no numbers yet' : G.left <= 0 ? 'reached' : 'to pass',
    sub: `target +${usd(G.goalAt)}` + (G.profit !== null && G.profit < 0 ? ` · ${usd(-G.profit)} below the start` : ''), made: G.profit };
  else if (firstMin(mf, pay, G) && G.profit !== null) {
    // owner 2026-11-23 (docs/ACCOUNT_RULES.md "Bot extras"): the FIRST payout at MFFU's minimum ($250 at $1,350 on a 25K), then the max
    // ($1,000 at $2,100). The $ = earliestAt - the SAME MFFU profit the board shows (G.profit from the card's balance), whole dollars.
    const F = firstOf(G), left = Math.max(0, Math.round(F.at - G.profit));
    ring = { frac: Math.max(0, Math.min(1, G.profit / F.at)), big: left <= 0 ? 'Ready' : usd(left), unit: left <= 0 ? 'to ask' : '1st payout',
      sub: `1st payout at MFFU's minimum: ${usd(F.ask)} at ${usd(F.at)} profit · then ${usd(F.thenAsk)} at ${usd(F.thenAt)}`, made: G.profit, firstMin: true };
  } else ring = { frac: G.frac, big: G.left === null ? '-' : G.left <= 0 ? 'Ready' : usd(G.left), unit: G.left === null ? 'no numbers yet' : G.left <= 0 ? 'to ask' : 'to payout',
    sub: G.ask !== null ? `ask ${usd(G.ask)} at ${usd(G.goalAt)}` : '', made: G.profit };
  ring.pct = ring.frac === null || ring.frac === undefined ? null : Math.round(Math.max(0, Math.min(1, ring.frac)) * 100);
  const { cons, days } = consOf(kind, G, mf, pay);
  const todayN = num(c.ntToday) ?? c.todayN;
  const bots = arr(c.bots).filter((b) => b && !HIDE.test(b.name) && b.state !== 'paper');
  const st = armedOf(ids, lite) || (bots.length ? bots[0].state : 'unknown');
  const ntFresh = !!(c.x.nt && c.x.nt.fresh), src = row && row.src;
  const source = { kind: ntFresh || src === 'nt' ? 'nt' : src === 'bot' ? 'bot' : c.has ? 'pc' : 'none',
    text: ntFresh || src === 'nt' ? 'NinjaTrader' : src === 'bot' ? 'Bot ledger' : c.has ? 'PC report' : 'No PC numbers',
    // critic r0: a row with numbers but NO known report time read "0s ago" in green (nqdesk's age falls back to 0): unknown stays unknown
    ageS: c.has && (pcAgeS !== null && pcAgeS !== undefined || ntFresh) ? num(c.ageS) : null };
  source.age = source.ageS === null ? (c.planned ? 'plan only' : 'not reported') : A.ago(source.ageS);
  source.lvl = c.has ? ageLvl(source.ageS) : 'none';
  return {
    key: c.key, name: laneName(c.key, plan, used), plan, kind, planLabel: G.label, funded, has: c.has, stage, stageText,
    balance: c.balance, balanceN: c.balanceN, balanceSub: funded ? 'MFFU profit (from $0)' : `start ${usd(G.start)}`,
    room: { usd: c.roomN, text: c.room, of: c.roomOf, frac: c.roomFrac, lvl: c.roomLvl, note: c.roomNote || '' },
    ring, cons, days,
    today: { usd: todayN, text: todayN === null ? '-' : usd(todayN, true), lvl: todayN === null ? 'none' : todayN > 0 ? 'ok' : todayN < 0 ? 'bad' : 'none' },
    armed: { state: st, text: { armed: 'ARMED', idle: 'ARMED · OFF NOW', on: 'ON', off: 'OFF', unknown: 'NOT REPORTED' }[st] || 'NOT REPORTED', bots: bots.map((b) => b.name) },
    source, clock: c.clock ? { left: c.clock.left, lvl: c.clock.lvl, text: c.clock.leftText, hard: c.clock.hardText } : null,
    profit: G.profit, target: funded ? null : G.goalAt, eta: c.eta || '', pay: pay || null, G, seg: c.x.seg || null,
    payouts: { n: num(mff && mff.pn) ?? num(co && co.payouts_n), paid: num(mff && mff.pt) },
    dll: c.x.dll || null,   // features lane (Risk Shield): acctcore.dllOf {used, of, frac, text, lvl} | null (the daily-loss room, soft pause)   // the PC's funded tracker: payouts taken, $ paid to you
    // lead v8: a brand-new account (tonight's Rapid #2 / #3): numbers in, no trade yet = "NEW · NO TRADES YET", never a broken-looking card
    fresh: !!(c.has && Math.abs(num(G.profit) || 0) < 0.5 && !(mf && (num(mf.td) > 0 || mf.lt)) && !(c.clock && c.clock.lf)),
  };
}

/** the last real fills of an account from the PC post's board list (acct lit = the 50K, atlas; paper / open rows out), newest first */
function tradesOf(key, h, lite) {
  const acct = { zlarior: 'lit', atlas: 'atlas' }[key]; if (!acct) return [];
  const B = isObj(lite) && isObj(lite.board) ? lite.board : isObj(h) && isObj(h.board) ? h.board : {};
  return arr(B.trades).filter((t) => isObj(t) && t.acct === acct && t.src !== 'paper' && !t.open && num(t.usd) !== null)
    .sort((a, b) => (num(b.exit_t) || 0) - (num(a.exit_t) || 0) || String(b.day || '').localeCompare(String(a.day || ''))).slice(0, 5)
    .map((t) => ({ day: /^\d{4}-\d{2}-\d{2}$/.test(String(t.day || '')) ? t.day : null, side: /^(LONG|SHORT)$/.test(String(t.side)) ? t.side : null, usd: num(t.usd), r: num(t.r), exit: String(t.exit || '').slice(0, 10) }));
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
  for (const k of arr(p.checks)) out.push({ ok: !!k.ok, text: `${k.label}: ${k.text}` });   // a check row: the sheet draws its check / close icon
  if (p.need && p.need.planText) out.push(p.need.planText);
  if (p.proj && p.proj.text) out.push('Projected: ' + p.proj.text);
  const it = idleText(p.trade_by, p.idle_days, payNice); if (it) out.push('Inactivity: ' + it.text);
  return out;
}

/** the whole wall. src = { home, lite, biz, payday, forecast, ledger, coach, feedApi } */
// motion v8 r2: the same load result built again within a second (features' 3 panels, the hero, the wall) = the same model, built once
const BMEMO = new WeakMap();
export function build(src, t) {
  const m = isObj(src) ? BMEMO.get(src) : null, tt = num(t) || Date.now() / 1000;
  if (m && Math.abs(m.t - tt) < 1) return m.W;
  const W = build0(src, tt); if (isObj(src) && W) BMEMO.set(src, { t: tt, W }); return W;
}
function build0(src, t) {
  const S = isObj(src) ? src : {}, F = S.feedApi || (typeof window !== 'undefined' ? window.PC_FEED : null);
  const coach = S.coach || (typeof window !== 'undefined' ? window.PAYOUT_COACH : null) || null;
  const home = isObj(S.home) ? S.home : {}, lite = isObj(S.lite) ? S.lite : null;
  // THE merge (x-accounts-day.merged: homeOver + the life rows), shared with Command's hero; F kept for older pages without it
  // S.h = precomputed in its own task (mount). Without pc_feed.js (PC_FEED.homeOver) the post still counts through the same light dayView
  // the day $ uses (design review 15:35: cards 'not reported' next to a Today of +$390 was that split)
  const h = isObj(S.h) ? S.h : F && F.homeOver ? merged(home, lite, t, coach) : lite ? dayView(home, lite) : home;
  // defence in depth (QA 12-03: BLITZ sits in business/accounts.json): hidden rows never enter the model
  const biz = isObj(S.biz) ? { ...S.biz, accounts: arr(S.biz.accounts).filter((x) => !(isObj(x) && HIDE.test(`${x.key} ${x.name} ${arr(x.pc).join(' ')}`))) } : S.biz;
  const accts = D.accounts(h, biz, t).filter((a) => !HIDE.test(`${a.key} ${a.name}`));
  const k7 = K7.rows(lite, t).filter((r) => !HIDE.test(String(r.id))), et = etNow(t);
  const ctx = { ntTruth: D.ntTruth, lite, biz, payday: S.payday, forecast: S.forecast, nowS: t, today: K7.tradingDay(t), minuteET: et.min, etDate: et.date };
  const M = A.build(accts, k7, ctx);
  let pay = [];
  try { pay = coach ? payModel(lite, h, biz, coach, et.date || K7.tradingDay(t)) : []; } catch (_) { pay = []; }
  const used = {}, tiles = [], DAY = dayOf(dayView(home, lite), t);   // the SAME light view Command's hero uses (one derivation)
  for (const c of M.cards) {
    if (HIDE.test(`${c.key} ${c.name}`)) continue;
    c.x = A.extras(c, ctx);
    if (c.x.ids.some((i) => HIDE.test(i))) continue;
    const p = c.stage === 'Funded' ? pay.find((q) => c.x.ids.includes(String(q.id))) || null : null;
    const T0 = tileOf(c, accts.find((a) => a.key === c.key) || null, p, lite, used, M.pc.ageS);
    T0.trades = tradesOf(c.key, h, lite);
    { const id = c.x.ids.find((i) => Object.prototype.hasOwnProperty.call(DAY.byId, i)), v = id ? DAY.byId[id] : null;   // the vault's today = dayOf's, never a second rule
      T0.today = { usd: v, text: v === null ? '-' : usd(v, true), lvl: v === null ? 'none' : v > 0 ? 'ok' : v < 0 ? 'bad' : 'none', stale: DAY.stale }; }
    tiles.push(T0);
  }
  // the fleet strip
  const fundedT = tiles.filter((x) => x.funded && x.room.usd !== null), evalT = tiles.filter((x) => !x.funded && x.has && x.target);
  const made = evalT.reduce((s, x) => s + (x.profit || 0), 0), need = evalT.reduce((s, x) => s + x.target, 0);   // signed: a loss counts
  const E = ROI.earned(lite), L = isObj(S.ledger) && isObj(S.ledger.total_usd) ? S.ledger.total_usd : null;
  const lo = L ? num(L.lo) : null, hi = L ? num(L.hi) ?? lo : null, earnedUsd = E.has ? E.usd : 0;
  const T = A.totals(M.cards.filter((c) => !HIDE.test(c.key)));
  // the fleet's Today = dayOf (x-accounts-day.js): the same function Command's hero calls; only a report of today's trading day counts
  const todayOk = !DAY.stale; T.today = DAY.usd; T.todayText = DAY.usd === null ? '-' : DAY.text; T.todayLvl = DAY.lvl;
  const fleet = {
    room: fundedT.length ? fundedT.reduce((s, x) => s + x.room.usd, 0) : null, roomN: fundedT.length, fundedAny: tiles.filter((x) => x.funded).length,
    evalMade: evalT.length ? made : null, evalNeed: evalT.length ? need : null, evalFrac: need ? Math.max(0, Math.min(1, made / need)) : null, evalN: evalT.length,
    paid: E.has ? E.usd : null, paidN: E.n, paidText: E.has ? (E.n ? `${E.n} payout${E.n === 1 ? '' : 's'}` : 'none taken yet') : 'not reported',
    spentLo: lo, spentHi: hi, spentText: lo === null ? 'not recorded' : hi !== lo ? `${usd(lo)}-${usd(hi)}` : usd(lo),
    net: lo === null ? null : { lo: earnedUsd - hi, hi: earnedUsd - lo }, earnedUsd,
    today: T.today, todayText: T.todayText, todayLvl: T.todayLvl, todayStale: !todayOk,
    // THE account count + armed status for the whole page (lead 12-03): real accounts (tiles), not lanes or bots
    n: tiles.length, nLive: tiles.filter((x) => x.has).length, armed: tiles.filter((x) => x.armed.state === 'armed').length,
    on: tiles.filter((x) => x.armed.state === 'on').length, off: tiles.filter((x) => x.armed.state === 'off').length,
    idle: tiles.filter((x) => x.armed.state === 'idle').length,   // armed in config, not running now
    unknown: tiles.filter((x) => x.armed.state === 'unknown').length,
    reportT: M.pc.ageS === null ? null : t - M.pc.ageS,
  };
  // acctcore's 7-day banner names accounts by their PC name: the same alert here with lane names only (public site)
  const risk = tiles.filter((x) => x.clock && x.clock.lvl === 'bad');
  const banner = risk.length ? { level: 'bad', title: `7-day rule: ${risk.length} at risk`,
    text: `${risk.map((x) => x.name).join(', ')} · one fill resets it`
      + (M.pc.level !== 'ok' ? ` · PC ${M.pc.ageS === null ? 'silent' : A.ago(M.pc.ageS)}` : '') }
    : M.banner && M.banner.level !== 'bad' ? { level: 'warn', title: M.pc.ageS === null ? 'No PC report yet' : `PC silent · ${A.ago(M.pc.ageS)}`, text: 'last numbers shown' } : null;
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
      atlas: { name: 'ATLAS', plan: 'MFFU Builder 25K funded', balance: 25890, floor: 24990, room: 900, mll: 1000, profit: 890, today_pnl: 164, status: 'funded', dll: 600, src: 'nt' },
      trades: [{ acct: 'atlas', src: 'live', day: d(0), exit_t: t - 3600, side: 'SHORT', usd: 164.5, r: 1.6, exit: 'TARGET' }, { acct: 'atlas', src: 'live', day: d(-2), exit_t: t - 3 * 86400, side: 'LONG', usd: 325, r: 2.1, exit: 'TARGET' },
        { acct: 'atlas', src: 'live', day: d(-6), exit_t: t - 7 * 86400, side: 'SHORT', usd: -113, r: -1, exit: 'STOP' }, { acct: 'lit', src: 'live', day: d(0), exit_t: t - 5400, side: 'LONG', usd: 312, r: 0.8, exit: 'TIME' },
        { acct: 'lit', src: 'live', day: d(-1), exit_t: t - 86400, side: 'SHORT', usd: -402, r: -1, exit: 'STOP' }, { acct: 'atlas', src: 'paper', day: d(-1), side: 'LONG', usd: 999, r: 3, exit: 'TARGET' }] },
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

// ------------------------------------------------------------------------------------------------ drawing (DASH v6 "OLYMPUS DECK": the vaults)
// v6 brief: glass vault cards with CSS 3D tilt, rings through the ONE shared 3D engine (NQX.gl.view, lane gl: this lane never makes
// a WebGL context of its own), odometer numbers, a payout path, ~70% less text (numbers + icons + short labels), details in the sheet.
// Every ring also has an SVG poster (the gl lane's fallback rule: low power / reduced motion / no WebGL = still beautiful, never blank).
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
const SVGNS = 'http://www.w3.org/2000/svg';
function sv(tag, attrs) { const e = document.createElementNS(SVGNS, tag); for (const k in attrs || {}) e.setAttribute(k, String(attrs[k])); return e; }
const clamp01 = (f) => Math.max(0, Math.min(1, num(f) || 0));
const REDUCED = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } };
let UID = 0;

// a tiny stand-in when x-design.js did not load: same calls, plain looks (never blank)
const FALLBACK = {
  age(ts, o) { const s = el('span', 'x-age xa-age'); const set = () => { const a = ts == null ? null : Date.now() / 1000 - ts; s.textContent = o && o.demo ? 'DEMO' : a === null ? 'no data' : A.ago(a); }; set(); return { el: s, update: set }; },
  sheet() {
    const back = el('div', 'x-sheet-back'), sh = el('div', 'x-sheet x-root xa-fsheet'), h = el('h2', 'x-sheet__title'), x = el('button', 'x-sheet__close', ''), body = el('div', 'x-sheet__body');
    sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true'); x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.appendChild(icon('x'));
    const hd = el('div', 'x-sheet__head'); hd.append(h, x); sh.append(hd, body); back.hidden = sh.hidden = true;
    let open = false; const key = (e) => { if (e.key === 'Escape') close(); };
    function close() { open = false; back.hidden = sh.hidden = true; document.removeEventListener('keydown', key); }
    back.addEventListener('click', close); x.addEventListener('click', close);
    return { el: sh, body, open() { if (!sh.parentNode) document.body.append(back, sh); open = true; back.hidden = sh.hidden = false; document.addEventListener('keydown', key); x.focus(); }, close, isOpen: () => open };
  },
};
const KIT = () => (typeof window !== 'undefined' && window.NQX && window.NQX.design && window.NQX.design.card && window.NQX.design.tile ? window.NQX.design : null);
const DS = () => {
  const K = KIT(); if (K) return K;
  return Object.assign({
    card(o) { const c = el('section', 'x-card' + (o.cls ? ' ' + o.cls : '')), hd = el('header', 'x-card__head'), body = el('div', 'x-card__body');
      if (o.title) hd.appendChild(el('h3', 'x-card__title', o.title)); if (o.ts !== undefined || o.demo) hd.appendChild(FALLBACK.age(o.ts, { demo: o.demo }).el);
      c.append(hd, body); [].concat(o.body || []).forEach((n) => n && body.appendChild(n)); return { el: c, body, head: hd }; },
    tile(o) { const t = el('div', 'x-tile' + (o.tone === 'up' || o.tone === 'dn' ? ' is-' + o.tone : '')); t.append(el('span', 'x-tile__k', o.k), el('b', 'x-tile__v x-num', o.v == null ? '—' : o.v)); if (o.s) t.appendChild(el('span', 'x-tile__s', o.s)); return t; },
    big(o) { const w = el('div', 'x-big x-big--hero'); w.appendChild(el('b', 'x-big__usd x-num', o.usd == null ? '—' : usd(o.usd, o.sign !== false))); return { el: w }; },
    sechead(o) { const h = el('header', 'x-sechead'); h.appendChild(el('h2', null, o.title)); if (o.sub) h.appendChild(el('p', null, o.sub)); if (o.right) h.appendChild(o.right); return h; },
  }, FALLBACK);
};
const AGE = { fresh: A.PC_FRESH_S, stale: A.PC_OLD_S };   // the PC posts every 15 min: fresh <= 20 min, old > 60 min
const ARMED = { armed: ['go', 'ARMED'], idle: ['idle', 'ARMED · OFF NOW'], on: ['wait', 'ON'], off: ['halt', 'OFF'], unknown: ['off', '—'] };

const ICON_V6 = { shield: 'shield', target: 'target', coin: 'wallet', scale: 'dollar', bolt: 'bolt', cal: 'calendar', clock: 'clock', flag: 'trophy', vault: 'accounts', warn: 'warning', check: 'check', x: 'close' };
// ---- icons (one line set, 24 px grid, stroke = currentColor; swapped for design's v6 set when NQX.design.icon exists)
const ICON = {
  shield: 'M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6l7-3z',
  target: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zm0 4a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm0 4a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
  coin: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9 9.5c0-1 1.3-1.8 3-1.8s3 .8 3 1.8M9 14.5c0 1 1.3 1.8 3 1.8s3-.8 3-1.8M12 6.5v11',
  scale: 'M12 4v16M5 8h14M5 8l-3 6a3 3 0 0 0 6 0L5 8zm14 0l-3 6a3 3 0 0 0 6 0l-3-6zM8 20h8',
  bolt: 'M13 2L4 14h7l-1 8 9-12h-7l1-8z',
  cal: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2',
  flag: 'M5 21V4M5 4h11l-2 4 2 4H5',
  check: 'M5 12l5 5 9-10', x: 'M6 6l12 12M18 6L6 18', warn: 'M12 3l10 18H2L12 3zM12 10v5M12 18v.5',
  vault: 'M4 5h16v14H4zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM12 9v-1M15 12h1M7 19v2M17 19v2',
};
function icon(name, cls) {
  const IC = typeof window !== 'undefined' && window.NQX && window.NQX.icons && typeof window.NQX.icons.get === 'function' ? window.NQX.icons : null;
  const d = IC ? IC.get(ICON_V6[name] || name) : null;
  if (d && d.nodeType) { d.classList.add('xa-ic'); if (cls) d.classList.add(cls); return d; }
  const s = sv('svg', { viewBox: '0 0 24 24', class: 'xa-ic' + (cls ? ' ' + cls : ''), 'aria-hidden': 'true', fill: 'none', stroke: 'currentColor', 'stroke-width': 1.7, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
  s.appendChild(sv('path', { d: ICON[name] || ICON.vault }));
  return s;
}

// ---- odometer: each digit rolls once from 0 to its value (the brief's "short odometer tick"), the rest is static; aria = the text
function odo(text, cls, k, n) {
  // motion lane first (NQX.motion.tick: rolls only the changed digits, ends as plain text, Low mode jumps), then design's odometer, then ours
  const M = typeof window !== 'undefined' && window.NQX && window.NQX.motion && typeof window.NQX.motion.tick === 'function' ? window.NQX.motion : null;
  if (M && typeof n === 'number') { const e = el('span', 'xa-odo x-num' + (cls ? ' ' + cls : '')); if (k) e.dataset.k = k; e.setAttribute('aria-label', text); e.textContent = text;
    try { M.tick(e, 0, n, { format: (v) => usd(v) }); } catch (_) { e.textContent = text; } return e; }
  const K = KIT();
  if (K && typeof K.odometer === 'function') { const n = el('span', 'xa-odo x-num' + (cls ? ' ' + cls : '')); n.setAttribute('role', 'text'); if (k) n.dataset.k = k; n.textContent = text; K.odometer(n, text); n.setAttribute('aria-label', text); return n; }
  const w = el('span', 'xa-odo x-num' + (cls ? ' ' + cls : '')); w.setAttribute('role', 'text'); w.setAttribute('aria-label', text); if (k) w.dataset.k = k;
  const vis = el('span', 'xa-odo-v'); vis.setAttribute('aria-hidden', 'true'); vis.textContent = text; w.appendChild(vis);   // plain copy (tests, copy-paste, no-JS)
  const roll = el('span', 'xa-odo-r'); roll.setAttribute('aria-hidden', 'true');
  const strips = [];
  for (const ch of String(text)) {
    if (/\d/.test(ch)) { const d = el('span', 'xa-dg'), s = el('span', 'xa-strip'); for (let i = 0; i <= 9; i++) s.appendChild(el('span', null, String(i))); d.appendChild(s); roll.appendChild(d); strips.push([s, +ch]); }
    else roll.appendChild(el('span', 'xa-ch', ch));
  }
  w.appendChild(roll);
  if (REDUCED()) strips.forEach(([s, v]) => { s.style.transform = `translateY(${-v * 1.05}em)`; });
  else requestAnimationFrame(() => requestAnimationFrame(() => strips.forEach(([s, v], i) => { s.style.transitionDelay = `${i * 40}ms`; s.style.transform = `translateY(${-v * 1.05}em)`; })));
  return w;
}

// ---- rings: the shared 3D engine when it is there (lane gl), the SVG poster always (its fallback + the text layer)
const TONE = { up: 'var(--x-up)', warn: 'var(--x-gold)', dn: 'var(--x-dn-line)', gold: 'var(--x-gold)', violet: 'var(--x-violet)', none: 'var(--x-muted)' };   // tokens, set as style (stop-color takes var())
function ring(o) {
  const w = el('div', 'xa-ring xa-t-' + (o.tone || 'up')); w.setAttribute('role', 'img'); w.setAttribute('aria-label', `${o.label}: ${o.value}`);
  if (o.k) w.dataset.k = o.k;
  w.dataset.f = String(clamp01(o.frac)); w.dataset.tone = o.tone || 'up'; if (o.tick !== undefined && o.tick !== null) w.dataset.tick = String(clamp01(o.tick));
  const f = clamp01(o.frac), r = 26, C = 2 * Math.PI * r, id = `xag${++UID}`;
  const SZ = o.size || 84;
  const s = sv('svg', { viewBox: '0 0 64 64', width: SZ, height: SZ, class: 'xa-rsvg', 'aria-hidden': 'true' });   // fixed size: no layout shift
  const defs = sv('defs'), g = sv('linearGradient', { id, x1: 0, y1: 0, x2: 1, y2: 1 });
  g.append(sv('stop', { offset: 0, style: `stop-color:${TONE.violet}` }), sv('stop', { offset: 1, style: `stop-color:${TONE[o.tone] || TONE.up}` }));
  defs.appendChild(g); s.appendChild(defs);
  s.append(sv('circle', { cx: 32, cy: 32, r, class: 'xa-rtrack' }),
    sv('circle', { cx: 32, cy: 32, r, class: 'xa-rarc', stroke: `url(#${id})`, 'stroke-opacity': f > 0 ? 1 : 0, 'stroke-dasharray': `${(C * f).toFixed(2)} ${(C * (1 - f) + 0.01).toFixed(2)}`, transform: 'rotate(-90 32 32)' }));
  if (o.tick !== undefined && o.tick !== null) { const a = (clamp01(o.tick) * 360 - 90) * Math.PI / 180; s.appendChild(sv('line', { x1: 32 + 21 * Math.cos(a), y1: 32 + 21 * Math.sin(a), x2: 32 + 31 * Math.cos(a), y2: 32 + 31 * Math.sin(a), class: 'xa-rtick' })); }
  w.appendChild(s);
  if (o.mini) { w.classList.add('xa-ring--s'); return w; }
  const mid = el('div', 'xa-rmid'); mid.style.height = `${SZ}px`;
  const vb = el('b', 'x-num', o.value); if (o.vk) vb.dataset.k = o.vk; dec(vb, o.value);
  mid.append(vb, el('small', null, o.sub || ''));
  w.appendChild(mid);
  if (o.label) w.appendChild(el('span', 'xa-rlab', o.label));
  return w;
}
/** a secondary gauge: a 46 px ring + label / value / sub beside it (critic r1: Room is the hero ring, the rest are chips) */
function chip(o) {
  const c = el('div', 'xa-chip'); if (o.k) c.dataset.k = o.k; c.setAttribute('role', 'img'); c.setAttribute('aria-label', `${o.label}: ${o.value}${o.sub ? ' ' + o.sub : ''}`);
  if (o.dn) c.classList.add('xa-t-dn');
  const r = ring({ ...o, k: null, size: 46, mini: true }); c.appendChild(r);
  const t = el('div', 'xa-ct'); t.append(el('span', 'xa-rlab', o.label), el('b', 'xa-cv x-num xa-' + (o.dn ? 'dn' : 'n'), o.value)); if (o.sub) t.appendChild(el('small', null, o.sub));
  c.appendChild(t);
  return c;
}
/** v7 energy bar: N cells that charge one after another up to the real fraction (a gold tick = a rule line). Same text classes as the chip. */
const CELLS = 18;
/** design v7: a number decodes in (scramble -> the exact text, 300 ms; instant under reduced motion); the text is set first, so it is never blank */
function dec(node, text) { const K = KIT(); if (K && typeof K.decode === 'function' && text && text !== '—') { try { K.decode(node, String(text)); } catch (_) { node.textContent = text; } } }
function energy(o) {
  const w = el('div', 'xa-energy xa-t-' + (o.tone || 'up') + (o.dn ? ' xa-t-dn' : '')); if (o.k) w.dataset.k = o.k;
  w.setAttribute('role', 'meter'); w.setAttribute('aria-valuemin', '0'); w.setAttribute('aria-valuemax', '100');
  const f = clamp01(o.frac); w.setAttribute('aria-valuenow', String(Math.round(f * 100))); w.setAttribute('aria-label', `${o.label}: ${o.value}${o.sub ? ' ' + o.sub : ''}`);
  const top = el('div', 'xa-etop'), cv = el('b', 'xa-cv x-num xa-' + (o.dn ? 'dn' : 'n'), o.value); top.append(el('span', 'xa-rlab', o.label), cv); dec(cv, o.value);
  const bar = el('div', 'xa-cells'); bar.setAttribute('aria-hidden', 'true');
  const lit = o.frac === null || o.frac === undefined ? 0 : Math.max(f > 0 ? 1 : 0, Math.round(f * CELLS));
  for (let i = 0; i < CELLS; i++) { const c = el('i', i < lit ? 'on' : ''); c.style.setProperty('--d', `${i * 28}ms`); bar.appendChild(c); }
  if (o.tick !== undefined && o.tick !== null) { const t = el('i', 'xa-etick'); t.style.left = `${Math.round(clamp01(o.tick) * 100)}%`; bar.appendChild(t); }
  w.append(top, bar);
  if (o.sub) w.appendChild(el('small', 'xa-esub', o.sub));
  return w;
}
/** v7 armed = a live shield chip (the PC's `ar` block); nothing when the PC did not send it */
function shield(state) {
  const v = { armed: ['go', 'ARMED'], idle: ['idle', 'ARMED · OFF NOW'], on: ['wait', 'ON · NOT ARMED'], off: ['halt', 'OFF'] }[state]; if (!v) return null;
  const c = el('span', 'xa-shield xa-a-' + v[0]); c.dataset.k = 'armed'; c.setAttribute('role', 'status'); c.setAttribute('aria-label', `Bot ${v[1].toLowerCase()}`);
  c.append(icon('shield'), el('span', null, v[1])); return c;
}
/** v7 payouts = gold coins: MFFU pays a Builder 5 sim payouts (then live): taken = gold, the rest = empty slots; Rapid has no cap (count only) */
function coins(T) {
  if (!T.funded) return null;
  const n = T.payouts && T.payouts.n !== null && T.payouts.n !== undefined ? T.payouts.n : null, cap = /^builder/.test(T.plan) ? 5 : null;
  const w = el('div', 'xa-coins'); w.dataset.k = 'coins'; w.setAttribute('role', 'img');
  w.setAttribute('aria-label', n === null ? 'Payouts: not reported' : `Payouts: ${n}${cap ? ` of ${cap}` : ''}${T.payouts.paid ? `, ${usd(T.payouts.paid)} paid to you` : ''}`);
  const row = el('span', 'xa-crow'); row.setAttribute('aria-hidden', 'true');
  const slots = cap || Math.max(1, Math.min(8, (n || 0) + 1));
  for (let i = 0; i < slots; i++) row.appendChild(el('i', 'xa-coin' + (n !== null && i < n ? ' on' : '')));
  const txt = el('span', 'xa-ctxt'); txt.append(el('span', 'xa-rlab', 'Payouts'), el('b', 'x-num', n === null ? '—' : `${n}${cap ? `/${cap}` : ''}`),
    el('small', null, T.payouts && T.payouts.paid ? `${usd(T.payouts.paid)} paid` : n === 0 ? 'none yet' : ''));
  w.append(row, txt); return w;
}
/** v7 holo frame: HUD corner brackets, an edge light sweep, a scan line (decoration only, aria-hidden; still under reduced motion) */
function holo(card) {
  if (KIT() && typeof KIT().holo === 'function') return;   // design v7: card() is already a holo panel
  card.classList.add('xa-holo');
  for (const k of ['tl', 'tr', 'bl', 'br']) { const b = el('span', 'xa-hud xa-hud-' + k); b.setAttribute('aria-hidden', 'true'); card.appendChild(b); }
  const sw = el('span', 'xa-sweep'), sc = el('span', 'xa-scan'); sw.setAttribute('aria-hidden', 'true'); sc.setAttribute('aria-hidden', 'true'); card.append(sw, sc);
}
/** the card's rings as ONE view of the shared engine (lane gl, NQX.gl.view: one WebGL context for the page). Still view: it renders
 *  when a gauge moves (c.invalidate). The SVG posters stay in the DOM under the engine's canvas: quality 'off' (reduced motion, Save-Data,
 *  no WebGL, slow phone) = the posters alone (the poster fn is a no-op), the text layer always sits on top. Never a WebGL context here. */
const GLC = { up: 'mint', warn: 'gold', gold: 'gold', dn: 'red', violet: 'violet', none: 'violetMid' };
// v8 money stream: gold motes flow from where the account IS (the goal bar's fill) to the pass / payout target (its end); more motes the
// closer it is. Real progress only (none at 0 or done); in the vault's own gl view (the ONE shared context), so reduced motion = none.
let DOT = null;
function dotTex(T3) {   // a soft round mote as a 16x16 data texture (no 2D canvas)
  if (DOT) return DOT;
  const N = 16, d = new Uint8Array(N * N * 4);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const r = Math.hypot(x - 7.5, y - 7.5) / 8, a = Math.max(0, 1 - r) ** 2; d.set([255, 255, 255, Math.round(a * 255)], (y * N + x) * 4); }
  DOT = new T3.DataTexture(d, N, N); DOT.needsUpdate = true; return DOT;
}
function moneyStream(c, frac, colr) {
  const T3 = c.THREE; if (!T3 || !(frac > 0 && frac < 1)) return null;
  if (c.h && typeof c.h.emitter === 'function') {   // gl v8 (dash8-gl f6cda081): the engine's GPU emitter, money preset, aimed along the bar
    const tier = (window.NQX.gl && window.NQX.gl.tier) || 'high', k = tier === 'low' ? 0.5 : 1, life = 1.4;
    const em = c.h.emitter({ preset: 'money', shape: 'point', max: tier === 'low' ? 160 : 400, life, size: 0.17, spread: 0.12, dir: [1, 0, 0], gravity: [0, 0, 0], drag: 0, rate: 0 });
    c.scene.add(em);
    const E = { gl: true, a: [0, 0], b: [0, 0], amp: 0, tick() {} };
    E.place = () => { const d = Math.max(0.01, E.b[0] - E.a[0]); em.set({ at: [E.a[0], E.a[1], 0.05], speed: d / (life * 1.4), spread: Math.min(0.3, E.amp / d) }); em.rate = Math.round((8 + 22 * frac) * k); };
    return E;
  }
  const n = Math.round(10 + 26 * frac), pos = new Float32Array(n * 3), ph = new Float32Array(n), jy = new Float32Array(n);
  for (let i = 0; i < n; i++) { ph[i] = i / n; jy[i] = (Math.random() * 2 - 1); }
  const geo = new T3.BufferGeometry(); geo.setAttribute('position', new T3.BufferAttribute(pos, 3));
  const mat = new T3.PointsMaterial({ map: dotTex(T3), color: colr, size: 0.22, transparent: true, opacity: 1, blending: T3.AdditiveBlending, depthWrite: false });
  const pts = new T3.Points(geo, mat); pts.frustumCulled = false; c.scene.add(pts);
  const M = { a: [0, 0], b: [0, 0], amp: 0.05, t0: performance.now(), n };
  M.tick = () => {
    const e = (performance.now() - M.t0) / 1000;
    for (let i = 0; i < n; i++) {
      const k = (ph[i] + e * 0.32) % 1, q = k * k * (3 - 2 * k);   // ease in-out: motes gather speed then settle into the target
      pos[i * 3] = M.a[0] + (M.b[0] - M.a[0]) * q; pos[i * 3 + 1] = M.a[1] + jy[i] * M.amp * Math.sin(Math.PI * k) + 0.012 * Math.sin(e * 6 + i); pos[i * 3 + 2] = 0.05;
    }
    geo.attributes.position.needsUpdate = true;
  };
  return M;
}

function glRings(row, specs, money) {
  const G = typeof window !== 'undefined' && window.NQX && window.NQX.gl && typeof window.NQX.gl.view === 'function' ? window.NQX.gl : null;
  if (!G) return null;
  try {
    return G.view(row, (c) => {
      // v7 (gl faaf2557): the hero = the v6 ringGauge (solid arc + track) with an energyRing over it (flowing light on the filled part = the
      // real room %); exact palette (toneMap off). Older engines: the ringGauge alone, still.
      const C = c.C || {}, flow = typeof c.h.energyRing === 'function';
      const mk = (sp) => {
        const col = C[GLC[sp.tone]] || GLC[sp.tone] || 'mint';
        const g = c.h.ringGauge({ radius: 1, tube: 0.1, value: 0, segments: sp.big ? 96 : 48, color: col, track: sp.big ? 'violet' : 'violetMid', ...(sp.tick !== null ? { ticks: [{ at: sp.tick, color: 'gold' }] } : {}) });   // ticks = the rule line (gl 9c65b1c6)
        if (!(sp.big && flow)) return g;
        const e = c.h.energyRing({ radius: 1, tube: 0.05, value: 0, color: col, dashes: 30, speed: 0.4 }); e.position.z = 0.02;
        const grp = new c.THREE.Group(); grp.add(g, e); grp.set = (v) => Math.max(g.set(v), e.set(v)); return grp;
      };
      const gs = specs.map((sp) => { const g = mk(sp); c.scene.add(g); return g; });
      const place = (w, h) => {
        if (!w || !h) return;
        const vh = 2 * c.camera.position.z * Math.tan((c.camera.fov * Math.PI) / 360), upp = vh / h, svgs = [...row.querySelectorAll('.xa-ring .xa-rsvg')];
        const R = row.getBoundingClientRect();
        gs.forEach((g, i) => {
          const r = svgs[i] ? svgs[i].getBoundingClientRect() : null; if (!r) return;
          const cx = r.left + r.width / 2 - R.left, cy = r.top + r.height / 2 - R.top;
          g.position.set((cx - w / 2) * upp, (h / 2 - cy) * upp, 0); g.scale.setScalar((r.width * 26 / 64) * upp);
        });
      };
      // v8 3D: the hero ring leans back and follows the page tilt (frame's --nq-tx / --nq-ty on <html>) + a slow sway; read every 250 ms
      const hero = gs[specs.findIndex((sp) => sp.big)] || null, RS = document.documentElement; let tx = 0, ty = 0, rd = 0;
      // v8 critic r2: a glowing satellite orbits the room ring's head (the real room %), in depth (it passes in front of and behind the ring)
      const hs = specs.find((sp) => sp.big), sat = hero && hs && hs.frac > 0 && c.h.glowSprite ? c.h.glowSprite('gold', 0.42) : null;
      if (sat) hero.add(sat);
      const mny = money ? moneyStream(c, money.frac, c.h.color ? c.h.color('gold') : (c.C || {}).gold) : null;
      const placeM = (w, h) => {
        if (!mny) return;
        const vh = 2 * c.camera.position.z * Math.tan((c.camera.fov * Math.PI) / 360), upp = vh / h, R = row.getBoundingClientRect(), b = row.querySelector('[data-k="ring-goal"] .xa-cells');
        if (!b) return; const r = b.getBoundingClientRect(), y = h / 2 - (r.top + r.height / 2 - R.top), xa = r.left - R.left + r.width * money.frac, xb = r.right - R.left;
        mny.a = [(xa - w / 2) * upp, y * upp]; mny.b = [(xb - w / 2) * upp, y * upp]; mny.amp = r.height * 1.4 * upp; if (mny.place) mny.place();
      };
      place(row.clientWidth, row.clientHeight); placeM(row.clientWidth, row.clientHeight);
      let ms = 0; gs.forEach((g, i) => { ms = Math.max(ms, g.set(specs[i].frac)); });
      if (c.invalidate) c.invalidate(ms + 120);
      row.classList.add('xa-gl');
      if (mny) row.classList.add('xa-flow');
      return {
        update(dt, t) {
          if (hero) {
            const now = performance.now();
            if (now - rd > 250) { rd = now; const cs = getComputedStyle(RS); tx = parseFloat(cs.getPropertyValue('--nq-tx')) || 0; ty = parseFloat(cs.getPropertyValue('--nq-ty')) || 0; }
            const sw = Math.sin(now / 2400) * 0.06;
            hero.rotation.x += ((-0.32 + ty * 0.35) - hero.rotation.x) * 0.08; hero.rotation.y += ((sw + tx * 0.35) - hero.rotation.y) * 0.08;
          }
          if (sat) { const a = Math.PI / 2 - hs.frac * Math.PI * 2, e = performance.now() / 900; sat.position.set(Math.cos(a) * (1 + 0.2 * Math.cos(e)), Math.sin(a) * (1 + 0.2 * Math.cos(e)), 0.28 * Math.sin(e)); }
          if (mny) mny.tick();
        },
        resize(w, h) { place(w, h); placeM(w, h); if (c.invalidate) c.invalidate(60); },
        dispose() { row.classList.remove('xa-gl', 'xa-flow'); },
      };
    }, { still: !(G.h && typeof G.h.energyRing === 'function') && typeof G.world !== 'object', fx: { bloom: 0.3, threshold: 0.85, toneMap: false }, backdrop: 0.85, poster() { return () => {}; } });   // the flow = a live view (gl pauses it off screen)
  } catch (_) { return null; }   // the posters stay
}

// ---- the section head, the ONE hero (the room above the floors of the funded accounts) and the stat tiles
function fleetHead(W, demo) {
  const D = DS(), f = W.fleet, box = el('section', 'xa-fleet'); box.setAttribute('aria-label', 'All accounts together');
  const cnt = el('span', 'xa-count'); cnt.dataset.k = 'count';
  // critic r2: a chip. critic r3 / qa: the PC sent no armed state (no `ar`) = "armed —" grey, never "0 of 4" (that reads as "the bots are off")
  const known = f.n - f.unknown;
  // qa 12-04: armed in config but not running (idle) -> lead with how many are ON: "0 of 4 on · 4 armed", amber, never "4 ARMED"
  const idle = f.idle || 0, onN = f.armed + f.on;
  cnt.textContent = !known ? 'armed —' : idle ? `${onN} of ${f.n} on · ${f.armed + idle} armed${f.unknown ? ` · ${f.unknown} —` : ''}`
    : `${f.armed === f.n ? f.armed : `${f.armed} of ${f.n}`} armed${f.on ? ` · ${f.on} on` : ''}${f.off ? ` · ${f.off} off` : ''}${f.unknown ? ` · ${f.unknown} —` : ''}`;
  cnt.classList.add(!known ? 'xa-c-none' : f.armed === f.n ? 'xa-c-ok' : f.off && !idle ? 'xa-c-dn' : 'xa-c-warn');
  cnt.setAttribute('aria-label', !known ? `${f.n} accounts, armed state not reported` : idle ? `${f.n} accounts, ${onN} running, ${f.armed + idle} armed, ${idle} armed but off now`
    : `${f.n} accounts, ${f.armed} armed${f.on ? `, ${f.on} on` : ''}${f.off ? `, ${f.off} off` : ''}${f.unknown ? `, ${f.unknown} not reported` : ''}`);
  box.appendChild(D.sechead({ icon: 'accounts', title: 'Accounts', right: cnt }));
  // the hero: one raised card, label + age chip, the giant $ (count-up then odometer); room is not a P&L: no sign
  const hc = D.card({ raise: true, tilt: true, z: 3, live: true, cls: 'x-hero xa-hero0', ts: f.reportT, demo, ageOpts: AGE, title: 'Funded room', icon: 'shield' });
  const hb = D.big({ usd: f.room, sign: false, size: 'hero', live: false });
  hb.el.dataset.k = 'f-room'; hb.el.setAttribute('aria-label', f.room === null ? '—' : usd(f.room));
  hc.body.append(hb.el, el('p', 'xa-hsub', f.roomN ? `${f.roomN} funded · above the floor` : f.fundedAny ? `${f.fundedAny} funded · room not reported` : 'no funded account'));
  hc.el.appendChild(el('span', 'x-hero__floor'));
  box.appendChild(hc.el);
  const net = f.net, g = el('div', 'x-grid xa-tiles');
  const T = (o, k) => { const t = D.tile(o); const v = t.querySelector('.x-tile__v'); if (v) { v.dataset.k = k; v.setAttribute('aria-label', o.v); } return t; };
  g.append(T({ k: 'Evals', icon: 'target', v: f.evalMade === null ? '—' : usd(f.evalMade, true), s: f.evalN ? `${Math.round((f.evalFrac || 0) * 100)}% of ${usd(f.evalNeed)}` : '—', tone: f.evalMade > 0 ? 'up' : f.evalMade < 0 ? 'dn' : '' }, 'f-evals'),
    T({ k: 'Banked', icon: 'wallet', v: f.paid === null ? '$0' : usd(f.paid), s: f.paidN ? `${f.paidN} payout${f.paidN === 1 ? '' : 's'}` : 'none yet', tone: f.paid > 0 ? 'up' : '' }, 'f-banked'),
    T({ k: 'Net', icon: 'dollar', v: net ? usd(net.lo, true) : '—', s: net ? `spent ${f.spentText}` : 'no cost data', tone: net && net.hi < 0 ? 'dn' : net ? 'up' : '' }, 'f-net'),
    T({ k: 'Today', icon: 'bolt', v: f.todayText === '-' ? '—' : f.todayText, s: f.todayStale ? 'no report today' : 'all accounts', tone: f.todayLvl === 'ok' ? 'up' : f.todayLvl === 'bad' ? 'dn' : '' }, 'f-today'));
  box.appendChild(g);
  return box;
}

// ---- the payout path: today -> 1st payout (MFFU minimum) -> the max; an ETA only from the PC's own payout card (never a guess)
export function pathOf(T) {
  if (!T.funded || T.G.profit === null || T.G.goalAt === null) return null;
  const P = T.G, first = !!T.ring.firstMin, steps = [{ k: 'now', label: 'Today', usd: P.profit, at: 0 }];
  const F = first ? firstOf(P) : { thenAsk: P.ask, thenAt: P.goalAt };
  if (first) steps.push({ k: 'first', label: '1st payout', ask: F.ask, at: F.at });
  steps.push({ k: 'max', label: first ? 'Then' : 'Payout', ask: F.thenAsk, at: F.thenAt });
  const eta = T.pay && T.pay.proj && T.pay.proj.src === 'pc' && T.pay.proj.date ? T.pay.proj.date : null;
  return { steps, frac: clamp01(P.profit / F.thenAt), eta };
}
function pathEl(T) {
  const p = pathOf(T); if (!p) return null;
  const w = el('div', 'xa-path'); w.setAttribute('role', 'img');
  w.setAttribute('aria-label', 'Payout path: ' + p.steps.map((s) => s.k === 'now' ? `today ${usd(s.usd, true)}` : `${s.label} ${usd(s.ask)} at ${usd(s.at)}`).join(', ') + (p.eta ? `, the PC says about ${p.eta}` : ''));
  const tr = el('div', 'xa-ptrack'), fl = el('i', 'xa-pfill'); fl.style.width = `${Math.round(p.frac * 100)}%`; tr.appendChild(fl);
  for (const s of p.steps) {
    const x = s.k === 'now' ? p.frac : s.at / p.steps[p.steps.length - 1].at, n = el('span', 'xa-pnode xa-pn-' + s.k + (T.G.profit >= (s.at || 0) && s.k !== 'now' ? ' xa-done' : ''));
    n.style.left = `${Math.round(clamp01(x) * 100)}%`; n.dataset.k = 'path-' + s.k;
    const lab = el('span', 'xa-plab'); lab.append(el('b', 'x-num', s.k === 'now' ? usd(s.usd, true) : usd(s.ask)), el('small', null, s.k === 'now' ? 'today' : `at ${usd(s.at)}`));
    n.appendChild(lab); tr.appendChild(n);
  }
  w.appendChild(tr);
  if (p.eta) {   // v8 payout ETA beacon: ONLY the PC payout card's own date (never a guess), pulsing on the payout node
    const last = tr.querySelector('.xa-pn-max'); if (last) { const b = el('i', 'xa-beacon'); b.dataset.k = 'beacon'; last.appendChild(b); }
    const e = el('small', 'xa-peta', `PC: ~${payNice(p.eta)}`); e.dataset.k = 'eta'; w.appendChild(e);
  }
  return w;
}

// v8 the 7-day clock as an orbit: 7 day-moons round a track (lit = days left, in the clock's colour), a gold marker on today, a comet
// circling (CSS; still under reduced motion). The same T.seg / T.clock the sheet's bar uses.
function orbit(T) {
  const seg = T.seg || [], left = Math.max(0, Math.min(7, T.clock.left)), o = sv('svg', { class: 'xa-orb', viewBox: '0 0 40 40', width: 26, height: 26, 'aria-hidden': 'true' });
  o.append(sv('circle', { cx: 20, cy: 20, r: 15, class: 'xa-otrack' }), sv('circle', { cx: 20, cy: 20, r: 15, class: 'xa-ocomet', pathLength: 100 }));
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * Math.PI * 2 - Math.PI / 2, on = seg[i] && seg[i] !== 'spent';
    o.appendChild(sv('circle', { cx: (20 + 15 * Math.cos(a)).toFixed(2), cy: (20 + 15 * Math.sin(a)).toFixed(2), r: i === left - 1 ? 3.6 : 2.6, class: 'xa-om' + (on ? ' xa-om-' + seg[i] : '') + (i === left - 1 ? ' xa-onow' : '') }));
  }
  o.appendChild(sv('circle', { cx: 20, cy: 20, r: 5, class: 'xa-ocore xa-oc-' + (T.clock.lvl || 'ok') }));
  return o;
}

// ---- one vault
function vault(T, onOpen, demo, nowS) {
  const D = DS(), av = ARMED[T.armed.state] || ARMED.unknown;
  const C = D.card({ title: T.name, icon: T.funded ? 'trophy' : 'target', ts: T.source.ageS === null ? null : nowS - T.source.ageS, demo, ageOpts: AGE, tilt: true, z: T.funded ? 3 : 2,
    micro: T.source.kind === 'none' ? undefined : `SRC ${T.source.kind === 'nt' ? 'NINJATRADER' : T.source.kind === 'bot' ? 'BOT LEDGER' : 'PC REPORT'}`,
    cls: `xa-vault xa-st-${T.stage}` + (T.has ? '' : ' xa-nodata') });
  const art = C.el, inner = C.body;
  art.dataset.key = T.key; art.dataset.stage = T.stage; art.tabIndex = 0; art.setAttribute('role', 'button');
  art.setAttribute('aria-label', `${T.name}, ${T.stageText}, room ${T.room.text}. Open details.`);
  const ttl = art.querySelector('.x-card__title'); if (ttl) ttl.dataset.k = 'name';
  const ag = art.querySelector('.x-card__head .x-age'); if (ag) { ag.dataset.k = 'age'; ag.title = `${T.source.text} · ${ag.title || ''}`; }
  // line 1: stage · armed · source; line 2: balance · today
  const hd = el('div', 'xa-vh');
  const stg = el('span', 'xa-stage', T.stageText); stg.dataset.k = 'stage';
  const src = el('span', 'xa-src', T.source.kind === 'nt' ? 'NinjaTrader' : T.source.kind === 'bot' ? 'Ledger' : T.source.kind === 'pc' ? 'PC' : ''); src.dataset.k = 'src';
  hd.appendChild(stg);
  if (T.fresh) { const nw = el('span', 'xa-new', 'NEW · NO TRADES YET'); nw.dataset.k = 'new'; hd.appendChild(nw); }
  const sh = shield(T.armed.state); if (sh) hd.appendChild(sh);
  const mic = art.querySelector('.x-micro');   // design v7's micro label carries the source: no second caption
  if (mic) { mic.dataset.k = 'src'; mic.title = T.source.text; } else hd.appendChild(src);
  holo(art);
  inner.appendChild(hd);
  if (!T.has) {   // critic r1: an account with no numbers yet = one short row, never a card of dashes
    art.classList.add('xa-mini'); src.textContent = 'not reported'; if (!src.isConnected) hd.appendChild(src);
    const open = () => onOpen(T); art.addEventListener('click', open);
    art.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
    return art;
  }
  const sub = el('div', 'xa-vsub');
  const bal = el('span', 'x-num', `${T.balance}${T.funded ? ' profit' : ''}`); bal.dataset.k = 'bal';
  const tod = el('span', 'x-num xa-' + T.today.lvl, T.today.text === '-' ? 'today —' : `${T.today.text} today`); tod.dataset.k = 'today';
  sub.append(bal, tod);
  inner.appendChild(sub);
  // the hero ring (ROOM: the $ to the floor inside, % left under it) + 2 chips (to pass / to the 1st payout, best day vs the rule or days)
  const main = el('div', 'xa-main x-lift');
  const roomTone = T.room.lvl === 'bad' ? 'dn' : T.room.lvl === 'warn' ? 'warn' : T.room.lvl === 'none' ? 'none' : 'up';
  const hr = ring({ k: 'ring-room', vk: 'room', label: '', frac: T.room.frac, value: T.room.usd === null ? '—' : T.room.text, size: 124,
    sub: T.room.frac === null ? 'room · not reported' : `room · ${Math.round(T.room.frac * 100)}% left`, tone: roomTone });
  hr.classList.add('xa-ring--hero', 'xa-r-' + T.room.lvl);
  const side = el('div', 'xa-side2');
  side.appendChild(energy({ k: 'ring-goal', label: T.ring.firstMin ? '1st payout' : T.funded ? 'Payout' : 'Pass', frac: T.ring.frac, value: T.ring.big,
    sub: T.ring.big === 'Ready' || T.ring.big === 'Target' ? '' : `to go · ${T.ring.pct === null ? '—' : T.ring.pct + '%'} charged`, tone: T.stage === 'ready' || T.ring.big === 'Target' ? 'gold' : 'up' }));
  if (!T.cons.none) side.appendChild(energy({ k: 'ring-cons', label: `Best day ≤${Math.round(T.cons.rule * 100)}%`, frac: T.cons.frac === null ? 0 : Math.min(1, T.cons.frac), tick: T.cons.rule,
    value: T.cons.frac === null ? '—' : `${Math.round(T.cons.frac * 100)}%`, dn: T.cons.ok === false, tone: T.cons.ok === false ? 'dn' : T.cons.frac === null ? 'none' : 'up' }));
  else side.appendChild(energy({ k: 'ring-days', label: 'Traded days', frac: T.days.need ? Math.min(1, (T.days.n || 0) / T.days.need) : T.days.n ? 1 : 0,
    value: T.days.n === null ? '—' : `${T.days.n} day${T.days.n === 1 ? '' : 's'}`, sub: T.days.n === null ? '' : T.days.need && !T.days.ok ? `of ${T.days.need} needed` : 'min days met',
    tone: T.days.ok ? 'up' : 'warn' }));
  main.append(hr, side);
  inner.appendChild(main);
  main.dataset.k = 'rings';
  art.__xaGl = () => glRings(main, [...main.querySelectorAll('.xa-ring')].map((r) => ({ frac: +r.dataset.f || 0, tone: r.dataset.tone || 'up', big: r.classList.contains('xa-ring--hero'), tick: r.dataset.tick !== undefined ? +r.dataset.tick : null })),
    T.ring.frac > 0 && T.ring.frac < 1 && T.ring.big !== 'Ready' ? { frac: T.ring.frac } : null);
  // foot: traded days (when the third ring is the rule) + the 7-day clock
  const ft = el('div', 'xa-vf');
  if (!T.cons.none && T.days.need !== null) { const d = el('span', 'xa-fi' + (T.days.ok ? ' xa-up' : ' xa-warn')); d.append(icon('cal'), el('span', 'x-num', `${T.days.n ?? '—'}/${T.days.need}`)); d.dataset.k = 'days'; d.title = T.days.text; ft.appendChild(d); }
  if (T.clock) { const c = el('span', 'xa-fi xa-' + (T.clock.lvl === 'ok' ? 'up' : T.clock.lvl === 'warn' ? 'warn' : 'dn')); c.append(T.seg ? orbit(T) : icon('clock'), el('span', 'x-num', T.clock.left < 0 ? 'PAST' : `${T.clock.left}d`)); c.dataset.k = 'k7'; c.classList.add('xa-k7o'); c.title = `7-day rule: ${T.clock.text}`; ft.appendChild(c); }
  if (ft.childNodes.length) inner.appendChild(ft);
  const cn = coins(T); if (cn) inner.appendChild(cn);
  try { const K = KIT(); if (K && typeof K.parallax === 'function') K.parallax(art, 0.03); } catch (_) { /* no parallax */ }
  const pe = pathEl(T); if (pe) { inner.appendChild(pe); art.classList.add('xa-haspath'); }
  const open = () => onOpen(T);
  art.addEventListener('click', open);
  art.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
  return art;
}

// ---- the detail sheet: short rules, last trades, the 7-day clock, the payout math (the long rule list folded)
const SHORT = {
  'builder50k:eval': [['Max loss', '$2,000 EOD · stops $50,100'], ['Daily loss', '$1,000 soft'], ['Target', '+$3,000'], ['Best day', 'no rule'], ['Min days', '1']],
  'builder25k:eval': [['Max loss', '$1,000 EOD · stops $25,100'], ['Daily loss', '$600 soft'], ['Target', '+$1,500'], ['Best day', 'no rule'], ['Min days', '1']],
  'builder25k:funded': [['Max loss', '$1,000 EOD · floor stops +$100'], ['Daily loss', '$600 soft'], ['Buffer', '$1,100'], ['Best day', '≤ 50% of the cycle'], ['Min days', '2 a cycle'], ['Payouts', '$250 at $1,350 · then $1,000 at $2,100']],
  'builder50k:funded': [['Max loss', '$2,000 EOD · floor stops +$100'], ['Daily loss', '$1,000 soft'], ['Buffer', '$2,100'], ['Best day', '≤ 50% of the cycle'], ['Min days', '2 a cycle'], ['Payouts', '$500-$2,000 · max at $4,100']],
  'rapid25:eval': [['Max loss', '$1,000 EOD · stops +$100'], ['Daily loss', '$500 soft (option)'], ['Target', '+$1,500'], ['Best day', '≤ 30% of profit'], ['Min days', '4']],
  'rapid25:funded': [['Max loss', '$1,000 EOD · keep $100'], ['News', 'flat ±2 min'], ['Buffer', '$1,100'], ['Best day', 'no rule'], ['Payouts', 'daily · $500 min · 90%']],
};
SHORT['rapid50:eval'] = SHORT['rapid25:eval']; SHORT['rapid50:funded'] = SHORT['rapid25:funded'];
const TRADE_ACCT = { zlarior: 'lit', atlas: 'atlas' };
function sheetBody(T, demo) {
  const out = [];
  const head = el('div', 'xa-shead');
  head.append(el('span', 'xa-stage', T.stageText), el('span', null, (RULES[T.kind] || { title: T.planLabel }).title));
  out.push(head);
  const kpi = el('div', 'x-grid xa-skpi'), D = DS();
  const k = (label, v, tone, key) => { const c = D.tile({ k: label, v, tone: tone === 'gold' ? '' : tone }); c.dataset.k = key; if (tone === 'gold') c.classList.add('xa-gold'); return c; };
  kpi.append(k('Balance', T.balance, '', 's-bal'), k('Room', T.room.text, T.room.lvl === 'bad' ? 'dn' : '', 's-room'),
    k(T.ring.firstMin ? 'To 1st payout' : T.funded ? 'To payout' : 'To pass', T.ring.big, 'gold', 's-goal'), k('Today', T.today.text, T.today.lvl === 'ok' ? 'up' : T.today.lvl === 'bad' ? 'dn' : '', 's-today'));
  out.push(kpi);
  // rules, short
  out.push(el('h3', 'xa-h3', 'Rules'));
  const dl = el('dl', 'xa-rules');
  for (const [a, b] of SHORT[T.kind] || []) dl.append(el('dt', null, a), el('dd', null, b));
  const now = el('dd', 'xa-' + (T.cons.ok === false ? 'dn' : 'up'), T.cons.none ? '—' : T.cons.frac === null ? '—' : `${Math.round(T.cons.frac * 100)}% now`);
  dl.append(el('dt', null, 'Best day now'), now, el('dt', null, 'Days now'), el('dd', 'x-num', T.days.need === null ? String(T.days.n ?? '—') : `${T.days.n ?? '—'} / ${T.days.need}`));
  out.push(dl);
  // the 7-day clock
  out.push(el('h3', 'xa-h3', '7-day clock'));
  if (T.clock) {
    const k7 = el('div', 'xa-k7'); k7.setAttribute('role', 'img'); k7.setAttribute('aria-label', `7-day rule: ${T.clock.text}`);
    const seg = T.seg || []; for (let i = 0; i < 7; i++) k7.appendChild(el('i', 'xa-k7s xa-k7-' + (seg[i] || 'spent')));
    out.push(k7, el('p', 'xa-k7t xa-' + (T.clock.lvl === 'ok' ? 'up' : T.clock.lvl === 'warn' ? 'warn' : 'dn'), `${T.clock.text} · ${T.clock.hard}`));
  } else out.push(el('p', 'xa-dim', '— not reported'));
  // last trades (the PC post's board list, real fills only)
  out.push(el('h3', 'xa-h3', 'Last trades'));
  if (T.trades && T.trades.length) {
    const ul = el('ul', 'xa-trades');
    for (const t of T.trades) {
      const li = el('li'); li.append(el('span', 'x-num xa-dim', t.day ? payNice(t.day) : '—'), el('span', 'xa-side xa-' + (t.side === 'LONG' ? 'up' : 'dn'), t.side || '—'),
        el('b', 'x-num xa-' + (t.usd > 0 ? 'up' : t.usd < 0 ? 'dn' : 'n'), usd(t.usd, true)), el('span', 'xa-dim', [t.r !== null ? `${t.r > 0 ? '+' : ''}${t.r.toFixed(1)}R` : '', t.exit || ''].filter(Boolean).join(' · ')));
      ul.appendChild(li);
    }
    out.push(ul);
  } else out.push(el('p', 'xa-dim', '— none in the PC post'));
  // the payout / pass math (checks), then every rule folded
  out.push(el('h3', 'xa-h3', T.funded ? 'Payout math' : 'Pass math'));
  const ul = el('ul', 'xa-math');
  for (const l of dateMath(T)) { const chk = isObj(l), li = el('li', chk ? (l.ok ? 'ok' : 'no') : ''); if (chk) { li.appendChild(icon(l.ok ? 'check' : 'x')); li.setAttribute('aria-label', `${l.ok ? 'done' : 'not yet'}: ${l.text}`); } li.appendChild(document.createTextNode(chk ? l.text : l)); ul.appendChild(li); }
  out.push(ul);
  const det = el('details', 'xa-all'); det.appendChild(el('summary', null, 'All MFFU rules'));
  const R = RULES[T.kind], dl2 = el('dl', 'xa-rules'); for (const [a, b] of R ? R.rows : []) dl2.append(el('dt', null, a), el('dd', null, b));
  const cm = el('ul', 'xa-common'); for (const l of COMMON) cm.appendChild(el('li', null, l));
  det.append(dl2, cm); out.push(det);
  out.push(el('p', 'xa-fine', `${demo ? 'DEMO numbers. ' : ''}${T.source.text} · ${T.source.age} · rules checked ${RULES_CHECKED} · read only`));
  return out;
}

function skeleton(host) {
  host.textContent = '';
  const s = el('div', 'xa-skel'); s.setAttribute('aria-busy', 'true'); s.setAttribute('aria-label', 'Loading the accounts');
  // motion r1: the skeleton holds the FINAL heights (390: fleet ~437 px, a vault ~276 px, a funded one ~388 (v7)), so mounting moves nothing
  s.appendChild(el('div', 'xa-sk0 xa-skf')); const g = el('div', 'xa-grid'); for (let i = 0; i < 4; i++) g.appendChild(el('div', 'xa-sk0 xa-skt' + (i === 1 ? ' xa-skt2' : ''))); s.appendChild(g);
  host.appendChild(s);
}

let GEN = 0;
const later = (fn) => (typeof requestAnimationFrame === 'function' ? requestAnimationFrame(() => setTimeout(fn, 0)) : setTimeout(fn, 16));   // after the next paint
const idle = (fn) => (typeof requestIdleCallback === 'function' ? requestIdleCallback(fn, { timeout: 600 }) : setTimeout(fn, 60));
function render(host, W, demo, openTile, nowS) {
  const gen = ++GEN;
  host.textContent = '';
  if (W.banner) { const b = el('div', 'xa-banner xa-' + W.banner.level); b.setAttribute('role', 'alert'); b.append(icon(W.banner.level === 'bad' ? 'warn' : 'clock'), el('b', null, W.banner.title), el('span', null, W.banner.text)); host.appendChild(b); }
  host.appendChild(fleetHead(W, demo));
  if (!W.tiles.length) { host.appendChild(el('p', 'xa-empty', '— no accounts yet')); return; }
  const g = el('div', 'xa-grid'); g.setAttribute('aria-label', 'Each account');
  const holes = W.tiles.map((T) => { const h = el('div', 'xa-sk0 ' + (!T.has ? 'xa-skm' : T.funded && pathOf(T) ? 'xa-skt2' : 'xa-skt')); h.setAttribute('aria-hidden', 'true'); g.appendChild(h); return h; });
  host.appendChild(g);
  if (demo) host.appendChild(el('p', 'xa-fine', 'DEMO numbers · not your accounts'));
  const made = [];
  const step = (i) => {
    if (gen !== GEN || !host.isConnected) return;
    if (i < W.tiles.length) { const v = vault(W.tiles[i], openTile, demo, nowS); v.style.setProperty('--i', String(i)); holes[i].replaceWith(v); made.push(v); later(() => step(i + 1)); return; }
    host.dataset.ready = '1';
    const glNext = (k) => { if (gen !== GEN || k >= made.length) return; if (made[k].__xaGl) made[k].__xaGl(); idle(() => glNext(k + 1)); };
    idle(() => glNext(0));
  };
  host.dataset.ready = '';
  later(() => step(0));   // the fleet paints first, the vaults after
}

// ------------------------------------------------------------------------------------------------ loading
async function getJSON0(url, ms) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(() => ac.abort(), ms || 8000) : 0;
  try { const r = await fetch(url, { cache: 'no-cache', ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? await r.json() : null; } catch (_) { return null; } finally { clearTimeout(tm); }
}
/** motion r7: never the same json twice. One promise per URL for 20 s, and the page's own early loads first: ctx.feed.json[<key>] (frame)
 *  or window.NQ_EARLY.json[<key>] (index.html / v5.html head), keyed like '../home.json' from nq/ */
const JMEMO = new Map();
let EARLY = null;
function getJSON(url, key) {
  const now = Date.now(), hit = JMEMO.get(url);
  if (hit && now - hit.t < 20000) return hit.p;
  const pre = key && ((EARLY && EARLY[key]) || (typeof window !== 'undefined' && window.NQ_EARLY && window.NQ_EARLY.json && window.NQ_EARLY.json[key]));
  const p = pre && typeof pre.then === 'function' && !hit ? pre.then((v) => (v === null || v === undefined ? getJSON0(url) : v), () => getJSON0(url)) : getJSON0(url);
  JMEMO.set(url, { t: now, p }); return p;
}
function loadScript(src, test) {
  if (test()) return Promise.resolve(true);
  return new Promise((res) => { const s = document.createElement('script'); s.src = src; s.onload = () => res(test()); s.onerror = () => res(false); document.head.appendChild(s); setTimeout(() => res(test()), 8000); });
}
async function load0(base, feed) {
  const F = isObj(feed) ? feed : {}, u = (p) => new URL(p, base).href;
  await Promise.all([loadScript(u('../pc_feed.js?v=n14'), () => !!window.PC_FEED), loadScript(u('../business/payoutcoach.js?v=4'), () => !!window.PAYOUT_COACH)]);
  const lite = F.lite !== undefined ? F.lite : (async () => { const P = window.PC_FEED; if (!P || !P.fetchLatest) return null;
    try { return await Promise.race([P.fetchLatest({ feedUrl: u('../status_feed.json') }), new Promise((r) => setTimeout(() => r(null), 15000))]); } catch (_) { return null; } })();
  if (isObj(F.json)) EARLY = F.json;   // frame's ctx.feed.json: { '../home.json': Promise, ... }
  const [home, biz, payday, forecast, ledger, L] = await Promise.all([F.home || getJSON(u('../home.json'), '../home.json'), F.biz || getJSON(u('../business/accounts.json'), '../business/accounts.json'),
    F.payday || getJSON(u('../business/payday.json'), '../business/payday.json'), F.forecast || getJSON(u('../business/forecast.json'), '../business/forecast.json'),
    F.ledger || getJSON(u('./roi_ledger.json'), './roi_ledger.json'), lite]);
  const d = { home, biz, payday, forecast, ledger, lite: L };
  // motion v8 r2: the merge (PC_FEED.homeOver, the heavy part) runs HERE in its own task, never in a reader's fetch continuation: every
  // reader of load() (the wall, summary, snapshot, features' build) gets d.h ready and its build() is the light part only
  await new Promise((r) => setTimeout(r, 0));
  try { const P = window.PC_FEED; d.h = P && P.homeOver ? merged(home, L, Date.now() / 1000) : null; } catch (_) { d.h = null; }
  await new Promise((r) => setTimeout(r, 0));
  return d;
}

export function mount(host, ctx) {
  const C = isObj(ctx) ? ctx : {}, base = C.base ? new URL(C.base, location.href).href : new URL('./', import.meta.url).href;
  host.classList.add('xacc', 'x-root', 'xa-v6');
  try { if (!document.querySelector('link[href*="x-design.css"]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./x-design.css?v=7', base).href; document.head.appendChild(l); } } catch (_) { /* the page loads it */ }
  let timer = 0, alive = true, data = null, demo = !!C.demo, sh = null, lastW = null;
  const openTile = (T) => {
    const d = DS();
    if (!sh) sh = d.sheet({ title: '' });
    sh.el.classList.add('xa-sheet');
    const t = sh.el.querySelector('.x-sheet__title'); if (t) t.textContent = T.name;
    sh.body.textContent = ''; for (const n of sheetBody(T, demo)) sh.body.appendChild(n);
    sh.el.dataset.key = T.key; sh.open(); try { sh.body.scrollTop = 0; } catch (_) { /* old Safari */ }
  };
  const draw = () => {
    const t = Date.now() / 1000;
    let W = null; try { W = build(demo ? demoFeed(t) : data, t); } catch (e) { W = null; }
    // never blank: nothing at all from the site -> the labelled example; a throw -> an honest line
    if (W && !demo && !W.tiles.length) { demo = true; W = build(demoFeed(t), t); }
    if (!W) { host.textContent = ''; host.appendChild(el('p', 'xa-empty', '— accounts not readable right now · retrying')); return; }
    lastW = W; later(() => render(host, W, demo, openTile, t));   // motion r7: build and paint in separate tasks
    host.dataset.state = demo ? 'demo' : 'live';
  };
  const refresh = async () => {
    if (C.demo) { draw(); return; }
    const d = await load(base, C.feed); if (!alive) return;
    // motion r10: no task > 120 ms at 4x. The merge (PC_FEED.homeOver, ~200 ms cold) runs alone in its own task, build + paint after
    const task = () => new Promise((r) => setTimeout(r, 0));
    await task(); if (!alive) return;
    if (d.h === undefined) {   // load() merges in its own task now (motion r2); kept for a hand-made feed object
      try { const F = window.PC_FEED; d.h = F && F.homeOver ? merged(d.home, d.lite, Date.now() / 1000) : null; } catch (_) { d.h = null; }
      await task(); if (!alive) return;
    }
    data = d; draw();
  };
  skeleton(host);
  // the design kit is a deferred classic script on the page: wait for it briefly, then draw with whatever is there
  const ready = KIT() ? Promise.resolve() : loadScript(new URL('./x-icons.js?v=2', base).href, () => !!(window.NQX && window.NQX.icons)).then(() => loadScript(new URL('./x-design.js?v=7', base).href, () => !!KIT()));
  ready.then(refresh);
  if (!C.demo) timer = setInterval(() => { if (!document.hidden) refresh(); }, 90000);
  return { refresh, model: () => lastW, destroy() { alive = false; clearInterval(timer); if (sh) sh.close(); host.textContent = ''; host.classList.remove('xacc'); } };
}

/** load(base, feed): the wall's 6 reads (home, business/accounts, payday, forecast, roi_ledger, the PC post). Calls within 20 s share one
 *  fetch (frame's Command hero and the wall read the SAME data, never twice over the network). A feed object skips the cache. */
const CACHE = new Map();
export function load(base, feed) {
  const b = new URL(base || './', typeof location !== 'undefined' ? location.href : 'http://x/').href;
  if (isObj(feed)) return load0(b, feed);
  const hit = CACHE.get(b), now = Date.now();
  if (hit && now - hit.t < 20000) return hit.p;
  const p = load0(b, null); CACHE.set(b, { t: now, p }); return p;
}
/** summary(base, nowS?) for the Command hero (frame lane): the SAME numbers as the wall, by the same build.
 *  -> { today: $ | null, todayText, todayLvl 'ok'|'bad'|'none', reportT (epoch s) | null, ageS | null, n, armed, on,
 *       tiles: [{ key, name, stage, today: $ | null, room: $ | null, roomPct 0-100 | null, roomLvl, goal: '$1,760' | 'Ready' | '—', goalPct | null, goalLabel }] } */
// motion v8 r1: summary / snapshot built in the fetch's .then (226 ms frame). Now: the json lands -> own task: the merge (cached on the
// shared load result, so the wall and every reader pay it once) -> own task: build. Each slice well under 120 ms at 4x.
const slice = () => new Promise((r) => setTimeout(r, 0));
async function loaded(base) {
  const d = await load(base); await slice();
  if (d.h === undefined) { try { const F = window.PC_FEED; d.h = F && F.homeOver ? merged(d.home, d.lite, Date.now() / 1000) : null; } catch (_) { d.h = null; } await slice(); }
  return d;
}
export async function summary(base, nowS) {
  const t = num(nowS) || Date.now() / 1000, W = build(await loaded(base), t), f = W.fleet;
  return { today: f.today, todayText: f.todayText, todayLvl: f.todayLvl, todayStale: !!f.todayStale, reportT: f.reportT, ageS: f.reportT === null ? null : Math.max(0, t - f.reportT),
    n: f.n, armed: f.armed, on: f.on, idle: f.idle,
    tiles: W.tiles.map((x) => ({ key: x.key, name: x.name, stage: x.stage, today: x.today.usd, room: x.room.usd, roomPct: x.room.frac === null ? null : Math.round(x.room.frac * 100),
      roomLvl: x.room.lvl, goal: x.ring.big === '-' ? '—' : x.ring.big, goalPct: x.ring.pct, goalLabel: x.ring.firstMin ? '1st payout' : x.funded ? 'payout' : 'pass' })) };
}

/** snapshot(base?, nowS?, opts?): THE read-only account numbers for other lanes (worlds = planets, features = payout countdown / risk shield),
 *  so one number lives in one place. The same build() as the wall. Frozen plain objects; never ids, digits or names (lane names only).
 *  opts.demo = the labelled example. -> Promise<{ t, demo, reportT, ageS, n, armed, accounts: [{
 *    key, name, stage ('eval'|'funded'|'ready'|'passed'), funded, has, start: $ (the plan's start: 50000 | 25000), plan ('Builder 50K' | 'Builder 25K' | 'Rapid EOD 25K' ...),
 *    balance: $ (eval: the account balance; funded: MFFU's profit from $0) | null, today: $ | null,
 *    progress: { kind: 'pass'|'payout', pct 0-100 | null, toGo: $ | null, label ('to pass'|'1st payout'|'to payout'), target: $ (profit to reach) | null, then: { ask, at } | null },
 *    room: { usd | null, pct 0-100 | null, of: $ (the max loss) | null, lvl 'ok'|'warn'|'bad'|'none' },
 *    payouts: { n | null, paid: $ | null }, armed: 'armed'|'idle' (armed, not running now)|'on'|'off'|'unknown',
 *    best: { pct | null, rule: 0.5|0.3|null, ok: bool|null }, days: { n | null, need | null }, dll: { used $, of $, pct, lvl } | null (daily loss used),
 *    source: 'nt'|'bot'|'pc'|'none', ageS | null, ts (epoch s) | null }] }> */
export async function snapshot(base, nowS, opts) {
  const t = num(nowS) || Date.now() / 1000, demo = !!(opts && opts.demo), W = build(demo ? demoFeed(t) : await loaded(base), t), f = W.fleet;
  const fr = (x) => (x === null || x === undefined ? null : Math.round(Math.max(0, Math.min(1, x)) * 100));
  const accounts = W.tiles.map((x) => {
    const F = x.ring.firstMin ? firstOf(x.G) : null, toGo = x.funded ? (x.ring.firstMin ? Math.max(0, Math.round(F.at - (x.G.profit || 0))) : x.G.left) : x.G.left;
    return Object.freeze({ key: x.key, name: x.name, stage: x.stage, funded: x.funded, has: x.has, start: x.G.start, plan: x.G.label, balance: x.balanceN, today: x.today.usd,
      progress: Object.freeze({ kind: x.funded ? 'payout' : 'pass', pct: fr(x.ring.frac), toGo: x.has ? toGo : null, label: x.ring.firstMin ? '1st payout' : x.funded ? 'to payout' : 'to pass',
        target: x.funded ? (F ? F.at : x.G.goalAt) : x.G.goalAt, then: F ? Object.freeze({ ask: F.thenAsk, at: F.thenAt }) : null }),
      room: Object.freeze({ usd: x.room.usd, pct: fr(x.room.frac), of: num(String(x.room.of || '').replace(/[$,]/g, '')), lvl: x.room.lvl }),
      payouts: Object.freeze({ n: x.payouts ? x.payouts.n : null, paid: x.payouts ? x.payouts.paid : null }), armed: x.armed.state,
      best: Object.freeze({ pct: x.cons.none || x.cons.frac === null || x.cons.frac === undefined ? null : Math.round(x.cons.frac * 100), rule: x.cons.none ? null : x.cons.rule, ok: x.cons.none ? null : x.cons.ok ?? null }),
      dll: x.dll ? Object.freeze({ used: x.dll.used, of: x.dll.of, pct: Math.round(x.dll.frac * 100), lvl: x.dll.lvl }) : null,
      days: Object.freeze({ n: x.days.n, need: x.days.need }), source: x.source.kind, ageS: x.source.ageS, ts: x.source.ageS === null ? null : Math.round(t - x.source.ageS) });
  });
  return Object.freeze({ t: Math.round(t), demo, today: f.today, todayStale: !!f.todayStale, reportT: f.reportT, ageS: f.reportT === null ? null : Math.max(0, Math.round(t - f.reportT)), n: f.n, armed: f.armed, accounts: Object.freeze(accounts) });
}

if (typeof window !== 'undefined') { window.NQX = window.NQX || {}; window.NQX.accounts = { mount, build, demoFeed, dateMath, load, summary, snapshot }; }
