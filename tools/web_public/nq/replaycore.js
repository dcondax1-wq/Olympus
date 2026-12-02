// NQ TRADE REPLAY core (day-replay 2026-12-02; owner: "think of every possible outcome for us trading with a bot ... lock in"). Pure ES module:
// no DOM, no network, no storage; node-tested (tests/test_nq_replay.py). The page (replaytrades.js) hands in:
//   rows  = livecore.trades(lite, bars): every real trade row the PC's feed carries (ext "at", board.trades, the chart post's open /
//           closed), one row per account per trade
//   bars  = [[t, o, h, l, c], ...] 5-minute bars (the chart posts of the last 12 h merged, else that day's replay/<day>.json)
// group(rows)        -> the signals (one bot entry copied on several accounts), newest first; BLITZ / hidden accounts never
// plan(sig, bars)    -> the bot's own outcome: the R most accounts got (a bot exit), else the bars walked from the entry to the
//                       first touch of the stop or the target (both in one bar = the stop: the careful read)
// results(sig, ...)  -> every account's $ (closed = its real $, open = marked to the playhead) + the "what if" line for each account
//                       that ended differently from the bot (e.g. 12-02: ATLAS funded stopped at breakeven by hand: -$680 vs the bot)
// Nothing is made up: a missing number stays missing ("not reported"), no bars = no chart (said plainly). Names only, never ids.

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
export const num = (v) => (v === null || v === undefined || v === '' || typeof v === 'boolean' || !Number.isFinite(+v) ? null : +v);
export const PT_USD = 2;                         // $ a point a contract: MNQ micros (livecore.PT_USD)
export const TF = 300;
export const HIDDEN = /blitz|^acctc$|^acct_c$/i;  // BLITZ is hidden from the owner (paper): never a row
export const GROUP_S = 300;                      // the copies of one signal on several accounts enter within 5 minutes
export const OFF_R = 0.5;                        // an account more than half an R away from the bot = "ended differently"
const BOT_EXITS = ['TARGET', 'STOP', 'TIME', 'EOD', 'CUT', 'TRAIL', 'KILL'];
const ORDER = ['50k', '25k2', 'rapid', 'atlas'];

/** the owner's names (CLAUDE.md: never an id): the 50K eval, the 25K #2 eval, the Rapid, the ATLAS funded */
export function nameOf(id) {
  const s = String(id || '').toLowerCase();
  if (s === 'mffu50k_eval' || s === 'lit' || s === 'zlarior') return { k: '50k', name: '50K eval' };
  if (s === 'b25k_2' || s === 'fresh25') return { k: '25k2', name: '25K #2 eval' };
  const r = /^rapid_?(\d?)$/.exec(s.replace(/^rapid25$/, 'rapid').replace(/^rapid1$/, 'rapid'));
  if (r) return { k: 'rapid' + (r[1] && r[1] !== '1' ? r[1] : ''), name: 'Rapid 25K' + (r[1] && r[1] !== '1' ? ` #${r[1]}` : '') };
  if (s === 'atlas' || s === 'acct_b') return { k: 'atlas', name: 'ATLAS funded' };
  return { k: 'other', name: 'Other account' };
}
const rank = (k) => { const i = ORDER.includes(k) ? ORDER.indexOf(k) : ORDER.indexOf(k.replace(/\d+$/, '')); return i < 0 ? 9 : i; };

export function usd(v, sign) {
  const n = num(v); if (n === null) return '-';
  const a = Math.round(Math.abs(n)); if (a === 0) return '$0';
  return `${n < 0 ? '-' : sign ? '+' : ''}$${a.toLocaleString('en-US')}`;
}
export const rTxt = (v) => { const n = num(v); if (n === null) return ''; const k = Math.round(n * 10) / 10; return `${k > 0 ? '+' : k < 0 ? '-' : ''}${Math.abs(k).toFixed(1)}R`; };
export function et(t) {
  const v = num(t); if (v === null) return null;
  try {
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', weekday: 'short' })
      .formatToParts(new Date(v * 1000)).map((x) => [x.type, x.value]));
    return { day: `${p.year}-${p.month}-${p.day}`, hm: `${p.hour}:${p.minute}`, wd: p.weekday, md: `${+p.month}/${+p.day}` };
  } catch (e) { return null; }
}
/** the CME trading day of a time (17:00 ET rolls to the next day): the replay day file's name */
export const cmeDay = (t) => { const v = num(t); const p = et(v === null ? null : v + 7 * 3600); return p ? p.day : ''; };
const mode = (xs) => { const c = new Map(); for (const x of xs) c.set(x, (c.get(x) || 0) + 1); let best = null, n = 0; for (const [k, v] of c) if (v > n) { best = k; n = v; } return best; };

