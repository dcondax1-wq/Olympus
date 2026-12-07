// DASH v7 "Olympus 3000", lane FEATURES (2026-12-03): money widgets for the deck. ES module, display only, sends nothing, stores nothing.
// API: window.NQX.features.mount(el, name | ctx, ctx?) -> { refresh(), destroy() }; name = 'radar' | 'payout' | 'shield' | 'streak' | 'all' (default)
//   NQX.features.names = the 4 names; NQX.features.model(src, nowS) -> the pure model the tests check against the source JSON.
// Truth: every number comes from a file / post with its age; one number lives in one place:
//   accounts ($ to pass / payout, traded days, room, daily loss) = the Accounts lane's own build() (x-accounts.js, the same module instance);
//   LIT's levels + window = brief.json bots[lit] (tools/brief.py); price = the PC post (NQ_FEED, < 20 min) else brief.market.last (its bar time);
//   the bot's risk per trade = owner-approved sizing (eval two_week room_f 0.4: never more than 40% of the room) + the last real trade's risk
//   (trading/trades.json src live); discipline = the PC's weekly hands-off score (engine/handsoff.compact via lite.pc.remote.handsoff).
// No BLITZ, no account ids / digits / names (lane names only, from Accounts). Missing = "—". Text only through textContent.
// The Accounts lane module: the instance the page already has (window.NQX.accounts), else the frame's own slot URL (frame owns the ?v)
let XA = (typeof window !== 'undefined' && window.NQX && window.NQX.accounts && window.NQX.accounts.build) ? window.NQX.accounts : null;
export async function accountsApi(src) {
  if (XA) return XA;
  const W = typeof window !== 'undefined' ? window : {};
  if (W.NQX && W.NQX.accounts && W.NQX.accounts.build) return (XA = W.NQX.accounts);
  let u = src || null;
  try { const sl = document.querySelector('[data-nqx="accounts"][data-src]'); if (!u && sl) u = sl.getAttribute('data-src'); } catch (_) { /* no frame */ }
  XA = await import(new URL(u || './x-accounts.js?v=50', import.meta.url).href);
  return XA;
}

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const HIDE = /blitz|acctc|acctrb/i;
const MNQ_PV = 2;              // $ per point per MNQ micro
const ROOM_F = 0.4;            // live_model.json lit_sizing.two_week.room_f (owner-approved: eval risk <= 40% of the room)
const DASH = '—';
export const NAMES = ['radar', 'payout', 'shield', 'streak'];
export const V8 = ['next', 'tonight', 'payouts'];      // DASH v8 money cards (mount by name; 'all' stays the 4 above)

// ------------------------------------------------------------------------------------------------ formatting
export function usd(v, sign) {
  const n = num(v); if (n === null) return DASH;
  const a = Math.round(Math.abs(n));
  return (n < 0 ? '-' : sign && n > 0 ? '+' : '') + '$' + a.toLocaleString('en-US');
}
const pts = (v) => { const n = num(v); return n === null ? DASH : (Math.round(Math.abs(n) * 4) / 4).toLocaleString('en-US', { maximumFractionDigits: 2 }); };
const px = (v) => { const n = num(v); return n === null ? DASH : n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
export function ago(s) {
  const n = num(s); if (n === null) return 'age unknown';
  if (n < 90) return 'just now';
  if (n < 3600) return `${Math.round(n / 60)} min ago`;
  if (n < 48 * 3600) { const h = Math.floor(n / 3600), m = Math.round((n % 3600) / 60); return m ? `${h} h ${m} min ago` : `${h} h ago`; }
  return `${Math.round(n / 86400)} days ago`;
}
const ageLvl = (s, fresh, old) => (num(s) === null ? 'none' : s <= fresh ? 'ok' : s <= old ? 'warn' : 'bad');
const dur = (m) => (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60 ? `${m % 60} min` : ''}`.trim() : `${m} min`);
const toS = (iso) => { const t = Date.parse(String(iso || '')); return Number.isFinite(t) ? t / 1000 : null; };

/** New York wall clock of an epoch second: { min (0-1439), wd (0 = Sun), date 'YYYY-MM-DD' } */
export function etNow(t) {
  try {
    const p = {}; for (const x of new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour12: false, weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
      .formatToParts(new Date(t * 1000))) p[x.type] = x.value;
    const h = +p.hour % 24, wd = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday);
    return { min: h * 60 + +p.minute, wd, date: `${p.year}-${p.month}-${p.day}` };
  } catch (_) { return null; }
}
const hmMin = (s) => { const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || '')); return m ? +m[1] * 60 + +m[2] : null; };

// ------------------------------------------------------------------------------------------------ 1. NEXT SETUP RADAR (pure)
/** where LIT waits: its watch levels from brief.json, the distance from the newest real price, the window left. */
export function radar(brief, lite, t) {
  const B = isObj(brief) ? brief : null;
  const bot = B ? arr(B.bots).find((b) => isObj(b) && b.id === 'lit') : null;
  const builtS = B ? toS(B.built_at) : null;
  // price: the PC post when under 20 min old (live), else the brief's last close (its bar time)
  let price = null;
  const lp = isObj(lite) ? num(lite.price) : null, lt = isObj(lite) ? num(lite.t) : null;
  if (lp !== null && lt !== null && t - lt < 1200 && t - lt > -120) price = { px: lp, ageS: Math.max(0, t - lt), src: 'PC live price' };
  else if (B && isObj(B.market) && num(B.market.last) !== null) {
    const bt = isObj(B.data) && B.data.bars_to ? etToS(B.data.bars_to) : null;
    price = { px: num(B.market.last), ageS: bt !== null ? Math.max(0, t - bt) : builtS !== null ? Math.max(0, t - builtS) : null, src: 'last close (brief)' };
  }
  const levels = [];
  if (bot && price) {
    for (const w of arr(bot.watch)) {
      const p = isObj(w) ? num(w.price) : null; if (p === null) continue;
      const d = p - price.px, above = d > 0;
      levels.push({ name: String(w.name || '').slice(0, 12), price: p, dist: Math.abs(d), usd: Math.abs(d) * MNQ_PV, above,
        side: above ? 'SHORT' : 'LONG', what: above ? 'a sweep above arms a short' : 'a sweep below arms a long' });
    }
    levels.sort((a, b) => a.dist - b.dist);
  }
  // the window: brief bots[lit].windows (ET), weekdays; LIT is flat by 15:55
  let win = { open: false, text: DASH, leftMin: null, spanMin: null };
  const E = etNow(t);
  const ws = bot ? arr(bot.windows).map((w) => ({ from: hmMin(w && w.from), to: hmMin(w && w.to) })).filter((w) => w.from !== null && w.to !== null && w.to > w.from) : [];
  if (E && ws.length) {
    const weekend = E.wd === 6 || E.wd === 0;
    const inW = !weekend && ws.find((w) => E.min >= w.from && E.min < w.to);
    if (inW) win = { open: true, leftMin: inW.to - E.min, spanMin: inW.to - inW.from, until: fmtHm(inW.to), text: `Window open: ${dur(inW.to - E.min)} left (until ${fmtHm(inW.to)} ET)` };
    else {
      const nx = !weekend ? ws.find((w) => E.min < w.from) : null;
      let inMin;
      if (nx) inMin = nx.from - E.min;
      else { let days = 1; let wd = (E.wd + 1) % 7; while (wd === 6 || wd === 0) { days++; wd = (wd + 1) % 7; } inMin = days * 1440 - E.min + ws[0].from; }
      win = { open: false, leftMin: 0, spanMin: ws[0].to - ws[0].from, inMin, text: `Window closed: opens ${fmtHm((nx || ws[0]).from)} ET (in ${dur(inMin)})` };
    }
  }
  // LIT done for today (1 trade a day): the PC's model_state ("LIT: done for today (...)"), else its glance stage
  const ms = isObj(lite) ? String(lite.model_state || (isObj(lite.pc) ? lite.pc.model_state || '' : '')) : '';
  const msLit = (/LIT:[^|;]*?(done for today[^|;]*)/i.exec(ms) || [])[1] || '';
  const gl = isObj(lite) && isObj(lite.pc) && isObj(lite.pc.glance) ? arr(lite.pc.glance.bots).find((b) => isObj(b) && b.id === 'lit' && /done/i.test(String(b.stage || ''))) : null;
  const doneTxt = msLit ? msLit.trim() : gl ? String(gl.stage) : '';
  let next = '';
  if (doneTxt && E && ws.length) { let days = 1, wd = (E.wd + 1) % 7; while (wd === 6 || wd === 0) { days++; wd = (wd + 1) % 7; }
    next = `next ${days === 1 ? '' : ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][wd] + ' '}${fmtHm(ws[0].from)} ET`; }
  if (doneTxt) win = { ...win, open: false, done: true, text: `LIT done today · ${next || 'next window tomorrow'}` };
  return { has: !!(bot && price && levels.length), price, levels: levels.slice(0, 6), win, done: doneTxt ? doneTxt.slice(0, 60) : '',
    maxTrades: bot ? num(bot.max_trades) : null, briefAgeS: builtS !== null ? Math.max(0, t - builtS) : null, briefDay: B ? String(B.day || '') : '' };
}
function fmtHm(m) { return `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; }
/** '2026-12-02 16:55' (New York) -> epoch s (EST/EDT by the month: good to the hour around the switch) */
function etToS(s) {
  const m = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/.exec(String(s || '')); if (!m) return null;
  const mo = +m[2], off = mo > 3 && mo < 11 ? 4 : 5;
  return Date.UTC(+m[1], mo - 1, +m[3], +m[4] + off, +m[5]) / 1000;
}

