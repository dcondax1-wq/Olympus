/* THE SUPERCOMPUTER'S LIVE SCREENS, the facts (wave 12-26). Pure: no page, no network, node runs it (tests/test_w26_j-super.mjs).
 *   FILES                      the site's own published files the screens read, by short name
 *   SCREENS                    [{ id, title, words, ask, href, model(D, nowMs) }]   D = { <file name>: json, M: ren-live model, five: accounts }
 *                              + my: { events, tasks, min } his own planner on this device (private: true = never on the wall, never sent anywhere)
 *   model()                 -> { ok, big, line, mean, not, src, day, d }   big = the one number, d = what super-draw.js paints; ok false = why it is empty
 *   session(nowMs, closed)  -> is the futures market open, and when that changes (New York time, regular hours + the closed days in the files)
 *   programme(nowMs, ...)   -> what the wall shows at this hour, in order
 *   command(text)           -> what he said is about the screens themselves ("show me gamma", "wall mode", "next"), or null: then the brain answers
 *   wakeOf(text)            -> "hey JARVIS, how are my accounts" -> { hit, ask }
 * Every number is copied out of a file with its day; nothing is typed here. $ per micro = 2 x points (1 MNQ). */
const obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {}), arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
export const MNQ = 2;
export const FILES = { liquidity: 'nq/hubs/liquidity.json', dayplan: 'nq/hubs/dayplan.json', vol: 'nq/hubs/vol.json', gamma: 'nq/hubs/gamma.json', events: 'nq/hubs/events.json', grade: 'nq/hubs/today_grade.json',
  daily: 'nq/markets_daily.json', flow: 'nq/of_days.json', rates: 'nq/hubs/rates.json', research: 'nq/hubs/research.json',
  weeks: 'nq/week_review.json', agency: 'renaissance/agency_bot.json' };

/* ------------------------------------------------------------------ words and days */
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
export const usd = (v, sign) => { const n = (v < 0 ? -1 : 1) * Math.round(Math.abs(v)), a = Math.abs(n).toLocaleString('en-US'); return (n < 0 ? '-' : sign && n > 0 ? '+' : '') + '$' + a; };
export const usdc = (v, sign) => (Number.isInteger(v) ? usd(v, sign) : (v < 0 ? '-' : sign ? '+' : '') + '$' + Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));   // cents only when there are cents
export const pts = (v, dp) => Number(v).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: dp == null ? 2 : dp });
const YMD = /^(\d{4})-(\d\d)-(\d\d)/;
const utc = (ymd) => { const m = YMD.exec(ymd || ''); return m ? Date.UTC(+m[1], m[2] - 1, +m[3]) : NaN; };
export const dayName = (ymd, wd) => { const t = utc(ymd); if (!Number.isFinite(t)) return ''; const d = new Date(t); return (wd === false ? '' : WD[d.getUTCDay()] + ', ') + MON[d.getUTCMonth()] + ' ' + d.getUTCDate(); };
/** the New York wall clock as numbers; .w = the same clock as a UTC stamp, so minutes can be added without a time zone in the way */
export function et(ms) {
  const p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric', hourCycle: 'h23' }).formatToParts(new Date(ms)).forEach((x) => { p[x.type] = +x.value; });
  const w = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second); return { w, ymd: new Date(w).toISOString().slice(0, 10), wd: new Date(w).getUTCDay(), min: p.hour * 60 + p.minute, sec: p.second };
}
export const clock12 = (min) => { const h = Math.floor(min / 60) % 24, m = min % 60; return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; };
const hm = (s) => { const m = /^(\d{1,2}):(\d\d)/.exec(s || ''); return m ? +m[1] * 60 + +m[2] : null; };
export const left = (min) => { const m = Math.max(0, Math.round(min)), d = Math.floor(m / 1440), h = Math.floor(m % 1440 / 60); return d ? `${d}d${h ? ` ${h}h` : ''}` : h ? `${h}h${m % 60 ? ` ${m % 60}m` : ''}` : `${m} min`; };
const dayGap = (ymd, nowMs) => Math.round((utc(et(nowMs).ymd) - utc(ymd)) / 864e5);
export const ago = (ymd, nowMs) => { const g = dayGap(ymd, nowMs); return !Number.isFinite(g) ? '' : g <= 0 ? 'today' : g === 1 ? 'yesterday' : `${g} days ago`; };
const none = (what) => ({ ok: false, big: '', line: `Not loaded yet: needs ${what}.`, mean: '', not: '', src: '', day: '', d: null });

