/* JARVIS, "every answer that has a shape gets one" (wave 12-25, lane visuals). A question in, a small exact picture out:
 *   { kind, title, unit, data, from, private? }      kinds: path, line, bars, day, compare, split, gauge, week, steps (docs/JARVIS_FULL.md)
 * Every number comes out of the site's own files or the live model (through now.js world(), so the PC's fresh report wins there too), never out
 * of the answer's words and never from a model. The number is not in a file = null: no picture is better than a guessed one.
 *   visualFor(question, reply, sources?) -> Promise<visual | null>     sources = { get, now, live, storage } (tests) or nothing (the page)
 *   followUps(question, reply) -> up to 3 next questions JARVIS can answer
 *   createVisuals(sources) -> { visualFor, followUps, show(topic, kind) }        createVisualsPack(sources) -> the AI's show_visual tool
 *   toFigure(visual) -> what renaissance/jarvis-mind.js draws today ({ kind: 'ring' | 'bars' | 'text' }), or null
 *   draw(canvas, visual, { theme: 'dark' | 'light' | 'jarvis', width? }) -> { w, h, text }  the 2D picture; layout(visual, width) = the same as plain marks
 *   describe(visual) -> the same numbers as one plain sentence (screen readers, the AI)
 *   visual.data.holo = { kind, data }: a richer shape for the same numbers (tower, map, net, surface, funnel, candles, timeline; jarvis/viz/holo.js draws it).
 *     Safe to ignore: kind + data are always whole by themselves, so an older drawer shows its own picture.
 * On top of the contract (safe to ignore): compare items may carry low (tight) and also (the bad market's number, named in data.key); split
 * data may carry { label, also: { label, parts } }: both markets are always there, never only the good one.
 * PRIVATE: the Planner's pictures have private: true, stay on this phone, and the AI only gets "[shown to him]". Bills, mail, shifts: never drawn.
 * NQ is daily closes or older, never a live price. Read only. No outside host. ES2020, no lookbehind. Test: tests/test_jarvis_visuals.mjs. */
import { createNow, match as nowMatch, accountsIn, dayIn, dayName, etDay, oddsOf, safe, botStart } from './now.js?v=13';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), obj = (x) => (isObj(x) ? x : {}), arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null), r2 = (v) => Math.round(v * 100) / 100;
const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();
const cut = (s, n) => { const t = String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); return t.length > n ? t.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : t; };
const YMD = /^\d{4}-\d\d-\d\d$/;
/** MFFU's payout rules on a Builder 25K (docs/ACCOUNT_RULES.md; the test checks them against answers.js RULES) */
export const PAY = { firstAt: 1350, payMin: 250, maxAt: 2100, payMax: 1000, simPayouts: 5, tax: 0.3 };
/** where the towns are (the middle of each one's businesses in the leads file, degrees) */
const TOWNS = { Brunswick: [39.318, -77.623], Clarksburg: [39.229, -77.279], Columbia: [39.208, -76.843], Damascus: [39.288, -77.205], 'Ellicott City': [39.277, -76.82], Frederick: [39.417, -77.41], Gaithersburg: [39.127, -77.198], Germantown: [39.178, -77.259], Hagerstown: [39.641, -77.719], Middletown: [39.444, -77.545], 'Mount Airy': [39.366, -77.161], Rockville: [39.083, -77.14], Thurmont: [39.622, -77.411], Urbana: [39.329, -77.353], Walkersville: [39.484, -77.349], Westminster: [39.574, -76.989] };
const SHORT = { zlarior: '50K', atlas: 'ATLAS', fresh25: '25K #2', rapid1: 'Rapid', rapid2: 'Rapid #2' };
const WEEK_ID = { zlarior: 'z50k', atlas: 'atlas25', fresh25: 'z25k2', rapid1: 'rapid', rapid2: 'rapid2' };