// ------------------------------------------------------------------------------------------------ 2 + 3. from the Accounts lane's build
const LAST_ACCT = { zlarior: 'zlarior', atlas: 'atlas' };      // trades.json acct of a tile key (the 25K #2 has no live trade yet)
const BOARD_ACCT = { zlarior: 'lit', atlas: 'atlas' };          // the PC post's board.trades acct
/** the newest real trade's risk: the PC post first (board.trades: |usd / R|), then trading/trades.json (risk) */
function lastRiskAny(key, lite, trades) {
  const a = BOARD_ACCT[key];
  const B = a && isObj(lite) && isObj(lite.board) ? arr(lite.board.trades).filter((x) => isObj(x) && x.acct === a && x.src !== 'paper' && !x.open
    && num(x.usd) !== null && num(x.r) !== null && Math.abs(x.r) >= 0.3).sort((x, y) => (num(y.exit_t) || 0) - (num(x.exit_t) || 0)) : [];
  const b = B[0] ? { usd: Math.round(Math.abs(B[0].usd / B[0].r)), day: String(B[0].day || '').slice(0, 10), t: num(B[0].exit_t) || 0, src: 'PC post' } : null;
  const j = lastRisk(key, trades); const jt = j ? { ...j, src: 'trades.json' } : null;
  if (b && jt) return (b.day || '') >= (jt.day || '') ? b : jt;
  return b || jt;
}
const DLL_IDS = { zlarior: ['lit', 'mffu50k_eval', 'z50k'], atlas: ['atlas', 'atlas25f'], fresh25: ['b25k_2', 'z25k2'] };
function lastRisk(key, trades) {
  const a = LAST_ACCT[key]; if (!a) return null;
  const T = arr(isObj(trades) ? trades.trades : null).filter((x) => isObj(x) && x.src === 'live' && x.acct === a && num(x.risk) > 0)
    .sort((x, y) => (num(y.t) || 0) - (num(x.t) || 0));
  return T.length ? { usd: num(T[0].risk), day: String(T[0].day || '').slice(0, 10), r: num(T[0].r) } : null;
}
function dllFallback(key, lite) {
  const L = isObj(lite) ? lite : null; if (!L) return null;
  const ids = DLL_IDS[key] || []; let ev = null;
  const row = arr(L.accounts).find((a) => isObj(a) && ids.includes(String(a.id)));
  if (row && isObj(row.eval) && num(row.eval.dll) > 0) ev = row.eval;
  const bc = isObj(L.board) ? (key === 'zlarior' ? L.board.lit : key === 'atlas' ? L.board.atlas : null) : null;
  if (!ev && isObj(bc) && num(bc.dll) > 0) ev = { dll: bc.dll, dll_used: bc.dll_used ?? (num(bc.today_pnl) !== null ? Math.max(0, -bc.today_pnl) : null) };
  if (!ev) return null;
  const of = num(ev.dll), used = num(ev.dll_used);
  return of && used !== null ? { of, used } : null;
}

/** payout / pass countdown per account: $ to go = the Accounts ring; trading days = MFFU's minimum still missing; pace = $ per minimum day. */
export function payout(W) {
  return arr(W && W.tiles).filter((T) => isObj(T) && !HIDE.test(`${T.key} ${T.name}`)).map((T) => {
    const R = isObj(T.ring) ? T.ring : {}, D = isObj(T.days) ? T.days : {};
    const pct = num(R.pct), ready = /^(Ready|Target)$/.test(String(R.big));
    const made = num(R.made), goalAt = T.funded ? (R.firstMin ? num(T.G && T.G.earliestAt) : num(T.G && T.G.goalAt)) : num(T.target);
    const left = made !== null && goalAt !== null ? Math.max(0, Math.round(goalAt - made)) : null;
    const dLeft = num(D.need) !== null && num(D.n) !== null ? Math.max(0, D.need - D.n) : null;
    const kind = T.stage === 'passed' ? 'passed' : T.funded ? (R.firstMin ? '1st payout' : 'payout') : 'pass';
    const ask = T.funded ? (R.firstMin ? num(T.G && T.G.earliestAt) - (num(T.G && T.G.goalAt) - num(T.G && T.G.ask)) : num(T.G && T.G.ask)) : null;
    return { key: T.key, name: T.name, stage: T.stageText || '', funded: !!T.funded, has: !!T.has, kind,
      big: R.big === '-' || R.big === undefined ? DASH : String(R.big), left: ready ? 0 : left, pct, ready,
      daysLeft: dLeft, daysText: dLeft === null ? 'traded days: not sent' : dLeft === 0 ? 'day minimum met' : `${dLeft} more traded day${dLeft === 1 ? '' : 's'} (MFFU minimum)`,
      pace: !ready && left !== null && dLeft ? Math.round(left / dLeft) : null,
      ask: Number.isFinite(ask) && ask > 0 ? ask : null, eta: String(T.eta || '').slice(0, 120), ageS: num(T.source && T.source.ageS), age: T.source ? String(T.source.age || '') : '' };
  });
}

/** risk shield per account. Headline = the WORST case at the bot's max size (qa: the conservative number leads):
 *  LIT evals (Builder 50K, 25K #2) size by lit_sizing.two_week: never more than 40% of the room (room_f 0.4) and never past the
 *  daily loss left (dll_cap) -> max $ per trade; losers to the floor at that size. Other accounts: no derivable rule -> '—'.
 *  The last real trade's risk (PC post, else trades.json) is the small "at last size" figure. Room + daily loss: from Accounts. */
