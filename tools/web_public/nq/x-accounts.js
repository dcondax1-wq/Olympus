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
import * as A from './acctcore.js?v=9';
import * as GM from './goals_model.js?v=1e6m';
import * as ROI from './roicore.js?v=1';
import { model as payModel, idleText, nice as payNice } from './payready.js?v=9';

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
      : `${n} traded day${n === 1 ? '' : 's'}${/funded/.test(kind) ? ' this cycle' : ''} · ${need} needed${n >= need ? ' ✓' : ` · ${need - n} to go`}` };
  return { cons, days };
}

/** the small first payout (owner 2026-11-23, ATLAS): the PC's tracker says so (mf f.fm / the coach's first_at_min) and no payout taken yet */
function firstMin(mf, pay, G) {
  const f = mf && isObj(mf.f) ? mf.f : null, co = pay && pay.coach ? pay.coach : null;
  const taken = num(f && f.pn) || num(co && co.payouts_n) || 0;
  return !taken && G.earliestAt !== null && G.earliestAt < (G.goalAt || 0) && !!((f && f.fm) || (co && co.first_at_min));
}
/** ONE armed source for the page (lead 12-03, = the system lane x-system.js): the PC's `ar` block, per real account,
 *  [on, armed] keyed lit (the 50K) | atlas | b25k_2 | rapid | a new account's PC id. -> 'armed' | 'on' | 'off' | null (not sent) */
function armedOf(ids, lite) {
  const ar = isObj(lite) && isObj(lite.ar) ? lite.ar : null; if (!ar) return null;
  const k = ids.includes('lit') || ids.includes('mffu50k_eval') ? 'lit' : ids.includes('atlas') || ids.includes('acct_b') ? 'atlas' : ids.find((i) => Array.isArray(ar[i]));
  const a = k && Array.isArray(ar[k]) ? ar[k] : null;
  return a ? (a[1] ? 'armed' : a[0] ? 'on' : 'off') : null;
}

/** a trimmed PC post has no "accounts" list: the lifecycle block (life.acc: x:b25k_2, rapid, ... with bal + stage) still carries every
 *  lane's balance (tools/board.py lite_live, wave-newaccts 2026-12-02). Only the ids the post's mf block lists (no ghosts), never lit /
 *  atlas (their board cards carry them) or BLITZ. -> account rows in the PC's own "accounts" shape (no room: life does not send it) */
