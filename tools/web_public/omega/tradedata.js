// OMEGA trade data (night-omega-trade 2026-12-08): the ONE data layer of Titan, Capital District and the Wall of Screens.
// Nothing new is derived where the site already derives it: home.json + the PC's 15-minute post (olympus/truth.js withPcFeed / accountsOf,
// ../pc_feed.js fetchLatest / mffuView / openUsd), the PC's chart post (nq/nqbars.js: feedUrls, parseVerified, unpack, pcNow, sessionOf, et).
// Pure parts (session, accounts, bots, aggregate) take plain objects and a clock, so tests run them with fixtures. load() is GET only.
// Truth rules: every number comes from a published file with its time; a missing one is null and the page says "waiting for data";
// derived values say how (ESTIMATE when they are not the PC's own number). the hidden paper bot / the unbought Rapid #3 never appear.
import * as T from '../olympus/truth.js?v=r20';
import * as B from '../nq/nqbars.js?v=b3';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
export const num = (v) => { const x = typeof v === 'string' ? parseFloat(v.replace(/[$,\s]/g, '')) : v; return typeof x === 'number' && Number.isFinite(x) ? x : null; };
export const ROOT = new URL('../', import.meta.url).href;
/** a line that names the hidden paper bot or the unbought Rapid #3 is never shown (the owner's rule) */
// the hidden paper bot (spelled with [i] so its name is never a word in the source) and the unbought Rapid #3
export const hidden = (x) => /bl[i]tz|rapid ?3\b|rapid eod 50k/i.test(String(x == null ? '' : x));
export { B };

// ------------------------------------------------------------------------------------------------ clock and the CME session (ET, DST via Intl)
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
/** "21:58 ET" (today) / "Mon 15:25 ET" (another day) */
export function hmET(t, nowS) { return num(t) == null ? '' : B.hm(num(t), nowS); }
export function dayET(t) { const p = B.et(num(t)); return p ? p.day : ''; }
/** the age in short words: "just now", "4 min", "6 h 38 min", "3 d" */
export function ageShort(sec) {
  const s = num(sec); if (s == null) return '';
  if (s < 90) return 'just now';
  if (s < 3600) return Math.round(s / 60) + ' min';
  if (s < 86400) { const h = Math.floor(s / 3600), m = Math.round((s % 3600) / 60); return h + ' h' + (m ? ' ' + m + ' min' : ''); }
  const d = Math.floor(s / 86400), h = Math.round((s % 86400) / 3600); return d + ' d' + (h ? ' ' + h + ' h' : '');
}
const SESS = [
  { k: 'asia', name: 'Asia', from: 18 * 60, to: 26 * 60 },
  { k: 'london', name: 'London', from: 26 * 60, to: 32 * 60 },
  { k: 'ny', name: 'New York', from: 32 * 60, to: 41 * 60 },
];
/** NQ futures (CME Globex) right now in New York time: Sun 18:00 -> Fri 17:00, the daily halt 17:00-18:00; sessions as the chart post
 *  names them (Asia 18:00-02:00, London 02:00-08:00, New York 08:00-17:00, cash open 09:30-16:00). Holidays are NOT known here (said). */