const LIT_EVAL = { zlarior: 1, fresh25: 1 };
export function shield(W, lite, trades) {
  return arr(W && W.tiles).filter((T) => isObj(T) && !HIDE.test(`${T.key} ${T.name}`)).map((T) => {
    const room = num(T.room && T.room.usd), of = num(T.room && T.room.of), frac = num(T.room && T.room.frac);
    const dl = isObj(T.dll) ? { of: num(T.dll.of), used: num(T.dll.used) } : dllFallback(T.key, lite);
    const dayLeft = dl && dl.of !== null && dl.used !== null ? Math.max(0, dl.of - dl.used) : null;
    const lr = lastRiskAny(T.key, lite, trades);
    const rule = LIT_EVAL[T.key] && !T.funded && room !== null;
    let max = rule ? Math.round(ROOM_F * room) : null;
    if (max !== null && dayLeft !== null && dayLeft > 0) max = Math.min(max, Math.round(dayLeft));
    const ruleText = rule ? 'LIT eval rule: max 40% of room, never past the daily loss left' : 'no sizing rule published for this account';
    const worst = max && room !== null ? Math.floor(room / max + 1e-9) : null;
    const worstDay = max && dayLeft !== null ? Math.floor(dayLeft / max + 1e-9) : null;
    const atLast = lr && lr.usd > 0 && room !== null ? Math.floor(room / lr.usd + 1e-9) : null;
    const f = frac !== null ? Math.max(0, Math.min(1, frac)) : null;
    return { key: T.key, name: T.name, funded: !!T.funded, has: !!T.has, room, of, frac: f, dayLeft, dayOf: dl ? dl.of : null,
      max, rule: !!rule, ruleText, worst, worstDay, last: lr, atLast,
      // kept for the tile / tests: the headline numbers
      per: max, losersFloor: worst, losersDay: worstDay,
      cracks: f === null ? 0 : f >= 0.75 ? 0 : f >= 0.5 ? 1 : f >= 0.25 ? 2 : 3,
      lvl: f === null ? 'none' : f >= 0.5 ? 'ok' : f >= 0.25 ? 'warn' : 'bad', ageS: num(T.source && T.source.ageS), age: T.source ? String(T.source.age || '') : '' };
  });
}

// ------------------------------------------------------------------------------------------------ 4. STREAK + DISCIPLINE (pure)
export function streak(lite, trades, t) {
  const rm = isObj(lite) && isObj(lite.pc) && isObj(lite.pc.remote) ? lite.pc.remote : null, ho = rm && isObj(rm.handsoff) ? rm.handsoff : null;
  const lt = isObj(lite) ? num(lite.t) : null;
  const ev = ho ? arr(ho.events).filter(isObj).map((e) => ({ when: String(e.when || '').slice(0, 20), label: String(e.label || '').slice(0, 40), points: num(e.points) })) : [];
  // the bot's own record: live exits that were the plan's (stop / target / break-even / time / 15-min cut / flat), newest run without a CUT by hand
  const live = arr(isObj(trades) ? trades.trades : null).filter((x) => isObj(x) && x.src === 'live').sort((a, b) => (num(a.t) || 0) - (num(b.t) || 0));
  const RULE = /^(STOP|TARGET|BE|TIME|FLAT|CUT_T15|T15)$/;
  let run = 0; for (let i = live.length - 1; i >= 0; i--) { if (RULE.test(String(live[i].k))) run++; else break; }
  return { has: !!ho, score: ho ? num(ho.score) : null, week: ho ? String(ho.week || '').slice(0, 10) : '', verdict: ho ? String(ho.verdict || '').slice(0, 120) : '',
    lost: ho ? num(ho.lost) : null, usd: ho ? num(ho.usd) : null, events: ev.slice(-3), clean: ho ? ev.length === 0 : null,
    ageS: lt !== null && ho ? Math.max(0, t - lt) : null, ruleRun: live.length ? run : null, liveN: live.length };
}


// ------------------------------------------------------------------------------------------------ v8 (pure): TONIGHT · PAYOUT COUNTDOWNS · WHAT MAKES $ NEXT
// Tonight (owner 12-03 ~20:00 ET): 2 new Rapid EOD 25K accounts. The bot's slots: Rapid #2 (data/rapid2.json) and #3 (data/rapid3.json,
// find-money-rapid3 landed 12-02); steps from docs/ADD_RAPID_25K.md. A step is DONE only when the PC post shows it (Accounts' build).
const RAPID_NEW = ['rapid2', 'rapid3'];
export function tonight(W, t) {
  const tiles = arr(W && W.tiles).filter((T) => isObj(T) && !HIDE.test(`${T.key} ${T.name}`));
  const E = etNow(t);
  const slots = RAPID_NEW.map((k, i) => {
    const T = tiles.find((x) => x.key === k) || null;
    const armed = T && T.armed ? T.armed.state : null, days = T && T.days ? num(T.days.n) : null;
    const steps = [
      { id: 'buy', text: 'Buy on MFFU: Rapid EOD 25K, code CLUB ($97.20)', done: T ? true : null },
      { id: 'add', text: 'Add it: PC link + /add-account/, plan Rapid EOD 25K', done: !!T },
      { id: 'arm', text: 'Start it: type your live phrase, the bot arms it when flat', done: T ? (armed === 'armed' ? true : armed === 'off' ? false : null) : false },
      { id: 'report', text: 'PC reports its numbers ($25,000 start)', done: T ? !!T.has : false },
      { id: 'trade', text: 'First trade (MFFU needs 4 trading days)', done: T ? days !== null && days > 0 : false },
    ];
    const n = steps.filter((x) => x.done === true).length;
    return { key: k, name: `Rapid #${i + 2}`, found: !!T, armed, steps, n, of: steps.length, ageS: T ? num(T.source && T.source.ageS) : null };
  });
  const builders = tiles.filter((x) => /^(zlarior|fresh25|atlas)$/.test(x.key)).length, rapids = tiles.filter((x) => /^rapid/.test(x.key)).length;
  const total = builders + rapids + slots.filter((x) => !x.found).length;
  return { slots, done: slots.reduce((a, x) => a + x.n, 0), of: slots.reduce((a, x) => a + x.of, 0), etMin: E ? E.min : null, startsAt: 20 * 60,
    cap: { total, limit: 5, over: Math.max(0, total - 5) },
    ageS: (() => { const a = slots.map((x) => x.ageS).filter((x) => x !== null); return a.length ? Math.max(...a) : null; })() };
}
/** per FUNDED account: $ to the next request (Accounts' ring), the request, the days MFFU still needs (payout() above, funded only) */
export function payouts(W) { return payout(W).filter((r) => r.funded); }
/** the ONE next money action, from real data only, in this order: a payout you can ask now > an account that is OFF > tonight's
 *  new Rapids not trading yet > the funded account nearest its request > the eval nearest its pass. */
export function next(W, ton) {
  const tiles = arr(W && W.tiles).filter((T) => isObj(T) && !HIDE.test(`${T.key} ${T.name}`));
  const P = payout(W);
  const ready = P.find((r) => r.funded && r.ready);
  if (ready) return { kind: 'ask', head: `Ask for your ${ready.kind}`, usd: ready.ask, name: ready.name, why: `${ready.name}: MFFU's rules are met. Request it in MFFU's dashboard.`, pct: 100, ageS: ready.ageS };
  const off = tiles.find((T) => T.has && T.armed && T.armed.state === 'off');
  if (off) return { kind: 'arm', head: `${off.name} is OFF`, usd: null, hero: 'OFF', name: off.name, why: 'An account that is off cannot earn. START BOT and your phrase arm it.', pct: null, ageS: num(off.source && off.source.ageS) };
  const tn = ton && arr(ton.slots).find((x) => x.found && x.armed === 'off');
  if (tn) return { kind: 'tonight', head: `Arm ${tn.name}`, usd: null, name: tn.name, hero: `${tn.n}/${tn.of}`, why: `${tn.name} is added but OFF: type your phrase at START (the bot waits until flat).`, pct: Math.round((tn.n / tn.of) * 100), ageS: tn.ageS };
  const near = (rows) => rows.filter((r) => r.left !== null && r.left > 0).sort((a, b) => a.left - b.left)[0] || null;
  const f = near(P.filter((r) => r.funded));
  if (f) return { kind: 'payout', head: `${usd(f.left)} more on ${f.name}`, usd: f.left, name: f.name, ask: f.ask,
    why: `then a ${f.ask !== null ? usd(f.ask) + ' ' : ''}${f.kind} request${f.daysLeft ? ` (and ${f.daysLeft} more traded day${f.daysLeft === 1 ? '' : 's'})` : ''}`, eta: f.eta, pct: f.pct, ageS: f.ageS };
  const e = near(P.filter((r) => !r.funded));
  if (e) return { kind: 'pass', head: `${usd(e.left)} to pass ${e.name}`, usd: e.left, name: e.name, why: 'a pass turns the eval into a funded account', eta: e.eta, pct: e.pct, ageS: e.ageS };
  return { kind: 'none', head: DASH, usd: null, name: '', why: 'No account numbers from the PC yet.', pct: null, ageS: null };
}