/* ------------------------------------------------------------------ the futures market's clock */
/** closed = { shut: Set of days with no trading, short: Set of days that stop at 1:15 PM } out of the site's volatility file */
export function daysOff(vol) { const f = arr(obj(vol).forecast), pick = (s) => new Set(f.filter((x) => x.state === s).map((x) => x.d)); return { shut: pick('closed'), short: pick('short') }; }
function isOpen(w, off) {
  const t = new Date(w), d = t.getUTCDay(), m = t.getUTCHours() * 60 + t.getUTCMinutes(), y = t.toISOString().slice(0, 10), next = new Date(w + 864e5).toISOString().slice(0, 10), eve = m >= 1080 && d < 5 && !off.shut.has(next);
  if (d === 6) return false; if (d === 0 || off.shut.has(y)) return eve; return eve || m < (off.short.has(y) ? 795 : 1020);
}
export function session(nowMs, off0) {
  const off = off0 || { shut: new Set(), short: new Set() }, e = et(nowMs), w = e.w - e.sec * 1000, open = isOpen(w, off); let k = 1; while (k < 9 * 1440 && isOpen(w + k * 6e4, off) === open) k++;
  const c = new Date(w + k * 6e4), cm = c.getUTCHours() * 60 + c.getUTCMinutes(), m = e.min, part = !open ? 'closed' : m >= 1080 || m < 120 ? 'Asia' : m < 570 ? 'London' : m < 960 ? 'New York' : 'after the close';
  return { open, part, inMin: k, at: `${WD[c.getUTCDay()]} ${clock12(cm)}`, line: open ? `Futures open, closing in ${left(k)}` : `Futures closed, open ${WD[c.getUTCDay()]} ${clock12(cm)} (in ${left(k)})`, min: m, sec: e.sec };
}
export const PARTS = [['Asia', 1080, 1560], ['London', 1560, 2010], ['New York', 2010, 2400]];   // minutes from midnight, past 1440 = the next day

/* desk words -> plain words */
const plain = (s) => String(s || '').replace(/\bprior-day POC\b/, 'the busiest price of the day before').replace(/\bprior RTH high\b/, 'the last New York high').replace(/\bprior RTH low\b/, 'the last New York low').replace(/\bprior IB high\b/, 'the last first-hour high').replace(/\bprior IB low\b/, 'the last first-hour low')
  .replace(/VWAP ([+-]\d) sigma/, 'average price $1 band').replace(/anchored VWAP/, 'average price').replace(/\bVWAP\b/, 'average price').replace(/(\d+[hm]) fair-value gap/, '$1 price gap').replace(/high-volume node/, 'a busy price').replace(/round number/, 'a round number');