export function session(nowS) {
  const now = num(nowS) != null ? num(nowS) : Date.now() / 1000, p = B.et(now);
  if (!p) return { k: 'unknown', name: 'Unknown', open: null, line: 'clock unavailable', hm: '' };
  const [hh, mm] = p.hm.split(':').map(Number), m = hh * 60 + mm, wd = p.wd;
  const weekend = wd === 6 || (wd === 0 && m < 18 * 60) || (wd === 5 && m >= 17 * 60);
  const halt = !weekend && m >= 17 * 60 && m < 18 * 60;
  const toMin = (target) => { let d = target - m; if (d <= 0) d += 24 * 60; return d; };
  if (weekend) {
    const toSun = ((7 - wd) % 7) * 24 * 60 + (18 * 60 - m);
    return { k: 'closed', name: 'Closed', open: false, sub: 'weekend', hm: p.hm, wd, min: m, next: 'Globex opens Sun 18:00 ET', inMin: toSun > 0 ? toSun : null,
      line: 'Market closed for the weekend · opens Sunday 18:00 ET' };
  }
  if (halt) return { k: 'closed', name: 'Closed', open: false, sub: 'daily halt', hm: p.hm, wd, min: m, next: 'Asia opens 18:00 ET', inMin: toMin(18 * 60), line: 'Daily halt 17:00-18:00 ET · Asia opens at 18:00' };
  const mm2 = m < 18 * 60 ? m + 24 * 60 : m;   // minutes since the 18:00 open on the same scale as SESS
  const s = SESS.find((x) => mm2 >= x.from && mm2 < x.to) || SESS[0];
  let sub = '';
  if (s.k === 'ny') sub = m < 9 * 60 + 30 ? 'pre-market' : m < 16 * 60 ? 'cash session' : 'after the cash close';
  const nextAt = s.to % (24 * 60), nextName = s.k === 'asia' ? 'London' : s.k === 'london' ? 'New York' : 'the daily halt';
  const lastDay = wd === 5 && s.k === 'ny';
  return { k: s.k, name: s.name, open: true, sub, hm: p.hm, wd, min: m, next: `${lastDay ? 'weekend close' : nextName} ${String(Math.floor(nextAt / 60)).padStart(2, '0')}:${String(nextAt % 60).padStart(2, '0')} ET`,
    inMin: toMin(nextAt), line: `${s.name} session${sub ? ' · ' + sub : ''} · Globex open` };
}
/** the 24-hour ET ribbon: [{k, name, from, to}] in minutes since 18:00 ET (0..1440), for the session strip */
export const RIBBON = [
  { k: 'asia', name: 'Asia', from: 0, to: 480 }, { k: 'london', name: 'London', from: 480, to: 840 },
  { k: 'ny', name: 'New York', from: 840, to: 1380 }, { k: 'closed', name: 'Halt', from: 1380, to: 1440 },
];
export const ribbonPos = (sess) => (sess && num(sess.min) != null ? ((sess.min - 18 * 60 + 1440) % 1440) / 1440 : null);

// ------------------------------------------------------------------------------------------------ bars: aggregate 5-minute bars to 15m / 1h
/** bars [[t, o, h, l, c]] (t = bar open, unix s, tf seconds) -> bars of tf2 (a multiple of tf), aligned to tf2 on the epoch (= on the ET hour) */
export function aggregate(bars, tf, tf2) {
  if (!Array.isArray(bars) || !bars.length || !(tf2 > tf)) return Array.isArray(bars) ? bars.slice() : [];
  const out = [];
  for (const b of bars) {
    const k = Math.floor(b[0] / tf2) * tf2, last = out[out.length - 1];
    if (last && last[0] === k) { last[2] = Math.max(last[2], b[2]); last[3] = Math.min(last[3], b[3]); last[4] = b[4]; }
    else out.push([k, b[1], b[2], b[3], b[4]]);
  }
  return out;
}

