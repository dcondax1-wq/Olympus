// REAL TRADES + REAL ACCOUNTS (Omega, helper VAULT round 2, 2026-12-08): the one reading of the site's published real trades and of
// the PC's real accounts that AEGIS (risk) and AUTOPSY (trade forensics) share. ES module, no DOM, no network, writes nothing.
// Sources, all published, all read-only:
//   trading/trades.json  rows src 'live' (the data branch's daily upload of every real MFFU trade: e/x/s/tg/q/risk/usd/r/k/m, twin)
//   the PC's 15-min post (pc_feed.js fetchLatest): ext "at" = each real account's newest trades as
//       [entry_t, exit_t, dir, qty, entry, stop, target, exit_kind, usd, r]  (exit_t null = still open), board.trades (src live),
//       "nt" = NinjaTrader's own rows [l4, id, pos, open $, cash, realized today, age] (l4 is never read here), "k7" 7-day clocks,
//       "mf" the PC ledger (eq = P&L at each day's close), "life" stages, board.lit / board.atlas = the two real cards
//   odeon/trades_lite.json  MFE / MAE / plan R:R of the real trades it has (matched by the trade's odeon id)
//   nq/week_review.json  weeks[].accounts[].trades: the week review's real trades (in_t, entry / stop / target, exit, usd, r) with its
//       own note per trade ("why": "LOST: ... the planned loss"); weeks[].twin: the replay twin vs the live trades (MIRROR reads it)
// Never: the unbought Rapid EOD 50K #3 slot (pc key rapid3), the hidden paper bot, paper / backtest rows, account numbers.
import { hiddenSlot, hiddenBot } from './vlib.js';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
export const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const arr = (v) => (Array.isArray(v) ? v : []);
const r2 = (v) => Math.round(v * 100) / 100;

// one account, many keys (trades.json ak / acct, the PC's ids, the board's card keys, the plan keys of older files)
export const ALIAS = { lit: 'mffu50k_eval', z50k: 'mffu50k_eval', zlarior: 'mffu50k_eval', 'x:mffu50k_eval': 'mffu50k_eval',
  z25k2: 'b25k_2', acctb25k_2x: 'b25k_2', fresh25: 'b25k_2', 'x:b25k_2': 'b25k_2', atlas25f: 'atlas', atlas25: 'atlas', acct_b: 'atlas',
  rapid25: 'rapid', rapid1: 'rapid', 'x:rapid': 'rapid', 'x:rapid2': 'rapid2' };
export const canon = (id) => { const s = String(id == null ? '' : id).trim(); return ALIAS[s] || s; };
/** true for anything never shown: the unbought 50K #3 slot, the hidden paper bot, paper / cloud twins, empty ids */
export const hidden = (id, name) => !id || hiddenSlot(id) || hiddenSlot(name) || hiddenBot(id) || hiddenBot(name) || /rapid\s*eod\s*50\s*k/i.test(String(name || ''))
  || /^(cloud|paper|acct_c)/i.test(String(id)) || /\bpaper\b|\(cloud\)/i.test(String(name || ''));
// the board's two cards: Zlarior's card is the 50K, ATLAS's card is ATLAS
const CARD = { mffu50k_eval: 'lit', atlas: 'atlas' };

const ETF = (() => { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }); } catch (e) { return null; } })();
/** the New York date of epoch seconds t */
export const etDay = (t) => { try { return ETF.format(new Date(t * 1000)); } catch (e) { return new Date(t * 1000).toISOString().slice(0, 10); } };
/** the CME session day (from 18:00 ET on it is the next day) */
export const cmeDay = (t) => etDay(t + 6 * 3600);
export const dayDiff = (a, b) => Math.round((Date.parse(a + 'T12:00:00Z') - Date.parse(b + 'T12:00:00Z')) / (864e5));

/** the account names the PC uses (k7 / mf / life), by canonical id */
export function namesOf(lite) {
  const L = isObj(lite) ? lite : {}, out = {};
  for (const r of arr(isObj(L.k7) ? L.k7.a : null)) if (isObj(r) && r.id && r.nm && !out[canon(r.id)]) out[canon(r.id)] = String(r.nm);
  for (const r of arr(isObj(L.mf) ? L.mf.a : null)) if (isObj(r) && r.id && r.nm && !out[canon(r.id)]) out[canon(r.id)] = String(r.nm);
  const life = isObj(L.life) && isObj(L.life.acc) ? L.life.acc : {};
  for (const [k, v] of Object.entries(life)) if (isObj(v) && v.label && !out[canon(k)]) out[canon(k)] = String(v.label);
  return out;
}
const norm = (s) => String(s || '').replace(/[()]/g, '').replace(/\s+/g, ' ').trim().toLowerCase();
const botOf = (id, name) => (id === 'atlas' ? 'ATLAS' : /zlarior/i.test(String(name || '')) ? 'LIT' : null);

