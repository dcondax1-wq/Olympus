/* JARVIS MEANING (12-25): the line of the book (book.js) he means, however he words it. Nothing here sends anything: the question goes from this page
 * to a worker of this site on the same phone, and that worker has no way out once its files are in (meaning-worker.js).
 *   createMeaning({ book, embed?, vecs?, now?, storage?, worker? }) -> {
 *     ready            Promise: the book was read once
 *     warm()           starts the model in the background (its files are downloaded once, then kept); never needed for an answer
 *     find(q, { n, pub })  -> Promise<[{ line, score, sure, gap }]>   best first; pub = without the private lines
 *     answer(q)        -> Promise<{ sure, hits, head } | null>   what to say without a key: the line, or "Closest I have" + 1 or 2, or no hits
 *     pack(q, maxTokens) -> Promise<string>   the 20 to 30 nearest public lines for an AI
 *     judge(q, text, line) -> Promise<{ holds, rule, line }>   does another module's answer hold the line's figures; how near each is to the question
 *     exact(q, { last, said }) -> Promise<line | null>   a question with one right answer: sums, rules, clocks, results (money.js), worked out from the book's lines
 *     wants(q, { last, said }), carries(w, text)          the strict judge of money.js: what an answer must carry, and what is missing in one
 *     status()         -> { model: 'off' | 'loading' | 'on' | 'failed', lines, by: 'meaning' | 'words' } }
 * How: hard slots first (which account, day, week, month, company, maturity, pass against lose, up against down, least against most): a line about another one is out,
 * whatever its words. Then meaning (the model's vectors of the topic lines) plus shared words (know.js: his typos, synonyms). No model = words alone.
 * Accounts and companies are masked in both texts ("the account"), so five accounts share one vector and the slot decides which.
 * The limits were set on tests/jarvis_meaning_tune.json and the book's own wordings, never on the exams. Plain ES2020, no DOM. */
import { slotsOf, kindOf, plain, createIndex } from './know.js?v=9';
import { createMoney } from './money.js?v=1';

const arr = (x) => (Array.isArray(x) ? x : []), str = (x) => String(x == null ? '' : x);
export const LIMITS = { askWords: 0.9, sure: 0.62, gap: 0.035, near: 0.44, wordsSure: 0.72, wordsGap: 0.1, wordsNear: 0.42 };