// ------------------------------------------------------------------------------------------------ the real accounts (5): one model for every page
// The owner's five real MFFU accounts (2026-12-08). The third Rapid (the 50K on the PC's list) was NOT bought: never listed here.
export const REAL = [
  { key: 'z50', name: 'Zlarior 50K', bot: 'Zlarior', method: 'LIT', ids: ['mffu50k_eval', 'lit'], ar: 'lit', board: 'lit', life: ['lit'], size: '50K', plan: 'MFFU Builder 50K', family: 'builder', start: 50000, mll: 2000, target: 3000, dll: 1000, dllNote: 'soft: a pause for the day' },
  { key: 'atlas', name: 'ATLAS 25K', bot: 'ATLAS', method: 'EMA · MACD · S/R', ids: ['atlas', 'acct_b'], ar: 'atlas', board: 'atlas', life: ['atlas'], size: '25K', plan: 'MFFU Builder 25K', family: 'builder', start: 25000, mll: 1000, target: 1500, dll: 600, dllNote: 'soft: a pause for the day' },
  { key: 'z25', name: 'Zlarior 25K #2', bot: 'Zlarior', method: 'LIT', ids: ['b25k_2'], ar: 'b25k_2', life: ['x:b25k_2', 'b25k_2'], size: '25K', plan: 'MFFU Builder 25K', family: 'builder', start: 25000, mll: 1000, target: 1500, dll: 600, dllNote: 'soft: a pause for the day' },
  { key: 'r1', name: 'Rapid EOD 25K', bot: 'Zlarior + ATLAS', method: 'LIT + ATLAS lanes', ids: ['rapid'], ar: 'rapid', life: ['rapid'], size: '25K', plan: 'MFFU Rapid EOD 25K', family: 'rapid', start: 25000, mll: 1000, target: 1500, dll: 500, dllNote: 'our $500 DLL option: a pause until 18:00 ET' },
  { key: 'r2', name: 'Rapid EOD 25K #2', bot: 'Zlarior + ATLAS', method: 'LIT + ATLAS lanes', ids: ['rapid2'], ar: 'rapid2', life: ['rapid2'], size: '25K', plan: 'MFFU Rapid EOD 25K', family: 'rapid', start: 25000, mll: 1000, target: 1500, dll: 500, dllNote: 'our $500 DLL option: a pause until 18:00 ET' },
];
/** the account rules in plain words (docs/ACCOUNT_RULES.md, checked 2026-12-02), per family + stage */
export function rulesOf(def, funded) {
  if (!def) return [];
  const big = def.size === '50K', r = [];
  if (def.family === 'builder' && !funded) {
    r.push(['Pass', `${big ? '$50,000 → $53,000' : '$25,000 → $26,500'} (+${big ? '$3,000' : '$1,500'})`]);
    r.push(['Max loss', `${big ? '$2,000' : '$1,000'} end-of-day trailing; open losses count; stops at start + $100`]);
    r.push(['Daily loss', `${big ? '$1,000' : '$600'} soft (a pause, never a fail)`]);
    r.push(['Size', big ? 'max 4 minis / 40 micros' : 'max 2 minis / 20 micros']);
    r.push(['Consistency', 'none in the eval · 1 day minimum · news allowed']);
  } else if (def.family === 'builder') {
    r.push(['Balance', 'MFFU shows it from $0 (profit only); NinjaTrader shows start + profit']);
    r.push(['Max loss', `${big ? '$2,000' : '$1,000'} end-of-day trailing; the floor stops at +$100`]);
    r.push(['Buffer', big ? '$2,100 stays in the account' : '$1,100 stays in the account']);
    r.push(['First payout', `profit ${big ? '$500' : '$250'} above the buffer (${big ? '$2,600' : '$1,350'}), 48 h after the first funded trade`]);
    r.push(['Every payout', `${big ? '$500 - $2,000' : '$250 - $1,000'} a request · 2 traded days a cycle · best day ≤ 50% of the cycle`]);
    r.push(['Split', '80% to you · 5 sim payouts, then MFFU moves you to live']);
  } else {
    r.push(['Pass', '$25,000 → $26,500 (+$1,500) in at least 4 trading days']);
    r.push(['Max loss', '$1,000 end-of-day trailing, stops at +$100; open losses count']);
    r.push(['Daily loss', 'none at MFFU; ours: the $500 option = a pause until 18:00 ET']);
    r.push(['Consistency', 'best day ≤ 30% of the profit (eval)']);
    r.push(['Size', 'max 2 minis / 20 micros']);
    r.push(['Funded', 'daily payouts $500 min above the $1,100 buffer, 90% to you; news banned ±2 min']);
  }
  r.push(['Inactivity', '7 calendar days with no trade = can be closed']);
  return r;
}