/** one signal = one bot entry and its copies: same side, entries within GROUP_S. Newest first. */
export function group(rows) {
  const keep = arr(rows).filter((r) => isObj(r) && num(r.t) !== null && num(r.entry) !== null && !HIDDEN.test(String(r.acct || '')))
    .sort((a, b) => a.t - b.t);
  const out = [];
  for (const r of keep) {
    const nm = nameOf(r.acct);
    let g = out.find((x) => x.dir === r.dir && Math.abs(x.t - r.t) <= GROUP_S);
    if (!g) { g = { t: r.t, dir: r.dir === -1 ? -1 : 1, accts: [] }; out.push(g); }
    if (g.accts.some((a) => a.k === nm.k)) continue;     // one row an account (livecore already merged its sources)
    g.accts.push({ k: nm.k, name: nm.name, qty: num(r.qty), entry: num(r.entry), stop: num(r.stop), target: num(r.target), t: num(r.t), xt: num(r.xt),
      exit: num(r.exit), usd: num(r.usd), r: num(r.r), why: String(r.why || '').toUpperCase(), open: !!r.open && num(r.xt) === null, member: r.member || '', be: !!r.be });
  }
  for (const g of out) {
    g.accts.sort((a, b) => rank(a.k) - rank(b.k));
    g.entry = mode(g.accts.map((a) => a.entry).filter((v) => v !== null));
    // the bot's stop / target: the ones most accounts carry (a stop moved by hand on one account does not move the plan)
    g.stop = mode(g.accts.map((a) => a.stop).filter((v) => v !== null && v !== g.entry));
    g.target = mode(g.accts.map((a) => a.target).filter((v) => v !== null));
    g.member = (g.accts.find((a) => a.member) || {}).member || '';
    const tag = String((keep.find((r) => r.bot && r.dir === g.dir && Math.abs(r.t - g.t) <= GROUP_S) || {}).bot || '');
    g.bot = g.member || /atlas/i.test(tag) ? 'ATLAS' : /lit|zlarior/i.test(tag) ? 'Zlarior' : '';
    g.open = g.accts.some((a) => a.open);
    g.xt = g.open ? null : Math.max(...g.accts.map((a) => a.xt || 0)) || null;
    g.day = cmeDay(g.t);
    g.id = String(Math.round(g.t));
    g.total = g.accts.reduce((s, a) => s + (a.usd || 0), 0);
    g.side = g.dir === 1 ? 'long' : 'short';
  }
  return out.sort((a, b) => b.t - a.t);
}

/** $ one R is on this account: its micros x the bot's stop distance x $2 (the plan's stop, not a stop moved by hand) */
export function riskUsd(a, sig) {
  const q = num(a.qty), e = num(a.entry) ?? num(sig.entry), s = num(sig.stop) ?? num(a.stop);
  if (q === null || e === null || s === null || e === s) return null;
  return Math.abs(e - s) * q * PT_USD;
}
/** an account's R: its own when reported, else its $ over its risk */
export function rOf(a, sig) {
  if (num(a.r) !== null) return num(a.r);
  const k = riskUsd(a, sig); return k && num(a.usd) !== null ? num(a.usd) / k : null;
}

/** the bars from the entry on: the first touch of the stop or the target (both in one bar = the stop) */
export function walk(sig, bars) {
  const B = arr(bars), e = num(sig.entry), s = num(sig.stop), tg = num(sig.target), d = sig.dir;
  if (e === null || s === null || !B.length) return null;
  const risk = Math.abs(e - s); if (!risk) return null;
  for (const b of B) {
    if (b[0] + TF <= sig.t) continue;                  // before the entry
    if (b[0] < sig.t && b[0] + TF > sig.t && b !== B[B.length - 1]) continue;   // the entry's own bar: which came first inside it is unknown
    const hitS = d === 1 ? b[3] <= s : b[2] >= s, hitT = tg !== null && (d === 1 ? b[2] >= tg : b[3] <= tg);
    if (hitS) return { t: b[0] + TF, px: s, why: 'STOP', r: -1 };
    if (hitT) return { t: b[0] + TF, px: tg, why: 'TARGET', r: Math.abs(tg - e) / risk };
  }
  const last = B[B.length - 1];
  if (last[0] + TF <= sig.t) return null;
  return { t: last[0] + TF, px: last[4], why: 'OPEN', r: (last[4] - e) * d / risk, open: true };
}

/** the bot's own outcome for this signal: {r, why, src: 'accounts' | 'bars' | null} */
export function plan(sig, bars) {
  const closed = sig.accts.filter((a) => !a.open).map((a) => ({ a, r: rOf(a, sig) })).filter((x) => x.r !== null);
  const botX = closed.filter((x) => BOT_EXITS.includes(x.a.why));
  const pick = (pool) => {
    const half = mode(pool.map((x) => Math.round(x.r * 2) / 2)), same = pool.filter((x) => Math.round(x.r * 2) / 2 === half);
    return { r: same.reduce((s, x) => s + x.r, 0) / same.length, why: same[0].a.why || '', src: 'accounts', n: same.length };
  };
  if (botX.length) return pick(botX);                                  // an account the bot itself closed (target, stop, time ...)
  if (closed.length >= 2) {                                            // no exit reason: the R most accounts got, when most agree
    const P = pick(closed); if (P.n * 2 > closed.length) return P;
  }
  const w = walk(sig, bars);
  if (w && !w.open) return { r: w.r, why: w.why, src: 'bars', t: w.t, px: w.px };
  return { r: null, why: '', src: null };
}

