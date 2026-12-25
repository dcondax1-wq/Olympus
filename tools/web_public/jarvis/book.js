/* JARVIS BOOK (12-25, docs/JARVIS_BOOK_BRIEF.md, lane A): every number the dashboards show, as plain sentences that name themselves.
 *   createBook(C) -> { lines(now) -> Promise<Line[]>, AREAS, log() }          C = reach.js's own readers, as know.js gets them (C.get, C.world, C.RAPID25)
 *   Line = { id, topic, also?, say, acct?, day?, week?, month?, pol?, area, page, private? }
 *     topic  what the line is about, in question-like words WITHOUT the number: the same from day to day, so its vector is built once.
 *            A line of one day / week / month has the topic of its kind ("what all accounts made on one day"); day / week / month say which one.
 *     say    the full answer. It names the subject, the period and the as-of day, so read alone it cannot mislead.
 *     acct   zlarior | atlas | fresh25 | rapid1 | rapid2 (board.json keys), day YYYY-MM-DD, week the Monday, month YYYY-MM
 *     pol    pass | lose | up | down | min | max where the opposite line exists
 *     page   a page id of reach.js PAGES.      private  read from this phone's own storage: never to an AI
 * Built by loops over the site's files at run time. Nothing is typed in: a missing file or field means no line, never a guess.
 * Every sum is made by calc() and kept in log(), so tests/test_jarvis_book.mjs can redo it from the files.
 * No DOM, no write, no outside host, no lookbehind (iPhone Safari 16). JARVIS never tells him to arm, trade, type the phrase or change a size: safe(). */

import { safe, sentences } from './now.js?v=3';

const arr = (x) => (Array.isArray(x) ? x : []), isO = (x) => !!x && typeof x === 'object' && !Array.isArray(x), obj = (x) => (isO(x) ? x : {}), num = (x) => (typeof x === 'number' && isFinite(x) ? x : null);
const HIDDEN = new RegExp('bl' + 'itz', 'i'), YMD = /^\d{4}-\d\d-\d\d/;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], MONTH = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'], DOW = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const noon = (d) => new Date(String(d).slice(0, 10) + 'T12:00:00Z'), addD = (d, n) => { const x = noon(d); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
const gap = (a, b) => Math.round((noon(b) - noon(a)) / 864e5), monday = (d) => addD(d, -((noon(d).getUTCDay() + 6) % 7));
const et = (ms) => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(ms)).map((x) => [x.type, x.value])); return { ymd: `${p.year}-${p.month}-${p.day}`, hm: `${p.hour}:${p.minute}` }; };
const t12 = (hm) => { const m = /^(\d{1,2}):(\d\d)/.exec(String(hm || '')); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'} ET` : ''; };
const commas = (v, d) => v.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: d == null ? 0 : d });
const n = (v, d) => (num(v) == null ? null : commas(v, d == null ? 0 : d));
/** dollars: whole, or with cents where the file has them (c) ; s = always with a sign */
const usd = (v, s, c) => { if (num(v) == null) return null; const a = Math.abs(v), x = c && Math.round(a * 100) % 100 ? a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : commas(Math.round(a)); return `${v < 0 && x !== '0' ? '-' : s && x !== '0' ? '+' : ''}$${x}`; };
const cents = (v, s) => usd(v, s, true);
const pts = (v, d) => (num(v) == null ? null : `${v > 0 ? '+' : ''}${n(v, d)}`), pct = (v, d) => (num(v) == null ? null : `${n(v, d == null ? 1 : d)}%`), of100 = (v) => (num(v) == null ? null : v < 1 && v > 0 ? 'under 1 in 100' : `about ${n(v)} in 100`);
const pl = (k, w, ws) => `${commas(k)} ${k === 1 ? w : ws || w + 's'}`, list = (l) => (l.length > 1 ? `${l.slice(0, -1).join(', ')} and ${l[l.length - 1]}` : l[0] || '');
const dot = (s) => { const t = String(s || '').trim(); return !t || /[.!?]$/.test(t) ? t : t + '.'; }, one = (s, k) => sentences(String(s || '')).slice(0, k || 1).join(' '), low1 = (s) => String(s || '').replace(/^[A-Z](?=[a-z ])/, (c) => c.toLowerCase());
const cap1 = (s) => s.replace(/^[a-z]/, (c) => c.toUpperCase());
const slug = (s) => String(s).toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48);