const lifeOf = (lite, def) => { const L = obj(obj(lite).life).acc; for (const k of def.life || []) if (isObj(obj(L)[k])) return L[k]; return null; };
const mfOf = (lite, def) => arr(obj(obj(lite).mf).a).find((r) => isObj(r) && def.ids.includes(String(r.id))) || null;
const k7Of = (lite, def) => arr(obj(obj(lite).k7).a).find((r) => isObj(r) && def.ids.includes(String(r.id))) || null;
/** NinjaTrader's own row (the core post "nt": [l4, id, p, u, c, r, dt]); the l4 (last digits of the account) is dropped here: never shown */
export function ntRow(lite, ids) {
  const nt = obj(obj(lite).nt), T0 = num(nt.t);
  for (const r of arr(nt.a)) {
    if (!Array.isArray(r) || !ids.includes(String(r[1] || ''))) continue;
    const p = typeof r[2] === 'string' ? r[2] : null, m = /^([LS])(\d+)$/.exec(String(p || ''));
    return { p, flat: p === 'F', side: m ? (m[1] === 'L' ? 'LONG' : 'SHORT') : null, qty: m ? +m[2] : null, open: num(r[3]), cash: num(r[4]), today: num(r[5]),
      t: T0 != null ? T0 - (num(r[6]) || 0) : null };
  }
  return null;
}
/** the EOD-trailing floor from the PC's day-end profit curve (mf.eq, $ since the start): an ESTIMATE when the PC sent no room of its own */
export function floorEstimate(def, eq, funded) {
  const e = arr(eq).map(num).filter((x) => x != null);
  if (!e.length) return null;
  const hi = Math.max(0, ...e), base = funded ? 0 : def.start;
  return Math.min(base + 100, base + hi - def.mll);
}

/** the five real accounts at nowS from home (with the PC post laid over: truth.withPcFeed) + lite (the PC post) + money (money/truth.json).
 *  -> [{ def, name, has, stage ('eval'|'funded'), balance, balanceTerms, profit, room, roomSrc ('pc'|'estimate'|null), mll, roomFrac, floor,
 *        goal: {kind 'pass'|'payout', label, have, need, left, frac, src}, today, nt, armed, on, t, src, srcText, k7, mf, notes[] }] */
