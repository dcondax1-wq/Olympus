// THE DAY $ (DASH v7, lane accounts): the ONE derivation of "today's $ over every account", shared by the Command hero and the Accounts
// wall (x-accounts.js imports merged + dayOf), so Command can never show a day $ that differs from Accounts. NO fetch of its own (motion /
// lead 12-03): the page hands over the home.json it already loaded (NQ_EARLY) and the PC status post when it has one. ES module, 1 import
// (clock7.tradingDay). Read only; never an id or a name on screen.
//   merged(home, post, nowS, coach?) -> the wall's view of the data: window.PC_FEED.homeOver(home, post) (the PC's newest numbers over the
//       published home.json) + the accounts a trimmed post only carries in its lifecycle block (life.acc, filtered by its mf ids)
//   dayOf(view, nowS) -> { usd: $ | null, text: '+$312' | '—', lvl: 'ok'|'bad'|'none', stale: bool, asOf: epoch s | null, n, byId: { <PC id>: $ } }
//       per live account (BLITZ never): NinjaTrader's realized today when its row is fresh (<= 5 min older than the report) > eval.today /
//       pnl.today > its board card's today_pnl > its glance row's day. Only a report of TODAY's CME trading day counts (else usd null,
//       stale true: "— · no report today").
//   NQX.accountsDay.get({ home, post, nowS }) -> Promise<dayOf(dayView(home, post))>   (home = NQ_EARLY's home.json; post = the PC post or null)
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

/** a trimmed PC post has no "accounts" list: the lifecycle block (life.acc: x:b25k_2, rapid, ... with bal + stage) still carries every
 *  lane's balance (tools/board.py lite_live, wave-newaccts 2026-12-02). Only the ids the post's mf block lists (no ghosts), never lit /
 *  atlas (their board cards carry them) or BLITZ. -> account rows in the PC's own "accounts" shape (room from the PC glance, else none) */
export function lifeAccounts(post) {
  const L = isObj(post) ? post : {}, life = isObj(L.life) && isObj(L.life.acc) ? L.life.acc : null;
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

/** the wall's merged view (PC_FEED.homeOver + the life rows); with no post it is home.json as published */
export function merged(home, post, nowS, coach) {
  const H = isObj(home) ? home : {}, F = typeof window !== 'undefined' ? window.PC_FEED : null;
  const h0 = isObj(post) && F && F.homeOver ? F.homeOver(H, post, num(nowS) || Date.now() / 1000, coach || (typeof window !== 'undefined' ? window.PAYOUT_COACH : null) || null) : H;
  const life = lifeAccounts(post), have = new Set(arr(h0.accounts).filter((a) => isObj(a) && a.live).map((a) => String(a.id)));
  const out = life.length ? { ...h0, accounts: arr(h0.accounts).filter((a) => !(isObj(a) && life.some((x) => x.id === a.id) && !a.live)).concat(life.filter((x) => !have.has(x.id))) } : h0;
  if (isObj(post) && !isObj(out.pc) && isObj(post.pc)) return { ...out, pc: post.pc };   // the glance rows for dayOf's last fallback
  return out;
}

/** dayView(home, post): the light view dayOf needs (motion r10: PC_FEED.homeOver costs ~200 ms cold at 4x CPU; the day $ needs none of it).
 *  The post when it is there (it is newer than the published home.json): its accounts (+ a trimmed post's life rows), board, NinjaTrader
 *  rows, glance and report time; else home.json as published. The wall and Command both call dayOf(dayView(...)): one derivation. */
export function dayView(home, post) {
  const H = isObj(home) ? home : {}, P = isObj(post) && num(post.t) !== null ? post : null;
  if (!P) return H;
  const accs = arr(P.accounts).filter(isObj).map((a) => (a.live === undefined ? { ...a, live: a.source !== 'cloud' } : a)).concat(lifeAccounts(P));
  return { accounts: accs.length ? accs : arr(H.accounts), board: isObj(P.board) ? P.board : H.board, nt: isObj(P.nt) ? P.nt : H.nt,
    pc_feed: { t: num(P.t), report_t: num(isObj(P.reporter) && P.reporter.t) || num(P.t) }, live: { pc: isObj(P.pc) ? P.pc : null, reporter: P.reporter }, pc: P.pc };
}

export function dayOf(view, nowS) {
  const V = isObj(view) ? view : {}, now = num(nowS) || Date.now() / 1000;
  const pf = isObj(V.pc_feed) ? V.pc_feed : null, live = isObj(V.live) ? V.live : {};
  const asOf = num(pf && (pf.report_t || pf.t)) || num(isObj(live.reporter) && live.reporter.t) || num(isObj(V.reporter) && V.reporter.t) || num(V.t);
  const accs = arr(V.accounts).filter((a) => isObj(a) && a.live && a.source !== 'cloud' && !HIDE.test(`${a.id} ${a.name || ''}`) && a.id !== 'acct_c' && (isObj(a.eval) || isObj(a.pnl)));
  const board = isObj(V.board) ? V.board : {}, ids = accs.map((a) => String(a.id));
  if (isObj(board.atlas) && !ids.includes('atlas') && !ids.includes('acct_b')) ids.push('atlas');
  if (isObj(board.lit) && !ids.includes('mffu50k_eval') && !ids.includes('lit')) ids.push('lit');
  // NinjaTrader's own rows ("nt": [l4, id, pos, open $, cash, realized today, seconds older than nt.t])
  const NT = isObj(V.nt) ? V.nt : null, ntT = NT ? num(NT.t) : null, ntRow = {};
  for (const r of arr(NT && NT.a)) {
    if (!Array.isArray(r) || !r[1]) continue;
    const t = ntT !== null ? ntT - (num(r[6]) || 0) : null;
    if (t !== null && asOf !== null && asOf - t <= NT_FRESH_S && num(r[5]) !== null) ntRow[String(r[1])] = num(r[5]);
  }
  const G = (isObj(live.pc) && isObj(live.pc.glance) && live.pc.glance) || (isObj(V.pc) && isObj(V.pc.glance) && V.pc.glance) || null, glance = arr(G && G.bots).filter(isObj);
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

export async function get(o) {
  const O = isObj(o) ? o : {}, t = num(O.nowS) || Date.now() / 1000;
  return dayOf(dayView(O.home, O.post), t);   // ~10 ms at 4x: no homeOver
}

if (typeof window !== 'undefined') { window.NQX = window.NQX || {}; window.NQX.accountsDay = { get, dayOf, dayView, merged, lifeAccounts }; }