/* ------------------------------------------------------------------ the screens */
const accts = (D) => { const A = arr(obj(D.M).accounts), F = arr(D.five); return (A.length >= F.length ? A : F).filter((a) => num(a.toGo) != null); };
export const SCREENS = [
  { id: 'accounts', title: 'Accounts', ask: 'How are my accounts?', href: 'trading.html', words: ['accounts?', 'account roads?', 'evals?', 'payout road'],
    model(D) {
      const A = accts(D); if (!A.length) return none('the trading PC\'s last report');
      const near = A.slice().sort((a, b) => a.toGo - b.toGo)[0], R = A.filter((a) => num(a.room) != null).sort((a, b) => a.room - b.room)[0], day = arr(obj(D.M).accounts).map((a) => a.asOf).filter(Boolean)[0];
      return { ok: true, big: usd(near.toGo), line: `${near.name} is the closest, ${usd(near.toGo)} ${near.goalWord}.` + (R ? ` Least room: ${R.name}, ${usd(R.room)}.` : ''), mean: 'Left of the line is the room before an account is lost. Right of it is what is still to make. Every bar is on the same $ scale.',
        not: 'It does not know trades after the PC\'s last report.', src: 'The trading PC\'s last report' + (day ? `, ${day}` : ''), day: '', d: A.map((a) => ({ name: a.name, short: a.name.replace(/ funded| EOD/g, ''), room: num(a.room), go: a.toGo, word: a.goalWord })) };
    } },
  { id: 'day', title: 'My day', private: true, ask: 'What is on my planner today?', href: 'planner.html', words: ['day', 'today', 'planner', 'my day', 'schedule'],
    model(D) {
      const P = D.my; if (!P) return none('the planner on this device'); const E = arr(P.events), T = arr(P.tasks), left1 = T.filter((x) => !x.done), nx = E.filter((x) => hm(x.start) != null && hm(x.start) >= P.min)[0], done = T.length - left1.length;
      if (!E.length && !T.length) return { ok: true, big: 'Free', line: 'Nothing is planned for today on this device.', mean: 'Blocks are your events, squares are your tasks. A filled square is done.', not: 'It only knows the planner on this device.', src: 'Your planner, on this device only', day: '', d: { E, T, min: P.min } };
      return { ok: true, big: left1.length ? `${left1.length} to do` : T.length ? 'All done' : `${E.length} planned`, line: (nx ? `Next: ${nx.title} at ${clock12(hm(nx.start))}. ` : '') + (left1.length ? `First task: ${left1[0].title}.` : T.length ? `${done} of ${T.length} tasks done today.` : ''), mean: 'Blocks are your events, squares are your tasks. A filled square is done.', not: 'It only knows the planner on this device.', src: 'Your planner, on this device only', day: '', d: { E, T, min: P.min } };
    } },
  { id: 'clock', title: 'Market clock', ask: 'Is the market open?', href: 'hubs/calendar.html', words: ['clock', 'market clock', 'sessions?', 'market hours', 'hours'],
    model(D, nowMs) {
      const s = session(nowMs, daysOff(D.vol)), today = et(nowMs).ymd;
      return { ok: true, big: s.open ? s.part : 'Closed', line: s.line + '.', mean: 'One turn is 24 hours, New York time. The lit arc is the session running now; dots on the ring are today\'s releases.', not: 'Holidays come from the site\'s calendar file for the days it covers. Later holidays are not in it.',
        src: 'CME regular hours, New York time', day: '', d: { s, ev: arr(obj(D.events).events).filter((e) => e.date === today).map((e) => ({ min: hm(e.time), t: e.title, hi: e.impact === 'high' })) } };
    } },
  { id: 'news', title: 'News ahead', ask: 'What news is coming up?', href: 'hubs/calendar.html', words: ['news', 'calendar', 'releases?', 'events?', 'economic calendar'],
    model(D, nowMs) {
      const E = obj(D.events), e = et(nowMs), L = arr(E.events).map((x) => ({ ...x, min: hm(x.time), r: obj(E.reactions)[x.react] || null })).filter((x) => x.min != null && utc(x.date) + x.min * 6e4 > e.w), n = L.find((x) => x.impact === 'high') || L[0]; if (!n) return none('a newer calendar file');
      const m = (utc(n.date) + n.min * 6e4 - e.w) / 6e4, r = n.r && num(n.r.m60) ? ` NQ usually moved ${pts(n.r.m60)} points in the first hour (${n.r.n} past releases).` : ' No past reactions are kept for this one.';
      return { ok: true, big: left(m), line: `${n.title}, ${dayName(n.date)} at ${clock12(n.min)}.${r}`, mean: 'A tall line is a release that usually moves NQ a lot in its first hour. An open ring means no history is kept.', not: 'It cannot tell which way a release moves price.',
        src: 'Federal Reserve, Census, BLS dates; NQ reactions since 2021', day: String(E.asof || '').slice(0, 10), d: { from: e.w, L: L.slice(0, 12).map((x) => ({ w: utc(x.date) + x.min * 6e4, t: x.title, day: dayName(x.date), at: clock12(x.min), hi: x.impact === 'high', m60: x.r ? num(x.r.m60) : null, n: x.r ? x.r.n : 0 })) } };
    } },
  { id: 'levels', title: 'Price magnets', ask: 'Where are the key levels?', href: 'hubs/liquidity.html', words: ['levels?', 'magnets?', 'price magnets?', 'liquidity', 'liquidity map', 'key levels'],
    model(D, nowMs) {
      const L = obj(D.liquidity), day = String(L.for_session || L.asof || '').slice(0, 10), over = nowMs != null && dayGap(day, nowMs) > 0, V = arr(L.levels).filter((x) => num(x.price) != null && num(x.p_touch) != null); if (!V.length || num(L.price) == null) return none(FILES.liquidity);
      const far = V.filter((x) => Math.abs(x.dist) >= .2 * (num(L.adr) || 0)).sort((a, b) => b.p_touch - a.p_touch), t = far[0] || V[0], s = obj(L.score);
      return { ok: true, big: pts(t.price), line: `${over ? `The last map was for ${dayName(day)}, that day is over. It gave this price a ${Math.round(t.p_touch * 100)}% chance` : `${Math.round(t.p_touch * 100)}% likely to be touched on ${dayName(day)}`}: ${plain(t.name)}, ${pts(t.dist)} points ${t.side} the last price ${pts(L.price)}.`, mean: 'A long bar is a price NQ is likely to touch that day. Distance decides most of it, not the kind of level.',
        not: `It does not say price will turn there: about half the first touches go straight through.` + (num(s.tries) ? ` Its named level was reached ${s.hits} of ${s.tries} days.` : ''), src: 'NQ futures bars, tested walk-forward', day: String(L.for_session || L.asof || '').slice(0, 10), dayWord: 'for',
        d: { px: L.price, L: V.map((x) => ({ px: x.price, name: plain(x.name), p: x.p_touch, up: x.side === 'above' })).sort((a, b) => b.px - a.px) } };
    } },
  { id: 'move', title: 'Expected move', ask: 'How big a day is expected?', href: 'hubs/vol.html', words: ['expected move', 'move', 'volatility', 'vol', 'vxn', 'vix', 'fear'],
    model(D) {
      const V = obj(D.vol), x = obj(V.expected), r = arr(obj(V.rings).vxn); if (num(x.pts) == null || r.length < 2) return none(FILES.vol); const lv = obj(V.level), p = Math.round(x.pts);
      return { ok: true, big: usd(p * MNQ), line: `Options expect about ${pts(p)} points up or down in a session: ${usd(p * MNQ)} on one micro. VXN ${pts(x.vxn, 1)}, ${lv.word || ''}.`.replace(', .', '.'), mean: `The line is the fear price of the Nasdaq (VXN) over ${r.length} days. High means wide days, so stops need more room.`,
        not: 'It says how far, never which way.', src: 'CBOE VXN and VIX closes', day: String(V.asof || ''), d: { vxn: r, vix: arr(obj(V.rings).vix), pts: x.pts, px: num(x.price), term: obj(V.term) } };
    } },
  { id: 'nq', title: 'NQ, day by day', ask: 'What did NQ do lately?', href: 'trading.html', words: ['nq', 'nasdaq', 'candles?', 'daily chart', 'price chart', 'chart'],
    model(D) {
      const R = arr(obj(obj(D.daily).nq).rows).filter((r) => r.length >= 5); if (R.length < 3) return none(FILES.daily); const a = R[R.length - 1], b = R[R.length - 2], c = a[4] - b[4];
      return { ok: true, big: (c > 0 ? '+' : '') + pts(c), line: `NQ closed at ${pts(a[4])} on ${dayName(a[0])}, ${c >= 0 ? 'up' : 'down'} ${pts(Math.abs(c))} points: ${usd(Math.abs(c) * MNQ)} on one micro.`, mean: 'Each bar is one full day, high to low. The bright part is open to close.', not: 'Daily closes only, never a live price.',
        src: 'CME NQ futures, daily bars', day: a[0], d: { R, atr: num(obj(obj(D.daily).nq).atr14) } };
    } },
  { id: 'flow', title: 'Buyers against sellers', ask: 'Were buyers or sellers stronger?', href: '../nq/orderflow.html', words: ['order ?flow', 'flow', 'buyers(?: against sellers)?', 'sellers', 'delta'],
    model(D) {
      const F = arr(obj(D.flow).days).filter((r) => num(r[1]) != null); if (F.length < 3) return none(FILES.flow); const a = F[F.length - 1], w = F.slice(-5).reduce((s, r) => s + r[1], 0);
      return { ok: true, big: (a[1] > 0 ? '+' : '') + pts(a[1]), line: `${pts(Math.abs(a[1]))} more contracts ${a[1] >= 0 ? 'bought than sold' : 'sold than bought'} at market on ${dayName(a[0])}. Last 5 days: ${w > 0 ? '+' : ''}${pts(w)}.`, mean: 'Bars up are days when buyers pushed harder, down when sellers did. The line adds the days up.',
        not: 'It describes the day it was recorded. It is not proven to call the next one.', src: 'NQ order flow, New York hours', day: a[0], d: { F: F.map((r) => [r[0], r[1], r[5]]) } };
    } },
  { id: 'gamma', title: 'Dealer gamma', ask: 'What is dealer gamma?', href: 'hubs/gamma.html', words: ['gamma', 'dealers?', 'dealer gamma', 'gex'],
    model(D) {
      const G = obj(D.gamma), l = obj(G.last), R = arr(G.rows), x = obj(G.next_range); if (num(l.gex) == null || R.length < 10) return none(FILES.gamma);
      return { ok: true, big: (l.gex > 0 ? '+' : '') + pts(l.gex, 1) + ' bn', line: `${l.gex >= 0 ? 'Dealers are damping the moves' : 'Dealers are chasing the moves'}. ` + (num(x.lo) != null ? `After readings like this the next day usually ranged ${pts(x.lo)} to ${pts(x.hi)} points (${x.n} days).` : ''), mean: 'Above the line dealers trade against the move and calm it. Below it they chase and days get wild.',
        not: 'It speaks about the size of a day, not its direction.', src: 'SqueezeMetrics, end of day', day: String(G.asof || ''), d: { R, neg: G.neg_days, days: G.days } };
    } },
  { id: 'rates', title: 'Interest rates', ask: 'What is the 10-year yield?', href: 'hubs/rates.html', words: ['interest rates?', 'rates', 'yields?', 'yield curve', 'treasur(?:y|ies)', 'bonds?', 'curve'],
    model(D) {
      const R = obj(D.rates), s = obj(R.summary), C = arr(R.curve); if (num(s.y10) == null || C.length < 10) return none(FILES.rates); const b = num(s.bp10_mo);
      return { ok: true, big: s.y10.toFixed(2) + '%', line: `The 10-year pays ${s.y10.toFixed(2)}%` + (b != null ? `, ${b === 0 ? 'the same as' : (Math.abs(b) / 100).toFixed(2) + (b > 0 ? ' more than' : ' less than')} a month ago.` : '.') + ` The 2-year pays ${num(s.y2) != null ? s.y2.toFixed(2) + '%' : 'no word'}.`, mean: 'Each line is one day\'s rates from 1 month to 30 years, newest in front. Rising rates weigh on big tech.',
        not: 'It is background for weeks, not a signal for a day.', src: 'US Treasury par yields', day: String(s.d || ''), d: { C, y: arr(R.mats) } };
    } },
  { id: 'weeks', title: 'What the bots made', ask: 'How did the bots do this week?', href: '../nq/week.html', words: ['weeks?', 'bot results', 'results', 'bots', 'trades', 'what the bots made'],
    model(D) {
      const W = arr(obj(D.weeks).weeks).filter((w) => num(obj(w.totals).usd) != null).slice().sort((a, b) => (a.key < b.key ? -1 : 1)); if (!W.length) return none(FILES.weeks); const w = W[W.length - 1], t = w.totals, sum = W.reduce((s, x) => s + x.totals.usd, 0);
      return { ok: true, big: usdc(t.usd, true), line: `${w.label}: ${t.n} trades, ${t.wins} won, ${usdc(t.usd, true)}. The last ${W.length} weeks together: ${usd(sum, true)}.`, mean: 'Each bar is one trading day over all accounts, up is money made, down is money lost.', not: `${W.length} weeks are too few to judge a strategy. These are eval and sim-funded accounts, not cash.`, src: 'The trading PC\'s reports', day: String(obj(D.weeks).built || '').slice(0, 10),
        d: { W: W.map((x) => ({ label: x.label, usd: x.totals.usd, days: arr(x.days).map((y) => ({ d: y.d, usd: num(y.usd) || 0, on: y.traded === true })) })) } };
    } },
  { id: 'grade', title: 'Was the brain right?', ask: 'Was the brain right?', href: 'hubs/brain.html', words: ['grades?', 'brain', 'brain grade', 'scores?', 'was the brain right'],
    model(D) {
      const G = obj(D.grade); if (!num(G.calls)) return none(FILES.grade); const L = arr(G.hubs).flatMap((h) => arr(h.items).map((i) => ({ name: i.name, call: i.call, got: i.got, hit: i.hit === true })));
      return { ok: true, big: `${G.right} of ${G.calls}`, line: `The forecasts were right on ${G.right} of ${G.calls} calls for ${dayName(G.day)}.`, mean: 'Each light is one forecast made before the day and checked after it. Bright is right.', not: 'One day proves little. Direction is a coin flip and is never counted.', src: 'The site\'s own forecasts, checked', day: G.day, d: { L } };
    } },
  { id: 'research', title: 'Ideas tested', ask: 'How many ideas did we reject?', href: 'hubs/scout.html', words: ['research', 'tests?', 'tested ideas', 'ideas', 'ideas tested', 'findings'],
    model(D) {
      const R = obj(D.research), c = obj(R.counts), F = arr(R.findings); if (num(c.rejected) == null || !F.length) return none(FILES.research); const n = c.kept + c.rejected;
      return { ok: true, big: `${c.rejected} of ${n}`, line: `${c.rejected} ideas failed the proof, ${c.kept} passed, ${c.testing} are still being checked.`, mean: 'Every light is one write-up, oldest in the middle. Bright passed, dim red failed, grey is a note.', not: 'Passing a test is not a promise of profit.', src: 'The research log', day: String(R.asof || '').slice(0, 10),
        d: { F: F.map((f) => [f.d, f.v]).sort((a, b) => (a[0] < b[0] ? -1 : 1)), c } };
    } },
  { id: 'agency', title: 'Agency pipeline', ask: 'How is the agency doing?', href: 'agency.html', words: ['agency', 'agency pipeline', 'pipeline', 'leads', 'clients?', 'business'],
    model(D) {
      const A = obj(D.agency), P = obj(A.pipeline), L = arr(P.stages).filter((s) => !['lost', 'skipped', 'dnc'].includes(s.id)); if (!L.length) return none(FILES.agency); const c = obj(A.money).clients || 0, w = P.waiting || 0;
      return { ok: true, big: `${w} waiting`, line: `${w} first messages wait for your OK. Clients: ${c}. Monthly income: ${usd(obj(A.money).mrr || 0)} of the ${usd(A.goal_month || 0)} goal.`, mean: 'Every business moves left to right, from found to won. The money starts when messages are sent.', not: 'The odds of winning are guesses until your own calls replace them.', src: 'The agency file', day: String(A.day || ''), d: { L: L.map((s) => ({ t: s.label.replace('Draft ready', 'Ready').replace('Call booked', 'Call'), n: s.n })), mrr: obj(A.money).mrr || 0, goal: A.goal_month || 0 } };
    } },
  { id: 'systems', title: 'Machine room', ask: 'Is the PC connected?', href: 'more.html?room=1', words: ['systems?', 'machine room', 'machines?', 'health', 'feeds?', 'data health'],
    model(D, nowMs) {
      const L = SCREENS.filter((s) => s.id !== 'systems' && s.id !== 'accounts' && s.id !== 'clock' && s.id !== 'day').map((s) => { const m = s.model(D, nowMs); return { name: s.title, ok: m.ok, day: m.day, gap: m.ok && YMD.test(m.day) ? Math.max(0, dayGap(m.day, nowMs)) : null }; });
      const good = L.filter((x) => x.gap != null && x.gap <= 4).length, old = L.filter((x) => x.gap != null && x.gap > 4).sort((a, b) => b.gap - a.gap)[0], off = L.filter((x) => !x.ok), pc = obj(obj(D.M).pc).label;
      return { ok: true, big: `${good} of ${L.length}`, line: `${good} of ${L.length} data files are from the last 4 days.` + (off.length ? ` Missing: ${off.map((x) => x.name).join(', ')}.` : old ? ` Oldest: ${old.name}, ${old.gap} days.` : '') + (pc ? ` Trading PC: ${pc.replace(/^PC /, '')}.` : ''), mean: 'The longer the bar, the older the file. Weekends and holidays add days on their own.', not: 'A fresh file can still hold a wrong number.', src: 'The dates written in each file', day: '', d: { L } };
    } },
];
export const byId = (id) => SCREENS.find((s) => s.id === id) || null;
/** the small print under a screen: where it is from and how old */
export const stamp = (m, nowMs) => (!m || !m.ok ? '' : m.src + (m.day ? (m.dayWord ? `, for ${dayName(m.day)}` : `, ${dayName(m.day)} (${ago(m.day, nowMs)})`) : ''));