// ------------------------------------------------------------------------------------------------ every finished real trade
/** T = trading/trades.json, lite = the PC's post, odeon = odeon/trades_lite.json, wr = nq/week_review.json (each may be null) ->
 *  { list: newest first, src: { file: {n, upto}, post: {n, t} } }. One row per account per entry minute; a field one source lacks is
 *  filled from the other; when both give a $ and they differ by more than $1 the row says so (never averaged). */
export function realTrades(T, lite, odeon, wr) {
  const names = namesOf(lite), by = new Map(), order = [];
  const od = new Map(arr(isObj(odeon) ? odeon.trades : null).filter((x) => isObj(x) && x.id && x.src === 'real').map((x) => [String(x.id), x]));
  const put = (row, from) => {
    if (row.t == null || hidden(row.acct, row.name) || hiddenBot(row.bot)) return;
    const k = row.acct + '|' + Math.round(row.t / 60);
    const have = by.get(k);
    if (!have) { row.srcs = [from]; by.set(k, row); order.push(k); return; }
    if (!have.srcs.includes(from)) have.srcs.push(from);
    for (const [f, v] of Object.entries(row)) if (v != null && (have[f] == null || have[f] === '')) have[f] = v;
    // a cut exit word ("STOP (MOVED") gives way to the whole one ("STOP (moved by hand)")
    if (row.kind && have.kind && row.kind.length > have.kind.length && row.kind.toUpperCase().startsWith(have.kind.toUpperCase())) have.kind = row.kind;
    if (num(row.usd) != null && num(have.usd) != null && Math.abs(row.usd - have.usd) > 1) have.differs = `${from} says ${row.usd}, the other list ${have.usd}`;
  };
  let fileN = 0, postN = 0;
  // 1. the published trade list
  for (const x of arr(isObj(T) ? T.trades : null)) {
    if (!isObj(x) || x.src !== 'live') continue;
    const acct = canon(x.ak || x.acct), an = String(x.an || '');
    const name = names[acct] || (/^account\b/i.test(an) || !an ? null : an);
    const o = x.odeon ? od.get(String(x.odeon)) : null;
    fileN++;
    put({ acct, name, bot: x.bot ? String(x.bot) : botOf(acct, name), member: x.m ? String(x.m) : null, side: /^s/i.test(String(x.side || '')) ? 'SHORT' : 'LONG',
      qty: num(x.q), t: num(x.t), xt: num(x.xt), entry: num(x.e), exit: num(x.x), stop: num(x.s), target: num(x.tg), kind: x.k ? String(x.k) : null,
      usd: num(x.usd), r: num(x.r), risk: num(x.risk), twin: isObj(x.twin) && isObj(x.twin.paper) ? x.twin.paper : null,
      mfe: o ? num(o.mfe_usd) : null, mae: o ? num(o.mae_usd) : null, mfePts: o ? num(o.mfe_pts) : null, maePts: o ? num(o.mae_pts) : null,
      planRR: o ? num(o.plan_rr) : null, held: o ? num(o.held_min) : null, targetWhy: o && o.target_label ? String(o.target_label) : null }, 'trading/trades.json');
  }
  // 2. the week review's real trades (its own note per trade; a card it built from the twin says so)
  let wrN = 0;
  for (const w of arr(isObj(wr) ? wr.weeks : null)) {
    for (const a of arr(isObj(w) ? w.accounts : null)) {
      if (!isObj(a)) continue;
      const acct = canon(a.id), name = names[acct] || (a.name ? String(a.name) : null);
      for (const x of arr(a.trades)) {
        if (!isObj(x) || (x.mode && x.mode !== 'live') || num(x.in_t) == null) continue;
        wrN++;
        put({ acct, name, bot: botOf(acct, name), member: x.setup ? String(x.setup).replace(/^ATLAS\s+/, '') : null, side: /^s/i.test(String(x.side || '')) ? 'SHORT' : 'LONG',
          qty: num(x.qty), t: num(x.in_t), entry: num(x.entry), stop: num(x.stop), target: num(x.target), kind: x.exit ? String(x.exit) : null, usd: num(x.usd), r: num(x.r),
          why: x.why ? String(x.why) : null, whyTwin: x.src === 'twin' }, 'nq/week_review.json');
      }
    }
  }
  // 3. the PC's post: each account's newest trades (an open one, exit_t null, is not finished: left out)
  const L = isObj(lite) ? lite : {};
  for (const a of arr(isObj(L.at) ? L.at.a : null)) {
    if (!isObj(a)) continue;
    const acct = canon(a.id), name = names[acct] || null;
    for (const r of arr(a.tr)) {
      if (!Array.isArray(r) || num(r[0]) == null || r[1] == null) continue;
      postN++;
      put({ acct, name, bot: botOf(acct, name), side: +r[2] === -1 ? 'SHORT' : 'LONG', qty: num(r[3]), t: num(r[0]), xt: num(r[1]), entry: num(r[4]),
        stop: num(r[5]), target: num(r[6]), kind: r[7] ? String(r[7]).trim() : null, usd: num(r[8]), r: num(r[9]) }, 'PC report');
    }
  }
  const B = isObj(L.board) ? L.board : {};
  for (const x of arr(B.trades)) {
    if (!isObj(x) || x.src !== 'live' || x.open) continue;
    const acct = canon(x.acct), name = names[acct] || null;
    put({ acct, name, bot: botOf(acct, name), member: x.member ? String(x.member) : null, side: /^s/i.test(String(x.side || '')) ? 'SHORT' : 'LONG', qty: num(x.qty),
      t: num(x.entry_t), xt: num(x.exit_t), kind: x.exit ? String(x.exit) : null, usd: num(x.usd), r: num(x.r) }, 'PC report');
  }
  const list = order.map((k) => by.get(k)).filter((x) => num(x.usd) != null || x.kind);
  for (const x of list) {
    x.name = x.name || names[x.acct] || `${x.bot || 'Real'} account`;
    x.day = etDay(x.t);
    x.stopPts = num(x.entry) != null && num(x.stop) != null ? r2(Math.abs(x.entry - x.stop)) : null;
    x.riskCalc = x.stopPts != null && num(x.qty) != null ? r2(x.stopPts * x.qty * 2) : null;   // MNQ: $2 a point a micro
    if (x.member && x.bot && x.member.toUpperCase() === x.bot.toUpperCase()) x.member = null;   // never "LIT LIT"
    x.hand = /hand/i.test(String(x.kind || ''));
    x.planned = num(x.usd) != null && x.usd < 0 && /planned loss/i.test(String(x.why || ''));   // the week review's own words, never a guess
    x.res = num(x.usd) == null ? 'unknown' : x.usd > 0 ? 'win' : x.usd < 0 ? 'loss' : 'flat';
    x.id = x.acct + '-' + Math.round(x.t / 60);
  }
  list.sort((a, b) => b.t - a.t || String(a.name).localeCompare(String(b.name)));
  // one signal on several accounts: the same entry minute and side
  const g = new Map();
  for (const x of list) { const k = Math.round(x.t / 60) + x.side; if (!g.has(k)) g.set(k, []); g.get(k).push(x); }
  for (const x of list) x.together = g.get(Math.round(x.t / 60) + x.side).length;
  return { list, src: { file: { n: fileN, upto: isObj(T) && isObj(T.upto) ? [T.upto.live_lit, T.upto.live_atlas].filter(Boolean).sort().pop() || null : null },
    post: { n: postN, t: num(L.ext_t) || num(L.t) }, review: { n: wrN, t: isObj(wr) ? num(wr.built_t) : null } } };
}

