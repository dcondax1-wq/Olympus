/* JARVIS PHASE 2: "connected to everything" (owner 2026-12-20: "Start phase 2 finish Jarvis"). One ES module that answers the questions
 * about the NEW parts of Olympus, each answer with where its numbers came from and how old they are (reply.from), never a made-up number:
 *   the Data hubs           nq/hubs/index.json (the nightly run) + dayplan, today_grade + scores, gamma, liquidity, orderflow, intermarket,
 *                           twins + twin_days, edge, news (news reactions), earnings (Earnings radar), rates (Rates & Fed)
 *   the spiders' memory     nq/hubs/crawler.json (Scout: facts with their source, catches, the next thing it reads)
 *   before the bell         nq/hubs/bell.json (the 8:00 AM ET card: overnight NQ move, releases, days like this)
 *   the Obsidian brain      nq/hubs/brain_summary.json (ZEUS Brain, tools/obsidian_world.py: notes per area, the newest things learned, lessons)
 *   the 7-day clocks        the PC's k7 block through the live model (renaissance/ren-live.js), as the MFFU center shows it
 *   the money plan          business/plan.json (the Money plan page: 1,000 simulated runs, pass chances, $ a month, first payout)
 *   Personal (PRIVATE)      localStorage 'ren.personal.v1' (renaissance/personal.js: shifts, bills, dates, notes), read only
 *   Google (PRIVATE)        localStorage 'ren.personal.google.events' / '.counts' (personal_google.js: titles + times, unread count)
 * PRIVATE answers (reply.private = true) stay on this phone: the chain must never send them to an AI provider; facts() leaves them out
 * unless facts({ personal: true }). Futures data only (the hubs are built from NQ futures bars). No account ids, no owner name or email
 * (only the bot's name, window.OLYMPUS_NAMES.bot). No outside host: the site's own files and this phone's storage. Times in ET.
 * Read only: nothing here arms, sizes, places, books or changes anything.
 *
 *   const C = createConnect(opts?)
 *   C.match(q) -> 'c_<name>' | null              instant, no data (the chain asks it BEFORE answers.js)
 *   await C.ask(q) -> reply | null              reply = { text, say, links: [{ href, label }] (current pages, max 3), intent: 'c_<name>',
 *                                                          from: '<source> · <age>', private: boolean, nodata?: true (the file is missing) }
 *   await C.facts(o?) -> string                  every new part in one compact block (sources + ages) for the brain / the deep mode;
 *                                                Personal + Google only with o.personal === true
 *   opts = { getJSON(path) -> obj|null (default: fetch from the site root, cache 'no-cache'), storage (default localStorage),
 *            now() -> ms (default Date.now), model() -> { m, raw } | m | null (default: the page's live model, ren-live.js),
 *            botName (string | () => string) }
 * Each file is fetched at most once a minute (kept in memory). Plain ES2020 (Safari 15+), no regex lookbehind.
 * tests/test_jarvis_connect.mjs runs it in node. */

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const n2 = (v) => v.toFixed(2);
const txt = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f\u007f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 300);
const within = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((ok) => setTimeout(() => ok(null), ms))]);
const plural = (n, w, p) => `${n} ${n === 1 ? w : p || w + 's'}`;

const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();
const TTL = 60e3;          // one fetch of a file per minute at most
const FACTS_MAX = 4800;    // facts() fits the chain's 5,000-character slot for the smart brain
const OLD_H = 96;          // a file older than 4 days says so (a weekend + a holiday is not old)

import * as HOLD from '../olympus/hold.js?v=1';     // the one rule: no old forecast while trading is on hold

/* the files (paths from the site root) */
export const FILES = {
  index: 'nq/hubs/index.json', dayplan: 'nq/hubs/dayplan.json', grade: 'nq/hubs/today_grade.json', scores: 'nq/hubs/scores.json',
  gamma: 'nq/hubs/gamma.json', liquidity: 'nq/hubs/liquidity.json', orderflow: 'nq/hubs/orderflow.json', intermarket: 'nq/hubs/intermarket.json',
  twins: 'nq/hubs/twins.json', twin_days: 'nq/hubs/twin_days.json', edge: 'nq/hubs/edge.json', news: 'nq/hubs/news.json', vol: 'nq/hubs/vol.json',
  earnings: 'nq/hubs/earnings.json', rates: 'nq/hubs/rates.json', crawler: 'nq/hubs/crawler.json', bell: 'nq/hubs/bell.json',
  plan: 'business/plan.json', goals: 'business/goals.json', atlasonly: 'business/atlas_only.json', brain: 'nq/hubs/brain_summary.json',
};
/* this phone's keys (read only) */
export const KEYS = {
  personal: 'ren.personal.v1', lock: 'ren.personal.lock', home: 'ren.personal.home', gEvents: 'ren.personal.google.events',
  gCounts: 'ren.personal.google.counts', manual: 'jarvis.manualTrades', planMkt: 'plan.mkt',
};
/* the CURRENT pages an answer opens (paths from the site root; tests/test_jarvis_connect.mjs checks each exists and is no old screen) */
export const PAGES = {
  data: ['renaissance/data.html', 'Data'], bell: ['renaissance/data.html#dtBell', 'Before the bell'],
  market: ['nq/market.html', 'Market Brain'], grade: ['nq/market.html#gradeCard', "Market Brain's grade"],
  orderflow: ['nq/orderflow.html', 'Order flow'], liquidity: ['renaissance/hubs/liquidity.html', 'Liquidity map'],
  gamma: ['renaissance/hubs/gamma.html', 'Gamma field'], twins: ['renaissance/hubs/twins.html', 'Twin days'],
  scout: ['renaissance/hubs/scout.html', 'Scout, the crawler'], earnings: ['renaissance/hubs/earnings.html', 'Earnings radar'],
  rates: ['renaissance/hubs/rates.html', 'Rates & Fed'], events: ['renaissance/hubs/calendar.html', 'Event clock'],
  mffu: ['renaissance/mffu.html', 'MFFU center'], accounts: ['nq/accounts.html', 'Account details'],
  plan: ['business/plan.html', 'Money plan'], payouts: ['nq/payouts.html', 'Payouts'],
  personal: ['renaissance/personal.html', 'Personal'], work: ['renaissance/personal.html#work', 'Work schedule'],
  bills: ['renaissance/personal.html#bills', 'Bills'], dates: ['renaissance/personal.html#dates', 'Important dates'],
  notes: ['renaissance/personal.html#notes', 'Notes'], google: ['renaissance/personal.html#pGoogle', 'Personal: Google'],
  planner: ['renaissance/planner.html', 'Planner'], graph: ['renaissance/graph.html', 'Knowledge graph'],
};
const link = (id) => (PAGES[id] ? { href: SITE + PAGES[id][0], label: PAGES[id][1] } : null);