/** the whole model (tests compare it with the source files) */
export function model(src, t) {
  const S = isObj(src) ? src : {};
  let W = null; try { W = S.wall || (S.acc && XA ? XA.build(S.acc, t) : null); } catch (_) { W = null; }
  const lite = S.acc && isObj(S.acc.lite) ? S.acc.lite : null;
  const ton = tonight(W, t);
  return { radar: radar(S.brief, lite, t), payout: payout(W), shield: shield(W, lite, S.trades), streak: streak(lite, S.trades, t), tonight: ton, payouts: payouts(W), next: next(W, ton) };
}

// ------------------------------------------------------------------------------------------------ the view (browser only)
const SVGNS = 'http://www.w3.org/2000/svg';
function el(tag, cls, text, attrs) {
  const n = document.createElement(tag); if (cls) n.className = cls;
  if (text !== undefined && text !== null && text !== '') n.textContent = String(text);
  if (attrs) for (const k of Object.keys(attrs)) if (attrs[k] !== null && attrs[k] !== undefined) n.setAttribute(k, String(attrs[k]));
  return n;
}
function svg(tag, attrs) { const n = document.createElementNS(SVGNS, tag); for (const k of Object.keys(attrs || {})) n.setAttribute(k, String(attrs[k])); return n; }
const reduced = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } };

const ICON = { next: 'dollar', tonight: 'rocket', payouts: 'trophy', radar: 'target', payout: 'wallet', shield: 'shield', streak: 'flame' };
const SRC = { next: 'SRC PC report · Accounts', tonight: 'SRC PC report · Accounts', payouts: 'SRC PC report · Accounts', radar: 'SRC brief · last close', payout: 'SRC PC report · Accounts', shield: 'SRC PC report · Accounts', streak: 'SRC PC hands-off score' };
// design's one age style (x-design age chip): the brief / price by the clock, the PC report by trading days
const AGEOPT = { next: { tradingDay: true, lag: 1 }, tonight: { fresh: 1800, stale: 3 * 3600 }, payouts: { tradingDay: true, lag: 1 }, radar: { fresh: 3600, stale: 26 * 3600 }, payout: { tradingDay: true, lag: 1 }, shield: { tradingDay: true, lag: 1 }, streak: { tradingDay: true, lag: 1 } };
/** a holo panel: design's card() (v7 holo layers, icon from NQX.icons) when the kit is on the page, else our own stand-in with the same parts */
function panel(name, title, micro, demo) {
  const DS = window.NQX && window.NQX.design, IC = window.NQX && window.NQX.icons;
  if (DS && typeof DS.card === 'function') {
    try {
      const ic = IC && typeof IC.names === 'function' && IC.names().indexOf(ICON[name]) >= 0 ? ICON[name] : undefined;
      const k = DS.card({ title, icon: ic, micro: SRC[name] || micro, z: name === 'next' ? 3 : 2, tilt: V8.includes(name), live: name === 'next', ts: null, ageOpts: AGEOPT[name], demo: !!demo, cls: `xf-card xf-dk xf-${name}` });
      k.el.setAttribute('data-xf', name);
      return { c: k.el, body: k.body, age: { design: k, name }, k };
    } catch (_) { /* own panel */ }
  }
  const c = el('section', `xf-card xf-${name}`, null, { 'data-xf': name, 'aria-label': title });
  for (const k of ['tl', 'tr', 'bl', 'br']) c.appendChild(el('i', `xf-br xf-br--${k}`, null, { 'aria-hidden': 'true' }));
  const h = el('header', 'xf-head');
  h.appendChild(el('span', 'xf-micro', micro)); h.appendChild(el('h3', 'xf-title', title));
  const age = el('span', 'xf-age', DASH, { 'data-xf-age': '' }); h.appendChild(age);
  c.appendChild(h);
  const body = el('div', 'xf-body'); c.appendChild(body);
  return { c, body, age };
}
function setAge(node, s, fresh, old, label) {
  if (node && node.design) {      // design's age chip (one style deck-wide); the source words go in the micro row
    const k = node.design, mi = k.head && k.head.querySelector('.x-micro');
    if (mi && label) mi.textContent = `SRC ${label}`;
    if (k.age) k.age.set(s === null || s === undefined ? null : Date.now() - s * 1000);
    return;
  }
  node.textContent = s === null || s === undefined ? `${label || 'data'} · age unknown` : `${label ? label + ' · ' : ''}${ago(s)}`;
  node.setAttribute('data-lvl', ageLvl(s, fresh, old));
}
/** numbers decode in (scramble -> value, 300 ms), skipped under reduced motion */
function decode(node, text) {
  const s = String(text);
  if (node.textContent === s) return;
  const DS = window.NQX && window.NQX.design;
  if (DS && typeof DS.decode === 'function') { try { DS.decode(node, s); return; } catch (_) { /* own */ } }
  if (reduced() || !/\d/.test(s)) { node.textContent = s; return; }
  const t0 = performance.now(), G = '▮▯';
  const step = (now) => {
    const k = Math.min(1, (now - t0) / 300);
    node.textContent = k >= 1 ? s : s.replace(/\d/g, (d, i) => (i / s.length < k ? d : G[(Math.random() * 2) | 0]));
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
function num2(parent, cls, text, label) {
  const w = el('div', `xf-num ${cls || ''}`);
  const v = el('b', 'xf-v'); decode(v, text); w.appendChild(v);
  if (label) w.appendChild(el('span', 'xf-l', label));
  parent.appendChild(w); return w;
}
function demoChip(c) { if (!c.querySelector('.x-age--demo, .xf-demo')) c.appendChild(el('span', 'xf-demo', 'DEMO')); }

// -- radar
function drawRadar(P, R, demo) {
  const b = P.body; b.textContent = '';
  setAge(P.age, R.price ? R.price.ageS : null, 1200, 6 * 3600, R.price ? (R.price.src === 'PC live price' ? 'PC live price' : 'brief · last close') : 'brief');
  if (demo) demoChip(P.c);
  if (!R.has) { b.appendChild(el('p', 'xf-empty', `${DASH} No LIT levels yet: brief.json has no watch list or no price.`)); return; }
  const wrap = el('div', 'xf-radar-wrap');
  const S = svg('svg', { viewBox: '-100 -100 200 200', class: 'xf-radar-svg', role: 'img', 'aria-label': `Radar: ${R.levels.length} levels LIT would sweep around ${px(R.price.px)}` });
  for (const r of [30, 60, 90]) S.appendChild(svg('circle', { r, class: 'xf-ring' }));
  S.appendChild(svg('line', { x1: -95, y1: 0, x2: 95, y2: 0, class: 'xf-axis' })); S.appendChild(svg('line', { x1: 0, y1: -95, x2: 0, y2: 95, class: 'xf-axis' }));
  const mx = Math.max(...R.levels.map((l) => l.dist), 1);
  R.levels.forEach((l, i) => {
    const k = R.levels.slice(0, i).filter((m) => m.above === l.above).length, off = [-0.45, 0.45, -1.05, 1.05, -1.4, 1.4][k] || 0;
    const r = 14 + 76 * Math.sqrt(l.dist / mx), a = (l.above ? -1 : 1) * (Math.PI / 2) + off;
    const x = Math.cos(a) * r, y = Math.sin(a) * r, g = svg('g', { class: `xf-blip ${l.above ? 'up' : 'dn'}${i === 0 ? ' near' : ''}`, transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})` });
    g.appendChild(svg('circle', { r: i === 0 ? 5 : 3.5 })); const lf = x < 0, tx = svg('text', { x: lf ? -7 : 7, y: 3, 'text-anchor': lf ? 'end' : 'start' }); tx.textContent = l.name; g.appendChild(tx);
    S.appendChild(g);
  });
  const core = svg('circle', { r: 4, class: 'xf-core' }); S.appendChild(core);
  wrap.appendChild(el('div', 'xf-sweep', null, { 'aria-hidden': 'true' }));
  wrap.appendChild(S);
  const hud = el('div', 'xf-radar-hud');
  num2(hud, 'gold', px(R.price.px), 'NQ now');
  const near = R.levels[0];
  num2(hud, near.above ? 'up' : 'dn', `${pts(near.dist)} pts`, `to ${near.name} · ${usd(near.usd)}/MNQ`);
  wrap.appendChild(hud);
  b.appendChild(wrap);
  const w = el('div', `xf-win ${R.win.open ? 'open' : 'shut'}`);
  w.appendChild(el('span', 'xf-dot', null, { 'aria-hidden': 'true' }));
  w.appendChild(el('span', '', R.done ? `${R.win.text}${(/\(([^)]*)\)/.exec(R.done) || [])[1] ? ` (${/\(([^)]*)\)/.exec(R.done)[1]})` : ''}` : R.win.text));
  if (R.win.open && R.win.spanMin) { const bar = el('i', 'xf-winbar'); bar.style.setProperty('--f', String(Math.max(0, Math.min(1, R.win.leftMin / R.win.spanMin)))); w.appendChild(bar); }
  b.appendChild(w);
  const ul = el('ul', 'xf-levels');
  for (const l of R.levels) {
    const li = el('li', l.above ? 'up' : 'dn');
    li.appendChild(el('b', 'xf-lv-n', l.name)); li.appendChild(el('span', 'xf-lv-p', px(l.price)));
    li.appendChild(el('span', 'xf-lv-d', `${l.above ? '▲' : '▼'} ${pts(l.dist)} pts · ${usd(l.usd)}/MNQ`));
    li.appendChild(el('span', 'xf-lv-w', l.what));
    ul.appendChild(li);
  }
  b.appendChild(ul);
  b.appendChild(el('p', 'xf-foot', `Levels: LIT's watch list in the brief for ${R.briefDay || DASH} (${ago(R.briefAgeS)}). A setup needs a sweep past the level by half an ATR, then a 5m close back through the shift level. $ per point per MNQ = $2.`));
}

// -- payout
function drawPayout(P, rows, demo) {
  const b = P.body; b.textContent = '';
  const ages = rows.map((r) => r.ageS).filter((x) => x !== null);
  setAge(P.age, ages.length ? Math.max(...ages) : null, 1200, 3600, 'PC report · Accounts');
  if (demo) demoChip(P.c);
  if (!rows.length) { b.appendChild(el('p', 'xf-empty', `${DASH} No accounts from the Accounts lane yet.`)); return; }
  for (const r of rows) {
    const row = el('div', `xf-pay ${r.ready ? 'ready' : ''}`, null, { 'data-key': r.key });
    const top = el('div', 'xf-pay-top');
    top.appendChild(el('b', 'xf-pay-n', r.name)); top.appendChild(el('span', `xf-chip ${r.funded ? 'mint' : 'violet'}`, r.stage || DASH));
    row.appendChild(top);
    // what is NEW here leads (days to the MFFU minimum, the request, the pace); the $ to go is Accounts' number, shown once, tagged
    const mid = el('div', 'xf-pay-mid');
    num2(mid, r.daysLeft === 0 ? 'mint' : 'gold', r.daysLeft === null ? DASH : String(r.daysLeft), 'traded days still needed');
    if (r.ask !== null) num2(mid, 'mint', usd(r.ask), `${r.kind} request`);
    num2(mid, '', r.pace === null ? DASH : usd(r.pace), 'per minimum day');
    row.appendChild(mid);
    const bar = el('div', 'xf-energy', null, { role: 'meter', 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': r.pct === null ? '0' : String(r.pct), 'aria-label': `${r.name}: ${r.pct === null ? 'no numbers' : r.pct + '%'} of the way` });
    const fill = el('i', 'xf-energy-fill'); fill.style.setProperty('--p', String(r.pct === null ? 0 : r.pct / 100)); bar.appendChild(fill);
    row.appendChild(bar);
    row.appendChild(el('p', 'xf-pay-acc', `${r.ready ? `${r.kind} can be asked` : `${r.big} to ${r.kind}`}${r.pct !== null ? ` · ${r.pct}%` : ''} · from Accounts`));
    row.appendChild(el('p', 'xf-pay-note', r.daysText));
    if (r.eta) row.appendChild(el('p', 'xf-pay-eta', r.eta));
    b.appendChild(row);
  }
  b.appendChild(el('p', 'xf-foot', 'Days and the $ to go: the Accounts wall (MFFU rules, docs/ACCOUNT_RULES.md); dates: research replays, not promises. Sim-funded accounts start at $0; 1st payout at MFFU\'s minimum, then the max request.'));
}

// -- shield
const SHIELD_D = 'M0,-46 L38,-32 L34,8 C30,28 14,40 0,48 C-14,40 -30,28 -34,8 L-38,-32 Z';
const CRACKS = ['M-6,-40 L2,-22 L-8,-6 L4,10', 'M22,-28 L12,-12 L20,4 L10,22', 'M-26,-20 L-14,-4 L-24,14 L-10,30'];
function drawShield(P, rows, demo) {
  const b = P.body; b.textContent = '';
  const ages = rows.map((r) => r.ageS).filter((x) => x !== null);
  setAge(P.age, ages.length ? Math.max(...ages) : null, 1200, 3600, 'PC report · Accounts');
  if (demo) demoChip(P.c);
  if (!rows.length) { b.appendChild(el('p', 'xf-empty', `${DASH} No accounts from the Accounts lane yet.`)); return; }
  const grid = el('div', 'xf-shields');
  for (const r of rows) {
    const cell = el('div', `xf-sh ${r.lvl}`, null, { 'data-key': r.key });
    const S = svg('svg', { viewBox: '-50 -52 100 104', class: 'xf-sh-svg', role: 'img', 'aria-label': `${r.name}: ${r.frac === null ? 'room unknown' : Math.round(r.frac * 100) + '% of the room left'}` });
    const id = `xfsh-${r.key}-${Math.random().toString(36).slice(2, 7)}`;
    const cp = svg('clipPath', { id }); cp.appendChild(svg('path', { d: SHIELD_D })); S.appendChild(cp);
    S.appendChild(svg('path', { d: SHIELD_D, class: 'xf-sh-back' }));
    const lv = r.frac === null ? 0 : r.frac, h = 96 * lv;
    S.appendChild(svg('rect', { x: -50, y: 48 - h, width: 100, height: h + 4, class: 'xf-sh-fill', 'clip-path': `url(#${id})` }));
    S.appendChild(svg('path', { d: SHIELD_D, class: 'xf-sh-edge' }));
    for (let i = 0; i < r.cracks; i++) S.appendChild(svg('path', { d: CRACKS[i], class: 'xf-sh-crack' }));
    const tx = svg('text', { x: 0, y: 6, class: 'xf-sh-pct' }); tx.textContent = r.frac === null ? DASH : `${Math.round(r.frac * 100)}%`; S.appendChild(tx);
    cell.appendChild(S);
    cell.appendChild(el('b', 'xf-sh-n', r.name));
    const kv = el('dl', 'xf-kv');
    const add = (k, v) => { kv.appendChild(el('dt', '', k)); const dd = el('dd', ''); decode(dd, v); kv.appendChild(dd); };
    add('Losers at max size', r.worst === null ? DASH : `≥ ${r.worst}`);
    if (r.dayOf !== null && r.rule) add('Today at max size', r.worstDay === null ? DASH : String(r.worstDay));
    add('Max risk / trade', r.max === null ? DASH : usd(r.max));
    add('At last size', r.atLast === null ? DASH : `~${r.atLast} (${usd(r.last.usd)})`);
    add('Room · Accounts', r.room === null ? DASH : `${usd(r.room)}${r.of !== null ? ` of ${usd(r.of)}` : ''}`);
    add('Day loss left · Accounts', r.dayLeft === null ? DASH : `${usd(r.dayLeft)}${r.dayOf !== null ? ` of ${usd(r.dayOf)}` : ''}`);
    cell.appendChild(kv);
    cell.appendChild(el('p', 'xf-sh-src', `${r.ruleText}${r.last ? ` · last real trade ${r.last.day} (${r.last.src})` : ''}`));
    grid.appendChild(cell);
  }
  b.appendChild(grid);
  b.appendChild(el('p', 'xf-foot', 'Worst case first: losers to the max-loss floor if every trade risks the bot\'s max (LIT evals: 40% of the room, never past the day\'s loss left; it shrinks after each loss, so it is at least this many). Room and daily loss: the Accounts wall. Cracks at 75%, 50%, 25% room left.'));
}


// -- the Command tiles (~170 x 150 at 390, <= 4 words): the same model, the one number that matters
function tileShell(P, ageS, fresh, old, label, demo) { P.body.textContent = ''; setAge(P.age, ageS, fresh, old, label); if (demo) demoChip(P.c); }
function drawRadarTile(P, R, demo) {
  tileShell(P, R.price ? R.price.ageS : null, 1200, 6 * 3600, R.price && R.price.src === 'PC live price' ? 'PC price' : 'brief', demo);
  const n = R.has ? R.levels[0] : null, b = P.body;
  const S = svg('svg', { viewBox: '-50 -50 100 100', class: 'xf-tile-radar', 'aria-hidden': 'true' });
  for (const r of [16, 32, 47]) S.appendChild(svg('circle', { r, class: 'xf-ring' }));
  if (R.has) { const mx = Math.max(...R.levels.map((l) => l.dist), 1); R.levels.forEach((l, i) => { const r = 8 + 38 * Math.sqrt(l.dist / mx), a = (l.above ? -1 : 1) * Math.PI / 2 + (i % 2 ? 0.6 : -0.6);
    S.appendChild(svg('circle', { cx: (Math.cos(a) * r).toFixed(1), cy: (Math.sin(a) * r).toFixed(1), r: i ? 2.5 : 4, class: `xf-tblip ${l.above ? 'up' : 'dn'}` })); }); }
  S.appendChild(svg('circle', { r: 3, class: 'xf-core' }));
  const w = el('div', 'xf-tile-vis'); w.appendChild(el('i', 'xf-sweep xf-sweep--tile', null, { 'aria-hidden': 'true' })); w.appendChild(S); b.appendChild(w);
  if (R.done) {      // LIT took its 1 trade today: no sweep to wait for (qa 12-03), the same rule as the full radar
    P.c.classList.add('xf-done');
    num2(b, '', 'LIT done', (R.win.text.split(' · ')[1] || 'next window tomorrow'));
    P.c.setAttribute('aria-label', `Next sweep: ${R.win.text}`);
    return;
  }
  P.c.classList.remove('xf-done');
  num2(b, n ? (n.above ? 'up' : 'dn') : '', n ? `${Math.round(n.dist).toLocaleString('en-US')} pts` : DASH, n ? `${n.name} · ${usd(n.usd)}/MNQ` : 'no levels');
  P.c.setAttribute('aria-label', n ? `Next sweep: ${n.name}, ${pts(n.dist)} points away, ${usd(n.usd)} per micro` : 'Next sweep: no levels');
}
function drawShieldTile(P, rows, demo) {
  const ages = rows.map((r) => r.ageS).filter((x) => x !== null);
  tileShell(P, ages.length ? Math.max(...ages) : null, 1200, 3600, 'PC report', demo);
  const ruled = rows.filter((r) => r.worst !== null).sort((a, b) => a.worst - b.worst || a.room - b.room);
  const w = ruled[0] || rows.filter((r) => r.frac !== null).sort((a, b) => a.frac - b.frac)[0] || null, b = P.body;
  const S = svg('svg', { viewBox: '-50 -52 100 104', class: 'xf-sh-svg xf-tile-shield', 'aria-hidden': 'true' });
  const id = `xfst-${Math.random().toString(36).slice(2, 7)}`, cp = svg('clipPath', { id }); cp.appendChild(svg('path', { d: SHIELD_D })); S.appendChild(cp);
  S.appendChild(svg('path', { d: SHIELD_D, class: 'xf-sh-back' }));
  const h = 96 * (w ? w.frac : 0); S.appendChild(svg('rect', { x: -50, y: 48 - h, width: 100, height: h + 4, class: 'xf-sh-fill', 'clip-path': `url(#${id})` }));
  S.appendChild(svg('path', { d: SHIELD_D, class: 'xf-sh-edge' }));
  for (let i = 0; i < (w ? w.cracks : 0); i++) S.appendChild(svg('path', { d: CRACKS[i], class: 'xf-sh-crack' }));
  const v = el('div', `xf-tile-vis xf-sh ${w ? w.lvl : 'none'}`); v.appendChild(S); b.appendChild(v);
  const L = w ? w.worst : null;
  num2(b, w ? (w.lvl === 'bad' || (L !== null && L <= 1) ? 'warn' : 'mint') : '', L === null ? DASH : `≥${L} loser${L === 1 ? '' : 's'}`, w ? `${w.name} · max ${usd(w.max)}` : 'no room numbers');
  P.c.setAttribute('aria-label', w ? `Risk shield: ${w.name} can take ${L === null ? 'unknown' : L} losers, ${usd(w.room)} room left` : 'Risk shield: no numbers');
}

// -- streak
function drawStreak(P, s, demo) {
  const b = P.body; b.textContent = '';
  setAge(P.age, s.ageS, 1200, 3600, 'PC hands-off score');
  if (demo) demoChip(P.c);
  const top = el('div', 'xf-st-top');
  const sc = s.score, f = sc === null ? 0 : Math.max(0, Math.min(1, sc / 100));
  const S = svg('svg', { viewBox: '-50 -50 100 100', class: 'xf-st-ring', role: 'img', 'aria-label': `Hands-off score ${sc === null ? 'not sent' : sc + ' of 100'}` });
  S.appendChild(svg('circle', { r: 40, class: 'xf-st-track' }));
  const C = 2 * Math.PI * 40; S.appendChild(svg('circle', { r: 40, class: `xf-st-arc ${sc === null ? 'none' : sc >= 80 ? 'ok' : sc >= 50 ? 'warn' : 'bad'}`, 'stroke-dasharray': `${(C * f).toFixed(1)} ${C.toFixed(1)}`, transform: 'rotate(-90)' }));
  const t1 = svg('text', { x: 0, y: 6, class: 'xf-st-v' }); t1.textContent = sc === null ? DASH : String(sc); S.appendChild(t1);
  top.appendChild(S);
  const side = el('div', 'xf-st-side');
  num2(side, s.clean ? 'mint' : s.clean === false ? 'warn' : '', s.clean === null ? DASH : s.clean ? 'CLEAN' : `${s.events.length} step-in${s.events.length === 1 ? '' : 's'}`, s.week ? `this week (from ${s.week})` : 'this week');
  num2(side, 'gold', s.ruleRun === null ? DASH : String(s.ruleRun), `live trades in a row closed by the plan (of ${s.liveN})`);
  top.appendChild(side);
  b.appendChild(top);
  if (s.verdict) b.appendChild(el('p', 'xf-st-verdict', s.verdict));
  if (s.usd !== null && s.usd !== 0) b.appendChild(el('p', 'xf-st-cost', `Stepping in cost ${usd(s.usd, true)} vs the backtest this week.`));
  if (s.events.length) { const ol = el('ol', 'xf-st-ev'); for (const e of s.events) ol.appendChild(el('li', '', `${e.label} · ${e.when}${e.points !== null ? ` · −${e.points}` : ''}`)); b.appendChild(ol); }
  if (!s.has) b.appendChild(el('p', 'xf-empty', `${DASH} The PC has not sent its hands-off score in its status post yet.`));
  b.appendChild(el('p', 'xf-foot', 'Every week starts at 100; a hand-closed trade, a kill, a stop, a pause or a settings edit takes points off (engine/handsoff.py). Letting the bot run is the edge.'));
}


// -- v8 views ------------------------------------------------------------------------------------------------
function ringSvg(pct, cls, label) {
  const S = svg('svg', { viewBox: '-50 -50 100 100', class: `xf8-ring ${cls || ''}`, role: 'img', 'aria-label': label || '' });
  const C = 2 * Math.PI * 42, f = pct === null || pct === undefined ? 0 : Math.max(0, Math.min(1, pct / 100));
  const g = svg('linearGradient', { id: `xf8g${Math.random().toString(36).slice(2, 7)}`, x1: 0, y1: 0, x2: 1, y2: 1 });
  g.appendChild(svg('stop', { offset: '0', class: 'xf8-s0' })); g.appendChild(svg('stop', { offset: '1', class: 'xf8-s1' }));
  const defs = svg('defs', {}); defs.appendChild(g); S.appendChild(defs);
  S.appendChild(svg('circle', { r: 42, class: 'xf8-track' }));
  for (let i = 0; i < 36; i++) { const a = (i / 36) * 2 * Math.PI; S.appendChild(svg('line', { x1: (Math.cos(a) * 46).toFixed(1), y1: (Math.sin(a) * 46).toFixed(1), x2: (Math.cos(a) * (i % 3 ? 47.5 : 49)).toFixed(1), y2: (Math.sin(a) * (i % 3 ? 47.5 : 49)).toFixed(1), class: 'xf8-tick' })); }
  const arc = svg('circle', { r: 42, class: 'xf8-arc', stroke: `url(#${g.getAttribute('id')})`, 'stroke-dasharray': `${(C * f).toFixed(1)} ${C.toFixed(1)}`, transform: 'rotate(-90)' });
  arc.style.setProperty('--c', C.toFixed(1)); S.appendChild(arc);
  if (f > 0) { const a = f * 2 * Math.PI - Math.PI / 2; S.appendChild(svg('circle', { cx: (Math.cos(a) * 42).toFixed(1), cy: (Math.sin(a) * 42).toFixed(1), r: 3.2, class: 'xf8-head' })); }
  return S;
}
function particles(host, n) {   // meaningful: the stream's density = how far along the money is (n = 4..18); CSS only, off under reduced motion
  const w = el('div', 'xf8-flow', null, { 'aria-hidden': 'true' });
  for (let i = 0; i < n; i++) { const p = el('i', 'xf8-p'); p.style.setProperty('--i', String(i)); p.style.setProperty('--x', String(((i * 37) % 100) / 100)); w.appendChild(p); }
  host.appendChild(w);
}
function drawNext(P, N, demo) {
  const b = P.body; b.textContent = '';
  setAge(P.age, N.ageS, 1200, 3600, 'PC report · Accounts');
  if (demo) demoChip(P.c);
  P.c.setAttribute('data-kind', N.kind);
  const stage = el('div', 'xf8-next');
  particles(stage, N.pct === null ? 6 : 4 + Math.round((N.pct / 100) * 14));
  const vis = el('div', 'xf8-next-vis'); vis.appendChild(ringSvg(N.pct, 'big', N.pct === null ? '' : `${N.pct}% of the way`));
  const core = el('div', 'xf8-next-core');
  const big = el('b', 'xf8-hero'); decode(big, N.usd !== null ? usd(N.usd) : N.hero || DASH); core.appendChild(big);
  core.appendChild(el('span', 'xf8-hero-l', N.kind === 'ask' ? 'ready to ask' : N.kind === 'payout' ? 'more profit' : N.kind === 'pass' ? 'to pass' : N.kind === 'tonight' ? 'steps done' : N.kind === 'arm' ? 'not trading' : 'no data'));
  vis.appendChild(core); stage.appendChild(vis);
  b.appendChild(stage);
  b.appendChild(el('p', 'xf8-head-line', N.head));
  b.appendChild(el('p', 'xf8-why', N.why));
  if (N.eta) b.appendChild(el('p', 'xf8-eta', N.eta));
  b.appendChild(el('p', 'xf-foot', 'Picks ONE action from the PC report, in this order: a payout you can ask now, an account that is off, tonight\'s new Rapids, the funded account nearest its request, the eval nearest its pass. $ from the Accounts wall.'));
}
function drawTonight(P, T, demo) {
  const b = P.body; b.textContent = '';
  setAge(P.age, T.ageS, 1200, 3600, 'PC report · Accounts');
  if (demo) demoChip(P.c);
  const top = el('div', 'xf8-ton-top');
  const pct = T.of ? Math.round((T.done / T.of) * 100) : 0;
  top.appendChild(ringSvg(pct, 'small', `${T.done} of ${T.of} steps done`));
  const tt = el('div', 'xf8-ton-tt');
  num2(tt, T.done === T.of ? 'mint' : 'gold', `${T.done}/${T.of}`, 'steps done (seen in the PC post)');
  const left = T.etMin !== null ? T.startsAt - T.etMin : null;
  tt.appendChild(el('span', 'xf-l', left !== null && left > 0 ? `starts ~20:00 ET (in ${dur(left)})` : 'tonight, from ~20:00 ET'));
  top.appendChild(tt); b.appendChild(top);
  const cols = el('div', 'xf8-ton-cols');
  for (const sl of T.slots) {
    const c = el('div', `xf8-slot ${sl.found ? 'found' : ''}`, null, { 'data-key': sl.key });
    const h = el('div', 'xf8-slot-h'); h.appendChild(el('b', '', sl.name)); h.appendChild(el('span', `xf-chip ${sl.n === sl.of ? 'mint' : 'violet'}`, sl.found ? `${sl.n}/${sl.of}` : 'not yet')); c.appendChild(h);
    const ol = el('ol', 'xf8-steps');
    sl.steps.forEach((st, i) => {
      const li = el('li', st.done === true ? 'done' : st.done === null ? 'unk' : '', null, { 'data-step': st.id });
      li.style.setProperty('--d', String(i));
      li.appendChild(el('i', 'xf8-chk', st.done === true ? '✓' : st.done === null ? '?' : String(i + 1), { 'aria-hidden': 'true' }));
      li.appendChild(el('span', '', st.text));
      li.setAttribute('aria-label', `${st.text}: ${st.done === true ? 'done' : st.done === null ? 'not visible from here' : 'not yet'}`);
      ol.appendChild(li);
    });
    c.appendChild(ol); cols.appendChild(c);
  }
  b.appendChild(cols);
  if (T.cap.over > 0) b.appendChild(el('p', 'xf8-warn', `MFFU funds at most ${T.cap.limit} accounts at a time: with both new Rapids you hold ${T.cap.total}. All pass = one waits for a free funded place.`));
  b.appendChild(el('p', 'xf-foot', 'Steps from docs/ADD_RAPID_25K.md. A tick appears only when the PC post shows it (added, armed, numbers, first trade); "?" = the purchase itself is not visible from here.'));
}
function drawPayouts(P, rows, demo) {
  const b = P.body; b.textContent = '';
  const ages = rows.map((r) => r.ageS).filter((x) => x !== null);
  setAge(P.age, ages.length ? Math.max(...ages) : null, 1200, 3600, 'PC report · Accounts');
  if (demo) demoChip(P.c);
  if (!rows.length) { b.appendChild(el('p', 'xf-empty', `${DASH} No funded account yet: a pass makes one.`)); return; }
  const g = el('div', 'xf8-pays');
  for (const r of rows) {
    const c = el('div', `xf8-pay ${r.ready ? 'ready' : ''}`, null, { 'data-key': r.key });
    const v = el('div', 'xf8-pay-vis'); v.appendChild(ringSvg(r.pct, 'mid', `${r.name}: ${r.pct === null ? 'no numbers' : r.pct + '%'} to the ${r.kind}`));
    const core = el('div', 'xf8-pay-core'); const big = el('b', 'xf8-pay-v'); decode(big, r.ready ? 'READY' : r.left === null ? DASH : usd(r.left)); core.appendChild(big);
    core.appendChild(el('span', 'xf8-hero-l', r.ready ? 'ask now' : r.kind)); v.appendChild(core); c.appendChild(v);
    const kv = el('dl', 'xf-kv');
    const add = (k, x) => { kv.appendChild(el('dt', '', k)); const dd = el('dd', ''); decode(dd, x); kv.appendChild(dd); };
    add('Request', r.ask === null ? DASH : usd(r.ask));
    add('Traded days needed', r.daysLeft === null ? DASH : String(r.daysLeft));
    add('Per minimum day', r.pace === null ? DASH : usd(r.pace));
    const side = el('div', 'xf8-pay-side'); side.appendChild(el('b', 'xf-sh-n', r.name)); side.appendChild(kv); if (r.eta) side.appendChild(el('p', 'xf-pay-eta', r.eta)); c.appendChild(side);
    g.appendChild(c);
  }
  b.appendChild(g);
  b.appendChild(el('p', 'xf-foot', '$ to the request: the Accounts wall (from Accounts). Sim-funded accounts start at $0; the 1st payout at MFFU\'s minimum, then the max request; only 5 sim payouts per account.'));
}

// ------------------------------------------------------------------------------------------------ data + mount
function demoBrief(t) {
  return { day: 'DEMO', built_at: new Date((t - 2 * 3600) * 1000).toISOString(), market: { last: 27376.75 }, data: {},
    bots: [{ id: 'lit', windows: [{ from: '02:00', to: '15:30' }], max_trades: 1,
      watch: [{ name: 'PDH', price: 27553.75 }, { name: 'PDL', price: 27236.5 }, { name: 'PWH', price: 27144 }, { name: 'PWL', price: 25027 }] }] };
}
async function getJSON(ctx, base, p) {
  try { if (ctx && ctx.feed && typeof ctx.feed.json === 'function') return await ctx.feed.json(p); } catch (_) { /* own GET */ }
  try { const r = await fetch(new URL(p, base).href, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (_) { return null; }
}
const CACHE = { p: null, at: 0 };
async function loadAll(ctx, base, demo) {
  const t = Date.now() / 1000;
  await accountsApi(ctx.accountsSrc).catch(() => null);
  if (!XA) return { acc: null, brief: await getJSON(ctx, base, 'brief.json'), trades: null, demo };
  if (demo) {     // the Accounts lane's own labelled EXAMPLE fixture (its helper scripts first, as its wall does)
    await XA.load(base, { lite: null, home: {}, biz: null, payday: null, forecast: null, ledger: null }).catch(() => null);
    const acc = XA.demoFeed(t);
    if (isObj(acc.lite)) acc.lite.pc = { ...(isObj(acc.lite.pc) ? acc.lite.pc : {}), remote: { handsoff: { week: 'DEMO', score: 90, lost: 10, n: 1, usd: -42, verdict: 'EXAMPLE: one manual stop this week',
      events: [{ when: 'Tue 10:12 ET', label: 'Bot stopped by hand', points: 10, note: '' }] } } };
    return { acc, brief: demoBrief(t), trades: null, demo: true };
  }
  if (isObj(ctx.src)) {      // a host (or the suite) that already holds the feed: { lite, home, biz, payday, forecast, ledger } + brief / trades
    const acc = await XA.load(base, ctx.src).catch(() => null);
    return { acc, brief: ctx.brief !== undefined ? ctx.brief : await getJSON(ctx, base, 'brief.json'), trades: ctx.trades !== undefined ? ctx.trades : await getJSON(ctx, base, '../trading/trades.json'), demo: false };
  }
  if (CACHE.p && Date.now() - CACHE.at < 20000) return CACHE.p;
  CACHE.at = Date.now();
  CACHE.p = (async () => {
    let lite; try { const N = window.NQ_FEED; lite = N && N.latest ? Promise.race([N.latest(), new Promise((r) => setTimeout(() => r(undefined), 9000))]) : undefined; } catch (_) { lite = undefined; }
    const [l0, brief, trades] = await Promise.all([lite, getJSON(ctx, base, 'brief.json'), getJSON(ctx, base, '../trading/trades.json')]);
    let acc = null; try { acc = await XA.load(base, l0 ? { lite: l0 } : undefined); } catch (_) { acc = null; }
    return { acc, brief, trades, demo: false };
  })();
  return CACHE.p;
}

const DRAW = { radar: drawRadar, payout: drawPayout, shield: drawShield, streak: drawStreak, next: drawNext, tonight: drawTonight, payouts: drawPayouts };
const TILE = { radar: drawRadarTile, shield: drawShieldTile };
const TILE_TITLE = { radar: ['Next sweep', 'LIT · RADAR'], shield: ['Risk shield', 'RISK · ROOM'] };
const TITLE = { next: ['What makes $ next', 'MONEY · NEXT ACTION'], tonight: ['Tonight: 2 new Rapids', 'SETUP · RAPID EOD 25K'], payouts: ['Payout countdowns', 'MONEY · FUNDED'], radar: ['Next setup radar', 'LIT · LIQUIDITY'], payout: ['Payout countdown', 'MONEY · NEXT PAY'], shield: ['Risk shield', 'RISK · ROOM LEFT'], streak: ['Discipline streak', 'YOU · HANDS-OFF'] };

export function mount(host, a, b) {
  let name = typeof a === 'string' ? a : 'all'; const ctx = isObj(a) ? a : isObj(b) ? b : {};
  const tile = /-tile$/.test(name) || !!ctx.compact; name = name.replace(/-tile$/, '');
  const base = ctx.base ? new URL(ctx.base, location.href).href : new URL('./', import.meta.url).href;
  const demo = !!ctx.demo || /[?&]demo=1\b/.test(location.search || '');
  const list = name === 'all' ? NAMES : name === 'v8' ? V8 : (NAMES.includes(name) || V8.includes(name)) && (!tile || TILE[name]) ? [name] : [];
  host.classList.add('xf-root');
  try { if (!document.querySelector('link[href*="x-features.css"]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./x-features.css?v=4', import.meta.url).href; document.head.appendChild(l); } } catch (_) { /* page links it */ }
  const P = {}; for (const n of list) { P[n] = panel(n, (tile ? TILE_TITLE : TITLE)[n][0], (tile ? TILE_TITLE : TITLE)[n][1], demo); if (tile) P[n].c.classList.add('xf-tile'); P[n].body.appendChild(el('p', 'xf-empty', 'Loading…')); host.appendChild(P[n].c); }
  let alive = true, timer = 0;
  const draw = async () => {
    if (!alive) return;
    let S = null; try { S = await loadAll(ctx, base, demo); } catch (_) { S = null; }
    if (!alive) return;
    const t = Date.now() / 1000, M = model(S || {}, t);
    for (const n of list) {
      try {
        const v = M[n];
        const t0 = performance.now();
        await new Promise((r) => requestAnimationFrame(r));     // one widget per frame: no long task
        (tile ? TILE[n] : DRAW[n])(P[n], v, !!(S && S.demo));
        if (P[n].k) P[n].k.refresh(); else { P[n].c.classList.remove('xf-scan'); void P[n].c.offsetWidth; P[n].c.classList.add('xf-scan'); }
        P[n].c.dataset.ms = String(Math.round(performance.now() - t0));
      } catch (e) { P[n].body.textContent = ''; P[n].body.appendChild(el('p', 'xf-empty', `${DASH} could not draw`)); }
    }
    host.dispatchEvent(new CustomEvent('xf:drawn', { bubbles: true, detail: { names: list } }));
  };
  draw();
  timer = setInterval(() => { if (document.visibilityState !== 'hidden') { CACHE.at = 0; draw(); } }, 60000);
  return { refresh: () => { CACHE.at = 0; return draw(); }, destroy: () => { alive = false; clearInterval(timer); for (const n of list) P[n].c.remove(); } };
}

if (typeof window !== 'undefined') { window.NQX = window.NQX || {}; window.NQX.features = { mount, model, names: NAMES.slice(), v8: V8.slice(), tonight, payouts, next, tiles: Object.keys(TILE), accountsApi, radar, payout, shield, streak }; }