/* ------------------------------------------------------------------------------------------------ numbers and days as words */
export function fmt(v, unit) {
  const n = num(v); if (n == null) return '-';
  const a = Math.abs(r2(n)), s = a.toLocaleString('en-US', Number.isInteger(a) ? {} : { minimumFractionDigits: unit === '$' ? 2 : 0, maximumFractionDigits: 2 }), m = n < 0 && a ? '-' : '';
  return unit === '$' ? `${m}$${s}` : unit === '%' ? `${m}${s}%` : m + s;
}
const hm12 = (s) => { const m = /^(\d{1,2}):(\d{2})/.exec(String(s || '')); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'}` : ''; };
const minOf = (s) => { const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || '')); return m ? +m[1] * 60 + +m[2] : null; };
const hmET = (ms) => new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(ms));
const md = (ymd) => dayName(ymd).replace(/^\S+ /, '');
const daysApart = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
const plus = (ymd, n) => new Date(Date.parse(ymd + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10);

/* ------------------------------------------------------------------------------------------------ what he asked: a topic (instant, no data) */
const N = (q) => ' ' + String(q || '').toLowerCase().replace(/[’']/g, '').replace(/#\s*/g, ' #').replace(/[^a-z0-9$#%&/.,-]+/g, ' ').replace(/[.,?]+(\s|$)/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
/* never a picture: his private things (the Planner has its own topic), and changes */
const NEVER = /\b(bills?|rent|subscriptions?|e-?mails?|gmail|unread|inbox|birthdays?|anniversar\w+|shifts?|passcode|password|gym|weather)\b|^ (please )?(add|create|delete|remove|cancel|remind|remember|note|move|rename|log|save|mark) /;
const LINEQ = /\b(over time|history|trend|trending|lately|chart|graph|(last|past) (\d+ )?(days|weeks|months?)|this month|been doing)\b/;
const CO = /\b(nvidia|nvda|microsoft|msft|apple|aapl|amazon|amzn|broadcom|avgo|meta|google|googl|alphabet|tesla|tsla)\b/;
const REL = [['cpi', /\b(cpi|inflation)\b/], ['nfp', /\b(nfp|jobs report|payrolls?)\b/], ['ppi', /\bppi\b/], ['fomc_pc', /\bpress conference\b/], ['fomc', /\b(fomc|fed)\b/], ['claims', /\bclaims\b/], ['ism_s', /\bism services\b/], ['ism_m', /\bism\b/]];
/** the maths he asks for: "90% of $250", "15% tip on $40", "20% off $153", "what percent of 1,000 is 274", "split $900 3 ways" */
export function mathsIn(q0) {
  const q = N(q0).replace(/\bpercent\b/g, '%').replace(/(\d) %/g, '$1%').replace(/(\d),(?=\d{3}\b)/g, '$1'), D = '\\$ ?', n = '(\\d+(?:\\.\\d+)?)', money = /\$|\bdollars?\b|\bbucks\b|\btip\b/.test(q); let m;
  if ((m = new RegExp(` ${n}% tip (?:on|of) (?:a |the )?(?:${D})?${n} `).exec(q)) && +m[2] > 0) return { type: 'tip', p: +m[1], of: +m[2], money };
  if ((m = new RegExp(` ${n}% off (?:of )?(?:a |the )?(?:${D})?${n} `).exec(q)) && +m[2] > 0 && +m[1] <= 100) return { type: 'off', p: +m[1], of: +m[2], money };
  if ((m = new RegExp(` ${n}% of (?:a |the )?(?:${D})?${n} `).exec(q)) && +m[2] > 0 && +m[1] <= 100) return { type: 'of', p: +m[1], of: +m[2], money };
  if ((m = new RegExp(` what (?:%|part) of (?:${D})?${n} is (?:${D})?${n} `).exec(q)) && +m[1] > 0 && +m[2] <= +m[1]) return { type: 'part', a: +m[2], of: +m[1], money };
  if ((m = new RegExp(` (?:${D})?${n} is what (?:%|part) of (?:${D})?${n} `).exec(q)) && +m[2] > 0 && +m[1] <= +m[2]) return { type: 'part', a: +m[1], of: +m[2], money };
  if ((m = new RegExp(` (?:split|divide) (?:${D})?${n} (?:in |into |between |among |by )?(\\d+)(?: ways| people| parts| of us)? $`).exec(q)) && +m[2] > 1 && +m[2] <= 6 && +m[1] > 0) return { type: 'share', of: +m[1], n: +m[2], money };
  return null;
}
const BY_INTENT = { n_acct: 'accounts', n_danger: 'accounts', n_payout: 'payout', n_odds: 'odds', n_keep: 'clocks', n_next: 'next', n_pause: 'next', n_today: 'today', n_cut: 'cut', c_gamma: 'gamma', c_rates: 'curve', c_earnings: 'earnings',
  c_news: 'news', c_liquidity: 'levels', c_twins: 'twins', c_dayplan: 'range', c_grade: 'brain', c_plan: 'plan', c_clock: 'clocks', c_intermarket: 'regime' };
/** a question (+ the reply's intent when the words alone do not say it) -> { t: topic, ... } | null */
export function topicOf(q0, reply) {
  const q = N(q0), h = (re) => re.test(q), ks = accountsIn(q0), M = mathsIn(q0); if (q.trim().length < 2) return null;
  if (M) return { t: 'maths', m: M };
  const nm = nowMatch(q0); if (nm === 'hands' || nm === 'buy' || nm === 'yest' && !h(/\bbrain\b/) || h(NEVER)) return null;
  const line = h(LINEQ);
  if (h(/\bcandle(s|stick\w*)?\b|\b(nq|nasdaq) (5|five) ?-?min\w*\b|\b(last|latest) (nq )?session\b/)) return { t: 'candles' };
  if (h(/\b(pipeline|funnel)\b/)) return { t: 'funnel' };
  if (h(/\b(price|prices|cost|costs|charge|deposit|fee|how much)\b/) && h(/\b(web ?-?sites?|sites?|agency|call eng\w*|care plan|starter|missed call|ai employee|packages?|offers?)\b/) && !h(/\b(caller|kalshi|page|my|leads?|did)\b/)) return { t: 'prices' };
  if (h(/\b(brain|notes|knowledge) (map|network|galaxy|graph)\b|\bhow (big|much) (is|does) (your|the|my) (brain|knowledge|memory)\b|\b(what|how much) do you know\b|\bhow many notes\b/) && !h(/\bknow about\b/)) return { t: 'net' };
  if (h(/\b(range|nq|day|moves?)\b/) && h(/\b(hour by hour|by (the )?hour|each hour|through the day|by weekday|which weekday|each weekday|what weekday|day of the week)\b/)) return { t: 'hours' };
  if (h(/\b(yields?|curve|rates)\b/) && h(/\b(surface|landscape|terrain|3d|over the year|this year|past year|last year)\b/)) return { t: 'curve', year: true };
  if (h(/\b(my|the|on|open) (planner|calendar|agenda|schedule|tasks?|to-?dos?)\b|^ (planner|tasks?|to-?dos?|agenda) |\bwhat tasks\b|\bon my plate\b/) && !h(/\b(news|earnings|fed|economic)\b/)) return { t: h(/\b(tasks?|to-?dos?|plate)\b/) ? 'tasks' : 'planner' };
  if (nm === 'cut' || h(/\bpayout (split|cut)\b|^ (my )?cut /)) return { t: 'cut' };
  if (h(/\b(dix|dark ?-?pools?)\b/)) return { t: 'dix', line };
  if (h(/\b(gamma|gex)\b/)) return { t: 'gamma', line: line || h(/\b(streak|days)\b/) };
  if (h(/\bvxn\b/) || (h(/\bvolatility\b|\bhow (wild|calm|volatile)\b/) && !h(/\bvix\b/))) return { t: 'vxn', line };
  if (h(/\bvix\b/)) return { t: 'vix', line };
  if (h(/\b(2 ?s? ?-?(and |vs )?10 ?s?|yield) (gap|spread)\b|\bflatten\w*|\binver(ted|sion)\b/)) return { t: 'yield', col: 'gap' };
  let m = /\b(2|10|30|two|ten|thirty) ?-?(?:year|yr)s?\b/.exec(q); if (m) return { t: 'yield', col: { 2: '2 Yr', two: '2 Yr', 10: '10 Yr', ten: '10 Yr', 30: '30 Yr', thirty: '30 Yr' }[m[1]] };
  if (h(/\b(yields?|curve|treasur\w+|t ?-?bills?|interest rates?|bond market)\b/)) return { t: 'curve' };
  if (!h(/\b(my|agency) earnings\b/) && (h(/\bearnings\b/) || (h(CO) && h(/\b(report|reports|move|moves|results)\b/)))) return { t: h(/\b(when|next|date|dates|calendar|season)\b/) ? 'earnings_dates' : 'earnings' };
  const rel = (REL.find((x) => h(x[1])) || [])[0];
  if (h(/\b(move|moves|reaction|reactions|swing|swings|react|reacts|jump)\b/) && (rel || h(/\b(news|release|releases|data)\b/))) return { t: 'news', rel };
  if (h(/\b(news|releases?|econom\w+ calendar|fomc|fed (meeting|day|decision|meet|meets|next)|nfp|jobs (report|number)|cpi|ppi)\b/) && !dayIn(q0, '2026-01-01')) return { t: 'news_next', rel };
  if (h(/\b(liquidity|stop pools?|magnets?|key levels|(nq|price) levels?|fair ?-?value gaps?)\b|^ levels? /) && !h(/\bwhat (is|are) (a |an |the )?(liquidity|value area|fair)\b/)) return { t: 'levels' };
  if (h(/\b(twins?|look ?-?alikes?|days like (this|today))\b/)) return { t: 'twins' };
  if (h(/\b(regime|trend day|rotation|trend or)\b/)) return { t: 'regime' };
  if (h(/\b(how (big|wide) .*\b(day|range|move)|expected (range|move|day)|day plan|day range|range today)\b/)) return { t: 'range' };
  if (h(/\b(research|test|tests|tested|rejected|ideas|backtests?|experiments?|write-?ups?)\b/)) return { t: 'research', fam: h(/\batlas\b/) ? 'atlas' : h(/\b(lit|zlarior)\b/) ? 'lit' : h(/\bkalshi\b/) ? 'kalshi' : '' };
  if (h(/\bbrain\b/) && h(/\b(right|wrong|score|grade|did|calls?|accurate)\b/) || h(/\b(forecasts?|predictions?) (right|accurate)\b|\baccurate .*\b(forecasts?|predictions?)\b/)) return { t: 'brain' };
  if (h(/\bleads?\b/) && h(/\b(towns?|cities|where|by|how many|leads|map)\b/)) return { t: 'leads' };
  if (h(/\bkalshi\b/)) return null;
  if (h(/\bmoney plan\b|\bplan\b.*\b(money|months?|make|market)\b|\b(6|six) ?-?months?\b|\bhow much (will|could|can|should|would) (i|we) (make|earn|get)\b/)) return { t: 'plan', by: h(/\b(by month|each month|months|per month by|month by month)\b/) && !h(/\b6 ?-?months?\b/) ? 'month' : h(/\baccounts?\b/) ? 'account' : 'market' };
  if (h(/\bpayout (steps|plan|path|road)\b|\b(steps|road|how) .*\bpayouts?\b|\bafter the first payout\b/) && !h(/\b(far|close|long|soon|likely|odds)\b/)) return { t: 'payout', steps: true };
  if (nm === 'odds' || h(/^ odds /)) return { t: 'odds', ks: ks.length ? ks : h(/\b(payouts?|pays?|paid)\b/) ? ['atlas'] : [] };
  const wk = h(/\bweeks?\b/), pnl = h(/\b(p&l|pnl|profits?|make|made|lose|lost|did|do|doing|went|go|trades?|traded|results?|bots?|review|won)\b/);
  if (h(/\b(nq|nasdaq|es|s&p)\b/) && !ks.length && !h(/\bbots?\b/)) return h(/\b(range|ranges|big|size|volatile)\b/) ? { t: 'nqrange' } : { t: 'nq', es: !h(/\b(nq|nasdaq)\b/), week: wk };
  if (h(/\b(last|past) (\d+|few|four|three|couple) (of )?weeks\b|\bweeks\b|\bweek by week\b|\bby week\b|\bthis month\b/) && (pnl || h(/\bweeks?\b/))) return { t: 'weeks', ks };
  if (wk && (pnl || h(/\bweek /)) && !h(/\bnext week\b/)) return ks.length ? { t: 'weeks', ks } : { t: 'week', last: h(/\b(last|previous) week\b/), by: h(/\b(accounts?|each|per)\b/) };
  if (nm === 'trades') return { t: 'week' };
  if (nm === 'keep' || h(/\b(7|seven) ?-?days? (clocks?|rule)\b|\bclocks?\b|\b(need|needs|must|has|have) (to|a) trade\b/)) return { t: 'clocks', ks };
  if (nm === 'payout' || h(/\bfirst payout\b|^ payouts? /)) return { t: 'payout', ks };
  const d = dayIn(q0, '2026-01-01'); if (d && (nm === 'day' || h(/\b(what|whats|happens|happening|on|anything|day|look)\b/) || q.trim().split(' ').length < 4)) return { t: 'day', q: q0 };
  if (nm === 'today' || h(/\btoday\b/) && h(/\b(what|whats|look|day|happening|schedule|marks?)\b/) || h(/^ today /)) return { t: 'today' };
  if (nm === 'next' || nm === 'pause' || h(/\b(next|coming|key) dates?\b|\bnext steps\b|\btimeline\b|\bwhat(s| is) (coming|ahead)\b/)) return { t: 'next' };
  if (nm === 'danger') return { t: 'accounts', ks, tight: true };
  if (nm === 'acct' || ks.length && h(/\b(balance|room|floor|pass|passing|status|doing|how|need|needs|left|goal|target|far|account)\b/) || ks.length && q.trim().split(' ').length < 4 || h(/\b(accounts|floors?|drawdown|room left|the rapids|(two|both) rapids|which (ones|accounts?) (are|is) safe)\b/)) return { t: h(/\b(pass|passing|to go|target)\b/) && !(ks.length === 1) ? 'pass' : 'accounts', ks, close: h(/\bclosest\b/) };
  const it = BY_INTENT[String(obj(reply).intent || '')]; if (!it) return null;
  return { t: it, ks: ks.length ? ks : accountsIn(String(obj(reply).text || '').split('\n')[0]).slice(0, 1) };
}

/* the picture must show what the words say: [topic it would be, words in the answer, the topic to show instead ('' = none)]. First hit wins */
const SAYS = [[/./, /^I (find no|do not have|can't place orders)\b|\b6-month chance\b|^The chance of no payout\b|\bsetups turned down\b/, ''], [/^(accounts|payout)$/, /\breal prices?\b|\bpurchases you confirmed\b|\brisk up to\b|\bcosts \$|\byou keep \d+%, so\b|^\d+ hours after\b/, ''], [/^(accounts|payout)$/, /\bneeds? (a|one) trade by\b|\bwith no trade by\b|\b7-day rule\b/, 'clocks'], [/^earnings$/, /\breports around\b/, 'earnings_dates'], [/^odds$/, /\bovernight (high|low) taken\b/i, ''], [/^accounts$/, /\bin 100\b.*\bin 100\b/, 'odds'],
  [/^day$/, /^That is not in your files\b/, ''], [/^(day|accounts|payout|today)$/, /^(All accounts together|The [\w# ]+ account|Each account) .*?\bon [A-Z][a-z]{2} [A-Z][a-z]{2} \d+:/, 'week'], [/^accounts$/, /^drawdown:|\bat (the )?most\b|\bis allowed\b|\bbuffer\b/, ''], [/^payout$/, /\blets you hold\b|\byours to keep\b|\bstays in the account\b/, ''],
  [/^odds$/, /\bshock day\b/, ''], [/^week$/, /\bhigh is\b|\bcarries no levels\b/, ''], [/^week$/, /\bweek of .*\bweek of\b/, 'weeks'], [/^nq$/, /\breports; it went\b/, 'earnings'], [/^nq$/, /^NQ ran\b/, 'nqrange'], [/^week$/, /\b7 (calendar )?days\b.*\bclose\b/, 'clocks'], [/^research$/, /^Yes, on "/, ''], [/^nqrange$/, /\bof the NQ\b/, ''], [/^nq$/, /^NQ was last at\b|^NQ on \w+ \w+ \d+: (close|high|low)/, 'candles'], [/^nq$/, /^On .{2,30}, NQ usually moves\b/, 'news'], [/^next$/, /^Restart\b/, ''], [/^news/, /^Core CPI\b/, ''], [/^news$/, /^The Fed's range\b/, 'curve'], [/^nq$/, /^After [\w ]+'s report\b/, 'earnings'], [/^nq$/, /\bby the VXN\b/, 'vxn'], [/^nq$/, /^NQ vs ES\b|\bhigh is\b|\blow is\b|^POC\b|\bmarket (is )?closed\b/, ''], [/^(next|today)$/, /\bfull \$1,000\b/, 'payout'],
  [/^levels$/, /\bthree-candle\b/, ''], [/^news_next$/, /^No news-day trade|\bdo not stop\b|^CPI: \d/, '']];
function agree(T, text) {
  const x = String(text || '').replace(/\s+/g, ' '), s = x && SAYS.find((r) => r[0].test(T.t) && r[1].test(x)), t = s ? s[2] && { ...T, t: s[2] } : T; if (!t || !x) return t || null;
  if (/^(next|today)$/.test(T.t) && t.t === 'payout') return { t: 'payout', steps: true };
  if (t.t === 'news' && T.t === 'nq') return { ...t, rel: (REL.find((r) => r[1].test(N(x.split(',')[0]))) || [])[0] }; const on = /^NQ on (\w+ \w+ \d+): (?:close|high|low)/.exec(x); if (on && t.t === 'candles') return { ...t, day: on[1] };
  if (/^(accounts|payout)$/.test(t.t) && /^\d accounts\b/.test(x)) return { t: 'accounts', ks: [] }; const who = accountsIn(x.split(/: | (?:needs|is at|can|has|at) /)[0]); if (t.t === 'odds' && who.length === 1 && arr(t.ks).length < 2) return { ...t, ks: who }; if (/^(accounts|payout|clocks)$/.test(t.t) && !t.steps && who.length === 1 && arr(t.ks).length === 1 && who[0] !== t.ks[0]) return { t: t.t === 'clocks' ? 'clocks' : 'accounts', ks: who };
  const od = /\bon [A-Z][a-z]{2} ([A-Z][a-z]{2} \d+):/.exec(x); if (od && /^The /.test(x)) return { t: 'weeks', ks: accountsIn(x.slice(0, od.index)).slice(0, 1) }; if (od && t.t === 'week') return { t: 'week', on: od[1], by: /^Each account\b/.test(x) ? 0 : t.by };
  const w = /\b[Ww]eek of ([A-Z][a-z]{2} \d{1,2})\b/.exec(x); if (w && t.t === 'week') return { ...t, of: w[1] };
  if (/^(accounts|payout)$/.test(t.t) && !t.steps && arr(t.ks).length === 1 && /^[^.]*(\bof room left of\b|\bcan lose \$|'s floor is\b|\bends if it touches\b)/.test(x)) return { ...t, t: 'accounts', room: true };
  return t;
}

/* ------------------------------------------------------------------------------------------------ the pictures */
export function createVisuals(sources) {
  const o = obj(sources), now = typeof o.now === 'function' ? o.now : () => Date.now(), cache = {};
  const get = typeof o.get === 'function' ? o.get : (path) => {
    const c = cache[path]; if (c && Date.now() - c.at < 60e3) return c.p;
    const p = (async () => { let tm = 0; try { const a = typeof AbortController === 'function' ? new AbortController() : null; if (a) tm = setTimeout(() => a.abort(), 6000); const r = await fetch(SITE + path + '?t=' + Math.floor(Date.now() / 60e3), { cache: 'no-store', signal: a ? a.signal : undefined }); return r.ok ? await r.json() : null; } catch (_) { return null; } finally { clearTimeout(tm); } })();
    cache[path] = { at: Date.now(), p }; p.then((v) => { if (!v) delete cache[path]; }); return p;
  };
  const NOW = createNow({ ...o, get, now });
  const storage = () => { try { return o.storage !== undefined ? o.storage : typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } };
  const today = () => etDay(now());
  /* source + age: 'Gamma field · Thu Dec 24' (+ ' · 5 days old' from 2 days on). A file without a readable date says so. */
  function from(label, when) {
    let ymd = '', at = '';
    if (num(when) != null) { ymd = etDay(when * 1000); at = `, ${hm12(hmET(when * 1000))} ET`; } else ymd = (/^\d{4}-\d\d-\d\d/.exec(String(when || '')) || [''])[0];
    if (!ymd) return `${label} · no date in the file`;
    const n = daysApart(ymd, today()); return `${label} · ${dayName(ymd)}${at}${n > 1 ? ` · ${n} days old` : ''}`;
  }
  const acctFrom = (W) => (W.acct ? 'The PC, live · now' : from("The PC's last report", W.t0));
  const goalsFrom = (W) => from('Goals page', W.goals.updated);
  const V = (kind, title, unit, data, src, more) => { const { holo, ...m } = more || {}; return { kind, title, unit, data: holo ? { ...data, holo } : data, from: src, ...m }; };
  const G = {};                                                            // topic -> builder(topic, want, W, reply)
  const world = () => NOW.world();

  /* ---------------------------------------------------------------- the accounts */
  const startOf = (r) => (r.funded ? 0 : r.max === 2000 ? 50000 : 25000);
  function pathOf(r, src) {
    if (!r || num(r.bal) == null || num(r.go) == null) return null;
    const goal = r.funded ? PAY.firstAt : r2(r.bal + r.go), d = { start: startOf(r), now: r2(r.bal), goal }; if (r.room != null) d.floor = r2(r.bal - r.room);
    const go = r2(Math.max(0, r.go));
    return V('path', r.funded ? (go ? `${SHORT[r.key]}: ${fmt(go, '$')} to its first payout` : `${SHORT[r.key]}: at the first payout mark`) : `${r.name}: ${fmt(go, '$')} to pass`, '$', d, src);
  }
  const roomOf = (rows, src) => { const L = rows.filter((r) => r.room != null && r.max); return L.length ? V('compare', L.length > 1 ? 'Room left on each account' : `${L[0].name}: room left`, '$', { items: L.map((r) => ({ name: r.name, value: r2(r.room), max: r.max, ...(r.room / r.max < 0.35 ? { low: true } : {}) })) }, src) : null; };
  const goOf = (rows, src) => { const L = rows.filter((r) => !r.funded && r.go != null).sort((a, b) => a.go - b.go); return L.length ? V('bars', 'Still to make before each eval passes', '$', { items: L.map((r) => [r.name, r2(r.go)]) }, src) : null; };
  const some = (W, ks) => (arr(ks).length ? W.rows.filter((r) => ks.includes(r.key)) : W.rows);
  G.accounts = async (T, want) => {
    const W = await world(), L = some(W, T.ks).slice(), one = arr(T.ks).length === 1 ? L[0] : null; if (T.tight) L.sort((a, b) => a.room / a.max - b.room / b.max);
    if (one && !T.tight && !T.room && want !== 'compare' && want !== 'bars') return pathOf(one, acctFrom(W));
    return want === 'bars' ? goOf(L, acctFrom(W)) : roomOf(L, acctFrom(W));
  };
  /* closest to passing = the biggest part of its own way done (now.js picks it the same way), not the fewest dollars */
  const doneOf = (rows, src) => { const L = rows.filter((r) => !r.funded && r.go != null && num(r.bal) != null).map((r) => ({ name: r.name, value: r2(r.bal - startOf(r)), max: r2(r.bal + r.go - startOf(r)) })).filter((x) => x.max > 0).sort((a, b) => b.value / b.max - a.value / a.max); return L.length ? V('compare', 'Made so far of what each eval needs', '$', { items: L }, src) : null; };
  G.pass = async (T, want) => { const W = await world(), L = some(W, T.ks); return want === 'compare' || T.close && want !== 'bars' ? doneOf(L, acctFrom(W)) : goOf(L, acctFrom(W)); };
  G.payout = async (T, want) => {
    const W = await world(), k = arr(T.ks).length === 1 ? T.ks[0] : 'atlas', r = W.rows.find((x) => x.key === k); if (!r) return null;
    if (!(T.steps && !want) && want !== 'steps') return pathOf(r, acctFrom(W));
    if (!r.funded || r.max !== 1000) return null;                          // the steps on file are the Builder 25K's
    const p = arr(W.goals.ladder).find((x) => isObj(x) && x.id === 'atlas_funded' && x.status === 'done');
    return V('steps', 'ATLAS: the way to its payouts', '', { items: [...(p ? [{ t: `Passed the eval, funded (${md(p.date)})`, done: true }] : []),
      { t: `${fmt(PAY.firstAt, '$')} profit (now ${fmt(r2(r.bal), '$')})`, done: r.bal >= PAY.firstAt }, { t: `First payout: ${fmt(PAY.payMin, '$')}`, done: false },
      { t: `${fmt(PAY.maxAt, '$')} profit: ask for the ${fmt(PAY.payMax, '$')} maximum`, done: false }, { t: `${PAY.simPayouts} payouts, then MFFU moves it to live`, done: false }] }, acctFrom(W));
  };
  G.cut = async (T, want, _, q) => {
    const A = obj(await get('business/accounts.json')), rapid = /\brapid/i.test(q), row = arr(A.rules).filter(Array.isArray).find((x) => x[0] === (rapid ? 'Rapid EOD 25K' : 'Builder 25K')), big = arr(A.rules).filter(Array.isArray).find((x) => x[0] === 'Builder 50K');
    const m = /keep (\d+)%/.exec(String(row && row[1])) || (!rapid && /keep (\d+)%/.exec(String(big && big[1]))); if (!m) return null;      // "same rules at half the size"
    const a = /\$ ?(\d[\d,]*(?:\.\d+)?)/.exec(q), of = a ? +a[1].replace(/,/g, '') : rapid ? null : PAY.payMin; if (!of) return null;
    const mine = r2(of * m[1] / 100), tax = r2(mine * PAY.tax);
    return V('split', `A ${fmt(of, '$')} payout: ${fmt(mine, '$')} is yours, ${fmt(tax, '$')} of it for tax`, '$', { parts: [['Yours after tax', r2(mine - tax)], ['Tax pot (30%)', tax], ['MFFU keeps', r2(of - mine)]] }, from('MFFU rules on file', A.updated));
  };

  /* ---------------------------------------------------------------- the January odds, always both markets */
  G.odds = async (T, want) => {
    const W = await world(), ks = arr(T.ks).length ? T.ks : W.rows.map((r) => r.key), L = ks.map((k) => ({ k, x: oddsOf(W.goals, k), r: W.rows.find((r) => r.key === k) })).filter((x) => x.x);
    if (!L.length) return null; const by = L[0].x.by;
    if (L.length === 1 && want !== 'compare') {
      const { k, x } = L[0], win = k === 'atlas' ? 'First payout' : 'Passes', parts = (g, l) => [[win, g], ...(l != null ? [[k === 'atlas' ? 'Lost first' : 'Lost or too low', l], ['Still going', 100 - g - l]] : [['Not by then', 100 - g]])];
      if (x.good + (x.lostGood || 0) > 100 || x.bad + (x.lostBad || 0) > 100) return null;
      return V('split', `${SHORT[k]}, ${x.word} by ${x.by}: ${x.good} in 100, or ${x.bad} in a bad market`, 'in 100', { label: 'A market like 2026', parts: parts(x.good, x.lostGood), also: { label: 'A market like 2021-25', parts: parts(x.bad, x.lostBad) } }, goalsFrom(W));
    }
    return V('compare', `Chance by ${by}`, 'in 100', { items: L.map(({ k, x, r }) => ({ name: `${r ? r.name : SHORT[k]}: ${x.word}`, value: x.good, max: 100, also: x.bad })), key: ['a market like 2026', 'one like 2021-25'] }, goalsFrom(W));
  };

  /* ---------------------------------------------------------------- days, weeks, clocks */
  const reviewFrom = (R) => from('Week review', num(R.built_t) || R.built);
  const DAYV = (d, t) => (d.state === 'closed' ? [null, 'closed'] : d.d > t || d.state === 'future' || num(d.usd) == null ? [null, ''] : [r2(d.usd), fmt(d.usd, '$')]);
  G.week = async (T, want) => {
    const R = obj(await get('nq/week_review.json')), t = today(), mon = plus(t, -((new Date(t + 'T12:00:00Z').getUTCDay() + 6) % 7)), key = T.last ? plus(mon, -7) : mon, w = arr(R.weeks).find((x) => isObj(x) && (T.on ? arr(x.days).some((d) => YMD.test(obj(d).d) && md(d.d) === T.on) : T.of ? md(x.key) === T.of : x.key === key)); if (!w) return null;
    if (T.by || want === 'bars') { const rows = arr(w.accounts).filter((a) => isObj(a) && num(a.usd) != null && (a.usd || Object.values(WEEK_ID).includes(a.id))); return rows.length ? V('bars', `Each account, ${w.label}`, '$', { items: rows.map((a) => [a.name, r2(a.usd)]) }, reviewFrom(R)) : null; }
    const days = arr(w.days).filter((d) => isObj(d) && YMD.test(d.d)).map((d) => { const [v, label] = DAYV(d, t); return { d: d.dow, v, label }; }); if (!days.some((d) => d.v != null)) return null;
    return V('week', `The bots, ${w.label}: ${fmt(obj(w.totals).usd, '$')}`, '$', { days, total: num(obj(w.totals).usd) }, reviewFrom(R));
  };
  G.weeks = async (T) => {
    const R = obj(await get('nq/week_review.json')), k = arr(T.ks).length === 1 ? T.ks[0] : null; if (arr(T.ks).length > 1) return null;
    const L = arr(R.weeks).filter((w) => isObj(w) && YMD.test(w.key)).sort((a, b) => a.key.localeCompare(b.key)).map((w) => [`Week of ${md(w.key)}`, k ? num(obj(arr(w.accounts).find((a) => obj(a).id === WEEK_ID[k])).usd) : num(obj(w.totals).usd)]).filter((x) => x[1] != null).map((x) => [x[0], r2(x[1])]);
    return L.length ? V('bars', `${k ? SHORT[k] : 'The bots'}, week by week`, '$', { items: L }, reviewFrom(R)) : null;
  };
  /* the real marks of one day, New York time: big releases, the exchange's hours, the plan's own times */
  async function marksOf(ymd, W) {
    const [E, R] = await Promise.all([get('nq/hubs/events.json'), get('nq/week_review.json')]), M = [], add = (t, label, top) => { if (minOf(t) != null && !M.some((x) => x.t === t && (x.label === label || x.label.slice(0, 4) === label.slice(0, 4)))) M.push(top ? { t, label, top } : { t, label }); };
    arr(W.news).concat(arr(obj(E).events)).filter((e) => isObj(e) && e.date === ymd).forEach((e) => add(String(e.time), cut(e.title, 40)));
    const w0 = arr(obj(R).weeks), cal = w0.flatMap((w) => arr(obj(w).days)).concat(w0.flatMap((w) => arr(obj(obj(w).next).days))).find((d) => isObj(d) && d.d === ymd), closed = !!cal && cal.state === 'closed', early = cal && /(\d\d:\d\d) ET/.exec(String(cal.note || ''));
    if (cal && !closed) { add('09:30', 'US stocks open'); if (early) add(early[1], 'Futures stop early'); else add('16:00', 'US stocks close'); }
    const t24 = (s) => { const m = /(\d{1,2})(?::(\d\d))? ([AP])M ET/.exec(s); return m ? `${String((+m[1] % 12) + (m[3] === 'P' ? 12 : 0)).padStart(2, '0')}:${m[2] || '00'}` : ''; };
    for (const x of W.week) {
      const keep = /keep-alive|7 days/i.test(`${x.what} ${x.why}`), a = /\bbefore \d{1,2}(:\d\d)? [AP]M ET/.exec(String(x.what)), b = /\b([A-Z][a-z]{2} [A-Z][a-z]{2} \d{1,2}) at (\d{1,2}:\d\d [AP]M ET)/.exec(String(x.why)), c = !a && /\bby (?:[A-Z][a-z]+ )?(\d{1,2}(?::\d\d)? [AP]M ET)/.exec(String(x.what));
      if (x.date === ymd && a && keep) { add(t24(botStart(a[0]).at), 'Keep-alive: start the bot by now', true); add(t24(a[0]), 'Keep-alive: the last moment to start the bot'); }
      if (x.date === ymd && c && keep) add(t24(c[1]), 'Keep-alive: PC and bot on by now', true);      // the plan words it both ways
      if (keep && b && b[1] === dayName(ymd)) add(t24(b[2]), 'Keep-alive trade, by the bot itself');
    }
    return { closed, marks: M.sort((a, b) => a.t.localeCompare(b.t)) };
  }
  const planItems = async (W, ymd) => { const n = await NOW.night(); return n.dates.filter((d) => !ymd || d.day === dayName(ymd)).map((d) => ({ t: cut(`${ymd ? '' : d.day + ': '}${d.t}`, 110), done: false })); };
  async function dayPic(ymd) {
    const W = await world(), x = await marksOf(ymd, W), isT = ymd === W.today;
    if (x.marks.length) return V('day', `${isT ? 'Today, ' : ''}${dayName(ymd)} (ET)`, 'ET', { now: isT ? hmET(W.t) : null, marks: x.marks }, from('Goals page, news calendar, exchange hours', W.goals.updated));
    const it = await planItems(W, ymd); return it.length ? V('steps', dayName(ymd), '', { items: it }, goalsFrom(W)) : null;
  }
  /* 'Mon Dec 28: a trade on ATLAS' lines as gates on a road, each at its true number of days; one line without a real day = no road */
  const road = (L) => { const t = today(), items = L.map((s) => { const m = /^([A-Z][a-z]{2} [A-Z][a-z]{2} \d{1,2})(?:, (\d{1,2}:\d\d [AP]M))?: (.+)$/.exec(s); if (!m) return null; for (let n = 0; n < 200; n++) if (dayName(plus(t, n)) === m[1]) return { day: m[1] + (m[2] ? ', ' + m[2] : ''), t: m[3], n }; return null; }); return items.length && items.every(Boolean) ? { holo: { kind: 'timeline', data: { items } } } : {}; };
  G.day = async (T) => { const d = dayIn(T.q, today()); return d ? dayPic(d) : null; };
  G.next = async () => { const W = await world(), it = await planItems(W); return it.length ? V('steps', 'What is next', '', { items: it }, goalsFrom(W), road(it.map((x) => x.t))) : null; };
  G.today = async (T, want) => { const W = await world(); if (want === 'steps') return G.next(); return (await marksOf(W.today, W)).marks.length ? dayPic(W.today) : G.next(); };
  G.clocks = async (T, want) => {
    const W = await world(), rx = arr(T.ks).length === 1 ? { zlarior: /50K/i, atlas: /ATLAS/i, fresh25: /^(?!Rapid).*#2/i, rapid1: /^Rapid(?!.*#2)/i, rapid2: /^Rapid.*#2/i }[T.ks[0]] : null;
    const day0 = (c) => { if (YMD.test(c.date)) return c.date; for (let i = 0; i < 15; i++) { const d = etDay(now() + i * 864e5); if (dayName(d) === c.day) return d; } return ''; };      // the plan's own words carry a day name only
    const L = W.clock.map((c) => ({ ...c, date: day0(c) })).filter((c) => c.date).map((c) => ({ ...c, names: rx ? c.names.filter((n) => rx.test(n)) : c.names })).filter((c) => c.names.length); if (!L.length) return null;
    if (want === 'day') return dayPic(L[0].date);
    const R = obj(await get('nq/week_review.json'));
    return V('steps', 'Last day to trade before MFFU can close it', '', { items: L.map((c) => ({ t: `${c.day}: ${c.names.join(', ')}`, done: false })) }, arr(R.weeks).some((x) => isObj(x) && arr(x.clock).length) ? reviewFrom(R) : goalsFrom(W), road(L.map((c) => `${c.day}: ${c.names.join(', ')}`)));
  };

  /* ---------------------------------------------------------------- the Planner: this phone only */
  async function planner(ymd) {
    const st = storage(); if (!st) return null; const read = (k) => { try { return JSON.parse(st.getItem(k) || 'null'); } catch (_) { return null; } };
    if (ymd === today()) { const s = read('planner.today.v1'); if (isObj(s) && s.day === ymd) return s; }
    const list = read('ren.planner.tasks'), raw = read('ren.planner.v2'); if (!Array.isArray(list) && !isObj(raw)) return null;
    try { const P = o.plancore || await import('../renaissance/plancore.js?v=7'), noon = Date.parse(`${ymd}T17:00:00Z`), s = P.todaySummary(P.normTasks(arr(list)), P.normState(raw), ymd === today() ? now() : noon); return isObj(s) && s.day === ymd ? s : null; } catch (_) { return null; }
  }
  const PRIV = { private: true }, PF = `Your Planner, on this ${typeof matchMedia === 'function' && !matchMedia('(max-width: 899px), (pointer: coarse)').matches ? 'computer' : 'phone'} · now`;
  G.planner = async (T, want, _, q) => {
    const d = dayIn(q, today()) || today(), s = await planner(d); if (!s) return null;
    const M = arr(s.events).filter((e) => isObj(e) && minOf(e.start) != null).map((e) => ({ t: e.start, label: cut(e.title, 40) })), it = arr(s.tasks).filter((x) => isObj(x) && x.title).map((x) => ({ t: cut(x.title, 80), done: !!x.done }));
    if (M.length && want !== 'steps') return V('day', `Your Planner, ${dayName(d)}`, 'ET', { now: d === today() ? hmET(now()) : null, marks: M.slice(0, 10) }, PF, PRIV);
    return it.length ? V('steps', `Your tasks, ${dayName(d)}`, '', { items: it.slice(0, 8) }, PF, PRIV) : null;
  };
  G.tasks = (T, want, _, q) => G.planner(T, want || 'steps', _, q);

  /* ---------------------------------------------------------------- the money plan: an estimate, the bad market always beside the good */
  G.plan = async (T, want) => {
    const P = obj(await get('business/plan.json')), R = obj(P.rows), W = await world(), src = from(`Money plan, ${W.paused ? 'made before the pause, ' : ''}${fmt(num(P.n) || 0)} test runs`, P.date), est = 'an estimate';
    const poor = num(obj(obj(obj(R.REF).fleet).four).cash_m), bad = poor != null ? ` (bad market: about ${fmt(poor, '$')} a month in all)` : '';
    if (T.by === 'month') { const L = arr(obj(obj(obj(R.H2).fleet).four).months).filter((m) => isObj(m) && num(m.cash_mean) != null); return L.length ? V('bars', `An estimate, 2026-like market: cash by month${bad}`, '$', { items: L.map((m) => [new Date(m.month + '-15T12:00:00Z').toLocaleDateString('en-US', { month: 'short', timeZone: 'UTC' }) + (num(m.sessions) && m.sessions < 15 ? ` (${m.sessions} days)` : ''), m.cash_mean]) }, src) : null; }
    if (T.by === 'account') { const A = obj(obj(R.H2).accounts), L = Object.keys(A).filter((k) => obj(P.names)[k] && num(A[k].cash_m) != null).map((k) => [P.names[k], A[k].cash_m]).sort((a, b) => b[1] - a[1]); return L.length ? V('bars', `An estimate, 2026-like market: cash a month${bad}`, '$', { items: L }, src) : null; }
    const L = [['H1', 'Like Jan-Jun 2026'], ['H2', 'Like Jul-Oct 2026'], ['REF', 'Like 2021-25']].map(([k, n]) => [n, num(obj(obj(obj(R[k]).fleet).four).cash_m)]);
    return L.every((x) => x[1] != null) ? V('bars', `Cash a month, by kind of market (${est})`, '$', { items: L }, src) : null;
  };

  /* ---------------------------------------------------------------- NQ days (closed days only) */
  G.nq = async (T) => { const D = obj(await get('nq/markets_daily.json')), rows = arr(obj(D[T.es ? 'es' : 'nq']).rows).filter((r) => Array.isArray(r) && YMD.test(r[0]) && num(r[4]) != null && r[0] <= today()).slice(T.week ? -6 : -30); if (rows.length < 2) return null; const z = rows[rows.length - 1];
    return V('line', `${T.es ? 'ES' : 'NQ'} daily closes to ${dayName(z[0])}`, 'points', { points: rows.map((r) => [md(r[0]), r[4]]) }, from('Daily closes, not live', z[0])); };
  /* the last recorded session of the NQ futures file in 15-minute candles: real opens, highs, lows and closes, added up three by three */
  G.candles = async (T) => {
    const F = obj(await get('nq/dataroom.json')), q = obj(F.nq5), K = ['t', 'o', 'h', 'l', 'c'], A = arr(q.t).map((_, i) => K.map((k) => num(arr(q[k])[i]))).filter((b) => b.every((x) => x != null)); if (A.length < 12) return null;
    const z = A[A.length - 1], day = etDay(z[0] * 1000); if (obj(T).day && obj(T).day !== dayName(day)) return null; const mi = (t) => minOf(hmET(t * 1000)), S = A.filter((b) => etDay(b[0] * 1000) === day && mi(b[0]) >= 510 && mi(b[0]) < 1020), by = new Map(); S.forEach((b) => { const k = Math.floor(b[0] / 900), x = by.get(k); if (!x) by.set(k, [hm12(hmET(k * 900e3)).replace(':00', ''), b[1], b[2], b[3], b[4]]); else { x[2] = Math.max(x[2], b[2]); x[3] = Math.min(x[3], b[3]); x[4] = b[4]; } });
    const bars = [...by.values()]; if (bars.length < 6) return null; return V('line', `NQ, ${dayName(day)}, 15 minutes`, 'points', { points: bars.map((b) => [b[0], b[4]]) }, from('NQ futures file, not live', z[0] + 300), { holo: { kind: 'candles', data: { bars, sub: `last at ${hm12(hmET((z[0] + 300) * 1000))}, not live` } } });
  };
  /* how much of its range NQ has usually made by each hour, for every weekday */
  G.hours = async () => {
    const F = obj(await get('nq/hubs/terrain.json')), L = arr(F.norms).filter((x) => isObj(x) && x.wd && num(x.med) != null && arr(x.by_hour).length > 20 && x.by_hour.every((y) => num(y) != null)); if (L.length < 3) return null; const top = L.reduce((a, b) => (b.med > a.med ? b : a)), xs = L[0].by_hour.map((_, i) => { const m = (18 + i + 1) % 24; return `${m % 12 || 12} ${m < 12 ? 'AM' : 'PM'}`; });
    return V('bars', 'NQ\'s usual range by weekday', 'points', { items: L.map((x) => [x.wd, x.med]) }, from('Terrain hub (median range of past days)', F.asof), L.every((x) => x.by_hour.length === xs.length) ? { holo: { kind: 'surface', data: { xs, rows: L.map((x) => [x.wd, x.by_hour]).reverse(), hero: fmt(top.med), sub: `points, a usual ${({ Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday' })[top.wd] || top.wd}` } } } : {});
  };
  G.net = async () => {
    const F = obj(await get('nq/hubs/brain_summary.json')), L = arr(F.areas).filter((x) => isObj(x) && x.label && num(x.n) != null), tot = L.reduce((a, x) => a + x.n, 0); if (L.length < 2 || tot !== F.total) return null;
    return V('bars', `What I have read: ${fmt(tot)} notes`, 'notes', { items: L.slice().sort((a, b) => b.n - a.n).map((x) => [String(x.label), x.n]) }, from('The brain', F.asof), { holo: { kind: 'net', data: { total: tot, per: 10, what: 'notes', items: L.map((x) => ({ name: String(x.label), v: x.n, ...(num(x.new7) ? { fresh: x.new7 } : {}) })) } } });
  };
  G.funnel = async () => {
    const [A, S] = await Promise.all([get('renaissance/agency_bot.json'), get('agency/leads/summary.json')]), P = obj(obj(A).pipeline), st = (id) => num(obj(arr(P.stages).find((x) => obj(x).id === id)).n), w = num(P.waiting), c = num(obj(obj(A).money).clients), items = [['Leads found', num(obj(S).n)], ['Drafts for your OK', w], ['Sent', st('sent')], ['Replied', st('replied')], ['Clients', c]]; if (items.some((x) => x[1] == null) || !items[0][1]) return null;
    return V('bars', c ? `From lead to client: ${fmt(c)} so far` : 'From lead to client: none yet', '', { items }, from('Agency bot', obj(A).day), { holo: { kind: 'funnel', data: { items } } });
  };
  G.nqrange = async () => { const D = obj(await get('nq/markets_daily.json')), rows = arr(obj(D.nq).rows).filter((r) => Array.isArray(r) && num(r[2]) != null && num(r[3]) != null).slice(-8); return rows.length < 2 ? null : V('bars', 'How far NQ travelled each day', 'points', { items: rows.map((r) => [dayName(r[0]), r2(r[2] - r[3])]) }, from('Daily NQ bars', rows[rows.length - 1][0])); };
  G.range = async () => { const f = obj(obj(await get('nq/hubs/dayplan.json'))), r = arr(f.today).find((x) => isObj(x) && /^NY RTH range/.test(String(x.k))), m = r && /^([\d,]+) pts.*?middle half ([\d,]+)-([\d,]+)/.exec(String(r.v)); if (!m) return null; const v = m.slice(1).map((x) => +x.replace(/,/g, '')), d = String(obj(f.plan).day || f.asof).slice(0, 10);
    return V('gauge', `Expected NQ day, ${dayName(d)}`, 'points', { value: v[0], min: v[1], max: v[2], words: 'The middle half of days like it' }, from('Day plan', f.asof)); };

  /* ---------------------------------------------------------------- volatility, gamma, rates */
  const span = (vals) => [Math.min(...vals), Math.max(...vals)];
  const vol = async (T, want, k, name, reply) => {
    const F = obj(await get('nq/hubs/vol.json')), rows = arr(obj(F.rings)[k]).filter((r) => Array.isArray(r) && num(r[1]) != null); if (rows.length < 2) return null; let z = rows[rows.length - 1];
    if (T.line && !want || want === 'line') return V('line', `${name}, the last ${rows.length} days`, '', { points: rows.map((r) => [md(r[0]), r[1]]) }, from('Volatility hub (CBOE closes)', z[0]));
    const said = rows.find((r) => String(obj(reply).text || '').includes(`${name}: ${r[1]} `)); if (said) z = said;       // the answer read an older close: the picture shows that same day
    const [min, max] = span(rows.map((r) => r[1])), L = obj(F.level), top = z === rows[rows.length - 1] && k === 'vxn' && L.word && num(L.pctl) != null;
    return V('gauge', `${name} at the close, ${dayName(z[0])}`, '', { value: z[1], min, max, words: top ? `${L.word[0].toUpperCase()}${L.word.slice(1)} for NQ: higher than ${L.pctl}% of days since 2021` : `Lowest and highest close of the last ${rows.length} days` }, from('Volatility hub (CBOE closes)', z[0]));
  };
  G.vix = (T, want, r) => vol(T, want, 'vix', 'VIX', r);
  G.vxn = (T, want, r) => vol(T, want, 'vxn', 'VXN', r);
  const gam = async (T, want, i) => {
    const F = obj(await get('nq/hubs/gamma.json')), k = i === 2 ? 100 : 1, rows = arr(F.rows).filter((r) => Array.isArray(r) && YMD.test(r[0]) && num(r[i]) != null), name = i === 2 ? 'Dark-pool buying (DIX)' : 'Dealer gamma', unit = i === 2 ? '%' : '$bn per 1% move'; if (rows.length < 2) return null; const z = rows[rows.length - 1];
    if (T.line && !want || want === 'line') { const L = rows.slice(-60); return V('line', `${name}, the last ${L.length} days`, unit, { points: L.map((r) => [md(r[0]), r2(r[i] * k)]) }, from('Gamma field', z[0])); }
    const [min, max] = span(rows.map((r) => r2(r[i] * k)));
    return V('gauge', `${name}, ${dayName(z[0])}`, unit, { value: r2(z[i] * k), min, max, words: i === 1 && obj(F.regime).say ? (z[i] >= 0 ? 'Dealers damp the moves' : 'Dealers make the moves bigger') : `Lowest and highest of ${rows.length} days` }, from('Gamma field', z[0]));
  };
  G.gamma = (T, want) => gam(T, want, 1);
  G.dix = (T, want) => gam(T, want, 2);
  G.curve = async (T) => { const F = obj(await get('nq/hubs/rates.json')), z = arr(F.curve)[arr(F.curve).length - 1], M = arr(F.mats); if (!Array.isArray(z) || z.length !== M.length + 1 || !z.slice(1).every((x) => num(x) != null)) return null; return V('line', `US yields by length, ${dayName(z[0])}`, '%', { points: M.map((m, i) => [String(m), z[i + 1]]) }, from('Rates & Fed (US Treasury)', z[0]), T.year ? yearOf(F, M) : {}); };
  /* the same curve over the year, one row about every three weeks, the newest in front */
  const yearOf = (F, M) => { const A = arr(F.curve).filter((r) => Array.isArray(r) && r.length === M.length + 1 && r.slice(1).every((x) => num(x) != null)), n = 14; if (A.length < 30) return {}; const R = Array.from({ length: n }, (_, i) => A[Math.round(i / (n - 1) * (A.length - 1))]), ten = M.indexOf('10 Yr') + 1; return { holo: { kind: 'surface', data: { xs: M.map((m) => String(m).replace(' Yr', 'y').replace(' Mo', 'm')), rows: R.map((r, i) => [i ? md(r[0]) : `${md(r[0]).slice(0, 3)} ${r[0].slice(0, 4)}`, r.slice(1)]), hero: ten ? fmt(R[n - 1][ten], '%') : '', sub: ten ? `10-year now, a year behind it` : '' } } }; };
  G.yield = async (T, want) => {
    const F = obj(await get('nq/hubs/rates.json')), M = arr(F.mats), i = M.indexOf(T.col) + 1, a = M.indexOf('2 Yr') + 1, b = M.indexOf('10 Yr') + 1, gap = T.col === 'gap', v = (r) => (gap ? (num(r[a]) != null && num(r[b]) != null ? Math.round((r[b] - r[a]) * 100) : null) : num(r[i])); if (gap ? !a || !b : !i) return null;
    const L = arr(F.curve).filter((r) => Array.isArray(r) && v(r) != null).slice(-60), z = L[L.length - 1]; if (L.length < 2) return null;
    return V('line', gap ? `10-year minus 2-year yield, ${L.length} days` : `${T.col.replace(' Yr', '-year')} yield, ${L.length} days`, gap ? 'basis points' : '%', { points: L.map((r) => [md(r[0]), v(r)]) }, from('Rates & Fed (US Treasury)', z[0]));
  };

  /* ---------------------------------------------------------------- earnings, news, levels, twins, the brain, research, leads */
  G.earnings = async () => { const F = obj(await get('nq/hubs/earnings.json')), L = arr(F.cos).filter((c) => isObj(c) && num(c.abs_pts) != null).sort((a, b) => b.abs_pts - a.abs_pts); return L.length ? V('bars', 'NQ move the day after each report, usual size', 'points', { items: L.map((c) => [String(c.name || c.tick), c.abs_pts]) }, from('Earnings radar', F.asof)) : null; };
  G.earnings_dates = async () => { const F = obj(await get('nq/hubs/earnings.json')), by = {}; arr(F.cos).filter((c) => isObj(c) && YMD.test(c.next) && c.next >= today()).forEach((c) => { (by[c.next] = by[c.next] || []).push(`${c.name || c.tick}${c.next_label === 'expected' ? '' : ' (confirmed)'}`); });
    const k = Object.keys(by).sort(); return k.length ? V('steps', 'Next reports (expected dates)', '', { items: k.slice(0, 7).map((d) => ({ t: `${dayName(d)}: ${by[d].join(', ')}`, done: false })) }, from('Earnings radar', F.asof), road(k.slice(0, 7).map((d) => `${dayName(d)}: ${by[d].join(', ')}`))) : null; };
  G.news = async (T) => {
    const F = obj(await get('nq/hubs/events.json')), R = obj(F.reactions), src = from('Event clock (NQ futures at past releases)', F.asof);
    if (T.rel) { const K = obj(obj(obj(await get('nq/hubs/news.json')).kinds)[T.rel]), nm = obj(R[T.rel]).name, L = [['1 minute', 'mv1'], ['5 minutes', 'mv5'], ['15 minutes', 'mv15'], ['1 hour', 'mv60']].map(([n, k]) => [n, num(obj(K[k]).med_pts)]); return nm && L.every((x) => x[1] != null) ? V('bars', `${nm}: how far NQ is after it, usual size`, 'points', { items: L }, src) : null; }
    const L = Object.values(R).filter((x) => isObj(x) && num(x.m60) != null).sort((a, b) => b.m60 - a.m60).map((x) => [x.name, x.m60]); return L.length ? V('bars', 'NQ one hour after each release, usual size', 'points', { items: L }, src) : null;
  };
  G.news_next = async (T, want) => {
    const [A, E] = await Promise.all([get('nq/news_week.json'), get('nq/hubs/events.json')]), t = today(), kind = { fomc_pc: /press/i, fomc: /FOMC|Fed/i, cpi: /CPI/, nfp: /Payroll/i, ppi: /PPI/, claims: /claims/i }[T.rel], hm = hmET(now()), big = arr(obj(E).events).filter((e) => isObj(e) && (T.rel ? true : e.impact === 'high'));
    const L = arr(obj(A).events).filter(isObj); big.forEach((e) => { if (!L.some((x) => x.date === e.date && x.time === e.time)) L.push(e); });
    const S = L.filter((e) => YMD.test(e.date) && (e.date > t || e.date === t && String(e.time) >= hm) && (!kind || kind.test(e.title))).sort((a, b) => `${a.date} ${a.time}`.localeCompare(`${b.date} ${b.time}`)).slice(0, 5);
    if (!S.length) return null; if (want === 'day') return dayPic(S[0].date);
    return V('steps', 'Next big news (ET)', '', { items: S.map((e) => ({ t: `${dayName(e.date)}, ${hm12(e.time)}: ${e.title}`, done: false })) }, from('News calendar', obj(A).built || obj(E).asof), road(S.map((e) => `${dayName(e.date)}, ${hm12(e.time)}: ${e.title}`)));
  };
  G.prices = async () => {                                                 // the agency's own public price list: the first price and the monthly one
    const F = obj(await get('agency/offers/offers.json')), L = arr(F.packages).filter((x) => isObj(x) && x.name && num(x.price) > 0); if (F.placeholder || L.length < 2) return null;
    return V('bars', 'What a client pays to start', '$', { items: L.map((x) => [String(x.name), x.price]) }, from('Agency price list', F.as_of));
  };
  G.levels = async () => {
    const F = obj(await get('nq/hubs/liquidity.json')), P = num(F.price), L = arr(F.levels).filter((x) => isObj(x) && num(x.price) != null && num(x.p_touch) != null); if (P == null || !L.length) return null;
    const up = L.filter((x) => x.price > P).sort((a, b) => a.price - b.price).slice(0, 3).reverse(), dn = L.filter((x) => x.price < P).sort((a, b) => b.price - a.price).slice(0, 3);
    return V('compare', `NQ touch chances, ${dayName(String(F.for_session || F.asof).slice(0, 10))}${String(F.for_session || F.asof).slice(0, 10) < today() ? ' (over)' : ''}`, '%', { items: up.concat(dn).map((x) => ({ name: `${fmt(x.price)} ${cut(x.name, 30)}`, value: Math.round(x.p_touch * 1000) / 10, max: 100 })) }, from('Liquidity map', F.asof), { holo: { kind: 'tower', data: { price: P, items: up.concat(dn).map((x) => ({ at: x.price, name: cut(x.name, 30), p: Math.round(x.p_touch * 1000) / 10 })) } } });
  };
  G.twins = async () => { const F = obj(await get('nq/hubs/twin_days.json')), B = obj(obj(F.verdict).bar); if (![B.up, B.down, B.flat].every((x) => num(x) != null) || !(B.up + B.down + B.flat)) return null; return V('split', `The ${B.up + B.down + B.flat} days most like ${dayName(String(obj(F.today).d || F.asof).slice(0, 10))}: the next day`, 'days', { parts: [['Up', B.up], ['Down', B.down], ['Flat', B.flat]] }, from('Twin days (their calls are a coin flip)', F.asof)); };
  G.regime = async () => { const F = obj(obj(await get('nq/hubs/intermarket.json'))), p = obj(obj(F.forecast).p); if (![p.trend, p.rotation, p.shock].every((x) => num(x) != null)) return null; const k = (x) => Math.round(x * 1000) / 10; return V('split', `What kind of day, ${dayName(String(F.forecast.for))}`, '%', { parts: [['Back and forth', k(p.rotation)], ['Trend', k(p.trend)], ['Shock', k(p.shock)]] }, from('Cross-market hub', F.asof)); };
  G.brain = async () => { const F = obj(await get('nq/hubs/today_grade.json')), L = arr(F.hubs).filter((x) => isObj(x) && num(x.right) != null && x.calls > 0); if (!L.length || !YMD.test(F.day)) return null; return V('compare', `The brain on ${dayName(F.day)}: ${F.right} of ${F.calls} right`, 'right', { items: L.map((x) => ({ name: String(x.title), value: x.right, max: x.calls })) }, from("Market Brain's grade", F.day)); };
  G.research = async (T) => {
    if (T.fam) { const F = obj(await get('research/hub.json')), L = arr(F.items).filter((x) => isObj(x) && x.family === T.fam), c = (s) => L.filter((x) => x.status === s).length; return L.length ? V('bars', `${{ atlas: 'ATLAS', lit: 'Zlarior', kalshi: 'Kalshi' }[T.fam]} ideas tested`, 'ideas', { items: [['Live', c('live')], ['Waiting on a yes', c('decide')], ['Promising', c('lead')], ['Rejected', c('rejected')]] }, from('Research hub', F.built)) : null; }
    const F = obj(await get('nq/hubs/research.json')), c = obj(F.counts); return [c.kept, c.testing, c.rejected].every((x) => num(x) != null) ? V('bars', 'Research: what passed the proof', 'write-ups', { items: [['Kept', c.kept], ['Still testing', c.testing], ['Rejected', c.rejected]] }, from('Research galaxy', F.asof)) : null;
  };
  G.leads = async () => { const F = obj(await get('agency/leads/leads.json')), L = arr(F.towns).filter((x) => isObj(x) && num(x.leads) != null).sort((a, b) => b.leads - a.leads).slice(0, 8); return L.length ? V('bars', `Leads by town (${fmt(num(F.count))} in all)`, 'leads', { items: L.map((x) => [String(x.town), x.leads]) }, from('Agency leads', F.fetched), mapOf(arr(F.towns))) : null; };
  const mapOf = (T) => { const items = T.filter((x) => isObj(x) && TOWNS[x.town] && num(x.leads) != null).map((x) => ({ name: x.town, lat: TOWNS[x.town][0], lon: TOWNS[x.town][1], v: x.leads })); return items.length === T.length && items.length > 2 ? { holo: { kind: 'map', data: { items } } } : {}; };

  /* ---------------------------------------------------------------- maths: his own numbers */
  G.maths = async (T) => {
    const m = T.m, u = m.money ? '$' : '', src = 'Your numbers · now', f = (x) => fmt(x, u); let v;
    if (m.type === 'share') return V('split', `${f(m.of)} split ${m.n} ways: ${f(r2(m.of / m.n))} each`, u, { parts: Array.from({ length: m.n }, (_, i) => [`Part ${i + 1}`, m.of / m.n]), lead: 0, sub: 'each' }, src);
    if (m.type === 'part') return V('split', `${f(m.a)} is ${fmt(r2(m.a / m.of * 100))}% of ${f(m.of)}`, u, { parts: [[`${fmt(r2(m.a / m.of * 100))}%`, m.a], ['The rest', r2(m.of - m.a)]], value: `${fmt(r2(m.a / m.of * 100))}%`, sub: `of ${f(m.of)}` }, src);
    v = r2(m.of * m.p / 100);
    if (m.type === 'tip') return V('split', `${m.p}% tip on ${f(m.of)}: ${f(v)}, ${f(r2(m.of + v))} in all`, u, { parts: [['The bill', m.of], ['The tip', v]], lead: 1, sub: 'the tip' }, src);
    if (m.type === 'off') return V('split', `${m.p}% off ${f(m.of)}: you pay ${f(r2(m.of - v))}`, u, { parts: [['You pay', r2(m.of - v)], ['Off', v]], lead: 0, sub: 'you pay' }, src);
    return V('split', `${m.p}% of ${f(m.of)} is ${f(v)}`, u, { parts: [[`${m.p}%`, v], ['The rest', r2(m.of - v)]], lead: 0, sub: `${m.p}% of ${f(m.of)}` }, src);
  };

  async function build(q, reply, want) {
    const R = obj(reply), T0 = topicOf(q, reply), T = T0 && T0.t !== 'maths' ? agree(T0, R.text) : T0; if (!T || !G[T.t]) return null;
    if (T.t !== 'maths' && (R.nodata || R.smartError)) return null;                 // the answer said "no data": no picture beside it
    if (R.private && T.t !== 'planner' && T.t !== 'tasks') return null;
    try { const v = await G[T.t](T, want || '', R, String(q || '')); if (!v || !valid(v)) return null; v.title = safe(v.title); if (v.kind === 'steps') v.data.items.forEach((x) => { x.t = safe(x.t); }); return v; } catch (_) { return null; }
  }
  return { visualFor: (q, reply) => build(q, reply), show: (topic, kind) => build(topic, null, KINDS.includes(kind) ? kind : ''), followUps, topicOf };
}

/* ------------------------------------------------------------------------------------------------ the contract's shapes, checked */
export const KINDS = ['path', 'line', 'bars', 'day', 'compare', 'split', 'gauge', 'week', 'steps'];
const pair = (x) => Array.isArray(x) && typeof x[0] === 'string' && !!x[0] && num(x[1]) != null;
/** true when a visual can be drawn as it is: every number a real number, every mark a real time */
export function valid(v) {
  if (!isObj(v) || !KINDS.includes(v.kind) || !v.title || !v.from) return false; const d = obj(v.data), all = (a, f) => Array.isArray(a) && a.length > 0 && a.every(f);
  switch (v.kind) {
    case 'path': return [d.start, d.now, d.goal].every((x) => num(x) != null) && d.goal > d.start && (d.floor === undefined || num(d.floor) != null);
    case 'line': return all(d.points, pair) && d.points.length > 1;
    case 'bars': return all(d.items, pair);
    case 'day': return (d.now === null || minOf(d.now) != null) && all(d.marks, (m) => isObj(m) && minOf(m.t) != null && !!m.label);
    case 'compare': return all(d.items, (x) => isObj(x) && !!x.name && num(x.value) != null && x.max > 0);
    case 'split': return all(d.parts, (x) => pair(x) && x[1] >= 0) && d.parts.some((x) => x[1] > 0) && (!d.also || all(obj(d.also).parts, (x) => pair(x) && x[1] >= 0));
    case 'gauge': return [d.value, d.min, d.max].every((x) => num(x) != null) && d.max > d.min;
    case 'week': return all(d.days, (x) => isObj(x) && !!x.d && (x.v === null || num(x.v) != null));
    default: return all(d.items, (x) => isObj(x) && !!x.t);
  }
}

/* ------------------------------------------------------------------------------------------------ the next questions */
const FOLLOW = { prices: ['How is the agency pipeline?', 'Show me the map of leads', 'What is next?'],
  accounts: ['Which account is in the most danger?', 'How far is ATLAS from its first payout?', 'When is the next keep-alive trade?'], pass: ['What are the odds the 50K passes?', 'How much room does each account have?', 'When does trading come back?'],
  payout: ['What are the odds ATLAS pays out in January?', 'How much of a payout do I keep?', 'What are the payout steps?'], cut: ['How far is ATLAS from its first payout?', 'What are the payout steps?', 'How are my accounts?'],
  odds: ['How are my accounts?', 'When does trading come back?', 'How much could I make a month in the money plan?'], week: ['How did last week go?', 'How did each account do this week?', 'How are my accounts?'], weeks: ['How did last week go?', 'How are my accounts?', 'Which account is in the most danger?'],
  clocks: ["What's the next date I need to know?", 'How are my accounts?', 'When does trading come back?'], day: ["What's the next date I need to know?", 'When is the next big news?', 'When is the next keep-alive trade?'], today: ["What's the next date I need to know?", 'What decisions are waiting on me?', 'How are my accounts?'],
  next: ['What decisions are waiting on me?', 'When is the next keep-alive trade?', 'When is the next big news?'], plan: ['What are the odds ATLAS pays out in January?', 'Show the money plan by month', 'How are my accounts?'],
  planner: ['What tasks are open?', 'What should I do today?', "What's the next date I need to know?"], nq: ["How did NQ's range look each day?", 'What is the VIX?', 'Where are the key levels?'], range: ['What is the VIX?', 'How much does CPI move NQ?', 'Is gamma positive?'],
  vix: ['How has the VIX been lately?', 'Is gamma positive?', 'How big a day is expected?'], gamma: ['How has gamma been over time?', 'What is the VIX?', 'Where are the key levels?'], curve: ['How has the 10-year yield been?', 'When is the next Fed decision?', 'What is the VIX?'],
  earnings: ['When are the next earnings?', 'Which news moves NQ the most?', 'What is the VIX?'], news: ['When is the next big news?', 'How much does CPI move NQ?', 'How big a day is expected?'], levels: ['How big a day is expected?', 'Is gamma positive?', 'What did the twin days do?'],
  brain: ['How big a day is expected?', 'What did the twin days do?', 'What research was rejected?'], research: ['What did we test for ATLAS?', 'What did we test for Zlarior?', 'How accurate are the forecasts?'], leads: ['Who should I write to first?', 'How many clients do I need for the goal?', 'What are my prices?'],
  candles: ['Where are the key levels?', 'How big a day is expected?', 'What is the VIX?'], hours: ['How big a day is expected?', "How did NQ's range look each day?", 'What is the VIX?'], net: ['What research was rejected?', 'How accurate are the forecasts?'], funnel: ['Who should I write to first?', 'Leads by town', 'What are my prices?'],
};
Object.assign(FOLLOW, { nqrange: FOLLOW.nq, vxn: FOLLOW.vix, dix: FOLLOW.gamma, yield: FOLLOW.curve, earnings_dates: FOLLOW.earnings, news_next: FOLLOW.news, twins: FOLLOW.levels, regime: FOLLOW.range, tasks: ["What's on my calendar today?", ...FOLLOW.planner.slice(1)] });
/** up to 3 good next questions, plain words, each one JARVIS can answer; [] when the answer has no topic here */
export function followUps(question, reply) {
  const T = topicOf(question, reply); if (!T || !FOLLOW[T.t]) return []; const same = (a) => N(a).trim(), q = same(question), me = JSON.stringify({ ...T, q: 0 });
  return FOLLOW[T.t].filter((x) => same(x) !== q && JSON.stringify({ ...obj(topicOf(x)), q: 0 }) !== me).slice(0, 3);
}
let ONE = null;
/** the page's own reader; `sources` = { get, now, live, storage } or a createVisuals() */
export function visualFor(question, reply, sources) { const S = isObj(sources) && typeof sources.visualFor === 'function' ? sources : isObj(sources) && ['get', 'now', 'live'].some((k) => typeof sources[k] === 'function') ? createVisuals(sources) : (ONE = ONE || createVisuals()); return S.visualFor(question, reply); }

/* ------------------------------------------------------------------------------------------------ the numbers as one sentence */
export function describe(v) {
  if (!valid(v)) return ''; const d = v.data, f = (x) => (v.unit === '$' || v.unit === '%' ? fmt(x, v.unit) : fmt(x)), P = (L) => L.map((x) => `${x[0]} ${f(x[1])}`).join(', '); let t;
  switch (v.kind) {
    case 'path': t = `start ${f(d.start)}, now ${f(d.now)}, goal ${f(d.goal)}${d.floor != null ? `, floor ${f(d.floor)}` : ''}`; break;
    case 'line': { const a = d.points[0], b = d.points[d.points.length - 1]; t = d.points.length < 13 ? P(d.points) : `from ${f(a[1])} (${a[0]}) to ${f(b[1])} (${b[0]})`; break; }
    case 'bars': t = P(d.items); break;
    case 'day': t = d.marks.map((m) => `${hm12(m.t)} ${m.label}`).join(', '); break;
    case 'compare': t = d.items.map((x) => `${x.name} ${f(x.value)} of ${f(x.max)}${x.also != null ? ` (or ${f(x.also)})` : ''}`).join(', '); break;
    case 'split': t = `${d.label ? d.label + ': ' : ''}${P(d.parts)}${d.also ? `. ${d.also.label}: ${P(d.also.parts)}` : ''}`; break;
    case 'gauge': t = `${f(d.value)}, between ${f(d.min)} and ${f(d.max)}. ${d.words}`; break;
    case 'week': t = d.days.map((x) => `${x.d} ${x.v == null ? x.label || 'to come' : f(x.v)}`).join(', '); break;
    default: t = d.items.map((x) => `${x.t}${x.done ? ' (done)' : ''}`).join('; ');
  }
  return `${v.title}: ${t}${/[.]$/.test(t) ? '' : '.'}${v.unit && !/^[$%]$|^ET$/.test(v.unit) ? ` In ${v.unit}.`.replace('In in ', 'In ') : ''}`;
}

/** the picture as an answer of its own, for a question nothing else could answer: { text, say, from } or null. First line = the title */
export function answerOf(v) { const d = describe(v); if (!d) return null; const rest = d.slice(v.title.length + 2), say = rest.length > 170 ? `${v.title}. It is on the screen.` : `${v.title}. ${rest}`; return { text: `${v.title}.\n${rest.charAt(0).toUpperCase()}${rest.slice(1)}`, say, from: v.from }; }

/* ------------------------------------------------------------------------------------------------ the AI's tool */
const TOPICS = 'accounts, room, atlas payout, payout steps, payout cut, odds, 7-day clocks, this week, last week, weeks, today, a day ("monday"), next dates, money plan, money plan by month, gamma, dix, vix, vxn, yield curve, 10-year yield, earnings, next earnings, news moves, cpi move, next news, key levels, agency prices, twin days, regime, expected range, nq, nq ranges, research, brain grade, leads by town, agency pipeline, last session candles, nq range by hour, yield curve this year, brain map, my calendar, my tasks';
export function createVisualsPack(opts) {
  const S = createVisuals(opts);
  return {
    id: 'visuals',
    defs: [{ name: 'show_visual', description: `Show him an exact small picture. You only name the topic; the numbers are read from his own files, never from you. Topics: ${TOPICS}. shown=false means the exact numbers are not on file: say so, do not make them up.`,
      parameters: { type: 'object', properties: { topic: { type: 'string', description: 'What the picture is about, in plain words, with the account or day when it matters ("atlas payout", "50K").' }, kind: { type: 'string', enum: KINDS, description: 'The shape, only when he asked for one.' } }, required: ['topic'] } }],
    pick: (text) => (topicOf(text) ? ['show_visual'] : []),
    async run(name, args) {
      if (name !== 'show_visual') return { result: { error: 'no such tool' } };
      const a = obj(args), v = await S.show(String(a.topic || '').slice(0, 200), a.kind); if (!v) return { result: { shown: false, why: 'the exact numbers for that are not in his files' } };
      if (v.private) return { result: '[shown to him]', visual: v, from: v.from, private: true };
      return { result: { shown: true, kind: v.kind, numbers: cut(describe(v), 1500), from: v.from }, visual: v, from: v.from };
    },
  };
}

/* ------------------------------------------------------------------------------------------------ what the JARVIS page's 3D points draw today */
/** a visual -> jarvis-mind.js's plan: ring { lines, cap, f (0-1), low, g? } | bars { cap, rows: [{ n, t, v }] } | text { lines, low } | null */
export function toFigure(v) {
  if (!valid(v)) return null; const d = v.data, f = (x) => fmt(x, v.unit), c01 = (x) => Math.max(0, Math.min(1, x)), nm = (s) => cut(String(s).replace(/^Rapid(?: EOD)?(?: 25K)?/, 'Rapid').replace(/^ATLAS.*$/, 'ATLAS').replace(/^Zlarior /, '').replace(/^Week of /, ''), 14);
  switch (v.kind) {
    case 'path': return { kind: 'ring', lines: [f(r2(Math.max(0, d.goal - d.now)))], cap: 'to go', f: c01((d.now - d.start) / (d.goal - d.start)), low: d.now < d.start };
    case 'compare': if (d.items.length === 1) { const x = d.items[0]; return { kind: 'ring', lines: [f(x.value)], cap: 'of ' + f(x.max), f: c01(x.value / x.max), low: !!x.low }; }
      return { kind: 'bars', cap: v.title.length < 30 ? v.title : 'Side by side', rows: d.items.slice(0, 6).map((x) => ({ n: nm(x.name), t: f(x.value), v: Math.max(0, x.value / x.max) })) };       // height = the part of ITS limit, not the dollars
    case 'bars': { const L = d.items.slice(-6), neg = d.items.some((x) => x[1] < 0); if (!neg && d.items.some((x) => x[1] > 0) && d.items.length <= 6) return { kind: 'bars', cap: cut(v.title, 34), rows: L.map((x) => ({ n: nm(x[0]), t: f(x[1]), v: x[1] })) };
      const x = /^Week of/.test(d.items[0][0]) ? d.items[d.items.length - 1] : d.items.reduce((a, b) => (Math.abs(b[1]) > Math.abs(a[1]) ? b : a)); return { kind: 'text', lines: [f(x[1]), x[0]], low: x[1] < 0 }; }     // the points cannot go below a line: one number, with its name
    case 'split': { const T = (P) => P.reduce((a, x) => a + x[1], 0), p = d.parts[0][1] / T(d.parts), g = d.also ? d.also.parts[0][1] / T(d.also.parts) : null, pc = (x) => Math.round(x * 100);
      if (g != null && g !== p) return { kind: 'ring', lines: [`${pc(Math.min(p, g))}–${pc(Math.max(p, g))}%`], cap: 'chance', f: Math.max(p, g), g: Math.min(p, g), low: false };
      return { kind: 'ring', lines: [v.unit === 'days' ? `${d.parts[0][1]} of ${T(d.parts)}` : f(d.parts[0][1])], cap: cut(d.parts[0][0], 24), f: p, low: false }; }
    case 'gauge': return { kind: 'ring', lines: [f(d.value)], cap: `${fmt(d.min)} to ${fmt(d.max)}`, f: c01((d.value - d.min) / (d.max - d.min)), low: d.value < 0 };
    case 'line': { const x = d.points[d.points.length - 1]; return { kind: 'text', lines: [f(x[1]), x[0]], low: x[1] < 0 }; }
    case 'week': { const L = d.days.filter((x) => x.v != null); if (!L.length) return null; const t = num(d.total) != null ? d.total : r2(L.reduce((a, x) => a + x.v, 0)); return { kind: 'text', lines: [fmt(t, '$'), `${L[0].d} to ${L[L.length - 1].d}`], low: t < 0 }; }
    case 'day': { const n = d.now ? minOf(d.now) : -1, m = d.marks.find((x) => minOf(x.t) >= n) || d.marks[d.marks.length - 1]; return { kind: 'text', lines: [hm12(m.t), cut(m.label, 26)], low: false }; }
    default: { const x = d.items.find((i) => !i.done), k = d.items.filter((i) => i.done).length; if (k || !x) return { kind: 'ring', lines: [`${k} of ${d.items.length}`], cap: 'done', f: k / d.items.length, low: false };
      const m = /^([^:]{3,24}): (.+)$/.exec(x.t); return { kind: 'text', lines: m ? [m[1], cut(m[2], 26)] : [cut(x.t, 26)], low: false }; }
  }
}

/* ------------------------------------------------------------------------------------------------ the 2D picture */
/* ice blue + violet, both themes checked for colour-blind eyes and contrast (tests/test_jarvis_visuals.mjs keeps the contrast honest) */
export const THEMES = {
  dark: { ink: '#eef0f3', dim: '#a3a9b3', line: '#2a2e36', track: '#1b2836', ice: '#3ea5e8', violet: '#7a55ee', gray: '#59606c', bg: '#0b0c10', on: '#ffffff', onIce: '#0b0c10' },
  jarvis: { ink: '#f1edfb', dim: '#a298be', line: '#2b1c4a', track: '#241740', ice: '#c58bff', violet: '#7c3aed', gray: '#5d5478', bg: '#0a0613', on: '#ffffff', onIce: '#14041f' },      // his violet light on black (2026-12-30)
  light: { ink: '#121417', dim: '#545a62', line: '#dfe2e8', track: '#d8e8f3', ice: '#0a86cc', violet: '#5c2cc0', gray: '#8b929e', bg: '#ffffff', on: '#ffffff', onIce: '#0b0c10' },
};
const FONT = (s, w) => `${w || 400} ${s}px system-ui,-apple-system,"Segoe UI",sans-serif`;
const roughly = (t, s, w) => String(t).length * s * (w >= 600 ? 0.57 : 0.53);
/** a visual at a width -> { w, h, marks } in CSS pixels: rect { x, y, w, h, r, c, role? }, dot { x, y, r, c }, line { p: [[x, y]], c, lw, dash? },
 *  text { x, y (baseline), t, s, b, a: 'left' | 'center' | 'right', c }. draw() paints exactly these; the test measures them. */
export function layout(v, width, measure) {
  if (!valid(v)) return null; const mw = measure || roughly, W = Math.max(260, Math.round(width || 360)), X = 14, R = W - 14, IW = R - X, M = [], d = v.data, f = (x) => fmt(x, v.unit);
  const fit = (t, s, b, max) => { let z = String(t); if (mw(z, s, b) <= max) return z; while (z.length > 1 && mw(z + '…', s, b) > max) z = z.slice(0, -1); return z.replace(/[\s,:]+$/, '') + '…'; };
  const wrap = (t, s, b, max, n) => { const o = []; let c = ''; const ws = String(t).split(' '); for (let i = 0; i < ws.length; i++) { const k = c ? c + ' ' + ws[i] : ws[i]; if (mw(k, s, b) <= max || !c) c = k; else if (o.length === n - 1) { c = fit([c, ...ws.slice(i)].join(' '), s, b, max); break; } else { o.push(c); c = ws[i]; } } if (c) o.push(fit(c, s, b, max)); return o; };
  const rect = (x, y, w, h, r, c, role) => { if (w > 0 && h > 0) M.push({ k: 'rect', x, y, w, h, r: Array.isArray(r) ? r : [r, r, r, r], c, role }); }, dot = (x, y, r, c, role) => M.push({ k: 'dot', x, y, r, c, role }), line = (p, c, lw, dash, role) => M.push({ k: 'line', p, c, lw, dash, role });
  const text = (x, y, t, s, b, a, c) => M.push({ k: 'text', x, y, t: String(t), s, b: b || 400, a: a || 'left', c: c || 'ink' });
  let y = 12; for (const l of wrap(v.title, 15, 600, IW, 2)) { y += 16; text(X, y, l, 15, 600); y += 3; }
  const unit = v.unit && !/^([$%]|ET)$/.test(v.unit) && v.kind !== 'steps' ? v.unit : ''; if (unit) { y += 14; text(X, y, `In ${unit}`.replace('In in ', 'Out of ').replace('Out of 100', 'Out of 100 runs'), 12, 400, 'left', 'dim'); } y += 14;
  /* labels under or over a track, each with its mark's colour, pushed to a lower row instead of over each other */
  const place = (L, y0, step) => { const rows = []; for (const l of L.slice().sort((a, b) => a.x - b.x)) { const w = mw(l.t, 12, 400) + 9, x = Math.max(X, Math.min(R - w, l.x - w / 2)); let i = 0; while (rows[i] != null && rows[i] > x - 8) i++; rows[i] = x + w; const ty = y0 + i * step + 11; rect(x, ty - 9, 3, 10, 1, l.c); text(x + 9, ty, l.t, 12, 400, 'left', 'dim'); } return y0 + rows.length * step; };
  const swatch = (x, yy, c) => rect(x, yy - 9, 10, 10, 3, c);
  switch (v.kind) {
    case 'path': {
      const has = d.floor != null, lo = Math.min(d.start, d.now, has ? d.floor : d.start), hi = Math.max(d.goal, d.now), at = (n) => X + 6 + (n - lo) / (hi - lo) * (IW - 12), t = f(d.now) + ' now', tw = mw(t, 14, 600);
      text(Math.max(X, Math.min(R - tw, at(d.now) - tw / 2)), y + 12, t, 14, 600); y += 22;
      rect(at(lo), y, at(hi) - at(lo), 8, 4, 'track'); const a = at(Math.min(d.start, d.now)), b = at(Math.max(d.start, d.now)); rect(a, y, b - a, 8, 4, d.now >= d.start ? 'ice' : 'violet', 'progress');
      line([[at(d.start), y - 5], [at(d.start), y + 13]], 'gray', 2, null, 'start'); if (has) line([[at(d.floor), y - 5], [at(d.floor), y + 13]], 'violet', 2, null, 'floor'); line([[at(d.goal), y - 5], [at(d.goal), y + 13]], 'ink', 2, null, 'goal'); dot(at(d.now), y + 4, 6, d.now >= d.start ? 'ice' : 'violet', 'now'); y += 20;
      y = place([...(has ? [{ x: at(d.floor), t: `floor ${f(d.floor)}`, c: 'violet' }] : []), { x: at(d.start), t: `start ${f(d.start)}`, c: 'gray' }, { x: at(d.goal), t: `goal ${f(d.goal)}`, c: 'ink' }], y, 17); break;
    }
    case 'line': {
      const P = d.points, vs = P.map((p) => p[1]), a = Math.min(...vs), b = Math.max(...vs), raw = (b - a || Math.abs(b) || 1) / 3, e = 10 ** Math.floor(Math.log10(raw)), st = [1, 2, 2.5, 5, 10].map((k) => k * e).find((k) => k >= raw), lo = Math.floor(a / st) * st, hi = Math.max(lo + st, Math.ceil(b / st - 1e-9) * st), T = [];
      for (let k = lo; k <= hi + st / 1e6; k += st) T.push(Math.round(k * 1e6) / 1e6); const lw = Math.max(...T.map((k) => mw(f(k), 12))) + 8, H = 132, x0 = X + lw, px = (i) => x0 + 4 + i / (P.length - 1) * (R - x0 - 12), py = (n) => y + H - (n - lo) / (hi - lo) * H; y += 16;
      T.forEach((k) => { line([[x0, py(k)], [R, py(k)]], k === 0 && lo < 0 ? 'gray' : 'line', 1); text(x0 - 8, py(k) + 4, f(k), 12, 400, 'right', 'dim'); });
      line(P.map((p, i) => [px(i), py(p[1])]), 'ice', 2, null, 'data'); const z = P.length - 1; dot(px(z), py(vs[z]), 5, 'ice', 'end');
      const ew = mw(f(vs[z]), 14, 600) + 10, near = vs.filter((_, i) => i >= z - 1 || px(i) > R - ew), over = py(Math.max(...near)) - 11, under = py(Math.min(...near)) + 20, t = f(vs[z]); text(R, over > y - 9 ? over : under, t, 14, 600, 'right'); y += H + 18;
      const few = P.length < 13; let last = -1e9; const lab = (i, al) => { const w = mw(P[i][0], 12), x = Math.max(x0, Math.min(R - w, px(i) - w / 2)); if (x > last + 8) { text(x, y, P[i][0], 12, 400, 'left', 'dim'); last = x + w; } }; if (few) { const zw = mw(P[z][0], 12); P.forEach((p, i) => { if (i === z || px(i) + mw(p[0], 12) / 2 < R - zw - 6) lab(i); }); } else { lab(0); lab(z); } y += 4; break;
    }
    case 'bars': {
      const L = d.items, nw = Math.min(IW * 0.42, Math.max(...L.map((x) => mw(x[0], 13)))), vw = Math.max(...L.map((x) => mw(f(x[1]), 13, 600))) + 8, neg = L.some((x) => x[1] < 0), pos = L.some((x) => x[1] > 0), hi = Math.max(0, ...L.map((x) => x[1])), lo = Math.min(0, ...L.map((x) => x[1]));
      const x0 = X + nw + 10 + (neg ? vw : 0), x1 = R - (pos || !neg ? vw : 4), k = (x1 - x0) / (hi - lo || 1), z = x0 - lo * k; const top = y;
      for (const [n, val] of L) { const yy = y + 13; text(X, yy + 4, fit(n, 13, 400, nw), 13); const w = Math.abs(val) * k; if (val >= 0 && (val || pos || !neg)) { rect(z, yy - 6, w, 12, [0, 4, 4, 0], 'ice', 'bar'); text(z + w + 6, yy + 5, f(val), 13, 600); } else { rect(z - w, yy - 6, w, 12, [4, 0, 0, 4], 'violet', 'bar'); text(z - w - 6, yy + 5, f(val), 13, 600, 'right'); } y += 27; }
      line([[z, top], [z, y]], 'gray', 1, null, 'zero'); break;
    }
    case 'compare': {
      const key = d.key; if (key) { let x = X; key.forEach((t, i) => { if (i && x + 15 + mw(t, 12) > R) { x = X; y += 18; } swatch(x, y + 9, i ? 'violet' : 'ice'); text(x + 15, y + 9, t, 12, 400, 'left', 'dim'); x += 15 + mw(t, 12) + 16; }); y += 24; }
      for (const x of d.items) { const v1 = f(x.value), t = x.also != null ? `${v1}, or ${f(x.also)}` : v.unit === '%' ? v1 : `${v1} of ${f(x.max)}${x.low ? ', tight' : ''}`, w = mw(t, 13, 600), at = (n) => Math.max(0, Math.min(1, n / x.max)) * IW; text(X, y + 12, fit(x.name, 13, 400, IW - w - 10), 13); text(R, y + 12, t, 13, 600, 'right');
        rect(X, y + 19, IW, 8, 4, 'track', 'whole'); rect(X, y + 19, at(x.value), 8, Math.min(4, at(x.value) / 2), x.low ? 'violet' : 'ice', 'part'); if (x.also != null) { rect(X, y + 29, at(x.also), 4, Math.min(2, at(x.also) / 2), 'violet', 'also'); y += 5; } y += 42; } y -= 8; break;
    }
    case 'split': {
      const cols = (P) => P.map((_, i) => (P.length === 2 ? ['ice', 'gray'] : P.length === 3 ? ['ice', 'violet', 'gray'] : null) ? (P.length === 2 ? ['ice', 'gray'] : ['ice', 'violet', 'gray'])[i] : 'ice');
      const same = d.parts.length > 3 || d.parts.every((x) => x[1] === d.parts[0][1] && /^Part /.test(x[0])), bar = (P, label) => { if (label) { text(X, y + 11, label, 13); y += 18; } const tot = P.reduce((a, x) => a + x[1], 0), C = same ? P.map(() => 'ice') : cols(P), live = P.filter((x) => x[1] > 0).length, room = IW - 2 * (live - 1); let x = X;
        P.forEach((p, i) => { if (!p[1]) return; const w = p[1] / tot * room, t = f(p[1]); rect(x, y, w, 26, Math.min(4, w / 2), C[i], 'part'); if (w > mw(t, 13, 600) + 14 && C[i] !== 'gray') text(x + 8, y + 18, t, 13, 600, 'left', C[i] === 'ice' ? 'onIce' : 'on'); x += w + 2; }); y += 38; };
      bar(d.parts, d.label); if (d.also) bar(d.also.parts, d.also.label);
      if (!same) { const C = cols(d.parts); d.parts.forEach((p, i) => { swatch(X, y + 9, C[i]); text(X + 17, y + 9, fit(p[0], 13, 400, IW * 0.55), 13); text(R, y + 9, d.also ? `${f(p[1])}, or ${f(obj({ v: d.also.parts[i] && d.also.parts[i][1] }).v)}` : f(p[1]), 13, 600, 'right'); y += 21; }); } break;
    }
    case 'gauge': {
      text(X, y + 30, f(d.value), 34, 600); y += 46; const at = (n) => X + Math.max(0, Math.min(1, (n - d.min) / (d.max - d.min))) * IW, z = d.min < 0 && d.max > 0 ? 0 : d.min, a = at(Math.min(z, d.value)), b = at(Math.max(z, d.value));
      rect(X, y, IW, 8, 4, 'track'); rect(a, y, b - a, 8, Math.min(4, (b - a) / 2), d.value < 0 ? 'violet' : 'ice', 'fill'); dot(Math.max(X + 6, Math.min(R - 6, at(d.value))), y + 4, 6, d.value < 0 ? 'violet' : 'ice', 'now'); y += 16;
      text(X, y + 11, f(d.min), 12, 400, 'left', 'dim'); text(R, y + 11, f(d.max), 12, 400, 'right', 'dim'); if (z === 0 && d.min < 0) { line([[at(0), y - 20], [at(0), y - 4]], 'gray', 1); if (at(0) - X > mw(f(d.min), 12) + 12 && R - at(0) > mw(f(d.max), 12) + 12) text(at(0), y + 11, '0', 12, 400, 'center', 'dim'); } y += 18; for (const l of wrap(d.words, 13, 400, IW, 2)) { y += 16; text(X, y, l, 13); } y += 4; break;
    }
    case 'week': {
      const L = d.days, vs = L.map((x) => x.v || 0), hi = Math.max(0, ...vs), lo = Math.min(0, ...vs), H = 112, k = H / (hi - lo || 1), up = hi > 0 ? 18 : L.some((x) => !x.v) ? 18 : 6, z = y + up + hi * k, cw = IW / L.length, dn = lo < 0 ? 18 : 6;
      L.forEach((x, i) => { const cx = X + cw * (i + 0.5), w = Math.min(24, cw * 0.5), h = Math.abs(x.v || 0) * k; if (x.v > 0) rect(cx - w / 2, z - h, w, h, [4, 4, 0, 0], 'ice', 'bar'); if (x.v < 0) rect(cx - w / 2, z, w, h, [0, 0, 4, 4], 'violet', 'bar');
        const t = x.label || (x.v == null ? '' : fmt(x.v, '$')), s = mw(t, 12, 600) > cw - 4 ? 11 : 12; if (t) text(cx, x.v < 0 ? z + h + 14 : z - h - 6, t, s, x.v ? 600 : 400, 'center', x.v ? 'ink' : 'dim'); });
      line([[X, z], [R, z]], 'gray', 1, null, 'zero'); y = z - lo * k + dn + 12; L.forEach((x, i) => text(X + cw * (i + 0.5), y, x.d, 12, 400, 'center', 'dim')); y += 4; break;
    }
    case 'day': {
      const t = d.marks.map((m) => minOf(m.t)), n = d.now ? minOf(d.now) : null, all = t.concat(n == null ? [] : [n]), lo = Math.floor(Math.min(480, ...all) / 60) * 60, hi = Math.min(1440, Math.ceil(Math.max(1020, ...all) / 60) * 60), at = (m) => X + 6 + (m - lo) / (hi - lo) * (IW - 12), hh = (m) => hm12(`${Math.floor(m / 60) % 24}:${String(m % 60).padStart(2, '0')}`).replace(':00', '');
      if (n != null) { const s = `now ${hm12(d.now)}`, w = mw(s, 12, 600); text(Math.max(X, Math.min(R - w, at(n) - w / 2)), y + 10, s, 12, 600); y += 16; line([[at(n), y], [at(n), y + 20]], 'ink', 2, null, 'now'); } y += 10; line([[X, y], [R, y]], 'gray', 1); if (n != null) line([[X, y], [at(n), y]], 'ice', 2);
      t.forEach((m) => dot(at(m), y, 5, n != null && m < n ? 'gray' : 'ice', 'mark')); y += 22; text(X, y, hh(lo), 12, 400, 'left', 'dim'); text(R, y, hh(hi), 12, 400, 'right', 'dim'); y += 12;
      const tw = Math.max(...d.marks.map((m) => mw(hm12(m.t), 13, 600))) + 12; d.marks.forEach((m, i) => { const past = n != null && t[i] < n; wrap(m.label, 13, 400, IW - tw, 2).forEach((l, j) => { y += j ? 16 : 20; if (!j) text(X, y, hm12(m.t), 13, 600, 'left', past ? 'dim' : 'ink'); text(X + tw, y, l, 13, 400, 'left', past ? 'dim' : 'ink'); }); }); y += 4; break;
    }
    default: {
      const ys = []; d.items.forEach((x) => { const L = wrap(x.t, 13, 400, IW - 26, 3), cy = y + 9; ys.push([cy, !!x.done]); L.forEach((l, j) => text(X + 26, y + 14 + j * 17, l, 13, 400, 'left', x.done ? 'dim' : 'ink')); y += L.length * 17 + 11; }); y -= 4;
      for (let i = 1; i < ys.length; i++) line([[X + 8, ys[i - 1][0] + 10], [X + 8, ys[i][0] - 10]], 'line', 2); ys.forEach(([cy, dn]) => { if (dn) { dot(X + 8, cy, 7, 'ice', 'done'); line([[X + 4.8, cy + 0.3], [X + 7.2, cy + 2.8], [X + 11.4, cy - 2.4]], 'on', 1.6); } else M.push({ k: 'ring', x: X + 8, y: cy, r: 6, c: 'ice', role: 'open' }); });
    }
  }
  y += 10; for (const l of wrap(v.from, 11, 400, IW, 2)) { y += 13; text(X, y, l, 11, 400, 'left', 'dim'); }
  return { w: W, h: Math.ceil(y + 12), marks: M };
}
/** paints it: the canvas gets its height (CSS + pixels) from the picture. No background is painted, so it sits on any card. */
export function draw(canvas, visual, opts) {
  const o = obj(opts), g = canvas && canvas.getContext ? canvas.getContext('2d') : null; if (!g) return null;
  const C = THEMES[o.theme] || THEMES.dark, width = num(o.width) || canvas.clientWidth || 360, dpr = num(o.dpr) || (typeof devicePixelRatio === 'number' ? Math.min(3, Math.max(1, devicePixelRatio)) : 2);
  const L = layout(visual, width, (t, s, b) => { g.font = FONT(s, b); return g.measureText(String(t)).width; }); if (!L) return null;
  canvas.width = Math.round(L.w * dpr); canvas.height = Math.round(L.h * dpr); if (canvas.style) { canvas.style.width = L.w + 'px'; canvas.style.height = L.h + 'px'; } g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, L.w, L.h); g.lineCap = g.lineJoin = 'round'; g.textBaseline = 'alphabetic';
  for (const m of L.marks) {
    if (m.k === 'text') { g.font = FONT(m.s, m.b); g.textAlign = m.a; g.fillStyle = C[m.c]; g.fillText(m.t, m.x, m.y); continue; }
    g.beginPath();
    if (m.k === 'rect') { const [a, b, c, e] = m.r.map((r) => Math.min(r, m.w / 2, m.h / 2)), x = m.x, y = m.y, w = m.w, h = m.h; g.moveTo(x + a, y); g.arcTo(x + w, y, x + w, y + h, b); g.arcTo(x + w, y + h, x, y + h, c); g.arcTo(x, y + h, x, y, e); g.arcTo(x, y, x + w, y, a); g.closePath(); g.fillStyle = C[m.c]; g.fill(); }
    else if (m.k === 'line') { m.p.forEach((p, i) => g[i ? 'lineTo' : 'moveTo'](p[0], p[1])); g.strokeStyle = C[m.c]; g.lineWidth = m.lw; g.stroke(); }
    else if (m.k === 'dot') { g.arc(m.x, m.y, m.r + 2, 0, 7); g.fillStyle = C.bg; g.fill(); g.beginPath(); g.arc(m.x, m.y, m.r, 0, 7); g.fillStyle = C[m.c]; g.fill(); }
    else { g.arc(m.x, m.y, m.r, 0, 7); g.strokeStyle = C[m.c]; g.lineWidth = 2; g.stroke(); }
  }
  const said = describe(visual); if (canvas.setAttribute) { canvas.setAttribute('role', 'img'); canvas.setAttribute('aria-label', said); }
  return { w: L.w, h: L.h, text: said };
}
export default createVisuals;