export function lifeAccounts(lite) {
  const L = isObj(lite) ? lite : {}, life = isObj(L.life) && isObj(L.life.acc) ? L.life.acc : null;
  if (!life || arr(L.accounts).length) return [];
  const mfIds = new Set(arr(isObj(L.mf) ? L.mf.a : null).filter(isObj).map((r) => String(r.id)));
  // the room: life has none; the PC's glance rows of the extra accounts do (engine/brain_glance.extra: room + mll per b25k_2 / rapid /
  // rapid2 / rapid3, NinjaTrader's anchor balance, fixed 12-02). Its own time = the glance's t; no glance room = "not reported"
  const G = isObj(L.pc) && isObj(L.pc.glance) ? L.pc.glance : null, gT = G ? num(G.t) : null;
  const out = [];
  for (const [lk, v] of Object.entries(life)) {
    const pid = String(lk).split(':').pop(), bal = isObj(v) ? num(v.bal) : null;
    if (bal === null || ['lit', 'atlas', 'acct_c', 'acct_b'].includes(pid) || /^fleet/.test(pid) || HIDE.test(`${pid} ${v.label || ''}`) || (mfIds.size && !mfIds.has(pid))) continue;
    const stg = String(v.stage || '').toLowerCase(), big = /50\s*k/i.test(String(v.label || ''));
    const funded = stg === 'funded' || stg === 'payout_ready', start = big ? 50000 : 25000;
    const gb = G ? arr(G.bots).find((b) => isObj(b) && String(b.id) === pid) || null : null, room = gb ? num(gb.room) : null;
    out.push({ id: pid, name: String(v.label || pid), plan: String(v.label || ''), kind: funded ? 'funded' : 'eval', source: 'pc', live: true, from_life: true,
      conn: { t: room !== null && gT ? Math.min(gT, num(L.t) || gT) : num(L.t) },
      eval: { balance: bal, room, mll: (gb && num(gb.mll)) || (big ? 2000 : 1000), start_balance: start, status: funded ? 'funded' : stg === 'passed' ? 'passed' : 'open',
        to_target: funded ? null : Math.max(0, Math.round((start * 1.06 - bal) * 100) / 100) } });
  }
  return out;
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
  else if (firstMin(mf, pay, G) && G.profit !== null) {
    // owner 2026-11-23 (docs/ACCOUNT_RULES.md "Bot extras"): the FIRST payout at MFFU's minimum ($250 at $1,350 on a 25K), then the max
    // ($1,000 at $2,100). The $ = earliestAt - the SAME MFFU profit the board shows (G.profit from the card's balance), whole dollars.
    const left = Math.max(0, Math.round(G.earliestAt - G.profit));
    ring = { frac: Math.max(0, Math.min(1, G.profit / G.earliestAt)), big: left <= 0 ? 'Ready' : usd(left), unit: left <= 0 ? 'to ask' : '1st payout',
      sub: `1st payout at MFFU's minimum: ${usd(G.earliestAt - (G.goalAt - G.ask))} at ${usd(G.earliestAt)} profit · then ${usd(G.ask)} at ${usd(G.goalAt)}`, made: G.profit, firstMin: true };
  } else ring = { frac: G.frac, big: G.left === null ? '-' : G.left <= 0 ? 'Ready' : usd(G.left), unit: G.left === null ? 'no numbers yet' : G.left <= 0 ? 'to ask' : 'to payout',
    sub: G.ask !== null ? `ask ${usd(G.ask)} at ${usd(G.goalAt)}` : '', made: G.profit };
  ring.pct = ring.frac === null || ring.frac === undefined ? null : Math.round(Math.max(0, Math.min(1, ring.frac)) * 100);
  const { cons, days } = consOf(kind, G, mf, pay);
  const todayN = num(c.ntToday) ?? c.todayN;
  const bots = arr(c.bots).filter((b) => b && !HIDE.test(b.name) && b.state !== 'paper');
  const st = armedOf(ids, lite) || (bots.length ? bots[0].state : 'unknown');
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
  const h0 = lite && F && F.homeOver ? F.homeOver(home, lite, t, coach) : home;
  const life = lifeAccounts(lite), have = new Set(arr(h0.accounts).filter((a) => isObj(a) && a.live).map((a) => String(a.id)));
  const h = life.length ? { ...h0, accounts: arr(h0.accounts).filter((a) => !(isObj(a) && life.some((x) => x.id === a.id) && !a.live)).concat(life.filter((x) => !have.has(x.id))) } : h0;
  // defence in depth (QA 12-03: BLITZ sits in business/accounts.json): hidden rows never enter the model
  const biz = isObj(S.biz) ? { ...S.biz, accounts: arr(S.biz.accounts).filter((x) => !(isObj(x) && HIDE.test(`${x.key} ${x.name} ${arr(x.pc).join(' ')}`))) } : S.biz;
  const accts = D.accounts(h, biz, t).filter((a) => !HIDE.test(`${a.key} ${a.name}`));
  const k7 = K7.rows(lite, t).filter((r) => !HIDE.test(String(r.id))), et = etNow(t);
  const ctx = { ntTruth: D.ntTruth, lite, biz, payday: S.payday, forecast: S.forecast, nowS: t, today: K7.tradingDay(t), minuteET: et.min, etDate: et.date };
  const M = A.build(accts, k7, ctx);
  let pay = [];
  try { pay = coach ? payModel(lite, h, biz, coach, et.date || K7.tradingDay(t)) : []; } catch (_) { pay = []; }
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
    // THE account count + armed status for the whole page (lead 12-03): real accounts (tiles), not lanes or bots
    n: tiles.length, nLive: tiles.filter((x) => x.has).length, armed: tiles.filter((x) => x.armed.state === 'armed').length,
    on: tiles.filter((x) => x.armed.state === 'on').length, off: tiles.filter((x) => x.armed.state === 'off').length,
    reportT: M.pc.ageS === null ? null : t - M.pc.ageS,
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

// ------------------------------------------------------------------------------------------------ drawing (DASH v5 design system: window.NQX.design)
// Compact by contract (lead 12-03): 4-6 tiles fit one 390 px screen; every detail lives in the bottom sheet. Flat by contract: no 3D in this lane.
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
const clamp01 = (f) => Math.max(0, Math.min(1, num(f) || 0));

// a tiny stand-in when x-design.js did not load: same calls, plain looks (never blank)
const FALLBACK = {
  age(ts, o) { const s = el('span', 'x-age xa-age'); const set = () => { const a = ts == null ? null : Date.now() / 1000 - ts; s.textContent = o && o.demo ? 'DEMO data' : a === null ? 'no data' : A.ago(a); }; set(); return { el: s, update: set }; },
  ring(o) { const w = el('div', 'x-ring xa-fring'); w.append(el('b', 'x-ring__val', o.text), el('span', 'x-ring__lbl', o.label || '')); return { el: w }; },
  bar(o) { const w = el('div', 'x-bar xa-fbar'), tr = el('div', 'x-bar__track'), f = el('i', 'x-bar__fill'); f.style.width = `${Math.round(clamp01(o.value) * 100)}%`; tr.appendChild(f); w.appendChild(tr); return { el: w }; },
  pill(state, text) { const p = el('span', 'x-pill x-pill--sm', text); p.dataset.state = state; return p; },
  grid(items) { const g = el('div', 'x-grid'); for (const it of items) { const m = el('div', 'x-metric'); m.append(el('span', 'x-metric__k', it.k), el('b', 'x-metric__v', it.v), el('span', 'x-metric__s', it.s || '')); g.appendChild(m); } return g; },
  empty(o) { return el('p', 'x-empty', o.title || 'No data yet'); },
  sheet() {
    const back = el('div', 'x-sheet-back'), sh = el('div', 'x-sheet x-root xa-fsheet'), h = el('h2', 'x-sheet__title'), x = el('button', 'x-sheet__close', '✕'), body = el('div', 'x-sheet__body');
    sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true'); x.type = 'button'; x.setAttribute('aria-label', 'Close');
    const hd = el('div', 'x-sheet__head'); hd.append(h, x); sh.append(hd, body); back.hidden = sh.hidden = true;
    let open = false; const key = (e) => { if (e.key === 'Escape') close(); };
    function close() { open = false; back.hidden = sh.hidden = true; document.removeEventListener('keydown', key); }
    back.addEventListener('click', close); x.addEventListener('click', close);
    return { el: sh, body, open() { if (!sh.parentNode) document.body.append(back, sh); open = true; back.hidden = sh.hidden = false; document.addEventListener('keydown', key); x.focus(); }, close, isOpen: () => open };
  },
};
const DS = () => (typeof window !== 'undefined' && window.NQX && window.NQX.design && window.NQX.design.bar ? window.NQX.design : FALLBACK);
const PILL = { armed: ['go', 'ARMED'], on: ['wait', 'ON'], off: ['halt', 'OFF'], unknown: ['off', 'NO REPORT'] };
const AGE = { fresh: A.PC_FRESH_S, stale: A.PC_OLD_S };   // the PC posts every 15 min: fresh <= 20 min, old > 60 min

function fleetCard(W, demo) {
  const f = W.fleet, d = DS(), box = el('section', 'x-card x-card--raise xa-fleet');
  box.setAttribute('aria-label', 'All accounts together');
  const hd = el('header', 'x-card__head xa-fhead');
  const tt = el('div', 'xa-ftitle');
  tt.append(el('h2', 'x-card__title', 'Accounts'),
    el('span', 'xa-count', `${f.n} account${f.n === 1 ? '' : 's'} · ${f.armed} armed${f.on ? ` · ${f.on} on` : ''}${f.off ? ` · ${f.off} off` : ''}`));
  hd.append(tt, d.age(W.fleet.reportT, { demo, ...AGE }).el);
  box.appendChild(hd);
  const net = f.net, k = (v) => (Math.abs(v) >= 1000 ? `$${Math.round(v / 100) / 10}K` : usd(v));
  box.appendChild(d.grid([
    { k: 'Room', v: f.room === null ? '-' : usd(f.room), s: f.roomN ? `${f.roomN} funded` : 'none funded' },
    { k: 'Evals', v: f.evalMade === null ? '-' : usd(f.evalMade, true), s: f.evalN ? `${Math.round((f.evalFrac || 0) * 100)}% of ${k(f.evalNeed)}` : 'none reporting', tone: f.evalMade > 0 ? 'up' : f.evalMade < 0 ? 'dn' : '' },
    { k: 'Banked', v: f.paid === null ? '$0' : usd(f.paid), s: f.paidN ? `${f.paidN} payout${f.paidN === 1 ? '' : 's'}` : 'none yet', tone: f.paid > 0 ? 'up' : '' },
    { k: 'Net', v: net ? usd(net.lo, true) : '-', s: net ? `earned ${usd(f.earnedUsd)}` : 'no cost data', tone: net && net.hi < 0 ? 'dn' : net ? 'up' : '' },
  ]));
  const t = el('p', 'xa-today');
  t.append(el('span', null, net ? `Spent ${f.spentText} · earned ${usd(f.earnedUsd)}` : 'Costs not recorded'),
    el('b', 'x-num xa-' + f.todayLvl, `${f.todayText} today`));
  box.appendChild(t);
  return box;
}

function tileEl(T, onOpen, demo, nowS) {
  const d = DS(), art = el('article', `x-card xa-tile xa-st-${T.stage}` + (T.has ? '' : ' xa-nodata'));
  art.dataset.key = T.key; art.dataset.stage = T.stage; art.tabIndex = 0; art.setAttribute('role', 'button');
  art.setAttribute('aria-label', `${T.name}, ${T.stageText}, room ${T.room.text}. Open the rules and the payout date math.`);
  // row 1: name + stage, the balance under it | the armed pill + today's $
  const r1 = el('div', 'xa-r1'), nm = el('div', 'xa-nm');
  const line = el('div', 'xa-nml'); line.append(el('b', null, T.name), el('span', 'xa-stage', T.stageText));
  const bl = el('span', 'xa-bal x-num', `${T.balance}${T.funded ? ' profit' : ''} · `);
  bl.appendChild(el('b', 'xa-tod xa-' + T.today.lvl, T.today.text === '-' ? 'today -' : `${T.today.text} today`));
  const src = el('span', 'xa-src');
  src.append(el('span', null, T.source.text), d.age(T.source.ageS === null ? null : nowS - T.source.ageS, { demo, ...AGE }).el);
  nm.append(line, src, bl);
  const rt = el('div', 'xa-rt'), pv = PILL[T.armed.state] || PILL.unknown;
  rt.append(d.pill(pv[0], pv[1], { sm: true }));
  r1.append(nm, rt); art.appendChild(r1);
  // row 2: room to the floor ($ + floor gauge) | the ring to pass / to the next payout
  const r2 = el('div', 'xa-r2'), rm = el('div', 'xa-room xa-r-' + T.room.lvl);
  const rl = el('div', 'xa-rl'); rl.append(el('b', 'xa-huge x-num', T.room.text), el('span', 'xa-rof', T.room.frac === null ? 'room: not reported' : `room · ${Math.round(T.room.frac * 100)}% of ${T.room.of}`));
  rm.append(rl, d.bar({ kind: 'floor', value: T.room.frac ?? 0, label: '', floor: 0 }).el);
  const rg = d.ring({ value: T.ring.frac ?? 0, text: T.ring.big, label: T.ring.unit === 'to payout' ? 'payout' : T.ring.unit, size: 72, stroke: 5, tone: T.stage === 'ready' || T.ring.big === 'Target' ? 'done' : 'up' });
  rg.el.classList.add('xa-ring');
  r2.append(rm, rg.el); art.appendChild(r2);
  // row 3: consistency micro-bar, traded days, data source + age
  const r3 = el('div', 'xa-r3');
  const cs = el('span', 'xa-cons' + (T.cons.none ? ' xa-cnone' : T.cons.ok === false ? ' xa-cbad' : ' xa-cok'));
  if (T.cons.none) cs.textContent = 'No consistency rule';
  else {
    const mb = el('i', 'xa-cbar'), fl = el('i', 'xa-cfill'), ln = el('i', 'xa-cline');
    fl.style.width = `${Math.round(clamp01(T.cons.frac) * 100)}%`; ln.style.left = `${Math.round(T.cons.rule * 100)}%`; mb.append(fl, ln);
    mb.setAttribute('role', 'img'); mb.setAttribute('aria-label', T.cons.text);
    cs.append(mb, el('span', 'x-num', T.cons.frac === null ? `best day ≤ ${Math.round(T.cons.rule * 100)}%` : `best day ${Math.round(T.cons.frac * 100)}%/${Math.round(T.cons.rule * 100)}%`));
  }
  const dy = el('span', 'xa-days x-num' + (T.days.ok ? ' xa-ok' : ' xa-warn'),
    T.days.need === null ? `${T.days.n ?? '-'} days` : T.days.ok ? `${T.days.n} day${T.days.n === 1 ? '' : 's'} ✓` : `${T.days.n ?? '-'}/${T.days.need} days`);
  dy.title = T.days.text;
  r3.append(cs, dy); art.appendChild(r3);
  if (T.clock && T.clock.lvl !== 'ok') art.appendChild(el('p', 'xa-k7 xa-' + T.clock.lvl, `7-day rule: ${T.clock.text}`));
  const open = () => onOpen(T);
  art.addEventListener('click', open);
  art.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
  return art;
}

function sheetBody(T, demo) {
  const d = DS(), out = [];
  out.push(el('p', 'xa-shsub', `${T.stageText} · ${(RULES[T.kind] || { title: T.planLabel }).title}`));
  out.push(d.grid([
    { k: 'Balance', v: T.balance, s: T.balanceSub }, { k: 'Room', v: T.room.text, s: T.room.of ? `of ${T.room.of} max loss` : '' },
    { k: T.ring.firstMin ? 'To 1st payout' : T.funded ? 'To payout' : 'To pass', v: T.ring.big, s: T.ring.sub || '' }, { k: 'Today', v: T.today.text, tone: T.today.lvl === 'ok' ? 'up' : T.today.lvl === 'bad' ? 'dn' : '' },
    { k: 'Consistency', v: T.cons.none ? 'none' : T.cons.frac === null ? '-' : `${Math.round(T.cons.frac * 100)}%`, s: T.cons.text, tone: T.cons.ok === false ? 'dn' : '' },
    { k: 'Traded days', v: T.days.n === null ? '-' : String(T.days.n), s: T.days.text },
  ], { cols: 3 }));
  out.push(el('h3', 'xa-h3', T.funded ? 'Next payout: the date math' : 'To pass: the math'));
  const ul = el('ul', 'xa-math'); for (const l of dateMath(T)) ul.appendChild(el('li', /^×/.test(l) ? 'no' : /^✓/.test(l) ? 'ok' : '', l)); out.push(ul);
  const R = RULES[T.kind];
  out.push(el('h3', 'xa-h3', `MFFU rules · ${R ? R.title : T.planLabel}`));
  const dl = el('dl', 'xa-rules'); for (const [k, v] of R ? R.rows : []) dl.append(el('dt', null, k), el('dd', null, v)); out.push(dl);
  const cm = el('ul', 'xa-common'); for (const l of COMMON) cm.appendChild(el('li', null, l)); out.push(cm);
  out.push(el('p', 'xa-fine', `${demo ? 'EXAMPLE numbers. ' : ''}Rules from MFFU's help center, last full check ${RULES_CHECKED}. Numbers: ${T.source.text}, ${T.source.age}. Read only: nothing here places, arms or changes anything.`));
  return out;
}

function skeleton(host) {
  host.textContent = '';
  const s = el('div', 'xa-skel'); s.setAttribute('aria-busy', 'true'); s.setAttribute('aria-label', 'Loading the accounts');
  s.appendChild(el('div', 'x-skel x-skel--box xa-skf'));
  for (let i = 0; i < 4; i++) s.appendChild(el('div', 'x-skel x-skel--box xa-skt'));
  host.appendChild(s);
}

function render(host, W, demo, openTile, nowS) {
  host.textContent = '';
  if (W.banner) { const b = el('div', 'xa-banner xa-' + W.banner.level); b.setAttribute('role', 'alert'); b.append(el('b', null, W.banner.title), el('span', null, W.banner.text)); host.appendChild(b); }
  host.appendChild(fleetCard(W, demo));
  if (!W.tiles.length) { host.appendChild(DS().empty({ title: 'No accounts yet', text: 'The PC has not reported and no account is on the plan.' })); return; }
  const g = el('div', 'xa-grid'); g.setAttribute('aria-label', 'Each account');
  for (const T of W.tiles) g.appendChild(tileEl(T, openTile, demo, nowS));
  host.appendChild(g);
  host.appendChild(el('p', 'xa-fine', demo ? 'EXAMPLE numbers (demo): not your accounts. Tap a tile for its rules and payout math.' : "Funded accounts show MFFU's way: profit from $0. Tap a tile for its rules and the payout date math."));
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
  host.classList.add('xacc', 'x-root');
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
    if (!W) { host.textContent = ''; host.appendChild(DS().empty({ kind: 'error', title: 'The accounts could not be read right now', text: 'They refresh by themselves.' })); return; }
    lastW = W; render(host, W, demo, openTile, t);
    host.dataset.state = demo ? 'demo' : 'live';
  };
  const refresh = async () => {
    if (C.demo) { draw(); return; }
    const d = await load(base, C.feed); if (!alive) return;
    data = d; draw();
  };
  skeleton(host);
  // the design kit is a deferred classic script on the page: wait for it briefly, then draw with whatever is there
  const ready = DS() !== FALLBACK ? Promise.resolve() : loadScript(new URL('./x-design.js?v=1', base).href, () => DS() !== FALLBACK);
  ready.then(refresh);
  if (!C.demo) timer = setInterval(() => { if (!document.hidden) refresh(); }, 90000);
  return { refresh, model: () => lastW, destroy() { alive = false; clearInterval(timer); if (sh) sh.close(); host.textContent = ''; host.classList.remove('xacc'); } };
}

if (typeof window !== 'undefined') { window.NQX = window.NQX || {}; window.NQX.accounts = { mount, build, demoFeed, dateMath }; }