/* ------------------------------------------------------------------ what the wall shows at this hour */
export function programme(nowMs, off0) {
  const off = off0 || { shut: new Set(), short: new Set() }, e = et(nowMs), day = e.wd > 0 && e.wd < 6 && !off.shut.has(e.ymd), m = e.min;
  if (m >= 1380 || m < 330) return { id: 'night', word: 'Night', dim: true, list: ['clock'] };
  if (!day) return { id: 'weekend', word: e.wd === 0 && m >= 900 ? 'The week ahead' : 'Weekend', list: ['accounts', 'news', 'weeks', 'agency', 'research', 'rates', 'nq', 'move', 'gamma', 'grade'] };
  if (m < 570) return { id: 'morning', word: 'Before the open', list: ['move', 'news', 'levels', 'gamma', 'accounts', 'rates', 'clock'] };
  if (m < (off.short.has(e.ymd) ? 780 : 960)) return { id: 'day', word: 'New York session', list: ['clock', 'accounts', 'levels', 'move', 'news'] };
  return { id: 'evening', word: 'After the close', list: ['accounts', 'weeks', 'grade', 'flow', 'nq', 'news', 'agency', 'research'] };
}

/* ------------------------------------------------------------------ what he says to the screens */
const norm = (q) => ' ' + String(q || '').toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim().replace(/^(?:hey |ok |okay )?jarvis /, '').replace(/^(?:please |can you |could you |now )+/, '').replace(/ (?:please|now|jarvis)$/, '') + ' ';
const ART = '(?:me |us )?(?:the |my |a )?', SHOW = '(?:show|open|bring up|put up|pull up|display|switch to|go to|give)';
export function command(q0) {
  const q = norm(q0); if (q.length < 4 || q.length > 70) return null; const is = (re) => new RegExp('^ (?:' + re + ') $').test(q);
  const c = /^ (?:on the (?:wall|tv|big screen) (.+)|(?:put|show|send|cast) (.+?) (?:up )?on the (?:wall|tv|big screen)|(.+?) on the (?:wall|tv|big screen)) $/.exec(q), ci = c && (c[1] || c[2] || c[3]).replace(/^(?:the|my) /, '');
  if (is('(?:open |start |put |run )?(?:the )?wall (?:on|in) (?:the |my |a |an )?(?:other|second|another|tv|big)(?: screen| monitor| window| display)?')) return { do: 'wall2' };
  if (c && !/^wall/.test(ci)) { const k = command(ci) || command('show ' + ci); if (k && k.do !== 'cast') return { do: 'cast', q: command(ci) ? ci : 'show ' + ci }; }
  if (is('(?:start |go to |turn on |open )?(?:the )?wall(?: mode)?(?: on)?|(?:start |turn on )?tv mode|run the wall')) return { do: 'wall', on: true };
  if (is('(?:stop|leave|exit|close|turn off|end) (?:the )?(?:wall|tv)(?: mode)?|wall(?: mode)? off')) return { do: 'wall', on: false };
  if (is('(?:walk|take|talk|guide) me through(?: (?:it|the (?:screens|wall|market|day)|everything|today))?|(?:give me |start )?(?:the |a )?tour|read (?:me )?(?:the|my) (?:screens|wall)')) return { do: 'tour' };
  if (is('next(?: screen| one)?')) return { do: 'step', by: 1 };
  if (is('(?:previous|last|go back one)(?: screen| one)?')) return { do: 'step', by: -1 };
  if (is('(?:go )?back|close(?: it| that| this)?(?: screen)?|clear(?: the)?(?: screen)?|hide (?:it|that|this)|smaller')) return { do: 'close' };
  if (is('(?:show ' + ART + ')?(?:everything|all(?: the)? screens|overview|command center)|what can you show(?: me)?')) return { do: 'all' };
  if (is('(?:hold|freeze|stay|pause|stay (?:here|on))(?: the| this| that)?(?: screen| there| one)?')) return { do: 'hold' };
  if (is('(?:keep going|go on|resume|carry on|continue)')) return { do: 'go' };
  if (is('stop listening|dont listen|ears off')) return { do: 'ears', on: false };
  if (is('(?:show ' + ART + ')?(?:the )?(?:keys|shortcuts|keyboard)')) return { do: 'keys' };
  const nameOf = (t) => (SCREENS.find((s) => new RegExp('^(?:the |my )?(?:' + s.words.join('|') + ')(?: screen)?$').test(t.trim())) || {}).id, two = new RegExp('^ (?:' + SHOW + '|compare) ' + ART + '(.+) $').exec(q);
  if (two && /\b(and|with|next to|against)\b/.test(two[1])) { const ids = [...new Set(two[1].split(/ (?:and|with|next to|against) /).map(nameOf))]; if (ids.length > 1 && ids.length < 5 && ids.every(Boolean)) return { do: 'some', ids }; }
  const pin = /^ (pin|keep|unpin|drop|remove) (.+?)(?: (?:on|from) (?:the |my )?(?:desk|screen|wall))? $/.exec(q), pid = pin && nameOf(pin[2]); if (pid) return { do: 'pin', id: pid, on: /pin|keep/.test(pin[1]) && pin[1] !== 'unpin' };
  for (const s of SCREENS) if (is(`${SHOW} ${ART}(?:${s.words.join('|')})(?: screens?| page| chart| picture| map)?(?: big| full| bigger)?`) || is(`(?:${s.words.join('|')}) screen`)) return { do: 'open', id: s.id };
  return null;
}
/** what of an answer may be put on a wall others can see: lines about his planner go, the rest stays; null = nothing may */
export function forWall(r, my) {
  if (!r || r.private) return null; const T = arr(obj(my).tasks).concat(arr(obj(my).events)).map((x) => String(x.title || '').toLowerCase()).filter((x) => x.length > 2);
  const L = String(r.text || '').split('\n').filter((l) => { const s = l.toLowerCase(); return !/\b(planner|tasks?|calendar|reminders?|appointments?|birthday|shift|bills?)\b/.test(s) && !T.some((t) => s.includes(t)); }); return L.join('\n').trim() || null;
}
/** the brain has no fact but a screen does ("No NQ price yet"): the screen's own line, with its day */
export function rescue(q, text, D, nowMs) {
  if (!/^(?:no nq price|the pc report carries no|the pc has not|i could not reach|i do(?:n't| not) (?:have|know)|nothing (?:recorded|in the)|no (?:data|word|numbers) )/i.test(String(text || '').trim())) return null;
  const id = screenFor(q), s = id && byId(id), m = s && s.model(D, nowMs); return m && m.ok && !s.private ? { id, text: m.line + (m.not ? '\n' + m.not : ''), from: stamp(m, nowMs) } : null;
}
/** the name he is called by, as speech engines write it */
export function wakeOf(text) { const m = /\b(?:hey |ok |okay |yo )?(?:jarvis|jarvi|javis|jervis|travis)\b[ ,.!?]*(.*)$/i.exec(String(text || '').replace(/\s+/g, ' ')); return m ? { hit: true, ask: m[1].trim() } : { hit: false, ask: '' }; }
/** which screen goes with a question, so it lights up next to the answer */
export function screenFor(q0) {
  const q = norm(q0), T = [['accounts', /\b(accounts?|payouts?|evals?|atlas|zlarior|lit|rapid|room|balance|drawdown|pass(?:ing)?)\b/], ['gamma', /\b(gamma|gex|dealers?)\b/], ['rates', /\b(interest|yields?|treasur\w+|bonds?|rates)\b/], ['day', /\b(my (?:day|planner|tasks?|schedule)|planner|to ?do)\b/], ['agency', /\b(agency|leads?|clients?|websites?)\b/], ['weeks', /\b(this week|last week|bots do|bots make|trades?|lose|lost|won)\b/], ['news', /\b(news|cpi|ppi|jobs report|nfp|fomc|fed|releases?|calendar)\b/], ['flow', /\b(order ?flow|delta|buyers|sellers)\b/],
    ['move', /\b(vix|vxn|volatility|how (?:big|wide)|expected (?:move|range|day))\b/], ['levels', /\b(levels?|liquidity|magnets?)\b/], ['grade', /\b(brain (?:right|wrong)|forecasts?|was the brain)\b/], ['research', /\b(tested|rejected|research|backtests?|ideas?)\b/], ['clock', /\b(market (?:open|closed|hours)|session|when does the market)\b/], ['nq', /\b(nq|nasdaq)\b/], ['systems', /\b(pc|ninjatrader|bot running)\b/]];
  const h = T.find((x) => x[1].test(q)); return h ? h[0] : null;
}
