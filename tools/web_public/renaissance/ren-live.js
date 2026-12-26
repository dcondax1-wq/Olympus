/* RENAISSANCE live data (2026-12-08, owner: "go"). The new Olympus screens read the SAME published sources as every other app, never a copy:
 *   home.json + the PC's live report (pc_feed.js over ntfy, the rule truth.withPcFeed uses) -> bots, accounts, trades, 7-day clocks, price;
 *   money/truth.json (the four money buckets, never added together); business/decisions.json (open decisions); nq/news_week.json (the
 *   bot's high-impact calendar); the PC's signed NQ 5-minute bars (nq/nqbars.js, verified like the NQ chart).
 * model(raw, nowS) is pure (tests run it in node). load() fetches; fill() writes text only (textContent, never HTML from data).
 * Nothing is invented: a part with no data says "waiting for data"; old data says how old. window.REN = { model, load, fill, last }. */
import * as T from '../olympus/truth.js?v=r22';
import * as B from '../nq/nqbars.js?v=b4';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
export const WAIT = 'waiting for data';

/* $ with cents only when the amount has cents; sign '+' adds a plus to gains */
export function usd(x, sign) {
  const v = num(x); if (v == null) return '-';
  const a = Math.round(Math.abs(v) * 100) / 100, whole = Math.round(a) === a;
  const s = whole ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (v < 0 && a > 0 ? '−' : sign && v > 0 && a > 0 ? '+' : '') + '$' + s;
}
const usd0 = (x, sign) => usd(num(x) == null ? null : Math.round(x), sign);
const tone = (v) => (num(v) == null ? '' : v > 0.5 ? 'pos' : v < -0.5 ? 'neg' : '');