/** groups of 2+ accounts that entered the same side in the same minute (newest first): [{ t, side, rows }] */
export function together(list) {
  const g = new Map();
  for (const x of arr(list)) { const k = Math.round(x.t / 60) + x.side; if (!g.has(k)) g.set(k, { t: x.t, side: x.side, rows: [] }); g.get(k).rows.push(x); }
  return [...g.values()].filter((x) => new Set(x.rows.map((r) => r.acct)).size >= 2).sort((a, b) => b.t - a.t);
}

/** per-group stats: trades, wins, win %, profit factor, net, average win / loss (win = a $ above 0) */
export function stats(rows) {
  const v = arr(rows).map((x) => num(x.usd)).filter((x) => x != null);
  const w = v.filter((x) => x > 0), l = v.filter((x) => x < 0), gw = w.reduce((s, x) => s + x, 0), gl = l.reduce((s, x) => s + x, 0);
  return { n: v.length, wins: w.length, losses: l.length, winPct: v.length ? (w.length / v.length) * 100 : null, pf: l.length ? gw / -gl : null, pfInf: !l.length && w.length > 0,
    net: r2(v.reduce((s, x) => s + x, 0)), avgWin: w.length ? r2(gw / w.length) : null, avgLoss: l.length ? r2(gl / l.length) : null };
}