export function accounts(home, lite, money, nowS) {
  const now = num(nowS) != null ? num(nowS) : Date.now() / 1000, A = (() => { try { return T.accountsOf(home || {}); } catch (e) { return {}; } })();
  const X = (() => { try { return T.extraOf(home || {}); } catch (e) { return []; } })();
  const F = typeof window !== 'undefined' && window.PC_FEED ? window.PC_FEED : null;
  const liteT = num(obj(lite).t), ntT = num(obj(obj(lite).nt).t);
  const moneyItems = arr(obj(obj(money).open).items);
  return REAL.map((def) => {
    const out = { def, key: def.key, name: def.name, has: false, stage: 'eval', balance: null, balanceTerms: '', profit: null, room: null, roomSrc: null, mll: def.mll, roomFrac: null,
      floor: null, goal: null, today: null, nt: null, armed: null, on: null, t: null, src: '', srcText: '', k7: null, mf: null, notes: [] };
    const life = lifeOf(lite, def), mf = mfOf(lite, def), nt = ntRow(lite, def.ids), k7 = k7Of(lite, def);
    out.mf = mf; out.k7 = k7; out.nt = nt;
    const card = def.board && A[def.board] && A[def.board].has && !A[def.board].paper ? A[def.board] : null;
    const extra = X.find((x) => def.ids.includes(String(x.id))) || null;
    const names = [def.name.toLowerCase()].concat(def.key === 'z50' ? ['zlarior'] : def.key === 'atlas' ? ['atlas'] : []);
    const m = moneyItems.find((x) => isObj(x) && names.includes(String(x.name || '').replace(/[()]/g, '').replace(/\s+/g, ' ').trim().toLowerCase())) || null;
    const funded = /funded/i.test(String((life && life.stage) || '') + ' ' + String((card && (card.kind + ' ' + card.status)) || '') + ' ' + String((extra && extra.kind) || '') + ' ' + String((m && m.stage) || ''));
    out.stage = funded ? 'funded' : 'eval';
    // the balance: the board card (PC), else the PC's other-account row, else NinjaTrader's own cash, else the PC's life row, else money/truth.json
    let bal = null, src = '', t = null;
    if (card && card.balance != null) { bal = card.balance; src = 'pc'; t = card.t || liteT; }
    else if (extra && extra.balance != null) { bal = extra.balance; src = 'pc'; t = extra.t || liteT; }
    else if (nt && nt.cash != null) { bal = nt.cash; src = 'nt'; t = nt.t; }
    else if (life && num(life.bal) != null) { bal = num(life.bal); src = 'life'; t = liteT; }
    else {
      if (m && num(m.balance) != null) { bal = num(m.balance); src = 'money'; t = Date.parse(String(m.asof || obj(money).asof || '')) / 1000 || null; }
    }
    if (bal == null) { out.srcText = 'waiting for data: no PC report of this account yet'; return out; }
    // MFFU's own terms: a funded account shows its profit as the balance (pc_feed.js mffuView); NinjaTrader's funded cash is already in those terms (< start / 2)
    let view = null;
    if (funded && F && typeof F.mffuView === 'function') { try { view = F.mffuView({ kind: 'funded', size: def.size, balance: bal, start: def.start }); } catch (e) { view = null; } }
    const terms = funded ? (bal > def.start / 2 ? bal - def.start : bal) : bal;
    out.has = true; out.balance = view && view.balance != null ? view.balance : terms; out.balanceTerms = funded ? 'MFFU terms (profit since funded)' : 'balance';
    out.profit = funded ? out.balance : bal - def.start;
    out.t = num(t); out.src = src;
    out.srcText = src === 'pc' ? 'PC report (board card)' : src === 'nt' ? "NinjaTrader's own number, via the PC report" : src === 'life' ? "the PC's account log" : 'money/truth.json (the money file)';
    // the room: the PC's own (board / other-account row), else an ESTIMATE from its day-end profit curve
    const pcRoom = card && card.room != null ? card.room : extra && extra.room != null ? extra.room : null;
    if (pcRoom != null) {
      const fl = num(card ? card.floor : extra.floor);
      out.room = pcRoom; out.roomSrc = 'pc'; out.floor = fl == null ? null : funded && fl > def.start / 2 ? Math.round((fl - def.start) * 100) / 100 : fl;   // funded: MFFU terms
    }
    else if (mf && Array.isArray(mf.eq) && mf.eq.length) {
      const fl = floorEstimate(def, mf.eq, funded), b = funded ? out.balance : bal;
      if (fl != null) { out.floor = fl; out.room = Math.max(0, Math.min(def.mll, Math.round((b - fl) * 100) / 100)); out.roomSrc = 'estimate'; }
    }
    if (out.room != null) out.roomFrac = Math.max(0, Math.min(1, out.room / def.mll));
    // the goal: an eval to its pass target; a funded account to payout eligibility (the PC's own payout line when it sent one)
    if (!funded) {
      const need = card && card.toTarget != null ? card.toTarget : extra && extra.toTarget != null ? extra.toTarget : def.start + def.target - bal;
      out.goal = { kind: 'pass', label: 'Progress to pass', have: Math.max(0, bal - def.start), need: def.target, left: Math.max(0, need), frac: Math.max(0, Math.min(1, (bal - def.start) / def.target)),
        src: card && card.toTarget != null ? 'PC' : 'balance + the plan target', at: def.start + def.target };
    } else {
      const raw = obj(obj(home).board)[def.board || ''], tb = num(obj(raw).target_balance), tt = num(obj(raw).to_target);
      const first = def.size === '50K' ? 2600 : 1350;
      const at = tb != null && tb > def.start / 2 ? tb - def.start : tb != null ? tb : first;
      out.goal = { kind: 'payout', label: 'Progress to payout', have: Math.max(0, out.balance), need: at, left: tt != null ? Math.max(0, tt) : Math.max(0, at - out.balance),
        frac: Math.max(0, Math.min(1, out.balance / at)), src: tb != null ? "PC's payout line (first payout at MFFU's minimum)" : "MFFU's first-payout minimum", at };
    }
    // today's $ (NinjaTrader's own when it says, else the card), armed / on
    out.today = nt && nt.today != null ? nt.today : card ? card.today : extra ? extra.today : null;
    const ar = obj(obj(lite).ar)[def.ar];
    if (Array.isArray(ar)) { out.on = !!ar[0]; out.armed = !!ar[1]; }
    if (out.roomSrc === 'estimate') out.notes.push("Room is an ESTIMATE: the PC's post had no room for this account, so it is worked out from its end-of-day profit curve and the plan's max loss.");
    if (src === 'money') out.notes.push('No PC report in reach: the balance is the money file\'s copy.');
    return out;
  });
}
export function health(a) {
  if (!a || !a.has || a.roomFrac == null) return { k: 'none', word: 'Waiting', tone: 'dim' };
  if (a.roomFrac >= 0.5) return { k: 'ok', word: 'Healthy', tone: 'up' };
  if (a.roomFrac >= 0.25) return { k: 'warn', word: 'Watch', tone: 'gold' };
  return { k: 'bad', word: 'Tight', tone: 'down' };
}