/** New York calendar parts of epoch seconds -> { day: 'YYYY-MM-DD', wd: 'Tue', md: 'Dec 8', hm: '9:41 AM' } */
export function et(t) {
  try {
    const p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: 'short', day: 'numeric', weekday: 'short', hour: 'numeric', minute: '2-digit' })
      .formatToParts(new Date(t * 1000)).forEach((x) => { p[x.type] = x.value; });
    const d = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(t * 1000));
    return { day: d, wd: p.weekday, md: `${p.month} ${p.day}`, hm: `${p.hour}:${p.minute} ${p.dayPeriod || ''}`.trim() };
  } catch (e) { return { day: '', wd: '', md: '', hm: '' }; }
}
const dayOf = (ymd) => { const [y, m, d] = String(ymd).split('-').map(Number); return Date.UTC(y, m - 1, d) / 1000 + 17 * 3600; };   // noon-ish ET
export function dayWords(ymd, nowS) {
  const today = et(nowS).day; if (!ymd) return '';
  if (ymd === today) return 'Today';
  const diff = Math.round((dayOf(ymd) - dayOf(today)) / 86400);
  if (diff === 1) return 'Tomorrow';
  const e = et(dayOf(ymd)); return diff > 1 && diff < 7 ? `${e.wd} ${e.md.split(' ')[1]}` : `${e.wd} ${e.md}`;
}
const hm12 = (hhmm) => { const m = /^(\d{1,2}):(\d{2})$/.exec(String(hhmm || '')); if (!m) return ''; let h = +m[1]; const ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12; return `${h}:${m[2]} ${ap}`; };
export function ago(sec) {
  const s = num(sec); if (s == null) return 'unknown';
  if (s < 90) return 'just now'; if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`; return `${Math.round(s / 86400)} d ago`;
}

const SIZE = (name) => (/\b50\s*K\b/i.test(name) ? { size: '50K', start: 50000, target: 3000 } : { size: '25K', start: 25000, target: 1500 });
const ATLAS_FIRST = 1350;   // MFFU's minimum first payout line on a 25K funded (CLAUDE.md, owner 2026-11-23)

/** every account the PC runs: Zlarior 50K + ATLAS funded from truth.js (the same rows NQ and Home show), the rest from the PC's fleet block */
function accountsOf(h, lite) {
  const A = T.accountsOf(h), out = [];
  const lit = A.lit, atlas = A.atlas;
  if (lit && lit.has) out.push({ id: 'lit', name: 'Zlarior 50K', bot: 'lit', kind: 'eval', balance: lit.balance, profit: lit.profit, toGo: lit.toTarget, goal: lit.target,
    goalWord: 'to pass', room: lit.room, today: lit.today });
  if (atlas && atlas.has) {
    const p = num(atlas.profit), left = p == null ? null : Math.max(0, ATLAS_FIRST - p);
    out.push({ id: 'atlas', name: 'ATLAS funded', bot: 'atlas', kind: 'funded', balance: p, profit: p, toGo: left, goal: ATLAS_FIRST, goalWord: 'to first payout', room: atlas.room, today: atlas.today });
  }
  for (const a of arr(obj(obj(lite).mf).a)) {
    if (!isObj(a) || /^(mffu50k_eval|atlas)$/.test(String(a.id))) continue;
    const eq = arr(a.eq), p = num(eq[eq.length - 1]);
    if (p == null) continue;                                    // a slot with no trading yet (not bought / not started) is not an account
    const z = SIZE(String(a.nm || '')), name = String(a.nm || a.id).slice(0, 32);
    out.push({ id: String(a.id), name, bot: /zlarior/i.test(name) ? 'lit' : '', kind: 'eval', balance: z.start + p, profit: p, toGo: Math.max(0, z.target - p), goal: z.target, goalWord: 'to pass', room: null, today: null });
  }
  return out;
}

/** the running entry pause {until, label, ka} of the PC post (pc_feed.js lays it in as lite.ep), or null */
export function pausedOf(lite, nowS) {
  const e = obj(obj(lite).ep), now = num(nowS) || Date.now() / 1000;
  return num(e.until) && now < e.until ? { until: e.until, label: String(e.label || ''), ka: e.ka === true ? true : e.ka === false ? false : null } : null;
}

/** OPS at a glance (night-d-intro 2026-12-10): bot running / bars fresh / armed, only from the PC's own live report (pc_feed lite: pc.running,
 *  pc_verdict.code, reporter.nt / market_open / problems, ar = per account [on, armed]). 'Bars fresh' = the PC's reporter raised no FEED STALE /
 *  NinjaTrader-closed flag (it checks the last 1-minute bar every run); nothing here is guessed: no report = 'no word'. */
export function ops(lite, pc, nowS) {
  const L = obj(lite), rep = obj(L.reporter), probs = arr(rep.problems).map(String), P = obj(L.pc), code = String(obj(L.pc_verdict).code || (pc && pc.code) || '');
  const now = num(nowS) || Date.now() / 1000, heard = pc && pc.heardT ? now - pc.heardT : null;
  if (!lite) return { has: false, level: 'wait', bot: null, bars: null, armed: null, age: heard, text: 'no PC report yet' };
  const down = (pc && pc.state === 'down') || probs.includes('bot_down') || probs.includes('bot_stopped') || P.running === false;
  const bot = down ? { ok: false, text: pc && pc.planned ? 'PC off (your choice)' : code === 'OFF' ? 'Bot off' : pc && pc.state === 'down' && !probs.includes('bot_down') && P.running !== false ? 'PC silent' : 'Bot down' } : { ok: true, text: 'Bot running' };
  let bars;
  if (probs.includes('nt_down') || rep.nt === false) bars = { lvl: 'bad', text: 'NinjaTrader closed' };
  else if (probs.includes('feed_stale') || code === 'FEED') bars = { lvl: 'bad', text: 'Bars stale' };
  else if (rep.market_open === false) bars = { lvl: 'idle', text: 'Market closed' };
  else if (rep.market_open === true || rep.nt === true) bars = { lvl: 'ok', text: 'Bars fresh' };
  else bars = { lvl: 'idle', text: 'Bars: no word' };
  const ar = Object.keys(obj(L.ar)).map((k) => L.ar[k]).filter(Array.isArray), on = ar.filter((a) => a[0]).length, armed = ar.filter((a) => a[0] && a[1]).length;
  let arm = !ar.length ? { n: null, of: null, text: 'Armed: no word' } : { n: armed, of: on, text: !on ? 'No account on' : armed === on ? `${armed} armed` : `${armed} of ${on} armed` };
  // day-1222-f-truth: the owner's entry pause (pc_feed.js entryPause -> lite.ep): every strategy off until its date, the keep-alive only
  const ep = pausedOf(lite, now);
  if (ep) arm = { ...arm, paused: ep.label, ka: ep.ka, text: `Paused until ${ep.label}` };
  const old = heard != null && heard > 20 * 60;
  const level = pc && pc.planned ? 'idle' : !bot.ok || bars.lvl === 'bad' ? 'bad' : old || (!ep && arm.n != null && arm.n < arm.of) ? 'warn' : 'ok';
  const parts = bot.ok ? [bot.text, bars.text, arm.text] : [bot.text];
  if (old) parts.push(`report ${ago(heard)}`);
  return { has: true, level, bot, bars, armed: arm, age: heard, text: parts.join(' · ') };
}

const WHY = { TARGET: 'target hit', STOP: 'stopped out', BE: 'break-even', TIME: 'time exit', EOD: 'flat by the close', FLAT: 'flat by the close', MANUAL: 'closed by hand', 'HAND CLOSE': 'closed by hand', KILL: 'kill switch', DLL: 'daily loss limit' };
function why(x) { const k = String(x || '').toUpperCase(); if (/moved by hand/i.test(String(x))) return 'stop moved by hand'; return WHY[k] || (k ? k.toLowerCase() : 'closed'); }

/* ------------------------------------------------------------------ MFFU's 7-day rule: the one sentence every screen leads with
   12-26 (the PC off on Mon Dec 28 read 'PC silent', the Planner said 4:00 PM, Jan 4 was missing): the bot trades the keep-alive 3:33 to 3:48 PM
   ET (engine/keepalive.py FULL_WINDOW), so it has to be on before 3:15 PM. Days are New York dates. */
const ON7 = 15 * 60 + 15, END7 = 15 * 60 + 48;
const HALF7 = /^2027-(01-18|02-15|03-26|05-31|06-18|07-05|09-06|11-2[56])$/;   // CME half days: the trade goes out earlier, so no time is said
const etMin = (t) => { const m = /^(\d+):(\d+) ([AP])/.exec(et(t).hm); return m ? (+m[1] % 12 + (m[3] === 'P' ? 12 : 0)) * 60 + +m[2] : 0; };
const acc7 = (n) => `${n} account${n === 1 ? '' : 's'}`, need7 = (n, may) => `${acc7(n)} ${may ? 'may need' : n === 1 ? 'needs' : 'need'} a trade`;
/** k7 (model().k7), nowS, pc (model().pc), armed (ops().armed) -> { t, s, now: a day that is today or tomorrow, bad: today and not safe yet, day } | null */
export function k7Card(k7, nowS, pc, armed) {
  if (!k7 || !k7.hard) return null;
  const today = et(nowS).day, min = etMin(nowS), gap = (d) => Math.round((dayOf(d) - dayOf(today)) / 86400), word = (d) => { const e = et(dayOf(d)); return `${e.wd} ${e.md}`; };
  const st = obj(pc).state, A = obj(armed), off = st !== 'flat' && st !== 'trade', unarmed = !off && num(A.n) != null && num(A.of) > 0 && A.n < A.of;
  const days = k7.days, actD = k7.act ? gap(k7.act) : null;
  if (k7.on && !off && !unarmed && (actD === 1 || (actD === 0 && min < END7))) return { t: `Keep the PC on: ${acc7(k7.actN)} trade${k7.actN === 1 ? 's' : ''} ${actD ? 'tomorrow' : 'today'}${HALF7.test(k7.act) ? '' : ' at 3:33 PM'}`, s: 'The bot does it by itself. Leave the PC and bot on until 4 PM ET.', now: true, bad: false, day: k7.act };
  /* the day he has to act for: the bot's own day when it comes first, else the first last day */
  const act = actD != null && k7.act < k7.hard && !(actD === 0 && min >= END7), x = act ? { date: k7.act, n: k7.actN, by: k7.actBy, if: '' } : days[0], d = gap(x.date), only = x.if ? `Only if ${x.if}. ` : '';
  if (d === 0 && min >= END7) {                                     // his last day, the trade time is over and nothing says they traded
    const y = days.find((o) => gap(o.date) === 1);
    return { t: `Check ${acc7(x.n)} in the MFFU app`, s: `${x.if ? `If ${x.if}, today was the last day to trade. No trade is reported.` : 'Today was the last day to trade and no trade is reported.'}${y ? ` ${y.n} more need one tomorrow${y.by ? `: bot on before ${y.by}` : ''}.` : ''}`, now: true, bad: true, day: x.date };
  }
  if (d > 1) return { t: `${need7(k7.due, !!x.if)} by ${word(k7.hard)}`, s: !k7.on ? 'Keep-alive is off.' : act ? `The bot trades them ${word(k7.act)}, 3:33 PM. Keep the PC on until then.` : `${only}Needs the bot on ${x.by ? 'before ' + x.by : 'that day'}.`, now: false, bad: false, day: x.date };
  const right = d === 0 && min >= ON7 && x.by;
  const what = !k7.on ? 'The keep-alive is switched off. Ask Claude.' : unarmed ? `No trade goes out like this. Ask Claude ${right ? 'right now: the trades stop at 3:48 PM ET' : x.by ? `before ${x.by}${d ? ' tomorrow' : ''}` : 'before that day'}.` : right ? 'Bot on right now: the trades stop at 3:48 PM ET.' : x.by ? `Bot on before ${x.by}${d ? ' tomorrow' : ''}.` : 'Bot on that day.';
  return { t: `${need7(x.n, !!x.if)} ${d ? 'tomorrow' : 'today'}`, s: `${only}${off ? 'The PC is off. ' : unarmed ? 'The bot is on, but not armed. ' : ''}${what}${act ? ` Last day: ${word(k7.hard)}.` : ''}`, now: true, bad: d === 0, day: x.date };
}

/** raw = { home, lite, money, dec, news, off, board, bars, feedOk }, nowS -> everything the screens show (off = pc_off.json: the planned PC-off days;
 *  board = board/board.json: the PC's last report; review = nq/week_review.json: the 7-day clocks a stopped bot's post leaves out;
 *  goals = business/goals.json: the plan's own 7-day dates) */
export function model(raw, nowS) {
  const R = obj(raw), lite = isObj(R.lite) ? R.lite : null, h = isObj(R.home) ? R.home : {};
  const now = num(nowS) || Date.now() / 1000;
  const out = { now, has: !!(lite || R.home) };
  out.src = { money: isObj(R.money) ? R.money : null, dec: isObj(R.dec) ? R.dec : null };   // the raw money truth + decisions (money.html, activity.html read them; never re-fetched)
  /* the PC: the newest verdict wins (the live report's when newer than the cloud copy) */
  const ages = T.agesOf(h, now), pc = obj(obj(h.live).pc), lp = obj(obj(lite).pc);
  const verdicts = [obj(obj(h.live).pc_verdict), obj(obj(lite).pc_verdict)].filter((v) => v.code);
  const v = verdicts.sort((a, b) => (num(b.t) || 0) - (num(a.t) || 0))[0] || {};
  const pcT = Math.max(num(lite && lite.t) || 0, num(ages.pc.t) || 0) || null;
  // 12-18: a cloud SILENT verdict's t is when the cloud checked, never a PC contact (Trading read 'PC report 2 min ago' with the PC off since
  // the night before); the published board copy (board/board.json, the PC's last report per account, src_t) is a real heard time
  const boardT = Math.max(0, ...arr(obj(R.board).accounts).map((a) => (obj(a).src === 'PC last report' ? num(obj(a).src_t) || 0 : 0)).filter((t) => t <= now + 600));
  const heardT = Math.max(pcT || 0, num(obj(obj(lite).reporter).t) || 0, v.code === 'SILENT' ? 0 : num(v.t) || 0, boardT || 0) || null;
  const position = lp.position != null ? lp.position : pc.position;
  const open = arr(obj(h.board).trades).filter((x) => x && x.open);
  let state = 'none', label = 'No PC report yet', sub = 'The PC has not reported';
  if (v.code === 'DOWN' || v.code === 'SILENT' || v.code === 'OFF' || (heardT && now - heardT > 2 * 3600)) {
    state = 'down'; label = v.code === 'DOWN' ? 'Bot down on the PC' : v.code === 'OFF' ? 'Bot off' : 'PC silent';
    sub = `${v.label ? v.label.toLowerCase().replace(/^\w/, (c) => c.toUpperCase()) : 'No word'}${heardT ? ' · last heard ' + ago(now - heardT) : ''}`;
  } else if (open.length || (position && position !== false)) { state = 'trade'; label = 'In a trade'; sub = 'Live on the PC'; }
  else if (pcT && pausedOf(lite, now)) { const ep = pausedOf(lite, now); state = 'flat'; label = `Paused until ${ep.label}`; sub = 'No new trades (your call)' + (ep.ka === true ? ' · keep-alive on' : ''); }
  else if (pcT) { state = 'flat'; label = 'Live · flat'; sub = String(lp.model_state || pc.model_state || 'Scanning for a setup'); }
  /* 12-19 (JARVIS said 'BOTS LIVE' and 'Bots are live and flat' with NinjaTrader closed): the bot server can run while NinjaTrader is shut;
     the PC's own reporter says so (nt false / nt_down), then no trade can happen: say it, never 'live' */
  const rep0 = obj(obj(lite).reporter), ntClosed = rep0.nt === false || arr(rep0.problems).map(String).includes('nt_down');
  const mktOpen = typeof rep0.market_open === 'boolean' ? rep0.market_open : null, offDay = arr(obj(R.off).days).map(String).includes(et(now).day);
  if (state === 'flat' && ntClosed) { label = 'NinjaTrader closed'; sub = mktOpen === false ? 'Market shut · no trades' : 'Bot server on · no trades until NinjaTrader is open'; }
  /* 12-18 (owner: tired of 'the PC hasn't reported'): a day he switched the PC off on purpose (pc_off.json, added only on his word) reads
     calm 'PC off (your choice)', never the red silent alarm. A DOWN / OFF report from the PC itself still wins: then the PC is on. */
  const planned = state === 'down' && v.code !== 'DOWN' && v.code !== 'OFF' && arr(obj(R.off).days).map(String).includes(et(now).day);
  if (planned) { label = 'PC off (your choice)'; sub = `Off today on purpose${heardT ? ' · last heard ' + ago(now - heardT) : ''}`; }
  out.pc = { state, label, sub, planned, code: v.code || '', reason: String(v.reason || ''), t: pcT, heardT, age: heardT ? now - heardT : null,
    price: num(obj(lite).price), modelState: String(lp.model_state || pc.model_state || ''),
    nt: rep0.nt === true ? true : ntClosed ? false : null, marketOpen: mktOpen, offDay };
  out.ops = ops(lite, out.pc, now);
  /* accounts */
  /* 12-25: a STOPPED bot (or the paper adapter) posts its paper twin's balance and room, never the account's (same test as renaissance/hqcore.js
     paperPost and tools/board.py): then the PC's last real report below speaks for Zlarior 50K and ATLAS */
  const paper = isObj(obj(lite).pc) && (lp.running === false || String(lp.adapter || '').toLowerCase() === 'paper');
  const lastRows = arr(obj(R.board).accounts).filter((b) => obj(b).src === 'PC last report' && num(b.balance) != null && num(b.src_t) != null && now - b.src_t <= 10 * 86400 && b.src_t <= now + 600);
  const lastRep = (id) => lastRows.some((b) => b.key === (id === 'lit' ? 'zlarior' : id));
  out.accounts = accountsOf(h, lite).filter((a) => !(paper && (a.id === 'lit' || a.id === 'atlas') && lastRep(a.id)));
  /* 12-18 (PC off for the weekend: Trading and Home read '-' while the MFFU page showed the numbers): no live numbers for Zlarior 50K /
     ATLAS = the PC's last report (board/board.json, the copy the MFFU page falls back on; written from the PC's own numbers), labelled
     src 'PC last report' + asOf, only when under 10 days old. Live numbers always win (a row already there is never replaced). */
  for (const b of arr(obj(R.board).accounts)) {
    const k = String(obj(b).key || ''), bal = num(obj(b).balance), srcT = num(obj(b).src_t), id = k === 'zlarior' ? 'lit' : k === 'atlas' ? 'atlas' : '';
    if (!id || obj(b).src !== 'PC last report' || bal == null || srcT == null || now - srcT > 10 * 86400 || srcT > now + 600 || out.accounts.some((a) => a.id === id)) continue;
    const lab = { src: 'PC last report', srcT, asOf: et(srcT).md }, room = num(b.room);
    if (id === 'lit') {
      const p = Math.round((bal - 50000) * 100) / 100, go = num(b.to_pass);
      out.accounts.splice(0, 0, { id, name: 'Zlarior 50K', bot: 'lit', kind: 'eval', balance: bal, profit: p, toGo: go != null ? go : Math.max(0, 3000 - p), goal: 3000, goalWord: 'to pass', room, today: null, ...lab });
    } else {
      const p = Math.round((bal - 25000) * 100) / 100;            // MFFU counts a sim-funded account from $0: the balance is the profit
      out.accounts.splice(out.accounts.findIndex((a) => a.id === 'lit') + 1, 0, { id, name: 'ATLAS funded', bot: 'atlas', kind: 'funded', balance: p, profit: p, toGo: Math.max(0, ATLAS_FIRST - p), goal: ATLAS_FIRST, goalWord: 'to first payout', room, today: null, ...lab });
    }
  }
  const tdy = out.accounts.map((a) => num(a.today)).filter((x) => x != null);
  const dayPnl = num(obj(lite).day_pnl) != null ? num(obj(lite).day_pnl) : tdy.length ? tdy.reduce((a, b) => a + b, 0) : null;
  out.today = { v: dayPnl, text: dayPnl == null ? '-' : usd(dayPnl, true), tone: tone(dayPnl) };
  /* NinjaTrader's own word per account (the PC's "nt" block, engine/nt_truth: [l4, id, p, u = open $, c, r = today's realized $, dt]):
     today's $ across EVERY account it reports, not only the bot's record (night-d-intro; the owner's 11-30 "$0 today while up $1,100") */
  /* same rules as nq/pnlcore.js: a report under 30 min old, a real account id (no paper/backtest), a row under 10 min old */
  const ntB = obj(obj(lite).nt), ntT = num(ntB.t);
  const ntRows = ntT != null && now - ntT <= 1800 ? arr(ntB.a).filter((r) => Array.isArray(r) && r[1] && !/blitz|acct_c|cloud|paper|backtest/i.test(String(r[1]))
    && num(r[5]) != null && (num(r[6]) || 0) <= 600) : [];
  out.nt = ntRows.length ? { today: ntRows.reduce((a, r) => a + num(r[5]), 0), open: ntRows.reduce((a, r) => a + (num(r[3]) || 0), 0), n: ntRows.length, t: ntT } : null;
  const lit = out.accounts.find((a) => a.id === 'lit'), atl = out.accounts.find((a) => a.id === 'atlas');
  out.lit = lit || null; out.atlas = atl || null;
  /* the two bots' own cards (Trading's two words, twowords.js, day-trading2w): what each waits for, trades today, its entry window, an open
     position, on / armed (the PC's "ar"). The live report's own card first (the site's cloud copy can carry an old 'waiting' line); with a
     live report but no card, LIT's line is the PC's model state from that same report, never an older copy. With the PC down or off its last
     'entry window open until ...' is old news (12-24: 'WINDOW OPEN' at 3:33 PM on a shut market): no window then. */
  const lb = obj(obj(lite).board), hb = obj(h.board), arB = obj(obj(lite).ar);
  const cardOf = (k) => {
    const c = isObj(lb[k]) ? lb[k] : lite ? {} : obj(hb[k]), w = obj(c.window), p = isObj(c.position) && Object.keys(c.position).length ? c.position : null;
    const ar = Array.isArray(arB[k]) ? arB[k] : null;
    return { has: Object.keys(c).length > 0, waiting: String(c.waiting || (k === 'lit' ? lp.model_state || obj(lite).model_state || (lite ? '' : pc.model_state) || '' : '')).slice(0, 240),
      tradesToday: num(c.trades_today), maxDay: num(c.max_day), window: isObj(c.window) && state !== 'down' ? { open: !!w.open, text: String(w.text || '').slice(0, 80) } : null,
      position: p ? { side: String(p.side || '').toLowerCase(), qty: num(p.qty), entryT: num(p.entry_t) } : null,
      on: ar ? !!ar[0] : c.off === true ? false : null, armed: ar ? !!(ar[0] && ar[1]) : null, paused: !!c.paused };
  };
  out.cards = { lit: cardOf('lit'), atlas: cardOf('atlas') };
  if (!out.cards.lit.position && position && position !== false) out.cards.lit.position = { side: '', qty: null, entryT: null };   // the PC's own flag (LIT's live loop)
  /* every real account's newest trades (the PC's ext "at" block: [entry_t, exit_t, dir, qty, entry, stop, target, kind, usd, r]); null = not in the report.
     Never summed for a day's $: the lists carry only some copied / combo trades (Dec 9: -$672 there, -$1,094 by the balances) */
  out.at = isObj(obj(lite).at) ? arr(lite.at.a).filter(isObj).map((a) => ({ id: String(a.id || ''), tr: arr(a.tr).filter(Array.isArray) })) : null;
  /* yesterday's $ (night-ydtruth: the PC's core "yd" = the morning brief's total, tools/morning_brief.yday_tiny): day = the previous CME trading
     date, from = the trading date the PC worked it out on, usd = whole $ over n accounts, src 'b' NinjaTrader's balance change / 'm' some from the
     trade list / 't' the trade list only; null = not in the report (an old PC: twowords.js shows '—') */
  const yd = obj(obj(lite).yd), DAY = /^\d{4}-\d{2}-\d{2}$/;
  out.yday = DAY.test(String(yd.d)) && num(yd.u) != null ? { day: String(yd.d), from: DAY.test(String(yd.f)) ? String(yd.f) : '', usd: num(yd.u), n: num(yd.n), src: String(yd.s || '') } : null;
  /* money: the four buckets, never added together */
  const M = obj(R.money), ok = (b) => obj(b).state === 'ok';
  out.money = { has: !!M.kind, paid: ok(M.realized) ? num(M.realized.total) : null, spent: ok(M.spent) ? num(M.spent.total) : null,
    net: ok(M.net) ? num(M.net.usd) : null, sim: ok(M.open) ? num(M.open.total) : null,
    drafts: { n: arr(obj(M.spent).drafts).length, total: num(obj(M.spent).draft_total) }, recurring: null,
    old: num(M.built) != null && now - M.built > (num(M.stale_after_h) || 36) * 3600, asof: num(M.built) };
  /* decisions */
  const items = arr(obj(R.dec).items).filter((i) => i && i.id && i.question && String(i.status || 'open') === 'open');
  out.decisions = { n: items.length, top: items.slice(0, 3).map((i) => ({ id: String(i.id), q: String(i.question) })) };
  /* trades, newest first */
  const names = { lit: 'Zlarior', atlas: 'ATLAS' };
  out.trades = arr(obj(h.board).trades).filter(isObj).slice().sort((a, b) => (num(b.exit_t) || num(b.entry_t) || 0) - (num(a.exit_t) || num(a.entry_t) || 0)).slice(0, 6).map((x) => {
    const t = num(x.exit_t) || num(x.entry_t), e = t ? et(t) : { wd: '', md: '' };
    return { t: t || null, who: names[x.acct] || String(x.acct || ''), bot: x.acct === 'lit' ? 'lit' : '', side: String(x.side || '').toLowerCase(), qty: num(x.qty), usd: num(x.usd), open: !!x.open,
      when: `${e.wd} ${e.md}`.trim(), how: x.open ? 'open now' : why(x.exit), tone: tone(x.usd) };
  });
  /* the week: the bot's high-impact calendar from today on + the 7-day clocks (the PC's k7 block) */
  const today = et(now).day, ev = [];
  for (const e of arr(obj(R.news).events)) {
    if (!isObj(e) || !e.date || e.date < today) continue;
    const d = dayOf(e.date); if (d - now > 8 * 86400) continue;
    ev.push({ date: e.date, time: String(e.time || ''), at: hm12(e.time), title: String(e.title || ''), kind: 'news', impact: String(e.impact || '') });
  }
  const K7ID = { mffu50k_eval: 'lit' }, have = new Set(out.accounts.map((a) => a.id));   // a slot that never traded (not bought) has no clock
  const BID = { zlarior: 'lit', atlas: 'atlas', rapid1: 'rapid', rapid2: 'rapid2', fresh25: 'b25k_2' };   // a stopped bot's post drops the other accounts: the last report still counts them
  for (const b of paper || !lite ? lastRows : []) if (BID[b.key]) have.add(BID[b.key]);
  const k7 = arr(obj(obj(lite).k7).a).filter((a) => isObj(a) && a.hard && a.hard >= today && have.has(K7ID[a.id] || String(a.id))).map((a) => ({ ...a, post: true }));
  /* 12-25 (Home said '1 account needs a trade by Monday' with 2 due): with no post at all (the PC off past 12 h) the clocks come from the week
     file (nq/week_review.json weeks[].clock, the source the Accounts page falls back on). A post's own row wins. */
  const nmKey = (s) => { const n = String(s || '').toLowerCase(); return /atlas/.test(n) ? 'atlas' : /rapid/.test(n) ? (/#\s*2|rapid\s*2/.test(n) ? 'rapid2' : 'rapid') : /25k/.test(n) ? 'b25k_2' : 'lit'; };
  const seen7 = new Set(k7.map((a) => nmKey(a.nm || a.id))), wk7 = arr(obj(R.review).weeks).find((w) => isObj(w) && arr(w.clock).length);
  for (const c of wk7 ? wk7.clock : []) {
    const k = isObj(c) ? nmKey(c.name) : ''; if (!k || seen7.has(k) || !/^\d{4}-\d{2}-\d{2}$/.test(String(c.hard)) || c.hard < today || String(c.last_fill || '') > today) continue;
    seen7.add(k); k7.push({ id: k, nm: String(c.name), hard: c.hard, act: '', on: c.on === true });
  }
  /* 12-26: the plan's own dates (business/goals.json week[].k7, tools/money/goals_build.py): the time the bot has to be on, the day it trades by
     itself, and "only if the trade before was missed". Once every clock we know has run out (the PC off since) the plan's next last day speaks. */
  const plan7 = arr(obj(R.goals).week).filter((w) => isObj(w) && isObj(w.k7) && /^\d{4}-\d{2}-\d{2}$/.test(String(w.date)) && w.date >= today && w.status !== 'done');
  const p7 = plan7.find((w) => !w.k7.act), src7 = k7.some((a) => a.post) ? 'post' : k7.length ? 'week' : 'plan';
  if (!k7.length && p7) for (const nm of arr(p7.k7.names)) k7.push({ id: nmKey(nm), nm: String(nm), hard: p7.date, act: '', on: true });
  if (k7.length) {
    const hard = k7.map((a) => String(a.hard)).sort()[0], pa = plan7.find((w) => w.k7.act && w.date < hard);
    if (pa) k7.forEach((a) => { if (!a.act) a.act = pa.date; });
    const by7 = (d) => { const w = plan7.find((o) => o.date === d); return w && w.k7.before ? String(w.k7.before) : HALF7.test(d) ? '' : '3:15 PM ET'; };
    const act = k7.map((a) => String(a.act || '')).filter(Boolean).sort()[0] || '';
    const due = k7.filter((a) => String(a.hard) <= hard).length;
    // day-1222-f-truth: the keep-alive acts 15:33 ET on a full day (engine/keepalive FULL_WINDOW), only on the accounts whose act day it is;
    // the first deadline counts only the accounts due that day (was: every account, e.g. '5 need a trade by Mon 28' with 3 due Tue 29)
    const actN = act ? k7.filter((a) => String(a.act || '') === act || (!a.act && String(a.hard) <= hard)).length : 0;
    const nm7 = (a) => (/^rapid ?#? ?2$/i.test(String(a.nm || '')) ? 'Rapid EOD 25K #2' : String(a.nm || ''));
    /* one entry per last day: { date, n, names, by: the bot has to be on before, if: it only counts when that happened (never for a clock the PC itself posted) } */
    const days = [...new Set(k7.map((a) => String(a.hard)))].sort().map((d) => { const l = k7.filter((a) => String(a.hard) === d), w = plan7.find((o) => o.date === d && !o.k7.act); return { date: d, n: l.length, names: l.map(nm7), by: by7(d), if: w && w.k7.if && !l.some((a) => a.post) ? String(w.k7.if) : '' }; });
    out.k7 = { n: k7.length, due, hard, act, actN, actBy: act ? by7(act) : '', on: k7.every((a) => a.on), names: k7.map(nm7), dueNames: days[0].names, src: src7, by: days[0].by, days };
    out.k7.card = k7Card(out.k7, now, out.pc, out.ops.armed);
    const at7 = (by) => { const m = /^(\d+):(\d+) PM/.exec(by); return m ? { time: `${+m[1] + 12}:${m[2]}`, end: '15:48', at: 'before ' + by.replace(/ ET$/, '') } : { time: '09:30', at: 'that day' }; };
    const on7 = (by) => `Bot on${by ? ' by ' + by.replace(/ ET$/, '') : ''}: `;
    if (act && act >= today) ev.push(state === 'down' || state === 'none' ? { date: act, ...at7(out.k7.actBy), title: `${on7(out.k7.actBy)}${acc7(actN)} trade${actN === 1 ? 's' : ''} at 3:33 PM`, kind: 'own' }
      : { date: act, time: '15:33', at: '3:33 PM', title: `7-day keep-alive: ${actN} account${actN === 1 ? '' : 's'} trade 1 micro if still quiet`, kind: 'own' });
    for (const x of days.slice(0, 2)) ev.push({ date: x.date, ...at7(x.by), title: `${on7(x.by)}${need7(x.n)}${x.if ? `, only if ${x.if}` : ''}`, kind: 'own' });
  } else out.k7 = null;
  out.events = ev.sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time)).slice(0, 8)
    .map((e) => { const w = dayWords(e.date, now); return { ...e, dayWord: w, dayLc: /^(Today|Tomorrow)$/.test(w) ? w.toLowerCase() : 'on ' + w, md: et(dayOf(e.date)).md, wd: et(dayOf(e.date)).wd }; });
  /* NQ bars (the PC's signed 5-minute candles) + the price line */
  const bars = arr(R.bars).filter((b) => Array.isArray(b) && b.length >= 5);
  const lastB = bars.length ? bars[bars.length - 1] : null;   // the newer of the PC's report price and the last live bar's close wins
  const barNewer = lastB && (out.pc.price == null || !out.pc.heardT || lastB[0] + 300 >= out.pc.heardT);
  out.nq = { bars, live: bars.length > 0, lastT: lastB ? lastB[0] : null, price: barNewer ? lastB[4] : out.pc.price };
  if (bars.length) {
    const lastDay = et(bars[bars.length - 1][0]).day, prev = bars.filter((b) => et(b[0]).day !== lastDay);
    out.nq.open = (bars.find((b) => et(b[0]).day === lastDay) || [])[1];
  }
  /* the one-line headline for the greeting */
  const nx = out.events.find((e) => e.kind === 'news');
  const c7 = state !== 'trade' && out.k7 && out.k7.card.now ? out.k7.card : null;       // a last day today or tomorrow speaks first
  out.headline = [
    c7 ? `${c7.t}. ${c7.s}` : planned ? 'PC off today (your choice): the bots are not trading.' : state === 'down' ? `${label}: ${v.code === 'DOWN' ? 'at the PC, double-click START_BOT.bat and type your phrase (Telegram /restart cannot reach a stopped server)' : 'check the PC'}.` : state === 'trade' ? 'A bot is in a trade right now.' : state === 'flat' ? (ntClosed ? (mktOpen === false ? 'NinjaTrader is closed (market shut): no trades.' : 'NinjaTrader is closed on the PC: the bots cannot trade until it is open.') : 'Bots are live and flat.') : 'Waiting for the PC.',
    nx ? `${nx.title.replace(/\s*\(.*\)$/, '').replace(/ \+ projections/, '')} ${nx.dayLc} at ${nx.at}.` : '',
  ].filter(Boolean).join(' ');
  return out;
}

/* ------------------------------------------------------------------ network (never throws; each part can be missing) */
const ROOT = new URL('../', import.meta.url).href;
async function getJSON(path, ms) {
  try {
    const c = new AbortController(), tm = setTimeout(() => c.abort(), ms || 8000);
    const r = await fetch(ROOT + path + (path.includes('?') ? '&' : '?') + 't=' + Math.floor(Date.now() / 60000), { cache: 'no-store', signal: c.signal });
    clearTimeout(tm); return r.ok ? await r.json() : null;
  } catch (e) { return null; }
}
let feedLib = null;
function pcFeed() {
  if (window.PC_FEED) return Promise.resolve(window.PC_FEED);
  if (!feedLib) feedLib = new Promise((res) => { const s = document.createElement('script'); s.src = ROOT + 'pc_feed.js?v=n16'; s.async = true; s.onload = () => res(window.PC_FEED || null); s.onerror = () => res(null); document.head.appendChild(s); });
  return feedLib;
}
async function liveBars(feed) {
  try {
    for (const u of B.feedUrls(feed)) {
      const r = await fetch(u, { cache: 'no-store' }); if (!r.ok) continue;
      const post = await B.parseVerified(await r.text(), feed, Date.now() / 1000);
      if (post) { const b = B.unpack(post); if (b.length) return b; }
    }
  } catch (e) { /* no bars: the chart says so */ }
  return [];
}
/** early(raw) (optional): called once the PC report is in, before the NQ bars (up to 7 s more), so a page can show its numbers at once */
export async function load(early) {
  const [home, feed, money, dec, news, off, board] = await Promise.all([getJSON('home.json', 12000), getJSON('status_feed.json'), getJSON('money/truth.json'), getJSON('business/decisions.json'), getJSON('nq/news_week.json'), getJSON('pc_off.json'), getJSON('board/board.json')]);
  let lite = null, h = home;
  const F = await pcFeed();
  if (F && typeof F.fetchLatest === 'function') {
    try { lite = await Promise.race([F.fetchLatest({ feedUrl: ROOT + 'status_feed.json' }), new Promise((r) => setTimeout(() => r(null), 6000))]); } catch (e) { lite = null; }
    if (lite && home && typeof F.overlayHome === 'function') { try { h = F.overlayHome(home, lite, Date.now() / 1000); } catch (e) { h = home; } }
  }
  // the week file (58 kB) only when the post carries no 7-day clocks
  const [review, goals] = await Promise.all([!arr(obj(obj(lite).k7).a).length ? getJSON('nq/week_review.json', 6000) : null, getJSON('business/goals.json', 6000)]);   // goals: the plan's own 7-day dates (9 kB)
  if (feed && typeof early === 'function') { try { early({ home: h, lite, money, dec, news, off, board, review, goals, bars: [] }); } catch (e) { /* the full fill below still runs */ } }
  const bars = feed ? await Promise.race([liveBars(feed), new Promise((r) => setTimeout(() => r([]), 7000))]) : [];
  return { home: h, lite, money, dec, news, off, board, review, goals, bars };
}

/* ------------------------------------------------------------------ the page: [data-live] text, [data-tone] classes, lists */
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
export function flat(m) {
  const M = m.money, lit = m.lit, atl = m.atlas, f = {};
  f['pc.label'] = m.pc.label; f['pc.sub'] = m.pc.sub; f['pc.heard'] = m.pc.heardT ? `PC ${ago(m.now - m.pc.heardT)}` : 'PC not heard';
  f['headline'] = m.headline; f['today'] = m.today.text;
  f['nq.price'] = m.nq.price != null ? m.nq.price.toLocaleString('en-US', { maximumFractionDigits: 2 }) : '-';
  f['money.net'] = M.net != null ? usd(M.net) : WAIT; f['money.paid'] = M.paid != null ? usd(M.paid) : WAIT; f['money.spent'] = M.spent != null ? usd(M.spent) : WAIT;
  f['money.sim'] = M.sim != null ? usd(M.sim, true) : WAIT; f['money.recurring'] = M.recurring != null ? usd(M.recurring) : 'none entered';
  f['money.drafts'] = M.drafts.n ? `${M.drafts.n} draft expense${M.drafts.n === 1 ? '' : 's'} to approve` : 'No expenses waiting';
  f['money.draftsBtn'] = M.drafts.n ? `Review ${usd(M.drafts.total)}` : 'Open ledger';
  f['atlas.toGo'] = atl && atl.toGo != null ? usd0(atl.toGo) : '-';
  f['atlas.bal'] = atl && atl.balance != null ? usd0(atl.balance) : '-';
  f['lit.toGo'] = lit && lit.toGo != null ? usd0(lit.toGo) : '-';
  f['lit.room'] = lit && lit.room != null ? usd0(lit.room) : '-';
  f['dec.n'] = m.decisions.n ? `${m.decisions.n} open` : 'none open';
  f['acct.n'] = `${m.accounts.length} account${m.accounts.length === 1 ? '' : 's'}`;
  return f;
}
export function fill(m) {
  const f = flat(m), d = document;
  d.querySelectorAll('[data-live]').forEach((e) => { const k = e.getAttribute('data-live'); if (k in f) e.textContent = f[k]; });
  const tones = { today: m.today.tone, 'money.net': tone(m.money.net), 'pc.state': m.pc.state };
  d.querySelectorAll('[data-tone]').forEach((e) => { const k = e.getAttribute('data-tone'), t = tones[k]; e.classList.remove('pos', 'neg', 'st-down', 'st-flat', 'st-trade', 'st-none'); if (k === 'pc.state') e.classList.add('st-' + t); else if (t) e.classList.add(t); });
  d.querySelectorAll('[data-meter="atlas"]').forEach((e) => { const a = m.atlas, p = a && a.profit != null ? Math.max(0, Math.min(100, Math.round(a.profit / a.goal * 100))) : 0; e.style.width = p + '%'; e.parentNode.setAttribute('aria-label', `ATLAS first payout progress ${p}%`); });
  const L = (id, rows, draw, empty) => { const box = d.getElementById(id); if (!box) return; box.textContent = ''; if (!rows.length) { box.appendChild(el('p', 'empty t-small muted', empty)); return; } rows.forEach((r) => box.appendChild(draw(r))); };
  const bot = () => (window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior';
  L('rnTrades', m.trades, (t) => {
    const tr = (d.getElementById('rnTrades') || {}).dataset; const row = tr && tr.row === 'tr';
    const r = el('div', row ? 'tr' : 'act'), s = el('div', 'stack'); s.style.gap = '2px';
    if (row) { const sd = el('span', 'side ' + (t.side === 'short' ? 'dn' : 'up'), t.side === 'short' ? '↓' : '↑'); sd.setAttribute('aria-hidden', 'true'); r.appendChild(sd); }
    s.appendChild(el('span', 't-body', `${t.bot === 'lit' ? bot() : t.who} · ${t.side}${t.qty ? ' ' + t.qty : ''}`));
    s.appendChild(el('span', row ? 't-cap muted' : 'when', `${t.when} · ${t.how}`)); r.appendChild(s); r.appendChild(el('span', 'amt tnum ' + t.tone, t.open ? 'open' : usd(t.usd, true))); return r;
  }, 'No trades in the PC report yet.');
  L('rnAccounts', m.accounts, (a) => {
    const r = el('div', 'acct'), top = el('div', 'top'), nm = el('div', 'stack'); nm.style.gap = '2px';
    nm.appendChild(el('span', 'nm', a.bot === 'lit' ? a.name.replace(/^Zlarior/, bot()) : a.name));
    nm.appendChild(el('span', 'ty', a.kind === 'funded' ? 'Sim-funded · MFFU counts from $0' : 'Eval'));
    top.appendChild(nm); top.appendChild(el('span', 'bal tnum', usd0(a.balance))); r.appendChild(top);
    const p = a.profit != null && a.goal ? Math.max(0, Math.min(100, Math.round(a.profit / a.goal * 100))) : 0;
    const bar = el('div', 'bar'); bar.setAttribute('aria-label', `${p}% of the ${a.kind === 'funded' ? 'first payout' : 'profit target'}`); const i = el('i'); i.style.width = p + '%'; bar.appendChild(i); r.appendChild(bar);
    const meta = el('div', 'meta'); meta.appendChild(el('span', '', a.toGo != null ? `${usd0(a.toGo)} ${a.goalWord}` : ''));
    meta.appendChild(el('span', '', a.room != null ? `${usd0(a.room)} drawdown room` : `${usd0(a.profit, true)} since start`)); r.appendChild(meta);
    return r;
  }, 'Accounts appear when the PC reports.');
  L('rnEvents', m.events, (e) => {
    const r = el('div', 'ev'), dt = el('div', 'dt'); dt.appendChild(el('span', '', e.wd)); dt.appendChild(el('b', '', e.md.split(' ')[1] || '')); r.appendChild(dt);
    const s = el('div', 'stack'); s.style.gap = '2px'; s.appendChild(el('span', 't-body', e.title)); s.appendChild(el('span', 't-cap muted', `${e.dayWord} · ${e.at}`)); r.appendChild(s);
    r.appendChild(el('span', 'imp' + (e.kind === 'own' ? ' own' : ''), e.kind === 'own' ? 'Yours' : 'High')); return r;
  }, 'No high-impact events in the next week.');
  L('rnPriorities', priorities(m), (p) => {
    const a = el('a', 'item'); a.href = p.href; a.appendChild(el('span', 'pdot' + (p.hot ? ' hot' : ''))); a.appendChild(el('span', 'grow', p.text)); a.appendChild(el('span', 'due', p.due)); return a;
  }, 'Nothing needs you right now.');
  L('rnBrief', brief(m), (b) => {
    const r = el('div', 'item'), s = el('div', 'stack'); s.style.gap = '2px'; s.appendChild(el('span', 't-body', b.t)); s.appendChild(el('span', 't-cap muted', b.s)); r.appendChild(el('span', 'bdot ' + (b.tone || ''))); r.appendChild(s); return r;
  }, WAIT);
  window.dispatchEvent(new CustomEvent('ren:data', { detail: m }));
}
/** what needs the owner today: the bot first when it is down (never on a planned PC-off day: pc_off.json, owner 12-18), then money drafts, then the open decisions */
export function priorities(m) {
  const P = [], c7 = m.k7 && m.k7.card && m.k7.card.now ? m.k7.card : null;
  if (c7) P.push({ text: `${c7.t}. ${c7.s}`, due: c7.day === et(m.now).day ? 'Today' : 'Tomorrow', hot: c7.bad, href: '../renaissance/mffu.html' });
  if (m.pc.state === 'down' && !m.pc.planned) P.push({ text: m.pc.code === 'DOWN' ? 'Restart the bot: at the PC, double-click START_BOT.bat, type your phrase' : 'Check the PC is on and the bot is running', due: 'Now', hot: true, href: '../nq/' });
  if (m.money.drafts.n) P.push({ text: `Confirm ${m.money.drafts.n} draft expense${m.money.drafts.n === 1 ? '' : 's'} (${usd(m.money.drafts.total)})`, due: 'Today', href: '../ledger/' });
  if (!c7 && m.k7 && m.k7.hard) { const n7 = m.k7.due || m.k7.n; P.push({ text: `7-day rule: ${n7} account${n7 === 1 ? '' : 's'} need${n7 === 1 ? 's' : ''} a trade by ${dayWords(m.k7.hard, m.now)}`, due: m.k7.on ? 'Keep-alive on' : 'Check', href: '../renaissance/mffu.html' }); }
  for (const d of m.decisions.top.slice(0, 2)) P.push({ text: d.q.length > 74 ? d.q.slice(0, 72).replace(/\s+\S*$/, '') + '…' : d.q, due: 'Decide', href: '../business/plan.html#decide' });
  return P.slice(0, 5);
}
export function brief(m) {
  const B2 = [];
  if (m.nq.price != null) B2.push({ t: `NQ ${m.nq.price.toLocaleString('en-US', { maximumFractionDigits: 2 })}`, s: m.nq.live ? `Live bars from your PC · last ${et(m.nq.lastT).hm} ET` : 'From the PC report', tone: 'info' });
  const nx = m.events.filter((e) => e.kind === 'news').slice(0, 2);
  if (nx.length) B2.push({ t: nx.map((e) => `${e.title.replace(/\s*\(.*\)$/, '')} ${e.dayLc} ${e.at}`).join(' · '), s: 'High-impact · the bots trade through these', tone: 'warn' });
  if (m.atlas && m.atlas.toGo != null) B2.push({ t: m.atlas.toGo > 0 ? `ATLAS is ${usd0(m.atlas.toGo)} from its first payout ($250 at $1,350).` : 'ATLAS can ask for its first payout now.', s: `Sim-funded balance ${usd0(m.atlas.balance)} · MFFU counts from $0`, tone: 'good' });
  if (m.lit && m.lit.toGo != null) B2.push({ t: `${(window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior'} 50K is ${usd0(m.lit.toGo)} from passing.`, s: `${usd0(m.lit.room)} drawdown room left`, tone: 'good' });
  return B2;
}

const REFRESH_MS = 60000;
export const last = { m: null, raw: null };
/* INSTANT TAB SWITCH (12-13 night, owner: "a lot of lag when I switch screens"): every tab used to wait for the network (home.json, the PC's
   ntfy post, money, decisions, news, NQ bars: up to 6-7 s on a phone) before it showed a number. The last good load is kept on this phone
   ('ren.raw.v1': sessionStorage, else localStorage for a cold launch; <= 30 min old) and a page draws from it at once: model() reads every age
   against the clock now, so nothing looks fresher than it is (the PC line says "heard 9 min ago"). The network load then redraws it. */
const SNAP_KEY = 'ren.raw.v1', SNAP_MAX_S = 30 * 60;
function stores() { const out = []; for (const n of ['sessionStorage', 'localStorage']) { try { const st = window[n]; if (st) out.push(st); } catch (e) { /* blocked */ } } return out; }
export function snapGet(nowS) {
  for (const st of stores()) {
    try { const j = JSON.parse(st.getItem(SNAP_KEY) || 'null'); if (j && j.raw && j.t && nowS - j.t >= 0 && nowS - j.t < SNAP_MAX_S) return j.raw; } catch (e) { /* bad copy: skip */ }
  }
  return null;
}
function snapPut(raw, nowS) {
  if (!raw || !(raw.home || raw.lite)) return;                        // only a load that got something real
  let s; try { s = JSON.stringify({ t: nowS, raw }); } catch (e) { return; }
  for (const st of stores()) { try { st.setItem(SNAP_KEY, s); } catch (e) { /* full or private: fine */ } }
}
let snapDrawn = false;
/* pages with <html data-ren-early> (the opener, Home) draw as soon as the PC report is in, then again with the NQ bars */
const EARLY = typeof document !== 'undefined' && document.documentElement && document.documentElement.hasAttribute('data-ren-early');
async function run() {
  if (!snapDrawn) {                                                   // the first run of this page: draw the kept copy before any network,
    snapDrawn = true;                                                 // once the page's own scripts listen ('ren:data' after DOMContentLoaded)
    const draw = () => { if (last.m) return; try { const snap = snapGet(Date.now() / 1000); if (snap) { const m = model(snap, Date.now() / 1000); if (!last.m) { last.m = m; last.raw = snap; fill(m); } } } catch (e) { /* no copy */ } };
    if (document.readyState === 'complete') setTimeout(draw, 0);
    else { addEventListener('DOMContentLoaded', () => setTimeout(draw, 0), { once: true }); setTimeout(draw, 1500); }
  }
  try {
    const raw = await load(EARLY ? (r) => { const m = model(r, Date.now() / 1000); last.m = m; last.raw = r; fill(m); } : null);
    const m = model(raw, Date.now() / 1000); last.m = m; last.raw = raw; fill(m);   // raw kept for JARVIS (jarvis/answers.js: armed, levels, Kalshi)
    snapPut(raw, Date.now() / 1000);
  } catch (e) { /* the page keeps its "waiting" text (or the kept copy) */ }
}
if (typeof window !== 'undefined' && typeof document !== 'undefined') {
  window.REN = { model, load, fill, last, usd, usd0, et, ago, ops, priorities, brief };
  run(); setInterval(() => { if (!document.hidden) run(); }, REFRESH_MS);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) run(); });
}