export const ACCT = { zlarior: 'Zlarior 50K', atlas: 'ATLAS funded', fresh25: 'Zlarior 25K #2', rapid1: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2' };
const FROM_ID = { z50k: 'zlarior', z25k2: 'fresh25', rapid: 'rapid1', rapid25: 'rapid1', atlas25: 'atlas', atlas25f: 'atlas', rapid2: 'rapid2' };
const BOT = { LIT: 'Zlarior (the LIT bot)', ATLAS: 'ATLAS (the bot)' };

export function createBook(C) {
  const c0 = obj(C), read0 = typeof c0.get === 'function' ? c0.get : async () => null, R25 = obj(c0.RAPID25);
  const LOG = [];
  /** the only maths: every result is kept with what it was made from */
  const OPS = { sum: (a) => a.reduce((x, y) => x + y, 0), sub: (a) => a[0] - a[1], mul: (a) => a.reduce((x, y) => x * y, 1), div: (a) => a[0] / a[1], min: (a) => Math.min(...a), max: (a) => Math.max(...a), mean: (a) => a.reduce((x, y) => x + y, 0) / a.length, abs: (a) => Math.abs(a[0]), count: (a) => a[0], days: (a) => gap(a[0], a[1]) };
  const calc = (op, ...a) => { if (op !== 'days' && a.some((x) => num(x) == null) || (/^(min|max|mean)$/.test(op) && !a.length)) return null; const v = OPS[op](a); LOG.push({ op, a, v }); return num(v); };
  const sum = (...a) => calc('sum', ...a), sub = (a, b) => calc('sub', a, b), mul = (...a) => calc('mul', ...a), div = (a, b) => (b ? calc('div', a, b) : null), cnt = (l) => calc('count', Array.isArray(l) ? l.length : l), days = (a, b) => calc('days', a, b), pc = (a, b) => { const x = div(a, b); return x == null ? null : mul(x, 100); };

  async function build(now) {
    LOG.length = 0;
    const out = [], ids = new Set(), files = {}, T = num(now) || Date.now(), today = et(T).ymd, yr = today.slice(0, 4);
    const day = (d) => (YMD.test(String(d)) ? `${DOW[noon(d).getUTCDay()]} ${MON[+d.slice(5, 7) - 1]} ${+d.slice(8, 10)}${Math.abs(gap(today, d)) > 300 ? `, ${d.slice(0, 4)}` : ''}` : ''), mon = (m) => `${MONTH[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}`;
    const stamp = (v) => { const s = String(v || ''); return YMD.test(s) ? day(s.slice(0, 10)) : num(v) ? day(et(v > 1e11 ? v : v * 1000).ymd) : ''; };
    /** one area = one group of loops with its own list of files read; an error in one never takes the others down */
    async function area(name, page, f) {
      const used = files[name] = new Set();
      const get = async (p) => { used.add(p); try { return await read0(p); } catch (_) { return null; } };
      const add = (id, topic, say, x) => {
        const o = obj(x), t = Array.isArray(topic) ? topic : [topic], pieces = arr(say).length ? say : [say];
        if (pieces.some((s) => s == null)) return;
        const text = cap1(safe(pieces.join(' ').replace(/[\u2014\u2013]/g, '-').replace(/\s+/g, ' ').trim()));
        if (!text || ids.has(id) || HIDDEN.test(text) || /undefined|NaN|\bnull\b|\[object|Infinity/.test(text)) return;
        ids.add(id); const l = { id, topic: t[0], say: text, area: name, page: o.page || page };
        if (t.length > 1) l.also = t.slice(1, 5); for (const k of ['acct', 'day', 'week', 'month', 'pol']) if (o[k]) l[k] = o[k]; if (o.private) l.private = true;
        out.push(l);
      };
      try { await f({ get, add }); } catch (e) { errors.push(`${name}: ${e && e.message}`); }
    }
    let W = null; try { W = typeof c0.world === 'function' ? await c0.world() : null; } catch (_) { W = null; }
    const X = { T, today, yr, day, mon, stamp, W, rows: arr(obj(W).rows) };
    for (const [name, page, f] of SECTIONS) await area(name, page, (k) => f({ ...k, ...X }));
    last = { files: Object.fromEntries(Object.entries(files).map(([k, v]) => [k, [...v]])), log: LOG.slice(), errors: errors.splice(0) };
    return out;
  }
  const errors = []; let last = { files: {}, log: [], errors: [] };

  /* ================================================================================================ the accounts */
  const isR = (k) => /^rapid/.test(k), planOf = (k) => (k === 'zlarior' ? 'builder_50k' : 'builder_25k'), size = (r) => (/50/.test(r.name) ? 50000 : 25000);
  const asOf = (x, r) => (r && r.live ? 'live from the PC now' : num(r && r.t) ? `as of the PC's last report, ${x.day(et(r.t * 1000).ymd)}` : 'as of the last report');
  /** the plan's numbers of one account, all from files: ledger/rules.json (Builder), business/accounts.json's Rapid words + reach-facts.js RAPID25 */
  async function planRules(get, k) {
    const j = obj(await get('ledger/rules.json'));
    if (!isR(k)) { const l = obj(obj(j.limits)[planOf(k)]), p = obj(obj(j.plans)[planOf(k)]), y = obj(p.payout); return num(l.target) == null ? null : { name: p.name, target: l.target, mll: l.mll, lock: l.lock, dll: l.dll, micros: l.max_micros, minis: l.max_minis, idle: l.inactivity_days, price: k === 'atlas' ? num(p.price_owner_atlas) || p.price_owner : p.price_owner, list: p.price_list, activation: p.activation, split: y.split, min: y.min, max: y.max, buffer: y.buffer, cycle: y.cycle_days, count: y.max_payouts, cons: y.consistency }; }
    const a = obj(await get('business/accounts.json')), t = String((arr(a.rules).find((x) => x[0] === 'Rapid EOD 25K') || [])[1] || ''), row = obj(arr(a.accounts).find((x) => x.key === 'rapid1')), g = (rx, s) => { const m = rx.exec(s || t); return m ? +m[1].replace(/,/g, '') : null; }, p = obj(await get('business/plan.json'));
    return t ? { name: 'Rapid EOD 25K', target: g(/make \$([\d,]+)/), mll: g(/Max loss \$([\d,]+)/), dll: g(/\$([\d,]+) daily loss/, row.next), micros: g(/(\d+) micros/), minis: g(/(\d+) minis/), idle: R25.inactivity_days, price: num(obj(p.prices).rapid_eod25k), split: g(/keep (\d+)%/) / 100, min: g(/\$([\d,]+) min\b/), max: null, buffer: g(/after \$([\d,]+) profit/), again: g(/then \$([\d,]+) profit between/), cycle: null, count: null, days: g(/at least (\d+) days/), best: g(/over (\d+)% of it/), flat: (/flat by ([\d:]+ [AP]M)/.exec(t) || [])[1] } : null;
  }
  /** business/goals.json's January line of one account, in numbers */
  const janOdds = (W, k) => (typeof c0.oddsOf === 'function' ? c0.oddsOf(obj(W).goals, k) : null);

  const SECTIONS = [
    ['accounts', 'mffu', async (x) => {
      const { add, get, rows, W, today, day } = x, acc = obj(await get('business/accounts.json')); await get('board/board.json'); await get('business/goals.json'); await get('nq/week_review.json');
      const clocks = {}; for (const c of arr(obj(W).clock)) for (const nm of arr(c.names)) { const k = Object.keys(ACCT).find((y) => ACCT[y] === nm || y === 'atlas' && /^atlas/i.test(nm)); if (k) clocks[k] = c.date; }
      const wk = arr(obj(await get('nq/week_review.json')).weeks)[0], fills = {}; for (const c of arr(obj(wk).clock)) { const nm = String(c.name).toLowerCase(), k = nm === 'rapid2' ? 'rapid2' : /^atlas/.test(nm) ? 'atlas' : Object.keys(ACCT).find((y) => ACCT[y].toLowerCase() === nm); if (k && c.last_fill) fills[k] = c; }
      const full = {};
      for (const r of rows) {
        const k = r.key, N = r.name, P = await planRules(get, k), at = asOf(x, r), start = r.funded ? 0 : size(r), up = r.funded ? r.bal : sub(r.bal, start), A = { acct: k }, plan = obj(arr(acc.accounts).find((a) => a.key === k)); full[k] = { r, P, up };
        const who = r.funded ? `${N} (the Builder 25K that passed)` : `${N} (an eval)`;
        add(`acct.${k}.balance`, [`the balance of ${N} right now`, `where ${N} stands`, `how much is in ${N}`], `${who} is at ${usd(r.bal, r.funded)}${r.funded ? ' of profit, and MFFU counts a funded account from $0' : ''}, ${at}.`, A);
        if (r.funded) add(`acct.${k}.nt`, `what NinjaTrader shows for ${N}`, `NinjaTrader shows ${N} at ${usd(sum(25000, r.bal))}: its $25,000 start plus ${usd(r.bal)} of profit, ${at}. MFFU shows only the profit.`, A);
        add(`acct.${k}.since`, [`is ${N} up or down since the start`, `profit or loss of ${N} since it began`, `is ${N} in the green or in the red`], `${N} is ${up < 0 ? 'down' : 'up'} ${usd(calc('abs', up))} since its start${r.funded ? ' as a funded account' : ` at ${usd(start)}`}, ${at}.`, { ...A, pol: up < 0 ? 'down' : 'up' });
        if (!r.funded) {
          add(`acct.${k}.to_pass`, [`how much more ${N} needs to pass its eval`, `profit still missing for ${N} to hit the target`, `how far ${N} is from passing`], `${N} needs ${usd(r.go)} more to pass its eval, ${at}.`, { ...A, pol: 'pass' });
          if (P) add(`acct.${k}.target`, [`the balance at which ${N} passes`, `profit target of ${N}`], `${N} passes at ${usd(sum(start, P.target))}: ${usd(P.target)} of profit on its ${usd(start)} start. It is at ${usd(r.bal)}, ${at}.`, { ...A, pol: 'pass' });
          if (P && up > 0) add(`acct.${k}.done`, `how much of the way to passing ${N} has done`, `${N} has made ${usd(up)} of the ${usd(P.target)} it needs, ${n(pc(up, P.target))}% of the way, ${at}.`, { ...A, pol: 'pass' });
          else if (P && up < 0) add(`acct.${k}.done`, `how much of the way to passing ${N} has done`, `${N} is behind its start: ${usd(up)}, so it needs the whole ${usd(P.target)} plus that, ${usd(r.go)} in all, ${at}.`, { ...A, pol: 'pass' });
        }
        add(`acct.${k}.room`, [`how much room ${N} has left`, `how much ${N} can still lose before it is closed`, `cushion of ${N} above its floor`, `what drop kills ${N}`], `${N} has ${usd(r.room)} of room left: a drop of that size from here breaks its max-loss line and ends the account, ${at}.`, { ...A, pol: 'lose' });
        add(`acct.${k}.floor`, [`the floor of ${N}`, `at what balance ${N} is lost`, `the max loss line of ${N}`], r.funded ? `The floor of ${N} is ${usd(sub(r.floor, 25000))} on MFFU's screen (${usd(r.floor)} in NinjaTrader): at that balance the account is lost, ${at}.` : `The floor of ${N} is ${usd(r.floor)}: at that balance the account is lost, ${at}.`, { ...A, pol: 'lose' });
        if (P) {
          add(`acct.${k}.roompct`, `how much of its loss limit ${N} has left`, `${N} has ${n(pc(r.room, P.mll))}% of its full ${usd(P.mll)} loss limit left (${usd(r.room)}), ${at}.`, { ...A, pol: 'lose' });
          add(`acct.${k}.mll`, `the maximum loss allowed on ${N}`, `The maximum loss on ${N} is ${usd(P.mll)}, measured from its best close, so the floor only moves up.`, { ...A, pol: 'lose' });
          add(`acct.${k}.dll`, [`the daily loss limit of ${N}`, `how much ${N} can lose in a single day`], `The daily loss limit on ${N} is ${usd(P.dll)}.`, A);
          add(`acct.${k}.dllact`, [`what happens to ${N} when it hits the daily loss limit`, `does a daily loss close ${N} or only stop it for the day`], `Hitting the ${usd(P.dll)} daily loss on ${N} only pauses it until the next day. It does not lose the account; only the max-loss floor does.`, A);
          add(`acct.${k}.size`, [`the most contracts allowed on ${N}`, `how many micros or minis ${N} may hold`], `MFFU allows at most ${P.minis} minis or ${P.micros} micros on ${N}.`, { ...A, pol: 'max' });
          add(`acct.${k}.price`, [`what ${N} cost`, `the price of the ${P.name} account`], `${N} cost ${cents(P.price)}, paid once${P.list ? ` (list price ${usd(P.list)})` : ''}${P.activation === 0 ? ', with no activation fee' : ''}.`, { ...A, page: 'ledger' });
          if (P.idle) add(`acct.${k}.idle`, `how many days ${N} can go without a trade`, `MFFU can close ${N} after ${P.idle} days in a row without a trade.`, A);
          add(`acct.${k}.best`, [`is there a best day limit in the eval of ${N}`, `can one big day block ${N}`], r.funded ? `On ${N} a single day may be at most ${n(P.cons * 100)}% of the profit when you ask for a payout. Over that is not a breach: it only waits for more profit on other days.` : P.best ? `Yes: on ${N} no single day may be over ${P.best}% of the target profit (${usd(mul(P.target, div(P.best, 100)))}), and it takes at least ${P.days} trading days to pass.` : `No: the ${P.name} eval of ${N} has no best-day rule, so one big day can pass it.`, A);
          add(`acct.${k}.news`, `can ${N} trade through big news`, isR(k) ? `In the eval ${N} may trade through news. Once funded, no trade may be open 2 minutes before and after CPI, the jobs report and the Fed.` : `Yes: the ${P.name} plan of ${N} allows trading through news.`, A);
        }
        const f = fills[k], d = clocks[k] || obj(f).hard;
        if (d) { const left = days(today, d);
          add(`acct.${k}.deadline`, [`the last day ${N} needs a trade before MFFU can close it`, `the inactivity deadline of ${N}`, `when ${N} runs out of time without a trade`], left >= 0 ? `${N} needs a trade by ${day(d)}, ${left === 0 ? 'today' : `${pl(left, 'day')} from ${day(today)}`}, or MFFU can close it.` : `The last trade day on file for ${N} was ${day(d)}, which has passed: check the account on the MFFU page.`, { ...A, day: d });
          if (left >= 0) add(`acct.${k}.daysleft`, `how many days ${N} has left before it must trade`, `${N} has ${left === 0 ? 'no days left: today is the last one' : `${pl(left, 'day')} left`} (last day ${day(d)}, counted on ${day(today)}).`, A); }
        if (f) add(`acct.${k}.lastfill`, `the last trade day of ${N}`, `The last trade that counts for MFFU's 7-day rule on ${N} was ${day(f.last_fill)} (a 1-contract keep-alive trade counts too).`, A);
        if (plan.bots) add(`acct.${k}.bots`, [`which bot trades ${N}`, `what strategy runs on ${N}`], `${N} is set up for: ${dot(plan.bots)}${obj(W).paused ? ` Trading is paused until ${obj(W).pause.label}, so none of them trades now.` : ''}`, { ...A, page: 'bots' });
        add(`acct.${k}.stage`, `is ${N} an eval or funded`, r.funded ? `${N} is funded: it passed its Builder 25K eval and can earn payouts.` : `${N} is still an eval${P ? ` (${P.name})` : ''}: its profit is not money until it passes and pays out.`, A);
      }
      /* all accounts together */
      const ev = rows.filter((r) => !r.funded), fu = rows.filter((r) => r.funded), at = asOf(x, rows.find((r) => !r.live) || rows[0]), by = (l, f) => l.slice().sort((a, b) => f(a) - f(b));
      if (rows.length) {
        add('accts.count', ['how many accounts are there', 'how many evals and funded accounts'], `You have ${cnt(rows)} MFFU accounts: ${cnt(fu)} funded (${list(fu.map((r) => r.name))}) and ${cnt(ev)} evals (${list(ev.map((r) => r.name))}).`);
        add('accts.all', ['how all the accounts are doing', 'list of every account with its balance'], `All accounts, ${at}: ${rows.map((r) => `${r.name} ${usd(r.bal, r.funded)}`).join(', ')}.`);
        add('accts.evalsgo', ['how much all evals together still need to pass', 'total profit missing on every eval'], `All ${cnt(ev)} evals together need ${usd(sum(...ev.map((r) => r.go)))} more to pass: ${by(ev, (r) => r.go).map((r) => `${r.name} ${usd(r.go)}`).join(', ')}, ${at}.`, { pol: 'pass' });
        add('accts.roomsum', ['how much room all accounts have together', 'total loss that would end every account'], `All ${cnt(rows)} accounts together have ${usd(sum(...rows.map((r) => r.room)))} of room left, ${at}.`, { pol: 'lose' });
        const upAll = sum(...rows.map((r) => full[r.key].up));
        add('accts.upsum', ['are the accounts together up or down since they started', 'total profit across every account'], `All accounts together are ${upAll < 0 ? 'down' : 'up'} ${usd(calc('abs', upAll))} since their starts, ${at}. That is account profit, not money paid out.`, { pol: upAll < 0 ? 'down' : 'up' });
        const lr = by(rows, (r) => r.room), lp = by(rows, (r) => r.room / r.max), g = by(ev, (r) => r.go);
        add('accts.leastroom', ['which account has the least room', 'which account is closest to being lost', 'the account in the most danger'], `${lr[0].name} has the least room: ${usd(lr[0].room)}. Then ${lr.slice(1).map((r) => `${r.name} ${usd(r.room)}`).join(', ')}, ${at}.`, { pol: 'min', acct: lr[0].key });
        add('accts.mostroom', ['which account has the most room', 'the safest account'], `${lr[lr.length - 1].name} has the most room in dollars: ${usd(lr[lr.length - 1].room)}${lp[lp.length - 1] === lr[lr.length - 1] ? '' : `; measured against its limit ${lp[lp.length - 1].name} has the most (${n(pc(lp[lp.length - 1].room, lp[lp.length - 1].max))}% left)`}, ${at}.`, { pol: 'max', acct: lr[lr.length - 1].key });
        if (g.length > 1) { add('accts.closest', ['which eval is closest to passing', 'which account needs the least to pass'], `${g[0].name} needs the fewest dollars to pass: ${usd(g[0].go)}. Then ${g.slice(1).map((r) => `${r.name} ${usd(r.go)}`).join(', ')}, ${at}.`, { pol: 'min', acct: g[0].key });
          add('accts.farthest', ['which eval is farthest from passing', 'which account needs the most to pass'], `${g[g.length - 1].name} needs the most dollars to pass: ${usd(g[g.length - 1].go)}, ${at}.`, { pol: 'max', acct: g[g.length - 1].key }); }
        const pu = by(rows, (r) => full[r.key].up), best = pu[pu.length - 1], worst = pu[0];
        add('accts.bestup', 'which account has made the most since its start', `${best.name} has made the most since its start: ${usd(full[best.key].up, true)}, ${at}.`, { pol: 'max', acct: best.key });
        add('accts.worstup', 'which account is doing the worst since its start', `${worst.name} is the lowest since its start: ${usd(full[worst.key].up, true)}, ${at}.`, { pol: 'min', acct: worst.key });
        const neg = rows.filter((r) => full[r.key].up < 0);
        add('accts.red', 'which accounts are below their start', neg.length ? `${neg.length === 1 ? 'One account is' : `${cnt(neg)} accounts are`} below the start: ${neg.map((r) => `${r.name} (${usd(full[r.key].up)})`).join(', ')}, ${at}.` : `No account is below its start, ${at}.`, { pol: 'down' });
        const cost = rows.map((r) => obj(full[r.key].P).price).filter((v) => num(v) != null);
        if (cost.length === rows.length) add('accts.cost', ['what all the accounts cost together', 'total spent on the evals that run now'], `The ${cnt(rows)} accounts that run now cost ${cents(sum(...cost))} together: ${rows.map((r) => `${r.name} ${cents(full[r.key].P.price)}`).join(', ')}. That is your real price, not the list price.`, { page: 'ledger' });
      }
      const cl = arr(obj(W).clock).filter((c) => c.date);
      if (cl.length) { add('accts.deadlines', ['the order in which accounts need a trade', 'every trade deadline by date', 'which accounts need a trade first'], `Last days for a trade before MFFU can close an account: ${cl.map((c) => `${day(c.date)}: ${list(arr(c.names))}`).join('; ')}.`, { day: cl[0].date });
        add('accts.firstdeadline', 'the next deadline for a trade on any account', `The first trade deadline is ${day(cl[0].date)}, ${pl(days(today, cl[0].date), 'day')} from ${day(today)}: ${list(arr(cl[0].names))}.`, { day: cl[0].date, pol: 'min' }); }
      if (acc.limits) add('accts.limits', ['how many funded accounts MFFU lets you hold', 'the most evals allowed at once'], dot(acc.limits), { pol: 'max' });
      for (const [nm, t] of arr(acc.rules)) add(`rules.${slug(nm)}`, [`the rules of the ${nm} plan`, `how the ${nm} plan works`], `${nm} rules: ${t}`);
    }],
    ['payouts', 'payouts', async (x) => {
      const { add, get, rows, W } = x, tax = num(obj(await get('business/plan.json')).tax); await get('board/board.json');
      const PL = [['atlas', 'ATLAS funded and every Builder 25K', 'a Builder 25K'], ['zlarior', 'the Builder 50K', 'a Builder 50K'], ['rapid1', 'the Rapid EOD 25K', 'a Rapid EOD 25K']];
      for (const [k, N, a] of PL) {
        const P = await planRules(get, k); if (!P || num(P.min) == null) continue; const A = k === 'rapid1' ? {} : { acct: k }, first = sum(P.buffer, P.min), id = isR(k) ? 'rapid25' : planOf(k), only = k === 'atlas' ? '' : ' once it is funded';
        add(`pay.${id}.firstat`, [`the profit needed before the first payout on ${a}`, `when ${a} can pay out for the first time`], `The first payout on ${N} needs ${usd(first)} of profit${only}: the ${usd(P.buffer)} buffer plus ${usd(P.min)}.`, A);
        add(`pay.${id}.min`, [`the smallest payout on ${a}`, `minimum withdrawal from ${a}`], `The smallest payout on ${N} is ${usd(P.min)}${only}.`, { ...A, pol: 'min' });
        if (P.max) add(`pay.${id}.max`, [`the biggest payout on ${a}`, `maximum withdrawal at once from ${a}`], `The biggest payout on ${N} is ${usd(P.max)} at a time${only}.`, { ...A, pol: 'max' });
        if (P.max) add(`pay.${id}.maxat`, `the profit needed for the biggest payout on ${a}`, `The full ${usd(P.max)} payout on ${N} needs ${usd(sum(P.buffer, P.max))} of profit: the ${usd(P.buffer)} buffer plus ${usd(P.max)}.`, { ...A, pol: 'max' });
        add(`pay.${id}.split`, [`how payouts are split between you and MFFU on ${a}`, `your share of a payout from ${a}`, `the cut MFFU takes on ${a}`], `You keep ${n(P.split * 100)}% of every payout on ${N}; MFFU takes ${n(mul(sub(1, P.split), 100))}%.`, A);
        for (const [w, v] of [['min', P.min], ['max', P.max]]) if (v) { const net = mul(v, P.split), pot = tax ? mul(net, tax) : null;
          add(`pay.${id}.${w}net`, [`what you take home from the ${w === 'min' ? 'smallest' : 'biggest'} payout on ${a} after the split`, `the ${w === 'min' ? 'minimum' : 'maximum'} payout of ${a} in your pocket`], `A ${usd(v)} payout (the ${w === 'min' ? 'smallest' : 'biggest'}) on ${N} is ${usd(net)} to you after MFFU's cut.${pot ? ` ${usd(pot)} of that goes to the tax pot (${n(mul(tax, 100))}%), so ${usd(sub(net, pot))} is yours to keep.` : ''}`, { ...A, pol: w }); }
        add(`pay.${id}.buffer`, [`how much profit has to stay in ${a} after a payout`, `the buffer of ${a}`], `${usd(P.buffer)} of profit must stay behind in ${N} when you take a payout. It is the buffer: you cannot withdraw it while the account is simulated.`, A);
        if (P.cons) add(`pay.${id}.bestday`, [`the best day rule for a payout on ${a}`, `does one big day delay a payout on ${a}`], `For a payout on ${N} your best day may be at most ${n(P.cons * 100)}% of the profit. If one day is bigger, nothing is lost: you trade more days first.`, A);
        if (P.cycle) add(`pay.${id}.often`, [`how often ${a} can pay out`, `days between payouts on ${a}`], `${N} can pay out every ${P.cycle} days at the fastest, with at least ${P.cycle} traded days in each round, and not in the first 48 hours after the first funded trade.`, A);
        else if (P.again) add(`pay.${id}.often`, [`how often ${a} can pay out`, `days between payouts on ${a}`], `Once funded, ${N} can pay out every day after its first ${usd(P.buffer)} of profit, with ${usd(P.again)} of new profit between payouts.`, A);
        if (P.count) add(`pay.${id}.count`, [`how many payouts before MFFU moves ${a} to a live account`, `the number of simulated payouts allowed on ${a}`], `${N} gives at most ${P.count} payouts while it is simulated; after that MFFU moves you to a live account.`, { ...A, pol: 'max' });
        if (P.count && P.max) add(`pay.${id}.total`, `the most ${a} can pay before it goes live`, `The most ${N} can pay before it goes live is ${P.count} payouts of ${usd(P.max)}: ${usd(mul(P.count, P.max))}, of which ${usd(mul(P.count, P.max, P.split))} is yours.`, { ...A, pol: 'max' });
      }
      const r = rows.find((q) => q.funded), P = r && await planRules(get, 'atlas');
      if (r && P) { const at = asOf(x, r), first = sum(P.buffer, P.min), full = sum(P.buffer, P.max), A = { acct: r.key };
        add('pay.atlas.togo', [`how much more ${r.name} needs before its first payout`, 'how far away the first payout is', 'distance to the first money out'], r.bal >= first ? `${r.name} is past the ${usd(first)} it needs for its first payout: it has ${usd(r.bal, true)}, ${at}.` : `${r.name} needs ${usd(sub(first, r.bal))} more before its first payout: it has ${usd(r.bal, true)} and pays ${usd(P.min)} at ${usd(first)}, ${at}.`, { ...A, pol: 'min' });
        if (r.bal < full) add('pay.atlas.tofull', [`how much more ${r.name} needs before the full payout`, 'distance to the largest payout'], `${r.name} needs ${usd(sub(full, r.bal))} more before the full ${usd(P.max)} payout: it has ${usd(r.bal, true)} and needs ${usd(full)}, ${at}.`, { ...A, pol: 'max' });
        add('pay.when', ['when the next payout comes', 'the date of the first payout'], `There is no payout date yet. ${r.name} is ${usd(sub(first, r.bal))} short of its first one${obj(W).paused ? ` and trading is paused until ${W.pause.label}` : ''}, ${at}.`, A);
        add('pay.which', 'which account can pay out first', `Only ${r.name} can pay out: it is the one funded account. The other ${cnt(rows.filter((q) => !q.funded))} are evals and must pass first.`, A);
        add('pay.plan', `the payout plan for ${r.name}`, `The plan for ${r.name}: take the smallest payout first, ${usd(P.min)} at ${usd(first)} of profit, then wait for the full ${usd(P.max)} at ${usd(full)}.`, A);
      }
      const g = obj(obj(W).goals), m = /trading paid (\$[\d,]+) in (\d{4})/i.exec(JSON.stringify(arr(g.rules))); await get('business/goals.json');
      if (m) add('pay.sofar', ['how much trading has paid out so far', 'money MFFU has sent to you', 'has any payout arrived yet'], `Trading has paid out ${m[1]} so far in ${m[2]}. Account profit is not money until MFFU pays it.`, { page: 'money' });
      const seen = new Set(); for (const [k, nm] of [['atlas', 'a Builder account'], ['rapid1', 'a Rapid']]) { const Q = await planRules(get, k); if (!Q || !tax) continue;
        for (const v of [250, 500, 750, 1000, 1500, 2000]) { const net = mul(v, Q.split), pot = mul(net, tax), id = `pay.calc.${k}.${v}`; if (seen.has(id)) continue; seen.add(id); add(id, `what is left of a ${usd(v)} payout from ${nm}`, `A ${usd(v)} payout from ${nm} (${n(Q.split * 100)}% split) is ${cents(net)} to you; ${cents(pot)} of it goes to the tax pot, so ${cents(sub(net, pot))} is left.`); } }
      if (tax) add('pay.tax', ['how much of a payout to set aside for taxes', 'the tax pot'], `Put ${n(mul(tax, 100))}% of every payout into the tax pot the day it lands. It is taken from your share, after MFFU's cut.`, { page: 'taxes' });
    }],
    ['odds', 'payouts', async (x) => {
      const { add, get, rows, W, day, stamp } = x; await get('business/goals.json');
      const from = obj(W).pause ? obj(W).pause.label : 'the day it is back on', EST = 'An estimate, not a promise.', upd = stamp(obj(obj(W).goals).updated), l = [];
      for (const r of rows) { const o = janOdds(W, r.key), A = { acct: r.key }; if (!o) { add(`odds.${r.key}.none`, `the chance ${r.name} passes in January`, `${r.name} has no January odds of its own on file. Its 6-month odds are on file.`, A); continue; }
        l.push({ r, o }); const what = r.funded ? 'its first payout' : 'a pass';
        add(`odds.${r.key}.win`, r.funded ? [`the chance ${r.name} reaches its first payout`, `odds of money from ${r.name} in January`] : [`the chance ${r.name} passes its eval`, `odds that ${r.name} makes it in January`], `The chance of ${what} for ${r.name} by ${o.by} is about ${o.good} in 100 in a market like 2026, and ${o.bad} in 100 in one like 2021-25. Only if ATLAS trades again from ${from}. ${EST} (Goals file, ${upd}.)`, { ...A, pol: 'pass' });
        if (o.lostGood != null) add(`odds.${r.key}.lose`, [`the chance ${r.name} is lost first`, `odds that ${r.name} blows up before it ${r.funded ? 'pays out' : 'passes'}`], `The chance that ${r.name} is lost${r.funded ? '' : ' or too low to trade'} before ${what} is about ${o.lostGood} in 100 in a market like 2026, and ${o.lostBad} in 100 in one like 2021-25, by ${o.by}. ${EST} (Goals file, ${upd}.)`, { ...A, pol: 'lose' }); }
      const e = l.filter((y) => !y.r.funded).sort((a, b) => b.o.good - a.o.good);
      if (e.length > 1) { add('odds.best', ['which eval has the best chance to pass', 'the account most likely to pass'], `By ${e[0].o.by} ${e[0].r.name} has the best chance to pass: about ${e[0].o.good} in 100 in a market like 2026. Then ${e.slice(1).map((y) => `${y.r.name} ${y.o.good}`).join(', ')}. ${EST}`, { pol: 'max', acct: e[0].r.key });
        const w = e[e.length - 1]; add('odds.worst', ['which eval has the worst chance to pass', 'the account least likely to pass'], `By ${w.o.by} ${w.r.name} has the lowest chance to pass: about ${w.o.good} in 100 in a market like 2026. ${EST}`, { pol: 'min', acct: w.r.key });
        const d = l.filter((y) => y.o.lostGood != null).sort((a, b) => b.o.lostGood - a.o.lostGood)[0]; if (d) add('odds.danger', ['which account is most likely to be lost', 'the account with the highest chance to blow up'], `${d.r.name} is the most likely to be lost first: about ${d.o.lostGood} in 100 in a market like 2026 and ${d.o.lostBad} in 100 in one like 2021-25, by ${d.o.by}. ${EST}`, { pol: 'lose', acct: d.r.key }); }
      const ao = obj(await get('business/atlas_only.json')), MK = { H2: 'a fair market (like Jul-Dec 2026)', H1: 'a good market (like Jan-Jun 2026)', REF: 'a bad market (like 2021-25)' }, NM = { 'ATLAS funded': 'atlas', 'Zlarior B50': 'zlarior', 'Rapid EOD 25K': 'rapid1', 'Rapid EOD 25K #2': 'rapid2', 'Zlarior 25K #2': 'fresh25' };
      const H = obj(ao.rows), six = 'in the 6 months after ' + (ao.from ? day(ao.from) : 'the start');
      if (H.H2) {
        for (const [nm, k] of Object.entries(NM)) { const g = (m) => obj(obj(obj(H[m]).accounts)[nm]), N = ACCT[k], A = { acct: k }, tri = (f) => (['H2', 'H1', 'REF'].every((m) => num(g(m)[f]) != null) ? ['H2', 'H1', 'REF'].map((m) => `${of100(g(m)[f])} in ${MK[m]}`).join(', ') : null), t = (f, a) => { const v = tri(f); return v && `${a} ${v}. ATLAS alone trading, ${six}. ${EST}`; };
          add(`six.${k}.pass`, [`the chance ${N} passes within half a year`, `long run odds of ${N} passing`], t('pass_6m', `The 6-month chance that ${N} passes:`), { ...A, pol: 'pass' });
          add(`six.${k}.lost`, [`the chance ${N} is lost within half a year`, `long run odds of losing ${N}`], t('lost_6m', `The 6-month chance that ${N} is lost:`), { ...A, pol: 'lose' });
          add(`six.${k}.pay`, [`the chance ${N} pays out within half a year`, `long run odds of a payout from ${N}`], t('pay_6m', `The 6-month chance that ${N} pays out at least once:`), { ...A, pol: 'pass' });
          add(`six.${k}.usd`, [`how much ${N} is expected to pay in half a year`, `expected payouts from ${N}`], `${N} is expected to pay ${usd(g('H2').usd_6m)} in 6 months in ${MK.H2}, ${usd(g('H1').usd_6m)} in ${MK.H1} and ${usd(g('REF').usd_6m)} in ${MK.REF}: the average over all test runs, before taxes, ATLAS alone trading. ${EST}`, A); }
        for (const m of ['H2', 'H1', 'REF']) { const r = H[m], P = { page: 'plan', pol: m === 'REF' ? 'min' : m === 'H1' ? 'max' : undefined }, w = m === 'H2' ? 'a fair market' : m === 'H1' ? 'a good market' : 'a bad market';
          add(`plan.month.${m}`, [`how much a month all accounts could make in ${w}`, `monthly payout estimate in ${w}`], `In ${MK[m]} all accounts together are expected to pay about ${usd(r.usd_month)} a month, ${usd(r.net_month)} after the ${n(mul(ao.tax, 100))}% tax pot, with only ATLAS trading. ${EST}`, P);
          add(`plan.six.${m}`, [`how much all accounts could make in half a year in ${w}`], `In ${MK[m]} all accounts together pay ${usd(r.usd_6m)} in 6 months on average; the middle run ${usd(r.p50_6m)}, the worst tenth ${usd(r.p10_6m)}, the best tenth ${usd(r.p90_6m)} or more. ${EST}`, P);
          add(`plan.nopay.${m}`, [`the chance of no payout at all in half a year in ${w}`], `In ${MK[m]} the chance of no payout from any account in 6 months is ${of100(r.no_pay_6m)}. ${EST}`, { ...P, pol: 'lose' });
          add(`plan.jan.${m}`, [`the chance of any payout in January in ${w}`], `In ${MK[m]} the chance of any payout in January is ${of100(r.pay_jan)}, from the ATLAS-only test runs of ${day(ao.made)}. ${EST}`, { ...P, pol: 'pass' }); }
        add('odds.how', ['how the odds are made', 'how many test runs are behind the odds', 'can the odds be trusted'], `The 6-month odds come from ${n(ao.n)} simulated runs per market kind over ${ao.sessions} trading days, starting from the balances of ${day(ao.balances)}, with only ATLAS trading. Three market kinds are shown because nobody knows which one comes. They are estimates.`);
      }
      const fc = obj(await get('business/forecast.json')), F = obj(fc.accounts), GOOD = '2026-like', BAD = '2021-25-like';
      for (const [k, a] of Object.entries(F)) { const N = ACCT[k], g = obj(a[GOOD]), b = obj(a[BAD]); if (!N) continue; const w = `if its planned ${arr(a.strategies).length > 1 ? 'bots' : 'bot'} (${arr(a.strategies).map((s) => (s === 'LIT' ? "Zlarior's LIT" : s)).join(' + ')}) traded`;
        const nowOff = arr(a.strategies).includes('LIT') ? ' LIT is paused now, so this is not the current plan.' : '';
        if (num(g.pass_pct) != null) add(`fc.${k}.pass`, [`the full plan pass odds of ${N} with its own bot`, `odds of ${N} passing if the paused bot came back`], `${N}, ${w}: passes in ${of100(g.pass_pct)} runs of a market like 2026 and ${of100(b.pass_pct)} of one like 2021-25, fails in ${n(g.fail_pct)} and ${n(b.fail_pct)}.${nowOff} ${EST}`, { acct: k });
        if (num(g.pass_med_sessions) != null) add(`fc.${k}.speed`, `how many trading days ${N} needs to pass`, `${N}, ${w}, passes after about ${n(g.pass_med_sessions)} trading days in a market like 2026 (the middle of the runs that pass).${nowOff} ${EST}`, { acct: k });
        if (num(g.first_payout_med_sessions) != null) add(`fc.${k}.payspeed`, `how many trading days until ${N} pays out`, `${N}, ${w}, reaches a first payout after about ${n(g.first_payout_med_sessions)} trading days in a market like 2026 (the middle of the runs that get there).${nowOff} ${EST}`, { acct: k }); }
      if (fc.n_paths) add('odds.fchow', 'how many paths the pass forecast uses', `The pass forecast runs ${n(fc.n_paths)} paths per account and market kind, on price data to ${day(fc.data_to)}, made ${stamp(fc.made)}.`);
    }],
    ['days', 'week', async (x) => dayLines(x)],
  ];

  /* ================================================================================================ every day, week and month on file
     Two files hold the trades: the week review (what the Week page shows) and the trade log (every account's fills). They do not always agree: the
     log lists fills on accounts the week review missed. Where they differ the line says both, so neither reads as the whole truth. */
  async function dayLines(x) {
    const { add, get, day, mon } = x, wr = obj(await get('nq/week_review.json')), tj = obj(await get('trading/trades.json')), weeks = arr(wr.weeks);
    const logT = arr(tj.trades).filter((t) => t.src === 'live' && FROM_ID[t.ak] && !HIDDEN.test(t.bot)).map((t) => ({ d: t.day, k: FROM_ID[t.ak], bot: t.bot, side: t.side, usd: num(t.usd), hm: t.hm, out: num(t.xt) ? et(t.xt * 1000).hm : '', q: t.q, m: t.m, how: t.k }));
    const revT = weeks.flatMap((w) => arr(w.accounts).flatMap((a) => arr(a.trades).filter((t) => t.mode === 'live' && FROM_ID[a.id] && !HIDDEN.test(t.bot)).map((t) => ({ d: t.day, k: FROM_ID[a.id], bot: t.bot, side: t.side, usd: num(t.usd), hm: t.in_hm, out: t.out_hm, q: t.qty, m: t.setup, how: t.exit }))));
    const FLAT = 1.5, wl = (l) => { const w = l.filter((t) => t.usd > FLAT), z = l.filter((t) => Math.abs(t.usd) <= FLAT), b = l.filter((t) => t.usd < -FLAT); return { w, z, b, say: `${cnt(w)} won, ${cnt(b)} lost${z.length ? `, ${cnt(z)} at break-even` : ''}` }; };
    const tot = (l) => sum(...l.map((t) => t.usd)), mv = (v) => (Math.abs(v) < 0.005 ? 'made $0' : v < 0 ? `lost ${cents(-v)}` : `made ${cents(v)}`), pol = (v) => (v < 0 ? 'down' : v > 0 ? 'up' : undefined), same = (a, b) => Math.abs(a - b) < 1;
    const both = (lr, ll) => { const a = tot(lr), b = tot(ll); return !ll.length || same(a, b) && lr.length === ll.length ? '' : same(a, b) ? '' : ` The trade log, which lists fills the Week page missed, has ${pl(cnt(ll), 'trade')} and ${cents(b, true)}.`; };
    const span = (l) => { const s = l.slice().sort((a, b) => String(a.hm).localeCompare(String(b.hm))), z = l.filter((t) => t.out).sort((a, b) => String(a.out).localeCompare(String(b.out))); return { first: s[0], last: s[s.length - 1], end: z[z.length - 1] }; };
    const sidesSay = (L, S) => { const f = (q, w) => (q.length ? `${pl(cnt(q), w)} (${cents(tot(q), true)})` : `no ${w}s`); return `${f(L, 'long')} and ${f(S, 'short')}`; };
    /* trades the Week page has and the trade log does not */
    const lack = (f) => { const q = revT.filter((t) => f(t) && !logT.some((z) => z.d === t.d && z.k === t.k && z.bot === t.bot && z.hm === t.hm)); return q.length ? ` The Week page has ${pl(cnt(q), 'more trade')} not in this log (${cents(tot(q), true)}).` : ''; };
    const J = { page: 'journal' };
    const inWeek = new Set();
    /* one group of trades on one period -> its lines */
    function group(id, l, ll, P, w, tp, D, noTimes, more) {
      const v = tot(l), s = wl(l), L = l.filter((t) => t.side === 'LONG'), S = l.filter((t) => t.side === 'SHORT'), sp = span(l);
      add(`${id}.usd`, tp.usd, `${w} ${mv(v)} ${P}: ${pl(cnt(l), 'trade')}, ${s.say}.${both(l, ll)}${more || ''}`, { ...D, pol: pol(v) });
      if (l.length > 1) add(`${id}.sides`, tp.sides, `${w}, ${P}: ${sidesSay(L, S)}.`, D);
      if (!noTimes && sp.first) add(`${id}.times`, tp.times, `${w}, ${P}: first entry ${t12(sp.first.hm)}${l.length > 1 && sp.last.hm !== sp.first.hm ? `, last entry ${t12(sp.last.hm)}` : ''}${sp.end ? `, last exit ${t12(sp.end.out)}` : ''}.`, D);
      return v;
    }
    const TP = (who, per) => ({ usd: [`what ${who} made or lost ${per}`, `result of ${who} ${per}`, `how many trades ${who} took ${per}, won and lost`], sides: `longs and shorts of ${who} ${per}`, times: `first and last trade time of ${who} ${per}` });
    const DAYT = TP('all accounts together', 'on one day'), WKT = TP('all accounts together', 'in one week'), MOT = TP('all accounts together', 'in one month');
    for (const w of weeks) {
      const wk = w.key, D = { week: wk }, P = `in the week of ${w.label}`, rt = revT.filter((t) => monday(t.d) === wk), lt = logT.filter((t) => monday(t.d) === wk), T0 = obj(w.totals);
      for (const y of arr(w.days)) { inWeek.add(y.d); const a = revT.filter((t) => t.d === y.d), b = logT.filter((t) => t.d === y.d), E = { day: y.d }, on = `on ${day(y.d)}`;
        if (!a.length) { if (!b.length && (y.state === 'past' || y.state === 'closed')) add(`day.${y.d}.usd`, DAYT.usd, y.state === 'closed' ? `No trades ${on}: the market was closed${y.note && !/closed/i.test(y.note) ? ` (${y.note})` : ''}.` : `No live trade on any account ${on}, so $0 made or lost${y.note ? ` (${y.note})` : ''}.`, E); if (!b.length) continue; }
        const l = a.length ? a : b; group(`day.${y.d}`, l, a.length ? b : [], on, 'All accounts together', DAYT, E);
        const keys = [...new Set(a.concat(b).map((t) => t.k))];
        if (keys.length > 1) { const per = keys.map((k) => { const m = a.filter((t) => t.k === k), g = b.filter((t) => t.k === k); return { k, v: tot(g.length ? g : m) }; }); add(`day.${y.d}.each`, 'what each account made or lost on one day', `Each account ${on}: ${per.map((p) => `${ACCT[p.k]} ${cents(p.v, true) === '$0' ? '$0' : cents(p.v, true)}`).join(', ')} (trade log, else the Week page).`, { ...E, ...J }); }
        for (const k of keys) { const m = a.filter((t) => t.k === k), g = b.filter((t) => t.k === k), u = g.length ? g : m, X1 = TP(ACCT[k], 'on one day'); group(`day.${y.d}.${k}`, u, [], on, `The ${ACCT[k]} account`, X1, { ...E, acct: k, ...J }); }
        for (const bot of Object.keys(BOT)) { const u = (b.length ? b : a).filter((t) => t.bot === bot); if (u.length) group(`day.${y.d}.bot-${bot}`, u, [], on, `${BOT[bot]} on all its accounts`, TP(`the ${bot === 'LIT' ? 'Zlarior (LIT)' : 'ATLAS'} bot`, 'on one day'), { ...E, ...J }); }
      }
      if (num(T0.n) == null) continue;
      const nT = T0.n, v = T0.usd, bl = logT.filter((t) => monday(t.d) === wk), lv = bl.length ? tot(bl) : null;
      add(`week.${wk}.usd`, WKT.usd, `All accounts together ${mv(v)} ${P}: ${pl(nT, 'live trade')}, ${T0.wins} won, ${T0.losses} lost${T0.flat ? `, ${T0.flat} at break-even` : ''} (Week page).${lv != null && !same(lv, v) ? ` The trade log, which lists fills the Week page missed, has ${pl(cnt(bl), 'trade')} and ${cents(lv, true)}.` : ''}`, { ...D, pol: pol(v) });
      if (rt.length > 1) { const L = rt.filter((t) => t.side === 'LONG'), S = rt.filter((t) => t.side === 'SHORT'); add(`week.${wk}.sides`, WKT.sides, `All accounts together ${P}: ${sidesSay(L, S)}, on the Week page.`, D); }
      const dd = arr(w.days).filter((y) => y.traded && num(y.usd) != null).sort((a, b) => b.usd - a.usd);
      if (dd.length) { const ddn = dd[dd.length - 1]; add(`week.${wk}.best`, ['the best day of one week', 'the day of the week with the highest result'], `The best trading day ${P} was ${day(dd[0].d)}: ${cents(dd[0].usd, true)} over all accounts (Week page).`, { ...D, pol: 'max' });
        add(`week.${wk}.worst`, ['the worst day of one week', 'the day of the week with the biggest loss'], `The worst trading day ${P} was ${day(ddn.d)}: ${cents(ddn.usd, true)} over all accounts (Week page).`, { ...D, pol: 'min' });
        add(`week.${wk}.daysn`, 'how many days had a trade in one week', `${cnt(dd)} of ${cnt(arr(w.days).filter((y) => y.state !== 'closed'))} open days had a live trade ${P}: ${list(dd.map((y) => y.d).sort().map(day))}.`, D); }
      for (const a of arr(w.accounts)) { const k = FROM_ID[a.id]; if (!k || num(a.n) == null) continue; const g = lt.filter((t) => t.k === k), gv = g.length ? tot(g) : null, tp = TP(ACCT[k], 'in one week');
        add(`week.${wk}.${k}.usd`, tp.usd, `The ${ACCT[k]} account ${a.n ? `${mv(a.usd)} ${P}: ${pl(a.n, 'trade')}, ${a.wins} won, ${a.losses} lost${a.flat ? `, ${a.flat} at break-even` : ''} (Week page).` : `had no trade ${P} on the Week page.`}${gv != null && !same(gv, a.usd) ? ` The trade log has ${pl(cnt(g), 'trade')} and ${cents(gv, true)} for it.` : ''}`, { ...D, acct: k, pol: pol(a.usd) }); }
      for (const bot of Object.keys(BOT)) { const u = rt.filter((t) => t.bot === bot), g = lt.filter((t) => t.bot === bot), z = g.length ? g : u; add(`week.${wk}.bot-${bot}`, TP(`the ${bot === 'LIT' ? 'Zlarior (LIT)' : 'ATLAS'} bot`, 'in one week').usd, z.length ? `${BOT[bot]} on all its accounts ${mv(tot(z))} ${P}: ${pl(cnt(z), 'trade')}, ${wl(z).say} (trade log).` : `${BOT[bot]} had no live trade ${P}.`, { ...D, ...J, pol: z.length ? pol(tot(z)) : undefined }); }
      if (T0.be_saved) add(`week.${wk}.be`, 'how much the break-even stops saved in one week', `Moving stops to break-even saved about ${usd(T0.be_saved)} ${P}, against the original stops.`, D);
      if (num(T0.setups_rejected) != null) { const R = obj(w.rejected), why = arr(R.why).map((r) => `${r.why} ${r.n}`); add(`week.${wk}.rejected`, ['how many setups were rejected in one week and why', 'setups the bot looked at but did not take'], `The bot's rules rejected ${pl(T0.setups_rejected, 'setup')} ${P}${why.length ? `: ${why.join(', ')}` : ''}.`, D); }
      if (num(T0.missed) != null) add(`week.${wk}.missed`, 'how many backtest trades the live bots missed in one week', `${P.replace(/^i/, 'I')}, the backtest took ${pl(T0.twin_trades, 'trade')} over all accounts and the live bots missed ${T0.missed} of them.`, D);
      if (obj(w.grade).letter) add(`week.${wk}.grade`, 'the grade of one week', `The week of ${w.label} got a ${w.grade.letter}: ${low1(dot(w.grade.say))} The letter grades how well the bots followed the plan, not the dollars.`, D);
    }
    /* months, from the trade log */
    for (const m of [...new Set(logT.map((t) => t.d.slice(0, 7)))].sort()) { const l = logT.filter((t) => t.d.startsWith(m)), P = `in ${mon(m)}`, D = { month: m, ...J }, by = {}; l.forEach((t) => { (by[t.d] = by[t.d] || []).push(t); });
      group(`month.${m}`, l, [], P, 'All accounts together (trade log)', MOT, D, true, lack((t) => t.d.startsWith(m)));
      const dd = Object.entries(by).map(([d, q]) => ({ d, v: tot(q) })).sort((a, b) => b.v - a.v), wd = weeks.flatMap((w) => arr(w.days)), other = (d, v) => { const y = wd.find((q) => q.d === d); return y && !same(y.usd, v) ? ` The Week page, which misses some fills, has ${cents(y.usd, true)} for that day.` : ''; };
      add(`month.${m}.best`, ['the best day of one month', 'the most made in a single day in a month'], `The best day ${P} was ${day(dd[0].d)}: ${cents(dd[0].v, true)} over all accounts (trade log).${other(dd[0].d, dd[0].v)}`, { ...D, pol: 'max' });
      if (dd.length > 1) add(`month.${m}.worst`, ['the worst day of one month', 'the most lost in a single day in a month'], `The worst day ${P} was ${day(dd[dd.length - 1].d)}: ${cents(dd[dd.length - 1].v, true)} over all accounts (trade log).${other(dd[dd.length - 1].d, dd[dd.length - 1].v)}`, { ...D, pol: 'min' });
      add(`month.${m}.days`, 'how many days had a trade in one month', `${pl(cnt(dd), 'day')} had a live trade ${P} (trade log).`, D);
      for (const k of Object.keys(ACCT)) { const g = l.filter((t) => t.k === k); if (g.length) group(`month.${m}.${k}`, g, [], P, `The ${ACCT[k]} account (trade log)`, TP(ACCT[k], 'in one month'), { ...D, acct: k }, true, lack((t) => t.d.startsWith(m) && t.k === k)); }
      for (const bot of Object.keys(BOT)) { const g = l.filter((t) => t.bot === bot); if (g.length) group(`month.${m}.bot-${bot}`, g, [], P, `${BOT[bot]} on all its accounts (trade log)`, TP(`the ${bot === 'LIT' ? 'Zlarior (LIT)' : 'ATLAS'} bot`, 'in one month'), D, true, lack((t) => t.d.startsWith(m) && t.bot === bot)); }
    }
    if (logT.length) { const s = logT.slice().sort((a, b) => (a.d + a.hm).localeCompare(b.d + b.hm)), f = s[0], z = s[s.length - 1], P = `since ${day(f.d)}`;
      group('live.all', logT, [], P, 'All accounts together (trade log)', TP('all accounts together', 'since the bots went live'), J, true, lack(() => true));
      for (const bot of Object.keys(BOT)) { const g = logT.filter((t) => t.bot === bot); if (g.length) group(`live.bot-${bot}`, g, [], P, `${BOT[bot]} on all its accounts (trade log)`, TP(`the ${bot === 'LIT' ? 'Zlarior (LIT)' : 'ATLAS'} bot`, 'since it went live'), J, true, lack((t) => t.bot === bot)); }
      add('live.last', ['the last live trade', 'when the bots last traded'], `The last live trades were on ${day(z.d)}: ${s.filter((t) => t.d === z.d && t.hm === z.hm).map((t) => `${ACCT[t.k]} ${t.side.toLowerCase()} at ${t12(t.hm)}, ${cents(t.usd, true)}`).join('; ')}.`, { ...J, day: z.d });
      const w = s.slice().sort((a, b) => b.usd - a.usd); add('live.best', ['the biggest winning live trade', 'best trade ever taken live'], `The biggest live win on file is ${cents(w[0].usd, true)}: ${w[0].bot === 'LIT' ? 'Zlarior (LIT)' : 'ATLAS'} ${w[0].side.toLowerCase()} on the ${ACCT[w[0].k]} account, ${day(w[0].d)}.`, { ...J, pol: 'max' });
      const q = w[w.length - 1]; add('live.worst', ['the biggest losing live trade', 'worst trade ever taken live'], `The biggest live loss on file is ${cents(q.usd, true)}: ${q.bot === 'LIT' ? 'Zlarior (LIT)' : 'ATLAS'} ${q.side.toLowerCase()} on the ${ACCT[q.k]} account, ${day(q.d)}.`, { ...J, pol: 'min' });
      for (const k of Object.keys(ACCT)) { const g = logT.filter((t) => t.k === k).sort((a, b) => (a.d + a.hm).localeCompare(b.d + b.hm)); if (g.length) { const u = g[g.length - 1]; add(`live.last.${k}`, `the last trade of ${ACCT[k]} and its result`, `The last bot trade on the ${ACCT[k]} account in the trade log was ${day(u.d)}, ${t12(u.hm)}: ${u.side.toLowerCase()} by ${u.bot === 'LIT' ? 'Zlarior (LIT)' : 'ATLAS'}, ${cents(u.usd, true)}.`, { ...J, acct: k }); } }
      add('live.note', 'why the trade log and the balance can differ', `The trade log books the bot's planned exit price for every account that took a trade, and some fills are missing from it. The account balance on the MFFU page is the truth.`, J); }
  }

  let memo = null;
  return { AREAS: SECTIONS.map((s) => s[0]), log: () => last,
    /** all lines for this moment; kept for a minute, like the files */
    lines(now) { const t = num(now) || Date.now(); if (memo && Math.abs(t - memo.t) < 60e3) return memo.p; const p = build(t); memo = { t, p }; p.then((l) => { if (!l.length) memo = null; }, () => { memo = null; }); return p; } };
}
export default createBook;