// ------------------------------------------------------------------------------------------------ the real accounts, for risk
const ntPos = (p) => { const m = /^([LS])(\d+)$/.exec(String(p || '')); return p === 'F' ? { flat: true, side: null, qty: 0 } : m ? { flat: false, side: m[1] === 'L' ? 'LONG' : 'SHORT', qty: +m[2] } : p === 'MIX' ? { flat: false, side: 'MIX', qty: null } : null; };

/** the PC's real accounts with what risk needs. lite = the PC's post (null -> []), money = money/truth.json, rules = ledger/rules.json,
 *  trades = realTrades().list, nowS. Room: the PC's card where it has one; else an ESTIMATE from MFFU's trailing max loss on the PC
 *  ledger's day closes (evals only; est: true, why says how). Nothing else is filled in: unknown stays null. */
export function accounts(lite, money, rules, trades, nowS) {
  const L = isObj(lite) ? lite : null;
  if (!L) return [];
  const now = num(nowS) || Date.now() / 1000, today = cmeDay(now), names = namesOf(L), B = isObj(L.board) ? L.board : {};
  const nt = isObj(L.nt) ? L.nt : {}, ntT = num(nt.t) || num(L.t);
  const ntRows = new Map(arr(nt.a).filter((r) => Array.isArray(r) && r[1]).map((r) => [canon(r[1]), r]));
  const k7 = new Map(arr(isObj(L.k7) ? L.k7.a : null).filter((r) => isObj(r) && r.id).map((r) => [canon(r.id), r]));
  const mf = new Map(arr(isObj(L.mf) ? L.mf.a : null).filter((r) => isObj(r) && r.id).map((r) => [canon(r.id), r]));
  const life = isObj(L.life) && isObj(L.life.acc) ? L.life.acc : {};
  const lifeOf = (id) => { for (const [k, v] of Object.entries(life)) if (canon(k) === id && isObj(v)) return v; return null; };
  const items = arr(isObj(money) && isObj(money.open) ? money.open.items : null);
  const moneyT = isObj(money) ? (num(money.built) || Date.parse(money.asof || '') / 1000 || null) : null;
  const lim = isObj(rules) && isObj(rules.limits) ? rules.limits : {};
  // the ids: the two cards first, then the PC's other accounts in its clock order
  const ids = [];
  const add = (id, nm) => { const c = canon(id); if (c && !ids.includes(c) && !hidden(c, nm || names[c])) ids.push(c); };
  if (isObj(B.lit) && num(B.lit.balance) != null) add('mffu50k_eval', names.mffu50k_eval);
  if (isObj(B.atlas) && num(B.atlas.balance) != null) add('atlas', names.atlas);
  for (const [id, r] of k7) add(id, r.nm);
  for (const [id, r] of mf) add(id, r.nm);
  for (const [id] of ntRows) add(id);
  return ids.map((id) => {
    const card = CARD[id] && isObj(B[CARD[id]]) ? B[CARD[id]] : null, name = names[id] || (card && card.name) || id;
    const lf = lifeOf(id), m = mf.get(id), k = k7.get(id), row = ntRows.get(id);
    const size = /50\s*k/i.test(name + ' ' + ((card && card.plan) || '')) ? '50K' : /25\s*k/i.test(name + ' ' + ((card && card.plan) || '')) ? '25K' : null;
    const rapid = /rapid/i.test(name), stage = card && /funded/i.test(String(card.status || card.plan || '')) ? 'funded' : lf && lf.stage ? String(lf.stage) : card ? 'eval' : null;
    const rl = size ? lim['builder_' + size.toLowerCase()] : null;
    const a = { id, name, size, rapid, stage, bot: botOf(id, name), card: !!card };
    // NinjaTrader's own word (position, open $, realized today): only a row of today's CME session counts for "today"
    const pos = row ? ntPos(row[2]) : null, ntToday = row && ntT && cmeDay(ntT) === today;
    a.pos = pos; a.openUsd = row && pos && !pos.flat ? num(row[3]) : pos && pos.flat ? 0 : null; a.ntT = row ? ntT : null;
    // balance: the card, else the newer of NinjaTrader's cash and the money file's row
    const it = names[id] ? items.find((x) => isObj(x) && x.name && norm(x.name) === norm(names[id])) : null;
    if (card) { a.balance = num(card.balance); a.balSrc = 'the PC\'s card'; a.balT = num(B.t) || num(L.t); }
    else if (row && num(row[4]) != null && (!it || !moneyT || (ntT && ntT >= moneyT))) { a.balance = num(row[4]); a.balSrc = 'NinjaTrader (whole $)'; a.balT = ntT; }
    else if (it && num(it.balance) != null) { a.balance = num(it.balance); a.balSrc = 'money/truth.json'; a.balT = Date.parse(it.asof || '') / 1000 || moneyT; }
    else { a.balance = null; a.balSrc = null; a.balT = null; }
    a.mll = card && num(card.mll) != null ? num(card.mll) : rl && num(rl.mll) != null ? num(rl.mll) : null;
    a.mllSrc = card && num(card.mll) != null ? 'the PC\'s card' : a.mll != null ? `ledger/rules.json (Builder ${size})${rapid ? '; the Rapid ' + size + ' uses the same $' + a.mll.toLocaleString('en-US') + ' (nq/brief.json: "$1,000 floor")' : ''}` : null;
    // the room to the max-loss floor
    if (card && num(card.room) != null) { a.room = num(card.room); a.floor = num(card.floor); a.est = false; a.roomWhy = 'the PC\'s card (NinjaTrader balance minus MFFU\'s floor)'; }
    else if (stage !== 'funded' && a.balance != null && a.mll != null && size && m && arr(m.eq).some((x) => num(x) != null)) {
      const peak = Math.max(0, ...arr(m.eq).map(num).filter((x) => x != null)), start = size === '50K' ? 50000 : 25000;
      a.floor = r2(start + peak - a.mll); a.room = r2(a.balance - a.floor); a.est = true;
      a.roomWhy = `ESTIMATE: not in the PC's report. MFFU's max loss trails the highest day close: start $${start.toLocaleString('en-US')} + best close +$${peak.toLocaleString('en-US')} (PC ledger) − $${a.mll.toLocaleString('en-US')} = floor ≈ $${a.floor.toLocaleString('en-US')}.`;
    } else { a.room = null; a.floor = null; a.est = false; a.roomWhy = 'not in the PC\'s report'; }
    // an open losing trade counts against the room (MFFU checks the floor intraday): the same rule as pc_feed.liveRoom
    a.roomNow = a.room != null && num(a.openUsd) != null && a.openUsd < 0 ? r2(a.room + a.openUsd) : a.room;
    a.today = ntToday && num(row[5]) != null ? num(row[5]) : card && num(card.today_pnl) != null ? num(card.today_pnl) : null;
    a.todaySrc = ntToday && num(row[5]) != null ? 'NinjaTrader realized today' : card && num(card.today_pnl) != null ? 'the PC\'s card' : null;
    // the daily loss limit: the card's, else the plan's in the rules file (a Rapid plan is not in it)
    a.dll = card && num(card.dll) != null ? num(card.dll) : !rapid && rl && num(rl.dll) != null ? num(rl.dll) : null;
    a.dllSrc = card && num(card.dll) != null ? 'the PC\'s card' : a.dll != null ? `ledger/rules.json (Builder ${size})` : null;
    a.dllUsed = card && num(card.dll_used) != null ? num(card.dll_used) : a.dll != null && a.today != null ? Math.max(0, -a.today) : null;
    a.trades = card && num(card.trades_today) != null ? num(card.trades_today) : null;
    a.maxDay = card && num(card.max_day) != null ? num(card.max_day) : null;
    a.maxMicros = rl && !rapid && num(rl.max_micros) != null ? num(rl.max_micros) : null;
    // MFFU's 7-day clock (the PC's k7 row): days left counted from its "last day" to today's CME day
    // (the PC's "left" was counted when it posted: the CME days since then come off it)
    const gone = num(L.t) ? Math.max(0, dayDiff(today, cmeDay(L.t))) : 0;
    a.clock = k && num(k.left) != null ? { hard: k.hard || null, left: num(k.left) - gone, pcLeft: num(k.left), lf: k.lf || null, on: k.on === true ? true : k.on === false ? false : null, act: k.act || null } : null;
    // the newest finished real trade of the account with its size and stop (the "repeat" scenario)
    a.last = arr(trades).find((x) => x.acct === id && num(x.qty) != null && x.stopPts != null) || null;
    a.ledger = m ? { sd: m.sd || null, td: num(m.td), eqLast: arr(m.eq).length ? num(arr(m.eq)[arr(m.eq).length - 1]) : null } : null;
    return a;
  });
}