// ------------------------------------------------------------------------------------------------ the bots (Zlarior = LIT, ATLAS) and positions
/** -> { pc: {t, age, running, verdict}, bots: [{key, name, method, running, armed, state, waiting, window, open: [...] }], open: [...], flatAll } */
export function bots(home, lite, chart, nowS) {
  const now = num(nowS) != null ? num(nowS) : Date.now() / 1000, L = obj(lite), pc = obj(L.pc), board = obj(obj(home).board), lb = obj(obj(L.board));
  const t = num(L.t) != null ? num(L.t) : num(obj(obj(obj(home).live).pc).t);
  const age = t != null ? Math.max(0, now - t) : null;
  const running = typeof pc.running === 'boolean' ? pc.running : typeof board.running === 'boolean' && t != null ? board.running : null;
  const v = obj(L.pc_verdict);
  const ar = obj(L.ar), pl = arr(obj(obj(L).ck).pl);
  // only the PC's own cards (the post's board, or home.json's board once the post is laid over it): the cloud's card guesses the PC's state
  const pcBoard = num(obj(obj(obj(home).live).pc).t) != null && /pc/i.test(String(obj(board.lit).source || '') + ' ' + String(obj(board.atlas).source || ''));
  const card = (k) => (isObj(lb[k]) ? lb[k] : pcBoard && isObj(board[k]) && !/paper|cloud/i.test(String(board[k].badge) + ' ' + String(board[k].source)) ? board[k] : {});
  const plOf = (name) => { const r = pl.find((x) => Array.isArray(x) && String(x[0]).toUpperCase() === name); return r ? String(r[2] || '') : ''; };
  const ms = String(pc.model_state || L.model_state || '');
  const list = [
    { key: 'lit', name: 'Zlarior', method: 'LIT', arKey: 'lit', plName: 'LIT', accts: 'Zlarior 50K · Zlarior 25K #2 · Rapids' },
    { key: 'atlas', name: 'ATLAS', method: 'EMA · MACD · S/R', arKey: 'atlas', plName: 'ATLAS', accts: 'ATLAS 25K (funded) · Rapids' },
  ].map((b) => {
    const c = card(b.key), a = ar[b.arKey];
    const waiting = hidden(c.waiting) ? '' : String(c.waiting || '').trim();
    const cut = waiting.length >= 76 && !/[.!?)]$/.test(waiting);
    let state = b.key === 'lit' && ms && !hidden(ms) ? ms.replace(/^LIT:\s*/i, '') : '';
    if (!state && waiting) state = waiting;
    return { ...b, running: running, armed: Array.isArray(a) ? !!a[1] : String(c.badge || '').toUpperCase() === 'LIVE' ? true : null, on: Array.isArray(a) ? !!a[0] : null,
      line: plOf(b.plName), state, waiting: waiting ? waiting + (cut ? '…' : '') : '', cut, window: String(obj(c.window).text || ''), windowOpen: obj(c.window).open === true,
      tradesToday: num(c.trades_today), maxDay: num(c.max_day), position: isObj(c.position) && num(c.position.entry_t) > 0 ? c.position : null };
  });
  // the open trades: the chart post's open list (entry / stop / target per account), the board cards' positions, NinjaTrader's rows
  const open = [];
  const chartOpen = arr(chart && chart.open);
  for (const r of chartOpen) open.push({ src: 'chart', k: r.k, name: r.name, side: r.s > 0 ? 'LONG' : 'SHORT', qty: r.q, entry: r.e, stop: r.sl, target: r.tp, be: !!r.be, t: r.t });
  for (const b of list) if (b.position && !open.length) {
    const p = b.position; open.push({ src: 'board', k: b.key, name: b.name, side: String(p.side || (num(p.dir) === -1 ? 'SHORT' : 'LONG')).toUpperCase(), qty: num(p.qty), entry: num(p.entry), stop: num(p.stop), target: num(p.target), t: num(p.entry_t), usd: num(p.unrealized_usd) });
  }
  const ntRows = REAL.map((d) => ({ d, r: ntRow(L, d.ids) })).filter((x) => x.r);
  const ntOpen = ntRows.filter((x) => x.r.p && !x.r.flat);
  const ntFlat = ntRows.length > 0 && ntRows.every((x) => x.r.flat);
  return { pc: { t, age, running, verdict: v.label ? { label: String(v.label), reason: String(v.reason || ''), level: String(v.level || '') } : null, reporterT: num(obj(L.reporter).t) },
    bots: list, open, ntOpen: ntOpen.map((x) => ({ name: x.d.name, side: x.r.side, qty: x.r.qty, open: x.r.open, t: x.r.t })), ntFlat, ntT: num(obj(L.nt).t), ntN: ntRows.length,
    flat: !open.length && !ntOpen.length };
}
/** the bots' own thoughts (glance), the PC's wide-day call, the cloud brief's headline: newest first, each with its time and source */
export function thoughts(home, lite, brief, nowS) {
  const now = num(nowS) != null ? num(nowS) : Date.now() / 1000, L = obj(lite), out = [];
  const g = obj(obj(L.pc).glance), gt = num(g.t);
  if (gt != null && now - gt < 2 * 3600) {
    for (const b of arr(g.bots)) {
      if (!isObj(b) || /bl[i]tz|lab/i.test(String(b.id || '') + ' ' + String(b.name || ''))) continue;
      for (const x of arr(b.think).slice(0, 4)) if (Array.isArray(x) && x[1]) out.push({ who: String(b.name || b.id || ''), at: String(x[0] || ''), text: String(x[1]).slice(0, 200), t: gt, src: 'PC thoughts' });
    }
  }
  const wb = obj(L.wb);
  if (wb.h && num(wb.t) != null && now - num(wb.t) < 20 * 3600) out.push({ who: 'Day call', at: hmET(num(wb.t), now), text: String(wb.h), t: num(wb.t), src: "PC's day-range call" });
  const v = obj(L.pc_verdict);
  if (v.reason && num(v.t) != null) out.push({ who: 'PC', at: hmET(num(v.t), now), text: `${v.label ? v.label.charAt(0) + v.label.slice(1).toLowerCase() + ': ' : ''}${v.reason}`, t: num(v.t), src: "PC's verdict" });
  const br = obj(brief);
  if (br.headline) {
    const bt = Date.parse(String(br.built_at || '')) / 1000;
    const stale = arr(obj(br.data).stale);
    out.push({ who: 'Brief', at: Number.isFinite(bt) ? hmET(bt, now) : '', text: String(br.headline), t: Number.isFinite(bt) ? bt : null, src: 'cloud brief (nq/brief.json)', warn: stale.length ? String(stale[0]) : '' });
  }
  return out.filter((x) => !hidden(x.text) && !hidden(x.who));
}