/* ------------------------------------------------------------------ days, weeks, months he names (New York) */
const DAYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'], MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
const ymd = (ms) => new Date(ms).toLocaleDateString('en-CA', { timeZone: 'America/New_York' });
export const plusDays = (d, n) => { const x = new Date(d + 'T12:00:00Z'); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
export const dowOf = (d) => new Date(d + 'T12:00:00Z').getUTCDay();
export const mondayOf = (d) => plusDays(d, -((dowOf(d) + 6) % 7));
/** -> { day, week, month, any } ; week = its Monday, month = 'YYYY-MM' */
export function periodOf(text, nowMs) {
  const n = plain(text), t = ymd(nowMs), o = { day: null, week: null, month: null }, mon = mondayOf(t); let m;
  const ahead = / (will|next|upcoming|coming|when|until|till|by|before|due|deadline|if) /.test(n) && !/ (did|was|were|made|lost|won|went|happened) /.test(n);
  if (/ (two|2) weeks ago | week before last /.test(n)) o.week = plusDays(mon, -14); else if (/ (three|3) weeks ago /.test(n)) o.week = plusDays(mon, -21); else if (/ (last|previous|prior|past) week | week before | a week ago /.test(n)) o.week = plusDays(mon, -7); else if (/ this week /.test(n)) o.week = mon; else if (/ next week /.test(n)) o.week = plusDays(mon, 7);
  if (/ day before yesterday /.test(n)) o.day = plusDays(t, -2); else if (/ yesterday | last night /.test(n)) o.day = plusDays(t, -1); else if (/ (today|tonight) /.test(n)) o.day = t; else if (/ tomorrow /.test(n)) o.day = plusDays(t, 1);
  const y0 = +t.slice(0, 4), mk = (mi, d) => { let y = y0; const s = () => `${y}-${String(mi + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`; const far = (Date.parse(s()) - Date.parse(t)) / 864e5; if (far > 200) y--; else if (far < -200) y++; return s(); };
  if ((m = / (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* (?:the )?(\d{1,2})(?:st|nd|rd|th)? /.exec(n))) o.day = mk(MON.indexOf(m[1]), +m[2]);
  else if ((m = / (\d{1,2})(?:st|nd|rd|th) (?:of )?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* /.exec(n))) o.day = mk(MON.indexOf(m[2]), +m[1]);
  else if ((m = / (?:the |on )(\d{1,2})(?:st|nd|rd|th) /.exec(n)) && +m[1] >= 1 && +m[1] <= 31) { let d = `${t.slice(0, 8)}${String(+m[1]).padStart(2, '0')}`; if (!ahead && d > t) { const x = new Date(t.slice(0, 8) + '01T12:00:00Z'); x.setUTCMonth(x.getUTCMonth() - 1); d = x.toISOString().slice(0, 8) + d.slice(8); } o.day = d; }
  else if (!o.day && (m = / (sun|mon|tues?|wed|wednes|thur?s?|fri|sat|satur)(?:day)?s? /.exec(n)) && !/^ (sun|sat) /.test(m[0] + (/day/.test(m[0]) ? '' : 'x'))) {
    const w = DAYS.findIndex((d) => d.slice(0, 3) === m[1].slice(0, 3)), b = o.week ? plusDays(o.week, (w + 6) % 7) : ahead ? plusDays(t, (w - dowOf(t) + 7) % 7) : plusDays(t, -((dowOf(t) - w + 7) % 7)); if (!/day/.test(m[0]) && /^(sun|sat|wed)$/.test(m[1]) && n.split(' ').length > 8) { /* a word */ } else { o.day = b; o.week = null; }
  }
  if (!o.day) { if (/ last month /.test(n)) { const x = new Date(t.slice(0, 7) + '-15T12:00:00Z'); x.setUTCMonth(x.getUTCMonth() - 1); o.month = x.toISOString().slice(0, 7); } else if (/ this month /.test(n)) o.month = t.slice(0, 7); else if ((m = / (january|february|march|april|june|july|august|september|october|november|december|jan|feb|apr|jun|jul|aug|sept?|oct|nov|dec|in may) /.exec(n))) o.month = mk(MON.indexOf(m[1].replace('in ', '').slice(0, 3)), 15).slice(0, 7); }
  if (o.day) o.week = null; o.any = !!(o.day || o.week || o.month); return o;
}

/* ------------------------------------------------------------------ the side he asks about */
const RX = {
  lose: / (lose|loses|lost|losing|blow|blows|blew|blown|blowing|bust|busts|die|dies|dead|death|kill|kills|killed|fail|fails|failed|wiped?|gone|toast|breach\w*|shuts?|closed first|goes under|go under) /, pass: / (pass|passes|passed|passing|make it|makes it|get there|gets there|finish|finishes|clear|clears|graduates?|done|win|payout|paid|check) /,
  down: / (down|fell|fall|drop|dropped|drops|below|under|underneath|beneath|lower|support|losing|red|behind|declin\w*) /, up: / (up|rose|rise|gain|gained|gains|above|over|overhead|higher|resistance|ahead|green|positive) /,
  min: / (least|smallest|lowest|minimum|min|tiniest|fewest|cheapest|worst|weakest|tightest|closest|nearest|low|bottom) /, max: / (most|biggest|largest|highest|maximum|max|top|best|strongest|greatest|cap|roomiest|high) /,
};
const PAIRS = [['lose', 'pass'], ['down', 'up'], ['min', 'max']], OPP = { lose: 'pass', pass: 'lose', down: 'up', up: 'down', min: 'max', max: 'min' };
export function sidesOf(text) {
  const n = plain(text), s = {}; PAIRS.forEach(([a, b]) => { const x = RX[a].test(n), y = RX[b].test(n); if (x !== y) s[x ? a : b] = 1; else if (x && y && a === 'lose') s.lose = 1; }); return s;       // "lose it before it passes" = lose
}

/* ------------------------------------------------------------------ one text for the model: names masked, his typos fixed */
const MASK = [[/~acct/g, 'the account'], [/~co/g, 'the company'], [/~r50/g, 'the rapid 50k'], ];
// his short names for the accounts that know.js leaves alone
const NAMES = [[/ (?:the |my )?(?:fifty|big (?:one|account|eval|zlarior|builder)|(?:zlarior|lit) (?:eval|account)) (?!cent|percent|bucks|dollars|points)/g, ' 50k '], [/ (?:the |my )?(?:small|little|lil|baby|mini) (?:zlarior|builder|eval) /g, ' 25k #2 '], [/ builder 25 /g, ' builder 25k '], [/ builder 50 /g, ' builder 50k '], [/ (?:the )?(?:rapid number (?:two|2)|number two rapid) /g, ' rapid #2 ']];
function shape(text0, fix, per) {
  let t = plain(text0); NAMES.forEach(([a, b]) => { t = t.replace(a, b); }); const S = slotsOf(t, true);
  // the masked words come from know.js's own marks: the rest keeps its order, the marks turn into the general name
  let r = S.rest; const ev = / ~rel /.test(r) ? (S.core ? 'core ' : '') + ({ cpi: 'cpi inflation', nfp: 'jobs report', ppi: 'ppi producer prices', claims: 'jobless claims', ism: 'ism', fomc: 'the fed', fomc_min: 'fed minutes' }[S.ev] || '') : '', mat = S.y ? `${S.y.slice(0, -1)} ${S.y.endsWith('y') ? 'year' : 'month'}` : '';
  r = r.replace(/~per/g, per ? (per.day ? 'on one day' : per.week ? 'in one week' : per.month ? 'in one month' : ' ') : ' ').replace(/~rel/g, ev).replace(/~mat/g, `${mat} yield`); MASK.forEach(([a, b]) => { r = r.replace(a, b); });
  if (per && per.any && !/one (day|week|month)/.test(r)) r = `${r.replace(/ (on |the )*\d{1,2}(st|nd|rd|th) /g, ' ')} ${per.day ? 'on one day' : per.week ? 'in one week' : 'in one month'}`;
  if (fix) r = r.split(' ').map((w) => (/^[a-z]{4,}$/.test(w) ? fix(w) : w)).join(' ');
  return { S, text: r.replace(/\s+/g, ' ').trim(), plain: t };
}
const dot = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * b[i]; return s; };
const NUMS = /\$?\d[\d,]*(?:\.\d+)?/g;
/** the figures of a sentence that say something: no year, no "25K", no "#2", no as-of stamp */
export const figures = (t) => [...new Set(arr(str(t).replace(/\b(as of|last report|updated)\b[^.;]*/gi, ' ').replace(/#\d|\b\d+K\b|\b20\d\d(-\d\d-\d\d)?\b|\b\d{1,2}:\d\d( ?[AP]M)?( ET)?|\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}\b/gi, (m) => (/^[A-Z][a-z]{2}/.test(m) ? ` ${m.replace(/^([A-Za-z]{3})[a-z]* /, '$1')}` .replace(/ (\w{3})(\d+)/, ' $1_$2') + ' ' : ' ')).match(/[A-Z][a-z]{2}_\d+|\$?\d[\d,]*(?:\.\d+)?/g)).map((x) => x.replace(/[$,]/g, '').replace(/\.0+$/, '')))];

const DEF = / (mean|means|meaning|define|definition|explain|stand for|stands for) |^ (so |and |ok )*(what|whats|wat|wats|wuts)( is| are)?( a| an| the)?( [a-z-]+){1,3} $/;
const DECIDE = / (decid\w*|decision|decisions|answer|answered|yes|no|say|said|agree\w*|approve\w*|open question|waiting|never come|come back|never) /;
const PAST = / (did|was|were|last|since|ago|has|have) /;
const HAS_DAY = /\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d|\b(Mon|Tues?|Wed(nes)?|Thu(rs)?|Fri|Satur|Sun)(day)?s?\b|\b(today|tomorrow|yesterday|tonight|never|not yet|no date|\d+ (days?|weeks?|months?|hours?))\b|\b20\d\d\b/i, HAS_TIME = /\d:\d\d|\b(minutes?|hours?)\b/i;
/** how much a line loses when it cannot be the kind of answer he asked for */
const misses = (kind, say) => (kind === 'date' ? (HAS_DAY.test(say) || HAS_TIME.test(say) ? 0 : 0.14) : kind === 'time' ? (HAS_TIME.test(say) ? 0 : 0.14) : /^(money|count|percent)$/.test(kind) ? (/\d|\b(no|none|zero|nothing|one|two|three|four|five|all)\b/i.test(say) ? 0 : 0.14) : 0);
const monthIn = (x) => { const m = / (january|february|march|april|june|july|august|september|october|november|december) /.exec(plain(x.topic)); return m && !x.day && !x.week ? m[1].slice(0, 3) : ''; };
const shapes = new Map();                                          // topic text -> its slots and masked words, kept for the visit
export function createMeaning(o) {
  const now = () => (typeof o.now === 'function' ? +o.now() : Date.now());
  let ASK = null, L = [], X = null, at = 0, busy = null, embed = typeof o.embed === 'function' ? o.embed : null, model = embed ? 'on' : 'off', warming = null, W = null;
  const vec = new Map();                                             // masked topic text -> its vector
  if (o.vecs) for (const [k, v] of o.vecs) vec.set(k, v);
  const shapeOf = (t) => { let s = shapes.get(t); if (!s) { s = shape(t); shapes.set(t, s); } return s; };
  /* reading the book is 0.2 s of work on a computer, close to 1 s on a phone: on a page it is done in slices of about 12 ms, so a tap or a typed letter in between is answered at once */
  const PAGE = typeof document !== 'undefined'; let slice = 0; const tired = () => PAGE && Date.now() - slice > 12, breath = () => new Promise((ok) => setTimeout(ok)).then(() => { slice = Date.now(); });
  async function read() {
    if (L.length && Date.now() - at < 60e3) return L; if (busy) return busy;
    busy = (async () => {
      if (o.asks && !ASK) { try { const j = await within(o.asks(), 4000); ASK = (j && j.ask) || {}; } catch (_) { ASK = {}; } }      // the everyday ways to ask for a topic (meaning-ask.json)
      let l = null; try { l = await o.book.lines(now()); } catch (_) { l = null; } if (!Array.isArray(l) || !l.length) { busy = null; return L; }
      const out = [], groups = new Map(); slice = Date.now();
      for (const x of l) {
        if (!x || !x.topic || !x.say) continue; if (tired()) await breath(); const texts = [x.topic].concat(arr(x.also)).filter(Boolean).slice(0, 6).map((t) => shapeOf(str(t))), S = texts[0].S;
        const acct = x.acct ? [].concat(x.acct) : S.a.length ? S.a : S.any25 ? (/rapid/i.test(x.topic) ? ['rapid1', 'rapid2'] : ['atlas', 'fresh25']) : [], key = texts.map((t) => t.text).join('|'); let g = groups.get(key);
        if (!g) { const more = arr(ASK && ASK[texts[0].text]).map((t) => shapeOf(str(t))); const own = texts.length; if (more.length) texts.push(...more); g = { own, i: groups.size, id: 'g' + groups.size, kind: 'text', phr: texts.map((t) => t.text), sides: sidesOf(x.topic), texts }; groups.set(key, g); }
        out.push({ line: x, g, acct, co: S.co, ev: S.ev, y: S.y, r50: S.r50, sides: x.pol ? { [x.pol]: 1 } : g.sides, core: S.core, monthIn: monthIn(x) });
      }
      const G = [...groups.values()]; if (PAGE) await breath(); const XN = createIndex(G); if (PAGE) await breath(); for (const g of G) { g.w = g.phr.map((p) => XN.words(p)); if (tired()) await breath(); } X = XN;
      const df = new Map(); G.forEach((g) => { const s = new Set(); g.w.forEach((w) => w.forEach((k) => s.add(k))); s.forEach((k) => df.set(k, (df.get(k) || 0) + 1)); }); X.known = (k) => df.has(k); X.idf = (k) => (df.has(k) ? Math.log(1 + G.length / df.get(k)) : 3);
      L = out; L.groups = G; at = Date.now(); busy = null; if (embed) fill(); return L;
    })(); return busy;
  }
  /* the vectors that did not come with the site (a new topic): made on the phone, a few at a time, never in the way */
  let filling = null;
  function fill() {
    if (filling || !embed || !L.groups) return filling; const want = []; (L.groups || []).forEach((g) => g.phr.forEach((p) => { if (!vec.has(p) && want.indexOf(p) < 0) want.push(p); })); if (!want.length) return null;
    filling = (async () => { for (let i = 0; i < want.length; i += 16) { const b = want.slice(i, i + 16), v = await embed(b); if (!v) break; b.forEach((t, j) => vec.set(t, v[j])); } if (typeof o.onVecs === 'function') o.onVecs(vec); })().catch(() => {}).then(() => { filling = null; }); return filling;
  }
  const within = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((ok) => setTimeout(() => ok(null), ms))]);

  async function score(q, op) {
    const l = await read(); if (!l.length) return { rows: [], by: 'words' };
    const t = now(), per = periodOf(q.replace(/\b(1st|2nd) (?=(one|rapid|r2|25|eval|account|atlas|zlar|small))/gi, ''), t), Q = shape(q, X.fix, per), S = Q.S, sides = sidesOf(q), kind = kindOf(q), qw = X.words(Q.text), today = ymd(t);
    let qv = null; if (embed) { if (filling && op && op.wait) await filling; qv = await within(embed([Q.text]), 1500); qv = qv && qv[0]; }
    const tot = [...qw].reduce((a, k) => a + X.idf(k), 0) || 1, gs = l.groups.map((g) => {
      let c = 0, lex = 0; g.phr.forEach((p, i) => { const v = qv && vec.get(p); if (v) { const d = dot(qv, v); if (d > c) c = d; } let hit = 0, all = 0; g.w[i].forEach((k) => { all += X.idf(k); if (qw.has(k)) hit += X.idf(k); }); const f = 2 * hit / (tot + all || 1) * (i < g.own ? 1 : qv ? 0 : LIMITS.askWords); if (f > lex) lex = f; });
      return { c, lex };
    });
    const seen = !!qv && gs.some((x) => x.c > 0), rows = [];
    for (const x of l) {
      if (op && op.pub && x.line.private) continue; const g = gs[x.g.i]; let s = seen ? 0.72 * g.c + 0.28 * g.lex : g.lex, why = '';
      // who
      if (S.a.length || S.any25) { const want = S.a.length ? S.a : ['atlas', 'fresh25', 'rapid1', 'rapid2']; if (x.acct.length) { if (!x.acct.some((a) => want.includes(a))) continue; s += 0.05; } else s -= 0.07; } else if (x.acct.length === 1) s -= 0.05;
      if (!!S.r50 !== !!x.r50) continue; if ((S.co || null) !== (x.co || null)) { if (S.co || x.co) continue; } if (S.y && x.y !== S.y) { if (x.y) continue; s -= 0.15; } else if (!S.y && x.y) s -= 0.04;
      if (S.ev && x.ev !== S.ev) { if (x.ev) continue; s -= 0.15; } else if (!S.ev && x.ev) s -= 0.05; if (!!S.core !== !!x.core && x.ev) s -= 0.1;
      // when
      const d = x.line.day, w = x.line.week, m = x.line.month;
      if (per.any && !(per.month && x.monthIn && x.monthIn === MON[+per.month.slice(5) - 1])) { if (per.day) { if (d) { if (d !== per.day) continue; s += 0.06; } else if (w || m) continue; else s -= 0.1; } else if (per.week) { if (w) { if (w !== per.week) continue; s += 0.06; } else if (d) { if (mondayOf(d) !== per.week) continue; s -= 0.06; } else if (m) continue; else s -= 0.1; } else if (per.month) { if (m) { if (m !== per.month) continue; s += 0.06; } else if (d) { if (d.slice(0, 7) !== per.month) continue; s -= 0.06; } else if (w) continue; else s -= 0.07; } }
      else if (kind === 'date' && d) s += PAST.test(Q.plain) === (d <= today) ? 0.05 : -0.12;                     // "when does Tesla report": the day to come, "when did it": the day gone
      else if (d && d !== today) s -= 0.09; else if (w || m) s -= 0.05;
      // which side
      const mine = x.sides; let bad = false; for (const k of Object.keys(sides)) { if (mine[OPP[k]] && !mine[k]) { if (x.line.pol) bad = true; else s -= 0.12; } else if (mine[k]) s += 0.03; } if (bad) continue;
      // the kind of answer he wants: a day for "when", a figure for "how much", the reason for "why"; a definition only when he asks for one
      if (x.isDef == null) x.isDef = / means: /.test(x.line.say); s -= x.isDef ? (/^(money|count|percent|date|time)$/.test(kind) ? 0.15 : DEF.test(Q.plain) ? 0 : 0.08) : misses(kind, x.line.say);
      if (kind === 'date' && !PAST.test(Q.plain) && /\bsince (Mon|Tue|Wed|Thu|Fri|Sat|Sun)/.test(x.line.say)) s -= 0.14;      // "when does it come back" is not "since when"
      if (x.isDef && x.g.w.every((w) => [...qw].some((k) => !w.has(k) && X.known(k) && !/^(what|mean|explain)$/.test(k)))) s -= 0.2;      // "trailing drawdown" is not "drawdown"
      if (/^(Decision "|If you do not answer)/.test(x.line.say) && !DECIDE.test(Q.plain)) s -= 0.15;
      rows.push({ line: x.line, g: x.g.i, far: (S.a.length > 0 && !x.acct.length) || (per.any && !(d || w || m || x.monthIn) && !(per.month && new RegExp(`\\b${MON[+per.month.slice(5) - 1]}`, 'i').test(x.line.say))), score: s, c: g.c, lex: g.lex, dated: !!(d || w || m) });
    }
    if (per.any && !per.month && rows.some((r) => r.dated)) rows.forEach((r) => { if (!r.dated) r.score -= 0.12; });      // he names a day that is on file: the lines of that day first
    rows.sort((a, b) => b.score - a.score); const odd = / (my|our) /.test(Q.plain) && Q.text.split(' ').some((w) => w.length > 3 && X.words(w).size > 0 && [...X.words(w)].every((k) => !X.known(k)));      // "my locker code": a thing of his that no line speaks of
    const bare = ![...qw].some((k) => !/^(account|company|one|on|day|week|month|now|today|right|tell|show|give)$/.test(k));      // "is lit on": only a name, nothing said about it
    return { rows, by: seen ? 'meaning' : 'words', S, per, sides, kind, q: Q, bare, odd };
  }
  const sameSay = (a, b) => { const f = figures(a.say), g = figures(b.say); return f.length > 0 && g.length > 0 && (f.every((x) => g.includes(x)) || g.every((x) => f.includes(x))); };
  async function find(q, op) {
    const r = await score(str(q).slice(0, 400), op), n = (op && op.n) || 5, k = LIMITS, m = r.by === 'meaning', top = r.rows[0], out = r.rows.slice(0, n).map((x) => ({ line: x.line, score: +x.score.toFixed(4), sure: false, c: x.c, lex: x.lex })); if (!top) return Object.assign(out, { by: r.by });
    const o2 = r.rows.find((x) => x !== top && !sameSay(top.line, x.line)), gap = top.score - (o2 ? o2.score : 0); out[0].gap = +gap.toFixed(4); out[0].sure = !r.bare && !(top.far && r.S.a.length) && top.score >= (m ? k.sure : k.wordsSure) && gap >= (m ? k.gap : k.wordsGap); out[0].near = !(r.odd && !(top.c > 0.6)) && top.score >= (m ? k.near : k.wordsNear) + (top.far ? 0.2 : 0);      // he named an account or a day and the line has neither: it has to be nearer
    return Object.assign(out, { by: r.by, S: r.S, sides: r.sides, kind: r.kind, per: r.per });
  }
  async function pack(q, maxTokens, op) {
    const r = await score(str(q).slice(0, 400), { ...(op || {}), pub: true }), max = (maxTokens || 1500) * 3.6, out = []; let n = 0;
    for (const x of r.rows) { if (out.length >= 30) break; const s = x.line.say; if (out.some((y) => y === s)) continue; if (n + s.length + 3 > max) { if (out.length > 12) break; continue; } out.push(s); n += s.length + 3; }
    return out.map((s) => '- ' + s).join('\n');
  }
  /* yes or no first, when the line decides it by itself; else nothing: a wrong yes is worse than none */
  function lead(q, hit, f) {
    const t = hit.line.say, n = plain(q), side = f.sides || {}; if (/^(yes|no)\b/i.test(t) || !/^ (so |and |ok )*(is|are|was|were|am|do|does|did|can|could|has|have|will|may) /.test(n)) return '';
    if (/ (or|which|how|what|when|why|who) /.test(n)) return ''; let m = / (\d+) (micros?|minis?) /.exec(n);
    if (m) { const k = new RegExp(`(?:up to|at most|most|maximum|max|limit)[^.]*?(\\d+) ${m[2].replace(/s$/, '')}|(\\d+) ${m[2].replace(/s$/, '')}s?[^.]*(?:at most|at once|max|the most|limit)`, 'i').exec(t); if (k) return +m[1] <= +(k[1] || k[2]) ? 'Yes. ' : 'No. '; return ''; }
    if (/ (not|never|without|no|if|still|enough) /.test(n) || hit.line.day && !f.per.any) return '';
    const up = /\b(?:is|are|was) up\b|\bmade \$/.test(t), down = /\b(?:is|are|was) down\b|\blost \$/.test(t); if (up === down) return ''; const asks = / (up|green|ahead|positive|profitable|profit|made|make|winning|in the money) /.test(n) ? 'up' : / (down|red|behind|negative|underwater|lost|lose|losing) /.test(n) ? 'down' : '';
    return asks && !(side.up && side.down) ? ((asks === 'up') === up ? 'Yes. ' : 'No. ') : '';
  }
  /* "which is closer to passing, the 50k or rapid 1": the same line for both, and who by the figures themselves */
  const firstNum = (t) => { const m = /(-|\+)?\$?(\d[\d,]*(?:\.\d+)?)( in 100|%)?/.exec(str(t).replace(/#\d|\b\d+K\b|\b\d+-month\b|\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}\b/g, ' ')); return m ? { v: (m[1] === '-' ? -1 : 1) * +m[2].replace(/,/g, ''), u: m[3] || '$' } : null; };
  async function versus(q) {
    const S = shape(q, X && X.fix).S, n = plain(q); if (S.a.length !== 2) return null; const less = / (closer|closest|nearer|nearest|less|least|lower|smaller|worse|sooner|cheaper|quicker|faster) /.test(n), more = / (more|most|bigger|higher|better|likelier|larger|safer|roomier) /.test(n); if (less === more) return null;
    const r = await score(q); if (!r.rows.length) return null; const by = S.a.map(() => null), g = r.rows.find((x) => x.line.acct && S.a.every((a) => L.some((y) => y.line.acct === a && y.g.i === x.g))); if (!g || g.score < (r.by === 'meaning' ? LIMITS.near : LIMITS.wordsNear)) return null;
    S.a.forEach((a, i) => { by[i] = r.rows.find((x) => x.g === g.g && x.line.acct === a); }); if (!by[0] || !by[1]) return null; const v = by.map((x) => firstNum(x.line.say)); if (!v[0] || !v[1] || v[0].u !== v[1].u || v[0].v === v[1].v) return { hits: by, head: '', sure: true };
    const w = (v[0].v < v[1].v) === less ? 0 : 1, name = by[w].line.name || (/^(?:The [\w -]+? of |The chance that )?((?:Zlarior|ATLAS|Rapid)(?: EOD)?(?: \d+K| funded)?(?: #2)?)/.exec(by[w].line.say) || [])[1]; return { hits: by, head: name ? `${name}. ` : '', sure: true };
  }
  /** without a key: the line, or the closest one or two, or nothing. head goes in front of the lines. */
  async function answer(q) {
    await read(); const v = await versus(q); if (v) return v; const f = await find(q, { n: 6 }), top = f[0]; if (!top) return null;
    if (top.sure) return { sure: true, hits: [top], head: lead(q, top, f), by: f.by }; if (!top.near) return { sure: false, hits: [], head: '', by: f.by };
    const two = f.find((x, i) => i && top.score - x.score < 0.08 && !sameSay(top.line, x.line)); return { sure: false, hits: two ? [top, two] : [top], head: 'Closest I have: ', by: f.by };
  }
  /** another module's answer against the best line: does it hold the same figures, and how near is each to the question? */
  async function judge(q, text, top) {
    const f = figures(top.say), g = figures(text), holds = f.length > 0 && f.every((x) => g.includes(x));
    if (holds || !embed) return { holds, rule: null, line: null }; const cut = (t) => shape(str(t).replace(/([a-z)%\d]\.) /g, '$1\n').split('\n')[0].slice(0, 220)).text, v = await within(embed([shape(q, X.fix, periodOf(q, now())).text, cut(text), cut(top.say)]), 2500); return v ? { holds, rule: dot(v[0], v[1]), line: dot(v[0], v[2]) } : { holds, rule: null, line: null };
  }
  // the lines one exact answer needs: the book's first areas, without waiting for the other hundred files
  const quick = async () => { if (o.book && typeof o.book.first === 'function') { try { const l = await o.book.first(now()); if (Array.isArray(l) && l.length) return l.map((line) => ({ line })); } catch (_) { /* the whole book below */ } } return read(); };
  /** "how did we do this month", "are we up or down for december": money of one month has ONE right line, the month's own total, never its best day (12-25) */
  async function monthMoney(q) {
    const n = plain(q), per = periodOf(q, now()); if (!per.month || per.day || per.week || !/ (we|i|us|our|my|me|account|accounts|bots?|trading|atlas|lit|zlarior|rapids?|builder|25k|50k|month) /.test(n) || / (yields?|rates?|treasur\w*|tbill|gamma|oil|dollar index|bitcoin|crypto|company|companies|earnings|signals?|setups?|levels?|volume|orders?|weeks?|since|until|by|first|second|half|early|late|middle|end|how can|can i|can we|could|should|more|need|better|improve|yours?|did you|do you|sleep|gym|weight|studied|worked) /.test(n) || !/ (up|down|make|made|making|lose|lost|losing|profit\w*|pnl|p l|do|did|doing|done|look|looks|looking|going|go|went|results?|money|total|net|green|red|earn|earned|month so far) /.test(n)) return null;
    if (/ (spend|spent|spending|bills?|budget|rent|agency|clients?|calls?|leads?|websites?|kalshi|payouts?|pay|paid|pass|passed|passing|odds|chances?|likely|will|if|expect\w*|backtest\w*|tested|best|worst|biggest|smallest|average|days?|longs?|shorts?|nq|es|market|nasdaq|vix|fees?|costs?|goals?|targets?|planner|tasks?|shifts?|jobs?|income|tips|paycheck|trades?|rate|wins?|won|room|drawdown|cpi|fed|news|gold|silver|why|when|plan|calendar|birthday|happened|happen) /.test(n)) return null;
    const l = await quick(), a = shape(q, X && X.fix).S.a; if (a.length > 1) return null; const id = `month.${per.month}.${/ (lit|zlarior bot) /.test(n) ? 'bot-LIT.' : a.length ? a[0] + '.' : ''}usd`, x = l.find((y) => y.line.id === id); return x ? x.line : null;
  }
  /** a small set of questions with ONE right answer that the older rules got wrong in exam 5 (12-25): "what if" sums on an account, what a payout level gives, who is first,
   *  an account that does not exist. Every figure is read from the book's own lines; anything that does not fit exactly is left to the finder. -> { id, say, page, from } | null */
  const Money = createMoney({ who: (t) => { const S = shape(t, X && X.fix).S; return { a: S.a, any25: S.any25, r50: S.r50, lit: / (lit|zlarior) bot | lit /.test(plain(t)) }; }, period: periodOf });
  const ctxOf = (c) => ({ last: '', said: '', ...(c || {}), now: now() });
  /** what an answer to a money, rule or date question must carry, and whether a text does (money.js) */
  const wants = (q, c) => { try { return Money.wants(str(q).slice(0, 400), ctxOf(c)); } catch (_) { return null; } }, carries = (w, t) => (w ? Money.carries(w, t) : '');
  async function exact(q, c) {
    const l0 = await quick(), at = new Map(l0.map((x) => [x.line.id, x.line])); let sum = null; try { sum = Money.solve(str(q).slice(0, 400), { line: (id) => at.get(id) || null, all: l0, now: now() }, ctxOf(c)); } catch (e) { sum = null; if (o.onError) o.onError(e); } if (sum) return sum;
    const mm = await monthMoney(q); if (mm) return { ...mm, say: `${mm.say}\nTrades closed by hand can be missing from the log: the account balances are the truth.` };
    const S0 = shape(q, X && X.fix), n = S0.plain, A = S0.S.a, l = await quick(), L1 = (id) => { const x = l.find((y) => y.line.id === id); return x ? x.line : null; }, per = periodOf(q, now());
    const usd = (v) => (v < 0 ? '-$' : '$') + Math.abs(v).toLocaleString('en-US', { maximumFractionDigits: 2, minimumFractionDigits: Math.round(v * 100) % 100 ? 2 : 0 }), one = (id, i) => { const x = L1(id), m = x && [...x.say.replace(/\b\d+K\b/g, '').matchAll(/([+-]?)\$([\d,]+(?:\.\d+)?)/g)][i || 0]; return m ? (m[1] === '-' ? -1 : 1) * +m[2].replace(/,/g, '') : null; };
    const out = (id, say, src) => { const b = L1(src); return b ? { ...b, id, say } : null; }, line = (id) => L1(id), has = (r) => r.test(n);
    // the dollars he names: no account size, no "#2", no clock, no count of points or contracts
    const amt = [...n.replace(/ #\d+/g, ' ').matchAll(/ (\$)?(\d+(?:\.\d+)?)(k)?(?= (?!am |pm |points? |pts |micros? |minis? |contracts? |days? |weeks? |months? |trades? |in 100 |percent |% ))/g)].map((m) => ({ v: +m[2] * (m[3] ? 1000 : 1), d: !!m[1] })).filter((x) => x.v >= 20 && x.v !== 25000 && x.v !== 50000 && (x.d || x.v < 2020 || x.v > 2029)).map((x) => x.v), N = amt.length === 1 ? amt[0] : null;
    const NAME = { zlarior: 'Zlarior 50K', fresh25: 'Zlarior 25K #2', atlas: 'ATLAS funded', rapid1: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2' }, k = A.length === 1 ? A[0] : null, plan = { zlarior: 'builder_50k', fresh25: 'builder_25k', atlas: 'builder_25k', rapid1: 'rapid25', rapid2: 'rapid25' }[k] || (A.length && A.every((x) => /rapid/.test(x)) ? 'rapid25' : S0.S.any25 && !A.length ? 'builder_25k' : null);
    /* an account he does not have */
    if (!has(/ (buy|get|getting|add|another|should|if i|when i|open|opened|bought|cost|price|limit|allowed|hold|chart|trade|trades|payout|payouts|check|day|time|half|quarter|week|loss|win|entry|bot|rule|idea|version) /)) {
      const w = / (third|3rd|fourth|4th|fifth|5th) (rapid|zlarior|lit|atlas|builder|50k) /.exec(n) || (/ (rapid|zlarior|lit|atlas) (?:eod )?(?:25k )?(?:#|number |num |no )?(3|4|5|three|four|five) (?!days? |times? |micros? |minis? |points? |pts |weeks? |months? |year |hours? |am |pm |percent |% |more |accounts? |evals? )/.exec(n) || []).slice(0, 3).reverse(), t = w && w.length >= 2 ? [w[0], w[1]].concat(w[2] || []).join(' ') : '';
      if (/rapid/.test(t)) return out('no.rapid3', `There is no third Rapid. You have two: Rapid EOD 25K and Rapid EOD 25K #2.\n${(line('accts.count') || {}).say || ''}`.trim(), 'accts.count');
      if (/zlarior|lit|builder/.test(t)) return out('no.zlarior3', `There is no third one. Zlarior has two accounts: Zlarior 50K and Zlarior 25K #2.\n${(line('accts.count') || {}).say || ''}`.trim(), 'accts.count');
      if (/ (second|2nd|other|third|3rd) atlas | atlas (account |acct |funded )?(#2|#3|number 2|number two|number 3|number three) /.test(n) && !has(/ rapid /)) return out('no.atlas2', `There is only one ATLAS account, the funded 25K. (The ATLAS bot is also set up for both Rapids.)\n${(line('acct.atlas.balance') || {}).say || ''}`.trim(), 'acct.atlas.balance');
      if (/ (second|2nd|other) 50k | 50k (#2|number 2|number two) /.test(n)) return out('no.50k2', `There is only one 50K, Zlarior 50K.\n${(line('acct.zlarior.balance') || {}).say || ''}`.trim(), 'acct.zlarior.balance');
    }
    /* who is first */
    const LOSE = / (lost|lose|loses|losing|die|dies|dying|dead|blow|blows|blown|blowing|bust|busts|fail|fails|failing|killed) /, MOST = / (most likely|likeliest|highest (chance|odds|risk)|biggest (chance|risk)|best odds|best chance|most (danger|risk)|gonna|going to|probably) /, WHO = / (which|what|who|whos|whats) /;
    if (!A.length && !per.any && has(WHO) && !has(/ (bot|strategy|company|stock|idea|why|half a year|6 month|long run|less|not) /)) {
      if (has(LOSE) && (has(MOST) || has(/ first /)) && has(/ (eval|evals|account|accounts|one|acct|accts) /) && !has(/ (trades?|clock|deadline|inactive|inactivity|close|closed) /)) return line('odds.danger');
      if (has(/ least likely | lowest (chance|odds) | worst (chance|odds) /) && has(/ (pass|passes|make it|makes it) /)) return line('odds.worst');
      if ((has(MOST) || has(/ first /)) && has(/ (pass|passes|make it|makes it) /) && has(/ (eval|evals|account|accounts|one|acct) /)) return line('odds.best');
    }
    /* the 7-day clock of every account at once */
    if (!A.length && !has(/ (market|bill|bills|client|clients|will i get|payout|agency|kalshi|positions?) /) && ((has(/ (closed?|closes|die|dies|lapse|lapses|expires?|run out|runs out|close) /) && has(/ (first|soonest|how many|which) /) && has(/ (nobody trades|no trades?|without a trade|dont trade|didnt trade|doesnt trade|nothing trades|skip|inactive|inactivity|no trading) /)) ||
      (has(/ (start|turn on|run|open|fire up|launch) /) && has(/ (bot|bots|pc|ninjatrader|everything) /) && has(/ (instead of (mon|tues|wednes|thurs|fri)day|wait (until|till|til)|a day late|one day late|skip monday) /)))) { const d = line('accts.deadlines'); if (d) return { ...d, id: 'clock.list', say: `${d.say}\nA day later is too late for that account.` }; }
    /* everything together since the start */
    if (!A.length && !per.any && has(/ (up|down|ahead|behind|profit) /) && has(/ (total|together|combined|altogether|all (5|five)|every account|all (of )?(them|my accounts|the accounts|accounts)) /) && !has(/ (bot|odds|trades?|spent|cost|agency|payout|payouts|nq|market|kalshi|room) /)) return line('accts.upsum');
    if (k && !per.any && N == null && has(/ (from where it started|since (it|the|its) start(ed)?|since the beginning|from the start|from its start|since day one) /) && !has(/ (bot|trades?|odds) /)) return line(`acct.${k}.since`);
    if (per.month && !per.day && !per.week && !A.length && has(/ day /) && has(/ (worst|hurt|hurts|ugliest|roughest|biggest loss|lost the most|lost most|cost (me|us) (the )?most) /) && !has(/ (nq|market|vix|longs?|shorts?|account) /)) return line(`month.${per.month}.worst`);
    /* payouts */
    const PAY = / (payouts?|pay ?out|cash ?out|withdraw|withdrawal|pull|take out|checks?|get paid) /;
    if (plan && has(PAY) && N == null && !has(/ (odds|chances?|likely|first|when is|when do|when will|january|split|tax|taxes) /)) {
      if ((has(/ (between|apart) /) && has(/ (days?|long|wait|profit|make|need|gap) /)) || has(/ how often /) || (has(/ (after|once) /) && has(/ (next|another|again) /) && has(/ (long|days?|wait|soon|til|till|until) /))) return line(`pay.${plan}.often`);
    }
    if (has(/ after the first .*(payout|check|250|500) .*|(left|still in|stays?|remains?) .*after .*first /) && plan && has(/ (left|still in|stays?|remains?|remaining|in there) /) && !has(/ (split|tax|taxes|mine|pocket) /)) { const at = one(`pay.${plan}.firstat`), mn = one(`pay.${plan}.min`); if (at && mn && (N == null || N === mn)) return out('pay.left', `${usd(at - mn)} of profit stays: the first payout comes at ${usd(at)}, and ${usd(mn)} goes out. That ${usd(at - mn)} is the buffer you cannot withdraw.`, `pay.${plan}.buffer`); }
    if (plan && has(PAY) && N != null) {
      const at = one(`pay.${plan}.firstat`), mn = one(`pay.${plan}.min`), buf = one(`pay.${plan}.buffer`), mx = one(`pay.${plan}.max`), sp = /keep (\d+)%/.exec((line(`pay.${plan}.split`) || {}).say || ''), share = sp ? +sp[1] / 100 : null, who = k ? NAME[k] : (plan === 'rapid25' ? 'A Rapid EOD 25K' : 'A Builder 25K');
      const cnt = / (\d|two|three|four|five) (?:payouts?|checks?) (?:of|at|for) /.exec(n), c = cnt ? ({ two: 2, three: 3, four: 4, five: 5 }[cnt[1]] || +cnt[1]) : 0;
      if (c > 1 && share) return out('pay.many', `${c} payouts of ${usd(N)} are ${usd(c * N)}; ${usd(c * N * share)} of it is yours after the ${Math.round(share * 100)}% split. 30% of that, ${usd(c * N * share * 0.3)}, goes to the tax pot.`, `pay.${plan}.split`);
      const level = has(new RegExp(` (hits?|reach(es)?|gets? to|got to|is at|at|has|with|climbs? to|makes?|made|shows?) \\$?${N} `)) && !has(/ (split|tax|taxes|of my|mine|one day|in a day|a day|per day|every day|after) /);
      if (level && at && mn && buf != null && share) {
        const fund = k && k !== 'atlas' ? ' That counts only once it is funded: today it is still an eval.' : '';
        if (N < at) return out('pay.level', `${has(/ (can|could|is|does|enough) /) ? 'No.' : 'Not yet:'} ${who} can take its first payout at ${usd(at)} of profit; at ${usd(N)} it is ${usd(at - N)} short.${fund}`, `pay.${plan}.firstat`);
        const v = Math.min(mx || Infinity, N - buf); return out('pay.level', `${has(/ how (much|many|big) /) ? 'Up' : 'Yes, up'} to ${usd(v)} at ${usd(N)} of profit: ${usd(buf)} has to stay behind${mx && N - buf > mx ? ` and ${usd(mx)} is the most at a time` : ''}. ${usd(v * share)} of it lands with you.${plan === 'rapid25' ? '' : ' Your best day may be at most half of the profit.'}${fund}`, `pay.${plan}.maxat`) || out('pay.level', `${has(/ how (much|many|big) /) ? 'Up' : 'Yes, up'} to ${usd(v)} at ${usd(N)} of profit: ${usd(buf)} has to stay behind. ${usd(v * share)} of it lands with you.${fund}`, `pay.${plan}.buffer`);
      }
    }
    if (N != null && has(PAY) && has(/ split /) && has(/ (tax|taxes) /)) { const pl = plan || 'builder_25k', sp = /keep (\d+)%/.exec((line(`pay.${pl}.split`) || {}).say || ''); if (sp) { const y = N * sp[1] / 100; return out('pay.net', `${usd(y * 0.7)} is yours to keep: ${usd(N)} less MFFU's ${100 - sp[1]}% is ${usd(y)}, and 30% of that (${usd(y * 0.3)}) goes to the tax pot.${plan ? '' : ' On a Rapid you keep 90% instead of 80%.'}`, `pay.${pl}.split`); } }
    /* "if it loses 300", "can it survive 250", "if it makes 900" */
    if (k && N != null && !per.week && !per.month && !(per.day && per.day < ymd(now())) && (!has(PAY) || has(/ (makes?|gains?|earns?) /)) && has(/ (if|can|could|would|what happens|after|suppose|say) /) && !has(/ (odds|chances?|likely|did|per trade|a trade|each trade|risk|stop|size|balance of) /)) {
      const room = one(`acct.${k}.room`), dll = one(`acct.${k}.dll`), need = k === 'atlas' ? one('pay.atlas.togo') : one(`acct.${k}.to_pass`);
      if (has(/ (lose|loses|lost|losing|loss|drops?|dropped|down|survive|survives|gives? back|bleeds?|takes? a) /) && !has(/ (make|makes|gain|gains|win|wins) /) && room != null) {
        const stop = dll && N >= dll ? ` It is also at or over its ${usd(dll)} daily loss limit: in one day the account would be paused there until the next.` : '';
        return out('if.loses', N < room ? `It survives: ${NAME[k]} has ${usd(room)} of room, so a ${usd(N)} loss leaves about ${usd(room - N)}.${stop}` : `No: ${NAME[k]} has only ${usd(room)} of room, so a ${usd(N)} loss ends the account.${stop}`, `acct.${k}.room`);
      }
      if (has(/ (make|makes|made|gain|gains|win|wins|earns?) /) && need != null) { const left = need - N, r = /rapid/.test(k) ? ' A Rapid also needs at least 4 traded days, with no single day over 30% of the target.' : '';
        return out('if.makes', left > 0 ? `${usd(left)}: ${NAME[k]} needs ${usd(need)} ${k === 'atlas' ? 'to its first payout' : 'to pass'} now, less the ${usd(N)}.${r}` : `Nothing: ${NAME[k]} needs ${usd(need)} ${k === 'atlas' ? 'to its first payout' : 'to pass'} now, so ${usd(N)} covers it${left < 0 ? ` with ${usd(-left)} to spare` : ''}.${r}`, k === 'atlas' ? 'pay.atlas.togo' : `acct.${k}.to_pass`); }
    }
    if (plan === 'rapid25' && N == null && has(/ (least|minimum|min|fewest|how many) /) && has(/ days? /) && has(/ (pass|passes|passing) /) && !has(/ (odds|left|payouts?) /)) { const m = /at least (\d+) days/.exec((line('rules.rapid-eod-25k') || {}).say || ''); if (m) return out('rapid.days', `At least ${m[1]} traded days, with no single day over 30% of the target.`, 'rules.rapid-eod-25k'); }
    return null;
  }
  return { answer, judge, monthMoney, exact, wants, carries, ready: (o.lazy ? new Promise((ok) => { setTimeout(ok, o.lazy); const W = globalThis; if (W.JREADY && W.JREADY.asking()) ok(); else if (W.addEventListener) W.addEventListener('jarvis:asking', ok, { once: true }); }) : Promise.resolve()).then(read).then(() => true, () => false), read, find, pack, score, fill: () => read().then(fill), vec, shape: (t) => shape(t, X && X.fix), figures,
    setEmbed(f) { embed = f; model = f ? 'on' : model; if (f && L.length) return fill(); return null; }, status: () => ({ model, lines: L.length, groups: L.groups ? L.groups.length : 0, vecs: vec.size, by: embed ? 'meaning' : 'words' }) };
}
export default createMeaning;
