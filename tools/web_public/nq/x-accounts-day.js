// THE DAY $ (DASH v7, lane accounts): the ONE derivation of "today's $ over every account", shared by the Command hero (frame loads
// this tiny module first, one fetch: the PC's status post) and the Accounts wall (x-accounts.js imports dayOf), so one number lives in
// one place. ES module, 1 import (clock7.tradingDay). Read only; never an id or a name on screen.
//   dayOf(post, nowS) -> { usd: $ | null, text: '+$312' | '—', lvl: 'ok'|'bad'|'none', stale: bool, asOf: epoch s | null, n: accounts counted,
//                          byId: { <PC id>: $ } }
//     per account (the PC's own ids in the post's mf block / accounts list, BLITZ never): NinjaTrader's realized today when its row is
//     fresh (<= 5 min older than the report, nqdesk.ntTruth's rule) > the account's eval.today / pnl.today > its board card's today_pnl >
//     its glance row's day. Only a report of TODAY's CME trading day counts (else usd null, stale true: "— · no report today").
//   NQX.accountsDay.get({ base, post, nowS }) -> Promise<the same>   (post given = no fetch; else window.PC_FEED.fetchLatest)
import { tradingDay } from './clock7.js?v=4';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const HIDE = /blitz|acctc|acctrb/i;
export const NT_FRESH_S = 300;
const BOARD = { mffu50k_eval: 'lit', lit: 'lit', atlas: 'atlas', acct_b: 'atlas' };
const GLANCE = { mffu50k_eval: 'lit', lit: 'lit', atlas: 'atlas', acct_b: 'atlas' };

export function usd(v, sign) {
  const n = num(v); if (n === null) return '—';
  const a = Math.round(Math.abs(n)); if (a === 0) return '$0';
  return (n < 0 ? '-' : sign ? '+' : '') + '$' + a.toLocaleString('en-US');
}

export function dayOf(post, nowS) {
  const L = isObj(post) ? post : {}, now = num(nowS) || Date.now() / 1000;
  const asOf = num((isObj(L.reporter) && L.reporter.t) || L.t);
  const ids = [];
  const add = (id) => { const s = String(id || ''); if (s && !HIDE.test(s) && s !== 'acct_c' && !ids.includes(s)) ids.push(s); };
  arr(isObj(L.mf) ? L.mf.a : null).forEach((r) => isObj(r) && add(r.id));
  arr(L.accounts).forEach((a) => isObj(a) && (a.kind === 'eval' || a.kind === 'funded' || isObj(a.eval)) && a.source !== 'cloud' && add(a.id));
  if (isObj(L.board) && isObj(L.board.atlas) && !ids.includes('acct_b')) add('atlas');
  // NinjaTrader's own rows (pc_report "nt": [l4, id, pos, open $, cash, realized today, seconds older than nt.t])
  const NT = isObj(L.nt) ? L.nt : null, ntT = NT ? num(NT.t) : null, ntRow = {};
  for (const r of arr(NT && NT.a)) {
    if (!Array.isArray(r) || !r[1]) continue;
    const t = ntT !== null ? ntT - (num(r[6]) || 0) : null;
    if (t !== null && asOf !== null && asOf - t <= NT_FRESH_S && num(r[5]) !== null) ntRow[String(r[1])] = num(r[5]);
  }
  const accs = arr(L.accounts).filter(isObj), board = isObj(L.board) ? L.board : {}, glance = arr(isObj(L.pc) && isObj(L.pc.glance) ? L.pc.glance.bots : null).filter(isObj);
  const byId = {};
  for (const id of ids) {
    let v = ntRow[id] ?? null;
    if (v === null) { const a = accs.find((x) => String(x.id) === id); if (a) v = num(isObj(a.eval) ? a.eval.today : null) ?? num(isObj(a.pnl) ? a.pnl.today : null); }
    if (v === null && BOARD[id] && isObj(board[BOARD[id]])) v = num(board[BOARD[id]].today_pnl);
    if (v === null) { const g = glance.find((b) => String(b.id) === (GLANCE[id] || id)); if (g) v = num(g.day); }
    if (v !== null) byId[id] = v;
  }
  const vals = Object.values(byId), stale = asOf === null || tradingDay(asOf) !== tradingDay(now);
  const total = !stale && vals.length ? Math.round(vals.reduce((s, x) => s + x, 0) * 100) / 100 : null;
  return { usd: total, text: usd(total, true), lvl: total === null ? 'none' : total > 0 ? 'ok' : total < 0 ? 'bad' : 'none', stale, asOf, n: vals.length, byId: stale ? {} : byId };
}

async function latest(base) {
  const F = typeof window !== 'undefined' ? window.PC_FEED : null;
  if (!F || !F.fetchLatest) return null;
  try { return await Promise.race([F.fetchLatest({ feedUrl: new URL('../status_feed.json', base).href }), new Promise((r) => setTimeout(() => r(null), 15000))]); } catch (_) { return null; }
}
export async function get(o) {
  const O = isObj(o) ? o : {}, base = new URL(O.base || './', typeof location !== 'undefined' ? location.href : 'http://x/').href;
  return dayOf(O.post !== undefined ? O.post : await latest(base), O.nowS);
}

if (typeof window !== 'undefined') { window.NQX = window.NQX || {}; window.NQX.accountsDay = { get, dayOf }; }