// ------------------------------------------------------------------------------------------------ load (GET only)
async function getText(url, ms, cache) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(() => ac.abort(), ms || 9000) : 0;
  try { const r = await fetch(url, { cache: cache || 'no-store', ...(ac ? { signal: ac.signal } : {}) }); return r && r.ok ? await r.text() : null; } catch (e) { return null; } finally { if (tm) clearTimeout(tm); }
}
export async function getJSON(rel, ms) {
  const t = await getText(ROOT + rel + (rel.indexOf('?') < 0 ? '?t=' : '&t=') + Date.now(), ms || 9000);
  if (t == null) return null;
  try { const j = JSON.parse(t); return j && typeof j === 'object' ? j : null; } catch (e) { return null; }
}
const race = (p, ms) => Promise.race([p, new Promise((r) => setTimeout(() => r(null), ms))]);
/** the PC's chart post (le-bars) -> { post, bars, tf, sym, t, src } or the site's own NQ bars file as the fallback (labelled) */
export async function loadBars(feed) {
  const urls = B.feedUrls(feed);
  for (const u of urls) {
    const t = await getText(u, 7000, 'no-store');
    if (t == null) continue;
    let p = null;
    try { p = await B.parseVerified(t, feed); } catch (e) { p = null; }
    const bars = p ? B.unpack(p) : [];
    if (bars.length) return { post: p, bars, tf: num(p.tf) || 300, sym: String(p.sym || '').slice(0, 24), t: num(p.t) || bars[bars.length - 1][0] + (num(p.tf) || 300), src: 'pc', srcText: "the PC's NinjaTrader 5-minute bars" };
  }
  const w = await getJSON('nq/worlds_bars.json', 8000);
  const wb = w && Array.isArray(w.bars) ? w.bars.filter((b) => Array.isArray(b) && b.length >= 5 && b.every((x) => num(x) != null)) : [];
  if (wb.length) return { post: null, bars: wb, tf: num(w.tf) || 300, sym: 'NQ', t: num(w.t) || wb[wb.length - 1][0] + 300, src: 'site', srcText: `the site's NQ futures bars (session ${String(w.session || '?')})` };
  return null;
}
/** everything a trade page needs; want = { bars, brief, wall } */
export async function load(want) {
  const W = want || {};
  const [home0, feed, money, brief] = await Promise.all([getJSON('home.json'), getJSON('status_feed.json', 6000), getJSON('money/truth.json'), W.brief ? getJSON('nq/brief.json') : null]);
  let home = home0 || {};
  try { const h2 = await race(T.withPcFeed(home), 9000); if (h2) home = h2; } catch (e) { /* home.json as it was */ }
  let lite = null;
  const F = typeof window !== 'undefined' ? window.PC_FEED : null;
  if (F && F.fetchLatest) { try { lite = await race(F.fetchLatest({ feedUrl: ROOT + 'status_feed.json' }), 9000); } catch (e) { lite = null; } }
  const bars = W.bars ? await race(loadBars(feed), 9000) : null;
  return { home, feed, lite, money, brief, bars, at: Date.now() / 1000, pcOk: !!lite };
}