/* ------------------------------------------------------------------------------------------------ words + ET time */
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const DAY_RX = /^(\d{4})-(\d{2})-(\d{2})$/;
const okDay = (s) => typeof s === 'string' && DAY_RX.test(s);
const ymdParts = (s) => { const m = DAY_RX.exec(String(s || '').slice(0, 10)); return m ? [+m[1], +m[2], +m[3]] : null; };
const utcOf = (s) => { const p = ymdParts(s); return p ? Date.UTC(p[0], p[1] - 1, p[2]) : null; };
const wdOf = (s) => { const t = utcOf(s); return t == null ? -1 : new Date(t).getUTCDay(); };
export const addDays = (s, n) => { const t = utcOf(s); return t == null ? '' : new Date(t + n * 864e5).toISOString().slice(0, 10); };
const daysBetween = (a, b) => { const x = utcOf(a), y = utcOf(b); return x == null || y == null ? null : Math.round((y - x) / 864e5); };
/** 'Fri Dec 18' (+ the year when it is not this year) */
export function dname(s, todayYmd) {
  const p = ymdParts(s); if (!p) return '';
  return `${WD[wdOf(s)]} ${MON[p[1] - 1]} ${p[2]}${todayYmd && String(todayYmd).slice(0, 4) !== String(p[0]) ? ', ' + p[0] : ''}`;
}
const md = (s) => { const p = ymdParts(s); return p ? `${MON[p[1] - 1]} ${p[2]}` : ''; };
const relDays = (d, today) => { const n = daysBetween(today, d); return n == null ? '' : n === 0 ? 'today' : n === 1 ? 'tomorrow' : n === -1 ? 'yesterday' : n > 0 ? `in ${n} days` : `${-n} days ago`; };
let FMT = null;
/** New York wall-clock parts of epoch ms */
export function etParts(ms) {
  try {
    if (!FMT) FMT = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
    const p = {}; FMT.formatToParts(new Date(ms)).forEach((x) => { p[x.type] = x.value; });
    const ymd = `${p.year}-${p.month}-${p.day}`;
    return { ymd, h: (+p.hour) % 24, mi: +p.minute, wd: wdOf(ymd) };
  } catch (_) { const d = new Date(ms - 5 * 3600e3); return { ymd: d.toISOString().slice(0, 10), h: d.getUTCHours(), mi: d.getUTCMinutes(), wd: d.getUTCDay() }; }
}
/** epoch ms of a New York wall-clock time ('YYYY-MM-DD', 'HH:MM') */
export function etToMs(ymd, hm) {
  const p = ymdParts(ymd), m = /^(\d{1,2}):(\d{2})/.exec(String(hm || '00:00'));
  if (!p) return null;
  const want = Date.UTC(p[0], p[1] - 1, p[2], m ? +m[1] : 0, m ? +m[2] : 0);
  let t = want + 5 * 3600e3;
  for (let i = 0; i < 3; i++) { const q = etParts(t), got = utcOf(q.ymd) + (q.h * 60 + q.mi) * 60e3; if (got === want) break; t += want - got; }
  return t;
}
const hm12 = (h, mi) => `${h % 12 || 12}:${String(mi).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
const clock = (hhmm) => { const m = /^(\d{1,2}):(\d{2})/.exec(String(hhmm || '')); return m ? hm12(+m[1], +m[2]) : ''; };
/** the times the files carry: ISO with an offset ('-05:00' or '-0500'), '... ET', '... UTC', a bare date, epoch s / ms */
export function parseWhen(v) {
  if (typeof v === 'number' && Number.isFinite(v) && v > 0) return { ms: v > 1e12 ? v : v * 1000, dateOnly: false };
  const s = String(v == null ? '' : v).trim(); let m;
  if ((m = DAY_RX.exec(s))) return { ms: etToMs(s, '12:00'), dateOnly: true, ymd: s };
  if ((m = /^(\d{4}-\d{2}-\d{2})[T ](\d{1,2}:\d{2})(?::\d{2}(?:\.\d+)?)?\s*(ET|EST|EDT|NY)$/i.exec(s))) return { ms: etToMs(m[1], m[2]), dateOnly: false };
  if ((m = /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(:\d{2}(?:\.\d+)?)?\s*(UTC|GMT|Z)$/i.exec(s))) return { ms: Date.parse(`${m[1]}T${m[2]}${m[3] || ':00'}Z`), dateOnly: false };
  if ((m = /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})(:\d{2}(?:\.\d+)?)?([+-])(\d{2}):?(\d{2})$/.exec(s))) return { ms: Date.parse(`${m[1]}T${m[2]}${m[3] || ':00'}${m[4]}${m[5]}:${m[6]}`), dateOnly: false };
  const t = Date.parse(s);
  return Number.isFinite(t) ? { ms: t, dateOnly: false } : null;
}
/** 'today 9:25 AM ET' | 'Fri 9:25 AM ET' (this week) | 'Thu Nov 26 11:55 PM ET' */
export function stamp(ms, nowMs) {
  const p = etParts(ms), n = etParts(nowMs), dd = daysBetween(p.ymd, n.ymd), t = hm12(p.h, p.mi);
  return `${dd === 0 ? 'today' : dd > 0 && dd < 7 ? WD[p.wd] : dname(p.ymd, n.ymd)} ${t} ET`;
}
export function ago(sec) {
  const s = num(sec); if (s == null) return 'unknown';
  if (s < 90) return 'just now'; if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 48 * 3600) return `${Math.round(s / 3600)} h ago`; return `${Math.round(s / 86400)} days ago`;
}
const fmtIn = (ms) => { const m = Math.max(0, Math.round(ms / 60000)); if (m < 60) return `${m} min`; const h = Math.floor(m / 60), r = m % 60; if (h < 24) return r ? `${h} h ${r} min` : `${h} h`; return plural(Math.round(h / 24), 'day'); };
/* numbers */
export function usd(x, sign) {
  const v = num(x); if (v == null) return '-';
  const a = Math.round(Math.abs(v) * 100) / 100, whole = Math.round(a) === a;
  const s = whole ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (v < 0 && a > 0 ? '-' : sign && v > 0 && a > 0 ? '+' : '') + '$' + s;
}
const usd0 = (x, sign) => usd(num(x) == null ? null : Math.round(x), sign);
const pts = (x, d) => { const v = num(x); return v == null ? '-' : v.toLocaleString('en-US', { maximumFractionDigits: d == null ? 2 : d }); };
const signed = (x, d) => { const v = num(x); return v == null ? '-' : (v > 0 ? '+' : v < 0 ? '-' : '') + pts(Math.abs(v), d); };
const pctOf = (x, d) => { const v = num(x); return v == null ? '-' : `${pts(v, d == null ? 1 : d)}%`; };
/* no account ids in any answer: a run of 6+ digits (an account number, an accession number) never leaves this module */
const scrub = (s) => String(s == null ? '' : s).replace(/[A-Za-z]*\d{6,}[A-Za-z0-9]*/g, '(id hidden)');
/** the plain-words copy for the voice: no $ signs or symbols read out wrong (answers.js sayOf + points, basis points, ET) */
export function sayOf(t) {
  return String(t || '').replace(/\$(\d+(?:,\d{3})*)(\.\d\d)?/g, (m, a, c) => `${a}${c && c !== '.00' ? c : ''} dollars`)
    .replace(/(^|\s)-(\d[\d,.]* dollars)/g, '$1minus $2').replace(/\+(\d[\d,.]* dollars)/g, 'plus $1')
    .replace(/\/MNQ\b/g, ' per MNQ').replace(/(\d) ?pts\b/g, '$1 points').replace(/(\d) ?bp\b/g, '$1 basis points').replace(/~/g, 'about ')
    .replace(/%/g, ' percent').replace(/·/g, ',').replace(/\bET\b/g, 'Eastern').replace(/&/g, 'and').replace(/\s+/g, ' ').trim();
}
/** the first sentences of a text up to n characters (facts() lines) */
function short(t, n) {
  const s = String(t || ''); if (s.length <= n) return s;
  const cut = s.slice(0, n), i = Math.max(cut.lastIndexOf('. '), cut.lastIndexOf('; '));
  return (i > n * 0.4 ? cut.slice(0, i + 1) : cut.replace(/\s+\S*$/, '') + '…').trim();
}

/* ------------------------------------------------------------------------------------------------ the questions (instant, no data) */
const KEEP_S = /^(what|who|how|that|it|let|there|here|where|when|he|she)$/;
export const N = (q) => ' ' + String(q || '').toLowerCase().replace(/[’‘`]/g, "'").replace(/([a-z0-9]+)'s\b/g, (m, w) => (KEEP_S.test(w) ? w + 's' : w))
  .replace(/'/g, '').replace(/[^a-z0-9$%&#.+-]+/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
const R = (s) => new RegExp(s);
/* never ours: a change (this module only reads), a statement about something done (the brain logs it), the assistant's notes and reminders */
const GUARD = R('^ (add|create|delete|remove|cancel|set|change|edit|update|mark|book|schedule|log|save|put|move|rename|pay|clear) |^ (a )?new (shift|bill|date|birthday|note|event|meeting|appointment|task|reminder|spot)s? '
  + '|\\b(remind me|reminders?|remember|forget|note that|write down|jot|i paid|ive paid|i traded|ive traded|i placed|ive placed|i took a trade|i did it|i did the|i worked'
  + '|smart mode|ai key|voice mode|hands ?free)\\b');
const CO = '(nvidia|nvda|microsoft|msft|apple|aapl|amazon|amzn|broadcom|avgo|meta|facebook|alphabet|google|googl|tesla|tsla)';
const RELEASE = '(cpi|nfp|jobs|jobs report|payrolls|ppi|fomc|fed|claims|jobless claims|ism|release|releases|news|data|report|reports)';
const ACCTW = '\\b(bots?|atlas|zlarior|lit|ninjatrader|pc|strategy|edge|night shift|it work|that work)\\b|\\bwork on (?!(monday|tuesday|wednesday|thursday|friday|saturday|sunday|weekends?|weekdays|the weekend)\\b)|\\bwork on $';
/* [name, test(n)]: the first that fits answers (the order matters) */
const INTENTS = [
  ['gcal', (n) => !/\b(fed|fomc)\b/.test(n) && R('\\bgoogle (calendar|cal|events?|agenda|schedule)\\b|\\bgcal\\b|\\b(next|upcoming|first) (meeting|appointment|appt)s?\\b'
    + '|\\bany (meetings?|appointments?)\\b|\\b(meetings?|appointments?) (today|tomorrow|tonight|this week)\\b|\\bmy (meetings?|appointments?)\\b|\\bwhen is my (next )?(meeting|appointment)\\b').test(n)],
  ['gmail', (n) => /\bgmail\b|\bunread\b|\b(new|any) e-?mails?\b|\bmy (inbox|e-?mails?)\b|\bhow many e-?mails?\b|\bcheck (my )?e-?mail\b/.test(n)],
  ['work', (n) => !R(ACCTW).test(n) && !/\b(replace|quit|lose|leave|find|get|got|new|better|dream) (me at )?(my |a |the |this )?(\w+ )?job\b/.test(n) && R('\\bshifts?\\b|\\bwhen do i (work|start work|go to work|go in to work|get off work|get off|finish work|clock in|clock out)\\b'
    + '|\\b(do|am) i (work|working|have work)\\b|\\bwork schedule\\b|\\bmy (next )?(work|job)( schedule| shift)?\\b|\\bwhat time (do i (start work|get off|go to work)|is my shift)\\b|\\b(done|finished|off|out) (with |at |from |of )?(my )?work\\b|\\bwhen am i (off|done|free|working)\\b').test(n)],
  ['bills', (n) => /\bbills?\b|\bsubscriptions?\b|\bwhat do i owe\b(?!.*\b(?:tax|taxes|irs|mffu)\b)|\bautopay\b|\b(rent|mortgage|car payment|phone bill|utilities) (due|is due|this month)\b/.test(n) && !/\bdollar bills?\b/.test(n)],
  ['dates', (n) => R('\\bbirthdays?\\b|\\banniversar(y|ies)\\b|\\bimportant dates\\b|\\bmy dates\\b|\\b(licen[cs]e|registration|insurance|passport|lease|inspection)\\b.*\\b(expire[sd]?|expiring|expiry|expiration|due|renew\\w*|run out|up for renewal)\\b'
    + '|\\b(when|what) (does|do|is|are) my (licen[cs]e|registration|insurance|passport|lease)\\b').test(n)],
  ['personal', (n) => R('\\bpersonal (notes?|card|page|tab|summary|stuff|info|strip|today)\\b|\\bnotes? (on|in) (my )?personal\\b'
    + '|\\bwheres? (is |are |did i put |did i leave |do i keep )?(my|the|that) (spare )?(keys?|car title|title|warranty|papers|documents|passport|birth certificate|social security card)\\b').test(n)],
  ['brain', (n) => !/\babout (me|you|myself|yourself)\b|\bmy (notes|vault|obsidian)\b|\b(connected|linked|synced|connect|sync|link)\b/.test(n)
    && (/\bwhat (have|did|has) (we|olympus|you|the brain|zeus|jarvis|the obsidian) (learn|learned|learnt)\b|\bwhat (have|has) (we|olympus) (figured out|found out)\b/.test(n)
      || /\b(whats|what is|what are|anything) in (the |our )?(obsidian|zeus brain|vault|second brain)\b|\b(obsidian|zeus brain|second brain) (summary|stats|notes|headline)\b/.test(n)
      || /\bwhat (does|do) (the obsidian|olympus|zeus brain) know\b|\bhow (big|large) is (the )?(obsidian|zeus brain)\b|\bhow many notes\b/.test(n)
      || /\b(lessons|things) (we|olympus) (have |has )?learned\b|\bwhat (have we|has olympus) learned\b/.test(n))],
  ['clock', (n) => !/\brules?\b/.test(n) && R('\\b(7|seven) ?-?day clocks?\\b|\\bkeep ?-?alive\\b|\\binactivity clocks?\\b|\\bmffu clocks?\\b|\\blast (day|chance) to trade\\b'
    + '|\\bwhen must ([a-z0-9#]+ ){0,5}trade\\b|\\bwhen (does|do|should|will|has|have) ([a-z0-9#]+ ){0,5}(need to|have to|has to|got to) trade\\b'
    + '|\\b(need|needs|must|have|has) to trade by\\b|\\bwhich accounts? (need|needs|must|have|has) to trade\\b').test(n)],
  ['plan', (n) => /\bmoney plan\b|\b(6|six) ?-?months? (plan|forecast|outlook)\b|\bpass (chances?|odds|probabilit\w*|percent\w*)\b/.test(n)
    || /\b(chances?|odds|probabilit\w*) (of |to |that |for )?([a-z0-9#]+ ){0,4}pass(ing|es)?\b|\bhow likely\b.*\bpass\w*\b/.test(n)
    || /\b(next|first) payout\b.*\b(money )?plan\b|\bplans? (next|first) payout\b/.test(n)
    || ((/\bhow much\b.*\bthis month\b|\bwhat (will|could|can|should|might) (i|we) (make|earn|get) this month\b|\b(this months?|december) (plan|estimate|forecast|projection)\b/.test(n))
      && !/\b(did|made|have|has|earned|spent|spend|lost|so far|cost|costs|bills?|agency|kalshi|tax|taxes)\b/.test(n))],
  ['bell', (n) => /\bbefore the (bell|open)\b|\bovernight (move|moves|session|change|summary|recap)\b|\b(how did|what did) (nq|the market|futures|the futures|nasdaq) do overnight\b|\bwhat happened overnight\b/.test(n)
    || /\bwhat (do i need to|should i|to) know before (the )?(open|bell|market|session)\b|\bpre ?-?(market|open) (brief|summary|move|recap|report)\b|\bbell (card|brief|report)\b/.test(n)],
  ['hubs', (n) => /\bdata hubs?\b|\bhubs? (status|run|ok|built|build|updated|update)\b|\bnightly (run|build|job|update)s?\b|\bdid the (nightly|hubs?|hub build)\b|\bhow are the hubs\b|\bmarket brain hubs\b|\bwhich hubs\b/.test(n)],
  ['grade', (n) => !/\b(smart|ai|connect|key|groq|gemini|openrouter|brain ?view|galaxy)\b/.test(n)
    && (/\bbrain\b.*\b(do|did|score|scored|grade|graded|right|wrong|calls?|called|accura\w*|hit rate|report card|track record|record)\b/.test(n)
      || ((/\b(grade|grades|graded|report card|scorecard|score card)\b.*\b(brain|calls?|hubs?|forecasts?|predictions?)\b|\bhow (good|accurate) (were |are |is )?(the )?(forecasts?|predictions?|hubs?)\b|\b(forecasts?|predictions?|calls?) (right|graded)\b/.test(n))
        && !/\b(make|made|dial|dialed|phone|cold|sales|agency|mercury|leads?|clients?|caller)\b/.test(n)))],
  ['news', (n) => R(`\\bnews reactions?\\b|\\bnext big one\\b|\\b(reaction|reactions|move|moves|run|swing)s? (to|on|after|from|around) (the |a |an )?${RELEASE}\\b`
    + `|\\b(cpi|nfp|ppi|fomc|claims|ism|jobs report|payrolls) (reaction|reactions|move|moves|run|size)\\b`).test(n)
    || (R('\\bhow (much|far|big|hard|many points) (does|did|will|would|could|can|do|is) (nq|the market|it|price|futures|nasdaq)? ?(move|moves|run|runs|react|reacts|swing|swings|jump|jumps)\\b').test(n) && R(`\\b${RELEASE}\\b`).test(n))],
  ['earnings', (n) => !/\b(my|our|agency|mercury|clients?) earnings\b/.test(n) && (/\bearnings\b/.test(n)
    || R(`\\b${CO}\\b.*\\b(reports?|reporting|print|prints|results)\\b|\\bwhen (does|do|is|will) ${CO} (report|reporting|announce)\\b`).test(n))],
  ['scout', (n) => /\bspiders?\b|\bscout\b|\bcrawler\b|\bcrawl(ed|ing)?\b|\bfed ?-?speak\b|\bfed (speech|speeches|speakers?|officials?|governors?)\b|\bwho spoke\b/.test(n)
    || /\b(fomc|fed) minutes\b|\bminutes (of|from) the fed\b|\b(latest|newest|new|recent|any) (sec |company )?filings?\b|\bfilings?\b|\b10 ?-?[qk]s?\b|\b8 ?-?ks?\b|\bsec (filings?|edgar)\b|\bedgar\b|\bauctions?\b/.test(n)
    || /\b(whats|what is|anything) new from the (treasury|fed|sec)\b|\bnews from the (treasury|fed|sec)\b|\bfrom the treasury\b|\bwhat did (scout|the crawler|the spiders?) (find|learn|read|see|catch)\b/.test(n)
    || R(`\\b${CO}\\b.*\\b(revenue|margins?|eps|net cash|debt|buybacks?|growth|quarter)\\b`).test(n)],
  ['rates', (n) => /\byield curve\b|\byields?\b|\b(2|3|10|30|two|ten|thirty) ?-?(year|yr|month)s? (yield|treasury|treasuries|note|bond|rate)s?\b|\b10 ?-?year\b|\b2 ?-?year\b/.test(n)
    || /\btreasur(y|ies) (yields?|curve|rates?)\b|\binverted\b|\binversion\b|\bnext fed\b|\bfed (meeting|meetings|decision|rate|rates|funds|hike|cut|statement|redline|day)\b|\bfed funds\b/.test(n)
    || /\binterest rates?\b|\brate (hike|cut|decision|rise|raise)s?\b|\b(did|will|is) the fed (raise|cut|hike|hold|do|say|change)\b|\bwhat did the fed\b|\bfomc (statement|redline|wording)\b|\brates? (and|&) fed\b|\brates hub\b|\bbond market\b/.test(n)],
  ['gamma', (n) => /\bgamma\b|\bgex\b|\bdix\b|\bdark ?-?pools?\b|\bdealer (gamma|positioning|hedging)\b/.test(n)],
  ['liquidity', (n) => !/\b(sweeps?|grab|explain|define|definition|meaning|mean)\b|\bwhat is (a )?liquidity\b/.test(n)
    && /\bliquidity\b|\bstop pools?\b|\bmagnets?\b|\bwhere (do|does|will) (the )?dealers\b|\bdealers? (lean|want|pull)\b|\b(likeliest|most likely) (visit|level)\b/.test(n)],
  ['orderflow', (n) => /\border ?-?flow (brain|read|reads|say|says|saying|show|shows|showing|today|now|tell|telling|think|bias)\b|\bwhat (does|did|is) (the )?order ?-?flow (say|show|think|read)\b/.test(n)
    || /\bwho (was|is) in control\b|\babsorption\b|\bfootprint\b|\btape (read|reading|patterns?)\b/.test(n)],
  ['intermarket', (n) => /\bintermarket\b|\bcross ?-?market\b|\bregime\b|\btrend (day|or rotation|vs rotation|versus rotation)\b|\brotation day\b|\bvix\b|\bvxn\b|\bvolatility index\b/.test(n)
    || /\bnq (vs|versus|and|against) es\b|\bes (vs|versus|and) nq\b|\bsmt\b|\bother markets\b|\bdirection (lean|call)\b/.test(n)],
  ['twins', (n) => /\btwins?\b|\btwin days?\b|\blook ?-?alike (days?|trades?)\b|\bdays like (today|this|yesterday|friday|that)\b|\bsimilar (days|trades)\b|\bseen this before\b/.test(n)],
  ['edge', (n) => /\bedge (hub|context|today)\b|\bsetup quality\b|\b(long|short) quality\b|\bwin (chance|chances|odds|probability)\b|\bdoes context\b|\bcontext (hub|rank\w*|model)\b|\bquality of (the |todays )?setups?\b|\bsetup odds\b/.test(n)],
  ['dayplan', (n) => /\bday ?-?plan\b|\bdays plan\b|\bhow (big|wide|large|volatile) (a |of a |is |will )?(the |todays |tomorrows )?(day|range|move|session)\b|\bhow big .*\b(day|range)\b.*\bexpected\b/.test(n)
    || /\bexpected (day|range|move|day range)\b|\b(day|days|todays|daily) range\b|\bhow many points (will|could|can|is|does) (nq|it|the market)\b|\bgap fill\b|\b(pdh|pdl)\b/.test(n)
    || /\b(overnight|asia|london|prior day) (high|low)s? (get |be |getting )?(taken|swept|hit)\b|\bwill (the )?(overnight|asia|london|prior day) (high|low)\b/.test(n)],
];
/** 'c_<name>' when the question is about one of the new parts, else null (instant: no data) */
export function match(q) {
  const n = N(q);
  if (n.length < 3 || GUARD.test(n)) return null;
  for (const [id, t] of INTENTS) { try { if (t(n)) return 'c_' + id; } catch (_) { /* next */ } }
  return null;
}

/* ------------------------------------------------------------------------------------------------ the module */
export function createConnect(opts) {
  const o = isObj(opts) ? opts : {};
  const now = () => { try { const v = typeof o.now === 'function' ? o.now() : Date.now(); const t = v instanceof Date ? v.getTime() : +v; return Number.isFinite(t) ? t : Date.now(); } catch (_) { return Date.now(); } };
  const storage = () => { try { if (o.storage !== undefined) return o.storage; return typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } };
  const sget = (k) => { try { const s = storage(); return s ? s.getItem(k) : null; } catch (_) { return null; } };
  const sjson = (k) => { const v = sget(k); if (v == null) return null; try { return JSON.parse(v); } catch (_) { return null; } };
  const bot = () => {
    try { const v = typeof o.botName === 'function' ? o.botName() : o.botName; if (v) return txt(v, 24); } catch (_) { /* default */ }
    try { const w = typeof window !== 'undefined' && window.OLYMPUS_NAMES; if (w && w.bot) return txt(w.bot, 24); } catch (_) { /* default */ }
    return 'Zlarior';
  };
  const rename = (s) => { const b = bot(); return scrub(String(s == null ? '' : s).replace(/\bZlarior\b/g, b).replace(/\bLIT\b/g, b)); };

  /* the site's files: fetched at most once a minute, kept in memory; a failed one = null (said so in the answer) */
  const getJSON = typeof o.getJSON === 'function' ? o.getJSON : async (path) => {
    if (typeof fetch !== 'function') return null;
    try {
      const c = typeof AbortController === 'function' ? new AbortController() : null, tm = setTimeout(() => { if (c) c.abort(); }, 8000);
      const r = await fetch(new URL(path, SITE).href, { cache: 'no-cache', signal: c ? c.signal : undefined });
      clearTimeout(tm);
      return r && r.ok ? await r.json() : null;
    } catch (_) { return null; }
  };
  const mem = new Map();
  const load = (key) => {
    const path = FILES[key] || key, t = Date.now(), hit = mem.get(path);
    if (hit && t - hit.at < TTL) return hit.p;
    const p = Promise.resolve().then(() => getJSON(path)).then((j) => (isObj(j) ? j : null), () => null);
    mem.set(path, { at: t, p });
    return p;
  };
  /* the live model (the 7-day clocks): handed in, else the page's own (ren-live.js, the copy the Renaissance pages already hold) */
  const getModel = async () => {
    if (typeof o.model === 'function') return o.model();
    if (typeof window === 'undefined') return null;
    let Rv = window.REN && typeof window.REN.model === 'function' ? window.REN : null;
    if (!Rv) { try { Rv = await import('../renaissance/ren-live.js?v=d18'); } catch (_) { Rv = null; } if (window.REN && typeof window.REN.model === 'function') Rv = window.REN; }
    if (!Rv || typeof Rv.model !== 'function') return null;
    const L = Rv.last || {}, s = Date.now() / 1000;
    if (L.m && L.raw && s - L.m.now < 120) return { m: L.m, raw: L.raw };
    try { const raw = await Rv.load(); return { m: Rv.model(raw, Date.now() / 1000), raw }; } catch (_) { return L.m ? { m: L.m, raw: L.raw || {} } : null; }
  };
  const liveModel = async () => {
    const x = await within(Promise.resolve().then(getModel), 9000);
    if (!isObj(x)) return null;
    if (isObj(x.m)) return { m: x.m, raw: obj(x.raw) };
    return { m: x, raw: {} };
  };

  /* ---------------------------------------------------------------------------------------------- reply helpers */
  const when = (v) => parseWhen(v);
  const ageH = (w) => (w ? (now() - w.ms) / 3600e3 : null);
  const isOld = (w, h) => { const a = ageH(w); return a != null && a > (h || OLD_H); };
  /** '<label> · <verb> <stamp>' (+ ' · N days old') */
  function fromOf(label, w, opt) {
    const x = opt || {}, nowMs = now();
    if (!w) return `${label} · no date in the file`;
    const base = w.dateOnly ? `${label} · ${x.verb || 'data to'} ${dname(w.ymd, etParts(nowMs).ymd)}` : `${label} · ${x.verb ? x.verb + ' ' : ''}${stamp(w.ms, nowMs)}`;
    const a = ageH(w);
    return a != null && a > (x.oldH || OLD_H) ? `${base} · ${Math.round(a / 24)} days old` : base;
  }
  function reply(id, text, from, linkIds, priv, extra) {
    const t = txt(scrub(text), 1500), links = arr(linkIds).map(link).filter(Boolean).slice(0, 3);
    return Object.assign({ text: t, say: sayOf(t), links, intent: 'c_' + id, from: txt(scrub(from), 220), private: !!priv }, extra || {});
  }
  /** a file that did not load: say which and where to look (nodata: the chain may let another module try first) */
  const missing = (id, what, file, linkIds, label) => reply(id, `I cannot read ${what} right now (${file} did not load). Open ${PAGES[arr(linkIds)[0]] ? PAGES[arr(linkIds)[0]][1] : 'Data'} to check.`,
    `${label || what} · not loaded`, linkIds, false, { nodata: true });
  const today = () => etParts(now()).ymd;
  const rowOf = (list, rx) => arr(list).find((r) => isObj(r) && rx.test(String(r.k || ''))) || null;
  const rowLine = (r) => (r ? `${txt(r.k, 80)}: ${txt(r.v, 160)}` : '');
  const oldNote = (w, what) => (isOld(w) ? ` Old: ${what} is ${Math.round(ageH(w) / 24)} days old.` : '');

  /* ---------------------------------------------------------------------------------------------- the answers */
  const A = {};

  /* the Data hubs: the nightly run + each Market Brain hub's own date */
  const HUBNAME = { dayplan: 'day plan', news: 'news reactions', liquidity: 'liquidity', twins: 'twins', intermarket: 'cross-market', orderflow: 'order flow', edge: 'edge' };
  A.hubs = async () => {
    const I = await load('index');
    if (!I) return missing('hubs', 'the Data hubs list', FILES.index, ['data', 'market'], 'Data hubs nightly run');
    const ids = arr(I.hubs).map(String).filter((x) => /^[a-z_]{2,20}$/.test(x)), ny = obj(I.nightly), steps = obj(ny.steps), hs = obj(steps.hubs);
    const files = await Promise.all(ids.map((id) => (FILES[id] ? load(id) : Promise.resolve(null))));
    const bad = ids.filter((id) => hs[id] && hs[id].ok === false).map((id) => HUBNAME[id] || id).concat(arr(ny.failed).map((x) => txt(x, 30)));
    const old = ids.filter((id, i) => files[i] && isOld(when(files[i].asof), 7 * 24)).map((id, i) => HUBNAME[id] || id);
    const fin = when(ny.finished || I.asof), g = obj(steps.grade);
    const parts = [`The nightly run ${ny.ok === false || bad.length ? 'had trouble' : 'finished OK'}${fin ? ' ' + stamp(fin.ms, now()) : ''}: ${plural(ids.length, 'Market Brain hub')} (${ids.map((id) => HUBNAME[id] || id).join(', ')}).`];
    if (bad.length) parts.push(`Failed: ${[...new Set(bad)].join(', ')}.`);
    if (old.length) parts.push(`Old data inside: ${old.join(', ')} (its newest file is over a week old).`);
    if (g.text) parts.push(`Grade: ${txt(g.text, 140)}.`);
    parts.push('The Data tab also has 10 3D hubs: Market terrain, Volatility weather, Event clock, Research galaxy, Liquidity map, Gamma field, Twin days, Scout, Earnings radar, Rates & Fed.');
    return reply('hubs', parts.join(' '), fromOf('Data hubs nightly run', fin), ['data', 'market']);
  };

  /* the day plan: what to expect in NQ today (NQ futures model, cut at 1:55 AM and 9:25 AM ET) */
  A.dayplan = async (q, n) => {
    const D = await load('dayplan');
    if (!D) return missing('dayplan', 'the day plan', FILES.dayplan, ['market', 'data'], 'Day plan (NQ futures model)');
    const w = when(D.asof), t = today(), day = okDay(obj(D.plan).day) ? D.plan.day : w ? etParts(w.ms).ymd : '', list = arr(D.today);
    const rng = rowOf(list, /^NY RTH range$/i), parts = [];
    let head = '';
    if (/\bgap fill\b/.test(n)) head = rowLine(rowOf(list, /^Gap fill/i)) + (rowOf(list, /^Gap fill/i) ? ` (${txt(rowOf(list, /^Gap fill/i).why, 90)}).` : '');
    else if (/\b(pdh|prior day high)\b/.test(n)) head = rowLine(rowOf(list, /^PDH taken in RTH/i)) + '.';
    else if (/\b(pdl|prior day low)\b/.test(n)) head = rowLine(rowOf(list, /^PDL taken in RTH/i)) + '.';
    else if (/\bovernight (high|low)\b/.test(n)) head = [rowOf(list, /^Overnight high taken/i), rowOf(list, /^Overnight low taken/i)].filter(Boolean).map(rowLine).join('; ') + '.';
    else if (/\b(asia|london)\b/.test(n)) head = list.filter((r) => /^London plan: London/i.test(String(r.k || ''))).slice(0, 3).map(rowLine).join('; ') + '.';
    else if (/\b(how (big|wide|large|volatile)|range|points|expected)\b/.test(n) && rng) head = `range ${txt(rng.v, 120)} (${txt(rng.why, 110)}).`;
    else if (/\blevels?\b/.test(n) && arr(D.levels).length) head = `Day plan levels: ${arr(D.levels).filter(isObj).slice(0, 7).map((l) => `${txt(l.name, 40)} ${pts(l.price)}`).join('; ')}.`;
    if (head && head !== '.') parts.push(`${dname(day, t) || 'The plan'}, New York session: ${head}`);
    else parts.push(txt(D.headline, 400) || (rng ? `NY session range: ${txt(rng.v, 120)}.` : 'The day plan has no headline.'));
    if (day && day !== t) {
      const wk = wdOf(t), weekday = wk >= 1 && wk <= 5;
      parts.push(`That is the newest plan, for ${dname(day, t)}; ${weekday ? "today's comes at 1:55 AM ET (London) and 9:25 AM ET (New York)" : 'the next one comes Monday at 1:55 AM ET (London) and 9:25 AM ET (New York)'}.`);
    }
    parts.push('A forecast with a measured edge, not a promise; the direction is a coin flip.');
    return reply('dayplan', parts.join(' ') + oldNote(w, 'this plan'), fromOf('Day plan (NQ futures model)', w), ['market', 'data']);
  };

  /* the brain's grade: yesterday's calls graded (today_grade.json) + the running record (scores.json) */
  A.grade = async (q, n) => {
    const [G, S] = await Promise.all([load('grade'), load('scores')]);
    if (!G && !S) return missing('grade', "the market brain's grade", FILES.grade, ['grade', 'market'], 'Market brain grades');
    const t = today(), parts = [];
    if (G) {
      const hubs = arr(G.hubs).filter(isObj), day = okDay(G.day) ? G.day : '';
      const per = hubs.filter((h) => num(h.calls)).map((h) => `${txt(h.title, 30)} ${h.right}/${h.calls}`).join(', ');
      parts.push(`${dname(day, t) || 'The last graded day'}: the market brain called ${num(G.right) != null ? G.right : '?'} of ${num(G.calls) != null ? G.calls : '?'} right${per ? ` (${per})` : ''}.`);
      if (/\b(wrong|miss|missed|misses|bad)\b/.test(n)) {
        const miss = [];
        hubs.forEach((h) => arr(h.items).forEach((it) => { if (isObj(it) && it.hit === false) miss.push(`${txt(it.name, 50)} (said ${txt(it.call, 30)}, got ${txt(it.got, 30)})`); }));
        if (miss.length) parts.push(`Missed: ${miss.slice(0, 4).join('; ')}.`);
      }
    }
    if (S && num(S.right) != null && num(S.calls)) {
      parts.push(`Over ${plural(arr(S.days).length, 'graded day')}: ${S.right} of ${S.calls} right (${Math.round(100 * S.right / S.calls)}%).`);
    }
    parts.push('Only calls proven to beat a naive guess count; the direction is never graded.');
    const w = when(G && G.asof) || (S ? when(arr(S.days).map((d) => obj(d).day).filter(okDay).sort().pop()) : null);
    return reply('grade', parts.join(' '), fromOf('Market brain grades (graded calls)', w), ['grade', 'market']);
  };

  /* gamma: dealer gamma (GEX) + the dark-pool index (DIX), SqueezeMetrics' free file */
  A.gamma = async (q, n) => {
    const G = await load('gamma');
    if (!G) return missing('gamma', 'the gamma file', FILES.gamma, ['gamma', 'data'], 'Gamma (SqueezeMetrics free GEX file)');
    const rows = arr(G.rows).filter((r) => Array.isArray(r) && num(r[1]) != null), L = isObj(G.last) ? G.last : null;
    const last = L && num(L.gex) != null ? L : rows.length ? { date: rows[rows.length - 1][0], gex: rows[rows.length - 1][1], dix: rows[rows.length - 1][2] } : null;
    if (!last) return reply('gamma', 'The gamma file has no days in it yet. Open Gamma field to check.', fromOf('Gamma (SqueezeMetrics free GEX file)', when(G.asof)), ['gamma', 'data'], false, { nodata: true });
    const g = num(last.gex), pos = g >= 0, t = today();
    const pct = num(L && L.pct) != null ? L.pct : rows.length ? rows.filter((r) => r[1] < g).length / rows.length : null;
    const negN = num(G.neg_days) != null ? G.neg_days : rows.filter((r) => r[1] < 0).length, nDays = num(G.days) || rows.length;
    const parts = [];
    if (/\blevels?\b/.test(n)) parts.push('The gamma hub has no price levels: it is one number a day.');
    parts.push(`Dealer gamma (GEX) ${dname(String(last.date), t)}: ${signed(g, 2)} bn per 1% move, ${pos ? 'positive: dealers damp moves, so calmer two-way trade is the base case' : 'negative: dealers chase moves, so expect bigger swings'}.`);
    if (pct != null && nDays) parts.push(`Higher than ${Math.round(pct * 100)}% of the last ${nDays} days; ${negN} of ${nDays} were negative.`);
    if (num(last.dix) != null) parts.push(`Dark-pool index (DIX) ${pctOf(last.dix * 100)}.`);
    return reply('gamma', parts.join(' ') + oldNote(when(G.asof), 'the gamma file'), fromOf('Gamma (SqueezeMetrics free GEX file)', when(G.asof)), ['gamma', 'data']);
  };

  /* the liquidity map: the levels dealers / stops pull price to, for the next session */
  A.liquidity = async (q, n) => {
    const L = await load('liquidity');
    if (!L) return missing('liquidity', 'the liquidity map', FILES.liquidity, ['liquidity', 'market'], 'Liquidity map');
    const w = when(L.asof), t = today(), lv = arr(L.levels).filter((x) => isObj(x) && num(x.price) != null), parts = [];
    const tp = (x) => (num(x.p_touch) != null ? `, touch ${Math.round(x.p_touch * 100)}%` : '');
    const forDay = okDay(L.for_session) ? `for ${dname(L.for_session, t)}` : '';
    if (/\blevels?\b|\bwalls?\b|\bpools?\b/.test(n) && lv.length) {
      const up = lv.filter((x) => x.side === 'above').sort((a, b) => a.price - b.price).slice(0, 3), dn = lv.filter((x) => x.side === 'below').sort((a, b) => b.price - a.price).slice(0, 3);
      parts.push(`Liquidity levels ${forDay}${num(L.price) != null ? ` (last price ${pts(L.price)})` : ''}.`.replace(/\s+([.(])/, ' $1').replace(/ \./, '.').replace(/\s{2,}/g, ' '));
      if (up.length) parts.push(`Above: ${up.map((x) => `${pts(x.price)} ${txt(x.name, 40)}${tp(x)}`).join('; ')}.`);
      if (dn.length) parts.push(`Below: ${dn.map((x) => `${pts(x.price)} ${txt(x.name, 40)}${tp(x)}`).join('; ')}.`);
      parts.push('No level reliably stops price: first touches reject about as often as a coin flip.');
    } else {
      parts.push(`Liquidity map ${forDay}: ${txt(L.headline, 380) || 'no headline in the file.'}`.replace(/\s+:/, ':'));
      const up = rowOf(L.today, /^First level above/i), dn = rowOf(L.today, /^First level below/i);
      if (up || dn) parts.push([up, dn].filter(Boolean).map(rowLine).join('. ') + '.');
    }
    return reply('liquidity', parts.join(' ') + oldNote(w, 'this map'), fromOf('Liquidity map (NQ futures volume + stop pools)', w), ['liquidity', 'market']);
  };

  /* a hidden bot's row: the bot light's own rule (window.OLY_HIDDEN, else its default), never a name written here; no bot light loaded = keep it */
  const hiddenRow = (r) => { try { const B = globalThis.BOTLIGHT; if (B && typeof B.hidden === 'function') return [r.id, ...String(r.nm || '').split(/\s+/)].some((k) => k && B.hidden(String(k))); } catch (e) { /* keep it */ } return false; };

  /* the order-flow brain: the last full session's read (real NQ aggressor flow) */
  A.orderflow = async () => {
    const F = await load('orderflow');
    if (!F) return missing('orderflow', 'the order-flow read', FILES.orderflow, ['orderflow', 'market'], 'Order-flow brain');
    const w = when(F.asof), parts = [txt(F.headline, 420) || 'The order-flow file has no read.'];
    const ctl = rowOf(F.today, /^Who was in control/i);
    if (ctl && !/control|buyers|sellers/i.test(parts[0])) parts.push(rowLine(ctl) + '.');
    if (isOld(w)) parts.push(`Old: this read is ${Math.round(ageH(w) / 24)} days old (no newer full session recorded). Read it as history, not today.`);
    return reply('orderflow', parts.join(' '), fromOf('Order-flow brain (NQ futures footprint)', w), ['orderflow', 'market']);
  };

  /* cross-market & regime: the next session's regime, range and VIX */
  A.intermarket = async (q, n) => {
    const I = await load('intermarket');
    if (!I) return missing('intermarket', 'the cross-market hub', FILES.intermarket, ['market', 'data'], 'Cross-market & regime');
    const w = when(I.asof), parts = [], list = arr(I.today).slice();
    { // one VIX: the newest close of the two files, with its date
      const V = await load('vol'), v = arr(obj(obj(V).latest).vix), k = list.findIndex((r) => /^VIX$/i.test(String(obj(r).k))), d0 = String(I.asof || '').slice(0, 10);
      if (k >= 0) { if (num(v[1]) != null && String(v[0]) >= d0) list[k] = { ...list[k], v: `${n2(v[1])} (close of ${dname(v[0], today())})`, why: '' }; else list[k] = { ...list[k], v: `${list[k].v} (${dname(d0, today())})` }; }
    }
    if (/\b(vix|vxn|volatility index)\b/.test(n) && rowOf(list, /^VIX$/i)) parts.push(`${rowLine(rowOf(list, /^VIX$/i))}${rowOf(list, /^VIX$/i).why ? ` (${txt(rowOf(list, /^VIX$/i).why, 80)})` : ''}.`);
    if (/\b(nq (vs|versus|and|against) es|es (vs|versus|and) nq|smt)\b/.test(n)) [rowOf(list, /^NQ vs ES$/i), rowOf(list, /^SMT/i)].filter(Boolean).forEach((r) => parts.push(rowLine(r) + '.'));
    parts.push(txt(I.headline, 380) || 'The cross-market file has no headline.');
    if (!parts.some((p) => /^VIX/.test(p)) && rowOf(list, /^VIX$/i)) parts.push(rowLine(rowOf(list, /^VIX$/i)) + '.');
    return reply('intermarket', parts.join(' ') + oldNote(w, 'this read'), fromOf('Cross-market & regime (NQ, ES, VIX)', w), ['market', 'data']);
  };

  /* twins: look-alike DAYS (what came next) + look-alike TRADES of each bot's latest signal; context only */
  A.twins = async (q, n) => {
    const [T, D] = await Promise.all([load('twin_days'), load('twins')]);
    if (!T && !D) return missing('twins', 'the twins', FILES.twin_days, ['twins', 'market'], 'Twin days');
    const parts = [], t = today();
    if (T) {
      const v = obj(T.verdict), s = obj(T.score), tw = arr(T.twins).filter(isObj), td = obj(T.today);
      const hit = num(s.tries) ? Math.round(100 * s.hits / s.tries) : null, up = num(s.always_up) != null && num(s.tries) ? Math.round(100 * s.always_up / s.tries) : null;
      parts.push(`Twin days (look-alikes of ${dname(String(td.d || T.asof || ''), t) || 'the last session'}): ${txt(v.say, 120) || 'no verdict'}${num(v.median_pts) != null ? `, median ${signed(v.median_pts, 0)} pts next session` : ''}.`);
      if (hit != null) parts.push(`Their calls are right ${hit}% of the time${up != null ? ` (always-up ${up}%)` : ''}: context only.`);
      if (tw[0] && okDay(tw[0].d)) parts.push(`Closest: ${dname(tw[0].d, t)}${num(tw[0].sim) != null ? ` (${tw[0].sim}% alike)` : ''}.`);
    }
    if (D && (!T || /\b(twins?|seen this before|trades?)\b/.test(n) && !/\btwin days?\b|\bdays like\b|\blook ?-?alike days?\b|\bsimilar days\b/.test(n))) {
      const L = obj(D.latest), bits = ['LIT', 'ATLAS'].filter((k) => isObj(L[k]) && L[k].sentence).map((k) => `${k === 'LIT' ? bot() : 'ATLAS'}'s latest signal (${dname(String(L[k].day || ''), t)}): ${rename(txt(L[k].sentence, 200))}`);
      if (bits.length) parts.push(`Trade twins: ${bits.join(' ')}`);
    }
    const w = when((T && (T.asof || T.built)) || (D && D.asof));
    return reply('twins', parts.join(' '), fromOf(T ? 'Twin days (NQ futures 15m bars)' : 'Trade twins (the bots\' past trades)', w), ['twins', 'market']);
  };

  /* edge: does context make money? watch only, never a size change */
  A.edge = async () => {
    const E = await load('edge');
    if (!E) return missing('edge', 'the edge hub', FILES.edge, ['market', 'data'], 'Edge hub');
    const w = when(E.asof), t = today(), qual = arr(E.today).filter((r) => isObj(r) && /quality$/i.test(String(r.k || ''))).map((r) => `${rename(txt(r.k, 40))} ${txt(r.v, 40)}`);
    const parts = [`Edge (${txt(E.status, 20) || 'watch only'}), ${dname(String(E.session || ''), t) || 'last session'}: ${rename(txt(E.headline, 360))}`];
    if (qual.length) parts.push(`Setup quality: ${qual.join('; ')}.`);
    parts.push('Never change size on it.');
    return reply('edge', parts.join(' ') + oldNote(w, 'this read'), fromOf('Edge hub (setup context model)', w), ['market', 'data']);
  };

  /* news reactions: how far NQ runs after a release (an event study on NQ futures bars), never its direction */
  const KIND = [[/\bcpi\b/, /^CPI:/i, 'CPI'], [/\b(nfp|jobs|payrolls|jobs report)\b/, /^Jobs report/i, 'the jobs report'], [/\bppi\b/, /^PPI:/i, 'PPI'],
    [/\bpress conference\b/, /^FOMC press conference/i, 'the FOMC press conference'], [/\b(fomc|fed)\b/, /^FOMC decision/i, 'the FOMC decision'],
    [/\bclaims\b/, /^Jobless claims/i, 'jobless claims'], [/\bism\b/, /^ISM manufacturing/i, 'ISM manufacturing']];
  A.news = async (q, n) => {
    const E = await load('news');
    if (!E) return missing('news', 'the news reactions', FILES.news, ['market', 'events'], 'News reactions');
    const w = when(E.asof), t = today(), parts = [], st = arr(E.stats).filter(isObj), k = KIND.find((x) => x[0].test(n));
    if (k) {
      const rows = st.filter((s) => k[1].test(String(s.k || '')));
      if (rows.length) parts.push(`${k[2].replace(/^\w/, (c) => c.toUpperCase())}${num(rows[0].n) ? ` (${rows[0].n} releases)` : ''}: ${rows.slice(0, 2).map((s) => `${txt(String(s.k).replace(/^[^:]*:\s*/, ''), 60).replace(/^\w/, (c) => c.toUpperCase())}: ${txt(s.v, 170)}`).join('. ')}.`);
      else parts.push(`No reaction study for ${k[2]} in the news hub.`);
    }
    const nx = arr(E.next).filter((x) => isObj(x) && okDay(x.date)).sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time))[0];
    const row = arr(E.today).find((r) => isObj(r) && /\bET\b/.test(String(r.k || '')) && !/^Bot news window/i.test(String(r.k || '')));
    if (!k || !parts.length) {
      if (nx && row) parts.push(`Next big one: ${txt(String(row.k).replace(/^.*ET\s*-\s*/, ''), 60)}, ${dname(nx.date, t)} at ${clock(nx.time)} ET (${relDays(nx.date, t)}). NQ's run: ${txt(row.v, 160)}.`);
      else parts.push(txt(E.headline, 360) || 'The news hub has no next release.');
      if (nx && nx.date < t) parts.push('That date has passed: the news file is behind.');
    }
    parts.push("Size it, don't guess its direction: the hub does not forecast which way.");
    if (/\b(bots?|pause|stand aside|window)\b/.test(n) && E.bot_window) parts.push(rename(short(txt(E.bot_window, 400), 220)));
    return reply('news', parts.join(' ') + oldNote(w, 'the news file'), fromOf('News reactions (NQ futures event study)', w), ['market', 'events']);
  };

  /* earnings radar: the 8 big-tech prints and how NQ moved the day after */
  const COS = { nvidia: 'NVDA', nvda: 'NVDA', microsoft: 'MSFT', msft: 'MSFT', apple: 'AAPL', aapl: 'AAPL', amazon: 'AMZN', amzn: 'AMZN', broadcom: 'AVGO', avgo: 'AVGO',
    meta: 'META', facebook: 'META', alphabet: 'GOOGL', google: 'GOOGL', googl: 'GOOGL', tesla: 'TSLA', tsla: 'TSLA' };
  const coOf = (n) => { const m = R(`\\b${CO}\\b`).exec(n); return m ? COS[m[1]] : ''; };
  A.earnings = async (q, n) => {
    const E = await load('earnings');
    if (!E) return missing('earnings', 'the earnings radar', FILES.earnings, ['earnings', 'data'], 'Earnings radar');
    const w = when(E.asof), t = today(), cos = arr(E.cos).filter((c) => isObj(c) && c.tick), s = obj(E.summary), parts = [], tick = coOf(n);
    const c = tick ? cos.find((x) => x.tick === tick) : null;
    if (c) {
      parts.push(`${txt(c.name, 30)}: next report ${okDay(c.next) ? `around ${dname(c.next, t)} (${txt(c.next_label, 20) || 'expected'}, ${relDays(c.next, t)})` : 'not on the radar yet'}.`);
      if (num(c.abs_pct) != null) parts.push(`NQ moved ±${pts(c.abs_pct, 2)}% (about ${pts(c.abs_pts, 0)} pts) by the next close after its last ${c.prints || arr(c.hist).length} reports, up ${c.up} times${isObj(c.big) && okDay(c.big.d) ? `; biggest ${dname(c.big.d, t)}: ${signed(c.big.pct, 2)}%` : ''}.`);
    } else {
      const up = cos.filter((x) => okDay(x.next) && x.next >= t).sort((a, b) => a.next.localeCompare(b.next));
      const first = up[0], same = first ? up.filter((x) => x.next === first.next) : [];
      if (first) parts.push(`Next big-tech earnings that move NQ: ${same.map((x) => txt(x.name, 20)).join(', ')} around ${dname(first.next, t)} (${txt(first.next_label, 20) || 'expected'}, ${relDays(first.next, t)})${up.length > same.length ? `, then ${up.slice(same.length, same.length + 3).map((x) => `${txt(x.name, 20)} ${md(x.next)}`).join(', ')}` : ''}.`);
      else parts.push('No upcoming big-tech report date on the radar.');
      if (num(s.abs_pct) != null) parts.push(`NQ moved ±${pts(s.abs_pct, 2)}% (about ${pts(s.abs_pts, 0)} pts) by the next close after ${num(s.prints) ? `their last ${s.prints} reports` : 'their reports'}${num(obj(s.base).abs_pct) != null ? `, ${pts(s.x_base || s.abs_pct / s.base.abs_pct, 1)}x a normal day (±${pts(s.base.abs_pct, 2)}%)` : ''}.`);
      const L = obj(s.last), lc = cos.find((x) => x.tick === L.tick);
      if (okDay(L.d) && num(L.pct) != null) parts.push(`Last: ${lc ? txt(lc.name, 20) : txt(L.tick, 8)} ${dname(L.d, t)}: NQ ${signed(L.pct, 2)}% (${signed(L.mv, 0)} pts).`);
    }
    return reply('earnings', parts.join(' ') + oldNote(w, 'the radar'), fromOf('Earnings radar (SEC 8-K dates + NQ futures)', w), ['earnings', 'data']);
  };

  /* rates & Fed: the Treasury curve and the Fed's calendar + last statement */
  const bp = (x) => (num(x) == null ? '-' : `${x > 0 ? '+' : x < 0 ? '-' : ''}${Math.abs(Math.round(x))} bp`);
  A.rates = async (q, n) => {
    const Rr = await load('rates');
    if (!Rr) return missing('rates', 'the rates hub', FILES.rates, ['rates', 'data'], 'Rates & Fed');
    const w = when(Rr.asof), t = today(), s = obj(Rr.summary), f = obj(Rr.fomc), mv = obj(Rr.nq), parts = [];
    const curve = num(s.y10) != null ? `Yield curve ${dname(String(s.d || ''), t) || ''}: 2-year ${pctOf(s.y2, 2)}, 10-year ${pctOf(s.y10, 2)} (${bp(s.bp10_wk)} on the week, ${bp(s.bp10_mo)} on the month), 30-year ${pctOf(s.y30, 2)}. 2s10s ${bp(s.s210)}: ${s.inverted ? 'INVERTED' : `normal, not inverted${num(s.streak) ? ` (${s.streak} days in a row)` : ''}`}; 3-month to 10-year ${bp(s.s3m10)}.` : '';
    const fedQ = /\b(fed|fomc|rate (hike|cut|decision|rise|raise)|interest rates?|funds)\b/.test(n);
    const nextF = okDay(f.next) ? `Next Fed decision: ${dname(f.next, t)} at 2:00 PM ET (${relDays(f.next, t)}).` : 'No next Fed date in the file.';
    const lastF = okDay(f.latest) ? `The Fed ${txt(f.action, 20) || 'met'} on ${dname(f.latest, t)}${f.range ? ` (target ${txt(f.range, 30)})` : ''}${isObj(obj(f.red).n) && num(f.red.n.chg) != null ? `; the statement changed ${plural(f.red.n.chg, 'line')}` : ''}.` : '';
    const nqF = num(mv.abs_mv) != null ? `On Fed days NQ moved about ${pts(mv.abs_mv, 0)} pts from the 2:00 PM statement to the 4:00 PM close${num(obj(mv.base).abs_mv) != null ? `, against ${pts(mv.base.abs_mv, 0)} on a normal afternoon` : ''}.` : '';
    if (fedQ) parts.push(lastF, nextF, nqF); else parts.push(curve || 'The rates file has no curve.', lastF, nextF);
    return reply('rates', parts.filter(Boolean).join(' ') + oldNote(w, 'the rates file'), fromOf('Rates & Fed (Treasury curve + Fed calendar)', w), ['rates', 'data']);
  };

  /* the Obsidian brain (ZEUS Brain): what Olympus learned, from its public summary (counts + plain sentences; no $, no account words) */
  const AREA_RX = { markets: /\b(markets?|nq|fed|yields?|rates|cpi|jobs|earnings|filings|hubs?|scout|news|auctions?|treasury)\b/, trading: /\b(trading|trades?|bots?|strateg(y|ies)|losses|losing)\b/,
    research: /\b(research|findings?|finder|ideas?|tests?|rejected)\b/, business: /\b(business|money machines?|agency|work|side hustles?)\b/, system: /\b(system|apps?|olympus itself)\b/ };
  A.brain = async (q, n) => {
    const B = await load('brain');
    if (!B) return missing('brain', 'the Obsidian brain summary', FILES.brain, ['graph', 'scout'], 'ZEUS Brain summary');
    const w = when(B.asof), t = today(), areas = arr(B.areas).filter(isObj), news = arr(B.newest).filter((x) => isObj(x) && x.text), les = arr(B.lessons).filter((x) => isObj(x) && x.text);
    const clean = (s) => txt(String(s || '').replace(/https?:\/\/\S+/g, ''), 240);
    const m = / (?:about|on|regarding|with) (?:the |our )?(.+?) $/.exec(n), topic = m ? m[1].trim() : '';
    const parts = [];
    if (topic && !/^(it|that|this|everything|all|so far|lately|recently|this week|today)$/.test(topic)) {
      const words = topic.split(' ').filter((x) => x.length >= 3 && !/^(the|and|what|have|has|our|from|for|its|with)$/.test(x));
      const area = Object.keys(AREA_RX).find((k) => AREA_RX[k].test(' ' + topic + ' '));
      const has = (x) => words.some((wd) => (String(x.text) + ' ' + String(x.from || '')).toLowerCase().indexOf(wd.replace(/s$/, '')) >= 0);
      let got = news.filter(has).concat(les.filter(has));           // the topic's own words first; else everything of its area
      const generic = /^(the )?(markets?|market data|trading|trades|the bots|research|findings|business|money|side business|system)$/.test(topic);
      if (!got.length && area && generic) got = area === 'trading' ? les : news.filter((x) => x.area === area);
      const A1 = area ? areas.find((a) => a.id === area) : null;
      if (got.length) parts.push(`What Olympus learned about ${txt(topic, 40)}: ${got.slice(0, 4).map((x) => `${clean(x.text).replace(/\.$/, '')}${okDay(x.day) ? ` (${x.from ? txt(x.from, 40) + ', ' : ''}${dname(x.day, t)})` : ''}`).join('; ')}.`);
      else parts.push(`Nothing about ${txt(topic, 40)} in the newest things the brain learned.`);
      if (A1) parts.push(`${txt(A1.label, 20)} holds ${plural(num(A1.n) || 0, 'note')} in the brain, ${num(A1.new7) || 0} new this week.`);
    } else {
      parts.push(clean(B.headline) || `The brain holds ${plural(num(B.total) || 0, 'note')}.`);
      if (areas.length) parts.push(`By area: ${areas.map((a) => `${txt(a.label, 20).toLowerCase()} ${num(a.n) || 0}${num(a.new7) ? ` (${a.new7} new)` : ''}`).join(', ')}.`);
      const fresh = news.slice(0, 3).map((x) => clean(x.text).replace(/\.$/, ''));
      if (fresh.length && !/\bwhats in\b|\bwhat is in\b|\bhow (big|large|many)\b/.test(n)) parts.push(`Newest: ${fresh.join('; ')}.`);
      if (les.length) parts.push(`Top lesson: ${clean(les[0].text)}`);
    }
    return reply('brain', parts.join(' ') + oldNote(w, 'the brain summary'), fromOf('ZEUS Brain, the Obsidian (brain_summary.json)', w, { verb: 'built' }), ['graph', 'scout']);
  };

  /* Scout: the spiders' memory (facts with their source and the day first seen) */
  const facts0 = (C, rx) => arr(C.memory).filter((m) => isObj(m) && m.t && rx.test(String(m.src || '')));
  const fdate = (m) => (okDay(m.first) ? m.first : okDay(m.d) ? m.d : '');
  A.scout = async (q, n) => {
    const C = await load('crawler');
    if (!C) return missing('scout', "the spiders' memory", FILES.crawler, ['scout', 'data'], 'Scout memory');
    const w = when(C.asof), t = today(), parts = [], tick = coOf(n);
    const clean = (s) => txt(String(s).replace(/https?:\/\/\S+/g, ''), 200);
    const sched = arr(C.schedule).filter((x) => isObj(x) && x.what && when(x.t)).map((x) => ({ ...x, w: when(x.t) })).filter((x) => x.w.ms >= now() - 3600e3).sort((a, b) => a.w.ms - b.w.ms)[0];
    const nextLine = sched ? `Next on its list: ${txt(sched.what, 60)}, ${stamp(sched.w.ms, now())}.` : '';
    if (/\bfed ?-?speak\b|\bfed (speech|speeches|speakers?|officials?|governors?)\b|\bwho spoke\b|\bminutes\b/.test(n)) {
      const fs = facts0(C, /^FED SPEAK$/);
      parts.push(fs.length ? `Fed speak (from the Fed's own site): ${fs.slice(0, 4).map((m) => clean(m.t)).join(' ')}` : 'No Fed speeches in the spiders\' memory yet.');
      if (nextLine) parts.push(nextLine);
    } else if (/\b(treasury|auctions?)\b/.test(n)) {
      const ust = facts0(C, /^UST YIELDS$/), auc = facts0(C, /^AUCTIONS$/);
      parts.push(ust.length ? `From the Treasury: ${ust.slice(0, 3).map((m) => clean(m.t)).join(' ')}` : 'No Treasury yield facts in the memory yet.');
      if (auc.length) parts.push(`Auctions: ${auc.slice(0, 3).map((m) => clean(m.t)).join(' ')}`);
    } else if (tick) {
      const fs = facts0(C, R(`^${tick}\\b`));
      const doc = arr(C.docs).find((d) => isObj(d) && String(d.short || '').indexOf(tick) === 0);
      parts.push(fs.length ? `${tick} (${doc ? txt(doc.short, 16) + (okDay(doc.filed) ? `, filed ${dname(doc.filed, t)}` : '') : 'filings'}): ${fs.slice(0, 5).map((m) => clean(m.t)).join(' ')}` : `Nothing on ${tick} in the spiders' memory yet.`);
    } else if (/\bfilings?\b|\b10 ?-?[qk]s?\b|\b8 ?-?ks?\b|\bsec\b|\bedgar\b/.test(n)) {
      const docs = arr(C.docs).filter((d) => isObj(d) && okDay(d.filed)).sort((a, b) => b.filed.localeCompare(a.filed)).slice(0, 3);
      const rev = (d) => { const tk = String(d.short || '').split(' ')[0], m = facts0(C, R(`^${tk}\\b`)).find((x) => /-rev$/.test(String(x.id || ''))); return m ? ` (${clean(m.t).replace(/\.$/, '')})` : ''; };
      parts.push(docs.length ? `Latest filings: ${docs.map((d) => `${txt(d.short, 16)} filed ${dname(d.filed, t)}${rev(d)}`).join('; ')}.` : 'No company filings in the memory yet.');
    } else {
      const Lr = obj(C.learned), catches = arr(C.catches).filter((c) => isObj(c) && c.text);
      parts.push(`Scout's memory: ${plural(num(Lr.obs) || arr(C.memory).length, 'fact')} from ${plural(num(Lr.docs) || arr(C.docs).length, 'document')}${okDay(Lr.since) ? ` (since ${dname(Lr.since, t)})` : ''}.`);
      if (catches.length) parts.push(`Catches: ${catches.slice(0, 3).map((c) => clean(c.text)).join(' ')}`);
      const newest = arr(C.memory).filter((m) => isObj(m) && fdate(m)).sort((a, b) => fdate(b).localeCompare(fdate(a))).slice(0, 2);
      if (!catches.length && newest.length) parts.push(`Newest: ${newest.map((m) => clean(m.t)).join(' ')}`);
      if (nextLine) parts.push(nextLine);
      const kept = Object.keys(obj(C.sources)).filter((k) => /^kept old/i.test(String(C.sources[k]))).map((k) => { const m = /^kept old \(([A-Za-z][A-Za-z .&-]{1,30}):/i.exec(String(C.sources[k])); return m ? m[1] : 'one site'; });
      if (kept.length) parts.push(`${[...new Set(kept)].join(', ')} refused this time, so Scout kept its last copy.`);
    }
    return reply('scout', parts.join(' ') + oldNote(w, "the spiders' memory"), fromOf('Scout memory', w, { verb: 'updated' }), ['scout', 'data']);
  };

  /* before the bell: the 8:00 AM ET card (overnight NQ, the releases, how days like this ran) */
  const BELLK = { FOMC: 'FOMC decision', CPI: 'CPI', NFP: 'jobs report', PPI: 'PPI', 'FOMC-min': 'FOMC minutes' };
  A.bell = async () => {
    const B = await load('bell');
    if (!B) return missing('bell', 'the before-the-bell card', FILES.bell, ['bell', 'data'], 'Before the bell');
    const w = when(B.asof), t = today(), day = okDay(B.for) ? B.for : '', ov = obj(B.overnight), parts = [];
    const ready = clock(B.ready_at) ? `${clock(B.ready_at)} ET` : '8:00 AM ET';
    if (day && day < t) parts.push(`The before-the-bell card on file is for ${dname(day, t)}: old. A new one is written at ${ready} on each trading day.`);
    else parts.push(`Before the bell${day ? `, ${day === t ? 'today' : dname(day, t)}` : ''}:`);
    if (num(ov.pts) != null) {
      parts.push(`NQ overnight ${signed(ov.pts, 0)} pts (${signed(ov.pct, 2)}%), ${pts(ov.from)} to ${pts(ov.to)}${num(ov.hi) != null ? `, high ${pts(ov.hi)}, low ${pts(ov.lo)}` : ''}`
        + `${ov.fresh === false && okDay(ov.date) ? ` (into ${dname(ov.date, t)} 8:00 AM ET: the newest bars on file, not ${day === t ? "today's" : day ? dname(day, t) + "'s" : 'fresh'} yet)` : ''}.`);
    } else parts.push('No overnight bars yet.');
    const rel = arr(B.releases).filter((r) => isObj(r) && r.what);
    const dw = day === t ? 'today' : day ? dname(day, t) : 'that day';
    parts.push(rel.length ? `Releases ${dw}: ${rel.slice(0, 4).map((r) => `${txt(r.time, 14)} ${txt(r.what, 50)}`).join('; ')}.` : `No big releases on the calendar ${day === t ? 'today' : 'for ' + dw}.`);
    arr(B.like_days).filter((x) => isObj(x) && x.enough && num(x.x) != null).slice(0, 2).forEach((x) => parts.push(`On ${BELLK[x.kind] || txt(String(x.kind).replace(/[_-]/g, ' '), 20)} days NQ's range ran about ${pts(x.x, 1)}x normal (${x.n} days).`));
    if (day && day > t) parts.push(`The full card is written at ${ready} that morning.`);
    return reply('bell', parts.join(' '), fromOf('Before the bell (NQ futures 15m bars + the release calendar)', w), ['bell', 'events']);
  };

  /* the 7-day clocks: MFFU closes an account after 7 calendar days with no trade; the PC's k7 block (engine/clock7.py) */
  const K7ID = { mffu50k_eval: 'lit', atlas: 'atlas' };
  A.clock = async (q, n) => {
    const W = await liveModel(), t = today(), nowMs = now();
    const m = W ? obj(W.m) : {}, raw = W ? obj(W.raw) : {}, lite = isObj(raw.lite) ? raw.lite : isObj(raw.k7) ? raw : {};
    const k7 = obj(lite.k7), have = new Set(arr(m.accounts).map((a) => String(obj(a).id)));
    const marks = obj(sjson(KEYS.manual));
    let rows = arr(k7.a).filter((r) => isObj(r) && okDay(r.hard) && !hiddenRow(r))
      .filter((r) => !have.size || have.has(K7ID[r.id] || String(r.id)))
      .map((r) => {
        const key = K7ID[r.id] || '', mk = okDay(marks[key]) ? marks[key] : '', lf = okDay(r.lf) ? r.lf : '';
        const hand = mk && mk <= t && (!lf || mk > lf) && mk > addDays(r.hard, -(num(r.lim) || 7));
        const hard = hand ? addDays(mk, num(r.lim) || 7) : r.hard;
        return { nm: rename(txt(r.nm || r.id, 40)), raw: String(r.nm || ''), lf: hand ? mk : lf, hand, hard, act: okDay(r.act) && !hand ? r.act : '', on: r.on === true ? true : r.on === false ? false : null, left: daysBetween(t, hard) };
      }).sort((a, b) => a.hard.localeCompare(b.hard));
    const heardT = num(k7.t) || num(obj(m.pc).heardT) || null, w = heardT ? { ms: heardT * 1000, dateOnly: false } : null;
    const age = w ? (nowMs - w.ms) / 1000 : null;
    const from = w ? `PC report (7-day clocks) · ${stamp(w.ms, nowMs)} (${ago(age)})${age > 2 * 3600 ? ' · old: the PC may be off' : age > 20 * 60 ? ' · may be old' : ''}` : 'PC report (7-day clocks) · not heard yet';
    const pick = /\brapids?\b/.test(n) ? /rapid/i : /\batlas\b/.test(n) ? /atlas/i : /\b(zlarior|lit|50 ?k)\b/.test(n) ? /zlarior|50k/i : /\b25 ?k\b/.test(n) ? /25k/i : null;
    const sel = pick ? rows.filter((r) => pick.test(r.raw) || pick.test(r.nm)) : rows;
    const when2 = (r) => (r.left < 0 ? `MFFU's last day was ${dname(r.hard, t)} (${relDays(r.hard, t)}): check the account on MFFU now` : `MFFU's last day ${r.left === 0 ? 'is TODAY, ' + dname(r.hard, t) : dname(r.hard, t) + ' (' + relDays(r.hard, t) + ')'}`);
    const ka = (r) => (r.on === true ? `keep-alive ON${r.act && r.left >= 0 ? `: 1 micro ${dname(r.act, t)} at 3:30 PM ET if still quiet` : ''}` : r.on === false ? 'keep-alive OFF: one filled trade by then keeps it, ask Claude for the next click' : 'keep-alive: no word');
    const line = (r) => `${r.nm}: ${r.hand ? `your hand trade ${dname(r.lf, t)} counted, ` : r.lf ? `last fill ${dname(r.lf, t)}, ` : ''}${when2(r)}, ${ka(r)}`;
    if (!rows.length) {
      const s = isObj(m.k7) && okDay(m.k7.hard) ? m.k7 : null;
      if (s) return reply('clock', `7-day rule: ${plural(num(s.n) || 1, 'account')} ${(num(s.n) || 1) === 1 ? 'needs' : 'need'} a trade by ${dname(s.hard, t)} (${relDays(s.hard, t)}; ${arr(s.names).map((x) => rename(txt(x, 30))).join(', ')}). The keep-alive ${s.on ? `is on and trades 1 micro${okDay(s.act) ? ` on ${dname(s.act, t)} at 3:30 PM ET` : ''} if still quiet` : 'is OFF: one filled trade by then keeps it'}.`, from, ['mffu', 'accounts']);
      return reply('clock', `No 7-day clock in the PC report right now${W ? '' : ' (no PC report on this phone yet)'}. MFFU closes an account after 7 calendar days with no trade: the MFFU center shows each account's last trade.`, from, ['mffu', 'accounts'], false, { nodata: true });
    }
    if (pick && !sel.length) return reply('clock', `No ${/rapid/.test(String(pick)) ? 'Rapid' : 'such'} account in the 7-day clocks right now. ${rows.slice(0, 3).map(line).join('. ')}.`, from, ['mffu', 'accounts']);
    let text;
    if (/\bkeep ?-?alive\b/.test(n) && !/\b(when|last day|must|need)\b/.test(n)) {
      const on = sel.filter((r) => r.on === true).map((r) => r.nm), off = sel.filter((r) => r.on === false).map((r) => r.nm);
      text = `Keep-alive${on.length ? ` ON for ${on.join(', ')}` : ''}${on.length && off.length ? ';' : ''}${off.length ? ` OFF for ${off.join(', ')}` : ''}${!on.length && !off.length ? ': no word in the PC report' : ''}. When ON it places 1 micro at 3:30 PM ET on its day if the account is still quiet. ${sel.slice(0, 3).map(line).join('. ')}.`;
    } else if (pick) text = `${sel.map(line).join('. ')}.`;
    else text = `${/\blast (day|chance)\b/.test(n) ? `Soonest: ${sel[0].nm}, ${when2(sel[0])}. ` : ''}7-day clocks (MFFU closes an account after 7 calendar days with no trade): ${sel.slice(0, 4).map(line).join('. ')}.`;
    return reply('clock', text, from, ['mffu', 'accounts']);
  };

  /* the money plan (business/plan.json, the Money plan page): pass chances, $ a month, the first payout; an ESTIMATE */
  const MKT = { H2: 'Jul-Oct 2026-like market (fair)', H1: 'Jan-Jun 2026-like market (good)', REF: '2021-25-like market (bad)' };
  const ORDER = ['A25', 'N25', 'Z50', 'R25', 'R2'];
  A.plan = async (q, n) => {
    const P = await load('plan');
    if (!P) return missing('plan', 'the money plan', FILES.plan, ['plan', 'payouts'], 'Money plan');
    const held = { hold: P.hold };                                     // plan.json carries the hold too (goals_build.stamp_plan)
    if (HOLD.oldForecast(P.date, held, today())) {                     // 12-26: a plan with both bots trading is not the plan while trading is on hold
      const G = await load('goals'), A1 = await load('atlasonly'), on = HOLD.onHold(held, today()), step = (id) => txt(obj(arr(obj(G).ladder).find((x) => isObj(x) && x.id === id)).detail, 420), line = HOLD.atlasLine(A1);
      const rows = /\bpass\w*\b|\bchances?\b|\bodds\b|\blikely\b/.test(n) ? [['z50_pass', 'Zlarior 50K'], ['z25_pass', 'Zlarior 25K #2'], ['r25_pass', 'Rapid EOD 25K']].filter(([id]) => (/\b(zlarior|lit|50 ?k)\b/.test(n) && !/\b25 ?k\b/.test(n) ? id === 'z50_pass' : /\brapid\b/.test(n) ? id === 'r25_pass' : /\b25 ?k\b/.test(n) ? id === 'z25_pass' : true)).map(([id, nm]) => step(id) && `${nm}: ${step(id)}`).filter(Boolean) : /\bpayout\b/.test(n) ? [step('pay1')].filter(Boolean) : [line].filter(Boolean);
      return reply('plan', `${on ? `Trading is paused until ${HOLD.dayWord(HOLD.holdEnd(held))}, so nothing comes in now and no date holds. ` : ''}The old plan (${md(P.date)}) had both bots trading: do not use it. ${rows.join(' ')}`.trim(), fromOf('The goals file and the ATLAS-only estimate', when(obj(A1).made), { verb: 'made' }), ['plan', 'payouts']);
    }
    const saved = sget(KEYS.planMkt), mk = obj(P.rows)[saved] ? saved : obj(P.rows).H2 ? 'H2' : Object.keys(obj(P.rows))[0];
    const R2 = obj(obj(P.rows)[mk]), AC = obj(R2.accounts), F = obj(obj(R2.fleet).four), names = obj(P.names), t = today(), tax = num(P.tax) != null ? P.tax : 0.3;
    const nm = (k) => rename(txt(names[k] || k, 40)), w = when(P.date), runs = num(P.n) || 1000;
    const stage = (k) => obj(arr(P.now).find((r) => isObj(r) && r.key === k)).stage;
    const evals = ORDER.filter((k) => k !== 'R2' && isObj(AC[k]) && isObj(AC[k].eval));
    const pick = /\b(zlarior|lit|50 ?k)\b/.test(n) && !/\b25 ?k\b/.test(n) ? 'Z50' : /\b(25 ?k ?#? ?2|25k2|second 25 ?k|25 ?k)\b/.test(n) && !/\brapid\b/.test(n) ? 'N25' : /\brapid\b/.test(n) ? 'R25' : /\batlas\b/.test(n) ? 'A25' : '';
    const passLine = (k) => { const e = obj(AC[k].eval); return `${nm(k)} ${pctOf(e.p60, 0)}${okDay(e.pass_date) ? ` (likely ~${md(e.pass_date)})` : ''}`; };
    const firstK = ORDER.filter((k) => isObj(AC[k]) && okDay(AC[k].first_pay) && k !== 'R2').sort((a, b) => AC[a].first_pay.localeCompare(AC[b].first_pay))[0];
    const firstLine = firstK ? `First payout ~${dname(AC[firstK].first_pay, t)} from ${nm(firstK)}, about ${usd0(AC[firstK].first_pay_usd)} to you (${usd0(AC[firstK].first_pay_usd * (1 - tax))} after the ${Math.round(tax * 100)}% tax pot)` : 'No payout likely in the 6 months';
    const tail = ` An estimate from ${runs.toLocaleString('en-US')} simulated runs (${MKT[mk] || mk}), not a promise.`;
    let text;
    if (/\bpass\w*\b|\bchances?\b|\bodds\b|\blikely\b/.test(n)) {
      if (pick && isObj(AC[pick])) {
        const e = obj(AC[pick].eval);
        text = isObj(AC[pick].eval) ? `${nm(pick)}: ${pctOf(e.p60, 0)} chance it passes within 3 months (fails ${pctOf(e.f60, 0)})${okDay(e.pass_date) ? `, likely ~${dname(e.pass_date, t)} (about ${Math.round(num(e.pass_med) || 0)} trading days)` : ''}.`
          : `${nm(pick)} is ${stage(pick) === 'funded' ? 'funded already: no pass to wait for' : 'not an eval in the plan'}. ${firstLine}.`;
      } else text = evals.length ? `Pass chances within 3 months: ${evals.map(passLine).join(', ')}.${isObj(AC.A25) && stage('A25') === 'funded' ? ` ${nm('A25')} is funded already.` : ''}` : 'No eval in the plan right now.';
      text += tail;
    } else if (/\bthis month\b|\bdecember\b/.test(n)) {
      const cur = t.slice(0, 7), row = arr(F.months).find((x) => isObj(x) && x.month === cur);
      text = row ? `${MON[+cur.slice(5, 7) - 1]} in the plan (${plural(num(row.sessions) || 0, 'session')} from ${md(P.start || P.date)}): about ${usd0(row.cash_mean)} cash to you on average (${usd0(row.net_mean)} after the tax pot). Running total after the tax pot by month end: middle case ${usd0(row.cum_net_p50)}${num(row.cum_net_p50) === 0 ? ' (no payout yet in most runs)' : ''}, bad ${usd0(row.cum_net_p10)} to good ${usd0(row.cum_net_p90)}. ${firstLine}. For what the bots really made so far, ask "how much did I make this month".${tail}`
        : `The plan has no row for this month (it runs ${md(P.start || P.date)} to ${md(P.end)}).${tail}`;
    } else if (/\bpayout\b/.test(n)) {
      text = `The plan's next payout: ${firstLine.replace(/^First payout /, '')}. Chance of a payout by Dec 31: ${pctOf(F.p_pay_by_dec31, 0)}; none by Jan 31: ${pctOf(F.p_no_pay_by_jan31, 0)}. It reaches the bank about 2-4 business days after you ask.${tail}`;
    } else {
      text = `Money plan (made ${dname(P.date, t)} from ${txt(P.asof, 60) || "the PC's last report"}): about ${usd0(F.cash_m)} a month over the next 6 months after every fee and MFFU's cut (${usd0(F.net_m)} after the ${Math.round(tax * 100)}% tax pot). ${firstLine}.${evals.length ? ` Pass chances in 3 months: ${evals.map(passLine).join(', ')}.` : ''}${tail}`;
    }
    return reply('plan', text + oldNote(w, 'the plan'), fromOf(`Money plan (${runs.toLocaleString('en-US')} simulated runs)`, w, { verb: 'made' }), ['plan', 'payouts']);
  };

  /* ---------------------------------------------------------------------------------------------- PERSONAL (private: this phone only) */
  const HM = /^([01]\d|2[0-3]):[0-5]\d$/;
  function personal() {
    const lockRaw = sget(KEYS.lock);
    if (lockRaw) { let ok = false; try { const x = JSON.parse(lockRaw); ok = isObj(x) && x.kind === 'olympus-personal-lock'; } catch (_) { ok = false; } if (ok) return { locked: true, home: obj(sjson(KEYS.home)) }; }
    const j = sjson(KEYS.personal);
    if (!isObj(j) || j.kind !== 'olympus-personal') return { none: true };
    const shifts = arr(j.shifts).filter((s) => isObj(s) && HM.test(String(s.start)) && HM.test(String(s.end)) && s.start !== s.end)
      .map((s) => ({ kind: s.kind === 'once' ? 'once' : 'weekly', days: arr(s.days).map(Number).filter((d) => Number.isInteger(d) && d >= 0 && d <= 6), date: okDay(s.date) ? s.date : '', start: s.start, end: s.end, place: txt(s.place, 60) }))
      .filter((s) => (s.kind === 'once' ? s.date : s.days.length));
    const bills = arr(j.bills).filter((b) => isObj(b) && txt(b.name, 40) && okDay(b.due))
      .map((b) => ({ name: txt(b.name, 40), amount: Math.max(0, num(+b.amount) || 0), due: b.due, every: ['month', 'year', 'week', 'once'].indexOf(b.every) >= 0 ? b.every : 'month', autopay: b.autopay === true }));
    const dates = arr(j.dates).filter((x) => isObj(x) && txt(x.name, 40) && okDay(x.date)).map((x) => ({ name: txt(x.name, 40), date: x.date, kind: txt(x.kind, 20) || 'Other', yearly: x.yearly === true }));
    const notes = arr(j.notes).filter((x) => isObj(x) && txt(x.text, 400)).map((x) => ({ text: txt(x.text, 400), pin: x.pin === true, at: num(+x.at) || 0 }));
    const spots = arr(j.spots).filter((x) => isObj(x) && txt(x.what, 40) && txt(x.where, 80)).map((x) => ({ what: txt(x.what, 40), where: txt(x.where, 80) }));
    return { data: { shifts, bills, dates, notes, spots, updated: num(+j.updated) || 0 } };
  }
  /* the words he saved himself: "how much is billco", "wheres that passport of mine", "when is my dentist thing" are about his card, whatever the grammar */
  const COMMON = new Set(('bill bills phone card rent payment loan insurance credit internet electric water home house work shift place birthday anniversary important date other blue black white green spare mine that this thing with from your about today tomorrow account accounts money market trade trading '
    + 'atlas zlarior rapid builder kalshi nasdaq futures payout payouts client clients agency website call lead leads invoice send check meeting appointment lunch dinner class event monday tuesday wednesday thursday friday saturday sunday tesla apple amazon google meta microsoft nvidia broadcom netflix chase claude jarvis olympus').split(' '));
  const wordsOf = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').split(' ').filter((w) => w.length > 3 && !COMMON.has(w) && !/^\d+$/.test(w));
  const near = (a, b) => a === b || a.replace(/s$/, '') === b.replace(/s$/, '');
  const namesIt = (n, name) => { const q = n.trim().split(' '); return wordsOf(name).some((w) => q.some((x) => near(x, w))); };
  function owned(n) {
    try {
      const P = personal(), D = P.data; if (D) {
        if (/ (how much|when|whens|due|pay|owe|cost|costs|what|whats|is|bill) /.test(n) && D.bills.some((b) => namesIt(n, b.name))) return 'bills';
        if (/ (where|wheres) /.test(n) && D.spots.some((x) => namesIt(n, x.what))) return 'personal';
        if (/ (when|whens|what day|how long|date|how many days) /.test(n) && D.dates.some((x) => namesIt(n, x.name))) return 'dates';
      }
      if (/ (when|whens|what time|what day|where|wheres) /.test(n)) { const G = gcache(); if (G && G.ev.some((e) => e.e > now() && namesIt(n, e.t))) return 'gcal'; }
    } catch (_) { /* his words stay his: the order below answers */ }
    return null;
  }
  function matchHis(q) {
    const base = match(q); if (/^c_(gcal|gmail|work|bills|dates|personal)$/.test(base || '')) return base;
    const n = N(q); if (n.length < 3 || GUARD.test(n)) return base;
    const own = owned(n); return own ? 'c_' + own : base;
  }
  const pFrom = (P) => (P.data && P.data.updated ? `Your Personal card (this phone) · saved ${stamp(P.data.updated, now())}` : P.locked ? 'Your Personal card (this phone, locked)' : 'Your Personal card (this phone)');
  /* shifts in ET wall time (the phone's own clock in New York), the same occurrences personal.js counts down */
  function occurrences(shifts, fromMs, days) {
    const out = [], d0 = addDays(etParts(fromMs).ymd, -1);
    for (let i = 0; i <= days + 1; i++) {
      const day = addDays(d0, i), wd = wdOf(day);
      for (const sh of shifts) {
        if (sh.kind === 'once' ? sh.date !== day : sh.days.indexOf(wd) < 0) continue;
        const s = etToMs(day, sh.start), e = sh.end > sh.start ? etToMs(day, sh.end) : etToMs(addDays(day, 1), sh.end);
        if (e > fromMs) out.push({ s, e, sh, day });
      }
    }
    return out.sort((a, b) => a.s - b.s);
  }
  const shiftText = (o2, t) => `${o2.day === t ? 'today' : o2.day === addDays(t, 1) ? 'tomorrow' : dname(o2.day, t)}, ${clock(o2.sh.start)} to ${clock(o2.sh.end)}${o2.sh.place ? ' · ' + o2.sh.place : ''}`;
  A.work = async (q, n) => {
    const P = personal(), nowMs = now(), t = today();
    if (P.locked) {
      const sh = arr(P.home.shifts).filter((x) => isObj(x) && num(x.s) && num(x.e) && x.e > nowMs).sort((a, b) => a.s - b.s)[0];
      return reply('work', sh ? `Your Personal card is locked with a passcode, so I only see times: ${sh.s <= nowMs ? `you are on shift now, until ${stamp(sh.e, nowMs).replace(/ ET$/, '')}` : `next shift starts ${stamp(sh.s, nowMs).replace(/ ET$/, '')} (in ${fmtIn(sh.s - nowMs)})`}. Unlock Personal for the rest.`
        : 'Your Personal card is locked with a passcode: unlock it on Personal to see your shifts.', pFrom(P), ['work'], true);
    }
    const sh = P.data ? P.data.shifts : [];
    if (!sh.length) return reply('work', 'No work shifts saved on this phone yet. Add them once on Personal (Work schedule): they count down there and show in the Planner.', pFrom(P), ['work', 'planner'], true, { nodata: true });
    const occ = occurrences(sh, nowMs, 14), WDN = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
    const wi = WDN.findIndex((x) => R('\\b' + x + '\\b').test(n));
    const day = /\btomorrow\b/.test(n) ? addDays(t, 1) : /\btoday\b|\btonight\b/.test(n) ? t : wi >= 0 ? addDays(t, (wi - wdOf(t) + 7) % 7) : '';
    let text;
    if (/\bthis week\b|\bnext 7\b|\bweek\b/.test(n)) {
      const wk = occ.filter((x) => x.s < etToMs(addDays(t, 7), '00:00'));
      text = wk.length ? `This week: ${wk.map((x) => shiftText(x, t)).join('; ')} (${plural(wk.length, 'shift')}).` : 'No shifts in the next 7 days.';
    } else if (day) {
      const on = occ.filter((x) => x.day === day), nx = occ.find((x) => x.day > day);
      const dw = day === t ? 'today' : day === addDays(t, 1) ? 'tomorrow' : dname(day, t);
      text = on.length ? `Yes, ${dw}: ${on.map((x) => `${clock(x.sh.start)} to ${clock(x.sh.end)}${x.sh.place ? ' · ' + x.sh.place : ''}`).join('; ')}.` : `No shift ${dw}.${nx ? ` Next: ${shiftText(nx, t)}.` : ''}`;
    } else {
      const x = occ[0];
      text = !x ? 'No shift in the next 2 weeks.' : x.s <= nowMs ? `You are on shift now: ends ${clock(x.sh.end)} (in ${fmtIn(x.e - nowMs)})${x.sh.place ? ' · ' + x.sh.place : ''}.${occ[1] ? ` Next: ${shiftText(occ[1], t)}.` : ''}`
        : `Next shift: ${shiftText(x, t)} (in ${fmtIn(x.s - nowMs)}).`;
    }
    return reply('work', text, pFrom(P), ['work', 'planner'], true);
  };
  /* bills: the next due date of each (personal.js nextDue: a monthly / yearly / weekly bill rolls forward) */
  function nextDue(b, t) {
    if (b.every === 'once') return b.due;
    let d = b.due, k = 0;
    const p = ymdParts(b.due), step = b.every === 'year' ? 12 : 1;
    while (d < t && k++ < 600) {
      if (b.every === 'week') { d = addDays(d, 7); continue; }
      const pd = ymdParts(d), months = (pd[0] - p[0]) * 12 + (pd[1] - p[1]) + step, first = new Date(Date.UTC(p[0], p[1] - 1 + months, 1));
      const last = new Date(Date.UTC(first.getUTCFullYear(), first.getUTCMonth() + 1, 0)).getUTCDate();
      d = new Date(Date.UTC(first.getUTCFullYear(), first.getUTCMonth(), Math.min(p[2], last))).toISOString().slice(0, 10);
    }
    return d;
  }
  const monthly = (b) => (b.every === 'month' ? b.amount : b.every === 'year' ? b.amount / 12 : b.every === 'week' ? b.amount * 52 / 12 : 0);
  A.bills = async (q, n) => {
    const P = personal(), t = today();
    if (P.locked) {
      const h = P.home;
      return reply('bills', `Your Personal card is locked with a passcode: ${num(h.bills7) != null ? `${plural(h.bills7, 'bill')} due in the next 7 days${num(h.late) ? `, ${h.late} overdue` : ''}` : 'I cannot see your bills'}. Unlock Personal for names and amounts.`, pFrom(P), ['bills'], true);
    }
    const bills = P.data ? P.data.bills : [];
    if (!bills.length) return reply('bills', 'No bills saved on this phone yet. Add rent, phone, car and subscriptions on Personal (Bills): you will see what is due each week.', pFrom(P), ['bills'], true, { nodata: true });
    const rows = bills.map((b) => ({ b, due: nextDue(b, t) })).map((x) => ({ ...x, in: daysBetween(t, x.due) })).sort((a, b) => a.due.localeCompare(b.due) || a.b.name.localeCompare(b.b.name));
    const end = /\bthis month\b/.test(n) ? `${t.slice(0, 8)}${String(new Date(Date.UTC(+t.slice(0, 4), +t.slice(5, 7), 0)).getUTCDate()).padStart(2, '0')}` : addDays(t, 7);
    const due = rows.filter((r) => r.in >= 0 && r.due <= end), late = rows.filter((r) => r.in < 0), sum = due.reduce((a, r) => a + r.b.amount, 0);
    const one = (r) => `${r.b.name} ${r.b.amount ? usd(r.b.amount) : '(no amount)'} (${dname(r.due, t)}${r.in <= 1 ? ', ' + relDays(r.due, t) : ''}${r.b.autopay ? ', autopay' : ''})`;
    const named = rows.filter((r) => namesIt(n, r.b.name));
    if (named.length) return reply('bills', named.slice(0, 3).map((r) => `${one(r)}, ${r.in < 0 ? 'overdue' : relDays(r.due, t)}${r.b.every === 'month' ? ', every month' : r.b.every === 'year' ? ', every year' : r.b.every === 'week' ? ', every week' : ''}.`).join(' ').replace(/, today\), today/g, ', today)').replace(/, tomorrow\), tomorrow/g, ', tomorrow)'), pFrom(P), ['bills'], true);
    const per = bills.reduce((a, b) => a + monthly(b), 0), parts = [];
    if (due.length) parts.push(`Bills due ${/\bthis month\b/.test(n) ? 'by the end of the month' : 'in the next 7 days'}: ${due.slice(0, 6).map(one).join(', ')}: ${usd(Math.round(sum * 100) / 100)} in all.`);
    else { const nx = rows.find((r) => r.in >= 0); parts.push(`Nothing due ${/\bthis month\b/.test(n) ? 'for the rest of the month' : 'in the next 7 days'}.${nx ? ` Next: ${one(nx)}, ${relDays(nx.due, t)}.` : ''}`); }
    if (late.length) parts.push(`Overdue: ${late.slice(0, 3).map((r) => `${r.b.name} (${md(r.due)})`).join(', ')}.`);
    if (/\b(should i|or wait|wait to pay|pay .*(today|now))\b/.test(n)) { const by = due.filter((r) => !r.b.autopay)[0]; parts.unshift(late.length ? 'Pay the overdue one first.' : by ? `Pay ${by.b.name} by ${dname(by.due, t)}; the rest can wait for their own day.` : 'You can wait: nothing you pay by hand is due in that time.'); }
    parts.push(`Every month: about ${usd(Math.round(per))} across ${plural(bills.length, 'bill')}.`);
    return reply('bills', parts.join(' '), pFrom(P), ['bills'], true);
  };
  /* important dates: yearly ones roll to their next day; a past one-off = expired */
  A.dates = async (q, n) => {
    const P = personal(), t = today();
    if (P.locked) return reply('dates', 'Your Personal card is locked with a passcode: unlock it on Personal to see your dates.', pFrom(P), ['dates'], true);
    const ds = P.data ? P.data.dates : [];
    if (!ds.length) return reply('dates', 'No important dates saved on this phone yet. Add birthdays, your licence, registration, insurance and lease on Personal (Important dates): you get a heads-up at 30 and 7 days.', pFrom(P), ['dates'], true, { nodata: true });
    const rows = ds.map((x) => {
      let d = x.date;
      if (x.yearly) { const y = +t.slice(0, 4); d = `${y}${x.date.slice(4)}`; if (d < t) d = `${y + 1}${x.date.slice(4)}`; if (!ymdParts(d) || addDays(d, 0) !== d) d = `${d.slice(0, 8)}28`; }
      return { x, d, in: daysBetween(t, d) };
    }).sort((a, b) => a.d.localeCompare(b.d));
    const kindRx = /\bbirthdays?\b/.test(n) ? /birthday/i : /\banniversar/.test(n) ? /anniversar/i : /\blicen[cs]e\b/.test(n) ? /licen[cs]e/i : /\bregistration\b/.test(n) ? /registration/i
      : /\binsurance\b/.test(n) ? /insurance/i : /\bpassport\b/.test(n) ? /passport/i : /\blease\b/.test(n) ? /lease/i : null;
    const named = rows.filter((r) => namesIt(n, r.x.name)), sel = named.length ? named : kindRx ? rows.filter((r) => kindRx.test(r.x.kind) || kindRx.test(r.x.name)) : rows;
    const one = (r) => `${r.x.name}${kindRx || /birthday/i.test(r.x.name) ? '' : ` (${r.x.kind})`} ${dname(r.d, t)} (${relDays(r.d, t)})`;
    const soon = sel.filter((r) => r.in >= 0), exp = sel.filter((r) => r.in < 0);
    let text;
    if (!sel.length) text = `No ${kindRx ? String(kindRx.source).replace(/[^a-z]/gi, '').replace(/^licen.*/, 'licence') : 'such'} date saved. ${rows.filter((r) => r.in >= 0).slice(0, 2).map(one).join('; ')}`.trim();
    else {
      const near = soon.filter((r) => r.in <= 60);
      text = `${near.length ? `Coming up: ${near.slice(0, 4).map(one).join('; ')}.` : soon.length ? `Next: ${one(soon[0])}.` : 'Nothing coming up.'}${exp.length ? ` Expired: ${exp.slice(0, 3).map((r) => `${r.x.name} (${md(r.d)})`).join(', ')}.` : ''}`;
    }
    return reply('dates', text, pFrom(P), ['dates'], true);
  };
  /* the rest of the card: the Today strip, pinned notes, where things are */
  A.personal = async (q, n) => {
    const P = personal(), t = today(), nowMs = now();
    if (P.locked) return reply('personal', 'Your Personal card is locked with a passcode: unlock it on Personal to see it.', pFrom(P), ['personal'], true);
    if (!P.data) return reply('personal', 'Nothing saved on your Personal card on this phone yet: your shifts, bills, dates and notes go there (they never leave this phone).', pFrom(P), ['personal'], true, { nodata: true });
    const D = P.data;
    if (/\bwheres?\b/.test(n)) {
      const words = n.split(' ').filter((x) => x.length > 2 && !/^(where|wheres|did|put|leave|keep|the|spare|my|are|is|that|this|those|mine|was|again|jarvis|got|thing)$/.test(x));
      const hit = D.spots.filter((s) => words.some((wd) => s.what.toLowerCase().indexOf(wd.replace(/s$/, '')) >= 0));
      return reply('personal', hit.length ? hit.slice(0, 3).map((s) => `${s.what}: ${s.where}.`).join(' ') : `Nothing about that under "Where things are" on your Personal card${D.spots.length ? ` (it lists ${D.spots.slice(0, 4).map((s) => s.what).join(', ')})` : ''}.`, pFrom(P), ['personal'], true);
    }
    if (/\bnotes?\b/.test(n)) {
      const list = D.notes.slice().sort((a, b) => (+b.pin - +a.pin) || b.at - a.at);
      return reply('personal', list.length ? `${plural(list.length, 'note')} on your Personal card${list.some((x) => x.pin) ? `; pinned: ${list.filter((x) => x.pin).slice(0, 3).map((x) => '"' + short(x.text, 90) + '"').join(', ')}` : `; newest: "${short(list[0].text, 90)}"`}.` : 'No notes on your Personal card.', pFrom(P), ['notes'], true);
    }
    const o2 = occurrences(D.shifts, nowMs, 14)[0], parts = [];
    parts.push(o2 ? (o2.s <= nowMs ? `On shift now, until ${clock(o2.sh.end)}.` : `Next shift ${shiftText(o2, t)} (in ${fmtIn(o2.s - nowMs)}).`) : 'No shifts saved.');
    const b = D.bills.map((x) => ({ x, due: nextDue(x, t) })).filter((r) => r.due >= t).sort((a, c) => a.due.localeCompare(c.due))[0];
    parts.push(b ? `Next bill: ${b.x.name} ${b.x.amount ? usd(b.x.amount) : ''} ${dname(b.due, t)} (${relDays(b.due, t)}).`.replace(/\s+/g, ' ') : 'No bills saved.');
    const dr = (await A.dates('', ' important dates ')).text;
    parts.push(/^Coming up|^Next/.test(dr) ? dr.split('. ')[0].replace(/^Coming up: /, 'Dates: ') + '.' : 'No dates coming up.');
    return reply('personal', parts.join(' ').replace(/\.\./g, '.'), pFrom(P), ['personal'], true);
  };

  /* Google (private): the 1-hour titles + times cache personal_google.js keeps on this phone; never fetched here */
  function gcache() {
    const j = sjson(KEYS.gEvents);
    if (!isObj(j) || !Array.isArray(j.events) || typeof j.at !== 'number' || j.at > now() + 60e3) return null;
    const ev = j.events.filter((e) => isObj(e) && typeof e.t === 'string' && typeof e.s === 'string' && typeof e.e === 'string').slice(0, 600).map((e) => {
      const ad = e.ad === true, s = ad ? (okDay(e.s) ? etToMs(e.s, '00:00') : null) : Date.parse(e.s), en = ad ? (okDay(e.e) ? etToMs(e.e, '00:00') : null) : Date.parse(e.e);
      return { t: txt(e.t, 120), ad, s, e: en, day: ad ? e.s : Number.isFinite(s) ? etParts(s).ymd : '' };
    }).filter((e) => Number.isFinite(e.s) && Number.isFinite(e.e));
    return { at: j.at, ev };
  }
  const gFrom = (G) => `Your Google calendar (saved on this phone) · ${G ? ago((now() - G.at) / 1000) : 'not connected'}`;
  const G_HOW = 'To connect it: open Personal and tap Connect Google on its Google card (the first time, its Setup guide takes about 10 minutes, free). Your own Google sign-in; titles and times stay on this phone.';
  A.gcal = async (q, n) => {
    const G = gcache(), nowMs = now(), t = today();
    if (!G) return reply('gcal', `Your Google calendar is not connected on this phone. ${G_HOW}`, gFrom(null), ['google', 'planner'], true, { nodata: true });
    const age = (nowMs - G.at) / 1000;
    if (age > 8 * 86400) return reply('gcal', `The Google calendar copy on this phone is ${ago(age)} old, too old to trust. Open Personal, then Google, to refresh it.`, gFrom(G), ['google'], true, { nodata: true });
    const evOne = (e) => (e.ad ? `${e.t} (all day ${e.day === t ? 'today' : dname(e.day, t)})` : `${e.t}, ${stamp(e.s, nowMs).replace(/^today /, 'today at ')}`);
    const timed = G.ev.filter((e) => !e.ad && e.e > nowMs).sort((a, b) => a.s - b.s), allToday = G.ev.filter((e) => e.ad && e.s <= nowMs && e.e > nowMs);
    const day = /\btomorrow\b/.test(n) ? addDays(t, 1) : /\btoday\b|\btonight\b/.test(n) ? t : '';
    let text; const mine = G.ev.filter((e) => e.e > nowMs && namesIt(n, e.t)).sort((a, b) => a.s - b.s);
    if (mine.length) text = `${mine.slice(0, 2).map(evOne).join('; ')}.`;
    else if (day) {
      const on = G.ev.filter((e) => (e.ad ? e.s <= etToMs(day, '12:00') && e.e > etToMs(day, '12:00') : e.day === day)).sort((a, b) => a.s - b.s);
      text = on.length ? `${day === t ? 'Today' : 'Tomorrow'} on your Google calendar: ${on.slice(0, 6).map((e) => (e.ad ? `${e.t} (all day)` : `${clock(`${etParts(e.s).h}:${String(etParts(e.s).mi).padStart(2, '0')}`)} ${e.t}`)).join('; ')}.` : `Nothing on your Google calendar ${day === t ? 'today' : 'tomorrow'}.`;
    } else if (/\b(meeting|appointment|appt)s?\b/.test(n) && !/\bany\b/.test(n)) {
      const x = timed[0];
      text = x ? `${x.s <= nowMs ? 'On now' : 'Next'}: ${evOne(x)}${x.s > nowMs ? ` (in ${fmtIn(x.s - nowMs)})` : ''}.` : 'No timed event ahead on your Google calendar.';
    } else {
      const list = timed.filter((e) => e.s < nowMs + 7 * 864e5).slice(0, 4);
      text = `${allToday.length ? `All day today: ${allToday.slice(0, 2).map((e) => e.t).join(', ')}. ` : ''}${list.length ? `Next on your Google calendar: ${list.map(evOne).join('; ')}.` : 'Nothing timed in the next 7 days on your Google calendar.'}`;
    }
    if (age > 3600) text += ` (Saved ${ago(age)} on this phone: open Personal, then Google, for a fresh copy.)`;
    return reply('gcal', text, gFrom(G), ['google', 'planner'], true);
  };
  A.gmail = async (q, n) => {
    const m = await gmail(); if (!/ (calendar|meetings?|appointments?) /.test(n)) return m;      // "my emails and my calendar": both halves
    const c = await A.gcal(q, n); return { ...m, text: `${m.text} ${c.text}`, say: sayOf(`${m.text} ${c.text}`), from: txt(`${m.from}; ${c.from}`, 220), ...(m.nodata && c.nodata ? { nodata: true } : { nodata: undefined }) };
  };
  const gmail = async () => {
    const c = obj(sjson(KEYS.gCounts)), at = num(c.at), nowMs = now();
    if (num(c.unread) == null || at == null || at > nowMs + 60e3) return reply('gmail', `Gmail is not connected on this phone. ${G_HOW}`, 'Your Gmail count (saved on this phone) · not connected', ['google'], true, { nodata: true });
    return reply('gmail', `Gmail: ${plural(c.unread, 'unread email')} when it was last counted, ${stamp(at, nowMs)} (${ago((nowMs - at) / 1000)}). Open Personal, then Google, for the newest.`,
      `Your Gmail count (saved on this phone) · ${ago((nowMs - at) / 1000)}`, ['google'], true);
  };

  /* ---------------------------------------------------------------------------------------------- the API */
  async function ask(q0) {
    const q = txt(q0, 300), id = matchHis(q);
    if (!id) return null;
    const fn = A[id.slice(2)];
    if (typeof fn !== 'function') return null;
    try { const r = await fn(q, N(q)); return r && r.text ? r : null; } catch (_) { return null; }
  }
  /* every new part in one block for the brain / the deep mode (NOT private: Personal + Google only with o.personal === true) */
  const FACTS = [['Data hubs', 'hubs', ' data hubs '], ['Day plan', 'dayplan', ' day plan '], ['Market brain grade', 'grade', ' how did the brain do '],
    ['Liquidity', 'liquidity', ' liquidity '], ['Gamma', 'gamma', ' gamma '], ['Cross-market', 'intermarket', ' regime '], ['Twin days', 'twins', ' twin days '],
    ['Edge', 'edge', ' edge hub '], ['News reactions', 'news', ' news reactions '], ['Order flow', 'orderflow', ' order flow read '],
    ['Earnings', 'earnings', ' earnings '], ['Rates & Fed', 'rates', ' yield curve '], ['Scout', 'scout', ' what did the spiders find '],
    ['Before the bell', 'bell', ' before the bell '], ['Obsidian brain', 'brain', ' whats in the obsidian '], ['7-day clocks', 'clock', ' 7 day clock '], ['Money plan', 'plan', ' money plan ']];
  const PRIV = [['Work shifts', 'work', ' next shift '], ['Bills', 'bills', ' bills '], ['Important dates', 'dates', ' important dates '], ['Google calendar', 'gcal', ' google calendar ']];
  async function facts(fo) {
    const x = isObj(fo) ? fo : {}, list = FACTS.concat(x.personal === true ? PRIV : []);
    const got = await Promise.all(list.map(([label, id, q]) => within(Promise.resolve().then(() => A[id](q.trim(), q)), 10e3).then((r) => [label, r], () => [label, null])));
    const head = `OLYMPUS NEW PARTS (read only; times ET; numbers from the site's own files, futures data only; each line ends with its [source · age])`;
    const keepIt = got.filter(([, r]) => x.personal === true || !(r && r.private));
    let cap = 300, out = '';
    do {   // the chain keeps 5,000 characters of it: shorter lines rather than lost parts
      out = [head].concat(keepIt.map(([label, r]) => (r && r.text ? `- ${label}: ${short(r.text, cap)} [${r.from}]` : `- ${label}: not loaded right now.`))).join('\n');
      cap -= 30;
    } while (out.length > FACTS_MAX && cap >= 90);
    return out.slice(0, FACTS_MAX);
  }
  return { match: matchHis, ask, facts, FILES, PAGES };
}
export default createConnect;