const WHY = { TARGET: 'target', STOP: 'stop', BE: 'breakeven', TIME: 'time exit', EOD: 'end of day', TRAIL: 'trail', CUT: '15-min cut', KILL: 'kill switch', HAND: 'closed by hand', MANUAL: 'closed by hand', FLAT: 'flattened' };
export const whyTxt = (w) => WHY[String(w || '').toUpperCase()] || (w ? String(w).toLowerCase().slice(0, 16) : 'closed');

/** every account's line at the playhead time pt (null = the end) + the what-if lines */
export function results(sig, bars, pt) {
  const P = plan(sig, bars), B = arr(bars), at = num(pt);
  const px = (() => {                                 // the price at the playhead: the close of the last bar that ended by then
    if (at === null || !B.length) return null;
    let c = null; for (const b of B) { if (b[0] + TF <= at) c = b[4]; else if (b[0] <= at) { c = b[4]; break; } else break; } return c;
  })();
  const rows = sig.accts.map((a) => {
    const done = !a.open && (at === null || a.xt === null || a.xt <= at), started = at === null || at >= a.t;
    const k = riskUsd(a, sig);
    let v = null, live = false;
    if (done) v = num(a.usd);
    else if (started && px !== null && a.qty !== null) { v = (px - (a.entry ?? sig.entry)) * sig.dir * a.qty * PT_USD; live = true; }
    else if (!started) v = 0;
    const r = done ? rOf(a, sig) : v !== null && k ? v / k : null;
    const botUsd = P.r !== null && k ? P.r * k : null;
    const final = num(a.usd), myR = rOf(a, sig);
    const diff = !a.open && final !== null && botUsd !== null && myR !== null && Math.abs(myR - P.r) >= OFF_R ? final - botUsd : null;
    return { k: a.k, name: a.name, qty: a.qty, usd: v, r, live, done, open: a.open, why: a.why, xt: a.xt, botUsd, diff, risk: k };
  });
  const what = rows.filter((x) => x.diff !== null && (at === null || x.done)).map((x) => ({
    k: x.k, name: x.name, diff: x.diff, botUsd: x.botUsd,
    text: `${x.name}: ${usd(num(sig.accts.find((a) => a.k === x.k).usd), true)} (${whyTxt(x.why)}). The bot's plan: about ${usd(x.botUsd, true)} (${rTxt(P.r)}). ${x.diff < 0 ? 'Left on the table' : 'Saved vs the bot'}: ${usd(x.diff, true)}.`,
  }));
  const total = rows.reduce((s, x) => s + (x.usd || 0), 0);
  const botTotal = rows.every((x) => x.botUsd !== null) ? rows.reduce((s, x) => s + x.botUsd, 0) : null;
  return { plan: P, px, rows, what, total, botTotal, missed: what.reduce((s, x) => s + x.diff, 0) };
}

/** the bars to animate: a few before the entry to a few after the last exit (or the newest bar while open), [] when none cover it */
export function frame(sig, bars, before = 12, after = 6) {
  const B = arr(bars).filter((b) => Array.isArray(b) && b.length >= 5 && b.every((v) => num(v) !== null)).sort((a, b) => a[0] - b[0]);
  if (!B.length) return { bars: [], a: 0 };
  const i0 = B.findIndex((b) => b[0] + TF > sig.t);
  if (i0 < 0) return { bars: [], a: 0 };
  if (B[i0][0] - sig.t > 2 * 3600) return { bars: [], a: 0 };   // the bars start hours after the entry: not this trade's
  const endT = sig.xt || (walk(sig, B) || {}).t || B[B.length - 1][0] + TF;
  let i1 = B.findIndex((b) => b[0] + TF >= endT); if (i1 < 0) i1 = B.length - 1;
  const a = Math.max(0, i0 - before), z = Math.min(B.length - 1, i1 + after);
  return { bars: B.slice(a, z + 1), entryI: i0 - a, exitI: i1 - a };
}

/** merge bar lists (newer source wins a duplicate time), oldest first */
export function mergeBars(...lists) {
  const m = new Map();
  for (const L of lists) for (const b of arr(L)) if (Array.isArray(b) && b.length >= 5 && num(b[0]) !== null) m.set(Math.round(b[0]), b.slice(0, 5).map(Number));
  return [...m.entries()].sort((a, b) => a[0] - b[0]).map((x) => x[1]);
}

/** the trade's title: "Tue 12/2 02:30 ET · ATLAS MACD long" */
export function title(sig) {
  const p = et(sig.t), who = sig.bot === 'ATLAS' ? `ATLAS${sig.member ? ' ' + sig.member : ''}` : sig.bot || 'Bot';
  return `${p ? `${p.wd} ${p.md} ${p.hm} ET` : ''} · ${who} ${sig.side}`;
}
